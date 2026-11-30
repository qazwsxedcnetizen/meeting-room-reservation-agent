import asyncio
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.common.response import PageResponse
from app.database import SessionLocal
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.reservation import ReservationCreateRequest, ReservationResponse

STATUS_TEXT = {0: "待审核", 1: "已通过", 2: "已拒绝", 3: "已取消"}


def _parse_date(value: str) -> datetime:
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise BusinessException(message="预约日期格式应为 YYYY-MM-DD")


def _parse_time(value: str) -> datetime:
    try:
        return datetime.strptime(value, "%H:%M")
    except ValueError:
        raise BusinessException(message="预约时间格式应为 HH:mm")


def lock_booking_writes(db: Session):
    # sqlite3 默认延迟开启事务。在读库存之前占用写锁，避免两次确认都看到空房。
    if db.get_bind().dialect.name == "sqlite":
        connection = db.connection()
        if not connection.connection.driver_connection.in_transaction:
            connection.execute(text("BEGIN IMMEDIATE"))


def create_reservation(
    db: Session, current_user: User, data: ReservationCreateRequest, *, commit: bool = True
):
    """创建预约记录"""
    now = datetime.now()
    current_date = now.strftime("%Y-%m-%d")
    current_time = now.strftime("%H:%M")

    _parse_date(data.date)
    start = _parse_time(data.start_time)
    end = _parse_time(data.end_time)

    if data.date < current_date:
        raise BusinessException(message="预约日期不能小于当前的日期")

    if end <= start:
        raise BusinessException(message="预约的结束时间必须晚于开始时间")

    if data.date == current_date and data.start_time < current_time:
        raise BusinessException(message="预约开始时间不能小于当前的时间")

    lock_booking_writes(db)
    lab = db.query(Lab).filter(Lab.id == data.lab_id).with_for_update().first()
    if not lab:
        raise BusinessException(message="会议室不存在")

    if lab.status != 1:
        raise BusinessException(message="会议室已关闭")

    if lab.open_time and data.start_time < lab.open_time:
        raise BusinessException(message="预约时间不能早于会议室的开放时间")

    if lab.close_time and data.end_time > lab.close_time:
        raise BusinessException(message="预约时间不能晚于会议室的关闭时间")

    # equipment_id 不为空，则表示这次是预约的会议室设备
    if data.equipment_id:
        equipment = (
            db.query(Equipment).filter(Equipment.id == data.equipment_id).first()
        )
        if not equipment:
            raise BusinessException(message="会议室设备不存在")
        if equipment.lab_id != data.lab_id:
            raise BusinessException(message="该设备不属于所选会议室")
        if equipment.status != 1:
            raise BusinessException(message="会议室设备正在维修")

    # 会议室或者设备是否是可预约的状态
    query = db.query(Reservation).filter(
        Reservation.lab_id == data.lab_id,
        Reservation.date == data.date,
        Reservation.status.in_([0, 1]),  # 0 待审核，1 已通过
        Reservation.start_time < data.end_time,
        Reservation.end_time > data.start_time,
    )

    if data.equipment_id:
        query = query.filter(
            Reservation.equipment_id == data.equipment_id
        )  # 预约会议室设备
    else:
        query = query.filter(Reservation.equipment_id.is_(None))  # 只预约会议室

    res = query.first()
    if res:
        raise BusinessException(message="该时段已被预约")

    reservation_model = Reservation(
        user_id=current_user.id,
        lab_id=data.lab_id,
        equipment_id=data.equipment_id,
        date=data.date,
        start_time=data.start_time,
        end_time=data.end_time,
        remark=data.remark,
        status=0,
    )

    db.add(reservation_model)
    db.flush()

    res = ReservationResponse.model_validate(reservation_model)
    res.user_name = current_user.name
    res.lab_name = lab.name
    res.type = "设备" if reservation_model.equipment_id else "会议室"
    if commit:
        db.commit()
    return res


def get_reservation_page_list(
    db: Session,
    current_user: User,
    page: int,
    page_size: int,
    status: int | None = None,
):
    """查询预约记录：员工只看自己，管理员看全部"""
    query = db.query(Reservation)

    if current_user.role != "admin":
        query = query.filter(Reservation.user_id == current_user.id)

    if status is not None:
        query = query.filter(Reservation.status == status)

    total = query.count()
    items = (
        query.order_by(Reservation.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    result = []
    for item in items:
        res = ReservationResponse.model_validate(item)
        res.user_name = item.user.name if item.user else None
        res.lab_name = item.lab.name if item.lab else None
        res.equipment_name = item.equipment.name if item.equipment else None
        res.type = "设备" if item.equipment_id else "会议室"
        result.append(res)

    return PageResponse(list=result, total=total)


def cancel_reservation(db: Session, current_user: User, reservation_id: int):
    """取消预约：只能取消本人的待审核预约"""
    item = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not item:
        raise BusinessException(message="预约记录不存在")

    if item.user_id != current_user.id:
        raise BusinessException(message="无权限", code=403)

    if item.status != 0:
        raise BusinessException(message="只有待审核的预约可以取消")

    item.status = 3
    db.commit()


def audit_reservation(db: Session, reservation_id: int, status: int):
    """管理员审核预约"""
    if status not in [1, 2]:
        raise BusinessException(message="审核状态错误")

    item = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not item:
        raise BusinessException(message="预约记录不存在")

    if item.status != 0:
        raise BusinessException(message="当前状态不支持审核")

    item.status = status
    db.commit()


def expire_pending_reservations():
    """把已过期的待审核预约改成已取消"""
    db = SessionLocal()
    try:
        now = datetime.now()
        today = now.strftime("%Y-%m-%d")
        now_time = now.strftime("%H:%M")

        items = db.query(Reservation).filter(Reservation.status == 0).all()

        changed = False
        for item in items:
            if item.date < today or (item.date == today and item.end_time <= now_time):
                item.status = 3
                changed = True

        if changed:
            db.commit()
    finally:
        db.close()


async def run_expire_scan():
    """每 60 秒扫一次过期的待审核预约"""
    while True:
        try:
            expire_pending_reservations()
        except Exception:
            # 单次扫描失败不能让整个后台任务退出
            import logging

            logging.getLogger("lab-agent").exception("过期预约扫描失败")
        await asyncio.sleep(60)
