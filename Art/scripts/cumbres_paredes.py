"""Macizos de escalada de la v3. El frente es un campo de roca, con un plano de anclaje por ménsula."""
import bisect
import json
import math
import random
from pathlib import Path

from kit_formas import Vector, piece


def fachada_roca(nombre, semilla):
    fichas = json.loads((Path(__file__).resolve().parents[1] / "CumbresEco/plano-datos.json").read_text())
    ficha = next(f for f in fichas["piezas"] if f["id"] == nombre)
    f = ficha["fachada"]
    rng = random.Random(semilla)
    p = piece(nombre)
    perfil = f["coronacion"]
    borde = [(v["xLocal"], v["yLocal"]) for v in perfil]
    frente = f["zLocal"]
    fondo = ficha["tamano"]["z"]
    base = -ficha["tamano"]["y"] / 2
    apoyos = [(a["x"], a["y"]) for t in f["apoyos"] for a in t["mensulasLocal"]]
    tinta = ("CumRocaCara", "CumRoca", "CumRocaCara", "CumRocaFalla", "CumRoca", "CumRocaLuz")
    centro = (borde[0][0] + borde[-1][0]) / 2

    def cara(puntos, fuera, mat):
        # kit_formas.U cambia de lateralidad. Forzar el orden al modelar placas abiertas.
        a, b, c = map(Vector, puntos[:3])
        orden = list(range(len(puntos)))
        if (b-a).cross(c-a).dot(Vector(fuera)) > 0:
            orden.reverse()
        p.mesh(puntos, [orden], mat, recalc=False)

    def y_techo(x):
        i = max(0, min(len(borde)-2, bisect.bisect_right([v[0] for v in borde], x)-1))
        a, b = borde[i:i+2]
        t = max(0, min(1, (x-a[0])/(b[0]-a[0])))
        return a[1] * (1-t) + b[1] * t

    def z_roca(x, y):
        estria = x*.98 - y*.28
        entrante = .105 * math.sin(estria*4.1) + .12 * math.cos(estria*2.3 + y*.41)
        junto = min(math.hypot(x-a, y-b) for a,b in apoyos)
        # Rebajes para que el empotramiento de cada ménsula toque la cara del risco.
        return frente + .025 + min(1, max(0, (junto-.18)/.53)) * entrante

    # Insertar cada herraje en la retícula frontal; las estrías continúan detrás de los tablones.
    xs = {a[0] for a in borde}
    xs.update(x for x,y in apoyos)
    anchors = sorted(xs)
    for a,b in zip(anchors, anchors[1:]):
        pasos = math.ceil((b-a)/.61)
        for k in range(1,pasos):
            xs.add(a+(b-a)*k/pasos)
    xs = sorted(xs)
    franjas = sorted({0.,.13,.27,.46,.64,.81,.94,1., *(
        max(.001, min(.999, (ay-base) / (y_techo(ax)-base))) for ax,ay in apoyos)})
    pared = []
    trasera = []
    for i,x in enumerate(xs):
        columna = []
        dorso = []
        yt = y_techo(x)
        for j,t in enumerate(franjas):
            y = base + (yt-base)*t
            columna.append((x, y, z_roca(x,y)))
            # El dorso se afina arriba, sin forzar su silueta en planta.
            dz = (1.0 - .16*t - .065*math.cos(x*1.7+t)) * fondo
            dorso.append((centro+(x-centro)*(1-.085*t), y-.28*t, frente+dz))
        pared.append(columna)
        trasera.append(dorso)
    for i in range(len(xs)-1):
        for j in range(len(franjas)-1):
            a,b,c,d=pared[i][j],pared[i+1][j],pared[i+1][j+1],pared[i][j+1]
            x,y=(a[0]+c[0])/2,(a[1]+c[1])/2
            veta = math.sin(1.31*x-.41*y)+.55*math.sin(2.2*x-.54*y+.22)
            mat = tinta[0 if veta<-.78 else 3 if veta<-.47 else 5 if veta>.92 else 1]
            cara([a,b,c], (0,0,-1), mat)
            cara([a,c,d], (0,0,-1), mat)
            if j==0:
                cara([a,b,trasera[i+1][j],trasera[i][j]], (0,-1,0), "CumRocaFalla")
        # Trasera continua y hombro de granito arriba.
        cara([trasera[i][0],trasera[i+1][0],trasera[i+1][-1],trasera[i][-1]], (0,0,1),"CumRoca")
        a,b=pared[i][-1],pared[i+1][-1]
        c,d=trasera[i+1][-1],trasera[i][-1]
        cara([a,b,c], (0,1,0),"CumRocaLuz")
        cara([a,c,d], (0,1,0),"CumRoca" if i%3==0 else "CumRocaLuz")
    for i,normal in ((0,(-1,0,0)),(-1,(1,0,0))):
        for j in range(len(franjas)-1):
            cara([pared[i][j],trasera[i][j],trasera[i][j+1],pared[i][j+1]],normal,"CumRocaCara")

    # Fisuras naturales de dos grosores. Los cantos tostados aparecen en una cara de cada plano,
    # las grietas profundas nacen en el talud y se interrumpen en la siguiente veta.
    for j in range(22):
        x = rng.uniform(xs[0]+.22,xs[-1]-.65)
        y = rng.uniform(base+.18,y_techo(x)-.72)
        largo = rng.uniform(.43,1.48)
        dx = rng.uniform(.09,.34)
        puntos = []
        for k,desv in enumerate((0,-.035,.045,.01)):
            u=k/3
            xx=x+dx*u+desv
            yy=min(y_techo(xx)-.035,y+largo*u)
            puntos.append((xx,yy,z_roca(xx,yy)-.021))
        for k,(a,b) in enumerate(zip(puntos,puntos[1:])):
            ancho = (.011,.022,.013)[k]
            cara([(a[0]-ancho,a[1],a[2]),(a[0]+ancho,a[1],a[2]),
                  (b[0]+ancho,b[1],b[2]),(b[0]-ancho*.45,b[1],b[2])],(0,0,-1),
                 "CumRocaFalla")
            if k==1:
                cara([(a[0]+ancho,a[1],a[2]-.002),(a[0]+ancho+.014,a[1]+.014,a[2]-.004),
                      (b[0]+ancho+.006,b[1],b[2]-.003)],(0,0,-1),"CumCuarzo")

    # Costra tumbada sobre el borde superior y pequeñas gotas adheridas al frente.
    for j in range(54):
        x=rng.uniform(xs[0]+.09,xs[-1]-.23)
        y=y_techo(x)
        ancho=rng.uniform(.045,.18)
        alto=rng.uniform(.045,.37)*(1+.30*math.cos(x*2.4))
        mat=("CumLiquenOro","CumHoja","CumHojaFresca")[j%3]
        a,b,c=(x,y+.009,frente+.05),(x+ancho,y_techo(x+ancho)+.01,frente+.11),(x+.045,y+.01,frente+.30)
        cara([a,b,c],(0,1,0),mat)
        xx=x+.08
        z=z_roca(xx,y-.02)-.03
        cara([(xx-ancho*.5,y-.03,z),(xx+ancho*.43,y-.03,z),
              (xx+ancho*.35,y-alto*.72,z_roca(xx,y-alto*.72)-.025),
              (xx,y-alto,z_roca(xx,y-alto)-.03)],(0,0,-1),mat)
    return p


