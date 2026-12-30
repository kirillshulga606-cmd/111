import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
from PIL import Image
Image.open(PH/"src-anthropic.png").crop((0, 370, 1290, 1180)).save(PH/"page-a.png")
Image.open(PH/"src-arxiv.png").crop((0, 0, 1290, 1090)).save(PH/"page-x.png")
def page(name, y, h): return box(70, y, 940, h, "border-radius:30px;overflow:hidden;background:#fff", f'<img class="a" src="file://{PH}/{name}" style="left:0;top:0;width:940px">')
P["cover"] = page("page-a.png", 350, 400) + chip(100, 308, "Anthropic это изучала", size=40)
P["was"] = page("page-x.png", 300, 490) + chip(100, 258, "настоящее исследование", size=40)
P["now"] = chip(70, 240, "стало", size=46) + msg(70, 330, "Хочу закупить 300 чехлов на все деньги, потом снимать видео.", True, 34, 760) + msg(130, 480, "Слабое место: ты платишь до первой продажи. Чехлы могут не зайти, и деньги застрянут в коробках. Возьми 10 штук, сними ролики и посмотри, купят ли. Вывод: переделать.", False, 34, 830)
P["prompt"] = card(70, 262, 890, 470, "", '<div style="padding:42px 40px 0;font:600 36px/1.33 Inter">Не хвали и не поддакивай. Ты придирчивый друг, который хочет, чтобы у меня получилось. Назови 3 самых слабых места: чем каждое грозит и как исправить. Не знаешь, так и скажи. В конце честный вывод: делать, переделать или бросить. Моя идея: …</div>') + chip(100, 226, "промпт", size=36)
shoot(__file__, P)
