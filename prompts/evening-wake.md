<!-- Paste into your agent harness's scheduler as ONE recurring automation. -->
<!-- Do not paste this template. Run bootstrap.sh first, then copy the rendered -->
<!-- file from the running copy's prompts/ folder. -->

# Every day 7PM: SEO evening wake (cron `0 19 * * *`) - DORMANT on the reference machine

The reference machine runs the morning wake only; essays are built on the owner's
same-day order, in chat. Keep this prompt for the day an evening build is wanted.
One update against WAKES.md: the post gate is hook_check.py, not the old
humanize.py + detect.py pair that was retired on 2026-12-03.

## Shared block

Shared facts for both wakes:
- Repo: {{SITE_DIR}}. Runbook: seo/PLAYBOOK.md. Metrics: seo/METRICS.md.
- GSC property: sc-domain:{{SITE_HOST}} (gscServer MCP tools).
- AUDIENCE FIRST (standing duty, owner order 2026-11-23 and 2026-11-29; reporting
  standard owner order 2026-12-20): the brief IS the standard report, in one shape
  every wake. Save the day's search snapshot first (shape in
  seo/REPORTING-STANDARD.md section 6), then run
  `python3 {{SITE_DIR}}/seo/standard_report.py --days 7 --gsc
  {{SITE_DIR}}/seo/results/gsc-snapshot-<today>.json`. Part A is
  the site: who came (real page loads against page views that sent nothing else,
  sources), how they read (scroll depth, reach, time, speed), what search gave
  back. Part B is Atlas: days with a record, essays shipped, due rows, open asks.
  Then the same in plain words and one "read this first" line. Paste it whole, then
  add Atlas's read. LinkedIn viewers lead the brief: they come from Alfred's
  handoff at {{BRIDGE_DIR}}/alfred-to-atlas/ (contract:
  {{BRIDGE_DIR}}/CONTRACT.md). If the report says the Alfred pipeline
  is stale or REJECTED a file, repeat that line verbatim and leave the audience at
  "unknown"; never fill it with a guess. Counts only: never repeat a viewer's name
  in the brief or in any published copy. The five source scripts stay for
  drill-down and for the self-test in REPORTING-STANDARD.md section 7.
- Atlas writes its half of the bridge when an essay ships or a LinkedIn post kit is
  delivered: one item in `{{BRIDGE_DIR}}/atlas-to-alfred/content-YYYY-MM-DD.json`
  (schema `atlas-to-alfred/content@1`, shape in CONTRACT.md). Atlas never writes into
  `alfred-to-atlas/` and never edits anything under `{{WORKSPACE}}/li-outreach/`;
  Alfred work is requested by handing the owner a prompt for the Alfred chat.
- ATLAS'S READ (mandatory every wake, owner order 2026-10-13; cost rule owner order
  2026-10-15): after gathering GSC + content state, get the department agent's read by
  spawning ONE fresh-context subagent IN THIS CHAT (it must not have seen the wake's
  work): give it the numbers, the plan state, and the question 'given plan vs
  achievement, what are the 3 highest-leverage moves and what are we missing?'; ask for
  under 150 words. Label its answer "Atlas's read" in the brief. Optional alternative,
  only if the free gateway leg is healthy: `~/.local/bin/hermes -z "<same ask>" --cli`.
  PAID IS FORBIDDEN: the DeepSeek `deep` fallback was removed from ~/.hermes/config.yaml
  on 2026-10-15 after silently burning ~$2.51/day in rescue calls; if a call fails at $0,
  say so in the brief and continue — never let the wake die on it, never rescue with paid.

## Evening wake body

Run the SEO Department evening wake exactly as specified in {{SITE_DIR}}/seo/PLAYBOOK.md (evening section), in hybrid mode (owner reviews in this chat). Steps: (1) SCHEDULE GUARD first — build only if seo/PLAN.md has a row dated today and it is not already shipped; otherwise run measurement-only (GSC pull, due verdicts, push-verify) and stop with a 3-line summary; (2) draft the queued item to the depth standard: 900-1,200 words, at least 5 inline [label](url) references PLUS a references block with at least 2 items dated 2024+ (label the years), an animated diagram via scripts/make-diagram.py patterns (versioned filename, ?v= cache-bust), sentence-case h2s, first-person voice per seo/voice.md, contractions on, zero invented numbers (allowlist in scripts/preflight.py); (3) crucible per seo/EDITORIAL-PROTOCOL.md — three cycles, each critique in a fresh-context subagent, self-scoring prohibited; (4) gate battery: `python3 scripts/preflight.py --selftest && python3 scripts/preflight.py && python3 scripts/linkcheck.py --network`, then `npm run build`; (5) HERMES CALL per the shared block above — feed it the draft's thesis + the day's GSC numbers, ask for the strongest counter-argument a skeptical buyer would raise, and address it in the chat brief; (6) PRESENT THE FULL DRAFT IN THIS CHAT (title, dek, full text, diagram, references, Atlas's read) and WAIT — publishing happens only after the owner's GO in chat (human read is mandatory before ship); after GO: wire the page, sitemap, OG image, internal links from 2 existing pages, commit AND push, run the publish-verification battery on the live URL, ledger rows (incl. "Request Indexing: <url>" for the owner), and 2 LinkedIn post variants + first-comment into seo/POSTS.md gated by `{{TOOLS_DIR}}/hook-check/hook_check.py` (PASS = no FAIL line, hook 65+). Never automate LinkedIn, never mention agents publicly, seo/ stays local-only.
