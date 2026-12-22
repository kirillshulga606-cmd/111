"""Отправить готовую карусель в очередь воркера на слот по Кишинёву.

usage: python3 upload.py SPEC.json OUT_DIR "2026-12-21 09:00"
Перед отправкой сверяет фото с реестром (photo_registry.py): повтор = отказ. После отправки дописывает их в реестр.
Ключ: переменная AP_SECRET или api_key из autopilot/config.json (заголовок X-AP-Key).
Адрес воркера: AP_URL (по умолчанию из autopilot/config.json).
"""
import os, sys, json, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

import brain
import photo_registry

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "..", "config.json")))
BASE = os.environ.get("AP_URL", CFG["worker_url"]).rstrip("/")
TZ = ZoneInfo(CFG.get("timezone", "Europe/Chisinau"))


def call(method, path, data=None, ctype="application/json"):
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"content-type": ctype, "user-agent": "molodoy-autopilot/1.0"})
    key = os.environ.get("AP_SECRET") or CFG.get("api_key")
    if key:
        req.add_header("x-ap-key", key)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def main(spec_path, out, slot_local):
    spec = json.load(open(spec_path))
    rep = json.load(open(os.path.join(out, "report.json")))
    if not rep["ok"]:
        sys.exit("карусель не прошла проверку зоны, не отправляю")
    bad = brain.problems(spec)
    if bad:
        sys.exit("нет маркетинговой разметки, не отправляю (см. PLAYBOOK, раздел «Память»):\n" + "\n".join(bad))
    # Босс 22.12: ни одного фото, которое уже было в любом выпуске
    if photo_registry.check_spec(spec_path):
        sys.exit("в карусели есть уже использованные фото, не отправляю: замени кадры и собери заново")
    cid = spec["id"]
    total = len(spec["slides"]) + 1
    for n in range(1, total + 1):
        with open(os.path.join(out, "jpg", f"{n:02d}.jpg"), "rb") as f:
            print(call("PUT", f"/api/img?id={cid}&n={n:02d}", f.read(), "image/jpeg"))
        # полное качество для Telegram (Босс 20.12: «отправляй файлом»)
        with open(os.path.join(out, "png", f"slide-{n:02d}.png"), "rb") as f:
            print(call("PUT", f"/api/img?id={cid}&n={n:02d}&ext=png", f.read(), "image/png"))
    slot = datetime.strptime(slot_local, "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    caption = spec.get("caption", "").strip()
    tags = " ".join(spec.get("hashtags", []))
    item = {"id": cid, "slot": slot.astimezone(ZoneInfo("UTC")).isoformat(), "n": total,
            "title": spec.get("title", "")[:89], "caption": (caption + "\n\n" + tags).strip(),
            "rubric": spec.get("rubric"), "topic": spec.get("topic"), "slot_local": slot_local, "png": True}
    print(call("POST", "/api/queue", json.dumps(item).encode()))
    photo_registry.add_spec(spec_path)


if __name__ == "__main__":
    main(*sys.argv[1:4])
