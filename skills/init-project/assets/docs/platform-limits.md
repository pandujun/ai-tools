# 平台强制力差异

本文件说明“哪些约束真会被平台拦住、哪些只是约定”。所有平台都生成这一份，内容按 platform={{PLATFORM}} 定制。

## 当前平台

- platform：{{PLATFORM}}
- CI：{{CI_TYPE}}
- CODEOWNERS：{{CODEOWNERS_STATE}}

## CODEOWNERS 是否强制

- **GitHub**：`CODEOWNERS` 只是声明。必须在分支保护里勾选 *Require review from Code Owners*，否则不拦人。文件放仓库根或 `.github/` 下，本仓库用根目录。
- **GitLab CE**：`.gitlab/CODEOWNERS` 只做“路由到 owner”，**不强制**审批。要强制必须配 MR Approval Rules（Premium 及以上）。本仓库的 `.gitlab/CODEOWNERS` 文件头已注明这一点。
- **Gitee / Gitea / 其他**：没有 CODEOWNERS 等价机制。审批只能靠分支保护的“最少审批人数 + 指定人”人工配置，且平台不校验路径粒度。本仓库不生成 CODEOWNERS，避免造成“看起来有审批”的错觉。

## CI 强制力

- **GitHub Actions / Gitea Actions**：同一条路径 `.github/workflows/ci.yml`。Gitea 需在仓库设置里启用 Actions 并配 runner，否则工作流不会跑。
- **GitLab CI**：`.gitlab-ci.yml`；需要 runner 在线，否则 job 挂起。
- **Gitee Go**：`.workflow/ci.yml`；语法以 Gitee 官方文档为准，本仓库只调用 `python scripts/*.py`，不写平台专有条件化。
- **CI 里没有的东西不会自动失败**：脚本在目录不存在时 SKIP 返回 0（例如没有 `contracts/` 时 `check_contracts.py` 直接通过）。SKIP 不等于检查通过，需要人判断。

## secret scan 覆盖

- GitHub：CI 内跑 gitleaks（docker CLI）。
- GitLab：单独的 `secret-scan` job，gitleaks 镜像。
- Gitee：**不跑 CI 级 secret scan**。本地提交前用 `docs/verification.md` 里的命令自查。
- 其他平台：无 CI，全靠本地。

## 人工兜底

- 合并前人工确认：门禁是否真的跑了（不是 SKIP）、CODEOWNERS 是否真的生效、有没有新凭据进仓库。
- 平台配置（分支保护、审批规则、runner）不在仓库里，属于管理员侧配置，变更需记录到 `docs/DECISIONS.md`。

## 附录：变更记录

- {{DATE}}：初始化平台差异说明（platform={{PLATFORM}}）
