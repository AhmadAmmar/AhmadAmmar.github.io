"""Pass 2 check: one contact sheet of named figures, to review a whole chapter at a glance before writing.
    python contact.py out.png ch00_tour ch00_options ...      (or a prefix ending in *: ch05_*)"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

FIGS = Path(__file__).resolve().parent.parent / "figs"
out, names = sys.argv[1], sys.argv[2:]
files = []
for n in names:
    files += sorted(FIGS.glob(n + ".png")) if "*" in n else [FIGS / f"{n}.png"]
W, cols = 620, 3
thumbs = []
for f in files:
    im = Image.open(f).convert("RGB"); im = im.resize((W, int(im.height * W / im.width)))
    d = ImageDraw.Draw(im); d.rectangle((0, 0, W, 22), fill="black"); d.text((6, 5), f.stem, fill="white"); thumbs.append(im)
rows = [thumbs[i:i + cols] for i in range(0, len(thumbs), cols)]
H = sum(max(t.height for t in r) + 8 for r in rows)
sheet = Image.new("RGB", (cols * (W + 8), H), "white"); y = 0
for r in rows:
    for k, t in enumerate(r):
        sheet.paste(t, (k * (W + 8), y))
    y += max(t.height for t in r) + 8
sheet.save(out); print(out, len(thumbs))
