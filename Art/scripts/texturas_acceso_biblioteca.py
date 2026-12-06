"""Teselas originales de 512 px para el portal de Lira. Ejecutar con python3 desde la raíz."""
import math
import random
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

base=Path(__file__).resolve().parents[1]/'Valdara/biblioteca/exterior'
size=512

def tile(name,background,draw):
    shapes=[]
    def path(d,tone,width=0):
        color=f'#{tone:02x}{tone:02x}{tone:02x}'
        paint=(f'fill="none" stroke="{color}" stroke-linecap="round" stroke-linejoin="round" stroke-width="{width:.2f}"'
               if width else f'fill="{color}"')
        shapes.append(f'<path d="{d}" {paint}/>')
    draw(path)
    # La tesela incorpora sus ocho vecinos para que las líneas pasen de borde a borde.
    cells=''.join(f'<use xlink:href="#p" transform="translate({i*size},{j*size})"/>' for i in (-1,0,1) for j in (-1,0,1))
    doc=f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="512" height="512"><rect width="512" height="512" fill="{background}"/><defs><g id="p">{"".join(shapes)}</g></defs>{cells}</svg>'
    with TemporaryDirectory() as d:
        svg=Path(d)/'tile.svg'; svg.write_text(doc)
        subprocess.run(['magick','-background','none',str(svg),'-alpha','remove','-colorspace','sRGB','-type','Grayscale',str(base/(name+'.png'))],check=True)

def wood(path,bark):
    rr=random.Random(517 if bark else 791)
    gap=14 if bark else 23
    for i in range(0,size,gap):
        phase=rr.uniform(0,math.tau)
        def X(y):
            return i+9*math.sin(math.tau*y/512+phase)+4*math.sin(math.tau*y/256+phase*1.9)
        pts=' '.join(f'{X(y):.1f},{y}' for y in range(0,513,8))
        path('M'+pts,rr.randrange(140,183) if bark else rr.randrange(163,196),rr.uniform(2.6,5.3) if bark else rr.uniform(.9,2.3))
        for j in range(7):
            yy=rr.randint(0,512)
            length=rr.randint(22,84); a=X(yy)
            path(f'M{a+2:.2f},{yy} q5,{-length*.18:.2f} 2,{-length*.43:.2f} t1,{-length*.5:.2f}',
                 rr.randrange(207,235),rr.uniform(1.1,3.2))
            if bark:
                path(f'M{a+5:.2f},{yy+1} q-4,18 2,32 t-1,19',rr.randrange(161,202),rr.uniform(1,2))
    for j in range(16 if bark else 8):
        x=rr.uniform(0,size); y=rr.uniform(0,size); w=rr.uniform(2,7); h=rr.uniform(9,35)
        for k in range(3):
            a=w*(k+1)/3; b=h*(k+1)/3
            path(f'M{x:.1f},{y-b:.1f} Q{x+a*1.4:.1f},{y-b*.2:.1f} {x:.1f},{y+b:.1f} Q{x-a*1.2:.1f},{y+b*.19:.1f} {x:.1f},{y-b:.1f}',161+k*6,1.1)
    for j in range(850):
        x=rr.randrange(512); y=rr.randrange(512)
        path(f'M{x},{y} l{rr.uniform(-2,3):.1f},{rr.randint(3,12)}',rr.randrange(164,221),rr.uniform(.55,1.4))

def limestone(path):
    rr=random.Random(735)
    for j in range(1200):
        x,y=rr.randrange(512),rr.randrange(512); r=rr.uniform(.65,8)
        path(f'M{x:.1f},{y:.1f} q{r*.4:.1f},{-r*.66:.1f} {r*1.4:.1f},{-r*.49:.1f} l{r*.25:.1f},{r*.45:.1f} q{-r:.1f},{r*.49:.1f} {-r*1.65:.1f},0z',
             rr.choice([175,183,190,199,201,213,225]))
    for j in range(25):
        x,y=rr.randrange(512),rr.randrange(512); d=rr.randrange(5,23)
        path(f'M{x},{y} l{d*.3:.1f},{-d*.13:.1f} {d*.09:.1f},{-d*.3:.1f} {d*.49:.1f},0',167,.8)
tile('Estrias de siena','#c5c5c5',lambda p:wood(p,True))
tile('Veta de roble','#cbcbcb',lambda p:wood(p,False))
tile('Grano de arenisca','#c9c9c9',limestone)

def lichens(path):
    # Nervaduras en abanico y rosetas asimétricas, con extremos claros y hendidura oscura.
    # La textura aglutina las pinceladas pequeñas sobre el volumen del musgo.
    rr=random.Random(38011)
    for i in range(265):
        x,y=rr.uniform(0,512),rr.uniform(0,512); phi=rr.uniform(0,math.tau)
        radius=rr.uniform(5,16)
        for j in range(4):
            a=phi+j*1.38+rr.uniform(-.22,.22)
            l=radius*rr.uniform(.65,1.18); u,v=math.cos(a)*l,math.sin(a)*l
            path(f'M{x+1:.1f},{y+2:.1f} q{-v*.40:.1f},{u*.40:.1f} {u:.1f},{v:.1f} q{v*.36-u*.22:.1f},{-u*.36-v*.22:.1f} {-u:.1f},{-v:.1f}',
                 rr.randrange(138,175))
            path(f'M{x:.1f},{y:.1f} q{-v*.39:.1f},{u*.39:.1f} {u:.1f},{v:.1f} q{v*.40-u*.20:.1f},{-u*.40-v*.2:.1f} {-u:.1f},{-v:.1f}',
                 rr.randrange(187,237))
            path(f'M{x+u*.22:.1f},{y+v*.22:.1f} l{u*.49:.1f},{v*.49:.1f}',rr.randrange(161,193),.7)
tile('Pinceladas de liquen','#bebebe',lichens)
