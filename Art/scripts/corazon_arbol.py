"""Kit «árbol» del Corazón Blanco: el Corazón Blanco v4, ronda 6 (El bosque de los olvidados).

La pintura es `Art/Regions/conceptos-v1/07-corazon-blanco-v2.png` (recortes `det-arbol*.jpg` en
`Art/CorazonBlanco/region/referencia/`); el plano, `Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md` (§4.7, §8.6, §9).
Las rondas 1 y 2 están en `Art/CorazonBlanco/region/respaldo/`: perseguían cifras (silueta, número de racimos) y daban una
cúpula lisa de confeti sobre un tronco pálido. Esta parte de lo que hace que el árbol pintado sea ese árbol:

1. **La copa son pisos.** Almohadillas de follaje anchas y planas, en repisas a distintas alturas, que se escalonan hacia
   fuera y hacia abajo. Las del frente y las del contorno están **medidas una a una sobre la pintura** (`ALMOHADILLAS`:
   píxel del centro, ancho y alto) y se llevan a metros con la cámara de la pintura: cada una va donde su rayo corta la
   envolvente de la copa (`sitio_pintado`). Las del dorso, que la pintura no enseña, siguen los mismos pisos
   (`almohadillas_del_dorso`), y bajo los pisos altos hay una segunda capa (`almohadillas_de_dentro`). En el frente
   bajo no hay ninguna: es la boca por la que se ven la cruz, los brazos y la luz.
2. **Hojas grandes en estrella** (0,45–0,9 m, cinco a siete puntas), tendidas en dos capas: `corazon_flor.almohadilla`.
3. **Las ramas se ven.** Los brazos están medidos sobre la pintura (`BRAZOS`, con `M(px, py, fondo)`) y sostienen los
   pisos; las horquillas llevan madera a menos de 1,7 m de cada almohadilla, que cuelga de una ramilla corta.
4. **La luz sale de dentro**: almohadillas blancas rosadas por arriba, con el lila solo en hojas del borde, y doradas y
   emisivas por abajo; volúmenes emisivos en la cruz y entre los pisos (`Corazon_Arbol_Luz`); la corteza que mira a
   esa luz, en `CortezaLuz`.
5. **Tronco macizo de cordones**: una columna de corteza de 3,6 m de ancho de la que asoman veintidós costillas
   (cordones de sección oval con los flancos en `CortezaSombra`: las grietas oscuras). Cada cordón nace de una raíz,
   sube girando 40° hasta la cintura y, por encima de la cruz, el tronco se parte en dos ramas madre que se afilan
   hacia sus guías, con la luz entre las dos. La grieta encendida se abre entre dos cordones del frente; las vetas
   doradas corren por los surcos. El hueco del Conservador (mismo sitio y tamaño del plano) es un rincón oscuro
   entre raíces, no un arco.
6. **Falda de raíces**: cada cordón baja de la cintura hasta su punta sobre una campana maciza, con una raicilla fina
   entre cada dos; la base se abre en cono (±4 m a los lados) con las raíces una a una.

Ronda 4 (vista en Unity): con el sombreado de tinta plana del juego la mitad alta de la copa se fundía en una masa
pálida. Ahora cada almohadilla lleva un faldón de hojas en `FlorSombra` bajo el borde (la sombra va en el color,
porque las luces de dentro alumbran ese faldón desde abajo), las vecinas suben o bajan un cuarto de metro, crecen
menos, las de dentro van enteras en sombra y hay ramas pardas a la vista entre los pisos (`RAMAS_A_LA_VISTA`).

Ronda 5 (color medido en 10 puntos contra la pintura): el tono de las almohadillas castiga más la altura (`_tono`: la cima
blanca lila, sin crema ni filo dorado); las ramas y ramillas entre pisos van en `CortezaMedia` (pardo medio, no negras); el
hombro de cada cordón del tronco (30–47°) en `CortezaMedia` (`MEDIA_DESDE`, antes ninguna cara caía ahí); y los volúmenes de
luz con menos relieve (en Unity son resplandor, `Shaders/LuzCorazon.shader`). En `corazon_flor.py`, puntas lila en las hojas
de arriba de las almohadillas lejos de la luz y más crema junto a la cruz. Escena: `arbol_v4_ronda5.blend`.

Ronda 6 (2026-11-25): la copa deja de ser láminas de hojas grandes. Cada almohadilla es una mata de «manos» de flor en
gradas (`corazon_flor.mata_flor`: palma ancha y cinco a siete dedos romos de 0,5–0,67 m, pocas y grandes, de cara hacia su
lado de la mata), sobre un tambor en sombra. Mismos sitios, mismas ramas y misma envolvente que la ronda 5 (las 57 medidas
en la pintura, las del dorso y las de dentro), con el fondo de cada una vuelto a sacar de su alto pintado (`medidas_mata`).
El tono va por mata según su distancia a la luz (`_zona`): cálidas (faldón dorado) junto a la cruz y en la mitad baja de
delante, frías (lila) en el borde de fuera, templadas (blancas rosadas) en lo demás. El tronco, las raíces, la grieta, la
enredadera y los volúmenes de luz no cambian. Prototipo y comparaciones: `Art/scripts/corazon_copa_prototipo.py` y
`Art/CorazonBlanco/region/arbol/prototipo-ronda6/`. Respaldo de la ronda 5: `respaldo/*_ronda5.*`. Escena:
`arbol_v4_ronda6.blend`.

Del generador del usuario (`Art/scripts/arbol_central_detallado_v3.py`, que no se toca) siguen aquí `spline`, `Mesh` →
`Malla`, `bark_segments` y `sap_ribbon` (los goterones de savia).

Piezas (§8.6, solo LOD0): Corazon_Arbol_Tronco, _Copa_O, _Copa_C, _Copa_E, _Luz, _Grieta, _Enredadera y
_Raices_Fondo. Origen en el centro del pie del tronco y el hueco hacia −z; en la escena, giro 0 en (0, 0, +7,2).

    ~/blender/blender --background --factory-startup --python Art/scripts/corazon_arbol.py -- \\
        Art/CorazonBlanco/region/arbol_v4_ronda6.blend Art/CorazonBlanco/region/fbx/Corazon_Arbol.fbx \\
        [vista.png [prefijos [vista]]]

Variables de entorno:
- `ARBOL_ETAPA=estructura`: las almohadillas como bultos simples (sin hojas), para superponer a la pintura antes de
  detallar.
- `ARBOL_VISTAS=<carpeta>`: saca además, con Eevee y la luz encendida, la vista con la cámara de la pintura y la vuelta
  (cuatro lados a la altura del gato, desde debajo de la copa y con la cámara de juego). Con `ARBOL_SOLO_PINTURA=1`,
  solo la primera.

Marco de trabajo (el del generador del usuario, Z arriba): P = (x este, y norte, alto), en metros y relativo al origen
del árbol; el frente es −y. A las piezas se pasa con `a_unity` / `a_blender`.
"""

import math
import os
import random
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from kit_formas import *  # noqa: E402,F401,F403
from corazon_flor import RADIO_MANO, mata_flor, srgb  # noqa: E402

# Claves de material (color medido en la pintura, en sRGB; MATERIALS los guarda lineales y solo valen para la vista
# previa: los del juego los pone la tabla del constructor).
MATERIALS.update({
    "CortezaBlanca": srgb(206, 176, 172),   # el lomo de cada cordón: beige lila claro, (200, 162, 162)…(215, 195, 190)
    "CortezaMedia": srgb(158, 124, 132),    # NUEVA (ronda 3): hombros de los cordones, núcleo y panza de los brazos, (144, 114, 113)
    "CortezaSombra": srgb(88, 64, 84),      # flancos de los cordones (las grietas oscuras) y el rincón del Conservador
    "CortezaLuz": srgb(236, 190, 146),      # NUEVA (ronda 3): corteza encendida por la luz de dentro (208, 159, 135)…(236, 181, 138)
    "RaizOscura": srgb(70, 52, 62),         # enredadera
    "FlorBlanca": srgb(242, 230, 234),      # dos caras: arriba de las almohadillas, (234, 206, 217)…(252, 250, 242)
    "FlorLila": srgb(203, 183, 238),        # dos caras: borde y pisos de fuera, (185, 164, 212)…(218, 204, 246)
    "FlorCalida": srgb(255, 246, 218),      # dos caras, algo emisiva: almohadillas de junto a la cruz
    "FlorDorada": srgb(248, 214, 150),      # NUEVA (ronda 3): dos caras, emisiva: la cara de abajo, (244, 225, 183)…(245, 202, 166)
    "FlorSombra": srgb(150, 118, 134),        # NUEVA (ronda 4): dos caras, no brilla: el faldón en sombra de cada almohadilla
    "SaviaLuz": srgb(240, 200, 120),        # emisivo: grieta, vetas y motas
    "ArbolLuz": srgb(255, 230, 170),        # emisivo: volúmenes de luz de la copa y núcleo de la grieta
})

SITIO = (0.0, 0.0, 7.2)          # dónde va el origen del árbol en la escena (Unity x, y, z), giro 0
ESCENA_Z = SITIO[2]
ETAPA = os.environ.get("ARBOL_ETAPA", "detalle")


def P(x, z, h):
    return Vector((x, z, h))


def a_unity(v):
    """Marco P (x, y norte, alto) → Unity (x, alto, z)."""
    return (v[0], v[2], v[1])


def a_blender(v):
    """Marco P → coordenadas de Blender del kit (lo mismo que U(*a_unity(v)))."""
    return Vector((-v[0], -v[1], v[2]))


def _suave(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------- la cámara de la pintura (§1 del plano)

PINTURA = dict(F=5899.0, H0=-1666.0, ALTURA=53.03, CAM_X=-0.17, CAM_Z=-144.16, ANCHO=1536, ALTO=1024)


def de_pintura(px, py, y):
    """Punto P que la pintura dibuja en el píxel (px, py) si está `y` metros al norte del tronco. Un metro de fondo
    mal supuesto mueve la altura 0,31 m: por eso cada medida lleva su fondo."""
    d = y + ESCENA_Z - PINTURA["CAM_Z"]
    return P((px - PINTURA["ANCHO"] / 2.0) * d / PINTURA["F"] + PINTURA["CAM_X"] - SITIO[0], y,
             PINTURA["ALTURA"] - (py - PINTURA["H0"]) * d / PINTURA["F"])


def a_pintura(q):
    """Píxel de la pintura en el que cae un punto P."""
    d = q[1] + ESCENA_Z - PINTURA["CAM_Z"]
    return (PINTURA["ANCHO"] / 2.0 + (q[0] + SITIO[0] - PINTURA["CAM_X"]) * PINTURA["F"] / d,
            PINTURA["F"] * (PINTURA["ALTURA"] - q[2]) / d + PINTURA["H0"])


def M(px, py, y=0.0):
    """Medida sobre la pintura: el píxel y el fondo que se le supone (metros al norte del eje del tronco)."""
    return de_pintura(px, py, y)


# ---------------------------------------------------------------- lo que el árbol no puede pisar (§4.7)
# En el marco P, relativo al tronco (escena z − 7,2).

GRADA_C, GRADA_R = (0.0, 0.6 - ESCENA_Z), 3.3
ZONAS = [(-4.32, 6.18 - ESCENA_Z), (4.92, 6.04 - ESCENA_Z)]
ZONA_R = 0.75 + 0.5
FAROLES = [(zx + sx * 0.72, zz + sz * 0.72) for (zx, zz) in ZONAS for sx in (-1, 1) for sz in (-1, 1)]
FAROL_R = 0.24 + 0.5
NACIMIENTOS = [(-1.9, 4.7 - ESCENA_Z), (2.4, 4.4 - ESCENA_Z), (2.0, 4.0 - ESCENA_Z)]
NACIMIENTO_R = 0.45
CONDUCTOS = [[(-1.9, 4.7), (-3.0, 3.5), (-4.1, 2.6)], [(2.4, 4.4), (3.8, 3.3), (5.2, 2.3)],
             [(2.0, 4.0), (2.8, 1.7), (3.2, -0.1)]]
CONDUCTOS = [[(x, z - ESCENA_Z) for (x, z) in c] for c in CONDUCTOS]
NICHOS = [((-7.87, 2.56 - ESCENA_Z), -27.0), ((8.30, 2.70 - ESCENA_Z), 27.0)]
CONSERVADOR = ((1.0, 3.5 - ESCENA_Z), 3.8)     # sitio y alto de la cabeza con las astas (+0,3 de peana)
HUECO = (P(1.6, -2.35, 1.5), (0.92, 1.0, 1.25))  # centro y semiejes del vaciado basal (1,8 × 2,0 × 2,5)


def _dist_segmento(px, py, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy + 1e-9)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def choques(nombre, pts, anchos, dentro_del_anillo=True, avisa=True):
    """Lo que pisa una raíz (puntos P y semiancho de cada uno): gradas, zonas, faroles, nacimientos y conductos,
    nichos, el Conservador y, si es del tronco, el borde de lo pisable (r 9,5)."""
    vistos = {}
    for q, w in zip(pts, anchos):
        if q.z - w * 0.7 > 0.75:
            continue
        x, y = q.x, q.y
        d = math.hypot(x - GRADA_C[0], y - GRADA_C[1])
        if d < GRADA_R + w * 0.4:
            vistos.setdefault("grada 1", d - GRADA_R)
        for i, (zx, zy) in enumerate(ZONAS):
            d = math.hypot(x - zx, y - zy)
            if d < ZONA_R + w:
                vistos.setdefault(f"zona {'NO' if i == 0 else 'NE'}", d - ZONA_R - w)
        for (fx, fy) in FAROLES:
            d = math.hypot(x - fx, y - fy)
            if d < FAROL_R + w:
                vistos.setdefault(f"farol ({fx:.1f}, {fy:.1f})", d - FAROL_R - w)
        for (nx, ny) in NACIMIENTOS:
            d = math.hypot(x - nx, y - ny)
            if d < NACIMIENTO_R + w:
                vistos.setdefault(f"nacimiento ({nx:.1f}, {ny:.1f})", d - NACIMIENTO_R - w)
        if q.z < 0.6:
            for k, c in enumerate(CONDUCTOS):
                for a, b in zip(c, c[1:]):
                    d = _dist_segmento(x, y, a, b)
                    if d < 0.25 + w and math.hypot(x - c[0][0], y - c[0][1]) > 0.3:
                        vistos.setdefault(f"conducto {('NO', 'NE', 'S')[k]}", d - 0.25 - w)
        for (nc, giro) in NICHOS:
            g = math.radians(giro)
            lx = (x - nc[0]) * math.cos(g) - (y - nc[1]) * math.sin(g)
            ly = (x - nc[0]) * math.sin(g) + (y - nc[1]) * math.cos(g)
            if abs(lx) < 1.1 + w + 0.3 and -1.6 - w < ly < 1.0 + w + 0.3:
                vistos.setdefault("nicho", 0.0)
        (cx, cy), alto = CONSERVADOR
        if abs(x - cx) < 1.5 + w and abs(y - cy) < 0.45 + w and q.z - w < alto:
            vistos.setdefault("Conservador", 0.0)
        if dentro_del_anillo and math.hypot(x, y + ESCENA_Z) + w > 9.5:
            vistos.setdefault("muro (r 9,5)", math.hypot(x, y + ESCENA_Z) + w - 9.5)
    if avisa:
        for k, v in vistos.items():
            print(f"[choque] {nombre}: {k} ({v:+.2f} m)")
    return vistos


# ---------------------------------------------------------------- el esqueleto del usuario (copiado y adaptado)


def spline(points, steps=12):
    """Del generador del usuario: Catmull-Rom por los puntos de control."""
    p = [Vector(x) for x in points]
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        for j in range(steps):
            t = j / steps
            out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t * t * t))
    out.append(p[-1])
    return out


class Malla:
    """El `Mesh` del generador del usuario: vértices y caras en el marco P, con la clave de material de cada cara."""

    def __init__(self):
        self.v = []
        self.f = []
        self.m = []

    def geometry(self, vertices, faces, mat="CortezaBlanca"):
        n = len(self.v)
        self.v.extend(tuple(v) for v in vertices)
        self.f.extend(tuple(n + i for i in face) for face in faces)
        self.m.extend([mat] * len(faces) if isinstance(mat, str) else mat)

    def tube(self, points, radii, sides=12, flutes=0, caps=True, mat="CortezaBlanca"):
        pts = [Vector(p) for p in points]
        verts, faces = [], []
        prev = Vector((1, 0, 0))
        for i, p in enumerate(pts):
            tangent = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = prev - tangent * prev.dot(tangent)
            if u.length < .01:
                u = Vector((0, 1, 0)) - tangent * tangent.y
            u.normalize()
            v = tangent.cross(u).normalized()
            prev = u
            t = i / max(1, len(pts) - 1)
            for j in range(sides):
                a = 2 * math.pi * j / sides
                r = radii[i] * (1 + flutes * (.65 * math.sin(7 * a + t * .9) + .35 * math.sin(11 * a - t * .5)))
                verts.append(p + (math.cos(a) * u + math.sin(a) * v) * r)
        for i in range(len(pts) - 1):
            for j in range(sides):
                faces.append((i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j))
        if caps:
            faces.extend([tuple(reversed(range(sides))), tuple((len(pts) - 1) * sides + j for j in range(sides))])
        self.geometry(verts, faces, mat)

    def branch(self, controls, r0, r1, sides=12, steps=10, flutes=.05, mat="CortezaBlanca"):
        pts = spline(controls, steps)
        radii = [r1 + (r0 - r1) * (1 - i / (len(pts) - 1)) ** 1.25 for i in range(len(pts))]
        self.tube(pts, radii, sides, flutes, mat=mat)
        return pts, radii


