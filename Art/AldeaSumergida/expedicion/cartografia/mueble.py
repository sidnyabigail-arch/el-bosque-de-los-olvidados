"""Atril de la lonja. Añadir Art/scripts a sys.path antes de importar."""
from math import cos, sin, pi, radians
from sumergida_base import MATERIALS, Vector, bloque

MATERIALS.setdefault("MaderaGranate", (.32, .093, .080))
ROBLE = "MaderaAldea"
LUZ = "MaderaAldeaClara"
SOMBRA = "MaderaAldeaOscura"
LACA = "MaderaGranate"
BRONCE = "LatonAldea"
CABO = "CuerdaAldea"
N = Vector((0, cos(radians(32)), -sin(radians(32))))
D = Vector((0, -N.z, N.y))
FRENTE = (0, 0, -1)


def tapa(x, fondo, alza=0):
    return Vector((x, .66, 0)) + D*fondo + N*alza


def viga(p, a, b, ancho, alto, material, bisel=.009, arriba=(0, 1, 0)):
    """Octógono a escuadra, con cuatro cantos cepillados en la dirección de la fibra."""
    eje = (Vector(b)-Vector(a)).normalized()
    lado = eje.cross(Vector(arriba)).normalized()
    normal = lado.cross(eje)
    u, v = ancho/2, alto/2
    c = min(bisel, .45*u, .45*v)
    seccion = [(-u+c,-v), (u-c,-v), (u,-v+c), (u,v-c),
               (u-c,v), (-u+c,v), (-u,v-c), (-u,-v+c)]
    p.hull([tuple(Vector(origen)+lado*x+normal*y) for origen in (a,b) for x,y in seccion], material)


def amarre(p, x, z, y):
    # Cabo continuo de dos vueltas y media, ciñendo un pie de sección cuadrada.
    perfil = [(-.037,-.057),(.037,-.057),(.054,-.041),(.054,.041),
              (.037,.057),(-.037,.057),(-.054,.041),(-.054,-.041)]
    pts = [(x+perfil[i%8][0], y+.0025*i, z+perfil[i%8][1]) for i in range(20)]
    p.sweep(pts, [.011]*len(pts), CABO, segments=6)
    p.sweep([(x-.022,y+.047,z-.055),(x-.013,y+.032,z-.07),
             (x+.012,y-.006,z-.069),(x+.026,y-.026,z-.052)],
            [.009,.012,.011,.006], CABO, segments=6)


def sello(p, x):
    # Roseta de los prácticos, alojada en un rebaje del faldón. El eje mira a la orilla.
    p.frustum((x,.419,-.374), FRENTE, .059, .053, .014, 16, SOMBRA)
    p.frustum((x,.419,-.386), FRENTE, .050, .045, .009, 16, BRONCE)
    p.frustum((x,.419,-.394), FRENTE, .036, .034, .002, 16, SOMBRA)
    for i in range(4):
        a = pi*i/2
        def punto(u,v,z):
            return (x+u*cos(a)-v*sin(a), .419+u*sin(a)+v*cos(a), z)
        largo = .035 if i%2 else .028
        p.hull([punto(u,v,-.395) for u,v in [(0,0),(.011,.009),(largo,0),(.011,-.009)]]
               +[punto(.011,0,-.402)], BRONCE)
    p.frustum((x,.419,-.395), FRENTE, .009, .006, .009, 8, BRONCE)


def mueble(p):
    # Dos caballetes, pies de patín y ensamblajes de caja y espiga.
    for signo in (-1,1):
        x = .808*signo
        bloque(p,(x,.040,0),(.155,.080,.702),SOMBRA,bisel=.016)
        for z,h in ((-.234,.441),(.234,.726)):
            viga(p,(x,.048,z),(x,h,z),.101,.108,ROBLE,arriba=(0,0,1))
            bloque(p,(x,.092,z),(.119,.053,.124),LACA,bisel=.008)
            amarre(p,x,z,.132)
            p.frustum((x,.092,z-.059),FRENTE,.014,.010,.012,8,BRONCE)
        viga(p,(x,.180,-.229),(x,.578,.231),.070,.061,LUZ)
        viga(p,tapa(x,-.414,-.099),tapa(x,.413,-.099),.122,.093,SOMBRA,arriba=N)
        for z,y in ((-.232,.184),(.232,.576)):
            p.frustum((x+signo*.046,y,z),(signo,0,0),.022,.016,.015,8,BRONCE)
        # La V posterior recoge el empuje lateral sin cerrar el vano de las patas.
        viga(p,(x,.185,.235),(signo*.431,.672,.235),.065,.074,ROBLE)
    viga(p,(-.896,.215,.236),(.896,.215,.236),.088,.079,SOMBRA)
    viga(p,(-.99,.668,.280),(.99,.668,.280),.082,.098,ROBLE)
    for signo in (-1,1):
        viga(p,(signo*.808,.191,-.233),(signo*.602,.371,-.233),.071,.068,ROBLE)
        p.frustum((signo*.806,.669,.317),(0,0,1),.022,.014,.015,8,BRONCE)

    # Cinco tablones biselados; los mapas descansan en el plano limpio h=0.
    for j,mat in enumerate((ROBLE,LUZ,ROBLE,LUZ,ROBLE)):
        u = (j-2)*.168
        viga(p,tapa(-1.062,u,-.030),tapa(1.062,u,-.030),.167,.060,mat,.005,N)
    # Guardacantos de granate, filete interior de latón y cantoneras claveteadas.
    for signo in (-1,1):
        x = signo*1.014
        viga(p,tapa(x,-.420,-.012),tapa(x,.420,-.012),.112,.090,LACA,.012,N)
        viga(p,tapa(signo*.957,-.375,.006),tapa(signo*.957,.375,.006),.012,.016,LUZ,.003,N)
        for u in (-.339,.339):
            viga(p,tapa(x,u-.033,.030),tapa(x,u+.033,.030),.108,.014,BRONCE,.004,N)
            p.frustum(tapa(x,u,.036),N,.017,.011,.009,8,SOMBRA)
        # Refuerzo de latón al pie del patín.
        for extremo in (-1,1):
            bloque(p,(signo*.808,.04,extremo*.324),(.158,.079,.036),BRONCE,bisel=.009)
    viga(p,tapa(0,-.389,.004),tapa(0,.395,.004),.059,.031,SOMBRA,.008,N)
    for u in (-.346,0,.346):
        p.frustum(tapa(0,u,.019),N,.014,.008,.007,8,BRONCE)
    for u in (-.386,.386):
        viga(p,tapa(-.96,u,.012),tapa(.96,u,.012),.066,.042,LACA,.008,N)
        viga(p,tapa(-.952,u*.90,.007),tapa(.952,u*.90,.007),.012,.016,LUZ,.003,N)

    # Faldón y tapajuntas. Sus dos sellos quedan debajo del borde del papel.
    viga(p,(-1.043,.393,-.329),(1.043,.393,-.329),.096,.099,SOMBRA,.010)
    viga(p,(-1.033,.394,-.371),(1.033,.394,-.371),.016,.065,LACA,.005)
    for x in (-.49,.49):
        sello(p,x)
    for x in (-.996,-.806,0,.806,.996):
        p.frustum((x,.394,-.376),FRENTE,.013,.008,.009,8,BRONCE)
