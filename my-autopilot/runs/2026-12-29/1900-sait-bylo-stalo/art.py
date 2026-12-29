import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
P = {}
def cup(x, y, d):
    return box(x, y, d, d, "background:#fff4e2;border-radius:50%;box-shadow:0 30px 50px rgba(60,10,0,.35)", box(int(d*.09), int(d*.09), int(d*.82), int(d*.82), "border-radius:50%;background:radial-gradient(circle at 42% 38%,#a9632f 0,#6d3516 52%,#3d1a08 100%)")
        + box(int(d*.32), int(d*.3), int(d*.36), int(d*.36), "background:#f3d3a4;border-radius:50% 50% 50% 0;transform:rotate(-45deg)"))
# обычный нейрослоп: фиолетовый градиент, всё по центру, карточки
def old(x, y, w, h, k=1, dy=0):
    s = lambda v: int(v * k)
    cards = "".join(box(s(40 + i * 162), s(400), s(146), s(170), f"background:rgba(255,255,255,.9);border-radius:{s(20)}px;color:#333;text-align:center", f'<div style="width:{s(44)}px;height:{s(44)}px;border-radius:{s(12)}px;background:#8b5cf6;margin:{s(24)}px auto {s(14)}px"></div><div style="font:700 {s(20)}px Inter">{t}</div>') for i, t in enumerate(("Качество", "Уют", "Сервис")))
    return box(x, y, w, h, "background:linear-gradient(135deg,#7c3aed,#6d7cf5 60%,#60a5fa);overflow:hidden", box(0, dy, w, h, "", f'<div class="a" style="left:0;width:{s(550)}px;top:{s(110)}px;text-align:center;font:700 {s(46)}px/1.2 Inter">Добро пожаловать<br>в нашу кофейню</div><div class="a" style="left:0;width:{s(550)}px;top:{s(238)}px;text-align:center;font:500 {s(22)}px Inter;opacity:.85">Лучший кофе для вас</div>' + box(s(120), s(300), s(150), s(52), "background:#fff;color:#6d28d9;border-radius:99px;text-align:center;font:700 %dpx/%dpx Inter" % (s(20), s(52)), "Меню") + box(s(285), s(300), s(150), s(52), "border:2px solid #fff;border-radius:99px;text-align:center;font:700 %dpx/%dpx Inter" % (s(20), s(48)), "Контакты") + cards))
def new(x, y, w, h, k=1, dy=0):
    s = lambda v: int(v * k)
    return box(x, y, w, h, "background:#ff5a2c;overflow:hidden;color:#2a0d02", box(0, dy, w, h, "", cup(s(270), s(330), s(400)) + f'<div class="a h" style="left:{s(34)}px;top:{s(90)}px;font-size:{s(116)}px;line-height:.92;letter-spacing:-.04em">кофе<br>после<br>заката</div><div class="a" style="left:{s(38)}px;top:{s(470)}px;font:700 {s(24)}px/1.3 Inter">открыто<br>до 00:00</div>'))
P["cover"] = old(0, 140, 540, 1000, dy=80) + new(540, 140, 540, 1000, dy=80) + chip(188, 238, "было", "#111", size=46, r=-4) + chip(840, 238, "стало", "#016030", size=46, r=4)
def win(inner): return box(210, 385, 660, 700, "border-radius:28px;overflow:hidden;box-shadow:0 30px 50px rgba(0,0,0,.5)", inner)
P["old"] = msg(150, 265, "Сделай красивый сайт для кофейни", True, 40) + win(old(0, -60, 660, 760, 1.2))
P["new"] = msg(330, 265, "Вот скрин, сделай в таком духе", True, 40) + box(150, 255, 150, 104, "background:#ffd84d;border-radius:18px;border:6px solid #fff;overflow:hidden;color:#111", '<div class="h" style="font-size:48px;line-height:.85;padding:10px">Аа<br>Бб</div>') + win(new(0, -60, 660, 760, 1.2))
P["prompt"] = card(70, 300, 900, 480, "padding:70px 54px 40px;font:700 46px/1.36 Inter", "Посмотри на скрин. Возьми отсюда крупный шрифт, контраст и воздух. Логотип, тексты и картинки не копируй. Сделай в таком духе сайт для моей кофейни.") + chip(110, 268, "промпт", size=38)
shoot(__file__, P)
