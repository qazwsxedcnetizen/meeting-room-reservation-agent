"""独立 SQLite 库上的真实登录与聊天接口回归。python -m scripts.test_booking_chat"""
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient


def run(folder):
    os.environ["DATABASE_URL"] = "sqlite:///" + (folder / "booking.sqlite").as_posix()
    from app.database import Base, SessionLocal, engine
    from app.main import app
    from app.models import Lab, Reservation, User
    from app.services.availability_service import find_room_candidates
    from scripts.seed import seed_labs, seed_users

    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_users(db)
        seed_labs(db)
        db.commit()
        assert [r.capacity for r in find_room_candidates(db, 4)] == [8, 20, 50]
        assert [r.capacity for r in find_room_candidates(db, 20)] == [20, 50]
        student_id = db.query(User).filter_by(username="student").one().id
        lab_id = db.query(Lab).filter_by(capacity=20).one().id

    client = TestClient(app)
    def login(name):
        token = client.post("/api/auth/login", json={"username": name, "password": "123456"}).json()["data"]["token"]
        return {"Authorization": f"Bearer {token}"}

    student, admin = login("student"), login("admin")
    def chat(text, previous=None, who=student, stream=False):
        messages = []
        if previous:
            messages.append({"role": "assistant", "content": previous})
        messages.append({"role": "user", "content": text})
        url = "/api/ai/chat/stream" if stream else "/api/ai/chat"
        response = client.post(url, json={"messages": messages}, headers=who)
        response.raise_for_status()
        if stream:
            events = response.text.split("event: done\n")
            return json.loads(events[1].strip().removeprefix("data: "))["content"]
        return response.json()["data"]["content"]

    day = (date.today() + timedelta(days=1)).isoformat()
    request = "明天下午三点，4 个人开会，开一小时"
    preview = chat(request, stream=True)
    assert "B205" in preview and day in preview and "15:00–16:00" in preview
    with SessionLocal() as db:
        assert db.query(Reservation).count() == 0
    assert "当前账号没有" in chat("确认", preview, admin)
    assert "已取消" in chat("算了", preview)
    assert "已结束" in chat("确认", preview)
    assert "没有待确认" in chat("确认")
    chosen = chat("换一间", chat(request))
    assert "A301" in chosen
    assert "待审核" in chat("确认", chosen, stream=True)
    assert "已经提交" in chat("确认", chosen)
    with SessionLocal() as db:
        row = db.query(Reservation).one()
        assert (row.lab_id, row.user_id, row.status) == (lab_id, student_id, 0)

    other_slot = "明天下午四点，20个人开会，开一小时"
    first, second = chat(other_slot), chat(other_slot, who=admin)
    assert "A301" in first and "A301" in second
    with ThreadPoolExecutor(2) as pool:
        futures = [pool.submit(chat, "确认", offer, who) for offer, who in [(first, student), (second, admin)]]
        replies = [f.result() for f in futures]
    assert sum("待审核" in r for r in replies) == 1
    suggestion = next(r for r in replies if "重新选择" in r)
    assert "C1102" in suggestion
    with SessionLocal() as db:
        assert db.query(Reservation).count() == 2
    assert "待审核" in chat("确认", suggestion, [student, admin][replies.index(suggestion)])
    assert "没有能坐下" in chat("明天下午四点，20个人开会，开一小时")
    assert "没有能坐下" in chat("明天凌晨三点，4个人开会，开一小时")
    assert client.post("/api/ai/chat", json={"messages": []}).status_code == 401
    engine.dispose()
    print("PASS 容量边界、时段、开放时间、候选无写单、跨账号、取消、换房、重复确认、两人并发冲突、重新选择、两种聊天入口")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        run(Path(directory))
