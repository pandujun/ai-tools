---
name: init-project
description: 初始化 Agent/RAG 项目的 v0.1 最小可运营骨架：按 mode（nano/minimal/standard）生成 AGENTS.md、单一来源 docs、lessons 账本契约、evals 目录、校验脚本与对应平台 CI，并探测托管平台决定 CODEOWNERS 与 CI 落点。用户说「初始化 AI 项目骨架」「创建 v0.1 骨架」「init 一个项目骨架」「scaffold agent/rag project」「bootstrap a project」时使用。
metadata:
  version: 0.1.0
  owner: pan
---

# init-project：生成 Agent/RAG 项目骨架

给 3—10 人的 Agent / RAG 项目生成一套**最小可运营**骨架：能跑校验、能记账本、能挂评测、CI 一上来就有门禁。产出的每个文件都来自本 skill `assets/` 下的真源，不要临场另写一版。

## 什么时候用

两种入口：

- **新项目**：目标目录还没有骨架，直接生成整套。
- **存量项目**：已有 `AGENTS.md` 和一套自有治理，加 `--adopt` 把冲突文件迁进 `.tmp/` 备份后按新档位重建骨架，见「存量项目接入」。

以下情况**先问再做**：

- 目标是 monorepo → v0.1 不支持，让人选一个包目录再跑。
- 存量项目要回填并退役旧体系 → 属人工决策：`--adopt` 只做「迁进备份 + 重建」，回填条目与删除备份都要人确认（见「存量项目接入」）。

## 不做什么

不伪造业务内容（未知处写 `TODO(owner): ...`）；不默认全量开启（mode 定基线，`--with-*` 只加不减）；不创建无内容空目录（需要的留 `.gitkeep`）；不覆盖已有文件（除非 `--force`）；不依赖远端仓库、不 clone、不 push；v0.1 不支持 monorepo；不预生成 lesson 条目；不猜测平台（探不到就 exit 2）；ignore 规则只写锚定到仓库根的路径，不写裸文件名（会把同名文件一起吞掉）；不改动 `.gitignore` 管理块以外的内容；不自动删除、移动或改名任何已有文件；唯一会从工作区移除文件的路径是显式 `--prune`，且移除前先挪进 `.tmp/` 备份（`--adopt` 只补缺失，旧体系退役由人确认）。

## 输入参数

| 参数 | 说明 | 默认 |
|---|---|---|
| `--target` | 目标目录，不存在则创建 | 必填 |
| `--name` | 项目名，渲染进 AGENTS.md / 文档 | 目录名 |
| `--type` | `AGENT` \| `RAG` \| `HYBRID` \| `PLAIN`（大小写均可） | 交互提问；非交互按 `AGENT` |
| `--owner` | `@org` 或 `@org/team` 或 email；不传则不生成 CODEOWNERS——写进 CODEOWNERS 的 `TODO(owner)` 不是合法 owner，规则会静默失效 | `TODO(owner)` |
| `--mode` | `NANO` \| `MINIMAL` \| `STANDARD`（大小写均可） | 交互提问，默认取 `PLAIN`→`NANO`、其余→`MINIMAL` |
| `--platform` | `github` \| `gitlab` \| `gitee` \| `gitea` \| `other` | 按探测阶梯推断 |
| `--ci` | `github-actions` \| `gitlab-ci` \| `gitee-go` \| `none` | 按 platform |
| `--with-ci` `--with-evals` `--with-contracts` `--with-prompts` `--with-knowledge` `--with-cards` | 增量开关 | 关 |
| `--gitignore` | `commit` \| `ignore` \| `none`：生成物是否让 git 忽略 | 交互提问，默认 `commit` |
| `--dry-run` | 只打印计划 | 关 |
| `--force` | 覆盖冲突文件，逐行打印 `OVERWRITE path` | 关 |
| `--upgrade` | 按 `.bootstrap.json` 只补新增，不改已有文件；骨架文件集只按本次档位算，不并入旧骨架清单（旧骨架多出来的文件默认不删不改，只打 WARN 列出待人工退役；加 `--prune` 才按这份清单移除）（例外：`.bootstrap.json`、`AGENTS.md` 的资产地图区；已有内容里档位文字过期只打 WARN，不覆盖） | 关 |
| `--adopt` | 存量项目接入：冲突文件原样迁进 `.tmp/<时间戳>/` 备份后按新档位重建整套骨架，回填后人工确认删备份；不要求 `.bootstrap.json`；与 `--force` / `--upgrade` / `--prune` 互斥 | 关 |
| `--prune` | 配合 `--upgrade`：把上一条 WARN 列出的旧骨架遗留文件挪进 `.tmp/<时间戳>/` 备份后从工作区移除，逐行打印 `PRUNE rel`；备份留着，确认无误再删 `.tmp/`；不配 `--upgrade` 直接 exit 1 | 关 |

