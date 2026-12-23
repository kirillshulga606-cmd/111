"""Кадры 2160x2480: окно по ширине, место над предметом продлением фона, мягкое затемнение верха.
python3 prep.py ИСХОДНИКИ_DIR"""
import sys, os
from PIL import Image, ImageFilter
SRC, OUT = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
W, H = 2160, 2480
# файл: (исходник, доли ширины x0, x1, срезать сверху (доля), отступ сверху в px, затемнение верха)
JOBS = {
    "01-nike.jpg": ("nike/09.jpg", .10, .88, 0, 450, .3),
    "02-nike-shoes.jpg": ("nike/03.jpg", .12, .92, 0, 0, .75),
    "03-google.jpg": ("google/09.jpg", .13, .89, 0, 0, .75),
    "04-pepsi.jpg": ("pepsi/10.jpg", .30, 1, 0, 230, .6),
    "05-twitter.jpg": ("twitter/05.jpg", .33, .93, 0, 200, .6),
    "06-chupa.jpg": ("w/cb.jpg", 0, 1, 0, 420, .6),
    "07-amazon.jpg": ("amazon/03.jpg", .03, 1, 0, 130, .6),
}
for f, (s, x0, x1, cut, pad, dark) in JOBS.items():
    im = Image.open(os.path.join(SRC, s)).convert("RGB")
    im = im.crop((int(im.width * x0), int(im.height * cut), int(im.width * x1), im.height))
    im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
    c = Image.new("RGB", (W, H))
    if pad:
        c.paste(im.crop((0, 0, W, 16)).resize((W, pad + 8)).filter(ImageFilter.GaussianBlur(24)), (0, 0))
    end = pad + im.height
    if end < H:
        c.paste(im.crop((0, im.height - 16, W, im.height)).resize((W, H - end + 8)).filter(ImageFilter.GaussianBlur(24)), (0, end - 8))
    c.paste(im, (0, pad))
    m = Image.new("L", (1, H), 0)
    h = 800
    for y in range(h):
        m.putpixel((0, y), int(255 * dark * (1 - max(0, y / h - .35) / .65)))
    c.paste((0, 0, 0), (0, 0), m.resize((W, H)))
    c.save(os.path.join(OUT, f), quality=93)