def pena_de_la_gruta():
    """Bloque de granito agujereado desde el frente. La última sección cierra la cámara en el interior."""
    p=piece("Pena_De_La_Gruta")
    rng=random.Random(5086)
    base=-.52
    muestras=23

    def cara(v, exterior, mat):
        orden=list(range(len(v)))
        a,b,c=map(Vector,v[:3])
        if (b-a).cross(c-a).dot(Vector(exterior))>0:
            orden.reverse()
        p.mesh(v,[orden],mat,recalc=False)

    def banda(a,b,exterior,colores):
        for j in range(len(a)-1):
            q=[a[j],a[j+1],b[j+1],b[j]]
            normal=exterior(j) if callable(exterior) else exterior
            c=colores[(j*11+j//3)%len(colores)]
            cara([q[0],q[1],q[2]],normal,c)
            cara([q[0],q[2],q[3]],normal,c)

    aros=[]
    for tramo in range(6):
        anillo=[]
        for j in range(muestras):
            t=j/(muestras-1)*math.pi
            co=math.cos(t)
            si=math.sin(t)
            # El dintel de piedra se apoya en la roca: la garganta se estrecha hacia el fondo.
            if tramo==0:
                x=co*1.46
                y=base+si*3.7
                z=2.34+si*.20
            elif tramo==1:
                x=co*(1.74+.07*math.sin(5*t))
                y=base+si*4.22
                z=1.0+.22*math.sin(3.1*t)
            elif tramo==2:
                x=co*(1.90+.07*math.sin(3*t))
                y=base+si*4.57
                z=-.15+.14*math.sin(5*t)
            elif tramo==3:
                x=co*(3.36+.27*math.sin(4*t))
                y=base+si*(5.85+.26*math.cos(3*t))
                z=.30+.47*math.cos(4*t)
            elif tramo==4:
                x=co*(4.82+.24*math.cos(t*2))
                y=base+si*(6.42+.51*math.cos(4*t))
                z=1.52+.53*math.sin(3*t)
            else:
                x=co*(3.94+.53*si)
                y=base+si*(4.56+.33*math.sin(4*t))
                z=4.32+.55*math.cos(3*t)
            anillo.append((x,y,z))
        aros.append(anillo)
    for k in (0,1):
        banda(aros[k],aros[k+1],lambda j:(-aros[k][j][0],-aros[k][j][1]-.3,-.05),
              ("CumRocaFalla","CumRocaCara","CumRocaFalla","CumRoca"))
    banda(aros[2],aros[3],(0,.03,-1),("CumRocaCara","CumRoca","CumRocaLuz","CumRocaCara"))
    banda(aros[3],aros[4],(0,1,-.4),("CumRoca","CumRocaLuz","CumRoca","CumRocaCara","CumRocaLuz"))
    banda(aros[4],aros[5],(0,1,.8),("CumRocaCara","CumRoca","CumRocaLuz","CumRocaFalla"))
    for aro,z,afuera,mat in ((aros[0],2.40,(0,0,-1),"CumRocaFalla"),(aros[-1],4.8,(0,0,1),"CumRocaCara")):
        for j in range(muestras-1):
            cara([(0,base,z),aro[j],aro[j+1]],afuera,mat)
    # Vientre y piso de la oquedad también son superficies de roca, visibles a la altura del gato.
    for k in range(len(aros)-1):
        cara([aros[k][0],aros[k][-1],aros[k+1][-1],aros[k+1][0]],(0,-1,0),"CumRocaFalla")
    for j in range(2,muestras-2):
        a=Vector(aros[3][j]);b=Vector(aros[4][j])
        iz=Vector(aros[3][j-1]);de=Vector(aros[3][j+1])
        for k in range(3):
            t=rng.uniform(.1,.9)
            orig=a.lerp(b,t);orig.y+=.02
            u=(de-iz).normalized()
            planta=[orig-u*.085,orig+Vector((.02,.012,-.065)),orig+u*.19,orig+Vector((-.015,.02,.135))]
            cara(list(map(tuple,planta)),(0,1,0),"CumLiquenOro" if k==1 else "CumHoja")
    return p
