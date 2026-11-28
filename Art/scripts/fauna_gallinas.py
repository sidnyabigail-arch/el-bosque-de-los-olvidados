"""Gallinas de Valdara (El bosque de los olvidados): vida de fondo, sin esqueleto → Gallinas.fbx.

    ~/blender/blender --background --factory-startup --python Art/scripts/fauna_gallinas.py -- \
        Art/Fauna/gallinas/gallinas_v1.blend Art/Fauna/gallinas/fbx/Gallinas.fbx

Con GALLINAS_VISTAS=<carpeta> saca además las vistas: las tres variantes (tres cuartos, lado, frente, espalda y la
cámara del juego), las poses que anima el código y la comparación a escala con el gato y Pip.

Coordenadas de Unity (x este, y arriba, z norte, metros) y frente del animal hacia +z, como la fauna del sendero
(Art/scripts/sendero_fauna.py, del que se copian las ayudas de anillos: importarlo ejecutaría aquel kit entero).

Piezas rígidas, cada una con el origen en su articulación para girarla por código (Scripts/Mission/Gallina.cs):
- Gallina_<Variante>_Cuerpo: tronco y cola; origen en la cadera.
- Gallina_<Variante>_Cabeza: cabeza, cuello, cresta, barbilla, pico y ojos; origen en la base del cuello.
- Gallina_<Variante>_Parpados: párpados cerrados, que el código enciende de noche; mismo origen que la cabeza.
- Gallina_<Variante>_Ala_I / _Ala_D: alas plegadas; origen en el hombro.
- Gallina_Pata_I / Gallina_Pata_D: comunes a las tres variantes; origen en la cadera de cada pata.
Variantes: Blanca, Parda y Pinta. Dónde va cada articulación: PIVOTES (el constructor de Unity usa las mismas cifras).
"""

import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Matrix  # noqa: E402

from kit_formas import *  # noqa: E402,F401,F403
from mathutils.bvhtree import BVHTree  # noqa: E402


def srgb(r, g, b):
    """Color sRGB 0–255 → lineal, que es como van los de MATERIALS."""
    return tuple(round((c / 255.0) ** 2.2, 4) for c in (r, g, b))


COLORES = {
    "GallinaBlanca": (240, 234, 218),
    "GallinaBlancaSombra": (212, 200, 178),
    "GallinaParda": (176, 112, 62),
    "GallinaPardaOscura": (120, 74, 44),
    "GallinaPardaClara": (208, 152, 94),
    "GallinaPinta": (84, 80, 86),
    "GallinaPintaOscura": (54, 52, 60),
    "GallinaMota": (230, 224, 210),
    "GallinaCresta": (212, 54, 46),
    "GallinaBarbilla": (188, 42, 40),
    "GallinaPico": (240, 172, 60),
    "GallinaPata": (232, 160, 58),
    "GallinaOjo": (20, 16, 18),
    "GallinaBrillo": (252, 250, 244),
}
MATERIALS.update({k: srgb(*v) for k, v in COLORES.items()})

# Articulaciones, en metros desde el suelo bajo la gallina (cuello y hombros, en reposo). Las mismas en el constructor.
PIVOTES = {
    "cuerpo": (0.0, 0.085, 0.0),
    "cuello": (0.0, 0.225, 0.070),
    "hombro": (0.100, 0.205, 0.040),
    "cadera": (0.052, 0.085, 0.0),
}
TOPE = 1500
X = Vector((1.0, 0.0, 0.0))

VARIANTES = {
    "Blanca": {"pluma": "GallinaBlanca", "oscura": "GallinaBlancaSombra", "pecho": "GallinaBlanca", "mota": None},
    "Parda": {"pluma": "GallinaParda", "oscura": "GallinaPardaOscura", "pecho": "GallinaPardaClara", "mota": None},
    "Pinta": {"pluma": "GallinaPinta", "oscura": "GallinaPintaOscura", "pecho": "GallinaPinta", "mota": "GallinaMota"},
}


# ================================================================ La piel: superficies por anillos (de sendero_fauna)


def _newell(pts):
    n = Vector()
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


