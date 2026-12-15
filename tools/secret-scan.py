#!/usr/bin/env python3
"""Secret scan for the Atlas repo and its running copy.

Prints only masked hits (first characters and length), never the value itself.
Exit 1 when a hard rule matches, so it can run as a pre-commit hook.

Hard rules (a match blocks):  key prefixes (PostHog, OpenAI, Anthropic, GitHub,
Google, Slack, Hugging Face, GitLab, Tavily, Resend), private keys, OAuth
secrets in JSON, bearer headers, session cookies, a secret assigned to a
literal, a password inside a URL.
Soft rules (a match only warns): e-mail addresses, IPv4 addresses, 32-hex
strings (the IndexNow key has that shape).

Usage: python3 tools/secret-scan.py <dir> [<dir> ...]
"""
import pathlib
import re
import sys

SKIP_EXT = {".png", ".jpg", ".jpeg", ".gif", ".mp4", ".woff", ".woff2", ".ttf", ".ico", ".pdf", ".webp"}
SKIP_DIRS = {"node_modules", ".git", ".next", "out", ".wrangler", "__pycache__"}

HARD = [
    ("key-prefix", re.compile(
        r"\b(phx_[A-Za-z0-9]{10,}|phc_[A-Za-z0-9]{10,}|sk-[A-Za-z0-9_\-]{20,}|sk-ant-[A-Za-z0-9_\-]{20,}|"
        r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_\-]{30,}|"
        r"ya29\.[0-9A-Za-z_\-]{20,}|xox[baprs]-[A-Za-z0-9\-]{10,}|hf_[A-Za-z0-9]{30,}|glpat-[A-Za-z0-9_\-]{20,}|"
        r"tvly-[A-Za-z0-9_\-]{10,}|GOCSPX[0-9A-Za-z_\-]{10,}|re_[A-Za-z0-9_]{16,})")),
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("oauth-json", re.compile(r"\"(client_secret|refresh_token|access_token)\"\s*:\s*\"[^\"]{8,}\"")),
    ("bearer", re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]{20,}")),
    ("cookie", re.compile(
        r"(?i)\b(li_at|JSESSIONID|bcookie|sessionid|__cf_bm|cf_clearance|PHPSESSID)\b\s*[=:]")),
    ("secret-assign", re.compile(
        r"(?i)\b(api[_\-]?key|secret[_\-]?key|client[_\-]?secret|access[_\-]?token|refresh[_\-]?token|"
        r"password|indexnow[_\-]?key)\b\s*[\"']?\s*[:=]\s*[\"'][^\"'\s]{10,}[\"']")),
    ("url-credential", re.compile(r"https?://[^/\s:@]+:[^/\s@]+@")),
]
SOFT = [
    ("email", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}")),
    ("ipv4", re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")),
    ("hex32", re.compile(r"\b[0-9a-f]{32}\b")),
]


def files(root: pathlib.Path):
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.is_symlink() or p.suffix.lower() in SKIP_EXT:
            continue
        if any(part in SKIP_DIRS for part in p.relative_to(root).parts):
            continue
        if p.stat().st_size > 2_000_000:
            continue
        yield p


def scan(roots):
    hard = soft = 0
    for root in roots:
        for p in files(root):
            try:
                lines = p.read_text(encoding="utf-8").splitlines()
            except (UnicodeDecodeError, ValueError):
                continue
            for n, line in enumerate(lines, 1):
                for name, rx in HARD + SOFT:
                    for m in rx.finditer(line):
                        shown = m.group(0)
                        if name == "email":
                            local, _, domain = shown.partition("@")
                            shown = local[:2] + "***@" + domain
                        else:
                            shown = shown[:4] + "…" + f"({len(shown)})"
                        if (name, rx) in [(a, b) for a, b in HARD]:
                            hard += 1
                            print(f"HARD {name:14} {p}:{n}: {shown}")
                        else:
                            soft += 1
                            print(f"soft {name:14} {p}:{n}: {shown}")
    print(f"secret-scan: {hard} hard hit(s), {soft} soft hit(s)")
    return 1 if hard else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(scan([pathlib.Path(a).expanduser() for a in sys.argv[1:]]))
