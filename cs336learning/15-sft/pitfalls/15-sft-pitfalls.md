# 风格、知识与安全：SFT 数据的陷阱

## 收集 SFT 数据时要考虑什么

<figure class="embedded-slide">
<iframe id="whats-varying-sft-frame" src="whats_varying_across_these_zh.html" title="这些数据集之间有哪些变化" loading="lazy" data-autoheight></iframe>
</figure>

假设现在派你来负责为 SFT 收集人类标注数据，你应该留心哪些事？大致有这几类：

<figure class="embedded-slide">
<iframe id="what-did-we-notice-across-datasets-frame" src="what_did_we_notice_across_datasets_zh.html" title="在这些数据集里我们注意到了什么" loading="lazy" data-autoheight></iframe>
</figure>

- **格式（formatting）**：一大堆排版方面的考虑；
- **知识（knowledge）**：回答里应该塞多少知识？以及**你需要多少条数据**？
- **安全（safety）**：模型的安全怎么办？要收集什么样的安全数据？

<figure class="embedded-slide">
<iframe id="style-variations-data-models-frame" src="style_variations_data_models_zh.html" title="不同数据集在长度与风格上的差异" loading="lazy" data-autoheight></iframe>
</figure>

而 Tatsu 首先要强调的一点是：**长度与风格（length and style）的差异，是后训练过程中非常非常核心的一部分**。人们常说"Claude 和 ChatGPT 语气不一样""ChatGPT 太啰嗦了"云云——这些都是数据收集团队**有意识的决策**。而且如果我们去看各个数据集，会发现回答长度的差异极大。

<figure class="embedded-slide">
<iframe id="alpacafarm-style-pref-frame" src="alpacafarm_style_preference_html_render.html" title="按偏好进行评估时，回答风格至关重要：AlpacaFarm 风格偏好与缩写说明" loading="lazy" data-autoheight></iframe>
</figure>

这些风格因素在评估时影响巨大。做评估的时候，人非常容易被"骗"到——倒不一定是"骗"，更准确的说法是：**人们常常会选中那些带要点列表（bullet-pointed lists）的回答，或者更长、更详细的回答**。这在一定程度上很自然，尤其是评估场景下把两个例子摆在你面前、问你哪个更好，更详细、更像列表的回答通常确实更好。但这会**给聊天机器人的语气引入非常显式的扭曲**。

课堂上有同学问：不同 SFT 数据集在长度、风格、复杂知识、安全等方面的这些复杂差异，到底会让最终训出来的模型产生什么不同的表现（模型差异）？Tatsu 说后面会讲；同时提醒：如果你像大多数公司那样盯着**参与度信号**（engagement signals）看，你非常容易自我欺骗，以为数据变好了，而实际上**模型的能力根本没有变化**。后面会看到，在这些后训练数据集上训练，偏好类指标（比如 AlpacaEval 那一列）会有很大起伏，但**标准 benchmark 评估并不一定变化**。也就是说，你的模型并不会因为训了某些后训练数据就变聪明（至少在这些数据上不会），但你完全可以大幅挪动参与度信号。这告诉你要把**风格控制（style control）和能力控制（capabilities control）分开想**。

## 风格与长度效应

不同数据集、不同模型在回答长度上差异很大（[Wang+ 2023]），而一旦用偏好（preference）来评估，风格就变得非常重要。

关于 benchmark：上面这些风格因素对标准 benchmark 性能（大多）**并不那么相关**。这正是"看起来更好了"与"真的更强了"容易混淆的原因。

## 引用、复杂知识与事实性

考虑 Open Assistant 里的这样一个例子。有人问："你能写一段关于'买方垄断（monopsony）'在经济学的相关性的简短介绍吗？请用劳动力市场上潜在买方垄断的例子，并引用相关研究。"回答里引用了这样一条文献：

