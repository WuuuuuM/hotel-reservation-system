"""库存计算业务规则检查及测试输入复现。"""

import json
import sys
from pathlib import Path


TASK4 = Path(__file__).resolve().parents[2]


def load_inventory(version):
    """根据版本选择待测试的数据模型。"""

    if version == "original":
        code_dir = TASK4 / "project" / "code"

    elif version == "injected":
        code_dir = (
            TASK4 / "analyze" / "injected" / "code"
        )

    else:
        raise ValueError("未知的程序版本")

    sys.path.insert(0, str(code_dir))

    from models import DailyInventory

    return DailyInventory


def decode_input(data):
    """将输入数据转换为合理的库存组合。"""

    if len(data) != 2:
        return None

    total = data[0]

    booked = data[1] % (total + 1)

    return total, booked


def check_inventory(model, data):
    """调用真实库存模型并检查业务约束。"""

    values = decode_input(data)

    if values is None:
        return None

    total, booked = values

    inventory = model(
        id=1,
        room_type_id=1,
        stay_date="2026-12-18",
        total_rooms=total,
        booked_rooms=booked
    )

    actual = inventory.available_rooms

    expected = total - booked

    return {
        "total_rooms": total,
        "booked_rooms": booked,
        "expected": expected,
        "actual": actual,
        "passed": (
            0 <= actual <= total
            and actual == expected
        )
    }


def main():

    version = sys.argv[1]

    input_path = Path(sys.argv[2])

    model = load_inventory(version)

    data = input_path.read_bytes()

    result = check_inventory(model, data)

    if result is None:
        raise ValueError("测试输入应当包含两个字节")

    result["version"] = version

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=4
        )
    )

    if not result["passed"]:
        raise AssertionError("库存计算违反业务约束")


if __name__ == "__main__":
    main()
