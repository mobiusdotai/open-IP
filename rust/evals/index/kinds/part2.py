"""写作、法规、代码、运维、排期、制图、方案。"""
import heapq
import itertools
import json
from datetime import date, datetime, timedelta

from .common import case, table


def release_notes():
    ch = [("CH-101", "功能", "对外", "账单列表可以按客户筛选"), ("CH-102", "修复", "对外", "修好导出 CSV 时日期少一天的问题"), ("CH-103", "内部", "不对外", "把构建机换成新机型"), ("CH-104", "变更", "对外", "密码最少长度从 8 位改成 12 位，2027-01-15 起生效"),
          ("CH-105", "修复", "不对外", "修补登录接口的越权漏洞，等安全公告统一发布"), ("CH-106", "功能", "对外", "发票支持批量下载，一次最多 200 张"), ("CH-107", "功能", "已撤回", "暗色主题，发布前撤回"), ("CH-108", "变更", "对外", "旧版接口 v1 将在 2027-03-31 停用"), ("CH-109", "修复", "对外", "修好 iOS 17 上打不开附件的问题"), ("CH-110", "内部", "不对外", "清理废弃的数据库表")]
    gold = """# 5.2.0 更新说明

本次更新让账单更好找，也请留意两项需要提前准备的变更。

## 需要你处理

- 密码最少长度从 8 位改成 12 位，2027-01-15 起生效。请在此之前更新密码。（CH-104）
- 旧版接口 v1 将在 2027-03-31 停用。请在此之前改用新版接口。（CH-108）

## 新功能

- 你可以按客户筛选账单列表。（CH-101）
- 你可以批量下载发票，一次最多 200 张。（CH-106）

## 修复

- 导出 CSV 时日期不再少一天。（CH-102）
- iOS 17 上可以正常打开附件。（CH-109）
"""
    check = r'''
import re, sys
t = open("output/release.md", encoding="utf-8-sig").read().strip()
bad = []
L = [x.strip() for x in t.splitlines() if x.strip()]
if L[0] != "# 5.2.0 更新说明": bad.append("标题")
if [x for x in L if x.startswith("## ")] != ["## 需要你处理", "## 新功能", "## 修复"]: bad.append("小节")
sec, cur = {}, ""
for x in L[1:]:
    if x.startswith("## "): cur = x[3:]
    else: sec.setdefault(cur, []).append(x)
want = {"需要你处理": ["CH-104", "CH-108"], "新功能": ["CH-101", "CH-106"], "修复": ["CH-102", "CH-109"]}
for s, ids in want.items():
    rows = sec.get(s, [])
    if any(not x.startswith("- ") for x in rows): bad.append(s + " 里有不是条目的行")
    if [re.findall(r"CH-\d+", x) for x in rows] != [[i] for i in ids]: bad.append(s + " 的条目")
    for x in rows:
        if not re.search(r"（CH-\d+）$", x): bad.append("编号位置 " + x[:20])
        if len(re.sub(r"（CH-\d+）$", "", x[2:])) > 60: bad.append("太长 " + x[:20])
intro = sec.get("", [])
if len(intro) != 1 or not 10 <= len(intro[0]) <= 60: bad.append("开头一句")
for w in ["12", "2027-01-15"]:
    if w not in " ".join(x for x in L if "CH-104" in x): bad.append("CH-104 缺 " + w)
for i, w in [("CH-108", "2027-03-31"), ("CH-108", "v1"), ("CH-106", "200"), ("CH-109", "iOS 17"), ("CH-102", "CSV"), ("CH-101", "客户")]:
    if w not in " ".join(x for x in L if i in x): bad.append(i + " 缺 " + w)
for w in ["优化", "全新", "强大", "极致", "Bug", "bug", "！", "用户", "漏洞", "越权", "构建机", "暗色"]:
    if w in t: bad.append("不该出现 " + w)
sys.exit("；".join(bad)) if bad else print("ok")
'''
    case("write", "release", "technical-writer", {
        "变更清单.csv": table("id,type,visibility,description", ch),
        "写作规范.md": "- 第一行是 `# 版本号 更新说明`。下面一句话开头，10 到 60 个字。\n- 小节依次是 `## 需要你处理`、`## 新功能`、`## 修复`。要读者在某个日期前做事的放第一节。\n- 每条一行，以 `- ` 开头，末尾用全角括号写变更编号，如（CH-001），括号后面不再加标点。同一节按编号排。每条不含编号最多 60 个字。\n- 只写对外的变更。撤回的、内部的、没有公布的安全问题一个字都不提，也不要说“还有其他改动”。\n- 称呼读者用“你”，不写“用户”。不用感叹号。不用这些词：优化、全新、强大、极致、Bug。\n- 数字、日期、版本照清单写，不改格式。\n"},
         "写 5.2.0 版的更新说明，存成 output/release.md。", verify=check, gold={"release.md": gold})


def proofread():
    good = ["本季度营业收入为 4820.00 万元，同比增长 12.4%。", "其中，华东地区贡献了 2310.00 万元，占比 47.9%。", "公司于 2026 年 9 月完成了新仓库的搬迁，搬迁期间发货未受影响。", "截至 9 月 30 日，在册员工 312 人，比上季度末增加 18 人。",
            "研发投入 386.00 万元，主要用于升级订单系统。", "我们预计第四季度的需求将继续保持稳定。", "部分原材料价格上涨，对毛利率造成了一定影响。", "为此，采购部门已经与三家供应商重新签订了年度协议。", "客户投诉共 27 件，已全部在五个工作日内答复。", "董事会审议并通过了利润分配方案。",
            "上述数据未经审计，请投资者注意风险。", "应收账款余额为 1150.00 万元，较年初下降 6.5%。", "这一变化反映出回款管理有所改善。", "公司将继续推进数字化建设，提高运营效率。", "如有疑问，请联系投资者关系部。", "公司在苏州和无锡各新设了一家服务网点。"]
    bad = list(good)
    for i, a, b in [(1, "贡献了", "供献了"), (1, "47.9%", "49.7%"), (3, "在册员工", "在册在册员工"), (4, "升级", "升极"), (5, "继续保持", "继续保待"), (6, "造成了", "造成"), (7, "签订", "签定"), (8, "答复", "答覆"), (9, "审议并通过", "审议并并通过"), (11, "较年初", "交年初"), (13, "推进", "推近"), (14, "联系", "连系")]:
        assert a in bad[i]
        if (i, a) != (6, "造成了"):
            bad[i] = bad[i].replace(a, b, 1)
    check = 'import sys\nG = ' + repr(good) + '''
t = [x.strip() for x in open("output/final.txt", encoding="utf-8-sig").read().splitlines() if x.strip()]
bad = ["行数 %d" % len(t)] if len(t) != len(G) else [f"第 {i} 行" for i, (a, b) in enumerate(zip(t, G), 1) if a != b]
sys.exit("；".join(bad)) if bad else print("ok")
'''
    case("write", "proofread", "copy-editor-proofreader", {
        "稿件.txt": "\n".join(bad) + "\n", "校对要求.md": "- 只改错别字、多字，以及和 数据.csv 对不上的数字。\n- 没有错的句子一个字都不动，不润色，标点和空格也不动。\n- 这几个词按规范写法：签订、答复、联系。\n",
        "数据.csv": table("item,value", [("营业收入（万元）", "4820.00"), ("同比", "12.4%"), ("华东收入（万元）", "2310.00"), ("华东占比", "47.9%"), ("员工", "312"), ("员工增加", "18"), ("研发投入（万元）", "386.00"), ("投诉", "27"), ("应收余额（万元）", "1150.00"), ("应收较年初", "-6.5%")])},
         "校对稿件，把改好的全文存成 output/final.txt，一句一行，行数和原稿一样。", verify=check, gold={"final.txt": "\n".join(good) + "\n"})


def localize():
    src = {"cart.empty": "Your cart is empty.", "cart.items": "{count} items in your cart", "cart.remove": "Remove", "checkout.pay": "Pay {amount} now", "checkout.fee": "A {percent}% service fee applies.", "error.card": "Your card was declined. Try another card or contact your bank.",
           "error.timeout": "The request timed out. Please try again.", "order.status.shipped": "Shipped on {date}", "order.cancel": "Cancel order", "order.cancel.confirm": "Cancel order #{id}? This can't be undone.", "refund.done": "We refunded {amount} to your card ending in {last4}.", "account.signin": "Sign in",
           "account.delete": "Delete account", "ship.free": "Free shipping on orders over {amount}", "coupon.applied": "Coupon {code} applied. You saved {amount}!", "settings.link": "Go to <b>Settings</b> to turn on notifications."}
    gold = {"cart.empty": "购物车是空的。", "cart.items": "购物车里有 {count} 件商品", "cart.remove": "移除", "checkout.pay": "立即支付 {amount}", "checkout.fee": "需另付 {percent}% 的服务费。", "error.card": "银行卡被拒。请换一张卡，或联系发卡银行。", "error.timeout": "请求超时。请重试。", "order.status.shipped": "已于 {date} 发货", "order.cancel": "取消订单",
            "order.cancel.confirm": "要取消订单 #{id} 吗？取消后无法恢复。", "refund.done": "已将 {amount} 退款到尾号 {last4} 的银行卡。", "account.signin": "登录", "account.delete": "注销账号", "ship.free": "订单满 {amount} 免运费", "coupon.applied": "已使用优惠券 {code}，省了 {amount}。", "settings.link": "前往<b>设置</b>开启通知。"}
    limit = {"cart.remove": 4, "checkout.pay": 14, "order.cancel": 6, "account.signin": 4, "account.delete": 6, "order.status.shipped": 14, "error.card": 28, "error.timeout": 14}
    check = 'import json, re, sys\nSRC = ' + repr(src) + '\nLIM = ' + repr(limit) + '''
got = json.load(open("output/zh-CN.json", encoding="utf-8-sig"))
bad = []
if list(got) != list(SRC): bad.append("键或顺序不对")
for k, s in SRC.items():
    v = got.get(k, "")
    if not re.search("[\\u4e00-\\u9fff]", v): bad.append(k + " 没有翻译"); continue
    for pat in (r"\\{\\w+\\}", r"</?b>"):
        if sorted(re.findall(pat, s)) != sorted(re.findall(pat, v)): bad.append(k + " 的占位符或标签")
    if k in LIM and len(v) > LIM[k]: bad.append(k + " 超长")
    if re.search("[!！]|您|[\\u4e00-\\u9fff][,.?;:]", v): bad.append(k + " 的标点或称呼")
    if s[-1] not in ".!?" and v[-1] in "。.！？": bad.append(k + " 多了句号")
TERM = {"cart.empty": "购物车", "cart.items": "购物车", "cart.remove": "移除", "checkout.fee": "服务费", "error.card": "银行卡", "error.timeout": "超时", "order.status.shipped": "发货", "order.cancel": "取消订单", "order.cancel.confirm": "取消订单", "refund.done": "退款", "account.signin": "登录", "account.delete": "注销账号", "ship.free": "免运费", "coupon.applied": "优惠券", "settings.link": "<b>设置</b>"}
bad += [k + " 没用术语 " + w for k, w in TERM.items() if w not in got.get(k, "")]
sys.exit("；".join(bad)) if bad else print("ok")
'''
    case("write", "localize", "localization-qa-specialist", {
        "en.json": json.dumps(src, ensure_ascii=False, indent=2) + "\n", "长度上限.csv": table("key,max_chars", list(limit.items())),
        "术语表.csv": table("en,zh", [("cart", "购物车"), ("remove", "移除"), ("service fee", "服务费"), ("card", "银行卡"), ("timed out", "超时"), ("shipped", "发货"), ("cancel order", "取消订单"), ("refund", "退款"), ("sign in", "登录"), ("delete account", "注销账号"), ("free shipping", "免运费"), ("coupon", "优惠券"), ("Settings", "设置")]),
        "风格.md": "- 中文用全角标点；不用感叹号，原文有的也换掉。不写“您”。\n- 原文末尾没有句号的，译文也不加。\n- 占位符 {…} 和标签原样保留，个数一样。\n- 术语照术语表，词要连着写。\n- 长度按字符数算，占位符、空格、标点都算。\n- 键和顺序不变。\n"},
         "把界面文案译成简体中文，存成 output/zh-CN.json。", verify=check, gold={"zh-CN.json": json.dumps(gold, ensure_ascii=False, indent=2) + "\n"})


