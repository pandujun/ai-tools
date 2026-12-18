#!/usr/bin/env python3
"""init-project 的单元 / 集成测试。仅用 unittest，不依赖第三方库。

跑法：python3 -m unittest discover -s skills/custom/init-project/tests -v
"""

from __future__ import annotations

import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(SKILL_DIR, "scripts", "init_project.py")
TEMPLATES = os.path.join(SKILL_DIR, "assets")


def load_module():
    """就地加载被测脚本，用于直接调内部函数（self_check 这类只在写盘流程里跑的）。"""
    spec = importlib.util.spec_from_file_location("init_project_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(*args: str, env: dict | None = None) -> tuple[int, str]:
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    res = subprocess.run(
        [sys.executable, SCRIPT, *args],
        capture_output=True,
        text=True,
        env=full_env,
        timeout=300,
    )
    return res.returncode, res.stdout + res.stderr


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="initproj-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.target = os.path.join(self.tmp, "proj")
        self.home = os.path.join(self.tmp, "dshhome")
        os.makedirs(self.home)
        self.env = {"DSH_HOME": self.home}

    def init(self, *args: str) -> tuple[int, str]:
        return run("--target", self.target, "--name", "demo", *args, env=self.env)

    def path(self, rel: str) -> str:
        return os.path.join(self.target, rel)

    def exists(self, rel: str) -> bool:
        return os.path.isfile(self.path(rel))

    def read(self, rel: str) -> str:
        with open(self.path(rel), encoding="utf-8") as fh:
            return fh.read()

    def backup_stamp(self) -> str:
        root = self.path(".tmp")
        self.assertTrue(os.path.isdir(root), "没有建 .tmp 备份目录")
        stamps = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)))
        self.assertEqual(len(stamps), 1, stamps)
        return stamps[0]


class TestModes(Base):
    def test_dry_run_writes_nothing(self) -> None:
        code, out = self.init("--mode", "standard", "--platform", "github", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("DETECTED platform=github via explicit", out)
        self.assertIn("[DRY-RUN]", out)
        self.assertFalse(os.path.exists(self.target))

    def test_nano_minimal_files(self) -> None:
        code, out = self.init("--mode", "nano", "--platform", "github")
        self.assertEqual(code, 0, out)
        for rel in (
            "AGENTS.md",
            "docs/verification.md",
            "lessons/README.md",
            "scripts/validate_assets.py",
            "scripts/check_ledger_schema.py",
            ".github/workflows/ci.yml",
            ".bootstrap.json",
        ):
            self.assertTrue(self.exists(rel), rel)
        self.assertFalse(self.exists("SECURITY.md"))
        self.assertFalse(self.exists("CODEOWNERS"))
        self.assertFalse(os.path.exists(self.path("evals")))

    def test_minimal_files(self) -> None:
        code, out = self.init("--mode", "minimal", "--platform", "github", "--owner", "@acme/core")
        self.assertEqual(code, 0, out)
        for rel in (
            "CODEOWNERS",
            "docs/PROJECT_STATE.md",
            "docs/DECISIONS.md",
            "docs/platform-limits.md",
            "docs/runbooks/README.md",
        ):
            self.assertTrue(self.exists(rel), rel)
        self.assertFalse(self.exists("SECURITY.md"))

    def test_standard_files(self) -> None:
        code, out = self.init("--mode", "standard", "--platform", "github")
        self.assertEqual(code, 0, out)
        for rel in (
            "SECURITY.md",
            "docs/PROJECT_STATE.log.md",
            "docs/ARCHITECTURE.md",
            "docs/product.md",
            "docs/memory-map.md",
            "docs/skills.md",
            "docs/runbooks/lessons-retro.md",
            "docs/specs/_template/prd.md",
            "docs/specs/_template/design.md",
            "evals/README.md",
            "evals/cases/.gitkeep",
            "evals/graders/.gitkeep",
            "evals/baselines/.gitkeep",
            "evals/results/.gitkeep",
            "scripts/check_contracts.py",
            "scripts/run_eval_smoke.py",
        ):
            self.assertTrue(self.exists(rel), rel)

    def test_rerun_is_idempotent(self) -> None:
        self.assertEqual(self.init("--mode", "minimal", "--platform", "github")[0], 0)
        code, out = self.init("--mode", "minimal", "--platform", "github")
        self.assertEqual(code, 0, out)
        self.assertIn("跳过", out)

    def test_minimal_with_evals_rejected(self) -> None:
        code, out = self.init("--mode", "minimal", "--platform", "github", "--with-evals")
        self.assertEqual(code, 1, out)
        self.assertIn("standard", out)


class TestPlaceholders(Base):
    def test_placeholders_rendered(self) -> None:
        self.assertEqual(
            self.init("--mode", "standard", "--platform", "gitlab", "--owner", "@team/x")[0], 0
        )
        agents = self.read("AGENTS.md")
        self.assertIn("demo", agents)
        self.assertIn("@team/x", agents)
        self.assertIn("gitlab", agents)
        manifest = json.loads(self.read(".bootstrap.json"))
        self.assertEqual(manifest["platform"], "gitlab")
        self.assertEqual(manifest["mode"], "standard")
        self.assertEqual(manifest["ci"], "gitlab-ci")
        self.assertIn("AGENTS.md", manifest["generated_files"])

    def test_no_placeholder_left(self) -> None:
        self.assertEqual(self.init("--mode", "standard", "--platform", "github")[0], 0)
        for root, _dirs, files in os.walk(self.target):
            for name in files:
                if not name.endswith((".md", ".json", ".yml", ".py", ".txt")):
                    continue
                with open(os.path.join(root, name), encoding="utf-8") as fh:
                    self.assertNotIn("{{", fh.read(), name)

    def test_undefined_placeholder_fails(self) -> None:
        sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))
        try:
            import init_project  # noqa: PLC0415
        finally:
            sys.path.pop(0)
        body, missing = init_project.render("{{NOT_DEFINED}}", {"A": "1"})
        self.assertEqual(missing, ["NOT_DEFINED"])
        self.assertIn("{{NOT_DEFINED}}", body)


