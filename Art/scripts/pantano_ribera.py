"""Muelle de la grúa, caseta, pabellón y ribera del Pantano del Olvido.

Origen en el pavimento o nivel de apoyo del objeto. Las dimensiones de las dos
tarimas, ventanas visuales entre soportes y arranques del toldo se deducen de la
pintura. Las piezas se instancian a escala uno; el constructor posee los caminos.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils.bvhtree import BVHTree
from kit_formas import (MATERIALS, Vector, bloque, curva, elipsoide, fronda, lamina,
                        maroma, musgo, piece, ring, tabla, termina, tocar, tubo)

# Colores lineales para la vista de estudio. El enumerado tiene traducción en Unity.
SWATCHES = {
    "MaderaPantano": (135, 97, 80), "MaderaClara": (172, 123, 90),
    "MaderaHumeda": (86, 68, 65), "CuerdaPantano": (147, 120, 82),
    "MetalPantano": (64, 66, 72), "OroPantano": (185, 135, 70),
    "LuzPantano": (255, 213, 123), "MusgoPantano": (113, 110, 55), "LiquenDorado": (151, 143, 71),
    "PiedraPantano": (103, 101, 125), "PiedraMusgo": (109, 115, 94),
    "TierraIsla": (82, 79, 64), "FangoPantano": (64, 69, 69),
    "CortezaPantano": (78, 64, 61), "HojaVioleta": (97, 81, 124),
    "HojaVioletaLuz": (122, 105, 152), "FollajeVioletaSombra": (69, 58, 82),
    "BarbaMusgo": (108, 105, 77), "RaizVoz": (173, 156, 156),
    "TelaCiruela": (102, 66, 82), "TelaBrezo": (145, 90, 105), "LozaTe": (202, 182, 149),
    "PinturaRoja": (128, 70, 72),
}

def srgb_lin(v):
    v = v / 255.0
    return v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4

MATERIALS.update({key: tuple(srgb_lin(v) / .57 for v in rgb) for key, rgb in SWATCHES.items()})
WOOD = ("MaderaPantano", "MaderaClara", "MaderaHumeda")
CLOTH = ("TelaCiruela", "TelaBrezo", "PinturaRoja")
STONE = "PiedraPantano"
IRON = "MetalPantano"
HEMP = "CuerdaPantano"

class Ancla:
    """Convierte un punto pintado a metros relativos a una pieza con pie conocido."""
    def __init__(self, px, py, elevacion=0.0):
        self.origen = self.mundo(px, py, elevacion)

    @staticmethod
    def mundo(px, py, h):
        distancia = 4461 * (13.81 - h) / (py + 877)
        return Vector(((px - 768) * distancia / 4461, h, distancia))

    def punto(self, px, py, altura=0):
        return self.mundo(px, py, self.origen.y + altura) - self.origen

    def vertical(self, px, py_abajo, py_arriba, altura=0):
        apoyo = self.punto(px, py_abajo, altura)
        distancia = (apoyo.z + self.origen.z)
        return apoyo + Vector((0, (py_abajo - py_arriba)*distancia/4461, 0))

def v(x, y, z):
    return Vector((x, y, z))

def viga(p, a, b, ancho, canto, mat, bisel=0.12):
    """Madero escuadrado inclinado; el corte del extremo deja ver ocho cantos."""
    a, b = Vector(a), Vector(b)
    eje = (b-a).normalized()
    referencia = v(0,1,0) if abs(eje.y) < 0.93 else v(0,0,1)
    lateral = eje.cross(referencia).normalized()
    normal = eje.cross(lateral).normalized()
    w, h = ancho/2, canto/2
    t = min(w,h)*bisel
    biselados = [(-w+t,-h),(w-t,-h),(w,-h+t),(w,h-t),
                 (w-t,h),(-w+t,h),(-w,h-t),(-w,-h+t)]
    pts = [tuple(q+lateral*x+normal*y) for q in (a,b) for x,y in biselados]
    faces = [list(reversed(range(8))),list(range(8,16))]
    faces += [[i,(i+1)%8,(i+1)%8+8,i+8] for i in range(8)]
    p.mesh(pts, faces, mat)

def remache(p, centro, radio):
    """Perno de seis caras con arandela, hundido en la cara frontal de una viga."""
    x, y, z = centro
    p.frustum((x, y, z + .009), (0,0,-1), radio, radio, .014, 9, IRON)
    p.frustum((x, y, z - .003), (0,0,-1), radio*.68, radio*.58, .011, 6, "OroPantano")

def parche_lona(p, a,b,c,d, semilla):
    """Un remiendo rectangular de bordes vencidos, con puntadas interrumpidas."""
    def punto(u,t):
        q=a.lerp(b,u).lerp(c.lerp(d,u),t)
        q.y -= math.sin(math.pi*u)*(.012+.036*t)+.020*math.sin(math.pi*t)
        q.y += .014*math.cos(u*math.tau*2.2)*t+.006
        return q
    rng=random.Random(semilla)
    left=rng.uniform(.22,.39); right=rng.uniform(.60,.78)
    top=rng.uniform(.37,.51); bottom=top+rng.uniform(.13,.22)
    q=[punto(left,top),punto(right,top),punto(right,bottom),punto(left,bottom)]
    p.card([tuple(v) for v in q],"TelaBrezo")
    for i in (0,2):
        a0,a1=q[i],q[(i+1)%4]
        for j in range(3):
            f=(j+.16)/3
            viga(p,a0.lerp(a1,f),a0.lerp(a1,f+.12),.005,.006,HEMP)

def tarima(p, poligono, angulo, semilla):
    """Corta las tablas contra el borde medido, incluido el giro y las puntas."""
    rng = random.Random(semilla)
    tan = v(math.cos(angulo),0,math.sin(angulo))
    normal = v(-tan.z,0,tan.x)
    uv = [(q.dot(tan),q.dot(normal)) for q in poligono]
    minimo = min(q[1] for q in uv); maximo = max(q[1] for q in uv)
    n = max(3,round((maximo-minimo)/.128)); paso = (maximo-minimo)/n
    for j in range(n):
        offset = minimo+(j+.5)*paso
        hits = []
        for (u0,t0),(u1,t1) in zip(uv,uv[1:]+uv[:1]):
            if min(t0,t1)<=offset<max(t0,t1):
                hits.append(u0+(u1-u0)*(offset-t0)/(t1-t0))
        if len(hits)<2:
            continue
        start,end = [tan*u+normal*offset for u in [min(hits),max(hits)]]
        mat = rng.choices(WOOD,[6,3,2])[0]
        tabla(p,(start.x,start.z),(end.x,end.z),paso*1.01,.068,mat,y=-.068,semilla=j+semilla,canto=.005)
        if j%3==0:
            for q in [start.lerp(end,.07), end.lerp(start,.07)]:
                p.frustum(tuple(q), (0,1,0),.009,.008,.003,6,IRON)
    for i, (a,b) in enumerate(zip(poligono,poligono[1:]+poligono[:1])):
        a, b = a.copy(),b.copy()
        viga(p,a-v(0,.115,0),b-v(0,.115,0),.09,.15,WOOD[2])
        pilote = a.lerp(b,.18)
        largo = rng.uniform(.58,.84)
        viga(p,pilote-v(0,largo,0),pilote+v(0,.04,0),.098,.108,WOOD[i%3])
        if i%2==0:
            viga(p,pilote-v(0,.43,0),a.lerp(b,.76)-v(0,.11,0),.061,.067,WOOD[2])

def mueble(p,x,z,w,d,h):
    for xx in [-.5,.5]:
        for zz in [-.5,.5]:
            at=v(x+xx*(w-.065),0,z+zz*(d-.065))
            viga(p,at,at+v(0,h,0),.04,.045,WOOD[0])
    for i in range(4):
        off=(i-1.5)*d/4
        tabla(p,(x-w/2,z+off),(x+w/2,z+off),d/4+.005,.032,WOOD[i%2],y=h,semilla=i)

def caja(p,x,z,w,d,h,marca=False):
    for i in range(5):
        off=(i-2)*w/5
        bloque(p,(x+off,h/2,z),(w/5-.004,h,d-.012),WOOD[(i+1)%3],.006)
        tabla(p,(x+off,z-d/2),(x+off,z+d/2),w/5,.025,WOOD[i%2],y=h,semilla=i+2,canto=.003)
    for lado in [-1,1]:
        for xx in [-1,1]:
            q=v(x+xx*(w/2-.019),0,z+lado*d/2)
            viga(p,q,q+v(0,h+.032,0),.035,.033,WOOD[1])
        for y in [.028,h-.02]:
            viga(p,v(x-w/2,y,z+lado*d/2),v(x+w/2,y,z+lado*d/2),.022,.034,WOOD[1])
    for xx in [-.33,.33]:
        bloque(p,(x+w*xx,h+.026,z),(.021,.013,d),IRON,.003)
    if marca:
        for signo in [-1,1]:
            viga(p,(x-.058,h*.5-.047*signo,z-d/2-.01),(x+.058,h*.5+.047*signo,z-d/2-.01),.009,.01,"LozaTe")
    bloque(p,(x,h-.025,z-d*.52),(.032,.05,.012),IRON,.003)

def soga_enrollada(p, centro, radio, vueltas):
    q=Vector(centro)
    puntos=[]
    for i in range(vueltas*18+1):
        t=i/(vueltas*18); r=radio*(.28+.72*t); ang=t*vueltas*math.tau
        puntos.append(tuple(q+v(r*math.cos(ang),0,r*math.sin(ang))))
    p.sweep(puntos,[.009]*len(puntos),HEMP,segments=5)

def farol_colgado(p,cadena,base):
    cima=Vector(cadena); pie=Vector(base)
    altura=.15; linterna=pie+v(0,altura,0)
    tubo(p,[cima,(cima+linterna)/2,linterna],[.008,.007,.008],IRON,pasos=2,segmentos=6)
    p.lathe([(.012,.145),(.074,.117),(.070,.104),(.047,.096)],"OroPantano",center=tuple(pie),segments=6)
    p.lathe([(.036,.008),(.055,.020),(.063,.094),(.048,.106)],"LuzPantano",center=tuple(pie),segments=6)
    p.lathe([(.038,.0),(.064,.016),(.063,.024)],"OroPantano",center=tuple(pie),segments=6)
    for i in range(6):
        a=i*math.tau/6
        q=pie+v(.059*math.cos(a),.016,.059*math.sin(a))
        p.sweep([tuple(q),tuple(q+v(.003*math.cos(a),.090,.003*math.sin(a)))],[.005,.006],IRON,segments=5)

def vela(p, cresta_a, cresta_b, alero_a, alero_b, semilla, mat):
    """Gajos cortados al bies. Un paño se vence entre los dos cabios laterales."""
    rng=random.Random(semilla)
    aa,bb,cc,dd=map(Vector,(cresta_a,cresta_b,alero_a,alero_b))
    nx,ny=8,5; vertices=[]; caras=[]; borde=[]
    for j in range(ny+1):
        t=j/ny
        for i in range(nx+1):
            u=i/nx
            q=aa.lerp(bb,u).lerp(cc.lerp(dd,u),t)
            q.y-=math.sin(math.pi*u)*(.012+.036*t)+.020*math.sin(math.pi*t)
            q.y+=.014*math.cos(u*math.tau*2.2)*t
            if j==ny: borde.append(q.copy())
            vertices.append(tuple(q))
    for j in range(ny):
        for i in range(nx):
            k=j*(nx+1)+i;caras.append([k,k+1,k+nx+2,k+nx+1])
    p.mesh(vertices,caras,mat,double=True,recalc=False)
    for i in range(0,nx,2):
        a,b=borde[i],borde[i+2]
        if rng.random()<.16: continue
        q=a.lerp(b,rng.uniform(.29,.76))
        q.y-=rng.uniform(.015,.140) if i%3 else rng.uniform(.09,.20)
        q.z+=rng.uniform(-.018,.016)
        p.card([tuple(a),tuple(b),tuple(q)],mat)
    if semilla % 3 == 0:
        parche_lona(p,aa,bb,cc,dd,semilla)
    # Reborde cosido, curvado en la misma dirección que el tejido.
    for u in [0,1]:
        a,b=(aa,cc) if u==0 else (bb,dd)
        m=a.lerp(b,.52);m.y-=.024
        tubo(p,[tuple(a),tuple(m),tuple(b)],[.008,.010,.007],WOOD[2],pasos=4,segmentos=5)

def mantel(p,x,z):
    p.mesh([(x-.22,.142,z+.115),(x+.22,.142,z+.115),(x+.22,.142,z-.105),(x-.22,.142,z-.105),
            (x+.217,.026,z-.117),(x-.215,.019,z-.117)],[[0,1,2,3],[3,2,4,5]],"PinturaRoja",double=True)
    for xx in [-.194,.194]:
        tubo(p,[(x+xx,.144,z+.115),(x+xx,.145,z-.102),(x+xx,.025,z-.12)],
             [.007,.007,.006],"OroPantano",pasos=2,segmentos=5)
    pts=[(x-.072,.140,z+.015),(x-.026,.142,z-.029),(x,.142,z-.087),
         (x+.032,.142,z-.03),(x+.073,.14,z+.014)]
    tubo(p,pts,[.004,.008,.007,.007,.004],"LozaTe",pasos=2,segmentos=5)

def estera(p,q,w,d):
    q=Vector(q)
    bloque(p,tuple(q+v(0,.004,0)),(w,.008,d),HEMP,.002)
    for s in [-1,1]:
        for j in [1,3]:
            borde=q+v(s*(w/2-j*.013),.009,0)
            viga(p,borde-v(0,0,d*.47),borde+v(0,0,d*.47),.005,.006,WOOD[0])
    for i in range(8):
        off=(i-3.5)*w*.09
        q1=q+v(off,.010,0)
        p.card([tuple(q1+v(-.016,0,0)),tuple(q1+v(0,0,.026)),
                tuple(q1+v(.016,0,0)),tuple(q1-v(0,0,.026))],WOOD[2])

def tetera(p,x,y,z):
    at=(x,y,z)
    p.lathe([(.032,0),(.063,.012),(.066,.055),(.043,.085),(.037,.089)],"LozaTe",center=at,segments=14)
    p.lathe([(.044,.088),(.046,.094),(.022,.104),(.012,.113)],"LozaTe",center=at,segments=14)
    p.lathe([(.047,.068),(.048,.071),(.045,.074)],"TelaBrezo",center=at,segments=14,cap=False)
    p.lathe([(.012,.112),(.017,.12),(.008,.126)],"OroPantano",center=at,segments=10)
    c=v(x,y,z)
    tubo(p,[tuple(c+v(.048,.028,0)),tuple(c+v(.086,.056,0)),tuple(c+v(.097,.088,0)),
            tuple(c+v(.109,.094,0))],[.025,.017,.012,.014],"LozaTe",pasos=3,segmentos=8)
    tubo(p,[tuple(c+v(-.041,.071,0)),tuple(c+v(-.079,.087,.003)),tuple(c+v(-.088,.041,0)),
            tuple(c+v(-.052,.024,0))],[.008,.008,.009,.008],WOOD[2],pasos=4,segmentos=6)

def tazon(p,x,y,z):
    p.lathe([(.015,0),(.025,.006),(.024,.023),(.029,.036),(.025,.036),(.018,.014)],"LozaTe",center=(x,y,z),segments=10,cap=False)
    p.lathe([(.018,.025),(.022,.027)],WOOD[2],center=(x,y,z),segments=10)
    ring(p,(x+.029,y+.023,z),(0,0,1),.010,.004,.005,10,"LozaTe")

def cubeta(p,x,z):
    for i in range(14):
        sector=i*math.tau/14
        p.lathe([(.105,.012),(.124,.104),(.118,.210),(.106,.216),(.105,.184)],
                WOOD[i%3],center=(x,0,z),segments=2,start=sector,sweep=math.tau/14*.96,cap=False,smooth=False)
    for y,r in [(.039,.113),(.159,.124),(.207,.119)]:
        ring(p,(x,y,z),(0,1,0),r,.009,.012,16,IRON)
    p.lathe([(.097,.14),(.106,.159)],"FangoPantano",center=(x,0,z),segments=14)

def refugio():
    p=piece("Caseta_Herbolaria"); ancla=Ancla(456,555)
    pol=[(354,539),(421,515),(503,514),(548,543),(568,568),(534,581),(437,588),(371,568)]
    tarima(p,[ancla.punto(*q) for q in pol],.18,179)
    apoyos=[(377,552,457),(397,558,462),(442,538,451),(545,552,449)]
    for i,(x,base,alto) in enumerate(apoyos):
        a=ancla.punto(x,base); b=ancla.vertical(x,base,alto)
        viga(p,a,b,.073,.084,WOOD[i%3])
        bloque(p,tuple(a+v(0,.06,0)),(.112,.117,.10),WOOD[2],.007)
        lateral= -.175 if i%2 else .16
        viga(p,b-v(0,.24,0),b+v(lateral,-.046,.01),.039,.045,WOOD[0])
    tras=[ancla.punto(377,552),ancla.punto(442,531),ancla.punto(545,552)]
    for a,b in zip(tras,tras[1:]):
        viga(p,a+v(0,.204,0),b+v(0,.204,0),.039,.056,WOOD[1])
    pico=ancla.punto(456,414,1.31)
    puntas=[(353,456, .915),(395,468,.912),(448,458,.923),(497,457,.932),
            (558,449,.981),(509,439,.934),(460,431,.945),(392,443,.921)]
    puntas=[ancla.punto(*q) for q in puntas]
    for i,(a,b) in enumerate(zip(puntas,puntas[1:]+puntas[:1])):
        ab=a.lerp(b,.50)
        viga(p,pico,a,.032,.034,WOOD[0])
        vela(p,pico+(a-pico)*.038,pico+(ab-pico)*.045,a,ab,201+i*2,CLOTH[i%3])
        vela(p,pico+(ab-pico)*.045,pico+(b-pico)*.038,ab,b,202+i*2,CLOTH[i%3])
        if i in [0,3,4,5,7]:
            for k in range(3):
                sitio=a.lerp(b,(k+.55)/3)
                musgo(p,tuple(sitio+v(0,.014,0)),(.042,.023,.048),752+i*9+k, fleco=5,largo=.075,mat="MusgoPantano")
    bloque(p,tuple(pico+v(0,.014,0)),(.12,.057,.13),WOOD[1],.014,giro=19)
    farol_colgado(p,ancla.punto(506,458,.93),ancla.punto(506,489,.64))
    mant=ancla.punto(425,531); mueble(p,mant.x,mant.z,.53,.25,.105); mantel(p,mant.x,mant.z)
    mesa=ancla.punto(487,543); mueble(p,mesa.x,mesa.z,.53,.28,.19)
    tetera(p,mesa.x-.062,.225,mesa.z+.01)
    for dx,dz in [(.081,-.047),(.151,.035)]:
        tazon(p,mesa.x+dx,.225,mesa.z+dz)
    ton=ancla.punto(412,530);cubeta(p,ton.x,ton.z)
    estera(p,ancla.punto(461,563),.55,.38)
    # Vapor del té visto sobre el oscuro del interior: dos cintas quebradas y apenas crema.
    for lado in (-1,1):
        base=v(mesa.x-.061,.35,mesa.z+.012)
        pts=[base + v(.026*math.sin(t*6+lado*.42),t*.13,.007*t) for t in (0,.21,.46,.72,1)]
        tubo(p,[tuple(pt) for pt in pts],[.003,.0038,.0017,.0024,.0007],"LozaTe",pasos=2,segmentos=3)
    for i,apoyo in enumerate(tras):
        remache(p,apoyo+v(0,.205,-.023),.018)


def tornapunta_toldo(p,ancla,apoyos,borde):
    """Toldo de muelle a un agua con costillas de madera y paños independientes."""
    for i,(x,py,eave) in enumerate(apoyos):
        a=ancla.punto(x,py)
        b=ancla.vertical(x,py,eave)
        viga(p,a,b,.067,.075,WOOD[i%3])
        for lateral in [-.12,.13]:
            viga(p,b-v(0,.20,0),b+v(lateral,-.012,-.01),.035,.044,WOOD[1])
    frente0,frente1,tras0,tras1=borde
    for a,b in [(frente0,frente1),(tras0,tras1)]:
        viga(p,a,b,.039,.041,WOOD[1])
    n=4
    for i in range(n):
        a=tras0.lerp(tras1,i/n);b=tras0.lerp(tras1,(i+1)/n)
        c=frente0.lerp(frente1,i/n);d=frente0.lerp(frente1,(i+1)/n)
        d.y += [.012,-.027,.008,-.017][i]
        viga(p,a,c,.039,.036,WOOD[0])
        vela(p,a,b,c,d,385+i,CLOTH[i%3])

def taller():
    p=piece("Taller_Polea");ancla=Ancla(1007,683)
    pol=[(909,677),(936,649),(1031,649),(1094,671),(1117,696),(1089,716),(986,699),(928,688)]
    tarima(p,[ancla.punto(*q) for q in pol],-.30,312)
    fr0=ancla.punto(987,609,.60);fr1=ancla.punto(1071,628,.57)
    tr0=ancla.punto(985,596,.61);tr1=ancla.punto(1072,618,.58)
    tornapunta_toldo(p,ancla,[(1004,659,602),(1060,675,624)],(fr0,fr1,tr0,tr1))
    for x,py in [(987,659),(1016,661)]:
        at=ancla.punto(x,py); cubeta(p,at.x,at.z)
    centro=ancla.punto(1018,670)
    caja(p,centro.x,centro.z,.43,.27,.225,True)
    deposito=ancla.punto(1065,686);caja(p,deposito.x,deposito.z,.28,.26,.213)
    tetera_chica=ancla.punto(1013,657,.255)
    p.lathe([(.024,0),(.035,.014),(.029,.09),(.018,.096)],"LozaTe",center=tuple(tetera_chica),segments=12)
    ring(p,tuple(tetera_chica+v(.032,.052,0)),(0,0,1),.024,.007,.008,10,HEMP)
    for i in range(4):
        q=deposito+v((i-1.5)*.043,.255,0)
        viga(p,q-v(.02,0,.044),q+v(.026,0,.049),.018,.011,IRON)
        bloque(p,tuple(q+v(.026,0,.049)),(.042,.013,.019),WOOD[1],.003)
    farol_colgado(p,ancla.punto(1040,619,.61),ancla.punto(1040,653,.38))
    estera(p,ancla.punto(1008,682),.47,.25)
    soga_enrollada(p,ancla.punto(961,675)+v(0,.018,0),.115,4)

def grua():
    p=piece("Grua_De_Marea"); ax=Ancla(959,669)
    base=ax.punto(958,667); top=ax.vertical(958,667,564)
    canto=top.y
    for z in [-.049,.047]:
        viga(p,base+v(0,.032,z),top+v(.015,.005,z),.064,.068,WOOD[0 if z<0 else 1])
    cuello=top-v(0,.050,0); fin=ax.punto(920,579,cuello.y-.072)
    viga(p,cuello+v(.065,.008,0),fin,.10,.086,WOOD[1])
    viga(p,base+v(.006,.53,0),fin.lerp(cuello,.21),.049,.067,WOOD[0])
    pata=base+v(.278,.016,-.095)
    viga(p,top-v(0,.334,0),pata,.067,.080,WOOD[1])
    bloque(p,tuple(base+v(.080,.029,0)),(.39,.058,.265),WOOD[2],.012)
    for y in [.125,.148]:
        ring(p,tuple(base+v(0,y,0)),(0,1,0),.094,.009,.013,9,HEMP)
    rueda=fin-v(0,.070,.055)
    # Cajera doble y rueda con cubo, garganta y radios a la vista del jugador.
    for z in [-.019,.019]:
        ring(p,tuple(rueda+v(0,0,z)),(0,0,1),.079,.021,.016,16,WOOD[1])
    ring(p,tuple(rueda),(0,0,1),.074,.016,.032,18,HEMP)
    for i in range(4):
        a=math.tau*i/4+.17
        viga(p,rueda,rueda+v(math.cos(a)*.071,math.sin(a)*.071,0),.015,.012,WOOD[2])
    p.frustum(tuple(rueda-v(0,0,.055)),(0,0,1),.022,.022,.112,10,IRON)
    remache(p,tuple(base+v(0,.51,-.074)),.028)
    remache(p,tuple(cuello+v(0,0,-.082)),.031)
    # Collar exterior del guardacabo alrededor de la rueda y pequeño cabestrante al pie.
    ring(p,tuple(rueda-v(0,0,.04)),(0,0,1),.083,.010,.013,24,"OroPantano")
    carrete=base+v(-.07,.21,-.078)
    for j in range(5):
        ring(p,tuple(carrete+v(0,0,j*.016)),(0,0,1),.055,.012,.016,14,HEMP)
    viga(p,carrete-v(0,0,.026),carrete+v(.071,.026,-.034),.018,.016,IRON)
    for s in [-1,1]:
        inicio=rueda+v(s*.07,-.015,0)
        fin_cuerda=rueda+v(-.026,-.256,0)
        maroma(p,tuple(inicio),tuple(fin_cuerda+v(s*.009,0,0)),.006,.008,HEMP,paso=.030)
    asa=rueda+v(-.027,-.285,0)
    ring(p,tuple(asa),(0,0,1),.029,.008,.014,12,IRON)
    gancho=[asa+v(0,-.015,0),asa+v(-.037,-.033,0),asa+v(-.048,-.081,0),
            asa+v(-.016,-.115,0),asa+v(.029,-.107,0),asa+v(.044,-.073,0),asa+v(.031,-.046,0)]
    tubo(p,[tuple(q) for q in gancho],[.015,.019,.020,.019,.014,.008,.002],"OroPantano",pasos=4,segmentos=7)
    union=gancho[3]+v(0,-.008,0)
    carga=ax.punto(925,675,.050)
    for offset in [-.115,.115]:
        amar=carga+v(offset,0,offset*.7)
        maroma(p,tuple(union),tuple(amar),.007,.008,HEMP,paso=.041)
    viga(p,carga-v(.175,0,.113),carga+v(.175,0,.113),.051,.045,WOOD[1])

def pabellon():
    p=piece("Pabellon_De_Carga"); ancla=Ancla(1440,496)
    pol=[(1364,495),(1393,475),(1453,465),(1509,482),(1518,500),(1470,521),(1407,533),(1361,515)]
    tarima(p,[ancla.punto(*q) for q in pol],-.13,533)
    fr0=ancla.punto(1406,402,.871);fr1=ancla.punto(1516,426,.781)
    tr0=ancla.punto(1410,391,.885);tr1=ancla.punto(1519,411,.809)
    tornapunta_toldo(p,ancla,[(1452,496,415),(1503,496,426)],(fr0,fr1,tr0,tr1))
    banco=ancla.punto(1471,487); mueble(p,banco.x,banco.z,.59,.23,.125)
    for dx in [-.24,.24]:
        at=banco+v(dx,0,.107);viga(p,at,at+v(0,.318,.03),.038,.037,WOOD[0])
    for y in [.224,.292]:
        at=banco+v(0,y,.129)
        viga(p,at-v(.28,0,0),at+v(.28,0,0),.038,.048,WOOD[1])
    for x,py,w,d,h in [(1409,489,.28,.25,.19),(1495,499,.24,.215,.235)]:
        base=ancla.punto(x,py); caja(p,base.x,base.z,w,d,h)
    farol_colgado(p,ancla.punto(1420,404,.89),ancla.punto(1420,448,.52))
    estera(p,ancla.punto(1433,504),.48,.29)

def polvorin(p,x,y,z,radio,alto,rng):
    """Peñas orientadas que conservan la fractura vertical y el chaflán superior."""
    n=rng.choice([5,6,7]); ang=rng.uniform(0,.6); puntos=[]
    for i in range(n):
        a=i*math.tau/n+ang+rng.uniform(-.17,.17)
        r=radio*rng.uniform(.70,1.18);puntos.append((math.cos(a)*r,math.sin(a)*r*.81))
    base=[];ceja=[];superior=[]
    for xx,zz in puntos:
        base.append((x+xx*.94,y-.095+rng.uniform(-.04,.025),z+zz*.94))
        ceja.append((x+xx,y+alto*.75+rng.uniform(-.035,.029),z+zz))
        superior.append((x+xx*.83-.018,y+alto+rng.uniform(-.025,.018),z+zz*.83))
    p.hull(base+ceja+superior,STONE)
    return (x,y+alto,z)

def isla():
    p=piece("Islote_Raices"); ancla=Ancla(793,542,-.34); rng=random.Random(77)
    sil=[(641,544),(675,526),(713,518),(763,495),(817,488),(864,504),(902,522),
         (915,547),(893,560),(837,569),(790,568),(743,565),(700,564),(654,558)]
    contorno=[ancla.punto(x,y) for x,y in sil]
    centro=ancla.punto(790,539)
    superior=[centro.lerp(q,.86)+v(0,.29+rng.uniform(-.020,.017),0) for q in contorno]
    inferior=[q-v(0,.12,0) for q in contorno]
    p.mesh([tuple(q) for q in inferior+superior],
           [list(reversed(range(len(contorno)))),list(range(len(contorno),len(contorno)*2))]+
           [[i,(i+1)%len(contorno),(i+1)%len(contorno)+len(contorno),i+len(contorno)] for i in range(len(contorno))],"TierraIsla")
    for i,(a,b) in enumerate(zip(contorno,contorno[1:]+contorno[:1])):
        n=max(1,round((a-b).length/.25))
        for j in range(n):
            q=a.lerp(b,j/n).lerp(centro,rng.uniform(.035,.13))
            tam=rng.uniform(.137,.214); al=rng.uniform(.16,.31)
            cima=polvorin(p,q.x,-.020,q.z,tam,al,rng)
            if rng.random()<.8:
                musgo(p,cima,(tam*.77,.026,tam*.67),i*41+j,fleco=6,largo=.075,mat="MusgoPantano")
    # La costra de líquenes comparte aristas con las peñas; la cara frontal queda a roca viva.
    for i,(outer,nxt) in enumerate(zip(contorno,contorno[1:]+contorno[:1])):
        inner=outer.lerp(centro,.42)
        edge_a=outer.lerp(centro,.14)+v(0,.289,0)
        edge_b=nxt.lerp(centro,.17)+v(0,.302,0)
        apex=inner+v(0,.312,0)
        if i%4!=2:
            p.card([tuple(edge_a),tuple(edge_b),tuple(apex)],"MusgoPantano")
        pos=edge_a.lerp(edge_b,.6)+v(0,.008,0)
        musgo(p,tuple(pos),(.16,.029,.134),i+81,fleco=9,largo=.09,mat="MusgoPantano")
    for _ in range(55):
        q=centro.lerp(rng.choice(contorno),rng.uniform(.16,.83))
        if rng.random()<.36:
            polvorin(p,q.x,.25,q.z,rng.uniform(.055,.115),rng.uniform(.04,.12),rng)
        else:
            musgo(p,tuple(q+v(0,.297,0)),(.08,.018,.11),rng.randrange(4000),fleco=3,largo=.040,mat="MusgoPantano")

SOMBRA="FollajeVioletaSombra"
HOJA="HojaVioleta"
LUZ="HojaVioletaLuz"

def penacho(p,base,ang,radio,semilla,lejos=False):
    """Grupo de ramillas. El alma sombreada apenas asoma entre hojuelas externas."""
    rng=random.Random(semilla)
    d=v(math.cos(ang),0,math.sin(ang))
    lado=v(-d.z,0,d.x)
    masa=base+d*.10*radio
    # Silueta lobulada e inclinada siguiendo la dirección de crecimiento;
    # la segunda corona cae más a medida que se aleja de la horquilla.
    n=8 if lejos else 12
    cima=masa+v(0,.35*radio,0)
    anillo=[]; perfil=[]
    for i in range(n):
        a=math.tau*i/n+rng.uniform(-.10,.10)
        rv=rng.uniform(.76,1.14)
        forma=d*(math.cos(a)*rv*radio)+lado*(math.sin(a)*rv*radio*.77)
        frente=.14+.32*math.cos(a)
        anillo.append(masa+forma*.59+v(0,radio*(.19-.49*frente+rng.uniform(-.07,.07)),0))
        perfil.append(masa+forma+v(0,-radio*(frente+rng.uniform(.17,.45)),0))
    bajo=masa-v(0,.48*radio,0)
    verts=[tuple(cima),tuple(bajo)]+[tuple(k) for k in anillo+perfil]
    indices={SOMBRA:[],HOJA:[],LUZ:[]}
    for j in range(n):
        k=(j+1)%n
        indices[HOJA if j%4 else SOMBRA].append([0,2+j,2+k])
        indices[HOJA if (j+semilla)%5<3 else SOMBRA].append([2+j,2+k,2+n+k,2+n+j])
        indices[SOMBRA].append([1,2+n+k,2+n+j])
    for mat,caras in indices.items():
        if caras:
            lamina(p,verts,caras,mat,tuple(bajo),normal_up=.80)
    # Las hojas de cada pequeña ramilla comparten color. El volumen y los
    # huecos se leen desde el juego incluso con las texturas reducidas.
    count=3 if lejos else 6
    for j in range(count):
        a=ang+(j/count)*math.tau+rng.uniform(-.24,.24)
        hacia=v(math.cos(a),0,math.sin(a))
        l=v(-hacia.z,0,hacia.x)
        es_luz=(j+semilla)%6 in (0,3)
        grupo=LUZ if es_luz else HOJA if (j+semilla)%4 else SOMBRA
        distancia=rng.uniform(.79,1.27)*radio
        raiz=cima+hacia*rng.uniform(.04,.24)*radio+v(0,rng.uniform(-.04,.10)*radio,0)
        # Dos o tres tejas de hoja a cada lado, unidas desde arriba pero con
        # fondo visible en la punta. El último par cae casi en vertical.
        pares=2 if lejos or j%3 else 3
        tilt=rng.uniform(.75,1.40)
        for i in range(pares):
            t=(i+.35)/(pares+.35)
            at=raiz+hacia*(t*distancia)+v(0,-radio*(.13*t+.64*t*t),0)
            for sign in (-1,1):
                largo=radio*(.68-.17*t)*rng.uniform(.79,1.16)
                direccion=(hacia*.59+l*(sign*(.62-.25*t))).normalized()
                width=v(-direccion.z,0,direccion.x)*largo*(.28 if i!=0 else .35)
                punta=at+direccion*largo-v(0,largo*((.45+.49*t)*tilt),0)
                hombro=at.lerp(punta,.40)+v(0,largo*.18,0)
                pts=[at,hombro+width,punta,hombro-width*.89]
                cola=HOJA if grupo==LUZ and (j+sign)%3==0 else grupo
                lamina(p,[tuple(q) for q in pts],[[0,1,2],[2,3,0]],
                       cola,tuple(bajo),normal_up=.78)

def barba_de_agua(p,inicio,largo,ancho,rng):
    """Colgante de liquen. Los dos costados no se mueven en paralelo."""
    caida=v(rng.uniform(-.13,.13)*largo,0,rng.uniform(-.06,.06)*largo)
    perfil=[]
    for i in range(7):
        t=i/6
        centro=inicio+caida*t+v(math.sin(3*t)*ancho*.93,-largo*t,.18*ancho*math.sin(t*8))
        w=ancho*(1-.94*t)*[1.,.76,1.17,.61,1.02,.64,.34][i]
        perfil.extend([tuple(centro-v(w,0,0)),tuple(centro+v(w*.60,w*.31,0))])
    caras=[[2*j,2*j+1,2*j+3,2*j+2] for j in range(6)]
    lamina(p,perfil,caras,"BarbaMusgo",tuple(inicio),normal_up=.38)
    if ancho>.021:
        base=inicio.lerp(inicio+caida-v(0,largo,0),rng.uniform(.33,.52))
        pts=[base+v(ancho,0,0),base+v(ancho*2.7,-ancho*.8,0),
             base+v(ancho*3.2,-largo*.37,0),base+v(ancho*.5,-ancho*3.6,0)]
        lamina(p,[tuple(q) for q in pts],[[0,1,2,3]],"BarbaMusgo",tuple(inicio),normal_up=.38)

def mechon(p,q,r,g,semilla,primer_plano=False):
    """Nudos de copa irregulares, con uno o dos huecos entre penachos vecinos."""
    rng=random.Random(semilla)
    ang=rng.uniform(0,math.tau);nudos=8 if primer_plano else 7
    for i in range(nudos):
        # Espiral de crecimiento de la rama, con la punta más alta cerca de la base.
        a=ang+i*2.39996+rng.uniform(-.20,.20)
        t=math.sqrt((i+.10)/nudos)
        d=v(math.cos(a),0,math.sin(a))
        at=q+d*(r*.88*t)+v(0,r*(.23-.39*t+rng.uniform(-.09,.09)),0)
        rad=r*rng.uniform(.265,.41)*(1.10 if i<2 else 1)
        penacho(p,at,a,rad,semilla*19+i)
        if i%2==0:
            izquierda=d.cross(v(0,1,0))
            for j in range(2 if i%3 else 3):
                inicio=at+d*(rad*rng.uniform(.52,.94))+izquierda*rad*(j-1)*.48
                barba_de_agua(p,inicio,rng.uniform(.25,.96)*g,rng.uniform(.015,.035)*g,rng)

def costra_de_orilla(p,eje,altura,semilla,raices,lejos=False):
    """Pequeñas islas de liquen adheridas a la corteza y aletas del tronco."""
    rng=random.Random(5337+semilla)
    escala=altura/4.7
    arbol=BVHTree.FromBMesh(p.bm)

    def centro(y):
        i=next((i for i,x in enumerate(eje[1:],1) if x.y>=y),len(eje)-1)
        return eje[i-1].lerp(eje[i],min(1,max(0,(y-eje[i-1].y)/(eje[i].y-eje[i-1].y))))

    def parche(x,tan,asc,dir,ancho,largo,mat):
        """Proyecta una roseta de borde irregular y la pliega a la piel real."""
        def piel(pos):
            toque=tocar(arbol,pos+dir*(1.40*escala),-dir,2.90*escala)
            if toque is None:
                return None
            pt,n=toque
            return pt+n*(.008*escala)
        medio=piel(x)
        if medio is None:
            return
        n=11
        pts=[tuple(medio)]; indices=[]
        slots=[]
        for j in range(n):
            a=math.tau*j/n
            fac=rng.uniform(.63,.84) if j%2 else rng.uniform(.89,1.16)
            q=piel(x+tan*(math.cos(a)*ancho*fac)+asc*(math.sin(a)*largo*fac))
            if q is None or (q-medio).length>max(ancho,largo)*3.0:
                slots.append(None)
            else:
                slots.append(len(pts));pts.append(tuple(q))
        for j in range(n):
            a,b=slots[j],slots[(j+1)%n]
            if a is not None and b is not None:
                indices.append([0,a,b])
        if indices:
            lamina(p,pts,indices,mat,tuple(medio-dir*escala*.40),normal_up=.28)

    for j in range(5 if lejos else 8):
        # En los lados húmedos las manchas suben por las costuras y se interrumpen
        # en las faldas secas. La fachada que mira a cámara recibe dos regueros.
        a=-math.pi*.5+.67*j+rng.uniform(-.12,.12)
        d=v(math.cos(a),0,math.sin(a))
        tan=v(-d.z,0,d.x)
        tope=rng.uniform(.12,.29)*altura
        for i in range(rng.randint(3,5) if lejos else rng.randint(6,9)):
            y=.045*altura+rng.random()*tope
            at=centro(y)+tan*rng.uniform(-.085,.085)*escala
            ancho=rng.uniform(.074,.188)*escala; largo=rng.uniform(.051,.16)*escala
            parche(at,tan,v(0,1,0),d,ancho,largo,'MusgoPantano')
            if i%3!=2:
                parche(at+tan*ancho*.35+v(0,largo*.37,0),tan,v(0,1,0),d,
                       ancho*.57,largo*.46,'LiquenDorado')
    for idx,(extremo,hombro) in enumerate(raices):
        # Se mide la cara superior de la raíz después de construir su relieve.
        for j in range(2 if lejos else 4):
            pos=hombro.lerp(extremo,.14+.15*j)
            rad=(hombro-extremo);rad.y=0;rad.normalize()
            tan=v(-rad.z,0,rad.x)
            parche(pos,tan,rad,v(0,1,0),(.14-.019*j)*escala,(.20-.021*j)*escala,
                   'LiquenDorado' if idx%3==0 and j==1 else 'MusgoPantano')

def monte(p,altura,forma,semilla,visita=False):
    """El mismo lenguaje de corteza, con tres esqueletos y distribuciones de copa."""
    rng=random.Random(semilla); g=altura/4.7
    ejes=[
        [(-.07,0,.05),(-.17,.18,.09),(-.31,.37,.04),(.08,.59,.04),(.28,.79,-.01),(.09,.98,.05)],
        [(.04,0,.02),(.10,.19,.02),(.06,.36,.01),(-.23,.51,.04),(-.31,.74,.06),(-.53,.92,.09)],
        [(.02,0,.02),(.09,.20,-.02),(.30,.45,.02),(.45,.60,.03),(.58,.78,.03),(.44,.90,-.05)],
        [(.02,0,.01),(.01,.21,0),(.08,.4,.02),(.12,.55,.01),(.07,.75,.04),(.02,.91,0)]
    ]
    eje=[v(x*g,height*altura,z*g) for x,height,z in ejes[forma]]
    radio=.34*g if not visita else .52*g
    radios=[radio*1.39,radio*1.04,radio*.87,radio*.65,radio*.42,radio*.09]
    tubo(p,[tuple(q) for q in eje],radios,"CortezaPantano",pasos=4,segmentos=11,smooth=True)
    raices=[]
    for i in range(9):
        a=i*math.tau/9+rng.uniform(-.24,.24); d=v(math.cos(a),0,math.sin(a));n=v(-d.z,0,d.x)
        largo=rng.uniform(.62,1.22)*g; deriva=rng.uniform(-.22,.22)*g
        base=eje[0];r0=base+d*largo+n*deriva+v(0,-.035*g,0)
        q1=base+d*largo*.70+v(0,.12*g,0)+n*deriva
        q2=eje[1].lerp(eje[0],.68)+d*radio*.93
        raices.append((r0,q2))
        q3=eje[1]+d*radios[1]*.89
        q4=eje[2].lerp(eje[3],rng.uniform(.04,.42))+d*radios[2]*.79
        tubo(p,[tuple(q) for q in [r0,q1,q2,q3,q4]],[.009*g,.095*g,.166*g,.129*g,.016*g],
             "CortezaPantano",pasos=3,segmentos=6)
        m=q1.lerp(q2,rng.uniform(.40,.70))
        if i%2==0:
            musgo(p,tuple(m),(.092*g,.04*g,.083*g),i+semilla,fleco=4,largo=.081*g,mat="MusgoPantano")
    # Los pliegues longitudinales conectan los contrafuertes del suelo con las
    # dos ramas principales. La estrecha cara clara y la hendida son independientes.
    for j in range(8):
        ang=math.tau*j/8+.27
        pts=[]
        for k,at in enumerate(eje[:5]):
            giro=ang+.17*k+.12*math.sin(semilla*.5+j*.69+k)
            distance=radios[k]*(.94 if k>0 else 1.25)
            pts.append(at+v(math.cos(giro)*distance,0,math.sin(giro)*distance))
        gros=g*(.055 if j%3 else .075)
        tubo(p,[tuple(q) for q in pts],[gros*.33,gros*1.2,gros,gros*.7,gros*.13],
             "CortezaPantano",pasos=5,segmentos=5)
        for t in (.13,.29,.55):
            if rng.random()<.42:
                at=pts[0].lerp(pts[1],t)
                musgo(p,tuple(at),(.075*g,.060*g,.094*g),semilla+j*21+int(t*100),
                      fleco=3,largo=.045*g,mat="MusgoPantano")
    costra_de_orilla(p,eje,altura,semilla,raices)
    if forma==1:
        eje_b=[eje[1],eje[2]+v(.09*g,.01*g,0),eje[3]+v(.53*g,.16*g,0),eje[4]+v(1.0*g,-.07*g,-.19*g),eje[5]+v(1.21*g,-.27*g,-.30*g)]
        tubo(p,[tuple(q) for q in eje_b],[.19*g,.18*g,.145*g,.075*g,.01*g],"CortezaPantano",pasos=4,segmentos=8)
    else:eje_b=eje
    brazos = {
        0:[(.51,205,1.35),(.55,20,1.28),(.63,76,1.39),(.69,152,1.30),(.72,292,1.16),(.83,329,.94),(.89,218,.83)],
        1:[(.45,180,1.36),(.51,318,1.15),(.59,100,1.25),(.68,202,1.23),(.70,32,1.41),(.74,287,1.18),(.82,163,.91)],
        2:[(.42,162,1.30),(.53,209,1.59),(.63,341,.84),(.66,76,.80),(.72,162,1.32),(.81,277,.91)],
        3:[(.44,213,1.09),(.47,29,1.12),(.54,143,1.26),(.67,286,1.20),(.72,68,.91),(.75,195,1.39),(.84,322,.76)]
    }[forma]
    for i,(nivel,az,l) in enumerate(brazos):
        actual=eje_b if forma==1 and i%2 and i>=3 else eje
        y=nivel*altura
        k=next((k for k in range(1,len(actual)) if actual[k].y>=y),len(actual)-1)
        t=max(0,min(1,(y-actual[k-1].y)/(actual[k].y-actual[k-1].y)))
        arr=actual[k-1].lerp(actual[k],t); ang=math.radians(az); d=v(math.cos(ang),0,math.sin(ang))
        n=v(-d.z,0,d.x);l*=g
        centro=arr+d*l*.52-v(0,.08*g,0)+n*.07*g
        fin=arr+d*l+v(0,.18*g,0)-n*.04*g
        tubo(p,[tuple(arr),tuple(centro),tuple(fin)],[.139*g,.074*g,.013*g],"CortezaPantano",pasos=4,segmentos=7)
        bif=fin+n*rng.uniform(.21,.45)*g-d*.19*g+v(0,.07*g,0)
        tubo(p,[tuple(centro),tuple(centro.lerp(bif,.65)),tuple(bif)],[.058*g,.031*g,.008*g],"CortezaPantano",pasos=3,segmentos=6)
        if i%3!=1:
            apoy=arr.lerp(centro,.39)+v(0,.081*g,0)
            musgo(p,tuple(apoy),(.179*g,.044*g,.12*g),semilla+i*48,fleco=5,largo=.17*g,mat="MusgoPantano")
            musgo(p,tuple(apoy+v(.043,.027,.032)*g),(.078*g,.016*g,.079*g),semilla+i*32,fleco=2,largo=.058*g,mat="LiquenDorado")
        mechon(p,fin,rng.uniform(.49,.74)*g,g,semilla+i*13,visita)
        mechon(p,bif,rng.uniform(.32,.48)*g,g*.90,semilla+i*13+5,visita)
    mechon(p,eje[-1],.70*g,g,semilla+901,visita)
    if forma in [0,1,3]:
        # La raíz clara larga se lee al oeste de la bobina en el islote.
        for i in range(2):
            inicio=eje[1]+v(-.14*g,-.14*g,-.08*g) if forma==3 else eje[1]+v(.12*g,(-.21+.25*i)*g,-.18*g)
            if forma==3:
                ancla=Ancla(816,525)
                mid=ancla.punto(736+11*i,502+7*i,.12)
                fin=ancla.punto(674+19*i,541+12*i,-.05)
            else:
                mid=eje[0]+v(.56,.31,-.24)*g;fin=eje[0]+v(1.40,.02,-.65)*g
            mid.z+=.22*g*i
            fin.z-=.33*g*i
            tube=[inicio,inicio.lerp(mid,.5)+v(0,.05*g,-.10*g),mid,mid.lerp(fin,.44)+v(0,.05*g,-.04*g),fin]
            tubo(p,[tuple(q) for q in tube],[.082*g,.072*g,.058*g,.033*g,0.002*g],"RaizVoz",pasos=4,segmentos=6)
            for j,desvio in [(2,.20),(3,-.16)]:
                punta=tube[j].lerp(fin,.55)+v(.02,-.06,desvio)*g
                tubo(p,[tuple(tube[j]),tuple(tube[j].lerp(punta,.6)+v(0,.033*g,0)),tuple(punta)],
                     [.04*g,.025*g,.002*g],"RaizVoz",pasos=3,segmentos=6)

def bosque():
    for name,alto,forma,seed in [("Cipres_Ribera_Alta",4.70,0,51),("Cipres_Ribera_Bifurcada",4.2,1,87),
                                 ("Cipres_Ribera_Inclinada",3.80,2,134),("Sauce_Del_Islote",1.46,3,81)]:
        p=piece(name)
        if forma==3:
            # El tronco del islote es bajo, con copa y pie anchos; engordar
            # horizontalmente la geometría mantiene el porte observado.
            monte(p,alto,forma,seed,True)
            for vert in p.bm.verts:
                vert.co.x *= 1.22
                vert.co.y *= 1.08
        else: monte(p,alto,forma,seed)

def silueta_distante(nombre, espejo):
    """Ciprés de la segunda ribera. Cada eje, horquilla y caída se dibuja a 1–3 px.

    El primer árbol forma un arco sobre el agua y deja ver el vértice de las raíces.
    El segundo es vertical hasta la horquilla, con ramas altas y copa a la derecha.
    Las barbas llegan al agua entre la segunda y la tercera rama.
    """
    p=piece(nombre); rng=random.Random(385+espejo)
    altura=4.9 if espejo==1 else 5.6
    sig=float(espejo)
    eje=[v(0,-.2,0),v(-.14*sig,.35,.02),v(-.24*sig,1.5,-.05),
         v(-.08*sig,2.55,0),v(.31*sig,altura*.73,.02),v(.18*sig,altura,.06)]
    tubo(p,[tuple(q) for q in eje],[.40,.29,.22,.20,.15,.036],"CortezaPantano",pasos=2,segmentos=7)
    raices=[]
    for k in range(6):
        t=k*math.tau/6
        direction=v(math.cos(t),0,math.sin(t))
        root=eje[0]+direction*rng.uniform(.65,1.1)+v(0,.14,0)
        raices.append((root,eje[1]+direction*.30))
        tubo(p,[tuple(root),tuple(eje[1]+direction*.30),tuple(eje[2]+direction*.10)],
             [.016,.11,.032],"CortezaPantano",pasos=2,segmentos=5)
    costra_de_orilla(p,eje,altura,385+espejo,raices,lejos=True)
    for i in range(7):
        h=.49+(i//2)*.12
        a=(i*2.24+.58)*sig
        origin=eje[2].lerp(eje[-1],(h*altura-eje[2].y)/(altura-eje[2].y))
        direction=v(math.cos(a),0,math.sin(a))
        tip=origin+direction*rng.uniform(1,1.56)+v(0,rng.uniform(.07,.22),0)
        tubo(p,[tuple(origin),tuple(origin.lerp(tip,.48)-v(0,.08,0)),tuple(tip)],
             [.10,.071,.021],"CortezaPantano",pasos=2,segmentos=5)
        for j in range(4):
            tt=a+2.39996*j
            radio=rng.uniform(.28,.43)
            cluster=tip+v(math.cos(tt)*(.49 if j else .06),
                          .26-.09*j+rng.uniform(-.12,.08),math.sin(tt)*.40)
            penacho(p,cluster,tt,radio,140+19*i+j,lejos=True)
            for k in range(2 if j%2==0 else 1):
                inicio=cluster+v(math.cos(tt)*radio*.50+.065*k,0,math.sin(tt)*radio*.52)
                barba_de_agua(p,inicio,rng.uniform(.39,1.18),rng.uniform(.029,.051),rng)

if __name__ == "__main__":
    # En rondas de forma, las exportaciones van a /tmp; una sola fuente versionada
    # y un solo FBX instalable una vez revisadas sus superposiciones.
    refugio()
    taller()
    grua()
    pabellon()
    isla()
    bosque()
    silueta_distante("Cipres_Lejano_A",1)
    silueta_distante("Cipres_Lejano_B",-1)
    termina(collection_name="Ribera y embarcaderos", fondo=(.06,.13,.14))
