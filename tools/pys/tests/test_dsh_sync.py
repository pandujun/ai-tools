#!/usr/bin/env python3
"""dsh_sync.py 的离线测试：新增/修改/跳过判定、软链与拒绝、退出码。

全部在临时目录里铺最小项目副本，不读写真实的 ~/.dsh/skills，也不联网。
运行: /usr/bin/python3 tools/pys/tests/test_dsh_sync.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
PYS_DIR = TESTS_DIR.parent


def _python() -> str:
    chosen = os.environ.get("SKILLS_TEST_PYTHON")
    if chosen:
        return chosen
    return "/usr/bin/python3" if Path("/usr/bin/python3").exists() else sys.executable


class Project:
    """临时项目：tools/pys 下同时有 skills.py（被导入）与 dsh_sync.py。"""

    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix="dsh-sync-test-"))
        pys = self.root / "tools" / "pys"
        pys.mkdir(parents=True)
        for name in ("skills.py", "dsh_sync.py"):
            shutil.copy2(PYS_DIR / name, pys / name)
        self.source = self.root / "skills"
        self.source.mkdir()
        self.target = self.root / "dsh-skills"
        self.target.mkdir()

    def add_skill(self, name: str, files: dict[str, str], executable: tuple[str, ...] = ()) -> Path:
        skill = self.source / name
        for rel, text in files.items():
            path = skill / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            if rel in executable:
                path.chmod(0o755)
        return skill

    def run(self, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            [_python(), str(self.root / "tools" / "pys" / "dsh_sync.py"), "--target", str(self.target), *args],
            cwd=self.root, capture_output=True, text=True, timeout=60,
            input=stdin,
        )

    def interactive(self, stdin: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [_python(), str(self.root / "tools" / "pys" / "dsh_sync.py")],
            cwd=self.root, capture_output=True, text=True, timeout=60, input=stdin,
        )

    def path(self, *parts: str) -> Path:
        return self.root.joinpath(*parts)

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.project = Project()
        self.project.add_skill(
            "demo",
            {"SKILL.md": "---\nname: demo\ndescription: d\n---\n# demo\n", "scripts/run.py": "print(1)\n"},
            executable=("scripts/run.py",),
        )

    def tearDown(self):
        self.project.cleanup()

    def test_new_skill_is_copied_with_exec_bit_and_junk_skipped(self):
        skill = self.project.add_skill("demo2", {"SKILL.md": "x\n", ".DS_Store": "junk"})
        (skill / "__pycache__").mkdir()
        (skill / "__pycache__" / "a.pyc").write_bytes(b"junk")

        res = self.project.run()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("new       demo2", res.stdout)
        self.assertIn("new       demo", res.stdout)

        copied = self.project.path("dsh-skills", "demo")
        self.assertEqual((copied / "SKILL.md").read_text(encoding="utf-8").splitlines()[1], "name: demo")
        self.assertTrue((copied / "scripts" / "run.py").stat().st_mode & 0o100)
        self.assertFalse(self.project.path("dsh-skills", "demo2", ".DS_Store").exists())
        self.assertFalse(self.project.path("dsh-skills", "demo2", "__pycache__").exists())

    def test_second_run_reports_skipped(self):
        self.assertEqual(self.project.run().returncode, 0)
        again = self.project.run()
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn("skipped   demo", again.stdout)
        self.assertNotIn("new       ", again.stdout)

    def test_source_edit_is_updated_with_file_detail(self):
        self.assertEqual(self.project.run().returncode, 0)
        (self.project.source / "demo" / "SKILL.md").write_text("---\nname: demo\n---\n# v2\n", encoding="utf-8")
        (self.project.source / "demo" / "references").mkdir()
        (self.project.source / "demo" / "references" / "a.md").write_text("a\n", encoding="utf-8")

        res = self.project.run()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("updated   demo", res.stdout)
        self.assertIn("~ SKILL.md", res.stdout)
        self.assertIn("+ references/a.md", res.stdout)
        self.assertIn("# v2", self.project.path("dsh-skills", "demo", "SKILL.md").read_text(encoding="utf-8"))

    def test_check_reports_without_writing(self):
        res = self.project.run("--check")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("new       demo", res.stdout)
        self.assertIn("检查模式", res.stdout)
        self.assertFalse(self.project.path("dsh-skills", "demo").exists())

    def test_stale_files_in_target_are_removed_and_listed(self):
        self.assertEqual(self.project.run().returncode, 0)
        stale = self.project.path("dsh-skills", "demo", "references", "old.md")
        stale.parent.mkdir(parents=True)
        stale.write_text("old\n", encoding="utf-8")

        res = self.project.run()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("updated   demo", res.stdout)
        self.assertIn("- references/old.md", res.stdout)
        self.assertFalse(stale.exists())

    def test_symlink_to_source_counts_as_unchanged(self):
        os.symlink(self.project.source / "demo", self.project.target / "demo")
        res = self.project.run()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("skipped   demo", res.stdout)
        self.assertTrue((self.project.target / "demo").is_symlink())

    def test_symlink_elsewhere_is_refused_until_force(self):
        elsewhere = self.project.path("elsewhere")
        elsewhere.mkdir()
        (elsewhere / "SKILL.md").write_text("other\n", encoding="utf-8")
        os.symlink(elsewhere, self.project.target / "demo")

        refused = self.project.run()
        self.assertEqual(refused.returncode, 2, refused.stderr)
        self.assertIn("skipped   demo", refused.stdout)
        self.assertTrue((self.project.target / "demo").is_symlink())
        self.assertEqual((elsewhere / "SKILL.md").read_text(encoding="utf-8"), "other\n")

        forced = self.project.run("--force")
        self.assertEqual(forced.returncode, 0, forced.stderr)
        self.assertFalse((self.project.target / "demo").is_symlink())
        self.assertIn("name: demo", (self.project.target / "demo" / "SKILL.md").read_text(encoding="utf-8"))

    def test_skills_only_in_target_are_reported_and_untouched(self):
        own = self.project.target / "mine"
        own.mkdir()
        (own / "SKILL.md").write_text("mine\n", encoding="utf-8")
        res = self.project.run()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("仅 DSH 有", res.stdout)
        self.assertIn("mine", res.stdout)
        self.assertEqual((own / "SKILL.md").read_text(encoding="utf-8"), "mine\n")

    def test_selected_skill_and_unknown_name(self):
        self.project.add_skill("other", {"SKILL.md": "o\n"})
        res = self.project.run("demo")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(self.project.path("dsh-skills", "demo", "SKILL.md").is_file())
        self.assertFalse(self.project.path("dsh-skills", "other").exists())

        bad = self.project.run("nope")
        self.assertEqual(bad.returncode, 1)
        self.assertIn("仓库里没有这些 skill", bad.stderr)


class InteractiveTests(unittest.TestCase):
    def setUp(self):
        self.project = Project()
        self.project.add_skill("demo", {"SKILL.md": "---\nname: demo\ndescription: d\n---\n# demo\n"})

    def tearDown(self):
        self.project.cleanup()

    def test_menu_quit_and_invalid_choice(self):
        res = self.project.interactive("9\n0\n")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("同步预览", res.stdout)
        self.assertIn("同步到 DSH skill 目录", res.stdout)
        self.assertIn("无效选择", res.stdout)
        self.assertIn("再见", res.stdout)

    def test_preview_does_not_write(self):
        res = self.project.interactive(f"1\n{self.project.target}\n\nn\n0\n")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("new       demo", res.stdout)
        self.assertIn("检查模式", res.stdout)
        self.assertFalse(self.project.path("dsh-skills", "demo").exists())

    def test_sync_writes_then_reports_skipped(self):
        first = self.project.interactive(f"2\n{self.project.target}\n\nn\n0\n")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("新增 1", first.stdout)
        self.assertTrue(self.project.path("dsh-skills", "demo", "SKILL.md").is_file())

        again = self.project.interactive(f"2\n{self.project.target}\ndemo\nn\n0\n")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn("skipped   demo", again.stdout)
        self.assertIn("新增 0", again.stdout)

    def test_selected_skill_only(self):
        self.project.add_skill("other", {"SKILL.md": "o\n"})
        res = self.project.interactive(f"2\n{self.project.target}\ndemo\nn\n0\n")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(self.project.path("dsh-skills", "demo", "SKILL.md").is_file())
        self.assertFalse(self.project.path("dsh-skills", "other").exists())

    def test_unknown_skill_name_is_reported_and_returns_to_menu(self):
        res = self.project.interactive(f"2\n{self.project.target}\nnope\n0\n")
        self.assertEqual(res.returncode, 0)
        self.assertIn("仓库里没有这些 skill: nope", res.stdout)
        self.assertIn("请选择", res.stdout)
        self.assertFalse(self.project.path("dsh-skills", "nope").exists())

    def test_blocked_symlink_kept_by_default_and_replaced_with_force(self):
        elsewhere = self.project.path("elsewhere")
        elsewhere.mkdir()
        (elsewhere / "SKILL.md").write_text("other\n", encoding="utf-8")
        os.symlink(elsewhere, self.project.target / "demo")

        refused = self.project.interactive(f"2\n{self.project.target}\n\nn\n0\n")
        self.assertEqual(refused.returncode, 0)
        self.assertIn("skipped   demo", refused.stdout)
        self.assertTrue((self.project.target / "demo").is_symlink())
        self.assertEqual((elsewhere / "SKILL.md").read_text(encoding="utf-8"), "other\n")

        forced = self.project.interactive(f"2\n{self.project.target}\n\ny\n0\n")
        self.assertEqual(forced.returncode, 0, forced.stderr)
        self.assertFalse((self.project.target / "demo").is_symlink())
        self.assertIn("name: demo", (self.project.target / "demo" / "SKILL.md").read_text(encoding="utf-8"))

    def test_q_returns_to_menu_without_writing(self):
        res = self.project.interactive(f"2\nq\n1\nq\n0\n")
        self.assertEqual(res.returncode, 0)
        self.assertFalse(self.project.path("dsh-skills", "demo").exists())
        self.assertGreaterEqual(res.stdout.count("请选择"), 3)

    def test_eof_on_prompt_exits_cleanly(self):
        res = self.project.interactive("")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("Traceback", res.stderr)

    def test_force_prompt_shows_default_and_reprompts_on_garbage(self):
        elsewhere = self.project.path("elsewhere")
        elsewhere.mkdir()
        (elsewhere / "SKILL.md").write_text("other\n", encoding="utf-8")
        os.symlink(elsewhere, self.project.target / "demo")

        # 默认是 N：询问强制覆盖时直接回车保持软链；先输入非法值应重问
        refused = self.project.interactive(f"2\n{self.project.target}\n\nmaybe\n\n0\n")
        self.assertEqual(refused.returncode, 0, refused.stderr)
        self.assertIn("[y/N]", refused.stdout)
        self.assertIn("请输入 y 或 n", refused.stdout)
        self.assertTrue((self.project.target / "demo").is_symlink())


if __name__ == "__main__":
    unittest.main(verbosity=2)
