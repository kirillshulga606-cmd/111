"""Кадры из роликов и картинок автора (launch/ в репозитории wet-pixels). Нарисована только карточка с примером запроса."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
def im(n, x, y, w, iw, h, ix=0, iy=0): return box(x, y, w, h, "overflow:hidden", f'<img class="a" src="file://{PH}/{n}.png" style="left:{ix}px;top:{iy}px;width:{iw}px;image-rendering:pixelated">')
def top(y=100, h=170): return box(0, y, 1080, h, "background:linear-gradient(#060606,rgba(6,6,6,0))")
bg = box(0, 0, 1080, 1240, "background:#060606")
P["cover"] = bg + im("mg_1", 0, 100, 1080, 1536, 864, -230, 0) + top()
P["whale"] = bg + im("bigger-fish", 0, 100, 1080, 1440, 810, -215, -60) + top()
P["ask"] = bg + im("lw_12", 0, 190, 1080, 1536, 620, -456, -110) + top(190, 120) + card(70, 225, 560, 0, "padding:30px 34px;border-radius:30px", '<div style="font:700 30px/1.2 Inter;color:#016030;margin-bottom:12px">Пример запроса</div><div style="font:600 38px/1.3 Inter">Нарисуй рыжего кота с фонариком, 32 на 32 пикселя. Сделай шаг в 6 кадров. Отдай файл для игры.</div>')
P["weather"] = bg + im("mg_19.5", 0, 130, 1080, 1560, 320, -480, -330) + im("mg_21", 0, 456, 1080, 1560, 320, -460, -330) + top(130, 110)
shoot(__file__, P)
