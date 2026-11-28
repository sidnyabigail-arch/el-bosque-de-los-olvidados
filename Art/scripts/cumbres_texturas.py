"""Pintura teselable de sierra. Las pinceladas son fijas al mundo; el material aporta el pigmento.
Las texturas de los patios y la senda se leen desde el gato y desde la cámara larga.
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

DESTINO = Path(__file__).resolve().parents[1] / "CumbresEco" / "texturas"
N = 512


def matiz(base, cuanto=0, frialdad=0):
    return tuple(min(255, max(0, int(v+cuanto+(frialdad if i==2 else 0)))) for i,v in enumerate(base))


class Papel:
    """Repite el mismo trazo a través de las costuras y conserva el mip de las juntas."""
    def __init__(self, fondo):
        self.imagen = Image.new("RGB", (N,N), fondo)
        self.pincel = ImageDraw.Draw(self.imagen)

    def forma(self, puntos, color, grosor=0):
        xmenos=min(x for x,y in puntos)
        xmas=max(x for x,y in puntos)
        ymenos=min(y for x,y in puntos)
        ymas=max(y for x,y in puntos)
        for dy in range(-math.floor(ymas/N), 1-math.floor(ymenos/N)):
            for dx in range(-math.floor(xmas/N), 1-math.floor(xmenos/N)):
                p=[(round(x+dx*N),round(y+dy*N)) for x,y in puntos]
                if grosor:
                    self.pincel.line(p,fill=color,width=grosor,joint="curve")
                else:
                    self.pincel.polygon(p,fill=color)

    def guarda(self, nombre):
        self.imagen.save(DESTINO / (nombre + ".png"), optimize=True)


def rotura(tabla, rng, x, y, largo, altura, angulo, color):
    u=(math.cos(angulo),math.sin(angulo))
    w=(-u[1],u[0])
    puntos=[]
    for t,f in ((0,0),(.2,-.21),(.69,-.36),(1,-.09),(.81,.15),(.48,.28),(.12,.12)):
        puntos.append((x+largo*t*u[0]+altura*f*w[0],y+largo*t*u[1]+altura*f*w[1]))
    tabla.forma(puntos,color)


def lajas():
    p=Papel((158,148,153));rng=random.Random(120)
    h=N/9
    for j in range(9):
        y0=j*h
        partes=[0]
        while partes[-1]<N:
            falta=N-partes[-1]
            partes.append(N if falta<151 else partes[-1]+rng.randint(68,130))
        despl=(j%2)*43+rng.randint(-15,15)
        for a,b in zip(partes,partes[1:]):
            x=a+despl+1;y=y0+1;w=b-a-2
            c=matiz((231,222,215),rng.randint(-8,12),rng.randint(0,6))
            borde=[(x+5,y+1),(x+w*.56,y+rng.uniform(0,1.7)),(x+w-3,y+1),
                   (x+w,y+5),(x+w-1,y+h-7),(x+w-7,y+h-3),(x+5,y+h-4),(x,y+h-8),(x-1,y+7)]
            p.forma(borde,c)
            p.forma(borde[0:3],matiz(c,12),2)
            p.forma(borde[3:7],matiz(c,-14,2),2)
            for _ in range(10):
                px=x+rng.uniform(.07,.72)*w;py=y+rng.uniform(.12,.87)*h
                rotura(p,rng,px,py,rng.uniform(5,min(22,w*.20)),rng.uniform(1.8,5.4),
                       rng.uniform(-.5,.4),matiz(c,rng.choice((-7,-4,5,8))))
            if j%2==0 and w>73:
                rx=x+w*rng.uniform(.17,.7)
                p.forma([(rx,y+h-4),(rx+3,y+h-9),(rx+8,y+h-10),(rx+8,y+h-14)],matiz(c,-27,3),1)
    p.guarda("Lajas de terraza")


def esquisto():
    p=Papel((213,214,223));rng=random.Random(424)
    for i in range(225):
        x=rng.uniform(0,N);y=rng.uniform(0,N);a=rng.uniform(-1.25,-.52)
        rotura(p,rng,x,y,rng.uniform(15,73),rng.uniform(4,24),a,
               matiz((212,212,220),rng.choice((-14,-11,-7,4,10,13))))
    for i in range(40):
        x,y=rng.uniform(0,N),rng.uniform(0,N)
        pts=[(x,y)]
        for k in range(rng.randint(2,4)):
            x+=rng.choice((-2,3,5,8,12))
            y-=rng.uniform(3,12)
            pts.append((x,y))
        p.forma(pts,matiz((179,178,193),rng.randint(-5,8)),1)
        p.forma([(x+1.4,y+.7) for x,y in pts[:-1]],(232,228,228),1)
    for j in range(70):
        x,y=rng.randrange(N),rng.randrange(N)
        rotura(p,rng,x,y,rng.uniform(2,7),rng.uniform(2,4),-.5,(223,209,178))
    p.guarda("Vetas del risco")


def senda():
    p=Papel((228,214,197));rng=random.Random(1241)
    for j in range(440):
        x,y=rng.randrange(N),rng.randrange(N)
        rotura(p,rng,x,y,rng.uniform(3,22),rng.uniform(1.5,7),rng.uniform(-.55,.53),
               matiz((229,215,198),rng.choice((-8,-4,5,10))))
    # Piedra plana emergiendo de la tierra; losas de 18–38 cm junto a las piedritas.
    for j in range(26):
        x,y=rng.randrange(N),rng.randrange(N)
        w,h=rng.uniform(37,91),rng.uniform(15,43)
        tono=matiz((213,202,200),rng.randint(-11,11),rng.randint(-3,4))
        pol=[(x,y+h*.19),(x+w*.17,y-h*.30),(x+w*.64,y-h*.43),(x+w*.89,y-h*.23),
             (x+w,y+h*.11),(x+w*.83,y+h*.50),(x+w*.35,y+h*.57),(x+w*.13,y+h*.39)]
        p.forma([(a+1.6,b+2.3) for a,b in pol],(175,158,151))
        p.forma(pol,tono)
        p.forma(pol[1:4],matiz(tono,20),2)
        for k in range(4):
            rotura(p,rng,x+w*rng.uniform(.18,.57),y+h*rng.uniform(-.13,.27),
                   w*rng.uniform(.09,.24),h*.09,-.28,matiz(tono,rng.choice((-6,8))))
    for j in range(76):
        x,y=rng.randrange(N),rng.randrange(N)
        w,h=rng.uniform(4,19),rng.uniform(2,8)
        perfil=[(x,y+h*.15),(x+w*.32,y-h*.3),(x+w*.72,y-h*.36),(x+w,y),(x+w*.81,y+h*.59),(x+w*.13,y+h*.64)]
        p.forma([(x,y+1) for x,y in perfil],(172,158,155))
        c=matiz((215,202,193),rng.randint(-13,16),4)
        p.forma(perfil,c)
        p.forma(perfil[:4],matiz(c,15),1)
    p.guarda("Camino de polvo y lascas")


def tapiz():
    p=Papel((197,207,151));rng=random.Random(72)
    # Mechones y pequeños claros irregulares; cada pincelada conserva un borde nítido.
    for j in range(1100):
        x,y=rng.randrange(N),rng.randrange(N)
        w=rng.uniform(4,19);h=rng.uniform(2.6,11)
        c=rng.choice(((196,202,141),(184,192,139),(209,215,155),(220,218,160),(180,193,142)))
        p.forma([(x-w*.5,y),(x-w*.29,y-h*.32),(x-w*.16,y-h),(x,y-h*.35),
                 (x+w*.2,y-h*.81),(x+w*.17,y-h*.28),(x+w*.5,y-h*.34),(x+w*.26,y),(x,y+h*.13)],c)
    for j in range(57):
        x,y=rng.randrange(N),rng.randrange(N)
        rotura(p,rng,x,y,rng.uniform(3,9),rng.uniform(2,5),-.38,(223,208,144))
    p.guarda("Hierbas de la cornisa")


def madera():
    p=Papel((231,222,214));rng=random.Random(216)
    for i in range(62):
        y=i*N/62+rng.uniform(-2.5,2.5);x=rng.randrange(N)
        largo=rng.uniform(22,134);amp=rng.uniform(.9,4)
        pts=[(x+largo*k/7,y+amp*math.sin(k*.78+i*.71)) for k in range(8)]
        p.forma(pts,matiz((219,208,199),rng.randint(-7,10)),rng.choice((1,1,2)))
    for i in range(17):
        x,y=rng.randrange(N),rng.randrange(N);w=rng.uniform(8,22);h=rng.uniform(2,5)
        p.forma([(x-w,y),(x-w*.3,y-h),(x+w*.3,y-h*.53),(x+w,y),(x+w*.3,y+h*.67),(x-w*.3,y+h*.42),(x-w,y)],
                (204,192,184),1)
    p.guarda("Fibra de alerce")


def cal():
    p=Papel((234,227,225));rng=random.Random(9006)
    for i in range(580):
        x,y=rng.randrange(N),rng.randrange(N)
        rotura(p,rng,x,y,rng.uniform(3,21),rng.uniform(3,10),rng.uniform(-.8,.25),
               matiz((232,226,223),rng.choice((-8,-4,3,7,11))))
    for i in range(29):
        x,y=rng.randrange(N),rng.randrange(N)
        p.forma([(x,y),(x+4,y+1),(x+7,y),(x+8,y+3)],(202,196,198),1)
    p.guarda("Cal batida al sol")


def vapor():
    # Dos remolinos transparentes, una pincelada de vapor por partícula.
    n=128
    im=Image.new("RGBA",(n,n))
    pix=im.load()
    for y in range(n):
        for x in range(n):
            u=(x+.5-n/2)/(n*.5)
            v=(y+.5-n/2)/(n*.5)
            a=math.atan2(v,u)
            dist=math.hypot(u,v)
            borde=.77+.085*math.sin(3*a+.7)+.07*math.sin(5*a)-.032*math.sin(8*a)
            giro=1+.12*math.cos(5*dist+a*2)+.075*math.sin(3*a-3*dist)
            t=min(1,max(0,1-(dist/borde)**2))
            alpha=int(185*t*t*(3-2*t)*giro)
            pix[x,y]=(242,244,245,min(255,max(0,alpha)))
    im.save(DESTINO/"Velo de vapor.png",optimize=True)


if __name__=="__main__":
    DESTINO.mkdir(parents=True,exist_ok=True)
    lajas()
    esquisto()
    senda()
    tapiz()
    madera()
    cal()
    vapor()
