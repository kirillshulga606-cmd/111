"""Кроп реальных фото и тёмный отступ сверху под мастхед."""
import os
from PIL import Image, ImageFilter
O = os.path.dirname(os.path.abspath(__file__)) + "/"
def go(src, box, h, dst, dark=0):
    im = Image.open(O + "src/" + src).convert("RGB").crop(box); w = im.width
    if h:
        top = im.crop((0, 0, w, 40)).resize((w, h + 60)).filter(ImageFilter.GaussianBlur(40))
        out = Image.new("RGB", (w, im.height + h)); out.paste(im, (0, h)); out.paste(top.crop((0, 0, w, h)), (0, 0))
        out.paste(top.crop((0, h, w, h + 60)), (0, h), Image.linear_gradient("L").rotate(180).resize((w, 60)))
        im = out
    if dark:
        m = Image.linear_gradient("L").rotate(180).point(lambda v: min(225, int(v * 1.6))).resize((w, dark))
        im.paste((6, 6, 6), (0, 0, w, dark), m)
    im.save(O + dst, quality=94)
go("cover-jobs-woz.jpg", (880, 0, 2590, 1480), 420, "01-cover.jpg", 460)
go("knight-shoes.jpg", (0, 0, 1225, 1688), 0, "02-nike.jpg", 200)
go("dell.jpg", (0, 0, 1500, 1025), 320, "03-dell.jpg", 330)
go("amazon.jpg", (500, 0, 2400, 1434), 400, "04-amazon.jpg", 440)
go("garage.jpg", (0, 0, 1250, 1200), 60, "05-apple.jpg", 300)
go("lego.jpg", (130, 0, 1030, 675), 60, "06-google.jpg", 170)
go("knight-now.jpg", (60, 0, 1400, 1027), 230, "07-knight.jpg", 280)
