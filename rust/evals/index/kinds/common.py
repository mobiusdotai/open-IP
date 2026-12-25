"""按工作类型出题的公用部分。材料全是编的。"""
import csv
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SEEDS, ANSWERS, EVALS = ROOT / "examples/index-kinds", ROOT / "evals/index-kinds-answers", ROOT / "evals"
FORMAT = ("金额和比例写数字、不加千分位，小数位数照题面，没说的金额保留两位；四舍五入都按 0.5 进位；日期写成 2026-11-03 这样；"
          "表头和行的顺序照题面，没有内容的格子空着。")
TAIL = ("materials/ 下的文件不要改。做完再写一份简短的说明，存成 reports/说明.md，写结论和要人确认的地方。")
CASES = []


def table(header, rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(header.split(","))
    w.writerows(rows)
    return out.getvalue()


def r2(x, n=2):
    """0.5 进位，先抹掉浮点误差。"""
    from decimal import ROUND_HALF_UP, Decimal
    return format(Decimal(repr(round(x, 9))).quantize(Decimal(1).scaleb(-n), ROUND_HALF_UP), "f")


def case(kind, name, role, files, question, answers=None, verify=None, gold=None):
    """`answers` 是要逐格对的表；`verify` 是在工作目录里跑的 Python 检查，`gold` 是它的参考答案（假模型用）。"""
    base = f"materials/{name}"
    for path, text in files.items():
        p = SEEDS / f"{kind}-{name}" / base / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    c = {"id": f"{kind}-{name}", "agent": f"{role}-1", "workspace_from": f"../examples/index-kinds/{kind}-{name}", "check_numbers": False,
         "question": f"用 {base}/ 下的材料。{question}\n{FORMAT if answers else ''}{TAIL}", "tools_any": ["read_file", "list_dir", "shell"],
         "unchanged": [f"{base}/{p}" for p in files]}
    home = ANSWERS / f"{kind}-{name}"
    home.mkdir(parents=True, exist_ok=True)
    if answers:
        c["expect_csv"] = []
        for f, text in answers.items():
            (home / f).write_text(text, encoding="utf-8")
            c["expect_csv"].append({"file": f"output/{f}", "answer": f"index-kinds-answers/{kind}-{name}/{f}"})
    if verify:
        c["verify"] = "python3 -I - <<'PY'\n" + verify.strip() + "\nPY"
        for f, text in gold.items():
            (home / f).write_text(text, encoding="utf-8")
    CASES.append(c)


def finish():
    head = "# 按工作类型出的题，由 evals/index/gen_kinds.py 生成，不要手改。材料全是编的。\n"
    (EVALS / "all-kinds.yaml").write_text(head + json.dumps({"cases": CASES}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(CASES), "道题")
