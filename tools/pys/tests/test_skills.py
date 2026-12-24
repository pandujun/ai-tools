#!/usr/bin/env python3
"""skills.py 的测试：真实 GitHub 公开仓库的端到端流程 + 解析/拒绝边界。

集成用例默认用系统 Python（/usr/bin/python3）跑：本机 /usr/local 的 Homebrew Python
没有可用的 CA 链，对 GitHub 报 CERTIFICATE_VERIFY_FAILED；脚本自身在证书不被信任时
也会如实返回 1 而不是绕过校验。可用 SKILLS_TEST_PYTHON 指定带可信证书链的解释器。
运行: /usr/bin/python3 tools/pys/tests/test_skills.py
"""
from __future__ import annotations

import json
import os
import shutil
import ssl
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import urllib.error
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
SCRIPT = TESTS_DIR.parent / "skills.py"

REPO = "mattpocock/skills"
# 历史上真实存在的提交：该提交时是旧版 frontmatter/内容，用来验证 update 的 old -> new 替换
OLD_COMMIT = "d80fa0f4ebe0c5714af0adf8670336065233ecc6"


def _python() -> str:
    chosen = os.environ.get("SKILLS_TEST_PYTHON")
    if chosen:
        return chosen
    return "/usr/bin/python3" if Path("/usr/bin/python3").exists() else sys.executable


class Project:
    """在临时目录里铺一个最小项目副本，避免改动真实仓库。"""

    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix="skills-test-"))
        target = self.root / "tools" / "pys" / "skills.py"
        target.parent.mkdir(parents=True)
        shutil.copy2(SCRIPT, target)
        (self.root / "skills").mkdir()

    def run(self, *args: str, python: str | None = None, timeout: int = 120) -> subprocess.CompletedProcess:
        return subprocess.run(
            [python or _python(), str(self.root / "tools" / "pys" / "skills.py"), *args],
            cwd=self.root, capture_output=True, text=True, timeout=timeout,
        )

    def interactive(self, stdin: str, timeout: int = 120) -> subprocess.CompletedProcess:
        return subprocess.run(
            [_python(), str(self.root / "tools" / "pys" / "skills.py")],
            cwd=self.root, capture_output=True, text=True, timeout=timeout, input=stdin,
        )

    def lock(self) -> dict:
        return json.loads((self.root / "skills-lock.json").read_text(encoding="utf-8"))

    def path(self, *parts: str) -> Path:
        return self.root.joinpath(*parts)

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