def piel(p, anillos, color, ini="tapa", fin="tapa", liso=True):
    """Superficie cerrada por anillos de la misma longitud, con un material por cara: `color(i, k, centro, normal)`.
    Cada extremo se cierra con "tapa", con un punto (abanico) o queda "abierto"."""
    n = len(anillos[0])
    A = [[Vector(q) for q in a] for a in anillos]
    medios = [sum(a, Vector()) / n for a in A]
    pts = [q for a in A for q in a]
    caras = []
    for i in range(len(A) - 1):
        ref = (medios[i] + medios[i + 1]) / 2
        for k in range(n):
            j = (k + 1) % n
            caras.append(([i * n + k, i * n + j, (i + 1) * n + j, (i + 1) * n + k], ref, i, k))
    for extremo, ia, ic, vecino in ((ini, 0, -1, 1), (fin, len(A) - 1, len(A) - 1, len(A) - 2)):
        if extremo == "abierto":
            continue
        if extremo == "tapa":
            dentro = medios[vecino] if len(A) > 1 else medios[ia]
            caras.append(([ia * n + k for k in range(n)], dentro, ic, -1))
            continue
        pts.append(Vector(extremo))
        punta = len(pts) - 1
        for k in range(n):
            caras.append(([ia * n + k, ia * n + (k + 1) % n, punta], medios[ia], ic, k))
    vs = [p.bm.verts.new(U(*p.T(tuple(q)))) for q in pts]
    for (idx, ref, i, k) in caras:
        cu = [pts[m] for m in idx]
        centro = sum(cu, Vector()) / len(cu)
        nu = _newell(cu)
        hacia = centro - ref
        if nu.dot(hacia) < 0.0:
            nu = -nu
        mat = color(i, k, centro, nu.normalized() if nu.length > 1e-12 else nu)
        cb = [vs[m].co for m in idx]
        hb = sum(cb, Vector()) / len(cb) - U(*p.T(tuple(ref)))
        orden = idx if _newell(cb).dot(hb) >= 0.0 else list(reversed(idx))
        try:
            f = p.bm.faces.new([vs[m] for m in orden])
        except ValueError:
            continue
        f.material_index = p.slot(mat)
        f.smooth = liso


def uno(mat):
    return lambda i, k, c, n: mat


def marco(t, arriba=None):
    """Ejes (lado, arriba) de un anillo perpendicular a `t`; el arriba nunca mira al suelo."""
    t = Vector(t).normalized()
    if arriba is not None:
        l = Vector(arriba).cross(t).normalized()
    else:
        l = (X - t * X.dot(t)).normalized()
    a = t.cross(l).normalized()
    if a.y < -1e-6:
        a = -a
    return l, a


def elipse(c, t, rx, up, dn, segs, fase=0.0):
    l, a = marco(t)
    c = Vector(c)
    out = []
    for k in range(segs):
        ang = math.radians(fase + 360.0 * k / segs)
        s, co = math.sin(ang), math.cos(ang)
        out.append(c + l * (rx * co) + a * ((up if s >= 0 else dn) * s))
    return out


def tangentes(cs):
    cs = [Vector(c) for c in cs]
    return [(cs[min(i + 1, len(cs) - 1)] - cs[max(i - 1, 0)]).normalized() for i in range(len(cs))]


def tronco(p, secciones, segs, color, ini, fin, fase=0.0):
    """Cuerpo por secciones [(centro, rx, arriba, abajo)]: anillos perpendiculares al eje que pasa por los centros."""
    ts = tangentes([s[0] for s in secciones])
    anillos = [elipse(c, t, rx, up, dn, segs, fase) for (c, rx, up, dn), t in zip(secciones, ts)]
    piel(p, anillos, color, ini=ini, fin=fin)


def bola(p, c, rx, ry, rz, color, segs=8, pisos=5):
    """Elipsoide por anillos a lo largo de z."""
    c = Vector(c)
    anillos = []
    for j in range(1, pisos):
        phi = math.pi * j / pisos
        zz, rr = -math.cos(phi), math.sin(phi)
        anillos.append([c + Vector((rx * rr * math.cos(2 * math.pi * k / segs), ry * rr * math.sin(2 * math.pi * k / segs), rz * zz))
                        for k in range(segs)])
    piel(p, anillos, color, ini=tuple(c - Vector((0.0, 0.0, rz))), fin=tuple(c + Vector((0.0, 0.0, rz))))


