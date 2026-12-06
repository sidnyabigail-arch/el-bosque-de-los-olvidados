"""Estampa del librero de Lira y placa de regreso del arco sur del Jardín."""
from math import cos, pi, sin
from pathlib import Path
import random
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

project = Path(__file__).resolve().parents[3] / 'ElBosque/Assets/_Project'
out = Path(sys.argv[1]) if len(sys.argv)>1 else project / 'Art/Lectura'
out.mkdir(parents=True, exist_ok=True)
fonts = project / 'UI/Fonts'
ink, ochre, sage = '#482e38', '#a35c19', '#415f58'

def font(pt):
    return ImageFont.truetype(str(fonts/'Alegreya/Alegreya-Regular.ttf'), pt)

def tile():
    rng = random.Random(57)
    img = ImageOps.colorize(Image.frombytes('L',(800,455),rng.randbytes(800*455)), '#d3ae77','#ebcea0')
    pen = ImageDraw.Draw(img)
    for inset, width in ((12,5),(24,2)):
        pen.rounded_rectangle((inset,inset,799-inset,454-inset),12,outline=ink,width=width)
    return img,pen

def blossom(d,x,y,r):
    for i in range(6):
        a = i*pi/3
        pts=[]
        for j in range(36):
            t = j*2*pi/36
            along = r*(.55+.51*cos(t)); across = r*.24*sin(t)
            pts.append((x+along*cos(a)-across*sin(a),y+along*sin(a)+across*cos(a)))
        d.polygon(pts, fill='#d49837',outline=ochre,width=3)
    d.ellipse((x-r*.2,y-r*.2,x+r*.2,y+r*.2), fill=ink)

def book(d,x,y,r):
    for side in (-1,1):
        d.polygon([(x,y-r*.50),(x+side*r*.40,y-r*.69),(x+side*r,y-r*.59),(x+side*r,y+r*.50),(x+side*r*.40,y+r*.42),(x,y+r*.66)],fill='#eee1b3',outline=sage,width=6)
        for k in (-.32,-.08,.16):
            d.line([(x+side*r*.15,y+k*r),(x+side*r*.46,y+(k-.10)*r),(x+side*r*.83,y+(k-.04)*r)],fill=sage,width=3)

img,d=tile(); d.text((400,65),'Jardín del Último Atardecer',font=font(49),fill=ink,anchor='mm');
book(d,122,265,53); blossom(d,669,241,65)
# El arco del camino y las ondas de la fuente figuran también en el escenario.
d.arc((315,187,429,292),180,360,fill=ink,width=9)
for x in (315,421): d.rectangle((x,240,x+8,297),fill=ink)
route=[(180,279),(246,255),(305,270),(365,272),(437,254),(492,229),(553,238),(600,242)]
for (x,y),(xx,yy) in zip(route,route[1:]):
    for t in (0,.52): d.line((x+(xx-x)*t,y+(yy-y)*t,x+(xx-x)*(t+.27),y+(yy-y)*(t+.27)),fill=ochre,width=6)
for x,y,w in ((669,314,43),(669,327,31)):
    d.arc((x-w,y-12,x+w,y+8),10,170,fill=sage,width=3)
for x,l in ((122,'Archivo'),(370,'Arco sur'),(669,'Fuente')): d.text((x,372),l,font=font(31),fill=ink,anchor='mm')
img.save(out/'CaminoJardin.png',optimize=True)
img,d=tile();book(d,140,222,87);d.text((480,178),'Biblioteca',font=font(85),fill=ink,anchor='mm');d.text((480,273),'de Valdara',font=font(67),fill=sage,anchor='mm');img.save(out/'CaminoBiblioteca.png',optimize=True)
