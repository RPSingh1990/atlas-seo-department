#!/usr/bin/env python3
"""Check that a PUBLISHED essay has every detail the writing checklist requires.

Usage:
  python3 scripts/published_check.py <slug> [--wait-minutes 12] [--base {{SITE_URL}}]
  python3 scripts/published_check.py <slug> --local      (checks the built out/ file instead)

What it checks on the live page (all deterministic, nothing printed but verdicts):
  status 200; H1 equals the essay title; meta description equals seo.description;
  canonical; share image answers 200; FAQPage JSON-LD has the essay's number of questions;
  BlogPosting datePublished equals dateISO; the first paragraph and the last words of the
  closing survived the build; every reference URL, figure and internal link answers 200;
  the sitemap lists the URL; the writing index links it.

Exit 0 only when every line is PASS. Any reference that does not answer 200 is a FAIL
under the house rule (replace the source or cut the claim).

Network rule: https only, every host resolved and refused if it falls inside private,
loopback, link-local, reserved or multicast space, redirects followed by hand with each
hop re-validated (the same policy as scripts/linkcheck.py).
"""
import argparse
import concurrent.futures
import html
import ipaddress
import json
import pathlib
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Safari/537.36")
STR = r'"((?:[^"\\]|\\.)*)"'
TIMEOUT = 25
MAX_REDIRECTS = 6


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # surfaced as HTTPError so each hop can be validated


def host_is_safe(url):
    """https only; refuse hosts that resolve inside private, loopback, link-local,
    reserved or multicast space (blocks LAN and cloud metadata endpoints)."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        return False
    try:
        infos = socket.getaddrinfo(parsed.hostname, 443, proto=socket.IPPROTO_TCP)
    except OSError:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                or ip.is_multicast or ip.is_unspecified):
            return False
    return True


def fetch(url):
    """GET a page by hand, re-validating every redirect hop. Returns (status, body)."""
    if not re.match(r"^https://", url):
        return 0, ""
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        if not host_is_safe(current):
            return 0, ""
        request = urllib.request.Request(current, headers={"User-Agent": UA, "Accept": "*/*"})
        opener = urllib.request.build_opener(NoRedirect)
        status, body, redirect = _open(opener, request)
        if redirect:
            current = urllib.request.urljoin(current, redirect)
            continue
        return status, body
    return 0, ""


_pace_lock = threading.Lock()
_last_hit = 0.0
PACE_SECONDS = 0.5


def _pace():
    """One request at a time, PACE_SECONDS apart. A burst of parallel checks drew
    429s from GitHub, Apache and our own CDN (2026-12-03), which read as dead links."""
    global _last_hit
    with _pace_lock:
        wait = _last_hit + PACE_SECONDS - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last_hit = time.monotonic()


def _open(opener, request):
    """One hop. A 429 or 503 gets one polite retry after a pause (rate limit, deploy switchover)."""
    for attempt in (1, 2):
        _pace()
        try:
            with opener.open(request, timeout=TIMEOUT) as response:
                return response.status, response.read().decode("utf-8", "replace"), None
        except urllib.error.HTTPError as error:
            if error.code in (301, 302, 303, 307, 308) and error.headers.get("Location"):
                return 0, "", error.headers["Location"]
            if error.code in (429, 503) and attempt == 1:
                time.sleep(20)
                continue
            return error.code, "", None
        except (urllib.error.URLError, TimeoutError, OSError):
            return 0, "", None
    return 0, "", None


def unescape(s):
    return s.replace('\\"', '"')


def plain(md):
    """Markdown link -> its text; collapse whitespace; decode entities."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def html_text(fragment):
    # Inline tags vanish (a link must not leave a space before a comma); block tags become spaces.
    text = re.sub(r"</?(a|em|strong|span|code|b|i|sup|sub|small|mark)\b[^>]*>", "", fragment)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def essay(slug):
    source = (ROOT / "src" / "data" / "essays.ts").read_text(encoding="utf-8")
    start = source.find(f'slug: "{slug}"')
    if start < 0:
        sys.exit(f"no essay with slug {slug}")
    end = source.find('\n  {\n    slug: "', start)
    part = source[start:end if end > 0 else source.find("export function getEssay", start)]
    body = part[part.find("blocks: ["):part.find("closing: {")]
    first_p = re.search(r'kind: "p",\s*text: ' + STR, body)
    closing = re.search(r'closing: \{\s*title: ' + STR + r',\s*body: ' + STR, part)
    seo_block = part[part.find("seo: {"):]
    return {
        "title": unescape(re.search(r'title: ' + STR, part).group(1)),
        "dateISO": re.search(r'dateISO: "([^"]*)"', part).group(1),
        "description": unescape(re.search(r'description:\s*' + STR, seo_block, re.S).group(1)),
        "ogImage": re.search(r'ogImage: "([^"]*)"', part).group(1),
        "first_p": plain(unescape(first_p.group(1))) if first_p else "",
        "closing_tail": plain(unescape(closing.group(2))).split()[-12:] if closing else [],
        "references": re.findall(r'url: "(https?://[^"]*)"', part),
        "figures": re.findall(r'kind: "figure",\s*src: ' + STR, body),
        "internal": sorted({href for href in re.findall(r'\]\((/[^)#?]*)', part)}),
        "faq_count": len(re.findall(r'\{\s*q: ' + STR, body)),
    }


