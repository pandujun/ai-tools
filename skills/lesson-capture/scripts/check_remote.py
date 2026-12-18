#!/usr/bin/env python3
"""私服环境守卫：私服仓库只拦「AI 触发」的 commit / push，放行人工操作。

用法（作为 git 钩子，或手动调用）：
    python check_remote.py [pre-commit|pre-push]

判别（两层）：
  1. 托管环境：读 `git remote get-url origin`。
     - 域名含 github.com / gitee.com -> 公有托管，一律放行（退出 0）。
     - 其它（内网地址、自建 GitLab/Gitea 等）-> 私服，进入第 2 层。
  2. 操作者：私服上再区分是谁触发的。
     - 环境里存在 AI_ENV_MARKERS 中任一变量 -> AI 触发，阻断（退出 1）。
     - 都不存在 -> 视为人工操作，放行（退出 0），仅提示。

维护：
  - AI 标记走 AI_ENV_MARKERS 列表；换/加 AI 工具时在此追加变量名即可。
  - 当前标记来自 DeepSeek Harness（DSH_*）实测，每次 AI 调用均注入。

退出码：0 放行，1 阻断。
"""

import os
import subprocess
import sys

# 公有托管域名片段；remote 命中任一即放行。
PUBLIC_HOSTS = ("github.com", "gitee.com")

# AI 特征环境变量。命中任一 = 当前 git 由 AI 触发。
# 人在终端 / IDEA 手动操作时这些变量不存在，故不会被误拦。
AI_ENV_MARKERS = (
    "DSH_SESSION_ID",       # DeepSeek Harness 会话
    "DSH_HOME",
    "DSH_INSTALL_DIR",
    "BILLION_CONTEXT_NATIVE",
)


def get_origin_url() -> str:
    """读 origin 远端地址；无 origin 或不在 git 仓库时返回空串。"""
    try:
        out = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            capture_output=True, text=True, check=False,
        )
        return out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def is_public(host_url: str) -> bool:
    """按 remote URL 判断是否公有托管。空 URL 视为私服（fail-closed）。"""
    if not host_url:
        return False
    lowered = host_url.lower()
    return any(host in lowered for host in PUBLIC_HOSTS)


def is_ai() -> bool:
    """环境里是否带 AI 特征标记。"""
    return any(marker in os.environ for marker in AI_ENV_MARKERS)


def main() -> int:
    hook = sys.argv[1] if len(sys.argv) > 1 else "pre-push"
    url = get_origin_url()

    # 第 1 层：公有托管放行。
    if is_public(url):
        return 0

    # 第 2 层：私服，区分操作者。
    if is_ai():
        print("[check_remote] 检测到私服仓库 + AI 触发，已阻断。", file=sys.stderr)
        if url:
            print(f"[check_remote] origin = {url}", file=sys.stderr)
        else:
            print("[check_remote] 未能读取 origin，按私服 fail-closed 处理。", file=sys.stderr)
        if hook == "pre-push":
            print("[check_remote] 私服禁止 AI 推送代码 / 打 tag。", file=sys.stderr)
        else:
            print("[check_remote] 私服禁止 AI 提交代码，改动请留在工作区交人 review。", file=sys.stderr)
        return 1

    # 私服但无 AI 标记 -> 人工操作，放行。
    print("[check_remote] 私服仓库，检测为人工操作，放行（不阻断）。", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
