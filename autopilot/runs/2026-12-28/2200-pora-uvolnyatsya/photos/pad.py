import numpy as np
from PIL import Image
# имя, кроп слева/сверху/справа/снизу (доли), добавка сверху и затемнение (доли высоты), яркость
for n,l,t,r,b,p,fd,br in [('02-bezos',0,.12,.88,1,.25,.12,.85),('03-musk',.0,.04,.86,1,.16,.14,.88),('04-gates',.06,0,1,1,.14,.14,1.1),('05-laptop',0,0,.95,1,.12,.15,.95)]:
    im=Image.open(n+'.jpg').convert('RGB');W,H=im.size;im=im.crop((int(W*l),int(H*t),int(W*r),int(H*b)));W,H=im.size;P=int(H*p)
    F=int(H*fd)
    a=np.asarray(im).astype('float32')*br
    a[:F]*=(np.linspace(0,1,F)**.8)[:,None,None]
    out=np.full((H+P,W,3),6,'float32');out[P:]=np.maximum(a,6)
    Image.fromarray(out.clip(0,255).astype('uint8')).save(n+'-pad.jpg',quality=94)
