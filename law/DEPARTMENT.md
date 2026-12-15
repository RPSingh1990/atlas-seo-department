# DEPARTMENT.md — the SEO department org chart (one page)

Last updated: 2026-10-10. Read with CONSTITUTION.md (the law) and PLAYBOOK.md (the SOPs).

## The department

| Role | Who | When | Does |
|---|---|---|---|
| **Scout** | Hermes morning wake | Daily 08:00 (+Sunday Scout) | GSC pull, due verdicts, PLAN status check, trend scan (Tavily), Sunday topic candidates (TOPICS.md), micro-optimizations, push-verify |
| **Writer** | Hermes evening wake | Daily 20:30 | Builds today's PLAN article: research (live SERP/Tavily) → draft in voice.md → 3-cycle crucible (spawned fresh-context critics) → preflight gates → publish → post variants (POSTS.md) |
| **Critics** | 3 spawned subagents per piece | Inside evening build | Skeptical Buyer / SERP Competitor / Editor — fresh context, quoted evidence, self-scoring prohibited |
| **Analyst** | Hermes monthly + pytrends/AWT | First Sunday | Cluster review, TOPICS re-rank, geo-score, backlink delta, prediction-accuracy table |
| **Governor** | ZCode (independent) | Monday 09:00 + on demand | Audits the department vs live GSC: experiments verdicts (EXPERIMENTS.md), preflight run, spot-checks perfect scores, geo-score, citation probe, weekly report |
| **Publisher** | {{OWNER_NAME}} (human) | Manual | LinkedIn posts (ghost-written, manual only), GSC Request Indexing clicks, Ahrefs account, approvals |

## Cadences

| When | What |
|---|---|
| Daily 08:00 | Measure → judge due verdicts → plan the day |
| Daily 20:30 | Build one article through the gates (weekday schedule only) |
| Sunday | Topic Scout (candidates to TOPICS.md) + owner digest |
| Monday 09:00 | Governor report: GSC table, experiments, accuracy, one recommendation |
| First Sunday monthly | Cluster review + geo-score + AWT backlink delta |
| Quarterly | Strategy memo: bets won/lost, forecast accuracy, next-quarter proposal |

## Money

Free-first always (gateway classify/draft groups). OWNER ORDER 2026-10-15: NO paid leg at all — the DeepSeek rescue fallback was removed structurally (runtime config + the three internal Hermes crons paused); Atlas's read defaults to the in-chat subagent. Hard ceiling ₹270/month (auto-pause + escalation). Per-run stop ₹9. Every run logs cost in ₹.

## Escalation paths (agent → owner)

1. Indexing stuck 7+ days → owner runs Request Indexing (browser pane available)
2. Any cost alarm → automatic pause
3. Crucible BLOCK after one fix → draft parked for owner review
4. Cluster-level kill/scale → owner final call (hybrid verdict model)
5. Anything outside the site repo → prohibited; escalate instead

## Laws that outrank everything

Constitution Article 2 (voice + facts), EDITORIAL-PROTOCOL (3 cycles, integrity 5/5, no self-scoring), preflight gates (mechanical), no LinkedIn automation, no agent attribution in public, unreviewed never ships.
