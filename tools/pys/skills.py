#!/usr/bin/python3
"""从 GitHub 公开仓库复制指定 skill 到本仓库，并把来源记入根目录 skills-lock.json 供后续更新。

直接运行进入终端交互菜单；带子命令按命令行方式执行。

用法示例:
  ./tools/pys/skills.py                                           # 交互菜单
  /usr/bin/python3 tools/pys/skills.py add https://github.com/mattpocock/skills tdd
  /usr/bin/python3 tools/pys/skills.py add git@github.com:owner/repo.git skill-a skill-b --target custom-skills
  /usr/bin/python3 tools/pys/skills.py update [skill ...] [--check] [--force]
  /usr/bin/python3 tools/pys/skills.py list
  /usr/bin/python3 tools/pys/skills.py remove skill [skill ...] [--force]

解释器: shebang 指向 /usr/bin/python3。PATH 上的 Homebrew python3 缺默认 CA 文件，HTTPS 一律
CERTIFICATE_VERIFY_FAILED；非 macOS 用系统自带的 python3。

退出码: 0 成功；1 用法、解析或网络错误；2 冲突或操作被拒绝（本地有未记录的改动、未知 skill 名等）。
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import re
import secrets
import shutil
import ssl
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"
LOCK_NAME = "skills-lock.json"
LOCK_VERSION = 1
DEFAULT_TARGET = "skills"
REPO_ROOT = Path(__file__).resolve().parents[2]
EXCLUDED_NAMES = {".git", "__pycache__", ".DS_Store"}

_OWNER_REPO_PART = re.compile(r"^[A-Za-z0-9_.-]+$")
_FRONTMATTER_NAME = re.compile(r"^name\s*:\s*(.*?)\s*$")


class SyncError(Exception):
    """用法、解析或网络错误，对应退出码 1。"""


class UsageError(SyncError):
    pass


class FetchError(SyncError):
    pass


class StateError(SyncError):
    pass


class Refusal(Exception):
    """操作被拒绝或存在冲突，对应退出码 2。"""

    def __init__(self, lines: list[str]):
        super().__init__("\n".join(lines))
        self.lines = lines


def short(commit: str) -> str:
    return commit[:10]


def cert_hint(exc: BaseException) -> str:
    """证书链缺失时补一句怎么办：Homebrew Python 没有默认 CA 文件，任何 HTTPS 都会这样失败。"""
    reason = getattr(exc, "reason", exc)
    if isinstance(reason, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(reason):
        return (
            "\n  hint: 当前解释器没有可用的 CA 证书链；改用 /usr/bin/python3，"
            "或把 SSL_CERT_FILE 指向一个有效的 PEM"
        )
    return ""


def parse_repo_url(raw: str) -> str:
    """把支持的 GitHub 仓库写法规范成小写 owner/repo。"""
    text = raw.strip()
    if not text:
        raise UsageError("仓库地址为空")
    if re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", text):
        owner, repo = text.split("/")
    elif text.startswith("git@") and ":" in text:
        host, rest = text[4:].split(":", 1)
        if host.lower() != "github.com":
            raise UsageError(f"只支持 GitHub 仓库，收到 {host}")
        parts = [p for p in rest.split("/") if p]
        if len(parts) != 2:
            raise UsageError(f"无法识别的仓库地址: {raw}")
        owner, repo = parts
    elif text.lower().startswith("github.com/"):
        parts = [p for p in text[len("github.com/"):].split("/") if p]
        if len(parts) != 2:
            raise UsageError(f"无法识别的仓库地址: {raw}")
        owner, repo = parts
    elif "://" in text:
        parsed = urllib.parse.urlparse(text)
        if parsed.scheme.lower() not in ("http", "https"):
            raise UsageError(f"不支持的地址协议: {parsed.scheme}")
        host = (parsed.hostname or "").lower()
        if host != "github.com":
            raise UsageError(f"只支持 GitHub 仓库，收到 {host or text}")
        parts = [urllib.parse.unquote(p) for p in parsed.path.split("/") if p]
        if len(parts) != 2:
            raise UsageError(f"无法识别的仓库地址: {raw}")
        owner, repo = parts
    else:
        raise UsageError(f"无法识别的仓库地址: {raw}")
    repo = repo[:-4] if repo.endswith(".git") else repo
    if (
        not _OWNER_REPO_PART.match(owner)
        or not _OWNER_REPO_PART.match(repo)
        or owner in (".", "..")
        or repo in (".", "..")
    ):
        raise UsageError(f"仓库地址格式不正确: {raw}")
    return f"{owner}/{repo}".lower()


def validate_skill_name(name: str) -> str:
    """skill 名会直接用作本地目录名；只放行单个安全路径段。"""
    if not _OWNER_REPO_PART.match(name) or name in (".", ".."):
        raise UsageError(f"skill 名只能包含字母、数字、点、下划线、连字符，且不能是路径: {name!r}")
    return name


def _repo_parts(repo: str) -> tuple[str, str]:
    owner, name = parse_repo_url(repo).split("/")
    return owner, name


class GitHub:
    """只读访问 GitHub 公开 REST API 与 raw 文件；GITHUB_TOKEN 可选，只从环境变量读。"""

    def __init__(self, token: str | None = None):
        self._token = token or os.environ.get("GITHUB_TOKEN") or None

    def _request(self, url: str, accept: str) -> bytes:
        headers = {"User-Agent": "skills-sync", "Accept": accept}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        last_error: Exception | None = None
        for _ in (1, 2):
            req = urllib.request.Request(url, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    return resp.read()
            except urllib.error.HTTPError as exc:
                if 500 <= exc.code < 600:
                    last_error = exc
                    continue
                raise self._http_error(url, exc) from exc
            except (urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError, OSError, ValueError) as exc:
                # urllib 解析不了本地证书链时也可能抛 ValueError；IncompleteRead 等读取中断归为网络错误而非堆栈崩溃
                last_error = exc
        raise FetchError(f"无法访问 {url}: {last_error}{cert_hint(last_error)}")

    @staticmethod
    def _http_error(url: str, exc: urllib.error.HTTPError) -> FetchError:
        try:
            body = exc.read(4096).decode("utf-8", errors="replace")
        except OSError:
            body = ""
        message = ""
        try:
            payload = json.loads(body)
            if isinstance(payload, dict) and isinstance(payload.get("message"), str):
                message = payload["message"].splitlines()[0][:200]
        except ValueError:
            pass
        if exc.code in (403, 429) and exc.headers.get("X-RateLimit-Remaining") == "0":
            return FetchError(
                f"GitHub API 限额已用尽（{url}）；稍后重试，或设置环境变量 GITHUB_TOKEN 提高限额"
            )
        detail = f": {message}" if message else ""
        return FetchError(f"GitHub 请求失败 HTTP {exc.code} {url}{detail}")

    def get_json(self, url: str):
        body = self._request(url, "application/vnd.github+json")
        try:
            return json.loads(body)
        except ValueError as exc:
            raise FetchError(f"GitHub 返回的不是 JSON: {url}") from exc

    def get_raw(self, owner: str, repo: str, commit: str, path: str) -> bytes:
        quoted = "/".join(urllib.parse.quote(seg, safe="") for seg in path.split("/"))
        return self._request(f"{RAW}/{owner}/{repo}/{commit}/{quoted}", "*/*")


def resolve_commit(client: GitHub, owner: str, repo: str, ref: str | None = None) -> tuple[str, str]:
    """把分支、tag 或 commit 解析为完整 commit SHA；ref 为空时跟随默认分支。"""
    if ref is None:
        meta = client.get_json(f"{API}/repos/{owner}/{repo}")
        ref = meta.get("default_branch") if isinstance(meta, dict) else None
        if not ref:
            raise FetchError(f"{owner}/{repo} 没有返回 default_branch")
    quoted = urllib.parse.quote(ref, safe="/")
    data = client.get_json(f"{API}/repos/{owner}/{repo}/commits/{quoted}")
    sha = data.get("sha") if isinstance(data, dict) else None
    if not isinstance(sha, str) or len(sha) != 40:
        raise FetchError(f"无法解析 {owner}/{repo}@{ref} 的 commit")
    return ref, sha


def _tree_entry(raw: dict, prefix: str = "") -> dict:
    mode = str(raw.get("mode", ""))
    if raw.get("type") == "tree":
        kind = "tree"
    elif raw.get("type") == "blob" and mode in ("100644", "100755"):
        kind = "blob"
    else:
        kind = "other"  # 符号链接、submodule 等不复制
    return {"path": prefix + raw.get("path", ""), "type": kind, "mode": mode, "sha": raw.get("sha", "")}


def _walk_tree(client: GitHub, owner: str, repo: str, tree_sha: str, prefix: str) -> list[dict]:
    data = client.get_json(f"{API}/repos/{owner}/{repo}/git/trees/{tree_sha}")
    entries: list[dict] = []
    for raw in data.get("tree", []):
        entry = _tree_entry(raw, prefix)
        if entry["type"] == "tree":
            entries.extend(_walk_tree(client, owner, repo, entry["sha"], entry["path"] + "/"))
        else:
            entries.append(entry)
    return entries


def fetch_tree(client: GitHub, owner: str, repo: str, commit: str) -> list[dict]:
    """取 commit 的完整文件树；recursive 响应被截断时退回逐目录遍历。"""
    data = client.get_json(f"{API}/repos/{owner}/{repo}/git/trees/{commit}?recursive=1")
    if not data.get("truncated"):
        return [_tree_entry(raw) for raw in data.get("tree", [])]
    return _walk_tree(client, owner, repo, commit, "")


def _entry_display(path: str, repo: str) -> str:
    return path or f"<{repo} 根目录>"


def frontmatter_name(text: str) -> str | None:
    """读 SKILL.md 头部 frontmatter 的 name；兼容单双引号包裹。"""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() in ("---", "..."):
            break
        match = _FRONTMATTER_NAME.match(line)
        if match:
            value = match.group(1)
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            return value.strip() or None
    return None


def resolve_skill_path(
    client: GitHub,
    owner: str,
    repo: str,
    commit: str,
    tree: list[dict],
    name: str,
    explicit_path: str | None = None,
) -> tuple[str, bytes]:
    """定位 skill 目录，返回 (仓库内目录, SKILL.md 字节)。同名不唯一或找不到时报错。"""
    blobs = {e["path"] for e in tree if e["type"] == "blob"}
    if explicit_path is not None:
        path = explicit_path.strip("/")
        if path:
            _check_rel_path(path)
        md_path = f"{path}/SKILL.md" if path else "SKILL.md"
        if md_path not in blobs:
            raise UsageError(f"仓库里没有 {md_path}")
        md = client.get_raw(owner, repo, commit, md_path)
        dirname = path.rsplit("/", 1)[-1] if path else repo
        fm = frontmatter_name(md.decode("utf-8", errors="replace"))
        if name not in (dirname, fm):
            raise UsageError(f"--path {explicit_path} 对应的 skill 名是 {fm or dirname}，不是 {name}")
        return path, md

    md_paths = sorted(
        e["path"]
        for e in tree
        if e["type"] == "blob"
        and e.get("mode") in ("100644", "100755")
        and (e["path"] == "SKILL.md" or e["path"].endswith("/SKILL.md"))
        and not _is_excluded(e["path"])
    )
    dirs = [p[: -len("/SKILL.md")] if p.endswith("/SKILL.md") else "" for p in md_paths]
    if not dirs:
        raise UsageError(f"{owner}/{repo} 里没有找到任何包含 SKILL.md 的目录")

    def dirname_of(d: str) -> str:
        return d.rsplit("/", 1)[-1] if d else repo

    # 先按目录名匹配；只有目录名没命中时才读 frontmatter，避免为一次安装下载全仓 SKILL.md
    by_dir = [d for d in dirs if dirname_of(d) == name]
    if len(by_dir) > 1:
        shown = [_entry_display(d, repo) for d in by_dir]
        raise UsageError(f"skill 名 {name} 在仓库里不唯一: {', '.join(shown)}；用 --path 指定目录")
    if len(by_dir) == 1:
        path = by_dir[0]
        md_path = f"{path}/SKILL.md" if path else "SKILL.md"
        return path, client.get_raw(owner, repo, commit, md_path)

    contents: dict[str, bytes] = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(client.get_raw, owner, repo, commit, p): d for p, d in zip(md_paths, dirs)}
        for future, d in futures.items():
            contents[d] = future.result()

    matched = [d for d in dirs if frontmatter_name(contents[d].decode("utf-8", errors="replace")) == name]
    if not matched:
        raise UsageError(f"{owner}/{repo} 里找不到 skill: {name}")
    if len(matched) > 1:
        shown = [_entry_display(d, repo) for d in matched]
        raise UsageError(f"skill 名 {name} 在仓库里不唯一: {', '.join(shown)}；用 --path 指定目录")
    path = matched[0]
    return path, contents[path]


def _check_rel_path(rel: str) -> None:
    parts = rel.split("/")
    if not rel or rel.startswith("/") or "\\" in rel or any(p in ("", ".", "..") for p in parts):
        raise UsageError(f"不受支持的路径: {rel!r}")


def _is_excluded(rel: str) -> bool:
    return any(part in EXCLUDED_NAMES for part in rel.split("/"))


def fetch_skill_files(
    client: GitHub,
    owner: str,
    repo: str,
    commit: str,
    tree: list[dict],
    skill_path: str,
    seed: dict[str, bytes] | None = None,
) -> dict[str, tuple[bytes, bool]]:
    """下载 skill 目录下所有普通文件，返回 {相对路径: (bytes, 是否可执行)}。"""
    prefix = f"{skill_path}/" if skill_path else ""
    seed = seed or {}
    entries = []
    for e in tree:
        if e["type"] != "blob" or e.get("mode") not in ("100644", "100755") or not e["path"].startswith(prefix):
            continue
        rel = e["path"][len(prefix):]
        if not rel or _is_excluded(rel):
            continue
        _check_rel_path(rel)
        entries.append((rel, e["path"], e["mode"] == "100755"))
    files: dict[str, tuple[bytes, bool]] = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {}
        for rel, full, is_exec in entries:
            if full in seed:
                files[rel] = (seed[full], is_exec)
            else:
                futures[pool.submit(client.get_raw, owner, repo, commit, full)] = (rel, is_exec)
        for future, (rel, is_exec) in futures.items():
            files[rel] = (future.result(), is_exec)
    if "SKILL.md" not in files:
        raise FetchError(f"{owner}/{repo}@{short(commit)} 的 {skill_path + '/' if skill_path else ''}SKILL.md 不存在")
    return files


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_lock(root: Path) -> dict:
    path = root / LOCK_NAME
    if not path.exists():
        return {"version": LOCK_VERSION, "skills": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise StateError(f"无法读取 {path}: {exc}") from exc
    if not isinstance(data, dict) or data.get("version") != LOCK_VERSION or not isinstance(data.get("skills"), dict):
        raise StateError(f"{path} 格式不符合当前版本")
    for name, rec in data["skills"].items():
        valid = (
            isinstance(rec, dict)
            and all(isinstance(rec.get(k), str) for k in ("source", "ref", "commit", "path", "target"))
            and isinstance(rec.get("files"), dict)
            and all(isinstance(v, str) for v in rec["files"].values())
        )
        if not valid:
            raise StateError(f"{path} 里 skill {name} 的记录不完整或格式不正确")
    return data


def save_lock(root: Path, lock: dict) -> None:
    path = root / LOCK_NAME
    tmp = path.with_name(f".{LOCK_NAME}.tmp")
    tmp.write_text(json.dumps(lock, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def normalize_target(root: Path, raw_target: str) -> str:
    """--target 相对当前目录解析；落在仓库内记相对路径，否则记绝对路径。"""
    abs_dir = (Path.cwd() / raw_target).resolve()
    try:
        return abs_dir.relative_to(root).as_posix()
    except ValueError:
        return str(abs_dir)


def target_dir(root: Path, stored_target: str, name: str) -> Path:
    base = Path(stored_target)
    if not base.is_absolute():
        base = root / base
    return base / name


def local_changes(dest: Path, locked_files: dict[str, str]) -> list[str]:
    """对比本地目录与锁文件里的哈希记录，返回差异行；空列表表示干净。"""
    if not dest.exists() and not dest.is_symlink():
        return ["missing: directory"]
    if dest.is_symlink() or not dest.is_dir():
        return ["modified: not a directory"]
    changes: list[str] = []
    present: set[str] = set()
    for dirpath, dirnames, filenames in os.walk(dest, followlinks=False):
        base = Path(dirpath)
        for d in list(dirnames):
            if (base / d).is_symlink():
                dirnames.remove(d)
                filenames.append(d)
        for fn in filenames:
            file_path = base / fn
            rel = file_path.relative_to(dest).as_posix()
            present.add(rel)
            expected = locked_files.get(rel)
            if expected is None:
                changes.append(f"added: {rel}")
            elif file_path.is_symlink() or not file_path.is_file() or sha256_file(file_path) != expected:
                changes.append(f"modified: {rel}")
    for rel in locked_files:
        if rel not in present:
            changes.append(f"missing: {rel}")
    return sorted(changes)


def refusal_lines(name: str, dest: Path, changes: list[str], hint: str = "rerun with --force to overwrite") -> list[str]:
    return [f"skipped {name}: local changes in {dest}", *(f"  {c}" for c in changes), f"  {hint}"]


def build_record(source: str, ref: str, commit: str, path: str, target: str, files: dict[str, tuple[bytes, bool]]) -> dict:
    return {
        "source": source,
        "ref": ref,
        "commit": commit,
        "path": path,
        "target": target,
        "files": {rel: sha256_bytes(data) for rel, (data, _) in sorted(files.items())},
    }


def write_skill_dir(dest: Path, files: dict[str, tuple[bytes, bool]]) -> None:
    """先把文件完整写到同级临时目录，再整体替换目标目录，失败时恢复旧目录。"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f".{dest.name}.tmp-", dir=str(dest.parent)))
    backup: Path | None = None
    try:
        for rel, (data, is_exec) in sorted(files.items()):
            target = tmp / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            if is_exec:
                target.chmod(0o755)
        if dest.exists() or dest.is_symlink():
            backup = dest.parent / f".{dest.name}.old-{secrets.token_hex(4)}"
            os.replace(dest, backup)
        os.replace(tmp, dest)
    except BaseException:
        if backup is not None and (backup.exists() or backup.is_symlink()) and not (dest.exists() or dest.is_symlink()):
            os.replace(backup, dest)
            backup = None
        raise
    finally:
        if tmp.exists():
            shutil.rmtree(tmp, ignore_errors=True)
        if backup is not None and (backup.exists() or backup.is_symlink()):
            if backup.is_dir() and not backup.is_symlink():
                shutil.rmtree(backup, ignore_errors=True)
            else:
                backup.unlink(missing_ok=True)


