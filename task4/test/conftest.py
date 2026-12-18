"""Desti酒店预订系统公共测试配置。"""

import sys
from pathlib import Path

import pytest


# 定位实验四项目源代码
TASK4 = Path(__file__).resolve().parents[1]
CODE_DIR = TASK4 / "project" / "code"

sys.path.insert(0, str(CODE_DIR))

import database


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    """每条测试用例使用独立的临时数据库。"""

    data_folder = tmp_path / "data"
    data_folder.mkdir(exist_ok=True)

    database_file = data_folder / "test_hotel.db"

    monkeypatch.setattr(
        database,
        "DATA_FOLDER",
        data_folder
    )

    monkeypatch.setattr(
        database,
        "DATABASE_FILE",
        database_file
    )

    database.initialize_database()

    yield database_file


@pytest.fixture
def demo_hotel(isolated_database):
    """为需要酒店数据的测试准备演示酒店。"""

    from hotel_service import add_demo_data

    add_demo_data()

    return isolated_database


@pytest.fixture
def demo_customer(demo_hotel):
    """创建一名专门用于测试的顾客。"""

    from auth_service import register_customer

    return register_customer(
        "test_customer",
        "13900000001",
        "TestPassword123"
    )
