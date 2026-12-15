#!/usr/bin/env python3
"""CWV / Lighthouse audit for key {{SITE_HOST}} pages via the free PSI API.

No API key needed at low volume. Pinned literal hosts, resolved-IP checks,
no redirects (same SSRF shape as gsc_pull.py). Prints per-page: performance
score, LCP, CLS, TBT, and the top lab opportunities.
"""
import ipaddress
import json
import socket
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

PSI_URL = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
PAGES = [
    "{{SITE_URL}}/",
    "{{SITE_URL}}/writing/ai-agents-need-an-ontology",
    "{{SITE_URL}}/writing/graphrag-vs-vector-rag",
    "{{SITE_URL}}/writing/context-graphs-vs-knowledge-graphs",
    "{{SITE_URL}}/projects/alfred",
    "{{SITE_URL}}/lab-receipts",
]
OUT = Path(__file__).resolve().parent.parent / "seo" / "results"


def assert_public(host):
    infos = socket.getaddrinfo(host, 443)
    if not infos:
        raise RuntimeError(f"no DNS for {host}")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise RuntimeError(f"{host} resolved to non-public {ip}")


def run_psi(url, strategy="mobile"):
    assert_public("www.googleapis.com")
    q = urllib.parse.quote(url, safe="")
    full = f"{PSI_URL}?url={q}&strategy={strategy}&category=performance"
    req = urllib.request.Request(full, headers={"User-Agent": "Mozilla/5.0"})

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    with opener.open(req, timeout=120) as r:
        return json.loads(r.read().decode())


def digest(url, data):
    lr = data.get("lighthouseResult", {})
    cats = lr.get("categories", {}).get("performance", {}).get("score")
    perf = round((cats or 0) * 100)
    audits = lr.get("audits", {})
    lcp = audits.get("largest-contentful-paint", {}).get("displayValue", "n/a")
    cls = audits.get("cumulative-layout-shift", {}).get("displayValue", "n/a")
    tbt = audits.get("total-blocking-time", {}).get("displayValue", "n/a")
    field = data.get("loadingExperience", {}).get("overall_category", "no field data")
    ops = []
    for key, a in sorted(audits.items()):
        if a.get("score") is not None and a["score"] < 0.9 and a.get("details", {}).get("type") == "opportunity":
            savings = (a.get("details", {}).get("overallSavingsMs") or 0)
            if savings > 50:
                ops.append((savings, a.get("title", key)))
    ops.sort(reverse=True)
    print(f"\n== {url}")
    print(f"   perf {perf}/100 | field: {field} | LCP {lcp} | CLS {cls} | TBT {tbt}")
    for ms, t in ops[:3]:
        print(f"   opportunity: {t} (~{round(ms)} ms)")
    if not ops:
        print("   no significant performance opportunities flagged")
    return {"url": url, "perf": perf, "lcp": lcp, "cls": cls, "tbt": tbt,
            "field": field, "opportunities": [(t, round(ms)) for ms, t in ops]}


def main():
    out = []
    for u in PAGES:
        data = None
        for attempt in range(3):
            try:
                q = urllib.parse.quote(u, safe="")
                full = ("https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url="
                        + q + "&strategy=mobile&category=performance")
                assert_public("www.googleapis.com")
                req = urllib.request.Request(full, headers={"User-Agent": "Mozilla/5.0"})

                class NoRedirect(urllib.request.HTTPRedirectHandler):
                    def redirect_request(self, *a):
                        return None
                opener = urllib.request.build_opener(NoRedirect)
                with opener.open(req, timeout=120) as r:
                    data = json.loads(r.read().decode())
                break
            except Exception as exc:  # noqa: BLE001
                msg = str(exc)[:120]
                if attempt < 2:
                    time.sleep(25)
                    last_err = msg
                    continue
                out.append({"url": u, "error": msg})
                print(f"\n== {u}\n   PSI error: {msg}")
        if data is not None:
            out.append(digest(u, data))
    dest = OUT.parent / "results" / f"psi-audit-{date.today().isoformat()}.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(out, indent=1))
    print(f"\nwrote {dest}")


if __name__ == "__main__":
    main()