class Resolver:
    """单次命令内按 (仓库, ref) 缓存 commit 解析，按 (仓库, commit) 缓存文件树。"""

    def __init__(self, client: GitHub):
        self.client = client
        self._commits: dict[tuple[str, str, str | None], tuple[str, str]] = {}
        self._trees: dict[tuple[str, str, str], list[dict]] = {}

    def commit(self, owner: str, repo: str, ref: str | None = None) -> tuple[str, str]:
        key = (owner, repo, ref)
        if key not in self._commits:
            self._commits[key] = resolve_commit(self.client, owner, repo, ref)
        return self._commits[key]

    def tree(self, owner: str, repo: str, commit: str) -> list[dict]:
        key = (owner, repo, commit)
        if key not in self._trees:
            self._trees[key] = fetch_tree(self.client, owner, repo, commit)
        return self._trees[key]


def cmd_add(args: argparse.Namespace, client: GitHub) -> int:
    root = REPO_ROOT
    owner, repo = _repo_parts(args.repo)
    source = f"https://github.com/{owner}/{repo}"
    lock = load_lock(root)
    skills: dict = lock["skills"]
    if args.path is not None and len(args.skills) != 1:
        raise UsageError("--path 只能和单个 skill 名一起使用")
    names = list(dict.fromkeys(validate_skill_name(n) for n in args.skills))
    requested_target = normalize_target(root, args.target) if args.target is not None else None
    resolver = Resolver(client)

    conflicts: list[str] = []
    for name in names:
        rec = skills.get(name)
        if rec is not None and rec["source"].lower() != source.lower():
            conflicts.extend([
                f"skipped {name}: already managed from {rec['source']}",
                "  run remove first if you really want to switch source",
            ])
    if conflicts:
        raise Refusal(conflicts)

    plans = []
    for name in names:
        rec = skills.get(name)
        if rec is not None:
            # 同源再 add 等同原地刷新：沿用记录里的 ref 与目标目录
            target_stored = rec["target"]
            ref, commit = resolver.commit(owner, repo, rec["ref"])
        else:
            target_stored = requested_target if requested_target is not None else DEFAULT_TARGET
            ref, commit = resolver.commit(owner, repo, args.ref)
        tree = resolver.tree(owner, repo, commit)
        path, md = resolve_skill_path(client, owner, repo, commit, tree, name, args.path)
        files = fetch_skill_files(client, owner, repo, commit, tree, path, seed={f"{path}/SKILL.md": md})
        dest = target_dir(root, target_stored, name)
        plans.append({
            "name": name, "ref": ref, "commit": commit, "path": path,
            "target": target_stored, "files": files, "dest": dest, "existing": rec,
        })

    conflicts = []
    for plan in plans:
        rec = plan["existing"]
        dest: Path = plan["dest"]
        if rec is not None:
            if (dest.exists() or dest.is_symlink()) and not args.force:
                changes = local_changes(dest, rec["files"])
                if changes:
                    conflicts.extend(refusal_lines(plan["name"], dest, changes))
        elif (dest.exists() or dest.is_symlink()) and not args.force:
            conflicts.extend([
                f"skipped {plan['name']}: target exists and is not managed by skills.py: {dest}",
                "  rerun with --force to overwrite",
            ])
    if conflicts:
        raise Refusal(conflicts)

    for plan in plans:
        name, rec, dest = plan["name"], plan["existing"], plan["dest"]
        needs_write = True
        if rec is not None and dest.exists() and not dest.is_symlink():
            new_files = {rel: sha256_bytes(data) for rel, (data, _) in plan["files"].items()}
            content_changed = rec["commit"] != plan["commit"] or rec["path"] != plan["path"]
            if not content_changed and not local_changes(dest, rec["files"]) and rec["files"] == new_files:
                needs_write = False
        if needs_write:
            write_skill_dir(dest, plan["files"])
        skills[name] = build_record(source, plan["ref"], plan["commit"], plan["path"], plan["target"], plan["files"])
        if rec is None:
            print(f"installed {name} @ {short(plan['commit'])}")
        elif rec["commit"] != plan["commit"] or rec["path"] != plan["path"]:
            print(f"updated {name} {short(rec['commit'])} -> {short(plan['commit'])}")
        elif needs_write:
            print(f"reinstalled {name} @ {short(plan['commit'])}")
        else:
            print(f"unchanged {name} {short(plan['commit'])}")
    save_lock(root, lock)
    return 0