def cuenta(p, centro, r, hacia, mat, lados=8, plano=0.7):
    """Cuenta abombada que asoma hacia `hacia`: ojos, brillos y párpados."""
    d = Vector(hacia).normalized()
    c = Vector(centro)
    l, a = marco(d, arriba=(0.0, 1.0, 0.0) if abs(d.y) < 0.9 else (0.0, 0.0, 1.0))
    anillo = [c + (l * math.cos(2 * math.pi * k / lados) + a * math.sin(2 * math.pi * k / lados)) * r for k in range(lados)]
    piel(p, [anillo], uno(mat), ini=tuple(c - d * (r * 0.5)), fin=tuple(c + d * (r * plano)))


def palo(p, puntos, radios, mat, lados=6, ini="abierto", fin="tapa", arriba=(0.0, 1.0, 0.0)):
    """Tubo por puntos, con un radio por punto; `fin` puede ser una punta. El mismo `arriba` para todos los anillos,
    que no debe ser paralelo al tubo: así no se retuerce."""
    ts = tangentes(puntos)
    anillos = []
    for c, t, r in zip(puntos, ts, radios):
        l = Vector(arriba).cross(t).normalized()
        a = t.cross(l).normalized()
        anillos.append([Vector(c) + (l * math.cos(2 * math.pi * k / lados) + a * math.sin(2 * math.pi * k / lados)) * r for k in range(lados)])
    piel(p, anillos, uno(mat), ini=ini, fin=fin)


def cono(p, base, hacia, rx, ry, largo, mat, lados=6):
    """Cono de base elíptica (pico)."""
    d = Vector(hacia).normalized()
    b = Vector(base)
    l, a = marco(d)
    anillo = [b + l * (rx * math.cos(2 * math.pi * k / lados)) + a * (ry * math.sin(2 * math.pi * k / lados)) for k in range(lados)]
    piel(p, [anillo], uno(mat), ini="tapa", fin=tuple(b + d * largo), liso=False)


def azar(i, semilla=0.0):
    x = math.sin(i * 127.1 + semilla * 311.7 + 0.5) * 43758.5453
    return x - math.floor(x)


def motas(p, pivote, centro, cuantas, r, mat, semilla, vale, muestras=48):
    """Manchitas claras sobre lo ya modelado en la pieza: direcciones repartidas por igual (espiral de Fibonacci)
    desde `centro`, un rayo hacia dentro para dar con la superficie y una cuenta plana apoyada en ella. `vale(d)`
    descarta direcciones (bajo el ala, la cara). Colorear caras enteras salía a cuadros."""
    p.bm.normal_update()              # el árbol devuelve las normales guardadas en las caras
    arbol = BVHTree.FromBMesh(p.bm)
    centro = Vector(centro)
    hechas = 0
    for i in range(muestras):
        if hechas >= cuantas:
            break
        y = 1.0 - 2.0 * (i + 0.5) / muestras
        rr = math.sqrt(max(0.0, 1.0 - y * y))
        a = i * 2.399963 + semilla
        d = Vector((rr * math.cos(a), y, rr * math.sin(a)))
        if not vale(d):
            continue
        origen = centro + d * 0.6
        hit, normal, _, _ = arbol.ray_cast(U(*p.T(tuple(origen))), U(*(-d)).normalized(), 1.2)
        if hit is None:
            continue
        q = de_blender(hit) + Vector(pivote)
        n = de_blender(normal).normalized()
        if n.dot(d) < 0.35:
            continue
        cuenta(p, q + n * 0.0014, r * (0.82 + 0.4 * azar(i, semilla)), n, mat, lados=5, plano=0.3)
        hechas += 1


# ================================================================ Piezas


def en_pivote(nombre, pivote):
    """Pieza cuyo origen es `pivote`: se modela en coordenadas de la gallina entera."""
    p = piece(nombre)
    p.push(-pivote[0], -pivote[1], -pivote[2])
    return p


