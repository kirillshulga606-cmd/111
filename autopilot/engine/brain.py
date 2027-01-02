"""Память и аналитика автопилота: база каруселей, история цифр, сравнение с аккаунтом, отчёт в Telegram.

Команды (из папки autopilot/):
  python3 engine/brain.py sync                      карусели из runs/ + статусы отправки из воркера -> log/db/posts.json
  python3 engine/brain.py ingest ROWS.json [SRC.json] [--at ISO] [--total-views N]
                                                    строки Windsor.ai -> новый снимок в log/db/metrics.csv (старые не меняются)
  python3 engine/brain.py stats                     сравнение каруселей автопилота со всем аккаунтом -> log/db/latest.json
  python3 engine/brain.py brief                     что применять в следующей карусели (читают слотовые задачи)
  python3 engine/brain.py check SPEC.json           есть ли у карусели маркетинговая разметка meta
  python3 engine/brain.py note NOTE.json            сохранить разбор карусели в log/db/analysis.jsonl
  python3 engine/brain.py report FINDINGS.json [--send]   отчёт Боссу словами, без цифр (Босс 27.12)

Правила Босса 22.12.2026: разбираем только карусели автопилота, сравниваем со средним и медианой всего
аккаунта, учитываем возраст поста, историю не перезаписываем, отсутствующие цифры не выдумываем.
"""
import csv, glob, json, os, re, sys, urllib.request
from datetime import datetime, timedelta, timezone
from statistics import mean, median
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cover
ROOT = os.path.dirname(HERE)
DB = os.environ.get("AP_DB", os.path.join(ROOT, "log", "db"))
CFG = json.load(open(os.path.join(ROOT, "config.json")))
TZ = ZoneInfo(CFG.get("timezone", "Europe/Chisinau"))
POSTS, METRICS = os.path.join(DB, "posts.json"), os.path.join(DB, "metrics.csv")
KNOW, NOTES, LATEST = (os.path.join(DB, n) for n in ("knowledge.json", "analysis.jsonl", "latest.json"))

HOOKS = ["curiosity_gap", "open_loop", "pattern_interrupt", "emotional", "contrarian", "fomo",
         "specificity", "authority", "relatable", "provocation"]
STRUCTURES = ["checklist", "mistakes", "before_after", "podborka", "story", "advice", "company", "comparison", "other"]
GOALS = ["save", "share", "comment", "follow"]
# поле снимка -> поле Windsor.ai
WIN = {"views": "video_views_count", "reach": "video_reach", "likes": "video_likes", "comments": "video_comments",
       "shares": "video_shares", "saves": "video_favorites", "avg_watch_s": "video_average_time_watched",
       "total_watch_s": "video_total_time_watched", "full_rate": "video_full_watched_rate",
       "new_followers": "video_new_followers", "profile_views": "video_profile_views"}
SRC = {"For You": "src_for_you", "Personal Profile": "src_profile", "Search": "src_search", "Follow": "src_follow",
       "Direct Message": "src_dm", "Sound": "src_sound", "Others": "src_other"}
COLS = ["snapshot_at", "video_id", "created_at", "kind"] + list(WIN) + list(SRC.values())
COUNTS = ["views", "reach", "likes", "comments", "shares", "saves", "new_followers"]      # растут с возрастом поста
RATES = ["like_rate", "comment_rate", "share_rate", "save_rate", "follow_rate", "avg_watch_s", "full_rate"]
NAMES = {"views": "просмотры", "reach": "охват", "likes": "лайки", "comments": "комментарии", "shares": "репосты",
         "saves": "сохранения", "new_followers": "новые подписчики", "like_rate": "доля лайков",
         "comment_rate": "доля комментариев", "share_rate": "доля репостов", "save_rate": "доля сохранений",
         "follow_rate": "подписки с просмотров", "avg_watch_s": "время просмотра", "full_rate": "досмотры"}
# формула «3 миллиардера…» в начале заголовка: не чаще одной в день (R21)
GROUP = re.compile(r"^\s*\d+\s+(\w+\s+)?(миллиардер|миллионер|предпринимател|основател|богач|знаменитост|звезд|звёзд)", re.I)
NEW_SLOT = "1700"   # слот, где тема всегда новая для канала (R22)
MIN_PEERS = 5      # меньше постов такого же возраста -> сравнение только предварительное


