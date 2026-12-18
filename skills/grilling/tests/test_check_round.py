#!/usr/bin/env python3
"""grilling 的 check_round.py 单测。仅用 unittest，不依赖第三方库。

evals/evals.json 里的用例是 LLM 行为断言（取证、推荐措辞），无法在本机断言；
这里只覆盖脚本自身的契约——推荐/前提行解析、题号连续性与 --answered 续号、
待核项标注、以及退出码口径。

跑法：python3 -m unittest discover -s skills/grilling/tests -v
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check_round.py"
sys.path.insert(0, str(SCRIPT.parent))

import check_round as cr  # noqa: E402


VALID_ROUND = """【已定】Q1 只做标记不做清单
【待核】recon2 回报（卡住：落点推荐、回填方案）
【作废】上一轮的 Q2 推荐 —— 证据 DDL 无唯一索引，改为按业务编号回填

❓ **Q3** - **标记落在哪一层**: 标记是挂在公告层还是规则层？

➡️ 推荐答案: 挂在公告层单字段
🔑 成立前提: 公告层已有该字段且唯一

---

❓ **Q4** - **回填是否要人工兜底**: 按业务编号回填时，编号重复的行怎么处理？

➡️ 推荐答案: 人工确认后再回填，不自动跳过
🔑 成立前提: 业务编号经 grep 确认在 t_rule 中非唯一，unsettled prerequisite
"""

QUESTION_ONLY = """❓ **Q1** - **只有一个问题**: 是否接受该方案？
"""

MISSING_PREMISE = """❓ **Q2** - **缺前提行**: 是否接受该方案？

➡️ 推荐答案: 接受
"""

DUPLICATE_NUMBER = """❓ **Q1** - **第一题**: 方案 A 还是 B？

➡️ 推荐答案: A
🔑 成立前提: A 已核实

❓ **Q1** - **编号重复**: 是否补 C？

➡️ 推荐答案: 补
🔑 成立前提: C 已核实
"""

GAP_NUMBER = """❓ **Q1** - **第一题**: 方案 A 还是 B？

➡️ 推荐答案: A
🔑 成立前提: A 已核实

❓ **Q5** - **跳号**: 是否补 C？

➡️ 推荐答案: 补
🔑 成立前提: C 已核实
"""

NO_QUESTION = """这一轮没想出要问的题，直接给结论。
"""

CLEAN_ROUND_UNSETTLED = """❓ **Q1** - **依赖在飞取证**: 回填口径怎么定？

➡️ 推荐答案: 按业务编号回填
🔑 成立前提: recon2 回报后确认编号分布，unsettled prerequisite
"""

UNSETTLED_MISSING = """❓ **Q1** - **提到待核项但没标**: 回填口径怎么定？

➡️ 推荐答案: 按业务编号回填
🔑 成立前提: recon2 结论
"""

# 标记独占一行、后面什么都没有 —— 看着合规，实际没给推荐/前提
EMPTY_MARKER = """❓ **Q1** - **空推荐与空前提**: 是否接受该方案？

➡️ 推荐答案
🔑 成立前提

---
"""

# 选项列表跟在裸标记下：这就是推荐正文本身，算有内容
MARKER_THEN_OPTIONS = """❓ **Q1** - **推荐写在选项列表里**: 是否接受该方案？

➡️ 推荐答案
- (a) 接受，代价是回填脚本要改
- (b) 拒绝
🔑 成立前提
选 (a) 时已核实字段存在
"""

# 只有选项列表、推荐与前提两个标记都没有
OPTIONS_ONLY = """❓ **Q1** - **通篇没有推荐**: 是否接受该方案？

