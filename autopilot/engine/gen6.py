"""Автопилот «Молодой успех»: карусель по JSON-спеке: 4-8 смысловых слайдов + Telegram-финал.

Стиль 1:1 с ручными выпусками (№021 Бутерин): 9:16 1080x1920, фото сверху в чёрный,
мастхед, зелёные выделения, крючок со стрелкой, последний слайд = Telegram-финал.

usage: python3 gen6.py SPEC.json OUT_HTML_DIR [OVERRIDES_JSON]
SPEC: см. autopilot/examples/spec-example.json и PLAYBOOK.md.
"""
import os, sys, re, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from final_tg import final_tg

CREAM, BLACK, GREEN, GREY = "#FDFDFD", "#060606", "#016030", "#BDBDBD"
ZX, ZY, ZW, ZH = 70, 270, 830, 1330   # рабочая зона TikTok (Босс 15.12: всё ниже)
OFF = 110
MIN_S, MAX_S = 4, 8                   # Босс 22.12: число слайдов свободное; финал добавляется сам (Telegram-альбом до 10)
NB = "\u00a0"
HDR = "'Inter Display','Inter',sans-serif"; MONO = "'JetBrains Mono',monospace"

SHORT = r"(?i)(?<![\w-])(в|во|с|со|и|а|на|за|до|из|у|к|ко|о|об|не|ни|по|от|то|же|бы|ли|он|её|его|их|это|как|что|для|при|без|под|над|про|уже|так|ещё|сам)\s+"
def typo_text(t):
    t = t.replace("—", "-").replace("–", "-")   # правило Босса 15.12: без длинного тире
    t = re.sub(SHORT, lambda m: m.group(1) + NB, t); t = re.sub(SHORT, lambda m: m.group(1) + NB, t)
    t = re.sub(r"(\d)\s+(?=[\w$%«])", lambda m: m.group(1) + NB, t)
    t = re.sub(r"\s+(млн|млрд|тыс|лет|года?|год|грн)\b", lambda m: NB + m.group(1), t)
    return t
def typo(h): return "".join(p if p.startswith("<") else typo_text(p) for p in re.split(r"(<[^>]+>)", h))
def lines(t): return "<br>".join(f'<span style="white-space:nowrap">{typo(l.strip())}</span>' for l in t.split("|"))

def bwrap(t, n=36):
    w = typo_text(t).split(" "); k = len(w)
    L = lambda i, j: len(" ".join(w[i:j]))
    INF = float("inf"); best = [(INF, 0, [])] * (k + 1); best[k] = (0, 0, [])
    for i in range(k - 1, -1, -1):
        for j in range(i + 1, k + 1):
            if L(i, j) > n and j > i + 1: break
            c = best[j]; cost = (c[1] + 1, c[0] + (n - L(i, j)) ** 2)
            if c[0] < INF and (best[i][0] == INF or cost < (best[i][1], best[i][0])):
                best[i] = (cost[1], cost[0], [" ".join(w[i:j])] + c[2])
            if L(i, j) > n: break
    return "|".join(best[0][2])

