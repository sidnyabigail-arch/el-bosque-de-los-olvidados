"""Pinturas del camino de Cumbres. Ejecutar con Pillow y NumPy desde cualquier directorio."""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

DIR = Path(__file__).resolve().parents[1] / "CumbresEco"
N = 768


def campo(celdas, semilla):
    """Ruido periódico de manchas, interpolado de modo que los dos bordes se continúen."""
    y, x = np.mgrid[:N, :N] * (celdas / N)
    u, v = x % 1, y % 1
    u, v = u*u*(3-2*u), v*v*(3-2*v)
    tabla = np.random.default_rng(semilla).uniform(-1, 1, (celdas, celdas))
    a, b = x.astype(int), y.astype(int)
    abajo = tabla[b, a]*(1-u) + tabla[b, (a+1)%celdas]*u
    arriba = tabla[(b+1)%celdas, a]*(1-u) + tabla[(b+1)%celdas, (a+1)%celdas]*u
    return abajo*(1-v) + arriba*v


def color(rgb, delta):
    return tuple(int(max(0, min(255, v+delta))) for v in rgb)


class Pintura:
    def __init__(self, base, seed, intensidades):
        self.rng = random.Random(seed)
        mancha = sum(campo(n, seed+n)*s for n,s in zip((4, 17, 54, 171), intensidades))
        frio = campo(8,seed+41)
        imagen = np.stack([base[i]+mancha+frio*t for i,t in enumerate((-4,0,6))],axis=-1)
        self.img = Image.fromarray(np.clip(imagen,0,255).astype("uint8"))
        self.draw = ImageDraw.Draw(self.img)

    def dibuja(self, puntos, rgb, ancho=0):
        xs,ys = zip(*puntos)
        for j in range(-math.floor(max(ys)/N),1-math.floor(min(ys)/N)):
            for i in range(-math.floor(max(xs)/N),1-math.floor(min(xs)/N)):
                p=[(round(x+i*N),round(y+j*N)) for x,y in puntos]
                if ancho: self.draw.line(p,fill=rgb,width=ancho,joint="curve")
                else: self.draw.polygon(p,fill=rgb)

    def losa(self, contorno, pigmento, peso, junta):
        r=self.rng
        x=sum(x for x,y in contorno)/len(contorno); y=sum(y for x,y in contorno)/len(contorno)
        def encoge(u,v,k):
            return x+(u-x)*k, y+(v-y)*k
        self.dibuja([(u+1,v+peso) for u,v in contorno],junta)
        self.dibuja(contorno,pigmento)
        # Facetas interiores enlazadas. Los cantos rotos toman luz del noroeste.
        for i,a in enumerate(contorno):
            b=contorno[(i+1)%len(contorno)]
            k=r.uniform(.82,.96)
            faceta=[a,b,encoge(*b,k),encoge(*a,k)]
            d=1.0 if (b[0]-a[0])-(b[1]-a[1])>0 else -1.
            self.dibuja(faceta,color(pigmento,r.uniform(3,12)*d))
        for _ in range(round(peso*5)):
            i=r.randrange(len(contorno))
            a,b=contorno[i],contorno[(i+1)%len(contorno)]
            t=r.uniform(.18,.84); u=(1-t)*a[0]+t*b[0]; v=(1-t)*a[1]+t*b[1]
            xx,yy=encoge(u,v,r.uniform(.23,.84)); w=r.uniform(1,peso*2.2)
            self.dibuja([(xx-w,yy),(xx-.4*w,yy-.6*w),(xx+w,yy-.25*w),(xx+.6*w,yy+.1*w)],
                        color(pigmento,r.uniform(-10,12)))
        if peso>2 and r.random()<.46:
            a=contorno[r.randrange(len(contorno))]; b=encoge(*a,r.uniform(.35,.71))
            self.dibuja([a,((a[0]+b[0])*.5+3,(a[1]+b[1])*.5-1),b],color(pigmento,-20),1)

    def save(self,nombre):
        self.img.save(DIR/"texturas"/(nombre+".png"),optimize=True)


