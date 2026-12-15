#!/usr/bin/env python3
"""生成 my-patch.ini —— 尤里的复仇「中国全阵营」补丁层。

从明文 rulesmd.ini 出发：
  * 新建国家 China（[China] / [Countries] / [Sides]）；
  * 想给中国的条目：在 Owner= / RequiredHouses= 里追加 China；
  * 不想给中国的条目：在 ForbiddenHouses= 里追加 China；
  * 通用基础建筑只留苏军一套，兵种前置改写成通用前置组；
  * 中国单独一座「空军指挥部」CHINAAIR（雷达 + 伞兵 + 侦察机 + 造飞机）。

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

# ---------------------------------------------------------------------------
# 关键：引擎判定「某国能不能造」的真实规则（VERA20K 与原版 YR 一致）
#   CanBuild 只看 TechLevel / RequiredHouses / ForbiddenHouses / 前置链，
#   完全不读 Owner=；Owner= 只在 FindFactory 里用来判断
#   「产品 Owner」与「生产它的工厂建筑 Owner」有没有交集。
# 所以：
#   想给中国  → 把 China 加进 Owner=（有 RequiredHouses 的一并加）即可；
#   不想给中国 → 光「不加 Owner」没用（工厂建筑 Owner 里本来就有苏/盟/尤的国家，
#                交集仍然非空），必须把 China 加进 ForbiddenHouses= 才挡得住。
# ---------------------------------------------------------------------------
FORBID_CHINA = {
    # ---- 同名变体：同一种单位被原版拆成多份（不同语音/不同阵营），只留一个 ----
    "SENGINEER",  # 苏军工程师，留 ENGINEER
    "YENGINEER",  # 尤里工程师
    "ADOG",       # 盟军警犬，留 DOG
    "YDOG",       # 尤里警犬
    "YADOG",      # 尤里版盟军警犬
    "SMCV",       # 苏军基地车，留 AMCV（与中国的盟军建造厂 GACNST 对应）
    "PCV",        # 尤里基地车
    "CMIN",       # 盟军超时空矿车，留 HARV
    "SMIN",       # 尤里奴隶矿车（YAREFN 的车辆形态），留 HARV

    # ---- 通用基础建筑：每类只留苏军版一套（与 Side=Nod 一致） ----
    "GAPOWR", "YAPOWR",   # 电厂：留 NAPOWR + NANRCT（核电站）
    "GAPILE", "YABRCK",   # 兵营：留 NAHAND
    "GAWEAP", "YAWEAP",   # 军工厂：留 NAWEAP
    "GAREFN", "YAREFN",   # 精炼厂：留 NAREFN
    "GATECH", "YATECH",   # 实验室：留 NATECH
    "GADEPT", "YADEPT",   # 维修厂：留 NADEPT
    "GAYARD", "YAYARD",   # 船厂：留 NAYARD
    "GAWALL",             # 盟军围墙：留 NAWALL（GAFWLL 是尤里力场墙，功能不同保留）

    # ---- 雷达 / 空军：原版四个雷达建筑（含空军指挥部）全禁，改用 CHINAAIR 一座 ----
    "GAAIRC",   # 盟军空军指挥部（无伞兵）
    "AMRADR",   # 美军空军指挥部（伞兵，仅美国）
    "NARADR",   # 苏军雷达
    "NAPSIS",   # 尤里心灵探测器
}

# 中国专用的空军指挥部：克隆自 AMRADR，但 Owner 只给中国，
# 同时挂上伞兵（美国版）与侦察机（苏军雷达）两个支援技能。
CHINA_AIR = "CHINAAIR"
CHINA_AIR_TEMPLATE = "AMRADR"
CHINA_AIR_OVERRIDES = OrderedDict([
    ("UIName", "Name:GAAIRC"),                    # 沿用空军指挥部的图标文字
    ("Name", "China Airforce Command Headquarters"),
    ("Image", "GAAIRC"),                          # 美术/图标用 GAAIRC
    ("Owner", "China"),
    ("RequiredHouses", "China"),
    ("AIBasePlanningSide", "1"),                  # 与 Side=Nod 一致
    ("SuperWeapon", "AmericanParaDropSpecial"),   # 伞兵
    ("SuperWeapon2", "SpyPlaneSpecial"),          # 侦察机
])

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

# 会去 CHINAAIR 降落的机型：Dock= 必须带上 CHINAAIR，否则飞机没法停靠补给。
DOCK_AIRCRAFT = ("ORCA", "BEAG")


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


def rewrite_lines(sec):
    """返回 (Prerequisite 改写行列表, 是否改写, 是否带建造厂备选)。"""
    prereq = sec.get("Prerequisite", "")
    toks = [t.strip() for t in prereq.split(",") if t.strip()]
    new_toks = []
    for t in toks:
        nt = GENERIC_TO_GROUP.get(t.upper(), t)
        if nt not in new_toks:
            new_toks.append(nt)
    lines = []
    if new_toks != toks:
        lines.append("Prerequisite=" + ",".join(new_toks))
    yard = next((t for t in new_toks if t.upper() in CONYARDS), None)
    if yard is None:
        return lines, new_toks != toks, False
    alts = []
    for cy in CONYARDS:
        if cy == yard.upper():
            continue
        alts.append(",".join(cy if t.upper() == yard.upper() else t for t in new_toks))
    lines.append(f"Prerequisite.Lists={len(alts)}")
    for i, alt in enumerate(alts, 1):
        lines.append(f"Prerequisite.List{i}={alt}")
    return lines, new_toks != toks, True


def build_china_air(sections):
    """克隆 AMRADR 得到中国的空军指挥部段落（键值按原段落顺序，前置留空待改写）。"""
    tpl = next((s for s in sections if s["__name"] == CHINA_AIR_TEMPLATE), None)
    if tpl is None:
        raise SystemExit(f"rulesmd.ini 里找不到模板段落 [{CHINA_AIR_TEMPLATE}]")
    body = OrderedDict()
    for k, v in CHINA_AIR_OVERRIDES.items():
        if k in tpl:
            body[k] = v
    for k, v in tpl.items():
        if k == "__name" or k in body:
            continue
        if k in ("ForbiddenHouses", "SuperWeapon2", "Prerequisite"):
            continue
        body[k] = v
    body["Prerequisite"] = tpl.get("Prerequisite", "")
    return body


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rules", default="rulesmd.ini", help="明文 rulesmd.ini 路径")
    ap.add_argument("--out", default="../mod/my-patch.ini", help="输出的补丁路径")
    args = ap.parse_args()

    sections = parse(args.rules)
    base_names = {s["__name"] for s in sections}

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

    # 中国专用空军指挥部：整段克隆，前置照常改写
    air = build_china_air(sections)
    out[CHINA_AIR] = [f"{k}={v}" for k, v in air.items() if k != "Prerequisite"]
    sections.append({"__name": CHINA_AIR, **air})

    # 新建筑要进 [BuildingTypes] 注册表（原表 1..406，接着排 407）
    bt = next((s for s in sections if s["__name"] == "BuildingTypes"), None)
    next_idx = 1
    if bt:
        for k in bt:
            if k.isdigit():
                next_idx = max(next_idx, int(k) + 1)
    out["BuildingTypes"] = [f"{next_idx}={CHINA_AIR}"]

    # 通用前置组 RADAR 要把 CHINAAIR 算进去，否则「Prerequisite=RADAR」的
    # 建筑/飞机对中国全部失效（中国造不了原版那四个雷达建筑）
    out["General"] = [
        "PrerequisiteRadar=GAAIRC,NARADR,AMRADR,NAPSIS," + CHINA_AIR,
    ]

    owner_n = req_n = forbid_n = 0
    conyard_n = 0
    rewrite_n = 0
    for sec in sections:
        name = sec["__name"]
        if name in ("China", "Countries", "Sides", "General", "BuildingTypes"):
            continue

        # 禁止中国建造：把 China 写进 ForbiddenHouses（唯一可靠的闸门）
        if name in FORBID_CHINA:
            vals = houses(sec.get("ForbiddenHouses", ""))
            if "China" not in vals:
                vals.append("China")
                out.setdefault(name, []).append("ForbiddenHouses=" + ",".join(vals))
                forbid_n += 1
            continue

        # 允许中国建造：Owner / RequiredHouses 追加 China
        for key in ("Owner", "RequiredHouses"):
            if key not in sec:
                continue
            vals = houses(sec[key])
            if not vals or "China" in vals:
                continue
            if not (set(vals) & PLAYABLE) and name != CHINA_AIR:
                continue
            out.setdefault(name, []).append(f"{key}={','.join(vals)},China")
            if key == "Owner":
                owner_n += 1
            else:
                req_n += 1

        # 前置改写：本阵营生产建筑 → 通用前置组；建造厂 → 任一建造厂
        lines, rewrote, has_yard = rewrite_lines(sec)
        if lines:
            out.setdefault(name, []).extend(lines)
        if rewrote:
            rewrite_n += 1
        if has_yard:
            conyard_n += 1

    # 飞机停靠点：ORCA / BEAG 的 Dock= 加上 CHINAAIR
    for ac in DOCK_AIRCRAFT:
        if ac not in base_names:
            continue
        tpl = next(s for s in sections if s["__name"] == ac)
        docks = houses(tpl.get("Dock", ""))
        if CHINA_AIR not in docks:
            docks.append(CHINA_AIR)
            out.setdefault(ac, []).append("Dock=" + ",".join(docks))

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
    print(f"Owner 追加: {owner_n} | RequiredHouses 追加: {req_n} | ForbiddenHouses 追加: {forbid_n}")
    print(f"前置改写为通用组: {rewrite_n} | 建造厂前置改写: {conyard_n}")
    print(f"新建段落: [{CHINA_AIR}]（模板 {CHINA_AIR_TEMPLATE}）| 注册索引: {next_idx}")
    print(f"写出: {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()
