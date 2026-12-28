"""Картинки №008: нарисованы кодом, переписки с ботом это примеры."""
import json, pathlib, subprocess
src = (pathlib.Path(__file__).parents[2] / "2026-12-27/2200-animacii/art.py").read_text(encoding="utf-8")
exec(src[:src.index("P = {}")])
P = {}
def card(x, y, w, h, extra="", inner=""):
    return box(x, y, w, h, "background:#fff;border-radius:34px;box-shadow:0 30px 44px rgba(0,0,0,.35);color:#111;" + extra, inner)
def msg(x, y, w, t, me=False, size=30):
    return box(x, y, w, 0, "height:auto;white-space:nowrap;padding:18px 24px;border-radius:26px;font:600 %dpx/1.3 Inter;%s;box-shadow:0 14px 26px rgba(0,0,0,.28)" % (size, "background:#c9f2d6;color:#111" if me else "background:#fff;color:#111"), t)
def top(name, w=360):
    return box(0, 60, w, 96, "background:rgba(0,0,0,.28)", box(24, 20, 56, 56, "background:#fff;border-radius:50%", box(15, 20, 8, 14, "background:#111;border-radius:4px") + box(33, 20, 8, 14, "background:#111;border-radius:4px")) + f'<div class="a h" style="left:96px;top:14px;font-size:30px">{name}</div><div class="a" style="left:96px;top:52px;font:500 22px Inter;opacity:.85">бот</div>')
def panel(x, bg, inner):
    return box(x, 180, 360, 880, f"background:{bg};overflow:hidden", inner)
