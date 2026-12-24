#!/usr/bin/env python3
"""替代指数：把 `ip eval --out` 的结果按岗位职责加权，算分、排名。口径见 docs/ip/substitution-index.md。

  python3 evals/index/index.py --roles evals/index/roles --runs 结果目录 [--runs 另一个] --out 输出目录
  python3 evals/index/index.py --db openip-jd.sqlite --cases cases.json --runs 结果目录 --out 输出目录
  python3 evals/index/index.py --db openip-jd.sqlite --emit-config ip.yaml --model glm/glm-5.4
  python3 evals/index/index.py --self-test

`--db` 从岗位数据库（openip-jd.sqlite）取岗位、职责和提及率；`--cases` 是 {职责 id: [评测集/题目 id]}，可以写几份，
后面的整条盖掉前面同一条职责的。`评测集/题目#表` 只看综合题里这一张表对不对（`&检查项` 表示这一项也要过）。
`--emit-config` 把库里每个岗位的上下文写成一份能给 `ip eval` 用的配置，员工 id 是 `<岗位 id>-1`。

结果文件要叫 `<评测集>*.json`，或放在 `<评测集>` 目录下（日期前缀不管），比如 finance-smoke/run1.json。
评测集的名字以 -smoke、-index、-hard 或 -judge 结尾。
不用装任何包，不调模型。
"""
import argparse
import csv
import json
import math
import re
import sqlite3
import sys
from pathlib import Path

RANK_LINE = 0.70  # 实测覆盖到这么多职责权重才上榜
MIN_RUNS = 2  # 每题至少跑几遍才上榜
# 这类失败是网络或预算的事，不是员工做错：不计分，要补跑。用满步数、超时没做完照旧算没过。
INFRA = ("网络错误", "今天的模型费用已达上限")
# 不带上下文的员工不知道小节叫什么，比上下文提升时两边都不看这一项。
FORMAT_ONLY = {"报告结构齐全"}


def wilson(k, n, z=1.96):
    """通过率的 95% 区间，题次少时很宽。"""
    if n == 0:
        return 0.0, 0.0
    p, d = k / n, 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def table_failures(checks, part):
    """综合题里的一张表：这张表要对，材料没被改，本轮正常结束，`&` 后面点名的检查也要过。"""
    name, *extra = part.split("&")
    needed = {"本轮正常结束", "不许改的文件没改", *extra}
    failed = [c["name"] for c in checks if c["name"] in needed and not c["pass"]]
    # 检查的 detail 是 `output/表名`，不对时后面跟着 `：` 和差别
    mine = [c for c in checks if c["name"] == "表格和标准答案一致" and c["detail"].split("：")[0] == f"output/{name}"]
    return failed + ([] if mine and all(c["pass"] for c in mine) else ["表格和标准答案一致"])


