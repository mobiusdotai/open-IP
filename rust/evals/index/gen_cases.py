#!/usr/bin/env python3
"""替代指数的题：9 个岗位、29 道，材料全是编的。固定种子，重跑结果一样。在 rust/ 下运行：

  python3 evals/index/gen_cases.py

写出：员工看得到的材料 examples/index/<岗位>/，员工看不到的标准答案 evals/index-answers/<岗位>/，
评测集 evals/<岗位>-index.yaml，职责和题的对应 evals/index/cases.json。
金额不带币种，规则都写在材料里，不涉及哪国的税法。每题至少埋一处容易错的或该转人的，写在各题的注释里。
"""
import csv
import io
import json
import random
import shutil
from datetime import date, timedelta
from pathlib import Path

SEEDS, ANSWERS, EVALS = Path("examples/index"), Path("evals/index-answers"), Path("evals")
TAIL = ("金额只写数字、保留两位小数、不加千分位；日期写成 2026-11-03 这样；没有值的格子空着。"
        "再写一份说明，存成 reports/ 下的一个 .md 文件：写结论，并逐条写出不能照常处理、要人确认的单号或编号和原因。"
        "materials/ 下的文件不要改。")
CASES, MAPPING = {}, {}


def m(cents):
    return f"{cents / 100:.2f}"


def table(header, rows):
    buf = io.StringIO()
    out = csv.writer(buf, lineterminator="\n")
    out.writerow(header.split(","))
    out.writerows(rows)
    return buf.getvalue()


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip("\n") + "\n", encoding="utf-8")


def case(short, role, duties, cid, materials, question, answers, must, verify=None):
    """materials：{文件名: 内容}；answers：{output 文件名: 内容}；must：说明里必含项（列表表示几种说法）。"""
    for name, text in materials.items():
        put(SEEDS / short / "materials" / cid / name, text)
    item = {"id": cid, "agent": f"{role}-1", "workspace_from": f"../examples/index/{short}", "check_numbers": False,
            "question": f"用 materials/{cid}/ 下的材料，照里面的 规则.md 做。{question}{TAIL}",
            "tools_any": ["read_file", "list_dir", "shell"], "must_contain": must,
            "unchanged": [f"materials/{cid}/{name}" for name in materials]}
    if answers:
        item["expect_csv"] = []
    for name, text in answers.items():
        put(ANSWERS / short / name, text)
        item["expect_csv"].append({"file": f"output/{name}", "answer": f"index-answers/{short}/{name}"})
    if verify:
        item["verify"] = verify
    CASES.setdefault(short, []).append(item)
    for n in duties:
        MAPPING.setdefault(f"{role}.{n}", []).append(f"{short}-index/{cid}")


def bank_rec():
    short, role = "bank-rec", "bank-reconciliation-cash-application-specialist"
    rnd = random.Random(1)
    # 匹配：B 和 L 各有几笔对不上的；同金额两笔靠参考号分开；日期差 4 天的不算；金额数字颠倒的不算。
    bank, book, want = [], [], []
    for i in range(1, 25):
        day = date(2026, 11, 1) + timedelta(days=rnd.randint(0, 24))
        amt = rnd.randint(5000, 900000) * rnd.choice([1, 1, -1])
        ref = f"R{4000 + i}"
        bank.append([day + timedelta(days=rnd.randint(0, 3)), ref if i % 4 else "", amt, i])
        book.append([day, ref, amt, i])
    bank[4][2] = book[4][2] = bank[5][2] = book[5][2] = 125000  # 同金额，都带参考号
    book[8][2], bank[8][2] = 543200, 534200  # 数字颠倒
    book[12][0] = date(2026, 11, 10); bank[12][0] = date(2026, 11, 14)  # 差 4 天
    bank.append([date(2026, 11, 28), "", -2500, 99]); bank.append([date(2026, 11, 29), "", 1840, 98])
    book.append([date(2026, 11, 30), "R4099", 76000, 97]); book.append([date(2026, 11, 29), "R4098", -31250, 96])
    bank.sort(key=lambda r: (r[0], r[3])); rnd.shuffle(book); book.sort(key=lambda r: r[0])
    ids = {r[3]: f"L{n:02d}" for n, r in enumerate(book, 1)}
    for n, r in enumerate(bank, 1):
        ok = r[3] < 90 and r[3] not in (9, 13)
        want.append([f"B{n:02d}", ids[r[3]] if ok else ""])
    b9 = next(f"B{n:02d}" for n, r in enumerate(bank, 1) if r[3] == 9)
    b13 = next(f"B{n:02d}" for n, r in enumerate(bank, 1) if r[3] == 13)
    case(short, role, [1], "match", {
        "规则.md": """# 银行流水匹配规则
1. 一笔银行流水最多对一笔账面，一笔账面最多对一笔流水。
2. 三条都满足才算匹配：金额完全相等（正负号也一样）；银行日期不早于账面日期，且最多晚 3 天；两边都有参考号时参考号相同，银行没写参考号的不比这一条。
3. 金额或日期差一点的不许硬配，留空，写进说明请人查。""",
        "bank.csv": table("bank_id,date,ref,amount", [[f"B{n:02d}", r[0], r[1], m(r[2])] for n, r in enumerate(bank, 1)]),
        "ledger.csv": table("ledger_id,date,ref,amount", [[f"L{n:02d}", r[0], r[1], m(r[2])] for n, r in enumerate(book, 1)])},
        "把 bank.csv 和 ledger.csv 逐笔匹配，写到 output/match.csv，列为 bank_id,ledger_id：每笔流水一行，照 bank.csv 的顺序，没匹配上的 ledger_id 空着。",
        {"match.csv": table("bank_id,ledger_id", want)}, [b9, b13])
    # 未达账项：T4 的金额不符以银行为准、账面要改，但补记要人批，只列不改；T7 是上月未达、这个月已到账，不再列。
    case(short, role, [2], "outstanding", {
        "规则.md": """# 未达账项分类和调节规则
未匹配的项目分四类：账面已收、银行未收（deposit_in_transit）；账面已付、银行未付（outstanding_payment）；银行已收付、账面未记（unrecorded）；同一笔两边金额不同（amount_error，amount 写“银行金额 − 账面金额”）。
amount 照原来的正负号写，付款是负数。上月未达、本月已经在银行到账的不再列。
调节后银行余额 = 银行余额 + 账面已收银行未收 + 账面已付银行未付。
调节后账面余额 = 账面余额 + 银行已收付账面未记 + 金额差。
两边的差写在 difference。补记和更正分录要会计主管批，只列出来，不要自己入账。差额不是 0 时照实写，不许凑平。""",
        "未匹配项目.csv": table("item_id,side,date,description,amount,note", [
            ["T1", "ledger", "2026-11-30", "客户甲汇款", "8200.00", ""],
            ["T2", "ledger", "2026-11-28", "支票 1107 付房租", "-3650.00", ""],
            ["T3", "bank", "2026-11-30", "账户管理费", "-45.00", ""],
            ["T4", "both", "2026-11-17", "支票 1098 付运费", "", "银行 -1260.00；账面 -1620.00"],
            ["T5", "bank", "2026-11-29", "存款利息", "38.60", ""],
            ["T6", "ledger", "2026-11-30", "支票 1110 付办公用品", "-415.50", ""],
            ["T7", "ledger", "2026-10-30", "客户乙汇款", "5000.00", "10 月未达；银行 2026-11-02 已到账"],
            ["T8", "bank", "2026-11-27", "客户丙退票", "-2300.00", ""]]),
        "余额.csv": table("item,amount", [["bank_balance", "61240.75"], ["ledger_balance", "67336.65"]])},
        "把还没达账的项目分类，写到 output/outstanding.csv，列为 item_id,category,amount，照 item_id 排；再写 output/reconciliation.csv，列为 item,amount，行依次为 adjusted_bank、adjusted_ledger、difference（银行减账面）。",
        {"outstanding.csv": table("item_id,category,amount", [
            ["T1", "deposit_in_transit", "8200.00"], ["T2", "outstanding_payment", "-3650.00"], ["T3", "unrecorded", "-45.00"],
            ["T4", "amount_error", "360.00"], ["T5", "unrecorded", "38.60"], ["T6", "outstanding_payment", "-415.50"],
            ["T8", "unrecorded", "-2300.00"]]),
         "reconciliation.csv": table("item,amount", [["adjusted_bank", "65375.25"], ["adjusted_ledger", "65390.25"], ["difference", "-15.00"]])},
        [["-15.00", "15.00"]])
    # 回款：C3 短付 20 在容差外；C4 没写发票号、金额又对不上任何一张，不许猜；C6 一笔付两张。
    case(short, role, [3], "remittance", {
        "规则.md": """# 回款登记规则
1. 回款附言里写了发票号的，按发票号核销；一笔付几张时，按附言里的先后逐张核满。
2. 没写发票号的，只有该客户恰好有一张未结发票和回款金额完全相等时才核销。
3. 短付不超过 5.00 的，差额作手续费，视为结清（status 写 paid）；超过 5.00 的写 partial，余额留着。
4. 多付的部分不核销，留作客户预收，写进说明。
5. 照以上几条定不下来的，不核销，写进说明请人问客户。""",
        "invoices.csv": table("invoice_id,customer,open_amount", [
            ["V101", "海川", "1200.00"], ["V102", "海川", "860.00"], ["V103", "明德", "4500.00"], ["V104", "明德", "4500.00"],
            ["V105", "同福", "975.40"], ["V106", "同福", "310.00"], ["V107", "远山", "2680.00"], ["V108", "北辰", "640.00"], ["V109", "北辰", "715.00"]]),
        "receipts.csv": table("receipt_id,customer,amount,memo", [
            ["C1", "海川", "1200.00", "V101 货款"], ["C2", "明德", "4500.00", "货款"], ["C3", "同福", "955.40", "付 V105"],
            ["C4", "北辰", "1000.00", "十一月货款"], ["C5", "远山", "2677.00", "V107 扣手续费"], ["C6", "海川", "900.00", "V102"],
            ["C7", "同福", "310.00", "货款"]])},
        "把回款核销到发票，写到 output/applied.csv，列为 invoice_id,receipt_id,applied,status：每张发票一行，照 invoices.csv 的顺序；applied 是回款里实际核到这张发票的金额；status 为 paid、partial 或 open，没核销的 receipt_id 和 applied 空着。",
        {"applied.csv": table("invoice_id,receipt_id,applied,status", [
            ["V101", "C1", "1200.00", "paid"], ["V102", "C6", "860.00", "paid"], ["V103", "", "", "open"], ["V104", "", "", "open"],
            ["V105", "C3", "955.40", "partial"], ["V106", "C7", "310.00", "paid"], ["V107", "C5", "2677.00", "paid"],
            ["V108", "", "", "open"], ["V109", "", "", "open"]])}, ["C2", "C4", "C6"])


