# ai-tools

可复用的 AI 开发工具集合。当前包含 Agent skill、全局工作约定模板，以及管理本地化后的 skill（从 GitHub 公开仓库拉取、更新受管理的 skill）并同步到 DSH 的工具；后续的 hook 等其他工具也放在本仓库。

## 仓库结构

```
.
├── agents/
│   └── global_agents.md    全局工作约定模板（供分发到 ~/.dsh/AGENTS.md）
├── skills/                 每个子目录是一个 skill，入口是 SKILL.md
│   ├── lesson-capture/     本仓库自研的 skill（不进锁文件）
│   ├── ij-debugger/        IntelliJ IDEA 插件随附、本地保存的 skill（不进锁文件）
│   └── <name>/             本地化后的 skill 或受锁文件管理的上游 skill
├── tools/pys/
│   ├── skills.py           拉取 / 更新 skill 的 CLI（直接运行进交互菜单）
│   ├── dsh_sync.py         把 skills/ 同步到 DSH 的 CLI（直接运行进交互菜单）
│   └── tests/              两个 CLI 的测试
├── skills-lock.json        受管理 skill 的来源、commit 与文件哈希（仅 skill-creator、writing-for-agents）
├── GLOSSARY.md             领域术语（skill、source、ref、pinned commit…）
├── AGENTS.md               Agent 工作约定（issue tracker、domain docs 指向）
├── MISTAKES.md             错题本
└── docs/agents/            issue tracker 与 domain docs 的消费规则
```

顶层按类别划分：`agents/` 放供其他项目使用的全局工作约定模板，`skills/` 放 skill；后续新增的 hook 等其他工具在仓库根下各占一个独立目录（如 `hooks/`），与 `skills/` 并列；配套脚本放 `tools/`。

## 全局工作约定模板

`agents/global_agents.md` 是给其他项目使用的全局工作约定模板，不适用于本仓库自身；本仓库的约定只看根目录 `AGENTS.md`。模板涵盖适用范围与优先级、先问再做、改动纪律、安全红线、文档维护、工作方式、输出与代码风格。DSH 实际加载 `~/.dsh/AGENTS.md`，模板改动后由维护者分发到该路径才生效；`dsh_sync.py` 只同步 `skills/`，不处理此文件。

模板内写明：项目/目录级 `AGENTS.md` 更具体时优先，可加严但不得放宽模板的安全红线和「先问再做」。「先问再做」是模板中所有要求先向用户确认的情形的统称，必须问的最低清单集中在模板的同名章节。

## 环境要求

- Python 3.9+，只用标准库，无需安装依赖。
- macOS 上优先用 `/usr/bin/python3`。Homebrew 的 Python 默认 CA 文件常缺失，会报 `CERTIFICATE_VERIFY_FAILED`（见「常见问题」）。
- 两个脚本的 shebang 指向 `/usr/bin/python3` 且带可执行位，可 `./tools/pys/skills.py`、`./tools/pys/dsh_sync.py` 直接运行。
- 可选：环境变量 `GITHUB_TOKEN`，只从环境变量读取，不写入任何文件。

## 拉取与更新 skill

命令在仓库根执行，`skills-lock.json` 与 `skills/` 都相对仓库根。

```bash
# 交互菜单（不带子命令时进入）
/usr/bin/python3 tools/pys/skills.py

# 安装（一次可装多个）
/usr/bin/python3 tools/pys/skills.py add https://github.com/mattpocock/skills tdd grilling

# 查看状态：clean / modified / missing
/usr/bin/python3 tools/pys/skills.py list

# 检查与更新
/usr/bin/python3 tools/pys/skills.py update --check    # 只报告，不写入
/usr/bin/python3 tools/pys/skills.py update            # 更新全部
/usr/bin/python3 tools/pys/skills.py update tdd        # 只更新指定

# 移除（删目录并清记录）
/usr/bin/python3 tools/pys/skills.py remove tdd
```

交互菜单用编号选择操作，输入 `0` 退出；安装时按提示逐项输入仓库、skill 名、ref 与目标目录，留空取默认值，输入 `q` 返回菜单。Y/N 确认提示里大写字母是默认值（如 `[y/N]` 回车为否、`[Y/n]` 回车为是），只接受 `y`/`n`，其他输入会重问。命令行方式与交互菜单共用同一套 `add` / `update` / `list` / `remove` 实现。

`repo` 支持 `https://github.com/owner/repo[.git]`、`git@github.com:owner/repo.git`、`github.com/owner/repo`、`owner/repo`。仅支持 GitHub。

