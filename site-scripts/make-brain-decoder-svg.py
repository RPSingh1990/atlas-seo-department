#!/usr/bin/env python3
"""Generate the Essay 21 diagram (animated SVG, XML-valid): how Brain Perception Decoder is built.

A base model pretrained once on public recordings, then fine-tuned per person on hours inside
a scanner. SMIL flowing-dash arrows per house convention; versioned filename referenced with ?v=
cache-bust in essays.ts. Numbers are the manuscript's and Meta's Universal Brain Model page.
"""
from pathlib import Path

OUT_SVG = Path(__file__).resolve().parent.parent / "public/images/diagrams/brain-perception-decoder-v1.svg"

INK = "#2d2a26"
ACCENT = "#6d2f2d"
MUTED = "#6b6259"
BG = "#faf7f2"
CARD = "#ffffff"
SOFT = "#e8dcd8"

W, H = 1030, 540
MID = W // 2
BOX_W, BOX_Y, BOX_H = 190, 150, 150
X = (30, 290, 550, 810)


def text(x, y, s, size=17, fill=INK, weight=None, anchor="middle"):
    w = f' font-weight="{weight}"' if weight else ""
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{fill}"{w}>{s}</text>'


def box(x, lines, fill=CARD, stroke=ACCENT):
    out = [f'<rect x="{x}" y="{BOX_Y}" width="{BOX_W}" height="{BOX_H}" rx="14" fill="{fill}" '
           f'stroke="{stroke}" stroke-width="2"/>']
    out += [text(x + BOX_W // 2, y, s, size, colour, weight) for y, s, size, colour, weight in lines]
    return out


def arrow(x1, x2, label, dur="1.6s"):
    return [
        f'<path d="M {x1} 225 L {x2} 225" stroke="{ACCENT}" stroke-width="2.5" fill="none" '
        f'stroke-dasharray="6 6" marker-end="url(#arrow)">'
        f'<animate attributeName="stroke-dashoffset" from="24" to="0" dur="{dur}" repeatCount="indefinite"/>'
        "</path>",
        text((x1 + x2) // 2, 140, label, 15, MUTED),
    ]


parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
    f'aria-label="Diagram: public recordings train a shared Universal Brain Model, which is fine-tuned '
    f'per person on 262.5 hours of scans to make the Brain Perception Decoder.">',
    f'<rect width="{W}" height="{H}" fill="{BG}"/>',
    text(MID, 60, "The base model is shared. The hours in the scanner are not.", 32, INK, "bold"),
    text(MID, 94, "How Meta's Brain Perception Decoder is built", 18, MUTED),
    *box(X[0], [(196, "Public recordings", 19, INK, "bold"), (232, "113,000 hours", 23, ACCENT, "bold"),
                (264, "526 studies", 17, MUTED, None), (286, "35,000+ people", 17, MUTED, None)]),
    *box(X[1], [(188, "Universal Brain", 19, BG, "bold"), (212, "Model", 19, BG, "bold"),
                (246, "pretrained once,", 17, SOFT, None), (268, "shared by everyone", 17, SOFT, None)],
         fill=ACCENT, stroke=ACCENT),
    *box(X[2], [(196, "Four people", 19, INK, "bold"), (232, "262.5 hours", 23, ACCENT, "bold"),
                (264, "65.6 each, on average", 16, MUTED, None), (286, "inside a scanner", 17, MUTED, None)]),
    # the per-person box is the scarce part: a pulse ring on it
    f'<rect x="{X[2]}" y="{BOX_Y}" width="{BOX_W}" height="{BOX_H}" rx="14" fill="none" stroke="{ACCENT}" '
    f'stroke-width="2"><animate attributeName="opacity" values="0;0.8;0" dur="2.4s" repeatCount="indefinite"/></rect>',
    *box(X[3], [(188, "Brain Perception", 19, INK, "bold"), (212, "Decoder", 19, INK, "bold"),
                (246, "video, sound, language", 16, MUTED, None), (270, "the gist, not pixels", 16, MUTED, None)]),
    *arrow(X[0] + BOX_W + 4, X[1] - 4, "pretrain"),
    *arrow(X[1] + BOX_W + 4, X[2] - 4, "fine-tune"),
    *arrow(X[2] + BOX_W + 4, X[3] - 4, "reconstruct", dur="1.4s"),
    text((X[2] + X[3] + BOX_W) // 2, 340, "consent, hours in a multi-ton scanner, a decoder per person", 16, ACCENT),
    text(MID, 430, "Everyone can download the first number.", 25, INK, "bold"),
    text(MID, 466, "Nobody can download the second.", 25, ACCENT, "bold"),
    text(MID, 512, "Source: the Brain Perception Decoder manuscript and Meta's Universal Brain Model page (2026)",
         14, MUTED),
    '<defs><marker id="arrow" viewBox="0 0 10 7" orient="auto" markerWidth="10" markerHeight="7" refX="9" refY="3.5">'
    f'<path d="M0,0 L10,3.5 L0,7 z" fill="{ACCENT}"/></marker></defs>',
    "</svg>",
]
OUT_SVG.write_text("\n".join(parts) + "\n")
print("wrote", OUT_SVG)
