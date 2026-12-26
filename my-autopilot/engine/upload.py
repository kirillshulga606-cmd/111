"""Поставить готовую карусель MY в очередь на слот по Кишинёву.
usage: python3 upload.py SPEC.json OUT_DIR "2026-12-27 13:00"   (AP_URL меняет адрес воркера)
Отказывает, если: есть замечания рендера, ссылок нет в Telegram, картинка или сайт уже были."""
import hashlib, json, os, sys, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo
import tg_check

HERE = os.path.dirname(os.path.abspath(__file__))
USED = os.path.join(HERE, "..", "log", "used.json")
KEY = open("/mnt/project-files/my/autopilot/api-key.txt").read().strip()

def call(method, path, data, ctype="application/json"):
    r = urllib.request.Request(os.environ.get("AP_URL", "https://my-autopilot.vesch-ua.workers.dev").rstrip("/") + path, data=data, method=method,
                               headers={"content-type": ctype, "x-ap-key": KEY, "user-agent": "my-autopilot/1.0"})
    return json.loads(urllib.request.urlopen(r, timeout=60).read())

def main(spec_path, out, slot_local):
    spec = json.load(open(spec_path, encoding="utf-8"))
    if not json.load(open(os.path.join(out, "report.json")))["ok"]:
        sys.exit("рендер не прошёл проверку")
    links = spec.get("tg_links") or []
    bad = tg_check.missing(links)
    if not links or bad:
        sys.exit("не отправляю, нет в Telegram: " + ", ".join(bad or ["tg_links пуст"]))
    used = json.load(open(USED)) if os.path.exists(USED) else {"ids": [], "images": []}
    base = os.path.dirname(os.path.abspath(spec_path))
    photos = [os.path.join(base, "photos", s["photo"]) for s in spec["slides"] if s.get("photo")]
    hashes = [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in photos]
    cid = spec["id"]
    if cid in used["ids"] or set(hashes) & set(used["images"]):
        sys.exit("такая карусель или картинка уже была")
    jpgs = sorted(f for f in os.listdir(os.path.join(out, "jpg")) if f.endswith(".jpg"))
    for i, f in enumerate(jpgs, 1):
        call("PUT", f"/api/img?id={cid}&n={i:02d}", open(os.path.join(out, "jpg", f), "rb").read(), "image/jpeg")
    slot = datetime.strptime(slot_local, "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("Europe/Chisinau")).astimezone(ZoneInfo("UTC"))
    item = {"id": cid, "slot": slot.isoformat(), "n": len(jpgs), "title": spec.get("title", ""), "caption": spec.get("caption", "")}
    print(call("POST", "/api/queue", json.dumps(item).encode()))
    used["ids"].append(cid)
    used["images"] += hashes
    json.dump(used, open(USED, "w"), indent=1)

if __name__ == "__main__":
    main(*sys.argv[1:4])
