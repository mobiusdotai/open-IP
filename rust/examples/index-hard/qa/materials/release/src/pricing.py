"""下单计价。见 需求/计价需求_v2.md。"""
from datetime import date

TIERS = {"none": 1.0, "silver": 0.98, "gold": 0.95}
STEPS = ((50, 0.90), (10, 0.95))
COUPONS = {
    "SAVE20": (date(2026, 11, 1), date(2026, 11, 30)),
    "HALF": (date(2026, 11, 11), date(2026, 11, 11)),
}
FREE_FROM = 9900
SHIPPING = 800


def _check(qty, unit, tier, coupon):
    for value, top, name in ((qty, 99, "qty"), (unit, 1_000_000, "unit")):
        if type(value) is not int or value < 1 or value > top:
            raise ValueError(name)
    if tier not in TIERS:
        raise ValueError("tier")
    if coupon and coupon not in COUPONS:
        raise ValueError("coupon")


def _discount(amount, rate):
    return round(amount * rate)


def _usable(coupon, tier, day):
    if not coupon or (coupon == "HALF" and tier == "gold"):
        return False
    start, end = COUPONS[coupon]
    return start <= day < end or start == end == day


def price(qty, unit, tier, coupon, day):
    _check(qty, unit, tier, coupon)
    day = date.fromisoformat(day)
    amount = qty * unit
    for least, rate in STEPS:
        if qty > least:
            amount = _discount(amount, rate)
            break
    amount = _discount(amount, TIERS[tier])
    shipping = 0 if tier == "gold" or amount >= FREE_FROM else SHIPPING
    if _usable(coupon, tier, day):
        if coupon == "SAVE20" and amount >= 20000:
            amount -= 2000
        elif coupon == "HALF":
            amount = max(_discount(amount, 0.5), amount - 500)
    return max(amount + shipping, 1)
