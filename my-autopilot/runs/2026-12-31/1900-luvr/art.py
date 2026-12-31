import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from common import *
PH = pathlib.Path(__file__).resolve().parent / "photos"; P = {}
f = lambda n: PH/f"f_{n}.png"
P["cover"] = cam(f("cover"), 1.58, 0, 12, h=800, lab="Лувр, камера 4")
P["gpt"] = cam(f("gpt"), 1.5, 0, 12, h=800, lab="ChatGPT")
P["cla"] = cam(f("cla"), 1.5, 0, 12, h=800, lab="Claude")
P["gem"] = cam(f("gem"), 1.5, 0, 12, h=800, lab="Gemini")
P["grok"] = cam(f("grok"), 1.5, 0, 12, h=800, lab="Grok")
shoot(__file__, P)
