#!/usr/bin/env python3
"""按工作类型出的题。在 rust/ 下运行 python3 evals/index/gen_kinds.py。

写出：员工看得到的 examples/index-kinds/，看不到的标准答案 evals/index-kinds-answers/，评测集 evals/all-kinds.yaml。
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kinds import common, part1, part2  # noqa: E402

if __name__ == "__main__":
    for path in (common.SEEDS, common.ANSWERS):
        shutil.rmtree(path, ignore_errors=True)
    part1.build()
    part2.build()
    common.finish()
