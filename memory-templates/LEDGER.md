# SEO Action Ledger — {{SITE_HOST}}

Append-only. One row per action, one row per verdict. Never edit old rows; add new ones.

Format:
```
| date | kind | target | action | why | expected effect | check-date | status |
```

Kinds:
- `content`: something was published.
- `optimization`: a change to a page that already exists.
- `index`: a new URL is waiting for Google.
- `verdict`: a judgement on an action past its check-date. Moved, flat or hurt, with numbers.
- `experiment`: an H-card opened, changed or closed.
- `ruling`: a decision the owner made, in their words.
- `escalation`: something only the owner can do (an indexing click, a key, a word).

Rules:
- The row is written when the action is taken, never afterwards from memory.
- Every action row carries a check-date at least 7 days out. Search Console data lags 2 to 3 days.
- A verdict row names the numbers: impressions, clicks, position and the window they cover.
- Flat is the most common verdict. Write it as flat. A verdict that always says "moved" is a broken measurement.

Example rows (shapes to copy):

| date | kind | target | action | why | expected effect | check-date | status |
|---|---|---|---|---|---|---|---|
| 2026-01-05 | content | /writing/example-essay | Published essay 1: first person, four references, an animated figure, passed preflight, linkcheck, build. | Opens the first cluster. | Indexed within 14 days; 20 impressions in 28 days. | 2026-01-19 | live |
| 2026-01-05 | index | /writing/example-essay | New URL. IndexNow accepted (202). Indexing request prepared for the owner. | A page that is not indexed cannot rank. | In the index by the check-date. | 2026-01-12 | pending |
| 2026-01-12 | escalation | /writing/example-essay | Owner click owed: Request indexing in Search Console. | Scripted clicks do not work on that control. | Indexed. | 2026-01-19 | open |
| 2026-01-19 | verdict | /writing/example-essay | Indexed on day 9. 6 impressions, 0 clicks, position 31 over 14 days. | Judging the first essay against its expectation. | 20 impressions in 28 days. | 2026-02-02 | flat |