class TestConflictAndForce(Base):
    def test_conflict_stops(self) -> None:
        self.assertEqual(self.init("--mode", "minimal", "--platform", "github")[0], 0)
        with open(self.path("docs/PROJECT_STATE.md"), "a", encoding="utf-8") as fh:
            fh.write("\n手改\n")
        code, out = self.init("--mode", "minimal", "--platform", "github")
        self.assertEqual(code, 1, out)
        self.assertIn("冲突", out)
        self.assertIn("手改", self.read("docs/PROJECT_STATE.md"))

    def test_force_overwrites(self) -> None:
        self.assertEqual(self.init("--mode", "minimal", "--platform", "github")[0], 0)
        with open(self.path("docs/PROJECT_STATE.md"), "a", encoding="utf-8") as fh:
            fh.write("\n手改\n")
        code, out = self.init("--mode", "minimal", "--platform", "github", "--force")
        self.assertEqual(code, 0, out)
        self.assertIn("OVERWRITE docs/PROJECT_STATE.md", out)
        self.assertNotIn("手改", self.read("docs/PROJECT_STATE.md"))


class TestUpgrade(Base):
    def test_upgrade_adds_only(self) -> None:
        self.assertEqual(self.init("--mode", "nano", "--platform", "github")[0], 0)
        with open(self.path("AGENTS.md"), "a", encoding="utf-8") as fh:
            fh.write("\n手写区\n")
        code, out = self.init("--mode", "standard", "--upgrade")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("SECURITY.md"))
        self.assertIn("手写区", self.read("AGENTS.md"))
        manifest = json.loads(self.read(".bootstrap.json"))
        self.assertEqual(manifest["mode"], "standard")

    def test_upgrade_keeps_mode(self) -> None:
        self.assertEqual(self.init("--mode", "minimal", "--platform", "github")[0], 0)
        code, out = self.init("--upgrade")
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(self.read(".bootstrap.json"))["mode"], "minimal")

    def test_upgrade_rejects_downgrade(self) -> None:
        self.assertEqual(self.init("--mode", "standard", "--platform", "github")[0], 0)
        code, out = self.init("--mode", "nano", "--upgrade")
        self.assertEqual(code, 1, out)
        self.assertIn("不支持降级", out)

    def test_upgrade_requires_manifest(self) -> None:
        code, out = self.init("--upgrade")
        self.assertEqual(code, 1, out)
        self.assertIn(".bootstrap.json", out)

    def test_upgrade_keeps_ci_none(self) -> None:
        """--ci none 是显式选择，--upgrade 不能把它复活成默认 CI。"""
        self.assertEqual(
            self.init("--mode", "minimal", "--platform", "github", "--ci", "none")[0], 0
        )
        self.assertFalse(self.exists(".github/workflows/ci.yml"))
        code, out = self.init("--upgrade")
        self.assertEqual(code, 0, out)
        self.assertFalse(self.exists(".github/workflows/ci.yml"), out)

    def test_upgrade_warns_stale_mode_text(self) -> None:
        """--upgrade 不覆盖已有 AGENTS.md，但档位文字过期必须告警而不是静默留着。"""
        self.assertEqual(self.init("--mode", "nano", "--platform", "github")[0], 0)
        code, out = self.init("--mode", "standard", "--upgrade")
        self.assertEqual(code, 0, out)
        self.assertIn("仍写着旧档位说法", out)
        self.assertIn("CODEOWNERS", out)

    def test_upgrade_does_not_fuse_old_skeleton_entries(self) -> None:
        """旧骨架多出来的文件不属于本档骨架：不进资产地图、不进清单，但也不删。"""
        self.assertEqual(self.init("--mode", "nano", "--platform", "github")[0], 0)
        with open(self.path("docs/redlines.md"), "w", encoding="utf-8") as fh:
            fh.write("# 旧骨架的红线\n")
        manifest = json.loads(self.read(".bootstrap.json"))
        manifest["generated_files"].append("docs/redlines.md")
        with open(self.path(".bootstrap.json"), "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False, indent=2)
        code, out = self.init("--mode", "minimal", "--upgrade")
        self.assertEqual(code, 0, out)
        self.assertNotIn("docs/redlines.md", self.read("AGENTS.md"), out)
        self.assertNotIn(
            "docs/redlines.md",
            json.loads(self.read(".bootstrap.json"))["generated_files"],
            out,
        )
        self.assertTrue(self.exists("docs/redlines.md"), "孤儿文件不该被脚本删掉")
        self.assertIn("不属于本档骨架", out)

    def test_upgrade_survives_deleted_old_skeleton_file(self) -> None:
        """旧清单里的文件已被人删掉时，--upgrade 不能再因此整体回滚。"""
        self.assertEqual(self.init("--mode", "nano", "--platform", "github")[0], 0)
        manifest = json.loads(self.read(".bootstrap.json"))
        manifest["generated_files"].append("docs/calibration.md")
        with open(self.path(".bootstrap.json"), "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False, indent=2)
        code, out = self.init("--mode", "minimal", "--upgrade")
        self.assertEqual(code, 0, out)
        self.assertNotIn("自检失败", out)


class TestAdopt(Base):
    """存量项目接入：冲突文件迁进 .tmp/ 备份，骨架按新档位重建，回填后人工确认删备份。"""

    def seed_foreign_agents(self) -> str:
        """造一个已有自有治理的目录：自有 AGENTS.md + docs/redlines.md，没有骨架。"""
        os.makedirs(self.path("docs"), exist_ok=True)
        body = "# 自有 AGENTS.md\n\n## 红线\n\n自有治理，与骨架无关。\n"
        with open(self.path("AGENTS.md"), "w", encoding="utf-8") as fh:
            fh.write(body)
        with open(self.path("docs/redlines.md"), "w", encoding="utf-8") as fh:
            fh.write("# 红线表（自有）\n")
        return body

    def test_adopt_moves_conflicting_agents_to_backup(self) -> None:
        """原 AGENTS.md 不能丢：迁进 .tmp/<时间戳>/，新骨架顶上。"""
        body = self.seed_foreign_agents()
        code, out = self.init("--mode", "minimal", "--platform", "github", "--adopt")
        self.assertEqual(code, 0, out)
        self.assertNotEqual(self.read("AGENTS.md"), body)
        self.assertIn("迁出", out)
        self.assertEqual(self.read(f".tmp/{self.backup_stamp()}/AGENTS.md"), body)
        # 不属于骨架的旧文件不在迁移范围内，原位不动
        self.assertTrue(self.exists("docs/redlines.md"))

    def test_adopt_moves_conflicting_skeleton_file(self) -> None:
        os.makedirs(self.path("docs"), exist_ok=True)
        with open(self.path("docs/verification.md"), "w", encoding="utf-8") as fh:
            fh.write("# 旧的验证说明\n")
        code, out = self.init("--mode", "minimal", "--platform", "github", "--adopt")
        self.assertEqual(code, 0, out)
        old = self.read(f".tmp/{self.backup_stamp()}/docs/verification.md")
        self.assertIn("旧的验证说明", old)
        self.assertNotIn("旧的验证说明", self.read("docs/verification.md"))

    def test_adopt_rollback_restores_moved_files(self) -> None:
        """自检失败必须把迁出的文件挪回原位。

        迁出的旧文件才是用户的工作区内容；只删本次写入的文件会留下「AGENTS.md 从工作区消失」，
        且备份目录、exclude 条目也得一起撤掉，不能留半成品。
        """
        body = self.seed_foreign_agents()
        module = load_module()
        original = module.self_check
        module.self_check = lambda *a, **k: ["注入的自检失败"]
        try:
            with self.assertRaises(module.Abort) as ctx:
                module.run(
                    [
                        "--target", self.target,
                        "--name", "demo",
                        "--type", "plain",
                        "--mode", "minimal",
                        "--platform", "other",
                        "--gitignore", "none",
                        "--adopt",
                    ]
                )
        finally:
            module.self_check = original
        self.assertEqual(ctx.exception.code, 1)
        self.assertIn("已回滚", str(ctx.exception.message))
        self.assertEqual(self.read("AGENTS.md"), body)
        self.assertFalse(os.path.exists(self.path(".tmp")), "空备份目录未清理")
        self.assertFalse(self.exists("scripts/validate_assets.py"))

    def test_adopt_keeps_whole_skeleton_green(self) -> None:
        """迁移后是完整骨架，校验脚本要能直接跑过（这是选 mv 而不是 KEEP 的理由）。"""
        self.seed_foreign_agents()
        code, out = self.init("--mode", "minimal", "--platform", "github", "--adopt")
        self.assertEqual(code, 0, out)
        for rel in (
            "docs/verification.md",
            "lessons/README.md",
            "scripts/validate_assets.py",
            ".bootstrap.json",
        ):
            self.assertTrue(self.exists(rel), rel)

    def test_adopt_excludes_backup_dir(self) -> None:
        """备份目录不能变成第二真源或误入提交：写进 .git/info/exclude。"""
        self.seed_foreign_agents()
        os.makedirs(self.path(".git/info"), exist_ok=True)
        code, out = self.init("--mode", "nano", "--platform", "github", "--adopt")
        self.assertEqual(code, 0, out)
        self.assertIn(".tmp/", self.read(".git/info/exclude"))

    def test_adopt_next_steps_ask_for_backfill(self) -> None:
        """下一步要人回填旧条目，而不是叫人去填新 AGENTS.md 的 TODO(owner)。"""
        self.seed_foreign_agents()
        code, out = self.init("--mode", "nano", "--platform", "github", "--adopt")
        self.assertEqual(code, 0, out)
        self.assertIn("回填旧条目", out)
        self.assertNotIn("填 AGENTS.md", out)

    def test_adopt_needs_no_manifest(self) -> None:
        """--upgrade 要求 .bootstrap.json；--adopt 不能要求，存量项目本来就没有它。"""
        os.makedirs(self.target, exist_ok=True)
        code, out = self.init("--mode", "nano", "--platform", "github", "--adopt")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("AGENTS.md"))
        self.assertTrue(self.exists(".bootstrap.json"))

    def test_adopt_rejects_force(self) -> None:
        self.seed_foreign_agents()
        code, out = self.init("--mode", "nano", "--platform", "github", "--adopt", "--force")
        self.assertEqual(code, 1, out)
        self.assertIn("互斥", out)

    def test_adopt_rejects_upgrade(self) -> None:
        self.seed_foreign_agents()
        code, out = self.init("--mode", "nano", "--platform", "github", "--adopt", "--upgrade")
        self.assertEqual(code, 1, out)
        self.assertIn("互斥", out)

    def test_adopt_dry_run_writes_nothing(self) -> None:
        body = self.seed_foreign_agents()
        code, out = self.init("--mode", "minimal", "--platform", "github", "--adopt", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("MOVE      AGENTS.md", out)
        self.assertEqual(self.read("AGENTS.md"), body)
        self.assertFalse(self.exists("docs/verification.md"))
        self.assertFalse(self.exists(".tmp"), "--dry-run 不该落盘")

    def test_adopt_warns_when_manifest_present(self) -> None:
        """已有 manifest 说明是本 skill 生成的骨架，只想升级该走 --upgrade。"""
        self.assertEqual(self.init("--mode", "nano", "--platform", "github")[0], 0)
        code, out = self.init("--mode", "nano", "--platform", "github", "--adopt")
        self.assertEqual(code, 0, out)
        self.assertIn("应改用 --upgrade", out)


class TestPrune(Base):
    """--prune 是唯一会从工作区移除文件的路径：必须显式开启，且先备份再移除。"""

    def seed_orphans(self) -> None:
        """造旧骨架清单：一个孤儿盘上还在，一个已被人删掉（两者都不该进新骨架）。"""
        self.assertEqual(self.init("--mode", "nano", "--platform", "github")[0], 0)
        with open(self.path("docs/redlines.md"), "w", encoding="utf-8") as fh:
            fh.write("# 旧骨架的红线\n自有内容\n")
        manifest = json.loads(self.read(".bootstrap.json"))
        manifest["generated_files"] += ["docs/redlines.md", "docs/calibration.md"]
        with open(self.path(".bootstrap.json"), "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False, indent=2)

    def test_prune_moves_orphan_to_backup(self) -> None:
        self.seed_orphans()
        code, out = self.init("--mode", "minimal", "--upgrade", "--prune")
        self.assertEqual(code, 0, out)
        self.assertFalse(self.exists("docs/redlines.md"), "孤儿文件应从工作区移除")
        self.assertIn("自有内容", self.read(f".tmp/{self.backup_stamp()}/docs/redlines.md"))
        self.assertNotIn(
            "docs/redlines.md", json.loads(self.read(".bootstrap.json"))["generated_files"]
        )
        self.assertIn("移除 1 个", out)
        self.assertNotIn("不属于本档骨架", out, "加了 --prune 就不该再喊手工删")

    def test_prune_keeps_backup_out_of_git(self) -> None:
        """备份目录得被 .git/info/exclude 忽略，否则「移除」又变成往库里塞垃圾。"""
        os.makedirs(self.path(".git/info"))
        self.seed_orphans()
        code, out = self.init("--mode", "minimal", "--upgrade", "--prune")
        self.assertEqual(code, 0, out)
        self.assertIn(".tmp/", self.read(".git/info/exclude"))

    def test_prune_dry_run_writes_nothing(self) -> None:
        self.seed_orphans()
        code, out = self.init("--mode", "minimal", "--upgrade", "--prune", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("PRUNE", out)
        self.assertTrue(self.exists("docs/redlines.md"))
        self.assertFalse(os.path.exists(self.path(".tmp")))
        self.assertIn(
            "docs/redlines.md", json.loads(self.read(".bootstrap.json"))["generated_files"]
        )

    def test_prune_requires_upgrade(self) -> None:
        code, out = self.init("--mode", "minimal", "--platform", "github", "--prune")
        self.assertEqual(code, 1, out)
        self.assertIn("只能配合 --upgrade", out)

    def test_prune_rejects_adopt(self) -> None:
        code, out = self.init("--mode", "minimal", "--platform", "github", "--prune", "--adopt")
        self.assertEqual(code, 1, out)
        self.assertIn("互斥", out)

    def test_prune_rollback_restores_orphan(self) -> None:
        """自检失败时，挪进备份的孤儿文件必须挪回原位，备份目录也不能留。"""
        self.seed_orphans()
        module = load_module()
        original = module.self_check
        module.self_check = lambda *a, **k: ["注入的自检失败"]
        try:
            with self.assertRaises(module.Abort) as ctx:
                module.run(
                    [
                        "--target",
                        self.target,
                        "--name",
                        "demo",
                        "--mode",
                        "minimal",
                        "--platform",
                        "github",
                        "--upgrade",
                        "--prune",
                    ]
                )
        finally:
            module.self_check = original
        self.assertIn("已回滚", str(ctx.exception))
        self.assertIn("自有内容", self.read("docs/redlines.md"))
        self.assertFalse(os.path.exists(self.path(".tmp")))


class TestPlatformAndCI(Base):
    def test_github_ci_only(self) -> None:
        self.assertEqual(self.init("--mode", "nano", "--platform", "github")[0], 0)
        self.assertTrue(self.exists(".github/workflows/ci.yml"))
        self.assertFalse(self.exists(".gitlab-ci.yml"))
        self.assertFalse(self.exists(".workflow/ci.yml"))
        self.assertTrue(self.exists("CODEOWNERS") is False)  # nano 无 CODEOWNERS

    def test_gitlab_ci_and_codeowners(self) -> None:
        self.assertEqual(
            self.init(
                "--mode", "minimal", "--platform", "gitlab", "--ci", "gitlab-ci",
                "--owner", "@edy",
            )[0],
            0,
        )
        self.assertTrue(self.exists(".gitlab-ci.yml"))
        self.assertTrue(self.exists(".gitlab/CODEOWNERS"))
        self.assertFalse(self.exists("CODEOWNERS"))
        self.assertFalse(self.exists(".github/workflows/ci.yml"))
        self.assertIn("MR Approval Rules", self.read(".gitlab/CODEOWNERS"))

    def test_missing_owner_skips_codeowners(self) -> None:
        """没有 --owner 时不写 TODO(owner) 进 CODEOWNERS：无效 owner 只会让规则静默失效。"""
        code, out = self.init("--mode", "minimal", "--platform", "github")
        self.assertEqual(code, 0, out)
        self.assertFalse(self.exists("CODEOWNERS"))
        self.assertIn("--owner", out)

    def test_gitee_ci_and_no_codeowners(self) -> None:
        self.assertEqual(
            self.init("--mode", "minimal", "--platform", "gitee", "--ci", "gitee-go")[0], 0
        )
        self.assertTrue(self.exists(".workflow/ci.yml"))
        self.assertFalse(self.exists("CODEOWNERS"))
        self.assertFalse(self.exists(".gitlab/CODEOWNERS"))
        self.assertIn("不跑 CI 级 secret scan", self.read("docs/platform-limits.md"))

    def test_invalid_platform_ci_combo(self) -> None:
        code, out = self.init("--mode", "nano", "--platform", "gitlab", "--ci", "github-actions")
        self.assertEqual(code, 1, out)
        self.assertIn("不允许", out)

    def test_ci_none_with_with_ci_warns(self) -> None:
        code, out = self.init("--mode", "nano", "--platform", "github", "--ci", "none", "--with-ci")
        self.assertEqual(code, 0, out)
        self.assertIn("[WARN]", out)
        self.assertFalse(self.exists(".github/workflows/ci.yml"))


class TestDetection(Base):
    def test_no_signal_exits_2(self) -> None:
        os.makedirs(self.target)
        code, out = self.init("--mode", "nano")
        self.assertEqual(code, 2, out)
        self.assertIn("DETECTED platform=<undetermined> via none", out)
        self.assertIn("--platform", out)

    def test_artifact_detected(self) -> None:
        os.makedirs(self.target)
        with open(self.path(".gitlab-ci.yml"), "w", encoding="utf-8") as fh:
            fh.write("stages: []\n")
        # 已有 CI 产物会与本工具生成的同名文件冲突，属预期；用 --force 验证探测本身
        code, out = self.init("--mode", "nano", "--force")
        self.assertEqual(code, 0, out)
        self.assertIn("DETECTED platform=gitlab via artifact:.gitlab-ci.yml", out)

    def test_manifest_detected_as_gitea(self) -> None:
        os.makedirs(self.target)
        with open(self.path(".bootstrap.json"), "w", encoding="utf-8") as fh:
            json.dump({"platform": "gitea", "mode": "nano", "generated_files": []}, fh)
        code, out = self.init("--mode", "nano", "--force")
        self.assertEqual(code, 0, out)
        self.assertIn("DETECTED platform=gitea via manifest", out)
        self.assertFalse(self.exists("CODEOWNERS"))

    def _git(self, *args: str) -> None:
        subprocess.run(
            ["git", "-C", self.target, *args], check=True, capture_output=True, text=True
        )

    def test_remote_unknown_host_exits_2(self) -> None:
        os.makedirs(self.target)
        self._git("init", "-q")
        self._git("remote", "add", "origin", "git@gitlab.company.cn:team/x.git")
        code, out = self.init("--mode", "nano")
        self.assertEqual(code, 2, out)
        self.assertIn("init-project.hosts.json", out)

    def test_hostmap_resolves(self) -> None:
        os.makedirs(self.target)
        self._git("init", "-q")
        self._git("remote", "add", "origin", "git@gitlab.company.cn:team/x.git")
        with open(os.path.join(self.home, "init-project.hosts.json"), "w", encoding="utf-8") as fh:
            json.dump({"hosts": {"gitlab.company.cn": "gitlab"}}, fh)
        code, out = self.init("--mode", "nano")
        self.assertEqual(code, 0, out)
        self.assertIn("DETECTED platform=gitlab via hostmap", out)

    def test_github_remote(self) -> None:
        os.makedirs(self.target)
        self._git("init", "-q")
        self._git("remote", "add", "origin", "git@github.com:acme/x.git")
        code, out = self.init("--mode", "nano")
        self.assertEqual(code, 0, out)
        self.assertIn("DETECTED platform=github via remote:git@github.com:acme/x.git", out)

    def test_multiple_remotes_without_origin(self) -> None:
        os.makedirs(self.target)
        self._git("init", "-q")
        self._git("remote", "add", "upstream", "git@github.com:acme/x.git")
        self._git("remote", "add", "mirror", "git@gitlab.com:acme/x.git")
        code, out = self.init("--mode", "nano")
        self.assertEqual(code, 2, out)
        self.assertIn("多个 remote", out)

    def test_explicit_flag_overrides_remote_with_warn(self) -> None:
        os.makedirs(self.target)
        self._git("init", "-q")
        self._git("remote", "add", "origin", "git@github.com:acme/x.git")
        code, out = self.init("--mode", "nano", "--platform", "gitee")
        self.assertEqual(code, 0, out)
        self.assertIn("[WARN]", out)
        self.assertIn("DETECTED platform=gitee via explicit", out)
        self.assertTrue(self.exists(".workflow/ci.yml"))


class TestOwnerValidation(Base):
    def test_bad_owner_warns_but_succeeds(self) -> None:
        code, out = self.init("--mode", "nano", "--platform", "github", "--owner", "not-an-owner")
        self.assertEqual(code, 0, out)
        self.assertIn("[WARN]", out)

    def test_email_owner_ok(self) -> None:
        code, out = self.init("--mode", "nano", "--platform", "github", "--owner", "a@b.com")
        self.assertEqual(code, 0, out)
        self.assertNotIn("[WARN]", out)


class TestLedger(Base):
    def setUp(self) -> None:
        super().setUp()
        self.assertEqual(self.init("--mode", "nano", "--platform", "github")[0], 0)
        self.script = self.path("scripts/check_ledger_schema.py")

    def check(self) -> tuple[int, str]:
        res = subprocess.run(
            [sys.executable, self.script], cwd=self.target, capture_output=True, text=True
        )
        return res.returncode, res.stdout + res.stderr

    def write_lesson(self, name: str, body: str) -> None:
        os.makedirs(self.path("lessons"), exist_ok=True)
        with open(os.path.join(self.path("lessons"), name), "w", encoding="utf-8") as fh:
            fh.write(body)

    def test_zero_lessons_ok(self) -> None:
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("尚无 lesson", out)

    def test_bad_status_rejected(self) -> None:
        self.write_lesson(
            "L-0001.md",
            "---\nid: L-0001\ntitle: t\nstatus: bogus\ncreated: 2026-01-01\n"
            "last_seen: 2026-01-01\n---\n正文\n",
        )
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("status", out)

    def test_missing_field_rejected(self) -> None:
        self.write_lesson("L-0002.md", "---\nid: L-0002\ntitle: t\nstatus: judgment\n---\n正文\n")
        code, out = self.check()
        self.assertEqual(code, 1, out)

    def test_judgment_missing_enforced_is_warn(self) -> None:
        self.write_lesson(
            "L-0003.md",
            "---\nid: L-0003\ntitle: t\nstatus: judgment\ncreated: 2026-01-01\n"
            "last_seen: 2026-01-01\nenforced_by: scripts/nope.py\n---\n正文\n",
        )
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("[WARN]", out)

    def test_mechanized_missing_enforced_fails(self) -> None:
        self.write_lesson(
            "L-0004.md",
            "---\nid: L-0004\ntitle: t\nstatus: mechanized\ncreated: 2026-01-01\n"
            "last_seen: 2026-01-01\nenforced_by: scripts/nope.py\n---\n正文\n",
        )
        code, out = self.check()
        self.assertEqual(code, 1, out)


class TestValidateAssets(Base):
    def setUp(self) -> None:
        super().setUp()
        self.assertEqual(
            self.init("--mode", "standard", "--platform", "github", "--with-contracts")[0], 0
        )
        self.script = self.path("scripts/validate_assets.py")

    def check(self) -> tuple[int, str]:
        res = subprocess.run(
            [sys.executable, self.script], cwd=self.target, capture_output=True, text=True
        )
        return res.returncode, res.stdout + res.stderr

    def test_clean_tree_passes(self) -> None:
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def test_missing_asset_map_entry_fails(self) -> None:
        agents = self.read("AGENTS.md").replace("`docs/product.md`", "`docs/other.md`")
        with open(self.path("AGENTS.md"), "w", encoding="utf-8") as fh:
            fh.write(agents)
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("资产地图", out)

    def test_placeholder_residue_fails(self) -> None:
        with open(self.path("docs/product.md"), "a", encoding="utf-8") as fh:
            fh.write("\n{{LEFTOVER}}\n")
        code, out = self.check()
        self.assertEqual(code, 1, out)

    def test_host_repo_placeholders_pass(self) -> None:
        """宿主仓库合法含 {{：模板真源、Actions 表达式、既有文档都不算残留。

        骨架装在本身就是模板的项目里时（skills/custom/init-project 这类），整仓扫
        {{ 会把合法内容判成残留，--adopt 永远过不去。
        """
        foreign = {
            "skills/tpl/AGENTS.md": "# {{PROJECT_NAME}}\n",
            "skills/tpl/ci.yml": "token: ${{ secrets.TOKEN }}\n",
            "MISTAKES.md": "M-011：规则原文引用 `{{SPEC_RULE}}`\n",
        }
        for rel, body in foreign.items():
            os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
            with open(self.path(rel), "w", encoding="utf-8") as fh:
                fh.write(body)
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def test_bad_spec_ref_fails(self) -> None:
        with open(self.path("evals/cases/case-1.json"), "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "id": "case-1",
                    "spec_ref": "docs/specs/does-not-exist",
                    "prompt_ref": None,
                    "input": {},
                    "expect": {},
                },
                fh,
            )
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("spec_ref", out)

    def test_null_spec_ref_ok(self) -> None:
        with open(self.path("evals/cases/case-2.json"), "w", encoding="utf-8") as fh:
            json.dump(
                {"id": "case-2", "spec_ref": None, "prompt_ref": None, "input": {}, "expect": {}},
                fh,
            )
        code, out = self.check()
        self.assertEqual(code, 0, out)


class TestKnowledgeAndCards(Base):
    def test_rag_auto_knowledge(self) -> None:
        code, out = self.init("--mode", "minimal", "--platform", "github", "--type", "rag")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("knowledge/README.md"))

    def test_agent_with_knowledge_rejected(self) -> None:
        code, out = self.init("--mode", "minimal", "--platform", "github", "--with-knowledge")
        self.assertEqual(code, 1, out)
        self.assertIn("AGENT", out)

    def test_hybrid_needs_explicit_knowledge(self) -> None:
        self.assertEqual(
            self.init("--mode", "minimal", "--platform", "github", "--type", "hybrid")[0], 0
        )
        self.assertFalse(self.exists("knowledge/README.md"))

    def test_with_cards(self) -> None:
        self.assertEqual(
            self.init("--mode", "minimal", "--platform", "github", "--with-cards")[0], 0
        )
        self.assertTrue(self.exists("cards/agent-card.yaml"))
        self.assertTrue(self.exists("cards/data-card.md"))

    def test_with_prompts(self) -> None:
        self.assertEqual(
            self.init("--mode", "minimal", "--platform", "github", "--with-prompts")[0], 0
        )
        self.assertTrue(self.exists("prompts/README.md"))
        self.assertTrue(self.exists("prompts/example.prompt.json"))

    def test_with_cards_implies_contracts(self) -> None:
        """card 声明的工具必须在 contracts/ 下有契约，否则 check_contracts 当场红。"""
        code, out = self.init(
            "--mode", "minimal", "--platform", "github", "--with-cards"
        )
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("contracts/example.schema.json"))
        self.assertTrue(self.exists("scripts/check_contracts.py"))
        self.assertIn("隐含 --with-contracts", out)

    def test_agent_card_is_valid_yaml_lite(self) -> None:
        """TODO(owner): ... 这种未加引号的值会让 PyYAML 解析失败，自检必须拦住。"""
        code, out = self.init("--mode", "minimal", "--platform", "github", "--with-cards")
        self.assertEqual(code, 0, out)
        module = load_module()
        ok, why = module.yaml_lite_ok(self.path("cards/agent-card.yaml"))
        self.assertTrue(ok, why)

    def test_plain_type_labels(self) -> None:
        code, out = self.init("--mode", "standard", "--platform", "github", "--type", "plain")
        self.assertEqual(code, 0, out)
        self.assertIn("类型：普通软件项目", self.read("AGENTS.md"))
        self.assertIn("项目类型：普通软件项目", self.read("docs/product.md"))
        self.assertFalse(self.exists("knowledge/README.md"))
        manifest = json.loads(self.read(".bootstrap.json"))
        self.assertEqual(manifest["project_type"], "plain")

    def test_plain_with_knowledge_rejected(self) -> None:
        code, out = self.init(
            "--mode", "minimal", "--platform", "github", "--type", "plain", "--with-knowledge"
        )
        self.assertEqual(code, 1, out)
        self.assertIn("PLAIN", out)


class TestTemplatesPresent(unittest.TestCase):
    def test_all_templates_exist(self) -> None:
        required = [
            "AGENTS.md",
            "CODEOWNERS.github.tpl",
            "CODEOWNERS.gitlab.tpl",
            "SECURITY.md",
            ".bootstrap.json.tpl",
            ".gitignore",
            "docs/verification.md",
            "docs/PROJECT_STATE.md",
            "docs/DECISIONS.md",
            "docs/platform-limits.md",
            "docs/runbooks/README.md",
            "docs/PROJECT_STATE.log.md",
            "docs/ARCHITECTURE.md",
            "docs/product.md",
            "docs/memory-map.md",
            "docs/skills.md",
            "docs/runbooks/lessons-retro.md",
            "docs/security/threat-model.md",
            "docs/specs/_template/prd.md",
            "docs/specs/_template/design.md",
            "lessons/README.md",
            "evals/README.md",
            "contracts/README.md",
            "cards/agent-card.yaml",
            "cards/data-card.md",
            "scripts/validate_assets.py",
            "scripts/check_ledger_schema.py",
            "scripts/check_contracts.py",
            "scripts/run_eval_smoke.py",
            "ci/github-actions.yml",
            "ci/gitlab-ci.yml",
            "ci/gitee-go.yml",
        ]
        for rel in required:
            self.assertTrue(
                os.path.isfile(os.path.join(TEMPLATES, rel)), f"模板缺失：{rel}"
            )


if __name__ == "__main__":
    unittest.main()

class TestGitignore(Base):
    def git_init(self) -> None:
        os.makedirs(self.target, exist_ok=True)
        subprocess.run(
            ["git", "init", "-q", self.target], check=True, capture_output=True, text=True
        )

    def exclude_text(self) -> str:
        return self.read(".git/info/exclude")

    def test_commit_is_default(self) -> None:
        code, out = self.init("--platform", "github", "--mode", "nano")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists(".gitignore"), out)
        body = self.read(".gitignore")
        self.assertIn("init-project 管理块", body)
        self.assertIn("/evals/results/*", body)
        self.assertIn("/knowledge/raw/", body)
        self.assertIn("忽略：commit", out)

    def test_next_steps_git_init_when_not_a_repo(self) -> None:
        """脚本不替用户 git init，所以下一步必须自带 init，否则照抄就 fatal。"""
        code, out = self.init("--platform", "github", "--mode", "nano")
        self.assertEqual(code, 0, out)
        self.assertIn("git init && git add -A", out)

    def test_next_steps_skip_git_init_in_a_repo(self) -> None:
        """已是 git 仓库时别再叫人 init 一遍。"""
        self.git_init()
        code, out = self.init("--platform", "github", "--mode", "nano")
        self.assertEqual(code, 0, out)
        self.assertIn("git add -A", out)
        self.assertNotIn("git init", out)

    def test_ignore_mode_anchors_every_rule(self) -> None:
        self.git_init()
        code, out = self.init("--platform", "github", "--mode", "nano", "--gitignore", "ignore")
        self.assertEqual(code, 0, out)
        self.assertFalse(self.exists(".gitignore"), "ignore 模式不该再写 .gitignore")
        lines = [
            line.strip()
            for line in self.exclude_text().splitlines()
            if line.strip() and not line.startswith("#")
        ]
        self.assertTrue(lines, out)
        for line in lines:
            body = line[1:] if line.startswith("!") else line
            self.assertTrue(body.startswith("/"), f"规则未锚定仓库根：{line}")

    def test_ignore_mode_does_not_swallow_same_named_files(self) -> None:
        self.git_init()
        code, out = self.init("--platform", "github", "--mode", "nano", "--gitignore", "ignore")
        self.assertEqual(code, 0, out)
        nested = self.path("assets/AGENTS.md")
        os.makedirs(os.path.dirname(nested), exist_ok=True)
        with open(nested, "w", encoding="utf-8") as fh:
            fh.write("x\n")
        res = subprocess.run(
            ["git", "-C", self.target, "check-ignore", "-v", "assets/AGENTS.md"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res.returncode, 1, f"同名文件被误伤：{res.stdout}")
        self.assertEqual(res.stdout.strip(), "")

    def test_ignore_mode_requires_git_repo(self) -> None:
        code, out = self.init("--platform", "github", "--mode", "nano", "--gitignore", "ignore")
        self.assertEqual(code, 1, out)
        self.assertIn("不是 git 仓库", out)
        self.assertFalse(self.exists(".gitignore"))

    def test_none_mode_touches_nothing(self) -> None:
        self.git_init()
        code, out = self.init("--platform", "github", "--mode", "nano", "--gitignore", "none")
        self.assertEqual(code, 0, out)
        self.assertFalse(self.exists(".gitignore"))
        self.assertNotIn("/AGENTS.md", self.exclude_text())
        self.assertIn("忽略：none", out)

    def test_commit_merges_existing_gitignore(self) -> None:
        os.makedirs(self.target, exist_ok=True)
        with open(self.path(".gitignore"), "w", encoding="utf-8") as fh:
            fh.write("# 团队规则\nbuild/\n")
        code, out = self.init("--platform", "github", "--mode", "nano", "--gitignore", "commit")
        self.assertEqual(code, 0, out)
        body = self.read(".gitignore")
        self.assertIn("# 团队规则", body)
        self.assertIn("build/", body)
        self.assertIn("init-project 管理块", body)
        code, out = self.init("--platform", "github", "--mode", "nano", "--gitignore", "commit")
        self.assertEqual(code, 0, out)
        again = self.read(".gitignore")
        self.assertEqual(again, body, "重复运行不该改动 .gitignore")
        self.assertEqual(again.count(">>> init-project 管理块"), 1)

    def test_manifest_records_gitignore(self) -> None:
        """.gitignore 只记模式，不算骨架文件：进了 generated_files 就会被 ignore 模式排除掉。"""
        code, out = self.init("--platform", "github", "--mode", "nano", "--gitignore", "commit")
        self.assertEqual(code, 0, out)
        manifest = json.loads(self.read(".bootstrap.json"))
        self.assertEqual(manifest["gitignore"], "commit")
        self.assertNotIn(".gitignore", manifest["generated_files"])
        self.assertIn("init-project 管理块", self.read(".gitignore"))

    def test_upgrade_keeps_previous_gitignore_mode(self) -> None:
        self.git_init()
        code, out = self.init("--platform", "github", "--mode", "nano", "--gitignore", "ignore")
        self.assertEqual(code, 0, out)
        code, out = self.init("--upgrade")
        self.assertEqual(code, 0, out)
        self.assertFalse(self.exists(".gitignore"), out)
        manifest = json.loads(self.read(".bootstrap.json"))
        self.assertEqual(manifest["gitignore"], "ignore")

    def test_commit_mode_warns_when_key_file_already_ignored(self) -> None:
        self.git_init()
        exclude = self.path(".git/info/exclude")
        with open(exclude, "a", encoding="utf-8") as fh:
            fh.write("AGENTS.md\n")
        code, out = self.init("--platform", "github", "--mode", "nano", "--gitignore", "commit")
        self.assertEqual(code, 0, out)
        self.assertIn("已被现有 ignore 规则忽略", out)
        self.assertIn("AGENTS.md", out)

    def test_ignore_mode_never_excludes_gitignore(self) -> None:
        """commit 之后切 ignore：.gitignore 曾被当骨架文件写进 exclude，结果它自己无法入库。"""
        self.git_init()
        code, out = self.init("--platform", "github", "--mode", "nano", "--gitignore", "commit")
        self.assertEqual(code, 0, out)
        code, out = self.init("--gitignore", "ignore", "--upgrade")
        self.assertEqual(code, 0, out)
        self.assertNotIn("/.gitignore", self.exclude_text(), out)
        res = subprocess.run(
            ["git", "-C", self.target, "check-ignore", "-v", ".gitignore"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res.returncode, 1, f".gitignore 仍被忽略：{res.stdout}")

    def test_ignore_mode_heals_stale_gitignore_rule(self) -> None:
        """历史版本留下的 /.gitignore 规则要顺手清掉，否则用户永远提交不上。"""
        self.git_init()
        with open(self.path(".git/info/exclude"), "w", encoding="utf-8") as fh:
            fh.write("/.gitignore\n")
        code, out = self.init("--platform", "github", "--mode", "nano", "--gitignore", "ignore")
        self.assertEqual(code, 0, out)
        self.assertNotIn("/.gitignore", self.exclude_text(), out)
        self.assertIn("历史误写规则已删", out)

    def test_commit_mode_warns_when_gitignore_already_ignored(self) -> None:
        self.git_init()
        with open(self.path(".git/info/exclude"), "a", encoding="utf-8") as fh:
            fh.write("/.gitignore\n")
        code, out = self.init("--platform", "github", "--mode", "nano", "--gitignore", "commit")
        self.assertEqual(code, 0, out)
        self.assertIn(".gitignore 已被现有 ignore 规则忽略", out)

class TestTypeDefaultMode(Base):
    def manifest_mode(self) -> str:
        return json.loads(self.read(".bootstrap.json"))["mode"]

    def test_plain_defaults_to_nano(self) -> None:
        code, out = self.init("--platform", "github", "--type", "plain")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.manifest_mode(), "nano")
        self.assertIn("按 --type plain 取默认档位 nano", out)
        self.assertFalse(self.exists("SECURITY.md"), "nano 不该生成 SECURITY.md")
        self.assertFalse(self.exists("docs/DECISIONS.md"), "nano 不该生成 DECISIONS.md")

    def test_agent_still_defaults_to_minimal(self) -> None:
        code, out = self.init("--platform", "github", "--type", "agent")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.manifest_mode(), "minimal")
        self.assertTrue(self.exists("docs/DECISIONS.md"))
        self.assertFalse(self.exists("SECURITY.md"))

    def test_explicit_mode_overrides_type_default(self) -> None:
        code, out = self.init("--platform", "github", "--type", "plain", "--mode", "standard")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.manifest_mode(), "standard")
        self.assertTrue(self.exists("SECURITY.md"))
        self.assertNotIn("取默认档位", out)

    def test_upgrade_keeps_mode_over_type_default(self) -> None:
        code, out = self.init("--platform", "github", "--type", "plain", "--mode", "minimal")
        self.assertEqual(code, 0, out)
        code, out = self.init("--upgrade")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.manifest_mode(), "minimal")
    def test_type_accepts_uppercase(self) -> None:
        code, out = self.init("--platform", "github", "--type", "PLAIN")
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(self.read(".bootstrap.json"))["project_type"], "plain")
        self.assertIn("类型：PLAIN（普通软件项目）", out)

    def test_type_default_note_in_non_tty(self) -> None:
        code, out = self.init("--platform", "github")
        self.assertEqual(code, 0, out)
        self.assertIn("未传 --type 且非交互环境，按 agent 处理", out)
        self.assertEqual(json.loads(self.read(".bootstrap.json"))["project_type"], "agent")

    def test_mode_accepts_uppercase(self) -> None:
        code, out = self.init("--platform", "github", "--type", "PLAIN", "--mode", "STANDARD")
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(self.read(".bootstrap.json"))["mode"], "standard")
        self.assertTrue(self.exists("SECURITY.md"))
        self.assertNotIn("（--type 默认）", out, "显式传 --mode 不该标注为类型默认")

