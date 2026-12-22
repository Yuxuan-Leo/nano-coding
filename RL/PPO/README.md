# RL · PPO（从零手搓）

用最小实现把 LLM 的 PPO（RLHF 风格）训练流程手搓一遍：Actor / Reference / Reward / Critic 四个模型，rollout 采样 → log_probs / 价值 / KL / 奖励 → GAE 优势与回报 → clipped policy loss + value loss 更新。

- 代码：[`ppo_from_scratch.py`](ppo_from_scratch.py)
- 讲解网页：<https://yuxuan-leo.github.io/nano-coding/RL/PPO/>

## 运行

```bash
pip install torch transformers tensorboard
python ppo_from_scratch.py
```

默认模型：`Qwen/Qwen2.5-0.5B-Instruct`（Actor / Reference）、`OpenAssistant/reward-model-deberta-v3-large-v2`（Reward）。

讲解网页内容待补充。
