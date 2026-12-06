"""Teselas continuas de corteza y albura. uv run --with pillow --with numpy python pintar_talla.py"""
from pathlib import Path
import math, random
import numpy as np
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parent / 'texturas'
n = 768
rng = random.Random(48129)
y, x = np.mgrid[:n, :n] * (2 * math.pi / n)
grain = np.random.default_rng(661).normal(0, 2.1, (n, n))
# La veta corre a lo largo de V. Las marcas vuelven al otro borde de la tesela.
for label, base in [('CortezaLira',(142,84,48)), ('AlburaLira',(193,126,72))]:
    phase = x + .10*np.sin(y+.5*np.sin(2*x)) + .06*np.sin(2*y+3*x)
    tint = 9*np.sin(6*phase) + 6*np.sin(15*phase+.9*np.sin(y)) + 3*np.sin(36*phase+2*y) + grain
    img = Image.fromarray(np.uint8(np.clip(np.array(base) + tint[:,:,None]*np.array([1,.78,.47]),0,255)))
    d = ImageDraw.Draw(img)
    def stroke(pts,col,w):
        for dx in (-n,0,n):
            for dy in (-n,0,n):
                if max(p[0] for p in pts)+dx<0 or min(p[0] for p in pts)+dx>n or max(p[1] for p in pts)+dy<0 or min(p[1] for p in pts)+dy>n: continue
                d.line([(round(a+dx),round(b+dy)) for a,b in pts],fill=col,width=w)
    for i in range(1100):
        xx,yy=rng.randrange(n),rng.randrange(n)
        long=rng.uniform(12,155); width=rng.choice((1,1,2,3,4))
        bend=rng.uniform(-12,12); slope=rng.uniform(-.12,.12)
        amount=rng.uniform(-31,36)
        tone=lambda v: tuple(round(np.clip(c+v*m,0,255)) for c,m in zip(base,(1,.79,.53)))
        pts=[(xx+slope*long*t/10+bend*math.sin(t*math.pi/10),yy+long*t/10) for t in range(11)]
        stroke(pts,tone(amount),width)
        if i%9==0: stroke([(a+2.7,b+1) for a,b in pts[1:9]],tone(39),1)
    if label=='CortezaLira':
        for i in range(145):
            xx,yy=rng.randrange(n),rng.randrange(n); w=rng.uniform(8,26); h=rng.uniform(18,74)
            pts=[(xx+w*.18,yy-h*.57),(xx-w*.06,yy-h*.16),(xx-w*.31,yy+h*.03),(xx-w*.40,yy+h*.16),(xx-w*.09,yy+h*.43),(xx+w*.16,yy+h*.59)]
            stroke(pts,(104,63,39),2)
            stroke([(a+2,b-1) for a,b in pts[1:5]],(174,111,63),2)
        for i in range(270):
            xx,yy=rng.randrange(n),rng.randrange(n); w=rng.uniform(3,12);h=rng.uniform(13,55)
            v=rng.uniform(-35,49); color=tone(v)
            pts=[(xx,yy-h*.5),(xx+w*.58,yy-h*.33),(xx+w*.73,yy-h*.06),
                 (xx+w*.34,yy+h*.29),(xx+w*.16,yy+h*.5),(xx-w*.36,yy+h*.10)]
            for dx in (-n,0,n):
                for dy in (-n,0,n):
                    d.polygon([(round(a+dx),round(b+dy)) for a,b in pts],fill=color)
            if i%3==0:stroke(pts[1:4],tone(v+23),2)
    else:
        # Cinco anillos de crecimiento sobre el corte. La sombra corta y la
        # pincelada clara delimitan la veta incluso tras el filtrado del mipmap.
        for j,centre in enumerate((43,169,314,512,672)):
            phase=j*1.73
            def trace(v):
                f=v/n*2*math.pi
                return centre + 18*math.sin(f+phase)+9*math.sin(2*f-phase)+4*math.sin(4*f+.4)
            for y0,y1 in ((-32,180+j*9),(197+j*9,438-j*7),(440-j*7,795)):
                pts=[(trace(v),v) for v in range(y0,y1,3)]
                stroke([(x+4,y) for x,y in pts],(224,158,92),4)
                stroke(pts,(134,83,50),5 if j in (1,3) else 3)
                stroke(pts[len(pts)//4:len(pts)*2//3],(110,66,40),2)
        for j in range(21):
            x0,yy=rng.randrange(n),rng.randrange(n)
            direction=1 if j%2 else -1
            w=rng.uniform(32,126)
            pts=[(x0,yy),(x0+direction*.19*w,yy+2),(x0+direction*.25*w,yy+8),
                 (x0+direction*.59*w,yy+6),(x0+direction*.74*w,yy+11),(x0+direction*w,yy+10)]
            stroke([(x,y+2) for x,y in pts],(220,149,87),3)
            stroke(pts[:3],(104,64,39),4);stroke(pts[2:],(135,84,50),2)
    img.save(root/(label+'.png'))
