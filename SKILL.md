---
name: book-crease-remover
description: 处理扫描/翻拍跨页书籍（绘本、漫画、画册）正中书脊处的纵向深灰阴影暗带与折痕。当需要去除扫描件中缝阴影、压平书脊暗场、诊断跨页页型，或对跨页图做去缝修复时使用；支持浅底跨页的确定性亮度提亮，以及满版/浅底跨页的图生图重绘消缝。适用于绘本转动画、书页扫描整理、画册底图清洗等场景。
---

# Book Crease Remover（跨页中缝阴影去除）

## 适用判断
扫描/翻拍的跨页书在书脊处有一条纵向深灰暗带、折痕或左右纸面色差。先判断页型，再选路线。**单页图（无中缝）直接用原图，不处理。**

## 快速流程

1. **诊断页型**：运行脚本扫描目录，得到每页亮部占比、中缝亮度、页型分类。
   ```bash
   python scripts/book_crease_tools.py diagnose <图片目录>
   ```
2. **选路线**（详见 `references/processing-playbook.md`）：
   - 要保真、不改角色文字 → 路线 A 脚本提亮（浅底跨页效果最好）；
   - 要干净完整跨页、能接受局部重绘 → 路线 B 图生图重绘；
   - 动画/视频用途优先按分镜拆左右镜头，让中央缝不进画面。
3. **路线 A 批量提亮**：
   ```bash
   python scripts/book_crease_tools.py flatten-dir <输入目录> <输出目录> --compare-dir <对照目录>
   ```
   单页：
   ```bash
   python scripts/book_crease_tools.py flatten <输入图> <输出图> --compare <对照条>
   ```
4. **路线 B 重绘**：用 `references/processing-playbook.md` 第 6 节模板，按本页角色/场景填锚点；原图必须传可访问 URL；生成后逐页核对角色、分格、文字与中缝衔接，跑偏的单独重出。

## 脚本能力
- `diagnose`：只诊断不改动，输出每页 `亮部% / 中缝L / 边纸L / 差值 / 分类`；
- `flatten` / `flatten-dir`：LAB 亮度场拉平，只调亮度不动配色，不重绘角色；
- 可调参数：`--ref-level`（参考亮纸）、`--gain-hi`（增益上限）、`--crease-extra`（中缝补光强度）、`--crease-half`（补光宽度）。

## 依赖
```bash
pip install -r requirements.txt
```

## 关键约束
- 成品另存新目录，**不覆盖原图**；保留原图可回退。
- 脚本提亮不重绘，暗带难压到零；重绘消缝最干净但角色线条/文字边缘可能轻微变形，必须逐页验收。
- 满版夜景/深插画跨页脚本效果有限，谨慎用重绘，避免把深色画面提亮成死白。
- 详细成因、页型口径、路线选择和提示词模板见 `references/processing-playbook.md`。
