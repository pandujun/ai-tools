# .gitlab/CODEOWNERS —— 需配合 MR Approval Rules 才生效（GitLab CE 只做路由，不强制）
# 只保护契约、评测基线、CI 目录；lessons/ 是台账，不保护。

/contracts/             {{OWNER}}
/evals/baselines/       {{OWNER}}
/.gitlab-ci.yml         {{OWNER}}
