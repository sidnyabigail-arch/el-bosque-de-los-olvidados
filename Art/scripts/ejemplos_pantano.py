"""Piezas de EJEMPLO para el Pantano del Olvido (El bosque de los olvidados).

Las escribió Claude el 2026-11-17 como muestra del nivel de detalle que pide la pintura
Art/Regions/conceptos-v1/03-pantano-olvido.png. NO son el kit del pantano y Unity no las usa: sirven para
ver la manera de montar cada pieza con las formas de Art/scripts/kit_formas.py. La explicación está en
docs/RECOMENDACIONES-PANTANO.md y en la skill region-desde-concepto.

    ~/blender/blender --background --factory-startup --python Art/scripts/ejemplos_pantano.py -- \
        <salida.blend> <salida.fbx> [vista.png [prefijos [sur|iso|bajo|este|cenital|norte]]]

Mismas convenciones que kit_base.py: coordenadas de Unity (x este, y arriba, z norte, metros), origen de
cada pieza en su apoyo, frente hacia −z, sin UV y un material por superficie.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kit_formas import *  # noqa: E402,F401,F403

# Colores de vista previa medidos en la pintura (k-medias sobre recortes). Los de juego los pone Unity.
MATERIALS.update({
    "MaderaPantano": (0.54, 0.40, 0.36), "MaderaClara": (0.75, 0.52, 0.45), "MaderaHumeda": (0.33, 0.26, 0.26),
    "CuerdaPantano": (0.72, 0.52, 0.42), "MetalPantano": (0.22, 0.22, 0.26), "LuzPantano": (1.0, 0.80, 0.42),
    "PiedraPantano": (0.40, 0.38, 0.46), "MusgoPantano": (0.48, 0.46, 0.19),
    "CortezaPantano": (0.33, 0.26, 0.24),
    "HojaVioleta": (0.25, 0.20, 0.37), "HojaVioletaLuz": (0.47, 0.39, 0.60), "FollajeVioletaSombra": (0.16, 0.12, 0.20),
    "BarbaMusgo": (0.58, 0.54, 0.42),
    "JuncoPantano": (0.30, 0.42, 0.41), "CabezaJunco": (0.62, 0.36, 0.20),
    "NenufarPantano": (0.50, 0.57, 0.36), "LotoPantano": (0.90, 0.58, 0.72), "LotoClaro": (0.98, 0.84, 0.88),
    "LotoCentro": (0.95, 0.78, 0.30),
    "MascaraPantano": (0.62, 0.49, 0.47), "MascaraTrazo": (0.24, 0.18, 0.20), "OroPantano": (0.80, 0.58, 0.25),
    "RaizVoz": (0.82, 0.72, 0.72),
})


# ================================================================ Piezas de ejemplo


def poste(p, x, z, alto, semilla=0, hondo=1.5, lado=0.25):
    """Poste cuadrado de pasarela: pilote que baja `hondo` por debajo de las tablas, fuste algo torcido, dos
    vueltas de cuerda en la garganta y cabeza en dado con los cantos matados. Cada semilla sale distinto."""
    rng = random.Random(semilla * 53 + 5)
    ix, iz = rng.uniform(-0.035, 0.035), rng.uniform(-0.035, 0.035)
    p.push(x, 0.0, z, yaw=rng.uniform(-14.0, 14.0))
    pts = []
    for (yy, k, ox, oz) in ((-hondo, 0.86, -ix, -iz), (alto - 0.15, 1.0, ix, iz)):
        h = lado / 2 * k
        pts += [(ox + sx * h, yy, oz + sz * h) for sx in (-1, 1) for sz in (-1, 1)]
    p.hull(pts, "MaderaHumeda")
    bloque(p, (ix, alto - 0.08, iz), (lado + 0.05, 0.16, lado + 0.05), "MaderaPantano", bisel=0.035, semilla=semilla)
    for k in range(2):
        y0 = alto - 0.31 + k * 0.05
        p.lathe([(lado * 0.72, y0), (lado * 0.83, y0 + 0.012), (lado * 0.83, y0 + 0.036), (lado * 0.72, y0 + 0.048)],
                "CuerdaPantano", center=(ix, 0.0, iz), segments=4, phase=math.pi / 4, cap=False, smooth=False)
    p.pop()
    return (x + ix, alto - 0.28, z + iz)


def farol_colgante(p, punto):
    """Farol de hierro colgado de `punto`: anilla, tejadillo en pirámide, cuatro montantes, vidrios que
    brillan y base. (El kit del jardín ya tiene uno mejor: `Farol` y `Farol_Pared`.)"""
    x, y, z = punto
    p.sweep([(x, y, z), (x, y - 0.10, z)], [0.012, 0.012], "MetalPantano", segments=5)
    techo = y - 0.10
    p.hull([(x + sx * 0.15, techo - 0.09, z + sz * 0.15) for sx in (-1, 1) for sz in (-1, 1)] + [(x, techo, z)], "MetalPantano")
    p.box(x - 0.095, x + 0.095, techo - 0.31, techo - 0.09, z - 0.095, z + 0.095, "LuzPantano")
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.box(x + sx * 0.105 - 0.016, x + sx * 0.105 + 0.016, techo - 0.32, techo - 0.08,
                  z + sz * 0.105 - 0.016, z + sz * 0.105 + 0.016, "MetalPantano")
    bloque(p, (x, techo - 0.335, z), (0.27, 0.05, 0.27), "MetalPantano", bisel=0.015)


def pasarela(nombre, control, ancho=1.6, semilla=1, postes_cada=2.1, farol_en=None):
    """Tramo de pasarela por unos puntos de control (x, z), con la tabla de arriba en y = 0.

    Lo que la hace parecerse a la pintura y no a una caja larga:
    - una tabla suelta cada 27 cm, atravesada, cada una con su largo, su giro, su altura y su madera;
    - alguna tabla rota que deja ver el larguero;
    - largueros gruesos bajo las puntas de las tablas, que es lo que se ve de canto desde la cámara;
    - postes cuadrados por fuera, torcidos, que bajan al agua como pilotes, con su travesaño;
    - maroma combada de poste a poste y musgo colgando del larguero."""
    p = piece(nombre)
    rng = random.Random(semilla)
    eje = curva([(x, 0.0, z) for (x, z) in control], pasos=12)
    medio = ancho / 2
    paso = 0.27
    maderas = ["MaderaPantano"] * 12 + ["MaderaClara"] * 5 + ["MaderaHumeda"] * 3
    for k, (c, t) in enumerate(recorre(eje, paso)):
        n = Vector((-t.z, 0.0, t.x))
        a = c - n * (medio + rng.uniform(0.0, 0.10)) + t * rng.uniform(-0.02, 0.02)
        b = c + n * (medio + rng.uniform(0.0, 0.10)) + t * rng.uniform(-0.02, 0.02)
        if rng.random() < 0.06:
            b = a.lerp(b, rng.uniform(0.55, 0.8))
        tabla(p, (a.x, a.z), (b.x, b.z), paso - rng.uniform(0.012, 0.03), 0.06, rng.choice(maderas),
              y=-0.06 + rng.uniform(-0.006, 0.006), semilla=semilla * 1000 + k)
    # Largueros: el canto que da a la cámara es la franja oscura bajo las tablas.
    tramos = recorre(eje, 0.8)
    for lado in (-1, 1):
        borde = [c + Vector((-t.z, 0.0, t.x)) * (lado * (medio - 0.02)) for (c, t) in tramos]
        for i in range(len(borde) - 1):
            p.obox((borde[i].x, borde[i].z), (borde[i + 1].x, borde[i + 1].z), 0.16, 0.24, "MaderaHumeda", y0=-0.30)
    # Postes por parejas, travesaño entre los dos y maroma hasta la pareja siguiente.
    atado = {-1: None, 1: None}
    parejas = recorre(eje, postes_cada)
    for k, (c, t) in enumerate(parejas):
        n = Vector((-t.z, 0.0, t.x))
        pies = {}
        for lado in (-1, 1):
            q = c + n * (lado * (medio + 0.18))
            nudo = poste(p, q.x, q.z, 0.62 + rng.uniform(-0.05, 0.06), semilla=semilla * 100 + k * 2 + lado)
            pies[lado] = q
            if atado[lado] is not None:
                maroma(p, atado[lado], nudo, comba=rng.uniform(0.08, 0.16), mat="CuerdaPantano")
            atado[lado] = nudo
        p.obox((pies[-1].x, pies[-1].z), (pies[1].x, pies[1].z), 0.12, 0.16, "MaderaHumeda", y0=-0.44)
    # Musgo que rebosa del larguero, del lado de la cámara y algo del otro.
    for i in range(7):
        c, t = tramos[rng.randrange(1, len(tramos) - 1)]
        n = Vector((-t.z, 0.0, t.x))
        lado = -1 if (n.z > 0) == (i < 5) else 1
        q = c + n * (lado * (medio + 0.06))
        p.push(q.x, -0.05, q.z, yaw=math.degrees(math.atan2(-t.z, t.x)))
        musgo(p, (0.0, 0.0, 0.0), (rng.uniform(0.28, 0.5), 0.07, 0.12), semilla + i, fleco=rng.randint(8, 12),
              largo=rng.uniform(0.16, 0.26), mat="MusgoPantano")
        p.pop()
    if farol_en is not None:
        c, t = parejas[farol_en]
        n = Vector((-t.z, 0.0, t.x))
        q = c + n * (medio + 0.18) + t * 0.5
        bloque(p, (q.x, 0.3, q.z), (0.25, 3.3, 0.25), "MaderaHumeda", bisel=0.02, azar=0.012, semilla=semilla)
        punta = q - n * 0.8
        p.obox((q.x + n.x * 0.22, q.z + n.z * 0.22), (punta.x, punta.z), 0.16, 0.16, "MaderaPantano", y0=1.7)
        p.sweep([(q.x, 1.2, q.z), tuple(q.lerp(punta, 0.7) + ARRIBA * 1.72)], [0.055, 0.055], "MaderaHumeda", segments=4, smooth=False)
        farol_colgante(p, tuple(q.lerp(punta, 0.8) + ARRIBA * 1.7))
    return p


def tablon_suelto(nombre, largo, ancho, semilla, mat="MaderaPantano"):
    """Tabla suelta para que el constructor de Unity las ponga a lo largo de sus curvas. Origen en el centro
    de la cara de arriba; va a lo largo de x."""
    p = piece(nombre)
    tabla(p, (-largo / 2, 0.0), (largo / 2, 0.0), ancho, 0.06, mat, y=-0.06, semilla=semilla)
    return p


def cipres(nombre, semilla=1):
    """Ciprés de pantano como los de la pintura: pie muy abierto y acanalado, tronco que se retuerce, ramas
    gruesas casi tendidas, penachos de frondas violetas por pisos y barbas de musgo que cuelgan."""
    p = piece(nombre)
    rng = random.Random(semilla)
    # Eje del tronco: (altura, x, z, radio).
    cadena = [(-0.4, 0.0, 0.0, 1.0), (0.5, 0.03, 0.0, 0.78), (1.5, 0.10, 0.02, 0.60), (3.0, 0.24, 0.05, 0.50),
              (4.6, 0.22, 0.0, 0.42), (6.0, 0.06, -0.05, 0.34)]

    def eje(y):
        y = min(max(y, cadena[0][0]), cadena[-1][0])
        for (y0, x0, z0, r0), (y1, x1, z1, r1) in zip(cadena, cadena[1:]):
            if y <= y1:
                k = (y - y0) / (y1 - y0)
                return Vector((x0 + (x1 - x0) * k, y, z0 + (z1 - z0) * k)), r0 + (r1 - r0) * k
        return Vector((cadena[-1][1], y, cadena[-1][2])), cadena[-1][3]

    tubo(p, [(x, y, z) for (y, x, z, r) in cadena], [r for (y, x, z, r) in cadena], "CortezaPantano", pasos=3, segmentos=12)
    # Nervios del pie: cordones que nacen lejos, a ras de agua, suben pegados al tronco girando y se funden
    # con él. Son los que dan el pie acanalado; un cono liso no se parece a nada.
    nervios = 9
    for i in range(nervios):
        a = 2.0 * math.pi * (i + rng.uniform(-0.25, 0.25)) / nervios
        lejos = rng.uniform(1.5, 2.3)
        vuelta = rng.uniform(0.3, 0.55)
        pts, radios = [], []
        for (y, k, r) in ((-0.35, 1.0, 0.07), (0.05, 0.72, 0.17), (0.6, 0.40, 0.24), (1.5, 0.16, 0.22), (2.6, 0.03, 0.16),
                          (3.8, -0.06, 0.10)):
            c, rt = eje(max(y, 0.0))
            dist = rt + (lejos - rt) * k
            ang = a + vuelta * (y / 3.8)
            pts.append((c.x + dist * math.cos(ang), y, c.z + dist * math.sin(ang)))
            radios.append(r)
        tubo(p, pts, radios, "CortezaPantano", pasos=3, segmentos=7)
    # Musgo en el pie, del lado de la cámara.
    for i in range(5):
        a = math.radians(rng.uniform(200.0, 340.0))
        y = rng.uniform(0.45, 1.5)
        c, rt = eje(y)
        musgo(p, (c.x + (rt + 0.3) * math.cos(a), y, c.z + (rt + 0.3) * math.sin(a)), (0.32, 0.13, 0.2), semilla + i,
              fleco=6, largo=0.3, mat="MusgoPantano")
    # Ramas gruesas casi tendidas, y el tronco que se abre arriba.
    ramas = []
    for (y0, grados, largo, sube, grueso) in ((4.2, 200.0, 4.4, 0.9, 0.26), (4.9, 20.0, 4.0, 1.0, 0.24), (5.5, 110.0, 3.1, 1.3, 0.2),
                                              (5.8, 290.0, 3.4, 1.2, 0.2), (6.0, 70.0, 1.5, 2.3, 0.26), (6.0, 235.0, 1.8, 2.0, 0.26),
                                              (6.0, 150.0, 0.7, 2.9, 0.22)):
        a = math.radians(grados + rng.uniform(-12.0, 12.0))
        c, rt = eje(y0)
        d = Vector((math.cos(a), 0.0, math.sin(a)))
        pts = [tuple(c), tuple(c + d * (largo * 0.3) + ARRIBA * (sube * 0.55)), tuple(c + d * (largo * 0.65) + ARRIBA * (sube * 0.95)),
               tuple(c + d * largo + ARRIBA * (sube * 0.8))]
        ramas.append(tubo(p, pts, [rt * 0.7, grueso, grueso * 0.66, 0.06], "CortezaPantano", pasos=5, segmentos=7))
    # Penachos: dos por rama (a media rama y en la punta).
    k = 0
    for linea in ramas:
        for (t, radio) in ((0.55, 1.35), (1.0, 1.7)):
            q = Vector(linea[min(int(t * (len(linea) - 1)), len(linea) - 1)])
            penacho(p, tuple(q + ARRIBA * 0.25), radio * rng.uniform(0.85, 1.1), semilla * 10 + k)
            for _ in range(2):
                fuera = Vector((rng.uniform(-1.0, 1.0), 0.0, rng.uniform(-1.0, 0.2))) * (radio * 0.55)
                barba(p, tuple(q + fuera - ARRIBA * 0.45), rng.uniform(1.4, 2.4), semilla * 77 + k * 3 + _)
            k += 1
    # Barbas de musgo colgando de las ramas tendidas (las cuatro primeras).
    for linea in ramas[:4]:
        for i in range(4, len(linea), 3):
            q = Vector(linea[i]) - ARRIBA * 0.12
            barba(p, tuple(q), rng.uniform(1.5, 2.8), semilla * 31 + k, tiras=6)
            k += 1
    # Raíz blanca (una de las «raíces que llevan voces»): sale del pie y repta con codos.
    tubo(p, [(0.75, 0.5, -0.55), (1.0, 0.15, -1.0), (1.5, -0.05, -1.25), (2.0, 0.05, -1.05), (2.6, -0.1, -1.4), (3.1, -0.3, -1.3)],
         [0.11, 0.1, 0.085, 0.07, 0.05, 0.02], "RaizVoz", pasos=4, segmentos=7)
    tubo(p, [(1.5, -0.05, -1.25), (1.7, -0.02, -1.7), (2.2, -0.12, -1.95), (2.5, -0.3, -2.3)], [0.07, 0.06, 0.045, 0.015], "RaizVoz",
         pasos=4, segmentos=6)
    return p


def penacho(p, centro, radio, semilla, frondas=20):
    """Penacho de frondas violetas: núcleo oscuro achatado y dos pisos de frondas en abanico; las de arriba,
    casi tendidas y claras; las de abajo caen y son oscuras. Todas con la normal de una misma bola."""
    rng = random.Random(semilla)
    c = Vector(centro)
    elipsoide(p, centro, (radio * 0.55, radio * 0.26, radio * 0.55), "FollajeVioletaSombra", semilla=semilla, relieve=0.25, subdiv=1)
    luz = tuple(c - ARRIBA * (radio * 0.55))
    for i in range(frondas):
        a = 2.0 * math.pi * (i + rng.uniform(-0.35, 0.35)) / frondas
        d = Vector((math.cos(a), 0.0, math.sin(a)))
        if i % 2 == 0:
            base = c + d * (radio * 0.1) + ARRIBA * (radio * 0.2)
            hacia = (d + ARRIBA * rng.uniform(0.15, 0.45)).normalized()
            largo = radio * rng.uniform(0.85, 1.1)
            fronda(p, base, hacia, largo, largo * 0.95, rng.uniform(0.2, 0.45), "HojaVioletaLuz" if rng.random() < 0.8 else "HojaVioleta", luz)
        else:
            base = c + d * (radio * 0.3) - ARRIBA * (radio * 0.02)
            hacia = (d - ARRIBA * rng.uniform(0.0, 0.25)).normalized()
            largo = radio * rng.uniform(0.8, 1.05)
            fronda(p, base, hacia, largo, largo * 0.95, rng.uniform(0.5, 0.8), "HojaVioleta", luz)


def barba(p, arriba, largo, semilla, tiras=5, ancho=0.3):
    """Barba de musgo: unas tiras estrechas y desiguales que cuelgan de un punto de la rama. Sus normales
    miran hacia la cámara y hacia arriba, estén giradas como estén: así no salen unas claras y otras negras."""
    rng = random.Random(semilla)
    for k in range(tiras):
        a = rng.uniform(0.0, math.pi)
        lado = Vector((math.cos(a), 0.0, math.sin(a)))
        top = Vector(arriba) + lado * rng.uniform(-0.18, 0.18) + Vector((-lado.z, 0.0, lado.x)) * rng.uniform(-0.08, 0.08)
        cae = largo * rng.uniform(0.5, 1.0)
        w = ancho * rng.uniform(0.55, 1.0) / 2
        n = 4
        verts, caras = [], []
        for j in range(n + 1):
            t = j / n
            centro = top - ARRIBA * (cae * t) + lado * (0.05 * math.sin(t * 4.0 + k))
            if j == n:
                verts.append(tuple(centro))
            else:
                wj = w * (1.0 - 0.7 * t) * (1.0 + 0.3 * math.sin(j * 2.1 + k))
                verts += [tuple(centro - lado * wj), tuple(centro + lado * wj)]
        for j in range(n - 1):
            caras.append([2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2])
        caras.append([2 * (n - 1), 2 * (n - 1) + 1, 2 * n])
        lamina(p, verts, caras, "BarbaMusgo", tuple(top + Vector((0.0, -0.4 * cae, 1.0))), normal_up=0.3)


def rodillas(nombre, semilla):
    """Rodillas de ciprés: conos acanalados que asoman del agua, de tres alturas."""
    p = piece(nombre)
    rng = random.Random(semilla)
    for (x, z, alto) in ((0.0, 0.0, 1.25), (0.62, -0.25, 0.85), (-0.5, -0.35, 0.55)):
        vence = Vector((rng.uniform(-0.1, 0.1), 0.0, rng.uniform(-0.1, 0.1)))
        base = Vector((x, -0.4, z))
        punta = Vector((x, alto, z)) + vence
        tubo(p, [tuple(base), tuple(base.lerp(punta, 0.5) + vence * 0.2), tuple(punta)], [0.3 * alto ** 0.5, 0.17 * alto ** 0.5, 0.04],
             "CortezaPantano", pasos=4, segmentos=9)
        for i in range(5):
            a = 2.0 * math.pi * (i + rng.uniform(-0.2, 0.2)) / 5
            d = Vector((math.cos(a), 0.0, math.sin(a)))
            tubo(p, [tuple(base + d * (0.4 * alto ** 0.5)), tuple(base.lerp(punta, 0.35) + d * (0.2 * alto ** 0.5)),
                     tuple(base.lerp(punta, 0.75) + d * 0.04)], [0.08, 0.065, 0.02], "CortezaPantano", pasos=3, segmentos=5)
    return p


def juncos(nombre, semilla, tallos=11, radio=0.55):
    """Mata de espadañas: tallos finos con su cabeza parda en forma de puro y hojas largas que se abren."""
    p = piece(nombre)
    rng = random.Random(semilla)
    luz = (0.0, 0.4, 0.0)
    for i in range(tallos):
        a = rng.uniform(0.0, 2.0 * math.pi)
        r = radio * math.sqrt(rng.random())
        base = Vector((r * math.cos(a), -0.35, r * math.sin(a)))
        alto = rng.uniform(1.1, 1.9)
        vence = Vector((rng.uniform(-0.12, 0.12), 0.0, rng.uniform(-0.12, 0.12)))
        punta = base + ARRIBA * (alto + 0.35) + vence * alto
        medio = base.lerp(punta, 0.5) + vence * 0.1
        p.sweep([tuple(base), tuple(medio), tuple(punta)], [0.014, 0.012, 0.004], "JuncoPantano", segments=4, smooth=False)
        if i % 3 != 2:
            d = (punta - medio).normalized()
            c0 = punta - d * 0.42
            p.sweep([tuple(c0), tuple(c0 + d * 0.035), tuple(c0 + d * 0.24), tuple(c0 + d * 0.275)], [0.012, 0.042, 0.042, 0.012],
                    "CabezaJunco", segments=7, smooth=True)
        for _ in range(2):
            b = rng.uniform(0.0, 2.0 * math.pi)
            brizna(p, base, (math.cos(b), 0.0, math.sin(b)), alto * rng.uniform(0.75, 1.1) + 0.35, 0.05, "JuncoPantano", luz,
                   arco=rng.uniform(0.2, 0.5))
    return p


PETALO = [(0.0, 0.0), (0.26, 0.28), (0.30, 0.6), (0.0, 1.0), (-0.30, 0.6), (-0.26, 0.28)]


def nenufares(nombre, semilla):
    """Hojas de nenúfar con su muesca y un loto de dos coronas de pétalos. Origen en la lámina de agua."""
    p = piece(nombre)
    rng = random.Random(semilla)
    for (x, z, r) in ((0.0, 0.0, 0.34), (0.62, 0.18, 0.27), (-0.5, 0.36, 0.3), (0.25, -0.52, 0.24), (-0.38, -0.3, 0.2)):
        giro = rng.uniform(0.0, 2.0 * math.pi)
        a0, a1 = giro + math.radians(15.0), giro + 2.0 * math.pi - math.radians(15.0)
        verts = [(x, 0.012, z)]
        n = 14
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            rr = r * (1.0 + 0.05 * math.sin(3.0 * a + semilla))
            verts.append((x + rr * math.cos(a), 0.01, z + rr * math.sin(a)))
        lamina(p, verts, [[0, i + 1, i + 2] for i in range(n)], "NenufarPantano", (x, -1.5, z))
    # Loto: corona de fuera abierta, corona de dentro casi cerrada y botón.
    cx, cz = 0.62, 0.18
    for (cuantos, grados, tam, mat, fase) in ((8, 55.0, 0.2, "LotoPantano", 0.0), (6, 22.0, 0.16, "LotoClaro", 0.4)):
        for i in range(cuantos):
            a = 2.0 * math.pi * i / cuantos + fase
            d = Vector((math.cos(a), 0.0, math.sin(a)))
            th = math.radians(grados)
            punta = d * math.sin(th) + ARRIBA * math.cos(th)
            mira = -d * math.cos(th) + ARRIBA * math.sin(th)
            base = Vector((cx, 0.03, cz)) + d * 0.02
            leaf(p, tuple(base + punta * (0.45 * tam)), tuple(mira), tuple(punta), tam, mat, outline=PETALO,
                 normal_center=(cx, -0.25, cz), normal_up=0.3)
    elipsoide(p, (cx, 0.07, cz), 0.03, "LotoCentro", subdiv=1)
    return p


def roca_musgo(nombre, semilla):
    """Peñasco del pantano: bloques angulosos apilados (no una bola) con cojines de musgo que rebosan."""
    p = piece(nombre)
    for i, (c, tam, giro) in enumerate((((0.0, 0.35, 0.0), (1.3, 1.0, 1.0), 8.0), ((0.75, 0.2, -0.25), (0.8, 0.7, 0.7), -20.0),
                                        ((-0.6, 0.15, -0.35), (0.7, 0.55, 0.6), 30.0), ((0.1, 0.1, -0.6), (0.6, 0.4, 0.5), 12.0))):
        bloque(p, c, tam, "PiedraPantano", bisel=0.10, azar=0.09, semilla=semilla + i, giro=giro)
    musgo(p, (0.0, 0.86, 0.0), (0.74, 0.14, 0.58), semilla, fleco=14, largo=0.34, mat="MusgoPantano")
    musgo(p, (0.75, 0.57, -0.25), (0.46, 0.09, 0.4), semilla + 1, fleco=9, largo=0.26, mat="MusgoPantano")
    return p


def mascara(nombre="Ej_Mascara"):
    """Máscara de piedra del Coro del Lodo (2,2 m de alto, mira a −z). Se modela con barro: elipsoides y tubos
    que se solapan (óvalo, mandíbula, frente, cejas, párpados, pómulos, nariz, labios, barbilla) y `fundir`
    los convierte en una sola talla. Los ojos cerrados, la boca y el oro son trazos de malla sobre la piel."""
    p = piece(nombre)
    b = Piece("_barro")

    def e(c, r):
        elipsoide(b, c, r, "MascaraPantano", subdiv=3)

    e((0.0, 1.25, 0.05), (0.64, 0.98, 0.30))     # óvalo de la cara
    e((0.0, 0.52, 0.02), (0.40, 0.56, 0.26))     # mandíbula, que se estrecha
    e((0.0, 1.62, 0.0), (0.60, 0.52, 0.30))      # frente abombada
    e((0.0, 1.12, -0.33), (0.075, 0.27, 0.10))   # caballete
    e((0.0, 0.93, -0.38), (0.10, 0.085, 0.10))   # punta de la nariz
    e((0.0, 0.585, -0.26), (0.14, 0.045, 0.07))  # labio de abajo
    e((0.0, 0.36, -0.20), (0.17, 0.14, 0.12))    # barbilla
    for s in (-1, 1):
        tubo(b, [(s * 0.07, 1.36, -0.30), (s * 0.30, 1.42, -0.31), (s * 0.56, 1.30, -0.20)], [0.05, 0.065, 0.03], "MascaraPantano",
             pasos=4, segmentos=8)                                    # ceja
        e((s * 0.31, 1.20, -0.25), (0.20, 0.085, 0.075))              # párpado de arriba
        e((s * 0.31, 1.12, -0.235), (0.18, 0.05, 0.06))               # párpado de abajo
        e((s * 0.33, 0.90, -0.15), (0.17, 0.20, 0.12))                # pómulo
        e((s * 0.105, 0.90, -0.33), (0.07, 0.06, 0.07))               # aleta de la nariz
        e((s * 0.07, 0.655, -0.27), (0.11, 0.04, 0.07))               # labio de arriba, en dos lóbulos
    arbol = fundir(p, b, "MascaraPantano", voxel=0.028, suavizado=3, triangulos=5000)
    for s in (-1, 1):
        trazo(p, arbol, [(s * (0.14 + 0.34 * t), 1.158 - 0.035 * math.sin(math.pi * t)) for t in (0.0, 0.25, 0.5, 0.75, 1.0)], 0.024,
              "MascaraTrazo")                                         # ojo cerrado
        trazo(p, arbol, [(s * (0.14 + 0.10 * t), 1.52 + 0.46 * t) for t in (0.0, 0.5, 1.0)], 0.02, "OroPantano")   # oro de la frente
        trazo(p, arbol, [(s * 0.50, 1.04), (s * 0.44, 0.86), (s * 0.33, 0.72)], 0.018, "OroPantano")              # oro del pómulo
    trazo(p, arbol, [(-0.17, 0.628), (0.0, 0.616), (0.17, 0.628)], 0.02, "MascaraTrazo")                         # boca
    trazo(p, arbol, [(0.0, 1.46), (0.0, 1.78), (0.0, 2.08)], 0.022, "OroPantano")                                 # oro central
    return p


pasarela("Ej_Pasarela", [(-4.6, -1.3), (-2.3, -0.3), (0.0, 0.9), (2.4, 0.6), (4.7, -0.9)], semilla=3, farol_en=2)
tablon_suelto("Ej_Tablon_A", 1.75, 0.25, 1)
tablon_suelto("Ej_Tablon_B", 1.68, 0.24, 2, "MaderaClara")
tablon_suelto("Ej_Tablon_C", 1.82, 0.26, 3, "MaderaHumeda")
cipres("Ej_Cipres", 3)
rodillas("Ej_Rodillas", 5)
juncos("Ej_Juncos", 2)
nenufares("Ej_Nenufares", 4)
roca_musgo("Ej_Roca_Musgo", 6)
mascara()

# El fondo de la vista es el color del agua del pantano: las siluetas se juzgan sobre su fondo real.
termina(collection_name="EjemplosPantano", fondo=(0.16, 0.27, 0.30))
