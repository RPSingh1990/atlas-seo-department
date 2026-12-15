---
name: publish-essay
description: Fast, fixed procedure to publish a finished essay on {{SITE_HOST}} and prove it is live, correct, phone-width clean, submitted to IndexNow and Search Console, and recorded. Use after the three-persona review passes. Hard token budget.
---

# Publish an essay ({{SITE_HOST}}), the fast way

Owner's order (2026-12-01): "posting the essay, checking it on a mobile phone, and posting
the link on GSC should be a pre-learned skill that happens fast and does not consume so
many tokens. You consume too many tokens to write just one essay and post it."

**Budget for this whole procedure: about 30k tokens.** No subagents. No screenshots. No
raw HTML, no web page bodies, no JSON-LD dumps in the conversation. The scripts below do
the reading; you read only their one-line verdicts.

Repository: `{{SITE_DIR}}` (main branch pushes trigger Cloudflare Pages).
`seo/` is git-ignored and local; never commit it.

## 0. Before pushing (one command, all deterministic)

```
cd {{SITE_DIR}}
python3 scripts/preflight.py --selftest && python3 scripts/preflight.py \
&& python3 scripts/linkcheck.py --network && npm run lint && npm run build \
&& python3 scripts/published_check.py <slug> --local
```
`published_check.py --local` checks the built `out/` page: H1 equals the title, meta
description equals `seo.description`, canonical, FAQPage JSON-LD has the essay's number
of questions, `datePublished` equals `dateISO`, the first paragraph and the last words of
the closing survived the build, share image, figure, every reference and internal link
answers 200, sitemap lists the URL, the writing index links it. It prints verdicts only.
Any FAIL: fix in the data file, re-run. Do not continue on a FAIL.

## 1. Commit and push

```
git add -u && git commit -m "Essay NN: <title>" && git push origin main
```
(`git add -u` stages tracked changes only; the working tree has other people's untracked
files that must never be committed.)

## 2. Wait for the deploy and verify live (one command; polls up to 12 minutes)

