#!/usr/bin/env python3
"""错题本（MISTAKES.md）复盘：列出待固化候选、规则不可判定项与可休眠条目。

错题本是唯一的教训数据文件，条目最终要么被固化进 AGENTS.md / 跨项目 skill /
全局约定文件（错题本里只留一行索引），要么休眠。本脚本读 MISTAKES.md，输出三类
清单供人拍板：

  1. 待固化候选：seen 天数 >= 阈值(默认3) 且规则可判定 —— AI 据此出整改方案，
     人拍板后落 AGENTS.md / skill / 全局约定文件。
  2. 规则不可判定：天数已够但规则含模糊措辞或没给判定方式 —— 先改写再入候选。
  3. 可休眠：seen 最后一次距今 >= 冷却期(默认30天) —— 移入「已休眠」段保留，不物理删除。

条目格式（seen 按天计不按次数计）：
  ### M-001 一句话问题
  - 规则：（可判定的自查/检查方式）
  - 原因：（发生了什么，一句话）
  - 证据：#issue / SHA / 日期
  - seen：YYYY-MM-DD（多个日期用逗号分隔，可多行 seen）

用法: mistake_review.py MISTAKES.md [--threshold 3] [--days 30] [--today YYYY-MM-DD]
退出码: 0 无待办, 1 有候选或可休眠待处理, 2 用法或解析错误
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
# 这两段里的条目已经不再参与复盘：已固化只剩索引行，已休眠只留历史
SKIP_SECTIONS = ("已固化", "已休眠")


def parse(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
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


def is_skipped(entry):
    sec = entry["section"]
    return any(tag in sec for tag in SKIP_SECTIONS)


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
    ap.add_argument("--threshold", type=int, default=3, help="固化所需 seen 天数，默认 3")
    ap.add_argument("--days", type=int, default=30, help="休眠冷却天数，默认 30")
    ap.add_argument("--today", type=str, default=None,
                    help="以该日期为今天(YYYY-MM-DD)，默认取系统日期；便于测试")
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

    candidates, blocked, dormant = [], [], []
    active = 0
    for e in entries:
        if is_skipped(e):
            continue
        active += 1
        days = len(e["seen"])
        last = max(e["seen"]) if e["seen"] else None

        # 冷却休眠：最后一次出现距今 >= days
        if last:
            gap = (today - parse_today(last)).days
            if gap >= a.days:
                dormant.append((e, last, gap))
                continue

        # 固化候选：seen 天数达标
        if days >= a.threshold:
            ok, why = judgeable(e["rule"])
            (candidates if ok else blocked).append((e, days, why))

    print(f"错题本共 {len(entries)} 条（已固化/已休眠外 {active} 条）\n")

    if candidates:
        print(f"待固化候选（seen ≥ {a.threshold} 天，出方案待人拍板；"
              f"拍板后落 AGENTS.md / skill / 全局约定文件）：")
        for e, d, _ in candidates:
            print(f"  {e['id']} ({d} 天)  {e['title']}")
        print()

    if blocked:
        print("天数已够但规则不可判定，先改写再入候选：")
        for e, d, why in blocked:
            print(f"  {e['id']} ({d} 天)  {why}")
        print()
    if dormant:
        print(f"可休眠（≥ {a.days} 天未复现，移入「已休眠」保留）：")
        for e, last, gap in dormant:
            print(f"  {e['id']} (末次 {last}，{gap} 天)  {e['title']}")
        print()
    if not (candidates or blocked or dormant):
        print("暂无待办。")

    return 1 if (candidates or blocked or dormant) else 0


if __name__ == "__main__":
    sys.exit(main())
