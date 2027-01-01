"""Ночной разбор MY. usage:
  python3 stats.py                      снимок цифр + сводка (пишет log/db/metrics.jsonl)
  python3 stats.py --report f.json      показать отчёт; --send отправить Боссу в Telegram без звука
Telegram: только общие цифры с t.me/s (подписчики, просмотры и реакции постов), пишет log/db/tg.jsonl. Списки людей не собирать.
f.json: {"found": [...], "changed": [...], "plan": [...]} или {"error": "..."}
--file X.json: взять ответ статистики из файла (для проверки)."""
import glob, json, os, re, statistics, sys, time, urllib.request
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
        out[norm(d.get("caption"))] = {"run": os.path.relpath(os.path.dirname(f), ROOT), "title": d.get("title"), "head": d["slides"][0].get("head"),
                                   "tags": {**d.get("tags", {}), "slot": os.path.basename(os.path.dirname(f))[:4], "slides": len(d["slides"])}}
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
    lines += by_tags(ripe)
    return "\n".join(lines)

def lost(items, rs, now):
    """Воркер пишет «published», когда Zernio только принял пост. Если TikTok его потом не показал, поста нет в статистике (№020, 31.12)."""
    seen, out = {r["ours"]["run"] for r in rs if r["ours"]}, []
    runs = {norm(json.load(open(f, encoding="utf-8")).get("caption")): os.path.relpath(os.path.dirname(f), ROOT) for f in glob.glob(os.path.join(ROOT, "runs", "*", "*", "spec.json"))}
    for it in items:
        age = (now - datetime.fromisoformat(it["slot"].replace("Z", "+00:00"))).total_seconds() / 3600
        run = runs.get(norm(it.get("caption")))
        if run and 3 <= age <= 72 and it.get("status") == "published" and run not in seen:
            out.append(f"НЕ ВИДНО В TIKTOK: {run} (воркер считает вышедшей {age:.0f} ч назад). Проверить rivals.parse по embed/@my.all.about.ai")
    return out

def by_tags(rs):
    """Что реально тянет: медианы по меткам каруселей (только посты старше 48 ч)."""
    out = []
    for tag in ("hook", "format", "media", "slot", "slides"):
        groups = {}
        for r in rs:
            v = (r.get("ours") or {}).get("tags", {}).get(tag)
            if v is not None:
                groups.setdefault(v, []).append(r["m"])
        if len(groups) > 1:
            out.append(f"по метке {tag}: " + "; ".join(
                f"{v} (постов {len(g)}): " + ", ".join(f"{k} {statistics.median([m.get(k, 0) for m in g]):.3g}" for k in ("views", "saves", "shares", "completionRate"))
                for v, g in sorted(groups.items(), key=lambda x: str(x[0]))))
    return out

TG = os.path.join(ROOT, "log", "db", "tg.jsonl")

def num(x):
    x = x.strip().replace(" ", "")
    return int(float(x[:-1]) * {"K": 1000, "M": 10**6}[x[-1]]) if x[-1:] in ("K", "M") else int(x or 0)

def tg_parse(page, now):
    m = re.search(r'counter_value">([^<]+)</span>\s*<span class="counter_type">subscriber', page)
    if not m:
        return None  # разметка изменилась или канал не открылся: цифры не выдумываем
    posts = []
    for block in page.split('data-post="')[1:]:
        v = re.search(r'message_views">([^<]+)<', block); d = re.search(r'<time datetime="([^"]+)"', block)
        if v and d:
            reacts = re.findall(r'<span class="tgme_reaction[^"]*">(?:(?!</span>).)*?(?:</(?:i|tg-emoji)>)\s*([\d.KM]+)</span>', block, re.S)
            age = (now - datetime.fromisoformat(d.group(1))).total_seconds() / 3600
            posts.append({"id": block.split('"')[0], "published": d.group(1), "age_h": round(age, 1), "views": num(v.group(1)), "reactions": sum(map(num, reacts))})
    return {"subscribers": num(m.group(1)), "posts": posts}

def tg_snapshot(now):
    r = urllib.request.Request("https://t.me/s/MY_about_AI", headers={"user-agent": "Mozilla/5.0"})
    d = None
    for i in range(3):          # страница иногда приходит без цифр (31.12), со второго раза открывается
        time.sleep(3 * i)
        d = tg_parse(urllib.request.urlopen(r, timeout=60).read().decode(), now)
        if d:
            break
    if not d:
        return "Telegram: цифры прочитать не получилось"
    os.makedirs(os.path.dirname(TG), exist_ok=True)
    with open(TG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"at": now.isoformat(), **d}) + "\n")
    return tg_summary()

def tg_summary():
    if not os.path.exists(TG):
        return ""
    h = [json.loads(l) for l in open(TG, encoding="utf-8")]
    last, now = h[-1], datetime.fromisoformat(h[-1]["at"])
    def ago(days):  # ближайший снимок не моложе days суток (с запасом 3 ч)
        old = [x for x in h if (now - datetime.fromisoformat(x["at"])).total_seconds() >= days * 86400 - 3 * 3600]
        return f"{last['subscribers'] - old[-1]['subscribers']:+d}" if old else "нет данных"
    fresh = [p["views"] for p in last["posts"] if 24 <= p["age_h"] <= 168]
    out = f"Telegram: {last['subscribers']} подписчиков, за сутки {ago(1)}, за неделю {ago(7)}"
    if fresh:
        med = statistics.median(fresh)
        out += f". Пост за неделю: медиана {med:g} просмотров ({med / max(last['subscribers'], 1):.0%} подписчиков), реакций всего {sum(p['reactions'] for p in last['posts'] if p['age_h'] <= 168)}"
    return out

def report(f, send):
    d = json.load(open(f, encoding="utf-8"))
    day = datetime.now().strftime("%d.%m")
    if d.get("error"):
        text = f"MY, разбор {day}\nНе получилось: {d['error']}"
    else:
        # Босс 27.12: в отчёте только находки и решения, без цифр
        parts = [f"MY, разбор {day}"]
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
        if "--file" not in sys.argv:
            print("\n".join(lost(call("/api/state")["items"], rs, now)) or "все карусели за 3 дня видны в TikTok")
            print(tg_snapshot(now))