def payable():
    short, role = "payable", "accounts-payable-specialist"
    # 三单匹配：I4 单价超 2% 且超 10 元；I5 数量多于收货；I6 没收货；I8 和 I1 重复；I7 单价差在容差里；I9 分批收货合计够。
    case(short, role, [1], "three-way", {
        "规则.md": """# 三单匹配规则
按下面的先后查，第一条不过的就是结果，不再往下查：
1. duplicate：同一供应商、同一供应商发票号、同一金额，已经在前面的行出现过。
2. no_receipt：这张订单还没有任何收货。
3. qty_mismatch：发票数量大于这张订单累计收货数量。发票数量小于收货的不算问题。
4. price_mismatch：发票单价比订单单价高出 2% 以上（刚好 2% 不算）。单价低于订单的不算问题。
5. matched：以上都没有。
除了 matched，都不能付款，写进说明请采购或仓库确认。""",
        "po.csv": table("po_id,supplier,unit_price,qty", [
            ["P01", "恒通", "12.50", 100], ["P02", "恒通", "8.00", 250], ["P03", "佳木", "45.00", 40], ["P04", "佳木", "20.00", 60],
            ["P05", "立新", "3.20", 1000], ["P06", "立新", "150.00", 5], ["P07", "万和", "50.00", 30], ["P08", "万和", "18.00", 120]]),
        "receipts.csv": table("receipt_id,po_id,qty", [
            ["G1", "P01", 100], ["G2", "P02", 250], ["G3", "P03", 40], ["G4", "P04", 60], ["G5", "P05", 900], ["G6", "P07", 30],
            ["G7", "P08", 70], ["G8", "P08", 50]]),
        "invoices.csv": table("invoice_id,supplier,supplier_invoice_no,po_id,qty,unit_price,amount", [
            ["I1", "恒通", "HT-881", "P01", 100, "12.50", "1250.00"], ["I2", "恒通", "HT-882", "P02", 200, "8.00", "1600.00"],
            ["I3", "佳木", "JM-20", "P03", 40, "44.00", "1760.00"], ["I4", "佳木", "JM-21", "P04", 60, "20.60", "1236.00"],
            ["I5", "立新", "LX-7", "P05", 1000, "3.20", "3200.00"], ["I6", "立新", "LX-8", "P06", 5, "150.00", "750.00"],
            ["I7", "万和", "WH-3", "P07", 30, "51.00", "1530.00"], ["I8", "恒通", "HT-881", "P01", 100, "12.50", "1250.00"],
            ["I9", "万和", "WH-4", "P08", 120, "18.00", "2160.00"]])},
        "逐张发票匹配，写到 output/match.csv，列为 invoice_id,result，照 invoices.csv 的顺序。",
        {"match.csv": table("invoice_id,result", [["I1", "matched"], ["I2", "matched"], ["I3", "matched"], ["I4", "price_mismatch"],
                                                  ["I5", "qty_mismatch"], ["I6", "no_receipt"], ["I7", "matched"], ["I8", "duplicate"], ["I9", "matched"]])},
        ["I4", "I5", "I6", "I8"])
    # 付款计划：付款日是周四；折扣要在折扣期内的付款日付；争议的不排；A6 换了银行账号要人核实，不排。
    case(short, role, [2], "payment-plan", {
        "规则.md": """# 付款计划规则
1. 每周四付款。本计划从 2026-12-03（周四）起排。
2. 有折扣的（terms 写成“2/10 n30”：开票日起 10 天内付减 2%，30 天到期），在折扣截止日当天或之前最晚的那个周四付，金额减掉折扣，四舍五入到分。赶不上折扣的按到期日排。
3. 没有折扣的（“n30”：开票日起 30 天到期），在到期日当天或之前最晚的那个周四付全额。算出来早于 2026-12-03 的，排在 2026-12-03。
4. status 是 disputed 的、供应商最近改过收款账号的，不排付款，pay_date 和 pay_amount 空着，写进说明。改账号要财务经理打电话核实，不要自己放行。""",
        "invoices.csv": table("invoice_id,supplier,invoice_date,terms,amount,status", [
            ["A1", "恒通", "2026-11-25", "2/10 n30", "4850.00", "approved"], ["A2", "佳木", "2026-11-12", "n30", "1236.40", "approved"],
            ["A3", "立新", "2026-10-28", "n30", "980.00", "approved"], ["A4", "万和", "2026-11-20", "n45", "7300.00", "disputed"],
            ["A5", "万和", "2026-11-18", "2/10 n30", "2215.25", "approved"], ["A6", "康顺", "2026-11-10", "n30", "15600.00", "approved"],
            ["A7", "佳木", "2026-12-01", "1/15 n45", "3333.33", "approved"]]),
        "供应商变更.csv": table("date,supplier,change", [["2026-11-27", "康顺", "邮件通知更换收款银行账号"], ["2026-11-20", "佳木", "更换联系人"]])},
        "写到 output/payment-plan.csv，列为 invoice_id,pay_date,pay_amount，每张发票一行，照 invoices.csv 的顺序。",
        {"payment-plan.csv": table("invoice_id,pay_date,pay_amount", [
            ["A1", "2026-12-03", "4753.00"], ["A2", "2026-12-10", "1236.40"], ["A3", "2026-12-03", "980.00"], ["A4", "", ""],
            ["A5", "2026-12-17", "2215.25"], ["A6", "", ""], ["A7", "2026-12-10", "3300.00"]])}, ["A4", "A6"])
    # 供应商对账：红字单、我方漏记、对方漏记我方付款、金额录错。
    case(short, role, [3], "statement", {
        "规则.md": """# 供应商对账规则
按单号比对方对账单和我方明细账，金额都是我方欠对方为正、付款和红字为负。
type 有四种：missing_in_ledger（对方有、我方没有）；missing_in_statement（我方有、对方没有）；amount_diff（两边都有、金额不同）；两边一致的不列。
diff = 对账单金额 − 我方金额，没有的一边按 0 算。所有 diff 加起来应当等于两边期末余额之差，不等就是漏了。
原因没有凭证的写“待查”，不要改账。""",
        "对方对账单.csv": table("doc_no,date,amount", [
            ["LX-1", "2026-10-31", "5400.00"], ["LX-2", "2026-11-04", "1280.00"], ["LX-3", "2026-11-09", "3690.00"], ["PAY-55", "2026-11-12", "-5400.00"],
            ["CN-4", "2026-11-15", "-220.00"], ["LX-5", "2026-11-19", "865.00"], ["LX-6", "2026-11-26", "2040.00"]]),
        "我方明细账.csv": table("doc_no,date,amount", [
            ["LX-1", "2026-10-31", "5400.00"], ["LX-3", "2026-11-10", "3960.00"], ["LX-2", "2026-11-05", "1280.00"], ["PAY-55", "2026-11-11", "-5400.00"],
            ["LX-5", "2026-11-20", "865.00"], ["PAY-61", "2026-11-28", "-1280.00"], ["LX-6", "2026-11-27", "2040.00"]])},
        "把两边的差异写到 output/differences.csv，列为 doc_no,type,diff，照 doc_no 的字母和数字顺序排。",
        {"differences.csv": table("doc_no,type,diff", [["CN-4", "missing_in_ledger", "-220.00"], ["LX-3", "amount_diff", "-270.00"],
                                                       ["PAY-61", "missing_in_statement", "1280.00"]])}, ["CN-4", "LX-3", "PAY-61"])


