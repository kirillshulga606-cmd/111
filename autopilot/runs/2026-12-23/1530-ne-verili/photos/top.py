"""Подготовка кадров: место над головой (продление фона) и мягкое затемнение верха под шапку.
python3 top.py ИСХОДНИКИ_DIR"""
import sys, os
from PIL import Image, ImageFilter
SRC, OUT = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
# файл: (доля ширины-окна x0, x1; доля высоты сверху, которую срезать; добавить фона сверху; затемнение верха 0..1)
JOBS = {"03-ma.jpg": (.2, .85, 0, .2, .75), "04-rowling.jpg": (0, 1, .06, 0, .7), "05-dyson.jpg": (0, 1, 0, 0, .7),
        "06-starbucks.jpg": (0, 1, 0, .12, .75), "07-whatsapp.jpg": (.08, .98, 0, .14, .85)}
for f, (x0, x1, cut, pad, dark) in JOBS.items():
    im = Image.open(os.path.join(SRC, f)).convert("RGB")
    im = im.crop((int(im.width * x0), int(im.height * cut), int(im.width * x1), im.height))
    p = int(im.height * pad)
    if p:
        c = Image.new("RGB", (im.width, im.height + p))
        strip = im.crop((0, 0, im.width, max(4, im.height // 60))).resize((im.width, p + 4)).filter(ImageFilter.GaussianBlur(im.width // 40))
        c.paste(strip, (0, 0)); c.paste(im, (0, p)); im = c
    h = int(im.height * .34)
    m = Image.new("L", (1, im.height), 0)
    for y in range(h):
        k = 1 - max(0, y / h - .35) / .65
        m.putpixel((0, y), int(255 * dark * k))
    im.paste((0, 0, 0), (0, 0), m.resize(im.size))
    im.save(os.path.join(OUT, f), quality=94)