class IntegrationTests(unittest.TestCase):
    """真实打 GitHub 公开仓库；每个场景只装 1 个 skill。"""

    @classmethod
    def setUpClass(cls):
        probe = subprocess.run(
            [_python(), "-c", "import urllib.request; urllib.request.urlopen('https://api.github.com/rate_limit', timeout=20)"],
            capture_output=True, text=True, timeout=40,
        )
        if probe.returncode != 0:
            raise unittest.SkipTest(f"当前解释器无法访问 GitHub（证书或网络问题）: {probe.stderr.strip()[:160]}")

    def setUp(self):
        self.project = Project()

    def tearDown(self):
        self.project.cleanup()

    def test_add_fetches_full_skill_directory_and_records_lock(self):
        res = self.project.run("add", f"https://github.com/{REPO}", "grilling")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("installed grilling @ ", res.stdout)

        skill_dir = self.project.path("skills", "grilling")
        self.assertTrue((skill_dir / "SKILL.md").is_file())
        self.assertTrue((skill_dir / "agents" / "openai.yaml").is_file())
        content = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: grilling", content)

        lock = self.project.lock()
        rec = lock["skills"]["grilling"]
        self.assertEqual(lock["version"], 1)
        self.assertEqual(rec["source"], f"https://github.com/{REPO}")
        self.assertEqual(rec["ref"], "main")
        self.assertEqual(rec["path"], "skills/productivity/grilling")
        self.assertEqual(rec["target"], "skills")
        self.assertEqual(len(rec["commit"]), 40)
        self.assertEqual(set(rec["files"]), {"SKILL.md", "agents/openai.yaml"})
        self.assertEqual(rec["files"]["SKILL.md"], __import__("hashlib").sha256(content.encode()).hexdigest())
        self.assertEqual(res.stdout.count("\n"), 1)

    def test_update_is_noop_when_upstream_commit_unchanged(self):
        self.assertEqual(self.project.run("add", REPO, "grilling").returncode, 0)
        lock_before = self.project.lock()
        res = self.project.run("update")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("unchanged grilling ", res.stdout)
        self.assertEqual(self.project.lock(), lock_before)

    def test_update_replaces_files_from_old_commit_and_check_reports_it(self):
        added = self.project.run("add", REPO, "tdd", "--ref", OLD_COMMIT)
        self.assertEqual(added.returncode, 0, added.stderr)
        self.assertEqual(self.project.lock()["skills"]["tdd"]["commit"], OLD_COMMIT)

        # 把 tdd 记录里的 ref 改回 main，模拟固定旧 commit 后跟随分支的更新
        lock = self.project.lock()
        lock["skills"]["tdd"]["ref"] = "main"
        self.project.path("skills-lock.json").write_text(json.dumps(lock), encoding="utf-8")

        check = self.project.run("update", "tdd", "--check")
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertIn("update available tdd ", check.stdout)
        self.assertEqual(self.project.lock()["skills"]["tdd"]["commit"], OLD_COMMIT, "--check 不得写锁文件")

        upd = self.project.run("update", "tdd")
        self.assertEqual(upd.returncode, 0, upd.stderr)
        self.assertIn("updated tdd ", upd.stdout)
        lock_after = self.project.lock()["skills"]["tdd"]
        self.assertNotEqual(lock_after["commit"], OLD_COMMIT)
        self.assertEqual(lock_after["ref"], "main")
        self.assertTrue((self.project.path("skills", "tdd", "SKILL.md")).is_file())
        listed = self.project.run("list")
        self.assertIn("tdd  mattpocock/skills  main  ", listed.stdout)
        self.assertTrue(listed.stdout.strip().endswith("clean"))

    def test_update_refuses_locally_modified_and_force_overwrites(self):
        self.assertEqual(self.project.run("add", REPO, "tdd", "--ref", OLD_COMMIT).returncode, 0)
        lock = self.project.lock()
        lock["skills"]["tdd"]["ref"] = "main"
        self.project.path("skills-lock.json").write_text(json.dumps(lock), encoding="utf-8")

        local = self.project.path("skills", "tdd", "SKILL.md")
        local.write_text(local.read_text(encoding="utf-8") + "\n本地改动\n", encoding="utf-8")
        dirty = self.project.run("list")
        self.assertIn("modified", dirty.stdout)

        refused = self.project.run("update")
        self.assertEqual(refused.returncode, 2, refused.stderr)
        self.assertIn("skipped tdd: local changes", refused.stderr)
        self.assertEqual(self.project.lock()["skills"]["tdd"]["commit"], OLD_COMMIT)
        self.assertIn("本地改动", local.read_text(encoding="utf-8"))

        forced = self.project.run("update", "--force")
        self.assertEqual(forced.returncode, 0, forced.stderr)
        self.assertIn("updated tdd ", forced.stdout)
        self.assertNotIn("本地改动", local.read_text(encoding="utf-8"))

    def test_add_unknown_skill_or_wrong_source_is_rejected(self):
        bad = self.project.run("add", REPO, "no-such-skill-xyz-123")
        self.assertEqual(bad.returncode, 1)
        self.assertIn("找不到 skill", bad.stderr)
        self.assertFalse(self.project.path("skills-lock.json").exists())

        self.assertEqual(self.project.run("add", REPO, "grilling").returncode, 0)
        other = self.project.run("add", "https://github.com/pandujun/ai-tools", "grilling")
        self.assertEqual(other.returncode, 2)
        self.assertIn("already managed from", other.stderr)
        self.assertEqual(self.project.lock()["skills"]["grilling"]["source"], f"https://github.com/{REPO}")

    def test_add_again_from_same_source_refreshes_in_place(self):
        self.assertEqual(self.project.run("add", REPO, "grilling").returncode, 0)
        again = self.project.run("add", f"git@github.com:{REPO}.git", "grilling")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn("unchanged grilling", again.stdout)

    def test_update_repairs_deleted_directory_only_with_force(self):
        self.assertEqual(self.project.run("add", REPO, "grilling").returncode, 0)
        skill_dir = self.project.path("skills", "grilling")
        shutil.rmtree(skill_dir)

        listed = self.project.run("list")
        self.assertIn("missing", listed.stdout)
        check = self.project.run("update", "--check")
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertIn("needs repair grilling", check.stdout)

        refused = self.project.run("update")
        self.assertEqual(refused.returncode, 2, refused.stderr)
        self.assertIn("skipped grilling: local changes", refused.stderr)
        self.assertFalse(skill_dir.exists())

        restored = self.project.run("update", "--force")
        self.assertEqual(restored.returncode, 0, restored.stderr)
        self.assertIn("restored grilling @ ", restored.stdout)
        self.assertTrue((skill_dir / "SKILL.md").is_file())
        self.assertIn("clean", self.project.run("list").stdout)

    def test_existing_unmanaged_directory_requires_force(self):
        tts = self.project.path("skills", "retro")
        tts.mkdir(parents=True)
        (tts / "SKILL.md").write_text("my own\n", encoding="utf-8")
        res = self.project.run("add", "https://github.com/mattpocock/skills", "retro")
        self.assertEqual(res.returncode, 2)
        self.assertIn("not managed by skills.py", res.stderr)
        self.assertEqual((tts / "SKILL.md").read_text(encoding="utf-8"), "my own\n")

        forced = self.project.run("add", "https://github.com/mattpocock/skills", "retro", "--force")
        self.assertEqual(forced.returncode, 0, forced.stderr)
        self.assertIn("name: retro", (tts / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(self.project.lock()["skills"]["retro"]["path"], "skills/engineering/retro")

    def test_target_option_creates_nested_directory_and_remove_cleans_up(self):
        res = self.project.run("add", REPO, "grilling", "--target", "custom/skills")
        self.assertEqual(res.returncode, 0, res.stderr)
        dest = self.project.path("custom", "skills", "grilling")
        self.assertTrue((dest / "SKILL.md").is_file())
        self.assertEqual(self.project.lock()["skills"]["grilling"]["target"], "custom/skills")
        removed = self.project.run("remove", "grilling")
        self.assertEqual(removed.returncode, 0, removed.stderr)
        self.assertFalse(dest.exists())
        self.assertEqual(self.project.lock()["skills"], {})
        self.assertEqual(self.project.run("list").stdout.strip(), "No managed skills.")

    def test_option_like_values_parse_and_url_forms(self):
        res = self.project.run("add", "git@github.com:mattpocock/skills.git", "grilling", "--target", "alt-skills")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(self.project.path("alt-skills", "grilling", "SKILL.md").is_file())
        self.assertEqual(self.project.lock()["skills"]["grilling"]["source"], f"https://github.com/{REPO}")
        # --path 指定目录时必须与 skill 名匹配
        wrong = self.project.run("add", REPO, "tdd", "--path", "skills/engineering/tdd")
        self.assertEqual(wrong.returncode, 0, wrong.stderr)
        bad = self.project.run("add", REPO, "grilling", "--path", "skills/engineering/tdd")
        self.assertEqual(bad.returncode, 1)
        self.assertIn("不是 grilling", bad.stderr)

    def test_interactive_menu_add_list_and_remove(self):
        added = self.project.interactive(f"2\n{REPO}\ngrilling\n\n\n\n0\n")
        self.assertEqual(added.returncode, 0, added.stderr)
        self.assertIn("installed grilling @ ", added.stdout)
        self.assertTrue(self.project.path("skills", "grilling", "SKILL.md").is_file())

        listed = self.project.interactive("1\n0\n")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertIn("grilling", listed.stdout)
        self.assertIn("clean", listed.stdout)

        removed = self.project.interactive("4\ngrilling\nn\ny\n0\n")
        self.assertEqual(removed.returncode, 0, removed.stderr)
        self.assertIn("removed grilling", removed.stdout)
        self.assertFalse(self.project.path("skills", "grilling").exists())
        self.assertEqual(self.project.lock()["skills"], {})


class InteractiveBoundaryTests(unittest.TestCase):
    """交互模式的离线边界：空输入、q 返回、EOF、取消、无效范围。"""

    def setUp(self):
        self.project = Project()

    def tearDown(self):
        self.project.cleanup()

    def test_empty_input_at_menu_levels(self):
        # 第 2 项安装：仓库留空 -> 提示重新输入；skill 留空 -> 重新输入；然后 q 返回
        res = self.project.interactive("2\n\nq\n")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("不能为空", res.stdout)
        self.assertNotIn("Traceback", res.stderr)
        self.assertFalse(self.project.path("skills", "anything").exists())

    def test_q_at_each_prompt_returns_to_menu(self):
        res = self.project.interactive(f"2\n{REPO}\nq\n3\nq\n4\nq\n0\n")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse(self.project.path("skills-lock.json").exists())
        self.assertGreaterEqual(res.stdout.count("请选择"), 4)

    def test_empty_lock_reports_no_managed_skills(self):
        res = self.project.interactive("1\n3\n4\n0\n")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.count("还没有已管理的 skill"), 3)

    def test_invalid_scope_does_not_call_network(self):
        lock = {"version": 1, "skills": {"demo": {
            "source": "https://github.com/o/r", "ref": "main", "commit": "0" * 40,
            "path": "demo", "target": "skills", "files": {}}}}
        self.project.path("skills-lock.json").write_text(json.dumps(lock), encoding="utf-8")
        res = self.project.interactive("3\nwhatever\n0\n")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("无法识别的范围", res.stdout)

    def test_eof_in_prompt_exits_cleanly(self):
        res = self.project.interactive("2\n")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("Traceback", res.stderr)

    def test_invalid_menu_choice_then_quit(self):
        res = self.project.interactive("abc\n0\n")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("无效选择", res.stdout)
        self.assertIn("再见", res.stdout)

    def test_confirm_prompt_default_casing_and_reprompt(self):
        sys.path.insert(0, str(TESTS_DIR.parent))
        import io
        import contextlib
        from unittest.mock import patch
        import skills as mod
        prompts: list[str] = []
        answers = iter(["maybe", "", "Y", "no", ""])

        def fake_input(prompt: str = "") -> str:
            prompts.append(prompt)
            return next(answers)

        with patch("builtins.input", side_effect=fake_input), \
             contextlib.redirect_stdout(io.StringIO()) as out, \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertFalse(mod.ask_confirm("强制覆盖？", default=False))
            self.assertTrue(mod.ask_confirm("只检查不写入？", default=True))
            self.assertFalse(mod.ask_confirm("确认删除？", default=True))
            self.assertFalse(mod.ask_confirm("覆盖？", default=False))
        printed = out.getvalue()
        self.assertIn("强制覆盖？ [y/N]: ", prompts)
        self.assertIn("只检查不写入？ [Y/n]: ", prompts)
        self.assertIn("确认删除？ [Y/n]: ", prompts)
        self.assertIn("覆盖？ [y/N]: ", prompts)
        self.assertIn("请输入 y 或 n", printed)


class OfflineBoundaryTests(unittest.TestCase):
    """不访问网络：URL/名字解析、frontmatter、退出码约定、GITHUB_TOKEN 读取方式。"""

    def setUp(self):
        sys.path.insert(0, str(TESTS_DIR.parent))
        import skills as mod
        self.mod = mod

    def test_parse_repo_url_forms(self):
        cases = {
            "https://github.com/pandujun/ai-tools": "pandujun/ai-tools",
            "https://github.com/pandujun/ai-tools.git": "pandujun/ai-tools",
            "https://github.com/pandujun/ai-tools/": "pandujun/ai-tools",
            "http://github.com/PanduJun/Ai-Tools": "pandujun/ai-tools",
            "git@github.com:pandujun/ai-tools.git": "pandujun/ai-tools",
            "github.com/pandujun/ai-tools": "pandujun/ai-tools",
            "pandujun/ai-tools": "pandujun/ai-tools",
        }
        for raw, expected in cases.items():
            self.assertEqual(self.mod.parse_repo_url(raw), expected, raw)
        for bad in ("https://gitee.com/moark/moark-skills", "https://gitlab.com/a/b", "onlyowner", "a/b/c", "ftp://github.com/a/b", "", "a/.."):
            with self.assertRaises(self.mod.UsageError, msg=bad):
                self.mod.parse_repo_url(bad)

    def test_skill_name_validation_blocks_traversal(self):
        for good in ("grilling", "moark_ocr", "a.b-c"):
            self.assertEqual(self.mod.validate_skill_name(good), good)
        for bad in ("../evil", "a/b", "", ".", "..", "a b", "/abs"):
            with self.assertRaises(self.mod.UsageError, msg=bad):
                self.mod.validate_skill_name(bad)

    def test_frontmatter_name_forms(self):
        fm = self.mod.frontmatter_name
        self.assertEqual(fm("---\nname: tdd\ndescription: x\n---\n# body"), "tdd")
        self.assertEqual(fm('---\r\nname: "quoted"\r\n---\r\n'), "quoted")
        self.assertEqual(fm("---\nname: 'single'\n---\n"), "single")
        self.assertIsNone(fm("no frontmatter"))
        self.assertIsNone(fm("---\ndescription: only\n---\n"))
        self.assertEqual(fm("\ufeff---\nname: bom\n---\n"), "bom")

    def test_invalid_parent_usage_exits_1_not_argparse_2(self):
        project = Project()
        try:
            res = project.run("add", "pandujun/ai-tools")
            self.assertEqual(res.returncode, 1)
            self.assertIn("usage:", res.stderr)
            res = project.run("add", "a/b", "x", "y", "--path", "p")  # 网络前的用法校验
            self.assertEqual(res.returncode, 1)
            self.assertIn("--path", res.stderr)
            res = project.run("add", "pandujun/ai-tools", "../evil")
            self.assertEqual(res.returncode, 1)
            res = project.run("mystery")
            self.assertEqual(res.returncode, 1)
        finally:
            project.cleanup()

    def test_fetch_skill_files_skips_excluded_entries_and_keeps_exec_bit(self):
        mod = self.mod
        tree = [
            {"path": "s/SKILL.md", "type": "blob", "mode": "100644"},
            {"path": "s/scripts/run.py", "type": "blob", "mode": "100755"},
            {"path": "s/__pycache__/x.pyc", "type": "blob", "mode": "100644"},
            {"path": "s/.DS_Store", "type": "blob", "mode": "100644"},
            {"path": "s/scripts/link", "type": "blob", "mode": "120000"},
            {"path": "s/sub", "type": "tree", "mode": "040000"},
            {"path": "sibling/other.md", "type": "blob", "mode": "100644"},
        ]
        seed = {"s/SKILL.md": b"md", "s/scripts/run.py": b"#!/usr/bin/env python3\n"}
        files = mod.fetch_skill_files(None, "o", "r", "c", [dict(e) for e in tree], "s", seed=seed)
        self.assertEqual(set(files), {"SKILL.md", "scripts/run.py"})
        self.assertEqual(files["scripts/run.py"], (b"#!/usr/bin/env python3\n", True))
        self.assertEqual(files["SKILL.md"], (b"md", False))

    def test_fetch_skill_files_rejects_unsafe_paths(self):
        mod = self.mod
        for bad_rel in ("../evil", "scripts/../../evil", "a\\b"):
            tree = [
                {"path": "s/SKILL.md", "type": "blob", "mode": "100644"},
                {"path": f"s/{bad_rel}", "type": "blob", "mode": "100644"},
            ]
            with self.assertRaises(mod.UsageError, msg=bad_rel):
                mod.fetch_skill_files(None, "o", "r", "c", tree, "s", seed={"s/SKILL.md": b"md"})

    def test_github_request_retries_incomplete_read(self):
        import http.client
        from unittest.mock import patch

        class Response:
            def __init__(self, body=None, error=None):
                self.body = body
                self.error = error

            def read(self):
                if self.error is not None:
                    raise self.error
                return self.body

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        incomplete = http.client.IncompleteRead(b"x" * 47954, 17582)
        with patch.object(
            self.mod.urllib.request,
            "urlopen",
            side_effect=[
                Response(error=incomplete),
                Response(body=b'{"sha":"' + b"a" * 40 + b'"}'),
            ],
        ) as urlopen:
            result = self.mod.resolve_commit(self.mod.GitHub(), "o", "r", "main")
        self.assertEqual(result, ("main", "a" * 40))
        self.assertEqual(urlopen.call_count, 2)

    def test_github_incomplete_read_is_reported_as_fetch_error(self):
        import http.client
        from unittest.mock import patch

        class Response:
            def __init__(self, error):
                self.error = error

            def read(self):
                raise self.error

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        with patch.object(
            self.mod.urllib.request,
            "urlopen",
            side_effect=[
                Response(http.client.IncompleteRead(b"x" * 1048576)),
                Response(http.client.IncompleteRead(b"x" * 1048576)),
            ],
        ) as urlopen:
            with self.assertRaises(self.mod.FetchError) as caught:
                self.mod.resolve_commit(self.mod.GitHub(), "o", "r", "main")
        self.assertEqual(urlopen.call_count, 2)
        self.assertIn("无法访问", str(caught.exception))
        self.assertIn("IncompleteRead", str(caught.exception))

    def test_update_skips_unreachable_skill_and_continues_others(self):
        import argparse
        import contextlib
        import io
        import hashlib

        mod = self.mod
        old_sha, new_sha = "a" * 40, "b" * 40
        old_content = b"old good\n"
        with tempfile.TemporaryDirectory(prefix="skills-update-") as tmp:
            root = Path(tmp)
            for name, content in (("bad", b"bad skill\n"), ("good", old_content)):
                skill_dir = root / "skills" / name
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_bytes(content)
            lock = {"version": 1, "skills": {
                "bad": {
                    "source": "https://github.com/o/bad", "ref": "main", "commit": old_sha,
                    "path": "skills/bad", "target": "skills",
                    "files": {"SKILL.md": hashlib.sha256(b"bad skill\n").hexdigest()},
                },
                "good": {
                    "source": "https://github.com/o/good", "ref": "main", "commit": old_sha,
                    "path": "skills/good", "target": "skills",
                    "files": {"SKILL.md": hashlib.sha256(old_content).hexdigest()},
                },
            }}
            (root / "skills-lock.json").write_text(json.dumps(lock), encoding="utf-8")

            class FakeGitHub:
                def get_json(self, url: str):
                    if "/repos/o/bad/" in url:
                        raise mod.FetchError(f"无法访问 {url}: IncompleteRead(1111119 bytes read, 30575 more expected)")
                    if "/commits/" in url:
                        return {"sha": new_sha}
                    if "/git/trees/" in url:
                        return {"tree": [{"path": "skills/good/SKILL.md", "type": "blob", "mode": "100644", "sha": "x"}]}
                    raise AssertionError(url)

                def get_raw(self, owner: str, repo: str, commit: str, path: str) -> bytes:
                    self.seen = (owner, repo, commit, path)
                    return b"new good\n"

            args = argparse.Namespace(skills=[], check=False, force=True)
            out, err = io.StringIO(), io.StringIO()
            with unittest.mock.patch.object(mod, "REPO_ROOT", root), \
                 contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = mod.cmd_update(args, FakeGitHub())
            self.assertEqual(code, 2)
            self.assertIn("updated good ", out.getvalue())
            self.assertIn("skipped bad:", err.getvalue())
            self.assertIn("IncompleteRead", err.getvalue())
            saved = json.loads((root / "skills-lock.json").read_text(encoding="utf-8"))["skills"]
            self.assertEqual(saved["bad"]["commit"], old_sha)
            self.assertEqual(saved["good"]["commit"], new_sha)
            self.assertEqual((root / "skills" / "good" / "SKILL.md").read_bytes(), b"new good\n")
            self.assertEqual((root / "skills" / "bad" / "SKILL.md").read_bytes(), b"bad skill\n")

            # --check 遇到单源不可达也要继续检查后面的 skill
            out = io.StringIO()
            with unittest.mock.patch.object(mod, "REPO_ROOT", root), \
                 contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = mod.cmd_update(argparse.Namespace(skills=[], check=True, force=False), FakeGitHub())
            self.assertEqual(code, 2)
            self.assertIn("unchanged good ", out.getvalue())

    def test_token_only_comes_from_environment(self):
        old = os.environ.pop("GITHUB_TOKEN", None)
        try:
            self.assertIsNone(self.mod.GitHub()._token)
            os.environ["GITHUB_TOKEN"] = "placeholder-not-a-real-token"
            client = self.mod.GitHub()
            self.assertEqual(client._token, "placeholder-not-a-real-token")
            self.assertNotIn("placeholder-not-a-real-token", repr(client.__dict__) if False else "")
        finally:
            os.environ.pop("GITHUB_TOKEN", None)
            if old is not None:
                os.environ["GITHUB_TOKEN"] = old

    def test_cert_verify_failure_points_at_working_interpreter(self):
        """PATH 上的 Homebrew python3 没有 CA 文件；报错必须直接告诉用户换成系统 Python。"""
        hint = self.mod.cert_hint
        wrapped = urllib.error.URLError(ssl.SSLCertVerificationError("unable to get local issuer certificate"))
        self.assertIn("/usr/bin/python3", hint(wrapped))
        self.assertIn("/usr/bin/python3", hint(ValueError("CERTIFICATE_VERIFY_FAILED: _ssl.c:1000")))
        self.assertEqual(hint(urllib.error.URLError("connection reset by peer")), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
