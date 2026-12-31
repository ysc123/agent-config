#!/usr/bin/env python3
"""管理本机 Codex 和 Antigravity 的公共规则与 Skill。默认不写入。"""
import argparse
import difflib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / ".sync-state.json"
BACKUPS = ROOT / ".backups"
SKILLS = ("wiki-read", "wiki-daily", "wiki-ingest", "retro", "agent-config")
FILES = tuple(f"{s}/SKILL.md" for s in SKILLS) + ("wiki-ingest/scripts/verify_ingest.py",)
CLIENTS = {
    "codex": (Path.home() / ".codex/AGENTS.md", Path.home() / ".codex/skills"),
    "antigravity": (Path.home() / ".gemini/GEMINI.md", Path.home() / ".gemini/config/skills"),
}
# 只从固定清单解析写入位置。备份中的内容不能指定其他路径。
PATHS = {"state": STATE}
for client, (rules, folder) in CLIENTS.items():
    PATHS[f"rules/{client}"] = rules
    for rel in FILES:
        PATHS[f"{client}/{rel}"] = folder / rel

ID = re.compile(r"[0-9]{8}T[0-9]{6}\.[0-9]{6}Z")


def check_path(path):
    if path.is_symlink() or path.resolve() != path:
        raise ValueError(f"路径含链接，停止操作。{path}")


def read(path):
    """返回 UTF-8 原文和权限。None 表示文件不存在。"""
    check_path(path)
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"需要普通文件。{path}")
    return {"text": path.read_bytes().decode(), "mode": info.st_mode & 0o777}


def digest(item):
    return None if item is None else hashlib.sha256(item["text"].encode()).hexdigest()


def fingerprint(item):
    return None if item is None else [digest(item), item["mode"]]


def json_file(data, mode=0o600):
    return {"text": json.dumps(data, ensure_ascii=False, indent=2) + "\n", "mode": mode}


def write(path, before, after):
    """变更前重新检查目标。新增文件采用排他创建，避免覆盖同时出现的文件。"""
    check_path(path)
    if after is None:
        if read(path) != before:
            raise ValueError(f"文件发生并发改动。{path}")
        path.unlink()
        return
    if not 0 <= after["mode"] <= 0o777:
        raise ValueError("无效文件权限")
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    check_path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        tmp = Path(handle.name)
        try:
            handle.write(after["text"].encode())
            handle.flush()
            os.fchmod(handle.fileno(), after["mode"])
            os.fsync(handle.fileno())
            if read(path) != before:
                raise ValueError(f"文件发生并发改动。{path}")
            if before is None:
                os.link(tmp, path)
            else:
                os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def desired(scope, sources):
    def load(relative):
        path = ROOT / relative
        if path not in sources:
            item = read(path)
            if not item or not item["text"].strip():
                raise ValueError(f"源文件缺失或为空。{path}")
            sources[path] = item
        return sources[path]["text"]

    for client in CLIENTS:
        if scope in ("rules", "all"):
            parts = ["agents/antigravity/scope.md"] if client == "antigravity" else []
            parts.extend([
                "rules/verification.md", "rules/wiki.md", f"agents/{client}/title.md",
                "rules/git.md", "rules/gitlab.md", "rules/engineering.md", "rules/retro.md",
            ])
            header = f"<!-- 全局规则由 {ROOT} 生成。公共内容维护在 rules/，客户端专属内容维护在 agents/{client}/。 -->"
            text = "\n\n".join([header] + [load(p).strip() for p in parts]) + "\n"
            yield f"rules/{client}", text, 0o600
        for rel in FILES:
            if scope in ("all", "skills", rel.split("/")[0]):
                yield f"{client}/{rel}", load("skills/" + rel), 0o755 if rel.endswith(".py") else 0o644


def diff(key, old, new):
    def lines(item):
        return item["text"].splitlines(keepends=True) if item else []
    for line in difflib.unified_diff(lines(old), lines(new), str(PATHS[key]), "目标/" + key):
        print(line.rstrip("\n"))
    if old and new and old["mode"] != new["mode"]:
        print(f"权限 {old['mode']:o} → {new['mode']:o}")


def sections(item):
    blocks = {}
    title = "文件头"
    for line in item["text"].splitlines(keepends=True):
        if line.startswith(("# ", "## ")):
            title = line.lstrip("# ").strip()
        blocks.setdefault(title, []).append(line)
    return blocks


def baseline(item):
    values = json.loads(item["text"]) if item else {}
    if not isinstance(values, dict):
        raise ValueError("同步记录格式异常")
    # 旧版本的 Skill 两端共用一个摘要，展开为按客户端独立维护的记录。
    for rel in FILES:
        if rel in values:
            old = values.pop(rel)
            for client in CLIENTS:
                values.setdefault(f"{client}/{rel}", old)
    return values


