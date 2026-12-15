---
name: gsc-request-indexing
description: Request Google indexing for {{SITE_HOST}} URLs and pull live Search Console performance metrics (clicks, impressions, positions) using the in-app browser (IAB) on Google's own UI and the department's own OAuth token at {{CONFIG_DIR}}/gsc/token.json. Use when the owner asks to index a page, request indexing, get performance metrics, impressions, clicks, rankings, or when the GSC MCP helper is down or serving stale data. Covers the proven IAB recipe (combobox + Search button + Request indexing button), gotchas, quota limits, and the permanent gsc_pull.py fallback.
---

# GSC Request Indexing + live metrics ({{SITE_HOST}})

Proven end-to-end 2026-11-08: two URLs requested through Google's own UI using the
owner's session, confirmations captured in Google's dialog, and the first live metrics
pull through the department's own OAuth token. Works without the owner clicking anything
once their Google session is alive in the IAB pane.

## 1. Request Indexing via the in-app browser (IAB)

Property: `sc-domain:{{SITE_HOST}}` (owner session: {{GSC_ACCOUNT_EMAIL}},
alive in the IAB since early October).

Flow (one `mcp__node_repl__js` call per step, bootstrap the browser client first):

1. Open the inspection URL:
   `https://search.google.com/search-console?resource_id=sc-domain%3A{{SITE_HOST}}&inspect=<urlencoded-target>`
   If it lands on the Overview without an inspection panel, fall back to step 2-3.
2. Set the URL into the combobox and click the visible Search button via
   `tab.playwright.evaluate()` — the Enter-key dispatch does NOT fire the SPA search,
   and `offsetParent` filters fail on GSC's fixed headers. Filter buttons by
   `(aria-label || textContent).trim() === "Search"` with a nonzero bounding rect.
3. Wait ~7s. The panel renders "URL is not on Google" (new pages) or "URL is on
   Google" (indexed), plus the "Request indexing" button (often shadow-DOM hosted —
   plain `querySelectorAll` misses it; `getByRole("button", { name: /Request indexing/i })`
   pierces it).
4. BEFORE locating the button: `scrollIntoView({block:"center"})` the panel
   container (any large div whose text contains "indexed") via evaluate, then
   `window.scrollBy(0, 300)`, wait ~3s — the Request-indexing `div[role=button]`
   only appears in `get_visible_dom()` after the scroll.
5. Click it WITHOUT a `{ timeout }` option (this Playwright surface rejects
   `unrecognized_keys: timeout` on the click action).
5. Wait ~20s. Success = dialog "Indexing requested" + "URL was added to a priority
   crawl queue". Quota: ~10-12 requests/day per property.
6. "Something went wrong" = transient: the panel may reset (combobox empties).
   Re-drive: set URL → click Search → click Request indexing. If the button is
   momentarily absent (SPA re-render), wait 3-5s, fresh snapshot, retry once.

## 2. Live metrics pull (own OAuth token)

Canonical script (tested, proven): `python3 {{SITE_DIR}}/seo/gsc_pull.py`

It refreshes the OAuth token from `{{CONFIG_DIR}}/gsc/token.json` +
`{{CONFIG_DIR}}/gsc/client_secret.json`, calls the Search Console API directly for 28d/7d
totals, top 25 pages, and top 25 queries, writes `seo/results/gsc-manual-<date>.json`,
and prints a digest. Known state 2026-11-08: the GSC MCP helper serves frozen data
(last fresh Oct 20) and times out; the direct API path bypasses it entirely. Verified
totals: 697 impressions / 11 clicks / pos 15.2.

## 3. OAuth re-arm (when token.json is missing)

`{{SITE_DIR}}/seo/rearm_oauth_url.py` prints the auth URL. The owner
signs in with {{GSC_ACCOUNT_EMAIL}}; on the Mac the redirect auto-captures via
the :8899 listener; from a phone, the owner copies the redirected URL (it contains
`?code=...`) back into the chat and the code is exchanged manually. Never log the
client secret, tokens, or auth codes.

## Gotchas

- GSC's SPA: synthetic Enter on the combobox does not fire the search — click the
  visible "Search" button via evaluate.
- 2026-11 surface: Playwright role-locator CLICKS fail actionability on GSC's material
  buttons (Search + Request indexing) even when the locator resolves. Proven paths:
  Search button = `evaluate()` with a `(aria-label||textContent).trim()==="Search"` +
  nonzero `getBoundingClientRect()` filter; Request indexing = `tab.dom_cua.click()`
  with the `ref` from `tab.dom_cua.get_visible_dom()` — the element is a
  `div[role=button]`, which is why `querySelectorAll("button")` misses it.
- The Request indexing button lives in shadow DOM — plain querySelector misses it;
  only the ARIA snapshot or Playwright's role locator reaches it.
- "Something went wrong" is transient — retry the click after dismissing.
- 2026-11: a submission can return "Oops! Something went wrong ... try again later"
  with a reCAPTCHA iframe. If the panel resets and the button will not re-render,
  stop and retry on a later wake — the URL remains indexed meanwhile ("URL is on
  Google / Page is indexed" still shows in the panel).
- The GSC API can rate-limit (429) mid-panel — space requests and re-run.
- The Search Console MCP in a long-running ZCode session can hang: timeouts on every
  call are the signature. The direct-API pull below bypasses it entirely.

## Metrics pull without the MCP

`scripts/gsc_pull.py` (bundled, tested) is the permanent path: refreshes the OAuth
token from {{CONFIG_DIR}}/gsc/token.json, calls the Search Console API directly for 28d/7d
totals plus page- and query-level rows, writes a dated JSON into seo/results/, and
prints a digest. Run it with the system python; no third-party packages needed.
