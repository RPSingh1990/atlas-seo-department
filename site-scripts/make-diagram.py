"""Branded diagram generator for essays — deterministic, palette-matched.

Generates static + animated SVG diagrams in the site's editorial palette.
Animated SVGs loop like GIFs but stay crisp on retina and weigh ~2KB.

Usage (from repo root): python3 scripts/make-diagram.py
Outputs under public/images/diagrams/, resolved relative to this script.
"""

from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "public" / "images" / "diagrams"

PAPER = "#f6f3ec"
INK = "#151515"
GRAPHITE = "#2a2a2a"
MUTED = "#6a645d"
ACCENT = "#6d2f2d"
LINE = "#d9d0c1"
CARD = "#fffdf8"
MONO = "'Geist Mono', ui-monospace, Menlo, monospace"
SANS = "'Geist', -apple-system, sans-serif"


def node(x, y, w, h, label, sub="", accent=False):
    fill = ACCENT if accent else CARD
    stroke = ACCENT if accent else LINE
    tcolor = "#fffdf8" if accent else INK
    scolor = "#f0e4e2" if accent else MUTED
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    if sub:
        sub_size = 12 if len(sub) <= 24 else 10.5  # keep long subs inside the box
        s += f'<text x="{x + w/2}" y="{y + h/2 - 4}" text-anchor="middle" font-family="{MONO}" font-size="15" font-weight="700" fill="{tcolor}">{label}</text>'
        s += f'<text x="{x + w/2}" y="{y + h/2 + 15}" text-anchor="middle" font-family="{SANS}" font-size="{sub_size}" fill="{scolor}">{sub}</text>'
    else:
        s += f'<text x="{x + w/2}" y="{y + h/2 + 5}" text-anchor="middle" font-family="{MONO}" font-size="15" font-weight="700" fill="{tcolor}">{label}</text>'
    return s