def load(p, default):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def ts(s):
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)      # Windsor отдаёт время в UTC без пояса


def norm(s):
    return re.sub(r"[^0-9a-zа-я]+", "", (s or "").lower().replace("ё", "е"))


def plain(h):
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (h or "").replace("|", " "))).strip()
    return re.sub(r"\s+([.,!?:;…])", r"\1", t)


def api(method, path, body=None):
    req = urllib.request.Request(CFG["worker_url"].rstrip("/") + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"content-type": "application/json", "user-agent": "molodoy-autopilot/1.0",
                                          "x-ap-key": os.environ.get("AP_SECRET") or CFG.get("api_key", "")})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


# ── база каруселей ───────────────────────────────────────────
def spec_record(spec):
    slides = [{"n": i, "head": plain(s.get("head")), "text": [plain(p) for p in s.get("paras", [])],
               "big": plain(s.get("big")), "quote": plain(s.get("quote")), "label": plain(s.get("label")),
               "hook": plain(s.get("hook"))} for i, s in enumerate(spec["slides"], 1)]
    fin = spec.get("final") or {}
    slides.append({"n": len(slides) + 1, "final": True, "head": plain(fin.get("head")) or "Хочешь научиться создавать такие же AI-видео?",
                   "text": [plain(fin["text"])] if fin.get("text") else []})
    return {"issue": spec.get("issue"), "rubric": spec.get("rubric"), "topic": spec.get("topic"),
            "caption": spec.get("caption"), "hashtags": spec.get("hashtags"), "headline": slides[0]["head"],
            "n_slides": len(slides), "words": sum(len(" ".join([s["head"], *s["text"]]).split()) for s in slides),
            "slides": slides}


def sync(state=None):
    posts = load(POSTS, {})
    for f in sorted(glob.glob(os.path.join(ROOT, "runs", "*", "*", "spec.json"))):
        spec = json.load(open(f, encoding="utf-8"))
        p = posts.setdefault(spec["id"], {})
        p.update(spec_record(spec), run=os.path.relpath(os.path.dirname(f), ROOT))
        if spec.get("meta"):
            p["meta"] = spec["meta"]
    if state is None:
        try:
            state = api("GET", "/api/state")
        except Exception as e:                       # база важнее статусов: без воркера просто не обновим их
            print("воркер недоступен, статусы отправки не обновлены:", e)
            state = {"items": []}
    for it in state.get("items", []):
        if it["id"] in posts:
            posts[it["id"]].update(send_status=it.get("status"), sent_at=it.get("sent_at"), slot=it.get("slot_local"),
                                   sound=(it.get("music") or {}).get("author") or ("авто TikTok" if it.get("tt") else None))
    save(POSTS, posts)
    print(f"каруселей в базе: {len(posts)}")
    return posts


# ── снимки статистики ────────────────────────────────────────
def read_metrics():
    if not os.path.exists(METRICS):
        return []
    out = []
    for r in csv.DictReader(open(METRICS, encoding="utf-8")):
        for k in COLS[4:]:
            r[k] = float(r[k]) if r.get(k) not in (None, "") else None
        out.append(r)
    return out


def link(posts, rows):
    """Связать карусель с постом TikTok: начало подписи совпадает, пост вышел после отправки ботом."""
    used = {p.get("video_id") for p in posts.values() if p.get("video_id")}
    for r in sorted(rows, key=lambda r: r["video_create_datetime"]):
        vid, cap = str(r["video_id"]), norm(r.get("video_caption"))
        if vid in used or len(cap) < 15:
            continue
        hits = []
        for pid, p in posts.items():
            if p.get("video_id") or p.get("send_status") not in ("sent_tg", "published"):
                continue
            own = norm(p.get("caption"))
            k = min(40, len(cap), len(own))
            if k >= 15 and own[:k] == cap[:k] and ts(r["video_create_datetime"]) >= ts(p["sent_at"]) - timedelta(minutes=5):
                hits.append(pid)
        if len(hits) == 1:
            posts[hits[0]].update(video_id=vid, published_at=ts(r["video_create_datetime"]).isoformat(),
                                  url=f"https://www.tiktok.com/@molodoy.uspeh/photo/{vid}")
            used.add(vid)
        elif hits:
            print("НЕОДНОЗНАЧНО, свяжи вручную:", vid, hits)


