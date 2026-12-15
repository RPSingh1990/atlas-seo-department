#!/usr/bin/env python3
"""Hook check for a LinkedIn post draft: Bartlett's Law 18, viral-ink, detect.py,
plus the rules calibrated on 2026-12-03 against 21 real posts with public counts.

Usage: python3 hook_check.py post.txt [--no-log] [--json] [--label NAME]
                                      [--outcome reactions=9,comments=1,days=1.5,followers=5912]

PASS means: no FAIL line and viral-ink hook score 65+. Everything else is advice.

Sources, all local and MIT:
  {{TOOLS_DIR}}/viral-ink                              Sohamp2809/viral-ink (hook, format, engagement scorers)
  {{TOOLS_DIR}}/linkedin-agent-skills/...li-human      Jakeschincariol/linkedin-agent-skill (detect.py)
Rules encoded here are the owner's summary of Steven Bartlett's 18th law
("fight for the first five seconds"): the hook must be clear, promising and surprising,
written for the most indifferent reader, with no introduction; most viewers are gone in
three seconds; a memorable oddity beats practical detail; cliches are invisible
wallpaper; provoking a feeling beats indifference.

Calibration (2026-12-03, 21 posts by two accounts the owner admires, public counts):
- 7 of 8 posts with 178 to 1,013 reactions FAILED the old gates. Three rules were
  contradicted and are now advice, not gates:
    * a "turn word" in the first 210 characters (7 of 8 proven posts lack one);
    * detect.py human score 70 (posts with 400 and 407 reactions score 50 to 60; it
      penalises lists and numbers, which is what performs);
    * "must not open with Here's" (a 482-reaction how-to opens exactly that way).
- The viral-ink hook score is weakly positive: the two lowest scores were the two
  lowest posts. It stays as the only score gate.
- What the eight posts share, now checked as advice: a number or a name in line one
  (7 of 8), a first line of 44 to 87 characters, 88 to 178 words, one idea per line.
- Checked but NOT performance signals on this sample (kept as INFO, never a warning):
  a literal "The catch:" (2 of 8, both Sisinty free-tool posts), a question at the end
  (4 of 8, the weakest and a strong one alike), a link in the body (Sisinty does both;
  the house rule stays first comment, owner measurement 2026-10-10).
- Hook score bands on the 9 posts (8 references plus the owner's asteroid post):
  everything scoring under 75 drew under 20 reactions; everything at 79 or more drew
  178 or more, except one Flor post at 100 with 60. Confounded by account (two of the
  three low scores are Flor's weakest, the third is the owner's, which did well per
  follower), so 65 stays the gate and 75 is a warning band.
Use --outcome after a post has been live a few days so the log learns what performs
for THIS account; reactions per 1,000 followers per day is the number to compare.
"""
import argparse
import datetime
import importlib.util
import json
import pathlib
import re
import sys
import types

TOOLS = pathlib.Path.home() / "tools"
VIRAL = TOOLS / "viral-ink"
LI_HUMAN = TOOLS / "linkedin-agent-skill" / "skills" / "li-human"
LOG = pathlib.Path(__file__).with_name("log.jsonl")

SEE_MORE = 210  # characters LinkedIn shows before "...more" on a phone
HOOK_MIN = 65
HOOK_GOOD = 75  # below this every sampled post drew under 20 reactions (9-post sample)
WORDS_MAX = 200  # the eight reference posts run 88 to 178 words
LINE_ONE_MAX = 90  # the eight reference first lines run 44 to 87 characters

INTRO = re.compile(
    r"^(i want to|i'd like to|have you ever|in today's|in the current|let me|"
    r"i'm excited|i'm thrilled|i'm happy|excited to share|happy to announce|"
    r"as we all know|everyone knows|we all know|let's dive|it's important to|let us)\b", re.I)
CLICHE = re.compile(
    r"\b(game[- ]changer|unlock|delve|landscape|in today's world|journey|leverage|synergy|"
    r"disrupt|revolutioni[sz]e|seamless|empower|thought leader|personal brand|level up|"
    r"double down|deep dive|groundbreaking|cutting[- ]edge)\b", re.I)
NUMBER = re.compile(r"(\d|[\u20b9$€£]\s?\d)")
PROPER = re.compile(r"\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)+\b")
NAME_MID = re.compile(r"(?<!^)(?<![.!?]\s)\b[A-Z][a-z]{2,}\b|\b[A-Z]{3,}\b")
STAKE = re.compile(
    r"\b(will|won't|cost|costs|lost|lose|made|make|crash|collapse|mistake|wrong|first|last|"
    r"never|only|because|why|how|free|cheap|dead)\b", re.I)
