"""初始化演示数据。

用法（在 backend 目录下）：
    python -m scripts.seed

重复执行是安全的：已经存在的账号 / 会议室会跳过。
"""

import sys
from pathlib import Path

# 让 `python scripts/seed.py` 和 `python -m scripts.seed` 都能跑
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import Base, SessionLocal, engine  # noqa: E402
import app.models  # noqa: E402,F401
from app.models.equipment import Equipment  # noqa: E402
from app.models.lab import Lab  # noqa: E402
from app.models.user import User  # noqa: E402
from app.utils.password import hash_password  # noqa: E402


def seed_users(db):
    demo = [
        {
            "username": "admin",
            "password": "123456",
            "name": "系统管理员",
            "role": "admin",
            "email": "admin@example.com",
            "phone": "13800000000",
        },
        {
            "username": "student",
            "password": "123456",
            "name": "张伟",
            "role": "student",
            "email": "zhangwei@example.com",
            "phone": "13900000000",
        },
    ]

    created = 0
    for item in demo:
        if db.query(User).filter(User.username == item["username"]).first():
            continue
        db.add(
            User(
                username=item["username"],
                password=hash_password(item["password"]),
                name=item["name"],
                role=item["role"],
                email=item["email"],
                phone=item["phone"],
                status=1,
            )
        )
        created += 1
    return created


def seed_labs(db):
    labs = [
        {
            "name": "A301 大会议室",
            "location": "A 座 3 层",
            "capacity": 20,
            "open_time": "08:00",
            "close_time": "22:00",
            "description": "20 人会议桌，配 4K 投影与全向麦克风，适合部门例会与客户接待。",
            "status": 1,
        },
        {
            "name": "B205 小会议室",
            "location": "B 座 2 层",
            "capacity": 8,
            "open_time": "09:00",
            "close_time": "20:00",
            "description": "8 人圆桌，配 75 寸会议电视与电子白板，适合小组讨论。",
            "status": 1,
        },
        {
            "name": "C1102 路演厅",
            "location": "C 座 11 层",
            "capacity": 50,
            "open_time": "08:30",
            "close_time": "21:30",
            "description": "阶梯式路演厅，双投影与无线麦克风，适合产品发布与内部培训。",
            "status": 1,
        },
        {
            "name": "D406 洽谈室",
            "location": "D 座 4 层",
            "capacity": 6,
            "open_time": "08:00",
            "close_time": "18:00",
            "description": "正在设备检修，暂停开放。",
            "status": 0,
        },
    ]

    created = 0
    for item in labs:
        if db.query(Lab).filter(Lab.name == item["name"]).first():
            continue
        db.add(Lab(**item))
        created += 1
    return created


def seed_equipments(db):
    equipments = [
        {
            "lab_name": "A301 大会议室",
            "name": "4K 投影仪",
            "spec": "爱普生 CB-L200F",
            "quantity": 1,
            "description": "支持无线投屏。",
            "status": 1,
        },
        {
            "lab_name": "A301 大会议室",
            "name": "全向麦克风",
            "spec": "罗技 Rally",
            "quantity": 1,
            "description": "6 米拾音范围，适合视频会议。",
            "status": 1,
        },
        {
            "lab_name": "B205 小会议室",
            "name": "75 寸会议电视",
            "spec": "MAXHUB V6",
            "quantity": 1,
            "description": "支持无线投屏与视频会议。",
            "status": 1,
        },
        {
            "lab_name": "B205 小会议室",
            "name": "电子白板",
            "spec": "86 寸",
            "quantity": 1,
            "description": "可书写、可保存会议纪要。",
            "status": 1,
        },
        {
            "lab_name": "C1102 路演厅",
            "name": "激光投影",
            "spec": "NEC P525UL",
            "quantity": 2,
            "description": "主备双投影。",
            "status": 1,
        },
        {
            "lab_name": "C1102 路演厅",
            "name": "无线麦克风",
            "spec": "舒尔 BLX24",
            "quantity": 2,
            "description": "一组正在维修中。",
            "status": 0,
        },
    ]

    created = 0
    for item in equipments:
        lab = db.query(Lab).filter(Lab.name == item["lab_name"]).first()
        if not lab:
            continue
        if (
            db.query(Equipment)
            .filter(Equipment.lab_id == lab.id, Equipment.name == item["name"])
            .first()
        ):
            continue
        db.add(
            Equipment(
                lab_id=lab.id,
                name=item["name"],
                spec=item["spec"],
                quantity=item["quantity"],
                description=item["description"],
                status=item["status"],
            )
        )
        created += 1
    return created


def main():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        users = seed_users(db)
        db.commit()  # Session 开了 autoflush=False，先落库后面才查得到

        labs = seed_labs(db)
        db.commit()

        equipments = seed_equipments(db)
        db.commit()
        print(f"用户 +{users}，会议室 +{labs}，设备 +{equipments}")
        print("管理员账号 admin / 123456")
        print("员工账号   student / 123456")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
