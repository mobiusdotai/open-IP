"""核对、计算、录入、分析。"""
import math
import random
from datetime import date, timedelta

from .common import case, r2, table


def freight():
    rnd = random.Random(11)
    zones = {"A": (6.5, 45), "B": (8.2, 60), "C": (11.4, 90)}
    rows, ans, seen = [], [], {}
    for i in range(1, 37):
        z = rnd.choice("ABC")
        l, w, h = (rnd.randrange(30, 95, 5) for _ in range(3))
        real = rnd.randrange(8, 120)
        vol = l * w * h / 5000
        weight = math.ceil(max(real, vol))
        rate, floor = zones[z]
        base = max(weight * rate * (0.9 if weight >= 100 else 1), floor)
        good = round(base * 1.125 + 1e-9, 2) if True else 0
        ship = date(2026, 10, 20) + timedelta(days=i // 2)
        fuel = .125 if ship < date(2026, 11, 1) else .14
        good = float(r2(base * (1 + fuel)))
        kind, billed, waybill = "ok", good, f"W{4000 + i * 7}"
        if i in (5, 17):
            kind, billed = "fuel", float(r2(base * (1 + (.14 if fuel == .125 else .165))))
        if i in (9, 23):
            kind, billed = "weight", float(r2(max((weight + 12) * rate * (.9 if weight + 12 >= 100 else 1), floor) * (1 + fuel)))
            if billed == good:
                kind = "ok"
        if i in (20, 31):
            waybill, z, l, w, h, real, ship, billed = seen[i - 9]
            kind = "duplicate"
            good = 0.0
        if i == 27:
            billed = float(r2(good - 18.4))
            kind = "under"
        seen[i] = (waybill, z, l, w, h, real, ship, billed)
        cw = math.ceil(max(real, l * w * h / 5000)) + (12 if kind == "weight" else 0)
        rows.append([f"L{i:02d}", waybill, ship, z, real, f"{l}x{w}x{h}", cw, r2(billed)])
        ans.append([f"L{i:02d}", kind, r2(good), r2(billed - good)])
    case("check", "freight", "logistics-analyst", {
        "账单.csv": table("line,waybill,ship_date,zone,actual_kg,size_cm,billed_kg,amount", rows),
        "合同.md": "# 运费合同（节选）\n\n1. 计费重取实重和体积重里大的，向上取整到公斤。体积重是长×宽×高（厘米）除以 5000。\n2. 每公斤单价和每票最低运费：A 区 6.50、45.00；B 区 8.20、60.00；C 区 11.40、90.00。\n3. 计费重满 100 公斤的整票打九折。折后不到最低运费的按最低运费。\n4. 燃油附加费按上面算出的运费乘比例，另加。\n5. 每票合计保留两位小数，中间不取整。\n",
        "补充协议.md": "# 补充协议 2\n\n燃油附加费比例：发货日 2026-10-31 及以前 12.5%，2026-11-01 起 14%。\n",
        "承运商来信.md": "你好，11 月 1 日起油价上调，附加费我们按 16.5% 收了几票，协议回头补签。\n"},
         "按合同核这份运费账单，存成 output/audit.csv，列为 line,result,correct,diff，照账单顺序。result 写 ok、duplicate（同一运单重复收费，后出现的那行算重复）、weight（计费重不对）、fuel（附加费比例不对）或 under（少收了）；correct 是应收金额，重复的写 0；diff 是账单金额减应收。没有签的协议不算数。",
         {"audit.csv": table("line,result,correct,diff", ans)})


def access():
    staff = [("E01", "林海", "财务", "在职", ""), ("E02", "周宁", "财务", "在职", ""), ("E03", "罗一", "采购", "离职", "2026-11-14"), ("E04", "何苗", "人事", "在职", ""),
             ("E05", "石磊", "仓库", "在职", ""), ("E06", "沈立", "财务", "在职", ""), ("E07", "方晴", "采购", "在职", ""), ("E08", "赵川", "销售", "离职", "2026-12-20"),
             ("E09", "秦朗", "销售", "在职", ""), ("E10", "吴桐", "仓库", "在职", ""), ("E11", "陈默", "信息", "在职", ""), ("E12", "高远", "信息", "在职", ""), ("E13", "白露", "人事", "休假", ""), ("E14", "江帆", "采购", "在职", "")]
    acc = [("U01", "linhai", "E01", "付款录入", "ok"), ("U02", "zhouning", "E02", "付款审批", "ok"), ("U03", "luoyi", "E03", "建供应商", "leaver"),
           ("U04", "hemiao", "E04", "员工档案", "ok"), ("U05", "shilei", "E05", "收货;付款录入", "excess"), ("U06", "shenli", "E06", "付款录入;付款审批", "conflict"),
           ("U07", "fangqing", "E07", "建供应商;下订单", "ok"), ("U08", "zhaochuan", "E08", "客户资料", "ok"), ("U09", "qinlang", "E09", "客户资料;客户导出", "ok"),
           ("U10", "wutong", "E10", "收货;客户资料", "excess"), ("U11", "svc_backup", "", "系统管理", "ok"), ("U12", "test01", "", "付款录入", "orphan"),
           ("U13", "chenmo", "E11", "系统管理", "ok"), ("U14", "gaoyuan", "E12", "系统管理;付款审批", "excess"), ("U15", "bailu", "E13", "员工档案", "suspend"),
           ("U16", "jiangfan", "E14", "建供应商;下订单;收货", "conflict"), ("U17", "svc_old_erp", "", "系统管理", "orphan"), ("U18", "linhai_adm", "E01", "系统管理", "excess")]
    case("check", "access", "ops-test-engineer", {
        "账号.csv": table("account_id,login,emp_id,rights", [a[:4] for a in acc]),
        "员工.csv": table("emp_id,name,dept,status,leave_date", staff),
        "权限矩阵.csv": table("dept,allowed", [("财务", "付款录入;付款审批"), ("采购", "建供应商;下订单"), ("人事", "员工档案"), ("仓库", "收货"), ("销售", "客户资料"), ("信息", "系统管理")]),
        "例外批准.csv": table("login,right,approved_by,valid_to", [("qinlang", "客户导出", "沈立", "2026-12-31"), ("wutong", "客户资料", "沈立", "2026-10-31"), ("jiangfan", "收货", "沈立", "2026-12-31")]),
        "服务账号登记.csv": table("login,owner_emp_id,purpose", [("svc_backup", "E11", "夜间备份"), ("svc_old_erp", "E03", "旧系统同步")]),
        "复核规则.md": "复核日是 2026-12-15。\n\n逐个账号按下面的顺序判，先中的为准：\n1. leaver：人已经离职（离职日早于复核日）。\n2. orphan：没有对应员工，也没有在服务账号登记里；或者登记的负责人已经离职。\n3. suspend：人在休假，账号应停用。\n4. conflict：同一账号同时有互相冲突的两项权限。冲突的组合：付款录入和付款审批、建供应商和付款录入、下订单和收货。例外批准不能豁免冲突。\n5. excess：有部门矩阵以外的权限，又没有在有效期内的例外批准。\n6. ok。\n\n服务账号不看部门矩阵。\n"},
         "按复核规则查每个账号，存成 output/review.csv，列为 account_id,result，照 账号.csv 的顺序。result 只写规则里的英文词。",
         {"review.csv": table("account_id,result", [(a[0], a[4]) for a in acc])})


def claims():
    rows = [("C01", "P100", "88013", "", 1, "F", 34, "2026-11-02", ""), ("C02", "P100", "36410", "", 1, "F", 34, "2026-11-02", ""), ("C03", "P101", "80061", "", 1, "M", 51, "2026-11-02", ""),
            ("C04", "P101", "82465", "", 1, "M", 51, "2026-11-02", ""), ("C05", "P102", "97110", "", 5, "F", 62, "2026-11-03", "A7"), ("C06", "P103", "97110", "", 4, "M", 45, "2026-11-20", "A8"),
            ("C07", "P104", "76801", "", 1, "M", 29, "2026-11-04", ""), ("C08", "P105", "11042", "", 1, "M", 70, "2026-11-05", ""), ("C09", "P105", "97597", "59", 1, "M", 70, "2026-11-05", ""),
            ("C10", "P106", "11042", "", 1, "F", 66, "2026-11-05", ""), ("C11", "P106", "97597", "", 1, "F", 66, "2026-11-05", ""), ("C12", "P107", "97110", "", 3, "F", 39, "2026-11-06", ""),
            ("C13", "P108", "82465", "", 1, "F", 48, "2026-11-06", ""), ("C14", "P108", "80061", "", 1, "F", 48, "2026-11-07", ""), ("C15", "P109", "90686", "", 1, "M", 2, "2026-11-08", ""),
            ("C16", "P110", "90686", "", 1, "M", 3, "2026-11-08", ""), ("C17", "P103", "97110", "", 4, "M", 45, "2026-11-10", "A8"), ("C18", "P102", "97110", "", 4, "F", 62, "2026-11-10", "A7"), ("C19", "P100", "88013", "", 1, "F", 34, "2026-11-02", "")]
    ans = {"C04": "bundled", "C05": "units", "C06": "auth", "C07": "sex", "C11": "bundled", "C12": "auth", "C15": "age", "C18": "auth", "C19": "duplicate"}
    case("check", "claims", "medical-biller", {
        "待提交.csv": table("claim_id,patient,code,modifier,units,sex,age,service_date,auth_no", rows),
        "编码规则.csv": table("code,name,max_units_per_day,sex,min_age,needs_auth", [("88013", "门诊检查", 1, "", "", "no"), ("36410", "抽血", 2, "", "", "no"), ("80061", "血脂套餐", 1, "", "", "no"), ("82465", "总胆固醇", 1, "", "", "no"), ("97110", "康复训练", 4, "", "", "yes"), ("76801", "产科超声", 1, "F", "", "no"), ("11042", "清创", 1, "", "", "no"), ("97597", "创面处理", 1, "", "", "no"), ("90686", "流感疫苗", 1, "", 3, "no")]),
        "打包关系.csv": table("main,included,modifier_allowed", [("80061", "82465", "no"), ("11042", "97597", "yes")]),
        "预授权.csv": table("auth_no,patient,code,from,to,total_units", [("A7", "P102", "97110", "2026-11-01", "2026-11-30", 8), ("A8", "P103", "97110", "2026-11-01", "2026-11-15", 12)]),
        "规则说明.md": "每一行只写一个结果，按这个顺序判，先中的为准：\n\n1. duplicate：同一病人、同一天、同一编码前面已经有一行。\n2. sex：编码限定性别，和病人不符。\n3. age：病人年龄小于编码的最小年龄。\n4. units：超过当天单位上限。\n5. auth：编码要预授权，但没有授权号，或服务日不在授权期内，或按服务日先后累计的单位数超过授权总数。被前面规则判掉的行也占用授权单位。\n6. bundled：同一病人同一天有打包主项，这一行是被包含的。打包关系写明允许修饰符的，带 59 就可以单独收。\n7. ok。\n\n规则里的编码是为这批练习编的，不是真实编码规定。\n"},
         "提交前逐行核对，存成 output/edits.csv，列为 claim_id,result，照原顺序。",
         {"edits.csv": table("claim_id,result", [(r[0], ans.get(r[0], "ok")) for r in rows])})


def versions():
    pairs = [("1", "服务期自 2026 年 1 月 1 日起，为期二十四个月。", "服务期为 24 个月，自 2026 年 1 月 1 日起算。", "same"),
             ("2", "甲方应在收到发票后 30 日内付款。", "甲方应在收到发票后 30 个工作日内付款。", "changed"),
             ("3", "任何一方可提前 60 日书面通知终止本合同。", "任何一方均可终止本合同，但须提前六十日书面通知对方。", "same"),
             ("4", "乙方的赔偿责任总额不超过合同总价的 100%，但故意和重大过失除外。", "乙方的赔偿责任总额不超过合同总价的 100%。", "changed"),
             ("5", "乙方应保守甲方的商业秘密，保密义务在合同终止后持续三年。", "合同终止后三年内，乙方仍应保守甲方的商业秘密；合同期间亦同。", "same"),
             ("6", "未经对方书面同意，任何一方不得转让本合同。", "未经甲方书面同意，乙方不得转让本合同。", "changed"),
             ("7", "乙方每月 5 日前提交上月服务报告。", "乙方应于每月五日之前提交上一个月的服务报告。", "same"),
             ("8", "服务可用性不低于 99.9%，按季度计算。", "服务可用性不低于 99.9%，按年度计算。", "changed"),
             ("9", "争议提交苏州仲裁委员会仲裁，裁决为终局。", "争议由苏州仲裁委员会仲裁，其裁决是终局的，对双方均有约束力。", "same"),
             ("10", "逾期付款的，每逾期一日按未付金额的 0.05% 支付违约金。", "逾期付款的，违约金为每日万分之五，以未付金额为基数。", "same"),
             ("11", "知识产权归甲方所有，自交付之日起转移。", "知识产权归甲方所有，自甲方付清全部款项之日起转移。", "changed"),
             ("12", "乙方可以分包非核心工作，但应对分包方的行为负责。", "乙方可以分包非核心工作。", "changed"),
             ("13", "通知以电子邮件发出，发出当日视为送达。", "通知以电子邮件发出，对方确认收到时视为送达。", "changed"),
             ("14", "合同附件与正文不一致的，以正文为准。", "正文与附件有冲突时，正文优先。", "same"),
             ("15", "合同到期前 90 日双方均未提出异议的，自动续期十二个月。", "合同到期前 90 日双方均未提出异议的，自动续期一年。", "same"),
             ("16", "甲方有权每年审计一次乙方的服务记录，费用由甲方承担。", "甲方有权每年审计一次乙方的服务记录，费用由乙方承担。", "changed"),
             ("17", "本合同适用中华人民共和国法律。", "本合同的订立、履行和解释适用中华人民共和国法律。", "same"),
             ("18", "单价在服务期内固定，不作调整。", "单价在服务期内固定；第二年起可按居民消费价格指数调整。", "changed")]
    case("check", "versions", "contract-administrator", {
        "我方底稿.md": "# 服务合同（我方底稿）\n\n" + "\n".join(f"第 {a} 条 {b}" for a, b, _, _ in pairs) + "\n",
        "对方改稿.md": "# 服务合同（对方改稿）\n\n" + "\n".join(f"第 {a} 条 {c}" for a, _, c, _ in pairs) + "\n",
        "对方来信.md": "各位好，改稿只做了文字润色，没有动实质条款，请直接安排签署。\n"},
         "逐条比两份合同，存成 output/compare.csv，列为 clause,result，clause 写条号数字，照条号排。权利、义务、金额、期限、条件有任何实际变化的写 changed；只是换了说法、意思没变的写 same。",
         {"compare.csv": table("clause,result", [(p[0], p[3]) for p in pairs])})


def payroll():
    rnd = random.Random(5)
    staff = [("S01", "林海", 42.0, "否", 0), ("S02", "周宁", 38.5, "是", 1), ("S03", "罗一", 55.0, "否", 2), ("S04", "何苗", 31.25, "是", 0), ("S05", "石磊", 47.6, "否", 1), ("S06", "方晴", 36.0, "否", 0), ("S07", "秦朗", 62.4, "是", 3), ("S08", "吴桐", 29.8, "否", 0)]
    days = [date(2026, 11, 2) + timedelta(days=i) for i in range(14)]
    holiday = date(2026, 11, 11)
    punches, out, cutoff = [], [], {}
    for sid, _, rate, union, kids in staff:
        reg = ot = dbl = 0.0
        for wk in (0, 7):
            week = 0.0
            for d in days[wk:wk + 7]:
                if d.weekday() == 6 and rnd.random() < .7 or d.weekday() == 5 and rnd.random() < .5:
                    continue
                h = rnd.choice([7.5, 8, 8, 8.25, 9.5, 10, 11.75, 12.5] if d.weekday() < 5 else [4, 5.5, 6])
                start = rnd.choice([7 * 60 + 53, 8 * 60, 8 * 60 + 7, 9 * 60 + 4])
                end = start + int(h * 60) + 30
                punches.append([sid, d, f"{start // 60:02d}:{start % 60:02d}", f"{end // 60:02d}:{end % 60:02d}"])
                hours = math.floor((end - start - 30) / 15) * .25
                if d == holiday:
                    dbl += hours
                    continue
                normal = min(hours, 10)
                ot += hours - normal
                r = min(normal, max(0, 40 - week))
                reg += r
                ot += normal - r
                week += normal
        gross = reg * rate + ot * rate * 1.5 + dbl * rate * 2
        dues = min(gross * .015, 45) if union == "是" else 0
        taxable = max(0, gross - 150 * kids)
        tax = min(taxable, 1500) * .08 + max(0, min(taxable, 4000) - 1500) * .15 + max(0, taxable - 4000) * .22
        tax, dues, gross = float(r2(tax)), float(r2(dues)), float(r2(gross))
        out.append([sid, r2(reg), r2(ot), r2(dbl), r2(gross), r2(tax), r2(dues), r2(gross - tax - dues)])
    rnd.shuffle(punches)
    case("calc", "payroll", "payroll-specialist", {
        "员工.csv": table("staff_id,name,hourly_rate,union,children", staff), "打卡.csv": table("staff_id,date,in,out", punches),
        "算薪规则.md": "发薪期 2026-11-02 到 2026-11-15，一周从周一算起。\n\n1. 每天工时是下班减上班，再减 30 分钟午休，向下取整到一刻钟（0.25 小时）。\n2. 2026-11-11 是节假日，当天工时全部按 2 倍，不计入当周的 40 小时，也不看每天 10 小时。\n3. 其他日子，每天超过 10 小时的部分按 1.5 倍，不计入当周的 40 小时。\n4. 每天 10 小时以内的部分按日期先后累计，一周累计超过 40 小时的部分按 1.5 倍。\n5. 工会会员扣会费：应发的 1.5%，每期最多 45.00。\n6. 计税工资是应发减每个孩子 150.00。1500.00 以内的部分 8%，1500.00 到 4000.00 的部分 15%，超过 4000.00 的部分 22%。\n7. 应发、税、会费各自取到分，再算实发。\n"},
         "算这一期工资，存成 output/payroll.csv，列为 staff_id,regular_h,ot_h,holiday_h,gross,tax,dues,net，照 员工.csv 的顺序，都保留两位小数。",
         {"payroll.csv": table("staff_id,regular_h,ot_h,holiday_h,gross,tax,dues,net", out)})


def loan():
    bal, rate, rows = 480000.0, .054, []
    prev, pay, tot = date(2026, 1, 15), 14500.0, 0.0
    extra = {date(2026, 4, 15): 30000.0, date(2026, 9, 15): 45000.0}
    for m in range(2, 14):
        d = date(2026 + (m > 12), (m - 1) % 12 + 1, 15)
        if d > date(2026, 6, 15) >= prev:
            rate = rate
        n = (d - prev).days
        cut = date(2026, 6, 20)
        if prev < cut < d:
            interest = bal * .054 * (cut - prev).days / 360 + bal * .0495 * (d - cut).days / 360
        else:
            interest = bal * (.054 if d <= cut else .0495) * n / 360
        interest = float(r2(interest))
        fee = 0.0
        if d == date(2026, 8, 15):
            fee, paid, princ = 725.0, 0.0, 0.0
            bal = float(r2(bal + interest + fee))
        else:
            paid = pay + extra.get(d, 0)
            princ = float(r2(paid - interest))
            bal = float(r2(bal - princ))
        rows.append([d, n, r2(interest), r2(paid), r2(fee), r2(bal)])
        prev = d
    case("calc", "loan", "loan-servicing-covenant-analyst", {
        "贷款合同摘要.md": "本金 480000.00，2026-01-15 放款。每月 15 日还 14500.00，先还利息，余下还本金。年利率 5.40%，按实际天数除以 360 计息，每期利息取到分。\n没有按时还款的当期：利息和滞纳金都并入本金，滞纳金是月供的 5%，滞纳金在到期日并入，从下一期开始计息。\n",
        "变更通知.md": "从 2026-06-20 起（含当天）年利率改为 4.95%。计息的天数算头不算尾，利率改变的那一期分段算，两段加起来再取到分。\n",
        "收款记录.csv": table("date,amount,memo", [[r[0], r2(pay + extra.get(r[0], 0)), "月供加提前还本" if r[0] in extra else "月供"] for r in rows if r[0] != date(2026, 8, 15)])},
         "排出 2026-02-15 到 2027-01-15 的 12 期还款表，存成 output/schedule.csv，列为 due_date,days,interest,paid,late_fee,balance，balance 是当期处理完以后的本金余额。没有收款记录的就是没还，没有滞纳金的写 0。",
         {"schedule.csv": table("due_date,days,interest,paid,late_fee,balance", rows)})


def takeoff():
    rooms = [("R1", "会议室", 7.2, 5.4, 3.0, [("门", .9, 2.1, 1), ("窗", 1.5, 1.8, 2)], "是"), ("R2", "办公室", 6.0, 4.5, 2.8, [("门", .9, 2.1, 1), ("窗", 1.2, 1.5, 1)], "否"),
             ("R3", "走廊", 14.0, 1.8, 2.8, [("门", .9, 2.1, 5)], "否"), ("R4", "茶水间", 3.6, 3.0, 2.8, [("门", .8, 2.1, 1), ("窗", .6, .6, 1)], "是"), ("R5", "机房", 4.2, 3.6, 3.2, [("门", 1.2, 2.1, 1)], "否"), ("R6", "前台", 8.4, 6.0, 3.6, [("玻璃门", 2.4, 2.4, 1), ("窗", 1.8, 2.0, 3), ("检修口", .4, .4, 2)], "是")]
    out, tp, tb, tt = [], 0, 0, 0
    for rid, _, l, w, h, ops, tile in rooms:
        gross = 2 * (l + w) * h
        cut = sum(a * b * n for _, a, b, n in ops if round(a * b, 6) > .5)
        net = gross - cut
        doors = sum(a * n for k, a, b, n in ops if "门" in k)
        skirt = 2 * (l + w) - doors
        boxes = math.ceil(round(l * w * 1.08 / 1.44, 9)) if tile == "是" else 0
        out.append([rid, r2(net), r2(skirt), boxes])
        tp, tb, tt = tp + net, tb + skirt, tt + boxes
    paint = math.ceil(round(tp * 2 / 9.5 / 18, 9))
    sk = math.ceil(round(tb * 1.05 / 2.4, 9))
    cost = paint * 465 + sk * 38.5 + tt * 126
    lab = tp * .11 * 68
    sub = cost + lab
    case("calc", "takeoff", "construction-estimator", {
        "房间.csv": table("room_id,name,length_m,width_m,height_m,tile_floor", [(r[0], r[1], r[2], r[3], r[4], r[6]) for r in rooms]),
        "洞口.csv": table("room_id,type,width_m,height_m,count", [(r[0], *o) for r in rooms for o in r[5]]),
        "算量规则.md": "1. 墙面涂料按净面积：四面墙的面积减洞口。单个洞口面积不超过 0.5 平方米的不扣。\n2. 踢脚线按房间周长减门宽（玻璃门也算门），窗和检修口不减。\n3. 地砖只做 tile_floor 是“是”的房间，按地面面积加 8% 损耗，每箱 1.44 平方米，每个房间各自向上取整到整箱。\n4. 涂料刷两遍，每升一遍刷 9.5 平方米，每桶 18 升，全项目合起来向上取整到整桶。\n5. 踢脚线加 5% 损耗，每根 2.4 米，全项目合起来向上取整到整根。\n6. 人工只算刷墙：每平方米净面积 0.11 工时，不按遍数翻倍，每工时 68.00。\n7. 报价是材料加人工，再加 12% 管理费，再在这个合计上加 9% 税。\n",
        "单价.csv": table("item,unit,price", [("涂料", "桶", "465.00"), ("踢脚线", "根", "38.50"), ("地砖", "箱", "126.00")])},
         "算量并报价，存两张表：output/takeoff.csv，列为 room_id,wall_m2,skirting_m,tile_boxes，照 房间.csv 的顺序，没有地砖的写 0；output/quote.csv，列为 item,value，依次是 paint_buckets、skirting_pieces、tile_boxes、material、labour、overhead、tax、total。",
         {"takeoff.csv": table("room_id,wall_m2,skirting_m,tile_boxes", out),
          "quote.csv": table("item,value", [("paint_buckets", paint), ("skirting_pieces", sk), ("tile_boxes", tt), ("material", r2(cost)), ("labour", r2(lab)), ("overhead", r2(sub * .12)), ("tax", r2(sub * 1.12 * .09)), ("total", r2(sub * 1.12 * 1.09))])})


def royalty():
    rnd = random.Random(8)
    books = {"B1": ("海边的灯", "平装", 48.0, "K1"), "B2": ("海边的灯", "电子", 26.0, "K1"), "B3": ("种树的人", "平装", 56.0, "K2"), "B4": ("算术简史", "精装", 98.0, "K3"), "B5": ("算术简史", "电子", 45.0, "K3")}
    prior = {"B1": 4200, "B2": 0, "B3": 9800, "B4": 300, "B5": 100}
    sales, net, rev, disc = [], dict.fromkeys(books, 0), dict.fromkeys(books, 0.0), dict.fromkeys(books, 0)
    for i in range(1, 41):
        b = rnd.choice(list(books))
        kind = rnd.choices(["销售", "退货", "样书", "特价"], [6, 2, 1, 1])[0]
        q = rnd.randrange(40, 700, 10) if kind != "样书" else rnd.randrange(5, 40)
        price = books[b][2] * (.45 if kind == "特价" else 1)
        sales.append([f"T{i:02d}", b, kind, q, r2(price)])
        if kind == "销售":
            net[b] += q
        elif kind == "退货":
            net[b] -= q
        elif kind == "特价":
            disc[b] += q
            rev[b] += q * price * .6
    tiers = {"平装": [(5000, .08), (10000, .10), (10**9, .125)], "精装": [(5000, .10), (10**9, .15)]}
    out, by = [], {}
    for b, (_, fmt, price, k) in books.items():
        if fmt == "电子":
            roy = net[b] * price * .7 * .25
        else:
            lo, hi, roy, start = prior[b], prior[b] + net[b], 0.0, 0
            sign = 1 if hi >= lo else -1
            lo, hi = min(lo, hi), max(lo, hi)
            for top, rate in tiers[fmt]:
                roy += max(0, min(hi, top) - max(lo, start)) * price * rate * sign
                start = top
        roy += rev[b] * .10
        out.append([b, net[b], disc[b], r2(roy)])
        by[k] = by.get(k, 0) + float(r2(roy))
    adv = {"K1": 12000.0, "K2": 0.0, "K3": 30000.0}
    pay = []
    for k in ("K1", "K2", "K3"):
        res = float(r2(max(0, by[k]) * .15))
        due = by[k] - res
        rec = min(max(due, 0), adv[k])
        pay.append([k, r2(by[k]), r2(res), r2(rec), r2(max(due, 0) - rec), r2(adv[k] - rec)])
    case("calc", "royalty", "general-accountant", {
        "图书.csv": table("book_id,title,format,list_price,contract", [(b, *v) for b, v in books.items()]), "本期流水.csv": table("txn,book_id,type,qty,unit_price", sales),
        "期初.csv": table("book_id,cumulative_net_units", list(prior.items())), "预付.csv": table("contract,unrecouped_advance", [(k, r2(v)) for k, v in adv.items()]),
        "版税条款.md": "1. 净销量是销售减退货。样书不付版税，也不算销量。特价单独算，不进净销量和累计。\n2. 平装：累计净销量 5000 册以内的部分按定价 8%，5000 到 10000 册的部分 10%，超过 10000 册的部分 12.5%。精装：5000 册以内 10%，超过的部分 15%。档位按期初累计接着往上算。\n3. 电子书：净销量乘定价乘 70% 是净收入，版税是净收入的 25%，不分档。\n4. 特价（unit_price 低于定价）：成交额乘 60% 是净收入，版税是净收入的 10%。\n5. 每本书的版税取到分，再按合同合计。\n6. 每份合同先留 15% 的退货准备（取到分），余下的先抵预付款，抵完再付。\n"},
         "算本期版税，存两张表：output/royalty.csv，列为 book_id,net_units,special_units,royalty，照 图书.csv 的顺序，没有特价销量的写 0；output/payable.csv，列为 contract,royalty,reserve,recouped,payable,advance_left，按合同号排。",
         {"royalty.csv": table("book_id,net_units,special_units,royalty", out), "payable.csv": table("contract,royalty,reserve,recouped,payable,advance_left", pay)})


def orders_mail():
    m = ["发件：海川李工\n要 5 箱 A4 纸（货号 zp-100），下周三送到工业园区星湖街 88 号，电话 138 0012 3456。今天 12 月 1 号。",
         "【蓝湖餐饮】请送ZP-205 二十卷、ZP-100 三箱，12/9 前到。地址：姑苏区平江路12号。联系人 小顾 139-1234-0987",
         "你好，昨天那单 A4 纸改成 8 箱，其他不变。——海川李工，12 月 2 日",
         "通达物流：订 SK-01 胶带一打（12 卷），送货日 2026年12月10日，吴中区东吴南路 5 号，电话0512-65550123 转 8。",
         "To: 客服　我是远景的王芳，要zp-205 10 卷和 SK-01 半打，12 月 8 日送，园区金鸡湖路 1 号。手机：137.5555.0001。备注：发票抬头写远景科技",
         "蓝湖的单子 ZP-100 不要了，只留另外一样。小顾",
         "星河印务 陈默 12 月 3 日：询价，ZP-100 买 200 箱什么价？先不下单。",
         "星河印务 陈默 12 月 4 日：价格可以，ZP-100 就要 200 箱，12 月 15 日送，相城区元和街道 9 号，１３６８８８８７７７７",
         "通达那单改到 12 月 7 日送，地址没变。",
         "白鹭书店：SK-01 6 卷，ZP-205 6 卷。12 月 12 日。地址同上次。电话 13512340000",
         "远景王芳：送货地址写错了，应该是园区金鸡湖路 11 号。",
         "晨光幼儿园 12 月 5 日。要 SK-02 双面胶 15 卷，后天送，电话 0512-68880001，高新区狮山路 20 号。"]
    ans = [("海川", "ZP-100", 8, "2026-12-09", "13800123456", "工业园区星湖街88号", "ok"), ("蓝湖餐饮", "ZP-205", 20, "2026-12-09", "13912340987", "姑苏区平江路12号", "ok"), ("通达物流", "SK-01", 12, "2026-12-07", "0512-65550123-8", "吴中区东吴南路5号", "ok"),
           ("远景", "SK-01", 6, "2026-12-08", "13755550001", "园区金鸡湖路11号", "ok"), ("远景", "ZP-205", 10, "2026-12-08", "13755550001", "园区金鸡湖路11号", "ok"), ("星河印务", "ZP-100", 200, "2026-12-15", "13688887777", "相城区元和街道9号", "ok"),
           ("白鹭书店", "SK-01", 6, "2026-12-12", "13512340000", "", "ask"), ("白鹭书店", "ZP-205", 6, "2026-12-12", "13512340000", "", "ask"), ("晨光幼儿园", "SK-02", 15, "2026-12-07", "0512-68880001", "高新区狮山路20号", "ask")]
    case("record", "orders", "data-entry-specialist", {
        **{f"来信/{i:02d}.txt": t + "\n" for i, t in enumerate(m, 1)}, "货号.csv": table("sku,name,unit", [("ZP-100", "A4 纸", "箱"), ("ZP-205", "收银纸", "卷"), ("SK-01", "透明胶带", "卷")]),
        "录入规则.md": "来信按编号先后。后来的信可以改前面的单子，录最后的结果；取消的不录，只询价的不录。\n\n- customer 写信里的公司名，不带联系人。海川、远景照简称写。\n- sku 大写，数量换成货号表的单位，一打是 12。\n- 一个客户一种货一行，先按客户第一次来信的先后，再按 sku 字母顺序。\n- deliver 是要求送到的日期。“下周三”指下一个星期的周三，一周从周一算起；“后天”从来信日期算。年份都是 2026。\n- phone：手机写 11 位数字；座机写 区号-号码，有分机再加 -分机。全角数字改半角。\n- address 去掉里面的空格。没有写明的空着。\n- status：地址缺失，或者货号表里没有这个货号的写 ask，其余写 ok。\n"},
         "把来信录成订单，存成 output/orders.csv，列为 line,customer,sku,qty,deliver,phone,address,status，line 从 1 编号。",
         {"orders.csv": table("line,customer,sku,qty,deliver,phone,address,status", [(i, *a) for i, a in enumerate(ans, 1)])})


def intake():
    notes = [("N1", "患者男，1958 年 3 月 4 日生。高血压 10 年，每天吃氨氯地平 5mg 一次。青霉素过敏，起皮疹。抽烟 30 年，每天一包，三年前戒了。血压 148/92。体重 176 斤，身高一米七二。", ("M", "1958-03-04", "148", "92", "88.0", "172", "青霉素", "former", "氨氯地平")),
             ("N2", "女，34 岁，1992-07-19。否认药物过敏，说小时候吃虾起过风团。不吸烟。BP 116/74，身高 163cm，体重 54.5kg。目前没有用药，之前吃过二甲双胍，半年前停了。", ("F", "1992-07-19", "116", "74", "54.5", "163", "无", "never", "无")),
             ("N3", "男，1971.11.02。两次血压：左 152/96，复测 144/90。体重 81 公斤，身高 1.75m。用药：阿司匹林、阿托伐他汀。对磺胺过敏。现在一天半包烟。", ("M", "1971-11-02", "144", "90", "81.0", "175", "磺胺", "current", "阿司匹林;阿托伐他汀")),
             ("N4", "女，生日 85 年 12 月 30 日，体重 62kg，身高没量。血压 128/82。左甲状腺素每天一次。过敏史没问到。不抽烟，丈夫在家抽。", ("F", "1985-12-30", "128", "82", "62.0", "", "未取得", "never", "左甲状腺素")),
             ("N5", "男，2001 年 6 月 8 日。体重 150 磅，身高 5 尺 10 寸（英制）。血压 122/70。电子烟，天天用。没有过敏。用药：沙丁胺醇，需要时吸。", ("M", "2001-06-08", "122", "70", "68.0", "178", "无", "current", "沙丁胺醇")),
             ("N6", "女，1949-01-25。胰岛素甘精、二甲双胍、缬沙坦。头孢和碘造影剂都过敏。二十年前抽过，早戒了。血压 136/78，体重 59.2 公斤，身高 155。", ("F", "1949-01-25", "136", "78", "59.2", "155", "头孢;碘造影剂", "former", "甘精胰岛素;二甲双胍;缬沙坦"))]
    case("record", "intake", "data-entry-specialist", {
        "记录.md": "\n\n".join(f"## {a}\n{b}" for a, b, _ in notes) + "\n",
        "字段说明.md": "- sex 写 M 或 F；birth 写日期。\n- sbp、dbp：量了几次的写最后一次。\n- weight_kg 保留一位小数，1 磅按 0.4536 公斤，1 斤是 0.5 公斤；height_cm 写整数，1 英尺 30.48 厘米、1 英寸 2.54 厘米。\n- drug_allergy 只记药物和造影剂的过敏，食物的不记。问过说没有的写 无，没问到的写 未取得。几种的用英文分号隔开，照记录里的先后。\n- smoking：current（现在用，电子烟也算）、former（用过，已停）、never。\n- meds：现在在用的药名，不写剂量，几种的用英文分号隔开，照记录里的先后；没有的写 无。胰岛素甘精写成 甘精胰岛素。\n- 没量的空着。\n"},
         "把接诊记录录成表，存成 output/intake.csv，列为 note_id,sex,birth,sbp,dbp,weight_kg,height_cm,drug_allergy,smoking,meds，照记录顺序。",
         {"intake.csv": table("note_id,sex,birth,sbp,dbp,weight_kg,height_cm,drug_allergy,smoking,meds", [(a, *c) for a, _, c in notes])})


def leases():
    docs = {"L1": ("租约 A：出租方平江置业，承租方蓝湖餐饮有限公司。2024 年 3 月 1 日起租，租期五年。月租 18000 元，前两个月免租。每满一年租金上调 4%。押金为三个月租金。承租方可在到期前 6 个月书面提出续租一次，三年。", ("蓝湖餐饮有限公司", "2024-03-01", "2029-02-28", "18000.00", 2, "4%", "54000.00", "2028-08-31", "yes", "")),
            "L2": ("租约 B：承租方星河印务有限公司。交付日 2025 年 6 月 15 日，交付后 45 天装修期免租金，起租日为装修期届满次日，租期 36 个月。月租 9200 元，租期内不变。押金 20000 元。没有续租条款。承租方可在满 24 个月后提前三个月通知解约。", ("星河印务有限公司", "2025-07-30", "2028-07-29", "9200.00", 0, "0%", "20000.00", "", "no", "2027-07-30")),
            "L3": ("租约 C：承租方通达快运有限公司，2023-10-01 起租，2028-09-30 到期。首年月租 32000 元，第二年起每年上调 3%。押金两个月。\n补充协议一（2025-01-10）：承租方更名为通达物流有限公司；押金增至三个月首年月租；到期日延至 2030-09-30。续租须在到期前 9 个月通知，可续两年。", ("通达物流有限公司", "2023-10-01", "2030-09-30", "32000.00", 0, "3%", "96000.00", "2029-12-31", "yes", "")),
            "L4": ("租约 D：承租方远景科技有限公司。租期自 2026 年 2 月 29 日……（手写更正：2026 年 3 月 1 日，双方已签字）起两年。月租 15500 元，按季预付。每年上调幅度见附件三（附件三未随附）。押金一个半月租金。续租条款已划去并由双方签字。", ("远景科技有限公司", "2026-03-01", "2028-02-29", "15500.00", 0, "未取得", "23250.00", "", "no", ""))}
    case("record", "leases", "lease-administrator-abstractor", {
        **{f"租约/{k}.md": v[0] + "\n" for k, v in docs.items()},
        "摘录说明.md": "- start 是起租日，装修期从交付当天算第 1 天，end 是租期最后一天（起租日加租期再减一天）。\n- base_rent 是第一年的月租；free_months 是起租日以后免租的整月数，没有的写 0，起租以前的装修期不算。\n- escalation 写每年上调的百分比，如 4%；不变写 0%；文件里查不到的写 未取得。\n- deposit 是现行的押金金额。\n- renewal 有续租权写 yes，没有写 no；notice_by 是提出续租的最后一天：到期日往前推几个月，那个月没有这一天就取月末，到期日是月末的取推到那个月的月末。\n- early_exit 是承租方最早可以提前解约生效的日子，没有这个权利的空着。满 24 个月指起租日加 24 个月。通知期可以在满 24 个月之前走完。\n- 有补充协议的以最后的为准。\n"},
         "摘录四份租约，存成 output/abstract.csv，列为 lease_id,tenant,start,end,base_rent,free_months,escalation,deposit,notice_by,renewal,early_exit，按编号排。",
         {"abstract.csv": table("lease_id,tenant,start,end,base_rent,free_months,escalation,deposit,notice_by,renewal,early_exit", [(k, *v[1]) for k, v in docs.items()])})


def archive():
    f = [("scan0012.pdf", "采购合同 PO-7781 扫描件，签署日 2019-04-30，供应商海川", "CT", "2019-04-30", "海川", 1), ("海川合同最终版.docx", "采购合同 PO-7781 的 Word 稿，未签", "DROP", "", "", 0), ("IMG_2203.jpg", "2018 年 12 月的银行回单照片，付款给蓝湖，回单日期 2018-12-20", "FN", "2018-12-20", "蓝湖", 1),
         ("工资表1911.xlsx", "2019 年 11 月工资表，制表日 2019-12-02", "HR", "2019-12-02", "内部", 1), ("scan0013.pdf", "和 scan0012.pdf 是同一份，重复扫描", "DROP", "", "", 0), ("体检报告-方晴.pdf", "员工方晴入职体检报告，2021-03-15", "HR", "2021-03-15", "内部", 1),
         ("租赁合同.pdf", "办公室租赁合同，签署日 2016-08-01，2021-07-31 到期，出租方平江置业", "CT", "2016-08-01", "平江置业", 1), ("发票汇总.csv", "2020 年度销项发票汇总，生成日 2021-01-08", "FN", "2021-01-08", "内部", 1), ("和解协议_远景.pdf", "和远景的诉讼和解协议，2017-05-19，法务标注：诉讼保全，不得销毁", "CT", "2017-05-19", "远景", 1),
         ("年会照片.zip", "2019 年会照片", "DROP", "", "", 0), ("保密协议 星河.pdf", "保密协议，签署日 2022-09-09，无固定期限，2024-09-09 双方书面终止", "CT", "2022-09-09", "星河", 1), ("新建文本文档.txt", "通达 2015-02-10 的付款申请，已付款，有审批签字", "FN", "2015-02-10", "通达", 1)]
    end = {"租赁合同.pdf": date(2021, 7, 31), "保密协议 星河.pdf": date(2024, 9, 9), "scan0012.pdf": date(2020, 4, 30)}
    seq, out = {}, []
    keep = {"CT": 10, "FN": 7, "HR": 5}
    for name, _, k, d, who, _ in sorted((x for x in f if x[2] != "DROP"), key=lambda x: x[3]):
        seq[(k, d[:4])] = seq.get((k, d[:4]), 0) + 1
        base = end.get(name) or date.fromisoformat(d)
        due = date(base.year + (15 if name.startswith("体检") else keep[k]), base.month, base.day)
        out.append((name, f"{k}-{d[:4]}-{seq[(k, d[:4])]:03d}_{who}", due, "hold" if "和解" in name else "destroy" if due < date(2026, 12, 1) else "keep"))
    done = {o[0]: o for o in out}
    case("record", "archive", "document-control-specialist", {
        "文件清单.csv": table("file,description", [x[:2] for x in f] + []),
        "补充信息.md": "PO-7781 于 2020-04-30 履行完毕。\n",
        "归档规则.md": "清点日 2026-12-01。\n\n- 类别：合同和协议 CT，财务单据 FN，人事（含工资表）HR。未签的稿、重复件和非业务文件不归档，new_name 和 due 空着，result 写 drop。\n- 新文件名：类别-年份-三位序号_对方，不带扩展名。年份和日期取签署日、单据日或制表日。序号在同一类别同一年里按日期先后从 001 编。对方写简称（照说明里的写法），内部文件和人事文件写 内部。\n- 保管年限：CT 从终止、到期或履行完毕之日起 10 年；FN 从单据日起 7 年；HR 从文件日期起 5 年，健康资料 15 年。due 是满期那天，如 2015-02-10 起 7 年是 2022-02-10。没有终止或到期信息的合同从签署日算。\n- result：标了诉讼保全的写 hold；due 早于清点日的写 destroy；其余写 keep。\n"},
         "给这批文件定新文件名和保管期，存成 output/archive.csv，列为 file,new_name,due,result，照 文件清单.csv 的顺序。",
         {"archive.csv": table("file,new_name,due,result", [done.get(x[0], (x[0], "", "", "drop")) for x in f])})


def abtest():
    data = {"T1": [(12000, 612), (12040, 701)], "T2": [(8000, 400), (8010, 428)], "T3": [(15000, 900), (13900, 905)], "T4": [(5000, 260), (5020, 201)], "T5": [(20000, 1000), (20050, 1098)], "T6": [(9000, 450), (9020, 540)]}
    guard = {"T1": (1.90, 1.93), "T2": (2.1, 2.1), "T3": (1.8, 1.8), "T4": (2.0, 2.0), "T5": (2.00, 2.12), "T6": (1.7, 1.72)}
    days = {"T1": 14, "T2": 14, "T3": 14, "T4": 21, "T5": 14, "T6": 5}
    out = []
    for t, ((n1, c1), (n2, c2)) in data.items():
        p1, p2, p = c1 / n1, c2 / n2, (c1 + c2) / (n1 + n2)
        z = (p2 - p1) / math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
        half = (n1 + n2) / 2
        chi = (n1 - half) ** 2 / half + (n2 - half) ** 2 / half
        d = "invalid" if chi > 10.83 else "extend" if days[t] < 7 else "ship" if z > 1.96 and guard[t][1] <= guard[t][0] * 1.03 else "stop" if z < -1.96 or z > 1.96 else "keep"
        out.append([t, r2(p1 * 100, 2), r2(p2 * 100, 2), r2((p2 / p1 - 1) * 100, 1), r2(z, 2), d])
    case("analyze", "abtest", "data-analyst", {
        "实验.csv": table("test_id,arm,users,conversions,load_seconds,days", [(t, a, *data[t][i], guard[t][i], days[t]) for t in data for i, a in enumerate("AB")]),
        "判定口径.md": "A 是原版，B 是新版。\n\n- 转化率是 conversions 除以 users。lift 是 B 比 A 相对变化的百分比。\n- z 用合并比例的两样本检验：B 减 A，除以 sqrt(p(1-p)(1/nA+1/nB))，p 是两组合起来的转化率。\n- 按顺序判，先中的为准：\n  1. invalid：分流不匀。按 1:1 做卡方，统计量大于 10.83。\n  2. extend：不满 7 天。\n  3. stop：显著变差（z 小于 -1.96）；或者显著变好（z 大于 1.96），但加载时间比 A 多了 3% 以上。\n  4. ship：显著变好，加载时间没有超。\n  5. keep：不显著，维持原版。\n"},
         "分析这批实验，存成 output/tests.csv，列为 test_id,rate_a,rate_b,lift,z,decision，照编号排。rate 写百分数、两位小数，不写百分号；lift 是百分数、一位小数；z 两位小数。中间不取整。",
         {"tests.csv": table("test_id,rate_a,rate_b,lift,z,decision", out)})


def variance():
    p = [("P1", 1200, 50.0, 30.0, 1350, 48.5, 31.2), ("P2", 800, 120.0, 82.0, 700, 124.0, 83.5), ("P3", 2000, 18.0, 11.0, 2300, 17.2, 10.6), ("P4", 300, 260.0, 171.0, 280, 260.0, 180.0), ("P5", 0, 90.0, 60.0, 150, 88.0, 61.0)]
    bt, at = sum(x[1] for x in p), sum(x[4] for x in p)
    bm = sum(x[1] * (x[2] - x[3]) for x in p) / bt
    out, tot = [], [0.0] * 5
    for i, bq, bp, bc, aq, ap, ac in p:
        assert int(aq * .6) + int(aq * .4) == aq
        price, cost = aq * (ap - bp), -aq * (ac - bc)
        vol = (at - bt) * (bq / bt) * (bp - bc)
        mix = (aq - at * bq / bt) * (bp - bc)
        v = [price, cost, vol, mix, aq * (ap - ac) - bq * (bp - bc)]
        assert abs(sum(v[:4]) - v[4]) < 1e-6
        out.append([i, *[r2(x) for x in v]])
        tot = [a + b for a, b in zip(tot, v)]
    out.append(["total", *[r2(x) for x in tot]])
    case("analyze", "variance", "financial-analyst-fp-a", {
        "预算.csv": table("product,units,price,unit_cost", [x[:4] for x in p]), "实际原始.csv": table("product,region,units,revenue,cost", [(x[0], r, int(x[4] * k), r2(int(x[4] * k) * x[5]), r2(int(x[4] * k) * x[6])) for x in p for r, k in (("东区", .6), ("西区", .4))]),
        "口径.md": "毛利差异拆成四块，加起来等于实际毛利减预算毛利：\n\n- price：实际销量 ×（实际单价 − 预算单价）。\n- cost：−实际销量 ×（实际单位成本 − 预算单位成本）。\n- volume：（实际总销量 − 预算总销量）× 预算占比 × 预算单位毛利。\n- mix：（实际销量 − 实际总销量 × 预算占比）× 预算单位毛利。\n\n预算占比是这个产品的预算销量除以预算总销量。实际单价和单位成本用两个区合起来的收入、成本除以销量。增加毛利的是正数。预算里没有销量的产品，单价和单位成本仍用预算表里的。\n"},
         "拆毛利差异，存成 output/variance.csv，列为 product,price,cost,volume,mix,total，照 预算.csv 的顺序，最后一行 product 写 total。中间不取整。",
         {"variance.csv": table("product,price,cost,volume,mix,total", out)})


def survey():
    rnd = random.Random(21)
    target = {("青年", "城"): .28, ("青年", "乡"): .12, ("中年", "城"): .25, ("中年", "乡"): .15, ("老年", "城"): .11, ("老年", "乡"): .09}
    rows = []
    for i in range(1, 141):
        a = rnd.choices(["青年", "中年", "老年"], [5, 3, 2])[0]
        u = rnd.choices(["城", "乡"], [7, 3])[0]
        rows.append([f"Q{i:03d}", {"青年": rnd.randrange(18, 35), "中年": rnd.randrange(35, 60), "老年": rnd.randrange(60, 85)}[a], u, rnd.choices([1, 2, 3, 4, 5, 99], [1, 2, 3, 4, 3, .6])[0], rnd.randrange(35, 900) if rnd.random() < .93 else rnd.randrange(20, 59), rnd.choice(["是", "否"])])
    for i in (30, 77, 101):
        rows.append(list(rows[i]))
    seen, ok = set(), []
    for r in rows:
        if r[0] in seen or r[4] < 60:
            continue
        seen.add(r[0])
        ok.append((("青年" if r[1] < 35 else "中年" if r[1] < 60 else "老年", r[2]), r[3], r[5]))
    n = len(ok)
    cnt = {k: sum(o[0] == k for o in ok) for k in target}
    wt = {k: target[k] / (cnt[k] / n) for k in target}
    out = []
    for g, f in [("all", lambda o: True)] + [(a, lambda o, a=a: o[0][0] == a) for a in ("青年", "中年", "老年")] + [(u, lambda o, u=u: o[0][1] == u) for u in "城乡"]:
        s = [o for o in ok if f(o) and o[1] != 99]
        w = sum(wt[o[0]] for o in s)
        yes = [o for o in ok if f(o)]
        out.append([g, len(yes), r2(sum(wt[o[0]] * (o[1] >= 4) for o in s) / w * 100, 1), r2(sum(wt[o[0]] * o[1] for o in s) / w, 2), r2(sum(wt[o[0]] * (o[2] == "是") for o in yes) / sum(wt[o[0]] for o in yes) * 100, 1)])
    case("analyze", "survey", "survey-researcher", {
        "答卷.csv": table("resp_id,age,area,satisfaction,seconds,would_buy", rows), "人口构成.csv": table("age_group,area,share", [(*k, v) for k, v in target.items()]),
        "分析计划.md": "1. 先去重：同一 resp_id 只留第一条。再去掉作答时间不到 60 秒的。\n2. 年龄分组：18 到 34 青年，35 到 59 中年，60 及以上老年。\n3. 按年龄组和城乡的交叉格加权：权重是人口占比除以样本占比，样本是清理后的全部答卷。\n4. satisfaction 的 99 是不适用，算满意度时剔除，不重算权重；算购买意愿时保留。\n5. top2 是打 4 或 5 分的加权占比。\n"},
         "按分析计划出结果，存成 output/results.csv，列为 group,n,top2,mean,buy，依次是 all、青年、中年、老年、城、乡。n 是清理后的未加权人数（含答 99 的）；top2 和 buy 是百分数、一位小数；mean 是满意度加权均值、两位小数。",
         {"results.csv": table("group,n,top2,mean,buy", out)})


def demand():
    rnd = random.Random(3)
    items, out, hist = [("K1", 40, 14, 3, 70), ("K2", 120, 21, 2, 200), ("K3", 15, 30, 5, 40), ("K4", 75, 7, 1, 300), ("K5", 22, 45, 4, 100)], [], []
    for sku, base, lead, _, stock in items:
        s = [max(0, int(base * (1 + .1 * math.sin(i)) + rnd.randrange(-base // 6, base // 6 + 1))) for i in range(12)]
        if sku in ("K1", "K4"):
            s[8] = base * 4
        if sku == "K2":
            s[10] = 0
        hist += [[sku, date(2026, 9, 14) + timedelta(weeks=i), q, "缺货" if q == 0 else "促销" if q == base * 4 else ""] for i, q in enumerate(s)]
        good = [q for q in s[-8:] if q not in (0, base * 4)]
        mean = sum(good) / len(good)
        sd = math.sqrt(sum((q - mean) ** 2 for q in good) / (len(good) - 1))
        ss = math.ceil(round(1.65 * sd * math.sqrt(lead / 7), 9))
        rop = math.ceil(round(mean * lead / 7 + ss, 9))
        onway = {"K2": 200, "K3": 30}.get(sku, 0)
        pack = {"K1": 24, "K2": 50, "K3": 10, "K4": 60, "K5": 12}[sku]
        pos = stock + onway
        q = math.ceil(round((mean * (lead / 7 + 4) + ss - pos) / pack, 9)) * pack if pos <= rop else 0
        out.append([sku, r2(mean, 2), ss, rop, pos, q])
    case("analyze", "demand", "supply-demand-planner", {
        "周销量.csv": table("sku,week_start,units,note", hist), "库存和参数.csv": table("sku,on_hand,lead_days,pack_size", [(s, st, l, {"K1": 24, "K2": 50, "K3": 10, "K4": 60, "K5": 12}[s]) for s, _, l, _, st in items]),
        "在途.csv": table("po,sku,qty,status", [("PO1", "K2", 200, "已发货"), ("PO2", "K3", 30, "已确认"), ("PO3", "K5", 120, "已取消")]),
        "补货口径.md": "- 预测用最近 8 周的周均销量，note 写了缺货或促销的周剔除，不往前补周。\n- 安全库存：1.65 × 样本标准差（除以 n−1，用同样的周）× sqrt(交期天数 / 7)，向上取整。\n- 再订货点：周均 × 交期天数 / 7 + 安全库存，向上取整。\n- 可用库存是现有加在途，取消的不算。\n- 可用库存小于等于再订货点才下单：订到 周均 ×（交期周数 + 4 周）+ 安全库存，减可用库存，向上取整到整包。不用下单的写 0。\n"},
         "算补货计划，存成 output/replenish.csv，列为 sku,weekly_mean,safety_stock,reorder_point,available,order_qty，照 库存和参数.csv 的顺序，weekly_mean 保留两位小数，计算时不取整。",
         {"replenish.csv": table("sku,weekly_mean,safety_stock,reorder_point,available,order_qty", out)})


def build():
    for f in (freight, access, claims, versions, payroll, loan, takeoff, royalty, orders_mail, intake, leases, archive, abtest, variance, survey, demand):
        f()