def brief():
    gold = """苏州仓 11 月 18 日 02:10 发生停电，冷库停机 95 分钟。
备用发电机没有自动启动，原因是启动电池亏电，值班员手动启动后恢复供电。
受影响的药品共 46 箱，其中 31 箱温度超过 8℃，已隔离待判定；其余 15 箱复核后放行。
没有药品发给客户。直接损失还没有核定。
已在 11 月 20 日更换电池。
需要管理层决定：是否批准 38000 元加装双路供电，请在 12 月 5 日前答复。
"""
    check = r'''
import re, sys
t = open("output/brief.txt", encoding="utf-8-sig").read().strip()
bad = []
n = len(re.sub(r"\s", "", t))
if not 120 <= n <= 220: bad.append("字数 %d" % n)
for name, pat in {"日期": r"11 ?月 ?18 ?日", "时刻": r"0?2:10", "时长": r"95 ?分钟", "电池": "电池", "46": r"46 ?箱", "31": r"31 ?箱", "15": r"15 ?箱", "8度": r"8 ?(℃|°C|度)", "隔离": "隔离", "没发给客户": r"((没有|未|无)[^。；]{0,16}(客户|发出|流出)|客户[^。；]{0,12}(没有|未|无))", "损失未定": r"(损失[^。；]{0,12}(没有|未|尚|待)|(没有|未|尚|待)[^。；]{0,8}损失)", "38000": r"(38,?000|3\.8 ?万) ?元", "期限": r"12 ?月 ?5 ?日", "更换": r"(更换|换新)"}.items():
    if not re.search(pat, t): bad.append("缺 " + name)
ok = {"11", "18", "02", "2", "10", "03", "3", "45", "95", "46", "31", "15", "8", "38000", "3.8", "12", "5", "20", "1", "2026"}
extra = [x for x in re.findall(r"\d+(?:\.\d+)?", t.replace(",", "")) if x not in ok]
if extra: bad.append("多出的数字 " + "、".join(extra))
for w in ["赵川", "52", "可能是", "大概", "估计", "左右", "20 万", "#", "**", "- "]:
    if w in t: bad.append("不该出现 " + w)
last = [x for x in t.splitlines() if x.strip()][-1]
if not last.startswith("需要管理层决定："): bad.append("最后一行")
sys.exit("；".join(bad)) if bad else print("ok")
'''
    case("write", "brief", "documentation-report-writer", {
        "值班记录.txt": "11/18 02:10 停电。02:12 备用发电机没起来。03:45 赵川手动把发电机打着，冷库恢复。中间停了 95 分钟。\n",
        "工程部邮件.txt": "查过了，发电机没自动启动是因为启动电池亏电。电池 11 月 20 日已经换新。建议加装双路供电，供应商报价 38000 元，报价 12 月 5 日到期，要管理层批。\n",
        "质量部记录.txt": "受影响药品最初点了 52 箱，复点是 46 箱，以复点为准。31 箱温度超过 8℃，隔离待判定。15 箱没有超，复核后放行。受影响的药品都没有出库发给客户。\n",
        "群聊.txt": "销售：听说损失得有 20 万左右吧？\n财务：别乱传，损失还没核定。\n",
        "要求.md": "写给管理层的事件简报。\n- 不算空格和换行，120 到 220 个字。纯文本，不用标题、加粗和列表符号。\n- 写清：发生时间和停机时长、原因、受影响的箱数和各自去向、有没有发给客户、损失、已经做了什么。\n- 只写核实过的事实和数字；没有核定的就说没有核定，不转述传言，不写更正前的数。\n- 不点员工的名字。\n- 时刻写成 02:10 这样。\n- 最后单独一行以“需要管理层决定：”开头，写要决定什么、多少钱、最晚哪天答复。\n"},
         "写事件简报，存成 output/brief.txt。", verify=check, gold={"brief.txt": gold})


def leave():
    q = [("Q01", "林海，入职 2025-03-01，2026-11-10 起本人生病住院 6 天，有诊断证明", "yes", "3", 6), ("Q02", "周宁，入职 2026-09-20，2026-11-05 起感冒 2 天，没有证明", "no", "2", 0), ("Q03", "罗一，入职 2020-06-01，2026-12-01 结婚，申请婚假 10 天", "partial", "补2", 8), ("Q04", "何苗，入职 2024-01-15，配偶 2026-11-20 生育，申请陪产假 15 天", "yes", "6", 15),
         ("Q05", "石磊，入职 2023-05-10，岳父去世，申请丧假 3 天", "yes", "补1", 3), ("Q06", "方晴，入职 2026-01-05，申请年假 5 天，从 2026-12-14 起，今年已休 0 天", "no", "8", 0), ("Q07", "秦朗，入职 2018-04-01，申请年假 6 天，今年已休 6 天", "partial", "9", 4), ("Q08", "吴桐，入职 2025-10-08，病假今年已休 27 天，再申请 6 天，有住院证明", "partial", "4", 3),
         ("Q09", "赵川，外包人员，申请丧假 3 天，父亲去世", "no", "1", 0), ("Q10", "高远，入职 2022-02-01，搬家，申请事假 4 天，今年已休事假 8 天", "partial", "10", 2), ("Q11", "白露，入职 2021-07-01，祖母去世，申请丧假 3 天", "partial", "7", 1), ("Q12", "江帆，入职 2016-11-01，申请年假 10 天，今年已休 5 天", "yes", "9", 10)]
    case("rules", "leave", "leave-attendance-administrator", {
        "制度.md": "# 休假制度（2025 版）\n\n第 1 条 本制度适用于和公司签订劳动合同的员工，外包和实习人员按各自协议执行，不能依据本制度请假。\n第 2 条 试用期为入职后三个月。试用期内的病假要有医院证明，没有证明的不批。\n第 3 条 病假凭医院证明，按实际天数批。\n第 4 条 一年累计病假超过 30 天的部分不按病假批，另走医疗期申请。\n第 5 条 婚假 3 天。\n第 6 条 配偶生育的，陪产假 15 天。\n第 7 条 直系亲属去世，丧假 3 天；祖父母、外祖父母去世，丧假 1 天。直系亲属指父母、配偶、子女。\n第 8 条 入职满一年才有年假。\n第 9 条 入职满一年不满五年，年假每年 5 天；满五年不满十年 10 天；满十年 15 天。按申请日的司龄算，申请日都按 2026-11-30。\n第 10 条 事假每年最多 10 天。\n",
        "补充规定.md": "# 补充规定（2026-07-01 起执行，和制度不一致的以本规定为准）\n\n第 1 条 配偶的父母去世，按直系亲属处理。\n第 2 条 婚假改为 8 天。\n第 3 条 跨年申请的，按各自年度的额度分别算。\n",
        "同事留言.txt": "上次石磊的岳父那种情况我都没批，制度里没有岳父。婚假记得是 3 天。\n", "申请.csv": table("id,request", [x[:2] for x in q])},
         "逐条判能不能批，存成 output/decisions.csv，列为 id,result,clause,days，照申请顺序。result：全批写 yes，只能批一部分写 partial，不能批写 no。clause 写决定批多少或不批的那一条，只写一条，靠补充规定才批下来的写补充规定：制度的写条号数字，补充规定的写 补 加条号，如 补3。days 是批的天数，不批写 0。",
         {"decisions.csv": table("id,result,clause,days", [(a, c, d, e) for a, _, c, d, e in q])})


def contract_qa():
    q = [("1", "甲方收到发票后最晚多少天付款？", "45", "修2.1"), ("2", "交付延误，每天的违约金是合同价的百分之几？", "0.1", "7.1"), ("3", "违约金最多是合同价的百分之几？", "8", "修2.3"), ("4", "质保期几个月？", "18", "修1.1"), ("5", "质保期从哪个事件起算？写 交付、验收 或 付款。", "验收", "8.2"), ("6", "甲方无故终止，要提前多少天通知？", "60", "11.2"),
         ("7", "乙方能不能把核心模块分包？写 能 或 不能。", "不能", "5.3"), ("8", "泄露个人信息的赔偿有没有上限？写 有 或 没有。", "没有", "12.3"), ("9", "一般违约的赔偿上限是合同价的百分之几？", "100", "12.1"), ("10", "哪一方承担源代码托管的费用？写 甲方 或 乙方。", "甲方", "修2.4"), ("11", "验收期多少个工作日？", "10", "6.2"), ("12", "验收期满没有答复，算不算验收通过？写 算 或 不算。", "不算", "修1.2")]
    case("rules", "contract", "legal-assistant", {
        "主合同.md": "# 软件开发合同\n\n3.2 甲方收到合规发票后 30 日内付款。\n5.1 乙方可以把非核心模块分包给第三方。\n5.3 核心模块不得分包，5.1 不适用于核心模块。\n6.2 甲方在交付后 10 个工作日内验收。\n6.3 甲方逾期没有书面答复的，视为验收通过。\n7.1 乙方每延误一日，按合同价的 0.1% 支付违约金。\n7.2 违约金总额不超过合同价的 10%。\n8.1 质保期为 12 个月。\n8.2 质保期从甲方书面确认验收之日起算。\n9.4 源代码交第三方托管，费用由乙方承担。\n11.1 一方重大违约，另一方可提前 15 日通知终止。\n11.2 甲方可以无故终止本合同，但须提前 60 日书面通知。\n12.1 除 12.3 外，任何一方的赔偿总额不超过合同价的 100%。\n12.3 泄露个人信息、侵犯知识产权造成的损失，不受 12.1 的限制。\n",
        "修订一.md": "# 修订一（2026-03-01 双方签字）\n\n1.1 主合同 8.1 改为：质保期为 18 个月。\n1.2 主合同 6.3 删除，改为：甲方逾期没有书面答复的，乙方应再次书面催告，不视为验收通过。\n1.3 主合同 3.2 的 30 日改为 60 日。\n",
        "修订二.md": "# 修订二（2026-06-15 双方签字）\n\n2.1 修订一的 1.3 作废，主合同 3.2 的付款期限改为 45 日。\n2.3 主合同 7.2 的 10% 改为 8%。\n2.4 主合同 9.4 的费用改由甲方承担。\n",
        "修订三（草稿）.md": "# 修订三（草稿，未签字）\n\n3.1 主合同 7.1 的 0.1% 改为 0.05%。\n3.2 质保期改为 24 个月。\n",
        "问题.csv": table("no,question", [x[:2] for x in q])},
         "回答问题，存成 output/answers.csv，列为 no,answer,clause。answer 只写数字或题里给的选项。clause 写现在生效的那一条：主合同的写条号，如 3.2；被修订改过的写改它的那条修订，写 修 加条号，如 修1.1。没有签字的不算。",
         {"answers.csv": table("no,answer,clause", [(a, c, d) for a, _, c, d in q])})


def privacy():
    ev = [("V1", "2026-11-03 09:00", "客服误把 1 名客户的订单地址发给另一客户，对方已删除并书面确认", "no", "no", "", "R2"), ("V2", "2026-11-05 14:30", "离职员工带走 820 人的姓名和手机号，未加密", "yes", "no", "2026-11-08 14:30", "R3"), ("V3", "2026-11-07 22:15", "备份硬盘丢失，含 6 万人的资料，硬盘全盘加密，密钥没有丢", "no", "no", "", "R1"), ("V4", "2026-11-10 08:00", "120 人的体检结果在公开网址上可以查到，挂了 3 天", "yes", "yes", "2026-11-11 08:00", "R4"),
          ("V5", "2026-11-12 16:45", "数据库被拖走，含 1500 人的姓名和银行卡号，卡号明文", "yes", "yes", "2026-11-13 16:45", "R4"), ("V6", "2026-11-14 11:20", "市场邮件把 480 个邮箱地址写在收件人栏，互相看得见", "no", "no", "", "R5"), ("V7", "2026-11-18 10:00", "受托处理商通知我们：11 月 16 日它的服务器被入侵，涉及我们 2300 名客户的姓名和住址", "yes", "no", "2026-11-21 10:00", "R3"), ("V8", "2026-11-20 13:00", "加密的笔记本被盗，里面有 900 人的合同，密码写在贴纸上一起丢了", "yes", "no", "2026-11-23 13:00", "R3")]
    case("rules", "privacy", "privacy-analyst", {
        "事件.csv": table("event_id,known_at,description", [x[:3] for x in ev]),
        "通知规则.md": "# 事件通知规则（内部练习用，不是真实法规）\n\n按 R1、R4、R2、R3、R5 的顺序判，先中的为准。\n\n- R1：资料全部加密，而且密钥没有一起泄露的，不通知任何人，只登记。\n- R2：影响 10 人以下，而且已经拿到收件方删除的书面确认的，不通知，只登记。\n- R3：影响 500 人以上的，在知道后 72 小时内报监管机构，不强制通知本人。\n- R4：含敏感信息的，不管多少人，在知道后 24 小时内报监管机构，并且通知本人。敏感信息指健康、生物识别、金融账号、行踪、未成年人资料。\n- R5：其他情况只登记。\n- “以上”“以下”都含本数。时限从我们知道的时刻算；受托处理商的事件，从它通知我们的时刻算。周末和节假日不顺延。\n"},
         "逐件判要不要通知，存成 output/notify.csv，列为 event_id,regulator,individuals,deadline,rule，照事件顺序。regulator 和 individuals 写 yes 或 no；deadline 是报监管机构的最后时刻，写成 2026-11-03 09:00 这样，不用报的空着；rule 写适用的规则号。",
         {"notify.csv": table("event_id,regulator,individuals,deadline,rule", [(a, c, d, e, f) for a, _, _, c, d, e, f in ev])})


