"""购物车。金额都用分（整数）。"""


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