def ontology_map():
    """Animated: ontology (rules, left) draws the knowledge graph (map, right); query walks below."""
    W, H = 1100, 660
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{SANS}">',
         f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
         # LEFT: the rules
         f'<text x="290" y="70" text-anchor="middle" font-family="{MONO}" font-size="13" letter-spacing="3" fill="{ACCENT}">1. THE RULES</text>',
         f'<rect x="70" y="92" width="440" height="270" rx="20" fill="{CARD}" stroke="{LINE}" stroke-width="1.5"/>',
         f'<text x="290" y="134" text-anchor="middle" font-family="{MONO}" font-size="15" font-weight="700" fill="{INK}">ONTOLOGY</text>',
         f'<text x="290" y="158" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">the vocabulary: what things are</text>',
         f'<text x="120" y="205" font-family="{MONO}" font-size="16" fill="{GRAPHITE}">Person</text>',
         f'<text x="250" y="205" font-family="{MONO}" font-size="16" fill="{ACCENT}">works_at</text>',
         f'<text x="380" y="205" font-family="{MONO}" font-size="16" fill="{GRAPHITE}">Account</text>',
         f'<text x="120" y="245" font-family="{SANS}" font-size="13" fill="{MUTED}">rule 1: a job change needs a source</text>',
         f'<text x="120" y="272" font-family="{SANS}" font-size="13" fill="{MUTED}">rule 2: every answer names its nodes</text>',
         f'<text x="120" y="299" font-family="{SANS}" font-size="13" fill="{MUTED}">rule 3: conflicts resolve to written precedence</text>',
         # arrow between panels
         f'<path d="M 525 227 L 565 227" stroke="{ACCENT}" stroke-width="2.5" fill="none" stroke-dasharray="7 5"/>',
         f'<polygon points="565,220 580,227 565,234" fill="{ACCENT}"/>',
         f'<text x="545" y="210" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{ACCENT}">draws</text>',
         # RIGHT: the map
         f'<text x="810" y="70" text-anchor="middle" font-family="{MONO}" font-size="13" letter-spacing="3" fill="{ACCENT}">2. THE MAP</text>',
         f'<rect x="590" y="92" width="440" height="270" rx="20" fill="#fbfaf6" stroke="{LINE}" stroke-width="1.5"/>',
         f'<text x="810" y="134" text-anchor="middle" font-family="{MONO}" font-size="15" font-weight="700" fill="{INK}">KNOWLEDGE GRAPH</text>',
         f'<text x="810" y="158" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">the territory: this person, this company, now</text>',
         node(615, 195, 125, 60, "Person", "Ananya V."),
         node(755, 195, 125, 60, "works_at", "Mar 2024 - source", accent=True),
         node(895, 195, 125, 60, "Account", "Helios Retail"),
         f'<line x1="740" y1="225" x2="755" y2="225" stroke="{ACCENT}" stroke-width="2"/>',
         f'<line x1="880" y1="225" x2="895" y2="225" stroke="{ACCENT}" stroke-width="2"/>',
         f'<text x="810" y="305" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">1 node changes state and every answer touching it updates</text>',
         # BOTTOM: the query walking
         f'<text x="550" y="425" text-anchor="middle" font-family="{MONO}" font-size="13" letter-spacing="3" fill="{ACCENT}">3. A QUERY, WALKING VERIFIED EDGES</text>',
         f'<rect x="70" y="445" width="960" height="185" rx="20" fill="#fbfaf6" stroke="{LINE}" stroke-width="1.5"/>',
         f'<text x="120" y="487" font-family="{SANS}" font-size="14" fill="{GRAPHITE}">"Who at Helios Retail can approve a data partnership?"</text>',
         # the visible track: a drawn edge with three labeled stops, and the pulse walks THE LINE
         f'<line x1="260" y1="545" x2="840" y2="545" stroke="{ACCENT}" stroke-width="2.5"/>',
         f'<circle cx="260" cy="545" r="10" fill="{CARD}" stroke="{ACCENT}" stroke-width="2.5"/>',
         f'<circle cx="550" cy="545" r="10" fill="{ACCENT}" stroke="{ACCENT}"/>',
         f'<circle cx="840" cy="545" r="10" fill="{CARD}" stroke="{ACCENT}" stroke-width="2.5"/>',
         f'<text x="260" y="585" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="700" fill="{GRAPHITE}">Person</text>',
         f'<text x="550" y="585" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="700" fill="{GRAPHITE}">works_at</text>',
         f'<text x="840" y="585" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="700" fill="{GRAPHITE}">Account</text>',
         f'<text x="260" y="604" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{MUTED}">Ananya Verma</text>',
         f'<text x="550" y="604" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{MUTED}">Mar 2024 · her announcement</text>',
         f'<text x="840" y="604" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{MUTED}">Helios Retail</text>',
         f'<circle r="7" fill="{ACCENT}" opacity="0.85"><animateMotion dur="3s" repeatCount="indefinite" path="M 260 545 L 840 545"/></circle>',
         '</svg>']
    return "\n".join(s)


