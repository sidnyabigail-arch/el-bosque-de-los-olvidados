"""Kit «árbol» del Corazón Blanco: el Corazón Blanco v4 (El bosque de los olvidados).

Parte del árbol del usuario (`Art/scripts/arbol_central_detallado_v3.py`, versiones v1–v3 en `Art/CorazonBlanco/`,
que no se tocan) y lo acerca a la pintura (`Art/Regions/conceptos-v1/07-corazon-blanco-v2.png`, recortes
`det-arbol*.jpg`). Del suyo se copian las funciones del esqueleto (`spline`, `Mesh` → `Malla`, `root_loft`, las
costillas en espiral, el vaciado basal, `bark_segments`, `sap_ribbon`) y se usan con parámetros nuevos sobre una
escena vacía. Lo que cambia, medido en el plano (§9.2 de `Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md`):

- Alto total 9,6 m (el suyo, 14,8); copa en parasol aplanado de 19,8 × 12,7 m, toda flor, con el borde a 2,9–3,4 m
  en los lados y abierta en el centro del frente para que se vea la cruz.
- Cruz a 3,2–3,8 m y brazos casi horizontales que suben al final.
- Tronco de Ø 4,4 a 2,4 m, trenzado en nueve fustes que suben girando y siguen en los brazos.
- Raíces de 3 a 4,5 m que se hunden en la arena sin pisar las gradas, las zonas seguras, los nichos ni los
  nacimientos de los conductos; las de atrás pasan por encima del muro y bajan por fuera.
- Luz: bolsas doradas dentro de la copa, la grieta encendida de 2,3 m y las motas, en piezas aparte.

Segunda ronda (lo que la primera dejó flojo):
- Tronco con los fustes **sin fundir**: cada fuste es un tubo de sección oval que sube trenzado desde la arena y
  sigue en su brazo; donde se cortan dos fustes queda el surco nítido del árbol del usuario. El fondo de los surcos,
  el núcleo y el hueco van en `CortezaSombra`. Sin remallado ni reducción: la malla es la de los tubos.
- Copa de cúmulos: una envolvente de parasol rellena de cúmulos (borde, capa de arriba, techo de abajo, relleno y
  bolsas alrededor de las luces) y miles de racimos pequeños (0,5–0,66 m) repartidos con disco de Poisson solo por
  la superficie de su unión, más una capa interior dorada que asoma entre ellos. Abajo y dentro, dorado; fuera,
  blanco rosado; el borde de arriba, lila suave.
- Luz en grumos dentro de bolsas de racimos: se ve entre flores, no como discos.

Piezas (§8.6, solo LOD0): Corazon_Arbol_Tronco, _Copa_O, _Copa_C, _Copa_E, _Luz, _Grieta, _Enredadera y
_Raices_Fondo. Origen en el centro del pie del tronco y el hueco hacia −z; en la escena, giro 0 en (0, 0, +7,2).

    ~/blender/blender --background --factory-startup --python Art/scripts/corazon_arbol.py -- \\
        Art/CorazonBlanco/region/arbol_v4.blend Art/CorazonBlanco/region/fbx/Corazon_Arbol.fbx \\
        [vista.png [prefijos [vista]]]

Con `ARBOL_VISTAS=<carpeta>` saca además, con Eevee y la luz encendida, la vista con la cámara de la pintura y la
vuelta (cuatro lados a la altura del gato, desde debajo de la copa y con la cámara de juego).

Marco de trabajo del esqueleto (el del generador del usuario, Z arriba): P = (x este, z norte, alto), en metros y
relativo al origen del árbol; el frente es −Y. A las piezas se pasa con `a_unity` / `a_blender`.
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
from corazon_flor import (P_BLANCO, P_BLANCO_CALIDO, P_BLANCO_LILA, P_CALIDO, P_CALIDO_PLENO,  # noqa: E402
                          P_LILA_BLANCO, racimo, srgb)

# Claves del §5 del plano (color de la pintura en sRGB; MATERIALS los guarda lineales).
MATERIALS.update({
    "CortezaBlanca": srgb(192, 165, 159),   # (168, 135, 128) en sombra, (215, 195, 190) al sol
    "CortezaSombra": srgb(96, 74, 90),      # nueva (ronda 2): fondo de los surcos entre fustes, núcleo y hueco
    "RaizOscura": srgb(70, 52, 62),         # enredadera
    "FlorBlanca": srgb(235, 225, 220),      # dos caras
    "FlorLila": srgb(200, 170, 205),        # dos caras
    "FlorCalida": srgb(250, 225, 185),      # dos caras, algo emisiva
    "SaviaLuz": srgb(240, 200, 120),        # emisivo: grieta, vetas y motas
    "ArbolLuz": srgb(255, 230, 170),        # emisivo: bolsas de luz de la copa y núcleo de la grieta
})

SITIO = (0.0, 0.0, 7.2)          # dónde va el origen del árbol en la escena (Unity x, y, z), giro 0
ESCENA_Z = SITIO[2]


def P(x, z, h):
    return Vector((x, z, h))


def a_unity(v):
    """Marco P (x, z, alto) → Unity (x, alto, z)."""
    return (v[0], v[2], v[1])


def a_blender(v):
    """Marco P → coordenadas de Blender del kit (lo mismo que U(*a_unity(v)))."""
    return Vector((-v[0], -v[1], v[2]))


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


def choques(nombre, pts, anchos, dentro_del_anillo=True):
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


def root_loft(malla, controls, width, seed, steps=14, punta=0.10, sides=20, contrafuerte=None, nudos_raiz=(),
              hundir=0.0, cresta_lados=10):
    """El `root_loft` del usuario: raíz de sección oval con flautas que se tuerce. Aquí la punta no acaba en 5 cm
    sino con `punta` de semiancho (0,08–0,12, el de las raíces de las juntas), porque se hunde en la arena.
    Ronda 2, para las raíces del tronco: con `contrafuerte` (alto/ancho al salir del tronco) la raíz nace alta como
    una aleta y se aplana hacia la punta hasta 0,55; `nudos_raiz` = [(t, cuánto)] la engruesa en nudos; `hundir` la
    aplana y la ensancha en el último cuarto, donde entra en la arena. Sin los tres, la del usuario (raíces del fondo)."""
    pts = spline(controls, steps)
    verts, faces, widths, frames = [], [], [], []
    for i, p in enumerate(pts):
        t = i / (len(pts) - 1)
        tangent = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = Vector((0, 0, 1)).cross(tangent)
        if side.length < .05:
            side = Vector((1, 0, 0))
        side.normalize()
        normal = tangent.cross(side).normalized()
        twist = .22 * math.sin(t * 8 + seed)
        side2 = side * math.cos(twist) + normal * math.sin(twist)
        normal2 = normal * math.cos(twist) - side * math.sin(twist)
        w = punta + (width - punta) * (1 - t) ** .72
        if contrafuerte is None:
            h = w * (.68 + .10 * math.sin(t * 7 + seed))
        else:
            h = w * (.55 + (contrafuerte - .55) * (1 - t) ** 2 + .06 * math.sin(t * 7 + seed))
        for (tk, cuanto) in nudos_raiz:
            g = math.exp(-((t - tk) / .05) ** 2)
            w *= 1 + cuanto * g
            h *= 1 + cuanto * 1.3 * g
        if hundir:
            s = max(0.0, min(1.0, (t - .76) / .24))
            s = s * s * (3 - 2 * s)
            w *= 1 + hundir * s
            h *= 1 - 1.8 * hundir * s
        widths.append(w)
        frames.append((side2, normal2, h))
        for j in range(sides):
            a = 2 * math.pi * j / sides
            flute = 1 + .10 * math.sin(5 * a + t * 1.4) + .045 * math.sin(9 * a - t * .8)
            verts.append(p + (side2 * math.cos(a) * w + normal2 * math.sin(a) * h) * flute)
    for i in range(len(pts) - 1):
        for j in range(sides):
            faces.append((i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j))
    faces.extend([tuple(reversed(range(sides))), tuple((len(pts) - 1) * sides + j for j in range(sides))])
    malla.geometry(verts, faces)
    # La cresta de madera que el usuario pone a lo largo de cada raíz.
    crest, sizes = [], []
    for i in range(3, len(pts) - 3):
        t = i / (len(pts) - 1)
        s2, n2, hh = frames[i]
        crest.append(pts[i] + n2 * hh * .84 + s2 * math.sin(t * 8 + seed) * widths[i] * .25)
        sizes.append(.03 + widths[i] * .20)
    if len(crest) > 2:
        malla.tube(crest, sizes, sides=cresta_lados, flutes=.10)
    return pts, widths, frames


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


# ---------------------------------------------------------------- remallado (la unión orgánica del usuario)


def remallar(malla, voxel, triangulos, suavizado=3, suelo=None, cortador=None, intermedio=160000):
    """Une los volúmenes de `malla` con un remallado por vóxeles y los alisa (lo que hace el usuario con
    'Union_organica' y 'Suavizado_uniones'), reduce a `intermedio`, vacía con `cortador` (malla cerrada, booleana
    exacta, su 'Oquedad_basal'), aplana el pie bajo `suelo` y reduce a `triangulos`. Devuelve (vértices, caras) en
    el marco P."""
    escena = bpy.context.scene

    def objeto(nombre, verts, caras):
        m = bpy.data.meshes.new(nombre)
        m.from_pydata(verts, [], caras)
        m.update()
        o = bpy.data.objects.new(nombre, m)
        escena.collection.objects.link(o)
        return o

    def evalua(o):
        dg = bpy.context.evaluated_depsgraph_get()
        return bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)

    def tris(m):
        return sum(len(p.vertices) - 2 for p in m.polygons)

    o = objeto("_barro", malla.v, malla.f)
    rem = o.modifiers.new("Union_organica", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = voxel
    rem.adaptivity = 0.0
    if suavizado:
        sm = o.modifiers.new("Suavizado_uniones", "SMOOTH")
        sm.factor = 0.6
        sm.iterations = suavizado
    m = evalua(o)
    print(f"[arbol] remallado: {tris(m)} triángulos")
    o2 = objeto("_unido", [], [])
    o2.data = m
    if tris(m) > intermedio:
        dec = o2.modifiers.new("Reduccion", "DECIMATE")
        dec.ratio = intermedio / tris(m)
    cut = None
    if cortador is not None:
        cut = objeto("_cortador", cortador[0], cortador[1])
        bm = bmesh.new()
        bm.from_mesh(cut.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(cut.data)
        bm.free()
        b = o2.modifiers.new("Oquedad_basal", "BOOLEAN")
        b.operation = "DIFFERENCE"
        b.solver = "EXACT"
        b.object = cut
    m2 = evalua(o2)
    if suelo is not None:
        co = np.empty(len(m2.vertices) * 3, dtype=np.float32)
        m2.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        co[:, 2] = np.maximum(co[:, 2], suelo)
        m2.vertices.foreach_set("co", co.ravel())
        m2.update()
    o3 = objeto("_final", [], [])
    o3.data = m2
    if tris(m2) > triangulos:
        dec = o3.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = triangulos / tris(m2)
    m3 = evalua(o3)
    verts = [tuple(v.co) for v in m3.vertices]
    caras = [tuple(p.vertices) for p in m3.polygons]
    for ob in (o, o2, o3, cut):
        if ob is not None:
            bpy.data.objects.remove(ob, do_unlink=True)
    return verts, caras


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


def elipsoide_cerrado(centro, radios, anillos=14, lados=24, ondula=0.0):
    """Esfera UV deformada en el marco P (el cortador del hueco, como el del usuario)."""
    verts, caras = [], []
    cx, cy, cz = centro
    for i in range(1, anillos):
        th = math.pi * i / anillos
        for j in range(lados):
            ph = 2 * math.pi * j / lados
            x, y, z = math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)
            x += ondula * (.09 * math.sin(z * 5 + .4) + .035 * math.sin(y * 8))
            z += ondula * .045 * math.sin(x * 7 + y * 3)
            verts.append((cx + x * radios[0], cy + y * radios[1], cz + z * radios[2]))
    top, bot = len(verts), len(verts) + 1
    verts += [(cx, cy, cz + radios[2]), (cx, cy, cz - radios[2])]
    for i in range(anillos - 2):
        for j in range(lados):
            a, b = i * lados + j, i * lados + (j + 1) % lados
            caras.append((a, b, b + lados, a + lados))
    for j in range(lados):
        caras.append((top, (j + 1) % lados, j))
        k = (anillos - 2) * lados
        caras.append((bot, k + j, k + (j + 1) % lados))
    return verts, caras


# ---------------------------------------------------------------- tronco, cruz y brazos (ronda 2: fustes sin fundir)

Z0, ZCRUZ = -0.45, 3.55
GIRO_FUSTES = 0.55 * math.pi     # lo que gira cada fuste de la arena a la cruz (≈ 100°, en contra de las agujas)

BRAZOS = [
    # (puntos de control P, radio inicial, radio final, índice del fuste del que salía en la ronda 1 o None)
    ([(-2.0, -0.35, 3.75), (-3.9, -0.15, 3.95), (-5.7, 0.25, 4.05), (-7.3, 0.45, 4.35), (-8.5, 0.65, 4.85)], .66, .11, 3),
    ([(2.0, -0.05, 3.75), (3.8, 0.15, 3.95), (5.6, 0.45, 4.1), (7.2, 0.65, 4.4), (8.45, 0.85, 4.95)], .66, .11, 0),
    ([(-0.5, -0.5, 3.45), (-1.7, -1.6, 3.85), (-3.0, -2.8, 4.1), (-4.3, -3.8, 4.4), (-5.4, -4.4, 4.9)], .54, .10, None),
    ([(1.7, -1.6, 4.25), (2.9, -2.75, 4.65), (4.2, -3.7, 4.8), (5.4, -4.35, 5.15)], .54, .10, 4),
    ([(-1.8, 1.6, 3.8), (-3.2, 2.8, 4.05), (-4.6, 3.75, 4.35), (-5.7, 4.4, 4.85)], .54, .10, 2),
    ([(0.5, 0.5, 3.55), (1.8, 1.7, 3.9), (3.3, 2.8, 4.15), (4.7, 3.7, 4.45), (5.8, 4.35, 4.95)], .54, .10, None),
    ([(0.3, 1.9, 4.0), (-0.1, 3.3, 4.35), (0.2, 4.5, 4.7), (0.0, 5.4, 5.2)], .50, .10, 1),
    # El del frente sube empinado a la izquierda (la V de la pintura sobre la cruz) y luego sostiene el alero del
    # frente; en la ronda 1 venía derecho hacia la cámara y hacía cuerno.
    ([(-0.1, -0.6, 3.75), (-0.9, -1.5, 4.7), (-1.7, -2.4, 5.6), (-1.6, -3.5, 6.3), (-1.0, -4.5, 6.8)], .45, .10, None),
]
# La guía sube por detrás de la luz grande (ronda 1: por el centro, y hacía cuerno en la cruz).
GUIA = ([(0.0, 0.1, 3.6), (-0.2, 1.75, 4.9), (-0.35, 2.15, 6.1), (-0.1, 2.0, 7.3), (-0.2, 1.7, 8.2)], .62, .12)

# Catorce fustes: (ángulo en la cruz desde +x hacia +y, grosor relativo, brazo en el que sigue: índice de BRAZOS,
# −1 la guía o None si acaba bajo la cruz). Nueve siguen en los brazos y cinco más finos, metidos entre ellos, se
# pierden bajo la cruz: de frente se ven seis o siete, como en la pintura. Los ángulos reparten la vuelta según el
# ancho de cada uno (28,8° los gruesos, 20,2° los finos), para que todos los pliegues salgan parejos.
FUSTES = [(0.0, 1.0, 1), (24.5, 0.7, None), (49.0, 1.0, 5), (77.8, 1.0, 6), (102.3, 0.7, None), (126.8, 1.0, -1),
          (155.6, 1.0, 4), (180.1, 0.7, None), (204.6, 1.0, 0), (233.4, 1.0, 2), (262.2, 1.0, 7),
          (286.7, 0.7, None), (311.2, 1.0, 3), (335.7, 0.7, None)]
SUMA_F = sum(f for _a, f, _b in FUSTES)
SOLAPE = 1.12        # los fustes vecinos se montan un 12 %: pliegue en V de algo más de medio radio de hondo

# Raíces del frente y de los lados (en la pieza del tronco). Las puntas acaban bajo la arena (z −0,25) con el
# semiancho de las raíces de las juntas; los sitios están comprobados contra lo que no se puede pisar. W1 y E1 pasan
# por el punto donde cruzaban la arena en la ronda 1 (el de la tabla de encaje), con un perfil cóncavo: bajan del
# tronco como contrafuerte, corren casi a ras de suelo y se hunden.
RAICES = [
    ("J1 jamba izquierda del hueco", [(0.3, -0.9, 2.6), (0.45, -1.9, 1.6), (0.35, -2.6, 0.7), (0.3, -2.95, 0.1), (0.28, -3.1, -0.28)], .50),
    ("J2 jamba derecha del hueco", [(2.4, -0.5, 2.5), (3.0, -1.4, 1.6), (3.15, -2.2, 0.75), (3.2, -2.68, 0.1), (3.2, -2.85, -0.28)], .44),
    # F1, F1b y F2 nacen más abajo que en la ronda 1 (1,2–1,5 m): de frente se ve el tronco trenzado y la grieta cae
    # en un fuste, no en una raíz. Las puntas son las mismas.
    ("F1 frente izquierda", [(-0.72, -1.65, 1.55), (-0.8, -2.2, 1.1), (-0.95, -2.9, 0.35), (-1.0, -3.15, -0.28)], .36),
    ("F1b frente izquierda fina", [(-0.28, -1.8, 1.2), (-0.35, -2.3, 0.8), (-0.4, -2.85, 0.25), (-0.42, -3.05, -0.28)], .24),
    ("F2 frente oeste", [(-1.7, -1.1, 1.45), (-2.1, -1.35, 1.0), (-2.5, -1.6, 0.3), (-2.62, -1.68, -0.28)], .34),
    ("W1 oeste", [(-1.5, 0.28, 2.35), (-2.15, 0.48, 1.45), (-2.75, 0.72, 0.62), (-3.28, 0.93, 0.2), (-3.64, 1.05, 0.0), (-3.95, 1.15, -0.3)], .40),
    ("W1b oeste fina", [(-1.9, 0.9, 1.7), (-2.6, 1.3, 0.9), (-3.0, 1.55, 0.3), (-3.15, 1.62, -0.28)], .26),
    ("W2 oeste corta", [(-1.7, -0.45, 1.8), (-2.3, -0.55, 0.9), (-2.6, -0.5, 0.25), (-2.7, -0.48, -0.28)], .32),
    ("E1 este", [(1.6, 0.28, 2.35), (2.3, 0.45, 1.45), (2.95, 0.66, 0.62), (3.5, 0.85, 0.2), (3.90, 0.95, 0.0), (4.2, 1.03, -0.3)], .40),
    ("E1b este fina", [(1.9, 1.0, 1.7), (2.55, 1.3, 0.9), (2.85, 1.45, 0.3), (2.92, 1.5, -0.28)], .26),
    ("E2 este corta", [(1.8, -0.4, 1.8), (2.45, -0.6, 0.9), (2.85, -0.7, 0.25), (2.95, -0.72, -0.28)], .32),
]
# Sección de las raíces del tronco: nacen como aleta, tienen un nudo y se aplanan al entrar en la arena. W1 y E1, las
# que más se ven de lado, con dos nudos y más aleta (en la ronda 1 parecían tentáculos).
OPCIONES_RAIZ = dict(contrafuerte=1.05, nudos_raiz=((0.42, 0.12),), hundir=0.14)
OPCIONES_ESPECIALES = {
    "J1 jamba izquierda del hueco": dict(contrafuerte=1.1),     # las jambas, sin nudo ni ensanche: rozarían al
    "J2 jamba derecha del hueco": dict(contrafuerte=1.1),       # Conservador y al farol del SE de la zona NE
    "W1 oeste": dict(contrafuerte=1.25, nudos_raiz=((0.28, 0.18), (0.55, 0.10)), hundir=0.12),
    "E1 este": dict(contrafuerte=1.25, nudos_raiz=((0.30, 0.16), (0.57, 0.10)), hundir=0.12),
}


def eje_tronco(t):
    """Eje sinuoso del tronco a la altura relativa t (0 bajo la arena, 1 en la cruz)."""
    return Vector((-0.25 * math.sin(math.pi * t), 0.10 * t, Z0 + (ZCRUZ - Z0) * t))


def anillo_fuste(t, f=1.0):
    """Radio del corro de fustes (del eje del tronco al del fuste) y radio de un fuste de grosor relativo f a la
    altura relativa t: tronco columnar (Ø 4,4 a 2,4 m) que solo se abre abajo, en el pie de las raíces. El radio del
    fuste sale del corro, para que los vecinos se monten siempre un SOLAPE y el pliegue sea igual de hondo arriba y
    abajo."""
    abajo = max(0.0, 1.0 - t / 0.3) ** 2
    ro = 1.94 + 0.4 * abajo - 0.42 * max(0.0, (t - 0.3) / 0.7) ** 1.5
    return ro, math.pi * ro * SOLAPE * f / SUMA_F


def radio_fuera_del_hueco(e, a, ro, w):
    """Radio del corro (≤ ro) al que un fuste de radio w pasa por detrás del hueco del Conservador sin entrar."""
    c, (rx, ry, rz) = HUECO
    r = ro
    while r > 0.3:
        q = e + Vector((math.cos(a) * r, math.sin(a) * r, 0.0))
        d = ((q.x - c.x) / (rx + w * .85)) ** 2 + ((q.y - c.y) / (ry + w * .85)) ** 2 + ((q.z - c.z) / (rz + w * .45)) ** 2
        if d >= 1.0:
            break
        r -= 0.04
    return r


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


def tubo_marco(malla, pts, semi_r, semi_t, refs, lados, mat="CortezaBlanca", lado_mat=None, lado_desde=1.0,
               tronco=None, estrias=0.05, semilla=0.0, tapas=True):
    """Tubo de sección oval: semieje `semi_r` hacia `refs[i]` (fuera del eje del tronco en los fustes, arriba en los
    brazos) y `semi_t` de lado. Con `lado_mat`, las caras de los costados (a más de `lado_desde` radianes de la cara
    de fuera) de los anillos con `tronco[i]` van en ese material: lo que asoma del fondo de los surcos. Devuelve el
    marco (ref, lado) de cada anillo."""
    verts, caras, mats, marcos = [], [], [], []
    n = len(pts)
    for i, p in enumerate(pts):
        tg = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        tg = tg.normalized() if tg.length > 1e-9 else Vector((0, 0, 1))
        ref = refs[i] - tg * refs[i].dot(tg)
        ref = ref.normalized() if ref.length > 1e-4 else tg.orthogonal().normalized()
        lado = tg.cross(ref).normalized()
        marcos.append((ref, lado))
        for j in range(lados):
            a = 2 * math.pi * j / lados
            fl = 1 + estrias * (.6 * math.sin(5 * a + .35 * i + semilla) + .4 * math.sin(9 * a - .2 * i))
            verts.append(p + (ref * math.cos(a) * semi_r[i] + lado * math.sin(a) * semi_t[i]) * fl)
    for i in range(n - 1):
        for j in range(lados):
            caras.append((i * lados + j, i * lados + (j + 1) % lados, (i + 1) * lados + (j + 1) % lados, (i + 1) * lados + j))
            am = 2 * math.pi * (j + .5) / lados
            am = min(am, 2 * math.pi - am)
            mats.append(lado_mat if (lado_mat and tronco and tronco[i] and am > lado_desde) else mat)
    if tapas:
        caras += [tuple(reversed(range(lados))), tuple((n - 1) * lados + j for j in range(lados))]
        mats += [mat, mat]
    malla.geometry(verts, caras, mats)
    return marcos


def construye_tronco():
    """Tronco sin fundir: núcleo oscuro, catorce fustes que suben trenzados (nueve siguen en los brazos y la guía),
    un surco oscuro en cada pliegue de dos fustes, horquillas, ramas segundas y raíces. Devuelve
    vértices, caras, claves de material por cara, los brazos (para colgar la copa) y las puntas de las raíces."""
    barro = Malla()
    SOMBRA = "CortezaSombra"
    # 1. Núcleo: lo que se ve al fondo de los surcos y del hueco. Acaba en una cúpula baja entre los brazos.
    nucleo, rn = [], []
    for k in range(15):
        t = 0.9 * k / 14
        nucleo.append(eje_tronco(t))
        rn.append(1.3 - 0.5 * t)
    base = eje_tronco(0.9)
    for k in range(1, 6):
        s = min(0.97, k / 5)
        nucleo.append(base + Vector((0.0, 0.0, 0.5 * s)))
        rn.append(rn[14] * math.sqrt(1 - s * s))
    tubo_marco(barro, nucleo, rn, rn, [Vector((1, 0, 0))] * len(nucleo), 18, mat=SOMBRA, estrias=0.08)

    # 2. Los brazos: los puntos de en medio se mueven de lado y de alto (en la pintura ningún brazo es recto).
    ondula = random.Random(2411)
    brazos_ctrl = []
    for nb, (ctrl, r0, r1, _f) in enumerate(BRAZOS):
        c = [Vector(q) for q in ctrl]
        for k in range(1, len(c) - 1):
            d = (c[k + 1] - c[k - 1])
            lado = Vector((-d.y, d.x, 0.0)).normalized()
            c[k] = c[k] + lado * ondula.uniform(-0.45, 0.45) + Vector((0, 0, ondula.uniform(-0.22, 0.22)))
        c[-1] = Vector((c[-1].x * 0.94, c[-1].y * 0.94, c[-1].z - 0.15))
        brazos_ctrl.append(c)

    # 3. Fustes: del pie (bajo la arena) a la cruz dando GIRO_FUSTES, apartándose por detrás del hueco; los gruesos
    #    siguen en su brazo, que engorda al salir del tronco, y los finos se afinan y acaban bajo la cruz.
    N = 16
    fustes = []
    brazo_de = {}
    for (ang, f, nb) in FUSTES:
        datos = []
        for k in range(N + 1):
            t = k / N
            ro, w = anillo_fuste(t, f)
            if nb is None:
                w *= 1.0 - 0.6 * _suave(0.72, 1.0, t)
            a = math.radians(ang) - GIRO_FUSTES * (1 - t)
            datos.append((t, ro, w, a, radio_fuera_del_hueco(eje_tronco(t), a, ro, w)))
        rad = [x[4] for x in datos]
        rad = [min(rad[max(0, k - 1):k + 2]) for k in range(N + 1)]
        rad = [rad[0]] + [(rad[k - 1] + 2 * rad[k] + rad[k + 1]) / 4 for k in range(1, N)] + [rad[N]]
        ctrl, wv, libre = [], [], []
        for k, (t, ro, w, a, _r) in enumerate(datos):
            ctrl.append(eje_tronco(t) + Vector((math.cos(a), math.sin(a), 0.0)) * rad[k])
            wv.append(w)
            libre.append(rad[k] > ro - 0.06)
        fustes.append(dict(ang=ang, f=f, nb=nb, ctrl=ctrl, wv=wv, libre=libre))
        if nb is None:
            pts, idx = catmull(ctrl[:N], [2] * (N - 1))
            refs, sr, st = [], [], []
            for q, u in zip(pts, idx):
                e = eje_tronco(u / N)
                o = Vector((q.x - e.x, q.y - e.y, 0.0))
                refs.append(o.normalized() if o.length > 1e-4 else Vector((1, 0, 0)))
                w = _interp(wv, u)
                sr.append(w * 0.95)
                st.append(w)
            tubo_marco(barro, pts, sr, st, refs, 10, estrias=0.05, semilla=math.radians(ang))
            continue
        if nb >= 0:
            bc, r0, r1 = brazos_ctrl[nb], BRAZOS[nb][1], BRAZOS[nb][2]
        else:
            bc, r0, r1 = [Vector(q) for q in GUIA[0]], GUIA[1], GUIA[2]
        bc = [q for q in bc if Vector((q.x, q.y)).length > 1.0 or q.z > 4.6]
        pts, idx = catmull(ctrl + bc, [2] * N + [4] + [5] * (len(bc) - 1))
        icruz = idx.index(float(N))
        largos = [0.0]
        for i in range(icruz + 1, len(pts)):
            largos.append(largos[-1] + (pts[i] - pts[i - 1]).length)
        total = max(largos[-1], 1e-6)
        fuera_cruz = Vector((pts[icruz].x - eje_tronco(1).x, pts[icruz].y - eje_tronco(1).y, 0.0)).normalized()
        semi_r, semi_t, refs = [], [], []
        for i, (q, u) in enumerate(zip(pts, idx)):
            if i <= icruz:
                w = _interp(wv, u)
                e = eje_tronco(u / N)
                o = Vector((q.x - e.x, q.y - e.y, 0.0))
                refs.append(o.normalized() if o.length > 1e-4 else fuera_cruz)
                semi_r.append(w * 0.95)
                semi_t.append(w)
            else:
                L = largos[i - icruz]
                r = r1 * 1.2 + (r0 * 1.12 - r1 * 1.2) * (1 - L / total) ** 1.25
                r = wv[N] + (r - wv[N]) * _suave(0.0, 0.9, L)
                g = min(1.0, L / 1.3)
                refs.append((fuera_cruz * (1 - g) + Vector((0, 0, 1)) * g).normalized())
                semi_r.append(r * 0.9)
                semi_t.append(r)
        tubo_marco(barro, pts, semi_r, semi_t, refs, 12, estrias=0.04, semilla=math.radians(ang))
        brazo_de[nb] = (pts[icruz:], semi_t[icruz:])

    # 4. El surco oscuro de cada pliegue entre dos fustes vecinos (solo donde ninguno de los dos se aparta del hueco):
    #    un cordón en CortezaSombra metido en la V, del que asoma una raya.
    def surco(tramo):
        if len(tramo) < 3:
            return
        pts = spline([q for q, _r in tramo], 2)
        rr = [_interp([r for _q, r in tramo], u * (len(tramo) - 1) / (len(pts) - 1)) for u in range(len(pts))]
        barro.tube(pts, rr, sides=4, mat=SOMBRA)

    vecinos = sorted(fustes, key=lambda d: d["ang"])
    for A, Bf in zip(vecinos, vecinos[1:] + vecinos[:1]):
        tramo = []
        for k in range(1, N - 1):
            if not (A["libre"][k] and Bf["libre"][k]):
                surco(tramo)
                tramo = []
                continue
            e = eje_tronco(k / N)
            c1, c2 = A["ctrl"][k], Bf["ctrl"][k]
            d = (c2 - c1).length
            R1, R2 = A["wv"][k] * 0.97, Bf["wv"][k] * 0.97
            if d < 1e-4:
                continue
            a = max(0.0, min(d, (d * d + R1 * R1 - R2 * R2) / (2 * d)))
            h = math.sqrt(max(0.0, R1 * R1 - a * a))
            m = c1 + (c2 - c1) * (a / d)
            o = Vector((m.x - e.x, m.y - e.y, 0.0)).normalized()
            tramo.append((m + o * max(0.0, h - 0.01), 0.09 - 0.025 * k / N))
        surco(tramo)

    # 6. Horquillas a media longitud de cada brazo y dos fibras por brazo, a ±60° por arriba.
    brazos = [brazo_de[nb] for nb in range(len(BRAZOS))]
    horquillas = []
    hq = random.Random(2412)
    for nb, (pts, rr) in enumerate(brazos):
        i0 = int(len(pts) * hq.uniform(0.45, 0.58))
        a = pts[i0]
        tg = (pts[min(i0 + 2, len(pts) - 1)] - pts[max(i0 - 2, 0)])
        hz = Vector((tg.x, tg.y, 0.0)).normalized()
        g = math.radians(hq.uniform(35, 45)) * (1 if nb % 2 else -1)
        d = Vector((hz.x * math.cos(g) - hz.y * math.sin(g), hz.x * math.sin(g) + hz.y * math.cos(g), 0.0))
        largo = (pts[-1] - a).length * 0.8
        fin = a + d * largo + Vector((0, 0, hq.uniform(0.5, 1.1)))
        medio = a + d * largo * 0.45 + Vector((-d.y, d.x, 0.0)) * hq.uniform(-0.4, 0.4) + Vector((0, 0, 0.15))
        hp, hr = barro.branch([a, medio, fin], rr[i0] * 0.72, .09, sides=10, steps=6, flutes=.07)
        horquillas.append((hp, hr))
        for desf in ((-1.0,) if nb % 2 else (1.0,)):
            fib, fr = [], []
            for k in range(2, len(pts) - 3):
                tng = (pts[k + 1] - pts[k - 1]).normalized()
                lado = tng.cross(Vector((0, 0, 1)))
                lado = lado.normalized() if lado.length > 1e-3 else Vector((1, 0, 0))
                arriba = lado.cross(tng).normalized()
                fib.append(pts[k] + (arriba * 0.6 + lado * 0.8 * desf).normalized() * rr[k] * 0.86)
                fr.append(max(0.03, rr[k] * 0.15))
            barro.tube(fib, fr, sides=5, flutes=0)
    brazos.append(brazo_de[-1])
    brazos += horquillas
    # Ramas segundas: de cada brazo grande sube una hacia el segundo piso de la copa (5,8–7,0 m).
    rng = random.Random(23112026)
    for k, (pts, rr) in enumerate(brazos[:7]):
        i0 = int(len(pts) * 0.42)
        a = pts[i0]
        fuera = Vector((a.x, a.y, 0.0))
        fuera = fuera.normalized() if fuera.length > 1e-3 else Vector((0, 1, 0))
        lado = Vector((-fuera.y, fuera.x, 0.0)) * (1 if k % 2 else -1)
        fin = a + fuera * rng.uniform(0.4, 1.0) + lado * rng.uniform(0.6, 1.4) + Vector((0, 0, rng.uniform(1.9, 2.4)))
        medio = a.lerp(fin, 0.45) + lado * rng.uniform(0.4, 0.8) + fuera * rng.uniform(0.2, 0.6) + Vector((0, 0, -0.35))
        sp, sr = barro.branch([a, medio, fin], rr[i0] * 0.62, .09, sides=9, steps=6, flutes=.06)
        brazos.append((sp, sr))

    # 7. Raíces del frente y de los lados.
    puntas = []
    for k, (nombre, ctrl, ancho) in enumerate(RAICES):
        opciones = OPCIONES_ESPECIALES.get(nombre, OPCIONES_RAIZ)
        pasos = max(6, round(30 / (len(ctrl) - 1)))
        pts, widths, frames = root_loft(barro, ctrl, ancho, k + 3, steps=pasos, sides=12, cresta_lados=5, **opciones)
        choques(nombre, pts, widths)
        if ctrl[-1][2] < 0.0:
            # Punta en el suelo: donde el eje cruza la cota 0.
            for q0, q1, w0, w1 in zip(pts, pts[1:], widths, widths[1:]):
                if q0.z >= 0.0 > q1.z:
                    s = q0.z / (q0.z - q1.z)
                    q = q0.lerp(q1, s)
                    puntas.append((nombre, q, 2 * (w0 + (w1 - w0) * s)))
                    break

    # 8. El hueco: se cuenta lo que quede dentro y se le pone el fondo, una concha lisa en CortezaSombra con la forma
    #    de su mitad de atrás (vista por dentro), delante de los fustes que pasan por detrás.
    c, (rx, ry, rz) = HUECO
    dentro = 0
    for q in barro.v:
        if ((q[0] - c.x) / rx) ** 2 + ((q[1] - c.y) / ry) ** 2 + ((q[2] - c.z) / rz) ** 2 < 0.9:
            dentro += 1
    anillos, lados = 10, 18
    concha, caras = [], []
    for i in range(anillos + 1):
        th = math.pi * i / anillos                 # de arriba (0) a abajo (π)
        for j in range(lados + 1):
            ph = math.pi * j / lados               # de x+ a x− por detrás (y > centro)
            x, y, z = math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)
            y *= 1 + 0.06 * math.sin(3 * ph + 2 * th)
            q = Vector((c.x + x * rx * 0.98, c.y + y * ry * 0.98, max(-0.05, c.z + z * rz * 0.98)))
            # El hueco se sale del contorno del tronco por la derecha: lo que quede fuera se mete por el radio, para
            # que la concha no abulte (es fondo, no bulto).
            t = max(0.0, min(1.0, (q.z - Z0) / (ZCRUZ - Z0)))
            e = eje_tronco(t)
            ro, w = anillo_fuste(t)
            d = Vector((q.x - e.x, q.y - e.y, 0.0))
            tope = ro + 0.9 * w - 0.12
            if d.length > tope:
                q = Vector((e.x, e.y, q.z)) + d.normalized() * tope
            concha.append(tuple(q))
    for i in range(anillos):
        for j in range(lados):
            a, b = i * (lados + 1) + j, (i + 1) * (lados + 1) + j
            caras.append((a, a + 1, b + 1, b))      # hacia dentro: se ve desde delante del hueco
    barro.geometry(concha, caras, SOMBRA)
    print(f"[arbol] tronco: {len(FUSTES)} fustes sin fundir; vértices dentro del hueco: {dentro}")
    return barro.v, barro.f, barro.m, brazos, puntas


# ---------------------------------------------------------------- raíces del fondo (sustituyen al muro)


def construye_raices_fondo():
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
        alto_cruce = 0.40 + ancho * 0.72 + 0.05
        inicio = d * 1.0 + Vector((0, 0, 2.1 + 0.3 * math.sin(k)))
        ctrl = [inicio, d * 1.9 + Vector((0, 0, 1.55)), cruce - d * 0.55 + Vector((0, 0, alto_cruce + 0.1)),
                cruce + Vector((0, 0, alto_cruce)), cruce + d * 0.9 + Vector((0, 0, alto_cruce - 0.35)),
                cruce + d * 2.0 + lado * rng.uniform(-0.6, 0.6) + Vector((0, 0, -0.05)),
                cruce + d * 2.9 + lado * rng.uniform(-0.9, 0.9) + Vector((0, 0, -0.75))]
        pts, widths, frames = root_loft(barro, ctrl, ancho, k + 50, steps=10, punta=0.12)
        caminos.append((pts, widths))
        # Trenzadas de dos en dos: una raíz más fina se enrosca alrededor de cada una de las pares.
        if k % 2 == 0:
            hel, hr = [], []
            for i in range(2, len(pts) - 2):
                t = i / (len(pts) - 1)
                s2, n2, hh = frames[i]
                a = t * 4.2 * math.pi + k
                hel.append(pts[i] + (s2 * math.cos(a) * widths[i] + n2 * math.sin(a) * hh) * 1.02)
                hr.append(max(0.07, widths[i] * 0.34))
            barro.tube(hel, hr, sides=10, flutes=.08)
        fin = pts[-1]
        for q0, q1, w0, w1 in zip(pts, pts[1:], widths, widths[1:]):
            if q0.z >= -0.40 > q1.z:
                s = (q0.z + 0.40) / (q0.z - q1.z)
                puntas.append((f"fondo {b:.0f}°", q0.lerp(q1, s), 2 * (w0 + (w1 - w0) * s)))
                break
        else:
            puntas.append((f"fondo {b:.0f}°", fin, 2 * widths[-1]))
        # Por encima del pretil: en la franja del muro (r 9,5–10,05) el fondo de la raíz queda sobre la albardilla.
        for q, w, (s2, n2, hh) in zip(pts, widths, frames):
            rr = math.hypot(q.x, q.y + ESCENA_Z)
            if 9.45 < rr < 10.1 and q.z - hh < 0.40:
                print(f"[choque] raíz del fondo {b:.0f}°: toca el pretil (fondo a {q.z - hh:.2f} m)")
                break
    verts, caras = remallar(barro, voxel=0.05, triangulos=5800, suavizado=3, suelo=-0.62)
    return verts, caras, puntas, caminos


# ---------------------------------------------------------------- la copa (ronda 2: cúmulos y racimos por su superficie)
#
# La copa pintada es una masa continua y espesa de estrellas pequeñas en capas, como tejas. Aquí: una envolvente de
# parasol (arriba z_arriba(r), grueso de 2,5 m en el centro a 1,4 en el borde, el frente abierto para que se vea la
# cruz) rellena de cúmulos (elipsoides de 1–1,3 m), y los racimos repartidos con disco de Poisson solo por la superficie
# de la unión de los cúmulos (lo de dentro no se ve y no gasta triángulos), más una capa interior dorada a 0,3–0,4 m
# por debajo que asoma entre ellos. Cada parte de la copa tiene un tope de triángulos (COPA_TOPE).

COPA_X0, COPA_A, COPA_B = -0.3, 8.55, 5.45      # centro y semiejes de los centros de los cúmulos del borde
FRENTE = -math.pi / 2
COPA_TOPE = 30000
ESPACIO = {"fuera": 0.35, "abajo": 0.42, "bolsa": 0.54, "dentro": 0.66}   # distancia mínima entre racimos (m)


def _suave(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def copa_polar(x, y):
    """Radio normalizado (1 en el borde) y ángulo de un punto de la planta respecto al centro de la copa."""
    u, v = (x - COPA_X0) / COPA_A, y / COPA_B
    return math.hypot(u, v), math.atan2(v, u)


def muesca(th, r):
    """Peso (0–1) de la abertura del frente, donde la copa se levanta para enseñar la cruz y la luz."""
    dt = (th - FRENTE + math.pi) % (2 * math.pi) - math.pi
    return math.exp(-(dt / 0.75) ** 2) * _suave(0.2, 0.8, r)


def z_arriba(r):
    return 9.15 - 5.45 * min(r, 1.1) ** 1.6


def grosor(r):
    return 2.5 - 1.1 * min(r, 1.0)


def parte_de(x):
    return "O" if x < -3.2 else ("E" if x > 3.2 else "C")


def punto_de_rama(brazos, c, techo=None):
    """Punto de brazo más cercano a `c` (para colgar la ramilla de un cúmulo)."""
    mejor, dmin = None, 1e9
    for pts, rr in brazos:
        for q, r in zip(pts[::2], rr[::2]):
            if techo is not None and q.z > techo:
                continue
            d = (q - c).length
            if d < dmin:
                mejor, dmin = (q, r), d
    return mejor if mejor is not None else (None, None)


def cumulos_copa(rng):
    """Los cúmulos: borde, capa de arriba, techo de abajo, relleno entre los dos y una bolsa alrededor de cada luz."""
    cum = []

    def add(x, y, z, ax, ay, az, capa, luz=None):
        cum.append(dict(c=P(x, y, z), r=(ax, ay, az), capa=capa, luz=luz))

    def rejilla(paso, desfase):
        for j in range(-7, 8):
            for i in range(-9, 10):
                x = COPA_X0 + paso * (i + 0.5 * (j % 2) + desfase) + rng.uniform(-0.22, 0.22) * paso
                y = paso * 0.866 * (j + desfase) + rng.uniform(-0.18, 0.18) * paso
                yield x, y

    # Borde festoneado: cuelga a 2,9–3,4 m en los lados; en el frente se levanta y se abre.
    n = 34
    for k in range(n):
        th = 2 * math.pi * k / n + rng.uniform(-0.04, 0.04)
        r = 1.0 + rng.uniform(-0.03, 0.03)
        m = muesca(th, r)
        if m > 0.5:
            continue
        s = rng.uniform(0.92, 1.1)
        add(COPA_X0 + COPA_A * r * math.cos(th), COPA_B * r * math.sin(th),
            z_arriba(r) + 0.12 + rng.uniform(-0.15, 0.15) + 2.4 * m, 1.12 * s, 1.0 * s, 0.62, "borde")
    # Capa de arriba: cubre también el centro.
    for x, y in rejilla(1.55, 0.0):
        r, th = copa_polar(x, y)
        if r > 0.88:
            continue
        m = muesca(th, r)
        s = rng.uniform(0.9, 1.12)
        add(x, y, z_arriba(r) + 1.6 * m + rng.uniform(-0.18, 0.18), 1.2 * s, 1.2 * s, 0.56, "arriba")
    # Techo de abajo (y relleno entre las dos capas donde la copa es más gruesa que ellas). En el frente no hay: desde
    # la cámara de la pintura taparía las bolsas de luz de los lados de la cruz.
    for x, y in rejilla(1.6, 0.37):
        r, th = copa_polar(x, y)
        if r > 0.84 or muesca(th, r) > 0.12:
            continue
        s = rng.uniform(0.92, 1.12)
        zb = z_arriba(r) - grosor(r) + 0.55 + rng.uniform(-0.12, 0.12)
        add(x, y, zb, 1.15 * s, 1.15 * s, 0.55, "abajo")
        hueco = (z_arriba(r) - 0.56) - (zb + 0.55)
        if hueco > 0.0:
            add(x, y, (z_arriba(r) - 0.56 + zb + 0.55) / 2, 1.1, 1.1, hueco / 2 + 0.4, "medio")
    # Una bolsa alrededor de cada luz, colgada del techo: la luz queda dentro y se ve entre los racimos.
    for k, (c, (rx, rz, rh)) in enumerate(LUCES):
        r, th = copa_polar(c.x, c.y)
        bajo = c.z - rh - 0.25
        alto = max(c.z + rh + 0.35, z_arriba(r) - grosor(r) + 0.45)
        add(c.x, c.y, (bajo + alto) / 2, rx + 0.42, rz + 0.42, (alto - bajo) / 2, "bolsa", luz=k)
    # Por encima del Conservador (3,5 m y astas a 3,8–4,0) nada baja de 4,45.
    (cx, cy), _alto = CONSERVADOR
    for cu in cum:
        c, (ax, ay, az) = cu["c"], cu["r"]
        if abs(c.x - cx) < 1.6 + ax and abs(c.y - cy) < 0.8 + ay * 0.8:
            bajo = c.z - az - 0.2
            if bajo < 4.45:
                cu["c"] = P(c.x, c.y, c.z + 4.45 - bajo)
    return cum


def _area(a, b, c):
    p = 1.6075
    return 4 * math.pi * (((a * b) ** p + (a * c) ** p + (b * c) ** p) / 3) ** (1 / p)


def muestrea_racimos(cum, rng):
    """Sitios de los racimos: disco de Poisson sobre la superficie de la unión de los cúmulos ('fuera' y 'abajo', y
    'bolsa' en las de las luces) y sobre la de la unión de los cúmulos encogidos ('dentro'). Cada sitio: punto P,
    normal del cúmulo, índice del cúmulo y tipo."""
    celda = 2.6
    tabla = defaultdict(list)

    def clave(q, tam=celda):
        return (math.floor(q.x / tam), math.floor(q.y / tam), math.floor(q.z / tam))

    for k, cu in enumerate(cum):
        c, (ax, ay, az) = cu["c"], cu["r"]
        for ix in range(math.floor((c.x - ax) / celda), math.floor((c.x + ax) / celda) + 1):
            for iy in range(math.floor((c.y - ay) / celda), math.floor((c.y + ay) / celda) + 1):
                for iz in range(math.floor((c.z - az) / celda), math.floor((c.z + az) / celda) + 1):
                    tabla[(ix, iy, iz)].append(k)

    def dentro(q, escala, salvo, sin_bolsas=False):
        for k in tabla.get(clave(q), ()):
            if k == salvo:
                continue
            cu = cum[k]
            if sin_bolsas and cu["capa"] == "bolsa":
                continue
            c, (ax, ay, az) = cu["c"], cu["r"]
            dx, dy, dz = (q.x - c.x) / (ax * escala), (q.y - c.y) / (ay * escala), (q.z - c.z) / (az * escala)
            if dx * dx + dy * dy + dz * dz < 1.0:
                return True
        return False

    candidatos = []
    for k, cu in enumerate(cum):
        ax, ay, az = cu["r"]
        for capa in (("fuera", 1.0),) + ((("dentro", 0.62),) if cu["capa"] != "bolsa" else ()):
            nombre, esc = capa
            cuantos = int(_area(ax * esc, ay * esc, az * esc) * (26 if nombre == "fuera" else 12))
            for _ in range(cuantos):
                z = rng.uniform(-1.0, 1.0)
                f = rng.uniform(0.0, 2 * math.pi)
                s = math.sqrt(1 - z * z)
                candidatos.append((k, nombre, esc, Vector((s * math.cos(f), s * math.sin(f), z))))
    rng.shuffle(candidatos)
    rejas = {"fuera": defaultdict(list), "dentro": defaultdict(list)}
    sitios = []
    for (k, nombre, esc, d) in candidatos:
        cu = cum[k]
        c, (ax, ay, az) = cu["c"], cu["r"]
        q = c + Vector((d.x * ax, d.y * ay, d.z * az)) * esc
        nrm = Vector((d.x / ax, d.y / ay, d.z / az)).normalized()
        if nombre == "fuera":
            if dentro(q, 0.93, k):
                continue
            tipo = "bolsa" if cu["capa"] == "bolsa" else ("abajo" if nrm.z < -0.35 else "fuera")
        else:
            if dentro(q, esc * 0.95, k, sin_bolsas=True):
                continue
            tipo = "dentro"
        # La parte C tiene el 40 % de la planta y el mismo tope que las otras: allí los racimos van algo más sueltos.
        esp = ESPACIO[tipo] * (1.0 if parte_de(q.x) == "C" else 0.9)
        reja = rejas["dentro" if tipo == "dentro" else "fuera"]
        ck = clave(q, 0.36)
        cerca = False
        for ix in range(ck[0] - 2, ck[0] + 3):
            for iy in range(ck[1] - 2, ck[1] + 3):
                for iz in range(ck[2] - 2, ck[2] + 3):
                    for (o, e2) in reja.get((ix, iy, iz), ()):
                        if (o - q).length < max(esp, e2):
                            cerca = True
                            break
                    if cerca:
                        break
                if cerca:
                    break
            if cerca:
                break
        if cerca:
            continue
        reja[ck].append((q, esp))
        sitios.append(dict(q=q, n=nrm, k=k, tipo=tipo))
    return sitios


def paleta_copa(rng, s, cu):
    """Color de un racimo según dónde está: abajo y dentro, dorado; la mitad baja y junto a la luz, dorado con puntas
    blancas; fuera, blanco rosado; el borde de arriba, blanco con las puntas lila."""
    tipo, q, n = s["tipo"], s["q"], s["n"]
    if tipo in ("abajo", "dentro", "bolsa"):
        return P_CALIDO_PLENO if rng.random() < 0.62 else P_CALIDO
    r, _th = copa_polar(q.x, q.y)
    hn = (q.z - 3.0) / 6.4
    loc = (q.z - cu["c"].z) / cu["r"][2]
    w = 1.5 - 1.7 * hn - 0.6 * max(0.0, r - 0.6) - 0.25 * loc + rng.uniform(-0.18, 0.18)
    for (c, (rx, rz, rh)) in LUCES:
        d = (q - c).length - max(rx, rz, rh)
        if d < 1.6:
            w += 0.3 * (1 - d / 1.6)
    if w > 0.75:
        return P_CALIDO_PLENO
    if w > 0.45:
        return P_CALIDO
    if w > 0.22:
        return P_BLANCO_CALIDO
    # Lila solo en el borde de arriba, y suave: casi todo en las puntas.
    cima = q.z - (z_arriba(r) + 0.25)
    if hn > 0.62 and n.z > 0.3 and cima > -0.35:
        x = rng.random()
        if x < 0.04:
            return P_LILA_BLANCO
        if x < 0.45:
            return P_BLANCO_LILA
    return P_BLANCO


def ramilla(p, ctrl, r0, r1, lados=4, pasos=2):
    """Ramilla de pocos lados (dentro de la copa solo se ve entre racimos), en el marco P. Devuelve sus triángulos."""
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
    p.mesh(verts, caras, "CortezaBlanca", smooth=True)
    return 2 * lados * (n - 1)


def construye_copa(partes, brazos):
    rng = random.Random(1532026)
    cum = cumulos_copa(rng)
    # Ramillas: de un brazo a cada cúmulo del techo, del borde y del relleno, con una horquilla dentro del cúmulo.
    gasto = {"O": 0, "C": 0, "E": 0}
    nram = 0
    for cu in cum:
        if cu["capa"] not in ("abajo", "borde", "medio"):
            continue
        c, (ax, ay, az) = cu["c"], cu["r"]
        vientre = c - Vector((0, 0, az * 0.3))
        q, r = punto_de_rama(brazos, vientre, techo=vientre.z + 0.4)
        if q is None or not (0.6 < (q - vientre).length < 5.0):
            continue
        parte = parte_de(c.x)
        medio = q.lerp(vientre, 0.5) + Vector((0, 0, 0.25))
        r0 = max(0.04, min(0.11, r * 0.45))
        gasto[parte] += ramilla(partes[parte], [q, medio, vientre], r0, 0.025)
        horca = medio.lerp(vientre, 0.6)
        lado = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.1, 0.5))).normalized()
        gasto[parte] += ramilla(partes[parte], [horca, horca + lado * rng.uniform(0.55, 0.85)], 0.03, 0.015, lados=3)
        nram += 1
    # Núcleo escondido: un grumo dorado de 20 triángulos dentro de cada cúmulo (a 0,7 de su tamaño). No se ve de
    # frente, pero tapa el cielo que asomaría entre racimos y deja ver oro, como el interior encendido de la pintura.
    for k, cu in enumerate(cum):
        if cu["capa"] not in ("arriba", "abajo", "borde", "medio"):
            continue
        c, (ax, ay, az) = cu["c"], cu["r"]
        parte = parte_de(c.x)
        # Dorado en todos: entre racimos se lee como la luz de dentro. (Blanco, sin emisión, se sombrea como una
        # bola lisa y gris: se probó en la ronda 2 y se ven placas.)
        mat = "FlorCalida"
        elipsoide(partes[parte], a_unity(c), (ax * 0.82, az * 0.72, ay * 0.82), mat, semilla=300 + k,
                  relieve=0.18, subdiv=1, frecuencia=2.0)
        gasto[parte] += 20
    print(f"[arbol] copa: ramillas y núcleos, triángulos por parte {gasto}")
    sitios = muestrea_racimos(cum, rng)
    # Racimos: forma y color por sitio; se ponen por prioridad (fuera, abajo y bolsas, dentro) hasta el tope.
    prioridad = {"fuera": 0, "abajo": 1, "bolsa": 1, "dentro": 2}
    for s in sitios:
        s["parte"] = parte_de(s["q"].x)
        s["orden"] = (prioridad[s["tipo"]], rng.random())
    sitios.sort(key=lambda s: s["orden"])
    puestos = {"O": 0, "C": 0, "E": 0}
    por_tipo = defaultdict(int)
    arriba = Vector((0, 0, 1))
    for i, s in enumerate(sitios):
        parte, tipo, q, n = s["parte"], s["tipo"], s["q"], s["n"]
        cu = cum[s["k"]]
        if tipo == "fuera":
            lob = 6 if rng.random() < 0.08 else 5
            coste, forma = 5 * lob, "redondo"
        else:
            lob, coste, forma = 5, 20, "punta"
        if gasto[parte] + coste > COPA_TOPE:
            continue
        if tipo == "fuera":
            nr = (n + arriba * (0.5 * max(0.0, n.z) + 0.25)).normalized()
            tam, cupula, caida = rng.uniform(0.52, 0.66), 0.30, 0.50
            luz = cu["c"]
        elif tipo == "abajo":
            nr = (n - arriba * 0.6).normalized()
            tam, cupula, caida = rng.uniform(0.50, 0.62), 0.25, 0.30
            luz = cu["c"]
        elif tipo == "bolsa":
            nr = n
            tam, cupula, caida = rng.uniform(0.50, 0.62), 0.25, 0.35
            luz = LUCES[cu["luz"]][0]
        else:
            nr = n
            tam, cupula, caida = rng.uniform(0.50, 0.60), 0.25, 0.35
            luz = cu["c"]
        racimo(partes[parte], a_unity(q), a_unity(nr), tam, mats=paleta_copa(rng, s, cu), luz=a_unity(luz),
               lobulos=lob, semilla=7000 + i, cupula=cupula, caida=caida, lobulo=forma)
        gasto[parte] += coste
        puestos[parte] += 1
        por_tipo[tipo] += 1
    total = sum(puestos.values())
    print(f"[arbol] copa: {len(cum)} cúmulos, {len(sitios)} sitios, {total} racimos puestos (O {puestos['O']}, "
          f"C {puestos['C']}, E {puestos['E']}; fuera {por_tipo['fuera']}, abajo {por_tipo['abajo']}, "
          f"bolsas {por_tipo['bolsa']}, dentro {por_tipo['dentro']}), {nram} ramillas")
    return cum


# ---------------------------------------------------------------- luz, grieta, enredadera

LUCES = [  # centro P y semiejes (x, z, alto): bolsas de luz entre los brazos, dentro de bolsas de racimos
    (P(0.1, 1.0, 5.25), (1.25, 1.2, 0.95)),
    (P(-2.6, 0.0, 5.15), (0.9, 0.85, 0.7)),
    (P(2.8, 0.15, 5.05), (0.95, 0.85, 0.7)),
    (P(-5.3, 0.4, 4.55), (0.8, 0.75, 0.6)),
    (P(5.4, 0.25, 4.65), (0.8, 0.75, 0.6)),
    (P(0.3, 2.9, 5.4), (1.0, 0.9, 0.75)),
    (P(-2.5, 2.4, 6.1), (0.8, 0.75, 0.6)),
    (P(2.6, 2.2, 6.2), (0.8, 0.75, 0.6)),
]


def construye_luz(p):
    """Cada bolsa de luz en grumos (uno grande y uno o dos pequeños, muy abollados) dentro de su semieje: entre los
    racimos de su bolsa se ve como un resplandor de borde roto, no como un disco."""
    rng = random.Random(4242)
    for k, (c, (rx, rz, rh)) in enumerate(LUCES):
        elipsoide(p, a_unity(c), (rx * 0.74, rh * 0.78, rz * 0.74), "ArbolLuz", semilla=k, relieve=0.34, subdiv=2,
                  frecuencia=2.3)
        for s in range(2 if k < 3 else 1):
            a = rng.uniform(0, 2 * math.pi)
            off = P(math.cos(a) * rx * 0.42, math.sin(a) * rz * 0.42, rng.uniform(-0.25, 0.2) * rh)
            elipsoide(p, a_unity(c + off), (rx * 0.5, rh * 0.55, rz * 0.5), "ArbolLuz", semilla=k * 7 + s + 1,
                      relieve=0.32, subdiv=2, frecuencia=2.6)


def en_corteza(bvh, q, separa=0.0):
    hit, n, _i, _d = bvh.find_nearest(Vector(q))
    if hit is None:
        return None, None
    return hit + n * separa, n


def construye_grieta(p, bvh, bvh_fondo):
    """La hendidura encendida del fuste izquierdo (1,8–4,1 m, 0,45 de ancho en el centro) y las motas y vetas de
    savia por la corteza. Devuelve los bordes de la grieta (para los labios, que son del tronco)."""
    verts, caras, mats = [], [], []
    filas = 15
    bordes_i, bordes_d = [], []
    for k in range(filas + 1):
        t = k / filas
        z = 1.8 + 2.3 * t
        x = -0.3 + 0.07 * math.sin(t * 5.0) - 0.05 * t
        hit, n, _i, _d = bvh.ray_cast(Vector((x, -12.0, z)), Vector((0, 1, 0)), 30.0)
        if hit is None:
            continue
        lado = n.cross(Vector((0, 0, 1)))
        lado = lado.normalized() if lado.length > 1e-3 else Vector((1, 0, 0))
        w = 0.225 * math.sin(math.pi * t) ** 0.75 + 0.012
        fila = [hit - lado * w + n * 0.012, hit - lado * w * 0.35 + n * 0.03, hit + lado * w * 0.35 + n * 0.03,
                hit + lado * w + n * 0.012]
        base = len(verts)
        verts += fila
        bordes_i.append(hit - lado * (w + 0.07))
        bordes_d.append(hit + lado * (w + 0.07))
        if base >= 4:
            a = base - 4
            caras += [(a, a + 1, base + 1, base), (a + 1, a + 2, base + 2, base + 1), (a + 2, a + 3, base + 3, base + 2)]
            mats += ["SaviaLuz", "ArbolLuz", "SaviaLuz"]
    # Motas de 4–14 cm, alargadas a lo largo de la fibra, sobre la corteza del tronco, las raíces y las del fondo.
    rng = random.Random(77)
    puestas = 0
    for intento in range(900):
        if puestas >= 96:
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
        if abs(hit.x - c.x) < 1.0 and hit.y < -1.4 and hit.z < 2.8:
            continue
        sube = Vector((0, 0, 1)) - n * n.z
        sube = sube.normalized() if sube.length > 1e-3 else Vector((1, 0, 0))
        lado = n.cross(sube).normalized()
        largo, ancho = rng.uniform(0.04, 0.14), rng.uniform(0.032, 0.055)
        q = hit + n * 0.008
        base = len(verts)
        verts += [q + sube * largo * 0.5, q + lado * ancho * 0.5, q - sube * largo * 0.5, q - lado * ancho * 0.5,
                  q + n * 0.014]
        caras += [(base, base + 1, base + 4), (base + 1, base + 2, base + 4), (base + 2, base + 3, base + 4),
                  (base + 3, base, base + 4)]
        mats += ["SaviaLuz"] * 4
        puestas += 1
    # Vetas de savia del usuario (sap_ribbon): goterones que bajan por la corteza del frente y de los lados.
    for k in range(22):
        a = math.radians(rng.uniform(190, 350) if k < 15 else rng.uniform(10, 170))
        z0 = rng.uniform(0.6, 3.6)
        hit, n, _i, _d = bvh.ray_cast(Vector((math.cos(a) * 9.0, math.sin(a) * 9.0, z0)),
                                      Vector((-math.cos(a), -math.sin(a), 0.0)), 12.0)
        if hit is None:
            continue
        c, _ = HUECO
        if abs(hit.x - c.x) < 1.0 and hit.y < -1.4 and hit.z < 2.8:
            continue
        linea, q = [], hit
        largo = rng.uniform(0.3, 0.7)
        for s in range(7):
            q2, _n2 = en_corteza(bvh, q + Vector((0.02 * math.sin(s * 1.7 + k), 0.0, -largo / 6.0 * (s > 0))), 0.01)
            if q2 is None:
                break
            linea.append(q2)
            q = q2
        if len(linea) > 2:
            anchos = [0.016 + 0.014 * math.sin(math.pi * i / (len(linea) - 1)) for i in range(len(linea))]
            sap_ribbon(bvh, linea, anchos, verts, caras, mats, "SaviaLuz")
    a_pieza(p, verts, caras, "SaviaLuz", liso=True, mats=mats)
    print(f"[arbol] motas de savia: {puestas}")
    return bordes_i, bordes_d


def construye_enredadera(p, bvh):
    """La fibra oscura que cruza el tronco en diagonal: sube de la arena por la raíz F2, cruza el frente por encima de
    la grieta, da la vuelta por la derecha y baja por detrás. Ø 0,12 que adelgaza en las puntas, espinas romas cada
    0,3 m y una rama corta que se mete en la grieta."""
    ctrl = [(-2.55, -1.95, -0.06), (-2.35, -1.55, 0.55), (-1.85, -1.55, 1.45), (-1.15, -2.0, 2.25), (-0.3, -2.15, 3.0),
            (0.5, -2.05, 3.5), (1.25, -1.75, 3.85), (2.05, -0.65, 3.65), (2.1, 0.6, 3.2), (1.45, 1.6, 2.6),
            (0.7, 2.1, 1.8), (0.4, 2.35, 0.9), (0.3, 2.55, 0.05)]
    pts = spline(ctrl, 6)
    # Pegada a la corteza: cada punto se lleva a 5 cm de la superficie (sin atravesarla) y se alisa.
    pegados = []
    for q in pts:
        hit, n, _i, d = bvh.find_nearest(q)
        if hit is not None and d < 0.9 and q.z > 0.15:
            pegados.append(hit + n * 0.055)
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
    k = min(range(n), key=lambda i: (pegados[i] - Vector((-0.3, -2.1, 3.0))).length)
    ram = [pegados[k], pegados[k] + Vector((0.02, -0.03, -0.25)), pegados[k] + Vector((0.0, 0.05, -0.55))]
    ram = spline(ram, 4)
    ram = [en_corteza(bvh, q, 0.02)[0] or q for q in ram]
    m.tube(ram, [0.042 * (1 - 0.6 * i / (len(ram) - 1)) for i in range(len(ram))], sides=6)
    a_pieza(p, m.v, m.f, "RaizOscura")
    return pegados


def labios(p, bvh, bordes_i, bordes_d):
    """Labios de corteza a los dos lados de la grieta (en la pieza del tronco)."""
    m = Malla()
    for borde in (bordes_i, bordes_d):
        pts = [en_corteza(bvh, q, 0.0)[0] for q in borde]
        pts = [q for q in pts if q is not None]
        if len(pts) > 2:
            pts = spline(pts, 2)
            # Hinchados y medio hundidos en la corteza: labio, no cordón.
            rr = [0.05 + 0.08 * math.sin(math.pi * i / (len(pts) - 1)) ** 0.7 for i in range(len(pts))]
            m.tube(pts, rr, sides=8)
    a_pieza(p, m.v, m.f, "CortezaBlanca")


NUDOS = [(-1.35, -1.75, 2.75, .26), (1.95, -1.55, 3.3, .2), (-0.9, -2.15, 0.9, .18),
         (0.7, 1.95, 2.3, .24), (-1.7, 1.4, 1.6, .2), (2.0, 1.0, 1.2, .18)]


def nudos(p, bvh):
    """Los nudos y cicatrices del usuario: un bulto oval en la corteza (en el rumbo y la altura de los suyos, sobre el
    fuste que caiga allí) y un aro de corteza alrededor."""
    m = Malla()
    for (x, y, z, s) in NUDOS:
        a = math.atan2(y, x)
        hit, normal, _i, _d = bvh.ray_cast(Vector((math.cos(a) * 7.0, math.sin(a) * 7.0, z)),
                                            Vector((-math.cos(a), -math.sin(a), 0.0)), 10.0)
        if hit is None:
            continue
        up = Vector((0, 0, 1))
        right = normal.cross(up).normalized()
        up = right.cross(normal).normalized()
        c = hit - normal * s * 0.25
        m.tube(spline([c - up * s * 1.2, c, c + up * s * 1.2], 4),
               [s * .3, s * .75, s * .75, s * .75, s * .3, s * .3, s * .3, s * .3, s * .3][:9], sides=10)
        oval = []
        for k in range(24):
            b = k * 2 * math.pi / 24
            var = 1 + .10 * math.sin(3 * b + .4) + .045 * math.sin(7 * b)
            q, _ = en_corteza(bvh, hit + right * math.cos(b) * s * 1.05 * var + up * math.sin(b) * s * 1.6 * var, 0.0)
            if q is not None:
                oval.append(q)
        if len(oval) > 8:
            oval.append(oval[0])
            m.tube(oval, [0.055] * len(oval), sides=6, caps=False)
    a_pieza(p, m.v, m.f, "CortezaBlanca")


# ---------------------------------------------------------------- vistas para el usuario (Eevee, luz encendida)

PINTURA = dict(F=5899.0, H0=-1666.0, ALTURA=53.03, CAM_X=-0.17, CAM_Z=-144.16, ANCHO=1536, ALTO=1024)
EMISION = {"ArbolLuz": 0.9, "SaviaLuz": 2.2, "FlorCalida": 0.45}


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
    w = bpy.data.worlds.new("Anochecer")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*fondo, 1.0)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    escena.world = w
    # Luna fría desde el noroeste y relleno suave del cielo; la luz cálida sale del propio árbol.
    luna = bpy.data.lights.new("Luna", "SUN")
    luna.energy = 0.9
    luna.color = (0.70, 0.76, 1.0)
    luna.angle = math.radians(8)
    o = bpy.data.objects.new("Luna", luna)
    escena.collection.objects.link(o)
    o.rotation_euler = (math.radians(55), 0, math.radians(150))
    relleno = bpy.data.lights.new("Relleno", "SUN")
    relleno.energy = 1.6
    relleno.color = (1.0, 0.92, 0.95)
    relleno.use_shadow = False
    o = bpy.data.objects.new("Relleno", relleno)
    escena.collection.objects.link(o)
    o.rotation_euler = (math.radians(-58), 0, math.radians(12))
    return escena


def _luces_del_arbol(origen_blender):
    """Las luces puntuales del constructor, en los centros de las bolsas de luz."""
    escena = bpy.context.scene
    for k, (c, (rx, rz, rh)) in enumerate(LUCES):
        d = bpy.data.lights.new(f"LuzArbol{k}", "POINT")
        d.energy = 1300.0 * (rx * rz * rh) ** 0.5 / 1.5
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
    tronco = piece("Corazon_Arbol_Tronco")
    copa = {k: piece(f"Corazon_Arbol_Copa_{k}") for k in ("O", "C", "E")}
    luz = piece("Corazon_Arbol_Luz")
    grieta = piece("Corazon_Arbol_Grieta")
    enredadera = piece("Corazon_Arbol_Enredadera")
    fondo = piece("Corazon_Arbol_Raices_Fondo")

    tv, tc, tm, brazos, puntas = construye_tronco()
    a_pieza(tronco, tv, tc, "CortezaBlanca", mats=tm)
    bvh = bvh_de(tv, tc)
    fv, fc, puntas_fondo, _caminos = construye_raices_fondo()
    a_pieza(fondo, fv, fc, "CortezaBlanca")
    bvh_fondo = bvh_de(fv, fc)

    bi, bd = construye_grieta(grieta, bvh, bvh_fondo)
    labios(tronco, bvh, bi, bd)
    nudos(tronco, bvh)
    construye_enredadera(enredadera, bvh)
    construye_luz(luz)
    construye_copa(copa, brazos)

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
    # Lo bajo de la copa que cae sobre el Conservador y sobre las zonas seguras.
    cos = [de_blender(v.co) for pz in copa.values() for v in pz.bm.verts]
    (cx, cy), _alto = CONSERVADOR
    sobre = [q[1] for q in cos if abs(q[0] - cx) < 1.6 and abs(q[2] - cy) < 0.8]
    if sobre:
        print(f"[encaje] copa sobre el Conservador: lo más bajo a {min(sobre):.2f} m")
    for i, (zx, zy) in enumerate(ZONAS):
        sobre = [q[1] for q in cos if math.hypot(q[0] - zx, q[2] - zy) < 1.0]
        if sobre:
            print(f"[encaje] copa sobre la zona {'NO' if i == 0 else 'NE'}: lo más bajo a {min(sobre):.2f} m")
    lados = [q[1] for q in cos if abs(q[0]) > 6.0]
    print(f"[encaje] copa: lo más bajo en los lados (|x| > 6) a {min(lados):.2f} m; alto total {max(q[1] for q in cos):.2f} m")

    if len(argv) < 2:
        raise SystemExit("Uso: ... -- <salida.blend> <salida.fbx> [vista.png [prefijos [vista]]]")
    medidas()
    total = sum(pz.triangles() for pz in pieces)
    print(f"[arbol] total LOD0: {total} triángulos (topes de la ronda 2: tronco 45 000, copa 30 000 por parte)")
    vista = argv[2] if len(argv) > 2 and argv[2] not in ("", "-") else None
    export(argv[0], argv[1], vista,
           only=[n for n in argv[3].split(",") if n] if len(argv) > 3 and argv[3] not in ("", "-") else None,
           collection_name="CorazonArbol", view=argv[4] if len(argv) > 4 else "sur", background=(0.035, 0.065, 0.11))
    carpeta = os.environ.get("ARBOL_VISTAS")
    if carpeta:
        vistas_usuario(carpeta, bpy.data.collections["CorazonArbol"])


principal()