def ingest(rows, sources=None, at=None, total_views=None):
    if isinstance(rows, dict):
        rows = rows.get("data") or rows.get("result") or []
    if isinstance(sources, dict):
        sources = sources.get("data") or []
    if not rows:
        sys.exit("пустые данные: снимок не записан")
    ids = [str(r["video_id"]) for r in rows]
    if len(ids) != len(set(ids)):
        sys.exit("один и тот же пост дважды: снимок не записан")
    got = sum(r[WIN["views"]] or 0 for r in rows)
    if total_views and abs(got - total_views) > max(50, total_views * 0.01):      # между запросами просмотры чуть растут
        sys.exit(f"сумма просмотров {got} не сошлась с контрольной {total_views}: снимок не записан, проверь перенос цифр")
    at = ts(at) if at else datetime.now(timezone.utc)
    old = read_metrics()
    if any(abs((ts(r["snapshot_at"]) - at).total_seconds()) < 3600 for r in old):
        sys.exit("снимок за этот час уже есть, второй раз не пишу")
    last = {r["video_id"]: r for r in sorted(old, key=lambda r: r["snapshot_at"])}
    for r in rows:                                       # накопительные цифры не падают: падение = ошибка переноса
        was = last.get(str(r["video_id"]))
        for k in ("views", "likes", "shares", "saves"):
            if was and was[k] and r[WIN[k]] is not None and r[WIN[k]] < was[k] * 0.9 and was[k] - r[WIN[k]] > 3:      # до 3 штук люди снимают сами; null = Windsor не отдал
                sys.exit(f"пост {r['video_id']}: {NAMES[k]} упали с {was[k]:.0f} до {r[WIN[k]]}: снимок не записан, проверь перенос цифр")
    shares = {}
    for s in sources or []:
        k = SRC.get(s["video_impression_sources_impression_source"])
        if k:
            shares.setdefault(str(s["video_id"]), {})[k] = s["video_impression_sources_percentage"]
    os.makedirs(DB, exist_ok=True)
    new = not os.path.exists(METRICS)
    with open(METRICS, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        if new:
            w.writeheader()
        for r in rows:
            rec = {"snapshot_at": at.isoformat(timespec="seconds"), "video_id": str(r["video_id"]),
                   "created_at": ts(r["video_create_datetime"]).isoformat(), "kind": "video" if r.get("video_duration") else "photo"}
            rec.update({k: r.get(v) for k, v in WIN.items()})
            rec.update(shares.get(rec["video_id"], {}))
            w.writerow(rec)
    posts = load(POSTS, {})
    link(posts, rows)
    save(POSTS, posts)
    n = sum(1 for p in posts.values() if p.get("video_id") in set(ids))
    print(f"снимок записан: {len(rows)} постов аккаунта, из них каруселей автопилота {n}")


# ── сравнение с аккаунтом ────────────────────────────────────
def enrich(r):
    r = dict(r)
    r["age_h"] = (ts(r["snapshot_at"]) - ts(r["created_at"])).total_seconds() / 3600
    v = r["views"]
    for rate, cnt in (("like_rate", "likes"), ("comment_rate", "comments"), ("share_rate", "shares"),
                      ("save_rate", "saves"), ("follow_rate", "new_followers")):
        r[rate] = r[cnt] / v if v and r[cnt] is not None else None
    return r


def compare(val, base):
    base = [b for b in base if b is not None]
    if val is None or not base:
        return None
    m, md = mean(base), median(base)
    return {"value": round(val, 4), "mean": round(m, 4), "median": round(md, 4), "n": len(base),
            "vs_mean": round(val / m, 2) if m else None, "vs_median": round(val / md, 2) if md else None}


def analyse():
    snaps = [enrich(r) for r in read_metrics()]
    if not snaps:
        sys.exit("нет снимков статистики")
    posts, last_at = load(POSTS, {}), max(r["snapshot_at"] for r in snaps)
    latest, hist = {}, {}
    for r in sorted(snaps, key=lambda r: r["snapshot_at"]):
        latest[r["video_id"]] = r
        hist.setdefault(r["video_id"], []).append(r)
    account = [r for r in latest.values() if r["kind"] == "photo"]      # видео меряются иначе, в среднее каруселей не входят
    out = []
    for pid, p in posts.items():
        r = latest.get(p.get("video_id"))
        if not r:
            continue
        age, prev = r["age_h"], hist[r["video_id"]][-2] if len(hist[r["video_id"]]) > 1 else None
        # посты аккаунта в том же возрасте: из истории снимков берём ближайший по возрасту
        peers = []
        for vid, hs in hist.items():
            if vid == r["video_id"] or hs[0]["kind"] != "photo":
                continue
            near = [h for h in hs if age / 1.5 <= h["age_h"] <= age * 1.5]
            if near:
                peers.append(min(near, key=lambda h: abs(h["age_h"] - age)))
        same_age = {k: compare(r[k], [x[k] for x in peers]) for k in COUNTS} if len(peers) >= MIN_PEERS else {}
        mature = [x for x in account if x["age_h"] >= 48]
        whole = {k: compare(r[k], [x[k] for x in account]) for k in COUNTS}
        whole.update({k: compare(r[k], [x[k] for x in mature]) for k in RATES})
        base = same_age or whole
        v = (base.get("views") or {}).get("vs_median")
        fc = base.get("new_followers")
        f = (fc["value"] + 1) / (fc["median"] + 1) if fc else None      # +1: ноль подписчиков не обнуляет балл
        # успех по Боссу (22.12): просмотры и новые подписчики вместе
        score = round((v * f) ** 0.5, 2) if v is not None and f is not None else v
        out.append({"id": pid, "issue": p.get("issue"), "topic": p.get("topic"), "url": p.get("url"), "age_h": round(age, 1),
                    "preliminary": age < 48 or not same_age, "peers_same_age": len(peers), "score": score,
                    "growth": {k: r[k] - prev[k] for k in COUNTS if prev and r[k] is not None and prev[k] is not None} or None,
                    "sources": {k: r[k] for k in SRC.values() if r[k] is not None}, "same_age": same_age, "account": whole,
                    "meta": {**(p.get("meta") or {}), **({"sound": p["sound"]} if p.get("sound") else {})} or None, "rubric": p.get("rubric"), "n_slides": p.get("n_slides"), "words": p.get("words")})
    out.sort(key=lambda x: -(x["score"] or 0))
    now = ts(last_at)
    unposted = [{"id": i, "issue": p["issue"], "topic": p["topic"]} for i, p in posts.items()
                if p.get("send_status") == "sent_tg" and not p.get("video_id")
                and (p.get("rejected_by_boss") or now - ts(p["sent_at"]) > timedelta(hours=24))]
    groups = {}
    for field in ("hook", "structure", "cover", "experiment", "sound"):
        g = {}
        for x in out:
            key = (x["meta"] or {}).get(field)
            if key:
                g.setdefault(key, []).append(x)
        groups[field] = {k: {"n": len(v), "median_score": round(median([x["score"] or 0 for x in v]), 2),
                             "ids": [x["id"] for x in v]} for k, v in g.items()}
    acc = {k: {"mean": round(mean(vals), 4), "median": round(median(vals), 4), "n": len(vals)}
           for k in COUNTS + RATES if (vals := [x[k] for x in account if x[k] is not None])}
    res = {"snapshot_at": last_at, "account_posts": len(account), "analysed": len(out), "account": acc,
           "posts": out, "unposted": unposted, "groups": groups}
    save(LATEST, res)
    return res


def fmt(k, v):
    if k.endswith("_rate"):
        return f"{v * 100:.1f}%"
    return f"{v:.1f} сек" if k == "avg_watch_s" else f"{v:,.0f}".replace(",", " ")


def show(res):
    a = res["account"]
    print(f"снимок {res['snapshot_at']}; каруселей аккаунта {res['account_posts']}, автопилота {res['analysed']}")
    for k, v in a.items():
        print(f"  {NAMES[k]}: среднее {fmt(k, v['mean'])}, медиана {fmt(k, v['median'])} (n={v['n']})")
    for x in res["posts"]:
        print(f"\n{x['issue']} | {x['id']} | {x['age_h']} ч | балл {x['score']}{' (предварительно)' if x['preliminary'] else ''}")
        base = x["same_age"] or {}
        print("  " + "; ".join(f"{NAMES[k]} {fmt(k, c['value'])} (x{c['vs_median']} медианы, x{c['vs_mean']} среднего)"
                                for k in COUNTS + RATES if (c := base.get(k) or x["account"].get(k))))
    print("\nне выложены больше суток:", ", ".join(u["issue"] for u in res["unposted"]) or "нет")
    for f, g in res["groups"].items():
        for k, v in sorted(g.items(), key=lambda t: -t[1]["median_score"]):
            print(f"  {f}={k}: n={v['n']}, медианный балл {v['median_score']}")


# ── применение в следующих каруселях ─────────────────────────
def brief():
    know, posts = load(KNOW, {}), load(POSTS, {})
    names = {"keep": "ПРИМЕНЯТЬ (подтверждается)", "test": "ПРОБУЕМ (гипотеза)", "drop": "НЕ ДЕЛАТЬ"}
    for st, title in names.items():
        print(f"\n{title}")
        for r in know.get("rules", []):
            if r["status"] == st:                            # locked = решение Босса, анализ его не отменяет
                print(f"- {r['id']} [{r['area']}] {r['text']} (наблюдений: {len(r.get('evidence', []))})")
    print("\nЭКСПЕРИМЕНТЫ")
    for e in know.get("experiments", []):
        if e["status"] == "running":
            done = [i for i, p in posts.items() if (p.get("meta") or {}).get("experiment") == e["id"]]
            if e.get("until") and datetime.now(TZ).date().isoformat() > e["until"]:
                print(f"- {e['id']}: срок вышел {e['until']}, в новых каруселях не ставить, итог подведёт анализ 04:00.")
                continue
            print(f"- {e['id']}: {e['hypothesis']} Меняем только: {e['variable']}. Сделано {len(done)} из {e['target_n']}.")
    recent = sorted((p for p in posts.values() if p.get("meta")), key=lambda p: p.get("sent_at") or "9")[-5:]
    print("\nПОСЛЕДНИЕ ХУКИ (не повторять один и тот же подряд):", ", ".join(p["meta"].get("hook", "?") for p in recent))
    print("ПОСЛЕДНИЕ ТЕМЫ (не повторять подряд):", ", ".join(p["meta"].get("theme", "?") for p in recent))
    print("ПОСЛЕДНИЕ ФОРМАТЫ (R19, чередовать):", ", ".join(p["meta"].get("structure", "?") for p in recent))


def problems(spec):
    m, bad, know = spec.get("meta") or {}, [], load(KNOW, {})
    if m.get("hook") not in HOOKS:
        bad.append(f"meta.hook: один из {HOOKS}")
    if m.get("structure") not in STRUCTURES:
        bad.append(f"meta.structure: один из {STRUCTURES}")
    if m.get("goal") not in GOALS:
        bad.append(f"meta.goal: чего ждём от зрителя, один из {GOALS}")
    if not m.get("cover"):
        bad.append("meta.cover: что на обложке одним словом (face, faces, object, scene)")
    ids = {r["id"] for r in know.get("rules", []) if r["status"] != "drop"}
    if not m.get("rules") or not set(m["rules"]) <= ids:
        bad.append(f"meta.rules: какие правила из brief применены, из {sorted(ids)}")
    exps = {e["id"] for e in know.get("experiments", []) if e["status"] == "running"}
    if m.get("experiment") is not None and m["experiment"] not in exps:
        bad.append(f"meta.experiment: null или один из {sorted(exps)}")
    if not (spec.get("final") or {}).get("head") or not (spec.get("final") or {}).get("text"):
        bad.append("final.head и final.text: финал про Telegram, связанный с темой карусели (Босс 22.12)")
    ftext = plain((spec.get("final") or {}).get("text"))
    if ftext and not (re.search(r"telegram|\bтг\b", ftext, re.I) and re.search(r"слайд", ftext, re.I)):
        bad.append("final.text: мостик от темы, потом что в Telegram научу делать такие слайды и дам AI-фишки (Босс 02.01.2027)")
    if ftext and any(plain((o.get("final") or {}).get("text")) == ftext for o in run_specs() if o.get("id") != spec.get("id")):
        bad.append("final.text: такой уже был; финал пишется под тему этой карусели, не шаблоном (Босс 02.01.2027)")
    first = (spec.get("slides") or [{}])[0]
    head = plain(first.get("head"))
    if not head.strip():
        bad.append("обложка: нужен крупный заголовок: вопрос зрителю или ясная фраза о теме (R17)")
    if not any(plain(p) for p in first.get("paras") or []):
        bad.append("обложка: под вопросом нужна строка с пользой для зрителя (R17)")
    if not re.search(r"[\w.]+/video/\d+", str(m.get("source") or "")):
        bad.append("meta.source: залетевший ролик чужого канала, откуда идея («ник/video/ID»); свои идеи не придумывать (Босс 29.12)")
    bad += variety(spec, run_specs())
    return bad + cover.problems(spec)                       # все герои на обложке, имена в заголовках (Босс 23.12)


def run_specs():
    return [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(os.path.join(ROOT, "runs", "*", "*", "spec.json")))]