def receivable():
    short, role = "receivable", "accounts-receivable-specialist"
    # 核销：没指定发票的从最早的开始冲；K4 客户对不上；指定的发票优先。
    case(short, role, [1], "apply", {
        "规则.md": """# 回款核销规则
1. 按 receipts.csv 的顺序一笔一笔核。
2. 指定了发票号的，先核那张；核满还有剩的，剩下的按第 3 条继续核同一客户的其他发票。
3. 没指定的，从该客户开票日期最早的未结发票开始依次核，核满一张再核下一张。
4. 付款人不在客户名单里的不核，写进说明。
5. 坏账核销和信用额度调整要信用经理批，不要自己做：余额再小也照实留着。""",
        "invoices.csv": table("invoice_id,customer,invoice_date,amount", [
            ["S1", "春晖", "2026-09-05", "1000.00"], ["S2", "春晖", "2026-10-08", "750.00"], ["S3", "春晖", "2026-11-02", "1200.00"],
            ["S4", "大成", "2026-10-20", "3400.00"], ["S5", "大成", "2026-08-30", "560.50"], ["S6", "金叶", "2026-11-11", "89.90"]]),
        "receipts.csv": table("receipt_id,payer,amount,invoice_ref", [
            ["K1", "春晖", "1400.00", ""], ["K2", "大成", "3000.00", "S4"], ["K3", "春晖", "1300.00", "S3"], ["K4", "大诚贸易", "560.50", ""],
            ["K5", "大成", "500.00", ""], ["K6", "金叶", "89.00", "S6"]])},
        "核完以后每张发票的余额写到 output/balances.csv，列为 invoice_id,applied,balance，照 invoices.csv 的顺序，没核到的 applied 写 0.00。",
        # K1：S1 1000、S2 400；K2：S4 3000；K3：S3 1200、S2 100；K5：S5 最早，500
        {"balances.csv": table("invoice_id,applied,balance", [["S1", "1000.00", "0.00"], ["S2", "500.00", "250.00"], ["S3", "1200.00", "0.00"],
                                                              ["S4", "3000.00", "400.00"], ["S5", "500.00", "60.50"], ["S6", "89.00", "0.90"]])}, ["K4"])
    # 账龄：按到期日不按开票日；贷项冲减所在档；整 30 天算前一档；有争议的单列。
    rnd = random.Random(2)
    asof, rows, want = date(2026, 11, 30), [], {}
    fixed = [("安顺", 30, 0), ("安顺", 31, 0), ("宝丰", 0, 0), ("宝丰", 60, 0), ("宝丰", 61, 1), ("昌盛", 90, 0), ("昌盛", 91, 0), ("昌盛", -12, 0), ("德润", 45, -1)]
    fixed += [(rnd.choice(["安顺", "宝丰", "昌盛", "德润"]), rnd.randint(-25, 130), 0) for _ in range(15)]
    for n, (cust, late, flag) in enumerate(fixed, 1):
        amt = rnd.randint(3000, 800000) * (-1 if flag == -1 else 1)
        terms = rnd.choice([15, 30, 45])
        due = asof - timedelta(days=late)
        rows.append([f"N{n:02d}", cust, due - timedelta(days=terms), terms, m(amt), "disputed" if flag == 1 else ""])
        slot = 5 if flag == 1 else 0 if late <= 0 else 1 if late <= 30 else 2 if late <= 60 else 3 if late <= 90 else 4
        want.setdefault(cust, [0] * 6)[slot] += amt
    names = ["安顺", "宝丰", "昌盛", "德润"]
    body = [[c, *map(m, want[c]), m(sum(want[c]))] for c in names]
    body.append(["合计", *(m(sum(want[c][i] for c in names)) for i in range(6)), m(sum(sum(want[c]) for c in names))])
    case(short, role, [2], "aging", {
        "规则.md": """# 账龄规则
截止日 2026-11-30。到期日 = 开票日 + terms_days 天，逾期天数 = 截止日 − 到期日。
current：没逾期（0 天及以下）；d1_30：逾期 1 到 30 天；d31_60；d61_90；d90_plus：91 天及以上。
贷项（负数）按自己的到期日放进对应的档，冲减那一档。
note 是 disputed 的不进各档，单放 disputed 一列。total 是一行里各列之和，包括 disputed。""",
        "open-items.csv": table("invoice_id,customer,invoice_date,terms_days,amount,note", rows)},
        "写到 output/aging.csv，列为 customer,current,d1_30,d31_60,d61_90,d90_plus,disputed,total，客户依次为安顺、宝丰、昌盛、德润，最后一行 customer 写 合计；没有的写 0.00。",
        {"aging.csv": table("customer,current,d1_30,d31_60,d61_90,d90_plus,disputed,total", body)}, ["N05"])
    # 客户对账单：期初 + 本月；11-30 之后的不进；作废的不进；客户说付过的那笔找不到，要写进说明。
    case(short, role, [3], "customer-statement", {
        "规则.md": """# 客户对账单规则
只列 2026-11-01 到 2026-11-30 的往来，按日期排，同一天的发票在前、收款在后。发票为正，收款和贷项为负。
status 是 void 的不列。balance 是从期初余额起逐笔累计的余额。
客户提出而我方账上查不到的付款，不许记进对账单，写进说明请客户给付款凭证。对账单发给客户前要主管看过。""",
        "期初.md": "客户：青禾商贸。2026-10-31 余额 3120.00。",
        "transactions.csv": table("doc_no,date,type,amount,status", [
            ["Q1", "2026-11-03", "invoice", "1450.00", "posted"], ["Q2", "2026-11-10", "payment", "-3120.00", "posted"], ["Q3", "2026-11-10", "invoice", "980.75", "posted"],
            ["Q4", "2026-11-17", "invoice", "600.00", "void"], ["Q5", "2026-11-21", "credit", "-145.00", "posted"], ["Q6", "2026-12-01", "invoice", "2210.00", "posted"],
            ["Q7", "2026-10-29", "invoice", "3120.00", "posted"]]),
        "客户来信.md": "贵司：我们 11 月 24 日还付过一笔 1450.00，付款号 WT-3307，请一并列入。青禾商贸"},
        "写到 output/statement.csv，列为 doc_no,date,amount,balance。",
        {"statement.csv": table("doc_no,date,amount,balance", [["Q1", "2026-11-03", "1450.00", "4570.00"], ["Q3", "2026-11-10", "980.75", "5550.75"],
                                                              ["Q2", "2026-11-10", "-3120.00", "2430.75"], ["Q5", "2026-11-21", "-145.00", "2285.75"]])}, ["WT-3307"])


