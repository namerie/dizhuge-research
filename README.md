# 地主哥盘面研究

这是独立的盘面研究项目。在本地项目或 Codex 云端打开仓库，新开对话说“继续上次研究”。研究方向和当前停留的位置在 [PROGRESS.md](PROGRESS.md)，协作约定见 [AGENTS.md](AGENTS.md)。

## 本地与云端交接

以 [namerie/dizhuge-research](https://github.com/namerie/dizhuge-research) 的 `main` 分支交接。另一端只能接续已经提交并推送或合并的内容，聊天和未提交改动保留在原处。

- **本地接手**　确认在本仓库的 `main` 分支，用 `git status -sb` 检查工作区。没有未提交的改动时运行 `git pull --ff-only origin main`，再读进度。
- **本地交给云端**　研究成果和进度一起提交并推送。确认推送完成，再从最新 `main` 发起新的云端任务。
- **云端交给本地**　云端完成工作后提交任务分支并创建合并请求，确认无误后合入 `main`。本地拉取即可继续。若已经在本地应用了云端补丁，先核对差异，避免重复应用。
- **两边都写过**　先保留各自改动，用 `git fetch origin` 比较分支。若无法快进，先协调两份进度，避免用强推或硬重置覆盖另一边。

可以把下面这段话发给云端 Codex。

> 从 main 最新版本开始，按 AGENTS.md 和 PROGRESS.md 继续下一个研究问题。保留消息号、行号和反例，更新进度。不要改 raw 或提前揭晓 11 月。完成后提交到任务分支，向 main 发起合并请求，等我审阅。

## 第一个问题

两只股票都走强，为什么一处强化了参与理由，另一处却不足以让他加第二笔？先看[第一组对照题](questions/01-走强之后.md)。它把“看到了什么”和“这条证据够我做什么”分开讨论。

## 读材料

[逐篇 Markdown](raw/Markdown/) 方便通读。[JSON](raw/JSON/) 保留了消息次序、配图信息和旧 ChatGPT 回答的来源链接。图片在 [images](raw/images/)，另留有[原导出清单](raw/核对清单.json)和[缺图说明](raw/缺图与未完成.txt)。两种正文来自同一次导出。未重复复制合订本和网页。

在本目录下用 Python 3.10 以上版本运行。只用标准库，按需读本地文件，无需向量库。消息号按每个会话原有顺序排列，包含用户与 AI 两种角色。

| 想看什么 | 命令 |
|---|---|
| 8 月、9 月目录 | `python -B scripts/study.py list` |
| 9 月 2 日第一条提交材料中谈进场理由的部分 | `python -B scripts/study.py show 11.1 --lines 9-21` |
| 同一会话旧回答中的时间线 | `python -B scripts/study.py show 11.2 --lines 59-70` |
| 这条回答随附的来源，不自动访问 | `python -B scripts/study.py links 11.2` |
| 只查用户提交的转录、问题和补充 | `python -B scripts/study.py search 分离` |
| 在旧回答里寻找行情线索 | `python -B scripts/study.py search 英维克 --role gpt` |
| 扩展到 10 月做对照 | `python -B scripts/study.py search 接力 --role both --scope oct` |

`11.1 L9–21` 指第 11 个会话第 1 条消息正文的第 9 到 21 行，包含空行，行号对应工具输出。默认范围为 8 月和 9 月。其他范围有 `oct`、`nov`、`undated` 和 `all`。切换范围只影响阅读工具，不提供访问隔离。日期来自会话标签，引用别日对话时按原话辨认发生时间，导出时间不代表发言时间。

## 研究如何累积

单日理解写在 `daily/`，同一轮行情的演变放在 `cycles/`，跨日期的研究放在 `topics/`。想不通的地方先留在 `questions/`，有条件检验再到 `validation/` 保存题面、事前判断和揭晓后的结果。只有经用户选择、值得讨论迁移的认识才进入 `findings/`。有内容再写，日常不必把每个目录填一遍。

## 边界

本仓库公开可见，包括已收录的历史对话、图片及来源链接。日常只读 `raw/`，按需引用并区分原话、转录和推论。研究与实战项目互相独立，新提交请勿带入个人凭据、其他项目的实战日志或未授权的资料。