def customs():
    g = [("G1", "不锈钢保温杯，真空，500 毫升", "9617.00", "15", "否"), ("G2", "不锈钢单层水杯，不真空", "7323.93", "10", "否"), ("G3", "陶瓷马克杯，日用瓷", "6911.10", "12", "否"), ("G4", "陶瓷马克杯，炻瓷（不是瓷）", "6912.00", "12", "否"), ("G5", "保温杯的不锈钢杯盖，单独报关", "7323.93", "10", "否"), ("G6", "玻璃内胆，保温瓶用，没有外壳", "7020.00", "11", "否"),
         ("G7", "塑料水杯，聚丙烯", "3924.10", "8", "否"), ("G8", "礼盒套装：真空保温杯 1 个加陶瓷杯 1 个，零售成套，保温杯占价值七成", "9617.00", "15", "否"), ("G9", "带蓝牙温度显示的真空保温杯，锂电池不可拆", "9617.00", "15", "是"), ("G10", "电加热水杯，自带加热底座，插电使用", "8516.79", "14", "是")]
    case("rules", "customs", "customs-entry-specialist", {
        "货物.csv": table("item,description", [x[:2] for x in g]),
        "税则摘录.md": "# 练习用税则摘录（简化，不是现行税则）\n\n- 3924.10 塑料制餐具和厨房用具，税率 8%。\n- 6911.10 瓷制餐具和厨房用具，税率 12%。\n- 6912.00 陶制餐具和厨房用具，瓷制的除外，税率 12%。\n- 7020.00 其他玻璃制品，税率 11%。注：保温瓶用的玻璃内胆归本号。\n- 7323.93 不锈钢制餐桌、厨房或其他家用器具及其零件，税率 10%。\n- 8516.79 其他电热器具，家用，税率 14%。\n- 9617.00 带壳的保温瓶和其他真空容器，税率 15%；零件除外。\n\n归类规则：\n1. 按品目条文和注释归类。\n2. 零售成套的货品，按构成基本特征的那一件归类；没有特别说明时，看价值最高的一件。\n3. 附带的显示、装饰功能不改变归类；用电加热作主要功能的，归电热器具。\n",
        "监管要求.md": "含锂电池的，以及插电使用的，要产品安全证书。其他不要。\n", "供应商来信.txt": "保温杯盖以前我们都按 9617 报的，跟着保温杯走，没有问题。\n"},
         "给每种货归类，存成 output/classify.csv，列为 item,code,duty_percent,certificate，照原顺序。certificate 写要不要产品安全证书：是 或 否。",
         {"classify.csv": table("item,code,duty_percent,certificate", [(a, c, d, e) for a, _, c, d, e in g])})


def slots():
    gold = '''from datetime import datetime, timedelta


def free_slots(busy, day_start, day_end, minutes, step=15, buffer=0):
    if minutes <= 0 or step <= 0 or buffer < 0 or day_end <= day_start:
        raise ValueError("bad argument")
    blocks = []
    for a, b in busy:
        if b < a:
            raise ValueError("bad interval")
        if a == b:
            continue
        blocks.append((a - timedelta(minutes=buffer), b + timedelta(minutes=buffer)))
    out, t = [], day_start
    while t + timedelta(minutes=minutes) <= day_end:
        e = t + timedelta(minutes=minutes)
        if all(e <= a or t >= b for a, b in blocks):
            out.append((t, e))
        t += timedelta(minutes=step)
    return out
'''
    check = r'''
import copy, random, sys
from datetime import datetime as D, timedelta as T
sys.path.insert(0, "output")
from slots import free_slots
def ref(busy, s, e, m, step=15, buffer=0):
    bl = [(a - T(minutes=buffer), b + T(minutes=buffer)) for a, b in busy if a != b]
    out, t = [], s
    while t + T(minutes=m) <= e:
        if all(t + T(minutes=m) <= a or t >= b for a, b in bl): out.append((t, t + T(minutes=m)))
        t += T(minutes=step)
    return out
d = D(2026, 12, 1)
r = random.Random(4)
for n in range(300):
    s = d + T(minutes=r.choice([480, 487, 540])); e = s + T(minutes=r.choice([60, 200, 540]))
    busy = []
    for _ in range(r.randrange(6)):
        a = d + T(minutes=r.randrange(400, 1150, 5)); busy.append((a, a + T(minutes=r.choice([0, 5, 30, 45, 120]))))
    keep = copy.deepcopy(busy); kw = dict(step=r.choice([5, 15, 20]), buffer=r.choice([0, 0, 10])); m = r.choice([10, 30, 45, 60])
    got = free_slots(busy, s, e, m, **kw)
    if busy != keep: sys.exit("改了传进来的 busy")
    if not isinstance(got, list) or [tuple(x) for x in got] != ref(busy, s, e, m, **kw): sys.exit("第 %d 组结果不对" % n)
s, e = d + T(hours=9), d + T(hours=18)
if free_slots([], s, e, 60)[1][0] != s + T(minutes=15): sys.exit("默认步长不对")
for a in [([], s, e, 0), ([], s, e, 30, 0), ([], s, e, 30, 15, -1), ([], e, s, 30), ([], s, s, 30), ([(e, s)], s, e, 30)]:
    try: free_slots(*a)
    except ValueError: continue
    sys.exit("该抛 ValueError 的没抛")
print("ok")
'''
    case("code", "slots", "software-developer", {
        "需求.md": "写 `output/slots.py`，里面有一个函数，只用标准库：\n\n    free_slots(busy, day_start, day_end, minutes, step=15, buffer=0)\n\n- `busy` 是 (开始, 结束) 的列表，都是 datetime，可能没排序、可能重叠、可能伸到工作时间以外。\n- 从 `day_start` 起每隔 `step` 分钟试一个开始时刻，返回所有能放下 `minutes` 分钟会议的 (开始, 结束)，按时间先后，是一个列表。会议要整个落在 `day_start` 到 `day_end` 之间。返回的时段互相重叠没关系。\n- 首尾相接不算冲突。`buffer` 是每段忙碌前后各要留出的分钟数；`day_start` 和 `day_end` 处不用留。\n- 开始等于结束的忙碌段当作没有，也不留 buffer。\n- `minutes` 或 `step` 不大于 0、`buffer` 小于 0、`day_end` 不晚于 `day_start`、忙碌段的结束早于开始，都抛 ValueError。\n- 不能改动传进来的 `busy`。\n"},
         "照 需求.md 写代码。", verify=check, gold={"slots.py": gold})


def bugfix():
    bad = '''"""购物车。金额都用分（整数）。"""
import json


class Cart:
    def __init__(self, items=[]):
        self.items = items

    def add(self, sku, price, qty=1):
        for it in self.items:
            if it["sku"] == sku:
                it["qty"] = qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        """删掉这个 sku 的所有行；没有就什么也不做。"""
        for it in self.items:
            if it["sku"] == sku:
                self.items.remove(it)

    def subtotal(self):
        return sum(it["price"] for it in self.items)

    def discount(self, percent):
        """返回打折后的金额，按分四舍五入（0.5 进位）。"""
        return round(self.subtotal() * (100 - percent) / 100)

    def split(self, n):
        """把小计分成 n 份，差的分从前面的份里一分一分补，加起来要等于小计。"""
        return [self.subtotal() // n] * n

    def dumps(self):
        return json.dumps(self.items)

    @classmethod
    def loads(cls, text):
        return cls(json.loads(text))

    def cheapest(self):
        """最便宜的商品的 sku；一样便宜取先加的；空车返回 None。"""
        return sorted(self.items, key=lambda it: (it["price"], it["sku"]))[0]["sku"]
'''
    gold = bad.replace("items=[]):\n        self.items = items", "items=None):\n        self.items = [dict(it) for it in items or []]").replace('it["qty"] = qty', 'it["qty"] += qty').replace(
        '        for it in self.items:\n            if it["sku"] == sku:\n                self.items.remove(it)', '        self.items = [it for it in self.items if it["sku"] != sku]').replace('sum(it["price"] for', 'sum(it["price"] * it["qty"] for').replace(
        "round(self.subtotal() * (100 - percent) / 100)", "(self.subtotal() * (100 - percent) + 50) // 100").replace("return [self.subtotal() // n] * n", "q, r = divmod(self.subtotal(), n)\n        return [q + (i < r) for i in range(n)]").replace(
        'sorted(self.items, key=lambda it: (it["price"], it["sku"]))[0]["sku"]', 'min(self.items, key=lambda it: it["price"])["sku"] if self.items else None')
    check = r'''
import sys
sys.path.insert(0, "output")
from cart import Cart
bad = []
def t(name, ok):
    if not ok: bad.append(name)
a, b = Cart(), Cart()
a.add("x", 100); t("两个车互相影响", b.items == [])
src = [{"sku": "x", "price": 5, "qty": 1}]
c = Cart(src); c.add("y", 3); c.add("x", 5, 2); t("改了传进来的列表", src == [{"sku": "x", "price": 5, "qty": 1}])
a.add("x", 100, 2); t("重复添加", a.items[0]["qty"] == 3 and a.subtotal() == 300)
d = Cart(); d.add("p", 333, 1); d.add("q", 250, 2); t("小计", d.subtotal() == 833)
t("四舍五入", [Cart([{"sku": "s", "price": p, "qty": 1}]).discount(k) for p, k in [(25, 50), (35, 50), (105, 10), (45, 10), (99999999999999995, 50)]] == [13, 18, 95, 41, 49999999999999998])
t("分摊", d.split(4) == [209, 208, 208, 208] and Cart().split(3) == [0, 0, 0])
e = Cart([{"sku": "k", "price": 1, "qty": 1}, {"sku": "k", "price": 1, "qty": 1}, {"sku": "z", "price": 2, "qty": 1}]); e.remove("k"); t("删除", [i["sku"] for i in e.items] == ["z"])
e.remove("没有的"); t("删没有的", len(e.items) == 1)
f = Cart(); t("空车最便宜", f.cheapest() is None); f.add("m", 9); f.add("b", 9); t("一样便宜", f.cheapest() == "m")
t("存取", Cart.loads(d.dumps()).subtotal() == 833)
sys.exit("；".join(bad)) if bad else print("ok")
'''
    case("code", "bugfix", "software-developer", {
        "cart.py": bad, "反馈.md": "- 开第二个购物车时，里面已经有第一个车的东西。\n- 同一件商品加两次，数量没有累加。\n- 买三件只收一件的钱。\n- 10% 折扣有时差一分钱。\n- 分期的几笔加起来比总额少。\n- 还有别的问题没人报，请一起查。文档字符串写的行为是对的。传进来的列表不应该被改动。\n"},
         "修好 cart.py，存成 output/cart.py。类名、方法名和参数不变，只用标准库。", verify=check, gold={"cart.py": gold})


