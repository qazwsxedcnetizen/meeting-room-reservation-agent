"""Check that the SSE protocol carries safe, traceable upstream errors."""
import json
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import httpx
from fastapi.testclient import TestClient
from openai import AuthenticationError, APITimeoutError, RateLimitError
from sqlalchemy.exc import SQLAlchemyError

from app.api import ai
from app.dependencies.auth import get_current_user
from app.main import app


class StreamTests(unittest.TestCase):
    def test_upstream_errors(self):
        req = httpx.Request("POST", "https://example.invalid/chat")
        response = httpx.Response(401, request=req)
        marker = "private-test-diagnostic"
        errors = [
            (AuthenticationError(marker, response=response, body=None), "MODEL_AUTH"),
            (RateLimitError(marker, response=response, body=None), "MODEL_RATE_LIMIT"),
            (APITimeoutError(req), "MODEL_TIMEOUT"),
            (SQLAlchemyError(marker), "DATABASE_ERROR"),
        ]
        with patch.dict(app.dependency_overrides, {get_current_user: lambda: SimpleNamespace(id=1)}):
            client = TestClient(app)
            for error, expected in errors:
                async def upstream(*args):
                    raise error
                    yield
                with self.subTest(code=expected), patch.object(ai.agent_service, "stream_agent", upstream):
                    result = client.post("/api/ai/chat/stream",json={"messages":[{"role":"user","content":"你好"}]})
                    self.assertEqual(result.status_code,200)
                    event = json.loads(result.text.split("data: ")[1])
                    self.assertEqual(event["code"],expected)
                    self.assertTrue(event["request_id"])
                    self.assertNotIn(marker,result.text)


if __name__ == "__main__":
    unittest.main()