def graphrag_compare():
    """Animated: vector RAG vs GraphRAG retrieval, pulse walking the graph."""
    W, H = 1100, 470
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{SANS}">',
         f'<rect width="{W}" height="{H}" fill="{PAPER}"/>']
    s.append(f'<text x="290" y="56" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{INK}">VECTOR RAG</text>')
    s.append(f'<text x="290" y="78" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{MUTED}">finds text that sounds similar</text>')
    for x, y, t in [(120, 110, "chunk 1"), (330, 110, "chunk 2"), (120, 195, "chunk 3"), (330, 195, "chunk 4")]:
        s.append(f'<rect x="{x}" y="{y}" width="140" height="50" rx="10" fill="{CARD}" stroke="{LINE}"/>')
        s.append(f'<text x="{x+70}" y="{y+30}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{MUTED}">{t}</text>')
    s.append(f'<rect x="205" y="285" width="170" height="54" rx="14" fill="{CARD}" stroke="{INK}" stroke-width="1.5"/>')
    s.append(f'<text x="290" y="317" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{INK}">query</text>')
    for x, y in [(190, 160), (400, 160), (190, 245), (400, 245)]:
        s.append(f'<line x1="{x}" y1="{y}" x2="290" y2="285" stroke="{LINE}" stroke-width="1.5" stroke-dasharray="4 4"/>')
    s.append(f'<text x="290" y="372" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">similar-sounding chunks, no connective tissue</text>')
    s.append(f'<line x1="550" y1="36" x2="550" y2="380" stroke="{LINE}" stroke-width="1.5"/>')
    s.append(f'<text x="820" y="56" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{ACCENT}">GRAPHRAG</text>')
    s.append(f'<text x="820" y="78" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{MUTED}">walks entities and relationships</text>')
    pts = {"A": (660, 130), "B": (950, 130), "C": (660, 250), "D": (950, 250), "E": (810, 190)}
    for k, (x, y) in pts.items():
        s.append(f'<circle cx="{x}" cy="{y}" r="26" fill="{CARD}" stroke="{ACCENT}" stroke-width="1.5"/>')
        s.append(f'<text x="{x}" y="{y+5}" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{INK}">{k}</text>')
    for a, b in [("A", "E"), ("B", "E"), ("C", "E"), ("D", "E"), ("A", "C"), ("B", "D")]:
        x1, y1 = pts[a]; x2, y2 = pts[b]
        s.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{ACCENT}" stroke-width="1.8"/>')
    s.append(f'<rect x="735" y="285" width="170" height="54" rx="14" fill="{ACCENT}"/>')
    s.append(f'<text x="820" y="317" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="#fffdf8">query</text>')
    s.append(f'<line x1="810" y1="216" x2="820" y2="285" stroke="{ACCENT}" stroke-width="2"/>')
    s.append(f'<circle r="6" fill="{ACCENT}"><animateMotion dur="2.2s" repeatCount="indefinite" path="M 660 130 L 810 190 L 950 130"/></circle>')
    s.append(f'<text x="820" y="372" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">multi-hop reasoning with provenance: every hop names its edge</text>')
    s.append('</svg>')
    return "\n".join(s)


def arrow(x1, y1, x2, y2, label="", accent=True, flow=True, color=None):
    """Arrow with an animated dash flow (SMIL) so every diagram visibly moves."""
    c = color or (ACCENT if accent else MUTED)
    if abs(x2 - x1) < 1:  # vertical
        dash_attr = f'stroke-dasharray="6 6"'
        anim = (f'<animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.5s" '
                f'repeatCount="indefinite"/>') if flow else ""
        if y2 > y1:
            s = f'<path d="M {x1} {y1} L {x2} {y2 - 14}" stroke="{c}" stroke-width="2.5" fill="none" {dash_attr}>{anim}</path>'
            s += f'<polygon points="{x2 - 7},{y2 - 14} {x2},{y2} {x2 + 7},{y2 - 14}" fill="{c}"/>'
        else:
            s = f'<path d="M {x1} {y1} L {x2} {y2 + 14}" stroke="{c}" stroke-width="2.5" fill="none" {dash_attr}>{anim}</path>'
            s += f'<polygon points="{x2 - 7},{y2 + 14} {x2},{y2} {x2 + 7},{y2 + 14}" fill="{c}"/>'
    else:
        anim = (f'<animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.5s" '
                f'repeatCount="indefinite"/>') if flow else ""
        s = f'<path d="M {x1} {y1} L {x2 - 14} {y2}" stroke="{c}" stroke-width="2.5" fill="none" stroke-dasharray="6 6">{anim}</path>'
        s += f'<polygon points="{x2 - 14},{y2 - 7} {x2},{y2} {x2 - 14},{y2 + 7}" fill="{c}"/>'
    if label:
        s += f'<text x="{(x1 + x2) / 2}" y="{y1 - 10}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{c}">{label}</text>'
    return s


def link(x1, y1, x2, y2, color=None, dur="1.8s"):
    """Plain connector line with animated dash flow (no arrowhead)."""
    c = color or LINE
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="2" stroke-dasharray="5 6">'
            f'<animate attributeName="stroke-dashoffset" from="22" to="0" dur="{dur}" repeatCount="indefinite"/></line>')


def breathe(x, y, w, h, color=ACCENT, dur="3s"):
    """Soft pulsing outline around a box — the 'alive core' effect."""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="none" stroke="{color}" stroke-width="2.5" opacity="0.6">'
            f'<animate attributeName="opacity" values="0.6;0.15;0.6" dur="{dur}" repeatCount="indefinite"/></rect>')