def bark_segments(bvh, points, radii):
    """Del usuario: no unir saltos de la proyección ni cruzar huecos entre bifurcaciones."""
    chunk, sizes = [], []
    for p, r in zip(points, radii):
        if chunk:
            previous = chunk[-1]
            separated = (p - previous).length > .34
            if not separated:
                for u in (.25, .5, .75):
                    hit, normal, face, dist = bvh.find_nearest(previous.lerp(p, u))
                    if hit is None or dist > .06:
                        separated = True
                        break
            if separated:
                if len(chunk) > 2:
                    yield chunk, sizes
                chunk, sizes = [], []
        chunk.append(p)
        sizes.append(r)
    if len(chunk) > 2:
        yield chunk, sizes


def sap_ribbon(bvh, points, widths, verts, faces, mats, mat):
    """Del usuario: savia plana encajada en la corteza, en lugar de varillas luminosas."""
    for pts, rr in bark_segments(bvh, points, widths):
        base = len(verts)
        for i, (p, w) in enumerate(zip(pts, rr)):
            hit, n, face, dist = bvh.find_nearest(p)
            tangent = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = n.cross(tangent).normalized()
            verts.extend([p - side * w, p + n * .012, p + side * w])
        for i in range(len(pts) - 1):
            a = base + i * 3
            b = a + 3
            faces.extend([(a, b, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2)])
            mats.extend([mat, mat])


def a_pieza(p, verts, caras, mat, liso=True, mats=None):
    """Mete en la pieza una malla del marco P (giro de 180° sobre la vertical: no invierte las caras)."""
    vs = [p.bm.verts.new(a_blender(v)) for v in verts]
    for k, f in enumerate(caras):
        try:
            cara = p.bm.faces.new([vs[i] for i in f])
        except ValueError:
            continue
        cara.material_index = p.slot(mats[k] if mats else mat)
        cara.smooth = liso


def bvh_de(verts, caras):
    return BVHTree.FromPolygons([Vector(v) for v in verts], [tuple(f) for f in caras])


# ---------------------------------------------------------------- tronco de cordones, cruz, brazos y falda de raíces
#
# Medido en la pintura (rejilla a 4× del recorte 370x270+600+170; el tronco está en x = 0, a 38,97 px/m):
# - a 2,6 m de alto el tronco va del píxel 699 al 815 (3,0 m, centrado en x = −0,45); a 2,1 m, del 685 al 857 (4,4 m)
#   y a 3,1 m, con los arranques de los brazos, del 705 al 850 (3,7 m): una columna gruesa, no una cintura fina;
# - a 1,3 m el borde izquierdo está en el 662 (x = −2,9) y el derecho en el 882 (x = +2,8);
# - a ras de suelo la falda llega al 625 (x = −3,8) y al 945 (x = +4,4): campana cóncava, no cilindro;
# - la grieta encendida, en el píxel 757–766 (x = −0,4), de la fila 262 a la 345 (3,6 a 1,45 m de alto);
# - la luz más fuerte, entre las dos guías, en 772–808 × 192–225 (x 0,0…0,85; 4,5–5,35 m).

H_CRUZ = 3.6                     # alto de la cruz: los cordones acaban aquí su vuelta; de 2,9 a 4,3 m el tronco se parte en dos ramas
# Las dos ramas madre en que se parte el tronco por encima de la cruz (en la pintura, los dos cuerpos entre los que
# sale la luz): desplazamiento en x de su centro respecto al eje y radio de su corro de cordones.
RAMAS_MADRE = {"izq": (-1.05, 0.70), "der": (1.20, 0.70)}
ABRE_T = (0.80, 1.20)            # entre qué alturas relativas se separan
ALTO_RAMA_OSCURA = 5.6           # por encima, brazos, guías y horquillas van en CortezaSombra
T_NACE = 0.44                    # altura relativa (1,6 m) a la que cada cordón deja de ser raíz: de ahí para abajo, la falda


def eje(t):
    """Eje del tronco a la altura relativa t (0 en la arena, 1 en la cruz): se vence a la izquierda en la cintura."""
    s = max(0.0, min(1.3, t))
    return Vector((-0.30 - 0.15 * math.sin(math.pi * min(s, 1.0)), 0.05 + 0.05 * s, H_CRUZ * t))


def radio_cordones(t):
    """Del eje al centro de los cordones: 1,66 al nacer de las raíces y 1,45 de la cintura (t 0,62) para arriba. Con
    los 0,35 de costilla, la columna mide 3,6 m de ancho: la pintada va de 3,0 (a 2,6 m de alto) a 4,4 (a 2,1 m)."""
    return 1.45 + 3.2 * max(0.0, 0.62 - t) ** 1.6


def radio_campana(t):
    """Radio de la campana maciza de la base (t < T_NACE): de 1,76 donde nacen las raíces a 2,6 en la arena."""
    return radio_cordones(T_NACE) + 0.10 + (T_NACE - t) * 1.9


def abre(t):
    """Cuánto se ha partido el tronco en sus dos ramas madre a la altura t (0 un solo corro, 1 dos)."""
    return _suave(ABRE_T[0], ABRE_T[1], t)


# Raíces, en orden de rumbo desde el eje (de −180° a 180°, en contra de las agujas): nombre, punta (x, y) en la arena,
# semiancho al nacer del tronco y, si rodea algo, puntos de paso. Las once primeras con nombre de la ronda 2 conservan
# su punta (la tabla de encaje del constructor); las N son nuevas y rellenan la falda; las B son los dedos del dorso,
# que acaban en la línea del muro (el árbol lo sustituye allí) bajo `Corazon_Arbol_Raices_Fondo`.
RAICES = [
    ("W2 oeste corta", (-2.70, -0.48), .38, None),
    ("N3 oeste baja", (-2.75, -1.05), .32, None),
    ("F2 frente oeste", (-2.62, -1.68), .38, None),
    ("N2 frente oeste fina", (-2.44, -1.96), .30, None),
    ("N1 frente izquierda corta", (-1.45, -3.10), .32, None),
    ("F1 frente izquierda", (-1.00, -3.15), .38, None),
    ("F1b frente izquierda fina", (-0.42, -3.05), .30, None),
    ("J1 jamba izquierda del hueco", (0.28, -3.10), .40, [(0.36, -1.95), (0.30, -2.65)]),
    ("J2 jamba derecha del hueco", (3.20, -2.85), .40, [(2.76, -1.22), (3.14, -2.10)]),
    ("N7 este baja", (3.30, -1.75), .32, [(2.85, -0.95)]),
    ("E2 este corta", (2.95, -0.72), .38, None),
    ("N6 este fina", (3.55, 0.30), .32, None),
    ("E1 este", (4.20, 1.03), .44, None),
    ("E1b este fina", (2.92, 1.50), .30, None),
    ("B1 dorso este", (2.20, 2.30), .36, None),
    ("B2 dorso", (1.10, 2.55), .36, None),
    ("B3 dorso", (-0.10, 2.65), .38, None),
    ("B4 dorso", (-1.30, 2.55), .36, None),
    ("B5 dorso oeste", (-2.40, 2.30), .36, None),
    ("W1b oeste fina", (-3.15, 1.62), .30, None),
    ("W1 oeste", (-3.95, 1.18), .36, None),
    ("N4 oeste media", (-3.04, 0.64), .30, None),
]

# En qué acaba cada cordón, en el mismo orden que su raíz: (brazo, ángulo en la cruz, papel). «brazo» sigue en ese
# brazo; «socio» lo acompaña medio metro y se mete en él; «labio» son los dos cordones entre los que se abre la grieta;
# «sube» y «relleno» siguen por su rama madre y acaban arriba, entre las guías (visten la rama cuando los brazos
# bajos ya se han ido). Cada raíz casa con el brazo que tiene unos 40° más allá: el tronco se retuerce.
CIMAS = [
    (None, -166.0, "sube"), ("SO", -132.0, "brazo"), (None, -105.0, "labio"), (None, -88.0, "labio"),
    ("SE", -52.0, "brazo"), (None, -35.0, "relleno"), ("E_bajo", -22.0, "brazo"), (None, -14.0, "sube"),
    ("E_alto", 4.0, "brazo"), ("E_alto", 12.0, "socio"), ("guia_E", 26.0, "brazo"), ("guia_E", 34.0, "socio"),
    ("NE", 55.0, "brazo"), ("N", 85.0, "brazo"), ("guia_C", 96.0, "brazo"), ("guia_C", 104.0, "socio"),
    ("NO", 122.0, "brazo"), ("guia_O", 144.0, "brazo"), ("guia_O", 152.0, "socio"), ("O_medio", 164.0, "brazo"),
    (None, 172.0, "sube"), ("O_bajo", 188.0, "brazo"),
]
MEDIO_0 = -145.6                 # ángulo del primer cordón en la cintura: la grieta queda en −96,5° (x = −0,4), como pintada
GRIETA_T = (0.40, 0.99)          # la grieta, de 1,45 a 3,55 m de alto
GRIETA_ABRE = 8.0                # grados que se aparta cada labio en su centro (0,25 m de luz entre los dos)

# Brazos: (t al que dejan el tronco, [(punto P, radio)...]). Los que llevan M(px, py, fondo) están medidos sobre la
# pintura (rejillas a 4× de los brazos); el fondo es supuesto. Los del dorso y los dos del frente bajo (SO y SE, que
# sostienen las almohadillas que cuelgan delante de los brazos pintados) no se ven enteros y siguen la misma lógica.
BRAZOS = {
    # El brazo grande de la izquierda: sale a 3 m, corre casi horizontal y sube hasta la punta de la copa.
    "O_bajo": (0.82, [(M(690, 288, -0.4), .33), (M(660, 287, -0.55), .30), (M(622, 281, -0.7), .25),
                      (M(597, 273, -0.7), .21), (M(560, 263, -0.55), .17), (M(525, 255, -0.35), .14),
                      (M(495, 252, -0.15), .12), (M(460, 250, 0.0), .10), (M(425, 249, 0.15), .07)]),
    "SO": (0.86, [(P(-2.3, -2.1, 3.8), .22), (P(-3.4, -3.3, 4.0), .17), (P(-4.3, -4.3, 4.0), .10),
                  (P(-4.9, -4.6, 4.0), .06)]),
    # Pasa justo por encima de las astas del Conservador (fila 288 de la pintura), a 4,15 m.
    "SE": (0.88, [(P(1.5, -2.0, 3.95), .23), (P(2.2, -3.1, 4.15), .19), (P(3.0, -4.0, 4.25), .14),
                  (P(3.7, -4.7, 4.2), .08)]),
    "E_bajo": (0.85, [(P(2.2, -0.3, 3.05), .29), (P(3.2, -0.35, 3.0), .26), (M(950, 268, -0.4), .21),
                      (M(975, 262, -0.35), .18), (M(1000, 260, -0.3), .15), (M(1040, 258, -0.2), .12),
                      (M(1075, 258, -0.1), .09), (M(1105, 252, 0.0), .06)]),
    "E_alto": (1.14, [(M(845, 232, 0.0), .30), (M(875, 228, 0.0), .27), (M(900, 223, 0.05), .23),
                     (M(925, 216, 0.1), .20), (M(950, 209, 0.15), .17), (M(975, 202, 0.2), .14),
                     (M(1000, 198, 0.25), .12), (M(1025, 196, 0.3), .10), (M(1055, 196, 0.3), .08),
                     (M(1085, 204, 0.25), .06)]),
    "guia_E": (1.12, [(M(797, 235, 0.3), .30), (M(813, 185, 0.35), .24), (M(825, 160, 0.4), .19),
                     (M(830, 130, 0.5), .14), (M(840, 105, 0.6), .10), (M(850, 88, 0.7), .06)]),
    "NE": (1.12, [(P(1.9, 2.1, 4.4), .24), (P(3.2, 3.0, 4.8), .19), (P(4.6, 3.6, 5.0), .13), (P(5.8, 3.9, 4.9), .07)]),
    "N": (1.12, [(P(0.1, 2.5, 4.5), .24), (P(-0.2, 3.7, 4.9), .17), (P(0.2, 4.8, 5.0), .08)]),
    "guia_C": (1.14, [(M(772, 232, 0.35), .28), (M(765, 200, 0.45), .24), (M(760, 165, 0.5), .20),
                     (M(757, 150, 0.5), .17), (M(765, 110, 0.6), .12), (M(770, 80, 0.7), .08), (M(775, 62, 0.8), .05)]),
    "NO": (1.12, [(P(-2.2, 2.2, 4.4), .24), (P(-3.5, 3.1, 4.8), .19), (P(-4.9, 3.7, 5.0), .13),
                 (P(-6.0, 3.9, 4.9), .07)]),
    "guia_O": (1.14, [(M(735, 232, 0.1), .30), (M(712, 195, 0.2), .26), (M(690, 180, 0.3), .22),
                     (M(660, 172, 0.35), .19), (M(635, 168, 0.3), .16), (M(600, 152, 0.2), .12),
                     (M(565, 140, 0.2), .09), (M(535, 138, 0.3), .06)]),
    "O_medio": (0.96, [(M(675, 255, 0.5), .25), (M(648, 235, 0.9), .21), (M(620, 212, 1.2), .18),
                       (M(582, 201, 1.5), .14), (M(545, 192, 1.7), .11), (M(505, 190, 1.8), .08),
                       (M(470, 196, 1.6), .05)]),
}

# Horquillas: (brazo del que salen, índice del punto de ese brazo, [(punto, radio)...]).
HORQUILLAS = [
    ("guia_C", 3, [(M(740, 135, 0.4), .12), (M(728, 125, 0.3), .09), (M(705, 115, 0.2), .05)]),
    ("guia_O", 3, [(M(650, 148, 0.6), .12), (M(632, 130, 0.8), .09), (M(612, 120, 0.9), .05)]),
    ("guia_E", 2, [(M(850, 160, 0.4), .15), (M(875, 165, 0.4), .13), (M(900, 166, 0.5), .11), (M(922, 150, 0.6), .09),
                   (M(950, 135, 0.6), .07), (M(980, 132, 0.5), .05)]),
    ("E_alto", 3, [(M(926, 190, 0.3), .09), (M(922, 170, 0.4), .07), (M(915, 150, 0.5), .04)]),
    ("E_alto", 5, [(M(985, 180, 0.4), .08), (M(1000, 160, 0.5), .04)]),
    ("O_bajo", 4, [(M(575, 250, -0.5), .09), (M(555, 235, -0.4), .07), (M(540, 222, -0.3), .04)]),
    ("SO", 1, [(P(-4.4, -2.9, 4.0), .11), (P(-5.3, -3.3, 4.05), .08), (P(-6.0, -3.7, 4.05), .05)]),
    ("SE", 2, [(P(3.9, -3.6, 4.2), .11), (P(4.9, -3.5, 4.2), .08), (P(5.9, -3.3, 4.15), .05)]),
    ("guia_C", 2, [(P(-0.5, 1.3, 6.6), .12), (P(-0.4, 2.4, 7.1), .09), (P(-0.2, 3.2, 7.2), .05)]),
    ("guia_E", 2, [(P(1.9, 1.3, 6.4), .12), (P(2.8, 2.3, 6.6), .09), (P(3.6, 3.0, 6.4), .05)]),
    ("guia_O", 3, [(P(-3.2, 1.4, 6.1), .12), (P(-4.2, 2.4, 6.2), .09), (P(-5.2, 3.0, 6.0), .05)]),
    ("N", 1, [(P(0.3, 2.9, 5.5), .10), (P(0.2, 3.3, 6.4), .05)]),
    ("NE", 2, [(P(3.8, 2.2, 5.4), .11), (P(4.8, 2.4, 5.9), .08), (P(5.9, 2.2, 5.9), .05)]),
    ("NO", 2, [(P(-4.0, 2.2, 5.4), .11), (P(-5.2, 2.3, 5.8), .08), (P(-6.4, 2.0, 5.7), .05)]),
    ("E_alto", 7, [(P(7.0, 1.3, 5.2), .07), (P(7.6, 2.2, 4.9), .04)]),
    ("O_medio", 4, [(P(-6.6, 0.6, 5.5), .08), (P(-7.4, 0.2, 5.3), .04)]),
    # Hacia el frente y hacia arriba: las almohadillas del frente quedan a menos de 1,7 m de una rama.
    ("O_bajo", 5, [(P(-6.9, -1.5, 4.3), .09), (P(-7.3, -2.5, 4.8), .07), (P(-7.0, -2.6, 5.5), .04)]),
    ("O_bajo", 6, [(P(-7.6, -0.4, 4.6), .07), (P(-8.0, -0.6, 5.3), .04)]),
    ("E_bajo", 5, [(P(7.0, -1.4, 4.2), .09), (P(7.2, -2.2, 4.7), .07), (P(6.7, -2.9, 5.0), .04)]),
    ("E_alto", 6, [(P(6.0, -1.2, 5.6), .08), (P(5.6, -2.2, 6.2), .04)]),
    ("guia_C", 2, [(P(-0.5, -0.6, 6.5), .12), (P(-0.6, -1.6, 7.1), .09), (P(-0.4, -2.4, 7.5), .05)]),
    ("guia_E", 2, [(P(1.5, -0.6, 6.5), .12), (P(1.6, -1.6, 7.0), .09), (P(1.5, -2.4, 7.3), .05)]),
    ("guia_O", 4, [(P(-3.6, -0.9, 6.3), .11), (P(-3.9, -1.9, 6.7), .08), (P(-4.2, -2.6, 6.8), .04)]),
    ("SO", 1, [(P(-3.3, -3.6, 4.8), .10), (P(-3.0, -3.9, 5.6), .07), (P(-2.7, -4.0, 6.1), .04)]),
    ("SE", 2, [(P(3.3, -3.9, 5.0), .10), (P(3.6, -3.7, 5.7), .07), (P(3.4, -3.5, 6.2), .04)]),
    ("O_medio", 2, [(P(-4.6, -0.2, 5.3), .10), (P(-5.4, -1.3, 5.8), .07), (P(-6.0, -2.0, 5.9), .04)]),
    ("E_alto", 4, [(P(4.9, -0.8, 5.5), .09), (P(5.2, -1.7, 6.0), .06), (P(5.6, -2.1, 6.3), .04)]),
    ("NE", 1, [(P(3.0, 3.9, 5.2), .09), (P(2.6, 4.6, 4.9), .05)]),
    ("NO", 1, [(P(-3.2, 4.0, 5.2), .09), (P(-2.8, 4.7, 4.9), .05)]),
    ("N", 1, [(P(1.2, 4.0, 5.3), .08), (P(2.0, 4.5, 5.6), .04)]),
    ("N", 1, [(P(-1.3, 4.1, 5.3), .08), (P(-2.1, 4.6, 5.6), .04)]),
]