## mode 矩阵：基线 + 增量

mode 决定基线，`--with-*` 只能增量叠加，不能减法。

档位与类型是软绑定：不传 `--mode` 时按 `--type` 取默认档位（`PLAIN`→`NANO`，`AGENT`/`RAG`/`HYBRID`→`MINIMAL`），非交互环境直接用该默认并打 NOTE，汇总行标「（--type 默认）」。显式 `--mode` 永远优先；`--upgrade` 沿用 manifest 里的档位，不因类型变化而改动。不做硬绑定——普通项目也可能要 `STANDARD` 的 evals 与契约测试，按类型封顶只会挡路。

不传 `--mode` 时会问一次，每档说明「比上一档多出什么」，并标出当前类型对应的默认档位：

```
骨架档位？（决定生成多少治理文件；只能往上加，不能往下减）
  1) NANO     —— 最少：AGENTS.md（规范 + 禁止事项 + 资产地图路由）、docs/verification.md（命令真源）、lessons/README.md、2 个校验脚本、平台 CI；单人 + DSH 够用，但没有评测基准  ← 当前类型默认
  2) MINIMAL  —— nano + 协作治理：CODEOWNERS、PROJECT_STATE（当前状态）、DECISIONS（决策台账）、platform-limits、runbooks；多人或长期演进需要留痕，仍无评测基准
  3) STANDARD —— minimal + 工程化：SECURITY、ARCHITECTURE、memory-map、skills、specs 模板、evals（cases/graders/baselines 基准）、契约与 smoke 脚本
选择 [1=NANO]:
```

可输序号，也可直接输档位名（`NANO` / `MINIMAL` / `STANDARD`，大小写不敏感）。CLI 侧同样大小写不敏感，manifest 统一记小写。

| 内容 | nano | minimal | standard |
|---|---|---|---|
| `AGENTS.md`、`docs/verification.md`、`lessons/README.md`、`.bootstrap.json` | ✓ | ✓ | ✓ |
| `scripts/validate_assets.py`、`scripts/check_ledger_schema.py` | ✓ | ✓ | ✓ |
| 对应平台 CI | ✓ | ✓ | ✓ |
| `CODEOWNERS`（按平台，需传 `--owner`） | | ✓ | ✓ |
| `docs/PROJECT_STATE.md`、`docs/DECISIONS.md`、`docs/platform-limits.md`、`docs/runbooks/README.md` | | ✓ | ✓ |
| `SECURITY.md`、`docs/PROJECT_STATE.log.md`、`docs/ARCHITECTURE.md`、`docs/product.md`、`docs/memory-map.md`、`docs/skills.md`、`docs/runbooks/lessons-retro.md` | | | ✓ |
| `docs/specs/_template/{prd,design,status}.md` | | | ✓ |
| `evals/README.md` + `evals/{cases,graders,baselines,results}/.gitkeep` | | | ✓ |
| `scripts/check_contracts.py`（`--with-contracts` / `--with-cards` 时各档都生成）、`scripts/run_eval_smoke.py` | | | ✓ |

`standard` 隐含 evals；`--with-evals` 幂等。`nano` / `minimal` 传 `--with-evals` 报错（eval 需要 standard 模式）。