def sweep(x1, x2, y_from, y_to, color=ACCENT, dur="4s"):
    """A soft scan line sweeping vertically between two y positions."""
    return (f'<line x1="{x1}" x2="{x2}" stroke="{color}" stroke-width="2" opacity="0.3">'
            f'<animate attributeName="y1" values="{y_from};{y_to};{y_from}" dur="{dur}" repeatCount="indefinite"/>'
            f'<animate attributeName="y2" values="{y_from};{y_to};{y_from}" dur="{dur}" repeatCount="indefinite"/></line>')


def stage_row(stages, y, x0=70, w=960, box_h=86, accent_last=True):
    """Evenly spaced stage boxes with arrows between them, spanning x0..x0+w.
    stages = [(label, sub), ...]"""
    n = len(stages)
    gap = 34
    bw = (w - (n - 1) * gap) / n
    out = []
    for i, (label, sub) in enumerate(stages):
        x = x0 + i * (bw + gap)
        last = accent_last and i == n - 1
        out.append(node(x, y, bw, box_h, label, sub, accent=last))
        if i:
            out.append(arrow(x - gap + 4, y + box_h / 2, x - 2, y + box_h / 2))
    return "\n".join(out)


def shell(W, H, body):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{SANS}">',
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        body, '</svg>'])


def _header(xc, kicker, sub=""):
    s = f'<text x="{xc}" y="62" text-anchor="middle" font-family="{MONO}" font-size="13" letter-spacing="3" fill="{ACCENT}">{kicker}</text>'
    if sub:
        s += f'<text x="{xc}" y="86" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">{sub}</text>'
    return s


def sql_to_graph():
    """Foreign keys become semantic edges; the graph agents can walk."""
    W, H = 1100, 400
    body = _header(550, "FROM SQL SCHEMA TO QUERYABLE KNOWLEDGE", "no migration — the vocabulary is read off the schema you already run")
    body += stage_row(
        [("SQL TABLES", "customers, orders"),
         ("FOREIGN KEYS", "already declared"),
         ("ENTITY NODES", "Customer, Product"),
         ("SEMANTIC EDGES", "placed, escalated"),
         ("AGENT QUERY", "multi-hop, sourced")],
        y=150)
    body += f'<text x="550" y="310" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">the foreign key already states the relationship; the graph just makes it speakable</text>'
    return shell(W, H, body)


def pilot_graveyard():
    """Two lanes out of the demo: the default drifts to the graveyard; the owned lane ships."""
    W, H = 1100, 470
    body = _header(550, "TWO LANES LEAVE EVERY DEMO")
    # muted default lane
    body += f'<text x="550" y="130" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="700" fill="{MUTED}">THE DEFAULT LANE</text>'
    body += stage_row(
        [("DEMO", "everyone applauds"),
         ("PILOT", "sandbox, no workflow"),
         ("NO OWNER", "nobody owns the outcome"),
         ("NO INTEGRATION", "CSVs and enthusiasm"),
         ("GRAVEYARD", "renewal not renewed")],
        y=155, accent_last=False)
    # accent production lane
    body += f'<text x="550" y="300" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="700" fill="{ACCENT}">THE PRODUCTION LANE</text>'
    body += stage_row(
        [("NAMED OWNER", "a name, a pager, authority"),
         ("WORKFLOW FIT", "lives inside the daily job"),
         ("GUARDRAILS AS CODE", "budgets that stop, not warn"),
         ("EVAL BEFORE SCALE", "replayed on every change"),
         ("PRODUCTION", "measured, owned, renewed")],
        y=325, accent_last=True)
    return shell(W, H, body)


