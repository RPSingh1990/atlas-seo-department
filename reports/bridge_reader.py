#!/usr/bin/env python3
"""Read Alfred's viewer handoff for the morning brief (audience block).

Owner-approved bridge (agent-bridge/CONTRACT.md): Alfred writes
alfred-to-atlas/viewers-YYYY-MM-DD.json; this script READS it and prints counts.
Never writes into Alfred's folder. Refuses unknown schemas and malformed files,
recounts `viewers[]` against the declared `counts`, and reports staleness
instead of presenting old data as current. Names are not printed.
"""
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

BRIDGE = Path.home() / "ZCodeProject/agent-bridge/alfred-to-atlas"
SCHEMA = "alfred-to-atlas/viewers@1"
ENUMS = {
    "seniority": {"cxo", "vp-director", "manager-lead", "builder", "recruiter", "student", "unknown"},
    "buyer_fit": {"buyer", "peer", "seller", "unknown"},
    "company_type": {"enterprise", "gcc", "consulting", "startup", "vendor", "education", "other"},
}
STALE_DAYS = 2
DAY_RE = re.compile(r"^viewers-(\d{4})-(\d{2})-(\d{2})$")


def valid_day(path):
    """True only for viewers-YYYY-MM-DD.json with a real calendar date."""
    m = DAY_RE.match(path.stem)
    if not m:
        return False
    try:
        date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        return True
    except ValueError:
        return False


def load(path):
    """Parse a viewer file; returns the dict or None if unusable."""
    try:
        doc = json.loads(path.read_text())
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA or not isinstance(doc.get("viewers"), list):
        return None
    return doc


def _parse_ts(value):
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def validate(doc):
    """Return (ok, problems). A problem list is empty only when the file is fully trusted."""
    problems = []
    if not isinstance(doc, dict):
        return False, ["file is not a JSON object"]
    if doc.get("schema") != SCHEMA:
        problems.append(f"unknown schema {doc.get('schema')!r} (expected {SCHEMA!r})")
    rows = doc.get("viewers")
    if not isinstance(rows, list):
        problems.append("viewers is missing or not a list")
        return False, problems
    counts = doc.get("counts")
    if not isinstance(counts, dict):
        problems.append("counts is missing or not an object")
        return False, problems
    for field, allowed in ENUMS.items():
        for i, r in enumerate(rows):
            if r.get(field) not in allowed:
                problems.append(f"viewers[{i}].{field}={r.get(field)!r} not in allowed set")
        recomputed = Counter(r.get(field) for r in rows)
        declared = {k: v for k, v in (counts.get(field) or {}).items() if v}
        if dict(recomputed) != declared:
            problems.append(f"counts.{field} does not match a recount of viewers[]")
    return not problems, problems


def freshness(status, today):
    last = _parse_ts((status or {}).get("last_success"))
    if last is None:
        return None, "no successful Alfred run on record"
    age = (datetime.now(timezone.utc) - last).days
    if age > STALE_DAYS:
        return age, f"Alfred pipeline stale: last success {last.date()} ({age}d old)"
    return age, None


def main():
    if not BRIDGE.exists():
        print("## Audience (LinkedIn viewers via Alfred)")
        print("No bridge folder yet: Alfred has not produced a viewer file.")
        return 0

    today = date.today().isoformat()
    files = sorted(p for p in BRIDGE.glob("viewers-*.json") if valid_day(p))
    status = {}
    status_path = BRIDGE / "STATUS.json"
    if status_path.exists():
        try:
            status = json.loads(status_path.read_text())
        except json.JSONDecodeError:
            status = {}

    print("## Audience (LinkedIn viewers via Alfred)")
    age, stale = freshness(status, today)
    if stale:
        print(stale)

    if not files:
        print("No viewer files found yet.")
        return 0

    latest = files[-1]
    try:
        doc = json.loads(latest.read_text())
    except json.JSONDecodeError as e:
        print(f"Latest file {latest.name} is not valid JSON ({e}); refusing it.")
        return 1
    ok, problems = validate(doc)
    if not ok:
        print(f"Latest file {latest.name} REJECTED:")
        for p in problems:
            print(f"  - {p}")
        return 1

    # Windowed trend: today + up to 6 prior days.
    # Windowed trend: today + up to 6 prior days.
    window = files[-7:]
    agg = {f: Counter() for f in ENUMS}
    buyers_by_day = {}
    total = 0
    high = 0
    days_used = 0
    for p in window:
        d = load(p)
        if d is None:
            print(f"Skipped {p.name}: unreadable or wrong schema.")
            continue
        days_used += 1
        day_total = len(d["viewers"])
        total += day_total
        buyers = 0
        for r in d["viewers"]:
            if not isinstance(r, dict):
                continue
            if r.get("confidence") == "high":
                high += 1
            for f in ENUMS:
                v = r.get(f)
                if v in ENUMS[f]:
                    agg[f][v] += 1
            if r.get("buyer_fit") == "buyer":
                buyers += 1
        buyers_by_day[DAY_RE.match(p.stem).group(0)[len("viewers-"):]] = (day_total, buyers)

    if total == 0:
        print(f"No viewers recorded in {latest.name}.")
        return 0

    label = "last 7 days" if days_used > 1 else "today only"
    if age is not None:
        print(f"{total} viewers across {days_used} day(s), {label}; pipeline last succeeded {age}d ago")
    else:
        print(f"{total} viewers across {days_used} day(s), {label}")
    print("Seniority: " + ", ".join(f"{k} {v}" for k, v in agg["seniority"].most_common()))
    print("Buyer fit: " + ", ".join(f"{k} {v}" for k, v in agg["buyer_fit"].most_common()))
    print("Company type: " + ", ".join(f"{k} {v}" for k, v in agg["company_type"].most_common()))
    print(f"Classification confidence: {high} high of {total}")
    if days_used > 1:
        print("Buyers by day: " + ", ".join(f"{d} {v[1]}/{v[0]}" for d, v in sorted(buyers_by_day.items())))
    # Alfred's stats distinguish viewers it could not name. Report them, so the
    # named-row count is never mistaken for the whole audience.
    stats = doc.get("stats") if isinstance(doc.get("stats"), dict) else {}
    anon = stats.get("anonymous")
    failed = stats.get("failed")
    parts = []
    if isinstance(anon, int) and anon > 0:
        parts.append(f"{anon} anonymous (LinkedIn did not show a name)")
    if isinstance(failed, int) and failed > 0:
        parts.append(f"{failed} failed enrichment (classified from the list card only)")
    if parts:
        print(f"Not fully identified in {latest.name}: " + "; ".join(parts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
