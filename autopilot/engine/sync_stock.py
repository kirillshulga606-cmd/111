#!/usr/bin/env python3
"""Копирует запас фото из KV воркера (src-<slug>/NN.jpg, живёт 5 дней) в постоянную папку /mnt/project-files/photostock/<slug>/ + sheet.jpg.
python3 sync_stock.py slug [slug ...]"""
import sys, os, urllib.request, io
from PIL import Image, ImageDraw
W = "https://molodoy-autopilot.vesch-ua.workers.dev"
B = "/mnt/project-files/photostock"
for s in sys.argv[1:]:
    d = f"{B}/{s}"; os.makedirs(d, exist_ok=True); got = []
    for n in range(1, 13):
        try:
            b = urllib.request.urlopen(urllib.request.Request(f"{W}/m/src-{s}/{n:02d}.jpg", headers={"User-Agent": "molodoy-autopilot/1.0"}), timeout=30).read()
            im = Image.open(io.BytesIO(b)); im.load()
        except Exception:
            continue
        open(f"{d}/{n:02d}.jpg", "wb").write(b); got.append((n, im.size))
    if not got: print(s, 0); continue
    T = 360; cols = 4; rows = (len(got) + 3) // 4
    sh = Image.new("RGB", (T * cols, T * rows), (20, 20, 20)); dr = ImageDraw.Draw(sh)
    for i, (n, sz) in enumerate(got):
        im = Image.open(f"{d}/{n:02d}.jpg"); im.thumbnail((T, T)); x, y = (i % cols) * T, (i // cols) * T
        sh.paste(im, (x, y)); dr.text((x + 4, y + 4), f"{n:02d} {sz[0]}x{sz[1]}", fill=(255, 255, 0))
    sh.save(f"{d}/sheet.jpg", quality=80); print(s, len(got))