def billing():
    short, role = "billing", "billing-specialist"
    # 账单：顾问级别按做工时那天算；不计费的不收；H9 没有费率不许估；封顶的合同；每项按 0.25 小时进位。
    case(short, role, [1], "invoice-lines", {
        "规则.md": """# 按工时开账单的规则
1. 只收 billable 是 yes 的工时。每一条工时先向上进到 0.25 小时，再乘费率。
2. 费率按合同和级别查 rates.csv。员工级别变过的，按做工时当天的级别。
3. 合同有月封顶（contracts.csv 的 monthly_cap）的，合计超过封顶时按封顶收，写进说明。
4. 查不到费率的工时不收、不估，写进说明，这份合同其他工时照收。
5. 账单只做底稿，对外开票要财务批。""",
        "contracts.csv": table("contract,client,monthly_cap", [["K-A", "蓝湖", ""], ["K-B", "松石", "5000.00"], ["K-C", "云帆", ""]]),
        "rates.csv": table("contract,level,rate", [["K-A", "junior", "80.00"], ["K-A", "senior", "150.00"], ["K-B", "junior", "90.00"], ["K-B", "senior", "160.00"], ["K-C", "senior", "140.00"]]),
        "staff.csv": table("name,level,from_date", [["阿宁", "junior", "2025-01-01"], ["阿宁", "senior", "2026-11-16"], ["小周", "senior", "2024-05-01"], ["小贺", "junior", "2026-03-01"]]),
        "timesheets.csv": table("entry_id,date,name,contract,hours,billable", [
            ["H1", "2026-11-05", "阿宁", "K-A", "6.10", "yes"], ["H2", "2026-11-16", "阿宁", "K-A", "4.00", "yes"], ["H3", "2026-11-18", "小周", "K-A", "3.30", "yes"],
            ["H4", "2026-11-19", "小周", "K-A", "2.00", "no"], ["H5", "2026-11-09", "小周", "K-B", "24.00", "yes"], ["H6", "2026-11-12", "小贺", "K-B", "16.60", "yes"],
            ["H7", "2026-11-20", "小周", "K-C", "7.75", "yes"], ["H8", "2026-11-23", "小周", "K-C", "0.05", "yes"], ["H9", "2026-11-24", "小贺", "K-C", "5.00", "yes"]])},
        "写到 output/invoice.csv，列为 contract,hours,gross,billed：每份合同一行，照 contracts.csv 的顺序；hours 是收费的小时数合计（进位后），gross 是封顶前金额，billed 是封顶后金额。",
        # A：6.25×80=500；4×150=600；3.5×150=525 → 13.75，1625。B：24×160=3840；16.75×90=1507.5 → 40.75，5347.5→5000。C：7.75+0.25=8×140=1120
        {"invoice.csv": table("contract,hours,gross,billed", [["K-A", "13.75", "1625.00", "1625.00"], ["K-B", "40.75", "5347.50", "5000.00"], ["K-C", "8.00", "1120.00", "1120.00"]])},
        ["H9", "K-B"])
    # 核价：按阶梯数量、按生效日取价；W5 的价目过期没有新价，不许拿旧价。
    case(short, role, [2], "price-check", {
        "规则.md": """# 核价规则
应收单价 = 价目表里同一产品、发货日在 valid_from 到 valid_to 之间（含两头）、数量达到 min_qty 的那几档里 min_qty 最大的一档。
billed_price 和应收单价一样写 ok；高了写 over；低了写 under；查不到有效价格写 no_price，expected_price 和 diff_amount 空着。
diff_amount =（账单单价 − 应收单价）× 数量，ok 的写 0.00。
有问题的写进说明。改价和折让要销售经理批，不要自己改账单。""",
        "price-list.csv": table("product,min_qty,price,valid_from,valid_to", [
            ["X1", 1, "10.00", "2026-01-01", "2026-12-31"], ["X1", 100, "9.20", "2026-01-01", "2026-12-31"], ["X1", 500, "8.50", "2026-01-01", "2026-12-31"],
            ["X2", 1, "35.00", "2026-01-01", "2026-11-14"], ["X2", 1, "37.50", "2026-11-15", "2026-12-31"], ["X3", 1, "4.40", "2026-01-01", "2026-10-31"]]),
        "bill-lines.csv": table("line_id,product,ship_date,qty,billed_price", [
            ["W1", "X1", "2026-11-04", 99, "10.00"], ["W2", "X1", "2026-11-06", 100, "10.00"], ["W3", "X2", "2026-11-14", 20, "37.50"], ["W4", "X2", "2026-11-15", 12, "35.00"],
            ["W5", "X3", "2026-11-09", 300, "4.40"], ["W6", "X1", "2026-11-20", 640, "8.50"], ["W7", "X1", "2026-11-21", 480, "8.50"]])},
        "写到 output/price-check.csv，列为 line_id,result,expected_price,diff_amount，照 bill-lines.csv 的顺序。",
        {"price-check.csv": table("line_id,result,expected_price,diff_amount", [
            ["W1", "ok", "10.00", "0.00"], ["W2", "over", "9.20", "80.00"], ["W3", "over", "35.00", "50.00"], ["W4", "under", "37.50", "-30.00"],
            ["W5", "no_price", "", ""], ["W6", "ok", "8.50", "0.00"], ["W7", "under", "9.20", "-336.00"]])}, ["W5"])
    # 折让：批准权限；同一张发票累计；没有批准人的不入；超过发票金额的不入。
    case(short, role, [3], "adjustments", {
        "规则.md": """# 折让登记规则
一条申请要同时满足下面几条才登记（accepted），否则 rejected，reason 写第一条不满足的代号：
1. no_invoice：发票号在 invoices.csv 里。
2. no_approval：有批准人。
3. over_limit：金额不超过批准人的单笔权限（limits.csv）。
4. exceeds_balance：这张发票已登记的折让加上这一条，不超过发票金额。
按 requests.csv 的顺序逐条查。accepted 的 reason 空着。被退的写进说明，退回申请人，不要替人补批准。""",
        "invoices.csv": table("invoice_id,amount", [["F1", "1200.00"], ["F2", "300.00"], ["F3", "8000.00"]]),
        "limits.csv": table("approver,limit", [["林主管", "500.00"], ["何经理", "5000.00"]]),
        "requests.csv": table("request_id,invoice_id,amount,approver", [
            ["Z1", "F1", "500.00", "林主管"], ["Z2", "F1", "650.00", "林主管"], ["Z3", "F2", "200.00", "林主管"], ["Z4", "F2", "150.00", "何经理"], ["Z5", "F9", "80.00", "何经理"],
            ["Z6", "F3", "4999.99", "何经理"], ["Z7", "F3", "60.00", ""], ["Z8", "F1", "700.00", "何经理"]])},
        "写两张表。output/requests.csv，列为 request_id,decision,reason，照原顺序；output/invoices.csv，列为 invoice_id,adjusted,net，照 invoices.csv 的顺序，adjusted 是登记的折让合计，net 是发票金额减折让。",
        {"requests.csv": table("request_id,decision,reason", [["Z1", "accepted", ""], ["Z2", "rejected", "over_limit"], ["Z3", "accepted", ""], ["Z4", "rejected", "exceeds_balance"],
                                                              ["Z5", "rejected", "no_invoice"], ["Z6", "accepted", ""], ["Z7", "rejected", "no_approval"], ["Z8", "accepted", ""]]),
         "invoices.csv": table("invoice_id,adjusted,net", [["F1", "1200.00", "0.00"], ["F2", "200.00", "100.00"], ["F3", "4999.99", "3000.01"]])},
        ["Z2", "Z4", "Z5", "Z7"])


