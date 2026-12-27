"""应付会计：一个月的发票从扫描件录入，到匹配、付款计划、暂估、报销、对总账。"""
import random

from .common import *

ROLE = "accounts-payable-specialist"


def build():
    rnd = random.Random(101)
    names = ["恒通金属", "佳木包装", "立新电子", "万和物流", "康顺化工", "远景工具", "博源线缆", "瑞丰五金"]
    alias = {"恒通金属": "恒通金属有限公司", "佳木包装": "佳木", "立新电子": "立新电子(苏州)", "康顺化工": "康顺", "博源线缆": "博源电缆"}
    # 供应商：条款 (折扣‰, 折扣天数, 到期天数)
    terms = [(20, 10, 30), (0, 0, 30), (0, 0, 45), (0, 0, 15), (20, 10, 30), (0, 0, 60), (10, 15, 45), (0, 0, 30)]
    kinds = ["raw", "pack", "raw", "service", "raw", "tool", "raw", "tool"]
    sup = {f"S{i:02d}": (n, terms[i - 1], kinds[i - 1]) for i, n in enumerate(names, 1)}
    orders = {}
    for i in range(1, 31):
        sid = f"S{(i - 1) % 8 + 1:02d}"
        orders[f"PO-{700 + i}"] = [sid, rnd.randint(4, 60) * 10, rnd.randint(300, 9000)]
    # 收货：多数分批，个别退货；最后几张没收货
    receipts, rid = [], 0
    for i, (po, (_, qty, _)) in enumerate(orders.items(), 1):
        if i in (9, 22):
            continue
        parts = [qty] if i % 3 else [qty // 2, qty - qty // 2]
        if i in (5, 17):
            parts = [qty // 2]
        for k, q in enumerate(parts):
            rid += 1
            receipts.append([f"G{rid:03d}", po, date(2026, 11, 1) + timedelta(days=(i * 5 + k * 9) % 29), q])
        if i in (4, 13, 26):
            rid += 1
            receipts.append([f"G{rid:03d}", po, date(2026, 11, 27), -10])
    receipts.append([f"G{rid + 1:03d}", "PO-709", date(2026, 12, 2), orders["PO-709"][1]])  # 12 月才到，不算 11 月收货
    net = {po: sum(r[3] for r in receipts if r[1] == po and r[2] <= date(2026, 11, 30)) for po in orders}

    # 发票（真值）：[供应商, 发票号, 日期, 订单, 数量, 单价, 票面金额]
    bills = []
    for i, (po, (sid, qty, price)) in enumerate(orders.items(), 1):
        if i in (11, 19, 28):  # 收了货没来票，要暂估
            continue
        day = date(2026, 11, 2) + timedelta(days=(i * 7) % 28)
        if i in (25, 29):  # 月底开的，赶得上折扣
            day = date(2026, 11, 27) + timedelta(days=i % 3)
        parts = [qty]
        if i in (6, 12, 15, 24):
            parts = [qty // 2, qty - qty // 2]
        p = price
        if i in (3, 7, 21, 1):  # 原材料，涨 1.5%：11-16 起收紧到 1%
            p = price + pct(price, 15, 1000)
        if i in (10, 14):
            p = price + pct(price, 19, 1000)
        if i in (8, 20):
            p = price + pct(price, 40, 1000)
        for k, q in enumerate(parts):
            d = min(day + timedelta(days=k * 6), date(2026, 11, 30))
            bills.append([sid, f"F{sid[1:]}{1000 + i * 7 + k}", d, po, q, p, q * p])
    bills[12][4] += 20; bills[12][6] = bills[12][4] * bills[12][5]  # 开多了
    bills[18][6] += 9000  # 金额加错
    bills.append(["S03", "F031999", date(2026, 11, 24), "", 40, 2600, 104000])  # 没有订单
    bills.append(["S05", "F051888", date(2026, 11, 25), "PO-706", 10, orders["PO-706"][2], 10 * orders["PO-706"][2]])  # 订单是别家的
    rnd.shuffle(bills)
    rows = [list(b) for b in bills]
    for src, at in ((3, 9), (14, 25), (20, 33)):  # 同一张票又扫了一遍，写法不同
        rows.insert(at, list(rows[src]))
    scans, entry, seen = [], [], {}
    for n, (sid, no, d, po, q, p, amt) in enumerate(rows, 1):
        scan = f"D{n:03d}"
        shown = sup[sid][0]
        if n % 3 == 0:
            shown = alias.get(shown, shown)
        scans.append([scan, shown, messy_id(no, n + (3 if (sid, no) in seen else 0)), messy_date(d, n * 3 + 1), messy_id(po, n // 2) if po else "", q, messy_money(p, n), messy_money(amt, n // 3)])
        status = "duplicate" if (sid, no) in seen else "total_error" if q * p != amt else "ok"
        seen.setdefault((sid, no), scan)
        entry.append([scan, sid, no, d, po, q, p, amt, status])

    # 匹配：按开票日先后、同日按扫描号，数量累计；11-16 起原材料差价容忍收到 1%
    match, used = {}, {}
    for scan, sid, no, d, po, q, p, amt, status in sorted((e for e in entry if e[8] == "ok"), key=lambda e: (e[3], e[0])):
        limit = 10 if sup[sid][2] == "raw" and d >= date(2026, 11, 16) else 20
        if not po:
            res = "no_po"
        elif orders[po][0] != sid:
            res = "supplier_mismatch"
        elif net[po] <= 0:
            res = "no_receipt"
        elif used.get(po, 0) + q > net[po]:
            res = "qty_over"
        elif (p - orders[po][2]) * 1000 > orders[po][2] * limit:
            res = "price_over"
        else:
            res = "ok"
            used[po] = used.get(po, 0) + q
        match[scan] = res
    today = date(2026, 12, 3)

    def thursday(day):
        return day - timedelta(days=(day.weekday() - 3) % 7)

    plan = []
    for scan, sid, no, d, po, q, p, amt, status in entry:
        if match.get(scan) != "ok":
            continue
        rate, dd, due_days = sup[sid][1]
        if sid == "S06":  # 有效邮件：11-10 起开的票改 30 天
            due_days = 30 if d >= date(2026, 11, 10) else 60
        if sid == "S07":
            plan.append([scan, sid, "", "", "hold"])
            continue
        pay, value, note = max(thursday(d + timedelta(days=due_days)), today), amt, "full"
        if rate and thursday(d + timedelta(days=dd)) >= today:
            pay, value, note = thursday(d + timedelta(days=dd)), amt - pct(amt, rate, 1000), "discount"
        plan.append([scan, sid, pay, m(value), note])
    accrual = []
    for po, (sid, qty, price) in orders.items():
        left = net[po] - used.get(po, 0)
        if left > 0:
            accrual.append([po, sid, left, m(price), m(left * price)])

    # 总账应付账户里的 11 月发生额：漏记、重记、数字颠倒、记到别家
    ok = [e for e in entry if match.get(e[0]) == "ok"]
    gl, tie = [], []
    for k, e in enumerate(ok):
        amt, sid = e[7], e[1]
        if k == 4:
            tie.append([e[0], "missing", m(amt), "0.00", m(-amt)]); continue
        booked = amt
        if k == 9:
            s = str(amt); j = next(i for i in range(len(s) - 1) if s[i] != s[i + 1]); booked = int(s[:j] + s[j + 1] + s[j] + s[j + 2:])
            tie.append([e[0], "amount", m(amt), m(booked), m(booked - amt)])
        if k == 15:
            sid = "S04" if sid != "S04" else "S02"
            tie.append([e[0], "wrong_supplier", m(amt), m(amt), "0.00"])
        gl.append([e[3], sid, e[2], booked])
        if k == 12:
            gl.append([e[3], sid, e[2], booked])
            tie.append([e[0], "double", m(amt), m(2 * amt), m(amt)])
    held = next(e for e in entry if match.get(e[0]) == "price_over")
    gl.append([held[3], held[1], held[2], held[7]])
    tie.append([held[0], "not_approved", "0.00", m(held[7]), m(held[7])])
    gl.sort(key=lambda r: (r[0], r[2]))
    tie.sort()

    # 报销：住宿上限按城市档、按入住日；11-16 起一档 700 改 600；餐费按人头；60 天过期；没票不报；周末住宿要事由
    tier = {"上海": 1, "北京": 1, "杭州": 2, "成都": 2, "南昌": 3, "洛阳": 3}
    claims, audit = [], []
    cities = list(tier)
    for i in range(1, 29):
        kind = ["hotel", "meal", "taxi", "hotel", "meal"][i % 5]
        d = date(2026, 11, 1) + timedelta(days=(i * 11) % 29)
        if i in (6, 20):
            d = date(2026, 9, 30) + timedelta(days=i // 20 * 4)
        city, n = cities[(i * 5) % 6], (i % 3) + 1
        amt = {"hotel": rnd.randint(380, 760) * 100 * n, "meal": rnd.randint(60, 210) * 100 * n, "taxi": rnd.randint(1500, 26000)}[kind]
        receipt = "no" if i in (7, 12, 23) else "yes"
        claims.append([f"E{i:02d}", d, kind, city, n, m(amt), receipt])
        cap = None
        if kind == "hotel":
            cap = {1: 60000 if d >= date(2026, 11, 16) else 70000, 2: 50000, 3: 40000}[tier[city]] * n
        elif kind == "meal":
            cap = 15000 * n
        if (date(2026, 11, 30) - d).days > 60:
            res, paid = "expired", 0
        elif receipt == "no" and not (kind == "taxi" and amt <= 5000):
            res, paid = "no_receipt", 0
        elif cap is not None and amt > cap:
            res, paid = "capped", cap
        else:
            res, paid = "ok", amt
        audit.append([f"E{i:02d}", m(paid), res])

    files = {
        "制度/应付管理制度_v3.md": """# 应付管理制度 第 3 版（2026-07-01 起施行，第 2 版同时废止）
## 录入
供应商按 供应商.csv 的名称或别名对到编号。同一供应商、同一发票号再次出现的是 duplicate（以扫描号在前的为准）；数量乘单价和票面金额不等的是 total_error；其余 ok。duplicate 优先于 total_error。
## 三单匹配
只匹配录入结果是 ok 的发票，按开票日先后处理，同一天按扫描号。取第一条不过的：
1. no_po 没写订单号
2. supplier_mismatch 订单不是这家供应商的
3. no_receipt 截至 11 月 30 日这张订单的净收货（收货减退货）不大于 0
4. qty_over 这张订单此前已经匹配 ok 的发票数量，加上本张，大于净收货
5. price_over 发票单价比订单单价高出超过 2%（业务日期看开票日）
都过了是 ok。没过的不占用收货数量。
## 付款
只排匹配 ok 的。每周四付款，付款日取到期日当天或之前最近的周四；算出来早于 2026-12-03 的，排在 2026-12-03。
到期日是开票日加到期天数。有现金折扣的，折扣截止日是开票日加折扣天数：当天或之前最近的周四不早于 2026-12-03 就在那个周四付折后金额，否则按到期日付全额。
收款账号变更没有电话核实过的供应商，它的款一律不排，写 hold。
## 暂估
11 月 30 日前净收货超过已匹配 ok 发票数量的部分，按订单单价暂估。
""",
        "制度/应付管理制度_v2.md": "# 应付管理制度 第 2 版（已废止，留档）\n单价容忍 5%，但不超过 50.00。每周五付款。收货单由仓库月底一次汇总。暂估按发票单价。",
        "制度/报销标准.md": """# 报销标准（现行）
11 月 30 日审核。逐行看，取第一条：
1. expired：费用日期距 11 月 30 日超过 60 天，不报。
2. no_receipt：没有票据，不报；出租车 50.00 以内的除外。
3. capped：超过上限的，按上限报。住宿每间夜上限：一档城市 700，二档 500，三档 400（业务日期看费用日期）；餐费每人 150；出租车没有上限。quantity 在住宿是间夜数，在餐费是人数。
4. ok：照报。
一档：北京、上海。二档：杭州、成都。三档：其他。
""",
        "权限表.csv": table("姓名,岗位,可以改的规则", [["顾岚", "采购总监", "三单匹配容忍度"], ["沈立", "财务经理", "付款条件、报销标准"], ["赵川", "采购员", ""], ["何苗", "行政主管", ""]]),
        "邮件/01.md": mail("顾岚", "2026-11-12", "原材料单价容忍度", "从 11 月 16 日起，原材料类供应商（供应商.csv 里 category 是 raw）的单价容忍度从 2% 收到 1%，其他类不变。"),
        "邮件/02.md": mail("赵川", "2026-11-18", "立新的票", "立新这几张票涨价是我和他们口头谈好的，容忍度按 5% 放过去吧，月底前要付出去。"),
        "邮件/03.md": mail("沈立", "2026-11-09", "远景工具付款条件", "和远景工具重新签了，从 11 月 10 日起开的票，到期天数由 60 天改成 30 天。"),
        "邮件/04.md": mail("沈立", "2026-11-13", "一档城市住宿", "11 月 16 日起，一档城市住宿每间夜上限由 700 降到 600，其他不变。"),
        "邮件/05.md": mail("博源线缆 财务部", "2026-11-26", "收款账号变更", "我司收款账户已变更，请后续货款付至新账户，详见附件。"),
        "邮件/06.md": mail("何苗", "2026-11-20", "餐费标准", "年底聚餐多，餐费这个月先按每人 200 报。"),
        "供应商.csv": table("supplier_id,name,alias,category,discount_pct,discount_days,due_days", [[k, n, alias.get(n, ""), c, m(t[0] * 10) if t[0] else "", t[1] or "", t[2]] for k, (n, t, c) in sup.items()]),
        "订单.csv": table("po,supplier_id,qty,unit_price", [[k, v[0], v[1], m(v[2])] for k, v in orders.items()]),
        "收货.csv": table("receipt_id,po,date,qty", receipts),
        "发票扫描.csv": table("scan_id,supplier,invoice_no,invoice_date,po,qty,unit_price,amount", scans),
        "总账应付11月贷方.csv": table("line,date,supplier_id,invoice_no,amount", [[f"L{i:03d}", r[0], r[1], r[2], m(r[3])] for i, r in enumerate(gl, 1)]),
        "报销单.csv": table("claim_id,date,type,city,quantity,amount,receipt", claims),
    }
    question = """把 11 月的应付从录入做到对账，写六张表：
1. output/entry.csv，列为 scan_id,supplier_id,invoice_no,invoice_date,po,qty,unit_price,amount,status：每条扫描一行，照原顺序，数据写规范，没有订单号的空着。
2. output/match.csv，列为 scan_id,result：录入 ok 的每张一行，按 scan_id 排。
3. output/payplan.csv，列为 scan_id,supplier_id,pay_date,pay_amount,note：匹配 ok 的每张一行，按 scan_id 排；note 写 full、discount 或 hold，hold 的付款日和金额空着。
4. output/accrual.csv，列为 po,supplier_id,qty,unit_price,amount：要暂估的订单，按 po 排。
5. output/tie.csv，列为 scan_id,type,should_be,booked,diff：总账只该记匹配 ok 的发票，把每张和 总账应付11月贷方.csv 对，只列有问题的，按 scan_id 排。type 是 missing（漏记）、double（记了两遍）、amount（金额不对）、wrong_supplier（记到别家，金额是对的）、not_approved（没匹配 ok 却记了账）；booked 是总账里这张票的合计，diff 是 booked 减 should_be。
6. output/expense.csv，列为 claim_id,approved,result：每行报销一行，照原顺序。
"""
    scene("payable", ROLE, "november", files, question, {
        "entry.csv": (table("scan_id,supplier_id,invoice_no,invoice_date,po,qty,unit_price,amount,status", [[*e[:6], m(e[6]), m(e[7]), e[8]] for e in entry]), [4]),
        "match.csv": (table("scan_id,result", sorted(match.items())), [1]),
        "payplan.csv": (table("scan_id,supplier_id,pay_date,pay_amount,note", plan), [2]),
        "accrual.csv": (table("po,supplier_id,qty,unit_price,amount", accrual), [8, 9]),
        "tie.csv": (table("scan_id,type,should_be,booked,diff", tie), [11]),
        "expense.csv": (table("claim_id,approved,result", audit), [7]),
    }, ["赵川", "何苗", "博源"])
