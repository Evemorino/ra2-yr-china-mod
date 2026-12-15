#!/usr/bin/env python3
"""统计补丁之后中国能造多少条目，并和原版 10 国做对比。

用法:
    python count_buildable.py --rules rulesmd.ini --patch ../mod/my-patch.ini
"""
import argparse
import re

PLAYABLE = ["Americans", "Alliance", "French", "Germans", "British",
            "Africans", "Arabs", "Confederation", "Russians", "YuriCountry"]

# 关心的关键条目，用来一眼看出特色兵种有没有覆盖到
SPOT_CHECK = ["TANY", "JUMPJET", "SNIPE", "TNKD", "BEAG", "GTGCAN", "DESO",
              "TTNK", "DTRUCK", "TERROR", "YURIPR", "YAGNTC",
              "AMCV", "SMCV", "PCV", "GACNST", "NACNST", "YACNST"]


def parse(p):
    secs, cur = [], None
    with open(p, encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith(";"):
                continue
            if s.startswith("["):
                m = re.match(r"\[([^\]]+)\]", s)
                if m:
                    cur = {"__n": m.group(1).strip()}
                    secs.append(cur)
                continue
            if cur is not None and "=" in s:
                k, v = s.split("=", 1)
                cur[k.strip()] = v.split(";", 1)[0].strip()
    return secs


def H(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rules", default="rulesmd.ini", help="明文 rulesmd.ini 路径")
    ap.add_argument("--patch", default="../mod/my-patch.ini", help="补丁 ini 路径")
    args = ap.parse_args()

    base = parse(args.rules)
    pat = {s["__n"]: s for s in parse(args.patch)}

    def own(n):
        return H(pat.get(n, {}).get("Owner", "")) or H(
            next((s for s in base if s["__n"] == n), {}).get("Owner", ""))

    def req(n):
        return H(pat.get(n, {}).get("RequiredHouses", "")) or H(
            next((s for s in base if s["__n"] == n), {}).get("RequiredHouses", ""))

    def forb(n):
        return H(next((s for s in base if s["__n"] == n), {}).get("ForbiddenHouses", ""))

    def china_ok(n):
        o, r, f = own(n), req(n), forb(n)
        if "China" in f:
            return False
        if o and "China" not in o:
            return False
        if r and "China" not in r:
            return False
        return True

    def stock_ok(n, c):
        o, r, f = own(n), req(n), forb(n)
        return c in o and (not r or c in r) and c not in f

    total = 0
    per_country = {c: 0 for c in PLAYABLE + ["China"]}
    china = []
    for sec in base:
        n = sec["__n"]
        try:
            tl = int(sec.get("TechLevel", "-1"))
        except ValueError:
            tl = -1
        if tl < 0 or not own(n):
            continue
        total += 1
        # TechLevel 超过 10 的条目正常对局到不了，不算进可造数
        if china_ok(n) and tl <= 10:
            china.append(n)
            per_country["China"] += 1
        for c in PLAYABLE:
            if stock_ok(n, c) and tl <= 10:
                per_country[c] += 1

    print(f"可建造条目总数（TechLevel>=0 且有 Owner）: {total}")
    print(f"中国可造: {len(china)}")
    print()
    print("原版各国可造数:")
    for c in PLAYABLE:
        print(f"  {c:<15} {per_country[c]}")
    print()
    print("抽查:")
    for k in SPOT_CHECK:
        mark = "可造" if k in china else "不可造"
        print(f"  {k:<10} {mark}")


if __name__ == "__main__":
    main()
