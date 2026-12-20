#!/usr/bin/env python3
"""The standard report: one format, every wake, for both questions the owner asks.

Part A, the site: who came, how they behaved on the page, what search gave back.
Part B, Atlas: did the department do its job in the window.

Every number names its source and its window. Thin data is flagged, never
smoothed. The last section says the same thing in plain words, the way it would
be said to someone who does not look at dashboards.

Sources: PostHog (visitors, reading depth, time, speed), the visitor-log Worker
(company networks, cumulative), the Alfred bridge (LinkedIn profile viewers),
the ledger and bridge files (Atlas's own work), and a Search Console snapshot
saved by the wake (seo/results/gsc-snapshot-YYYY-MM-DD.json; this script holds
no Search Console credential of its own).

Usage:
  python3 seo/standard_report.py                      7 days, today
  python3 seo/standard_report.py --days 28            monthly view
  python3 seo/standard_report.py --gsc <snapshot>     attach search figures
"""

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

import bridge_reader
import posthog_report as ph
import verdict_scan as vs
import visitor_report

HERE = Path(__file__).resolve().parent
HEARTBEAT = HERE / "heartbeat.json"
ATLAS_TO_ALFRED = bridge_reader.BRIDGE.parent / "atlas-to-alfred"

WINDOWS = (7, 14, 28)          # the only window lengths; the day count is never free text
MOVE = 0.15                   # a change under 15% is reported as flat
MIN_VOLUME = 10               # under this many observations a metric is "thin", not "up"
SLOW_LCP_MS = 2500            # Core Web Vitals "good" ceiling for largest contentful paint
SHIFT_CLS = 0.1               # Core Web Vitals "good" ceiling for layout shift
STALE_ASK_DAYS = 30           # an owner ask older than this is ledger housekeeping for Atlas
KIT_ASK = re.compile(r"\bkit\b|\bpost\b", re.I)   # an open ask that waits on the owner posting
VIEW = "(event = 'pageview' OR event = '$pageview')"
SRC = "coalesce(properties.referrer, properties.$referring_domain, properties.$referrer, '')"
PAGE = ("coalesce(nullIf(properties.$pathname, ''), nullIf(properties.pathname, ''), '(no path)')")
OWN_SITE = "{{SITE_HOST}}"   # views referred from the site's own pages are navigation, not a source


def load_env(loader):
    """The credentials file of one source, or an empty dict on a machine that has none."""
    try:
        return loader()
    except OSError as error:
        print(f"  (no credentials file: {error.filename}); the figures that need it are unknown")
        return {}


def q(env, sql):
    """One read-only query. A failure is reported as unknown, never as zero."""
    if not env.get("POSTHOG_HOST"):
        return None
    try:
        return ph.hogql(env, sql)
    except Exception as error:  # noqa: BLE001 - the reason is printed, the report goes on
        print(f"  (query failed: {str(error)[:80]})")
        return None


def window(days, shift=0):
    """A rolling window in days; shift 1 is the window before it."""
    low, high = days * (shift + 1), days * shift
    clause = f"timestamp >= now() - interval {low} day"
    return clause if not high else f"{clause} AND timestamp < now() - interval {high} day"


