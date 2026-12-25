#!/usr/bin/env python3
"""由各类活的实测通过率推算每个岗位的替代指数。

    python3 evals/index/kinds/score.py 岗位库.sqlite 结果目录 输出.json

指数 = 100 × Σ 职责权重 × 这类活的通过率 × 只靠文件能做完的份额。权重是 JD 提及率。泛词职责的提及率在别的岗位也一样高，当不了依据，
按本岗位其他职责的平均数算（index.py 是整条去掉，这里很多岗位去掉以后只剩一两条）；JD 份数薄的岗位，提及率往平均数收
（相当于多加 5 份平均的 JD）；职责还是草稿的岗位，各条同样重。
份额是 Claude 定的假设，不是测出来的：运维、排期、制图、方案这四类，题只考到出文件的那一半，按 0.5；要人出面的是 0；其余是 1。
"""
import json
import random
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).parents[1]), str(Path(__file__).parent)]
import index  # noqa: E402
from classify import KIND, kind  # noqa: E402

TESTED = {"check": "R", "calc": "C", "record": "E", "analyze": "A", "write": "W", "rules": "D", "code": "S", "ops": "I", "plan": "P", "draw": "G", "decide": "J"}
SHARE = {**dict.fromkeys(KIND, 1.0), "I": .5, "P": .5, "G": .5, "J": .5, "H": 0.0}
THIN = 5  # JD 薄的岗位，相当于多加几份平均的 JD


def load(root):
    """返回 {类: {题: [过没过, …]}}、花费、作废的。"""
    got, cost, void = defaultdict(lambda: defaultdict(list)), 0.0, []
    for path in sorted(Path(root).glob("*/*.json")):
        for c in json.loads(path.read_text(encoding="utf-8"))["cases"]:
            cost += c["cost_usd"]
            if any(w in (c.get("error") or "") for w in index.INFRA):
                void.append((c["id"], c["error"]))
                continue
            got[TESTED[c["id"].split("-")[0]]][c["id"]].append(bool(c["pass"]))
    return got, cost, void


def rates(got, rnd=None):
    """每类活的通过率：先算每道题的，再取平均。只有几道题，全对也不当成 100%，相当于多一道对一半的题。
    给了 rnd 就从同样依据的贝塔分布里抽一次，用来算区间；同一道题的几遍不当成几道题。"""
    out = {"H": 0.0}
    for k, cases in got.items():
        right = sum(sum(v) / len(v) for v in cases.values()) + .5
        out[k] = rnd.betavariate(right, len(cases) + 1 - right) if rnd else right / (len(cases) + 1)
    return out


def roles_from_db(path):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    duties = defaultdict(list)
    for d in db.execute("SELECT d.role_id, d.name, d.human_only, d.generic, d.origin, m.hits, m.sample FROM duties d "
                        "LEFT JOIN duty_mentions_all m USING (duty_id) ORDER BY d.role_id, d.seq"):
        duties[d[0]].append(d[1:])
    out = []
    for i, name, track, count, evidence, status in db.execute(
            "SELECT s.role_id, s.name_cn, r.track, s.jd_count, s.evidence, c.status FROM role_status s "
            "JOIN roles r USING (role_id) JOIN contexts c USING (role_id)"):
        rows = duties[i]
        solid = [d for d in rows if not d[2] and d[4] is not None]
        if status == "draft" or any(d[3] == "summarized" for d in rows) or not any(d[4] for d in solid):
            weights, basis = [1.0] * len(rows), "等权"
        else:
            mean = sum(d[4] / d[5] for d in solid) / len(solid)
            thin = 0 if evidence == "checked" else THIN
            weights = [(d[4] + thin * mean) / (d[5] + thin) if d in solid else mean for d in rows]
            basis = "JD 提及率，往平均收" if thin else "JD 提及率"
        mix = defaultdict(float)
        for d, w in zip(rows, weights):
            mix[kind(d[0], d[1])] += w / sum(weights)
        out.append({"id": i, "name": name, "track": track, "jd": count, "status": status, "weights": basis, "mix": mix,
                    "duties": [{"name": d[0], "kind": kind(d[0], d[1]), "w": round(100 * w / sum(weights), 1)} for d, w in zip(rows, weights) if w]})
    # 草稿岗位的职责只列了能做成文件的几条，几乎没标哪些要人出面。照同赛道其他岗位的平均数补上，不然分会虚高。
    human = defaultdict(list)
    for r in out:
        if r["status"] != "draft":
            human[r["track"]].append(r["mix"].get("H", 0.0))
            human[""].append(r["mix"].get("H", 0.0))
    for r in out:
        if r["status"] == "draft" and "H" not in r["mix"]:
            known = human.get(r["track"]) or human[""]
            h = sum(known) / len(known)
            r["mix"] = defaultdict(float, {"H": h, **{k: w * (1 - h) for k, w in r["mix"].items()}})
            for d in r["duties"]:
                d["w"] = round(d["w"] * (1 - h), 1)
            r["duties"].append({"name": "要人出面的部分（照同赛道岗位的平均数估的）", "kind": "H", "w": round(100 * h, 1)})
    return out


def index_of(m, rate, share=SHARE):
    return 100 * sum(w * rate[k] * share[k] for k, w in m.items())


def ranks(values):
    """同分同名次，按一位小数比。"""
    order = sorted((-round(v, 1) for v in values.values()))
    first = {}
    for i, v in enumerate(order, 1):
        first.setdefault(v, i)
    return {k: first[-round(v, 1)] for k, v in values.items()}


def main():
    db, root, dst = sys.argv[1:]
    got, cost, void = load(root)
    rate, roles = rates(got), roles_from_db(db)
    mixes = {r["id"]: r["mix"] for r in roles}
    value = {i: index_of(m, rate) for i, m in mixes.items()}
    place = ranks(value)
    rnd, spread, places = random.Random(1), defaultdict(list), defaultdict(list)
    for _ in range(400):
        again = rates(got, rnd)
        v = {i: index_of(m, again) for i, m in mixes.items()}
        for i, p in ranks(v).items():
            spread[i].append(v[i])
            places[i].append(p)
    cut = lambda xs, q: sorted(xs)[round(q * (len(xs) - 1))]  # noqa: E731
    # 份额是假设：四类按 0 和按 1 各算一遍，看名次会挪多少
    ends = [ranks({i: index_of(m, rate, {**SHARE, **dict.fromkeys("IPGJ", x)}) for i, m in mixes.items()}) for x in (0.0, 1.0)]
    rows = [{"id": r["id"], "role": r["name"], "track": r["track"], "jd": r["jd"], "status": r["status"], "rank": place[r["id"]], "index": round(value[r["id"]], 1),
             "low": round(cut(spread[r["id"]], .05), 1), "high": round(cut(spread[r["id"]], .95), 1),
             "rank_low": cut(places[r["id"]], .05), "rank_high": cut(places[r["id"]], .95),
             "mix": {k: round(100 * w, 1) for k, w in mixes[r["id"]].items()}, 
             "rank_share0": ends[0][r["id"]], "rank_share1": ends[1][r["id"]], "weights": r["weights"], "duties": r["duties"]} for r in roles]
    rows.sort(key=lambda r: (r["rank"], r["id"]))
    Path(dst).write_text(json.dumps({"rates": rate, "cases": got, "cost": cost, "void": void, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print({KIND[k]: round(v, 2) for k, v in rate.items()}, "花费", round(cost, 2), "作废", len(void))


if __name__ == "__main__":
    main()
