"""常见中文预约表达走可重复验证的业务流程，其他对话交给原有助手。"""
import re
import secrets
from datetime import date, datetime, time, timedelta

from app.common.exceptions import BusinessException
from app.models.booking_offer import BookingOffer
from app.schemas.reservation import ReservationCreateRequest
from app.services.availability_service import available_rooms
from app.services.reservation_service import create_reservation, lock_booking_writes

DIGITS = "零一二三四五六七八九"
NUM = r"(?:\d{1,4}|[零一二两三四五六七八九十]{1,3})"
DAY = r"今天|明天|后天|\d{4}-\d{2}-\d{2}"
CLOCK = rf"(?P<period>凌晨|早上|上午|中午|下午|晚上)?\s*(?P<hour>{NUM})(?:[:：](?P<minute>\d{{2}})|[点时](?:(?P<half>半)|(?P<cnminute>{NUM})分)?)"
EXAMPLE = "请把日期、开始时间、人数和时长放在一句话里，例如：明天下午三点，4 个人开会，开一小时。"
REFERENCE = re.compile(r"方案号：([0-9a-f]{16})$")
CONFIRM = {"确认", "确定", "确认预约", "确定预约", "就这间", "就这个"}
CANCEL = {"算了", "取消", "取消预约", "不订了", "不用了"}
SWITCH = {"换一间", "换一个", "重新选"}


class RequestDetailsError(ValueError):
    """可以直接展示给用户的补充信息提示。"""


def number(value):
    if value.isdecimal():
        return int(value)
    value = value.replace("两", "二")
    if "十" in value:
        tens, units = value.split("十")
        return (DIGITS.index(tens) if tens else 1) * 10 + (DIGITS.index(units) if units else 0)
    if len(value) != 1:
        raise ValueError
    return DIGITS.index(value)


def parse_request(message, now):
    day = re.search(DAY, message)
    count = re.search(rf"({NUM})\s*个?\s*(?:人|位)", message)
    duration = re.search(rf"(半|{NUM})\s*个?(半?)(小时|钟头|分钟)(半?)", message)
    clock = re.search(CLOCK, message)
    if not all((day, count, duration, clock)):
        raise RequestDetailsError(EXAMPLE)
    if len(re.findall(DAY, message)) != 1 or len(list(re.finditer(CLOCK, message))) != 1:
        raise RequestDetailsError("请提供一个明确的开始时间。" + EXAMPLE)
    offsets = {"今天": 0, "明天": 1, "后天": 2}
    label = day[0]
    target = now.date() + timedelta(days=offsets[label]) if label in offsets else date.fromisoformat(label)
    hour = number(clock["hour"])
    period = clock["period"]
    if period and not (1 <= hour <= 12):
        raise RequestDetailsError("请用 24 小时制，例如 15:00，或写“下午三点”。")
    if (period in ("下午", "晚上") and hour < 12) or (period == "中午" and hour <= 3):
        hour += 12
    if period == "凌晨" and hour == 12:
        hour = 0
    minute = 30 if clock["half"] else number(clock["minute"] or clock["cnminute"] or "0")
    start = datetime.combine(target, time(hour, minute))
    amount = duration[1]
    if duration[3] == "分钟":
        minutes = number(amount)
    else:
        minutes = 30 if amount == "半" else number(amount) * 60
        if duration[2] or duration[4]:
            minutes += 30
    people = number(count[1])
    if minutes <= 0 or people <= 0:
        raise RequestDetailsError("时长和参会人数都必须大于零。")
    end = start + timedelta(minutes=minutes)
    if start < now.replace(second=0, microsecond=0) or end.date() != target:
        raise RequestDetailsError("请选择尚未开始、当天结束的时段。")
    return people, target.isoformat(), start.strftime("%H:%M"), end.strftime("%H:%M")


def propose(db, user, people, day, start, end, *, prefix="", after_room=None):
    rooms = available_rooms(db, people, day, start, end)
    if after_room is not None:
        ids = [room.id for room in rooms]
        if after_room in ids:
            i = ids.index(after_room)
            rooms = rooms[i + 1:] + rooms[:i]
        if not rooms:
            return None
    if not rooms:
        db.commit()
        return prefix + f"{day} {start}–{end} 没有能坐下 {people} 人的空房，请换个时段。"
    room = rooms[0]
    offer = BookingOffer(token=secrets.token_hex(8), user_id=user.id, lab_id=room.id,
                         people=people, date=day, start_time=start, end_time=end,
                         expires=datetime.now() + timedelta(minutes=15))
    db.add(offer)
    token = offer.token
    answer = (f"{prefix}{room.name}（{room.capacity} 座），{day} {start}–{end}，共 {people} 人。"
              f"回复“确认”提交预约，也可以说“换一间”或“算了”。方案保留 15 分钟。\n方案号：{token}")
    db.commit()
    return answer


def booking_reply(db, user, messages):
    if not messages or messages[-1].role != "user":
        return None
    raw = messages[-1].content.strip()
    action = raw.rstrip("。！! ")
    previous = messages[-2] if len(messages) >= 2 else None
    reference = REFERENCE.search(previous.content.strip()) if previous and previous.role == "assistant" else None
    if action in CONFIRM | CANCEL | SWITCH:
        if not reference:
            return "已结束本次对话预约。" if action in CANCEL else "目前没有待确认的方案。" + EXAMPLE
        lock_booking_writes(db)
        offer = db.query(BookingOffer).filter_by(token=reference[1], user_id=user.id).with_for_update().first()
        if not offer:
            return "当前账号没有这份预约方案，请重新查询。"
        if offer.state == "booked":
            return f"该方案已经提交，预约编号 {offer.reservation_id}。可在“我的预约”查看状态。"
        if offer.state != "pending" or offer.expires <= datetime.now():
            return "该方案已结束或过期，请重新查询。"
        if action in CANCEL:
            offer.state = "cancelled"
            db.commit()
            return "好的，本次预约已取消。"
        args = (offer.people, offer.date, offer.start_time, offer.end_time)
        if action in SWITCH:
            offer.state = "replaced"
            replacement = propose(db, user, *args, after_room=offer.lab_id)
            if replacement:
                return replacement
            db.rollback()
            return "这个时段没有其他合适的会议室。\n" + previous.content.strip()
        rooms = available_rooms(db, *args)
        if not any(room.id == offer.lab_id for room in rooms):
            offer.state = "replaced"
            return propose(db, user, *args, prefix="原会议室已不可用，请重新选择。")
        try:
            result = create_reservation(db, user, ReservationCreateRequest(lab_id=offer.lab_id, date=offer.date,
                start_time=offer.start_time, end_time=offer.end_time), commit=False)
        except BusinessException as exc:
            offer.state = "expired"
            db.commit()
            return exc.message + "，请重新查询。"
        offer.state, offer.reservation_id = "booked", result.id
        db.commit()
        return f"已提交 {result.lab_name}，{result.date} {result.start_time}–{result.end_time}。预约编号 {result.id}，状态：待审核。"
    if not (re.search(DAY, raw) and re.search(r"开会|会议室|预约|个人|\d\s*人", raw)):
        return None
    try:
        args = parse_request(raw, datetime.now())
    except RequestDetailsError as exc:
        return str(exc)
    except (ValueError, OverflowError):
        return EXAMPLE
    return propose(db, user, *args)
