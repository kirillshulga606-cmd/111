"""Картинки №006: все нарисованы кодом (схемы и примеры, не чужие отзывы)."""
import subprocess, os, pathlib
BASE = """<meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0}body{width:%dpx;height:%dpx;overflow:hidden;background:#060606;color:#FDFDFD;font-family:Inter;position:relative}
.a{position:absolute}.h{font-family:'Inter Display';font-weight:800}
.b{position:absolute;border-radius:34px;padding:22px 34px;font:700 40px/1.2 Inter;white-space:nowrap;box-shadow:0 22px 40px rgba(0,0,0,.6)}
.w{background:#fff;color:#111}.g{background:#016030}.y{background:#ffd84d;color:#111}.d{background:#1b1f1d;border:2px solid #333b37}
.up{position:absolute;width:0;height:0;border-left:44px solid transparent;border-right:44px solid transparent;border-bottom:66px solid #ff5a2c;filter:drop-shadow(0 14px 16px rgba(0,0,0,.6))}
.bar{height:20px;border-radius:10px;background:#d7d7d7;margin-top:18px}
</style>"""
def box(x, y, w, h, style, inner=""):
    return f'<div class="a" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{style}">{inner}</div>'
def bub(x, y, cls, t, r=0, size=40):
    return f'<div class="b {cls}" style="left:{x}px;top:{y}px;transform:rotate({r}deg);font-size:{size}px">{t}</div>'
def up(x, y, r=0, s=1):
    return f'<div class="up" style="left:{x}px;top:{y}px;transform:rotate({r}deg) scale({s})"></div>'
P = {}
def phone(x, bg, inner):  # окно-результат на обложке
    return box(x, 180, 360, 880, f"background:{bg};overflow:hidden", inner)
def card(x, y, w, h, extra="", inner=""):
    return box(x, y, w, h, "background:#fff;border-radius:34px;box-shadow:0 30px 44px rgba(0,0,0,.35);color:#111;" + extra, inner)
def bars(x, y, w, c="#d7d7d7"):
    return "".join(box(x, y + i * 40, w - i * 46, 18, f"background:{c};border-radius:9px") for i in range(3))
# обложка: три результата встык: окно всплывает, меню выезжает, кнопка пружинит
sheet = "".join(card(40, 420 + i * 46, 280, 300, f"opacity:{o}") for i, o in ((2, .22), (1, .45))) + card(40, 420, 280, 300, "", bars(30, 120, 220) + '<div class="h" style="padding:34px 30px;font-size:40px">Готово</div>')
menu = "".join(box(x, 300 + i * 118, 290, 92, f"background:#fff;border-radius:24px;box-shadow:0 18px 30px rgba(0,0,0,.35);opacity:{o}", box(26, 30, 32, 32, "background:#111;border-radius:10px") + box(82, 37, 160, 18, "background:#cfcfcf;border-radius:9px")) for i, (x, o) in enumerate(((35, 1), (60, 1), (110, .75), (190, .45), (290, .25))))
btn = "".join(box(180 - r, 560 - r, 2 * r, 2 * r, f"border:6px solid rgba(255,255,255,{o});border-radius:50%") for r, o in ((150, .5), (210, .25))) + card(40, 500, 280, 120, "border-radius:60px", '<div class="h" style="text-align:center;font-size:44px;line-height:120px">Купить</div>') + up(136, 640, -20, 1.1)
P["cover"] = phone(0, "#ff5a2c", sheet) + phone(360, "#016030", menu) + phone(720, "#1d4ed8", btn)
def curve(d, c, x, y, label):
    return box(x, y, 420, 500, "background:#141615;border:2px solid #333b37;border-radius:34px", f'<svg viewBox="0 0 420 420" width="420" height="420"><path d="{d}" fill="none" stroke="{c}" stroke-width="14" stroke-linecap="round"/></svg><div class="h" style="text-align:center;font-size:46px;color:{c}">{label}</div>')
P["curve"] = curve("M50 360 L50 360 L200 340 L215 80 L370 60", "#ff5a2c", 90, 330, "рывок") + curve("M50 360 C90 130 170 62 370 60", "#3ddc84", 570, 330, "плавно") + bub(380, 250, "w", "одно и то же окно", -3)
def row(y, t, mark, c):
    return card(100, y, 880, 150, "", f'<div style="position:absolute;left:44px;top:46px;font:700 48px Inter">{t}</div><div class="h" style="position:absolute;right:34px;top:34px;background:{c};color:#fff;border-radius:22px;padding:14px 26px;font-size:42px">{mark}</div>')
