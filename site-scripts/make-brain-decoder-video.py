#!/usr/bin/env python3
"""Explainer video for Essay 21 (Meta's Brain Perception Decoder): what the paper says in 50 seconds.

Output: public/videos/meta-brain-perception-decoder.mp4, 1080x1080, 30 fps, H.264 with a silent
audio track, plus a poster frame for the page. The same file goes with the owner's LinkedIn post
(owner order 2026-12-13: a video in place of the GIF). Drawn at 2x and box-reduced; palette and
type follow the site's diagrams and the GIF standard. Every number is the manuscript's.

  python3 scripts/make-brain-decoder-video.py            # render and encode
  python3 scripts/make-brain-decoder-video.py --stills   # a few frames to /tmp for a visual check
"""
import pathlib
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

W = H = 1080
S = 2
FPS, SECONDS = 30, 50
TOTAL = FPS * SECONDS
FADE = 12
BG, INK, ACCENT, MUTED = "#faf7f2", "#2d2a26", "#6d2f2d", "#6b6259"
CARD, SOFT, LINE = "#ffffff", "#e8dcd8", "#d9d0c1"
BLUE = "#3f5d7a"
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "public" / "videos"
OUT = OUT_DIR / "meta-brain-perception-decoder.mp4"
POSTER = OUT_DIR / "meta-brain-perception-decoder-poster.jpg"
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
    return tuple(int(hx.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    ca, cb = rgb(a), rgb(b)
    return tuple(round(ca[i] + (cb[i] - ca[i]) * t) for i in range(3))


def span(n, start, length):
    t = min(1.0, max(0.0, (n - start) / length))
    return 1 - (1 - t) ** 3


def text(d, xy, line, size, t, colour=INK, bold=False, anchor="la"):
    """A line that fades in and rises 12 px; invisible until its time."""
    if t <= 0:
        return
    x, y = xy
    d.text(s(x, y + (1 - t) * 12), line, font=font(size, bold), fill=mix(BG, colour, t), anchor=anchor)


def card(d, box, t, colour=LINE, fill=CARD):
    if t <= 0:
        return
    d.rounded_rectangle(s(*box), radius=16 * S, fill=mix(BG, fill, t), outline=mix(BG, colour, t),
                        width=3 * S)


def arrow_down(d, x, y0, y1, t, colour=ACCENT):
    if t <= 0:
        return
    ye = y0 + (y1 - y0) * t
    d.line(s(x, y0, x, ye), fill=colour, width=4 * S)
    if t > 0.6:
        k = (t - 0.6) / 0.4
        d.polygon([s(x, y1), s(x - 14 * k, y1 - 16 * k), s(x + 14 * k, y1 - 16 * k)], fill=colour)


def base():
    return Image.new("RGB", (W * S, H * S), BG)


def room(k, variant, chair=False):
    """A film frame in a 462x350 design space. k = 2 draws it sharp; k = 1/6 draws the coarse
    version that is then enlarged, which is what a reconstruction looks like."""
    img = Image.new("RGB", (round(462 * k), round(350 * k)), "#ece5d8")
    d = ImageDraw.Draw(img)

    def r(box, colour, radius=0):
        d.rounded_rectangle([round(v * k) for v in box], radius=round(radius * k), fill=colour)

    def c(x, y, rad, colour):
        d.ellipse([round((x - rad) * k), round((y - rad) * k), round((x + rad) * k), round((y + rad) * k)],
                  fill=colour)

    r((0, 270, 462, 350), "#d9cdb9")             # floor
    r((300, 40, 420, 150), "#cfe0ea", 6)         # window
    r((357, 40, 363, 150), "#ece5d8")
    r((300, 93, 420, 97), "#ece5d8")
    r((120, 190, 330, 300), "#b98b86", 16)       # sofa
    r((120, 170, 330, 215), "#a9797a", 14)
    if variant == "watched":
        r((60, 60, 110, 96), SOFT, 8)            # lamp
        r((83, 96, 87, 250), MUTED)
        c(190, 150, 22, "#c9976b")
        r((165, 172, 215, 245), BLUE, 12)
        c(262, 142, 22, "#8a5a3b")
        r((238, 164, 288, 240), ACCENT, 12)
    else:
        # the reconstruction: right kind of room, details off (the two people swapped)
        c(190, 144, 22, "#8a5a3b")
        r((166, 166, 216, 240), ACCENT, 12)
        c(262, 150, 22, "#c9976b")
        r((238, 172, 288, 245), BLUE, 12)
        if chair:
            r((370, 196, 440, 290), "#7a6a55", 8)     # the paper's "hallucinated" chair
    return img


SHARP = room(S, "watched")
COARSE = room(1 / 6, "came_back").resize(SHARP.size, Image.BICUBIC)
COARSE_CHAIR = room(1 / 6, "came_back", True).resize(SHARP.size, Image.BICUBIC)
PANEL = (462, 350)
LEFT, RIGHT = (53, 200), (565, 200)
CHAIR = (929, 390, 1011, 496)


def scene_title(n):
    img = base()
    d = ImageDraw.Draw(img)
    text(d, (53, 96), "META'S BRAIN PERCEPTION DECODER: WHAT THE PAPER SAYS", 18, span(n, 0, 14), ACCENT, True)
    text(d, (53, 330), "Meta's AI rebuilt a film", 62, span(n, 12, 16), INK, True)
    text(d, (53, 412), "from brain activity.", 62, span(n, 20, 16), INK, True)
    text(d, (53, 570), "I read the paper.", 62, span(n, 66, 16), ACCENT, True)
    text(d, (53, 1012), "{{SITE_HOST}}: Essay 21", 18, span(n, 90, 14), MUTED)
    return img


def scene_compare(n):
    img = base()
    d = ImageDraw.Draw(img)
    text(d, (53, 150), "WHAT THEY WATCHED", 20, span(n, 0, 12), MUTED, True)
    text(d, (565, 150), "WHAT CAME BACK", 20, span(n, 12, 12), ACCENT, True)
    img.paste(SHARP, s(*LEFT))
    right = Image.blend(COARSE, COARSE_CHAIR, span(n, 150, 12)) if n >= 150 else COARSE
    if n >= 12:
        img.paste(right, s(*RIGHT))
    for x, y in (LEFT, RIGHT):
        d.rounded_rectangle(s(x, y, x + PANEL[0], y + PANEL[1]), radius=14 * S, outline=INK, width=3 * S)
    if n >= 160:
        t = span(n, 160, 12)
        d.rounded_rectangle(s(*CHAIR), radius=8 * S, outline=mix(MUTED, ACCENT, t), width=4 * S)
        text(d, (970, 356), "invented", 22, t, ACCENT, True, "ma")
    text(d, (53, 590), "30 seconds of brain scan in.", 36, span(n, 34, 16), INK, True)
    text(d, (53, 650), "Video, sound and dialogue come out.", 36, span(n, 74, 16), INK, True)
    text(d, (53, 740), "The gist, not the pixels.", 36, span(n, 120, 16), ACCENT, True)
    text(d, (53, 800), "Exact words get lost. Details get made up.", 26, span(n, 168, 16), MUTED)
    return img


def scene_stack(n):
    img = base()
    d = ImageDraw.Draw(img)
    text(d, (53, 120), "HOW IT WAS BUILT", 20, span(n, 0, 12), ACCENT, True)
    card(d, (53, 190, 1027, 390), span(n, 8, 14))
    text(d, (95, 222), "BASE MODEL, SHARED", 20, span(n, 14, 14), ACCENT, True)
    text(d, (95, 262), "113,000 hours", 56, span(n, 20, 16), INK, True)
    text(d, (95, 342), "526 studies, more than 35,000 people, five kinds of scanner", 22, span(n, 30, 14), MUTED)
    arrow_down(d, 540, 400, 470, span(n, 60, 16))
    text(d, (570, 420), "fine-tuned on", 20, span(n, 66, 12), MUTED)
    card(d, (53, 480, 1027, 680), span(n, 72, 14), colour=ACCENT)
    text(d, (95, 512), "THE DECODER, ONE PER PERSON", 20, span(n, 78, 14), ACCENT, True)
    text(d, (95, 552), "4 people, 262.5 hours", 56, span(n, 84, 16), INK, True)
    text(d, (95, 632), "65.6 hours each, on average, inside the scanner", 22, span(n, 94, 14), MUTED)
    text(d, (53, 740), "Everyone can download the first number.", 36, span(n, 150, 16), INK, True)
    text(d, (53, 800), "Nobody can download the second.", 36, span(n, 186, 16), ACCENT, True)
    return img


def scene_score(n):
    img = base()
    d = ImageDraw.Draw(img)
    text(d, (53, 120), "THE HEADLINE NUMBER", 20, span(n, 0, 12), ACCENT, True)
    text(d, (53, 190), "16 of 17", 104, span(n, 8, 16), INK, True)
    text(d, (53, 330), "measures", 34, span(n, 22, 14), MUTED, True)
    text(d, (560, 215), "against 8 existing", 34, span(n, 34, 14), INK, True)
    text(d, (560, 265), "brain decoders", 34, span(n, 40, 14), INK, True)
    text(d, (560, 330), "on familiar content", 26, span(n, 52, 14), MUTED)
    t = span(n, 100, 16)
    d.line(s(53, 425, 53 + 974 * t, 425), fill=LINE, width=3 * S)
    text(d, (53, 470), "On films it had never seen,", 36, span(n, 122, 16), INK, True)
    text(d, (53, 528), "it led on all 17.", 36, span(n, 134, 16), INK, True)
    text(d, (53, 620), "Every method scored lower there.", 36, span(n, 176, 16), ACCENT, True)
    text(d, (53, 678), "This one included.", 36, span(n, 190, 16), ACCENT, True)
    text(d, (53, 790), "And the measures score the gist.", 26, span(n, 226, 16), MUTED)
    return img


def scene_walls(n):
    img = base()
    d = ImageDraw.Draw(img)
    text(d, (53, 120), "WHAT KEEPS IT FROM READING MINDS", 20, span(n, 0, 12), ACCENT, True)
    rows = ("Watched films, with consent. Not thoughts.",
            "Hours in a multi-ton scanner.",
            "One person's decoder fits another poorly.")
    for i, line in enumerate(rows):
        y = 190 + i * 155
        t = span(n, 16 + i * 40, 14)
        card(d, (53, y, 1027, y + 120), t)
        if t > 0:
            d.ellipse(s(85, y + 30, 145, y + 90), fill=mix(BG, ACCENT, t))
            d.text(s(115, y + 60), str(i + 1), font=font(32, True), fill=mix(ACCENT, BG, t), anchor="mm")
        text(d, (175, y + 42), line, 32, span(n, 22 + i * 40, 14), INK, True)
    text(d, (53, 690), "It's a four-person lab result.", 32, span(n, 170, 16), INK, True)
    text(d, (53, 750), "No patient has been tested.", 32, span(n, 190, 16), ACCENT, True)
    return img


def scene_takeaway(n):
    img = base()
    d = ImageDraw.Draw(img)
    text(d, (53, 300), "The base model is shared.", 58, span(n, 14, 16), INK, True)
    text(d, (53, 392), "The scanner hours are not.", 58, span(n, 54, 16), ACCENT, True)
    text(d, (53, 540), "In your company, that's the data only you have.", 28, span(n, 120, 16), MUTED)
    text(d, (53, 960), "Source: Brain Perception Decoder manuscript, Meta FAIR, 2026", 16, span(n, 130, 14), MUTED)
    text(d, (53, 1012), "{{SITE_HOST}}: Essay 21", 18, span(n, 10, 14), MUTED)
    return img


SCENES = ((scene_title, 135), (scene_compare, 255), (scene_stack, 270), (scene_score, 270),
          (scene_walls, 300), (scene_takeaway, 270))
assert sum(length for _, length in SCENES) == TOTAL


def frame(n):
    index, local = 0, n
    while local >= SCENES[index][1]:
        local -= SCENES[index][1]
        index += 1
    img = SCENES[index][0](local)
    if index > 0 and local < FADE:
        previous = SCENES[index - 1][0](SCENES[index - 1][1] - 1)
        img = Image.blend(previous, img, local / FADE)
    img = img.reduce(S)
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 6, round(W * (n + 1) / TOTAL), H], fill=ACCENT)
    return img


def render():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100", "-shortest",
        "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", "-c:a", "aac", "-b:a", "64k", str(OUT),
    ]
    encoder = subprocess.Popen(command, stdin=subprocess.PIPE)
    for n in range(TOTAL):
        encoder.stdin.write(frame(n).tobytes())
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise SystemExit("ffmpeg failed")
    frame(SCENES[0][1] - 1).save(POSTER, quality=88)
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB) and {POSTER.name}")


def stills():
    out = pathlib.Path("/tmp/brain-video")
    out.mkdir(parents=True, exist_ok=True)
    for second in (4, 11, 20, 29, 40, 49):
        frame(second * FPS - 1).save(out / f"still-{second:02d}.png")
    print("wrote", out)


if __name__ == "__main__":
    stills() if "--stills" in sys.argv else render()