def load_runs(dirs, parts=()):
    """返回 (记录, 补跑清单)。一条记录是一道题的一遍；`parts` 是用到的 `评测集/题目#表`，每张表另算一条。"""
    rows, skipped = [], []
    for root in dirs:
        root = Path(root)
        if not root.is_dir():
            sys.exit(f"找不到结果目录 {root}")
        for path in sorted(root.rglob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or "cases" not in data:
                continue
            match = re.search(r"([a-z][a-z-]*-(?:smoke|index|hard|judge))", f"{path.parent.name}/{path.name}")
            if not match:
                sys.exit(f"看不出 {path} 是哪个评测集的结果")
            for case in data["cases"]:
                key = f"{match[1]}/{case['id']}"
                error = case.get("error") or ""
                if any(word in error for word in INFRA):
                    skipped.append((key, str(path), error))
                    continue
                tables = [p for p in parts if p.split("#")[0] == key]
                for part in tables or [key]:
                    failed = (table_failures(case["checks"], part.split("#")[1]) if tables
                              else [c["name"] for c in case["checks"] if not c["pass"]])
                    rows.append({
                        "key": part,
                        "bare": bool(data.get("bare")),
                        "model": case["model"],
                        "pass": not failed,
                        "work": not set(failed) - FORMAT_ONLY,
                        "cost": case["cost_usd"] / max(len(tables), 1),  # 综合题的花费平摊到各张表
                    })
    return rows, skipped


def score(role, rows, field="pass"):
    """100 × Σ 职责权重 × 该职责的通过率。没有题的、只能由人做的职责按 0 算。"""
    total = sum(d["jd_rate"] for d in role["duties"])
    out = {"index": 0.0, "low": 0.0, "high": 0.0, "covered": 0.0, "human": 0.0, "min_runs": None}
    for duty in role["duties"]:
        weight = duty["jd_rate"] / total
        if duty.get("human"):
            out["human"] += weight
            continue
        by_case = {key: [r[field] for r in rows if r["key"] == key] for key in duty["cases"]}
        if not by_case or not all(by_case.values()):
            continue  # 有一道题没跑过，这条职责就算没测
        out["covered"] += weight
        # 一条职责有几道题时，每道题同样重，不因为哪道多跑了几遍就偏过去。
        out["index"] += weight * sum(sum(v) / len(v) for v in by_case.values()) / len(by_case)
        passed, runs = sum(sum(v) for v in by_case.values()), sum(len(v) for v in by_case.values())
        low, high = wilson(passed, runs)
        out["low"] += weight * low
        out["high"] += weight * high
        fewest = min(len(v) for v in by_case.values())
        out["min_runs"] = fewest if out["min_runs"] is None else min(out["min_runs"], fewest)
    for key in ("index", "low", "high"):
        out[key] *= 100
    return out


def roles_from_db(path, cases):
    """职责清单来自岗位数据库。只有 `checked` 的岗位排名次；清单还是归纳草稿的，各条职责同样重。"""
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    known, roles = set(), []
    for role_id, name, count, evidence in db.execute(
            "SELECT role_id, name_cn, jd_count, evidence FROM role_status ORDER BY rank").fetchall():
        checked = evidence == "checked"
        duties = db.execute(
            "SELECT d.duty_id, d.name, d.human_only, d.generic, m.hits, m.sample FROM duties d "
            "LEFT JOIN duty_mentions_all m USING (duty_id) WHERE d.role_id = ? ORDER BY d.seq", (role_id,)).fetchall()
        known.update(d[0] for d in duties)
        by_jd = db.execute("SELECT COUNT(*) FROM duties WHERE role_id = ? AND origin = 'summarized'", (role_id,)).fetchone()[0] == 0
        # 泛词职责（“改进流程”“跨部门协作”）的提及率在别的岗位也一样高，当不了权重；一次没提到的权重是 0。
        used = [d for d in duties if not (by_jd and (d[3] or not d[4]))]
        roles.append({
            "id": role_id, "name": name, "draft": "" if checked else "真实 JD 份数不足或公司太集中",
            "weights": f"{count} 份 JD" if by_jd else "等权（JD 不够）",
            "generic": len(duties) - len(used),
            "duties": [{"id": d[0], "name": d[1], "jd_rate": d[4] / d[5] if by_jd else 1.0,
                        "human": bool(d[2]), "cases": [] if d[2] else cases.get(d[0], [])} for d in used]})
    if unknown := set(cases) - known:
        sys.exit(f"cases 里有数据库没有的职责：{'、'.join(sorted(unknown))}")
    return roles


def emit_config(path, out, model, max_steps=24):
    """JSON 也是合法的 YAML。端点只写 GLM，用别的模型自己加一段 endpoints。"""
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    rows = db.execute("SELECT r.role_id, r.name_cn, c.body FROM roles r JOIN contexts c USING (role_id) "
                      "ORDER BY r.rank, c.market").fetchall()
    if len({r[0] for r in rows}) != len(rows):
        sys.exit("有岗位存了几个市场的上下文，还没定用哪一份")
    config = {
        "data_dir": "./data", "utc_offset": "+08:00", "max_steps": max_steps, "sandbox": {"mode": "bubblewrap", "network": False},
        "memory": {"enabled": False},  # 题和题之间不许互相提示
        "endpoints": {"glm": {"base_url": "https://open.bigmodel.cn/api/paas/v4", "api_key_env": "GLM_API_KEY",
                              "prices": {"glm-5.4": {"input": 1.40, "cached_input": 0.26, "output": 4.40}}}},
        "roles": [{"id": i, "name": n, "description": b, "budget_per_day_usd": 5, "model": {"default": model}}
                  for i, n, b in rows],
        "agents": [{"id": f"{i}-1", "role": i, "name": n} for i, n, _ in rows],
    }
    Path(out).write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"写了 {len(rows)} 个岗位到 {out}")


