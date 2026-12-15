#!/usr/bin/env python3
"""Fill the Atlas template with this machine's values.

Every token in the packet (a name in double braces) stands for a path or a
public value that differs per machine: where the site lives, its domain, the
owner's name. This tool copies the template into a running copy with the tokens
replaced. The template itself is never modified, and the values come from
config/atlas.env, which holds paths and public values only. Secrets never pass
through here.

Usage:
  python3 tools/render.py render <atlas.env> <template-dir> <running-copy-dir>
  python3 tools/render.py check <dir>        list tokens still unfilled in a directory
  python3 tools/render.py show <atlas.env>    print the values as they will be used
"""
import collections
import os
import pathlib
import re
import shutil
import sys

TOKEN_RE = re.compile(r"\{\{([A-Z_]+)\}\}")
SKIP_DIRS = {".git", "node_modules", "out", ".next", "__pycache__", ".wrangler"}
SKIP_FILES = {"config/atlas.env"}
BIN_EXT = {".png", ".jpg", ".jpeg", ".gif", ".mp4", ".ico", ".woff", ".woff2", ".ttf", ".pdf", ".webp"}


def load_env(path) -> dict:
    values = {}
    for raw in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        expanded = os.path.expandvars(value.replace("~", os.path.expanduser("~")))
        values[key.strip()] = expanded
    return values


def render(src: pathlib.Path, dst: pathlib.Path, values: dict, optional=()):
    """Copy src to dst with tokens filled. Returns (file count, {token: times left empty}).

    A token named in `optional` may legitimately have no value yet (a URL that
    exists only after a sensor is deployed); it is replaced with an empty string.
    """
    dst.mkdir(parents=True, exist_ok=True)
    missing = collections.Counter()
    count = 0
    for p in sorted(src.rglob("*")):
        rel = p.relative_to(src)
        if not p.is_file() or any(part in SKIP_DIRS for part in rel.parts) or str(rel) in SKIP_FILES:
            continue
        if p.is_symlink():
            continue
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if p.suffix.lower() in BIN_EXT:
            shutil.copy2(p, target)
        else:
            text = p.read_text(encoding="utf-8")

            def fill(m):
                value = values.get(m.group(1), "")
                if not value and m.group(1) not in optional:
                    missing[m.group(1)] += 1
                    return m.group(0)
                return value

            target.write_text(TOKEN_RE.sub(fill, text), encoding="utf-8")
        count += 1
    return count, missing


def leftovers(root: pathlib.Path):
    found = collections.Counter()
    where = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file() or any(part in SKIP_DIRS for part in p.relative_to(root).parts):
            continue
        if p.suffix.lower() in BIN_EXT:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, ValueError):
            continue
        for m in TOKEN_RE.finditer(text):
            found[m.group(1)] += 1
            where.setdefault(m.group(1), str(p.relative_to(root)))
    return found, where


def main() -> int:
    mode, args = sys.argv[1], sys.argv[2:]
    if mode == "render" and len(args) == 3:
        count, missing = render(pathlib.Path(args[1]).expanduser(), pathlib.Path(args[2]).expanduser(),
                                pathlib.Path(args[3]).expanduser(), load_env(args[0]))
        print(f"render: {count} files written to {args[3]}")
        if missing:
            print("render: tokens with no value in atlas.env (left in place):")
            for token, times in sorted(missing.items()):
                print(f"  {{{{{token}}}}} x{times}")
            return 1
        return 0
    if mode == "check" and len(args) == 1:
        found, where = leftovers(pathlib.Path(args[0]).expanduser())
        if found:
            print(f"check: {sum(found.values())} unfilled token(s) under {args[0]}")
            for token, times in sorted(found.items()):
                print(f"  {{{{{token}}}}} x{times}  first in {where[token]}")
            return 1
        print(f"check: PASS, no unfilled tokens under {args[0]}")
        return 0
    if mode == "show" and len(args) == 1:
        for key, value in load_env(args[0]).items():
            print(f"{key}={value}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
