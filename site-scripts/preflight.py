"""Deterministic editorial preflight — Layer 1 of the quality pyramid.

Runs every mechanical check that must NEVER depend on an LLM's judgment.
Exit 0 = publish may proceed. Exit 1 = blocked, with named violations.

Checks:
  1. number-audit      percent/multiplier numbers vs traceable-facts allowlist
  2. em-dash           no em-dashes in essay body text (seo.title separator allowed)
  3. banned-words      project banned vocabulary
  4. contractions      body must contain >= 3 contractions (robotic-register gate)
  5. ai-tells          fragment-triples and "not just X, it's Y" patterns
  6. reading-time      readingTime label consistent with body word count (+/- 40%)
  7. references        references block present with >= 3 sourced URLs
  8. references-fresh  >= 2 items dated >= 2024 (old roots welcome, stale walls not)
  9. diagram           at least one figure/diagram block per essay
 10. diagram-animated  every referenced diagram SVG contains SMIL animation
 11. diagram-cachebust every figure src carries ?v= (CDN stale-serve guard)
 12. depth             body prose >= 900 words (constitution: 900-1,200)
 13. structure        required fields: related >= 2 links, caseStudy, seo fields
 14. slug-unique      no duplicate slugs
 15. selftest         --selftest runs the gates against known-bad fixtures;
                       a gate that passes a known-bad fixture = broken gate

Usage:
  python3 scripts/preflight.py             # gate a publish
  python3 scripts/preflight.py --selftest  # verify the gates themselves
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ESSAYS = ROOT / "src" / "data" / "essays.ts"

BANNED = re.compile(r"(?i)\b(AI-powered|second brain|free forever|chief of staff)\b")
EMDASH = "\u2014"
CONTRACTIONS = re.compile(r"\b\w+'(s|t|re|ve|ll|d|m)\b", re.I)
AI_TELL_NOT_JUST = re.compile(r"(?i)not just\b[^.!?]{0,60}\b(?:it'?s|but)\b")
READABLE_LABEL = re.compile(r'(\d+)\s*min read')
DEPTH_MIN = 900
DIAGRAM_DIR = ROOT / "public" / "images" / "diagrams"
FIGURE_SRC_RE = re.compile(r'src: "(/images/diagrams/[^"]+)"')
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
KICKER_NUM_RE = re.compile(r'kicker: "Essay (\d+)')
FRESH_YEAR = 2024   # "new" = last ~24 months against the 2026 publish window
FRESH_MIN = 2       # every references block needs >= 2 items dated FRESH_YEAR+

ALLOWED_NUMBERS = {
    "6.55": "FundHouse XIRR", "7.07": "benchmark", "250": "Nifty universe",
    "52": "Dex goldens", "20": "twenty nouns", "5": "five relations",
    "40": "Gartner (site-cited); Gartner 26 May 2026 forecast of 40% of enterprises demoting or decommissioning autonomous agents by 2027, quoted by CIO 29 May 2026 (CISO essay, cited)",
    "80": "Gartner 2025 graph prediction (ontology essay)", "10": "Gartner 2021 graph baseline (cited in ontology essay)", "90": "90-day plan / INR rate",
    "6": "six-layer pattern / week 6",
    "10": "quota / cut guidance", "12": "quota", "15": "sprint length",
    "78": "MIT pilot range floor", "95": "MIT NANDA 2025", "3": "3-step / 3-hop",
    "100": "caps per day", "16": "essay count framing",
    "13": "Gartner 2026 agent-governance readiness (agent-registry essay, cited)",
    "21": "IBM Cost of a Data Breach 2026: 21% of breached organizations reported a security incident involving an AI model or application (CISO essay, cited)",
    "92": "IBM Cost of a Data Breach 2026: 92% of organizations with an AI-related breach lacked proper AI access controls (CISO essay, cited)",
    "67": "MIT NANDA via Agno (Nov 2026): buying/partnering worked about 67% of the time vs internal builds; self-reported and criticized, cited with the caveat inline (build-or-buy essay)",
    "99": "SpaceDaily (2026), citing SpaceX's 2026 prospectus: a stated aim of cutting launch cost 99% or more against an $18,500/kg benchmark (asteroid-gold essay, cited)",
    "75": "Nachtrieb and Smith, arXiv 2607.06806: platinum-group prices drop by over 75% in their model after a first successful return (asteroid-gold essay, cited)",
    "86": "Natural Diamond Council data via Yahoo Finance (2025): a 1.5-carat lab-grown stone fell 86% from mid-2015 to 2025 (asteroid-gold essay, cited)",
    "68": "Business Insider (July 2026): Diamond Standard Index down 68% from its 2011 peak (asteroid-gold essay, cited)",
    "42": "World Gold Council, Gold Demand Trends Q3 2026: central bank buying of 321 t in Q3, up 42% year on year (asteroid-gold essay, cited)",
}
# Figures allowed for ONE essay only (keyed by slug), each with its source.
ALLOWED_BY_SLUG = {
    "anthropic-own-best-customer": {
        "90": "Anthropic's IPO filing as reported by Trending Topics (Nov 2026): Claude wrote over 90% of new code added in September 2026",
        "60": "Anthropic, How AI is transforming work at Anthropic (2026): employees self-report Claude in 60% of their work (labelled self-reported)",
        "50": "same Anthropic page: self-reported 50% productivity boost (labelled self-reported)",
        "27": "same Anthropic page: 27% of Claude-assisted work would not have been done otherwise",
        "14": "same Anthropic page: implementing new features rose from 14% to 37% of use",
        "37": "same Anthropic page for the 37% of use; McKinsey State of AI 2026 (Digital Strategy AI summary) for 37% reporting any EBIT impact",
        "10": "same Anthropic page: code design and planning rose from 1% to 10% of use",
        "1": "same Anthropic page: the 1% starting figure for code design and planning",
        "8.6": "same Anthropic page: 8.6% of Claude Code tasks are papercut fixes",
        "65": "Simon Willison's fireside chat with the Claude Code team (Jul 2026): an internal tool lands 65% of that team's product pull requests",
        "80": "McKinsey State of AI 2026 (Digital Strategy AI summary): 80% say AI improved their productivity",
        "6": "same McKinsey summary: about 6% qualify as AI high performers",
        "5": "Dealroom (Nov 2026) on the Situational Awareness LP letter: the fund's own range for Anthropic's internal share of Claude compute in Q3 runs from 5% to 27%",
    },
    "meta-brain-perception-decoder": {
        "41": "Brain Perception Decoder manuscript (2026), Fig. 6e: a decoder applied to an unseen participant retains 41 to 55 percent of the above-chance score of that participant's own decoder on a held-out film",
        "55": "same manuscript and figure, the top of that range",
        "77": "same manuscript: fine-tuning on 5 percent of a new participant's training data recovers 77 to 90 percent on the held-out film",
        "90": "same manuscript, the top of that range",
        "5": "same manuscript, the share of a new participant's training data used in that fine-tuning",
    },
}
NUM_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:%|percent|x\b)")
URL_RE = re.compile(r"https?://[^\s\"']+")


def prose_words(text: str) -> int:
    """Words a reader can see. Link targets are invisible on the page, so an
    address must not count as ten words (2026-11-29: a 2,700-word essay read as
    3,385)."""
    return len(re.sub(r"[^A-Za-z ]", " ", URL_RE.sub(" ", text)).split())


def essay_blocks(src: str):
    """Split source into (slug, body_text, meta_text) per essay."""
    anchor = src.find("export const essays")
    if anchor == -1:
        anchor = 0
    parts = re.split(r'(?=slug: ")', src[anchor:])
    for part in parts:
        m = re.match(r'slug: "([^"]+)"', part)
        if not m:
            continue
        slug = m.group(1)
        # body text = strings inside text:/dek:/title fields, excluding seo/schema blocks
        cut = part.find("seo: {")
        body = part[:cut if cut != -1 else len(part)]
        yield slug, body, part


def check_essay(slug: str, body: str, whole: str, failures: list):
    # em-dash in body (allow seo.title/schema separators)
    if EMDASH in body:
        failures.append(f"[em-dash] {slug}: em-dash in body text")
    # banned words anywhere in body
    for m in BANNED.finditer(body):
        failures.append(f"[banned-word] {slug}: '{m.group(0)}'")
    # contractions
    if len(CONTRACTIONS.findall(body)) < 3:
        failures.append(f"[contractions] {slug}: fewer than 3 contractions (robotic register)")
    # ai-tells
    if AI_TELL_NOT_JUST.search(body):
        failures.append(f"[ai-tell] {slug}: 'not just X, it's Y' construction")
    # numbers
    for m in NUM_RE.finditer(body):
        if m.group(1) not in ALLOWED_NUMBERS and m.group(1) not in ALLOWED_BY_SLUG.get(slug, {}):
            ctx = body[max(0, m.start() - 50):m.end() + 20].replace("\n", " ")
            failures.append(f"[number] {slug}: unallowable '{m.group(0)}' in ...{ctx.strip()[:100]}...")
    # reading time vs word count (body prose only: strip code/keys roughly)
    label = READABLE_LABEL.search(whole)
    if label:
        claimed = int(label.group(1))
        words = prose_words(body)
        implied = words / 200  # 200 wpm
        if abs(implied - claimed) > max(1, 0.30 * claimed):
            failures.append(f"[reading-time] {slug}: claims {claimed} min, body implies ~{implied:.0f} min ({words} words)")
    # structure
    if "related:" in whole:
        rel = whole[whole.find("related:"):whole.find("blocks:")] if "blocks:" in whole else whole[whole.find("related:"):]
        if rel.count("href:") < 2:
            failures.append(f"[structure] {slug}: fewer than 2 related links")
    else:
        failures.append(f"[structure] {slug}: missing related links")
    if "caseStudy:" not in whole and "case" not in slug:
        failures.append(f"[structure] {slug}: missing caseStudy link")
    # references block (depth-mode v2): kind: "references" with >= 3 sourced items
    ridx = whole.find('kind: "references"')
    if ridx == -1:
        failures.append(f"[references] {slug}: missing references block")
    else:
        refs_slice = whole[ridx:whole.find("]", ridx)]
        if refs_slice.count("url:") < 3:
            failures.append(f"[references] {slug}: fewer than 3 references in the block")
        # freshness mix: canonical roots are welcome, but the set must include
        # at least FRESH_MIN items dated FRESH_YEAR or later (owner order
        # 2026-10-12: a 1993+2001-only wall reads stale to enterprise buyers)
        items = refs_slice.count("label:")
        fresh = 0
        for chunk in refs_slice.split("{ label:")[1:]:
            years = [int(y) for y in YEAR_RE.findall(chunk.replace("arXiv:", " "))]
            if any(y >= FRESH_YEAR for y in years):
                fresh += 1
        if items >= 3 and fresh < FRESH_MIN:
            failures.append(f"[references-fresh] {slug}: only {fresh} reference(s) dated >= {FRESH_YEAR} (need {FRESH_MIN}; label the years, e.g. \"(2025)\")")
    # diagram / figure: present, cache-busted, and actually animated
    figs = FIGURE_SRC_RE.findall(whole)
    if not figs:
        failures.append(f"[diagram] {slug}: missing figure/diagram block")
    for fig in figs:
        path_part = fig.split("?")[0]
        if "?v=" not in fig:
            failures.append(f"[diagram-cachebust] {slug}: figure src '{path_part}' missing ?v= (CDN has served stale diagrams before)")
        svg = DIAGRAM_DIR / path_part.replace("/images/diagrams/", "", 1)
        if not svg.exists():
            failures.append(f"[diagram-animated] {slug}: figure file {path_part} not found")
        elif "<animate" not in svg.read_text(encoding="utf-8"):
            failures.append(f"[diagram-animated] {slug}: {Path(fig).name} is a static SVG — diagrams must move (owner order 2026-10-12: 'image is not a gif its static')")
    # minimum depth (constitution: 900-1,200 words)
    count = prose_words(body)
    if count < DEPTH_MIN:
        failures.append(f"[depth] {slug}: only {count} words (minimum {DEPTH_MIN} for depth mode)")


def run_gates(src: str) -> list:
    failures = []
    slugs = []
    essay_nums = []
    for slug, body, whole in essay_blocks(src):
        slugs.append(slug)
        knum = KICKER_NUM_RE.search(whole)
        if knum:
            essay_nums.append((int(knum.group(1)), slug))
        check_essay(slug, body, whole, failures)
    dupes = {s for s in slugs if slugs.count(s) > 1}
    for d in dupes:
        failures.append(f"[slug] duplicate slug: {d}")
    by_num = {}
    for n, s in essay_nums:
        by_num.setdefault(n, []).append(s)
    for n, ss in sorted(by_num.items()):
        if len(ss) > 1:
            failures.append(f"[kicker] duplicate essay number {n}: {', '.join(ss)}")
    return failures


# ---- selftest: gates must catch every known-bad fixture ------------------
#
# Fixtures are the REAL incidents from this project (ledger-verified), plus
# synthetic violations. If a gate passes a fixture it was supposed to catch,
# the gate is broken. Test the checkers like code.

FIXTURES = [
    ("invented-multiplier", "The difference costs about 8x to 12x more upfront.", ["number"]),
    ("invented-percent", "This cuts per-query synthesis costs by 40% to 60%.", ["number"]),
    ("invented-coverage", "You likely already possess 73% of the structure.", ["number"]),
    ("emdash-body", "The dashboard lied to me — and I believed it.", ["em-dash"]),
    ("banned-word", "Dex is an AI-powered second brain for everyone.", ["banned-word"]),
    ("robotic", "The system does not answer. It is not ready. It will not ship.", ["contractions"]),
    ("ai-tell", "This is not just a database, it's an employee.", ["ai-tell"]),
    ("reading-time-lie", "You'll see the claim, and we're calling what it doesn't earn. " + "word " * 1000, ["reading-time"]),
    ("traceable-ok", "The engine covers 250 companies and returned minus 6.55 percent.", []),
]

# Every fixture is wrapped in a structurally complete skeleton (references
# block with 3 sources, a figure block, 900+ words) so the structural gates
# pass and each fixture trips ONLY the gate it exists to test.

FILLER_SOFT = (
    "The discipline travels across every deployment context, and you'll find "
    "the same constraints hold whether the buyer is a bank or a two person "
    "startup. We're describing structure, not magic; the pattern doesn't "
    "move when the logo on the invoice changes. "
)
FILLER_STIFF = "This is filler text that does not matter here at all. "

STRUCTURAL_SKELETON = (
    'caseStudy: {},\n'
    'related: [{href: "/a"}, {href: "/b"}],\n'
    'blocks: [\n'
    '  { kind: "figure", src: "/images/diagrams/_selftest-animated.svg?v=1", alt: "diagram", caption: "diagram" },\n'
    '  { kind: "references", title: "References", items: ['
    '{ label: "a (2026)", source: "s", url: "https://src-a.example.com" }, '
    '{ label: "b (2025)", source: "s", url: "https://src-b.example.com" }, '
    '{ label: "c (1993)", source: "s", url: "https://src-c.example.com" }] },\n'
)


def selftest() -> int:
    """Run the gate fixtures against diagrams the self-test writes itself, so it
    never depends on a real essay's asset being present (portability fix)."""
    DIAGRAM_DIR.mkdir(parents=True, exist_ok=True)
    animated = DIAGRAM_DIR / "_selftest-animated.svg"
    try:
        animated.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg">'
            '<rect width="10" height="10">'
            '<animate attributeName="opacity" from="0" to="1" dur="1s"/></rect></svg>',
            encoding="utf-8")
        return _selftest_run()
    finally:
        if animated.exists():
            animated.unlink()