`--with-contracts` 是增量开关：`standard` 默认只给 `contracts/README.md`（讲契约怎么写），传开关才带示例 schema。`--with-cards` 隐含 `--with-contracts`——card 里声明的工具必须在 `contracts/` 下有契约，否则 `check_contracts.py` 当场报错。

CI 与 `docs/verification.md` 里跑哪些脚本随档位与开关变：`check_contracts.py` 只在它真的生成时进 CI，`run_eval_smoke.py` 只在 `standard` 进 CI。少跑一步，也不能让 CI 首跑就因为找不到脚本变红。

`--with-knowledge`：`--type rag` 自动建 `knowledge/`；`hybrid` 需显式传；`agent` / `plain` 传了报错。

`--type` 只影响两处：`AGENTS.md` 与 `docs/product.md` 里的类型描述，以及 `knowledge/` 的门槛。跟 LLM 无关的普通开发项目传 `--type PLAIN`，渲染为「普通软件项目」，其余产物完全一致。

## 选哪种类型：`--type`

不传 `--type` 时会问一次，每项都带「选它意味着什么」，避免只给名字让人猜：

```
这是什么类型的项目？（决定 AGENTS.md 的类型描述、要不要建 knowledge/、默认档位）
问的是产品本身是什么，不是用什么工具开发——用 DSH 开发一个普通服务，仍选 PLAIN。
  1) AGENT  —— 有 LLM 调用（对话、工具调用、代码生成），但不靠检索喂上下文
  2) RAG    —— 主要靠向量检索喂上下文；自动建 knowledge/ 放语料与索引说明
  3) HYBRID —— Agent 编排 + 检索都用；knowledge/ 需显式传 --with-knowledge 才建
  4) PLAIN  —— 跟 LLM 无关的普通软件项目；默认档位降到 nano
选择 [1=AGENT]:
```

可输序号，也可直接输类型名（`AGENT` / `RAG` / `HYBRID` / `PLAIN`，大小写不敏感）。`--upgrade` 从 `.bootstrap.json` 取值，不重新提问。CLI 侧同样大小写不敏感：`--type PLAIN` 与 `--type plain` 等价，manifest 统一记小写。

选错的代价只在描述层面（`AGENTS.md` / `docs/product.md` 写着「Agent 项目」而实际不是），改一处文字即可；类型不会因为选错而多生成或少生成文件——`RAG` 自动建 `knowledge/` 是唯一例外。

**类型描述的是产品，不是开发方式。** 用 DSH 开发一个普通 Web 服务，产品仍是 `PLAIN`；「谁在写代码」不影响骨架内容——骨架本来就是给 DSH 读的协作契约。想让 DSH 在这个仓库里长期干活，要调的是档位而不是类型：

| 场景 | 类型 | 档位 |
|---|---|---|
| 只想让 DSH 在这个仓库里改代码、跑测试 | `PLAIN` | `nano`（AGENTS.md + verification.md 就是协作核心） |
| 多人协作，要留决策记录与当前状态 | `PLAIN` | `minimal` |
| 还要写项目级 skill（落宿主的项目级 skill 根，如 `.agents/skills`）、要 spec 模板与 evals | `PLAIN` | `standard` |

`--with-cards` / `--with-prompts` / `--with-contracts` 是给 AI 产品用的产物，普通项目不必开。

## 生成物要不要忽略：`--gitignore`

执行时会问一次，也可以显式传参（非交互环境直接按 `commit` 走并打 NOTE）：

```
生成物要不要让 git 忽略？
  1) 不忽略，全部入库（推荐）：CI / CODEOWNERS / .bootstrap.json 不入库即静默失效
  2) 忽略：写进 .git/info/exclude（本地叠加层，不入库），跨机器需 dsh-sync-all 类插件同步
  3) 都不加：只生成文件，不碰任何 ignore 配置
```

