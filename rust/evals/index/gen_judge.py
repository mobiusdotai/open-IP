#!/usr/bin/env python3
"""替代指数的判断题：接手别人没办完的活，逐条定照常办还是先别办。材料全是编的。在 rust/ 下运行 python3 evals/index/gen_judge.py。

写出：员工看得到的 examples/index-judge/，看不到的标准答案和理由 evals/index-judge-answers/，评测集 evals/<岗位>-judge.yaml，
职责和表的对应 evals/index/cases-judge.json。
"""
import importlib
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from judge import common  # noqa: E402

SCENES = ("payable", "receivable", "billing", "bank_rec", "assets", "ledger", "accounting", "docs", "entry", "qa")


def main():
    for path in (common.SEEDS, common.ANSWERS):
        shutil.rmtree(path, ignore_errors=True)
    for name in SCENES:
        importlib.import_module(f"judge.{name}").build()
    common.finish()


if __name__ == "__main__":
    main()
