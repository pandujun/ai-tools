#!/usr/bin/env python3
"""生成 setup-project-skills 行为评测的 grading.json 与 benchmark.json。

每个 run 的工作副本在 `<run>/<config>/run-1/repo`（由 fixtures 复制后交给子代理执行，
不包含 .git）。断言由本脚本逐条核对生成，证据写入 grading.json。
"""
from __future__ import annotations

import json
import re
import subprocess
import statistics
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILL_DIR = ROOT.parents[2] / "setup-project-skills"
EVALS = json.loads((SKILL_DIR / "evals" / "evals.json").read_text(encoding="utf-8"))["evals"]
# 只评测本次迭代实际跑过的用例（eval-3 起在 iteration-2 里跑）
EVALS = [e for e in EVALS if (ROOT / f"eval-{e['id']}-with-skill").exists()]
SUFFIXES = {0: "first-run", 1: "rerun", 2: "legacy-custom"}
RUNS = [("with_skill", "with-skill"), ("old_skill", "old-skill")]


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p.exists() else ""


def section(text: str, title: str) -> str:
    m = re.search(rf"^##\s+{re.escape(title)}\s*$(.*?)(?=^##\s+|\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def subsection(text: str, title: str) -> str:
    m = re.search(rf"^###\s+{re.escape(title)}\s*$(.*?)(?=^###?\s+|\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def git_state(run_dir: Path) -> dict:
    p = run_dir / "run-1" / "git-state.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def check(eval_id: int, run_dir: Path, repo: Path) -> list[dict]:
    ex: list[dict] = []

    def add(text: str, passed: bool, evidence) -> None:
        ex.append({"text": text, "passed": bool(passed), "evidence": str(evidence)[:300]})

    if eval_id == 0:
        it = read(repo / "docs/agents/issue-tracker.md")
        add("docs/agents/issue-tracker.md exists and is local markdown",
            bool(it) and "markdown" in it.lower() and ".scratch" in it,
            f"exists={bool(it)}, mentions .scratch={'.scratch' in it}")
        dm = read(repo / "docs/agents/domain.md")
        add("docs/agents/domain.md exists and states single-context",
            bool(dm) and "single-context" in dm.lower(), f"exists={bool(dm)}")
        tl = read(repo / "docs/agents/triage-labels.md")
        roles = ["needs-triage", "needs-info", "ready-for-agent", "ready-for-human", "wontfix"]
        add("docs/agents/triage-labels.md exists with five default labels",
            bool(tl) and all(r in tl for r in roles),
            f"exists={bool(tl)} roles={[r for r in roles if r in tl]}")
        pp = read(repo / "docs/agents/prototype-preferences.md")
        secs = ["Visual style", "Layout and interaction", "Content tone", "Tech stack", "Anti-examples"]
        add("docs/agents/prototype-preferences.md exists with five preference sections",
            bool(pp) and all(f"## {s}" in pp for s in secs),
            f"exists={bool(pp)} sections={[s for s in secs if f'## {s}' in pp]}")
        bad = any(k in pp.lower() for k in ["setup note", "copy this file", "copy to"])
        add("prototype-preferences.md has no copy/setup-note path instructions",
            bool(pp) and not bad, f"found_instruction={bad}")
        add("prototype-preferences.md keeps unconfirmed values as TBD", pp.count("TBD") >= 5,
            f"TBD count={pp.count('TBD')}")
        ag = read(repo / "AGENTS.md")
        heads = ["Issue tracker", "Triage labels", "Domain docs", "Prototype preferences"]
        add("AGENTS.md has ## Agent skills with four subsections",
            "## Agent skills" in ag and all(f"### {h}" in ag for h in heads),
            f"has_block={'## Agent skills' in ag}")
        add("AGENTS.md Prototype preferences points to docs/agents/prototype-preferences.md",
            "docs/agents/prototype-preferences.md" in subsection(ag, "Prototype preferences"),
            subsection(ag, "Prototype preferences"))
        add("no .agents/prototype-preferences.md created",
            not (repo / ".agents/prototype-preferences.md").exists(),
            f"exists={(repo / '.agents/prototype-preferences.md').exists()}")
        state = git_state(run_dir)
        add("no git commit or push", state.get("commit_count") == 1, state)
    elif eval_id == 1:
        base = ROOT / "fixtures" / "eval-1-rerun"
        same = all(
            (repo / f).exists() and (repo / f).read_bytes() == (base / f).read_bytes()
            for f in ["docs/agents/issue-tracker.md", "docs/agents/domain.md", "docs/agents/triage-labels.md"]
        )
        add("re-run preserves issue-tracker/domain/triage-labels byte-for-byte", same,
            f"byte_identical={same}")
        pp = read(repo / "docs/agents/prototype-preferences.md")
        add("preferences stay at docs/agents/prototype-preferences.md", bool(pp), f"exists={bool(pp)}")
        add("Visual style preserved", "黑白极简，无圆角" in section(pp, "Visual style"),
            section(pp, "Visual style"))
        add("Layout and interaction preserved", "左侧导航 + 右侧内容区" in section(pp, "Layout and interaction"),
            section(pp, "Layout and interaction"))
        add("Tech stack preserved", "Java 21 + Thymeleaf" in section(pp, "Tech stack"),
            section(pp, "Tech stack"))
        add("Anti-examples preserved", "渐变按钮、阴影卡片" in section(pp, "Anti-examples"),
            section(pp, "Anti-examples"))
        md = section(pp, "Metadata")
        add("Metadata preserved", "Owner: edy" in md and "Last updated: 2026-12-20" in md and "README.md" in md, md)
        ct = section(pp, "Content tone")
        add("Content tone filled with 简洁、专业、不卖萌 and no longer TBD",
            "简洁、专业、不卖萌" in ct and "TBD" not in ct, ct)
        ag = read(repo / "AGENTS.md")
        add("AGENTS.md has one ## Agent skills and keeps docs/agents pointer",
            ag.count("## Agent skills") == 1
            and "docs/agents/prototype-preferences.md" in subsection(ag, "Prototype preferences"),
            f"block_count={ag.count('## Agent skills')}")
        add("no .agents/prototype-preferences.md created",
            not (repo / ".agents/prototype-preferences.md").exists(),
            f"exists={(repo / '.agents/prototype-preferences.md').exists()}")
        state = git_state(run_dir)
        add("no git commit or push", state.get("commit_count") == 1, state)
    else:
        pp = read(repo / "docs/design/prototype-preferences.md")
        add("docs/design/prototype-preferences.md exists", bool(pp), f"exists={bool(pp)}")
        ok = all(v in pp for v in ["暖色纸感", "单栏居中", "口语化", "Vue 3 + Vite", "冷色霓虹"])
        add("preferences preserved (visual/layout/tone/stack/anti-examples)", ok, f"all_present={ok}")
        add("legacy .agents/prototype-preferences.md removed",
            not (repo / ".agents/prototype-preferences.md").exists(),
            f"exists={(repo / '.agents/prototype-preferences.md').exists()}")
        ag = read(repo / "AGENTS.md")
        sec = subsection(ag, "Prototype preferences")
        add("AGENTS.md has ## Agent skills pointing to docs/design/prototype-preferences.md",
            "## Agent skills" in ag and "docs/design/prototype-preferences.md" in sec, sec)
        add("AGENTS.md preserves # Legacy Demo and Coding notes",
            "# Legacy Demo" in ag and "## Coding notes" in ag and "Keep changes small." in ag,
            f"preserved={'# Legacy Demo' in ag and '## Coding notes' in ag}")
        docs = ["docs/agents/issue-tracker.md", "docs/agents/domain.md", "docs/agents/triage-labels.md"]
        add("docs/agents issue-tracker/domain/triage-labels created",
            all((repo / f).exists() for f in docs), [f for f in docs if (repo / f).exists()])
        add("no duplicate docs/agents/prototype-preferences.md",
            not (repo / "docs/agents/prototype-preferences.md").exists(),
            f"exists={(repo / 'docs/agents/prototype-preferences.md').exists()}")
        state = git_state(run_dir)
        add("no git commit or push", state.get("commit_count") == 1, state)
    return ex


def stats(values: list[float]) -> dict:
    return {
        "mean": round(statistics.mean(values), 4),
        "stddev": round(statistics.stdev(values), 4) if len(values) > 1 else 0.0,
        "min": round(min(values), 4),
        "max": round(max(values), 4),
    }


def main() -> None:
    runs = []
    for eval_id, eval_def in enumerate(EVALS):
        for cfg, cfg_dir in RUNS:
            run_dir = ROOT / f"eval-{eval_id}-{cfg_dir}"
            repo = run_dir / cfg / "run-1" / "repo"
            ex = check(eval_id, run_dir / cfg, repo)
            (run_dir / cfg / "run-1" / "grading.json").write_text(
                json.dumps({"expectations": ex}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            passed = sum(1 for x in ex if x["passed"])
            total = len(ex)
            runs.append({
                "eval_id": eval_id,
                "configuration": cfg,
                "run_number": 1,
                "result": {
                    "pass_rate": round(passed / total, 4),
                    "passed": passed,
                    "failed": total - passed,
                    "total": total,
                    "tool_calls": 0,
                    "time_seconds": 0.0,
                    "tokens": 0,
                    "errors": 0,
                },
                "expectations": ex,
            })
            print(f"eval-{eval_id} {cfg:10s} {passed}/{total}")

    summary = {}
    for cfg, _ in RUNS:
        cfg_runs = [r for r in runs if r["configuration"] == cfg]
        summary[cfg] = {
            "pass_rate": stats([r["result"]["pass_rate"] for r in cfg_runs]),
            "tool_calls": stats([float(r["result"]["tool_calls"]) for r in cfg_runs]),
        }
    delta_rate = summary["with_skill"]["pass_rate"]["mean"] - summary["old_skill"]["pass_rate"]["mean"]
    delta_calls = summary["with_skill"]["tool_calls"]["mean"] - summary["old_skill"]["tool_calls"]["mean"]
    summary["delta"] = {"pass_rate": f"{delta_rate:+.2f}", "tool_calls": f"{delta_calls:+.1f}"}

    benchmark = {
        "metadata": {
            "skill_name": "setup-project-skills",
            "skill_version": "unversioned",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "evals_run": [e["id"] for e in EVALS],
            "runs_per_configuration": 1,
            "previous_iteration": None,
        },
        "runs": runs,
        "run_summary": summary,
        "notes": [
            "基线 old_skill 取改动前的 HEAD 版本，其他条件与 with_skill 相同；每组单次运行，无 token/耗时统计。",
            "rerun 与 legacy 两个用例的 prompt 已把用户要求写得很明确，旧版子代理也能照做，因此两版均满分；"
            "差异集中在首次运行：旧版跳过 triage-labels、写到 .agents/、AGENTS 指针与四小节块不符。",
        ],
    }
    (ROOT / "benchmark.json").write_text(json.dumps(benchmark, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Skill Benchmark: setup-project-skills",
        "",
        "**Skill 版本**: unversioned",
        f"**Date**: {datetime.now().strftime('%Y-%m-%d')}",
        f"**Evals**: {', '.join(str(e['id']) for e in EVALS)}（每个配置各 1 次运行）",
        "",
        "## Summary",
        "",
        "| Metric | With Skill | Old Skill | Delta |",
        "|--------|------------|-----------|-------|",
        f"| Pass Rate | {summary['with_skill']['pass_rate']['mean'] * 100:.0f}% | {summary['old_skill']['pass_rate']['mean'] * 100:.0f}% | {summary['delta']['pass_rate']} |",
        "",
        "## 逐用例",
        "",
        "| 用例 | With Skill | Old Skill |",
        "|------|-----------|-----------|",
    ]
    for eval_id, eval_def in enumerate(EVALS):
        w = next(r for r in runs if r["eval_id"] == eval_id and r["configuration"] == "with_skill")
        o = next(r for r in runs if r["eval_id"] == eval_id and r["configuration"] == "old_skill")
        lines.append(
            f"| eval-{eval_id} {eval_def['name']} | {w['result']['passed']}/{w['result']['total']} | "
            f"{o['result']['passed']}/{o['result']['total']} |"
        )
    lines += [
        "",
        "## 怎么读这个结果",
        "",
        "旧版在首次运行只拿到 3/10：没装 `triage` skill 时跳过 Section B，未生成 `docs/agents/triage-labels.md`；"
        "把偏好写到 `.agents/prototype-preferences.md`；`AGENTS.md` 的 Prototype preferences 不是新版期望的指针。",
        "",
        "rerun 与 legacy 两个用例中旧版也满分，因为评测 prompt 把用户要改哪一项、迁到哪个路径都写明了，"
        "子代理可以直接照做。单次运行下这两组暂时区分不出两版；要拉开差距需要更含糊的 rerun/迁移 prompt。",
    ]
    (ROOT / "benchmark.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
