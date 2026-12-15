# Writing checklist + workflow — {{SITE_HOST}} essays (standing, 2026-11-23)

Owner order: every new essay/Article for {{SITE_HOST}} runs THIS workflow, in
this order, no exceptions, regardless of which session builds it. Calibrated on
Essay 15 (agent registry), whose three-persona crucible caught real defects in all
nine score dimensions.

## The workflow (8 phases: 0 to 7, then R)

### Phase 0 — Slot check (Schedule Guard)
- [ ] PLAN.md has a row for this piece (or owner GO word in chat recorded in LEDGER.md)
- [ ] Topic has a live-SERP scout note in TOPICS.md (query family + competitor read)

### Phase 1 — Research
- [ ] 5-8 sources via Tavily; prefer 2+ dated within 12 months (freshness gate needs them)
- [ ] EVERY reference URL curl-checked 200 (403/404 = replace or cut; dead links never ship)
- [ ] Stats collected with source + subject + date (they will be inline-attributed)
- [ ] Lab receipts identified (what did WE run/measure/break; established facts only:
      46 cards / 154 nodes / 170 edges / estate incidents — never new invented numbers)
- [ ] Each receipt matched against its LEDGER.md row BEFORE it is written into prose
      (2026-11-29: a working note misdated a discovery by a week; the ledger row was right)

### Phase 2 — Draft (in essays.ts, house form)
- [ ] Block kinds available: p / h2 / pull / list / figure / table / faq / references
- [ ] Cold open: real incident line first, definition arrives by P2 (both live)
- [ ] Structure: definition → taxonomy/comparison (table) → why-now (sourced) →
      how it works → lab receipts (own the failures) → when NOT to → decision rule →
      FAQ (exact-phrase questions) → references (years labeled)
- [ ] Copy rules: first person, contractions allowed, NO em-dashes, sentence-case h2s,
      no "our platform", no agent names in public copy
- [ ] SEO surfaces: exact-phrase seo.title; H1 may keep personal tail; keywords array
      carries the verbatim query family; schema block filled; OG line added to
      scripts/make-og-images.py (kicker = next Essay number in publish order)
- [ ] Route folder + sitemap entry in src/data/seo.ts
- [ ] readingTime honest (words/200, ±30% is the gate band)

### Phase 3 — Anti-vibe pass (harness skill, BEFORE gates)
Run the `anti-vibe-writing` skill on the draft text (default clean mode; blog preset):
- [ ] Templated openers / throat-clearing / filler transitions removed
- [ ] Typographic tells stripped (em-dash, smart quotes, the ellipsis character,
      decorative bolding, scaffold markdown)
- [ ] "it's not X, it's Y" constructions default to zero per piece
- [ ] Vague nouns → concrete; bullets that are one sentence → merged
- [ ] Faux balance replaced with a decided claim carrying its nuance
(Its deterministic subset is ALSO enforced by preflight; this pass catches the
stylistic residue the regexes cannot.)

### Phase 4 — Deterministic gates (must exit 0)
- [ ] `python3 scripts/preflight.py --selftest` then `python3 scripts/preflight.py`
      (numbers allowlist w/ justification, em-dash, banned, contractions, ai-tells,
      reading-time, structure, kicker, diagram-animated, diagram-cachebust, refs-fresh)
- [ ] New stats added to ALLOWED_NUMBERS with justification + selftest re-run
- [ ] `python3 scripts/linkcheck.py` (with `--network` again in the publish battery)
- [ ] `npm run lint && npm run build` (all routes compile)
- [ ] Anti-vibe deterministic gate: the grep lines at the end of the skill's
      assets/final-pass-checklist.md, run on the essay text (exit 1 = no hits = pass)

