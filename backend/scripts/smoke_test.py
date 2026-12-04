"""接口冒烟测试：不用打开浏览器，脚本跑一遍主要业务链路。

用法（在 backend 目录下，先启动过一次让表建好）：
    python -m scripts.smoke_test

默认用 SQLite 临时库跑，跑完自动删掉，不会动你 .env 里的 MySQL。
"""

import os
import sys
import tempfile
from pathlib import Path

# 必须在 import app 之前设置，Settings 是导入时读取的
_tmp_db = Path(tempfile.gettempdir()) / "lab_agent_smoke.db"
if _tmp_db.exists():
    _tmp_db.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.as_posix()}"
os.environ.setdefault("JWT_SECRET_KEY", "smoke-test-only-isolated-key-32-characters")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app import main as app_main  # noqa: E402
from scripts.seed import seed_equipments, seed_labs, seed_users  # noqa: E402

PASS = "\033[32mPASS\033[0m"
FAIL = "\033[31mFAIL\033[0m"

failures = 0


def check(name: str, cond: bool, extra: str = ""):
    global failures
    if cond:
        print(f"[{PASS}] {name}")
    else:
        failures += 1
        print(f"[{FAIL}] {name} {extra}")


def main_test():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        seed_users(db)
        db.commit()
        seed_labs(db)
        db.commit()
        seed_equipments(db)
        db.commit()
    finally:
        db.close()

    client = TestClient(app_main.app, raise_server_exceptions=False)

    # 1. 登录
    r = client.post("/api/auth/login", json={"username": "admin", "password": "123456"})
    body = r.json()
    check("管理员登录", body.get("code") == 200, body)
    admin_token = (body.get("data") or {}).get("token")

    r = client.post(
        "/api/auth/login", json={"username": "student", "password": "123456"}
    )
    body = r.json()
    check("员工登录", body.get("code") == 200, body)
    student_token = (body.get("data") or {}).get("token")

    if not admin_token or not student_token:
        print("登录失败，后面的用例跳过")
        return

    admin_h = {"Authorization": f"Bearer {admin_token}"}
    student_h = {"Authorization": f"Bearer {student_token}"}

    # 2. 未带 token 访问要被拦住
    r = client.get("/api/user/info")
    check("未登录访问被拒绝", r.status_code == 401, r.status_code)

    # 3. 获取个人信息
    r = client.get("/api/user/info", headers=student_h)
    body = r.json()
    check(
        "获取当前用户信息",
        body.get("code") == 200 and body["data"]["username"] == "student",
        body,
    )

    # 4. 员工不能管理会议室
    r = client.post(
        "/api/lab", json={"name": "测试会议室", "capacity": 10}, headers=student_h
    )
    check("员工创建会议室被拒绝", r.json().get("code") == 403, r.json())

    # 5. 管理员新建会议室
    r = client.post(
        "/api/lab",
        json={
            "name": "测试会议室",
            "location": "测试楼 101",
            "capacity": 10,
            "open_time": "08:00",
            "close_time": "22:00",
        },
        headers=admin_h,
    )
    body = r.json()
    check("管理员创建会议室", body.get("code") == 200, body)
    lab_id = (body.get("data") or {}).get("id")

    # 6. 列表查询
    r = client.get("/api/lab/list?page=1&page_size=5", headers=student_h)
    body = r.json()
    check(
        "会议室分页列表",
        body.get("code") == 200 and body["data"]["total"] >= 1,
        body,
    )

    # 7. 员工提交预约
    r = client.post(
        "/api/reservation",
        json={
            "lab_id": lab_id,
            "date": "2099-01-01",
            "start_time": "09:00",
            "end_time": "11:00",
            "remark": "冒烟测试",
        },
        headers=student_h,
    )
    body = r.json()
    check("员工提交预约", body.get("code") == 200, body)
    reservation_id = (body.get("data") or {}).get("id")

    # 8. 同一时段重复预约要被拦
    r = client.post(
        "/api/reservation",
        json={
            "lab_id": lab_id,
            "date": "2099-01-01",
            "start_time": "10:00",
            "end_time": "12:00",
        },
        headers=student_h,
    )
    body = r.json()
    check(
        "时段冲突被拒绝",
        body.get("code") == 500 and "已被预约" in body.get("message", ""),
        body,
    )

    # 9. 结束时间早于开始时间
    r = client.post(
        "/api/reservation",
        json={
            "lab_id": lab_id,
            "date": "2099-01-02",
            "start_time": "11:00",
            "end_time": "09:00",
        },
        headers=student_h,
    )
    check("结束时间校验", r.json().get("code") == 500, r.json())

    # 10. 我的预约
    r = client.get("/api/reservation/list", headers=student_h)
    body = r.json()
    check(
        "查询我的预约",
        body.get("code") == 200 and body["data"]["total"] >= 1,
        body,
    )

    # 11. 员工不能审核
    r = client.put(
        f"/api/reservation/{reservation_id}/audit",
        json={"status": 1},
        headers=student_h,
    )
    check("员工审核被拒绝", r.json().get("code") == 403, r.json())

    # 12. 管理员审核通过
    r = client.put(
        f"/api/reservation/{reservation_id}/audit",
        json={"status": 1},
        headers=admin_h,
    )
    check("管理员审核通过", r.json().get("code") == 200, r.json())

    # 13. 已通过的预约不能取消
    r = client.put(f"/api/reservation/{reservation_id}/cancel", headers=student_h)
    check(
        "已通过预约不可取消",
        r.json().get("code") == 500 and "待审核" in r.json().get("message", ""),
        r.json(),
    )

    # 14. 再约一条待审核的，然后取消
    r = client.post(
        "/api/reservation",
        json={
            "lab_id": lab_id,
            "date": "2099-01-03",
            "start_time": "09:00",
            "end_time": "10:00",
        },
        headers=student_h,
    )
    rid2 = (r.json().get("data") or {}).get("id")
    r = client.put(f"/api/reservation/{rid2}/cancel", headers=student_h)
    check("取消待审核预约", r.json().get("code") == 200, r.json())

    check("匿名上传被拒绝", client.post("/api/files/upload").status_code == 401)

    # 15. 文件上传后缀校验
    r = client.post(
        "/api/files/upload",
        headers=student_h,
        files={"file": ("bad.exe", b"MZ", "application/octet-stream")},
    )
    check(
        "非法后缀被拒绝",
        r.json().get("code") == 500 and "不支持" in r.json().get("message", ""),
        r.json(),
    )

    # 16. AI 接口：没配 key 时给出友好提示
    r = client.post(
        "/api/ai/chat",
        json={"messages": [{"role": "user", "content": "你好"}]},
        headers=student_h,
    )
    body = r.json()
    check(
        "AI 接口可用（提示配置 Key）",
        body.get("code") == 500 and "LLM_API_KEY" in body.get("message", ""),
        body,
    )


def main():
    try:
        main_test()
    finally:
        if _tmp_db.exists():
            try:
                engine.dispose()
                _tmp_db.unlink()
            except OSError:
                pass

    print()
    if failures:
        print(f"有 {failures} 条用例失败")
        sys.exit(1)
    print("全部用例通过 ✅")


if __name__ == "__main__":
    main()
