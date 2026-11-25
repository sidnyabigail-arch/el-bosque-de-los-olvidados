"""Albedo teselable de las ramillas. Los abanicos 3D llevan las siluetas, el mapa pinta los brotes pequeños."""
import math
import random
from cumbres_texturas import Papel, N, matiz


def pinta():
    papel=Papel((231,238,225))
    rng=random.Random(1854)
    for j in range(118):
        x,y=rng.uniform(0,N),rng.uniform(0,N)
        longitud=rng.uniform(35,96)
        ang=rng.uniform(-1.0,.86)
        d=(math.cos(ang),math.sin(ang))
        normal=(-d[1],d[0])
        def punto(t,lateral):
            return (x+d[0]*t+normal[0]*lateral,y+d[1]*t+normal[1]*lateral)
        base=rng.choice([(162,190,187),(185,207,193),(222,222,182),(199,222,202)])
        papel.forma([punto(-.16*longitud,0),punto(.23*longitud,-.24*longitud),
                     punto(.74*longitud,-.13*longitud),punto(longitud,0),punto(.67*longitud,.14*longitud),
                     punto(.29*longitud,.20*longitud)],base)
        for signo in (-1,1):
            for a in (.22,.45,.66):
                tinta=matiz(base,27 if signo==1 else -9)
                papel.forma([punto(a*longitud,0),punto((a+.23)*longitud,signo*.175*longitud),
                    punto((a+.11)*longitud,signo*.131*longitud)],tinta)
    papel.guarda("Pincel de ramillas alpinas")


if __name__=="__main__":
    pinta()