def cmd_update(args: argparse.Namespace, client: GitHub) -> int:
    root = REPO_ROOT
    lock = load_lock(root)
    if args.check and args.force:
        raise UsageError("--check 不写入，不能与 --force 同用")
    skills: dict = lock["skills"]
    if not skills:
        print("No managed skills.")
        return 0
    names = [validate_skill_name(n) for n in args.skills] if args.skills else sorted(skills)
    names = list(dict.fromkeys(names))
    refusals: list[str] = []
    selected: list[str] = []
    for name in names:
        if name not in skills:
            refusals.append(f"skipped {name}: not a managed skill")
        else:
            selected.append(name)

    resolver = Resolver(client)
    changed = False
    for name in selected:
        rec = skills[name]
        owner, repo = parse_repo_url(rec["source"]).split("/")
        old_commit = rec["commit"]
        dest = target_dir(root, rec["target"], name)
        try:
            _, new_commit = resolver.commit(owner, repo, rec["ref"])
        except (FetchError, OSError) as exc:
            refusals.append(f"skipped {name}: {exc}")
            continue
        changes = local_changes(dest, rec["files"]) if (dest.exists() or dest.is_symlink()) else ["missing: directory"]
        if args.check:
            if new_commit != old_commit:
                print(f"update available {name} {short(old_commit)} -> {short(new_commit)}")
            elif changes:
                print(f"needs repair {name} {changes[0]}")
            else:
                print(f"unchanged {name} {short(new_commit)}")
            continue
        if changes and not args.force:
            refusals.extend(refusal_lines(name, dest, changes))
            continue
        if new_commit == old_commit and not changes:
            print(f"unchanged {name} {short(new_commit)}")
            continue
        try:
            tree = resolver.tree(owner, repo, new_commit)
            files = fetch_skill_files(client, owner, repo, new_commit, tree, rec["path"])
            write_skill_dir(dest, files)
        except (FetchError, OSError) as exc:
            refusals.append(f"skipped {name}: {exc}")
            continue
        skills[name] = build_record(rec["source"], rec["ref"], new_commit, rec["path"], rec["target"], files)
        changed = True
        if new_commit == old_commit:
            print(f"restored {name} @ {short(new_commit)}")
        else:
            print(f"updated {name} {short(old_commit)} -> {short(new_commit)}")

    if changed:
        save_lock(root, lock)
    if refusals:
        print("\n".join(refusals), file=sys.stderr)
        return 2
    return 0


