import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
import cv2, numpy as np
from PIL import Image
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
import random; random.seed(4)
def wave(w, n, h, c="#016030"): return "".join(box(int(i*w/n), int((h-b)/2), int(w/n*.55), b, f"background:{c};border-radius:9px") for i, b in ((i, random.randint(int(h*.25), h)) for i in range(n)))
def voice(x, y, w, t, c="#fff"):
    return box(x, y, w, 210, f"background:{c};border-radius:44px;box-shadow:0 8px 20px rgba(0,0,0,.12)", box(28, 45, 120, 120, "background:#016030;border-radius:50%", '<div class="a" style="left:46px;top:34px;border-left:40px solid #fff;border-top:26px solid transparent;border-bottom:26px solid transparent"></div>') + box(180, 40, w-230, 80, "", wave(w-230, 24, 80)) + f'<div class="a h" style="left:180px;top:134px;font-size:44px;color:#333">{t}</div>')
# экран телефона: пример переписки, рисуем отдельно и кладём в настоящий телефон на фото
scr = box(0, 0, 780, 1700, "background:#dfeee4") + voice(40, 210, 700, "7:12") + voice(40, 450, 700, "4:38") + voice(40, 690, 700, "6:05") + box(300, 940, 440, 130, "background:#c9f2d6;border-radius:40px;font:600 46px/130px Inter;text-align:center;color:#111", "а текстом?")
f = PH/".s.html"; f.write_text(BASE % (780, 1700) + scr, encoding="utf-8")
subprocess.run(["node", "-e", f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:780,height:1700}}}});await p.goto('file://{f}');await p.evaluate(()=>document.fonts.ready);await p.screenshot({{path:'{PH}/.s.png'}});await b.close()}})()"], check=True)
im = cv2.imread(str(PH/"37045294.jpg")); s = cv2.imread(str(PH/".s.png"))
M = cv2.getPerspectiveTransform(np.float32([[0,0],[780,0],[780,1700],[0,1700]]), np.float32([[634,374],[992,366],[1066,1158],[652,1190]]))
w = cv2.warpPerspective(s, M, (im.shape[1], im.shape[0]), flags=cv2.INTER_AREA)
hsv = im.astype(int); m = ((hsv.min(2) > 150) & (hsv[:,:,0] >= hsv[:,:,2]-12)).astype(np.uint8)
reg = np.zeros(m.shape, np.uint8); cv2.fillConvexPoly(reg, np.int32([[625,366],[1000,360],[1072,1165],[645,1196]]), 1); m &= reg
n, lab = cv2.connectedComponents(m); m = (lab == lab[800, 830]).astype(np.uint8)
a = cv2.GaussianBlur(m.astype(np.float32), (3,3), 0)[:,:,None]
cv2.imwrite(str(PH/"phone.png"), (im*(1-a) + w*a).astype(np.uint8))
for x in (f, PH/".s.png"): x.unlink()
Image.open(PH/"src-asr.png").crop((66, 2900, 1652, 3525)).save(PH/"asr-text.png")   # второй абзац настоящего ответа страницы
asr = lambda x, y, w: box(x, y, w, int(w*625/1586)+30, "background:#fff;border-radius:30px;overflow:hidden;box-shadow:0 26px 50px rgba(0,0,0,.6)", f'<img class="a" src="file://{PH}/asr-text.png" style="left:10px;top:18px;width:{w-20}px">')
P["cover"] = photo(PH/"phone.png", .98, -270, -110)
P["text"] = photo(PH/"3339045.jpg", .6, -60, 150, "filter:brightness(1.2)") + asr(70, 300, 890) + chip(100, 256, "вот что вышло", size=38)
P["notes"] = photo(PH/"8586182.jpg", .82, -330, 60)
P["local"] = photo(PH/"8197364.jpg", .84, -240, 60, "filter:brightness(1.45)")
P["tg"] = tg("Скинули голосовое на 7 минут?", "ПРЕВРАТИ ЕГО", "в текст", "Прямо в браузере, без программ и регистрации",
    f'<img class="a" src="file://{PH}/phone.png" style="left:-250px;top:-160px;width:960px">', "сейчас: слушать всё",
    box(0,0,556,332,"background:#fff;color:#111;padding:34px 36px;font:600 37px/1.4 Inter", "Он жил около города, на конском заводе. И теперь приехал на охоту, чтобы подышать чистым воздухом."), "после: просто прочитать", 64)
shoot(__file__, P)