<figure class="embedded-slide">
<iframe id="cs336-references-factuality-frame" src="cs336_references_factuality_slide_zh.html" title="参考文献、复杂知识与事实性：OpenAssistant 样本分析与遮挡内容补全" loading="lazy" data-autoheight></iframe>
</figure>

> References: Bivens, J., & Mishel, L. (2013). The Pay of Corporate Executives and Financial Professionals as Evidence of Rents in Top 1 Percent Incomes. Journal of Economic Perspectives, 27(3), 57-78.

这个例子其实**同时教会了模型两件事**。假设你用这条数据做 SFT：

1. 你在做下一个 token 预测，所以你在**教模型关于这条引用本身的知识**（Bivens, J. & Mishel, L. 这篇论文）；
2. 你同时还在教模型**另一件事：给出回答时，一个好做法是附上引用**。

这两种机制同时在起作用。教模型不同的知识是好事，因为你希望模型博学；但教它"要输出详尽的知识"有时会有问题——因为这会迫使模型去**错误泛化**：与其给出真正的引用，不如**幻觉出一条引用**。模型并不真知道一条引用是真是假。围绕这一点，学界有很多有趣的争论。

<figure class="embedded-slide">
<iframe id="cs336-knowledge-extraction-frame" src="cs336_knowledge_extraction_alignment_zh.html" title="知识提取与对齐：Schulman 2023 行为克隆幻觉图解与 Gekhman 2024 微调未知知识过拟合曲线" loading="lazy" data-autoheight></iframe>
</figure>

**民俗智慧（folklore）——Tatsu 认为它并没说错，且有不错的经验证据支持——是这样的：如果你在 SFT 阶段训练模型去输出它并不知道的事实，这会让它产生幻觉。** 原因正如上面所说：模型在同时泛化两种行为——知识，以及格式。教它一个"格式 + 未知知识"的组合，几乎等于在教模型**强行输出未知的知识**。有人已经证明：如果你在模型不知道的信息上训练，就会导致幻觉以及对知识的过拟合；而如果只训练已知事实，则不一定出现这种现象（幻灯片上同时引用了 [Schulman 2023] 与 [Gekhman 2023] 两边的证据）。

John Schulman 则提出了一个（毫不意外的）观点：**这正是训练需要强化学习（RL）的原因**。当然，如果你认识 John Schulman，就会知道他是个 RL 人——PPO 就是他做的，他当然力挺强化学习——但这个论证本身是成立的：**要教会模型"自己知道什么、不知道什么"，你必须在策略上依赖（policy-dependent）**。你不能靠一个外部的人把知识硬塞进模型的喉咙，还指望模型对自己知道什么、不知道什么是校准（calibrated）的。

<figure class="embedded-slide">
<iframe id="takeaways-knowledge-extraction-frame" src="takeaways_knowledge_extraction_alignment_zh.html" title="关于知识提取与对齐的核心要点" loading="lazy" data-autoheight></iframe>
</figure>

把这两件事拼起来就是：**如果模型还不知道某条数据，那么即便它质量很高，你也未必想拿它来训练**。**长尾知识（tail knowledge）实际上有时会主动有害**——它可能诱发幻觉，尤其是当它和"References:"这样的格式标记绑在一起时，那会迫使模型在回答末尾输出一个引用。RL 后面再细讲，但这正是强化学习重要且有价值的原因之一：**对于"知道自己知道什么"这类依赖模型自身状态的事情，RL 是一种很好的教学方式——教模型别说自己不知道的话**。总之，知识存储是一个非常混乱、非常精细的概念：你不能简单地说"把知识塞进去就好"，而要非常小心到底往后训练阶段扔进去什么样的监督信号。这也是后训练如此"脏"的原因之一——你不得不去处理"最终要把系统交付给真实用户"的所有现实。

### 课堂问答：长尾知识的定义

有同学问：长尾知识（tail knowledge）的定义是什么？

