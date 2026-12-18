#!/usr/bin/env python3
"""check_ledger_schema.py — 校验 lessons/L-*.md 的 frontmatter 契约。

零个 lesson 时打印“尚无 lesson”并返回 0。
enforced_by 语义：status=mechanized 且路径不存在 → ERROR（exit 1）；
                status=judgment 且为 null 或路径不存在 → WARN（exit 0）。
"""

from __future__ import annotations

import os
import re
import sys

REQUIRED = ("id", "title", "status", "created", "last_seen")
STATUSES = ("judgment", "mechanized", "retired")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def parse_frontmatter(path: str) -> dict | None:
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    data: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return data
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        data[key.strip()] = value.strip().strip('"').strip("'")
    return None


def main() -> int:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    lessons_dir = os.path.join(root, "lessons")
    files = []
    if os.path.isdir(lessons_dir):
        files = sorted(n for n in os.listdir(lessons_dir) if re.match(r"^L-\d{4}\.md$", n))

    if not files:
        print("尚无 lesson：lessons/ 下没有 L-*.md，跳过校验")
        return 0

    errors: list[str] = []
    warns: list[str] = []
    seen: dict[str, str] = {}

    for name in files:
        rel = f"lessons/{name}"
        fm = parse_frontmatter(os.path.join(lessons_dir, name))
        if fm is None:
            errors.append(f"{rel} 缺少合法 frontmatter（首行应为 ---，且有闭合 ---）")
            continue
        for key in REQUIRED:
            if not fm.get(key):
                errors.append(f"{rel} 缺少字段 {key}")
        status = fm.get("status", "")
        if status and status not in STATUSES:
            errors.append(f"{rel} status={status} 非法，应为 {' | '.join(STATUSES)}")
        last_seen = fm.get("last_seen", "")
        if last_seen and not DATE_RE.match(last_seen):
            errors.append(f"{rel} last_seen={last_seen} 格式应为 YYYY-MM-DD")
        created = fm.get("created", "")
        if created and not DATE_RE.match(created):
            errors.append(f"{rel} created={created} 格式应为 YYYY-MM-DD")
        ident = fm.get("id", "")
        if ident:
            if ident in seen:
                errors.append(f"{rel} 的 id={ident} 与 {seen[ident]} 重复")
            else:
                seen[ident] = rel
            if name != f"{ident}.md":
                warns.append(f"{rel} 文件名与 id={ident} 不一致")

        enforced = fm.get("enforced_by", "")
        enforced = "" if enforced in ("null", "~", "None") else enforced
        if status == "mechanized":
            if not enforced:
                errors.append(f"{rel} status=mechanized 但 enforced_by 为空")
            elif not os.path.exists(os.path.join(root, enforced)):
                errors.append(f"{rel} enforced_by={enforced} 指向的路径不存在")
        elif status == "judgment":
            if not enforced:
                warns.append(f"{rel} status=judgment 且 enforced_by 为空（靠人判断，可接受）")
            elif not os.path.exists(os.path.join(root, enforced)):
                warns.append(f"{rel} enforced_by={enforced} 路径不存在，尚未机械化")

    for item in warns:
        print(f"[WARN] {item}")
    for item in errors:
        print(f"[ERROR] {item}")
    if errors:
        print(f"check_ledger_schema: {len(errors)} 个错误（共 {len(files)} 条 lesson）")
        return 1
    print(f"check_ledger_schema: OK（{len(files)} 条 lesson，{len(warns)} 个警告）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
