import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
from PIL import Image
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
for n in ("marble-run-1", "robot-lamp-1", "clock-tower-1", "lantern-day-1", "cactus-1", "stepwell-1"): Image.open(PH/f"{n}.webp").save(PH/f"{n}.png")
def it(n, x, y, w): return f'<img class="a" src="file://{PH}/{n}.png" style="left:{x}px;top:{y}px;width:{w}px;filter:drop-shadow(0 26px 26px rgba(60,45,25,.3))">'
def bg(c="#EFEAE2"): return box(0, 0, 1080, 1240, f"background:{c}") + shade(0, 260, .85)
P["cover"] = box(0, 0, 1080, 1240, "background:#060606;overflow:hidden", f'<img class="a" src="file://{PH}/f_dragon_4.8.png" style="left:-300px;top:95px;width:1760px">') + box(0, 95, 1080, 240, "background:linear-gradient(#060606,rgba(6,6,6,0))")
P["ask"] = bg() + it("marble-run-1", 545, 230, 430) + msg(70, 300, "Горка для шариков<br>на мой стол: спираль<br>вокруг маленькой<br>башни", size=40) + arrow(330, 545, 260, 120, "M10 10 C 40 90 130 100 236 74 M204 40 L 238 74 L 200 106", "#016030", 12)
P["apart"] = box(0, 0, 1080, 1240, "background:#ECE8E1;overflow:hidden", f'<img class="a" src="file://{PH}/f_apart.png" style="left:-1010px;top:75px;width:2000px">') + shade(0, 260, .85)
P["print"] = bg() + it("robot-lamp-1", 10, 230, 370) + it("lantern-day-1", 350, 225, 390) + it("clock-tower-1", 715, 225, 360)
shoot(__file__, P)