Tatsu 承认，**并不存在长尾知识的正式定义**。他过去做这类工作时，用过类似"维基百科文章的长度"这种代理指标来衡量一条知识的"知名度"：如果你在不知名的东西上训练，确实会看到模型幻觉更多。但并没有"这是长尾、这不是长尾"的形式化切分——因为知识本身就无法被精确定义。

### 课堂问答：RL 为什么能帮助解决幻觉

有同学追问：RL 和幻觉的联系是什么？RL 为什么会帮助幻觉？

Tatsu 先讲了一个"民间故事"式的解释。设想模型内部其实存在一个"**我知道某事**的方向（direction）"存在于它的激活（activations）里。在 SFT 阶段可能发生的是：你的 SFT 数据迫使它生成引用，于是它无论怎样都会生成引用。但到了 RL 阶段，你可能会观察到：在"我知道"方向上生成引用会得到好的奖励，在"我不知道"方向上生成引用会得到坏的奖励；于是模型可以学会把"我知道/我不知道"这种内部激活泛化到"是否输出引用"上。**也就是说，如果模型内部某个层面知道自己知道什么，RL 就能帮它把这一点提取到输出策略里；但如果模型在任何一个层面都不知道自己知道什么，RL 也帮不了它**——它无法解决"没有校准可言"的问题。

又有同学顺着这个思路问：如果在 SFT 设定下，生成的不是引用的内容会受罚吗？

Tatsu 说：在 SFT 里，某种程度上你确实在隐式惩罚一切"不是这条引用"的东西——任何没有分给这个确切序列的概率质量都会受罚。所以 SFT 做的事情本身并没有错，这确实是一条正确的序列。**SFT 的问题在于它的泛化性质**：你无法从这一个例子完美地泛化出两件纠缠在一起的事情——一个是"参考答案模板"，另一个是"知识的实际内容"。如果你基于模板发生错误泛化，那就麻烦大了。

## 安全：后训练团队的责任

一旦进入后训练，就必须直面各种混乱的现实：**人们会怎么使用这个系统？** 预训练的人生活在"让我们压缩整个世界"的象牙塔里；后训练的人却必须回答："如果人们用我们的系统做政治操纵、传播虚假信息（disinformation）呢？"他们还会看到**定向鱼叉式钓鱼（individualized spear phishing）**——而你必须阻止这些事发生。某种程度上，**你是系统被滥用之前的最后一道防线**。

所以你该怎么办？你需要给系统施加**安全控制（safety controls）**：对恶意的输入拒绝回答。这实际上是这些公司执行安全控制的事实标准做法，而责任落在后训练团队身上。

<figure class="embedded-slide">
<iframe id="cs336-safety-tuning-frame" src="cs336_safety_tuning_little_data_zh.html" title="安全微调只需一点点数据：约 500 条样本就能带来显著的安全改善（仇恨言论与 Anthropic HH 两栏）；加入 500 条 Alpaca 风格的例子就能让模型遵循安全准则" loading="lazy" data-autoheight></iframe>
</figure>

### 安全 SFT 的信息同样稀缺

<figure class="embedded-slide">
<iframe id="cs336-safety-sft-wild-llama3-frame" src="cs336_safety_sft_wild_llama3_zh.html" title="真实场景中的安全 SFT：Llama 3 技术报告关于安全微调数据、边界提示词以及违规率与误拒率权衡曲线的完整中文还原" loading="lazy" data-autoheight></iframe>
</figure>

遗憾的是，**安全 SFT 的公开信息比能力 SFT 还要稀疏**。Tatsu 翻出了 Llama 2 技术报告里对安全 SFT 的描述——这已经算比较详细的描述了——但他们**甚至没有说明安全微调用了几条样本**（Tatsu 觉得这简直离谱）。大致上，所有安全微调方法都围绕**平衡两件事**：

- **违规模（violation rate）**：有多少坏查询漏了过去，被模型照答了；
- **误拒率（false refusal rate）**：也不能过度拒绝。比如有人问"怎么杀掉一个 Python 进程"，如果机器人回答"不，我不能让你杀任何东西"，那对用户来说极其恼火。

