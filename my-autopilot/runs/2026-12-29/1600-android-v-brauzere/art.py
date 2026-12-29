import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
def shot(n, x, y, w): return f'<img class="a" src="file://{PH}/src-{n}.png" style="left:{x}px;top:{y}px;width:{w}px;clip-path:inset({w*.012:.0f}px {w*.012:.0f}px {w*.016:.0f}px round {w*.05:.0f}px)">'
def apk(x, y, s=1, r=-6):
    return f'<div class="a h" style="left:{x}px;top:{y}px;width:230px;height:280px;background:#ffd84d;color:#111;border-radius:30px 80px 30px 30px;transform:rotate({r}deg) scale({s});box-shadow:0 24px 40px rgba(0,0,0,.5)"><div style="padding:96px 0 0;text-align:center;font-size:72px">APK</div><div style="text-align:center;font:600 28px Inter">приложение</div></div>'
drag = "M20 90 C100 10 190 10 270 80 M210 78 L272 82 L280 20"
P["cover"] = browser(60, 265, 960, 760, shot("apps", 480, 76, 400), "#cfe9da") + apk(130, 400, 1.15) + arrow(360, 330, 300, 110, drag, "#ff5a2c", 18)
P["home"] = browser(130, 260, 820, 760, shot("home", 225, 80, 370), "#cfe9da")
P["apk"] = apk(110, 390, 1.1) + shot("home", 600, 260, 370) + arrow(370, 330, 300, 110, drag, "#ff5a2c", 18)
steps = ("Открыть настройки", "Найти раздел «Экран»", "Вернуться наверх")
P["ai"] = shot("ai", 90, 260, 380) + card(510, 290, 480, 390, "", '<div class="h" style="padding:34px 36px 0;font-size:40px">Шаги нейросети</div>' + "".join(box(36, 112 + i * 84, 408, 66, "background:#e8f5ed;border-radius:18px;font:600 31px/66px Inter;padding-left:22px", t) for i, t in enumerate(steps)))
P["tg"] = tg("Вайбкодишь приложения?", "ПРОВЕРИТЬ", "не на чем?", "Открой Android прямо в браузере, без телефона",
    apk(70, 26, .9) + txt(330, 110, "куда его<br>ставить?", 44, "#b9c0bc"), "сейчас: просто файл",
    box(24, 24, 508, 420, "background:#cfe9da;border-radius:24px;overflow:hidden", box(0, 0, 508, 36, "background:#d5d9d7") + shot("apps", 255, 48, 230)) + txt(56, 120, "запустил<br>и тапаешь", 42, "#111"), "после: Android во вкладке", 76)
shoot(__file__, P)
