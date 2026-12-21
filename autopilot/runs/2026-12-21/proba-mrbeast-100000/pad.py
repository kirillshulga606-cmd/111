"""Тёмный отступ сверху, чтобы мастхед не резал лицо: кадр сдвигается вниз, верх = размытое отражение, уходящее в чёрный."""
from PIL import Image, ImageFilter, ImageOps
import numpy as np
P = "photos/"
def pad(src, dst, x0, x1, top, dark=0):
    im = Image.open(P + src).convert("RGB"); im = im.crop((x0, 0, x1, im.height)); w, h = im.size
    out = Image.new("RGB", (w, h + top)); out.paste(im, (0, top))
    band = 60                                   # мягкий стык
    refl = ImageOps.flip(im.crop((0, 0, w, top + band)))
    ext = Image.new("RGB", (w, top + band)); ext.paste(refl, (0, 0)); ext.paste(im.crop((0, 0, w, band)), (0, top))
    ext = ext.filter(ImageFilter.GaussianBlur(70))
    fade = np.clip(np.linspace(0, 1.15, top + band), 0, 1)[:, None, None] ** 1.3
    ext = Image.fromarray((np.asarray(ext) * fade).astype("uint8"))
    m = Image.fromarray(np.repeat(np.concatenate([np.full(top, 255), np.linspace(255, 0, band)]).astype("uint8")[:, None], w, 1))
    out.paste(ext, (0, 0), m)
    if dark:                                    # светлый верх: притемнить под мастхед
        a = np.asarray(out)[:dark]; k = np.linspace(.35, 1, dark)[:, None, None]
        out.paste(Image.fromarray((a * k).astype("uint8")), (0, 0))
    out.save(P + dst, quality=95, subsampling=0); print(dst, out.size)
pad("01-cover.jpg", "01-cover-pad.jpg", 0, 1801, 170)
pad("02-chair.jpg", "02-chair-pad.jpg", 220, 1620, 260, 380)
pad("03-studio.jpg", "03-studio-pad.jpg", 400, 1620, 110, 330)
pad("04-subscribe.jpg", "04-subscribe-pad.jpg", 0, 1400, 240, 420)
