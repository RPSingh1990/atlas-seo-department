# Reporting standard

Law since 2026-12-20, on the owner's order: "There has to be standard of reporting how Atlas is doing, think about it and build the report. And how builders in website is also doing?"

One report. One shape. Every wake. It answers two questions in the same order every time: how the site is doing, and how the department is doing.

## 1. One command

```
python3 seo/standard_report.py --days 7 --gsc seo/results/gsc-snapshot-YYYY-MM-DD.json
```

- `--days` accepts 7, 14 or 28 and nothing else. The default is 7.
- `--gsc` attaches the search snapshot the wake saved in step 2. Without it the search part says that no snapshot was given.
- The brief the owner receives IS this report, whole, followed by Atlas's read of at most 5 lines and what it did in the wake (PLAYBOOK step 2b).

## 2. Windows

| Source | Clock |
|---|---|
| PostHog (visitors, sources, reading, speed) | rolling, hour to hour: now back N days, compared with the N days before |
| Ledger, bridge viewer files, essay history | calendar days from (today minus N days, plus one) to today |
| Search Console | settled days only, from the snapshot |

The header of every report states all three.

## 3. What each part holds, and what every figure means

### Part A1. Who came

| Line | Meaning |
|---|---|
| Visitors | distinct browser identities that recorded a page view. Robots included. |
| Page views recorded | every page view event. |
| Real page loads | page views whose browser sent at least one more signal in the window: a speed reading, a leave record or a click. |
| A page view and nothing else | the rest. Link-preview robots, scanner probes and instant closes all look like this; the data cannot split them. |
| First-time visitors | identities whose first ever event falls inside the window. |
| Views from LinkedIn, Google, Bing, direct, within the site, other | by the referrer the browser stated. "Within the site" means the previous page was the site's own page. LinkedIn strips the source from the links people click, so its line is a floor and most of its arrivals sit under direct. |
| Other places that sent visitors | the named referrers outside the five groups, with view counts. |
| LinkedIn profile viewers | from the bridge viewer files, counts only. Seniority, buyer fit and company type follow as counts. |
| Weekdays with a viewer file | Alfred's pipeline runs on weekdays at 10:05, so coverage is judged against the weekdays of the window. A weekend without a file is the schedule, not a fault; a weekday without one is a gap and is listed by date. |
| Company networks on the site | from the visitor-log Worker: everything it holds since it went live, not a window. |

### Part A2. How they behaved on the page

| Line | Meaning |
|---|---|
| Median deepest scroll | of the page visits that sent a leave record, the median of each visit's deepest scroll. Shown for all pages and for essay pages separately. |
| Share reaching three quarters | the share of those visits that scrolled to 75 percent or beyond. |
| Median time on a page | median seconds a page stayed open, from the same visits. |
| Share staying 10 seconds or more | share of those visits open for 10 seconds or longer. |
| Mobile share of views | view share from phones. Information only. |
| LinkedIn call-to-action clicks | clicks on links that point to the owner's LinkedIn profile. |
| Dead clicks, rage clicks | PostHog frustration signals. |
| Coverage line | how many real page loads ended with a leave record. Depth is known only for those. |
| Per-page table | sorted by real page loads. "Reached 75%" counts visits out of those with a leave record. |
| Tab left open | said of a page whose median time is 5 minutes or more while its median scroll is under 50 percent, on at least 3 visits. Time on page overstates reading there. |
| Page speed | medians of what visitors got: LCP, FCP, CLS, INP. A warning appears above 2.5 seconds for LCP and above 0.1 for CLS. |

### Part A3. What search gave back

Clicks, impressions and average position for the last 7 settled days against the 7 before, then pages, the queries at position 4 to 20 with 10 or more impressions, and the index state of the newest URLs. All of it from the snapshot of section 6.

### Part B. Atlas

| Line | Meaning |
|---|---|
| Days with a ledger record | calendar days in the window on which the ledger holds at least one row. A day without one had no wake. |
| Essays shipped | essays whose page file was first committed inside the window. The essay's own date is its editorial date and can sit a day earlier. |
| Gate battery | the date of the last green run, from heartbeat.json. |
| Ledger rows due and unjudged | what `verdict_scan.py` reports. Zero is the only passing number. |
| LinkedIn kits delivered | post kits handed to the owner through the bridge files in the window. |
| Kits waiting for the owner to post | open asks that wait on a post. |
| Owner asks open | open escalation and index rows that no verdict has answered, newest first, each printed with the first sentence of its description. Rows dated on or before 2026-11-02 were batch-closed by the November audit and never count. |
| Paid tools in use | zero by law. |

