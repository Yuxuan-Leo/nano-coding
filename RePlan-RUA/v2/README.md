# RePlan-RUA V2　让同一层把手出现在稳定的位置

[返回项目手册](../HANDBOOK.md) · [本阶段图文报告](V2.html) · [结果摘要](conclusion.txt)

本目录保留 V2 训练输入、排序模型、实验协议、执行代码和本批证据。下文提供分步复跑说明。批次准备与一键运行见手册第 5 章。

## 1　离线核查

在本目录用 Python 3.11 或更高版本运行以下命令。只依赖标准库，保留默认断言，不使用 -O。

~~~bash
python3 audit.py
python3 report.py
~~~

audit.py 在临时目录重新拟合，核查候选排列与尺度变换，分别调用两个 score.py 对冻结代码、指令、运行预算、共同前缀、各次排序、受阻信号、实际动作和最后结果进行检查。diagnosis.py 另从第一条把手测量文本和关节轨迹提取事后诊断，见 report/diagnosis.csv。会重建 report/ 和 diagnostic54/report/ 中的统计表。report.py 重写交互报告，叙述文字专用于本批数据。

| 位置 | 内容 |
|---|---|
| dev.json、labels.json | 旧实验 25 个初态的第 0 步检测与仿真投影。每行候选为中心 x、中心 y、宽、高、像素面积、分数 |
| project.py、fit.py、rank.py、model.json | 离线标签生成、拟合、在线打分与参数。项目不需要训练 4B 模型 |
| offline.csv | 拟合与开发检查的逐例结果。歧义样本 1 排除后有 24 行，候选索引从零开始 |
| live.py、gate.py、policies.py | 在工具调用后重排、检测连续受阻、执行一次 V1 绕行 |
| protocol.json、runner.sha256、baseline.sha256 | 执行前确定的方案、批次代码清单、上游及权重指纹 |
| report/pairs.csv、report/runs.csv | 按初态配对及按实际仿真回合的表。A 为 V1，B 为学习排序，C 为恰好三候选时的高度排序 |
| evidence/t0s26/A、evidence/t0s26/B | 典型案例。trial.json 中 events 为排序日志，raw 保留原检测，order 是从零开始的排列。cells.jsonl 是执行代码与工具输出，observer.jsonl 仅供事后评分 |
| views.py、stress.py、evidence/views.jsonl、report/perception.csv | 改变视场角和分割提示的感知探查。指标是一帧中各把手中心的位置，不含机器人执行 |
| diagnostic54/ | 三个事后选择的 54° 案例。该目录的 A 专指置信度前三再排序，B 使用同一冻结模型。单独校验、单独统计 |

## 2　方法与边界

原始 SAM 3 接口按分割置信度返回候选，检测的列表位置与“中层”没有固定对应关系。V2 在正面相机第 0 步对 drawer handle 的检测结果重排。第一次展示和随后同一初态的重复检测都需重排，以免模型前后拿到不同语义的索引。编号、像素、置信度保持不变。候选只重排，不删除。

训练标签来自仿真模型三个把手的可见几何中心投影。目标范围内存在多解的 seed 1 不参与训练。14 个训练初态来自 Goal t0 的 0 至 14，15 至 24 只做开发检查。本次拟合为结构化高斯模板，使用 10 维相对几何特征。前四维是两段相邻中心位置差除以平均框高，其余六维是相邻框宽、高和掩膜面积的对数比。枚举 n × (n−1) × (n−2) 个三元组。每个三元组用各维标准化平方距离的平均值打分，越小越好。十维标准差均触及 0.08 的下限，模型主要学到的是几何均值。门限是预设超参数。未使用测试初态调参。

在线输入没有投影标签、关节开度或最终结果。4B 继续生成原本的机器人程序。两组均在同一目标连续受阻时执行 V1 绕行。对照 A 从原初态运行，B 在独立仿真中重放 A 的共同前缀并逐轮核对请求摘要，候选顺序发生改变后重新推理。若 C 在 A 或 B 的全部相关事件上输出一致，直接复用这条轨迹。C_source 标明实际来源，不能把复用的记录算成独立执行。双侧精确 McNemar 检验以成功状态发生改变的配对数为基础。

