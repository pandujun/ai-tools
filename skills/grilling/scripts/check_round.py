#!/usr/bin/env python3
"""check_round.py — 校验 grilling 一轮的格式硬约束。

只查格式，不判断问题问得好不好。查三条：

  1. 每题必须紧跟 `➡️ 推荐答案` 与 `🔑 成立前提` 两行（推荐不给前提 = 整轮可被一句话否掉）。
  2. 题号全局递增、不跳号、不重复（重排会让已定清单的题号失去意义）。
  3. 正文里出现「【待核】」登记名的题，必须自己标明 `unsettled prerequisite`
     （依赖在飞取证却装作已定的题，正是 grilling 最容易出的错）。
  4. 已答题号（--answered）不得在本轮重新出现（重复追问 = 已定清单没登记）。

用法：
    python check_round.py <transcript.md> [--answered Q1,Q3] [--pending 落点推荐,回填方案]

退出码：0 通过；1 有问题（逐条打印）。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# ❓ **Q3** - **标题**: 正文
QUESTION_RE = re.compile(r"^\s*❓\s*\*\*Q(\d+)\*\*")
RECOMMEND_TOKEN = "推荐答案"
PREMISE_TOKEN = "成立前提"
RECOMMEND_ICON = "➡️"
PREMISE_ICON = "🔑"
UNSETTLED_TOKEN = "unsettled prerequisite"

RECOMMEND_LINE_RE = re.compile(rf"^\s*(?:{RECOMMEND_ICON}\s*)?{RECOMMEND_TOKEN}")
PREMISE_LINE_RE = re.compile(rf"^\s*(?:{PREMISE_ICON}\s*)?{PREMISE_TOKEN}")
PENDING_LINE_RE = re.compile(r"^【待核】\s*(.+)")

# 标记行只写了标记、没写内容（如「➡️ 推荐答案」独占一行）时，后面若是这些，
# 说明标记下面不是本标记自己的内容：新问题、分隔线、登记表
NON_STRUCTURAL_RE = re.compile(r"^\s*(?:❓|【|---)")
# 选项列表行「- (a) …」算内容
OPTION_LINE_RE = re.compile(r"^\s*[-*]\s*(?:[（(][a-z][)）]|\d+[)）])")
# 「➡️ 推荐答案」/「🔑 成立前提」整行只有标记、没有内容
EMPTY_RE = re.compile(
    rf"^\s*(?:{RECOMMEND_ICON}\s*)?{RECOMMEND_TOKEN}\s*$|^\s*(?:{PREMISE_ICON}\s*)?{PREMISE_TOKEN}\s*$"
)


class Finding:
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        self.detail = detail

    def __str__(self) -> str:
        return f"[{self.code}] {self.detail}"


def parse_pending(text: str) -> list[str]:
    """登记名（一行一个）：【待核】recon2 回报（卡住：落点推荐、回填方案）"""
    names: list[str] = []
    for line in text.splitlines():
        match = PENDING_LINE_RE.match(line.strip())
        if not match:
            continue
        label = match.group(1)
        # 去掉「（卡住：…）」这类括注，括号外那部分才是待核项的名字
        label = re.split(r"[（(]", label)[0].strip()
        if label:
            names.append(label)
    return names


def _is_other_structure(line: str) -> bool:
    """判定一行是不是结构行：另一个裸标记、分隔线、新问题、登记表或选项列表。"""
    return bool(EMPTY_RE.match(line) or NON_STRUCTURAL_RE.match(line) or OPTION_LINE_RE.match(line))


def block_has_content(body: list[str], token_re: re.Pattern) -> bool:
    """标记行可以写成「➡️ 推荐答案: 内容」单行形式，也可以标记独占一行、内容跟在下一行。

    两种都算有内容；标记行之后只有结构行或空行才算空。只查 token 行本身非空会放过
    「➡️ 推荐答案」单独一行、后面接空行的空推荐——那种行看着合规，实际啥也没说。
    """
    for idx, line in enumerate(body):
        if not token_re.match(line):
            continue
        if not EMPTY_RE.match(line):
            return True
        for nxt in body[idx + 1 :]:
            nxt = nxt.strip()
            if not nxt:
                continue
            if _is_other_structure(nxt):
                # 越过结构行继续找：「➡️ 推荐答案」后面常紧跟「🔑 成立前提」，
                # 不能把后者误认成本标记的内容
                continue
            return True
        return False
    return False


def parse_questions(text: str) -> list[dict]:
    """按出现顺序收集问题块，块体 = 该 ❓ 行到下一个 ❓ 行之间的全部文本。"""
    lines = text.splitlines()
    hits = [(idx, int(m.group(1))) for idx, line in enumerate(lines) if (m := QUESTION_RE.match(line))]
    blocks: list[dict] = []
    for pos, (idx, number) in enumerate(hits):
        end = hits[pos + 1][0] if pos + 1 < len(hits) else len(lines)
        body = lines[idx + 1 : end]
        blocks.append(
            {
                "number": number,
                "line": idx + 1,
                "has_recommend": block_has_content(body, RECOMMEND_LINE_RE),
                "has_premise": block_has_content(body, PREMISE_LINE_RE),
                "has_unsettled": UNSETTLED_TOKEN in "\n".join(body),
                "body": "\n".join(body),
            }
        )
    return blocks


def check(transcript: str, answered: list[int], pending: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    blocks = parse_questions(transcript)
    if not blocks:
        findings.append(Finding("NO_QUESTIONS", "没有匹配 `❓ **Q<n>**` 的问题；写不出题就明说本轮无前沿，别硬凑"))
        return findings

    numbers = [b["number"] for b in blocks]
    for prev, nxt in zip(numbers, numbers[1:]):
        if nxt == prev:
            findings.append(Finding("NUMBER_DUP", f"Q{prev} 编号在本轮出现两次"))
        elif nxt != prev + 1:
            findings.append(Finding("NUMBER_GAP", f"Q{prev} 之后出现 Q{nxt}，题号跳号或倒序"))
    # 已答题号不得重新追问（题号是全局唯一的，重问说明已定清单没登记）
    for block in blocks:
        if block["number"] in answered:
            findings.append(
                Finding("REASKED", f"Q{block['number']}（第 {block['line']} 行）在 --answered 里，属于重复追问已答题")
            )

    for block in blocks:
        label = f"Q{block['number']}（第 {block['line']} 行）"
        if not block["has_recommend"]:
            findings.append(Finding("MISSING_RECOMMEND", f"{label} 缺 `{RECOMMEND_TOKEN} 推荐答案` 行"))
        if not block["has_premise"]:
            findings.append(Finding("MISSING_PREMISE", f"{label} 缺 `{PREMISE_TOKEN} 成立前提` 行"))
        if pending and not block["has_unsettled"]:
            # 只对该问题正文里点名了某个待核项的情况要求标注
            hit = [name for name in pending if name in block["body"]]
            if hit:
                findings.append(
                    Finding(
                        "MISSING_UNSETTLED",
                        f"{label} 正文提到待核项「{'、'.join(hit)}」却未标明 `{UNSETTLED_TOKEN}`",
                    )
                )
    return findings


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", help="本轮转录的 markdown 文件")
    parser.add_argument("--answered", default="", help="已答题号，逗号分隔，如 Q1,Q3")
    parser.add_argument("--pending", default="", help="待核项名，逗号分隔，如 落点推荐,回填方案")
    args = parser.parse_args(argv)

    path = Path(args.transcript)
    if not path.is_file():
        print(f"[BAD_PATH] {args.transcript} 不是文件", file=sys.stderr)
        return 1

    text = path.read_text(encoding="utf-8")
    answered = [int(m.group(1)) for line in args.answered.split(",") if (m := re.match(r"Q(\d+)", line.strip()))]
    pending = [p.strip() for p in args.pending.split(",") if p.strip()]

    findings = check(text, answered, pending)
    for finding in findings:
        print(finding)
    if findings:
        print(f"check_round: {len(findings)} 个问题")
        return 1
    print(f"check_round: OK（{len(parse_questions(text))} 题格式合规）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