### In plain words, and "Read this first"

The same findings in sentences a person can read on a phone. The last line picks one thing by fixed priority: a refused viewer file, a weekday without a viewer file, a day without a wake, a kit written and not posted, a page waiting for the index, a window with no call-to-action click.

## 4. Rules for numbers

1. A failure is printed as unknown, never as zero.
2. Thin data is flagged. A measure with fewer than 10 observations in both windows is "thin data", whatever its change.
3. A change under 15 percent is "flat".
4. No number that was not measured. No number in Atlas's read that is not in the report.
5. Counts only for people. A viewer's name never appears.
6. The stale or rejected line from `bridge_reader.py` is carried word for word.
7. Credentials come only from the env files the scripts already load. Nothing is printed.
8. Search figures come only from the snapshot. The report holds no Search Console credential.

## 5. What the report expects of the ledger

Part B is only as true as the ledger.

1. Every ask to the owner is an escalation row with status open and a check date. Its first sentence says the action in plain words, because the report prints that sentence.
2. A kit handed to the owner gets an escalation row. Posting it closes the row with an outcome row.
3. A verdict row names the ident of the row it answers, exactly. A batch verdict lists every ident it closes. The scanner matches on the ident's first 14 normalised characters; an abbreviation leaves the row open forever.
4. A row written later than the day its ask arose says so in its description.
5. Rows dated on or before 2026-11-02 are closed in batch. Nothing after that date is.

## 6. The search snapshot

The wake pulls Search Console through the `gscServer` MCP tools and writes `seo/results/gsc-snapshot-YYYY-MM-DD.json`. Figures are copied, never changed.

```
{
  "source": "where it came from, in one line",
  "pulled_at": "ISO timestamp",
  "settled_through": "YYYY-MM-DD, the last day with final data",
  "daily":      [{"date": "YYYY-MM-DD", "clicks": 0, "impressions": 0, "position": 0.0}, ...28 rows],
  "pages":      [{"page": "full URL", "clicks": 0, "impressions": 0, "position": 0.0}, ...],
  "queries":    [{"query": "text", "clicks": 0, "impressions": 0, "position": 0.0}, ...],
  "query_impression_share": 0.0,
  "index":      [{"url": "full URL", "state": "as Search Console words it", "crawled": "YYYY-MM-DD HH:MM"}]
}
```

- Daily rows: search analytics by date for 28 days.
- Pages and queries: the last 7 days.
- `query_impression_share`: impressions with a visible query divided by all impressions. Search Console hides most queries; the share was 13 percent on 2026-12-20.
- Index states: URL inspection, at most 10 URLs per call. The property for inspection is `sc-domain:{{SITE_HOST}}`.

## 7. Self-test before trusting a report

Run the five source reports and the report, then check that they agree:

| Report line | Must equal |
|---|---|
| Page views recorded | "Pageviews" in `engagement_report.py` |
| Views from Google, from Bing | the "Where they came from" lines in `engagement_report.py` |
| Per-page rows, page speed, dead clicks | the same lines in `engagement_report.py` |
| Company log, named organisations | `visitor_report.py` |
| LinkedIn profile viewers in the window, the stale line | `bridge_reader.py` |
| Ledger rows due and unjudged | the count from `verdict_scan.py` |
| Clicks, impressions, position | the sums of the snapshot's settled daily rows |

Then run the report for 7, 14 and 28 days. All three must finish without an error.

Two things the source reports say that the standard report does not copy: `visitor_report.py` prints "the last 183 days", which is its retention window and not the log's age; `bridge_reader.py` prints the last seven viewer files, which can span more than seven calendar days.

One known difference: the source reports count visitors with PostHog's `countDistinct`, which is an estimate and was one low on 46 identities on 2026-12-20. The standard report uses `uniqExact`, so its visitor and reader counts can be one or two above the source reports.

## 8. Known limits, stated once here and printed where they matter

1. Reading depth exists only for page visits that sent a leave record: 32 percent of real page loads in the week to 2026-12-20, 21 percent in the month. The cause is open in QUEUE.
2. A page view with nothing behind it cannot be split into robots and instant closes.
3. The LinkedIn referrer is a floor.
4. Search Console shows a query for about one impression in eight.
5. The bridge depends on Alfred's viewer pipeline. When it is stale, the LinkedIn audience is unknown and the report says so.
