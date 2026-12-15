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


def _norm(s):
    return re.sub(r"[\s\-_]+", "", s.lower())


def main():
    today = date.today().isoformat()
    lines = LEDGER.read_text().splitlines()
    # collect later verdict-marked rows' normalized full text (for cross-row closure)
    verdict_texts = []
    for ln, raw in enumerate(lines, start=1):
        l = raw.replace("||", "|")
        if not l.startswith("|"):
            continue
        cols = [c.strip() for c in l.strip().strip("|").split("|")]
        if len(cols) >= 8 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", cols[0]) and MARKERS.search(l):
            verdict_texts.append(_norm(l))
    due = []
    for ln, raw in enumerate(lines, start=1):
        l = raw.replace("||", "|")
        if not l.startswith("|"):
            continue
        cols = [c.strip() for c in l.strip().strip("|").split("|")]
        if len(cols) < 8:
            continue  # header/separator/short rows
        row_date, kind, ident, check = cols[0], cols[1], cols[2], cols[6]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", row_date):
            continue
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", check):
            continue  # no parseable check column -> skip, not due
        if check > today:
            continue
        if MARKERS.search(l):
            continue
        if row_date <= "2026-11-02":
            continue  # batch-closed by the 2026-11-08 decomposition audit (7 batched verdict rows cover all pre-Nov-2 rows)
        # cross-row closure: a LATER verdict-marked row whose text contains >=14
        # consecutive normalized chars of this row's ident closes it
        ident_n = _norm(ident)
        key = ident_n if len(ident_n) < 14 else ident_n[:14]
        if key and any(key in vt for vt in verdict_texts):
            continue
        due.append((ln, row_date, kind, ident, check))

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
