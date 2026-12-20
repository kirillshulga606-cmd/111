#!/usr/bin/env python3
"""Поиск реальных фото героя через Bing Картинки (без капчи; если Bing покажет проверку, НЕ обходить).
python3 find_photos.py "Evan Spiegel Snapchat stage" OUT_DIR [N=12] [MIN=1600]
Качает до N картинок шириной/высотой >= MIN, пишет OUT_DIR/SOURCES.txt и OUT_DIR/sheet.jpg (контакт-лист с номерами).
Дальше смотри sheet.jpg глазами и выбирай кадры (живые, резкие, герой в обстановке)."""
import sys, os, re, html, urllib.parse, urllib.request, io
from PIL import Image, ImageDraw
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
q, out = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 12
MIN = int(sys.argv[4]) if len(sys.argv) > 4 else 1600
os.makedirs(out, exist_ok=True)
def get(u, t=25):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=t).read()
seen, urls = set(), []
for first in (0, 35, 70):
    page = html.unescape(get("https://www.bing.com/images/async?" + urllib.parse.urlencode(
        {"q": q, "first": first, "count": 35, "qft": "+filterui:imagesize-wallpaper"})).decode("utf-8", "ignore"))
    for m in re.finditer(r'"murl":"([^"]+)"', page):
        u = m.group(1)
        if u not in seen and not re.search(r"lookaside\.|instagram|tiktok|pinimg\.com/(236|474)x", u):
            seen.add(u); urls.append(u)
got, src = [], []
for u in urls:
    if len(got) >= N: break
    try:
        b = get(u, 20); im = Image.open(io.BytesIO(b)); im.load()
        if max(im.size) < MIN or im.mode not in ("RGB", "L", "CMYK", "P", "RGBA"): continue
        im = im.convert("RGB")
        if max(im.size) > 3200: im.thumbnail((3200, 3200))
        n = f"{len(got)+1:02d}"; im.save(f"{out}/{n}.jpg", quality=93)
        got.append((n, im.size)); src.append(f"{n} {im.size[0]}x{im.size[1]} {u}")
    except Exception:
        continue
open(f"{out}/SOURCES.txt", "w").write("\n".join(src) + "\n")
W = 400; cols = 4; rows = max(1, (len(got) + cols - 1) // cols)
sheet = Image.new("RGB", (W * cols, W * rows), (20, 20, 20)); d = ImageDraw.Draw(sheet)
for i, (n, sz) in enumerate(got):
    im = Image.open(f"{out}/{n}.jpg"); im.thumbnail((W, W)); x, y = (i % cols) * W, (i // cols) * W
    sheet.paste(im, (x, y)); d.rectangle([x, y, x + 120, y + 26], fill=(0, 0, 0)); d.text((x + 4, y + 6), f"{n} {sz[0]}x{sz[1]}", fill=(255, 255, 0))
sheet.save(f"{out}/sheet.jpg", quality=85)
print(f"{len(got)} photos from {len(urls)} candidates -> {out}/sheet.jpg")
