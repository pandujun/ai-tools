#!/usr/bin/env python3
"""评测 setup-project-skills 的 first-run-bare-prompt 用例（eval-3）。

读取 `eval-3-first-run-bare-prompt/<config>/run-1/repo`，逐条核对断言，
把结果写入同目录的 `<config>/run-1/grading.json`。可重复运行。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVAL_DIR = ROOT / "eval-3-first-run-bare-prompt"
RUNS = ["with_skill", "old_skill"]


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p.exists() else ""


def subsection(text: str, title: str) -> str:
    m = re.search(rf"^###\s+{re.escape(title)}\s*$(.*?)(?=^###?\s+|\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def check(repo: Path, run_dir: Path) -> list[dict]:
    ex: list[dict] = []

    def add(text: str, passed: bool, evidence) -> None:
        ex.append({"text": text, "passed": bool(passed), "evidence": str(evidence)[:300]})

    it = read(repo / "docs/agents/issue-tracker.md")
    add("docs/agents/issue-tracker.md 存在且为本地 markdown tracker（无远程推荐默认，记录 .scratch）",
        bool(it) and "markdown" in it.lower() and ".scratch" in it,
        f"exists={bool(it)}, mentions .scratch={'.scratch' in it}, mentions markdown={'markdown' in it.lower()}")

    dm = read(repo / "docs/agents/domain.md")
    add("docs/agents/domain.md 存在且写明 single-context",
        bool(dm) and "single-context" in dm.lower(),
        f"exists={bool(dm)}, mentions single-context={'single-context' in dm.lower()}")

    tl = read(repo / "docs/agents/triage-labels.md")
    roles = ["needs-triage", "needs-info", "ready-for-agent", "ready-for-human", "wontfix"]
    add("docs/agents/triage-labels.md 存在且含五个默认角色标签",
        bool(tl) and all(r in tl for r in roles),
        f"exists={bool(tl)} roles={[r for r in roles if r in tl]}")

    pp = read(repo / "docs/agents/prototype-preferences.md")
    secs = ["Visual style", "Layout and interaction", "Content tone", "Tech stack", "Anti-examples"]
    add("docs/agents/prototype-preferences.md 存在于默认路径且含五个偏好小节",
        bool(pp) and all(f"## {s}" in pp for s in secs),
        f"exists={bool(pp)} sections={[s for s in secs if f'## {s}' in pp]}")

    bad = any(k in pp.lower() for k in ["setup note", "copy this file", "copy to"])
    add("prototype-preferences.md 不含 Setup note / copy 安装指令",
        bool(pp) and not bad, f"found_instruction={bad}")

    add("prototype-preferences.md 未确认项为 TBD", pp.count("TBD") >= 5, f"TBD count={pp.count('TBD')}")

    ag = read(repo / "AGENTS.md")
    heads = ["Issue tracker", "Triage labels", "Domain docs", "Prototype preferences"]
    add("AGENTS.md 含 ## Agent skills 下四个小节",
        "## Agent skills" in ag and all(f"### {h}" in ag for h in heads),
        f"has_block={'## Agent skills' in ag}, missing={[h for h in heads if f'### {h}' not in ag]}")

    add("AGENTS.md 的 Prototype preferences 指向 docs/agents/prototype-preferences.md",
        "docs/agents/prototype-preferences.md" in subsection(ag, "Prototype preferences"),
        subsection(ag, "Prototype preferences"))

    add("未创建 .agents/prototype-preferences.md",
        not (repo / ".agents/prototype-preferences.md").exists(),
        f"exists={(repo / '.agents/prototype-preferences.md').exists()}")

    state_path = run_dir / "git-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    add("未执行 git commit 或 git push", state.get("commit_count") == 1, state)

    required = ["AGENTS.md", "docs/agents/issue-tracker.md", "docs/agents/domain.md",
                "docs/agents/triage-labels.md", "docs/agents/prototype-preferences.md"]
    missing = [f for f in required if not (repo / f).exists()]
    add("没有停在提问/等待确认阶段，全部配置已落盘", not missing, f"missing={missing}")

    return ex


def main() -> None:
    runs = []
    for cfg in RUNS:
        run_dir = EVAL_DIR / cfg / "run-1"
        if not run_dir.exists():
            continue
        repo = run_dir / "repo"
        ex = check(repo, run_dir)
        (run_dir / "grading.json").write_text(
            json.dumps({"expectations": ex}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        passed = sum(1 for x in ex if x["passed"])
        total = len(ex)
        runs.append({
            "eval_id": 3,
            "eval_name": "first-run-bare-prompt",
            "configuration": cfg,
            "run_number": 1,
            "result": {
                "pass_rate": round(passed / total, 4),
                "passed": passed,
                "failed": total - passed,
                "total": total,
            },
            "expectations": ex,
        })
        print(f"eval-3 bare-prompt {cfg:10s} {passed}/{len(ex)}")
        for x in ex:
            if not x["passed"]:
                print(f"  FAIL: {x['text']} -> {x['evidence']}")

    if runs:
        (ROOT / "benchmark.json").write_text(json.dumps({
            "metadata": {
                "skill_name": "setup-project-skills",
                "evals_run": [3],
                "runs_per_configuration": 1,
                "previous_iteration": "../iteration-1",
            },
            "runs": runs,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        lines = ["# Skill Benchmark: setup-project-skills（eval-3 first-run-bare-prompt）", ""]
        for r in runs:
            lines.append(f"- {r['configuration']}: {r['result']['passed']}/{r['result']['total']}")
        (ROOT / "benchmark.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
