---
name: to-spec
description: 把已经定稿的需求共识固化成仓库 spec 规范要求的三件套（docs/specs/<feature-slug>/ 下的 prd.md、design.md、status.md），不做访谈，只综合你已知的内容。用户说「把这个写成 spec / 写需求文档 / 固化刚才的结论 / 出个 PRD / 按新规范落 spec」时使用，尤其是紧接一轮 grilling 之后或用户明确表示需求已定稿时。前提：需求必须已定稿；模糊时本 skill 拒绝执行，转 grilling。
version: 2.0.0
---

# to-spec

本 skill 把**已定稿**的需求共识固化成一份 spec：产出 `prd.md` 与 `status.md`，方案（`design.md`）留给 to-design 阶段。不做访谈，只综合你已经知道的内容。

## 门禁：没有已定稿共识时拒绝执行

动手前，先检查对话中是否已存在关于「要做什么」的**已定稿共识**——即本 skill 要固化的那个共同理解。已定稿共识包括：

- 前一轮 `grilling` 会话的产出（设计树已走完，用户确认了共同理解），或
- 用户明确表示需求已定稿、可以写下来了（如「就按这个写」/「定稿」/「把上面这些写成需求文档」）。

两者都不存在——需求还模糊，或者你需要自己扩充、替用户做选择——**停止，不要写 spec**。告诉用户本 skill 只固化已经定稿的共识，不做访谈，并引导先跑 `grilling`（它会基于代码库扩充模糊想法、浮现歧义和竞争方案让用户决策，并做压力测试）。

## 产物规范

spec 规范的**唯一真源**是 `docs/specs/_template/{prd,design,status}.md`，本 skill 与 `references/spec-template.md` 都不另起一版模板。

一个需求 = `docs/specs/` 下一个目录，目录名即 `<feature-slug>`（kebab-case，小写英文），目录内三件套文件名固定：

```
docs/specs/<feature-slug>/
├── prd.md      # 本 skill 写
├── design.md   # 本 skill 不写，由 to-design 阶段落笔
└── status.md   # 本 skill 写
```

- `design.md` 不由本 skill 创建：`to-spec` 的职责边界是「需求做到什么程度算完成」，不是方案取舍。方案没想清楚时硬写只会产出看起来完整、实际没人敢照做的内容。写不出方案就留着不写，在回报里点明。
- `evals/cases/<name>.json` 的 `spec_ref` 指向这个目录，`scripts/validate_assets.py` 会校验该目录存在——slug 起错会让别人的用例断链。

### slug 怎么定

1. 用户明确给过名称（含中文需求名）→ 用它，转成 kebab-case 英文 slug。
2. 没有 → 从一句话概述派生，再交给用户确认。
3. 不猜、不自造；`docs/PROJECT_STATE.md`、tag、`pom.xml` 里的版本号都不是 slug。

**slug 已存在时必须先读它的 `status.md`**，不允许静默覆盖：

| status | 动作 |
|---|---|
| `draft` / `active` | 更新这份 spec，不新开目录；改完在变更记录追加一行 |
| `done` / `superseded` | 必须新起 slug；已交付或已被推翻的行为不能再往里塞新需求 |

## 落盘前确认路径（硬门禁）

写文件之前，把候选路径完整到文件名呈现给用户，等确认或改。路径看起来再显然也不能跳过——落盘位置错了，回滚成本远高于多问一句。目录不存在时，确认后再创建整条路径。

用户明确指定了别的目录或文件名时以用户的为准，但上面两道门禁仍然照走。

无人可问时（自动化任务、定时任务、子代理），不得静默落盘：先产出「待确认的 slug + 完整到文件名的路径」清单并停下，等用户回来确认。宁可少写，不要替用户拍板落点。

## 流程

1. 探索仓库，了解代码库当前状态（如果还没有的话）。全文使用项目的领域词汇表（GLOSSARY），尊重你将改动区域的任何 ADR。同时盘点可复用的现有能力（同类功能、公共组件、请求封装、错误码、表与迁移），结论写进 prd 的「复用与新增」——这是防重复实现的前提，不要凭印象写「已有类似实现」。

2. 草拟你要测试这个功能的 seam。优先使用已有 seam，而不是新建；尽量用最高层的 seam；跨代码库的 seam 越少越好——理想数字是一。和用户确认这些 seam 是否符合预期。

3. 按「产物规范」确认 slug 与 slug 目录是否已存在，拿到用户确认后再动笔。

4. 写 `prd.md` 与 `status.md`。骨架从 `docs/specs/_template/` 复制，内容按 [`references/spec-template.md`](references/spec-template.md) 的映射填写。写不清的节就是还没想清楚，回到 `grilling`，不要瞎编。

5. 回报三件事：**输出目录路径**、文档里的**未决问题**、**复用检索结论**。不发到任何 tracker。若方案仍缺设计，明确说「回 grilling / to-design 补设计」，不临场编造。

落盘后可以跑一次机械自检兜底，把 slug 形态、三件套存在性、status 取值、验收标准可断言化、`TODO(owner)` 残留一次性查掉：

```bash
python3 skills/to-spec/scripts/spec_check.py docs/specs/<feature-slug>
```

它只查可机械判定的部分，不代替判断；报 WARN 时逐条看是否真的未拍板。

## 验收标准怎么写

`prd.md` 的验收标准会被实现阶段直接消费成集成测试断言，所以每条都要能落成「给定 → 当 → 则」：

- **正常路径**：主流程走通时的期望结果
- **异常/失败路径**：非法输入、依赖不可用、失败重试等
- **边界**：空 / 满 / 临界值

避免「友好」「高效」这类无法验证的词。某条验收标准写不出断言 = 设计还没想清楚，回 `grilling` 补设计，不要硬凑。

`status.md` 固定填法：状态 `draft`，`iteration` 为 1，更新写当天，决策写关联的 `D-XXXX`（没有写「无」），变更记录写「YYYY-MM-DD：新建（to-spec）」。