TURN = re.compile(r"\b(but|yet|however|instead|actually|turns out|except|until|while)\b", re.I)
ACRONYM = re.compile(r"\b[A-Z]{3,}\b")
ACRONYM_OK = {"NASA", "GSC", "SEO", "AEO", "CISO", "CTO", "CIO", "API", "LLM", "GDP", "CEO",
              "COO", "UAE", "USA", "RAG", "OKR", "SOC", "LLMOps".upper(), "MCP", "SQL", "YAML",
              "NVIDIA", "IBM", "AWS", "SAP", "GE", "TCS", "HCL", "WIPRO", "ZS", "UBS", "KPMG",
              "GTC", "ERP", "CRM", "SSO"}


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_scorers():
    """Load viral-ink's rule-based scorers without running its package initialisers."""
    for pkg, folder in (("src", VIRAL / "src"), ("src.hooks", VIRAL / "src" / "hooks")):
        if pkg not in sys.modules:
            module = types.ModuleType(pkg)
            module.__path__ = [str(folder)]
            sys.modules[pkg] = module
    classifier = load_module("src.hooks.classifier", VIRAL / "src" / "hooks" / "classifier.py")
    hook = load_module("src.scorer.hook_scorer", VIRAL / "src" / "scorer" / "hook_scorer.py")
    engagement = load_module("viral_engagement", VIRAL / "src" / "scorer" / "engagement_scorer.py")
    fmt = load_module("viral_format", VIRAL / "src" / "scorer" / "format_scorer.py")
    detect = load_module("li_detect", LI_HUMAN / "detect.py")
    lex = json.loads((LI_HUMAN / "slop.json").read_text(encoding="utf-8"))
    return classifier, hook, engagement, fmt, detect, lex


def check(text, scorers):
    classifier, hook, engagement, fmt, detect, lex = scorers
    lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
    first = lines[0] if lines else ""
    last = lines[-1] if lines else ""
    visible = text.strip()[:SEE_MORE]
    words = len(text.strip().split())
    out = []

    def add(level, name, detail):
        out.append((level, name, detail))

    # --- gates (the only two that can fail a draft) ---
    if len(first) > SEE_MORE:
        add("FAIL", "hook length", f"first line is {len(first)} characters; a phone cuts at about {SEE_MORE}")
    intro = INTRO.match(first)
    if intro:
        add("FAIL", "no introduction", f"opens with \"{intro.group(0)}\"; start on the incident")
    cliches = sorted({m.group(0).lower() for m in CLICHE.finditer(text)})
    if cliches:
        add("FAIL", "cliches are invisible", f"found: {', '.join(cliches)}")
    technique = classifier.classify_hook(first)
    hook_score = hook.score_hook(first)
    if hook_score >= HOOK_GOOD:
        add("PASS", "viral-ink hook", f"{hook_score}/100 ({technique})")
    elif hook_score >= HOOK_MIN:
        add("WARN", "viral-ink hook", f"{hook_score}/100 ({technique}); passes at {HOOK_MIN}, but every sampled "
            f"post under {HOOK_GOOD} drew under 20 reactions (9 posts, account-confounded)")
    else:
        add("FAIL", "viral-ink hook", f"{hook_score}/100 ({technique}); needs {HOOK_MIN}")

    # --- advice from the calibration ---
    if NUMBER.search(first) or PROPER.search(first) or NAME_MID.search(first):
        add("PASS", "number or name in line one", "line one gives the indifferent reader something to hold")
    else:
        add("WARN", "number or name in line one", "7 of 8 reference posts put a number or a name in line one")
    if len(first) > LINE_ONE_MAX:
        add("WARN", "line one length", f"{len(first)} characters; the reference first lines run 44 to 87")
    else:
        add("PASS", "line one length", f"{len(first)} characters; a finished idea, not a tease")
    if words > WORDS_MAX:
        add("WARN", "length", f"{words} words; the reference posts run 88 to 178")
    else:
        add("PASS", "length", f"{words} words")
    if re.search(r"\bthe catch\b", text, re.I):
        add("INFO", "the catch", "stated (Sisinty's device in his free-tool posts; 2 of 8 references)")
    else:
        add("INFO", "the catch", "no \"The catch:\" line (6 of 8 references have none)")
    if last.endswith("?"):
        add("INFO", "closing question", "ends on a question (4 of 8 references, weak and strong alike: not a signal)")
    else:
        add("INFO", "closing question", "ends without a question (4 of 8 references)")
    per_line = words / max(1, len(lines))
    if per_line > 20:
        add("INFO", "line rhythm", f"{per_line:.0f} words per line on average; the references keep one idea per line")
    if "http" in text:
        add("INFO", "link placement", "a link sits in the body; house rule is first comment (Sisinty does both)")
    if not (STAKE.search(visible) or NUMBER.search(visible)):
        add("WARN", "promising", "nothing in the first 210 characters says what is at stake")
    if TURN.search(visible):
        add("INFO", "turn word", f"a turn on \"{TURN.search(visible).group(0)}\" (advice only: 7 of 8 references have none)")
    unknown = [a for a in ACRONYM.findall(first) if a not in ACRONYM_OK]
    if unknown:
        add("WARN", "clear", f"unexplained capital letters in the first line: {', '.join(unknown)}")
    # Retention: a number or a name at least every 60 words (house rule, not a signal).
    gap_max, gap_now = 0, 0
    for paragraph in re.split(r"\n\s*\n|\n", text):
        if not paragraph.split():
            continue
        gap_now += len(paragraph.split())
        if NUMBER.search(paragraph) or PROPER.search(paragraph) or NAME_MID.search(paragraph):
            gap_max = max(gap_max, gap_now)
            gap_now = 0
    gap_max = max(gap_max, gap_now)
    if gap_max > 60:
        add("WARN", "re-hook", f"{gap_max} words run without a number or a name")

    # --- machine scores (advice) ---
    add("INFO", "viral-ink engagement", f"{engagement.score_engagement(text)}/100")
    add("INFO", "viral-ink format", f"{fmt.score_format(text)}/100")
    results, overall, verdict = detect.run(text, lex)
    add("INFO", "detect.py human score (advice)",
        f"{overall:.1f} {verdict}; not a gate since 2026-12-03 (posts with 400+ reactions score 50 to 60)")
    passed = not any(level == "FAIL" for level, _, _ in out)
    return {"pass": passed, "lines": out, "first": first, "technique": technique,
            "hook_score": hook_score, "human_score": round(overall, 1), "words": words,
            "advice": sum(1 for level, _, _ in out if level == "WARN")}