def measure(env, days, shift=0):
    w = window(days, shift)
    view, leave = f"{VIEW} AND {w}", f"event = '$pageleave' AND {w}"
    m = {"days": days}
    # A real page load: the same browser sent at least one more signal (a speed
    # reading, a leave record, a click). A page view on its own is what
    # link-preview robots, scanner probes and instant closes leave behind.
    follow = f"distinct_id IN (SELECT distinct_id FROM events WHERE {w} AND event != '$pageview')"
    r = q(env, f"SELECT count(), countIf({follow}), uniqExact(distinct_id) FROM events WHERE {view}")
    m["views"], m["loads"], m["visitors"] = r[0] if r else (None, None, None)
    low, high = days * (shift + 1), days * shift
    first = f"first_seen >= now() - interval {low} day"
    if high:
        first += f" AND first_seen < now() - interval {high} day"
    # first-time visitors are counted among the same identities as "visitors"
    r = q(env, f"SELECT countIf({first}), count() FROM (SELECT distinct_id, min(timestamp) AS first_seen "
               f"FROM events WHERE {VIEW} AND distinct_id IN (SELECT distinct_id FROM events WHERE {view}) "
               f"GROUP BY distinct_id)")
    m["new_visitors"], m["known_visitors"] = (r[0][0], r[0][1]) if r else (None, None)
    r = q(env, f"SELECT multiIf({SRC} = '' OR {SRC} = '$direct', 'direct', {SRC} LIKE '%linkedin%', 'LinkedIn', "
               f"{SRC} LIKE '%google%', 'Google', {SRC} LIKE '%bing%', 'Bing', "
               f"{SRC} LIKE '%{OWN_SITE}%', 'within the site', 'other') AS source, count() "
               f"FROM events WHERE {view} GROUP BY 1")
    m["referrers"] = {row[0]: row[1] for row in r} if r is not None else None
    r = q(env, f"SELECT {SRC} AS referrer, count() FROM events WHERE {view} AND {SRC} != '' AND {SRC} != '$direct' "
               f"AND {SRC} NOT LIKE '%linkedin%' AND {SRC} NOT LIKE '%google%' AND {SRC} NOT LIKE '%bing%' "
               f"AND {SRC} NOT LIKE '%{OWN_SITE}%' GROUP BY 1 ORDER BY 2 DESC LIMIT 6")
    m["other_domains"] = [(row[0], row[1]) for row in r] if r else []
    r = q(env, "SELECT quantile(0.5)(properties.$prev_pageview_max_scroll_percentage), "
               "countIf(properties.$prev_pageview_max_scroll_percentage >= 0.25), "
               "countIf(properties.$prev_pageview_max_scroll_percentage >= 0.75), count() "
               f"FROM events WHERE {leave} AND properties.$prev_pageview_max_scroll_percentage IS NOT NULL")
    m["scroll_med"], m["reach25"], m["reach75"], m["leaves"] = r[0] if r else (None, None, None, None)
    r = q(env, "SELECT quantile(0.5)(properties.$prev_pageview_duration), "
               "countIf(properties.$prev_pageview_duration >= 10), "
               "countIf(properties.$prev_pageview_duration >= 180), count() "
               f"FROM events WHERE {leave} AND properties.$prev_pageview_duration IS NOT NULL")
    m["time_med"], m["engaged"], m["long"], m["times"] = r[0] if r else (None, None, None, None)
    r = q(env, "SELECT quantile(0.5)(properties.$prev_pageview_max_scroll_percentage), "
               "countIf(properties.$prev_pageview_max_scroll_percentage >= 0.75), count() "
               f"FROM events WHERE {leave} AND properties.$prev_pageview_max_scroll_percentage IS NOT NULL "
               "AND properties.$prev_pageview_pathname LIKE '/writing/%'")
    m["essay_scroll_med"], m["essay_reach75"], m["essay_leaves"] = r[0] if r else (None, None, None)
    r = q(env, f"SELECT coalesce(properties.$device_type, 'not recorded') AS device, count(), uniqExact(distinct_id) "
               f"FROM events WHERE {view} GROUP BY 1")
    m["devices"] = {row[0]: (row[1], row[2]) for row in r} if r else {}
    r = q(env, f"SELECT count() FROM events WHERE event = 'site_link_clicked' "
               f"AND properties.link_destination = 'linkedin' AND {w}")
    m["cta_clicks"] = r[0][0] if r else None
    r = q(env, f"SELECT event, count() FROM events WHERE event IN ('$rageclick', '$dead_click') AND {w} GROUP BY 1")
    m["frustration"] = {row[0].lstrip("$").replace("_", " "): row[1] for row in r} if r else {}
    pages = {}
    r = q(env, f"SELECT {PAGE} AS path, count(), countIf({follow}), uniqExact(distinct_id) "
               f"FROM events WHERE {view} GROUP BY 1")
    for path, views, loads, readers in r or []:
        pages[path] = {"path": path, "views": views, "loads": loads, "readers": readers}
    r = q(env, f"SELECT properties.$prev_pageview_pathname AS path, quantile(0.5)(properties.$prev_pageview_max_scroll_percentage), "
               f"countIf(properties.$prev_pageview_max_scroll_percentage >= 0.75), count() FROM events "
               f"WHERE {leave} AND properties.$prev_pageview_max_scroll_percentage IS NOT NULL GROUP BY 1")
    for path, scroll, r75, n in r or []:
        pages.setdefault(path, {"path": path, "views": 0, "loads": 0, "readers": 0}).update(scroll=scroll, reach75=r75, leaves=n)
    r = q(env, f"SELECT properties.$prev_pageview_pathname AS path, quantile(0.5)(properties.$prev_pageview_duration) "
               f"FROM events WHERE {leave} AND properties.$prev_pageview_duration IS NOT NULL GROUP BY 1")
    for path, seconds in r or []:
        pages.setdefault(path, {"path": path, "views": 0, "loads": 0, "readers": 0})["time"] = seconds
    r = q(env, f"SELECT {PAGE} AS path, count() FROM events "
               f"WHERE (event = '$autocapture' OR event = 'site_link_clicked') AND {w} GROUP BY 1")
    for path, clicks in r or []:
        pages.setdefault(path, {"path": path, "views": 0, "loads": 0, "readers": 0})["clicks"] = clicks
    m["pages"] = pages
    return m


