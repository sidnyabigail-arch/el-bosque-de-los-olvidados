"""Kit «arquitectura» del Jardín del Último Atardecer (El bosque de los olvidados).

Piedra, hierro y madera del jardín: muro sur con balaustrada, pilares, faroles, arco de entrada, balaustradas,
banco, estandarte, estela, base de las alcobas y su escalera, base del santuario, losas de paso, postes con
cuerda y maceta. Plano y catálogo: Art/JardinUltimo/PLANO-JARDIN.md (§4.1). Referencia: la pintura
Art/Regions/conceptos-v1/02-jardin-ultimo-atardecer.png y sus recortes de Art/JardinUltimo/referencia/.

    ~/blender/blender --background --factory-startup --python Art/scripts/jardin_arquitectura.py -- \
        Art/JardinUltimo/arquitectura_v1.blend Art/JardinUltimo/fbx/Jardin_Arquitectura.fbx \
        Art/JardinUltimo/vistas/arquitectura_<algo>.png [Prefijo1,Prefijo2 [sur|iso|bajo]]

Cómo está hecho (las texturas las proyecta el juego, aquí solo hay volumen):
- Los bloques que en la pintura son una sola piedra (albardillas, pasamanos, remates, basas, dovelas, losas)
  van modelados uno a uno, con chaflán en las aristas que se ven y juntas en V entre ellos. Llevan
  `PiedraClara` (crema) o `PiedraBloque` (rosada, sin juntas pintadas).
- Los paños de sillares (cuerpo del muro, fustes de los pilares, muro de la alcoba) son lisos con `PiedraJardin`:
  las juntas las pinta la textura. Las hiladas modeladas van a 0,222 m (2/9 m) desde el suelo.
- Lo torneado (balaustres, maceta, remates) es de revolución, liso, con arista viva donde quiebra el perfil.
- Solo se quitan las caras que quedan enterradas (apoyos en el suelo y contactos entre piedras iguales).

Comprobaciones: con JARDIN_CARAS=1 la vista previa descarta las caras traseras (normales al revés = huecos);
con JARDIN_MONTAJE=1 se añaden dos montajes de prueba (la entrada y una alcoba) y hay que exportar a otra ruta.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_base import *  # noqa: E402,F401,F403

# Claves nuevas (colores de vista previa; los de juego los pone Unity).
MATERIALS.update({
    # Piedra rosada como `PiedraJardin`, pero para bloques modelados uno a uno: sin juntas pintadas.
    "PiedraBloque": (0.74, 0.56, 0.50),
    # Cera de las velas (brilla un poco) y llama de velas y faroles (brilla mucho).
    "Cera": (0.97, 0.90, 0.74),
    "Llama": (1.0, 0.95, 0.70),
})

PJ, PB, PC, LJ = "PiedraJardin", "PiedraBloque", "PiedraClara", "LosaJardin"
HIERRO, MADERA, MARCO = "Hierro", "MaderaBanco", "MarcoInvernadero"


# ---------------------------------------------------------------- ayudas de modelado


def var(semilla, i, amplitud):
    """Variación fija en [−amplitud, amplitud]: las piedras no salen todas iguales."""
    return (rand(semilla, i) - 0.5) * 2.0 * amplitud


def _dir(p, d):
    """Dirección local de la pieza → vector de Blender (con el giro de la pila)."""
    v = Vector(U(*p.T(d))) - Vector(U(*p.T((0.0, 0.0, 0.0))))
    return v.normalized() if v.length > 1e-12 else None


def _orientar(p, cara, deseada):
    """Da la vuelta a la cara si su normal no mira hacia `deseada` (dirección local)."""
    d = _dir(p, deseada)
    if d is None:
        return
    cara.normal_update()
    if cara.normal.dot(d) < 0.0:
        cara.normal_flip()


def casco(p, puntos, mat, sin=(), liso=False):
    """Pieza convexa a partir de sus puntos, como `Piece.hull`, con las normales comprobadas. `sin` son
    direcciones locales: las caras que miran justo hacia ellas no se crean (apoyos y contactos enterrados)."""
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
        fuera = [f for f in caras if any(f.normal.dot(d) > 0.9995 for d in dirs)]
        if fuera:
            caras = [f for f in caras if f not in fuera]
            bmesh.ops.delete(p.bm, geom=fuera, context="FACES")
    indice = p.slot(mat)
    for f in caras:
        f.material_index = indice
        f.smooth = liso
    return caras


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


# Caras de un bloque recto: Oeste, Este, aBajo, Arriba, Sur, Norte.
_CAJA = (("O", "E"), ("B", "A"), ("S", "N"))
_DIR_CAJA = {"O": (-1, 0, 0), "E": (1, 0, 0), "B": (0, -1, 0), "A": (0, 1, 0), "S": (0, 0, -1), "N": (0, 0, 1)}


def bloque(p, x0, x1, y0, y1, z0, z1, mat, b=0.02, bisel=("A", "vertical"), sin=("B",)):
    """Sillar: caja con chaflán `b` en las aristas `bisel` (ver `_aristas`; letras O E B A S N) y sin las
    caras `sin`. Por defecto, piedra apoyada: chaflán arriba y en las aristas verticales, sin cara de abajo."""
    lim = ((min(x0, x1), max(x0, x1)), (min(y0, y1), max(y0, y1)), (min(z0, z1), max(z0, z1)))
    ar = _aristas(bisel, _CAJA)

    def f(s, m):
        return tuple(lim[i][(s[i] + 1) // 2] - s[i] * b * m[i] for i in range(3))

    def bis(i, si, j, sj):
        return (_CAJA[i][(si + 1) // 2] + _CAJA[j][(sj + 1) // 2]) in ar

    return casco(p, _esquinas(f, bis), mat, sin=[_DIR_CAJA[c] for c in sin])


def cuna(p, eje, centro, r0, r1, a0, a1, w0, w1, mat, b=0.02, bisel="todo", sin=()):
    """Piedra en sector, entre los radios r0–r1, los ángulos a0–a1 (grados) y w0–w1 a lo largo del eje.
    eje "y": anillos en planta (ángulo desde +x hacia +z; w = altura; caras D F I T B A).
    eje "z": arcos de frente (ángulo desde +x hacia +y; w = fondo; caras D F I T S N).
    D = dentro, F = fuera, I = junta de inicio, T = junta de término."""
    caras = (("D", "F"), ("I", "T"), ("B", "A") if eje == "y" else ("S", "N"))
    ar = _aristas(bisel, caras)
    cx, cy, cz = centro
    lim = ((r0, r1), (math.radians(a0), math.radians(a1)), (w0, w1))

    def vec(radial, tangente, axial, a):
        c, s = math.cos(a), math.sin(a)
        if eje == "y":
            return (radial * c - tangente * s, axial, radial * s + tangente * c)
        return (radial * c - tangente * s, radial * s + tangente * c, axial)

    def f(s, m):
        r = lim[0][(s[0] + 1) // 2] - s[0] * b * m[0]
        a = lim[1][(s[1] + 1) // 2] - s[1] * (b / max(r, 1e-3)) * m[1]
        w = lim[2][(s[2] + 1) // 2] - s[2] * b * m[2]
        d = vec(r, 0.0, w, a)
        return (cx + d[0], cy + d[1], cz + d[2])

    def bis(i, si, j, sj):
        return (caras[i][(si + 1) // 2] + caras[j][(sj + 1) // 2]) in ar

    am = (lim[1][0] + lim[1][1]) / 2
    dirs = {"D": vec(-1, 0, 0, am), "F": vec(1, 0, 0, am), "I": vec(0, -1, 0, lim[1][0]), "T": vec(0, 1, 0, lim[1][1]),
            caras[2][0]: vec(0, 0, -1, 0.0), caras[2][1]: vec(0, 0, 1, 0.0)}
    return casco(p, _esquinas(f, bis), mat, sin=[dirs[c] for c in sin])


def prisma(p, anillos, mats, tapa=True, fondo=False):
    """Sólido de planta rectangular por anillos apilados de abajo arriba: (semiancho x, semifondo z, altura,
    chaflán de las esquinas[, centro x, centro z]). Zócalos, fustes, molduras y remates de una vez, cerrados
    entre sí. `mats`: un material, o uno por tramo entre anillos (la tapa lleva el último)."""
    cache = {}

    def vert(pt):
        clave = tuple(round(c, 5) for c in pt)
        if clave not in cache:
            cache[clave] = p.bm.verts.new(U(*p.T(pt)))
        return cache[clave]

    ruedas = []
    for an in anillos:
        hx, hz, y, c = an[:4]
        cx, cz = (an[4], an[5]) if len(an) > 4 else (0.0, 0.0)
        plano = [(-hx + c, -hz), (hx - c, -hz), (hx, -hz + c), (hx, hz - c), (hx - c, hz), (-hx + c, hz), (-hx, hz - c), (-hx, -hz + c)]
        ruedas.append(([(cx + x, y, cz + z) for x, z in plano], (cx, cz)))

    def cara(puntos, mat, deseada):
        vs = []
        for q in puntos:
            v = vert(q)
            if v not in vs:
                vs.append(v)
        if len(vs) < 3:
            return
        try:
            f = p.bm.faces.new(vs)
        except ValueError:
            return
        _orientar(p, f, deseada)
        f.material_index = p.slot(mat)
        f.smooth = False

    for k in range(len(ruedas) - 1):
        (a, ca), (b, cb) = ruedas[k], ruedas[k + 1]
        mat = mats if isinstance(mats, str) else mats[k]
        for i in range(8):
            j = (i + 1) % 8
            m0 = [(a[i][n] + a[j][n]) / 2 for n in range(3)]
            m1 = [(b[i][n] + b[j][n]) / 2 for n in range(3)]
            ex, ez = (m0[0] - ca[0]) + (m1[0] - cb[0]), (m0[2] - ca[1]) + (m1[2] - cb[1])
            largo = math.hypot(ex, ez) or 1.0
            ex, ez = ex / largo, ez / largo
            dr, dy = (m1[0] - m0[0]) * ex + (m1[2] - m0[2]) * ez, m1[1] - m0[1]
            cara([a[i], a[j], b[j], b[i]], mat, (ex * dy, -dr, ez * dy))
    if tapa:
        cara(ruedas[-1][0], mats if isinstance(mats, str) else mats[-1], (0, 1, 0))
    if fondo:
        cara(ruedas[0][0], mats if isinstance(mats, str) else mats[0], (0, -1, 0))


def torno(p, perfil, mat, centro=(0.0, 0.0, 0.0), seg=8, fase=0.0, tapa=True, fondo=False, canto=40.0, facetas=False,
          mats=None):
    """Sólido de revolución de eje vertical. `perfil`: (radio, altura) recorriendo la superficie con el exterior
    a la derecha (de abajo arriba por fuera; las caras de arriba, de fuera adentro). Sombreado liso con arista
    viva donde el perfil quiebra más de `canto` grados; `facetas` lo deja poligonal. `mats`: uno por tramo."""
    cx, cy, cz = centro
    ruedas = []
    for (r, y) in perfil:
        if r <= 1e-6:
            ruedas.append([p.bm.verts.new(U(*p.T((cx, cy + y, cz))))])
        else:
            ruedas.append([p.bm.verts.new(U(*p.T((cx + r * math.cos(fase + 2 * math.pi * i / seg), cy + y,
                                                  cz + r * math.sin(fase + 2 * math.pi * i / seg))))) for i in range(seg)])
    for k in range(len(ruedas) - 1):
        a, b = ruedas[k], ruedas[k + 1]
        if len(a) == 1 and len(b) == 1:
            continue
        m = mats[k] if mats else mat
        dr, dy = perfil[k + 1][0] - perfil[k][0], perfil[k + 1][1] - perfil[k][1]
        for i in range(seg):
            j = (i + 1) % seg
            vs = [a[0], b[j], b[i]] if len(a) == 1 else ([a[i], a[j], b[0]] if len(b) == 1 else [a[i], a[j], b[j], b[i]])
            f = p.bm.faces.new(vs)
            medio = fase + 2 * math.pi * (i + 0.5) / seg
            _orientar(p, f, (math.cos(medio) * dy, -dr, math.sin(medio) * dy))
            f.material_index = p.slot(m)
            f.smooth = not facetas
    for hacer, rueda, k0, k1, signo in ((tapa, ruedas[-1], -2, -1, 1.0), (fondo, ruedas[0], 0, 1, -1.0)):
        if hacer and len(rueda) >= 3:
            dr, dy = perfil[k1][0] - perfil[k0][0], perfil[k1][1] - perfil[k0][1]
            f = p.bm.faces.new(rueda)
            _orientar(p, f, (0, signo * dy if abs(dy) > 1e-9 else -dr, 0))
            f.material_index = p.slot((mats[-1] if signo > 0 else mats[0]) if mats else mat)
            f.smooth = False
    if not facetas:
        for k in range(1, len(perfil) - 1):
            if len(ruedas[k]) == 1:
                continue
            a = math.atan2(perfil[k][1] - perfil[k - 1][1], perfil[k][0] - perfil[k - 1][0])
            b = math.atan2(perfil[k + 1][1] - perfil[k][1], perfil[k + 1][0] - perfil[k][0])
            giro = abs((b - a + math.pi) % (2 * math.pi) - math.pi)
            if math.degrees(giro) > canto or (mats and mats[k - 1] != mats[k]):
                for i in range(seg):
                    arista = p.bm.edges.get((ruedas[k][i], ruedas[k][(i + 1) % seg]))
                    if arista is not None:
                        arista.smooth = False


def malla(p, verts, grupos, liso=False, recalc=True):
    """Malla libre con varios materiales: `grupos` = [(material, caras como listas de índices), ...]."""
    vs = [p.bm.verts.new(U(*p.T(v))) for v in verts]
    hechas = []
    for mat, caras in grupos:
        for c in caras:
            try:
                hechas.append((p.bm.faces.new([vs[i] for i in c]), mat))
            except ValueError:
                pass
    if recalc:
        bmesh.ops.recalc_face_normals(p.bm, faces=[f for f, _ in hechas])
    for f, mat in hechas:
        f.material_index = p.slot(mat)
        f.smooth = liso
    return [f for f, _ in hechas]


def hacia_fuera(grados):
    """Giro (yaw de Unity) que deja el frente (−z) de una pieza mirando hacia fuera en ese ángulo de la planta
    (grados desde +x hacia +z)."""
    a = math.radians(grados)
    return math.degrees(math.atan2(-math.cos(a), -math.sin(a)))


def convexo(poli):
    """Polígono (2D) convexo y en sentido antihorario."""
    n = len(poli)
    for i in range(n):
        (ax, ay), (bx, by), (qx, qy) = poli[i], poli[(i + 1) % n], poli[(i + 2) % n]
        if (bx - ax) * (qy - by) - (by - ay) * (qx - bx) <= 0:
            return False
    return True


def meter(poli, d):
    """Polígono convexo antihorario metido `d` hacia dentro (ingletes)."""
    assert convexo(poli), "contorno no convexo o en sentido horario"
    n, out = len(poli), []
    for i in range(n):
        p0, p1, p2 = poli[i - 1], poli[i], poli[(i + 1) % n]
        l1, l2 = math.hypot(p1[0] - p0[0], p1[1] - p0[1]), math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        n1 = (-(p1[1] - p0[1]) / l1, (p1[0] - p0[0]) / l1)
        n2 = (-(p2[1] - p1[1]) / l2, (p2[0] - p1[0]) / l2)
        k = 1.0 + n1[0] * n2[0] + n1[1] * n2[1]
        out.append((p1[0] + d * (n1[0] + n2[0]) / k, p1[1] + d * (n1[1] + n2[1]) / k))
    return out


# ---------------------------------------------------------------- muro sur y balaustradas


def balaustre(p, x, z, y0, alto, panza, mat=PC, seg=8):
    """Balaustre torneado y panzudo: dado cuadrado, pie, panza baja y gorda, hombro, cuello fino y collarino
    que se mete en el pasamanos (desde la cámara del juego el pasamanos tapa el remate: no lleva ábaco)."""
    hd = 0.15 * alto
    d = panza * 0.88
    bloque(p, x - d, x + d, y0, y0 + hd, z - d, z + d, mat, bisel=(), sin=("B",))
    h = alto - hd
    perfil = [(0.70, 0.0), (0.55, 0.08), (0.98, 0.22), (1.0, 0.33), (0.84, 0.46), (0.52, 0.58), (0.42, 0.80), (0.62, 1.0)]
    torno(p, [(r * panza, y0 + hd + t * h) for r, t in perfil], mat, centro=(x, 0.0, z), seg=seg, tapa=False, canto=45.0)


def muro_tramo(p=None):
    """Tramo de 2,4 m: zócalo, dos hiladas, albardilla clara en cuatro piedras, siete balaustres de 0,30 y
    pasamanos grueso (0,14, de y = 1,05 a 1,19) en cinco piedras, como en la pintura. Por cada extremo asoman
    espigas de 10 cm, algo más estrechas que cada cuerpo, que se meten en el pilar vecino (el fuste de los
    pilares es más estrecho que su remate); dos tramos seguidos se solapan sin que se vea."""
    p = p or piece("Muro_Tramo")
    L = 1.2
    bloque(p, -L, L, 0.0, 0.222, -0.25, 0.25, PJ, b=0.03, bisel=("AS", "AN"), sin=("B", "A"))
    bloque(p, -L, L, 0.222, 0.444, -0.22, 0.22, PJ, b=0.008, bisel=("AS", "AN"), sin=("B", "A"))
    bloque(p, -L, L, 0.444, 0.66, -0.212, 0.212, PJ, bisel=(), sin=("B", "A"))
    juntas = [-L, -0.56, 0.07, 0.66, L]
    for i in range(4):
        quitar = ["B"] + (["O"] if i > 0 else []) + (["E"] if i < 3 else [])
        bloque(p, juntas[i], juntas[i + 1], 0.66, 0.75, -0.25, 0.25, PC, b=0.016, bisel=("A",), sin=quitar)
    for i in range(7):
        balaustre(p, -L + (i + 0.5) * 2 * L / 7, 0.0, 0.75, 0.30, 0.086)
    juntas = [-L, -0.73, -0.24, 0.25, 0.72, L]
    for i in range(5):
        zh = 0.112 + var(11, i, 0.004)
        bloque(p, juntas[i], juntas[i + 1], 1.05, 1.19 - rand(12, i) * 0.006, -zh, zh, PC, b=0.022,
               bisel=("A", "vertical"), sin=("B",))
    for s in (-1, 1):
        dentro = "O" if s > 0 else "E"
        bloque(p, s * (L - 0.01), s * (L + 0.10), 0.0, 0.654, -0.205, 0.205, PJ, bisel=(), sin=("B", dentro))
        bloque(p, s * (L - 0.01), s * (L + 0.10), 0.654, 0.744, -0.244, 0.244, PC, bisel=(), sin=("B", dentro))
        bloque(p, s * (L - 0.01), s * (L + 0.10), 1.056, 1.178, -0.102, 0.102, PC, bisel=(), sin=("B", dentro))
    return p


def muro_pilar(p=None):
    """Pilar del muro: zócalo, fuste de sillares, collarino y remate plano (dos escalones hacia fuera)."""
    p = p or piece("Muro_Pilar")
    prisma(p, [(0.35, 0.35, 0.0, 0.025), (0.35, 0.35, 0.19, 0.025), (0.30, 0.30, 0.222, 0.02), (0.29, 0.29, 1.115, 0.02),
               (0.315, 0.315, 1.13, 0.02), (0.315, 0.315, 1.18, 0.02), (0.35, 0.35, 1.195, 0.03), (0.35, 0.35, 1.42, 0.03),
               (0.32, 0.32, 1.45, 0.03)],
           [PB, PB, PJ, PB, PB, PC, PC, PC])
    return p


def pilar_arco(p=None):
    """Pilar grande junto al arco: el farol apoya en y = 1,5."""
    p = p or piece("Pilar_Arco")
    prisma(p, [(0.40, 0.40, 0.0, 0.03), (0.40, 0.40, 0.20, 0.03), (0.335, 0.335, 0.245, 0.022), (0.32, 0.32, 1.13, 0.022),
               (0.35, 0.35, 1.15, 0.022), (0.35, 0.35, 1.215, 0.022), (0.40, 0.40, 1.235, 0.035), (0.40, 0.40, 1.465, 0.035),
               (0.365, 0.365, 1.50, 0.035)],
           [PB, PB, PJ, PB, PB, PC, PC, PC])
    return p


def pilar_farol(p=None):
    """Pilar corto de los faroles del jardín: el farol apoya en y = 1,05."""
    p = p or piece("Pilar_Farol")
    prisma(p, [(0.275, 0.275, 0.0, 0.02), (0.275, 0.275, 0.17, 0.02), (0.215, 0.215, 0.21, 0.016), (0.205, 0.205, 0.845, 0.016),
               (0.24, 0.24, 0.875, 0.016), (0.275, 0.275, 0.905, 0.025), (0.275, 0.275, 1.03, 0.025), (0.255, 0.255, 1.05, 0.025)],
           [PB, PB, PJ, PB, PC, PC, PC])
    return p


def balaustrada_tramo(p=None):
    """Balaustrada suelta de 1,5 m: zócalo (0,09) y pasamanos (0,14, de y = 0,42 a 0,56) en tres piedras, cinco
    balaustres de 0,33 y espigas de 7 cm por cada extremo para entrar en los pilarillos."""
    p = p or piece("Balaustrada_Tramo")
    L = 0.75
    juntas = [-L, -0.27, 0.24, L]
    for i in range(3):
        quitar = ["B"] + (["O"] if i > 0 else []) + (["E"] if i < 2 else [])
        bloque(p, juntas[i], juntas[i + 1], 0.0, 0.09, -0.10, 0.10, PC, b=0.014, bisel=("A",), sin=quitar)
    for i in range(5):
        balaustre(p, -L + (i + 0.5) * 0.3, 0.0, 0.09, 0.33, 0.07)
    juntas = [-L, -0.24, 0.27, L]
    for i in range(3):
        zh = 0.10 - rand(14, i) * 0.004
        bloque(p, juntas[i], juntas[i + 1], 0.42, 0.56 - rand(15, i) * 0.005, -zh, zh, PC, b=0.02,
               bisel=("A", "vertical"), sin=("B",))
    for s in (-1, 1):
        dentro = "O" if s > 0 else "E"
        bloque(p, s * (L - 0.01), s * (L + 0.07), 0.0, 0.084, -0.092, 0.092, PC, bisel=(), sin=("B", dentro))
        bloque(p, s * (L - 0.01), s * (L + 0.07), 0.426, 0.548, -0.09, 0.09, PC, bisel=(), sin=("B", dentro))
    return p


def balaustrada_pilar(p=None):
    """Pilarillo de la balaustrada: zócalo, fuste y dado de remate que sobresale."""
    p = p or piece("Balaustrada_Pilar")
    prisma(p, [(0.17, 0.17, 0.0, 0.0), (0.17, 0.17, 0.07, 0.0), (0.135, 0.135, 0.09, 0.012), (0.13, 0.13, 0.52, 0.012),
               (0.17, 0.17, 0.545, 0.018), (0.17, 0.17, 0.70, 0.018), (0.15, 0.15, 0.72, 0.018)],
           [PB, PB, PB, PC, PC, PC])
    return p


# ---------------------------------------------------------------- faroles


def farol(p, colgado=False):
    """Farol de hierro: base, cuatro montantes, cristales que brillan con la llama pintada delante, tejadillo
    en pirámide de dos pendientes con alero y remate con anilla. De pie mide 0,44 × 0,44 × 0,72 desde su base
    (cuerpo de 0,30 y alero de 0,44, las proporciones de la pintura); `colgado` estrecha el cuerpo hacia abajo
    y cambia la base por un pinjante (farol de pared)."""
    hb, ht = (0.092, 0.118) if colgado else (0.118, 0.118)      # semiancho del cristal abajo y arriba
    yb, yt = 0.085, 0.42

    def hw(y):
        return hb + (ht - hb) * (y - yb) / (yt - yb)

    if colgado:
        torno(p, [(0.0, 0.0), (0.028, 0.018), (0.016, 0.04)], HIERRO, seg=6, tapa=False)
        prisma(p, [(0.03, 0.03, 0.035, 0.0), (hb + 0.036, hb + 0.036, yb - 0.03, 0.0), (hb + 0.036, hb + 0.036, yb, 0.0)], HIERRO)
    else:
        prisma(p, [(0.185, 0.185, 0.0, 0.0), (0.185, 0.185, 0.03, 0.0), (hb + 0.036, hb + 0.036, 0.042, 0.0),
                   (hb + 0.036, hb + 0.036, yb, 0.0)], HIERRO)
    # Cristal y montantes.
    casco(p, [(sx * hw(y), y, sz * hw(y)) for sx in (-1, 1) for sz in (-1, 1) for y in (yb, yt)], "LuzFarol",
          sin=[(0, -1, 0), (0, 1, 0)])
    for sx in (-1, 1):
        for sz in (-1, 1):
            casco(p, [(sx * (hw(y) + 0.015 + dx), y, sz * (hw(y) + 0.015 + dz)) for y in (yb, yt) for dx in (-0.017, 0.017)
                      for dz in (-0.017, 0.017)], HIERRO, sin=[(0, -1, 0), (0, 1, 0)])
    prisma(p, [(ht + 0.036, ht + 0.036, yt - 0.03, 0.0), (ht + 0.036, ht + 0.036, yt + 0.005, 0.0)], HIERRO, tapa=False)
    # Tejadillo: alero grueso, faldón tendido y pirámide más empinada.
    prisma(p, [(0.22, 0.22, yt + 0.005, 0.0), (0.22, 0.22, yt + 0.03, 0.0), (0.14, 0.14, yt + 0.075, 0.0),
               (0.045, 0.045, yt + 0.18, 0.0)], HIERRO)
    torno(p, [(0.024, yt + 0.18), (0.024, yt + 0.198), (0.04, yt + 0.216), (0.028, yt + 0.24), (0.0, yt + 0.247)], HIERRO, seg=6)
    yc = 0.72 - 0.03 - 0.012
    p.sweep([(0.03 * math.cos(math.pi / 2 + 2 * math.pi * i / 6), yc + 0.03 * math.sin(math.pi / 2 + 2 * math.pi * i / 6), 0.0)
             for i in range(7)], [0.012] * 7, HIERRO, segments=3, caps=False)
    # Llama: lágrima clara pintada sobre cada cristal.
    lagrima = [(0.0, -0.075), (0.042, -0.03), (0.032, 0.03), (0.0, 0.095), (-0.032, 0.03), (-0.042, -0.03)]
    y0 = yb + 0.45 * (yt - yb)
    for nx, nz in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        pts = [(nx * (hw(y0 + v) + 0.004) - nz * u, y0 + v, nz * (hw(y0 + v) + 0.004) + nx * u) for u, v in lagrima]
        p.mesh(pts, [list(range(6))], "Llama", recalc=False)


def farol_de_pie(p=None):
    p = p or piece("Farol")
    farol(p)
    return p


def farol_pared(p=None):
    """Farol colgado de un brazo de hierro. Origen en el punto del muro; el farol cuelga 0,35 m hacia −z,
    con su anilla a la altura del origen y su punta de abajo en y = −0,675."""
    p = p or piece("Farol_Pared")
    bloque(p, -0.04, 0.04, -0.19, 0.03, -0.022, 0.006, HIERRO, b=0.008, bisel=("S",), sin=("N",))
    p.sweep([(0, -0.04, 0.0), (0, 0.04, -0.07), (0, 0.10, -0.17), (0, 0.105, -0.27), (0, 0.06, -0.34), (0, 0.0, -0.355)],
            [0.016] * 6, HIERRO, segments=4)
    p.sweep([(0, -0.15, -0.005), (0, -0.04, -0.09), (0, 0.075, -0.15)], [0.015, 0.015, 0.015], HIERRO, segments=4)
    p.push(dy=-0.675, dz=-0.35)
    farol(p, colgado=True)
    p.pop()
    return p


# ---------------------------------------------------------------- arco de entrada


def dovela(p, cy, r0, r1, a0, a1, z0, z1, mat, b=0.02, seg=2):
    """Dovela de un arco de frente (centro en x = 0, y = cy): intradós y trasdós curvos en `seg` tramos, chaflán
    en todo el contorno de las dos caras y junta en V con las vecinas por el trasdós. Sólido cerrado."""
    a0, a1 = math.radians(a0), math.radians(a1)

    def contorno(m):
        """Sección en el plano del arco; m = 1 la mete `b` (caras de frente y de detrás)."""
        ri, ro = r0 + b * m, r1 - b * m
        di, do, dj = b * m / ri, b * m / ro, b / ro
        pts = [(ri, a0 + di + (a1 - a0 - 2 * di) * k / seg) for k in range(seg + 1)]
        pts.append((ro - b, a1 - do))
        pts += [(ro, a1 - do - dj - (a1 - a0 - 2 * do - 2 * dj) * k / seg) for k in range(seg + 1)]
        pts.append((ro - b, a0 + do))
        return pts

    capas = [(contorno(1), z0), (contorno(0), z0 + b), (contorno(0), z1 - b), (contorno(1), z1)]
    n = 2 * seg + 4
    verts = [(r * math.cos(a), cy + r * math.sin(a), z) for cont, z in capas for r, a in cont]
    caras = [[c * n + i, c * n + (i + 1) % n, (c + 1) * n + (i + 1) % n, (c + 1) * n + i] for c in range(3) for i in range(n)]
    for c in (0, 3):
        for k in range(seg):
            fuera0, fuera1 = seg + 2 + (seg - k - 1), seg + 2 + (seg - k)
            cara = [k, k + 1] + ([seg + 1] if k == seg - 1 else []) + [fuera0, fuera1] + ([2 * seg + 3] if k == 0 else [])
            caras.append([c * n + i for i in cara])
    malla(p, verts, [(mat, caras)])



def arco_entrada(p=None):
    """Arco de medio punto de once dovelas con clave, sobre dos columnas de sillares con basa y capitel.
    Hueco de 2,2 m entre fustes; arranque a 1,65; radios 1,1 y 1,5; fondo 0,6; clave hasta 3,27.
    Celosía de madera pegada a la cara interior de cada columna y, por fuera, una aleta de muro baja que
    llega hasta el pilar del farol."""
    p = p or piece("Arco_Entrada")
    XC, HX, HZ = 1.33, 0.23, 0.27
    for s in (-1, 1):
        cx = s * XC
        prisma(p, [(0.275, 0.33, 0.0, 0.03, cx, 0.0), (0.275, 0.33, 0.21, 0.03, cx, 0.0), (0.25, 0.30, 0.245, 0.025, cx, 0.0),
                   (0.25, 0.30, 0.285, 0.025, cx, 0.0), (HX + 0.005, HZ + 0.005, 0.31, 0.02, cx, 0.0)], PB, tapa=False)
        y = 0.31
        for i in range(5):
            dx, dz = var(21 + s, i, 0.008), var(23 + s, i, 0.008)
            bloque(p, cx - HX - dx, cx + HX + dx, y, y + 0.224, -HZ - dz, HZ + dz, PB, b=0.018, bisel="todo", sin=())
            y += 0.224
        prisma(p, [(HX + 0.02, HZ + 0.02, 1.43, 0.02, cx, 0.0), (HX + 0.02, HZ + 0.02, 1.475, 0.02, cx, 0.0),
                   (0.275, 0.33, 1.49, 0.028, cx, 0.0), (0.275, 0.33, 1.625, 0.028, cx, 0.0), (0.25, 0.305, 1.65, 0.028, cx, 0.0)], PB)
        # Aleta de muro por fuera de la columna: cierra el hueco hasta el pilar del farol (a 2,1 del centro).
        bloque(p, s * 1.55, s * 1.82, 0.0, 1.12, -0.20, 0.20, PJ, bisel=(), sin=("B", "O" if s > 0 else "E"))
        # Celosía: tres largueros y cinco travesaños contra la cara que da al paso.
        pared = "E" if s > 0 else "O"
        for z in (-0.19, 0.0, 0.19):
            bloque(p, s * 1.052, s * 1.097, 0.285, 1.45, z - 0.025, z + 0.025, MARCO, bisel=(), sin=("B", "A", pared))
        for yt in (0.45, 0.66, 0.87, 1.08, 1.29):
            bloque(p, s * 1.062, s * 1.097, yt - 0.02, yt + 0.02, -0.215, 0.215, MARCO, bisel=(), sin=("S", "N", pared))
    n, clave = 11, 15.0
    paso = (180.0 - clave) / (n - 1)
    ang = 0.0
    for i in range(n):
        if i == n // 2:
            dovela(p, 1.65, 1.08, 1.62, ang, ang + clave, -0.335, 0.335, PB, b=0.022)
            ang += clave
        else:
            zf = 0.30 + var(33, i, 0.01)
            dovela(p, 1.65, 1.10 + var(32, i, 0.006), 1.50 + var(31, i, 0.012), ang, ang + paso, -zf, zf, PB)
            ang += paso
    return p


# ---------------------------------------------------------------- banco, estandarte y estela


def banco(p=None):
    """Banco de tablas rojizas gruesas: asiento de tres tablas a 0,4, respaldo de dos tablas inclinado sobre
    los montantes traseros, cuatro patas y travesaños laterales. Sin reposabrazos, como en la pintura."""
    p = p or piece("Banco")
    for i, (z0, z1) in enumerate(((-0.25, -0.122), (-0.110, 0.018), (0.030, 0.158))):
        largo = 0.80 + var(41, i, 0.012)
        bloque(p, -largo, largo, 0.345, 0.40 + var(42, i, 0.003), z0, z1, MADERA, b=0.012, bisel=("A",), sin=())

    def zf(y):
        """Cara delantera de los montantes traseros, que se echan hacia atrás por encima del asiento."""
        return 0.115 + max(0.0, y - 0.345) / 0.455 * 0.055

    for s in (-1, 1):
        x0, x1 = s * 0.60 - 0.05, s * 0.60 + 0.05
        bloque(p, x0, x1, 0.0, 0.345, -0.225, -0.125, MADERA, b=0.012, bisel=("vertical",), sin=("B", "A"))
        bloque(p, x0, x1, 0.0, 0.345, 0.115, 0.215, MADERA, b=0.012, bisel=("vertical",), sin=("B", "A"))
        casco(p, [(x, y, zf(y) + d) for x in (x0 + 0.008, x1 - 0.008) for y in (0.345, 0.80) for d in (0.0, 0.08)], MADERA,
              sin=[(0, -1, 0)])
        bloque(p, s * 0.60 - 0.03, s * 0.60 + 0.03, 0.255, 0.345, -0.125, 0.115, MADERA, bisel=(), sin=("S", "N", "A"))
    casco(p, [(x, y, zf(y) - d) for x in (-0.80, 0.80) for y in (0.555, 0.69) for d in (0.0, 0.045)], MADERA)
    casco(p, [(x, y, zf(y) - d) for x, alto in ((-0.81, 0.838), (-0.3, 0.85), (0.3, 0.85), (0.81, 0.838)) for y in (0.70, alto)
              for d in (0.0, 0.045)], MADERA)
    return p


def estandarte(p=None):
    """Estandarte: barra de 0,75 sobre dos soportes de hierro, dos trabillas y tela de 0,6 × 1,0 con cenefas
    doradas, borde inferior en pico con flecos y flor dorada de seis pétalos. Origen arriba, en el centro de
    la barra, sobre el plano del muro (z = 0); cuelga hasta y = −1,10 y mira a −z."""
    p = p or piece("Estandarte")
    bloque(p, -0.375, 0.375, -0.09, 0.0, -0.09, -0.005, PC, b=0.016, bisel=("AS", "AN", "BS", "BN"), sin=())
    for s in (-1, 1):
        bloque(p, s * 0.19, s * 0.25, -0.13, 0.008, -0.098, 0.003, "Cuerda", bisel=(), sin=())
        bloque(p, s * 0.33 - 0.015, s * 0.33 + 0.015, -0.06, -0.03, -0.05, 0.17, HIERRO, bisel=(), sin=())
        bloque(p, s * 0.33 - 0.015, s * 0.33 + 0.015, -0.26, -0.03, 0.14, 0.17, HIERRO, bisel=(), sin=("A",))

    def zt(x, y, delante=0.0):
        t = (-0.10 - y) / 1.0
        return -0.047 - 0.03 * t * t + 0.012 * math.sin(x / 0.3 * math.pi) * t - delante

    def pt(x, y, delante=0.0):
        return (x, y, zt(x, y, delante))

    xs, ys = [-0.3, -0.15, 0.0, 0.15, 0.3], [-0.10, -0.29, -0.48, -0.67, -0.86]
    verts = [pt(x, y) for y in ys for x in xs]
    caras = [[(r + 1) * 5 + c, (r + 1) * 5 + c + 1, r * 5 + c + 1, r * 5 + c] for r in range(4) for c in range(4)]
    base = len(verts)
    verts += [pt(-0.15, -0.98), pt(0.0, -1.10), pt(0.15, -0.98)]
    f = 4 * 5
    caras += [[f + 0, base + 0, f + 1], [f + 1, base + 0, base + 1, f + 2], [f + 2, base + 1, base + 2, f + 3], [f + 3, base + 2, f + 4]]
    p.mesh(verts, caras, "Estandarte", recalc=False)
    # Cenefas doradas de los lados y del pico, y flecos en diente de sierra.
    d = 0.005
    k = 0.0512
    for s in (-1, 1):
        filas = [-0.10, -0.29, -0.48, -0.67]
        for r in range(3):
            q = [pt(s * 0.3, filas[r + 1], d), pt(s * 0.255, filas[r + 1], d), pt(s * 0.255, filas[r], d), pt(s * 0.3, filas[r], d)]
            p.mesh(q if s < 0 else q[::-1], [[0, 1, 2, 3]], "Oro", recalc=False)
        q = [pt(s * 0.3, -0.86 + k, d), pt(s * 0.255, -0.86 + k - 0.036, d), pt(s * 0.255, -0.67, d), pt(s * 0.3, -0.67, d)]
        p.mesh(q if s < 0 else q[::-1], [[0, 1, 2, 3]], "Oro", recalc=False)
        q = [pt(s * 0.3, -0.86, d), pt(0.0, -1.10, d), pt(0.0, -1.10 + k, d), pt(s * 0.3, -0.86 + k, d)]
        p.mesh(q if s < 0 else q[::-1], [[0, 1, 2, 3]], "Oro", recalc=False)
        for i in range(6):
            t0, t1 = i / 6, (i + 1) / 6
            a = (s * 0.3 * (1 - t0), -0.86 - 0.24 * t0)
            b = (s * 0.3 * (1 - t1), -0.86 - 0.24 * t1)
            punta = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 0.06)
            p.mesh([pt(a[0], a[1] + 0.004, d), pt(punta[0], punta[1], d), pt(b[0], b[1] + 0.004, d)], [[0, 1, 2]], "Oro", double=True)
    # Flor de seis pétalos.
    cy = -0.46
    petalo = [(0.04, 0.0), (0.085, -0.045), (0.125, -0.04), (0.155, 0.0), (0.125, 0.04), (0.085, 0.045)]
    for i in range(6):
        a = math.radians(90.0 + 60.0 * i)
        c, s = math.cos(a), math.sin(a)
        p.mesh([pt(u * c - v * s, cy + u * s + v * c, 0.006) for u, v in petalo], [list(range(6))], "Oro", recalc=False)
    p.mesh([pt(0.03 * math.cos(math.radians(60 * i)), cy + 0.03 * math.sin(math.radians(60 * i)), 0.006) for i in range(6)],
           [list(range(6))], "Oro", recalc=False)
    return p


def flor_relieve(p, cx, cy, z, radio, petalos, alto, mat="Oro"):
    """Flor en relieve bajo sobre un plano que mira a −z: cada pétalo es una meseta de canto tendido, y un
    botón en el centro."""
    k = radio / 0.2
    ancho = min(0.07, 0.115 * math.tan(math.pi / petalos) * 0.86)
    borde = [(0.045, 0.0), (0.085, -ancho), (0.15, -ancho), (0.2, 0.0), (0.15, ancho), (0.085, ancho)]
    caras = [[i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i] for i in range(6)] + [list(range(6, 12))]
    for i in range(petalos):
        a = math.radians(90.0 + 360.0 * i / petalos)
        c, s = math.cos(a), math.sin(a)
        pts = [(cx + (u * c - v * s) * k, cy + (u * s + v * c) * k, z) for u, v in borde]
        pts += [(cx + ((0.125 + (u - 0.125) * 0.64) * c - v * 0.64 * s) * k, cy + ((0.125 + (u - 0.125) * 0.64) * s + v * 0.64 * c) * k,
                 z - alto) for u, v in borde]
        p.mesh(pts, caras, mat, recalc=False)
    pts = [(cx + r * k * math.cos(math.radians(60 * i)), cy + r * k * math.sin(math.radians(60 * i)), z - dz)
           for r, dz in ((0.042, 0.0), (0.026, alto)) for i in range(6)]
    p.mesh(pts, caras, mat, recalc=False)


def estela(p=None):
    """Estela: losa de 0,8 × 0,3 × 2,0 con remate en arco apuntado rebajado, cerco en relieve, fondo rehundido
    y flor dorada de cinco pétalos (como en la pintura); peana de 1,0 × 0,45 × 0,15 en dos cuerpos."""
    p = p or piece("Estela")
    bloque(p, -0.5, 0.5, 0.0, 0.09, -0.225, 0.225, PB, b=0.02)
    bloque(p, -0.455, 0.455, 0.09, 0.15, -0.19, 0.19, PB, b=0.02)
    cont = [(-0.4, 0.13), (0.4, 0.13), (0.4, 1.70), (0.385, 1.78), (0.34, 1.845), (0.19, 1.94), (0.0, 2.0), (-0.19, 1.94),
            (-0.34, 1.845), (-0.385, 1.78), (-0.4, 1.70)]
    n = len(cont)
    capas = [(meter(cont, 0.02), -0.15), (cont, -0.13), (cont, 0.13), (meter(cont, 0.02), 0.15), (meter(cont, 0.10), -0.15),
             (meter(cont, 0.118), -0.118)]
    verts = [(x, y, z) for poli, z in capas for x, y in poli]

    def tira(a, b, sin_base=True):
        return [[a * n + i, a * n + (i + 1) % n, b * n + (i + 1) % n, b * n + i] for i in range(n) if not (sin_base and i == 0)]

    piedra = tira(1, 0) + tira(1, 2) + tira(2, 3) + tira(0, 4, False) + tira(4, 5, False) + [[3 * n + i for i in range(n)]]
    malla(p, verts, [(PC, piedra), (PB, [[5 * n + i for i in range(n)]])])
    flor_relieve(p, 0.0, 1.52, -0.118, 0.2, 5, 0.014)
    return p


# ---------------------------------------------------------------- alcobas y santuario


def alcoba_base(p=None):
    """Plataforma redonda de radio 2,3 y 0,36 de alto: muro de sillares, albardilla de treinta piedras, suelo
    de losas, jardinera (bordillo de dieciséis piedras de radio 1,15, tierra a 0,42–0,45) y pedestal redondo
    de radio 0,5 con molduras; la estatua apoya en y = 0,86."""
    p = p or piece("Alcoba_Base")
    torno(p, [(2.27, 0.0), (2.27, 0.275)], PJ, seg=40, tapa=False)
    n = 30
    for i in range(n):
        a0 = 360.0 * i / n
        cuna(p, "y", (0, 0, 0), 1.95, 2.30, a0, a0 + 360.0 / n, 0.27, 0.36, PC, b=0.016, bisel=("AF", "AI", "AT"),
             sin=("B", "I", "T"))
    torno(p, [(1.98, 0.35), (1.09, 0.35)], LJ, seg=40, tapa=False)
    n = 16
    for i in range(n):
        a0 = 360.0 * i / n + 7.0
        cuna(p, "y", (0, 0, 0), 0.95 + var(52, i, 0.006), 1.15 + var(53, i, 0.006), a0, a0 + 360.0 / n, 0.34,
             0.46 + var(51, i, 0.006), PC, b=0.016, bisel=("A",), sin=("B",))
    torno(p, [(0.96, 0.415), (0.72, 0.445), (0.44, 0.45)], "Tierra", seg=16, tapa=False)
    torno(p, [(0.50, 0.40), (0.50, 0.49), (0.455, 0.515), (0.43, 0.53), (0.43, 0.73), (0.455, 0.745), (0.50, 0.765), (0.50, 0.84),
              (0.48, 0.86)], PB, seg=10, fase=math.radians(18.0), facetas=True, mats=[PB, PB, PB, PB, PC, PC, PC, PC])
    return p


def escalera_alcoba(p=None):
    """Tres peldaños de 0,12 × 0,26 y 1,5 de ancho, cada uno en tres losas, con un dado de piedra con remate a
    cada lado (por fuera del ancho de los peldaños). El último peldaño llega a 0,356 (4 mm por debajo de la
    plataforma, para no coincidir con su albardilla) y se alarga hasta z = 0,72 para meterse en ella: la
    contrahuella del tercer peldaño (z = 0,52) va en el borde de la plataforma."""
    p = p or piece("Escalera_Alcoba")
    cortes = [[-0.75, -0.24, 0.27, 0.75], [-0.75, -0.30, 0.20, 0.75], [-0.75, -0.21, 0.31, 0.75]]
    for i in range(3):
        z0, z1 = 0.26 * i, (0.26 * (i + 1) + 0.03 if i < 2 else 0.72)
        y1 = 0.12 * (i + 1) if i < 2 else 0.356
        for k in range(3):
            quitar = ["B", "N"] + (["O"] if k > 0 else []) + (["E"] if k < 2 else [])
            bloque(p, cortes[i][k], cortes[i][k + 1], 0.12 * i, y1, z0, z1, LJ, b=0.015, bisel=("AS", "AO", "AE"), sin=quitar)
    for s in (-1, 1):
        bloque(p, s * 0.75, s * 1.17, 0.0, 0.47, 0.02, 0.50, PB, bisel=(), sin=("B", "A"))
        bloque(p, s * 0.72, s * 1.20, 0.47, 0.62, -0.01, 0.53, PC, b=0.022, bisel=("A", "vertical"), sin=("B",))
    return p


def vela(p, x, z, y0, alto):
    torno(p, [(0.04, y0), (0.028, y0 + 0.03), (0.028, y0 + alto)], "Cera", centro=(x, 0.0, z), seg=6)
    torno(p, [(0.0, y0 + alto + 0.006), (0.022, y0 + alto + 0.036), (0.0, y0 + alto + 0.10)], "Llama", centro=(x, 0.0, z), seg=5,
          tapa=False)


def santuario_base(p=None):
    """Tarima redonda de dos peldaños (radios 1,35 y 1,0; 0,12 cada uno) en losas en cuña, corona de diez dados
    de piedra clara (radios 0,60–0,86, hasta y ≈ 0,47) con tierra dentro, cuatro velas encendidas y la losa
    blanca con emblema dorado que se ve al frente a la izquierda en la pintura."""
    p = p or piece("Santuario_Base")
    for i in range(16):
        a0 = 360.0 * i / 16
        cuna(p, "y", (0, 0, 0), 0.90, 1.35, a0, a0 + 22.5, 0.0, 0.12, LJ, b=0.016, bisel=("FA", "IA", "TA"), sin=("B", "D", "I", "T"))
    for i in range(12):
        a0 = 360.0 * i / 12 + 11.0
        cuna(p, "y", (0, 0, 0), 0.56, 1.0, a0, a0 + 30.0, 0.12, 0.24, LJ, b=0.016, bisel=("FA", "IA", "TA"), sin=("B", "D", "I", "T"))
    for i in range(10):
        a0 = 36.0 * i + 5.0
        cuna(p, "y", (0, 0, 0), 0.60 + var(62, i, 0.008), 0.86 + var(63, i, 0.01), a0, a0 + 36.0, 0.24, 0.47 + var(61, i, 0.012), PC,
             b=0.02, bisel=("A", "FI", "FT"), sin=("B",))
    torno(p, [(0.62, 0.40), (0.30, 0.425), (0.0, 0.43)], "Tierra", seg=10)
    for i, (grados, alto) in enumerate(((41.0, 0.19), (131.0, 0.14), (249.0, 0.16), (311.0, 0.22))):
        a = math.radians(grados)
        vela(p, 0.73 * math.cos(a), 0.73 * math.sin(a), 0.45, alto)
    # Losa blanca con emblema, apoyada en la corona y mirando hacia fuera (suroeste).
    a = math.radians(215.0)
    p.push(dx=0.93 * math.cos(a), dz=0.93 * math.sin(a), yaw=hacia_fuera(215.0))
    bloque(p, -0.15, 0.15, 0.24, 0.58, -0.04, 0.04, PC, b=0.02)
    hoja = [(0.0, 0.34), (0.06, 0.39), (0.05, 0.46), (0.0, 0.50), (-0.05, 0.46), (-0.06, 0.39)]
    p.mesh([(x, y, -0.046) for x, y in hoja], [list(range(6))], "Oro", recalc=False)
    p.pop()
    return p


# ---------------------------------------------------------------- piezas pequeñas


def contorno_losa(rx, rz, semilla, giro=0.0, n=12):
    """Contorno de laja: óvalo de semiejes rx y rz con los puntos desiguales, girado `giro` radianes."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + var(semilla, i, 0.10)
        k = 1.0 + var(semilla + 7, i, 0.05)
        x, z = rx * math.cos(a) * k, rz * math.sin(a) * k
        pts.append((x * math.cos(giro) - z * math.sin(giro), x * math.sin(giro) + z * math.cos(giro)))
    return pts