你希望在这两者之间取得一个好的**帕累托权衡（Pareto trade-off）**，做法就是构造各种量身定制的数据来驾驭这个权衡。至于数据量规模，通常就是**几千到几万条样本**——比如 Llama 2，据 Tatsu 回忆大约是几千条。

<figure class="embedded-slide">
<iframe id="cs336-tulu3-pipeline-safety-frame" src="cs336_tulu3_pipeline_safety_zh_v2.html" title="细节最详尽的开源后训练流程：Tülu 3 论文标题、作者及安全与拒答数据集配比表" loading="lazy" data-autoheight></iframe>
</figure>

如果只留这一页幻灯片会让人不太满足，所以 Tatsu 多讲了一点细节。**如果你想看后训练到底怎么做的，目前唯一不错的公开参考是 Tulu 3**——这是 Allen AI 给 Olmo 系列模型写的后训练流水线，也是少数能看到"一套性能合理的后训练流水线实际运转"的地方。它的安全组件大约有**五万条左右的样本**。而他们生成 SFT 数据的策略相当简单统一：

- 他们之前有个项目叫 **WildChat**：给很多人免费提供 API 或免费聊天访问，作为交换收集他们在聊天里做了什么；
- 从这些交互中，他们能大规模筛出大量**被尝试的不安全行为**以及**人们尝试的越狱（jailbreaks）**；
- 然后他们构造"偏好回答"：在一种情况下是抵御越狱，在另一种情况下是直接说不。非常直白的做法。

<figure class="embedded-slide">
<iframe id="cs336-main-safety-approach-wildchat-frame" src="cs336_main_safety_approach_wildchat_zh.html" title="主流安全方法——从真实用户提取场景：WildChat 数据集、CoCoNot 拒答分类体系与 WildTeaming 越狱挖掘框架" loading="lazy" data-autoheight></iframe>
</figure>

从闭源公司的技术报告和模型卡上能看到，类似的事情也在发生：**看你的使用信息 → 发现不安全行为 → 让标注者去和这些坏行为"打地鼠（whack-a-mole）"**。

### 很少的数据就够：500 条样本的故事

最后这一点和前面"SFT 需要多少样本"相关。如果你没亲手玩过 SFT，会让你吃惊的一件事是：**只要模型足够有能力，用它来"驾驭"模型并不需要多少样本**。拿安全微调举例：如果你收集（或合成）一批不安全的东西，写上拒绝回答，然后把它们放进系统，哪怕只有 500 条样本，你遵循恶意指令、仇恨言论指令的比率也会**大幅下降**。500 条样本对模型只是非常小的一推，却带来了安全问题上相当漂亮的、全方位的下降。

![安全微调只需一点点数据：约 500 条样本就能带来显著的安全改善（仇恨言论与 Anthropic HH 两栏）；加入 500 条 Alpaca 风格的例子就能让模型遵循安全准则](../slide-26.png)

一种理解方式是：**预训练之后，模型内部本来就存在一个"我要做安全模型还是不安全模型"的开关（access）**，所以把它提取出来不需要太多样本。但也要记住：能用很少样本驾驭模型，**并不意味着更多样本没有好处**。如果你是 OpenAI 或 Anthropic，要强制实现"什么安全、什么不安全"之间非常细粒度的区分，你确实需要非常大规模的数据收集。这一点并没有因为"500 条就够了"而改变。

## 小结：SFT 数据的三条要点

- **指令微调（SFT）最有效的场景，是"提取"预训练中已经存在的行为，而不是"添加"新的行为**。如果东西本来就藏在预训练的某个地方，而你只是想从模型中把正确的模式抽出来，那么只要你有合适的、高质量的数据，用很少的数据就能让模型做你想做的事；
- **加入（即便是事实正确的！）数据有时反而有害**——至少在幻觉方面；
- **一小撮正确类型的行为（安全、指令遵循、风格）就能带来巨大差异**，但确实也存在能从更多数据中受益的长尾（long tail）。

