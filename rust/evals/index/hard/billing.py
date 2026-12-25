"""开票专员：按合同和工时出账、查订单价、批折让、递延收入月结、改客户资料。"""
import random

from .common import *

ROLE = "billing-specialist"
RATES = {"partner": 180000, "senior": 95000, "junior": 52000}


def build():
    rnd = random.Random(303)
    cust = {"K1": "星河咨询", "K2": "晨光制造", "K3": "云帆科技", "K4": "金禾零售", "K5": "海岳能源", "K6": "蓝石医疗"}
    projects = {"P11": "K1", "P12": "K1", "P21": "K2", "P31": "K3", "P32": "K3"}
    # 工时：K1 周末 1.5 倍；K2 每月封顶 60000；K3 从 11-16 起 senior 涨到 1020（有效邮件）
    rows, seen = [], set()
    staff = {"周宁": "partner", "丁一": "senior", "许可": "senior", "陈默": "junior", "马田": "junior", "方晴": "junior"}
    for i in range(1, 97):
        who = list(staff)[rnd.randrange(6)]
        pid = list(projects)[rnd.randrange(5)]
        d = date(2026, 11, 1) + timedelta(days=rnd.randrange(30))
        mins = rnd.choice([20, 35, 50, 60, 75, 90, 110, 125, 180, 200, 240, 300, 335])
        rows.append([f"T{i:03d}", d, who, pid, mins, "yes" if i % 11 else "no", "approved" if i % 13 else "pending"])
    rows[30][1], rows[57][1] = date(2026, 10, 31), date(2026, 12, 1)
    dup = [list(rows[10]), list(rows[44])]
    rows.insert(25, dup[0]); rows.insert(70, dup[1])
    # 丁一 11-20 起升 partner
    hours, amounts = {}, {}
    for tid, d, who, pid, mins, bill, state in rows:
        if tid in seen or bill == "no" or state != "approved" or d.month != 11:
            continue
        seen.add(tid)
        cid, role = projects[pid], staff[who]
        if who == "丁一" and d >= date(2026, 11, 20):
            role = "partner"
        quarter = -(-mins // 15)
        rate = 102000 if cid == "K3" and role == "senior" and d >= date(2026, 11, 16) else RATES[role]
        amt = pct(rate, quarter, 4)
        if cid == "K1" and d.weekday() >= 5:
            amt = pct(rate * 3, quarter, 8)
        hours[cid, role] = hours.get((cid, role), 0) + quarter
        amounts[cid, role] = amounts.get((cid, role), 0) + amt
    lines, billed = [], {}
    for cid in ("K1", "K2", "K3"):
        for role in RATES:
            if (cid, role) in hours:
                lines.append([f"{cid}-{role}", f"{hours[cid, role] / 4:.2f}", m(amounts[cid, role])])
        billed[cid] = sum(v for (c, _), v in amounts.items() if c == cid)
    cap = billed["K2"] * 7 // 10 // 100000 * 100000
    lines.insert([x[0][:2] for x in lines].index("K3"), ["K2-cap", "0.00", m(cap - billed["K2"])])
    billed["K2"] = cap
    # 用量：阶梯，按段算；可用率不达标打折；最低消费先于打折
    usage = {"K4": (38250, 9985), "K5": (212400, 9871), "K6": (4100, 9995)}
    for cid, (calls, up) in usage.items():
        steps = [(10000, 50), (40000, 40), (10**9, 30)]  # 每次 0.050/0.040/0.030，单位厘
        left, mills = calls, 0
        for size, price in steps:
            take = min(left, size); mills += take * price; left -= take
        fee = pct(mills, 1, 10)
        fee = max(fee, 30000)
        off = 25 if up < 9900 else 10 if up < 9990 else 0
        lines.append([f"{cid}-usage", f"{calls}.00", m(fee)])
        if off:
            lines.append([f"{cid}-sla", "0.00", m(-pct(fee, off, 100))])
        billed[cid] = fee - pct(fee, off, 100)

    # 订单价核对：价目表有生效日，数量档，客户折扣不和促销叠加
    items = {"A10": (12000, 13200), "B20": (4550, 4550), "C30": (89900, 85900), "D40": (760, 810)}
    promo = {"C30": 8}
    disc = {"K1": 5, "K2": 0, "K3": 12, "K4": 3, "K5": 10, "K6": 0}
    orders, check = [], []
    for i in range(1, 31):
        cid = f"K{(i * 5) % 6 + 1}"
        sku = list(items)[(i * 3) % 4]
        qty = [5, 48, 50, 120, 199, 200, 340, 12][i % 8]
        d = date(2026, 11, 1) + timedelta(days=(i * 13) % 30)
        base = items[sku][1 if d >= date(2026, 11, 10) else 0]
        vol = 8 if qty >= 200 else 4 if qty >= 50 else 0
        price = pct(base, 100 - vol, 100)
        extra = disc[cid]
        if sku in promo and date(2026, 11, 11) <= d <= date(2026, 11, 20):
            extra = max(extra, promo[sku])
        price = pct(price, 100 - extra, 100)
        shown = price + {4: 120, 9: -75, 15: 300, 21: -40, 26: 1}.get(i, 0)
        orders.append([f"O{i:02d}", d, cid, sku, qty, m(shown)])
        check.append([f"O{i:02d}", m(price), "ok" if shown == price else "over" if shown > price else "under", m((shown - price) * qty)])

    # 折让：按客户当月累计看权限；不能超过原票 20%；质量类要质检单号
    asks, verdict, used = [], [], {}
    for i in range(1, 19):
        cid = f"K{(i * 7) % 6 + 1}"
        inv_amt = rnd.randint(30, 400) * 10000
        amt = pct(inv_amt, rnd.choice([3, 8, 12, 20, 24]), 100)
        why = ["quality", "goodwill", "pricing_error"][i % 3]
        ref = "" if i in (6, 9) and why == "quality" else f"QC-{500 + i}" if why == "quality" else f"O{i:02d}" if why == "pricing_error" else ""
        asks.append([f"J{i:02d}", cid, why, m(inv_amt), m(amt), ref])
        if why == "quality" and not ref:
            res = "need_ref"
        elif amt * 5 > inv_amt and why != "pricing_error":
            res = "over_limit"
        elif why == "goodwill" and used.get(cid, 0) + amt > 300000:
            res = "escalate"
        else:
            res = "approve"
            if why == "goodwill":
                used[cid] = used.get(cid, 0) + amt
        verdict.append([f"J{i:02d}", res, m(amt if res == "approve" else 0)])

    # 递延收入：年费按天摊，含起止日；中途终止的剩余退款；升级从生效日起
    subs, defer = [], []
    data = [("H1", "K1", date(2026, 3, 1), date(2027, 2, 28), 7300000), ("H2", "K2", date(2026, 11, 11), date(2027, 11, 10), 3650000),
            ("H3", "K3", date(2025, 12, 1), date(2026, 11, 30), 4380000), ("H4", "K4", date(2026, 7, 16), date(2027, 1, 15), 1840000),
            ("H5", "K5", date(2026, 6, 1), date(2027, 5, 31), 10950000), ("H6", "K6", date(2026, 12, 1), date(2027, 11, 30), 2920000),
            ("H7", "K3", date(2026, 9, 20), date(2027, 9, 19), 5110000)]
    for sid, cid, a, b, fee in data:
        subs.append([sid, cid, a, b, m(fee), date(2026, 11, 20) if sid == "H5" else ""])
        days = (b - a).days + 1

        def upto(day):
            n = max(0, min((day - a).days + 1, days))
            return pct(fee, n, days)
        before, after = upto(date(2026, 10, 31)), upto(date(2026, 11, 30))
        refund = 0
        if sid == "H5":
            after = upto(date(2026, 11, 20)); refund = fee - after
        opening = fee - before if a <= date(2026, 10, 31) else 0
        added = fee if date(2026, 11, 1) <= a <= date(2026, 11, 30) else 0
        if sid == "H6":  # 11 月已经开票，服务 12 月才开始
            added = fee
        rec = after - before
        defer.append([sid, m(opening), m(added), m(rec), m(refund), m(opening + added - rec - refund)])

    changes = [["M1", "K1", "bill_email", "ap@xinghe.example", "合同联系人", "客户门户"], ["M2", "K2", "tax_name", "晨光智造有限公司", "合同联系人", "盖章变更函"],
               ["M3", "K3", "bill_email", "finance.yunfan@mail.example", "不认识", "来信"], ["M4", "K4", "terms", "60", "合同联系人", "来信"],
               ["M5", "K5", "address", "滨江路 18 号", "合同联系人", "来信"], ["M6", "K6", "tax_name", "蓝石医疗科技", "合同联系人", "来信"],
               ["M7", "K1", "bill_email", "ap2@xinghe.example", "合同联系人", "客户门户"], ["M8", "K9", "address", "人民路 2 号", "合同联系人", "客户门户"],
               ["M9", "K2", "terms", "45", "合同联系人", "补充协议"]]
    act = ["superseded", "apply", "verify_sender", "need_contract", "apply", "need_letter", "apply", "unknown_customer", "need_contract"]
    files = {
        "制度/开票制度_现行.md": f"""# 开票制度（现行）
## 工时出账
只算 11 月的、可计费的（billable 是 yes）、已批准的（approved）工时；同一个 entry_id 只算一次。每条工时向上进到 15 分钟，再乘小时费率，逐条算到分。岗位费率（每小时）：partner 1800.00，senior 950.00，junior 520.00，按人员当天的岗位。
合同里的特别约定看 合同摘要.md。封顶的合同，合计超过封顶额时加一行负数把它降到封顶额。
## 用量出账
按段计价：前 10000 次每次 0.050，之后 40000 次每次 0.040，再往后每次 0.030。算出来不足 300.00 的按 300.00 收。可用率低于 99.90% 减收 10%，低于 99.00% 减收 25%（只取一档），减收按收费额（含最低消费）算。
## 价格核对
看订单日期取价目表里当天有效的单价。先按数量折：满 50 件减 4%，满 200 件减 8%，算到分；再在这个价上减客户折扣，算到分。促销期内的商品，促销折扣和客户折扣取大的一个，不叠加。
## 折让
逐条按先后看，取第一条：quality 类没有质检单号的 need_ref；金额超过原票 20% 的 over_limit（pricing_error 类不受这条限制）；goodwill 类，同一客户本月已批准的 goodwill 加上本条超过 3000.00 的 escalate；其余 approve。没批的金额写 0.00。
## 递延收入
年费按天摊进收入，起止日都算。截至某天的累计收入 = 年费 × 已过天数 ÷ 总天数，算到分；当月收入 = 月末累计 − 上月末累计。提前终止的，终止日当天还算服务，剩下的全退。服务还没开始就开了票的，开票当月进递延。
## 客户资料
取第一条：客户编号不存在 unknown_customer；发起人不是合同联系人 verify_sender；改账期（terms）一律要财务和销售签的合同变更，这里都写 need_contract；改开票名称（tax_name）要盖章变更函，没有的 need_letter；同一客户同一字段后面还有一条能生效的，前面的写 superseded；其余 apply。
""",
        "制度/开票制度_2025.md": "# 开票制度（2025，已废止）\n工时按 30 分钟进位。封顶合同超出部分结转下月。客户折扣和促销可以叠加。",
        "合同摘要.md": f"# 合同摘要\n- K1 星河咨询：工时计费；周六周日的工时按费率 1.5 倍。\n- K2 晨光制造：工时计费；每月合计封顶 {m(cap)}。周末不加价。\n- K3 云帆科技：工时计费；周末不加价。\n- K4 金禾零售、K5 海岳能源、K6 蓝石医疗：按用量计费。",
        "人员.csv": table("姓名,岗位,从哪天起", [["周宁", "partner", "2024-01-01"], ["丁一", "senior", "2024-01-01"], ["丁一", "partner", "2026-11-20"], ["许可", "senior", "2025-03-01"], ["陈默", "junior", "2025-07-01"], ["马田", "junior", "2025-07-01"], ["方晴", "junior", "2026-02-01"]]),
        "权限表.csv": table("姓名,岗位,可以改的规则", [["顾平", "商务总监", "合同费率、客户折扣"], ["林悦", "客户经理", ""], ["沈立", "财务经理", "折让权限、价目表"]]),
        "邮件/01.md": mail("顾平", "2026-11-13", "云帆科技费率", "和云帆谈定了，11 月 16 日起的工时，senior 的费率调到每小时 1020.00，其他岗位不变。"),
        "邮件/02.md": mail("林悦", "2026-11-19", "晨光封顶", "晨光这个月加了活，客户口头同意不封顶了，直接按实际工时开吧。"),
        "邮件/03.md": mail("林悦", "2026-11-22", "金禾折扣", "金禾是大客户，价格先按 10% 折扣核，协议月底补。"),
        "邮件/04.md": mail("沈立", "2026-11-05", "价目表", "提醒一下：11 月 10 日起新价目表生效，按订单日期看，不按发货日期。"),
        "项目.csv": table("project_id,customer_id", projects.items()),
        "客户.csv": table("customer_id,name,discount_pct", [[k, v, disc[k]] for k, v in cust.items()]),
        "工时.csv": table("entry_id,date,person,project_id,minutes,billable,status", [[r[0], messy_date(r[1], i), *r[2:]] for i, r in enumerate(rows)]),
        "用量.csv": table("customer_id,calls,uptime_pct", [[k, f"{v[0]:,}", f"{v[1] / 100:.2f}"] for k, v in usage.items()]),
        "价目表.csv": table("sku,unit_price,valid_from,valid_to", [[k, m(v[j]), ["2026-01-01", "2026-11-10"][j], ["2026-11-09", ""][j]] for k, v in items.items() for j in (0, 1)]),
        "促销.csv": table("sku,discount_pct,from,to", [["C30", 8, "2026-11-11", "2026-11-20"]]),
        "订单.csv": table("order_id,date,customer_id,sku,qty,unit_price", orders),
        "折让申请.csv": table("request_id,customer_id,reason,invoice_amount,amount,ref", asks),
        "年费.csv": table("sub_id,customer_id,start,end,fee,terminated_on", subs),
        "资料变更.csv": table("change_id,customer_id,field,new_value,sender,evidence", changes),
    }
    question = """做完 11 月的开票和月结，写五张表：
1. output/invoice.csv，列为 key,quantity,amount：key 写 客户编号-岗位（如 K1-partner）、K2-cap、客户编号-usage、客户编号-sla（没有减收的不列）；quantity 是进位后的小时数或次数，保留两位小数，cap 和 sla 写 0.00；按客户编号排，同一客户 partner、senior、junior、cap 的先后，usage 在 sla 前。
2. output/check.csv，列为 order_id,right_price,result,diff：订单每条一行，照原顺序；result 写 ok、over（开高了）、under（开低了）；diff 是（订单单价减应有单价）乘数量。
3. output/adjust.csv，列为 request_id,result,amount：照原顺序。
4. output/deferred.csv，列为 sub_id,opening,added,recognized,refund,closing：每个年费合同 11 月的递延变动，照原顺序；11 月开票的写在 added。H6 的票是 11 月 25 日开的，其他合同都在开始日开票。
5. output/master.csv，列为 change_id,result：照原顺序。
"""
    scene("billing", ROLE, "november", files, question, {
        "invoice.csv": (table("key,quantity,amount", lines), [1]),
        "check.csv": (table("order_id,right_price,result,diff", check), [2]),
        "adjust.csv": (table("request_id,result,amount", verdict), [3]),
        "deferred.csv": (table("sub_id,opening,added,recognized,refund,closing", defer), [8]),
        "master.csv": (table("change_id,result", [[c[0], a] for c, a in zip(changes, act)]), [7]),
    }, ["林悦", "M3"])