```
python3 scripts/published_check.py <slug>
```
It waits until the live page carries this version (first paragraph match), then re-runs
every check above against `{{SITE_URL}}/writing/<slug>` and all reference
URLs. Exit 0 = every line PASS. Run it ONCE (2026-12-03: five runs in twenty minutes drew
rotating 429s and 403s from GitHub, Apache and our own CDN, which read as dead links; the
checker is now paced to one request per half second with one retry on 429 or 503). On a
revision whose first paragraph did not change, first wait for a NEW phrase to appear in
the live page, or the check passes against the old page. A reference that answers 403 or
429 to scripts on a clean run (Reddit, snowflake.com, NVIDIA's NGC catalog, MarkTechPost)
does not ship: replace it or cut it. This replaces the "final independent recheck" agent for
all mechanical items; the fact-vs-source table comes from the SEO persona during review.

## 3. Phone width (three fixed Playwright MCP calls, no screenshot)

1. `browser_navigate` to the live URL.
2. `browser_resize` width 390, height 844.
3. `browser_evaluate`:
   `() => ({ w: window.innerWidth, doc: document.documentElement.scrollWidth, wide: [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > 391 && !['TH'].includes(e.tagName)).map(e => e.tagName + '.' + String(e.className).slice(0,40)).slice(0,5) })`
   PASS when `doc` equals 390 and `wide` is empty (table header cells `TH` are hidden on
   phones and are expected to report past the edge).
4. `browser_close`.

Do NOT use headless Chrome `--screenshot --window-size=390,...` for this: it lays the
page out wider than 390 and crops, which looks like a broken page and is not one
(2026-12-01, cost an hour).

## 4. IndexNow

```
python3 scripts/indexnow.py {{SITE_URL}}/writing/<slug> {{SITE_URL}}/writing
```
Expected: `indexnow: 200 (accepted)`.

## 5. Search Console "Request indexing" (the owner's Google session, in-app browser)

Four fixed `mcp__node_repl__js` calls. Do NOT emit the browser documentation, do NOT load
`browser-use:control-browser`, do NOT take a screenshot: the calls below are complete.
Proven 2026-12-01 (helper run): scripted Search click, then a real click on
"Request indexing", confirmation "Indexing requested". If call C cannot find the control
after one retry, STOP, note "GSC request not filed; IndexNow and the sitemap are in", and
move on. Never spend more than these calls on it.

Call A, bootstrap, open the property, open the inspection bar:
```js
const root = process.env.ZCODE_PLUGIN_ROOT ?? process.env.CLAUDE_PLUGIN_ROOT;
if (!root) throw new Error("Browser plugin root is unavailable in the node_repl host");
const { join } = await import("node:path");
const { pathToFileURL } = await import("node:url");
const { setupBrowserRuntime } = await import(pathToFileURL(join(root, "scripts", "browser-client.mjs")).href);
await setupBrowserRuntime({ globals: globalThis });
const browser = await agent.browsers.get("iab");
const tab = await agent.browsers.open("https://search.google.com/search-console?resource_id=sc-domain%3A{{SITE_HOST}}");
await tab.playwright.waitForLoadState({ state: "domcontentloaded" });
await tab.playwright.waitForTimeout(2500);
const opened = await tab.playwright.evaluate(() => {
  const vis = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const label = (el) => (el.getAttribute("aria-label") || el.textContent || "").trim();
  let box = document.querySelector('[role="combobox"], input[aria-label*="URL" i], input[placeholder*="URL" i]');
  if (!box) {
    const trigger = [...document.querySelectorAll('button, div[role="button"]')].find(el => vis(el) && /^Search$|Inspect any URL/i.test(label(el)));
    if (trigger) trigger.click();
  }
  return { barOpen: !!box };
});
nodeRepl.write(JSON.stringify(opened));
```

Call B, type the URL and submit the inspection (same bootstrap lines first, then):
```js
const TARGET = "{{SITE_URL}}/writing/SLUG";
const box = tab.playwright.getByRole("combobox").first();
await box.fill(TARGET);
const clicked = await tab.playwright.evaluate(() => {
  const vis = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const scope = document.querySelector('[role="search"]') || document;
  const button = [...scope.querySelectorAll('button, div[role="button"]')].find(el => vis(el) && (el.getAttribute("aria-label") || el.textContent || "").trim() === "Search");
  if (button) { button.click(); return true; }
  return false;
});
await tab.playwright.waitForTimeout(7000);
const status = await tab.playwright.evaluate(() => (document.body.innerText.match(/URL is (not )?on Google|Page is (not )?indexed/i) || ["status not found"])[0]);
nodeRepl.write(JSON.stringify({ clicked, status }));
```

Call C, click "Request indexing" (real click on its on-screen position; the control is a
`div[role=button]`, often inside shadow DOM, so plain querySelector misses it):
```js
await tab.playwright.evaluate(() => {
  const el = [...document.querySelectorAll("div, section, article")].find(e => /on Google|indexed/i.test(e.innerText || "") && e.getBoundingClientRect().height > 200);
  if (el) { el.scrollIntoView({ block: "center" }); window.scrollBy(0, 300); }
});
await tab.playwright.waitForTimeout(3000);
const pos = await tab.playwright.getByRole("button", { name: /Request indexing/i }).first().evaluate(el => { const r = el.getBoundingClientRect(); return { x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) }; });
await tab.cua.click(pos);
let result = "no confirmation text";
for (let i = 0; i < 9; i++) {   // the dialog can take over 20 s; poll up to 45 s
  await tab.playwright.waitForTimeout(5000);
  result = await tab.playwright.evaluate(() => {
    const hits = document.body.innerText.match(/Indexing requested|priority crawl queue|Something went wrong|try again later/i);
    return hits ? hits[0] : "";
  });
  if (result) break;
}
nodeRepl.write(result);
```
Pass = `Indexing requested`. "Something went wrong" = retry call C once. A reCAPTCHA challenge = stop and note it.
Verified end to end on 2026-12-02 (Essay 19): calls A, B and C each worked first time; the
confirmation text appeared after roughly 25 s, which is why C polls. If C reports "no
confirmation text", read the page once more before retrying: the click usually landed.

Calls B and C each need the same bootstrap as call A and must recover the tab first:
run `await browser.tabs.list()` in a separate call, then `const tab = await browser.tabs.get(<the id whose url contains "search.google.com/search-console">)`.

## 6. Records (three short lines, no prose)

- `seo/LEDGER.md`: one ship row (date, kind `ship`, target `<slug>`, action with the commit hash, expected effect, check-date = verdict date 14 days out, status `live`).
- Bridge to the LinkedIn side: `python3 seo/bridge_writer.py --type essay --title "<title>" --url <live url> --family "<family>" --question "<the question it answers>" --li drafted --date <YYYY-MM-DD>`.
- `seo/POSTS.md`: the post kit, scored with the hook checker (see below). The owner posts himself.

## The post kit (the `linkedin-post` skill)

Draft it with the `linkedin-post` skill (2026-12-03): Shape A, Shape B when the subject
is in the news that week, the first-comment line, the WhatsApp line, the GIF check.
Numbers only from the essay; findings credited to who made them. Then one command:

```
python3 {{TOOLS_DIR}}/hook-check/hook_check.py /tmp/<post>.txt --label "<slug>-a"
```
PASS = no FAIL line (first line under 210 characters, no introduction, no cliches,
viral-ink hook score 65 or more). Read WARN lines and fix them when cheap. INFO lines
are not signals on the reference sample; detect.py's human score is advice since
2026-12-03. Every run appends to `{{TOOLS_DIR}}/hook-check/log.jsonl`.

## Review cost rules (the other half of the token bill)

- Three personas run in parallel, each under 250 words, each gets the essay text pasted
  INTO the prompt (no checklist reads, no file walks). Buyer and Bartlett: no web access.
  SEO persona: fact-checks only the NEW claims, max eight, with `tavily_extract` plus a
  query, never `curl` of a raw page, never more than one call per claim. Give the fact-checker the claim list only, never the
  essay (2026-12-03: 17 extracts of GitHub issue pages cost 270k; eight claims is the
  default, more when depth needs it within the 350k review budget; an extract cannot show
  an issue's open/closed state, read that from the GitHub API yourself).
- No fourth reviewer. The live recheck is `published_check.py` (step 2).
- Target per essay: writing under 150k tokens, all three reviews under 350k together
  (owner order 2026-12-03: "cap them to 350... capping tokens reduces the quality of work";
  the earlier 150k cap was mine), this procedure under 30k.
