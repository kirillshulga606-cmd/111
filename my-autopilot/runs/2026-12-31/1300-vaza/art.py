import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
f = lambda n: PH/f"f_{n}.png"
P["cover"] = cam(f("cover"), 1.45, 215, 55, h=767, lab="Камера в гостиной")
P["gpt"] = cam(f("gpt"), 1.45, 271, 55, h=767, lab="ChatGPT")
P["gem"] = cam(f("gem"), 1.45, 130, 55, h=767, lab="Gemini")
P["cla"] = cam(f("cla"), 1.45, 271, 55, h=767, lab="Claude")
P["grok"] = cam(f("grok"), 1.45, 271, 55, h=767, lab="Grok")
P["cat"] = cam(f("cat"), 1.45, 85, 55, h=767, lab="Запись нашлась")
shoot(__file__, P)
