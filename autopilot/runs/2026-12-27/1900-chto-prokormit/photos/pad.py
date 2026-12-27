import numpy as np
from PIL import Image
# имя, добавка сверху и затемнение (доли высоты), яркость
for n,p,fd,br in [('02-zuck',.18,.10,.95),('03-bezos',.22,.12,.9),('04-altman',.20,.12,.95)]:
    im=Image.open(n+'.jpg').convert('RGB');W,H=im.size;P=int(H*p);F=int(H*fd)
    a=np.asarray(im).astype('float32')*br
    a[:F]*=(np.linspace(0,1,F)**.8)[:,None,None]
    out=np.full((H+P,W,3),6,'float32');out[P:]=np.maximum(a,6)
    Image.fromarray(out.clip(0,255).astype('uint8')).save(n+'-pad.jpg',quality=94)