def _ondula_brazos():
    """Ningún brazo pintado es recto: cada punto de en medio se corre de lado (en horizontal, a un lado y a otro) hasta
    0,3 m. En los brazos medidos, que van de este a oeste, eso es fondo: en la pintura se mueven 4 px."""
    rng = random.Random(77123)
    for nombre, (tope, puntos) in BRAZOS.items():
        nuevos = [puntos[0]]
        fase = rng.uniform(0.0, 6.28)
        for k in range(1, len(puntos) - 1):
            d = puntos[k + 1][0] - puntos[k - 1][0]
            lado = Vector((-d.y, d.x, 0.0))
            lado = lado.normalized() if lado.length > 1e-3 else Vector((1.0, 0.0, 0.0))
            q = puntos[k][0] + lado * (0.30 * math.sin(1.9 * k + fase)) + Vector((0, 0, 0.06 * math.sin(2.7 * k + fase)))
            nuevos.append((q, puntos[k][1]))
        nuevos.append(puntos[-1])
        BRAZOS[nombre] = (tope, nuevos)


_ondula_brazos()


def catmull(controls, pasos):
    """Catmull-Rom con `pasos[i]` tramos entre los controles i e i+1. Devuelve los puntos y, de cada uno, su índice
    fraccionario de control (para interpolar radios)."""
    p = [Vector(x) for x in controls]
    out, idx = [], []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        n = pasos[i]
        for j in range(n):
            t = j / n
            out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t * t * t))
            idx.append(i + t)
    out.append(p[-1].copy())
    idx.append(float(len(p) - 1))
    return out, idx


def _interp(vals, u):
    k = max(0, min(int(u), len(vals) - 2))
    return vals[k] + (vals[k + 1] - vals[k]) * (u - k)


# Sección de un cordón: ángulos de sus diez vértices desde la cara de fuera. Las caras de 47° a 112° son el flanco.
ANG_CORDON = [math.radians(a) for a in (0.0, 30.0, 47.0, 62.0, 112.0, 180.0, 248.0, 298.0, 313.0, 330.0)]
# Tonos por cordón, sin UV. En el tronco, el lomo (hasta 47° de la cara de fuera) en `CortezaBlanca`, clara, y el
# flanco en `CortezaSombra`: entre dos cordones vecinos asoma una raya oscura, la grieta; el núcleo que se ve donde se
# apartan es `CortezaMedia`. En la raíz, lomo claro (30°), hombro en `CortezaMedia` y la mitad de abajo oscura. En los
# brazos no hay sombra: lomo claro por arriba y malva por debajo.
# Ronda 5: el hombro del tronco desde 25° (antes 40°). Con ANG_CORDON, la cara de 30° a 47° tiene su centro a 38,5° y caía
# en el lomo: el tronco no tenía ni una cara de hombro, solo lomo claro y grieta negra, y en Unity salía plano (su media luz
# a 0,86 de su luz, frente a 0,69 en la pintura). Ahora cada cordón lleva lomo (±30°), hombro (30–47°) y grieta.
SOMBRA_DESDE = {"tronco": math.radians(50.0), "raiz": math.radians(70.0), "brazo": None}
MEDIA_DESDE = {"tronco": math.radians(25.0), "raiz": math.radians(26.0), "brazo": math.radians(50.0)}


def tubo_marco(malla, pts, semi_r, semi_t, refs, lados=10, mat="CortezaBlanca", angulos=None, sombra=None,
               sombra_mat="CortezaSombra", media=None, media_mat="CortezaMedia", estrias=0.05, semilla=0.0, tapas=True):
    """Tubo de sección oval: semieje `semi_r` hacia `refs[i]` (fuera del eje del tronco en los cordones, arriba en los
    brazos y las raíces) y `semi_t` de lado. `angulos`: ángulo de cada vértice de la sección desde `refs` (por defecto,
    `lados` repartidos). `sombra[i]`: ángulo a partir del cual las caras del anillo i van en `sombra_mat` (None,
    ninguna); `media[i]`, lo mismo para `media_mat`, entre el lomo y la sombra. Las caras miran hacia fuera.
    Devuelve el marco (ref, lado) de cada anillo."""
    if angulos is None:
        angulos = [2 * math.pi * j / lados for j in range(lados)]
    L = len(angulos)
    verts, caras, mats, marcos = [], [], [], []
    n = len(pts)
    for i, p in enumerate(pts):
        tg = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        tg = tg.normalized() if tg.length > 1e-9 else Vector((0, 0, 1))
        ref = refs[i] - tg * refs[i].dot(tg)
        ref = ref.normalized() if ref.length > 1e-4 else tg.orthogonal().normalized()
        lado = tg.cross(ref).normalized()
        marcos.append((ref, lado))
        for j, a in enumerate(angulos):
            fl = 1 + estrias * (.6 * math.sin(5 * a + .35 * i + semilla) + .4 * math.sin(9 * a - .2 * i))
            verts.append(p + (ref * math.cos(a) * semi_r[i] + lado * math.sin(a) * semi_t[i]) * fl)
    medios = []
    for j in range(L):
        a0, a1 = angulos[j], angulos[(j + 1) % L]
        medios.append(abs(math.atan2(math.sin(a0) + math.sin(a1), math.cos(a0) + math.cos(a1))))
    for i in range(n - 1):
        s = sombra[i] if sombra else None
        m = media[i] if media else None
        for j in range(L):
            caras.append((i * L + j, i * L + (j + 1) % L, (i + 1) * L + (j + 1) % L, (i + 1) * L + j))
            if s is not None and medios[j] > s:
                mats.append(sombra_mat)
            elif m is not None and medios[j] > m:
                mats.append(media_mat)
            else:
                mats.append(mat)
    if tapas:
        caras += [tuple(reversed(range(L))), tuple((n - 1) * L + j for j in range(L))]
        mats += [mat, mat]
    malla.geometry(verts, caras, mats)
    return marcos


def fuera_del_hueco(q, w, holgura=0.06):
    """Saca un punto (de semiancho w) del hueco del Conservador, de lado y alejándolo de su centro."""
    c, (rx, ry, rz) = HUECO
    ax, ay, az = rx + 0.9 * w + holgura, ry + 0.9 * w + holgura, rz + 0.5 * w

    def dentro(v):
        return ((v.x - c.x) / ax) ** 2 + ((v.y - c.y) / ay) ** 2 + ((v.z - c.z) / az) ** 2 < 1.0

    if not dentro(q):
        return q
    h = Vector((q.x - c.x, q.y - c.y, 0.0))
    h = h.normalized() if h.length > 1e-4 else Vector((0.0, 1.0, 0.0))
    lo, hi = 0.0, 4.0
    for _ in range(18):
        m = (lo + hi) / 2
        if dentro(q + h * m):
            lo = m
        else:
            hi = m
    return q + h * hi


def _angulo_entre(a, b, s):
    """De a a b (grados) por el camino corto."""
    d = (b - a + 180.0) % 360.0 - 180.0
    return a + d * s


