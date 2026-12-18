"""lesson-capture 的 mistake_review.py 可机械验证部分。

evals/evals.json 里的用例分两类：LLM 行为断言（不建 L-NNNN.md、停下询问等）
无法在本机断言；这里只覆盖脚本自身的契约——条目解析、seen 去重、下一个
台账编号、规则可判定性、stub 字段契约与 CLI 退出码口径。
运行: python3 skills/lesson-capture/tests/test_mistake_review.py
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "mistake_review.py"
sys.path.insert(0, str(SCRIPT.parent))

import mistake_review as mr  # noqa: E402


HEADER = "## 未消退\n\n"
OBS = "\n## 观察段\n\n"
ARCHIVED = "\n## 已消退\n\n"

ENTRY_SEEN3 = (
    "### M-001 改公共接口签名后全仓搜调用方\n"
    "- 规则：执行 `grep -rn \"旧方法名\" src/` 确认无遗漏调用方\n"
    "- 原因：只改了接口声明，漏改已有调用方\n"
    "- 证据：SHA abc123\n"
    "- seen：2026-12-13, 2026-12-14, 2026-12-14, 2026-12-15\n"
)
ENTRY_SEEN1 = (
    "### M-002 门禁红了先看失败清单再改代码\n"
    "- 规则：执行 `python3 scripts/validate_assets.py` 并逐条读错误\n"
    "- 原因：拿到红屏直接改，越改越多\n"
    "- seen：2026-12-15\n"
)
ENTRY_WEAK = (
    "### M-003 改完接口要注意调用方\n"
    "- 规则：注意调用方是否也要改\n"
    "- seen：2026-12-10, 2026-12-11, 2026-12-12\n"
)


class ParseTest(unittest.TestCase):
    def _parse(self, body):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "MISTAKES.md"
            p.write_text(HEADER + body + OBS + ARCHIVED, encoding="utf-8")
            return mr.parse(p), d

    def test_seen_counts_unique_dates_not_occurrences(self):
        """同日重复登记必须去重，seen 天数按唯一日期计。"""
        entries, d = self._parse(ENTRY_SEEN3 + "\n" + ENTRY_SEEN1 + "\n")
        by_id = {e["id"]: e for e in entries}
        self.assertEqual(len(by_id["M-001"]["seen"]), 3,
                         "写 4 个 token 但 12-14 重复，只算 3 天")
        self.assertEqual(len(by_id["M-002"]["seen"]), 1)

    def test_rule_and_title_extracted(self):
        entries, d = self._parse(ENTRY_SEEN3 + "\n")
        e = entries[0]
        self.assertIn("grep -rn", e["rule"])
        self.assertEqual(e["title"], "改公共接口签名后全仓搜调用方")

    def test_archived_section_skipped(self):
        entries, d = self._parse(
            OBS + ENTRY_SEEN1 + ARCHIVED + ENTRY_SEEN3 + "\n")
        self.assertEqual([e["id"] for e in entries if not mr.is_archived(e)],
                         ["M-002"])

    def test_empty_entries_exits_2(self):
        """无条目时不能假装成功，退出码 2。"""
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "MISTAKES.md"
            p.write_text(HEADER + OBS + ARCHIVED, encoding="utf-8")
            r = subprocess.run([sys.executable, str(SCRIPT), str(p)],
                              capture_output=True, text=True)
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)


class NextLIdTest(unittest.TestCase):
    def _run(self, names):
        with tempfile.TemporaryDirectory() as d:
            dir = Path(d)
            (dir / "MISTAKES.md").write_text(HEADER, encoding="utf-8")
            for n in names:
                (dir / n).write_text("", encoding="utf-8")
            return mr.next_l_id(dir / "MISTAKES.md")[0]

    def test_empty_dir_starts_at_l0001(self):
        self.assertEqual(self._run([]), "L-0001")

    def test_max_plus_one(self):
        self.assertEqual(self._run(["L-0001.md"]), "L-0002")
        self.assertEqual(self._run(["L-0001.md", "L-0007.md"]), "L-0008")

    def test_mistakes_md_does_not_take_a_number(self):
        """MISTAKES.md 与台账条目同目录，不能参与编号。"""
        self.assertEqual(self._run(["MISTAKES.md"]), "L-0001")

    def test_non_ledger_files_ignored(self):
        self.assertEqual(self._run(["README.md", "notes.txt", "L-01.md"]),
                         "L-0001")


class JudgeableTest(unittest.TestCase):
    def test_command_rule_passes(self):
        ok, _ = mr.judgeable("执行 `grep -rn \"旧方法名\" src/` 确认无遗漏")
        self.assertTrue(ok)

    def test_weak_wording_rejected(self):
        ok, why = mr.judgeable("注意调用方是否也要改")
        self.assertFalse(ok)
        self.assertIn("注意", why)

    def test_no_judgement_way_rejected(self):
        ok, why = mr.judgeable("接口签名要保持风格一致")
        self.assertFalse(ok, why)

    def test_missing_rule_rejected(self):
        ok, why = mr.judgeable(None)
        self.assertFalse(ok)
        self.assertEqual(why, "缺少规则字段")

    def test_script_keyword_counts_as_judgement(self):
        ok, _ = mr.judgeable("运行 scripts/validate_assets.py 并逐条读错误")
        self.assertTrue(ok)


class LessonStubTest(unittest.TestCase):
    def _stub(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "MISTAKES.md"
            p.write_text(HEADER + ENTRY_SEEN3 + "\n", encoding="utf-8")
            e = mr.parse(p)[0]
            return mr.lesson_stub("L-0001", e, max(e["seen"]))

    def test_required_fields_present(self):
        """骨架 REQUIRED 五项缺一即门禁 ERROR。"""
        s = self._stub()
        for field in ("id: L-0001", "title:", "status: judgment",
                      "created: 2026-12-15", "last_seen: 2026-12-15",
                      "enforced_by: null"):
            self.assertIn(field, s, field)

    def test_body_three_sections(self):
        s = self._stub()
        for sec in ("## 现象", "## 根因", "## 怎么避免"):
            self.assertIn(sec, s)

    def test_source_points_back_to_m_entry(self):
        self.assertIn("source: M-001", self._stub())


class CliExitCodeTest(unittest.TestCase):
    def _write(self, d, body):
        p = Path(d) / "lessons" / "MISTAKES.md"
        p.parent.mkdir()
        p.write_text(HEADER + body + OBS + ARCHIVED, encoding="utf-8")
        return p

    def _run(self, p, *extra):
        return subprocess.run([sys.executable, str(SCRIPT), str(p), *extra],
                             capture_output=True, text=True)

    def test_fresh_entry_exits_0(self):
        """刚记的条目没达阈值，退出码 0 是正确结果。"""
        with tempfile.TemporaryDirectory() as d:
            r = self._run(self._write(d, ENTRY_SEEN1 + "\n"))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("暂无待办", r.stdout)

    def test_candidate_exits_1_with_next_id(self):
        """seen≥3 出候选 + 给出下一个编号；脚本只建议，不建文件。"""
        with tempfile.TemporaryDirectory() as d:
            p = self._write(d, ENTRY_SEEN3 + "\n")
            r = self._run(p, "--today", "2026-12-15")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("lessons/L-0001.md", r.stdout)
            self.assertEqual(list(p.parent.glob("L-*.md")), [],
                             "脚本不得自行创建台账条目")

    def test_stub_prints_frontmatter(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._write(d, ENTRY_SEEN3 + "\n")
            r = self._run(p, "--today", "2026-12-15", "--stub")
            self.assertEqual(r.returncode, 1)
            self.assertIn("id: L-0001", r.stdout)
            self.assertIn("enforced_by: null", r.stdout)

    def test_cooled_entry_is_archivable(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._write(d, ENTRY_SEEN3 + "\n")
            r = self._run(p, "--today", "2027-01-20")
            self.assertEqual(r.returncode, 1)
            self.assertIn("可归档", r.stdout)
            self.assertIn("已消退", r.stdout)

    def test_missing_file_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            r = self._run(Path(d) / "MISTAKES.md")
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)

SCRIPT_GUARD = Path(__file__).resolve().parent.parent / "scripts" / "guard_target.py"


class GuardTargetTest(unittest.TestCase):
    """硬防护：落盘目标不得是运行时 skill 加载目录，但项目内 skills/ 源码目录要放行。

    宿主各不相同，判定不认具体平台：已知的运行时 skill 根 + 目标或祖先含 SKILL.md
    + $HOME 下的 skills 路径段兜底。兜底只作用于 $HOME 下，否则本 skill 所在的项目
    内 skills/ 源码目录会被误拒（那是源码资产，不是运行目录）。
    """

    def _build(self, tmp, layout):
        """layout: {相对 tmp 的路径: 'dir'|'skill'|'file'}"""
        for rel, kind in layout.items():
            full = tmp / rel
            full.parent.mkdir(parents=True, exist_ok=True)
            # 两种 kind 都需要先把目录建出来：skill 还要往里写 SKILL.md
            full.mkdir(parents=True, exist_ok=True)
            if kind == "skill":
                (full / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")

    def _guard(self, target, home):
        return subprocess.run(
            [sys.executable, str(SCRIPT_GUARD), str(target), "--home", str(home)],
            capture_output=True, text=True)

    def _t(self, fn):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            return fn(Path(d))

    def test_project_dir_is_safe(self):
        def go(d):
            self._build(d, {"proj/lessons": "dir"})
            r = self._guard(d / "proj" / "lessons" / "MISTAKES.md", d)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("OK", r.stdout)
        self._t(go)

    def test_runtime_skill_roots_rejected(self):
        """已知清单里的宿主加载根全部拒写。"""
        for root in (".agents/skills", ".dsh/skills", ".dsh/skills.custom",
                     ".claude/skills", ".codex/skills", ".cursor/skills",
                     ".windsurf/skills", ".gemini/skills"):
            def go(d, root=root):
                target = d / root / "lesson-capture" / "lessons"
                self._build(d, {str(target): "dir"})
                r = self._guard(target, d)
                self.assertEqual(r.returncode, 1, f"{root}: {r.stdout}{r.stderr}")
            self._t(go)

    def test_skill_own_dir_rejected(self):
        def go(d):
            self._build(d, {"some/skill": "skill"})
            r = self._guard(d / "some" / "skill", d)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)

        def up(d):
            self._build(d, {"some/skill": "skill"})
            r = self._guard(d / "some" / "skill" / "lessons", d)
            self.assertEqual(r.returncode, 1, "skill 的子孙目录也要被拒")
        self._t(go)
        self._t(up)

    def test_project_skill_source_dir_is_safe(self):
        """项目内 skills/<name>/SKILL.md 是源码资产，不在 $HOME 下，不得误拒。"""
        def go(d):
            root = d / "repo"
            self._build(root, {
                "skills/lesson-capture": "skill",
                "lessons": "dir",
            })
            r = self._guard(root / "lessons", d)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self._t(go)

    def test_home_skills_fallback_covers_new_host(self):
        """清单未列到的新宿主，靠 $HOME 下 skills 路径段兜底。"""
        def go(d):
            target = d / "somefutureagent" / "skills" / "lesson-capture"
            self._build(d, {str(target): "dir"})
            r = self._guard(target, d)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self._t(go)

    def test_outside_home_skills_fallback_not_applied(self):
        """兜底只管 $HOME 下；HOME 之外的同名 skills 段不能触发拒写。"""
        def go(d):
            target = d / "srv" / "shared" / "skills" / "lesson-capture"
            self._build(d, {str(target): "dir"})
            r = self._guard(target, d / "home")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self._t(go)

    def test_tilde_expanded(self):
        """字面量 ~ 展开后再比，避免 ~/.dsh/... 写成 ~/../.dsh 绕过。"""
        def go(d):
            target = d / ".dsh" / "skills" / "x"
            self._build(d, {str(target): "dir"})
            r = self._guard(target, d)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self._t(go)


if __name__ == "__main__":
    unittest.main()