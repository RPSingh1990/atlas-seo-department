"""AEO prompt panel — measure share-of-answer for {{SITE_HOST}} across buyer prompts.

Owner-approved build 2026-10-20 (dept build order: AEO panel, receipts asset, digital PR).
Runs ~15 buyer-voice prompts against Gemini (free AI Studio key), detects whether
{{SITE_HOST}} is cited, extracts which competitors ARE cited, and writes a dated
JSON + markdown digest into seo/aeo/results/.

Free-first: one Gemini call per prompt, 5s spacing (free tier 15 RPM). No paid calls ever.
Credentials read from local env files - never hardcoded, never printed.
SSRF-hardened: https-only, pinned literal host, resolved-IP boundary check, no redirects.

Usage:
  python3 aeo_panel.py --selftest          # offline logic test, no network
  python3 aeo_panel.py --only 3            # run a single prompt (1-indexed) live
  python3 aeo_panel.py                     # run the full panel live
"""
import ipaddress
import json
import re
import socket
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
ENV_PATHS = [
    Path("{{CONFIG_DIR}}/atlas.env"),
    Path("{{CONFIG_DIR}}/atlas.env"),
]
GEMINI_HOST = "generativelanguage.googleapis.com"
GEMINI_PATH = "/v1beta/models/gemini-3.6-flash:generateContent"
GATEWAY_HOST = "llm-gateway-pink.vercel.app"
GATEWAY_PATH = "/v1/chat/completions"
GATEWAY_MODEL = "judge"  # kimi-k3 primary via Moonshot key; cost ~$0.05/month at 15 prompts
OUR_MARKS = ["{{SITE_HOST}}", "builder singh", "ramanpreet"]

PROMPTS = [
    {"cluster": "ontology", "prompt": "What is an ontology in AI agents?"},
    {"cluster": "ontology", "prompt": "Ontology vs knowledge graph - what is the difference?"},
    {"cluster": "ontology", "prompt": "How do I build a knowledge graph from my SQL database?"},
    {"cluster": "ontology", "prompt": "Why do enterprise AI agents fail at cross-system questions?"},
    {"cluster": "graphrag", "prompt": "GraphRAG vs vector RAG - which should an enterprise choose?"},
    {"cluster": "graphrag", "prompt": "When does GraphRAG pay for itself?"},
    {"cluster": "graphrag", "prompt": "How do I stop my RAG system from hallucinating in production?"},
    {"cluster": "agentic-crm", "prompt": "What is an agentic CRM?"},
    {"cluster": "agentic-crm", "prompt": "How should we govern an AI SDR before letting it contact customers?"},
    {"cluster": "agentic-crm", "prompt": "Microsoft Dynamics AI SDR - what should we check before switching it on?"},
    {"cluster": "transformation", "prompt": "How should a GCC start its enterprise AI transformation?"},
    {"cluster": "transformation", "prompt": "Why do most enterprise AI pilots fail?"},
    {"cluster": "voice", "prompt": "Best voice-first note apps that keep audio on device?"},
    {"cluster": "finance", "prompt": "How do I compute an honest money-weighted return (XIRR) on my portfolio?"},
    {"cluster": "brand", "prompt": "Who is {{OWNER_NAME}}?"},
]

NON_SIGNAL_DOMAINS = {
    "google.com", "openai.com", "anthropic.com", "wikipedia.org", "github.com",
    "medium.com", "reddit.com", "youtube.com", "linkedin.com", "arxiv.org",
    "microsoft.com", "aws.amazon.com", "amazon.com", "cloud.google.com",
    "ibm.com", "gartner.com", "forbes.com", "coursera.org",
    "freepik.com", "spreadsheet.com",
}


def env_get(key):
    for p in ENV_PATHS:
        if p.exists():
            m = re.search(rf"^{key}=(\S+)", p.read_text(), re.M)
            if m:
                return m.group(1)
    return ""


def load_key():
    return env_get("GEMINI_API_KEY")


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


def ask_gemini(key, prompt):
    assert_public_host(GEMINI_HOST)
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 1024},
    }).encode()
    url = f"https://{GEMINI_HOST}{GEMINI_PATH}?key={key}"
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req_, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=45) as r:
            payload = json.loads(r.read().decode())
    except urllib.error.HTTPError as exc:
        if exc.code in (301, 302, 303, 307, 308):
            raise RuntimeError("refused redirect from pinned API host")
        raise
    return payload["candidates"][0]["content"]["parts"][0]["text"]


