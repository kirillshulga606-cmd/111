"""Подготовка кадров: кроп, место над головой (продление фона) и мягкое затемнение верха под шапку.
python3 prep.py ИСХОДНИКИ_DIR"""
import sys, os
from PIL import Image, ImageFilter
SRC, OUT = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
# файл: (исходник, x0, y0, x1, y1 доли кадра, добавить фона сверху, затемнение верха 0..1)
JOBS = {"02-roadster.jpg": ("02-roadster.jpg", .05, 0, .97, 1, .3, .4), "03-bezos.jpg": ("03-bezos.jpg", 0, 0, 1, 1, .36, .6),
        "04-branson.jpg": ("04-branson.jpg", .1, 0, .95, 1, .18, .8), "05-buffett.jpg": ("05-buffett.jpg", .02, 0, 1, 1, .28, .7),
        "06-huang.jpg": ("06-huang.jpg", .15, 0, .95, 1, .22, .5), "07-coffee.jpg": ("07-coffee.jpg", 0, 0, .85, 1, .1, .7)}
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
