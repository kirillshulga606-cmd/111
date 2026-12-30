"""Поставить готовую карусель MY в очередь на слот по Кишинёву.
Если рядом со spec.json есть telegram.txt и telegram.png (или telegram.mp4), они уходят постом в Telegram (/api/tg-post).
usage: python3 upload.py SPEC.json OUT_DIR "2026-12-27 13:00"   (AP_URL меняет адрес воркера)
Отказывает, если: есть замечания рендера, ссылок нет в Telegram, картинка или сайт уже были."""
import html
import re
import hashlib, json, os, random, subprocess, sys, urllib.request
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

SOUNDS_USED = os.path.join(HERE, "..", "log", "sounds_used.json")
SOUNDS_REF = "origin/claude/project-thread-iy1xvu"  # база звуков «Молодого успеха», только читаем

def pick_sound():
    """Случайный звук из избранного Босса; повтор только когда прошли все."""
    repo = os.path.join(HERE, "..", "..")
    subprocess.run(["git", "-C", repo, "fetch", "-q", "origin", "claude/project-thread-iy1xvu"], check=True)
    raw = subprocess.run(["git", "-C", repo, "show", SOUNDS_REF + ":autopilot/log/sounds.json"], check=True, capture_output=True, text=True).stdout
    live = [x for x in json.loads(raw) if not x.get("off")]
    used = json.load(open(SOUNDS_USED)) if os.path.exists(SOUNDS_USED) else []
    low = min(used.count(x["id"]) for x in live)
    s = random.choice([x for x in live if used.count(x["id"]) == low and x["id"] not in used[-5:]] or live)
    json.dump(used + [s["id"]], open(SOUNDS_USED, "w"))
    return {"id": s["id"]}

PAUSE = os.path.join(HERE, "..", "log", "tiktok_pause.json")

def pause_mode(day, time, pause):
    """Босс 27.12: пока идёт пауза, 2 поста в ТГ в день и 1 карусель в TikTok. "" = обычный слот, "off" = слот не выходит, "tg" = только ТГ."""
    if not pause or not pause["from"] <= day <= pause["to"]:
        return ""
    if time in pause.get("tt_only", {}).get(day, []):
        return ""  # разовая просьба Босса: только TikTok (telegram.txt не класть)
    if time in pause["off"].get(day, pause["off"]["default"]):
        return "off"
    return "" if day != pause["from"] and time == pause["tiktok"] else "tg"

def tg_html_error(text):
    """Разметка Telegram: только разрешённые теги, все закрыты; & < > в тексте экранированы."""
    stack = []
    for part in re.split(r"(<[^>]*>)", text):
        if not part.startswith("<"):
            if "<" in part or ">" in part or re.search(r"&(?!(amp|lt|gt|quot);)", part):
                return "неэкранированный < > или &"
            continue
        m = re.fullmatch(r'<(/?)(b|a)( href="https?://[^"<>]+")?>', part)
        if not m or (m[2] == "a") != bool(m[3]) and not m[1]:
            return "неверный тег " + part
        if m[1]:
            if not stack or stack.pop() != m[2]:
                return "тег закрыт не по порядку: " + part
        else:
            stack.append(m[2])
    return "не закрыт тег " + stack[-1] if stack else None

def lower_start(text):
    """Русское слово с маленькой буквы в начале абзаца или предложения (латинские названия и команды не в счёт)."""
    plain = re.sub(r"<[^>]+>", "", text)
    m = re.search(r"(?:\A|\n\s*\n|[.!?][»\")]?\s+)[«\"(]?([а-яё][^\n]{0,30})", plain)
    return m[1] if m else None