P["cover"] = (panel(0, "#ff5a2c", top("Напоминалка") + msg(70, 180, 266, "Напомни в 9<br>про врача", True) + msg(24, 310, 280, "Готово!") + msg(24, 404, 300, "9:00<br>Пора к врачу"))
    + panel(360, "#016030", top("Запись") + msg(70, 180, 266, "Хочу<br>на стрижку", True) + msg(24, 310, 290, "Есть время:") + "".join(box(24 + (i % 2) * 154, 404 + (i // 2) * 92, 142, 78, "background:rgba(255,255,255,.22);border-radius:20px;text-align:center;font:700 32px/78px Inter", t) for i, t in enumerate(("12:00", "14:30", "16:00", "18:30"))))
    + panel(720, "#1d4ed8", top("Заказы") + msg(70, 180, 266, "Две пиццы<br>на вечер", True) + msg(24, 310, 300, "Заказ принят<br>Едет к тебе") + box(24, 446, 300, 84, "background:#ffd84d;color:#111;border-radius:22px;text-align:center;font:700 32px/84px Inter", "Оплатить")))
def laptop(x, y, w, screen, inner):
    h = int(w * .62)
    return box(x, y, w, h, f"background:{screen};border:14px solid #3a403d;border-radius:26px 26px 0 0;overflow:hidden", inner) + box(x - 50, y + h, w + 100, 30, "background:#59615d;border-radius:0 0 26px 26px")
def phone(x, y, w, h, inner):
    return box(x, y, w, h, "background:#0f3d27;border:12px solid #e9ebea;border-radius:52px;overflow:hidden", inner)
P["cloud"] = (laptop(110, 420, 430, "#0b0d0c", '<div class="h" style="text-align:center;padding-top:92px;font-size:44px;color:#737b77">выключен</div>')
    + phone(660, 270, 330, 560, '<div class="h" style="text-align:center;padding-top:28px;font-size:52px">03:14</div>' + msg(60, 130, 226, "Ты тут?", True, 32) + msg(20, 236, 262, "Да, на месте", False, 32) + msg(20, 336, 262, "Чем помочь?", False, 32)))
P["words"] = (card(100, 300, 880, 330, "", '<div style="padding:44px 50px;font:700 48px/1.4 Inter">Сделай бота для списка дел. Пишу задачу, он запоминает. На /list показывает всё.</div>')
    + box(520, 650, 40, 60, "", '<svg width="40" height="60" viewBox="0 0 40 60"><path d="M20 4 V50 M5 36 L20 52 L35 36" fill="none" stroke="#3ddc84" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    + box(190, 730, 700, 360, "background:#0f3d27;border-radius:40px", msg(510, 32, 160, "/list", True, 36) + msg(32, 118, 420, "Твои дела:<br>1. Купить корм<br>2. Сдать отчёт<br>3. Позвонить маме", False, 36)))
def tile(x, bg, head, inner):
    return box(x, 320, 420, 560, f"background:{bg};border-radius:40px;overflow:hidden", f'<div class="h" style="padding:36px 40px;font-size:52px">{head}</div>' + inner)
P["memory"] = (tile(100, "#1d4ed8", "Память", "".join(box(40, 140 + i * 96, 340, 78, "background:#fff;border-radius:20px;color:#111;font:700 32px/78px Inter;padding-left:28px", t) for i, t in enumerate(("Аня, 14:30", "Олег, 16:00", "Маша, 18:30", "Дима, 19:00"))))
    + tile(560, "#ff5a2c", "Расписание", box(110, 150, 200, 200, "border:16px solid #fff;border-radius:50%", box(76, 30, 14, 62, "background:#fff;border-radius:7px") + box(76, 78, 58, 14, "background:#fff;border-radius:7px")) + msg(40, 400, 340, "9:00 План дня", False, 32)))
for k in ("cloud", "words", "memory"):
    P[k] = f'<div class="a" style="left:0;top:0;width:1080px;height:1240px;transform-origin:540px 270px;transform:scale(.72)">{P[k]}</div>'
def side(x, label, color, inner):
    return box(x, 300, 556, 316, "background:#141615;border-radius:28px;overflow:hidden", inner) + f'<div class="a h" style="left:{x}px;top:634px;width:556px;text-align:center;font-size:42px;color:{color}">{label}</div>'
P["tg"] = ('<div class="a h" style="left:0;top:30px;width:1280px;text-align:center;font-size:40px;color:#b9c0bc">Вайбкодишь ботов для Telegram?</div>'
    '<div class="a h" style="left:0;top:90px;width:1280px;text-align:center;font-size:66px;line-height:1.2">КОМП ВЫКЛЮЧИЛ, БОТ <span style="background:#016030;font-style:italic;padding:0 22px 6px;display:inline-block;line-height:1.12">молчит?</span></div>'
    '<div class="a h" style="left:0;top:202px;width:1280px;text-align:center;font-size:42px">Посели его на серверах самого Telegram</div>'
    + side(60, "сейчас: ответа нет", "#ff5a2c", msg(330, 36, 190, "Привет!", True, 34) + msg(330, 126, 190, "Ты тут?", True, 34) + msg(330, 214, 190, "Алло?", True, 34) + '<div class="a" style="left:40px;top:140px;font:600 30px Inter;color:#8b928e">бот не в сети</div>')
    + side(664, "после: отвечает сам", "#3ddc84", msg(330, 36, 190, "Привет!", True, 34) + msg(36, 126, 390, "Привет! Я на месте", False, 34) + msg(36, 214, 460, "Записать на 14:30?", False, 34)))
jobs = []
for k, v in P.items():
    w, h, s, o = (1280, 720, 2, "telegram.png") if k == "tg" else (1080, 1240, 1, f"photos/{k}.jpg")
    f = f"/tmp/art008-{k}.html"; pathlib.Path(f).write_text(BASE % (w, h) + v, encoding="utf-8"); jobs.append([o, f, w, h, s])
js = "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();for(const [o,f,w,h,s] of %s){const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:s});await p.goto('file://'+f);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:o,...(o.endsWith('jpg')?{type:'jpeg',quality:94}:{})});await p.close()}await b.close()})()"
subprocess.run(["node", "-e", js % json.dumps(jobs)], check=True)