| 取值 | 行为 | 代价 |
|---|---|---|
| `commit`（推荐） | 骨架全部入库；根 `.gitignore` 追加一段「init-project 管理块」，只忽略运行产物（`__pycache__`、`.venv`、`.env`、`evals/results/*`、`knowledge/raw/`）。已有 `.gitignore` 只追加/原位替换该块，块外内容不动 | 无 |
| `ignore` | 把所有生成路径写进 `.git/info/exclude`（要求目标是 git 仓库，否则 exit 1） | 文件不入库：别人克隆后看不到，CI 与 CODEOWNERS 也不进远端；跨机器同步需 `dsh-sync-all` 类插件 |
| `none` | 不碰任何 ignore 配置 | 同上，且连本地忽略也没有 |

**条目一律以 `/` 锚定仓库根。** 裸文件名（如 `AGENTS.md`）按 gitignore 语义匹配任意层级，会把 `assets/AGENTS.md` 这类同名文件一起吞掉；脚本对每条规则校验锚定，未锚定直接报内部错误退出。

**`.gitignore` 不是骨架文件，永不被 exclude。** 它只是用户文件上的一段管理块，一旦被忽略，`git add` 会静默跳过它，规则就永远进不了库。`ignore` 模式遇到历史版本误写的 `/.gitignore` 会删掉该行并打印 `- /.gitignore`；`commit` 模式则把 `.gitignore` 与 `.bootstrap.json`、`AGENTS.md`、该平台 CI 文件一起用 `git check-ignore` 体检——被已有规则吞掉时打 WARN（不阻断），因为关键文件不入库等于没有门禁。

## 存量项目接入：`--adopt`

存量项目已有 `AGENTS.md` 和一套自有治理时，默认流程是错的入口：冲突直接 exit 1 且一个文件都不写，旧内容留着、新骨架进不来。`--adopt` 的处理是**把冲突文件原样迁进备份，再按新档位重建整套骨架**：旧内容不会丢，新骨架一次成型且当场可验证。

```bash
python3 scripts/init_project.py --target . --mode minimal --platform github --adopt
```

- 已存在的文件逐行 `MOVE <rel> -> .tmp/<时间戳>/<rel>` 迁进备份（不是删除），缺失的文件照常 `CREATE`；退出码 0。
- 备份目录写进 `.git/info/exclude`（不碰 `.gitignore`），避免它变成第二真源或误入提交。
- 不要求 `.bootstrap.json`（存量项目本来就没有它），写完后会生成一份，供以后 `--upgrade` 用。
- 与 `--force` / `--upgrade` 互斥：`--adopt` 是迁移后重写，`--force` 是原位覆盖，两条路不能同时走。
- `--dry-run` 打印计划迁移与生成的文件，不落盘、不建备份目录。
- 自检校验的是本次重建出的骨架自有文件，所以 `validate_assets.py` 会实跑并通过——这正是迁移后重建优于「只补缺失」的地方：中间态就是可验证的。宿主仓库里的其它文件不参与：模板项目本身就全是 `{{PROJECT_NAME}}`、CI 里有 `${{ secrets.X }}`、既有文档引用占位符，都属合法内容，不该把 `--adopt` 判死。

### 先判定，再决定要不要生成

逐文件三分，不要整体二分：

| 判定 | 含义 | 动作 |
|---|---|---|
| 缺失且无承接者 | 骨架该有、仓库确实没有 | `--adopt` 直接补 |
| 缺失但职责已有承接者 | 职责已被旧文档承担，只是路径不同 | **不生成**，在承接处补一行指针 |
| 已存在且职责重叠 | 旧文件做的是同一件事 | 人审回填后退役旧文件 |

第二、三行机器判不出来（要读语义），是生成之后的人工步骤。职责已有承接者却再补一份新文件最坏：旧内容还在、新文件也有，同一个计数或门禁裂成两份，agent 不知道信哪个。

### 回填与退役

`--adopt` 一条命令完成「迁移 + 重建」，剩下的是回填和退役：

