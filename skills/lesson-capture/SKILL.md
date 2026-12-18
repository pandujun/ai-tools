---
name: lesson-capture
description: 在返工、事故、PR 被退回、门禁失败、发版重试或发现同类错误重复出现之后使用。维护错题本 `lessons/MISTAKES.md`（首尾自查记录 + seen 计数），把反复出现（seen ≥3）的问题经人拍板升格为骨架台账 `lessons/L-<NNNN>.md`，并按「问题归属分流」把跨项目通用原则落全局 全局约定文件 或对应跨项目 skill、项目特定规范落项目 `AGENTS.md`。用户说「复盘」「收尾自查」「记一下错题本」「每日复盘」「又犯上次的错了」「这个坑再踩一遍」，或直接描述了编译失败 / 门禁红 / 同类问题重复出现，都要 load 本 skill——即使用户没明说这是复盘，只要出现返工或同类错误复现，也先 load 再动手；纯问答、闲聊、只回答不改动代码的任务不触发。
version: 2.1.0
---

# 教训沉淀

本 skill 维护**项目内两份台账数据**：`lessons/MISTAKES.md`（待观察池）与 `lessons/L-<NNNN>.md`（已定型教训，骨架台账层）；**通用资产另落三处**：全局约定文件（跨项目通用工作方式原则）、对应跨项目 skill（可判定的操作流程 / 工具选择）、项目 `AGENTS.md`（项目特定规范）。运行时 `MEMORY.md` 不再存细则，只留一行指向主落点的指针。分工见「问题归属分流」。

**平台中立说明**：本 skill 不绑定任何宿主。正文里的「全局约定文件」指**跨项目生效的指令文件**，具体路径由宿主决定——DSH 为 全局约定文件，Claude Code 为 `~/.claude/CLAUDE.md`，Cursor 为其 user rules，其余宿主同理。本 skill 只产出落点建议与候选条目，落笔前让当前宿主确认该文件实际路径。

- `lessons/MISTAKES.md`（错题本）：**待观察池**。每次任务首尾自查发现的问题记这里，带 seen 计数；写不出判定方式的先进「观察段」暂存。
- `lessons/L-<NNNN>.md`（教训台账）：**已定型**。错题本条目被人拍板升格后的归宿，一文件一条，四位编号从 `L-0001` 起。字段契约与校验由骨架提供（`lessons/README.md` + `python3 scripts/check_ledger_schema.py`），本 skill 不复述、不另设文件。

**与 init-project 骨架的衔接**：本 skill 只负责「错题本 → 台账条目」这一段（记录、计数、筛候选、出方案、待人拍板）。台账的编号规则、frontmatter 契约、状态三态（judgment / mechanized / retired）、退役阈值与人工 retro，一律以骨架 `lessons/README.md`、`docs/memory-map.md`、`docs/runbooks/lessons-retro.md` 为准。需要进硬规则的，走 `AGENTS.md` 的「已提升的硬规则」节（同一模式 ≥3 次且无法机械化才提升，登记 `since` 与 `source`）。

**路径基准**：本 skill 的 `scripts/` 与 `references/` 是**相对本 skill 根目录**的——按宿主解析的 base directory 拼（例如项目内的 `skills/lesson-capture/scripts/mistake_review.py`，或宿主加载目录下的同名片）；正文里的 `lessons/`、`AGENTS.md`、`MEMORY.md`、`docs/` 一律相对**项目根**（`git rev-parse --show-toplevel` 的输出）。两类路径不要混用，否则照抄命令会找不到脚本。本 skill 自带三个脚本：`scripts/mistake_review.py`（每日复盘）、`scripts/guard_target.py`（落盘目标硬防护）、`scripts/check_remote.py`（私服守卫）；骨架的 `scripts/check_ledger_schema.py`、`scripts/validate_assets.py` 属**项目根**，调用时前缀项目根。

## 错题本生命周期

