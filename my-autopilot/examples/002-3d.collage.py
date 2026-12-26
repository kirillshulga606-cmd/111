from PIL import Image,ImageDraw,ImageFilter,ImageOps
R='/tmp/mi/d/raw/';P='/tmp/mi/d/c/photos/'
def glow(w,h,col=(1,96,48),a=170,base=(14,16,15)):
    c=Image.new('RGBA',(w,h),base+(255,));g=Image.new('RGBA',(w,h));ImageDraw.Draw(g).ellipse([w*.05,h*.12,w*.95,h*.92],fill=col+(a,));c.alpha_composite(g.filter(ImageFilter.GaussianBlur(min(w,h)*.22)));return c
def obj(n,w,h,pad=14,base=(20,22,21),a=110):
    im=Image.open(R+n+'.png').convert('RGBA');im=im.crop(im.getbbox());im.thumbnail((w-2*pad,h-2*pad),Image.LANCZOS)
    c=glow(w,h,a=a,base=base);c.alpha_composite(im,((w-im.width)//2,(h-im.height)//2));return c.convert('RGB')
def fit(n,w,h,cx=.5,cy=.5): return ImageOps.fit(Image.open(R+n).convert('RGB'),(w,h),Image.LANCZOS,centering=(cx,cy))
def canvas(): return Image.new('RGB',(1080,1240),(6,6,6))
# cover: 3 pictures butted together, no gaps
c=canvas()
c.paste(fit('q_ultimatemonsters.jpg',360,940,.36),(0,0))
s=glow(360,940,a=190).convert('RGBA');b=Image.open(R+'m_marble_bust_01.png').convert('RGBA');b=b.crop(b.getbbox());b.thumbnail((350,560),Image.LANCZOS);s.alpha_composite(b,((360-b.width)//2,300));c.paste(s.convert('RGB'),(360,0))
c.paste(fit('q_medievalvillagemegakit.jpg',360,940,.62),(720,0));k=Image.new('L',(1080,1240),0);d=ImageDraw.Draw(k)
for y in range(340): d.line([(0,y),(1080,y)],fill=int(215*min(1,(340-y)/150)))
c.paste((6,6,6),(0,0),k);c.save(P+'cover.jpg',quality=95)
def grid(name,tiles,cols,y0,tw,th):
    c=canvas()
    for i,t in enumerate(tiles): c.paste(t,(i%cols*tw,y0+i//cols*th))
    top=tiles[0].crop((0,0,tw,2)) 
    for i in range(cols): c.paste(tiles[i].crop((0,0,tw,2)).resize((tw,y0)).filter(ImageFilter.GaussianBlur(20)).point(lambda v:v//8),(i*tw,0))
    c.save(P+name+'.jpg',quality=95)
grid('models',[obj(n,360,290) for n in ['m_Camera_01','m_Television_01','m_horse_statue_01','m_rubber_duck_toy','m_modern_arm_chair_01','m_ship_pinnace']],3,280,360,290)
grid('worlds',[fit(f'q_{n}.jpg',540,304) for n in ['sushirestaurantkit','piratekit','stylizednaturemegakit','ultimatespacekit']],2,280,540,304)
grid('mats',[obj('t_'+n,270,290,pad=16,a=60) for n in ['Metal048A','Marble006','Lava004','Ice002','Wood049','Bricks075A','PavingStones070','Onyx015']],4,285,270,290)
grid('sky',[fit(f'h_{n}.png',540,300,.5,.45) for n in ['the_sky_is_on_fire','shanghai_bund','venice_sunset','golden_gate_hills']],2,280,540,300)
