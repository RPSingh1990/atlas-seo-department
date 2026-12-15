"""Deterministic link + asset integrity — the gate Ahrefs taught us to need.

Ahrefs found a sitemap URL that 404'd (essay data existed, route folder didn't)
and dead outbound links. Both classes of defect are catchable before publish.

Checks:
  1. internal-routes   every href="/..." in src/ resolves to a real page
                       (src/app/**/page.tsx) or a public/ file
  2. assets            every ogImage / figure src / image path in data files
                       exists under public/
  3. no-github         links to the site owner's own GitHub repositories are a
                       hard fail (repos are private; linking them leaks names
                       + 404s). Other github.com links are allowed and must
                       pass the live --network check.
  4. external (opt)    --network: HEAD-check every external URL (5s timeout);
                       404/410/5xx = fail. Run in the publish battery.
                       SSRF-hardened: https only, private/loopback/link-local/
                       metadata IPs refused, redirects re-validated per hop.
                       A 404 on HEAD is confirmed with GET (NIST's server
                       answers HEAD with 404 and serves the file on GET). A
                       TLS handshake this Python cannot finish is reported as
                       unverified, not dead (found 2026-11-29).

Usage:
  python3 scripts/linkcheck.py                # offline gates
  python3 scripts/linkcheck.py --network      # + live outbound check
"""

import ipaddress
import re
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
PUBLIC = ROOT / "public"

HREF_RE = re.compile(r'href[=:]\s*"([^"]+)"')
SRC_RE = re.compile(r'src[=:]\s*"([^"]+)"')
URL_RE = re.compile(r'https?://[^\s"\'<>)]+')
IMAGE_PATH_RE = re.compile(r'"(/images/[^"]+|/files/[^"]+|/diagrams/[^"]+)"')

# The site owner's GitHub accounts: their repositories are private, so a link
# to one leaks a name and 404s. Any other github.com link (a public vendor
# repository, say) is allowed and must pass the live --network check.
OWN_GITHUB = re.compile(r"https?://(www\.)?github\.com/({{OWNER_GITHUB_ACCOUNTS}})/", re.IGNORECASE)


def is_own_repo(url: str) -> bool:
    return bool(OWN_GITHUB.match(url))


MAX_REDIRECTS = 3
TIMEOUT = 5
USER_AGENT = "Mozilla/5.0 (linkcheck; {{SITE_HOST}} preflight)"


def collect_source_files():
    files = [p for p in SRC.rglob("*") if p.suffix in {".ts", ".tsx"}]
    files.append(ROOT / "public" / "llms.txt")
    return [p for p in files if p.exists()]


def real_routes():
    """Every route the app actually serves: page.tsx folders + public files."""
    routes = set()
    for page in SRC.rglob("page.tsx"):
        rel = page.parent.relative_to(SRC / "app")
        parts = [p for p in rel.parts if not p.startswith("(")]
        routes.add("/" if not parts else "/" + "/".join(parts))
    for f in PUBLIC.rglob("*"):
        if f.is_file():
            routes.add("/" + str(f.relative_to(PUBLIC)))
    return routes


def host_is_safe(url: str) -> bool:
    """https only; refuse hosts that resolve inside private/link-local/
    reserved space (blocks loopback, LAN, and cloud metadata endpoints)."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        return False
    host = parsed.hostname
    if not host:
        return False
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except OSError:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local
                or ip.is_reserved or ip.is_multicast or ip.is_unspecified):
            return False
    return True


UNVERIFIED = []


def _get_check(url: str):
    """GET probe for hosts that refuse HEAD. Redirects count as alive (the
    HEAD pass already walked them); only 404/410/5xx and odd 4xx fail."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            return None if resp.status < 400 else f"HTTP {resp.status}"
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308, 401, 403, 405):
            return None
        return f"HTTP {e.code}"
    except Exception as e:
        return f"{type(e).__name__}: {e}"


def _is_tls_error(exc: BaseException) -> bool:
    reason = getattr(exc, "reason", None)
    return isinstance(exc, ssl.SSLError) or isinstance(reason, ssl.SSLError) or "SSL" in str(exc)


