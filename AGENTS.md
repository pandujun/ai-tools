## Skill 配置

### 问题跟踪

问题记录在 `pandujun/ai-tools` 仓库的 GitHub Issues 中，使用 `gh` 命令行管理。详见 `docs/agents/issue-tracker.md`。

### 领域文档

采用单上下文布局。详见 `docs/agents/domain.md`。

## Skill 测试与评测

给 skill 写测试前先按下表选位置，不要放到 `skills/workspace/` 子目录或 `/tmp`：

| 测什么 | 写在哪里 | 说明 |
| --- | --- | --- |
| 评测用例定义：提示词、预期输出、断言 | `skills/<skill>/evals/evals.json` | 按 `skill-creator` 的评测用例格式；长期资产，进版本库 |
| 评测运行产物与报告：某次迭代的执行结果、评分、快照 | `skills/<skill>-workspace/iteration-<N>/` | 与 `skills/<skill>/` 同级，一个 skill 一个工作区。每次迭代一个 `iteration-N/`；内部按用例与配置分目录：`eval-<id>-<config>/`（`eval_metadata.json`、`outputs/`、`<config>/run-1/grading.json` 等），迭代根放 `grade.py`、`benchmark.json`、`benchmark.md`、`review.html` |
| 确定性单元测试：脚本、解析器、CLI 的自动化测试 | `skills/<skill>/tests/` | 如 `skills/lesson-capture/tests/test_mistake_review.py`，用 Python `unittest` 或项目约定跑 |
| 仓库工具脚本的测试 | `tools/pys/tests/` | 测 `tools/pys/*.py`，不属于单个 skill |

约定：

- 用例与运行产物分开：用例进 `skills/<skill>/evals/evals.json`（进版本库），某次跑出来的结果与临时仓库快照进 `skills/<skill>-workspace/`（不进版本库）。
- 工作区命名固定为 `skills/<skill>-workspace/`，就放在 skill 旁边的 `skills/` 下，一个 skill 一个；当前已有 16 个 skill 设有 `-workspace`（如 `dbx-mcp-workspace`、`setup-project-skills-workspace`）。不要再建 `skills/workspace/` 这类中间聚合目录，也不要用 `/tmp` 等临时目录存放评测结果。
- 评测运行目录里的 `<config>` 用 `with_skill` / `old_skill`（改进已有 skill 时对比旧版）或 `without_skill`（新建 skill 的未加载基线）；`grade.py` 要能重跑并复现 `grading.json` 与基准结果。
- `skills/*-workspace/` 已在 `.gitignore` 中整体忽略，评测产物不进版本库（fixture 与运行副本里常带嵌套 `.git`，提交会变成 gitlink）。需要长期保留的结论写进 `benchmark.md` 或 issue；`__pycache__`、`.pyc` 等缓存同样不提交。
- 测试一个 skill 时按类型组合：行为评测走 `evals/evals.json` + `skills/<skill>-workspace/`，脚本逻辑用 `tests/` 里的单元测试；不要用单元测试代替 skill 行为评测。

## Skill 版本

- 每个 skill 的 `SKILL.md` frontmatter 用 `metadata.version`（semver）记录版本号：

  ```yaml
  metadata:
    version: 1.0.0
  ```
- 改动 skill 的行为、模板或约定时同步递增版本号（措辞修订用 patch，行为/输出变化用 minor，破坏性变更用 major）。
- 例外：外部锁定来源的 skill（`skills-lock.json` 中的 `skill-creator`、`writing-for-agents`）不写版本号，以免破坏上游哈希校验；IDE 自带的 `ij-debugger` 版本由其 `metadata.json` 与插件管理，同样不写进 frontmatter。

## Skill 语言模块

- 语言无关的流程写在 `SKILL.md`；Java / Python 等栈相关内容放 `references/lang/<lang>.md`（当前 `java.md`、`python.md`），`SKILL.md` 保留语言判定表并明确「只读命中项目语言的那一份，不要两个都读」。
- 判定信号：Java 看 `pom.xml` / `build.gradle(.kts)` / `*.java`；Python 看 `pyproject.toml` / `requirements*.txt` / `setup.py` / `*.py`。多语言仓库按本次任务涉及的文件选，判定不了先问用户。
- 验证类规则按语言写进语言模块：Java 模块沿用「MCP 优先，命令兜底」（`mcp__magpie__idea__*` → `./mvnw` / `./gradlew`）；Python 模块以项目声明的环境与工具链为主（`uv/poetry/pdm/venv`、`pytest`、`ruff`、`mypy/pyright`），会话暴露且可用时可选先用 IDE MCP。
