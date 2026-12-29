# V1　LIBERO-Goal t0 打开中层抽屉

[返回项目手册](../HANDBOOK.md) · [本阶段图文报告](report/Goal0-40.html)

Fast-RUA-4B-SFT，Panda，深度输入和 SAM 3。固定 seed 5 至 24，各执行一次 A 基线和一次 B 纠偏，共 40 次独立仿真启动。未使用外部大模型。协议见 protocol.json，脚本指纹见 runner.sha256。使用上轮纠偏原代码，服务启动时与 A800 的 pilot64/patch/policies.py 逐字节对照。

## 在原工程复跑

在 A800 第一阶段根目录下新建一个子目录放置脚本与冻结清单。不要复制历史的 runs 或 logs。运行环境依赖原有 env.sh、服务脚本、模型、仿真器及 pilot64/patch/policies.py。按实际空闲卡配置 LLM_DEVICES 和 SAM_DEVICE。

```bash
set -e
chmod +x sim.sh
sha256sum -c runner.sha256
python3 tests.py
date -Iseconds > launch.time
LLM_DEVICES='2 3 4 5 6' SAM_DEVICE=7 bash services40.sh
python3 export.py
mkdir -p archive
tar xzf final.tgz -C archive
python3 analyze.py
python3 diagnosis.py
```

services40.sh 在服务启动前检查 GPU 显存和端口占用。脚本只清理自身启动的服务。推理并发用于提速，不是单回合的硬件最低需求。环境和权重指纹由 baseline.sha256 核验。

## 评测约定

- 基线 A 原样执行并记录每一轮模型回复。B 单独重置相同初态，在匹配消息和工具参数摘要的前提下逐轮复用 A 回复，重新执行机器人动作。第一次连续两次真实 goto 均为 BLOCKED、且工具显示的三位小数目标 XYZ 相同时，在下一次请求注入一轮固定代码。忽略试算，短距离未到位会打断连续性。每个回合至多干预一次。
- 固定路径先前往目标的 y 加 0.105 m、z 加 0.025 m 处，再返回原目标。角度依次为 20°、−90°、−90°。最终位置误差不超过 15 mm 才闭爪。该轮计入 60 轮回复和 300 个控制步上限。其后恢复真实模型推理。每个进程墙钟预算为 1800 秒。B 重放前缀节省了推理时间，故不比较程序耗时。无触发时 B 在环境中重做全部动作，不直接复制 A 的成败。
- 每对核对种子、请求摘要、执行代码、工具参数及记录精度下的物体、末端、关节、夹爪历史。未触发的两次回合还必须全轨迹和终局一致。关节观测只用于事后诊断。没有出现已执行的中断命令时不会算作触发。
- A 失败且 B 成功计为救回，A 成功且 B 失败计为误伤。分母取所有基线失败或所有基线成功，另报告触发子集。blocked 仅统计有明确受阻反馈的真实 goto，short 单列。主指标为仿真器的任务成功判定。对分歧配对使用双侧精确 McNemar 检验。

## 从本次证据包独立复核

在解压目录使用 Python 3.11 或更高版本的标准库即可，不需网络和显卡。校验依赖 assert，请不要启用 -O。分析脚本读取本次导出的 archive/evidence 目录，案例说明专属于本批记录，不应用到独立复跑。

```bash
python3 tests.py
python3 analyze.py
python3 diagnosis.py
python3 report.py
```

- report/Goal0-40.html 是内嵌相机帧、触发条件、逐对复盘及运行成本的离线报告。
- report/Goal0-Pairs20.csv 每行一组种子。triggered 为实际是否注入固定代码，A 与 B 后缀含义一致。delta 为 B 减 A。prev_err_mm 和 err_mm 是两次连续受阻时的误差。via_err_mm 和 approach_err_mm 分别为中间点误差和再次接近把手的误差。close 是纠偏轮是否执行闭爪指令。
- report/Goal0-Runs40.csv 每行一次仿真。eligible 为触发条件满足且仍有下一轮可供干预。A 中只有记录，不执行干预。live 与 replay 分别为实时生成和回放的回复次数。opened 或 opening_mm 为中层抽屉终止时开度。
- report/Goal0-Diagnostic.csv 是从工具日志及观测独立提取的运动与抓取提示，数值单位毫米。判定最终成功只用环境返回值。
- archive/evidence/sXX/A 和 B 各自保存 result.json、trial.json、cells.jsonl、observer.jsonl、主相机帧和命令记录。请求与回复摘要在每个 seed 的 prefix_hashes.json 中。原始推理记录、模型服务日志和全量 prefix.json 保留在 A800 项目 g40 目录。
