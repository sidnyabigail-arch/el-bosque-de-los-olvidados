"""Kit «árbol» del Corazón Blanco: el Corazón Blanco v4 (El bosque de los olvidados).

Parte del árbol del usuario (`Art/scripts/arbol_central_detallado_v3.py`, versiones v1–v3 en `Art/CorazonBlanco/`,
que no se tocan) y lo acerca a la pintura (`Art/Regions/conceptos-v1/07-corazon-blanco-v2.png`, recortes
`det-arbol*.jpg`). Del suyo se copian las funciones del esqueleto (`spline`, `Mesh` → `Malla`, `root_loft`, las
costillas en espiral, el vaciado basal, `bark_segments`, `sap_ribbon`) y se usan con parámetros nuevos sobre una
escena vacía. Lo que cambia, medido en el plano (§9.2 de `Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md`):

- Alto total 9,6 m (el suyo, 14,8); copa en parasol aplanado de 19,2 × 13 m, toda flor (racimos estrellados de
  `corazon_flor.py`), con el borde a 2,8–3,4 m en los lados y abierta en el centro del frente para que se vea la cruz.
- Cruz a 3,2–3,8 m y brazos casi horizontales que suben al final.
- Tronco de Ø 4,4 a 2,4 m, trenzado en cinco fustes que dan media vuelta y siguen en los brazos.
- Raíces de 3 a 4,5 m que se hunden en la arena sin pisar las gradas, las zonas seguras, los nichos ni los
  nacimientos de los conductos; las de atrás pasan por encima del muro y bajan por fuera.
- Luz: bolsas doradas dentro de la copa, la grieta encendida de 2,3 m y las motas, en piezas aparte.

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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from kit_formas import *  # noqa: E402,F401,F403
from corazon_flor import mata, racimo, srgb  # noqa: E402

# Claves del §5 del plano (color de la pintura en sRGB; MATERIALS los guarda lineales).
MATERIALS.update({
    "CortezaBlanca": srgb(192, 165, 159),   # (168, 135, 128) en sombra, (215, 195, 190) al sol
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
    """El `Mesh` del generador del usuario, sin materiales: vértices y caras en el marco P."""

    def __init__(self):
        self.v = []
        self.f = []

    def geometry(self, vertices, faces):
        n = len(self.v)
        self.v.extend(tuple(v) for v in vertices)
        self.f.extend(tuple(n + i for i in face) for face in faces)

    def tube(self, points, radii, sides=12, flutes=0, caps=True):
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
        self.geometry(verts, faces)

    def branch(self, controls, r0, r1, sides=12, steps=10, flutes=.05):
        pts = spline(controls, steps)
        radii = [r1 + (r0 - r1) * (1 - i / (len(pts) - 1)) ** 1.25 for i in range(len(pts))]
        self.tube(pts, radii, sides, flutes)
        return pts, radii


def root_loft(malla, controls, width, seed, steps=14, punta=0.10, sides=20):
    """El `root_loft` del usuario: raíz de sección oval con flautas que se tuerce. Aquí la punta no acaba en 5 cm
    sino con `punta` de semiancho (0,08–0,12, el de las raíces de las juntas), porque se hunde en la arena."""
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
        h = w * (.68 + .10 * math.sin(t * 7 + seed))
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
        malla.tube(crest, sizes, sides=10, flutes=.10)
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


# ---------------------------------------------------------------- tronco, cruz y brazos

# Cinco fustes que suben trenzados dando media vuelta (de abajo arriba, en el sentido contrario a las agujas visto
# desde arriba) y arriba siguen en los brazos. Ángulos desde +x hacia +y (el fondo); el frente es 270°.
FUSTES_ARRIBA = [0.0, 85.0, 150.0, 210.0, 300.0]
Z0, ZCRUZ = -0.45, 3.55

BRAZOS = [
    # (puntos de control P, radio inicial, radio final, índice del fuste del que sale o None)
    ([(-2.0, -0.35, 3.75), (-3.9, -0.15, 3.95), (-5.7, 0.25, 4.05), (-7.3, 0.45, 4.35), (-8.5, 0.65, 4.85)], .66, .11, 3),
    ([(2.0, -0.05, 3.75), (3.8, 0.15, 3.95), (5.6, 0.45, 4.1), (7.2, 0.65, 4.4), (8.45, 0.85, 4.95)], .66, .11, 0),
    ([(-0.5, -0.5, 3.45), (-1.7, -1.6, 3.85), (-3.0, -2.8, 4.1), (-4.3, -3.8, 4.4), (-5.4, -4.4, 4.9)], .54, .10, None),
    ([(1.7, -1.6, 4.25), (2.9, -2.75, 4.65), (4.2, -3.7, 4.8), (5.4, -4.35, 5.15)], .54, .10, 4),
    ([(-1.8, 1.6, 3.8), (-3.2, 2.8, 4.05), (-4.6, 3.75, 4.35), (-5.7, 4.4, 4.85)], .54, .10, 2),
    ([(0.5, 0.5, 3.55), (1.8, 1.7, 3.9), (3.3, 2.8, 4.15), (4.7, 3.7, 4.45), (5.8, 4.35, 4.95)], .54, .10, None),
    ([(0.3, 1.9, 4.0), (-0.1, 3.3, 4.35), (0.2, 4.5, 4.7), (0.0, 5.4, 5.2)], .50, .10, 1),
    ([(-0.1, -0.6, 3.75), (-0.6, -1.8, 4.5), (-0.5, -3.1, 5.15), (0.0, -4.2, 5.6), (0.4, -5.0, 6.1)], .45, .10, None),
]
GUIA = ([(0.0, 0.1, 3.6), (0.25, 0.25, 4.9), (-0.15, 0.35, 6.1), (0.15, 0.4, 7.3), (0.0, 0.45, 8.2)], .62, .12)

# Raíces del frente y de los lados (en la pieza del tronco). Las puntas acaban bajo la arena (z −0,25) con el
# semiancho de las raíces de las juntas; los sitios están comprobados contra lo que no se puede pisar.
RAICES = [
    ("J1 jamba izquierda del hueco", [(0.3, -0.9, 2.6), (0.45, -1.9, 1.6), (0.35, -2.6, 0.7), (0.3, -2.95, 0.1), (0.28, -3.1, -0.28)], .50),
    ("J2 jamba derecha del hueco", [(2.4, -0.5, 2.5), (3.0, -1.4, 1.6), (3.15, -2.2, 0.75), (3.2, -2.68, 0.1), (3.2, -2.85, -0.28)], .44),
    ("F1 frente izquierda", [(-0.6, -1.2, 2.2), (-0.8, -2.2, 1.1), (-0.95, -2.9, 0.35), (-1.0, -3.15, -0.28)], .36),
    ("F1b frente izquierda fina", [(-0.2, -1.5, 1.6), (-0.35, -2.3, 0.8), (-0.4, -2.85, 0.25), (-0.42, -3.05, -0.28)], .24),
    ("F2 frente oeste", [(-1.4, -0.9, 2.0), (-2.1, -1.35, 1.0), (-2.5, -1.6, 0.3), (-2.62, -1.68, -0.28)], .34),
    ("W1 oeste", [(-1.6, 0.3, 2.2), (-2.6, 0.6, 1.2), (-3.35, 0.95, 0.45), (-3.8, 1.1, -0.28)], .42),
    ("W1b oeste fina", [(-1.9, 0.9, 1.7), (-2.6, 1.3, 0.9), (-3.0, 1.55, 0.3), (-3.15, 1.62, -0.28)], .26),
    ("W2 oeste corta", [(-1.7, -0.45, 1.8), (-2.3, -0.55, 0.9), (-2.6, -0.5, 0.25), (-2.7, -0.48, -0.28)], .32),
    ("E1 este", [(1.7, 0.3, 2.2), (2.7, 0.55, 1.2), (3.55, 0.85, 0.45), (4.1, 1.0, -0.28)], .42),
    ("E1b este fina", [(1.9, 1.0, 1.7), (2.55, 1.3, 0.9), (2.85, 1.45, 0.3), (2.92, 1.5, -0.28)], .26),
    ("E2 este corta", [(1.8, -0.4, 1.8), (2.45, -0.6, 0.9), (2.85, -0.7, 0.25), (2.95, -0.72, -0.28)], .32),
]


def fuste(i, t):
    """Punto del eje y radio del fuste i a la altura relativa t (0 pie, 1 cruz)."""
    arriba = math.radians(FUSTES_ARRIBA[i])
    a = arriba - math.pi * (1.0 - t)                 # media vuelta de abajo arriba
    # Fuste columnar (Ø 4,2–4,4 entre 1 y 3 m) que solo se abre abajo, en el pie de las raíces.
    abajo = max(0.0, 1.0 - t / 0.3) ** 2
    ro = 1.74 + 0.4 * abajo - 0.42 * max(0.0, (t - 0.3) / 0.7) ** 1.5
    rs = 0.75 + 0.2 * abajo - 0.08 * t
    z = Z0 + (ZCRUZ - Z0) * t
    eje = Vector((-0.25 * math.sin(math.pi * t), 0.10 * t, 0.0))
    return eje + Vector((math.cos(a) * ro, math.sin(a) * ro, z)), rs, a


def construye_tronco():
    barro = Malla()
    # Núcleo que rellena entre los fustes (sinuoso, como el tronco del usuario).
    nucleo = spline([(0.0, 0.0, Z0), (-0.12, 0.05, 1.2), (-0.25, 0.1, 2.4), (-0.1, 0.15, 3.3), (0.05, 0.2, 3.95)], 8)
    radios = [1.05 - 0.45 * (k / (len(nucleo) - 1)) for k in range(len(nucleo))]
    barro.tube(nucleo, radios, sides=32, flutes=.10)
    # Los cinco fustes trenzados, cada uno con dos fibras gruesas encima.
    for i in range(len(FUSTES_ARRIBA)):
        pts, rr = [], []
        for k in range(29):
            q, rs, _a = fuste(i, k / 28)
            pts.append(q)
            rr.append(rs)
        barro.tube(pts, rr, sides=28, flutes=.07)
        for desf in (-1.05, 0.0, 1.05):
            fib, fr = [], []
            for k in range(2, 28):
                t = k / 28
                q, rs, a = fuste(i, t)
                b = a + desf + 0.25 * math.sin(t * 9 + i)
                fib.append(q + Vector((math.cos(b), math.sin(b), 0.0)) * rs * 0.92)
                fr.append(0.10 + 0.07 * math.sin(math.pi * t))
            barro.tube(fib, fr, sides=10, flutes=0)
    # Las siete costillas en espiral del usuario, con el giro de los fustes (media vuelta) y por fuera de ellos.
    for j in range(7):
        pts, rr = [], []
        for k in range(1, 27):
            t = k / 27
            a = 2 * math.pi * j / 7 + math.pi * t + .15 * math.sin(t * 7 + j * .8)
            q, rs, _a = fuste(0, t)
            ro = (q.xy - Vector((-0.25 * math.sin(math.pi * t), 0.10 * t))).length + rs * 0.80
            eje = Vector((-0.25 * math.sin(math.pi * t), 0.10 * t, q.z))
            pts.append(eje + Vector((math.cos(a) * ro, math.sin(a) * ro, 0.0)))
            taper = min(1, (1 - t) * 6)
            rr.append(max(.03, (.10 + .14 * (1 - t) ** .7) * (.72 + .28 * math.sin(math.pi * t)) * taper))
        barro.tube(pts, rr, sides=12, flutes=.11)
    # Brazos: los de un fuste empiezan en su punta, los demás en la cruz.
    brazos = []
    horquillas = []
    ondula = random.Random(2411)
    for nb, (ctrl, r0, r1, f) in enumerate(BRAZOS):
        c = [Vector(q) for q in ctrl]
        # Sinuosos: los puntos de en medio se mueven de lado y de alto (en la pintura ningún brazo es recto).
        for k in range(1, len(c) - 1):
            d = (c[k + 1] - c[k - 1])
            lado = Vector((-d.y, d.x, 0.0)).normalized()
            c[k] = c[k] + lado * ondula.uniform(-0.45, 0.45) + Vector((0, 0, ondula.uniform(-0.22, 0.22)))
        c[-1] = Vector((c[-1].x * 0.94, c[-1].y * 0.94, c[-1].z - 0.15))
        if f is not None:
            top, _rs, _a = fuste(f, 1.0)
            c = [top] + c
        pts, rr = barro.branch(c, r0 * 1.12, r1 * 1.2, sides=24, steps=8, flutes=.085)
        brazos.append((pts, rr))
        # Horquilla a media longitud: una rama que se abre 35–45° y sube hacia el segundo piso de la copa.
        i0 = int(len(pts) * ondula.uniform(0.45, 0.58))
        a = pts[i0]
        tg = (pts[min(i0 + 2, len(pts) - 1)] - pts[max(i0 - 2, 0)])
        hz = Vector((tg.x, tg.y, 0.0)).normalized()
        g = math.radians(ondula.uniform(35, 45)) * (1 if nb % 2 else -1)
        d = Vector((hz.x * math.cos(g) - hz.y * math.sin(g), hz.x * math.sin(g) + hz.y * math.cos(g), 0.0))
        largo = (pts[-1] - a).length * 0.8
        fin = a + d * largo + Vector((0, 0, ondula.uniform(0.5, 1.1)))
        medio = a + d * largo * 0.45 + Vector((-d.y, d.x, 0.0)) * ondula.uniform(-0.4, 0.4) + Vector((0, 0, 0.15))
        hp, hr = barro.branch([a, medio, fin], rr[i0] * 0.72, .09, sides=16, steps=8, flutes=.07)
        horquillas.append((hp, hr))
        # Dos fibras por brazo, a ±60° por arriba.
        for desf in (-1.0, 1.0):
            fib, fr = [], []
            for k in range(2, len(pts) - 3):
                tng = (pts[k + 1] - pts[k - 1]).normalized()
                lado = tng.cross(Vector((0, 0, 1)))
                lado = lado.normalized() if lado.length > 1e-3 else Vector((1, 0, 0))
                arriba = lado.cross(tng).normalized()
                fib.append(pts[k] + (arriba * 0.6 + lado * 0.8 * desf).normalized() * rr[k] * 0.92)
                fr.append(max(0.035, rr[k] * 0.16))
            barro.tube(fib, fr, sides=8, flutes=0)
    gpts, grr = barro.branch(GUIA[0], GUIA[1], GUIA[2], sides=24, steps=8, flutes=.085)
    brazos.append((gpts, grr))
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
        sp, sr = barro.branch([a, medio, fin], rr[i0] * 0.62, .09, sides=14, steps=8, flutes=.06)
        brazos.append((sp, sr))
    # Raíces del frente y de los lados.
    puntas = []
    for k, (nombre, ctrl, ancho) in enumerate(RAICES):
        pts, widths, frames = root_loft(barro, ctrl, ancho, k + 3)
        choques(nombre, pts, widths)
        if ctrl[-1][2] < 0.0:
            # Punta en el suelo: donde el eje cruza la cota 0.
            for q0, q1, w0, w1 in zip(pts, pts[1:], widths, widths[1:]):
                if q0.z >= 0.0 > q1.z:
                    s = q0.z / (q0.z - q1.z)
                    q = q0.lerp(q1, s)
                    puntas.append((nombre, q, 2 * (w0 + (w1 - w0) * s)))
                    break
    # Nudos del usuario: bultos ovales en la corteza (los labios van después, encima).
    for (x, y, z, s) in [(-1.35, -1.75, 2.75, .26), (1.95, -1.55, 3.3, .2), (-0.9, -2.15, 0.9, .18),
                         (0.7, 1.95, 2.3, .24), (-1.7, 1.4, 1.6, .2), (2.0, 1.0, 1.2, .18)]:
        barro.tube(spline([(x, y, z - s * 1.2), (x, y, z), (x, y, z + s * 1.2)], 4),
                   [s * .3, s * .75, s * .75, s * .75, s * .3, s * .3, s * .3, s * .3, s * .3][:9], sides=10)
    # Vaciado basal: el hueco del Conservador entre las dos jambas.
    c, r = HUECO
    cortador = elipsoide_cerrado(tuple(c), r, ondula=1.0)
    verts, caras = remallar(barro, voxel=0.05, triangulos=26500, suavizado=2, suelo=-0.25, cortador=cortador)
    return verts, caras, brazos, puntas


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


# ---------------------------------------------------------------- la copa


def disposicion_copa():
    """Matas de la copa: cuatro anillos y la cima, más matas cálidas por dentro. Parasol de 19,2 × 13 m centrado en
    x = −0,2: el borde de los lados cuelga a 2,9–3,4 m; el centro del frente se abre (sin matas bajas) para que desde
    la cámara de la pintura se vean la cruz y la luz; por encima del Conservador nada baja de 4,3 m."""
    rng = random.Random(1532026)
    X0 = -0.2
    matas = []
    frente = -math.pi / 2

    def add(x, y, h, tam, tono, n, m, giro=None, nombre=""):
        if giro is None:
            giro = -math.atan2(y, x - X0) - math.pi / 2
        matas.append(dict(c=P(x, y, h), r=tam, tono=tono, n=n, m=m, giro=giro, nombre=nombre))

    anillos = [
        # (cuántas, semieje x, semieje z, altura(θ), (rx, alto, rz), tono, racimos, debajo, hueco del frente (rad))
        (22, 8.55, 5.55, lambda t: 3.55 + 0.35 * max(0.0, math.sin(t)) + 1.6 * math.exp(-((t - frente) / 0.6) ** 2),
         (1.5, 0.5, 1.1), 0.75, 16, 3, 0.42),
        (18, 6.9, 4.55, lambda t: 5.05 + 0.18 * math.sin(3 * t) + 0.9 * math.exp(-((t - frente) / 0.55) ** 2),
         (1.48, 0.5, 1.1), 0.6, 16, 3, 0.5),
        (13, 4.9, 3.25, lambda t: 6.75 + 0.2 * math.sin(2 * t + 1.0), (1.48, 0.5, 1.1), 0.32, 16, 2, 0.0),
        (7, 2.55, 1.7, lambda t: 8.2 + 0.1 * math.sin(3 * t), (1.45, 0.48, 1.1), 0.1, 16, 1, 0.0),
    ]
    for k, (n, ax, az, h, tam, tono, nr, nd, hueco) in enumerate(anillos):
        for j in range(n):
            t = 2 * math.pi * (j + 0.5 * (k % 2)) / n + rng.uniform(-0.06, 0.06)
            dt = (t - frente + math.pi) % (2 * math.pi) - math.pi
            if abs(dt) < hueco:
                continue
            x = X0 + ax * math.cos(t) + rng.uniform(-0.3, 0.3)
            y = az * math.sin(t) + rng.uniform(-0.25, 0.25)
            s = rng.uniform(0.9, 1.1)
            add(x, y, h(t) + rng.uniform(-0.15, 0.15), (tam[0] * s, tam[1], tam[2] * s), tono, nr, nd,
                nombre=f"anillo {k}")
    add(X0 - 0.5, 0.25, 9.1, (1.5, 0.48, 1.2), 0.05, 16, 1, giro=0.4, nombre="cima")
    add(X0 + 0.7, -0.35, 9.0, (1.45, 0.48, 1.15), 0.05, 15, 1, giro=-0.5, nombre="cima")
    # Matas cálidas de dentro, junto a la luz (no en el frente: taparían la cruz).
    for j in range(7):
        t = 2 * math.pi * j / 7 + 0.4
        dt = (t - frente + math.pi) % (2 * math.pi) - math.pi
        if abs(dt) < 0.75:
            continue
        add(X0 + 4.0 * math.cos(t), 2.6 * math.sin(t), 4.55 + rng.uniform(-0.2, 0.2), (1.25, 0.44, 0.95), 0.95, 10, 3,
            nombre="dentro")
    # Por encima del Conservador (3,5 m y astas a 3,8–4,0) nada baja de 4,45: se suben las matas que le caen encima.
    (cx, cy), _alto = CONSERVADOR
    for m in matas:
        c, (rx, ry, rz) = m["c"], m["r"]
        if abs(c.x - cx) < 1.6 + rx and abs(c.y - cy) < 0.8 + rz * 0.8:
            bajo = c.z - ry * 1.45
            if bajo < 4.45:
                m["c"] = P(c.x, c.y, c.z + 4.45 - bajo)
    return matas


def parte_de(x):
    return "O" if x < -3.2 else ("E" if x > 3.2 else "C")


def punto_de_rama(brazos, c, techo=None):
    """Punto de brazo más cercano a `c` (para colgar la ramilla de una mata)."""
    mejor, dmin = None, 1e9
    for pts, rr in brazos:
        for q, r in zip(pts[::2], rr[::2]):
            if techo is not None and q.z > techo:
                continue
            d = (q - c).length
            if d < dmin:
                mejor, dmin = (q, r), d
    return mejor


def construye_copa(partes, brazos):
    matas = disposicion_copa()
    cuenta = {"O": 0, "C": 0, "E": 0}
    cajas = {}
    for k, m in enumerate(matas):
        c = m["c"]
        parte = parte_de(c.x)
        p = partes[parte]
        cuenta[parte] += 1
        # Ramilla desde el brazo más cercano hasta el vientre de la mata: es la que asoma entre racimos.
        q, r = punto_de_rama(brazos, c)
        vientre = c - Vector((0, 0, m["r"][1] * 0.35))
        if (q - vientre).length > 0.7:
            medio = q.lerp(vientre, 0.5) + Vector((0, 0, 0.25))
            r0 = max(0.05, min(0.16, r * 0.55))
            tubo(p, [a_unity(q), a_unity(medio), a_unity(vientre)], [r0, r0 * 0.7, 0.04], "CortezaBlanca",
                 pasos=2, segmentos=5)
        # Núcleo hundido bajo los racimos: cálido en las matas de dentro y de abajo; lila (la sombra de la flor) en las
        # de arriba, para que entre racimos se vea más flor y no cielo.
        fuera = (c - P(-0.2, 0.0, 4.4))
        fuera = Vector((fuera.x, fuera.y, fuera.z * 0.8)).normalized()
        mata(p, a_unity(c), m["r"], semilla=100 + k, racimos=m["n"] - (2 if parte == "C" else 0), debajo=m["m"],
             tam=(0.72, 1.04), nucleo="bajo", nucleo_mat="FlorCalida" if m["tono"] >= 0.35 else "FlorLila",
             tono=m["tono"], giro_mata=m["giro"], teja=0.7, fuera=a_unity(fuera), peso_fuera=0.9)
        lo = c - Vector((m["r"][0], m["r"][0], m["r"][1] * 1.4))
        hi = c + Vector((m["r"][0], m["r"][0], m["r"][1] * 1.25))
        caja = cajas.setdefault(parte, [lo.copy(), hi.copy()])
        for i in range(3):
            caja[0][i] = min(caja[0][i], lo[i])
            caja[1][i] = max(caja[1][i], hi[i])
    print(f"[arbol] matas de la copa: {len(matas)} (O {cuenta['O']}, C {cuenta['C']}, E {cuenta['E']})")
    return matas


# ---------------------------------------------------------------- luz, grieta, enredadera

LUCES = [  # centro P y semiejes (x, z, alto): bolsas de luz entre los brazos, bajo las matas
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
    for k, (c, (rx, rz, rh)) in enumerate(LUCES):
        elipsoide(p, a_unity(c), (rx, rh, rz), "ArbolLuz", semilla=k, relieve=0.22, subdiv=3 if k < 3 else 2,
                  frecuencia=1.6)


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


def nudos(p, bvh):
    """Los nudos y cicatrices del usuario: aro de corteza y labio interior sobre la superficie efectiva."""
    m = Malla()
    for (x, y, z, s) in [(-1.35, -1.75, 2.75, .26), (1.95, -1.55, 3.3, .2), (-0.9, -2.15, 0.9, .18),
                         (0.7, 1.95, 2.3, .24), (-1.7, 1.4, 1.6, .2), (2.0, 1.0, 1.2, .18)]:
        hit, normal, _i, _d = bvh.find_nearest(Vector((x, y, z)))
        if hit is None:
            continue
        up = Vector((0, 0, 1))
        right = normal.cross(up).normalized()
        up = right.cross(normal).normalized()
        oval = []
        for k in range(24):
            a = k * 2 * math.pi / 24
            var = 1 + .10 * math.sin(3 * a + .4) + .045 * math.sin(7 * a)
            q, _ = en_corteza(bvh, hit + right * math.cos(a) * s * var + up * math.sin(a) * s * 1.55 * var, 0.0)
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

    tv, tc, brazos, puntas = construye_tronco()
    a_pieza(tronco, tv, tc, "CortezaBlanca")
    bvh = bvh_de(tv, tc)
    fv, fc, puntas_fondo, _caminos = construye_raices_fondo()
    a_pieza(fondo, fv, fc, "CortezaBlanca")
    bvh_fondo = bvh_de(fv, fc)

    bi, bd = construye_grieta(grieta, bvh, bvh_fondo)
    labios(tronco, bvh, bi, bd)
    nudos(tronco, bvh)
    construye_enredadera(enredadera, bvh)
    construye_luz(luz)
    matas = construye_copa(copa, brazos)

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
    print(f"[arbol] total LOD0: {total} triángulos (tope 77 000)")
    vista = argv[2] if len(argv) > 2 and argv[2] not in ("", "-") else None
    export(argv[0], argv[1], vista,
           only=[n for n in argv[3].split(",") if n] if len(argv) > 3 and argv[3] not in ("", "-") else None,
           collection_name="CorazonArbol", view=argv[4] if len(argv) > 4 else "sur", background=(0.035, 0.065, 0.11))
    carpeta = os.environ.get("ARBOL_VISTAS")
    if carpeta:
        vistas_usuario(carpeta, bpy.data.collections["CorazonArbol"])


principal()