def construye_tronco():
    """El tronco entero en una malla del marco P: núcleo oscuro, veintidós cordones raíz → cintura → brazo, horquillas,
    la capilla del hueco del Conservador. Devuelve vértices, caras, claves por cara, los brazos (para colgar la copa),
    las puntas de las raíces, los datos de la grieta y las vetas de los surcos."""
    barro = Malla()
    N = len(RAICES)
    rng = random.Random(250311)
    ex0, ey0 = eje(0.0).x, eje(0.0).y

    cordones = []
    for i, ((nombre, punta, ancho, via), (brazo, cima, papel)) in enumerate(zip(RAICES, CIMAS)):
        rumbo = math.degrees(math.atan2(punta[1] - ey0, punta[0] - ex0))
        medio = MEDIO_0 + 360.0 * (i + 0.5) / N
        f = {"brazo": rng.uniform(1.05, 1.22), "socio": rng.uniform(0.84, 0.98), "labio": 1.12,
             "relleno": 0.9, "sube": rng.uniform(0.9, 1.05)}[papel]
        cordones.append(dict(i=i, nombre=nombre, punta=punta, ancho=ancho, via=via, brazo=brazo, cima=cima,
                             papel=papel, rumbo=rumbo, medio=medio, f=f, fase=rng.uniform(0.0, 6.28),
                             nudo=rng.uniform(0.25, 0.75)))
    labios = [c for c in cordones if c["papel"] == "labio"]
    # A qué rama madre va cada cordón y en qué ángulo de su corro: los de cima entre 90° y 270°, a la izquierda.
    for c in cordones:
        cu = c["cima"] % 360.0
        if 90.0 < cu < 270.0:
            c["rama"], c["local"] = "izq", 180.0 + (cu - 175.5) * 2.0
        else:
            c["rama"], c["local"] = "der", ((c["cima"] + 180.0) % 360.0 - 180.0 + 1.5) * 1.85
    por_rama = {k: sum(1 for c in cordones if c["rama"] == k) for k in RAMAS_MADRE}
    # Los que siguen por la rama por encima de la cruz se reparten de nuevo por su corro (los brazos bajos dejan hueco).
    for c in cordones:
        c["tope"] = BRAZOS[c["brazo"]][0] if c["brazo"] else {"labio": 1.10, "relleno": 1.10, "sube": 1.14}[c["papel"]]
        c["local2"] = c["local"]
    for lado in RAMAS_MADRE:
        quedan = sorted((c for c in cordones if c["rama"] == lado and c["tope"] >= 1.0), key=lambda c: c["local"])
        n_q = len(quedan)
        desv = [((c["local"] - 360.0 * k / n_q + 180.0) % 360.0) - 180.0 for k, c in enumerate(quedan)]
        base_q = sum(desv) / n_q
        for k, c in enumerate(quedan):
            c["local2"] = base_q + 360.0 * k / n_q
        por_rama[lado + "2"] = n_q

    def centro_rama(lado, t):
        dx, _rl = RAMAS_MADRE[lado]
        return eje(t) + Vector((dx * abre(t), 0.0, 0.0))

    def angulo(c, t):
        """Ángulo (grados) del cordón a la altura t: del rumbo de su raíz al de la cintura y de ahí al de la cruz."""
        if t <= 0.62:
            a = _angulo_entre(c["rumbo"], c["medio"], _suave(0.20, 0.62, t))
        else:
            a = _angulo_entre(c["medio"], c["cima"], _suave(0.62, 1.0, t))
        a += 3.0 * math.sin(5.0 * t + c["fase"]) * _suave(0.3, 0.5, t)
        if c["papel"] == "labio" and GRIETA_T[0] < t < GRIETA_T[1]:
            s = math.sin(math.pi * (t - GRIETA_T[0]) / (GRIETA_T[1] - GRIETA_T[0])) ** 0.8
            a += GRIETA_ABRE * s * (-1.0 if c is labios[0] else 1.0)
        return a

    def centro(c, t, mas=0.0):
        a = math.radians(angulo(c, t))
        r = radio_cordones(t) + mas
        anillo = eje(t) + Vector((math.cos(a) * r, math.sin(a) * r, 0.0))
        s = abre(t)
        if s <= 0.0:
            return anillo
        _dx, rl = RAMAS_MADRE[c["rama"]]
        al = math.radians(_angulo_entre(c["local"], c["local2"], _suave(0.90, 1.12, t)))
        rama = centro_rama(c["rama"], t) + Vector((math.cos(al) * (rl + mas), math.sin(al) * (rl + mas) * 0.92, 0.0))
        return anillo.lerp(rama, s)

    def semiejes(c, t):
        """(radial, de lado) del cordón en el tronco: costilla alta y estrecha; se montan un 40 % con los vecinos."""
        s = abre(t)
        paso = 2 * math.pi * radio_cordones(t) / N * (1 - s) + 2 * math.pi * RAMAS_MADRE[c["rama"]][1] / por_rama[c["rama"] + "2"] * s
        return (0.30 + 0.06 * c["f"]) * (0.9 + 0.2 * c["f"]), 0.62 * paso * c["f"]

    # 1. Núcleo macizo de corteza: campana bajo las raíces, columna en la cintura y cúpula en la cruz. Va 0,10 m por
    #    fuera del centro de los cordones: cada cordón asoma de él como una costilla de 0,2–0,25 m con sus dos flancos
    #    oscuros, y donde dos cordones se apartan se ve corteza, no un hueco. No entra en el hueco del Conservador.
    secciones = 28
    alturas = [-0.10, 0.0, 0.10, 0.20, 0.28, 0.38, 0.50, 0.62, 0.74, 0.84, 0.92, 0.99, 1.04]
    nv, nc, nm = [], [], []
    for k, t in enumerate(alturas):
        e = eje(t)
        fx, fy = 1.0 + 0.25 * abre(t), 1.0
        if t < T_NACE:
            r = radio_campana(t)
        elif t <= 0.92:
            r = radio_cordones(t) + 0.10
        else:
            r = radio_cordones(1.0) * (0.86 if t < 1.0 else 0.5)
        for j in range(secciones):
            a = 2 * math.pi * j / secciones
            rr = r * (1 + 0.04 * math.sin(3 * a + 2.0 * t))
            q = e + Vector((math.cos(a) * rr * fx, math.sin(a) * rr * fy, 0.0))
            # Hacia el eje hasta salir del hueco.
            for _ in range(40):
                c0, (rx, ry, rz) = HUECO
                if ((q.x - c0.x) / (rx + 0.12)) ** 2 + ((q.y - c0.y) / (ry + 0.12)) ** 2 + ((q.z - c0.z) / (rz + 0.1)) ** 2 >= 1.0:
                    break
                q = e + (q - e) * 0.95
            nv.append(q)
    cima_n = len(nv)
    nv.append(eje(1.08))
    for k in range(len(alturas) - 1):
        for j in range(secciones):
            a, b = k * secciones + j, k * secciones + (j + 1) % secciones
            nc.append((a, b, b + secciones, a + secciones))
            nm.append("CortezaMedia")
    k = (len(alturas) - 1) * secciones
    for j in range(secciones):
        nc.append((k + j, k + (j + 1) % secciones, cima_n))
        nm.append("CortezaMedia")
    barro.geometry(nv, nc, nm)
    # El alma de cada rama madre: maciza como el núcleo, y arriba se afila y sigue por su guía (la de la izquierda
    # hacia arriba y a la izquierda, la de la derecha hacia la derecha): es la V de dos brazos madre de la pintura,
    # con la luz entre los dos.
    for lado, guia in (("izq", "guia_O"), ("der", "guia_E")):
        ts_r = [0.84, 0.92, 1.0, 1.08, 1.16]
        ctrl_r = [centro_rama(lado, t) for t in ts_r]
        rr_c = [0.30 + (RAMAS_MADRE[lado][1] + 0.08 - 0.30) * abre(t) for t in ts_r]
        altos = [(q, r) for (q, r) in BRAZOS[guia][1] if q.z > 4.9][:3]
        for k, (q, r) in enumerate(altos):
            ctrl_r.append(q.copy())
            rr_c.append(max(r * 1.15 * 0.98, rr_c[4] * (0.62, 0.44, 0.30)[k]))
        pts_r, idx_r = catmull(ctrl_r, [3] * (len(ctrl_r) - 1))
        rr = [_interp(rr_c, u) for u in idx_r]
        tubo_marco(barro, pts_r, rr, rr, [Vector((1, 0, 0))] * len(pts_r), lados=10, mat="CortezaMedia", estrias=0.06,
                   semilla=len(lado))

    # 2. Los cordones.
    brazos_hechos = {}
    puntas = []
    for c in cordones:
        ctrl = []          # (posición, semieje hacia ref, semieje de lado, ref, tipo)
        # 2a. La raíz: de la punta al tronco. Perfil cóncavo: cae pronto del tronco y corre a ras de la arena.
        B = centro(c, T_NACE)
        camino = [Vector((B.x, B.y, 0.0))] + [Vector((v[0], v[1], 0.0)) for v in (c["via"] or [])] + \
                 [Vector((c["punta"][0], c["punta"][1], 0.0))]
        largos = [0.0]
        for q0, q1 in zip(camino, camino[1:]):
            largos.append(largos[-1] + (q1 - q0).length)

        def en_camino(s):
            L = s * largos[-1]
            for k in range(len(camino) - 1):
                if L <= largos[k + 1] or k == len(camino) - 2:
                    u = (L - largos[k]) / max(1e-6, largos[k + 1] - largos[k])
                    d = (camino[k + 1] - camino[k]).normalized()
                    return camino[k].lerp(camino[k + 1], u), d
            return camino[-1], Vector((1, 0, 0))

        # La raíz nace con el ancho que tiene en el corro, engorda hasta `ancho` a un tercio de su recorrido (la
        # falda se abre y las raíces la llenan) y se afila hasta la punta. Las largas bajan casi rectas, en cono
        # (a los lados la falda pintada mide ±2,8 m a 1,3 de alto y ±3,9 en la arena); las cortas caen pronto.
        w0 = c["ancho"]
        w_nace = 0.62 * 2 * math.pi * radio_cordones(T_NACE) / N * c["f"]
        punta_w = 0.10
        expo = 1.2 if largos[-1] > 2.1 else (1.5 if largos[-1] > 1.5 else 1.9)
        raiz = []
        for s in (1.0, 0.88, 0.68, 0.45, 0.22):
            q, d = en_camino(s)
            lado = Vector((-d.y, d.x, 0.0))
            if s > 0.3:
                st = punta_w + (w0 - punta_w) * ((1 - s) / 0.7) ** 0.8
            else:
                st = w_nace + (w0 - w_nace) * _suave(0.0, 0.3, s)
            sv = st * (0.8 + 0.9 * (1 - s) ** 2)
            if s >= 1.0:
                h = -0.28
            else:
                h = B.z * (1 - s) ** expo + 0.5 * sv * _suave(0.0, 0.6, s)
            q = q + lado * (0.12 * math.sin(7.0 * s + c["fase"]) * s * (1 - s) * 4.0)
            raiz.append((Vector((q.x, q.y, h)), sv, st, Vector((0, 0, 1)), "raiz"))
        ctrl += raiz
        n_raiz = len(raiz)
        # 2b. El tronco: sube por el corro girando; el semieje alto mira hacia fuera del eje.
        tope = c["tope"]
        ts = [t for t in (T_NACE, 0.53, 0.62, 0.74, 0.86, 0.98, 1.08) if t <= tope - 0.05] + [tope]
        for t in ts:
            q = centro(c, t, mas=0.10 if (t == tope and tope < 0.97) else 0.0)
            e = eje(t).lerp(centro_rama(c["rama"], t), abre(t))
            fuera = Vector((q.x - e.x, q.y - e.y, 0.0)).normalized()
            g = _suave(T_NACE, T_NACE + 0.16, t)
            sr, st = semiejes(c, t)
            if t <= T_NACE + 1e-6:
                sr, st = w_nace * 1.7, w_nace
            else:
                sr = w_nace * 1.7 + (sr - w_nace * 1.7) * g
                st = w_nace + (st - w_nace) * g
            ref = (fuera * g + Vector((0, 0, 1)) * (1 - g)).normalized()
            ctrl.append((q, sr, st, ref, "tronco"))
        n_tronco = len(ctrl)
        # 2c. Lo de arriba: el brazo, el socio que se mete en él o el remate bajo la cruz.
        if c["brazo"]:
            _tope, puntos = BRAZOS[c["brazo"]]
            # Fuera los puntos del brazo que caen dentro del tronco.
            libres = []
            for (q, r) in puntos:
                tq = min(1.3, q.z / H_CRUZ)
                e = eje(tq).lerp(centro_rama(c["rama"], tq), abre(tq))
                libre = (radio_cordones(tq) * (1 - abre(tq)) + RAMAS_MADRE[c["rama"]][1] * abre(tq)) + 0.55
                if math.hypot(q.x - e.x, q.y - e.y) > libre or q.z > 4.4:
                    libres.append((q, r))
            # Más gruesos al salir del tronco (en la pintura el brazo de la izquierda mide 0,75 m al nacer y 0,55
            # dos metros más allá) y con su grosor medido en la punta.
            libres = [(q, r * (1.5 - 0.4 * min(1.0, k_l / max(1, len(libres) - 3)))) for k_l, (q, r) in enumerate(libres)]
            if c["papel"] == "brazo":
                # El brazo coge su grosor poco a poco: sin nudillo donde deja de ser cordón.
                sr_u = ctrl[-1][1]
                for k_b, (q, r) in enumerate(libres):
                    r = (0.5 * (sr_u + r), 0.2 * sr_u + 0.8 * r)[k_b] if k_b < 2 else r
                    ctrl.append((q.copy(), r, r * 0.92, Vector((0, 0, 1)), "brazo"))
            else:
                # Socio: va pegado al brazo por el lado del que viene y se hunde en él al tercer punto.
                q0, r0 = libres[0]
                q1, r1 = libres[1]
                q2, r2 = libres[2]
                d = (q1 - q0)
                lado = Vector((-d.y, d.x, 0.0)).normalized()
                viene = ctrl[-1][0] - q0
                if lado.dot(viene) < 0:
                    lado = -lado
                ctrl.append((q0 + lado * (r0 * 0.75) + Vector((0, 0, r0 * 0.25)), r0 * 0.72, r0 * 0.66, Vector((0, 0, 1)), "brazo"))
                ctrl.append((q1 + lado * (r1 * 0.45) + Vector((0, 0, r1 * 0.45)), r1 * 0.55, r1 * 0.5, Vector((0, 0, 1)), "brazo"))
                ctrl.append((q2.copy(), r2 * 0.3, r2 * 0.3, Vector((0, 0, 1)), "brazo"))
        else:
            e = centro_rama(c["rama"], tope + 0.10)
            q = centro(c, tope)
            dentro = e + (Vector((q.x, q.y, e.z)) - e) * 0.4
            ctrl.append((dentro, 0.12, 0.12, Vector((0, 0, 1)), "tronco"))
        # Un nudo por cordón, en el tronco.
        u0 = n_raiz + c["nudo"] * (n_tronco - n_raiz - 1)
        ctrl = [(q, sr * (1 + 0.16 * math.exp(-((k - u0) / 0.7) ** 2)), st * (1 + 0.16 * math.exp(-((k - u0) / 0.7) ** 2)),
                 ref, tipo) for k, (q, sr, st, ref, tipo) in enumerate(ctrl)]
        # Nada dentro del hueco.
        ctrl = [(fuera_del_hueco(q, st), sr, st, ref, tipo) for (q, sr, st, ref, tipo) in ctrl]
        pasos = []
        for k in range(len(ctrl) - 1):
            pasos.append(3)
        pts, idx = catmull([q for (q, *_r) in ctrl], pasos)
        sr = [_interp([x[1] for x in ctrl], u) for u in idx]
        st = [_interp([x[2] for x in ctrl], u) for u in idx]
        refs, sombra, media, tipos = [], [], [], []
        for u in idx:
            k = max(0, min(int(u), len(ctrl) - 2))
            refs.append(ctrl[k][3].lerp(ctrl[k + 1][3], u - k).normalized())
            tipo = ctrl[min(len(ctrl) - 1, int(u + 0.5))][4]
            tipos.append(tipo)
            sombra.append(SOMBRA_DESDE[tipo])
            media.append(MEDIA_DESDE[tipo])
        pts = [fuera_del_hueco(q, w) for q, w in zip(pts, st)]
        # Dentro de la copa alta la madera se ve oscura contra el follaje (en la pintura, ramas pardas entre matas).
        sombra = [0.0 if (tp == "brazo" and q.z > ALTO_RAMA_OSCURA) else s_ for s_, tp, q in zip(sombra, tipos, pts)]
        tubo_marco(barro, pts, sr, st, refs, angulos=ANG_CORDON, sombra=sombra, media=media, estrias=0.04,
                   semilla=c["fase"])
        c["ctrl"] = ctrl
        # Lo que pisa la raíz y dónde cruza la arena.
        raiz_pts = [q for q, tp in zip(pts, tipos) if tp == "raiz"]
        raiz_w = [w for w, tp in zip(st, tipos) if tp == "raiz"]
        choques(c["nombre"], raiz_pts, raiz_w, dentro_del_anillo=not c["nombre"].startswith("B"))
        for q0, q1, w0_, w1_ in zip(raiz_pts, raiz_pts[1:], raiz_w, raiz_w[1:]):
            if q0.z < 0.0 <= q1.z:
                s = -q0.z / (q1.z - q0.z)
                puntas.append((c["nombre"], q0.lerp(q1, s), 2 * (w0_ + (w1_ - w0_) * s)))
                break
        if c["papel"] == "brazo":
            k0 = next(k for k, tp in enumerate(tipos) if tp == "brazo")
            brazos_hechos[c["brazo"]] = (pts[k0:], st[k0:])

    # 2d. Raicillas: una fina entre cada dos raíces, pegada a la campana hasta la arena. La falda queda vestida de
    #     raíces gruesas y finas alternadas, que se ven una a una. Donde pisaría algo (o en el rincón del
    #     Conservador), se acorta o no se pone.
    raicillas = 0
    for i in range(N):
        ca, cb = cordones[i], cordones[(i + 1) % N]
        if ca["nombre"].startswith("J1"):
            continue
        a_alto = _angulo_entre(angulo(ca, T_NACE + 0.08), angulo(cb, T_NACE + 0.08), 0.5)
        a_bajo = _angulo_entre(ca["rumbo"], cb["rumbo"], 0.5)
        fase_r = ca["fase"] + 1.3
        for alcance in (0.42, 0.18, 0.0):
            ctrl_r = []
            for (t, mas) in ((T_NACE + 0.08, 0.02), (0.36, 0.05), (0.24, 0.06), (0.12, 0.05), (0.02, 0.05)):
                a = math.radians(_angulo_entre(a_alto, a_bajo, _suave(0.0, T_NACE + 0.08, T_NACE + 0.08 - t))
                                 + 4.0 * math.sin(9.0 * t + fase_r))
                r = (radio_campana(t) if t < T_NACE else radio_cordones(t) + 0.10) + mas
                e = eje(t)
                ctrl_r.append(Vector((e.x + math.cos(a) * r, e.y + math.sin(a) * r, H_CRUZ * t)))
            a = math.radians(a_bajo)
            e = eje(0.0)
            r = radio_campana(0.0) + alcance
            ctrl_r.append(Vector((e.x + math.cos(a) * r, e.y + math.sin(a) * r, -0.25)))
            pts_r, idx_r = catmull(ctrl_r, [2] * (len(ctrl_r) - 1))
            st_r = [_interp([0.10, 0.15, 0.17, 0.16, 0.13, 0.08], u) * (0.85 + 0.3 * rand(i, 7)) for u in idx_r]
            if any(fuera_del_hueco(q, w, 0.12) != q for q, w in zip(pts_r, st_r)):
                continue
            if choques("raicilla", pts_r, st_r, dentro_del_anillo=False, avisa=False):
                continue
            refs_r = []
            for q in pts_r:
                e = eje(max(0.0, q.z / H_CRUZ))
                refs_r.append((Vector((q.x - e.x, q.y - e.y, 0.0)).normalized() * 0.8 + Vector((0, 0, 0.6))).normalized())
            tubo_marco(barro, pts_r, [w * 1.25 for w in st_r], st_r, refs_r, angulos=ANG_CORDON,
                       sombra=[SOMBRA_DESDE["raiz"]] * len(pts_r), media=[MEDIA_DESDE["raiz"]] * len(pts_r),
                       estrias=0.05, semilla=fase_r)
            raicillas += 1
            break
    print(f"[arbol] raicillas entre raíces: {raicillas}")

    # 3. Horquillas y ramas segundas.
    brazos = [brazos_hechos[k] for k in BRAZOS]
    for (padre, k, puntos) in HORQUILLAS:
        q0, r0 = BRAZOS[padre][1][k]
        recta = [q0] + [q for (q, _r) in puntos]
        radios_r = [min(r0 * 0.8, puntos[0][1] * 1.5)] + [r for (_q, r) in puntos]
        # Ninguna rama es recta: un punto a medio camino de cada tramo, corrido de lado y de alto.
        ctrl, radios = [recta[0]], [radios_r[0]]
        for (qa, qb, ra, rb) in zip(recta, recta[1:], radios_r, radios_r[1:]):
            d = qb - qa
            lado = Vector((-d.y, d.x, 0.0))
            lado = lado.normalized() if lado.length > 1e-3 else Vector((1, 0, 0))
            ctrl += [qa.lerp(qb, 0.5) + lado * (rng.uniform(-0.16, 0.16) * d.length) + Vector((0, 0, rng.uniform(-0.05, 0.10) * d.length)), qb]
            radios += [(ra + rb) / 2, rb]
        pts, idx = catmull(ctrl, [2] * (len(ctrl) - 1))
        rr = [_interp(radios, u) for u in idx]
        rr = [r * 1.25 for r in rr]
        tubo_marco(barro, pts, rr, [r * 0.92 for r in rr], [Vector((0, 0, 1))] * len(pts), lados=7, estrias=0.05,
                   media=[math.radians(60.0)] * len(pts),
                   sombra=[0.0 if q.z > ALTO_RAMA_OSCURA - 0.4 else None for q in pts], semilla=k * 1.7)
        brazos.append((pts, rr))

    # 4. El rincón del Conservador. El hueco del plano (elipsoide de 1,84 × 2,0 × 2,5 en (1,6; −2,35; 1,5)) queda libre.
    #    No es una puerta: es un rincón oscuro entre raíces. Por dentro, una concha oscura (la mitad de atrás del
    #    hueco, abierta al frente); por fuera, un bulto oscuro y abollado tapado por una cortina desigual de raíces
    #    que bajan del tronco; y la boca la enmarcan dos raíces que se cruzan por encima, cada una a su altura y con
    #    su grosor, y bajan una por cada lado. Todo ello por fuera del elipsoide.
    c0, (rx, ry, rz) = HUECO
    anillos, lados = 10, 18
    dentro = sum(1 for q in barro.v if ((q[0] - c0.x) / rx) ** 2 + ((q[1] - c0.y) / ry) ** 2 + ((q[2] - c0.z) / rz) ** 2 < 0.9)
    rh = random.Random(4411)

    def en_capilla(th, ph, mas, bulto=0.0):
        ancho = max(math.sin(th), 0.82) if th > math.pi / 2 else math.sin(th)
        rel = 1 + bulto * (0.55 * math.sin(3.1 * ph + 1.7 * th + 0.6) + 0.45 * math.sin(5.3 * ph - 2.3 * th + 2.0))
        z = c0.z + math.cos(th) * ((c0.z + 0.05) if th > math.pi / 2 else (rz + mas) * rel)
        return Vector((c0.x + ancho * math.cos(ph) * (rx + mas) * rel, c0.y + ancho * math.sin(ph) * (ry + mas) * rel, z))

    def concha(mas, bulto, k_r=1.0):
        return [en_capilla(math.pi * i / anillos, math.pi * j / lados, mas - (1 - k_r) * rx, bulto)
                for i in range(anillos + 1) for j in range(lados + 1)]

    def caras_concha(dentro_):
        out = []
        for i in range(anillos):
            for j in range(lados):
                a, b = i * (lados + 1) + j, (i + 1) * (lados + 1) + j
                out.append((a, a + 1, b + 1, b) if dentro_ else (a, b, b + 1, a + 1))
        return out

    vi = concha(0.14, 0.06)
    ve = concha(0.38, 0.13)
    barro.geometry(vi, caras_concha(True), "CortezaSombra")
    barro.geometry(ve, caras_concha(False), "CortezaSombra")
    canto_v, canto_c = [], []
    for i in range(anillos + 1):
        canto_v += [vi[i * (lados + 1)], ve[i * (lados + 1)], vi[i * (lados + 1) + lados], ve[i * (lados + 1) + lados]]
    for i in range(anillos):
        a = 4 * i
        canto_c += [(a, a + 4, a + 5, a + 1), (a + 2, a + 3, a + 7, a + 6)]
    barro.geometry(canto_v, canto_c, "CortezaSombra")
    # Por dentro, raíces finas pegadas al fondo del rincón (sin entrar en el elipsoide): no es una pared lisa.
    for k, (ph_g, grueso_d) in enumerate(((27.0, 0.085), (66.0, 0.05), (149.0, 0.07))):
        ph = math.radians(ph_g + rh.uniform(-6.0, 6.0))
        onda, fase_c = rh.uniform(0.15, 0.3), rh.uniform(0.0, 6.28)
        pts_c = [en_capilla(math.pi * (0.10 + 0.90 * i / 9), ph + onda * math.sin(i * 0.9 + fase_c), 0.085, 0.06)
                 for i in range(10)]
        rr = [grueso_d * (1 + 0.3 * math.sin(i * 1.3 + fase_c)) for i in range(10)]
        refs_c = [Vector((c0.x - q.x, c0.y - q.y, 0.3 * (c0.z - q.z))).normalized() for q in pts_c]
        tubo_marco(barro, pts_c, rr, [r * 1.5 for r in rr], refs_c, lados=6, mat="CortezaMedia", estrias=0.05, semilla=k)
    # La cortina: raíces de grosor y recorrido desiguales que nacen del tronco, pasan sobre el bulto y bajan a la arena.
    de_tronco = eje(0.86) + Vector((0.55, -0.75, 0.0))
    for k, ph_g in enumerate((16.0, 41.0, 60.0, 88.0, 113.0, 134.0, 166.0)):
        ph = math.radians(ph_g + rh.uniform(-5.0, 5.0))
        grueso = rh.uniform(0.11, 0.21)
        onda, fase_c = rh.uniform(0.06, 0.18), rh.uniform(0.0, 6.28)
        pts_c = [en_capilla(math.pi * (0.07 + 0.93 * i / 11), ph + onda * math.sin(i * 0.8 + fase_c), 0.46, 0.13)
                 for i in range(12)]
        pts_c = [pts_c[0].lerp(de_tronco, 0.75) + Vector((0, 0, 0.25))] + pts_c
        rr = [grueso * (0.75 + 0.5 * math.sin(math.pi * i / 12) + 0.25 * math.sin(i * 1.9 + fase_c)) for i in range(13)]
        refs_c = [Vector((q.x - c0.x, q.y - c0.y, 0.35 * (q.z - c0.z))).normalized() for q in pts_c]
        pts_c = [fuera_del_hueco(q, r) for q, r in zip(pts_c, rr)]
        tubo_marco(barro, pts_c, [r * 1.2 for r in rr], rr, refs_c, angulos=ANG_CORDON,
                   sombra=[SOMBRA_DESDE["raiz"]] * len(pts_c), media=[MEDIA_DESDE["raiz"]] * len(pts_c), estrias=0.05,
                   semilla=k)
    # Las dos raíces que se cruzan sobre la boca y bajan una por cada lado.
    dinteles = [
        ("dintel que baja por la derecha", [(0.25, -1.6, 3.15), (0.75, -2.45, 3.02), (1.45, -2.72, 3.08), (2.15, -2.75, 2.75),
                                            (2.62, -2.72, 2.05), (2.82, -2.62, 1.2), (2.99, -2.40, 0.3), (3.03, -2.34, -0.25)],
         (0.20, 0.10)),
        ("dintel que baja por la izquierda", [(2.55, -1.5, 3.0), (2.1, -2.4, 3.22), (1.35, -2.68, 2.92), (0.75, -2.70, 2.35),
                                              (0.50, -2.72, 1.5), (0.44, -2.76, 0.6), (0.42, -2.82, -0.25)],
         (0.17, 0.09)),
    ]
    for k, (nombre_d, ctrl_d, (r0, r1)) in enumerate(dinteles):
        pts_d, idx_d = catmull(ctrl_d, [4] * (len(ctrl_d) - 1))
        nd = len(pts_d)
        rr = [(r0 + (r1 - r0) * i / (nd - 1)) * (1 + 0.18 * math.sin(i * 0.9 + 2.0 * k)) for i in range(nd)]
        pts_d = [fuera_del_hueco(q, r) for q, r in zip(pts_d, rr)]
        refs_d = [Vector((q.x - c0.x, q.y - c0.y - 0.8, 0.6 * (q.z - c0.z))).normalized() for q in pts_d]
        tubo_marco(barro, pts_d, [r * 1.15 for r in rr], rr, refs_d, angulos=ANG_CORDON,
                   sombra=[SOMBRA_DESDE["raiz"]] * nd, media=[MEDIA_DESDE["raiz"]] * nd, estrias=0.05, semilla=5.0 + k)
        choques(nombre_d, pts_d, rr)
    # Dos raíces más por delante de la boca, una a cada lado y a distinta altura (la de la derecha queda en el aire:
    # debajo nacen los conductos), y un fleco de raicillas que cuelga de los dinteles: de frente la boca es un
    # hueco desigual entre raíces, no un arco.
    delante = [
        ("jamba de dentro, izquierda", [(1.05, -2.80, 2.95), (0.92, -2.98, 2.45), (0.78, -3.04, 1.7), (0.73, -3.06, 0.9),
                                        (0.72, -3.07, 0.2), (0.72, -3.09, -0.22)], (0.13, 0.08)),
        ("raíz colgante de la derecha", [(2.05, -2.82, 3.0), (2.30, -2.98, 2.45), (2.44, -3.02, 1.75), (2.47, -3.0, 1.2),
                                         (2.44, -2.98, 0.95)], (0.11, 0.05)),
    ]
    for k, (nombre_d, ctrl_d, (r0, r1)) in enumerate(delante):
        pts_d, idx_d = catmull(ctrl_d, [4] * (len(ctrl_d) - 1))
        nd = len(pts_d)
        rr = [(r0 + (r1 - r0) * i / (nd - 1)) * (1 + 0.15 * math.sin(i * 1.1 + k)) for i in range(nd)]
        pts_d = [fuera_del_hueco(q, r) for q, r in zip(pts_d, rr)]
        tubo_marco(barro, pts_d, [r * 1.1 for r in rr], rr, [Vector((0, -1, 0.2)).normalized()] * nd, angulos=ANG_CORDON,
                   sombra=[SOMBRA_DESDE["raiz"]] * nd, media=[MEDIA_DESDE["raiz"]] * nd, estrias=0.05, semilla=9.0 + k)
        choques(nombre_d, pts_d, rr)
    for k, x in enumerate((1.02, 1.24, 1.47, 1.66, 1.9, 2.12)):
        x += rh.uniform(-0.06, 0.06)
        baja = rh.uniform(0.25, 0.75)
        ctrl_f = [Vector((x, -2.74, 3.02)), Vector((x + rh.uniform(-0.05, 0.05), -2.96, 2.86))]
        h = 2.86
        while h > 2.86 - baja:
            h -= 0.16
            q = Vector((x + 0.04 * math.sin(h * 9.0 + k), -3.02, h))
            if fuera_del_hueco(q, 0.05, 0.10) != q:
                break
            ctrl_f.append(q)
        if len(ctrl_f) >= 3:
            pts_f = spline(ctrl_f, 2)
            barro.tube(pts_f, [0.055 * (1 - 0.65 * i / (len(pts_f) - 1)) for i in range(len(pts_f))], sides=5)

    # 5. La grieta (entre los dos labios) y las vetas doradas de los surcos: se devuelven para la pieza emisiva.
    grieta = []
    pasos_g = 16
    for k in range(pasos_g + 1):
        t = GRIETA_T[0] + (GRIETA_T[1] - GRIETA_T[0]) * k / pasos_g
        grieta.append((centro(labios[0], t), centro(labios[1], t), eje(t)))
    vetas = []
    rv = random.Random(8811)
    for _ in range(60):
        i = rv.randrange(N)
        a, b = cordones[i], cordones[(i + 1) % N]
        if a["papel"] == "labio" and b["papel"] == "labio":
            continue
        t0 = rv.uniform(0.46, 0.86)
        largo = rv.uniform(0.12, 0.30)
        linea = []
        for k in range(7):
            t = t0 + largo * k / 6
            if t > 0.97:
                break
            c1, c2 = centro(a, t), centro(b, t)
            sr1, st1 = semiejes(a, t)
            sr2, st2 = semiejes(b, t)
            d = (c2 - c1).length
            stm, srm = (st1 + st2) / 2, (sr1 + sr2) / 2
            if d / 2 >= stm * 0.98:
                continue
            alto = srm * math.sqrt(1 - (d / 2 / stm) ** 2)
            m = (c1 + c2) / 2
            e = eje(t)
            fuera = Vector((m.x - e.x, m.y - e.y, 0.0)).normalized()
            linea.append(m + fuera * (max(alto, 0.10) + 0.035))
        if len(linea) >= 3:
            vetas.append(linea)
    print(f"[arbol] tronco: {N} cordones raíz → cintura → brazo; vértices dentro del hueco: {dentro}; vetas: {len(vetas)}")
    return barro.v, barro.f, barro.m, brazos, puntas, grieta, vetas