```
首尾自查 → 按「问题归属分流」定层级
             ├─ 项目内可判定的具体失误 → lessons/MISTAKES.md（seen 计数）
             │    ├─ 写得出判定方式 → 未消退段正式条目 M-XXX
             │    └─ 写不出判定方式 → 观察段暂存 OBS-XXX（成熟后再分流）
             │         ↓ python3 scripts/mistake_review.py lessons/MISTAKES.md 每日扫描
             │   seen ≥3 候选 → 出整改方案 → 人拍板
             │         ↓ 拍板通过（AI 只出方案，不自行落笔）
             │   新建 lessons/L-<NNNN>.md（编号 = 当前最大 + 1），frontmatter 过 check_ledger_schema.py
             │         ↓ ≥30 天未复现
             │   lessons/MISTAKES.md 条目移入「已消退」段（保留，不物理删除）
             │         ↓ lesson 长期未复现
             │   按骨架 lessons-retro.md 把 status 改 retired（只改 frontmatter，不移动文件）
             ├─ 跨项目通用原则   → 落点建议 → 人确认 → 全局约定文件
             ├─ 跨项目可判定流程 → 落点建议 → 人确认 → 对应 skill
             └─ 项目特定规范     → 落点建议 → 人确认 → 项目 AGENTS.md
```

## 问题归属分流（收尾自查出的问题，先分流再落笔）

收尾自查识别出的问题**先定层级、再落笔**，一条问题只落一处（见下方「主落点 + 引用」）。

**四类正式落点 + 观察段暂存：**

| 去处 | 判据 | 谁写 | 收尾时做什么 |
|------|------|------|------|
| `lessons/MISTAKES.md`（M 条目） | **项目内可判定**的具体失误，能写出附命令或路径的自查方式 | 收尾自查可直接写（项目内数据） | 记入未消退段，seen 按天计 |
| 全局 全局约定文件 | **跨项目成立**、属**通用工作方式原则**（先做什么 / 取舍口径 / 收尾汇报纪律），且不值得或无法单独做成一个 skill | **人确认 / 走评审** | 只产出落点建议 + 候选条目，不直接改 |
| 对应**跨项目 skill** | **跨项目成立**、可判定的操作流程 / 工具选择原则 / 通用踩坑模式 | **人确认 / 走评审** | 只产出落点建议 + 候选条目，不直接改 |
| 项目 `AGENTS.md` | **项目特定**的代码规范 / 门禁 / 调试纪律 / 测试约定 | **人确认 / 走评审** | 只产出落点建议 + 候选条目，不直接改 |
| `lessons/MISTAKES.md` 观察段 | 写不出判定方式的疑因 | 收尾自查可直接写（暂存） | 记 OBS 条目，不进 seen 计数 |

### 全局 全局约定文件 与 skill、项目 `AGENTS.md` 的边界

全局 全局约定文件 是**跨项目转向文件**：写进去即对所有项目生效，门槛因此更高。判定顺序：

1. **能写成可判定步骤**（有命令 / 阈值 / 检查项，下次可照跑）→ 落**对应跨项目 skill**。全局 `AGENTS.md` 不再复制一份。
2. **只能写成取舍口径**（「先判断会不会丢定位上下文再合并」「先让真实失败现场发生再看数据」这类判断先后，没有对应的 skill 承载）→ 落**全局 全局约定文件** 的「工作方式」类小节。
3. **依赖本项目的门禁命令、目录、类名、工具配置** → 落**项目 `AGENTS.md`**，不进全局。
4. 同一原则既想进 skill 又想进全局 `AGENTS.md` → 以 skill 为主落点，全局只留一句指针；不要两处各写一份正文。

与 skill 的分工一句话：**原则性工作方式落全局 `AGENTS.md`，可判定的操作流程 / 工具选择才落对应 skill。**

**三条硬约束：**

