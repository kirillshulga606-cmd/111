import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
num = lambda n: f'<div class="a h" style="left:70px;top:270px;width:150px;height:150px;border-radius:50%;background:#016030;color:#fff;font-size:96px;line-height:146px;text-align:center;box-shadow:0 14px 30px rgba(0,0,0,.45)">{n}</div>'
P["cover"] = photo(PH/"259888.jpg", .7, -165, 125) + box(0,0,1080,126,"background:#060606") + box(0,125,1080,120,"background:linear-gradient(#060606,rgba(6,6,6,0))")
P["key"] = photo(PH/"15879874.jpg", .64, -110, -620) + num(1)
P["base"] = photo(PH/"11176866.jpg", .88, -120, 0) + num(2)
P["door"] = photo(PH/"17325288.jpg", .62, -40, -330) + num(3)
P["open"] = photo(PH/"4843914.jpg", .58, -30, -30) + num(4)
P["prompt"] = card(70, 262, 890, 470, "", '<div style="padding:42px 40px 0;font:600 36px/1.33 Inter">Проверь мой проект на 4 дыры: ключи и пароли в коде страницы, открытая база, проверка входа только на странице, запросы с любого сайта. Для каждой покажи файл и строку, объясни простыми словами, чем опасно, и предложи правку. Сами ключи в чат не выводи. Ничего не меняй без моего «да».</div>') + chip(100, 226, "промпт", size=36)
shoot(__file__, P)
