"""Обложка-коллаж из 4 кадров и тёмный отступ сверху под мастхед. Только кроп реальных фото."""
import os
from PIL import Image, ImageFilter
S = "/mnt/project-files/photostock/"; O = os.path.dirname(os.path.abspath(__file__)) + "/"
def load(p): return Image.open(S + p + ".jpg").convert("RGB")
def pad(im, h):
    if h <= 0: return im
    w = im.width
    top = im.crop((0, 0, w, 60)).resize((w, h + 60)).filter(ImageFilter.GaussianBlur(40))
    out = Image.new("RGB", (w, im.height + h)); out.paste(im, (0, h)); out.paste(top.crop((0, 0, w, h)), (0, 0))
    m = Image.linear_gradient("L").rotate(180).resize((w, 60))
    out.paste(top.crop((0, h, w, h + 60)), (0, h), m)
    return out
def dark(im, h):
    """плавное затемнение верхних h px, чтобы мастхед читался"""
    m = Image.linear_gradient("L").rotate(180).point(lambda v: min(225, int(v * 1.6))).resize((im.width, h))
    im.paste((6, 6, 6), (0, 0, im.width, h), m)
    return im
# обложка: (файл, x центра лица, y центра лица, ширина кропа)
C = [("musk/02", 1115, 560, 640), ("altman/04", 815, 420, 760), ("dorsey/05", 815, 800, 1000), ("kalanick/02", 1165, 480, 760)]
W, H, FY = 540, 1640, 820
cov = Image.new("RGB", (2160, 2200), (6, 6, 6))
for i, (p, x, y, cw) in enumerate(C):
    k = W / cw; im = load(p); x0 = int(x - cw / 2)
    im = im.crop((x0, 0, x0 + cw, im.height)).resize((W, int(im.height * k)), Image.LANCZOS)
    d = FY - int(y * k)
    im = pad(im, d) if d > 0 else im.crop((0, -d, W, im.height))
    cov.paste(im.crop((0, 0, W, min(H, im.height))), (i * W, 0))
    if i: cov.paste((6, 6, 6), (i * W - 4, 0, i * W + 4, 2200))
cov = dark(cov, 620)
cov.save(O + "01-cover.jpg", quality=93)
pad(load("musk/07").crop((200, 0, 1800, 1500)), 260).save(O + "02-musk.jpg", quality=93)
dark(pad(load("dorsey/02").crop((250, 0, 1850, 1600)), 230), 330).save(O + "03-dorsey.jpg", quality=93)
dark(pad(load("kalanick/04").crop((420, 0, 1900, 1400)), 260), 420).save(O + "04-kalanick.jpg", quality=93)
load("altman/02").save(O + "05-altman.jpg", quality=93)
