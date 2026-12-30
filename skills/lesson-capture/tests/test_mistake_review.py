"""lesson-capture 的 mistake_review.py / guard_target.py 可机械验证部分。

evals/evals.json 里的用例分两类：LLM 行为断言（不自行改 AGENTS.md、停下询问等）
无法在本机断言；这里只覆盖脚本自身的契约——条目解析、seen 去重、已固化/已休眠段
跳过、规则可判定性、CLI 退出码口径，以及硬防护的判定边界。
运行: python3 skills/lesson-capture/tests/test_mistake_review.py
"""
import os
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
CURED = "\n## 已固化\n\n"
DORMANT = "\n## 已休眠\n\n"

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
OBS_ENTRY = (
    "### OBS-001 怀疑并发下缓存会脏读\n"
    "- 现象：压测偶发返回旧值，无法稳定复现\n"
    "- 待定：未定位是否资源竞争\n"
    "- 首记：2026-12-15\n"
)


class ParseTest(unittest.TestCase):
    def _parse(self, body):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "MISTAKES.md"
            p.write_text(HEADER + body + OBS + CURED + DORMANT, encoding="utf-8")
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

    def test_fixed_and_dormant_sections_skipped(self):
        """已固化只剩索引行、已休眠只留历史，都不参与复盘。"""
        entries, d = self._parse(
            OBS + ENTRY_SEEN1 + CURED + ENTRY_SEEN3 + DORMANT + ENTRY_WEAK)
        self.assertEqual([e["id"] for e in entries if not mr.is_skipped(e)],
                         ["M-002"])

    def test_empty_entries_exits_2(self):
        """无条目时不能假装成功，退出码 2。"""
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "MISTAKES.md"
            p.write_text(HEADER + OBS + CURED + DORMANT, encoding="utf-8")
            r = subprocess.run([sys.executable, str(SCRIPT), str(p)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)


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

    def test_script_and_project_paths_count_as_judgement(self):
        """脚本路径与 Java 项目常见后缀的裸文件名都算具体路径。"""
        ok, _ = mr.judgeable("运行 scripts/validate_assets.py 并逐条读错误")
        self.assertTrue(ok)
        for name in ("OrderService.java", "mapper/OrderMapper.xml",
                     "build.gradle", "settings.gradle.kts", "schema.sql",
                     "application.properties", "OrderDto.kt"):
            token = mr.PATH_TOKEN.search(name)
            self.assertIsNotNone(token, name)
            self.assertEqual(token.group(0), name)
            rule = f"改动涉及 {name} 时必须同步更新对应测试断言"
            ok, why = mr.judgeable(rule)
            self.assertTrue(ok, f"{name}: {why}")

    def test_keywords_alone_are_not_a_judgement_way(self):
        """「执行」「路径」这些字眼本身不算判定方式，必须落到命令或具体路径。"""
        for rule in ("执行时多看看输出结果再说", "路径要写对，不要写错位置"):
            ok, why = mr.judgeable(rule)
            self.assertFalse(ok, rule)
            self.assertIn("未给出具体命令或路径", why)

    def test_backtick_without_command_is_not_enough(self):
        ok, _ = mr.judgeable("接口签名保持 `一致` 就好，别乱改")
        self.assertFalse(ok)

    def test_short_rule_rejected(self):
        ok, why = mr.judgeable("检查 ls 输出")
        self.assertFalse(ok, why)
        self.assertIn("过短", why)


class CliExitCodeTest(unittest.TestCase):
    def _write(self, d, body):
        p = Path(d) / "MISTAKES.md"
        p.write_text(HEADER + body + OBS + CURED + DORMANT, encoding="utf-8")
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

    def test_candidate_exits_1(self):
        """seen≥3 出候选；脚本只列清单，不落任何文件。"""
        with tempfile.TemporaryDirectory() as d:
            p = self._write(d, ENTRY_SEEN3 + "\n")
            r = self._run(p, "--today", "2026-12-15")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("待固化候选", r.stdout)
            self.assertIn("M-001", r.stdout)
            self.assertEqual(sorted(x.name for x in Path(d).iterdir()),
                             ["MISTAKES.md"], "脚本不得自行写文件")

    def test_weak_rule_goes_to_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._write(d, ENTRY_WEAK + "\n")
            r = self._run(p, "--today", "2026-12-15")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("规则不可判定", r.stdout)
            self.assertNotIn("待固化候选", r.stdout)

    def test_cooled_entry_is_dormant(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._write(d, ENTRY_SEEN3 + "\n")
            r = self._run(p, "--today", "2027-01-20")
            self.assertEqual(r.returncode, 1)
            self.assertIn("可休眠", r.stdout)
            self.assertIn("已休眠", r.stdout)

    def test_missing_file_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            r = self._run(Path(d) / "MISTAKES.md")
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)

    def test_bad_seen_date_exits_2(self):
        """seen 日期非法按解析错误退出 2，不抛堆栈、不当作无待办。"""
        with tempfile.TemporaryDirectory() as d:
            bad = ENTRY_SEEN1.replace("seen：2026-12-15", "seen：2026-13-40")
            r = self._run(self._write(d, bad))
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn("解析错误", r.stderr)

    def test_missing_seen_exits_2(self):
        """缺 seen 的 M 条目不能被静默算成「无待办」。"""
        with tempfile.TemporaryDirectory() as d:
            bad = ENTRY_SEEN1.replace("- seen：2026-12-15\n", "")
            r = self._run(self._write(d, bad))
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn("seen", r.stderr)

    def test_bad_today_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            r = self._run(self._write(d, ENTRY_SEEN1 + "\n"), "--today", "2026-02-30")
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)

    def test_stale_observation_archivable(self):
        """观察项不计 seen、不进候选；首记满 30 天进可归档清单。"""
        with tempfile.TemporaryDirectory() as d:
            p = self._write(d, ENTRY_SEEN1 + "\n" + OBS_ENTRY + "\n")
            r = self._run(p, "--today", "2026-12-15")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertNotIn("待固化候选", r.stdout)
            r = self._run(p, "--today", "2027-01-20")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("可归档观察项", r.stdout)
            self.assertIn("OBS-001", r.stdout)

    def test_observation_requires_first_date(self):
        with tempfile.TemporaryDirectory() as d:
            bad = OBS_ENTRY.replace("- 首记：2026-12-15\n", "")
            r = self._run(self._write(d, bad + "\n"))
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn("首记", r.stderr)