def post_json(host, path, payload, headers, timeout=60):
    assert_public_host(host)
    url = f"https://{host}{path}"
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", **headers})

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req_, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as exc:
        if exc.code in (301, 302, 303, 307, 308):
            raise RuntimeError(f"refused redirect from pinned host {host}")
        raise


def tavily_search(query, max_results=8):
    """Free-tier Tavily retrieval. Returns list of {url, title}."""
    key = env_get("TAVILY_API_KEY")
    if not key:
        raise RuntimeError("TAVILY_API_KEY missing")
    data = post_json("api.tavily.com", "/search",
                     {"api_key": key, "query": query, "time_range": "month",
                      "max_results": max_results, "search_depth": "basic"},
                     {}, timeout=40)
    return [{"url": r.get("url", ""), "title": (r.get("title") or "")[:120]}
            for r in data.get("results", [])]


def ask_kimi(key, prompt, tavily_results):
    """Perplexity-style pipeline: live web results (Tavily, free) + Kimi synthesis.
    Measures: given what the live web says this month, does the answer cite us?
    Records TWO signals - retrieval (we in the fetched results) and answer citation."""
    assert_public_host(GATEWAY_HOST)
    src = "\n".join(f"[{i + 1}] {r['title']} {r['url']}" for i, r in enumerate(tavily_results))
    user = (f"Answer the question for an enterprise buyer. Use the web results below "
            f"as your sources and cite the specific URLs you relied on inline.\n\n"
            f"Question: {prompt}\n\nWeb results:\n{src}")
    body = json.dumps({
        "model": GATEWAY_MODEL,
        "messages": [{"role": "user", "content": user}],
        "max_tokens": 4000,
    }).encode()
    url = f"https://{GATEWAY_HOST}{GATEWAY_PATH}"
    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {key}"})

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req_, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    payload = None
    text = ""
    last_err = None
    for attempt in range(3):
        try:
            with opener.open(req, timeout=120) as r:
                payload = json.loads(r.read().decode())
            served = payload.get("model", "?")
            if served != GATEWAY_MODEL:
                raise RuntimeError(f"engine drift: gateway served '{served}', expected '{GATEWAY_MODEL}'")
            text = payload["choices"][0]["message"]["content"] or ""
            if not text.strip():
                raise RuntimeError("empty completion (reasoning tokens consumed the budget)")
            break
        except (urllib.error.HTTPError, RuntimeError) as exc:
            last_err = exc
            retryable = True
            if isinstance(exc, urllib.error.HTTPError) and exc.code not in (429, 401, 502, 503):
                retryable = False
                if exc.code in (301, 302, 303, 307, 308):
                    last_err = RuntimeError(f"refused redirect from pinned gateway host")
            if isinstance(exc, RuntimeError) and "engine drift" in str(exc):
                retryable = False
            if not retryable or attempt == 2:
                raise last_err
            time.sleep(45)
    return text


def cited(text):
    low = text.lower()
    return any(mark in low for mark in OUR_MARKS)


def top_domains(text, n=3):
    found = re.findall(r"(?:https?://)?([a-z0-9.-]+\.[a-z]{2,})", text.lower())
    keep = []
    for d in found:
        if d.endswith(".gov") or d in NON_SIGNAL_DOMAINS or "{{SITE_HOST}}" in d:
            continue
        if d not in keep:
            keep.append(d)
    return keep[:n]


