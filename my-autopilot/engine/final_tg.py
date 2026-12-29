# Единый финальный слайд всех каруселей (Босс 19.12.2026): только реклама Telegram-канала, не продолжение истории.
# Без слова «зарабатывать» (Босс 19.12). Без карточки канала (Босс 19.12: «просто текст и всё»).
# Использование в gen.py:  from final_tg import final_tg ;  P(TOTAL, final_tg(GREEN, CREAM, GREY, HDR))
import os
AVATAR = "/mnt/project-files/design/avatar-ai/avatar-molodoy-uspeh-ai-circle-3000.png"
# Босс 22.12.2026: текст финала связываем с темой карусели (head, text), дизайн, кнопка и ссылка прежние.
HEAD = 'ХОЧЕШЬ <span class="hl">научиться</span><br>СОЗДАВАТЬ ТАКИЕ ЖЕ<br>AI-ВИДЕО?'
TEXT = ("В моём Telegram-канале ты найдёшь<br>обучение созданию AI-контента с нуля,<br>полезные нейросети, готовые инструкции<br>"
        "и множество способов монетизации<br>своих навыков.")
def final_card(GREEN, CREAM, GREY, HDR, head, inside):
    """Босс 29.12 (MY): финал сильнее зовёт в Telegram. Вместо абзаца «сообщение из канала»:
    что лежит в посте, главное замазано (inside: строки, «*» в начале = рядом замазанный кусок)."""
    rows = ""
    for r in inside:
        hide = r.startswith("*")
        bar = (f'<div style="margin:12px 0 0 62px;width:470px;height:34px;background:{CREAM};opacity:.55;filter:blur(9px)"></div>' if hide else "")
        rows += (f'<div style="display:flex;gap:22px;align-items:flex-start"><span style="color:{CREAM};background:{GREEN};font-weight:800;padding:0 9px">✓</span>'
                 f'<span style="flex:1">{r.lstrip("*")}</span></div>{bar}')
    return f"""<div style="flex:1 1 auto;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;gap:42px">
<h1 style="font-size:70px;line-height:1.1">{head}</h1>
<div style="align-self:stretch;background:#161616;border-radius:28px;padding:30px 34px 36px;text-align:left;display:flex;flex-direction:column;gap:24px;font-size:36px;line-height:1.3;font-weight:500;color:#E9E9E9">
<div style="font-family:{HDR};font-weight:800;font-size:32px;color:#3FBF7F">MY | about AI · Telegram</div>{rows}</div>
<div style="background:{GREEN};color:{CREAM};font-family:{HDR};font-weight:800;font-size:48px;padding:20px 40px;word-spacing:.12em">ЗАБРАТЬ В TELEGRAM</div>
<p style="font-size:38px;line-height:1.4;font-weight:700;color:{CREAM}">Открой мой профиль<br>и нажми ссылку под именем ↑</p></div>"""

def final_tg(GREEN, CREAM, GREY, HDR, head=None, text=None):
    return f"""<div style="flex:1 1 auto;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;gap:44px">
<h1 style="font-size:62px;line-height:1.1">{head or HEAD}</h1>
<p style="font-size:38px;line-height:1.36;font-weight:500;color:#E9E9E9">{text or TEXT}</p>
<div style="background:{GREEN};color:{CREAM};font-family:{HDR};font-weight:800;font-size:52px;padding:18px 48px">ПОДПИШИСЬ</div>
<p style="font-size:34px;line-height:1.36;font-weight:500;color:{GREY}">Ссылка на канал в шапке профиля ↑</p></div>"""
