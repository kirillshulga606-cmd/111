"""Волны настоящие: песня Let It In (Josh Woodward, CC BY 4.0), 24 секунды, прогнана через stem-fission v1-Small 01.01.2027."""
import sys, pathlib, json; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}; W = json.load(open(PH/"peaks.json"))
G, O, Y, B = "#3ddc84", "#ff7a3c", "#ffd84d", "#5aa9ff"
def wave(k, x, y, w, h, c):
    v = W[k]; s = w/len(v)
    return f'<svg class="a" style="left:{x}px;top:{y}px" width="{w}" height="{h}">' + "".join(f'<rect x="{i*s:.1f}" y="{(h-max(6,p*h))/2:.1f}" width="{s*.62:.1f}" height="{max(6,p*h):.1f}" rx="{s*.3:.1f}" fill="{c}"/>' for i, p in enumerate(v)) + "</svg>"
bg = box(0, 0, 1080, 1240, "background:radial-gradient(circle at 50% 36%,#14211a,#060606 72%)")
def row(k, lab, y, c, h=92): return chip(70, y+h/2-30, lab, bg=c, c="#0a0a0a", size=32) + wave(k, 320, y, 690, h, c)
P["cover"] = bg + txt(70, 222, "Была песня", 36, "#b9c0bc") + wave("mix", 70, 262, 940, 110, "#fff") + row("vocals", "Голос", 400, G, 84) + row("drums", "Барабаны", 484, O, 68) + row("bass", "Бас", 556, Y, 62) + row("other", "Остальное", 622, B, 68)
P["two"] = bg + chip(70, 232, "Только голос", bg=G, c="#0a0a0a", size=38) + wave("vocals", 70, 306, 940, 140, G) + chip(70, 470, "Только музыка", bg="#fff", c="#0a0a0a", size=38) + wave("inst", 70, 544, 940, 140, "#fff")
def pic(x, y, w, h, iw, ix, iy): return box(x, y, w, h, "border-radius:26px;overflow:hidden;background:#fff;box-shadow:0 30px 60px rgba(0,0,0,.7)", f'<img class="a" src="file://{PH}/page.png" style="left:{ix}px;top:{iy}px;width:{iw}px">')
k = 1.75
def num(n, y): return txt(80, y, n, 84, G)
P["steps"] = bg + num("1", 268) + pic(190, 228, 602, 176, 1000*k, -148*k, -189*k) + num("2", 458) + pic(190, 434, 602, 147, 1000*k, -508*k, -189*k) + num("3", 582) + pic(190, 597, 602, 80, 1000*k, -508*k, -589*k)
P["karaoke"] = bg + wave("inst", 70, 262, 940, 300, "#fff") + chip(70, 590, "Голос убран, музыка осталась", bg=G, c="#0a0a0a", size=38)
shoot(__file__, P)