def run(slug, base, wait_minutes, local):
    data = essay(slug)
    url = f"{base}/writing/{slug}"
    results = []

    def add(level, name, detail):
        results.append((level, name, detail))

    if local:
        files = [path for path in (ROOT / "out").glob(f"**/{slug}.html") if ROOT in path.resolve().parents]
        if not files:
            sys.exit("no built page under out/; run npm run build first")
        page = files[0].read_text(encoding="utf-8")
        add("INFO", "mode", f"local file {files[0].relative_to(ROOT)}")
    else:
        deadline = time.time() + wait_minutes * 60
        while True:
            status, page = fetch(url)
            if status == 200 and data["first_p"] and data["first_p"][:60] in html_text(page):
                break
            if time.time() > deadline:
                add("FAIL", "deploy", f"live page does not carry this version yet (status {status})")
                return results, data
            time.sleep(20)
        add("PASS", "status", f"200 and the new text is live at {url}")

    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
    h1_text = html_text(h1.group(1)) if h1 else ""
    add("PASS" if h1_text == data["title"] else "FAIL", "H1", "equals the essay title" if h1_text == data["title"] else f"{h1_text} != {data['title']}")
    description = re.search(r'name="description" content="([^"]*)"', page)
    description_text = html_text(description.group(1)) if description else ""
    add("PASS" if description_text == data["description"] else "FAIL", "meta description",
        "equals seo.description" if description_text == data["description"] else "differs from seo.description")
    canonical = re.search(r'<link rel="canonical" href="([^"]*)"', page)
    add("PASS" if canonical and canonical.group(1).rstrip("/") == url else "FAIL", "canonical",
        canonical.group(1) if canonical else "missing")

    schema = []
    for block in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S):
        try:
            parsed = json.loads(block)
        except json.JSONDecodeError:
            continue
        # The site emits one @graph per script; accept flat lists and bare nodes too.
        nodes = parsed if isinstance(parsed, list) else [parsed]
        for node in nodes:
            if isinstance(node, dict) and isinstance(node.get("@graph"), list):
                schema.extend(node["@graph"])
            else:
                schema.append(node)
    faq = next((node for node in schema if isinstance(node, dict) and node.get("@type") == "FAQPage"), None)
    found = len(faq.get("mainEntity", [])) if faq else 0
    add("PASS" if found == data["faq_count"] and found else "FAIL", "FAQPage JSON-LD",
        f"{found} questions, essay has {data['faq_count']}")
    posting = next((node for node in schema if isinstance(node, dict)
                    and node.get("@type") in ("BlogPosting", "Article")), None)
    published = posting.get("datePublished", "") if posting else ""
    add("PASS" if published.startswith(data["dateISO"]) else "FAIL", "datePublished",
        f"{published[:10]} (essay {data['dateISO']})")

    text = html_text(page)
    add("PASS" if data["first_p"] and data["first_p"] in text else "FAIL", "content survived",
        "first paragraph present word for word" if data["first_p"] in text else "first paragraph missing or altered")
    tail = " ".join(data["closing_tail"])
    add("PASS" if tail and tail in text else "FAIL", "closing survived",
        f"last words present: ...{tail[-40:]}" if tail in text else f"last words missing: ...{tail[-40:]}")

    urls = {"share image": base + data["ogImage"] if data["ogImage"].startswith("/") else data["ogImage"]}
    urls.update({f"figure {i + 1}": base + src.split("?")[0] for i, src in enumerate(data["figures"]) if src.startswith("/")})
    urls.update({f"reference {i + 1}": link for i, link in enumerate(data["references"])})
    urls.update({f"internal {href}": base + href for href in data["internal"]})

    def built(path):
        """Status of a site path in the local build (out/): pages are flat .html files
        beside a folder of text artifacts; directories without a page count as missing."""
        clean = path.split("?")[0].lstrip("/")
        if not clean:
            clean = "index.html"
        target = ROOT / "out" / clean
        flat = target.with_name(target.name + ".html")
        if target.is_file() or flat.is_file():
            return 200
        if clean.endswith("/") and (target / "index.html").is_file():
            return 200
        return 404

    if local:
        for name, link in list(urls.items()):
            if link.startswith(base + "/"):
                code = built(link[len(base):])
                add("PASS" if code == 200 else "FAIL", name, f"{code} (built file) {link[len(base):][:90]}")
                del urls[name]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        statuses = dict(zip(urls.values(), pool.map(lambda link: fetch(link)[0], sorted(set(urls.values())))))
    for name, link in urls.items():
        status = statuses.get(link, 0)
        add("PASS" if status == 200 else "FAIL", name, f"{status or 'no answer'} {link[:90]}")
    if local:
        sitemap = (ROOT / "out" / "sitemap.xml").read_text(encoding="utf-8")
        index = (ROOT / "out" / "writing.html").read_text(encoding="utf-8")
    else:
        _, sitemap = fetch(f"{base}/sitemap.xml")
        _, index = fetch(f"{base}/writing")
    add("PASS" if f"/writing/{slug}" in sitemap else "FAIL", "sitemap",
        "lists the URL" if slug in sitemap else "URL missing")
    add("PASS" if slug in index else "FAIL", "writing index",
        "links the essay" if slug in index else "essay not linked")
    return results, data


def main():
    parser = argparse.ArgumentParser(description="Check a published essay against the checklist.")
    parser.add_argument("slug")
    parser.add_argument("--base", default="{{SITE_URL}}")
    parser.add_argument("--wait-minutes", type=float, default=12)
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    if not re.match(r"^https://[a-z0-9.-]+$", args.base):
        sys.exit("--base must be a bare https origin such as {{SITE_URL}}")
    results, data = run(args.slug, args.base, args.wait_minutes, args.local)
    for level, name, detail in results:
        print(f"  {level:<5} {name:<26} {detail}")
    failures = [name for level, name, _ in results if level == "FAIL"]
    print(f"\n  published_check: {'PASS' if not failures else 'FAIL'}  "
          f"({sum(1 for level, _, _ in results if level == 'PASS')} pass, {len(failures)} fail, "
          f"{len(data['references'])} references checked)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
