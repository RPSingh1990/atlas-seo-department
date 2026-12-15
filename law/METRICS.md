# METRICS — objective, input/output metrics, and recon cadences

Owner order 2026-10-13: "Do we have a plan and objective? Input and output metrics on a
monthly and weekly level. Things we track. Build a plan and improve upon every wake cycle,
and a system for daily, weekly and monthly recon of plan vs achievement — and how to get
better." This file is the single source of truth. Wakes read it every run.

## Objective (north star)

Earn qualified traffic that converts: impressions AND clicks from enterprise AI
decision-makers (CXO, technology and GCC leaders) on the constitution clusters, turning
{{SITE_HOST}} into proof that compounds into inbound conversations for {{OWNER_NAME}}'s AI
transformation practice. Traffic from the wrong audience scores zero. (Source:
seo/CONSTITUTION.md — unchanged.)

## The metrics tree

### OUTPUT metrics (lagging — what the market gives us; tracked monthly, reviewed weekly)

| # | Metric | Baseline (2026-10-14) | Nov target | Dec target |
|---|--------|----------------------|------------|------------|
| O1 | Non-brand clicks / month | 0 | 20 | 60 |
| O2 | Non-brand impressions / month | 137 | 400 | 1,200 |
| O3 | Queries in top 10 | 2 (brand-adjacent home terms) | 5 | 10 |
| O4 | Queries in top 20 | 4 | 10 | 20 |
| O5 | Indexed pages | 12 of 24 submitted | 24 | 30 |
| O6 | Referring domains | 0 verified | 3 | 8 |
| O7 | AI-engine citations (geo-score; 2-probe check) | 73/100, not cited | ≥75, 1 of 2 | ≥80, 2 of 2 |
| O8 | Qualified inbound (ICP LI DM / comment / email) | 0 | 2 | 5 |

Anchor pages today: ontology essay 27 imp @ 5.6, graphrag 19 imp @ 35.2 (position is the
problem there, not relevance), home 67 imp @ 7.5. Last-7-days share of 28-day impressions:
57% — the sprint is compounding; keep shipping.

### INPUT metrics (leading — what we control; tracked weekly, checked every wake)

| # | Metric | Weekly target |
|---|--------|---------------|
| I1 | Depth articles shipped through the full crucible | 2 (floor 1; constitution cap 3) |
| I2 | Gate-battery green rate at publish | 100% (preflight + linkcheck + build) |
| I3 | Internal links added between essays/case studies | ≥4 |
| I4 | New URLs requested for indexing within 3 days of publish | 100% (owner clicks; we prepare) |
| I5 | Backlink actions (crossposts once keys arrive, list PRs, guest notes) | ≥1 |
| I6 | LI post variants supplied (owner posts manually) + first comment | 2 per published article |
| I7 | Department cost | ≤ $0.50/wk, ₹0 baseline (free-first; hard cap $3/mo) |
| I8 | Fresh-context crucible scores | all dimensions ≥4, integrity 5 |

## What we track (and where)

- GSC (every wake): clicks, impressions, position — site-wide + per anchor page + top queries.
  Anchor-page pulls MUST use the page dimension (advanced analytics, dimensions=page); the
  per-page-query endpoint drops anonymized queries and undercounts badly (validated
  2026-10-14: ontology essay 27 imp via page dimension vs 1 via per-page-query).
- LEDGER.md (every action): the append-only record; every row has a check-date — this is
  what makes recon possible.
- PLAN.md (every wake): the plan; rows dated; statuses updated at each wake.
- EXPERIMENTS.md (weekly): H-cards with success/kill rules; verdicts written when windows close.
- TOPICS.md (Sunday): scored topic backlog.
- Metric snapshots: appended to LEDGER.md as verdict rows; monthly rollup in the first
  Sunday digest. Never keep numbers only in chat.

## Recon — plan vs achievement, three cadences

### Daily (both wakes, ~5 min)
1. PLAN.md rows due today vs done. Missed = rescheduled with a reason (no silent slips).
2. GSC delta vs the anchor-page baselines above (impressions, position).
3. Gate status: preflight + linkcheck green?
Output: today's 3-action plan in chat. If the same action slips 2 days running, it gets
re-examined at the weekly recon (wrong size, wrong owner, or wrong plan).

### Weekly (Monday morning wake + Mon 09:00 governor automation)
1. INPUT metrics table filled against targets (I1-I8). Miss = one-line root cause.
2. OUTPUT movement: O1-O8 week-over-week deltas from LEDGER rows.
3. Sprint % complete: articles shipped vs scheduled (PLAN.md).
4. Experiments past window: verdicts written with exact numbers (kill/scale per card rules).
5. Plan fix: next week's PLAN rows adjusted from evidence, not vibes.
The Monday governor run independently audits this recon (the department never grades its
own homework); cluster kill/scale calls are recommended by us, decided by the owner.

### Monthly (first Sunday Cluster Review + digest)
1. O1-O8 vs monthly targets — full table in chat + LEDGER.
2. Cluster review: impressions by cluster vs plan; kill/scale recommendations.
3. geo-score re-run + AI-citation probe; backlink delta (when Ahrefs verified).
4. Strategy memo: what worked (double down), what stalled (change or stop), what's missing
   (new experiment card), and ONE structural improvement to the system itself.

## How to get better (the improvement loop — every recon ends here)

Every incident, miss, or owner review round must end in one of:
1. a NEW GATE (deterministic, in scripts/preflight.py or linkcheck.py, with a selftest
   fixture) — if it can be checked mechanically, it must be;
2. a DOCTRINE line in EDITORIAL-PROTOCOL.md — if it is a judgment rule;
3. a MEASUREMENT change in this file — if we were blind to it.
Pattern is proven: Palantir 404 → linkcheck gate; static diagram + stale refs → animation +
freshness gates; reading-time lies → 30% tolerance gate; duplicate essay numbers → kicker
gate. A recon that produces no gate/doctrine/measurement change must say so explicitly.

## Cost discipline

Free-first always: gateway free groups, GSC MCP, free health checks. OWNER ORDER 2026-10-15:
NO paid leg for Atlas — the DeepSeek rescue fallback was removed from the runtime config
(burned ~$2.51/day silently); Atlas's read is done in-chat (session model, $0 marginal) or
on free gateway groups only. A failed free call is logged and skipped, never rescued with
paid. Every autonomous run logs an estimated cost
line; > $0.10/run stops and escalates. Monthly ceiling $3 (~₹270).

## Standing baseline snapshot (2026-10-18, GSC 28d)

1 click · 185 impressions · avg pos 15.2 · anchor: ontology 49@15.9 (0 clicks - CTR is
the bottleneck), graphrag 33@40.5 (BUT pos 9 on the closed-compound "graphrag vs vector
rag" spelling = title-match works; spaced variants 49-58), home 65@7.3, alfred 9@5.3
(first non-brand click: "alfred crm") · ai-sdr essay 1@11 · "ontology for ai agents"
14@39 · last-7d = 48% of 28d impressions.
