"""Coro del Lodo, tres máscaras y laboratorio. Orígenes y rasgos en RASGOS-HITOS.md."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_formas import (MATERIALS, Piece, Vector, bloque, curva, elipsoide, fundir,
                        musgo, piece, ring, termina, trazo, tubo)
from pantano_hitos_acabado import (basa_invernadero, cantil_y_verdines, galeria_occidental, paño_vidrio,
                                    policromia, reflejos_vidrio, relieve_losas, tallas_zocalo)
from pantano_base import MATERIALS as PALETA_REGION

# El previsualizador recibe color lineal. Los tonos son muestras locales de la pintura.
def lineal(hexadecimal):
    rgb = [int(hexadecimal[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(min(1, (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) * 1.62) for c in rgb)


MATERIALS.update({k: lineal(v) for k, v in {
    'PizarraUmbria':'565463', 'PizarraMalva':'81798c', 'PizarraLiquen':'7a794d',
    'LosaCoro':'ac9090', 'SillarCoro':'928998', 'ArgamasaHito':'504b57',
    'PiedraCalida':'bc9a84', 'MaderaHumeda':'605052', 'MaderaPantano':'866b62',
    'MascaraPantano':'ad8f85', 'MascaraTrazo':'4c3940', 'OroPantano':'dbaa65',
    'MetalPantano':'514a53', 'MetalOxido':'91725f', 'PinturaRoja':'8e5360',
    'MusgoPantano':'837e46', 'RaizVoz':'ceb4bd','LuzPantano':'ffcb71',
    'MascaraEsquisto':'73657d','MascaraOcre':'c09778','CristalPincelada':'a2becd',
    'VidrioPantano':'91a7b4','PiedraPantano':'827e8e', 'PiedraMusgo':'83816b',
}.items()})
TAU = 2 * math.pi
rng = random.Random(216)


def perfil_viga(p, inicio, fin, ancho, fondo, material):
    """Perfil rectangular orientado longitudinalmente, tanto para faldones como entramado."""
    a, b = Vector(inicio), Vector(fin)
    v = (b - a).normalized()
    normal = Vector((0, 0, 1)) if abs(v.z) < .85 else Vector((0, 1, 0))
    lado = v.cross(normal).normalized() * (ancho / 2)
    alto = v.cross(lado).normalized() * (fondo / 2)
    p.hull([tuple(q + i * lado + j * alto) for q in (a, b) for i in (-1, 1) for j in (-1, 1)], material)


def placas(p, cx, cz, radio_in, radio_out, inicio, fin, alto, espesor, material):
    """Losa en sector, con junta radial y borde superior que recoge la luz."""
    puntos = []
    for ang in (inicio, (inicio + fin) / 2, fin):
        for r in (max(.005, radio_in), radio_out):
            for y in (alto - espesor, alto):
                puntos.append((cx + r * math.cos(ang), y, cz + r * math.sin(ang)))
    p.hull(puntos, material)


def arco(p, x, base, z, radio, grosor, fondo, material, dovelas=9, caidas=()):
    """Dintel semicircular con clave adelantada y juntas afiladas hacia su centro."""
    for i in range(dovelas):
        if i in caidas:
            continue
        a = math.pi * (i + .018) / dovelas
        b = math.pi * (i + .982) / dovelas
        clave = i == dovelas // 2
        frente = z - fondo / 2 - (.018 if clave else 0)
        interior = radio - (.012 if clave else 0)
        exterior = radio + grosor + (.025 if clave else 0)
        pts = []
        for angle in (a, b):
            for r in (interior, exterior):
                for zz in (frente, z + fondo / 2):
                    pts.append((x + r * math.cos(angle), base + r * math.sin(angle), zz))
        p.hull(pts, material if i % 4 else 'PiedraPantano')


def estandarte(p, x, y, z, ancho, largo):
    tubo(p, [(x - ancho * .67, y, z), (x + ancho * .67, y + .01, z)], [.032], 'MetalOxido', 1)
    nx, ny = 12, 5
    verts, caras = [], []
    def relieve(t, v):
        return z - .035 - .025 * math.sin(t * 13 + v * 1.2) - .033 * math.sin(v * math.pi)
    for j in range(ny + 1):
        v = j / ny
        for i in range(nx + 1):
            t = i / nx
            remate = (.13 * ((i * 7) % 5) / 5 + .06 * math.sin(i * 3)) * (v ** 7)
            verts.append((x + (t - .5) * ancho, y - v * largo + remate, relieve(t, v)))
            if i and j:
                k = j * (nx + 1) + i
                caras.append((k, k - 1, k - nx - 2, k - nx - 1))
    p.mesh(verts, caras, 'PinturaRoja', double=True, recalc=False)
    for rama in [[(.5,.74),(.50,.52),(.51,.31)],[(.5,.55),(.34,.43),(.30,.35)],
                 [(.51,.47),(.65,.35),(.69,.29)],[(.48,.60),(.40,.55),(.35,.53)],
                 [(.51,.51),(.63,.47),(.70,.39)],[(.50,.40),(.43,.30),(.44,.23)]]:
        pts = [(x + (u - .5) * ancho, y - v * largo, relieve(u,v) - .008) for u,v in rama]
        tubo(p, pts, [.012,.008,.003], 'OroPantano', 2, 5)


def bobina(p, x, y, z, alto):
    """Inductor con aislador y anillos decrecientes sobre plinto biselado."""
    p.push(x, y, z, scale=alto)
    bloque(p,(0,.075,0),(.41,.15,.41),'SillarCoro',.035)
    bloque(p,(0,.18,0),(.34,.14,.34),'PiedraPantano',.025)
    p.lathe([(.17,.24),(.16,.30),(.065,.34),(.072,.80),(.043,.91)],'MetalPantano',segments=10)
    for h,r in ((.37,.183),(.49,.15),(.61,.17),(.74,.105)):
        p.lathe([(r * .65,h - .016),(r,h),(r * .95,h + .026),(r * .65,h + .035)],'OroPantano',segments=18)
    elipsoide(p,(0,.93,0),(.089,.089,.089),'OroPantano',subdiv=2)
    p.pop()


def farol(p, x, y, z, tam=1):
    p.push(x,y,z,scale=tam)
    perfil_viga(p,(0,.24,.12),(0,.24,-.04),.032,.031,'MetalPantano')
    p.lathe([(.025,.22),(.115,.16),(.09,.14)],'MetalPantano',segments=4,phase=math.pi/4,smooth=False)
    p.frustum((0,-.015,0),(0,1,0),.075,.10,.165,4,'LuzPantano',phase=math.pi/4)
    p.lathe([(.045,-.052),(.079,-.015)],'MetalPantano',segments=4,phase=math.pi/4,smooth=False)
    for i in range(4):
        a = (i + .5) * math.pi / 2
        tubo(p,[(.078*math.cos(a),-.018,.078*math.sin(a)),(.10*math.cos(a),.146,.10*math.sin(a))],
             [.009,.010],'MetalPantano',1,5)
    p.pop()


def red_raices(p, origen, extremo, semilla, radio):
    """Raíz clara con codos, bifurcación anterior y raicillas que abrazan la piedra."""
    local = random.Random(semilla)
    a,b = Vector(origen),Vector(extremo)
    v = b - a
    lateral = Vector((-v.z,0,v.x)).normalized()
    eje=[]
    for i in range(6):
        t=i/5
        q=a.lerp(b,t)
        q += lateral * (.13 * math.sin(t * 2 * math.pi + semilla) * math.sin(t * math.pi))
        q.y += local.uniform(-.06,.08) * math.sin(t * math.pi)
        eje.append(tuple(q))
    tubo(p,eje,[radio,radio * .85,radio*.56,radio*.38,radio*.2,.008],'RaizVoz',4,8)
    for i in (2,3):
        q=Vector(eje[i])
        dest=b + lateral * local.uniform(-.42,.42)
        dest.y-=local.uniform(.025,.09)
        tubo(p,[tuple(q),tuple(q.lerp(dest,.40) - lateral*.10),tuple(dest)], [radio * .41,radio*.21,.006],'RaizVoz',4,6)


def mundo(px,py,h):
    d = 4461 * (13.81 - h) / (py + 877)
    return Vector((-.32 + (px - 768)*d/4461, h, -44.12 + d))


def coro():
    p=piece('Coro_Ruina')
    origen=mundo(600,169,.48)
    def rel(x,y,h):
        return mundo(x,y,h)-origen
    # Juntas de una iglesia circular semihundida; el mortero queda entre las losas.
    p.lathe([(2.94,-.54),(3.15,-.27),(3.18,-.068)],'ArgamasaHito',segments=58,smooth=False)
    for fila,(ra,rb,n) in enumerate(((.06,.89,12),(.94,1.44,18),(1.45,2.05,23),(2.06,2.58,28),(2.59,3.02,34),(3.025,3.22,40))):
        for i in range(n):
            a=TAU*(i + (fila%2)*.5)/n
            material=rng.choices(('LosaCoro','SillarCoro','PiedraPantano'),weights=(13,4,2))[0]
            placas(p,0,0,ra,rb,a+.0035,a+TAU/n-.0035,rng.uniform(-.016,.004),.074,material)
    # El sol del mosaico está incrustado en dos surcos oscuros de piedra desgastada.
    for rad, ancho in ((.909,.074),(.271,.053)):
        ring(p,(0,.010,0),'y',rad,ancho,.010,48,'MascaraTrazo')
    # Las ocho puntas y sus cabezas de bronce se leen juntas en medio de las losas.
    for rad,w in ((.90,.04),(.25,.025),(.12,.018)):
        ring(p,(0,.013,0),'y',rad,w,.009,36,'OroPantano')
    for i in range(8):
        a=TAU*i/8
        p.push(yaw=-math.degrees(a))
        p.hull([(.17,.012,-.039),(.52,.012,-.056),(.87,.012,-.018),
                (.87,.012,.018),(.52,.012,.056),(.17,.012,.039),(.48,.024,0)],'OroPantano')
        elipsoide(p,(.81,.031,0),(.037,.017,.037),'MetalOxido',subdiv=1)
        p.pop()
    # Bajada y anillo con sillares ausentes para las dos pasarelas.
    for i in range(49):
        a=TAU*i/49
        if (4.14<a<4.42) or (4.79<a<5.04):
            continue
        placas(p,0,0,3.025,3.25,a+.006,a+TAU/49-.006,rng.uniform(.07,.14),.27,'SillarCoro')
        if i%3==1 and a<math.pi + .45:
            placas(p,0,0,3.035,3.23,a+.012,a+TAU/49-.018,.28,.15,'PiedraPantano')
        if i%5==1:
            musgo(p,(3.14*math.cos(a),.14,3.14*math.sin(a)),(.11,.026,.10),i+300,3,.12,'MusgoPantano')
    cantil_y_verdines(p,placas)
    relieve_losas(p)
    # La posición de cada hueco proviene de su base en píxeles, no del radio de un círculo ideal.
    for x,y,ancho,h,giro,rotos in [(348,162,.66,.65,-39,(2,3)),(466,134,.79,1.08,-23,()),
                                     (545,135,.66,.50,-15,()),(666,136,.66,.55,14,()),
                                     (707,135,.63,1.05,18,(0,)),(833,163,.70,.65,39,(3,))]:
        pos=rel(x,y,.51)
        p.push(pos.x,.0,pos.z,yaw=giro)
        for lado in (-1,1):
            xx=lado*(ancho/2+.065)
            bloque(p,(xx,.07,0),(.22,.14,.25),'PiedraPantano',.02,.009,17+x)
            filas=max(2,round(h/.21))
            for j in range(filas):
                bloque(p,(xx,(j+.5)*h/filas+.12,0),(.165,h/filas-.012,.216),'SillarCoro',.012,.007,j+x)
            bloque(p,(xx,h+.12,0),(.237,.095,.267),'PiedraMusgo',.016)
            musgo(p,(xx,h+.178,-.015),(.095,.024,.103),x*3+lado,3,.09,'MusgoPantano')
        if x in (348,466,833):
            # Lintel plano con su hilada rota: los vanos del extremo no son de medio punto.
            for j in (-1,0,1):
                alto_sillar=.174 if j==0 else .16
                bloque(p,(j*ancho*.35,h+.21+(.025 if j==1 else 0),0),
                       (ancho*.35-.005,alto_sillar,.245),'SillarCoro',.019,.009,x+j)
                if j!=0 or x!=833:
                    musgo(p,(j*ancho*.35,h+.30,-.024),(.115,.023,.106),
                          430+x*3+j,4,.13,'MusgoPantano')
        else:
            arco(p,0,h+.12,0,ancho/2,.13,.19,'SillarCoro',9,rotos)
        if x in (348,466,833):
            estandarte(p,0,h+.22,-.135,ancho*.59,h*.76)
        for s in (-1,1):
            for j in range(2):
                red_raices(p,(s*(ancho*.5+.055),.61+j*.11,0),
                           (s*(ancho*.6+.37+j*.14),.024,-.35-j*.19),x+s*17+j,.062)
        p.pop()
    # Dos arcos enlazan el altar de las máscaras y dan profundidad a sus siluetas.
    for xi,yy,r in ((548,135,.53),(665,133,.53)):
        q=rel(xi,yy,.50)
        for s in (-1,1):
            for j in range(5):
                bloque(p,(q.x+s*(r+.058),(j+.5)*.133,q.z+.29),(.137,.129,.165),
                       'PiedraPantano' if j%2 else 'SillarCoro',.012,.003,j+xi)
        arco(p,q.x,.67,q.z+.29,r,.113,.176,'SillarCoro',11,(2,) if xi>600 else ())
        for j in range(6):
            a=math.pi*(.11+j*.14)
            rr=r+.11
            musgo(p,(q.x+rr*math.cos(a),.67+rr*math.sin(a),q.z+.28),(.066,.030,.082),
                  xi+j,4,.075,'MusgoPantano')
    # Bloques basculados entre las juntas, con cascotes y franjas de liquen.
    for j in range(28):
        a=.25+j*2.67/28
        rr=2.76+rng.uniform(-.09,.11)
        x,z=math.cos(a)*rr,math.sin(a)*rr
        bloque(p,(x,.092,z),(rng.uniform(.11,.24),rng.uniform(.08,.19),rng.uniform(.10,.20)),
              rng.choice(('PiedraMusgo','SillarCoro','PiedraPantano')),.019,.013,29+j,rng.uniform(-40,40))
        if j%3==0:
            musgo(p,(x,.15,z),(.060,.028,.075),j+480,2,.05,'MusgoPantano')
    for xx,yy in ((398,160),(783,158)):
        pos=rel(xx,yy,.51)
        bobina(p,pos.x,0,pos.z,.91)
    for celda in ((602,100,1),(552,118,.79),(657,117,.80)):
        pie=mundo(*celda)-origen
        for i in (-1,0,1):
            red_raices(p,tuple(pie), (pie.x+i*.33,.015,pie.z-.25-abs(i)*.09),int(celda[0])+i,.07)
    # Cuatro huellas descendentes al sur. El constructor coloca la rampa desde estos puntos.
    for x,y,yaw in ((635,210,-10),(486,214,18)):
        pos=rel(x,y,.48)
        p.push(pos.x,0,pos.z,yaw=yaw)
        for j in range(5):
            for lado in (-1,1):
                bloque(p,(lado*.216,-.039-j*.088,-j*.156),(.426,.14,.18),'LosaCoro',.014,.004,j+1)
        p.pop()


def mascara(nombre,h,w,inclinacion,caracter):
    """Máscara votiva tallada: perfil del rostro y anatomía distintos en cada talla."""
    p=piece(nombre)
    barro=Piece('_escultura')
    # Anillos a mano. El mentón estrecho se desplaza al lado opuesto a la frente.
    perfil=[(.00,.079,.086),(.076,.36,.29),(.26,.67,.47),(.42,.78,.53),
            (.58,.90,.54),(.73,1.00,.55),(.88,.92,.47),(.965,.59,.34),(1.00,.16,.13)]
    perfil=[(t,an*(1+(caracter*.07 if t<.5 else -caracter*.03)),prof) for t,an,prof in perfil]
    def eje(t):
        return inclinacion * (t-.12) + caracter * .009 * math.sin(math.pi*t)
    vs=[];caras=[]; lados=22
    for t,an,prof in perfil:
        for j in range(lados):
            a=j * TAU/lados
            vs.append((eje(t)+w*an*math.cos(a),h*t,.018+w*prof*math.sin(a)))
    for k in range(len(perfil)-1):
        for j in range(lados):
            j2=(j+1)%lados
            caras.append((k*lados+j,k*lados+j2,(k+1)*lados+j2,(k+1)*lados+j))
    caras.extend([tuple(reversed(range(lados))),tuple(range(len(vs)-lados,len(vs)))])
    barro.mesh(vs,caras,'MascaraPantano')
    def xy(u,t):
        return eje(t)+u*w,t*h
    def frente(u,t):
        x,y=xy(u,t)
        return x,y,-.32*w*math.sqrt(max(.08,1-u*u))
    for s in (-1,1):
        q=frente(.50*s,.45)
        elipsoide(barro,(q[0],q[1],q[2]+w*.06),(w*.305,h*.133,w*.08),'MascaraPantano',subdiv=2)
        t=.58 + caracter*s*.023
        x,y=xy(.48*s,t)
        elipsoide(barro,(x,y,-w*.43),(w*.32,h*.066,w*.132),'MascaraPantano',subdiv=2)
        ceja=[]
        for u,v in ((.11,.62),(.32,.69),(.62,.70),(.82,.65)):
            x,y=xy(s*u,v+caracter*.015*s)
            ceja.append((x,y,-w*(.55-.16*u)))
        tubo(barro,ceja,[w*.06,w*.10,w*.095,w*.025],'MascaraPantano',3,7)
    x0,y0=xy(0,.69)
    xn,yn=xy(caracter*.055,.34)
    tubo(barro,[(x0,y0,-w*.43),(x0,.54*h,-w*.55),(xn,.39*h,-w*.72),(xn,yn,-w*.75)],
         [w*.055,w*.088,w*.114,w*.12],'MascaraPantano',4,9)
    for s in (-1,1):
        elipsoide(barro,(xn+s*w*.104,yn+.005,-w*.59),(w*.115,h*.037,w*.14),'MascaraPantano',subdiv=2)
    x,y=xy(0,.196)
    elipsoide(barro,(x,y,-w*.34),(w*.269,h*.040,w*.12),'MascaraPantano',subdiv=2)
    x,y=xy(0,.143)
    elipsoide(barro,(x,y,-w*.267),(w*.229,h*.036,w*.12),'MascaraPantano',subdiv=2)
    surf=fundir(p,barro,'MascaraPantano',voxel=.009, suavizado=2,triangulos=2800)
    policromia(p,surf,xy,caracter)
    def dibujar(puntos,r,mat):
        trazo(p,surf,[xy(u,t) for u,t in puntos],r,mat,pasos=5)
    for s in (-1,1):
        desplazamiento=caracter*.018*s
        dibujar([(s*.16,.566+desplazamiento),(s*.39,.538+desplazamiento),(s*.59,.551+desplazamiento),
                 (s*.77,.596+desplazamiento)],.012,'MascaraTrazo')
        dibujar([(s*.14,.61),(s*.36,.675),(s*.59,.69),(s*.71,.68)],.009,'OroPantano')
        dibujar([(s*.58,.43),(s*.67,.37),(s*.55,.23)],.006,'OroPantano')
        dibujar([(s*.06,.351),(s*.12,.344),(s*.17,.355)],.006,'MascaraTrazo')
    dibujar([(-.245,.194),(-.11,.205),(0,.197),(.13,.201),(.24,.18+caracter*.012)],.012,'MascaraTrazo')
    motivos={
       0:[[(0,.63),(.0,.78),(-.025,.94),(0,.995)],[(0,.72),(-.22,.82),(-.39,.95)],
          [(.015,.83),(.26,.915),(.35,.972)],[(0,.715),(.32,.795),(.53,.915)]],
       -1:[[(-.03,.65),(-.15,.755),(-.48,.84),(-.67,.915)],[(-.12,.74),(.08,.84),(.35,.94)],
           [(.08,.84),(.0,.94),(.04,.984)]],
       1:[[(.01,.65),(.10,.76),(.41,.84),(.58,.93)],[(.07,.735),(-.15,.80),(-.33,.86),(-.44,.94)],
          [(.32,.83),(.21,.93),(.22,.975)]]}
    for linea in motivos[caracter]:
        dibujar(linea,.013 if caracter==0 else .009,'OroPantano')


def tejado(p, x, z, ancho, largo, alero, cumbrera, semilla):
    """Dos vertientes de pizarra; cada hilada solapa la siguiente y enseña el canto de las lajas."""
    local=random.Random(semilla)
    alero_x=ancho/2
    for s in (-1,1):
        p.hull([(x+s*u, h + grosor, z+v)
                for u,h in ((0,cumbrera),(alero_x,alero)) for v in (0,largo) for grosor in (-.065,0)],
               'ArgamasaHito')
        for j in range(max(4,round(alero_x/.18))):
            filas=max(4,round(alero_x/.18))
            u0=j/filas; u1=min(1,(j+1.25)/filas)
            filas_z=max(4,round(largo/.25))
            puntos=[0] + [largo*(i+(j%2)*.5)/filas_z for i in range(1-(j%2),filas_z)
                           if .04 < largo*(i+(j%2)*.5)/filas_z < largo-.035] + [largo]
            for ini,fin in zip(puntos,puntos[1:]):
                mov=local.uniform(-.016,.011)
                tmax=min(1.02,u1+mov)
                rec=.025 if local.random()<.48 else .012
                pts=[]
                for u,v in ((u0,ini+.004),(u0,fin-.004),(tmax-rec,fin-.003),
                            (tmax,fin-.018),(tmax,ini+.015),(tmax-.009,ini+.003)):
                    y=cumbrera+(alero-cumbrera)*u + .028 + .03*(u-u0)*filas
                    pts.extend([(x+s*alero_x*u,y,z+v),(x+s*alero_x*u,y-.031,z+v)])
                color=local.choices(['PizarraMalva','PizarraUmbria','PizarraLiquen'],[5,5,1])[0]
                p.hull(pts,color)
                if (color=='PizarraLiquen' and local.random()<.47):
                    u=tmax-.06
                    musgo(p,(x+s*alero_x*u,cumbrera+(alero-cumbrera)*u+.065,z+(ini+fin)/2),
                          (.055,.012,.063),local.randrange(5000),2,.035,'MusgoPantano')
        for v in (-.012,largo+.012):
            perfil_viga(p,(x, cumbrera-.018,z+v),(x+s*alero_x,alero-.018,z+v),.08,.065,'MaderaHumeda')
    for j in range(max(2,round(largo/.25))):
        n=max(2,round(largo/.25))
        bloque(p,(x,cumbrera+.030,z+(j+.5)*largo/n),(.10,.085,largo/n+.005),'PizarraUmbria',.021,.004,j)


def puerta(p):
    ancho=.49
    z=-.023; alto_recto=.62
    # Cada tablilla termina en el intradós circular.
    for i in range(8):
        li=-ancho/2+i*ancho/8+.004; ld=-ancho/2+(i+1)*ancho/8-.004
        puntos=[(li,0),(ld,0),(ld,alto_recto+math.sqrt(max(0,(ancho/2)**2-ld*ld))),
                (li,alto_recto+math.sqrt(max(0,(ancho/2)**2-li*li)))]
        p.hull([(u,h,z+dz) for u,h in puntos for dz in (-.031,0)],'MaderaPantano' if i%3 else 'MaderaHumeda')
    for s in (-1,1):
        for j in range(4):
            bloque(p,(s*(ancho/2+.054),(j+.5)*alto_recto/4,z),(.106,alto_recto/4-.006,.15),'SillarCoro',.009)
        for h in (.22,.56):
            bloque(p,(s*.15,h,z-.044),(.13,.022,.023),'MetalPantano',.004)
    arco(p,0,alto_recto,z,ancho/2,.102,.155,'SillarCoro')
    ring(p,(.064,.37,z-.064),'z',.045,.012,.010,14,'OroPantano')
    elipsoide(p,(.064,.413,z-.052),(.022,.023,.02),'MetalOxido',subdiv=1)


def roseton(p, x,y,z, r):
    p.frustum((x,y,z+.012),(0,0,-1),r*.96,r*.96,.03,24,'LuzPantano')
    ring(p,(x,y,z-.021),'z',r,.030,.024,28,'MaderaHumeda')
    for s in (-1,1):
        tubo(p,[(x+s*r*.29,y-r*.86,z-.032),(x+s*r*.29,y+r*.86,z-.032)],[.010],'MaderaHumeda',1,5)
    for v in (-.38,.32):
        tubo(p,[(x-r*.90,y+v*r,z-.032),(x+r*.90,y+v*r,z-.032)],[.011],'MaderaHumeda',1,5)


def mamposteria_lab(p):
    medio=.92; alto=1.25; fondo=2.37
    p.box(-medio,medio,-.16,alto,-.006,fondo,'ArgamasaHito')
    # Fachada con las juntas partidas. Se deja el aparejo oculto del hueco sin levantar.
    for fila in range(8):
        h=alto/8
        for i in range(-1,8):
            izquierda=max(-medio,-medio+(i+(.5 if fila%2 else 0))*.252)
            derecha=min(medio,-medio+(i+1+(.5 if fila%2 else 0))*.252)
            xx=(izquierda+derecha)/2
            if derecha-izquierda < .030 or (abs(xx)<.235 and fila<5):
                continue
            color=rng.choices(('PiedraCalida','PiedraPantano','SillarCoro'),(6,2,2))[0]
            bloque(p,(xx,(fila+.5)*h,-.012),(derecha-izquierda-.008,h-.005,.038),color,.009,.004,fila*20+i)
        for lado in (-1,1):
            for j in range(11):
                zi=max(0,(j-.5*(fila%2))*.255);zf=min(fondo,(j+1-.5*(fila%2))*.255)
                if zf-zi<.035:
                    continue
                bloque(p,(lado*medio,(fila+.5)*h,(zi+zf)/2),(.045,h-.006,zf-zi-.007),
                      rng.choice(('PiedraCalida','SillarCoro','PiedraPantano')),.009,.003,j+23*fila)
    # Hastial triangular enfoscado y vigas vistas, extendido también al testero posterior.
    for zz in (0,fondo):
        p.hull([(u,v,zz+dz) for u,v in [(-medio,alto),(medio,alto),(0,2.12)] for dz in (0,.030)],'PiedraCalida')
    for x in (-.91,-.68,.68,.91):
        h=alto+.82*(1-abs(x)/medio)
        perfil_viga(p,(x,.01,-.042),(x,h,-.042),.052,.045,'MaderaHumeda')
    for h in (1.19,1.27):
        perfil_viga(p,(-.94,h,-.06),(.94,h,-.06),.054,.057,'MaderaHumeda')
    for s in (-1,1):
        perfil_viga(p,(s*.91,1.24,-.055),(0,2.13,-.055),.062,.054,'MaderaHumeda')
        perfil_viga(p,(s*.63,1.26,-.049),(s*.29,1.60,-.049),.033,.046,'MaderaHumeda')
    puerta(p)
    roseton(p,0,1.56,-.067,.19)
    for lado in (-1,1):
        farol(p,lado*.47,.47,-.11,.90)
        for k in range(5):
            i=k+(.3 if lado==-1 else 0)
            x=lado*(.77+i*.006);y=.32+.17*i
            tubo(p,[(x-.035,y-.14,-.045),(x+.025,y-.05,-.057),(x,y+.16,-.043)],[.008,.012,.004],
                 'MusgoPantano',2,5)
    # Aristas del umbral y huellas partidas; sus caras arrancan por debajo del umbral.
    for j in range(6):
        for k in range(3):
            bloque(p,((k-1)*.245,-.040-.068*j,-.082-.125*j),(.244,.089,.146),
                   'SillarCoro' if (j+k)%4 else 'PiedraCalida',.010,.003,j*3+k)
        for s in (-1,1):
            bloque(p,(s*.422,.004-.068*j,-.085-.125*j),(.083,.16,.147),'PiedraPantano',.012)
    tejado(p,0,-.115,2.07,fondo+.33,1.24,2.16,32)
    # En el hastial pintado se ven paños de cantería detrás de los pies derechos.
    for j in range(5):
        y=1.30+j*.137
        limite=(2.10-y)/.92
        for i in range(-5,6):
            x=(i+(j%2)*.5)*.19
            if abs(x)>.82 or abs(x)+.075>limite:
                continue
            if x*x+(y-1.56)**2<.21**2:
                continue
            bloque(p,(x,y,-.023),(.179,.123,.036),
                   rng.choice(('PiedraCalida','PiedraCalida','SillarCoro')),.007,.003,j*11+i)
    # Retales de liquen agrupados sobre las hiladas húmedas. La silueta de la cubierta sigue visible.
    for lado,entrada,fila,largo in ((1,.18,.19,7),(1,1.55,.42,9),(1,.44,.78,6),(-1,.54,.71,8)):
        for j in range(largo):
            u=min(.99,max(.03,fila + .08*math.sin(j*.68) + rng.uniform(-.055,.055)))
            zz=entrada+j*.055
            yy=2.16+(1.24-2.16)*u
            musgo(p,(lado*1.035*u,yy+.057,zz),(.042,.012,.064),43*j+largo,2,.028,'MusgoPantano')

    # Buhardilla de ventanas pareadas, hacia el lado este de la cubierta.
    p.push(.67,1.49,1.13,yaw=-90)
    p.box(-.26,.26,-.12,.29,-.022,.44,'MaderaHumeda')
    for xx in (-.13,.13):
        bloque(p,(xx,.16,-.031),(.156,.216,.027),'LuzPantano',.021)
        perfil_viga(p,(xx,.055,-.057),(xx,.264,-.057),.015,.013,'MetalPantano')
        perfil_viga(p,(xx-.079,.152,-.057),(xx+.079,.152,-.057),.014,.013,'MetalPantano')
    tejado(p,0,-.075,.65,.56,.28,.49,83)
    p.pop()
    # Chimenea biselada con boca hueca y una campana de losa sobreelevada.
    for x,z,h in ((-.48,1.46,2.41),(.15,2.04,2.28)):
        for j in range(5):
            bloque(p,(x,1.58+(j+.5)*(h-1.58)/5,z),(.22,(h-1.58)/5-.007,.24),'SillarCoro',.012,.003,j)
        bloque(p,(x,h,z),(.33,.074,.32),'PiedraPantano',.013)
        for dx in (-.084,.084):
            bloque(p,(x+dx,h+.075,z),(.052,.11,.14),'ArgamasaHito',.005)
        bloque(p,(x,h+.14,z),(.26,.042,.24),'PizarraUmbria',.009)
    # Cobertizo occidental. El paño heráldico se ve contra la piedra clara.
    p.push(-1.57,-.012,.38)
    p.box(-.47,.47,-.09,.93,0,1.49,'PiedraCalida')
    for x in (-.43,0,.43):
        perfil_viga(p,(x,0,-.035),(x,.96,-.035),.063,.061,'MaderaHumeda')
    for h in (.04,.71,.93):
        perfil_viga(p,(-.47,h,-.03),(.47,h,-.03),.066,.055,'MaderaHumeda')
    for x in (-.22,.22):
        bloque(p,(x,.43,-.039),(.19,.36,.03),'LuzPantano',.018)
        perfil_viga(p,(x,.24,-.06),(x,.62,-.06),.018,.017,'MetalPantano')
        perfil_viga(p,(x-.09,.44,-.06),(x+.09,.44,-.06),.016,.017,'MetalPantano')
    tejado(p,0,-.12,1.13,1.71,.96,1.36,75)
    estandarte(p,.17,1.53,-.63,.49,.97)
    p.pop()
    for j in range(3):
        red_raices(p,(-1.24+j*.065,.39,.30),(-1.56-.27*j,-.42,-.49+.13*j),18+j,.056)


def anexo(p, vidrio):
    centro=1.88;radio=.92;alto_pared=.87;alto_techo=.62
    frente=-.16;fin=2.54
    # El lado frontal es un testero redondo de tres pisos de cristal. A la derecha se ve el costado.
    def punto(a,z):
        return (centro+radio*math.cos(a),alto_pared+alto_techo*math.sin(a),z)
    def lam(q):
        paño_vidrio(vidrio,q)
    for i in range(7):
        z=frente+(fin-frente)*i/6
        costilla=[punto(math.pi*k/18,z) for k in range(19)]
        p.sweep(costilla,[.027]*len(costilla),'MetalOxido',segments=7)
        for x in (centro-radio,centro+radio):
            perfil_viga(p,(x,-.055,z),(x,alto_pared,z),.052,.050,'MetalPantano')
            bloque(p,(x,.02,z),(.085,.18,.095),'SillarCoro',.012)
        if i==6:
            continue
        z1=z+.025;z2=z+(fin-frente)/6-.025
        for j in range(10):
            a=math.pi*(j+.027)/10;b=math.pi*(j+.973)/10
            lam([punto(a,z1),punto(b,z1),punto(b,z2),punto(a,z2)])
        for x in (centro-radio,centro+radio):
            for k in range(2):
                yl=.09+k*.39
                lam([(x,yl,z1),(x,yl+.365,z1),(x,yl+.365,z2),(x,yl,z2)])
    for j in range(7):
        a=j*math.pi/6
        tubo(p,[punto(a,frente-.015),punto(a,fin+.018)],[.014],'MetalOxido',1,6)
    for x in (centro-radio,centro+radio):
        for y in (.055,.46,.87):
            perfil_viga(p,(x,y,frente),(x,y,fin),.043,.04,'MetalPantano')
        bloque(p,(x,-.08,(frente+fin)/2),(.092,.19,fin-frente),'SillarCoro',.018)
    for z in (frente,fin):
        for i in range(8):
            xa=centro-radio+2*radio*i/8+.009
            xb=centro-radio+2*radio*(i+1)/8-.009
            def techo(x):
                return alto_pared + alto_techo*math.sqrt(max(0,1-((x-centro)/radio)**2))
            lam([(xa,.09,z),(xb,.09,z),(xb,techo(xb)-.024,z),(xa,techo(xa)-.024,z)])
            if i:
                perfil_viga(p,(xa-.008,.08,z),(xa-.008,techo(xa)-.018,z),.019,.026,'MetalOxido')
        for h in (.10,.47,.87,1.15,1.34):
            w=radio if h<=alto_pared else radio*math.sqrt(max(0,1-((h-alto_pared)/alto_techo)**2))
            perfil_viga(p,(centro-w,h,z),(centro+w,h,z),.028,.03,'MetalOxido')
    # Banco, equipo y estanterías visibles a través del vidrio del invernadero.
    for z in (.64,1.53,2.12):
        bloque(p,(centro+.22,.37,z),(.98,.055,.30),'MaderaPantano',.012)
        for x in (centro-.19,centro+.62):
            bloque(p,(x,.15,z),(.055,.37,.065),'MaderaHumeda',.004)
        for j in range(5):
            x=centro-.14+.16*j
            p.lathe([(.035,0),(.041,.056),(.022,.089),(.013,.104)],
                    'MetalOxido' if j%3 else 'OroPantano',center=(x,.40,z),segments=8)
    basa_invernadero(p,centro,radio,frente,fin)
    reflejos_vidrio(vidrio,centro,radio,alto_pared,alto_techo,frente,fin)
    bobina(p,centro-.13,-.015,-.11,1.12)
    # Torre cerámica escalonada: emerge de la bóveda en el tercio trasero.
    x=centro-.13; z=1.47
    for h,rad in [(1.44,.125),(1.60,.162),(1.76,.141)]:
        bloque(p,(x,h,z),(rad*2,.18,rad*2),'SillarCoro',.019)
    bobina(p,x,1.83,z,.98)
    tallas_zocalo(p,centro,radio,frente,fin)


def construir():
    coro()
    mascara('Talla_Madre',1.035,.317,.004,0)
    mascara('Talla_Escucha',.654,.242,-.219,-1)
    mascara('Talla_Eco',.68,.241,.188,1)
    lab=piece('Laboratorio_Humedal')
    vidrio=piece('Laboratorio_Cristales')
    mamposteria_lab(lab)
    galeria_occidental(lab,perfil_viga)
    anexo(lab,vidrio)
    termina('Pantano · Coro y laboratorio',fondo=(.10,.17,.19))


if __name__=='__main__':
    construir()
