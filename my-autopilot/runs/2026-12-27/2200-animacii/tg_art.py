"""Картинка к посту: понятна новичку с первого взгляда (тройной хук: для кого, боль, что получишь)."""
import subprocess, json, pathlib
src = pathlib.Path(__file__).with_name("art.py").read_text(encoding="utf-8")
exec(src[:src.index("P = {}")])
def win(x, label, color, inner):
    return (box(x, 310, 556, 300, "background:#fff;border-radius:26px;overflow:hidden",
                box(0, 0, 556, 52, "background:#e9ebea", "".join(box(22 + i * 30, 18, 16, 16, "background:#b9bdbb;border-radius:50%") for i in range(3))
                    + '<div class="a" style="left:130px;top:11px;font:600 24px Inter;color:#6b706d">твой сайт</div>') + inner)
            + f'<div class="a h" style="left:{x}px;top:630px;width:556px;text-align:center;font-size:44px;color:{color}">{label}</div>')
def menu(x, y, o=1, c="#111"):
    return box(x, y, 230, 196, f"background:{c};border-radius:18px;opacity:{o}", "".join(box(26, 34 + i * 50, 178 - i * 30, 18, "background:#fff;border-radius:9px") for i in range(3)))
# слева меню скачет рывками, справа выезжает плавно
bad = menu(56, 76, .18) + menu(286, 92, .32) + menu(150, 70) + '<svg class="a" style="left:400px;top:120px" width="130" height="140" viewBox="0 0 130 140"><path d="M10 10 L60 30 L20 60 L90 80 L40 110 L110 130" fill="none" stroke="#ff5a2c" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/></svg>'
good = "".join(menu(30 + i * 44, 76, .06 + i * .05, "#016030") for i in range(5)) + menu(270, 76, 1, "#016030") + '<svg class="a" style="left:40px;top:262px" width="480" height="34" viewBox="0 0 480 34"><path d="M6 17 H440 M420 5 L442 17 L420 29" fill="none" stroke="#016030" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/></svg>'
body = ('<div class="a" style="left:0;top:36px;width:1280px;text-align:center;font:600 34px Inter;color:#b9c0bc">Делаешь сайт с нейросетью?</div>'
        '<div class="a h" style="left:0;top:96px;width:1280px;text-align:center;font-size:70px;line-height:1.2;text-transform:uppercase">Меню на нём '
        '<span style="background:#016030;font-style:italic;text-transform:none;padding:0 22px 6px;display:inline-block;line-height:1.12">скачет?</span></div>'
        '<div class="a h" style="left:0;top:212px;width:1280px;text-align:center;font-size:44px">Нейросеть сделает его плавным</div>'
        + win(60, "сейчас: прыгает", "#ff5a2c", bad) + win(664, "после: выезжает плавно", "#3ddc84", good))
f = "/tmp/art-tg007.html"; pathlib.Path(f).write_text(BASE % (1280, 720) + body, encoding="utf-8")
js = "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720},deviceScaleFactor:2});await p.goto('file://%s');await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:'telegram.png'});await b.close()})()" % f
subprocess.run(["node", "-e", js], check=True)
