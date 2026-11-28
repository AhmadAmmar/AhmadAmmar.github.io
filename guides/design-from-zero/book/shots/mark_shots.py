# Draws numbered red markers (house style of research_helpers.browser_tutor) on shots/raw/*.png -> figs/*.png,
# and writes a contact sheet to shots/contact.png for checking.
import json, os, sys, time
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
RAW, FIGS = os.path.join(HERE, "raw"), os.path.normpath(os.path.join(HERE, "..", "figs"))
import glob
marks = {}
for f in sorted(glob.glob(os.path.join(RAW, "marks_*.json"))):
    marks.update(json.load(open(f)))
done = []
for name, m in marks.items():
    if name.startswith("_"):
        continue
    if "error" in m:
        print("missing", name, m["error"]); continue
    im = Image.open(os.path.join(RAW, name + ".png")).convert("RGB")
    if "inner" in m:  # window frame from PrintWindow, contents from Blender's own screenshot
        im.paste(Image.open(os.path.join(RAW, name + "_inner.png")).convert("RGB"), tuple(m["inner"]))
    k = im.width / m["size"][0]
    d = ImageDraw.Draw(im); f = ImageFont.truetype("arialbd.ttf", int(17 * k))
    for n, (x0, y0, x1, y1) in enumerate(m["boxes"], 1):
        x0, y0, x1, y1 = [v * k for v in (x0, y0, x1, y1)]
        x0, y0 = max(x0, 3), max(y0, 3); x1, y1 = min(x1, im.width - 3), min(y1, im.height - 3)
        d.rounded_rectangle((x0, y0, x1, y1), radius=8, outline="#e8202a", width=int(3 * k))
        r = 13 * k; cx, cy = min(max(x1 - 16 * k, r + 2), im.width - r - 2), min(max(y0 + 16 * k, r + 2), im.height - r - 2)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill="#e8202a")
        d.text((cx, cy), str(n), fill="white", font=f, anchor="mm")
    for _ in range(20):  # the file can be briefly locked by a scanner
        try:
            im.save(os.path.join(FIGS, name + ".png")); break
        except OSError:
            time.sleep(0.5)
    if name.startswith(sys.argv[1] if len(sys.argv) > 1 else ""):
        done.append(im)
w = 480; h = int(done[0].height * w / done[0].width)
sheet = Image.new("RGB", (w * 4, h * ((len(done) + 3) // 4)), "white")
for i, im in enumerate(done):
    sheet.paste(im.resize((w, h)), ((i % 4) * w, (i // 4) * h))
sheet.save(os.path.join(HERE, "contact.png"))
