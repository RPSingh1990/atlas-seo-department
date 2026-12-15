#!/usr/bin/env python3
"""Weekly league table — which articles and keywords worked, which didn't.

Reads the freshest gsc-manual-*.json pull and classifies:
  ARTICLES : EARNING CLICKS (clicks >= 1) | RANKING, NO CLICKS (imp >= 5) | INVISIBLE (< 5 imp)
  KEYWORDS : CONVERTED (clicks >= 1) | PAGE-1 PRESENCE (pos <= 10) | STRIKING (pos 11-25) | DEEP (pos > 25)
Writes a dated markdown league table into seo/results/.
"""
import json
from datetime import date
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"


def freshest():
    files = sorted(RESULTS.glob("gsc-manual-*.json"))
    if not files:
        sys.exit("no gsc-manual-*.json pulls found - run gsc_pull.py first")
    return files[-1]


def main():
    import sys
    src = freshest()
    data = json.loads(src.read_text())
    pages = data.get("pages_28d", [])
    queries = data.get("queries_28d", [])

    lines = [f"# League table — 28d window (source: {src.name})", ""]

    lines += ["## Articles — worked", "", "| clicks | impressions | pos | page |", "|---|---|---|---|"]
    earning = [p for p in pages if p.get("clicks", 0) >= 1]
    for p in sorted(earning, key=lambda x: -x.get("clicks", 0)):
        u = p["keys"][0].replace("{{SITE_URL}}", "").replace("https://www.{{SITE_HOST}}", "www.")
        lines.append(f"| {p.get('clicks', 0)} | {p.get('impressions', 0)} | {round(p.get('position', 0), 1)} | {u or '(home)'} |")

    lines += ["", "## Articles — ranking but no clicks (the conversion backlog)", "",
              "| impressions | pos | page |", "|---|---|---|"]
    backlog = [p for p in pages if p.get("clicks", 0) == 0 and p.get("impressions", 0) >= 5]
    for p in sorted(backlog, key=lambda x: -x.get("impressions", 0)):
        u = p["keys"][0].replace("{{SITE_URL}}", "").replace("https://www.{{SITE_HOST}}", "www.")
        lines.append(f"| {p.get('impressions', 0)} | {round(p.get('position', 0), 1)} | {u.replace('(home)', '{{SITE_HOST}}/')} |")

    lines += ["", "## Keywords — converted", "", "| clicks | imp | pos | query |", "|---|---|---|---|"]
    for q in queries:
        if q.get("clicks", 0) >= 1:
            lines.append(f"| {q.get('clicks', 0)} | {q.get('impressions', 0)} | {round(q.get('position', 0), 1)} | {q['keys'][0][:70]} |")

    lines += ["", "## Keywords — page-1 presence, no click yet (pos <= 10)", "",
              "| imp | pos | query |", "|---|---|---|"]
    for q in queries:
        if q.get("clicks", 0) == 0 and q.get("position", 100) <= 10 and q.get("impressions", 0) >= 1:
            lines.append(f"| {q.get('impressions', 0)} | {round(q.get('position', 0), 1)} | {q['keys'][0][:70]} |")

    lines += ["", "## Keywords — striking distance (pos 11-25)", "",
              "| imp | pos | query |", "|---|---|---|"]
    for q in queries:
        pos = q.get("position", 100)
        if 11 <= pos <= 25 and q.get("impressions", 0) >= 1:
            lines.append(f"| {q.get('impressions', 0)} | {round(pos, 1)} | {q['keys'][0][:70]} |")

    lines += ["", "## Keywords — deep (pos > 25): the authority wall", "",
              "| imp | pos | query |", "|---|---|---|"]
    deep = [q for q in queries if q.get("position", 100) > 25 and q.get("impressions", 0) >= 2]
    for q in sorted(deep, key=lambda x: -x.get("impressions", 0)):
        lines.append(f"| {q.get('impressions', 0)} | {round(q.get('position', 0), 1)} | {q['keys'][0][:70]} |")

    dest = RESULTS / f"league-table-{date.today().isoformat()}.md"
    dest.write_text("\n".join(lines) + "\n")
    print(f"wrote {dest}")
    print("\n".join(lines[:6]))
    print("... (full tables in file)")


if __name__ == "__main__":
    main()
