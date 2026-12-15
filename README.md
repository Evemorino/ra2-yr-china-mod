# 尤里的复仇 · 中国全阵营

在《命令与征服：尤里的复仇》里**新建一个中国阵营**，只给中国解锁全部 10 个阵营的特色兵种与特色建筑，其他国家的平衡一字不改。

规则以「薄补丁」形式叠加在原版之上，不修改、不替换任何游戏原文件。

```
中国可造 99 项  ←  原版最多 79 项（法国 / 德国 / 英国）
```

| 国家 | 可造条目 |
|---|---|
| 美国 | 78 |
| 韩国 | 78 |
| 法国 / 德国 / 英国 | 79 |
| 苏俄 / 利比亚 / 伊拉克 / 古巴 | 76 |
| 尤里 | 72 |
| **中国** | **99** |

99 = 原版 10 国可造集合的并集，再按类别去掉重复的通用基础建筑与同名变体（见第 5、6 节）。

分类：建筑 13 / 防御 22 / 步兵 25 / 载具 37 / 飞行器 2。谭雅、火箭飞行兵、英国狙击手、磁暴步兵、天启坦克、光棱坦克、基洛夫空艇、尤里改、心灵控制器、基因突变器全在里面。

> 统计口径：与引擎判定一致（见第 3 节）。`TechLevel=-1` 的建造厂只能靠基地车展开；`TechLevel>10` 的条目（如 `LUNR` 月球兵）到不了，不计入。

---

## 一、它是怎么做到的

### 1. 薄补丁，不动原文件

```
mod/
  mod.ini          [Files] Rules=my-root.ini
  my-root.ini      [#include] 0=rulesmd.ini  1=my-patch.ini
  my-patch.ini     228 个段落，全部改动都在这里
  strings.ini      国家中文名
  chinaflag.pcx    国旗
```

引擎按 `rulesmd.ini` → `my-patch.ini` 的顺序读，后读覆盖先读、逐键合并。原版 `ra2md.mix` 里的规则文件一个字节都没碰，所以随时可以关掉 mod 回到纯净版。

### 2. 新建国家的必要段落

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
File.ObserverFlag=chinaflag.pcx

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

### 3. 权限怎么开、怎么关（这一节是踩过坑之后的结论）

引擎（VERA20K 与原版 YR 一致）判断「某国能不能造某条目」的真实规则是：

* **`CanBuild` 只看 `TechLevel` / `RequiredHouses` / `ForbiddenHouses` / 前置链，完全不读 `Owner=`**；
* **`Owner=` 只在 `FindFactory` 里用一次**：判断「产品 `Owner`」与「生产它的工厂建筑 `Owner`」有没有交集；
* 侧边栏列出某个图标，需要 `FindFactory` 成立 **且** `CanBuild` 不拒绝。

由此得到两条结论：

| 目的 | 做法 | 为什么 |
|---|---|---|
| 让中国能造 | 在 `Owner=` 末尾追加 `,China`（有 `RequiredHouses=` 的一并追加） | 中国才和工厂建筑有共同归属；`RequiredHouses=` 不含中国会被 `CanBuild` 拒绝 |
| 不让中国造 | **在 `ForbiddenHouses=` 末尾追加 `,China`** | 光「不加 `Owner`」没用：工厂建筑 `Owner` 里本来就有苏/盟/尤的国家，交集仍然非空，`CanBuild` 又不看 `Owner`，图标照样出现 |

```ini
[E1]                       ; 盟军大兵：中国要能造 → 加 Owner
Owner=British,French,Germans,Americans,Alliance,China

[GAPOWR]                   ; 盟军电厂：中国不要 → 加 ForbiddenHouses
ForbiddenHouses=China

[SENGINEER]                ; 苏军工程师：中国不要（留 ENGINEER）
ForbiddenHouses=British,French,Germans,Americans,Alliance,YuriCountry,China
```

中性建筑、平民单位、战役专用条目不会被顺手放开——生成脚本只处理 `Owner` 里出现过原版 10 国的段落。共 194 条 `Owner`、10 条 `RequiredHouses`、28 条 `ForbiddenHouses`。

### 4. 建造厂前置要改成「任一建造厂即可」

原版每个阵营的建筑都把**自家建造厂写死在 `Prerequisite=` 里**：

