from PIL import Image, ImageDraw, ImageFont
import os

W, H = 1200, 630
PAPER = (246, 243, 236)
INK = (21, 21, 21)
GRAPHITE = (42, 42, 42)
MUTED = (106, 100, 93)
ACCENT = (109, 47, 45)
LINE = (217, 208, 193)

SERIF = "/System/Library/Fonts/Supplemental/Georgia.ttf"
MONO = "/System/Library/Fonts/Menlo.ttc"


def font(path, size, index=0):
    try:
        return ImageFont.truetype(path, size, index=index)
    except Exception:
        return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, max_width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def make(path, kicker, hook, sub):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 76):
        d.line([(x, 0), (x, H)], fill=(232, 228, 218), width=1)
    d.rectangle([64, 70, 64 + 64, 74], fill=ACCENT)

    f_kick = font(MONO, 26, index=0)
    f_hook = font(SERIF, 66)
    f_sub = font(MONO, 22, index=0)
    f_name = font(MONO, 20, index=0)

    d.text((64, 100), kicker.upper(), font=f_kick, fill=ACCENT)

    lines = wrap(d, hook, f_hook, W - 128)
    y = 168
    for ln in lines:
        d.text((64, y), ln, font=f_hook, fill=INK)
        y += 78

    d.line([(64, H - 108), (W - 64, H - 108)], fill=LINE, width=1)
    d.text((64, H - 84), sub, font=f_sub, fill=GRAPHITE)
    d.text((64, H - 50), "RAMANPREET SINGH ARORA  ·  BUILDER-SINGH.COM", font=f_name, fill=MUTED)
    img.save(path)
    print("wrote", path)


out = "{{SITE_DIR}}/public/images"
os.makedirs(out, exist_ok=True)

make(f"{out}/og-default.png", "The Lab", "I don't recommend what I haven't broken.", "AI transformation case studies, running past the demo")
make(f"{out}/og-fundhouse.png", "Case Study 01 · FundHouse", "The research engine that told me I was losing.", "Evidence-first AI for Indian equity · honest XIRR")
make(f"{out}/og-alfred.png", "Case Study 02 · Alfred", "The CRM is a product of the past.", "The agentic CRM blueprint · AI SDR · governance")
make(f"{out}/og-dex.png", "Case Study 03 · Dex", "Say it. It's handled.", "Voice-first capture · on-device · private beta")
make(f"{out}/og-relmint.png", "Case Study 04 · Relmint", "Your network is a market you already own.", "Relationship intelligence · live at relmint.com")

make(f"{out}/og-essay-dashboard.png", "Essay 01 · The Lab", "The dashboard that lied to me.", "Honest portfolio math · deposits are not gains")
make(f"{out}/og-essay-crm.png", "Essay 02 · The Lab", "The CRM is a product of the past.", "The agentic CRM · the AI SDR that pays rent first")
make(f"{out}/og-essay-dex.png", "Essay 03 · The Lab", "You'll forget this.", "Voice capture · on-device privacy · mechanisms beat promises")

make(f"{out}/og-essay-crm-compare.png", "Essay 04 · The Lab", "Agentic CRM vs traditional CRM.", "Record-keeping versus action · the migration blueprint")
make(f"{out}/og-essay-ontology.png", "Essay 05 · The Lab", "Agents don't need more integrations.", "They need an ontology · knowledge graphs · grounded answers")
make(f"{out}/og-essay-pilot-graveyard.png", "Essay 06 · The Lab", "The pilot graveyard.", "Why enterprise AI dies between demo and production")
make(f"{out}/og-essay-gcc.png", "Essay 07 · The Lab", "The GCC's next mandate.", "From cost center to intelligence engine · the 90-day move")
make(f"{out}/og-essay-graphrag.png", "Essay 08 · The Lab", "GraphRAG vs vector RAG: what they are and when to use each.", "The retrieval decision, priced · multi-hop economics")
make(f"{out}/og-essay-ontology-plain-words.png", "Essay 09 · The Lab", "What is an ontology, in plain words.", "Why your AI team keeps saying it · grounded architecture")
make(f"{out}/og-essay-build-knowledge-graph-from-sql.png", "Essay 10 · The Lab", "Build a Knowledge Graph from SQL.", "Turn foreign keys into semantic edges · zero migration")
make(f"{out}/og-essay-palantir-was-right.png", "Essay 11 · The Lab", "Palantir was right.", "What the ontology layer actually does · the operational world model")
make(f"{out}/og-essay-ai-sdr-governance.png", "Essay 12 · The Lab", "The AI SDR governance checklist.", "What to demand from any vendor before it touches your pipeline")
make(f"{out}/og-essay-context-graphs.png", "Essay 13 · The Lab", "Context graphs are having a moment.", "What the new layer adds over a knowledge graph · judge it before you buy")
make(f"{out}/og-essay-agent-registry.png", "Essay 15 · The Lab", "Agent registry: what it is, and the one I actually run.", "Four agents, one ledger · the seeing layer of agent governance")
make(f"{out}/og-essay-entity-resolution.png", "Essay 14 · The Lab", "Entity resolution in AI: what it is and why agents need it.", "Two records, one question · the matching layer under your agents")
make(f"{out}/og-essay-ciso-questions.png", "Essay 16 · The Lab", "The questions a CISO should ask before approving an AI agent.", "Six gates, the evidence to demand for each, and receipts from my own estate")
make(f"{out}/og-essay-registry-build-buy.png", "Essay 17 · The Lab", "Agent registry: build it in-house or buy one.", "Four agents, one markdown file · where the file stops and the product starts")
make(f"{out}/og-essay-asteroid-gold.png", "Essay 18 · The Lab", "Will asteroid mining crash the price of gold?", "Launch costs, a date for abundance · not 2030, maybe 2040, more likely 2050")
make(f"{out}/og-essay-dogfooding.png", "Essay 19 · The Lab", "Why is Anthropic its own best customer?", "Four habits behind the maker's own use · and what an enterprise can copy")
make(f"{out}/og-essay-auto-ontology.png", "Essay 20 · The Lab", "NVIDIA Auto Ontology, explained.", "Where it helps, where it does not · and how to measure the lift")
make(f"{out}/og-essay-brain-perception.png", "Essay 21 · The Lab", "It rebuilt a film from brain activity.", "Not mind reading · four people, 262 hours in a scanner · what the paper says")
make(f"{out}/og-lab-receipts.png", "The Lab · Receipts", "Numbers from AI systems I actually run.", "46 cards, 154 nodes, measured traffic, published with sources")

