import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
from PIL import Image
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
sb = Image.open(PH/"sb_unboxing.jpg"); sb.crop((0, 90, 450, 616)).resize((1800, 2104), Image.LANCZOS).save(PH/"sheet.jpg", quality=93)
U, E = PH/"u31.png", PH/"e7.8.png"
half = lambda x, w, src, iw, ix, iy: box(x, 90, w, 1150, "overflow:hidden;background:#222", f'<img class="a" src="file://{src}" style="left:{ix}px;top:{iy}px;width:{iw}px">')
P["cover"] = half(0, 535, PH/"u41.png", 760, -120, -290) + half(545, 535, E, 900, -190, -270) + box(0, 0, 1080, 145, "background:#060606") + box(0, 800, 1080, 440, "background:linear-gradient(rgba(6,6,6,0),#060606 14%)") + chip(60, 250, "снято?", size=48) + chip(610, 250, "или 3D?", "#ff5a2c", size=48)
P["live"] = box(0, 90, 1080, 1150, "overflow:hidden", f'<img class="a" src="file://{PH}/u31.png" style="left:0;top:-400px;width:1080px">') + chip(70, 270, "живая съёмка", size=44)
P["cg"] = box(0, 90, 1080, 1150, "overflow:hidden", f'<img class="a" src="file://{E}" style="left:0;top:-430px;width:1080px">') + chip(70, 270, "3D", "#0b7fc4", size=48)
P["sheet"] = f'<img class="a" src="file://{PH}/sheet.jpg" style="left:90px;top:255px;width:850px">'
P["tg"] = tg("Увидел крутой ролик?", "УЗНАЙ, КАК ЕГО", "сделали", "Нейросеть разберёт его по кадрам",
    f'<img class="a" src="file://{U}" style="left:0;top:-330px;width:556px">', "это снято на телефон",
    f'<img class="a" src="file://{E}" style="left:0;top:-300px;width:556px">', "а это 3D-графика", 66).replace("color:#ff5a2c", "color:#FDFDFD").replace("color:#3ddc84", "color:#FDFDFD")
shoot(__file__, P)