def losa(nombre, contornos):
    """Losa de paso irregular: laja convexa (contorno antihorario en planta, x–z) de canto romo."""
    p = piece(nombre)
    for contorno, alto in contornos:
        n = len(contorno)
        arriba = meter(contorno, 0.022)
        verts = [(x, 0.0, z) for x, z in contorno] + [(x, alto - 0.018, z) for x, z in contorno] + [(x, alto, z) for x, z in arriba]
        caras = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        caras += [[n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i] for i in range(n)]
        caras += [list(range(2 * n, 3 * n))]
        malla(p, verts, [(LJ, caras)])
    return p


def poste_cuerda(p=None):
    """Poste de madera de 0,6: escuadrado, con garganta para la cuerda a y = 0,49 y cabeza en dado."""
    p = p or piece("Poste_Cuerda")
    prisma(p, [(0.065, 0.065, 0.0, 0.012), (0.06, 0.06, 0.45, 0.012), (0.044, 0.044, 0.465, 0.01), (0.044, 0.044, 0.52, 0.01),
               (0.07, 0.07, 0.535, 0.018), (0.07, 0.07, 0.575, 0.018), (0.045, 0.045, 0.60, 0.012)], MADERA)
    prisma(p, [(0.062, 0.062, 0.472, 0.0), (0.062, 0.062, 0.512, 0.0)], "Cuerda")
    return p


