"""Kit «sello» del Corazón Blanco (El bosque de los olvidados) → Corazon_Sello.fbx.

Catálogo: §8.2 de Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md (posiciones en §4.3–§4.5, decisión 2 del §13).
Referencia: la pintura Art/Regions/conceptos-v1/07-corazon-blanco-v2.png y sus recortes de
Art/CorazonBlanco/region/referencia/ (det-sello, det-sello-disco, det-med-sello, det-zona-segura, det-med-zona-*,
det-nicho-oeste/este/sur, det-farol-zona, det-conducto-este/oeste).

    ~/blender/blender --background --factory-startup --python Art/scripts/corazon_sello.py -- \
        Art/CorazonBlanco/region/sello_v1.blend Art/CorazonBlanco/region/fbx/Corazon_Sello.fbx \
        "Art/CorazonBlanco/region/vistas/{pieza}_{vista}.png" "Nicho_Soporte_A,Sello" sur,iso [montajes.fbx]

- El tercer argumento es la ruta de las vistas previas («{pieza}» es el nombre del montaje y «{vista}» la vista); el
  cuarto, los montajes que se quieren ver (claves de MONTAJES, separadas por comas; vacío = todos); el quinto, las
  vistas. Un montaje pone varias piezas en su sitio relativo (el nicho con su cristal; las ocho cuñas de una grada;
  la zona con su glifo, sus peanas y sus faroles).
- El sexto, opcional, es un FBX de montajes en coordenadas del MUNDO (`Montaje_Sello`, `Montaje_Grada_1`…,
  `Montaje_Zona`), solo para comparar con la cámara de la pintura (vista_pintura.py) las piezas que se repiten
  alrededor de un centro. No es del juego: va a la carpeta temporal, nunca a fbx/.

Piezas (13): Sello_Disco, Sello_Glifo, Sello_Grada_1/2/3, Zona_Segura, Zona_Segura_Glifo, Peana_Farol,
Nicho_Soporte_A/B/C, Soporte_Cristal y Soporte_Cristal_Roto. Todas rectas en sus ejes, con el frente hacia −z, fondo
y dorso trabajados y lo que brilla (glifos y cristales) en pieza aparte. La cantería es la de corazon_base.py.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from corazon_base import *  # noqa: E402,F401,F403
from corazon_base import _dir, _encender_emisivos, _vista_previa  # noqa: E402

# ================================================================ Materiales nuevos de este kit
#
# Los cristales llevan un núcleo más claro que el ámbar de fuera (rasgo 5 de Soporte_Cristal) y el soporte dañado
# tiene los suyos apagados (rasgo 10 de Soporte_Cristal_Roto): dos claves que el §5 del plano no tenía.

INFO_MATERIAL.update({
    "CristalNucleo": ((255, 240, 205), "emisivo", False, "Núcleo claro del abanico de cristal de los soportes"),
    "CristalApagado": ((150, 125, 105), "", False, "Cristales del soporte dañado: apagados, ámbar sucio"),
    "FlorCentro": ((225, 140, 55), "", False, "Centro anaranjado de las margaritas de los nichos"),
})
MATERIALS.update({k: _vista_previa(INFO_MATERIAL[k][0], INFO_MATERIAL[k][1]) for k in ("CristalNucleo", "CristalApagado", "FlorCentro")})

RAIZ, CRISTAL, NUCLEO, APAGADO, GLIFO = "RaizOscura", "CristalLuz", "CristalNucleo", "CristalApagado", "GlifoLuz"

# ================================================================ Medidas del plano (§4.3–§4.5)

GRADAS = [  # (pieza, centro x, centro z, radio exterior, cara de arriba en el mundo)
    ("Sello_Grada_1", 0.00, 0.60, 3.30, 0.20),
    ("Sello_Grada_2", 0.05, 1.00, 2.75, 0.40),
    ("Sello_Grada_3", 0.10, 1.40, 2.20, 0.60),
]
GRADA_ANCHO = 1.0          # radio interior = exterior − 1,0
GRADA_ALTO = 0.40          # tabica de 0,20 a la vista y 0,20 metida en la grada de abajo (o en la arena)
DISCO = (0.15, 0.60, 1.73)  # origen del disco: centro de su base
DISCO_R, DISCO_ALTO = 1.58, 0.20
ZONA_R, ZONA_ALTO, ZONA_ENTERRADA = 0.75, 0.12, 0.10
PEANA_ALTO = 0.14
FAROL_DIAG = 0.72          # peanas a ±0,72 del centro de la zona en x y en z
NICHO_W2, NICHO_D2 = 1.10, 1.00   # medio ancho y medio fondo del cuerpo (2,2 × 2,0)
NICHO_SUELO = 0.36         # suelo del nicho sobre su origen (A y B: la arena; C: el antepatio)
NICHO_ESCALERA = 0.46     # dos huellas de 0,20 y la tabica de abajo (medido en la pintura; el plano decía 0,6)


def yaw_hacia(dx, dz):
    """Giro (grados, como Unity) que lleva el +z local a la dirección (dx, dz) en planta."""
    return math.degrees(math.atan2(dx, dz))


def polar(cx, cz, r, a):
    """Punto (x, z) a radio r y ángulo a (grados, de +x hacia +z) del centro (cx, cz)."""
    ar = math.radians(a)
    return cx + r * math.cos(ar), cz + r * math.sin(ar)


# ================================================================ Formas propias del kit


def sector(p, cx, cz, r0, r1, a0, a1, y0, y1, mat, b=0.025, bi=None, pasos=1, testa=True, mella=0.0, incl=0.0,
           jitter=0.0, semilla=0):
    """Piedra de planta curva: sector de corona entre los radios r0–r1 y los ángulos a0–a1 (grados, de +x hacia +z), de
    y0 a y1. Chaflán `b` en la arista de arriba de fuera (r1) y `bi` en la de dentro (r0). Con `testa`, las dos testas
    radiales llevan también su chaflán (la junta se lee como en un sillar); `mella` hunde más el de la primera (un
    golpe en la arista). `incl`: lo que sube la cara de arriba de a0 a a1 (piedra algo ladeada). Cerrada, con su cara de
    abajo. Unos 36 triángulos con pasos = 1."""
    bi = b if bi is None else bi
    rng = random.Random(semilla * 7331 + 3)

    def perfil(yt, e):
        pts = [(r0 + e, y0), (r1 - e, y0), (r1 - e, yt - b - e * 0.5), (r1 - b - e * 0.5, yt - e)]
        if bi > 1e-4:
            pts += [(r0 + bi + e * 0.5, yt - e), (r0 + e, yt - bi - e * 0.5)]
        else:
            pts += [(r0 + e, yt - e)]
        return pts

    span = a1 - a0
    if testa:
        da = math.degrees(max(b, bi) / max(r1, 1e-3)) * (1.0 if span > 0 else -1.0)
        angs = [a0] + [a0 + da + (span - 2 * da) * i / pasos for i in range(pasos + 1)] + [a1]
        ent = [max(b, bi) * (1.0 + mella)] + [0.0] * (pasos + 1) + [max(b, bi)]
    else:
        angs = [a0 + span * i / pasos for i in range(pasos + 1)]
        ent = [0.0] * (pasos + 1)
    anillos = []
    for a, e in zip(angs, ent):
        yt = y1 + incl * (a - a0) / span + rng.uniform(-jitter, jitter)
        ar = math.radians(a)
        c, s = math.cos(ar), math.sin(ar)
        anillos.append([p.bm.verts.new(U(*p.T((cx + r * c, y, cz + r * s)))) for (r, y) in perfil(yt, e)])
    caras = []
    m = len(anillos[0])
    for i in range(len(anillos) - 1):
        A, B = anillos[i], anillos[i + 1]
        for j in range(m):
            k = (j + 1) % m
            caras.append(p.bm.faces.new([A[j], A[k], B[k], B[j]]))
    caras.append(p.bm.faces.new(list(reversed(anillos[0]))))
    caras.append(p.bm.faces.new(anillos[-1]))
    p._finish(caras, mat, False)
    return caras


def _cara_hacia(p, vs, hacia_local):
    """Cara nueva con los vértices dados, girada para que su normal mire hacia `hacia_local` (dirección local)."""
    try:
        f = p.bm.faces.new(vs)
    except ValueError:
        return None
    f.normal_update()
    d = _dir(p, hacia_local)
    if d is not None and f.normal.dot(d) < 0.0:
        f.normal_flip()
    return f


def cinta(p, pts, ancho, alto, mat, y0=0.0, cerrada=True, alzas=None):
    """Trazo de sección rectangular (glifos): de `ancho` × `alto`, a lo largo de la polilínea pts [(x, z)] con la cara
    de abajo en y0 (+ alzas[i] en cada punto: los cruces de un nudo suben y bajan). Cerrada en sí misma o con tapas.
    8 triángulos por tramo."""
    n = len(pts)
    w = ancho / 2.0
    lados = []
    for i in range(n):
        if cerrada:
            a, c = pts[i - 1], pts[(i + 1) % n]
        else:
            a, c = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        tx, tz = c[0] - a[0], c[1] - a[1]
        L = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / L, tx / L
        h = (alzas[i] if alzas else 0.0) + y0
        x, z = pts[i]
        lados.append([p.bm.verts.new(U(*p.T(q))) for q in ((x + nx * w, h + alto, z + nz * w), (x - nx * w, h + alto, z - nz * w),
                                                           (x - nx * w, h, z - nz * w), (x + nx * w, h, z + nz * w))])
    caras = []
    tramos = n if cerrada else n - 1
    for i in range(tramos):
        A, B = lados[i], lados[(i + 1) % n]
        for j in range(4):
            k = (j + 1) % 4
            caras.append(p.bm.faces.new([A[j], A[k], B[k], B[j]]))
    if not cerrada:
        caras.append(p.bm.faces.new(list(reversed(lados[0]))))
        caras.append(p.bm.faces.new(lados[-1]))
    p._finish(caras, mat, False)


def mota(p, c, r, mat=BRONCE):
    """Mota dorada (octaedro de 8 triángulos): las de las raíces de los nichos."""
    x, y, z = c
    p.hull([(x + r, y, z), (x - r, y, z), (x, y + r, z), (x, y - r * 0.6, z), (x, y, z + r), (x, y, z - r)], mat)


# Sitio de cada nicho en el mundo (§4.5 del plano), solo para que sus raíces no atraviesen el muro del anillo: el
# borde de dentro del muro está a r 9,50 del centro; ninguna raíz pasa de MURO_R_MAX.
NICHO_SITIO = {"A": ((-7.87, 0.0, 2.56), -27.0), "B": ((8.10, 0.0, 2.70), 27.0)}
MURO_R_MAX = 9.32
_MURO = [None]


def _recorta(q):
    """Punto local del nicho que se está modelando, metido hacia el centro del anillo si pasaría del muro."""
    if _MURO[0] is None:
        return tuple(q)
    (ox, _oy, oz), giro = _MURO[0]
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    x, y, z = q
    wx, wz = ox + x * c + z * s, oz - x * s + z * c
    r = math.hypot(wx, wz)
    if r <= MURO_R_MAX:
        return tuple(q)
    wx, wz = wx * MURO_R_MAX / r, wz * MURO_R_MAX / r
    dx, dz = wx - ox, wz - oz
    return (dx * c - dz * s, y, dx * s + dz * c)


def raiz(p, puntos, radios, mat=RAIZ, pasos=3, segmentos=6):
    """Raíz: tubo por una curva con el radio que se pida en cada punto de control (acaba en punta hundida). Si se está
    modelando un nicho junto al muro, la curva se recorta para no atravesarlo."""
    pts = [_recorta(q) for q in curva(puntos, pasos)]
    p.sweep(pts, remuestra(radios, len(pts)), mat, segments=segmentos)
    return pts


def espiral(cx, cy, z, r0, r1, a0, vueltas, n, sentido=1.0):
    """Puntos (x, y, z) de una espiral plana en el plano x–y (volutas del latón)."""
    out = []
    for i in range(n + 1):
        t = i / n
        a = math.radians(a0) + sentido * vueltas * 2.0 * math.pi * t
        r = r0 + (r1 - r0) * t
        out.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return out


def hoja_laton(p, c, direccion, largo, ancho, z_grueso=0.03, mat=BRONCE):
    """Hoja de latón: rombo alargado con grueso (casco de 6 puntos) que sale de c hacia `direccion` (x, y)."""
    dx, dy = direccion
    L = math.hypot(dx, dy) or 1.0
    dx, dy = dx / L, dy / L
    nx, ny = -dy, dx
    x, y, z = c
    p.hull([(x, y, z), (x + dx * largo, y + dy * largo, z), (x + dx * largo * 0.45 + nx * ancho / 2, y + dy * largo * 0.45 + ny * ancho / 2, z),
            (x + dx * largo * 0.45 - nx * ancho / 2, y + dy * largo * 0.45 - ny * ancho / 2, z),
            (x + dx * largo * 0.45, y + dy * largo * 0.45, z - z_grueso / 2), (x + dx * largo * 0.45, y + dy * largo * 0.45, z + z_grueso / 2)], mat)


# ================================================================ Gradas del sello
#
# Rasgos (det-sello, det-med-sello):
#  1. Huella de dovelas en cuña de 0,5–0,7 con juntas radiales (una corona detrás de la de canto).
#  2. Tabica de sillares de dos tamaños: la corona de canto son bloques largos y cortos alternos que forman la tabica
#     y el borde de la huella (en la pintura, una hilada de ladrillos claros bajo cada huella).
#  3. Franja de musgo en la huella, junto a la tabica de la grada de arriba.
#  4. Canto de la huella con chaflán y mellas.
#  5. Una dovela hundida 2 cm por cuña.
#  6. Testas radiales que casan con la cuña vecina (las piedras no pasan del ±22,5°).
#  7. Origen en el centro del círculo, a la cota de su cara de abajo.
#  8. Motas de musgo en la tabica.
# La cuña va centrada en −z (de −112,5° a −67,5°): el constructor la repite a 0°, 45°… 315° alrededor del centro.

CUNA_A0, CUNA_A1 = -112.5, -67.5
CANTO = 0.42               # fondo radial de los bloques de canto (la tabica y el borde de la huella)


def _partir_arco(rng, largo_total, largos):
    """Largos alternos (de `largos`, una lista de rangos que se turnan) que suman `largo_total`."""
    out, k = [], rng.randrange(len(largos))
    while sum(out) < largo_total - 0.05:
        out.append(rng.uniform(*largos[k % len(largos)]))
        k += 1
    sobra = sum(out) - largo_total
    if len(out) > 1 and out[-1] - sobra < 0.22:
        out[-2] += out[-1] - sobra
        out.pop()
    else:
        out[-1] -= sobra
    return out


def sello_grada(nombre, R, semilla):
    p = piece(nombre)
    rng = random.Random(semilla)
    Ri = R - GRADA_ANCHO
    top = GRADA_ALTO
    junta = 0.014
    # 2, 4, 6. Corona de canto: bloques largos y cortos alternos; la tabica es su cara de fuera.
    L = math.radians(CUNA_A1 - CUNA_A0) * R
    largos = _partir_arco(rng, L, [(0.52, 0.66), (0.28, 0.36)])
    a = CUNA_A0
    for i, l in enumerate(largos):
        da = math.degrees(l / R)
        aa, ab = a + (math.degrees(junta / 2 / R) if i else 0.003), a + da - (math.degrees(junta / 2 / R) if i < len(largos) - 1 else 0.003)
        sector(p, 0.0, 0.0, R - CANTO, R, aa, ab, 0.0, top + rng.uniform(-0.008, 0.004), PC if rng.random() < 0.3 else LOSA_CLARA,
               b=0.03, bi=0.018, pasos=1, mella=1.4 if rng.random() < 0.45 else 0.0, incl=rng.uniform(-0.006, 0.006), semilla=semilla * 31 + i)
        a += da
    # 1, 5. Corona de dovelas de la huella, a matajunta con la de canto; una hundida 2 cm.
    Rm = (Ri + R - CANTO) / 2
    Lm = math.radians(CUNA_A1 - CUNA_A0) * Rm
    dov = _partir_arco(rng, Lm, [(0.5, 0.7)])
    hundida = rng.randrange(len(dov))
    a = CUNA_A0
    for i, l in enumerate(dov):
        da = math.degrees(l / Rm)
        aa, ab = a + (math.degrees(junta / 2 / Rm) if i else 0.003), a + da - (math.degrees(junta / 2 / Rm) if i < len(dov) - 1 else 0.003)
        y1 = top - (0.02 if i == hundida else rng.uniform(0.0, 0.006))
        sector(p, 0.0, 0.0, Ri, R - CANTO - junta, aa, ab, 0.0, y1, LOSA if rng.random() < 0.7 else P, b=0.022, bi=0.0, pasos=1,
               mella=0.8 if rng.random() < 0.3 else 0.0, semilla=semilla * 37 + i)
        a += da
    # 3. Franja de musgo junto a la tabica de arriba (por delante la grada de arriba arranca a ~0,05 del borde de dentro).
    for k in range(3):
        am = CUNA_A0 + (CUNA_A1 - CUNA_A0) * (k + rng.uniform(0.25, 0.75)) / 3
        x, z = polar(0.0, 0.0, Ri + rng.uniform(0.14, 0.24), am)
        tx, tz = -math.sin(math.radians(am)), math.cos(math.radians(am))
        p.push(x, top - 0.012, z, yaw=math.degrees(math.atan2(-tz, tx)))
        cojin_musgo(p, (0.0, 0.0, 0.0), rng.uniform(0.22, 0.32), rng.uniform(0.07, 0.11), 0.03, semilla * 41 + k)
        p.pop()
    # Musgo en el borde de canto, con fleco que cae por la tabica.
    am = CUNA_A0 + (CUNA_A1 - CUNA_A0) * rng.uniform(0.2, 0.8)
    x, z = polar(0.0, 0.0, R - 0.06, am)
    ux, uz = math.cos(math.radians(am)), math.sin(math.radians(am))
    cojin_musgo(p, (x, top - 0.01, z), 0.1, 0.08, 0.025, semilla * 43, lados=5, fleco_hacia=(ux, uz), fleco_largo=(0.05, 0.12))
    # 8. Motas de musgo pegadas a la tabica (elipsoides aplastados contra la cara).
    for k in range(2):
        am = CUNA_A0 + (CUNA_A1 - CUNA_A0) * rng.uniform(0.1, 0.9)
        x, z = polar(0.0, 0.0, R + 0.006, am)
        p.push(x, top - 0.2 + rng.uniform(0.04, 0.1), z, yaw=yaw_hacia(math.cos(math.radians(am)), math.sin(math.radians(am))))
        elipsoide(p, (0.0, 0.0, 0.0), (rng.uniform(0.05, 0.08), rng.uniform(0.03, 0.045), 0.025), MUSGO, semilla=semilla * 47 + k, relieve=0.2,
                  subdiv=1)
        p.pop()
    return p


# ================================================================ Disco del sello
#
# Rasgos (det-sello-disco, det-med-sello):
#  1. Aro de 16 sillares curvos de 0,30 con juntas radiales; su cara de fuera es la tabica de 0,20.
#  2. Segundo aro fino de 0,06 por dentro (en la pintura, la raya que separa el aro del disco).
#  3. Disco de losas claras más lisas: una central y una corona en abanico.
#  4. Rebaje de 2 cm para el glifo: el glifo se mete 2 cm en las losas y asoma 1 cm.
#  5. Canto con chaflán.
#  6. Un sillar del aro desplazado 2 cm hacia fuera.
#  7. Musgo en el borde de atrás (hacia el árbol), con fleco.
#  8. Cara de abajo cerrada (cada piedra es cerrada).

DISCO_LOSA_ALTO = 0.18     # cara de arriba de las losas (el glifo se mete 2 cm: su base a 0,16)


def sello_disco():
    p = piece("Sello_Disco")
    rng = random.Random(201)
    R, Ra = DISCO_R, DISCO_R - 0.30
    junta = 0.014
    movido = rng.randrange(16)
    for i in range(16):
        a0 = i * 22.5 + rng.uniform(-1.0, 1.0) - 90.0
        a1 = a0 + 22.5 - math.degrees(junta / R)
        dr = 0.02 if i == movido else rng.uniform(-0.004, 0.004)
        sector(p, 0.0, 0.0, Ra + dr, R + dr, a0, a1, 0.0, DISCO_ALTO + rng.uniform(-0.006, 0.003), PC if i % 4 else LOSA_CLARA,
               b=0.035, bi=0.02, pasos=1, mella=1.2 if rng.random() < 0.35 else 0.0, incl=rng.uniform(-0.005, 0.005), semilla=210 + i)
    # 2. Aro fino, más oscuro y algo más bajo que el grande.
    for i in range(4):
        a0 = i * 90.0 + 20.0
        sector(p, 0.0, 0.0, Ra - 0.075, Ra - 0.015, a0, a0 + 90.0 - math.degrees(0.012 / Ra), 0.0, DISCO_LOSA_ALTO + 0.012, P, b=0.012, bi=0.012,
               pasos=6, testa=False, semilla=230 + i)
    # 3. Losas del disco: una central octogonal y seis en abanico.
    Rl = Ra - 0.09
    rc = 0.42
    poli = [polar(0.0, 0.0, rc, 22.5 + k * 45.0) for k in range(8)]
    prisma(p, poli, 0.0, DISCO_LOSA_ALTO, LOSA_CLARA, b=0.012, sin=())
    for i in range(6):
        a0 = i * 60.0 + 7.0
        sector(p, 0.0, 0.0, rc + 0.012, Rl, a0, a0 + 60.0 - math.degrees(0.012 / Rl), 0.0, DISCO_LOSA_ALTO + rng.uniform(-0.003, 0.002),
               LOSA_CLARA, b=0.012, bi=0.008, pasos=3, testa=False, semilla=240 + i)
    # 7. Musgo en el borde de atrás (+z, hacia el árbol), con fleco que cae por la tabica.
    for k, am in enumerate((62.0, 88.0, 117.0, 140.0)):
        x, z = polar(0.0, 0.0, R - 0.08, am)
        ux, uz = math.cos(math.radians(am)), math.sin(math.radians(am))
        cojin_musgo(p, (x, DISCO_ALTO - 0.012, z), rng.uniform(0.12, 0.2), rng.uniform(0.08, 0.12), 0.035, 250 + k, lados=6,
                    fleco_hacia=(ux, uz), fleco_largo=(0.05, 0.14))
    encaje(f"Sello_Disco: origen en el centro de su base, en ({DISCO[0]:+.2f}, {DISCO[1]:.2f}, {DISCO[2]:+.2f}) del mundo, giro 0°; "
           f"aro arriba a {DISCO_ALTO:.2f} local ({DISCO[1] + DISCO_ALTO:.2f} en el mundo), losas a {DISCO_LOSA_ALTO:.2f}; radio {R:.2f}; "
           f"Sello_Glifo en (0, {DISCO_LOSA_ALTO - 0.02:.2f}, 0) local = ({DISCO[0]:+.2f}, {DISCO[1] + DISCO_LOSA_ALTO - 0.02:.2f}, {DISCO[2]:+.2f})")
    return p


# ================================================================ Glifos
#
# Sello_Glifo (det-sello-disco): 1) lazos entrelazados en cruz (en la pintura, seis: dos en el eje y dos a cada lado);
# 2) un contorno ovalado que los encierra; 3) trazo de 6 cm; 4) relieve de 1 cm (asoma 1 cm del disco); 5) cruces por
# encima y por debajo, como un nudo; 6) centro abierto; 7) emisivo GlifoLuz; 8) se apoya en el rebaje del disco.
# Zona_Segura_Glifo (det-zona-segura): 1) nudo de cuatro lazos más simple (óvalos en las diagonales que no se cruzan);
# 2) aro exterior; 3) trazo de 5 cm; 4) relieve de 1 cm; 5) centro con un rombo; 6) emisivo; 7) pieza aparte;
# 8) se apoya en el rebaje del disco de la zona.


def _ovalo(cx, cz, a, b, giro, n):
    g = math.radians(giro)
    cg, sg = math.cos(g), math.sin(g)
    return [(cx + a * math.cos(t) * cg - b * math.sin(t) * sg, cz + a * math.cos(t) * sg + b * math.sin(t) * cg)
            for t in (2.0 * math.pi * i / n for i in range(n))]


def _cruces(curvas):
    """Cruces entre polilíneas cerradas: lista de (i, s_i, j, s_j) con s el parámetro (índice fraccional)."""
    def corta(p1, p2, q1, q2):
        d = (p2[0] - p1[0]) * (q2[1] - q1[1]) - (p2[1] - p1[1]) * (q2[0] - q1[0])
        if abs(d) < 1e-12:
            return None
        t = ((q1[0] - p1[0]) * (q2[1] - q1[1]) - (q1[1] - p1[1]) * (q2[0] - q1[0])) / d
        u = ((q1[0] - p1[0]) * (p2[1] - p1[1]) - (q1[1] - p1[1]) * (p2[0] - p1[0])) / d
        return (t, u) if 0.0 <= t < 1.0 and 0.0 <= u < 1.0 else None
    out = []
    for i in range(len(curvas)):
        for j in range(i + 1, len(curvas)):
            A, B = curvas[i], curvas[j]
            for a in range(len(A)):
                for b in range(len(B)):
                    r = corta(A[a], A[(a + 1) % len(A)], B[b], B[(b + 1) % len(B)])
                    if r:
                        out.append((i, a + r[0], j, b + r[1]))
    return out


def _alzas_nudo(curvas, alto):
    """Alturas de cada punto de las curvas para que en cada cruce una pase por encima y la otra por debajo,
    alternando a lo largo de cada curva (como un nudo)."""
    cruces = _cruces(curvas)
    por_curva = {i: [] for i in range(len(curvas))}
    for k, (i, si, j, sj) in enumerate(cruces):
        por_curva[i].append((si, k))
        por_curva[j].append((sj, k))
    arriba = {}
    for i in range(len(curvas)):
        lista = sorted(por_curva[i])
        # Primer cruce de la curva ya decidido (si lo hay) para alternar desde él.
        fase = None
        for n_, (s, k) in enumerate(lista):
            if k in arriba:
                yo_arriba = arriba[k] == i
                fase = (n_, yo_arriba)
                break
        if fase is None:
            fase = (0, True)
        n0, v0 = fase
        for n_, (s, k) in enumerate(lista):
            yo = v0 if (n_ - n0) % 2 == 0 else (not v0)
            if k not in arriba:
                otro = cruces[k][2] if cruces[k][0] == i else cruces[k][0]
                arriba[k] = i if yo else otro
    alzas = []
    for i, c in enumerate(curvas):
        n = len(c)
        al = [0.0] * n
        for (s, k) in por_curva[i]:
            signo = 1.0 if arriba[k] == i else -0.6
            for m in range(n):
                d = min(abs(m - s), n - abs(m - s))
                if d < 2.2:
                    al[m] += signo * alto * (1.0 - d / 2.2)
        alzas.append(al)
    return alzas


def sello_glifo():
    # Medido en la pintura (det-sello-disco ampliado): Ø ≈ 1,6, no 2,1. Un contorno ovalado algo apuntado a los lados
    # encierra un nudo de seis lazos: uno arriba y otro abajo en el eje, que se tocan en el centro, y dos a cada lado
    # (arriba y abajo), inclinados, que pasan por encima y por debajo de los del eje.
    p = piece("Sello_Glifo")
    trazo, alto, base = 0.06, 0.016, 0.006
    lazos = [_ovalo(0.0, 0.29, 0.19, 0.27, 90.0, 22), _ovalo(0.0, -0.29, 0.19, 0.27, 90.0, 22)]
    for sx in (-1, 1):
        for sz in (-1, 1):
            lazos.append(_ovalo(sx * 0.4, sz * 0.19, 0.29, 0.15, sx * sz * 28.0, 18))
    contorno = []
    for i in range(36):
        a = 2.0 * math.pi * i / 36
        c, s = math.cos(a), math.sin(a)
        # Óvalo de 0,77 × 0,64 que se apunta en los extremos de x.
        contorno.append((0.77 * math.copysign(abs(c) ** 0.85, c), 0.64 * s))
    curvas = lazos + [contorno]
    for c, al in zip(curvas, _alzas_nudo(curvas, 0.008)):
        cinta(p, c, trazo, alto, GLIFO, y0=base, alzas=[max(-base, a) for a in al])
    encaje("Sello_Glifo: Ø 1,60 × 0,03; origen en el centro de su cara de abajo; va en el disco a (0, 0,16, 0) local (2 cm metido en las "
           "losas, asoma 1 cm); se enciende aparte (C13.05)")
    return p


def zona_glifo():
    p = piece("Zona_Segura_Glifo")
    trazo, alto = 0.05, 0.016
    for g in (45.0, 135.0, 225.0, 315.0):
        cx, cz = polar(0.0, 0.0, 0.255, g)
        cinta(p, _ovalo(cx, cz, 0.165, 0.085, g, 12), trazo, alto, GLIFO, y0=0.004)
    rombo = [(0.09, 0.0), (0.0, 0.09), (-0.09, 0.0), (0.0, -0.09)]
    cinta(p, rombo, trazo * 0.9, alto, GLIFO, y0=0.004)
    aro = [polar(0.0, 0.0, 0.475, 360.0 * i / 24) for i in range(24)]
    cinta(p, aro, trazo, alto, GLIFO, y0=0.004)
    encaje("Zona_Segura_Glifo: Ø 1,00 × 0,02; origen en el centro de su cara de abajo; va en la zona a (0, 0,08, 0) local (1 cm metido en "
           "las losas, asoma 1 cm); se enciende aparte cuando la zona protege")
    return p


# ================================================================ Zona segura y peana de farol
#
# Zona_Segura (det-zona-segura, det-med-zona-no/-se): 1) aro de diez sillares curvos de 0,14 de ancho; 2) disco
# interior de losas crema más claras, más bajo que el aro (una taza poco honda); 3) rebaje para el glifo; 4) chaflán;
# 5) musgo por fuera del aro; 6) un sillar del aro algo más bajo; 7) juntas del disco en abanico; 8) cara de abajo
# cerrada. Enterrada 0,10.

ZONA_LOSA = 0.09


def zona_segura():
    p = piece("Zona_Segura")
    rng = random.Random(301)
    R, Ra = ZONA_R, ZONA_R - 0.14
    bajo = rng.randrange(10)
    for i in range(10):
        a0 = i * 36.0 + rng.uniform(-1.5, 1.5)
        a1 = a0 + 36.0 - math.degrees(0.014 / R)
        y1 = ZONA_ALTO - (0.015 if i == bajo else rng.uniform(0.0, 0.005))
        sector(p, 0.0, 0.0, Ra, R, a0, a1, -ZONA_ENTERRADA, y1, PC if i % 3 else LOSA_CLARA, b=0.03, bi=0.022, pasos=2, testa=False,
               incl=rng.uniform(-0.004, 0.004), semilla=310 + i)
    # 2, 7. Losas crema en abanico, con una central.
    rc = 0.17
    poli = [polar(0.0, 0.0, rc, 18.0 + k * 72.0) for k in range(5)]
    prisma(p, poli, -0.04, ZONA_LOSA, LOSA_CLARA, b=0.008, sin=())
    for i in range(5):
        a0 = i * 72.0 + 18.0
        sector(p, 0.0, 0.0, rc + 0.01, Ra - 0.012, a0, a0 + 72.0 - math.degrees(0.012 / Ra), -0.04, ZONA_LOSA + rng.uniform(-0.002, 0.002),
               LOSA_CLARA, b=0.008, bi=0.0, pasos=2, testa=False, semilla=320 + i)
    # 5. Musgo por fuera del aro, a ras de la arena.
    for k in range(3):
        am = rng.uniform(0.0, 360.0)
        x, z = polar(0.0, 0.0, R + 0.03, am)
        cojin_musgo(p, (x, -0.01, z), rng.uniform(0.1, 0.16), rng.uniform(0.07, 0.1), 0.035, 330 + k, lados=5)
    encaje(f"Zona_Segura: origen en el centro, a la cota de la arena; aro arriba a {ZONA_ALTO:.2f}, losas a {ZONA_LOSA:.2f}, enterrada hasta "
           f"{-ZONA_ENTERRADA:.2f}; radio {R:.2f}; Zona_Segura_Glifo en (0, {ZONA_LOSA - 0.01:.2f}, 0); Peana_Farol en (±{FAROL_DIAG:.2f}, 0, "
           f"±{FAROL_DIAG:.2f}) con Farol encima a (·, {PEANA_ALTO:.2f}, ·)")
    return p


# Peana_Farol (det-farol-zona): 1) dado de sillar; 2) chaflán arriba; 3) zócalo 2 cm más ancho; 4) aristas melladas;
# 5) musgo en una esquina; 6) cara de arriba plana para el farol; 7) medio enterrado 3 cm; 8) cuatro caras iguales.

def peana_farol():
    # Medida en la pintura (det-med-zona-se, det-zona-segura): ~0,44 de ancho, bastante más que la base del farol (0,32);
    # el catálogo decía 0,34.
    p = piece("Peana_Farol")
    h = 0.21
    sillar(p, -h - 0.02, h + 0.02, -0.03, 0.035, -h - 0.02, h + 0.02, P, b=0.012, bisel=("A",), sin=("B",), semilla=401)
    sillar(p, -h, h, 0.03, PEANA_ALTO, -h, h, PM, b=0.03, bisel=("A", "vertical"), sin=("B",), semilla=402, mellas=2)
    cojin_musgo(p, (h - 0.05, PEANA_ALTO - 0.004, h - 0.06), 0.08, 0.06, 0.016, 403, lados=5)
    encaje(f"Peana_Farol: cara de arriba plana a {PEANA_ALTO:.2f}; Farol (+ Farol_Vidrio) encima con su origen en (0, {PEANA_ALTO:.2f}, 0)")
    return p


# ================================================================ Nichos de los soportes
#
# Rasgos comunes (det-nicho-oeste, det-nicho-este, det-nicho-sur, det-conducto-este/oeste):
#  1. Arco de medio punto de 9–11 dovelas gruesas con la clave marcada.
#  2. Jambas de sillares pasantes, que se ven de frente, de costado y por dentro.
#  3. Bóveda poco honda (0,64) con fondo de piedra oscura (A y B).
#  4. Marco de latón calado alrededor del cristal: arco apuntado, volutas en S, hojas y bolitas doradas.
#  5. Suelo a 0,36 con tres peldaños de 0,12 (huella 0,20; el de abajo más ancho y más hondo). En A y B el cristal se
#     apoya en un dado claro de 0,20 justo detrás del arco (en la pintura, la losa clara bajo el cristal).
#  6. Raíces oscuras de 0,07–0,17 que abrazan el arco por encima y bajan por los dos costados hasta el suelo, donde se
#     abren en raicillas; más gruesas y más en A a la izquierda, en B a la derecha.
#  7. Flores blancas estrelladas de corazón amarillo (0,30–0,40) arriba y a un lado.
#  8. Motas doradas en las raíces.
#  9. Musgo en los peldaños y en los hombros.
# 10. Dorso (A y B): arco ciego de dovelas con tímpano de sillares, cruzado por raíces; los costados, las jambas.
# Medidas tomadas con la cámara de la pintura en el plano del arco (el catálogo contaba las raíces y las flores):
#  A: luz 1,26, vano hasta 2,13, rosca 0,38, clave a 2,57;  B: luz 1,22, vano hasta 2,18, rosca 0,34, clave a 2,58;
#  C: luz 1,00, vano hasta 1,88, rosca 0,34, clave a 2,28. El cuerpo es de 2,2 × 2,0 en los tres: donde el arco es más
#  estrecho, las jambas rematan en hombros con albardilla. Por arriba, una bóveda de dovelas largas: piedra por todos
#  lados.

NICHOS_MEDIDAS = {  # variante: (radio de la luz, radio exterior del arco, arranque, dovelas)
    "A": (0.63, 1.01, 1.50, 9),
    "B": (0.61, 0.95, 1.57, 11),
    "C": (0.50, 0.84, 1.38, 9),
}
NICHO_DADO = 0.20          # dado claro bajo el cristal (A y B)
NICHO_CRISTAL_Z = -0.84    # A y B: el cristal, justo detrás del arco; C: en el centro del cuerpo (z = 0)
NICHO_FONDO_Z = -0.36      # A y B: cara del fondo oscuro
HOMBRO_C = 0.80            # C: alto del cuerpo de 2,2 (el pretil llega a 0,75 local); por encima, solo el arco


def _hiladas(y0, y1, alto, rng, fijas=()):
    """Juntas horizontales de y0 a y1 con hiladas de ~`alto` (algo desiguales), pasando por las cotas `fijas`."""
    cortes = sorted({y0, y1, *[f for f in fijas if y0 < f < y1]})
    out = [cortes[0]]
    for a, b in zip(cortes, cortes[1:]):
        n = max(1, round((b - a) / alto))
        for k in range(1, n + 1):
            out.append(a + (b - a) * (k + (rng.uniform(-0.12, 0.12) if k < n else 0.0)) / n)
    return out


def margarita(p, c, normal, tam, semilla, petalos=13):
    """Margarita de los nichos (det-nicho-*): corona de 12–15 pétalos crema, estrechos y algo ahuecados, alrededor de un
    botón anaranjado abombado de un tercio del ancho. ~46 triángulos; los pétalos son de dos caras (material de flor)."""
    rng = random.Random(semilla * 389 + 1)
    n = Vector(normal).normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(n.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = ref.cross(n).normalized()
    v = n.cross(u).normalized()
    C = Vector(c)
    R = tam / 2.0
    giro = rng.uniform(0.0, 6.28)
    luz = tuple(C - n * (R * 2.0))
    verts, caras = [], []
    for i in range(petalos):
        a0 = giro + 2.0 * math.pi * (i + rng.uniform(-0.12, 0.12)) / petalos
        L = rng.uniform(0.88, 1.05)
        cae = rng.uniform(-0.04, 0.1)
        ini = len(verts)
        for (r, da, h) in ((0.24, 0.0, 0.06), (0.62, -0.17, 0.1), (1.0, 0.0, 0.06 - cae), (0.62, 0.17, 0.1)):
            a = a0 + da
            verts.append(tuple(C + (u * math.cos(a) + v * math.sin(a)) * (r * R * L) + n * (h * R)))
        caras += [[ini, ini + 1, ini + 2], [ini, ini + 2, ini + 3]]
    lamina(p, verts, caras, "FlorCalida", luz, normal_up=0.25)
    elipsoide(p, tuple(C + n * (R * 0.1)), (R * 0.32, R * 0.32, R * 0.32), "FlorCentro", semilla=semilla, subdiv=1)


def ramillete_nicho(p, centro, normal, n, semilla, tam=(0.28, 0.35)):
    """Ramillete apretado de `n` margaritas que se solapan, con tres hojas de musgo por detrás."""
    rng = random.Random(semilla * 71 + 3)
    N = Vector(normal).normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(N.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = ref.cross(N).normalized()
    v = N.cross(u).normalized()
    C = Vector(centro)
    for k in range(n):
        a = k * 2.4 + rng.uniform(-0.3, 0.3)
        d = 0.0 if k == 0 else 0.13 * math.sqrt(k) + rng.uniform(-0.02, 0.02)
        q = C + (u * math.cos(a) + v * math.sin(a)) * d + N * rng.uniform(-0.04, 0.04)
        nn = (N + u * rng.uniform(-0.25, 0.25) + v * rng.uniform(-0.25, 0.25)).normalized()
        margarita(p, tuple(q), tuple(nn), rng.uniform(*tam), semilla * 13 + k, petalos=rng.choice((12, 13, 14, 15)))
    for k in range(3):
        a = k * 2.1 + rng.uniform(-0.4, 0.4)
        dirh = (u * math.cos(a) + v * math.sin(a))
        b0 = C - N * 0.05 + dirh * 0.12
        lado = dirh.cross(N).normalized() * 0.05
        hoja = [tuple(b0), tuple(b0 + dirh * 0.12 + lado), tuple(b0 + dirh * 0.26 - N * 0.03), tuple(b0 + dirh * 0.12 - lado)]
        lamina(p, hoja, [[0, 1, 2], [0, 2, 3]], MUSGO, tuple(C - N * 0.4), normal_up=0.3)


def _trenza(p, ctrl, r1, r2, semilla, vuelta=1.9, paso=0.25):
    """Dos raíces trenzadas: cada una gira alrededor de la curva `ctrl` (una vuelta cada `vuelta` m), apretadas una
    contra otra. Finas al nacer, llenas en el arco, algo más gordas al pie y con nudos. Devuelve las dos hebras."""
    rng = random.Random(semilla * 53 + 9)
    base = recorre(curva(ctrl, 4), paso)
    fin = Vector(ctrl[-1])
    if (base[-1][0] - fin).length > paso * 0.3:
        base.append((fin, base[-1][1]))
    n = len(base)
    nrm = base[0][1].cross(Vector((0.0, 0.0, 1.0)))
    if nrm.length < 1e-4:
        nrm = base[0][1].orthogonal()
    nrm.normalize()
    sep = (r1 + r2) * 0.5
    fase = rng.uniform(0.0, 6.28)
    hebras = ([], [])
    for i, (q, tg) in enumerate(base):
        nrm = nrm - tg * nrm.dot(tg)
        nrm = nrm.normalized() if nrm.length > 1e-6 else tg.orthogonal().normalized()
        bn = tg.cross(nrm)
        phi = fase + 2.0 * math.pi * i * paso / vuelta
        d = nrm * math.cos(phi) + bn * math.sin(phi)
        e = sep * (1.0 + 0.25 * math.sin(i * 0.9 + fase))     # se aprietan y se aflojan
        hebras[0].append(_recorta(tuple(q + d * e)))
        hebras[1].append(_recorta(tuple(q - d * e)))
    for h, r in zip(hebras, (r1, r2)):
        rad = []
        for i in range(n):
            f = i / max(n - 1, 1)
            k = (0.4 + 0.6 * min(1.0, f / 0.22)) * (1.0 + 0.18 * max(0.0, (f - 0.7) / 0.3))
            rad.append(r * k * (1.0 + 0.1 * math.sin(i * 1.9 + r * 40.0)))
        p.sweep(h, rad, RAIZ, segments=5, smooth=True)
    return hebras


def _pie_enredado(p, hebras, r1, r2, s, pie, suelo, semilla):
    """Al pie, las dos hebras se separan: una se abre hacia fuera y se hunde; la otra da una vuelta sobre sí misma por
    el suelo antes de hundirse (como en la pintura, donde las raíces se enredan al pie)."""
    rng = random.Random(semilla)
    (e1, e2) = hebras[0][-1], hebras[1][-1]
    px, pz = pie
    raiz(p, [e1, (e1[0] + px * 0.45, suelo + 0.05, e1[2] + pz * 0.45), (e1[0] + px, suelo - 0.07, e1[2] + pz)], [r1 * 1.05, r1 * 0.75, 0.035],
         pasos=3, segmentos=5)
    lazo = [e2, (e2[0] + px * 0.2 - s * 0.05, suelo + 0.06, e2[2] - pz * 0.35), (e2[0] + px * 0.5, suelo + 0.08, e2[2] - pz * 0.55),
            (e2[0] + px * 0.65, suelo + 0.05, e2[2] - pz * 0.1), (e2[0] + px * 0.35, suelo + 0.02, e2[2] + pz * 0.25),
            (e2[0] + px * 0.15 - s * rng.uniform(0.1, 0.25), suelo - 0.07, e2[2] + pz * 0.6)]
    raiz(p, lazo, [r2 * 1.05, r2 * 0.9, r2 * 0.8, r2 * 0.7, r2 * 0.55, 0.03], pasos=2, segmentos=5)


def nicho(nombre, semilla, variante):
    p = piece(nombre)
    rng = random.Random(semilla)
    W2, D2, YF = NICHO_W2, NICHO_D2, NICHO_SUELO
    pasante = variante == "C"
    r, R, ys, n_dov = NICHOS_MEDIDAS[variante]
    H = ys + R + 0.06                    # cara de arriba de la clave
    base = -0.20 if pasante else -0.10   # hasta dónde baja la cantería (enterrada)
    z_fondo = D2 if pasante else NICHO_FONDO_Z
    z_aro = -D2 + 0.38                   # fondo de la rosca de delante
    z_aro_t = D2 - 0.18                  # arranque de la rosca de detrás (A y B)

    # 2. Jambas: sillares pasantes en todo el fondo del cuerpo, del suelo al arranque. En C el cuerpo tiene el ancho
    # de 2,2 solo hasta el pretil (HOMBRO_C); por encima, la jamba es la del arco (en la pintura, a los lados del arco
    # de C solo hay raíces).
    y_hombro = HOMBRO_C if pasante else ys
    hil = _hiladas(base, ys, 0.40, rng, fijas=(YF, y_hombro))
    for lado in (-1, 1):
        p.push(0.0, 0.0, 0.0, yaw=90.0)
        z0, z1 = (r, W2) if lado > 0 else (-W2, -r)
        hil_j = hil
        if pasante:
            # Hasta el hombro, la jamba ocupa todo el medio ancho; por encima, solo el de la rosca del arco.
            hil_j = [y for y in hil if y <= y_hombro + 1e-6]
            za, zb = (r, R) if lado > 0 else (-R, -r)
            machon(p, -D2, D2, [y for y in hil if y >= y_hombro - 1e-6], za, zb, semilla * 10 + 2 + (lado > 0), largo=(0.75, 1.2), mat=P,
                   clara=PM, mellas=0.45, azar=0.008)
        machon(p, -D2, D2, hil_j, z0, z1, semilla * 10 + (lado > 0), largo=(0.75, 1.2), mat=P, clara=PM, mellas=0.45, azar=0.008)
        p.pop()
    # Hombros: donde el arco es más estrecho que el cuerpo, la jamba remata en una albardilla con musgo.
    if W2 - R > 0.12:
        for lado in (-1, 1):
            xa, xb = sorted((lado * (R - 0.03), lado * (W2 + 0.04)))
            cortes = [-D2 - 0.03, -0.32, 0.36, D2 + 0.03]
            for k, (za, zb) in enumerate(zip(cortes, cortes[1:])):
                sillar_redondo(p, xa, xb, y_hombro - 0.005, y_hombro + 0.11 + rng.uniform(-0.01, 0.01), za + (0.008 if k else 0.0), zb - (0.008 if k < 2 else 0.0),
                               PC, r=0.035, abajo=0.0, azar=0.006, semilla=semilla * 10 + 50 + k + (lado > 0) * 5)
            cojin_musgo(p, (lado * (W2 - 0.06), y_hombro + 0.1, rng.uniform(-0.6, 0.4)), 0.1, 0.3, 0.035, semilla * 10 + 58 + (lado > 0),
                        fleco_hacia=(lado, 0.0), fleco_largo=(0.05, 0.12))

    # 1. Arco de delante: dovelas gruesas con la clave marcada.
    rosca = R - r
    arco_dovelas(p, 0.0, ys, r, rosca, -D2, z_aro, semilla * 10 + 3, n=n_dov, mat=PC, otro=P, sale=0.03, desigual=0.022)
    # Bóveda: dovelas largas que cubren el cuerpo por arriba (por dentro, el techo del vano).
    z_b1 = z_aro_t if not pasante else D2 - 0.38
    arco_dovelas(p, 0.0, ys, r, rosca - 0.015, z_aro, z_b1, semilla * 10 + 5, n=7, mat=PO, otro=P, clave=False, sale=0.0, desigual=0.012,
                 ambas=False)
    if pasante:
        # 12 (C). El lado de la arena es un segundo frente con su arco de dovelas.
        arco_dovelas(p, 0.0, ys, r, rosca, D2 - 0.38, D2, semilla * 10 + 6, n=n_dov, mat=PC, otro=P, sale=0.03, desigual=0.022)
    else:
        # 3. Fondo de piedra oscura y macizo de detrás (dentro del contorno del vano).
        pts = []
        for z in (z_fondo, z_aro_t + 0.04):
            pts += [(-r - 0.01, YF - 0.05, z), (r + 0.01, YF - 0.05, z)]
            for k in range(9):
                a = math.radians(180.0 * k / 8)
                pts.append(((r + 0.01) * math.cos(a), ys + (r + 0.01) * math.sin(a), z))
        casco(p, pts, PO)
        # 10. Dorso: arco ciego (rosca de detrás) y tímpano de sillares.
        arco_dovelas(p, 0.0, ys, r, rosca, z_aro_t, D2, semilla * 10 + 6, n=7, mat=P, otro=PC, sale=0.025, desigual=0.03)
        hil_t = _hiladas(base, ys, 0.34, rng) + [ys + 0.26, ys + r - 0.12]

        def tope_t(k):
            yb = hil_t[k + 1]
            if yb <= ys + 1e-6:
                return (-r, r)
            hw = math.sqrt(max(r * r - (yb - ys) ** 2, 0.0)) - 0.01
            return (-hw, hw) if hw > 0.12 else None
        pano(p, -r, r, hil_t, D2, semilla * 10 + 8, lado=1, fondo=0.18, largo=(0.55, 0.9), mat=P, clara=PM, sale=0.012, mellas=0.4,
             tope=tope_t)

    # 5. Suelo de losas entre las jambas, dado del cristal y tres peldaños delante.
    p.box(-r + 0.01, r - 0.01, base, YF - 0.07, -D2, z_fondo, PO)
    zs = [-D2 - 0.02]
    while zs[-1] < z_fondo - 0.3:
        zs.append(min(zs[-1] + rng.uniform(0.5, 0.7), z_fondo))
    zs[-1] = z_fondo
    for k, (za, zb) in enumerate(zip(zs, zs[1:])):
        peldano(p, -r + 0.01, r - 0.01, za + (0.006 if k else 0.0), zb - 0.006, YF, semilla * 10 + 20 + k, grueso=0.08, losas=(2, 2), mat=LOSA,
                mat2=PC, b=0.02, redondo=True)
    if not pasante:
        sillar(p, -0.38, 0.38, YF - 0.02, YF + NICHO_DADO, -D2 - 0.03, z_aro + 0.02, PC, b=0.03, bisel=("A", "vertical"), sin=("B",), azar=0.004,
               semilla=semilla * 10 + 25, mellas=2)
    # Más estrecha que el arco (en la pintura, tres cuartos de su ancho), el peldaño de abajo algo más ancho.
    escal = [(0.12, 0.88 if pasante else 0.85, -D2 - NICHO_ESCALERA, -D2 - 0.18), (0.24, 0.76 if pasante else 0.74, -D2 - 0.22, -D2 + 0.02)]
    for k, (y, hx, za, zb) in enumerate(escal):
        peldano(p, -hx, hx, za, zb, y, semilla * 10 + 30 + k, grueso=0.15, losas=(2, 3), mat=LOSA, mat2=P, b=0.03, redondo=True,
                partida=(k == 1), hundido=0.015 if k == 0 else 0.0)
        p.box(-hx + 0.03, hx - 0.03, base, y - 0.15 + 0.004, za + 0.03, zb - 0.01, PO)
    # 9. Musgo en los peldaños (en las juntas y en las esquinas).
    for k, (y, hx, za, zb) in enumerate(escal):
        lado = -1 if (k + semilla) % 2 else 1
        cojin_musgo(p, (lado * (hx - rng.uniform(0.1, 0.3)), y - 0.004, za + 0.06), rng.uniform(0.08, 0.13), 0.05, 0.022, semilla * 10 + 40 + k,
                    lados=5, fleco_hacia=(0.0, -1.0), fleco_largo=(0.03, 0.07))

    # 4. Marco de latón alrededor del cristal: arco apuntado inscrito en el vano, volutas en S, hojas y bolitas.
    # En C (pasante) hay un marco por cada cara, delante y detrás del cristal: se ve igual desde la arena y desde el
    # antepatio.
    zms = (-0.3, 0.3) if pasante else (z_aro + 0.02,)
    for zm in zms:
        hw = r - 0.08
        ym0 = YF + 0.03
        apice = ys + r - 0.1
        y_arr = ys - 0.04
        flecha = apice - y_arr
        contorno = arco_apuntado(2 * hw, apice - ym0, flecha, pasos=4)
        marco = [(hw, ym0, zm)] + [(u, ym0 + v, zm) for (u, v) in contorno[2:]] + [(-hw, ym0, zm)]
        p.sweep(marco, [0.034] * len(marco), BRONCE, segments=4, smooth=True, caps=True)
        for lado in (-1, 1):
            # Voluta en S: del pie del marco sube enroscándose hacia dentro; otra junto al arranque, hacia fuera.
            s1 = espiral(lado * (hw - 0.14), ym0 + 0.3, zm, 0.14, 0.035, 0.0 if lado > 0 else 180.0, 1.05, 7, sentido=lado)
            p.sweep(s1, [0.024] * len(s1), BRONCE, segments=4, smooth=True)
            s2 = espiral(lado * (hw - 0.1), y_arr - 0.1, zm, 0.11, 0.03, 90.0, 0.95, 6, sentido=-lado)
            p.sweep(s2, [0.022] * len(s2), BRONCE, segments=4, smooth=True)
            for (yy, ang) in ((YF + 0.62, 35.0), (YF + 0.95, -25.0), (y_arr + 0.2, 20.0)):
                hoja_laton(p, (lado * hw, yy, zm), (lado * math.cos(math.radians(ang)), math.sin(math.radians(ang))), 0.14, 0.07)
            hoja_laton(p, (lado * 0.05, apice - 0.05, zm), (lado * 0.8, -0.6), 0.13, 0.06)
        for k in range(7):
            a = math.radians(180.0 * (k + 0.5) / 7)
            mota(p, ((r - 0.05) * math.cos(a), ys + (r - 0.05) * math.sin(a), zm + 0.03), 0.032)
        for lado in (-1, 1):
            for yy in (YF + 0.45, ys - 0.25):
                mota(p, (lado * (r - 0.05), yy, zm + 0.03), 0.032)
        if variante == "B":
            # 11 (B). Rombo calado de latón sobre el cristal: rombo, su cruz (cuatro huecos) y el tallo hasta el ápice.
            cy, ax, ay = ys + 0.15, 0.17, 0.21
            z = zm - 0.01
            rom = [(ax, cy, z), (0.0, cy + ay, z), (-ax, cy, z), (0.0, cy - ay, z)]
            p.sweep(rom + [rom[0]], [0.026] * 5, BRONCE, segments=4, smooth=False)
            p.sweep([(ax / 2, cy - ay / 2, z), (-ax / 2, cy + ay / 2, z)], [0.02, 0.02], BRONCE, segments=4)
            p.sweep([(-ax / 2, cy - ay / 2, z), (ax / 2, cy + ay / 2, z)], [0.02, 0.02], BRONCE, segments=4)
            p.sweep([(0.0, cy + ay, z), (0.0, apice - 0.03, z)], [0.02, 0.02], BRONCE, segments=4)
            p.sweep([(0.0, cy - ay, z), (0.0, cy - ay - 0.08, z)], [0.02, 0.012], BRONCE, segments=4)
        if variante == "C":
            # 10 (C). Remate en lis de latón sobre el cristal, en el plano del centro (se ve igual por las dos caras).
            cy = ys + 0.05
            p.hull([(0.0, cy + 0.3, zm), (0.06, cy + 0.15, zm), (-0.06, cy + 0.15, zm), (0.0, cy + 0.03, zm), (0.0, cy + 0.15, zm - 0.03),
                    (0.0, cy + 0.15, zm + 0.03)], BRONCE)
            for lado in (-1, 1):
                pet = [(lado * 0.025, cy + 0.07, zm), (lado * 0.11, cy + 0.17, zm), (lado * 0.18, cy + 0.14, zm), (lado * 0.17, cy + 0.05, zm),
                       (lado * 0.11, cy + 0.04, zm)]
                p.sweep(pet, [0.02, 0.024, 0.024, 0.02, 0.016], BRONCE, segments=4, smooth=True)
            p.sweep([(-0.11, cy + 0.04, zm), (0.11, cy + 0.04, zm)], [0.024, 0.024], BRONCE, segments=4)
            p.sweep([(0.0, cy + 0.02, zm), (0.0, cy - 0.1, zm)], [0.022, 0.014], BRONCE, segments=4)

    # 6, 8. Raíces oscuras: pocas y gruesas, trenzadas de dos en dos, ceñidas al contorno del arco; bajan por el costado
    # y se enredan al pie. Con motas doradas. En A y B se recortan contra el muro del anillo.
    _MURO[0] = NICHO_SITIO.get(variante)
    motas = []
    # (lado, radios de las dos hebras, hondura a la que baja, nace detrás (cruza el dorso), cuánto se abomba, pie)
    if variante == "A":
        pares = [(-1, (0.15, 0.125), -0.8, False, 0.1, (-0.55, -0.35)), (-1, (0.12, 0.1), -0.05, True, 0.26, (-0.6, 0.25)),
                 (1, (0.1, 0.085), -0.8, False, 0.04, (0.45, -0.3))]
    elif variante == "B":
        pares = [(1, (0.15, 0.125), -0.8, False, 0.1, (0.55, -0.35)), (1, (0.12, 0.1), -0.05, True, 0.26, (0.6, 0.25)),
                 (-1, (0.1, 0.085), -0.8, False, 0.04, (-0.45, -0.3))]
    else:
        # C: uno por el lado del antepatio (esquina de delante) y otro por el de la arena (esquina de detrás), sin pasar
        # por delante de ninguno de los dos arcos; por debajo del hombro bajan por fuera del cuerpo de 2,2.
        pares = [(-1, (0.12, 0.1), -1.02, False, 0.06, (-0.45, -0.4)), (1, (0.11, 0.095), -1.02, False, 0.06, (0.45, -0.4))]
    for k, (s, (r1, r2), zf, atras, bulto, pie) in enumerate(pares):
        a_env = (r1 + r2) * 0.52 + max(r1, r2) * 0.85
        rho = R + a_env
        dz = 1.0 if zf < 0 else -1.0          # hacia dónde queda el resto del cuerpo
        ctrl = []
        if atras:
            ctrl += [(s * 0.3, -0.06, D2 + 0.45), (s * 0.25, ys * 0.55, D2 + a_env), (s * 0.1, ys + rho * 0.75, D2 - 0.1)]
        else:
            ctrl += [(-s * 0.15, ys + rho, zf + dz * 0.6)]
        for j, th in enumerate((80.0, 56.0, 32.0, 10.0)):
            a = math.radians(th)
            ctrl.append((s * rho * math.cos(a), ys + rho * math.sin(a), zf + dz * (0.32 - 0.1 * j)))
        x_lado = W2 + a_env
        if pasante:
            # Baja junto al arco hasta el hombro y sale por encima de su albardilla.
            ctrl += [(s * (R + a_env), HOMBRO_C + 0.45, zf), (s * (x_lado - 0.05), HOMBRO_C + 0.12 + a_env, zf + dz * 0.05)]
        suelo = (SUELO_ARENA - SUELO_FUERA) if (pasante and zf > 0) else 0.0   # C: la arena queda 0,40 sobre su origen
        ctrl += [(s * (x_lado + bulto * 0.5), (ys + YF) * 0.5 if not pasante else HOMBRO_C * 0.6 + suelo * 0.4, zf - dz * 0.02),
                 (s * (x_lado + bulto), suelo + 0.22, zf - dz * 0.06)]
        hebras = _trenza(p, ctrl, r1, r2, semilla * 7 + k)
        _pie_enredado(p, hebras, r1, r2, s, pie, suelo, semilla * 11 + k)
        motas += hebras[0][5::7] + hebras[1][9::7]
    if not pasante:
        # Raíz que cruza el dorso en diagonal (el lado del muro del anillo).
        s = 1 if variante == "A" else -1
        motas += raiz(p, [(-s * 0.7, ys + R * 0.7, D2 + 0.1), (-s * 0.1, ys + 0.05, D2 + 0.13), (s * 0.45, YF + 0.25, D2 + 0.12),
                          (s * 0.95, -0.05, D2 + 0.45)], [0.08, 0.11, 0.1, 0.04], pasos=2, segmentos=5)[2::3]
    else:
        # C: una raíz por arriba de lado a lado, sobre la bóveda (no delante de los arcos), y otra que baja por la esquina
        # del lado de la arena hasta la arena (0,40 sobre el origen).
        motas += raiz(p, [(-R - 0.15, ys + 0.2, -0.2), (-0.5, ys + R + 0.12, 0.1), (0.35, ys + R + 0.13, -0.15), (R + 0.15, ys + 0.15, 0.2)],
                      [0.09, 0.12, 0.12, 0.09], pasos=2, segmentos=5)[2::3]
        motas += raiz(p, [(0.3, ys + R + 0.1, 0.35), (R + 0.12, ys + 0.2, 0.8), (R + 0.14, HOMBRO_C + 0.3, 1.0), (W2 + 0.1, HOMBRO_C + 0.1, 1.08),
                          (W2 + 0.15, 0.55, 1.1), (W2 + 0.4, 0.32, 1.25)], [0.05, 0.09, 0.1, 0.1, 0.1, 0.04], pasos=2, segmentos=5)[2::4]
    # Manto de raíces sobre la bóveda, de atrás hacia delante (en la pintura, por encima del arco todo es raíz y
    # flor): llegan hasta el lomo de la rosca de delante sin taparla.
    z_atras, z_delante = (D2 - 0.3, -D2 + 0.45) if pasante else (D2 + 0.25, -D2 + 0.28)
    for k, (xi, rr) in enumerate(((-0.3, 0.12), (0.35, 0.11))):
        a = math.radians(90.0 + math.degrees(math.asin(max(-0.95, min(0.95, xi / R)))))
        top = lambda e, a=a, rr=rr: (-(R + rr * 0.7 + e) * math.cos(a), ys + (R + rr * 0.7 + e) * math.sin(a))
        x1, y1 = top(0.0)
        # Nacen en lo alto del dorso (detrás, el muro se ve: solo lo cruzan dos raíces y la diagonal).
        pts = [(x1 * 0.9 + rng.uniform(-0.1, 0.1), y1 - (0.3 if not pasante else 0.0), z_atras - (0.4 if not pasante else 0.0)),
               (x1, y1, (z_atras + z_delante) / 2 + rng.uniform(-0.2, 0.2)), (x1 + rng.uniform(-0.1, 0.1), y1 + 0.01, z_delante)]
        motas += raiz(p, pts, [rr * 0.35] + [rr] * (len(pts) - 2) + [rr * 0.4], pasos=2, segmentos=5)[2::5]
    for k in range(3):
        xi = rng.uniform(-0.5, 0.5)
        cojin_musgo(p, (xi, ys + R - 0.04 - xi * xi * 0.3, rng.uniform(-0.3, 0.5)), 0.16, 0.24, 0.05, semilla * 10 + 90 + k, lados=6)
    for c in motas:
        mota(p, (c[0], c[1] + 0.05, c[2] - 0.05), 0.034)
    _MURO[0] = None

    # 7. Margaritas (0,25–0,35, crema con el centro anaranjado) en ramilletes apretados arriba y a un lado: A arriba y a
    # la izquierda, B arriba y a la derecha, C arriba y en los dos hombros.
    rf = R + 0.36
    if variante == "C":
        ramos = [(105.0, 5), (55.0, 4)]
        lados = [(-1, HOMBRO_C + 0.3, 3), (1, HOMBRO_C + 0.45, 2)]
    else:
        s = -1 if variante == "A" else 1
        ramos = [(90.0 - s * 30.0, 5), (90.0 + s * 8.0, 4)]
        lados = [(s, ys - 0.3, 4)]
    for k, (th, n) in enumerate(ramos):
        a = math.radians(th)
        ramillete_nicho(p, (rf * math.cos(a), ys + rf * math.sin(a), -D2 + 0.12), (math.cos(a) * 0.55, 0.55 + 0.25 * math.sin(a), -0.62), n,
                        semilla * 5 + k)
    for k, (s, y, n) in enumerate(lados):
        x = s * ((W2 + 0.38) if (y < HOMBRO_C + 0.1 or not pasante) else (R + 0.4))
        ramillete_nicho(p, (x, y, -D2 + 0.1), (s * 0.6, 0.35, -0.7), n, semilla * 5 + 7 + k)

    # Sitio de la boca del conducto: cerco oscuro al pie de la jamba por donde entra la raíz morada, con dos raíces.
    if variante == "A":
        boca = (W2, 0.22, -0.68, (1.0, 0.0))
    elif variante == "B":
        boca = (-W2, 0.22, -0.68, (-1.0, 0.0))
    else:
        boca = (-(r + W2) / 2, YF + 0.04 + 0.2, D2, (0.0, 1.0))
    bx, by, bz, (fx, fz) = boca
    p.push(bx, by, bz, yaw=yaw_hacia(fx, fz))
    p.box(-0.27, 0.27, -0.17, 0.18, -0.02, 0.014, PO)
    raiz(p, [(-0.3, -0.24, 0.05), (-0.29, 0.12, 0.07), (0.0, 0.25, 0.08), (0.29, 0.13, 0.07), (0.32, -0.24, 0.05)], [0.05, 0.065, 0.07, 0.065, 0.04],
         pasos=2, segmentos=5)
    p.pop()
    zc = 0.0 if pasante else NICHO_CRISTAL_Z
    yc = YF + (0.0 if pasante else NICHO_DADO)
    encaje(f"{nombre}: suelo a {YF:.2f} sobre el origen ({'−0,04' if pasante else '+0,36'} en el mundo); cristal (Soporte_Cristal o _Roto) "
           f"con su origen en (0, {yc:.2f}, {zc:+.2f}) local{'' if pasante else ', sobre el dado claro'}; boca del conducto: centro en "
           f"({bx:+.2f}, {by:.2f}, {bz:+.2f}) local, cara hacia ({fx:+.0f}, 0, {fz:+.0f}), hueco de 0,54 × 0,35; peldaños de 0,12 desde "
           f"z = {-D2 - NICHO_ESCALERA - 0.02:.2f}; luz {2 * r:.2f}, arranque a {ys:.2f}, vano hasta {ys + r:.2f}, clave a {H:.2f}")
    return p


# ================================================================ Cristales de los soportes
#
# Soporte_Cristal (det-nicho-oeste/este/sur): 1) abanico de seis cristales prismáticos; 2) el central de 1,0 y los
# laterales de 0,55–0,70; 3) puntas facetadas; 4) peana de latón de 0,30; 5) núcleo más claro; 6) emisivo CristalLuz;
# 7) origen en su peana; 8) encaje en el nicho.
# Soporte_Cristal_Roto: los de arriba y además 9) dos cristales partidos y caídos en la peana; 10) los que quedan,
# apagados y con grietas; 11) esquirlas por el suelo del nicho; 12) es el soporte dañado de C13.01.

PEANA_CRISTAL = 0.11


def _peana_laton(p):
    perfil = [(0.0, 0.0), (0.15, 0.0), (0.15, 0.025), (0.12, 0.045), (0.085, 0.07), (0.11, 0.095), (0.13, PEANA_CRISTAL), (0.0, PEANA_CRISTAL)]
    p.lathe(perfil, BRONCE, segments=8, smooth=False)
    # Cuatro garras que sujetan los cristales.
    for k in range(4):
        a = math.radians(45.0 + 90.0 * k)
        x, z = 0.12 * math.cos(a), 0.12 * math.sin(a)
        p.sweep([(x, PEANA_CRISTAL - 0.01, z), (x * 1.05, PEANA_CRISTAL + 0.05, z * 1.05), (x * 0.8, PEANA_CRISTAL + 0.1, z * 0.8)],
                [0.018, 0.016, 0.01], BRONCE, segments=4)


def _cristal(p, base, inclina_x, inclina_z, largo, radio, mat, semilla, punta=0.3, aplasta=0.72, roto=None):
    """Cristal prismático de seis caras que sale de `base` inclinado (grados hacia ±x y ±z), con punta facetada. Con
    `roto` (0–1), se parte a esa fracción del largo con un corte sesgado (sin punta). Devuelve (eje, centro de la punta)."""
    rng = random.Random(semilla * 97 + 5)
    ax, az = math.radians(inclina_x), math.radians(inclina_z)
    eje = Vector((math.sin(ax), math.cos(ax) * math.cos(az), math.sin(az))).normalized()
    u = Vector((math.cos(ax), -math.sin(ax), 0.0)).normalized()
    v = eje.cross(u).normalized()
    b = Vector(base)
    pts = []
    giro = rng.uniform(0.0, 1.0)
    cuerpo = largo * (1.0 - punta) if roto is None else largo * roto
    for i in range(6):
        a = 2.0 * math.pi * (i + giro) / 6.0
        k = rng.uniform(0.9, 1.08)
        d = u * (math.cos(a) * radio * k) + v * (math.sin(a) * radio * k * aplasta)
        pts.append(tuple(b + d * 0.82))
        if roto is None:
            pts.append(tuple(b + eje * cuerpo * rng.uniform(0.97, 1.03) + d))
        else:
            pts.append(tuple(b + eje * cuerpo * rng.uniform(0.8, 1.2) + d * rng.uniform(0.85, 1.0)))
    if roto is None:
        pts.append(tuple(b + eje * largo))
    p.hull(pts, mat)
    return eje, b + eje * (largo if roto is None else cuerpo)


def soporte_cristal():
    p = piece("Soporte_Cristal")
    _peana_laton(p)
    y0 = PEANA_CRISTAL - 0.02
    # Medido en la pintura (det-nicho-oeste/este/sur): abanico de loto de 0,80–0,88 de ancho y 0,76–0,91 de alto, con
    # los laterales anchos y aplastados como hojas y los de fuera casi tumbados.
    # (inclinación hacia x, hacia z, largo, radio, aplastado, material, desplazamiento en x de la base)
    abanico = [(0.0, 0.0, 0.72, 0.09, 0.66, NUCLEO, 0.0), (-21.0, 4.0, 0.58, 0.085, 0.55, CRISTAL, -0.045),
               (22.0, -3.0, 0.6, 0.085, 0.55, CRISTAL, 0.05), (-47.0, -5.0, 0.46, 0.078, 0.5, CRISTAL, -0.085),
               (46.0, 6.0, 0.47, 0.078, 0.5, CRISTAL, 0.09), (-5.0, -16.0, 0.5, 0.06, 0.7, NUCLEO, -0.01)]
    for k, (ix, iz, L, rad, apl, mat, dx) in enumerate(abanico):
        _cristal(p, (dx, y0, 0.0), ix, iz, L, rad, mat, 500 + k, aplasta=apl)
    encaje(f"Soporte_Cristal: origen en el pie de su peana de latón (Ø 0,30 × {PEANA_CRISTAL:.2f}); 0,86 × 0,82; va en A y B a "
           f"(0, {NICHO_SUELO + NICHO_DADO:.2f}, {NICHO_CRISTAL_Z:+.2f}) local (sobre el dado) y en C a (0, {NICHO_SUELO:.2f}, 0) (pasante); "
           f"emisivo: se enciende al restaurarlo")
    return p


def soporte_cristal_roto():
    p = piece("Soporte_Cristal_Roto")
    rng = random.Random(601)
    _peana_laton(p)
    y0 = PEANA_CRISTAL - 0.02
    # 10. Los que quedan en pie, apagados: el central partido a media altura, dos laterales enteros y uno roto.
    eje_c, tope_c = _cristal(p, (0.0, y0, 0.0), 2.0, 0.0, 0.72, 0.09, APAGADO, 610, roto=0.5, aplasta=0.66)
    eje_l, _t = _cristal(p, (-0.045, y0, 0.0), -22.0, 4.0, 0.57, 0.085, APAGADO, 611, aplasta=0.55)
    _cristal(p, (0.09, y0, 0.0), 44.0, 5.0, 0.45, 0.078, APAGADO, 612, aplasta=0.5)
    _cristal(p, (0.05, y0, 0.0), 20.0, -3.0, 0.6, 0.085, APAGADO, 613, roto=0.42, aplasta=0.55)
    # Grietas: una raya oscura, corta y medio metida, en la cara de delante del lateral izquierdo y del central.
    for k, (base, eje, largo, prof) in enumerate((((-0.045, y0, 0.0), eje_l, 0.26, 0.045), ((0.0, y0, 0.0), eje_c, 0.22, 0.055))):
        b = Vector(base) + Vector((0.0, 0.0, -prof))
        q = [tuple(b + eje * (0.12 + largo * t) + Vector((0.018 * (1 if j % 2 else -1), 0.0, 0.0))) for j, t in enumerate((0.0, 0.35, 0.7, 1.0))]
        p.sweep(q, [0.015, 0.015, 0.013, 0.008], HIERRO, segments=4)
    # 9. Dos trozos caídos: la punta del central, tumbada sobre la peana, y la del lateral roto, en el suelo.
    p.push(0.05, PEANA_CRISTAL + 0.02, -0.05, yaw=25.0)
    _cristal(p, (0.0, 0.0, 0.0), 78.0, 8.0, 0.42, 0.075, APAGADO, 620)
    p.pop()
    p.push(-0.24, 0.0, -0.12, yaw=-40.0)
    _cristal(p, (0.0, 0.03, 0.0), 86.0, -4.0, 0.3, 0.055, APAGADO, 621)
    p.pop()
    # 11. Esquirlas por el suelo, alrededor.
    for k in range(7):
        a = rng.uniform(0.0, 2.0 * math.pi)
        d = rng.uniform(0.2, 0.42)
        x, z = d * math.cos(a), d * math.sin(a) * 0.8
        p.push(x, 0.0, z, yaw=rng.uniform(0.0, 360.0))
        l, w = rng.uniform(0.06, 0.12), rng.uniform(0.03, 0.05)
        p.hull([(-l / 2, 0.0, 0.0), (l / 2, 0.0, 0.0), (0.0, 0.0, -w / 2), (0.0, 0.0, w / 2), (rng.uniform(-l / 4, l / 4), w * 0.7, 0.0)], APAGADO)
        p.pop()
    encaje("Soporte_Cristal_Roto: mismo origen y encaje que Soporte_Cristal; el constructor lo cambia por el entero al restaurar el soporte "
           "(C13.01); esquirlas hasta 0,42 del origen, sobre el suelo del nicho")
    return p


# ================================================================ Piezas

for (nombre, cx, cz, R, top) in GRADAS:
    sello_grada(nombre, R, {"Sello_Grada_1": 101, "Sello_Grada_2": 113, "Sello_Grada_3": 127}[nombre])
    encaje(f"{nombre}: cuña de 45° centrada en −z (de −112,5° a −67,5° desde +x); origen en el centro del círculo a la cota de su cara "
           f"de abajo: ({cx:+.2f}, {top - GRADA_ALTO:+.2f}, {cz:+.2f}) del mundo; cara de arriba a {GRADA_ALTO:.2f} local ({top:.2f} en el mundo); "
           f"radio {R:.2f}, interior {R - GRADA_ANCHO:.2f}; giros 0°, 45°… 315° (+ el de semilla de la grada)")
sello_disco()
sello_glifo()
zona_segura()
zona_glifo()
peana_farol()
nicho("Nicho_Soporte_A", 701, "A")
nicho("Nicho_Soporte_B", 717, "B")
nicho("Nicho_Soporte_C", 733, "C")
soporte_cristal()
soporte_cristal_roto()


# ================================================================ Montajes (vistas previas y comparación en la pintura)
#
# (pieza, (x, y, z), giro): coordenadas de Unity. Los de «MUNDO» van en su sitio de la escena; los demás, juntos
# alrededor del origen para la vista previa.

def _montaje_sello(gradas=(1, 2, 3), disco=True):
    out = []
    semillas = {1: 0.0, 2: 7.0, 3: -6.0}
    for k in gradas:
        nombre, cx, cz, R, top = GRADAS[k - 1]
        for i in range(8):
            out.append((nombre, (cx, top - GRADA_ALTO, cz), i * 45.0 + semillas[k]))
    if disco:
        out.append(("Sello_Disco", DISCO, 0.0))
        out.append(("Sello_Glifo", (DISCO[0], DISCO[1] + DISCO_LOSA_ALTO - 0.02, DISCO[2]), 0.0))
    return out


ZONA_SE = (6.84, 0.0, -3.57)


def _montaje_zona(c=(0.0, 0.0, 0.0), faroles=True):
    out = [("Zona_Segura", c, 0.0), ("Zona_Segura_Glifo", (c[0], c[1] + ZONA_LOSA - 0.01, c[2]), 0.0)]
    for sx in (-1, 1):
        for sz in (-1, 1):
            q = (c[0] + sx * FAROL_DIAG, c[1], c[2] + sz * FAROL_DIAG)
            out.append(("Peana_Farol", q, 0.0))
            if faroles:
                out.append(("Farol", (q[0], q[1] + PEANA_ALTO, q[2]), 0.0))
                out.append(("Farol_Vidrio", (q[0], q[1] + PEANA_ALTO, q[2]), 0.0))
    return out


MONTAJES = {
    "Nicho_Soporte_A": [("Nicho_Soporte_A", (0, 0, 0), 0.0), ("Soporte_Cristal", (0, NICHO_SUELO + NICHO_DADO, NICHO_CRISTAL_Z), 0.0)],
    "Nicho_Soporte_B": [("Nicho_Soporte_B", (0, 0, 0), 0.0), ("Soporte_Cristal", (0, NICHO_SUELO + NICHO_DADO, NICHO_CRISTAL_Z), 0.0)],
    "Nicho_Soporte_C": [("Nicho_Soporte_C", (0, 0, 0), 0.0), ("Soporte_Cristal_Roto", (0, NICHO_SUELO, 0.0), 0.0)],
    "Sello": _montaje_sello(),
    "Sello_Grada_1": _montaje_sello((1,), False),
    "Sello_Grada_2": _montaje_sello((2,), False),
    "Sello_Grada_3": _montaje_sello((3,), False),
    "Cuna_Grada_1": [("Sello_Grada_1", (0, 0, 0), 0.0)],
    "Sello_Disco": [("Sello_Disco", (0, 0, 0), 0.0), ("Sello_Glifo", (0, DISCO_LOSA_ALTO - 0.02, 0), 0.0)],
    "Sello_Glifo": [("Sello_Glifo", (0, 0, 0), 0.0)],
    "Zona_Segura": _montaje_zona(),
    "Zona_Segura_Glifo": [("Zona_Segura_Glifo", (0, 0, 0), 0.0)],
    "Peana_Farol": [("Peana_Farol", (0, 0, 0), 0.0), ("Farol", (0, PEANA_ALTO, 0), 0.0), ("Farol_Vidrio", (0, PEANA_ALTO, 0), 0.0)],
    "Soporte_Cristal": [("Soporte_Cristal", (0, 0, 0), 0.0)],
    "Soporte_Cristal_Roto": [("Soporte_Cristal_Roto", (0, 0, 0), 0.0)],
}
MONTAJES_MUNDO = {
    "Montaje_Sello": _montaje_sello(),
    "Montaje_Grada_1": _montaje_sello((1,), False),
    "Montaje_Grada_2": _montaje_sello((2,), False),
    "Montaje_Grada_3": _montaje_sello((3,), False),
    "Montaje_Zona": _montaje_zona(ZONA_SE),
}

# termina_corazon solo exporta (los argumentos de vistas son de este kit).
args_vistas = list(argv[2:])
del argv[2:]
termina_corazon(collection_name="CorazonSello", view="sur", fondo=FONDO_ARENA)

import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def _importa_faroles():
    """Farol y Farol_Vidrio del kit «anillo» (solo lectura), para ver las zonas y las peanas con sus faroles."""
    ruta = os.path.join(RAIZ_REPO, "Art/CorazonBlanco/region/fbx/Corazon_Anillo.fbx")
    if not os.path.exists(ruta):
        return {}
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=ruta)
    nuevos = [o for o in bpy.data.objects if o not in antes]
    out = {}
    for o in nuevos:
        if o.type == "MESH" and o.name in ("Farol", "Farol_Vidrio"):
            out[o.name] = o
        o.hide_render = True
        o.hide_viewport = True
    for o in nuevos:
        if o.type != "MESH":
            continue
        # Las claves que ya están en este kit se cambian por las suyas (así lo emisivo se enciende en la vista).
        for i, m in enumerate(o.data.materials):
            base = m.name.split(".")[0] if m else ""
            if base in MATERIALS and base in bpy.data.materials:
                o.data.materials[i] = bpy.data.materials[base]
    return out


def _coloca(miembros, fuentes):
    """Duplicados enlazados de las piezas, cada uno en su sitio (posición de Unity y giro), como vista_pintura.py."""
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


def _exporta_mundo(ruta, fuentes):
    """FBX de comprobación: cada montaje del MUNDO unido en un objeto (en coordenadas del mundo, origen en el del
    anillo) para vista_pintura.py. Va a la carpeta temporal: no es del juego."""
    hechos = []
    for nombre, miembros in MONTAJES_MUNDO.items():
        dups = []
        for (pieza, pos, giro) in miembros:
            o = fuentes.get(pieza)
            if o is None:
                continue
            d = bpy.data.objects.new(nombre + "_p", o.data.copy())
            bpy.context.scene.collection.objects.link(d)
            _t, rot, esc = o.matrix_world.decompose()
            d.matrix_world = Matrix.Translation(U(*pos)) @ Matrix.Rotation(-math.radians(giro), 4, "Z") @ rot.to_matrix().to_4x4() @ Matrix.Diagonal(esc.to_4d())
            dups.append(d)
        if not dups:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for d in dups:
            d.hide_viewport = False
            d.select_set(True)
        bpy.context.view_layer.objects.active = dups[0]
        bpy.ops.object.join()
        j = bpy.context.view_layer.objects.active
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        j.name = nombre
        j.data.name = nombre
        hechos.append(j)
    bpy.ops.object.select_all(action="DESELECT")
    for j in hechos:
        j.select_set(True)
    bpy.ops.export_scene.fbx(filepath=ruta, use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE",
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True, bake_anim=False)
    print(f"[montajes] {ruta}: {', '.join(j.name for j in hechos)}")


fuentes = {o.name: o for o in bpy.data.collections["CorazonSello"].objects}
fuentes.update(_importa_faroles())
if args_vistas and args_vistas[0] not in ("", "-"):
    patron = args_vistas[0]
    pedidos = [n for n in (args_vistas[1].split(",") if len(args_vistas) > 1 and args_vistas[1] not in ("", "-") else MONTAJES) if n]
    vistas = (args_vistas[2] if len(args_vistas) > 2 else "sur").split(",")
    for n in pedidos:
        dups = _coloca(MONTAJES[n], fuentes)
        for v in vistas:
            ruta = patron.replace("{pieza}", n).replace("{vista}", v)
            _render(dups, v, ruta, FONDO_ARENA)
            print(f"[vista] {ruta}")
        for d in dups:
            bpy.data.objects.remove(d, do_unlink=True)
if len(args_vistas) > 3 and args_vistas[3] not in ("", "-"):
    _exporta_mundo(args_vistas[3], fuentes)