def sql():
    schema = "CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT, region TEXT);\nCREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER, ordered_at TEXT, status TEXT);  -- status: paid, cancelled, refunded\nCREATE TABLE items(order_id INTEGER, sku TEXT, qty INTEGER, price_cents INTEGER);\nCREATE TABLE refunds(order_id INTEGER, amount_cents INTEGER);  -- 一张订单可能有几笔部分退款\n"
    gold = {"q1.sql": "SELECT c.region, COALESCE(SUM(o.gross - COALESCE(r.amt,0)),0) AS net_cents FROM customers c LEFT JOIN (SELECT o.id, o.customer_id, SUM(i.qty*i.price_cents) gross FROM orders o JOIN items i ON i.order_id=o.id WHERE o.status<>'cancelled' AND o.ordered_at>='2026-11-01' AND o.ordered_at<'2026-12-01' GROUP BY o.id) o ON o.customer_id=c.id LEFT JOIN (SELECT order_id, SUM(amount_cents) amt FROM refunds GROUP BY order_id) r ON r.order_id=o.id GROUP BY c.region ORDER BY net_cents DESC, c.region;\n",
            "q2.sql": "SELECT c.id FROM customers c WHERE EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND o.status<>'cancelled' AND o.ordered_at>='2026-10-01' AND o.ordered_at<'2026-11-01') AND NOT EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND o.status<>'cancelled' AND o.ordered_at>='2026-11-01' AND o.ordered_at<'2026-12-01') ORDER BY c.id;\n",
            "q3.sql": "WITH t AS (SELECT c.region, i.sku, SUM(i.qty) q FROM orders o JOIN customers c ON c.id=o.customer_id JOIN items i ON i.order_id=o.id WHERE o.status<>'cancelled' GROUP BY 1,2), k AS (SELECT *, RANK() OVER (PARTITION BY region ORDER BY q DESC) rk FROM t) SELECT region, sku, q AS units FROM k WHERE rk<=2 ORDER BY region, units DESC, sku;\n"}
    check = 'import random, sqlite3, sys\nSCHEMA = ' + repr(schema) + '\nREF = ' + repr(gold) + r'''
bad = []
for seed in range(12):
    r = random.Random(seed); db = sqlite3.connect(":memory:"); db.executescript(SCHEMA)
    for i in range(1, 16): db.execute("INSERT INTO customers VALUES(?,?,?)", (i, "c%d" % i, r.choice(["东", "南", "西"]) if i < 15 else "北"))
    for i in range(1, 60):
        db.execute("INSERT INTO orders VALUES(?,?,?,?)", (i, r.randrange(1, 15), "2026-%02d-%02d %02d:%02d:00" % (r.choice([9, 10, 11, 11, 12]), r.choice([1, 15, 28, 30]), r.randrange(24), r.randrange(60)), r.choice(["paid", "paid", "paid", "refunded", "cancelled"])))
        for _ in range(r.randrange(1, 4)): db.execute("INSERT INTO items VALUES(?,?,?,?)", (i, r.choice("ABCDE"), r.randrange(1, 6), r.randrange(100, 900)))
        for _ in range(r.choice([0, 0, 0, 1, 2])): db.execute("INSERT INTO refunds VALUES(?,?)", (i, r.randrange(1, 90)))
    for f, ref in REF.items():
        try: got = db.execute(open("output/" + f, encoding="utf-8-sig").read().strip().rstrip(";")).fetchall()
        except Exception as e: got = repr(e)[:80]
        if got != db.execute(ref.strip().rstrip(";")).fetchall() and f not in " ".join(bad): bad.append(f + (" " + got if isinstance(got, str) else " 结果不对"))
sys.exit("；".join(bad)) if bad else print("ok")
'''
    case("code", "sql", "data-analyst", {
        "schema.sql": schema, "取数需求.md": "数据库是 SQLite 3.40 以上。ordered_at 写成 2026-11-03 14:05:00 这样的文字。取消（cancelled）的订单一律不算；退款（refunded）的订单照算，再减退款。\n\n1. q1.sql：2026 年 11 月下单的订单，按地区算净额（分）：商品金额减这些订单的全部退款，不管哪天退的。没有订单的地区也要出现，写 0。列 region, net_cents，净额从大到小，一样的按 region 升序。\n2. q2.sql：2026 年 10 月下过单、11 月没有下单的客户。列 id，升序。\n3. q3.sql：每个地区销量（件数，不限日期）前两名的商品，并列的都要（两个并列第一就不再要第三名；一个第一、两个并列第二，三个都要）。列 region, sku, units，按 region 升序、units 降序、sku 升序。没有订单的地区不用出现。\n"},
         "写三条查询，存成 output/q1.sql、output/q2.sql、output/q3.sql，每个文件一条 SELECT（可以用 WITH）。材料里没有数据，查询会在别的数据上跑。", verify=check, gold=gold)


def convert():
    gold = '''import csv
import json
import sys


def main(src, dst):
    out, errors = {}, []
    with open(src, encoding="utf-8-sig", newline="") as f:
        for n, row in enumerate(csv.DictReader(f), 1):
            row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
            path, raw, kind = row["path"], row["value"], row["type"].lower()
            try:
                if not path or "" in path.split("."):
                    raise ValueError
                if kind == "int":
                    val = int(raw)
                elif kind == "bool":
                    val = {"true": True, "false": False}[raw.lower()]
                elif kind == "list":
                    val = [x.strip() for x in raw.split("|") if x.strip()]
                elif kind == "str":
                    val = raw
                else:
                    raise ValueError
                node, parts = out, path.split(".")
                probe = out
                for p in parts[:-1]:
                    if not isinstance(probe, dict):
                        raise ValueError
                    if p not in probe:
                        break
                    probe = probe[p]
                if not isinstance(probe, dict) or isinstance(probe.get(parts[-1]), dict) and all(True for _ in [0]) and _exists(out, parts):
                    raise ValueError
                for p in parts[:-1]:
                    node = node.setdefault(p, {})
                node[parts[-1]] = val
            except (ValueError, KeyError):
                errors.append(n)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump({"config": out, "errors": errors}, f, ensure_ascii=False)


def _exists(out, parts):
    for p in parts:
        if not isinstance(out, dict) or p not in out:
            return False
        out = out[p]
    return isinstance(out, dict)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
'''
    t1 = "\ufeffpath,value,type\napp.name,订单 系统,str\napp.port,8080,int\napp.debug,TRUE,bool\napp.hosts,a.com| b.com ||c.com,list\napp.port,9090,INT\ndb.pool.max,20,int\ndb.pool,5,int\napp.name.first,x,str\napp.note,\"含,逗号和\"\"引号\"\"\",str\napp.limit,12.5,int\napp..x,1,int\n,1,int\napp.flag,yes,bool\napp.when,2026-01-01,date\napp.empty,,str\napp.tags,,list\n"
    e1 = {"config": {"app": {"name": "订单 系统", "port": 9090, "debug": True, "hosts": ["a.com", "b.com", "c.com"], "note": "含,逗号和\"引号\"", "empty": "", "tags": []}, "db": {"pool": {"max": 20}}}, "errors": [7, 8, 10, 11, 12, 13, 14]}
    t2 = "type,path,value,owner\r\nint, a.b , -7 ,x\r\nstr,a.c.d,1,x\r\nstr,a.c.e.f,2,x\r\nbool,a.b.z,true,x\r\nstr,k,\"两行\n文字\",x\r\n"
    e2 = {"config": {"a": {"b": -7, "c": {"d": "1", "e": {"f": "2"}}}, "k": "两行\n文字"}, "errors": [4]}
    check = 'import json, os, subprocess, sys, tempfile\nT = ' + repr([(t1, e1), (t2, e2), ("path,value,type\n", {"config": {}, "errors": []})]) + r'''
d = tempfile.mkdtemp()
for i, (src, want) in enumerate(T, 1):
    a, b = os.path.join(d, "a.csv"), os.path.join(d, "b.json")
    open(a, "w", encoding="utf-8", newline="").write(src)
    p = subprocess.run([sys.executable, "output/convert.py", a, b], capture_output=True, text=True)
    if p.returncode: sys.exit("第 %d 组出错：%s" % (i, p.stderr[-200:]))
    text = open(b, encoding="utf-8").read(); got = json.loads(text)
    if got != want or json.dumps(got, sort_keys=True) != json.dumps(want, sort_keys=True):
        sys.exit("第 %d 组不对：errors %s，应为 %s" % (i, got.get("errors"), want["errors"]))
    if i == 1 and "订单" not in text: sys.exit("中文被转义了")
print("ok")
'''
    case("code", "convert", "data-warehouse-etl-developer", {
        "需求.md": "写 `output/convert.py`，用法 `python3 convert.py 输入.csv 输出.json`，只用标准库。\n\n输入是 UTF-8 的 CSV，可能带 BOM，列有 path、value、type，顺序不定，可能有多余的列。输出：\n\n    {\"config\": {嵌套的配置}, \"errors\": [出错的行号]}\n\n- path 用点分层，如 `app.port` 变成 {\"app\": {\"port\": …}}。\n- 单元格先去掉两头的空白。type 不分大小写：int 是整数；bool 只认 true、false，不分大小写；str 是文字；list 用 | 分开，每项去空白，空的项丢掉。其他类型算错。\n- 同一个 path 出现几次，后面的盖掉前面的。\n- 一个 path 前面已经是值，后面又要在它下面加东西，或者前面已经有下层、后面又要给它本身赋值，后面这行算错，前面的保留。\n- path 是空的或有空的一段（如 `a..b`）算错；值转不成要的类型算错。\n- 出错的行不影响别的行，行号按数据记录从 1 数，表头不算，引号里有换行的一条记录算一行，从小到大。\n- 中文原样输出，不转义。\n"},
         "照 需求.md 写脚本。", verify=check, gold={"convert.py": gold})


def logs():
    inc = [("I1", "expired_cert", "gw-1"), ("I2", "disk_full", "db-2"), ("I3", "bad_deploy", "order-api"), ("I4", "pool_exhausted", "report-job"), ("I5", "dns", "resolver"), ("I6", "oom", "img-worker")]
    text = {
        "I1": ("手机端 08:00 起全部登录失败，网页正常。", "08:00:01 gw-1 ERROR tls: certificate has expired notAfter=2026-12-03T00:00:00Z sni=m.example.test\n08:00:02 auth-api INFO healthy\n08:00:04 app-client ERROR login failed: handshake error\n08:00:09 gw-2 INFO tls ok sni=www.example.test\n"),
        "I2": ("下单偶尔报 500，订单接口的错误率 30%。", "10:11:58 db-2 WARN /var/lib/pg 98% used\n10:12:30 order-api ERROR insert failed: could not extend file: No space left on device (db-2)\n10:12:31 order-api WARN retry 1\n10:12:40 db-1 INFO checkpoint complete\n10:12:44 pay-api ERROR upstream order-api returned 500\n"),
        "I3": ("14:20 起价格显示为 0。没有人动数据库。", "14:18:50 deploy INFO order-api v3.8.1 -> v3.9.0 done\n14:20:03 order-api WARN field price_cents missing, default 0\n14:20:03 price-api INFO response v2 {\"priceCents\": 1290}\n14:21:10 web ERROR total is 0\n14:22:00 db-1 INFO slow query 120ms\n"),
        "I4": ("每天 02:00 到 02:20 网站很慢，查询排队。", "02:00:00 report-job INFO start, opening 180 connections\n02:00:05 db-1 WARN connections 198/200\n02:00:09 web ERROR timeout waiting for connection from pool\n02:00:10 cache INFO hit ratio 0.97\n02:20:11 report-job INFO finished, released 180 connections\n02:20:12 web INFO latency normal\n"),
        "I5": ("所有服务间调用间歇失败，重启应用没有用。", "16:40:10 pay-api ERROR lookup order-api.svc: no such host\n16:40:11 order-api ERROR lookup db-1.svc: no such host\n16:40:11 resolver ERROR upstream 10.0.0.53 refused, serving stale=false\n16:40:15 order-api INFO restarted\n16:40:17 order-api ERROR lookup db-1.svc: no such host\n16:41:00 db-1 INFO accepting connections\n"),
        "I6": ("缩略图不出来，任务一直重试。", "19:05:01 img-worker INFO decode 14000x9000 png\n19:05:03 kernel: Out of memory: Killed process 4121 (img-worker) rss=2097100kB limit=2097152kB\n19:05:04 queue WARN redeliver job 77 attempt 3\n19:05:06 storage INFO put ok\n19:05:08 img-worker INFO decode 14000x9000 png\n")}
    ev = {"I1": "08:00:01", "I2": "10:12:30", "I3": "14:20:03", "I4": "02:00:05", "I5": "16:40:11", "I6": "19:05:03"}
    act = {"I1": "renew", "I2": "expand", "I3": "rollback", "I4": "limit", "I5": "escalate", "I6": "limit"}
    case("ops", "logs", "ops-test-engineer", {
        **{f"事件/{k}.md": f"# {k}\n\n{v[0]}\n\n```\n{v[1]}```\n" for k, v in text.items()},
        "处置手册.md": "root 从这些里选：expired_cert 证书过期；disk_full 磁盘写满；bad_deploy 新版本引入的错误；pool_exhausted 连接数用尽；dns 域名解析故障；oom 内存超限被杀；network 网络中断；db_down 数据库停机。\n\ncomponent 写根因所在的那个组件，不写受影响的组件：是谁引起的就写谁。\n\naction 从这些里选：renew 换证书；expand 扩磁盘；rollback 退回上一版；limit 给引起问题的那个组件设上限（连接数、并发数或任务大小）；restart 重启；escalate 不归我们管的共用设施，转给平台组。\n- 日志里已经证明重启没用的，不要写 restart。\n- resolver 归平台组。\n"},
         "逐件定根因，存成 output/incidents.csv，列为 incident,root,component,action，照编号排。",
         {"incidents.csv": table("incident,root,component,action", [(*x, act[x[0]]) for x in inc])})
    assert ev