def enciende_corteza(verts, caras, mats, luces, alcance=2.7):
    """La corteza que mira a un volumen de luz cercano pasa a `CortezaLuz`: los brazos y las guías se ven encendidos
    por la luz de dentro, como en la pintura, también sin las luces del motor."""
    cambiadas = 0
    for k, f in enumerate(caras):
        if mats[k] != "CortezaBlanca" or len(f) < 3:
            continue
        a, b, c = Vector(verts[f[0]]), Vector(verts[f[1]]), Vector(verts[f[-1]])
        centro = sum((Vector(verts[i]) for i in f), Vector()) / len(f)
        if centro.z < 3.9:
            continue
        n = (b - a).cross(c - a)
        if n.length < 1e-9:
            continue
        n.normalize()
        for (lc, (rx, ry, rh)) in luces:
            d = lc - centro
            dist = d.length
            if dist < alcance + max(rx, ry) and n.dot(d) / max(dist, 1e-6) > 0.42:
                mats[k] = "CortezaLuz"
                cambiadas += 1
                break
    return cambiadas



# ---------------------------------------------------------------- raíces del fondo (sustituyen al muro)


def construye_raices_fondo():
    """Las siete raíces que salen del dorso del tronco, pasan por encima de la línea del pretil (r 9,5–10, donde el
    árbol sustituye al muro) y bajan por fuera hasta hundirse en la tierra. Cada una es una trenza de dos cordones
    (los mismos del tronco, con el flanco oscuro), no un tubo liso. Devuelve vértices, caras, claves por cara, las
    puntas y los caminos."""
    barro = Malla()
    rumbos = [334.0, 343.0, 352.0, 2.0, 12.0, 21.0, 28.0]
    puntas = []
    rng = random.Random(9112026)
    caminos = []
    for k, b in enumerate(rumbos):
        br = math.radians(b)
        cruce = P(9.78 * math.sin(br), 9.78 * math.cos(br) - ESCENA_Z, 0.0)
        d = Vector((cruce.x, cruce.y, 0.0)).normalized()
        lado = Vector((-d.y, d.x, 0.0))
        ancho = (0.62, 0.48, 0.56, 0.66, 0.5, 0.58, 0.6)[k]
        alto_cruce = 0.40 + ancho * 0.85 + 0.08
        inicio = d * 0.9 + Vector((0, 0, 2.2 + 0.3 * math.sin(k)))
        ctrl = [inicio, d * 1.9 + Vector((0, 0, 1.7)), cruce - d * 0.55 + Vector((0, 0, alto_cruce + 0.1)),
                cruce + Vector((0, 0, alto_cruce)), cruce + d * 0.9 + Vector((0, 0, alto_cruce - 0.35)),
                cruce + d * 2.0 + lado * rng.uniform(-0.6, 0.6) + Vector((0, 0, -0.05)),
                cruce + d * 2.9 + lado * rng.uniform(-0.9, 0.9) + Vector((0, 0, -0.75))]
        pts, _idx = catmull(ctrl, [4] * (len(ctrl) - 1))
        n = len(pts)
        widths = [0.12 + (ancho - 0.12) * (1 - i / (n - 1)) ** 0.72 for i in range(n)]
        caminos.append((pts, widths))
        toca = None
        for hebra in (0, 1):
            hp, sr, st = [], [], []
            for i, q in enumerate(pts):
                t = i / (n - 1)
                tg = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
                s2 = Vector((0, 0, 1)).cross(tg)
                s2 = s2.normalized() if s2.length > 0.05 else Vector((1, 0, 0))
                n2 = tg.cross(s2).normalized()
                a = t * 3.2 * math.pi + k + math.pi * hebra
                w = widths[i]
                hp.append(q + s2 * (math.cos(a) * w * 0.42) + n2 * (math.sin(a) * w * 0.30))
                st.append(w * 0.60)
                sr.append(w * 0.52)
                # Por encima del pretil: en la franja del muro el fondo de la raíz queda sobre la albardilla.
                rr = math.hypot(hp[-1].x, hp[-1].y + ESCENA_Z)
                if 9.45 < rr < 10.1 and hp[-1].z - sr[-1] < 0.40:
                    toca = hp[-1].z - sr[-1]
            tubo_marco(barro, hp, sr, st, [Vector((0, 0, 1))] * n, angulos=ANG_CORDON,
                       sombra=[SOMBRA_DESDE["raiz"]] * n, media=[MEDIA_DESDE["raiz"]] * n, estrias=0.05,
                       semilla=k + 3.1 * hebra)
        if toca is not None:
            print(f"[choque] raíz del fondo {b:.0f}°: toca el pretil (fondo a {toca:.2f} m)")
        fin = pts[-1]
        for q0, q1, w0, w1 in zip(pts, pts[1:], widths, widths[1:]):
            if q0.z >= -0.40 > q1.z:
                s = (q0.z + 0.40) / (q0.z - q1.z)
                puntas.append((f"fondo {b:.0f}°", q0.lerp(q1, s), 2 * (w0 + (w1 - w0) * s)))
                break
        else:
            puntas.append((f"fondo {b:.0f}°", fin, 2 * widths[-1]))
    return barro.v, barro.f, barro.m, puntas, caminos


# ---------------------------------------------------------------- la copa: pisos de almohadillas
#
# Medidas sobre la pintura (rejillas a 4× del recorte del árbol, 770x450+385+10; dibujadas de vuelta sobre ella para
# comprobarlas): centro (px, py), ancho y alto en píxeles de cada almohadilla que se ve. Las «a» son las de la
# izquierda, las «c» las del centro, las «d» las de la derecha y las «e» rellenan huecos del primer repaso.
# De arriba abajo son los pisos pintados: la cima (filas 30–60), y luego repisas cada 30–35 px hasta las puntas de
# los lados (fila 256). Las tres últimas filas de cada lado (a17–a22, d08–d14) son las que cuelgan por delante de los
# brazos: el borde de delante de la copa, que por estar más cerca de la cámara se dibuja más abajo.
ALMOHADILLAS = [
    ("a01", 680, 62, 70, 22), ("a02", 613, 90, 48, 24), ("a03", 675, 88, 75, 28), ("a04", 555, 121, 50, 22),
    ("a05", 608, 120, 58, 34), ("a06", 676, 120, 76, 34), ("a07", 501, 152, 52, 36), ("a08", 552, 156, 50, 46),
    ("a09", 606, 158, 58, 42), ("a10", 675, 152, 80, 44), ("a11", 463, 187, 50, 30), ("a12", 511, 195, 48, 48),
    ("a13", 558, 200, 48, 40), ("a14", 428, 212, 58, 34), ("a15", 486, 235, 58, 34), ("a16", 537, 232, 46, 26),
    ("a17", 418, 256, 58, 32), ("a18", 470, 262, 70, 34), ("a19", 612, 240, 75, 44), ("a20", 675, 198, 80, 36),
    ("a2b", 672, 230, 64, 30), ("a21", 535, 290, 80, 54), ("a22", 613, 305, 42, 28),
    ("c01", 752, 42, 50, 28), ("c02", 800, 44, 50, 28), ("c03", 735, 62, 55, 30), ("c04", 852, 70, 65, 44),
    ("c05", 788, 80, 75, 40), ("c06", 762, 118, 75, 44), ("c07", 838, 118, 75, 44), ("c08", 912, 95, 55, 50),
    ("c09", 715, 158, 70, 54), ("c10", 790, 150, 70, 40), ("c11", 892, 150, 85, 50), ("c12", 832, 175, 55, 40),
    ("c13", 907, 190, 65, 40),
    ("d01", 927, 86, 75, 32), ("d02", 955, 104, 50, 42), ("d04", 1002, 138, 45, 35), ("d05", 1052, 158, 55, 45),
    ("d06", 988, 172, 75, 45), ("d07", 1062, 208, 75, 55), ("d08", 1120, 235, 40, 50), ("d09", 965, 230, 70, 30),
    ("d10", 1032, 246, 65, 52), ("d11", 1082, 256, 45, 32), ("d12", 903, 268, 105, 45), ("d13", 935, 302, 110, 32),
    ("d14", 1026, 285, 52, 30),
    ("e01", 585, 222, 44, 28), ("e02", 632, 192, 44, 30), ("e03", 990, 118, 50, 30), ("e04", 960, 205, 50, 26),
    ("e05", 1030, 192, 50, 30), ("e06", 1098, 198, 40, 40), ("e07", 776, 30, 44, 20), ("e09", 845, 150, 40, 30),
]

# La envolvente de la copa (centros de las almohadillas), ajustada al contorno pintado: a los lados las del borde están
# en x = −9,15 y +8,86 (píxeles 418 y 1120) y, de fuera adentro, a 3,7–4,2 / 4,8 / 5,5 / 6,4 / 7,2 / 8,0 / 8,5 m; las del
# borde de delante (a21, a22, d13, d14) piden 5,6 m de fondo si están a 4,15 m de alto.
COPA_X0, COPA_A, COPA_B = -0.15, 9.0, 5.6


def copa_r(x, y):
    """Radio normalizado (1 en el borde) de un punto de la planta."""
    return math.hypot((x - COPA_X0) / COPA_A, y / COPA_B)


def copa_h(r):
    """Alto del centro de las almohadillas a ese radio: 9,0 en la cima, 4,16 en el borde, que cuelga."""
    if r > 1.02:
        return 4.16 - 6.0 * (r - 1.02)
    return 9.0 - 4.14 * r ** 1.78 - 0.7 * _suave(0.9, 1.02, r)


