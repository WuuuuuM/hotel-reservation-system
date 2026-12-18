"""Desti酒店预订系统库存形式化验证。"""

from models import DailyInventory


def check_available_rooms(total: int, booked: int) -> int:
    """
    检查剩余房间数的计算是否符合业务规则。

    pre: total >= 0
    pre: booked >= 0
    pre: booked <= total
    post: __return__ >= 0
    post: __return__ <= total
    post: __return__ == total - booked
    """

    inventory = DailyInventory(
        id=1,
        room_type_id=1,
        stay_date="2026-12-18",
        total_rooms=total,
        booked_rooms=booked,
    )

    return inventory.available_rooms
