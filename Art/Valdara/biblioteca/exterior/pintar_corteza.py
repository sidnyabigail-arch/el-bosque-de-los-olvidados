"""Pinta un cuadrado repetible de corteza de siena, laminillas y cojines de musgo."""
from pathlib import Path
import math
import random
from PIL import Image, ImageDraw

side=768
rng=random.Random(3924)
im=Image.new('RGB',(side,side),'#825738')
brush=ImageDraw.Draw(im)
palette=['#8e603c','#a37045','#96613c','#8b5a37','#9c704a','#aa7950']
for k in range(22):
    x=k*side/22
    pts=[(x+7*math.sin(y*2*math.pi/side+k),y) for y in range(-16,side+22,16)]
    brush.line(pts, fill=palette[k%6],width=28)

def polygon(pts,col):
    left=min(x for x,y in pts);right=max(x for x,y in pts)
    top=min(y for x,y in pts);bottom=max(y for x,y in pts)
    xs=[0]+([-side] if right>=side else [])+([side] if left<0 else [])
    ys=[0]+([-side] if bottom>=side else [])+([side] if top<0 else [])
    for dx in xs:
        for dy in ys:
            brush.polygon([(x+dx,y+dy) for x,y in pts],fill=col)

def dab(x,y,w,h,skew,col):
    polygon([(x-w*.22+skew,y-h),(x+w*.34+skew,y-h*.76),(x+w*.57,y-h*.09),
             (x+w*.30,y+h*.75),(x-w*.18-skew*.32,y+h),(x-w*.46,y+h*.5),(x-w*.49,y-h*.27)],col)

def fissure(x,y,l,angle,width,color):
    pts=[]
    for i in range(9):
        t=i/8
        pts.append((x+angle*t+2.2*math.sin(t*math.pi*4+.8)+rng.uniform(-1,1),y+t*l))
    polygon(pts+[(x+width*math.sin(math.pi*t/8)**.6,y) for t,(x,y) in reversed(list(enumerate(pts)))],color)

# Grandes placas imbricadas. Las vetas se afilan al llegar al borde de la placa inferior.
for col in range(14):
    for row in range(7):
        x=col*side/14+rng.uniform(-13,11)
        y=(row+.5*(col%2))*side/7+rng.uniform(-15,15)
        h=rng.uniform(88,141);w=rng.uniform(42,69);skew=rng.uniform(-18,21)
        dab(x-3.3,y+4,w,h,skew,'#604632')
        dab(x,y,w,h,skew,rng.choice(palette))
        fissure(x-w*.32,y-h*.48,h*rng.uniform(.58,1.1),-skew,rng.uniform(2,4),rng.choice(('#be9262','#b88759','#c99c64')))
        for n in range(5):
            px=x+rng.uniform(-.29,.34)*w;py=y+rng.uniform(-.67,.49)*h
            fissure(px,py,rng.uniform(.15,.57)*h,-skew*.38,rng.uniform(1.0,2.8),rng.choice(('#744d34','#a97e54','#bc8b5a','#9c7050')))
for k in range(1150):
    dab(rng.randrange(side),rng.randrange(side),rng.uniform(.7,3),rng.uniform(1,5),rng.uniform(-2,2),rng.choice(palette))

# Lechos discontinuos de pigmento oliva y liquen. Se pierde su contorno en pequeñas
# rosetas, esporas y hojas de otros tonos sobre la madera que aflora entre ellas.
for cx,cy,rx,ry in [(125,82,49,125),(485,265,83,97),(390,441,35,51),(630,643,91,132),
                     (607,700,38,81),(55,375,27,40),(240,708,42,64),(721,184,36,53)]:
    dabs=[]
    for n in range(int(rx*ry/29)):
        a=rng.random()*2*math.pi
        r=math.sqrt(rng.random())
        t=math.sin(a)*r
        x=cx+math.cos(a)*rx*r+14*math.sin(t*2.7)+7*t
        y=cy+ry*t
        if r>.66 and rng.random()<(r-.64)*2.15:continue
        dabs.append((x,y,rng.uniform(4,12)*(1.25-r*.39),rng.uniform(-.95,.95),r))
    for x,y,h,a,r in dabs:
        dab(x,y,h*1.8,h,a*h*.71,rng.choice(('#67613b','#716b3e','#726640','#777044','#866f46','#736439')))
    for x,y,h,a,r in dabs:
        if rng.random()>.81:continue
        w=h*rng.uniform(.56,.93);q=rng.uniform(0,2*math.pi)
        px=x+math.cos(q)*h*.52;py=y+math.sin(q)*h*.52
        col=rng.choice(('#95914b','#a29a54','#aa9f55','#96974a','#91904e','#aca768','#9e9d59'))
        dab(px,py,w,h*.63,a*h*.58,col)
        if rng.random()<.51:dab(px-1.3,py-1.9,w*.42,h*.34,a*h*.18,'#b4aa66')
    for n in range(17):
        a=rng.random()*2*math.pi
        x=cx+1.19*rx*math.cos(a);y=cy+1.18*ry*math.sin(a)
        dab(x,y,rng.uniform(1.7,4.7),rng.uniform(2,7),rng.uniform(-2,2),'#9b9152')
im.save(Path(__file__).resolve().parent/'CortezaEscamadaLira.png',optimize=True)
