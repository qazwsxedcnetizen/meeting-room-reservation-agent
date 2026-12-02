from starlette.formparsers import MultiPartException
from starlette.responses import JSONResponse


class UploadLimit:
    """Count multipart bytes before the parser writes them to disk."""
    def __init__(self, app, limit):
        self.app, self.limit = app, limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"].rstrip("/") != "/api/files/upload":
            return await self.app(scope, receive, send)
        consumed = 0
        overflow = False

        async def bounded():
            nonlocal consumed, overflow
            message = await receive()
            consumed += len(message.get("body", b""))
            if consumed > self.limit:
                overflow = True
                raise MultiPartException("请求体过大")
            return message

        async def forward(event):
            if not overflow:
                await send(event)

        await self.app(scope, bounded, forward)
        if overflow:
            await JSONResponse({"message": "请求体超过大小限制"}, status_code=413)(scope, receive, send)