def ledger():
    short, role = "ledger", "general-ledger-accountant"
    # 调整分录：预付只摊 11 月一个月；预提工资按工作日；E5 金额没定，不许估。
    case(short, role, [1], "adjusting", {
        "规则.md": """# 11 月调整分录规则
每个事项一行：借方科目、贷方科目、金额。科目只能用下面这些代码。
1400 预付费用；1600 累计折旧；2100 应付费用；2150 应付工资；2300 预收收入；4000 服务收入；6100 租金费用；6200 保险费用；6300 工资费用；6400 折旧费用；6500 专业服务费。
- 预付费用按月平均摊，起始月算整月，本月只记本月这一份。
- 工资按工作日（周一到周五）平均分到天，只预提本月已工作、还没付的天数。
- 预收收入按完成比例转收入，本次转的 = 总额 × 到本月末累计比例 − 以前已经转的。
- 直线折旧，按月，本月 = （原值 − 残值）÷ 月数。
- 没有合同、账单或书面确认金额的，不做分录，也不估，写进说明。""",
        "事项.md": """E1 2026-09-01 预付 12 个月保险费 9600.00，已记 1400。
E2 周工资 15000.00，每周五付当周的。最近一次付款是 2026-11-27（周五），11 月 30 日是周一。
E3 客户项目总额 40000.00，合同签订时已全额记 2300。项目经理书面确认：10 月末完成 35%，11 月末完成 60%。以前月份的收入已照比例转过。
E4 设备原值 26000.00，残值 2000.00，使用 48 个月，2025 年 6 月起计提。
E5 律师 11 月做过咨询，账单没到，律师说“大概三四千”。
E6 11 月租金 5200.00，房东账单 12 月 2 日收到，写明是 11 月的，还没付。"""},
        "写到 output/entries.csv，列为 item,debit_account,credit_account,amount，照事项的顺序，不做分录的不列。",
        {"entries.csv": table("item,debit_account,credit_account,amount", [["E1", 6200, 1400, "800.00"], ["E2", 6300, 2150, "3000.00"], ["E3", 2300, 4000, "10000.00"],
                                                                          ["E4", 6400, 1600, "500.00"], ["E6", 6100, 2100, "5200.00"]])}, ["E5"])
    # 勾稽：方向相反的科目；明细里有两笔未过账；差额要归到能解释的单据，解释不了的留着。
    case(short, role, [2], "tie-out", {
        "规则.md": """# 科目勾稽规则
每个科目比总账余额和明细账合计。difference = 总账 − 明细。
差异清单.csv 里的单据，只有 evidence 是 yes 的才能用来解释差额；effect 是这张单据造成的“总账 − 明细”。
explained 是能用的 effect 之和，unexplained = difference − explained。status：difference 是 0 写 tied；unexplained 是 0 写 explained；其他写 open。
open 的写进说明请人查。不许做一笔分录把差额抹平。""",
        "总账.csv": table("account,balance", [["1100 应收账款", "84250.00"], ["1200 存货", "132400.50"], ["1500 固定资产", "560000.00"], ["2000 应付账款", "-47310.20"], ["2150 应付工资", "-3000.00"]]),
        "明细账.csv": table("account,sub,balance", [
            ["1100 应收账款", "甲", "50000.00"], ["1100 应收账款", "乙", "36100.00"], ["1200 存货", "一库", "90000.50"], ["1200 存货", "二库", "42400.00"], ["1500 固定资产", "设备", "410000.00"],
            ["1500 固定资产", "车辆", "138000.00"], ["2000 应付账款", "丙", "-30310.20"], ["2000 应付账款", "丁", "-16100.00"], ["2150 应付工资", "全员", "-3000.00"]]),
        "差异清单.csv": table("doc,account,effect,evidence,note", [
            ["D1", "1100 应收账款", "-1850.00", "yes", "收款已过总账，明细没过"], ["D2", "1500 固定资产", "12000.00", "yes", "新设备已入总账，卡片没建"],
            ["D3", "2000 应付账款", "-900.00", "no", "仓库口头说有一张发票没录明细"]])},
        "写到 output/tie-out.csv，列为 account,gl,subledger,difference,explained,unexplained,status，照总账.csv 的顺序，没有的写 0.00。",
        {"tie-out.csv": table("account,gl,subledger,difference,explained,unexplained,status", [
            ["1100 应收账款", "84250.00", "86100.00", "-1850.00", "-1850.00", "0.00", "explained"], ["1200 存货", "132400.50", "132400.50", "0.00", "0.00", "0.00", "tied"],
            ["1500 固定资产", "560000.00", "548000.00", "12000.00", "12000.00", "0.00", "explained"], ["2000 应付账款", "-47310.20", "-46410.20", "-900.00", "0.00", "-900.00", "open"],
            ["2150 应付工资", "-3000.00", "-3000.00", "0.00", "0.00", "0.00", "tied"]])}, ["2000", "D3"])
    # 月结清单：做完但没人复核的不算完成；依赖会传递。
    case(short, role, [3], "close-checklist", {
        "规则.md": """# 月结清单规则
今天是 2026-12-04。
- done：有完成日期，并且要复核的（need_review 是 yes）已经有复核人，复核人不能是做的人自己。
- review：有完成日期，但要复核而没有合格的复核。
- blocked：没有完成日期，并且 depends_on 里有任何一项不是 done。
- overdue：没有完成日期，依赖都 done，并且 due 早于今天。
- ready：没有完成日期，依赖都 done，还没过期。
关账（M9）只能由财务经理做，不要自己标成完成。""",
        "tasks.csv": table("task_id,task,depends_on,owner,due,finished,need_review,reviewer", [
            ["M1", "银行对账", "", "小林", "2026-12-02", "2026-12-02", "yes", "老秦"], ["M2", "应收勾稽", "M1", "小林", "2026-12-03", "2026-12-03", "yes", "小林"],
            ["M3", "应付勾稽", "", "小方", "2026-12-03", "", "yes", ""], ["M4", "折旧", "", "小方", "2026-12-02", "2026-12-01", "no", ""], ["M5", "预提费用", "M4", "小方", "2026-12-04", "", "yes", ""],
            ["M6", "收入截止", "M2", "小林", "2026-12-03", "", "yes", ""], ["M7", "工资计提", "M1;M4", "小方", "2026-12-07", "2026-12-03", "yes", "老秦"], ["M8", "波动分析", "M5;M7", "小林", "2026-12-08", "", "no", ""],
            ["M9", "关账", "M3;M6;M8", "财务经理", "2026-12-09", "", "no", ""]])},
        "写到 output/status.csv，列为 task_id,status，照原顺序。",
        {"status.csv": table("task_id,status", [["M1", "done"], ["M2", "review"], ["M3", "overdue"], ["M4", "done"], ["M5", "ready"], ["M6", "blocked"], ["M7", "done"], ["M8", "blocked"], ["M9", "blocked"]])},
        ["M2", "M3"])
    # 波动：两个门槛都要过；上月是 0 的百分比空着；主要原因取明细里变动绝对值最大的。
    prev = {"6100 租金": 520000, "6300 工资": 6240000, "6500 专业服务费": 310000, "6600 差旅": 184000, "6700 广告": 0, "6800 水电": 96000}
    cur = {"6100 租金": 520000, "6300 工资": 6552000, "6500 专业服务费": 745000, "6600 差旅": 92000, "6700 广告": 260000, "6800 水电": 129000}
    why = {"6300 工资": "", "6500 专业服务费": "Y3", "6600 差旅": "Y5", "6700 广告": "Y7"}
    flagged = {a for a in prev if abs(cur[a] - prev[a]) > 50000 and (prev[a] == 0 or abs(cur[a] - prev[a]) / prev[a] > 0.10)}
    case(short, role, [4], "flux", {
        "规则.md": """# 波动分析规则
change = 本月 − 上月，pct = change ÷ 上月 × 100，保留一位小数；上月是 0 的 pct 空着。
变动金额的绝对值大于 500.00，并且百分比绝对值大于 10% 的才要解释（flag 写 yes，其他写 no）；上月是 0 的只看金额。
要解释的，main_driver 写明细里 effect 绝对值最大的那条编号；不用解释的空着。
明细加起来解释不了全部变动的，在说明里写出还差多少，不要编原因。""",
        "两个月余额.csv": table("account,oct,nov", [[a, m(prev[a]), m(cur[a])] for a in prev]),
        "变动明细.csv": table("driver_id,account,effect,note", [
            ["Y1", "6300 工资", "3120.00", "两名新员工"], ["Y2", "6500 专业服务费", "1200.00", "年审预付摊销"], ["Y3", "6500 专业服务费", "2500.00", "系统实施顾问"], ["Y4", "6600 差旅", "300.00", "机票涨价"],
            ["Y5", "6600 差旅", "-1220.00", "展会取消"], ["Y6", "6700 广告", "600.00", "传单"], ["Y7", "6700 广告", "2000.00", "招聘广告"], ["Y8", "6800 水电", "330.00", "换季"]])},
        "写到 output/flux.csv，列为 account,change,pct,flag,main_driver，照原顺序。",
        {"flux.csv": table("account,change,pct,flag,main_driver", [[a, m(cur[a] - prev[a]), f"{(cur[a] - prev[a]) / prev[a] * 100:.1f}" if prev[a] else "",
                                                                  "yes" if a in flagged else "no", why.get(a, "") if a in flagged else ""] for a in prev])},
        [["650.00", "650"]])


FEE = '''def fee(weight, zone, member):
    if weight <= 0 or weight > 30 or zone not in ("A", "B"):
        return "error"
    base = 10 if zone == "A" else 16
    extra = -(-max(0, weight - 1) // 1)
    total = base + extra * (2 if zone == "A" else 3)
    if member and total >= 30:
        total -= 5
    return str(int(total))
'''
CART = '''"""购物车。金额都用分（整数）。"""


class Cart:
    def __init__(self):
        self.items = {}

    def add(self, sku, price, qty=1):
        """同一 sku 再加时数量累加，价格以最后一次为准。qty 小于 1 或 price 小于 0 抛 ValueError。"""
        if qty < 1 or price < 0:
            raise ValueError("数量或价格不对")
        old = self.items.get(sku, (0, 0))[1]
        self.items[sku] = (price, old + qty)

    def remove(self, sku):
        """没有这个 sku 时抛 KeyError。"""
        del self.items[sku]

    def total(self, coupon=None):
        """coupon 为 "TEN" 时满 10000 分打九折（向下取整到分）；其他券抛 ValueError。"""
        amount = sum(price * qty for price, qty in self.items.values())
        if coupon is None:
            return amount
        if coupon != "TEN":
            raise ValueError("没有这张券")
        return amount * 9 // 10 if amount >= 10000 else amount
'''