SCRIPT_GUARD = Path(__file__).resolve().parent.parent / "scripts" / "guard_target.py"


class GuardTargetTest(unittest.TestCase):
    """硬防护：落盘目标不得是运行时 skill 加载目录，但项目内 skills/ 源码目录要放行。

    宿主各不相同，判定不认具体平台：已知的运行时 skill 根 + 目标或祖先含 SKILL.md
    + $HOME 下的 skills 路径段兜底。兜底只作用于 $HOME 下，且命中段本身是 git 工作树
    根时放行——项目根目录名恰好叫 skills 时不能因此拒写自己的错题本。
    """

    def _build(self, tmp, layout):
        """layout: {相对 tmp 的路径: 'dir'|'skill'|'gitroot'}"""
        for rel, kind in layout.items():
            full = tmp / rel
            full.parent.mkdir(parents=True, exist_ok=True)
            full.mkdir(parents=True, exist_ok=True)
            if kind == "skill":
                (full / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")
            elif kind == "gitroot":
                (full / ".git").mkdir(exist_ok=True)

    def _guard(self, target, home):
        return subprocess.run(
            [sys.executable, str(SCRIPT_GUARD), str(target), "--home", str(home)],
            capture_output=True, text=True)

    def _t(self, fn):
        with tempfile.TemporaryDirectory() as d:
            return fn(Path(d))

    def test_project_dir_is_safe(self):
        def go(d):
            self._build(d, {"proj": "dir"})
            r = self._guard(d / "proj" / "MISTAKES.md", d)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("OK", r.stdout)
        self._t(go)

    def test_runtime_skill_roots_rejected(self):
        """已知清单里的宿主加载根全部拒写。"""
        for root in (".agents/skills", ".dsh/skills", ".dsh/skills.custom",
                     ".claude/skills", ".codex/skills", ".cursor/skills",
                     ".windsurf/skills", ".gemini/skills"):
            def go(d, root=root):
                target = d / root / "lesson-capture"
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
            r = self._guard(d / "some" / "skill" / "data", d)
            self.assertEqual(r.returncode, 1, "skill 的子孙目录也要被拒")
        self._t(go)
        self._t(up)

    def test_project_skill_source_dir_is_safe(self):
        """项目内 skills/<name>/SKILL.md 是源码资产，不得误拒。"""
        def go(d):
            root = d / "repo"
            self._build(root, {"skills/lesson-capture": "skill"})
            r = self._guard(root / "MISTAKES.md", d)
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

    def test_git_worktree_root_named_skills_is_safe(self):
        """项目根目录名恰好是 skills 且自身是 git 仓库时不得拒写。"""
        def go(d):
            root = d / "pandj" / "skills"
            self._build(d, {"pandj/skills": "gitroot"})
            r = self._guard(root / "MISTAKES.md", d)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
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
            # expanduser 取的是进程 HOME，要和 --home 指向同一目录
            env = {**os.environ, "HOME": str(d)}
            r = subprocess.run(
                [sys.executable, str(SCRIPT_GUARD),
                 "~/.dsh/skills/x/MISTAKES.md", "--home", str(d)],
                capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("运行时 skill 根", r.stdout)
        self._t(go)


if __name__ == "__main__":
    unittest.main()
