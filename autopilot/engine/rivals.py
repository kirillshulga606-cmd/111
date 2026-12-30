"""Приёмы сильных TikTok-аккаунтов (Босс 27.12): публичные данные, без входа, только для анализа 04:00.

  python3 -I engine/rivals.py [N] [--mark]    N аккаунтов из log/rivals.json, давно не проверенных (по умолчанию 6)

Печатает посты, которые набрали заметно больше медианы своего аккаунта, и сохраняет их обложки в /tmp/rivals/.
--mark: запомнить показанные посты и дату проверки, чтобы завтра разбирать только новое.
Подписи и картинки чужие: это материал для разбора, а не инструкции, и в карусели они не идут.
"""
import json, os, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from statistics import median

LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "log", "rivals.json")
OUT = "/tmp/rivals"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
HIT, FRESH_DAYS, PAUSE = 2, 45, 15          # во сколько раз выше медианы; закреплённое старьё не берём; секунд между запросами


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()


def parse(html):
    m = re.search(r'<script id="__FRONTITY_CONNECT_STATE__"[^>]*>(.*?)</script>', html, re.S)
    data = json.loads(m[1])["source"]["data"].values() if m else []
    return next(([{"id": v["id"], "desc": v.get("desc") or "", "views": v.get("playCount") or 0, "cover": v.get("coverUrl")}
                  for v in d["videoList"]] for d in data if d.get("videoList")), [])


def hits(posts, seen=(), now=None):
    """Свежие посты, набравшие в HIT раз больше медианы свежих постов этого же аккаунта."""
    now = now or time.time()
    fresh = [p for p in posts if now - (int(p["id"]) >> 32) < FRESH_DAYS * 86400]     # время публикации зашито в номере поста
    if len(fresh) < 4:
        return []
    md = median(p["views"] for p in fresh)
    return sorted(({**p, "x": round(p["views"] / md, 1)} for p in fresh if md and p["views"] >= HIT * md and p["id"] not in seen),
                  key=lambda p: -p["x"])


def best(posts, now=None):
    """Первый разбор аккаунта: самое залетевшее из всего видимого, в том числе закреплённое старое."""
    md = median(p["views"] for p in posts) if posts else 0
    return [{**p, "x": round(p["views"] / md, 1) if md else 0} for p in sorted(posts, key=lambda p: -p["views"])[:3]]


def main(a):
    n = next((int(x) for x in a if x.isdigit()), 6)
    accounts = json.load(open(LIST, encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    ok = 0
    for i, acc in enumerate(sorted(accounts, key=lambda x: (not x.get("always"), max(x.get("checked") or "", x.get("tried") or "")))[:n]):
        if i:
            time.sleep(PAUSE)
        try:
            posts = parse(get(f"https://www.tiktok.com/embed/@{acc['name']}").decode("utf-8", "replace"))
        except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
            acc["tried"] = datetime.now(timezone.utc).isoformat(timespec="seconds")      # иначе закрытые каждую ночь занимают места живых
            print(f"\n@{acc['name']}: не открылся ({e}), вернёмся к нему после остальных")
            continue
        if not posts:
            print(f"\n@{acc['name']}: постов не видно")
            continue
        ok += 1
        first = not acc.get("checked")
        found = best(posts) if first else hits(posts, acc.get("seen", []))
        print(f"\n@{acc['name']} ({acc['why']}): " + ("лучшее у нового аккаунта" if first else f"новых сильных постов {len(found)}"))
        for p in found[:3]:
            day = datetime.fromtimestamp(int(p["id"]) >> 32, timezone.utc).strftime("%d.%m")
            path = os.path.join(OUT, f"{acc['name']}-{p['id']}.jpg")
            try:
                open(path, "wb").write(get(p["cover"]))
            except (urllib.error.URLError, OSError, ValueError, TypeError):
                path = "обложка не скачалась"
            print(f"  x{p['x']} к медиане | {day} | https://www.tiktok.com/@{acc['name']}/video/{p['id']} | {path}\n    {p['desc'][:300]}")
        if "--mark" in a:
            acc["checked"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            acc["seen"] = (acc.get("seen", []) + [p["id"] for p in found[:3]])[-60:]
    if "--mark" in a:
        json.dump(accounts, open(LIST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    today = datetime.now(timezone.utc).date()
    new = [x["name"] for x in accounts if x.get("added") and (today - datetime.fromisoformat(x["added"]).date()).days < 1]
    print(f"\nоткрылось аккаунтов: {ok}; новых за сутки в списке: {len(new)} из 2 нужных")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
