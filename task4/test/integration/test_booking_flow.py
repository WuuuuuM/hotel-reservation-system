"""Desti酒店预订系统跨模块集成测试。"""

from datetime import date, timedelta

import auth_service as auth
import booking_service as orders
import hotel_service as hotel
import staff_service as staff
import platform_service as admin


def test_booking_flow(demo_customer):
    """测试顾客预订、酒店审核及平台代取消完整流程。"""

    print()
    print("=" * 65)
    print("Desti酒店预订系统集成测试")
    print("=" * 65)

    # 第一步：顾客登录并准备工作人员及管理员账号

    user = auth.login(
        "test_customer",
        "TestPassword123"
    )

    assert user is not None, "顾客登录失败"

    assert user.id == demo_customer.id

    assert user.role == "customer"

    employee = staff.ensure_demo_staff_account()["user_id"]

    admin.ensure_platform_support()

    admin_a = auth.login(
        admin.DEMO_ADMIN_USERNAME,
        admin.DEMO_ADMIN_PASSWORD
    )

    admin_b = auth.login(
        admin.DEMO_REVIEWER_USERNAME,
        admin.DEMO_REVIEWER_PASSWORD
    )

    assert admin_a is not None
    assert admin_b is not None

    assert admin_a.id != admin_b.id

    print("[01 PASS] 顾客注册并登录成功")

    print("顾客账号：", user.username)
    print("管理员A：", admin_a.username)
    print("管理员B：", admin_b.username)

    # 第二步：确定住宿日期

    start = date.today() + timedelta(days=2)

    dates = [
        (start + timedelta(days=i)).isoformat()
        for i in range(3)
    ]

    print("入住日期：", dates[0])
    print("退房日期：", dates[2])
    print("住宿时长：2晚")

    # 查询指定日期的江景大床房

    def get_room(day_index):

        results = hotel.search_room_types(
            "上海",
            dates[day_index],
            dates[day_index + 1],
            2
        )

        return next(
            room for room in results
            if room["room_type_name"] == "江景大床房"
        )

    # 分别获取两晚的库存余量

    def get_inventory():

        return [
            get_room(i)["available_rooms"]
            for i in range(2)
        ]

    original_inventory = get_inventory()

    assert original_inventory == [6, 6]

    print(
        "[02 PASS] 酒店查询成功，初始库存：",
        original_inventory
    )

    # 第三步：创建顾客订单

    room_type_id = get_room(0)["room_type_id"]

    booking = orders.create_booking(
        user.id,
        room_type_id,
        dates[0],
        dates[2],
        2,
        "测试顾客",
        "13900000001"
    )

    number = booking.order_number

    assert number

    print("订单编号：", number)
    print("订单金额：", booking.total_amount)

    # 从数据库重新查询订单及库存，
    # 避免只检查创建订单时返回的旧对象。

    def check_order(label, expected_status, expected_rooms):

        customer_orders = orders.list_customer_bookings(
            user.id
        )

        current_order = next(
            order for order in customer_orders
            if order["order_number"] == number
        )

        current_inventory = get_inventory()

        assert current_order["status"] == expected_status

        assert current_inventory == [
            expected_rooms,
            expected_rooms
        ]

        print(
            label,
            "订单状态：",
            current_order["status"],
            "库存：",
            current_inventory
        )

    check_order(
        "[03 PASS] 顾客提交预订",
        "pending",
        5
    )

    # 第四步：酒店工作人员确认订单

    staff.decide_booking(
        employee,
        number,
        "confirmed"
    )

    check_order(
        "[04 PASS] 酒店确认订单",
        "confirmed",
        5
    )

    # 第五步：管理员A提交代取消申请

    admin.create_delegated_request(
        admin_a.id,
        number,
        "顾客行程发生变化，申请取消订单"
    )

    def get_request():

        requests = admin.list_delegated_requests(
            admin_b.id
        )

        return next(
            item for item in requests
            if item["order_number"] == number
        )

    request = get_request()

    request_id = request["id"]

    assert request["review_status"] == "pending"

    assert request["requested_by"] == admin_a.id

    check_order(
        "[05 PASS] 管理员A提交代取消申请",
        "confirmed",
        5
    )

    # 第六步：管理员A尝试自行审核

    try:

        admin.review_delegated_request(
            admin_a.id,
            request_id,
            "approved"
        )

    except PermissionError as error:

        assert "自己" in str(error)

        print("系统权限提示：", error)

    else:

        raise AssertionError(
            "系统错误地允许管理员审核自己的申请"
        )

    # 自审失败后，申请应当仍处于待复核状态

    assert get_request()["review_status"] == "pending"

    check_order(
        "[06 PASS] 系统成功阻止管理员自审",
        "confirmed",
        5
    )

    # 第七步：另一位管理员批准申请

    admin.review_delegated_request(
        admin_b.id,
        request_id,
        "approved"
    )

    reviewed_request = get_request()

    assert reviewed_request["review_status"] == "approved"

    assert reviewed_request["reviewed_by"] == admin_b.id

    check_order(
        "[07 PASS] 管理员B批准申请",
        "cancelled",
        6
    )

    # 第八步：验证操作日志

    all_logs = admin.list_operation_logs(
        admin_b.id
    )

    booking_logs = [
        log for log in all_logs
        if log["order_number"] == number
    ]

    cancel_count = sum(
        log["action"] == "admin_delegate_cancel_booking"
        for log in booking_logs
    )

    assert cancel_count == 1

    assert any(
        log["action"] == "review_delegated_request"
        and log["operator_name"] == admin_b.username
        for log in booking_logs
    )

    print("[08 PASS] 操作日志检查通过")

    print("该订单关联的日志数量：", len(booking_logs))

    print("实际执行代取消次数：", cancel_count)

    print()
    print("=" * 65)
    print("全部业务流程验证通过")
    print("参与模块数量：7")
    print("最终订单状态：已取消")
    print("最终库存：", get_inventory())
    print("双人复核机制：正常")
    print("操作日志记录：正常")
    print("=" * 65)
