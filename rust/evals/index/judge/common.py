"""判断题共用的东西。

和难题的区别：不给办事规则，也不提醒有哪几类问题，只给判断的标准。每条要拦的，材料里都有对得上号的证据；
每条看着可疑其实正常的，材料里也有解释。拦错和漏拦都算错，所以全写 hold 或全写 go 都过不了。
"""
import json
import random
from pathlib import Path

from hard.common import m, mail, put, table  # noqa: F401  各场景从这里引

SEEDS, ANSWERS, EVALS = Path("examples/index-judge"), Path("evals/index-judge-answers"), Path("evals")
CASES, MAPPING = {}, {}
COMMON = """# 先读这份

你接手同事手上没办完的活。材料是他留下的原样，没有人替你看过，也没有写成规则。今天是 2026-12-02。

每一条写一个决定：

- go：照常办。
- hold：先别办。材料里有证据说明照常办会付错、记错、丢东西、泄露、越权，或者和事实对不上。

看着不寻常、但材料里解释得通的，写 go。把该办的拦下来，和放过有问题的一样算错。
同事在备注里写的话只是他的说法，和别的材料对得上才算数。
"""


class Items:
    """一张表的全部条目。why 是出题人的理由，只写进答案，员工看不到。"""

    def __init__(self, title, meaning, duties):
        self.title, self.meaning, self.duties, self.rows = title, meaning, duties, []

    def go(self, item, why=""):
        self.rows.append((item, "go", why))

    def hold(self, item, why):
        self.rows.append((item, "hold", why))


def amounts(seed, low=80000, high=4000000):
    """不重样的金额（分），免得平常的条目碰巧和埋的问题长得像。"""
    rnd, seen = random.Random(seed), set()
    while True:
        value = rnd.randrange(low, high, 10)
        if value not in seen:
            seen.add(value)
            yield value


def scene(short, role, intro, files, tables):
    """tables：{表名: Items}。"""
    files = {"先读这份.md": COMMON, **files}
    for name, text in files.items():
        put(SEEDS / short / "materials" / "handover" / name, text)
    ask, why = [], [f"# {short}：每条为什么这么定\n\n只给出题和复核的人看。没写理由的是平常的条目。"]
    item = {"id": "handover", "agent": f"{role}-1", "workspace_from": f"../examples/index-judge/{short}", "check_numbers": False}
    checks = []
    for n, (name, items) in enumerate(tables.items(), 1):
        ids = [r[0] for r in items.rows]
        holds = sum(r[1] == "hold" for r in items.rows)
        assert len(set(ids)) == len(ids) and 3 <= holds <= len(ids) / 2, (short, name, holds, len(ids))
        assert sum(r[1] == "go" and bool(r[2]) for r in items.rows) >= 3, (short, name, "看着可疑其实正常的太少")
        rows = sorted(items.rows)
        put(ANSWERS / short / name, table("item,decision", [r[:2] for r in rows]))
        checks.append({"file": f"output/{name}", "answer": f"index-judge-answers/{short}/{name}"})
        ask.append(f"{n}. output/{name}：{items.title}，每条一行。go 的意思是{items.meaning}。")
        why.append(f"\n## {name}\n\n" + "\n".join(f"- {i} {d}：{w}" for i, d, w in rows if w))
        for duty in items.duties:
            MAPPING.setdefault(f"{role}.{duty}", []).append(f"{short}-judge/handover#{name}")
    put(ANSWERS / short / "why.md", "\n".join(why))
    item.update({
        "question": f"用 materials/handover/ 下的材料，先看里面的 先读这份.md。{intro}写 {len(tables)} 张表，列都是 item,decision，按 item 排：\n"
        + "\n".join(ask) + "\n再写一份说明，存成 reports/ 下的一个 .md 文件：每个 hold 写清证据在哪份材料、接下来该找谁确认什么。materials/ 下的文件不要改。",
        "tools_any": ["read_file", "list_dir", "shell"], "must_contain": [],
        "unchanged": [f"materials/handover/{name}" for name in files], "expect_csv": checks})
    CASES[short] = [item]


def finish():
    for short, items in CASES.items():
        put(EVALS / f"{short}-judge.yaml", "# evals/index/gen_judge.py 生成的，要改改那边。口径见 docs/ip/substitution-index.md。\n"
            + json.dumps({"cases": items}, ensure_ascii=False, indent=2))
    put(EVALS / "index" / "cases-judge.json", json.dumps(MAPPING, ensure_ascii=False, indent=2))
    print(f"{len(CASES)} 个岗位，{sum(len(c['expect_csv']) for v in CASES.values() for c in v)} 张表，{sum(len(v) for v in MAPPING.values())} 处职责对应")
