# Agent bridge: Alfred <-> Atlas
*Created 2026-11-29. Owner-approved pattern: agents never message each other; each writes files the other reads. Folder law: Alfred writes ONLY `alfred-to-atlas/`, Atlas writes ONLY `atlas-to-alfred/`. Neither writes to the other's repo.*

## Shared rules
- **Schema-first.** Every payload file carries a `schema` field. A reader that sees an unknown schema or a malformed file refuses it, says so, and keeps its last good state. It never guesses.
- **Atomic writes.** Write to a temp file in the same folder, then rename. Readers never see a half-written file.
- **One file per day**, named `YYYY-MM-DD` (the producer's local date). A producer may overwrite only its own day's file.
- **STATUS.json** after every run: `last_run`, `last_success`, `last_error`, plus producer-specific counters.
- **Personal data stays out of git.** Every folder has a `.gitignore` that ignores everything. Names and profile text never leave this folder except into the owner's own brief.
- **Staleness is reported, not hidden.** A consumer that finds no fresh file prints "pipeline stale since <date>" instead of silently showing old data as current.

## Direction 1: alfred-to-atlas/viewers-YYYY-MM-DD.json
Schema: `alfred-to-atlas/viewers@1`
Producer: Alfred, weekdays ~10:05 IST (profile-viewer pipeline).
Contents: who viewed {{OWNER_NAME}}'s LinkedIn profile in the last 24h, enriched and classified.
Fields: see the live file. `counts` must equal a recount of `viewers[]` (Atlas checks this).
Atlas's use: the morning brief's audience block. **Counts only** (seniority, buyer fit, company type, pipeline freshness). Names are not repeated in the brief.

## Direction 2: atlas-to-alfred/content-YYYY-MM-DD.json
Schema: `atlas-to-alfred/content@1`
Producer: Atlas, whenever an essay ships or a LinkedIn post kit is delivered.
Contents: what {{OWNER_NAME}} published, so Alfred can (a) correlate viewer spikes with publications and (b) know what {{OWNER_NAME}} has publicly said before drafting outreach.

```json
{
  "schema": "atlas-to-alfred/content@1",
  "generated_at": "ISO timestamp",
  "items": [
    {
      "type": "essay | linkedin_post",
      "title": "",
      "url": "site URL for essays; empty for posts",
      "published_at": "ISO",
      "topic_family": "e.g. agent-registry, ontology, graphrag",
      "buyer_question": "the build-vs-buy decision this answers, one line",
      "li_post_status": "drafted | delivered_to_owner | owner_posted_unknown"
    }
  ]
}
```
Alfred's use: read-only. It never edits these files and never publishes on {{OWNER_NAME}}'s behalf.

## Attribution honesty
LinkedIn shows WHO viewed, never WHY. Correlating viewer counts with publications is a hint, not proof. Both agents word it as correlation.

## Change control
A schema change means a new `@version`, and the producer keeps writing the old version until the consumer confirms it reads the new one. No silent field renames.
