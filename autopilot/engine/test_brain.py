"""Проверка brain.py на временной базе: python3 engine/test_brain.py"""
import json, os, sys, tempfile
os.environ["AP_DB"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain as b

cap = "Очень длинная подпись карусели номер "
def row(i, day, views, foll=1, c="", dur=0):
    return {"video_id": str(i), "video_create_datetime": f"2026-01-{day:02d}T10:00:00", "video_caption": c, "video_duration": dur,
            "video_views_count": views, "video_likes": views // 20, "video_comments": 1, "video_shares": 2, "video_favorites": 3,
            "video_new_followers": foll, "video_average_time_watched": 10.0, "video_full_watched_rate": 0.2, "video_reach": None}
def fails(f, *a, **k):
    try: f(*a, **k)
    except SystemExit: return True
    return False

post = lambda n, sent: {"issue": f"№ {n}", "topic": f"t{n}", "caption": cap + str(n) * 5, "send_status": "sent_tg", "sent_at": sent}
b.save(b.POSTS, {"a": post(1, "2026-01-08T09:00:00Z"), "b": post(2, "2026-01-07T09:00:00Z"), "c": post(3, "2026-01-10T09:00:00Z")})
rows = [row(i, d, 100 * i) for i, d in enumerate((5, 6, 6, 7, 7, 9), 1)] + [row(7, 7, 9999999, dur=30), row(8, 8, 700, 9, cap + "1" * 5)]
b.ingest(rows, at="2026-01-10T10:00:00Z", total_views=sum(r["video_views_count"] for r in rows))
posts = b.load(b.POSTS, {})
assert posts["a"]["video_id"] == "8" and "video_id" not in posts["b"], "связь только со своим постом"
assert fails(b.ingest, rows, at="2026-01-10T10:30:00Z"), "второй снимок за час"
assert fails(b.ingest, [], at="2026-01-11T10:00:00Z"), "пустые данные"
assert fails(b.ingest, [row(8, 8, 100)], at="2026-01-11T10:00:00Z"), "цифры упали"
assert fails(b.ingest, rows, at="2026-01-11T10:00:00Z", total_views=1), "сумма не сошлась"
res = b.analyse()
assert res["account_posts"] == 7 and res["analysed"] == 1, "видео не входит в среднее, чужие посты не разбираются"
assert res["account"]["views"]["median"] == 400 and res["account"]["views"]["mean"] == 400, res["account"]["views"]
assert res["posts"][0]["account"]["reach"] is None, "нет охвата = нет цифры"
assert [u["id"] for u in res["unposted"]] == ["b"], "свежая невыложенная ещё не минус"
assert res["posts"][0]["preliminary"]
before = open(b.METRICS).read()
grown = [dict(r, video_views_count=r["video_views_count"] + 50) for r in rows]
b.ingest(grown, at="2026-01-11T10:00:00Z")
assert open(b.METRICS).read().startswith(before), "история не переписана"
res = b.analyse()
assert res["posts"][0]["growth"]["views"] == 50
assert res["posts"][0]["same_age"]["views"]["n"] == 5 and res["posts"][0]["same_age"]["views"]["median"] == 400, "ровесники берутся из истории"
t = b.report({"found": ["x"], "changed": [], "plan": []}, res)
assert "медиана" not in t and "Проанализировано" not in t and "«t1»" in t and "Существенных изменений нет" in t and "—" not in t
assert "не выполнен: сеть" in b.report({"error": "сеть"}, res)
assert b.problems({"slides": []}), "без разметки нельзя"
hook = lambda head, paras=("Сохрани: 3 проверки",): [x for x in b.problems({"slides": [{"head": head, "paras": list(paras)}]}) if "R17" in x]
assert not hook("3 МИЛЛИАРДЕРА: КУДА<br>УХОДЯТ <span class=\"hl\">твои</span> ДЕНЬГИ?") and not hook("НА ЧЁМ ТЫ ТЕРЯЕШЬ?")
assert hook("3 МИЛЛИАРДЕРА О КНИГАХ") and hook("ЧТО ОНИ КУПИЛИ?") and hook("НА ЧЁМ ТЫ ТЕРЯЕШЬ?", ()), "вопрос зрителю и польза обязательны"
day = lambda pid, head, **meta: {"id": pid, "meta": {"theme": "долги", **meta}, "slides": [{"head": head}]}
old = [day("2026-12-29-1200-a", "3 МИЛЛИАРДЕРА: КУДА ТЫ?")]
assert b.variety(day("2026-12-30-0100-b", "3 МИЛЛИАРДЕРА: А ТЫ?"), old), "вторая «3 миллиардера» за день сборки, 01:00 тоже этот день"
assert not b.variety(day("2026-12-30-1200-b", "3 МИЛЛИАРДЕРА: А ТЫ?"), old), "на следующий день можно"
assert not b.variety(day("2026-12-29-1900-b", "ПОЧЕМУ ТЫ В ДОЛГАХ?", theme="цены"), old)
assert b.variety(day("2026-12-29-1530-c", "ПОЧЕМУ ТЫ В ДОЛГАХ?", theme="цены"), old), "15:30 = новая тема"
assert not b.variety(day("2026-12-29-1530-c", "ПОЧЕМУ ТЫ ПЕРЕПЛАЧИВАЕШЬ?", theme="цены", new_topic=True), old)
assert b.variety(day("2026-12-30-1530-c", "ПОЧЕМУ ТЫ В ДОЛГАХ?", new_topic=True), old), "тема уже была"
assert b.variety(day("2026-12-29-1900-b", "ПОЧЕМУ ТЫ В ДОЛГАХ?"), [day("2026-12-29-1200-a", "ТЫ КТО?")]), "две одинаковые темы за день"
import rivals
now = 1798400000
post = lambda age, v: {"id": str((now - age * 86400) << 32), "desc": "", "views": v, "cover": None}
ps = [post(1, 100), post(2, 100), post(3, 120), post(4, 900), post(400, 99999)]
assert [p["views"] for p in rivals.hits(ps, now=now)] == [900], "старые закреплённые посты не в счёт"
assert [p["views"] for p in rivals.best(ps)][:2] == [99999, 900], "у нового аккаунта берём лучшее за всё видимое"
assert not rivals.hits(ps, seen=[ps[3]["id"]], now=now) and rivals.parse("ratelimit triggered") == []
import cover as c
spec = lambda heroes, head, faces=(), inner=(): {"heroes": heroes, "slides": [{"head": head, "faces": [{"name": n} for n in faces]}] + [{"head": h} for h in inner]}
two, both = ["Безос", "Маск"], ["БЕЗОС НАЧАЛ<br>В ГАРАЖЕ", "КАК <span class=\"hl\">Маска</span> ВЫГНАЛИ"]
assert c.problems(spec(["Маск"], "В 12 ЛЕТ ОН<br>ПРОДАЛ ИГРУ")), "один герой: «он» вместо имени нельзя"
assert not c.problems(spec(["Маск"], "КАК <span class=\"hl\">Маска</span> ВЫГНАЛИ")), "падеж разрешён"
assert not c.problems(spec(two, "2 МИЛЛИАРДЕРА О РАБОТЕ", two, both)), "имена на обложке не нужны"
assert c.problems(spec(two, "2 МИЛЛИАРДЕРА О РАБОТЕ", ["Безос"], both)), "на обложке не все герои"
assert c.problems(spec(two, "БЕЗОС И МАСК", two, both[:1])), "герой без имени в заголовке своего слайда"
assert not c.problems(spec([], "NIKE И APPLE")) and c.problems({"slides": []}), "людей нет: heroes пустой, но указан"
assert {r["id"]: r for r in json.load(open(os.path.join(b.ROOT, "log", "db", "knowledge.json")))["rules"]}["R11"]["status"] == "keep", "правило Босса не отменяется"
assert not b.tg_final({"final": {"head": "ПРОМТЫ ЖДУТ<br>В <span class=\"hl\">Telegram</span>", "text": "Бесплатные нейросети и инструкции."}})
assert len(b.tg_final({"final": {"head": "НАЧНИ С ИДЕИ", "text": "Подпишись. А в Telegram обучение."}})) == 2, "слабый финал не проходит"
print("ok")
