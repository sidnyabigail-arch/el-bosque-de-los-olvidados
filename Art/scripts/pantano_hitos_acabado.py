"""Detalle gráfico que se pierde cuando el volumen del laboratorio y las máscaras queda liso.

Los acabados se construyen en el sistema métrico de kit_formas, con las mismas claves de
material que el resto del Pantano. Las vetas de la máscara se proyectan con rayos sobre la
talla terminada. Sólo cubren paños concretos de la cara y dejan visibles ojos y labios.
"""
import math
import random

from kit_formas import bloque, elipsoide, lamina, musgo, tocar, tubo


def incrustacion(p, superficie, contorno, material, separacion=.0038):
    """Abanico de triángulos subdividido. Cada vértice sigue el relieve real de nariz, sien o barbilla."""
    centro = tuple(sum(v[i] for v in contorno) / len(contorno) for i in (0, 1))
    verts = []
    caras = []
    def vert(u, v):
        hit = tocar(superficie, (u, v, -3), (0, 0, 1))
        if not hit:
            return None
        verts.append(tuple(hit[0] + hit[1] * separacion))
        return len(verts) - 1
    pasos = 5
    for a, b in zip(contorno, contorno[1:] + contorno[:1]):
        lineas = [[vert(*centro)]]
        for i in range(1, pasos + 1):
            t = i / pasos
            fila = []
            for j in range(i + 1):
                s = j / i
                u = centro[0] * (1-t) + (a[0] * (1-s) + b[0] * s) * t
                v = centro[1] * (1-t) + (a[1] * (1-s) + b[1] * s) * t
                fila.append(vert(u, v))
            ant = lineas[-1]
            for j in range(i):
                tri = (ant[j], fila[j], fila[j+1])
                if None not in tri:
                    caras.append(tri)
                if j:
                    tri = (ant[j-1], ant[j], fila[j])
                    if None not in tri:
                        caras.append(tri)
            lineas.append(fila)
    if caras:
        p.mesh(verts, caras, material, smooth=False, double=True, recalc=False)


def policromia(p, superficie, xy, caracter):
    """Seis bandas de talla mineral y tres filetes de oro en las sienes de cada máscara."""
    # El color claro de base ocupa todo el centro de la cara. La cantera violeta aparece
    # debajo del oro en manchas anchas y angulosas, visibles desde la cámara de la plaza.
    manchas = [
        ('MascaraEsquisto', [(-.74,.84),(-.58,.936),(-.44,.952),(-.31,.82),(-.15,.70),(-.36,.73)]),
        ('MascaraEsquisto', [(.23,.973),(.55,.925),(.67,.85),(.39,.855),(.06,.748)]),
        ('MascaraOcre', [(-.74,.53),(-.44,.49),(-.52,.40),(-.46,.28),(-.62,.34)]),
        ('MascaraOcre', [(.60,.56),(.78,.62),(.69,.38),(.46,.25),(.49,.39)]),
        ('MascaraEsquisto', [(-.70,.49),(-.55,.44),(-.48,.35),(-.54,.32),(-.67,.415)]),
        ('MascaraOcre', [(-.17,.118),(.24,.13),(.16,.054),(-.02,.041)]),
        ('MascaraEsquisto', [(-.18,.58),(-.07,.55),(-.055,.377),(-.17,.376)]),
        ('MascaraOcre', [(.09,.574),(.16,.54),(.15,.395),(.05,.369)]),
    ]
    estampa = {
        0: [(-.08,.955),(-.055,.985),(.045,.986),(.046,.86),(0,.812),(-.038,.866)],
        -1: [(-.06,.71),(-.56,.93),(-.51,.95),(-.15,.856),(.17,.916),(.06,.835)],
        1: [(-.17,.84),(.14,.89),(.42,.946),(.34,.871),(.12,.841),(.02,.775)],
    }
    for tono, forma in manchas + [('OroPantano', estampa[caracter])]:
        # Cada veta se inclina con el eje de la cara. Los dos motivos laterales no son calcos.
        cara = [xy(u + .018*caracter * (t-.24), t) for u,t in forma]
        incrustacion(p, superficie, cara, tono)


