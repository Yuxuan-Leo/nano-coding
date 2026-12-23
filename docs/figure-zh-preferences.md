# 论文图英译中偏好

用户对「把论文里的英文配图翻成中文」的固定偏好（2026-12-23 起，适用于本仓库的项目页配图）。

## 原则

- **只翻译文字**：原图的照片、插图、曲线、坐标轴、色块、图例、版式与配色一律保留，不重画图形；只把英文文字换成中文。照片类内容（如实验场景、实物图）不动。
- **代码与符号不译**：`VLA_ACT`、`MOVE_TO`、`SET_GRIPPER`、`Move_to [xyz]`、`RGB-D`、`VLM`、`LLM` 等标识符、模型名、数字、单位、公式、DOI 保持原文。
- **精简**：啰嗦的长句压成短句或关键词，不扩写、不加原文没有的结论；术语与论文摘要、用户给的中文说法保持一致。
- **可读**：中文用无衬线/黑体（Noto Sans SC 等），字号与原文同级别；句子短、不换行溢出，必要时拆行。
- **中文图注**：图下给中文图注，保留原文出处（论文名 / arXiv / DOI）。

## 流程

1. 从论文 PDF 抽原图（PyMuPDF 嵌图或高分辨率渲染）或直接使用用户截图；先核对英文原文。
2. 用 HTML + SVG 重绘（保留原布局与配色，文字换中文）；Edge headless 截图（`--force-device-scale-factor=2`）。
3. PIL 裁白边并转 JPEG（质量约 86，宽 1600–1700 px），输出到 `assets/img/<name>-figure-zh.jpg`。
4. 页面用 `.fig-block` 图卡（点图看大图），`.fig-cap` 放中文图注与出处；同步更新 README。
5. commit + push，等 Pages 构建后用 curl 校验图片 200 且页面含新文件名，截图确认桌面/移动端无溢出。
6. 在 site 仓库 `logs/5问题/连接github/<日期>/` 的 handoff 里补记。

## 已做示例

- GroundAgent 图 1：`huawei-nav-preference/assets/img/groundagent-figure-zh.jpg` —— 保留 5 张裁剪照片，英文换中文，用词「候选 0 / 候选 1」「最终答案」。
- VLA-Harness 图 1：`huawei-nav-preference/assets/img/vla-harness-figure-zh.jpg` —— 保留 pipeline 色块与 3 个柱状图，动作序列 `VLA_ACT` / `MOVE_TO` / `SET_GRIPPER` 不译。
