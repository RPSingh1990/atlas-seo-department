#!/usr/bin/env python3
"""Department heartbeat check — closes the silent-failure loop.

The morning wake writes seo/heartbeat.json every run. This script validates it is
FRESH and COMPLETE; the daily atlas-cost-guard LaunchAgent (09:15) invokes it and
raises a macOS notification when the department's own heartbeat goes stale.

Staleness rules (days allowed):
  last_wake          <= 2   (the wake runs daily; 1 missed day tolerated for sleep)
  last_gsc_ok        no hard age limit, BUT if older than 7 days an informational
                     alarm fires reminding the owner to paste Performance numbers
  last_verdict_scan  <= 2   (verdict scan runs with the wake)
  gates_last_pass    <= 2
open_alarms must be a list (may be empty).

Exit codes: 0 = healthy, 1 = advisory (GSC stale - standing condition, owner informed),
2 = critical (wake/verdict-scan/gates stale, or file broken).
"""
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

HB = Path("{{SITE_DIR}}/seo/heartbeat.json")
TODAY = date.today()
MAX_WAKE_GAP = 2
MAX_VERDICT_SCAN_GAP = 2
MAX_GATES_GAP = 2
GSC_REMIND_AFTER = 7


def parse_d(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def age_days(s):
    return (TODAY - parse_d(s)).days


def main():
    problems, advisory = [], []
    try:
        hb = json.loads(HB.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        print(f"heartbeat unreadable: {exc}")
        return 2

    lw = hb.get("last_wake")
    if not lw:
        problems.append("last_wake missing")
    else:
        try:
            if age_days(lw) > MAX_WAKE_GAP:
                problems.append(f"last_wake {lw} is {age_days(lw)} days old (morning wake missed)")
        except ValueError:
            problems.append("last_wake not parseable")

    for field, limit, label in (
        ("last_verdict_scan", MAX_VERDICT_SCAN_GAP, "verdict scan"),
        ("gates_last_pass", MAX_GATES_GAP, "gate battery"),
    ):
        v = hb.get(field)
        if not v:
            problems.append(f"{field} missing")
        else:
            try:
                if age_days(v) > limit:
                    problems.append(f"{label} last passed {v} ({age_days(v)} days ago)")
            except ValueError:
                problems.append(f"{field} not parseable")

    gsc = hb.get("last_gsc_ok")
    if not gsc:
        problems.append("last_gsc_ok missing (record the last verified GSC pull)")
    else:
        try:
            if age_days(gsc) > GSC_REMIND_AFTER:
                advisory.append(f"GSC data {age_days(gsc)} days stale - owner paste requested")
        except ValueError:
            problems.append("last_gsc_ok not parseable")

    if not isinstance(hb.get("open_alarms"), list):
        problems.append("open_alarms missing or not a list")

    if problems:
        msg = "Atlas heartbeat CRITICAL: " + "; ".join(problems)
        if advisory:
            msg += " | advisory: " + "; ".join(advisory)
        print(msg)
        return 2
    if advisory:
        print("Atlas heartbeat advisory: " + "; ".join(advisory))
        return 1
    print("heartbeat healthy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
