import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
def pic(n, x, y, w, h, iw, ix=0, iy=0, r=26): return box(x, y, w, h, f"border-radius:{r}px;overflow:hidden;box-shadow:0 30px 60px rgba(0,0,0,.7);border:3px solid #3a4652", f'<img class="a" src="file://{PH}/{n}.png" style="left:{ix}px;top:{iy}px;width:{iw}px">')
G = box(0, 0, 1080, 1240, "background:radial-gradient(circle at 50% 38%,#3f8fb5,#060606 75%)")
def phone(x, y, w): k = w/298; return pic("s_ph1", x, y, w, int(500*k), 320*k, -11*k, -96*k, int(30*k)).replace("3px solid #3a4652", "9px solid #dfe6ea")
P["cover"] = G + pic("s_mac", 30, 240, 800, 390, 860, 0, -84) + phone(640, 215, 370)
P["phone"] = G + phone(320, 215, 440)
P["qr"] = G + box(90, 270, 900, 480, "border-radius:34px;overflow:hidden;box-shadow:0 30px 60px rgba(0,0,0,.7)", f'<img class="a" src="file://{PH}/s_mac.png" style="left:-1198px;top:-1000px;width:3078px">')
P["os"] = G + pic("s_win", 40, 225, 1000, 465, 1000, 0, -97)
shoot(__file__, P)
