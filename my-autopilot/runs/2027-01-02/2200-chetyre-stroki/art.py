"""Настоящий файл в редакторе и настоящий терминал. График нарисован по замеру из источника."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
bg = box(0, 0, 1080, 1240, "background:#060606")
def im(n, x, y, w, extra=""): return f'<img class="a" src="file://{PH}/{n}.png" style="left:{x}px;top:{y}px;width:{w}px;border-radius:22px;box-shadow:0 24px 60px rgba(61,220,132,.22);border:2px solid #333;{extra}">'
P["cover"] = bg + box(0, 190, 1080, 770, "overflow:hidden", im("v2", -150, -70, 1230, "transform:rotate(-4deg)")) + box(0, 190, 1080, 130, "background:linear-gradient(#060606,rgba(6,6,6,0))") + box(0, 840, 1080, 125, "background:linear-gradient(rgba(6,6,6,0),#060606)")
bars = [("4 строки в файле", 17, "#3ddc84"), ("Инструмент 1", 9.5, "#5a625e"), ("Инструмент 2", 8.5, "#5a625e"), ("Инструмент 3", 6.5, "#5a625e"), ("Инструмент 4", 6, "#5a625e"), ("Инструмент 5", 4, "#5a625e"), ("Инструмент 6", 4, "#5a625e")]
g = txt(70, 240, "Насколько дешевле стала работа", 40)
for i, (l, v, c) in enumerate(bars):
    y = 312 + i * 76
    g += txt(70, y + 4, l, 34, "#FDFDFD" if i == 0 else "#b9c0bc") + box(400, y, v * 25, 50, f"background:{c};border-radius:12px") + txt(400 + v * 25 + 16, y + 2, str(v).replace(".", ",") + "%", 38)
P["bars"] = bg + g
P["lines"] = bg + box(70, 235, 860, 600, "overflow:hidden;border-radius:22px;border:2px solid #333", '<img class="a" src="file://%s/v2.png" style="left:-110px;top:-85px;width:1060px">' % PH)
P["term"] = bg + box(50, 320, 960, 342, "background:#1e1e1e;border-radius:24px;overflow:hidden;border:2px solid #333", f'<img class="a" src="file://{PH}/term.png" style="left:24px;top:24px;width:970px">')
shoot(__file__, P)
