"""检查测试数据库是否独立。"""

from pathlib import Path
from contextlib import closing

import database


def test_database_isolation(isolated_database, tmp_path):

    database_path = Path(
        database.DATABASE_FILE
    ).resolve()

    temporary_path = tmp_path.resolve()

    assert database_path.is_relative_to(
        temporary_path
    )

    assert database_path == Path(
        isolated_database
    ).resolve()

    with closing(database.get_connection()) as conn:

        actual_path = conn.execute(
            "PRAGMA database_list"
        ).fetchone()[2]

    assert Path(actual_path).resolve() == database_path

    print("数据库隔离检查成功")
    print("测试数据库：", database_path)
