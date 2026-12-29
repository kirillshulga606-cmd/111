import sys, pathlib, subprocess
here = pathlib.Path(__file__).resolve().parent
v = ('<meta charset="utf-8"><style>*{margin:0;padding:0;box-sizing:border-box}body{width:1280px;height:720px;overflow:hidden;background:#060606;color:#FDFDFD;position:relative;font-family:\'Inter Display\';font-weight:800;text-align:center}div,img{position:absolute}</style>'
     f'<div style="left:0;width:1280px;top:26px;font-size:46px">ЗНАЕШЬ, КЕМ БЫЛИ</div><div style="left:0;width:1280px;top:86px;font-size:68px"><span style="background:#016030;font-style:italic;padding:0 24px 8px;display:inline-block;line-height:1.12">твои прадеды?</span></div>'
     f'<img src="file://{here}/photos/tree.jpg" style="left:240px;top:200px;width:800px;height:440px;border-radius:22px;box-shadow:0 0 0 2px #333">'
     '<div style="left:0;width:1280px;top:660px;font-size:36px">Нейросеть поищет их по архивам</div>')
(here / ".t.html").write_text(v, encoding="utf-8")
js = f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:1280,height:720}},deviceScaleFactor:2}});await p.goto('file://{here}/.t.html');await p.evaluate(async()=>{{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()))}});await p.screenshot({{path:'{here}/telegram.png'}});await b.close()}})()"
subprocess.run(["node", "-e", js], check=True); (here / ".t.html").unlink()