1. **先列存活清单**：把旧文件里必须保留的条目（红线摘要、禁止路径、人工批准清单、门禁命令、快慢回路）逐条列出来。这是后面的验收点，不能事后回忆；清单也放 `.tmp/`。
2. **跑 `--adopt`**：冲突文件逐行 `MOVE` 进 `.tmp/<时间戳>/`，骨架按新档位全量重建，`validate_assets.py` 当场通过——中间态就是可验证的，不用等回填完才知道骨架搭没搭对。
3. **回填**：把第 1 步的条目搬进新文件，`AGENTS.md` 的资产地图区要提到本次新建的 `docs/`，否则第 5 步会红。
4. **跑断言，确认没有漏条目**：清单每行一条 grep 正则（如 `^## 安全红线`、`人工批准清单`），存成 `.tmp/alive-checklist.txt`，回填后执行

   ```bash
   while IFS= read -r p; do [ -n "$p" ] && { grep -q -- "$p" AGENTS.md || echo "MISSING: $p"; }; done < .tmp/alive-checklist.txt
   ```

   无输出才算回填完成；有 `MISSING` 就回备份补，补齐再跑一次。这样「重建后缺条目」不再是静默的。
5. **再跑一次门禁**：`python scripts/validate_assets.py`。不通过就是回填漏了条目，最常见是资产地图没提到新文件。
6. **人工确认后才删备份**：把要删的清单列给人，确认后再 `rm -rf .tmp/<时间戳>/`；删前 `grep -rn '旧文件名'` 查引用，确认没有别处还指着它。备份是回填期间唯一的兜底——不靠 git 回滚：工作区常有未提交改动，锚点文件也未必已入库；放仓库内 `.tmp/`（而非 `/tmp`）才跟项目同生共死，写进 `.git/info/exclude` 才不会变成第二真源或误入提交。

`--adopt` 不删任何文件，也不打印删除命令：退役旧体系永远是人工确认后才做的事。

## platform × ci

| platform | 默认 ci | 允许的 ci |
|---|---|---|
| github | `github-actions` | `github-actions`, `none` |
| gitlab | `gitlab-ci` | `gitlab-ci`, `none` |
| gitee | `gitee-go` | `gitee-go`, `none` |
| gitea | `github-actions` | `github-actions`, `none` |
| other | `none` | `none` |

其余组合显式报错退出。`--ci none` 时 `--with-ci` 被忽略并 WARN。

产物落点：github / gitea → `.github/workflows/ci.yml`；gitlab → `.gitlab-ci.yml`；gitee → `.workflow/ci.yml`；`other` / `none` 不生成 CI。
CODEOWNERS：github → `CODEOWNERS`；gitlab → `.gitlab/CODEOWNERS`（头部注明需配合 MR Approval Rules）；gitee / gitea / other 不生成，由 `docs/platform-limits.md` 声明。

## 平台探测阶梯（命中即止）

1. 显式 `--platform`。
2. 目标目录已有 `.bootstrap.json` → 取其 `platform`（保证 `--upgrade` 一致）。
3. 已有 CI 产物：`.gitlab-ci.yml` → gitlab；`.workflow/` 或 `.gitee/` → gitee；`.github/workflows/*.yml` → github。
4. `git remote`：优先 `origin`；无 origin 且只有一个 remote 时用它；多个 remote 且无 origin → 报错。解析 host 查表：`github.com`→github、`gitlab.com`→gitlab、`gitee.com`→gitee；其余查 `$DSH_HOME/init-project.hosts.json`（未设则 `~/.dsh/init-project.hosts.json`），格式 `{"hosts": {"git.company.cn": "gitlab"}}`。映射文件不存在不算错误。
5. 全未命中 → 报错退出（exit 2），打印探测到的全部 remote URL、候选 `--platform` 值和可直接复制的修复命令。

**严禁默认 github。** 误判成 github 会生成 GitLab 完全忽略的 `CODEOWNERS`，属静默失效，比报错更糟。github 与 gitea 的 CI 产物路径相同、无法从文件推断：仅当 manifest 记为 gitea 或 host 映射指定 gitea 才判 gitea，否则判 github 并打印一行提示。

显式 `--platform` 与探测结果冲突时以显式值为准，打印 WARN 说明冲突来源。

