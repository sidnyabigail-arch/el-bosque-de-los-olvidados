"""Granito glacial. Cantos desportillados, pliegue vertical y cima redondeada sobre un cuerpo cerrado."""
import math
import random

from kit_formas import Vector, piece


def afloramiento(nombre, semilla, w, h, d, muro=False):
    rng = random.Random(semilla)
    m = piece(nombre)
    aguja = nombre == "Aguja_De_Esquisto"
    # Una junta real separa dos testas bajo la misma roca. La más alta conserva una cara oblicua
    # grande. Las dos hermanas afloran más bajas en el talón y sobre el lado de la corriente.
    bloques = [
        (-.14, .01, .68, .82, 1., -.11),
        (.245, .125, .49, .61, .76 if aguja else .86, .15),
        (.17, -.265, .48, .40, .42 if aguja else .72, -.30),
    ]
    for i, (x, z, ancho, fondo, alto, giro) in enumerate(bloques):
        granito(m, rng, (x*w, -.08*h if i else 0, z*d), ancho*w, alto*h, fondo*d, giro, i)
    return m


def granito(pieza, rng, centro, ancho, alto, fondo, giro, orden):
    # Perfil en planta de un canto fisurado y luego pulido por hielo. Los puntos adicionales
    # alrededor de cada esquina modelan el bisel largo. Los anillos le dan encaje en todos sus lados.
    planta = [(-.88,-.68),(-.64,-.91),(-.33,-.94),(.10,-.97),(.51,-.88),
              (.76,-.71),(.95,-.32),(1.0,.08),(.85,.55),(.70,.80),
              (.35,.98),(-.15,1),(-.57,.89),(-.86,.67),(-.99,.32),(-.96,-.24)]
    ondas = [rng.uniform(-.08,.08) for _ in planta]
    pisos = [(0,.71),(.12,.92),(.44,1),(.68,.93),(.81,.81),(.91,.68),(.97,.47)]
    v = []
    cx, cy, cz = centro
    ca, sa = math.cos(giro), math.sin(giro)
    for f,(nivel, radio) in enumerate(pisos):
        for j,(px,pz) in enumerate(planta):
            seno = math.sin(j*math.tau/len(planta)+.6*orden)
            x = px*radio*(1+ondas[j]) + .10*nivel - .025*(1-nivel)*seno
            z = pz*radio*(1-.42*ondas[j]) - .05*nivel + .035*math.sin(j*1.13+f*.32)
            y = nivel + nivel*(.05*px + .041*pz + .047*seno +
                    .055*math.sin(j*.79+.86*orden + .27*f)*math.sin(math.pi*nivel))
            xx,zz=x*ancho*.5,z*fondo*.5
            v.append(Vector((cx+xx*ca+zz*sa,cy+alto*y,cz+zz*ca-xx*sa)))
    n = len(planta)
    techo=sum(v[-n:],Vector((0,0,0)))/n+Vector((.02*ancho,.025*alto,.04*fondo))
    v.append(techo)
    faces=[]; materials=[]
    def cara(indices, pigmento):
        faces.append(indices); materials.append(pigmento)
    for f in range(len(pisos)-1):
        for j in range(n):
            k=(j+1)%n
            s=f*n+j; t=f*n+k
            # El pigmento cambia en la misma diaclasa de la base a la corona, sin hileras horizontales.
            oscuro=(j+.45*orden)%n<3
            luz=(j+2*orden)%n in (8,9,10,11) and f>=3
            mat="CumRocaCara" if oscuro and f<4 else "CumRocaLuz" if luz else "CumRoca"
            cara((s,t,t+n,s+n),mat)
    for j in range(n):
        cara(((len(pisos)-1)*n+j,(len(pisos)-1)*n+(j+1)%n,len(v)-1),
             "CumRocaLuz" if (j+orden)%12>3 else "CumRoca")
    cara(tuple(reversed(range(n))),"CumRocaCara")
    faces_bm=pieza.mesh([tuple(q) for q in v],faces,"CumRoca",smooth=True)
    for cara_bm,mat in zip(faces_bm,materials):
        cara_bm.material_index=pieza.slot(mat)
