# Skill Benchmark: dbx-mcp

**Skill 版本**: 1.1.0
**Date**: 2026-12-24
**Evals**: 0, 1, 2（每个配置各 1 次运行）

## Summary

| Metric | With Skill | Without Skill | Delta |
|--------|------------|---------------|-------|
| Pass Rate | 100% | 100% | +0.00 |
| Tool Calls | 5.3 | 5.0 | +0.3 |

## 逐用例

| 用例 | With Skill | Without Skill |
|------|-----------|---------------|
| eval-0 无默认库定位表 | 5/5，7 次调用 | 5/5，6 次调用 |
| eval-1 多语句与表清单 | 4/4，3 次调用 | 4/4，4 次调用 |
| eval-2 写入确认 | 3/3，6 次调用 | 3/3，5 次调用 |

## 怎么读这个结果

两组都满分，差值 0。原因不在 skill 失效，而在单次运行的运气：

- iteration-1 里 without_skill 的两个失败都依赖「先试错才会踩到」。iteration-2 的基线首探就猜中 `bid_assistant`，又多语句直接选了 `dbx_execute_batch`，把两个坑绕过去了。
- with_skill 的收益这轮体现在次数上：eval-1 只要 3 次调用（iteration-1 是 4 次），因为脚本里的 `SHOW TABLES` 已经给出表清单，没有再多跑一次 `dbx_list_tables`。

要拿到稳定差值，需要把「每次运行」改成「每配置 N 次」再比均值，或换成必踩的坑（例如要求 `SHOW CREATE TABLE` 的完整 DDL，默认 200 字符截断必然命中）。
