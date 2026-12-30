"""Замена картинки поста: настоящий снимок страницы вместо нарисованного телефона (Босс 30.12)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
from PIL import Image
PH = pathlib.Path(__file__).resolve().parent / "photos"
im = Image.open(PH/"src-asr.png"); im.crop((0, 60, 1720, 1270)).save(PH/"asr-page.png"); im.crop((66, 2900, 1652, 3525)).save(PH/"asr-text.png")
c = 'class="a h" style="left:0;width:1280px;text-align:center;'
def lab(x, w, t, col): return f'<div class="a h" style="left:{x}px;top:666px;width:{w}px;text-align:center;font-size:34px;color:{col}">{t}</div>'
html = (f'<div {c}top:26px;font-size:40px;color:#b9c0bc">Скинули голосовое на 7 минут?</div>'
  f'<div {c}top:82px;font-size:66px;line-height:1.2">ПРЕВРАТИ ЕГО <span style="background:#016030;font-style:italic;padding:0 22px 6px;display:inline-block;line-height:1.12">в текст</span></div>'
  + box(50, 196, 640, 450, "border-radius:28px;overflow:hidden;background:#f6f6f4", f'<img class="a" src="file://{PH}/asr-page.png" style="left:0;top:0;width:640px">')
  + box(714, 196, 516, 450, "border-radius:28px;background:#fff", f'<img class="a" src="file://{PH}/asr-text.png" style="left:12px;top:123px;width:492px">')
  + lab(50, 640, "настоящая страница, в браузере", "#b9c0bc") + lab(714, 516, "что она написала", "#3ddc84"))
here = pathlib.Path(__file__).resolve().parent; f = here/".r.html"; f.write_text(BASE % (1280, 720) + html, encoding="utf-8")
subprocess.run(["node", "-e", f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:1280,height:720}},deviceScaleFactor:2}});await p.goto('file://{f}');await p.evaluate(()=>document.fonts.ready);await p.screenshot({{path:'{here}/telegram-real.png'}});await b.close()}})()"], check=True); f.unlink()
