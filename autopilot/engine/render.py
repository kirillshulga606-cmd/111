"""Рендер карусели автопилота с автоподгонкой под безопасную зону.

usage: python3 render.py SPEC.json OUT_DIR
Пишет OUT_DIR/png/slide-0N.png (2160x3840, архив), OUT_DIR/jpg/0N.jpg (1080x1920, для TikTok),
OUT_DIR/contact.jpg (контакт-лист для проверки глазами) и OUT_DIR/report.json.
Код выхода 1, если какой-то слайд так и не влез (тогда карусель не публикуем).
"""
import os, sys, json, subprocess, shutil, tempfile, re
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen6, cover

CHROME = shutil.which("google-chrome") or shutil.which("chromium") or "/opt/pw-browsers/chromium"
BASE = [CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
        "--allow-file-access-from-files", "--virtual-time-budget=4000"]


def check(html):
    r = subprocess.run(BASE + ["--window-size=1080,1920", "--dump-dom", "file://" + html],
                       capture_output=True, text=True, timeout=120)
    m = re.search(r"<title>([^<]*)", r.stdout)
    return m.group(1) if m else "BAD no-title"


def shot(html, png):
    subprocess.run(BASE + ["--force-device-scale-factor=2", "--window-size=1080,1920",
                           "--screenshot=" + png, "file://" + html], capture_output=True, timeout=120)


def main(spec_path, out):
    spec = json.load(open(spec_path))
    spec.setdefault("photos_dir", os.path.join(os.path.dirname(os.path.abspath(spec_path)), "photos"))
    if spec["slides"][0].get("faces"):                   # Босс 23.12: все герои вместе на обложке
        cover.build(spec, spec["photos_dir"])
    tmp = tempfile.mkdtemp(prefix="ap-html-")
    ov, status, total = {}, {}, len(spec["slides"]) + 1
    for attempt in range(14):
        gen6.build(spec, tmp, ov)
        bad = []
        for n in range(1, total + 1):
            t = check(os.path.join(tmp, f"{n:02d}.html"))
            status[n] = t
            if t != "OK":
                bad.append(n)
        if not bad:
            break
        for n in bad:
            if "IMG_MISSING" in status[n]:
                continue
            s = spec["slides"][n - 1] if n < total else {}
            o = ov.setdefault(str(n), {})
            top = o.get("top", s.get("top", 330 if n == 1 else 400))
            if "H1_WIDE" in status[n]:                     # строка заголовка шире безопасной зоны: только шрифт
                o["head_size"] = o.get("head_size", s.get("head_size", 62 if n == 1 else 70)) - 4
            elif top > 140:
                o["top"] = max(120, top - 70)
            else:
                o["head_size"] = o.get("head_size", s.get("head_size", 62 if n == 1 else 70)) - 4
                o["body_size"] = max(32, o.get("body_size", s.get("body_size", 38 if n == 1 else 36)) - 1)
                o["big_size"] = max(90, o.get("big_size", s.get("big_size", 130)) - 10)
        if all("IMG_MISSING" in status[n] for n in bad):
            break
    os.makedirs(os.path.join(out, "png"), exist_ok=True)
    os.makedirs(os.path.join(out, "jpg"), exist_ok=True)
    thumbs = []
    for n in range(1, total + 1):
        png = os.path.join(out, "png", f"slide-{n:02d}.png")
        shot(os.path.join(tmp, f"{n:02d}.html"), png)
        im = Image.open(png).convert("RGB")
        assert im.size == (2160, 3840), f"slide {n}: size {im.size}"
        im.resize((1080, 1920), Image.LANCZOS).save(os.path.join(out, "jpg", f"{n:02d}.jpg"), quality=92, subsampling=0)
        thumbs.append(im.resize((360, 640)))
    sheet = Image.new("RGB", (368 * total + 12, 660), (30, 30, 30))
    for i, t in enumerate(thumbs):
        sheet.paste(t, (10 + i * 368, 10))
    sheet.save(os.path.join(out, "contact.jpg"), quality=85)
    ok = all(v == "OK" for v in status.values())
    json.dump({"ok": ok, "status": status, "overrides": ov}, open(os.path.join(out, "report.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps({"ok": ok, "status": status, "overrides": ov}, ensure_ascii=False))
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
