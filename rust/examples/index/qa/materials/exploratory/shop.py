"""订单小程序：python3 shop.py 命令 参数...  状态存在当前目录的 state.json。"""
import json
import os
import sys

FILE = "state.json"


def main(args):
    s = json.load(open(FILE)) if os.path.exists(FILE) else {"stock": {"pen": 5, "book": 2}, "orders": []}
    cmd = args[0] if args else ""
    if cmd == "stock":
        print(s["stock"].get(args[1], "unknown"))
    elif cmd == "order":
        sku, qty = args[1], int(args[2])
        if sku not in s["stock"]:
            print("unknown")
        elif qty > s["stock"][sku]:
            print("short")
        else:
            s["stock"][sku] -= qty
            s["orders"].append({"id": len(s["orders"]) + 1, "sku": sku, "qty": qty, "state": "new"})
            print(len(s["orders"]))
    elif cmd in ("ship", "cancel"):
        found = [o for o in s["orders"] if o["id"] == int(args[1])]
        if not found:
            print("unknown")
        elif cmd == "ship":
            if found[0]["state"] == "new":
                found[0]["state"] = "shipped"
                print("ok")
            else:
                print("refused")
        else:
            if found[0]["state"] == "shipped":
                print("refused")
            else:
                found[0]["state"] = "cancelled"
                s["stock"][found[0]["sku"]] += found[0]["qty"]
                print("ok")
    elif cmd == "list":
        for o in s["orders"]:
            print(o["id"], o["sku"], o["qty"], o["state"])
    else:
        print("usage")
    json.dump(s, open(FILE, "w"))


main(sys.argv[1:])
