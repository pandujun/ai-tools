# 私服环境判别

开工前先判断当前环境是否明确（github / gitee）：

1. 执行 `git remote get-url origin`。
2. remote 含 `github.com` → 环境明确（github），按正常流程走。
3. remote 含 `gitee.com` → 环境明确（gitee），按正常流程走。
4. remote 指向内网/非 github·gitee 域名 → **判为私服特征**，走下方「环境不明」分支。

## 环境不明时的二次探查

以下场景 remote 不含 github/gitee 但仍需确认（如 CI 环境、本地测试、fork 后未改 remote）：

1. 查 PR 平台配置文件：
   - `.github/pull_request_template.md` → GitHub 特征
   - `.coding-ci.yml` → CODING 特征
   - `.codeup/` → Codeup 特征
   - `PULL_REQUEST_TEMPLATE.md`（根目录）→ Gitee 或 GitHub
2. 两者结合仍不能确认为 github / gitee → **环境不明**，明确告知用户"已检测到私服特征，本 skill 停止"，等用户确认后再继续。

守卫脚本 `scripts/check_remote.py` 会阻止私服下的 push 操作。