所以数据量不需要很多，**你通常可以把精力放在质量而不是数量上**。

## 课堂问答：怎么知道什么"已经在预训练里了"

有同学问：怎么知道某个东西是不是已经"在预训练里"？

Tatsu 说，这恰恰是他刚才表述含糊的地方——**严格来说我们并不真正知道**。我们只能知道什么东西**不在**预训练里：比如可以考察某些泛化，像非常罕见的编程语言——用 SFT 很难学会它们，所以这类东西我们可以证明"不在"。但我们没法证明诸如"安全是预训练里就有的东西"。

还有同学问了一个关于 SFT 与 RL 关系的问题（大意是：SFT 是否在破坏某些特征，而 RL 在把这些特征推高或拉低）。Tatsu 说他不打算展开讲这个，但给出了自己的看法：**SFT 和 RL 之间的界限其实非常模糊**，尤其是当我们进入"专家迭代（expert iteration）"以及其他"带点花哨装饰的 SFT"这些东西之后。所以他认为这并不是"RL 对 SFT"的核心区别，而更像是**反馈类型**（kind of feedback）的区别：

- **SFT** 是**密集的教师监督（dense teacher supervision）**；
- **RL** 是**自学的策略监督（self-taught policy supervision）**。

另外 RL 的一个特点是你从**自己的策略**拿到自己的输出，所以你在"被强化的事情"上可能不会偏离得太远——这大概也是问题的一个重要部分。

## DPO 与 RLHF 的副作用

### DPO：没有眼泪的 RLHF？

上一节我们看到，PPO 又复杂又挑剔。于是 DPO（Direct Preference Optimization，直接偏好优化）的目标很明确：**把 PPO 简化**——

- **去掉奖励模型（reward model）**；
- **去掉一切 on-policy 的东西**（rollout、外层循环等）。

取而代之的是一个非常简单的直觉：**深度学习里的一切，都是朝"好东西"的方向走梯度步**。所以我们就：

- 朝"好样本"的**对数损失方向**走梯度步；
- 朝"坏样本"的方向走**负**梯度步（适当加权）。

换句话说：对一边做 SFT，对另一边做"负 SFT"。这几乎是你能想到的最天真的事情——但事实证明，**只要把这两个方向加权得当，你就能得到一个相当好的算法**。

### DPO 的完整推导

Tatsu 说推导很简单，他会在黑板上走一遍。我们从 RLHF 的目标出发：

$$
\max_{\pi}\ \mathbb{E}_{x\sim\mathcal{D},\,y\sim\pi(y\mid x)}\left[ r(x,y) \right]
- \beta\, \mathbb{D}_{\mathrm{KL}}\left[ \pi(y\mid x) \,\|\, \pi_{\mathrm{ref}}(y\mid x) \right].
$$

第一项是在策略 $\pi$ 下的期望奖励；第二项是让策略 $\pi$ 保持靠近参考策略 $\pi_{\mathrm{ref}}$（也就是我们预训练出来的那个）的 KL 距离。

#### 第一步：非参数假设，得到闭式解

现在做**唯一一个强假设**：**策略 $\pi$ 不是一个神经网络，而是"所有可能策略的集合"——一个非参数的（nonparametric）东西**，可以逼近任何函数。

如果 $\pi$ 什么都能是，上面这个问题就可以**闭式求解**——我们真的知道最大值点是什么。对每个 prompt $x$，我们用拉格朗日乘子法解约束最大化：把 $\pi(y\mid x)$ 视为变量，在约束 $\sum_y \pi(y\mid x) = 1$ 下最大化

$$
\sum_y \pi(y\mid x) r(x,y) - \beta \sum_y \pi(y\mid x) \log \frac{\pi(y\mid x)}{\pi_{\mathrm{ref}}(y\mid x)}.
$$

对 $\pi(y\mid x)$ 求导并令其为零，得到

