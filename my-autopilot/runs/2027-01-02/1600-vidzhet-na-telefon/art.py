"""Настоящие виджеты из статьи авторов. Нарисована только карточка с запросом."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
S = {"meeting.png": (3840, 595, 335, 2650, 1245, 210), "launch.png": (3840, 595, 335, 2650, 1245, 210), "score.png": (3840, 1297, 335, 1246, 1245, 210), "orders.png": (1200, 188, 108, 824, 918, 62)}
def wid(n, x, y, w, r=0):
    """Виджет без фона вокруг: вырезан по своей рамке."""
    iw, ix, iy, ww, hh, rad = S[n]; k = w / ww
    return box(x, y, w, hh * k, f"overflow:hidden;border-radius:{rad*k}px;transform:rotate({r}deg);box-shadow:0 24px 50px rgba(0,0,0,.6)", f'<img class="a" src="file://{PH}/{n}" style="left:{-ix*k}px;top:{-iy*k}px;width:{iw*k}px">')
def top(y=100, h=170): return box(0, y, 1080, h, "background:linear-gradient(#060606,rgba(6,6,6,0))")
bg = box(0, 0, 1080, 1240, "background:#060606")
P["cover"] = bg + wid("launch.png", 60, 235, 620, -4) + wid("score.png", 690, 250, 310, 6) + wid("meeting.png", 350, 590, 610, 3) + wid("orders.png", 50, 560, 270, -3)
P["wall"] = bg + box(0, 190, 1080, 760, "overflow:hidden", f'<img class="a" src="file://{PH}/src-wall.jpg" style="left:-170px;top:-60px;width:1351px">') + top(190, 110) + box(0, 850, 1080, 100, "background:linear-gradient(rgba(6,6,6,0),#060606)")
P["ask"] = bg + card(70, 240, 800, 0, "padding:34px 40px;border-radius:30px", '<div style="font:700 32px/1.2 Inter;color:#016030;margin-bottom:12px">Твой запрос</div><div style="font:600 44px/1.3 Inter">Сделай виджет на главный экран: ретро-табло, где я считаю победы и поражения.</div>') + wid("score.png", 315, 535, 310)
P["phone"] = bg + box(52, 222, 866, 740, "overflow:hidden;border-radius:135px 135px 0 0", f'<img class="a" src="file://{PH}/src-phone.jpg" style="left:-1202px;top:-77px;width:2250px">') + box(0, 850, 1080, 112, "background:linear-gradient(rgba(6,6,6,0),#060606)")
shoot(__file__, P)
