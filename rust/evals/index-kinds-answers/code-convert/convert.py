import csv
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
