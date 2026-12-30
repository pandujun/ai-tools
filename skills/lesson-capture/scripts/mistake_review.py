#!/usr/bin/env python3
"""错题本（MISTAKES.md）复盘：列出待固化候选、规则不可判定项、可休眠条目与可归档观察项。

错题本是唯一的教训数据文件，条目最终要么被固化进 AGENTS.md / 跨项目 skill /
全局约定文件（错题本里只留一行索引），要么休眠。本脚本读 MISTAKES.md，输出四类
清单供人拍板：

  1. 待固化候选：M 条目 seen 天数 >= 阈值(默认3) 且规则可判定 —— AI 据此出整改方案，
     人拍板后落 AGENTS.md / skill / 全局约定文件。
  2. 规则不可判定：天数已够但规则含模糊措辞、过短或没给出具体命令/路径 —— 先改写再入候选。
  3. 可休眠：M 条目最后一次出现距今 >= 冷却期(默认30天) —— 移入「已休眠」段保留，不物理删除。
  4. 可归档观察项：OBS 条目首记距今 >= 冷却期(默认30天) —— 人确认仍未成熟后删除，
     或成熟后升 M / 出落点建议。观察项不计 seen，不参与固化候选。

条目格式（seen 按天计不按次数计）：
  ### M-001 一句话问题
  - 规则：（可判定的自查/检查方式）
  - 原因：（发生了什么，一句话）
  - 证据：#issue / SHA / 日期
  - seen：YYYY-MM-DD（多个日期用逗号分隔，可多行 seen）

  ### OBS-001 一句怀疑
  - 现象：……
  - 待定：……
  - 首记：YYYY-MM-DD

用法: mistake_review.py MISTAKES.md [--threshold 3] [--days 30] [--today YYYY-MM-DD]
退出码: 0 无待办, 1 有候选/不可判定/可休眠/可归档待处理, 2 用法或解析错误
"""
import argparse
import re
import sys
from pathlib import Path
from datetime import date, datetime

M_ENTRY = re.compile(r"^###\s+(M-\d+)\s+(.+)$")
OBS_ENTRY = re.compile(r"^###\s+(OBS-\d+)\s+(.+)$")
SEEN = re.compile(r"^-\s*seen\s*[:：]\s*(.+)$", re.I)
RULE = re.compile(r"^-\s*规则\s*[:：]\s*(.+)$")
FIRST = re.compile(r"^-\s*首记\s*[:：]\s*(.+)$")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
# 这两段里的条目已经不再参与复盘：已固化只剩索引行，已休眠只留历史
SKIP_SECTIONS = ("已固化", "已休眠")
MIN_RULE_CHARS = 12
WEAK_WORDS = ("注意", "尽量", "适当", "合理", "小心", "关注一下")
# 判定方式要落到可执行的命令/脚本或具体路径上：反引号里以 ASCII 命令词开头的片段，
# 或含分隔符的路径 / 带常见后缀的文件名，避免「执行」「路径」这类字眼本身被当成判定方式。
COMMAND_SPAN = re.compile(r"`\s*[A-Za-z][\w./-]*(?:\s+[^`]*)?`")
PATH_TOKEN = re.compile(
    r"(?<![\w.-])(?:[\w.-]+/)+[\w.-]+|(?<![\w.-])[\w.-]*[\w-]\.(?:py|sh|md|json|ya?ml|txt|js|ts|java|xml|gradle|kts|sql|properties|kt)\b")


def parse_today(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def _check_date(raw, ident, field):
    try:
        return parse_today(raw)
    except ValueError:
        raise ValueError(f"{ident} 的 {field} 日期非法：{raw}") from None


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
        m = M_ENTRY.match(line) or OBS_ENTRY.match(line)
        if m:
            ident = m.group(1)
            cur = {"id": ident, "title": m.group(2).strip(),
                   "section": section or "",
                   "kind": "M" if ident.startswith("M-") else "OBS",
                   "seen": set(), "rule": None, "first": None}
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
            continue
        mf = FIRST.match(line)
        if mf:
            found = DATE.search(mf.group(1))
            cur["first"] = found.group(0) if found else mf.group(1).strip()
    # 缺字段或日期非法时当场报错，不把坏条目静默算成「无待办」；已固化/已休眠段不参与复盘
    for e in entries:
        if is_skipped(e):
            continue
        if e["kind"] == "M":
            if not e["seen"]:
                raise ValueError(f"{e['id']} 缺少有效的 seen 日期")
            for d in sorted(e["seen"]):
                _check_date(d, e["id"], "seen")
        else:
            if not e["first"]:
                raise ValueError(f"{e['id']} 缺少首记日期")
            _check_date(e["first"], e["id"], "首记")
    return entries


def is_skipped(entry):
    sec = entry["section"]
    return any(tag in sec for tag in SKIP_SECTIONS)


def judgeable(rule):
    """规则是否可判定：不含模糊措辞、长度够，且给出可执行的命令或具体路径。"""
    if not rule:
        return False, "缺少规则字段"
    for w in WEAK_WORDS:
        if w in rule:
            return False, f"含不可判定措辞「{w}」"
    if len(re.sub(r"\s", "", rule)) < MIN_RULE_CHARS:
        return False, f"规则字段过短（不足 {MIN_RULE_CHARS} 个非空白字符）"
    if not (COMMAND_SPAN.search(rule) or PATH_TOKEN.search(rule)):
        return False, "未给出具体命令或路径"
    return True, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mistakes")
    ap.add_argument("--threshold", type=int, default=3, help="固化所需 seen 天数，默认 3")
    ap.add_argument("--days", type=int, default=30, help="休眠 / 观察项归档冷却天数，默认 30")
    ap.add_argument("--today", type=str, default=None,
                    help="以该日期为今天(YYYY-MM-DD)，默认取系统日期；便于测试")
    a = ap.parse_args()

    try:
        entries = parse(a.mistakes)
    except OSError as e:
        print(f"无法读取: {e}", file=sys.stderr)
        return 2
    except ValueError as e:
        print(f"解析错误: {e}", file=sys.stderr)
        return 2
    if not entries:
        print("未解析到任何错题本条目", file=sys.stderr)
        return 2

    if a.today:
        try:
            today = parse_today(a.today)
        except ValueError:
            print(f"--today 日期非法：{a.today}", file=sys.stderr)
            return 2
    else:
        today = date.today()

    candidates, blocked, dormant, stale_obs = [], [], [], []
    active = 0
    for e in entries:
        if is_skipped(e):
            continue
        active += 1
        if e["kind"] == "OBS":
            first = parse_today(e["first"])
            gap = (today - first).days
            if gap >= a.days:
                stale_obs.append((e, first, gap))
            continue
        days = len(e["seen"])
        last = max(e["seen"])
        gap = (today - parse_today(last)).days
        # 冷却休眠：最后一次出现距今 >= days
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
    if stale_obs:
        print(f"可归档观察项（首记 ≥ {a.days} 天，人确认仍未成熟后删除，或成熟后升 M / 出落点建议）：")
        for e, first, gap in stale_obs:
            print(f"  {e['id']} (首记 {first}，{gap} 天)  {e['title']}")
        print()
    if not (candidates or blocked or dormant or stale_obs):
        print("暂无待办。")

    return 1 if (candidates or blocked or dormant or stale_obs) else 0


if __name__ == "__main__":
    sys.exit(main())
