#!/usr/bin/env python3
# Копия из «Молодого успеха» (29.12) со СВОИМ реестром MY. Только для настоящих фото, свои рендеры не проверять.
"""Реестр использованных фото. Правило Босса 22.12: фото, которое хоть раз было
в любом выпуске на любом слайде, больше не используется никогда.

Сравнение идёт по содержанию кадра (SIFT + гомография), а не по имени файла: ловит тот же снимок
после кропа, уменьшения, ч/б, затемнения, отзеркаливания и внутри коллажа.

usage:
  photo_registry.py check SPEC.json | ФОТО [ФОТО ...]   код 0 = все новые, 1 = есть повтор, 2 = проверить не удалось
  photo_registry.py stock [slug ...]                    какие кадры photostock ещё свободны
  photo_registry.py add SPEC.json                       записать фото выпуска в реестр (upload.py делает сам)

Кадр с той же съёмки (та же одежда и фон) тоже считается повтором: зритель видит ту же фотографию.

Реестр: /mnt/project-files/photo-registry/ (уменьшенные копии) + index.json (где использовано). Записи не удалять.
Копия этого скрипта лежит там же, чтобы работать из любой ветки; правишь здесь, обнови и там.
"""
import os, sys, json, glob, subprocess, tempfile
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")   # параллелим сами, по записям реестра
from concurrent.futures import ThreadPoolExecutor

REG = "/mnt/project-files/my/photo-registry"   # общая папка: видна всем тредам и веткам
INDEX = os.path.join(REG, "index.json")
STOCK = "/mnt/project-files/photostock"
SIDE, FEATURES, RATIO, MIN_INLIERS = 1200, 1500, 0.75, 9


def need_cv2():
    try:
        import cv2
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages",
                        "opencv-python-headless", "numpy"], stdout=subprocess.DEVNULL)
        import importlib
        importlib.invalidate_caches()
        try:
            import cv2
        except ImportError:
            print("НЕ ПРОВЕРЕНО: не ставится opencv-python-headless (pip install). Без проверки не публиковать.")
            sys.exit(2)
    cv2.setNumThreads(1)
    return cv2


def load(path, side=SIDE):
    """Цветная картинка с длинной стороной не больше side."""
    cv2 = need_cv2()
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None:
        raise ValueError(f"не открывается картинка: {path}")
    k = side / max(im.shape[:2])
    return cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im


def features(im, flip=False):
    cv2 = need_cv2()
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    if flip:
        g = cv2.flip(g, 1)
    # выравнивание контраста: слайды затемнены градиентом
    g = cv2.createCLAHE(3.0, (8, 8)).apply(g)
    kp, d = cv2.SIFT_create(nfeatures=FEATURES, contrastThreshold=0.02).detectAndCompute(g, None)
    return [k.pt for k in kp], unit(d)


def unit(d):
    if d is not None:
        d = d.astype("float32")
        d = d / ((d * d).sum(axis=1, keepdims=True) ** 0.5 + 1e-7)
    return d


def registry_features(name):
    """Признаки кадра реестра с кэшем в /tmp: первый запуск ~20 с, дальше быстро."""
    import numpy as np
    need_cv2()
    path = os.path.join(REG, name)
    cache = os.path.join(tempfile.gettempdir(), f"photo-registry-{FEATURES}", f"{name}-{os.path.getsize(path)}.npz")
    if os.path.exists(cache):
        z = np.load(cache)
        return [tuple(p) for p in z["pts"]], unit(z["desc"]) if len(z["pts"]) else None
    pts, d = features(load(path))
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    tmp = f"{cache}.{os.getpid()}.npz"
    np.savez(tmp, pts=np.float32(pts), desc=np.zeros((0, 128), "uint8") if d is None else (d * 512).clip(0, 255).astype("uint8"))
    os.replace(tmp, cache)
    return pts, d


def inliers(a, b):
    """Сколько точек кадра a ложатся на кадр b одним правдоподобным преобразованием."""
    cv2 = need_cv2()
    import numpy as np
    (pa, da), (pb, db) = a, b
    if da is None or db is None or len(pa) < 8 or len(pb) < 8:
        return 0
    # признаки нормированы, поэтому квадрат расстояния = 2 - 2 * скалярное произведение (в 3 раза быстрее BFMatcher)
    sim = da @ db.T
    two = np.argpartition(-sim, 1, axis=1)[:, :2]
    rows = np.arange(len(da))
    best, second = sim[rows, two[:, 0]], sim[rows, two[:, 1]]
    good = (2 - 2 * best) < RATIO ** 2 * (2 - 2 * second)
    if good.sum() < 8:
        return 0
    src, dst = np.float32(pa)[good], np.float32(pb)[two[good, 0]]
    # одно и то же фото отличается только масштабом, сдвигом и малым поворотом
    M, mask = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=5, maxIters=5000)
    if M is None:
        return 0
    scale = float(np.hypot(M[0, 0], M[1, 0]))
    angle = abs(float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))))
    if not 0.08 < scale < 12 or angle > 15:
        return 0
    ok = mask.ravel() == 1
    # разные точки, а не одна повторяющаяся деталь
    return min(len({tuple(p) for p in src[ok].round().astype(int)}), len({tuple(p) for p in dst[ok].round().astype(int)}))


def read_index():
    return json.load(open(INDEX, encoding="utf-8")) if os.path.exists(INDEX) else []