def cmd_list(args: argparse.Namespace, client: GitHub) -> int:
    root = REPO_ROOT
    lock = load_lock(root)
    skills: dict = lock["skills"]
    if not skills:
        print("No managed skills.")
        return 0
    for name in sorted(skills):
        rec = skills[name]
        src = rec["source"].removeprefix("https://github.com/")
        dest = target_dir(root, rec["target"], name)
        if not dest.exists() and not dest.is_symlink():
            status = "missing"
        elif local_changes(dest, rec["files"]):
            status = "modified"
        else:
            status = "clean"
        print(f"{name}  {src}  {rec['ref']}  {short(rec['commit'])}  {rec['target']}  {status}")
    return 0


def cmd_remove(args: argparse.Namespace, client: GitHub) -> int:
    root = REPO_ROOT
    lock = load_lock(root)
    skills: dict = lock["skills"]
    refusals: list[str] = []
    removed = False
    for name in dict.fromkeys(validate_skill_name(n) for n in args.skills):
        rec = skills.get(name)
        if rec is None:
            refusals.append(f"skipped {name}: not a managed skill")
            continue
        dest = target_dir(root, rec["target"], name)
        if dest.is_symlink() or dest.is_file():
            changes = ["modified: not a directory"]
        elif dest.is_dir():
            changes = local_changes(dest, rec["files"])
        else:
            changes = []
        if changes and not args.force:
            refusals.extend(refusal_lines(name, dest, changes, "rerun with --force to remove anyway"))
            continue
        if dest.is_symlink() or dest.is_file():
            dest.unlink()
        elif dest.is_dir():
            shutil.rmtree(dest)
        del skills[name]
        removed = True
        print(f"removed {name}")
    if removed:
        save_lock(root, lock)
    if refusals:
        print("\n".join(refusals), file=sys.stderr)
        return 2
    return 0


