"""Кадры 2160x2480: окно по ширине, место над предметом продлением фона, мягкое затемнение верха.
python3 prep.py ИСХОДНИКИ_DIR"""
import sys, os
from PIL import Image, ImageFilter, ImageChops
SRC, OUT = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
W, H = 2160, 2480
# файл: (исходник, доли ширины x0, x1, срезать сверху (доля), отступ сверху в px, затемнение верха, яркость)
JOBS = {
    "01-apple.jpg": ("1/02.jpg", .19, .77, .0, 0, .3, 1.15),
    "02-lego.jpg": ("31/02.jpg", .16, .84, 0, 40, .3, 1.15),
    "03-harley.jpg": ("5/10.jpg", .06, .94, 0, 230, .6, .92),
    "04-marvel.jpg": ("53/08.jpg", .14, .89, 0, 380, 1, 1.1),
    "05-pepsi.jpg": ("9/02.jpg", .10, .96, .27, 0, .55, 1.6),
    "06-imac.jpg": ("30/06.jpg", 0, 1, 0, 330, .6, .86),
    "07-bricks.jpg": ("2/10.jpg", .25, .85, 0, 0, .75, .8),
}
for f, (s, x0, x1, cut, pad, dark, br) in JOBS.items():
    im = Image.open(os.path.join(SRC, s)).convert("RGB")
    im = im.crop((int(im.width * x0), int(im.height * cut), int(im.width * x1), im.height))
    im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS).point(lambda v: min(255, int(v * br)))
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
