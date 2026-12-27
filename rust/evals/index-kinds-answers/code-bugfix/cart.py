"""购物车。金额都用分（整数）。"""
import json


class Cart:
    def __init__(self, items=None):
        self.items = [dict(it) for it in items or []]

    def add(self, sku, price, qty=1):
        for it in self.items:
            if it["sku"] == sku:
                it["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        """删掉这个 sku 的所有行；没有就什么也不做。"""
        self.items = [it for it in self.items if it["sku"] != sku]

    def subtotal(self):
        return sum(it["price"] * it["qty"] for it in self.items)

    def discount(self, percent):
        """返回打折后的金额，按分四舍五入（0.5 进位）。"""
        return (self.subtotal() * (100 - percent) + 50) // 100

    def split(self, n):
        """把小计分成 n 份，差的分从前面的份里一分一分补，加起来要等于小计。"""
        q, r = divmod(self.subtotal(), n)
        return [q + (i < r) for i in range(n)]

    def dumps(self):
        return json.dumps(self.items)

    @classmethod
    def loads(cls, text):
        return cls(json.loads(text))

    def cheapest(self):
        """最便宜的商品的 sku；一样便宜取先加的；空车返回 None。"""
        return min(self.items, key=lambda it: it["price"])["sku"] if self.items else None
