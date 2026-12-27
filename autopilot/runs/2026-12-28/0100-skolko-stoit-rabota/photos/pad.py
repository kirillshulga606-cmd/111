import numpy as np
from PIL import Image
# имя, кроп (x0,x1) или None, добавка сверху и затемнение (доли высоты), яркость
for n,c,p,fd,br in [('02-arnold',None,.20,.10,.95),('03-jobs',(800,2100),.18,.08,1),('04-swift',None,.18,.12,1),('05-contract',None,.10,.35,.8)]:
    im=Image.open(n+'.jpg').convert('RGB')
    if c: im=im.crop((c[0],0,c[1],im.height))
    W,H=im.size;P=int(H*p);F=int(H*fd)
    a=np.asarray(im).astype('float32')*br
    a[:F]*=(np.linspace(0,1,F)**.8)[:,None,None]
    out=np.full((H+P,W,3),6,'float32');out[P:]=np.maximum(a,6)
    Image.fromarray(out.clip(0,255).astype('uint8')).save(n+'-pad.jpg',quality=94)