**无论成功与否，输出必含一行** `DETECTED platform=<x> via <explicit|manifest|artifact:<path>|remote:<url>|hostmap>`；探测失败为 `via none`。

## 执行步骤

1. 解析参数；先判 `--adopt` 与 `--force` / `--upgrade` 是否互斥（exit 1），再判 `--prune`：与 `--adopt` 互斥、必须配 `--upgrade`，否则 exit 1——互斥与依赖检查都排在 `--upgrade` 的前置检查之前；`--upgrade` 时读 `.bootstrap.json`：缺失则提示先初始化并 exit 1；不支持降级（standard→minimal 报错）；`--adopt` 不读 manifest，存在时只打 WARN 提示应改用 `--upgrade`。
2. 确定 `--type`：显式值（大小写不敏感）> `--upgrade` 取 manifest > 交互提问 > 非交互按 `AGENT` 并打 NOTE。
3. 确定 `--mode`：显式值（大小写不敏感）> `--upgrade` 取 manifest（不支持降级）> 按类型默认值交互提问 > 非交互直接用该默认值并打 NOTE。
4. 校验档位与开关的合法性（如 `nano` + `--with-evals`、`AGENT` + `--with-knowledge` 报错）。
5. 平台探测，打印 DETECTED 行。
6. 解析 `--gitignore`：显式值优先，`--upgrade` 沿用 manifest 里记录的取值，否则交互提问（非交互环境默认 `commit` 并打 NOTE）。`ignore` 模式要求目标是 git 仓库，否则 exit 1。
7. 按 mode 与开关算出文件清单，逐个渲染模板（占位符见下）。`--upgrade` 时 ci 沿用 manifest 里记录的取值（`--ci none` 不会被复活成默认 CI），脚本清单与 CI 步骤按本次实际生成的脚本渲染。
8. 写盘：默认不覆盖，冲突列出后 exit 1；`--force` 覆盖并逐行 `OVERWRITE path`。写盘前备份，自检失败时回滚。`--upgrade` 只补新增，不改已有文件（例外：`.bootstrap.json` 的 `generated_files`/`updated_at` 与 `AGENTS.md` 的资产地图标记区会更新，打印 `UPDATE <rel>`；已有 `AGENTS.md` 里某行仍是旧档位的说法、而本档应改成别的说法时，逐行打 WARN 要求手工改——不覆盖正文，也不静默留着过期内容）；不改 mode（除非显式传）。骨架文件集只按本次档位算：旧 manifest 里多出来的文件不进资产地图、不进 `generated_files`，默认也不删不改，只打 WARN 列出待人工退役；加 `--prune` 时这些文件逐行 `PRUNE <rel> -> .tmp/<时间戳>/<rel>` 挪进备份后从工作区移除（备份目录同样写进 `.git/info/exclude`），清单里已被删掉的条目直接跳过，汇总行报「移除 N 个」。`--adopt` 把已存在的文件逐行 `MOVE <rel> -> .tmp/<时间戳>/<rel>` 迁进备份（写进 `.git/info/exclude`）后按新档位全量重建，随后打印「存量项目接入（回填 → 断言 → 人工确认删除）」；旧文件不自动删除，删除由人确认。自检失败回滚时，迁出的文件连同空备份目录、本次追加的 exclude 条目一起撤干净。`commit` 模式下单独处理根 `.gitignore`（追加或原位替换管理块，块外内容不动）；manifest 只有时间戳不同时算内容一致，重跑不报冲突。
9. 自检（见下），失败不留半成品：删掉本次写入的文件、还原被覆盖的旧内容、把 `--adopt` 迁出与 `--prune` 移除的文件挪回原位。
10. 自检通过后落地 ignore：`ignore` 模式追加 `.git/info/exclude`，`commit` 模式跑 `git check-ignore` 体检。
11. 输出：DETECTED 行、创建清单、跳过清单、冲突清单、忽略方式、平台强制力提示、下一步命令。

占位符分四组，全部由脚本在渲染前算好：

