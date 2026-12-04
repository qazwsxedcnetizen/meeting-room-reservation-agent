import json
import logging
from uuid import uuid4

from openai import APIError, APITimeoutError, AuthenticationError, RateLimitError
from sqlalchemy.exc import SQLAlchemyError

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.common.response import Response
from app.database import SessionLocal, get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.ai import ChatRequest
from app.services.booking_chat import booking_reply

router = APIRouter(prefix="/ai", tags=["AI 助手"])

# AI 依赖（openai / chromadb 等）没装的时候，业务接口照样能用，
# 只有访问这里才提示去装依赖。
try:
    from app.services import agent_service

    AI_READY = True
except ImportError:  # pragma: no cover - 取决于本机装了哪些依赖
    agent_service = None
    AI_READY = False


def _require_ai():
    if not AI_READY:
        raise BusinessException(
            message="AI 模块未安装，请先执行 pip install -r requirements-ai.txt"
        )


def _history(data: ChatRequest) -> list[dict]:
    return [{"role": m.role, "content": m.content} for m in data.messages]


@router.post("/chat")
def chat(
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """非流式对话：一次性返回完整回答"""
    if not data.messages:
        raise BusinessException(message="消息不能为空")

    reply = booking_reply(db, current_user, data.messages)
    if reply is not None:
        return Response.success(data={"content": reply})
    _require_ai()
    answer = agent_service.chat(db, _history(data))
    return Response.success(data={"content": answer})


def _sse_line(event: str, payload: dict) -> str:
    """拼一行 SSE 数据

    SSE 的格式很死板：event 一行、data 一行、最后空一行结尾
    """
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/chat/stream")
def chat_stream(
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """流式对话：边想边输出，前端能看见「正在查会议室」这类过程"""
    if not data.messages:
        raise BusinessException(message="消息不能为空")

    reply = booking_reply(db, current_user, data.messages)
    if reply is not None:
        return StreamingResponse(iter([_sse_line("token", {"content": reply}),
                                       _sse_line("done", {"content": reply})]),
                                 media_type="text/event-stream")
    _require_ai()
    history = _history(data)

    async def event_gen():
        # 流式响应的生命周期比依赖注入长，这里自己开一个 session
        db = SessionLocal()
        try:
            async for kind, payload in agent_service.stream_agent(db, history):
                if kind == "token":
                    yield _sse_line("token", {"content": payload})
                elif kind == "tool_start":
                    yield _sse_line("tool_start", payload)
                elif kind == "tool_end":
                    yield _sse_line("tool_end", payload)
                elif kind == "done":
                    yield _sse_line("done", {"content": payload})
        except Exception as exc:
            ref = uuid4().hex
            logging.getLogger(__name__).error("chat failed ref=%s type=%s", ref, type(exc).__name__)
            categories = ((APITimeoutError, "MODEL_TIMEOUT"), (RateLimitError, "MODEL_RATE_LIMIT"),
                          (AuthenticationError, "MODEL_AUTH"), (SQLAlchemyError, "DATABASE_ERROR"),
                          (APIError, "MODEL_SERVICE_ERROR"))
            code = next((label for kind, label in categories if isinstance(exc, kind)), "CHAT_FAILED")
            yield _sse_line("error", {"code": code, "message": "服务暂时不可用，请重试。", "request_id": ref})
        finally:
            db.close()

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # 让 Nginx 不要缓冲
        },
    )
