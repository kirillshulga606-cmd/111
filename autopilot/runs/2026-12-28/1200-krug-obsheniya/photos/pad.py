import numpy as np
from PIL import Image
# имя, кроп слева/справа (доли), добавка сверху и затемнение (доли высоты), яркость
for n,l,r,p,fd,br in [('02-buffett',.1,.92,.22,.1,1.0),('03-bezos',.12,1,.08,.12,1.0),('04-jobs',.02,.98,.2,.14,.8),('05-friends',.14,.92,-.12,.2,.85)]:
    im=Image.open(n+'.jpg').convert('RGB');W,H=im.size;im=im.crop((int(W*l),0,int(W*r),H));W,H=im.size;P=int(H*p)
    if P<0: im=im.crop((0,-P,W,H));H+=P;P=0  # минус: срезать верх
    F=int(H*fd)
    a=np.asarray(im).astype('float32')*br
    a[:F]*=(np.linspace(0,1,F)**.8)[:,None,None]
    out=np.full((H+P,W,3),6,'float32');out[P:]=np.maximum(a,6)
    Image.fromarray(out.clip(0,255).astype('uint8')).save(n+'-pad.jpg',quality=94)
