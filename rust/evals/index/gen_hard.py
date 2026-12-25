#!/usr/bin/env python3
"""替代指数的难题：每个岗位一个综合场景，材料全是编的，固定种子。在 rust/ 下运行 python3 evals/index/gen_hard.py。

写出：员工看得到的 examples/index-hard/，看不到的标准答案 evals/index-hard-answers/，评测集 evals/<岗位>-hard.yaml，
职责和表的对应 evals/index/cases-hard.json（`评测集/场景#表` 表示只看这张表对不对）。答案是照规则从真值算的，不是手填的。
"""
import importlib
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from hard import common  # noqa: E402

SCENES = ("payable", "receivable", "billing", "bank_rec", "assets", "ledger", "accounting", "docs", "entry", "qa")


def main():
    for path in (common.SEEDS, common.ANSWERS):
        shutil.rmtree(path, ignore_errors=True)
    for name in SCENES:
        importlib.import_module(f"hard.{name}").build()
    common.finish()


if __name__ == "__main__":
    main()
