#!/usr/bin/env python3
"""预览或分发公共 Skill 或全局规则，保留客户端独立改动。"""
import argparse
import difflib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / ".sync-state.json"
CLIENTS = {
    "Codex": Path.home() / ".codex/skills",
    "Antigravity": Path.home() / ".gemini/config/skills",
}
SKILLS = ("wiki-read", "wiki-daily", "wiki-ingest", "retro")
FILES = tuple(f"{name}/SKILL.md" for name in SKILLS) + ("wiki-ingest/scripts/verify_ingest.py",)
RULE_TARGETS = {
    "codex": Path.home() / ".codex/AGENTS.md",
    "antigravity": Path.home() / ".gemini/GEMINI.md",
}


def read_file(path):
    if path.resolve() != path or not path.is_file():
        raise SystemExit(f"文件缺失或路径含链接，停止同步。{path}")
    return path.read_bytes()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def replace(path, data, previous):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fchmod(stream.fileno(), stat.S_IMODE(path.stat().st_mode))
            if read_file(path) != previous:
                raise SystemExit(f"执行期间文件已改变，停止同步。{path}")
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def targets(scope, sources):
    def load(relative):
        path = ROOT / relative
        if path not in sources:
            sources[path] = read_file(path)
            if not sources[path].strip():
                raise SystemExit(f"源文件为空，停止同步。{path}")
        return sources[path]

    if scope == "rules":
        for client, dest in RULE_TARGETS.items():
            parts = []
            if client == "antigravity":
                parts.append("agents/antigravity/scope.md")
            parts.extend([
                "rules/verification.md", "rules/wiki.md",
                f"agents/{client}/title.md", "rules/git.md", "rules/gitlab.md",
                "rules/engineering.md", "rules/retro.md",
            ])
            header = f"<!-- 全局规则由 {ROOT} 生成。公共内容维护在 rules/，客户端专属内容维护在 agents/{client}/。 -->"
            sections = [header] + [load(part).decode().strip() for part in parts]
            yield f"rules/{client}", dest, ("\n\n".join(sections) + "\n").encode()
        return

    for rel in FILES:
        if scope and rel.split("/")[0] != scope:
            continue
        data = load(f"skills/{rel}")
        for folder in CLIENTS.values():
            yield rel, folder / rel, data


def sync(args):
    raw = read_file(STATE)
    baseline = json.loads(raw)
    planned = []
    updated = dict(baseline)
    conflicts = []
    sources = {}
    for key, dest, data in targets(args.scope, sources):
        updated[key] = digest(data)
        current = read_file(dest)
        if current == data:
            continue
        if digest(current) != baseline.get(key):
            conflicts.append(str(dest))
        planned.append((dest, current, data))
        print("".join(difflib.unified_diff(
            current.decode().splitlines(True), data.decode().splitlines(True),
            fromfile=str(dest), tofile=f"agent-config/{key}")), end="")
    if conflicts:
        raise SystemExit("以下文件有独立改动，本次未写入。请先人工合并到公共源。\n" + "\n".join(conflicts))
    if not args.apply:
        print(f"预览结束，待更新 {len(planned)} 个客户端文件，未写入。")
        return
    for source, data in sources.items():
        if read_file(source) != data:
            raise SystemExit(f"公共源发生变化，停止同步。{source}")
    for dest, previous, data in planned:
        replace(dest, data, previous)
        print("已更新", dest)
    if updated != baseline:
        replace(STATE, (json.dumps(updated, indent=2) + "\n").encode(), raw)
    print(f"同步完成，已更新 {len(planned)} 个客户端文件。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", nargs="?", choices=(*SKILLS, "rules"),
                        help="默认仅处理四个公共 Skill，指定 rules 时仅处理两端全局规则")
    parser.add_argument("--apply", action="store_true", help="写入客户端，省略时仅预览")
    with Path(__file__).open("rb") as lock:
        args = parser.parse_args()
        fcntl.flock(lock, fcntl.LOCK_EX if args.apply else fcntl.LOCK_SH)
        sync(args)
