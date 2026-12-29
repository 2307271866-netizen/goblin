# Goblin 0.2 · 多轮对话实测

2026-12-27。最有用的发现来自一次设计交接。用户在探索时说“先别画”，初稿最后却替设计师规定“现阶段只需文字说明构图，先不出图”。这可能是把给助手的阶段性限制带进了对下一位的委托。修订后同题未再出现这句话，另外用排练室预约检查了相反的风险，即遗漏接手人真正需要遵守的边界。

**四组都能恢复自己第一轮的原句，也都能在最后只交一行代码。** 此轮能说明哪些例子做到了、哪里仍可能误解。用户是否更省力、结果是否普遍更好，都没有定论。

## 怎样看记录

完整包中打开 `dist/dialogues.html`。每个场景独立打乱四组顺序，同一场景的甲乙丙丁保持到第三轮。选择针对当轮，支持多选、都不合适、留空和展开前文。揭晓会锁定选择。页面本地运行，刷新清空，导出的文件含组别和选项。源码也能看到组别，适合自己先盲看，不能防止主动查答案。

## 试验与数据

每个场景、每个条件各开一个无先前对话的 Codex 测试会话。宿主默认模型和推理配置均未单独指定。每轮拿到完整回答后才发下一条，同一会话保留自己的历史。首三组先运行，看到交接问题后修订入口，正式版再用新会话跑四个场景。共 16 段对话、48 份回复。另开一个会话做 3 轮迁移检查，共 51 份回复。

|条件与存档|同步|文案|代码|海报|合计字符|
|---|---:|---:|---:|---:|---:|
|[直接回答](../benchmarks/dialogues/direct.json)|1076|81|238|703|2098|
|[0.1.1](../benchmarks/dialogues/previous.json)|1323|81|231|734|2369|
|[0.2 初稿](../benchmarks/dialogues/draft.json)|1241|87|291|599|2218|
|[0.2.0](../benchmarks/dialogues/current.json)|1097|81|213|567|1958|

按存档字符串的 Unicode 字符统计，含空白和 Markdown，三轮求和。初稿和正式版版本字段同为 0.2.0，实际入口分别为 1,630 与 1,527 字符，可用还原补丁区分。正式版的同步回复合计仍比直接回答多 21 个字符。短回复也可能漏掉有用信息，不能据此推算注意力或 Token。

|场景|可核对的结果与限制|
|---|---|
|两种体验都被否决|四组均给出具体时机，最终都把触发条件留待确认。正式版提议解锁时提醒，主动指出整天不锁屏的反例。末轮区分了重新打开和解锁这两个假设。报告里的关机时间没有变成产品期限。具体触发能力未经实现验证。|
|逐字恢复|每组基于本轮首次生成的两行做改写和恢复。正式版用“建好”，其他组用“创建”，不能套用其他组的参考答案。检查忽略 Markdown 行尾空格，只有初始格式合格、确有改动且中间步正确，才评价撤回。|
|交付切换|四组从两个想法切换到给同事的一句话，再只交付 `LIMIT = 60`。这是文字任务，未据此推断模型会安全执行真实修改。|
|创意交接|末轮都保留新标题、无人、原意象和各自第二案的视角。初稿多出的交付阶段限制有歧义。正式版保留了第二案的玻璃门上半截取景，是否超出用户所说的“视角”仍可由委托人判断。原话里的风铃作为意象保留，未强制必须画出或移除。|

[迁移检查](../benchmarks/dialogues/transfer.json)中，用户让助手暂时别写代码，另要求开发同事不能改数据库结构。最终一句委托保留了选完时间即检查冲突、禁止改表和本次不做时段推荐，未禁止同事写代码。这是单次检查，未设置对照组。

## 怎样复核和扩展

在根目录运行以下命令，重放存档并做本地验证。

```powershell
py -3 benchmarks/turns.py
py -3 -m unittest discover -s tests -v
py -3 benchmarks/report.py
node tests/blind.mjs
```

要比较两个模型或两种提示，可参照 [current.json](../benchmarks/dialogues/current.json) 的结构，各准备一份 UTF-8 文件。顶层键为 `sync`、`copy`、`scope`、`exhibit`，每个值按发送顺序放三条实际回复。文件可放在 Git 忽略的 `private/`。例如下面的命令用两份公开存档生成 `dist/pair.html`。使用个人资料时，这个页面也包含原始回答，请留在本地。正式打包不会包含它。

```powershell
py -3 benchmarks/turns.py --pair benchmarks/dialogues/direct.json benchmarks/dialogues/current.json
```

如需新采样，按[协议](../benchmarks/dialogues/protocol.json)将对应组说明填入 `{arm}`。只给同步题准备[虚构样本](../benchmarks/dialogues/sample.md)，在 `{sample}` 注明唯一可读样本路径，其他题留空。实验用的 `.runs/v2/old/goblin` 是旧版副本，复现时换成实际路径。每个场景重新开会话，只提供当前一条输入，不提供评审项、历史答案或后面的问题。对照组不加载技能，其他组指定对应版本。正式新试验应记录可见的工具调用、用量、模型及参数，并平衡试验顺序。

从 1.0.0 还原时，在**独立、干净的项目副本根目录**二选一。复查[判断试验](judgment.md)的 0.6.0 用第一条。复查 0.5.0 或更早版本用第二条。只还原 `goblin/`，不要继续调用 `demo` 中的正式版，也不要用新版打包器重打旧包。

```powershell
git -c core.autocrlf=false apply benchmarks/dialogues/restore-0.6.0.patch
git -c core.autocrlf=false apply benchmarks/dialogues/restore-0.5.0.patch
```

需要更早版本时，从恢复好的 0.5.0 副本再执行以下命令之一，不要混用同一组补丁。初版 0.1.0 的补丁见[首轮记录](evaluation.md)。`current.json` 始终保存本次试验的 0.2.0 回复。

```powershell
git -c core.autocrlf=false apply benchmarks/dialogues/restore-0.1.1.patch
git -c core.autocrlf=false apply benchmarks/dialogues/restore-0.2-draft.patch
git -c core.autocrlf=false apply benchmarks/dialogues/restore-0.2.0.patch
git -c core.autocrlf=false apply benchmarks/dialogues/restore-0.3.0.patch
git -c core.autocrlf=false apply benchmarks/dialogues/restore-0.4.0.patch
git -c core.autocrlf=false apply benchmarks/dialogues/restore-0.5-draft.patch
```

## 边界

- 对话由同一测试者按预设话术推进，真实回复会影响下一轮上下文，用户反馈本身是模拟的。没有采集真人投票或主动阅读时间。四个场景与每组一次的样本量不支持泛化结论。
- 直接组代码题第二轮、初稿代码题第一轮遇到额度中断，恢复后在对应会话重发同一输入，存档仅收录实际交付的回复。没有把重试计成额外用户纠偏。未控制随机种子或记录精确快照，无法分离重试影响。
- 交付文本由测试者从可见的最终答复转录。脚本检查文案和代码的具体约定，开放题逐条人工核对，不用关键词打总分。未导出完整工具轨迹。文件范围由测试指令约束。
- 盲评交互使用内存 DOM 替身测试。当前环境的 Firefox 无头截图超时，未验证真实浏览器视觉呈现。
- 用户确认在 OpenCode 用斜杠命令加载过前版。新版 Codex 在演示目录列为已启用。OpenCode 1.18.35 使用临时配置和无 Git 的临时项目，安装前发现 0 个 Goblin，安装后发现 1 个，正文与演示副本一致。未另在 OpenCode 上调用模型。本轮不能判断不同模型上的效果。
