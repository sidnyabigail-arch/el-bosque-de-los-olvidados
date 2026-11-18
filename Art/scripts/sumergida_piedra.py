"""Kit «piedra» de la Aldea Sumergida (El bosque de los olvidados, C07) → Sumergida_Piedra.fbx.

Catálogo: §4.3 de Art/AldeaSumergida/PLANO-SUMERGIDA.md. Referencia: la pintura
Art/Regions/conceptos-v1/04-aldea-sumergida.png y sus recortes de Art/AldeaSumergida/referencia/.

    ~/blender/blender --background --factory-startup --python Art/scripts/sumergida_piedra.py -- \
        Art/AldeaSumergida/piedra_v1.blend Art/AldeaSumergida/fbx/Sumergida_Piedra.fbx \
        Art/AldeaSumergida/vistas/<pieza>_<vista>.png "<Prefijo>" <vista>

Piezas: Muelle, Refugio_Terrazas, Refugio_Escaleras, Plataforma_Compuerta, Escalera_Risco (las cinco en las
coordenadas del mundo del plano: el constructor las pone en (0, 0, 0) sin giro) y Arco_Ruina_Oeste,
Acueducto_A, Acueducto_B, Bloque_Suelto_A y Bloque_Suelto_B (sueltas, con su origen y el frente hacia −z).

Cómo está hecho:
- Los contornos y las escaleras se leen del plano (SandboxBuilder.SumergidaPlano.cs, con sumergida_plano.py)
  cada vez que se exporta: si el plano cambia, basta volver a ejecutar el kit. Si no se puede leer, se usa la
  copia que hay más abajo.
- El suelo pisable va exactamente a la altura del plano y dentro de su contorno: la colisión sale del plano.
  Lo que sobresale (norays, murete, machones) va en la franja del borde que el gato no alcanza.
- Los sillares que se ven sueltos van modelados uno a uno (`sillar`, `prisma`, `dovela`), cada uno con su
  chaflán, su largo, su saliente y su tono. Los paños que no ve la cámara del juego (mira al norte) son lisos.
- El verde (musgo, hierbas, hiedra) son almohadillas bajas y láminas de una cara con normales «de bola»: sus
  materiales se dibujan por las dos caras.

Con SUMERGIDA_CARAS=1 la vista previa descarta las caras traseras (una normal del revés se ve como un hueco).
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sumergida_base import *  # noqa: E402,F401,F403

# Clave nueva (color de vista previa; en Unity: piedra mate de una cara, sin brillo).
# - PiedraAldeaAzul: los sillares gris azulado que rematan los machones del muelle (norays) y algunos dados.
MATERIALS.update({
    "PiedraAldeaAzul": (0.36, 0.42, 0.52),
})

P, PC, PO, PA = "PiedraAldea", "PiedraAldeaClara", "PiedraAldeaOscura", "PiedraAldeaAzul"
MUSGO, HIEDRA, HIEDRA_CLARA = "MusgoAldea", "HiedraAldea", "HiedraAldeaClara"
ROCA, ROCA_CLARA = "RiscoAldea", "RiscoAldeaClaro"

HILADA = 0.27          # alto de una hilada de sillares
CONTRAHUELLA = 0.12    # ningún peldaño pisable sube más


# ================================================================ Plano
#
# Copia de lo que este kit usa del plano (metros del mundo), por si no se puede leer el constructor.
# Pasarelas: nombre → (ancho, [(x, altura, z), ...]). Plataformas: nombre → (altura, [(x, z), ...]).

COPIA_CAMINOS = {
    "Pasarela del oeste": (2.0, [(-14.929, 0.6, -3.402), (-12.465, 0.6, -5.670), (-10.477, 0.6, -7.711), (-8.565, 0.6, -9.804),
                                 (-7.306, 0.66, -11.296), (-6.680, 0.78, -12.183), (-6.050, 0.78, -12.868)]),
    "Embarcadero": (2.2, [(-1.210, 0.78, -14.887), (0.266, 0.78, -14.138), (0.864, 0.6, -13.892), (1.769, 0.6, -13.495),
                          (2.485, 0.6, -13.328)]),
    "Pasarela del mercader": (1.6, [(-0.256, 0.78, -12.596), (-0.162, 0.78, -11.556), (-0.297, 0.7, -10.097), (-0.472, 0.7, -8.241),
                                    (-0.649, 0.7, -7.088)]),
    "Pasarela de la compuerta": (1.6, [(5.817, 1.05, -0.722), (6.522, 1.05, -1.130), (7.309, 1.05, -2.022), (6.999, 1.05, -2.901)]),
    "Subida al risco": (1.3, [(9.060, 2.0, 8.419), (10.398, 2.0, 8.611), (10.599, 2.47, 6.900), (9.249, 3.87, 1.999),
                              (9.400, 4.3, 0.448), (9.569, 4.3, -0.252)]),
    "Escalera del risco": (1.5, [(11.499, 4.3, -1.371), (11.432, 4.3, -0.877), (11.287, 4.74, 0.191), (10.859, 5.15, 1.132),
                                 (11.709, 5.66, 2.102), (12.504, 6.17, 3.123), (12.998, 6.57, 3.946), (13.709, 7.04, 4.891),
                                 (14.457, 7.57, 6.008), (15.199, 8.06, 6.994), (15.950, 8.57, 7.966)]),
    "Senda de la orilla": (1.6, [(-14.193, 0.6, -4.078), (-15.707, 0.75, -1.155), (-15.254, 0.95, 1.337), (-14.124, 1.2, 3.869),
                                 (-13.060, 1.5, 5.281), (-12.643, 1.75, 6.301), (-12.206, 1.75, 6.404)]),
    "Rellano del refugio": (1.6, [(-12.643, 1.75, 6.301), (-11.258, 1.75, 6.625), (-9.700, 1.75, 7.048)]),
    "Escalera de la terraza": (1.5, [(-10.730, 1.75, 7.152), (-10.731, 1.75, 7.552), (-10.730, 2.3, 9.752), (-10.730, 2.3, 10.203)]),
}
COPIA_AREAS = {
    "Muelle": (0.78, [(-6.799, -12.114), (-2.888, -11.345), (-0.130, -11.345), (0.345, -14.072), (-0.352, -16.000),
                      (-2.706, -16.899), (-3.466, -16.468), (-6.344, -14.726), (-7.552, -13.475)]),
    "Rellano de la compuerta": (4.3, [(7.884, -2.150), (13.151, -5.187), (14.640, -2.606), (9.374, 0.432)]),
    "Desembarco de la compuerta": (1.05, [(6.607, -2.461), (7.311, -2.303), (7.918, -3.750), (6.873, -5.910), (6.475, -4.261)]),
    "Plataforma de la compuerta": (1.05, [(7.918, -3.750), (9.086, -3.328), (10.020, -4.887), (7.857, -6.513), (6.873, -5.910)]),
    "Huerto del refugio": (1.75, [(-10.200, 6.999), (-9.981, 9.890), (-8.688, 10.219), (-6.496, 11.292), (-6.321, 8.496)]),
    "Terraza del refugio": (2.3, [(-13.230, 10.398), (-13.864, 12.080), (-13.248, 14.710), (-7.551, 16.009), (-6.496, 11.292),
                                  (-8.688, 10.221), (-10.290, 9.810), (-11.198, 9.693)]),
    "Terraza del relojero": (2.0, [(6.731, 6.678), (9.702, 7.094), (9.562, 8.087), (6.591, 7.669)]),
    "Costado del relojero": (2.0, [(8.572, 7.947), (9.562, 8.087), (9.172, 10.862), (8.181, 10.720)]),
}


def _lee_plano():
    """Pasarelas y plataformas del plano en metros del mundo; si falla la lectura, la copia del kit."""
    try:
        import sumergida_plano as sp
        pasarelas, plataformas = sp.lee()
        caminos = {n: (ancho, [sp.mundo(*q) for q in pts]) for (n, _c, ancho, pts) in pasarelas}
        areas = {}
        for (n, _c, alto, pts) in plataformas:
            mundo = [sp.mundo(q[0], q[1], alto) for q in pts]
            areas[n] = (alto, [(m[0], m[2]) for m in mundo])
        falta = [n for n in list(COPIA_CAMINOS) + list(COPIA_AREAS) if n not in caminos and n not in areas]
        if falta:
            raise ValueError("faltan en el plano: " + ", ".join(falta))
    except Exception as error:  # noqa: BLE001
        print(f"[piedra] AVISO: no se pudo leer el plano ({error}); se usa la copia del kit")
        return COPIA_CAMINOS, COPIA_AREAS
    # Aviso de lo que cambió respecto a la copia (solo informa: manda el plano).
    for n, (_a, pts) in COPIA_CAMINOS.items():
        nuevo = caminos[n][1]
        if len(nuevo) != len(pts) or any(abs(a - b) > 0.02 for q, r in zip(nuevo, pts) for a, b in zip(q, r)):
            print(f"[piedra] el plano cambió «{n}» respecto a la copia del kit: se usa el plano")
    for n, (_h, pts) in COPIA_AREAS.items():
        nuevo = areas[n][1]
        if abs(areas[n][0] - _h) > 1e-3 or len(nuevo) != len(pts) or any(abs(a - b) > 0.02 for q, r in zip(nuevo, pts) for a, b in zip(q, r)):
            print(f"[piedra] el plano cambió «{n}» respecto a la copia del kit: se usa el plano")
    return caminos, areas


CAMINOS, AREAS = _lee_plano()


def _muestras(pts, paso=0.25):
    out = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, math.ceil(math.dist(a, b) / paso))
        out += [tuple(a[i] + (b[i] - a[i]) * k / n for i in range(3)) for k in range(n)]
    out.append(tuple(pts[-1]))
    return out


_MUESTRAS = {n: _muestras(pts) for n, (_a, pts) in CAMINOS.items()}


def cubierto(x, z, y, excepto=(), margen=0.0, tolerancia=0.4):
    """¿Hay otra superficie pisable del plano en ese punto, a una altura parecida? (Como SCovered del
    constructor: por ahí no hay baranda y pasa el gato, así que no se pone nada que estorbe.)"""
    for n, (ancho, _pts) in CAMINOS.items():
        if n in excepto:
            continue
        mejor, alto = 1e9, 0.0
        for q in _MUESTRAS[n]:
            d = (q[0] - x) ** 2 + (q[2] - z) ** 2
            if d < mejor:
                mejor, alto = d, q[1]
        if math.sqrt(mejor) < ancho / 2 + margen and abs(alto - y) < tolerancia:
            return True
    for n, (alto, poli) in AREAS.items():
        if n not in excepto and abs(alto - y) < tolerancia and dentro(poli, x, z):
            return True
    return False


# ================================================================ Geometría en planta (x, z)


def area2(poli):
    return sum(poli[i][0] * poli[(i + 1) % len(poli)][1] - poli[(i + 1) % len(poli)][0] * poli[i][1] for i in range(len(poli)))


def antihorario(poli):
    """El polígono en sentido antihorario (x a la derecha, z hacia el fondo): el interior queda a la izquierda."""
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


def dentro(poli, x, z):
    hay = False
    j = len(poli) - 1
    for i in range(len(poli)):
        (xi, zi), (xj, zj) = poli[i], poli[j]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi:
            hay = not hay
        j = i
    return hay


def dist_segmento(x, z, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / max(dx * dx + dz * dz, 1e-12)))
    return math.hypot(x - a[0] - dx * t, z - a[1] - dz * t)


def unidad(a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    largo = math.hypot(dx, dz) or 1.0
    return (dx / largo, dz / largo), largo


def cerca(poli, punto):
    """Índice del vértice del polígono más próximo a un punto de referencia."""
    return min(range(len(poli)), key=lambda i: math.hypot(poli[i][0] - punto[0], poli[i][1] - punto[1]))


# ================================================================ Sillares
#
# `casco`, `_aristas`, `_esquinas` y `sillar` vienen de jardin_arquitectura.py (allí `bloque`), con esquinas
# movidas al azar; `prisma` y `dovela` son de este kit.


def _dir(p, d):
    """Dirección local de la pieza → vector de Blender (con el giro de la pila)."""
    v = Vector(U(*p.T(d))) - Vector(U(*p.T((0.0, 0.0, 0.0))))
    return v.normalized() if v.length > 1e-12 else None


def casco(p, puntos, mat, sin=(), liso=False):
    """Pieza convexa a partir de sus puntos, con las normales comprobadas. `sin` son direcciones locales: las
    caras que miran hacia ellas no se crean (apoyos y contactos enterrados)."""
    verts = [p.bm.verts.new(U(*p.T(q))) for q in puntos]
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


def cara(p, pts, mat, hacia, liso=False):
    """Cara plana suelta que mira hacia `hacia` (dirección local). Vale para contornos cóncavos."""
    vs = [p.bm.verts.new(U(*p.T(q))) for q in pts]
    try:
        f = p.bm.faces.new(vs)
    except ValueError:
        return None
    f.normal_update()
    d = _dir(p, hacia)
    if d is not None and f.normal.dot(d) < 0.0:
        f.normal_flip()
    f.material_index = p.slot(mat)
    f.smooth = liso
    return f


def _aristas(spec, caras):
    """Aristas con chaflán. `caras` son las letras de las seis caras, por ejes: ((−, +), (−, +), (−, +)).
    `spec`: "todo", una letra (las cuatro aristas de esa cara), dos letras (una arista) o "vertical"."""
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
    """Puntos de un bloque de seis caras con chaflán en las aristas que diga `bisel(eje_i, signo_i, eje_j, signo_j)`.
    `f(s, m)` da el punto de la esquina s = (±1, ±1, ±1) metido hacia dentro en los ejes con m = 1."""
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


# Caras de un sillar recto: Oeste, Este, aBajo, Arriba, Sur, Norte (en el marco de una pared: O = donde
# empieza, S = la cara vista, N = la de dentro).
_CAJA = (("O", "E"), ("B", "A"), ("S", "N"))
_DIR_CAJA = {"O": (-1, 0, 0), "E": (1, 0, 0), "B": (0, -1, 0), "A": (0, 1, 0), "S": (0, 0, -1), "N": (0, 0, 1)}


def sillar(p, x0, x1, y0, y1, z0, z1, mat, b=0.03, bisel=("A", "vertical"), sin=("B",), azar=0.0, semilla=0):
    """Sillar: caja con chaflán `b` en las aristas `bisel` (ver `_aristas`; letras O E B A S N) y sin las
    caras `sin`. Con `azar` las esquinas se mueven un poco: ninguna piedra sale a escuadra."""
    lim = ((min(x0, x1), max(x0, x1)), (min(y0, y1), max(y0, y1)), (min(z0, z1), max(z0, z1)))
    b = min(b, 0.4 * min(lim[i][1] - lim[i][0] for i in range(3)))
    ar = _aristas(bisel, _CAJA) if bisel else set()
    rng = random.Random(semilla * 7919 + 31)
    quietas = set(sin)
    mov = {}
    for sa in (-1, 1):
        for sb in (-1, 1):
            for sc in (-1, 1):
                d = [rng.uniform(-azar, azar) for _ in range(3)]
                # Las caras que se quitan (apoyos) quedan planas para poder reconocerlas.
                for i, s in enumerate((sa, sb, sc)):
                    if _CAJA[i][(s + 1) // 2] in quietas:
                        d[i] = 0.0
                mov[(sa, sb, sc)] = d

    def f(s, m):
        return tuple(lim[i][(s[i] + 1) // 2] - s[i] * b * m[i] + mov[s][i] for i in range(3))

    def bis(i, si, j, sj):
        return (_CAJA[i][(si + 1) // 2] + _CAJA[j][(sj + 1) // 2]) in ar

    return casco(p, _esquinas(f, bis), mat, sin=[_DIR_CAJA[c] for c in sin])


def prisma(p, poli, y0, y1, mat, b=0.03, sin=((0, -1, 0),), abajo=0.0):
    """Sillar de planta cualquiera (convexa): prisma del polígono [(x, z)] entre y0 e y1 con chaflán `b` en el
    contorno de arriba (y `abajo` en el de abajo). Para piedras de esquina, losas, cuñas y peldaños."""
    poli = antihorario(poli)
    if abs(area2(poli)) < 1e-4:
        return []
    b = min(b, 0.4 * (y1 - y0))
    alto = meter(poli, b)
    if area2(alto) <= 0.08 * area2(poli):
        alto, b = poli, 0.0
    pts = [(x, y1 - b, z) for (x, z) in poli] + [(x, y1, z) for (x, z) in alto]
    if abajo > 0.0:
        pts += [(x, y0 + abajo, z) for (x, z) in poli] + [(x, y0, z) for (x, z) in meter(poli, abajo)]
    else:
        pts += [(x, y0, z) for (x, z) in poli]
    return casco(p, pts, mat, sin=sin)


def dovela(p, cx, cy, r0, r1, a0, a1, z0, z1, mat, b=0.025, sin=((0, 0, 1),)):
    """Dovela de un arco de frente (en el plano x–y, con el fondo hacia +z): cuña entre los radios r0–r1 y
    los ángulos a0–a1 (grados desde +x hacia +y) con chaflán en el contorno de la cara vista (z0)."""
    A0, A1 = math.radians(a0), math.radians(a1)

    def pt(r, a, z):
        return (cx + r * math.cos(a), cy + r * math.sin(a), z)

    b = min(b, 0.3 * (r1 - r0), 0.3 * r0 * abs(A1 - A0))
    d0, d1 = b / max(r0, 1e-3), b / max(r1, 1e-3)
    pts = [pt(r0 + b, A0 + d0, z0), pt(r1 - b, A0 + d1, z0), pt(r1 - b, A1 - d1, z0), pt(r0 + b, A1 - d0, z0)]
    for z in (z0 + b, z1):
        pts += [pt(r0, A0, z), pt(r1, A0, z), pt(r1, A1, z), pt(r0, A1, z)]
    return casco(p, pts, mat, sin=sin)


# ================================================================ Verde: musgo, hierbas y hiedra


def cojin(p, centro, rx, rz, alto, semilla, mat=MUSGO, lados=6):
    """Cojín bajo de musgo: casco de un anillo irregular y su cima, sin cara de abajo (≈ 16 triángulos)."""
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


def fleco(p, a, b, fuera, semilla, largo=(0.12, 0.3), ancho=0.11, mat=MUSGO, cuantos=None, sale=0.03):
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
        pts = [c - eje * w + ARRIBA * 0.02, c + eje * w + ARRIBA * 0.02, c + eje * (w * 0.6) - ARRIBA * (cae * 0.55) + f * 0.012,
               c + eje * (rng.uniform(-0.3, 0.3) * w) - ARRIBA * cae + f * 0.02, c - eje * (w * 0.6) - ARRIBA * (cae * 0.5) + f * 0.012]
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


def colgante(p, base, fuera, largo, semilla, mat=HIEDRA_CLARA, mat2=HIEDRA, tam=0.16, ancho=0.09, clara=0.7):
    """Hierba que cuelga por un muro desde `base` (x, y, z): hojas a un lado y a otro, más pequeñas hacia abajo."""
    rng = random.Random(semilla * 97 + 29)
    f = Vector((fuera[0], 0.0, fuera[1])).normalized()
    lado = Vector((-f.z, 0.0, f.x))
    c = Vector(base) + f * 0.04
    luz = tuple(Vector(base) - f * 0.7 - ARRIBA * (largo * 0.5))
    n = max(3, int(largo / 0.075))
    x = 0.0
    for i in range(n):
        t = (i + 0.5) / n
        x += rng.uniform(-0.035, 0.035)
        o = c - ARRIBA * (largo * t) + lado * (x + (ancho if i % 2 else -ancho) * rng.uniform(0.5, 1.0)) + f * rng.uniform(0.0, 0.03)
        s = tam * rng.uniform(0.75, 1.25) * (1.0 - 0.3 * t)
        giro = rng.uniform(-0.5, 0.5) + (-0.9 if i % 2 else math.pi + 0.9)
        u = lado * math.cos(giro) + ARRIBA * math.sin(giro)
        v = f.cross(u)
        _hoja(p, o, u, v, s, mat if rng.random() < clara else mat2, luz, fuera=f, alza=0.25)


def mata_hiedra(p, centro, fuera, radio, semilla, hojas=9, mat=HIEDRA, mat2=HIEDRA_CLARA, tam=0.15, clara=0.6, cae=0.0):
    """Mata de hiedra pegada a un muro que mira a `fuera` (x, y, z): almohadilla oscura (para que no se vea la
    piedra entre las hojas) y hojas sueltas encima; con `cae`, una hilera que cuelga por debajo."""
    rng = random.Random(semilla * 37 + 3)
    c = Vector(centro)
    f = Vector(fuera).normalized()
    lado = f.cross(ARRIBA)
    lado = lado.normalized() if lado.length > 1e-4 else Vector((1.0, 0.0, 0.0))
    sube = lado.cross(f).normalized()
    if sube.y < 0.0:
        sube = -sube
    pts = []
    for i in range(6):
        a = 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / 6
        k = rng.uniform(0.75, 1.05)
        pts.append(tuple(c + lado * (radio * k * math.cos(a)) + sube * (radio * k * math.sin(a)) - f * 0.03))
    pts.append(tuple(c + f * (radio * 0.3)))
    casco(p, pts, mat, sin=[tuple(-f)], liso=True)
    luz = tuple(c - f * 0.6)
    for i in range(hojas):
        a = rng.uniform(0.0, 2 * math.pi)
        r = radio * math.sqrt(rng.uniform(0.02, 1.25))
        o = c + lado * (r * math.cos(a)) + sube * (r * math.sin(a)) + f * (radio * 0.3 * max(0.0, 1.0 - r / radio) + rng.uniform(0.03, 0.07))
        giro = rng.uniform(0.0, 2 * math.pi)
        u = lado * math.cos(giro) + sube * math.sin(giro)
        _hoja(p, o, u, f.cross(u), tam * rng.uniform(0.8, 1.25), mat2 if rng.random() < clara else mat, luz, fuera=f, alza=0.2)
    if cae > 0.0 and abs(f.y) < 0.5:
        colgante(p, tuple(c - sube * (radio * 0.6)), (f.x, f.z), cae, semilla + 5, mat=mat2, mat2=mat, tam=tam * 0.9)


# ================================================================ Muros por hiladas (marco de una pared)


def hilada(p, x0, x1, y0, y1, semilla, z0=0.0, fondo=0.32, largo=(0.32, 0.58), mat=P, clara=0.12, sale=0.05, b=0.03,
           bisel=("S",), sin=("B", "N"), huecos=(), falta=0.0, azar=0.006, tonos=None, junta=0.008):
    """Hilada de sillares de x0 a x1 en el marco de la pared (cara vista en z0 mirando a −z): cada uno con su
    largo, su saliente (hasta `sale`) y su tono. `huecos` = [(xa, xb)] sin piedra; `falta` = parte de sillares
    que no están. Devuelve [(xa, xb, z de la cara vista)] de los puestos."""
    rng = random.Random(semilla * 9973 + 5)
    cortes = [x0]
    while cortes[-1] < x1 - 1e-6:
        cortes.append(cortes[-1] + rng.uniform(*largo))
    if len(cortes) > 2 and x1 - cortes[-2] < largo[0] * 0.6:
        cortes.pop(-2)
    cortes[-1] = x1
    puestos = []
    for i in range(len(cortes) - 1):
        tramos = [(cortes[i], cortes[i + 1])]
        for (ha, hb) in huecos:
            nuevos = []
            for (xa, xb) in tramos:
                if hb <= xa or ha >= xb:
                    nuevos.append((xa, xb))
                else:
                    if ha - xa > 0.1:
                        nuevos.append((xa, ha))
                    if xb - hb > 0.1:
                        nuevos.append((hb, xb))
            tramos = nuevos
        zf = z0 - rng.uniform(0.0, sale)
        tono = rng.random()
        quitar = rng.random() < falta
        for (xa, xb) in tramos:
            if quitar:
                continue
            m = (tonos or (lambda t: PC if t < clara else mat))(tono)
            sillar(p, xa + junta, xb - junta, y0, y1, zf, z0 + fondo, m, b=b, bisel=bisel(xa, xb) if callable(bisel) else bisel, sin=sin,
                   azar=azar, semilla=semilla * 131 + i)
            puestos.append((xa, xb, zf))
    return puestos


def hueco_arco(cx, r, ys, anillo, ya, yb):
    """Tramo (xa, xb) que un arco de medio punto (centro cx, radio r, arranque ys, dovelas de `anillo`) deja sin
    sillares en la hilada ya–yb, o None. El arranque debe caer en una junta de hiladas."""
    R = r + anillo
    if yb <= ys + 1e-6:
        return (cx - r, cx + r)
    if ya >= ys + R - 0.02:
        return None
    arriba = math.sqrt(max(R * R - (yb - ys) ** 2, 0.0))
    abajo = math.sqrt(max(r * r - max(ya - ys, 0.0) ** 2, 0.0))
    w = max(arriba, abajo + 0.03)
    return (cx - w, cx + w)


def arco_dovelas(p, cx, ys, r, anillo, z0, z1, semilla, n=9, mat=PC, clave=True, faltan=(), sale=0.05, b=0.025, sin=((0, 0, 1),)):
    """Arco de medio punto de `n` dovelas (centro cx, arranque ys, radio r) en el marco de la pared; la clave
    sobresale. `faltan` = índices de las dovelas caídas."""
    rng = random.Random(semilla * 577 + 11)
    paso = 180.0 / n
    for i in range(n):
        if i in faltan:
            continue
        es_clave = clave and i == n // 2
        ro = r + anillo + (0.05 if es_clave else rng.uniform(-0.02, 0.025))
        ri = r - (0.015 if es_clave else 0.0)
        zf = z0 - sale - (0.035 if es_clave else rng.uniform(0.0, 0.02))
        tono = mat if (es_clave or rng.random() < 0.7) else P
        dovela(p, cx, ys, ri, ro, i * paso + 0.5, (i + 1) * paso - 0.5, zf, z1, tono, b=b, sin=sin)


# ================================================================ Escaleras por un camino del plano


class Camino:
    """Eje de una escalera del plano: puntos (x, altura, z). Se recorre por su longitud en planta."""

    def __init__(self, pts, suave=0.45):
        self.P = [tuple(q) for q in pts]
        self.acum, self.rumbo = [0.0], []
        for a, b in zip(self.P, self.P[1:]):
            self.acum.append(self.acum[-1] + math.hypot(b[0] - a[0], b[2] - a[2]))
            self.rumbo.append(math.atan2(b[2] - a[2], b[0] - a[0]))
        for i in range(1, len(self.rumbo)):
            while self.rumbo[i] - self.rumbo[i - 1] > math.pi:
                self.rumbo[i] -= 2 * math.pi
            while self.rumbo[i] - self.rumbo[i - 1] < -math.pi:
                self.rumbo[i] += 2 * math.pi
        self.largo = self.acum[-1]
        self.suave = suave

    def _tramo(self, s):
        s = min(max(s, 0.0), self.largo)
        for i in range(len(self.acum) - 1):
            if s <= self.acum[i + 1] or i == len(self.acum) - 2:
                return i, (s - self.acum[i]) / max(self.acum[i + 1] - self.acum[i], 1e-9)
        return 0, 0.0

    def punto(self, s):
        """(x, altura, z) del eje en la longitud s; fuera de los extremos sigue recto y llano."""
        i, f = self._tramo(s)
        a, b = self.P[i], self.P[i + 1]
        q = [a[k] + (b[k] - a[k]) * f for k in range(3)]
        extra = s - min(max(s, 0.0), self.largo)
        if abs(extra) > 1e-9:
            r = self.rumbo[i]
            q[0] += math.cos(r) * extra
            q[2] += math.sin(r) * extra
        return tuple(q)

    def altura(self, s):
        return self.punto(min(max(s, 0.0), self.largo))[1]

    def rumbo_en(self, s):
        """Rumbo (radianes) del corte transversal: gira poco a poco alrededor de cada quiebro del eje."""
        i, _f = self._tramo(s)
        a = self.rumbo[i]
        tramo = self.acum[i + 1] - self.acum[i]
        d0, d1 = s - self.acum[i], self.acum[i + 1] - s
        if i > 0:
            b = min(self.suave, 0.5 * tramo, 0.5 * (self.acum[i] - self.acum[i - 1]))
            if b > 1e-6 and d0 < b:
                return self.rumbo[i - 1] + (a - self.rumbo[i - 1]) * (0.5 + 0.5 * d0 / b)
        if i < len(self.rumbo) - 1:
            b = min(self.suave, 0.5 * tramo, 0.5 * (self.acum[i + 2] - self.acum[i + 1]))
            if b > 1e-6 and d1 < b:
                return a + (self.rumbo[i + 1] - a) * (0.5 * (1.0 - d1 / b))
        return a

    def lado(self, s, o):
        """Punto (x, z) a `o` metros a la izquierda del eje (negativo, a la derecha) en la longitud s."""
        x, _y, z = self.punto(s)
        r = self.rumbo_en(s)
        return (x - math.sin(r) * o, z + math.cos(r) * o)

    def s_altura(self, h):
        """Longitud en la que el eje pasa por la altura h (la primera vez)."""
        for i, (a, b) in enumerate(zip(self.P, self.P[1:])):
            if (a[1] - h) * (b[1] - h) <= 0.0 and abs(b[1] - a[1]) > 1e-9:
                return self.acum[i] + (self.acum[i + 1] - self.acum[i]) * (h - a[1]) / (b[1] - a[1])
        return 0.0 if h <= self.P[0][1] else self.largo

    def dentro(self, x, z, medio):
        """¿Cae el punto dentro de la cinta de ancho 2·medio? Devuelve la altura del eje ahí, o None."""
        mejor, alto = 1e9, None
        for i, (a, b) in enumerate(zip(self.P, self.P[1:])):
            dx, dz = b[0] - a[0], b[2] - a[2]
            t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[2]) * dz) / max(dx * dx + dz * dz, 1e-12)))
            d = math.hypot(x - a[0] - dx * t, z - a[2] - dz * t)
            if d < mejor:
                mejor, alto = d, a[1] + (b[1] - a[1]) * t
        return alto if mejor <= medio else None


class Escalera:
    """Peldaños de 0,12 sobre un camino del plano. La rampa invisible del constructor une los puntos del eje:
    cada huella va a la altura de la rampa en su centro (la contrahuella k cae donde la rampa pasa por
    h0 + (k − ½)·c), así los pies del gato nunca quedan a más de 6 cm de la piedra."""

    def __init__(self, pts, contrahuella=CONTRAHUELLA, suave=0.45):
        self.cam = Camino(pts, suave)
        self.h0, self.h1 = pts[0][1], pts[-1][1]
        sube = self.h1 - self.h0
        self.n = max(1, math.ceil(abs(sube) / contrahuella - 1e-6))
        self.c = sube / self.n
        self.cortes = [self.cam.s_altura(self.h0 + (k - 0.5) * self.c) for k in range(1, self.n + 1)]

    def nivel(self, s):
        """Altura de la huella que hay en la longitud s."""
        return self.h0 + self.c * sum(1 for q in self.cortes if q <= s + 1e-9)

    def huellas(self):
        """[(s inicial, s final, altura)] de abajo arriba, incluidos los dos rellanos de los extremos."""
        bordes = [0.0] + self.cortes + [self.cam.largo]
        return [(bordes[k], bordes[k + 1], self.h0 + k * self.c) for k in range(self.n + 1) if bordes[k + 1] - bordes[k] > 1e-4]


def _corte(cam, s, izq, der):
    return cam.lado(s, izq), cam.lado(s, -der)


def peldanos(p, esc, medio, semilla, mat=PC, mat2=P, grueso=0.27, losas=(2, 3), sobra=0.06, solape=0.05, b=0.024, rebaja=0.004,
             largo_losa=0.6, salta=None):
    """Peldaños de una `Escalera`: cada huella en dos o tres losas con su chaflán y los cabos desiguales (hasta
    `sobra` más allá de `medio`). Las huellas largas (rellanos) se parten también a lo largo. Los dos rellanos
    de los extremos bajan `rebaja` para no coincidir con el suelo de la pieza vecina."""
    rng = random.Random(semilla * 613 + 17)
    cam = esc.cam
    huellas = esc.huellas()
    for k, (sa, sb, y) in enumerate(huellas):
        extremo = k == 0 or k == len(huellas) - 1
        y1 = y - (rebaja if extremo else 0.0)
        tramos = max(1, round((sb - sa) / largo_losa)) if (sb - sa) > largo_losa * 1.3 else 1
        wi, wd = medio + rng.uniform(0.0, sobra), medio + rng.uniform(0.0, sobra)
        partes = rng.randint(*losas)
        fr = [0.0] + sorted(rng.uniform(0.28, 0.72) if partes == 2 else (0.2 + 0.6 * (j + rng.uniform(0.25, 0.75)) / (partes - 1))
                            for j in range(partes - 1)) + [1.0]
        for j in range(tramos):
            s0 = sa + (sb - sa) * j / tramos
            s1 = sa + (sb - sa) * (j + 1) / tramos + (solape if (j == tramos - 1 and k < len(huellas) - 1) else 0.0)
            if salta is not None and salta((s0 + s1) / 2):
                continue
            (l0, r0), (l1, r1) = _corte(cam, s0, wi, wd), _corte(cam, s1, wi, wd)
            # En un giro cerrado los cortes se cruzan por el lado de dentro: la losa acaba en punta.
            rumbo = cam.rumbo_en((s0 + s1) / 2)
            t = (math.cos(rumbo), math.sin(rumbo))
            if (l1[0] - l0[0]) * t[0] + (l1[1] - l0[1]) * t[1] < 0.02:
                l0 = l1 = ((l0[0] + l1[0]) / 2, (l0[1] + l1[1]) / 2)
            if (r1[0] - r0[0]) * t[0] + (r1[1] - r0[1]) * t[1] < 0.02:
                r0 = r1 = ((r0[0] + r1[0]) / 2, (r0[1] + r1[1]) / 2)
            for m in range(len(fr) - 1):
                fa, fb = fr[m] + (0.004 if m else 0.0), fr[m + 1] - (0.004 if m < len(fr) - 2 else 0.0)
                quad = [tuple(l0[i] + (r0[i] - l0[i]) * fa for i in range(2)), tuple(l0[i] + (r0[i] - l0[i]) * fb for i in range(2)),
                        tuple(l1[i] + (r1[i] - l1[i]) * fb for i in range(2)), tuple(l1[i] + (r1[i] - l1[i]) * fa for i in range(2))]
                limpio = [q for n, q in enumerate(quad) if all(math.dist(q, w) > 1e-4 for w in quad[:n])]
                if len(limpio) < 3:
                    continue
                prisma(p, limpio, y1 - grueso, y1 - rng.uniform(0.0, 0.006) * (0 if extremo else 1), mat if rng.random() < 0.72 else mat2, b=b)


def dado(p, x, z, rumbo, y0, y1, largo, fondo, semilla, mat=P, b=0.03, azar=0.012, bisel=("todo",), sin=("B",)):
    """Sillar suelto con su centro en (x, z), girado al rumbo (radianes) de la escalera."""
    p.push(x, 0.0, z, yaw=math.degrees(-rumbo))
    sillar(p, -largo / 2, largo / 2, y0, y1, -fondo / 2, fondo / 2, mat, b=b, bisel=bisel, sin=sin, azar=azar, semilla=semilla)
    p.pop()


def vuelo_libre(esc, medio, propio, maximo=0.3):
    """Cuánto puede salirse el muro de una escalera más allá del borde de su cinta sin meterse en otra superficie
    pisable del plano: función (s, lado) → metros (0 … `maximo`)."""
    cam = esc.cam
    memo = {}

    def vuelo(s, lado):
        clave = (round(s, 2), lado)
        if clave not in memo:
            v = maximo
            while v > 1e-6 and pisable(*cam.lado(s, lado * (medio + v + 0.04)), 0.0, excepto=propio) is not None:
                v -= 0.1
            memo[clave] = max(v, 0.0)
        return memo[clave]

    return vuelo


def muretes(p, esc, medio, semilla, lados=(1, -1), cubre=0.7, alto=(0.14, 0.4), fondo=(0.26, 0.36), largo=(0.36, 0.62),
            evita=None, desde=0.0, hasta=None, mat=P, clara=0.3, hunde=0.16, vuelo=None):
    """Muretes de sillares desiguales a los lados de una escalera, escalonados con la pendiente. `cubre` = parte
    del largo con piedra; `evita(x, z, y)` deja sin sillar donde estorbaría. Con `vuelo(s, lado)` los sillares
    van sobre el muro del `macizo` (su cara de fuera a medio + vuelo); sin él, por fuera de la cinta.
    Devuelve [(x, z, y de arriba, lado)]."""
    rng = random.Random(semilla * 389 + 23)
    cam = esc.cam
    hasta = cam.largo if hasta is None else hasta
    puestos = []
    for lado in lados:
        s = desde + rng.uniform(0.0, 0.25)
        while s < hasta - 0.2:
            tramo = min(rng.uniform(*largo), hasta - s)
            if rng.random() > cubre or tramo < 0.2:
                s += tramo * rng.uniform(0.6, 1.3)
                continue
            f = rng.uniform(*fondo)
            sm = s + tramo / 2
            if vuelo is None:
                centro = medio + f / 2
            else:
                v = vuelo(sm, lado)
                f = min(f, v + 0.2)
                centro = medio + v - f / 2
            x, z = cam.lado(sm, lado * centro)
            y1 = esc.nivel(s + tramo) + rng.uniform(*alto)
            y0 = esc.nivel(s) - hunde
            if evita is None or not evita(x, z, y0 + hunde):
                tono = PC if rng.random() < clara else mat
                dado(p, x, z, cam.rumbo_en(sm) + rng.uniform(-0.06, 0.06), y0, y1, tramo - 0.015, f, semilla * 53 + len(puestos), mat=tono)
                puestos.append((x, z, y1, lado))
            s += tramo
    return puestos


def macizo(p, esc, medio, base_izq, base_der, semilla, paso=0.4, mat=P, tapas=(True, True), baja=0.14, lados=(1, -1),
           salta=None, vuelo=None):
    """Mampostería bajo los peldaños: muros lisos por los dos lados, desde debajo de las losas hasta la base
    (`base_izq(s)`, `base_der(s)` o un número), y los testeros de los extremos. La textura pone las juntas.
    Con `vuelo(s, lado)` el muro va ese tanto por fuera del borde de la cinta, con su cara de arriba."""
    cam = esc.cam
    n = max(1, math.ceil(cam.largo / paso))
    est = [cam.largo * i / n for i in range(n + 1)]

    def base(lado, s):
        v = base_izq if lado > 0 else base_der
        return v(s) if callable(v) else v

    def canto(lado, s):
        return medio + (vuelo(s, lado) if vuelo else 0.0)

    for lado in lados:
        for i in range(n):
            s0, s1 = est[i], est[i + 1]
            if salta is not None and salta((s0 + s1) / 2, lado):
                continue
            a, c = cam.lado(s0, lado * canto(lado, s0)), cam.lado(s1, lado * canto(lado, s1))
            ya, yc = cam.altura(s0) - baja, cam.altura(s1) - baja
            ba, bc = min(base(lado, s0), ya - 0.02), min(base(lado, s1), yc - 0.02)
            rumbo = cam.rumbo_en((s0 + s1) / 2)
            fuera = (-math.sin(rumbo) * lado, 0.0, math.cos(rumbo) * lado)
            cara(p, [(a[0], ba, a[1]), (c[0], bc, c[1]), (c[0], yc, c[1]), (a[0], ya, a[1])], mat, fuera)
            if vuelo and max(canto(lado, s0), canto(lado, s1)) > medio + 0.01:
                a2, c2 = cam.lado(s0, lado * (medio - 0.03)), cam.lado(s1, lado * (medio - 0.03))
                cara(p, [(a[0], ya, a[1]), (c[0], yc, c[1]), (c2[0], yc, c2[1]), (a2[0], ya, a2[1])], mat, (0.0, 1.0, 0.0))
    for extremo, s in ((0, 0.0), (1, cam.largo)):
        if not tapas[extremo]:
            continue
        a, c = cam.lado(s, canto(1, s)), cam.lado(s, -canto(-1, s))
        y = cam.altura(s) - baja
        rumbo = cam.rumbo_en(s)
        sentido = -1.0 if extremo == 0 else 1.0
        cara(p, [(a[0], min(base(1, s), y - 0.02), a[1]), (c[0], min(base(-1, s), y - 0.02), c[1]), (c[0], y, c[1]), (a[0], y, a[1])], mat,
             (math.cos(rumbo) * sentido, 0.0, math.sin(rumbo) * sentido))


def sillares_muro(p, esc, medio, lado, semilla, s0, s1, base, cubre=0.6, largo=(0.42, 0.7), sale=(0.03, 0.07), fondo=0.3, mat=P, clara=0.28,
                  baja=0.16, vuelo=None):
    """Sillares modelados en el muro de un lado de la escalera (el que se ve), por hiladas a cota fija, entre
    las longitudes s0 y s1 y desde la base hasta debajo de las losas."""
    rng = random.Random(semilla * 211 + 3)
    cam = esc.cam
    cuenta = 0
    j0 = math.floor(min(base(s) if callable(base) else base for s in (s0, (s0 + s1) / 2, s1)) / HILADA)
    j1 = math.ceil(cam.altura(s1) / HILADA)
    for j in range(j0, j1 + 1):
        ya, yb = j * HILADA, (j + 1) * HILADA
        s = s0 + rng.uniform(0.0, 0.3)
        while s < s1 - 0.15:
            tramo = min(rng.uniform(*largo), s1 - s)
            sm = s + tramo / 2
            tope = cam.altura(s) - baja
            suelo = base(sm) if callable(base) else base
            if yb <= tope + 0.02 and ya >= suelo - 0.05 and rng.random() < cubre and tramo > 0.2:
                d = rng.uniform(*sale) + (vuelo(sm, lado) if vuelo else 0.0)
                x, z = cam.lado(sm, lado * (medio + d - fondo / 2))
                # El sillar mira hacia fuera: su cara S es la vista.
                rumbo = cam.rumbo_en(sm) + (math.pi if lado > 0 else 0.0)
                p.push(x, 0.0, z, yaw=math.degrees(-rumbo))
                sillar(p, -tramo / 2 + 0.006, tramo / 2 - 0.006, ya + 0.004, yb - 0.004, -fondo / 2, fondo / 2, PC if rng.random() < clara else mat,
                       b=0.028, bisel=("S",), sin=("B", "N"), azar=0.006, semilla=semilla * 71 + cuenta)
                p.pop()
                cuenta += 1
            s += tramo
    return cuenta


# ================================================================ Rocas


def penasco(p, centro, tam, semilla, giro=0.0, mat=ROCA, inclina=None):
    """Peñasco facetado, como los pintados: cada esquina cortada por tres chaflanes grandes y distintos, la cima
    más estrecha que el pie e inclinada (`inclina` = pendiente en x y en z; si no, al azar). Casco de 24 puntos."""
    rng = random.Random(semilla * 977 + 13)
    hx, hy, hz = tam[0] / 2, tam[1] / 2, tam[2] / 2
    menor = min(tam)
    ix, iz = inclina if inclina else (rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14))
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                arriba = sy > 0
                estrecha = 1.0 - (0.1 + 0.12 * rng.random()) * arriba
                x = sx * hx * estrecha * rng.uniform(0.88, 1.0)
                z = sz * hz * estrecha * rng.uniform(0.88, 1.0)
                y = sy * hy + ((ix * x + iz * z) - rng.uniform(0.0, 0.1) * hy if arriba else 0.0)
                bx, by, bz = (min(0.42 * d, menor * rng.uniform(0.08, 0.26)) for d in (hx, hy, hz))
                pts += [(x, y - sy * by, z - sz * bz), (x - sx * bx, y, z - sz * bz), (x - sx * bx, y - sy * by, z)]
    p.push(centro[0], centro[1], centro[2], yaw=giro)
    p.hull(pts, mat)
    p.pop()


_EJES = {n: Camino(pts) for n, (_a, pts) in CAMINOS.items()}


def pisable(x, z, margen=0.0, excepto=()):
    """Altura de la superficie pisable más baja del plano que cubre el punto (con `margen` alrededor), o None."""
    mejor = None
    for n, (ancho, _pts) in CAMINOS.items():
        if n in excepto:
            continue
        h = _EJES[n].dentro(x, z, ancho / 2 + margen)
        if h is not None and (mejor is None or h < mejor):
            mejor = h
    for n, (h, poli) in AREAS.items():
        if n in excepto:
            continue
        toca = dentro(poli, x, z) or (margen > 0.0 and min(dist_segmento(x, z, poli[i], poli[(i + 1) % len(poli)])
                                                             for i in range(len(poli))) < margen)
        if toca and (mejor is None or h < mejor):
            mejor = h
    return mejor


def roca(p, x, z, y0, y1, ax, az, semilla, giro=0.0, musgo=0.0, excepto=(), mat=ROCA_CLARA, margen=0.12, **mas):
    """Peñasco entre y0 e y1 con el centro de su planta en (x, z). Si pisa una superficie pisable del plano se
    queda por debajo de ella (sostiene, no estorba); si entonces no cabe, no se pone. Devuelve su altura o None."""
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    tope = y1
    for (dx, dz) in ((0, 0), (-1, -1), (1, -1), (1, 1), (-1, 1), (0, -1), (1, 0), (0, 1), (-1, 0)):
        lx, lz = dx * ax / 2, dz * az / 2
        h = pisable(x + lx * c + lz * s, z - lx * s + lz * c, margen, excepto)
        if h is not None:
            tope = min(tope, h - 0.07)
    if tope - y0 < 0.25:
        return None
    entera = tope >= y1 - 1e-6
    # Bajo una superficie pisable la cima va llana, para no asomar por encima de ella.
    penasco(p, (x, (y0 + tope) / 2, z), (ax, tope - y0, az), semilla, giro=giro, mat=mat, inclina=None if entera else (0.0, 0.0))
    if musgo > 0.0 and entera:
        cojin(p, (x, tope - 0.02, z), ax * musgo, az * musgo, 0.1, semilla + 3, lados=7)
    return tope


def mancha(p, centro, fuera, rx, ry, semilla, mat=MUSGO):
    """Mancha de musgo pegada a un muro que mira a `fuera` (x, y, z): almohadilla irregular de 6 lados."""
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
    pts.append(tuple(c + f * 0.035))
    casco(p, pts, mat, sin=[tuple(-f)], liso=True)


def musgo_muro(p, K, i, y0, y1, semilla, cuantas, s0=0.15, s1=None):
    """Manchas de musgo repartidas por la cara de fuera del lado i de una plataforma, entre las alturas y0 e y1."""
    rng = random.Random(semilla * 83 + 1)
    f = K.fuera[i % K.n]
    s1 = K.L[i % K.n] - 0.15 if s1 is None else s1
    if s1 <= s0:
        return
    for k in range(cuantas):
        s, y = rng.uniform(s0, s1), rng.uniform(y0, y1)
        x, z = K.W(i, s, -0.09)
        alta = rng.random() < 0.5
        mancha(p, (x, y, z), (f[0], 0.0, f[1]), rng.uniform(0.05, 0.09) if alta else rng.uniform(0.12, 0.2),
               rng.uniform(0.12, 0.22) if alta else rng.uniform(0.04, 0.07), semilla * 100 + k)


# ================================================================ Plataformas por contorno


class Borde:
    """Contorno (antihorario) de una plataforma del plano, con lo que hace falta para vestir sus lados: el lado i
    va del vértice i al i + 1 y `W(i, s, z)` es el punto a `s` metros del vértice i y `z` metros hacia dentro."""

    def __init__(self, contorno):
        self.C = antihorario(contorno)
        self.n = len(self.C)
        self.tg, self.L = [], []
        for i in range(self.n):
            t, largo = unidad(self.C[i], self.C[(i + 1) % self.n])
            self.tg.append(t)
            self.L.append(largo)
        self.fuera = [(t[1], -t[0]) for t in self.tg]
        self.adentro = [(-t[1], t[0]) for t in self.tg]
        self.giro = [math.atan2(self.tg[i - 1][0] * self.tg[i][1] - self.tg[i - 1][1] * self.tg[i][0],
                                self.tg[i - 1][0] * self.tg[i][0] + self.tg[i - 1][1] * self.tg[i][1]) for i in range(self.n)]

    def W(self, i, s, z=0.0):
        i %= self.n
        return (self.C[i][0] + self.tg[i][0] * s + self.adentro[i][0] * z, self.C[i][1] + self.tg[i][1] * s + self.adentro[i][1] * z)

    def vista(self, i):
        """¿Ve la cámara del juego (mira al norte) la cara de fuera de este lado?"""
        return self.fuera[i % self.n][1] < -0.25

    def rumbo(self, i):
        return math.atan2(self.tg[i % self.n][1], self.tg[i % self.n][0])

    def lado(self, punto):
        """Índice del lado cuyo punto medio queda más cerca de `punto` (x, z)."""
        return min(range(self.n), key=lambda i: math.dist(self.W(i, self.L[i] / 2), punto))

    def pared(self, p, i):
        """Marco de la pared del lado i: x a lo largo, cara de fuera en z = 0 mirando a −z."""
        return pared(p, self.C[i % self.n], self.C[(i + 1) % self.n])


def cinta(pts, ancho):
    """Contorno (antihorario) de la cinta de una pasarela del plano, a inglete en los codos como la malla del
    constructor. `pts` = [(x, altura, z)]."""
    eje = [(q[0], q[2]) for q in pts]
    n = len(eje)
    izq, der = [], []
    for i in range(n):
        antes = unidad(eje[i - 1], eje[i])[0] if i > 0 else None
        despues = unidad(eje[i], eje[i + 1])[0] if i < n - 1 else None
        antes, despues = antes or despues, despues or antes
        tx, tz = antes[0] + despues[0], antes[1] + despues[1]
        k = math.hypot(tx, tz) or 1.0
        tx, tz = tx / k, tz / k
        inglete = ancho / 2 / max(0.6, tx * antes[0] + tz * antes[1])
        izq.append((eje[i][0] - tz * inglete, eje[i][1] + tx * inglete))
        der.append((eje[i][0] + tz * inglete, eje[i][1] - tx * inglete))
    return antihorario(der + izq[::-1])


def une(A, B, tol=0.03):
    """Unión de dos contornos que comparten un lado (el plano los da así): un solo contorno antihorario."""
    A, B = antihorario(A), antihorario(B)
    for i in range(len(A)):
        a0, a1 = A[i], A[(i + 1) % len(A)]
        for j in range(len(B)):
            b0, b1 = B[j], B[(j + 1) % len(B)]
            if math.dist(a0, b1) < tol and math.dist(a1, b0) < tol:
                return [A[(i + 1 + k) % len(A)] for k in range(len(A))] + [B[(j + 1 + k) % len(B)] for k in range(1, len(B) - 1)]
    raise ValueError("los contornos no comparten ningún lado")


def meter_lados(poli, ds):
    """Polígono antihorario con cada lado i metido ds[i] hacia dentro."""
    n = len(poli)
    lineas = []
    for i in range(n):
        a, b = poli[i], poli[(i + 1) % n]
        (tx, tz), _largo = unidad(a, b)
        lineas.append(((a[0] - tz * ds[i], a[1] + tx * ds[i]), (tx, tz)))
    out = []
    for i in range(n):
        (p0, t0), (p1, t1) = lineas[i - 1], lineas[i]
        den = t0[0] * t1[1] - t0[1] * t1[0]
        if abs(den) < 1e-9:
            out.append(p1)
            continue
        k = ((p1[0] - p0[0]) * t1[1] - (p1[1] - p0[1]) * t1[0]) / den
        out.append((p0[0] + t0[0] * k, p0[1] + t0[1] * k))
    return out


def recorta(Q, o, u):
    """Tramo (t0, t1) de la recta o + t·u que cae dentro del polígono convexo antihorario Q, o None."""
    t0, t1 = -1e9, 1e9
    for i in range(len(Q)):
        a, b = Q[i], Q[(i + 1) % len(Q)]
        (tx, tz), _largo = unidad(a, b)
        nx, nz = -tz, tx
        den = u[0] * nx + u[1] * nz
        num = (a[0] - o[0]) * nx + (a[1] - o[1]) * nz
        if abs(den) < 1e-9:
            if num > 0.0:
                return None
            continue
        if den > 0.0:
            t0 = max(t0, num / den)
        else:
            t1 = min(t1, num / den)
    return (t0, t1) if t1 - t0 > 0.05 else None


def borde_sillares(p, K, Y, rng, fondo=0.48, ras=None, salta=(), largo=(0.42, 0.64), alza=(0.006, 0.06), mueve=(-0.06, 0.04),
                   clara=0.15, resalte=0.2, mat=P):
    """Remate de una plataforma: un sillar por tramo en cada lado del contorno, con las esquinas a inglete y, en
    las muy cerradas, una piedra de esquina. Cada uno con su largo, su alza y su resalte. `ras(i, s)` dice dónde
    llega otra superficie pisable (ahí van a ras y sin resalte); `salta` = lados sin remate.
    Devuelve [(lado, s0, s1, tope, z de la cara de fuera, a ras)]."""
    n = K.n
    hay = [i not in salta for i in range(n)]
    cometa = [K.giro[i] > math.radians(42) and hay[i] and hay[i - 1] for i in range(n)]
    pie = [fondo * math.tan(max(K.giro[i], 0.0) / 2) for i in range(n)]
    remates = []
    for i in range(n):
        if not hay[i]:
            continue
        j = (i + 1) % n
        sa = pie[i] if cometa[i] else 0.0
        sb = K.L[i] - (pie[j] if cometa[j] else 0.0)
        if sb - sa < 0.15:
            continue
        k0 = 0.0 if cometa[i] else math.tan(K.giro[i] / 2)
        k1 = 0.0 if cometa[j] else math.tan(K.giro[j] / 2)
        cortes = [sa]
        while cortes[-1] < sb - 1e-6:
            cortes.append(cortes[-1] + rng.uniform(*largo))
        if len(cortes) > 2 and sb - cortes[-2] < largo[0] * 0.72:
            cortes.pop(-2)
        cortes[-1] = sb
        ultimo = len(cortes) - 2
        for m in range(ultimo + 1):
            c0, c1 = cortes[m], cortes[m + 1]
            a_ras = bool(ras and (ras(i, (c0 + c1) / 2) or ras(i, c0 + 0.05) or ras(i, c1 - 0.05)))
            sube = rng.uniform(0.004, 0.01) if a_ras else rng.uniform(*alza)
            zo = 0.0 if a_ras else rng.uniform(*mueve)
            zi = fondo + rng.uniform(-0.03, 0.05)
            if not a_ras and K.vista(i) and rng.random() < resalte:
                sube, zi = rng.uniform(0.08, 0.15), fondo - 0.08
            g = 0.011
            x0 = c0 + g
            x1 = c1 - g

            def izq(z):
                return x0 + (z * k0 if m == 0 else 0.0)

            def der(z):
                return x1 - (z * k1 if m == ultimo else 0.0)

            if K.vista(i):
                cv = 0.04
                poli = [K.W(i, izq(zo + cv), zo + cv), K.W(i, izq(zo) + cv, zo), K.W(i, der(zo) - cv, zo), K.W(i, der(zo + cv), zo + cv),
                        K.W(i, der(zi), zi), K.W(i, izq(zi), zi)]
            else:
                poli = [K.W(i, izq(zo), zo), K.W(i, der(zo), zo), K.W(i, der(zi), zi), K.W(i, izq(zi), zi)]
            prisma(p, poli, Y - HILADA, Y + sube, PC if rng.random() < clara else mat, b=0.04)
            remates.append((i, c0, c1, Y + sube, zo, a_ras))
        if cometa[i]:
            h = (i - 1) % n
            cv = 0.035
            poli = [K.W(h, K.L[h] - pie[i], 0.0), K.W(h, K.L[h] - cv, 0.0), K.W(i, cv, 0.0), K.W(i, pie[i], 0.0), K.W(i, pie[i], fondo + 0.02)]
            llega = bool(ras and ras(i, 0.05))
            prisma(p, poli, Y - HILADA, Y + (rng.uniform(0.004, 0.01) if llega else rng.uniform(0.01, 0.03)), PC, b=0.03)
    return remates


def verde_borde(p, K, remates, Y, semilla, fondo=0.44, junta=0.5, suelo=0.5, flecos=0.42, hierba=0.34, salta=(), cae=(0.45, 0.85)):
    """Musgo en las juntas del remate y entre el remate y el suelo, y flecos y hierbas colgando por las caras que
    ve la cámara."""
    for k, (i, c0, c1, tope, zo, a_ras) in enumerate(remates):
        if i in salta:
            continue
        ve = K.vista(i)
        with K.pared(p, i):
            if rand(semilla + 1, k) < (junta if ve else junta * 0.55):
                cojin(p, (c1, tope - 0.012, 0.2), 0.05, 0.2, 0.04, semilla * 100 + k)
            if rand(semilla + 2, k) < suelo:
                cojin(p, ((c0 + c1) / 2, Y - 0.006, fondo + 0.04), (c1 - c0) * 0.36, 0.06, 0.035, semilla * 100 + 300 + k)
            if ve and not a_ras and rand(semilla + 3, k) < flecos:
                fleco(p, (c0 + 0.08, tope - 0.03, zo), (c1 - 0.08, tope - 0.03, zo), (0.0, -1.0), semilla * 100 + 600 + k, largo=(0.1, 0.26))
            if ve and not a_ras and rand(semilla + 4, k) < hierba:
                colgante(p, ((c0 + c1) / 2, tope - 0.05, zo - 0.02), (0.0, -1.0), cae[0] + (cae[1] - cae[0]) * rand(semilla + 5, k),
                         semilla * 100 + 900 + k)


def pano_con_arcos(p, x0, x1, y0, y1, z, arcos, mat=P, hondo=0.42, oscuro=PO):
    """Paño liso de muro en el marco de la pared (cara en `z`, mirando a −z) con huecos en arco abiertos por
    abajo: arcos = [(centro x, radio, arranque)]. Cada hueco lleva su intradós y un fondo oscuro a `hondo`."""
    pts = [(x0, y0)]
    for (cx, r, ys) in sorted(arcos):
        hueco = [(cx - r, y0), (cx - r, ys)] + [(cx + r * math.cos(math.radians(a)), ys + r * math.sin(math.radians(a)))
                                              for a in range(160, 0, -20)] + [(cx + r, ys), (cx + r, y0)]
        pts += hueco
        for (a, b) in zip(hueco, hueco[1:]):
            xm, ym = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            cara(p, [(a[0], a[1], z), (b[0], b[1], z), (b[0], b[1], z + hondo), (a[0], a[1], z + hondo)], mat,
                 (cx - xm, min(ys, ym) - ym - 0.01, 0.0))
        cara(p, [(x, y, z + hondo) for (x, y) in hueco], oscuro, (0.0, 0.0, -1.0))
    pts += [(x1, y0), (x1, y1), (x0, y1)]
    cara(p, [(x, y, z) for (x, y) in pts], mat, (0.0, 0.0, -1.0))


def nucleo(p, K, Y, base=-1.5, mete=0.08, mat=P, salta=(), arcos=None, hondo=0.42):
    """Cuerpo liso de una plataforma: sus paredes desde el fondo hasta debajo del remate, `mete` por dentro del
    contorno. arcos = {lado: [(centro, radio, arranque)]} abre huecos en arco en ese lado."""
    N = meter(K.C, mete)
    for i in range(K.n):
        if i in salta:
            continue
        if arcos and i in arcos:
            with K.pared(p, i) as largo:
                pano_con_arcos(p, -0.02, largo + 0.02, base, Y - 0.03, mete, arcos[i], mat=mat, hondo=hondo)
            continue
        a, b = N[i], N[(i + 1) % K.n]
        f = K.fuera[i]
        cara(p, [(a[0], base, a[1]), (b[0], base, b[1]), (b[0], Y - 0.03, b[1]), (a[0], Y - 0.03, a[1])], mat, (f[0], 0.0, f[1]))


def suelo(p, K, Y, bandas):
    """Suelo de una plataforma en bandas concéntricas: [(desde, hasta, material)], en metros desde el contorno
    hacia dentro; con `hasta` = None, el polígono entero metido `desde`."""
    for (d0, d1, mat) in bandas:
        ext = meter(K.C, d0) if d0 > 0.0 else K.C
        if d1 is None:
            cara(p, [(x, Y, z) for (x, z) in ext], mat, (0.0, 1.0, 0.0))
            continue
        inte = meter(K.C, d1)
        for i in range(K.n):
            j = (i + 1) % K.n
            cara(p, [(ext[i][0], Y, ext[i][1]), (ext[j][0], Y, ext[j][1]), (inte[j][0], Y, inte[j][1]), (inte[i][0], Y, inte[i][1])], mat,
                 (0.0, 1.0, 0.0))


def muro_borde(p, K, i, Y, semilla, s0=0.0, s1=None, base=-0.33, arcos=(), zocalo=-0.66, cap=HILADA, falta=0.0, falta_agua=0.2, **mas):
    """Hiladas de sillares del lado i de una plataforma, desde debajo del remate hasta `base`, y el zócalo
    hundido. arcos = [(centro, radio, arranque, canto de las dovelas)]: las hiladas dejan su hueco."""
    with K.pared(p, i) as largo:
        s1 = largo if s1 is None else s1
        if s1 - s0 < 0.25:
            return
        y, j = Y - cap, 0
        while y > base + 0.1:
            ya = y - HILADA
            if ya < base + 0.1:
                ya = base
            hs = [h for h in (hueco_arco(cx, r, ys, canto, ya, y) for (cx, r, ys, canto) in arcos) if h]
            hilada(p, s0, s1, ya, y, semilla * 37 + j, z0=max(0.012 - 0.008 * j, -0.03), fondo=0.34, huecos=hs,
                   falta=falta_agua if y <= 0.0 else falta, **mas)
            y, j = ya, j + 1
        if zocalo is not None:
            sillar(p, s0 - 0.1, s1 + 0.1, -1.5, zocalo, -0.26, 0.2, P, b=0.07, bisel=("AS",), sin=("B", "N"))


def hiedra_en(p, K, i, s, y, radio, semilla, **mas):
    """Mata de hiedra pegada a la cara de fuera del lado i de una plataforma, a `s` metros de su vértice y a la altura y."""
    x, z = K.W(i, s, -0.07)
    f = K.fuera[i % K.n]
    mata_hiedra(p, (x, y, z), (f[0], 0.0, f[1]), radio, semilla, **mas)


ENCAJE = []     # datos de encaje que se imprimen al final


# ================================================================ Muelle
#
# Rasgos de la pintura (det-muelle.jpg, det-med-muelle.jpg):
#  1. Suelo de adoquines en rombo, llano (lo dibuja la textura `Adoquin`).
#  2. Borde de sillares grandes (0,5–0,8 m), cada uno con su chaflán, su largo y su resalte; el contorno no
#     es una línea limpia: unos salen más que otros.
#  3. Bajo el borde, dos hiladas más hasta el agua y la piedra que sigue debajo, con un zócalo que sobresale.
#  4. Sillares gris azulado que rematan el borde en dos sitios (norays): uno en el frente y otro junto a la
#     escalinata, sobre un machón.
#  5. Escalinata de piedra que baja al agua por el chaflán del sureste, entre dos machones escalonados.
#  6. Murete de bloques sueltos por el lado norte: pilares de dos y tres sillares, bloques bajos y los postes
#     de cuerda entre ellos (los postes son del kit de madera).
#  7. Esquina del suroeste más alta, sobre un machón que sale del muro.
#  8. Musgo en las juntas del borde y entre el borde y los adoquines.
#  9. Hierbas de hoja amarilla colgando por el muro del frente.
# 10. Las esquinas donde llegan las pasarelas (noroeste, noreste, este) quedan a ras, sin nada que estorbe.


def escalinata_muelle(p, origen, baja, Y, semilla, peldanos_n=10, huella=0.28, medio=0.84, machon=0.44, entra=0.24):
    """Escalinata del muelle: baja desde `origen` (x, z; centro del borde, donde empieza el primer peldaño) hacia
    `baja` (x, z). Machones escalonados a los dos lados; su primer tramo se mete `entra` en el muelle.
    Devuelve los extremos del primer peldaño y las cimas de los machones."""
    rng = random.Random(semilla * 449 + 3)
    nx, nz = -baja[1], baja[0]
    a = (origen[0] - nx * medio, origen[1] - nz * medio)
    b = (origen[0] + nx * medio, origen[1] + nz * medio)
    ancho = 2 * medio
    R = CONTRAHUELLA
    cimas = []
    with pared(p, a, b):
        # Peldaños: dos o tres sillares cada uno; los que quedan bajo el agua, más sencillos.
        for k in range(1, peldanos_n + 1):
            y1 = Y - k * R
            partes = 2 if (k + semilla) % 3 else 3
            cortes = [0.0] + sorted(ancho * (j + rng.uniform(0.3, 0.7)) / partes for j in range(1, partes)) + [ancho]
            seco = y1 > -0.1
            for j in range(partes):
                sillar(p, cortes[j] + 0.005, cortes[j + 1] - 0.005, y1 - 0.3, y1 - rng.uniform(0.0, 0.006), -k * huella - rng.uniform(0.0, 0.025),
                       -(k - 1) * huella + 0.05, PC if rng.random() < 0.6 else P, b=0.028, bisel=("A", "OS", "ES") if seco else ("AS",),
                       sin=("B", "N"), azar=0.006 if seco else 0.0, semilla=semilla * 31 + k * 5 + j)
        fin = -peldanos_n * huella
        # Macizo bajo los peldaños, hasta el fondo.
        casco(p, [(x, y, z) for x in (-machon * 0.5, ancho + machon * 0.5)
                  for (y, z) in ((Y - 0.32, 0.25), (-1.5, 0.25), (-1.5, fin - 0.3), (Y - peldanos_n * R - 0.2, fin - 0.3))], P)
        # Machones: una fila de bloques a cada lado que baja con los peldaños, un bloque por encima de ellos.
        tramos = [(-0.46, entra, Y + 0.2), (-1.0, -0.46, Y - 0.12), (-1.56, -1.0, Y - 0.42), (-2.12, -1.56, Y - 0.72), (-2.7, -2.12, Y - 1.0)]
        for lado, (x0, x1) in enumerate(((-machon, 0.0), (ancho, ancho + machon))):
            for m, (zf, zt, tope) in enumerate(tramos):
                sale = rng.uniform(-0.03, 0.05)
                xa, xb = (x0 - sale, x1) if lado == 0 else (x0, x1 + sale)
                y = tope
                while y > -0.35:
                    ya = y - (0.3 if y == tope else HILADA)
                    arriba = y == tope
                    sillar(p, xa, xb, ya, y, zf - rng.uniform(0.0, 0.03), zt, PC if (arriba and rng.random() < 0.3) else P, b=0.035,
                           bisel=("todo",) if arriba else ("S", "O" if lado == 0 else "E"), sin=("B", "N"), azar=0.01,
                           semilla=semilla * 77 + lado * 40 + m * 7 + int(y * 10))
                    y = ya
                sillar(p, xa + 0.03, xb - 0.03, -1.5, y, zf + 0.03, zt, P, bisel=(), sin=("B", "N", "A"))
                cimas.append((lado, (xa + xb) / 2, tope, zf, zt))
    return a, b, cimas


def muelle():
    p = piece("Muelle")
    Y, contorno = AREAS["Muelle"]
    K = Borde(contorno)
    n, C = K.n, K.C
    FONDO = 0.48
    rng = random.Random(4107)

    def libre(i, s):
        """¿Llega ahí una pasarela? Entonces el borde va a ras y sin nada encima."""
        return cubierto(*K.W(i, s, -0.22), Y, excepto=("Muelle",), margen=0.2)

    # Lados con nombre, por cercanía (valen aunque el plano mueva un poco el contorno).
    iSW, iS, iNE, iN = (K.lado(q) for q in ((-4.9, -15.6), (-3.1, -16.7), (-1.5, -11.35), (-4.85, -11.75)))

    # ---- 5. Escalinata: en el chaflán del sureste (el lado que mira al sur-sureste).
    SSE = (0.35, -0.937)
    chaflan = [i for i in range(n) if K.fuera[i][0] * SSE[0] + K.fuera[i][1] * SSE[1] > 0.9 and 1.6 < K.L[i] < 3.6]
    ie = chaflan[0] if chaflan else iS
    zona = {ie}
    origen, baja = K.W(ie, K.L[ie] / 2), K.fuera[ie]

    # ---- 2. Borde de sillares.
    remates = borde_sillares(p, K, Y, rng, fondo=FONDO, ras=lambda i, s: i in zona or libre(i, s))

    # ---- 1. Suelo de adoquines, exactamente a la altura del plano, y cuerpo del muelle hasta el fondo.
    cara(p, [(x, Y, z) for (x, z) in meter(C, 0.3)], "Adoquin", (0, 1, 0))
    nucleo(p, K, Y)

    # ---- 3. Hiladas del muro que ve la cámara (mira al norte), piedra sumergida y zócalo.
    for i in range(n):
        if K.vista(i) and i not in zona:
            muro_borde(p, K, i, Y, 100 + i, sale=0.1, largo=(0.3, 0.5))
            musgo_muro(p, K, i, 0.03, Y - 0.3, 150 + i, int(K.L[i] * 1.5))

    # ---- 4, 6 y 7. Lo que sobresale del borde: norays, pilares y bloques sueltos del murete.
    def suelto(i, s, z, tam, y0, mat=P, vuelta=0.0, azar=0.012, sem=0):
        x, zz = K.W(i, s, z)
        dado(p, x, zz, K.rumbo(i) + math.radians(vuelta), y0, y0 + tam[1], tam[0], tam[2], sem, mat=mat, azar=azar)
        return (x, zz, y0 + tam[1])

    def pilar(i, s, z, tams, mats, vueltas, sem):
        y = Y + 0.012
        if libre(i, s):
            return None
        for j, tam in enumerate(tams):
            y = suelto(i, s + 0.02 * j, z, tam, y - 0.004, mat=mats[j], vuelta=vueltas[j], sem=sem + j)[2]
        return K.W(i, s, z) + (y,)

    norays, postes = [], []
    # Frente: noray azulado junto a la esquina sur y un sillar algo levantado a media arista.
    norays.append(suelto(iS, min(0.42, K.L[iS] * 0.5), 0.18, (0.56, 0.25, 0.4), Y + 0.015, mat=PA, vuelta=-4, sem=11))
    suelto(iSW, K.L[iSW] * 0.55, 0.16, (0.52, 0.15, 0.36), Y + 0.01, mat=P, vuelta=3, sem=12)
    # Esquina SW: sillar algo más alto sobre un machón que sale del muro.
    norays.append(suelto(iSW, 0.3, 0.17, (0.5, 0.24, 0.42), Y + 0.01, mat=P, vuelta=-3, sem=13))
    with K.pared(p, iSW):
        for j, (ya, yb) in enumerate(((Y - HILADA, Y - 0.005), (Y - 2 * HILADA, Y - HILADA), (-0.03, Y - 2 * HILADA), (-0.4, -0.03))):
            sillar(p, 0.02 + 0.03 * (j % 2), 0.56 - 0.04 * (j % 2), ya, yb, -0.14 - 0.02 * j, 0.2, P, b=0.035,
                   bisel=("S", "A"), sin=("B", "N"), azar=0.008, semilla=140 + j)
    # Dos machones más en el frente: una columna de bloques que sale del muro, con el de arriba más alto.
    for k, (i, s) in enumerate(((iSW, K.L[iSW] * 0.72), ((iSW - 1) % n, K.L[(iSW - 1) % n] * 0.55))):
        if libre(i, s):
            continue
        with K.pared(p, i):
            for j, (ya, yb) in enumerate(((Y - HILADA, Y + 0.09), (Y - 2 * HILADA, Y - HILADA), (-0.03, Y - 2 * HILADA), (-0.4, -0.03))):
                sillar(p, s - 0.26 + 0.02 * (j % 2), s + 0.26 - 0.03 * (j % 2), ya, yb, -0.13 - 0.015 * j, 0.22, P, b=0.035,
                       bisel=("S", "A"), sin=("B", "N"), azar=0.008, semilla=160 + k * 10 + j)
    # Lado norte, de la pasarela del mercader hacia el oeste: pilar de tres sillares, postes de cuerda, pilar de
    # dos, bloques bajos, otro pilar de dos y un bloque más.
    q = pilar(iNE, 1.18, 0.2, ((0.56, 0.36, 0.44), (0.5, 0.34, 0.4), (0.46, 0.3, 0.36)), (PC, P, PC), (-5, 6, -3), 20)
    if q:
        norays.append(q)
    for sp in (1.74, 2.24):
        if sp < K.L[iNE] - 0.3 and not libre(iNE, sp):
            postes.append(K.W(iNE, sp, 0.2))
    q = pilar(iN, 0.05, 0.2, ((0.54, 0.36, 0.42), (0.5, 0.32, 0.4)), (P, PC), (4, -7), 30)
    if q:
        norays.append(q)
    for j, (sp, tam, vuelta, mat) in enumerate(((0.62, (0.52, 0.28, 0.38), 8, P), (1.16, (0.46, 0.24, 0.36), -12, PC),
                                               (2.28, (0.5, 0.26, 0.38), 5, P))):
        if not libre(iN, sp):
            suelto(iN, sp, 0.2, tam, Y + 0.012, mat=mat, vuelta=vuelta, sem=40 + j)
    q = pilar(iN, 1.72, 0.2, ((0.54, 0.38, 0.42), (0.48, 0.34, 0.38)), (PC, PC), (-3, 9), 50)
    if q:
        norays.append(q)

    # ---- 5. Escalinata con sus machones; sobre el primer tramo de cada uno, un remate (azulado a la derecha).
    a, b, cimas = escalinata_muelle(p, origen, baja, Y, 5)
    nx, nz = -baja[1], baja[0]
    for (lado, x, tope, zf, zt) in cimas:
        if tope > Y + 0.01:
            wx, wz = a[0] + nx * x + baja[0] * 0.1, a[1] + nz * x + baja[1] * 0.1
            tam = (0.46, 0.26, 0.42) if lado == 1 else (0.42, 0.18, 0.38)
            dado(p, wx, wz, math.atan2(nz, nx) + (0.08 if lado else -0.12), tope - 0.004, tope + tam[1], tam[0], tam[2], 60 + lado,
                 mat=PA if lado == 1 else P, azar=0.012)
            norays.append((wx, wz, tope + tam[1]))

    # ---- 8 y 9. Musgo en las juntas y hierbas colgando por el muro del frente.
    verde_borde(p, K, remates, Y, 7, fondo=FONDO, salta=zona, hierba=0.5, flecos=0.5, junta=0.7)
    for k in range(8):
        qx, qz = K.W(ie, K.L[ie] * (0.05 + 0.9 * rand(81, k)), 0.7 + 1.5 * rand(82, k))
        if dentro(meter(C, 0.55), qx, qz):
            cojin(p, (qx, Y - 0.008, qz), 0.16 + 0.12 * rand(83, k), 0.1 + 0.08 * rand(84, k), 0.03, 900 + k)

    # ---- Datos de encaje.
    fin = (origen[0] + baja[0] * 2.8, origen[1] + baja[1] * 2.8)
    ENCAJE.append(f"Muelle: escalinata en el lado {'en chaflán del sureste' if chaflan else 'sur (el plano no trae chaflán)'}; primer peldaño de "
                  f"({a[0]:.2f}, {a[1]:.2f}) a ({b[0]:.2f}, {b[1]:.2f}), baja hacia ({baja[0]:.2f}, {baja[1]:.2f}); 10 peldaños de 0,12 × 0,28 y "
                  f"{math.dist(a, b):.2f} de ancho: seis sobre el agua (el último seco a y = {Y - 6 * CONTRAHUELLA:.2f}) y cuatro hundidos, hasta y = "
                  f"{Y - 10 * CONTRAHUELLA:.2f} en ({fin[0]:.2f}, {fin[1]:.2f}); una fila de bloques de 0,44 a cada lado")
    ENCAJE.append("Muelle: norays y pilares (x, z, y de arriba): " + "; ".join(f"({x:.2f}, {z:.2f}, {y:.2f})" for (x, z, y) in norays))
    ENCAJE.append("Muelle: postes de cuerda del lado norte (x, y, z): " + "; ".join(f"({x:.2f}, {Y:.2f}, {z:.2f})" for (x, z) in postes))
    return p


# ================================================================ Plataforma de la compuerta
#
# Rasgos de la pintura (det-plataforma-compuerta.jpg):
#  1. Zócalo macizo de sillares grises en hiladas, cada piedra con su chaflán, con la esquina del frente hacia
#     la cámara.
#  2. Hilada de remate más clara y, encima, el entablado de la plataforma del torno: tablas a lo largo del frente.
#  3. Banco más ancho abajo, a ras de agua, por el frente izquierdo: bloques grandes con musgo encima.
#  4. Musgo y hierba de hoja amarilla colgando de la esquina del frente y de las juntas.
#  5. Pretil bajo de bloques por el lado del canal.
#  6. Desembarco de losas por detrás, a la misma altura: ahí llega la pasarela.
#  7. Se arrima a las dos caras del contrafuerte en cuña de la compuerta (kit de hitos): ahí no hay remate.
#  8. La piedra sigue bajo el agua.


def plataforma_compuerta():
    p = piece("Plataforma_Compuerta")
    Y, cD = AREAS["Desembarco de la compuerta"]
    _y, cP = AREAS["Plataforma de la compuerta"]
    nombres = ("Desembarco de la compuerta", "Plataforma de la compuerta")
    K, D, T = Borde(une(cD, cP)), Borde(cD), Borde(cP)
    n = K.n
    rng = random.Random(8101)
    FONDO = 0.32
    # 7. Contrafuerte: los dos lados que se juntan en el vértice entrante del contorno.
    entrante = min(range(n), key=lambda i: K.giro[i])
    arrimo = {(entrante - 1) % n, entrante} if K.giro[entrante] < -0.2 else set()

    def libre(i, s):
        return cubierto(*K.W(i, s, -0.22), Y, excepto=nombres, margen=0.15)

    def propio(B, otro):
        """Cuánto se mete el suelo en cada lado de una de las dos mitades: nada en el lado que comparten."""
        return [0.0 if min(dist_segmento(*B.W(i, B.L[i] / 2), otro.C[j], otro.C[(j + 1) % otro.n]) for j in range(otro.n)) < 0.03 else 0.26
                for i in range(B.n)]

    # 1 y 2. Remate, cuerpo y suelos: banda de piedra bajo el remate, losas en el desembarco y tablas en la plataforma.
    remates = borde_sillares(p, K, Y, rng, fondo=FONDO, ras=libre, salta=arrimo, largo=(0.44, 0.7), clara=0.3, alza=(0.004, 0.03))
    nucleo(p, K, Y)
    suelo(p, K, Y, [(0.0, 0.29, P)])
    cara(p, [(x, Y, z) for (x, z) in meter_lados(D.C, propio(D, T))], "Adoquin", (0, 1, 0))
    Q = meter_lados(T.C, propio(T, D))
    cara(p, [(x, Y - 0.045, z) for (x, z) in Q], "MaderaAldeaOscura", (0, 1, 0))
    # Las tablas van a lo largo del lado del frente que mira al sureste, como en la pintura.
    frente = max((i for i in range(T.n) if T.fuera[i][1] < -0.25), key=lambda i: T.fuera[i][0])
    u = T.tg[frente]
    v = (-u[1], u[0])
    lados = [q[0] * v[0] + q[1] * v[1] for q in Q]
    ancho = 0.215
    pos, k = min(lados) + ancho / 2 + 0.005, 0
    while pos < max(lados) - ancho * 0.3:
        o = (v[0] * pos, v[1] * pos)
        tramo = recorta(Q, o, u)
        if tramo:
            t0, t1 = tramo[0] + 0.01, tramo[1] - 0.01
            cortes = [t0, t1] if (t1 - t0 < 1.9 or k % 3 == 1) else [t0, t0 + (t1 - t0) * rng.uniform(0.38, 0.62), t1]
            for m in range(len(cortes) - 1):
                a = (o[0] + u[0] * (cortes[m] + 0.004), o[1] + u[1] * (cortes[m] + 0.004))
                b = (o[0] + u[0] * (cortes[m + 1] - 0.004), o[1] + u[1] * (cortes[m + 1] - 0.004))
                tabla(p, a, b, ancho - 0.012, 0.05, "MaderaAldea" if (k + m) % 2 else "MaderaAldeaClara", y=Y - 0.05, semilla=800 + 3 * k + m)
        pos += ancho
        k += 1

    # 1 y 8. Hiladas en las caras que ve la cámara; en las otras, sillares salteados. Donde hay banco, hasta él.
    banco = [i for i in range(n) if i not in arrimo and K.fuera[i][0] < -0.45]
    for i in range(n):
        if i in arrimo:
            continue
        abajo = dict(base=0.2, zocalo=None) if i in banco else {}
        if K.vista(i):
            muro_borde(p, K, i, Y, 300 + i, sale=0.07, clara=0.2, **abajo)
        elif K.fuera[i][0] < -0.5:
            muro_borde(p, K, i, Y, 300 + i, sale=0.06, falta=0.35, **(abajo or dict(zocalo=None)))

    # 3. Banco ancho a ras de agua por el frente izquierdo (caras que miran al oeste y al sur-suroeste), con musgo.
    for i in banco:
        with K.pared(p, i) as largo:
            ini = 0.0 if ((i - 1) % n) in banco else -0.1
            fin = largo + 0.58
            # Dos filas de bloques: la de dentro, más alta; la de fuera, más baja y desigual.
            for fila, (za, zb, alto) in enumerate(((-0.3, 0.12, (0.3, 0.44)), (-0.62, -0.3, (0.14, 0.3)))):
                x, j = ini + (0.0 if fila == 0 else -0.12), 0
                while x < fin - 0.15:
                    w = min(rng.uniform(0.4, 0.62), fin - x)
                    if fin - (x + w) < 0.25:
                        w = fin - x
                    tope = rng.uniform(*alto)
                    fuera = za - (rng.uniform(-0.04, 0.06) if fila else 0.0)
                    if not (fila == 1 and rng.random() < 0.12):
                        sillar(p, x + 0.008, x + w - 0.008, -1.5, tope, fuera, zb, PC if rng.random() < 0.2 else P, b=0.045,
                               bisel=("A", "vertical"), sin=("B", "N"), azar=0.012, semilla=420 + i * 40 + fila * 20 + j)
                        if rng.random() < 0.55:
                            cojin(p, (x + w / 2, tope - 0.012, (fuera + zb) / 2), w * 0.34, (zb - fuera) * 0.32, 0.05, 440 + i * 40 + fila * 20 + j, lados=7)
                        if fila == 1 and rng.random() < 0.45 and K.fuera[i][1] < 0.0:
                            fleco(p, (x + 0.08, tope - 0.02, fuera), (x + w - 0.08, tope - 0.02, fuera), (0.0, -1.0), 460 + i * 40 + j, largo=(0.08, 0.2))
                    x += w
                    j += 1

    # 5. Pretil bajo de bloques por el lado del canal (el que mira al este), montado sobre el borde.
    canal = [i for i in range(n) if i not in arrimo and K.fuera[i][0] > 0.7]
    vuelve = [(i - 1) % n for i in canal if ((i - 1) % n) not in arrimo and ((i - 1) % n) not in canal]     # y dobla la esquina
    for i in canal + vuelve:
        s, j = (0.3, 0) if i in canal else (K.L[i] - 1.15, 0)
        while s < K.L[i] - 0.25:
            w = rng.uniform(0.42, 0.62)
            if not libre(i, s + w / 2) and rng.random() < 0.85:
                x, z = K.W(i, s + w / 2, 0.07)
                dado(p, x, z, K.rumbo(i) + rng.uniform(-0.06, 0.06), Y, Y + rng.uniform(0.2, 0.3), w - 0.03, 0.28, 480 + i * 10 + j,
                     mat=PC if rng.random() < 0.4 else P)
            s += w
            j += 1

    # 4. Verde: musgo en las juntas, flecos, y la hiedra de hoja amarilla que cuelga por la esquina del frente.
    verde_borde(p, K, remates, Y, 9, fondo=FONDO, hierba=0.3, salta=arrimo)
    iF = min(range(n), key=lambda i: K.fuera[i][1])
    hiedra_en(p, K, iF, 0.25, Y - 0.12, 0.26, 91, hojas=11, cae=0.55, mat=HIEDRA_CLARA, mat2=HIEDRA_CLARA, clara=0.8)
    hiedra_en(p, K, (iF - 1) % n, K.L[(iF - 1) % n] - 0.3, Y - 0.1, 0.22, 92, hojas=9, cae=0.4)
    hiedra_en(p, K, iF, K.L[iF] * 0.62, Y - 0.2, 0.2, 93, hojas=8, cae=0.3)

    torno = (sum(q[0] for q in Q) / len(Q), sum(q[1] for q in Q) / len(Q))
    ENCAJE.append(f"Plataforma_Compuerta: suelo a {Y:.2f}; entablado dentro de " + ", ".join(f"({x:.2f}, {z:.2f})" for (x, z) in Q) +
                  f" (centro, para el torno: ({torno[0]:.2f}, {Y:.2f}, {torno[1]:.2f})); las tablas van a lo largo de ({u[0]:.2f}, {u[1]:.2f}); "
                  f"banco hundido a y ≈ 0,3 por el oeste y el sur-suroeste, sale 0,45–0,6")
    return p


# ================================================================ Refugio: terrazas
#
# Rasgos de la pintura (det-refugio.jpg, cuadrante NO):
#  1. Muro de contención del huerto: sillares en hiladas, con remate de piedras más grandes y musgo encima.
#  2. Arco de dovelas a ras de agua en ese muro, oscuro por dentro.
#  3. Muro bajo (0,55) entre el huerto y la terraza, de sillares con musgo: uno solo para los dos.
#  4. Huerto: bancal de tierra con una franja de hierba alrededor, dentro del remate de piedra.
#  5. Terraza de losas con remate de sillares; hiedra colgando por su muro del suroeste.
#  6. Rellano al pie de la escalera: saliente de bloques grandes con mucho musgo, y una pila de tres bloques en
#     su esquina del sureste.
#  7. Peñasco gris azulado debajo y a la izquierda del rellano, con repisas de musgo: sube más que el rellano.
#  8. Pila de piedra del caño en el muro del este de la terraza, sobre un machón que baja al agua; el agua cae al lago.
#  9. Hiedra y musgo colgando de los remates, sobre todo a la izquierda del arco.
# 10. La piedra sigue bajo el agua.

PILA = {}


def refugio_terrazas():
    p = piece("Refugio_Terrazas")
    YT, cT = AREAS["Terraza del refugio"]
    YH, cH = AREAS["Huerto del refugio"]
    ancho_r, eje_r = CAMINOS["Rellano del refugio"]
    YR = eje_r[0][1]
    T, H, R = Borde(cT), Borde(cH), Borde(cinta(eje_r, ancho_r))
    rng = random.Random(7301)
    FONDO = 0.48

    def ras_de(K, Y, nombre):
        return lambda i, s: cubierto(*K.W(i, s, -0.2), Y, excepto=(nombre,), margen=0.12)

    # Lados con nombre.
    comunes = {i for i in range(H.n) if dentro(T.C, *H.W(i, H.L[i] / 2, -0.15))}          # pie del muro bajo, en el huerto
    muro_bajo = [i for i in range(T.n) if dentro(H.C, *T.W(i, T.L[i] / 2, -0.15))]        # su remate, en la terraza
    hS = min((i for i in range(H.n) if i not in comunes), key=lambda i: H.fuera[i][1])   # muro sur del huerto
    hE = max((i for i in range(H.n) if i not in comunes), key=lambda i: H.fuera[i][0])   # muro este del huerto
    tE = max(range(T.n), key=lambda i: T.fuera[i][0])                                    # muro este de la terraza
    tSW = min((i for i in range(T.n) if i not in muro_bajo), key=lambda i: T.fuera[i][1] + (0.0 if T.L[i] > 1.5 else 9.0))

    # ---- 1, 3, 5 y 6. Remates.
    rem_T = borde_sillares(p, T, YT, rng, fondo=FONDO, ras=ras_de(T, YT, "Terraza del refugio"))
    rem_H = borde_sillares(p, H, YH, rng, fondo=FONDO, ras=ras_de(H, YH, "Huerto del refugio"), salta=comunes, largo=(0.5, 0.76), clara=0.25)
    rem_R = borde_sillares(p, R, YR, rng, fondo=0.5, ras=ras_de(R, YR, "Rellano del refugio"), largo=(0.6, 0.98), alza=(0.01, 0.05))

    # ---- 4 y 5. Suelos (a la altura exacta del plano) y cuerpos.
    suelo(p, T, YT, [(0.0, 0.4, P), (0.4, None, "Adoquin")])
    suelo(p, H, YH, [(0.0, 0.4, P), (0.4, 0.64, MUSGO), (0.64, None, "TierraHuerto")])
    cara(p, [(x, YR - 0.003, z) for (x, z) in R.C], P, (0, 1, 0))
    ARCO = (2.6, 0.4, YH - 5 * HILADA)        # centro a lo largo del muro sur, radio y arranque (en una junta de hiladas)
    nucleo(p, T, YT)
    nucleo(p, H, YH, arcos={hS: [ARCO]})
    nucleo(p, R, YR - 0.003)
    # Relleno de mampostería bajo la escalera de la terraza (la pieza Refugio_Escaleras va encima).
    ancho_e, eje_e = CAMINOS["Escalera de la terraza"]
    nucleo(p, Borde(cinta(eje_e, ancho_e)), YR - 0.4, mete=0.02)

    # ---- 1 y 2. Muro sur del huerto, con su arco a ras de agua; empieza donde acaba el rellano.
    s_ini = 0.0
    while s_ini < H.L[hS] - 1.0 and dentro(R.C, *H.W(hS, s_ini + 0.15, -0.05)):
        s_ini += 0.1
    muro_borde(p, H, hS, YH, 61, s0=s_ini, arcos=[ARCO + (0.2,)], sale=0.09)
    musgo_muro(p, H, hS, 0.05, YH - 0.35, 81, 10, s0=s_ini + 0.2)
    with H.pared(p, hS):
        arco_dovelas(p, ARCO[0], ARCO[2], ARCO[1], 0.2, 0.0, 0.3, 62, n=9)
    muro_borde(p, H, hE, YH, 63, falta=0.45, zocalo=None, sale=0.06, largo=(0.45, 0.8))
    # ---- 3. Muro bajo entre el huerto y la terraza, y muros de la terraza.
    for i in muro_bajo:
        muro_borde(p, T, i, YT, 64 + i, base=YH + 0.01, zocalo=None, sale=0.06)
    muro_borde(p, T, tE, YT, 66, falta=0.45, zocalo=None, sale=0.06, largo=(0.45, 0.8))
    muro_borde(p, T, tSW, YT, 67, base=YH - 0.12, zocalo=None, sale=0.07)
    # ---- 6. Rellano: bloques grandes en su frente y en su testero del este.
    for i in range(R.n):
        f = R.fuera[i]
        if f[1] < -0.25:
            muro_borde(p, R, i, YR, 70 + i, largo=(0.5, 0.85), sale=0.1)
            musgo_muro(p, R, i, 0.4, YR - 0.3, 82 + i, 4)
        elif f[0] > 0.5:
            s_fin = 0.0
            while s_fin < R.L[i] and not dentro(H.C, *R.W(i, s_fin, -0.05)):
                s_fin += 0.1
            muro_borde(p, R, i, YR, 70 + i, s1=s_fin, largo=(0.5, 0.85), sale=0.08, zocalo=None)
            # Pila de tres bloques en la esquina del sureste.
            x, z = R.W(i, 0.3, 0.27)
            y = YR + 0.01
            for j, tam in enumerate(((0.52, 0.3, 0.44), (0.46, 0.27, 0.4), (0.4, 0.24, 0.34))):
                dado(p, x, z, R.rumbo(i) + (0.1, -0.12, 0.06)[j], y - 0.004, y + tam[1], tam[0], tam[2], 170 + j, mat=(P, PC, P)[j], azar=0.014)
                y += tam[1]

    # ---- 8. Pila del caño: en el muro del este de la terraza, bajo la boca de la tubería del depósito.
    s_pila = max(0.6, min(T.L[tE] - 0.8, 1.72))
    with T.pared(p, tE):
        x0, x1 = s_pila - 0.42, s_pila + 0.42
        y_borde = YT - 0.68
        y_cuba = y_borde - 0.62
        # Machón que baja al agua.
        for j in range(6):
            yb = y_cuba - j * HILADA
            sillar(p, x0 + 0.06 + 0.02 * (j % 2), x1 - 0.06 - 0.02 * (j % 2), yb - HILADA, yb, -0.7 + 0.03 * (j % 2), 0.1, P, b=0.03,
                   bisel=("S", "O", "E"), sin=("B", "N"), azar=0.008, semilla=180 + j)
        sillar(p, x0 + 0.1, x1 - 0.1, -1.5, y_cuba - 6 * HILADA, -0.66, 0.1, P, bisel=(), sin=("B", "N", "A"))
        # Cuba: bloque macizo y cuatro piedras de brocal; el fondo, oscuro, y la boca por donde sale el agua, en la cara sur.
        sillar(p, x0, x1, y_cuba, y_borde - 0.12, -0.86, 0.1, PC, b=0.035, bisel=("S", "O", "E"), sin=("B", "N"), azar=0.008, semilla=190)
        cara(p, [(x0 - 0.005, y_borde - 0.5, -0.64), (x0 - 0.005, y_borde - 0.5, -0.3), (x0 - 0.005, y_borde - 0.22, -0.3), (x0 - 0.005, y_borde - 0.22, -0.64)],
             PO, (-1, 0, 0))
        for j, (xa, xb, za, zb) in enumerate(((x0, x1, -0.86, -0.72), (x0, x0 + 0.14, -0.72, 0.02), (x1 - 0.14, x1, -0.72, 0.02), (x0 + 0.14, x1 - 0.14, -0.12, 0.02))):
            sillar(p, xa, xb, y_borde - 0.12, y_borde + rng.uniform(-0.01, 0.012), za, zb, PC if j != 1 else P, b=0.025, bisel=("A",), sin=("B",),
                   azar=0.005, semilla=192 + j)
        cara(p, [(x0 + 0.12, y_borde - 0.1, -0.74), (x1 - 0.12, y_borde - 0.1, -0.74), (x1 - 0.12, y_borde - 0.1, -0.1), (x0 + 0.12, y_borde - 0.1, -0.1)],
             PO, (0, 1, 0))
        # Caño: canalón de piedra en la cara que mira al sur.
        sillar(p, x0 - 0.3, x0 + 0.02, y_borde - 0.64, y_borde - 0.5, -0.58, -0.36, PC, b=0.025, bisel=("A", "O"), sin=(), azar=0.004, semilla=197)
        cojin(p, (s_pila + 0.2, y_borde + 0.0, -0.79), 0.16, 0.06, 0.05, 198)
        fleco(p, (x0 + 0.1, y_cuba, -0.86), (x1 - 0.1, y_cuba, -0.86), (0.0, -1.0), 199, largo=(0.1, 0.3))
    boca = T.W(tE, s_pila - 0.42 - 0.3, -0.47)
    sur = (-T.tg[tE][0], -T.tg[tE][1])
    PILA.update(centro=T.W(tE, s_pila, -0.43), borde=YT - 0.68, boca=(boca[0], YT - 0.68 - 0.5, boca[1]), hacia=sur)
    roca(p, -14.0, 8.35, 2.2, 3.0, 1.25, 1.35, 760, giro=25, musgo=0.35)        # segundo cuerpo del peñasco alto

    # ---- 7. Peñasco: bajo el rellano y la senda, y más alto al oeste y contra el muro de la terraza.
    for k, (x, z, y1, ax, az, giro, verde, mat) in enumerate((
            (-12.55, 5.55, 1.68, 2.5, 2.1, 12, 0.0, ROCA_CLARA),     # bajo el rellano, a la izquierda
            (-11.75, 4.75, 0.95, 1.7, 1.3, -9, 0.3, ROCA),           # escalón delante
            (-13.55, 4.55, 1.35, 2.0, 1.9, 20, 0.0, ROCA_CLARA),     # bajo la senda
            (-14.2, 8.1, 2.6, 1.9, 2.2, -6, 0.33, ROCA_CLARA),       # peñasco alto con musgo
            (-13.4, 9.7, 2.14, 1.7, 1.5, 8, 0.3, ROCA_CLARA),        # contra la esquina de la terraza
            (-12.3, 8.5, 1.9, 1.3, 2.1, -4, 0.36, ROCA_CLARA),       # repisa junto a la escalera
            (-12.0, 9.5, 2.04, 0.9, 0.8, 15, 0.3, ROCA),
            (-14.8, 6.2, 1.3, 1.6, 1.8, 30, 0.3, ROCA),              # al oeste de la senda
            (-10.55, 5.35, 0.45, 1.3, 1.0, 5, 0.3, ROCA),            # roca baja delante del rellano
            (-13.0, 6.9, 1.6, 1.3, 1.2, -14, 0.0, ROCA_CLARA),       # bajo el final de la senda
            (-15.1, 8.0, 1.5, 1.4, 1.6, 22, 0.3, ROCA),              # falda del peñasco alto
            (-12.9, 3.6, 0.6, 1.4, 1.1, -20, 0.3, ROCA))):           # roca baja delante, a la izquierda
        roca(p, x, z, -1.5, y1, ax, az, 700 + k * 3, giro=giro, musgo=verde, mat=mat)

    # ---- 9. Verde.
    verde_borde(p, T, rem_T, YT, 21, fondo=FONDO, hierba=0.45, flecos=0.5)
    verde_borde(p, H, rem_H, YH, 22, fondo=FONDO, hierba=0.55, flecos=0.5, cae=(0.5, 1.0), junta=0.7)
    verde_borde(p, R, rem_R, YR, 23, fondo=0.5, junta=0.9, suelo=0.9, hierba=0.45, flecos=0.7)
    for k in range(18):          # alfombra de musgo sobre el rellano
        x, z = R.W(0, R.L[0] * rand(31, k) * 1.95, 0.35 + 0.95 * rand(32, k))
        if dentro(meter(R.C, 0.2), x, z) and pisable(x, z, 0.1, excepto=("Rellano del refugio",)) is None:
            cojin(p, (x, YR - 0.01, z), 0.24 + 0.2 * rand(33, k), 0.16 + 0.14 * rand(34, k), 0.035, 950 + k, lados=7)
    # Manto de musgo del rellano: una lámina a ras, de borde irregular, que deja la piedra a la vista por las orillas.
    manto = []
    for k in range(12):
        a = 2 * math.pi * k / 12
        manto.append(R.W(0, 1.5 + math.cos(a) * (1.1 + 0.3 * rand(36, k)), 0.8 + math.sin(a) * (0.42 + 0.14 * rand(37, k))))
    cara(p, [(x, YR + 0.016, z) for (x, z) in manto], MUSGO, (0, 1, 0))
    hiedra_en(p, T, tSW, T.L[tSW] * 0.5, YT - 0.32, 0.4, 49, hojas=16, cae=0.5)
    hiedra_en(p, H, hS, max(s_ini + 0.35, 0.9), YH - 0.2, 0.3, 41, hojas=12, cae=0.7)
    hiedra_en(p, H, hS, ARCO[0] - 0.75, YH - 0.16, 0.34, 42, hojas=14, cae=0.9, mat=HIEDRA_CLARA, mat2=HIEDRA, clara=0.4)
    hiedra_en(p, H, hS, ARCO[0] + 0.9, YH - 0.3, 0.22, 43, hojas=8, cae=0.35)
    for k, i in enumerate(muro_bajo):
        hiedra_en(p, T, i, T.L[i] * 0.55, YT - 0.12, 0.3, 44 + k, hojas=12, cae=0.3)
    hiedra_en(p, T, tSW, T.L[tSW] * 0.3, YT - 0.14, 0.34, 47, hojas=14, cae=0.35)
    hiedra_en(p, T, tSW, T.L[tSW] * 0.72, YT - 0.1, 0.3, 48, hojas=12, cae=0.3, mat=HIEDRA_CLARA, mat2=HIEDRA, clara=0.4)

    c = PILA["centro"]
    b = PILA["boca"]
    ENCAJE.append(f"Refugio_Terrazas: pila del caño en el muro del este de la terraza, centro ({c[0]:.2f}, {c[1]:.2f}), brocal a y = {PILA['borde']:.2f} "
                  f"(agua de la pila a {PILA['borde'] - 0.05:.2f}); el caño sale por su cara sur: boca en ({b[0]:.2f}, {b[1]:.2f}, {b[2]:.2f}), "
                  f"apunta a ({sur[0]:.2f}, {sur[1]:.2f}); el agua cae al lago en ≈ ({b[0] + sur[0] * 0.25:.2f}, 0, {b[2] + sur[1] * 0.25:.2f})")
    ENCAJE.append(f"Refugio_Terrazas: arco a ras de agua en el muro sur del huerto, centro en ({H.W(hS, ARCO[0])[0]:.2f}, {H.W(hS, ARCO[0])[1]:.2f}), "
                  f"0,8 de ancho, arranque a {ARCO[2]:.2f} y clave a {ARCO[2] + ARCO[1]:.2f}")
    return p


# ================================================================ Refugio: escalera de la terraza
#
# Rasgos de la pintura (det-refugio.jpg):
#  1. Peldaños de piedra clara y gastada, en dos o tres losas cada uno.
#  2. Sube del rellano a la terraza pegada al costado oeste del huerto.
#  3. Dados de piedra a los lados, escalonados con los peldaños.
#  4. Un pilar de dos bloques a cada lado en lo alto, donde llega al muro bajo.
#  5. Musgo sobre los dados y hiedra por el murete del oeste.
#  6. Mampostería debajo.


def cerca_de_paso(propio):
    """Función (x, z, y) → ¿hay ahí otra superficie pisable a la que se pasa andando desde la altura y?"""
    def estorba(x, z, y):
        h = pisable(x, z, 0.05, excepto=propio)
        return h is not None and abs(h - y) < 0.4
    return estorba


def refugio_escaleras():
    p = piece("Refugio_Escaleras")
    ancho, pts = CAMINOS["Escalera de la terraza"]
    propio = ("Escalera de la terraza",)
    esc = Escalera(pts)
    cam = esc.cam
    medio = ancho / 2
    vuelo = vuelo_libre(esc, medio, propio, maximo=0.3)
    s0, s1 = cam.s_altura(esc.h0 + 0.005), cam.s_altura(esc.h1 - 0.005)          # el tramo que sube
    # 1. Peldaños. 6. Mampostería debajo, hasta más abajo del rellano.
    peldanos(p, esc, medio, 31, sobra=0.04, losas=(2, 3))
    base = esc.h0 - 0.5
    macizo(p, esc, medio, base, base, 32, vuelo=vuelo, tapas=(False, False))
    # 3. Dados a los lados: solo donde no se pasa andando a otra superficie.
    puestos = muretes(p, esc, medio, 33, cubre=0.92, alto=(0.16, 0.36), largo=(0.4, 0.62), vuelo=vuelo, evita=cerca_de_paso(propio),
                      desde=s0 - 0.15, hasta=s1 + 0.1)
    # 4. Un bloque más alto al pie, por el oeste (en la pintura, el arranque del murete con hiedra).
    v = vuelo(s0 + 0.5, 1)
    x, z = cam.lado(s0 + 0.5, medio + v + 0.02)
    dado(p, x, z, cam.rumbo_en(s0), esc.h0 - 0.3, esc.h0 + 0.5, 0.42, 0.34, 36, mat=P, azar=0.012)
    cojin(p, (x, esc.h0 + 0.49, z), 0.13, 0.1, 0.05, 39)
    # 5. Verde.
    for k, (x, z, y, lado) in enumerate(puestos):
        if rand(35, k) < 0.5:
            cojin(p, (x, y - 0.012, z), 0.14, 0.09, 0.04, 340 + k)
    oeste = [q for q in puestos if q[3] > 0]
    for k, (x, z, y, lado) in enumerate(oeste[1::2]):
        mata_hiedra(p, (x - 0.16, y - 0.12, z), (-1.0, 0.0, -0.25), 0.2, 350 + k, hojas=8, cae=0.3)

    libre = ancho - sum(max(0.0, 0.2 - vuelo((s0 + s1) / 2, lado)) for lado in (1, -1))
    a, b = cam.punto(s0), cam.punto(s1)
    ENCAJE.append(f"Refugio_Escaleras: {esc.n} peldaños de {esc.c:.3f}; sube de ({a[0]:.2f}, {a[1]:.2f}, {a[2]:.2f}) a ({b[0]:.2f}, {b[1]:.2f}, {b[2]:.2f}); "
                  f"ancho de la cinta {ancho:.2f}, libre entre dados ≈ {libre:.2f}")
    return p


# ================================================================ Escalera del risco y subida
#
# Rasgos de la pintura (det-escalera-risco.jpg):
#  1. Peldaños de piedra clara y gastada, cada uno en dos o tres losas, con las juntas marcadas.
#  2. Muretes de sillares desiguales a los lados, escalonados con la pendiente; alguno falta.
#  3. Primer tramo hacia el norte-noroeste y giro a la derecha: los peldaños se abren en abanico.
#  4. Pilares de dos bloques en el giro.
#  5. Muro de contención de sillares en hiladas bajo el primer tramo y el giro, por la izquierda.
#  6. Segundo tramo, largo, hacia el noreste, con mampostería debajo por la derecha, hasta la roca.
#  7. Roca gris azulada debajo, en bloques facetados con repisas de musgo.
#  8. Musgo en lo alto de los muretes.
#  9. La subida (no está en la pintura): peldaños anchos pegados al risco, con pretil al oeste, desde un rellano
#     de losas junto a la terraza del relojero hasta el rincón de atrás del techo de la compuerta.
# 10. Arriba, la escalera sigue un rellano más allá del final del plano, entre rocas, hacia las Cumbres.


def columna_roca(p, x, z, y_top, y_base, ancho, semilla, hacia=(0.0, -1.0), excepto=(), crece=0.28, verde=0.3):
    """Columna de peñascos apilados de arriba abajo, cada uno más ancho y más salido hacia `hacia` (x, z): el
    risco que sostiene una escalera, con repisas."""
    rng = random.Random(semilla * 911 + 7)
    y, k = y_top, 0
    while y > y_base + 0.4:
        alto = rng.uniform(1.4, 2.2)
        if y - alto < y_base + 0.7:
            alto = y - y_base
        w = ancho + crece * k + rng.uniform(-0.15, 0.25)
        d = ancho * rng.uniform(0.85, 1.1) + crece * k
        cx = x + hacia[0] * 0.25 * k + rng.uniform(-0.2, 0.2)
        cz = z + hacia[1] * 0.25 * k + rng.uniform(-0.2, 0.2)
        roca(p, cx, cz, y - alto, y - (rng.uniform(0.0, 0.15) if k else 0.0), w, d, semilla * 13 + k, giro=rng.uniform(-20, 20),
             musgo=verde if rng.random() < 0.6 else 0.0, excepto=excepto, mat=ROCA_CLARA if k == 0 else ROCA)
        y -= alto
        k += 1


def escalera_risco():
    p = piece("Escalera_Risco")
    ancho_e, pts_e = CAMINOS["Escalera del risco"]
    ancho_s, pts_s = CAMINOS["Subida al risco"]
    rng = random.Random(9203)

    # ---------------------------------------------------------------- Escalera del risco
    propio = ("Escalera del risco",)
    esc = Escalera(pts_e, suave=0.5)
    cam = esc.cam
    me = ancho_e / 2
    vuelo = vuelo_libre(esc, me, propio, maximo=0.14)
    s_sube = cam.s_altura(esc.h0 + 0.005)                 # antes va llana, dentro del techo de la compuerta
    k_giro = max(range(1, len(cam.rumbo)), key=lambda i: abs(cam.rumbo[i] - cam.rumbo[i - 1]))
    s_giro = cam.acum[k_giro]

    def falda(s):
        return cam.altura(s) - 1.3

    # 1 y 3. Peldaños. 5 y 6. Mampostería debajo, con los sillares modelados en las dos caras que se ven.
    peldanos(p, esc, me, 41, sobra=0.06, losas=(2, 3))
    macizo(p, esc, me, falda, falda, 42, vuelo=vuelo, tapas=(False, True))
    sillares_muro(p, esc, me, 1, 44, s_sube + 0.2, s_giro + 0.2, falda, cubre=0.75, vuelo=vuelo, sale=(0.02, 0.05))
    sillares_muro(p, esc, me, -1, 45, s_giro + 0.6, cam.largo - 0.1, falda, cubre=0.66, vuelo=vuelo, sale=(0.02, 0.05))
    # 2. Muretes: bloques bajos y desiguales, con huecos.
    puestos = muretes(p, esc, me, 43, cubre=0.72, alto=(0.05, 0.28), fondo=(0.2, 0.27), largo=(0.36, 0.6), vuelo=vuelo,
                      evita=cerca_de_paso(propio), desde=s_sube + 0.1)
    # 4. Pilares de dos bloques: por dentro del giro y, pasado el giro, por fuera.
    for (s, lado, alto) in ((s_giro - 0.1, -1, 0.74), (s_giro + 1.0, 1, 0.64)):
        x, z = cam.lado(s, lado * (me + vuelo(s, lado) - 0.13))
        y = esc.nivel(s)
        dado(p, x, z, cam.rumbo_en(s), y - 0.3, y + alto * 0.56, 0.34, 0.32, 460 + int(s * 10), mat=P, azar=0.012)
        dado(p, x, z, cam.rumbo_en(s) + 0.13, y + alto * 0.56 - 0.004, y + alto, 0.3, 0.28, 470 + int(s * 10), mat=PA if lado < 0 else P, azar=0.014)
    # 10. Rellano de arriba, más allá del final del plano, entre dos rocas.
    L = cam.largo
    fin = [cam.lado(L, me + 0.03), cam.lado(L, -me - 0.03), cam.lado(L + 1.1, -me + 0.12), cam.lado(L + 1.1, me - 0.2)]
    medio_x = [((fin[0][0] + fin[1][0]) / 2, (fin[0][1] + fin[1][1]) / 2), ((fin[2][0] + fin[3][0]) / 2, (fin[2][1] + fin[3][1]) / 2)]
    prisma(p, [fin[0], medio_x[0], medio_x[1], fin[3]], esc.h1 - 0.3, esc.h1 - 0.004, PC, b=0.024)
    prisma(p, [medio_x[0], fin[1], fin[2], medio_x[1]], esc.h1 - 0.3, esc.h1 - 0.008, P, b=0.024)
    for k, (s, lado, sube) in enumerate(((L + 0.3, 1, 0.45), (L + 0.5, -1, 0.3), (L + 1.9, 1, 0.8), (L + 2.1, -1, 0.6))):
        x, z = cam.lado(s, lado * (me + 1.15))
        roca(p, x, z, esc.h1 - 1.6, esc.h1 + sube, 2.3, 2.1, 580 + k * 3, giro=25 * k - 10, musgo=0.3, excepto=propio)
    # 7. Roca debajo: columnas de peñascos bajo la escalera, que salen hacia el lado que mira a la cámara.
    for k, s in enumerate((1.3, 3.0, 4.7, 6.4, 8.1, 9.8, L + 0.5)):
        x, _y, z = cam.punto(s)
        r = cam.rumbo_en(min(s, L))
        derecha = (math.sin(r), -math.cos(r))
        columna_roca(p, x + derecha[0] * 0.35, z + derecha[1] * 0.35, cam.altura(s) - 1.05, -0.5, 2.8, 600 + k, hacia=derecha, excepto=propio)
    # 8. Musgo: sobre los muretes, en manchas por el muro de la derecha y hierba que cuelga de él.
    for k, (x, z, y, lado) in enumerate(puestos):
        if rand(48, k) < 0.4:
            cojin(p, (x, y - 0.012, z), 0.15, 0.1, 0.045, 480 + k)
    s, k = s_giro + 0.9, 0
    while s < L - 0.3:
        r = cam.rumbo_en(s)
        fuera = (math.sin(r), 0.0, -math.cos(r))
        x, z = cam.lado(s, -(me + vuelo(s, -1) + 0.085))
        y = cam.altura(s) - 0.35 - 0.7 * rand(49, k)
        mancha(p, (x, y, z), fuera, 0.14 + 0.08 * rand(50, k), 0.06 + 0.1 * rand(51, k), 500 + k)
        if k % 2 == 0:
            colgante(p, (x, cam.altura(s) - 0.2, z), (fuera[0], fuera[2]), 0.4 + 0.4 * rand(52, k), 520 + k)
        s += 0.85
        k += 1

    # ---------------------------------------------------------------- Subida al risco
    propio_s = ("Subida al risco",)
    sub = Escalera(pts_s[1:], suave=0.4)                  # desde el codo: el primer tramo es el rellano de abajo
    cs = sub.cam
    ms = ancho_s / 2
    vuelo_s = vuelo_libre(sub, ms, propio_s, maximo=0.12)

    def falda_s(s):
        return cs.altura(s) - 1.25

    peldanos(p, sub, ms, 51, sobra=0.04, losas=(2, 2), b=0.022)
    macizo(p, sub, ms, falda_s, falda_s, 52, vuelo=vuelo_s, tapas=(True, False))
    puestos_s = muretes(p, sub, ms, 53, lados=(-1,), cubre=0.75, alto=(0.06, 0.24), fondo=(0.2, 0.26), largo=(0.4, 0.66), vuelo=vuelo_s,
                        evita=cerca_de_paso(propio_s), desde=0.45)
    # Rellano de abajo: losas a la altura de la terraza del relojero, sobre un machón.
    a0, a1 = (pts_s[0][0], pts_s[0][2]), (pts_s[1][0], pts_s[1][2])
    Y0 = pts_s[0][1]
    with pared(p, a0, a1) as largo0:
        xa, xb = 0.42, largo0 + ms
        cx = [xa, xa + (xb - xa) * 0.48, xb]
        cz = [-ms - 0.04, 0.05, ms + 0.04]
        for i in range(2):
            for j in range(2):
                sillar(p, cx[i] + 0.005, cx[i + 1] - 0.005, Y0 - 0.26, Y0 - 0.004 - rng.uniform(0.0, 0.004), cz[j] + 0.005, cz[j + 1] - 0.005,
                       PC if (i + j) % 2 else P, b=0.024, bisel=("A",), sin=("B",), azar=0.004, semilla=560 + i * 2 + j)
        sillar(p, xa + 0.03, xb - 0.03, -1.5, Y0 - 0.2, -ms, ms, P, bisel=(), sin=("B", "A"))
        for j in range(3):          # pretil del rellano por el norte
            sillar(p, xa + 0.2 + j * 0.58, xa + 0.72 + j * 0.58, Y0 - 0.1, Y0 + rng.uniform(0.2, 0.34), ms - 0.2, ms + 0.08, PC if j % 2 else P,
                   b=0.03, bisel=("A", "vertical"), sin=("B",), azar=0.01, semilla=570 + j)
    # Roca: debajo, y por encima al este (el risco al que va pegada).
    for k, s in enumerate((0.9, 2.5, 4.1, 5.7, 7.3)):
        x, _y, z = cs.punto(s)
        r = cs.rumbo_en(s)
        este = (-math.sin(r), math.cos(r))
        columna_roca(p, x + este[0] * 0.3, z + este[1] * 0.3, cs.altura(s) - 1.05, -0.5, 2.0, 650 + k, hacia=(-este[0], -este[1]),
                     excepto=propio_s, crece=0.2)
    for k, (s, sube) in enumerate(((1.4, 1.1), (3.6, 0.7), (5.8, 1.3))):
        x, z = cs.lado(s, ms + 1.05)
        roca(p, x, z, cs.altura(s) - 1.6, cs.altura(s) + sube, 1.3, 1.5, 680 + k * 3, giro=15 * k - 10, musgo=0.3, excepto=())
    for k, (x, z, y, lado) in enumerate(puestos_s):
        if rand(58, k) < 0.4:
            cojin(p, (x, y - 0.012, z), 0.15, 0.1, 0.045, 590 + k)

    a, b = cam.punto(s_sube), cam.punto(L)
    c, d = cs.punto(0.0), cs.punto(cs.s_altura(sub.h1 - 0.005))
    ENCAJE.append(f"Escalera_Risco: escalera del risco, {esc.n} peldaños de {esc.c:.3f}; sube de ({a[0]:.2f}, {a[1]:.2f}, {a[2]:.2f}) a "
                  f"({b[0]:.2f}, {b[1]:.2f}, {b[2]:.2f}); giro en ({cam.punto(s_giro)[0]:.2f}, {cam.punto(s_giro)[2]:.2f}); cinta de {ancho_e:.2f}; "
                  f"mampostería hasta 1,3 por debajo y roca propia hasta el agua")
    ENCAJE.append(f"Escalera_Risco: subida, {sub.n} peldaños de {sub.c:.3f}; sube de ({c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f}) a "
                  f"({d[0]:.2f}, {d[1]:.2f}, {d[2]:.2f}); cinta de {ancho_s:.2f}; rellano de abajo a y = {Y0:.2f} entre "
                  f"({a0[0]:.2f}, {a0[1]:.2f}) y ({a1[0]:.2f}, {a1[1]:.2f})")
    return p


# ================================================================ Ruinas: arco del oeste y acueductos
#
# Las alturas salen de la pintura con la fórmula del plano (§1): el arco del oeste mide 2,3 m en su punto más
# alto, el acueducto A 2,3 y el B 2,2; el catálogo decía 3,2–3,5. Con SUMERGIDA_RUINAS_ALTO=1.4 en el entorno
# se estiran en vertical hasta las del catálogo.

H_RUINA = 0.26 * float(os.environ.get("SUMERGIDA_RUINAS_ALTO", "1.0"))


def ruina(p, x0, perfil, semilla, fondo=0.8, arcos=(), largo=(0.4, 0.7), clara=0.3, falta=0.03):
    """Muro en ruinas por hiladas, en el marco de la pieza: va desde x0 hacia +x con el frente en z = −fondo/2,
    mirando a −z. `perfil` = [(ancho del tramo, hiladas que quedan en pie)]: el contorno roto de arriba.
    arcos = [(centro x, radio, hiladas hasta el arranque, canto, dovelas, índices de las que faltan)].
    Los sillares cogen todo el grueso del muro y llevan todas sus caras: la ruina se ve por delante, por los
    testeros y por arriba. Devuelve la función tope(x) = altura del muro en x."""
    tramos, x = [], x0
    for (w, n) in perfil:
        tramos.append((x, x + w, n))
        x += w
    x1 = x
    zf = -fondo / 2
    huecos_arco = [(cx, r, ys * H_RUINA, canto) for (cx, r, ys, canto, _n, _f) in arcos]

    def hay(xq, j):
        """¿Hay piedra en el punto xq de la hilada j?"""
        if xq <= x0 or xq >= x1 or j < 0:
            return False
        if not any(a <= xq < b and n > j for (a, b, n) in tramos):
            return False
        ya, yb = j * H_RUINA, (j + 1) * H_RUINA
        for (cx, r, ys, canto) in huecos_arco:
            h = hueco_arco(cx, r, ys, canto, ya, yb)
            if h and h[0] < xq < h[1]:
                return False
        return True

    for j in range(max(n for (_a, _b, n) in tramos)):
        ya, yb = j * H_RUINA, (j + 1) * H_RUINA
        huecos = [(a, b) for (a, b, n) in tramos if n <= j]
        huecos += [h for h in (hueco_arco(cx, r, ys, canto, ya, yb) for (cx, r, ys, canto) in huecos_arco) if h]

        def bisel(xa, xb, j=j):
            caras = ["S"]
            if not (hay((xa + xb) / 2, j + 1) and hay(xa + 0.04, j + 1) and hay(xb - 0.04, j + 1)):
                caras.append("A")
            if not hay(xa - 0.04, j):
                caras.append("O")
            if not hay(xb + 0.04, j):
                caras.append("E")
            return tuple(caras)

        hilada(p, x0, x1, ya, yb, semilla * 41 + j, z0=zf, fondo=fondo, largo=largo, clara=clara, sale=0.04, b=0.03, bisel=bisel, sin=("B",),
               huecos=huecos, falta=falta if j > 1 else 0.0, azar=0.008)
    for k, (cx, r, ys, canto, n, faltan) in enumerate(arcos):
        arco_dovelas(p, cx, ys * H_RUINA, r, canto, zf, fondo / 2, semilla * 7 + k, n=n, faltan=faltan, sale=0.03, sin=())
    # Lo hundido: un zócalo liso bajo cada machón.
    x, paso, desde = x0, 0.05, None
    while x <= x1 + paso:
        solido = hay(x + paso / 2, 0)
        if solido and desde is None:
            desde = x
        if not solido and desde is not None:
            sillar(p, desde - 0.04, x + 0.04, -1.5, 0.02, zf - 0.06, fondo / 2 + 0.06, P, b=0.04, bisel=("AS", "AO", "AE"), sin=("B",))
            desde = None
        x += paso

    def tope(xq):
        return max([n for (a, b, n) in tramos if a <= xq < b] or [0]) * H_RUINA

    return tope


def verde_ruina(p, tope, sitios, fondo, semilla):
    """Cojines de musgo en lo alto del muro, en los x dados."""
    for k, x in enumerate(sitios):
        y = tope(x)
        if y > 0.1:
            cojin(p, (x, y - 0.012, 0.03 * ((k % 3) - 1)), 0.2, fondo * 0.3, 0.06, semilla + k, lados=7)


# Arco del oeste. Rasgos (det-arco-oeste.jpg):
#  1. Arco grande de dovelas con clave, a la izquierda, sobre dos machones.
#  2. Muro encima del arco, más alto a la izquierda, con un bloque que sobresale arriba.
#  3. Machón central ancho, cubierto de hiedra de hoja amarilla que cuelga desde lo alto.
#  4. Arco pequeño a la derecha, bajo, con sus dovelas.
#  5. Muro bajo encima del arco pequeño, con un bloque más alto; machón derecho roto, más bajo aún.
#  6. Contorno de arriba en escalones: faltan sillares.
#  7. Grueso del muro a la vista en el testero derecho.
#  8. Bloques caídos en el agua, delante y a la derecha.
#  9. Musgo en lo alto y en las juntas.
# 10. Sigue bajo el agua.

def arco_ruina_oeste():
    p = piece("Arco_Ruina_Oeste")
    F, X0 = 0.8, -1.8
    perfil = [(0.2, 7), (0.3, 8), (0.3, 9), (0.45, 9), (0.45, 8), (0.5, 8), (0.25, 7), (0.3, 7), (0.2, 6), (0.3, 7), (0.1, 6), (0.25, 5)]
    arcos = [(X0 + 1.3, 0.55, 3, 0.26, 9, ()), (X0 + 2.93, 0.21, 3, 0.18, 7, ())]
    tope = ruina(p, X0, perfil, 11, fondo=F, arcos=arcos, largo=(0.32, 0.54))
    # 8. Bloques caídos.
    dado(p, -0.28, -0.78, 0.2, -0.5, 0.42, 0.34, 0.3, 111, mat=P, azar=0.014)
    dado(p, -0.28, -0.78, 0.5, 0.416, 0.7, 0.3, 0.27, 112, mat=PC, azar=0.014)
    dado(p, 2.28, 0.1, -0.2, -0.5, 0.5, 0.5, 0.46, 113, mat=P, azar=0.016)
    cojin(p, (2.28, 0.49, 0.1), 0.17, 0.15, 0.05, 114)
    dado(p, 2.05, -0.62, 0.5, -0.5, 0.16, 0.44, 0.36, 115, mat=PC, azar=0.016)
    # 3 y 9. Hiedra y musgo.
    mata_hiedra(p, (0.42, tope(0.42) - 0.12, -F / 2 - 0.06), (0.0, 0.0, -1.0), 0.44, 121, hojas=20, cae=0.95, mat=HIEDRA_CLARA, mat2=HIEDRA, clara=0.35)
    mata_hiedra(p, (0.62, tope(0.62) - 0.75, -F / 2 - 0.06), (0.0, 0.0, -1.0), 0.3, 122, hojas=12, cae=0.6)
    mata_hiedra(p, (0.3, tope(0.3) + 0.03, 0.0), (0.0, 1.0, -0.2), 0.36, 123, hojas=12, mat=HIEDRA_CLARA, mat2=HIEDRA, clara=0.4)
    mata_hiedra(p, (-1.5, tope(-1.5) - 0.2, -F / 2 - 0.06), (0.0, 0.0, -1.0), 0.3, 124, hojas=12, cae=0.7, mat=HIEDRA_CLARA, mat2=HIEDRA, clara=0.4)
    mata_hiedra(p, (-1.55, tope(-1.55) + 0.03, 0.0), (0.0, 1.0, -0.2), 0.3, 126, hojas=10)
    mata_hiedra(p, (-1.86, tope(-1.7) - 0.5, 0.0), (-1.0, 0.0, -0.2), 0.3, 127, hojas=10, cae=0.6)
    mata_hiedra(p, (1.62, tope(1.62) - 0.15, -F / 2 - 0.06), (0.0, 0.0, -1.0), 0.2, 125, hojas=8, cae=0.4, mat=HIEDRA_CLARA, mat2=HIEDRA, clara=0.4)
    verde_ruina(p, tope, (-1.5, -0.75, -0.2, 0.95, 1.3, 1.65), F, 130)
    fleco(p, (-1.2, tope(-1.0) - 0.02, -F / 2 - 0.03), (-0.4, tope(-1.0) - 0.02, -F / 2 - 0.03), (0.0, -1.0), 140, largo=(0.1, 0.28))
    return p


# Acueductos. Rasgos (det-acueducto-a.jpg, det-acueducto-b.jpg):
#  1. Arcos altos y estrechos de dovelas sobre machones esbeltos.
#  2. Impostas: una hilada clara que sobresale en el arranque de los arcos.
#  3. Muro encima de los arcos con el borde de arriba roto, a distintas alturas.
#  4. Un vano caído: queda medio arco volando y el hueco hasta el trozo siguiente (A); un extremo que baja en
#     escalones hasta el agua (B).
#  5. Trozo más bajo y macizo con su arco, a la derecha (A); arco pequeño y bajo junto al grande (B).
#  6. Musgo y matas en lo alto.
#  7. Grueso del muro a la vista en los testeros y dentro de los arcos.
#  8. Siguen bajo el agua.

def acueducto_a():
    p = piece("Acueducto_A")
    F, X0 = 0.9, -2.9
    perfil = [(0.4, 7), (0.4, 8), (0.35, 8), (0.3, 9), (0.45, 10), (0.7, 10), (0.45, 10), (0.25, 10), (0.15, 9), (0.6, 0), (0.25, 6),
              (0.45, 8), (0.75, 8), (0.3, 7)]
    arcos = [(X0 + 0.775, 0.35, 5, 0.22, 9, ()), (X0 + 2.075, 0.35, 6, 0.24, 9, ()), (X0 + 3.375, 0.35, 6, 0.24, 9, (0, 1, 2, 3, 4)),
             (X0 + 5.0, 0.34, 4, 0.22, 9, ())]
    tope = ruina(p, X0, perfil, 21, fondo=F, arcos=arcos, largo=(0.3, 0.52))
    # 2. Impostas en los dos machones altos.
    for k, (xa, xb) in enumerate(((1.125, 1.725), (2.425, 3.025))):
        sillar(p, X0 + xa - 0.05, X0 + xb + 0.05, 6 * H_RUINA - 0.13, 6 * H_RUINA + 0.012, -F / 2 - 0.08, F / 2 + 0.08, PC, b=0.03, bisel=("todo",),
               sin=(), azar=0.006, semilla=210 + k)
    # Bloques caídos del vano roto.
    dado(p, X0 + 3.75, -0.15, 0.3, -0.5, 0.22, 0.5, 0.4, 215, mat=P, azar=0.016)
    dado(p, X0 + 3.62, 0.3, -0.5, -0.5, 0.1, 0.42, 0.36, 216, mat=PC, azar=0.016)
    # 6. Verde.
    verde_ruina(p, tope, (X0 + 0.6, X0 + 1.0, X0 + 1.65, X0 + 2.2, X0 + 2.8, X0 + 4.5, X0 + 4.95, X0 + 5.3), F, 220)
    for k, (x, r, cae) in enumerate(((X0 + 0.95, 0.24, 0.4), (X0 + 2.4, 0.3, 0.55), (X0 + 4.6, 0.3, 0.6), (X0 + 5.45, 0.24, 0.45))):
        mata_hiedra(p, (x, tope(x) - 0.1, -F / 2 - 0.06), (0.0, 0.0, -1.0), r, 230 + k, hojas=10, cae=cae, mat=HIEDRA_CLARA if k % 2 else HIEDRA,
                    mat2=HIEDRA if k % 2 else HIEDRA_CLARA, clara=0.45)
    mata_hiedra(p, (X0 + 4.9, tope(X0 + 4.9) + 0.03, 0.0), (0.0, 1.0, -0.2), 0.4, 240, hojas=12, mat=HIEDRA_CLARA, mat2=HIEDRA, clara=0.4)
    return p


def acueducto_b():
    p = piece("Acueducto_B")
    F, X0 = 0.9, -1.5
    perfil = [(0.3, 8), (0.45, 9), (0.55, 9), (0.45, 8), (0.45, 6), (0.3, 5), (0.2, 4), (0.17, 2), (0.13, 1)]
    arcos = [(X0 + 0.675, 0.375, 6, 0.24, 9, ()), (X0 + 2.05, 0.3, 3, 0.2, 7, ())]
    tope = ruina(p, X0, perfil, 31, fondo=F, arcos=arcos, largo=(0.36, 0.62))
    sillar(p, X0 + 1.0, X0 + 1.8, 5 * H_RUINA - 0.13, 5 * H_RUINA + 0.012, -F / 2 - 0.08, F / 2 + 0.08, PC, b=0.03, bisel=("todo",), sin=(),
           azar=0.006, semilla=310)
    dado(p, X0 + 3.25, 0.1, 0.4, -0.5, 0.2, 0.46, 0.4, 315, mat=P, azar=0.016)
    verde_ruina(p, tope, (X0 + 0.5, X0 + 1.1, X0 + 1.55, X0 + 2.0, X0 + 2.35), F, 320)
    for k, (x, r, cae) in enumerate(((X0 + 0.25, 0.22, 0.4), (X0 + 1.4, 0.3, 0.6), (X0 + 2.3, 0.22, 0.35))):
        mata_hiedra(p, (x, tope(x) - 0.1, -F / 2 - 0.06), (0.0, 0.0, -1.0), r, 330 + k, hojas=10, cae=cae, mat=HIEDRA_CLARA if k % 2 else HIEDRA,
                    mat2=HIEDRA if k % 2 else HIEDRA_CLARA, clara=0.45)
    return p


# ================================================================ Bloques sueltos


def bloque_suelto_a():
    """Sillar suelto de 0,62 × 0,36 × 0,44 con musgo encima."""
    p = piece("Bloque_Suelto_A")
    sillar(p, -0.31, 0.31, 0.0, 0.36, -0.22, 0.22, P, b=0.035, bisel=("todo",), sin=("B",), azar=0.014, semilla=1)
    cojin(p, (0.08, 0.35, 0.02), 0.2, 0.13, 0.045, 2)
    return p


def bloque_suelto_b():
    """Dos sillares apilados, el de arriba girado: 0,54 × 0,56 × 0,4."""
    p = piece("Bloque_Suelto_B")
    sillar(p, -0.27, 0.27, 0.0, 0.3, -0.2, 0.2, PC, b=0.035, bisel=("todo",), sin=("B",), azar=0.014, semilla=3)
    p.push(0.03, 0.296, 0.01, yaw=14.0)
    sillar(p, -0.22, 0.22, 0.0, 0.26, -0.17, 0.17, P, b=0.03, bisel=("todo",), sin=("B",), azar=0.014, semilla=4)
    p.pop()
    return p


# ================================================================ Piezas y exportación

PIEZAS = [muelle, refugio_terrazas, refugio_escaleras, plataforma_compuerta, escalera_risco, arco_ruina_oeste, acueducto_a, acueducto_b,
          bloque_suelto_a, bloque_suelto_b]

for hacer in PIEZAS:
    hacer()

for linea in ENCAJE:
    print("[encaje] " + linea)

if os.environ.get("SUMERGIDA_CARAS"):
    # Las caras traseras no se dibujan en el juego: tampoco en la vista previa, para ver los fallos.
    bpy.context.scene.display.shading.show_backface_culling = True

termina_aldea(collection_name="SumergidaPiedra", view="sur")


# ---------------------------------------------------------------- vista con la cámara de la pintura
#
# Con SUMERGIDA_PINTURA=<carpeta> se renderiza además cada pieza en su sitio del plano con la cámara de la pintura
# (plano §1) y recortada por su mismo rectángulo del catálogo: <carpeta>/<pieza>_pintura.png se compara casi a
# píxel con el recorte (`cmp_pieza.sh`). SUMERGIDA_PINTURA_SOLO="Muelle,Acueducto_A" limita las piezas.

# pieza → (recorte ancho, alto, x, y), piezas que se montan juntas y, para las sueltas, (px, py, giro) del plano.
RECORTES = {
    "Muelle": ((520, 240, 270, 785), ("Muelle",), None),
    "Refugio_Terrazas": ((400, 230, 100, 200), ("Refugio_Terrazas", "Refugio_Escaleras"), None),
    "Plataforma_Compuerta": ((280, 180, 1090, 540), ("Plataforma_Compuerta",), None),
    "Escalera_Risco": ((330, 420, 1206, 0), ("Escalera_Risco",), None),
    # Las sueltas, donde la pintura tiene su línea de agua (el plano da (180, 602), (560, 185) y (850, 215)) y con el giro
    # con el que la pintura las enseña.
    "Arco_Ruina_Oeste": ((200, 170, 90, 470), ("Arco_Ruina_Oeste",), (184, 612, 22.0)),
    "Acueducto_A": ((250, 160, 440, 90), ("Acueducto_A",), (566, 207, 10.0)),
    "Acueducto_B": ((150, 140, 800, 130), ("Acueducto_B",), (862, 240, -14.0)),
}


def vistas_pintura(carpeta, solo=None):
    import sumergida_plano as sp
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
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Fondo")
    scene.world.color = (0.05, 0.30, 0.30)
    datos = bpy.data.cameras.new("Pintura")
    datos.type = "PERSP"
    datos.sensor_fit = "HORIZONTAL"
    datos.sensor_width = 36.0
    datos.lens = sp.F * 36.0 / sp.ANCHO
    datos.shift_x, datos.shift_y = 0.0, -(-sp.H0 + 512.0) / sp.ANCHO
    datos.clip_start, datos.clip_end = 8.0, 400.0
    camara = bpy.data.objects.new("Pintura", datos)
    scene.collection.objects.link(camara)
    camara.location = U(0.0, sp.CAM_H, -sp.D0)
    camara.rotation_euler = (math.radians(90), 0.0, math.radians(180))
    scene.camera = camara
    for o in scene.collection.objects:
        if o.name.startswith("_agua"):
            o.hide_render = True
    malla = bpy.data.meshes.new("_lago")
    malla.from_pydata([(-80.0, -80.0, 0.0), (80.0, -80.0, 0.0), (80.0, 80.0, 0.0), (-80.0, 80.0, 0.0)], [], [(0, 1, 2, 3)])
    material = bpy.data.materials.new("_lago")
    material.diffuse_color = (0.05, 0.42, 0.42, 0.72)
    malla.materials.append(material)
    scene.collection.objects.link(bpy.data.objects.new("_lago", malla))
    coleccion = bpy.data.collections["SumergidaPiedra"]
    scene.render.resolution_x, scene.render.resolution_y = int(sp.ANCHO), 1024
    scene.render.resolution_percentage = 300
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    for nombre, ((w, h, x, y), piezas, sitio) in RECORTES.items():
        if solo and nombre not in solo:
            continue
        for o in coleccion.objects:
            o.hide_render = o.name not in piezas
            if o.name in piezas:
                if sitio:
                    mx, _my, mz = sp.mundo(sitio[0], sitio[1], 0.0)
                    o.location = U(mx, 0.0, mz)
                    o.rotation_euler = (0.0, 0.0, -math.radians(sitio[2]))
                else:
                    o.location = (0.0, 0.0, 0.0)
        scene.render.border_min_x, scene.render.border_max_x = x / sp.ANCHO, (x + w) / sp.ANCHO
        scene.render.border_min_y, scene.render.border_max_y = 1.0 - (y + h) / 1024.0, 1.0 - y / 1024.0
        scene.render.filepath = os.path.join(carpeta, nombre.lower() + "_pintura.png")
        bpy.ops.render.render(write_still=True)


if os.environ.get("SUMERGIDA_PINTURA"):
    vistas_pintura(os.environ["SUMERGIDA_PINTURA"], [n for n in os.environ.get("SUMERGIDA_PINTURA_SOLO", "").split(",") if n] or None)


