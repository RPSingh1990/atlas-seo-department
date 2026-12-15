#!/usr/bin/env python3
"""How readers actually read: device, scroll depth, time on page and page speed.

Owner order 2026-12-03: "do you have a better understanding of use, what device is
being used, mobile or web, what is the scroll depth, how much time, the dwell time...
Figure it out." Data comes from the official PostHog browser library, live on the
site since 2026-12-03 (commit 1b5982b). Before that date the site sent a bare
pageview with none of these fields, so every number below starts from zero then.

Queries go through posthog_report.hogql (the department's vetted, read-only path).
Reads: pageviews and visitors by device type; by operating system and browser; by
referrer; per essay, the median of each reader's deepest scroll, how many reached
a quarter and three quarters, the median time a page stayed open, how many stayed
10 seconds or more (GA4's "engaged" bar), and links clicked; real-user page speed.

Usage: python3 seo/engagement_report.py [days]   (default 7)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import posthog_report as ph  # noqa: E402


def rows(env, sql):
    """One read-only query. A failure prints its reason; it never prints a blank success."""
    try:
        return ph.hogql(env, sql)
    except Exception as error:
        print(f"  (query failed: {str(error)[:90]})")
        return []


def pct(part, whole):
    return f"{part / whole * 100:.0f}%" if whole else "0%"


def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    env = ph.load_env()
    window = f"timestamp >= now() - interval {days} day"
    view = f"(event = 'pageview' OR event = '$pageview') AND {window}"
    leave = f"event = '$pageleave' AND {window}"
    instrumented = "properties.$device_type IS NOT NULL"

    print(f"## How readers behave (last {days} days, PostHog browser library)")
    # One grouped query gives the totals and the device split together. A bare
    # count() on a sparse column came back 0 while the grouped form found the
    # rows, so nothing here relies on the bare form.
    by_device = rows(env, f"""
        SELECT coalesce(properties.$device_type, 'not recorded'), count(), countDistinct(distinct_id)
        FROM events WHERE {view} GROUP BY 1 ORDER BY 2 DESC""")
    views = sum(r[1] for r in by_device)
    measured = sum(r[1] for r in by_device if r[0] != "not recorded")
    print(f"Pageviews: {views}; with device data: {measured} ({pct(measured, views)}). "
          f"Views without device data are from before the library went live on 3 December.")

    print("\nDevice (views, visitors, share of views with device data):")
    for device, n, visitors in by_device:
        share = pct(n, measured) if device != "not recorded" else pct(n, views)
        print(f"  {device:<15} {n:>4} views  {visitors:>3} visitors  {share}")

    if measured:
        print("\nOperating system and browser (views):")
        for os_name, browser, n in rows(env, f"""
            SELECT coalesce(properties.$os, 'unknown'), coalesce(properties.$browser, 'unknown'), count()
            FROM events WHERE {view} AND {instrumented}
            GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 6"""):
            print(f"  {n:>4}  {os_name} / {browser}")

        print("\nWhere they came from (views with device data):")
        for source, n in rows(env, f"""
            SELECT multiIf(properties.$referring_domain LIKE '%linkedin%', 'LinkedIn',
                           properties.$referring_domain LIKE '%google%', 'Google',
                           properties.$referring_domain LIKE '%bing%', 'Bing',
                           properties.$referring_domain = '' OR properties.$referring_domain IS NULL,
                           'direct or in-app', 'other') AS source,
                   count()
            FROM events WHERE {view} AND {instrumented}
            GROUP BY 1 ORDER BY 2 DESC"""):
            print(f"  {n:>4}  {source}")

    print("\nPer page (pages left in the window). Scroll is the median of each reader's deepest")
    print("scroll; reach25 and reach75 count readers who got that far; time is the median seconds")
    print("a page stayed open; engaged counts pages open 10 seconds or more; clicks are links pressed.")
    scroll = {r[0]: r[1:] for r in rows(env, f"""
        SELECT properties.$prev_pageview_pathname AS path,
               count() AS leaves,
               quantile(0.5)(properties.$prev_pageview_max_scroll_percentage) AS scroll_med,
               countIf(properties.$prev_pageview_max_scroll_percentage >= 0.25) AS reach25,
               countIf(properties.$prev_pageview_max_scroll_percentage >= 0.75) AS reach75
        FROM events WHERE {leave} AND properties.$prev_pageview_max_scroll_percentage IS NOT NULL
        GROUP BY 1""")}
    times = {r[0]: r[1:] for r in rows(env, f"""
        SELECT properties.$prev_pageview_pathname AS path,
               quantile(0.5)(properties.$prev_pageview_duration) AS time_med,
               countIf(properties.$prev_pageview_duration >= 10) AS engaged,
               count() AS leaves
        FROM events WHERE {leave} AND properties.$prev_pageview_duration IS NOT NULL
        GROUP BY 1""")}
    clicks = {r[0]: r[1] for r in rows(env, f"""
        SELECT properties.$pathname AS path, count()
        FROM events WHERE (event = '$autocapture' OR event = 'site_link_clicked') AND {window}
        GROUP BY 1""")}
    print("  page                                 leaves  scroll  reach25  reach75   time  engaged  clicks")
    for path in sorted(set(scroll) | set(times),
                       key=lambda p: -(scroll.get(p, (0,))[0] if p in scroll else 0)):
        leaves, scroll_med, r25, r75 = scroll.get(path, (0, None, 0, 0))
        time_med, engaged, time_leaves = times.get(path, (None, 0, 0))
        print("  " + path[:34].ljust(34)
              + f"{leaves:>7}  {('-' if scroll_med is None else f'{scroll_med * 100:.0f}%'):>6}"
              + f"  {r25:>7}  {r75:>7}"
              + f"  {('-' if time_med is None else f'{time_med:.0f}s'):>6}  {engaged:>7}"
              + f"  {clicks.get(path, 0):>6}")
    if not scroll and not times:
        print("  no page has been left yet in this window")

    print("\nPage speed as real visitors experienced it (median, page loads):")
    # PostHog refuses a query that names a column no event has ever carried, and
    # a bare aggregate on a sparse column can come back empty, so read every
    # vitals event once and take the metric names and values from the rows.
    samples = {name: [] for name in ("LCP", "FCP", "CLS", "INP")}
    for row in rows(env, f"SELECT properties FROM events WHERE event = '$web_vitals' AND {window}"):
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
    for name, label, unit in (("LCP", "largest content paints", "s"),
                              ("FCP", "first content paints", "s"),
                              ("CLS", "layout shift", "raw"),
                              ("INP", "interaction delay", "s")):
        values = sorted(samples[name])
        if not values:
            print(f"  {name:<4} no data yet  ({label})")
            continue
        middle = values[len(values) // 2]
        shown = f"{middle:.3f}" if unit == "raw" else f"{middle / 1000:.1f} s"
        print(f"  {name:<4} {shown}  from {len(values)} page load(s)  ({label})")

    signals = rows(env, f"""
        SELECT event, count() FROM events
        WHERE event IN ('$rageclick', '$dead_click') AND {window} GROUP BY 1""")
    print("\nFrustration signals: "
          + (", ".join(f"{name.lstrip('$').replace('_', ' ')} {n}" for name, n in signals)
             or "none so far"))


if __name__ == "__main__":
    main()
