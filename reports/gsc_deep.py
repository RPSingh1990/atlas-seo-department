#!/usr/bin/env python3
"""Deep GSC pull for keyword research: every query, not just the top 25.

The daily pull (gsc_pull.py) keeps 25 queries and 25 pages, which is enough for the
morning brief and too few to plan content from. This one pages through all rows.
Read-only (webmasters.readonly); same token and same request hardening as gsc_pull.py.

Writes seo/results/gsc-deep-<date>.json:
  totals_28d, totals_90d          (single row each)
  queries_28d, queries_90d        every query
  pages_28d                       every page
  query_page_28d                  query + page pairs
  by_date_28d                     one row per day
Usage: python3 gsc_deep.py
"""
import importlib.util
import json
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

_spec = importlib.util.spec_from_file_location("gsc_pull", Path(__file__).with_name("gsc_pull.py"))
gp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gp)

PAGE = 1000
CAP = 5000


def _pull(token, days, dims, row_limit, start_row):
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=days - 1)
    payload = {"startDate": start.isoformat(), "endDate": end.isoformat(), "rowLimit": row_limit, "startRow": start_row}
    if dims:
        payload["dimensions"] = dims
    gp.assert_public(gp.API_HOST)
    req = urllib.request.Request(
        f"https://{gp.API_HOST}{gp.API_PATH}", data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    with gp.no_redirect_opener().open(req, timeout=60) as r:
        return json.loads(r.read().decode())


def pull_all(token, days, dims):
    rows, start = [], 0
    while True:
        got = _pull(token, days, dims, PAGE, start).get("rows", [])
        rows.extend(got)
        if len(got) < PAGE or len(rows) >= CAP:
            return rows
        start += PAGE


def main():
    token = gp.refresh_access_token()
    out = {
        "pulled": date.today().isoformat(),
        "totals_28d": pull_all(token, 28, []),
        "totals_90d": pull_all(token, 90, []),
        "queries_28d": pull_all(token, 28, ["query"]),
        "queries_90d": pull_all(token, 90, ["query"]),
        "pages_28d": pull_all(token, 28, ["page"]),
        "query_page_28d": pull_all(token, 28, ["query", "page"]),
        "by_date_28d": pull_all(token, 28, ["date"]),
    }
    gp.OUT.mkdir(exist_ok=True)
    path = gp.OUT / f"gsc-deep-{out['pulled']}.json"
    path.write_text(json.dumps(out, indent=1))
    for k in ("queries_28d", "queries_90d", "pages_28d", "query_page_28d", "by_date_28d"):
        print(f"{k}: {len(out[k])} rows")
    for k in ("totals_28d", "totals_90d"):
        t = out[k][0] if out[k] else {}
        print(f"{k}: {t.get('clicks', 0)} clicks / {t.get('impressions', 0)} impressions / pos {round(t.get('position', 0), 1)}")
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