def sitio_pintado(px, py):
    """Dónde corta la envolvente el rayo del píxel (px, py), viniendo desde la cámara de la pintura (el frente). Si
    no la corta (almohadillas del contorno), el punto del rayo que más se le acerca. Devuelve (punto P, holgura)."""
    mejor, dmin, previo = None, 1e9, None
    y = -7.5
    while y <= 3.5:
        q = de_pintura(px, py, y)
        r = copa_r(q.x, q.y)
        if r <= 1.08:
            g = q.z - copa_h(r)
            if g <= 0.0:
                if previo is not None:
                    y0, g0 = previo
                    return de_pintura(px, py, y0 + (y - y0) * g0 / (g0 - g)), 0.0
                return q, 0.0
            if g < dmin:
                mejor, dmin = q, g
            previo = (y, g)
        else:
            previo = None
        y += 0.05
    return mejor, dmin


def _tono(q):
    """0 lejos de la luz (lila), 1 junto a la cruz (blanco y crema).
    Ronda 5: la altura pesa más. En la pintura lo cálido son los pisos de alrededor de la cruz (hasta unos 8 m) y lo alto
    de la copa es blanco lila, frío: (233, 199, 211). Con el peso de antes (1,0 por metro desde 7,2) las almohadillas de la
    cima salían con tono 1, en crema y con el filo dorado, y desde la cámara de la pintura la cima se veía melocotón
    (249, 207, 193). Ahora, 3,0 por metro desde 6,4 (con 2,2 desde 6,6 las de 8,5 m seguían en 0,9 y un tercio de las
    hojas de la cima eran FlorCalida): la cima queda en 0,2–0,5 (blanca con el borde lila, como la pintada) y los pisos de
    alrededor de la cruz, hasta 7,7 m, siguen por encima de 0,9."""
    d = math.sqrt((q.x - 0.3) ** 2 + (0.8 * (q.y + 1.5)) ** 2 + (3.0 * max(0.0, q.z - 6.4)) ** 2)
    return 1.0 - _suave(3.4, 7.8, d)


# Ronda 6. Las luces cálidas de la escena que alcanzan la copa, para saber qué matas llevan el faldón dorado: las tres del
# árbol (una por grupo de volúmenes de `LUCES`, como las pone BuildCorazonLights) y el resplandor sobre la arena (CArenaPool,
# en coordenadas de la escena: x, y, z, intensidad y alcance). Si el constructor las cambia, aquí solo cambia el reparto de
# tonos.
GRUPOS_DE_LUZ = ((0, 5), (1, 3, 6), (2, 4, 7))
RESPLANDOR_ARENA = ((0.0, 6.5, -1.0, 22.0, 13.0), (6.5, 4.5, 0.0, 10.0, 10.5), (3.25, 4.5, -5.63, 10.0, 10.5),
                    (-3.25, 4.5, -5.63, 10.0, 10.5), (-6.5, 4.5, 0.0, 10.0, 10.5))
ALTO_MATA = 0.72                 # alto de una mata de faldón y una grada, de yema a yema


def _luces_calidas():
    """[(sitio P, intensidad, alcance)] de las luces cálidas."""
    out = []
    for g, miembros in enumerate(GRUPOS_DE_LUZ):
        radios = [max(LUCES[i][1]) for i in miembros]
        centro = sum((LUCES[i][0] * r for i, r in zip(miembros, radios)), Vector()) / sum(radios)
        aparta = max((LUCES[i][0] - centro).length for i in miembros)
        out.append((centro, 4.0 if g == 0 else 0.5 + 0.7 * sum(radios), 4.5 + 3.0 * sum(radios) + aparta))
    for (x, y, z, intensidad, alcance) in RESPLANDOR_ARENA:
        out.append((P(x - SITIO[0], z - ESCENA_Z, y), intensidad, alcance))
    return out


def _calor(al):
    """Cuánto dorado lleva la mata por debajo (0–1). En la pintura el faldón es dorado junto a la cruz (`_tono`) y en la
    mitad baja de la copa por delante, hasta las puntas de los lados: ahí lo alumbra desde abajo el resplandor de la
    arena. Lo segundo sale de las propias luces (con la atenuación del sombreador): donde no llegan, una flor dorada se
    ve parda."""
    c = al["c"]
    total = 0.0
    for (q, intensidad, alcance) in _luces_calidas():
        d2 = (q - c).length_squared
        ventana = max(0.0, 1.0 - (d2 / (alcance * alcance)) ** 2) ** 2
        total += intensidad * min(1.0, ventana / max(d2, 1e-6))
    baja = 1.0 - _suave(5.4, 6.4, c.z)
    return max(al["tono"], baja * _suave(0.15, 0.55, total))


def _frio(al):
    """Cuánto lila lleva la mata (0–1): los lados de la copa desde unos 4 m del eje, y antes por la izquierda (medido en
    Unity contra la pintura: a x = −4 la copa pintada ya es lila, (216, 192, 231); a x = +4, todavía blanca rosada)."""
    c = al["c"]
    return _suave(0.45, 0.85, math.hypot((c.x - 1.0) / 7.0, c.y / 5.6))


def _zona(al):
    """La paleta de la mata (`corazon_flor.PALETAS`): cálida donde llega la luz del tronco o el resplandor de la arena,
    fría en el borde de fuera, templada (blanca rosada) en lo demás. El corte va por mata, corrido al azar para que no
    dibuje una raya."""
    u = random.Random(al["k"] * 31 + 7).uniform(-0.12, 0.12)
    c = al["c"]
    # Visto en Unity contra la pintura: el crema no sube de unos 7,5 m (lo alto del centro es blanco rosado) ni llega al
    # borde de la derecha, que es lila desde x = 7 (por la izquierda sí alcanza la punta del lóbulo bajo).
    calor = (_calor(al) - 0.3 * max(0.0, c.z - 6.6)) * (1.0 - _suave(5.5, 7.5, c.x))
    if calor + u > 0.62:
        return "calida"
    return "fria" if _frio(al) + u > 0.5 else "templada"


def medidas_mata(al):
    """De la almohadilla medida (centro en la envolvente, semiejes a y b) a la mata: (base, (a, b)). El ancho es el
    medido. El fondo no: las rondas 3 a 5 lo sacaron del alto pintado suponiendo 0,56 m de grueso, y la mata de manos es
    más alta (0,72 m o más), así que con ese fondo se vería más alta que la pintada: se vuelve a sacar del alto pintado
    (visto con 20° de picado: alto visto = 0,94 · alto + 0,68 · fondo), sin bajar de 0,45 m ni pasar del anterior. La
    base (el pie del faldón) queda un palmo por debajo del centro medido."""
    b = al["b"]
    if al["pintada"]:
        b = max(0.45, min(b, (al["alto_visto"] - 0.94 * ALTO_MATA) / 0.68))
    return al["c"] - al["arriba"] * 0.08, (al["a"], b)


def como_otra(al):
    """La mata como elipsoide alineado con los ejes de Unity (centro, semiejes), para que sus vecinas no pongan manos
    dentro de ella y sepan qué les queda debajo."""
    centro = a_unity(al["base"] + Vector((0.0, 0.0, 0.15)))
    a, b = al["radios"]
    if al["pintada"]:
        return (centro, (a, 0.45, b))
    m = 0.5 * (a + b)
    return (centro, (m, 0.45, m))


def almohadillas_pintadas():
    """Las medidas de `ALMOHADILLAS`, en metros: cada una donde está pintada."""
    out = []
    F = PINTURA["F"]
    for (nombre, px, py, w, h) in ALMOHADILLAS:
        q, holgura = sitio_pintado(px, py)
        escala = F / (q.y + ESCENA_Z - PINTURA["CAM_Z"])          # px por metro a ese fondo
        # Las elipses medidas son el cuerpo de cada almohadilla; sus hojas llegan algo más allá. (En la ronda 3
        # crecían un 24 % en la mitad alta y, vistas en Unity, se fundían en una masa sin pisos.)
        crece = 1.10 if py < 150 else (1.08 if py < 215 else 1.05)
        a = 0.5 * w / escala * crece
        # El alto pintado es el grueso (0,56) más el fondo visto a 17,6° de elevación.
        fondo = (h / escala - 0.953 * 0.56) / 0.302
        b = max(0.6 * a, min(1.2 * a, max(0.55, min(1.2, fondo / 2.0)) * crece))
        r = copa_r(q.x, q.y)
        fuera = Vector(((q.x - COPA_X0) / COPA_A ** 2, q.y / COPA_B ** 2, 0.0))
        fuera = fuera.normalized() if fuera.length > 1e-6 else Vector((0.0, -1.0, 0.0))
        # Escalones: en la mitad alta, cada almohadilla sube o baja un cuarto de metro respecto a su vecina, para que
        # el faldón en sombra de la de atrás asome por encima de la de delante.
        if r < 0.80:
            salto = (0.26 if len(out) % 2 else -0.22) * (1.0 if r > 0.3 else 0.4)
            q = P(q.x, q.y, q.z + salto)
        out.append(dict(nombre=nombre, c=q, a=a, b=b, t=0.28, e1=Vector((1.0, 0.0, 0.0)), e2=Vector((0.0, 1.0, 0.0)),
                        fuera=fuera, r=r, px=px, py=py, holgura=holgura, pintada=True, alto_visto=h / escala))
    return out


PISOS_DORSO = [4.15, 4.95, 5.75, 6.5, 7.2, 7.9, 8.5]


def almohadillas_del_dorso(pintadas, rng):
    """Lo que la pintura no enseña (el dorso y lo alto de los lados): los mismos pisos, en corros a 4,15 / 4,95 / … /
    8,5 m sobre la misma envolvente, con una almohadilla cada 2 m. Ninguna en el frente (ahí mandan las medidas, y el
    frente bajo es la boca de la copa) ni encima de una medida."""
    out = []
    for k, h in enumerate(PISOS_DORSO):
        lo, hi = 0.0, 1.02
        for _ in range(40):
            m = (lo + hi) / 2
            if copa_h(m) > h:
                lo = m
            else:
                hi = m
        r = (lo + hi) / 2
        per = 2 * math.pi * math.sqrt((COPA_A ** 2 + COPA_B ** 2) / 2) * r
        n = max(3, round(per / 2.0))
        fase = rng.uniform(0.0, 1.0)
        for j in range(n):
            f = 2 * math.pi * (j + fase + rng.uniform(-0.18, 0.18)) / n
            rr = r * rng.uniform(0.97, 1.03)
            x, y = COPA_X0 + COPA_A * rr * math.cos(f), COPA_B * rr * math.sin(f)
            if y < -0.3:
                continue
            c = P(x, y, h + rng.choice((-0.26, 0.24)) + rng.uniform(-0.06, 0.06))
            a, b = rng.uniform(0.95, 1.2), rng.uniform(0.65, 0.85)
            if any(((x - m["c"].x) / (m["a"] + 0.85)) ** 2 + ((y - m["c"].y) / (m["b"] + 0.85)) ** 2 < 1.0
                   and abs(c.z - m["c"].z) < 0.75 for m in pintadas):
                continue
            tang = Vector((-COPA_A * math.sin(f), COPA_B * math.cos(f), 0.0)).normalized()
            fuera = Vector((math.cos(f) / COPA_A, math.sin(f) / COPA_B, 0.0)).normalized()
            out.append(dict(nombre=f"p{k}_{j}", c=c, a=a, b=b, t=0.28, e1=tang, e2=fuera, fuera=fuera, r=rr,
                            pintada=False))
    out.append(dict(nombre="cima_dorso", c=P(COPA_X0 + 0.3, 1.5, 8.85), a=1.1, b=0.8, t=0.28, e1=Vector((1, 0, 0)),
                    e2=Vector((0, 1, 0)), fuera=Vector((0, 1, 0)), r=0.25, pintada=False))
    return out


def almohadillas_de_dentro(rng):
    """Segunda capa, 0,75 m por debajo de la de fuera y al tresbolillo, bajo los pisos altos (radio < 0,66): lo que se
    ve por los huecos entre las almohadillas de arriba es follaje encendido, no el cielo. No baja de 6,3 m en el
    frente: la boca de la copa sigue abierta."""
    out = []
    for k, r in enumerate((0.16, 0.34, 0.50)):
        per = 2 * math.pi * math.sqrt((COPA_A ** 2 + COPA_B ** 2) / 2) * r
        n = max(3, round(per / 2.3))
        fase = rng.uniform(0.0, 1.0)
        for j in range(n):
            f = 2 * math.pi * (j + fase + rng.uniform(-0.15, 0.15)) / n
            x, y = COPA_X0 + COPA_A * r * math.cos(f), COPA_B * r * math.sin(f)
            if r > 0.6 and y < -1.0:
                continue
            c = P(x, y, copa_h(r) - 0.75 + rng.uniform(-0.1, 0.1))
            tang = Vector((-COPA_A * math.sin(f), COPA_B * math.cos(f), 0.0)).normalized()
            fuera = Vector((math.cos(f) / COPA_A, math.sin(f) / COPA_B, 0.0)).normalized()
            out.append(dict(nombre=f"i{k}_{j}", c=c, a=rng.uniform(1.0, 1.25), b=rng.uniform(0.8, 1.0), t=0.26, e1=tang,
                            e2=fuera, fuera=fuera, r=r, pintada=False, dentro=True))
    return out


def parte_de(x):
    return "O" if x < -3.2 else ("E" if x > 3.2 else "C")


def punto_de_rama(brazos, c, techo=None):
    """Punto de brazo más cercano a `c` (para colgar la ramilla de una almohadilla); mejor si queda por debajo."""
    mejor, dmin = None, 1e9
    for pts, rr in brazos:
        for q, r in zip(pts[::2], rr[::2]):
            if techo is not None and q.z > techo:
                continue
            d = (q - c).length + 0.8 * max(0.0, q.z - c.z)
            if d < dmin:
                mejor, dmin = (q, r), d
    return mejor if mejor is not None else (None, None)


def ramilla(p, ctrl, r0, r1, lados=4, pasos=2, mat="CortezaBlanca"):
    """Ramilla de pocos lados (entre los pisos se ve como un trazo), en el marco P. Devuelve sus triángulos."""
    pts = spline(ctrl, pasos)
    n = len(pts)
    verts, caras = [], []
    for i, q in enumerate(pts):
        tg = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = tg.cross(Vector((0, 0, 1)))
        u = u.normalized() if u.length > 1e-3 else Vector((1, 0, 0))
        v = tg.cross(u).normalized()
        r = r0 + (r1 - r0) * i / (n - 1)
        for j in range(lados):
            a = 2 * math.pi * j / lados + 0.4
            verts.append(a_unity(q + (u * math.cos(a) + v * math.sin(a)) * r))
    for i in range(n - 1):
        for j in range(lados):
            caras.append((i * lados + j, i * lados + (j + 1) % lados, (i + 1) * lados + (j + 1) % lados, (i + 1) * lados + j))
    p.mesh(verts, caras, mat, smooth=True)
    return 2 * lados * (n - 1)


# Ramas a la vista entre los pisos altos, medidas en la pintura (píxeles): allí se ven tramos de brazo y horquillas,
# pardos contra el follaje, por toda la copa y no solo por la boca. Cada una corre 0,36 m por delante de la envolvente
# (entre el faldón de una almohadilla y el lomo de la de delante) y nace del brazo de verdad que tiene detrás.
RAMAS_A_LA_VISTA = [
    [(712, 195), (690, 180), (660, 172), (635, 168), (600, 152), (565, 140)],
    [(660, 172), (650, 148), (632, 130), (612, 120)],
    [(765, 200), (760, 165), (757, 150), (765, 110), (770, 80)],
    [(757, 150), (740, 135), (728, 125), (705, 115)],
    [(813, 185), (825, 160), (830, 130), (840, 105)],
    [(825, 160), (850, 160), (875, 165), (900, 166), (922, 150), (950, 135)],
    [(925, 216), (926, 190), (922, 170), (915, 150)],
    [(635, 215), (620, 212), (582, 201), (545, 192), (505, 190)],
    [(975, 202), (985, 180), (1000, 160)],
    [(1000, 198), (1025, 196), (1055, 196)],
    [(540, 222), (560, 240), (575, 255)],
    [(1000, 160), (1010, 140), (1020, 128)],
    [(1040, 182), (1060, 170), (1075, 160)],
    [(770, 80), (760, 62), (745, 55)],
    [(770, 80), (785, 62), (800, 55)],
    [(705, 115), (680, 105), (660, 98)],
    [(840, 105), (860, 95), (885, 90)],
    [(875, 165), (890, 140), (900, 125)],
    [(505, 190), (480, 200), (455, 205)],
    [(582, 201), (570, 180), (560, 165)],
]


