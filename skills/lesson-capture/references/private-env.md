# 私服环境判别

开工前先识别当前代码托管平台。**能确认平台就走正常流程，不因私服一律停止；只有确认不了平台时才询问用户。**

1. 执行 `git remote get-url origin`。
2. remote 含 `github.com` → 平台明确（GitHub），按正常流程走。
3. remote 含 `gitee.com` → 平台明确（Gitee），按正常流程走。
4. remote 指向内网/非 github·gitee 域名，或没有 remote（如 CI 环境、本地测试、fork 后未改 remote）→ 进入下方「平台探查」，结合仓库内的平台特征确认。

## 平台探查

在仓库内查以下特征，命中即确认对应平台：

| 特征 | 平台 |
|---|---|
| `.github/`、`.github/pull_request_template.md` | GitHub |
| `PULL_REQUEST_TEMPLATE.md`（根目录） | Gitee 或 GitHub |
| `.gitlab-ci.yml`、`.gitlab/` | GitLab（含企业内网 GitLab） |
| `Jenkinsfile` | Jenkins 流水线（平台由 remote 或流水线配置确认） |
| `.codeup/` | 阿里云 Codeup |
| `.coding-ci.yml` | CODING |
| remote 或 `.git/config` 指向企业内网 GitLab / Gitea 域名 | 企业内网 GitLab / Gitea |

判定顺序：先看 remote，再看仓库特征；remote 与特征能互相印证时直接采用。

## 确认不了平台时

remote 与仓库特征都指向不了任何已知平台（无 remote、无平台配置文件、内网域名无法判断）→ **环境不明**：

1. 说明已检查的 remote 与仓库特征。
2. 问用户当前代码托管平台（GitLab / Gitea / Jenkins / Codeup / CODING / 其他）。
3. 用户确认后按正常流程走；用户未回复前先做与平台无关的工作（如读 `MISTAKES.md`、定位项目根），不阻塞在平台判断上。

## 安全红线

无论平台是否确认，都不自动 `git commit`、`git push`、`git push --tags`；改动留在工作区由人 review 后提交，仅当用户明确要求时才执行。
