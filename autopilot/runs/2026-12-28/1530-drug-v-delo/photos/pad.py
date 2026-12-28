import numpy as np
from PIL import Image
# имя, кроп слева/сверху/справа/снизу (доли), добавка сверху и затемнение (доли высоты), яркость
for n,l,t,r,b,p,fd,br in [('02-zuckerberg',.06,.06,.94,1,.19,.16,.85),('03-gates',.06,0,.94,1,.17,.12,.95),('04-jobs',.0,.13,1,.62,.2,.12,1.0),('05-handshake',0,.05,1,1,.05,.2,.85)]:
    im=Image.open(n+'.jpg').convert('RGB');W,H=im.size;im=im.crop((int(W*l),int(H*t),int(W*r),int(H*b)));W,H=im.size;P=int(H*p)
    F=int(H*fd)
    a=np.asarray(im).astype('float32')*br
    a[:F]*=(np.linspace(0,1,F)**.8)[:,None,None]
    out=np.full((H+P,W,3),6,'float32');out[P:]=np.maximum(a,6)
    Image.fromarray(out.clip(0,255).astype('uint8')).save(n+'-pad.jpg',quality=94)