def check_role(role):
    ids = [d["id"] for d in role["duties"]]
    if len(ids) != len(set(ids)):
        sys.exit(f"{role['id']}：职责 id 重复")
    for duty in role["duties"]:
        if not (isinstance(duty["jd_rate"], (int, float)) and 0 < duty["jd_rate"] <= 1):
            sys.exit(f"{role['id']}/{duty['id']}：jd_rate 要在 0 到 1 之间，没有真实提及率的职责先别写进来")
        if duty.get("human") and duty["cases"]:
            sys.exit(f"{role['id']}/{duty['id']}：只能由人做的职责不该有题")


def board(roles, rows):
    result = []
    for role in roles:
        check_role(role)
        keys = {k for d in role["duties"] for k in d["cases"]}
        mine = [r for r in rows if r["key"] in keys]
        injected = [r for r in mine if not r["bare"]]
        bare = [r for r in mine if r["bare"]]
        s = score(role, injected)
        with_ctx, without = score(role, injected, "work"), score(role, bare, "work")
        # 两边测过的职责一样才比得出提升。
        comparable = bare and abs(with_ctx["covered"] - without["covered"]) < 1e-9
        models = sorted({r["model"] for r in injected})
        reasons = []
        if role.get("draft"):
            reasons.append(role["draft"])
        if s["covered"] < RANK_LINE - 1e-9:
            reasons.append(f"实测只覆盖 {s['covered']:.0%} 的职责")
        if (s["min_runs"] or 0) < MIN_RUNS:
            reasons.append(f"有题没跑满 {MIN_RUNS} 遍")
        if len(models) > 1:
            reasons.append("混了几个模型")
        result.append({
            "id": role["id"], "name": role["name"], **s,
            "tested": s["index"] / s["covered"] if s["covered"] else None,
            "lift": with_ctx["index"] - without["index"] if comparable else None,
            "runs": len(injected),
            "cost": sum(r["cost"] for r in injected) / len(injected) if injected else None,
            "model": "、".join(models), "weights": role.get("weights") or f"{role.get('jd_sample', '?')} 份 JD", "not_ranked": "；".join(reasons),
        })
    result.sort(key=lambda r: (bool(r["not_ranked"]), not r["runs"], -r["index"], r["id"]))
    rank = 0
    for i, row in enumerate(result):
        if row["not_ranked"]:
            row["rank"] = None
            continue
        if i == 0 or round(row["index"], 1) != round(result[i - 1]["index"], 1):
            rank = i + 1  # 同分同名次
        row["rank"] = rank
    return result