def grava():
    p=Pintura((226,201,174),730,(12,8,4,2));r=p.rng
    # Estas lajas pertenecen a una calzada antigua; entre ellas asoma un suelo ocre gastado.
    for n in range(238):
        x,y=r.randrange(N),r.randrange(N); grande=n<43
        ancho=r.uniform(18,62) if grande else r.uniform(2.1,9)
        alto=ancho*r.uniform(.4,.72); tono=r.choice([(223,194,170),(205,185,174),(211,192,185),(226,205,189),(206,179,153)])
        a=r.uniform(-.6,.55); contorno=[]
        for j in range(r.randrange(5,9)):
            contorno.append(j)
        for j in range(len(contorno)):
            f=(j+r.uniform(-.18,.18))*math.tau/len(contorno)
            u,v=math.cos(f)*ancho*.58, math.sin(f)*alto*.60
            contorno[j]=(x+math.cos(a)*u-math.sin(a)*v,y+math.sin(a)*u+math.cos(a)*v)
        p.losa(contorno,color(tono,r.uniform(-9,9)),r.uniform(1.4,3.3) if grande else 1,(174,145,128))
    p.save("Grava y losas de la senda")


def patio():
    p=Pintura((152,135,132),842,(11,7,7,3));r=p.rng
    # Piedras puestas por hiladas con alturas desiguales, desgastadas junto a las campanas.
    niveles=[0,91,202,287,390,477,588,680,768]
    for fila,(top,bottom) in enumerate(zip(niveles,niveles[1:])):
        inicios=np.array([0,105,250,370,517,658,768])+int((fila%2)*67+r.randrange(11,29))
        for iz,de in zip(inicios,inicios[1:]):
            x,y=iz+2,top+2;w,h=de-iz-4,bottom-top-4
            poly=[(x+8,y+2),(x+w*.48,y+r.uniform(0,3)),(x+w-9,y+1),(x+w-1,y+7),
                  (x+w-1,y+h*.65),(x+w-5,y+h-4),(x+w-13,y+h),(x+w*.39,y+h-1),
                  (x+5,y+h-2),(x+1,y+h-13),(x+2,y+h*.47),(x,y+10)]
            pigment=r.choice([(218,196,186),(209,186,179),(202,184,182),(223,201,186),(199,183,180)])
            p.losa(poly,color(pigment,r.uniform(-6,7)),4,(150,132,130))
    p.save("Calzada de los campanarios")


def pradera():
    p=Pintura((157,168,112),834,(21,11,5,2));r=p.rng
    # Macizos irregulares de tomillo, acículas y hojas costeras, con claros entre familias.
    for _ in range(122):
        cx,cy=r.randrange(N),r.randrange(N);rad=r.uniform(12,59)
        tinta=r.choice([(129,147,98),(154,161,94),(170,175,104),(182,178,107),(137,155,111)])
        for j in range(r.randrange(6,19)):
            ang=r.uniform(0,math.tau); d=(r.random()**.65)*rad
            x=cx+math.cos(ang)*d; y=cy+math.sin(ang)*d; l=r.uniform(3,14)
            p.dibuja([(x-l*.4,y+1),(x-l*.7,y-l*.48),(x-l*.22,y-l*.32),
                (x+l*.02,y-l*.92),(x+l*.13,y-l*.37),(x+l*.70,y-l*.71),(x+l*.39,y-l*.12),(x,y+1)],
                color(tinta,r.uniform(-9,12)))
    p.save("Tomillo de la ladera")


def mapa_senda():
    # Mismo rectángulo que _RectSenda en el material. El eje z crece hacia arriba en la textura UV.
    x,z=np.meshgrid(np.linspace(-8,30,768,endpoint=False)+19/768,
                    np.linspace(1,-24,512,endpoint=False)-12.5/512)
    distancia=np.full(x.shape,100.)
    for ruta in json.loads((DIR/"plano-datos.json").read_text())["rutas"]:
        if ruta["id"] not in ("r01","r14"):continue
        pts=[p["mundo"] for p in ruta["puntos"]]
        for a,b in zip(pts,pts[1:]):
            dx=b["x"]-a["x"];dz=b["z"]-a["z"]
            t=np.clip(((x-a["x"])*dx+(z-a["z"])*dz)/(dx*dx+dz*dz),0,1)
            d=np.hypot(x-a["x"]-dx*t,z-a["z"]-dz*t)-ruta["ancho"]/2
            distancia=np.minimum(distancia,d)
    mask=np.rint(255*np.clip(.55-distancia*.74,0,1)).astype("uint8")
    Image.fromarray(mask).save(DIR/"texturas"/"Huella del camino.png")


if __name__=="__main__":
    grava()
    patio()
    pradera()
    mapa_senda()