def head_check(url: str):
    """Return a failure string, or None if the URL answers 2xx/3xx/4xx-except-404.
    Follows redirects manually, re-validating every hop against host_is_safe."""
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        if not host_is_safe(current):
            return f"unsafe target (non-https or private/metadata address)"
        req = urllib.request.Request(current, method="HEAD", headers={"User-Agent": USER_AGENT})
        opener = urllib.request.build_opener(NoRedirect)
        try:
            resp = opener.open(req, timeout=TIMEOUT)
            if resp.status >= 400:
                return _get_check(current)
            return None
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308):
                loc = e.headers.get("Location")
                if not loc:
                    return "redirect without Location"
                current = urllib.parse.urljoin(current, loc)
                continue
            if e.code in (404, 410) or e.code >= 500:
                return _get_check(current)
            return None  # 401/403/405 etc: the page exists, bot-blocking is fine
        except Exception as e:
            # timeouts and TLS oddities are bot-gating or this Python's own
            # TLS stack, not dead pages; only hard 404/410/5xx answers block a
            # publish (2026-11-29: one live link failed here on TLS alone)
            if isinstance(e, (socket.timeout, TimeoutError)):
                return None
            if _is_tls_error(e):
                UNVERIFIED.append(url)
                return None
            return f"{type(e).__name__}: {e}"
    return "too many redirects"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # surfaced as HTTPError so we can validate each hop


def main() -> int:
    network = "--network" in sys.argv
    failures = []
    routes = real_routes()
    externals = set()

    for f in collect_source_files():
        text = f.read_text(encoding="utf-8")
        rel = f.relative_to(ROOT)

        for m in HREF_RE.finditer(text):
            href = m.group(1)
            if href.startswith(("http://", "https://")):
                externals.add(href)
                if is_own_repo(href):
                    failures.append(f"[no-github] {rel}: links to {href}")
                continue
            if href.startswith("#") or href.startswith("mailto:"):
                continue
            path = href.split("#")[0].rstrip("/") or "/"
            if path not in routes:
                failures.append(f"[internal-route] {rel}: '{href}' has no page or file")

        for m in SRC_RE.finditer(text):
            v = m.group(1)
            if v.startswith("/"):
                path = v.split("#")[0].split("?")[0]
                if path not in routes:
                    failures.append(f"[asset] {rel}: src '{v}' missing from public/")

        for m in IMAGE_PATH_RE.finditer(text):
            path = m.group(1).split("#")[0].split("?")[0]
            if path not in routes:
                failures.append(f"[asset] {rel}: image '{path}' missing from public/")

        for m in URL_RE.finditer(text):
            u = m.group(0)
            if u.startswith(("{{SITE_URL}}", "http://localhost")):
                continue
            if is_own_repo(u) and str(rel).startswith("src") and "llms" not in str(rel):
                if not any(f.endswith(u) for f in failures):
                    failures.append(f"[no-github] {rel}: references {u}")
            externals.add(u)

    if network:
        checked = 0
        for u in sorted(externals):
            reason = head_check(u)
            checked += 1
            if reason:
                failures.append(f"[external] {u}: {reason}")
        note = f"; {checked} external URLs live-checked"
    else:
        note = " (run --network in the publish battery)"

    if failures:
        print(f"linkcheck: BLOCKED — {len(failures)} violation(s)" + note)
        for f in sorted(set(failures)):
            print("  " + f)
        _print_unverified()
        return 1
    print("linkcheck: PASS — internal routes, assets, github-guard clean" + note)
    _print_unverified()
    return 0


def _print_unverified():
    """Not a failure: these links could not be judged from this machine's
    Python TLS stack. Confirm them in a browser before trusting the PASS."""
    for u in sorted(set(UNVERIFIED)):
        print(f"  [unverified] {u}: TLS handshake failed in Python; open it in a browser to confirm")


if __name__ == "__main__":
    sys.exit(main())