def main():
    parser = argparse.ArgumentParser(description="Hook check for a LinkedIn draft.")
    parser.add_argument("input", nargs="?", default="-", help="file, or - for stdin")
    parser.add_argument("--no-log", action="store_true", help="do not append to log.jsonl")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--label", default="", help="a name for the draft, kept in the log")
    parser.add_argument("--outcome", default="",
                        help="after posting: reactions=9,comments=1,days=1.5,followers=5912")
    args = parser.parse_args()
    # No draft piped and an --outcome given: log the outcome alone.
    if args.input == "-" and sys.stdin.isatty():
        if not args.outcome:
            parser.error("pipe a draft, or pass --outcome reactions=9,comments=1,days=1.5,followers=5912")
        args.no_log = True
        text = ""
    else:
        text = sys.stdin.read() if args.input == "-" else pathlib.Path(args.input).read_text(encoding="utf-8")
    if args.outcome:
        outcome = {"date": datetime.date.today().isoformat(), "kind": "outcome", "label": args.label}
        for pair in args.outcome.split(","):
            key, _, value = pair.partition("=")
            outcome[key.strip()] = float(value) if "." in value else int(value)
        followers, days = outcome.get("followers", 0), outcome.get("days", 1)
        if followers and days:
            outcome["reactions_per_1k_followers_per_day"] = round(
                outcome.get("reactions", 0) / followers * 1000 / days, 3)
        with LOG.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(outcome) + "\n")
        print(f"  outcome logged: {json.dumps(outcome)}")
    if not text:
        sys.exit(0)
    scorers = load_scorers()
    result = check(text, scorers)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for level, name, detail in result["lines"]:
            if level == "INFO":
                continue
            print(f"  {level:<4} {name:<26} {detail}")
        for level, name, detail in result["lines"]:
            if level == "INFO":
                print(f"  {level:<4} {name:<26} {detail}")
        print(f"\n  {'VERDICT':<31} {'PASS' if result['pass'] else 'FAIL'}   "
              f"hook {result['hook_score']} ({result['technique']}), human {result['human_score']} (advice), "
              f"{result['words']} words, {result['advice']} warning(s)")
    if not args.no_log:
        entry = {"date": datetime.date.today().isoformat(), "kind": "check", "label": args.label,
                 "first": result["first"], "technique": result["technique"],
                 "hook_score": result["hook_score"], "human_score": result["human_score"],
                 "words": result["words"], "pass": result["pass"], "advice": result["advice"]}
        with LOG.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
    sys.exit(0 if result["pass"] else 1)


if __name__ == "__main__":
    main()