1. **写进跨项目 skill 与全局 全局约定文件 的教训必须去工具化 / 去项目化**：正文只写通用原则，**不得硬编码任何具体 MCP server 名 / 工具名 / 项目路径**（例如把某项目的测试工具名、报告目录、下游类名写死），否则换项目即失效。具体工具名与调用方式**一律以项目 `AGENTS.md` 为准**，正文可写一句「具体工具与调用方式见项目 `AGENTS.md`」。
2. **通用资产不自动改**：全局 全局约定文件、跨项目 skill、项目 `AGENTS.md` 的修改同样需要**人确认 / 走评审**。收尾自查只产出**落点建议 / 候选条目**，不直接改通用资产。只有 `lessons/MISTAKES.md` 属项目内数据整理，可由收尾自查直接写；`lessons/L-<NNNN>.md` 需人拍板后才新建。
3. **主落点 + 引用**：根因跨项目、表现在项目内时，主落点写正文，另一处只留一句引用（如 `lessons/MISTAKES.md` 里写「根因见全局 `AGENTS.md` 某节」），避免同一事实两处维护、两处改。

**运行时 `MEMORY.md` 是第四个维护面**：当同一事实已在主落点文件（项目 `AGENTS.md` / skill / `lessons/L-<NNNN>.md`）成文，而运行时记忆里还留着同一条的完整细则时，用运行时记忆的 replace 操作把那条**收口成一行指针**（`<事实> → 见 <主落点文件> 的 <节>`），不复制细则、不留两份；写入接口名以宿主环境为准。判定：`grep -rn '<该事实关键词>' AGENTS.md MEMORY.md lessons/` 出现两处完整细则即需收口。

逐条归属示例（工具用错、debug 抓日志、项目调试纪律、漏改调用方、跨项目通用原则落全局 `AGENTS.md`、偶发失败暂存）见 [references/routing-examples.md](references/routing-examples.md)。

## 诊断类任务的加载纪律（本 skill 收尾自查高频踩点）

用户报告「某处坏了 / 拿不到 / 失败」并要求「找原因 / debug 一下」时，这是一次**诊断任务**，主轴是「**让真实失败现场发生 + 看实际数据**」，其余（写测试、读调用链）只是触发手段。收尾自查若发现下列任一情况，即属本次诊断走偏：

- 第一个动作是**读文件 / 查配置 / 反编译依赖**，而不是**让目标方法跑起来并在断点处看真实数据**——准备工作吞掉了主轴。
- 用户已明示「环境我已配好」「直接 debug」，仍去核查环境 / 反复查配置——质疑了用户已给的准备工作。
- 把用户的次要指令（如「写单测」）当成主任务，陷入「为写测试而准备」的泥潭，迟迟没让失败现场发生。

判定自查：动手前能一句话说出「**主轴 = 让 X 的失败现场发生并看其真实数据；第一个动作 = 在目标方法加断点跑真实环境**」。说不出，或第一个动作不产生真实数据，即为走偏。具体用什么调试通道（断点 / 直查数据 / 读报告）以项目 `AGENTS.md` 为准。

## 触发约定（保证本 skill 被加载）

**本 skill 不会自动触发。** skill 系统没有任务结束时的自动 hook：`首尾自查` 一节的指令只有在本 skill 被 load 之后才进入上下文；没人 load，整段收尾自查就失效。所以错题本的输入环节不能依赖临场想起，必须靠一条持久化约定补上。两条触发路径：

1. **持久化约定（主路径）**：把下方约定写进项目 `MEMORY.md` 或 `AGENTS.md`，做成 critical 级记忆，让每轮任务结束时都被读到。
2. **会话内明示**：用户说「复盘 / 收尾自查 / 记一下错题本 / 每日复盘」时，直接 load 本 skill，不等约定命中。

固化约定（写进项目 `MEMORY.md` 或 `AGENTS.md`，做成 critical 级记忆）：

