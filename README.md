# book-crease-remover

跨页扫描 / 翻拍绘本、漫画、画册的**书脊中缝阴影诊断与去缝修复** Skill。

扫描或翻拍跨页书时，书页在书脊处弯成弧，中央会留下一条纵向深灰阴影暗带、折痕和左右纸面色差。本仓库提供页型诊断、确定性亮度提亮脚本，以及图生图重绘消缝的提示词模板，适用于绘本转动画、书页扫描整理、画册底图清洗等场景。

## 功能

- **诊断（diagnose）**：批量扫描目录，输出每页亮部占比、中缝/边纸亮度、暗带差值和页型分类（浅底跨页 / 满版跨页 / 近单页），不改动图片。
- **亮度提亮（flatten / flatten-dir）**：在 LAB 色彩空间只调亮度通道做背景场拉平，保留原有配色，不重绘角色与文字；支持单页与批量，可出原图/结果对照条。
- **重绘提示词模板**：图生图消缝的标准骨架，要求跨页背景横贯连续、角色与文字位置保住，详见 `references/processing-playbook.md`。

## 目录结构

```
book-crease-remover/
├── SKILL.md                        # Skill 触发条件与使用流程
├── requirements.txt                 # Python 依赖
├── scripts/
│   └── book_crease_tools.py        # 诊断 + 亮度提亮脚本
└── references/
    └── processing-playbook.md      # 成因、页型、路线选择、提示词模板、边界
```

## 安装

```bash
pip install -r requirements.txt
```

依赖：`opencv-python-headless`、`numpy`、`pillow`。

## 用法

### 1. 先诊断页型

```bash
python scripts/book_crease_tools.py diagnose <图片目录>
```

输出每页 `亮部% / 中缝L / 边纸L / 差值 / 分类`，据此判断走哪条路线。

### 2. 脚本提亮（保真、不重绘）

单页：

```bash
python scripts/book_crease_tools.py flatten <输入图> <输出图> --compare <对照条>
```

批量：

```bash
python scripts/book_crease_tools.py flatten-dir <输入目录> <输出目录> --compare-dir <对照目录>
```

可调参数：

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--ref-level` | 参考亮纸亮度，越高越亮 | 233.0 |
| `--gain-hi` | 增益上限，防止纸面过曝 | 1.4 |
| `--crease-extra` | 中缝额外补光强度 | 0.16 |
| `--crease-half` | 补光宽度（像素半宽） | 18 |

### 3. 图生图重绘消缝（最干净，有重绘代价）

按 `references/processing-playbook.md` 第 6 节模板，结合本页角色与场景填锚点；原图需传可访问 URL。重绘后逐页核对角色、分格、文字与中缝衔接，跑偏的单独重出。

## 路线选择

- **要保真、不改角色文字** → 脚本提亮（浅底跨页效果最好）。
- **要干净完整跨页、能接受局部重绘** → 图生图重绘；角色线条、嘴部和文字边缘可能轻微变形。
- **动画 / 视频用途**：优先按分镜拆左右镜头，让中央缝不进画面，往往不需要无缝整跨页。

## 边界与注意

- 成品另存新目录，不覆盖原图，保留回退版本。
- 脚本提亮不重绘，暗带难压到零；满版夜景 / 深插画跨页效果有限，谨慎用重绘，避免把深色画面提亮成死白。
- 单页图（无中缝）不需要处理，直接沿用原图。

## 许可

代码可自由使用；处理的图片版权归原版权方所有，请勿从不明扫描站取材。
