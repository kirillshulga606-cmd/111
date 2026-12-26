"""Правило Босса: в карусели обещаем только то, что уже лежит в его Telegram.
usage: python3 tg_check.py spec.json   (поле "tg_links": ["polyhaven.com", ...])"""
import json, re, sys, urllib.request
CHANNEL = "https://t.me/s/molodoy_uspeh_AI"

def channel_html():
    pages, url = [], CHANNEL
    for _ in range(40):
        h = urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0"}), timeout=30).read().decode()
        pages.append(h)
        ids = [int(i) for i in re.findall(r'data-post="molodoy_uspeh_AI/(\d+)"', h)]
        if not ids or min(ids) <= 1:
            break
        url = f"{CHANNEL}?before={min(ids)}"
    return "".join(pages)

def missing(links):
    hrefs = " ".join(re.findall(r'href="(https?://[^"]+)', channel_html())).lower()
    return [l for l in links if not re.search(r"//(www\.)?" + re.escape(l.lower().split("//")[-1].strip("/")), hrefs)]

if __name__ == "__main__":
    links = json.load(open(sys.argv[1], encoding="utf-8")).get("tg_links") or []
    if not links:
        sys.exit("в spec нет tg_links")
    bad = missing(links)
    print("OK" if not bad else "НЕТ В TELEGRAM: " + ", ".join(bad))
    sys.exit(1 if bad else 0)