### Phase 5 — Three-persona crucible (the 3 eyes, ALWAYS separate fresh-context subagents)
Read the persona file, spawn one subagent per persona IN PARALLEL, each reviewing
the CURRENT full draft:
- [ ] {{SITE_DIR}}/seo/personas/steven-bartlett.md (social lens)
- [ ] {{SITE_DIR}}/seo/personas/cio-cto-cxo.md (buyer lens)
- [ ] {{SITE_DIR}}/seo/personas/seo-aeo-expert.md (query/citation lens)
Rules: fresh context (never the builder session), quotes required per finding,
scores 1-5 per dimension, "TOP 3 revise items" each, under 250 words each.
TOKEN RULES (owner order 2026-12-01, "you consume too many tokens to write one essay"):
paste the essay text INTO each prompt (no checklist reads, no file walks); buyer and
Bartlett get no web access; the SEO persona checks only the NEW claims, max eight, with
tavily_extract plus a query, never a raw page fetch; all three together under 350k tokens
(raised from 150k by owner order 2026-12-03: "cap them to 350... capping tokens reduces the
quality of work").
- [ ] ALL revise items triaged: APPLIED / REJECTED-with-reason (record in LEDGER.md)
- [ ] Re-run preflight + build after revisions

### Phase 6 — Assets + publish battery
- [ ] Diagram: generator script in scripts/ (XML-valid, SMIL animate, ?v= cache-bust,
      visual render-and-LOOK via qlmanage before ship)
- [ ] GIF for the owner's LinkedIn: PIL-frame version into seo/assets/
- [ ] THEN RUN THE SKILL `publish-essay` (pre-learned, about 30k tokens): local
      published_check -> commit + push -> live published_check (waits for the deploy,
      verifies H1, meta, canonical, JSON-LD, dates, content survived, every reference 200,
      sitemap, index) -> phone width by three fixed Playwright calls -> IndexNow script ->
      Search Console by four fixed browser calls -> ledger row + bridge item.
- [ ] LINKEDIN POST KIT (owner order 2026-11-23, standing output; written with the
      `linkedin-post` skill since 2026-12-03): Shape A post (the free-tool utility post),
      Shape B as the second variant when the subject is in the news that week, each
      scored with `python3 {{TOOLS_DIR}}/hook-check/hook_check.py <file> --label "<slug>-<variant>"`
      + the GIF + first-comment link line + WhatsApp one-liner, delivered IN CHAT and
      put at the top of seo/POSTS.md. PASS = no FAIL line (first line under 210
      characters, no introduction, no cliches, hook score 65 or more); WARN lines are
      read and fixed when cheap; INFO lines are not signals (detect.py human score is
      advice since 12-03: the old definition failed 7 of the 8 proven posts). Every
      number in a post must be in the essay; every finding credited to who made it.
      Owner posts manually; agent never touches LinkedIn. Outcome at 3 and 7 days with
      `{{TOOLS_DIR}}/hook-check/li_counts.py`.
- [ ] FIRST MONDAY of the month: refresh /lab-receipts with fresh dated numbers
      (traffic, agents, costs, verdicts) — the "state of the lab" lives HERE, not a
      new content lane (owner order: no dilution of positioning)
- [ ] LEDGER.md row: crucible scores, applied/rejected list, check-date +14d

### Phase 7 — Live recheck (owner order 2026-11-29: "once everything is done, it has to be
rechecked again... the published content has to be mobile friendly")
Runs on the LIVE URL after the deploy finishes, never on the local build. Since
2026-12-01 the mechanical half is code and the whole phase lives in the `publish-essay`
skill (about 30k tokens, no subagents):
- [ ] `python3 scripts/published_check.py <slug>`: waits for the deploy, then verifies
      every checklist detail on the served page (H1, meta, canonical, FAQPage JSON-LD,
      datePublished, first paragraph and closing survived, share image, figure, every
      reference and internal link 200, sitemap, writing index). Exit 0 = PASS.
- [ ] Mobile-friendly at 390x844: browser_navigate, browser_resize 390x844, ONE
      browser_evaluate returning scrollWidth and any element past the edge. PASS when
      scrollWidth equals 390 and nothing but hidden table header cells is past the edge.
      Do NOT use headless Chrome screenshots for width: they crop a wider layout and
      look like a fault that is not there. Screenshots only when a NEW diagram ships
      (look at the figure once; design diagrams on a canvas narrow enough that the type
      survives a 0.4x shrink).
- [ ] Speed on the live URL: `node {{ATLAS_HOME}}/tools/measure-page.mjs <url>`
- [ ] Search Console listing: the four fixed browser calls in the `publish-essay` skill,
      confirmed by the "Indexing requested" text; then `python3 scripts/indexnow.py <url>`.
- [ ] No "final independent recheck" subagent any more: the fact-versus-source table comes
      from the SEO persona in Phase 5 and the mechanical checks come from
      published_check.py. Only when an essay changes AFTER its review (a new fact, a new
      claim) does one fresh reviewer look at the changed passage alone, under 150 words.
- [ ] The report to the owner names anything his brief did not cover (the pre-committed
      measurement verdict date, internal links in and out, and that the one check no
      reviewer can replace is his own read)

## Phase R — Retrofit loop (when a SHIPPED essay fails a new or missed check)
The checklist is allowed to grow after essays ship. When it does (new skill absorbed,
new gate, owner review, or audit):
- [ ] Run the new/missed phases against the LIVE entry (source in essays.ts)
- [ ] Findings split: MECHANICAL (typographic tells, reflex words) = fix immediately,
      re-run preflight + build, redeploy, ping IndexNow; JUDGMENT (a deliberate
      construction the rule would ban) = keep only with a recorded reason
- [ ] LEDGER.md row: what failed, what was fixed, what was kept-and-why
- [ ] If the same miss escapes twice, promote it into preflight (deterministic gate
      with a selftest fixture) so it can never reach a reader again
This is the improvement loop: check grows -> live text re-judged -> fix or justified
keep -> repeat offenders become code.

## What this replaces / supersedes
The generic 3-cycle crucible (Skeptical Buyer / SERP Competitor / Editor) is RETIRED
for essays. The three personas above ARE those cycles, upgraded with the anti-vibe
and AEO layers. EDITORIAL-PROTOCOL.md remains the constitution; this file is the
operational checklist it points at.

## Enforcement chain (why this survives 50 days without chat memory)
Cron automation prompt → "run per seo/PLAYBOOK.md" → PLAYBOOK build step →
THIS checklist (absolute path) → persona files + preflight gates + anti-vibe skill.
Every link is a file on disk read fresh by whatever session wakes up. Nothing
depends on remembering this conversation.
