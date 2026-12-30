import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
from PIL import Image
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
for n in ("tracewell", "rimshot", "late-rally", "haus-august"):
    for s in ("", "-phone"): Image.open(PH/f"{n}{s}.webp").convert("RGB").save(PH/f"{n}{s}.png")
def shot(n, x, y, w, ratio, r=26): return box(x, y, w, int(w*ratio), f"border-radius:{r}px;overflow:hidden;box-shadow:0 24px 50px rgba(0,0,0,.65);border:3px solid #333", f'<img class="a" src="file://{PH}/{n}.png" style="left:0;top:0;width:{w}px">')
def work(n): return shot(n, 40, 262, 920, .625) + shot(n+"-phone", 770, 420, 230, 2.164, 32)
P["cover"] = shot("late-rally", 40, 255, 640, .625) + shot("rimshot", 390, 425, 640, .625) + shot("haus-august", 70, 600, 560, .625)
P["drum"], P["rally"], P["haus"] = work("rimshot"), work("late-rally"), work("haus-august")
shoot(__file__, P)
