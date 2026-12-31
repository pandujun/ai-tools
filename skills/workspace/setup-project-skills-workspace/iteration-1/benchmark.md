# Skill Benchmark: setup-project-skills

**Skill 版本**: unversioned
**Date**: 2026-12-31
**Evals**: 0, 1, 2（每个配置各 1 次运行）

## Summary

| Metric | With Skill | Old Skill | Delta |
|--------|------------|-----------|-------|
| Pass Rate | 100% | 77% | +0.23 |

## 逐用例

| 用例 | With Skill | Old Skill |
|------|-----------|-----------|
| eval-0 first-run-default-location | 10/10 | 3/10 |
| eval-1 rerun-preserve-existing | 11/11 | 11/11 |
| eval-2 legacy-migrate-custom-path | 8/8 | 8/8 |

## 怎么读这个结果

旧版在首次运行只拿到 3/10：没装 `triage` skill 时跳过 Section B，未生成 `docs/agents/triage-labels.md`；把偏好写到 `.agents/prototype-preferences.md`；`AGENTS.md` 的 Prototype preferences 不是新版期望的指针。

rerun 与 legacy 两个用例中旧版也满分，因为评测 prompt 把用户要改哪一项、迁到哪个路径都写明了，子代理可以直接照做。单次运行下这两组暂时区分不出两版；要拉开差距需要更含糊的 rerun/迁移 prompt。
