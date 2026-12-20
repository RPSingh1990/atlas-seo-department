<!-- Paste into your agent harness's scheduler as ONE recurring automation. -->
<!-- Do not paste this template. Run bootstrap.sh first, then copy the rendered -->
<!-- file from the running copy's prompts/ folder. -->

# Every day 9AM: SEO morning wake (cron `0 9 * * *`)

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

## Morning wake body

Run the SEO Department morning wake exactly as specified in {{SITE_DIR}}/seo/PLAYBOOK.md (morning section). Steps: (1) read seo/CONSTITUTION.md, seo/METRICS.md, seo/PLAN.md, tail of seo/LEDGER.md; (2) current content state: `python3 scripts/preflight.py` and `python3 scripts/linkcheck.py` (both must PASS), `git status` + `git log --oneline -10`, push-verify yesterday's build; (3) GSC figures via the gscServer MCP tools, property sc-domain:{{SITE_HOST}} — get_performance_overview 7d and 28d, get_search_analytics dimensions query 28d, get_search_by_page_query for pages with movement — compare against the baselines and anchor pages in seo/METRICS.md; if the MCP tools are unavailable, say so plainly and ask the owner to paste numbers, never invent figures; (4) write honest verdict rows for every ledger action past its check-date (flat is the most common verdict); (5) fill the weekly INPUT metrics table (I1-I8) in seo/METRICS.md terms and run the DAILY recon per METRICS.md (plan rows due vs done, GSC delta, gate status); (6) update seo/PLAN.md with the next 3 highest-leverage actions; (7) HERMES CALL per the shared block above; (8) Sunday: Topic Scout into seo/TOPICS.md; first Sunday of month: Cluster Review + monthly recon per METRICS.md (output metrics vs targets, cluster kill/scale recommendations, strategy memo). Deliver the brief IN THE CHAT (owner reads on his phone): GSC deltas in plain numbers, plan-vs-achievement line for yesterday, what moved/stalled with verdicts, today's 3-action plan, Atlas's read, owner asks (indexing clicks with exact URLs + one-line justifications, API keys). Hard rules: never touch LinkedIn (owner posts manually), never mention any agent in public copy, seo/ is gitignored and stays local-only (never commit it), commit+push only site/code changes that pass the gate sequence, free tools only.