def cuerda(p=None):
    """Cuerda combada de 1,5 m. Origen en un extremo (a 0,5 de altura al colocarla); va hacia +x."""
    p = p or piece("Cuerda")
    p.sweep([(1.5 * i / 10, -0.22 * 4 * (i / 10) * (1 - i / 10), 0.0) for i in range(11)], [0.022] * 11, "Cuerda", segments=6)
    return p


def maceta(p=None):
    """Maceta de barro panzuda, de 0,42 de alto, con labio grueso (radio 0,25) y tierra a 0,38."""
    p = p or piece("Maceta")
    torno(p, [(0.15, 0.0), (0.20, 0.10), (0.225, 0.22), (0.22, 0.33), (0.245, 0.34), (0.25, 0.41), (0.21, 0.42), (0.20, 0.375),
              (0.0, 0.385)], "Barro", seg=12, tapa=False, mats=["Barro"] * 7 + ["Tierra"])
    return p


# ---------------------------------------------------------------- el kit, en el orden del catálogo

muro_tramo()
muro_pilar()
pilar_arco()
pilar_farol()
farol_de_pie()
farol_pared()
arco_entrada()
balaustrada_tramo()
balaustrada_pilar()
banco()
estandarte()
estela()
alcoba_base()
escalera_alcoba()
santuario_base()
losa("Losa_Paso_A", [(contorno_losa(0.35, 0.25, 71), 0.06)])
losa("Losa_Paso_B", [(contorno_losa(0.34, 0.24, 83, giro=0.5), 0.06)])
losa("Losa_Paso_C", [(contorno_losa(0.37, 0.21, 97, giro=-0.3), 0.055)])
poste_cuerda()
cuerda()
maceta()

