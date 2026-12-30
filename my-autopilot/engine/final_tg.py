# Единый финальный слайд всех каруселей (Босс 19.12.2026): только реклама Telegram-канала, не продолжение истории.
# Без слова «зарабатывать» (Босс 19.12). Без карточки канала (Босс 19.12: «просто текст и всё»).
# Использование в gen.py:  from final_tg import final_tg ;  P(TOTAL, final_tg(GREEN, CREAM, GREY, HDR))
import os
AVATAR = "/mnt/project-files/design/avatar-ai/avatar-molodoy-uspeh-ai-circle-3000.png"
# Босс 22.12.2026: текст финала связываем с темой карусели (head, text), дизайн, кнопка и ссылка прежние.
HEAD = 'ХОЧЕШЬ <span class="hl">научиться</span><br>СОЗДАВАТЬ ТАКИЕ ЖЕ<br>AI-ВИДЕО?'
TEXT = ("В моём Telegram-канале ты найдёшь<br>обучение созданию AI-контента с нуля,<br>полезные нейросети, готовые инструкции<br>"
        "и множество способов монетизации<br>своих навыков.")
def final_tg(GREEN, CREAM, GREY, HDR, head=None, text=None):
    return f"""<div style="flex:1 1 auto;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;gap:44px">
<h1 style="font-size:62px;line-height:1.1">{head or HEAD}</h1>
<p style="font-size:38px;line-height:1.36;font-weight:500;color:#E9E9E9">{text or TEXT}</p>
<div style="background:{GREEN};color:{CREAM};font-family:{HDR};font-weight:800;font-size:46px;padding:18px 40px;word-spacing:.12em">ЗАБРАТЬ В TELEGRAM</div>
<p style="font-size:34px;line-height:1.36;font-weight:500;color:{GREY}">Ссылка в шапке профиля ↑<br>или найди в Telegram: @molodoy_uspeh_AI</p></div>"""
