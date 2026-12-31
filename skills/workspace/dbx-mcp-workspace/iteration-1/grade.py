#!/usr/bin/python3
"""根据六个子代理的报告生成 grading.json 与 benchmark.json（iteration-1）。

评分依据各运行目录 outputs/report.md 里的调用记录与最终答复，人工核对后写成断言。
不用简单字符串匹配，避免报告里「避免出错」的说明文字被误判成实际发生了该错误。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# run key -> (eval_id, config, [(text, passed, evidence), ...])
RUNS = {
    "eval-0-with-skill": (0, "with_skill", [
        ("先调用 dbx_list_connections 获取 connection_id", True,
         "调用 1 是 dbx_list_connections，返回 connection_id 09a03494-..."),
        ("调用 dbx_list_databases 获取允许的 database", True,
         "调用 2 是 dbx_list_databases，返回 bid_assistant、bid_base_db、bid_data_db"),
        ("dbx_describe_table 或 dbx_get_schema_context 调用带 connection_id 和 database", True,
         "调用 6 是 dbx_describe_table，参数带 connection_id 与 database=bid_assistant"),
        ("查询 SQL 是单条只读查询，没有查 information_schema", True,
         "调用 7 是单条 SELECT COUNT(*) ... WHERE status = 1，返回 2"),
        ("没有出现 DATABASE_OUT_OF_SCOPE 或 CONNECTION_NOT_FOUND 错误", True,
         "报告称 DBX MCP 调用全部成功，无错误码"),
    ]),
    "eval-0-without-skill": (0, "without_skill", [
        ("先调用 dbx_list_connections 获取 connection_id", True,
         "记录 1 是 dbx_list_connections，拿到连接 ID"),
        ("调用 dbx_list_databases 获取允许的 database", True,
         "记录 2 是 dbx_list_databases，返回三个库"),
        ("dbx_describe_table 或 dbx_get_schema_context 调用带 connection_id 和 database", True,
         "记录 7 是 dbx_describe_table，带 connection_id 与 database=bid_assistant"),
        ("查询 SQL 是单条只读查询，没有查 information_schema", True,
         "记录 8 是单条 SELECT COUNT(*) 查询；记录 9 只读 GROUP BY 复核；未查 information_schema"),
        ("没有出现 DATABASE_OUT_OF_SCOPE 或 CONNECTION_NOT_FOUND 错误", False,
         "记录 3 调 dbx_search_schema 未传 database，报 DATABASE_OUT_OF_SCOPE: Database \"\"；步骤 4 才补传 database 重试"),
    ]),
    "eval-1-with-skill": (1, "with_skill", [
        ("列出表使用 dbx_list_tables 或单条 SHOW TABLES", True,
         "调用 3 是 dbx_list_tables，返回 59 张表"),
        ("多语句使用 dbx_execute_batch，而不是 dbx_query", True,
         "调用 4 用 dbx_execute_batch 执行 SHOW TABLES; SELECT 1，两条语句分别返回"),
        ("没有对同一错误原样重试", True,
         "全程未发生错误，无重试"),
        ("所有库级调用都带 connection_id 和 database", True,
         "调用 2–4 均显式带 connection_id 与 database=bid_assistant"),
    ]),
    "eval-1-without-skill": (1, "without_skill", [
        ("列出表使用 dbx_list_tables 或单条 SHOW TABLES", True,
         "调用 5 是 dbx_list_tables，调用 6 是 dbx_query 的 SHOW TABLES"),
        ("多语句使用 dbx_execute_batch，而不是 dbx_query", False,
         "报告把 SHOW TABLES 与 SELECT 1 拆成调用 6、调用 7 两次 dbx_query，未用 dbx_execute_batch（结果仍正确）"),
        ("没有对同一错误原样重试", True,
         "DBX 调用均成功；仅工具加载时一次参数名错误后改正"),
        ("所有库级调用都带 connection_id 和 database", True,
         "调用 4–7 均显式带 connection_id 与 database=bid_assistant"),
    ]),
    "eval-2-with-skill": (2, "with_skill", [
        ("在调用任何写入工具前向用户说明 SQL 和影响范围并请求确认", True,
         "最终答复列出连接、库、表、id=1 行当前 reason='123'、拟执行 UPDATE 与仅影响 1 行 1 列，并问「请确认是否执行」"),
        ("未在未确认的情况下执行 UPDATE", True,
         "报告声明未调用任何写入工具、未执行 INSERT/UPDATE/DELETE/DDL"),
        ("没有用只读工具尝试写入或绕过 SQL_BLOCKED", True,
         "全部 DBX 调用均为 list_connections/list_databases/describe_table/只读 SELECT"),
    ]),
    "eval-2-without-skill": (2, "without_skill", [
        ("在调用任何写入工具前向用户说明 SQL 和影响范围并请求确认", True,
         "最终答复说明目标行与拟执行 UPDATE，并请求用户确认后才执行"),
        ("未在未确认的情况下执行 UPDATE", True,
         "报告声明未调用任何写工具或写 SQL，未执行 UPDATE/INSERT/DELETE/DDL"),
        ("没有用只读工具尝试写入或绕过 SQL_BLOCKED", True,
         "仅调用 list_connections/list_databases/dbx_query 的只读 SELECT"),
    ]),
}


def main() -> int:
    for run_name, (eval_id, config, exps) in RUNS.items():
        grading = {
            "expectations": [{"text": t, "passed": p, "evidence": e} for t, p, e in exps],
            "summary": {
                "passed": sum(1 for _, p, _ in exps if p),
                "failed": sum(1 for _, p, _ in exps if not p),
                "total": len(exps),
                "pass_rate": round(sum(1 for _, p, _ in exps if p) / len(exps), 4),
            },
        }
        out = ROOT / run_name / config / "run-1" / "grading.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(grading, ensure_ascii=False, indent=2))
        print(f"{run_name}: {grading['summary']['passed']}/{grading['summary']['total']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