CABEZA = Vector((0.0, 0.292, 0.098))
R_CABEZA = 0.080


SEGS_CUERPO = 14
SECCIONES_CUERPO = [((0.0, 0.176, -0.128), 0.034, 0.032, 0.034), ((0.0, 0.170, -0.106), 0.070, 0.064, 0.070),
                    ((0.0, 0.164, -0.070), 0.098, 0.088, 0.094), ((0.0, 0.160, -0.025), 0.113, 0.099, 0.102),
                    ((0.0, 0.160, 0.025), 0.115, 0.100, 0.103), ((0.0, 0.164, 0.068), 0.104, 0.092, 0.098),
                    ((0.0, 0.170, 0.104), 0.078, 0.070, 0.078), ((0.0, 0.176, 0.128), 0.040, 0.038, 0.042)]


def cuerpo(nombre, v):
    p = en_pivote(f"Gallina_{nombre}_Cuerpo", PIVOTES["cuerpo"])
    fase = 180.0 / SEGS_CUERPO
    tronco(p, SECCIONES_CUERPO, SEGS_CUERPO, uno(v["pluma"]), ini=(0.0, 0.180, -0.146), fin=(0.0, 0.178, 0.144), fase=fase)
    if v["pecho"] != v["pluma"]:
        # Peto: un volumen que asoma del cuerpo por delante y por abajo, así su borde sale curvo y limpio (colorear
        # caras del anillo lo dejaba en escalones).
        bola(p, (0.0, 0.149, 0.040), 0.098, 0.0935, 0.113, uno(v["pecho"]), segs=12, pisos=6)
    if v["mota"]:
        # Sin motas bajo las alas, que las taparían, ni en el vientre, que no se ve.
        motas(p, PIVOTES["cuerpo"], (0.0, 0.165, 0.0), 12, 0.0145, v["mota"], 1.0,
              lambda d: d.y > -0.45 and not (abs(d.x) > 0.62 and -0.72 < d.z < 0.55))
    # Cola corta en abanico: tres plumas anchas que suben hacia atrás.
    for (abre, sube, largo) in ((-0.42, 0.74, 0.118), (0.0, 0.86, 0.136), (0.42, 0.74, 0.118)):
        raiz = Vector((abre * 0.035, 0.205, -0.104))
        d = Vector((abre * 0.46, sube, -0.62)).normalized()
        secciones = [(raiz, 0.018, 0.012, 0.012), (raiz + d * (largo * 0.42), 0.033, 0.012, 0.012),
                     (raiz + d * (largo * 0.82), 0.029, 0.009, 0.009)]
        tronco(p, secciones, 6, uno(v["oscura"]), ini="tapa", fin=tuple(raiz + d * largo), fase=30.0)
    p.pop()
    return p


