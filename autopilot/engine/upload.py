"""Отправить готовую карусель в очередь воркера на слот по Кишинёву.

usage: python3 upload.py SPEC.json OUT_DIR "2026-12-21 09:00"
Перед отправкой сверяет фото с реестром (photo_registry.py): повтор = отказ. После отправки дописывает их в реестр.
Ключ: переменная AP_SECRET или api_key из autopilot/config.json (заголовок X-AP-Key).
Адрес воркера: AP_URL (по умолчанию из autopilot/config.json).
"""
import os, sys, json, random, urllib.request
from datetime import datetime, timedelta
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


SOUNDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "log", "sounds.json")


def pick_sound(cid):
    """Случайный звук Босса из ещё не игравших в этом круге (Босс 23.12: не повторять, вразброс, кончились = новый круг).
    Повторная загрузка той же карусели звук не меняет."""
    sounds = json.load(open(SOUNDS, encoding="utf-8")) if os.path.exists(SOUNDS) else []
    same = next((s for s in sounds if cid in s["used_in"]), None)
    if same:
        return same
    try:                                                 # новые звуки, которые Босс прислал в бот
        known = {s["id"] for s in sounds}
        low = min((s["round"] for s in sounds if not s.get("off")), default=0)
        for n in call("POST", "/api/sounds", b"{}").get("sounds", []):
            for s in sounds:                             # выключенный звук Босс прислал сам = снова в избранном
                if s["id"] == n["id"] and s.pop("off", None):
                    s["source"], s["round"] = "избранное, прислал Босс", low
            if n["id"] not in known:
                sounds.append({"id": n["id"], "title": n.get("title", ""), "author": "", "source": "избранное, прислал Босс",
                               "added": n.get("added"), "last_used": None, "used_in": [], "round": low})
        json.dump(sounds, open(SOUNDS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:
        print("новые звуки не получены:", e)
    live = [s for s in sounds if not s.get("off")]
    if not live:
        return None
    pool = [s for s in live if s["round"] == min(x["round"] for x in live)]
    recent = {s["id"] for s in sorted((s for s in live if s["last_used"]), key=lambda s: s["last_used"])[-5:]}
    return random.choice([s for s in pool if s["id"] not in recent] or pool)


def mark_sound(sound, cid, slot_iso):
    sounds = json.load(open(SOUNDS, encoding="utf-8"))
    for s in sounds:
        if s["id"] == sound["id"] and cid not in s["used_in"]:
            s["used_in"].append(cid)
            s["last_used"] = slot_iso
            s["round"] += 1
    json.dump(sounds, open(SOUNDS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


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
    # слот уже занят другой каруселью (сборка на день): не затирать её
    busy = [i for i in call("GET", "/api/state")["items"] if i.get("slot_local") == slot_local and i["id"] != cid and i.get("status") != "cancelled"]
    if busy:
        sys.exit(f"слот {slot_local} уже занят: {busy[0]['id']} ({busy[0]['status']}), не отправляю")
    total = len(spec["slides"]) + 1
    for n in range(1, total + 1):
        with open(os.path.join(out, "jpg", f"{n:02d}.jpg"), "rb") as f:
            print(call("PUT", f"/api/img?id={cid}&n={n:02d}", f.read(), "image/jpeg"))
        # полное качество для Telegram (Босс 20.12: «отправляй файлом»)
        with open(os.path.join(out, "png", f"slide-{n:02d}.png"), "rb") as f:
            print(call("PUT", f"/api/img?id={cid}&n={n:02d}&ext=png", f.read(), "image/png"))
    slot = datetime.strptime(slot_local, "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    # снятая (cancelled) карусель держит ключ этого момента, воркер ответит 409: ставим новую на секунду раньше, старую запись не трогаем
    off = {datetime.fromisoformat(i["slot"].replace("Z", "+00:00")) for i in call("GET", "/api/state")["items"] if i.get("status") == "cancelled" and i.get("slot")}
    while slot in off:
        slot -= timedelta(seconds=1)
    caption = spec.get("caption", "").strip()
    tags = " ".join(spec.get("hashtags", []))
    item = {"id": cid, "slot": slot.astimezone(ZoneInfo("UTC")).isoformat(), "n": total,
            "title": spec.get("title", "")[:89], "caption": (caption + "\n\n" + tags).strip(),
            "rubric": spec.get("rubric"), "topic": spec.get("topic"), "slot_local": slot_local, "png": True}
    sound = pick_sound(cid)
    if sound:
        item["music"] = {"id": sound["id"], "title": sound["title"], "author": sound["author"]}
    res = call("POST", "/api/queue", json.dumps(item).encode())
    print(res)
    if sound and res.get("ok"):
        mark_sound(sound, cid, item["slot"])
        print("звук:", sound["author"], "/", sound["title"])
    photo_registry.add_spec(spec_path)


if __name__ == "__main__":
    main(*sys.argv[1:4])
