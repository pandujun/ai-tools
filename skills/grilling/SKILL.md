---
name: grilling
description: Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'grill' trigger phrases.
metadata:
  version: 1.1.0
---

Interview the user relentlessly until you reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Ask the whole frontier in one round: number each question and give your recommended answer. Then wait for the user's answers before the next round.

Format a round like so:

```
❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q2** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

Word each question so "yes" accepts your recommended answer.

Each round the user answers reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one.

Cap the interview: at most 5 rounds. Stop and summarize when the frontier is empty or the user says stop at any point. If you hit the round cap with open items, stop there too: summarize what is settled and what is still open, then ask whether to continue or wrap up. Never leave questions hanging and never re-ask what the user already answered.

Finding _facts_ is your job, never the user's. When a frontier question needs a fact from the environment (filesystem, tools, etc.), dispatch a sub-agent with a fresh context window to find it if the host supports independent sub-agents; otherwise batch the lookups in the current session and tell the user you're doing so. Don't ask the user for anything you could look up yourself. The _decisions_ are the user's: put each to them and wait.

Do not act until the user confirms you have reached a shared understanding: no edits, no scaffolding, no implementation, no file writes — the output of this skill is the conversation itself. 组合场景例外：当本 skill 作为下层原语被文档类 skill 调用（例如 `design-grill` 搭配 `domain-modeling`），术语表 / ADR 的写入由该组合流程按「先提议、展示拟写入内容、经用户确认后再写」的纪律负责，不属于违背本条。

## 语言模块

问题内容落到具体技术栈时，按仓库语言读对应模块（只读命中语言的模块）：

| 语言 | 判定信号 | 模块 |
| --- | --- | --- |
| Java | `pom.xml`、`build.gradle(.kts)`、`*.java` | [references/lang/java.md](references/lang/java.md) |
| Python | `pyproject.toml`、`requirements*.txt`、`setup.py`、`*.py` | [references/lang/python.md](references/lang/python.md) |

模块里是该语言的取证线索（依赖清单、配置文件、事务/分层关注点），用来让问题与推荐答案落在真实语境里；事实用真实源码与配置说话，不凭框架经验替用户拍板。逐题提问、编号、每题附推荐答案的节奏不变。

不依赖 slash 命令、commit 或 MCP：取证用当前宿主已有的读文件 / 搜索 / 命令能力，缺能力时如实降级并说明。

The session is done when the frontier is empty — every branch of the design tree visited, every fact looked up, nothing left silently assumed — or when the 5-round cap or the user's stop lands first; in the latter case summarize the settled and open items rather than pretending closure. Do not act on the code until the user confirms you have reached a shared understanding.
