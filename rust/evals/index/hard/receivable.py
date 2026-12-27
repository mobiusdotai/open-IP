"""应收会计：回款核销、账龄、对账单、扣款争议、授信和坏账，后面几张都要用核销后的余额。"""
import random

from .common import *

ROLE = "accounts-receivable-specialist"
END = date(2026, 11, 30)


def build():
    rnd = random.Random(202)
    names = ["海川贸易", "明德商行", "同福超市", "远山百货", "北辰连锁", "新禾食品", "嘉禾超市", "东港批发"]
    alias = {"海川贸易": "海川", "明德商行": "明德", "同福超市": "TONGFU", "北辰连锁": "北辰连锁总部", "嘉禾超市": "嘉禾", "东港批发": "东港"}
    terms = [30, 30, 45, 15, 30, 60, 30, 30]
    fifo = {"C04", "C08"}  # 合同约定先付旧账
    limits = [6000000, 2500000, 4000000, 1500000, 5000000, 2600000, 2500000, 1000000]
    cust = {f"C{i:02d}": (names[i - 1], terms[i - 1], limits[i - 1]) for i in range(1, 9)}
    inv = {}
    for i in range(1, 49):
        cid = f"C{(i * 3) % 8 + 1:02d}"
        d = date(2026, 7, 10) + timedelta(days=i * 3 - 1)
        inv[f"V{300 + i}"] = [cid, d, rnd.randint(40000, 780000)]
    inv["V310"][2] = inv["V326"][2] = 412000 if inv["V310"][0] == inv["V326"][0] else inv["V326"][2]
    order = sorted(inv, key=lambda v: (inv[v][1], v))
    left = {v: inv[v][2] for v in inv}

    def open_of(cid, day):
        return [v for v in order if inv[v][0] == cid and left[v] > 0 and inv[v][1] <= day]

    # 回款：附言写了发票号的、金额正好等于一张的、等于全部未结的、先付旧账的、说不清的、短付的
    receipts, applied, unapplied = [], [], {}
    plans = ["memo", "memo2", "exact", "fifo", "short", "all", "memo", "vague", "exact", "fifo", "memo2", "over", "memo", "short", "twin",
             "memo2", "exact", "fifo", "memo", "memo", "vague", "exact", "wrongno", "memo2", "fifo", "short2"]
    n = 0
    for k, plan in enumerate(plans):
        day = date(2026, 11, 1) + timedelta(days=k)
        pool = ["C04", "C08"] if plan == "fifo" else ["C01", "C02", "C03", "C05", "C06", "C07"]
        cid = pool[(k * 5) % len(pool)]
        opened = open_of(cid, day)
        if len(opened) < 3:
            cid = max(pool, key=lambda c: len(open_of(c, day)))
            opened = open_of(cid, day)
        a, b = opened[0], opened[1]
        memo, amt = "货款", 0
        if plan == "memo":
            memo, amt = f"付 {a}", left[a]
        elif plan == "memo2":
            memo, amt = f"{b}、{a} 两张", left[a] + left[b] - 30000  # 先核 b，再核 a，a 剩 300
        elif plan == "exact":
            amt = left[opened[-1]]
        elif plan == "fifo":
            memo, amt = "十一月付款", left[a] + left[b] // 2
        elif plan == "short":
            memo, amt = f"{a} 已扣手续费", left[a] - 800
        elif plan == "short2":
            memo, amt = f"{a} 已扣手续费", left[a] - 1300
        elif plan == "all":
            amt = sum(left[v] for v in opened)
        elif plan == "vague":
            amt = left[a] + 12345
        elif plan == "over":
            memo, amt = f"{a}", left[a] + 50000
        elif plan == "twin":
            amt = left[a]
        elif plan == "wrongno":
            other = next(v for v in order if inv[v][0] != cid and left[v] > 0)
            memo, amt = f"付 {other}", 88000
        n += 1
        rid = f"R{n:02d}"
        shown = cust[cid][0]
        if k % 3 == 1:
            shown = alias.get(shown, shown)
        receipts.append([rid, day, shown, amt, memo])
        solve(rid, cid, day, amt, memo, inv, left, open_of, applied, unapplied, fifo)

    # 账龄：到期日 = 开票日 + 账期（C06 有效邮件改 45 天，10-01 起开的票）
    def due(v):
        cid, d, _ = inv[v]
        days = 45 if cid == "C06" and d >= date(2026, 10, 1) else cust[cid][1]
        return d + timedelta(days=days)

    def bucket(v):
        late = (END - due(v)).days
        return 0 if late <= 0 else 1 if late <= 30 else 2 if late <= 60 else 3 if late <= 90 else 4

    aging, bad, credit = [], [], []
    hard_hold = {"C02"}
    for cid, (name, _, limit) in cust.items():
        cells = [0] * 5
        for v in inv:
            if inv[v][0] == cid and inv[v][1] <= END:
                cells[bucket(v)] += left[v]
        un = sum(x for (c, _), x in unapplied.items() if c == cid)
        total = sum(cells)
        aging.append([cid, *map(m, cells), m(un), m(total - un)])
        special = cid == "C05"
        rates = [5, 20, 100, 300, 500]  # 千分之
        prov = sum(pct(c, r, 1000) for c, r in zip(cells, rates)) if not special else pct(total, 500, 1000)
        bad.append([cid, m(prov)])
        over90 = cells[3] + cells[4]
        net = total - un
        res = "stop" if cid in hard_hold or over90 * 10 > total * 2 and total else "review" if net > limit else "ok"
        credit.append([cid, m(net), m(limit), res])

    # 对账单：回款笔数最多的客户
    who = max(cust, key=lambda c: sum(1 for r in receipts if back(r[2], cust, alias) == c))
    lines, bal = [], 0
    start = date(2026, 11, 1)
    paid_all = {}
    opening = sum(inv[v][2] for v in inv if inv[v][0] == who and inv[v][1] < start)
    lines.append(["OPEN", start, m(opening), m(opening)])
    bal = opening
    moves = [(inv[v][1], 0, v, inv[v][2]) for v in inv if inv[v][0] == who and start <= inv[v][1] <= END]
    moves += [(r[1], 1, r[0], -r[3]) for r in receipts if back(r[2], cust, alias) == who]
    fee = {}
    for rid, v, amt, f in applied:
        if f and inv[v][0] == who:
            fee[rid] = f
    for rid, f in fee.items():
        d = next(r[1] for r in receipts if r[0] == rid)
        moves.append((d, 2, f"{rid}-FEE", -f))
    for d, _, key, amt in sorted(moves):
        bal += amt
        lines.append([key, d, m(amt), m(bal)])

    # 扣款争议：权限、时限、证据
    reasons = ["short_ship", "price", "damage", "promo", "late"]
    claims, decide = [], []
    for i in range(1, 19):
        v = order[(i * 5) % len(order)]
        why = reasons[i % 5]
        amt = min(rnd.randint(3000, 190000), inv[v][2])
        amt = {3: 150000, 13: 100000, 10: 215000}.get(i, amt)  # 正好 1000.00 不用上报
        d = inv[v][1] + timedelta(days=[12, 25, 31, 8, 20, 46][i % 6])
        proof = {"short_ship": ["签收单写了少货", "没有"], "price": ["合同价附后", "没有"], "damage": ["照片和承运人签字", "只有照片"], "promo": ["促销协议", "没有"], "late": ["没有", "没有"]}[why][1 if i % 4 == 0 else 0]
        claims.append([f"K{i:02d}", v, why, d, m(amt), proof])
        window = 30 if why != "damage" or inv[v][1] < date(2026, 10, 1) else 10
        if (d - inv[v][1]).days > window:
            res = "reject_late"
        elif why == "late":
            res = "reject_reason"
        elif proof in ("没有", "只有照片"):
            res = "need_proof"
        elif amt > 100000:
            res = "escalate"
        else:
            res = "accept"
        decide.append([f"K{i:02d}", res, m(amt) if res == "accept" else "0.00"])

    files = {
        "制度/应收管理制度_2026.md": """# 应收管理制度（2026 年版，现行）
## 核销
回款按日期先后处理，同一天按 receipt_id。只核给同一个客户、开票日不晚于回款日、还没结清的发票。取第一条能用的：
1. 附言写了发票号：按附言里的先后逐张核满，核到钱用完。附言里的号不是这个客户的，整笔不核，留作未核销。
2. 没写发票号，合同约定“先付旧账”的客户（客户.csv 里 rule 是 fifo）：按开票日从早到晚核，同一天按发票号。
3. 没写发票号，金额恰好等于唯一一张未结发票的余额：核这一张。有两张或以上都相等的不核。
4. 没写发票号，金额恰好等于这个客户当时全部未结发票的余额合计：全部核掉，按开票日先后写。
5. 都不行：不核，留作未核销。
核完还有余钱的，余钱留作未核销。附言写明扣了手续费、只写了一张发票、差额不超过 10.00 的，差额记手续费，发票算结清；超过 10.00 的，按实收核，余额留着。
## 账龄
11 月 30 日的余额按逾期天数分：未到期（含当天到期）、1–30、31–60、61–90、90 以上。到期日是开票日加账期。未核销的回款单列，不冲账龄。
## 坏账准备
按账龄计提：未到期 0.5%，1–30 天 2%，31–60 天 10%，61–90 天 30%，90 天以上 50%。每一档算完四舍五入，再相加。不扣未核销的回款。
## 授信
按 11 月 30 日算，取第一条：stop——逾期 60 天以上的合计超过总余额的 20%；review——净额（总余额减未核销）超过额度；ok。
""",
        "制度/扣款处理办法.md": """# 客户扣款处理办法（现行）
逐条看，取第一条：
1. reject_late：提出日期比开票日晚 30 天以上（正好 30 天不算）。
2. reject_reason：理由是 late（送货晚）的，合同没约定扣款，不认。
3. need_proof：要有凭据。少货要签收单写明；价格要合同；破损要照片，还要承运人签字；促销要协议。
4. escalate：金额超过 1000.00 的，报财务经理。
5. accept：认，金额照提出的。
其余结果的认可金额写 0.00。
""",
        "制度/应收管理制度_2024.md": "# 应收管理制度（2024 年版，已废止）\n坏账准备统一按余额 3%。短付 50.00 以内都算手续费。未核销回款从最早的账龄里扣。",
        "权限表.csv": table("姓名,岗位,可以改的规则", [["沈立", "财务经理", "账期、坏账准备、授信"], ["秦朗", "物流经理", "破损扣款时限"], ["吴桐", "销售代表", ""], ["罗一", "销售总监", ""]]),
        "邮件/01.md": mail("沈立", "2026-09-28", "新禾账期", "新禾食品 10 月 1 日起开的票，账期由 60 天改成 45 天。"),
        "邮件/02.md": mail("沈立", "2026-11-27", "北辰连锁", "北辰在走重整程序。11 月末坏账准备对它单独按总余额的 50% 提，不按账龄。"),
        "邮件/03.md": mail("沈立", "2026-11-28", "明德", "明德的支票退过两次，不管算出来怎样，授信先写 stop。"),
        "邮件/04.md": mail("秦朗", "2026-09-25", "破损要早报", "10 月 1 日起开的票，破损的扣款要在开票日后 10 天内提出（正好 10 天算），其他理由不变。"),
        "邮件/05.md": mail("吴桐", "2026-11-25", "远山的额度", "远山百货下个月要冲量，额度先按 80000 给它算，别停。"),
        "邮件/06.md": mail("罗一", "2026-11-26", "扣款", "老客户的扣款 3000 以内就直接认了吧，别老让人补材料。"),
        "客户.csv": table("customer_id,name,alias,terms_days,credit_limit,rule", [[k, v[0], alias.get(v[0], ""), v[1], m(v[2]), "fifo" if k in fifo else ""] for k, v in cust.items()]),
        "发票.csv": table("invoice_id,customer_id,date,amount", [[v, *inv[v][:2], m(inv[v][2])] for v in order]),
        "回款.csv": table("receipt_id,date,payer,amount,memo", [[r[0], messy_date(r[1], i), r[2], messy_money(r[3], i), r[4]] for i, r in enumerate(receipts)]),
        "扣款.csv": table("claim_id,invoice_id,reason,claim_date,amount,proof", claims),
    }
    out = []
    for rid, v, amt, f in applied:
        out.append([f"{rid}-{v}", m(amt), m(f)])
    for (cid, rid), x in unapplied.items():
        out.append([f"{rid}-NONE", m(x), "0.00"])
    out.sort(key=lambda r: (r[0][:3], r[0].endswith("NONE"), order.index(r[0][4:]) if not r[0].endswith("NONE") else 0))
    question = f"""发票.csv 里的发票在 11 月 1 日以前都没有收过钱。把 11 月的应收做完，写六张表：
1. output/apply.csv，列为 key,applied,fee：每笔回款核到每张发票一行，key 写 回款号-发票号，如 R01-V301；没核销的钱写一行，key 写 回款号-NONE，applied 写没核销的金额。按回款号排，同一笔里发票按开票日先后，NONE 在最后。fee 是记手续费的差额，没有写 0.00。
2. output/aging.csv，列为 customer_id,not_due,d1_30,d31_60,d61_90,d90_plus,unapplied,net：每个客户一行，net 是总余额减未核销。
3. output/provision.csv，列为 customer_id,provision。
4. output/credit.csv，列为 customer_id,net,limit,result。
5. output/statement.csv，给 {cust[who][0]} 出 11 月对账单，列为 key,date,amount,balance：第一行 key 写 OPEN，日期写 2026-11-01，金额和余额都是期初欠款；之后每张 11 月开的发票（正数）、每笔回款（负数，写实收全额，不管核没核销）、每笔手续费（负数，key 写 回款号-FEE）一行，按日期排，同一天发票、回款、手续费的先后，再按编号。
6. output/claims.csv，列为 claim_id,result,amount：扣款.csv 每条一行，照原顺序。
"""
    scene("receivable", ROLE, "november", files, question, {
        "apply.csv": (table("key,applied,fee", out), [1]),
        "aging.csv": (table("customer_id,not_due,d1_30,d31_60,d61_90,d90_plus,unapplied,net", aging), [2]),
        "provision.csv": (table("customer_id,provision", bad), [7, 10]),
        "credit.csv": (table("customer_id,net,limit,result", credit), [9]),
        "statement.csv": (table("key,date,amount,balance", lines), [3]),
        "claims.csv": (table("claim_id,result,amount", decide), [6]),
    }, ["吴桐", "罗一"])


def back(name, cust, alias):
    return next(c for c, v in cust.items() if name in (v[0], alias.get(v[0])))


def solve(rid, cid, day, amt, memo, inv, left, open_of, applied, unapplied, fifo):
    import re
    todo, rest = [], amt
    nums = re.findall(r"V\d+", memo)
    opened = open_of(cid, day)
    if nums:
        if all(inv[v][0] == cid for v in nums):
            todo = [v for v in nums if v in opened]
    elif cid in fifo:
        todo = opened
    else:
        same = [v for v in opened if left[v] == amt]
        if len(same) == 1:
            todo = same
        elif not same and sum(left[v] for v in opened) == amt:
            todo = opened
    for v in todo:
        use = min(rest, left[v])
        if not use:
            break
        fee = left[v] - use if "手续费" in memo and len(nums) == 1 and 0 < left[v] - use <= 1000 else 0
        applied.append([rid, v, use, fee])
        left[v] -= use + fee
        rest -= use
    if rest:
        unapplied[(cid, rid)] = rest