> 每次任务结束（除纯提问/闲聊这类不改代码、不产生返工的任务），主动 load `lesson-capture` 做首尾自查：收尾判断本次有无返工/失误/踩 `lessons/MISTAKES.md` 已有条目，有则记一条（seen 按天 +1）或产出一条落点建议；开工前读 `lessons/MISTAKES.md` 未消退段与观察段规避。

排除口径与「首尾自查」一致：**纯问答、闲聊、只回答不改动代码的任务不记、也不必为此 load**。机制层没有自动 hook，这条约定是靠 memory/AGENTS.md 让 AI 每轮结束主动想起去 load，从而让收尾自查生效。

区分于「每日复盘定时化」：本节管的是**任务级**收尾触发（每次任务结束 load 一次）；把每日复盘用 schedule 定时跑是另一件事，两者不重叠。

## 首次自动创建（lessons/MISTAKES.md 不存在时）

`lessons/MISTAKES.md` 不存在时**先初始化再继续**，不要因文件缺失而跳过记录。台账条目文件 `lessons/L-<NNNN>.md` 延迟到第一次拍板升格时再建（见「升格为台账条目」），**不预生成 `L-0001.md`**。按下面三步走。

### 第一步：定位项目根（可判定，不裸用 cwd）

按顺序取项目根，取到即停，并把取到的路径写进收尾汇报：

1. 用户显式给了落盘路径 → 用该路径。
2. `git rev-parse --show-toplevel` 有输出 → 用该输出。
3. 无 git 时，从当前文件向上找最近一个含 `AGENTS.md` 或 `pom.xml` / `build.gradle` / `package.json` 的目录。
4. 以上都取不到 → 停下来问用户，**不要退而用 cwd 兜底**：cwd 可能是任意临时目录，写进去的错题本之后再也找不回来。

判定自查：`git rev-parse --show-toplevel` 的输出必须与准备写入的目录一致；不一致即定位错了。

### 第二步：硬防护——拒绝写入 skill 加载目录

目标目录确定后先跑：

```bash
python3 <本 skill 根>/scripts/guard_target.py <目标路径> --json
```

退出码 `1` 即命中、**停止创建**，报错提示换到真正的项目根；`0` 才可写。判定逻辑（宿主各不同，所以不认具体平台，只认「运行时 skill 目录族」）：

1. 目标落在已知运行时 skill 根下：`~/.agents/skills`（多平台通用）、`~/.dsh/skills`、`~/.dsh/skills.custom`（DSH）、`~/.claude/skills`、`~/.codex/skills`、`~/.cursor/skills`、`~/.windsurf/skills`、`~/.gemini/skills`。
2. 目标是某个 skill 自身目录——目标或其任一祖先同级含 `SKILL.md`。
3. 兜底：目标在 `$HOME` 下且任一路径段是 `skills` / `skills.custom`，覆盖上面清单未列到的新宿主，避免清单过期就漏防。

兜底只作用于 `$HOME` 下：项目内的 `skills/` 源码目录（如本 skill 所在处）是**源码资产**且不在 `$HOME` 下，不会被误拒。新增宿主时往 `scripts/guard_target.py` 的 `RUNTIME_SKILL_ROOTS` 补一行即可，判定规则不用改。

### 第三步：在项目根创建 lessons/MISTAKES.md

只建 `lessons/MISTAKES.md`：

```markdown
# 错题本

每次任务首尾自查发现的问题记这里（待观察池）。seen 按天计，不按次数计。
规则字段必须可判定（附命令或路径），写不出判定方式的先进「观察段」暂存。
拍板升格后的教训见同目录 lessons/L-<NNNN>.md（字段契约见 lessons/README.md）。

## 未消退

（未消退段内条目按时间倒序排列：最新记的在段首，向下递减。）

## 观察段
（写不出判定方式的疑因，OBS-XXX，暂存；成熟后按「问题归属分流」定层级）

## 已消退
（≥30 天未复现的条目移到这里，保留不删）
```

