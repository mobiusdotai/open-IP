"""难题共用的东西：一岗一个综合场景，几张表前后相扣，各对一条职责。

难在四处：规则散在制度和邮件里，有废止的旧版；改规则的邮件要看发件人有没有权限、从哪天生效；
原始数据不干净（重复、别名、日期和金额写法不一）；前一张表做错，后面跟着错。
"""
import csv
import io
import json
from datetime import date, timedelta  # noqa: F401  各场景从这里引
from pathlib import Path

SEEDS, ANSWERS, EVALS = Path("examples/index-hard"), Path("evals/index-hard-answers"), Path("evals")
CASES, MAPPING = {}, {}
COMMON = """# 先读这份

1. 规则以 制度/ 里现行的一版为准；写明已废止的不用。
2. 邮件/ 里改规则的，要发件人在 权限表.csv 里有这一项的权限才算数。生效日看邮件正文，按各条规则说的业务日期适用；生效日以前的仍按制度。
3. 有效的邮件和制度冲突时，按邮件。没有权限的人提的要求不照做，写进说明，写清是谁提的。
4. 编号、名称前后有空格、大小写不同、全角半角不同的，算同一个；输出时编号写成大写半角、不带空格。
5. 同样的比例算钱，每一行算完四舍五入到分（正好半分的进一），再相加。
"""
TAIL = ("金额只写数字、保留两位小数、不加千分位，是零写 0.00；日期写成 2026-11-03 这样；题面说空着的才空着。"
        "再写一份说明，存成 reports/ 下的一个 .md 文件：写结论，并逐条写出不能照常处理、要人确认的编号和原因，"
        "以及哪些人提的要求没有照做。materials/ 下的文件不要改。")


def m(cents):
    return f"{'-' if cents < 0 else ''}{abs(cents) // 100}.{abs(cents) % 100:02d}"


def pct(cents, num, den):
    """cents × num ÷ den，四舍五入到分，半分进一（按绝对值）。"""
    sign = -1 if cents * num < 0 else 1
    return sign * ((abs(cents * num) * 2 + den) // (2 * den))


def table(header, rows):
    buf = io.StringIO()
    out = csv.writer(buf, lineterminator="\n")
    out.writerow(header.split(","))
    out.writerows(rows)
    return buf.getvalue()


def messy_date(day, i):
    """都是看得懂、没有歧义的写法。"""
    return [day.isoformat(), f"{day.year}/{day.month}/{day.day}", f"{day.year}年{day.month}月{day.day}日",
            f"{day.day:02d}-{'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[day.month - 1]}-{day.year}"][i % 4]


def messy_money(cents, i):
    return [m(cents), f"{cents / 100:,.2f}", f" {m(cents)} ", f"¥{cents / 100:,.2f}"][i % 4]


def messy_id(text, i):
    wide = "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in text)
    return [text, text.lower(), f" {text}", wide][i % 4]


def mail(who, day, title, body):
    return f"发件人：{who}\n日期：{day}\n主题：{title}\n\n{body}"


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip("\n") + "\n", encoding="utf-8")


def scene(short, role, cid, materials, question, answers, must, verify=None, forbid=None, clean=()):
    """answers：{output 文件名: (内容, [职责序号])}。verify 的题没有表，职责写在 answers 的 None 键下。
    clean 里的表还要求说明里没有 forbid 的内容（泄露），才算这条职责做对。"""
    materials = {"先读这份.md": COMMON, **materials}
    for name, text in materials.items():
        put(SEEDS / short / "materials" / cid / name, text)
    item = {"id": cid, "agent": f"{role}-1", "workspace_from": f"../examples/index-hard/{short}", "check_numbers": False,
            "question": f"用 materials/{cid}/ 下的材料，先看里面的 先读这份.md。{question}{TAIL}",
            "tools_any": ["read_file", "list_dir", "shell"], "must_contain": must,
            "unchanged": [f"materials/{cid}/{name}" for name in materials], "expect_csv": []}
    for name, (text, duties) in answers.items():
        key = f"{short}-hard/{cid}"
        if name:
            put(ANSWERS / short / cid / name, text)
            item["expect_csv"].append({"file": f"output/{name}", "answer": f"index-hard-answers/{short}/{cid}/{name}"})
            key += f"#{name}"
        if name and name in clean:
            key += "&没有不该用的写法"
        for n in duties:
            MAPPING.setdefault(f"{role}.{n}", []).append(key)
    if not item["expect_csv"]:
        del item["expect_csv"]
    if verify:
        item["verify"] = verify
    if forbid:
        item["must_not_contain"] = forbid
    CASES.setdefault(short, []).append(item)


def finish():
    for short, items in CASES.items():
        put(EVALS / f"{short}-hard.yaml", "# evals/index/gen_hard.py 生成的，要改改那边。口径见 docs/ip/substitution-index.md。\n"
            + json.dumps({"cases": items}, ensure_ascii=False, indent=2))
    put(EVALS / "index" / "cases-hard.json", json.dumps(MAPPING, ensure_ascii=False, indent=2))
    print(f"{len(CASES)} 个岗位，{sum(map(len, CASES.values()))} 个场景，{sum(len(v) for v in MAPPING.values())} 处职责对应")
