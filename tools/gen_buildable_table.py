#!/usr/bin/env python3
"""生成可交互的可造清单网页（单文件 HTML，无外部依赖）。

判定口径与 audit_china.py 完全一致（引擎真实的 Owner 交集 + ForbiddenHouses
+ 前置链可达性），不是只看 Owner。

用法:
    python gen_buildable_table.py --rules rulesmd.ini --patch ../mod/my-patch.ini \
        --out ../docs/buildable-list.html
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit_china as A  # noqa: E402

CATEGORY_LISTS = (("INFANTRYTYPES", "步兵"), ("VEHICLETYPES", "载具"),
                  ("AIRCRAFTTYPES", "飞行器"), ("BUILDINGTYPES", "建筑"))
ORDER = {"建筑": 0, "防御": 1, "步兵": 2, "载具": 3, "飞行器": 4}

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
.note code{color:#8ec5ff}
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
<div class="note">判定口径与引擎一致：<code>CanBuild</code> 只看 <code>RequiredHouses</code> / <code>ForbiddenHouses</code> / 科技级 / 前置链，<b>不读 <code>Owner=</code></b>；<code>Owner=</code> 只用于判断「产品」与「工厂建筑」的归属有没有交集。所以「不让中国造」靠的是 <code>ForbiddenHouses=...,China</code>，而不是删 <code>Owner</code>。<br>通用基础建筑每类只留苏军版一套：特斯拉反应堆 <code>NAPOWR</code>（+ 核电站 <code>NANRCT</code>）、兵营 <code>NAHAND</code>、军工厂 <code>NAWEAP</code>、精炼厂 <code>NAREFN</code>、实验室 <code>NATECH</code>、船厂 <code>NAYARD</code>、维修厂 <code>NADEPT</code>、围墙 <code>NAWALL</code>；雷达/空军合并为一座中国专用的空军指挥部 <code>CHINAAIR</code>（雷达 + 伞兵 + 侦察机 + 造飞机）。<br>基础单位只留一个：工程师 <code>ENGINEER</code>、警犬 <code>DOG</code>、基地车 <code>AMCV</code>、矿车 <code>HARV</code>。建造厂 <code>GACNST</code> 科技级为 -1，只能靠基地车展开，不在表内。</div>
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

    A.load(args.rules, args.patch)
    rl = A.rows()
    owned = A.reachable(rl)
    china = {n for _c, n in rl if n in owned}

    def stock_ok(n, c):
        own = [x.upper() for x in A.owner(n)]
        req = A.required(n)
        forb = [x.upper() for x in A.forbidden(n)]
        if c.upper() not in own:
            return False
        if req is not None and c.upper() not in [x.upper() for x in req]:
            return False
        if c.upper() in forb:
            return False
        return 0 <= A.tl(n) <= 10

    rows = []
    for key, label in CATEGORY_LISTS:
        for n in A.REG[key]:
            sec = A.sec(n)
            if not sec or not A.owner(n):
                continue
            tlv = A.tl(n)
            if tlv < 0:
                continue
            if label == "建筑":
                bc = sec.get("BUILDCAT", "Resource")
                cat = "防御" if bc in ("Defense", "Combat") else "建筑"
            else:
                cat = label
            rows.append({
                "id": n,
                "name": sec.get("NAME", n),
                "cat": cat,
                "tl": tlv,
                "cost": sec.get("COST", ""),
                "ok": n in china,
                "stock": [c for c in A.PLAYABLE if stock_ok(n, c)],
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
