"""Assemble the ontology diagram GIF from the rendered base frame.

The walking dot is redrawn per frame along the verified-edge track
(SVG cx 260 -> 840 at the track's screen coordinates), so the loop is
smooth and the file stays small. Also exports a static PNG.

Outputs: ~/Downloads/ontology-diagram.gif and ~/Downloads/ontology-diagram.png
"""

from pathlib import Path
from PIL import Image

ART = Path("{{HOME}}/.zcode/cli/artifacts/sess_e3b07107-9df3-4a1b-b470-9fcf3cac0b01")
BASE = ART / "call_601ca659d1d64db49d4c29f9-tool-result-45d8ad81-d1dc-42f9-b872-309022b24e3b.png"
OUT_GIF = Path.home() / "Downloads" / "ontology-diagram.gif"
OUT_PNG = Path.home() / "Downloads" / "ontology-diagram.png"

ACCENT = (109, 47, 45)
# track endpoints in screenshot pixel space (measured via getBoundingClientRect)
X_START, X_END, Y_TRACK, DOT_R = 323.6, 956.4, 594.5, 11.0
FRAMES = 30
FRAME_MS = 100  # 3s loop

base = Image.open(BASE).convert("RGB")
w, h = base.size

# crop away the black side bars: find leftmost/rightmost columns that are not near-black
import numpy as np
arr = np.asarray(base)
col_min = arr.min(axis=(0, 2))  # min RGB per column
non_black = [x for x in range(w) if col_min[x] > 12]
left, right = max(min(non_black) - 2, 0), min(max(non_black) + 3, w)
# vertical: keep everything (top bar is dark but content below)
row_max = arr.max(axis=(1, 2))
rows = [y for y in range(h) if row_max[y] > 12]
top, bottom = max(min(rows) - 2, 0), min(max(rows) + 3, h)

cropped = base.crop((left, top, right, bottom))
cw, ch = cropped.size
ox, oy = left, top  # offset of crop inside the original screenshot

frames = []
for i in range(FRAMES):
    t = i / FRAMES
    x = X_START + t * (X_END - X_START) - ox
    y = Y_TRACK - oy
    frame = cropped.copy()
    # dot: filled accent circle with a thin paper ring so it pops on the line
    from PIL import ImageDraw
    d = ImageDraw.Draw(frame)
    d.ellipse([x - DOT_R - 2, y - DOT_R - 2, x + DOT_R + 2, y + DOT_R + 2], fill=(246, 243, 236))
    d.ellipse([x - DOT_R, y - DOT_R, x + DOT_R, y + DOT_R], fill=ACCENT)
    frames.append(frame)

frames[0].save(
    OUT_GIF,
    save_all=True,
    append_images=frames[1:],
    duration=FRAME_MS,
    loop=0,
    optimize=True,
)
cropped.save(OUT_PNG, optimize=True)
print(f"gif: {OUT_GIF} ({OUT_GIF.stat().st_size/1024:.0f} KB, {FRAMES} frames, {cw}x{ch})")
print(f"png: {OUT_PNG} ({OUT_PNG.stat().st_size/1024:.0f} KB)")
