"""Vidrio soplado ámbar de la biblioteca, antes de la carpintería de sus ocho radios."""
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw

size=512
rng=random.Random(45009)
def noise(scale):
    side=math.ceil(size/scale)
    layer=Image.new('L',(side,side))
    layer.putdata([rng.randrange(256) for _ in range(side*side)])
    return layer.resize((size,size),Image.Resampling.BICUBIC)
coarse=noise(45).load(); fine=noise(11).load();grain=noise(2).load()
knots=[(0.,(124,67,30)),(.23,(169,93,28)),(.45,(217,135,39)),(.63,(242,172,50)),
       (.79,(254,200,78)),(.90,(255,224,125)),(1.,(255,242,177))]
def palette(v):
    v=max(0,min(1,v))
    for (a,ca),(b,cb) in zip(knots,knots[1:]):
        if v<=b:return tuple(round(c+(d-c)*(v-a)/(b-a)) for c,d in zip(ca,cb))
im=Image.new('RGB',(size,size))
px=im.load()
for y in range(size):
    for x in range(size):
        u=(x+.5)/size*2-1;v=(y+.5)/size*2-1
        r=math.hypot(u,v);a=math.atan2(v,u)
        # Dos focos descentrados y el borde ahumado varían el espesor del vidrio.
        sun=.40*math.exp(-((u+.42)**2/.10+(v-.27)**2/.20))+.41*math.exp(-((u-.40)**2/.16+(v+.28)**2/.10))
        clouds=(coarse[x,y]-125)/255*.24+(fine[x,y]-122)/255*.10+(grain[x,y]-125)/255*.025
        e=.56+sun-.22*r*r-.23*max(0,r-.76)/.24+clouds
        e+=.055*math.cos(3*a+.5)+.038*math.sin(8*a+9*r)
        px[x,y]=palette(e)
d=ImageDraw.Draw(im,'RGBA')
for i in range(170):
    x,y=rng.randrange(size),rng.randrange(size)
    if math.hypot(x-size*.5,y-size*.5)>size*.47:continue
    w,h=rng.uniform(.8,3.2),rng.uniform(.9,5.8)
    d.ellipse((x-w,y-h,x+w,y+h),outline=(255,233,144,rng.randrange(55,135)),width=1)
    if i%3==0:d.arc((x-w,y-h,x+w,y+h),20,135,(142,84,27,70),width=1)
# Sombras de hojas y reflejos menudos entre los radios.
for cx,cy,lx,ly in [(90,171,40,58),(315,411,31,34),(359,189,26,27),(227,82,42,15)]:
    for i in range(16):
        x=rng.gauss(cx,lx*.43);y=rng.gauss(cy,ly*.44);w=rng.uniform(2.1,5.2);h=rng.uniform(2.7,8.5)
        d.polygon([(x-w,y),(x-w*.3,y-h),(x+w*.7,y-h*.63),(x+w,y),(x+w*.35,y+h),(x-w*.71,y+h*.44)],
                  fill=rng.choice([(239,176,55,73),(255,224,107,95),(184,108,20,66)]))
im.save(Path(__file__).resolve().parent/'VidrieraExteriorLira.png',optimize=True)
