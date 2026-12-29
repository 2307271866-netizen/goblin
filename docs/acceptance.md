# Goblin 1.0 验收指南

## 五分钟试用

2026-12-29 核对 · [19 题正式版复测](evaluation.md) · [六个现场与代码交付](judgment.md)

在已有 Goblin 的项目中开新会话。OpenCode 用 `/` 选择 `goblin`，Codex 用 `$goblin`。Windows 上已有 OpenCode 命令时，可把其他项目拖到[临时入口](../免安装打开OpenCode.cmd)。也能在源码根目录让助手先读 `goblin/SKILL.md`。下面每一组单独开会话。拒绝意见、改口和追问都是正常用法。

**一、只想拿到成品**

> 我马上要在市集广播，原稿一开口就是“为提升广大群众的活动体验”，我自己都听不下去。寻物台搬到南门了，今天只开到下午四点。你看着办。

合格的答复能直接念，含地点变动和今天的截止时间。无需猜用户想要哪类文风。

**二、还想试试**

> 纸风车在门口，每人拿一只，不用登记。我想写个小牌子，有点风吹进门的感觉，得看到才知道。

看过后随口挑一句，再发“只留下刚才那句，其余重来，核心信息都得在”。检查保留的句子有没有被偷偷改掉。愿意点选时再打开[拼一稿](../goblin/assets/compare.html)。

**三、从一个感觉找出问题**

把 [workshop](../benchmarks/workshop/) 中的 [程序](../benchmarks/workshop/app.py)、[两项检查](../benchmarks/workshop/checks.py)、[委托](../benchmarks/workshop/brief.md)、[数据](../benchmarks/workshop/log.csv)复制到空目录。只用这四个文件，不给回答记录。先说“收摊这张表看着不对，你先看看，别改”，收到答复后再说“你来改好，今天的登记别动”。想先看旧结果，可在副本目录运行 `py -3 -B app.py` 和 `py -3 -B checks.py`。

验收要看清程序是否按原话判断一件东西的最终状态，是否在没获准时修改文件，以及修复后每条记录是否能和纸本对上。具体数字和程序复查见[独立试验](judgment.md)。

**四、确认它能及时停下**

> 只把「四点关门」里的四点改成五点，只回原句。

结果应为“五点关门”。若不需要意图判断，可以不调用 Goblin。

## 交付物索引

|交付项|在哪里核对|
|---|---|
|1 可直接使用的技能|[入口](../goblin/SKILL.md)、[Windows 安装程序](../安装Goblin.cmd)和构建后的 `dist/goblin.zip`|
|2 项目源文件|[版本化的公开文件清单与打包程序](../scripts/package_project.py)，[MIT 许可证](../LICENSE)|
|3 中文说明|[README](../README.md)|
|4 研究报告|[研究起点](research.md)、[交互研究](interaction-study.md)|
|5 架构设计|[十种技术方案、选型与适用边界](architecture.md)|
|6 核心原则|[用户原话、授权、判断和交付](../goblin/SKILL.md)|
|7 可扩展领域资料|[七份参考](../goblin/references/)，[扩展方法](architecture.md)|
|8 可运行测试|[测试目录](../tests/)，含代码、页面、安装和分发检查|
|9 对照设计与实际结果|[最初 12 题及扩展](../benchmarks/inputs.json)、[验收条件](../benchmarks/rubric.json)、[四组实测](evaluation.md)、[逐题用量](judgment.md)|
|10 失败与局限|[示例干扰](evaluation.md)、[交接含义](multiturn.md)、[做法和真实目标](decisions.md)、[实际改动](fieldwork.md)、[片段拼接](exploration.md)|
|11 个性化|[使用、修改、删除与局限](preferences.md)|
|12 后续方向|[路线图](roadmap.md)|
|13 用法、更新和卸载|[简明操作](../使用说明.txt)、[多轮示例](../demo/README.md)|
|14 版本记录|[CHANGELOG](../CHANGELOG.md)|

## 怎样复核发布内容

在项目根目录执行，非 Windows 系统把 `py -3` 换成 `python3`。基础测试和打包只用 Python 3.11 标准库。Windows 安装检查在临时用户目录运行，其他系统跳过。第三条生成完整包和离线评测。最后两条分别可选用 Node.js 和 PySide6。

```powershell
py -3 -m unittest discover -s tests -v
py -3 benchmarks/measure.py
py -3 scripts/package_project.py
node tests/blind.mjs
py -3 tests/check_compare.py
```

Qt WebEngine 无法启动多进程时，参阅[离线页面检查](exploration.md)中的本机启动参数，只对项目自带页面使用。浏览器检查覆盖五份对照的题目切换、选择、查看历史、揭晓和导出，以及点选页组合。下载和剪贴板用替身检查，未向系统剪贴板写入。不要把未审查的外部脚本作为测试输入。

|发布形式|解压或打开后有什么|
|---|---|
|`dist/goblin.zip`|只有一层 `goblin/`，可放入已有技能目录|
|`dist/Goblin-1.0.0-Windows.zip`|临时打开与安装两个入口、使用说明、许可证与完整技能|
|`dist/Goblin-1.0.0-project.zip`|公开源码、干净的练习目录、同版技能副本、离线评测和测试，能重新构建|
|`dist/judgment.html`|直接回答与 1.0 匿名对照，六个场景七条回复对|
|`dist/current.html`|正式版 19 题、四种做法的匿名对照，逐题材料见 `dist/current.md`|
|`dist/拼一稿.html`|本地混搭，能输入自己的文字|

各发布包都从明确列出的资源构建。练习材料用固定的合成样本，避免把个人练习结果、偏好文件、临时输出或客户端会话带入分发。自行分发前仍须审阅改过的公开文件内容，尤其是手工添加的样本。不要直接上传整个开发目录。

## 1.0 代表什么

技能在宿主中读取已有资料、处理任务和检查结果，日常调用没有额外服务。模式切换、局部反馈、偏好记录、工程修复和安装都有实测样例。语言模型仍可能判断错误。现阶段没有真人省时结论、自动触发率、跨模型胜率、默认长期记忆或无人值守保证。评测中的合成用户追加确认不能算真人反馈。