class TestModeAwareRefs(Base):
    """各档生成物不同：生成物里提到的 docs/ 路径必须真的存在。"""

    DOC_REF = re.compile(r"`(docs/[A-Za-z0-9_./-]+)`")

    def dangling(self) -> list[str]:
        bad = []
        for rel in json.loads(self.read(".bootstrap.json"))["generated_files"]:
            if not rel.endswith(".md"):
                continue
            for ref in sorted(set(self.DOC_REF.findall(self.read(rel)))):
                if not os.path.exists(self.path(ref)):
                    bad.append(f"{rel} → {ref}")
        return bad

    def test_nano_has_no_dangling_doc_refs(self) -> None:
        code, out = self.init("--mode", "nano", "--platform", "github")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.dangling(), [])
        self.assertNotIn("`docs/ARCHITECTURE.md`", self.read("AGENTS.md"))
        self.assertNotIn("`docs/platform-limits.md`", self.read("AGENTS.md"))

    def test_minimal_has_no_dangling_doc_refs(self) -> None:
        code, out = self.init("--mode", "minimal", "--platform", "github")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.dangling(), [])
        # minimal 有 DECISIONS / PROJECT_STATE，但 specs 与 product 是 standard 才有的
        self.assertIn("本档未生成 docs/specs/", self.read("docs/DECISIONS.md"))
        self.assertIn("PR 描述或提交说明", self.read("docs/PROJECT_STATE.md"))

    def test_standard_points_to_arch_and_specs(self) -> None:
        code, out = self.init("--mode", "standard", "--platform", "github")
        self.assertEqual(code, 0, out)
        agents = self.read("AGENTS.md")
        self.assertIn("`docs/ARCHITECTURE.md`", agents)
        self.assertIn("`docs/specs/`", agents)
        self.assertEqual(self.dangling(), [])

    def test_self_check_rejects_dangling_doc_ref(self) -> None:
        code, out = self.init("--mode", "nano", "--platform", "github")
        self.assertEqual(code, 0, out)
        with open(self.path("AGENTS.md"), "a", encoding="utf-8") as fh:
            fh.write("\n- 背景见 `docs/ARCHITECTURE.md`\n")
        module = load_module()
        problems = module.self_check(
            self.target,
            json.loads(self.read(".bootstrap.json"))["generated_files"],
            "nano",
            "github",
            "github-actions",
        )
        self.assertTrue(any("docs/ARCHITECTURE.md" in p for p in problems), problems)

    SCRIPT_REF = re.compile(r"python3? (scripts/[A-Za-z0-9_./-]+\.py)")

    def missing_scripts(self) -> list[str]:
        bad = []
        for rel in json.loads(self.read(".bootstrap.json"))["generated_files"]:
            if not rel.endswith((".md", ".yml", ".yaml")):
                continue
            for ref in sorted(set(self.SCRIPT_REF.findall(self.read(rel)))):
                if not os.path.isfile(self.path(ref)):
                    bad.append(f"{rel} → {ref}")
        return bad

    def test_nano_ci_only_runs_generated_scripts(self) -> None:
        code, out = self.init("--mode", "nano", "--platform", "github")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.missing_scripts(), [])
        ci = self.read(".github/workflows/ci.yml")
        self.assertIn("scripts/validate_assets.py", ci)
        self.assertNotIn("check_contracts", ci)
        self.assertNotIn("run_eval_smoke", ci)

    def test_minimal_with_contracts_adds_gate(self) -> None:
        code, out = self.init(
            "--mode", "minimal", "--platform", "github", "--with-contracts"
        )
        self.assertEqual(code, 0, out)
        self.assertEqual(self.missing_scripts(), [])
        self.assertIn("scripts/check_contracts.py", self.read(".github/workflows/ci.yml"))

    def test_standard_ci_runs_all_gates(self) -> None:
        code, out = self.init("--mode", "standard", "--platform", "github")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.missing_scripts(), [])
        ci = self.read(".github/workflows/ci.yml")
        self.assertIn("scripts/check_contracts.py", ci)
        self.assertIn("scripts/run_eval_smoke.py", ci)