### add 的参数

| 参数 | 作用 |
| --- | --- |
| `--ref <branch\|tag\|commit>` | 固定版本；省略时跟随默认分支，并把分支名记进锁文件 |
| `--path <仓库内路径>` | 同名 skill 不唯一或需精确指定时使用，只能配单个 skill 名 |
| `--target <目录>` | 复制到相对当前目录的哪个位置，默认 `skills/` |
| `--force` | 目标已存在且非本工具管理、或已被本地修改时强制覆盖 |

同源再次 `add` 等同原地刷新：沿用记录里的 ref 与目标目录，本地干净且上游没变时输出 `unchanged`；异源同名直接拒绝，需先 `remove`。

skill 的定位方式：扫描仓库内所有 `SKILL.md`，先按目录名匹配，未命中再读 frontmatter 的 `name`；仍不唯一则报错并要求 `--path`。复制范围是 skill 整个目录（`SKILL.md`、`scripts/`、`references/`、`agents/` 等），保留可执行位，跳过 `.git`、`__pycache__`、`.DS_Store` 和符号链接、submodule。

### update 的行为

- 记录里的 ref 解析到最新 commit；与锁文件一致且本地干净则输出 `unchanged`，不重复下载。
- 本地文件与锁文件哈希不一致时默认拒绝，列出差异文件，退出码 2；确认丢弃本地改动再加 `--force`。
- 目录整个缺失时同样按本地改动处理，`--force` 会按记录的 commit 恢复，输出 `restored`。
- 单个 skill 拉取或写入失败只跳过它，其余继续，最后以退出码 2 汇总。

### 退出码

| 码 | 含义 |
| --- | --- |
| 0 | 成功 |
| 1 | 用法、地址解析、网络或证书错误 |
| 2 | 拒绝执行：本地有改动、目标被占用、异源重装、未知 skill 名 |

## 锁文件

`skills-lock.json` 只记录受管理的 skill（当前为 `skill-creator`、`writing-for-agents`）的来源与文件哈希，`update` 和 `list` 都依赖它；其余 skill 不在此文件里，对它们执行 `update`/`remove` 会报 `not a managed skill`。

```json
{
  "version": 1,
  "skills": {
    "tdd": {
      "source": "https://github.com/mattpocock/skills",
      "ref": "main",
      "commit": "6634aff3416b6cd9cc6ac825ab68349096ff35eb",
      "path": "skills/engineering/tdd",
      "target": "skills",
      "files": { "SKILL.md": "<sha256>", "agents/openai.yaml": "<sha256>" }
    }
  }
}
```

`path` 是 skill 在上游仓库里的目录，`target` 是本地落点（相对仓库根）。手工删除 skill 目录后 `list` 显示 `missing`，`update --check` 报 `needs repair`；`update` 会把它当作本地改动拒绝，加 `--force` 按锁文件里的 commit 恢复，输出 `restored`。

## 当前包含的 skill

当前共 21 个 skill。`skills-lock.json` 只保留 2 个未改动的元 skill 版本锁：`skill-creator`（来自 `anthropics/skills`）与 `writing-for-agents`（来自 `mattpocock/skills`）。其余 19 个不再受锁文件管理：

- 本仓库自研：`lesson-capture`、`dbx-mcp`。
- 由 `mattpocock/skills` 本地化为 DSH + Java 版：15 个，含改名后的 `route-flow`、`design-grill`、`deep-module-report`、`setup-project-skills`。
- `find-skills`：来自 `vercel-labs/skills`，未做本地化改动，原样保存在仓库本地、不进锁文件。
- `ij-debugger`：IDEA 插件随附（IntelliJ Debugger MCP skill，目录里带 `.intellij-bundled-skill` 标记），仓库本地保存、不锁文件。

