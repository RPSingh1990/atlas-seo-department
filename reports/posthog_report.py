#!/usr/bin/env python3
"""PostHog funnel digest for the daily brief (owner order 2026-11-23).

Reads {{CONFIG_DIR}}/analytics.env (personal API key,
project, host) and prints: LinkedIn CTA clicks (total + by page + by week),
pageviews + unique visitors by week, and referrer split — the LinkedIn-primary
funnel in one block. Pinned literal host; Bearer auth; read-only HogQL.
"""
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ENV = Path("{{CONFIG_DIR}}/analytics.env")


def load_env():
    env = {}
    for line in ENV.read_text().splitlines():
        if "=" in line:
            k, v = line.strip().split("=", 1)
            env[k] = v.strip("'\"")
    return env


def hogql(env, q):
    payload = json.dumps({"query": {"kind": "HogQLQuery", "query": q}}).encode()
    last = None
    for attempt in range(3):
        req = urllib.request.Request(
            f"{env['POSTHOG_HOST']}/api/projects/{env['POSTHOG_PROJECT_ID']}/query/",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {env['POSTHOG_PERSONAL_API_KEY']}",
            },
        )
        try:
            with urllib.request.build_opener().open(req, timeout=45) as r:
                return json.loads(r.read().decode())["results"]
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = e
            time.sleep(5 * (attempt + 1))
    raise last


def main():
    env = load_env()
    print("## Funnel (PostHog)")

    li = hogql(env, "SELECT count() FROM events WHERE event = 'site_link_clicked' AND properties.link_destination = 'linkedin'")
    total_li = li[0][0] if li else 0
    li7 = hogql(env, "SELECT count() FROM events WHERE event = 'site_link_clicked' AND properties.link_destination = 'linkedin' AND timestamp > now() - interval 7 day")
    print(f"LinkedIn CTA clicks: {total_li} all-time / {li7[0][0] if li7 else 0} last-7d")

    pv = hogql(env, "SELECT count(), countDistinct(distinct_id) FROM events WHERE event = 'pageview' OR event = '$pageview'")
    print(f"Pageviews: {pv[0][0] if pv else 0} all-time / {pv[0][1] if pv else 0} unique visitors")

    src = "coalesce(properties.referrer, properties.$referring_domain, properties.$referrer, '')"
    ref = hogql(env, f"SELECT multiIf({src} = '' OR {src} = '$direct', 'direct', {src} LIKE '%linkedin%', 'LinkedIn', {src} LIKE '%google%', 'Google', {src} LIKE '%bing%', 'Bing', 'other'), count() FROM events WHERE (event = 'pageview' OR event = '$pageview') GROUP BY 1 ORDER BY 2 DESC")
    print("Referrers: " + ", ".join(f"{r[0]} {r[1]}" for r in ref))

    # parentheses matter: without them the 7-day filter only applied to one branch,
    # pulling all-time rows into the window. The old beacon sent pathname, the official
    # library sends $pathname, so read both.
    top = hogql(env, "SELECT coalesce(nullIf(properties.$pathname, ''), nullIf(properties.pathname, ''), '(no path)'), count() FROM events WHERE (event = 'pageview' OR event = '$pageview') AND timestamp > now() - interval 7 day GROUP BY 1 ORDER BY 2 DESC LIMIT 3")
    print("Top pages (7d): " + ", ".join(f"{r[0]} {r[1]}" for r in top))


if __name__ == "__main__":
    main()
