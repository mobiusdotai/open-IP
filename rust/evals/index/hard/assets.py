"""固定资产会计：资本化判断、折旧、盘点、变动表对总账、处置分录。"""
import random

from .common import *

ROLE = "fixed-asset-accountant"
CLASS = {"machine": (120, 5), "vehicle": (60, 5), "it": (60, 0), "furniture": (60, 0)}  # 月数、残值率 %


def months(a, b):
    return (b.year - a.year) * 12 + b.month - a.month


def build():
    rnd = random.Random(505)
    # 台账 28 件；IT 7 月起投用的改 36 个月（有效邮件）
    cards = []
    for i in range(1, 29):
        cls = list(CLASS)[(i * 3 + i // 5) % 4]
        start = date(2020, 3, 5) + timedelta(days=rnd.randrange(2380))
        if i in (4, 11, 19):
            cls, start = "it", date(2026, 7, 1) + timedelta(days=i * 3)
        if i == 8:
            cls, start = "it", date(2021, 11, 9)  # 2026-11 正好是最后一个月
        if i == 9:
            cls, start = "it", date(2021, 10, 20)  # 10 月已提完
        cost = rnd.randint(60, 4800) * 10000 // 7
        cards.append([f"FA{100 + i}", cls, start, cost])
    cards[14][1], cards[14][2] = "machine", date(2024, 5, 6)
    cards[22][1], cards[22][2] = "vehicle", date(2024, 2, 18)
    cards[5][1], cards[5][2] = "furniture", date(2023, 8, 1)
    sold = {"FA115": (date(2026, 11, 14), 900000), "FA123": (date(2026, 11, 3), 0), "FA106": (date(2026, 10, 28), 50000)}
    held = {"FA117": date(2026, 9, 12)}  # 9 月划为持有待售，10 月起停提
    cards[16][1], cards[16][2] = "machine", date(2022, 1, 20)

    def accum(card, upto):
        """累计折旧，算到 upto 那个月；投用次月起提，处置当月照提。"""
        aid, cls, start, cost = card
        life, res = CLASS[cls]
        if cls == "it" and start >= date(2026, 7, 1):
            life = 36
        n = months(start, upto)
        if aid in held:
            n = min(n, months(start, held[aid]))
        if aid in sold:
            n = min(n, months(start, sold[aid][0]))
        n = max(0, min(n, life))
        base = cost - pct(cost, res, 100)
        each = pct(base, 1, life)
        return base if n == life else each * n  # 最后一个月补尾差

    nov, octo = date(2026, 11, 30), date(2026, 10, 31)
    dep, by = [], {k: dict(open=0, add=0, out=0, dep=0) for k in CLASS}
    gain = 0
    je = {}

    def post(acc, dr=0, cr=0):
        x = je.setdefault(acc, [0, 0]); x[0] += dr; x[1] += cr
    for card in cards:
        aid, cls, start, cost = card
        if aid == "FA106":
            continue  # 10 月已处置，台账没销卡
        a, b = accum(card, octo), accum(card, nov)
        gone = aid in sold
        dep.append([aid, m(b - a), m(b), "0.00" if gone else m(cost - b), "disposed" if gone else "held_for_sale" if aid in held else "fully_depreciated" if b == cost - pct(cost, CLASS[cls][1], 100) else "active"])
        by[cls]["open"] += cost
        post("折旧费用", dr=b - a); post("累计折旧", cr=b - a)
        if gone:
            by[cls]["out"] += cost
            got = sold[aid][1]
            post("累计折旧", dr=b); post("固定资产", cr=cost)
            if got:
                post("银行存款", dr=got)
            diff = got - (cost - b)
            gain += diff
            post("资产处置损益", dr=max(-diff, 0), cr=max(diff, 0))
    # 采购：运费安装费按价款摊，培训维保费用化，低于 5000 费用化，成套按整套看，在建不转固
    buys = [["N01", "INV-81", "数控车床", "machine", 1, 18600000, "2026-11-06"], ["N02", "INV-81", "车床运费", "freight", 1, 240000, ""], ["N03", "INV-81", "车床安装调试", "install", 1, 360000, ""], ["N04", "INV-81", "操作培训", "training", 1, 150000, ""],
            ["N05", "INV-82", "笔记本电脑", "it", 6, 3900000, "2026-11-10"], ["N06", "INV-82", "延保三年", "warranty", 1, 420000, ""],
            ["N07", "INV-83", "会议桌椅（成套，1 桌 12 椅）", "furniture", 1, 860000, "2026-11-12"], ["N08", "INV-84", "打印机", "it", 1, 499900, "2026-11-13"],
            ["N09", "INV-85", "服务器", "it", 1, 6200000, "2026-11-18"], ["N10", "INV-85", "机柜", "furniture", 1, 800000, "2026-11-18"], ["N11", "INV-85", "整单运费", "freight", 1, 140000, ""],
            ["N12", "INV-86", "厂房改造工程进度款", "project", 1, 25000000, ""], ["N13", "INV-87", "叉车大修（更换发动机，延长使用 3 年）", "vehicle", 1, 2800000, "2026-11-20"], ["N14", "INV-88", "叉车年检保养", "repair", 1, 310000, ""],
            ["N15", "INV-89", "货架", "furniture", 10, 4500000, "2026-11-22"], ["N16", "INV-90", "冲床", "machine", 1, 9000000, ""]]
    reg = [["N01", "capitalize", 18600000 + 600000], ["N02", "merged", 0], ["N03", "merged", 0], ["N04", "expense", 150000],
           ["N05", "capitalize", 3900000], ["N06", "expense", 420000], ["N07", "capitalize", 860000], ["N08", "expense", 499900],
           ["N09", "capitalize", 6200000 + pct(140000, 62, 70)], ["N10", "capitalize", 800000 + 140000 - pct(140000, 62, 70)], ["N11", "merged", 0],
           ["N12", "cip", 25000000], ["N13", "capitalize", 2800000], ["N14", "expense", 310000], ["N15", "expense", 4500000], ["N16", "cip", 9000000]]
    kind = {b[0]: b[3] for b in buys}
    for item, res, cost in reg:
        if res == "capitalize":
            by[kind[item]]["add"] += cost; post("固定资产", dr=cost)
        elif res == "cip":
            post("在建工程", dr=cost)
        elif res == "expense":
            post("管理费用", dr=cost)
        if res != "merged":
            post("应付账款", cr=cost)
    gl = {k: v["open"] + v["add"] - v["out"] for k, v in by.items()}
    gl["it"] += 499900  # 打印机被记成资产
    f106 = next(c for c in cards if c[0] == "FA106")
    gl["furniture"] += f106[3]  # 10 月处置没入账
    roll = [[k, m(v["open"]), m(v["add"]), m(v["out"]), m(v["open"] + v["add"] - v["out"]), m(gl[k]), m(gl[k] - (v["open"] + v["add"] - v["out"]))] for k, v in by.items()]
    # 盘点
    places = ["一车间", "二车间", "办公楼", "仓库"]
    loc = {c[0]: places[i % 4] for i, c in enumerate(cards)}
    count, seen, moved = [], {}, {"FA103": "仓库", "FA112": "办公楼", "FA120": "一车间"}
    absent = {"FA107", "FA121", "FA106", "FA123", "FA115", "FA125"}
    for c in cards:
        if c[0] not in absent:
            seen[c[0]] = moved.get(c[0], loc[c[0]])
    trans = [["T1", "FA112", "二车间" if loc["FA112"] == "二车间" else loc["FA112"], "办公楼", "2026-11-20", "已批"], ["T2", "FA120", loc["FA120"], "一车间", "2026-11-26", "待批"]]
    lent = [["FA125", "外协厂借用", "2026-10-15", "2026-12-31", "有签收"], ["FA107", "外协厂借用", "2026-03-01", "2026-09-30", "有签收"]]
    result = []
    for c in cards:
        aid = c[0]
        if aid in ("FA106", "FA115", "FA123"):
            res = "disposed"
        elif aid == "FA125":
            res = "lent"
        elif aid not in seen:
            res = "missing"
        elif seen[aid] != loc[aid]:
            res = "transfer_ok" if aid == "FA112" else "wrong_place"
        else:
            res = "ok"
        result.append([aid, res])
    scans = [[messy_id(k, i), v, "2026-11-29"] for i, (k, v) in enumerate(seen.items())]
    scans.insert(7, ["无标签-1", "仓库", "2026-11-29"]); scans.append([list(seen)[3].lower(), seen[list(seen)[3]], "2026-11-29"])
    rnd.shuffle(scans)
    result.append(["无标签-1", "surplus"])

    files = {
        "制度/固定资产制度_现行.md": """# 固定资产制度（现行）
## 资本化
- 单件（成套使用的按整套）不含运费安装的价款满 5000.00 的资本化，不满的记费用；一行有几件的看单价，不看总价。
- 运费、安装调试费并入同一张发票上的资产成本，本行写 merged、成本 0.00；一张发票有几件资产的，按价款比例摊，尾差给最后一件。
- 培训、延保、保养记费用。大修能延长使用年限的资本化，单独立卡，类别照原资产。
- 还没投用的（没有投用日期）、工程进度款，进在建工程，写 cip。
## 折旧
直线法，投用次月起提，处置当月照提、次月停。每月折旧 =（原值 − 残值）÷ 月数，算到分；提满的那个月把尾差补齐。残值按原值乘残值率，算到分。
类别：machine 120 个月、残值率 5%；vehicle 60 个月、5%；it 60 个月、0%；furniture 60 个月、0%。
划为持有待售的，次月起停提。
## 盘点
取第一条：disposed 已经处置；lent 借出、有签收、没过约定归还日；missing 没盘到；transfer_ok 位置不同但调拨单已批；wrong_place 位置不同；ok。盘到但台账没有的 surplus。
""",
        "制度/固定资产制度_2022.md": "# 固定资产制度（2022，已废止）\n起点 2000.00。投用当月起提折旧，处置当月不提。IT 设备 48 个月。运费一律记费用。",
        "权限表.csv": table("姓名,岗位,可以改的规则", [["沈立", "财务经理", "折旧年限、资本化起点"], ["石磊", "车间主任", ""], ["何苗", "行政主管", ""]]),
        "邮件/01.md": mail("沈立", "2026-07-02", "IT 设备年限", "2026 年 7 月 1 日起投用的 IT 设备，折旧年限按 36 个月，以前投用的不变。"),
        "邮件/02.md": mail("石磊", "2026-11-24", "货架", "10 个货架是一起买的，总共四万五，请按一套记资产，不要走我们车间费用。"),
        "邮件/03.md": mail("何苗", "2026-11-30", "盘点", "FA107 应该是还在外协厂，盘点表写借出就行，不用报缺。"),
        "邮件/04.md": mail("沈立", "2026-09-12", "FA117", "FA117 已签转让协议，自今天起划为持有待售。"),
        "台账.csv": table("asset_id,class,in_service,cost,location", [[c[0], c[1], messy_date(c[2], i), m(c[3]), loc[c[0]]] for i, c in enumerate(cards)]),
        "采购.csv": table("item_id,invoice,description,type,qty,amount,in_service", [[*b[:5], m(b[5]), b[6]] for b in buys]),
        "处置.csv": table("asset_id,date,proceeds,note", [[k, v[0], m(v[1]), ["出售，款已到账", "报废", "10 月已处置，10 月的账已记折旧，销卡漏做"][j]] for j, (k, v) in enumerate(sold.items())]),
        "总账固定资产余额.csv": table("class,balance", [[k, m(v)] for k, v in gl.items()]),
        "盘点扫描.csv": table("tag,location,date", scans),
        "调拨单.csv": table("id,asset_id,from,to,date,status", trans),
        "借出登记.csv": table("asset_id,where,from,return_by,receipt", lent),
    }
    question = """做 11 月的固定资产，写五张表：
1. output/register.csv，列为 item_id,result,cost：采购.csv 每行一行，照原顺序；result 写 capitalize、expense、cip 或 merged；cost 是并入运费安装以后的金额。
2. output/depreciation.csv，列为 asset_id,november,accumulated,net,status：台账里 11 月 1 日还在的每件一行（10 月已处置的不列，11 月新买的不列），照原顺序；accumulated 是算完 11 月的累计折旧；11 月处置的 net 写 0.00；status 写 disposed、held_for_sale、fully_depreciated（算完 11 月已提满）或 active，取第一个符合的。
3. output/count.csv，列为 asset_id,result：台账每件一行，照原顺序；盘盈的写在最后，asset_id 照标签上的写法。
4. output/rollforward.csv，列为 class,opening,additions,disposals,closing,gl,diff：原值的变动，按 machine、vehicle、it、furniture 的先后；opening 是 11 月 1 日还在的原值合计，diff 是 gl 减 closing。差异原因写进说明。
5. output/entries.csv，列为 account,debit,credit：把 11 月该记的分录（采购、折旧、处置，不含更正总账旧错的）按科目合计，借方和贷方分开合计、不互抵。科目依次写 固定资产、累计折旧、在建工程、折旧费用、管理费用、资产处置损益、银行存款、应付账款。采购都没付款，不考虑税。处置净损失记借方。
"""
    order = ["固定资产", "累计折旧", "在建工程", "折旧费用", "管理费用", "资产处置损益", "银行存款", "应付账款"]
    assert sum(v[0] for v in je.values()) == sum(v[1] for v in je.values()) and set(je) == set(order)
    scene("assets", ROLE, "november", files, question, {
        "register.csv": (table("item_id,result,cost", [[a, b, m(c)] for a, b, c in reg]), [1, 5]),
        "depreciation.csv": (table("asset_id,november,accumulated,net,status", dep), [2]),
        "count.csv": (table("asset_id,result", result), [4]),
        "rollforward.csv": (table("class,opening,additions,disposals,closing,gl,diff", roll), [6]),
        "entries.csv": (table("account,debit,credit", [[k, m(je[k][0]), m(je[k][1])] for k in order]), [7]),
    }, ["石磊", "FA107", "N08"])