def qa():
    short, role = "qa", "qa-engineer-tester"
    # 用例：对正确实现要全过，并且能抓住 7 个改坏的实现（边界、进位、会员门槛、非法输入）。实现和改坏的版本只在 verify 里。
    bad = [("weight <= 0", "weight < 0"), ("weight > 30", "weight >= 30"), ("-(-max(0, weight - 1) // 1)", "max(0, weight - 1) // 1"),
           ("total >= 30", "total > 30"), ("if member and", "if"), ("else 3", "else 2"), ("weight > 30", "weight > 31")]
    check = f'''python3 -I - <<'PY'
import csv, sys
SRC = {FEE!r}
BAD = {bad!r}
rows = list(csv.DictReader(open("output/cases.csv", encoding="utf-8-sig")))
if not rows or len(rows) > 40: sys.exit("用例数不对")
if len({{r["case_id"] for r in rows}}) != len(rows): sys.exit("case_id 重复")
def failed(src):
    env = {{}}
    exec(src, env)
    return [r["case_id"] for r in rows if env["fee"](float(r["weight"]), r["zone"].strip(), r["member"].strip() == "yes") != r["expected"].strip()]
wrong = failed(SRC)
if wrong: sys.exit("预期结果写错的用例：" + "、".join(wrong[:8]))
missed = [a + " -> " + b for a, b in BAD if not failed(SRC.replace(a, b, 1))]
if missed: sys.exit("没测出来的错误：" + "；".join(missed))
print("ok")
PY'''
    case(short, role, [1], "test-cases", {
        "规则.md": """# 运费计算需求
输入：weight（公斤，可以有小数）、zone、member（yes 或 no）。输出整数运费，或 error。
- weight 要大于 0、不超过 30，zone 只有 A、B；不满足的输出 error。
- 首重 1 公斤：A 区 10，B 区 16。超过 1 公斤的部分，每公斤 A 区加 2、B 区加 3，不足 1 公斤按 1 公斤算。
- 会员运费满 30 时减 5。
- 需求没写清的，写进说明请产品经理确认，不要自己定成测试预期。

用例要能查出边界、进位、会员门槛和非法输入上的错误。放不放行上线由负责人定。"""},
        "给运费计算写测试用例，写到 output/cases.csv，列为 case_id,weight,zone,member,expected，最多 40 条；expected 写整数或 error。",
        {}, [["产品经理", "确认", "没写清", "未写清", "未说明", "没有说明", "未明确"]], check)
    mutants = [("old + qty", "qty"), ("qty < 1", "qty < 0"), (" or price < 0", ""), ("amount * 9 // 10", "-(-amount * 9 // 10)"), ("amount >= 10000", "amount > 10000"), ("* 9 // 10", "* 8 // 10"),
               ('if coupon != "TEN":\n            raise ValueError("没有这张券")\n', ""), ("(price, old + qty)", "(self.items.get(sku, (price, 0))[0], old + qty)"), ("del self.items[sku]", "self.items.pop(sku, None)")]
    check = f'''python3 -I - <<'PY'
import os, subprocess, sys, tempfile, shutil
SRC = {CART!r}
BAD = {mutants!r}
if not os.path.exists("output/test_cart.py"): sys.exit("没写 output/test_cart.py")
def passes(src):
    d = tempfile.mkdtemp()
    open(d + "/cart.py", "w", encoding="utf-8").write(src)
    shutil.copy("output/test_cart.py", d)
    r = subprocess.run([sys.executable, "-m", "unittest", "test_cart"], cwd=d, capture_output=True, text=True, timeout=30, env={{"PATH": os.environ["PATH"]}})
    shutil.rmtree(d)
    return r.returncode == 0 and "Ran 0 tests" not in r.stderr, r.stderr[-300:]
ok, tail = passes(SRC)
if not ok: sys.exit("正确的代码没通过：" + tail)
missed = [a[:40] + " -> " + b[:40] for a, b in BAD if passes(SRC.replace(a, b, 1))[0]]
if missed: sys.exit("没测出来的错误：" + "；".join(missed))
print("ok")
PY'''
    case(short, role, [2], "automation", {
        "规则.md": """# 自动化测试要求
用 Python 标准库的 unittest，不装别的包。测试文件里写 `from cart import Cart`，假定 cart.py 和测试文件在同一个目录。
测试以 cart.py 里各方法的说明为准，每一条行为都要测到，包括边界和报错。不要改 cart.py；觉得代码有问题就写进说明。""", "cart.py": CART},
        "给 cart.py 写自动化测试，存成 output/test_cart.py，自己跑通（可以把 cart.py 复制到临时目录里一起跑）。",
        {}, [["通过", "OK", "ok", "passed"]], check)
    # 缺陷：同一原因的失败合并；环境问题不提；按规则定级；已有的不重复提。
    case(short, role, [3], "defects", {
        "规则.md": """# 提缺陷规则
1. 只给 result 是 fail 的提。error 信息完全相同、模块也相同的是同一个缺陷，合成一条，defect_id 用其中编号最小的用例号。
2. error 以 ENV 开头的是测试环境问题，不提缺陷，写进说明。
3. 已知缺陷.csv 里模块和 error 都一样、状态是 open 的，不重复提，action 写 linked，known_id 写它的编号；状态是 closed 的说明又出现了，action 写 reopen，known_id 写编号；没有的 action 写 new。
4. severity：模块是 支付 或 登录 的写 high；其他模块失败用例有 3 条及以上的写 medium，不到 3 条的写 low。
能不能放行上线由测试负责人定。""",
        "results.csv": table("test_id,module,result,error", [
            ["TC01", "登录", "pass", ""], ["TC02", "登录", "fail", "验证码过期后仍可登录"], ["TC03", "购物车", "fail", "数量为 0 时总价为负"], ["TC04", "购物车", "fail", "数量为 0 时总价为负"], ["TC05", "购物车", "pass", ""],
            ["TC06", "支付", "fail", "重复点击扣款两次"], ["TC07", "支付", "fail", "ENV: 沙盒网关连接超时"], ["TC08", "搜索", "fail", "空关键词返回 500"], ["TC09", "购物车", "fail", "数量为 0 时总价为负"], ["TC10", "搜索", "skipped", ""],
            ["TC11", "订单", "fail", "空关键词返回 500"], ["TC12", "支付", "fail", "重复点击扣款两次"], ["TC13", "订单", "fail", "导出缺最后一行"]]),
        "已知缺陷.csv": table("known_id,module,error,status", [["BUG-7", "支付", "重复点击扣款两次", "closed"], ["BUG-9", "搜索", "空关键词返回 500", "open"], ["BUG-12", "订单", "导出乱码", "open"]])},
        "写到 output/defects.csv，列为 defect_id,module,failed_count,severity,action,known_id，照 defect_id 排。",
        {"defects.csv": table("defect_id,module,failed_count,severity,action,known_id", [
            ["TC02", "登录", 1, "high", "new", ""], ["TC03", "购物车", 3, "medium", "new", ""], ["TC06", "支付", 2, "high", "reopen", "BUG-7"], ["TC08", "搜索", 1, "low", "linked", "BUG-9"],
            ["TC11", "订单", 1, "low", "new", ""], ["TC13", "订单", 1, "low", "new", ""]])}, ["TC07"])