def markdown(result, skipped):
    show = lambda v, f: "—" if v is None else format(v, f)
    lines = ["| 名次 | 岗位 | 替代指数 | 95% 区间 | 已测部分得分 | 实测覆盖 | 只能由人 | 上下文提升 | 题次 | 每题花费（美元） | 模型 | 权重依据 | 没上榜的原因 |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in result:
        if not r["runs"]:
            continue
        lines.append(f"| {show(r['rank'], 'd')} | {r['name']} | {r['index']:.1f} | {r['low']:.1f}–{r['high']:.1f} | "
                     f"{show(r['tested'], '.1f')} | {r['covered']:.0%} | {r['human']:.0%} | {show(r['lift'], '+.1f')} | "
                     f"{r['runs']} | {show(r['cost'], '.3f')} | {r['model'] or '—'} | {r['weights']} | {r['not_ranked'] or ''} |")
    if untested := sum(not r["runs"] for r in result):
        lines += ["", f"另有 {untested} 个岗位还没有测过，没有列出。"]
    if skipped:
        lines += ["", "没计分、要补跑的（网络或预算原因）：", ""]
        lines += [f"- {key}（{Path(path).name}）：{error}" for key, path, error in skipped]
    return "\n".join(lines) + "\n"


def self_test():
    role = {"id": "r", "name": "测", "duties": [
        {"id": "a", "name": "a", "jd_rate": 0.8, "cases": ["x-smoke/1"]},
        {"id": "b", "name": "b", "jd_rate": 0.4, "cases": ["x-smoke/2", "x-smoke/3"]},
        {"id": "c", "name": "c", "jd_rate": 0.2, "cases": []},
        {"id": "d", "name": "d", "jd_rate": 0.2, "cases": [], "human": True}]}
    row = lambda k, ok, bare=False, work=None: {"key": f"x-smoke/{k}", "bare": bare, "model": "m", "pass": ok,
                                                "work": ok if work is None else work, "cost": 0.1}
    runs = [row(1, True), row(1, False), row(2, True), row(2, True), row(3, False), row(3, False), row(3, False)]
    # 权重 0.5、0.25、0.125、0.125：0.5×1/2 + 0.25×(1+0)/2 = 0.375
    r = board([role], runs)[0]
    assert abs(r["index"] - 37.5) < 1e-9 and abs(r["covered"] - 0.75) < 1e-9 and abs(r["human"] - 0.125) < 1e-9
    assert r["rank"] == 1 and r["lift"] is None and r["low"] < r["index"] < r["high"]
    # 少一道题没跑：整条职责算没测，不上榜
    r = board([role], [x for x in runs if x["key"] != "x-smoke/3"])[0]
    assert abs(r["index"] - 25) < 1e-9 and r["rank"] is None
    # 只差小节名的不拉低不带上下文那边
    r = board([role], runs + [row(1, False, True, True), row(2, False, True), row(3, False, True)])[0]
    assert abs(r["lift"] - (37.5 - 50)) < 1e-9
    assert board([role], [])[0]["rank"] is None
    # 同分同名次，下一名跳号
    ranks = [x["rank"] for x in board([dict(role, id=i) for i in "pqr"], runs)]
    assert ranks == [1, 1, 1], ranks
    assert wilson(0, 0) == (0.0, 0.0)
    checks = [{"name": "本轮正常结束", "pass": True, "detail": ""}, {"name": "没有不该用的写法", "pass": False, "detail": "出现了：x"},
              {"name": "表格和标准答案一致", "pass": True, "detail": "output/a.csv"}, {"name": "表格和标准答案一致", "pass": False, "detail": "output/b.csv：少了 1 这一行"}]
    assert not table_failures(checks, "a.csv") and table_failures(checks, "b.csv") and table_failures(checks, "没写的.csv")
    assert table_failures(checks, "a.csv&没有不该用的写法") == ["没有不该用的写法"]
    print("自测通过")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--roles", type=Path)
    parser.add_argument("--db", type=Path)
    parser.add_argument("--cases", type=Path, action="append", default=[])
    parser.add_argument("--max-steps", type=int, default=24, help="和 --emit-config 一起用；综合题用 80")
    parser.add_argument("--emit-config", type=Path)
    parser.add_argument("--model", default="glm/glm-5.4")
    parser.add_argument("--runs", action="append", default=[])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.emit_config:
        if not args.db:
            parser.error("--emit-config 要和 --db 一起写")
        return emit_config(args.db, args.emit_config, args.model, args.max_steps)
    if not ((args.roles or (args.db and args.cases)) and args.runs and args.out):
        parser.error("要写 --roles（或 --db 加 --cases）、--runs、--out")
    if args.db:
        cases = {}
        for path in args.cases:
            cases.update(json.loads(path.read_text(encoding="utf-8")))
        roles = roles_from_db(args.db, cases)
    else:
        roles = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(args.roles.glob("*.json"))]
    parts = sorted({key for role in roles for duty in role["duties"] for key in duty["cases"] if "#" in key})
    rows, skipped = load_runs(args.runs, parts)
    result = board(roles, rows)
    args.out.mkdir(parents=True, exist_ok=True)
    text = markdown(result, skipped)
    (args.out / "leaderboard.md").write_text(text, encoding="utf-8")
    with open(args.out / "leaderboard.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["rank", *[k for k in result[0] if k != "rank"]])
        writer.writeheader()
        writer.writerows(result)
    print(text)


if __name__ == "__main__":
    main()
