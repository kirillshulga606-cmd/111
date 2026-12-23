"""Поле сверху + затемнение верха, чтобы шапка слайда читалась на светлых фото.
usage: top.py ВХОД ВЫХОД ДОЛЯ_ПОЛЯ ДОЛЯ_ЗАТЕМНЕНИЯ СИЛА(0..1)"""
import sys
from PIL import Image, ImageFilter
src, dst, k, g, a = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:6])
im = Image.open(src).convert("RGB"); w, h = im.size; p = round(h * k)
if p:
    strip = im.crop((0, 0, w, max(4, h // 200))).filter(ImageFilter.GaussianBlur(20)).resize((w, p))
    out = Image.new("RGB", (w, h + p)); out.paste(strip, (0, 0)); out.paste(im, (0, p)); im = out
H = im.size[1]; n = round(H * g)
m = Image.new("L", (1, H), 0)
for y in range(n):
    t = min(1, max(0, (n - y) / (n * .45)))
    m.putpixel((0, y), round(255 * a * t))
im.paste(Image.new("RGB", im.size, (5, 5, 5)), (0, 0), m.resize(im.size)); im.save(dst, quality=94)
