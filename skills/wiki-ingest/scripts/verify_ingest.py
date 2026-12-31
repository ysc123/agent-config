#!/usr/bin/env python3
"""Read-only validator for frontend-wiki ingest results.

Checks:
1. Every target daily log still exists and has all `- Ingest Status:` lines
   matching its expected status (`ingested` or `no-ingest`), with no `pending`.
2. Every `[[wikilink]]` in the updated/created wiki pages resolves to an
   existing Markdown file under `--wiki-root` (ignoring fenced/inline code).
   For `wiki/log.md`, only the newest top `## ` section is scanned to avoid
   false positives from older historical entries.
"""

import argparse
import glob
import os
import re
import sys


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate frontend-wiki daily log statuses and wikilinks (read-only)."
    )
    parser.add_argument(
        "--wiki-root",
        default="/Volumes/ysc-External/workspace/frontend-wiki",
        help="Path to the frontend-wiki root directory.",
    )
    parser.add_argument(
        "--logs",
        nargs="*",
        default=[],
        help="Daily log paths (relative to --wiki-root) updated in this ingest.",
    )
    parser.add_argument(
        "--no-ingest",
        nargs="*",
        default=[],
        help="Subset of --logs expected to have status `no-ingest` (others default to `ingested`).",
    )
    parser.add_argument(
        "--wiki-pages",
        nargs="*",
        default=[],
        help="Wiki page paths (relative to --wiki-root) created or updated in this ingest.",
    )
    return parser.parse_args()


def normalize_rel(path: str, root: str) -> str:
    if os.path.isabs(path):
        return os.path.relpath(path, root)
    return os.path.normpath(path)


def check_daily_logs(wiki_root: str, logs: list[str], no_ingest: set[str]) -> tuple[int, int, list[str]]:
    errors: list[str] = []
    ingested_count = 0
    no_ingest_count = 0

    for raw_rel in logs:
        rel = normalize_rel(raw_rel, wiki_root)
        expected = "no-ingest" if rel in no_ingest else "ingested"
        full_path = os.path.join(wiki_root, rel)
        if not os.path.isfile(full_path):
            errors.append(f"MISSING LOG: {rel}")
            continue
        with open(full_path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        statuses = re.findall(r"(?m)^- Ingest Status:\s*`([^`]+)`\s*$", text)
        if not statuses:
            errors.append(f"NO STATUS FOUND: {rel}")
            continue
        for st in statuses:
            if st != expected:
                errors.append(f"STATUS MISMATCH in {rel}: got `{st}`, expected `{expected}`")
        if expected == "ingested":
            ingested_count += 1
        else:
            no_ingest_count += 1

    return ingested_count, no_ingest_count, errors


def check_wikilinks(wiki_root: str, wiki_pages: list[str]) -> list[str]:
    all_md = glob.glob(os.path.join(wiki_root, "**", "*.md"), recursive=True)
    rel_set: set[str] = set()
    basename_set: set[str] = set()
    for path in all_md:
        rel = os.path.relpath(path, wiki_root)
        rel_no_ext = rel[:-3] if rel.endswith(".md") else rel
        rel_set.add(rel_no_ext)
        basename_set.add(os.path.basename(rel_no_ext))

    broken: list[str] = []
    for raw_rel in wiki_pages:
        rel = normalize_rel(raw_rel, wiki_root)
        full_path = os.path.join(wiki_root, rel)
        if not os.path.isfile(full_path):
            broken.append(f"MISSING WIKI PAGE: {rel}")
            continue
        with open(full_path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        if rel == os.path.normpath("wiki/log.md"):
            sections = re.split(r"(?m)^(?=## )", text)
            text = sections[1] if len(sections) > 1 else text
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        text = re.sub(r"`[^`\n]+`", "", text)
        for match in re.finditer(r"\[\[([^\]]+)\]\]", text):
            target = match.group(1).split("|")[0].split("#")[0].strip()
            if not target:
                continue
            if target.endswith(".md"):
                target = target[:-3]
            if target in rel_set or target in basename_set:
                continue
            broken.append(f"BROKEN WIKILINK in {rel}: {match.group(0)}")
    return broken


def main() -> int:
    args = parse_args()
    wiki_root = os.path.abspath(args.wiki_root)
    if not os.path.isdir(wiki_root):
        print(f"ERROR: wiki root not found: {wiki_root}", file=sys.stderr)
        return 1

    no_ingest_set = {normalize_rel(p, wiki_root) for p in args.no_ingest}
    ingested_cnt, no_ingest_cnt, log_errors = check_daily_logs(wiki_root, args.logs, no_ingest_set)
    link_errors = check_wikilinks(wiki_root, args.wiki_pages)

    print(
        f"Daily log check: {len(args.logs)} checked "
        f"(ingested={ingested_cnt}, no-ingest={no_ingest_cnt}), errors={len(log_errors)}"
    )
    print(f"Wikilink check: {len(args.wiki_pages)} pages checked, broken={len(link_errors)}")

    all_errors = log_errors + link_errors
    for err in all_errors:
        print(f"  {err}")

    if all_errors:
        print("VALIDATION FAILED.")
        return 1
    print("VALIDATION PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
