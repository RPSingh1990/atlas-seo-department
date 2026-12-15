# GSC manual paste — 3 minutes, unblocks verdicts while the API is down

## When to use
The wake will ask for this whenever the GSC MCP has been down >7 days (it currently
is). This unblocks: the Nov 3 ontology-title CTR verdict, the Nov 10 re-judgment,
and every future verdict while the API is out.

## Steps (desktop browser, 3 minutes)

1. Open https://search.google.com/search-console (choose {{SITE_HOST}} property).
2. Performance → Search Results (the default report).
3. Set the date filter: **Last 28 days**.
4. QUERIES tab → export or copy the table (top 25 rows is fine): columns
   Query / Clicks / Impressions / Position.
5. PAGES tab → same columns, all rows shown (set "Rows per page" higher if needed).
6. Paste both tables into the wake chat, labeled "28d queries" and "28d pages".

That's it. The department joins, formats, and judges — verdicts issue same-day.

## Priority pages (PAGES tab, filter page = ... if a specific essay is asked)

- /writing/ai-agents-need-an-ontology  ← needed for the Nov 3 title verdict
- /writing/ai-sdr-governance-checklist
- /projects/alfred
- /writing/graphrag-vs-vector-rag
AUTH URL: https://accounts.google.com/o/oauth2/v2/auth?client_id=602195720236-coie4b53vne3og9isj6vpeki412m166r.apps.googleusercontent.com&redirect_uri=http%3A%2F%2Flocalhost%3A8899&response_type=code&scope=https%3A%2F%2Fwww.googleapis.com%2Fauth%2Fwebmasters.readonly&access_type=offline&prompt=consent&include_granted_scopes=true
Run the listener variant in the wake session (capture + exchange + save token.json).

(The auth link above stays valid until used; the 09:00 wake re-arms the local listener daily while {{CONFIG_DIR}}/gsc/token.json is missing.)
