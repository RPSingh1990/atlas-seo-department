#!/usr/bin/env python3
"""Animated GIF for LinkedIn: the 2030 / 2040 / 2050 timeline for asteroid gold.

Output: seo/assets/gold-timeline.gif (not committed; seo/ is git-ignored), 1080x1080,
20 frames a second, one shared 255-colour palette so nothing flickers. Every frame is
drawn at 2.6x and downsampled (LANCZOS) so type and lines keep clean anti-aliased edges.
Motion is eased and overlapping; the cost line is a curve through its three points.
Same palette and type as the site's diagrams. Three still frames go to /tmp for a check.
"""
import math
import pathlib

from PIL import Image, ImageDraw, ImageFont

W = H = 1080          # output size (LinkedIn shows 1080 or larger)
S = 2.6               # supersampling factor
FPS, FRAMES, MS = 20, 112, 50
BG, INK, ACCENT, MUTED = "#faf7f2", "#2d2a26", "#6d2f2d", "#6b6259"
CARD, SOFT, LINE, GREEN, GOLD = "#ffffff", "#e8dcd8", "#d9d0c1", "#2e6b4f", "#b8862b"
OUT = pathlib.Path(__file__).resolve().parent.parent / "seo" / "assets" / "gold-timeline.gif"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
_fonts = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(BOLD if bold else REG, round(size * S))
    return _fonts[key]


def s(*values):
    return tuple(round(v * S) for v in values)


def rgb(hx):
    hx = hx.lstrip("#")
    return tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    """Colour a blended toward b by t in [0, 1]."""
    ca, cb = rgb(a), rgb(b)
    return tuple(round(ca[i] + (cb[i] - ca[i]) * t) for i in range(3))


def ease(t):
    """Ease-out cubic: fast start, soft landing."""
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def span(n, start, length):
    """Progress 0..1 of a motion that starts at frame `start` and lasts `length` frames."""
    return ease((n - start) / length)


def wrap(draw, text, fnt, width):
    words, lines, current = text.split(), [], ""
    for word in words:
        trial = (current + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= width * S or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


CARDS = (
    ("2030", "No", MUTED, "Nothing has come back from an asteroid for sale"),
    ("2040", "Maybe", ACCENT, "A first return starts a fifteen-year clock"),
    ("2050", "More believable", GREEN, "Supply big enough to move 220,000 tonnes"),
)
COSTS = (("$54,500", "Space Shuttle, per kg"), ("$2,700", "Falcon 9, per kg"), ("$185", "Starship's stated aim"))
POINTS = ((110, 646), (410, 706), (710, 746))
CONTROL = (2 * POINTS[1][0] - (POINTS[0][0] + POINTS[2][0]) / 2,
           2 * POINTS[1][1] - (POINTS[0][1] + POINTS[2][1]) / 2)


def curve(t):
    """Quadratic Bezier through the three cost points; t in [0, 1]."""
    (x0, y0), (cx, cy), (x2, y2) = POINTS[0], CONTROL, POINTS[2]
    x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t ** 2 * x2
    y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t ** 2 * y2
    return x, y


def draw_frame(n):
    img = Image.new("RGB", (round(W * S), round(H * S)), BG)
    d = ImageDraw.Draw(img)

    title_t = span(n, 0, 12)
    d.text(s(50, 44), "AI INVESTMENT RESEARCH", font=font(20, True), fill=mix(BG, MUTED, title_t))
    d.text(s(50, 76), "When does asteroid gold arrive?", font=font(52, True), fill=mix(BG, INK, title_t))
    d.text(s(50, 150), "Not 2030. Maybe 2040. More likely 2050.", font=font(29), fill=mix(BG, MUTED, title_t))

    # Cards rise 14 px while they fade in, in overlapping sequence.
    for i, (year, verdict, colour, reason) in enumerate(CARDS):
        t = span(n, 12 + i * 16, 18)
        x = 50 + i * 320
        lift = (1 - t) * 14
        fill = mix(BG, CARD, t)
        d.rounded_rectangle(s(x, 238 + lift, x + 290, 472 + lift), radius=round(18 * S),
                            fill=fill, outline=mix(LINE, colour, t), width=round(3 * S))
        d.text(s(x + 24, 256 + lift), year, font=font(70, True), fill=mix(SOFT, INK, t))
        d.text(s(x + 24, 342 + lift), verdict, font=font(29, True), fill=mix(SOFT, colour, t))
        for j, line in enumerate(wrap(d, reason, font(21), 240)):
            d.text(s(x + 24, 390 + j * 27 + lift), line, font=font(21), fill=mix(SOFT, MUTED, t))

    # The cost of a kilogram to orbit falls along a curve.
    label_t = span(n, 60, 12)
    d.text(s(50, 540), "Cost to put one kilogram in orbit", font=font(25, True), fill=mix(BG, INK, label_t))
    p = span(n, 64, 30)
    if p > 0:
        steps = 160
        pts = [s(*curve(p * k / steps)) for k in range(steps + 1)]
        d.line(pts, fill=ACCENT, width=round(7 * S), joint="curve")
        for i, (price, name) in enumerate(COSTS):
            t_para = 0.5 if i == 1 else (0.0 if i == 0 else 1.0)
            shown = span(n, 64 + round(30 * t_para), 8)
            if shown <= 0:
                continue
            cx, cy = POINTS[i]
            r = 10 * S * (0.6 + 0.4 * shown)
            d.ellipse((cx * S - r, cy * S - r, cx * S + r, cy * S + r), fill=mix(BG, ACCENT, shown))
            d.text(s(cx - 72, cy + 22), price, font=font(34, True), fill=mix(BG, INK, shown))
            d.text(s(cx - 72, cy + 66), name, font=font(20), fill=mix(BG, MUTED, shown))

    tail_t = span(n, 98, 10)
    if tail_t > 0:
        d.text(s(50, 900), "Meanwhile: roughly 25,000 tonnes of gold sit in Indian homes.",
               font=font(25, True), fill=mix(BG, GOLD, tail_t))
        d.text(s(50, 946), "{{SITE_HOST}} · Essay 18", font=font(20), fill=mix(BG, MUTED, tail_t))
    return img.resize((W, H), Image.LANCZOS)


def main():
    frames = [draw_frame(n) for n in range(FRAMES)]
    # One palette from the last frame (it contains every colour) keeps colours steady.
    palette = frames[-1].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    quantized = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    quantized[0].save(OUT, save_all=True, append_images=quantized[1:], duration=MS, loop=0,
                      optimize=False, disposal=1)
    for n in (30, 82, FRAMES - 1):
        frames[n].save(f"/tmp/gold-timeline-frame-{n}.png")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB, {FRAMES} frames at {FPS} fps, {W}x{H})")


if __name__ == "__main__":
    main()
