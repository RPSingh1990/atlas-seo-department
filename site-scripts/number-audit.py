"""Mechanical integrity gate for essay numbers.

Scans every essay body in src/data/essays.ts for percentage/multiplier/count
numbers and checks each against the established-facts allowlist. Any number
not on the list prints as a VIOLATION and the script exits 1.

Rationale (2026-10-09): three separate self-critique passes approved invented
statistics ("8x-12x", "40% to 60%", "80%"). Fresh-context critics caught all
three. This script makes that class of error a deterministic build failure
instead of a judgment call.

Usage: python3 scripts/number-audit.py  (run in repo root; part of the Editor cycle)
"""

import re
import sys

PATH = "src/data/essays.ts"

# Numbers that are established site facts or prescriptive-framework constants.
ALLOWED = {
    "6.55",   # FundHouse XIRR %
    "7.07",   # benchmark %
    "250",    # Nifty universe
    "52",     # Dex golden tests
    "3",      # "3 or more hops" rule-of-thumb; 3-step protocol
    "20",     # twenty nouns framework
    "5",      # five relations framework
    "100",    # 100/day caps (Alfred), generic framework bound
    "40",     # Gartner 40% (cited on site)
    "90",     # 90-day plan framework
    "30",     # day ranges in frameworks (0-30 etc.)
    "60",     # day ranges
    "61",     # day ranges
    "6",      # "week 6", six-layer pattern
    "90",     # INR/USD rate used in cost notes
    "10",     # 10-12 quota / 10% cut guidance
    "12",     # 10-12 quota
    "16",     # sixteen-essay sprint framing if used
    "15",     # 15-day sprint
    "78",     # MIT NANDA 2025 pilot-failure range floor (cited in pilot-graveyard essay)
    "95",     # MIT NANDA 2025 study: ~95% of enterprise GenAI pilots, no measurable return
}

SLUG_RE = re.compile(r'slug: "([^"]+)"')
NUM_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:%|percent|x\b)")


def main() -> int:
    src = open(PATH, encoding="utf-8").read()
    slugs = [m.end() for m in SLUG_RE.finditer(src)]
    slugs.append(len(src))
    violations = 0
    for idx in range(len(slugs) - 1):
        block = src[slugs[idx]:slugs[idx + 1]]
        slug = SLUG_RE.search(src[max(0, slugs[idx] - 200):slugs[idx]])
        name = slug.group(1) if slug else f"block-{idx}"
        for m in NUM_RE.finditer(block):
            num = m.group(1)
            if num not in ALLOWED:
                line = src[: m.start()].count("\n") + 1
                ctx = block[max(0, m.start() - 60):m.end() + 30].replace("\n", " ")
                print(f"VIOLATION [{name}] line {line}: ...{ctx}...")
                violations += 1
    if violations:
        print(f"\n{violations} unallowable number(s). Fix or add traceable fact to ALLOWED with justification.")
        return 1
    print("number-audit: PASS (all percent/multiplier numbers traceable)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
