"""Measure the booking assistant stream with a local OpenAI protocol fixture."""
import asyncio
from contextlib import aclosing
import json
from statistics import mean
from time import perf_counter
from unittest.mock import patch

import httpx
from openai import AsyncOpenAI

from app.services import agent_service as agent


class Body(httpx.AsyncByteStream):
    def __init__(self):
        self.closed = False

    async def __aiter__(self):
        for token in ["甲", "乙"]:
            await asyncio.sleep(0.04)
            chunk = {"id":"test", "object":"chat.completion.chunk", "model":"fixture", "created":0,
                     "choices":[{"index":0, "delta":{"content":token}}]}
            yield ("data: " + json.dumps(chunk) + "\n\n").encode()
        yield b"data: [DONE]\n\n"

    async def aclose(self):
        self.closed = True


async def main():
    streams = []
    async def upstream(request):
        body = Body()
        streams.append(body)
        return httpx.Response(200, stream=body, headers={"content-type":"text/event-stream"})

    def client(**options):
        transport = httpx.MockTransport(upstream)
        return AsyncOpenAI(**options, http_client=httpx.AsyncClient(transport=transport))

    async def read():
        start = perf_counter()
        times, events = [], []
        async with aclosing(agent.stream_agent(None, [{"role":"user","content":"你好"}])) as stream:
            async for event in stream:
                times.append(perf_counter()-start)
                events.append(event)
        assert events == [("token","甲"),("token","乙"),("done","甲乙")]
        return times[0], times[-1]

    with patch.object(agent, "AsyncOpenAI", client), patch.object(agent.settings, "LLM_API_KEY", "fixture"):
        start = perf_counter()
        samples = await asyncio.gather(*(read() for _ in range(8)))
        print(f"8 concurrent streams: first token mean {mean(t[0] for t in samples)*1000:.1f} ms, "
              f"completion mean {mean(t[1] for t in samples)*1000:.1f} ms, wall {perf_counter()-start:.3f} s")
        task = asyncio.create_task(read())
        while len(streams) < 9:
            await asyncio.sleep(.001)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        assert all(body.closed for body in streams)
        await read()
        print("Cancellation closed the transport; next request completed.")

if __name__ == "__main__":
    asyncio.run(main())
