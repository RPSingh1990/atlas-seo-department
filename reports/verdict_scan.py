#!/usr/bin/env python3
"""Verdict scanner — which ledger rows are past their check-date without a verdict.

Parses the LEDGER.md 8-column schema: date | kind | id | description | outcome | next | check | status.
Only the 7th column (check) decides due-ness. Rows already carrying a verdict marker
(VERDICT / SHIPPED / MOVED / BLOCKED-EXTERNAL / DONE / DROPPED / superseded) in ANY column
are excluded, since verdicts are written as separate rows OR appended into the same row.
Skips table header/separator rows and the legacy "||" prefix style.
"""
import re
import sys
from datetime import date
from pathlib import Path

LEDGER = Path(__file__).resolve().parent / "LEDGER.md"
MARKERS = re.compile(r"(VERDICT|SHIPPED|MOVED|BLOCKED-EXTERNAL|DROPPED|superseded-by|DONE)", re.I)
BATCH_CLOSED_THROUGH = "2026-11-02"   # rows up to this date were batch-closed by the 2026-11-08 decomposition audit


def _norm(s):
    return re.sub(r"[\s\-_]+", "", s.lower())


def ledger_rows():
    """Every dated row of the 8-column schema: (line number, line, columns)."""
    for ln, raw in enumerate(LEDGER.read_text().splitlines() if LEDGER.exists() else [], start=1):
        l = raw.replace("||", "|")
        if not l.startswith("|"):
            continue
        cols = [c.strip() for c in l.strip().strip("|").split("|")]
        if len(cols) >= 8 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", cols[0]):
            yield ln, l, cols


def closed_idents():
    """Normalised text of every row that carries a verdict marker."""
    return [_norm(l) for _, l, _ in ledger_rows() if MARKERS.search(l)]


def is_closed(ident, verdict_texts):
    """A verdict-marked row whose text contains >=14 consecutive normalised
    characters of this row's ident closes it (verdicts are written as their own rows)."""
    ident_n = _norm(ident)
    key = ident_n if len(ident_n) < 14 else ident_n[:14]
    return bool(key) and any(key in vt for vt in verdict_texts)


def due_rows(today=None):
    """Rows past their check-date with no verdict: (line, date, kind, ident, check).

    One rule, shared by the wake's scanner and the standard report.
    """
    today = today or date.today().isoformat()
    verdict_texts = closed_idents()
    due = []
    for ln, l, cols in ledger_rows():
        row_date, kind, ident, check = cols[0], cols[1], cols[2], cols[6]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", check):
            continue  # no parseable check column -> skip, not due
        if check > today:
            continue
        if MARKERS.search(l):
            continue
        if row_date <= BATCH_CLOSED_THROUGH:
            continue  # batch-closed by the 2026-11-08 decomposition audit (7 batched verdict rows cover all pre-Nov-2 rows)
        if is_closed(ident, verdict_texts):
            continue
        due.append((ln, row_date, kind, ident, check))
    return due


def main():
    due = due_rows()

    if not due:
        print("clean: no rows past check-date without a verdict marker")
        return

    if not due:
        print("clean: no rows past check-date without a verdict marker")
        return

    print(f"{len(due)} row(s) past check-date without verdict:")
    for ln, d, kind, ident, check in due:
        print(f"  L{ln} | {d} | {kind} | {ident} | check={check}")
    sys.exit(1)  # advisory exit for the wake to act on


if __name__ == "__main__":
    main()
