#!/usr/bin/env python3
"""validate_assets.py — 资产自检：占位符残留、资产地图完整性、spec_ref / prompt_ref、孤儿检测。

只依赖标准库。退出码：0 通过；1 有错误。
"""

from __future__ import annotations

import json
import os
import re
import sys

# 只认本 skill 的占位符形态：双花括号包住全大写名字。裸的双花括号会把模板项目的合法内容、
# GitHub Actions 的 secrets 表达式一起判成残留。
PLACEHOLDER_RE = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
MANIFEST = ".bootstrap.json"
CONTENT_ROOTS = ("docs", "evals", "contracts", "knowledge", "prompts")
EXEMPT_PREFIXES = (
    ".github/",
    ".gitlab/",
    ".workflow/",
    ".gitee/",
    "scripts/",
    "tests/",
    "docs/specs/_template/",
    "docs/archive/",
    ".dsh/skills/",
    ".agents/skills/",
)
EXEMPT_FILES = {
    "AGENTS.md",
    "README.md",
    "SECURITY.md",
    "CODEOWNERS",
    ".gitlab/CODEOWNERS",
    "lessons/README.md",
    "docs/specs/_template/prd.md",
    "docs/specs/_template/design.md",
    "docs/specs/_template/status.md",
}
TEXT_EXT = (".md", ".json", ".yml", ".yaml", ".py", ".txt")

errors: list[str] = []
warns: list[str] = []


def read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def walk(root: str):
    for base, dirs, names in os.walk(root):
        # .tmp 是 --adopt 的备份目录，不是真源，扫进来只会污染引用判定
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "node_modules", ".tmp")]
        for name in names:
            path = os.path.join(base, name)
            yield os.path.relpath(path, root).replace(os.sep, "/")


def load_manifest(root: str) -> dict:
    path = os.path.join(root, MANIFEST)
    if not os.path.isfile(path):
        return {}
    try:
        data = json.loads(read(path))
    except (OSError, ValueError) as exc:
        errors.append(f"{MANIFEST} 无法解析：{exc}")
        return {}
    return data if isinstance(data, dict) else {}


def skeleton_files(files: list[str], manifest: dict) -> list[str]:
    """占位符只查骨架自己生成的文件。

    仓库里合法含占位符形态的内容（模板真源、别人写的文档、Actions 表达式）不该被当成残留；
    manifest 缺失或没记 generated_files 时才退回整仓扫——那是唯一的范围信息。
    """
    listed = manifest.get("generated_files")
    if isinstance(listed, list) and listed:
        owned = set(listed)
        return [rel for rel in files if rel in owned]
    return files


def check_placeholders(root: str, files: list[str], manifest: dict) -> None:
    for rel in skeleton_files(files, manifest):
        if not rel.endswith(TEXT_EXT):
            continue
        try:
            body = read(os.path.join(root, rel))
        except (OSError, UnicodeDecodeError):
            continue
        names = sorted(set(PLACEHOLDER_RE.findall(body)))
        if names:
            errors.append(f"{rel} 残留未渲染占位符：{', '.join(names[:5])}")


def check_asset_map(root: str, manifest: dict) -> None:
    agents = os.path.join(root, "AGENTS.md")
    if not os.path.isfile(agents):
        errors.append("AGENTS.md 缺失")
        return
    text = read(agents)
    rows = [r for r in manifest.get("generated_files") or [] if r.startswith(("docs/", "lessons/"))]
    for rel in rows:
        if rel not in text:
            errors.append(f"AGENTS.md 资产地图未提及 {rel}")


def check_case_refs(root: str) -> None:
    cases_dir = os.path.join(root, "evals", "cases")
    if not os.path.isdir(cases_dir):
        return
    for name in sorted(os.listdir(cases_dir)):
        if not name.endswith(".json"):
            continue
        rel = f"evals/cases/{name}"
        try:
            data = json.loads(read(os.path.join(cases_dir, name)))
        except (OSError, ValueError) as exc:
            errors.append(f"{rel} 无法解析：{exc}")
            continue
        if not isinstance(data, dict):
            errors.append(f"{rel} 顶层必须是对象")
            continue
        spec_ref = data.get("spec_ref")
        if spec_ref not in (None, ""):
            slug_dir = os.path.join(root, "docs", "specs", str(spec_ref).rstrip("/").split("/")[-1])
            if not os.path.isdir(slug_dir):
                errors.append(f"{rel} 的 spec_ref={spec_ref} 在 docs/specs/ 下找不到同名目录")
        prompt_ref = data.get("prompt_ref")
        if prompt_ref not in (None, ""):
            target = os.path.join(root, str(prompt_ref))
            if not os.path.isfile(target):
                errors.append(f"{rel} 的 prompt_ref={prompt_ref} 无法解析到文件")


def is_content_asset(rel: str) -> bool:
    if rel in EXEMPT_FILES:
        return False
    if any(rel.startswith(p) for p in EXEMPT_PREFIXES):
        return False
    if not rel.startswith(CONTENT_ROOTS):
        return False
    if rel.endswith("/README.md") or rel.endswith("/.gitkeep"):
        return False
    return True


def check_orphans(root: str, files: list[str]) -> None:
    texts = {}
    for rel in files:
        if not rel.endswith(TEXT_EXT):
            continue
        try:
            texts[rel] = read(os.path.join(root, rel))
        except (OSError, UnicodeDecodeError):
            continue
    assets = [rel for rel in files if is_content_asset(rel)]
    for rel in assets:
        base = rel.rsplit("/", 1)[-1]
        stem = base.rsplit(".", 1)[0]
        hit = False
        for other, body in texts.items():
            if other == rel:
                continue
            if rel in body or base in body or (stem and stem in body):
                hit = True
                break
        if not hit:
            warns.append(f"{rel} 疑似孤儿资产（没有任何文件引用它）")


def main() -> int:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    files = sorted(walk(root))
    manifest = load_manifest(root)

    check_placeholders(root, files, manifest)
    check_asset_map(root, manifest)
    check_case_refs(root)
    check_orphans(root, files)

    for item in warns:
        print(f"[WARN] {item}")
    for item in errors:
        print(f"[ERROR] {item}")
    if errors:
        print(f"validate_assets: {len(errors)} 个错误，{len(warns)} 个警告")
        return 1
    print(f"validate_assets: OK（{len(warns)} 个警告）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
