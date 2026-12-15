#!/usr/bin/env python3
"""Read a LinkedIn post's public counts (reactions, comments, date, words) without an account.

Usage: python3 {{TOOLS_DIR}}/hook-check/li_counts.py <url> [...] [--json] [--label NAME]
                                             [--log] [--followers N]

Fetches public post pages signed-out: no cookies, no login, and the share-tracking
parameters (utm_*, rcm and the rest of the query) are dropped from the address before
the page is requested, so the view is not attributed to the owner's profile. Only
linkedin.com and lnkd.in hosts are ever contacted. It reads, it never likes, comments
or follows.

With --log, --label and --followers, the counts are appended to log.jsonl as an outcome
row (the same row that `hook_check.py --outcome` writes), with the post's age in days
worked out from its publication date.

Output per post: date, age in days, reactions, comments, words, first line, and when
--followers is given, reactions per 1,000 followers per day (compare posts at the same
age; the only baseline so far is the owner's asteroid post, 9 reactions on 5,912
followers at 1.4 days: 1.1 per 1,000 per day, read 2026-12-03).
"""
import argparse
import datetime
import html
import json
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Safari/537.36")
HOSTS = ("linkedin.com", "www.linkedin.com", "lnkd.in", "www.lnkd.in")
LOG = pathlib.Path(__file__).with_name("log.jsonl")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def safe(url):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in HOSTS:
        raise SystemExit(f"refused (only https://{', https://'.join(HOSTS)} are read): {url}")
    return parts


def get(url):
    """One request, no redirects followed, no cookies. Returns (status, body, location)."""
    safe(url)
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html",
                                                   "Accept-Language": "en-US,en;q=0.9"})
    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(request, timeout=30) as response:
            return response.status, response.read().decode("utf-8", "replace"), None
    except urllib.error.HTTPError as error:
        if error.code in (301, 302, 303, 307, 308):
            return 0, "", error.headers.get("Location")
        return error.code, "", None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return 0, "", str(error)


def strip_tags(fragment):
    fragment = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", fragment, flags=re.S | re.I)
    fragment = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", fragment))
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n", text).strip()


def nodes_of(page):
    out = []
    for block in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for item in (data if isinstance(data, list) else [data]):
            if isinstance(item, dict):
                out.extend(item.get("@graph", [item]))
    return out


def counts_of(node):
    likes = comments = None
    for stat in node.get("interactionStatistic") or []:
        if not isinstance(stat, dict):
            continue
        kind = str(stat.get("interactionType", ""))
        if kind.endswith("LikeAction"):
            likes = stat.get("userInteractionCount")
        elif kind.endswith("CommentAction"):
            comments = stat.get("userInteractionCount")
    if comments is None:
        comments = node.get("commentCount")
    return likes, comments


def parse(page):
    out = {}
    flat = strip_tags(page)
    match = re.search(r"([\d,]+) followers", flat)
    out["followers_seen"] = match.group(1) if match else ""
    post = next((n for n in nodes_of(page) if n.get("@type") in ("SocialMediaPosting", "Article")), None)
    if post:
        out["date"] = str(post.get("datePublished", ""))[:16]
        out["text"] = post.get("articleBody") or ""
        out["reactions"], out["comments"] = counts_of(post)
        return out
    index = page.find('data-test-id="main-feed-activity-card__commentary"')
    text = ""
    if index >= 0:
        end = page.find('data-test-id="social-actions', index)
        text = strip_tags(page[index:end if end > index else index + 20000]).replace("…more", "").strip()
    out["text"] = text
    out["date"] = ""
    match = re.search(r'data-test-id="social-actions__reaction-count"[^>]*>\s*([\d,]+)', page)
    out["reactions"] = match.group(1) if match else None
    match = re.search(r'data-test-id="social-actions__comments"[^>]*>(?:\s*<[^>]+>)*\s*([\d,]+)', page)
    out["comments"] = match.group(1) if match else None
    return out


def resolve(url):
    """Follow short-link redirects by hand, keeping only scheme, host and path."""
    hops = 0
    while True:
        parts = safe(url)
        if parts.hostname in HOSTS[:2]:  # a page on linkedin.com itself
            return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
        hops += 1
        if hops > 4:
            raise SystemExit(f"too many redirects: {url}")
        _, _, location = get(url)
        if not location:
            raise SystemExit(f"no redirect from the short link: {url}")
        url = urllib.parse.urljoin(url, location)


def read(url):
    final = resolve(url)
    status, body, _ = get(final)
    if status != 200:
        return final, {"error": f"HTTP {status or 'unreachable'}"}
    out = parse(body)
    if out.get("reactions") is None and not out.get("text"):
        out["error"] = "no post found on the page (login wall or removed)"
    return final, out


def number(value):
    try:
        return int(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return None


def main():
    parser = argparse.ArgumentParser(description="Public counts of a LinkedIn post, signed-out.")
    parser.add_argument("urls", nargs="+")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--log", action="store_true", help="append an outcome row to log.jsonl")
    parser.add_argument("--label", default="")
    parser.add_argument("--followers", type=int, default=0, help="the account's followers today")
    args = parser.parse_args()
    now = datetime.datetime.now(datetime.timezone.utc)
    for url in args.urls:
        final, out = read(url)
        text = out.get("text", "")
        reactions, comments = number(out.get("reactions")), number(out.get("comments"))
        days = None
        if out.get("date"):
            try:
                published = datetime.datetime.fromisoformat(out["date"]).replace(tzinfo=datetime.timezone.utc)
                days = round(max(0.05, (now - published).total_seconds() / 86400), 2)
            except ValueError:
                pass
        first = text.strip().splitlines()[0] if text.strip() else ""
        row = {"url": final, "date": out.get("date", ""), "days": days, "reactions": reactions,
               "comments": comments, "words": len(text.split()), "first": first,
               "followers_seen": out.get("followers_seen", ""), "error": out.get("error")}
        if args.json:
            print(json.dumps(row, indent=2))
        else:
            print(f"{final}\n  {out.get('error') or ''}{row['date']} | age {days} d | reactions {reactions} | "
                  f"comments {comments} | {row['words']} words\n  first line: {first}")
        if args.log and reactions is not None and days:
            if not args.label or not args.followers:
                parser.error("--log needs --label and --followers")
            entry = {"date": datetime.date.today().isoformat(), "kind": "outcome", "label": args.label,
                     "reactions": reactions, "comments": comments or 0, "days": days,
                     "followers": args.followers, "url": final,
                     "reactions_per_1k_followers_per_day": round(reactions / args.followers * 1000 / days, 3)}
            with LOG.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry) + "\n")
            print(f"  outcome logged: {json.dumps(entry)}")


if __name__ == "__main__":
    main()