def plan(action, scope, sources):
    state = read(STATE)
    base = baseline(state)
    updated = dict(base)
    changes = {}
    conflicts = []
    if state is None and action == "sync":
        raise ValueError("缺少同步记录，请先使用 init 预览首次部署。")
    for key, text, mode in desired(scope, sources):
        old = read(PATHS[key])
        new = {"text": text, "mode": old["mode"] if old else mode}
        known = key in base
        if old == new:
            label = "一致" if base.get(key) == digest(new) else "内容一致，可登记基准"
        elif old is None and (not known or action == "init"):
            label = "待创建"
        elif old is None:
            label = "原文件已被移除，需用 init 明确补装"
            conflicts.append(key)
        elif not known or digest(old) != base[key]:
            label = "独立修改" if known else "已有不同内容，未纳管"
            conflicts.append(key)
        elif action == "init":
            label = "已受管，需用 sync 更新"
            conflicts.append(key)
        else:
            label = "待更新"
        print(f"{key}  {label}")
        updated[key] = digest(new)
        if old != new:
            changes[key] = (old, new)
            if old and key.startswith("rules/"):
                left, right = sections(old), sections(new)
                names = [k for k in sorted(left.keys() | right.keys()) if left.get(k) != right.get(k)]
                print("  差异章节", "、".join(names) or "章节顺序")
            if action != "status":
                diff(key, old, new)
    if conflicts:
        raise ValueError(f"存在 {len(conflicts)} 个阻塞项，不覆盖任何文件。")
    if changes or updated != base or not state:
        changes["state"] = (state, json_file(updated))
    return changes


def records():
    check_path(BACKUPS)
    if not BACKUPS.exists():
        return []
    result = []
    for folder in sorted(BACKUPS.iterdir()):
        if not ID.fullmatch(folder.name):
            continue
        manifest = read(folder / "manifest.json")
        if manifest:
            record = json.loads(manifest["text"])
            if record["id"] != folder.name or not set(record["files"]) <= PATHS.keys():
                raise ValueError(f"备份清单无效。{folder}")
            result.append(record)
    return result


def mark(record, status):
    path = BACKUPS / record["id"] / "manifest.json"
    old = read(path)
    write(path, old, json_file(dict(record, status=status)))
    record["status"] = status


def snapshot(action, changes, target):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    folder = BACKUPS / stamp
    check_path(folder)
    folder.mkdir(mode=0o700, parents=True)
    files = {}
    for key, (before, after) in changes.items():
        files[key] = {"before": fingerprint(before), "after": fingerprint(after)}
        if before is not None:
            write(folder / key, None, {"text": before["text"], "mode": 0o600})
    record = dict(id=stamp, action=action, target=target, files=files, status="pending")
    write(folder / "manifest.json", None, json_file(record))
    print("备份", stamp, flush=True)
    return record


def original(record, key):
    expected = record["files"][key]["before"]
    if expected is None:
        return None
    saved = read(BACKUPS / record["id"] / key)
    if saved is None or digest(saved) != expected[0]:
        raise ValueError(f"备份缺失或内容损坏。{key}")
    return {"text": saved["text"], "mode": expected[1]}


def recover(record, apply):
    """只撤回仍与本批写入结果匹配的文件，保留其他进程的修改。"""
    blocked = []
    for key, entry in reversed(list(record["files"].items())):
        try:
            now = read(PATHS[key])
            if fingerprint(now) == entry["before"]:
                continue
            if fingerprint(now) != entry["after"]:
                raise ValueError("检测到独立改动")
            old = original(record, key)
            print("恢复" if apply else "待恢复", key)
            if apply:
                write(PATHS[key], now, old)
        except (OSError, ValueError) as exc:
            blocked.append(f"{key} {exc}")
    if blocked:
        raise ValueError("以下文件未恢复，保留备份等待处理。\n" + "\n".join(blocked))
    if apply:
        mark(record, "recovered")
        print("已恢复中断前的状态", record["id"])


def execute(action, changes, target, sources):
    for path, old in sources.items():
        if read(path) != old:
            raise ValueError(f"公共源已变化。{path}")
    for key, (before, _) in changes.items():
        if read(PATHS[key]) != before:
            raise ValueError(f"目标已变化。{key}")
    record = snapshot(action, changes, target)
    try:
        for key, (before, after) in changes.items():
            write(PATHS[key], before, after)
        mark(record, "done")
    except (Exception, KeyboardInterrupt) as exc:
        print("写入失败，尝试恢复本批次。", exc)
        recover(record, True)
        raise
    print("已完成", action, "客户端文件数", len(changes.keys() - {"state"}))


