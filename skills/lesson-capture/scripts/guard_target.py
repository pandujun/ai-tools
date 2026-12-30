#!/usr/bin/env python3
"""硬防护：判定落盘目标是否落在运行时 skill 加载目录内。

错题本是项目级数据，写进宿主的 skill 加载目录会污染 skill 环境。宿主各不相同，
所以这里不认具体平台，只认「运行时 skill 目录族」+ 一条兜底规则：

  1. 已知的运行时 skill 根：~/.agents/skills（多平台通用）、~/.dsh/skills、
     ~/.dsh/skills.custom（DSH）、~/.claude/skills、~/.codex/skills、
     ~/.cursor/skills、~/.windsurf/skills、~/.gemini/skills
  2. 某个 skill 自身目录：目标目录（或其任一祖先）同级含 SKILL.md
  3. 兜底：目标路径以 $HOME 开头且任一路径段是 skills / skills.custom
     ——覆盖上面清单没列到的新宿主，避免清单过期就漏防

兜底规则只作用于 $HOME 下的路径；命中时若该 skills 段目录本身是 git 工作树根
（其下有 .git），说明它是项目源码目录而不是宿主加载目录，放行——项目根目录名
恰好叫 skills 时不能因为目录名就拒写自己的错题本。

用法: guard_target.py <目标目录或文件路径> [--home PATH] [--json]
退出码: 0 可写 / 1 命中拒写 / 2 参数或解析错误
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

RUNTIME_SKILL_ROOTS = (
    ".agents/skills",
    ".dsh/skills",
    ".dsh/skills.custom",
    ".claude/skills",
    ".codex/skills",
    ".cursor/skills",
    ".windsurf/skills",
    ".gemini/skills",
)
SKILL_DIRS = ("skills", "skills.custom")


def _norm(path: Path) -> Path:
    """规范化后取绝对路径；展开 ~ 避免字面量 ~ 绕过比对。"""
    return Path(os.path.expanduser(str(path))).resolve()


def _segments(path: Path) -> list:
    return [p for p in path.parts if p not in ("/", ".")]


def find_skill_root(target: Path, home: Path) -> str | None:
    """返回命中的拒写原因，未命中返回 None。"""
    # 1. 运行时 skill 根
    for root in RUNTIME_SKILL_ROOTS:
        cand = home.joinpath(*root.split("/"))
        try:
            rel = target.relative_to(cand)
        except ValueError:
            continue
        return f"运行时 skill 根 {cand}"
    # 2. skill 自身目录：目标或任一祖先同级含 SKILL.md
    for anc in [target, *target.parents]:
        if (anc / "SKILL.md").is_file():
            return f"skill 自身目录 {anc}"
    # 3. 兜底：$HOME 下的 skills 路径段
    try:
        rel_home = target.relative_to(home)
    except ValueError:
        return None
    segs = _segments(rel_home)
    for i, seg in enumerate(segs):
        if seg not in SKILL_DIRS:
            continue
        # 该段是独立 git 仓库 → 项目源码目录，不是运行时加载目录
        if (home.joinpath(*segs[: i + 1]) / ".git").exists():
            continue
        return f"$HOME 下的 skill 目录段 {target}"
    return None


def is_safe(target, home=None):
    """True = 可写；False = 命中拒写。"""
    t = _norm(target)
    h = _norm(home) if home else _norm(Path.home())
    return find_skill_root(t, h) is None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help="准备写入的目录或文件路径")
    ap.add_argument("--home", help="视为 $HOME 的目录，便于测试")
    ap.add_argument("--json", action="store_true", help="输出结构化结果")
    a = ap.parse_args()

    try:
        t = _norm(a.target)
    except (OSError, RuntimeError) as e:
        print(f"路径解析失败: {e}", file=sys.stderr)
        return 2
    h = _norm(a.home) if a.home else _norm(Path.home())

    reason = find_skill_root(t, h)
    ok = reason is None
    if a.json:
        print(json.dumps({
            "target": str(t), "safe": ok, "reason": reason,
            "home": str(h),
        }, ensure_ascii=False))
    else:
        print(f"{'OK   ' if ok else 'HIT  '} {t}"
              + (f"  ← {reason}" if reason else ""))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