**已有文件（内容非空、含未消退条目）时不要覆盖、不要重新初始化**：跳过本节，直接走「首尾自查」的开工前/收尾流程，保留全部未消退条目与观察段。这是本地文件操作，私服下照常创建（见下文私服环境）。

## 首尾自查（错题本的输入环节）

每次任务（不限于广影响面改动）：

- **开工前**：读 `lessons/MISTAKES.md` 的**未消退段与观察段**（不存在则先按上节创建），判断本次任务会不会踩到已有条目或观察疑因。会踩的，提前规避并在收尾时确认没踩。
- **收尾**：本次有没有产生新问题、或踩到已有条目。有就**先按「问题归属分流」定层级**：进 `lessons/MISTAKES.md` 的记一条（seen +1 或新建），属 skill / 全局 `AGENTS.md` / 项目 `AGENTS.md` 的产出落点建议待人确认；没有则不动。落笔前先 `grep` 已有条目标题关键词确认没有同主题条目，已有则只累加 seen、不新建重复条目。

自查只记"可判定的事实"，不记"感觉"。写不出判定方式的先进观察段，不进带 seen 计数的正文条目。

## 错题本条目格式（lessons/MISTAKES.md）

**段内排列顺序**：`未消退` 段与 `已消退` 段内的条目均按**时间倒序**排列——最新记的条目放段首，向下依次更早。编号仍按发现先后递增分配（新条目编号取当前最大值 +1），但位置插到所属段首，因此段内编号自上而下递减、并非连续升序，这是正常现象。收尾自查记新条目时插到对应段最上方，不要追加到段尾。

**分配编号前先判重**：`grep -o '^### M-[0-9]*' lessons/MISTAKES.md | sort -t- -k2 -n | tail -1` 取当前最大编号（+1 作为新编号），并 `grep -n '^### M-' lessons/MISTAKES.md` 看现有标题，确认新条目标题关键词未被占用；同主题已有条目只累加 seen，不新建。编号撞车后不要靠"改号 + 删重复"补救，直接回退重做。

未消退段正式条目：

```markdown
### M-XXX 一句话问题（祈使句，不含"注意""尽量"）
- 规则：（可判定的自查/检查方式，附命令或路径）
- 原因：（发生了什么，一句话）
- 证据：#issue / SHA / 日期
- seen：YYYY-MM-DD, YYYY-MM-DD（固定此写法，逗号+空格分隔，可多行 seen 行；同日只计 1 天）
```

观察段条目（**不参与 seen 升格**）：

```markdown
### OBS-XXX 一句话疑因
- 现象：（看到了什么）
- 待定：（为什么还写不出可判定规则）
- 首记：YYYY-MM-DD
```

seen 按天计，不按次数计：同一天犯 5 次只记 1 天，**seen 天数 = 条目内唯一日期 token 数**（`occurrence 次数 ≠ seen 天数`）。目的是区分偶发与结构性问题。同一问题再次自查出现时**累加 seen、追加当天日期**，不要新建重复条目；追加前先看该条 seen 行，同日重复写（如 `seen：2026-12-14, 2026-12-14`）要当场去重，否则虚增天数。核对某条真实 seen 天数时，数条目里 `seen` 行的唯一日期个数，不要数"犯了几次"。

## 观察段（OBS）的成熟与清理

- **OBS → M（项目内具体失误）**：属项目内数据整理，可由收尾自查直接做——一旦能写出可判定规则（附命令或路径），升为 `M-XXX` 进未消退段，seen 从当天起计。
- **OBS → 全局 `AGENTS.md` / skill / 项目 `AGENTS.md`**：成熟后**仍按「问题归属分流」产出落点建议，交人确认后落对应文件**，**不进 `lessons/MISTAKES.md` 正文**，不受"可直接写"豁免。
- **清理口径**：观察段不进 seen 升格，但超过 30 天未成熟（无新复现、仍写不出判定方式）的 OBS 条目，可由人确认后归档或删除，避免只进不出。

## 每日复盘（mistake_review.py，输入 lessons/MISTAKES.md）

