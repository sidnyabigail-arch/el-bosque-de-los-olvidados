"""Pintura propia y repetible de las superficies y papeles de la biblioteca."""
from pathlib import Path
from math import sin, cos, pi
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = Path(__file__).resolve().parent
TEX = BASE / 'texturas'
TEX.mkdir(exist_ok=True)
rng = random.Random(2971)
noise = np.random.default_rng(2971)
N = 512

def wash(base, size=(N,N), strength=1):
    w,h=size
    variation=np.zeros((h,w))
    for scale,dev in [(6,5),(20,2),(90,1.5)]:
        sm=Image.fromarray(noise.integers(0,255,(scale,scale),dtype=np.uint8)).resize(size, Image.Resampling.BICUBIC)
        variation+=(np.asarray(sm).astype(float)-127)/49*dev
    variation+=noise.normal(0,1.5,(h,w))
    return Image.fromarray(np.uint8(np.clip(np.array(base)[None,None,:]+variation[:,:,None]*strength,0,255)))

def tint(color, change):
    return tuple(int(max(0,min(255,x+change))) for x in color)

def painted(name,color,wood=False):
    im=wash(color)
    if wood:
        d=ImageDraw.Draw(im,'RGBA')
        for i in range(460):
            y=rng.uniform(-15,N+15); x=rng.uniform(-150,N); l=rng.choice([12,27,62,115,260,520])
            amp=rng.uniform(.5,4.5); phase=rng.uniform(0,6); w=rng.choice([1,1,2,3])
            path=[(x+k*l/16,y+amp*sin(phase+k*.18)+.4*sin(k*.63)) for k in range(17)]
            shade=tint(color,rng.choice([-34,-22,20,35,40]))
            d.line(path,fill=(*shade,80),width=w)
        for cx,cy in [(101,134),(367,389)]:
            for r in range(2,7):
                pts=[(cx+6*r*cos(t*.1),cy+r*sin(t*.1)*(1+.17*cos(t*.1))) for t in range(63)]
                d.line(pts,fill=(*tint(color,-30),70),width=1)
    im.save(TEX/(name+'.png'))

for n,c,w in [('BiblioNogal',(127,79,48),1),('BiblioHondura',(82,49,41),1),('BiblioSalvia',(121,127,76),1),
              ('BiblioHojaVerde',(99,108,64),1),('BiblioPiedra',(192,168,143),0),
              ('BiblioCanto',(191,156,104),1),('BiblioPorcelana',(221,205,160),0)]:
    painted(n,c,w)
# Ilustraciones botánicas originales. El pliegue y los cantos son geometría en el FBX.
def leaf(d,x,y,a,length,width,color):
    dx,dy=cos(a),sin(a); px,py=-dy,dx
    points=[(x,y),(x+dx*length*.35+px*width,y+dy*length*.35+py*width),
            (x+dx*length,y+dy*length),(x+dx*length*.52-px*width*.82,y+dy*length*.52-py*width*.82)]
    d.polygon(points,fill=color)
    d.line([(x,y),(x+dx*length*.78,y+dy*length*.78)],fill=tint(color,-25),width=2)

def manuscript(name, variant):
    im=wash((228,210,165),(512,512),1.4)
    d=ImageDraw.Draw(im)
    for i in range(3):
        c=[(179,146,98),(215,185,128),(167,134,93)][i]
        d.rectangle((16+i*4,17+i*4,495-i*4,492-i*4),outline=c,width=1)
    for cx in (35,477):
        for cy in (36,475):
            d.ellipse((cx-4,cy-4,cx+4,cy+4),fill=(155,120,70))
    # Plantas con ramas, transición de pigmentos y flor singular de la segunda copia.
    stem=[(242,417),(246,381),(227,344),(234,308),(255,271),(246,235),(262,193),(261,152),(276,101)]
    d.line(stem,fill=(102,91,57),width=4,joint='curve')
    for i,(x,y) in enumerate(stem[1:-1]):
        for side in (-1,1):
            length=57+32*sin(i*.5+1)
            ex=x+side*length; ey=y-27-i*1.8
            d.line([(x,y),(ex,ey)],fill=(108,101,59),width=3)
            for k in range(1,5):
                t=k/5; bx=x+(ex-x)*t; by=y+(ey-y)*t
                for direction in (-1,1):
                    angle=(0 if side==1 else pi)+side*(direction*.83-.53)
                    if variant==2 and i>3:
                        col=rng.choice([(144,97,143),(170,136,167),(123,89,133)])
                    else:
                        col=rng.choice([(109,129,69),(130,140,78),(140,148,85),(93,116,69)])
                    leaf(d,bx,by,angle,16+7*k,4+1.1*k,col)
    # Trazo corto de encabezados y anotaciones cursivas en el margen.
    for y,x0,end in [(54,162,348),(62,204,309),(444,144,376),(451,162,328)]:
        x=x0
        while x<end:
            l=rng.randint(8,22)
            d.line([(x,y),(x+3,y-2),(x+5,y+1),(x+l,y-1)],fill=(137,104,69),width=2)
            x+=l+rng.randint(2,6)
    im.save(TEX/(name+'.png'))
manuscript('BiblioHerbario',1)
manuscript('BiblioFlorario',2)
im=wash((230,213,176)); d=ImageDraw.Draw(im)
for y in range(74,444,19):
    x=53
    while x<455-rng.randint(0,45):
        ll=rng.randint(8,30)
        d.line([(x,y),(x+3,y-2),(x+6,y+1),(x+ll,y-1)],fill=rng.choice([(137,111,75),(151,119,85),(158,133,89)]),width=rng.choice((1,2)))
        x+=ll+rng.randrange(3,11)
for y in (50,58,465): d.line((70,y,429,y),fill=(168,131,83),width=2)
im.save(TEX/'BiblioNotas.png')
# Un único material para los tres FBX. Cada celda admite margen de 8 px en UV para mipmaps.
textures=['Nogal','Hondura','Salvia','HojaVerde','Piedra','Canto','Porcelana','Herbario','Florario','Notas']
solids={'Laton':(186,142,79),'OroViejo':(210,174,105),'SombraMetal':(111,81,52),'Teja':(147,80,60),
        'Liquen':(106,120,76),'Ciruela':(112,79,101),'Indigo':(77,98,109),'Cuero':(126,91,61),
        'Violeta':(133,86,149),'Tinta':(109,86,66),'Lacre':(164,62,54),'Marfil':(221,204,158),
        'CintaClara':(170,123,170)}
atlas=Image.new('RGB',(2048,2048),(121,94,75))
for i,key in enumerate(textures):
    atlas.paste(Image.open(TEX/('Biblio'+key+'.png')),((i%4)*512,(i//4)*512))
for i,color in enumerate(solids.values()):
    x=(i%8)*256;y=1536+(i//8)*256
    atlas.paste(wash(color,(256,256),.18),(x,y))
atlas.save(TEX/'BiblioMobiliario.png',optimize=True)