def write_index(idx):
    os.makedirs(REG, exist_ok=True)
    tmp = INDEX + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps(e, ensure_ascii=False) for e in idx) + "\n]\n")
    os.replace(tmp, INDEX)


def used_text(e):
    return ", ".join(f"{u['issue']} слайд {u['slide']}" for u in e["used"])


def registry(skip_id=None):
    """[(запись, признаки)]. skip_id: выпуск, который сейчас собираем (повторный запуск не повтор)."""
    idx = [e for e in read_index() if any(u["id"] != skip_id for u in e["used"])]
    if not idx and not os.path.isdir("/mnt/project-files/my"):   # пустой реестр MY это норма, а вот без общей папки не проверить
        print(f"НЕ ПРОВЕРЕНО: папка проекта не найдена, реестр {REG} недоступен.")
        sys.exit(2)
    with ThreadPoolExecutor() as ex:
        return list(ex.map(lambda e: (e, registry_features(e["file"])), idx))


def find(path, reg):
    """Лучшее совпадение: (точек, запись) или (n, None)."""
    im = load(path)
    variants = [features(im), features(im, flip=True)]
    with ThreadPoolExecutor() as ex:
        scores = list(ex.map(lambda r: max(inliers(v, r[1]) for v in variants), reg))
    n = max(scores, default=0)
    return n, (reg[scores.index(n)][0] if n >= MIN_INLIERS else None)


def spec_photos(spec_path):
    spec = json.load(open(spec_path, encoding="utf-8"))
    d = spec.get("photos_dir", os.path.join(os.path.dirname(os.path.abspath(spec_path)), "photos"))
    out = []
    for i, s in enumerate(spec["slides"], 1):
        # обложка «все герои вместе» (Босс 23.12): проверяем исходники коллажа, а не сам коллаж
        out += [(i, os.path.join(d, p)) for p in ([f["photo"] for f in s["faces"]] if s.get("faces") else [s["photo"]])]
    return spec, out


def check(photos, skip_id=None, cover=0):
    """Список повторов (текст). Пусто = все кадры новые.
    cover: сколько первых кадров это лица обложки-коллажа; им можно совпасть с внутренним слайдом этой же карусели."""
    reg, bad = registry(skip_id), []
    seen = []
    for k, (name, p) in enumerate(photos):
        n, hit = find(p, reg)
        f = features(load(p))
        twin = next((s for j, (s, g) in enumerate(seen) if not (j < cover <= k) and inliers(f, g) >= MIN_INLIERS), None)
        seen.append((name, f))
        if hit:
            bad.append(f"ПОВТОР {name} {os.path.basename(p)}: этот снимок или кадр с той же съёмки уже был в {used_text(hit)} (реестр {hit['file']}, точек {n})")
            print(bad[-1])
        elif twin is not None:
            bad.append(f"ПОВТОР {name} {os.path.basename(p)}: тот же кадр, что {twin} в этой же проверке")
            print(bad[-1])
        else:
            print(f"НОВОЕ  {name} {os.path.basename(p)} (точек {n})")
    return bad


def check_spec(spec_path):
    spec, photos = spec_photos(spec_path)
    return check([(f"слайд {i}", p) for i, p in photos], spec["id"], len(spec["slides"][0].get("faces") or []))


def add_photo(idx, path, name, use):
    cv2 = need_cv2()
    os.makedirs(REG, exist_ok=True)
    cv2.imwrite(os.path.join(REG, name), load(path), [cv2.IMWRITE_JPEG_QUALITY, 82])
    old = next((e for e in idx if e["file"] == name), None)
    if old:
        old["used"] = [use]
    else:
        idx.append({"file": name, "used": [use]})


def add_spec(spec_path):
    spec, photos = spec_photos(spec_path)
    idx = read_index()
    names = [f"{i:02d}" for i, _ in photos]
    for k, (i, p) in enumerate(photos):
        nth = names[:k].count(names[k])                      # несколько лиц обложки: 01, 01-2, 01-3
        add_photo(idx, p, f"{spec['id']}-{i:02d}{f'-{nth + 1}' if nth else ''}.jpg", {"id": spec["id"], "issue": spec["issue"].split("·")[0].strip(), "slide": i})
    write_index(idx)
    print(f"В реестр записано {len(photos)} фото выпуска {spec['id']}, всего {len(idx)}")


def stock(slugs):
    reg = registry()
    for s in slugs or sorted(os.listdir(STOCK)):
        fs = sorted(f for f in glob.glob(f"{STOCK}/{s}/*.jpg") if os.path.basename(f) != "sheet.jpg")
        if not fs:
            continue
        free, used = [], []
        for f in fs:
            _, hit = find(f, reg)
            (used if hit else free).append(os.path.basename(f)[:-4] + (f" ({used_text(hit)})" if hit else ""))
        print(f"{s}: свободны {', '.join(free) or 'НЕТ'}; использованы: {', '.join(used) or 'нет'}", flush=True)


if __name__ == "__main__":
    cmd, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if cmd == "check" and args:
        bad = check_spec(args[0]) if args[0].endswith(".json") else check([(f"фото {i}", p) for i, p in enumerate(args, 1)])
        print("ИТОГ: " + (f"{len(bad)} повтор(ов), заменить" if bad else "все фото новые"))
        sys.exit(1 if bad else 0)
    elif cmd == "stock":
        stock(args)
    elif cmd == "add" and len(args) == 1:
        add_spec(args[0])
    else:
        sys.exit(__doc__)
