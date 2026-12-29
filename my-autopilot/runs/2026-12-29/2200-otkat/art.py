import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
P = {}
def site(ok, w=820, k=1):
    s = lambda v: int(v * k)
    r = (lambda a: 0) if ok else (lambda a: a)
    def b(x, y, ww, h, bg, a=0, t="", dx=0, dy=0, c="#fff", f=34):
        return box(s(x + (0 if ok else dx)), s(y + (0 if ok else dy)), s(ww), s(h), f"background:{bg};color:{c};border-radius:{s(18)}px;transform:rotate({r(a)}deg);text-align:center;font:800 {s(f)}px/{s(h)}px Inter Display", t)
    return (b(30, 80, 760, 70, "#111", 5, "Магазин кроссовок", 60, 0) + b(30, 176, 240, 190, "#ff5a2c", -14, "", -60, 40) + b(290, 176, 240, 190, "#1d4ed8", 19, "", 40, 70) + b(550, 176, 240, 190, "#ffd84d", -9, "", 90, 10)
        + b(30, 390, 380, 80, "#016030", 11, "Купить" if ok else "undefined", 120, 20) + ("" if ok else b(330, 380, 300, 70, "#d8360c", -5, "Ошибка", 20, -40)))
def undo(x, y, k, bg="#016030"):
    return f'<div class="a" style="left:{x}px;top:{y}px;width:{k}px;height:{k}px;border-radius:50%;background:{bg};box-shadow:0 20px 40px rgba(0,0,0,.5)"><svg width="{k}" height="{k}" viewBox="0 0 200 200"><path d="M62 84 H122 A34 34 0 0 1 122 152 H84 M88 54 L58 84 L88 114" fill="none" stroke="#fff" stroke-width="17" stroke-linecap="round" stroke-linejoin="round"/></svg></div>'
P["cover"] = browser(90, 265, 860, 560, box(20, 0, 820, 560, "", site(False)), "#f1f1ee", "transform:rotate(-2deg);") + undo(770, 590, 220)
def row(y, t, q, st, bg, bad=False):
    return card(110, y, 860, 112, f"border-left:20px solid {bg};border-radius:26px;", f'<div style="position:absolute;left:32px;top:34px;font:600 32px Inter;color:#777">{t}</div><div style="position:absolute;left:150px;top:30px;font:700 38px Inter">{q}</div><div class="h" style="position:absolute;right:26px;top:24px;background:{bg};color:#fff;border-radius:18px;padding:10px 22px;font-size:34px">{st}</div>')
P["saves"] = txt(110, 262, "Копия делается сама перед каждым запросом", 38, "#b9c0bc") + row(330, "14:02", "Сделай меню", "работает", "#016030") + row(464, "14:10", "Добавь корзину", "работает", "#016030") + row(598, "14:25", "Поменяй цвета", "сломалось", "#d8360c")
def key(x, y, d=330):
    return box(x, y, d, d, "background:#cfd3d1;border-radius:56px;box-shadow:0 26px 0 #8d9490,0 60px 60px rgba(0,0,0,.6)", box(22, 14, d - 44, d - 50, "background:#fff;border-radius:44px;color:#111;font:800 104px/%dpx 'Inter Display';text-align:center" % (d - 50), "Esc"))
P["esc"] = key(150, 300) + key(570, 300)
def opt(y, t, sub, on=False):
    return box(90, y, 880, 128, f"background:{'#016030' if on else '#1b1f1d'};border-radius:28px;" + ("box-shadow:0 0 0 5px #3ddc84" if on else ""), f'<div class="h" style="padding:18px 40px 2px;font-size:44px">{t}</div><div style="padding-left:40px;font:500 30px Inter;opacity:.8">{sub}</div>')
P["menu"] = opt(280, "Вернуть код и чат", "Restore code and conversation") + opt(428, "Вернуть только код", "Restore code", True) + opt(576, "Вернуть только чат", "Restore conversation")
P["tg"] = tg("Вайбкодишь проекты?", "НЕЙРОСЕТЬ ВСЁ", "сломала?", "Отмотай её правки назад, как сохранение в игре",
    box(18, 14, 520, 420, "background:#f1f1ee;border-radius:22px;overflow:hidden", box(0, -34, 520, 400, "", site(False, k=.63))), "сейчас: всё поехало",
    box(18, 14, 520, 420, "background:#f1f1ee;border-radius:22px;overflow:hidden", box(0, -34, 520, 400, "", site(True, k=.63))), "после: снова работает")
shoot(__file__, P)