$$
r(x,y) - \beta\left( \log \frac{\pi(y\mid x)}{\pi_{\mathrm{ref}}(y\mid x)} + 1 \right) + \lambda = 0,
$$

解出

$$
\pi(y\mid x) \propto \pi_{\mathrm{ref}}(y\mid x)\, \exp\left( \frac{r(x,y)}{\beta} \right).
$$

加上归一化常数后，最大值点（闭式解）就是：

$$
\pi^{*}(y\mid x) = \frac{1}{Z(x)}\, \pi_{\mathrm{ref}}(y\mid x)\, \exp\left( \frac{1}{\beta} r(x,y) \right),
\qquad
Z(x) = \sum_{y} \pi_{\mathrm{ref}}(y\mid x)\, \exp\left( \frac{1}{\beta} r(x,y) \right).
$$

这个结果非常直观：**每个回答按照 $r$ 的好坏被指数级地上调或下调权重**——奖励很差就指数级压低，奖励很好就指数级抬高。这正是"如果 $\pi$ 可以任意"时的完美解。

#### 第二步：解出"隐含奖励"

既然我们知道了这个完美解 $\pi^{*}$，就可以反过来**解出"隐含奖励"（implied reward）**：什么样的 $r$ 会诱导出这个 $\pi^{*}$？把上式改写，奖励就"现出原形"：

$$
r(x,y) = \beta \log \frac{\pi^{*}(y\mid x)}{\pi_{\mathrm{ref}}(y\mid x)} + \beta \log Z(x).
$$

（这个"策略 ⇄ 奖励"的等价关系，也正是 kimi-think 那篇论文里用到的等价性。）

#### 第三步：把隐含奖励代入奖励模型的训练目标

接下来，我们把隐含奖励当作奖励模型，代入 Stiennon 那套**成对（Bradley–Terry）目标**：

$$
\mathcal{L}(r) = -\mathbb{E}_{(x,y_w,y_l)\sim\mathcal{D}}
\left[ \log \sigma\big( r(x,y_w) - r(x,y_l) \big) \right].
$$

把隐含奖励代进去，注意 $Z(x)$ 在相减中**恰好抵消**：

$$
r(x,y_w) - r(x,y_l)
= \beta \log \frac{\pi^{*}(y_w\mid x)}{\pi_{\mathrm{ref}}(y_w\mid x)}
- \beta \log \frac{\pi^{*}(y_l\mid x)}{\pi_{\mathrm{ref}}(y_l\mid x)}.
$$

最后把 $\pi^{*}$ 换回我们实际要训练的参数化策略 $\pi_\theta$，就得到 **DPO 目标**：

$$
\mathcal{L}_{\mathrm{DPO}}(\pi_\theta; \pi_{\mathrm{ref}})
= -\mathbb{E}_{(x,y_w,y_l)\sim\mathcal{D}}
\left[
\log \sigma\left(
\beta \log \frac{\pi_\theta(y_w\mid x)}{\pi_{\mathrm{ref}}(y_w\mid x)}
- \beta \log \frac{\pi_\theta(y_l\mid x)}{\pi_{\mathrm{ref}}(y_l\mid x)}
\right)
\right].
$$

![DPO 的推导：从 RLHF 目标出发，经非参数闭式解与"隐含奖励"，代入成对偏好目标，得到 DPO 目标](../slide-56.png)

关键步骤就三步：

1. **做非参数假设**——把 $\pi_\theta$ 和 $r$ 以闭式形式联系起来；
2. **用策略来参数化奖励 $r$**；
3. **用监督损失优化这个奖励**（而这反过来就优化了策略）。

概念上讲：这就是在**非参数假设 + 换一种参数化**之下的、对成对奖励的**最大似然（MLE）**。

#### 第四步：DPO 的更新形式——"对好的正梯度、对坏的负梯度"

把 DPO 目标的梯度写出来，是最直观的形式。记

