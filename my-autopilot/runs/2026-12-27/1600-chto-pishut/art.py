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
# обложка: три результата встык
P["cover"] = (box(0, 180, 360, 880, "background:#ff5a2c") + box(360, 180, 360, 880, "background:#016030") + box(720, 180, 360, 880, "background:#ffd84d")
    + bub(30, 280, "w", "кто пробовал?", -5, 36) + bub(62, 385, "d", "не бери!", 4) + bub(36, 490, "w", "а мне норм", -3) + bub(70, 595, "d", "есть лучше", 5, 36) + bub(42, 700, "w", "+1", -4)
    + "".join(box(400 + i * 74, 750 - h * 0.72, 52, h * 0.72, "background:#fff;border-radius:14px 14px 0 0") for i, h in enumerate((170, 290, 250, 430)))
    + up(496, 275, 0, 1.3) + box(400, 750, 290, 8, "background:#fff")
    + box(748, 280, 304, 500, "background:#fff;border-radius:26px;transform:rotate(3deg);box-shadow:0 26px 40px rgba(0,0,0,.4);padding:24px 30px;color:#111",
          "".join(f'<div class="h" style="font-size:38px;margin:{m}px 0 4px;color:{c}">{t}</div><div class="bar"></div><div class="bar" style="width:{w}%"></div><div class="bar" style="width:{w-18}%"></div>'
                  for m, t, c, w in ((0, "хвалят", "#016030", 82), (18, "ругают", "#d8360c", 90), (18, "советуют", "#111", 76)))))
# не статьи, а люди
rows = "".join(box(90, 250 + i * 118, 900, 96, "background:#1b1f1d;border-radius:20px;color:#8b928e;font:600 38px Inter;padding:25px 36px", t)
               for i, t in enumerate(("Топ-10 лучших в этом году", "Лучший выбор: полный гид", "Мы протестировали всё*")))
P["people"] = (rows + box(90, 615, 900, 4, "background:#333b37") + bub(96, 670, "w", "взял месяц назад, вот что…", -3) + bub(360, 800, "g", "не повторяйте мою ошибку", 2)
    + bub(130, 935, "y", "кто-нибудь сравнивал?", -2) + up(860, 650, 8) + up(900, 930, -10, .8))
# одна строчка
P["line"] = (box(70, 380, 940, 460, "background:#141615;border:2px solid #333b37;border-radius:34px;box-shadow:0 30px 50px rgba(0,0,0,.6)",
    '<div style="display:flex;gap:16px;padding:30px 38px">' + '<i style="width:22px;height:22px;border-radius:50%;background:#565c59;display:block"></i>' * 3 + '</div>'
    '<div style="padding:30px 56px;font:700 56px/1.5 \'DejaVu Sans Mono\'"><span style="color:#3ddc84">&gt;</span> что пишут про<br>&nbsp;&nbsp;игровые мыши<br>&nbsp;&nbsp;за 30 дней<span style="color:#3ddc84">▌</span></div>')
    + bub(90, 250, "y", "твоя тема", -4) + bub(640, 910, "g", "Enter", 3, 48))
# выжимка
sec = "".join(box(150, y, 780, 220, f"background:#fff;border-radius:30px;padding:30px 44px;color:#111;border-left:22px solid {c};transform:rotate({r}deg)",
    f'<div class="h" style="font-size:54px;color:{c}">{t}</div><div class="bar" style="width:96%"></div><div class="bar" style="width:{w}%"></div>')
    for y, t, c, w, r in ((270, "Что хвалят", "#016030", 70, -1.5), (540, "Что ругают", "#d8360c", 82, 1.5), (810, "Что советуют", "#1d4ed8", 58, -1)))
P["brief"] = sec + '<div class="a" style="right:150px;top:222px;font:600 30px Inter;color:#8b928e">пример</div>'
def fit(s):  # низ слайда занимает текст: сцена целиком в верхней части
    return f'<div class="a" style="left:0;top:0;width:1080px;height:1240px;transform-origin:540px 270px;transform:scale(.72)">{s}</div>'
for k in ("people", "line", "brief"):
    P[k] = fit(P[k])
# картинка к посту
tg = ('<div class="a" style="left:190px;top:40px;width:900px;height:640px;background:radial-gradient(closest-side,rgba(1,96,48,.55),transparent)"></div>'
    + bub(70, 70, "w", "кто пробовал?", -7, 34) + bub(900, 60, "y", "не бери!", 6, 38) + bub(60, 560, "d", "а мне норм", 5, 34) + bub(850, 580, "w", "есть лучше", -5, 36)
    + up(440, 70, -8) + up(1130, 250, 10, .8) + up(130, 300, 6, .9)
    + "".join(box(590 + i * 42, 190 - h, 30, h, "background:#ff5a2c;border-radius:8px 8px 0 0") for i, h in enumerate((50, 90, 72, 140)))
    + box(1040, 360, 150, 150, "border:20px solid #fff;border-radius:50%") + box(1150, 500, 26, 90, "background:#fff;border-radius:13px;transform:rotate(-45deg)")
    + bub(330, 590, "g", "Reddit", -3, 34) + bub(560, 610, "d", "GitHub", 4, 34) + bub(46, 440, "g", "Hacker News", -4, 30)
    + '<style>h1{position:absolute;left:0;top:242px;width:1280px;text-align:center;font:800 76px/1.3 \'Inter Display\';text-transform:uppercase;letter-spacing:-.01em;word-spacing:.1em}'
      '.k{background:#016030;font-style:italic;text-transform:none;padding:0 26px 8px;display:inline-block;line-height:1.14;margin-top:6px}</style>'
    + '<h1>Что пишут<br><span class="k">живые люди</span></h1>')
jobs = [(f"photos/{k}.jpg", v, 1080, 1240, 1) for k, v in P.items()] + [("telegram.png", tg, 1280, 720, 2)]
js = "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();for(const [o,f,w,h,s] of %s){const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:s});await p.goto('file://'+f);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:o,...(o.endsWith('jpg')?{type:'jpeg',quality:94}:{})});await p.close()}await b.close()})()"
import json
lst = []
for out, body, w, h, s in jobs:
    f = f"/tmp/art-{os.path.basename(out)}.html"; pathlib.Path(f).write_text(BASE % (w, h) + body, encoding="utf-8"); lst.append([out, f, w, h, s])
subprocess.run(["node", "-e", js % json.dumps(lst)], check=True)