def sdr_governance():
    """Five gates around the agent core: capability inside, constraints enforced."""
    W, H = 1100, 470
    body = _header(550, "THE GOVERNANCE RING AROUND AN AI SDR")
    body += node(430, 170, 240, 120, "AI SDR CORE", "research · draft · recommend", accent=True)
    gates = [
        (70, 120, "1 · CONSTITUTION", "what it may never do, in code"),
        (790, 120, "2 · HARD CAPS", "ceilings that stop, not warn"),
        (70, 300, "3 · RATIFIED LEARNING", "new rules proposed, human-approved"),
        (790, 300, "4 · DRIFT TRIPWIRE", "auto-audit vs constitution"),
        (430, 360, "5 · EMERGENCY STOP", "one switch, outranks everything"),
    ]
    for x, y, label, sub in gates:
        body += node(x, y, 240, 92, label, sub)
    body += link(310, 180, 430, 205, dur="1.6s")
    body += link(790, 180, 670, 205, dur="1.6s")
    body += link(310, 330, 430, 260, dur="2.1s")
    body += link(790, 330, 670, 260, dur="2.1s")
    body += link(550, 360, 550, 290, dur="1.3s")
    body += breathe(430, 170, 240, 120)
    return shell(W, H, body)


def ontology_layers():
    """The missing tier: raw data below, ontology in the middle, action on top."""
    W, H = 1100, 460
    body = _header(550, "THE MISSING ARCHITECTURAL TIER")
    body += node(250, 120, 600, 84, "AGENTS &amp; ACTIONS", "draft, update, send — operational moves", accent=True)
    body += arrow(550, 210, 550, 238)
    body += node(250, 240, 600, 120, "THE ONTOLOGY", "entities, relationships, and the rules of legal action")
    body += arrow(550, 366, 550, 392)
    body += node(250, 394, 600, 60, "RAW ENTERPRISE DATA", "CRM · ERP · tickets · documents")
    body += f'<text x="565" y="229" font-family="{MONO}" font-size="11" fill="{ACCENT}">acts only through</text>'
    body += f'<text x="565" y="384" font-family="{MONO}" font-size="11" fill="{ACCENT}">reads &amp; writes governed state</text>'
    return shell(W, H, body)


def crm_split():
    """Record-keeping CRM vs the agentic CRM that acts and waits for veto."""
    W, H = 1100, 430
    body = _header(550, "RECORD-KEEPING VS ACTING")
    body += f'<text x="275" y="130" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{MUTED}">TRADITIONAL CRM</text>'
    body += stage_row([("RECORDS", "calls, notes, stages"),
                       ("REPORTS", "what already happened"),
                       ("REMINDS", "a human must move")], y=155, w=480, x0=40, accent_last=False)
    body += f'<line x1="550" y1="110" x2="550" y2="400" stroke="{LINE}" stroke-width="1.5"/>'
    body += f'<text x="825" y="130" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{ACCENT}">AGENTIC CRM</text>'
    body += stage_row([("WATCHES", "signals, changes"),
                       ("DRAFTS", "the next action"),
                       ("PROPOSES", "veto stays human")], y=155, w=480, x0=580, accent_last=True)
    body += f'<text x="550" y="392" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">the system of record becomes a system of action — with the veto kept human</text>'
    return shell(W, H, body)


def portfolio_math():
    """Deposits are not gains: the naive lane flatters, the ledger lane tells the truth."""
    W, H = 1100, 430
    body = _header(550, "DEPOSITS ARE NOT GAINS")
    body += f'<text x="275" y="130" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{MUTED}">THE NAIVE DASHBOARD</text>'
    body += stage_row([("CURRENT VALUE", "what it shows"),
                       ("MINUS INVESTED", "ignores WHEN"),
                       ("\"GAIN\"", "flattering, wrong")], y=155, w=480, x0=40, accent_last=False)
    body += f'<line x1="550" y1="110" x2="550" y2="400" stroke="{LINE}" stroke-width="1.5"/>'
    body += f'<text x="825" y="130" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{ACCENT}">THE HONEST LEDGER</text>'
    body += stage_row([("DATED FLOWS", "every deposit"),
                       ("MONEY-WEIGHTED", "time counts"),
                       ("TRUE XIRR", "price-validated")], y=155, w=480, x0=580, accent_last=True)
    body += f'<text x="550" y="392" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">same inputs, opposite conclusions — the math you choose decides which you see</text>'
    return shell(W, H, body)


