"""Подготовка кадров: кроп, место над головой (продление фона) и мягкое затемнение верха под шапку.
python3 prep.py ИСХОДНИКИ_DIR"""
import sys, os
from PIL import Image, ImageFilter
SRC, OUT = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
# файл: (исходник, x0, y0, x1, y1 доли кадра, добавить фона сверху, затемнение верха 0..1)
JOBS = {"02-musk.jpg": ("02-musk.jpg", 0, 0, 1, 1, .14, .5), "03-cuban.jpg": ("03-cuban.jpg", 0, 0, 1, 1, .16, .7),
        "04-huang.jpg": ("04-huang.jpg", .1, 0, 1, 1, .2, .7), "05-gates.jpg": ("05-gates.jpg", .12, 0, 1, 1, .24, .6),
        "06-buffett.jpg": ("06-buffett.jpg", 0, 0, 1, 1, .26, .5), "07-books.jpg": ("07-books.jpg", 0, 0, 1, 1, 0, .85)}
for f, (src, x0, y0, x1, y1, pad, dark) in JOBS.items():
    im = Image.open(os.path.join(SRC, src)).convert("RGB")
    im = im.crop((int(im.width * x0), int(im.height * y0), int(im.width * x1), int(im.height * y1)))
    p = int(im.height * pad)
    if p:
        c = Image.new("RGB", (im.width, im.height + p))
        strip = im.crop((0, 0, im.width, max(4, im.height // 60))).resize((im.width, p + 4)).filter(ImageFilter.GaussianBlur(im.width // 40))
        c.paste(strip, (0, 0)); c.paste(im, (0, p)); im = c
    h = int(im.height * .34)
    m = Image.new("L", (1, im.height), 0)
    for y in range(h):
        m.putpixel((0, y), int(255 * dark * (1 - max(0, y / h - .35) / .65)))
    im.paste((0, 0, 0), (0, 0), m.resize(im.size))
    im.save(os.path.join(OUT, f), quality=94)
