"""SEO Department Audit Log — append-only JSONL for agent actions.

Every wake appends structured entries here. Each entry records what the agent
did, why, what it used, what happened, and what type of decision it was.

Entry schema:
{
  "ts": "2026-10-12T08:14:22+05:30",
  "phase": "morning|evening|scout|governor",
  "step": "gsc_pull|verdict|topic_select|crucible|publish|...",
  "action": "human-readable description",
  "reasoning": "why this decision",
  "inputs": ["tool or file used"],
  "outcome": "what happened",
  "cost": "₹0",
  "decision_type": "mechanical|judgment|strategic",
}

Usage: Hermes appends via bash: cat >> seo/audit/audit-$(date +%Y-%m).jsonl << 'ENTRY'
{"ts":"...","phase":"...","step":"...","action":"...","reasoning":"...","inputs":[],"outcome":"...","cost":"₹0","decision_type":"..."}
ENTRY
"""

# This file is documentation. The actual log lives at:
# {{SITE_DIR}}/seo/audit/audit-YYYY-MM.jsonl
# One file per month. Append-only. Never edit old entries.