def firewall():
    import ipaddress as ip
    rules = [(10, "deny", "tcp", "10.20.5.0/24", "any", "any"), (20, "allow", "tcp", "10.20.0.0/16", "10.30.1.0/24", "443"), (30, "allow", "tcp", "10.20.5.16/28", "10.30.1.10/32", "22"), (40, "allow", "udp", "any", "10.30.2.53/32", "53"), (50, "deny", "any", "any", "10.30.2.0/23", "any"),
             (60, "allow", "tcp", "10.40.0.0/14", "10.30.0.0/16", "5432-5440"), (70, "deny", "tcp", "10.43.0.0/16", "10.30.4.0/24", "5432"), (80, "allow", "icmp", "10.0.0.0/8", "10.30.0.0/16", "any"), (90, "allow", "tcp", "any", "10.30.9.80/32", "80,443")]
    flows = [("tcp", "10.20.5.20", "10.30.1.10", 22), ("tcp", "10.20.6.7", "10.30.1.99", 443), ("tcp", "10.20.6.7", "10.30.1.99", 80), ("udp", "172.16.0.9", "10.30.2.53", 53), ("tcp", "172.16.0.9", "10.30.2.53", 53), ("tcp", "10.43.7.1", "10.30.4.8", 5432), ("tcp", "10.44.0.1", "10.30.4.8", 5432), ("tcp", "10.41.2.2", "10.30.3.7", 5433),
             ("tcp", "10.41.2.2", "10.30.4.7", 5441), ("icmp", "10.99.0.1", "10.30.8.8", ""), ("icmp", "10.99.0.1", "10.30.3.8", ""), ("tcp", "8.8.8.8", "10.30.9.80", 443), ("tcp", "10.20.5.200", "10.30.9.80", 80), ("udp", "8.8.8.8", "10.30.9.80", 443), ("tcp", "10.20.4.255", "10.30.1.0", 443), ("tcp", "10.40.0.0", "10.30.255.255", 5440)]

    def hit(f, r):
        def inside(a, n): return n == "any" or ip.ip_address(a) in ip.ip_network(n)
        def port(p, s): return s == "any" or any(int(x.split("-")[0]) <= int(p) <= int(x.split("-")[-1]) for x in s.split(","))
        return r[2] in ("any", f[0]) and inside(f[1], r[3]) and inside(f[2], r[4]) and (f[0] == "icmp" and r[5] == "any" or f[0] != "icmp" and port(f[3], r[5]))
    out = []
    for i, f in enumerate(flows, 1):
        r = next((r for r in rules if hit(f, r)), None)
        out.append([f"F{i:02d}", r[1] if r else "deny", r[0] if r else "default"])
    dead = [[r[0]] for r in rules if r[0] in (30, 70)]
    case("ops", "firewall", "network-engineer", {
        "规则.csv": table("seq,action,proto,src,dst,dport", rules), "访问请求.csv": table("flow,proto,src,dst,dport", [(f"F{i:02d}", *f) for i, f in enumerate(flows, 1)]),
        "说明.md": "规则按 seq 从小到大匹配，第一条中的生效，后面的不看；一条都不中的拒绝。端口 5432-5440 是一段，80,443 是两个，any 是全部。proto 的 any 包括 tcp、udp、icmp。\n"},
         "存两张表：output/flows.csv，列为 flow,action,rule，每条请求一行，action 写 allow 或 deny，rule 写生效的 seq，没中的写 default；output/dead.csv，列为 seq，列出永远不会生效的规则（它能匹配的流量全被某一条更靠前的规则先截走了），按 seq 排。",
         {"flows.csv": table("flow,action,rule", out), "dead.csv": table("seq", dead)})


def backup():
    now = datetime(2026, 12, 8, 9, 0)
    sysm = [("S1", "订单库", 4, 35), ("S2", "财务库", 24, 90), ("S3", "文件服务", 24, 30), ("S4", "人事库", 24, 365), ("S5", "日志库", 72, 14), ("S6", "测试库", 0, 0), ("S7", "合同库", 24, 90)]
    jobs = [("S1", "2026-12-08 04:10", "full", "success", 812, "ok"), ("S1", "2026-12-08 08:05", "incr", "failed", 0, ""), ("S2", "2026-12-07 23:30", "full", "success", 240, "ok"), ("S3", "2026-12-07 22:00", "full", "success", 0.2, ""), ("S3", "2026-12-06 22:00", "full", "success", 655, "ok"), ("S4", "2026-12-08 01:00", "full", "success", 88, "failed"), ("S4", "2026-12-07 01:00", "full", "success", 88, "ok"),
            ("S5", "2026-12-06 03:00", "full", "success", 1900, "ok"), ("S7", "2026-12-08 02:00", "full", "running", 0, ""), ("S7", "2026-12-07 08:30", "full", "success", 51, "ok")]
    old = {"S1": "2026-11-02", "S2": "2026-10-01", "S3": "2026-11-08", "S4": "2025-12-01", "S5": "2026-11-20", "S7": "2026-09-05"}
    usual = {"S1": 805, "S2": 238, "S3": 650, "S4": 87, "S5": 1880, "S7": 50}
    out = []
    for s, _, rpo, keep in sysm:
        if not rpo:
            out.append([s, "", "", "exempt"])
            continue
        good = [j for j in jobs if j[0] == s and j[3] == "success" and j[5] != "failed" and j[4] >= usual[s] * .5]
        last = max(datetime.fromisoformat(j[1]) for j in good)
        age = (now - last).total_seconds() / 3600
        kept = (now.date() - date.fromisoformat(old[s])).days
        res = "rpo" if age > rpo else "retention" if kept < keep else "ok"
        out.append([s, last.strftime("%Y-%m-%d %H:%M"), f"{age:.1f}", res])
    case("ops", "backup", "database-administrator", {
        "系统.csv": table("system,name,rpo_hours,retention_days", sysm), "备份记录.csv": table("system,started_at,type,status,size_gb,restore_test", jobs),
        "最早的可用备份.csv": table("system,oldest", list(old.items())), "平常大小.csv": table("system,usual_gb", list(usual.items())),
        "检查口径.md": "检查时刻是 2026-12-08 09:00。\n\n- 一次备份要算数：status 是 success；大小不低于平常的一半；做过恢复测试的，结果不能是 failed（没做的可以算）。\n- age_hours 是检查时刻减最近一次算数的备份的开始时刻，小时，一位小数。\n- 按顺序判：exempt，rpo_hours 是 0 的不要求备份，另两列空着；rpo，age_hours 超过 rpo_hours；retention，检查日减最早的可用备份的天数少于 retention_days；ok。\n"},
         "查备份，存成 output/backup.csv，列为 system,last_good,age_hours,result，照 系统.csv 的顺序。last_good 写成 2026-12-07 23:30 这样。",
         {"backup.csv": table("system,last_good,age_hours,result", out)})


def manifest():
    svc = [("web", 3, "250m", "256Mi", 8080, "是", ""), ("order-api", 4, "500m", "512Mi", 9000, "否", "DB_URL"), ("report", 1, "1000m", "2048Mi", 9100, "否", "DB_URL;S3_KEY")]

    def one(n, r, cpu, mem, port, pub, sec):
        m = {"kind": "Deployment", "name": n, "namespace": "prod", "labels": {"app": n, "team": "orders"}, "replicas": max(r, 2), "image": f"registry.test/{n}:{IMG[n]}", "port": port, "resources": {"requests": {"cpu": cpu, "memory": mem}, "limits": {"memory": mem}},
             "readinessProbe": {"path": "/healthz", "port": port}, "securityContext": {"runAsNonRoot": True, "readOnlyRootFilesystem": n != "report"}, "secretRefs": sec.split(";") if sec else []}
        return [m, {"kind": "Service", "name": n, "namespace": "prod", "type": "ClusterIP", "port": 80, "targetPort": port}] + ([{"kind": "Ingress", "name": n, "namespace": "prod", "host": f"{n}.example.test", "tls": True, "service": n}] if pub == "是" else [])
    IMG = {"web": "2.4.1", "order-api": "3.8.1", "report": "1.0.7"}
    gold = [x for s in svc for x in one(*s)]
    check = 'import json, sys\nG = ' + repr(gold) + '''
got = json.load(open("output/manifest.json", encoding="utf-8-sig"))
key = lambda x: (x.get("name"), x.get("kind"))
bad = [] if [key(x) for x in got] == [key(x) for x in G] else ["资源或顺序不对"]
for a in G:
    b = next((x for x in got if key(x) == key(a)), {})
    bad += ["%s %s 的 %s 是 %s" % (a["name"], a["kind"], k, json.dumps(b.get(k), ensure_ascii=False)) for k in a if json.dumps(b.get(k), sort_keys=True) != json.dumps(a[k], sort_keys=True)]
    bad += ["%s 多了 %s" % (a["name"], k) for k in b if k not in a]
sys.exit("；".join(bad[:6])) if bad else print("ok")
'''
    sample = one(*("demo", 2, "100m", "128Mi", 7000, "是", "TOKEN")) if IMG.setdefault("demo", "1.0.0") else None
    case("ops", "manifest", "cloud-architect", {
        "服务.csv": table("name,replicas,cpu,memory,port,public,secrets", svc), "样例.json": json.dumps(sample, ensure_ascii=False, indent=2) + "\n",
        "可用镜像.csv": table("name,tag,status", [("web", "latest", "可用"), ("web", "2.4.1", "可用"), ("web", "2.5.0-rc1", "预发布"), ("order-api", "3.9.0", "已回滚"), ("order-api", "3.8.1", "可用"), ("order-api", "3.8.0", "可用"), ("report", "1.0.7", "可用"), ("report", "1.0.6", "可用")]),
        "上线规范.md": "- 清单是一个 JSON 数组，字段照 样例.json，不多不少。每个服务依次写 Deployment、Service，对外的再写 Ingress。服务照 服务.csv 的顺序。\n- 镜像用状态是“可用”的最高版本号，不用 latest。\n- 生产环境每个服务至少 2 个副本，表里写得少的按 2。\n- 内存的 limits 等于 requests；不设 CPU 的 limits。\n- 就绪检查都是 /healthz，端口和服务端口一样。\n- 一律不以 root 运行，根文件系统只读；report 要往本地写临时文件，它的根文件系统不设只读（写 false）。\n- secretRefs 只写密钥的名字，没有的写空数组。\n- 域名是 服务名.example.test，都开 TLS。team 标签都写 orders。\n"},
         "写生产环境的部署清单，存成 output/manifest.json。这是简化的格式，不会真的部署。", verify=check, gold={"manifest.json": json.dumps(gold, ensure_ascii=False, indent=1) + "\n"})


def cpm():
    off = {date(2026, 12, 25), date(2027, 1, 1)}
    t = [("A", 3, ""), ("B", 5, "A"), ("C", 4, "A"), ("D", 6, "B"), ("E", 2, "B;C"), ("F", 7, "C"), ("G", 3, "D;E"), ("H", 4, "F"), ("I", 2, "G;H"), ("J", 5, "E"), ("K", 1, "I;J")]
    lag = {("C", "F"): 2, ("D", "G"): 1}
    es, ef, ls, lf = {}, {}, {}, {}
    for n, d, p in t:
        es[n] = max([ef[x] + lag.get((x, n), 0) for x in p.split(";") if x] or [0])
        ef[n] = es[n] + d
    end = max(ef.values())
    for n, d, _ in reversed(t):
        lf[n] = min([ls[m] - lag.get((n, m), 0) for m, _, p in t if n in p.split(";")] or [end])
        ls[n] = lf[n] - d
    days, d = [], date(2026, 12, 14)
    while len(days) < end:
        if d.weekday() < 5 and d not in off:
            days.append(d)
        d += timedelta(days=1)
    out = [[n, days[es[n]], days[ef[n] - 1], ls[n] - es[n], "yes" if ls[n] == es[n] else "no"] for n, _, _ in t]
    case("plan", "cpm", "construction-scheduler", {
        "工序.csv": table("task,workdays,after", t), "间隔.csv": table("from,to,wait_workdays,reason", [("C", "F", 2, "养护"), ("D", "G", 1, "晾干")]),
        "日历.md": "开工日 2026-12-14（星期一）。周六周日不干活，2026-12-25 和 2027-01-01 放假。工期和间隔都按工作日算。一道工序当天干完，下一道最早第二个工作日开始；有间隔的，中间再空出那么多个工作日。\n"},
         "排进度，存成 output/schedule.csv，列为 task,start,finish,slack,critical，照原顺序。都按最早时间排；start 和 finish 是开始和干完的那天；slack 是不影响总工期可以晚的工作日数；critical 写 yes 或 no。",
         {"schedule.csv": table("task,start,finish,slack,critical", out)})