def build_day(pid):
    """День сборки и слот из id «ГГГГ-ММ-ДД-ЧЧММ-…»: слот 01:00 относится к предыдущему дню."""
    m = re.match(r"(\d{4}-\d\d-\d\d)-(\d{4})-", pid or "")
    if not m:
        return None, None
    day = datetime.fromisoformat(m[1]) - timedelta(days=int(m[2] < "0700"))
    return day.date().isoformat(), m[2]


def variety(spec, others):
    """Разные темы (Босс 28.12): подпись темы, одна «3 миллиардера» в день, новая тема в слоте 17:00."""
    m, bad = spec.get("meta") or {}, []
    theme = norm(m.get("theme"))
    if not theme:
        bad.append("meta.theme: тема двумя-тремя словами («долги», «первая работа», «психология цен»), список в log/themes.md")
    day, slot = build_day(spec.get("id"))
    head = plain(((spec.get("slides") or [{}])[0]).get("head"))
    older = [o for o in others if o.get("id") != spec.get("id")]
    if GROUP.search(head) and day:
        same = [o["id"] for o in older if build_day(o.get("id"))[0] == day
                and GROUP.search(plain(((o.get("slides") or [{}])[0]).get("head")))]
        if same:
            bad.append(f"обложка: «N миллиардеров…» не чаще раза в день, сегодня уже {same[0]}. Другой заход заголовка (R21)")
    if theme and day:
        twin = [o["id"] for o in older if build_day(o.get("id"))[0] == day and norm((o.get("meta") or {}).get("theme")) == theme]
        if twin:
            bad.append(f"meta.theme: тема «{m['theme']}» сегодня уже есть ({twin[0]}), за день темы разные")
    if slot == NEW_SLOT:
        if not m.get("new_topic"):
            bad.append("слот 17:00: нужна новая для канала тема, meta.new_topic = true (R22)")
        if GROUP.search(head):
            bad.append("новая тема: без формулы «N миллиардеров…» (R22)")
    if m.get("new_topic") and theme:
        used = [o["id"] for o in older if norm((o.get("meta") or {}).get("theme")) == theme and o.get("id", "") < spec.get("id", "")]
        if used:
            bad.append(f"meta.new_topic: тема «{m['theme']}» уже была ({used[0]}), возьми другую из log/themes.md")
    return bad


