#!/usr/bin/env python3
"""spec_check.py — 校验 to-spec 产出的 spec 目录是否符合仓库 spec 规范。

只依赖标准库。退出码：0 通过；1 有错误。

用法：
    python3 skills/to-spec/scripts/spec_check.py docs/specs/<feature-slug>
    python3 skills/to-spec/scripts/spec_check.py --all        # 扫 docs/specs/ 下全部 slug 目录

校验点（都可机械化，不含语义判断）：
  E1  slug 形态：kebab-case 小写英文
  E2  prd.md / status.md 必须存在
  W1  design.md 缺失（to-spec 不负责，但 active/done 状态缺它会误导实现者）
  E3  status 取值 ∈ {draft, active, done, superseded}
  E4  prd 的「验收标准」里至少一条「给定 → 当 → 则」
  E5  「不做什么」不是 TODO(owner) 占位
  W2  残留 TODO(owner) 计数（未拍板项数量，>0 时打印提醒）
  W3  status=superseded 却没写推翻它的决策 ID 或新 spec 路径

TODO(owner) 是本仓库 spec 规范的未拍板标记：它既是「还没定」的诚实信号，
也是交付门禁的判据，故不在这里被算成「占位符残留」。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
STATUSES = ("draft", "active", "done", "superseded")
TODO_RE = re.compile(r"TODO\s*\(\s*owner\s*\)", re.IGNORECASE)
SECTION_RE = re.compile(r"^##\s+(.+?)\s*$")

ACCEPTABLE = {
    "验收标准", "验收", "acceptance", "acceptance criteria", "ac",
}

# 「给定/当/则」三种叫法都认，中文分号或英文逗号都可能出现。
GIVEN_WHEN_THEN_RE = re.compile(
    r"给定[^\n]*?(?:当|when)[^\n]*?(?:则|then|expect|期望)",
    re.IGNORECASE,
)


def strip_frontmatter(text: str) -> str:
    """去掉 YAML front matter；spec 三件套通常没有，但用户指定的路径可能带。"""
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            return parts[2]
    return text


def split_sections(text: str) -> dict[str, str]:
    """按 `## ` 二级标题切成 {标题: 正文}；标题做小写归一便于跨模板匹配。"""
    sections: dict[str, str] = {}
    current = "_head"
    sections[current] = ""
    for line in text.splitlines():
        m = SECTION_RE.match(line)
        if m:
            current = m.group(1).strip().lower()
            sections.setdefault(current, "")
            continue
        sections[current] = sections.get(current, "") + line + "\n"
    return sections


def find_section(sections: dict[str, str], names: set[str]) -> tuple[str, str]:
    """返回 (命中的标题, 正文)；未命中返回 ("", "")。"""
    for name in names:
        if name in sections and sections[name].strip():
            return name, sections[name]
    return "", ""


def count_gwt(accept_text: str) -> int:
    """统计验收标准里「给定 → 当 → 则」断言条数。"""
    bullets = [ln for ln in accept_text.splitlines() if ln.lstrip().startswith(("- ", "* ", "- [ ]"))]
    if bullets:
        return sum(1 for ln in bullets if GIVEN_WHEN_THEN_RE.search(ln))
    return len(GIVEN_WHEN_THEN_RE.findall(accept_text))


def check_spec(slug_dir: Path, specs_dir: Path, errors: list[str], warns: list[str]) -> None:
    """specs_dir 仅用于把报告路径收成相对形式；不在其下时退回目录本身。"""
    resolved = slug_dir.resolve()
    try:
        rel = str(resolved.relative_to(specs_dir.resolve()))
    except ValueError:
        rel = str(resolved)
    slug = slug_dir.name

    if not SLUG_RE.match(slug):
        errors.append(f"{rel}: slug「{slug}」不是 kebab-case 小写英文")

    for required in ("prd.md", "status.md"):
        if not (slug_dir / required).is_file():
            errors.append(f"{rel}: 缺 {required}")

    design = slug_dir / "design.md"
    if not design.is_file():
        warns.append(f"{rel}: 无 design.md（to-spec 不产它，但 active/done 状态缺它会误导实现者）")

    # 状态取值
    status_path = slug_dir / "status.md"
    status_value = ""
    if status_path.is_file():
        status_text = strip_frontmatter(status_path.read_text(encoding="utf-8"))
        sections = split_sections(status_text)
        m = re.search(r"状态[：:]\s*\**\s*(draft|active|done|superseded)\b", status_text, re.IGNORECASE)
        status_value = m.group(1).lower() if m else ""
        if not status_value:
            errors.append(f"{rel}: status.md 里没有可解析的「状态：draft|active|done|superseded」")
        elif status_value == "superseded" and not re.search(
            r"(D-\d+|docs/specs/[A-Za-z0-9-]+)", status_text
        ):
            warns.append(f"{rel}: status=superseded 但没写推翻它的决策 ID 或新 spec 路径")

    # 验收标准可断言化
    prd_path = slug_dir / "prd.md"
    if prd_path.is_file():
        prd_text = strip_frontmatter(prd_path.read_text(encoding="utf-8"))
        sections = split_sections(prd_text)

        _, accept_text = find_section(sections, ACCEPTABLE)
        if not accept_text:
            errors.append(f"{rel}: prd.md 缺「验收标准」节或该节为空")
        elif count_gwt(accept_text) == 0:
            errors.append(
                f"{rel}: prd.md「验收标准」里没有任何「给定 → 当 → 则」断言，实现阶段无法落成集成测试"
            )

        non_goals = find_section(sections, {"非目标", "不做什么", "out of scope", "non-goals"})[1]
        if non_goals and TODO_RE.search(non_goals) and len(non_goals.strip()) < 60:
            errors.append(f"{rel}: prd.md「非目标」仍是 TODO(owner) 占位——这是防范围蔓延的一节，不能留空")

    # 未拍板项计数：提醒而非报错
    todo_count = 0
    for name in ("prd.md", "design.md", "status.md"):
        p = slug_dir / name
        if p.is_file():
            todo_count += len(TODO_RE.findall(p.read_text(encoding="utf-8")))
    if todo_count:
        warns.append(f"{rel}: 仍有 {todo_count} 处 TODO(owner)，有评审门禁时必须清零才算冻结")


def discover(specs_dir: Path) -> list[Path]:
    if not specs_dir.is_dir():
        return []
    return sorted(p for p in specs_dir.iterdir() if p.is_dir() and not p.name.startswith("_"))


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[3]
    specs_dir = root / "docs" / "specs"

    if len(argv) > 1 and argv[1] == "--all":
        targets = discover(specs_dir)
    elif len(argv) > 1:
        given = Path(argv[1])
        targets = [given if given.is_dir() else specs_dir / given]
    else:
        print(__doc__.strip(), file=sys.stderr)
        return 1

    if not targets:
        print(f"[spec_check] {specs_dir} 下没有 spec 目录，无需校验", file=sys.stderr)
        return 0

    errors: list[str] = []
    warns: list[str] = []
    for t in targets:
        if not t.is_dir():
            errors.append(f"{t}: 目录不存在")
            continue
        # 统一以相对 specs_dir 的路径打印，便于 grep
        try:
            check_spec(t, specs_dir, errors, warns)
        except OSError as exc:
            errors.append(f"{t}: 读取失败 {exc}")

    for item in warns:
        print(f"[WARN] {item}")
    for item in errors:
        print(f"[ERROR] {item}")
    if errors:
        print(f"spec_check: {len(errors)} 个错误，{len(warns)} 个警告")
        return 1
    print(f"spec_check: OK（{len(warns)} 个警告）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
