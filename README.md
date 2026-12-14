# 尤里的复仇 · 中国全阵营

在《命令与征服：尤里的复仇》里**新建一个中国阵营**，只给中国解锁全部 10 个阵营的特色兵种与特色建筑，其他国家的平衡一字不改。

规则以「薄补丁」形式叠加在原版之上，不修改、不替换任何游戏原文件。

```
中国可造 127 项  ←  原版最多 80 项（法国/德国/英国）
```

| 国家 | 可造条目 |
|---|---|
| 美国 | 79 |
| 法国 / 德国 / 英国 | 80 |
| 苏俄 / 利比亚 / 伊拉克 / 古巴 | 78 |
| 尤里 | 73 |
| **中国** | **127** |

127 就是原版 10 国可造集合的并集——一个不落。

分类：建筑 30 / 防御 23 / 步兵 31 / 载具 41 / 飞行器 2。谭雅、火箭飞行兵、英国狙击手、磁暴步兵、天启坦克、光棱坦克、基洛夫空艇、尤里改、心灵控制器、基因突变器全在里面。

---

## 一、它是怎么做到的

### 1. 薄补丁，不动原文件

```
mod/
  mod.ini          [Files] Rules=my-root.ini
  my-root.ini      [#include] 0=rulesmd.ini  1=my-patch.ini
  my-patch.ini     225 个段落，全部改动都在这里
  strings.ini      国家中文名
  chinaflag.pcx    国旗
```

引擎按 `rulesmd.ini` → `my-patch.ini` 的顺序读，后读覆盖先读、逐键合并。原版 `ra2md.mix` 里的规则文件一个字节都没碰，所以随时可以关掉 mod 回到纯净版。

### 2. 新建国家的四个必要段落

```ini
[China]
UIName=Name:China
Name=China
Suffix=Soviet
Prefix=B
Color=DarkRed
Multiplay=yes
Side=Nod
SmartAI=yes
File.Flag=chinaflag.pcx

[Countries]
14=China            ; 0-13 是原版占用的索引

[Sides]
Nod=Russians,Africans,Confederation,Arabs,China    ; 不加这行，国家选择界面分组里找不到它
```

外加 `strings.ini` 的 `NAME:China=中国` 提供显示名。

`Side=` 的合法取值是原版内部的阵营名，不是 `Allied`/`Soviet`：

| 玩家看到的 | 实际值 | 成员国 |
|---|---|---|
| 盟军 | `GDI` | 美/韩/法/德/英 |
| 苏军 | `Nod` | 俄/利比亚/伊拉克/古巴 |
| 尤里 | `ThirdSide` | 尤里 |

中国用 `Side=Nod`，所以排进苏军组。

### 3. 权限靠追加 Owner

每个可建造条目都有 `Owner=` 白名单。补丁只做一件事：在所有原本属于「可参战国家」的 `Owner=` 末尾追加 `,China`。

```ini
[E1]
Owner=British,French,Germans,Americans,Alliance,China
```

中性建筑、平民单位、战役专用条目不会被顺手放开——生成脚本只处理 Owner 里出现过原版 10 国的段落。共 222 条 `Owner` + 13 条 `RequiredHouses`（英国狙击手、法国巨炮这类国家专属条目走的是 `RequiredHouses`）。

### 4. 为什么一个国家能解锁三个阵营

这是整个方案能成立的关键：原版的通用前置组是「**任一成员即可**」：

```ini
[General]
PrerequisitePower=GAPOWR,NAPOWR,NANRCT,YAPOWR
PrerequisiteFactory=GAWEAP,NAWEAP,YAWEAP
PrerequisiteBarracks=NAHAND,GAPILE,YABRCK
PrerequisiteRadar=GAAIRC,NARADR,AMRADR,NAPSIS
PrerequisiteTech=GATECH,NATECH,YATECH
PrerequisiteProc=GAREFN,NAREFN,YAREFN
```

所以中国造**一座盟军电厂**，苏军建筑和尤里建筑的「需要电厂」也同时满足了。不需要造两套、三套基础设施。

---

## 二、安装

### 方式 A：平台内启用

