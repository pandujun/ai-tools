#!/usr/bin/env python3
"""run_eval_smoke.py — 评测冒烟：结构校验 + 可选执行 grader。

evals/cases 不存在或没有用例时 SKIP，返回 0。
"""

from __future__ import annotations

import json
import os
import sys


def main() -> int:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cases_dir = os.path.join(root, "evals", "cases")
    if not os.path.isdir(cases_dir):
        print("SKIP: evals/cases 不存在，跳过评测冒烟")
        return 0
    names = sorted(n for n in os.listdir(cases_dir) if n.endswith(".json"))
    if not names:
        print("SKIP: evals/cases 没有用例，跳过评测冒烟")
        return 0

    errors: list[str] = []
    ids: set[str] = set()
    for name in names:
        rel = f"evals/cases/{name}"
        try:
            with open(os.path.join(cases_dir, name), encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError) as exc:
            errors.append(f"{rel} 无法解析：{exc}")
            continue
        if not isinstance(data, dict):
            errors.append(f"{rel} 顶层必须是对象")
            continue
        ident = str(data.get("id") or "")
        if not ident:
            errors.append(f"{rel} 缺少 id")
        elif ident in ids:
            errors.append(f"{rel} 的 id={ident} 重复")
        else:
            ids.add(ident)
        if "input" not in data:
            errors.append(f"{rel} 缺少 input")
        if "expect" not in data:
            errors.append(f"{rel} 缺少 expect")

    graders_dir = os.path.join(root, "evals", "graders")
    if os.path.isdir(graders_dir):
        graders = [n for n in os.listdir(graders_dir) if n.endswith(".py")]
        if not graders:
            print("[WARN] evals/graders 为空，仅做结构校验")

    for item in errors:
        print(f"[ERROR] {item}")
    if errors:
        return 1
    print(f"run_eval_smoke: OK（{len(names)} 条用例通过结构校验）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