def main(spec_path, out, slot_local):
    spec = json.load(open(spec_path, encoding="utf-8"))
    if not json.load(open(os.path.join(out, "report.json")))["ok"]:
        sys.exit("рендер не прошёл проверку")
    pause = json.load(open(PAUSE)) if os.path.exists(PAUSE) else None
    mode = pause_mode(*slot_local.split(" "), pause)
    if mode == "off":
        sys.exit("слот выключен по log/tiktok_pause.json, ничего не выходит (это не сбой)")
    if not all((spec.get("tags") or {}).get(k) for k in ("hook", "format", "media")):
        sys.exit('в spec.json нет меток: "tags": {"hook": ..., "format": ..., "media": ...} (см. PLAYBOOK)')
    links = spec.get("tg_links") or []
    base = os.path.dirname(os.path.abspath(spec_path))
    post, pic = os.path.join(base, "telegram.txt"), os.path.join(base, "telegram.png")
    text = open(post, encoding="utf-8").read().strip() if os.path.exists(post) else ""
    video = os.path.join(base, "telegram.mp4")  # если есть, уходит вместо картинки
    video = video if os.path.exists(video) else None
    if video and os.path.getsize(video) > 20 * 1024 * 1024:
        sys.exit("telegram.mp4 больше 20 МБ: сжать")
    if text:  # ссылки появятся в канале этим же постом, за 5 минут до карусели
        if not video and not os.path.exists(pic):
            sys.exit("есть telegram.txt, но нет telegram.png или telegram.mp4")
        if "\u2014" in text or len(text) > 4096 or any(ord(c) > 0x2600 for c in text):
            sys.exit("в посте длинное тире, эмодзи или он слишком длинный")
        seen = len(html.unescape(re.sub(r"<[^>]+>", "", text)).encode("utf-16-le")) // 2
        if seen > 500:  # Босс 30.12: посты короче
            sys.exit(f"пост слишком длинный: {seen} знаков без разметки, нужно не больше 500")
        long = [b for b in text.split("\n\n") if len(html.unescape(re.sub(r"<[^>]+>|https?://\S+(?=\s|$)", "", b))) > 220]
        if long or "\n\n\n" in text:
            sys.exit("читабельность: абзац длиннее 220 знаков или двойная пустая строка: " + (long[0][:60] if long else ""))
        if re.search(r"https?://", re.sub(r"<[^>]+>", "", text)):
            sys.exit("голая ссылка в тексте: спрячь её в слово <a href=\"URL\">слово</a>")
        if lower_start(text):
            sys.exit("с маленькой буквы после точки или в начале абзаца: " + lower_start(text))
        if tg_html_error(text):
            sys.exit("разметка поста: " + tg_html_error(text))
        bad = [l for l in links if l.lower().split("//")[-1] not in text.lower()]
    else:
        bad = tg_check.missing(links)
    if not links or bad:
        sys.exit("не отправляю, нет в Telegram: " + ", ".join(bad or ["tg_links пуст"]))
    used = json.load(open(USED)) if os.path.exists(USED) else {"ids": [], "images": []}
    photos = [os.path.join(base, "photos", s["photo"]) for s in spec["slides"] if s.get("photo")]
    hashes = [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in photos]
    cid = spec["id"]
    if cid in used["ids"] or set(hashes) & set(used["images"]):
        sys.exit("такая карусель или картинка уже была")
    jpgs = sorted(f for f in os.listdir(os.path.join(out, "jpg")) if f.endswith(".jpg"))
    for i, f in enumerate(jpgs, 1):
        call("PUT", f"/api/img?id={cid}&n={i:02d}", open(os.path.join(out, "jpg", f), "rb").read(), "image/jpeg")
    if text and video:
        call("PUT", f"/api/img?id={cid}&n=98", open(video, "rb").read(), "video/mp4")
    elif text:
        import io
        from PIL import Image
        buf = io.BytesIO()
        Image.open(pic).convert("RGB").save(buf, "JPEG", quality=92)
        call("PUT", f"/api/img?id={cid}&n=99", buf.getvalue(), "image/jpeg")
    slot = datetime.strptime(slot_local, "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("Europe/Chisinau")).astimezone(ZoneInfo("UTC"))
    item = {"id": cid, "slot": slot.isoformat(), "n": len(jpgs), "title": spec.get("title", ""), "caption": spec.get("caption", ""), **({"tg_text": text} if text else {}), **({"tg_video": True} if text and video else {})}
    if mode == "tg":
        # воркер видит готовый tt и только читает тот старый пост: новый в TikTok не создаётся, ТГ выходит как обычно
        item["tt"] = {"id": pause["post_id"], "status": "published"}
        print("TikTok на паузе: этот слот выйдет только в Telegram")
    else:
        item["music"] = pick_sound()
    print(call("POST", "/api/queue", json.dumps(item).encode()))
    used["ids"].append(cid)
    used["images"] += hashes
    json.dump(used, open(USED, "w"), indent=1)

if __name__ == "__main__":
    main(*sys.argv[1:4])
