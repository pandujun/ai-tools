#!/usr/bin/python3
"""把本仓库 skills/ 下的 skill 同步到 DSH 的 skill 目录（默认 ~/.dsh/skills）。

只做一件事：让目标目录里的 skill 与仓库逐文件一致，并按 new / updated / skipped
分类报告。目标目录里不属于本仓库的 skill 只报告，不删除。
直接运行进入终端交互菜单；带参数按命令行方式执行。

用法示例:
  ./tools/pys/dsh_sync.py                               # 交互菜单
  /usr/bin/python3 tools/pys/dsh_sync.py                # 同步全部 skill
  /usr/bin/python3 tools/pys/dsh_sync.py --check        # 只报告，不写入
  /usr/bin/python3 tools/pys/dsh_sync.py tdd grilling   # 只同步指定 skill
  /usr/bin/python3 tools/pys/dsh_sync.py --target /tmp/skills

解释器: shebang 指向 /usr/bin/python3（与 skills.py 一致，PATH 上的 Homebrew python3 缺 CA 文件）。

退出码: 0 全部一致或已同步；1 用法、路径或文件错误；2 有 skill 因目标被占用而跳过。
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skills import (  # noqa: E402
    ConsoleExit,
    EXCLUDED_NAMES,
    SyncError,
    UsageError,
    ask_confirm,
    ask_line,
    is_back,
    split_tokens,
    write_skill_dir,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = REPO_ROOT / "skills"
DEFAULT_TARGET = Path.home() / ".dsh" / "skills"
# lesson-capture 一类 skill 运行时会就地生成 *-workspace 目录，属于本机产物，不同步
WORKSPACE_SUFFIX = "-workspace"


def read_skill_files(root: Path) -> dict[str, tuple[bytes, bool]]:
    """读出目录下所有普通文件，返回 {相对路径: (内容, 是否可执行)}。

    跳过排除名、运行时工作区目录和符号链接：DSH 目录里的软链是用户自己的安排，
    跟着链读到仓库外会把无关文件当成待同步内容。
    """
    files: dict[str, tuple[bytes, bool]] = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        base = Path(dirpath)
        for name in list(dirnames):
            if name in EXCLUDED_NAMES or name.endswith(WORKSPACE_SUFFIX) or (base / name).is_symlink():
                dirnames.remove(name)
        for name in filenames:
            path = base / name
            if name in EXCLUDED_NAMES or path.is_symlink():
                continue
            files[path.relative_to(root).as_posix()] = (path.read_bytes(), bool(path.stat().st_mode & 0o111))
    return files


def file_diffs(
    source: dict[str, tuple[bytes, bool]], target: dict[str, tuple[bytes, bool]]
) -> tuple[list[str], list[str], list[str]]:
    """返回 (内容或可执行位变化, 新增, 多余)；多余指目标里有、仓库里没有的文件。"""
    changed = sorted(
        rel
        for rel, (data, is_exec) in source.items()
        if rel in target and (target[rel][0] != data or target[rel][1] != is_exec)
    )
    added = sorted(rel for rel in source if rel not in target)
    extra = sorted(rel for rel in target if rel not in source)
    return changed, added, extra


def plan_skill(name: str, target_root: Path, force: bool) -> dict:
    """算出一个 skill 的同步动作，不写文件。"""
    src = SOURCE_ROOT / name
    dest = target_root / name
    files = read_skill_files(src)

    if dest.is_symlink():
        if dest.resolve() == src.resolve():
            # 软链已经指向仓库，等于实时同步，不需要再复制一份
            return {"name": name, "status": "skipped", "count": len(files), "reason": "目标是源目录的软链"}
        if not force:
            return {
                "name": name,
                "status": "skipped",
                "blocked": True,
                "reason": f"目标是软链，指向 {dest.resolve()}；加 --force 换成实体目录",
            }
    elif dest.exists() and not dest.is_dir():
        if not force:
            return {"name": name, "status": "skipped", "blocked": True, "reason": f"目标不是目录: {dest}"}

    if not (dest.exists() or dest.is_symlink()):
        return {"name": name, "status": "new", "files": files, "dest": dest, "count": len(files)}

    changed, added, extra = file_diffs(files, read_skill_files(dest))
    if not (changed or added or extra):
        return {"name": name, "status": "skipped", "count": len(files)}
    return {
        "name": name,
        "status": "updated",
        "files": files,
        "dest": dest,
        "count": len(files),
        "changed": changed,
        "added": added,
        "extra": extra,
    }


def extra_skills(target_root: Path, known: set[str]) -> list[str]:
    """目标目录里存在、但本仓库没有的 skill 名。"""
    if not target_root.is_dir():
        return []
    return sorted(
        p.name
        for p in target_root.iterdir()
        if p.name not in known and p.name not in EXCLUDED_NAMES and (p / "SKILL.md").is_file()
    )


def report(plans: list[dict], extras: list[str], target_root: Path, check: bool) -> None:
    width = max([len(p["name"]) for p in plans] + [0])
    for plan in plans:
        status = plan["status"]
        if status == "skipped" and "count" not in plan:
            print(f"{status:<10}{plan['name']:<{width}}  {plan['reason']}")
            continue
        line = f"{status:<10}{plan['name']:<{width}}  {plan['count']} 个文件"
        if plan.get("reason"):
            line += f"（{plan['reason']}）"
        if status == "updated":
            line += f"：改 {len(plan['changed'])}，增 {len(plan['added'])}，删 {len(plan['extra'])}"
        print(line)
        for rel in plan.get("changed", []):
            print(f"{'':12}~ {rel}")
        for rel in plan.get("added", []):
            print(f"{'':12}+ {rel}")
        for rel in plan.get("extra", []):
            print(f"{'':12}- {rel}")

    if extras:
        print(f"\n仅 DSH 有（本仓库无对应 skill，未处理）: {', '.join(extras)}")

    tally: dict[str, int] = {}
    for plan in plans:
        tally[plan["status"]] = tally.get(plan["status"], 0) + 1
    summary = "，".join(f"{label} {tally.get(key, 0)}" for key, label in
                       (("new", "新增"), ("updated", "修改"), ("skipped", "跳过")))
    print(f"\n汇总: {summary}；目标 {target_root}" + ("（检查模式，未写入）" if check else ""))


def sync(args: argparse.Namespace) -> int:
    if not SOURCE_ROOT.is_dir():
        raise UsageError(f"源目录不存在: {SOURCE_ROOT}")
    target_root = Path(args.target).expanduser().resolve()

    available = sorted(
        p.name for p in SOURCE_ROOT.iterdir() if p.is_dir() and not p.is_symlink() and (p / "SKILL.md").is_file()
    )
    if args.skills:
        names = list(dict.fromkeys(args.skills))
        unknown = [n for n in names if n not in available]
        if unknown:
            raise UsageError(f"仓库里没有这些 skill: {', '.join(unknown)}")
    else:
        names = available

    plans = [plan_skill(name, target_root, args.force) for name in names]
    if not args.check:
        target_root.mkdir(parents=True, exist_ok=True)
        for plan in plans:
            if plan["status"] in ("new", "updated"):
                write_skill_dir(plan["dest"], plan["files"])

    report(plans, extra_skills(target_root, set(names)), target_root, args.check)
    return 2 if any(p.get("blocked") for p in plans) else 0


# ---------------------------------------------------------------------------
# 终端交互模式：编号菜单 + 键盘输入，入口见 main()。
# ---------------------------------------------------------------------------


def available_skills() -> list[str]:
    return sorted(
        p.name for p in SOURCE_ROOT.iterdir() if p.is_dir() and not p.is_symlink() and (p / "SKILL.md").is_file()
    )


def _prompt_target(default: str) -> str | None:
    raw = ask_line(f"目标目录 [默认 {default}]（q 返回）: ").strip()
    if is_back(raw):
        return None
    return raw or default


def _prompt_values(prompt: str, default: str = "") -> str | None:
    """读取带默认值的输入；输入 q / back 返回 None 表示退回菜单。"""
    raw = ask_line(f"{prompt} [默认 {default if default else '留空'}]（q 返回）: ").strip()
    if is_back(raw):
        return None
    return raw or default


def interactive_preview() -> None:
    print("\n== 同步预览（不写入）==")
    default_target = str(DEFAULT_TARGET)
    target_raw = _prompt_target(default_target)
    if target_raw is None:
        return
    target_root = Path(target_raw).expanduser().resolve()
    choices = available_skills()
    print(f"  仓库里共 {len(choices)} 个 skill：{', '.join(choices) if choices else '（空）'}")
    raw = _prompt_values("要同步的 skill（空格或逗号分隔，留空同步全部）")
    if raw is None:
        return
    names = split_tokens(raw) if raw else choices
    unknown = [n for n in names if n not in choices]
    if unknown:
        print(f"  error: 仓库里没有这些 skill: {', '.join(unknown)}")
        return
    args = argparse.Namespace(skills=names, target=str(target_root), check=True, force=False)
    try:
        sync(args)
    except SyncError as exc:
        print(f"  error: {exc}")
    except OSError as exc:
        print(f"  error: 文件操作失败: {exc}")


def interactive_sync() -> None:
    print("\n== 同步 skill（写入）==")
    target_raw = _prompt_target(str(DEFAULT_TARGET))
    if target_raw is None:
        return
    target_root = Path(target_raw).expanduser().resolve()
    choices = available_skills()
    print(f"  仓库里共 {len(choices)} 个 skill：{', '.join(choices) if choices else '（空）'}")
    raw = _prompt_values("要同步的 skill（空格或逗号分隔，留空同步全部）")
    if raw is None:
        return
    names = split_tokens(raw) if raw else choices
    unknown = [n for n in names if n not in choices]
    if unknown:
        print(f"  error: 仓库里没有这些 skill: {', '.join(unknown)}")
        return
    force = ask_confirm("目标被软链/普通文件占用时强制替换成实体目录？")
    args = argparse.Namespace(skills=names, target=str(target_root), check=False, force=force)
    try:
        returncode = sync(args)
    except SyncError as exc:
        print(f"  error: {exc}")
        return
    except OSError as exc:
        print(f"  error: 文件操作失败: {exc}")
        return
    if returncode == 2 and not force:
        print("\n有目标被占用而跳过（未替换）；如需替换可重跑并选择强制覆盖。")


_MENU = [
    ("1", "同步预览（不写入，等同 --check）", interactive_preview),
    ("2", "同步到 DSH skill 目录（写入）", interactive_sync),
    ("0", "退出", None),
]


def _print_menu() -> None:
    print("\n---------- dsh_sync.py ----------")
    for key, label, _ in _MENU:
        print(f"  {key}. {label}")


def interactive_loop() -> int:
    while True:
        _print_menu()
        try:
            raw = ask_line("请选择: ").strip()
        except ConsoleExit:
            return 0
        if raw == "0":
            print("  再见。")
            return 0
        action = next((fn for key, _, fn in _MENU if key == raw), None)
        if action is None:
            print(f"  无效选择: {raw!r}，请输入 0-2。")
            continue
        try:
            action()
        except ConsoleExit:
            return 0


class _Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        # 示例按行排布，默认 HelpFormatter 会把换行折成一段
        kwargs.setdefault("formatter_class", argparse.RawDescriptionHelpFormatter)
        super().__init__(*args, **kwargs)

    def error(self, message: str) -> None:
        # 与 skills.py 一致：argparse 默认退出码 2 留给「有 skill 被跳过」，用法错误统一为 1
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="dsh_sync.py",
        description="把本仓库 skills/ 同步到 DSH 的 skill 目录，并报告新增/修改/跳过。",
        epilog=(
            "示例:\n"
            "  ./tools/pys/dsh_sync.py                              # 交互菜单\n"
            "  /usr/bin/python3 tools/pys/dsh_sync.py --check\n"
            "  /usr/bin/python3 tools/pys/dsh_sync.py tdd\n"
            "\n"
            "解释器: 用 /usr/bin/python3（与 skills.py 一致）。"
        ),
    )
    parser.add_argument("skills", nargs="*", metavar="skill", help="只同步这些 skill；省略则同步全部")
    parser.add_argument("--target", default=str(DEFAULT_TARGET), help="DSH 的 skill 目录，默认 ~/.dsh/skills")
    parser.add_argument("--check", action="store_true", help="只报告，不写入")
    parser.add_argument("--force", action="store_true", help="目标是软链或普通文件时替换成实体目录")
    return parser


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        try:
            return interactive_loop()
        except KeyboardInterrupt:
            print()
            return 0
    args = build_parser().parse_args(argv)
    try:
        return sync(args)
    except SyncError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: 文件操作失败: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("error: interrupted", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
