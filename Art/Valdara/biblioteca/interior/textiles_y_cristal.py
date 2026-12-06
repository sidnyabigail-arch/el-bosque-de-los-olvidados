"""Pinturas del tapiz y de las hojas que se ven a través del óculo de la sala."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import math, random
out=Path(__file__).resolve().parent/'texturas'
r=random.Random(74)
w,h=750,540
rug=Image.new('RGB',(w,h),(185,164,116)); d=ImageDraw.Draw(rug)
for x in range(0,w,2):
    k=r.randrange(-15,12);d.line((x,0,x,h),fill=(186+k,161+k,115+k))
for i in range(0,h,4):
    d.line((0,i,w,i),fill=(199,177,129))
for i,color,wide in [(9,'#695f38',2),(18,'#787f4a',5),(37,'#737740',2),(44,'#b39363',3),(56,'#67724b',5)]:
    d.rectangle((i,i,w-1-i,h-1-i),outline=color,width=wide)
for i in range(23,w-25,14):
    for yy in (27,h-27):
        d.polygon([(i-5,yy-4),(i+4,yy-2),(i+6,yy+4),(i-2,yy+2)],fill='#6f794d')
for i in range(60,h-50,14):
    for x in (26,w-27):
        d.polygon([(x-4,i-4),(x+2,i),(x+4,i+7),(x-3,i+3)],fill='#728453')
for j in range(4):
    x,y=[(102,93),(w-105,92),(101,h-94),(w-106,h-93)][j]
    for i in range(6):
        a=i*math.pi/3
        d.ellipse((x+10*math.cos(a)-6,y+10*math.sin(a)-6,x+10*math.cos(a)+6,y+10*math.sin(a)+6),fill='#99955f')
rug.save(out/'LinoDeCotejo.png')
w=512; glass=Image.new('RGB',(w,w));p=glass.load()
for y in range(w):
    for x in range(w):
        f=1-min(1,math.hypot(x-284,y-204)/380);v=r.uniform(-3,3)
        p[x,y]=(min(255,round(226+28*f+v)),min(255,round(178+68*f+v)),min(255,round(96+98*f+v)))
d=ImageDraw.Draw(glass)
for i in range(105):
    a=r.uniform(0,math.tau);rr=r.uniform(115,265)
    x,y=255+rr*math.cos(a),255+rr*math.sin(a);angle=r.uniform(0,math.tau)
    length=r.uniform(11,31); wide=length*.40;vx,vy=math.cos(angle),math.sin(angle)
    pts=[(x-length*vx,y-length*vy),(x+wide*vy-vx*5,y-wide*vx-vy*5),(x+length*vx,y+length*vy),(x-wide*vy,y+wide*vx)]
    d.polygon(pts,fill=r.choice(['#dfc883','#d6c279','#e6d193','#d2b56a','#f3deaa']))
glass.filter(ImageFilter.GaussianBlur(1.65)).save(out/'VidrieraDeHojas.png')