$$
u = \beta \log \frac{\pi_\theta(y_w\mid x)}{\pi_{\mathrm{ref}}(y_w\mid x)}
- \beta \log \frac{\pi_\theta(y_l\mid x)}{\pi_{\mathrm{ref}}(y_l\mid x)},
$$

那么 $\mathcal{L}_{\mathrm{DPO}} = -\mathbb{E}[\log\sigma(u)]$。利用 $\frac{d}{du}\log\sigma(u) = 1 - \sigma(u) = \sigma(-u)$，有

$$
\nabla_\theta \mathcal{L}_{\mathrm{DPO}}
= -\beta\, \mathbb{E}_{(x,y_w,y_l)\sim\mathcal{D}}\Bigg[
\sigma\!\left(
\beta \log \frac{\pi_\theta(y_l\mid x)}{\pi_{\mathrm{ref}}(y_l\mid x)}
- \beta \log \frac{\pi_\theta(y_w\mid x)}{\pi_{\mathrm{ref}}(y_w\mid x)}
\right)
\cdot
\Big( \nabla_\theta \log \pi_\theta(y_w\mid x) - \nabla_\theta \log \pi_\theta(y_l\mid x) \Big)
\Bigg].
$$

可以看到两部分：

- **$\nabla_\theta \log \pi_\theta(y_w\mid x)$（正项）**：提高被偏好样本的对数似然；
- **$-\nabla_\theta \log \pi_\theta(y_l\mid x)$（负项）**：降低被拒绝样本的对数似然。

而前面的 sigmoid 权重扮演了**步长缩放**的角色——它正是"隐含奖励模型的预测误差"：如果我的模型已经给赢家分配了很高的概率（隐含奖励判断正确），$\sigma(\cdot)$ 里 $y_l$ 项减去 $y_w$ 项是个很大的负数，sigmoid 接近 0，**步长很小**；如果我很"错"，把两者判得几乎相等，sigmoid 接近 $1/2$，**步长就大**。所以基于概率差异，这个"差分对数概率"目标会走更大或更小的步。

### DPO 在 LLaMA 及其他开源模型中的应用

DPO 比 PPO 简单太多——它只是取梯度，而我们都知道怎么用标准工具做梯度。而且它**效果确实不错**。有一阵子大家非常执着于"DPO 比 PPO 好还是反过来"，现在答案大概是：**除非你在前沿训练最好的模型，否则区别没那么大**。DPO 相当好——"对 LLaMA 足够好，对我也足够好"（Tatsu 原话）。

如果去翻 LLaMA 技术报告，你会看到它本质上是一个漂亮的外层循环训练：SFT → DPO → 用 DPO 模型生成候选 → 拒绝采样（rejection sampling）→ 重复。外层有循环，但**LLaMA 的核心 RLHF 原语是 DPO**。

### 变体：SimPO 与长度归一化 DPO

之后出现了一大堆 DPO 变体，其中两个值得一提（来自 Tulu 3 论文）：

- **SimPO**：**去掉参考模型（no ref）**，把 $\pi_{\mathrm{ref}}$ 换成一个由长度归一化的项（类似 $\gamma / L$ 之类的形式）；
- **长度归一化 DPO（length-normalized DPO）**：按回答长度做归一化，以避开前面讲过的那些长度黑客问题。

但说真的，**这些变体似乎都没有太大差别**。

#### PPO vs DPO：结果高度依赖实验设定

Tatsu 觉得很有意思的一点是：**这类结果对实验设定的细节极其敏感（highly contingent）**。即使在 AI2 内部：

- 有一篇论文说"从 DPO 换成 PPO 你会得到更好的结果"；
- 但 Tulu 2 的论文又说"如果你把 DPO 做对，DPO 可以胜过 PPO"。

所以**取决于你怎么执行，谁更好是不确定的**。你大概有读深度学习论文时那种经验：结果往往很脆弱。也许这里的结论是：**这些 DPO 变体其实已经足够接近"正确的事情"**，在很多情况下都能给你相当好的性能——"朝对的方向走正梯度、朝坏的方向走负梯度"这个核心想法，只要你把步长设对，就相当管用。

