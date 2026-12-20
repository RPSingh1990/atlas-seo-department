# Twice-Daily SEO Wakes — automation specs (owner order 2026-10-13, updated 2026-10-14)

Owner orders: "Wake up everyday, 2 times a day. Look at current content, latest content,
search console figure and build a plan to get better at SEO." + "With every wake you need
to call the Hermes agent to think in this chat window, the SEO agent we built." +
"Input and output metrics on a monthly and weekly level, daily/weekly/monthly recon of
plan vs achievement" (-> seo/METRICS.md).

Platform note: the ZCode session that drafted these could not create crons (session bound
to a pre-existing scheduled task). Recreate the automations from any fresh chat with the
prompts below, verbatim. Times: morning 09:00, evening 19:00 (owner's fixed hybrid slot).

Creation status 2026-10-14: Automation 1 (morning) CREATED and live —
automation-<morning-wake-id>, cron 0 9 * * * (prompt = shared block +
Automation 1 body verbatim). Automation 2 (evening) still PENDING — the platform allows
only ONE new automation per session, so it needs one more fresh chat. Next fresh chat:
create ONLY Automation 2, do not duplicate the morning wake.
Update 2026-10-20: the paste line was sent into THIS bound session and was rejected
again. It must be sent in a BRAND-NEW chat (new conversation, not this wake session, not
the morning wake's session) — then verify with a CronList that exactly one
"Every day 7PM — SEO evening wake" exists.

Update 2026-11-29 (SESSION MOVE - WITHDRAWN the same day): a session move was planned
because replies in the original wake chat drifted into Chinese, and
seo/HANDOFF-NEW-SESSION.md was written for it. The owner then chose to STAY in the
original chat ("OK, you're working, so we'll stick with this chat"), so the move is on
hold and that handoff file is kept only in case he asks for it later. What is true now:
the morning wake automation-<morning-wake-id> (cron 0 9 * * *) in
this chat is still the ONLY live wake; no new automation was created and nothing was
deleted. Anyone setting up a new session follows the handoff file only on the owner's
word, then verifies with CronList that exactly one morning wake exists.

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

## Cost incident 2026-10-15 (closed — do not undo)

The Hermes runtime ran its OWN department crons (seo-morning 08:00, seo-evening 20:30,
seo-scout Sun 08:00) with fallback_model `deep` = DeepSeek V3.1: every free-chain
hard-fail became paid rescue calls (~$2.51 on Oct 14 alone, until OpenRouter returned
HTTP 402 credits-exhausted at 21:15 and killed the evening build mid-crucible). Fix,
owner-ordered: fallback removed from ~/.hermes/config.yaml, all three internal crons
PAUSED (resume only if the owner ever asks: `hermes cron resume <id>`), gateway
restarted, verified "Available Model Group Fallbacks=None". The ZCode automations in
this chat are the ONLY wake system.

Layer 2, same night (owner order: Atlas must not reach OpenRouter PAID keys via LiteLLM,
free groups are the maximum): **ATLAS-COST-FENCE v1** wraps all three hermes entry points
(~/.local/bin/hermes, hermes-agent, hermes-acp; originals preserved as *.real). Any
invocation from THIS REPO is refused (exit 2) if it names a paid model (-m deep, judge,
dex/*, alfred/*) or if ~/.hermes/config.yaml contains paid targets or a paid fallback —
tamper-tested. Invocations from other directories pass through untouched (FundHouse's
supervisor never uses the hermes CLI). Daily 09:15 guard LaunchAgent
com.example.atlas-cost-guard (script: ~/ZCodeProject/scripts/atlas-cost-guard.sh) verifies
fence intact + config free-only + the 3 crons still paused, and fires a macOS
notification on violation (alarm negative-tested). Honest gateway-layer limit: LiteLLM
runs ONE shared master key with no spend database, so the gateway cannot tell Atlas from
Dex — per-caller model ACL needs the Neon-Postgres + virtual-keys upgrade (offered to
the owner). If a future `uv tool upgrade hermes-agent` overwrites the wrappers, the
daily guard alerts; re-apply by renaming the binaries to *.real and restoring the
wrapper scripts (marker: "ATLAS-COST-FENCE v1").

## Automation 1 — morning wake (cron `0 9 * * *`, recurring, title "Every day 9AM — SEO morning wake")

Run the SEO Department morning wake exactly as specified in {{SITE_DIR}}/seo/PLAYBOOK.md (morning section). Steps: (1) read seo/CONSTITUTION.md, seo/METRICS.md, seo/PLAN.md, tail of seo/LEDGER.md; (2) current content state: `python3 scripts/preflight.py` and `python3 scripts/linkcheck.py` (both must PASS), `git status` + `git log --oneline -10`, push-verify yesterday's build; (3) GSC figures via the gscServer MCP tools, property sc-domain:{{SITE_HOST}} — get_performance_overview 7d and 28d, get_search_analytics dimensions query 28d, get_search_by_page_query for pages with movement — compare against the baselines and anchor pages in seo/METRICS.md; if the MCP tools are unavailable, say so plainly and ask the owner to paste numbers, never invent figures; (4) write honest verdict rows for every ledger action past its check-date (flat is the most common verdict); (5) fill the weekly INPUT metrics table (I1-I8) in seo/METRICS.md terms and run the DAILY recon per METRICS.md (plan rows due vs done, GSC delta, gate status); (6) update seo/PLAN.md with the next 3 highest-leverage actions; (7) HERMES CALL per the shared block above; (8) Sunday: Topic Scout into seo/TOPICS.md; first Sunday of month: Cluster Review + monthly recon per METRICS.md (output metrics vs targets, cluster kill/scale recommendations, strategy memo). Deliver the brief IN THE CHAT (owner reads on his phone): GSC deltas in plain numbers, plan-vs-achievement line for yesterday, what moved/stalled with verdicts, today's 3-action plan, Atlas's read, owner asks (indexing clicks with exact URLs + one-line justifications, API keys). Hard rules: never touch LinkedIn (owner posts manually), never mention any agent in public copy, seo/ is gitignored and stays local-only (never commit it), commit+push only site/code changes that pass the gate sequence, free tools only.

## Automation 2 — evening wake (cron `0 19 * * *`, recurring, title "Every day 7PM — SEO evening wake")

Run the SEO Department evening wake exactly as specified in {{SITE_DIR}}/seo/PLAYBOOK.md (evening section), in hybrid mode (owner reviews in this chat). Steps: (1) SCHEDULE GUARD first — build only if seo/PLAN.md has a row dated today and it is not already shipped; otherwise run measurement-only (GSC pull, due verdicts, push-verify) and stop with a 3-line summary; (2) draft the queued item to the depth standard: 900-1,200 words, at least 5 inline [label](url) references PLUS a references block with at least 2 items dated 2024+ (label the years), an animated diagram via scripts/make-diagram.py patterns (versioned filename, ?v= cache-bust), sentence-case h2s, first-person voice per seo/voice.md, contractions on, zero invented numbers (allowlist in scripts/preflight.py); (3) crucible per seo/EDITORIAL-PROTOCOL.md — three cycles, each critique in a fresh-context subagent, self-scoring prohibited; (4) gate battery: `python3 scripts/preflight.py --selftest && python3 scripts/preflight.py && python3 scripts/linkcheck.py --network`, then `npm run build`; (5) HERMES CALL per the shared block above — feed it the draft's thesis + the day's GSC numbers, ask for the strongest counter-argument a skeptical buyer would raise, and address it in the chat brief; (6) PRESENT THE FULL DRAFT IN THIS CHAT (title, dek, full text, diagram, references, Atlas's read) and WAIT — publishing happens only after the owner's GO in chat (human read is mandatory before ship); after GO: wire the page, sitemap, OG image, internal links from 2 existing pages, commit AND push, run the publish-verification battery on the live URL, ledger rows (incl. "Request Indexing: <url>" for the owner), and 2 LinkedIn post variants + first-comment into seo/POSTS.md scored PASS 70+ by humanize.py + detect.py. Never automate LinkedIn, never mention agents publicly, seo/ stays local-only.

## Recon summary (details in seo/METRICS.md)

- DAILY (both wakes): plan rows due vs done + GSC delta vs anchor baselines + gate status.
- WEEKLY (Mon morning wake): input metrics I1-I8 vs targets, output movement, sprint %
  complete, experiment verdicts. Mon 09:00 governor automation audits it independently.
- MONTHLY (first Sunday): output metrics O1-O8 vs targets, cluster review, geo-score,
  backlink delta, strategy memo with ONE structural system improvement.
- Every recon ends in the improvement loop: new gate, doctrine line, or measurement change
  — or an explicit statement that none is warranted.

## Existing (keep, do not duplicate)

- Weekly governor report — SEO dept audit + GSC, Mon 09:00 (automation-<governor-id>). Independent
  audit lane; the department never grades its own homework.