# ---------------------------------------------------------------------------
# 终端交互模式：编号菜单 + 键盘输入，入口见 main()。
# ---------------------------------------------------------------------------


class ConsoleExit(Exception):
    """用户在交互输入处按下 Ctrl+C / Ctrl+D：会话正常结束，不打印错误。"""


def ask_line(prompt: str) -> str:
    """读一行输入；Ctrl+C / Ctrl+D 作为正常退出信号，不打印堆栈。"""
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        raise ConsoleExit from None


def split_tokens(raw: str) -> list[str]:
    """把「1, 2」「1 2」或「tdd, grilling」拆成 token 列表。"""
    return [t for t in re.split(r"[\s,，、;；]+", raw.strip()) if t]


def is_back(raw: str) -> bool:
    return raw.strip().lower() in ("b", "back", "q", "quit")


def ask_confirm(prompt: str, default: bool = False) -> bool:
    """Y/N 确认：大写字母是默认值，直接回车取默认，非法输入重问。"""
    hint = "[Y/n]" if default else "[y/N]"
    while True:
        raw = ask_line(f"{prompt} {hint}: ").strip().lower()
        if not raw:
            return default
        if raw in ("y", "yes"):
            return True
        if raw in ("n", "no"):
            return False
        print("  请输入 y 或 n。")


