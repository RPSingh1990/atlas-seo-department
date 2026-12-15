# Editorial Protocol — The Three-Cycle Crucible

Every article and essay passes this before publish. No exceptions, no overrides. Runtime-agnostic: Hermes evening builds and any human/agent writer follow the same file.

## Objective (the lens every adversary uses)

Maximize QUALIFIED traffic: impressions AND clicks from enterprise AI decision-makers (CXO, technology and GCC leaders, AI program owners) on the five constitution clusters. Traffic from the wrong audience scores zero. A piece that ranks but doesn't serve this audience is a failure.

## The three cycles

Each cycle = write/revise → adversarial attack (FRESH context, an agent that never saw the writing) → revise. Three different adversaries. Scores logged in LEDGER.md per cycle.

### Cycle 1 — The Skeptical Buyer (audience)
Persona: a GCC or CXO leader with 10 minutes and budget authority, reading this exact piece.
Attacks:
- Does every section earn its place for a practitioner, or is it SEO padding?
- Practitioner value or theater? Would this reader forward it to a colleague?
- Does the CTA fit someone who can sign a decision?
Scores: audience-value 0-5, intent-match 0-5.

### Cycle 2 — The SERP Competitor (search reality)
Persona: the live page-1 results for the target query (review them with web search).
Attacks:
- How does this beat what ranks today? Name the specific beaten weakness.
- Title/dek promise vs body delivery. Any promise the body doesn't cash?
- Which exact query does this win? Named or vague?
Scores: search-intent 0-5, differentiation 0-5.

### Cycle 3 — The Editor (voice and facts)
Attacks, in order:
- 0. MECHANICAL GATE (run first, deterministic, in the repo). Exit 1 = blocked, regardless of any LLM critique score:
  - `python3 scripts/preflight.py --selftest` — the gates test themselves against known-bad fixtures (a gate that passes a known-bad fixture is a broken gate).
  - `python3 scripts/preflight.py` — 11 gates: number-audit (percent/multiplier vs traceable-facts allowlist), em-dash, banned words, contractions ≥ 3, ai-tells, reading-time vs word count, references block ≥ 3 sourced URLs, figure/diagram block, depth ≥ 900 words, structure (related links, caseStudy), slug-unique. Fix the draft or add the fact with justification to the script. No essay proceeds past a failing audit.
  - `python3 scripts/linkcheck.py` — internal routes (every href resolves to a real page or public file), assets (ogImage/figure src exist), github-guard (no github.com links in src; repos are private). `--network` additionally live-checks every external URL (404/410/5xx = fail; SSRF-hardened). The 2026-10-12 Ahrefs crawl found a sitemap URL that 404'd (essay data without a route folder) and dead outbound links — this gate exists so nothing of the kind ships again.
- Body em-dashes = fail. Contractions on. No fragment-triples, no "not just X but Y".
- Every number must trace to the site's real systems, the ledger, or a source already cited on the site. Invented number = automatic fail, integrity 0.
- Banned words per project (Dex list: AI-powered, second brain, productivity, free forever, chief of staff). Positioning: never hobbyist, never "I built it", lab = pressure-tested patterns.
- Diagrams: render and LOOK at every new/changed diagram before publish (qlmanage → PNG → inspect): text inside boxes, nothing clipped at edges, valid XML (a raw `&` silently kills the whole SVG), arrows pointing the way the argument runs. The 2026-10-12 pass caught four such defects the generator itself did not know it was making.
- Line-level: cut 10% without losing meaning?
Scores: voice 0-5, factual-integrity 0-5.

## Hard rules

