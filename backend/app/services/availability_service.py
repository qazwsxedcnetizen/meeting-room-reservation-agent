from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.lab import Lab
from app.models.reservation import Reservation


def _candidates(db, people):
    return db.query(Lab).filter(Lab.status == 1, Lab.capacity >= people).order_by(Lab.capacity, Lab.id)


def find_room_candidates(db: Session, people: int):
    if people < 1:
        raise ValueError("参会人数必须大于零")
    return _candidates(db, people).all()


def available_rooms(db, people, date, start, end):
    occupied = db.query(Reservation.id).filter(
        Reservation.lab_id == Lab.id, Reservation.date == date,
        Reservation.equipment_id.is_(None), Reservation.status.in_([0, 1]),
        Reservation.start_time < end, Reservation.end_time > start,
    ).exists()
    return _candidates(db, people).filter(
        or_(Lab.open_time.is_(None), Lab.open_time == "", Lab.open_time <= start),
        or_(Lab.close_time.is_(None), Lab.close_time == "", Lab.close_time >= end),
        ~occupied,
    ).all()
