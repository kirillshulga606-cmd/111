"""Картинки №009: нарисованы кодом, переписки и тексты это примеры."""
import json, pathlib, subprocess
RUNS = pathlib.Path(__file__).resolve().parents[2]
src = (RUNS / "2026-12-27/2200-animacii/art.py").read_text(encoding="utf-8")
exec(src[:src.index("P = {}")])
P = {}
def msg(x, y, w, t, me=False, size=32):
    return box(x + w if me else x, y, w, 0, ("transform:translateX(-100%);" if me else "") + "width:max-content;height:auto;white-space:nowrap;padding:18px 24px;border-radius:26px;font:600 %dpx/1.3 Inter;color:#111;background:%s;box-shadow:0 14px 26px rgba(0,0,0,.28)" % (size, "#c9f2d6" if me else "#fff"), t)
def lines(n, last=60, c="#d9dedb"):
    return "".join(f'<div style="height:16px;border-radius:8px;background:{c};margin-top:16px;width:{last if i == n - 1 else 100}%"></div>' for i in range(n))
def sheet(x, y, w, h, title, inner, size=36):
    return box(x, y, w, h, "background:#fff;border-radius:28px;color:#111;padding:28px;box-shadow:0 30px 44px rgba(0,0,0,.35)", f'<div class="h" style="font-size:{size}px;line-height:1.15">{title}</div>' + inner)
def panel(x, bg, ask, inner):
    return box(x, 60, 360, 1000, f"background:{bg};overflow:hidden", msg(30, 160, 300, ask, True) + inner)
bars = '<div style="display:flex;align-items:flex-end;gap:14px;height:170px;margin-top:24px">' + "".join(f'<div style="flex:1;height:{h}%;background:{c};border-radius:8px 8px 0 0"></div>' for h, c in ((40, "#bcd0ff"), (62, "#7ea2ff"), (50, "#bcd0ff"), (100, "#1d4ed8"))) + "</div>"
photo = '<div style="height:150px;border-radius:18px;margin-top:20px;background:linear-gradient(#7fd0ff 0 55%,#1f8fc4 55% 75%,#ffdf9a 75%);position:relative;overflow:hidden"><div style="position:absolute;right:34px;top:20px;width:46px;height:46px;border-radius:50%;background:#ffd84d"></div></div>'
P["cover"] = (panel(0, "#ff5a2c", "Сделай пост", sheet(30, 290, 300, 420, "Пять дней<br>у моря", photo + lines(3)))
    + panel(360, "#016030", "Сделай письмо", sheet(30, 290, 300, 420, "Анна,<br>добрый день!", lines(5) + '<div style="margin-top:34px;font:700 26px Inter">Олег</div>'))
    + panel(720, "#1d4ed8", "Сделай отчёт", sheet(30, 290, 300, 420, "Итоги<br>месяца", bars + lines(2))))
P["rules"] = (msg(90, 290, 420, "Пиши короче", True, 44) + msg(90, 430, 420, "Обращайся на ты", True, 44) + msg(90, 570, 420, "Без воды", True, 44) + msg(90, 710, 420, "Дай 3 заголовка", True, 44)
    + box(530, 520, 70, 60, "", '<svg width="70" height="60" viewBox="0 0 70 60"><path d="M4 30 H60 M42 10 L62 30 L42 50" fill="none" stroke="#3ddc84" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    + sheet(630, 280, 370, 560, "Мой скилл", "".join(f'<div style="margin-top:34px;font:600 34px Inter;display:flex;align-items:center;gap:18px"><span style="width:34px;height:34px;border-radius:50%;background:#1fa05a;flex:none"></span>{t}</div>' for t in ("Коротко", "На ты", "Без воды", "3 заголовка")) + lines(3), 52))
P["ask"] = (box(140, 270, 800, 660, "background:#0f3d27;border-radius:44px", "")
    + msg(330, 310, 570, "Создай скилл для моих постов", True, 36) + msg(180, 420, 470, "На ты или на вы?", False, 38) + msg(740, 530, 160, "На ты", True, 38)
    + msg(180, 640, 470, "Чего точно не писать?", False, 38) + msg(610, 750, 290, "Длинных фраз", True, 38))
P["one"] = (msg(290, 280, 500, "Сделай пост про отпуск", True, 40)
    + box(520, 390, 40, 60, "", '<svg width="40" height="60" viewBox="0 0 40 60"><path d="M20 4 V50 M5 36 L20 52 L35 36" fill="none" stroke="#3ddc84" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    + sheet(200, 480, 680, 470, "Отпуск без лишних трат", '<div style="margin-top:26px;font:500 38px/1.42 Inter">Билеты бери заранее.<br>Жильё ищи не у самого моря.<br>Еду покупай там, где местные.</div><div style="margin-top:34px;display:flex;gap:14px">' + "".join(f'<span style="background:#e2f5e9;color:#016030;border-radius:16px;padding:12px 20px;font:700 30px Inter">{t}</span>' for t in ("коротко", "на ты", "без воды")) + "</div>", 50))
for k in ("rules", "ask", "one"):
    P[k] = f'<div class="a" style="left:0;top:0;width:1080px;height:1240px;transform-origin:540px 270px;transform:scale(.7)">{P[k]}</div>'
def side(x, label, color, inner):
    return box(x, 300, 556, 316, "background:#141615;border-radius:28px;overflow:hidden", inner) + f'<div class="a h" style="left:{x}px;top:634px;width:556px;text-align:center;font-size:42px;color:{color}">{label}</div>'
P["tg"] = ('<div class="a h" style="left:0;top:30px;width:1280px;text-align:center;font-size:40px;color:#b9c0bc">Пишешь тексты с нейросетью?</div>'
    '<div class="a h" style="left:0;top:90px;width:1280px;text-align:center;font-size:62px;line-height:1.2">ОПЯТЬ ОБЪЯСНЯЕШЬ <span style="background:#016030;font-style:italic;padding:0 22px 6px;display:inline-block;line-height:1.12">одно и то же?</span></div>'
    '<div class="a h" style="left:0;top:202px;width:1280px;text-align:center;font-size:42px">Объясни один раз и сохрани как скилл</div>'
    + side(60, "сейчас: всё заново", "#ff5a2c", msg(36, 30, 484, "Сделай пост про отпуск", True, 34) + msg(36, 122, 484, "Пиши короче, на ты", True, 34) + msg(36, 214, 484, "И без воды!", True, 34))
    + side(664, "после: одна фраза", "#3ddc84", msg(76, 30, 444, "Сделай пост про отпуск", True, 34) + msg(36, 128, 484, "Готово: коротко, на ты<br>и без воды", False, 34) + '<div class="a" style="left:40px;top:258px;font:600 28px Inter;color:#8b928e">сработал твой скилл</div>'))
jobs = []
for k, v in P.items():
    w, h, s, o = (1280, 720, 2, "telegram.png") if k == "tg" else (1080, 1240, 1, f"photos/{k}.jpg")
    f = f"/tmp/art009-{k}.html"; pathlib.Path(f).write_text(BASE % (w, h) + v, encoding="utf-8"); jobs.append([o, f, w, h, s])
js = "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();for(const [o,f,w,h,s] of %s){const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:s});await p.goto('file://'+f);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:o,...(o.endsWith('jpg')?{type:'jpeg',quality:94}:{})});await p.close()}await b.close()})()"
subprocess.run(["node", "-e", js % json.dumps(jobs)], check=True)