HEAD = f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;width:1080px;height:1920px;overflow:hidden;-webkit-font-smoothing:antialiased;background:{BLACK}}}
h1{{margin:0;text-shadow:0 2px 18px rgba(0,0,0,.75);font-family:{HDR};font-weight:800;letter-spacing:-0.01em;word-spacing:0.12em;line-height:1.04;white-space:nowrap}}
.hl{{font-style:italic;font-weight:800;background:{GREEN};color:{CREAM};padding:0 0.14em 0.04em}}
p{{margin:0;word-spacing:0.06em}} b{{font-weight:700}}
</style></head><body>"""
GRID = "rgba(253,253,253,0.16)"
# Босс 21.12: фото сверху, текст снизу и НЕ налазит на фото. Фото заканчивается
# (уходит в чёрный) там, где начинается текст, поэтому его высота считается по тексту.
FIT = """const ph=document.getElementById('ph'),tx=document.getElementById('txt');if(ph&&tx){const top=tx.getBoundingClientRect().top-%d;ph.style.height=Math.min(ph.offsetHeight,Math.max(600,Math.round(top/0.93)))+'px'}""" % OFF
CHECK = """let bad=[];document.querySelectorAll('#zone *').forEach(e=>{const r=e.getBoundingClientRect();if(r.width&&(r.right>%d||r.bottom>%d||r.left<%d||r.top<%d))bad.push(e.tagName+':'+Math.round(r.right)+'x'+Math.round(r.bottom)+':'+(e.innerText||'').slice(0,25))});document.querySelectorAll('#zone h1').forEach(e=>{const w=document.createRange();w.selectNodeContents(e);const r=w.getBoundingClientRect();if(r.right>%d)bad.push('H1_WIDE:'+Math.round(r.right))});const im=[...document.images].filter(i=>!i.complete||!i.naturalWidth);if(im.length)bad.push('IMG_MISSING');document.title=bad.length?'BAD '+bad.slice(0,4).join(' | '):'OK'""" % (ZX + ZW + 1, ZY + ZH + 1, ZX - 1, ZY - 1, ZX + ZW + 1)


def build(spec, out, ov=None):
    ov = ov or {}
    ph = spec["photos_dir"]
    issue = spec.get("issue", "")
    slides = spec["slides"]
    assert MIN_S <= len(slides) <= MAX_S, f"нужно {MIN_S}-{MAX_S} смысловых слайдов (+ TG-финал добавляется сам)"
    TOTAL = len(slides) + 1
    os.makedirs(out, exist_ok=True)

    def masthead():
        return (f'<div style="display:flex;justify-content:space-between;align-items:baseline;font-family:{MONO};font-size:22px;letter-spacing:0.08em;border-bottom:2px solid {CREAM};padding-bottom:12px;flex:0 0 auto;text-shadow:0 1px 8px rgba(0,0,0,.6)">'
                f'<span style="font-family:{HDR};font-weight:800;font-size:34px;word-spacing:0.12em">МОЛОДОЙ <i style="font-weight:700">успех</i></span><span>{typo(issue)}</span></div>')
    def foot(n):
        return (f'<div style="display:flex;justify-content:space-between;font-family:{MONO};font-size:24px;letter-spacing:.08em;color:{GREY};border-top:1px solid #3a3a3a;padding-top:12px;flex:0 0 auto">'
                f'<span>@MOLODOY.USPEH</span><span>{n:02d} / {TOTAL:02d}</span></div>')
    def grid(): return f'<div style="position:absolute;inset:0;background-image:linear-gradient(90deg,{GRID} 1px,transparent 1px),linear-gradient(0deg,{GRID} 1px,transparent 1px);background-size:33.333% 33.333%"></div>'
    def img(name, pos, gray):
        f = "filter:grayscale(1) contrast(1.05);" if gray else ""
        return f'<img src="file://{os.path.join(ph, name)}" style="position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover;object-position:{pos};{f}">'
    def bleed(name, pos, h, gray, cover=False):
        g = (f"rgba(6,6,6,.82) 0,rgba(6,6,6,.35) 10%,rgba(6,6,6,0) 20%,rgba(6,6,6,0) 50%,rgba(6,6,6,.92) 78%,{BLACK} 97%" if cover else
             f"rgba(6,6,6,.82) 0,rgba(6,6,6,.45) 9%,rgba(6,6,6,0) 18%,rgba(6,6,6,0) 58%,rgba(6,6,6,.9) 80%,{BLACK} 97%")
        return (f'<div id="ph" style="position:absolute;left:0;top:0;width:1080px;height:{h}px;overflow:hidden">{img(name, pos, gray)}{grid()}'
                f'<div style="position:absolute;inset:0;background:linear-gradient(180deg,{g})"></div></div>')
    def label(t): return f'<div style="font-family:{MONO};font-size:26px;letter-spacing:.1em;color:{GREY};text-shadow:0 0 6px #000,0 0 14px #000">{typo(t)}</div>'
    def H(t, size): return f'<h1 style="font-size:{size}px">{typo(t)}</h1>'
    def B(t, size, n):
        parts = re.split(r"(?<=[.!?…])\s+(?=[А-ЯЁA-Z«])", t.strip())
        return f'<p style="font-size:{size}px;line-height:1.36;font-weight:500;color:#E9E9E9">{lines("|".join(bwrap(p, n) for p in parts))}</p>'
    def big(t, size): return f'<div style="font-family:{HDR};font-weight:800;font-style:italic;font-size:{size}px;line-height:1.0;letter-spacing:-0.03em"><span class="hl" style="padding:0 .1em .03em">{typo(t)}</span></div>'
    def quote(t, size=40): return f'<div style="border-left:12px solid {GREEN};padding:4px 0 6px 30px;font-family:{HDR};font-weight:700;font-style:italic;font-size:{size}px;line-height:1.14;word-spacing:.1em">{lines(bwrap(t, 34))}</div>'
    def tease(t):
        t = t if "|" in t else bwrap(t, 34)
        return (f'<div style="margin-top:14px;font-family:{HDR};font-style:italic;font-weight:700;font-size:36px;line-height:1.2;word-spacing:.1em;display:flex;align-items:flex-end;gap:16px">'
                f'<span>{lines(t)}</span><span style="background:{GREEN};font-style:normal;padding:0 12px 3px">→</span></div>')
    def src(t): return f'<div style="position:absolute;right:0;top:78px;font-family:{MONO};font-size:20px;letter-spacing:.08em;color:{GREY};text-shadow:0 0 6px #000,0 0 12px #000">ФОТО: {typo(t.upper())}</div>'
    def spacer(h): return f'<div style="height:{h}px;flex:0 0 auto"></div>'
    def logo(lg):
        p = os.path.join(ph, lg["file"]) if lg.get("file") else None
        im = (f'<img src="file://{p}" style="position:relative;height:{lg.get("h", 90)}px;display:block;margin-left:0">' if p else "")
        nm = (f'<span style="position:relative;font-family:{HDR};font-weight:800;font-size:60px;letter-spacing:.02em">{lg["name"]}</span>' if lg.get("name") else "")
        return (f'<div style="position:relative;align-self:flex-start;padding:6px 0;display:flex;align-items:center;gap:24px">{im}{nm}</div>')

    def page(n, body, bg=""):
        with open(os.path.join(out, f"{n:02d}.html"), "w") as f:
            f.write(HEAD + f'<div style="position:relative;width:1080px;height:1920px;background:{BLACK};color:{CREAM};font-family:Inter,sans-serif;overflow:hidden">'
                    f'<div style="position:absolute;left:0;top:{OFF}px;width:1080px;height:1920px">{bg}</div>'
                    f'<div id="zone" style="position:absolute;left:{ZX}px;top:{ZY}px;width:{ZW}px;height:{ZH}px;display:flex;flex-direction:column;gap:26px">{masthead()}{body}{foot(n)}</div></div>'
                    f'<script>window.addEventListener("load",()=>{{{FIT}{CHECK}}})</script></body></html>')

    def badge():       # плашка на обложке с призывом в Telegram (выбор Босса 01.01.2027, вариант 3)
        return (f'<div style="position:absolute;left:0;top:108px;z-index:9;display:flex;align-items:center;gap:18px;background:rgba(6,6,6,.78);padding:14px 24px 14px 20px;border-left:10px solid {GREEN};font-family:{HDR}">'
                f'<svg width="38" height="38" viewBox="0 0 24 24" fill="#fff"><path d="M21.9 4.2 18.8 19c-.2 1-.9 1.3-1.7.8l-4.8-3.5-2.3 2.2c-.3.3-.5.5-1 .5l.3-4.9 8.9-8c.4-.3-.1-.5-.6-.2L6.6 12.8 1.9 11.3c-1-.3-1-1 .2-1.5L20.5 2.7c.8-.3 1.6.2 1.4 1.5z"/></svg>'
                f'<div><div style="font-weight:800;font-size:30px;line-height:1.25">Эти слайды сделал AI</div><div style="font-weight:500;font-size:26px;color:{GREY}">Научу так же в TG: @MY_about_AI</div></div></div>')

    gray = spec.get("grayscale", False)
    for i, s in enumerate(slides, 1):
        o = ov.get(str(i), {})
        cover = i == 1
        top = o.get("top", s.get("top", 330 if cover else 400))
        hs = o.get("head_size", s.get("head_size", 62 if cover else 70))
        fs = o.get("body_size", s.get("body_size", 38 if cover else 36))
        nw = s.get("wrap", 36 if fs >= 38 else 38)
        bh = s.get("bleed", 1240 if cover else 1150)
        body = src(s.get("source", "")) if s.get("source") else ""
        if cover: body += badge()
        photo = s.get("photo")
        assert photo or not cover, "у обложки должно быть фото"
        body += spacer(top) if photo else ""      # без фото (Босс 30.12): текст по центру слайда
        # Босс 21.12: мало текста -> блок опускается к крючку, без пустоты под описанием.
        # top = верхний предел, свободное место уходит НАД заголовок (там фото).
        body += '<div style="flex:1 1 0;min-height:0"></div>'
        t = ""
        if s.get("logo"): t += logo(s["logo"])
        if s.get("label"): t += label(s["label"])
        t += H(s["head"], hs)
        for p in s.get("paras", []): t += B(p, fs, nw)
        if s.get("big"): t += big(s["big"], o.get("big_size", s.get("big_size", 130)))
        if s.get("big_label"): t += label(s["big_label"])
        if s.get("quote"): t += quote(s["quote"], o.get("quote_size", 40))
        body += f'<div id="txt" style="display:flex;flex-direction:column;gap:26px;flex:0 0 auto">{t}</div>'
        if not photo: body += '<div style="flex:1 1 0;min-height:0"></div>'
        body += tease(s["hook"])
        page(i, body, bleed(photo, s.get("pos", "50% 20%"), bh, s.get("grayscale", gray), cover) if photo else grid())
    fin = spec.get("final") or {}
    page(TOTAL, final_tg(GREEN, CREAM, GREY, HDR, fin.get("head") and typo(fin["head"]), fin.get("text") and "<br><br>".join(lines(bwrap(p, 36)) for p in re.split(r"(?<=[.!?…])\s+(?=[А-ЯЁA-Z«])", fin["text"].strip()))))


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    spec.setdefault("photos_dir", os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "photos"))
    ov = json.loads(open(sys.argv[3]).read()) if len(sys.argv) > 3 else {}
    build(spec, sys.argv[2], ov)