```ini
[NAHAND]   ; 苏军兵营
Prerequisite=POWER,NACNST

[NATECH]   ; 苏军作战实验室
Prerequisite=NAWEAP,RADAR,NACNST

[NANRCT]   ; 核电站
Prerequisite=NATECH,NACNST
```

中国开局只有盟军建造厂 `GACNST`，而 `NACNST` / `YACNST` 是 `TechLevel=-1`、只能靠基地车展开的，于是所有苏军和尤里建筑都被卡死——连带基洛夫、天启、恐怖机器人、疯狂伊万、磁暴步兵、核电站、以及全部苏军/尤里防御设施全都造不了。

补丁用 Ares 的 `Prerequisite.Lists` 把这一项换成「三座建造厂任意一座即可」：

```ini
[NAHAND]
Owner=...,China
Prerequisite=POWER,GACNST
Prerequisite.Lists=2
Prerequisite.List1=POWER,NACNST
Prerequisite.List2=POWER,YACNST
```

语义是「任意一条列表完全满足即可」：list0 仍是原来的 `Prerequisite=`，List1 / List2 是另外两座建造厂各生成的备选。共改写 33 个带建造厂前置的段落。

对原版国家零影响：它们本来就拥有自家建造厂，list0 直接满足。

### 5. 同名变体 / 基础单位只留一个

原版为了让每个阵营的同一种单位说各自的语音，把它拆成了好几个内部 ID，再用 `ForbiddenHouses` 让它们互斥。中国是新国家，不在任何一条排除名单里，于是全部放开——之前一开局侧边栏会出现 3 个工程师、2 个警犬、3 辆基地车、3 辆矿车。

现在每类只留一个（与 `Side=Nod` 一致）：

| 类别 | 保留 | 禁止中国造（加 `ForbiddenHouses`） |
|---|---|---|
| 工程师 | `ENGINEER` | `SENGINEER`、`YENGINEER` |
| 警犬 | `DOG` | `ADOG`、`YDOG`、`YADOG` |
| 基地车 | `AMCV`（展开成 `GACNST`） | `SMCV`、`PCV` |
| 矿车 | `HARV`（停靠 `NAREFN`） | `CMIN`、`SMIN` |

其余基础兵种（美国大兵 `E1` / 动员兵 `E2` / 尤里新兵 `INIT`、灰熊 `MTNK` / 犀牛 `HTNK` / 狂风 `LTNK` 等）本来就是不同阵营的不同单位，全部保留——那正是「全阵营」的意义。

### 6. 通用基础建筑只留一套

三个阵营各有一套通用基础建筑（电厂、兵营、军工厂、精炼厂、雷达、实验室、船厂、维修厂、围墙）。现在每类只给中国留苏军版一套，其余全部写进 `ForbiddenHouses`：

| 类别 | 保留 | 禁止中国造 |
|---|---|---|
| 发电站 | `NAPOWR`（特斯拉反应堆）+ `NANRCT`（核电站） | `GAPOWR`、`YAPOWR` |
| 兵营 | `NAHAND` | `GAPILE`、`YABRCK` |
| 军工厂 | `NAWEAP` | `GAWEAP`、`YAWEAP` |
| 精炼厂 | `NAREFN` | `GAREFN`、`YAREFN` |
| 实验室 | `NATECH` | `GATECH`、`YATECH` |
| 船厂 | `NAYARD` | `GAYARD`、`YAYARD` |
| 维修厂 | `NADEPT` | `GADEPT`、`YADEPT` |
| 围墙 | `NAWALL` | `GAWALL`（`GAFWLL` 力场墙功能不同，保留） |
| 雷达 / 空军 | **`CHINAAIR`（中国专用，见下）** | `GAAIRC`、`AMRADR`、`NARADR`、`NAPSIS` |

只留一套的前提是兵种前置也要改：原版兵种把前置写死成本阵营的生产建筑（`TANY` 要 `GAPILE`、`APOC` 要 `NAWEAP`、`ZEP` 要 `NATECH`）。补丁把它们换成 `[General]` 的通用组：

```ini
[TANY]   Prerequisite=BARRACKS,TECH       ; 原 GAPILE,GATECH
[APOC]   Prerequisite=FACTORY,TECH        ; 原 NAWEAP,NATECH
[ZEP]    Prerequisite=FACTORY,TECH        ; 原 NAWEAP,NATECH
```

