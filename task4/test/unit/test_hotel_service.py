"""酒店房型查询功能测试。"""

import sqlite3
from contextlib import closing
from datetime import date, timedelta

import pytest

from hotel_service import search_room_types


def get_dates():
    """使用相对于当天的日期，避免固定日期失效。"""

    start = date.today() + timedelta(days=1)
    end = start + timedelta(days=1)

    return start, end


def search(city="上海", guests=2):
    """使用默认住宿日期查询酒店。"""

    start, end = get_dates()

    return search_room_types(
        city,
        start.isoformat(),
        end.isoformat(),
        guests
    )


def room_names(results):
    """提取查询结果中的房型名称。"""

    return {
        room["room_type_name"]
        for room in results
    }


def get_room_id(db_path):
    """取得江景大床房对应的数据库编号。"""

    with closing(sqlite3.connect(db_path)) as conn:

        row = conn.execute(
            "SELECT id FROM room_types WHERE name = ?",
            ("江景大床房",)
        ).fetchone()

        assert row is not None

        return row[0]


def test_01_normal_search(demo_hotel):
    """UT01 正常搜索上海酒店。"""

    results = search()

    assert len(results) == 3

    assert all(
        room["city"] == "上海"
        for room in results
    )

    assert all(
        room["available_rooms"] == 6
        for room in results
    )


def test_02_unknown_city(demo_hotel):
    """UT02 搜索不存在的城市。"""

    results = search(city="不存在的测试城市")

    assert results == []


def test_03_zero_guests(demo_hotel):
    """UT03 入住人数不能为0。"""

    with pytest.raises(ValueError):
        search(guests=0)


def test_04_negative_guests(demo_hotel):
    """UT04 入住人数不能为负数。"""

    with pytest.raises(ValueError):
        search(guests=-1)


def test_05_exact_capacity(demo_hotel):
    """UT05 入住人数恰好达到双人房上限。"""

    results = search(guests=2)

    assert room_names(results) == {
        "江景大床房",
        "庭景双床房",
        "城景套房"
    }


def test_06_three_guests(demo_hotel):
    """UT06 三位顾客只能选择三人房。"""

    results = search(guests=3)

    assert room_names(results) == {
        "城景套房"
    }


def test_07_exceed_capacity(demo_hotel):
    """UT07 入住人数超过所有房型容量。"""

    results = search(guests=4)

    assert results == []


def test_08_same_date(demo_hotel):
    """UT08 入住和退房日期相同。"""

    start, _ = get_dates()

    with pytest.raises(ValueError):

        search_room_types(
            "上海",
            start.isoformat(),
            start.isoformat(),
            2
        )


def test_09_reversed_date(demo_hotel):
    """UT09 退房日期早于入住日期。"""

    start, end = get_dates()

    with pytest.raises(ValueError):

        search_room_types(
            "上海",
            end.isoformat(),
            start.isoformat(),
            2
        )


def test_10_invalid_date(demo_hotel):
    """UT10 输入错误的日期格式。"""

    _, end = get_dates()

    with pytest.raises(ValueError):

        search_room_types(
            "上海",
            "invalid-date",
            end.isoformat(),
            2
        )


def test_11_sold_out(demo_hotel):
    """UT11 已售罄房型不应出现在结果中。"""

    room_id = get_room_id(demo_hotel)
    start, _ = get_dates()

    with closing(sqlite3.connect(demo_hotel)) as conn:

        cursor = conn.execute(
            """
            UPDATE daily_inventory
            SET booked_rooms = total_rooms
            WHERE room_type_id = ?
              AND stay_date = ?
            """,
            (room_id, start.isoformat())
        )

        assert cursor.rowcount == 1
        conn.commit()

    results = search()

    assert len(results) == 2
    assert "江景大床房" not in room_names(results)


def test_12_stop_sales(demo_hotel):
    """UT12 停售中的房型不能被查询到。"""

    room_id = get_room_id(demo_hotel)
    start, end = get_dates()

    with closing(sqlite3.connect(demo_hotel)) as conn:

        conn.execute(
            """
            INSERT INTO stop_sales (
                room_type_id,
                start_date,
                end_date,
                reason
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                room_id,
                start.isoformat(),
                end.isoformat(),
                "自动化测试停售"
            )
        )

        conn.commit()

    results = search()

    assert len(results) == 2
    assert "江景大床房" not in room_names(results)


def test_13_two_night_price(demo_hotel):
    """UT13 连续入住两晚应正确累加价格。"""

    start, second_day = get_dates()

    end = start + timedelta(days=2)

    results = search_room_types(
        "上海",
        start.isoformat(),
        end.isoformat(),
        2
    )

    room = next(
        item for item in results
        if item["room_type_name"] == "江景大床房"
    )

    first_price = 688
    second_price = 688

    if start.weekday() >= 5:
        first_price += 50

    if second_day.weekday() >= 5:
        second_price += 50

    expected = first_price + second_price

    assert room["total_price"] == pytest.approx(expected)


def test_14_minimum_inventory(demo_hotel):
    """UT14 多晚住宿应取最少剩余库存。"""

    room_id = get_room_id(demo_hotel)

    start, second_day = get_dates()
    end = start + timedelta(days=2)

    with closing(sqlite3.connect(demo_hotel)) as conn:

        cursor = conn.execute(
            """
            UPDATE daily_inventory
            SET booked_rooms = 4
            WHERE room_type_id = ?
              AND stay_date = ?
            """,
            (room_id, second_day.isoformat())
        )

        assert cursor.rowcount == 1
        conn.commit()

    results = search_room_types(
        "上海",
        start.isoformat(),
        end.isoformat(),
        2
    )

    room = next(
        item for item in results
        if item["room_type_name"] == "江景大床房"
    )

    assert room["available_rooms"] == 2
