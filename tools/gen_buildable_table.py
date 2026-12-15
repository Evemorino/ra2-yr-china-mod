#!/usr/bin/env python3
"""生成可交互的可造清单网页（单文件 HTML，无外部依赖）。

用法:
    python gen_buildable_table.py --rules rulesmd.ini --patch ../mod/my-patch.ini \
        --out ../docs/buildable-list.html
"""
import argparse
import json
import os
import re

PLAYABLE = ["Americans", "Alliance", "French", "Germans", "British",
            "Africans", "Arabs", "Confederation", "Russians", "YuriCountry"]

CATEGORY_LISTS = (("InfantryTypes", "步兵"), ("VehicleTypes", "载具"),
                  ("AircraftTypes", "飞行器"), ("BuildingTypes", "建筑"))

ORDER = {"建筑": 0, "防御": 1, "步兵": 2, "载具": 3, "飞行器": 4}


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
                    cur = {"__n": m.group(1).strip()}
                    secs.append(cur)
                continue
            if cur is not None and "=" in s:
                k, v = s.split("=", 1)
                cur[k.strip()] = v.split(";", 1)[0].strip()
    return secs


def H(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


HTML = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>尤里的复仇 · 中国可造清单</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#14161a;color:#e6e8eb;font:14px/1.6 "Microsoft YaHei",system-ui,sans-serif}
header{padding:22px 28px 14px;border-bottom:1px solid #262a31}
h1{margin:0 0 6px;font-size:20px;font-weight:600}
.sub{color:#8b93a1;font-size:13px}
.stats{display:flex;gap:26px;padding:14px 28px;flex-wrap:wrap;border-bottom:1px solid #262a31}
.stat b{display:block;font-size:22px;color:#ff6b57}
.stat span{color:#8b93a1;font-size:12px}
.toolbar{display:flex;gap:10px;padding:12px 28px;flex-wrap:wrap;align-items:center}
.toolbar input{background:#1c1f25;border:1px solid #2e333c;color:#e6e8eb;padding:7px 11px;border-radius:6px;width:230px;outline:none}
.toolbar input:focus{border-color:#4a90e2}
button{background:#1c1f25;border:1px solid #2e333c;color:#c7ccd4;padding:7px 13px;border-radius:6px;cursor:pointer;font-size:13px}
button:hover{border-color:#4a5563;color:#fff}
button.on{background:#2d3a4d;border-color:#4a90e2;color:#8ec5ff}
table{width:100%;border-collapse:collapse;font-size:13px}
th{position:sticky;top:0;background:#1a1d23;text-align:left;padding:9px 12px;color:#8b93a1;font-weight:500;border-bottom:1px solid #2e333c;z-index:2}
td{padding:8px 12px;border-bottom:1px solid #21242a;vertical-align:top}
tr:hover td{background:#1a1e24}
.id{font-family:Consolas,monospace;color:#9aa4b2}
.tag{display:inline-block;padding:1px 7px;border-radius:4px;font-size:11px}
.ok{background:#1e3a2b;color:#6ee7a0}
.no{background:#3a1e1e;color:#ff8a80}
.cat{color:#c7ccd4}
.stock{color:#7f8896;font-size:12px}
.wrap{padding:0 28px 40px}
.note{margin:16px 28px;padding:12px 16px;background:#1c1f25;border-left:3px solid #4a90e2;border-radius:4px;color:#a8b0bd;font-size:13px}
</style></head><body>
<header>
<h1>尤里的复仇 · 中国全阵营 —— 可造清单</h1>
<div class="sub">基于零售版 rulesmd.ini，China 为国家 14；仅中国获得全阵营权限，其余 10 国原样不动</div>
</header>
<div class="stats" id="stats"></div>
<div class="toolbar">
<input id="q" placeholder="搜索 ID 或名称…">
<button data-f="all" class="on">全部</button>
<button data-f="ok">仅中国可造</button>
<button data-f="no">中国不可造</button>
<button data-f="solo">中国独有</button>
</div>
<div class="wrap">
<table><thead><tr>
<th style="width:150px">ID</th><th style="width:190px">名称</th><th style="width:80px">分类</th>
<th style="width:60px">科技级</th><th style="width:70px">造价</th><th style="width:90px">中国</th><th>原版可造国家</th>
</tr></thead><tbody id="tb"></tbody></table>
</div>
<div class="note">说明：科技级 -1 的条目（如各阵营建造厂 GACNST / NACNST / YACNST）不在表内——它们只能靠基地车展开获得，不能直接建造。中国开局拿到的是盟军基地车 AMCV，展开成盟军建造厂后即可建造表内全部条目。<br>通用基础建筑已按类别去重：只留苏军版一套（特斯拉反应堆、核电站、苏军兵营、苏军军工厂、苏军精炼厂、苏军雷达、苏军实验室、苏军船厂、苏军维修厂），兵种前置已改为通用组（<code>BARRACKS</code> / <code>FACTORY</code> / <code>TECH</code> 等），所以一套建筑就能生产三国的兵。<br>同名变体已剔除：工程师只留 <code>SENGINEER</code>、警犬只留 <code>ADOG</code>。</div>
<script>
const ROWS = __DATA__;
const tb = document.getElementById('tb');
const stats = document.getElementById('stats');
function render(f, q){
  const kw = (q||'').trim().toLowerCase();
  let shown = 0, okCount = 0;
  const html = ROWS.filter(r=>{
    if(f==='ok' && !r.ok) return false;
    if(f==='no' && r.ok) return false;
    if(f==='solo' && !(r.ok && r.stock.length===0)) return false;
    if(kw && !(r.id.toLowerCase().includes(kw) || r.name.toLowerCase().includes(kw))) return false;
    return true;
  }).map(r=>{
    shown++;
    if(r.ok) okCount++;
    const st = r.ok ? '<span class="tag ok">可造</span>' : '<span class="tag no">不可造</span>';
    const stock = r.stock.length ? r.stock.join(' / ') : '<span style="color:#6ee7a0">原版无人可造</span>';
    return `<tr><td class="id">${r.id}</td><td>${r.name}</td><td class="cat">${r.cat}</td>
      <td>${r.tl}</td><td>${r.cost}</td><td>${st}</td><td class="stock">${stock}</td></tr>`;
  }).join('');
  tb.innerHTML = html || '<tr><td colspan="7" style="color:#8b93a1;padding:24px">没有匹配的条目</td></tr>';
  stats.innerHTML = `<div class="stat"><b>${shown}</b><span>当前显示</span></div>
    <div class="stat"><b>${okCount}</b><span>当前中国可造</span></div>
    <div class="stat"><b>${ROWS.filter(r=>r.ok).length}</b><span>中国可造总计</span></div>
    <div class="stat"><b>${ROWS.filter(r=>r.ok&&r.stock.length===0).length}</b><span>中国独有</span></div>`;
}
let f='all';
document.querySelectorAll('button[data-f]').forEach(b=>b.onclick=()=>{
  document.querySelectorAll('button[data-f]').forEach(x=>x.classList.remove('on'));
  b.classList.add('on'); f=b.dataset.f; render(f, document.getElementById('q').value);
});
document.getElementById('q').oninput = e => render(f, e.target.value);
render('all','');
</script></body></html>"""


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rules", default="rulesmd.ini", help="明文 rulesmd.ini 路径")
    ap.add_argument("--patch", default="../mod/my-patch.ini", help="补丁 ini 路径")
    ap.add_argument("--out", default="../docs/buildable-list.html", help="输出 HTML 路径")
    args = ap.parse_args()

    base = parse(args.rules)
    patch = {s["__n"]: s for s in parse(args.patch)}
    byname = {s["__n"]: s for s in base}

    # 类型注册表：分类 -> [id...]
    lists = {}
    for key, label in CATEGORY_LISTS:
        ids = []
        for s in base:
            if s["__n"] != key:
                continue
            for k, v in s.items():
                if k != "__n":
                    ids.append(v.upper())
        lists[label] = ids

    def owner_of(n):
        return H(patch.get(n, {}).get("Owner", byname[n].get("Owner", "")))

    def req_of(n):
        return H(patch.get(n, {}).get("RequiredHouses", byname[n].get("RequiredHouses", "")))

    def forb_of(n):
        return H(byname[n].get("ForbiddenHouses", ""))

    def china_ok(n):
        own, req, forb = owner_of(n), req_of(n), forb_of(n)
        if "China" in forb:
            return False
        if own and "China" not in own:
            return False
        if req and "China" not in req:
            return False
        return True

    def stock_ok(n, c):
        own, req, forb = owner_of(n), req_of(n), forb_of(n)
        return c in own and (not req or c in req) and c not in forb

    rows = []
    for label, ids in lists.items():
        for n in ids:
            sec = byname.get(n)
            if not sec:
                continue
            try:
                tl = int(sec.get("TechLevel", "-1"))
            except ValueError:
                tl = -1
            if tl < 0 or not owner_of(n):
                continue
            if label == "建筑":
                bc = sec.get("BuildCat", "Resource")
                cat = "防御" if bc in ("Defense", "Combat") else "建筑"
            else:
                cat = label
            rows.append({
                "id": n,
                "name": sec.get("Name", n),
                "cat": cat,
                "tl": tl,
                "cost": sec.get("Cost", ""),
                # TechLevel 超过 10 的条目（如 LUNR）正常对局里到不了，按不可造算
                "ok": china_ok(n) and tl <= 10,
                "stock": [c for c in PLAYABLE if stock_ok(n, c)],
            })

    rows.sort(key=lambda r: (ORDER.get(r["cat"], 9), not r["ok"], int(r["tl"]), r["id"]))

    ok_n = sum(1 for r in rows if r["ok"])
    print(f"总条目: {len(rows)} | 中国可造: {ok_n} | 不可造: {len(rows) - ok_n}")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(HTML.replace("__DATA__", json.dumps(rows, ensure_ascii=False)))
    print(f"写出: {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()
