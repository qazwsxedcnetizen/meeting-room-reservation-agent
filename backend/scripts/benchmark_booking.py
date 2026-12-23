"""Race distinct authenticated confirmations through FastAPI, with a disposable DB."""
import argparse
import asyncio
import logging
import math
import os
import secrets
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path
from statistics import mean

import httpx


async def race(folder, count, rounds):
    # Set before importing settings. Never reuse a configured application database.
    os.environ.update(DATABASE_URL="sqlite:///" + (folder / "load.db").as_posix(),
                      JWT_SECRET_KEY=secrets.token_hex(32), LLM_API_KEY="")
    from app.database import Base, SessionLocal, engine
    from app.main import app
    from app.models import Lab, Reservation, User
    from app.utils.jwt import create_access_token
    from scripts.seed import seed_labs

    if Path(engine.url.database).resolve() != folder / "load.db":
        raise RuntimeError("Run as a standalone module with a fresh database")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    Base.metadata.create_all(engine)
    try:
        with SessionLocal() as db:
            seed_labs(db)
            users = [User(username=f"u{i}", name=f"u{i}", role="student", password="unused") for i in range(count)]
            db.add_all(users)
            db.commit()
            headers = [{"Authorization": "Bearer " + create_access_token(u.id)} for u in users]
            room = db.query(Lab).filter_by(capacity=8).one().id

        timings = []
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://test") as client:
            async def chat(header, prompt, offer=None):
                messages = [{"role": "user", "content": prompt}]
                if offer:
                    messages.insert(0, {"role": "assistant", "content": offer})
                r = await client.post("/api/ai/chat", json={"messages": messages}, headers=header)
                r.raise_for_status()
                return r.json()["data"]["content"]

            for n in range(rounds):
                day = (date.today() + timedelta(days=n+1)).isoformat()
                prompt = f"{day} 下午三点，4 个人开会，开一小时"
                offers = [await chat(h, prompt) for h in headers]
                if len(set(offers)) != count or any("B205" not in x for x in offers):
                    raise RuntimeError("precondition: independent offers for B205")
                ready = asyncio.Event()

                async def confirm(h, offer):
                    await ready.wait()
                    start = time.perf_counter()
                    reply = await chat(h, "确认", offer)
                    timings.append(1000 * (time.perf_counter() - start))
                    return reply

                tasks = [asyncio.create_task(confirm(h, o)) for h, o in zip(headers, offers)]
                await asyncio.sleep(0)
                ready.set()
                replies = await asyncio.gather(*tasks, return_exceptions=True)
                winners = [i for i, r in enumerate(replies) if isinstance(r, str) and "待审核" in r]
                conflicts = sum(isinstance(r, str) and "重新选择" in r for r in replies)
                with SessionLocal() as db:
                    rows = db.query(Reservation).filter_by(date=day).all()
                    print(f"{day}: winners={len(winners)} conflicts={conflicts} rows={len(rows)}")
                    if (len(winners) != 1 or conflicts != count-1 or len(rows) != 1
                            or rows[0].lab_id != room or rows[0].start_time != "15:00"
                            or rows[0].end_time != "16:00" or rows[0].status != 0):
                        raise RuntimeError(f"race failed: {replies!r}")
                    winner = winners[0]
                    owner = rows[0].user_id
                    if db.get(User, owner).username != f"u{winner}":
                        raise RuntimeError("winner mismatch")
                if "已经提交" not in await chat(headers[winner], "确认", offers[winner]):
                    raise RuntimeError("idempotency failure")
                with SessionLocal() as db:
                    if db.query(Reservation).count() != n+1:
                        raise RuntimeError("duplicate reservation after replay")
        p95 = sorted(timings)[math.ceil(.95 * len(timings))-1]
        print(f"n={len(timings)} mean={mean(timings):.2f}ms p95={p95:.2f}ms")
    finally:
        engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--users", type=int, default=50)
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()
    if args.users < 2 or args.rounds < 1:
        parser.error("need at least 2 users and 1 round")
    with tempfile.TemporaryDirectory() as path:
        asyncio.run(race(Path(path).resolve(), args.users, args.rounds))
