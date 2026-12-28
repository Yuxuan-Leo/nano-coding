# 多具身Agent个性化导航研究

> 港中深（CUHK-Shenzhen）Capstone 项目 · 合作方：华为智能汽车解决方案 BU

**项目网页**：<https://yuxuan-leo.github.io/nano-coding/huawei-nav-preference/>

## 强化学习

- 1.1 无模型方法：Model-free Prediction 与 Monte Carlo Learning（含 SARSA / Q-Learning 对比图与说明，页内小节 [model-free-prediction.html#td-control](model-free-prediction.html#td-control)）— 讲解：[model-free-prediction.html](model-free-prediction.html)
- 1.2 （预留）
- 1.3 PPO：Proximal Policy Optimization（CartPole-v1 从零实现，PPO 统一调试器动图 + 完整代码块）— 讲解：[ppo.html](ppo.html)

## π系列

- [π*0.6: a VLA That Learns From Experience](https://arxiv.org/pdf/2511.14759) · 中文题名「π*0.6：从经验中学习的 VLA」
  - 2.1 π*0.6 论文讲解：[pi-star-0.6.html](pi-star-0.6.html)
  - 2.1 裁判模型 V 训练过程详解：[recap-judge-v.html](recap-judge-v.html)

## Capstone

### 3.1 项目概述

在机共居环境中，不同使用者、不同机器人智能体有着差异化的通行偏好，通用导航策略难以兼顾多样的主观习惯。本课题基于公开迭代视觉导航数据集 IR2R 开展离线回放验证，设计统一的偏好表征空间，区分用户长期稳定习惯、临时任务意图与场景约束，支持不同智能体根据所属用户偏好动态调整导航行为。

### 3.2 成员介绍

| 成员 | 身份 |
|---|---|
| 燕方毅 | MAIR 26 级硕士生 |
| 刘宇轩 | MAIR 26 级硕士生 |
| 刘泽轩 | 24 级 CSE 本科生 |
| 李家宝 | 24 级 SDS 学院本科生 |
| 虚位以待 | 即将到来的人 |

## 其他论文

- [Connecting the Dots: Training-Free Visual Grounding via Agentic Reasoning](groundagent.html) · DOI：[10.1609/aaai.v40i9.37709](https://doi.org/10.1609/aaai.v40i9.37709)
  - 4.1 GroundAgent 论文讲解：[groundagent.html](groundagent.html)
- [Harness VLA: Steering Frozen VLAs into Reliable Manipulation Primitives via Memory-Guided Agents](vla-harness.html) · 代码：[RLinf/RPent](https://github.com/RLinf/RPent)
  - 4.2 VLA-Harness 论文讲解：[vla-harness.html](vla-harness.html)
- [Fast-RUA: Post-Training a Real-Time Robot-Use Agent](https://arxiv.org/abs/2612.06021) · 项目页：[roboterax.github.io/Fast-RUA](https://roboterax.github.io/Fast-RUA) · 代码：[roboterax/Fast-RUA](https://github.com/roboterax/Fast-RUA)
  - 4.3 Fast-RUA 论文讲解：[fast-rua.html](fast-rua.html)

## 目录说明

| 路径 | 说明 |
|---|---|
| `index.html` | 项目网页入口（强化学习 / π系列 / Capstone / 其他论文） |
| `model-free-prediction.html` | 1.1 无模型方法页（Model-free Prediction 分类图 + 讲解 + SARSA/Q-Learning 对比） |
| `ppo.html` | 1.3 PPO 页（PPO 统一调试器动图 + CartPole-v1 PPO-Clip 完整代码块） |
| `pi-star-0.6.html` | 2.1 π*0.6 论文页（中文题名 + 论文链接） |
| `recap-judge-v.html` | 裁判模型 V 训练过程详解页（四步文字 + 第 1 步可交互动图） |
| `groundagent.html` | 4.1 GroundAgent 论文讲解页（摘要） |
| `vla-harness.html` | 4.2 VLA-Harness 论文讲解页（摘要 / 引言 / 开源代码 / 附录） |
| `fast-rua.html` | 4.3 Fast-RUA 论文讲解页（全文翻译 + 图 1–6 交互动图） |
| `assets/css/style.css` | 页面样式（深色底 + 米白卡片 + 金色章节标题，左侧可点击目录） |
| `assets/js/site.js` | 左侧目录的当前章节高亮 |
| `assets/animations/` | 内嵌讲解 HTML（`model_free_prediction_uncertain_terms.html`、`ppo_unified_debugger.html` 等） |
| `assets/img/` | 配图（`rl-model-free-tree.png` 等） |
| `assets/team/` | 团队成员头像（4 张） |
| `assets/docs/` | 两份 PDF 的首页预览缩略图（页面项目概述里的预览块） |
| `docs/Capstone项目信息_华为汽车.pdf` | 华为汽车 Capstone 项目信息（原始资料） |
| `docs/Capstone 项目指南（中文翻译）.pdf` | Capstone 项目指南中文翻译 |
| `README.md` | 本说明 |

## 如何更新网页

1. 直接编辑 `index.html`（正文内容）或 `assets/css/style.css`（样式）。
2. 其他论文在 `<ol class="ref-list">` 里复制一个 `<li>` 填入标题与链接。
3. 提交并推送到 `main` 分支后，GitHub Pages 会自动发布。