def cabeza(nombre, v):
    p = en_pivote(f"Gallina_{nombre}_Cabeza", PIVOTES["cuello"])
    color = uno(v["pluma"])
    # Cuello: fino y metido en el cuerpo, para que no se abra hueco al girar la cabeza ni haga de collar.
    tronco(p, [((0.0, 0.196, 0.066), 0.046, 0.046, 0.046), ((0.0, 0.232, 0.078), 0.048, 0.048, 0.048),
               ((0.0, 0.262, 0.090), 0.048, 0.048, 0.048)], 8, color, ini="abierto", fin="abierto", fase=22.5)
    bola(p, CABEZA, R_CABEZA, R_CABEZA * 0.98, R_CABEZA, color, segs=14, pisos=8)
    if v["mota"]:
        motas(p, PIVOTES["cuello"], CABEZA, 4, 0.0105, v["mota"], 3.0, lambda d: d.z < 0.28 and d.y > -0.15 and abs(d.x) > 0.25)
    # Cresta: tres bultos sobre la línea media, el del centro más alto.
    for (dz, dy, ry, rz) in ((-0.034, 0.066, 0.026, 0.024), (0.0, 0.082, 0.036, 0.027), (0.034, 0.070, 0.028, 0.024)):
        bola(p, CABEZA + Vector((0.0, dy, dz)), 0.0125, ry, rz, uno("GallinaCresta"), segs=6, pisos=4)
    # Pico: mitad de arriba y de abajo, algo inclinado hacia el suelo.
    frente = CABEZA + Vector((0.0, -0.010, R_CABEZA * 0.90))
    cono(p, frente + Vector((0.0, 0.006, 0.0)), (0.0, -0.16, 1.0), 0.024, 0.016, 0.046, "GallinaPico")
    cono(p, frente + Vector((0.0, -0.010, -0.002)), (0.0, -0.42, 1.0), 0.016, 0.009, 0.028, "GallinaPico")
    # Barbilla: dos gotas juntas bajo el pico.
    for lado in (-1.0, 1.0):
        bola(p, CABEZA + Vector((lado * 0.0078, -0.058, 0.066)), 0.0092, 0.021, 0.0125, uno("GallinaBarbilla"), segs=6, pisos=4)
    # Ojos grandes, de cuenta negra con un brillo: el aire de los personajes.
    for lado in (-1.0, 1.0):
        d = Vector((lado * 0.74, 0.20, 0.64)).normalized()
        c = CABEZA + d * (R_CABEZA * 0.92)
        cuenta(p, c, 0.0195, d, "GallinaOjo", lados=8, plano=0.62)
        cuenta(p, c + d * 0.0105 + Vector((lado * -0.003, 0.0075, 0.004)), 0.0058, d, "GallinaBrillo", lados=5, plano=0.6)
    p.pop()
    return p


def parpados(nombre, v):
    """Párpados cerrados: cubren los ojos con el color de la cabeza."""
    p = en_pivote(f"Gallina_{nombre}_Parpados", PIVOTES["cuello"])
    for lado in (-1.0, 1.0):
        d = Vector((lado * 0.74, 0.20, 0.64)).normalized()
        c = CABEZA + d * (R_CABEZA * 0.96)
        # Del color de la cabeza y más abombados que el ojo: si no, el brillo asoma y parece que sigue despierta.
        cuenta(p, c, 0.0235, d, v["pluma"], lados=8, plano=1.0)
    p.pop()
    return p


def ala(nombre, v, lado):
    sufijo = "D" if lado > 0 else "I"
    hombro = (PIVOTES["hombro"][0] * lado, PIVOTES["hombro"][1], PIVOTES["hombro"][2])
    p = en_pivote(f"Gallina_{nombre}_Ala_{sufijo}", hombro)
    secs = [((lado * 0.104, 0.186, 0.066), 0.012, 0.022, 0.024), ((lado * 0.116, 0.176, 0.034), 0.018, 0.042, 0.046),
            ((lado * 0.120, 0.170, -0.012), 0.019, 0.047, 0.050), ((lado * 0.112, 0.174, -0.058), 0.016, 0.040, 0.040),
            ((lado * 0.096, 0.186, -0.098), 0.011, 0.024, 0.022)]

    def col(i, k, c, n):
        return v["oscura"] if i >= 3 and not v["mota"] else v["pluma"]

    tronco(p, secs, 8, col, ini=(lado * 0.095, 0.192, 0.082), fin=(lado * 0.084, 0.198, -0.126), fase=22.5)
    if v["mota"]:
        motas(p, hombro, (lado * 0.095, 0.172, -0.015), 3, 0.0115, v["mota"], 4.0 + lado,
              lambda d: d.x * lado > 0.74, muestras=90)
    p.pop()
    return p


def pata(lado):
    sufijo = "D" if lado > 0 else "I"
    cadera = (PIVOTES["cadera"][0] * lado, PIVOTES["cadera"][1], PIVOTES["cadera"][2])
    p = en_pivote(f"Gallina_Pata_{sufijo}", cadera)
    x = cadera[0]
    palo(p, [(x, 0.100, 0.0), (x + lado * 0.003, 0.052, -0.004), (x + lado * 0.004, 0.012, 0.006)], [0.016, 0.012, 0.011],
         "GallinaPata", lados=6, fin=(x + lado * 0.004, 0.004, 0.006), arriba=(0.0, 0.0, 1.0))
    base = Vector((x + lado * 0.004, 0.010, 0.006))
    for (rumbo, largo) in ((-34.0, 0.046), (0.0, 0.054), (34.0, 0.046), (180.0, 0.030)):
        a = math.radians(rumbo + lado * 6.0)
        d = Vector((math.sin(a), 0.0, math.cos(a)))
        punta = base + d * largo
        punta.y = 0.004
        medio = base + d * (largo * 0.5)
        medio.y = 0.009
        palo(p, [tuple(base), tuple(medio)], [0.0085, 0.0065], "GallinaPata", lados=4, fin=tuple(punta))
    p.pop()
    return p