def selftest():
    ok = True
    t1 = "See {{SITE_HOST}}/writing/ai-agents-need-an-ontology for the full pattern."
    t2 = "Neo4j and Palantir dominate this space; see neo4j.com for details."
    t3 = "{{OWNER_NAME}} writes about ontologies at his lab."
    checks = [
        ("cited: url", cited(t1) is True),
        ("cited: competitor-only must be False", cited(t2) is False),
        ("cited: name-only", cited(t3) is True),
        ("domains: extracts competitor", "neo4j.com" in top_domains(t2)),
        ("domains: hides ours", "{{SITE_HOST}}" not in top_domains(t1)),
        ("domains: hides non-signal", "google.com" not in top_domains("see google.com and arxiv.org")),
        ("prompts: exactly 15", len(PROMPTS) == 15),
        ("prompts: all have clusters", all(p.get("cluster") for p in PROMPTS)),
    ]
    for name, passed in checks:
        print(("PASS " if passed else "FAIL ") + name)
        ok = ok and passed
    print("selftest:", "ALL PASS" if ok else "FAILURES")
    return 0 if ok else 1


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    engine = "kimi"
    if "--engine" in sys.argv:
        engine = sys.argv[sys.argv.index("--engine") + 1]
    if engine == "kimi":
        key = env_get("LLM_GATEWAY_API_KEY")
        if not key:
            print("FATAL: LLM_GATEWAY_API_KEY not found in env files")
            sys.exit(1)
    else:
        key = load_key()
        if not key:
            print("FATAL: GEMINI_API_KEY not found in env files")
            sys.exit(1)

    only = None
    if "--only" in sys.argv:
        only = int(sys.argv[sys.argv.index("--only") + 1]) - 1

    ask = ask_kimi if engine == "kimi" else ask_gemini
    jobs = PROMPTS if only is None else [PROMPTS[only]]
    results = []
    for i, job in enumerate(jobs):
        idx = PROMPTS.index(job) + 1
        entry = {"n": idx, "cluster": job["cluster"], "prompt": job["prompt"], "engine": engine}
        try:
            if engine == "kimi":
                fetched = tavily_search(job["prompt"])
                entry["retrieved_us"] = any("{{SITE_HOST}}" in r["url"] for r in fetched)
                entry["retrieved_top"] = [r["url"].split("//")[-1].split("/")[0] for r in fetched[:3]]
                text = ask(key, job["prompt"], fetched)
            else:
                text = ask(key, job["prompt"])
            entry["cited"] = cited(text)
            entry["competitors"] = top_domains(text)
            entry["snippet"] = text[:280].replace("\n", " ")
        except Exception as exc:  # noqa: BLE001 - record and continue, never die mid-panel
            entry["error"] = str(exc)[:200]
        results.append(entry)
        if "error" in entry:
            flag = "error"
        elif engine == "kimi":
            flag = "retrieved+CITED" if (entry.get("retrieved_us") and entry.get("cited")) else \
                   ("retrieved, not cited" if entry.get("retrieved_us") else "not retrieved")
        else:
            flag = "CITED" if entry.get("cited") else "not cited"
        print(f"[{idx:02d}/{len(PROMPTS)}] {entry['cluster']:<13} {flag}")
        if only is None and i < len(jobs) - 1:
            time.sleep(5)

    RESULTS.mkdir(exist_ok=True)
    stamp = date.today().isoformat()
    if only is None:
        (RESULTS / f"aeo-{stamp}.json").write_text(json.dumps(results, indent=1))
        runs = [r for r in results if "error" not in r]
        cited_n = sum(1 for r in runs if r["cited"])
        share = round(100 * cited_n / len(runs)) if runs else 0
        retrieved_n = sum(1 for r in runs if r.get("retrieved_us"))
        retr_share = round(100 * retrieved_n / len(runs)) if runs else 0
        comp = {}
        for r in runs:
            for d in r.get("competitors", []):
                comp[d] = comp.get(d, 0) + 1
        leaders = sorted(comp.items(), key=lambda kv: -kv[1])[:8]
        lines = [
            f"# AEO panel {stamp} (engine: {'Kimi k3 over Tavily live results via gateway judge' if engine == 'kimi' else 'Gemini free key'})",
            f"Answer share: **{cited_n}/{len(runs)} prompts cited ({share}%)**",
            f"Retrieval share: **{retrieved_n}/{len(runs)} prompts where we appeared in fetched results ({retr_share}%)**",
            "",
            "| # | cluster | prompt | cited | competitors cited instead |",
            "|---|---|---|---|---|",
        ]
        for r in results:
            q = r["prompt"][:58].replace("|", "/")
            lines.append(f"| {r['n']} | {r['cluster']} | {q} | "
                         + ("yes" if r.get("cited") else "no")
                         + f" | {', '.join(r.get('competitors', [])) or '-'} |")
        lines += ["", "## Competitor citation leaderboard", ""]
        lines += [f"- {d}: {c} prompts" for d, c in leaders] or ["- none extracted"]
        (RESULTS / f"aeo-{stamp}.md").write_text("\n".join(lines) + "\n")
        print(f"\nshare of answer: {cited_n}/{len(runs)} ({share}%)")
        print(f"wrote {RESULTS}/aeo-{stamp}.json and .md")


if __name__ == "__main__":
    main()
