#!/usr/bin/env python3
"""错题本（lessons/MISTAKES.md）每日复盘：列出待升格候选与可归档条目。

MISTAKES.md 是骨架台账层的「待观察池」；升格产物直接写进 lessons/L-<NNNN>.md
（一文件一条 + frontmatter，由骨架门禁 scripts/check_ledger_schema.py 校验），
本脚本读 lessons/MISTAKES.md，输出两类清单供人拍板：
  1. 待升格候选：seen 天数 >= 阈值(默认3) 且未归档 —— AI 据此出整改方案，人拍板后
     新建 lessons/L-<NNNN>.md；脚本直接给出下一个可用编号与文件路径建议。
  2. 可归档：seen 最后一次距今 >= 冷却期(默认30天) —— 移入「已消退」段保留，不物理删除。

条目格式（seen 按天计不按次数计）：
  ### M-001 一句话问题
  - 规则：（可判定的自查/检查方式）
  - 原因：（发生了什么，一句话）
  - 证据：#issue / SHA / 日期
  - seen：YYYY-MM-DD（多个日期用逗号或空格分隔，可多行 seen）

用法: mistake_review.py lessons/MISTAKES.md [--threshold 3] [--days 30] [--today YYYY-MM-DD]
退出码: 0 无待办, 1 有候选或可归档待处理, 2 用法或解析错误
"""
import argparse
import re
import sys
from pathlib import Path
from datetime import date, datetime

ENTRY = re.compile(r"^###\s+(M-\d+)\s+(.+)$")
SEEN = re.compile(r"^-\s*seen\s*[:：]\s*(.+)$", re.I)
RULE = re.compile(r"^-\s*规则\s*[:：]\s*(.+)$")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
ARCHIVED_SECTION = ("已消退", "归档", "archived")
L_NAME = re.compile(r"^L-(\d{4})\.md$")


def parse(path):
    text = open(path, encoding="utf-8").read()
    entries = []
    section = None
    cur = None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        m = ENTRY.match(line)
        if m:
            cur = {"id": m.group(1), "title": m.group(2).strip(),
                   "section": section or "", "seen": set(), "rule": None}
            entries.append(cur)
            continue
        if cur is None:
            continue
        ms = SEEN.match(line)
        if ms:
            cur["seen"].update(DATE.findall(ms.group(1)))
            continue
        mr = RULE.match(line)
        if mr:
            cur["rule"] = mr.group(1).strip()
    return entries


def is_archived(entry):
    sec = entry["section"]
    return any(tag in sec for tag in ARCHIVED_SECTION)


def next_l_id(mistakes_path):
    """给出下一个可用 lesson 编号与文件路径，口径与 lessons/README.md 一致。

    lessons/ 下 L-<NNNN>.md 四位编号从 L-0001 起，新增取当前最大 +1；
    与错题本同目录的 MISTAKES.md 不参与编号。
    """
    lessons_dir = Path(mistakes_path).resolve().parent
    used = []
    if lessons_dir.is_dir():
        for name in lessons_dir.iterdir():
            m = L_NAME.match(name.name)
            if m:
                used.append(int(m.group(1)))
    used_no = max(used) if used else 0
    ident = f"L-{used_no + 1:04d}"
    return ident, f"{lessons_dir}/{ident}.md"


def lesson_stub(ident, entry, last):
    """升格模板：字段契约见 lessons/README.md，由 check_ledger_schema.py 校验。"""
    return (
        "---\n"
        f"id: {ident}\n"
        f"title: {entry['title']}\n"
        "status: judgment\n"
        f"created: {last}\n"
        f"last_seen: {last}\n"
        "enforced_by: null\n"
        "scope: <仓库内路径或模块>\n"
        f"source: {entry['id']}\n"
        "---\n"
        "\n"
        f"# {entry['title']}\n"
        "\n"
        "## 现象\n<可观测的报错或表现>\n\n"
        f"## 根因\n{entry['rule'] or '<一句话根因>'}\n\n"
        "## 怎么避免\n<可执行的检查动作>\n"
    )


def judgeable(rule):
    """规则是否可判定：不含模糊措辞，且给出命令或路径。"""
    if not rule:
        return False, "缺少规则字段"
    weak = ("注意", "尽量", "适当", "合理", "小心", "关注一下")
    for w in weak:
        if w in rule:
            return False, f"含不可判定措辞「{w}」"
    if "`" not in rule and not re.search(
            r"(检查|执行|运行|命令|路径|grep|脚本|script)", rule):
        return False, "未给出判定方式（命令或路径）"
    return True, None


def parse_today(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mistakes")
    ap.add_argument("--threshold", type=int, default=3, help="升格所需 seen 天数，默认 3")
    ap.add_argument("--days", type=int, default=30, help="冷却归档天数，默认 30")
    ap.add_argument("--today", type=str, default=None,
                    help="以该日期为今天(YYYY-MM-DD)，默认取系统日期；便于测试")
    ap.add_argument("--stub", action="store_true",
                    help="打印每个待升格候选的 lessons/L-<NNNN>.md frontmatter 模板")
    a = ap.parse_args()

    try:
        entries = parse(a.mistakes)
    except OSError as e:
        print(f"无法读取: {e}", file=sys.stderr)
        return 2
    if not entries:
        print("未解析到任何错题本条目", file=sys.stderr)
        return 2

    today = parse_today(a.today) if a.today else date.today()
    l_no, _ = next_l_id(a.mistakes)

    candidates, blocked, archivable = [], [], []
    active = 0
    for e in entries:
        if is_archived(e):
            continue
        active += 1
        days = len(e["seen"])
        last = max(e["seen"]) if e["seen"] else None

        # 冷却归档：最后一次出现距今 >= days
        if last:
            gap = (today - parse_today(last)).days
            if gap >= a.days:
                archivable.append((e, last, gap))
                continue

        # 升格候选：seen 天数达标
        if days >= a.threshold:
            ok, why = judgeable(e["rule"])
            (candidates if ok else blocked).append((e, days, why))

    print(f"错题本共 {len(entries)} 条（归档外 {active} 条）\n")

    if candidates:
        l_no_int = int(l_no.split("-")[1])
        print(f"待升格候选（seen ≥ {a.threshold} 天，出方案待人拍板；拍板后新建 "
              f"lessons/L-<NNNN>.md，由 scripts/check_ledger_schema.py 校验）：")
        for i, (e, d, _) in enumerate(candidates):
            ident = f"L-{l_no_int + i:04d}"
            print(f"  {e['id']} ({d} 天)  {e['title']}")
            print(f"    → lessons/{ident}.md")
            if a.stub:
                print("    frontmatter 模板：")
                for line in lesson_stub(ident, e, max(e["seen"])).splitlines():
                    print(f"      {line}")
        print()

    if blocked:
        print("天数已够但规则不可判定，先改写再入候选：")
        for e, d, why in blocked:
            print(f"  {e['id']} ({d} 天)  {why}")
        print()
    if archivable:
        print(f"可归档（≥ {a.days} 天未复现，移入「已消退」保留）：")
        for e, last, gap in archivable:
            print(f"  {e['id']} (末次 {last}，{gap} 天)  {e['title']}")
        print()
    if not (candidates or blocked or archivable):
        print("暂无待办。")

    return 1 if (candidates or blocked or archivable) else 0


if __name__ == "__main__":
    sys.exit(main())
