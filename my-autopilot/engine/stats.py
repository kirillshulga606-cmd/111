"""Ночной разбор MY. usage:
  python3 stats.py                      снимок цифр + сводка (пишет log/db/metrics.jsonl)
  python3 stats.py --report f.json      показать отчёт; --send отправить Боссу в Telegram без звука
f.json: {"found": [...], "changed": [...], "plan": [...]} или {"error": "..."}
--file X.json: взять ответ статистики из файла (для проверки)."""
import glob, json, os, re, statistics, sys, urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
URL = os.environ.get("AP_URL", "https://my-autopilot.vesch-ua.workers.dev")
DB = os.path.join(ROOT, "log", "db", "metrics.jsonl")

def call(path, data=None):
    key = open("/mnt/project-files/my/autopilot/api-key.txt").read().strip()
    r = urllib.request.Request(URL + path, data=data, headers={"x-ap-key": key, "content-type": "application/json", "user-agent": "my-autopilot/1.0"})
    return json.loads(urllib.request.urlopen(r, timeout=90).read())

def fetch():
    posts, page = [], 1
    while True:
        j = call(f"/api/stats?page={page}")
        posts += j.get("posts") or []
        if page >= (j.get("pagination") or {}).get("pages", 1):
            return posts
        page += 1

norm = lambda t: re.sub(r"\W+", "", (t or "").lower())[:40]

def ours():
    out = {}
    for f in glob.glob(os.path.join(ROOT, "runs", "*", "*", "spec.json")):
        d = json.load(open(f, encoding="utf-8"))
        out[norm(d.get("caption"))] = {"run": os.path.relpath(os.path.dirname(f), ROOT), "title": d.get("title"), "head": d["slides"][0].get("head")}
    return out

def rows(posts, now):
    mine, out = ours(), []
    for p in posts:
        a = dict(p.get("analytics") or {})
        for pl in p.get("platforms") or []:
            a = a or dict(pl.get("analytics") or {})
        when = p.get("publishedAt") or p.get("createdAt")
        age = (now - datetime.fromisoformat(when.replace("Z", "+00:00"))).total_seconds() / 3600 if when else None
        m = mine.get(norm(p.get("content")))
        out.append({"id": p.get("_id") or p.get("platformPostId"), "published": when, "age_h": round(age, 1) if age is not None else None,
                    "url": p.get("platformPostUrl"), "caption": (p.get("content") or "")[:80], "ours": m,
                    "m": {k: v for k, v in a.items() if isinstance(v, (int, float))}})
    return out

def summary(rs):
    lines = [f"постов на аккаунте: {len(rs)}, наших: {sum(1 for r in rs if r['ours'])}"]
    ripe = [r for r in rs if (r["age_h"] or 0) >= 48]
    base = ripe or rs
    keys = sorted({k for r in base for k in r["m"]})
    med = {k: statistics.median([r["m"].get(k, 0) for r in base]) for k in keys}
    avg = {k: statistics.mean([r["m"].get(k, 0) for r in base]) for k in keys}
    lines.append(("средние по постам старше 48 ч" if ripe else "ПРЕДВАРИТЕЛЬНО, постов старше 48 ч нет") + ": " + ", ".join(f"{k} {avg[k]:.3g} (медиана {med[k]:.3g})" for k in keys))
    for r in sorted((r for r in rs if r["ours"]), key=lambda r: -r["m"].get("views", 0)):
        rel = f"x{r['m'].get('views', 0) / med['views']:.2f} к медиане" if med.get("views") else ""
        lines.append(f"{r['ours']['run']} | {r['age_h']} ч | {rel} | " + " ".join(f"{k}={v:.3g}" for k, v in r["m"].items()) + ("" if (r["age_h"] or 0) >= 48 else " | предварительно"))
    return "\n".join(lines)

def report(f, send):
    d = json.load(open(f, encoding="utf-8"))
    day = datetime.now().strftime("%d.%m")
    if d.get("error"):
        text = f"MY, разбор {day}\nНе получилось: {d['error']}"
    else:
        rs = json.loads(open(DB, encoding="utf-8").read().splitlines()[-1])["posts"]
        mine = sorted((r for r in rs if r["ours"]), key=lambda r: -r["m"].get("views", 0))
        name = lambda r: f"{r['ours']['title']}: {r['m'].get('views', 0):g} просмотров"
        parts = [f"MY, разбор {day}. Моих каруселей в статистике: {len(mine)}"]
        if mine:
            parts.append("Лучшие:\n" + "\n".join(name(r) for r in mine[:3]))
        if len(mine) > 3:
            parts.append("Слабые:\n" + "\n".join(name(r) for r in mine[-2:]))
        for k, t in (("found", "Что выявлено"), ("changed", "Что изменено"), ("plan", "Что проверяем")):
            if d.get(k):
                parts.append(t + ":\n" + "\n".join("• " + x for x in d[k]))
        text = "\n\n".join(parts)
    print(text)
    if send:
        r = call("/api/notify", json.dumps({"text": text, "silent": True}).encode())
        print("ОТПРАВЛЕНО" if r.get("ok") else f"НЕ ОТПРАВЛЕНО: {r.get('description')}")

if __name__ == "__main__":
    if "--report" in sys.argv:
        report(sys.argv[sys.argv.index("--report") + 1], "--send" in sys.argv)
    else:
        now = datetime.now(timezone.utc)
        posts = json.load(open(sys.argv[sys.argv.index("--file") + 1]))["posts"] if "--file" in sys.argv else fetch()
        rs = rows(posts, now)
        os.makedirs(os.path.dirname(DB), exist_ok=True)
        with open(DB, "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": now.isoformat(), "posts": rs}, ensure_ascii=False) + "\n")
        print(summary(rs) if rs else "постов в статистике пока нет")
