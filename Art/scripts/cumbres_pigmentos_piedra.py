"""Pinturas teselables de la cantera de Cumbres. La roca rota, el adobe y el barro cocido tienen pinceladas propias."""
import math
import random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

from cumbres_senda import Pintura, N, campo, color


def corte_granito():
    # Estrías diagonales en racimos: la cuarcita clara aflora en unas caras, desaparece bajo óxido en otras.
    p=Pintura((207,204,212),1191,(17,10,5,2)); r=p.rng
    for _ in range(48):
        x,y=r.randrange(N),r.randrange(N)
        inclinacion=r.uniform(-.41,-.20)
        larg=r.uniform(33,154)
        for j in range(r.randrange(2,7)):
            a=x+r.uniform(-19,31); b=y+r.uniform(-12,17)
            l=larg*r.uniform(.20,1); grosor=r.uniform(.8,3.2)
            pts=[(a,b),(a+l*.35,b+l*inclinacion*.35-grosor),(a+l*.64,b+l*inclinacion*.6-.4*grosor),
                 (a+l,b+l*inclinacion),(a+l*.81,b+l*inclinacion*.81+grosor),(a+l*.24,b+l*inclinacion*.24+.3)]
            p.dibuja(pts,r.choice(((186,183,198),(223,220,222),(199,190,201),(212,205,208),(226,215,205))))
    for j in range(43):
        x,y=r.randrange(N),r.randrange(N)
        for _ in range(r.randrange(5,18)):
            xx=x+r.gauss(0,5);yy=y+r.gauss(0,4);long=r.uniform(1,3.7)
            p.dibuja([(xx-long,yy),(xx,yy-long*.8),(xx+long,yy-.3),(xx+.4*long,yy+long*.4)],
                      r.choice(((187,182,153),(202,194,160),(217,208,174),(197,187,173))))
    p.save('Esquisto al corte')


def enlucido():
    p=Pintura((230,217,205),322,(11,8,9,4));r=p.rng
    for _ in range(550):
        x,y=r.randrange(N),r.randrange(N);w=r.uniform(1.6,12);h=r.uniform(.7,3.7)
        p.dibuja([(x-w*.5,y),(x-.2*w,y-h),(x+w*.5,y-.29*h),(x+.35*w,y+h*.4)],
            r.choice(((222,205,194),(215,201,193),(235,224,212),(228,214,199))))
    for _ in range(37):
        x,y=r.randrange(N),r.randrange(N)
        l=r.uniform(3,13)
        p.dibuja([(x,y),(x+.4*l,y-.1*l),(x+.58*l,y+.07*l),(x+l,y-.12*l)],(203,189,183),1)
    p.save('Talla de caliza')


def terracota():
    p=Pintura((233,211,197),677,(11,12,7,3));r=p.rng
    for _ in range(320):
        x,y=r.randrange(N),r.randrange(N);w=r.uniform(3,16);h=r.uniform(2,5)
        p.dibuja([(x-w*.55,y),(x-.32*w,y-.52*h),(x+.5*w,y-h*.4),(x+.62*w,y),(x,y+.27*h)],
            r.choice(((228,201,186),(212,191,186),(239,220,198),(247,222,204),(222,191,180))))
    p.save('Arcilla de cubierta')


def muro():
    # Hiladas de alturas distintas, mortero gris pardo y juntas curvas. El asiento tiene llagas anchas
    # sólo en los huecos y el contorno se pierde en la piedra en los fragmentos claros.
    p=Pintura((161,148,148),705,(12,10,6,2));r=p.rng
    niveles=(0,104,204,338,439,562,668,768)
    for n,(a,b) in enumerate(zip(niveles,niveles[1:])):
        numero=r.randrange(4,7); saltos=[r.uniform(.65,1.3) for _ in range(numero)]
        x=r.uniform(-110,-22)
        for l in saltos:
            largo=N*l/sum(saltos)
            ix=x+2;de=x+largo-2;alto=b-a
            pol=[(ix+8,a+2),(ix+largo*.48,a+2),(de-13,a+1),(de-4,a+5),
                 (de-1,a+alto*.28),(de-1,b-12),(de-8,b-4),(de-largo*.32,b-2),
                 (ix+10,b-3),(ix+3,b-7),(ix+1,a+alto*.55),(ix+2,a+15)]
            p.losa(pol,color(r.choice(((202,188,188),(220,201,193),(204,194,193),(195,184,186))),r.uniform(-6,6)),4,(142,127,130))
            x+=largo
    p.save('Cantería de junta seca')


if __name__=='__main__':
    corte_granito()
    enlucido()
    terracota()
    muro()
