"""Какие слоты «дня» уже стоят в очереди. День сборки = 12:00, 15:30, 19:00, 22:00 сегодня и 01:00 следующей ночи.

usage: python3 day.py [2026-12-29]   (без даты = сегодня по Кишинёву)
Код 0 = все слоты заняты, 1 = есть свободные (их список в последней строке), 2 = воркер не ответил.
"""
import sys
from datetime import date, datetime, timedelta

SLOTS = [("12:00", 0), ("15:30", 0), ("19:00", 0), ("22:00", 0), ("01:00", 1)]


def slots(day):
    return [f"{day + timedelta(days=d)} {t}" for t, d in SLOTS]


def missing(day, items, now):
    """Свободные слоты, которые ещё не прошли. now = 'ГГГГ-ММ-ДД ЧЧ:ММ' по Кишинёву."""
    taken = {i.get("slot_local") for i in items}
    return [s for s in slots(day) if s not in taken and s > now]


if __name__ == "__main__":
    from upload import call, TZ
    now = datetime.now(TZ)
    day = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else now.date()
    try:
        items = call("GET", "/api/state")["items"]
    except Exception as e:
        print("воркер не ответил:", e)
        sys.exit(2)
    by = {i.get("slot_local"): i for i in items}
    for s in slots(day):
        print(s, "|", f"{by[s]['id']} ({by[s]['status']})" if s in by else "нет карусели")
    free = missing(day, items, now.strftime("%Y-%m-%d %H:%M"))
    print("СОБРАТЬ: " + ", ".join(free) if free else "ВСЕ СЛОТЫ СТОЯТ")
    sys.exit(1 if free else 0)