# ================================================================ Construcción y exportación

for _n, _v in VARIANTES.items():
    cuerpo(_n, _v)
    cabeza(_n, _v)
    parpados(_n, _v)
    ala(_n, _v, -1.0)
    ala(_n, _v, 1.0)
pata(-1.0)
pata(1.0)

_tri_patas = sum(_p.triangles() for _p in pieces if _p.name.startswith("Gallina_Pata"))
for _n in VARIANTES:
    _t = sum(_p.triangles() for _p in pieces if _p.name.startswith(f"Gallina_{_n}_") and "Parpados" not in _p.name) + _tri_patas
    print(f"[tope] Gallina {_n}: {_t} triángulos (tope {TOPE}){'  ¡PASA DEL TOPE!' if _t > TOPE else ''}")

termina(collection_name="FaunaGallinas", view="sur", fondo=srgb(96, 112, 46))


# ================================================================ Vistas

# Unity → Blender. Las poses se escriben con los mismos ángulos de Euler que el código del juego.
_B = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
_BI = _B.inverted()
HIERBA = srgb(96, 112, 46)


def trs(pos, euler=(0.0, 0.0, 0.0)):
    """Matriz de Unity: posición y Quaternion.Euler(x, y, z) (orden z, x, y)."""
    x, y, z = (math.radians(a) for a in euler)
    return Matrix.Translation(pos) @ Matrix.Rotation(y, 4, "Y") @ Matrix.Rotation(x, 4, "X") @ Matrix.Rotation(z, 4, "Z")


POSES = {
    "reposo": {},
    "andar": {"pata_i": (-26.0, 0.0, 0.0), "pata_d": (24.0, 0.0, 0.0), "cuerpo": (5.0, 0.0, 2.0), "cabeza": (-7.0, 0.0, 0.0), "alto": 0.006},
    "picoteo": {"cuerpo": (36.0, 0.0, 0.0), "cabeza": (62.0, 0.0, 0.0)},
    "ladeada": {"cabeza": (-4.0, 34.0, 20.0)},
    "trote": {"pata_i": (34.0, 0.0, 0.0), "pata_d": (-36.0, 0.0, 0.0), "cuerpo": (12.0, 0.0, -3.0), "cabeza": (-16.0, 0.0, 0.0),
              "ala": 34.0, "alto": 0.016},
    "dormida": {"cuerpo": (5.0, 0.0, 0.0), "cabeza": (30.0, 20.0, 9.0), "alto": -0.058, "pata_i": (-70.0, 0.0, 0.0),
                "pata_d": (-70.0, 0.0, 0.0), "parpados": True},
}