对原版国家没有影响：它们本来就只拥有自己那一套，组内任一成员即可满足。维修厂和船厂在 `[General]` 里没有对应组，直接指向留下的那一座（`GADEPT` → `NADEPT`、`GAYARD` → `NAYARD`）。共改写 111 个段落的前置。

### 7. 中国专用空军指挥部 `CHINAAIR`：雷达 + 伞兵 + 侦察机 + 造飞机

原版四个雷达类建筑分工是碎的：

| 建筑 | 雷达 | 造飞机 | 伞兵 | 侦察机 | 原版归属 |
|---|---|---|---|---|---|
| `GAAIRC` 空军指挥部 | ✔ | ✔ | ✘ | ✘ | 非美国盟军 |
| `AMRADR` 美军空军指挥部 | ✔ | ✔ | ✔ | ✘ | 仅美国 |
| `NARADR` 苏军雷达 | ✔ | ✘ | ✘ | ✔ | 苏军 |
| `NAPSIS` 心灵探测器 | ✔ | ✘ | ✘ | ✘（心灵探测） | 尤里 |

四个全禁之后，中国会同时失去「造飞机」和「伞兵」。所以补丁整段克隆 `AMRADR` 建了一个中国专用建筑：

```ini
[CHINAAIR]
UIName=Name:GAAIRC                     ; 沿用空军指挥部的名字与图标
Image=GAAIRC
Owner=China
RequiredHouses=China
Factory=AircraftType                   ; 能造飞机
Radar=yes
SuperWeapon=AmericanParaDropSpecial    ; 伞兵（8 名大兵，DisableableFromShell=no，关超武也能用）
SuperWeapon2=SpyPlaneSpecial           ; 侦察机
Prerequisite=PROC,GACNST
Prerequisite.Lists=2
...
```

同时还要改三处，否则新建筑是「哑巴」：

```ini
[BuildingTypes]
407=CHINAAIR                           ; 注册进建筑表（原表 1..406）

[General]
PrerequisiteRadar=GAAIRC,NARADR,AMRADR,NAPSIS,CHINAAIR   ; 否则所有要 RADAR 的东西对中国失效

[ORCA]  Dock=GAAIRC,AMRADR,CHINAAIR    ; 入侵者战机
[BEAG]  Dock=GAAIRC,AMRADR,CHINAAIR    ; 黑鹰战机
```

对原版国家零影响：`CHINAAIR` 的 `Owner` 只有 `China`，别的国家永远拿不到它，加进 `PrerequisiteRadar` 组和 `Dock` 列表只是让组内多一个它们永远没有的成员。

### 8. 为什么一个国家能解锁三个阵营

原版的通用前置组是「**任一成员即可**」：

```ini
[General]
PrerequisitePower=GAPOWR,NAPOWR,NANRCT,YAPOWR
PrerequisiteFactory=GAWEAP,NAWEAP,YAWEAP
PrerequisiteBarracks=NAHAND,GAPILE,YABRCK
PrerequisiteRadar=GAAIRC,NARADR,AMRADR,NAPSIS,CHINAAIR
PrerequisiteTech=GATECH,NATECH,YATECH
PrerequisiteProc=GAREFN,NAREFN,YAREFN
```

所以中国造**一座苏军电厂**，盟军兵种和尤里兵种的「需要电厂」也同时满足了。不需要造两套、三套基础设施。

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

开局自动获得一辆**盟军基地车（AMCV）**，展开成盟军建造厂 `GACNST`。全图只需要这一座建造厂——所有建筑的前置都写成了「三座建造厂任一即可」。

| 基地车 | 中国能否造 | 说明 |
|---|---|---|
| `AMCV` | ✔ 科技级 10，前置 `FACTORY` + `NADEPT` | 展开成 `GACNST`，与开局那辆一致 |
| `SMCV` / `PCV` | ✘ `ForbiddenHouses` | 三辆基地车完全同职能，只留一辆 |

---

## 四、仓库结构

```
ra2-yr-china-mod/
├── mod/                        ← 拷进 Mods\ 的就是这个目录
│   ├── mod.ini
│   ├── my-root.ini
│   ├── my-patch.ini            228 段落，自动生成
│   ├── strings.ini
│   └── chinaflag.pcx
├── tools/
│   ├── gen_patch.py            从 rulesmd.ini 生成 my-patch.ini
│   ├── audit_china.py          按引擎真实规则审计中国可造条目 + 查重
│   └── gen_buildable_table.py  生成可交互清单网页
├── docs/
│   └── buildable-list.html     99 条可造清单，可搜索/筛选
├── launch-yr-china.bat
└── README.md
```