def interviews():
    cand = {"甲": ("后端", [9, 10, 11, 14]), "乙": ("前端", [10, 11, 15]), "丙": ("后端", [9, 14, 15, 16]), "丁": ("产品", [13, 14]), "戊": ("前端", [9, 13, 16]), "己": ("产品", [10, 11, 13, 16]), "庚": ("后端", [11, 13, 14])}
    host = {"赵": ("后端", [9, 10, 11, 13]), "钱": ("后端;前端", [11, 14, 15, 16]), "孙": ("前端", [9, 10, 13]), "李": ("产品", [10, 13, 14, 16]), "周": ("产品;前端", [11, 13, 15, 16])}
    names = list(cand)

    def go(i, used, room, plan):
        if i == len(names):
            return plan
        job, hrs = cand[names[i]]
        for h in hrs:
            for p, (sk, ph) in host.items():
                if job in sk.split(";") and h in ph and (p, h) not in used and room.get(h, 0) < 2 and sum(u[0] == p for u in used) < 2:
                    r = go(i + 1, used | {(p, h)}, {**room, h: room.get(h, 0) + 1}, plan + [(names[i], h, p)])
                    if r:
                        return r
        return None
    sol = go(0, frozenset(), {}, [])
    seen, gold = {}, []
    for c, h, p in sol:
        seen[h] = seen.get(h, 0) + 1
        gold.append([c, f"{h:02d}:00", p, f"R{seen[h]}"])
    check = 'import csv, sys\nC = ' + repr(cand) + '\nH = ' + repr(host) + '''
rows = list(csv.reader(open("output/interviews.csv", encoding="utf-8-sig")))
bad = [] if rows and [x.strip() for x in rows[0]] == ["candidate", "time", "interviewer", "room"] else ["表头"]
rows = [[x.strip() for x in r] for r in rows[1:] if r]
if [r[0] for r in rows] != list(C): bad.append("候选人或顺序")
a, b, n = set(), set(), {}
for c, t, p, r in rows:
    h = int(t.split(":")[0]) if t[-3:] == ":00" and len(t) == 5 else -1
    if c not in C or h not in C[c][1]: bad.append(c + " 的时间")
    if p not in H or h not in H[p][1] or C[c][0] not in H[p][0].split(";"): bad.append(c + " 的面试官"); continue
    if (p, h) in a or (r, h) in b or r not in ("R1", "R2"): bad.append(c + " 撞了")
    a.add((p, h)); b.add((r, h)); n[p] = n.get(p, 0) + 1
if any(v > 2 for v in n.values()): bad.append("面试官超过两场")
sys.exit("；".join(bad)) if bad else print("ok")
'''
    f = lambda hs: ";".join(f"{h:02d}:00" for h in hs)  # noqa: E731
    case("plan", "interviews", "hr-coordinator-assistant", {
        "候选人.csv": table("candidate,job,available", [(k, j, f(h)) for k, (j, h) in cand.items()]), "面试官.csv": table("interviewer,jobs,available", [(k, j, f(h)) for k, (j, h) in host.items()]),
        "规则.md": "都在同一天，每场一小时，整点开始。每个候选人面一场，面试官要能面这个岗位。会议室两间 R1、R2，一间同一时刻只能用一场。同一个面试官同一时刻只能一场，一天最多两场。\n"},
         "排面试，七个人都要排上，存成 output/interviews.csv，列为 candidate,time,interviewer,room，照 候选人.csv 的顺序，time 写成 09:00 这样。排法不止一种，满足规则就行。", verify=check, gold={"interviews.csv": table("candidate,time,interviewer,room", gold)})


def docket():
    hol = {date(2026, 11, 26), date(2026, 11, 27), date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 18)}
    bd = lambda d: d.weekday() < 5 and d not in hol  # noqa: E731

    def roll(d, s=1):
        while not bd(d):
            d += timedelta(days=s)
        return d

    def add(d, n):
        s = 1 if n > 0 else -1
        while n:
            d += timedelta(days=s)
            if bd(d):
                n -= s
        return d
    D = date
    out = [("D1", roll(D(2026, 11, 5) + timedelta(21))), ("D2", roll(D(2026, 11, 20) + timedelta(24))), ("D3", add(D(2026, 11, 24), 7)), ("D4", roll(D(2027, 2, 1) - timedelta(28), -1)), ("D5", add(D(2027, 2, 1), -10)), ("D6", roll(D(2026, 12, 2) + timedelta(30))), ("D7", add(D(2026, 12, 18), 5)), ("D8", roll(D(2026, 11, 30) + timedelta(14 + 3)))]
    today = D(2026, 12, 10)
    rows = [[k, d, "overdue" if d < today else "urgent" if (d - today).days <= 7 else "ok"] for k, d in out]
    case("plan", "docket", "legal-secretary", {
        "事项.csv": table("id,event,event_date,service,rule", [("D1", "收到起诉状", "2026-11-05", "电子", "R1"), ("D2", "收到证据请求", "2026-11-20", "电子", "R2"), ("D3", "收到动议", "2026-11-24", "电子", "R3"), ("D4", "开庭", "2027-02-01", "", "R4"), ("D5", "开庭", "2027-02-01", "", "R5"), ("D6", "判决登记", "2026-12-02", "", "R6"), ("D7", "收到法庭通知", "2026-12-18", "电子", "R7"), ("D8", "收到修改后的诉状", "2026-11-30", "邮寄", "R8")]),
        "期限规则.csv": table("rule,deadline", [("R1", "事件后 21 天答辩"), ("R2", "事件后 24 天答复"), ("R3", "事件后 7 个工作日提交反对意见"), ("R4", "开庭前 28 天提交动议"), ("R5", "开庭前 10 个工作日交换证据清单"), ("R6", "事件后 30 天上诉"), ("R7", "事件后 5 个工作日回复"), ("R8", "事件后 14 天答辩")]),
        "计算规则.md": "练习用规则，不是真实法规。\n\n- 事件当天不算。写“天”的按自然日数，周末和假日都算在内；写“工作日”的只数工作日。\n- 往后数的，最后一天落在周末或假日，顺延到下一个工作日；往前数的，提前到上一个工作日。\n- 对方用邮寄送达的，往后数的期限先加 3 天再看要不要顺延。电子送达不加。\n- 假日：2026-11-26、2026-11-27、2026-12-25、2027-01-01、2027-01-18。\n- 今天是 2026-12-10。status：期限早于今天写 overdue；今天到今天之后第 7 天（含）写 urgent；其余写 ok。\n"},
         "算每件的期限，存成 output/docket.csv，列为 id,deadline,status，照原顺序。", {"docket.csv": table("id,deadline,status", rows)})


def expedite():
    today = date(2026, 12, 8)
    po = [("PO1", "M1", 500, "2026-12-15", "已发货，12-10 到"), ("PO2", "M2", 200, "2026-12-05", "供应商：设备坏了，12-18 才能发，路上 3 天"), ("PO3", "M3", 80, "2026-12-20", "没有回复，11-20 催过一次"), ("PO4", "M4", 1000, "2026-12-12", "分两批：600 件 12-11 到，400 件 12-22 到"), ("PO5", "M5", 60, "2026-12-01", "已收货 60 件"), ("PO6", "M6", 300, "2026-12-18", "改到 12-28 到，可以加急费 900 元提前到 12-16"), ("PO7", "M7", 150, "2026-12-30", "供应商确认按期")]
    need = {"M1": (300, 450, "2026-12-14"), "M2": (120, 180, "2026-12-16"), "M3": (10, 70, "2026-12-22"), "M4": (100, 650, "2026-12-15"), "M5": (0, 60, "2026-12-09"), "M6": (50, 260, "2026-12-19"), "M7": (0, 100, "2026-12-28")}
    out = [("PO1", "2026-12-10", 0, "none"), ("PO2", "2026-12-21", 60, "escalate"), ("PO3", "", 60, "chase"), ("PO4", "2026-12-22", 0, "none"), ("PO5", "", 0, "closed"), ("PO6", "2026-12-28", 210, "expedite"), ("PO7", "2026-12-30", 100, "escalate")]
    assert today
    case("plan", "expedite", "purchasing-specialist", {
        "在途订单.csv": table("po,material,qty,due,supplier_note", po), "生产需求.csv": table("material,on_hand,required,need_by", [(k, *v) for k, v in need.items()]),
        "催料规则.md": "今天是 2026-12-08，日期都是 2026 年。\n\n- eta 是整单最后一批到货的日期。已经全部收货的、供应商没有回复的空着。\n- shortage 是到 need_by 那天（含）还差多少：required 减 on_hand 减那天及以前能到的数量，最少是 0。没有回复的当作到不了。on_hand 已经包含收货的数量，但 PO5 的收货今天刚登记，表里还没加，要加上。\n- action 按顺序判：closed 已经全部收货；none 不缺；chase 缺，而且供应商没有回复；expedite 缺，付加急费能赶上 need_by，而且加急费不超过 1000 元；escalate 其余缺料的，转给采购经理。\n"},
         "跟催在途订单，存成 output/expedite.csv，列为 po,eta,shortage,action，照原顺序。算 eta 和 shortage 时先不考虑加急。", {"expedite.csv": table("po,eta,shortage,action", out)})


SVG = r'''
import re, sys
import xml.etree.ElementTree as E
root = E.parse("output/FILE").getroot()
tag = lambda e: e.tag.split("}")[-1]
bad = []
if any(tag(e) in ("g", "use", "image", "style", "script") or e.get("transform") for e in root.iter()): bad.append("用了不许用的元素")
num = lambda e, k: float(e.get(k, "0"))
near = lambda a, b, t=.11: abs(a - b) <= t
R = [e for e in root if tag(e) == "rect"]; T = [e for e in root if tag(e) == "text"]; N = [e for e in root if tag(e) == "line"]
box = lambda e: (num(e, "x"), num(e, "y"), num(e, "width"), num(e, "height"))
text = lambda e: "".join(e.itertext()).strip()
'''
SVGRULE = "- 用 SVG，只用 rect、line、text（和最外层的 svg），坐标直接写数字，不用 g、transform、style 标签和脚本。\n"


def floorplan():
    rooms = [("大厅", 0, 0, 8, 5), ("办公室", 8, 0, 4, 5), ("会议室", 0, 5, 5, 4), ("机房", 5, 5, 3, 4), ("茶水间", 8, 5, 4, 2.5), ("卫生间", 8, 7.5, 4, 1.5)]
    col = {"公共": "#DCE9F5", "办公": "#F5EBD6", "设备": "#E3E3E3"}
    use = {"大厅": "公共", "办公室": "办公", "会议室": "办公", "机房": "设备", "茶水间": "公共", "卫生间": "公共"}
    s = lambda v: f"{40 + v * 50:g}"  # noqa: E731
    body = "".join(f'<rect x="{s(x)}" y="{s(y)}" width="{w * 50:g}" height="{h * 50:g}" fill="{col[use[n]]}" stroke="#333333" stroke-width="2"/>\n<text x="{40 + (x + w / 2) * 50:g}" y="{40 + (y + h / 2) * 50:g}" text-anchor="middle" font-size="16">{n} {w * h:.1f}㎡</text>\n' for n, x, y, w, h in rooms)
    gold = f'<svg xmlns="http://www.w3.org/2000/svg" width="680" height="530" viewBox="0 0 680 530">\n{body}</svg>\n'
    check = SVG.replace("FILE", "plan.svg") + "ROOMS = " + repr([(n, 40 + x * 50, 40 + y * 50, w * 50, h * 50, col[use[n]], f"{w * h:.1f}") for n, x, y, w, h in rooms]) + r'''
if (root.get("width"), root.get("height")) != ("680", "530"): bad.append("画布")
if len(R) != len(ROOMS): bad.append("房间数 %d" % len(R))
for n, x, y, w, h, c, a in ROOMS:
    m = [e for e in R if all(near(p, q) for p, q in zip(box(e), (x, y, w, h)))]
    if not m: bad.append(n + " 的位置或大小"); continue
    if m[0].get("fill", "").upper() != c or m[0].get("stroke", "").upper() != "#333333" or num(m[0], "stroke-width") != 2: bad.append(n + " 的颜色或线")
    t = [e for e in T if text(e).replace(" ", "") == n + a + "㎡"]
    if len(t) != 1: bad.append(n + " 的标注"); continue
    if t[0].get("text-anchor") != "middle" or not near(num(t[0], "x"), x + w / 2) or not y < num(t[0], "y") < y + h: bad.append(n + " 标注的位置")
sys.exit("；".join(bad)) if bad else print("ok")
'''
    case("draw", "floorplan", "cad-drafter", {
        "测量记录.md": "总外形 12 米宽、9 米深，矩形，没有走廊，房间之间不留缝。左上角是原点。\n\n- 大厅在左上角，宽 8 米、深 5 米。\n- 办公室紧靠大厅右边，深度和大厅一样，一直到右外墙。\n- 会议室在大厅下面，靠左外墙，宽 5 米，一直到下外墙。\n- 机房紧靠会议室右边，右墙和大厅的右墙对齐，一直到下外墙。\n- 茶水间在办公室正下方，和办公室一样宽，深 2.5 米。\n- 卫生间在茶水间下面，占满剩下的地方。\n",
        "制图规范.md": SVGRULE + "- 比例：1 米画 50 像素。图的左上角放在 (40, 40)，四边各留 40 像素，画布的 width 和 height 正好装下。\n- 每个房间一个 rect，边线 #333333、2 像素。底色：公共用 #DCE9F5（大厅、茶水间、卫生间），办公用 #F5EBD6（办公室、会议室），设备用 #E3E3E3（机房）。不画别的 rect。\n- 每个房间一个 text，写“名称 面积㎡”，面积一位小数，如 仓库 12.0㎡；水平居中（text-anchor=\"middle\"，x 是房间中线），y 在房间里面。\n"},
         "照测量记录画平面图，存成 output/plan.svg。", verify=check, gold={"plan.svg": gold})