# ---------------------------------------------------------------- montajes de comprobación
#
# Con JARDIN_MONTAJE=1 se añaden dos piezas de prueba que juntan el kit como lo hará el constructor (la entrada
# del muro sur y una alcoba con su escalera y su balaustrada), para mirar encuentros y proporciones junto a la
# pintura. No van al juego: en ese modo hay que exportar a otra ruta.

if os.environ.get("JARDIN_MONTAJE"):
    if os.path.basename(argv[1]) == "Jardin_Arquitectura.fbx":
        raise SystemExit("Con JARDIN_MONTAJE hay que exportar a otra ruta: los montajes no van al juego.")
    montaje = piece("Montaje_Entrada")
    arco_entrada(montaje)
    for lado in (-1, 1):
        for x, hacer, dy in ((2.1, pilar_arco, 0.0), (2.1, farol_de_pie, 1.5), (3.7, muro_tramo, 0.0), (5.25, muro_pilar, 0.0),
                             (6.8, muro_tramo, 0.0)):
            montaje.push(dx=lado * x, dy=dy)
            hacer(montaje)
            montaje.pop()
        montaje.push(dx=lado * 3.65, dy=1.28, dz=-0.25)
        estandarte(montaje)
        montaje.pop()
    montaje = piece("Montaje_Alcoba")
    alcoba_base(montaje)
    montaje.push(dz=-2.82)
    escalera_alcoba(montaje)
    montaje.pop()
    for k in range(6):
        grados = -50.0 + 56.0 * k
        montaje.push(dx=2.0 * math.cos(math.radians(grados)), dy=0.36, dz=2.0 * math.sin(math.radians(grados)), yaw=hacia_fuera(grados))
        balaustrada_pilar(montaje)
        montaje.pop()
        if k < 5:
            medio, radio = grados + 28.0, 2.0 * math.cos(math.radians(28.0))
            montaje.push(dx=radio * math.cos(math.radians(medio)), dy=0.36, dz=radio * math.sin(math.radians(medio)),
                         yaw=hacia_fuera(medio))
            balaustrada_tramo(montaje)
            montaje.pop()

# Limpieza y medidas reales de cada pieza (en coordenadas de Unity), para el informe y el constructor.
for q in pieces:
    sueltos = [v for v in q.bm.verts if not v.link_faces]
    if sueltos:
        bmesh.ops.delete(q.bm, geom=sueltos, context="VERTS")
    xs, ys, zs = [-v.co.x for v in q.bm.verts], [v.co.z for v in q.bm.verts], [-v.co.y for v in q.bm.verts]
    print(f"[caja] {q.name}: x {min(xs):.3f}..{max(xs):.3f}  y {min(ys):.3f}..{max(ys):.3f}  z {min(zs):.3f}..{max(zs):.3f}"
          f"  ({max(xs) - min(xs):.2f} × {max(zs) - min(zs):.2f} × {max(ys) - min(ys):.2f})  {', '.join(q.mats)}")

# Comprobación de normales: con JARDIN_CARAS=1 la vista previa no dibuja las caras traseras.
if os.environ.get("JARDIN_CARAS"):
    bpy.context.scene.display.shading.show_backface_culling = True

finish()