- (a) 接受
- (b) 拒绝
"""


class CheckRoundTest(unittest.TestCase):
    def codes(self, text: str, answered: list[int] = (), pending: list[str] = ()) -> set[str]:
        return {f.code for f in cr.check(text, list(answered), list(pending))}

    def test_valid_round_passes(self) -> None:
        self.assertEqual(self.codes(VALID_ROUND), set())

    def test_missing_premise_reported(self) -> None:
        codes = self.codes(MISSING_PREMISE)
        self.assertIn("MISSING_PREMISE", codes)
        self.assertNotIn("MISSING_RECOMMEND", codes)

    def test_missing_recommend_reported(self) -> None:
        codes = self.codes(QUESTION_ONLY)
        self.assertIn("MISSING_RECOMMEND", codes)
        self.assertIn("MISSING_PREMISE", codes)

    def test_duplicate_number_reported(self) -> None:
        self.assertIn("NUMBER_DUP", self.codes(DUPLICATE_NUMBER))

    def test_gap_number_reported(self) -> None:
        self.assertIn("NUMBER_GAP", self.codes(GAP_NUMBER))

    def test_no_question_reports_no_questions(self) -> None:
        self.assertEqual(self.codes(NO_QUESTION), {"NO_QUESTIONS"})

    def test_question_may_carry_any_absolute_number(self) -> None:
        # 题号是全局递增的，续轮里首题完全可以是 Q8，脚本不要求从 Q1 起
        self.assertEqual(self.codes(CLEAN_ROUND_UNSETTLED, answered=()), set())

    def test_reasking_answered_number_is_reported(self) -> None:
        # Q1 已在 --answered 里，本轮又出 Q1 = 已定清单没登记
        self.assertIn("REASKED", self.codes(CLEAN_ROUND_UNSETTLED, answered=[1]))
        # 未答到它就不报
        self.assertEqual(self.codes(CLEAN_ROUND_UNSETTLED, answered=[7]), set())

    def test_pending_name_in_body_requires_unsettled_marker(self) -> None:
        codes = self.codes(UNSETTLED_MISSING, pending=["recon2"])
        self.assertIn("MISSING_UNSETTLED", codes)

    def test_pending_marker_satisfies_check(self) -> None:
        # 标了 unsettled prerequisite 就不报
        self.assertEqual(self.codes(CLEAN_ROUND_UNSETTLED, pending=["recon2"]), set())

    def test_pending_names_parsed_from_header(self) -> None:
        names = cr.parse_pending(VALID_ROUND)
        self.assertIn("recon2 回报", names)
        # 括注「（卡住：…）」被剥掉
        self.assertFalse(any("卡住" in n for n in names))

    def test_missing_premise_line_has_line_number(self) -> None:
        findings = cr.check(MISSING_PREMISE, [], [])
        self.assertTrue(any("第 " in str(f) for f in findings))

    def test_bare_marker_with_nothing_after_is_empty(self) -> None:
        # 「➡️ 推荐答案」独占一行、后面只有空行和分隔线 = 空推荐，不能放过
        codes = self.codes(EMPTY_MARKER)
        self.assertIn("MISSING_RECOMMEND", codes)
        self.assertIn("MISSING_PREMISE", codes)

    def test_options_list_is_recommend_content(self) -> None:
        # 推荐正文就是选项列表：裸标记后紧跟「- (a)」算有内容
        self.assertEqual(self.codes(MARKER_THEN_OPTIONS), set())

    def test_options_list_without_markers_reports_missing(self) -> None:
        # 只有选项列表、两个标记都没有 = 真缺
        codes = self.codes(OPTIONS_ONLY)
        self.assertIn("MISSING_RECOMMEND", codes)
        self.assertIn("MISSING_PREMISE", codes)

    def test_block_form_with_next_line_content_passes(self) -> None:
        # 标记独占一行、内容在下一行 —— 与单行形式等价，都算合规
        text = (
            "❓ **Q1** - **块形式**: 是否接受该方案？\n\n"
            "➡️ 推荐答案\n选 (a) 接受。\n\n"
            "🔑 成立前提\n已核实 record_id 可空性。\n"
        )
        self.assertEqual(self.codes(text), set())


class CliTest(unittest.TestCase):
    def _write(self, text: str) -> Path:
        directory = Path(tempfile.mkdtemp(prefix="check_round_"))
        path = directory / "round.md"
        path.write_text(text, encoding="utf-8")
        return path

    def _run(self, *args: str) -> tuple[int, str, str]:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
            check=False,
        )
        return result.returncode, result.stdout, result.stderr

    def test_cli_exit_zero_on_valid_round(self) -> None:
        path = self._write(CLEAN_ROUND_UNSETTLED)
        code, out, _ = self._run(str(path), "--answered", "7")
        self.assertEqual(code, 0, msg=out)
        self.assertIn("check_round: OK", out)

    def test_cli_exit_one_on_bad_round(self) -> None:
        path = self._write(MISSING_PREMISE)
        code, out, _ = self._run(str(path))
        self.assertEqual(code, 1)
        self.assertIn("check_round: 1 个问题", out)
        self.assertIn("MISSING_PREMISE", out)

    def test_cli_bad_path_exits_one(self) -> None:
        code, _, _ = self._run("/definitely/not/a/file.md")
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)