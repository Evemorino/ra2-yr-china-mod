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
    for sec in sections:
        name = sec["__name"]
        if name in ("China", "Countries", "Sides"):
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
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    # 自检：段落不得重复
    names = [l for l in lines if l.startswith("[")]
    dups = {n for n in names if names.count(n) > 1}
    print(f"段落数: {len(names)} | 重复段落: {dups or '无'}")
    print(f"Owner 追加: {owner_n} | RequiredHouses 追加: {req_n}")
    print(f"写出: {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()
