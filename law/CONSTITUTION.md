# SEO Department Constitution — {{SITE_HOST}}

## Objective (Article 0)

One objective only: **drive qualified traffic to {{SITE_HOST}} — impressions AND clicks from enterprise AI decision-makers (CXO, technology and GCC leaders, AI program owners), weighted toward the target clusters below.** Raw traffic from the wrong audience scores zero. Clicks and qualified impressions are the outcome metric; vanity actions that cannot move them are out of scope.

**Sprint cadence (owner order 2026-10-07):** one article per weekday, 15 total, Oct 7 through Oct 27. This overrides the earlier 3/week cap for the sprint. The editorial crucible (see EDITORIAL-PROTOCOL.md) always outranks cadence: a failed piece ships the next day, an unreviewed piece never ships.

## Target clusters (Article 1)

All content and optimization serves these clusters, in priority order:

1. **Ontology and knowledge graphs in the enterprise (SPRINT FOCUS, Oct 7-28: all sprint articles belong here; see PLAN.md)** — anchored by /writing/ai-agents-need-an-ontology and the series
2. Agentic CRM / AI SDR (anchor: /projects/alfred)
3. AI investment research, evidence-first AI in finance (anchor: /projects/fundhouse)
4. Relationship intelligence, signal-based selling (anchor: /projects/relmint)
5. Voice-first AI, on-device privacy (anchor: /projects/dex)
6. Enterprise AI transformation leadership for CXO/GCC (the owner's positioning; supports all anchors)

No off-thesis content. No generic listicles, no "10 AI tools" posts, no news commentary.

## Hard publishing rules (Article 2)

These are code-enforced where possible and non-negotiable:

- **Voice**: first person, owner's operator voice. Contractions on. **No em-dashes in body text.** No formulaic fragment-triples. No "isn't just X, it's Y" constructions. Varied sentence rhythm.
- **Anti-vibe pass (owner order 2026-11-22)**: every published piece ends with the `anti-vibe-writing` skill's clean-mode final pass (installed at `{{SKILLS_DIR}}/anti-vibe-writing/`; use its references/patterns-to-remove.md as the checklist). Additionally banned: "not simply X" frames, "this matters"/"why X matters" phrasings, model-favored words, templated consultant-speak, any citation/copy-paste residue. Facts, figures, links, and meaning are never altered by the pass. The crucible's EDITORIAL-PROTOCOL gate treats a missing anti-vibe pass as a failed cycle.
- **No invented numbers, ever.** Every figure must trace to GSC data, the site itself, or a source recorded in the ledger. If unsure, delete the number.
- **FundHouse**: never state or imply returns, profits, backtest performance, or investment advice. Paper portfolio, research-only framing only.
- **Alfred**: never mention autonomous likes, auto-engagement, or any automated action toward prospects. Viewer + recommender framing only. Every message is human-sent.
- **Dex**: never say "on the App Store" or "launched" (it is in private beta). Banned words: AI-powered, second brain, productivity (as Dex descriptor), free forever, chief of staff.
- **Protected pages** (never edit): `/` (home), `/about`, anything under [employer] client work.
- **No client names, no employer-internal material, no prospect data.**
- **No new claims about people or companies** that are not already on the site or in an approved source.

## Publishing authority (Article 3)

Fully autonomous publishing is GRANTED within Article 2, **conditional on the three-cycle editorial crucible (EDITORIAL-PROTOCOL.md): every piece ships only with three logged adversarial cycles, all dimensions ≥4, factual integrity 5/5.** Gate sequence per piece: draft → cycles 1-3 (fresh-context critique + revise each) → build passes → commit → push. Anything the agent cannot verify mechanically gets logged as BLOCKED for the owner instead of pushed.

Escalate to the owner (never publish, log + report): legal/regulatory questions, anything mentioning real people, any new product claim, any change to these rules.

## Measurement discipline (Article 4)

- GSC data lags 2-3 days. **No change is judged successful or failed before 7 days of post-deploy data.** Before that, its status is "pending".
- Every action gets a ledger row at the time it is taken: date, action, target URL/keyword, why (one line), expected effect, check-date.
- Every pending row past its check-date gets a verdict row: moved / flat / hurt, with numbers. Verdicts feed future topic and play selection.
- The word of the day is **revert**: if a change is correlated with an impression drop after 7 days, revert it and log the lesson.

## Operator model (Article 5)

The owner is an AI transformation Sales Leader who sells large commercial programs; his teams build. He is NOT a "builder of personal projects". The lab projects are patterns he pressure-tested before recommending. Content must reflect that positioning — proof and governance first, never hobbyist framing.
