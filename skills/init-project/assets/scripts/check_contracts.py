#!/usr/bin/env python3
"""check_contracts.py — 校验 agent-card 声明的工具在 contracts/ 下有对应契约。

cards/agent-card.yaml 不存在时 SKIP，返回 0（不把“没启用”当成失败）。
"""

from __future__ import annotations

import os
import re
import sys


def main() -> int:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    card = os.path.join(root, "cards", "agent-card.yaml")
    if not os.path.isfile(card):
        print("SKIP: cards/agent-card.yaml 不存在，跳过契约一致性校验")
        return 0

    errors: list[str] = []
    contract_dir = os.path.join(root, "contracts")
    if not os.path.isdir(contract_dir):
        print("SKIP: contracts/ 不存在，跳过契约一致性校验")
        return 0

    with open(card, encoding="utf-8") as fh:
        lines = fh.read().splitlines()

    refs = [ln.split("contract:", 1)[1].strip() for ln in lines if ln.strip().startswith("contract:")]
    if not refs:
        print("[WARN] agent-card.yaml 没有声明任何 contract")
    for ref in refs:
        if not os.path.isfile(os.path.join(root, ref)):
            errors.append(f"agent-card.yaml 引用的契约不存在：{ref}")

    schemas = sorted(n for n in os.listdir(contract_dir) if n.endswith(".schema.json"))
    declared = {r.rsplit("/", 1)[-1] for r in refs}
    for name in schemas:
        if name not in declared:
            print(f"[WARN] contracts/{name} 未被 agent-card.yaml 引用")

    for name in schemas:
        body = ""
        try:
            with open(os.path.join(contract_dir, name), encoding="utf-8") as fh:
                body = fh.read()
        except OSError as exc:
            errors.append(f"contracts/{name} 读取失败：{exc}")
            continue
        if not re.search(r'"version"\s*:', body):
            errors.append(f"contracts/{name} 缺少 version 字段")
        if "x-errors" not in body:
            print(f"[WARN] contracts/{name} 未声明错误语义（x-errors）")

    for item in errors:
        print(f"[ERROR] {item}")
    if errors:
        return 1
    print(f"check_contracts: OK（{len(schemas)} 份契约）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
