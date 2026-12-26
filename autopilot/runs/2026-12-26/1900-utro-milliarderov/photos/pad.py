import numpy as np
from PIL import Image
# name, pad fraction of height, fade fraction, brightness
for n,p,fd,br in [('02-jobs',.17,.30,.95),('03-cook',.10,.12,1),('04-branson',.19,.10,1),('05-alarm',.10,.33,.85)]:
    im=Image.open(n+'.jpg').convert('RGB');W,H=im.size;P=int(H*p);F=int(H*fd)
    a=np.asarray(im).astype('float32')*br
    a[:F]*=(np.linspace(0,1,F)**.8)[:,None,None]
    out=np.full((H+P,W,3),6,'float32');out[P:]=np.maximum(a,6)
    # keep original aspect by trimming the sides
    o=Image.fromarray(out.clip(0,255).astype('uint8'));w=int((H+P)*1.5)
    o.save(n+'-pad.jpg',quality=94);print(n,o.size)
