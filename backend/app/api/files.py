"""Authenticated upload with validation before atomic publication."""
import tempfile
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile

from fastapi import APIRouter, Depends, File, UploadFile

from app.common.exceptions import BusinessException
from app.common.response import Response
from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE, UPLOAD_DIR
from app.dependencies.auth import get_current_user

router = APIRouter(prefix="/files", tags=["文件管理"])


def validate(path, suffix):
    if suffix in {".zip", ".docx", ".xlsx"}:
        with ZipFile(path) as archive:
            entries = archive.infolist()
            if len(entries) > 2048 or sum(e.file_size for e in entries) > MAX_FILE_SIZE:
                raise ValueError("archive limits")
            required = {".docx": "word/document.xml", ".xlsx": "xl/workbook.xml"}.get(suffix)
            if required and not {required, "[Content_Types].xml"}.issubset(archive.namelist()):
                raise ValueError("wrong format")
            if archive.testzip() is not None:
                raise ValueError("invalid archive")
    elif suffix == ".pdf":
        from pypdf import PdfReader
        with path.open("rb") as stream:
            if not len(PdfReader(stream, strict=True).pages):
                raise ValueError("no pages")
    elif suffix in {".doc", ".xls"}:
        from olefile import OleFileIO
        with OleFileIO(str(path)) as doc:
            streams = ["WordDocument"] if suffix == ".doc" else ["Workbook", "Book"]
            if not any(doc.exists(name) for name in streams):
                raise ValueError("wrong format")
    else:
        from PIL import Image
        formats = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP", ".gif": "GIF"}
        with Image.open(path) as image:
            if image.format != formats[suffix] or image.width * image.height > 24_000_000:
                raise ValueError("invalid image")
            image.verify()
        with Image.open(path) as image:
            image.load()


@router.post("/upload", dependencies=[Depends(get_current_user)])
def upload(file: UploadFile = File(...)):
    name = Path((file.filename or "").replace(chr(92), "/")).name
    suffix = Path(name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise BusinessException(message="不支持的文件后缀")
    target = uuid4().hex + suffix
    size = 0
    # 暂存于同一文件系统的非公开目录，校验成功后原子移动。
    with tempfile.TemporaryDirectory(dir=UPLOAD_DIR.parent) as directory:
        pending = Path(directory) / "upload"
        with pending.open("wb") as out:
            while chunk := file.file.read(256 * 1024):
                size += len(chunk)
                if size > MAX_FILE_SIZE:
                    raise BusinessException(message="文件超过大小限制")
                out.write(chunk)
        if not size:
            raise BusinessException(message="空文件")
        try:
            validate(pending, suffix)
        except Exception as exc:
            raise BusinessException(message="文件格式不匹配或已损坏") from exc
        pending.replace(UPLOAD_DIR / target)
    return Response.success(data={"original_name": name, "disk_name": target,
                                  "size": size, "url": f"/uploads/{target}"})