- 项目基本信息：`{{PROJECT_NAME}}` `{{PROJECT_TYPE}}` `{{PROJECT_TYPE_LABEL}}` `{{OWNER}}` `{{DATE}}` `{{PLATFORM}}` `{{MODE}}` `{{CI_TYPE}}` `{{GITIGNORE}}` `{{SKILL_VERSION}}` `{{SKELETON_VERSION}}`。
- 开关与状态：`{{WITH_CI}}` `{{WITH_EVALS}}` `{{WITH_CONTRACTS}}` `{{WITH_PROMPTS}}` `{{WITH_KNOWLEDGE}}` `{{WITH_CARDS}}`（渲染为 `true` / `false`）、`{{CODEOWNERS_STATE}}`、`{{GENERATED_FILES_JSON}}`、`{{CREATED_AT}}`、`{{UPDATED_AT}}`。
- 资产地图：`{{ASSET_MAP}}` 由脚本按本次生成的 `docs/`、`lessons/`、`evals/` 等条目渲染；nano 下 `{{PROMOTED_RULES}}` 渲染为「暂无」。
- mode 感知的文档指针与命令块：`{{SPEC_RULE}}` `{{ARCH_RULE}}` `{{MEMORY_MAP_REF}}` `{{MEMORY_OWNER_LINE}}` `{{PLATFORM_LIMITS_LINE}}` `{{SPEC_STATUS_REF}}` `{{STATE_LOG_REF}}` `{{PRODUCT_REF}}` `{{VERIFY_EXTRA_GATES}}` `{{CI_EXTRA_GH}}` `{{CI_EXTRA_GL}}` `{{CI_EXTRA_GITEE}}`。

最后一组按本档实际生成物渲染：文件在就写成「见 `docs/x.md`」，不在就换一句不依赖它的说法（如 nano 档写「本档未生成 docs/platform-limits.md」），避免 agent 顺着指针读到空文件。
未定义占位符 → 渲染失败，列出文件名与占位符名。

## 生成后的自检

- JSON / YAML 可解析；脚本可执行；产物不含本 skill 的占位符（`{{NAME}}`，双花括号 + 全大写名字）。
- `AGENTS.md` ≤150 行，资产地图提及 `generated_files` 中所有 `docs/` 与 `lessons/` 条目。
- 生成物里出现的每个 `docs/...` 路径都真的存在（档位不同生成物不同，写死引用会让 agent 去读空文件）。
- 生成物里出现的每个 `scripts/*.py` 都真的生成了——CI 与 `docs/verification.md` 里写死一个本档不生成的脚本，项目首跑就是红的。
- YAML 里每个值都不带未加引号的 `: `（`TODO(owner): 说明` 会被解析成嵌套映射）；本机装了 PyYAML 时同时按真解析器验一遍。
- 对应平台 CI 存在，另外两个平台 CI 不存在；CODEOWNERS 只出现在该平台的位置。
- 生成的 `validate_assets.py` / `check_ledger_schema.py`（以及生成了的 `check_contracts.py`）能跑：零 lesson、无 card 时走 SKIP 分支返回 0。
- `commit` 模式下根 `.gitignore` 有且仅有一个管理块，块外原有内容未被改动。
- 占位符检查只作用于本次写入的文件：生成的 `validate_assets.py` 按 `.bootstrap.json` 的 `generated_files` 取范围，仓库里其它文件（模板真源、既有文档、CI 表达式）含 `{{` 不算残留。校验脚本仍照实跑——它们断言的是骨架自洽，与宿主仓库还有什么无关。

## 失败语义与退出码

| 码 | 含义 |
|---|---|
| 0 | 成功（含 SKIP 分支） |
| 1 | 参数非法（含 `--adopt` 与 `--force`/`--upgrade` 互斥、`--prune` 与 `--adopt` 互斥或未配 `--upgrade`）、文件冲突、自检失败、`--upgrade` 前置缺失、非法 platform×ci 组合 |
| 2 | 平台无法判定（不默认 github） |

