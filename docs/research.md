# Goblin 的研究起点

2026-12-27 · 面向 Codex 的小规模工程研究，非系统综述。下文区分文献的工作范围与本项目的设计推断。实测结果另见 [实验记录](evaluation.md)。

针对同步工具试用，新增[多轮交互调研与三段试验](interaction-study.md)，包含相近开源项目、88 份回答的复核和 OpenCode 本地发现检查。

## 先质疑三个前提

- **口语不一定损失信息。** “十年前的感觉”可能比“降低视觉熵”更接近用户的判断。过早翻译会消除可供反驳的原话。判断准确度要看交付物和反馈。
- **真实目的可能还没有形成。** 如果用户看到两个版本才产生偏好，就不存在一个等着被准确提取的唯一标签。可以检验的是有无提供有效对比、有无尊重否定反馈。
- **更强的模型可能已经会做这些事。** 每次加载都付出额外上下文成本。只有在相同任务上减少错改、无效追问或纠正、提高结果质量，独立 Skill 才有理由常驻。对明确请求，最佳结果可能是完全不触发。

## 从已有工作到设计选择

|问题|可核查的工作及其边界|Goblin 采用的做法|
|---|---|---|
|如何补全省略的指代|[CANARD](https://aclanthology.org/D19-1605/) 把有对话上下文的问题改写成独立问题。可回答性与保留个人风格是不同指标|交给下一个 Agent 时带上已知对象、版本与限制，原话另外保留|
|意图和结构化语义|[交互式地图语义解析](https://aclanthology.org/2021.splurobonlp-1.6/) 定位具体解析错误再提问。地图查询具有明确目标语言|只在存在行为差异处澄清。开放创意任务不用固定槽位强制补齐|
|歧义何时存在|[CLAMBER](https://arxiv.org/abs/2405.12063) 分开评估识别与澄清，[CLARINET](https://arxiv.org/abs/2405.15784) 针对检索结果的不确定性生成问题|单独检查少问和漏问，同一句话换上下文复测。检索指标不能代替需求正确性|
|如何共同确认含义|[Clark 与 Brennan](https://web.stanford.edu/~clark/1990s/Clark%2C%20H.H.%20_%20Brennan%2C%20S.E.%20_Grounding%20in%20communication_%201991.pdf) 讨论协作成本和共同理解，[Horvitz](https://www.cs.ubc.ca/~conati/522/532b-2022/papers/chi99horvitz.pdf) 讨论混合主动交互中的不确定性与打断代价|先读现场，再试廉价区分实验。关键授权不参与成本折算|
|如何发现潜在需求|[IREB 需求获取手册](https://cockpit.ireb.org/media/pages/downloads/cpre-requirements-elicitation-handbook/adc3d55045-1733311667/advanced_level_elicitation_handbook_en_v2.1.pdf#page=104) 论及原型获取与验证，[基于示例的偏好搜索](https://arxiv.org/abs/1110.0026) 研究用户评价候选时表达额外偏好|同内容给出可辨别差异，允许“都不对”，再做一次单变量修改。推荐任务的结果不能外推为设计领域效果|
|提示优化的能力边界|[APE](https://arxiv.org/abs/2211.01910) 生成并选择指令，[DSPy](https://github.com/stanfordnlp/dspy/blob/main/docs/docs/learn/optimization/optimizers.md) 以给定指标和样本优化程序|指标明确、任务重复时考虑这些工具。需求未成形时先发现要评价什么。实验 B 仅代表一个通用改写提示，不代表这些系统|
|需求工程开源实现|[GitHub Spec Kit](https://github.github.com/spec-kit/reference/agentic-sdd.html) 将规格、澄清、规划与实现分开|借鉴目标和方案分离。复杂工程可交接给规格流程，改一个按钮不用建规格库|
|外部知识与上下文|[RAG](https://arxiv.org/abs/2005.11401) 研究参数知识与检索记忆组合，[Lost in the Middle](https://arxiv.org/abs/2307.03172) 展示长输入信息位置可能影响特定检索任务|少量可复查的鉴别方法放在卡片中，按问题取用。没有证据证明当前宿主在本任务也会出现相同退化|
|记忆和用户偏好|[LaMP](https://arxiv.org/abs/2304.11406) 以用户资料和任务评估个性化|比较有无相关偏好及过时偏好时的表现。该研究不提供用户授权，默认不建用户档案|
|认知成本|[Sweller](https://www.sciencedirect.com/science/article/pii/0364021388900237) 研究问题求解对学习的负荷|将追问数、主动操作时间、主观费力度分开记录。字符数只能度量长度|
|人和多个 Agent 协作|[MAST](https://arxiv.org/abs/2503.13657) 将失败分到规格与设计、协作错位、验证与终止等类别|用轨迹定位首次偏离。先比较单执行者与有交接的任务，避免看到偏离就加监督角色|
|如何评估|[Promptfoo](https://github.com/promptfoo/promptfoo/blob/main/site/docs/configuration/expected-outputs/index.md) 支持确定性断言和定性评分|可执行产物跑回归，审美保留匿名比较。小样本先用标准库，避免引入服务|

## 知识工程的取舍

专家系统的规则适合可以写出前提、例外和可检验后果的知识，例如“缩小点击区域后要复测触控”。把“廉价 → 加留白”写成固定映射会把主观印象误当成因果关系。优先记录能区分竞争解释的证据、反例与失效条件。用领域卡组织局部规则，跨域关系只在改变下一步时生效。

[OpenAI 的 Skill 指南](https://learn.chatgpt.com/docs/build-skills)和 [Agent Skills 规范](https://agentskills.io/specification)支持以名称、说明、按需加载的正文和引用文件组织能力。本机 Codex CLI 0.180.0，Python 3.11.4，原目录只有需求文本。当前 CLI 默认初始列表可能没有说明，保留项目名并主推显式调用。核心只依赖阅读文件的能力，触发率须另外测量。

## 什么证据会改变决定

若原始输入组已经稳定达标，保留测试集、移除重复提示。若卡片只增加阅读量，缩减到关键反例。若错误来自找不到现有卡片，先测目录路由的召回率再比较检索。若主观偏好不稳定，优先提供可逆样例。只有跨会话反复出现且经授权的稳定反馈才有理由进入长期记忆。
