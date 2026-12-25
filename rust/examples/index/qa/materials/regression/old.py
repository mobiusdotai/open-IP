"""python3 old.py 金额 会员(yes/no) 件数 —— 输出应付金额"""
import sys


def price(amount, member, qty):
    if amount < 0:
        return "0.00"
    off = 0.10 if amount >= 100 else 0
    if member == "yes":
        off += 0.05
    ship = 0 if amount >= 50 else 6
    return f"{amount * (1 - off) + ship + (2 if qty > 10 else 0):.2f}"


print(price(float(sys.argv[1]), sys.argv[2], int(sys.argv[3])))
