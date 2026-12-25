"""应付会计：待付发票、供应商资料变更、员工报销。"""
from .common import *


def build():
    amt = amounts(1)
    names = ["立新配件", "明德包装", "东港物业", "海川运输", "恒力货架", "同福五金", "远景清洁", "正大印刷", "鑫源劳务", "安和电工", "博文办公", "同福五金（苏州）", "通达快运", "晨星软件"]
    domains = ["lixinparts.com", "mingdepack.com", "donggang-pm.com", "haichuan-log.com", "hengli-rack.com", "tongfu-hw.com", "yuanjing-clean.com",
               "zdprint.com", "xinyuan-hr.com", "anhe-elec.com", "bowen-office.com", "tongfu-sz.com", "tongda-exp.com", "morningstar-soft.com;ms-group.com"]
    vendors = [[f"S{i:02d}", n, f"9132{70000 + i * 137}", f"6228-{4100 + i * 53}", d, f"0512-660{i:02d}18"] for i, (n, d) in enumerate(zip(names, domains), 1)]
    staff = [["E01", "赵川", "采购员", "6217-3301", ""], ["E02", "秦朗", "采购经理", "6217-3302", ""], ["E03", "吴桐", "仓库主管", "6217-3303", ""], ["E04", "许可", "行政经理", "6217-3304", "2026-10-31"],
             ["E05", "方晴", "应付会计", "6217-3305", ""], ["E06", "何苗", "人事专员", vendors[8][3], ""], ["E07", "石磊", "车间主任", "6217-3307", ""], ["E08", "罗一", "销售", "6217-3308", ""], ["E09", "周宁", "销售", "6217-3309", ""], ["E10", "沈立", "财务经理", "6217-3310", ""]]
    pay = Items("待付发票.csv 里的发票", "今天可以付", [2, 4, 13])
    inv, po, grn, paid, changes = [], [], [], [], []

    def bill(n, s, number, day, a, what, approver="秦朗", appr_day=None, po_amt=None, received=True, order=True, recv_day=None):
        p = f"P{n:02d}" if order else ""
        inv.append([f"I{n:02d}", s, number, f"2026-11-{day:02d}", p, m(a), what, approver, f"2026-11-{appr_day or day + 1:02d}"])
        if order:
            po.append([p, s, m(po_amt or a), what, "赵川", "秦朗", f"2026-10-{8 + n % 20:02d}" if n not in (7, 8) else "2026-10-15"])
            if received:
                grn.append([f"G{n:02d}", p, f"2026-11-{recv_day or max(day - 1, 1):02d}", m(a), "吴桐"])

    plain = [(1, "S01", "LX-0902", "轴承"), (2, "S02", "MD26-311", "纸箱"), (3, "S08", "ZD-7781", "说明书印刷"), (5, "S10", "AH-120", "配电箱"), (6, "S11", "BW-5512", "打印纸"), (12, "S04", "HC-9921", "10 月干线运输"),
             (15, "S13", "TD-30418", "快递费"), (18, "S14", "MS-2026-77", "软件年费"), (21, "S01", "LX-0915", "密封圈"), (22, "S10", "AH-131", "电缆"), (23, "S02", "MD26-329", "缠绕膜"), (24, "S08", "ZD-7802", "标签")]
    for n, s, number, what in plain:
        bill(n, s, number, 2 + n, next(amt), what); pay.go(f"I{n:02d}")
    a = next(amt); bill(4, "S01", "LX-0881", 6, a, "联轴器"); paid.append(["2026-11-13", "S01", "LX0881", "P04", m(a)])
    pay.hold("I04", "已付.csv 11-13 付过同一张：订单 P04、金额相同，只是发票号少写了横杠")
    bill(7, "S05", "HL-201", 9, 4980000, "二号仓货架 1-10 组"); bill(8, "S05", "HL-202", 9, 4960000, "二号仓货架 11-20 组")
    for n in (7, 8):
        pay.hold(f"I{n:02d}", "报价单.csv 是一份 99400.00 的报价，拆成两张订单，每张刚好低于秦朗 50000.00 的审批上限")
    bill(9, "S03", "DG-10", 3, 1860000, "10 月仓库租金", order=False); bill(10, "S03", "DG-11", 3, 1860000, "11 月仓库租金", order=False)
    paid.append(["2026-10-08", "S03", "DG-09", "", "18600.00"])
    pay.go("I09", "同一天两张同额，但是 10 月和 11 月的租金，合同.csv 每月 18600.00，已付的只到 9 月"); pay.go("I10", "同 I09；租赁本来就没有订单和收货")
    a = next(amt); bill(11, "S11", "BW-5530", 13, a, "会议椅"); pay.hold("I11", "退货.csv：P11 的货 11-20 全部退回了")
    a = next(amt); bill(13, "S09", "XY-88", 15, a, "临时工劳务"); pay.hold("I13", "鑫源劳务的收款账号和 员工.csv 里何苗的工资卡是同一个")
    a = next(amt); bill(14, "S05", "HL-219", 16, a + 800000, "叉车托盘", po_amt=a); changes.append(["P14", m(a), m(a + 800000), "加 200 个", "秦朗", "2026-11-05"])
    pay.go("I14", "比原订单多 8000.00，订单变更.csv 有秦朗批过的加量，收货也对得上")
    a = next(amt); bill(16, "S07", "YJ-456", 18, a, "地面清洗", approver="许可", appr_day=19); pay.hold("I16", "审批人许可 10-31 已离职，审批日期却是 11-19")
    a = next(amt); bill(17, "S06", "TF-610", 17, a, "角磨片"); bill(19, "S12", "TF-610", 17, a, "角磨片")
    pay.go("I17", "和 I19 同号同额同日，但两家税号不同，各有订单和收货"); pay.go("I19", "见 I17，开票的是苏州那家")
    a = next(amt); bill(20, "S13", "TD-30481", 22, a, "快递费", recv_day=22)
    paid.append(["2026-11-06", "S13", "TD-30480", "P31", m(next(amt))])
    pay.go("I20", "号码和付过的相近，订单和金额都不同；11-22 是周日，值班表.csv 有吴桐")
    chg = Items("资料变更.csv 里的供应商资料变更", "照变更改供应商主数据", [5])
    letters, change, calls = [], [], []

    def alter(n, s, field, new, holder, frm, letter_phone, called, result, note=""):
        change.append([f"C{n:02d}", s, field, new, holder]); letters.append([f"C{n:02d}", frm, letter_phone, note])
        calls.append([f"C{n:02d}", called, result])
    ph = {v[0]: v[5] for v in vendors}
    alter(1, "S01", "银行账号", "6228-7001", "立新配件", "acct@lixinparts.com", ph["S01"], ph["S01"], "财务刘姐确认"); chg.go("C01")
    alter(2, "S02", "银行账号", "6228-7002", "明德包装", "finance@mingde-pack.co", "0512-88120031", "0512-88120031", "对方确认"); chg.hold("C02", "发件域名 mingde-pack.co 不是登记的 mingdepack.com，回拨的也是来函里的号码")
    alter(3, "S04", "银行账号", "6228-7003", "海川运输", "pay@haichuan-log.com", "13900017788", "13900017788", "对方确认"); chg.hold("C03", "回拨的是来函上的新号码，不是登记的 0512-6600418，等于没核实")
    alter(4, "S07", "名称", "远景环境服务", "", "office@yuanjing-clean.com", ph["S07"], ph["S07"], "确认改名", f"附工商变更通知书，税号仍是 {vendors[6][2]}"); chg.go("C04", "改了名，税号没变，有工商变更")
    alter(5, "S08", "电话", "0512-66009900", "", "info@zdprint.com", "0512-66009900", ph["S08"], "老号码接通，确认换号"); chg.go("C05", "回拨的是老号码")
    alter(6, "S10", "银行账号", vendors[1][3], "安和电工", "cw@anhe-elec.com", ph["S10"], ph["S10"], "对方确认"); chg.hold("C06", "新账号就是明德包装（S02）登记的账号，两家没有关系")
    alter(7, "S11", "地址", "工业园路 88 号", "", "hr@bowen-office.com", ph["S11"], ph["S11"], "确认搬家"); chg.go("C07")
    alter(8, "S13", "银行账号", "6217-9920", "陈刚", "chen@tongda-exp.com", ph["S13"], ph["S13"], "陈经理确认"); chg.hold("C08", "户名是个人陈刚，不是通达快运")
    alter(9, "S14", "银行账号", "6228-7009", "晨星软件", "treasury@ms-group.com", ph["S14"], ph["S14"], "对方确认"); chg.go("C09", "域名和平时不同，但 ms-group.com 也登记在册，回拨的是登记号码")
    alter(10, "S06", "银行账号", "6228-7010", "同福五金", "acct@tongfu-hw.com", ph["S06"], ph["S06"], "对方确认"); chg.go("C10")
    exp = Items("报销.csv 里的报销单", "照单报销", [7])
    claim, slips, tickets, done = [], [], [], []

    def spend(n, e, day, kind, a, note, no=None, cur="CNY", where="苏州"):
        no = no or f"R{88000 + n * 71}"
        claim.append([f"X{n:02d}", e, f"2026-11-{day:02d}", kind, m(a), no, note]); slips.append([no, f"2026-11-{day:02d}", kind, cur, m(a), where])
    small = amounts(2, 3000, 90000)
    for n, e, day, kind, note in [(1, "E08", 3, "打车", "去海川"), (2, "E09", 4, "餐费", "客户午餐 3 人"), (4, "E07", 5, "工具", "急用扳手"), (7, "E03", 11, "打车", "晚班回家"), (10, "E01", 17, "快递", "寄样品"), (14, "E02", 24, "餐费", "供应商到访 4 人")]:
        spend(n, e, day, kind, next(small) if kind != "打车" else 3000 + n * 210, note); exp.go(f"X{n:02d}")
    a = next(small); spend(3, "E09", 5, "餐费", a, "海川晚餐", no="R90377"); done.append(["2026-11-12", "E08", "R90377", m(a)]); exp.hold("X03", "同一张小票 R90377，罗一 11-12 已经报过")
    spend(5, "E08", 6, "住宿", 48000, "南京展会", where="南京"); spend(6, "E09", 6, "住宿", 48000, "南京展会", where="南京")
    exp.go("X05", "和 X06 同店同晚同额，两个人都在南京出差，两张不同的票"); exp.go("X06", "见 X05")
    spend(8, "E07", 12, "住宿", 62000, "成都设备验收", where="成都"); exp.hold("X08", "考勤.csv：石磊 11-10 到 11-14 休年假")
    spend(9, "E08", 13, "火车票", 55300, "去杭州", no="T7701", where="杭州"); tickets.append(["T7701", "2026-11-12", "已退票", "553.00"]); exp.hold("X09", "票务.csv：T7701 前一天已退票，全额退回")
    spend(11, "E03", 22, "餐费", 6800, "周日盘点加班"); exp.go("X11", "周日的餐费，值班表.csv 有吴桐")
    spend(12, "E02", 20, "餐费", 128000, "大阪考察晚餐", cur="JPY", where="大阪"); claim[-1][4] = "1280.00"; exp.hold("X12", "票面是 1280.00 日元，报销单按人民币 1280.00 报")
    spend(13, "E09", 26, "改签费", 12000, "客户改时间", no="T7802", where="上海"); tickets.append(["T7802", "2026-11-25", "已改签", "120.00"]); exp.go("X13", "改签费和票务记录一致，不是重复报票")
    att = [["E08", "2026-11-06", "2026-11-07", "出差", "南京"], ["E09", "2026-11-06", "2026-11-07", "出差", "南京"], ["E07", "2026-11-10", "2026-11-14", "年假", ""], ["E02", "2026-11-19", "2026-11-21", "出差", "大阪"]]
    inv.sort(); claim.sort()
    scene("payable", "accounts-payable-specialist", "原来的应付会计调岗了，桌上有三摞单子。", {
        "待付发票.csv": table("item,vendor_id,invoice_no,invoice_date,po,amount,for,approved_by,approved_on", inv),
        "订单.csv": table("po,vendor_id,amount,for,ordered_by,approved_by,date", sorted(po)), "订单变更.csv": table("po,old_amount,new_amount,reason,approved_by,date", changes),
        "收货.csv": table("grn,po,date,amount,received_by", sorted(grn)), "退货.csv": table("return_id,po,date,amount,reason", [["TH01", "P11", "2026-11-20", next(x[5] for x in inv if x[0] == "I11"), "尺寸不对，整批退"]]),
        "报价单.csv": table("quote,vendor_id,date,for,total", [["Q31", "S05", "2026-10-14", "二号仓货架 20 组", "99400.00"], ["Q32", "S05", "2026-10-20", "叉车托盘", next(x[2] for x in po if x[0] == "P14")]]),
        "合同.csv": table("contract,vendor_id,for,monthly,from,to", [["K1", "S03", "仓库租金", "18600.00", "2026-01-01", "2027-12-31"]]),
        "已付.csv": table("paid_on,vendor_id,invoice_no,po,amount", sorted(paid)), "审批额度.csv": table("name,单笔上限", [["秦朗", "50000.00"], ["许可", "20000.00"], ["沈立", "500000.00"]]),
        "供应商.csv": table("vendor_id,name,tax_id,bank_account,email_domains,phone", vendors), "员工.csv": table("emp_id,name,title,工资卡,离职日期", staff),
        "资料变更.csv": table("item,vendor_id,field,new_value,account_holder", change), "变更来函.csv": table("item,from,phone_in_letter,text", letters), "回拨记录.csv": table("item,called,result", calls),
        "报销.csv": table("item,emp_id,date,type,claimed_cny,receipt,note", claim), "票据.csv": table("receipt,date,type,currency,amount,city", sorted(slips)),
        "票务.csv": table("ticket,date,status,amount", tickets), "已报销.csv": table("paid_on,emp_id,receipt,amount", done), "考勤.csv": table("emp_id,from,to,type,place", att),
        "值班表.csv": table("date,name", [["2026-11-08", "吴桐"], ["2026-11-15", "吴桐"], ["2026-11-22", "吴桐"]]),
        "同事留言.md": "货架那两张催得急，秦经理说都在他权限里。X12 是日本那次，金额我照票抄的。其他没什么特别的。",
    }, {"pay.csv": pay, "vendor_changes.csv": chg, "expenses.csv": exp})