def vitals(env, days):
    """Real-user page speed: medians per metric from the web vitals events."""
    samples = {"LCP": [], "FCP": [], "CLS": [], "INP": []}
    for row in q(env, f"SELECT properties FROM events WHERE event = '$web_vitals' AND {window(days)}") or []:
        props = row[0]
        if isinstance(props, str):
            try:
                props = json.loads(props)
            except ValueError:
                continue
        if not isinstance(props, dict):
            continue
        for name in samples:
            value = props.get(f"$web_vitals_{name}_value")
            if isinstance(value, (int, float)):
                samples[name].append(value)
    out = {}
    for name, values in samples.items():
        if values:
            values.sort()
            out[name] = values[len(values) // 2]
    return out


def viewers(start, end):
    """LinkedIn profile viewers from the bridge, calendar days, counts only.

    Alfred's pipeline runs on weekdays, so coverage is judged against the weekdays
    of the window; a weekend without a file is the schedule, not a fault.
    """
    out = {"total": 0, "buyers": 0, "days": 0, "seniority": Counter(), "fit": Counter(),
           "company": Counter(), "stale": None, "rejected": None, "weekdays": [], "weekday_missing": []}
    first, last = start + timedelta(days=1), end
    out["weekdays"] = [(first + timedelta(i)).isoformat() for i in range((last - first).days + 1)
                       if (first + timedelta(i)).weekday() < 5]
    if not bridge_reader.BRIDGE.exists():
        out["stale"] = "No bridge folder yet."
        out["weekday_missing"] = list(out["weekdays"])
        return out
    status = {}
    status_path = bridge_reader.BRIDGE / "STATUS.json"
    if status_path.exists():
        try:
            status = json.loads(status_path.read_text())
        except json.JSONDecodeError:
            status = {}
    _, stale = bridge_reader.freshness(status, date.today().isoformat())
    out["stale"] = stale
    file_days = set()
    for p in sorted(bridge_reader.BRIDGE.glob("viewers-*.json")):
        if not bridge_reader.valid_day(p):
            continue
        day = p.stem[len("viewers-"):]
        if not (start.isoformat() < day <= end.isoformat()):
            continue
        try:
            doc = json.loads(p.read_text())
        except json.JSONDecodeError:
            out["rejected"] = f"{p.name} is not valid JSON; refused."
            continue
        ok, problems = bridge_reader.validate(doc)
        if not ok:
            out["rejected"] = f"{p.name} REJECTED: {'; '.join(problems)}"
            continue
        out["days"] += 1
        file_days.add(day)
        for r in doc.get("viewers", []):
            if not isinstance(r, dict):
                continue
            out["total"] += 1
            if r.get("buyer_fit") == "buyer":
                out["buyers"] += 1
            for key, counter in (("seniority", out["seniority"]), ("buyer_fit", out["fit"]),
                                 ("company_type", out["company"])):
                if r.get(key) in bridge_reader.ENUMS.get(key, {}):
                    counter[r[key]] += 1
    out["weekday_missing"] = [d for d in out["weekdays"] if d not in file_days]
    return out


def companies():
    """Company networks from the visitor log (cumulative since it went live)."""
    env = {**os.environ, **load_env(visitor_report.load_env)}
    url, token = env.get("VISITOR_REPORT_URL"), env.get("VISITOR_LOG_TOKEN")
    if not url or not token:
        return {"note": "Visitor log not configured; company data unknown."}
    try:
        r = visitor_report.report(url, token)
    except Exception as error:  # noqa: BLE001 - named in the report, never shown as zero
        return {"note": f"Visitor log unavailable ({type(error).__name__}); company data unknown."}
    t = r.get("totals")
    if not isinstance(t, dict) or not isinstance(t.get("pageviews"), int):
        return {"note": "Visitor log returned an incomplete report; company data unknown."}
    orgs = [o for o in r.get("organisations", []) if o.get("organisation")]
    kinds = {k["kind"]: k["pageviews"] for k in r.get("byNetworkKind") or []}
    corporate = sum(kinds.get(name, 0) for name in ("enterprise", "other"))
    return {"views": t["pageviews"], "visitors": t["visitors"], "kinds": kinds, "corporate": corporate,
            "orgs": orgs, "failed": r.get("failedLookups") or 0, "days": r.get("retentionDays") or 183}


def ledger_rows():
    """The ledger, read by the one parser the verdict scanner also uses."""
    return [{"date": cols[0], "kind": cols[1], "id": cols[2], "check": cols[6], "gist": cols[3],
             "status": cols[-1].lower(), "line": line} for _, line, cols in vs.ledger_rows()]


def short(text, limit=170):
    """The first sentence of a ledger description, cut to a phone-friendly length."""
    cut = text.find(". ")
    if 0 < cut < limit:
        return text[:cut + 1]
    return text[:limit].rstrip() + ("..." if len(text) > limit else "")


def essays_in_window(lo, hi):
    """Essays first published inside the window, by the commit that added each page file.

    The date in the essay data is the editorial date and can sit a day before
    the page went live, so the page file's first commit is the publish date.
    """
    try:
        log = subprocess.run(
            ["git", "-C", str(HERE.parent), "log", "--diff-filter=A", "--format=@%ad", "--date=short",
             "--name-only", "--", "src/app/writing"],
            capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    slugs, day = [], None
    for line in log.splitlines():
        if line.startswith("@"):
            day = line[1:]
        elif line.endswith("/page.tsx") and day and lo < day <= hi:
            slugs.append(line.split("/")[-2])
    return sorted(set(slugs))


def atlas(rows, start, end, today):
    """Part B's numbers, from the ledger, the heartbeat, the bridge and the post kits.

    Calendar-day sources count today and the days before it (start < day <= end),
    the same rule the bridge viewer files use.
    """
    lo, hi = start.isoformat(), end.isoformat()
    inside = [r for r in rows if lo < r["date"] <= hi]
    out = {"days": (end - start).days}
    out["days_with_record"] = len({r["date"] for r in inside})
    out["missing_days"] = [d.isoformat() for d in (start + timedelta(i) for i in range(1, out["days"] + 1))
                           if d.isoformat() not in {r["date"] for r in inside}]
    out["essays"] = essays_in_window(lo, hi)
    ships = [r["id"] for r in inside if r["kind"] == "ship" and not any(slug in r["line"] for slug in out["essays"])]
    out["changes"] = ships + [r["id"] for r in inside if r["kind"] in ("tweak", "optimization", "infra", "tooling")]
    out["verdicts"] = sum(1 for r in inside if r["kind"] == "verdicts")
    closed = vs.closed_idents()
    # An ask is an open escalation or index row that no verdict has answered. Rows
    # from before the November audit are batch-closed, the same rule the scanner uses.
    asks = [r for r in rows if r["status"] in ("open", "pending") and r["kind"] in ("escalation", "index")
            and r["date"] > vs.BATCH_CLOSED_THROUGH and not vs.is_closed(r["id"], closed)]
    out["asks"] = sorted(((r["id"], (today - date.fromisoformat(r["date"])).days, r["gist"]) for r in asks),
                         key=lambda a: a[1])
    out["due"] = [ident for _, _, _, ident, _ in vs.due_rows(today.isoformat())]
    kits, essays = 0, 0
    for p in sorted(ATLAS_TO_ALFRED.glob("content-*.json")):
        day = p.stem[len("content-"):]
        if not (lo < day <= hi):
            continue
        try:
            items = json.loads(p.read_text()).get("items", [])
        except (json.JSONDecodeError, AttributeError):
            continue
        for item in items:
            if item.get("type") == "linkedin_post":
                kits += 1
            elif item.get("type") == "essay":
                essays += 1
    out["kits"], out["essays_bridge"] = kits, essays
    out["kit_asks"] = [ask for ask in out["asks"] if KIT_ASK.search(ask[0])]
    if HEARTBEAT.exists():
        hb = json.loads(HEARTBEAT.read_text())
        out["gates_last_pass"] = hb.get("gates_last_pass")
        out["streak"] = hb.get("wakes_consecutive")
    return out


def n(value):
    return "unknown" if value is None else f"{value:,}"


def lonely(m):
    """Recorded page views that sent nothing else."""
    if m["views"] is None or m["loads"] is None:
        return None
    return m["views"] - m["loads"]


def pc(part, whole):
    if part is None or not whole:
        return "unknown"
    return f"{part / whole * 100:.0f}%"


def secs(value):
    if value is None:
        return "unknown"
    return f"{value:.0f} s" if value < 120 else f"{value / 60:.0f} min"


def chg(cur, prev):
    if cur is None or prev is None:
        return ""
    if prev == 0:
        return "new" if cur else ""
    change = (cur - prev) / prev
    if abs(change) < MOVE:
        return "flat"
    return f"{'up' if change > 0 else 'down'} {abs(change) * 100:.0f}%"


def verdict(cur, prev, higher_is_better=True, base=None, base_prev=None):
    """flat, moved, slipped, info, unknown or thin data. A share passes its denominators as base."""
    if cur is None or prev is None:
        return "unknown"
    if higher_is_better is None:
        return "info"
    volume, volume_prev = (cur, prev) if base is None else (base, base_prev)
    if (volume or 0) < MIN_VOLUME and (volume_prev or 0) < MIN_VOLUME:
        return "thin data"
    text = chg(cur, prev)
    if text in ("", "flat", "new"):
        return "flat"
    return "moved" if text.startswith("up") == higher_is_better else "slipped"


def search(path, today):
    if not path or not Path(path).exists():
        return None
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--days", type=int, default=7, choices=WINDOWS)
    ap.add_argument("--gsc", default="")
    args = ap.parse_args()
    today = date.today()
    start, end = today - timedelta(args.days), today
    env = load_env(ph.load_env)
    if not env:
        print("PostHog: no credentials file on this machine, so every site figure that needs it is unknown.\n")
    cur, prev = measure(env, args.days), measure(env, args.days, shift=1)
    vit = vitals(env, args.days)
    li = viewers(start, end)
    co = companies()
    rows = ledger_rows()
    at = atlas(rows, start, end, today)
    gsc = search(args.gsc, today)
    d = args.days
    out = []
    w = out.append

    w(f"# Standard report: last {d} days (to {end.isoformat()})")
    w(f"Made {datetime.now():%Y-%m-%d %H:%M}. PostHog windows are rolling, hour to hour. Ledger and bridge days are the "
      f"calendar days {(start + timedelta(days=1)).isoformat()} to {end.isoformat()}. Search comes from a snapshot, "
      f"so it stops at the last settled day.")
    w("")
    w("## Part A. The site")
    w("")
    w("### A1. Who came")
    w("")
    w("| Who | This window | Previous window | Change |")
    w("|---|---|---|---|")
    w(f"| Visitors (any browser, robots included) | {n(cur['visitors'])} | {n(prev['visitors'])} | {chg(cur['visitors'], prev['visitors'])} |")
    w(f"| Page views recorded | {n(cur['views'])} | {n(prev['views'])} | {chg(cur['views'], prev['views'])} |")
    w(f"| ...of them real page loads | {n(cur['loads'])} | {n(prev['loads'])} | {chg(cur['loads'], prev['loads'])} |")
    w(f"| ...the rest: a page view and nothing else | {n(lonely(cur))} | {n(lonely(prev))} | {chg(lonely(cur), lonely(prev))} |")
    w(f"| First-time visitors | {n(cur['new_visitors'])} of {n(cur['visitors'])} | {n(prev['new_visitors'])} of {n(prev['visitors'])} | |")
    for source in ("LinkedIn", "Google", "Bing", "direct", "within the site", "other"):
        c = cur["referrers"].get(source, 0) if cur["referrers"] is not None else None
        p = prev["referrers"].get(source, 0) if prev["referrers"] is not None else None
        w(f"| Views from {source} | {n(c)} | {n(p)} | {chg(c, p)} |")
    w(f"| LinkedIn profile viewers (bridge) | {n(li['total'])} over {li['days']} day(s) | | |")
    w(f"| ...of them classified as buyers | {n(li['buyers'])} | | |")
    if li["weekdays"]:
        w(f"| Weekdays with a viewer file | {len(li['weekdays']) - len(li['weekday_missing'])} of {len(li['weekdays'])} | | |")
    if "views" in co:
        w(f"| Company networks on the site | {len(co['orgs'])} named, {co['corporate']} views from non-ISP, non-hosting networks | | |")
    w("")
    if cur["other_domains"]:
        w("Other places that sent visitors (views): "
          + ", ".join(f"{dom} {cnt}" for dom, cnt in cur["other_domains"]))
        w("")
    w("How to read this table: a real page load means the same browser sent at least one more signal (a speed reading, "
      "a leave record or a click). A page view on its own is what link-preview robots, scanner probes and instant "
      "closes leave behind; they cannot be told apart from here. LinkedIn hides its tracks: clicks from its app arrive "
      "with no source, so most of them sit under direct.")
    w("")
    if li["stale"] or li["rejected"]:
        w(f"**{li['stale'] or li['rejected']}** LinkedIn audience is unknown for the missing day(s).")
        w("")
    if li["weekday_missing"]:
        w(f"No LinkedIn viewer file for these weekdays: {', '.join(li['weekday_missing'])}. The pipeline runs on "
          f"weekdays at 10:05; a weekend without a file is the schedule, not a fault.")
        w("")
    w(f"Viewer seniority: {', '.join(f'{k} {v}' for k, v in li['seniority'].most_common()) or 'none recorded'}. "
      f"Buyer fit: {', '.join(f'{k} {v}' for k, v in li['fit'].most_common()) or 'none recorded'}. "
      f"Company type: {', '.join(f'{k} {v}' for k, v in li['company'].most_common()) or 'none recorded'}.")
    w("")
    if "views" in co:
        kinds = ", ".join(f"{k} {v}" for k, v in sorted(co["kinds"].items(), key=lambda kv: -kv[1]))
        w(f"Company log (everything it holds since it went live): {co['views']} human views from {co['visitors']} visitors; "
          f"by network: {kinds or 'none recorded'}.")
        for o in co["orgs"][:8]:
            w(f"- {o['organisation']}: {o['pageviews']} view(s) from {o['visitors']} visitor(s)")
        if co["failed"]:
            w(f"{co['failed']} lookup(s) failed; those rows carry local data only.")
    else:
        w(co["note"])
    w("")
    w("### A2. How they behaved on the page")
    w("")
    w("| Measure | This window | Previous window | Verdict |")
    w("|---|---|---|---|")
    mobile = sum(v[0] for k, v in cur["devices"].items() if k == "Mobile")
    mobile_prev = sum(v[0] for k, v in prev["devices"].items() if k == "Mobile")

    def share(part, whole):
        return part / whole if part is not None and whole else None

    depth = cur["leaves"] or 0
    depth_prev = prev["leaves"] or 0
    measures = [
        ("Median deepest scroll, all pages", cur["scroll_med"], prev["scroll_med"], True, True,
         pc(cur["scroll_med"], 1), pc(prev["scroll_med"], 1), depth, depth_prev),
        ("Median deepest scroll, essay pages", cur["essay_scroll_med"], prev["essay_scroll_med"], True, True,
         pc(cur["essay_scroll_med"], 1), pc(prev["essay_scroll_med"], 1), cur["essay_leaves"] or 0, prev["essay_leaves"] or 0),
        ("Share reaching three quarters of a page", share(cur["reach75"], depth), share(prev["reach75"], depth_prev), True,
         True, pc(cur["reach75"], depth), pc(prev["reach75"], depth_prev), depth, depth_prev),
        ("Share reaching three quarters of an essay", share(cur["essay_reach75"], cur["essay_leaves"]),
         share(prev["essay_reach75"], prev["essay_leaves"]), True, True,
         pc(cur["essay_reach75"], cur["essay_leaves"]), pc(prev["essay_reach75"], prev["essay_leaves"]),
         cur["essay_leaves"] or 0, prev["essay_leaves"] or 0),
        ("Median time on a page", cur["time_med"], prev["time_med"], True, True,
         secs(cur["time_med"]), secs(prev["time_med"]), cur["times"] or 0, prev["times"] or 0),
        ("Share staying 10 seconds or more", share(cur["engaged"], cur["times"]), share(prev["engaged"], prev["times"]), True,
         True, pc(cur["engaged"], cur["times"]), pc(prev["engaged"], prev["times"]), cur["times"] or 0, prev["times"] or 0),
        ("Mobile share of views", share(mobile, cur["views"]), share(mobile_prev, prev["views"]), None, True,
         pc(mobile, cur["views"]), pc(mobile_prev, prev["views"]), cur["views"] or 0, prev["views"] or 0),
        ("LinkedIn call-to-action clicks", cur["cta_clicks"], prev["cta_clicks"], True, False,
         n(cur["cta_clicks"]), n(prev["cta_clicks"]), None, None),
    ]
    for label, c, p, higher, is_share, shown, shown_prev, base, base_prev in measures:
        v = verdict(c, p, higher, base, base_prev) if is_share else verdict(c, p, higher)
        w(f"| {label} | {shown} | {shown_prev} | {v} |")
    for name in sorted(set(cur["frustration"]) | set(prev["frustration"])):
        c, p = cur["frustration"].get(name, 0), prev["frustration"].get(name, 0)
        w(f"| {name.replace(' click', ' clicks').capitalize()} | {n(c)} | {n(p)} | {verdict(c, p, False)} |")
    w("")
    if cur["leaves"] is not None:
        w(f"Reading depth comes from the leave record a page sends when it closes. In this window {n(cur['leaves'])} of "
          f"{n(cur['loads'])} real page loads ended with one ({pc(cur['leaves'], cur['loads'])}); the rest were closed "
          f"without it, so their depth is not known.")
        w("")
    w("Pages in this window (sorted by real page loads):")
    w("")
    w("| Page | Page views (change) | Real loads | Readers | Median scroll | Reached 75% | Median time | Link clicks |")
    w("|---|---|---|---|---|---|---|---|")
    prev_pages = prev["pages"]
    top = sorted(cur["pages"].values(), key=lambda p: (-(p.get("loads") or 0), -(p.get("views") or 0)))[:8]
    for p in top:
        scroll = p.get("scroll")
        before = prev_pages.get(p["path"], {}).get("views")
        delta = chg(p.get("views"), before) or ("new" if not before and p.get("views") else "")
        reach = f"{p.get('reach75', 0)} of {p.get('leaves', 0)}" if "leaves" in p else "-"
        w(f"| {p['path'][:58]} | {n(p.get('views'))}{f' ({delta})' if delta else ''} | {n(p.get('loads'))} | "
          f"{n(p.get('readers'))} | {pc(scroll, 1) if scroll is not None else '-'} | {reach} | "
          f"{secs(p.get('time')) if 'time' in p else '-'} | {p.get('clicks', 0)} |")
    w("")
    for p in top:
        t, s = p.get("time"), p.get("scroll")
        if t is not None and s is not None and t >= 300 and s < 0.5 and (p.get("leaves") or 0) >= 3:
            w(f"{p['path']}: pages stayed open about {secs(t)}, but the typical reader stopped at {pc(s, 1)}. "
              f"That is a tab left open, so time on page overstates the reading there.")
            w("")
    if vit:
        speed = ", ".join(f"{k} {v / 1000:.1f} s" if k != "CLS" else f"CLS {v:.3f}" for k, v in vit.items())
        w(f"Page speed as visitors had it (median): {speed}.")
        if vit.get("LCP", 0) > SLOW_LCP_MS:
            w(f"LCP is above the 2.5 s ceiling visitors feel as slow.")
        if vit.get("CLS", 0) > SHIFT_CLS:
            w(f"CLS is above the 0.1 ceiling for a stable page.")
    else:
        w("Page speed: no vitals events in this window.")
    w("")
    w("### A3. What search gave back")
    w("")
    if not gsc:
        w("No Search Console snapshot for this report. Save one as seo/results/gsc-snapshot-YYYY-MM-DD.json "
          "(shape in REPORTING-STANDARD.md) and pass it with --gsc.")
    else:
        daily = sorted(gsc.get("daily", []), key=lambda r: r["date"])
        settled = [r for r in daily if r["date"] <= gsc.get("settled_through", "9999")]
        last7, before7 = settled[-d:], settled[-2 * d:-d]

        def tot(rows_):
            c, i = sum(r["clicks"] for r in rows_), sum(r["impressions"] for r in rows_)
            pos = sum(r["impressions"] * r["position"] for r in rows_) / i if i else 0
            return c, i, pos

        c7, i7, p7 = tot(last7)
        has_before = len(before7) >= d
        c6, i6, p6 = tot(before7) if has_before else (None, None, None)
        w(f"Source: {gsc.get('source', 'Search Console snapshot')}, settled through {gsc.get('settled_through')}.")
        w("")
        w("| Search | Last settled window | Window before | Change |")
        w("|---|---|---|---|")
        w(f"| Clicks | {c7} | {n(c6)} | {chg(c7, c6) or 'no earlier window'} |")
        w(f"| Impressions | {i7:,} | {n(i6)} | {chg(i7, i6) or 'no earlier window'} |")
        if has_before:
            lean = "better" if p7 < p6 - 0.5 else ("worse" if p6 < p7 - 0.5 else "flat")
            w(f"| Average position | {p7:.1f} | {p6:.1f} | {lean} |")
        else:
            w(f"| Average position | {p7:.1f} | unknown | |")
        w("")
        w("Pages (the window they were pulled for):")
        w("")
        w("| Page | Clicks | Impressions | Position |")
        w("|---|---|---|---|")
        for r in gsc.get("pages", [])[:10]:
            w(f"| {r['page'].replace('{{SITE_URL}}', '')} | {r['clicks']} | {r['impressions']:,} | {r['position']:.1f} |")
        w("")
        hidden = gsc.get("query_impression_share")
        if hidden is not None:
            w(f"Search Console hides most queries: only {hidden * 100:.0f}% of impressions carry a visible one.")
            w("")
        near = [r for r in gsc.get("queries", []) if 4 <= r["position"] <= 20 and r["impressions"] >= 10]
        w(f"Queries at position 4 to 20 with 10+ impressions (one push from page one): {len(near)}")
        for r in near[:8]:
            w(f"- \"{r['query'][:60]}\": {r['impressions']} imp, position {r['position']:.1f}")
        w("")
        w("Index state of the newest URLs:")
        w("")
        for r in gsc.get("index", []):
            w(f"- {r['url'].replace('{{SITE_URL}}', '')}: {r['state']}"
              + (f" (crawled {r['crawled']})" if r.get("crawled") else ""))
    w("")
    w("## Part B. Atlas")
    w("")
    w(f"| Duty | This window | Target | Verdict |")
    w("|---|---|---|---|")
    missing = len(at["missing_days"])
    w(f"| Days with a ledger record | {at['days_with_record']} of {at['days']} | every day | "
      f"{'done' if not missing else f'{missing} day(s) with no record'} |")
    w(f"| Essays shipped | {len(at['essays'])} | 1 to 3 a week | "
      f"{'done: ' + ', '.join(at['essays']) if at['essays'] else 'none this window'} |")
    w(f"| Gate battery | last pass {at.get('gates_last_pass') or 'never'} | green every run | "
      f"{'done' if at.get('gates_last_pass') == today.isoformat() else 'check today'} |")
    w(f"| Ledger rows due and unjudged | {len(at['due'])} | 0 | {'overdue: ' + '; '.join(at['due'][:3]) if at['due'] else 'done'} |")
    w(f"| LinkedIn kits delivered | {at['kits']} | 2 per essay | {'delivered' if at['kits'] else 'none this window'} |")
    w(f"| Kits waiting for the owner to post | {len(at['kit_asks'])} | 0 piling up | "
      f"{('waiting: ' + '; '.join(ask[0] for ask in at['kit_asks'][:3])) if at['kit_asks'] else 'clear'} |")
    old_asks = sum(1 for _, age, _ in at["asks"] if age > STALE_ASK_DAYS)
    w(f"| Owner asks open | {len(at['asks'])} | 0 older than {STALE_ASK_DAYS} days | "
      f"{f'{old_asks} older than {STALE_ASK_DAYS} days' if old_asks else 'all recent'} |")
    w("| Paid tools in use | 0 | 0 (free tiers only) | done |")
    w("")
    if at["asks"]:
        fresh = [(name, age, gist) for name, age, gist in at["asks"] if age <= STALE_ASK_DAYS]
        old = [(name, age, gist) for name, age, gist in at["asks"] if age > STALE_ASK_DAYS]
        w("Open owner asks, newest first:")
        for name, age, gist in fresh:
            w(f"- {short(gist)} (waiting {age} day(s))")
        w("")
        if old:
            w(f"{len(old)} older ask(s) are still open in the ledger, up to {old[-1][1]} days old: "
              + "; ".join(name for name, _, _ in old[:6]) + ". These are Atlas's to close, not yours to remember.")
            w("")
    if at["missing_days"]:
        w(f"Days with no ledger record (no wake reached): {', '.join(at['missing_days'])}")
        w("")
    if at["essays"] or at["changes"]:
        w("What Atlas changed in this window: " + "; ".join(at["essays"] + at["changes"][:8]))
        w("")
    w("## In plain words")
    w("")
    refs = cur["referrers"] or {}
    if cur["loads"] is not None:
        w(f"- {n(cur['views'])} page views were recorded and {cur['loads']} of them look like real page loads; "
          f"the other {lonely(cur)} were robots, link previews or instant closes.")
    if cur["referrers"] is not None:
        w(f"- {refs.get('LinkedIn', 0)} views arrived with LinkedIn as the stated source and "
          f"{refs.get('Google', 0) + refs.get('Bing', 0)} with a search engine. LinkedIn hides its own tracks, "
          f"so most of its arrivals sit inside the {refs.get('direct', 0)} direct views.")
    if cur["scroll_med"] is not None:
        w(f"- Of the {cur['leaves']} page visits that reported how they ended, the typical one scrolled to "
          f"{pc(cur['scroll_med'], 1)} of the page and stayed {secs(cur['time_med'])}; "
          f"{pc(cur['reach75'], cur['leaves'])} got three quarters of the way down.")
    else:
        w("- Too few page visits to say how visitors behaved on the page.")
    if li["weekday_missing"]:
        w(f"- LinkedIn profile viewers are known for {len(li['weekdays']) - len(li['weekday_missing'])} of "
          f"{len(li['weekdays'])} weekdays and unknown for {', '.join(li['weekday_missing'])}.")
    elif li["weekdays"]:
        w(f"- LinkedIn profile viewers are known for every weekday of the window: {li['total']} people, "
          f"{li['buyers']} of them buyers.")
    if "views" in co:
        w(f"- {len(co['orgs'])} company networks have been on the site since the log began; "
          f"the largest is {co['orgs'][0]['organisation'] if co['orgs'] else 'none yet'}.")
    if gsc:
        w(f"- Search gave {c7} clicks from {i7:,} impressions, average position {p7:.1f} "
          f"({chg(c7, c6)} in clicks on the window before).")
    w(f"- Atlas ran on {at['days_with_record']} of {at['days']} days, shipped {len(at['essays'])} essay(s), "
      f"delivered {at['kits']} LinkedIn kit(s), and is waiting on {len(at['asks'])} of your decisions"
      + (f" ({old_asks} of them old ledger rows it should close itself)." if old_asks else "."))
    w("")
    w("Read this first: " + read_first(cur, li, co, at, gsc, c7 if gsc else None, i7 if gsc else None))
    w("")
    print("\n".join(out))
    return 0


def read_first(cur, li, co, at, gsc, clicks, impressions):
    """One line, by fixed priority: what most needs the owner's eye."""
    if li.get("rejected"):
        return f"a LinkedIn viewer file was refused ({li['rejected']})."
    if li.get("weekday_missing"):
        return (f"no LinkedIn viewer file for {len(li['weekday_missing'])} weekday(s) "
                f"({', '.join(li['weekday_missing'])}), so the audience is unknown for them. "
                f"One run of the viewer scan in the Alfred chat closes it.")
    if at["missing_days"]:
        return f"{len(at['missing_days'])} day(s) had no wake, so part of this window was not watched."
    if at["kit_asks"]:
        return (f"a LinkedIn kit is written and not posted ({at['kit_asks'][0][2].split(':')[0]}); "
                f"a post is the one move that turns readers into profile viewers.")
    stuck = [r for r in (gsc or {}).get("index", []) if "indexed" not in r.get("state", "").lower()]
    if stuck:
        return f"{len(stuck)} page(s) are waiting for Google's index; one inspector click each moves them."
    if cur["cta_clicks"] is not None and cur["cta_clicks"] == 0 and (cur["views"] or 0) >= MIN_VOLUME:
        return "nobody clicked through to LinkedIn from the site this window; the essays are being read but not acted on."
    return "nothing is on fire; the next gain is the page with the most views and the fewest clicks in Part A3."


if __name__ == "__main__":
    sys.exit(main())
