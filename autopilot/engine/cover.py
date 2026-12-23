"""Обложка «все герои вместе» (Босс 23.12): вертикальные полосы с лицами, как в выпусках №006-020.

usage: python3 cover.py SPEC.json      собрать photos/<slides[0].photo> из slides[0].faces
       python3 cover.py check SPEC.json  проверить правило: все герои на обложке, имя каждого в заголовке его слайда

В SPEC.json:
  "heroes": ["Безос", "Маск", "Хуанг"]          все люди карусели, как они названы в заголовках; [] = людей в карусели нет
  slides[0]: "photo": "01-cover.jpg", "pos": "50% 0%",
             "faces": [{"name": "Безос", "photo": "c-bezos.jpg", "head": [x0, y0, x1, y1]}, ...]
head = голова в пикселях исходника: левый край, макушка, правый край, подбородок. Исходники лежат в photos/.
Копия скрипта: /mnt/project-files/autopilot/cover.py. Правишь здесь, обнови и там.
"""
import json, os, re, sys

W, H = 2160, 2480            # кадр обложки gen6 (1080x1240), вдвое крупнее
TOP, GAP = 560, 6            # макушки ниже шапки; чёрная линия между полосами
MAX_HEROES = 5
BLACK = (6, 6, 6)


def named(name, head):
    """Есть ли имя в заголовке. Падеж может меняться: сравниваем без двух последних букв."""
    text = re.sub(r"[^0-9a-zа-я]+", " ", re.sub(r"<[^>]+>", " ", head).lower().replace("ё", "е")).split()
    words = re.sub(r"[^0-9a-zа-я]+", " ", name.lower().replace("ё", "е")).split()
    if not words:
        return False
    w = words[-1]                                            # фамилия или единственное слово
    stem = w[:-2] if len(w) > 5 else w[:-1] if len(w) > 4 else w
    return any(t.startswith(stem) and len(t) <= len(w) + 3 for t in text)


def problems(spec):
    heroes, first = spec.get("heroes"), spec["slides"][0] if spec.get("slides") else {}
    if not isinstance(heroes, list):
        return ["heroes: список всех людей карусели (Босс 23.12); если людей нет, []"]
    if len(heroes) == 1:
        bad = [] if named(heroes[0], first.get("head", "")) else [f"обложка: в крупном заголовке нет имени «{heroes[0]}» (Босс 23.12)"]
    else:                                                    # обложка общая («5 миллиардеров о…»), имена на слайдах героев
        inner = [s.get("head", "") for s in spec["slides"][1:]]
        bad = [f"нет слайда, где «{h}» назван в крупном заголовке (Босс 23.12)" for h in heroes if not any(named(h, x) for x in inner)]
    if len(heroes) > MAX_HEROES:
        bad.append(f"heroes: не больше {MAX_HEROES} героев, иначе лица на обложке мелкие")
    if len(heroes) > 1:
        faces = [f.get("name") for f in first.get("faces", [])]
        if sorted(faces) != sorted(heroes):
            bad.append(f"slides[0].faces: на обложке должны быть все герои {heroes}, сейчас {faces}")
    return bad


def strip(im, head, w):
    """Полоса w x H: голова по центру, макушка на TOP."""
    from PIL import Image, ImageFilter
    x0, y0, x1, y1 = head
    k = min(w * 0.86 / (x1 - x0), 760 / (y1 - y0))           # голова целиком в полосе
    cx, sw = (x0 + x1) / 2, w / k
    if sw > im.width:                                        # исходник уже полосы: увеличиваем до её ширины
        k, sw = w / im.width, im.width
    left = min(max(0, cx - sw / 2), im.width - sw)
    part = im.crop((round(left), 0, round(left + sw), im.height)).resize((w, round(im.height * k)), Image.LANCZOS)
    dy = TOP - round(y0 * k)
    out = Image.new("RGB", (w, H), BLACK)
    if dy > 0:                                               # над головой мало места: продолжаем фон вверх
        sky = part.crop((0, 0, w, 12)).resize((w, dy + 40)).filter(ImageFilter.GaussianBlur(30))
        out.paste(sky, (0, 0))
        out.paste(part, (0, dy))
        out.paste(sky.crop((0, dy, w, dy + 40)), (0, dy), Image.linear_gradient("L").rotate(180).resize((w, 40)))
    else:
        out.paste(part, (0, dy))
    end = dy + part.height
    if end < H:                                              # низ кадра короче полосы: мягко в чёрный
        m = Image.linear_gradient("L").resize((w, 300))
        out.paste(BLACK, (0, end - 300, w, end), m)
    return out


def build(spec, photos):
    from PIL import Image
    first = spec["slides"][0]
    faces = first["faces"]
    out, n = Image.new("RGB", (W, H), BLACK), len(faces)
    for i, f in enumerate(faces):
        a, b = round(i * W / n), round((i + 1) * W / n)
        im = Image.open(os.path.join(photos, f["photo"])).convert("RGB")
        out.paste(strip(im, f["head"], b - a - (GAP if i < n - 1 else 0)), (a, 0))
    m = Image.linear_gradient("L").rotate(180).point(lambda v: min(215, int(v * 1.5))).resize((W, TOP))
    out.paste(BLACK, (0, 0, W, TOP), m)                      # тёмный верх под шапку
    path = os.path.join(photos, first["photo"])
    if first["photo"] in {f["photo"] for f in faces}:
        sys.exit("slides[0].photo это файл коллажа, он не может совпадать с исходником")
    out.save(path, quality=94)
    return path


if __name__ == "__main__":
    a = sys.argv[1:]
    p = a[-1] if a else sys.exit(__doc__)
    spec = json.load(open(p, encoding="utf-8"))
    bad = problems(spec)
    if a[0] == "check":
        print("\n".join(bad) or "ok")
        sys.exit(1 if bad else 0)
    if bad:
        print("\n".join(bad))
        sys.exit(1)
    if spec["slides"][0].get("faces"):
        print(build(spec, spec.get("photos_dir") or os.path.join(os.path.dirname(os.path.abspath(p)), "photos")))