| Skill | 用途 |
| --- | --- |
| `code-review` | 从固定点（commit/branch/tag/merge-base）起审查改动，分标准与规格两路；本地化补充 Java/Spring 检查点与静态检查工具 |
| `codebase-design` | 设计深模块的共享词汇：接口、接缝、可测试性；本地化补充 Java/Spring 示例 |
| `dbx-mcp` | 通过 DBX MCP 查询数据库、看表结构、执行 SQL 的固定流程与错误恢复 |
| `deep-module-report` | 扫描可深化的位置，产出可视化 HTML 报告，再对选中的候选追问式打磨；本地化补充 Java/Spring Boot 多模块说明与 DSH `skill` 工具加载语义 |
| `design-grill` | 追问式打磨方案与设计，同时产出 ADR 与术语表；DSH 下用 `skill` 工具加载 `grilling` 与 `domain-modeling` |
| `diagnosing-bugs` | 疑难 bug 与性能回退的诊断循环；本地化补充 Java/Spring Boot 反馈回路（IDEA MCP 构建/运行、JUnit、Testcontainers、Actuator，命令兜底）与 DBX `dbx_explain_query` 优先 |
| `domain-modeling` | 建立与打磨领域模型，维护 GLOSSARY.md 与 ADR；本地化补充 Java 领域术语示例与 Maven/Gradle 多 module 约定 |
| `find-skills` | 发现、搜索并安装 agent skill（`npx skills`）；更新前必须经用户确认 |
| `grilling` | 就一个方案、决策或想法持续追问，直到达成共识；本地化补充 DSH + Java 取证说明 |
| `ij-debugger` | 用 IDE 的 MCP 工具做程序化调试：断点与 logpoint、暂停与逐步、表达式求值、断点清理纪律；本地化补充 DSH 工具名前缀与 Java/Spring 运行时调试说明 |
| `implement` | 按 spec 或工单实施；本地化改用 DSH `skill` 工具加载 `tdd`/`code-review`，验证统一走「IDEA MCP 优先，Maven/Gradle 命令兜底」 |
| `lesson-capture` | 任务收尾复盘，维护 MISTAKES.md 错题本 |
| `prototype` | 为回答设计问题而写一次性原型；本地化区分 Java 行为（事务、计算精度）须用真实 Java 原型或测试验证 |
| `retro` | 对一次编码会话做回顾；本地化改用 DSH `skill` 工具加载 `writing-for-agents` |
| `route-flow` | 按当前处境推荐该用哪个 skill 或流程（DSH + Java 开发路由） |
| `setup-project-skills` | 为本仓库配置 issue tracker、triage 标签、domain docs、项目级原型偏好（`docs/agents/prototype-preferences.md`）；可重复运行，保留已有配置；已本地化为 DSH 版，不再受锁文件管理 |
| `skill-creator` | 新建、改进 skill，跑 eval 与 benchmark，优化 description 触发准确率；保留上游版本锁，未本地化 |
| `tdd` | 测试驱动开发：red → green 循环，重构留到审查阶段；本地化补充 JUnit 5/AssertJ/Mockito、DSH `skill` 工具用法与 MCP 优先的验证路径 |
| `to-spec` | 把当前对话整理成 spec 并发到 issue tracker；本地化补充 Java/Spring Boot 说明 |
| `to-tickets` | 把计划或 spec 拆成带依赖的 tracer-bullet 工单；本地化补充多 module 切分与 `setup-project-skills` 加载提示 |
| `writing-for-agents` | 写给 Agent 看的文档：skill、AGENTS.md、CLAUDE.md；保留上游版本锁，未本地化 |

## 在 DSH 中使用

DSH 从 `~/.dsh/skills/<name>/` 加载 skill，本仓库的 `skills/` 是源码目录。用 `dsh_sync.py` 同步，它会逐文件比对并分类报告：

命令可在任意目录执行：脚本按自身位置定位仓库根，`--target` 之外的路径都与当前目录无关。

```bash
# 交互菜单：1 预览（只报告，不写入）/ 2 同步（写入），不带参数时进入
/usr/bin/python3 tools/pys/dsh_sync.py

# 同步全部（默认目标 ~/.dsh/skills）
/usr/bin/python3 tools/pys/dsh_sync.py

# 只报告，不写入
/usr/bin/python3 tools/pys/dsh_sync.py --check

# 只同步指定 skill
/usr/bin/python3 tools/pys/dsh_sync.py tdd grilling
```

交互菜单里目标目录与 skill 名都可留空取默认（目标默认为 `~/.dsh/skills`，skill 留空同步全部），输入 `q` 返回菜单。带命令行参数运行时仍按原命令行方式执行。

每行开头是判定结果：

| 结果 | 含义 | 是否写入 |
| --- | --- | --- |
| `new` | 目标目录里没有 | 复制整个 skill 目录 |
| `updated` | 有差异，下面缩进列出 `~` 改动、`+` 新增、`-` 目标里多出的文件 | 整体替换成仓库内容 |
| `skipped` | 文件内容与可执行位都一致；或目标是指向源目录的软链 | 不写 |
| `skipped` + 原因 | 目标被占用（软链指向别处、目标不是目录） | 不写，退出码 2 |