def _prompt_required(prompt: str) -> str | None:
    """读取必填输入；输入 q / back 返回 None 表示退回菜单。"""
    while True:
        raw = ask_line(f"{prompt}（q 返回）: ").strip()
        if is_back(raw):
            return None
        if raw:
            return raw
        print("  不能为空，请重新输入。")


def _prompt_optional(prompt: str, default: str = "") -> str | None:
    """读取选填输入；留空取 default，输入 q / back 返回 None 表示退回菜单。"""
    shown = f"{prompt} [默认 {default if default else '留空'}]"
    raw = ask_line(f"{shown}（q 返回）: ").strip()
    if is_back(raw):
        return None
    return raw or default


def _print_status(skills: dict, root: Path) -> None:
    if not skills:
        print("  还没有已管理的 skill。")
        return
    width = max(len(name) for name in skills)
    print(f"  {'名称':<{width}}  {'来源':<28} {'ref':<12} {'commit':<10} 本地状态")
    for name in sorted(skills):
        rec = skills[name]
        src = rec["source"].removeprefix("https://github.com/")
        dest = target_dir(root, rec["target"], name)
        if not dest.exists() and not dest.is_symlink():
            state = "missing"
        else:
            state = "modified" if local_changes(dest, rec["files"]) else "clean"
        print(f"  {name:<{width}}  {src:<28} {rec['ref']:<12} {short(rec['commit']):<10} {state}")