def gcc_90day():
    """The 90-day arc exactly as the essay runs it: baseline, govern+shadow, cutover."""
    W, H = 1100, 380
    body = _header(550, "FROM COST CENTER TO INTELLIGENCE ENGINE", "the 90-day arc")
    body += stage_row(
        [("DAYS 0-30", "baseline one real workflow, as-is"),
         ("DAYS 31-60", "governance spine, then shadow agent"),
         ("DAYS 61-90", "cut over, instrument like a CFO")],
        y=150, box_h=100)
    body += f'<text x="550" y="310" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">baseline before agents; governance before autonomy; instrumented cutover before scale</text>'
    return shell(W, H, body)


def crm_capability():
    """Capability rows: what the traditional CRM does vs what the agentic CRM does."""
    W, H = 1100, 480
    rows = [
        ("DATA ENTRY", "typed by humans, rots quietly", "observed from mail, calls, calendars"),
        ("FOLLOW-UPS", "a task list a human must clear", "drafted, scheduled, vetoed by you"),
        ("PIPELINE STAGES", "updated when someone remembers", "proposed with evidence attached"),
        ("LEARNING", "none — reports look backward", "standing rules, ratified, revocable"),
    ]
    body = _header(550, "SAME DESK, TWO SYSTEMS")
    body += f'<text x="330" y="112" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{MUTED}">TRADITIONAL</text>'
    body += f'<text x="770" y="112" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{ACCENT}">AGENTIC</text>'
    y = 136
    for cap, old, new in rows:
        body += f'<rect x="70" y="{y}" width="180" height="64" rx="12" fill="{CARD}" stroke="{LINE}"/>'
        body += f'<text x="160" y="{y + 37}" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="700" fill="{INK}">{cap}</text>'
        body += f'<rect x="270" y="{y}" width="360" height="64" rx="12" fill="#fbfaf6" stroke="{LINE}"/>'
        body += f'<text x="450" y="{y + 37}" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">{old}</text>'
        body += f'<rect x="650" y="{y}" width="380" height="64" rx="12" fill="{ACCENT}"/>'
        body += f'<text x="840" y="{y + 37}" text-anchor="middle" font-family="{SANS}" font-size="13" fill="#fffdf8">{new}</text>'
        y += 84
    body += sweep(650, 1030, 136, 452, dur="4.5s")
    return shell(W, H, body)


def voice_memory():
    """Say it once; the graph keeps it; the brief returns it at the right moment."""
    W, H = 1100, 400
    body = _header(550, "SAY IT ONCE, HEAR IT WHEN IT MATTERS")
    body += stage_row(
        [("SAY IT", "voice note, mid-errand"),
         ("ON-DEVICE", "transcribed where you said it"),
         ("MEMORY GRAPH", "people, dates, promises"),
         ("THE BRIEF", "returns it before you need it")],
        y=150)
    body += f'<text x="550" y="300" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">your voice never trains any model but yours — the boundary is the design, not a setting</text>'
    return shell(W, H, body)


