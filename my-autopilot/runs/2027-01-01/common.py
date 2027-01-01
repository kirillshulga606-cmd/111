"""Общие детали картинок 29.12: всё нарисовано кодом, экраны и диалоги это примеры."""
import json, pathlib, subprocess
BASE = """<meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0}body{width:%dpx;height:%dpx;overflow:hidden;background:#060606;color:#FDFDFD;font-family:Inter;position:relative}
.a{position:absolute}.h{font-family:'Inter Display';font-weight:800}
</style>"""
def box(x, y, w, h, style="", inner=""):
    hh = f"height:{h}px;" if h else ""
    return f'<div class="a" style="left:{x}px;top:{y}px;width:{w}px;{hh}{style}">{inner}</div>'
def card(x, y, w, h, extra="", inner=""):
    return box(x, y, w, h, "background:#fff;border-radius:34px;box-shadow:0 30px 44px rgba(0,0,0,.4);color:#111;" + extra, inner)
def txt(x, y, t, size=40, color="#FDFDFD", extra=""):
    return f'<div class="a h" style="left:{x}px;top:{y}px;white-space:nowrap;font-size:{size}px;line-height:1.2;color:{color};{extra}">{t}</div>'
def chip(x, y, t, bg="#016030", c="#fff", size=34, r=0):
    return f'<div class="a h" style="left:{x}px;top:{y}px;white-space:nowrap;background:{bg};color:{c};font-size:{size}px;line-height:1.2;padding:10px 24px;border-radius:18px;transform:rotate({r}deg);box-shadow:0 14px 26px rgba(0,0,0,.35)">{t}</div>'
def msg(x, y, t, me=False, size=36, w=None):
    ww = f"width:{w}px" if w else "white-space:nowrap"
    return f'<div class="a" style="left:{x}px;top:{y}px;{ww};padding:20px 28px;border-radius:30px;font:600 {size}px/1.3 Inter;background:{"#c9f2d6" if me else "#fff"};color:#111;box-shadow:0 14px 26px rgba(0,0,0,.28)">{t}</div>'
def arrow(x, y, w, h, d, color="#3ddc84", sw=14):
    return f'<svg class="a" style="left:{x}px;top:{y}px" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/></svg>'
def browser(x, y, w, h, inner, bg="#dff0e6", extra=""):
    return box(x, y, w, h, f"background:{bg};border-radius:28px;overflow:hidden;box-shadow:0 30px 50px rgba(0,0,0,.5);{extra}",
               inner + box(0, 0, w, 54, "background:#d5d9d7", "".join(box(24 + i * 34, 17, 20, 20, f"border-radius:50%;background:{c}") for i, c in enumerate(("#ff5a2c", "#ffd84d", "#3ddc84")))))
def tg(who, head, hl, sub, left, llab, right, rlab, size=66):
    def side(x, inner, lab, c):
        return box(x, 292, 556, 332, "background:#141615;border-radius:28px;overflow:hidden", inner) + f'<div class="a h" style="left:{x}px;top:640px;width:556px;text-align:center;font-size:42px;color:{c}">{lab}</div>'
    c = 'class="a h" style="left:0;width:1280px;text-align:center;'
    return (f'<div {c}top:28px;font-size:40px;color:#b9c0bc">{who}</div>'
            f'<div {c}top:86px;font-size:{size}px;line-height:1.2">{head} <span style="background:#016030;font-style:italic;padding:0 22px 6px;display:inline-block;line-height:1.12">{hl}</span></div>'
            f'<div {c}top:198px;font-size:42px">{sub}</div>' + side(60, left, llab, "#ff5a2c") + side(664, right, rlab, "#3ddc84"))
def shoot(here, P):
    here = pathlib.Path(here).resolve().parent; jobs = []
    for k, v in P.items():
        w, h, s, o = (1280, 720, 2, "telegram.png") if k == "tg" else (1080, 1240, 2, f"photos/{k}.jpg")
        f = here / f".{k}.html"; f.write_text(BASE % (w, h) + v, encoding="utf-8"); jobs.append([str(here / o), str(f), w, h, s])
    js = "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();await Promise.all(%s.map(async([o,f,w,h,s])=>{const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:s});await p.goto('file://'+f);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:o,...(o.endsWith('jpg')?{type:'jpeg',quality:94}:{})});await p.close()}));await b.close()})()"
    subprocess.run(["node", "-e", js % json.dumps(jobs)], check=True)
    for j in jobs: pathlib.Path(j[1]).unlink()
def photo(src, scale, x, y, extra=""):
    """Фото 2000 px шириной: scale 0.54 = ровно на ширину слайда."""
    return f'<img class="a" src="file://{src}" style="left:{x}px;top:{y}px;width:{2000*scale:.0f}px;{extra}">'
def shade(t=0, h=300, a=.7): return box(0, t, 1080, h, f"background:linear-gradient(#060606,rgba(6,6,6,0));opacity:{a}")
def cam(src, k, ox, oy=0, lab="", side="left", W=1080, top=205, h=690, bot=None):
    """Кадр ролика 31.12: область камеры 1016x584 в точке (33,93) кадра 1080x1350, увеличена в k раз; плашка закрывает английскую подпись."""
    im = f'<img class="a" src="file://{src}" style="left:{-(35+ox)*k}px;top:{-(95+oy)*k}px;width:{1080*k}px">'
    out = box(0, top, W, h, "overflow:hidden", im) + box(0, top, W, 90, "background:linear-gradient(#060606,rgba(6,6,6,0))")
    return out + (chip(70 if side == "left" else 700, top + 22, lab, size=40) if lab else "")