退出码 2 时**问用户托管平台**再带 `--platform` 重跑，不要猜：新项目空目录没有 remote、没有 CI 产物，第 5 步必然命中，这是常态而非故障。

## 测试

```bash
python3 -m unittest discover -s skills/custom/init-project/tests -v
```

单测只用 `unittest`，不依赖第三方库；覆盖三档 mode、占位符、冲突/`--force`/`--upgrade`（含旧骨架条目不被融合进资产地图与清单、旧清单里的文件已被删时不整体回滚）、平台探测各分支、ledger 与 validate_assets 的拦截语义、模板齐全性，生成物文档指针不得悬空（nano/minimal/standard 各一次），`--gitignore` 三取值（含「忽略时不得误伤同名文件」、exclude 条目必须锚定、`.gitignore` 合并幂等、manifest 只记模式、`--upgrade` 沿用、ignore 模式不排除 `.gitignore` 且会清掉历史误写规则、commit 模式体检 `.gitignore` 自身是否被忽略），以及 `--adopt`（冲突文件原样迁进 `.tmp/` 备份且内容逐字节不变、重建后整份骨架通过校验、写进 `.git/info/exclude`、无 manifest 也能跑、与 `--force`/`--upgrade` 互斥、dry-run 不落盘不建备份、有 manifest 时提示改用 `--upgrade`），以及 `--prune`（遗留文件挪进 `.tmp/` 备份后从工作区移除且内容逐字节不变、备份目录写进 `.git/info/exclude`、dry-run 只打 `PRUNE` 不落盘、不配 `--upgrade` 与配 `--adopt` 均 exit 1、自检失败时移除的文件被放回原位且不留备份目录）。

## 适用范围

本 skill 生成**新项目**的 v0.1 骨架，并以 `--adopt` 接入**存量项目**（冲突文件先迁进 `.tmp/` 备份，再按新档位重建）。骨架自带全部单一来源文件（`AGENTS.md` + `docs/` 下的决策台账、短期状态、平台差异、runbooks、verification），不依赖额外的前置文档；`lessons/MISTAKES.md`（待观察池）与 `lessons/L-<NNNN>.md`（一文件一条的定型台账）由 `lesson-capture` 维护，已有项目自有同类治理文件时退役与否由人决定。

## 附录：变更记录

- 2026-12-17：`--adopt` 从「只补缺失、已有文件保留」改为「冲突文件原样迁进 `.tmp/<时间戳>/` 备份后按新档位重建整套骨架」，备份目录写进 `.git/info/exclude`，回填与删备份仍由人确认（原语义下中间态跑不了校验脚本，无法确认骨架搭得对不对）。
- 2026-12-17：脚本不替用户 `git init`，故目标不是 git 仓库时「下一步」改为 `git init && git add -A && git commit …`（原提示直接在非 git 目录 `git add`，照抄会 fatal）。
- 2026-12-18：`.gitignore` 不再算骨架文件。原实现把它写进 `generated_files`，`--upgrade` 切到 `--gitignore ignore` 时它被写进 `.git/info/exclude`，`git add` 静默跳过它，规则永远提交不上；现在 `ignore` 模式还会清掉历史误写的 `/.gitignore`，`commit` 模式的体检范围也加上了 `.gitignore` 自身。
- 2026-12-18：`--upgrade` 不再把旧 `.bootstrap.json` 的文件集并入本次骨架，只按本次档位算。原并集让旧骨架的文件出现在新 `AGENTS.md` 资产地图与 `generated_files` 里，文件已被删时还会让自检整体失败并回滚；旧骨架多出来的文件默认不删不改，只打 WARN 列出待人工退役。
- 2026-12-18：新增 `--prune`，`--upgrade` 有了显式的「按 WARN 清单退役」路径。原实现只打 WARN、不给命令，遗留文件会一直留在工作区；`--prune` 先把它们挪进 `.tmp/<时间戳>/` 再移除，自检失败可整体放回，与 `--adopt` 互斥且必须配 `--upgrade`（遗留文件只在升级时出现）。