1. 把 `mod/` 整个目录复制到 `%LOCALAPPDATA%\VERA20k\Mods\` 下，重命名为 `yr-china`
2. 启动 VERA20K → 单人游戏 → **Mods** → 勾选 **尤里的复仇·中国全阵营**
3. 主菜单 → 遭遇战 → 国家下拉框选 **中国**

### 方式 B：命令行

```bat
vera20k.exe --mod "yr-china"
```

或用仓库里的 `launch-yr-china.bat`（放在 `Mods\` 目录下，会自动找上一级的 `vera20k.exe`）。

### ⚠️ mod 目录里不要放任何非游戏文件

VERA20K 会把 mod 目录里**所有文件**算进 `rules_digest`。多放一个 README、一张截图，摘要就变，联机时会被判定为「版本不一致」而拒绝开局。所以文档和脚本都在仓库里，不在 `mod/` 里。

---

## 三、中国怎么开局

开局自动获得一辆**盟军基地车（AMCV）**，展开成盟军建造厂。

引擎按 `[General] BaseUnit=AMCV,SMCV,PCV` 的顺序，取第一个「该国拥有权限」的基地车。中国三种都有，于是命中列表第一个 AMCV。

想要苏军 / 尤里基地车也能自己造（科技级 10）：

| 基地车 | 前置 | 展开成 |
|---|---|---|
| AMCV | GAWEAP + GADEPT | 盟军建造厂 GACNST |
| SMCV | NAWEAP + NADEPT | 苏军建造厂 NACNST |
| PCV | YAWEAP + YAGRND | 尤里建造厂 YACNST |

三座建造厂可以同时存在。

---

## 四、仓库结构

```
ra2-yr-china-mod/
├── mod/                        ← 拷进 Mods\ 的就是这个目录
│   ├── mod.ini
│   ├── my-root.ini
│   ├── my-patch.ini            225 段落，自动生成
│   ├── strings.ini
│   └── chinaflag.pcx
├── tools/
│   ├── gen_patch.py            从 rulesmd.ini 生成 my-patch.ini
│   ├── count_buildable.py      统计各国可造数量 + 关键条目抽查
│   └── gen_buildable_table.py  生成可交互清单网页
├── docs/
│   └── buildable-list.html     127 条可造清单，可搜索/筛选
├── launch-yr-china.bat
└── README.md
```

`docs/buildable-list.html` 是单文件网页，直接双击打开即可，不需要服务器。支持按 ID/名称搜索、按「仅中国可造 / 中国不可造 / 中国独有」筛选。

---

## 五、工具脚本

三个脚本都只依赖 Python 3 标准库。参数化过了，默认值指向相对路径。

### 前置：导出明文规则

脚本需要一份明文的 `rulesmd.ini`。零售版里它是加密在 `ra2md.mix` 里的，用 VERA20K 官方自带的 `extract-ini` 导出：

```bash
extract-ini --game-dir "C:\Program Files (x86)\Steam\steamapps\common\Command & Conquer Red Alert II" --out ini/
```

导出后 `ini/rulesmd.ini` 约 743 KB。

### 生成补丁

```bash
python tools/gen_patch.py --rules ini/rulesmd.ini --out mod/my-patch.ini
```

输出：

```
段落数: 225 | 重复段落: 无
Owner 追加: 222 | RequiredHouses 追加: 13
```

脚本末尾有段落去重自检。**这是这套改法最容易踩的坑**：同一个段落写两次，后一段会整体覆盖前一段，前面的 `Owner=` 就白加了。

### 统计

```bash
python tools/count_buildable.py --rules ini/rulesmd.ini --patch mod/my-patch.ini
```

打印各国可造数量对比，并抽查谭雅、飞行兵、天启等关键条目。

### 生成清单网页

```bash
python tools/gen_buildable_table.py --rules ini/rulesmd.ini --patch mod/my-patch.ini \
    --out docs/buildable-list.html
```

---

## 六、验证

用引擎自带的无界面自检命令：

```bash
vera20k.exe --probe --mod yr-china
```

输出（节选）：

```json
{
  "rules_digest": "bf580d1ed4cf9ddc96dc8eefc10c1db589c667b140140cc70f5997ce00dc21fe",
  "countries": [
    {"index": 14, "name": "China", "label": "中国", "side": 1, "selectable": true}
  ],
  "start_probe": true,
  "art_check": true
}
```

- `index: 14` — 国家索引，0-13 是原版
- `side: 1` — `Nod`，即苏军组
- `label: 中国` — `strings.ini` 生效
- `selectable: true` — 国家选择界面可选
- 无报错

---

## 七、已知限制

1. **没有专属美术资源**。中国用的全是原版素材，只是把各国条目开了权限。想要真正的「中国专属兵种」需要自制 SHP/VXL 模型和图标，那是另一个量级的工作。
2. **建造列表很长**。三个阵营的建筑全开，侧边栏会出现 3 个兵营、3 个电厂、3 个重工、3 个船厂。这是「全阵营」的必然结果，不是 bug。
3. **AI 不会用中国**。遭遇战里 AI 仍是原版 10 国。
4. **联机需双方装完全相同的 mod**。`rules_digest` 必须逐字节一致，所以别改 `mod/` 里的任何文件。
5. **国旗尺寸 47×23**，取自「共和国之辉」mod 的原生素材。若显示位置有偏移，替换 `chinaflag.pcx`（8 位 PCX）即可，不用改 ini。

---

## 八、许可与素材归属

- `tools/`、`mod/*.ini`、`docs/` 下的自制内容：MIT
- `mod/chinaflag.pcx`：来自民间 mod「共和国之辉」，版权归原作者，此处仅作兼容性引用。介意的话删掉它并把 `[China]` 里的 `File.Flag=` / `File.ObserverFlag=` 两行去掉，游戏会回退到默认图标。
- 游戏本体、`rulesmd.ini`、所有 `.shp`/`.vxl`/`.hva`/`.mix` 资源版权归 EA / Westwood 所有，**本仓库不包含也不分发任何游戏原文件**。

本项目仅供单机娱乐与 mod 技术研究。