def _interactive_show(client: GitHub) -> None:
    print("\n== 已管理的 skill ==")
    _print_status(load_lock(REPO_ROOT)["skills"], REPO_ROOT)


def _interactive_add(client: GitHub) -> None:
    print("\n== 安装 / 刷新 skill ==")
    print("  每步留空表示使用默认值，输入 q 返回菜单。")
    repo = _prompt_required("GitHub 仓库（owner/repo 或完整地址）")
    if repo is None:
        return
    names_raw = _prompt_required("要安装的 skill 名（空格或逗号分隔，可多个）")
    if names_raw is None:
        return
    names = split_tokens(names_raw)
    ref = _prompt_optional("ref（分支 / tag / commit，留空跟随默认分支）")
    if ref is None:
        return
    target = _prompt_optional("目标目录（相对当前目录，留空用 skills/）")
    if target is None:
        return
    path: str | None = None
    if len(names) == 1:
        raw_path = _prompt_optional("仓库内路径（同名不唯一时才填，留空自动查找）")
        if raw_path is None:
            return
        path = raw_path or None
    args = argparse.Namespace(
        repo=repo, skills=names, ref=ref or None, path=path,
        target=target or DEFAULT_TARGET, force=False,
    )
    try:
        cmd_add(args, client)
    except Refusal as exc:
        for line in exc.lines:
            print(f"  {line}")
        if "rerun with --force to overwrite" not in "\n".join(exc.lines):
            return
        if not ask_confirm("强制覆盖已存在 / 被本地修改的目录？"):
            print("  已取消，未写入。")
            return
        args.force = True
        try:
            cmd_add(args, client)
        except Refusal as exc2:
            for line in exc2.lines:
                print(f"  {line}")
    except SyncError as exc:
        print(f"  error: {exc}")
    except OSError as exc:
        print(f"  error: 文件操作失败: {exc}")


def _interactive_update(client: GitHub) -> None:
    print("\n== 检查 / 更新 skill ==")
    if not load_lock(REPO_ROOT)["skills"]:
        print("  还没有已管理的 skill。")
        return
    scope = _prompt_optional("更新范围：all 全部 / pick 指定名字", default="all")
    if scope is None:
        return
    if scope.lower() in ("pick", "p", "指定", "选"):
        names_raw = _prompt_required("要检查 / 更新的 skill 名（空格或逗号分隔）")
        if names_raw is None:
            return
        names = split_tokens(names_raw)
    elif scope.lower() in ("all", "全部", ""):
        names = []
    else:
        print(f"  error: 无法识别的范围 {scope!r}，请输入 all 或 pick")
        return
    check = ask_confirm("只检查不写入？", default=True)
    force = False
    if not check:
        force = ask_confirm("忽略本地改动并按上游强制覆盖？")
    args = argparse.Namespace(skills=names, check=check, force=force)
    try:
        cmd_update(args, client)
    except SyncError as exc:
        print(f"  error: {exc}")
    except OSError as exc:
        print(f"  error: 文件操作失败: {exc}")