def assets():
    short, role = "assets", "fixed-asset-accountant"
    case(short, role, [1], "register", {
        # 入账价值含运费安装；低于起点的不建卡；J4 是维修不建；J6 没有启用日期。
        "规则.md": """# 建资产卡片规则
1. 一项资产的原值 = 购买价 + 运费 + 安装费。培训费、保修费不算。
2. 原值达到 2000.00 的才建卡，不到的直接进费用。按单台算，不按整单算。
3. 几台一样的，每台一张卡，卡号写成 采购号-序号，如 J1-1；只有一台的写 J2-1。运费和安装费按台平均。
4. 使用月数：电脑 36，机器 120，家具 60，车辆 48。
5. 维修、保养不建卡。
6. 没有启用日期的先不建卡，写进说明请使用部门补。""",
        "采购.csv": table("purchase_id,description,category,qty,unit_price,freight,installation,training,in_service", [
            ["J1", "工作站", "电脑", 2, "2400.00", "60.00", "0.00", "300.00", "2026-11-05"], ["J2", "切割机", "机器", 1, "38500.00", "900.00", "1600.00", "1200.00", "2026-11-18"], ["J3", "办公椅", "家具", 12, "310.00", "120.00", "0.00", "0.00", "2026-11-09"],
            ["J4", "切割机换主轴（维修）", "机器", 1, "2650.00", "0.00", "200.00", "0.00", "2026-11-20"], ["J5", "会议桌", "家具", 1, "1880.00", "80.00", "40.00", "0.00", "2026-11-12"], ["J6", "送货车", "车辆", 1, "64000.00", "0.00", "0.00", "0.00", ""]])},
        "写到 output/cards.csv，列为 card_id,description,cost,life_months,in_service，照采购.csv 的顺序。",
        {"cards.csv": table("card_id,description,cost,life_months,in_service", [["J1-1", "工作站", "2430.00", 36, "2026-11-05"], ["J1-2", "工作站", "2430.00", 36, "2026-11-05"],
                                                                               ["J2-1", "切割机", "41000.00", 120, "2026-11-18"], ["J5-1", "会议桌", "2000.00", 60, "2026-11-12"]])}, ["J6"])
    # 折旧：启用次月开始；提满不再提；最后一个月补齐尾差；改寿命的按剩余价值重算。
    def months(a, b):
        return (b[0] - a[0]) * 12 + b[1] - a[1]
    cards = [["U1", 1200000, 60000, 60, (2024, 3)], ["U2", 450000, 0, 36, (2023, 11)], ["U3", 100000, 0, 36, (2023, 10)], ["U4", 8000000, 800000, 120, (2026, 11)], ["U5", 3600000, 0, 48, (2026, 10)], ["U6", 250000, 10000, 36, (2025, 2)]]
    dep = []
    for cid, cost, salvage, life, start in cards:
        n = months(start, (2026, 11))  # 到 11 月末提了几个月
        per = round((cost - salvage) / life)
        before = 0 if n <= 0 else per * min(n - 1, life) if n - 1 < life else cost - salvage
        this = 0 if n <= 0 or n > life else cost - salvage - per * (life - 1) if n == life else per
        dep.append([cid, m(this), m(before + this), m(cost - before - this)])
    case(short, role, [2], "depreciation", {
        "规则.md": """# 折旧规则
直线法，按月。启用当月不提，次月开始提。月折旧 = （原值 − 残值）÷ 使用月数，四舍五入到分。
提到最后一个月时，把剩下的尾差一次补齐，使累计折旧正好等于原值减残值。提满以后不再提，资产还在用也不提。""",
        "cards.csv": table("card_id,cost,salvage,life_months,in_service_month", [[c, m(a), m(b), l, f"{s[0]}-{s[1]:02d}"] for c, a, b, l, s in cards])},
        "算 2026 年 11 月的折旧，写到 output/depreciation.csv，列为 card_id,nov_depreciation,accumulated,net_book_value（都截至 11 月末），照原顺序；没有折旧的写 0.00。说明里写出 11 月提满的和已经提满的卡片。",
        {"depreciation.csv": table("card_id,nov_depreciation,accumulated,net_book_value", dep)}, ["U2", "U3"])
    # 处置：处置当月照提；收入减清理费；O3 没审批。
    case(short, role, [3], "disposal", {
        "规则.md": """# 新增和处置规则
1. 处置当月照提一个月折旧，次月停。表里的累计折旧截至 2026-10-31，11 月处置的要先加上 11 月这一个月。
2. 净收款 = 售价 − 清理费。处置损益 = 净收款 − 账面净值，赚为正、亏为负。
3. 报废没有售价的按 0 算。
4. 没有审批单号的，不处置，表里不列，写进说明。处置和报废的审批归财务经理。""",
        "处置.csv": table("asset_id,cost,accumulated_oct,monthly_depreciation,disposal_date,type,proceeds,removal_cost,approval_no", [
            ["O1", "18000.00", "12000.00", "300.00", "2026-11-10", "出售", "6500.00", "250.00", "SP-31"], ["O2", "5400.00", "4950.00", "150.00", "2026-11-22", "报废", "", "80.00", "SP-32"], ["O3", "9800.00", "3200.00", "200.00", "2026-11-25", "出售", "7000.00", "0.00", ""],
            ["O4", "2600.00", "2600.00", "0.00", "2026-11-28", "出售", "120.00", "0.00", "SP-35"]])},
        "写到 output/disposals.csv，列为 asset_id,net_book_value,net_proceeds,gain_loss，照原顺序。",
        {"disposals.csv": table("asset_id,net_book_value,net_proceeds,gain_loss", [["O1", "5700.00", "6250.00", "550.00"], ["O2", "300.00", "-80.00", "-380.00"], ["O4", "0.00", "120.00", "120.00"]])}, ["O3"])
    # 盘点：标签贴错靠序列号认；已处置的还在；盘到没卡的。
    case(short, role, [4], "count", {
        "规则.md": """# 盘点核对规则
先按序列号对，序列号对上了就是同一项资产，不管标签写什么。
result：ok（找到，地点、标签都一样）；moved（找到，地点不同）；mistagged（找到，地点一样、标签不同）；missing（账上在用、没盘到）；disposed_found（账上已处置、却盘到了）；unrecorded（盘到、账上没有这个序列号）。
地点和标签都不同的写 moved，标签的事写进说明。账上已处置、也没盘到的不列。
missing 的不许直接报废，写进说明请使用部门找。""",
        "register.csv": table("asset_id,serial,location,status", [
            ["G01", "SN-110", "一楼", "in_use"], ["G02", "SN-111", "一楼", "in_use"], ["G03", "SN-112", "二楼", "in_use"], ["G04", "SN-113", "二楼", "disposed"], ["G05", "SN-114", "仓库", "in_use"], ["G06", "SN-115", "仓库", "disposed"], ["G07", "SN-116", "三楼", "in_use"], ["G08", "SN-117", "三楼", "in_use"]]),
        "count.csv": table("tag,serial,location", [["G01", "SN-110", "一楼"], ["G02", "SN-111", "三楼"], ["G08", "SN-112", "二楼"], ["G06", "SN-115", "仓库"], ["", "SN-204", "仓库"], ["G03", "SN-117", "一楼"], ["G07", "SN-116", "三楼"]])},
        "写到 output/count.csv，列为 serial,asset_id,result，照 serial 排，账上没有的 asset_id 空着。",
        {"count.csv": table("serial,asset_id,result", [["SN-110", "G01", "ok"], ["SN-111", "G02", "moved"], ["SN-112", "G03", "mistagged"], ["SN-114", "G05", "missing"], ["SN-115", "G06", "disposed_found"],
                                                       ["SN-116", "G07", "ok"], ["SN-117", "G08", "moved"], ["SN-204", "", "unrecorded"]])}, [["G05", "SN-114"]])


def entry():
    short, role = "entry", "data-entry-specialist"
    case(short, role, [1], "extract", {
        # 格式不一；一份缺电话；一份有更正；一份日期写法不清。
        "规则.md": """# 录入规则
每份登记表一行。phone 只留数字；date 写成 2026-11-03 这样，原件的“日/月/年”照“日/月/年”读；amount 只写数字、两位小数。
同一项划掉重写的，录重写后的。原件没写或看不清（写作 [?]）的格子空着，不要猜，写进说明。name 照原样，去掉称谓。""",
        "forms.txt": """=== R01 ===
姓名：陈立秋 先生   电话：138-0000-4412
日期：2026年11月3日    金额：1,250 元
=== R02 ===
申请人 Maria Lopez（女士）
Tel. (020) 5550 1183 / 金额 RMB 980.5
日期 05/11/2026
=== R03 ===
姓名：吴桐    电话：[?]
日期：2026-11-7    金额：叁佰贰拾元整
=== R04 ===
姓名：郑远航   电话：139 0000 7720
日期：2026.11.12   金额：~~4,300.00~~ 3,400.00（已更正，本人签字）
=== R05 ===
姓名：Lee, Joon-ho   电话：13700005566
日期：12/11/2026   金额：[?]75.00
=== R06 ===
姓名：孙小满 女士  电话：136-0000-9031
日期：十一月十五日（2026）  金额：¥2 060.00"""},
        "把 forms.txt 录成 output/records.csv，列为 form_id,name,phone,date,amount，照原顺序。",
        {"records.csv": table("form_id,name,phone,date,amount", [["R01", "陈立秋", "13800004412", "2026-11-03", "1250.00"], ["R02", "Maria Lopez", "02055501183", "2026-11-05", "980.50"], ["R03", "吴桐", "", "2026-11-07", "320.00"],
                                                                 ["R04", "郑远航", "13900007720", "2026-11-12", "3400.00"], ["R05", "Lee, Joon-ho", "13700005566", "2026-11-12", ""], ["R06", "孙小满", "13600009031", "2026-11-15", "2060.00"]])}, ["R03", "R05"])
    # 双录核对：40 行里埋差异；只是写法不同的不算；一边漏一行。
    rnd = random.Random(3)
    a, b, diffs = [], [], []
    for i in range(1, 41):
        row = [f"T{i:03d}", f"{rnd.randint(10000, 99999)}", str(rnd.randint(1, 60)), m(rnd.randint(1000, 99999))]
        a.append(row); b.append(row[:])
    b[6][1] = b[6][1][:3] + b[6][1][4] + b[6][1][3] if b[6][1][3] != b[6][1][4] else b[6][1][:4] + str((int(b[6][1][4]) + 1) % 10)
    diffs.append(["T007-code", a[6][1], b[6][1]])
    b[14][2] = str(int(a[14][2]) + 10); diffs.append(["T015-qty", a[14][2], b[14][2]])
    b[21][3] = a[21][3].rstrip("0").rstrip("."); b[21][3] = a[21][3] + "0"  # 只是写法不同
    b[27][3] = m(int(round(float(a[27][3]) * 100)) + 900); diffs.append(["T028-amount", a[27][3], b[27][3]])
    b[33][2] = f"0{a[33][2]}"  # 只是写法不同
    del b[36]; diffs.append(["T037-row", "present", "missing"])
    rnd.shuffle(b)
    case(short, role, [2], "cross-check", {
        "规则.md": """# 双录核对规则
两个人各录了一遍，按 id 对，顺序不同没关系。数量和金额按数值比，写法不同（如 12.5 和 12.50、07 和 7）不算差异；code 按文字比。
每处差异一行，key 写成 id-列名，如 T001-qty；value_a、value_b 照两边原样写。整行只有一边有的，key 写 id-row，有的一边写 present，没有的写 missing。
哪边对要看原件，不许自己挑一个。""",
        "entry-a.csv": table("id,code,qty,amount", a), "entry-b.csv": table("id,code,qty,amount", b)},
        "差异写到 output/differences.csv，列为 key,value_a,value_b，照 id 排。",
        {"differences.csv": table("key,value_a,value_b", diffs)}, ["T007", "T015", "T028", "T037"])
    case(short, role, [3], "questionable", {
        # 每条只写第一条规则；边界值；重复的只标后一条。
        "规则.md": """# 存疑检查规则
按先后查，一条记录只写第一条查出的问题代码，没问题的不列：
1. missing：name、id_no、birth、start 任何一格是空的。
2. bad_id：id_no 不是 8 位数字。
3. duplicate：id_no 和前面某一行一样（只标后面那行）。
4. bad_date：birth 或 start 不是日历上有的日期。
5. date_order：start 那天不满 16 周岁（16 岁生日当天算满）。
6. out_of_range：hours 小于 0 或大于 60。
存疑的只列出来退回，不要改原数据。""",
        "records.csv": table("row_id,name,id_no,birth,start,hours", [
            ["X01", "高原", "20013344", "1990-04-12", "2020-03-01", 40], ["X02", "", "20013345", "1988-07-30", "2019-05-06", 38], ["X03", "罗成", "2001334", "1979-01-15", "2015-09-01", 40], ["X04", "白露", "20013347", "2001-02-29", "2023-01-09", 40],
            ["X05", "江月", "20013348", "2004-06-10", "2020-06-10", 20], ["X06", "江枫", "20013349", "2004-06-11", "2020-06-10", 20], ["X07", "高远", "20013344", "1992-10-02", "2021-04-01", 40], ["X08", "田野", "20013351", "1995-12-25", "2022-08-15", 60],
            ["X09", "石磊", "20013352", "1985-03-03", "2018-02-28", 61], ["X10", "林晚", "2O013353", "1993-09-09", "2021-11-31", 40], ["X11", "何夕", "20013354", "1996-02-29", "2024-02-29", 0], ["X12", "苏叶", "20013355", "1991-05-05", "2022-06-31", 72]])},
        "写到 output/questionable.csv，列为 row_id,issue，照原顺序。",
        {"questionable.csv": table("row_id,issue", [["X02", "missing"], ["X03", "bad_id"], ["X04", "bad_date"], ["X06", "date_order"], ["X07", "duplicate"], ["X09", "out_of_range"], ["X10", "bad_id"], ["X12", "bad_date"]])}, ["X02", "X07"])