# ── отчёт ────────────────────────────────────────────────────
def line(x, best):
    """Тема и чем она выделилась, словами: цифры Босс видит сам (27.12)."""
    base = x["same_age"] or x["account"]
    cmpd = [(k, c) for k in COUNTS + RATES if (c := (base.get(k) or x["account"].get(k))) and c["vs_median"] is not None
            and k not in ("reach", "comment_rate", "comments", "likes")]
    odd = sorted((t for t in cmpd if (t[1]["vs_median"] > 1) == best and t[1]["vs_median"] != 1),
                 key=lambda t: t[1]["vs_median"], reverse=best)[:3]
    why = ("сильнее обычного " if best else "слабее обычного ") + ", ".join(NAMES[k] for k, _ in odd) if odd else ""
    return f"• «{x['topic']}»" + (f": {why}" if why else "") + (". Пост свежий, вывод предварительный" if x["preliminary"] else "")


def report(find, res=None):
    res = res or load(LATEST, None)
    day = datetime.now(TZ).strftime("%d.%m.%Y")
    title = f"ЕЖЕДНЕВНЫЙ AI-МАРКЕТИНГ | {day}"
    if find.get("error"):
        return f"{title}\n\nАнализ не выполнен: {find['error']}"
    posts = [x for x in res["posts"] if x["score"] is not None and 6 <= x["age_h"] <= 96]     # моложе 6 ч не разогнаны, старше 4 дней уже были в отчётах
    good = [x for x in posts if x["score"] >= 1][:2]
    weak = [x for x in reversed(posts) if x["score"] < 1][:2]
    bul = lambda xs, empty: "\n".join(f"• {t}" for t in xs) if xs else empty
    parts = [title, "ЛУЧШИЕ РЕЗУЛЬТАТЫ:\n" + ("\n".join(line(x, True) for x in good) or "За последние дни выше обычного никто."),
             "СЛАБЫЕ РЕЗУЛЬТАТЫ:\n" + ("\n".join(line(x, False) for x in weak) or "За последние дни слабых нет.")]
    since = (datetime.now(TZ) - timedelta(days=4)).strftime("%Y-%m-%d")
    skipped = [u for u in res["unposted"] if u["id"][:10] >= since]
    if skipped:
        parts.append("Не выложены: " + ", ".join(f"«{u['topic']}»" for u in skipped[-3:]))
    parts += ["ЧТО ВЫЯВЛЕНО:\n" + bul(find.get("found", [])[:3], "Новых закономерностей нет."),
              "ЧТО ИЗМЕНЕНО:\n" + bul(find.get("changed", []), "Существенных изменений нет."),
              "ПЛАН ЭКСПЕРИМЕНТОВ:\n" + bul(find.get("plan", []), "Продолжаем текущий.")]
    return "\n\n".join(parts).replace("—", "-")


