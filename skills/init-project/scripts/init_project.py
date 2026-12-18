#!/usr/bin/env python3
"""init_project.py — 生成 Agent/RAG 项目 v0.1 最小可运营骨架。

真源：本脚本属于 init-project skill，模板在 ../assets/ 下。
仅用标准库，兼容 Python 3.10+。

退出码：0 成功；1 一般错误 / 文件冲突 / 自检失败；2 平台无法判定。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime

SKILL_VERSION = "0.1.0"
SKELETON_VERSION = "0.1"
MANIFEST = ".bootstrap.json"
GITIGNORE_TPL = ".gitignore"
GITIGNORE_MODES = ("commit", "ignore", "none")
GITIGNORE_MARK_BEGIN = "# >>> init-project 管理块（--upgrade 会重写本段，手改会丢）"
GITIGNORE_MARK_END = "# <<< init-project 管理块"
BACKUP_DIR = ".tmp"  # 冲突文件迁出目录（相对 target）；--adopt 用，靠时间戳子目录避免互相覆盖
EXCLUDE_MARK = "# init-project：生成物不入库（本地叠加层；跨机器同步需 dsh-sync-all 类插件）"
GITIGNORE_HINTS = {
    "commit": "commit（骨架全部入库，.gitignore 只忽略运行产物）",
    "ignore": "ignore（写进 .git/info/exclude，本地叠加层，不入库）",
    "none": "none（不碰任何 ignore 配置）",
}

MODES = ("nano", "minimal", "standard")
MODE_RANK = {"nano": 0, "minimal": 1, "standard": 2}
PROJECT_TYPES = ("agent", "rag", "hybrid", "plain")
TYPE_LABELS = {
    "agent": "Agent 项目",
    "rag": "RAG 项目",
    "hybrid": "Agent + RAG 混合项目",
    "plain": "普通软件项目",
}
# 交互提问时逐项说明「选它意味着什么」，避免只给名字让用户猜
TYPE_CHOICES = (
    ("agent", "有 LLM 调用（对话、工具调用、代码生成），但不靠检索喂上下文"),
    ("rag", "主要靠向量检索喂上下文；自动建 knowledge/ 放语料与索引说明"),
    ("hybrid", "Agent 编排 + 检索都用；knowledge/ 需显式传 --with-knowledge 才建"),
    ("plain", "跟 LLM 无关的普通软件项目；默认档位降到 nano"),
)
# 不传 --mode 时按类型取档位：普通项目起步最轻，Agent/RAG 项目默认带上 minimal 的治理文件
TYPE_DEFAULT_MODE = {"agent": "minimal", "rag": "minimal", "hybrid": "minimal", "plain": "nano"}
# 交互提问时逐档说明「比上一档多出什么」，让用户按需要治理到什么程度来选
MODE_CHOICES = (
    (
        "nano",
        "最少：AGENTS.md（规范 + 禁止事项 + 资产地图路由）、docs/verification.md（命令真源）、"
        "lessons/README.md、2 个校验脚本、平台 CI；单人 + DSH 够用，但没有评测基准",
    ),
    (
        "minimal",
        "nano + 协作治理：CODEOWNERS、PROJECT_STATE（当前状态）、DECISIONS（决策台账）、"
        "platform-limits、runbooks；多人或长期演进需要留痕，仍无评测基准",
    ),
    (
        "standard",
        "minimal + 工程化：SECURITY、ARCHITECTURE、memory-map、skills、specs 模板、"
        "evals（cases/graders/baselines 基准）、契约与 smoke 脚本",
    ),
)
PLATFORMS = ("github", "gitlab", "gitee", "gitea", "other")

CI_DEFAULT = {
    "github": "github-actions",
    "gitlab": "gitlab-ci",
    "gitee": "gitee-go",
    "gitea": "github-actions",
    "other": "none",
}
CI_ALLOWED = {
    "github": ("github-actions", "none"),
    "gitlab": ("gitlab-ci", "none"),
    "gitee": ("gitee-go", "none"),
    "gitea": ("github-actions", "none"),
    "other": ("none",),
}
CI_PATH = {
    "github-actions": ".github/workflows/ci.yml",
    "gitlab-ci": ".gitlab-ci.yml",
    "gitee-go": ".workflow/ci.yml",
}
CI_TEMPLATE = {
    "github-actions": "ci/github-actions.yml",
    "gitlab-ci": "ci/gitlab-ci.yml",
    "gitee-go": "ci/gitee-go.yml",
}
HOST_PLATFORM = {"github.com": "github", "gitlab.com": "gitlab", "gitee.com": "gitee"}

PLACEHOLDER_RE = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
OWNER_RE = re.compile(r"^@[\w.-]+(/[\w.-]+)?$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")

ASSET_NOTES = {
    "docs/verification.md": "启动 / 测试 / 验收命令的唯一真源",
    "docs/PROJECT_STATE.md": "短期状态，memory owner 维护",
    "docs/DECISIONS.md": "决策台账，append-only",
    "docs/platform-limits.md": "各平台强制力差异",
    "docs/runbooks/README.md": "启动、调试、回滚",
    "docs/PROJECT_STATE.log.md": "会话日志，append-only",
    "docs/ARCHITECTURE.md": "模块划分、数据流、外部依赖、扩展点",
    "docs/product.md": "目标用户、核心场景、非目标、成功指标",
    "docs/memory-map.md": "三层记忆契约与禁止清单",
    "docs/skills.md": "DSH 项目级 skill 规则",
    "docs/runbooks/lessons-retro.md": "人工 retro 与三个指标公式",
    "docs/specs/_template/prd.md": "PRD 模板",
    "docs/specs/_template/design.md": "设计模板",
    "docs/specs/_template/status.md": "spec 状态模板",
    "docs/archive/.gitkeep": "退役资产归档目录",
    "lessons/README.md": "教训字段契约，会话不读",
}

CI_HINT = {
    "github-actions": "CI 在 .github/workflows/ci.yml。",
    "gitlab-ci": "CI 在 .gitlab-ci.yml。",
    "gitee-go": "CI 在 .workflow/ci.yml。",
}


def platform_hint(platform: str, mode: str, ci: str, has_owner: bool) -> str:
    """平台强制力提示。生成物随档位变，写死会让 nano 档被告知「CODEOWNERS 已生成」。"""
    ci_ref = CI_HINT.get(ci, "未生成 CI。")
    if platform in ("github", "gitlab"):
        if MODE_RANK[mode] < 1:
            return f"{mode} 档不含 CODEOWNERS，审批保护要升级到 minimal；{ci_ref}"
        if not has_owner:
            return f"未生成 CODEOWNERS（缺 --owner，无效 owner 会让规则静默失效）；{ci_ref}"
        if platform == "github":
            return (
                "CODEOWNERS 已生成，但需要分支保护勾选 Require review from Code Owners"
                f"才生效；{ci_ref}"
            )
        return f"CODEOWNERS 在 .gitlab/CODEOWNERS，需配合 MR Approval Rules 才强制；{ci_ref}"
    if platform == "gitee":
        return f"Gitee 无 CODEOWNERS 等价机制，审批靠分支保护人工配置；{ci_ref}无 CI 级 secret scan。"
    if platform == "gitea":
        return f"Gitea 无 CODEOWNERS 等价机制，审批靠分支保护人工配置；{ci_ref}"
    limits = "平台差异见 docs/platform-limits.md。" if MODE_RANK[mode] >= 1 else ""
    return f"未生成 CODEOWNERS 与 CI；审批与检查全部依赖人工。{limits}"


class Abort(Exception):
    """带退出码的失败。"""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def warn(msg: str) -> None:
    print(f"[WARN] {msg}")


def err(msg: str) -> None:
    print(f"[ERROR] {msg}")


def note(msg: str) -> None:
    print(f"[NOTE] {msg}")


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def read_text(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def load_manifest(target: str) -> dict | None:
    path = os.path.join(target, MANIFEST)
    if not os.path.isfile(path):
        return None
    try:
        data = json.loads(read_text(path))
    except (OSError, ValueError) as exc:
        raise Abort(1, f"{MANIFEST} 无法解析：{exc}")
    if not isinstance(data, dict):
        raise Abort(1, f"{MANIFEST} 顶层必须是对象")
    return data


def hostmap_path() -> str:
    home = os.environ.get("DSH_HOME") or os.path.join(os.path.expanduser("~"), ".dsh")
    return os.path.join(home, "init-project.hosts.json")


def load_hostmap() -> dict:
    path = hostmap_path()
    if not os.path.isfile(path):
        return {}
    try:
        data = json.loads(read_text(path))
    except (OSError, ValueError):
        warn(f"{path} 无法解析，视为无映射")
        return {}
    hosts = data.get("hosts") if isinstance(data, dict) else None
    if not isinstance(hosts, dict):
        return {}
    return {str(k).lower(): str(v).lower() for k, v in hosts.items()}


def git_remotes(target: str) -> dict:
    if not os.path.isdir(target) or not shutil.which("git"):
        return {}
    try:
        res = subprocess.run(
            ["git", "-C", target, "remote"], capture_output=True, text=True, timeout=15
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    if res.returncode != 0:
        return {}
    remotes = {}
    for name in res.stdout.split():
        try:
            one = subprocess.run(
                ["git", "-C", target, "remote", "get-url", name],
                capture_output=True,
                text=True,
                timeout=15,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        url = one.stdout.strip()
        if one.returncode == 0 and url:
            remotes[name] = url
    return remotes


def url_host(url: str) -> str:
    u = url.strip()
    if "://" in u:
        rest = u.split("://", 1)[1]
        rest = rest.split("/", 1)[0]
        if "@" in rest:
            rest = rest.split("@", 1)[1]
        if ":" in rest:
            rest = rest.split(":", 1)[0]
        return rest.lower()
    if "@" in u and ":" in u.split("@", 1)[1]:
        return u.split("@", 1)[1].split(":", 1)[0].lower()
    if ":" in u:
        return u.split(":", 1)[0].lower()
    return ""


def detect_ci_artifact(target: str) -> tuple[str, str] | None:
    if os.path.isfile(os.path.join(target, ".gitlab-ci.yml")):
        return "gitlab", "artifact:.gitlab-ci.yml"
    if os.path.isdir(os.path.join(target, ".workflow")):
        return "gitee", "artifact:.workflow/"
    if os.path.isdir(os.path.join(target, ".gitee")):
        return "gitee", "artifact:.gitee/"
    wf = os.path.join(target, ".github", "workflows")
    if os.path.isdir(wf):
        names = sorted(n for n in os.listdir(wf) if n.endswith((".yml", ".yaml")))
        if names:
            return "github", f"artifact:.github/workflows/{names[0]}"
    return None


def detect_natural(target: str) -> tuple[str | None, str]:
    """平台探测阶梯第 2—4 步。返回 (platform, source)；未命中返回 (None, "none")。"""
    manifest = load_manifest(target)
    if manifest and manifest.get("platform") in PLATFORMS:
        return str(manifest["platform"]), "manifest"

    artifact = detect_ci_artifact(target)
    if artifact:
        return artifact

    remotes = git_remotes(target)
    if not remotes:
        return None, "none"

    if "origin" in remotes:
        url = remotes["origin"]
    elif len(remotes) == 1:
        url = list(remotes.values())[0]
    else:
        lines = "\n".join(f"  {k} -> {v}" for k, v in sorted(remotes.items()))
        raise Abort(
            2,
            "存在多个 remote 且没有 origin，无法判定平台：\n" + lines,
        )

    host = url_host(url)
    if host in HOST_PLATFORM:
        return HOST_PLATFORM[host], f"remote:{url}"
    mapping = load_hostmap()
    if host in mapping and mapping[host] in PLATFORMS:
        return mapping[host], "hostmap"
    raise Abort(
        2,
        f"remote host={host or '<unparsed>'} 不在内置表（github.com/gitlab.com/gitee.com），"
        f"也没有登记在 {hostmap_path()}\n  remote: {url}",
    )


def undetermined_message(args, target: str, name: str, mode: str, ptype: str) -> str:
    remotes = git_remotes(target)
    lines = [
        "无法判定 platform：没有显式 --platform，也没有 .bootstrap.json / CI 产物 / git remote。",
        f"  目标目录：{target}",
    ]
    if remotes:
        lines.append("  检测到的 remote：")
        lines.extend(f"    {k} -> {v}" for k, v in sorted(remotes.items()))
    else:
        lines.append("  检测到的 remote：无（目录不是 git 仓库，或未配置 remote）")
    lines.append(f"  候选 --platform：{' | '.join(PLATFORMS)}")
    lines.append("  修复（二选一）：")
    lines.append(
        f"    python3 {os.path.abspath(__file__)} --target {target} --name {name} "
        f"--type {ptype} --mode {mode} --platform <github|gitlab|gitee|gitea|other> "
        "--ci <github-actions|gitlab-ci|gitee-go|none>"
    )
    lines.append(
        f'    或登记 host 映射：echo \'{{"hosts": {{"git.company.cn": "gitlab"}}}}\' > {hostmap_path()}'
    )
    return "\n".join(lines)


def resolve_ci(args, platform: str, manifest: dict | None = None) -> str:
    """--ci 解析：显式 > manifest（仅 --upgrade）> 平台默认。

    不沿用 manifest 会让 `--ci none` 关掉的 CI 在下次 --upgrade 时被默认值复活。
    """
    if args.ci:
        ci = args.ci
    elif manifest and manifest.get("ci") in CI_ALLOWED[platform]:
        ci = str(manifest.get("ci"))
    else:
        ci = CI_DEFAULT[platform]
        if manifest and manifest.get("ci") and manifest.get("ci") != "none":
            note(f"manifest 记录的 ci={manifest.get('ci')} 不适用于 platform={platform}，按默认值")
    allowed = CI_ALLOWED[platform]
    if ci not in allowed:
        raise Abort(
            1,
            f"platform={platform} 不允许 ci={ci}；允许值：{', '.join(allowed)}",
        )
    if ci == "none" and args.with_ci:
        warn("--ci none 与 --with-ci 冲突：忽略 --with-ci，不生成 CI")
    if platform == "other" and args.with_ci:
        warn("platform=other 只允许 --ci none：忽略 --with-ci，不生成 CI")
    return ci


def build_plan(
    mode: str,
    platform: str,
    ci: str,
    with_contracts: bool,
    with_prompts: bool,
    with_knowledge: bool,
    with_cards: bool,
    has_owner: bool,
) -> list[tuple[str, str]]:
    """返回 [(目标相对路径, 模板相对路径)]；模板路径为空串表示空文件（.gitkeep）。"""
    files: list[tuple[str, str]] = []

    def add(rel: str, tpl: str | None = None) -> None:
        files.append((rel, rel if tpl is None else tpl))

    # nano 基线
    add("AGENTS.md")
    add("docs/verification.md")
    add("lessons/README.md")
    add("scripts/validate_assets.py")
    add("scripts/check_ledger_schema.py")
    if ci != "none":
        add(CI_PATH[ci], CI_TEMPLATE[ci])

    # minimal 追加
    if MODE_RANK[mode] >= 1:
        if platform == "github" and has_owner:
            add("CODEOWNERS", "CODEOWNERS.github.tpl")
        elif platform == "gitlab" and has_owner:
            add(".gitlab/CODEOWNERS", "CODEOWNERS.gitlab.tpl")
        add("docs/PROJECT_STATE.md")
        add("docs/DECISIONS.md")
        add("docs/platform-limits.md")
        add("docs/runbooks/README.md")

    # standard 追加
    if MODE_RANK[mode] >= 2:
        add("SECURITY.md")
        add("docs/PROJECT_STATE.log.md")
        add("docs/ARCHITECTURE.md")
        add("docs/product.md")
        add("docs/memory-map.md")
        add("docs/skills.md")
        add("docs/runbooks/lessons-retro.md")
        add("docs/specs/_template/prd.md")
        add("docs/specs/_template/design.md")
        add("docs/specs/_template/status.md")
        add("docs/archive/.gitkeep", "")
        add("evals/README.md")
        for sub in ("cases", "graders", "baselines", "results"):
            add(f"evals/{sub}/.gitkeep", "")
        add("scripts/check_contracts.py")
        add("scripts/run_eval_smoke.py")
        add("contracts/README.md")

    if with_contracts:
        add("contracts/README.md")
        add("contracts/example.schema.json")
        add("scripts/check_contracts.py")
    if with_prompts:
        add("prompts/README.md")
        add("prompts/example.prompt.json")
    if with_knowledge:
        add("knowledge/README.md")
    if with_cards:
        add("cards/agent-card.yaml")
        add("cards/data-card.md")

    seen = set()
    ordered: list[tuple[str, str]] = []
    for rel, tpl in files:
        if rel in seen:
            continue
        seen.add(rel)
        ordered.append((rel, tpl))
    return ordered


def render(text: str, ctx: dict) -> tuple[str, list[str]]:
    names = set(PLACEHOLDER_RE.findall(text))
    missing = sorted(n for n in names if n not in ctx)
    if missing:
        return text, missing
    for name in names:
        text = text.replace("{{%s}}" % name, ctx[name])
    return text, []


def asset_map(rels: list[str]) -> str:
    rows = sorted(r for r in rels if r.startswith(("docs/", "lessons/")))
    if not rows:
        return "暂无"
    out: list[str] = []
    for rel in rows:
        label = ASSET_NOTES.get(rel)
        out.append(f"- `{rel}`" + (f" — {label}" if label else ""))
    return "\n".join(out)


def promoted_rules(mode: str) -> str:
    if mode == "nano":
        return "暂无"
    return (
        "- 暂无。提升门槛：同一模式 ≥3 次且无法机械化；提升后在此登记 `since` 与 `source`。"
    )


def gate_scripts(mode: str, with_contracts: bool) -> list[str]:
    """本档实际生成的额外门禁脚本。

    只列真实存在的脚本：CI 与 docs/verification.md 写死未生成的脚本，项目首跑就是红的。
    """
    scripts: list[str] = []
    if MODE_RANK[mode] >= 2 or with_contracts:
        scripts.append("check_contracts")
    if MODE_RANK[mode] >= 2:
        scripts.append("run_eval_smoke")
    return scripts


def verify_extra_gates(scripts: list[str]) -> str:
    if not scripts:
        return ""
    body = "\n".join(f"python scripts/{s}.py" for s in scripts)
    return (
        "\n# 以下脚本已生成；对应的 card / contracts / evals 目录不存在时自行 SKIP，返回 0\n"
        f"{body}"
    )


def ci_extra(style: str, scripts: list[str]) -> str:
    """CI 步骤按各平台缩进渲染；空串表示本档没有额外门禁。

    前置换行是为了让占位符紧贴在上一行末尾：少一道门禁时不该多出一个空行，
    多一道门禁时也不会和上一行粘在一起。
    """
    if not scripts:
        return ""
    if style == "github":
        rows = [f"      - name: {s}\n        run: python scripts/{s}.py" for s in scripts]
    elif style == "gitlab":
        rows = [f"    - python scripts/{s}.py" for s in scripts]
    else:
        rows = [f"              python scripts/{s}.py" for s in scripts]
    return "\n" + "\n".join(rows)


def codeowners_state(platform: str, mode: str, has_owner: bool) -> str:
    if MODE_RANK[mode] < 1:
        return "未生成（nano 模式不含 CODEOWNERS）"
    if platform not in ("github", "gitlab"):
        return f"未生成（{platform} 无 CODEOWNERS 等价机制，审批靠分支保护人工配置）"
    if not has_owner:
        return "未生成（未传 `--owner`；无效 owner 会让规则静默失效）"
    if platform == "github":
        return "已生成 `CODEOWNERS`（需分支保护 Require review from Code Owners 才生效）"
    return "已生成 `.gitlab/CODEOWNERS`（需配合 MR Approval Rules 才生效）"


def mode_doc_refs(rels: list[str], owner: str) -> dict:
    """把「指向某个文档」的句子按本档实际生成物渲染。

    各档生成物不同，写死引用会让 nano 档的 AGENTS.md 指向不存在的文件——agent 照着读只会读到空。
    self_check 里有一条同源检查兜底：生成物中出现的 docs/ 路径必须真的存在。
    """
    have = set(rels)

    def ref(present: str, absent: str, need: str) -> str:
        return present if need in have else absent

    if "docs/PROJECT_STATE.md" in have:
        owner_line = ref(
            f"- memory owner：{owner}，负责维护 `docs/PROJECT_STATE.md` 与记忆分层"
            "（见 `docs/memory-map.md`）。",
            f"- memory owner：{owner}，负责维护 `docs/PROJECT_STATE.md`。",
            "docs/memory-map.md",
        )
    else:
        owner_line = (
            f"- memory owner：{owner}，负责本文件与 `docs/verification.md` 的准确性"
            "（本档不含 docs/PROJECT_STATE.md）。"
        )

    return {
        "SPEC_RULE": ref(
            "2. 动手前确认改动落在哪个模块；跨模块或改公共接口先写 spec（`docs/specs/`）。",
            "2. 动手前确认改动落在哪个模块；跨模块或改公共接口先在任务里写清方案与影响面。",
            "docs/specs/_template/prd.md",
        ),
        "ARCH_RULE": ref(
            "3. 需要背景时读 `docs/ARCHITECTURE.md`。",
            "3. 需要背景时读模块内的 README 与代码注释。",
            "docs/ARCHITECTURE.md",
        ),
        "MEMORY_MAP_REF": ref("（见 `docs/memory-map.md`）", "", "docs/memory-map.md"),
        "PLATFORM_LIMITS_LINE": ref(
            "- 平台强制力差异与人工兜底见 `docs/platform-limits.md`。",
            "- 平台强制力差异：本档未生成 docs/platform-limits.md；"
            "CODEOWNERS 与审批规则按平台自行配置。",
            "docs/platform-limits.md",
        ),
        "SPEC_STATUS_REF": ref(
            "对应 `docs/specs/<slug>/status.md`",
            "对应 spec（本档未生成 docs/specs/，写在 PR 描述或任务里）",
            "docs/specs/_template/prd.md",
        ),
        "STATE_LOG_REF": ref(
            " `docs/PROJECT_STATE.log.md`", " PR 描述或提交说明", "docs/PROJECT_STATE.log.md"
        ),
        "PRODUCT_REF": ref(" `docs/product.md`", " 本文件", "docs/product.md"),
        "MEMORY_OWNER_LINE": owner_line,
    }


def ensure_dir(path: str, made: list[str]) -> None:
    if not path or os.path.isdir(path):
        return
    parent = os.path.dirname(path)
    if parent and parent != path:
        ensure_dir(parent, made)
    os.makedirs(path, exist_ok=True)
    made.append(path)


def yaml_lite_ok(path: str) -> tuple[bool, str]:
    """无 PyYAML 时的保守检查：禁 tab 缩进、缩进为 2 的倍数、行形如 key: / - item / 块标量内容。"""
    block_indent = None
    for idx, line in enumerate(read_text(path).splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if "\t" in line[: len(line) - len(line.lstrip())]:
            return False, f"第 {idx} 行缩进含 tab"
        if block_indent is not None and indent > block_indent:
            continue
        block_indent = None
        if indent % 2:
            return False, f"第 {idx} 行缩进 {indent} 不是 2 的倍数"
        stripped = line.strip()
        if stripped.endswith(": |") or stripped.endswith(": >"):
            block_indent = indent
            continue
        if stripped.startswith("- "):
            continue
        kv = re.match(r"^[A-Za-z0-9_.\"'/\[\]-]+\s*:\s*(.*)$", stripped)
        if kv:
            value = kv.group(1)
            if (
                value[:1] not in ("\"", "'", "|", ">", "[", "{")
                and ": " in value
            ):
                return False, f"第 {idx} 行值里有未加引号的冒号，会被解析成嵌套映射：{stripped[:60]}"
            continue
        return False, f"第 {idx} 行不是 key: value 或 - item：{stripped[:60]}"
    return True, ""


def yaml_ok(path: str) -> tuple[bool, str]:
    try:
        import yaml  # type: ignore
    except ImportError:
        return yaml_lite_ok(path)
    try:
        with open(path, encoding="utf-8") as fh:
            yaml.safe_load(fh)
    except Exception as exc:  # noqa: BLE001 - 第三方解析器异常类型不稳定
        return False, str(exc)
    return True, ""


def git_dir_of(target: str) -> str | None:
    """返回目标的 .git 目录（worktree 下是 gitdir），不是仓库则 None。"""
    try:
        res = subprocess.run(
            ["git", "-C", target, "rev-parse", "--git-dir"],
            capture_output=True, text=True, check=False,
        )
    except OSError:
        return None
    rel = res.stdout.strip()
    if res.returncode != 0 or not rel:
        return None
    return rel if os.path.isabs(rel) else os.path.join(target, rel)


def ask_project_type() -> str:
    """没传 --type 时问一次：类型只影响两处，但选错了描述会一直错下去。"""
    print("")
    print("这是什么类型的项目？（决定 AGENTS.md 的类型描述、要不要建 knowledge/、默认档位）")
    print("问的是产品本身是什么，不是用什么工具开发——用 DSH 开发一个普通服务，仍选 PLAIN。")
    for idx, (key, desc) in enumerate(TYPE_CHOICES, start=1):
        print(f"  {idx}) {key.upper():<6} —— {desc}")
    mapping = {str(idx): key for idx, (key, _) in enumerate(TYPE_CHOICES, start=1)}
    mapping.update({key: key for key, _ in TYPE_CHOICES})
    while True:
        try:
            raw = input("选择 [1=AGENT]: ").strip().lower() or "1"
        except (EOFError, KeyboardInterrupt):
            print("")
            note("未收到输入，按 AGENT 处理")
            return "agent"
        if raw in mapping:
            return mapping[raw]
        print("  请输入 1-4，或直接输入类型名（AGENT / RAG / HYBRID / PLAIN）")


def ask_mode(default_mode: str) -> str:
    print("")
    print("骨架档位？（决定生成多少治理文件；只能往上加，不能往下减）")
    for idx, (key, desc) in enumerate(MODE_CHOICES, start=1):
        mark = "  ← 当前类型默认" if key == default_mode else ""
        print(f"  {idx}) {key.upper():<8} —— {desc}{mark}")
    default_idx = str(MODE_RANK[default_mode] + 1)
    mapping = {str(idx): key for idx, (key, _) in enumerate(MODE_CHOICES, start=1)}
    mapping.update({key: key for key, _ in MODE_CHOICES})
    while True:
        try:
            raw = input(f"选择 [{default_idx}={default_mode.upper()}]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("")
            note(f"未收到输入，按 {default_mode.upper()} 处理")
            return default_mode
        raw = raw or default_idx
        if raw in mapping:
            return mapping[raw]
        print("  请输入 1-3，或直接输入档位名（NANO / MINIMAL / STANDARD）")


def resolve_project_type(args, manifest: dict | None, upgrading: bool) -> str:
    if args.project_type:
        return args.project_type
    if upgrading and manifest:
        return str(manifest.get("project_type") or "agent")
    if sys.stdin.isatty():
        return ask_project_type()
    note("未传 --type 且非交互环境，按 agent 处理；普通项目请显式传 --type plain")
    return "agent"


def ask_gitignore() -> str:
    print("")
    print("生成物要不要让 git 忽略？")
    print("  1) 不忽略，全部入库（推荐）：CI / CODEOWNERS / .bootstrap.json 不入库即静默失效")
    print("  2) 忽略：写进 .git/info/exclude（本地叠加层，不入库），跨机器需 dsh-sync-all 类插件同步")
    print("  3) 都不加：只生成文件，不碰任何 ignore 配置")
    mapping = {"1": "commit", "2": "ignore", "3": "none"}
    while True:
        try:
            raw = input("选择 [1]: ").strip() or "1"
        except (EOFError, KeyboardInterrupt):
            print("")
            note("未收到输入，按 1（全部入库）处理")
            return "commit"
        if raw in mapping:
            return mapping[raw]
        print("  请输入 1 / 2 / 3")


def resolve_gitignore(args, manifest: dict | None, upgrading: bool) -> str:
    if args.gitignore:
        return args.gitignore
    if upgrading and manifest:
        prev = str(manifest.get("gitignore") or "")
        if prev in GITIGNORE_MODES:
            return prev
    if sys.stdin.isatty():
        return ask_gitignore()
    note("未传 --gitignore 且非交互环境，按 commit 处理（骨架全部入库，只忽略运行产物）")
    return "commit"


def anchored_entries(rels: list[str]) -> list[str]:
    """exclude 条目一律以 / 锚定仓库根。

    裸文件名（如 AGENTS.md）按 gitignore 语义匹配任意层级，会把 assets/AGENTS.md
    这类同名文件一起吞掉——本 skill 要避免的正是这个坑。

    .gitignore 永不出现在这里：它是用户文件上的管理块而不是骨架文件，一旦被 exclude，
    git add 会静默跳过它，规则就永远进不了库。
    """
    lines = [
        "/" + rel
        for rel in sorted(set(rels))
        if not rel.endswith("/.gitkeep") and rel != GITIGNORE_TPL
    ]
    lines += [
        "/__pycache__/",
        "/.venv/",
        "/.env",
        "/evals/results/*",
        "!/evals/results/.gitkeep",
        "/knowledge/raw/",
    ]
    for line in lines:
        if not (line[1:] if line.startswith("!") else line).startswith("/"):
            raise Abort(1, f"内部错误：exclude 条目未锚定，会误伤同名文件：{line}")
    return lines


def stale_exclude_rule(target: str) -> str:
    """返回历史版本误写进 exclude 的 /<.gitignore> 规则行，没有则空串。"""
    gitdir = git_dir_of(target)
    if gitdir is None:
        return ""
    path = os.path.join(gitdir, "info", "exclude")
    if not os.path.isfile(path):
        return ""
    wanted = f"/{GITIGNORE_TPL}"
    for line in read_text(path).splitlines():
        if line.strip() == wanted:
            return wanted
    return ""


def append_exclude(target: str, entries: list[str]) -> tuple[str, list[str], str]:
    """追加 exclude 条目，顺手清掉历史误写的 /<.gitignore>，返回 (路径, 新增, 已清规则)。"""
    gitdir = git_dir_of(target)
    if gitdir is None:
        raise Abort(1, "ignore 模式要求目标是 git 仓库：先 git init，或改用 --gitignore commit|none")
    path = os.path.join(gitdir, "info", "exclude")
    raw = read_text(path) if os.path.isfile(path) else ""
    stale = f"/{GITIGNORE_TPL}"
    kept = [line for line in raw.splitlines() if line.strip() != stale]
    healed = stale if len(kept) != len(raw.splitlines()) else ""
    old = "\n".join(kept) + ("\n" if kept and raw.endswith("\n") else "")
    present = {line.strip() for line in kept}
    added = [entry for entry in entries if entry not in present]
    if not added and not healed:
        return path, [], ""
    ensure_dir(os.path.dirname(path), [])
    body = old if not old or old.endswith("\n") else old + "\n"
    if EXCLUDE_MARK not in present:
        body += EXCLUDE_MARK + "\n"
    if added:
        body += "\n".join(added) + "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(body)
    return path, added, healed


def merge_gitignore(old: str, body: str) -> str:
    """把管理块并进 .gitignore：已有块原位替换，没有则追加，块外内容一律不动。"""
    block = f"{GITIGNORE_MARK_BEGIN}\n{body.strip()}\n{GITIGNORE_MARK_END}\n"
    begin = old.find(GITIGNORE_MARK_BEGIN)
    if begin >= 0:
        end = old.find(GITIGNORE_MARK_END, begin)
        end = len(old) if end < 0 else end + len(GITIGNORE_MARK_END)
        if end < len(old) and old[end] == "\n":
            end += 1
        return old[:begin] + block + old[end:]
    if not old:
        return block
    return old + ("" if old.endswith("\n") else "\n") + "\n" + block


def manifest_equal(old: str, new: str) -> bool:
    """两次运行的 manifest 只差时间戳时算内容一致。

    否则重跑 init（没有 --upgrade）会因为 created_at/updated_at 落进下一秒而报冲突。
    """
    try:
        left, right = json.loads(old), json.loads(new)
    except ValueError:
        return False
    for item in (left, right):
        for key in ("created_at", "updated_at"):
            item.pop(key, None)
        files = item.get("generated_files")
        if isinstance(files, list):
            item["generated_files"] = sorted(files)
    return left == right


def audit_ignored(target: str, rels: list[str]) -> None:
    """commit 模式下体检：关键文件已被现有 ignore 规则吞掉 = 骨架静默失效。"""
    if git_dir_of(target) is None:
        return
    keys = [
        (MANIFEST, "没有它 --upgrade 会丢版本与已写文件记录"),
        (GITIGNORE_TPL, "它被忽略后 git add 会跳过，规则永远进不了库"),
        ("AGENTS.md", "它是 agent 的唯一锚点"),
    ] + [
        (rel, "不入库等于没有门禁")
        for rel in rels
        if rel.startswith((".github/", ".gitlab", ".workflow/")) or "CODEOWNERS" in rel
    ]
    for rel, why in keys:
        if not os.path.exists(os.path.join(target, rel)):
            continue
        res = subprocess.run(
            ["git", "-C", target, "check-ignore", "-v", rel],
            capture_output=True, text=True, check=False,
        )
        rule = res.stdout.strip().splitlines()
        if res.returncode == 0 and rule:
            warn(
                f"{rel} 已被现有 ignore 规则忽略，不会入库：{rule[0]}\n"
                f"      {why}；"
                f"请删掉该规则，或确认后改用 --gitignore ignore"
            )


def self_check(
    target: str,
    rels: list[str],
    mode: str,
    platform: str,
    ci: str,
) -> list[str]:
    """校验本次生成的骨架自洽。

    只校验本次写入的文件：--adopt 的宿主仓库里可能合法含 {{（模板真源、既有文档、
    Actions 表达式），按整仓扫会把它们判成残留，与「仓库里还有什么」无关。
    """
    problems: list[str] = []
    agents_path = os.path.join(target, "AGENTS.md")
    if os.path.isfile(agents_path):
        text = read_text(agents_path)
        lines = text.splitlines()
        if len(lines) > 150:
            problems.append(f"AGENTS.md 共 {len(lines)} 行，超过 150 行上限")
        for rel in rels:
            if rel.startswith(("docs/", "lessons/")) and rel not in text:
                problems.append(f"AGENTS.md 资产地图未提及 {rel}")
        for line in lines:
            plain = line.replace("*", "").replace("`", "")
            if "lessons" in plain and "每次读取" in plain:
                if not any(k in plain for k in ("不要", "禁止", "无需")):
                    problems.append("AGENTS.md 要求会话每次读取 lessons/（应改为按需检索）")
    else:
        problems.append("AGENTS.md 缺失")

    for rel in rels:
        path = os.path.join(target, rel)
        if not os.path.isfile(path):
            problems.append(f"{rel} 未生成")
            continue
        try:
            if rel.endswith(".json"):
                json.loads(read_text(path))
            elif rel.endswith((".yml", ".yaml")):
                ok, why = yaml_ok(path)
                if not ok:
                    problems.append(f"{rel} YAML 解析失败：{why}")
            elif rel.endswith(".py"):
                compile(read_text(path), path, "exec")
                if rel.startswith("scripts/") and os.name == "posix" and not os.access(path, os.X_OK):
                    problems.append(f"{rel} 没有可执行位")
        except SyntaxError as exc:
            problems.append(f"{rel} 语法错误：{exc}")
        except (OSError, ValueError) as exc:
            problems.append(f"{rel} 解析失败：{exc}")

    for rel in rels:
        if not rel.endswith((".md", ".json", ".yml", ".yaml", ".py", ".txt")):
            continue
        try:
            body = read_text(os.path.join(target, rel))
        except (OSError, UnicodeDecodeError):
            continue
        names = sorted(set(PLACEHOLDER_RE.findall(body)))
        if names:
            shown = ", ".join("{{%s}}" % n for n in names[:5])
            problems.append(f"{rel} 残留未渲染占位符：{shown}")

    # 各档生成物不同：写死引用会让 agent 照着 AGENTS.md 去读一个不存在的文件
    for rel in rels:
        if not rel.endswith((".md", ".py")):
            continue
        path = os.path.join(target, rel)
        if not os.path.isfile(path):
            continue
        for ref in sorted(set(re.findall(r"`(docs/[A-Za-z0-9_./-]+)`", read_text(path)))):
            if not os.path.exists(os.path.join(target, ref)):
                problems.append(f"{rel} 引用了未生成的文档：{ref}")

    # CI 与 verification 里写死一个没生成的脚本，项目首跑就是红的
    for rel in rels:
        if not rel.endswith((".md", ".yml", ".yaml")):
            continue
        path = os.path.join(target, rel)
        if not os.path.isfile(path):
            continue
        body = read_text(path)
        refs = set(re.findall(r"`(scripts/[A-Za-z0-9_./-]+\.py)`", body))
        refs |= set(re.findall(r"python3? (scripts/[A-Za-z0-9_./-]+\.py)", body))
        for ref in sorted(refs):
            if not os.path.isfile(os.path.join(target, ref)):
                problems.append(f"{rel} 引用了未生成的脚本：{ref}")

    if ci != "none":
        if not os.path.isfile(os.path.join(target, CI_PATH[ci])):
            problems.append(f"平台 CI 缺失：{CI_PATH[ci]}")
    for other in CI_PATH.values():
        if other != CI_PATH.get(ci) and os.path.exists(os.path.join(target, other)):
            problems.append(f"生成了不该存在的其他平台 CI：{other}")
    expected_dirs = set()
    if platform == "gitlab":
        expected_dirs.add(".gitlab")
    if ci == "gitee-go":
        expected_dirs.add(".workflow")
    for other_dir in (".gitlab", ".workflow", ".gitee"):
        if other_dir in expected_dirs:
            continue
        base = os.path.join(target, other_dir)
        if not os.path.isdir(base):
            continue
        if os.path.isfile(os.path.join(base, "ci.yml")) or os.path.isfile(
            os.path.join(base, "CODEOWNERS")
        ):
            problems.append(f"生成了不该存在的平台目录：{other_dir}/")

    # 校验脚本断言的是骨架自洽（validate_assets 会查 AGENTS.md 的资产地图）。
    # --adopt 也是全量重建，所以这里实跑：脚本自己只查骨架自有文件，宿主仓库的其它内容不参与。
    for script in (
        "scripts/validate_assets.py",
        "scripts/check_ledger_schema.py",
        "scripts/check_contracts.py",
    ):
        path = os.path.join(target, script)
        if not os.path.isfile(path):
            continue
        res = subprocess.run(
            [sys.executable, script], cwd=target, capture_output=True, text=True, timeout=180
        )
        if res.returncode != 0:
            tail = (res.stdout + res.stderr).strip().splitlines()[-6:]
            problems.append(f"{script} 退出码 {res.returncode}：" + " / ".join(tail))
    return problems


def drop_empty_tree(path: str) -> None:
    """删掉回滚后已空的目录树（--adopt 的备份目录），留着就是半成品。"""
    for base, _dirs, _names in os.walk(path, topdown=False):
        try:
            os.rmdir(base)
        except OSError:
            pass


def drop_exclude_line(exclude_path: str) -> None:
    """回滚后备份目录不存在了，本次追加的 ignore 条目要一起撤掉。"""
    try:
        lines = read_text(exclude_path).splitlines()
    except OSError:
        return
    keep = [line for line in lines if line.strip() != BACKUP_DIR + "/"]
    if len(keep) == len(lines):
        return
    try:
        with open(exclude_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(keep) + ("\n" if keep else ""))
    except OSError:
        pass


def rollback(
    target: str,
    written: list[str],
    backups: dict,
    made_dirs: list[str],
    moved: list[tuple[str, str]] = (),
    backup_root: str = "",
    exclude_path: str | None = None,
) -> None:
    """撤销本次写入。--adopt 迁出的原文件必须挪回原位：它们才是用户的工作区内容。"""
    for rel in reversed(written):
        path = os.path.join(target, rel)
        try:
            if path in backups:
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(backups[path])
            elif os.path.isfile(path):
                os.remove(path)
        except OSError:
            pass
    for rel, dest_rel in reversed(moved):
        dest = os.path.join(target, dest_rel)
        if not os.path.exists(dest):
            continue
        src = os.path.join(target, rel)
        try:
            os.makedirs(os.path.dirname(src), exist_ok=True)
            os.replace(dest, src)
        except OSError:
            pass
    for path in sorted(made_dirs, key=len, reverse=True):
        try:
            os.rmdir(path)
        except OSError:
            pass
    if backup_root:
        drop_empty_tree(backup_root)
        try:  # 备份目录清空后，.tmp 本身也不该留
            os.rmdir(os.path.dirname(backup_root))
        except OSError:
            pass
    if exclude_path:
        drop_exclude_line(exclude_path)


def build_context(
    name: str,
    project_type: str,
    owner: str | None,
    mode: str,
    platform: str,
    ci: str,
    rels: list[str],
    created_at: str,
    updated_at: str,
) -> dict:
    ctx = {
        "PROJECT_NAME": name,
        "PROJECT_TYPE": project_type,
        "PROJECT_TYPE_LABEL": TYPE_LABELS.get(project_type, project_type),
        # 默认值不带冒号：它会进 cards/agent-card.yaml，`key: TODO(owner): x` 不是合法 YAML
        "OWNER": owner or "TODO(owner)",
        "DATE": today(),
        "PLATFORM": platform,
        "CI_TYPE": ci,
        "MODE": mode,
        "SKILL_VERSION": SKILL_VERSION,
        "SKELETON_VERSION": SKELETON_VERSION,
        "ASSET_MAP": asset_map(rels),
        "PROMOTED_RULES": promoted_rules(mode),
        "CODEOWNERS_STATE": codeowners_state(platform, mode, bool(owner)),
        "GENERATED_FILES_JSON": json.dumps(sorted(rels), ensure_ascii=False),
        "CREATED_AT": created_at,
        "UPDATED_AT": updated_at,
    }
    ctx.update(mode_doc_refs(rels, ctx["OWNER"]))
    return ctx


def plan_and_render(
    tpl_dir: str, plan: list[tuple[str, str]], ctx: dict
) -> tuple[list[tuple[str, str]], list[str]]:
    rendered: list[tuple[str, str]] = []
    problems: list[str] = []
    for rel, tpl in plan:
        if tpl == "":
            rendered.append((rel, ""))
            continue
        src = os.path.join(tpl_dir, tpl)
        if not os.path.isfile(src):
            raise Abort(1, f"模板缺失：{tpl}（skill 安装不完整，请重装 init-project）")
        body, missing = render(read_text(src), ctx)
        if missing:
            problems.append(f"{rel} 使用了未定义占位符：{', '.join(missing)}")
        rendered.append((rel, body))
    return rendered, problems


def patch_asset_region(old: str, new_asset_map: str) -> str | None:
    """只替换 AGENTS.md 里 ASSET_MAP 标记区的内容，保留其余手写内容。"""
    begin = "<!-- ASSET_MAP:BEGIN"
    end = "<!-- ASSET_MAP:END -->"
    i = old.find(begin)
    j = old.find(end)
    if i < 0 or j < 0 or j < i:
        return None
    head_end = old.find("\n", i)
    if head_end < 0 or head_end > j:
        return None
    return old[: head_end + 1] + new_asset_map + "\n" + old[j:]


def upgrade_prev_context(manifest: dict, ctx: dict) -> dict:
    """按 manifest 重建初始化时的渲染上下文，用来判断 AGENTS.md 里哪些说法已经过期。"""
    files = [str(rel) for rel in (manifest.get("generated_files") or [])]
    prev_mode = str(manifest.get("mode") or ctx["MODE"])
    prev_platform = str(manifest.get("platform") or ctx["PLATFORM"])
    prev_type = str(manifest.get("project_type") or ctx["PROJECT_TYPE"])
    has_codeowners = "CODEOWNERS" in files or ".gitlab/CODEOWNERS" in files
    prev = dict(ctx)
    prev.update(
        {
            "MODE": prev_mode,
            "PLATFORM": prev_platform,
            "CI_TYPE": str(manifest.get("ci") or ctx["CI_TYPE"]),
            "PROJECT_TYPE": prev_type,
            "PROJECT_TYPE_LABEL": TYPE_LABELS.get(prev_type, prev_type),
            "GITIGNORE": str(manifest.get("gitignore") or ctx["GITIGNORE"]),
            "ASSET_MAP": asset_map(files),
            "GENERATED_FILES_JSON": json.dumps(sorted(files), ensure_ascii=False),
            "PROMOTED_RULES": promoted_rules(prev_mode),
            "CODEOWNERS_STATE": codeowners_state(prev_platform, prev_mode, has_codeowners),
        }
    )
    prev.update(mode_doc_refs(files, prev["OWNER"]))
    return prev


def stale_agents_lines(
    old_ctx: dict, new_ctx: dict, tpl_dir: str, current: str
) -> list[tuple[str, str]]:
    """找出 AGENTS.md 里仍写着旧档位说法的行，返回 (旧行, 本档应有的新行)。

    --upgrade 不覆盖已有文件（人手写过的内容不能被脚本冲掉），但档位文字静默过期同样有害：
    升级后 AGENTS.md 还在说「本档不含 docs/PROJECT_STATE.md」，而文件其实已经生成。
    """
    src = read_text(os.path.join(tpl_dir, "AGENTS.md"))
    # 资产地图行数随档位变，先替换成定长标记，两侧才能逐行对齐
    old_body, _ = render(src, {**old_ctx, "ASSET_MAP": "@@MAP@@"})
    new_body, _ = render(src, {**new_ctx, "ASSET_MAP": "@@MAP@@"})
    old_lines, new_lines = old_body.splitlines(), new_body.splitlines()
    if len(old_lines) != len(new_lines):
        return []
    present = set(current.splitlines())
    found: list[tuple[str, str]] = []
    for before, after in zip(old_lines, new_lines):
        if before == after:
            continue
        if before.strip() in present and after.strip() not in present:
            found.append((before.strip(), after.strip()))
    return found


def backup_root_for(target: str) -> str:
    """每次接入一个新目录，避免同秒内两次运行互相覆盖。"""
    base = os.path.join(target, BACKUP_DIR, datetime.now().strftime("%Y%m%d-%H%M%S"))
    root, idx = base, 1
    while os.path.exists(root):
        idx += 1
        root = f"{base}-{idx}"
    return root


def ensure_exclude(target: str) -> tuple[str | None, bool]:
    """让 git 忽略迁出目录。只动 .git/info/exclude，不碰 .gitignore（不改用户的入库决策）。

    第二个返回值表示本次是否真的追加了条目——回滚时只撤自己加的那一行。
    """
    if not os.path.isdir(os.path.join(target, ".git")):
        return None, False
    exclude_path = os.path.join(target, ".git", "info", "exclude")
    lines = read_text(exclude_path).splitlines() if os.path.isfile(exclude_path) else []
    if BACKUP_DIR + "/" in (line.strip() for line in lines):
        return exclude_path, False
    ensure_dir(os.path.dirname(exclude_path), [])
    with open(exclude_path, "a", encoding="utf-8", newline="\n") as fh:
        if lines and lines[-1].strip():
            fh.write("\n")
        fh.write(BACKUP_DIR + "/\n")
    return exclude_path, True


def run(argv: list[str]) -> int:
    args = parse_args(argv)
    target = os.path.abspath(args.target)
    name = args.name or os.path.basename(target.rstrip(os.sep)) or "project"

    if re.search(r'["\\\x00-\x1f]', name):
        raise Abort(1, f"--name 含引号 / 反斜杠 / 控制字符，无法安全写入 JSON：{name!r}")

    manifest = load_manifest(target)
    upgrading = args.upgrade
    adopting = args.adopt
    if adopting and upgrading:
        raise Abort(
            1,
            "--adopt 与 --upgrade 互斥：--upgrade 升级本 skill 生成的骨架，--adopt 接入存量项目",
        )
    if adopting and args.force:
        raise Abort(1, "--adopt 与 --force 互斥：--adopt 把冲突文件迁到备份后重写，--force 原位覆盖，两条路不能同时走")
    pruning = args.prune
    if pruning and adopting:
        raise Abort(1, "--prune 与 --adopt 互斥：--adopt 已把冲突文件全部迁进备份，不需要再挑旧骨架遗留")
    if pruning and not upgrading:
        raise Abort(
            1,
            f"--prune 只能配合 --upgrade：哪些文件是旧骨架遗留，要拿 {MANIFEST} 对账才知道",
        )
    if upgrading and manifest is None:
        raise Abort(1, f"{target} 没有 {MANIFEST}，--upgrade 只能用于已初始化的目录；请先去掉 --upgrade 初始化")
    if adopting and manifest is not None:
        warn(
            f"{target} 已有 {MANIFEST}（本 skill 生成过）：只想升级本 skill 的骨架应改用 --upgrade；"
            f"本次按 --adopt 执行，冲突文件会迁进 {BACKUP_DIR}/ 后重建"
        )

    project_type = resolve_project_type(args, manifest, upgrading)
    prev_mode = str(manifest.get("mode") or "") if upgrading else ""
    if args.mode:
        if upgrading and MODE_RANK.get(args.mode, -1) < MODE_RANK.get(prev_mode, 0):
            raise Abort(1, f"不支持降级：当前 mode={prev_mode}，请求 --mode {args.mode}")
        mode, mode_source = args.mode, "explicit"
    elif upgrading:
        mode, mode_source = prev_mode, "manifest"
    else:
        default_mode = TYPE_DEFAULT_MODE.get(project_type, "minimal")
        if sys.stdin.isatty():
            mode, mode_source = ask_mode(default_mode), "interactive"
        else:
            mode, mode_source = default_mode, "type-default"

    if mode not in MODES:
        raise Abort(1, f"--mode 只能是 {', '.join(MODES)}")
    if args.with_evals and MODE_RANK[mode] < 2:
        raise Abort(1, f"eval 需要 standard 模式：--mode {mode} 不支持 --with-evals")
    if args.with_knowledge and project_type in ("agent", "plain"):
        raise Abort(
            1,
            f"{project_type.upper()} 项目不使用知识库：去掉 --with-knowledge，"
            "或改用 --type RAG|HYBRID",
        )
    with_knowledge = project_type == "rag" or args.with_knowledge
    with_contracts = args.with_contracts or args.with_cards
    if args.with_cards and not args.with_contracts:
        note("--with-cards 隐含 --with-contracts：card 声明的工具必须在 contracts/ 下有契约")
    with_prompts = args.with_prompts
    with_cards = args.with_cards

    if upgrading and manifest:
        with_contracts = with_contracts or bool(manifest.get("with_contracts"))
        with_prompts = with_prompts or bool(manifest.get("with_prompts"))
        with_knowledge = with_knowledge or bool(manifest.get("with_knowledge"))
        with_cards = with_cards or bool(manifest.get("with_cards"))

    owner = args.owner
    if owner and not (OWNER_RE.match(owner) or EMAIL_RE.match(owner)):
        warn(
            f"--owner={owner} 不匹配 ^@[\\w.-]+(/[\\w.-]+)?$ 或 email；已按原样写入，"
            "CODEOWNERS 可能失效"
        )

    natural, natural_src = None, "none"
    if args.platform:
        try:
            natural, natural_src = detect_natural(target)
        except Abort:
            natural, natural_src = None, "none"
    if args.platform:
        platform, source = args.platform, "explicit"
        if natural and natural != platform:
            warn(
                f"--platform={platform} 与检测结果 {natural}（via {natural_src}）冲突，"
                "按显式值执行"
            )
    else:
        natural, natural_src = detect_natural(target)
        if natural:
            platform, source = natural, natural_src
            if source.startswith("artifact:.github"):
                note(
                    ".github/workflows 无法区分 github 与 gitea，按 github 处理；"
                    "若实为 gitea 请显式传 --platform gitea"
                )
        else:
            print("DETECTED platform=<undetermined> via none")
            raise Abort(2, undetermined_message(args, target, name, mode, project_type))

    print(f"DETECTED platform={platform} via {source}")
    if mode_source == "type-default":
        note(f"未传 --mode，按 --type {project_type} 取默认档位 {mode}；要换档位显式传 --mode")

    gitignore = resolve_gitignore(args, manifest, upgrading)
    if gitignore == "ignore" and not args.dry_run and git_dir_of(target) is None:
        raise Abort(
            1,
            f"{target} 不是 git 仓库：ignore 模式要把条目写进 .git/info/exclude；"
            "先 git init，或改用 --gitignore commit|none",
        )

    ci = resolve_ci(args, platform, manifest if upgrading else None)
    gates = gate_scripts(mode, with_contracts)
    plan = build_plan(
        mode,
        platform,
        ci,
        with_contracts,
        with_prompts,
        with_knowledge,
        with_cards,
        has_owner=bool(owner),
    )

    # 骨架文件集只由本次档位决定，不与旧 manifest 求并集：旧骨架多出来的文件不属于本档骨架，
    # 并进清单会出现在资产地图里；文件已被删时还会让自检整体失败。
    rels = [rel for rel, _ in plan] + [MANIFEST]
    prev_files = set(manifest.get("generated_files") or []) if (upgrading and manifest) else set()
    orphans = sorted(prev_files - set(rels) - {GITIGNORE_TPL})
    # 没给 --prune 时一个都不动：默认行为仍是「只报警、不删不改」。
    prunable = (
        [rel for rel in orphans if os.path.isfile(os.path.join(target, rel))] if pruning else []
    )
    if orphans and not pruning:
        warn(
            f"旧骨架遗留 {len(orphans)} 个文件不属于本档骨架（未删除、未改动，已从清单移除）：\n"
            f"      {'、'.join(orphans)}\n"
            f"      要保留就把它们的内容并入新骨架的对应文档；不要的加 --prune 让脚本挪进备份"
        )
    elif prunable:
        note(
            f"--prune：{len(prunable)} 个旧骨架遗留文件将挪进 {BACKUP_DIR}/<时间戳>/ 备份，再从工作区移除"
        )

    created_at = str(manifest.get("created_at")) if (upgrading and manifest) else now_iso()
    ctx = build_context(
        name, project_type, owner, mode, platform, ci, rels, created_at, now_iso()
    )
    ctx.update(
        {
            "GITIGNORE": gitignore,
            "WITH_CI": "true" if ci != "none" else "false",
            "WITH_EVALS": "true" if MODE_RANK[mode] >= 2 else "false",
            "WITH_CONTRACTS": "true" if with_contracts else "false",
            "WITH_PROMPTS": "true" if with_prompts else "false",
            "WITH_KNOWLEDGE": "true" if with_knowledge else "false",
            "WITH_CARDS": "true" if with_cards else "false",
            "VERIFY_EXTRA_GATES": verify_extra_gates(gates),
            "CI_EXTRA_GH": ci_extra("github", gates),
            "CI_EXTRA_GL": ci_extra("gitlab", gates),
            "CI_EXTRA_GITEE": ci_extra("gitee", gates),
        }
    )

    tpl_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    plan = plan + [(MANIFEST, MANIFEST + ".tpl")]
    rendered, render_problems = plan_and_render(tpl_dir, plan, ctx)
    if render_problems:
        for item in render_problems:
            err(item)
        raise Abort(1, "占位符渲染失败，未写入任何文件")

    conflicts: list[str] = []
    to_write: list[tuple[str, str, str | None]] = []
    updated: set[str] = set()
    skipped: list[str] = []
    moved: list[tuple[str, str]] = []
    pruned: list[tuple[str, str]] = []
    backup_root = backup_root_for(target) if (adopting or pruning) else ""
    for rel, body in rendered:
        path = os.path.join(target, rel)
        if not os.path.isfile(path):
            to_write.append((rel, body, None))
            continue
        old = read_text(path)
        if adopting:
            dest = os.path.join(backup_root, rel)
            moved.append((rel, os.path.relpath(dest, target)))
            if not args.dry_run:
                ensure_dir(os.path.dirname(dest), [])
                os.replace(path, dest)
            to_write.append((rel, body, None))
            continue
        if upgrading:
            if rel == MANIFEST:
                to_write.append((rel, body, old))
                updated.add(rel)
                continue
            if rel == "AGENTS.md":
                for before, after in stale_agents_lines(
                    upgrade_prev_context(manifest, ctx), ctx, tpl_dir, old
                ):
                    warn(
                        f"AGENTS.md 仍写着旧档位说法「{before}」\n"
                        f"      本档应改为「{after}」；--upgrade 不覆盖已有内容，请手工改"
                    )
                patched = patch_asset_region(old, ctx["ASSET_MAP"])
                if patched is None:
                    warn("AGENTS.md 缺少 ASSET_MAP 标记区，--upgrade 不修改它；请手工补全资产地图")
                    skipped.append(rel)
                elif patched == old:
                    skipped.append(rel)
                else:
                    to_write.append((rel, patched, old))
                    updated.add(rel)
                continue
            skipped.append(rel)
            continue
        if rel == MANIFEST and manifest_equal(old, body):
            skipped.append(rel)
            continue
        if old == body:
            skipped.append(rel)
            continue
        if not args.force:
            conflicts.append(rel)
            continue
        to_write.append((rel, body, old))

    if conflicts:
        for rel in conflicts:
            err(f"冲突（已存在且内容不同）：{rel}")
        raise Abort(
            1,
            f"{len(conflicts)} 个文件冲突；确认要覆盖后加 --force，或换一个空目录",
        )

    if args.dry_run:
        print(
            f"[DRY-RUN] 目标 {target}（mode={mode} type={project_type.upper()}"
            f" platform={platform} ci={ci}）"
        )
        for rel, _, old in to_write:
            label = "UPDATE" if rel in updated else ("OVERWRITE" if old is not None else "CREATE")
            print(f"  {label:<9} {rel}")
        for rel, dest_rel in moved:
            print(f"  MOVE      {rel} -> {dest_rel}")
        for rel in prunable:
            print(f"  PRUNE     {rel} -> {os.path.relpath(os.path.join(backup_root, rel), target)}")
        for rel in skipped:
            print(f"  SKIP      {rel}")
        if gitignore == "commit":
            print(f"  IGNORE    {GITIGNORE_TPL}（追加 init-project 管理块，块外内容不动）")
        elif gitignore == "ignore":
            entries = anchored_entries(rels)
            print(f"  IGNORE    .git/info/exclude（追加 {len(entries)} 条 / 锚定规则）")
            for entry in entries:
                print(f"            {entry}")
            healed = stale_exclude_rule(target)
            if healed:
                print(f"  IGNORE    清理历史误写规则 {healed}（它会让 .gitignore 自己无法入库）")
        moved_part = f"，迁出 {len(moved)} 个" if moved else ""
        print(f"[DRY-RUN] 将写 {len(to_write)} 个文件{moved_part}，跳过 {len(skipped)} 个；未落盘。")
        return 0

    made_dirs: list[str] = []
    backups: dict[str, str] = {}
    written: list[str] = []
    exclude_added: str | None = None
    if (adopting and moved) or (pruning and prunable):
        exclude_path, added = ensure_exclude(target)
        if added:
            exclude_added = exclude_path
    try:
        ensure_dir(target, made_dirs)
        # 先挪走旧骨架遗留再写新骨架：挪动失败时 to_write 还没开始，回滚只需还原挪动。
        for rel in prunable:
            src = os.path.join(target, rel)
            dest = os.path.join(backup_root, rel)
            ensure_dir(os.path.dirname(dest), [])
            os.replace(src, dest)
            pruned.append((rel, os.path.relpath(dest, target)))
            print(f"PRUNE {rel}")
        for rel, body, old in to_write:
            path = os.path.join(target, rel)
            ensure_dir(os.path.dirname(path), made_dirs)
            if rel in updated:
                print(f"UPDATE {rel}")
            elif old is not None:
                backups[path] = old
                print(f"OVERWRITE {rel}")
            if old is not None and path not in backups:
                backups[path] = old
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(body)
            written.append(rel)
            if rel.startswith("scripts/") and rel.endswith(".py") and os.name == "posix":
                os.chmod(path, 0o755)
        if gitignore == "commit":
            gi_path = os.path.join(target, GITIGNORE_TPL)
            old_gi = read_text(gi_path) if os.path.isfile(gi_path) else ""
            new_gi = merge_gitignore(old_gi, read_text(os.path.join(tpl_dir, GITIGNORE_TPL)))
            if new_gi == old_gi:
                skipped.append(GITIGNORE_TPL)
            else:
                if old_gi:
                    backups[gi_path] = old_gi
                with open(gi_path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(new_gi)
                written.append(GITIGNORE_TPL)
                print(f"{'UPDATE' if old_gi else 'CREATE'} {GITIGNORE_TPL}（管理块）")
    except OSError as exc:
        rollback(target, written, backups, made_dirs, moved + pruned, backup_root, exclude_added)
        raise Abort(1, f"写入失败，已回滚：{exc}")

    problems = self_check(target, rels, mode, platform, ci)
    if problems:
        rollback(target, written, backups, made_dirs, moved + pruned, backup_root, exclude_added)
        for item in problems:
            err(item)
        # 回滚会还原备份内容（--force/--upgrade）与迁出的原文件（--adopt），
        # 这些路径本就该存在，不能算残留。
        restored = {os.path.join(target, rel) for rel in backups}
        restored |= {os.path.join(target, rel) for rel, _ in moved}
        leftover = [
            p
            for p in written
            if os.path.join(target, p) not in restored and os.path.exists(os.path.join(target, p))
        ]
        if leftover:
            print("残留文件（回滚未清理干净，请手工删除）：")
            for rel in leftover:
                print(f"  - {rel}")
        raise Abort(1, "自检失败，已回滚本次写入")

    if gitignore == "ignore":
        exclude_path, added, healed = append_exclude(target, anchored_entries(rels))
        print("")
        print(f"忽略（本地叠加层）：{exclude_path} 新增 {len(added)} 条规则")
        for entry in added:
            print(f"  + {entry}")
        if healed:
            print(f"  - {healed}（历史误写规则已删：它会让 .gitignore 自己无法入库）")
        print("  条目一律以 / 锚定仓库根，不会误伤 assets/AGENTS.md 这类同名文件")
        print("  这些文件不入库：别人克隆后看不到，跨机器同步需 dsh-sync-all 类插件")
    elif gitignore == "commit":
        audit_ignored(target, rels)

    print("")
    print("创建：")
    for rel in written:
        print(f"  + {rel}")
    if skipped:
        print("跳过（内容一致，或 --upgrade 保留已有文件）：")
        for rel in skipped:
            print(f"  = {rel}")
    if moved:
        print("迁出（已存在，原样挪进备份目录；回填并核对完再人工确认删除）：")
        for rel, dest_rel in moved:
            print(f"  → {rel}  ->  {dest_rel}")
    if pruned:
        print(f"移除（旧骨架遗留，已挪进备份目录；确认没别处引用后删 {BACKUP_DIR}/）：")
        for rel, dest_rel in pruned:
            print(f"  - {rel}  ->  {dest_rel}")
    print("")
    print(f"目标：{target}")
    mode_hint = "（--type 默认）" if mode_source == "type-default" else ""
    print(
        f"模式：{mode}{mode_hint}  类型：{project_type.upper()}"
        f"（{TYPE_LABELS.get(project_type, project_type)}）  平台：{platform}  CI：{ci}"
    )
    print(f"忽略：{GITIGNORE_HINTS[gitignore]}")
    moved_part = f"，迁出 {len(moved)} 个" if moved else ""
    pruned_part = f"，移除 {len(pruned)} 个" if pruned else ""
    print(f"汇总：写入 {len(written)} 个{moved_part}{pruned_part}，跳过 {len(skipped)} 个，冲突 0 个")
    print("")
    print("平台强制力提示：")
    print(f"  - {platform_hint(platform, mode, ci, bool(owner))}")
    if adopting:
        print("")
        print("存量项目接入（回填 → 断言 → 人工确认删除）：")
        print(f"  - 骨架已按新档位重建；旧文件原样躺在 {BACKUP_DIR}/，不会丢，也不自动删")
        print("  - 回填：把备份里的红线摘要、禁止路径、人工批准清单、门禁命令搬进新 AGENTS.md")
        print(f"  - 核对：每行一条 grep 正则存成 {BACKUP_DIR}/alive-checklist.txt，逐条 grep 确认存活")
        print("  - 最后才人工确认删备份；删前 grep 旧文件名，确认没有别处还指着它")
    print("")
    print("下一步：")
    steps: list[str] = []
    if adopting and moved:
        steps.append("回填旧条目到新 AGENTS.md，再跑下面两个校验确认没漏")
    else:
        todo_files = ["AGENTS.md", "docs/verification.md"]
        if "docs/product.md" in rels:
            todo_files.append("docs/product.md")
        steps.append(f"填 {' / '.join(todo_files)} 里的 TODO(owner)")
    steps.extend(f"python scripts/{script}.py" for script in ["validate_assets", "check_ledger_schema"] + gates)
    if pruned:
        steps.append(
            f"grep -rn 旧文件名 确认没有别处还引用后，删掉 {BACKUP_DIR}/（备份在 {backup_root}）"
        )
    # 目标不是 git 仓库时脚本不替用户 init（仓库归用户所有），下一步必须自带 git init，
    # 否则照抄这行会在非 git 目录直接 fatal: not a git repository。
    if os.path.isdir(os.path.join(target, ".git")):
        steps.append("git add -A && git commit -m 'chore: 初始化 v0.1 骨架'")
    else:
        steps.append("git init && git add -A && git commit -m 'chore: 初始化 v0.1 骨架'")
    for idx, text in enumerate(steps, start=1):
        print(f"  {idx}. {text}")
    return 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="init_project.py",
        description="生成 Agent/RAG 项目 v0.1 最小可运营骨架（默认 minimal）",
    )
    parser.add_argument("--target", required=True, help="目标目录，不存在则创建")
    parser.add_argument("--name", default=None, help="项目名，默认取目标目录名")
    parser.add_argument("--type", dest="project_type", default=None, type=str.lower,
                        choices=PROJECT_TYPES,
                        help="项目类型：AGENT / RAG / HYBRID / PLAIN（大小写均可）；"
                             "不传则交互提问，非交互环境按 AGENT")
    parser.add_argument("--owner", default=None, help="CODEOWNERS owner：@org/team 或 email")
    parser.add_argument(
        "--mode", default=None, type=str.lower, choices=MODES,
        help="骨架档位（大小写均可）：NANO 最小 / MINIMAL 加协作治理 / STANDARD 加工程化；"
             "不传则按 --type 取默认并交互提问，非交互环境直接用该默认",
    )
    parser.add_argument("--platform", default=None, choices=PLATFORMS,
                        help="托管平台；不传则按阶梯探测，探测失败 exit 2")
    parser.add_argument("--ci", default=None, help="CI 类型，默认取平台默认值")
    parser.add_argument("--with-ci", dest="with_ci", action="store_true",
                        help="显式要求生成 CI（与 --ci none 冲突时忽略并警告）")
    parser.add_argument("--with-evals", dest="with_evals", action="store_true",
                        help="standard 已隐含，nano/minimal 传了报错")
    parser.add_argument("--with-contracts", dest="with_contracts", action="store_true")
    parser.add_argument("--with-prompts", dest="with_prompts", action="store_true")
    parser.add_argument("--with-knowledge", dest="with_knowledge", action="store_true",
                        help="rag 必建；hybrid 需显式；agent / plain 传了报错")
    parser.add_argument("--with-cards", dest="with_cards", action="store_true")
    parser.add_argument(
        "--gitignore", dest="gitignore", default=None, choices=GITIGNORE_MODES,
        help="生成物是否让 git 忽略：commit=全部入库（推荐，默认）/ ignore=写 .git/info/exclude / none=不管",
    )
    parser.add_argument("--dry-run", dest="dry_run", action="store_true", help="只打印计划，不落盘")
    parser.add_argument("--force", action="store_true", help="覆盖冲突文件，逐行打印 OVERWRITE")
    parser.add_argument("--upgrade", action="store_true", help="只补新增文件，不改已有文件")
    parser.add_argument(
        "--adopt",
        action="store_true",
        help=f"存量项目接入：冲突文件原样迁进 {BACKUP_DIR}/ 备份，再按新档位重建整套骨架，"
             "回填后人工确认删备份；与 --force / --upgrade 互斥",
    )
    parser.add_argument(
        "--prune",
        action="store_true",
        help=f"配合 --upgrade：把旧骨架遗留、本档不再生成的文件挪进 {BACKUP_DIR}/ 备份后从工作区移除，"
             f"确认没别处引用再删备份；与 --adopt 互斥",
    )
    return parser.parse_args(argv)


def main() -> int:
    try:
        return run(sys.argv[1:])
    except Abort as exc:
        lines = str(exc.message).splitlines() or [""]
        err(lines[0])
        for line in lines[1:]:
            print(line)
        return exc.code
    except KeyboardInterrupt:
        print("已中断")
        return 1


if __name__ == "__main__":
    sys.exit(main())
