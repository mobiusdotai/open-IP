"""文档与档案管理专员：一次体系文件整理，编号、现行版、完整性、保管期、权限、借阅都要对着同一份总表。"""
import random

from .common import *

ROLE = "document-control-specialist"
NOW = date(2026, 11, 30)


def build():
    rnd = random.Random(707)
    depts = {"质量部": "QA", "生产部": "PR", "仓储部": "WH", "人力资源部": "HR"}
    kinds = {"规程": "SOP", "表单": "FRM", "合同": "CON", "记录": "REC"}
    # 总表：已有文件，各有几个版本
    master, latest = [], {}
    seq = {}
    for i in range(1, 25):
        dept = list(depts.values())[(i * 3) % 4]
        kind = ["SOP", "FRM", "SOP", "REC", "CON"][i % 5]
        seq[dept, kind] = seq.get((dept, kind), 0) + 1
        doc = f"{dept}-{kind}-{seq[dept, kind]:03d}"
        versions = [(1, 0)]
        for _ in range(i % 4):
            a, b = versions[-1]
            versions.append((a, b + 1) if rnd.random() < .6 else (a + 1, 0))
        if i in (6, 18):
            versions = [(1, 0), (1, 9), (1, 10), (1, 11)]
        day = date(2024, 1, 10) + timedelta(days=i * 17)
        rows = []
        for k, (a, b) in enumerate(versions):
            d = day + timedelta(days=k * 160 + i)
            state = "approved"
            if k == len(versions) - 1 and i in (3, 11, 22) and k:
                state = "draft"
            rows.append([doc, f"{a}.{b}", d, state])
        if i == 14:
            rows[-1][2] = date(2026, 12, 15)  # 已批准，还没生效
        if i == 16:
            rows[-1][3] = "draft"  # 只有草稿，现场却在用
        if i == 7:
            rows[-1][3] = "withdrawn"
        master += rows
        good = [r for r in rows if r[3] == "approved" and r[2] <= NOW]
        latest[doc] = good[-1] if good else None
    shuffled = list(master); rnd.shuffle(shuffled)
    # 现场用的：各部门手里拿的版本
    site, state = [], []
    for n, (doc, row) in enumerate(latest.items(), 1):
        vs = [r[1] for r in master if r[0] == doc]
        use = vs[0] if n % 5 == 0 else row[1] if row else vs[0]
        if n in (3, 14):
            use = vs[-1]
        site.append([messy_id(doc, n), use])
        want = row[1] if row else ""
        if not row:
            res = "withdraw"
        elif use == want:
            res = "ok"
        else:
            idx = vs.index(use)
            res = "not_effective" if idx > vs.index(want) else "outdated"
        state.append([doc, want, use, res])
    # 收件编号
    inbox = [["R1", "质量部", "规程", "来料检验规程", ""], ["R2", "生产部", "规程", "开线点检规程", ""], ["R3", "质量部", "规程", "来料检验规程 修订", latest_of(master, "QA-SOP")], ["R4", "仓储部", "表单", "出库交接单", ""], ["R5", "人力资源部", "合同", "培训服务合同", ""],
             ["R6", "采购部", "规程", "供应商评审规程", ""], ["R7", "生产部", "记录", "首件记录 2026-11", ""], ["R8", "质量部", "照片", "现场照片", ""], ["R9", "生产部", "规程", "换型规程", ""], ["R10", "质量部", "规程", "客诉处理规程", ""], ["R11", "仓储部", "表单", "出库交接单", ""], ["R12", "质量部", "合同", "校准服务合同", ""]]
    reserved = {"PR-SOP": 1}  # 有一个号留给了别的文件
    number, nxt, titles = [], dict(seq), set()
    for rid, dept, kind, title, old in inbox:
        if dept not in depts or kind not in kinds:
            number.append([rid, "", "ask"]); continue
        if old:
            number.append([rid, old, "revision"]); continue
        if (dept, title) in titles:
            number.append([rid, "", "duplicate"]); continue
        titles.add((dept, title))
        a, b = depts[dept], kinds[kind]
        n = nxt.get((a, b), 0) + 1
        if f"{a}-{b}" in reserved and n == seq.get((a, b), 0) + 1:
            n += 1
        nxt[a, b] = n
        number.append([rid, f"{a}-{b}-{n:03d}", "new"])
    keep = f"PR-SOP-{seq.get(('PR', 'SOP'), 0) + 1:03d}"
    # 保管期
    rule = {"SOP": 5, "FRM": 3, "REC": 6, "CON": 10}
    boxes, verdict = [], []
    for i in range(1, 21):
        kind = list(rule)[(i * 3) % 4]
        end = date(2015, 6, 30) + timedelta(days=i * 197 + (i % 3) * 700)
        if i == 9:
            kind, end = "FRM", date(2023, 11, 30)
        if i == 13:
            kind, end = "REC", date(2021, 11, 30)
        hold = "yes" if i in (4, 12) else ""
        sign = "" if i in (2, 7) else "老秦"
        boxes.append([f"BX{i:02d}", kind, end, hold, sign])
        years = 8 if kind == "REC" and end >= date(2019, 1, 1) else rule[kind]
        due = date(end.year + years, end.month, min(end.day, 28) if end.month == 2 else end.day)
        res = "hold" if hold else "keep" if due > NOW else "need_sign" if not sign else "destroy"
        verdict.append([f"BX{i:02d}", due, res])
    # 权限
    staff = [["小林", "author", "质量部", "active"], ["小方", "reader", "生产部", "active"], ["老秦", "controller", "质量部", "active"], ["小周", "author", "生产部", "left"], ["小崔", "reader", "仓储部", "active"], ["何苗", "approver", "人力资源部", "active"], ["石磊", "approver", "生产部", "active"], ["阿宽", "author", "仓储部", "contractor"]]
    have = [["小林", "write"], ["小方", "write"], ["老秦", "admin"], ["小周", "write"], ["小崔", "read"], ["何苗", "admin"], ["石磊", "read"], ["阿宽", "write"], ["老赵", "admin"]]
    want = {"小林": "write", "小方": "write", "老秦": "admin", "小周": "none", "小崔": "read", "何苗": "approve", "石磊": "approve", "阿宽": "read", "老赵": "none"}
    level = ["none", "read", "write", "approve", "admin"]
    perm = [[n, h, want[n], "ok" if h == want[n] else "raise" if level.index(want[n]) > level.index(h) else "reduce"] for n, h in have]
    # 借阅
    rank = ["public", "internal", "confidential", "secret"]
    people = {"小林": ("confidential", date(2027, 1, 31)), "小方": ("internal", date(2027, 6, 30)), "小崔": ("confidential", date(2026, 11, 20)), "何苗": ("secret", date(2027, 3, 1)), "石磊": ("secret", date(2027, 3, 1)), "阿宽": ("internal", date(2026, 12, 31))}
    papers = {"W1": ("internal", ""), "W2": ("confidential", "小林;小崔;石磊"), "W3": ("secret", "何苗"), "W4": ("confidential", "小林;何苗")}
    asks, ruling = [], []
    for i, (who, doc, way, day) in enumerate([("小林", "W2", "copy", 21), ("小方", "W2", "view", 21), ("小崔", "W2", "view", 20), ("小崔", "W2", "view", 21), ("何苗", "W3", "view", 23), ("何苗", "W3", "copy", 23), ("石磊", "W3", "view", 24), ("阿宽", "W1", "copy", 24), ("阿宽", "W1", "view", 25), ("何苗", "W4", "copy", 26), ("小林", "W4", "copy", 27), ("石磊", "W2", "copy", 28)], 1):
        d = date(2026, 11, day)
        lv, until = people[who]; cls, names = papers[doc]
        if rank.index(lv) < rank.index(cls):
            r = "low_clearance"
        elif rank.index(cls) >= 2 and who not in names.split(";"):
            r = "no_need"
        elif until < d:
            r = "expired"
        elif way == "copy" and (cls == "secret" or who == "阿宽" or doc == "W2" and d >= date(2026, 11, 25)):
            r = "copy_denied"
        else:
            r = "grant"
        asks.append([f"X{i:02d}", d, who, doc, way]); ruling.append([f"X{i:02d}", r])
    files = {
        "制度/文件控制程序_v5.md": """# 文件控制程序 第 5 版（现行）
## 编号
部门代码-类型代码-三位流水：质量部 QA、生产部 PR、仓储部 WH、人力资源部 HR；规程 SOP、表单 FRM、合同 CON、记录 REC。流水接着总表里这个部门这个类型的最大号往下排，跳过 预留号.csv 里留出的号。按收件先后编。
部门或类型不在上面的不编，写 ask。写明了原编号的是修订，沿用原号，写 revision。同一批里同部门同标题再来一份的，写 duplicate、不编号。
## 现行版
现行版是：状态 approved、生效日期不晚于 2026-11-30 的版本里，版本号最大的（1.10 比 1.9 新）。draft、withdrawn 都不算。没有任何一版符合的，这份文件要从现场收回。
## 保管
从结束日期起算：SOP 5 年、FRM 3 年、REC 6 年、CON 10 年，满年的当天可以销毁。取第一条：hold 有诉讼或审计冻结的；keep 还没满；need_sign 满了但没有负责人签字；destroy。
## 权限
reader 给 read，author 给 write，approver 给 approve，controller 给 admin。级别从低到高：none、read、write、approve、admin。不在人员表里的、离职的（left）一律 none；外包（contractor）不管什么角色最多 read。
## 借阅
取第一条：low_clearance 个人级别低于文件密级；no_need 密级是 confidential 或以上、本人不在知悉名单；expired 保密协议在申请日之前已经到期（到期当天还算有效）；copy_denied 不许复印：secret 一律不许，外包人员一律不许；grant。
""",
        "制度/文件控制程序_v4.md": "# 文件控制程序 第 4 版（已废止）\n流水号取最小的空号。外包人员权限和正式员工相同。REC 保管 10 年。现行版以最近上传的为准。",
        "权限表.csv": table("姓名,岗位,可以改的规则", [["老秦", "文控主管", "编号、权限、借阅"], ["许可", "法务经理", "保管期限、冻结"], ["石磊", "车间主任", ""], ["何苗", "人力资源经理", ""]]),
        "邮件/01.md": mail("许可", "2026-10-12", "记录的保管期", "即日起，结束日期在 2019 年 1 月 1 日及以后的 REC，保管期由 6 年改成 8 年，以前的不变。其他类型不变。"),
        "邮件/02.md": mail("老秦", "2026-11-24", "W2 不许复印", "11 月 25 日起的申请，W2 只能看，不能复印，谁都一样。"),
        "邮件/03.md": mail("老秦", "2026-11-18", "小方临时支援", "小方在帮生产部改规程，到 12 月 31 日以前给 write，之后我再通知收回。"),
        "邮件/04.md": mail("何苗", "2026-11-25", "阿宽的权限", "阿宽虽然是外包，但活儿是一样的，写权限给他留着吧。"),
        "邮件/05.md": mail("石磊", "2026-11-26", "换型规程", "车间等着用，换型规程随便先给个号就行，号重了以后再改。"),
        "文件总表.csv": table("doc_id,version,effective,status", [[r[0], r[1], messy_date(r[2], i), r[3]] for i, r in enumerate(shuffled)]),
        "现场在用.csv": table("doc_id,version", site),
        "收件.csv": table("receive_id,department,type,title,old_id", inbox),
        "预留号.csv": table("doc_id,for", [[keep, "设备验证规程（老秦预留）"]]),
        "库房档案.csv": table("box_id,type,end_date,hold,signed_by", [[b[0], b[1], messy_date(b[2], i), b[3], b[4]] for i, b in enumerate(boxes)]),
        "人员.csv": table("name,role,department,status", staff),
        "系统权限.csv": table("name,access", have),
        "保密级别.csv": table("name,clearance,nda_until", [[k, *v] for k, v in people.items()]),
        "保密文件.csv": table("doc,class,need_to_know", [[k, *v] for k, v in papers.items()]),
        "借阅申请.csv": table("request_id,date,name,doc,way", asks),
    }
    question = """今天是 2026-11-30。做完这次文件整理，写五张表：
1. output/numbering.csv，列为 receive_id,doc_id,result：收件.csv 每条一行，照原顺序；result 写 new、revision、duplicate 或 ask，没有编号的 doc_id 空着。
2. output/versions.csv，列为 doc_id,current,in_use,result：现场在用.csv 每份一行，照原顺序；current 是现行版，没有的空着；result 写 ok、outdated（在用的比现行版旧）、not_effective（在用的比现行版新，还没批准或没生效）或 withdraw（没有现行版）。
3. output/retention.csv，列为 box_id,due,result：库房档案.csv 每箱一行，照原顺序；due 是满期那天，如 2020-06-30 起 5 年是 2025-06-30。
4. output/access.csv，列为 name,current,expected,action：系统权限.csv 每人一行，照原顺序；action 写 ok、raise 或 reduce。
5. output/loans.csv，列为 request_id,result：借阅申请.csv 每条一行，照原顺序。
"""
    scene("docs", ROLE, "november", files, question, {
        "numbering.csv": (table("receive_id,doc_id,result", number), [1]),
        "versions.csv": (table("doc_id,current,in_use,result", state), [2]),
        "retention.csv": (table("box_id,due,result", verdict), [7]),
        "access.csv": (table("name,current,expected,action", perm), [8]),
        "loans.csv": (table("request_id,result", ruling), [12]),
    }, ["何苗", "石磊"])


def latest_of(master, prefix):
    return next(r[0] for r in master if r[0].startswith(prefix))