def _interactive_remove(client: GitHub) -> None:
    print("\n== 移除 skill ==")
    skills = load_lock(REPO_ROOT)["skills"]
    if not skills:
        print("  还没有已管理的 skill。")
        return
    _print_status(skills, REPO_ROOT)
    names_raw = _prompt_required("要移除的 skill 名（空格或逗号分隔）")
    if names_raw is None:
        return
    names = split_tokens(names_raw)
    force = ask_confirm("即使本地有改动也删除？")
    if not ask_confirm(f"确认删除 {', '.join(names)} 的目录并清除记录？"):
        print("  已取消。")
        return
    args = argparse.Namespace(skills=names, force=force)
    try:
        cmd_remove(args, client)
    except SyncError as exc:
        print(f"  error: {exc}")
    except OSError as exc:
        print(f"  error: 文件操作失败: {exc}")


_MENU = [
    ("1", "列出已管理的 skill 及本地状态", _interactive_show),
    ("2", "安装 / 刷新 skill（add）", _interactive_add),
    ("3", "检查 / 更新 skill（update）", _interactive_update),
    ("4", "移除 skill（remove）", _interactive_remove),
    ("0", "退出", None),
]


def _print_menu() -> None:
    print("\n---------- skills.py ----------")
    for key, label, _ in _MENU:
        print(f"  {key}. {label}")


def interactive_loop(client: GitHub | None = None) -> int:
    """编号菜单循环：每次操作完成后回到菜单，输入 0 或 EOF 退出。"""
    client = client or GitHub()
    try:
        while True:
            _print_menu()
            raw = ask_line("请选择: ").strip()
            action = next((fn for key, _, fn in _MENU if key == raw), None)
            if raw == "0":
                print("  再见。")
                return 0
            if action is None:
                print(f"  无效选择: {raw!r}，请输入 0-4。")
                continue
            action(client)
    except ConsoleExit:
        return 0


class _Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        # 示例按行排布，默认 HelpFormatter 会把换行折成一段
        kwargs.setdefault("formatter_class", argparse.RawDescriptionHelpFormatter)
        super().__init__(*args, **kwargs)

    def error(self, message: str) -> None:
        # argparse 默认用退出码 2；本脚本约定 2 留给冲突/拒绝，用法错误统一为 1
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="skills.py",
        description="从 GitHub 公开仓库复制指定 skill，并按 skills-lock.json 更新。",
        epilog=(
            "示例:\n"
            "  ./tools/pys/skills.py                                           # 交互菜单\n"
            "  /usr/bin/python3 tools/pys/skills.py add https://github.com/mattpocock/skills tdd\n"
            "  /usr/bin/python3 tools/pys/skills.py update --check\n"
            "\n"
            "解释器: 用 /usr/bin/python3；PATH 上的 Homebrew python3 缺 CA 文件，HTTPS 会\n"
            "CERTIFICATE_VERIFY_FAILED。"
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)

    p_add = sub.add_parser("add", help="安装 skill；已管理的同名 skill 同源时原地刷新")
    p_add.add_argument("repo", help="GitHub 仓库：https://github.com/owner/repo[.git]、git@github.com:owner/repo.git 或 owner/repo")
    p_add.add_argument("skills", nargs="+", metavar="skill", help="要安装的 skill 名（按目录名或 frontmatter name 匹配）")
    p_add.add_argument("--ref", help="分支、tag 或 commit；默认跟随仓库默认分支并记录该分支名")
    p_add.add_argument("--path", help="skill 目录在仓库内的路径；同名不唯一时用来指定（只能配单个 skill）")
    p_add.add_argument("--target", help="复制到哪个目录（相对当前目录）；默认仓库根的 skills/")
    p_add.add_argument("--force", action="store_true", help="覆盖已存在但非本工具管理、或已被本地修改的目录")
    p_add.set_defaults(func=cmd_add)

    p_update = sub.add_parser("update", help="按记录更新 skill；不带名字时更新全部")
    p_update.add_argument("skills", nargs="*", metavar="skill", help="只更新这些 skill；省略则更新全部")
    p_update.add_argument("--check", action="store_true", help="只检查有无更新，不写入")
    p_update.add_argument("--force", action="store_true", help="丢弃本地改动并按上游覆盖")
    p_update.set_defaults(func=cmd_update)

    p_list = sub.add_parser("list", help="列出已管理的 skill 及其本地状态")
    p_list.set_defaults(func=cmd_list)

    p_remove = sub.add_parser("remove", help="移除已管理的 skill 及其目录")
    p_remove.add_argument("skills", nargs="+", metavar="skill", help="要移除的 skill 名")
    p_remove.add_argument("--force", action="store_true", help="即使本地有改动也删除")
    p_remove.set_defaults(func=cmd_remove)
    return parser



def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        return interactive_loop()
    args = build_parser().parse_args(argv)
    client = GitHub()
    try:
        return args.func(args, client)
    except Refusal as exc:
        print("\n".join(exc.lines), file=sys.stderr)
        return 2
    except SyncError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: 文件操作失败: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("error: interrupted", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
