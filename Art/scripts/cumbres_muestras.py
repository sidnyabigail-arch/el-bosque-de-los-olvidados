"""Patrones físicos de Cumbres. Coordenadas locales Unity en metros, frente hacia −Z."""
import math
import os
import random
import sys
from pathlib import Path

scripts = Path(__file__).resolve().parent
if not (scripts / "kit_formas.py").exists():
    scripts = Path.cwd() / "Art/scripts"
sys.path.insert(0, str(scripts))
from cumbres_arbolado import pino_alpino as pino
from kit_formas import MATERIALS, Vector, bloque, lamina, piece, termina, tubo

# Pigmentos al sol y a la sombra de la v3, utilizados también por el traductor del kit.
COLORES = {
    "CumCal": "b7a4aa", "CumCalClara": "c5b4b3", "CumCalLila": "9b909e",
    "CumJunta": "6d6571", "CumLiquen": "889353", "CumSombrero": "b29d99",
    "CumCorteza": "60483d", "CumSurco": "493936", "CumCortezaSol": "82644b",
    "CumAciculaUmbria": "32483e", "CumAcicula": "546445", "CumAciculaSol": "84905d",
    "CumBrote": "a4a065", "CumMadera": "946136", "CumMaderaSol": "bb8146",
    "CumTesta": "c69557", "CumHierro": "4c4141", "CumBronce": "956337",
    "CumFanal": "ffcc68", "CumLuz": "fff0ab"
}
def pigmento(hexadecimal):
    return tuple(int(hexadecimal[i:i+2], 16) / 255 for i in (0,2,4))
MATERIALS.update({clave: pigmento(valor) for clave,valor in COLORES.items()})

def pretil():
    p=piece("Pretil_De_Silleria")
    # La v3 muestra cuatro testas y juntas desplazadas entre las dos hiladas.
    bloque(p,(0,.32,0),(1.61,.63,.37),"CumJunta",.024)
    for piso, divisiones in enumerate(([-.82,-.44,.11,.51,.82],[-.82,-.28,.27,.82])):
        for i,(a,b) in enumerate(zip(divisiones,divisiones[1:])):
            c=(a+b)/2
            mat=("CumCalLila","CumCal","CumCalClara","CumSombrero")[(i+piso*2)%4]
            bloque(p,(c,.165+.31*piso,0),(b-a-.012,.311,.402),mat,.04,.017,32+i+piso*5)
    for i,(a,b) in enumerate(((-.82,-.24),(-.24,.32),(.32,.82))):
        bloque(p,((a+b)/2,.685,0),(b-a-.012,.15,.42),"CumCalClara" if i==1 else "CumSombrero",.033,.01,50+i)
    for x,z in [(-.77,.13),(-.72,.145),(.23,-.15)]:
        p.hull([(x,.754,z),(x+.08,.751,z),(x+.044,.754,z+.035),(x+.025,.765,z+.018)],"CumLiquen")

def farol():
    p=piece("Farol_De_Brazo")
    # El origen está en el centro de todo el apoyo proyectado del modelo.
    x=-.45
    bloque(p,(x,.20,0),(.32,.40,.33),"CumCorteza",.028)
    bloque(p,(x,.425,0),(.34,.075,.35),"CumMaderaSol",.016)
    bloque(p,(x,1.65,0),(.245,2.46,.245),"CumMadera",.028)
    bloque(p,(x,2.865,0),(.255,.16,.25),"CumTesta",.025)
    bloque(p,(.01,2.72,0),(1.37,.18,.26),"CumMaderaSol",.032,.008,8)
    tubo(p,[(x+.10,2.12,.017),(-.06,2.57,.017),(.02,2.66,.017)],[.048,.075,.054],"CumMaderaSol",pasos=1,segmentos=5)
    for z in [-.14,.14]:
        for px in (x,.53):
            p.frustum((px,2.72,z),(0,0,1 if z>0 else -1),.03,.025,.017,7,"CumHierro")
    for phase in [0,1]:
        z=(-1 if phase else 1)*.124
        tubo(p,[(x-.045,.62,z),(x-.07,1.43,z),(x-.063,1.87,z)],
             [.013,.009,.001],"CumCorteza",pasos=2,segmentos=3)
    cx=.44
    for v in [0,1]:
        # Dos eslabones cortos sobre el sombrerete.
        k=2.59-v*.07
        pts=[(cx+.036*math.cos(i*math.tau/10),k+.064*math.sin(i*math.tau/10),0) for i in range(11)]
        tubo(p,pts,[.013]*len(pts),"CumHierro",pasos=1,segmentos=4)
    def seccion(y,radio):
        return [(cx+radio*dx,y,radio*dz) for dx,dz in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    def tronco(y0,a,y1,b,mat):
        p.hull(seccion(y0,a)+seccion(y1,b),mat)
    tronco(2.24,.21,2.49,.035,"CumHierro")
    tronco(2.205,.216,2.245,.21,"CumBronce")
    tronco(1.84,.14,2.21,.165,"CumFanal")
    tronco(1.79,.183,1.85,.166,"CumBronce")
    tronco(1.75,.08,1.79,.18,"CumHierro")
    for a,b in zip(seccion(1.83,.146),seccion(2.215,.171)):
        tubo(p,[a,b],[.018,.017],"CumHierro",pasos=1,segmentos=4)
    for sign in (-1,1):
        bloque(p,(cx,2.015,.158*sign),(.075,.13,.008),"CumLuz",.002)

if __name__ == "__main__":
    pino("Pino_De_Risco",8.25,4.7,4.24,41,7)
    pretil()
    farol()
    termina("Cumbres · muestras de sierra","iso",(.27,.30,.34))