P["check"] = row(300, "кнопка", "ок", "#016030") + row(490, "меню", "дёргается", "#d8360c") + row(680, "всплывающее окно", "долго", "#d8360c") + row(870, "карточки", "ок", "#016030") + '<div class="a" style="right:100px;top:244px;font:600 30px Inter;color:#8b928e">пример</div>'
P["words"] = (box(100, 340, 880, 250, "background:#1b1f1d;border-radius:40px;font:700 52px/1.4 Inter;padding:50px 56px", "«ну, чтобы оно так<br>прикольно выпрыгнуло»")
    + up(500, 640, 180, 1.2) + card(230, 760, 620, 210, "border-left:22px solid #016030", '<div class="h" style="font-size:92px;color:#016030;padding:40px 50px">spring</div>') + bub(560, 1000, "g", "вот это слово", 3))
def fit(s):
    return f'<div class="a" style="left:0;top:0;width:1080px;height:1240px;transform-origin:540px 270px;transform:scale(.72)">{s}</div>'
for k in ("curve", "check", "words"):
    P[k] = fit(P[k])
jobs = [(f"photos/{k}.jpg", v, 1080, 1240, 1) for k, v in P.items()]
js = "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();for(const [o,f,w,h,s] of %s){const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:s});await p.goto('file://'+f);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:o,...(o.endsWith('jpg')?{type:'jpeg',quality:94}:{})});await p.close()}await b.close()})()"
import json
lst = []
for out, body, w, h, s in jobs:
    f = f"/tmp/art-{os.path.basename(out)}.html"; pathlib.Path(f).write_text(BASE % (w, h) + body, encoding="utf-8"); lst.append([out, f, w, h, s])
subprocess.run(["node", "-e", js % json.dumps(lst)], check=True)
# картинка к посту
tg = (box(80, 90, 240, 170, "background:#fff;border-radius:28px;transform:rotate(-7deg)", bars(30, 40, 180)) + box(1000, 70, 220, 150, "background:#141615;border:2px solid #333b37;border-radius:28px;transform:rotate(6deg)", '<svg viewBox="0 0 420 420" width="216" height="146" preserveAspectRatio="none"><path d="M50 360 C90 130 170 62 370 60" fill="none" stroke="#3ddc84" stroke-width="22" stroke-linecap="round"/></svg>')
    + box(90, 500, 220, 150, "background:#141615;border:2px solid #333b37;border-radius:28px;transform:rotate(5deg)", '<svg viewBox="0 0 420 420" width="216" height="146" preserveAspectRatio="none"><path d="M50 360 L200 340 L215 80 L370 60" fill="none" stroke="#ff5a2c" stroke-width="22" stroke-linecap="round"/></svg>')
    + "".join(box(930 + i * 26, 500 + i * 6, 260, 86, f"background:#fff;border-radius:44px;opacity:{o};color:#111;text-align:center;font:800 38px/86px Inter", "Купить" if o == 1 else "") for i, o in ((-2, .25), (-1, .5), (0, 1)))
    + up(1140, 570, -30, .8) + bub(430, 70, "d", "меню", -4, 34) + bub(650, 100, "g", "кнопки", 4, 34) + bub(520, 580, "w", "окна", -3, 34)
    + '<style>h1{position:absolute;left:0;top:242px;width:1280px;text-align:center;font:800 76px/1.3 \'Inter Display\';text-transform:uppercase;letter-spacing:-.01em;word-spacing:.1em}'
      '.k{background:#016030;font-style:italic;text-transform:none;padding:0 26px 8px;display:inline-block;line-height:1.14;margin-top:6px}</style>'
    + '<h1>Анимации<br><span class="k">без рывков</span></h1>')
f = "/tmp/art-tg007.html"; pathlib.Path(f).write_text(BASE % (1280, 720) + tg, encoding="utf-8")
subprocess.run(["node", "-e", js % json.dumps([["telegram.png", f, 1280, 720, 2]])], check=True)