- Publish gate: all six dimensions ≥ 4, factual integrity exactly 5. Build checks (lint/build/guardrail greps) after.
- Depth-mode spec (flagships): 900-1,200 words, ≥5 external references as inline [label](url) links PLUS a references block (every URL curl-verified 200 before embedding) with a MIX of canonical roots and recent evidence: ≥ 2 items dated within the last ~24 months, years labeled. Reference walls that are only classic (1993/2001) read stale to enterprise buyers — the references-fresh gate blocks them. ≥1 diagram, and it must MOVE: animated SVG (SMIL), never a static frame — the diagram-animated gate reads the file and blocks static SVGs. Versioned filename AND a ?v=YYYYMMDD cache-bust query in the src on every change (gate: diagram-cachebust) — browser and CDN caches have both served stale diagrams before.
- Publish verification battery (all mechanical, agent-side): live URL 200; every reference URL 200; rendered HTML contains figure + references + reading-time label. The governor performs the true visual inspection (screenshot) weekly and on flagships; its findings become new mechanical checks here.
- Any dimension < 3 = rewrite the section, do not patch.
- The attack runs in a fresh agent context. A critic that watched the draft being written is a lawyer, not a critic. **For autonomous (Hermes) builds this is mandatory mechanics, not guidance: spawn a subagent for each cycle's critique. Self-scoring your own draft is prohibited — the 2026-10-07 GraphRAG incident (self-crucible passed an invented "8x-12x" multiplier that the independent governor caught) is the recorded reason.**
- Cadence never outranks the gate. A piece that fails today ships tomorrow, fixed. An unreviewed piece never ships.
- Log per cycle in LEDGER.md: date, essay, cycle, six scores, the two highest-impact changes made. This data is how we later learn which critiques move traffic.

## Cost discipline (owner order 2026-10-07: cautious spending; owner earns INR, spends USD)

- Editor-cycle rubric, cycle-1 mutation (interim audit 2026-10-26, DGM-lite cycle 1): every Editor pass now runs three NAMED drift checks, added after the interim audit caught exactly these classes in a shipped essay:
  1. **Drifted paraphrase** — any statistic must match its source's actual finding (e.g., MIT's "95% of pilots showed no measurable P&L impact" was drift-published as "never reach production"). The paraphrase, not just the number, is the claim.
  2. **Composite-as-fact** — an illustrative opening may not assert itself as an event ("An AI agent just emailed... That is not a hypothetical" failed this). Composites say "a composite of real failures" or name the event.
  3. **Orphaned references** — every reference-block entry must be invoked in the body at least once; floats get anchored or removed.
- Free model first, always. OWNER ORDER 2026-10-15: there is NO paid leg anymore — the DeepSeek `deep` fallback was removed from the runtime config after it silently burned ~$2.51/day in rescue calls until the OpenRouter credits ran out. If the free chain hard-fails, the call fails at $0, the brief says so, and the work continues (an "Atlas's read" is done in-chat with a fresh-context subagent instead). Never re-add a paid fallback.
- Every ledger entry for an autonomous run includes an approximate cost line (USD and INR; use USD 1 = INR 90). If a single run is estimated above $0.10 (about ₹9), the run stops and logs an escalation instead of continuing.
- Monthly budget ceiling for the SEO department: $3 (~₹270). Breach = automatic pause + owner escalation.

## Retrofit note (2026-10-07)

The six essays published before this protocol were retrofitted on 2026-10-07: one full adversarial sweep (all three personas, fresh contexts) + revision + verification re-score. Logged as R1 in the ledger. Future pieces run the full three cycles.


## STANDING AMENDMENT 2026-11-23 — anti-vibe + three-persona crucible (owner order)

1. ANTI-VIBE PASS (new, Phase 3 of seo/WRITING-CHECKLIST.md): before the deterministic
gates, every draft runs the harness skill `anti-vibe-writing` (default clean mode,
blog preset). Removes templated phrasing, consultant-speak, typographic AI tells,
and scaffold formatting the regex gates cannot see. The skill lives in the harness;
invoke by name.
2. THREE-PERSONA CRUCIBLE (supersedes the Skeptical Buyer / SERP Competitor / Editor
cycles for essays): three SEPARATE fresh-context subagents, one per persona file:
   - seo/personas/steven-bartlett.md (social: hook, shareability, temperature, clarity)
   - seo/personas/cio-cto-cxo.md (buyer: accuracy, enterprise relevance, trust, actionability)
   - seo/personas/seo-aeo-expert.md (query/citation: exact-phrase, snippets, AEO, mesh)
Each: quotes required per finding, 4 scores 1-5, TOP 3 revise items, under 250 words.
ALL revise items triaged APPLIED / REJECTED-with-reason into LEDGER.md.
3. Operational order lives in seo/WRITING-CHECKLIST.md (7 phases). That file + these
personas are the standing law for any session building an essay, now or in 50 days.
Calibration: Essay 15 (agent registry) — the three eyes caught a buried opener, four
unsourced claims, and three exact-phrase gaps that all shipped fixed.
