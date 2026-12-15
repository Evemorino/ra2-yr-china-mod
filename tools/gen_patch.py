#!/usr/bin/env python3
"""生成 my-patch.ini —— 尤里的复仇「中国全阵营」补丁层。

从明文 rulesmd.ini 出发，给每个带 Owner= / RequiredHouses= 的段落追加 China，
再写出新建国家所需的 [China] / [Countries] / [Sides] 三个段落。

用法:
    python gen_patch.py --rules rulesmd.ini --out ../mod/my-patch.ini

rulesmd.ini 可以用官方 extract-ini 从 ra2md.mix 导出。
"""
import argparse
import os
import re
from collections import OrderedDict

# 原版可参战国家。只有出现在这些国家的 Owner 里的段落才值得追加 China，
# 这样中性建筑、平民单位、战役专用条目不会被顺手放开。
PLAYABLE = {"Americans", "Alliance", "French", "Germans", "British",
            "Africans", "Arabs", "Confederation", "Russians", "YuriCountry"}

# 同名变体：原版为了让每个阵营的兵有各自的语音，把同一种单位拆成了好几个
# 内部 ID，再用 ForbiddenHouses 让它们互斥。中国是新国家，不在任何
# ForbiddenHouses 里，如果照常追加 Owner，就会一次拿到 3 个工程师、4 个警犬。
# 这里只给中国留一个（SENGINEER / ADOG，苏军语音，与 Side=Nod 一致）。
ALIAS_SKIP = {
    "ENGINEER",   # 盟军工程师，留给 SENGINEER
    "YENGINEER",  # 尤里工程师
    "DOG",        # 盟军警犬，留给 ADOG
    "YDOG",       # 尤里警犬
    "YADOG",      # 尤里版盟军警犬
    "AMRADR",     # 美国专属空军指挥部（Image=GAAIRC），留给 GAAIRC
    "YADEPT",     # 尤里维修厂（Image=GADEPT），留给 GADEPT
}

# 三个阵营各有一套「通用基础建筑」。中国三套全开的话侧边栏会出现
# 3 个兵营、3 个军工厂、4 个电厂，实际用不上。这里每个类别只留苏军版
# 一套（与 Side=Nod 一致），其余的不给中国 Owner。
#   发电站  留 NAPOWR（特斯拉反应堆，基础）+ NANRCT（核电站，升级版）
#   兵营    留 NAHAND
#   军工厂  留 NAWEAP
#   精炼厂  留 NAREFN
#   雷达    留 NARADR
#   实验室  留 NATECH
#   船厂    留 NAYARD
#   维修厂  留 NADEPT
DROP_GENERIC = {
    "GAPOWR", "YAPOWR",          # 盟军电厂、尤里生化反应堆
    "GAPILE", "YABRCK",          # 盟军兵营、尤里兵营
    "GAWEAP", "YAWEAP",          # 盟军军工厂、尤里军工厂
    "GAREFN", "YAREFN",          # 盟军精炼厂、尤里精炼厂
    "GAAIRC", "NAPSIS",          # 盟军空军指挥部、尤里心灵感应器
    "GATECH", "YATECH",          # 盟军实验室、尤里实验室
    "GAYARD", "YAYARD",          # 盟军船厂、尤里船厂
    "GADEPT",                    # 盟军维修厂
}

# 把「本阵营专用生产建筑」换成通用前置组。原版兵种把前置写死成本阵营的
# 兵营/军工厂（TANY 要 GAPILE、APOC 要 NAWEAP），中国只留一套建筑的话，
# 必须改成通用组，否则别的阵营的兵造不了。
# 对原版国家没有影响：它们本来就只拥有自己那一套，组内任一成员即可满足。
GENERIC_TO_GROUP = {
    "GAPILE": "BARRACKS", "NAHAND": "BARRACKS", "YABRCK": "BARRACKS",
    "GAWEAP": "FACTORY", "NAWEAP": "FACTORY", "YAWEAP": "FACTORY",
    "GAREFN": "PROC", "NAREFN": "PROC", "YAREFN": "PROC",
    "GAAIRC": "RADAR", "NARADR": "RADAR", "AMRADR": "RADAR", "NAPSIS": "RADAR",
    "GATECH": "TECH", "NATECH": "TECH", "YATECH": "TECH",
    "GAPOWR": "POWER", "NAPOWR": "POWER", "NANRCT": "POWER", "YAPOWR": "POWER",
    # 维修厂和船厂没有对应的通用组（[General] 里只有六个组），
    # 直接指向留下的那一座，否则 AMCV 和全部海军单位会造不了。
    "GADEPT": "NADEPT", "YADEPT": "NADEPT",
    "GAYARD": "NAYARD", "YAYARD": "NAYARD",
}

