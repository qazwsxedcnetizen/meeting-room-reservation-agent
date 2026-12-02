import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles

from app.api import ai, auth, equipment, files, lab, reservation, user
from app.common.exceptions import (
    BusinessException,
    bussiness_excpetion_hadler,
    global_excpetion_hadler,
    http_excpetion_hadler,
    validation_excpetion_hadler,
)
from app.config import STATIC_DIR, UPLOAD_DIR, MAX_FILE_SIZE
from app.common.upload_limit import UploadLimit
from app.database import Base, engine
import app.models  # noqa: F401  建表前把模型都注册上
from app.services.reservation_service import run_expire_scan

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("lab-agent")


def _warmup_knowledge_base():
    """知识库预热。没装向量库依赖就跳过，不影响业务接口"""
    try:
        from app.services import kb_service
    except ImportError:
        logger.info("未安装向量库依赖，跳过知识库预热")
        return

    try:
        kb_service.warmup()
        logger.info("知识库预热完成")
    except Exception:
        logger.exception("知识库预热失败，AI 助手将不带 RAG 运行")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 建表（开发环境够用；正式项目建议上 Alembic 做迁移）
    Base.metadata.create_all(bind=engine)
    logger.info("数据表检查完成")

    # 每 60 秒扫描一次过期的待审核预约
    expire_task = asyncio.create_task(run_expire_scan())

    # 知识库预热丢到线程里，避免卡住启动
    asyncio.create_task(asyncio.to_thread(_warmup_knowledge_base))

    try:
        yield
    finally:
        expire_task.cancel()
        try:
            await expire_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="会议室预约系统",
    description="会议室预约 + AI 助手",
    version="1.0.0",
    lifespan=lifespan,
    # 默认的 /docs 会去 cdn.jsdelivr.net 拉 Swagger UI，
    # 国内经常连不上，页面一片空白 —— 所以关掉默认的，自己挂本地文件
    docs_url=None,
    redoc_url=None,
)

# 开发阶段前端跑在 5173，直接放开跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 上传的文件通过 /uploads/xxx.jpg 直接访问
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
# Swagger UI 的 js/css 走本机，不再依赖国外 CDN
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.add_middleware(UploadLimit, limit=MAX_FILE_SIZE + 256 * 1024)

# 自定义异常先注册
app.add_exception_handler(BusinessException, bussiness_excpetion_hadler)
app.add_exception_handler(HTTPException, http_excpetion_hadler)
app.add_exception_handler(RequestValidationError, validation_excpetion_hadler)
# 兜底的 Exception 最后注册
app.add_exception_handler(Exception, global_excpetion_hadler)

app.include_router(auth.router, prefix="/api")
app.include_router(user.router, prefix="/api")
app.include_router(files.router, prefix="/api")
app.include_router(lab.router, prefix="/api")
app.include_router(equipment.router, prefix="/api")
app.include_router(reservation.router, prefix="/api")
app.include_router(ai.router, prefix="/api")


@app.get("/", include_in_schema=False)
def index():
    return {"code": 200, "message": "会议室预约系统后端已启动", "data": None}


@app.get("/docs", include_in_schema=False)
def custom_docs():
    """本地版的 Swagger UI"""
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - 接口文档",
        swagger_js_url="/static/swagger-ui/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui/swagger-ui.css",
        swagger_favicon_url="/static/swagger-ui/favicon-32x32.png",
    )