def basa_invernadero(p, centro, radio, frente, fondo):
    """Zócalo pétreo, alféizar, ménsulas, sillería bajo los bancos y liquen de los aleros."""
    rng=random.Random(1981)
    for borde in (-1,1):
        x = centro + radio*borde
        for fila in range(3):
            z=frente
            j=0
            while z < fondo-.03:
                largo=min(fondo-z, rng.uniform(.205,.33))
                bloque(p,(x,-.245+fila*.094,z+largo/2),(.16,.091,largo-.005),
                       rng.choice(('SillarCoro','PiedraPantano','PiedraCalida')),.008,.004,77+17*fila+j)
                z+=largo
                j+=1
        for j in range(8):
            z=frente+(fondo-frente)*j/8
            bloque(p,(x,-.005,z+(fondo-frente)/16),(.19,.066,(fondo-frente)/8-.004),'PiedraPantano',.010)
    for fila in range(4):
        x=centro-radio
        j=0
        while x < centro+radio-.03:
            ancho=min(centro+radio-x, rng.uniform(.23,.32))
            bloque(p,(x+ancho/2,-.244+fila*.078,frente-.026),(ancho-.003,.075,.124),
                   rng.choice(('PiedraCalida','SillarCoro','PiedraPantano')),.009,.004,27+23*fila+j)
            x+=ancho
            j+=1
    # Cabezas de la viga y las repisas proyectan un fino escalón frente a las vitrinas.
    for k in range(8):
        x=centro-radio+2*radio*(k+.5)/8
        bloque(p,(x,.081,frente-.058),(radio*.246,.045,.15),'SillarCoro',.012,.003,k)
        if k%3!=1:
            musgo(p,(x,.099,frente-.104),(.085,.016,.042),k+315,3,.065,'MusgoPantano')
    for k in (0,2,5,6):
        z=frente+(fondo-frente)*k/7
        musgo(p,(centro+radio+.037,.023,z),(.06,.027,.15),382+k,4,.085,'MusgoPantano')


def paño_vidrio(vidrio, vertices):
    # El shader del pantano ya dibuja las dos caras de cada paño. Un par duplicado de polígonos
    # transparentes pinta dos veces la misma mancha y oscurece los instrumentos.
    vidrio.card(vertices, 'VidrioPantano', double=False)


def reflejos_vidrio(vidrio, centro, radio, alto_pared, alto_techo, frente, fin):
    """Parejas de trazos oblicuos con extremos quebrados. Orientados por la curvatura de cada cajetín."""
    aleatorio=random.Random(4218)
    def sobre_techo(u, z):
        rad=math.pi*u
        return (centro+(radio+.004)*math.cos(rad), alto_pared+(alto_techo+.006)*math.sin(rad), z)
    # La bóveda se divide en seis crujías. Los trazos se agrupan hacia arriba, con
    # piezas enteras de cristal entre los grupos; el borde inferior conserva transparencia.
    for paño in range(6):
        for fila in (1,2,3,4):
            if aleatorio.random() < .39:
                continue
            u= fila/10 + aleatorio.uniform(-.025,.02)
            z= frente + (paño+aleatorio.uniform(.26,.68))*(fin-frente)/6
            for espejo in range(aleatorio.choice((1,1,2))):
                ancho=aleatorio.uniform(.005,.010)
                largo=aleatorio.uniform(.028,.056)
                d=espejo*.026
                coords=[sobre_techo(u+d,z+.012),sobre_techo(u+ancho+d,z-.009),
                        sobre_techo(u+largo+d,z+.065),sobre_techo(u+largo+d-.001,z+.084)]
                vidrio.card(coords,'CristalPincelada',double=False)
    # Dos toques de luz en algunos paños del testero. Su escala es la de una cucharada de pigmento.
    for fraccion, h in ((-.68,.59),(-.52,.30),(.40,.69),(.64,.26),(.17,1.07)):
        x=centro+fraccion*radio
        vidrio.card([(x-.019,h+.015,frente-.004),(x-.013,h,frente-.004),
                     (x+.030,h+.049,frente-.004),(x+.030,h+.067,frente-.004)],
                    'CristalPincelada',double=False)


def hierbas_adosadas(p, apoyos):
    """Manchas mates de hiedra geométrica, agrupadas en la esquina húmeda de cantería."""
    azar=random.Random(522)
    for x,h,z in apoyos:
        for i in range(2):
            largo=azar.uniform(.18,.33)
            pts=[]
            for j in range(6):
                pts.append((x+math.sin(j*.94+i)*.047+i*.064,h-largo*j/5,z-.014*math.cos(j)))
            tubo(p,pts,[.007,.006,.005,.004,.003,.001],'MusgoPantano',2,5)
            for j,v in enumerate(pts[1:]):
                s=1 if j%2 else -1
                w=azar.uniform(.024,.039)
                xx,yy,zz=v
                coords=[(xx,yy,zz-.003),(xx+s*w*.43,yy+w*.36,zz-.009),
                        (xx+s*w*1.46,yy-w*.30,zz-.017),(xx+s*w*.48,yy-w*.51,zz-.008)]
                mat='MusgoPantano' if j%3 else 'PizarraLiquen'
                p.card(coords,mat,double=True)


