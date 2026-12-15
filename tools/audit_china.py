#!/usr/bin/env python3
"""按引擎真实判定，审计「中国到底能造什么」。

为什么不看 Owner=：
    VERA20K（以及原版 YR）的 CanBuild 只看 TechLevel / RequiredHouses /
    ForbiddenHouses / 前置链，完全不读 Owner=；Owner= 只在 FindFactory 里
    用来判断「产品 Owner」和「生产它的工厂建筑 Owner」有没有交集。
    所以判断中国能不能造某条目，必须同时满足：
      1. RequiredHouses 为空或含 China；
      2. ForbiddenHouses 不含 China；
      3. 0 <= TechLevel <= 房主科技等级（遭遇战 10）；
      4. 该条目 Owner 与某个「中国能拥有的工厂建筑」的 Owner 有交集；
      5. 前置链从初始建造厂出发可达（Prerequisite / Prerequisite.Lists / 通用组）。
    只看 Owner 会得出错误结论（旧版 count_buildable.py 就是这么错的）。

用法:
    python audit_china.py --rules rulesmd.ini --patch ../mod/my-patch.ini
    python audit_china.py --rules rulesmd.ini --patch ../mod/my-patch.ini --json
"""
import argparse
import collections
import json
import re

PLAYABLE = ["Americans", "Alliance", "French", "Germans", "British",
            "Africans", "Arabs", "Confederation", "Russians", "YuriCountry"]
REGISTRY_KEYS = ("INFANTRYTYPES", "VEHICLETYPES", "AIRCRAFTTYPES", "BUILDINGTYPES")
CAT_LABEL = {"INFANTRYTYPES": "步兵", "VEHICLETYPES": "载具",
             "AIRCRAFTTYPES": "飞行器", "BUILDINGTYPES": "建筑"}
FACTORY_KEY = {"INFANTRYTYPES": "INFANTRYTYPE", "VEHICLETYPES": "UNITTYPE",
               "AIRCRAFTTYPES": "AIRCRAFTTYPE", "BUILDINGTYPES": "BUILDINGTYPE"}
GROUP_KEYS = (("PREREQUISITEPOWER", "POWER"), ("PREREQUISITEFACTORY", "FACTORY"),
              ("PREREQUISITEBARRACKS", "BARRACKS"), ("PREREQUISITERADAR", "RADAR"),
              ("PREREQUISITETECH", "TECH"), ("PREREQUISITEPROC", "PROC"))
START_CONYARD = "GACNST"   # 中国开局：盟军基地车 AMCV 展开

BASE = {}
PAT = {}
REG = {}
GROUPS = {}
AVAIL = {}
_ORDER = []


def parse(path):
    secs, cur = [], None
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith(";"):
                continue
            if s.startswith("["):
                m = re.match(r"\[([^\]]+)\]", s)
                if m:
                    cur = {"__n": m.group(1).strip().upper()}
                    secs.append(cur)
                continue
            if cur is not None and "=" in s:
                k, v = s.split("=", 1)
                cur[k.strip().upper()] = v.split(";", 1)[0].strip()
    return secs