def ontology_vs_taxonomy():
    """Three panels: taxonomy organizes, ontology rules, knowledge graph populates."""
    W, H = 1100, 470
    body = _header(550, "TAXONOMY, ONTOLOGY, KNOWLEDGE GRAPH", "three words your architects keep conflating")
    # taxonomy tree
    body += f'<text x="220" y="130" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="700" fill="{MUTED}">TAXONOMY</text>'
    body += f'<text x="220" y="150" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{MUTED}">a tree of categories</text>'
    body += f'<rect x="170" y="170" width="100" height="44" rx="10" fill="{CARD}" stroke="{LINE}"/>'
    body += f'<text x="220" y="197" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{INK}">Finance</text>'
    for lx in (60, 165, 270):
        body += f'<line x1="220" y1="214" x2="{lx + 45}" y2="252" stroke="{LINE}" stroke-width="1.5"/>'
        body += f'<rect x="{lx}" y="252" width="90" height="44" rx="10" fill="{CARD}" stroke="{LINE}"/>'
        body += f'<text x="{lx + 45}" y="279" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{INK}">{"AP" if lx == 60 else ("AR" if lx == 165 else "GL")}</text>'
    body += f'<text x="220" y="330" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{MUTED}">cannot model cross-department rules</text>'
    # ontology
    body += f'<text x="550" y="130" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="700" fill="{ACCENT}">ONTOLOGY</text>'
    body += f'<text x="550" y="150" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{MUTED}">the schema and the rules</text>'
    body += f'<rect x="410" y="170" width="280" height="126" rx="14" fill="{ACCENT}"/>'
    body += f'<text x="550" y="205" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="700" fill="#fffdf8">Account · Ticket · Policy</text>'
    body += f'<text x="550" y="232" text-anchor="middle" font-family="{SANS}" font-size="12" fill="#f0e4e2">rule: an active P0 ticket</text>'
    body += f'<text x="550" y="252" text-anchor="middle" font-family="{SANS}" font-size="12" fill="#f0e4e2">blocks outreach — enforced in code</text>'
    body += f'<text x="550" y="330" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{MUTED}">meaning plus constraints, before any model runs</text>'
    # knowledge graph
    body += f'<text x="880" y="130" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="700" fill="{INK}">KNOWLEDGE GRAPH</text>'
    body += f'<text x="880" y="150" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{MUTED}">the real territory, populated</text>'
    boxes = {"Client": (750, 180), "Open ticket": (920, 180), "Owner": (835, 285)}
    for label, (x, y) in boxes.items():
        body += f'<rect x="{x}" y="{y}" width="120" height="42" rx="12" fill="{CARD}" stroke="{ACCENT}" stroke-width="1.8"/>'
        body += f'<text x="{x + 60}" y="{y + 26}" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="700" fill="{INK}">{label}</text>'
    body += link(870, 201, 920, 201, color=ACCENT, dur="1.4s")
    body += link(800, 222, 870, 285, color=ACCENT, dur="1.9s")
    body += link(970, 222, 915, 285, color=ACCENT, dur="1.7s")
    body += f'<text x="880" y="355" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{MUTED}">this account, this ticket, this person — now</text>'
    body += f'<line x1="390" y1="150" x2="390" y2="340" stroke="{LINE}" stroke-width="1.5"/>'
    body += f'<line x1="710" y1="150" x2="710" y2="340" stroke="{LINE}" stroke-width="1.5"/>'
    return shell(W, H, body)


def receipts_board():
    """Animated: the receipts board - three running systems, their published numbers,
    and a source stamp that pulses. Every number on this board links to its essay."""
    W, H = 1100, 560
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{SANS}">',
         f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
         f'<text x="550" y="64" text-anchor="middle" font-family="{MONO}" font-size="14" letter-spacing="3" fill="{ACCENT}">THE RECEIPTS BOARD</text>',
         f'<text x="550" y="92" text-anchor="middle" font-family="{SANS}" font-size="14" fill="{MUTED}">numbers from AI systems we actually run - every one with a source you can open</text>']
    cards = [
        (185, "ALFRED", "governed market graph, live",
         [("46", "knowledge cards"), ("154", "nodes"), ("170", "edges")]),
        (605, "THE SPRINT", "this site, measured daily",
         [("190", "Google impressions / 28d"), ("1", "first non-brand click"), ("13", "non-brand queries")]),
    ]
    for x, name, sub, rows in cards:
        s.append(f'<rect x="{x}" y="128" width="310" height="270" rx="20" fill="{CARD}" stroke="{LINE}" stroke-width="1.5"/>')
        s.append(f'<text x="{x + 24}" y="168" font-family="{MONO}" font-size="16" font-weight="700" fill="{INK}">{name}</text>')
        s.append(f'<text x="{x + 24}" y="192" font-family="{SANS}" font-size="12.5" fill="{MUTED}">{sub}</text>')
        ry = 232
        for num, label in rows:
            s.append(f'<text x="{x + 24}" y="{ry}" font-family="{MONO}" font-size="21" font-weight="700" fill="{ACCENT}">{num}</text>')
            s.append(f'<text x="{x + 130}" y="{ry}" font-family="{SANS}" font-size="12.5" fill="{GRAPHITE}">{label}</text>')
            ry += 52
    s.append(f'<rect x="70" y="436" width="960" height="76" rx="16" fill="#fbfaf6" stroke="{LINE}" stroke-width="1.5"/>')
    s.append(f'<line x1="100" y1="474" x2="420" y2="474" stroke="{ACCENT}" stroke-width="2.5" stroke-dasharray="10 7">'
             f'<animate attributeName="stroke-dashoffset" from="34" to="0" dur="1.6s" repeatCount="indefinite"/></line>')
    s.append(f'<circle cx="430" cy="474" r="9" fill="{CARD}" stroke="{ACCENT}" stroke-width="2.5"/>')
    s.append(f'<text x="460" y="468" font-family="{MONO}" font-size="14" font-weight="700" fill="{GRAPHITE}">SOURCE OR IT DID NOT HAPPEN</text>')
    s.append(f'<text x="460" y="492" font-family="{SANS}" font-size="12.5" fill="{MUTED}">every receipt links to the essay or case study where it is argued</text>')
    s.append('</svg>')
    return "\n".join(s)