def galeria_occidental(p, perfil_viga):
    """Alero añadido al pie del ala occidental, emparrado y mobiliario de recepción de muestras."""
    base_x=-2.08; extremo=-1.18
    for x in (base_x,extremo):
        perfil_viga(p,(x,-.26,-.12),(x,1.0,-.12),.076,.083,'MaderaHumeda')
        perfil_viga(p,(x,.74,-.12),(x,1.02,.18),.049,.047,'MaderaPantano')
    perfil_viga(p,(base_x-.08,.95,-.15),(extremo+.07,.95,-.15),.10,.077,'MaderaHumeda')
    for j in range(14):
        x=base_x-.10+(j+.5)*.083
        altura=1.038+.015*math.sin(j*.58)
        p.hull([(x+u,altura+.26*v-.044*int(abajo),-.26+v)
                for u in (-.041,.041) for v in (0,.69) for abajo in (0,1)],
               'PizarraLiquen' if j%4==1 else 'PizarraMalva')
    for j in range(5):
        x=base_x+.20*j
        musgo(p,(x,1.052,-.20),(.087,.017,.060),j+519,5,.09,'MusgoPantano')
    for j in range(3):
        bloque(p,(-1.86+j*.22,-.03,-.15),(.19,.16,.17),'MaderaPantano',.007,.003,14+j)
        for s in (-.066,.066):
            bloque(p,(-1.86+j*.22+s,-.027,-.245),(.015,.17,.011),'MaderaHumeda',.003)
    hierbas_adosadas(p,[(-.79,1.26,-.062),(.82,1.31,-.064),(-1.04,.82,.11),(-1.91,.74,-.14)])


def cantil_y_verdines(p, placa):
    """Segunda hilada frontal erosionada y pequeñas azucenas de pantano en las juntas húmedas."""
    rand = random.Random(725)
    for i in range(43):
        a = (i+.43)*math.tau/43
        b = a+math.tau/43
        hueco = (4.08 < a < 4.44) or (4.71 < a < 5.09)
        if hueco:
            continue
        placa(p, 0,0, 3.08,3.214, a+.002,b-.004,-.075,.214,
              rand.choice(('PiedraPantano','SillarCoro','ArgamasaHito')))
        if i % 3 != 1:
            continue
        r=3.16
        u=math.cos(a);v=math.sin(a)
        musgo(p,(r*u,.093,r*v),(.145,.028,.095),
              678+i,7,.16,'MusgoPantano')
        for k in range(4):
            x=u*(r-.14)+rand.uniform(-.075,.075)
            z=v*(r-.14)+rand.uniform(-.055,.055)
            w=rand.uniform(.017,.035); h=rand.uniform(.064,.12)
            p.card([(x,.09,z),(x+w*.25,.09+h*.62,z-.014),(x+w,.09+h,z-.024),
                    (x+w*.61,.09+h*.31,z-.012)],'PizarraLiquen',double=True)


def relieve_losas(p):
    """El pretil cercano de la pintura está 0,9 m más atrás que la proyección de un disco perfecto.

    Se ajusta la corona exterior en planta, preservando la rueda de bronce y su escala. La cara
    posterior cambia menos. La transición cosenoidal mantiene el aparejo continuo.
    """
    for vert in p.bm.verts:
        x = -vert.co.x
        z = -vert.co.y
        radio = math.hypot(x,z)
        t = max(0,min(1,(radio-1.0)/2.24))
        suave = t*t*(3-2*t)
        k = .285 if z < 0 else .075
        vert.co.y *= 1-k*suave


def tallas_zocalo(p, centro, radio, frente, fin):
    """Herrajes que separan los vidrios de los sobrecimientos y tres vitrinas cargadas de muestras."""
    azar=random.Random(843)
    for i in range(7):
        z=frente+i*(fin-frente)/6
        for y in (.16,.82):
            bloque(p,(centro+radio+.031,y,z),(.022,.101,.082),'MetalOxido',.009)
            for dy in (-.03,.03):
                elipsoide(p,(centro+radio+.043,y+dy,z),(.008,.010,.010),
                          'OroPantano',subdiv=1)
    for j in range(3):
        x=centro+.24; z=.34+.68*j
        bloque(p,(x,.12,z),(.39,.21,.25),'MaderaPantano',.023,.004,46+j)
        for xx in (-.13,.13):
            bloque(p,(x+xx,.12,z-.128),(.032,.207,.014),'MetalOxido',.004)
        for i in range(4):
            base_x=x-.14+i*.084
            tubo(p,[(base_x,.223,z),(base_x-.019,.30,z),(base_x+.018,.352,z+.02)],
                 [.007,.007,.004],'OroPantano',3,5)
            elipsoide(p,(base_x+.016,.359,z+.018),(.025,.029,.021),
                      azar.choice(('LuzPantano','OroPantano','PiedraCalida')),subdiv=1)