def rollback(history, selected):
    completed = [r for r in history if r["status"] == "done"]
    undone = {r["target"] for r in completed if r["action"] == "rollback"}
    candidates = [r for r in completed if r["action"] in ("init", "sync")
                  and r["id"] not in undone and set(r["files"]) - {"state"}]
    record = next((r for r in reversed(candidates)
                   if selected == "latest" or r["id"] == selected), None)
    if not record:
        raise ValueError("没有匹配的可回滚分发批次。请查看 history。")
    # 内容可能在多次分发后变回原值。只允许撤销每个目标文件最近的有效批次。
    for later in reversed(candidates):
        if later is record:
            break
        overlap = (record["files"].keys() & later["files"].keys()) - {"state"}
        if overlap:
            raise ValueError(
                f"取消整批回滚。请先撤销较新的批次 {later['id']}，"
                f"涉及文件 {'、'.join(sorted(overlap))}"
            )
    print("选中批次", record["id"])
    state = read(STATE)
    if not state:
        raise ValueError("同步记录缺失，无法确认当前基准。")
    updated = baseline(state)
    prior = baseline(original(record, "state")) if "state" in record["files"] else {}
    changes = {}
    for key, entry in record["files"].items():
        if key == "state":
            continue
        now = read(PATHS[key])
        if fingerprint(now) != entry["after"] or updated.get(key) != digest(now):
            raise ValueError(f"分发后内容、权限或基准有变化，取消整批回滚。{key}")
        old = original(record, key)
        changes[key] = (now, old)
        if old is None:
            print("将移除该批次创建的文件", PATHS[key])
        else:
            print("将恢复", PATHS[key])
        # 补装前文件可能已删除，但仍有受管记录。按原记录还原，避免普通同步自动重建。
        if key in prior:
            updated[key] = prior[key]
        else:
            updated.pop(key, None)
        diff(key, now, old)
    if updated != baseline(state):
        changes["state"] = (state, json_file(updated))
    return changes, record["id"]


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("command", nargs="?", default="skills",
                        choices=("status", "diff", "sync", "init", "history", "rollback",
                                 "recover", "rules", "skills", "all", *SKILLS))
    parser.add_argument("value", nargs="?", help="范围 all、rules、skills、单个 Skill 名称，或回滚批次 ID")
    parser.add_argument("--apply", action="store_true", help="执行已授权的写入，默认只预览")
    args = parser.parse_args()
    scopes = ("all", "rules", "skills", *SKILLS)
    if args.command in scopes:
        if args.value:
            parser.error("快捷入口不接受第二个范围参数")
        args.command, args.value = "sync", args.command
    if args.command in ("status", "diff", "sync", "init"):
        args.value = args.value or "all"
        if args.value not in scopes:
            parser.error("未知范围")
    elif args.command == "rollback":
        args.value = args.value or "latest"
        if args.value != "latest" and not ID.fullmatch(args.value):
            parser.error("回滚参数必须为 history 中的批次 ID 或 latest")
    elif args.value:
        parser.error("该操作不接受范围参数")
    if args.apply and args.command in ("status", "diff", "history"):
        parser.error("只读命令不接受 --apply")
    return args


def run(args):
    history = records()
    if args.command == "history":
        if not history:
            print("暂无分发记录。")
        for r in reversed(history):
            files = ", ".join(k for k in r["files"] if k != "state")
            print(r["id"], r["action"], r["target"], r["status"], files or "仅登记基准")
        return
    pending = [r for r in history if r["status"] == "pending"]
    if args.command == "recover":
        if pending:
            print("中断批次", pending[-1]["id"])
            recover(pending[-1], args.apply)
        else:
            print("没有需要恢复的批次。")
        return
    if pending:
        print("上次操作中断", pending[-1]["id"])
        if args.command not in ("status", "diff"):
            raise ValueError("请先使用 recover 查看并恢复中断批次。")

    sources = {}
    target = args.value
    if args.command == "rollback":
        changes, target = rollback(history, target)
    else:
        changes = plan(args.command, target, sources)
    if not changes and not pending:
        print("所选内容一致，无需写入。")
    elif not args.apply:
        print("待变更客户端文件数", len(changes.keys() - {"state"}), "本次未写入。")
    else:
        execute(args.command, changes, target, sources)


if __name__ == "__main__":
    args = parse_args()
    try:
        with Path(__file__).open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX if args.apply else fcntl.LOCK_SH)
            run(args)
    except (ValueError, OSError, KeyError, TypeError, RuntimeError) as exc:
        raise SystemExit(f"操作未完成。{exc}")