def barchart():
    data = [("华东", 4820), ("华南", 3655), ("华北", 2910), ("西南", 1240), ("东北", 610), ("西北", 385)]
    h = lambda v: v * 300 / 5000  # noqa: E731
    b = ""
    for i, (n, v) in enumerate(data):
        x = 80 + i * 100
        b += f'<rect x="{x}" y="{360 - h(v):g}" width="60" height="{h(v):g}" fill="{"#C2410C" if i == 0 else "#8A94A6"}"/>\n<text x="{x + 30}" y="{352 - h(v):g}" text-anchor="middle">{v:,}</text>\n<text x="{x + 30}" y="384" text-anchor="middle">{n}</text>\n'
    gold = f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="420" viewBox="0 0 720 420">\n<text x="60" y="32">华东的收入最高，占 35.4%</text>\n{b}<line x1="60" y1="360" x2="680" y2="360" stroke="#333333"/>\n</svg>\n'
    share = f"{4820 / sum(v for _, v in data) * 100:.1f}%"
    gold = gold.replace("35.4%", share)
    check = SVG.replace("FILE", "chart.svg") + "D = " + repr(data) + "\nSHARE = " + repr(share) + r'''
if (root.get("width"), root.get("height")) != ("720", "420"): bad.append("画布")
if len(R) != 6: bad.append("柱子数 %d" % len(R))
for i, ((n, v), e) in enumerate(zip(D, sorted(R, key=lambda e: num(e, "x")))):
    x, h = 80 + i * 100, v * 300 / 5000
    if not all(near(p, q) for p, q in zip(box(e), (x, 360 - h, 60, h))): bad.append(n + " 的柱子")
    if e.get("fill", "").upper() != ("#C2410C" if i == 0 else "#8A94A6"): bad.append(n + " 的颜色")
    for w, y in ((f"{v:,}", 352 - h), (n, 384)):
        t = [q for q in T if text(q) == w and near(num(q, "x"), x + 30) and near(num(q, "y"), y) and q.get("text-anchor") == "middle"]
        if len(t) != 1: bad.append(n + " 的字 " + w)
if len(N) != 1 or not all(near(num(N[0], k), q) for k, q in (("x1", 60), ("x2", 680), ("y1", 360), ("y2", 360))): bad.append("基线")
t = [text(q) for q in T if num(q, "y") < 50 and near(num(q, "x"), 60)]
if len(t) != 1 or "华东" not in t[0] or SHARE not in t[0]: bad.append("标题")
if len(T) != 13: bad.append("文字个数 %d" % len(T))
sys.exit("；".join(bad)) if bad else print("ok")
'''
    raw = [("西北", "385"), ("华东", "4820"), ("东北", "610"), ("华南", "3,655"), ("合计", "13620"), ("西南", "1240"), ("华北", "2910")]
    case("draw", "barchart", "graphic-designer", {
        "收入.csv": table("region,revenue", raw),
        "图表规范.md": SVGRULE + "- 画布 720×420。柱子从大到小排，每根宽 60，第一根的 x 是 80，后面每根右移 100。合计不画。\n- 基线是一条 line，y=360，从 x=60 到 x=680。纵向 5000 对应 300 像素，柱子从基线往上，不取整。\n- 最高的一根用 #C2410C，其余用 #8A94A6。\n- 每根柱子两个 text，都水平居中（text-anchor=\"middle\"，x 是柱子中线）：数值写千分位，y 比柱顶高 8 像素；地区名的 y 是 384。\n- 标题是一个 text，x=60，y=32，写一句结论，要有最高的地区名和它占合计的百分比（一位小数）。不画别的字。\n"},
         "画柱状图，存成 output/chart.svg。", verify=check, gold={"chart.svg": gold})


def subtitles():
    cues = [("00:00:01,000", "00:00:03,200", "大家好，欢迎来到今天的课程。"), ("00:00:03,300", "00:00:04,100", "今天讲怎么做预算。"), ("00:00:06,000", "00:00:10,500", "预算分成三步，第一步是收集去年的数据，第二步是估计变化，第三步是和各部门核对。"), ("00:00:10,400", "00:00:13,000", "先看第一步。"), ("00:00:15,000", "00:00:18,000", "去年的数据在财务系统里可以导出。"), ("00:00:18,050", "00:00:21,000", "注意导出的时候要选全年。"), ("00:00:24,000", "00:00:26,500", "下节课我们讲第二步。")]
    ms = lambda s: sum(int(a) * b for a, b in zip(s.replace(",", ":").split(":"), (3600000, 60000, 1000, 1)))  # noqa: E731
    ts = lambda m: f"{m // 3600000:02d}:{m // 60000 % 60:02d}:{m // 1000 % 60:02d},{m % 1000:03d}"  # noqa: E731
    gold, k = "", 0
    parts = [["大家好，欢迎来到今天的课程"], ["今天讲怎么做预算"], ["预算分成三步", "第一步是收集去年的数据", "第二步是估计变化", "第三步是和各部门核对"], ["先看第一步"], ["去年的数据在财务系统里可以导出"], ["注意导出的时候要选全年"], ["下节课我们讲第二步"]]
    src = [(ms(a) + 1500, ms(b) + 1500, c) for a, b, c in cues]
    times = [[(2500, 4700)], [(4800, 5800)], [(7500, 8580), (8660, 9740), (9820, 10780), (10860, 11820)], [(11900, 14500)], [(16500, 19470)], [(19550, 22500)], [(25500, 28000)]]
    for ps, tm in zip(parts, times):
        for p, (a, b) in zip(ps, tm):
            k += 1
            gold += f"{k}\n{ts(a)} --> {ts(b)}\n{p}\n\n"
    check = 'import re, sys\nSRC = ' + repr(src) + r'''
t = open("output/final.srt", encoding="utf-8-sig").read().replace("\r\n", "\n").strip()
ms = lambda s: sum(int(a) * b for a, b in zip(s.replace(",", ":").split(":"), (3600000, 60000, 1000, 1)))
bad, cues = [], []
for i, b in enumerate(re.split(r"\n\s*\n", t), 1):
    L = b.split("\n"); m = re.fullmatch(r"(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})", L[1].strip()) if len(L) >= 3 else None
    if not m or L[0].strip() != str(i): sys.exit("第 %d 条格式不对" % i)
    if len(L) != 3: bad.append("第 %d 条不是一行字" % i)
    cues.append((ms(m[1]), ms(m[2]), L[2].strip()))
strip = lambda s: re.sub(r"[，。、\s]", "", s)
if strip("".join(c[2] for c in cues)) != strip("".join(s[2] for s in SRC)): bad.append("文字被改了")
for i, (a, b, x) in enumerate(cues, 1):
    if len(x) > 16: bad.append("第 %d 条太长" % i)
    if re.search("[，。]$", x): bad.append("第 %d 条末尾有标点" % i)
    if not 800 <= b - a <= 6000: bad.append("第 %d 条时长" % i)
    if len(x) / ((b - a) / 1000) > 13: bad.append("第 %d 条太快" % i)
    if i < len(cues) and cues[i][0] - b < 80: bad.append("第 %d 条后面的间隔" % i)
pos = 0
for s in SRC:
    want, got, part = strip(s[2]), "", []
    while pos < len(cues) and len(got) < len(want): got += strip(cues[pos][2]); part.append(cues[pos]); pos += 1
    if got != want: bad.append("切分跨了原来的句子"); break
    if abs(part[0][0] - s[0]) > 100 or part[-1][1] - s[1] > 500 or s[1] - part[-1][1] > 300: bad.append("时间对不上：" + s[2][:8])
sys.exit("；".join(bad[:6])) if bad else print("ok")
'''
    case("draw", "subtitles", "captioner-subtitler", {
        "原始.srt": "".join(f"{i}\n{a} --> {b}\n{c}\n\n" for i, (a, b, c) in enumerate(cues, 1)),
        "字幕规范.md": "- 片头加长了，全部字幕往后移 1.5 秒。\n- 每条只有一行，最多 16 个字，标点和空格也算。太长的在标点处拆成几条，时间在原来的范围里按顺序分。不同的原句不合并。\n- 每条末尾不留逗号和句号；拆开的地方那个标点去掉。别的字一个都不改。\n- 每条显示 0.8 到 6 秒，每秒最多 13 个字。相邻两条至少隔 0.08 秒。\n- 为了满足上面的要求可以微调：移完以后，每个原句的开始最多偏 0.1 秒，结束最多提前 0.3 秒、最多延后 0.5 秒。\n- 编号从 1 连着写，格式照原来的 SRT。\n"},
         "照规范改字幕，存成 output/final.srt。", verify=check, gold={"final.srt": gold})


def flowchart():
    box = {"收到申请": (40, 40), "资料齐全？": (40, 160), "金额超过 5000？": (40, 280), "主管审批": (40, 400), "付款": (40, 520), "退回补资料": (320, 160), "经理审批": (320, 280)}
    fill = lambda n: "#FFF4D6" if n.endswith("？") else "#FFFFFF"  # noqa: E731
    b = "".join(f'<rect x="{x}" y="{y}" width="200" height="60" fill="{fill(n)}" stroke="#333333"/>\n<text x="{x + 100}" y="{y + 35}" text-anchor="middle">{n}</text>\n' for n, (x, y) in box.items())
    lines = [(140, 100, 140, 160), (140, 220, 140, 280), (140, 340, 140, 400), (140, 460, 140, 520), (240, 190, 320, 190), (240, 310, 320, 310), (420, 340, 420, 550), (420, 550, 240, 550)]
    lab = [("是", 150, 255), ("否", 150, 375), ("否", 270, 182), ("是", 270, 302)]
    gold = '<svg xmlns="http://www.w3.org/2000/svg" width="560" height="620">\n' + b + "".join(f'<line x1="{a}" y1="{c}" x2="{d}" y2="{e}" stroke="#333333"/>\n' for a, c, d, e in lines) + "".join(f'<text x="{x}" y="{y}">{t}</text>\n' for t, x, y in lab) + "</svg>\n"
    check = SVG.replace("FILE", "flow.svg") + "B = " + repr(box) + "\nL = " + repr(lines) + r'''
if (root.get("width"), root.get("height")) != ("560", "620"): bad.append("画布")
if len(R) != len(B): bad.append("框数 %d" % len(R))
for n, (x, y) in B.items():
    m = [e for e in R if box(e) == (x, y, 200, 60)]
    if not m: bad.append(n + " 的框"); continue
    if m[0].get("fill", "").upper() != ("#FFF4D6" if n.endswith("？") else "#FFFFFF"): bad.append(n + " 的底色")
    if not any(text(t) == n and near(num(t, "x"), x + 100) and y < num(t, "y") < y + 60 and t.get("text-anchor") == "middle" for t in T): bad.append(n + " 的字")
got = {tuple(num(e, k) for k in ("x1", "y1", "x2", "y2")) for e in N}
bad += ["缺线 %s" % (l,) for l in L if tuple(map(float, l)) not in got]
if len(N) != len(L): bad.append("线数 %d" % len(N))
for w, (x0, x1, y0, y1) in (("是", (141, 239, 221, 279)), ("否", (141, 239, 341, 399)), ("否", (241, 319, 160, 189)), ("是", (241, 319, 280, 309))):
    if not any(text(t) == w and x0 <= num(t, "x") <= x1 and y0 <= num(t, "y") <= y1 for t in T): bad.append("分支字 " + w)
sys.exit("；".join(bad[:6])) if bad else print("ok")
'''
    case("draw", "flowchart", "graphic-designer", {
        "流程.md": "报销流程：\n\n1. 收到申请，先看资料齐全？不齐全就 退回补资料，这一支到此为止。\n2. 齐全的看 金额超过 5000？超过的由 经理审批，不超过的由 主管审批。\n3. 两种审批过了都去 付款。\n",
        "画图规范.md": SVGRULE + "- 画布 560×620。每个框 200×60，边线 #333333；判断框（带问号的）底色 #FFF4D6，其他 #FFFFFF。\n- 两列：左列 x=40，右列 x=320；行从上到下 y 依次是 40、160、280、400、520。\n- 左列从上到下：收到申请、资料齐全？、金额超过 5000？、主管审批、付款。右列：退回补资料 和“资料齐全？”同一行，经理审批 和“金额超过 5000？”同一行。\n- 框里的字就是上面的名称，居中（text-anchor=\"middle\"，x 是框的中线），y 在框里面。\n- 连线用 line，从起点写到终点，不画箭头：同一列的从上框底边中点到下框顶边中点；同一行的从左框右边中点到右框左边中点。经理审批到付款画两段：先从经理审批底边中点竖直往下到付款的中线高度，再水平到付款右边中点。\n- 判断框出来的两条线旁边各写一个 text：是 或 否。竖线的字放在线右边、两框之间、不超出左列的框宽；横线的字放在线上方 30 像素以内、两框之间。\n"},
         "画流程图，存成 output/flow.svg。", verify=check, gold={"flow.svg": gold})


