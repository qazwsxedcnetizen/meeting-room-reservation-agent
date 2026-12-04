from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent  # 后端项目的根路径

# 文件上传
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# 静态资源（Swagger UI 的 js/css 放在这里，避免依赖国外 CDN）
STATIC_DIR = BASE_DIR / "app" / "static"

ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".webp",
    ".pdf",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".zip",
}


class Settings(BaseSettings):
    # 数据库
    DATABASE_URL: str

    # JWT
    JWT_SECRET_KEY: str = Field(min_length=32)
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24

    # 大模型（OpenAI 兼容）
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.agnes-ai.cn/v1"
    LLM_MODEL: str = "agnes-3.0-flash"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",  # .env 里多写的键不至于让服务起不来
    )


settings = Settings()