执行 `python3 scripts/mistake_review.py lessons/MISTAKES.md`，它列出清单，至少应覆盖：

1. **待升格候选**（seen ≥3 且规则可判定）：脚本会直接给出下一个可用台账编号与目标路径（`lessons/L-<NNNN>.md`）。对每个候选，AI 出**具体整改方案**（改哪、怎么防复发），但**升格本身要人拍板**——台账是人可读的长期契约，AI 自行落笔会让「这条教训真的成立」失去一个确认环节。加 `--stub` 可打印该条目的 frontmatter + 正文模板。
2. **天数够但规则不可判定**：脚本会单独标出（含历史条目规则退化或写法不合格），先改写规则字段再入候选。
3. **可归档**（末次 ≥30 天未复现）：移入 `lessons/MISTAKES.md` 的「已消退」段，**保留不删**——万一复发还有据可查。

> 复盘筛出跨项目 / 项目特定的候选时，同样走「问题归属分流」：产出落点建议交人确认，不自动改全局 `AGENTS.md`、skill 或项目 `AGENTS.md`。

### 退出码口径

- `0`：没有达到阈值的候选（含只有「未达阈值」列表的情况）。刚升格写入、seen 只记当天的条目正落在这里，**此时退出码 0 是正确结果**，不要为了看到候选去补假日期。
- `1`：有「达到升格条件」或「规则不可判定」条目待人处理。
- `2`：用法或解析错误（文件读不到、解析不到任何条目）。

## 升格为台账条目（人拍板后）

拍板通过后，**新建 `lessons/L-<NNNN>.md`**——一文件一条，四位编号取当前最大 + 1（脚本已给出建议编号，`L-0001.md` 不存在时首个即为 `L-0001`）。

字段契约与状态三态一律以骨架 `lessons/README.md` 为准，这里只给落笔口径：

- `id` / `title` / `status` / `created` / `last_seen` 这五个字段缺一个就会被门禁判为 ERROR（见骨架 `lessons/README.md`），所以照抄上面五项；`status` 首建写 `judgment`（靠人判断）。
- `enforced_by`：本次只靠人判断则写 `null`；只有确实存在会拦它的脚本 / CI job 才写路径并填 `status: mechanized`——该字段只保证路径存在，写之前先确认该脚本真的会拦。
- 正文三段：现象（可观测的报错或表现）、根因（一句话）、怎么避免（可执行的检查动作）。
- **append-only**：不要预生成 `L-0001.md` 这类占位文件——拍板者看到它，会误以为已经有一条教训存在，后续编号还会被它占住。已有条目一条不动，不改正文历史，只改 frontmatter 状态。
- `lessons/MISTAKES.md` 的原条目**不物理删除**，保留在位（或移入「已消退」），作为来源追溯。

完整 frontmatter + 正文样例（含可选的 `scope` / `source` 字段）见 [references/routing-examples.md](references/routing-examples.md) 示例 8，照抄那份即可，别在这里另写一份。

落笔后立即跑骨架门禁确认契约：`python3 <项目根>/scripts/check_ledger_schema.py` 应返回 0（`judgment` + `enforced_by: null` 会有 WARN，属正常）。

## Pitfalls（常见误用）

收尾自查与每日复盘最常见的误用，逐条对照：