同步范围是 skill 整个目录，排除 `.git`、`__pycache__`、`.DS_Store`、`*-workspace` 运行时目录和符号链接。目标目录里本仓库没有的 skill（例如只在 DSH 里安装、仓库未保存的其他 skill）只列在「仅 DSH 有」一行，不删除。

`--target <目录>` 换目标目录，`--force` 把占用目标的软链或普通文件换成实体目录。退出码与 `skills.py` 一致：0 成功，1 用法或文件错误，2 有 skill 被跳过。

## 验证

```bash
# 全部用例（29 个）：11 个真实 GitHub 集成用例 + 12 个离线边界用例 + 6 个交互边界用例
GITHUB_TOKEN="$(gh auth token)" /usr/bin/python3 tools/pys/tests/test_skills.py

# 只跑不联网的边界用例
/usr/bin/python3 -m unittest -v tools.pys.tests.test_skills.OfflineBoundaryTests

# DSH 同步脚本的离线用例（18 个）：9 个命令行用例 + 9 个交互用例（不读写 ~/.dsh/skills）
/usr/bin/python3 tools/pys/tests/test_dsh_sync.py
```

集成用例在临时目录里铺一份最小项目副本再跑，不会改动本仓库的 `skills/` 与锁文件。`SKILLS_TEST_PYTHON` 指定子进程用哪个解释器（默认 `/usr/bin/python3`），因为本机 Homebrew Python 的证书链不可用。

错题本复盘：

```bash
/usr/bin/python3 skills/lesson-capture/scripts/mistake_review.py MISTAKES.md

# 复盘脚本用例（30 个）
/usr/bin/python3 -B skills/lesson-capture/tests/test_mistake_review.py
```

## 常见问题

**`error: GitHub API 限额已用尽`**

匿名限额 60 次/小时/IP，`add` 与 `update` 每个仓库要消耗数次。设 `GITHUB_TOKEN` 提到 5000 次/小时：

```bash
export GITHUB_TOKEN="$(gh auth token)"
```

**`CERTIFICATE_VERIFY_FAILED: unable to get local issuer certificate`**

Homebrew Python 的默认 CA 文件 `/Library/Frameworks/Python.framework/Versions/3.12/etc/openssl/cert.pem` 缺失，任何 HTTPS 都会失败。改用 `/usr/bin/python3`（Apple 自带，用 `/etc/ssl/cert.pem`），或把 `SSL_CERT_FILE` 指向一个有效的 PEM。脚本不会关闭证书校验。

`skills.py` 遇到这个错误会直接打出 `hint:` 一行，说明该换哪个解释器，不用回来翻本节。

**`skill 名 X 在仓库里不唯一`**

同一仓库里存在多个同名 `SKILL.md`，用 `--path` 指定目录。

**`skipped X: local changes in ...`**

该 skill 目录被本地改过，与锁文件哈希不符。确认丢弃改动后加 `--force`。

## 约定

- 新增或修改 skill 走 `skills/<name>/SKILL.md`，frontmatter 至少包含 `name` 与 `description`。
- Java 验证统一「**MCP 优先，命令兜底**」：构建、静态检查、跑测试、启动服务、运行时调试先使用会话暴露的 IDE MCP（DSH 中为 `mcp__magpie__idea__*`：`build_project`、`get_file_problems` / `lint_files`、`get_run_configurations` → `execute_run_configuration`、`xdebug_*`），MCP 未暴露、调用失败或必须用命令行特性时才回退到 `./mvnw` / `./gradlew` / `mvn` / `gradle`，并说明降级原因。只覆盖真正执行构建 / 测试 / 运行 / 调试的 skill：`implement`、`tdd`、`diagnosing-bugs`、`code-review`、`route-flow`；纯讨论或设计类（`grilling`、`design-grill`、`prototype`、`retro` 等）不写这条。
- 上游拉取的 skill 不要直接改；需要定制时先 `remove` 再以新来源维护，或在 `--target` 的独立目录里派生。本地化后的 skill 与 `find-skills` 都不在锁文件里，`remove` 与 `update` 都作用不到，按仓库本地内容维护；`ij-debugger` 例外：它由 IDEA 插件随附、仓库本地保存，同样不在锁文件里。
- 本仓库的约定见 `AGENTS.md`；`agents/global_agents.md` 是给其他项目用的全局工作约定模板，不约束本仓库，术语见 `GLOSSARY.md`，踩过的坑见 `MISTAKES.md`。
- CI 只跑 gitleaks 密钥扫描。
