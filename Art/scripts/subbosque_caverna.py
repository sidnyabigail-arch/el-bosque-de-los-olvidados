"""C11. Piezas naturales sueltas y farol del Subbosque. Coordenadas Unity en metros.

Blender -b -P Art/scripts/subbosque_caverna.py -- /ruta/caverna.blend /ruta/Subbosque_Caverna.fbx
La guía de las hebras anchas se dibujó encima de los tres recortes de la pintura y se
proyecta contra la pared, permitiendo que la veta gire de verdad alrededor de la madera.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_formas import MATERIALS, U, Vector, bpy, bmesh, pieces, bloque, curva, elipsoide, piece, remuestra, termina, tubo

PALETA = {
    "PizarraVioleta": (73,59,96), "PizarraHendida": (48,40,67), "PizarraLuz": (97,80,124),
    "LiquenOlivina": (102,108,86), "RaizPerla": (176,162,192), "RaizMalva": (141,126,162),
    "VetaRaiz": (111,101,139), "RaizArista": (204,191,209), "SetaVioleta": (174,136,232),
    "SetaLamela": (205,178,243), "SetaLuminosa": (234,215,255), "AguaUmbria": (47,74,129),
    "AguaCobalto": (67,109,169), "AguaCresta": (117,178,227), "EspumaCascada": (193,223,246),
    "PiedraFarol": (132,111,137), "SombraFarol": (96,83,107), "MolduraFarol": (162,141,157),
    "BronceFarol": (96,66,66), "LatonFarol": (183,134,81), "VidrioFarol": (255,190,93),
    "LlamaFarol": (255,230,164),
}

def lineal(val):
    c = val / 255
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4

MATERIALS.update({name: tuple(lineal(c) for c in rgb) for name, rgb in PALETA.items()})

def tallar(p, anillos, material, caras, liso=False):
    """Une los anillos y asigna la piedra, corteza o esmalte de cada faceta."""
    n = len(anillos[0])
    vertices = [v for aro in anillos for v in aro]
    faces = []
    tones = []
    for k in range(len(anillos)-1):
        for i in range(n):
            j = (i+1) % n
            faces.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i))
            tones.append(caras(k,i))
    faces.extend((tuple(reversed(range(n))), tuple(range((len(anillos)-1)*n,len(anillos)*n))))
    tones.extend((material,material))
    for f, color in zip(p.mesh(vertices,faces,material,smooth=liso),tones):
        f.material_index=p.slot(color)

def pizarra(p, x, y, z, ancho, alto, fondo, seed):
    """Prisma de esquisto de seis a nueve planos, quebrado con una inclinación común."""
    rng = random.Random(seed)
    n = rng.randint(7,9)
    a0 = rng.random()*.4
    huella = []
    for j in range(n):
        a=a0+2*math.pi*j/n
        huella.append((math.copysign(abs(math.cos(a))**.67, math.cos(a))*rng.uniform(.85,1.08),
                       math.copysign(abs(math.sin(a))**.72, math.sin(a))*rng.uniform(.88,1.12)))
    rings=[]
    top=[rng.uniform(-.08,.08) for i in range(n)]
    for h,r,offset in ((0,.73,-.19),(.19,.99,-.10),(.70,1.0,.06),(.91,.86,.15),(1,.62,.19)):
        rings.append([(x+(px*r*.5+offset)*ancho, y+(h+top[i]*min(h*2,1))*alto,
                       z+(pz*r*.5+.075*h)*fondo) for i,(px,pz) in enumerate(huella)])
    palette = ["PizarraHendida" if rng.random()<.29 else "PizarraVioleta" for _ in range(n)]
    tallar(p,rings,"PizarraVioleta",lambda k,i: "PizarraLuz" if k>=3 and i%3!=1 else palette[i])
    return rings

def muro():
    p=piece("RocaCavernosa_A")
    p.push(dx=0.3373336,dy=0.1900000,dz=-0.2553837)
    # Bloques desfasados: la grieta entre dos estratos no termina bajo la siguiente.
    pizarra(p,-.55,-.19,.32,2.12,3.40,1.76,94)
    pizarra(p,.70,-.14,.36,2.12,3.15,1.61,81)
    pizarra(p,-.93,-.07,-.03,1.06,2.1,1.21,33)
    pizarra(p,.05,.12,-.39,1.48,2.70,1.27,52)
    pizarra(p,.85,.04,-.47,1.26,1.53,1.16,117)
    for x,y,z,w,h,d,seed in [(-1.23,.03,-.56,.75,.71,.82,52),(-.73,.08,-.68,1.03,1.28,.94,104),
                               (.48,.09,-.78,.86,.69,.76,14),(.99,.02,-.76,.66,.48,.61,91),
                               (-1.01,1.31,.03,.72,.96,.89,74),(.02,2.34,.03,.75,.78,.92,49)]:
        pizarra(p,x,y,z,w,h,d,seed)
    # Dos caras anchas siguen la veta diagonal de la roca, con una arista desplazada.
    for borde,centro in [
        ([(-1.38,.34),(-1.18,1.38),(-.56,2.29),(.21,3.11),(.43,3.03),(.17,2.18),
          (-.30,1.45),(-.77,.77)],(-.48,1.80)),
        ([(-.56,.10),(-.39,.88),(.17,1.39),(.77,2.51),(1.09,2.80),(.89,1.71),
          (.67,1.15),(.13,.69)],(.24,1.26))]:
        rng=random.Random(len(borde)+int(centro[0]*100))
        n=len(borde)
        frente=[(x,y,-.91+rng.uniform(-.10,.11)+(y*.035)) for x,y in borde]
        dorso=[(x,y,z+.38) for x,y,z in frente]
        verts=frente+dorso+[(centro[0],centro[1],-1.17)]
        faces=[(i,(i+1)%n,2*n) for i in range(n)]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
        faces.append(tuple(reversed(range(n,2*n))))
        tonos=["PizarraVioleta","PizarraLuz","PizarraVioleta","PizarraVioleta",
               "PizarraHendida","PizarraVioleta","PizarraVioleta","PizarraHendida"]
        for i,f in enumerate(p.mesh(verts,faces,"PizarraVioleta")):
            if i<n: f.material_index=p.slot(tonos[i])
    # Lenguas esquistosas, no vetas neón. Sobresalen sólo unos centímetros.
    for x,y,z,l,s in [(-.38,1.30,-1.03,.46,1),(-.14,1.60,-.97,.62,4),(-.98,.53,-1.04,.38,8),
                       (.61,1.01,-.97,.33,9),(-.31,2.13,-.9,.29,13)]:
        p.hull([(x,y,z),(x+l*.65,y+.19,z+.04),(x+l,y+.37,z+.14),
                (x+l*.86,y+.36,z+.08),(x+l*.50,y+.26,z-.005)],"PizarraLuz")
    for x,y,z,s in [(-.87,1.26,-.71,.05),(-.99,1.24,-.74,.05),(.41,.68,-.81,.04)]:
        elipsoide(p,(x,y,z),(s,.017,s*.7),"LiquenOlivina",8,subdiv=1)

    p.pop()


# Los puntos de las hebras son (fracción del ancho, fracción del alto, radio en píxeles).
A=[
[(.84,-.08,17),(.68,.085,16),(.575,.18,15),(.51,.29,13),(.495,.40,12),(.445,.485,13),(.343,.535,15),(.262,.64,12),(.22,.765,11),(.137,.842,12),(.051,.905,10),(-.012,1.065,2)],
[(.62,.12,11),(.50,.166,11),(.40,.248,9),(.342,.332,10),(.301,.462,9),(.265,.527,7),(.221,.60,3)],
[(.45,.219,6),(.343,.273,6),(.276,.343,5),(.232,.368,4),(.162,.426,3),(.121,.562,2),(.075,.65,.3)],
[(.278,.521,7),(.192,.594,6),(.146,.63,5),(.080,.646,3),(.037,.720,2),(.016,.818,.3)],
[(.51,.31,8),(.535,.185,8),(.546,.115,5),(.587,-.035,3)],
[(.206,.721,7),(.174,.832,6),(.152,.938,3),(.134,1.025,.5)]]
B=[
[(1.06,.225,11),(.87,.290,10),(.665,.362,13),(.534,.435,14),(.468,.543,14),(.469,.635,15),(.52,.733,13),(.609,.825,12),(.643,.919,11),(.584,1.068,2)],
[(.537,.443,9),(.472,.535,9),(.440,.643,7),(.432,.744,7),(.405,.817,7),(.335,.926,5),(.309,.969,.6)],
[(.565,.43,8),(.483,.405,7),(.404,.333,8),(.278,.298,8),(.167,.317,7),(.071,.338,6),(-.05,.385,3)],
[(.456,.534,6),(.384,.605,5),(.297,.646,5),(.251,.731,4),(.215,.782,2),(.188,.888,.3)],
[(.43,.384,4),(.382,.469,4),(.315,.53,3),(.264,.492,3),(.221,.436,2),(.106,.385,1.5),(.05,.374,.4)],
[(.589,.806,5),(.548,.86,4),(.539,.922,3),(.54,.986,.3)]]
C=[
[(.445,-.08,9),(.493,.065,10),(.618,.163,10),(.728,.25,10),(.75,.333,9),(.677,.413,10),(.596,.493,9),(.589,.552,9),(.646,.615,10),(.757,.694,10),(.851,.756,9),(.892,.829,7),(.906,.91,3),(.993,.982,1)],
[(.178,-.054,5),(.262,.064,5),(.435,.149,5),(.524,.217,7),(.527,.320,8),(.474,.406,8),(.466,.466,7),(.53,.547,7),(.594,.628,7),(.587,.691,7),(.524,.77,5),(.452,.823,4),(.385,.892,1)],
[(.744,.338,6),(.822,.424,5),(.873,.503,6),(.881,.573,4),(.842,.652,3),(.823,.733,.6)],
[(.619,.595,7),(.674,.67,6),(.679,.733,5),(.646,.794,4),(.632,.856,2),(.678,.924,.4)],
[(.476,.433,4),(.519,.528,4),(.529,.611,4),(.486,.703,4),(.404,.754,3),(.32,.824,2),(.27,.849,.4)],
[(.852,.754,6),(.936,.775,5),(1.026,.824,3),(1.05,.879,.5)],
[(.887,.838,3),(.849,.875,3),(.826,.921,2),(.85,.956,.3)]]

# Cuando una hebra sale del recorte, continúa en metros hasta una superficie
# real del nivel. Cada línea va desde el borde visible hacia su inserción.
# El tercer valor es profundidad hacia el fondo, el cuarto es radio en metros.
EMPALMES = {
    "RaizBlanca_A": {
        # Esta horqueta se ve también desde las mesas del mercado. El tramo
        # ascendente desemboca en la bóveda física en ambas colocaciones de A.
        (0, "inicio"): [(7.40,7.32,.64,.49),(8.20,7.89,1.05,.475),(8.76,8.69,1.30,.45),
                        (8.99,9.69,1.55,.43),(8.91,10.87,1.97,.405),(8.54,12.23,2.72,.39),
                        (8.39,13.61,3.85,.38),(8.73,15.07,4.99,.375),(8.96,17.25,6.18,.37),
                        (8.67,19.08,7.32,.375),(8.06,20.56,8.26,.39),(7.46,21.90,9.28,.415),
                        (7.10,22.60,10.28,.43)],
        (0, "fin"): [(-2.55,-1.18,.30,.045),(-3.14,-1.34,.20,.037),(-4.00,-1.50,-.045,.028),
                     (-5.06,-1.68,-.38,.022),(-6.74,-1.96,-.90,.011)],
        (4, "fin"): [(3.79,6.70,.80,.071),(4.23,7.17,1.01,.069),(4.83,7.35,1.10,.062),
                     (5.55,7.10,.86,.052),(6.32,6.73,.40,.039)],
    },
    "RaizBlanca_B": {
        (0, "inicio"): [(3.50,3.30,.94,.266),(3.95,3.39,1.34,.25),(4.16,3.43,1.91,.231),
                        (4.05,3.25,2.49,.209),(3.71,2.94,3.07,.180),(3.33,2.66,3.74,.150),
                        (3.22,2.24,4.20,.126),(3.29,1.65,4.54,.098),(3.15,.93,4.79,.063),
                        (2.87,.32,4.91,.042),(2.84,-.24,5.06,.020)],
        (2, "fin"): [(-2.29,2.27,.53,.064),(-2.65,2.18,.20,.061),(-2.84,1.92,-.22,.056),
                     (-2.90,1.47,-.77,.047),(-2.92,.96,-1.33,.038),(-2.89,.40,-1.95,.030),
                     (-2.96,-.23,-2.72,.016)],
    },
    "RaizBlanca_C": {
        (0, "inicio"): [(-.88,6.04,.80,.255),(-1.20,6.60,1.50,.25),(-1.62,7.34,2.18,.25),
                        (-2.35,8.48,2.91,.262),(-3.27,9.82,3.59,.27),(-4.05,11.33,4.62,.281),
                        (-4.39,13.05,6.13,.296),(-4.35,15.24,7.12,.31),(-4.80,17.34,8.18,.323),
                        (-5.61,19.17,9.32,.34),(-6.67,20.89,10.34,.36),(-7.35,22.5,11.20,.384)],
        (1, "inicio"): [(-1.90,5.69,1.00,.123),(-1.99,6.13,1.21,.113),(-1.73,6.55,1.46,.097),
                        (-1.37,6.75,1.79,.082)],
        (0, "fin"): [(1.50,-.89,.82,.023),(1.47,-1.25,1.20,.021),(1.21,-1.55,1.73,.016),
                     (.47,-1.86,2.39,.013),(-.16,-2.14,2.83,.008)],
    },
}

def raiz(p, ramas, ancla, recorte, seed):
    """Hebras con volumen, aristas y vetas; se acercan y se alejan del muro."""
    # A y C cuelgan de la bóveda. El origen es el centro de la sección
    # que entra en la roca; en B es el empotramiento trasero de la repisa.
    x,y,z,_=EMPALMES[p.name][(0,"inicio")][-1]
    p.push(dx=-x,dy=-y,dz=-z)
    px,py,h=ancla; left,top,w,height=recorte
    depth=6400*(55.2-h)/(py+1950)
    ejes=[]
    for b, controles in enumerate(ramas):
        pts=[];rad=[]
        for i,(u,v,r) in enumerate(controles):
            # Cada secundaria pasa por delante o detrás de la horqueta.
            dz=.43*math.sin(v*math.pi*1.8+seed*.2)+.30*math.sin(u*7+b*.7)
            x=(left+u*w-768)*(depth+dz)/6400 - (px-768)*depth/6400
            y=55.2-(top+v*height+1950)*(depth+dz)/6400-h
            pts.append((x,y,dz));rad.append(r*depth/6400*(1.20 if b==0 else 1.07))
        empalmes=EMPALMES[p.name]
        inicio=list(reversed(empalmes.get((b,"inicio"),())))
        if b and not inicio:
            # Dos ejes pueden cruzarse en el recorte a distinta profundidad.
            # La horqueta debe nacer dentro de la hebra madre también al girar
            # la cámara. Entrar con un cuello fino evita el tapón plano visible.
            cuello=Vector(pts[0])
            injerto=min(ejes,key=lambda q:(q-cuello).length_squared)
            if (injerto-cuello).length>.015:
                inicio=[(*injerto,rad[0]*.34),(*injerto.lerp(cuello,.53),rad[0]*.76)]
        ejes.extend(Vector(q) for q in curva(pts,6))
        fin=empalmes.get((b,"fin"),())
        desde=len(inicio)*4
        largo_original=(len(pts)-1)*4
        pts=[q[:3] for q in inicio]+pts+[q[:3] for q in fin]
        rad=[q[3] for q in inicio]+rad+[q[3] for q in fin]
        line=[Vector(v) for v in curva(pts,4)]
        sizes=remuestra(rad,len(line)); rings=[]; normals=[]
        for k,center in enumerate(line):
            t=(k-desde)/largo_original
            tangent=(line[min(k+1,len(line)-1)]-line[max(0,k-1)]).normalized()
            right=tangent.cross(Vector((0,0,-1))).normalized()
            front=tangent.cross(right).normalized()
            dirs=[]
            for j in range(14):
                ang=2*math.pi*j/14+.36*math.sin(t*5.2+b*.88)+.75*t
                dirs.append((math.cos(ang)*right+math.sin(ang)*front)*
                            (1+.085*math.sin(ang*3+t*4)+.055*math.cos(ang*5-t*4)))
            rings.append([tuple(center+axis*sizes[k]) for axis in dirs])
            normals.append(dirs)
        tonos=["RaizPerla","RaizPerla","RaizMalva","RaizMalva","RaizPerla","RaizPerla","RaizPerla",
               "RaizMalva","RaizMalva","RaizMalva","RaizPerla","RaizPerla","RaizPerla","RaizPerla"]
        tallar(p,rings,"RaizPerla",lambda k,j:tonos[j],liso=True)
        # Fibras finas discontinuas siguen el cuerpo; no son aros transversales.
        if b<4:
            for lane,i0,i1,mat in [(1,.12,.69,"RaizArista"),(5,.22,.88,"VetaRaiz"),(9,.05,.53,"RaizMalva")]:
                begin=desde+int(i0*largo_original); end=max(begin+3,desde+int(i1*largo_original))
                fiber=[tuple(line[j]+normals[j][(lane+b)%14]*sizes[j]*1.004) for j in range(begin,end+1)]
                rr=[sizes[j]*.036*max(.02, math.sin(math.pi*(j-begin)/(end-begin))) for j in range(begin,end+1)]
                p.sweep(fiber,rr,mat,segments=4)

    p.pop()


def hongo(nombre, alto, radio, ladeo, seed):
    p=piece(nombre); rng=random.Random(seed)
    # Alturas y radios diferentes para las dos setas observadas, una alta en copa
    # de campana y otra baja abierta, ambas con pie curvado en la base.
    bajo=seed==73
    baseSombrero=alto*(.70 if not bajo else .74)
    control=[(0,0,0),(-.06*radio,alto*.15,.033*radio),(-.21*radio,alto*.38,-.09*radio),
             (ladeo*.70,alto*.54,-.04*radio),(ladeo,baseSombrero+.025,0)]
    tubo(p,control,[.28*radio,.22*radio,.137*radio,.13*radio,.21*radio],"SetaLamela",5,12)
    for k in range(4):
        a=.6+k*1.51
        tubo(p,[(.10*radio*math.cos(a),.13*alto,.1*radio*math.sin(a)),
                (.17*radio*math.cos(a),.05*alto,.18*radio*math.sin(a)),
                (.39*radio*math.cos(a),.015*alto,.36*radio*math.sin(a))],
              [.045*radio,.05*radio,.006*radio],"SetaLuminosa",3,5)
    n=38
    borde=[]; borde_y=[]
    for j in range(n):
        a=2*math.pi*j/n
        borde.append((1+.031*math.cos(3*a+seed)+.024*math.cos(7*a+.3)+.012*math.sin(11*a))*radio)
        borde_y.append((.025*math.cos(4*a)+.015*math.sin(9*a)+(math.cos(a-.7)*.023 if bajo else 0))*radio)
    # Envés ligeramente cóncavo, canto luminoso y ápice corrido del centro.
    esqueleto=[(.11,.55),(.53,.20),(.96,-.015),(1.0,.07),(.90,.30),(.68,.52),(.44,.70),(.19,.91),(.045,1.)]
    rings=[]
    for rr,hy in esqueleto:
        row=[]
        for j in range(n):
            a=2*math.pi*j/n
            esc=1 if not bajo else .80
            x=ladeo+math.cos(a)*rr*borde[j]+(1-rr)*radio*(.09 if not bajo else -.22)
            z=math.sin(a)*rr*borde[j]*esc+(1-rr)*.07*radio
            y=baseSombrero + (alto-baseSombrero)*hy + rr*borde_y[j]
            row.append((x,y,z))
        rings.append(row)
    def color(k,j):
        if k<=1: return "SetaLamela" if j%3 else "SetaLuminosa"
        if k==2:return "SetaLuminosa"
        if k==3 and j%8==0: return "SetaLamela"
        return "SetaVioleta"
    tallar(p,rings,"SetaVioleta",color,liso=True)
    for j in range(0,n,2):
        tubo(p,[rings[0][j],rings[1][j],rings[2][j]],[.003,.010,.001],"SetaLuminosa",3,4)
    # Destellos con borde desigual colocados sobre la superficie, sin discos flotantes.
    for _ in range(23 if not bajo else 16):
        k=rng.choice((3,4,5,6));j=rng.randrange(n)
        corners=[Vector(rings[k][j]),Vector(rings[k][(j+1)%n]),Vector(rings[k+1][(j+1)%n]),Vector(rings[k+1][j])]
        c=sum(corners,Vector())/4
        vertices=[tuple(c+(v-c)*rng.uniform(.18,.61)+Vector((0,.0017,0))) for v in corners]
        p.mesh(vertices,[(0,1,2,3)],"SetaLamela",double=True)

def farol():
    p=piece("FarolPiedra_A")
    # Sillares y juntas del pilar en vez de un solo poste prismático liso.
    paneles=[(.020,.46,.53,"SombraFarol"),(.085,.50,.53,"MolduraFarol"),
             (.225,.32,.43,"PiedraFarol"),(.405,.39,.39,"PiedraFarol"),(.573,.26,.41,"SombraFarol")]
    for i,(y,h,w,mat) in enumerate(paneles):
        if i<2:
            h=.055
        else:
            h=[.244,.103,.16][i-2]
        bloque(p,(0,y,0),(w,h,w*.97),mat,.009 if i<2 else .018,.003,757+i)
    bloque(p,(0,.674,0),(.46,.063,.46),"MolduraFarol",.014,.002,941)
    perfil=[(.106,.696),(.106,.727),(.074,.743),(.062,.782),(.094,.811),(.094,.831)]
    p.lathe(perfil,"BronceFarol",segments=10,smooth=False)
    p.push(yaw=14)
    bloque(p,(0,.853,0),(.40,.055,.40),"BronceFarol",.012,0,0)
    bloque(p,(0,.889,0),(.352,.022,.352),"LatonFarol",.009,0,0)
    # Los montantes achaflanados dejan pasar la luz hasta la arista de cada paño.
    for sx in (-1,1):
        for sz in (-1,1):
            bloque(p,(sx*.158,1.086,sz*.158),(.029,.405,.029),"BronceFarol",.004,0,0)
    for j in range(4):
        p.push(yaw=90*j)
        p.mesh([(-.145,.902,-.152),(.145,.902,-.152),(.145,1.271,-.152),(-.145,1.271,-.152)],
               [(0,1,2,3)],"VidrioFarol",double=True)
        p.mesh([(-.058,.934,-.154),(.057,.942,-.154),(.086,1.047,-.154),(.035,1.149,-.154),
                (.052,1.216,-.154),(.005,1.195,-.154),(-.047,1.101,-.154),(-.080,1.035,-.154)],
               [tuple(range(8))],"LlamaFarol",double=True)
        p.pop()
    bloque(p,(0,1.287,0),(.407,.052,.407),"LatonFarol",.008,0,0)
    p.lathe([(.302,1.298),(.312,1.324),(.192,1.373),(.115,1.418),(.055,1.438)],"BronceFarol",
            segments=4,phase=math.pi/4,smooth=False)
    p.lathe([(.060,1.423),(.054,1.454),(.043,1.471),(.073,1.508),(.071,1.525),(.047,1.548),(.004,1.568)],
            "LatonFarol",segments=8,smooth=False)
    p.pop()

def cauce():
    p=piece("CascadaEscalonada_A")
    # Cada fila es un corte transversal del agua: centro en la pintura, altura y ancho.
    # El último remanso continúa bajo la caída para poder empalmar con el canal de Unity.
    secciones=[(1292,657,.66,21),(1291,666,.65,22),(1289,687,.20,23),(1288,705,-.20,31),
               (1290,717,-.22,46),(1298,733,-.24,43),(1312,755,-.27,45),
               (1329,767,-.29,34),(1329,784,-.60,33),(1329,804,-1.03,33),
               (1329,810,-1.07,40),(1334,823,-1.10,42),(1338,830,-1.11,32),
               (1338,841,-1.37,32),(1337,854,-1.72,31),(1335,868,-2.09,39),(1332,875,-2.11,41)]
    def mundo(px,py,h):
        d=6400*(55.2-h)/(py+1950)
        return Vector(((px-768)*d/6400,h,d))
    pie=mundo(1320,839,-2.1)
    n=13; rows=[];rng=random.Random(845)
    for j,(u,v,h,w) in enumerate(secciones):
        row=[]
        for i in range(n):
            t=i/(n-1); desv=math.sin(i*.91+j*.18)*.010
            px=u+(t-.5)*w*(1+.08*math.sin(j*.9))
            altura=h+desv if i not in (0,n-1) else h+.017
            py=v+math.sin(i*.65+j*.3)*1.1
            row.append(mundo(px,py,altura)-pie)
        rows.append(row)
    def cuerpo_de_agua(cortes,saltos,secundario=False):
        # La reproyección conserva el eje pintado de cada poza. En las caídas
        # puede situar el labio por delante de su pie; se le devuelve el vuelo
        # hacia delante partiendo del punto real de desagüe.
        cols=len(cortes[0]);mid=cols//2
        for j in range(len(cortes)-2,-1,-1):
            remanso=cortes[j+1][mid]
            margen=.115 if cortes[j][mid].y-remanso.y>.12 else .045
            desplaza=max(0,remanso.z+margen-cortes[j][mid].z)
            for punto in cortes[j]:punto.z+=desplaza
        vs=[pt.copy() for fila in cortes for pt in fila]
        faces=[];colors=[];base=len(vs)
        for j,fila in enumerate(cortes):
            tangente=cortes[min(j+1,len(cortes)-1)][mid]-cortes[max(j-1,0)][mid]
            normal=Vector((0,-tangente.z,tangente.y)).normalized()
            for i in (0,mid,cols-1):
                es_borde=i!=mid
                grosor=(.075 if secundario else .145)*(.77 if es_borde else 1.15)
                vs.append(fila[i]-normal*grosor)
        def quad(indices,color):
            faces.append(indices);colors.append(color)
        for j in range(len(cortes)-1):
            for i in range(cols-1):
                a=j*cols+i
                if j in saltos:
                    color="AguaCresta" if i%5==2 else "AguaCobalto"
                else:
                    color="AguaCobalto" if rng.random()<.17 else "AguaUmbria"
                quad((a,a+1,a+1+cols,a+cols),color)
            lo=base+j*3
            for i in (0,1):quad((lo+i,lo+i+3,lo+i+4,lo+i+1),"AguaUmbria")
            for i,k in ((0,0),(cols-1,2)):
                a=j*cols+i
                quad((a,a+cols,lo+k+3,lo+k),"AguaCobalto")
        # Los dos extremos comparten índices con superficie, reverso y cantos.
        # Dos n-gons por extremo se separan en el centro del cauce para que la
        # ligera convexidad de la lámina no produzca triángulos degenerados.
        for j in (0,len(cortes)-1):
            for k,(i0,i1) in enumerate(((0,mid),(mid,cols-1))):
                indices=tuple(j*cols+i for i in range(i0,i1+1))+(base+j*3+k+1,base+j*3+k)
                faces.append(indices);colors.append("AguaCobalto")
        for cara,color in zip(p.mesh(vs,faces,"AguaCobalto"),colors):
            cara.material_index=p.slot(color)
    cuerpo_de_agua(rows,{1,2,7,8,12,13,14})
    # Los finos chorros de la caída permanecen legibles con la cámara cerca y en el plano general.
    for inicio,fin in ((1,3),(7,9),(12,15)):
        for i in (1,3,5,7,8,10,11):
            tramo=[tuple(rows[j][i]+Vector((math.sin(j*.8+i)*.008,.01,-.007))) for j in range(inicio,fin+1)]
            tubo(p,tramo,([.006,.014,.004] if len(tramo)==3 else [.006,.018,.010,.004]),
                 "EspumaCascada" if i%2 else "AguaCresta",4,4)
        for _ in range(9):
            i=rng.randrange(1,n-3)
            pt=rows[fin][i]+Vector((rng.uniform(-.04,.04),.014,rng.uniform(-.055,.04)))
            l=rng.uniform(.015,.052)
            tubo(p,[tuple(pt),tuple(pt+Vector((l,.003,-.011))),tuple(pt+Vector((l*2,0,-.005)))],
                 [.002,.006,.001],"EspumaCascada",2,4)
    # Cinta secundaria que brota de la grieta derecha y se reúne con el remanso.
    afluente=[(1350,682,.58,10),(1345,697,.56,12),(1341,708,.36,12),(1338,723,.10,13),
              (1335,739,-.18,14),(1332,747,-.26,17),(1324,758,-.27,21)]
    cinta=[]
    for j,(u,v,h,w) in enumerate(afluente):
        cinta.append([mundo(u+(i/4-.5)*w+.8*math.sin(i+j),v+.7*math.sin(i*.8),h)-pie for i in range(5)])
    cuerpo_de_agua(cinta,{1,2,3,4},True)
    for i in (1,3):
        tubo(p,[tuple(row[i]+Vector((.001,.005,-.01))) for row in cinta],
             [.004,.009,.013,.011,.016,.015,.001],"EspumaCascada",3,4)
    # Una sola piedra rota a cada salto; el resto del cantil lo forma la pieza de roca.
    for ri,col in ((0,1),(6,0),(11,12),(15,12)):
        x,y,z=rows[ri][col]
        pizarra(p,x,y-.21,z,.32,.23,.34,ri+6)

muro()
for nom, curvas, ancla, caja, s in [
    ("RaizBlanca_A",A,(201,264,3.6),(111,0,420,279),12),
    ("RaizBlanca_B",B,(335,728,0),(257,506,211,242),31),
    ("RaizBlanca_C",C,(1482,209,3.6),(1381,0,155,229),74)]:
    raiz(piece(nom),curvas,ancla,caja,s)
cauce()
hongo("SetaBioluminiscente_A",1.27,.475,-.081,18)
hongo("SetaBioluminiscente_B",.64,.250,-.128,73)
farol()

def ajustar_presupuesto():
    # La malla de trabajo conserva las secciones del trazo; se simplifican en 3D
    # después de medirlas. La operación conserva perfiles, surcos y materiales.
    topes={"RocaCavernosa_A":850,"RaizBlanca_A":3800,"RaizBlanca_B":2500,"RaizBlanca_C":2600,
           "CascadaEscalonada_A":1000,"SetaBioluminiscente_A":850,"SetaBioluminiscente_B":650,
           "FarolPiedra_A":720}
    for p in pieces:
        limite=topes[p.name]
        mesh=bpy.data.meshes.new("Malla de trabajo");p.bm.to_mesh(mesh)
        auxiliares=[bpy.data.materials.new("_"+k) for k in p.mats]
        for m in auxiliares: mesh.materials.append(m)
        obj=bpy.data.objects.new("Simplificación",mesh)
        bpy.context.scene.collection.objects.link(obj)
        mod=obj.modifiers.new("Ajuste del catálogo","DECIMATE")
        mod.ratio=min(1.,(limite-18)/max(1,p.triangles()))
        mod.use_collapse_triangulate=True
        evaluado=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        resultado=evaluado.to_mesh()
        p.bm.clear();p.bm.from_mesh(resultado)
        evaluado.to_mesh_clear()
        bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)
        for m in auxiliares: bpy.data.materials.remove(m)

ajustar_presupuesto()
termina(collection_name="Subbosque_Caverna",fondo=(.048,.038,.068))
