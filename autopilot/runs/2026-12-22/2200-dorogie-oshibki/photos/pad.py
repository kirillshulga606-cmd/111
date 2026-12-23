"""Добавляет сверху поле из размытого верхнего края, чтобы лицо было ниже шапки слайда.
usage: pad.py ВХОД ВЫХОД ДОЛЯ_ВЫСОТЫ"""
import sys
from PIL import Image, ImageFilter
src, dst, k = sys.argv[1], sys.argv[2], float(sys.argv[3])
im = Image.open(src).convert("RGB"); w, h = im.size; p = round(h * k)
strip = im.crop((0, 0, w, max(4, h // 200))).filter(ImageFilter.GaussianBlur(20)).resize((w, p))
out = Image.new("RGB", (w, h + p)); out.paste(strip, (0, 0)); out.paste(im, (0, p)); out.save(dst, quality=94)