def ramas_a_la_vista(partes, brazos):
    rng = random.Random(60411)
    n = 0
    for k, linea in enumerate(RAMAS_A_LA_VISTA):
        medidos = []
        for (px, py) in linea:
            q, _h = sitio_pintado(px, py)
            medidos.append(de_pintura(px, py, q.y - 0.36) - Vector((0, 0, 0.15)))
        # Ninguna rama es recta: entre cada dos puntos medidos, uno corrido de lado y de alto.
        ctrl = [medidos[0]]
        for qa, qb in zip(medidos, medidos[1:]):
            d = qb - qa
            lado = Vector((-d.z, 0.0, d.x))
            lado = lado.normalized() if lado.length > 1e-3 else Vector((1, 0, 0))
            ctrl += [qa.lerp(qb, 0.5) + lado * (rng.uniform(-0.16, 0.16) * d.length), qb]
        nace, _r = punto_de_rama(brazos, ctrl[0])
        if nace is not None and (nace - ctrl[0]).length < 4.5:
            ctrl = [nace] + ctrl
        parte = parte_de(sum(q.x for q in ctrl) / len(ctrl))
        # Ronda 5: en CortezaMedia. En la pintura estas ramas son pardo gris medio (146, 115, 113), como los hombros del
        # tronco (160, 122, 115); en CortezaSombra salían casi negras, (77, 50, 50), y la copa se llenaba de rayas oscuras.
        ramilla(partes[parte], ctrl, 0.105, 0.04, lados=5, pasos=3, mat="CortezaMedia")
        # Una horquilla corta, curva, hacia arriba y a un lado.
        m = ctrl[(2 * len(ctrl)) // 3]
        s_ = 1 if k % 2 else -1
        ramilla(partes[parte], [m, m + Vector((0.22 * s_, -0.03, 0.22)), m + Vector((0.34 * s_, 0.0, 0.52)),
                                m + Vector((0.30 * s_, 0.05, 0.80))], 0.05, 0.022, lados=4, pasos=2, mat="CortezaMedia")
        n += 1
    print(f"[copa] ramas a la vista entre los pisos altos: {n}")


def construye_copa(partes, brazos, detalle=True):
    """Coloca las almohadillas (las pintadas, las del dorso y las de dentro), cada una con su ramilla. Devuelve la lista."""
    rng = random.Random(1532026)
    pintadas = almohadillas_pintadas()
    dorso = almohadillas_del_dorso(pintadas, rng)
    interior = almohadillas_de_dentro(rng)
    todas = pintadas + dorso + interior
    (cx, cy), _alto = CONSERVADOR
    tris = {"O": 0, "C": 0, "E": 0}
    cuenta = {"O": 0, "C": 0, "E": 0}
    manos, zonas = {}, {}
    nram = 0
    # Primera pasada: el sitio definitivo, el tono, la zona y las medidas de cada mata (al hacer una hay que saber dónde
    # están todas las demás).
    print("[copa] almohadilla   px   py →      x      y   alto   radio  ancho  fondo  holgura  zona")
    for k, al in enumerate(todas):
        c = al["c"]
        # Sobre el Conservador (x −0,6…2,6; y −4,3…−3,1; astas a 3,8–4,0) nada baja de 4,3.
        if (cx - 1.6 - al["a"] < c.x < cx + 1.6 + al["a"]) and (cy - 0.6 - al["b"] < c.y < cy + 0.6 + al["b"]):
            bajo = c.z - al["t"] - 0.45
            if bajo < 4.3:
                print(f"[copa] {al['nombre']}: sube {4.3 - bajo:.2f} m para no rozar al Conservador")
                c = P(c.x, c.y, c.z + 4.3 - bajo)
                al["c"] = c
        vence = math.radians(5.0 + 11.0 * min(1.0, al["r"]))
        al["arriba"] = (Vector((0, 0, 1)) * math.cos(vence) + al["fuera"] * math.sin(vence)).normalized()
        tono = _tono(c)
        if al.get("dentro"):
            tono = max(tono, 0.72)
        al["tono"] = tono
        al["k"] = k
        al["zona"] = _zona(al)
        al["base"], al["radios"] = medidas_mata(al)
        zonas[al["zona"]] = zonas.get(al["zona"], 0) + 1
        if al["pintada"]:
            print(f"[copa] {al['nombre']:10s} {al['px']:5d} {al['py']:4d} → {c.x:+6.2f} {c.y:+6.2f} {c.z:6.2f}   "
                  f"{al['r']:.2f}  {2 * al['radios'][0]:5.2f}  {2 * al['radios'][1]:5.2f}  {al['holgura']:+.2f}  {al['zona']}")
    for k, al in enumerate(todas):
        c = al["c"]
        parte = parte_de(c.x)
        if detalle:
            # La mata entera en las medidas en la pintura; más rala en las del dorso; solo faldón y una grada en las de
            # dentro, que se ven a trozos entre las demás. (Las de dentro ya no van enteras en sombra: cada mata trae su
            # sombra, el tambor, y lo que la pintura enseña entre los pisos de arriba son más flores encendidas.)
            nivel = 0 if al["pintada"] else (2 if al.get("dentro") else 1)
            otras = [como_otra(o) for o in todas if o is not al and (o["c"] - c).length < 3.2]
            tris[parte] += mata_flor(partes[parte], a_unity(al["base"]), a_unity(al["e1"]), a_unity(al["e2"]), a_unity(al["arriba"]),
                                     al["radios"], semilla=600 + k, zona=al["zona"], otras=otras,
                                     radio=RADIO_MANO * (1.0, 1.08, 1.15)[nivel], nivel=nivel, cuenta=manos)
        else:
            # Fase de estructura: el bulto de cada mata, para superponerlo a la pintura.
            centro, radios = como_otra(al)
            antes = len(partes[parte].bm.faces)
            elipsoide(partes[parte], centro, radios, "FlorBlanca", semilla=k, subdiv=1)
            tris[parte] += len(partes[parte].bm.faces) - antes
        cuenta[parte] += 1
        # La ramilla: del brazo más cercano que quede por debajo a la panza de la almohadilla, con un codo.
        vientre = c - Vector((0, 0, al["t"] * 0.5))
        q, r = punto_de_rama(brazos, vientre)
        if q is not None and 0.35 < (q - vientre).length < 1.7:
            # Sale del brazo siguiendo su rumbo, se curva y entra en la almohadilla por debajo: una horquilla, no un palo.
            de = (vientre - q)
            lado = Vector((-de.y, de.x, 0.0))
            lado = lado.normalized() * rng.uniform(-0.3, 0.3) * de.length if lado.length > 1e-3 else Vector()
            m1 = q + de * 0.35 + lado + Vector((0, 0, -0.10 * de.length))
            m2 = q + de * 0.75 + lado * 0.4 + Vector((0, 0, -0.16 * de.length))
            r0 = max(0.06, min(0.13, r * 0.7))
            # Ronda 5: todas en CortezaMedia (en la pintura ninguna ramilla de la copa es negra).
            mat = "CortezaMedia"
            tris[parte] += ramilla(partes[parte], [q, m1, m2, vientre], r0, 0.04, lados=5, pasos=3, mat=mat)
            nram += 1
    if detalle:
        ramas_a_la_vista(partes, brazos)
    print(f"[copa] {len(pintadas)} almohadillas medidas en la pintura, {len(dorso)} del dorso y {len(interior)} de dentro "
          f"(O {cuenta['O']}, C {cuenta['C']}, E {cuenta['E']}); {nram} ramillas; triángulos {tris}")
    print(f"[copa] zonas de tono: {zonas}; manos por fila: {manos}")
    return todas


# ---------------------------------------------------------------- luz, grieta, enredadera

# Volúmenes de luz: centro P y semiejes (x, fondo, alto). Los tres primeros están donde la pintura enseña luz entre
# las ramas: entre las dos guías (píxeles 772–808 × 192–225, lo más brillante del cuadro), detrás de la guía de la
# izquierda (705–730 × 150–165) y entre los dos brazos de la derecha (855–920 × 185–230). El constructor pone una luz
# puntual en cada uno (mismos ocho nombres que en la ronda 2).
LUCES = [
    (P(0.45, 0.7, 5.0), (1.0, 0.9, 0.85)),       # cruz
    (P(-1.7, 0.5, 5.9), (0.8, 0.75, 0.6)),       # brazo oeste
    (P(2.4, 0.5, 4.75), (0.85, 0.8, 0.6)),       # brazo este
    (P(-4.0, 0.2, 4.25), (0.7, 0.7, 0.5)),       # punta oeste
    (P(5.0, 0.3, 4.45), (0.7, 0.7, 0.5)),        # punta este
    (P(0.2, 2.6, 5.6), (0.95, 0.9, 0.7)),        # atrás
    (P(-3.0, 2.3, 5.6), (0.75, 0.75, 0.55)),     # atrás oeste
    (P(3.2, 2.2, 5.7), (0.75, 0.75, 0.55)),      # atrás este
]


def construye_luz(p, almohadillas):
    """Cada volumen de luz en grumos (uno grande y uno o dos pequeños, abollados): entre las ramas se ve como un
    resplandor de borde roto, no como un disco. Y un destello pequeño escondido bajo la panza de las almohadillas de
    junto a la cruz: es la luz que asoma entre un piso y el siguiente.
    Ronda 5: en Unity el material es resplandor (Shaders/LuzCorazon.shader: brillo según cuánto mira cada punto a quien
    lo ve, nada en la silueta). Con un relieve de 0,34 los bollos hacían manchas sin luz dentro del volumen; con 0,20 el
    borde sigue roto y el brillo cae parejo hacia fuera."""
    rng = random.Random(4242)
    for k, (c, (rx, rz, rh)) in enumerate(LUCES):
        elipsoide(p, a_unity(c), (rx * 0.74, rh * 0.78, rz * 0.74), "ArbolLuz", semilla=k, relieve=0.20, subdiv=2,
                  frecuencia=2.3)
        for s in range(2 if k < 3 else 1):
            a = rng.uniform(0, 2 * math.pi)
            off = P(math.cos(a) * rx * 0.42, math.sin(a) * rz * 0.42, rng.uniform(-0.25, 0.2) * rh)
            elipsoide(p, a_unity(c + off), (rx * 0.5, rh * 0.55, rz * 0.5), "ArbolLuz", semilla=k * 7 + s + 1,
                      relieve=0.20, subdiv=2, frecuencia=2.6)
    cerca = sorted((al for al in almohadillas if al.get("tono", 0.0) > 0.55), key=lambda al: -al["tono"])
    puestos = 0
    for k, al in enumerate(cerca):
        if puestos >= 16:
            break
        if k % 2:
            continue
        # Metido entre las hojas de la panza: asoma como un brillo entre hojas, no como un bulto liso.
        c = al["c"] - Vector((0, 0, al["t"] + 0.10)) - al["fuera"] * 0.2
        elipsoide(p, a_unity(c), (0.30, 0.13, 0.26), "ArbolLuz", semilla=90 + k, relieve=0.3, subdiv=1, frecuencia=2.4)
        puestos += 1
    print(f"[arbol] luz: {len(LUCES)} volúmenes con luz del constructor y {puestos} destellos bajo las almohadillas")


def en_corteza(bvh, q, separa=0.0):
    hit, n, _i, _d = bvh.find_nearest(Vector(q))
    if hit is None:
        return None, None
    return hit + n * separa, n


def construye_grieta(p, grieta, vetas, bvh, bvh_fondo):
    """La pieza emisiva de la corteza: la hendidura encendida entre los dos cordones del frente (1,45–3,55 m, 0,25 de
    luz en el centro; los flancos de los cordones son sus labios), las vetas doradas que corren por los surcos entre
    cordones, los goterones de savia y las motas."""
    verts, caras, mats = [], [], []
    # La hendidura: una cinta metida 0,14 m entre los dos labios, blanca en el centro y dorada en los bordes.
    for k, (c1, c2, e) in enumerate(grieta):
        m = (c1 + c2) / 2
        fuera = Vector((m.x - e.x, m.y - e.y, 0.0)).normalized()
        lado = c2 - c1
        w = lado.length / 2 * 0.95
        lado.normalize()
        q = m + fuera * 0.20
        base = len(verts)
        verts += [q - lado * w - fuera * 0.07, q - lado * w * 0.35 + fuera * 0.02, q + lado * w * 0.35 + fuera * 0.02,
                  q + lado * w - fuera * 0.07]
        if k:
            a = base - 4
            caras += [(a, a + 1, base + 1, base), (a + 1, a + 2, base + 2, base + 1), (a + 2, a + 3, base + 3, base + 2)]
            mats += ["SaviaLuz", "ArbolLuz", "SaviaLuz"]
    # Vetas de los surcos: cordón fino de tres lados que asoma del fondo de cada pliegue.
    m_v = Malla()
    for linea in vetas:
        n = len(linea)
        m_v.tube(spline(linea, 2), [0.025 + 0.07 * math.sin(math.pi * i / (2 * (n - 1))) for i in range(2 * (n - 1) + 1)],
                 sides=3, caps=True)
    base = len(verts)
    verts += [Vector(v) for v in m_v.v]
    caras += [tuple(base + i for i in f) for f in m_v.f]
    mats += ["SaviaLuz"] * len(m_v.f)
    # Motas de 4–14 cm, alargadas a lo largo de la fibra, sobre la corteza del tronco, las raíces y las del fondo.
    rng = random.Random(77)
    puestas = 0
    for intento in range(1200):
        if puestas >= 110:
            break
        a = rng.uniform(0, 2 * math.pi)
        z = rng.uniform(0.1, 4.6)
        arbol = bvh if rng.random() < 0.82 else bvh_fondo
        origen = Vector((math.cos(a) * 9.0, math.sin(a) * 9.0, z))
        if arbol is bvh_fondo:
            origen = Vector((rng.uniform(-5, 5), rng.uniform(1.0, 5.5), 4.0))
            hit, n, _i, _d = arbol.ray_cast(origen, Vector((0, 0, -1)), 10.0)
        else:
            hit, n, _i, _d = arbol.ray_cast(origen, Vector((-math.cos(a), -math.sin(a), 0.0)), 12.0)
        if hit is None or hit.z < 0.05:
            continue
        c, _ = HUECO
        if abs(hit.x - c.x) < 1.2 and hit.y < -1.2 and hit.z < 3.0:
            continue
        sube = Vector((0, 0, 1)) - n * n.z
        sube = sube.normalized() if sube.length > 1e-3 else Vector((1, 0, 0))
        lado = n.cross(sube).normalized()
        largo, ancho = rng.uniform(0.05, 0.16), rng.uniform(0.035, 0.06)
        q = hit + n * 0.008
        base = len(verts)
        verts += [q + sube * largo * 0.5, q + lado * ancho * 0.5, q - sube * largo * 0.5, q - lado * ancho * 0.5,
                  q + n * 0.014]
        caras += [(base, base + 1, base + 4), (base + 1, base + 2, base + 4), (base + 2, base + 3, base + 4),
                  (base + 3, base, base + 4)]
        mats += ["SaviaLuz"] * 4
        puestas += 1
    # Goterones de savia del usuario (sap_ribbon): bajan por la corteza del frente y de los lados.
    for k in range(36):
        a = math.radians(rng.uniform(190, 350) if k < 26 else rng.uniform(10, 170))
        z0 = rng.uniform(0.35, 3.2)
        hit, n, _i, _d = bvh.ray_cast(Vector((math.cos(a) * 9.0, math.sin(a) * 9.0, z0)),
                                      Vector((-math.cos(a), -math.sin(a), 0.0)), 12.0)
        if hit is None:
            continue
        c, _ = HUECO
        if abs(hit.x - c.x) < 1.2 and hit.y < -1.2 and hit.z < 3.0:
            continue
        linea, q = [], hit
        largo = rng.uniform(0.45, 1.1)
        for s in range(7):
            q2, _n2 = en_corteza(bvh, q + Vector((0.02 * math.sin(s * 1.7 + k), 0.0, -largo / 6.0 * (s > 0))), 0.012)
            if q2 is None:
                break
            linea.append(q2)
            q = q2
        if len(linea) > 2:
            anchos = [0.03 + 0.06 * math.sin(math.pi * i / (len(linea) - 1)) for i in range(len(linea))]
            sap_ribbon(bvh, linea, anchos, verts, caras, mats, "SaviaLuz")
    a_pieza(p, verts, caras, "SaviaLuz", liso=True, mats=mats)
    print(f"[arbol] grieta de {H_CRUZ * GRIETA_T[0]:.2f} a {H_CRUZ * GRIETA_T[1]:.2f} m; vetas de surco: {len(vetas)}; motas: {puestas}")


def construye_enredadera(p, bvh):
    """La fibra oscura que cruza el tronco en diagonal (medida en la pintura: del píxel (682, 345) al (787, 290)):
    sube de la arena por la raíz F2, cruza el frente por encima de la grieta, da la vuelta por la derecha y baja por
    detrás. Ø 0,12 que adelgaza en las puntas, espinas romas cada 0,3 m y una rama corta que se mete en la grieta."""
    ctrl = [(-2.55, -1.95, -0.06), (-2.45, -1.85, 0.9), M(682, 345, -1.75), M(720, 330, -1.6), M(750, 318, -1.5),
            M(775, 303, -1.45), M(787, 290, -1.4), (0.75, -1.25, 3.55), (1.25, -0.5, 3.65), (1.25, 0.6, 3.3),
            (0.8, 1.35, 2.7), (0.35, 1.6, 1.9), (0.1, 1.9, 1.0), (0.0, 2.3, 0.05)]
    pts = spline(ctrl, 6)
    # Pegada a la corteza: cada punto se lleva a 5 cm de la superficie (sin atravesarla) y se alisa.
    pegados = []
    for q in pts:
        hit, n, _i, d = bvh.find_nearest(q)
        if hit is not None and d < 0.9 and q.z > 0.15:
            pegados.append(hit + n * 0.06)
        else:
            pegados.append(q)
    for _ in range(2):
        pegados = [pegados[0]] + [(pegados[i - 1] + pegados[i] * 2 + pegados[i + 1]) / 4 for i in range(1, len(pegados) - 1)] + [pegados[-1]]
    n = len(pegados)
    radios = [0.06 * min(1.0, 0.45 + 2.2 * min(i, n - 1 - i) / n) for i in range(n)]
    m = Malla()
    m.tube(pegados, radios, sides=6)
    # Espinas romas cada 0,3 m, hacia fuera de la corteza.
    rng = random.Random(5)
    recorrido = 0.0
    for i in range(1, n - 1):
        recorrido += (pegados[i] - pegados[i - 1]).length
        if recorrido < 0.3:
            continue
        recorrido = 0.0
        tng = (pegados[i + 1] - pegados[i - 1]).normalized()
        hit, nn, _i, _d = bvh.find_nearest(pegados[i])
        fuera = (nn if hit is not None else Vector((0, 0, 1)))
        fuera = (fuera - tng * fuera.dot(tng)).normalized()
        g = rng.uniform(-0.9, 0.9)
        lado = tng.cross(fuera)
        dirn = (fuera * math.cos(g) + lado * math.sin(g)).normalized()
        b = pegados[i] + dirn * radios[i] * 0.6
        pu = b + dirn * 0.07 + tng * 0.02
        e1 = b + tng * 0.035
        e2 = b - tng * 0.03 + lado * 0.025
        e3 = b - tng * 0.03 - lado * 0.025
        base = len(m.v)
        m.v += [tuple(e1), tuple(e2), tuple(e3), tuple(pu)]
        m.f += [(base, base + 1, base + 3), (base + 1, base + 2, base + 3), (base + 2, base, base + 3)]
    # Rama corta que entra en la grieta.
    k = min(range(n), key=lambda i: (pegados[i] - Vector((-0.45, -1.5, 3.0))).length)
    ram = [pegados[k], pegados[k] + Vector((0.02, -0.03, -0.25)), pegados[k] + Vector((0.0, 0.05, -0.55))]
    ram = spline(ram, 4)
    ram = [en_corteza(bvh, q, 0.02)[0] or q for q in ram]
    m.tube(ram, [0.042 * (1 - 0.6 * i / (len(ram) - 1)) for i in range(len(ram))], sides=6)
    a_pieza(p, m.v, m.f, "RaizOscura")
    return pegados


# ---------------------------------------------------------------- vistas para el usuario (Eevee, luz encendida)

EMISION = {"ArbolLuz": 1.5, "SaviaLuz": 2.4, "FlorCalida": 0.25, "FlorDorada": 0.45}  # FlorSombra no brilla


def _prepara_eevee(objetos, fondo=(0.035, 0.065, 0.11)):
    escena = bpy.context.scene
    escena.render.engine = "BLENDER_EEVEE"
    escena.view_settings.view_transform = "Standard"
    escena.view_settings.look = "None"
    for m in bpy.data.materials:
        b = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
        if b is None:
            continue
        b.inputs["Roughness"].default_value = 0.85
        if m.name in EMISION:
            b.inputs["Emission Color"].default_value = b.inputs["Base Color"].default_value
            b.inputs["Emission Strength"].default_value = EMISION[m.name]
    # Fondo de anochecer para la cámara y, para alumbrar, un ambiente rosado más claro: el sombreado del juego es de
    # dibujo (tinta plana con una sombra lila), no deja negras las caras que no miran a la luz.
    w = bpy.data.worlds.new("Anochecer")
    w.use_nodes = True
    nt = w.node_tree
    cielo = nt.nodes["Background"]
    cielo.inputs[0].default_value = (*fondo, 1.0)
    cielo.inputs[1].default_value = 1.0
    ambiente = nt.nodes.new("ShaderNodeBackground")
    ambiente.inputs[0].default_value = (0.37, 0.31, 0.38, 1.0)
    ambiente.inputs[1].default_value = 1.0
    rayo = nt.nodes.new("ShaderNodeLightPath")
    mezcla = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(rayo.outputs["Is Camera Ray"], mezcla.inputs[0])
    nt.links.new(ambiente.outputs[0], mezcla.inputs[1])
    nt.links.new(cielo.outputs[0], mezcla.inputs[2])
    nt.links.new(mezcla.outputs[0], nt.nodes["World Output"].inputs["Surface"])
    escena.world = w
    # Luna fría desde el noroeste y relleno suave del cielo; la luz cálida sale del propio árbol.
    luna = bpy.data.lights.new("Luna", "SUN")
    luna.energy = 0.5
    luna.color = (0.78, 0.80, 1.0)
    luna.angle = math.radians(8)
    o = bpy.data.objects.new("Luna", luna)
    escena.collection.objects.link(o)
    o.rotation_euler = (math.radians(55), 0, math.radians(150))
    relleno = bpy.data.lights.new("Relleno", "SUN")
    relleno.energy = 1.15
    relleno.color = (1.0, 0.93, 0.96)
    relleno.use_shadow = False
    o = bpy.data.objects.new("Relleno", relleno)
    escena.collection.objects.link(o)
    o.rotation_euler = (math.radians(-58), 0, math.radians(12))
    return escena


def _luces_del_arbol(origen_blender):
    """Las luces puntuales del constructor, en los centros de los volúmenes de luz."""
    escena = bpy.context.scene
    for k, (c, (rx, rz, rh)) in enumerate(LUCES):
        d = bpy.data.lights.new(f"LuzArbol{k}", "POINT")
        d.energy = 1000.0 * (rx * rz * rh) ** 0.5 / 1.5
        d.color = (1.0, 0.80, 0.52)
        d.shadow_soft_size = max(rx, rh)
        d.use_shadow = False
        o = bpy.data.objects.new(f"LuzArbol{k}", d)
        escena.collection.objects.link(o)
        o.location = origen_blender + a_blender(c)


def _suelo(origen, radio, color, z=0.0):
    m = bpy.data.meshes.new("_suelo")
    n = 64
    vs = [(origen.x + radio * math.cos(2 * math.pi * k / n), origen.y + radio * math.sin(2 * math.pi * k / n), z) for k in range(n)]
    m.from_pydata(vs + [(origen.x, origen.y, z)], [], [(k, (k + 1) % n, n) for k in range(n)])
    mat = bpy.data.materials.new("_suelo")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*color, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    m.materials.append(mat)
    o = bpy.data.objects.new("_suelo", m)
    bpy.context.scene.collection.objects.link(o)
    return o


def _caja(centro, tam, color, nombre):
    m = bpy.data.meshes.new(nombre)
    cx, cy, cz = centro
    sx, sy, sz = tam
    vs = [(cx + x * sx / 2, cy + y * sy / 2, cz + z * sz) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)]
    m.from_pydata(vs, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    mat = bpy.data.materials.new(nombre)
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*color, 1)
    m.materials.append(mat)
    o = bpy.data.objects.new(nombre, m)
    bpy.context.scene.collection.objects.link(o)
    return o