# 三种建造厂。原版每个阵营的建筑都把自家的建造厂写死在 Prerequisite 里
# （如 NAHAND 的 Prerequisite=POWER,NACNST），所以只有盟军建造厂的中国
# 造不了任何苏军/尤里建筑。用 Ares 的 Prerequisite.Lists 把这一项换成
# 「任一建造厂即可」。
CONYARDS = ("GACNST", "NACNST", "YACNST")


def parse(path):
    """读 INI，返回 [{段落名: 键值}]，忽略注释和空行。"""
    sections, cur = [], None
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith(";"):
                continue
            if s.startswith("["):
                m = re.match(r"\[([^\]]+)\]", s)
                if m:
                    cur = {"__name": m.group(1).strip()}
                    sections.append(cur)
                continue
            if cur is not None and "=" in s:
                k, v = s.split("=", 1)
                cur[k.strip()] = v.split(";", 1)[0].strip()
    return sections


def houses(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rules", default="rulesmd.ini", help="明文 rulesmd.ini 路径")
    ap.add_argument("--out", default="../mod/my-patch.ini", help="输出的补丁路径")
    args = ap.parse_args()

    sections = parse(args.rules)

    # OrderedDict 累加，保证同一段落只出现一次。
    # 重复段落会让后一段整体覆盖前一段，是这套改法最容易踩的坑。
    out = OrderedDict()
    out["China"] = [
        "; 新建国家：中国。Side=Nod 与 Russians/Confederation 一致（苏军阵营）",
        "UIName=Name:China",
        "Name=China",
        "Suffix=Soviet",
        "Prefix=B",
        "Color=DarkRed",
        "Multiplay=yes",
        "Side=Nod",
        "SmartAI=yes",
        "File.Flag=chinaflag.pcx",
        "File.ObserverFlag=chinaflag.pcx",
    ]
    out["Countries"] = ["14=China"]
    # [Sides] 的 Nod 一行必须带上 China，否则国家选择界面按阵营分组时找不到它
    out["Sides"] = ["Nod=Russians,Africans,Confederation,Arabs,China"]

    owner_n = req_n = 0
    conyard_n = 0
    rewrite_n = 0
    for sec in sections:
        name = sec["__name"]
        if name in ("China", "Countries", "Sides"):
            continue
        if name in ALIAS_SKIP or name in DROP_GENERIC:
            continue
        for key in ("Owner", "RequiredHouses"):
            if key not in sec:
                continue
            vals = houses(sec[key])
            if not vals or "China" in vals:
                continue
            if not (set(vals) & PLAYABLE):
                continue
            out.setdefault(name, []).append(f"{key}={','.join(vals)},China")
            if key == "Owner":
                owner_n += 1
            else:
                req_n += 1

        # 把「本阵营生产建筑」换成通用前置组。
        # 中国每个类别只留一套建筑，不改这个的话别的阵营的兵造不了。
        prereq = sec.get("Prerequisite", "")
        toks = [t.strip() for t in prereq.split(",") if t.strip()]
        new_toks = []
        for t in toks:
            nt = GENERIC_TO_GROUP.get(t.upper(), t)
            if nt not in new_toks:
                new_toks.append(nt)
        if new_toks != toks:
            out.setdefault(name, []).append("Prerequisite=" + ",".join(new_toks))
            rewrite_n += 1

        # 建造厂前置改成「任一建造厂即可」。
        # list0 仍然是 Prerequisite=（上面已改写），另外两座建造厂各生成一条备选列表；
        # Ares 的语义是「任意一条列表完全满足即可」。
        yard = next((t for t in new_toks if t.upper() in CONYARDS), None)
        if yard is None:
            continue
        alts = []
        for cy in CONYARDS:
            if cy == yard.upper():
                continue
            alts.append(",".join(cy if t.upper() == yard.upper() else t for t in new_toks))
        body = out.setdefault(name, [])
        body.append(f"Prerequisite.Lists={len(alts)}")
        for i, alt in enumerate(alts, 1):
            body.append(f"Prerequisite.List{i}={alt}")
        conyard_n += 1

    lines = [
        "; ============================================================",
        "; 尤里的复仇 · 中国全阵营  —— 补丁层",
        "; 基于零售版 rulesmd.ini（从 ra2md.mix 导出）",
        "; 只给 China 一个国家追加权限，其余 10 国保持原样",
        "; ============================================================",
        "",
    ]
    for name, body in out.items():
        lines.append(f"[{name}]")
        lines.extend(body)
        lines.append("")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))

    # 自检：段落不得重复
    names = [l for l in lines if l.startswith("[")]
    dups = {n for n in names if names.count(n) > 1}
    print(f"段落数: {len(names)} | 重复段落: {dups or '无'}")
    print(f"Owner 追加: {owner_n} | RequiredHouses 追加: {req_n}")
    print(f"前置改写为通用组: {rewrite_n} | 建造厂前置改写: {conyard_n}")
    print(f"跳过同名变体: {len(ALIAS_SKIP)} | 去重通用建筑: {len(DROP_GENERIC)}")
    print(f"写出: {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()
