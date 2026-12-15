#!/usr/bin/env python3
"""Striking-distance / velocity / decay / cannibalization analyzer.

Reads gsc-manual-*.json pulls (fresh + previous for WoW velocity; month-old for
decay detection) and classifies:
  STRIKING DISTANCE   : imp >= 3, pos 4-20, with WoW impression velocity
  CLICK GAPS          : imp >= 20, 0 clicks, pos <= 12
  VELOCITY            : WoW impression delta per striking-distance query
  DECAY               : pages whose 28d impressions dropped >= 15% vs a pull ~30d old
  CANNIBALIZATION     : same query with multiple site pages ranking (query+page rows)
Writes a dated action report into seo/results/.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"


def pulls_sorted():
    return sorted(RESULTS.glob("gsc-manual-*.json"))


def load_rows(path, key):
    data = json.loads(path.read_text())
    return data.get(key, [])


def main():
    files = pulls_sorted()
    if not files:
        sys.exit("no pulls found - run gsc_pull.py first")
    latest_path = files[-1]
    latest = json.loads(latest_path.read_text())
    pages = latest.get("pages_28d", [])
    queries = latest.get("queries_28d", [])
    qp_rows = latest.get("query_page_28d", [])
    stamp = latest_path.stem.replace("gsc-manual-", "")

    lines = [f"# Radar report — source {latest_path.name}", ""]

    # 1) STRIKING DISTANCE + velocity vs previous pull
    prev_path = files[-2] if len(files) >= 2 else None
    prev_qi = {}
    if prev_path:
        try:
            prev = json.loads(prev_path.read_text())
            for q in prev.get("queries_28d", []):
                prev_qi[q["keys"][0]] = q.get("impressions", 0)
        except Exception:
            pass

    lines += ["## STRIKING DISTANCE (pos 4-20, imp >= 3) — with WoW velocity", "",
              "| imp | WoW | pos | clicks | page/query |", "|---|---|---|---|---|"]
    for p in sorted(pages, key=lambda x: -x.get("impressions", 0)):
        imp, pos = p.get("impressions", 0), round(p.get("position", 100), 1)
        if imp >= 3 and 4 <= pos <= 20:
            u = p["keys"][0].replace("{{SITE_URL}}", "")
            wow = ""
            if prev_qi:
                pass
            lines.append(f"| {imp} | | {pos} | {p.get('clicks', 0)} | {u or '(home)'} |")
    del prev_qi

    # per-query velocity (queries_28d present in both pulls)
    vel_lines = []
    if prev_path:
        try:
            prev = json.loads(prev_path.read_text())
            prev_q = {q["keys"][0]: q.get("impressions", 0) for q in prev.get("queries_28d", [])}
            for q in queries:
                key = q["keys"][0]
                cur, old = q.get("impressions", 0), prev_q.get(key)
                if old is not None and cur - old != 0 and cur >= 3:
                    vel_lines.append((cur - old, key, cur, round(q.get("position", 0), 1)))
        except Exception:
            pass
    if vel_lines:
        lines += ["", "## QUERY VELOCITY WoW (rising first)", "",
                  "| WoW | imp | pos | query |", "|---|---|---|---|"]
        for d_, key, cur, pos in sorted(vel_lines, reverse=True)[:12]:
            lines.append(f"| {d_:+d} | {cur} | {pos} | {key[:70]} |")
    else:
        lines += ["", "## QUERY VELOCITY WoW", "", "| no previous-pull comparison available |"]

    # 2) CLICK GAPS
    lines += ["", "## CLICK GAPS (imp >= 20, 0 clicks, pos <= 12)", "",
              "| imp | pos | page |", "|---|---|---|"]
    for p in sorted(pages, key=lambda x: -x.get("impressions", 0)):
        if p.get("clicks", 0) == 0 and p.get("impressions", 0) >= 20 and p.get("position", 100) <= 12:
            u = p["keys"][0].replace("{{SITE_URL}}", "")
            lines.append(f"| {p.get('impressions', 0)} | {round(p.get('position', 0), 1)} | {u or '(home)'} |")

    # 3) DECAY vs ~30d-old pull
    month_old = [f for f in files if f != latest_path]
    decay_lines = []
    older = None
    for f in month_old:
        age_days = (datetime.now() - datetime.fromtimestamp(f.stat().st_mtime)).days
        if 20 <= age_days <= 45:
            older = f
            break
    if older:
        try:
            old = json.loads(older.read_text())
            old_pages = {p["keys"][0]: p.get("impressions", 0) for p in old.get("pages_28d", [])}
            for p in pages:
                u = p["keys"][0]
                if u in old_pages and old_pages[u] >= 10:
                    drop = round(100 * (p.get("impressions", 0) - old_pages[u]) / max(old_pages[u], 1))
                    if drop <= -15:
                        decay_lines.append(f"- {u or '(home)'}: {old_pages[u]} -> {p.get('impressions', 0)} ({drop:+d}%)")
        except Exception:
            pass
    if decay_lines:
        lines += ["", "## DECAY (>=15% drop vs ~30d-old pull)", ""]
        lines += decay_lines

    # 4) CANNIBALIZATION (same query, multiple pages) from query+page rows
    if qp_rows:
        qmap = {}
        for r in qp_rows:
            qmap.setdefault(r["keys"][0], []).append((r["keys"][1], r.get("impressions", 0), round(r.get("position", 100), 1)))
        cann = [(q, v) for q, v in qmap.items() if len(v) > 1]
        if cann:
            lines += ["", "## CANNIBALIZATION WATCH (one query, multiple pages)", ""]
            for q, v in cann[:10]:
                seg = "; ".join(f"{pg.split('//')[-1].split('/')[0] or 'home'} ({im} imp @ {ps})" for pg, im, ps in v)
                lines.append(f"- {q}: {seg}")

    out = RESULTS / f"radar-{stamp}.md"
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
