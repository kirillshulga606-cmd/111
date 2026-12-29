"""Карусель «стык в стык» (Босс 29.12): один холст на 5 слайдов, картинки и линия переходят на соседний слайд.
usage: python3 pano.py OUT_DIR  (final: OUT_DIR уже содержит jpg/05.jpg от render.py)"""
import json, pathlib, subprocess, sys
from PIL import Image
here = pathlib.Path(__file__).resolve().parent; out = pathlib.Path(sys.argv[1]).resolve()
spec = json.load(open(here / "spec.json", encoding="utf-8"))
def box(x, y, w, h, style="", inner=""):
    hh = f"height:{h}px;" if h else ""
    return f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;{hh}{style}">{inner}</div>'
def img(x, y, w, h, src, style=""):
    return f'<img src="file://{src}" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;object-fit:cover;{style}">'
CARD = "border-radius:36px;box-shadow:0 40px 70px rgba(0,0,0,.75),0 0 0 3px #333;"
v = img(4320, 0, 1080, 1920, out / "jpg" / "05.jpg")
# стрелка по ходу листания, к финалу: идёт по всем слайдам, над текстом; на финале уходит выше заголовка
line = "M -60 900 C 500 1050, 800 800, 1180 800 S 1900 1020, 2240 760 S 2900 440, 3300 720 S 4000 1080, 4420 760 S 4900 420, 5148 470"
v += f'<svg style="position:absolute;left:0;top:0;mix-blend-mode:lighten" width="5400" height="1920"><path d="{line}" fill="none" stroke="#016030" stroke-width="46" stroke-linecap="round"/><path d="M 5065 400 L 5152 470 L 5070 545" fill="none" stroke="#016030" stroke-width="46" stroke-linecap="round" stroke-linejoin="round"/></svg>'
v += img(250, 170, 1080, 1240, here / "photos/cover.jpg", "mix-blend-mode:lighten;-webkit-mask-image:linear-gradient(180deg,#000 62%,transparent 70%)")
v += img(1520, 370, 860, 600, here / "photos/live2.jpg", CARD + "object-position:50% 62%;transform:rotate(-3deg)")
v += img(2640, 370, 780, 600, here / "photos/live3.jpg", CARD + "object-position:14% 50%;transform:rotate(3deg)")
Image.open(here / "photos/menu.jpg").resize((1080, 1240)).crop((84, 274, 976, 710)).save(out / "menu.png")
v += img(3500, 470, 892, 436, out / "menu.png", "border-radius:30px;box-shadow:0 40px 70px rgba(0,0,0,.75)")
for i, s in enumerate(spec["slides"]):
    x = i * 1080 + 70
    paras = "".join(f"<div>{p}</div>" for p in s["paras"])
    t = (f'<h1 style="font:800 {s["head_size"]}px/1.08 \'Inter Display\';letter-spacing:-.01em">{s["head"]}</h1>'
         f'<div style="margin-top:30px;font:500 38px/1.55 Inter;color:#E9E9E9">{paras}</div>'
         f'<div style="margin-top:34px;font:italic 700 36px \'Inter Display\'">{s["hook"]} <span style="background:#016030;font-style:normal;padding:0 12px 3px;margin-left:14px">→</span></div>')
    v += box(x, 1070, 840, 0, "", t)
    v += box(x, 268, 830, 0, "border-bottom:2px solid #FDFDFD;padding-bottom:12px;display:flex;justify-content:space-between;align-items:baseline;font:22px 'JetBrains Mono',monospace;letter-spacing:.08em",
             f'<span style="font:800 34px \'Inter Display\'">M<i class="hl">y</i></span><span>{spec["issue"]}</span>')
    v += box(x, 1600, 830, 0, "border-top:1px solid #3a3a3a;padding-top:12px;display:flex;justify-content:space-between;font:24px 'JetBrains Mono',monospace;letter-spacing:.08em;color:#BDBDBD",
             f"<span>@MY.ALL.ABOUT.AI</span><span>{i+1:02d} / 05</span>")
html = ('<meta charset="utf-8"><style>*{margin:0;padding:0;box-sizing:border-box}body{width:5400px;height:1920px;overflow:hidden;background:#060606;color:#FDFDFD;position:relative}'
        '.hl{background:#016030;font-style:italic;padding:0 .14em .04em;display:inline-block;line-height:1.1}</style>' + v)
(out / "pano.html").write_text(html, encoding="utf-8")
js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:5400,height:1920}});"
      f"await p.goto('file://{out}/pano.html');await p.evaluate(async()=>{{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()))}});"
      f"await p.screenshot({{path:'{out}/pano.png'}});await b.close()}})()")
subprocess.run(["node", "-e", js], check=True)
im = Image.open(out / "pano.png").convert("RGB")
(out / "pjpg").mkdir(exist_ok=True)
for i in range(5):
    im.crop((i * 1080, 0, (i + 1) * 1080, 1920)).save(out / "pjpg" / f"{i+1:02d}.jpg", quality=93, subsampling=0)
im.resize((2700, 960), Image.LANCZOS).save(out / "pano.jpg", quality=88)
e = "floor(t/1.4)*1080+1080*(3*pow(min(1,max(0,(mod(t,1.4)-0.8)/0.6)),2)-2*pow(min(1,max(0,(mod(t,1.4)-0.8)/0.6)),3))"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", str(out / "pano.png"), "-t", "7", "-vf",
                f"crop=1080:1920:x='min(4320,{e})':y=0,scale=720:1280,format=yuv420p", "-c:v", "libx264", "-crf", "21", str(out / "listanie.mp4")], check=True)