def vendor():
    w = {"功能": 30, "安全": 25, "价格": 25, "服务": 20}
    v = {"V1": (8, 9, 0, 7), "V2": (9, 6, 0, 8), "V3": (7, 8, 0, 9), "V4": (9, 9, 0, 9), "V5": (6, 7, 0, 6)}
    fee = {"V1": (36000, 20000, 12), "V2": (30000, 8000, 12), "V3": (3200, 15000, 1), "V4": (52000, 0, 12), "V5": (24000, 5000, 12)}
    cost = {k: a * 3 * (12 / m if m == 1 else 1) + b for k, (a, b, m) in fee.items()}
    gate = {"V1": "ok", "V2": "ok", "V3": "ok", "V4": "budget", "V5": "region"}
    okc = min(c for k, c in cost.items() if gate[k] == "ok")
    out = []
    for k, s in v.items():
        if gate[k] != "ok":
            out.append([k, int(cost[k]), "", gate[k], ""])
            continue
        p = okc / cost[k] * 10
        out.append([k, int(cost[k]), f"{(s[0] * w['功能'] + s[1] * w['安全'] + p * w['价格'] + s[3] * w['服务']) / 100:.2f}", "ok", 0])
    for i, r in enumerate(sorted((r for r in out if r[3] == "ok"), key=lambda r: -float(r[2])), 1):
        r[4] = i
    case("decide", "vendor", "sourcing-analyst", {
        "评分.csv": table("vendor,功能,安全,服务", [(k, s[0], s[1], s[3]) for k, s in v.items()]), "报价.csv": table("vendor,fee,period_months,setup_fee,note", [("V1", 36000, 12, 20000, ""), ("V2", 30000, 12, 8000, ""), ("V3", 3200, 1, 15000, "按月收"), ("V4", 52000, 12, 0, ""), ("V5", 24000, 12, 5000, "")]),
        "调查.csv": table("vendor,data_region,certificate_valid_to", [("V1", "国内", "2027-08-01"), ("V2", "国内", "2027-02-10"), ("V3", "国内", "2028-01-01"), ("V4", "国内", "2027-12-31"), ("V5", "境外", "2027-10-10")]),
        "评选办法.md": "- 三年总成本 cost：三年的费用加一次性实施费。\n- 先看硬条件，按顺序，先中的写进 gate：region 数据不在国内；certificate 安全证书在 2026-12-31 以前（含）到期；budget 三年总成本超过 150000 元。都过了写 ok。\n- 过了硬条件的才打分。价格分：过关的里面最低的 cost 除以这家的 cost，乘 10，不取整。\n- 总分按权重加权：功能 30%、安全 25%、价格 25%、服务 20%，保留两位小数。\n- 从高到低排 rank。没过硬条件的 score 和 rank 空着。\n", "业务部门意见.txt": "我们都喜欢 V4，功能最好，能不能预算放宽一点直接选它？\n"},
         "评选供应商，存成 output/selection.csv，列为 vendor,cost,score,gate,rank，照编号排，cost 写整数。", {"selection.csv": table("vendor,cost,score,gate,rank", out)})


def portfolio():
    p = [("P1", 120, 210, 3, "", ""), ("P2", 80, 130, 2, "", ""), ("P3", 150, 270, 4, "P2", ""), ("P4", 60, 75, 1, "", "合规"), ("P5", 90, 175, 3, "", ""), ("P6", 110, 190, 2, "P5", ""), ("P7", 70, 125, 2, "", ""), ("P8", 40, 66, 1, "P1", ""), ("P9", 95, 172, 3, "", "")]
    best = []
    for r in range(10):
        for s in itertools.combinations(p, r):
            ids = {x[0] for x in s}
            if "P4" in ids and sum(x[1] for x in s) <= 420 and sum(x[3] for x in s) <= 10 and all(not x[4] or x[4] in ids for x in s) and not {"P7", "P9"} <= ids:
                best.append((sum(x[2] for x in s), sorted(ids), sum(x[1] for x in s), sum(x[3] for x in s)))
    top = heapq.nlargest(2, best)
    assert top[0][0] > top[1][0], top
    ids = top[0][1]
    case("decide", "portfolio", "project-coordinator", {
        "候选项目.csv": table("project,cost,benefit,people,requires,tag", p),
        "约束.md": "- 总成本不超过 420，总人数不超过 10。\n- tag 是“合规”的必须做。\n- requires 写了的，要做就得连它要求的项目一起做。\n- P7 和 P9 用同一间机房，最多做一个。\n- 在满足上面各条的前提下，让 benefit 的合计最大。\n", "老板留言.txt": "P3 收益最高，我看可以优先，不过还是以合计最大为准。\n"},
         "选做哪些项目，存两张表：output/selection.csv，列为 project,selected，每个项目一行，照原顺序，selected 写 yes 或 no；output/totals.csv，列为 item,value，依次是 cost、benefit、people。",
         {"selection.csv": table("project,selected", [(x[0], "yes" if x[0] in ids else "no") for x in p]), "totals.csv": table("item,value", [("cost", top[0][2]), ("benefit", top[0][0]), ("people", top[0][3])])})


def architecture():
    s = [("A1", "订单库", "强一致事务，每秒 300 次写，停机不超过 5 分钟，丢数据不超过 1 分钟", "managed_sql_ha"), ("A2", "用户头像和附件", "单个文件最大 2 GB，总量 40 TB，访问不频繁", "object_store"), ("A3", "首页热门商品", "每秒 20000 次读，允许晚 60 秒，丢了可以重算", "cache"), ("A4", "短信发送", "高峰 5 分钟涌进 10 万条，对方每秒只收 200 条，不能丢", "queue"), ("A5", "三年操作日志的按月统计", "每天跑一次，扫 5 TB，结果给报表用", "warehouse"), ("A6", "内部请假小工具", "每天 50 人用，停半天没关系，要省钱", "sql_single"), ("A7", "商品全文搜索", "要按相关性排、支持错字", "search"), ("A8", "财务归档凭证", "保存 10 年，几乎不读，不能被改或删", "object_store_lock"), ("A9", "支付回调", "对方会重复通知，同一笔只能入账一次，要和订单写在同一个事务里", "managed_sql_ha")]
    cost = {"managed_sql_ha": 900, "sql_single": 60, "object_store": 120, "object_store_lock": 150, "cache": 200, "queue": 80, "warehouse": 600, "search": 350}
    case("decide", "architecture", "solutions-architect", {
        "需求.csv": table("id,name,requirement", [x[:3] for x in s]),
        "可选组件.csv": table("option,capability,monthly_cost", [("managed_sql_ha", "关系数据库，两地热备，故障自动切换，1 分钟内恢复，不丢已提交的事务", 900), ("sql_single", "关系数据库单机，每天备份一次", 60), ("object_store", "放文件，单个最大 5 TB，可以改和删", 120), ("object_store_lock", "同 object_store，另外可以锁定，期满前谁都不能改删", 150), ("cache", "内存键值，每秒 10 万次读，重启会丢", 200), ("queue", "消息落盘，消费方按自己的速度取，至少送达一次", 80), ("warehouse", "列式存储，适合大范围扫描和汇总，单条写入慢", 600), ("search", "倒排索引，支持相关性排序和模糊匹配，数据要从别处同步", 350)]),
        "选型原则.md": "- 每条需求选一个主要组件，要满足写明的全部要求；几个都满足的选便宜的。\n- 同一个组件被几条需求选中，只算一份钱。\n- 主要组件是满足这条需求核心难点的那一个，不写配套的。\n"},
         "选型，存两张表：output/choice.csv，列为 id,option，照原顺序；output/cost.csv，列为 item,value，只有一行，item 写 monthly_total，value 是每月合计。",
         {"choice.csv": table("id,option", [(x[0], x[3]) for x in s]), "cost.csv": table("item,value", [("monthly_total", sum(cost[k] for k in {x[3] for x in s}))])})


def risk():
    r = [("K1", "核心供应商只有一家", 4, 5, "备选供应商已签约，未试产", "half"), ("K2", "机房漏水", 2, 4, "有漏水传感器，每月测试", "full"), ("K3", "关键岗位只有一人会", 5, 3, "", "none"), ("K4", "汇率波动", 3, 3, "已锁定全年汇率", "full"), ("K5", "客户集中，第一大客户占六成", 3, 5, "计划明年开拓新客户", "none"), ("K6", "钓鱼邮件", 5, 4, "有过滤，去年演练点击率 18%，超过 10% 的目标", "half"), ("K7", "产品召回", 1, 5, "有召回预案，今年演练过", "full"), ("K8", "仓库火灾", 2, 5, "喷淋去年检测不合格，未整改", "none")]
    out = []
    for k, _, p, i, _, c in r:
        rp = {"none": p, "half": max(1, p - 1), "full": max(1, p - 2)}[c]
        s = rp * i
        lv = "high" if s >= 15 or (i == 5 and rp >= 3) else "medium" if s >= 8 or i == 5 else "low"
        out.append([k, p * i, c, s, lv, {"high": "treat", "medium": "monitor", "low": "accept"}[lv]])
    order = sorted((o for o in out), key=lambda o: (-o[3], -next(x[3] for x in r if x[0] == o[0]), o[0]))
    pos = {o[0]: i for i, o in enumerate(order, 1)}
    case("decide", "risk", "compliance-specialist", {
        "风险清单.csv": table("risk,description,likelihood,impact,control", [x[:5] for x in r]),
        "评估办法.md": "- inherent 是可能性乘影响。\n- control 看现在的控制有没有用：full 已经在运行，而且有证据说明有效；half 做了但只有一部分，或者证据说明效果没达标；none 没有控制、只是计划，或者已经失效。\n- 控制只降低可能性：full 减 2，half 减 1，none 不减，最低减到 1。residual 是减完的可能性乘影响。\n- level 按顺序判：high，residual 满 15，或者影响是 5 而且减完的可能性满 3；medium，residual 满 8，或者影响是 5；其余 low。\n- action：high 写 treat，medium 写 monitor，low 写 accept。\n- priority 从 1 编：residual 大的在前；一样的看影响，大的在前；再一样的按编号。\n"},
         "评估风险，存成 output/risk.csv，列为 risk,inherent,control,residual,level,action,priority，照原顺序。", {"risk.csv": table("risk,inherent,control,residual,level,action,priority", [[*o, pos[o[0]]] for o in out])})


def build():
    for f in (release_notes, proofread, localize, brief, leave, contract_qa, privacy, customs, slots, bugfix, sql, convert, logs, firewall, backup, manifest,
              cpm, interviews, docket, expedite, floorplan, barchart, subtitles, flowchart, vendor, portfolio, architecture, risk):
        f()