def _apunta(o, objetivo):
    d = Vector(objetivo) - o.location
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def vistas_usuario(carpeta, coleccion):
    """Con la luz encendida y fondo de anochecer: la vista con la cámara de la pintura (recorte del árbol) y la
    vuelta: sur, este, norte y oeste a la altura del gato (ojo a 0,6 m, a 14 m del tronco), desde debajo de la copa
    y con la cámara de juego (ortográfica, al norte, 35°)."""
    os.makedirs(carpeta, exist_ok=True)
    escena = _prepara_eevee(coleccion.objects)
    objs = list(coleccion.objects)
    try:
        escena.eevee.taa_render_samples = 48
        escena.eevee.use_shadows = True
    except AttributeError:
        pass
    # 1. Con la cámara de la pintura, el árbol en su sitio de la escena.
    sitio = U(*SITIO)
    for o in objs:
        o.location = sitio
        o.rotation_euler = (0, 0, 0)
        o.hide_render = False
    suelo = _suelo(sitio + Vector((0, 7.2, 0)), 400.0, (0.025, 0.04, 0.045))
    arena = _suelo(sitio + Vector((0, 7.2, 0)), 10.05, (0.075, 0.055, 0.06), z=0.005)
    conservador = _caja(tuple(U(1.0, 0.3, 3.5)), (1.1, 0.8, 3.5), (0.07, 0.05, 0.09), "_Conservador_bulto")
    _luces_del_arbol(sitio)
    F, H0, AL = PINTURA["F"], PINTURA["H0"], PINTURA["ALTURA"]
    ANCHO, ALTO = PINTURA["ANCHO"], PINTURA["ALTO"]
    datos = bpy.data.cameras.new("Pintura")
    datos.sensor_fit = "HORIZONTAL"
    datos.sensor_width = 36.0
    datos.lens = F * 36.0 / ANCHO
    datos.shift_y = -(ALTO / 2.0 - H0) / ANCHO
    datos.clip_start, datos.clip_end = 0.5, 600.0
    cam = bpy.data.objects.new("Pintura", datos)
    escena.collection.objects.link(cam)
    cam.location = U(PINTURA["CAM_X"], AL, PINTURA["CAM_Z"])
    cam.rotation_euler = (math.radians(90.0), 0.0, math.radians(180.0))
    escena.camera = cam
    x, y, w, h = 385, 10, 770, 450
    escena.render.resolution_x, escena.render.resolution_y = ANCHO * 2, ALTO * 2
    escena.render.resolution_percentage = 100
    escena.render.use_border = True
    escena.render.use_crop_to_border = True
    escena.render.border_min_x, escena.render.border_max_x = x / ANCHO, (x + w) / ANCHO
    escena.render.border_min_y, escena.render.border_max_y = 1.0 - (y + h) / ALTO, 1.0 - y / ALTO
    escena.render.filepath = os.path.join(carpeta, "v4_pintura.png")
    bpy.ops.render.render(write_still=True)
    print(f"[vistas] {escena.render.filepath}")
    if os.environ.get("ARBOL_SOLO_PINTURA"):
        return
    conservador.hide_render = True
    # 2. La vuelta, con el árbol en el origen.
    escena.render.use_border = False
    escena.render.use_crop_to_border = False
    for o in objs:
        o.location = (0, 0, 0)
    for o in escena.objects:
        if o.name.startswith("LuzArbol"):
            bpy.data.objects.remove(o, do_unlink=True)
    _luces_del_arbol(Vector((0, 0, 0)))
    suelo.location = (0, 7.2, 0)
    arena.location = (0, 7.2, 0)
    escena.render.resolution_x, escena.render.resolution_y = 1500, 1000
    vista = bpy.data.cameras.new("Vuelta")
    vista.lens = 14.0
    vista.sensor_width = 36.0
    vista.clip_end = 300
    vc = bpy.data.objects.new("Vuelta", vista)
    escena.collection.objects.link(vc)
    escena.camera = vc
    tomas = [("sur", (0.0, 0.6, -14.0), (0.0, 4.6, 0.0)), ("este", (14.0, 0.6, 0.0), (0.0, 4.6, 0.0)),
             ("norte", (0.0, 0.6, 14.0), (0.0, 4.6, 0.0)), ("oeste", (-14.0, 0.6, 0.0), (0.0, 4.6, 0.0)),
             ("debajo", (3.2, 0.6, -4.6), (-0.5, 7.0, 0.8))]
    for nombre, ojo, mira in tomas:
        vc.data.type = "PERSP"
        vc.data.lens = 20.0 if nombre != "debajo" else 13.0
        vc.location = U(*ojo)
        _apunta(vc, U(*mira))
        escena.render.filepath = os.path.join(carpeta, f"v4_vuelta_{nombre}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[vistas] {escena.render.filepath}")
    vc.data.type = "ORTHO"
    vc.data.ortho_scale = 25.0
    el = math.radians(35.0)
    objetivo = Vector((0.0, 3.8, 0.0))
    ojo = objetivo + Vector((0.0, math.sin(el), -math.cos(el))) * 80.0
    vc.location = U(*ojo)
    _apunta(vc, U(*objetivo))
    escena.render.filepath = os.path.join(carpeta, "v4_vuelta_juego.png")
    bpy.ops.render.render(write_still=True)
    print(f"[vistas] {escena.render.filepath}")


# ---------------------------------------------------------------- el kit

def principal():
    detalle = ETAPA != "estructura"
    tronco = piece("Corazon_Arbol_Tronco")
    copa = {k: piece(f"Corazon_Arbol_Copa_{k}") for k in ("O", "C", "E")}
    luz = piece("Corazon_Arbol_Luz")
    grieta = piece("Corazon_Arbol_Grieta")
    enredadera = piece("Corazon_Arbol_Enredadera")
    fondo = piece("Corazon_Arbol_Raices_Fondo")

    tv, tc, tm, brazos, puntas, datos_grieta, vetas = construye_tronco()
    encendidas = enciende_corteza(tv, tc, tm, LUCES)
    print(f"[arbol] corteza encendida por la luz de dentro: {encendidas} caras")
    a_pieza(tronco, tv, tc, "CortezaBlanca", mats=tm)
    bvh = bvh_de(tv, tc)
    fv, fc, fm, puntas_fondo, _caminos = construye_raices_fondo()
    a_pieza(fondo, fv, fc, "CortezaBlanca", mats=fm)
    bvh_fondo = bvh_de(fv, fc)

    construye_grieta(grieta, datos_grieta, vetas, bvh, bvh_fondo)
    construye_enredadera(enredadera, bvh)
    almohadillas = construye_copa(copa, brazos, detalle)
    construye_luz(luz, almohadillas)

    # Datos de encaje (en ejes de Unity; «escena» = con el árbol en su sitio, (0, 0, +7,2)).
    def esc(v):
        u = a_unity(v)
        return f"({u[0]:+.2f}, {u[1]:+.2f}, {u[2]:+.2f}) local, ({u[0] + SITIO[0]:+.2f}, {u[1] + SITIO[1]:+.2f}, {u[2] + SITIO[2]:+.2f}) escena"

    for k, (c, (rx, rz, rh)) in enumerate(LUCES):
        print(f"[encaje] luz {k + 1}: centro {esc(c)}, radio {max(rx, rz, rh):.2f} (semiejes x {rx:.2f}, y {rh:.2f}, z {rz:.2f})")
    for nombre, q, diam in puntas:
        print(f"[encaje] raíz {nombre}: punta en la arena {esc(q)}, Ø {diam:.2f}")
    for nombre, q, diam in puntas_fondo:
        print(f"[encaje] raíz {nombre}: punta en el suelo de fuera (−0,40) {esc(q)}, Ø {diam:.2f}")
    c, r = HUECO
    print(f"[encaje] hueco: centro {esc(c)}, ancho {2 * r[0]:.2f}, fondo {2 * r[1]:.2f}, alto {2 * r[2]:.2f} (suelo a {c.z - r[2]:.2f})")
    for k, pz in copa.items():
        cos = [de_blender(v.co) for v in pz.bm.verts]
        lo = [min(q[i] for q in cos) for i in range(3)]
        hi = [max(q[i] for q in cos) for i in range(3)]
        print(f"[encaje] copa {k}: caja x {lo[0]:+.2f}…{hi[0]:+.2f}, y {lo[1]:+.2f}…{hi[1]:+.2f}, z {lo[2]:+.2f}…{hi[2]:+.2f} (local; en la escena z {lo[2] + SITIO[2]:+.2f}…{hi[2] + SITIO[2]:+.2f})")
    # El tronco a tres alturas (para las cápsulas de colisión): caja de lo que hay entre h − 0,15 y h + 0,15.
    cos_t = [de_blender(v.co) for v in tronco.bm.verts]
    for h in (0.3, 1.3, 2.5, 3.4):
        banda = [q for q in cos_t if abs(q[1] - h) < 0.15]
        if banda:
            print(f"[encaje] tronco a {h:.1f} m: x {min(q[0] for q in banda):+.2f}…{max(q[0] for q in banda):+.2f}, "
                  f"z {min(q[2] for q in banda):+.2f}…{max(q[2] for q in banda):+.2f}")
    # Lo bajo de la copa que cae sobre el Conservador y sobre las zonas seguras.
    cos = [de_blender(v.co) for pz in copa.values() for v in pz.bm.verts]
    (cx, cy), _alto = CONSERVADOR
    sobre = [q[1] for q in cos if abs(q[0] - cx) < 1.6 and abs(q[2] - cy) < 0.8]
    if sobre:
        print(f"[encaje] copa sobre el Conservador: lo más bajo a {min(sobre):.2f} m")
    else:
        print("[encaje] copa sobre el Conservador: nada (es la boca de la copa)")
    for i, (zx, zy) in enumerate(ZONAS):
        sobre = [q[1] for q in cos if math.hypot(q[0] - zx, q[2] - zy) < 1.0]
        if sobre:
            print(f"[encaje] copa sobre la zona {'NO' if i == 0 else 'NE'}: lo más bajo a {min(sobre):.2f} m")
    lados = [q[1] for q in cos if abs(q[0]) > 6.0]
    print(f"[encaje] copa: lo más bajo en los lados (|x| > 6) a {min(lados):.2f} m; alto total {max(q[1] for q in cos):.2f} m; "
          f"lo más bajo de toda la copa a {min(q[1] for q in cos):.2f} m")

    if len(argv) < 2:
        raise SystemExit("Uso: ... -- <salida.blend> <salida.fbx> [vista.png [prefijos [vista]]]")
    medidas()
    total = sum(pz.triangles() for pz in pieces)
    print(f"[arbol] total LOD0: {total} triángulos (tope de la ronda 4: 170 000 en total)")
    vista = argv[2] if len(argv) > 2 and argv[2] not in ("", "-") else None
    export(argv[0], argv[1], vista,
           only=[n for n in argv[3].split(",") if n] if len(argv) > 3 and argv[3] not in ("", "-") else None,
           collection_name="CorazonArbol", view=argv[4] if len(argv) > 4 else "sur", background=(0.035, 0.065, 0.11))
    carpeta = os.environ.get("ARBOL_VISTAS")
    if carpeta:
        vistas_usuario(carpeta, bpy.data.collections["CorazonArbol"])


principal()
