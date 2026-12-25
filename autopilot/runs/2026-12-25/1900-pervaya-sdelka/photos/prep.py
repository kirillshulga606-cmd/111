"""Подготовка кадров: кроп, место над головой (продление фона) и мягкое затемнение верха под шапку.
python3 prep.py ИСХОДНИКИ_DIR"""
import sys, os
from PIL import Image, ImageFilter
SRC, OUT = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
# файл: (исходник, x0, y0, x1, y1 доли кадра, добавить фона сверху, затемнение верха 0..1)
JOBS = {"02-messi.jpg": ("napkin-021.jpg", .14, 0, .80, 1, .12, .6), "03-ronaldo.jpg": ("ronaldo-034.jpg", .24, 0, .94, 1, .17, .6),
        "04-lebron.jpg": ("lebron-008.jpg", 0, 0, 1, .72, .15, .5), "05-jordan.jpg": ("jordan-015.jpg", .1, .02, .9, .92, .06, .3),
        "06-gates.jpg": ("gb-023.jpg", .3, 0, 1, 1, .17, .6), "07-napkin.jpg": ("nap-002.jpg", .27, .2, .73, 1, .2, .85)}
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