`docs/buildable-list.html` 是单文件网页，直接双击打开即可，不需要服务器。支持按 ID/名称搜索、按「仅中国可造 / 中国不可造 / 中国独有」筛选。

---

## 五、工具脚本

三个脚本都只依赖 Python 3 标准库，参数化过了，默认值指向相对路径。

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
段落数: 228 | 重复段落: 无
Owner 追加: 194 | RequiredHouses 追加: 10 | ForbiddenHouses 追加: 28
前置改写为通用组: 111 | 建造厂前置改写: 33
新建段落: [CHINAAIR]（模板 AMRADR）| 注册索引: 407
```

脚本末尾有段落去重自检。**这是这套改法最容易踩的坑**：同一个段落写两次，后一段会整体覆盖前一段，前面的 `Owner=` 就白加了。

### 审计（查重复、查锁死）

```bash
python tools/audit_china.py --rules ini/rulesmd.ini --patch mod/my-patch.ini
```

按引擎真实规则算出中国可造条目，并做三件事：

* 列出同名（`UIName` 相同）和同图标（`Image` 相同）的条目，用来发现「两个电厂、三个工程师」这类重复；
* 从初始建造厂出发按前置链迭代，确认每条都真的造得出来（当前 99/99 可达）；
* 抽查工程师、警犬、基地车、矿车、电厂、雷达、伞兵建筑等关键条目。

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
  "rules_digest": "73788890f8dd9686c4a44d5a9608aba6ee826219f3db84070631edb1f1b62845",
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

再用「开局探针」以中国（`Side=14`）开一局遭遇战，确认新建筑 `CHINAAIR` 在真实开局绑定里不报错：

```bash
vera20k.exe --probe --mod yr-china --start spawn.ini
```

```json
{"rules":"d55ab97cfa4f661e","plays":{"ares":true,...},"mod":{"title":"尤里的复仇·中国全阵营","version":"1.1.0"}}
```

---

## 七、已知限制

1. **没有专属美术资源**。中国用的全是原版素材，只是把各国条目开了权限。想要真正的「中国专属兵种」需要自制 SHP/VXL 模型和图标，那是另一个量级的工作。
2. **运输艇有两个同名**。苏军装甲运输艇 `SAPC` 与尤里悬浮运输艇 `YHVR` 共用显示名「装甲运输艇」，但它们是两个不同单位（两栖 / 悬浮）。想只留一个，把 `YHVR` 加进 `tools/gen_patch.py` 的 `FORBID_CHINA` 即可。
3. **中国只保留苏军版通用建筑**。发电站、兵营、军工厂等每类只留一套（见第 6 节）。想换阵营风格改 `tools/gen_patch.py` 里的 `FORBID_CHINA` 即可。
4. **没有「心灵探测器」和尤里精炼厂（奴隶矿场）**。`NAPSIS` 按「雷达类只留一座」去掉了（其心灵探测功能随之消失）；`YAREFN` 按「精炼厂只留一座」去掉了。
5. **AI 不会用中国**。遭遇战里 AI 仍是原版 10 国。
6. **联机需双方装完全相同的 mod**。`rules_digest` 必须逐字节一致，所以别改 `mod/` 里的任何文件。
7. **国旗尺寸 47×23**，取自「共和国之辉」mod 的原生素材。若显示位置有偏移，替换 `chinaflag.pcx`（8 位 PCX）即可，不用改 ini。

---

## 八、许可与素材归属

- `tools/`、`mod/*.ini`、`docs/` 下的自制内容：MIT
- `mod/chinaflag.pcx`：来自民间 mod「共和国之辉」，版权归原作者，此处仅作兼容性引用。介意的话删掉它并把 `[China]` 里的 `File.Flag=` / `File.ObserverFlag=` 两行去掉，游戏会回退到默认图标。
- 游戏本体、`rulesmd.ini`、所有 `.shp`/`.vxl`/`.hva`/`.mix` 资源版权归 EA / Westwood 所有，**本仓库不包含也不分发任何游戏原文件**。

本项目仅供单机娱乐与 mod 技术研究。
