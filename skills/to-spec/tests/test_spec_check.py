"""to-spec 的 spec_check.py 可机械验证部分。

LLM 行为断言（是否拒绝未定稿需求、是否落盘前确认路径）无法在本机断言，见 evals/evals.json。
这里只覆盖脚本自身的契约：slug 形态、三件套存在性、status 取值、验收标准可断言化、
TODO(owner) 计数与 CLI 退出码口径。

运行: python3 skills/to-spec/tests/test_spec_check.py
"""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spec_check.py"

PRD = """# PRD：demo-feature

## 目标

TODO(owner): 解决什么问题。

## 非目标

- 不做移动端

## 用户场景

1. 用户提交一份表单，期望收到回执。

## 验收标准

- [ ] 给定 已登录用户，当 提交合法表单，则 返回 201 且回执可见
- [ ] 门禁全绿（`docs/verification.md`）
- [ ] 评测通过（若涉及模型行为，见 `evals/README.md`）

## 关联

- 设计：`./design.md`
- 状态：`./status.md`
"""

STATUS_OK = """# 状态：demo-feature

- 状态：draft
- iteration：1
- 更新：2026-12-18
- 决策：无

## 变更记录

- 2026-12-18：新建（to-spec）
"""


def run(script: Path, args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True, text=True,
    )
    return proc.returncode, proc.stdout, proc.stderr


class TestSpecCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        # spec_check 从脚本位置上推三层找仓库根，这里造出同样的形状
        self.root = Path(self.tmp.name) / "repo"
        scripts_dir = self.root / "skills" / "to-spec" / "scripts"
        scripts_dir.mkdir(parents=True)
        (self.root / "docs" / "specs").mkdir(parents=True)
        # 把脚本复制到临时仓库的同一相对位置，保证 parents[3] 落在临时根上
        self.script = scripts_dir / SCRIPT.name
        shutil.copy(SCRIPT, self.script)

    def write_spec(self, slug: str, prd: str = PRD, status: str = STATUS_OK, design: bool = True) -> Path:
        d = self.root / "docs" / "specs" / slug
        d.mkdir(parents=True)
        (d / "prd.md").write_text(prd, encoding="utf-8")
        (d / "status.md").write_text(status, encoding="utf-8")
        if design:
            (d / "design.md").write_text("# 设计：demo\n", encoding="utf-8")
        return d

    def check(self, *args: str) -> tuple[int, str, str]:
        return run(self.script, list(args))

    # E2 / 全绿
    def test_ok(self):
        self.write_spec("demo-feature")
        code, out, _ = self.check("--all")
        self.assertEqual(code, 0, out)
        self.assertIn("OK", out)

    def test_accepts_single_dir_argument(self):
        self.write_spec("demo-feature")
        code, out, _ = self.check(str(self.root / "docs" / "specs" / "demo-feature"))
        self.assertEqual(code, 0, out)

    # E1 slug 形态
    def test_bad_slug_rejected(self):
        self.write_spec("Demo Feature")
        code, out, _ = self.check("--all")
        self.assertEqual(code, 1)
        self.assertIn("kebab-case", out)

    # E2 缺件
    def test_missing_status_md(self):
        d = self.write_spec("demo-feature")
        (d / "status.md").unlink()
        code, out, _ = self.check("--all")
        self.assertEqual(code, 1)
        self.assertIn("缺 status.md", out)

    def test_design_missing_is_warning_only(self):
        self.write_spec("demo-feature", design=False)
        code, out, _ = self.check("--all")
        self.assertEqual(code, 0, out)
        self.assertIn("[WARN]", out)

    # E3 status 取值
    def test_bad_status_value(self):
        self.write_spec("demo-feature", status=STATUS_OK.replace("状态：draft", "状态：wip"))
        code, out, _ = self.check("--all")
        self.assertEqual(code, 1)
        self.assertIn("状态", out)

    def test_superseded_without_successor_warns(self):
        self.write_spec("demo-feature", status=STATUS_OK.replace("状态：draft", "状态：superseded"))
        code, out, _ = self.check("--all")
        self.assertEqual(code, 0, out)
        self.assertIn("superseded", out)

    def test_superseded_with_decision_id_is_clean(self):
        status = STATUS_OK.replace("状态：draft", "状态：superseded").replace(
            "- 决策：无", "- 决策：D-0007"
        )
        self.write_spec("demo-feature", status=status)
        code, out, _ = self.check("--all")
        self.assertEqual(code, 0, out)
        self.assertNotIn("superseded", out)

    # E4 验收标准可断言化
    def test_acceptance_without_gwt_fails(self):
        prd = PRD.replace(
            "- [ ] 给定 已登录用户，当 提交合法表单，则 返回 201 且回执可见",
            "- [ ] 表单体验友好且高效",
        )
        self.write_spec("demo-feature", prd=prd)
        code, out, _ = self.check("--all")
        self.assertEqual(code, 1)
        self.assertIn("给定", out)

    def test_acceptance_section_missing_fails(self):
        prd = PRD.replace("## 验收标准\n", "## 验收标准（删掉内容）\n")
        prd = prd.replace(
            "- [ ] 给定 已登录用户，当 提交合法表单，则 返回 201 且回执可见\n"
            "- [ ] 门禁全绿（`docs/verification.md`）\n"
            "- [ ] 评测通过（若涉及模型行为，见 `evals/README.md`）\n",
            "",
        )
        self.write_spec("demo-feature", prd=prd)
        code, out, _ = self.check("--all")
        self.assertEqual(code, 1)
        self.assertIn("验收标准", out)

    # E5 非目标留占位
    def test_non_goals_placeholder_fails(self):
        prd = PRD.replace("- 不做移动端", "TODO(owner): 明确不做什么")
        self.write_spec("demo-feature", prd=prd)
        code, out, _ = self.check("--all")
        self.assertEqual(code, 1)
        self.assertIn("非目标", out)

    # W2 TODO 计数
    def test_todo_count_reported(self):
        self.write_spec("demo-feature")
        code, out, _ = self.check("--all")
        self.assertEqual(code, 0, out)
        self.assertIn("TODO(owner)", out)

    def test_no_todo_is_clean(self):
        prd = PRD.replace("TODO(owner): 解决什么问题。", "让审核员一次通过。")
        self.write_spec("demo-feature", prd=prd)
        code, out, _ = self.check("--all")
        self.assertEqual(code, 0, out)
        self.assertNotIn("TODO(owner)", out)

    def test_missing_dir_is_error(self):
        code, out, _ = self.check(str(self.root / "docs" / "specs" / "nope"))
        self.assertEqual(code, 1)
        self.assertIn("目录不存在", out)

    def test_no_args_shows_usage(self):
        code, _, err = self.check()
        self.assertEqual(code, 1)
        self.assertIn("用法", err)

    def test_empty_specs_dir_skips(self):
        code, _, err = self.check("--all")
        self.assertEqual(code, 0, err)
        self.assertIn("无需校验", err)


if __name__ == "__main__":
    unittest.main(verbosity=2)
