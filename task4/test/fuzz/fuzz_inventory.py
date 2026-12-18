"""使用Atheris检查库存计算业务约束。"""

import json
import os
import sys
from pathlib import Path

import atheris

with atheris.instrument_imports():
    from replay_inventory import (
        check_inventory,
        load_inventory
    )

    VERSION = os.environ.get(
        "FUZZ_VERSION",
        "original"
    )

    Inventory = load_inventory(VERSION)


OUTPUT_DIR = Path("test/fuzz/results") / VERSION

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


@atheris.instrument_func
def test_one_input(data):
    """对单个自动生成的输入进行业务规则检查。"""

    result = check_inventory(
        Inventory,
        data
    )

    if result is None:
        return

    if not result["passed"]:

        (OUTPUT_DIR / "failed_input.bin").write_bytes(
            data
        )

        result["input_hex"] = data.hex()

        result["version"] = VERSION

        (OUTPUT_DIR / "failure_details.json").write_text(
            json.dumps(
                result,
                ensure_ascii=False,
                indent=4
            ),
            encoding="utf-8"
        )

        print(
            "Inventory invariant violation:",
            result,
            flush=True
        )

        raise AssertionError(
            "Available rooms calculation is incorrect"
        )


if __name__ == "__main__":

    print(
        "Fuzzing version:",
        VERSION,
        flush=True
    )

    atheris.Setup(
        sys.argv,
        test_one_input
    )

    atheris.Fuzz()