- 把教训写成"以后要注意"：弱词命中黑名单（`注意 / 尽量 / 适当 / 合理 / 小心 / 关注一下`），脚本直接判不可判定，条目进不了候选。
- 同一天同一问题重复记多条，或在 seen 行重复写同一天，虚增 seen 天数。
- **不先判重就新建条目**：编号撞车（两条都是 M-028）或同主题重复，只能靠改号 / 删重复补救；落笔前先 `grep` 最大编号与现有标题关键词。台账编号同理：新建 `L-<NNNN>.md` 前先取同目录最大编号 + 1。
- **物理删除条目**：错题本过期走「已消退」归档段（保留原文）；台账条目退役只把 `status` 改成 `retired`，**不移动文件、不删正文**。归档=移动到「已消退」段，不是删除。（观察段 OBS 是唯一例外，见其清理口径。）
- **自行升格**：AI 只在复盘里出方案与目标路径，`lessons/L-<NNNN>.md` 未获人拍板不得新建。
- 把教训当成对 AI 或人的考核依据。
- 在跨项目 skill 或全局 全局约定文件 正文里硬编码具体工具名 / MCP server 名 / 项目路径 / 下游类名。
- 绕过人拍板，直接改全局 全局约定文件、跨项目 skill 或项目 `AGENTS.md`。
- 同一事实在 `AGENTS.md`、`MEMORY.md`、`lessons/` 各写一份完整细则：应主落点 + 一行指针。
- **复述骨架契约**：在本 skill 里另写一份编号规则 / frontmatter 字段说明，与 `lessons/README.md` 分叉；两处不一致时以骨架文件为准。
- 用「犯了几次」当 seen 天数，提前触发升格。
- 不定位项目根就用 cwd 落盘，把错题本写进 skill 运行时加载目录（`~/.dsh/skills`、`~/.claude/skills` 等宿主各自的加载根）。项目内的 `skills/` 源码目录**不是**运行目录，不要一刀切拒绝；判定交给 `scripts/guard_target.py`。

## Verification（收尾确认）

1. `python3 scripts/mistake_review.py lessons/MISTAKES.md` 能解析到条目，且解析条数等于 `grep -c '^### M-' lessons/MISTAKES.md`。
2. 编号与顺序自查：`grep -o '^### M-[0-9]*' lessons/MISTAKES.md | sort | uniq -d` 无输出（无重复编号）；`grep -n '^### M-' lessons/MISTAKES.md` 在未消退段内自上而下递减。
3. 本轮新建台账条目（如有）：`python3 <项目根>/scripts/check_ledger_schema.py` 返回 0；编号唯一——`ls lessons/L-*.md` 中无同号文件。
4. 同事实去重：`grep -rn '<该事实关键词>' AGENTS.md MEMORY.md lessons/` —— 只应有一处完整细则，其余为一行指针。
5. 落盘位置自查：`python3 <本 skill 根>/scripts/guard_target.py lessons/MISTAKES.md --json` 返回 `safe: true`，且 `lessons/MISTAKES.md` 位于 `git rev-parse --show-toplevel` 输出目录下。
6. 通用资产未擅自改动：全局 `AGENTS.md` / 跨项目 skill / 项目 `AGENTS.md` 若无用户确认，本轮只应有落点建议，无改动；也不得 `git commit` / `git push`。
7. 脚本自身行为：`python3 <本 skill 根>/tests/test_mistake_review.py` 全绿——它锁住 seen 去重、下一个台账编号、规则可判定性、退出码口径与硬防护判定，改 `scripts/mistake_review.py` 或 `scripts/guard_target.py` 后必须跑。

## 私服环境

**开工前先查 remote 指向**（`git remote get-url origin`）：remote 明显指向 github / gitee 时按正常流程走；指向内网或非 github·gitee 域名时，再读 [references/private-env.md](references/private-env.md) 做二次探查与降级。私服下:

- 写/改 `lessons/MISTAKES.md`、`lessons/L-<NNNN>.md`、项目 `AGENTS.md` 的「已提升的硬规则」是本地文件操作,照常进行（已在本地白名单内）。
- 项目 `AGENTS.md`：**落笔前先拿人确认**（分流要求：通用资产不自动改），落笔本身属本地文件操作，故同样列入本地白名单。
- 全局 全局约定文件：同样**须经人确认后**才落笔，且正文须去工具化 / 去项目化。
- 禁止 `git commit`、`git push`、`git push --tags`。记录只落在工作区文件里，由人 review 后自行提交（守卫脚本 `scripts/check_remote.py`）。