局限包括同一仿真器、相同抽屉结构、相同模型及其列表索引习惯。两任务共享部分种子。感知试验还使用了同一批图像布局。不能把这些测试当成互相独立的总体样本。排序对误检有一定判别能力，但检测漏掉真实把手时无法凭空恢复。投影中心接近也不保证三维测量和动作正确。

## 3　从旧数据重新拟合

~~~bash
python3 fit.py
python3 stress.py evidence/views.jsonl
~~~

fit.py 会覆盖当前目录的 model.json 和 offline.csv。建议使用副本操作。若只需校验模型，请运行 audit.py。主批次对模型文件的原始字节做了校验，更换 Python 版本导致的浮点序列化差异应单独记录。

## 4　从 A800 原环境独立复跑

离线操作不需要本节。GPU 操作以已验收的第一阶段工程及其 g40 冻结目录为前提，使用兼容的 V1 权重、SAM 3、OSMesa 和独立空闲端口。[项目手册](../HANDBOOK.md) 第五章说明基础环境，提供统一的批次准备命令。不要覆盖历史 runs。下例从本包根目录的 Bash 启动。ROOT 应事先设为第一阶段工程绝对路径。

~~~bash
set -euo pipefail
BUNDLE="$PWD"
test -f "$ROOT/g40/gate.py"
MAIN=$(mktemp -d "$ROOT/v2check.XXXXXXXX")
echo "$MAIN"
cp "$BUNDLE"/*.py "$BUNDLE"/*.sh "$BUNDLE"/*.sha256 "$BUNDLE"/*.json "$MAIN/"
cd "$MAIN"
chmod +x sim.sh
sha256sum -c runner.sha256
date -Iseconds > launch.time
LLM_DEVICES='2 3 4 5 6' SAM_DEVICE=7 bash services.sh
"$ROOT/py311/bin/python" export_v2.py
~~~

导出脚本会在存在时打包感知文件。要同时获得它们，可在主批次运行期间，等待 SAM 3 的 29301 端口就绪后，在另一个 Bash 终端将 ROOT 和 MAIN 设为上面的绝对路径，并执行下列命令。独立复跑时需在 export_v2.py 前生成这些文件用于 score.py。

~~~bash
set -eo pipefail
source "$ROOT/env.sh"
cd "$MAIN"
(
  source "$SIM_ENV"
  cd "$MAIN"
  "$SIM_PY" project.py 0 25 45 > projection0.log
  "$SIM_PY" project.py 3 25 35 > projection3.log
  "$SIM_PY" views.py render
)
grep -h '^LABEL ' projection{0,3}.log | cut -c7- > testlabels.jsonl
"$PY" views.py detect
~~~

在新目录解压自己刚导出的 evidence.tgz 后运行 python3 score.py。其计数应为主任务 20 对、迁移任务 10 对。模型推理和服务调度可能带来波动，不能以成功率与本批相同作为验收条件。

54° 诊断仅针对本批感知测试中前三排序定位失败的三个初态。若复跑，另建第一阶段根目录的子目录，复制 diagnostic54/ 下的脚本、协议、清单和模型。shared.sh 依赖主批次正在运行的本地服务，并校验原工程的 ../drawer_v2_1220/model.json。换机复跑时可将该参照路径改成自己的主批次，作为独立复跑配置重新登记校验清单。诊断执行时记录 launch.time，运行 bash shared.sh，随后导出到该目录下的 evidence.tgz。诊断的 score.py 需要父级包中主批次的 evidence/views.jsonl，故离线复核时采用本包提供的目录结构。

所有实验均在仿真上进行。未测试真机或消费级显卡。不要直接把动作参数迁移到真机。
