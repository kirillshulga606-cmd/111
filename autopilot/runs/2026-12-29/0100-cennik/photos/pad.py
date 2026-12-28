import numpy as np
from PIL import Image
# имя, кроп (доли), добавка сверху и затемнение (доли высоты), яркость
for n,l,t,r,b,p,fd,br in [('01-cart',.14,0,.84,1,.16,.16,.85),('02-dress',0,.03,1,1,.2,.2,.8),('03-magazines',.2,0,.95,1,.10,.2,.7),('04-breadmaker',.0,.0,.81,1,.26,.14,.8),('05-tag',.08,.12,1,.93,.2,.12,1)]:
    im=Image.open(n+'.jpg').convert('RGB');W,H=im.size;im=im.crop((int(W*l),int(H*t),int(W*r),int(H*b)));W,H=im.size;P=int(H*p);F=int(H*fd)
    a=np.asarray(im).astype('float32')*br
    a[:F]*=(np.linspace(0,1,F)**.8)[:,None,None]
    B=max(0,int(W*1.25)-H-P)  # чёрное поле снизу, чтобы кадр был виден целиком
    if B: a[-H//6:]*=np.linspace(1,0,len(a[-H//6:]))[:,None,None]
    out=np.full((H+P+B,W,3),6,'float32');out[P:P+H]=np.maximum(a,6)
    Image.fromarray(out.clip(0,255).astype('uint8')).save(n+'-pad.jpg',quality=94)
