"""Kit «piedra» del Sendero de las piedras blancas (El bosque de los olvidados, C01) → Sendero_Piedra.fbx.

Catálogo: §3 de Art/Sendero/PLANO-SENDERO.md (tabla «Kit Sendero_Piedra.fbx»). Referencia: la pintura
Art/Regions/conceptos-v1/01-SenderoValadara.png y sus recortes de Art/Sendero/referencia/ (det-*.jpg).

    ~/blender/blender --background --factory-startup --python Art/scripts/sendero_piedra.py -- \
        Art/Sendero/sendero_piedra_v1.blend Art/Sendero/fbx/Sendero_Piedra.fbx \
        [Art/Sendero/vistas/<pieza>_<vista>.png "<Prefijo>" <vista>]

Con SENDERO_VISTAS=<carpeta> saca además, en la misma ejecución, las vistas previas de cada pieza
(<pieza>_sur.png, <pieza>_este.png y las de VISTAS_EXTRA) sobre un suelo de tierra o de hierba, con las caras
traseras descartadas (una normal del revés se ve como un hueco). SENDERO_VISTAS_SOLO="Mojon_Roto,Losas" las limita.

Piezas, todas con el origen en el suelo, en el centro de la base, y el frente hacia −z (coordenadas de Unity):
Losa_A…Losa_E, Muro_Bajo_A/B/C, Sillar_Suelto_A/B, Mojon_Roto, Banqueta, Roca_Mapa, Guijarro_A/B/C. Las
Roca_Musgo no están: se reutilizan las rocas de otra región.

Recortes de la pintura (píxeles de la pintura, para tools/region/cmp_pieza.sh):
    det-losas-sendero 260x240+660+560   det-muro-bajo 520x130+440+610   det-mojon 120x150+720+330
    det-claro-mojon 400x230+560+300     det-banqueta-mapa 160x110+500+270   det-sendero-tierra 260x230+440+330

Cómo está hecho:
- Losas y trozos del mojón son `placa`: un contorno cualquiera (cóncavo vale) extruido, con chaflán en la cara
  vista y las tapas trianguladas. Así las losas tienen de 5 a 7 lados con las esquinas comidas y el mojón se
  parte por grietas quebradas.
- Los muros van por hiladas de sillares a hueso (`muro`): cada uno con su largo, su alto, su vuelo y su giro; los
  de la coronación, más sueltos (desplazados, ladeados, realzados). Detrás de las juntas hay un alma oscura
  (JuntaSendero): por las rendijas se ve sombra, no el fondo.
- El verde son casquetes de musgo (MusgoSendero) y cortinas de hiedra que cuelgan (HiedraSendero/…Clara): láminas
  de una cara con normales «de bola»; en Unity, materiales de dos caras.

Diferencias con el catálogo del plano, a propósito (manda la pintura para el aspecto):
- Muros: sillares de 0,24–0,36 × 0,22 (no 0,45) y 0,34 de fondo (no 0,5). En la pintura los sillares son casi
  cuadrados y el muro tiene un solo sillar de grueso; con 0,45 × 0,5 salían losetas alargadas con la cara de
  arriba más grande que la de delante. Por eso pasan del tope: A ≈ 950, B ≈ 775, C ≈ 655 triángulos. Para volver
  al tope basta subir `largo` en `muro()` (a 0,32–0,48 queda en ~700 para A), a costa del parecido.
- Muro_Bajo_C: la esquina vuelve 0,6 m hacia atrás, así que su caja tiene 1 m de fondo.
- Banqueta: cuatro patas abiertas; la pintura enseña tres porque la cuarta queda detrás de la de delante.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kit_formas import *  # noqa: E402,F401,F403
from mathutils import Matrix  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402


def srgb(r, g, b):
    """Color de la pintura (sRGB 0–255) → lineal, que es lo que guarda MATERIALS."""
    return tuple(round((c / 255.0) ** 2.2, 4) for c in (r, g, b))


# Claves nuevas (color de vista previa sacado de la pintura; en Unity, ver el informe del kit):
MATERIALS.update({
    "LosaSendero": srgb(214, 198, 186),         # las piedras blancas del sendero y los guijarros claros
    "PiedraMuroSendero": srgb(150, 136, 128),   # sillares del muro, mojón de la base
    "PiedraMuroSenderoClara": srgb(184, 168, 154),
    "JuntaSendero": srgb(44, 40, 36),           # alma oscura que se ve por las juntas y las grietas
    "MusgoSendero": srgb(176, 164, 56),         # casquetes de musgo amarillento (dos caras en Unity)
    "HiedraSendero": srgb(112, 124, 38),        # hojas de la hiedra que cuelga del muro (dos caras)
    "HiedraSenderoClara": srgb(176, 172, 62),
    "PiedraMojon": srgb(160, 128, 108),         # la estela: piedra parda cálida
    "PenaSendero": srgb(128, 112, 120),         # la peña del mapa: gris violácea
    "Pergamino": srgb(224, 172, 120),           # mapa y rollo (el mapa, dos caras)
    "TintaMapa": srgb(118, 72, 46),             # trazos del mapa y espiral del rollo
    "CintaRoja": srgb(178, 66, 42),             # cinta del rollo (dos caras)
    "MaderaSendero": srgb(192, 122, 84),        # banqueta
    "RaizMojon": srgb(150, 96, 70),             # raíces finas del mojón
})

LOSA, PIEDRA, CLARA, JUNTA = "LosaSendero", "PiedraMuroSendero", "PiedraMuroSenderoClara", "JuntaSendero"
MUSGO, HIEDRA, HIEDRA_CLARA = "MusgoSendero", "HiedraSendero", "HiedraSenderoClara"
MOJON, PENA, PERGAMINO, TINTA, CINTA = "PiedraMojon", "PenaSendero", "Pergamino", "TintaMapa", "CintaRoja"
MADERA, RAIZ = "MaderaSendero", "RaizMojon"

ENCAJE = []     # datos de encaje que se imprimen al final


# ================================================================ Geometría en planta y cascos
#
# `casco`, `_aristas`, `_esquinas`, `antihorario`, `meter`, `cojin`, `fleco`, `_hoja`, `colgante`, `mata_hiedra` y
# `mancha` vienen de sumergida_piedra.py (que los tomó de jardin_arquitectura.py).


def area2(poli):
    return sum(poli[i][0] * poli[(i + 1) % len(poli)][1] - poli[(i + 1) % len(poli)][0] * poli[i][1] for i in range(len(poli)))


def antihorario(poli):
    return list(poli) if area2(poli) > 0 else list(reversed(poli))


def meter(poli, d):
    """Polígono antihorario metido `d` hacia dentro, con ingletes (negativo lo saca)."""
    n, out = len(poli), []
    for i in range(n):
        p0, p1, p2 = poli[i - 1], poli[i], poli[(i + 1) % n]
        l1 = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1.0
        l2 = math.hypot(p2[0] - p1[0], p2[1] - p1[1]) or 1.0
        n1 = (-(p1[1] - p0[1]) / l1, (p1[0] - p0[0]) / l1)
        n2 = (-(p2[1] - p1[1]) / l2, (p2[0] - p1[0]) / l2)
        k = max(1.0 + n1[0] * n2[0] + n1[1] * n2[1], 0.3)
        out.append((p1[0] + d * (n1[0] + n2[0]) / k, p1[1] + d * (n1[1] + n2[1]) / k))
    return out


def _dir(p, d):
    v = Vector(U(*p.T(d))) - Vector(U(*p.T((0.0, 0.0, 0.0))))
    return v.normalized() if v.length > 1e-12 else None


def casco(p, puntos, mat, sin=(), liso=False):
    """Pieza convexa a partir de sus puntos, con las normales comprobadas. `sin` son direcciones locales: las
    caras que miran hacia ellas no se crean (apoyos enterrados)."""
    verts = [p.bm.verts.new(U(*p.T(tuple(q)))) for q in puntos]
    res = bmesh.ops.convex_hull(p.bm, input=verts, use_existing_faces=False)
    sobra = list({g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)})
    if sobra:
        bmesh.ops.delete(p.bm, geom=sobra, context="VERTS")
    caras = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace) and g.is_valid]
    if not caras:
        return []
    centro = Vector()
    for f in caras:
        centro += f.calc_center_median()
    centro /= len(caras)
    for f in caras:
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - centro) < 0.0:
            f.normal_flip()
    dirs = [d for d in (_dir(p, s) for s in sin) if d is not None]
    if dirs:
        fuera = [f for f in caras if any(f.normal.dot(d) > 0.99 for d in dirs)]
        if fuera:
            caras = [f for f in caras if f not in fuera]
            bmesh.ops.delete(p.bm, geom=fuera, context="FACES")
    indice = p.slot(mat)
    for f in caras:
        f.material_index = indice
        f.smooth = liso
    return caras


def _aristas(spec, caras):
    todas = [a + b for i in range(3) for j in range(i + 1, 3) for a in caras[i] for b in caras[j]]
    out = set()
    for s in ((spec,) if isinstance(spec, str) else spec):
        if s == "todo":
            out.update(todas)
        elif s == "vertical":
            out.update(a + b for a in caras[0] for b in caras[2])
        elif len(s) == 1:
            out.update(e for e in todas if s in e)
        elif s in todas:
            out.add(s)
        elif s[::-1] in todas:
            out.add(s[::-1])
        else:
            raise ValueError(f"Arista desconocida: {s}")
    return out


def _esquinas(f, bisel):
    pts = []
    for sa in (-1, 1):
        for sb in (-1, 1):
            for sc in (-1, 1):
                e01, e12, e02 = bisel(0, sa, 1, sb), bisel(1, sb, 2, sc), bisel(0, sa, 2, sc)
                n = e01 + e12 + e02
                if n == 3:
                    ms = [(0, 1, 1), (1, 0, 1), (1, 1, 0)]
                elif n == 0:
                    ms = [(0, 0, 0)]
                elif n == 1:
                    ms = [(0, 1, 0), (1, 0, 0)] if e01 else ([(0, 0, 1), (0, 1, 0)] if e12 else [(0, 0, 1), (1, 0, 0)])
                else:
                    ms = [(1, 1, 0), (0, 0, 1)] if not e01 else ([(0, 1, 1), (1, 0, 0)] if not e12 else [(1, 0, 1), (0, 1, 0)])
                pts += [f((sa, sb, sc), m) for m in ms]
    return pts


# Caras de un sillar: Oeste, Este, aBajo, Arriba, Sur (la vista, −z), Norte.
_CAJA = (("O", "E"), ("B", "A"), ("S", "N"))
_DIR_CAJA = {"O": (-1, 0, 0), "E": (1, 0, 0), "B": (0, -1, 0), "A": (0, 1, 0), "S": (0, 0, -1), "N": (0, 0, 1)}


def giro_m(pitch=0.0, yaw=0.0, roll=0.0):
    """Giro en ejes de Unity (grados): yaw sobre y (+ lleva +z a +x), pitch sobre x (+ echa la cima hacia +z,
    atrás), roll sobre z (+ gira de +x hacia +y: a la izquierda visto desde la cámara)."""
    return (Matrix.Rotation(math.radians(yaw), 4, "Y") @ Matrix.Rotation(math.radians(pitch), 4, "X")
            @ Matrix.Rotation(math.radians(roll), 4, "Z"))


def mueve(centro, giro=(0.0, 0.0, 0.0), pivote=(0.0, 0.0, 0.0)):
    """Matriz: gira `giro` = (pitch, yaw, roll) alrededor de `pivote` y desplaza `centro`."""
    pv = Vector(pivote)
    return Matrix.Translation(Vector(centro) + pv) @ giro_m(*giro) @ Matrix.Translation(-pv)


def sillar(p, centro, tam, mat, b=0.03, bisel=("A", "S", "vertical"), sin=("B",), azar=0.008, semilla=0, giro=(0.0, 0.0, 0.0),
           mella=None):
    """Sillar de `tam` = (ancho x, alto y, fondo z) con chaflán `b` en las aristas `bisel` (letras O E B A S N,
    "vertical", "todo"), centrado en `centro` y girado `giro` = (pitch, yaw, roll). Sin las caras `sin` si no va
    ladeado. `mella` = (sx, sy, sz, cuánto): esa esquina comida."""
    hx, hy, hz = tam[0] / 2, tam[1] / 2, tam[2] / 2
    lim = ((-hx, hx), (-hy, hy), (-hz, hz))
    b = min(b, 0.4 * min(tam))
    ar = _aristas(bisel, _CAJA) if bisel else set()
    rng = random.Random(semilla * 7919 + 31)
    mov = {}
    for sa in (-1, 1):
        for sb in (-1, 1):
            for sc in (-1, 1):
                d = [rng.uniform(-azar, azar) for _ in range(3)]
                if sb < 0:
                    d[1] = 0.0
                if mella and (sa, sb, sc) == tuple(mella[:3]):
                    d = [d[i] - (sa, sb, sc)[i] * mella[3] for i in range(3)]
                mov[(sa, sb, sc)] = d

    def f(s, m):
        return tuple(lim[i][(s[i] + 1) // 2] - s[i] * b * m[i] + mov[s][i] for i in range(3))

    def bis(i, si, j, sj):
        return (_CAJA[i][(si + 1) // 2] + _CAJA[j][(sj + 1) // 2]) in ar

    M = mueve(centro, giro)
    pts = [tuple(M @ Vector(q)) for q in _esquinas(f, bis)]
    ladeado = abs(giro[0]) > 1e-6 or abs(giro[2]) > 1e-6
    return casco(p, pts, mat, sin=() if ladeado else [_DIR_CAJA[c] for c in sin])


# ================================================================ Placas: losas y trozos de estela


def placa(p, contorno, w0, w1, mat, b=0.02, M=None, plano="xz", fondo=True, alabeo=None, liso_canto=False):
    """Prisma de un contorno cualquiera [(u, v)] (cóncavo vale) entre w0 y w1, con chaflán `b` en la cara de w1
    (la que se ve) y las tapas trianguladas. plano "xz": contorno en planta y w hacia arriba (losas: la cara de
    arriba en y = w1). plano "xy": contorno de frente y w hacia la cámara (−z: la cara vista en z = −w1).
    `M` (Matrix 4×4) mueve la placa entera; `alabeo(u, v)` sube o baja cada punto de la cara vista; sin `fondo`
    no lleva la tapa de w0 (va enterrada). Devuelve la función que lleva un punto (u, v, w) al marco de la pieza."""
    c = antihorario(contorno)
    n = len(c)
    arriba = meter(c, b) if b > 0 else list(c)

    def L(u, v, w):
        q = Vector((u, w, v)) if plano == "xz" else Vector((u, v, -w))
        if M is not None:
            q = M @ q
        return tuple(q)

    def alto(u, v):
        return alabeo(u, v) if alabeo else 0.0

    anillos = [[(u, v, w0) for (u, v) in c]]
    if b > 0:
        anillos.append([(u, v, w1 - b + alto(u, v)) for (u, v) in c])
    anillos.append([(u, v, w1 + alto(u, v)) for (u, v) in arriba])
    vs = [[p.bm.verts.new(U(*p.T(L(*q)))) for q in anillo] for anillo in anillos]
    bandas, tapas = [], []
    for k in range(len(vs) - 1):
        for i in range(n):
            j = (i + 1) % n
            try:
                bandas.append(p.bm.faces.new([vs[k][i], vs[k][j], vs[k + 1][j], vs[k + 1][i]]))
            except ValueError:
                pass
    tapas.append(p.bm.faces.new(vs[-1]))
    if fondo:
        tapas.append(p.bm.faces.new(list(reversed(vs[0]))))
    caras = bandas + tapas
    bmesh.ops.recalc_face_normals(p.bm, faces=caras)
    indice = p.slot(mat)
    for f in caras:
        f.material_index = indice
        f.smooth = False
    for f in bandas:
        f.smooth = liso_canto
    grandes = [f for f in tapas if len(f.verts) > 4]
    if grandes:
        bmesh.ops.triangulate(p.bm, faces=grandes, quad_method="BEAUTY", ngon_method="BEAUTY")
    return L


def redondea(esquinas, cortes):
    """Polígono con las esquinas comidas: cada esquina i se cambia por dos puntos a `cortes[i]` (fracción del lado)
    de ella; 0 la deja viva."""
    out = []
    n = len(esquinas)
    for i in range(n):
        a, c, b = esquinas[i - 1], esquinas[i], esquinas[(i + 1) % n]
        r = cortes[i] if isinstance(cortes, (list, tuple)) else cortes
        if r <= 0.0:
            out.append(c)
            continue
        out.append((c[0] + (a[0] - c[0]) * r, c[1] + (a[1] - c[1]) * r))
        out.append((c[0] + (b[0] - c[0]) * r, c[1] + (b[1] - c[1]) * r))
    return out


# ================================================================ Verde: musgo y hiedra


def cojin(p, centro, rx, rz, alto, semilla, mat=MUSGO, lados=6):
    """Casquete bajo de musgo: casco de un anillo irregular y su cima, sin cara de abajo."""
    rng = random.Random(semilla * 53 + 7)
    cx, cy, cz = centro
    giro = rng.uniform(0.0, 6.28)
    pts = []
    for i in range(lados):
        a = giro + 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / lados
        k = rng.uniform(0.78, 1.08)
        pts.append((cx + rx * k * math.cos(a), cy, cz + rz * k * math.sin(a)))
        pts.append((cx + rx * k * 0.6 * math.cos(a + 0.35), cy + alto * rng.uniform(0.7, 1.0), cz + rz * k * 0.6 * math.sin(a + 0.35)))
    casco(p, pts, mat, sin=[(0, -1, 0)], liso=True)


def fleco(p, a, b, fuera, semilla, largo=(0.06, 0.16), ancho=0.08, mat=MUSGO, cuantos=None, sale=0.012):
    """Mechones de musgo que cuelgan de la arista a → b (puntos x, y, z) por la cara que mira a `fuera` (x, z)."""
    rng = random.Random(semilla * 71 + 13)
    A, B = Vector(a), Vector(b)
    eje = B - A
    total = eje.length
    if total < 1e-6:
        return
    eje /= total
    f = Vector((fuera[0], 0.0, fuera[1])).normalized()
    n = cuantos or max(1, int(total / (ancho * 1.5)))
    luz = tuple((A + B) / 2 - f * 0.6 - ARRIBA * 0.4)
    for i in range(n):
        c = A + eje * (total * (i + rng.uniform(0.2, 0.8)) / n) + f * sale
        w = ancho * rng.uniform(0.6, 1.1) / 2
        cae = rng.uniform(*largo)
        pts = [c - eje * w + ARRIBA * 0.015, c + eje * w + ARRIBA * 0.015, c + eje * (w * 0.6) - ARRIBA * (cae * 0.55) + f * 0.01,
               c + eje * (rng.uniform(-0.3, 0.3) * w) - ARRIBA * cae + f * 0.015, c - eje * (w * 0.6) - ARRIBA * (cae * 0.5) + f * 0.01]
        lamina(p, [tuple(v) for v in pts], [[0, 1, 2, 3, 4]], mat, luz, normal_up=0.6)


def _hoja(p, o, u, v, tam, mat, luz, fuera=None, alza=0.0):
    """Hoja de cinco lados con la punta hacia `u`; `alza` la despega del muro por la punta."""
    pts = []
    for k, r in enumerate((1.0, 0.74, 0.52, 0.52, 0.74)):
        a = 2 * math.pi * k / 5
        q = o + (u * math.cos(a) + v * math.sin(a)) * (r * tam * 0.5)
        if fuera is not None:
            q = q + fuera * (alza * tam * (0.5 + 0.5 * math.cos(a)))
        pts.append(tuple(q))
    lamina(p, pts, [[0, 1, 2, 3, 4]], mat, luz, normal_up=0.5)


def mancha(p, centro, fuera, rx, ry, semilla, mat=MUSGO):
    """Mancha de musgo pegada a una cara que mira a `fuera` (x, y, z): almohadilla irregular de 6 lados."""
    rng = random.Random(semilla * 59 + 5)
    c = Vector(centro)
    f = Vector(fuera).normalized()
    lado = f.cross(ARRIBA)
    lado = lado.normalized() if lado.length > 1e-4 else Vector((1.0, 0.0, 0.0))
    sube = lado.cross(f).normalized()
    if sube.y < 0.0:
        sube = -sube
    pts = []
    for i in range(6):
        a = 2 * math.pi * (i + rng.uniform(-0.25, 0.25)) / 6
        k = rng.uniform(0.7, 1.1)
        pts.append(tuple(c + lado * (rx * k * math.cos(a)) + sube * (ry * k * math.sin(a)) - f * 0.02))
    pts.append(tuple(c + f * 0.03))
    casco(p, pts, mat, sin=[tuple(-f)], liso=True)


# ================================================================ Losas
#
# Rasgos (det-losas-sendero, det-sendero-tierra):
#  1. Blancas (crema rosado al sol), mucho más claras que la tierra.
#  2. Contorno irregular de 5 a 7 lados, con las esquinas comidas: ninguna es un óvalo ni un rectángulo.
#  3. Alguna con una muesca que la deja en dos lóbulos (la de arriba del recorte de las losas).
#  4. Canto redondeado, un canto oscuro de 2–4 cm a la vista: están medio hundidas.
#  5. Cara de arriba casi llana, algo ladeada.
#  6. Cada una otra forma y otro tamaño (0,55–0,75 × 0,4–0,55).

LOSAS = {
    # nombre: (ancho x, fondo z, lados, semilla, muescas [((dirección x, z), cuánto se mete hacia el centro)])
    "Losa_A": (0.70, 0.46, 6, 11, ()),                                 # alargada, de seis lados
    # B: dos lóbulos (delante y detrás) con una muesca a cada lado, dibujada a mano.
    "Losa_B": [(0.24, 0.26), (0.05, 0.29), (-0.17, 0.27), (-0.29, 0.17), (-0.24, 0.035), (-0.31, -0.08), (-0.27, -0.22), (-0.08, -0.28),
               (0.15, -0.27), (0.3, -0.16), (0.25, -0.01), (0.31, 0.14)],
    "Losa_C": (0.58, 0.50, 5, 3, ()),                                  # casi tan honda como ancha, de cinco lados
    "Losa_D": (0.75, 0.55, 6, 4, (((1.0, 0.4), 0.14),)),               # la grande, con un mordisco en un lado
    "Losa_E": (0.55, 0.40, 5, 21, ()),                                 # la pequeña
}


def contorno_losa(ancho, fondo, lados, semilla, muescas=()):
    """Contorno de losa: un polígono irregular de `lados` lados al que se le comen las esquinas (dos puntos por
    lado, a un cuarto y a tres cuartos) y se le mueve cada punto un poco: esquinas romas y lados a bultos, como las
    piedras pintadas; nunca un óvalo. `muescas` mete puntos hacia el centro."""
    rng = random.Random(semilla * 97 + 1)
    giro = rng.uniform(0.0, 2 * math.pi)
    esquinas = []
    for i in range(lados):
        a = giro + 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / lados
        k = rng.uniform(0.76, 1.12)
        esquinas.append((ancho / 2 * k * math.cos(a), fondo / 2 * k * math.sin(a)))
    pts = []
    for i in range(lados):
        (ax, az), (bx, bz) = esquinas[i], esquinas[(i + 1) % lados]
        for t in (rng.uniform(0.12, 0.3), rng.uniform(0.7, 0.88)):
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            r = math.hypot(x, z) or 1.0
            e = rng.uniform(-0.024, 0.024)
            pts.append((x + x / r * e, z + z / r * e))
    for ((dx, dz), cuanto) in muescas:
        i = max(range(len(pts)), key=lambda k: (pts[k][0] * dx + pts[k][1] * dz) / (math.hypot(*pts[k]) or 1.0))
        x, z = pts[i]
        pts[i] = (x * (1.0 - cuanto), z * (1.0 - cuanto))
    # Que el contorno quede centrado en el origen y con el ancho y el fondo pedidos.
    xs, zs = [q[0] for q in pts], [q[1] for q in pts]
    cx, cz = (max(xs) + min(xs)) / 2, (max(zs) + min(zs)) / 2
    sx, sz = ancho / (max(xs) - min(xs)), fondo / (max(zs) - min(zs))
    return [((x - cx) * sx, (z - cz) * sz) for (x, z) in pts]


def losa(nombre):
    p = piece(nombre)
    if isinstance(LOSAS[nombre], list):
        contorno, semilla = LOSAS[nombre], sorted(LOSAS).index(nombre) + 1
    else:
        ancho, fondo, lados, semilla, muescas = LOSAS[nombre]
        contorno = contorno_losa(ancho, fondo, lados, semilla, muescas)
    rng = random.Random(semilla * 313 + 9)
    # 5. Ladeada y con la cara algo desigual.
    sx, sz = rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)
    ruido = {}

    def alabeo(u, v):
        clave = (round(u, 3), round(v, 3))
        if clave not in ruido:
            ruido[clave] = rng.uniform(-0.004, 0.004)
        return sx * u + sz * v + ruido[clave]

    # 4. Medio hundida: de y = −0,025 a 0,035; canto con chaflán ancho y liso, que se lee redondeado.
    placa(p, contorno, -0.025, 0.035, LOSA, b=0.02, plano="xz", fondo=False, alabeo=alabeo, liso_canto=True)
    return p


# ================================================================ Guijarros


def guijarro(p, centro, tam, semilla, mat=LOSA, lados=5, hunde=0.02):
    """Piedrecilla roma y aplastada, como un bollo: anillo ancho abajo (enterrado), otro más estrecho a media altura
    y la cima; casco liso de 2·lados + 1 puntos."""
    rng = random.Random(semilla * 211 + 17)
    cx, _cy, cz = centro
    giro = rng.uniform(0.0, math.pi)
    rx, h, rz = tam[0] / 2, tam[1], tam[2] / 2
    pts = []
    for i in range(lados):
        a = giro + 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / lados
        k = rng.uniform(0.85, 1.1)
        c, s_ = math.cos(a), math.sin(a)
        pts.append((cx + rx * k * c, -hunde, cz + rz * k * s_))
        a2 = a + math.pi / lados
        k2 = rng.uniform(0.62, 0.8)
        pts.append((cx + rx * k2 * math.cos(a2), h * rng.uniform(0.5, 0.65) - hunde, cz + rz * k2 * math.sin(a2)))
    pts.append((cx + rng.uniform(-0.2, 0.2) * rx, h - hunde, cz + rng.uniform(-0.2, 0.2) * rz))
    casco(p, pts, mat, liso=True)


def guijarro_a():
    p = piece("Guijarro_A")
    guijarro(p, (0.0, 0.0, 0.0), (0.24, 0.085, 0.15), 1, mat=LOSA, lados=5)
    return p


def guijarro_b():
    p = piece("Guijarro_B")
    guijarro(p, (0.0, 0.0, 0.0), (0.16, 0.1, 0.14), 2, mat=PIEDRA, lados=5)
    return p


def guijarro_c():
    """Dos piedrecillas juntas, una blanca y otra gris."""
    p = piece("Guijarro_C")
    guijarro(p, (-0.045, 0.0, 0.01), (0.13, 0.07, 0.10), 3, mat=LOSA, lados=3)
    guijarro(p, (0.07, 0.0, -0.025), (0.09, 0.06, 0.08), 4, mat=CLARA, lados=3, hunde=0.015)
    return p


# ================================================================ Muros bajos
#
# Rasgos (det-muro-bajo):
#  1. Sillares a hueso, de 0,32–0,48 de largo y unos 0,2 de alto: bloques gruesos de cantos muy matados.
#  2. Juntas oscuras entre ellos, que trazan la retícula.
#  3. Hiladas que no casan: las juntas verticales se cruzan.
#  4. Coronación rota en escalones: tramos de 1, 2 y 3 hiladas.
#  5. Los sillares de arriba, sueltos: desplazados hacia fuera o hacia dentro, ladeados, alguno más alto.
#  6. Tonos distintos: unos más claros y otros más grises.
#  7. Casquetes de musgo amarillo en lo alto de los sillares de la coronación, con flecos.
#  8. Hiedra de hoja amarilla que cae por la cara desde lo alto.
#  9. La primera hilada, hundida en la tierra.
# 10. Sillares caídos al pie (B).


def muro(p, perfil, semilla, H=0.22, hunde=0.08, fondo=0.34, largo=(0.24, 0.36), x0=None, junta=0.014, clara=0.3, M=None):
    """Muro de sillares a hueso por hiladas, con la cara vista hacia −z. `perfil` = [(ancho, hiladas, realce)] de
    izquierda a derecha: el contorno roto de arriba; `realce` = lo que pueden subir los sillares de la coronación.
    Devuelve [(xa, xb, y de arriba, z del centro, fondo)] de los sillares de la coronación."""
    total = sum(w for (w, _n, _r) in perfil)
    x0 = -total / 2 if x0 is None else x0
    tramos, x = [], x0
    for (w, n, r) in perfil:
        tramos.append((x, x + w, n, r))
        x += w
    x1 = x
    rng = random.Random(semilla * 7717 + 3)

    def hiladas(xq):
        for (a, b, n, r) in tramos:
            if a - 1e-6 <= xq < b + 1e-6:
                return n, r
        return 0, 0.0

    remates = []
    for j in range(max(n for (_a, _b, n, _r) in tramos)):
        tiras = []
        for (a, b, n, _r) in tramos:
            if n > j:
                if tiras and abs(tiras[-1][1] - a) < 1e-6:
                    tiras[-1][1] = b
                else:
                    tiras.append([a, b])
        for (sa, sb) in tiras:
            # 3. Las hiladas impares empiezan con medio sillar: las juntas no casan.
            cortes = [sa]
            primero = rng.uniform(0.17, 0.24) if j % 2 else rng.uniform(*largo)
            cortes.append(sa + primero)
            while cortes[-1] < sb - 1e-6:
                cortes.append(cortes[-1] + rng.uniform(*largo))
            if len(cortes) > 2 and sb - cortes[-2] < 0.17:
                cortes.pop(-2)
            cortes[-1] = sb
            for k in range(len(cortes) - 1):
                xa, xb = cortes[k] + junta / 2, cortes[k + 1] - junta / 2
                xc = (xa + xb) / 2
                n_aqui, realce = hiladas(xc)
                corona = j == n_aqui - 1
                y0 = -hunde + j * H
                alto = H * rng.uniform(0.92, 1.0) - 0.004
                dz, yaw, pitch, roll = rng.uniform(-0.02, 0.02), rng.uniform(-2.0, 2.0), 0.0, 0.0
                if corona:
                    # 5. La coronación, suelta.
                    alto += rng.uniform(0.0, realce)
                    dz = rng.uniform(-0.06, 0.05)
                    yaw = rng.uniform(-7.0, 7.0)
                    pitch, roll = rng.uniform(-3.0, 3.0), rng.uniform(-3.5, 3.5)
                f = fondo * rng.uniform(0.9, 1.04)
                mat = CLARA if rng.random() < clara else PIEDRA
                centro = (xc, y0 + alto / 2, dz)
                # 1. Cantos muy matados en la cara vista; arriba solo en la coronación (lo demás lo tapa la hilada de encima).
                sillar(p if M is None else _Movido(p, M), centro, (xb - xa, alto, f), mat, b=0.04, bisel=("A", "S") if corona else ("S",),
                       giro=(pitch, yaw, roll), azar=0.012, semilla=semilla * 1000 + j * 50 + k)
                if corona:
                    remates.append((xa, xb, y0 + alto, dz, f))
    # 2. Alma oscura: por las juntas se ve sombra. Una caja por cada tramo seguido de las mismas hiladas.
    almas = []
    for (a, b, n, _r) in tramos:
        if almas and almas[-1][2] == n:
            almas[-1][1] = b
        else:
            almas.append([a, b, n, 0.0])
    for i, (a, b, n, _r) in enumerate(almas):
        tope = -hunde + n * H - 0.07
        # Donde el tramo de al lado es más bajo, el alma se mete 5 cm: si no, asoma en el escalón.
        izq = 0.05 if i > 0 and almas[i - 1][2] < n else -0.01
        der = 0.05 if i < len(almas) - 1 and almas[i + 1][2] < n else -0.01
        xa, xb = max(a + izq, x0 + 0.03), min(b - der, x1 - 0.03)
        pts = [(xx, yy, zz) for xx in (xa, xb) for yy in (-hunde, tope) for zz in (-fondo * 0.34, fondo * 0.34)]
        if M is not None:
            pts = [tuple(M @ Vector(q)) for q in pts]
        casco(p, pts, JUNTA, sin=[(0, -1, 0)] if M is None else ())
    return remates


class _Movido:
    """Envuelve una pieza para que lo que se añada pase antes por la matriz M (tramos girados de un muro)."""

    def __init__(self, p, M):
        self.p, self.M = p, M

    def __getattr__(self, name):
        return getattr(self.p, name)

    def T(self, point):
        return self.p.T(tuple(self.M @ Vector(point)))


def casquete(p, xa, xb, y, zc, f, semilla, cubre=(0.88, 1.04), mat=MUSGO, lados=6):
    """Casquete de musgo sobre la cara de arriba de un sillar (de xa a xb, cima en y, centro zc, fondo f): la cubre
    casi entera y rebosa por los cantos de delante y de los lados."""
    rng = random.Random(semilla * 41 + 7)
    largo = xb - xa
    cx = (xa + xb) / 2 + rng.uniform(-0.06, 0.06) * largo
    cz = zc + rng.uniform(-0.05, 0.05) * f
    rx, rz = largo / 2 * rng.uniform(*cubre), f / 2 * rng.uniform(*cubre)
    frente = zc - f / 2
    giro = rng.uniform(0.0, 6.28)
    pts = []
    for i in range(lados):
        a = giro + 2 * math.pi * (i + rng.uniform(-0.15, 0.15)) / lados
        k = rng.uniform(0.9, 1.08)
        x, z, yy = cx + rx * k * math.cos(a), cz + rz * k * math.sin(a), y - 0.012
        if z < frente + 0.03:
            z, yy = frente - 0.01, y - rng.uniform(0.03, 0.05)
        elif abs(x - (xa + xb) / 2) > largo / 2 - 0.02:
            yy = y - rng.uniform(0.02, 0.035)
        pts.append((x, yy, z))
        # Alfombra, no cojín: la cima apenas sube 1–2 cm sobre la piedra.
        pts.append((cx + rx * k * 0.8 * math.cos(a + 0.3), y + rng.uniform(0.008, 0.02), cz + rz * k * 0.8 * math.sin(a + 0.3)))
    casco(p, pts, mat, sin=[(0, -1, 0)], liso=True)


def verde_muro(p, remates, semilla, musgo=0.5):
    """7. Casquetes de musgo en parte de los sillares de la coronación."""
    rng = random.Random(semilla * 29 + 1)
    for k, (xa, xb, y, z, f) in enumerate(remates):
        if rng.random() < musgo:
            casquete(p, xa, xb, y, z, f, semilla * 100 + k)


def corona_en(remates, x):
    """(y de arriba, z de la cara vista) del sillar de la coronación que hay en x."""
    for (xa, xb, y, z, f) in remates:
        if xa - 0.02 <= x <= xb + 0.02:
            return y, z - f / 2
    return 0.4, -0.17


def cortina_hiedra(p, base, ancho, largo, semilla, tam=0.14, clara=0.62, fuera=(0.0, -1.0), encima=5):
    """8. Hiedra que cae por la cara de un muro desde `base` (x, y, z): hojas grandes solapadas en filas, cada vez
    menos anchas, que miran hacia fuera y algo arriba; con `encima`, unas cuantas tendidas sobre la coronación."""
    rng = random.Random(semilla * 131 + 7)
    f = Vector((fuera[0], 0.0, fuera[1])).normalized()
    lado = Vector((-f.z, 0.0, f.x))
    b = Vector(base)
    luz = tuple(b - f * 0.5 - ARRIBA * (largo * 0.4))

    def hoja(o, normal, giro, s):
        punta = -ARRIBA * math.cos(giro) + lado * math.sin(giro)
        punta = (punta - normal * punta.dot(normal)).normalized()
        _hoja(p, o, punta, normal.cross(punta), s, HIEDRA_CLARA if rng.random() < clara else HIEDRA, luz)

    filas = max(2, int(largo / 0.05))
    for i in range(filas):
        t = i / (filas - 1)
        w = ancho * (1.0 - 0.55 * t)
        n = 4 if w > 0.24 else (3 if w > 0.15 else 2)
        for k in range(n):
            u = (k + 0.5) / n - 0.5 + rng.uniform(-0.1, 0.1)
            o = b - ARRIBA * (largo * t) + lado * (u * w) + f * rng.uniform(0.02, 0.045)
            normal = (f + ARRIBA * rng.uniform(0.25, 0.6) + lado * rng.uniform(-0.3, 0.3)).normalized()
            hoja(o, normal, math.radians(rng.uniform(-65, 65)), tam * rng.uniform(0.85, 1.15) * (1.0 - 0.25 * t))
    for k in range(encima):
        o = b + ARRIBA * 0.035 + lado * rng.uniform(-ancho * 0.6, ancho * 0.6) - f * rng.uniform(0.0, 0.14)
        normal = (ARRIBA + f * rng.uniform(0.2, 0.6) + lado * rng.uniform(-0.3, 0.3)).normalized()
        hoja(o, normal, math.radians(rng.uniform(0, 360)), tam * rng.uniform(0.9, 1.15))


def mata_hierba(p, centro, semilla, briznas=6, alto=(0.12, 0.2)):
    """Mata de hierba en lo alto del muro: briznas finas que salen de un punto y se abren."""
    rng = random.Random(semilla * 17 + 5)
    c = Vector(centro)
    for k in range(briznas):
        a = 2 * math.pi * (k + rng.uniform(-0.3, 0.3)) / briznas
        d = Vector((math.cos(a), 0.0, math.sin(a)))
        brizna(p, tuple(c + d * 0.015), tuple(d), rng.uniform(*alto), 0.022, HIEDRA_CLARA if k % 3 else HIEDRA, tuple(c - ARRIBA * 0.3),
               arco=0.45)


def muro_bajo_a():
    """Tramo de 3,2 × 0,6: sube de dos a tres hiladas, la parte alta con la coronación realzada, y baja a una."""
    p = piece("Muro_Bajo_A")
    perfil = [(0.42, 2, 0.0), (0.5, 3, 0.02), (0.82, 3, 0.03), (0.74, 3, 0.06), (0.42, 2, 0.02), (0.30, 1, 0.0)]
    remates = muro(p, perfil, 11, H=0.2, hunde=0.07)
    verde_muro(p, remates, 12, musgo=0.55)
    # 8. Hiedra: una cortina ancha en la parte de tres hiladas y otra corta en la alta.
    y, zf = corona_en(remates, -0.42)
    cortina_hiedra(p, (-0.42, y - 0.03, zf), 0.32, 0.38, 13)
    y, zf = corona_en(remates, 0.98)
    cortina_hiedra(p, (0.98, y - 0.03, zf), 0.2, 0.22, 15, encima=2)
    y, _zf = corona_en(remates, 0.35)
    mata_hierba(p, (0.35, y - 0.01, 0.02), 16)
    return p


def muro_bajo_b():
    """Tramo de 2,6 × 0,7 con el remate caído hacia la derecha: cuatro hiladas a la izquierda que bajan a una, y los
    sillares que faltan, caídos al pie."""
    p = piece("Muro_Bajo_B")
    perfil = [(0.45, 4, 0.0), (0.5, 3, 0.03), (0.55, 3, 0.0), (0.5, 2, 0.03), (0.6, 1, 0.0)]
    remates = muro(p, perfil, 21, H=0.19, hunde=0.07, largo=(0.22, 0.34))
    verde_muro(p, remates, 22, musgo=0.55)
    # 10. Sillares caídos: uno apoyado contra el muro por la parte baja y otro tumbado delante.
    sillar(p, (0.98, 0.09, -0.3), (0.34, 0.2, 0.27), PIEDRA, b=0.035, bisel=("A", "S"), giro=(-8.0, 18.0, 14.0), semilla=231, azar=0.012)
    sillar(p, (0.5, 0.06, -0.5), (0.38, 0.19, 0.3), CLARA, b=0.035, bisel=("A", "S"), giro=(5.0, -24.0, 0.0), semilla=232, azar=0.012)
    cojin(p, (0.5, 0.16, -0.5), 0.12, 0.09, 0.035, 233, lados=5)
    y, zf = corona_en(remates, -0.95)
    cortina_hiedra(p, (-0.95, y - 0.03, zf), 0.28, 0.44, 24)
    y, zf = corona_en(remates, 0.05)
    cortina_hiedra(p, (0.05, y - 0.03, zf), 0.18, 0.2, 25, encima=2)
    return p


def muro_bajo_c():
    """Tramo corto de 1,8 × 0,5 con esquina: el muro vuelve hacia atrás por la izquierda (0,6 m)."""
    p = piece("Muro_Bajo_C")
    perfil = [(0.5, 3, 0.03), (0.72, 2, 0.03), (0.58, 2, 0.0)]
    remates = muro(p, perfil, 31, H=0.19, hunde=0.07, largo=(0.22, 0.34))
    # La vuelta: otro tramo girado 90° que arranca detrás del extremo izquierdo, con la cara vista hacia −x.
    vuelta = Matrix.Translation(Vector((-0.9 + 0.17, 0.0, 0.17 + 0.3))) @ giro_m(yaw=90.0)
    remates_v = muro(p, [(0.6, 3, 0.04)], 32, H=0.19, hunde=0.07, largo=(0.22, 0.34), M=vuelta)
    verde_muro(p, remates, 33, musgo=0.6)
    verde_muro(_Movido(p, vuelta), remates_v, 34, musgo=0.7)
    y, zf = corona_en(remates, 0.12)
    cortina_hiedra(p, (0.12, y - 0.03, zf), 0.2, 0.2, 35, encima=2)
    return p


# ================================================================ Sillares sueltos


def sillar_suelto_a():
    """Sillar caído, tumbado de lado y medio hundido."""
    p = piece("Sillar_Suelto_A")
    # Ladeado sobre su eje largo y algo de punta: una arista se hunde 5 cm y la otra queda en el aire.
    sillar(p, (0.0, 0.085, 0.0), (0.45, 0.22, 0.3), PIEDRA, b=0.04, bisel=("A", "SO", "SE"), giro=(9.0, 8.0, 6.0), azar=0.012, semilla=41)
    return p


def sillar_suelto_b():
    """Sillar caído casi tumbado, con una esquina comida y un casquete de musgo encima (como el del claro del mojón)."""
    p = piece("Sillar_Suelto_B")
    sillar(p, (0.0, 0.085, 0.0), (0.44, 0.22, 0.32), CLARA, b=0.04, bisel=("A",), giro=(0.0, -18.0, 4.0), azar=0.012, semilla=42,
           mella=(1, 1, -1, 0.045))
    cojin(p, (-0.04, 0.188, 0.02), 0.18, 0.13, 0.025, 43, lados=4)
    return p


# ================================================================ Mojón roto
#
# Rasgos (det-mojon, det-claro-mojon):
#  1. Estela gruesa con remate en punta roma (hombro izquierdo redondo, derecho a bisel): 0,67 de ancho, 1,35 de
#     alto con la base. El trozo de arriba es más ancho que alto.
#  2. Partida en tres trozos por grietas quebradas: el de arriba (con la cara del sello), una astilla alta a la
#     izquierda y el de abajo a la derecha.
#  3. La grieta de arriba baja en diagonal hacia la izquierda.
#  4. Los trozos algo separados y ladeados: el de arriba girado a la derecha y un poco adelantado, la astilla
#     inclinada hacia fuera; por las grietas se ve oscuro.
#  5. Cara del sello lisa y plana (la calcomanía la pone Unity).
#  6. Base ancha: dos bloques bajo la estela y un dado suelto a la derecha.
#  7. Grueso de la estela a la vista por el lado derecho (más oscuro).
#  8. Musgo amarillo en lo alto, que rebosa por detrás y por la derecha.
#  9. Musgo en la grieta de abajo, de donde salen raíces finas que bajan por la piedra al suelo.
# 10. Piedra parda cálida, distinta del gris de los muros.

ESTELA_Z = 0.14     # medio grueso de la estela (la cara vista en z = −0,14 antes de mover los trozos)
# Trozos de la estela, de frente (x, y), sin mover. Las grietas comparten puntos. La estela es ancha (0,67) y el
# trozo de arriba, más ancho que alto, como en la pintura: hombro izquierdo redondo, el derecho cortado a bisel.
_GRIETA_A = [(0.335, 0.8), (0.22, 0.76), (0.11, 0.7), (0.02, 0.665), (-0.07, 0.6)]           # de arriba, baja a la izquierda
_GRIETA_B = [(-0.07, 0.6), (-0.13, 0.71), (-0.2, 0.83), (-0.3, 0.96)]                         # astilla ↔ trozo de arriba
_GRIETA_C = [(-0.07, 0.6), (-0.085, 0.48), (-0.055, 0.36), (-0.075, 0.2)]                     # astilla ↔ trozo de abajo
_REMATE = [(-0.325, 1.06), (-0.3, 1.17), (-0.21, 1.27), (-0.07, 1.33), (0.1, 1.34), (0.2, 1.31), (0.335, 1.13)]
TROZO_ARRIBA = _GRIETA_A + _GRIETA_B[1:] + _REMATE
TROZO_ASTILLA = [(-0.335, 0.2)] + list(reversed(_GRIETA_C)) + _GRIETA_B[1:] + [(-0.34, 0.62)]
TROZO_ABAJO = [(-0.075, 0.2), (0.34, 0.2)] + _GRIETA_A + _GRIETA_C[1:-1]

# Movimiento de cada trozo: (desplazamiento, (pitch, yaw, roll), pivote). Poco: las grietas se abren 1–3 cm.
MOV_ARRIBA = ((0.02, 0.016, -0.012), (-2.5, 3.0, -3.0), (0.1, 0.72, 0.0))
MOV_ASTILLA = ((-0.014, 0.0, 0.0), (0.0, 3.0, 3.0), (-0.335, 0.2, 0.0))
MOV_ABAJO = ((0.006, 0.0, 0.0), (0.0, -2.0, -1.0), (0.1, 0.2, 0.0))
SELLO = (0.01, 1.0)         # centro del sello en la cara del trozo de arriba (x, y sin mover)
SELLO_TAM = (0.34, 0.36)


def _m(mov):
    return mueve(*mov)


def mojon_roto():
    p = piece("Mojon_Roto")
    rng = random.Random(57)
    M_arriba, M_astilla, M_abajo = _m(MOV_ARRIBA), _m(MOV_ASTILLA), _m(MOV_ABAJO)
    # 2–5, 7. Los tres trozos, cada uno con su chaflán en la cara vista; la astilla, algo más delgada.
    placa(p, TROZO_ARRIBA, -ESTELA_Z, ESTELA_Z, MOJON, b=0.03, M=M_arriba, plano="xy")
    placa(p, TROZO_ASTILLA, -ESTELA_Z + 0.015, ESTELA_Z - 0.01, MOJON, b=0.028, M=M_astilla, plano="xy")
    placa(p, TROZO_ABAJO, -ESTELA_Z, ESTELA_Z, MOJON, b=0.028, M=M_abajo, plano="xy")
    # 4. Alma oscura detrás de las grietas.
    alma = [(-0.28, 0.24), (0.28, 0.24), (0.28, 0.9), (0.12, 1.08), (-0.14, 1.06), (-0.28, 0.92)]
    casco(p, [(x, y, z) for (x, y) in alma for z in (-0.06, 0.06)], JUNTA)
    # 6. Base ancha: dos bloques bajo la estela (el de la izquierda, más bajo y ladeado) y un dado suelto detrás a la derecha.
    #    Bloques de cascote, casi a haces con la estela por delante, no una peana.
    sillar(p, (-0.27, 0.05, -0.02), (0.34, 0.25, 0.4), MOJON, b=0.04, bisel=("A", "S"), giro=(0.0, -7.0, 6.0), azar=0.02, semilla=51)
    sillar(p, (0.13, 0.075, 0.02), (0.42, 0.28, 0.38), MOJON, b=0.04, bisel=("A", "S"), giro=(0.0, 3.0, -1.5), azar=0.02, semilla=52)
    sillar(p, (0.45, 0.12, 0.07), (0.22, 0.28, 0.26), MOJON, b=0.035, bisel=("A", "S"), giro=(0.0, 14.0, 2.0), azar=0.015, semilla=53)
    # 8. Musgo en lo alto: una lámina que sigue el remate del trozo de arriba (va con él), apenas monta sobre el canto
    #    de delante (la cara del sello queda limpia) y rebosa por detrás y por el hombro derecho.
    centro = Vector((0.02, 1.0))
    filas = [-ESTELA_Z - 0.012, -0.08, 0.0, 0.08, ESTELA_Z + 0.012, ESTELA_Z + 0.016]
    arco = _REMATE[1:]
    verts = []
    for i, (x, y) in enumerate(arco):
        d = (Vector((x, y)) - centro).normalized()
        corto = rng.random() < 0.45            # el borde de delante, a dientes: unas columnas no llegan al canto
        for j, z in enumerate(filas):
            q = Vector((x, y)) + d * (0.012 + 0.035 * rng.random() ** 2)      # a bultos
            if j == 0:
                if corto:
                    z = -0.1
                else:
                    q = q - d * 0.012 - Vector((0.0, rng.uniform(0.0, 0.02)))
            if j == len(filas) - 1:
                q = q - Vector((0.0, rng.uniform(0.07, 0.16))) - d * 0.012
            verts.append(tuple(M_arriba @ Vector((q.x, q.y, z))))
    caras = []
    n = len(filas)
    for i in range(len(arco) - 1):
        for j in range(n - 1):
            caras.append([i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j])
    lamina(p, verts, caras, MUSGO, tuple(M_arriba @ Vector((0.02, 1.0, 0.0))), normal_up=0.5)
    #    Matas de musgo encima: la silueta de lo alto, a bultos.
    for k, (x, y, z, rx, rz) in enumerate(((-0.12, 1.345, 0.03, 0.12, 0.11), (0.17, 1.325, 0.02, 0.1, 0.1))):
        q = M_arriba @ Vector((x, y, z))
        cojin(p, tuple(q), rx, rz, 0.06, 58 + k, lados=5)
    #    Flecos solo por detrás: por el costado se leían como dientes.
    fleco(p, tuple(M_arriba @ Vector((0.12, 1.3, ESTELA_Z + 0.02))), tuple(M_arriba @ Vector((0.28, 1.15, ESTELA_Z + 0.02))), (0.2, 1.0), 54,
          cuantos=2, largo=(0.06, 0.12))
    # 9. Musgo en la grieta de abajo y raíces finas que salen de ella, pegadas a la piedra, y bajan al suelo.
    mancha(p, (-0.07, 0.45, -ESTELA_Z - 0.012), (0.0, 0.0, -1.0), 0.08, 0.1, 56)
    raices = [
        # La gruesa: sale de la grieta, baja retorcida por la astilla y el bloque de la izquierda y se tiende por el
        # suelo hacia la izquierda (allí la siguen las Raiz_A/B del otro kit).
        ([(-0.075, 0.47, -0.11), (-0.11, 0.38, -0.165), (-0.13, 0.27, -0.2), (-0.2, 0.19, -0.235), (-0.33, 0.06, -0.27), (-0.5, 0.0, -0.31)],
         [0.042, 0.04, 0.036, 0.034, 0.03, 0.02], 2, 4),
        # La mediana: baja por delante del trozo de abajo y se tuerce hacia la derecha por el suelo.
        ([(-0.065, 0.4, -0.12), (-0.035, 0.29, -0.17), (-0.02, 0.17, -0.2), (0.04, 0.03, -0.24), (0.2, 0.0, -0.31)],
         [0.03, 0.028, 0.026, 0.022, 0.012], 1, 4),
    ]
    for (pts_r, radios, pasos, lados) in raices:
        tubo(p, pts_r, radios, RAIZ, pasos=pasos, segmentos=lados, caps=False)
    # Datos para el constructor: la cara del sello.
    R = M_arriba.to_3x3()
    c = M_arriba @ Vector((SELLO[0], SELLO[1], -ESTELA_Z))
    nn = (R @ Vector((0.0, 0.0, -1.0))).normalized()
    up = (R @ Vector((0.0, 1.0, 0.0))).normalized()
    ENCAJE.append(f"Mojon_Roto: sello en ({c.x:.3f}, {c.y:.3f}, {c.z:.3f}), normal ({nn.x:.3f}, {nn.y:.3f}, {nn.z:.3f}), "
                  f"arriba ({up.x:.3f}, {up.y:.3f}, {up.z:.3f}), cara lisa de {SELLO_TAM[0]:.2f} × {SELLO_TAM[1]:.2f} m")
    return p


def sello_vista():
    """Solo para la vista previa: el árbol blanco del sello en su sitio (lo pone Unity como calcomanía)."""
    q = Piece("_Sello")
    M = _m(MOV_ARRIBA)
    z = -ESTELA_Z - 0.006

    def P(x, y):
        return tuple(M @ Vector((SELLO[0] + x, SELLO[1] + y, z)))

    tronco = [P(0.0, -0.13), P(0.0, -0.02), P(0.0, 0.06)]
    q.sweep(tronco, [0.018, 0.014, 0.01], "_SelloVista", segments=5)
    for (dx, dy) in ((-0.1, 0.07), (-0.06, 0.11), (0.0, 0.13), (0.06, 0.11), (0.1, 0.07), (-0.11, -0.01), (0.11, 0.0)):
        q.sweep([P(0.0, 0.0 if dy < 0.05 else 0.03), P(dx * 0.7, dy * 0.8), P(dx, dy)], [0.01, 0.008, 0.006], "_SelloVista", segments=4)
        q.sweep([P(dx * 1.12, dy * 1.12 + 0.012), P(dx * 1.12 + 0.012, dy * 1.12), P(dx * 1.12, dy * 1.12 - 0.012), P(dx * 1.12 - 0.012, dy * 1.12),
                 P(dx * 1.12, dy * 1.12 + 0.012)], [0.006] * 5, "_SelloVista", segments=4, caps=False)
    q.sweep([P(-0.05, -0.15), P(0.0, -0.12), P(0.05, -0.15)], [0.008, 0.01, 0.008], "_SelloVista", segments=4)
    return q


# ================================================================ Banqueta
#
# Rasgos (det-banqueta-mapa): asiento de tablas gruesas (dos, con la junta a la vista) de cantos gastados; cuatro
# patas cuadradas que se abren hacia fuera (la pintura enseña tres: la cuarta queda detrás); travesaños bajos.


def pata(p, arriba, abajo, grueso, mat=MADERA):
    """Pata de sección cuadrada de `arriba` a `abajo` (x, y, z): casco de dos cuadrados horizontales."""
    h = grueso / 2
    pts = []
    for (x, y, z), k in ((arriba, 1.0), (abajo, 0.92)):
        pts += [(x + sx * h * k, y, z + sz * h * k) for sx in (-1, 1) for sz in (-1, 1)]
    casco(p, pts, mat)


def banqueta():
    p = piece("Banqueta")
    y_asiento = 0.362
    # Asiento: dos tablas gruesas de 0,46 × 0,15 × 0,06, una algo más alta, con la junta a la vista.
    tabla(p, (-0.23, -0.073), (0.23, -0.079), 0.148, 0.06, MADERA, y=y_asiento, semilla=61, canto=0.016)
    tabla(p, (-0.225, 0.078), (0.232, 0.073), 0.15, 0.056, MADERA, y=y_asiento + 0.004, semilla=62, canto=0.016)
    # Patas abiertas: de bajo el asiento a las esquinas del suelo, de 5,5 cm.
    esquinas = [(-0.155, -0.08), (0.155, -0.08), (0.155, 0.08), (-0.155, 0.08)]
    for k, (x, z) in enumerate(esquinas):
        sx, sz = math.copysign(1.0, x), math.copysign(1.0, z)
        pata(p, (x, y_asiento + 0.01, z), (x + sx * 0.08, 0.0, z + sz * 0.06), 0.056)
    # Travesaños: uno por lado (a lo largo de z) y uno largo entre ellos.
    for sx in (-1, 1):
        x = sx * (0.155 + 0.08 * 0.68)
        p.obox((x, -0.08 - 0.06 * 0.68), (x, 0.08 + 0.06 * 0.68), 0.034, 0.036, MADERA, y0=0.11)
    p.obox((-0.21, 0.0), (0.21, 0.0), 0.032, 0.032, MADERA, y0=0.125)
    return p


# ================================================================ Roca del mapa
#
# Rasgos (det-banqueta-mapa):
#  1. Peña ancha y baja de cima llana, facetada, gris violácea; más ancha que alta.
#  2. Un bloque más bajo pegado delante a la derecha: la silueta no es una caja.
#  3. Mapa de pergamino desplegado sobre la cima, delante a la izquierda, que cuelga por la cara de delante con el
#     borde ondulado, más largo a la izquierda.
#  4. Trazos del mapa (camino, montes).
#  5. Rollo tumbado encima, detrás, con la cinta roja atada en medio y la espiral a la vista en la punta.
#  6. Musgo en la cima por la izquierda y por detrás.


def pena(p, centro, tam, semilla, mat=PENA, chaflan=(0.05, 0.14), estrecha=(0.05, 0.13), giro=0.0, inclina=(0.0, 0.0)):
    """Peña facetada de cima llana: cada esquina cortada por tres chaflanes distintos (grandes arriba), la cima
    algo más estrecha que el pie y con la pendiente `inclina` (en x y en z). Devuelve la altura de la cima en su centro."""
    rng = random.Random(semilla * 977 + 13)
    hx, hy, hz = tam[0] / 2, tam[1] / 2, tam[2] / 2
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                arriba = sy > 0
                e = 1.0 - rng.uniform(*estrecha) if arriba else 1.0
                x = sx * hx * e * rng.uniform(0.92, 1.0)
                z = sz * hz * e * rng.uniform(0.92, 1.0)
                y = sy * hy + ((inclina[0] * x + inclina[1] * z) if arriba else 0.0)
                if arriba:
                    bx, by, bz = (rng.uniform(*chaflan) for _ in range(3))
                else:
                    bx, by, bz = (rng.uniform(0.03, 0.08) for _ in range(3))
                pts += [(x, y - sy * by, z - sz * bz), (x - sx * bx, y, z - sz * bz), (x - sx * bx, y - sy * by, z)]
    p.push(centro[0], centro[1], centro[2], yaw=giro)
    casco(p, pts, mat, sin=[(0, -1, 0)])
    p.pop()
    return centro[1] + hy


def roca_mapa():
    p = piece("Roca_Mapa")
    # 1–2. Peña ancha de cima llana, algo más baja por la izquierda; un bloque que asoma por la derecha y otro bajo
    #      detrás a la izquierda: la silueta no es una caja.
    y_cima = pena(p, (0.0, 0.3, 0.02), (1.0, 0.6, 0.74), 71, chaflan=(0.08, 0.15), estrecha=(0.05, 0.1), inclina=(0.05, 0.0))
    pena(p, (0.36, 0.24, 0.06), (0.36, 0.48, 0.62), 72, chaflan=(0.07, 0.12), giro=-10.0)
    pena(p, (-0.42, 0.14, 0.2), (0.3, 0.28, 0.42), 73, chaflan=(0.05, 0.09), giro=20.0)
    # 3. Mapa: rejilla que se pega a la peña por rayos (de arriba en la cima, de delante en la cara). Lleva una fila
    #    en el canto, apartada 2,5 cm, para que el pliegue no se meta en la piedra.
    arbol = BVHTree.FromBMesh(p.bm)

    def pega(origen, hacia, sale=0.007):
        hit, normal, _i, _d = arbol.ray_cast(U(*origen), U(*hacia).normalized(), 5.0)
        if hit is None:
            return None
        q, n = de_blender(hit), de_blender(normal)
        return tuple(q + n.normalized() * sale)

    rng = random.Random(74)
    columnas = [-0.3 + 0.112 * i for i in range(6)]            # x de la izquierda a la derecha (0,56 de ancho)
    cuelga = [0.21, 0.2, 0.17, 0.155, 0.14, 0.12]              # 3. el borde de abajo, más largo a la izquierda
    giro_mapa = 0.07                                           # el mapa va algo girado sobre la cima
    # Filas: dos sobre la cima (rayos de arriba), cuatro por el pliegue (rayos en abanico hacia un punto metido en
    # la peña junto al canto, así las filas vecinas caen juntas y el pergamino no se mete en la piedra), una por la
    # cara y el borde de abajo, ondulado.
    filas = []
    for (modo, dato) in (("cima", 0.1), ("cima", -0.05), ("pliegue", 0.0), ("pliegue", 30.0), ("pliegue", 58.0), ("pliegue", 82.0),
                         ("cara", 0.12), ("bajo", None)):
        fila = []
        for i, x in enumerate(columnas):
            dz = giro_mapa * x
            if modo == "cima":
                q = pega((x, y_cima + 0.5, dato + dz), (0.0, -1.0, 0.0), sale=0.009)
                if q is not None and dato > 0.05 and i in (0, 5):
                    q = (q[0], q[1] + 0.014, q[2])                    # las esquinas de atrás, algo levantadas
            elif modo == "pliegue":
                e = Vector((x, y_cima - 0.1, -0.2 + dz))
                t = math.radians(dato)
                d = Vector((0.0, -math.cos(t), math.sin(t)))
                q = pega(tuple(e - d * 1.0), tuple(d), sale=0.012)
            elif modo == "cara":
                q = pega((x, y_cima - dato, -1.0), (0.0, 0.0, 1.0), sale=0.012)
            else:
                q = pega((x, y_cima - cuelga[i] + rng.uniform(-0.012, 0.012), -1.0), (0.0, 0.0, 1.0), sale=0.014)
            fila.append(q)
        filas.append(fila)
    verts, caras = [], []
    idx = {}
    for r, fila in enumerate(filas):
        for i, q in enumerate(fila):
            if q is not None:
                idx[(r, i)] = len(verts)
                verts.append(q)
    for r in range(len(filas) - 1):
        for i in range(len(columnas) - 1):
            k = [(r, i), (r, i + 1), (r + 1, i + 1), (r + 1, i)]
            if all(c in idx for c in k):
                caras.append([idx[c] for c in k])
    faltan = sum(1 for fila in filas for q in fila if q is None)
    if faltan:
        print(f"[roca_mapa] AVISO: {faltan} puntos del mapa no tocan la peña")
    luz = (0.0, 0.2, 0.02)
    lamina(p, verts, caras, PERGAMINO, luz, normal_up=0.2)
    # 4. Trazos del mapa: un camino que serpentea y tres montes, a 4 mm del pergamino.
    camino = [(-0.25, -0.15), (-0.15, -0.06), (-0.04, -0.11), (0.07, -0.01), (0.17, 0.05)]
    pts_c = []
    for (x, z) in camino:
        q = pega((x, y_cima + 0.5, z + giro_mapa * x), (0.0, -1.0, 0.0), sale=0.012)
        if q is not None:
            pts_c.append(Vector(q))
    tv, tc = [], []
    for k, q in enumerate(pts_c):
        t = (pts_c[min(k + 1, len(pts_c) - 1)] - pts_c[max(k - 1, 0)]).normalized()
        lado = t.cross(ARRIBA).normalized() * 0.016
        tv += [tuple(q - lado), tuple(q + lado)]
        if k:
            tc.append([2 * k - 2, 2 * k - 1, 2 * k + 1, 2 * k])
    for (x, z, s) in ((-0.17, 0.05, 0.06), (-0.07, 0.07, 0.05), (0.09, -0.13, 0.055)):
        q = pega((x, y_cima + 0.5, z + giro_mapa * x), (0.0, -1.0, 0.0), sale=0.012)
        if q is not None:
            n0 = len(tv)
            tv += [(q[0] - s / 2, q[1], q[2] - s * 0.3), (q[0] + s / 2, q[1], q[2] - s * 0.3), (q[0], q[1] + 0.002, q[2] + s * 0.6)]
            tc.append([n0, n0 + 1, n0 + 2])
    lamina(p, tv, tc, TINTA, luz, normal_up=0.2)
    # 5. Rollo tumbado detrás, encima del borde de atrás del mapa, con la cinta roja y la espiral en las puntas.
    r = 0.058
    eje = Vector((math.cos(math.radians(-8.0)), 0.0, math.sin(math.radians(-8.0))))
    c = Vector((0.1, y_cima + r + 0.016, 0.16))
    a, b = c - eje * 0.28, c + eje * 0.28
    p.sweep([tuple(a), tuple(c - eje * 0.1), tuple(c + eje * 0.1), tuple(b)], [r * 0.97, r, r, r * 0.98], PERGAMINO, segments=10)
    for (punta, s) in ((a, -1.0), (b, 1.0)):
        d = punta + eje * (s * 0.003)
        lado = eje.cross(ARRIBA).normalized()
        anillo = [tuple(d + (ARRIBA * math.cos(2 * math.pi * k / 8) + lado * math.sin(2 * math.pi * k / 8)) * r * 0.78) for k in range(8)]
        lamina(p, anillo, [list(range(8))], TINTA, tuple(punta - eje * s * 0.3), normal_up=0.0)
    cinta_c = c + eje * 0.06
    p.sweep([tuple(cinta_c - eje * 0.032), tuple(cinta_c + eje * 0.032)], [r + 0.008, r + 0.008], CINTA, segments=10, caps=False)
    frente = Vector((-eje.z, 0.0, eje.x))
    if frente.z > 0:
        frente = -frente
    nudo = cinta_c + frente * (r + 0.01) + ARRIBA * 0.012
    casco(p, [tuple(nudo + eje * sx * 0.03 + ARRIBA * sy * 0.02 + frente * sz * 0.015) for sx in (-1, 1) for sy in (-1, 1) for sz in (-0.4, 1)],
          CINTA, liso=True)
    for s in (-1.0, 1.0):
        q0 = nudo + eje * (s * 0.012) - ARRIBA * 0.01
        cola = [tuple(q0 - eje * 0.012), tuple(q0 + eje * 0.012), tuple(q0 + eje * (s * 0.03) + frente * 0.02 - ARRIBA * 0.085),
                tuple(q0 + eje * (s * 0.005) + frente * 0.02 - ARRIBA * 0.075)]
        lamina(p, cola, [[0, 1, 2, 3]], CINTA, tuple(nudo - frente * 0.3), normal_up=0.0)
    # 6. Musgo en la cima por la izquierda y detrás, que baja por el costado izquierdo: una costra de 2 cm que sigue
    #    la piedra (puntos de la superficie y los mismos sacados hacia fuera).
    pts_m = []
    for (x, z) in ((-0.44, -0.08), (-0.3, 0.02), (-0.36, 0.2), (-0.2, 0.26), (-0.44, 0.3), (-0.27, 0.14)):
        q = pega((x, y_cima + 0.5, z), (0.0, -1.0, 0.0), sale=0.0)
        if q is not None:
            pts_m += [q, pega((x, y_cima + 0.5, z), (0.0, -1.0, 0.0), sale=0.022 + 0.012 * rng.random())]
    for (y, z) in ((y_cima - 0.1, 0.0), (y_cima - 0.16, 0.18), (y_cima - 0.08, 0.28)):
        q = pega((-1.0, y, z), (1.0, 0.0, 0.0), sale=0.0)
        if q is not None:
            pts_m += [q, pega((-1.0, y, z), (1.0, 0.0, 0.0), sale=0.02)]
    casco(p, [q for q in pts_m if q is not None], MUSGO, liso=True)
    fleco(p, (-0.53, y_cima - 0.13, 0.02), (-0.53, y_cima - 0.16, 0.24), (-1.0, 0.0), 76, cuantos=2, largo=(0.05, 0.11))
    centro_mapa = pega((0.0, y_cima + 0.5, -0.08), (0.0, -1.0, 0.0), sale=0.0)
    ENCAJE.append(f"Roca_Mapa: cima de la peña en y ≈ {y_cima:.2f}; el mapa apoya con su centro en "
                  f"({centro_mapa[0]:.3f}, {centro_mapa[1]:.3f}, {centro_mapa[2]:.3f}), de x −0,30 a 0,26, y cuelga por delante "
                  f"hasta y ≈ {y_cima - 0.21:.2f}; el rollo, centrado en ({c.x:.3f}, {c.y:.3f}, {c.z:.3f})")
    return p


# ================================================================ Piezas y exportación

PIEZAS = [lambda n=n: losa(n) for n in LOSAS] + [muro_bajo_a, muro_bajo_b, muro_bajo_c, sillar_suelto_a, sillar_suelto_b, mojon_roto,
                                                  banqueta, roca_mapa, guijarro_a, guijarro_b, guijarro_c]

for hacer in PIEZAS:
    hacer()

for linea in ENCAJE:
    print("[encaje] " + linea)

for _p in pieces:
    _cuenta = {}
    for _f in _p.bm.faces:
        _cuenta[_p.mats[_f.material_index]] = _cuenta.get(_p.mats[_f.material_index], 0) + len(_f.verts) - 2
    print(f"[reparto] {_p.name}: " + ", ".join(f"{k} {v}" for k, v in _cuenta.items()))

termina(collection_name="SenderoPiedra", view="sur", fondo=srgb(108, 116, 52))


# ---------------------------------------------------------------- vistas previas de todas las piezas
#
# Con SENDERO_VISTAS=<carpeta>: cada pieza sobre un suelo de tierra (losas, guijarros) o de hierba, en las vistas
# «sur» (la cámara del juego) y «este» (desde el sureste, como la pintura mira el mojón y el puesto de Mora).

TIERRA, HIERBA = srgb(150, 108, 80), srgb(96, 112, 46)
VISTAS_EXTRA = {
    # nombre → ([(pieza, (x, y, z), giro)], vistas, suelo)
    "Losas": ([(n, (-1.7 + 0.85 * i, 0.0, 0.0), 0.0) for i, n in enumerate(LOSAS)], ("sur", "cenital"), TIERRA),
    "Guijarros": ([("Guijarro_A", (-0.3, 0.0, 0.0), 0.0), ("Guijarro_B", (0.0, 0.0, 0.0), 0.0), ("Guijarro_C", (0.3, 0.0, 0.0), 0.0)],
                  ("sur",), TIERRA),
    "Puesto": ([("Roca_Mapa", (0.0, 0.0, 0.0), 0.0), ("Banqueta", (-0.78, 0.0, -0.32), -30.0)], ("sur", "este"), HIERBA),
    "Muros": ([("Muro_Bajo_A", (-1.9, 0.0, 0.0), 0.0), ("Muro_Bajo_B", (2.0, 0.0, 0.0), 0.0)], ("sur",), HIERBA),
}
VISTAS_PIEZA = {"Mojon_Roto": ("sur", "este", "iso", "bajo"), "Muro_Bajo_A": ("sur", "este", "iso"), "Roca_Mapa": ("sur", "este", "iso"),
                "Muro_Bajo_C": ("sur", "este", "iso")}
VISTAS_PIEZA.update({n: ("sur", "cenital") for n in LOSAS})


def vistas_sendero(carpeta, solo=None):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.view_settings.view_transform = "Standard"
    shading = scene.display.shading
    shading.light = "STUDIO"
    try:
        shading.studio_light = "paint.sl"
    except TypeError:
        pass
    shading.color_type = "MATERIAL"
    shading.show_object_outline = True
    shading.show_cavity = True
    shading.cavity_type = "WORLD"
    shading.show_shadows = True
    shading.shadow_intensity = 0.35
    shading.show_backface_culling = True
    scene.render.resolution_x, scene.render.resolution_y = 1100, 800
    datos = bpy.data.cameras.new("VistaSendero")
    datos.type = "ORTHO"
    datos.clip_end = 500
    cam = bpy.data.objects.new("VistaSendero", datos)
    scene.collection.objects.link(cam)
    scene.camera = cam
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Fondo")
    # Suelo: lámina grande en y = 0 que tapa lo enterrado.
    suelo_mat = bpy.data.materials.new("_suelo")
    malla = bpy.data.meshes.new("_suelo")
    malla.from_pydata([(-60.0, -60.0, 0.0), (60.0, -60.0, 0.0), (60.0, 60.0, 0.0), (-60.0, 60.0, 0.0)], [], [(0, 1, 2, 3)])
    malla.materials.append(suelo_mat)
    suelo = bpy.data.objects.new("_suelo", malla)
    scene.collection.objects.link(suelo)
    # El sello del mojón, solo para la vista.
    MATERIALS["_SelloVista"] = (0.95, 0.93, 0.88)
    sm = bpy.data.materials.new("_SelloVista")
    sm.diffuse_color = (0.95, 0.93, 0.88, 1.0)
    q = sello_vista()
    m = bpy.data.meshes.new("_Sello")
    q.bm.to_mesh(m)
    q.bm.free()
    m.materials.append(sm)
    for nombre in ("nrm", "has_nrm"):
        capa = m.attributes.get(nombre)
        if capa is not None:
            m.attributes.remove(capa)
    sello = bpy.data.objects.new("_Sello", m)
    scene.collection.objects.link(sello)
    coleccion = bpy.data.collections["SenderoPiedra"]
    objetos = {o.name: o for o in coleccion.objects}

    trabajos = []
    for nombre, o in objetos.items():
        familia = nombre.split("_")[0]
        fondo = TIERRA if familia in ("Losa", "Guijarro") else HIERBA
        trabajos.append((nombre, [(nombre, (0.0, 0.0, 0.0), 0.0)], VISTAS_PIEZA.get(nombre, ("sur", "este")), fondo))
    for nombre, (lista, vistas, fondo) in VISTAS_EXTRA.items():
        trabajos.append((nombre, lista, vistas, fondo))
    for (nombre, lista, vistas, fondo) in trabajos:
        if solo and nombre not in solo:
            continue
        mostrar = []
        for o in objetos.values():
            o.hide_render = True
        for (pn, (x, y, z), giro) in lista:
            o = objetos[pn]
            o.hide_render = False
            o.location = U(x, y, z)
            o.rotation_euler = (0.0, 0.0, -math.radians(giro))
            mostrar.append(o)
        con_sello = any(o.name == "Mojon_Roto" for o in mostrar)
        sello.hide_render = not con_sello
        if con_sello:
            sello.location = objetos["Mojon_Roto"].location
            sello.rotation_euler = objetos["Mojon_Roto"].rotation_euler
        suelo_mat.diffuse_color = (*fondo, 1.0)
        scene.world.color = fondo
        bpy.context.view_layer.update()
        for vista in vistas:
            azimut, elevacion = (math.radians(v) for v in VIEWS[vista])
            cam.rotation_euler = (math.radians(90) - elevacion, 0, math.radians(180) - azimut)
            bpy.context.view_layer.update()
            giro = cam.matrix_world.to_3x3()
            derecha, arriba, atras = giro @ Vector((1, 0, 0)), giro @ Vector((0, 1, 0)), giro @ Vector((0, 0, 1))
            esquinas = [o.matrix_world @ Vector(c) for o in mostrar for c in o.bound_box]
            # Lo enterrado no cuenta para encuadrar.
            esquinas = [Vector((c.x, c.y, max(c.z, 0.0))) for c in esquinas]
            centro = sum(esquinas, Vector()) / len(esquinas)
            us = [(c - centro).dot(derecha) for c in esquinas]
            vs = [(c - centro).dot(arriba) for c in esquinas]
            cam.location = centro + derecha * ((min(us) + max(us)) / 2) + arriba * ((min(vs) + max(vs)) / 2) + atras * 100
            aspecto = scene.render.resolution_x / scene.render.resolution_y
            datos.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * aspecto, 0.3) * 1.12
            scene.render.filepath = os.path.join(carpeta, f"{nombre.lower()}_{vista}.png")
            bpy.ops.render.render(write_still=True)
            print(f"[vista] {scene.render.filepath}")


if os.environ.get("SENDERO_VISTAS"):
    vistas_sendero(os.environ["SENDERO_VISTAS"], [n for n in os.environ.get("SENDERO_VISTAS_SOLO", "").split(",") if n] or None)
