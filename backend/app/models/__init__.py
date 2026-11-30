"""把所有模型都 import 一遍。

Base.metadata.create_all() 只会创建“已经注册到 Base 上”的表，
所以建表前必须保证每个模型文件都被执行过。
"""

from app.models.booking_offer import BookingOffer
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.models.reservation import Reservation
from app.models.user import User

__all__ = ["BookingOffer", "Equipment", "Lab", "Reservation", "User"]