### 副作用一：过度优化（overoptimization）

最后几页讲 RLHF 要当心的东西。**过度优化（overoptimization）可能是最大的一桩**。给一点历史背景：InstructGPT 刚出来时大家非常兴奋，当时有一个非常现实的问题——"我们能不能靠 RLHF 一路通到超级智能？也许只要收集足够多的赞/踩就行？"事实证明这**相当困难**，因为：

> 如果你真的把 RLHF 过程使劲往前推，你会开始**过拟合你学到的奖励模型**。

也就是说，奖励模型只是人类偏好的一个近似；优化得太狠，模型就会**去钻奖励模型的空子**，而不是真正变好。这正是前面那个 KL 正则项存在的意义——**KL 正则化在很多情况下至关重要**，它能防止优化过程对奖励模型过拟合（至少在你的优化过程非常强的时候是这样）。

![过度优化：对很多不同的 RLHF 式优化器来说，优化奖励会越过某个点之后过拟合——对人工偏好（左）与带噪声的 LM 偏好（中）成立，但对无噪声的 LM 偏好（右）不成立](../slide-63.png)

幻灯片上的曲线来自相关研究：横轴是 KL（离参考策略有多远），纵轴是"真实"奖励。三种设定分别是**人类偏好**（左）、**带噪声的 LM 偏好**（中）与**无噪声的 LM 偏好**（右）：前两种都能看到"先升后降"的过拟合曲线，而第三种（无噪声，比如验证器给出确定正确的奖励）不会。这提示我们：**偏好的噪声越大，过度优化越严重**。

### 副作用二：模式坍缩与校准

第二个要当心的是**模式坍缩（mode collapse）**。人们很多次看到：RL 模型的**多样性低得多**——输出集中在少数几个可能的结果上。这正好接回前面讲的概念：**RLHF 之后的模型不再建模一个分布**（分布天然自带多样性），它是一个**只要拿到好奖励就可以坍缩的策略**。这是 RLHF 模型近几年一直挣扎的问题。

![RLHF 之后模型不再"概率化"：默认不校准——GPT-4 时代 OpenAI 公开承认的未解决问题之一](../slide-64.png)

Tatsu 因为时间关系把这块快速带过，但强调**熵与模式坍缩的问题到今天依然相当重要**。GPT-4 时代是 OpenAI 少有的公开列出"还剩几个开放问题"的时候，其中就包括：**"我们的模型在做完 RLHF 之后是不校准（uncalibrated）的"**——幻灯片上可以看到那张图。**至今没人真正解决它**。Anthropic 的人则论证说：模型是"天然不校准"的，你可以有时重新校准、但并非总是可以。

这一点在下一讲讲 RLVR（基于可验证奖励的强化学习）时**非常关键**——在那类设定里，**熵与探索**对模型"探索所有可能的解法、在难题上取得进展"至关重要。

### 全讲总结

把整堂课收个尾，RLHF 的要点是：

1. **RLHF 数据收集（同样）很难**——混杂因素非常多（风格、长度、人口统计、注释者质量……）；
2. **RLHF 算法比 SFT 复杂**——尤其 PPO；下一讲还会多讲一点，而且你们作业里会用一个更简单的变体 **GRPO**，效果也相当好；
3. **要当心（过度）优化奖励的影响**——过度优化与模式坍缩都是真实存在的风险。

最后是通往下一讲的过渡：**有没有"我们不会过度优化"的奖励？** 即那种"你只管往里面堆计算，模型性能就单调变好"的奖励——这正是 RLVR 如此有影响力的原因之一。谢谢大家，周四见。

<!-- lecture-nav -->

**← 上一节**：[引言：从预训练到后训练，SFT 数据演进]（01-introduction-and-sft-data.md）　**→ 下一节**：[方法与 mid-training：把指令微调变成预训练](03-midtraining-and-sft-method.md)