def monta(objetos, variante, pos, rumbo=0.0, pose="reposo"):
    """Una gallina montada en `pos` con la pose dada. Devuelve sus objetos."""
    q = POSES[pose]
    raiz = trs(pos, (0.0, rumbo, 0.0))
    cu = raiz @ trs(Vector(PIVOTES["cuerpo"]) + Vector((0.0, q.get("alto", 0.0), 0.0)), q.get("cuerpo", (0.0, 0.0, 0.0)))
    relativo = lambda punto: Vector(punto) - Vector(PIVOTES["cuerpo"])
    ca = cu @ trs(relativo(PIVOTES["cuello"]), q.get("cabeza", (0.0, 0.0, 0.0)))
    abre = q.get("ala", 0.0)
    h = PIVOTES["hombro"]
    co = PIVOTES["cadera"]
    piezas = [
        (f"Gallina_{variante}_Cuerpo", cu), (f"Gallina_{variante}_Cabeza", ca),
        (f"Gallina_{variante}_Ala_D", cu @ trs(relativo(h), (0.0, 0.0, abre))),
        (f"Gallina_{variante}_Ala_I", cu @ trs(relativo((-h[0], h[1], h[2])), (0.0, 0.0, -abre))),
        ("Gallina_Pata_D", raiz @ trs(co, q.get("pata_d", (0.0, 0.0, 0.0)))),
        ("Gallina_Pata_I", raiz @ trs((-co[0], co[1], co[2]), q.get("pata_i", (0.0, 0.0, 0.0)))),
    ]
    if q.get("parpados"):
        piezas.append((f"Gallina_{variante}_Parpados", ca))
    hechos = []
    for nombre, m in piezas:
        o = objetos[nombre].copy()
        bpy.context.scene.collection.objects.link(o)
        o.parent = None
        o.matrix_world = _B @ m @ _BI
        o.hide_render = False
        hechos.append(o)
    return hechos


def foto(ruta, mostrar, azimut, elevacion, ancho=1400, alto=900, margen=1.16):
    """Render ortográfico encuadrado a `mostrar`. azimut: giro desde el sur hacia el oeste, como VIEWS de kit_base."""
    escena = bpy.context.scene
    cam = escena.camera
    for o in escena.objects:
        if o.type == "MESH" and o.name != "_suelo":
            o.hide_render = o not in mostrar
    az, el = math.radians(azimut), math.radians(elevacion)
    cam.rotation_euler = (math.radians(90) - el, 0, math.radians(180) - az)
    bpy.context.view_layer.update()
    giro = cam.matrix_world.to_3x3()
    derecha, arriba, atras = giro @ Vector((1, 0, 0)), giro @ Vector((0, 1, 0)), giro @ Vector((0, 0, 1))
    puntos = [o.matrix_world @ v.co for o in mostrar for v in o.data.vertices]
    centro = sum(puntos, Vector()) / len(puntos)
    us = [(q - centro).dot(derecha) for q in puntos]
    vs = [(q - centro).dot(arriba) for q in puntos]
    cam.location = centro + derecha * ((min(us) + max(us)) / 2) + arriba * ((min(vs) + max(vs)) / 2) + atras * 20
    escena.render.resolution_x, escena.render.resolution_y = ancho, alto
    cam.data.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * ancho / alto) * margen
    escena.render.filepath = ruta
    bpy.ops.render.render(write_still=True)
    print(f"[vista] {ruta}")


def importa_personaje(ruta, alto_esperado):
    """Importa un FBX de personaje solo para la vista y devuelve sus mallas, de pie en el origen."""
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=ruta)
    nuevos = [o for o in bpy.data.objects if o not in antes]
    bpy.context.view_layer.update()
    mallas = [o for o in nuevos if o.type == "MESH"]
    for m in {s for o in mallas for s in o.data.materials if s is not None}:
        if m.use_nodes:
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                m.diffuse_color = bsdf.inputs["Base Color"].default_value
    return nuevos, mallas