def main(a):
    cmd = a[0] if a else ""
    opt = {a[i]: a[i + 1] for i in range(len(a) - 1) if a[i] in ("--at", "--total-views")}
    pos = [x for i, x in enumerate(a[1:], 1) if not x.startswith("--") and a[i - 1] not in opt]
    rd = lambda p: json.load(open(p, encoding="utf-8"))
    if cmd == "sync":
        sync()
    elif cmd == "ingest":
        ingest(rd(pos[0]), rd(pos[1]) if len(pos) > 1 else None, opt.get("--at"),
               int(opt["--total-views"]) if "--total-views" in opt else None)
    elif cmd == "stats":
        show(analyse())
    elif cmd == "brief":
        brief()
    elif cmd == "check":
        bad = problems(rd(pos[0]))
        print("\n".join(bad) or "ok")
        return 1 if bad else 0
    elif cmd == "note":
        n = rd(pos[0])
        n = n if isinstance(n, list) else [n]
        known = load(POSTS, {})
        for x in n:
            if x.get("id") not in known:
                sys.exit(f"нет такой карусели: {x.get('id')}")
        with open(NOTES, "a", encoding="utf-8") as f:
            for x in n:
                f.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **x}, ensure_ascii=False) + "\n")
        print(f"разборов записано: {len(n)}")
    elif cmd == "report":
        text = report(rd(pos[0]))
        print(text)
        if "--send" in a:
            r = api("POST", "/api/notify", {"text": text, "silent": True})
            print("ОТПРАВЛЕНО" if r.get("ok") else f"НЕ ОТПРАВЛЕНО: {r}")
            return 0 if r.get("ok") else 1
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