def context_wave():
    """Animated: the vendor wave arriving over the ontology + knowledge graph base."""
    W, H = 1100, 520
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{SANS}">',
         f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
         f'<rect x="70" y="330" width="960" height="120" rx="20" fill="{CARD}" stroke="{LINE}" stroke-width="1.5"/>',
         f'<text x="550" y="378" text-anchor="middle" font-family="{MONO}" font-size="15" font-weight="700" fill="{INK}">ONTOLOGY \u2192 KNOWLEDGE GRAPH</text>',
         f'<text x="550" y="406" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">the substrate: vocabulary first, then the map - yours to own, regardless of the wave</text>',
         f'<text x="550" y="64" text-anchor="middle" font-family="{MONO}" font-size="14" letter-spacing="3" fill="{ACCENT}">THE CONTEXT WAVE \u00b7 OCTOBER 2026</text>']
    vendors = [("Neo4j Context Engine", 90), ("Kore.ai", 275), ("DataHub", 420),
               ("AllegroGraph", 545), ("Atlassian", 705), ("Arango", 855)]
    for label, x in vendors:
        s.append(f'<rect x="{x}" y="110" width="150" height="72" rx="14" fill="{CARD}" stroke="{ACCENT}" stroke-width="1.8"/>')
        s.append(f'<text x="{x + 75}" y="152" text-anchor="middle" font-family="{MONO}" font-size="12" font-weight="700" fill="{INK}">{label}</text>')
        s.append(f'<line x1="{x + 75}" y1="190" x2="{x + 75}" y2="330" stroke="{ACCENT}" stroke-width="1.5" stroke-dasharray="6 6">'
                 f'<animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.8s" repeatCount="indefinite"/></line>')
        s.append(f'<circle cx="{x + 75}" cy="330" r="6" fill="{ACCENT}"/>')
    s.append(f'<rect x="70" y="436" width="960" height="60" rx="16" fill="#fbfaf6" stroke="{LINE}" stroke-width="1.5"/>')
    s.append(f'<text x="550" y="474" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{MUTED}">six arrivals in two weeks - fighting over who defines the layer your ontology already owns</text>')
    s.append('</svg>')
    return "\n".join(s)


if __name__ == "__main__":
    import os
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    diagrams = [
        ("ontology-map-v3.svg", ontology_map),
        ("graphrag-compare.svg", graphrag_compare),
        ("sql-to-graph-v1.svg", sql_to_graph),
        ("pilot-graveyard-v1.svg", pilot_graveyard),
        ("sdr-governance-v1.svg", sdr_governance),
        ("ontology-layers-v1.svg", ontology_layers),
        ("crm-split-v1.svg", crm_split),
        ("portfolio-math-v1.svg", portfolio_math),
        ("gcc-90day-v1.svg", gcc_90day),
        ("crm-capability-v1.svg", crm_capability),
        ("voice-memory-v1.svg", voice_memory),
        ("ontology-vs-taxonomy-v1.svg", ontology_vs_taxonomy),
        ("lab-receipts-board-v1.svg", receipts_board),
        ("context-wave-v1.svg", context_wave),
    ]
    for name, fn in diagrams:
        path = OUT_DIR / name
        path.write_text(fn(), encoding="utf-8")
        print("wrote", path, path.stat().st_size, "bytes")
