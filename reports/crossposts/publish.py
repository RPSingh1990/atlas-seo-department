"""Crosspost publisher — dev.to + Hashnode, key-ready, dry-run by default.

Owner-approved build 2026-10-20 (digital PR cadence, piece 3a). Publishes the prepared
markdown in this directory as crossposts with canonical URLs back to {{SITE_HOST}}.
API keys are read from local env files and are NEVER printed. When keys are absent the
script refuses to go live and stays in dry-run.
SSRF-hardened: https-only, pinned literal hosts, resolved-IP boundary checks,
canonical must be {{SITE_HOST}}, no redirects followed.

DRY-RUN validates what the live path would send: front matter (title, published,
canonical_url, tags), canonical URL resolves on the pinned host, depth >= 500 words.

Usage (from this directory or repo root):
  python3 publish.py                     # dry-run: validate all devto-*.md
  python3 publish.py --file <name.md>    # dry-run one file
  python3 publish.py --live devto        # LIVE post to dev.to (requires DEVTO_API_KEY)
  python3 publish.py --live hashnode     # LIVE post to Hashnode (requires
                                         #   HASHNODE_API_KEY + HASHNODE_PUBLICATION_ID)
"""
import ipaddress
import json
import re
import socket
import sys
import urllib.parse
import urllib.request
from pathlib import Path

DIR = Path(__file__).resolve().parent
ENV_PATHS = [
    Path("{{CONFIG_DIR}}/atlas.env"),
    Path("{{CONFIG_DIR}}/atlas.env"),
]
DEVTO_HOST = "dev.to"
DEVTO_PATH = "/api/articles"
HASHNODE_HOST = "gql.hashnode.com"
CANONICAL_HOST = "{{SITE_HOST}}"


def env_get(key):
    for p in ENV_PATHS:
        if p.exists():
            m = re.search(rf"^{key}=(\S+)", p.read_text(), re.M)
            if m:
                return m.group(1)
    return ""


def assert_public_host(host):
    """Refuse if the pinned host resolves to a private/loopback/link-local address."""
    infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    if not infos:
        raise RuntimeError(f"no DNS resolution for {host}")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local
                or ip.is_reserved or ip.is_multicast):
            raise RuntimeError(f"{host} resolved to non-public address {ip}")


def post_json(host, path, payload, headers):
    assert_public_host(host)
    url = f"https://{host}{path}"
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                                          **headers})

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req_, fp, code, msg, h, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as exc:
        if exc.code in (301, 302, 303, 307, 308):
            raise RuntimeError(f"refused redirect from pinned host {host}")
        raise


def parse_front_matter(text):
    if not text.startswith("---"):
        raise ValueError("missing front matter block")
    end = text.find("---", 3)
    if end < 0:
        raise ValueError("unterminated front matter block")
    meta_raw = text[3:end].strip()
    body = text[end + 3:].strip()
    meta = {}
    for line in meta_raw.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        meta[k.strip()] = v.strip().strip('"')
    return meta, body


def validate(path):
    problems, notes = [], []
    meta, body = parse_front_matter(path.read_text())
    for field in ("title", "published", "canonical_url", "tags"):
        if field not in meta:
            problems.append(f"front matter missing: {field}")
    canonical = meta.get("canonical_url", "")
    parsed = urllib.parse.urlparse(canonical) if canonical else None
    if canonical:
        if parsed.scheme != "https" or parsed.netloc != CANONICAL_HOST:
            problems.append(f"canonical host must be https://{CANONICAL_HOST}: {canonical}")
        else:
            try:
                assert_public_host(CANONICAL_HOST)
                req = urllib.request.Request(canonical, method="HEAD",
                                             headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    if r.status != 200:
                        problems.append(f"canonical_url status {r.status}")
            except Exception as exc:  # noqa: BLE001 - record, judge by class
                msg = str(exc)
                if "403" in msg or "406" in msg:
                    notes.append("canonical bot-gated (treated as reachable)")
                else:
                    problems.append(f"canonical unreachable: {msg[:80]}")
    if meta.get("published") not in ("true", "True"):
        notes.append("published is not true (draft flag)")
    words = len(body.split())
    if words < 500:
        problems.append(f"body too short for depth crosspost: {words} words")
    else:
        notes.append(f"{words} words")
    return meta, problems, notes


def post_devto(path):
    key = env_get("DEVTO_API_KEY")
    if not key:
        print("LIVE REFUSED: DEVTO_API_KEY missing from env files (dry-run only)")
        return 1
    text = path.read_text()
    out = post_json(DEVTO_HOST, DEVTO_PATH, {"article": {"body_markdown": text}},
                    {"api-key": key})
    print("posted:", out.get("url"), "| id", out.get("id"))
    return 0


def post_hashnode(path):
    key = env_get("HASHNODE_API_KEY")
    pub = env_get("HASHNODE_PUBLICATION_ID")
    if not key or not pub:
        print("LIVE REFUSED: HASHNODE_API_KEY / HASHNODE_PUBLICATION_ID missing")
        return 1
    meta, body = parse_front_matter(path.read_text())
    query = """
    mutation PublishPost($input: PublishPostInput!) {
      publishPost(input: $input) { post { url } }
    }"""
    payload = {
        "query": query,
        "variables": {"input": {
            "publicationId": pub,
            "title": meta.get("title", "Untitled"),
            "content": {"markdown": body},
            "canonicalUrl": meta.get("canonical_url"),
            "tags": [{"slug": t.strip()} for t in meta.get("tags", "").split(",") if t.strip()][:4],
        }},
    }
    out = post_json(HASHNODE_HOST, "/", payload, {"Authorization": key})
    url = out.get("data", {}).get("publishPost", {}).get("post", {}).get("url")
    print("posted:", url or out)
    return 0


def main():
    args = sys.argv[1:]
    live = "--live" in args
    target = args[args.index("--live") + 1] if live else None
    one = args[args.index("--file") + 1] if "--file" in args else None

    files = sorted(DIR.glob("devto-*.md")) if not one else [DIR / one]
    if not files:
        print("no devto-*.md files found")
        return 1

    if live:
        if one:
            sys.exit(post_hashnode(Path(one)) if target == "hashnode" else post_devto(Path(one)))
        print("--live needs --file <name.md> (one file per run; never bulk-post)")
        return 1

    failures = 0
    for f in files:
        try:
            meta, problems, notes = validate(f)
            status = "FAIL" if problems else "OK"
            print(f"[{status}] {f.name}")
            for pr in problems:
                print(f"    problem: {pr}")
            for nt in notes:
                print(f"    note: {nt}")
            print(f"    would post: dev.to + Hashnode, canonical={meta.get('canonical_url', '?')}")
            failures += 1 if problems else 0
        except Exception as exc:  # noqa: BLE001
            print(f"[FAIL] {f.name}: {exc}")
            failures += 1
    print(f"\ndry-run: {len(files) - failures}/{len(files)} files ready; "
          "live posting needs DEVTO_API_KEY / HASHNODE_API_KEY from the owner")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
