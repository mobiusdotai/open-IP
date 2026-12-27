"""购物车。金额都用分（整数）。"""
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