def H(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


def sec(n):
    d = dict(BASE.get(n, {}))
    d.update(PAT.get(n, {}))
    return d


def _list(n, key):
    d = sec(n)
    return H(d[key]) if key in d else None


def owner(n):
    return _list(n, "OWNER") or []


def required(n):
    return _list(n, "REQUIREDHOUSES")          # None = 不限制


def forbidden(n):
    return _list(n, "FORBIDDENHOUSES") or []


def tl(n):
    try:
        return int(sec(n).get("TECHLEVEL", "-1"))
    except ValueError:
        return -1


def china_gate(n):
    """CanBuild 里与 Owner 无关的国别门槛。"""
    req = required(n)
    if req is not None and "CHINA" not in [x.upper() for x in req]:
        return "RequiredHouses"
    if "CHINA" in [x.upper() for x in forbidden(n)]:
        return "ForbiddenHouses"
    if tl(n) < 0:
        return "TechLevel<0"
    if tl(n) > 10:
        return "TechLevel>10"
    return None


def owner_mask(n):
    return {x.upper() for x in owner(n)}


def china_buildable(cat, n):
    """FindFactory(Owner 交集) + CanBuild(国别门槛)。AVAIL 需先算好。"""
    if china_gate(n) or not owner(n):
        return False
    om = owner_mask(n)
    return any(om & owner_mask(f) for f in AVAIL[cat])


def factory_types(cat):
    want = FACTORY_KEY[cat]
    return [b for b in REG["BUILDINGTYPES"]
            if sec(b).get("FACTORY", "").upper() == want]


def _compute_avail():
    AVAIL.clear()
    for cat in REG:
        AVAIL[cat] = []
    for _ in range(8):
        changed = False
        for cat in REG:
            for b in factory_types(cat):
                if b in AVAIL[cat]:
                    continue
                ok = b == START_CONYARD or (
                    china_gate(b) is None and any(
                        owner_mask(b) & owner_mask(f) for f in AVAIL["BUILDINGTYPES"]))
                if ok:
                    AVAIL[cat].append(b)
                    changed = True
        if not changed:
            break


def load(rules_path, patch_path):
    global BASE, PAT, REG, GROUPS
    BASE, PAT, REG, GROUPS = {}, {}, {}, {}
    for s in parse(rules_path):
        BASE.setdefault(s["__n"], {}).update({k: v for k, v in s.items() if k != "__n"})
    for s in parse(patch_path):
        PAT.setdefault(s["__n"], {}).update({k: v for k, v in s.items() if k != "__n"})
    for key in REGISTRY_KEYS:
        ids = []
        for src in (BASE, PAT):
            for v in src.get(key, {}).values():
                if v and v.upper() not in ids:
                    ids.append(v.upper())
        REG[key] = ids
    gen = sec("GENERAL")
    for key, gname in GROUP_KEYS:
        if key in gen:
            GROUPS[gname] = [x.upper() for x in H(gen[key])]
    _compute_avail()


def prereq_lists(n):
    d = sec(n)
    lists = []
    base_toks = [t.upper() for t in H(d.get("PREREQUISITE", ""))]
    if base_toks:
        lists.append(base_toks)
    k = d.get("PREREQUISITE.LISTS")
    if k is not None:
        for i in range(1, int(k) + 1):
            lists.append([t.upper() for t in H(d.get(f"PREREQUISITE.LIST{i}", ""))])
    return lists


def _sat(tokens, owned):
    for t in tokens:
        if t in GROUPS:
            if not (set(GROUPS[t]) & owned):
                return False
        elif t not in owned:
            return False
    return True


def rows():
    """中国满足国别门槛 + 工厂交集的全部条目 [(cat, id)]。"""
    out = []
    for cat in REG:
        for n in REG[cat]:
            if sec(n) and china_buildable(cat, n):
                out.append((cat, n))
    return out


def reachable(row_list=None):
    """从初始建造厂出发，按前置链迭代到不动点，返回可达集合。"""
    owned = {START_CONYARD}
    cand = row_list if row_list is not None else rows()
    changed = True
    while changed:
        changed = False
        for _cat, n in cand:
            if n in owned:
                continue
            lists = prereq_lists(n)
            if not lists or any(_sat(l, owned) for l in lists):
                owned.add(n)
                changed = True
    return owned


def display(n):
    return sec(n).get("UINAME", "").replace("NAME:", "").strip() or n


def icon(n):
    return (sec(n).get("IMAGE") or n).upper()


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rules", default="rulesmd.ini", help="明文 rulesmd.ini 路径")
    ap.add_argument("--patch", default="../mod/my-patch.ini", help="补丁 ini 路径")
    ap.add_argument("--json", action="store_true", help="输出 JSON（给网页生成器用）")
    args = ap.parse_args()

    load(args.rules, args.patch)
    rl = rows()
    owned = reachable(rl)
    unreach = [n for _c, n in rl if n not in owned]

    if args.json:
        print(json.dumps({
            "rows": [{"cat": c, "id": n, "reachable": n in owned} for c, n in rl],
            "factories": AVAIL, "unreachable": unreach,
        }, ensure_ascii=False))
        return

    print("中国可用工厂:")
    for cat in REG:
        print(f"  {CAT_LABEL[cat]:<4} {AVAIL[cat]}")
    print(f"\n中国可造(国别门槛 + 工厂交集): {len(rl)}")
    print(f"前置链可达: {len(rl) - len(unreach)} / {len(rl)}" + (f"  不可达: {unreach}" if unreach else ""))

    by_name = collections.defaultdict(list)
    by_icon = collections.defaultdict(list)
    for cat, n in rl:
        by_name[display(n)].append(n)
        by_icon[(cat, icon(n))].append(n)
    dup_name = {k: v for k, v in by_name.items() if len(v) > 1}
    dup_icon = {k: v for k, v in by_icon.items() if len(v) > 1}
    print("\n同名条目(UIName 相同):", dup_name or "无")
    print("同图标条目(Image 相同):", dup_icon or "无")

    by_cat = collections.Counter(CAT_LABEL[c] for c, _ in rl)
    print("\n分类:", dict(by_cat))
    print("\n全部可造条目:")
    for cat, n in rl:
        mark = "" if n in owned else "  <-- 前置不可达"
        print(f"  {CAT_LABEL[cat]:<4} {n:<12} tl={tl(n):>2}  {display(n):<24} img={icon(n)}{mark}")

    print("\n关键条目抽查:")
    for n in ("ENGINEER", "SENGINEER", "YENGINEER", "DOG", "ADOG", "YDOG", "YADOG",
              "AMCV", "SMCV", "PCV", "HARV", "CMIN", "SMIN",
              "NAPOWR", "GAPOWR", "YAPOWR", "NANRCT", "NAHAND", "GAPILE", "YABRCK",
              "NAWEAP", "GAWEAP", "NAREFN", "GAREFN", "NATECH", "GATECH", "NADEPT", "GADEPT",
              "NAYARD", "GAYARD", "NARADR", "GAAIRC", "AMRADR", "NAPSIS", "CHINAAIR",
              "ORCA", "BEAG", "TANY", "JUMPJET", "APOC", "ZEP"):
        cat = next((c for c in REG if n in REG[c]), None)
        if cat is None:
            print(f"  {n:<10} 未注册")
            continue
        ok = china_buildable(cat, n)
        print(f"  {n:<10} {CAT_LABEL[cat]:<4} 可造={str(ok):<5} 门槛={china_gate(n)} 前置可达={n in owned}")


if __name__ == "__main__":
    main()
