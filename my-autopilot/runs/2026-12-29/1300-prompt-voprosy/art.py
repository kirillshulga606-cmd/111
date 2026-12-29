import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
P = {}
def prompt(t, h, size, r=0, y=290):
    return card(70, y, 900, h, f"transform:rotate({r}deg);padding:70px 54px 40px;font:700 {size}px/1.36 Inter", t) + chip(110, y - 32, "промпт", size=38, r=r)
P["cover"] = prompt('Прежде чем делать, <span style="background:#ffd84d;padding:0 8px">задай мне 5 вопросов</span> по одному. К каждому предложи свой вариант ответа…', 420, 54, -2, 300)
P["full"] = prompt("Прежде чем делать, задай мне 5 вопросов по одному. Спроси, какой нужен результат, для кого он и чего точно не должно быть. К каждому вопросу предложи свой вариант ответа. Потом коротко перескажи задачу и жди моего «да».<br>Моя задача: …", 520, 39, 0, 280)
P["dialog"] = (msg(520, 270, "Сайт для кофейни", True, 42)
    + msg(70, 380, "<b>Вопрос 1 из 5.</b> Зачем человек зайдёт на сайт? Предлагаю: посмотреть меню и найти адрес.", False, 40, 700)
    + msg(380, 610, "Да, и забронировать стол", True, 42)
    + txt(70, 290, "пример", 30, "#8b928e"))
def tile(x, y, bg, a, b, c="#fff"):
    return box(x, y, 430, 200, f"background:{bg};color:{c};border-radius:34px", f'<div class="h" style="padding:32px 36px 8px;font-size:56px">{a}</div><div style="padding-left:36px;font:600 34px Inter">{b}</div>')
P["tiles"] = (tile(80, 280, "#1d4ed8", "Бот", "запись клиентов") + tile(540, 280, "#ff5a2c", "Поездка", "план на три дня")
    + tile(80, 510, "#ffd84d", "Текст", "письмо или пост", "#111") + tile(540, 510, "#016030", "Учёба", "разбор темы"))
shoot(__file__, P)
