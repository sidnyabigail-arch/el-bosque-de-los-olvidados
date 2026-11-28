"""Kit «raíces» del Corazón Blanco (El bosque de los olvidados) → Corazon_Raices.fbx.

Catálogo: §8.3 de Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md (sitios en §4.2, §4.3, §4.5, §4.6, §4.8 y §10).
Referencia: la pintura Art/Regions/conceptos-v1/07-corazon-blanco-v2.png y sus recortes de
Art/CorazonBlanco/region/referencia/ (det-arco-raices, det-raices-tendidas, det-juntas-raiz, det-med-sectores,
det-conducto-este/oeste, det-sello, det-poste-farol-arco, det-arbol-raices-base, det-med-camino-entrada).

    ~/blender/blender --background --factory-startup --python Art/scripts/corazon_raices.py -- \
        Art/CorazonBlanco/region/raices_v1.blend Art/CorazonBlanco/region/fbx/Corazon_Raices.fbx \
        "Art/CorazonBlanco/region/vistas/{pieza}_{vista}.png" "Arco_Raices,Conducto" sur,iso

- El tercer argumento es la ruta de las vistas previas («{pieza}» es el nombre del montaje y «{vista}» la vista); el
  cuarto, los montajes que se quieren ver (claves de MONTAJES, separadas por comas; vacío = todos); el quinto, las
  vistas. Un montaje pone varias piezas en su sitio relativo: el arco con sus dos postes y sus faroles (del kit
  «anillo»), una junta entera, las raíces de las gradas sobre las cuñas del sello, el conducto con su nicho.

Piezas (14): Arco_Raices, Raiz_Tendida_A/B/C, Raiz_Junta_A/B/C, Raiz_Grada_A/B, Conducto_Tramo_A/B/C,
Conducto_Nacimiento y Conducto_Boca. Todo es tubo por curva con volumen (nada plano ni orientado a una cámara), recto
en sus ejes; el giro lo pone el constructor. Las flores del arco son de este kit (`flor`), no de corazon_flor.py: el
racimo de la copa está cambiando con la segunda ronda del árbol y las flores del arco son otra cosa (estrellas de siete
pétalos con el corazón dorado, de 0,22–0,26 m).

Lo que aprendieron los otros kits y se aplica aquí: raíces pocas y gruesas, trenzadas, ceñidas a lo que abrazan y
enredadas al pie (no peinadas); la altura manda al superponer; la vista previa sale parda (se juzga forma y reparto).
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from corazon_base import *  # noqa: E402,F401,F403
from corazon_base import _encender_emisivos, _vista_previa  # noqa: E402

# ================================================================ Materiales
#
# Todas las claves son ya de la región (§5): CortezaBlanca, RaizOscura, ConductoMorado (barniz), ConductoLuz y SaviaLuz
# (emisivos), FlorBlanca, FlorCalida, Musgo y PiedraOscura. FlorCentro la añadió el kit «sello» en su archivo: se
# repite aquí con el mismo color para que este kit no dependa de él.

INFO_MATERIAL.setdefault("FlorCentro", ((225, 140, 55), "", False, "Centro anaranjado de las flores (añadida por el kit «sello»)"))
MATERIALS.setdefault("FlorCentro", _vista_previa(*INFO_MATERIAL["FlorCentro"][:2]))

CB, RO = "CortezaBlanca", "RaizOscura"
MORADO, VETA, SAVIA = "ConductoMorado", "ConductoLuz", "SaviaLuz"
FLOR, FLOR_C, FLOR_N = "FlorBlanca", "FlorCalida", "FlorCentro"
ARR = Vector((0.0, 1.0, 0.0))


# ================================================================ Tubos de raíz
#
# `tubo_raiz` es el barrido de kit_base con tres cosas más: sección ovalada (aplastada en vertical cerca del suelo, o
# en la dirección que se pida), estrías que corren a lo largo (cada vértice del anillo tiene su radio, que deriva
# despacio: se leen las fibras de la corteza sin textura) y nudos. Las raíces salen de puntos de control por una curva
# remuestreada a paso fijo, para que los anillos no se amontonen en las curvas cerradas.


def denso(ctrl, paso=0.12, pasos=6):
    """Puntos cada `paso` metros sobre la curva suave que pasa por los puntos de control."""
    c = curva(ctrl, pasos)
    pts = [q.copy() for q, _t in recorre(c, paso)]
    fin = Vector(c[-1])
    if not pts:
        return [Vector(c[0]), fin]
    if (pts[-1] - fin).length > paso * 0.35:
        pts.append(fin)
    else:
        pts[-1] = fin
    return pts


def radios_en(ctrl, radios, pts):
    """Radio en cada punto denso, interpolado por la longitud recorrida entre los puntos de control."""
    if len(radios) == len(ctrl):
        cc = [0.0]
        for a, b in zip(ctrl, ctrl[1:]):
            cc.append(cc[-1] + (Vector(b) - Vector(a)).length)
        tot = cc[-1] or 1.0
        fr = [c / tot for c in cc]
    else:
        fr = [i / max(len(radios) - 1, 1) for i in range(len(radios))]
    cd = [0.0]
    for a, b in zip(pts, pts[1:]):
        cd.append(cd[-1] + (b - a).length)
    tot = cd[-1] or 1.0
    out = []
    for c in cd:
        t = c / tot
        k = 0
        while k < len(fr) - 2 and t > fr[k + 1]:
            k += 1
        u = max(0.0, min(1.0, (t - fr[k]) / max(fr[k + 1] - fr[k], 1e-9)))
        out.append(radios[k] + (radios[k + 1] - radios[k]) * u)
    return out


def tubo_raiz(p, pts, radios, mat, seg=7, aplasta=1.0, hacia=None, estria=0.0, semilla=0, tapas=True, liso=True, suelo=0.0, limpia=False):
    """Tubo por los puntos (coordenadas de la pieza) con un radio por punto. `aplasta` < 1 aplasta la sección en la
    dirección `hacia` (por defecto la vertical, y solo cerca del suelo: un tramo que sube no se aplasta). `estria`:
    amplitud de las fibras a lo largo. Radio 0 en una punta: cierra en pico. Con `limpia`, las fibras se apagan en los
    15 cm de cada punta: la testa es un círculo exacto y empalma con la pieza siguiente sin anillo."""
    P = [Vector(p.T(tuple(q))) for q in pts]
    R = [p.S(r) for r in radios]
    n = len(P)
    if n < 2:
        return
    T = []
    for i in range(n):
        t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        T.append(t.normalized() if t.length > 1e-9 else Vector((0.0, 1.0, 0.0)))
    nrm = ARR - T[0] * ARR.dot(T[0])
    if nrm.length < 0.2:
        nrm = Vector((1.0, 0.0, 0.0)) - T[0] * T[0].x
    nrm.normalize()
    rng = random.Random(semilla * 131 + 7)
    fib = [(rng.uniform(0.0, 6.28), rng.uniform(0.7, 1.9)) for _ in range(seg)]
    H = Vector(hacia).normalized() if hacia is not None else ARR
    largo = sum((P[i] - P[i - 1]).length for i in range(1, n))
    s = 0.0
    anillos = []
    for i in range(n):
        if i:
            s += (P[i] - P[i - 1]).length
        t = T[i]
        nrm = nrm - t * nrm.dot(t)
        nrm = nrm.normalized() if nrm.length > 1e-9 else t.orthogonal().normalized()
        bn = t.cross(nrm)
        if R[i] <= 1e-6:
            anillos.append([p.bm.verts.new(U(*P[i]))])
            continue
        if hacia is None:
            k = 1.0 - (1.0 - aplasta) * max(0.0, min(1.0, 1.0 - (P[i].y - suelo) / 0.45))
        else:
            k = aplasta
        anillo = []
        for j in range(seg):
            a = 2.0 * math.pi * j / seg
            d = nrm * math.cos(a) + bn * math.sin(a)
            if k != 1.0:
                d = d - H * (d.dot(H) * (1.0 - k))
            w = min(1.0, s / 0.15, (largo - s) / 0.15) if limpia else 1.0
            f = 1.0 + estria * w * math.sin(fib[j][0] + s * fib[j][1]) if estria else 1.0
            anillo.append(p.bm.verts.new(U(*(P[i] + d * (R[i] * f)))))
        anillos.append(anillo)
    caras = []
    for i in range(n - 1):
        r0, r1 = anillos[i], anillos[i + 1]
        for j in range(seg):
            jj = (j + 1) % seg
            quad = []
            for v in (r0[j % len(r0)], r0[jj % len(r0)], r1[jj % len(r1)], r1[j % len(r1)]):
                if v not in quad:
                    quad.append(v)
            if len(quad) >= 3:
                try:
                    caras.append(p.bm.faces.new(quad))
                except ValueError:
                    pass
    if tapas:
        for anillo in (anillos[0], anillos[-1]):
            if len(anillo) >= 3:
                try:
                    caras.append(p.bm.faces.new(anillo))
                except ValueError:
                    pass
    p._finish(caras, mat, liso)


def raiz(p, ctrl, radios, mat, paso=0.12, seg=7, aplasta=0.8, estria=0.07, semilla=0, nudos=0.0, tapas=True, hacia=None,
         suelo=0.0, pasos=6, limpia=False):
    """Raíz por puntos de control con un radio en cada uno. `nudos`: abultamientos a lo largo (fracción del radio).
    Devuelve los puntos densos y sus radios (para colgarle motas, musgo o raicillas)."""
    pts = denso(ctrl, paso, pasos)
    rs = radios_en(ctrl, radios, pts)
    if nudos:
        rng = random.Random(semilla * 17 + 3)
        f1, f2 = rng.uniform(1.6, 2.8), rng.uniform(0.0, 6.28)
        largo = sum((pts[i] - pts[i - 1]).length for i in range(1, len(pts)))
        s, out = 0.0, []
        for i, (q, r) in enumerate(zip(pts, rs)):
            if i:
                s += (q - pts[i - 1]).length
            w = min(1.0, s / 0.15, (largo - s) / 0.15) if limpia else 1.0
            out.append(r * (1.0 + w * nudos * max(0.0, math.sin(s * f1 + f2)) ** 3))
        rs = out
    tubo_raiz(p, pts, rs, mat, seg=seg, aplasta=aplasta, hacia=hacia, estria=estria, semilla=semilla, tapas=tapas, suelo=suelo,
              limpia=limpia)
    return pts, rs


def mota(p, c, r, mat=SAVIA):
    """Mota dorada encendida (octaedro de 8 triángulos)."""
    x, y, z = c
    p.hull([(x + r, y, z), (x - r, y, z), (x, y + r, z), (x, y - r * 0.6, z), (x, y, z + r), (x, y, z - r)], mat)


def motas_en(p, pts, rs, cuantas, semilla, r=0.028, mat=SAVIA, minimo=0.03, tramo=(0.05, 0.95)):
    """Motas pegadas a la superficie de un tubo (mitad hundidas), por arriba y por los lados."""
    rng = random.Random(semilla * 29 + 5)
    n = len(pts)
    if n < 3:
        return
    for _k in range(cuantas):
        i = rng.randrange(max(1, int(n * tramo[0])), max(2, int(n * tramo[1])))
        i = min(max(i, 1), n - 2)
        t = (pts[i + 1] - pts[i - 1]).normalized()
        d = ARR - t * ARR.dot(t)
        if d.length < 0.1:
            d = t.orthogonal()
        d.normalize()
        b = t.cross(d)
        a = rng.uniform(-1.4, 1.4)
        dd = (d * math.cos(a) + b * math.sin(a)).normalized()
        c = pts[i] + dd * (rs[i] * 0.96)
        if c.y > minimo:
            mota(p, tuple(c), r * rng.uniform(0.8, 1.25), mat)


def tendida(xz, radios, hunde=0.3, suelo=0.0, puntas=(False, True)):
    """Puntos de control de una raíz tendida por el suelo: (x, z) en planta y su radio; el centro queda a `hunde`·r
    sobre el suelo (un tercio de la raíz enterrada). Con `puntas`, el primer o el último punto se hunde en la tierra."""
    out = []
    for i, ((x, z), r) in enumerate(zip(xz, radios)):
        y = suelo + r * hunde
        if (i == 0 and puntas[0]) or (i == len(xz) - 1 and puntas[1]):
            y = suelo - max(0.03, r * 0.8)
        out.append((x, y, z))
    return out


def raicilla(p, base, direccion, largo, r0, semilla, mat=CB, suelo=0.0, horquilla=False, seg=5, paso=0.07):
    """Raicilla lateral que sale de `base`, se curva y se hunde entre las juntas del suelo; con `horquilla`, se parte
    en dos puntas al final."""
    rng = random.Random(semilla * 7 + 1)
    d = Vector((direccion[0], 0.0, direccion[1])).normalized()
    lat = Vector((-d.z, 0.0, d.x)) * rng.choice((-1.0, 1.0))
    b = Vector(base)
    ctrl = [tuple(b)]
    rr = [r0]
    for t, k in ((0.35, 0.8), (0.7, 0.55), (1.0, 0.3)):
        q = b + d * (largo * t) + lat * (largo * 0.25 * t * t)
        q.y = suelo + r0 * k * 0.3 - (0.04 if t == 1.0 else 0.0)
        ctrl.append(tuple(q))
        rr.append(max(0.015, r0 * k))
    pts, rs = raiz(p, ctrl, rr, mat, paso=paso, seg=seg, aplasta=0.85, estria=0.0, semilla=semilla)
    if horquilla:
        q = Vector(ctrl[2])
        for s in (-1.0, 1.0):
            e = (d + lat * (0.9 * s)).normalized()
            fin = q + e * (largo * 0.35)
            fin.y = suelo - 0.03
            raiz(p, [tuple(q), tuple((q + fin) / 2 + Vector((0.0, r0 * 0.2, 0.0))), tuple(fin)], [r0 * 0.5, r0 * 0.4, 0.015], mat,
                 paso=0.07, seg=4, aplasta=0.85, estria=0.0, semilla=semilla + 50)
    return pts, rs


def cojin(p, centro, rx, rz, alto, semilla, fleco=None):
    """Cojín de musgo de corazon_base, con el fleco hacia (x, z) si se pide."""
    cojin_musgo(p, centro, rx, rz, alto, semilla, lados=6, fleco_hacia=fleco, fleco_largo=(0.05, 0.13))


# ================================================================ Flores del arco
#
# Rasgos (det-arco-raices ampliado ×8): estrellas de 6–8 pétalos ovalados de punta roma, crema blanca, de 0,22–0,26 m
# (10–12 px a 46 px/m); la base de cada pétalo, dorada (FlorCalida) y el botón, pequeño y anaranjado (FlorCentro). Van en
# racimos apretados que se solapan, algo ahuecadas. Unos 40 triángulos por flor.


def _lamina_mats(p, verts, caras, mats, luz, normal_up=0.3):
    """Láminas con un material por cara y normales «de bola» alrededor de `luz` (copia de corazon_flor.lamina_mats,
    que no se importa porque ese módulo está cambiando)."""
    B = [U(*p.T(v)) for v in verts]
    c = U(*p.T(tuple(luz)))
    arriba = Vector((0.0, 0.0, 1.0))
    vs = []
    for co in B:
        bv = p.bm.verts.new(co)
        n = co - c
        n = n.normalized() if n.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        bv[p.nrm] = (n + arriba * normal_up).normalized()
        bv[p.has_nrm] = 1
        vs.append(bv)
    for cara, mat in zip(caras, mats):
        n = (B[cara[1]] - B[cara[0]]).cross(B[cara[2]] - B[cara[0]])
        medio = sum((B[i] for i in cara), Vector()) / len(cara)
        hacia = (medio - c).normalized() + arriba * normal_up
        orden = list(cara) if n.dot(hacia) >= 0.0 else list(reversed(cara))
        try:
            f = p.bm.faces.new([vs[i] for i in orden])
        except ValueError:
            continue
        f.material_index = p.slot(mat)
        f.smooth = True


def flor(p, c, normal, tam, semilla, petalos=None):
    """Flor estrellada del arco: pétalos ovalados algo ahuecados y caídos, base dorada y botón anaranjado."""
    rng = random.Random(semilla * 389 + 1)
    n = Vector(normal).normalized()
    ref = ARR if abs(n.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = ref.cross(n).normalized()
    v = n.cross(u).normalized()
    C = Vector(c)
    R = tam / 2.0
    k = petalos or rng.choice((6, 7, 7))
    giro = rng.uniform(0.0, 6.28)
    w = math.pi / k * 0.78
    verts, caras, mats = [], [], []
    for i in range(k):
        a = giro + 2.0 * math.pi * (i + rng.uniform(-0.1, 0.1)) / k
        L = rng.uniform(0.86, 1.04)
        cae = rng.uniform(0.0, 0.16)
        b0 = len(verts)
        for (r, da, h) in ((0.16, 0.0, 0.10), (0.55, -w, 0.12), (0.90, -0.55 * w, 0.06 - cae), (1.0, 0.0, 0.03 - cae),
                           (0.90, 0.55 * w, 0.06 - cae), (0.55, w, 0.12)):
            aa = a + da
            verts.append(tuple(C + (u * math.cos(aa) + v * math.sin(aa)) * (r * R * L) + n * (h * R)))
        caras += [[b0, b0 + 1, b0 + 5], [b0 + 1, b0 + 2, b0 + 3], [b0 + 1, b0 + 3, b0 + 5], [b0 + 5, b0 + 3, b0 + 4]]
        mats += [FLOR_C, FLOR, FLOR, FLOR]
    _lamina_mats(p, verts, caras, mats, tuple(C - n * (R * 2.2)), normal_up=0.25)
    # Botón: cúpula baja de seis lados.
    pts = [tuple(C + n * (0.20 * R))]
    for i in range(6):
        a = giro + 2.0 * math.pi * i / 6
        d = u * math.cos(a) + v * math.sin(a)
        pts.append(tuple(C + d * (0.2 * R) + n * (0.13 * R)))
        pts.append(tuple(C + d * (0.12 * R) + n * (0.02 * R)))
    p.hull(pts, FLOR_N, smooth=True)


def hoja(p, base, direccion, normal, largo, semilla):
    """Hoja lanceolada verde oscura (musgo, dos caras) que asoma entre las flores."""
    rng = random.Random(semilla)
    d = Vector(direccion).normalized()
    n = Vector(normal).normalized()
    lado = d.cross(n).normalized() * (largo * rng.uniform(0.18, 0.24))
    b = Vector(base)
    verts = [tuple(b), tuple(b + d * (largo * 0.45) + lado), tuple(b + d * largo - n * (largo * 0.12)), tuple(b + d * (largo * 0.45) - lado)]
    lamina(p, verts, [[0, 1, 2], [0, 2, 3]], MUSGO, tuple(b - n * 0.5), normal_up=0.3)


# ================================================================ Arco_Raices
#
# Rasgos (det-arco-raices; medidos con la cámara de la pintura a 46,4 px/m en la fila 815):
#  1. Dos patas de cinco raíces trenzadas de 0,30–0,40 alrededor de un alma oscura; cada pata, un haz de 0,9 m que se
#     retuerce (una vuelta cada 3,2 m, en sentidos contrarios). Los pies, 0,3 m por detrás del origen (fila 805–808).
#  2. Claras lila grisáceas (CortezaBlanca) y oscuras pardo moradas (RaizOscura), 2 : 1: cuatro claras y una oscura por
#     pata, el alma oscura y la trenza oscura de dentro del hueco.
#  3. Arriba los dos haces se cruzan: el de la izquierda pasa por delante y baja por el hombro derecho hasta hundirse en
#     la otra pata; el de la derecha, por detrás. Corona de 2,9 a 4,0 m.
#  4. Hueco: arranque casi vertical y medio punto arriba; clave del hueco a 2,86 (pintado: fila 682).
#  5. La pata se abre como la base de un árbol: de cada una salen, entre 0,9 y 2,0 m de alto, cuatro raíces que bajan en
#     diagonal hasta el suelo a 1,5–2,6 m y siguen tendidas hasta hundirse (en la pintura llegan a la fila 790 por la
#     izquierda y a la 850 por la derecha, que van hacia delante). Las de más abajo rodean por fuera los postes con farol
#     y se hunden junto a ellos. Al pie, las raíces del haz se hunden cerca, sin cruzar el camino.
#  6. Raicillas oscuras cortas y retorcidas que cuelgan de la corona.
#  7. Unas 40 flores estrelladas de 0,28–0,34 en racimos apretados: el del hombro izquierdo rebosa por fuera (brotes con
#     flores hasta 1 m del arco), el del derecho es menor y unas pocas bajan por la pata derecha. Miran hacia fuera y hacia
#     quien llega (las del dorso, hacia el antepatio).
#  8. Motas doradas encendidas en la corteza clara.
#  9. Musgo en las corvas (donde la pata se dobla) y en las raíces del pie.
# 10. El dorso igual que el frente: los haces son redondos, las raíces del pie salen hacia delante y hacia atrás y hay
#     flores por los dos lados.
# Además: por dentro del hueco corre una trenza de dos raíces oscuras (el arco oscuro que la pintura dibuja dentro del
# claro), que nace y muere dentro de las patas.

ARCO_POSTES = ((-1.6, -1.7), (1.6, -1.8))   # sitios de Poste_Farol_Arco respecto al origen del arco (§10)
POSTE_MEDIO = 0.34                          # medio zócalo del poste (0,68)
HACIA_CAMARA = Vector((0.0, 0.45, -0.89))   # desde el arco hacia la cámara de la pintura (y casi la de juego)

# Eje de cada haz (x, y, z): de su pie, por la corona, hasta hundirse en la otra pata.
EJE_IZQ = [(-1.80, 0.00, 0.32), (-1.81, 0.60, 0.24), (-1.76, 1.35, 0.10), (-1.64, 2.05, 0.02), (-1.36, 2.70, -0.05), (-0.86, 3.20, -0.10),
           (-0.15, 3.44, -0.13), (0.55, 3.36, -0.12), (1.10, 3.02, -0.07), (1.47, 2.52, 0.00), (1.64, 1.98, 0.08)]
EJE_DER = [(1.78, 0.00, 0.30), (1.80, 0.60, 0.22), (1.76, 1.35, 0.10), (1.66, 2.05, 0.06), (1.40, 2.72, 0.09), (0.90, 3.24, 0.13),
           (0.20, 3.47, 0.15), (-0.50, 3.38, 0.13), (-1.05, 3.05, 0.08), (-1.45, 2.56, 0.02), (-1.63, 2.00, -0.01)]
# Raíces de cada haz: (distancia al eje, radio, material, raíz del pie en planta relativa al pie [(dx, dz)...]). La
# primera dirección del pie fija dónde va la raíz dentro del haz (así ninguna cruza por debajo de las otras); con un
# solo punto, la raíz se hunde ahí mismo.
HEBRAS_IZQ = [
    (0.25, 0.20, CB, [(-0.50, 0.04), (-1.00, 0.12), (-1.40, 0.06)]),        # fuera
    (0.26, 0.17, CB, [(-0.28, 0.42), (-0.60, 0.80), (-0.80, 1.10)]),        # fuera y atrás
    (0.25, 0.16, CB, [(0.30, 0.46)]),                                       # atrás y dentro: se hunde
    (0.27, 0.15, RO, [(0.42, -0.24)]),                                      # delante y dentro: se hunde
    (0.24, 0.16, CB, [(-0.34, -0.38), (-0.62, -0.72), (-0.70, -0.98)]),     # fuera y delante
]
HEBRAS_DER = [
    (0.25, 0.20, CB, [(0.50, -0.08), (1.00, -0.30), (1.38, -0.42)]),
    (0.26, 0.17, CB, [(0.36, 0.36), (0.80, 0.68), (1.05, 0.95)]),
    (0.25, 0.16, RO, [(-0.30, 0.46)]),
    (0.27, 0.15, CB, [(-0.42, -0.24)]),
    (0.24, 0.16, CB, [(0.30, -0.42), (0.55, -0.80), (0.62, -1.05)]),
]
# Raíces que salen de la pata en alto y bajan en diagonal (rasgo 5): (altura de salida, dirección en planta (grados desde
# +x hacia +z), radio, material, distancia a la que toca el suelo, trecho tendido; o la planta explícita [(dx, dz)...]
# desde el eje del pie para las que rodean los postes).
VUELOS_IZQ = [
    (1.95, 177.0, 0.15, CB, 2.35, 0.75, None),
    (1.50, 203.0, 0.13, CB, 1.85, 0.80, None),
    (1.25, 150.0, 0.13, RO, 1.60, 0.70, None),
    (0.95, 238.0, 0.11, CB, None, None, [(-0.55, -0.62), (-0.60, -1.25), (-0.66, -1.85), (-0.42, -2.42)]),
]
VUELOS_DER = [
    (1.90, -14.0, 0.15, CB, 2.45, 0.85, None),
    (1.45, -38.0, 0.13, CB, 2.05, 0.95, None),
    (1.20, 28.0, 0.13, RO, 1.65, 0.65, None),
    (0.95, -58.0, 0.11, CB, None, None, [(0.58, -0.60), (0.66, -1.30), (0.68, -1.95), (0.42, -2.55)]),
]
ARCO_VUELTA = 3.2
INTERIOR = [(-1.62, 0.95, 0.10), (-1.40, 1.30, 0.02), (-1.27, 1.80, -0.04), (-1.08, 2.42, -0.06), (-0.60, 2.84, -0.05),
            (0.05, 2.97, -0.03), (0.65, 2.84, -0.03), (1.10, 2.42, -0.05), (1.28, 1.80, -0.03), (1.40, 1.30, 0.02), (1.62, 0.95, 0.10)]


def marco_eje(pts):
    """Tangente, normal y binormal por transporte paralelo, con la normal inicial lo más parecida a +x (al pie de una
    pata que sube, N = +x y B = −z: el desfase φ pone la raíz en la dirección (cos φ, −sin φ) de la planta)."""
    n = len(pts)
    T = []
    for i in range(n):
        t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        T.append(t.normalized())
    X = Vector((1.0, 0.0, 0.0))
    nrm = (X - T[0] * X.dot(T[0])).normalized()
    N, B = [], []
    for t in T:
        nrm = (nrm - t * nrm.dot(t)).normalized()
        N.append(nrm.copy())
        B.append(t.cross(nrm))
    return T, N, B


def eje_a_altura(eje, y):
    """Punto del eje (lista densa) a la altura y, en el tramo de la pata (antes de la corona)."""
    for a, b in zip(eje, eje[1:]):
        if a.y <= y <= b.y:
            return a.lerp(b, (y - a.y) / max(b.y - a.y, 1e-6))
    return eje[0]


def haz_arco(p, eje_ctrl, hebras, sentido, semilla, alma_mat=RO):
    """Una pata del arco: raíces trenzadas alrededor del eje, con su raíz al pie, y el alma oscura. Devuelve el eje denso
    y [(puntos, radios, material)] de cada raíz (para las motas, el musgo y las flores)."""
    rng = random.Random(semilla)
    eje = denso(eje_ctrl, 0.22)
    T, N, B = marco_eje(eje)
    S = [0.0]
    for a, b in zip(eje, eje[1:]):
        S.append(S[-1] + (b - a).length)
    total = S[-1]
    pie = Vector(eje_ctrl[0])
    y_bajo = 0.42
    i_bajo = next(i for i, q in enumerate(eje) if q.y >= y_bajo)
    hechas = []
    for k, (e0, r0, mat, suelo_xz) in enumerate(hebras):
        alfa = math.atan2(suelo_xz[0][1], suelo_xz[0][0])
        phi0 = -alfa - sentido * 2.0 * math.pi * S[i_bajo] / ARCO_VUELTA
        fin = rng.uniform(0.86, 0.97)            # dónde acaba la raíz (fracción del eje), ya dentro de la otra pata
        ctrl, rr = [], []
        for i in range(i_bajo, len(eje)):
            u = S[i] / total
            if u > fin:
                break
            phi = phi0 + sentido * 2.0 * math.pi * S[i] / ARCO_VUELTA
            abre = 0.16 * max(0.0, 1.0 - eje[i].y / 0.95)       # al pie se abren
            e = e0 * (1.0 + 0.12 * math.sin(S[i] * 1.7 + k * 1.3)) + abre
            q = eje[i] + (N[i] * math.cos(phi) + B[i] * math.sin(phi)) * e
            ctrl.append(tuple(q))
            # Radio: lleno en la pata, algo menor en la corona, y se afila al hundirse en la otra pata.
            k_r = 1.12 - 0.22 * u
            if u > fin - 0.16:
                k_r *= max(0.25, (fin - u) / 0.16)
            rr.append(r0 * k_r)
        # Raíz del pie: de la pata al suelo y, si sigue, tendida hasta hundirse.
        cola, cola_r = [], []
        if len(suelo_xz) == 1:
            dx, dz = suelo_xz[0]
            cola, cola_r = [(pie.x + dx, -0.10, pie.z + dz)], [r0 * 0.55]
        else:
            for j, (dx, dz) in enumerate(suelo_xz):
                t = (j + 1) / len(suelo_xz)
                r = r0 * (1.0 - 0.6 * t)
                y = r * 0.32 if j < len(suelo_xz) - 1 else -0.05
                cola.append((pie.x + dx, y, pie.z + dz))
                cola_r.append(r if j < len(suelo_xz) - 1 else 0.03)
        ctrl = list(reversed(cola)) + ctrl
        rr = list(reversed(cola_r)) + rr
        pts, rs = raiz(p, ctrl, rr, mat, paso=0.22, seg=7, aplasta=0.8, estria=0.08, semilla=semilla * 10 + k, nudos=0.06, pasos=4)
        hechas.append((pts, rs, mat))
    # Alma: tapa el hueco del haz para que no se vea a través.
    alma = [tuple(pie + Vector((0.0, -0.12, 0.0)))] + [tuple(q) for q in eje[2:int(len(eje) * 0.9):2]]
    raiz(p, alma, [0.16, 0.18, 0.17, 0.15, 0.06], alma_mat, paso=0.24, seg=6, aplasta=1.0, estria=0.0, semilla=semilla + 99)
    return eje, hechas


def vuelos(p, eje, lista, semilla):
    """Raíces que salen de la pata en alto y bajan en diagonal hasta el suelo, como las de la base de un árbol (rasgo 5)."""
    pie = eje[0]
    hechas = []
    for k, (ys, ang, r, mat, D, L2, planta) in enumerate(lista):
        a = math.radians(ang)
        d = Vector((math.cos(a), 0.0, math.sin(a)))
        q0 = eje_a_altura(eje, ys)
        lado = Vector((-d.z, 0.0, d.x)) * (0.18 if k % 2 else -0.18)
        if planta is None:
            suelo = [pie + d * (D * 0.48) + lado * 0.3, pie + d * D + lado * 0.6, pie + d * (D + L2) + lado * 0.2,
                     pie + d * (D + L2 + 0.35) - lado * 0.3]
        else:
            suelo = [pie + Vector((dx, 0.0, dz)) for (dx, dz) in planta]
        ctrl = [q0 + d * 0.12, q0 + d * 0.5 + Vector((0.0, -0.06, 0.0))]
        rr = [r * 0.95, r]
        n = len(suelo)
        for j, s in enumerate(suelo):
            t = (j + 1) / n
            if j == 0:
                y = ys * 0.3                      # baja en diagonal: empinada junto a la pata, tendida al llegar
                rj = r * 0.9
            elif j < n - 1:
                rj = r * (0.85 - 0.45 * t)
                y = rj * 0.32
            else:
                rj, y = 0.025, -0.05
            ctrl.append((s.x, y, s.z))
            rr.append(rj)
        pts, rs = raiz(p, [tuple(c) for c in ctrl], rr, mat, paso=0.2, seg=6, aplasta=0.8, estria=0.08, semilla=semilla + k, nudos=0.08,
                       pasos=4)
        hechas.append((pts, rs, mat))
    return hechas


def trenza(p, ctrl, r1, r2, mat, semilla, vuelta=1.1, sep=None, paso=0.17):
    """Dos raíces que se enroscan una en otra a lo largo de `ctrl` (el arco oscuro de dentro del hueco)."""
    eje = denso(ctrl, paso)
    T, N, B = marco_eje(eje)
    sep = sep if sep is not None else (r1 + r2) * 0.55
    rng = random.Random(semilla)
    fase = rng.uniform(0.0, 6.28)
    s, h1, h2 = 0.0, [], []
    for i, q in enumerate(eje):
        if i:
            s += (q - eje[i - 1]).length
        phi = fase + 2.0 * math.pi * s / vuelta
        d = N[i] * math.cos(phi) + B[i] * math.sin(phi)
        h1.append(q + d * sep)
        h2.append(q - d * sep)
    n = len(eje)
    salida = []
    for h, r in ((h1, r1), (h2, r2)):
        rs = [r * min(1.0, 0.35 + 0.65 * min(i, n - 1 - i) / max(n * 0.12, 1)) * (1.0 + 0.1 * math.sin(i * 0.7 + r * 50)) for i in range(n)]
        tubo_raiz(p, h, rs, mat, seg=5, estria=0.05, semilla=semilla + int(r * 1000))
        salida.append((h, rs))
    return salida


def _flores_brote(p, base, fin, n, semilla, mirar, tam=(0.28, 0.34)):
    """Brote oscuro que sale del haz con un racimo de `n` flores apretadas en su mitad de fuera."""
    rng = random.Random(semilla)
    b, f = Vector(base), Vector(fin)
    medio = (b + f) / 2 + Vector((0.0, 0.12, 0.0))
    pts, _rs = raiz(p, [tuple(b), tuple(medio), tuple(f)], [0.034, 0.026, 0.017], RO, paso=0.09, seg=5, aplasta=1.0, estria=0.0,
                    semilla=semilla)
    fuera = (f - b).normalized()
    out = []
    for j in range(n):
        t = 1.0 - 0.55 * j / max(n - 1, 1)
        i = min(len(pts) - 1, int(t * (len(pts) - 1)))
        lado = fuera.cross(ARR)
        lado = lado.normalized() if lado.length > 1e-3 else Vector((0.0, 0.0, 1.0))
        q = pts[i] + lado * rng.uniform(-0.13, 0.13) + ARR * rng.uniform(0.02, 0.1)
        nrm = (fuera * 0.35 + ARR * 0.35 + mirar * 0.75 + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.1, 0.2), rng.uniform(-0.25, 0.25))))
        out.append((q, nrm.normalized(), rng.uniform(*tam)))
    return out


def arco_raices():
    p = piece("Arco_Raices")
    rng = random.Random(4301)
    # 1, 2, 3, 5. Las dos patas: cada una un haz trenzado que cruza por la corona y se hunde en la otra.
    eje_i, izq = haz_arco(p, EJE_IZQ, HEBRAS_IZQ, 1.0, 431)
    eje_d, der = haz_arco(p, EJE_DER, HEBRAS_DER, -1.0, 437)
    # 4. Trenza oscura por dentro del hueco.
    interior = trenza(p, INTERIOR, 0.085, 0.07, RO, 441, vuelta=1.15)
    # Luz libre (antes de lo que cuelga y de las raíces que bajan por fuera): lo que dejan las patas a la altura del paso.
    vs = [de_blender(v.co) for v in p.bm.verts]
    banda = [v for v in vs if 0.3 < v.y < 1.8 and abs(v.z) < 0.9]
    luz_izq = max(v.x for v in banda if v.x < 0.0)
    luz_der = min(v.x for v in banda if v.x > 0.0)
    pie = [v for v in vs if 0.0 < v.y < 0.3 and abs(v.z) < 0.9 and abs(v.x) < 1.8]
    pie_izq = max((v.x for v in pie if v.x < 0.0), default=-1.3)
    pie_der = min((v.x for v in pie if v.x > 0.0), default=1.3)
    # 5. Raíces que bajan en diagonal desde lo alto de las patas.
    vi = vuelos(p, eje_i, VUELOS_IZQ, 4330)
    vd = vuelos(p, eje_d, VUELOS_DER, 4340)
    # Raicillas en el suelo, siempre hacia fuera (ninguna cruza el camino).
    for k, (pts, rs, mat) in enumerate(vi + vd + [izq[0], der[0], izq[1], der[1]]):
        suelo = [i for i in range(2, len(pts) - 2) if pts[i].y < 0.12]
        for j, i in enumerate(suelo[1::max(2, len(suelo) // 2)][:1 if k < 8 else 0]):
            t = (pts[i + 1] - pts[i - 1]).normalized()
            d = Vector((t.x, 0.0, t.z)).normalized()
            lat = Vector((-d.z, 0.0, d.x))
            if lat.x * pts[i].x < 0.0:
                lat = -lat
            d = d * 0.5 + lat * 0.85
            raicilla(p, tuple(pts[i]), (d.x, d.z), rng.uniform(0.45, 0.8), max(0.035, rs[i] * 0.42), 4400 + k * 10 + j, mat=mat,
                     horquilla=(k % 2 == 0), seg=4, paso=0.1)
    # 6. Raicillas cortas y retorcidas que cuelgan de la corona (ninguna baja de 2,45).
    for k in range(5):
        x = -0.8 + 1.6 * (k + rng.uniform(0.2, 0.8)) / 5
        h, rs = interior[k % 2]
        i = min(range(len(h)), key=lambda j: abs(h[j].x - x) + (0.0 if h[j].y > 2.0 else 9.0))
        q = h[i]
        largo = rng.uniform(0.18, 0.32)
        s = 1.0 if k % 2 else -1.0
        raiz(p, [(q.x, q.y, q.z), (q.x + s * 0.06, q.y - largo * 0.45, q.z + 0.04), (q.x + s * 0.02, q.y - largo * 0.8, q.z - 0.04),
                 (q.x + s * 0.09, max(2.45, q.y - largo), q.z + 0.02)], [0.03, 0.024, 0.018, 0.0], RO, paso=0.05, seg=5, aplasta=1.0,
             estria=0.0, semilla=4500 + k, pasos=3)
    # 8. Motas doradas en las raíces claras.
    for k, (pts, rs, mat) in enumerate(izq + der + vi + vd):
        if mat == CB:
            motas_en(p, pts, rs, 4 if k < 10 else 3, 4600 + k, r=0.032)
    for h, rs in interior:
        motas_en(p, h, rs, 2, 4650 + len(h), r=0.026)
    # 9. Musgo en las corvas (por fuera, donde la pata se dobla) y en las raíces del pie.
    for k, (eje, s) in enumerate(((eje_i, -1.0), (eje_d, 1.0))):
        q = eje_a_altura(eje, 2.3)
        cojin(p, (q.x + s * 0.32, q.y + 0.28, q.z - 0.05), 0.13, 0.2, 0.04, 4700 + k, fleco=(s, 0.0))
    for k, (pts, rs, mat) in enumerate([vi[0], vd[0], vi[2], vd[1]]):
        i = next((i for i in range(len(pts)) if pts[i].y < 0.1), len(pts) // 2)
        q = pts[min(i + 1, len(pts) - 1)]
        cojin(p, (q.x, q.y + rs[i] * 0.8, q.z), 0.13, 0.1, 0.035, 4710 + k)
    # 7. Flores: racimos de los hombros (en el haz y en brotes que salen hacia fuera) y unas pocas por la pata derecha.
    centro_arco, rx, ry = Vector((0.0, 1.85, 0.0)), 1.72, 1.6

    def en_arco(th, fuera, z, mirar):
        a = math.radians(th)
        n = Vector((math.cos(a), math.sin(a) * 1.05, 0.0)).normalized()
        q = centro_arco + Vector((rx * math.cos(a), ry * math.sin(a), 0.0)) + n * fuera
        q.z = z
        return q, (n * 0.6 + mirar * 0.7 + Vector((0.0, 0.0, z * 0.8))).normalized()

    atras = Vector((0.0, 0.45, 0.89))

    def de_frente(th, u, lado):
        """Flor en la cara de delante (lado −1) o de detrás (+1) del haz, a `u` m del eje hacia fuera del arco."""
        a = math.radians(th)
        n = Vector((math.cos(a), math.sin(a) * 1.05, 0.0)).normalized()
        q = centro_arco + Vector((rx * math.cos(a), ry * math.sin(a), 0.0)) + n * u
        q.z = lado * (0.40 + 0.06 * (1.0 - abs(u) / 0.45)) + rng.uniform(-0.03, 0.03)
        mirar = HACIA_CAMARA if lado < 0 else atras
        return q, (mirar * 0.85 + n * 0.35 + Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.1, 0.15), 0.0))).normalized()

    flores = []
    # Hombro izquierdo (el racimo grande): una masa que cubre el frente del hombro, de lo alto de la corona al costado,
    # por el borde y por la cara de delante, y un brote que rebosa por fuera; tres por detrás.
    for k in range(9):
        th = 96.0 + 56.0 * (k + rng.uniform(0.15, 0.85)) / 9
        q, n = en_arco(th, rng.uniform(0.38, 0.5), rng.uniform(-0.45, -0.1), HACIA_CAMARA)
        flores.append((q, n, rng.uniform(0.32, 0.38)))
    for k in range(8):
        th = 104.0 + 46.0 * (k + rng.uniform(0.1, 0.9)) / 8
        q, n = de_frente(th, rng.uniform(-0.05, 0.42), -1.0)
        flores.append((q, n, rng.uniform(0.32, 0.38)))
    for k in range(3):
        th = 104.0 + 42.0 * (k + rng.uniform(0.1, 0.9)) / 3
        q, n = de_frente(th, rng.uniform(0.0, 0.4), 1.0)
        flores.append((q, n, rng.uniform(0.3, 0.36)))
    flores += _flores_brote(p, (-1.62, 2.95, -0.22), (-2.68, 2.8, -0.48), 5, 4800, HACIA_CAMARA, tam=(0.31, 0.36))
    # Hombro derecho: borde y cara de delante, un brote corto y tres por la pata; dos por detrás.
    for k in range(6):
        th = 30.0 + 54.0 * (k + rng.uniform(0.15, 0.85)) / 6
        q, n = en_arco(th, rng.uniform(0.38, 0.5), rng.uniform(-0.45, -0.1), HACIA_CAMARA)
        flores.append((q, n, rng.uniform(0.31, 0.36)))
    for k in range(4):
        th = 36.0 + 40.0 * (k + rng.uniform(0.1, 0.9)) / 4
        q, n = de_frente(th, rng.uniform(0.0, 0.42), -1.0)
        flores.append((q, n, rng.uniform(0.31, 0.36)))
    for k in range(2):
        th = 40.0 + 30.0 * k + rng.uniform(-5.0, 5.0)
        q, n = de_frente(th, rng.uniform(0.0, 0.4), 1.0)
        flores.append((q, n, rng.uniform(0.3, 0.35)))
    flores += _flores_brote(p, (1.45, 2.85, -0.2), (2.22, 2.95, -0.46), 3, 4820, HACIA_CAMARA, tam=(0.3, 0.35))
    for k, (y, z) in enumerate(((2.05, -0.28), (1.72, -0.12))):
        flores.append((Vector((2.2 + rng.uniform(-0.03, 0.05), y, z)), (Vector((1.0, 0.3, 0.0)) * 0.6 + HACIA_CAMARA * 0.6).normalized(),
                       rng.uniform(0.3, 0.34)))
    for k, (q, n, tam) in enumerate(flores):
        flor(p, tuple(q), tuple(n), tam, 4900 + k)
        if k % 3 == 0:
            lado = n.cross(ARR)
            lado = lado.normalized() if lado.length > 1e-3 else Vector((1.0, 0.0, 0.0))
            hoja(p, tuple(q - n * 0.04), tuple((lado * (1 if k % 2 else -1) - n * 0.3).normalized()), tuple(n), rng.uniform(0.14, 0.19), 5000 + k)
    altos = [de_blender(v.co).y for v in p.bm.verts if abs(de_blender(v.co).x) < 0.7]
    luz_alto = min(y for y in altos if y > 1.0)
    encaje(f"Arco_Raices: origen en el centro de su apoyo, a ras del suelo de fuera (−0,40 en el mundo); giro 0. Postes con farol "
           f"(Poste_Farol_Arco) en ({ARCO_POSTES[0][0]:+.2f}, 0, {ARCO_POSTES[0][1]:+.2f}) y ({ARCO_POSTES[1][0]:+.2f}, 0, {ARCO_POSTES[1][1]:+.2f}) "
           f"respecto al origen (§10): las raíces del pie los rodean por fuera, a 0,4 m o más de su zócalo, y se hunden junto a ellos")
    encaje(f"Arco_Raices: luz libre de x = {luz_izq:+.2f} a {luz_der:+.2f} ({luz_der - luz_izq:.2f} m) entre 0,30 y 1,80 de alto (más arriba se cierra en medio punto); al pie, "
           f"de {pie_izq:+.2f} a {pie_der:+.2f} ({pie_der - pie_izq:.2f}); paso libre hasta {luz_alto:.2f} (lo más bajo de las raicillas "
           f"que cuelgan; la clave del hueco está a 2,86). Pies de las patas en z +0,30. Para el IsoOccluder: patas de x ±1,30 a ±2,30 "
           f"(raíces del pie hasta ±4,2), corona de 2,85 a 4,05")
    return p


# ================================================================ Raíces tendidas
#
# Rasgos (det-raices-tendidas, det-arbol-raices-base): 1) tubo por curva de sección ovalada; 2) un tercio enterradas;
# 3) fibras a lo largo; 4) la punta se hunde, nunca en el aire; 5) raicillas laterales que también se hunden; 6) A larga,
# casi recta, con dos ramales, clara; 7) B en S, oscura; 8) C corta y gruesa, clara, acabada en garra; 9) motas en las
# claras; 10) el extremo grueso (−x) sale de la tierra con el diámetro de las patas del arco o de los contrafuertes del
# árbol (0,40–0,44): se puede meter en una pata o dejar suelta, sin tapa a la vista.


def raiz_tendida_a():
    p = piece("Raiz_Tendida_A")
    rng = random.Random(5101)
    main = [(-2.25, -0.20, 0.0), (-2.05, 0.17, 0.02), (-1.65, 0.38, 0.03), (-1.10, 0.29, 0.0), (-0.50, 0.12, -0.05), (0.30, 0.06, 0.03),
            (1.10, 0.04, -0.03), (1.80, 0.02, 0.04), (2.25, -0.07, 0.0)]
    pts, rs = raiz(p, main, [0.21, 0.21, 0.205, 0.19, 0.16, 0.13, 0.10, 0.07, 0.03], CB, paso=0.13, seg=8, estria=0.08, semilla=5101,
                   nudos=0.07)
    r1 = raiz(p, tendida([(-0.95, 0.06), (-0.35, 0.32), (0.35, 0.50), (0.85, 0.58)], [0.10, 0.08, 0.055, 0.025]), [0.10, 0.08, 0.055, 0.025],
              CB, paso=0.11, seg=6, estria=0.06, semilla=5102)
    r2 = raiz(p, tendida([(0.15, -0.04), (0.80, -0.30), (1.40, -0.50), (1.72, -0.60)], [0.085, 0.065, 0.04, 0.02]),
              [0.085, 0.065, 0.04, 0.02], CB, paso=0.11, seg=6, estria=0.06, semilla=5103)
    for k, (i, lado) in enumerate(((10, 1), (18, -1), (25, 1))):
        i = min(i, len(pts) - 2)
        t = (pts[i + 1] - pts[i - 1]).normalized()
        d = Vector((t.x, 0.0, t.z)) * 0.5 + Vector((-t.z, 0.0, t.x)) * lado
        raicilla(p, tuple(pts[i]), (d.x, d.z), rng.uniform(0.32, 0.5), rs[i] * 0.33, 5110 + k, horquilla=(k == 1))
    motas_en(p, pts, rs, 7, 5120)
    motas_en(p, *r1, 2, 5121)
    cojin(p, (-1.55, 0.38 + 0.2, 0.02), 0.2, 0.15, 0.05, 5130, fleco=(0.0, -1.0))
    encaje("Raiz_Tendida_A: extremo grueso en x = −2,25 (Ø 0,42, sale de la tierra en −2,05; joroba a 0,60 en −1,65); punta hundida en +2,25; "
           "ramales hacia +z (hasta z +0,58) y −z (hasta −0,60)")
    return p


def raiz_tendida_b():
    p = piece("Raiz_Tendida_B")
    rng = random.Random(5201)
    main = [(-1.75, -0.18, -0.25), (-1.56, 0.18, -0.30), (-1.15, 0.30, -0.45), (-0.55, 0.13, -0.55), (0.0, 0.07, -0.15), (0.50, 0.06, 0.35),
            (1.05, 0.04, 0.62), (1.50, 0.02, 0.55), (1.75, -0.06, 0.40)]
    pts, rs = raiz(p, main, [0.20, 0.20, 0.19, 0.16, 0.14, 0.12, 0.09, 0.06, 0.03], RO, paso=0.13, seg=8, estria=0.09, semilla=5201,
                   nudos=0.08)
    for k, (i, lado) in enumerate(((7, 1), (12, -1), (17, 1), (21, -1))):
        i = min(i, len(pts) - 2)
        t = (pts[i + 1] - pts[i - 1]).normalized()
        d = Vector((t.x, 0.0, t.z)) * 0.4 + Vector((-t.z, 0.0, t.x)) * lado
        raicilla(p, tuple(pts[i]), (d.x, d.z), rng.uniform(0.3, 0.55), rs[i] * 0.36, 5210 + k, mat=RO, horquilla=(k % 2 == 0))
    cojin(p, (-1.12, 0.30 + 0.17, -0.45), 0.18, 0.13, 0.05, 5230)
    encaje("Raiz_Tendida_B: extremo grueso en x = −1,75 (Ø 0,40); S en planta de z −0,55 a +0,62; punta hundida en +1,75")
    return p


def raiz_tendida_c():
    p = piece("Raiz_Tendida_C")
    rng = random.Random(5301)
    main = [(-1.50, -0.18, 0.0), (-1.30, 0.17, 0.03), (-0.95, 0.24, 0.0), (-0.30, 0.13, -0.06), (0.40, 0.09, 0.02), (1.00, 0.06, 0.06),
            (1.38, -0.02, 0.05)]
    pts, rs = raiz(p, main, [0.22, 0.22, 0.21, 0.19, 0.16, 0.12, 0.06], CB, paso=0.12, seg=8, estria=0.09, semilla=5301, nudos=0.1)
    # Garra del final: dos puntas que se abren y se hunden.
    for k, fin in enumerate(((1.48, 0.38), (1.52, -0.28))):
        raiz(p, [(0.95, 0.06, 0.05), ((0.95 + fin[0]) / 2, 0.06, (0.05 + fin[1]) / 2), (fin[0], -0.04, fin[1])], [0.075, 0.055, 0.02], CB,
             paso=0.09, seg=6, estria=0.05, semilla=5310 + k)
    for k, (i, lado) in enumerate(((6, -1), (11, 1))):
        t = (pts[i + 1] - pts[i - 1]).normalized()
        d = Vector((t.x, 0.0, t.z)) * 0.3 + Vector((-t.z, 0.0, t.x)) * lado
        raicilla(p, tuple(pts[i]), (d.x, d.z), rng.uniform(0.32, 0.45), rs[i] * 0.3, 5320 + k)
    motas_en(p, pts, rs, 5, 5330)
    cojin(p, (-0.9, 0.24 + 0.18, 0.0), 0.18, 0.14, 0.05, 5340, fleco=(0.0, 1.0))
    encaje("Raiz_Tendida_C: extremo grueso en x = −1,50 (Ø 0,44, sale de la tierra en −1,30; joroba a 0,45); garra de dos puntas en +1,50")
    return p


# ================================================================ Juntas de raíz del suelo de la arena
#
# Rasgos (det-juntas-raiz, det-med-sectores): 1) raíz clara tendida sobre el adoquín, un tercio hundida; 2) sección oval
# de 0,20–0,22; 3) fibras; 4) raicillas de 0,2–0,5 a los lados que se hunden entre los adoquines, alguna en horquilla;
# 5) extremos de Ø 0,18, en el eje, a la misma altura y con la tangente de la junta: la siguiente empalma sin escalón
# (los extremos pasan 3 cm del largo útil, así se solapan); 6) A recta; 7) B en curva de 25° (sirve para los dos lados:
# puesta al revés, gira al otro); 8) C es el arranque: sale de la tierra con Ø 0,34 (empalma con la punta de una raíz
# del árbol, de 0,29 a 0,45, o con el pie de una raíz de grada), adelgaza hasta 0,18 y echa un ramal en Y hacia +z que se
# hunde; 9) alguna mota dorada.

JUNTA_R_PUNTA = 0.09
JUNTA_R = 0.105
JUNTA_SOLAPE = 0.03
JUNTA_R_FIN = JUNTA_R_PUNTA * 0.88   # la prolongación más fina: queda dentro de la vecina, sin superficies que se pisen
JUNTA_HUNDE = 0.3


def _junta_puntos(eje, radios):
    """Puntos de control de una junta a lo largo de su eje (lista de (x, z)) con el centro a JUNTA_HUNDE·r."""
    return [(x, r * JUNTA_HUNDE, z) for (x, z), r in zip(eje, radios)]


def _raicillas_junta(p, pts, rs, sitios, semilla):
    rng = random.Random(semilla)
    for k, (f, lado, largo, horq) in enumerate(sitios):
        i = min(max(1, int(f * (len(pts) - 1))), len(pts) - 2)
        t = (pts[i + 1] - pts[i - 1]).normalized()
        d = Vector((t.x, 0.0, t.z)) * rng.uniform(0.3, 0.7) + Vector((-t.z, 0.0, t.x)) * lado
        raicilla(p, tuple(pts[i]), (d.x, d.z), largo, 0.036, semilla + k, horquilla=horq, seg=5, paso=0.09)


def raiz_junta_a():
    p = piece("Raiz_Junta_A")
    L = 2.0
    h = L / 2 + JUNTA_SOLAPE
    eje = [(-h, 0.0), (-L / 2, 0.0), (-0.86, 0.0), (-0.45, 0.04), (0.0, -0.03), (0.42, 0.035), (0.86, 0.0), (L / 2, 0.0), (h, 0.0)]
    rad = [JUNTA_R_FIN, JUNTA_R_PUNTA, JUNTA_R_PUNTA + 0.005, 0.11, 0.108, 0.104, JUNTA_R_PUNTA + 0.005, JUNTA_R_PUNTA, JUNTA_R_FIN]
    pts, rs = raiz(p, _junta_puntos(eje, rad), rad, CB, paso=0.1, seg=7, estria=0.08, semilla=5401, nudos=0.05, limpia=True)
    _raicillas_junta(p, pts, rs, ((0.22, 1, 0.42, True), (0.4, -1, 0.3, False), (0.63, 1, 0.26, False), (0.8, -1, 0.48, True)), 5410)
    motas_en(p, pts, rs, 2, 5420, r=0.02)
    encaje(f"Raiz_Junta_A: recta, largo útil {L:.2f}; extremos en (∓{L / 2:.2f}, {JUNTA_R_PUNTA * JUNTA_HUNDE:.3f}, 0) con Ø {2 * JUNTA_R_PUNTA:.2f} "
           f"y tangente +x; pasan {JUNTA_SOLAPE:.2f} del largo útil (solape con la siguiente)")
    return p


def _arco_junta(L, grados, n=8):
    """Eje (x, z) de un tramo curvo de largo L que gira `grados` a la izquierda (hacia +z yendo hacia +x), con la cuerda
    en el eje x y centrada en el origen. Devuelve los puntos, la cuerda y la tangente de cada extremo."""
    g = math.radians(grados)
    Rr = L / g
    medio = g / 2
    zc = Rr * math.cos(medio)
    pts = []
    for i in range(n + 1):
        f = -medio + g * i / n
        pts.append((Rr * math.sin(f), zc - Rr * math.cos(f)))
    return pts, 2 * Rr * math.sin(medio), (-grados / 2, grados / 2)


def raiz_junta_b():
    p = piece("Raiz_Junta_B")
    L, giro = 1.8, 25.0
    eje, cuerda, (t0, t1) = _arco_junta(L, giro, 8)
    # Prolonga los extremos por su tangente (solape).
    a0, a1 = math.radians(t0), math.radians(t1)
    eje = [(eje[0][0] - JUNTA_SOLAPE * math.cos(a0), eje[0][1] - JUNTA_SOLAPE * math.sin(a0))] + eje + \
          [(eje[-1][0] + JUNTA_SOLAPE * math.cos(a1), eje[-1][1] + JUNTA_SOLAPE * math.sin(a1))]
    rad = [JUNTA_R_FIN, JUNTA_R_PUNTA] + [0.1, 0.108, 0.112, 0.11, 0.106, 0.1, 0.095] + [JUNTA_R_PUNTA, JUNTA_R_FIN]
    pts, rs = raiz(p, _junta_puntos(eje, rad), rad, CB, paso=0.1, seg=7, estria=0.08, semilla=5501, nudos=0.06, limpia=True)
    _raicillas_junta(p, pts, rs, ((0.18, -1, 0.36, False), (0.36, 1, 0.5, True), (0.58, -1, 0.42, True), (0.84, 1, 0.24, False)), 5510)
    motas_en(p, pts, rs, 2, 5520, r=0.02)
    encaje(f"Raiz_Junta_B: curva de {giro:.0f}° a la izquierda (hacia +z yendo hacia +x), largo útil {L:.2f}, cuerda {cuerda:.3f} sobre el eje x "
           f"centrada en el origen; extremos en (∓{cuerda / 2:.3f}, {JUNTA_R_PUNTA * JUNTA_HUNDE:.3f}, 0) con Ø {2 * JUNTA_R_PUNTA:.2f} y tangentes "
           f"{t0:+.1f}° y {t1:+.1f}° respecto a la cuerda; puesta al revés (giro + 180°) gira a la derecha")
    return p


def raiz_junta_c():
    p = piece("Raiz_Junta_C")
    L = 1.2
    h = L / 2
    # Tronco: sale de la tierra grueso en −x y adelgaza hasta la punta de empalme en +x.
    main = [(-h - 0.03, -0.07, 0.0), (-0.46, 0.05, 0.0), (-0.24, 0.045, 0.01), (0.05, 0.035, -0.01), (0.36, 0.029, 0.0), (h, 0.027, 0.0),
            (h + JUNTA_SOLAPE, 0.027, 0.0)]
    pts, rs = raiz(p, main, [0.17, 0.17, 0.15, 0.125, 0.1, JUNTA_R_PUNTA, JUNTA_R_FIN], CB, paso=0.08, seg=7, estria=0.09, semilla=5601,
                   nudos=0.05, limpia=True)
    # Ramal de la Y hacia +z, que se hunde.
    rama = [(-0.22, 0.045, 0.03), (0.08, 0.035, 0.22), (0.38, 0.025, 0.45), (0.56, -0.04, 0.6)]
    r2 = raiz(p, rama, [0.085, 0.07, 0.05, 0.022], CB, paso=0.08, seg=6, estria=0.07, semilla=5602)
    _raicillas_junta(p, pts, rs, ((0.3, -1, 0.4, True), (0.72, -1, 0.26, False)), 5610)
    _raicillas_junta(p, *r2, ((0.5, 1, 0.3, False),), 5615)
    motas_en(p, pts, rs, 2, 5620, r=0.02)
    encaje(f"Raiz_Junta_C: arranque de junta, largo útil {L:.2f}; el extremo −x sale de la tierra en x = {-h:.2f} con Ø 0,34 (empalma con la punta "
           f"de una raíz del árbol, de 0,29 a 0,45, o con el pie de Raiz_Grada); punta de empalme en (+{h:.2f}, {JUNTA_R_PUNTA * JUNTA_HUNDE:.3f}, 0), "
           f"Ø {2 * JUNTA_R_PUNTA:.2f}, tangente +x; ramal en Y hacia +z que se hunde en (+0,56, +0,60)")
    return p


# ================================================================ Raíces de las gradas del sello
#
# Rasgos (det-sello): 1) raíz clara que baja de grada en grada; 2) se apoya en huella y tabica sin atravesarlas (el
# centro a 0,85 del radio sobre la piedra: asienta 2 cm); 3) A: perfil en escalón, baja dos gradas; 4) B: una grada, con
# raicillas en abanico; 5) raicillas que se agarran al canto y bajan por la tabica como garras (siguen la curva de la
# tabica, de radio 2,2–3,3); 6) sección oval; 7) fibras; 8) la punta de arriba se mete en la junta de la huella, junto a
# la tabica de la grada superior.
# Ejes: origen al pie de la tabica de abajo, sobre el suelo de abajo (la arena o la huella de la grada de debajo);
# +x hacia el centro de la grada (cuesta arriba); tabicas de 0,20; la de en medio de A, en x = GRADA_HUELLA.

GRADA_TABICA = 0.20
GRADA_HUELLA = 0.52        # huella de diseño (la de los costados de las gradas, rumbos 75–105° y 255–285°)
GRADA_R_TABICA = 2.9       # radio medio de las tabicas (2,2–3,3): las garras siguen su curva
GRADA_APLASTA = 0.85


def _sobre(y_piedra, r):
    """Altura del centro de una raíz de radio r (sección aplastada) apoyada en una piedra cuya cara está en y_piedra."""
    return y_piedra + r * GRADA_APLASTA * 0.85


def _garras(p, x_canto, y_canto, y_suelo, dedos, semilla):
    """Dedos de raíz que salen de la raíz junto al canto (x_canto, y_canto), se abren en abanico al pasar por él, bajan en
    diagonal pegados a la tabica (siguiendo su curva) y en el suelo de abajo siguen un poco y se hunden, alguno en
    horquilla. `dedos` = [(z donde toca el suelo, trecho por el suelo, horquilla, radio)]."""
    rng = random.Random(semilla)
    for k, (zf, fuera, horq, r0) in enumerate(dedos):
        z0 = rng.uniform(-0.035, 0.035)
        a = rng.uniform(0.05, 0.16)

        def x_cara(z):
            return x_canto + (z * z) / (2 * GRADA_R_TABICA) - r0 * 1.05     # la tabica se va hacia +x por los lados

        zs = [z0, z0 + (zf - z0) * 0.3, z0 + (zf - z0) * 0.55, z0 + (zf - z0) * 0.8, zf]
        ctrl = [(x_canto + a, y_canto + r0 * 0.85, zs[0]), (x_canto + 0.01 + (zs[1] ** 2) / (2 * GRADA_R_TABICA), y_canto + r0 * 0.9, zs[1]),
                (x_cara(zs[2]), y_canto - 0.06, zs[2]), (x_cara(zs[3]), (y_canto + y_suelo) / 2 - 0.02, zs[3]),
                (x_cara(zf) - 0.03, y_suelo + r0 * 0.8, zf)]
        fin = Vector((x_cara(zf) - 0.03 - fuera, y_suelo - 0.03, zf * 1.15))
        if not horq:
            ctrl.append(tuple(fin))
        raiz(p, ctrl, [r0 * 1.2, r0, r0 * 0.92, r0 * 0.85, r0 * 0.75] + ([0.015] if not horq else []), CB, paso=0.08, seg=4, aplasta=1.0,
             estria=0.0, semilla=semilla + k, pasos=3)
        if horq:
            q = Vector(ctrl[-1])
            for sg in (-1.0, 1.0):
                f = q + Vector((-fuera * 0.8, 0.0, sg * fuera * 0.55))
                f.y = y_suelo - 0.03
                raiz(p, [tuple(q), tuple((q + f) / 2 + Vector((0.0, r0 * 0.3, 0.0))), tuple(f)], [r0 * 0.7, r0 * 0.55, 0.014], CB, paso=0.07,
                     seg=4, aplasta=1.0, estria=0.0, semilla=semilla + 20 + k)


def raiz_grada_a():
    p = piece("Raiz_Grada_A")
    H, T = GRADA_HUELLA, GRADA_TABICA
    r = 0.085
    ctrl = [(H + 0.62, 2 * T - 0.04, 0.03), (H + 0.50, _sobre(2 * T, 0.07) + 0.01, 0.02), (H + 0.32, _sobre(2 * T, r), 0.0),
            (H + 0.12, _sobre(2 * T, r * 1.04), -0.02), (H + 0.01, 2 * T + 0.06, -0.02), (H - 0.065, 2 * T - 0.02, -0.02),
            (H - 0.075, T + 0.11, -0.015), (H - 0.15, _sobre(T, r), -0.01), (0.30, _sobre(T, r), 0.0), (0.12, _sobre(T, r * 0.98), 0.01),
            (0.01, T + 0.055, 0.01), (-0.065, T - 0.03, 0.01), (-0.075, 0.08, 0.015), (-0.16, _sobre(0.0, r * 0.9), 0.02),
            (-0.30, -0.03, 0.03)]
    rad = [0.03, 0.065, r, r * 1.04, r * 1.05, r * 1.04, r, r, r, r * 0.98, r * 0.97, r * 0.95, r * 0.92, r * 0.85, 0.04]
    pts, rs = raiz(p, ctrl, rad, CB, paso=0.07, seg=6, aplasta=GRADA_APLASTA, hacia=(0.0, 1.0, 0.0), estria=0.08, semilla=5701, pasos=3)
    # 5. Dedos en los dos cantos: abanico desigual, alguno en horquilla.
    _garras(p, 0.0, T, 0.0, ((-0.3, 0.2, True, 0.03), (-0.12, 0.12, False, 0.026), (0.16, 0.24, False, 0.028), (0.32, 0.15, True, 0.024)), 5710)
    _garras(p, H, 2 * T, T, ((-0.24, 0.1, False, 0.026), (0.2, 0.14, True, 0.026)), 5720)
    # El pie se abre en el suelo en dos raicillas.
    for k, d in enumerate(((-0.5, 1.0), (-0.6, -0.9))):
        raicilla(p, tuple(pts[-3]), d, 0.3 + 0.08 * k, 0.034, 5731 + k, horquilla=(k == 0), seg=4, paso=0.09)
    motas_en(p, pts, rs, 2, 5740, minimo=0.05, r=0.018)
    encaje(f"Raiz_Grada_A: origen al pie de la tabica de abajo, sobre el suelo de abajo; +x hacia el centro de la grada. Apoya: suelo de abajo de "
           f"x −0,50 a 0; canto de abajo en (0, {T:.2f}); huella en y = {T:.2f} de 0 a {H:.2f}; canto de en medio en ({H:.2f}, {2 * T:.2f}); "
           f"huella de arriba en y = {2 * T:.2f}; la punta se mete en ella en x = {H + 0.62:.2f}. Vale con huellas de 0,48 a 0,60: en los "
           f"costados de las gradas (rumbos 75–105° y 255–285° desde el centro de su grada), al pie de la grada 1 o de la 2; giro = rumbo + 90°")
    return p


def raiz_grada_b():
    p = piece("Raiz_Grada_B")
    T = GRADA_TABICA
    r = 0.075
    ctrl = [(0.44, T - 0.035, 0.03), (0.34, _sobre(T, 0.065) + 0.005, 0.02), (0.20, _sobre(T, r), 0.0), (0.06, _sobre(T, r), -0.01),
            (0.0, T + 0.05, -0.01), (-0.06, T - 0.03, 0.0), (-0.07, 0.08, 0.0), (-0.15, _sobre(0.0, r * 0.9), 0.02), (-0.28, -0.03, 0.04)]
    rad = [0.028, 0.06, r, r, r, r * 0.97, r * 0.94, r * 0.85, 0.035]
    pts, rs = raiz(p, ctrl, rad, CB, paso=0.07, seg=6, aplasta=GRADA_APLASTA, hacia=(0.0, 1.0, 0.0), estria=0.08, semilla=5801, pasos=3)
    # 4, 5. Abanico ancho de dedos por el canto y la tabica, desiguales.
    _garras(p, 0.0, T, 0.0, ((-0.33, 0.22, True, 0.026), (-0.2, 0.3, False, 0.03), (-0.06, 0.16, False, 0.024), (0.1, 0.26, True, 0.03),
                             (0.24, 0.14, False, 0.024), (0.36, 0.2, False, 0.022)), 5810)
    raicilla(p, tuple(pts[-3]), (-0.7, 0.8), 0.3, 0.03, 5830, horquilla=True, seg=4, paso=0.09)
    motas_en(p, pts, rs, 1, 5840, minimo=0.05, r=0.018)
    encaje(f"Raiz_Grada_B: origen al pie de la tabica, sobre el suelo de abajo; +x hacia el centro de la grada. Apoya: suelo de x −0,45 a 0; canto "
           f"en (0, {T:.2f}); huella en y = {T:.2f} de 0 a 0,44, donde la punta se mete en la junta. Vale con cualquier huella de 0,45 o más "
           f"(rumbos 72–150° y 210–288°; las rampas van de 150° a 210°); giro = rumbo + 90°")
    return p


# ================================================================ Conductos (raíz morada)
#
# Rasgos (det-conducto-oeste, det-conducto-este): 1) haz de tres raíces moradas de 0,13–0,17 que se enroscan; 2) A recto,
# B con curva de 20° a la izquierda, C a la derecha; 3) barniz (ConductoMorado); 4) veta violeta emisiva (ConductoLuz)
# a lo largo de la cara de arriba de dos de las raíces; 5) testas con la misma sección: el haz da una vuelta entera por
# tramo, así los tres extremos de cada pieza están siempre en el mismo sitio, con el mismo radio; 6) medio apoyado en el
# suelo (la raíz que pasa por debajo toca el suelo); 7) nudos y abultamientos que nunca llegan a las testas; 8) cada
# tramo es un objeto (C13.01).

HAZ_Y = 0.15                       # altura del eje del haz en las testas
HAZ_A, HAZ_B = 0.17, 0.068         # semiejes de la órbita de las raíces (a lo ancho, en alto): haz de 0,53 × 0,32
HAZ_R = (0.095, 0.085, 0.075)      # radios de las tres raíces en las testas (Ø 0,19 / 0,17 / 0,15)
HAZ_F = (90.0, 210.0, 330.0)       # desfase de cada raíz en las testas (90° = arriba)
HAZ_VUELTA = 1.50                  # una vuelta por tramo
TRAMO_L = 1.50
TRAMO_GIRO = 20.0
CONDUCTO_SOLAPE = 0.03


def _eje_tramo(giro, L=TRAMO_L, n=14, solape=CONDUCTO_SOLAPE):
    """Muestras (punto, tangente, s) del eje de un tramo de largo L que gira `giro` grados (+ izquierda), con la cuerda en
    el eje x centrada en el origen, prolongado `solape` por cada testa."""
    out = []
    if abs(giro) < 1e-6:
        for i in range(-1, n + 2):
            s = L * i / n if 0 <= i <= n else (-solape if i < 0 else L + solape)
            out.append((Vector((-L / 2 + s, HAZ_Y, 0.0)), Vector((1.0, 0.0, 0.0)), s))
        return out, L
    g = math.radians(abs(giro))
    sg = 1.0 if giro > 0 else -1.0
    Rr = L / g
    medio = g / 2
    zc = Rr * math.cos(medio)
    for i in range(-1, n + 2):
        s = L * i / n if 0 <= i <= n else (-solape if i < 0 else L + solape)
        f = -medio + g * s / L
        if 0 <= i <= n:
            q = Vector((Rr * math.sin(f), HAZ_Y, sg * (zc - Rr * math.cos(f))))
            t = Vector((math.cos(f), 0.0, sg * math.sin(f)))
        else:
            f0 = -medio if i < 0 else medio
            q0 = Vector((Rr * math.sin(f0), HAZ_Y, sg * (zc - Rr * math.cos(f0))))
            t = Vector((math.cos(f0), 0.0, sg * math.sin(f0)))
            q = q0 + t * (s if i < 0 else s - L)
        out.append((q, t, s))
    return out, 2 * Rr * math.sin(medio)


def _hebra(muestra, k, s_testa, orbita=None, radio=None):
    """Punto de la raíz k del haz en la muestra (punto del eje, tangente, s). `s_testa`: el s de una testa (ahí el desfase
    es HAZ_F[k]). `orbita(s)` → (a, b) y `radio(s)` → factor, para abultar."""
    q, t, s = muestra
    lat = Vector((-t.z, 0.0, t.x)).normalized()
    u = (s - s_testa) / HAZ_VUELTA
    phi = math.radians(HAZ_F[k]) + 2.0 * math.pi * u - 0.85 * math.sin(2.0 * math.pi * u)
    a, b = orbita(s) if orbita else (HAZ_A, HAZ_B)
    return q + lat * (a * math.cos(phi)) + ARR * (b * math.sin(phi)), phi


def _veta(p, hebra_pts, hebra_rs, centro_pts, desde, hasta, semilla):
    """Veta emisiva por la cara de fuera y de arriba de una raíz, de la muestra `desde` a la `hasta`."""
    pts, rs = [], []
    n = hasta - desde
    for j, i in enumerate(range(desde, hasta + 1)):
        fuera = hebra_pts[i] - centro_pts[i]
        fuera = fuera.normalized() if fuera.length > 1e-6 else ARR
        d = (fuera * 0.45 + ARR * 0.75).normalized()
        t = (hebra_pts[min(i + 1, len(hebra_pts) - 1)] - hebra_pts[max(i - 1, 0)]).normalized()
        d = (d - t * d.dot(t)).normalized()
        pts.append(hebra_pts[i] + d * (hebra_rs[i] * 0.88))
        f = min(j, n - j) / max(n * 0.2, 1)
        rs.append(0.027 * min(1.0, 0.4 + 0.6 * f))
    tubo_raiz(p, pts, rs, VETA, seg=4, estria=0.0, semilla=semilla)


def conducto_tramo(nombre, giro, semilla, vetas, nudos, abulta=None, enreda=None, suelta=None):
    p = piece(nombre)
    muestras, cuerda = _eje_tramo(giro)
    L = TRAMO_L

    def orbita(s):
        if abulta is None:
            return HAZ_A, HAZ_B
        c, w, k = abulta
        f = max(0.0, 1.0 - abs(s - c) / w)
        f = f * f * (3 - 2 * f)
        return HAZ_A * (1.0 + 0.22 * k * f), HAZ_B * (1.0 + 0.6 * k * f)

    centros = [m[0] for m in muestras]
    for k in range(3):
        pts, rs = [], []
        for m in muestras:
            q, _phi = _hebra(m, k, 0.0, orbita)
            s = m[2]
            w = math.sin(math.pi * max(0.0, min(1.0, s / L))) ** 2
            bulto = sum(a * math.exp(-((s - c) / 0.12) ** 2) for (kk, c, a) in nudos if kk == k)
            pts.append(q)
            fuera = 0.88 if (s < -1e-6 or s > L + 1e-6) else 1.0
            rs.append(HAZ_R[k] * fuera * (1.0 + w * (bulto + 0.06 * math.sin(s * 5.0 + k * 2.0))))
        tubo_raiz(p, pts, rs, MORADO, seg=6, estria=0.0, semilla=semilla + k)
        for (kk, d0, d1) in vetas:
            if kk == k:
                _veta(p, pts, rs, centros, d0, d1, semilla + 10 + k)
    if suelta:
        # Una raíz fina que se separa del haz por un costado y vuelve a meterse en él (el haz pintado no es una cuerda).
        s0, s1, lado = suelta
        pts, rs = [], []
        for j in range(11):
            f = j / 10
            s = s0 + (s1 - s0) * f
            q, t, _s = min(muestras, key=lambda m: abs(m[2] - s))
            lat = Vector((-t.z, 0.0, t.x)).normalized()
            sale = math.sin(math.pi * f)
            pts.append(q + t * (s - _s) + lat * (lado * (0.12 + 0.2 * sale)) + ARR * (0.06 - 0.1 * sale))
            rs.append(0.04 * (0.6 + 0.4 * sale))
        tubo_raiz(p, pts, rs, MORADO, seg=5, semilla=semilla + 40)
    if enreda:
        # Una raicilla morada fina que da dos vueltas apretadas alrededor del haz (un nudo) y mete las puntas dentro.
        s0, s1 = enreda
        pts, rs = [], []
        n = 18
        for j in range(n + 1):
            s = s0 + (s1 - s0) * j / n
            q, t, _s = min(muestras, key=lambda m: abs(m[2] - s))
            lat = Vector((-t.z, 0.0, t.x)).normalized()
            phi = 2.0 * math.pi * 2.0 * j / n
            rr = 0.17 if 0 < j < n else 0.08
            pts.append(q + t * (s - _s) + lat * (rr * 1.15 * math.cos(phi)) + ARR * (rr * 0.75 * math.sin(phi)))
            rs.append(0.032 if 0 < j < n else 0.02)
        tubo_raiz(p, pts, rs, MORADO, seg=5, semilla=semilla + 30)
    return p, cuerda


def conducto_tramo_a():
    p, c = conducto_tramo("Conducto_Tramo_A", 0.0, 6101, vetas=((0, 2, 11), (1, 6, 15)), nudos=((1, 0.5, 0.22), (2, 1.05, 0.18)),
                          suelta=(0.25, 1.15, 1.0))
    encaje(f"Conducto_Tramo_A: recto, largo útil {c:.2f}; testas en (∓{c / 2:.2f}, {HAZ_Y:.2f}, 0), tangente +x; haz de 0,53 × 0,32 "
           f"(raíces de Ø {2 * HAZ_R[0]:.2f}/{2 * HAZ_R[1]:.2f}/{2 * HAZ_R[2]:.2f} a {HAZ_F[0]:.0f}°/{HAZ_F[1]:.0f}°/{HAZ_F[2]:.0f}° en las dos testas); "
           f"cada testa pasa {CONDUCTO_SOLAPE:.2f}; +x local = del árbol hacia el nicho")
    return p


def conducto_tramo_b():
    p, c = conducto_tramo("Conducto_Tramo_B", TRAMO_GIRO, 6201, vetas=((0, 3, 14),), nudos=((2, 0.75, 0.2),), enreda=(0.48, 0.92))
    encaje(f"Conducto_Tramo_B: curva de {TRAMO_GIRO:.0f}° a la izquierda, largo útil {TRAMO_L:.2f}, cuerda {c:.3f} sobre el eje x centrada en el "
           f"origen; testas en (∓{c / 2:.3f}, {HAZ_Y:.2f}, 0) con tangentes {-TRAMO_GIRO / 2:+.0f}° y {TRAMO_GIRO / 2:+.0f}° respecto a la "
           f"cuerda (giro de la pieza = rumbo de la cuerda); misma sección que A")
    return p


def conducto_tramo_c():
    p, c = conducto_tramo("Conducto_Tramo_C", -TRAMO_GIRO, 6301, vetas=((2, 1, 8), (0, 8, 15)), nudos=((0, 0.45, 0.15), (1, 0.95, 0.2)),
                          abulta=(0.75, 0.4, 1.0), suelta=(0.15, 0.85, -1.0))
    encaje(f"Conducto_Tramo_C: curva de {TRAMO_GIRO:.0f}° a la derecha, largo útil {TRAMO_L:.2f}, cuerda {c:.3f} centrada en el origen; testas "
           f"en (∓{c / 2:.3f}, {HAZ_Y:.2f}, 0) con tangentes {TRAMO_GIRO / 2:+.0f}° y {-TRAMO_GIRO / 2:+.0f}°; misma sección que A")
    return p


NAC_SALIDA = 0.70     # testa del nacimiento en x = +0,70


def conducto_nacimiento():
    p = piece("Conducto_Nacimiento")
    # Raíz clara del árbol (de ella salen las moradas): joroba tendida a lo largo de z, medio enterrada. Va en la pieza para
    # que las raicillas moradas tengan qué abrazar en cualquier sitio.
    joroba, _jr = raiz(p, [(-0.42, -0.14, -0.68), (-0.35, 0.07, -0.36), (-0.31, 0.13, 0.0), (-0.35, 0.06, 0.36), (-0.43, -0.14, 0.68)],
                       [0.15, 0.18, 0.19, 0.18, 0.15], CB, paso=0.15, seg=7, aplasta=1.0, estria=0.09, semilla=6401)
    motas_en(p, joroba, _jr, 3, 6402)
    # 1, 3. Eje del haz: nace detrás de la joroba (lado del árbol), sube abultado, pasa por encima y baja al suelo.
    ctrl = [(-0.76, -0.10, 0.02), (-0.62, 0.24, 0.02), (-0.44, 0.43, 0.0), (-0.22, 0.42, 0.0), (0.0, 0.27, 0.0), (0.22, 0.16, 0.0),
            (0.45, HAZ_Y, 0.0), (NAC_SALIDA, HAZ_Y, 0.0), (NAC_SALIDA + CONDUCTO_SOLAPE, HAZ_Y, 0.0)]
    eje = denso(ctrl, 0.12)
    S = [0.0]
    for a, b in zip(eje, eje[1:]):
        S.append(S[-1] + (b - a).length)
    s_testa = S[min(range(len(eje)), key=lambda i: abs(eje[i].x - NAC_SALIDA))]
    muestras = []
    for i, q in enumerate(eje):
        t = (eje[min(i + 1, len(eje) - 1)] - eje[max(i - 1, 0)]).normalized()
        muestras.append((q, Vector((t.x, 0.0, t.z)).normalized() if abs(t.y) < 0.98 else Vector((1.0, 0.0, 0.0)), S[i]))

    def orbita(s):
        f = max(0.0, 1.0 - abs(s - 0.45) / 0.42)
        return HAZ_A * (1.0 + 0.3 * f), HAZ_B * (1.0 + 0.9 * f)

    centros = [m[0] for m in muestras]
    for k in range(3):
        pts, rs = [], []
        for m in muestras:
            q, _phi = _hebra(m, k, s_testa, orbita)
            s = m[2]
            pts.append(q)
            rs.append(HAZ_R[k] * (0.6 + 0.4 * min(1.0, s / 0.3)) * (1.0 + 0.15 * max(0.0, 1.0 - abs(s - 0.5) / 0.3)) * (0.88 if s > s_testa + 1e-3 else 1.0))
        tubo_raiz(p, pts, rs, MORADO, seg=6, semilla=6410 + k)
        if k == 0:
            _veta(p, pts, rs, centros, 3, len(pts) - 2, 6420)
    # 3. Abultamiento donde nacen: un nudo morado alargado de Ø 0,5 entre las tres.
    bulbo = [m[0] for m in muestras if 0.1 < m[2] < 0.85]
    nb = max(len(bulbo) - 1, 1)
    tubo_raiz(p, bulbo, [0.05 + 0.13 * math.sin(math.pi * (j / nb) ** 0.8) for j in range(len(bulbo))], MORADO, seg=6, semilla=6430)
    # 2. Raicillas moradas tendidas sobre el lomo de la raíz clara, a un lado y a otro, que se hunden donde ella se hunde;
    # y dos que vuelven hacia el árbol.
    for k, (z0, z1) in enumerate(((-0.08, -0.62), (0.06, 0.6), (0.1, 0.32))):
        x = -0.36 + 0.06 * (k % 2)
        y = 0.33 if abs(z1) < 0.4 else 0.31
        raiz(p, [(-0.45, 0.4, z0 * 0.5), (x, y, z0), (x - 0.02, 0.3, (z0 + z1) / 2), (x - 0.05 - 0.02 * k, 0.12 if abs(z1) > 0.4 else 0.2, z1),
                 (x - 0.08, -0.06, z1 * 1.12)], [0.042, 0.036, 0.032, 0.026, 0.015], MORADO, paso=0.09, seg=4, aplasta=1.0, estria=0.0,
             semilla=6440 + k)
    for k, z in enumerate((-0.28, 0.3)):
        raiz(p, [(-0.55, 0.32, z * 0.3), (-0.64, 0.2, z), (-0.7, 0.04, z * 1.2), (-0.76, -0.05, z * 1.3)], [0.04, 0.034, 0.028, 0.015], MORADO,
             paso=0.09, seg=4, aplasta=1.0, estria=0.0, semilla=6450 + k)
    encaje(f"Conducto_Nacimiento: origen en el primer punto de la polilínea del conducto (§4.6), a ras del suelo de la arena, +x hacia el nicho; "
           f"testa de empalme en (+{NAC_SALIDA:.2f}, {HAZ_Y:.2f}, 0), tangente +x, con la sección de los tramos; nace detrás de su raíz clara "
           f"(x −0,76 a −0,30): se puede meter 0,3 m entre las raíces del árbol. Lleva su raíz clara: si al romperse esta debe quedar, es la "
           f"submalla CortezaBlanca")
    return p


BOCA_ENTRADA = 0.65   # la testa de la boca, 0,65 por delante del muro
BOCA_HUECO_Y = 0.21   # centro del hueco sobre el suelo de la arena (A y B 0,22; C 0,20)


def conducto_boca():
    p = piece("Conducto_Boca")
    # 1. El haz llega con la sección de los tramos y sube al centro del hueco; las raíces se meten en él (x > 0).
    ctrl = [(-BOCA_ENTRADA - CONDUCTO_SOLAPE, HAZ_Y, 0.0), (-BOCA_ENTRADA, HAZ_Y, 0.0), (-0.42, HAZ_Y + 0.005, 0.0), (-0.22, 0.18, 0.0),
            (-0.06, BOCA_HUECO_Y, 0.0), (0.10, BOCA_HUECO_Y, 0.0)]
    eje = denso(ctrl, 0.09)
    S = [0.0]
    for a, b in zip(eje, eje[1:]):
        S.append(S[-1] + (b - a).length)
    s_testa = S[min(range(len(eje)), key=lambda i: abs(eje[i].x + BOCA_ENTRADA))]
    muestras = []
    for i, q in enumerate(eje):
        t = (eje[min(i + 1, len(eje) - 1)] - eje[max(i - 1, 0)])
        muestras.append((q, Vector((t.x, 0.0, t.z)).normalized(), S[i]))

    def orbita(s):
        f = max(0.0, min(1.0, (s - (s_testa + 0.35)) / 0.3))
        return HAZ_A * (1.0 + 0.15 * f), HAZ_B * (1.0 + 0.35 * f)

    centros = [m[0] for m in muestras]
    for k in range(3):
        pts, rs = [], []
        for m in muestras:
            q, _phi = _hebra(m, k, s_testa, orbita)
            pts.append(q)
            rs.append(HAZ_R[k] * (1.0 - 0.25 * max(0.0, min(1.0, (m[0].x + 0.1) / 0.2))) * (0.88 if m[2] < s_testa - 1e-3 else 1.0))
        tubo_raiz(p, pts, rs, MORADO, seg=6, semilla=6510 + k)
        if k == 0:
            _veta(p, pts, rs, centros, 1, len(pts) - 1, 6520)
    # 2, 7, 8. Dedos de Ø 0,06–0,10 que se abren por la cara del muro alrededor del hueco y se clavan en la piedra.
    dedos = [
        [(-0.24, 0.26, -0.07), (-0.12, 0.40, -0.14), (-0.045, 0.52, -0.19), (-0.035, 0.60, -0.21), (0.06, 0.64, -0.21)],
        [(-0.24, 0.25, 0.07), (-0.12, 0.38, 0.15), (-0.045, 0.47, 0.21), (0.05, 0.52, 0.23)],
        [(-0.28, 0.13, 0.1), (-0.14, 0.10, 0.25), (-0.04, 0.12, 0.31), (0.06, 0.14, 0.33)],
        [(-0.30, 0.10, -0.1), (-0.15, 0.06, -0.27), (-0.045, 0.07, -0.32), (0.06, 0.08, -0.34)],
    ]
    puntas = []
    for k, d in enumerate(dedos):
        rr = [0.05, 0.045, 0.04, 0.035, 0.022][:len(d) - 1] + [0.02]
        raiz(p, d, rr, MORADO, paso=0.09, seg=5, aplasta=1.0, estria=0.0, semilla=6530 + k, pasos=4)
        puntas.append(Vector(d[-2]))
    # 3. Grietas en la piedra: trazos oscuros quebrados que salen de donde se clava cada dedo (y del borde del hueco),
    # apenas salientes de la cara del muro (x = 0).
    rng = random.Random(6540)
    salidas = [(q.y, q.z) for q in puntas] + [(0.40, -0.12), (0.40, 0.16)]
    for k, (y0, z0) in enumerate(salidas):
        for j in range(1):
            a = rng.uniform(0.0, 6.28)
            pts = [(-0.006, y0, z0)]
            y, z = y0, z0
            for _n in range(rng.randint(3, 4)):
                a += rng.uniform(-0.9, 0.9)
                paso = rng.uniform(0.05, 0.08)
                y, z = max(0.03, y + paso * math.sin(a)), z + paso * math.cos(a)
                pts.append((-0.006, y, z))
            raiz(p, pts, [0.018] * (len(pts) - 1) + [0.008], PO, paso=0.05, seg=4, aplasta=0.45, hacia=(1.0, 0.0, 0.0), estria=0.0,
                 semilla=6550 + k * 3 + j, pasos=2)
    encaje(f"Conducto_Boca: origen al pie del muro del nicho bajo el centro del hueco, a ras del suelo de la arena; +x hacia dentro del muro. "
           f"Testa de empalme en ({-BOCA_ENTRADA:.2f}, {HAZ_Y:.2f}, 0), tangente +x; el haz entra en el hueco (centro a {BOCA_HUECO_Y:.2f}, 0,54 × "
           f"0,35) y los dedos se clavan hasta x +0,06. Sitio: la boca del nicho (§4.5) a y = 0 de la arena; giro = giro del nicho + 180° en A "
           f"(153°), + 0° en B (27°) y + 90° en C (90°)")
    return p


# ================================================================ Piezas

arco_raices()
raiz_tendida_a()
raiz_tendida_b()
raiz_tendida_c()
raiz_junta_a()
raiz_junta_b()
raiz_junta_c()
raiz_grada_a()
raiz_grada_b()
conducto_tramo_a()
conducto_tramo_b()
conducto_tramo_c()
conducto_nacimiento()
conducto_boca()
encaje("Conducto NO tal como se comparó en su sitio (pieza_en_pintura con cmp_Conducto_Nacimiento): Conducto_Nacimiento en (−1,39, 0, +5,02) giro 148° (0,6 m más hacia el árbol que el primer punto del §4.6, para que tres tramos lleguen justos), Conducto_Tramo_A en (−2,62, +4,25) giro 148°, Conducto_Tramo_C en (−3,95, +3,57) giro 158°, Conducto_Tramo_B en (−5,33, +3,01) giro 158°, Conducto_Boca en (−6,58, +2,45) giro 153°: la cadena acaba a 3 cm de la boca y 5° de su eje. Para colocarlas: entrada E y rumbo h (grados desde +x hacia +z); la pieza va con su cuerda al rumbo h + g/2 (g = 0, +20 o −20), origen en E + cuerda/2 y giro −(h + g/2); sale en E + cuerda con rumbo h + g")


# ================================================================ Montajes
#
# (pieza, (x, y, z), giro) en coordenadas de Unity, alrededor del origen, para las vistas previas.


def _dir_h(h):
    return math.cos(math.radians(h)), math.sin(math.radians(h))


def cadena(origen, rumbo, tramos, boca=True):
    """Nacimiento en `origen` (x, z) mirando al rumbo (grados desde +x hacia +z), luego los tramos (claves A, B, C) y la
    boca. Devuelve los miembros del montaje y el sitio y giro de la boca."""
    out = [("Conducto_Nacimiento", (origen[0], 0.0, origen[1]), -rumbo)]
    dx, dz = _dir_h(rumbo)
    e = (origen[0] + dx * NAC_SALIDA, origen[1] + dz * NAC_SALIDA)
    h = rumbo
    giros = {"A": 0.0, "B": TRAMO_GIRO, "C": -TRAMO_GIRO}
    for t in tramos:
        g = giros[t]
        c = TRAMO_L if g == 0 else 2 * (TRAMO_L / math.radians(abs(g))) * math.sin(math.radians(abs(g)) / 2)
        hc = h + g / 2
        dx, dz = _dir_h(hc)
        out.append((f"Conducto_Tramo_{t}", (e[0] + dx * c / 2, 0.0, e[1] + dz * c / 2), -hc))
        e = (e[0] + dx * c, e[1] + dz * c)
        h = h + g
    dx, dz = _dir_h(h)
    sitio_boca = (e[0] + dx * BOCA_ENTRADA, e[1] + dz * BOCA_ENTRADA)
    if boca:
        out.append(("Conducto_Boca", (sitio_boca[0], 0.0, sitio_boca[1]), -h))
    return out, sitio_boca, -h


def _nicho_en_boca(sitio, giro_boca):
    """Nicho_Soporte_A puesto de modo que su boca caiga en la de la pieza Conducto_Boca (giro del nicho = el de la boca − 180°)."""
    gn = giro_boca - 180.0
    c, s = math.cos(math.radians(gn)), math.sin(math.radians(gn))
    bx, bz = 1.10, -0.68
    return ("Nicho_Soporte_A", (sitio[0] - (bx * c + bz * s), 0.0, sitio[1] - (-bx * s + bz * c)), gn)


_cad, _sb, _gb = cadena((0.0, 0.0), 0.0, ["A", "B", "A", "C"])
GRADAS_SELLO = {1: (0.00, 0.60, 3.30, 0.20, 0.0), 2: (0.05, 1.00, 2.75, 0.40, 7.0), 3: (0.10, 1.40, 2.20, 0.60, -6.0)}


def _montaje_gradas():
    out = []
    for k, (cx, cz, R, top, sem) in GRADAS_SELLO.items():
        for g in (225.0, 270.0, 315.0):
            out.append((f"Sello_Grada_{k}", (cx, top - 0.40, cz), g + sem))
    # A al pie de la grada 1 por el este (rumbo 90°: giro 180°); B al pie de la grada 2 en el rumbo 120°.
    for nombre, k, rumbo in (("Raiz_Grada_A", 1, 90.0), ("Raiz_Grada_B", 2, 120.0), ("Raiz_Grada_B", 1, 125.0)):
        cx, cz, R, top, _s = GRADAS_SELLO[k]
        a = math.radians(rumbo)
        out.append((nombre, (cx + R * math.sin(a), top - GRADA_TABICA, cz + R * math.cos(a)), rumbo + 90.0))
    return out


MONTAJES = {
    "Arco_Raices": [("Arco_Raices", (0, 0, 0), 0.0)] + [(n, (x, y, z), 0.0) for (x, z) in ARCO_POSTES
                                                          for (n, y) in (("Poste_Farol_Arco", 0.0), ("Farol_Grande", 1.10), ("Farol_Grande_Vidrio", 1.10))],
    "Arco_Solo": [("Arco_Raices", (0, 0, 0), 0.0)],
    "Raiz_Tendida_A": [("Raiz_Tendida_A", (0, 0, 0), 0.0)],
    "Raiz_Tendida_B": [("Raiz_Tendida_B", (0, 0, 0), 0.0)],
    "Raiz_Tendida_C": [("Raiz_Tendida_C", (0, 0, 0), 0.0)],
    "Raiz_Junta_A": [("Raiz_Junta_A", (0, 0, 0), 0.0)],
    "Raiz_Junta_B": [("Raiz_Junta_B", (0, 0, 0), 0.0)],
    "Raiz_Junta_C": [("Raiz_Junta_C", (0, 0, 0), 0.0)],
    "Junta": [("Raiz_Junta_C", (0.0, 0, 0.0), 0.0), ("Raiz_Junta_A", (1.6, 0, 0.0), 0.0),
              ("Raiz_Junta_B", (2.6 + 0.893 * math.cos(math.radians(12.5)), 0, 0.893 * math.sin(math.radians(12.5))), -12.5)],
    "Raiz_Grada_A": [("Raiz_Grada_A", (0, 0, 0), 0.0)],
    "Raiz_Grada_B": [("Raiz_Grada_B", (0, 0, 0), 0.0)],
    "Gradas": _montaje_gradas(),
    "Conducto_Tramo_A": [("Conducto_Tramo_A", (0, 0, 0), 0.0)],
    "Conducto_Tramo_B": [("Conducto_Tramo_B", (0, 0, 0), 0.0)],
    "Conducto_Tramo_C": [("Conducto_Tramo_C", (0, 0, 0), 0.0)],
    "Conducto_Nacimiento": [("Conducto_Nacimiento", (0, 0, 0), 0.0)],
    "Conducto_Boca": [("Conducto_Boca", (0, 0, 0), 0.0)],
    "Boca_Nicho": [("Conducto_Boca", (0, 0, 0), 0.0), ("Conducto_Tramo_A", (-BOCA_ENTRADA - 0.75, 0, 0), 0.0), _nicho_en_boca((0.0, 0.0), 0.0)],
    "Conducto": _cad + [_nicho_en_boca(_sb, _gb)],
}

# termina_corazon solo exporta (los argumentos de vistas son de este kit).
args_vistas = list(argv[2:])
del argv[2:]
termina_corazon(collection_name="CorazonRaices", view="sur", fondo=FONDO_ARENA)

import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
VECINAS = {"Corazon_Anillo.fbx": ("Poste_Farol_Arco", "Farol_Grande", "Farol_Grande_Vidrio"),
           "Corazon_Sello.fbx": ("Nicho_Soporte_A", "Sello_Grada_1", "Sello_Grada_2", "Sello_Grada_3")}


def _importa_vecinas():
    """Piezas de los kits «anillo» y «sello» (solo lectura) para ver las de este kit montadas en su sitio."""
    out = {}
    for archivo, nombres in VECINAS.items():
        ruta = os.path.join(RAIZ_REPO, "Art/CorazonBlanco/region/fbx", archivo)
        if not os.path.exists(ruta):
            continue
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=ruta)
        for o in [o for o in bpy.data.objects if o not in antes]:
            if o.type == "MESH" and o.name in nombres:
                out[o.name] = o
                for i, m in enumerate(o.data.materials):
                    base = m.name.split(".")[0] if m else ""
                    if base in MATERIALS and base in bpy.data.materials:
                        o.data.materials[i] = bpy.data.materials[base]
            o.hide_render = True
            o.hide_viewport = True
    return out


def _coloca(miembros, fuentes):
    dups = []
    for (nombre, pos, giro) in miembros:
        o = fuentes.get(nombre)
        if o is None:
            continue
        d = bpy.data.objects.new(nombre + "_m", o.data)
        bpy.context.scene.collection.objects.link(d)
        _t, rot, esc = o.matrix_world.decompose()
        d.matrix_world = Matrix.Translation(U(*pos)) @ Matrix.Rotation(-math.radians(giro), 4, "Z") @ rot.to_matrix().to_4x4() @ Matrix.Diagonal(esc.to_4d())
        dups.append(d)
    return dups


VIEWS.update({"oeste": (90, 25), "dorso": (160, 30), "frente": (0, 6), "ras": (25, 18), "levante": (-90, 28), "sureste": (-55, 24)})


def _render(dups, vista, ruta, fondo, resolucion=(1600, 1100)):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.view_settings.view_transform = "Standard"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_object_outline = True
    sh.show_cavity = True
    sh.cavity_type = "WORLD"
    sh.show_shadows = True
    sh.shadow_intensity = 0.35
    scene.render.resolution_x, scene.render.resolution_y = resolucion
    cam = bpy.data.objects.get("Vista")
    if cam is None:
        cam = bpy.data.objects.new("Vista", bpy.data.cameras.new("Vista"))
        cam.data.type = "ORTHO"
        scene.collection.objects.link(cam)
    scene.camera = cam
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Fondo")
    scene.world.color = fondo
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = o not in dups
    az, el = (math.radians(v) for v in VIEWS[vista])
    cam.rotation_euler = (math.radians(90) - el, 0, math.radians(180) - az)
    bpy.context.view_layer.update()
    g = cam.matrix_world.to_3x3()
    der, arr, atr = g @ Vector((1, 0, 0)), g @ Vector((0, 1, 0)), g @ Vector((0, 0, 1))
    esq = [o.matrix_world @ Vector(c) for o in dups for c in o.bound_box]
    centro = sum(esq, Vector()) / max(len(esq), 1)
    us = [(c - centro).dot(der) for c in esq]
    vs = [(c - centro).dot(arr) for c in esq]
    cam.location = centro + der * ((min(us) + max(us)) / 2) + arr * ((min(vs) + max(vs)) / 2) + atr * 150
    cam.data.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * resolucion[0] / resolucion[1], 0.3) * 1.08
    cam.data.clip_end = 500
    scene.render.filepath = ruta
    bpy.ops.render.render(write_still=True)
    _encender_emisivos(dups, ruta)


fuentes = {o.name: o for o in bpy.data.collections["CorazonRaices"].objects}
if args_vistas and args_vistas[0] not in ("", "-"):
    fuentes.update(_importa_vecinas())
    patron = args_vistas[0]
    pedidos = [n for n in (args_vistas[1].split(",") if len(args_vistas) > 1 and args_vistas[1] not in ("", "-") else MONTAJES) if n]
    vistas = (args_vistas[2] if len(args_vistas) > 2 else "sur").split(",")
    for n in pedidos:
        dups = _coloca(MONTAJES[n], fuentes)
        for v in vistas:
            ruta = patron.replace("{pieza}", n).replace("{vista}", v)
            _render(dups, v, ruta, FONDO_ARENA if not n.startswith("Arco") else FONDO_BOSQUE)
            print(f"[vista] {ruta}")
        for d in dups:
            bpy.data.objects.remove(d, do_unlink=True)