def vistas(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    escena = bpy.context.scene
    escena.render.engine = "BLENDER_WORKBENCH"
    escena.view_settings.view_transform = "Standard"
    sombreado = escena.display.shading
    sombreado.light = "STUDIO"
    try:
        sombreado.studio_light = "paint.sl"
    except TypeError:
        pass
    sombreado.color_type = "MATERIAL"
    sombreado.show_object_outline = True
    sombreado.show_cavity = True
    sombreado.cavity_type = "WORLD"
    sombreado.show_shadows = True
    sombreado.shadow_intensity = 0.35
    datos = bpy.data.cameras.new("VistaGallinas")
    datos.type = "ORTHO"
    datos.clip_start = 0.01
    datos.clip_end = 80
    cam = bpy.data.objects.new("VistaGallinas", datos)
    escena.collection.objects.link(cam)
    escena.camera = cam
    if escena.world is None:
        escena.world = bpy.data.worlds.new("Fondo")
    escena.world.color = HIERBA
    suelo_mat = bpy.data.materials.new("_suelo")
    suelo_mat.diffuse_color = (*HIERBA, 1.0)
    malla = bpy.data.meshes.new("_suelo")
    malla.from_pydata([(-20.0, -20.0, 0.0), (20.0, -20.0, 0.0), (20.0, 20.0, 0.0), (-20.0, 20.0, 0.0)], [], [(0, 1, 2, 3)])
    malla.materials.append(suelo_mat)
    suelo = bpy.data.objects.new("_suelo", malla)
    escena.collection.objects.link(suelo)
    originales = {o.name: o for o in bpy.data.collections["FaunaGallinas"].objects}
    for o in originales.values():
        o.hide_render = True

    # Las tres variantes en fila (miran a +z; la cámara del sur las ve de espaldas: azimut 180 = de frente).
    fila = []
    for i, n in enumerate(VARIANTES):
        fila += monta(originales, n, Vector(((i - 1) * 0.42, 0.0, 0.0)))
    foto(os.path.join(carpeta, "gallinas_tresc.png"), fila, 145, 16)
    foto(os.path.join(carpeta, "gallinas_lado.png"), [o for o in fila if abs((o.matrix_world.translation.x)) < 0.3], 90, 6)
    foto(os.path.join(carpeta, "gallinas_frente.png"), fila, 180, 8)
    foto(os.path.join(carpeta, "gallinas_espalda.png"), fila, 20, 18)
    # La cámara del juego: isométrica, desde arriba. Con los rumbos variados, como las verá el jugador.
    for o in fila:
        o.hide_render = True
    juego = []
    for i, (n, rumbo) in enumerate(zip(VARIANTES, (205.0, 120.0, 300.0))):
        juego += monta(originales, n, Vector(((i - 1) * 0.5, 0.0, (i % 2) * 0.25)), rumbo)
    foto(os.path.join(carpeta, "gallinas_juego.png"), juego, 45, 35)
    for o in juego:
        o.hide_render = True

    # Las poses que anima el código.
    filas = []
    for i, nombre in enumerate(POSES):
        filas += monta(originales, list(VARIANTES)[i % 3], Vector(((i - 2.5) * 0.46, 0.0, 0.0)), 0.0, nombre)
    foto(os.path.join(carpeta, "gallinas_poses_tresc.png"), filas, 140, 18, ancho=1800, alto=620)
    foto(os.path.join(carpeta, "gallinas_poses_lado.png"), filas, 90, 6, ancho=1800, alto=620)
    for o in filas:
        o.hide_render = True

    # A escala con el gato y Pip.
    raiz = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    junto = []
    for ruta, x in ((os.path.join(raiz, "ElBosque/Assets/_Project/Art/Models/Gato.fbx"), -0.15),
                    (os.path.join(raiz, "Art/Personajes/fbx/Pip.fbx"), 1.05)):
        nuevos, mallas = importa_personaje(ruta, 0.85)
        for o in nuevos:
            # Las animaciones del FBX fijan la posición de la raíz: sin ellas se puede mover.
            o.animation_data_clear()
            if o.parent is None:
                o.location.x += -x
        bpy.context.view_layer.update()
        puntos = [o.matrix_world @ v.co for o in mallas for v in o.data.vertices]
        print(f"[escala] {os.path.basename(ruta)}: alto {max(q.z for q in puntos) - min(q.z for q in puntos):.3f} m")
        junto += mallas
    for i, (n, rumbo, x, z) in enumerate((("Blanca", -24.0, 0.46, 0.34), ("Parda", 28.0, -0.82, 0.3), ("Pinta", 62.0, -1.12, -0.42))):
        junto += monta(originales, n, Vector((x, 0.0, z)), rumbo, "picoteo" if i == 2 else "reposo")
    foto(os.path.join(carpeta, "gallinas_con_gato.png"), junto, 180, 10, ancho=1600, alto=900)
    foto(os.path.join(carpeta, "gallinas_con_gato_iso.png"), junto, 145, 35, ancho=1600, alto=900)


if os.environ.get("GALLINAS_VISTAS"):
    vistas(os.environ["GALLINAS_VISTAS"])