def _selftest_run() -> int:
    broken = []
    for name, sample, expected_codes in FIXTURES:
        if name == "robotic":
            pad = FILLER_STIFF * 95  # zero contractions
        elif name == "reading-time-lie":
            pad = ""  # sample is already 1,050 words
        else:
            pad = FILLER_SOFT * 25
        text = (sample + pad).replace('"', "'")
        words = len(re.sub(r"[^A-Za-z ]", " ", text).split())
        mins = max(1, round(words / 200))
        if name == "reading-time-lie":
            mins = 10  # the lie: ~1,050 words labeled 10 minutes
        fake = (
            f'slug: "fixture-{name}"\nreadingTime: "{mins} min read",\n'
            + STRUCTURAL_SKELETON +
            f'  {{ kind: "p", text: "{text}" }},\nseo: {{}}\n'
        )
        failures = run_gates(fake + '\nslug: "tail"')
        got = sorted({f.split("]")[0][1:] for f in failures if "fixture-" in f})
        want = sorted(set(expected_codes))
        if got != want:
            broken.append(f"  fixture '{name}': expected {want}, got {got}")

    # freshness gate: an all-classic wall (1993/2001 only) must fail
    stale_refs = STRUCTURAL_SKELETON.replace("a (2026)", "a (1993)").replace("b (2025)", "b (2001)")
    fake = ('slug: "fixture-stale-refs"\nreadingTime: "5 min read",\n'
            + stale_refs + '  { kind: "p", text: "x" },\nseo: {}\n')
    got = sorted({f.split("]")[0][1:] for f in run_gates(fake) if "fixture-" in f})
    if "references-fresh" not in got:
        broken.append(f"  fixture 'stale-refs': expected ['references-fresh'], got {got}")

    # animation gate: a static SVG referenced as a figure must fail (temp file)
    static_svg = DIAGRAM_DIR / "_selftest-static.svg"
    try:
        static_svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8")
        fake = ('slug: "fixture-static-diagram"\nreadingTime: "5 min read",\n'
                + STRUCTURAL_SKELETON.replace("/images/diagrams/_selftest-animated.svg?v=1",
                                              "/images/diagrams/_selftest-static.svg?v=1")
                + '  { kind: "p", text: "x" },\nseo: {}\n')
        got = sorted({f.split("]")[0][1:] for f in run_gates(fake) if "fixture-" in f})
        if "diagram-animated" not in got:
            broken.append(f"  fixture 'static-diagram': expected ['diagram-animated'], got {got}")
    finally:
        if static_svg.exists():
            static_svg.unlink()

    # kicker gate: two essays claiming the same Lab number must fail
    fake = (
        'slug: "fixture-kicker-a"\nkicker: "Essay 07 · x",\n' + STRUCTURAL_SKELETON + '  { kind: "p", text: "x" },\nseo: {}\n'
        + '\nslug: "fixture-kicker-b"\nkicker: "Essay 07 · y",\n' + STRUCTURAL_SKELETON + '  { kind: "p", text: "x" },\nseo: {}\n'
    )
    got = sorted({f.split("]")[0][1:] for f in run_gates(fake) if "fixture-" in f})
    if "kicker" not in got:
        broken.append(f"  fixture 'kicker-dupe': expected ['kicker'], got {got}")

    if broken:
        print("SELFTEST FAILED — broken gates:")
        print("\n".join(broken))
        return 1
    print(f"selftest: PASS ({len(FIXTURES)} fixtures, every gate catches what it must, nothing over-fires)")
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    src = ESSAYS.read_text(encoding="utf-8")
    failures = run_gates(src)
    if failures:
        print(f"preflight: BLOCKED — {len(failures)} violation(s)")
        for f in failures:
            print("  " + f)
        return 1
    print("preflight: PASS — deterministic gates clean (numbers, em-dash, banned, contractions, ai-tells, reading-time, structure)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
