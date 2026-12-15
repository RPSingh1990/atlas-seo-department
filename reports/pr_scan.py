"""PR prospect scan — find who is publishing in our clusters THIS month.

Owner-approved build 2026-10-20 (digital PR cadence, piece 3b). Runs four Tavily
searches (free tier) over the department clusters, keeps results from independent
domains (excludes the giants we cannot pitch), and writes a dated prospect table with
auto-suggested pitch angles. The OWNER sends any outreach - the department never
contacts anyone (constitution).

Free-first: 4 Tavily searches per run. Key read from local env files, never printed.
SSRF: only talks to the pinned Tavily API host, resolved-IP checked, no redirects.

Usage:
  python3 pr_scan.py            # run the scan, write prospects-<date>.md
  python3 pr_scan.py --selftest # offline logic test
"""
import ipaddress
import json
import re
import socket
import sys
import urllib.request
from datetime import date
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
ENV_PATHS = [
    Path("{{CONFIG_DIR}}/atlas.env"),
    Path("{{CONFIG_DIR}}/atlas.env"),
]
API_HOST = "api.tavily.com"

QUERIES = [
    ("ontology", "ontology knowledge graph enterprise AI agents production"),
    ("graphrag", "GraphRAG vs vector RAG enterprise comparison"),
    ("agentic-crm", "agentic CRM AI SDR governance enterprise"),
    ("customer360", "customer 360 knowledge graph unified customer view"),
]

GIANTS = {
    "microsoft.com", "neo4j.com", "palantir.com", "ibm.com", "aws.amazon.com",
    "salesforce.com", "databricks.com", "gartner.com", "forrester.com",
    "google.com", "cloud.google.com", "oracle.com", "sap.com", "snowflake.com",
    "arxiv.org", "github.com", "youtube.com", "linkedin.com", "medium.com",
    "{{SITE_HOST}}",
}

ANGLE = {
    "ontology": "our ontology essay + receipts page fit as the practitioner proof layer",
    "graphrag": "our economics angle (unit economics, when-it-pays) is missing from most comparisons",
    "agentic-crm": "our governance checklist + governed-live case study beats vendor demos",
    "customer360": "our 'Customer 360 was an ontology problem' thesis matches their framing",
}


def load_key():
    for p in ENV_PATHS:
        if p.exists():
            m = re.search(r"^TAVILY_API_KEY=(\S+)", p.read_text(), re.M)
            if m:
                return m.group(1)
    return ""


def assert_public_host(host):
    infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    if not infos:
        raise RuntimeError(f"no DNS resolution for {host}")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local
                or ip.is_reserved or ip.is_multicast):
            raise RuntimeError(f"{host} resolved to non-public address {ip}")


def tavily_post(payload):
    assert_public_host(API_HOST)
    key = load_key()
    if not key:
        raise RuntimeError("TAVILY_API_KEY missing")
    body = json.dumps({"api_key": key, **payload}).encode()
    req = urllib.request.Request(f"https://{API_HOST}/search", data=body,
                                 headers={"Content-Type": "application/json"})

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req_, fp, code, msg, h, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    with opener.open(req, timeout=40) as r:
        return json.loads(r.read().decode())


def domain_of(url):
    m = re.search(r"https?://([^/]+)", url or "")
    host = (m.group(1) if m else "").lower()
    host = host[4:] if host.startswith("www.") else host
    return host


def selftest():
    ok = True
    checks = [
        ("domain: strips www", domain_of("https://www.example.com/x") == "example.com"),
        ("domain: plain", domain_of("https://blog.foo.io/post") == "blog.foo.io"),
        ("giants: blocks vendor", "neo4j.com" in GIANTS),
        ("giants: blocks ours", "{{SITE_HOST}}" in GIANTS),
        ("queries: four clusters", len({q[0] for q in QUERIES}) == 4),
        ("angles: cover all clusters", {q[0] for q in QUERIES} == set(ANGLE)),
    ]
    for name, passed in checks:
        print(("PASS " if passed else "FAIL ") + name)
        ok = ok and passed
    print("selftest:", "ALL PASS" if ok else "FAILURES")
    return 0 if ok else 1


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if not load_key():
        print("FATAL: TAVILY_API_KEY missing from env files")
        sys.exit(1)

    prospects, seen = [], set()
    for cluster, query in QUERIES:
        try:
            data = tavily_post({"query": query, "time_range": "month",
                                "max_results": 8, "search_depth": "basic"})
        except Exception as exc:  # noqa: BLE001 - keep scanning other clusters
            print(f"[warn] {cluster}: {str(exc)[:100]}")
            continue
        for r in data.get("results", []):
            d = domain_of(r.get("url", ""))
            if not d or d in GIANTS or d in seen:
                continue
            seen.add(d)
            prospects.append({
                "cluster": cluster, "domain": d, "url": r.get("url", ""),
                "title": (r.get("title") or "")[:110],
                "angle": ANGLE[cluster],
            })

    stamp = date.today().isoformat()
    lines = [
        f"# PR prospects - {stamp}",
        "",
        "Independent domains publishing in our clusters this month. Owner sends any",
        "outreach; log status here as it moves. Two attempts per week is the cadence.",
        "",
        "| domain | cluster | title | pitch angle | status |",
        "|---|---|---|---|---|",
    ]
    for p in prospects:
        t = p["title"].replace("|", "/")
        lines.append(f"| {p['domain']} | {p['cluster']} | [{t}]({p['url']}) | {p['angle']} | uncontacted |")
    if not prospects:
        lines.append("| (none found this run) | | | | |")
    out = OUT_DIR / f"prospects-{stamp}.md"
    out.write_text("\n".join(lines) + "\n")
    print(f"wrote {out} with {len(prospects)} prospects")


if __name__ == "__main__":
    sys.exit(main())