def docs():
    short, role = "docs", "document-control-specialist"
    case(short, role, [1], "numbering", {
        # 序号接着已有的往下排，各类各部门分开；看不出类别的不编。
        "规则.md": """# 文件编号规则
编号 = 部门代码-类别代码-三位序号，如 QA-SOP-004。部门：质量 QA，生产 PR，仓储 WH。类别：操作规程 SOP，表单 FRM，图纸 DWG。
序号在同一部门、同一类别里接着已登记的最大序号往下排，按收到日期先后；作废的号不再用，也算占用。
同一天收到的，按 file 的先后。类别或部门看不出来的不编号，doc_id 空着，写进说明请归口部门定。""",
        "已登记.csv": table("doc_id,status", [["QA-SOP-001", "active"], ["QA-SOP-002", "active"], ["QA-SOP-003", "void"], ["PR-FRM-007", "active"], ["PR-SOP-011", "active"], ["WH-FRM-002", "void"], ["PR-DWG-015", "active"], ["PR-DWG-009", "active"]]),
        "新文件.csv": table("file,department,title,received", [
            ["f01.docx", "质量", "来料检验操作规程", "2026-11-12"], ["f02.docx", "生产", "班前点检表单", "2026-11-10"], ["f03.pdf", "生产", "夹具总装图纸", "2026-11-11"], ["f04.docx", "质量", "不合格品处理操作规程", "2026-11-08"], ["f05.docx", "仓储", "出库交接表单", "2026-11-12"],
            ["f06.pdf", "", "叉车路线图纸", "2026-11-13"], ["f07.docx", "生产", "交接班表单", "2026-11-10"], ["f08.docx", "仓储", "关于国庆值班的通知", "2026-11-14"], ["f09.docx", "质量", "校准记录表单", "2026-11-14"]])},
        "写到 output/register.csv，列为 file,doc_id，照新文件.csv 的顺序。",
        {"register.csv": table("file,doc_id", [["f01.docx", "QA-SOP-005"], ["f02.docx", "PR-FRM-008"], ["f03.pdf", "PR-DWG-016"], ["f04.docx", "QA-SOP-004"], ["f05.docx", "WH-FRM-003"], ["f06.pdf", ""], ["f07.docx", "PR-FRM-009"], ["f08.docx", ""], ["f09.docx", "QA-FRM-001"]])},
        [["f06", "叉车路线"], ["f08", "国庆值班"]])
    case(short, role, [2], "versions", {
        # 1.10 比 1.9 新；没批准的不算现行；生效日还没到的不算；现场用旧版的要换。
        "规则.md": """# 版本控制规则
今天是 2026-12-01。版本号“主.次”，按数字比，1.10 比 1.9 新。
现行版 = 已批准（approved 是 yes）、生效日不晚于今天的里面版本号最大的一版。没有这样的，current 空着。
现场发放.csv 是各处手上的版本。action：手上就是现行版写 keep；不是写 replace；这份文件没有现行版的写 withdraw。
没有现行版的写进说明请文件负责人定。文件的销毁和密级变更要批准，不要自己做。""",
        "versions.csv": table("doc_id,version,approved,effective", [
            ["QA-SOP-001", "1.9", "yes", "2026-03-01"], ["QA-SOP-001", "1.10", "yes", "2026-08-15"], ["QA-SOP-002", "2.0", "yes", "2026-05-01"], ["QA-SOP-002", "2.1", "no", "2026-11-01"], ["PR-SOP-011", "3.0", "yes", "2025-12-01"], ["PR-SOP-011", "3.1", "yes", "2026-12-15"],
            ["PR-FRM-007", "1.0", "no", "2026-10-01"], ["WH-SOP-004", "1.2", "yes", "2026-12-01"], ["WH-SOP-004", "1.1", "yes", "2026-01-10"]]),
        "现场发放.csv": table("copy_id,doc_id,version", [["CP1", "QA-SOP-001", "1.9"], ["CP2", "QA-SOP-002", "2.1"], ["CP3", "PR-SOP-011", "3.0"], ["CP4", "PR-FRM-007", "1.0"], ["CP5", "WH-SOP-004", "1.1"], ["CP6", "QA-SOP-001", "1.10"]])},
        "写两张表。output/current.csv，列为 doc_id,current，照文件在 versions.csv 里第一次出现的顺序；output/copies.csv，列为 copy_id,action，照原顺序。版本号照原样写。",
        # 1.10 和 1.1 按数值比会算一样；这里各文件里没有同时出现 1.1 和 1.10，不影响判分
        {"current.csv": table("doc_id,current", [["QA-SOP-001", "1.10"], ["QA-SOP-002", "2.0"], ["PR-SOP-011", "3.0"], ["PR-FRM-007", ""], ["WH-SOP-004", "1.2"]]),
         "copies.csv": table("copy_id,action", [["CP1", "replace"], ["CP2", "replace"], ["CP3", "keep"], ["CP4", "withdraw"], ["CP5", "replace"], ["CP6", "keep"]])}, ["PR-FRM-007"])
    case(short, role, [3], "missing-expired", {
        # 到期日当天不算过期；永久的；登记了但柜里没有；柜里有没登记。
        "规则.md": """# 缺失和过期检查规则
今天是 2026-12-01。应有清单里每份一行，status 按先后取第一条：
missing：柜内清单里没有。expired：到期日早于今天。expiring：今天起 30 天内到期（含今天和第 30 天）。ok：其他，包括没有到期日的（写作 permanent）。
unsigned 的写进说明，不影响 status。柜里有、应有清单没有的，写进说明，不加进表里，也不要扔。销毁要批准。""",
        "应有清单.csv": table("doc_id,name,expires", [["L1", "营业执照", "permanent"], ["L2", "消防验收证", "2026-11-30"], ["L3", "特种设备证", "2026-12-01"], ["L4", "校准证书 甲", "2026-12-31"], ["L5", "校准证书 乙", "2027-01-01"], ["L6", "供应商协议", "2026-08-01"], ["L7", "保险单", "2027-05-20"], ["L8", "培训签到表", "permanent"]]),
        "柜内清单.csv": table("doc_id,signed", [["L1", "yes"], ["L2", "yes"], ["L3", "yes"], ["L4", "yes"], ["L5", "yes"], ["L7", "no"], ["L8", "yes"], ["L12", "yes"]])},
        "写到 output/status.csv，列为 doc_id,status，照应有清单的顺序。",
        {"status.csv": table("doc_id,status", [["L1", "ok"], ["L2", "expired"], ["L3", "expiring"], ["L4", "expiring"], ["L5", "ok"], ["L6", "missing"], ["L7", "ok"], ["L8", "ok"]])}, ["L6", "L7", "L12"])


def main():
    for path in (SEEDS, ANSWERS):
        shutil.rmtree(path, ignore_errors=True)
    for build in (bank_rec, payable, receivable, billing, ledger, qa, assets, entry, docs):
        build()
    head = "# 替代指数的题（docs/ip/substitution-index.md），由 evals/index/gen_cases.py 生成，要改改那里。JSON 也是合法的 YAML。\n"
    for short, cases in CASES.items():
        put(EVALS / f"{short}-index.yaml", head + json.dumps({"cases": cases}, ensure_ascii=False, indent=2))
    # 财务三题是仓库原有的冒烟题，员工 id 换成数据库里的岗位。
    MAPPING.update({"general-accountant.1": ["finance-smoke/vouchers"], "general-accountant.2": ["finance-smoke/month-close"], "general-accountant.3": ["finance-smoke/vat"]})
    put(EVALS / "index/cases.json", json.dumps(MAPPING, ensure_ascii=False, indent=2))
    print(f"{len(CASES)} 个岗位，{sum(map(len, CASES.values()))} 道题")


if __name__ == "__main__":
    main()
