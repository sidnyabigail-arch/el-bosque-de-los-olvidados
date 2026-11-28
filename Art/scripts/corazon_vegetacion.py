"""Kit «vegetación» del Corazón Blanco (El bosque de los olvidados) → Corazon_Vegetacion.fbx.

Catálogo: §8.5 de Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md (sitios en §4.8 y §4.9). Referencia: la pintura
Art/Regions/conceptos-v1/07-corazon-blanco-v2.png y sus recortes de Art/CorazonBlanco/region/referencia/
(det-arbol-bosque-este/oeste, det-bosque-fondo, det-matas, det-lavanda, det-margaritas, det-rocas-musgo, det-roca-gris,
det-med-nenufares-a/b, det-remanso, det-cascadas-bajas).

    ~/blender/blender --background --factory-startup --python Art/scripts/corazon_vegetacion.py -- \
        Art/CorazonBlanco/region/vegetacion_v2.blend Art/CorazonBlanco/region/fbx/Corazon_Vegetacion.fbx \
        "Art/CorazonBlanco/region/vistas/{pieza}_{vista}.png" "Arbol_Bosque_A,Mata_A" sur,iso

Piezas (23): Arbol_Bosque_A/B/C, Arbol_Fondo_A/B, Mata_A/B, Lavanda_A/B, Margaritas_A/B, Hierba_Flores_A/B,
Musgo_Cojin_A/B, Roca_Musgo_A/B/C, Roca_Gris_A/B, Piedra_Pasadera_A/B y Nenufares.

Origen de cada pieza en el centro de su apoyo, a y = 0: árboles, matas, flores y rocas en el suelo (las rocas bajan
hasta y ≈ −0,25, hundidas); piedras pasaderas y nenúfares a ras del agua. Rectas en sus ejes; el giro lo pone el
constructor («al azar (semilla)» en el catálogo). Sin UV.

LAS MEDIDAS DE LOS ÁRBOLES SALEN DE LA PINTURA, NO DEL CATÁLOGO. Con la cámara de la pintura (§1), el árbol grande del
oeste (E57, origen en el píxel 132, 690 a −0,40) tiene la copa entre ~3,2 y ~5,3 m y 5–5,6 m de ancho, el tronco de
1,2–1,3 m y las raíces abiertas 3,4 m. El «alto pintado 9,5» del inventario sumaba el árbol que tiene detrás (su pie
está en la fila 385). El del este, puesto en el píxel del plano (1429, 881), lleva la copa de ~4,4 a ~6,9 m. Así:
- `Arbol_Bosque_A` es el del oeste (copa 4,9 × 4,8 m de 3,36 a 5,63 m);
- `Arbol_Bosque_B`, el del este (copa 5,7 × 4,6 m de 4,42 a 6,77 m; tronco más alto);
- `Arbol_Bosque_C`, el más grande, para la primera fila de atrás (copa 6,1 × 5,8 m de 4,23 a 7,68 m).
Las copas del fondo de la pintura (det-bosque-fondo) son parasoles de 6,5–7,5 m: `Arbol_Fondo_A` (8,7 × 6,1, copa de
3,02 a 6,90) y `Arbol_Fondo_B` (9,7 × 4,3, alargada, copa de 3,17 a 7,02). Todas caben en las cajas de copa que usa el
constructor (`CArboles`, SandboxBuilder.CorazonPlano.cs), que no cambian.

RONDA 3 (2026-11-25): LAS COPAS. La copa pintada no es una mancha ni un montón de placas: son pisos anchos y bajos que
se montan unos en otros, y cada piso es una cúpula de HOJAS PALMEADAS (manos de cinco o seis dedos romos, de 0,5–0,6 m)
en dos capas, claras sobre oscuras, con el tono subiendo poco a poco de abajo arriba. Lo hace `cupula` (ver «Copas en
cúpulas de hojas palmeadas»); `masa`, `racimo` y `hoja_estrella` siguen aquí porque las usan las matas, que no cambian.
OJO: las copas se juzgan con `Art/scripts/corazon_bosque_vistas.py` (cámara de la pintura y de juego, tinta y contorno
del juego), no con la vista previa de este kit: parte de las caras lleva las normales hacia abajo a propósito (el juego
las pinta en su tono de sombra) y Workbench las saca más oscuras de lo que son.

(`vegetacion_v1.blend` es la escena de las rondas 1 y 2 y se conserva; desde la ronda 3 se escribe `vegetacion_v2.blend`.)

Solo para revisar: VEG_SOLO="Arbol_Bosque_A,Mata" construye solo esas piezas (el .blend y el FBX tienen que ir a una
carpeta temporal); VEG_SIN_HOJAS=1 deja los árboles sin hojas, con cada piso en bulto y sus tintas (la fase de
estructura), para mirar tronco, ramas y reparto de pisos.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from corazon_base import *  # noqa: E402,F401,F403
from corazon_base import _vista_previa  # noqa: E402

SOLO = [s for s in os.environ.get("VEG_SOLO", "").split(",") if s]
SIN_HOJAS = bool(os.environ.get("VEG_SIN_HOJAS"))
if SOLO and any("CorazonBlanco" in os.path.abspath(a) for a in argv[:2]):
    raise SystemExit("Con VEG_SOLO el .blend y el FBX van a una carpeta temporal, no a Art/CorazonBlanco")


def quiero(nombre):
    return not SOLO or any(nombre.startswith(s) for s in SOLO)


# ================================================================ Materiales
#
# De la región (§5): HojaBosque, HojaBosqueClara, CortezaParda, Musgo, Lavanda, FlorBlanca, FlorCentro, PiedraOscura.
# «Roca» y «RocaGris» ya están en la tabla del constructor (SandboxBuilder.CorazonKit.cs) pero no en corazon_base: se
# declaran aquí. Las nuevas, con el color medido en la pintura (k-medias sobre copas, tallos y flores):

NUEVOS = {
    "HojaBosqueMedia": ((84, 104, 100), "", True, "Hoja de las copas a media luz: el tono más común del bosque pintado"),
    "HojaBosqueSombra": ((30, 40, 46), "", False, "Núcleo cerrado de las masas de hojas: lo que se ve entre los racimos"),
    "HojaPlanta": ((88, 120, 72), "", True, "Tallos, hojas de lavanda y margaritas, briznas de hierba"),
    "LavandaClara": ((196, 168, 228), "", True, "Puntas y luces de las espigas de lavanda"),
    "FlorAmarilla": ((236, 202, 92), "", True, "Florecillas amarillas de la hierba"),
    "Nenufar": ((140, 158, 82), "", True, "Hojas de nenúfar, a ras del agua"),
    "Roca": ((90, 80, 95), "", False, "Peñas lila oscuro de las orillas (ya en la tabla del constructor)"),
    "RocaGris": ((120, 124, 136), "", False, "Peñas gris azulado del este (ya en la tabla del constructor)"),
}
for _k, _v in NUEVOS.items():
    INFO_MATERIAL.setdefault(_k, _v)
    MATERIALS[_k] = _vista_previa(_v[0], _v[1])
INFO_MATERIAL.setdefault("FlorCentro", ((225, 140, 55), "", False, "Botón anaranjado de las margaritas (añadida por el kit «sello»)"))
MATERIALS.setdefault("FlorCentro", _vista_previa(*INFO_MATERIAL["FlorCentro"][:2]))

CORTEZA = "CortezaParda"
SOMBRA, OSCURA, MEDIA, CLARA = "HojaBosqueSombra", "HojaBosque", "HojaBosqueMedia", "HojaBosqueClara"
PLANTA = "HojaPlanta"
ARR = Vector((0.0, 1.0, 0.0))
ABAJO = Vector((0.0, -1.0, 0.0))


# ================================================================ Ayudas
#
# `girar`, `marco`, `Azar`, `malla_colores`, `flor`, `tallo`, `hoja_larga` y `faldas` vienen de
# sumergida_naturaleza.py (que las tomó de jardin_flores.py); aquel kit no se puede importar porque se ejecuta entero.


def girar(v, eje, grados):
    v, k = Vector(v), Vector(eje).normalized()
    a = math.radians(grados)
    return v * math.cos(a) + k.cross(v) * math.sin(a) + k * (k.dot(v) * (1.0 - math.cos(a)))


def marco(normal, punta=(0.0, 1.0, 0.0)):
    """Base de una lámina: (normal, punta, lado)."""
    n = Vector(normal).normalized()
    t = Vector(punta)
    t = t - n * t.dot(n)
    t = t.normalized() if t.length > 1e-6 else n.orthogonal().normalized()
    return n, t, n.cross(t)


class Azar:
    def __init__(self, semilla):
        self._r = random.Random(semilla)

    def u(self, a=0.0, b=1.0):
        return a + (b - a) * self._r.random()

    def prob(self, p):
        return self._r.random() < p

    def peso(self, pares):
        x = self._r.random() * sum(w for _, w in pares)
        for m, w in pares:
            x -= w
            if x <= 0.0:
                return m
        return pares[-1][0]


def cara_hacia(p, verts, caras, mat, luz_dir, nc=None, nup=0.0):
    """Malla de láminas con cada cara ordenada para mirar hacia `luz_dir` (la normal con la que se ilumina): así la vista
    previa no la deja negra. `nc` = centro de las normales «de bola» (por defecto, muy lejos detrás: normal plana)."""
    # El orden se decide en ejes de Blender: U() refleja un eje y daría las caras al revés.
    B = [U(*p.T(v)) for v in verts]
    L = Vector(luz_dir)
    Lb = (U(*p.T(tuple(L))) - U(*p.T((0.0, 0.0, 0.0))))
    orden = []
    for cara in caras:
        n = (B[cara[1]] - B[cara[0]]).cross(B[cara[2]] - B[cara[0]])
        orden.append(list(cara) if n.dot(Lb) >= 0.0 else list(reversed(cara)))
    if nc is None:
        c = sum((Vector(v) for v in verts), Vector()) / len(verts)
        nc = tuple(c - L.normalized() * 1000.0)
    p.mesh(verts, orden, mat, recalc=False, normal_center=nc, normal_up=nup)


def malla_colores(p, verts, caras, nc=None, nup=0.0):
    """Malla con un material por cara: `caras` es una lista de (índices, material)."""
    por_material = {}
    for indices, mat in caras:
        por_material.setdefault(mat, []).append(indices)
    for mat, lista in por_material.items():
        usados = sorted({i for cara in lista for i in cara})
        nuevo = {viejo: k for k, viejo in enumerate(usados)}
        p.mesh([verts[i] for i in usados], [[nuevo[i] for i in cara] for cara in lista], mat,
               normal_center=nc, normal_up=nup, recalc=False)


def tallo(p, a, b, r0, r1, mat=PLANTA, lados=3):
    """Tallo recto: prisma abierto de `lados` caras (el material de planta se dibuja por las dos)."""
    a, b = Vector(a), Vector(b)
    eje = (b - a)
    if eje.length < 1e-6:
        return
    eje.normalize()
    u = eje.orthogonal().normalized()
    v = eje.cross(u)
    verts = []
    for (c, r) in ((a, r0), (b, r1)):
        for i in range(lados):
            ang = 2.0 * math.pi * i / lados
            verts.append(tuple(c + (u * math.cos(ang) + v * math.sin(ang)) * r))
    p.mesh(verts, [[i, (i + 1) % lados, lados + (i + 1) % lados, lados + i] for i in range(lados)], mat, smooth=True)


def hoja_larga(p, base, direccion, largo, ancho, caida, mat, nc=None, nup=0.0, tramos=2):
    """Hoja larga que sale de `base` hacia `direccion` y se arquea hacia abajo. Triángulos: 2 · tramos − 1."""
    b = Vector(base)
    d = Vector(direccion).normalized()
    lado = d.cross(ARR)
    lado = lado.normalized() if lado.length > 1e-4 else Vector((1.0, 0.0, 0.0))
    verts, caras = [], []
    for k in range(tramos):
        s = k / tramos
        centro = b + d * (largo * s) - ARR * (caida * largo * s * s)
        w = ancho * 0.5 * (0.5 + 0.5 * min(1.0, s / 0.4)) * (1.0 if s < 0.55 else 1.0 - 0.5 * (s - 0.55) / 0.45)
        verts += [tuple(centro - lado * w), tuple(centro + lado * w)]
    verts.append(tuple(b + d * largo - ARR * (caida * largo)))
    for k in range(tramos - 1):
        caras.append([2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2])
    caras.append([2 * (tramos - 1), 2 * (tramos - 1) + 1, 2 * tramos])
    cara_hacia(p, verts, caras, mat, (d + ARR * 0.8).normalized(), nc=nc, nup=nup)


def flor(p, centro, normal, radio, mat, mat_centro, rng, petalos=6, giro=0.0, ancho=1.0, copa=0.12, nup=0.3):
    """Margarita: `petalos` pétalos de punta redondeada y un botón abultado en el centro. Triángulos: 5 por pétalo + 6."""
    n, t, s = marco(normal)
    c = Vector(centro)
    nc = tuple(c - n * (radio * 1.3))
    medio = math.pi / petalos
    borde = []
    for i in range(petalos):
        a = giro + 2.0 * medio * i
        largo = radio * rng.u(0.86, 1.06)
        k = medio * ancho
        for (r, da) in ((0.30, -medio), (0.72, -0.80 * k), (0.97, -0.34 * k), (0.97, 0.34 * k), (0.72, 0.80 * k)):
            rr = r * (radio if r < 0.5 else largo)
            d = s * math.cos(a + da) + t * math.sin(a + da)
            borde.append(tuple(c + d * rr + n * (copa * radio * r * r)))
    m = len(borde)
    cara_hacia(p, [tuple(c - n * (0.02 * radio))] + borde, [[0, 1 + j, 1 + (j + 1) % m] for j in range(m)], mat, n, nc=nc, nup=nup)
    aro = []
    for j in range(6):
        a = giro + j * math.pi / 3.0
        aro.append(tuple(c + (s * math.cos(a) + t * math.sin(a)) * (0.24 * radio) + n * (0.03 * radio)))
    cara_hacia(p, aro + [tuple(c + n * (0.16 * radio))], [[6, j, (j + 1) % 6] for j in range(6)], mat_centro, n, nc=nc, nup=nup)


def faldas(p, abajo, arriba, radio, color, rng, puntas=5, paso=0.07, caida=0.85, valle=0.8, bulto=0.14, remate=True, perfil=None):
    """Espiga de flores: pisos de florecillas apilados de `abajo` a `arriba`; cada piso es una falda en estrella de
    `puntas` pétalos que cae hacia fuera y tapa el arranque del de debajo. `color(t, rng)` da el material (t = 0 abajo).
    Triángulos: 2 · puntas por piso (+ `puntas` del remate)."""
    perfil = perfil or (lambda t: (0.82 + 0.18 * min(1.0, t / 0.2)) * (1.0 - 0.6 * t ** 1.5))
    abajo, arriba = Vector(abajo), Vector(arriba)
    eje = arriba - abajo
    largo = eje.length
    eje = eje / largo
    u = eje.orthogonal().normalized()
    v = eje.cross(u)
    pisos = max(3, int(round(largo / paso)))
    dz = largo / pisos
    giro = rng.u(0.0, 2.0 * math.pi)
    nc = tuple(abajo + eje * (largo * 0.3))
    verts, caras = [], []
    for k in range(pisos):
        t = k / (pisos - 1)
        r = radio * perfil(t)
        cima = len(verts)
        verts.append(tuple(abajo + eje * (dz * (k + 0.8))))
        fase = giro + (math.pi / puntas) * (k % 2)
        colores = [color(t + rng.u(-0.06, 0.06), rng) for _ in range(puntas)]
        for i in range(puntas):
            a = fase + 2.0 * math.pi * i / puntas
            for (da, rr, h) in ((-math.pi / puntas, r * valle, 0.14), (0.0, r * rng.u(1.0 - bulto, 1.0 + bulto), rng.u(-0.12, 0.06))):
                d = u * math.cos(a + da) + v * math.sin(a + da)
                verts.append(tuple(abajo + eje * (dz * (k + 0.8 - caida + h)) + d * rr))
        for i in range(puntas):
            valle_i, punta_i = cima + 1 + 2 * i, cima + 2 + 2 * i
            valle_s = cima + 1 + 2 * ((i + 1) % puntas)
            caras.append(([cima, valle_i, punta_i], colores[i]))
            caras.append(([cima, punta_i, valle_s], colores[i]))
    if remate:
        r = radio * perfil(1.0) * 0.62
        base = len(verts)
        for i in range(puntas):
            a = giro + 2.0 * math.pi * i / puntas
            verts.append(tuple(abajo + eje * (largo - dz * 0.3) + (u * math.cos(a) + v * math.sin(a)) * r))
        verts.append(tuple(arriba + eje * (dz * 0.35)))
        mat = color(1.0, rng)
        for i in range(puntas):
            caras.append(([base + puntas, base + i, base + (i + 1) % puntas], mat))
    # Las faldas miran hacia fuera y arriba: cada cara se ordena con la normal de bola de la espiga.
    por_mat = {}
    for ind, m in caras:
        por_mat.setdefault(m, []).append(ind)
    for m, lista in por_mat.items():
        usados = sorted({i for c in lista for i in c})
        nuevo = {o: k for k, o in enumerate(usados)}
        vs = [verts[i] for i in usados]
        cs = [[nuevo[i] for i in c] for c in lista]
        # En ejes de Blender (U() refleja un eje): cada cara mira hacia fuera de la espiga y algo hacia arriba.
        B = [U(*p.T(q)) for q in vs]
        ncb = U(*p.T(nc))
        arriba_b = U(0.0, 1.0, 0.0)
        orden = []
        for c in cs:
            nn = (B[c[1]] - B[c[0]]).cross(B[c[2]] - B[c[0]])
            med = (B[c[0]] + B[c[1]] + B[c[2]]) / 3.0
            hacia = (med - ncb).normalized() + arriba_b * 0.3
            orden.append(c if nn.dot(hacia) >= 0.0 else list(reversed(c)))
        p.mesh(vs, orden, m, recalc=False, normal_center=nc, normal_up=0.25)


def cojin(p, centro, radios, semilla=0, relieve=0.22, lados=8, anillos=2, mat="Musgo", pendiente=(0.0, 0.0)):
    """Cojín de musgo: cúpula baja de contorno irregular con el borde hundido. Triángulos: lados · (2 · anillos − 1).
    De sumergida_naturaleza.py."""
    rng = random.Random(semilla * 53 + 11)
    rx, ry, rz = radios
    fase = rng.uniform(0.0, 2.0 * math.pi)
    angulos = [fase + 2.0 * math.pi * (i + rng.uniform(-0.22, 0.22)) / lados for i in range(lados)]
    bultos = [1.0 + relieve * rng.uniform(-1.0, 1.0) for _ in range(lados)]
    perfil = ((1.0, -0.6), (0.72, 0.5)) if anillos == 2 else ((1.0, -0.6), (0.9, 0.25), (0.55, 0.8))
    verts = []
    for (kr, ky) in perfil:
        for a, f in zip(angulos, bultos):
            x, z = rx * kr * f * math.cos(a), rz * kr * f * math.sin(a)
            verts.append((centro[0] + x, centro[1] + ry * ky + pendiente[0] * x + pendiente[1] * z, centro[2] + z))
    verts.append((centro[0], centro[1] + ry, centro[2]))
    n = lados
    caras = []
    for k in range(len(perfil) - 1):
        caras += [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for i in range(n)]
    arriba = (len(perfil) - 1) * n
    caras += [[arriba + i, arriba + (i + 1) % n, len(verts) - 1] for i in range(n)]
    dentro = U(*p.T((centro[0], centro[1] - ry, centro[2])))
    for f in p.mesh(verts, caras, mat, smooth=True, recalc=False):
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - dentro) < 0.0:
            f.normal_flip()
    return [(centro[0] + rx * f * math.cos(a), centro[2] + rz * f * math.sin(a)) for a, f in zip(angulos, bultos)]


# ================================================================ Hojas estrelladas y racimos
#
# La hoja de la pintura es una estrella de cinco lóbulos (dos cortos abajo, junto al rabillo). Abanico de diez puntos
# alrededor del centro: 10 triángulos. El centro queda algo levantado sobre las puntas (la hoja hace paraguas): de canto
# no es una raya.


def _estrella(largos=(1.0, 0.95, 0.8, 0.8, 0.95), hondo=0.56):
    pts = []
    for k in range(5):
        a = math.pi / 2 + 2 * math.pi * k / 5
        r = largos[k]
        pts.append((r * math.cos(a), r * math.sin(a)))
        a2 = a + math.pi / 5
        rh = hondo * (0.8 if k in (2,) else 1.0)
        pts.append((rh * math.cos(a2), rh * math.sin(a2)))
    return pts


ESTRELLA = _estrella()
ESTRELLA_ANCHA = _estrella((1.0, 0.97, 0.85, 0.85, 0.97), 0.6)


def hoja_estrella(p, en, normal, punta, tam, mat, luz, copa=0.16, forma=ESTRELLA):
    """Hoja estrellada: `en` es su centro, `normal` hacia dónde mira y `punta` hacia dónde apunta el lóbulo de arriba.
    `luz` es la normal con la que se ilumina entera (la de su masa): tono plano por hoja, como en la pintura."""
    n, t, s = marco(normal, punta)
    c = Vector(en)
    verts = [tuple(c + n * (copa * tam * 0.5))]
    for (u, v) in forma:
        r = math.hypot(u, v)
        verts.append(tuple(c + s * (u * tam) + t * (v * tam) - n * (copa * tam * r * 0.5)))
    m = len(forma)
    caras = [[0, 1 + j, 1 + (j + 1) % m] for j in range(m)]
    L = Vector(luz)
    # La cara mira hacia donde mira la hoja (si la luz va al revés, hacia la luz): la normal de sombreado es `luz`.
    hacia = n if n.dot(L) >= 0.0 else L
    cara_hacia(p, verts, caras, mat, hacia, nc=tuple(c - L.normalized() * 1000.0))


def racimo(p, c, cn, tam, mat, luz, rng, hojas=5, caida=14.0, forma=ESTRELLA, sale=0.46):
    """Racimo: `hojas` hojas estrelladas que salen de `c` en roseta, como las varillas de un paraguas abierto hacia
    `cn`, cada una algo vencida hacia fuera (`caida` grados) y a `sale` de su tamaño del centro. 10 triángulos por hoja."""
    cn = Vector(cn).normalized()
    t0 = cn.orthogonal().normalized()
    b0 = cn.cross(t0)
    g0 = rng.uniform(0.0, 2.0 * math.pi)
    c = Vector(c)
    for j in range(hojas):
        a = g0 + 2.0 * math.pi * j / hojas + rng.uniform(-0.15, 0.15)
        d = t0 * math.cos(a) + b0 * math.sin(a)
        cae = math.radians(caida + rng.uniform(-6.0, 8.0))
        nl = cn * math.cos(cae) + d * math.sin(cae)
        punta = d * math.cos(cae) - cn * math.sin(cae)
        k = tam * rng.uniform(0.9, 1.1)
        # Cada hoja algo más alta que la anterior: se montan unas sobre otras sin cortarse.
        en = c + punta * (sale * k) + cn * (0.012 * j)
        hoja_estrella(p, en, nl, punta, k, mat, luz, forma=forma)


def masa(p, centro, radios, semilla, racimos, tam, clara=0.35, nucleo=0.8, bajo=-0.5, relieve=0.16, hojas=(4, 6), arriba=0.35,
         oscura=0.3, caida=14.0, forma=ESTRELLA, sub=2, tonos=(CLARA, MEDIA, OSCURA), densidad=1.0):
    """Masa de la copa: núcleo oscuro cerrado y racimos repartidos por su contorno (espiral de Fibonacci de la cima a
    `bajo`), con el tono agrupado por racimo: `clara` es la parte de arriba que va clara; `oscura`, la de abajo que va
    oscura. `racimos` = cuántos, o None para sacarlos del área de la masa (unos 1,9 por m² con `densidad` 1)."""
    rx, ry, rz = radios
    rng = random.Random(semilla * 7919 + 13)
    cx, cy, cz = centro
    if racimos is None:
        area = math.pi * rx * rz * (1.0 + 0.5 * (1.0 - bajo)) + 2.0 * math.pi * 0.5 * (rx + rz) * ry * (1.0 - bajo) * 0.5
        racimos = max(4, int(round(area * 1.9 * densidad * (0.3 / tam) ** 2)))
    elipsoide(p, centro, (rx * nucleo, ry * nucleo, rz * nucleo), SOMBRA, semilla=semilla, relieve=relieve, subdiv=sub,
              frecuencia=1.7)
    if SIN_HOJAS:
        return
    desfase = Vector((semilla * 7.13, semilla * 3.71, semilla * 1.93))
    c_clara, c_media, c_oscura = tonos
    for i in range(racimos):
        # Más racimos arriba: en una masa aplanada la cima es casi toda la superficie que se ve.
        tt = ((i + 0.5) / racimos) ** 1.3
        y = 1.0 - tt * (1.0 - bajo)
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = i * 2.39996 + semilla * 1.7
        d = Vector((r * math.cos(a), y, r * math.sin(a)))
        k = (1.0 + relieve * noise.noise(d * 1.7 + desfase)) * rng.uniform(0.94, 1.02)
        en = Vector((cx + d.x * rx * k, cy + d.y * ry * k, cz + d.z * rz * k))
        nsup = Vector((d.x / rx, d.y / ry, d.z / rz)).normalized()
        cn = (nsup + ARR * arriba).normalized()
        sube = d.y + rng.uniform(-0.22, 0.22)
        if sube > 1.0 - 2.0 * clara:
            mat = c_clara if rng.random() < 0.78 else c_media
        elif sube < -1.0 + 2.0 * oscura:
            mat = c_oscura if rng.random() < 0.8 else c_media
        else:
            mat = c_media if rng.random() < 0.8 else c_oscura
        luz = (nsup * 0.55 + d * 0.45 + ARR * 0.3 + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * 0.14).normalized()
        n_h = rng.randint(*hojas) if d.y > -0.2 else max(3, hojas[0] - 1)
        racimo(p, en, cn, tam * rng.uniform(0.9, 1.1), mat, luz, rng, hojas=n_h, caida=caida + (14.0 if d.y < 0.0 else 0.0),
               forma=forma)
    return racimos


# ================================================================ Troncos trenzados
#
# El tronco pintado no es un cilindro con raíces pegadas: es un haz de fustes retorcidos. Cada fuste nace como raíz
# tendida sobre el musgo (punta hundida a 1,5–2 m del eje), entra en el pie, sube girando alrededor del eje y en la
# horquilla sigue como brazo hacia su masa. Así las raíces, los surcos del tronco y los brazos son una misma cosa, como
# en la pintura. Un núcleo liso tapa los huecos entre fustes.


def rama_curva(p, desde, hasta, r0, r1, comba=0.25, segmentos=5, tramos=3, mat=CORTEZA):
    """Rama de `desde` a `hasta` que sale con poca pendiente y se levanta al final."""
    a, b = Vector(desde), Vector(hasta)
    puntos, radios = [], []
    for k in range(tramos + 1):
        t = k / tramos
        q = a.lerp(b, t)
        q.y -= comba * math.sin(math.pi * t) * (b - a).length * 0.35
        puntos.append(tuple(q))
        radios.append(r0 + (r1 - r0) * t)
    p.sweep(puntos, radios, mat, segments=segmentos)


def fuste(p, az, largo, subida, alcance, horca, semilla, vuelta=1.0, rs=0.34, r_pie=0.31, r_tronco=0.25):
    """Un fuste: raíz con la punta hundida a `alcance` del eje, pie, vuelta de `vuelta` radianes alrededor del eje (a `rs`
    de él) hasta la horquilla (`horca`), y brazo hacia el rumbo `az` (grados desde +x hacia +z) que acaba a `largo` del
    eje y `subida` sobre la horquilla. Devuelve los dos puntos del brazo de los que cuelgan las ramas de las masas."""
    rng = random.Random(semilla)
    a_brazo = math.radians(az)
    a0 = a_brazo - vuelta
    d = rng.uniform(-0.35, 0.35)
    culebra = rng.choice((-1.0, 1.0)) * rng.uniform(0.1, 0.18)    # la raíz serpentea: un codo a cada lado
    lomo = rng.uniform(0.04, 0.12)

    def en(r, a, y):
        return (r * math.cos(a), y, r * math.sin(a))

    # Raíz, de la punta al pie: gruesa, tendida sobre el suelo (medio hundida), con un lomo y dos codos suaves, y
    # contrafuerte que sube por el tronco hasta 0,9 m.
    alcance *= 1.15
    pts = [en(alcance, a0 + d, -0.12),
           en(0.78 * alcance, a0 + d * 0.7 + culebra, 0.04),
           en(0.55 * alcance, a0 + d * 0.35 - culebra * 0.5, 0.1 + lomo),
           en(0.72, a0, 0.3),
           en(0.56, a0, 0.9)]
    radios = [0.05, 0.15, 0.23, 0.29, r_pie]
    for t in (0.33, 0.66, 1.0):
        y = 0.9 + (horca - 0.9) * t
        a = a0 + vuelta * t
        r = rs * (1.0 - 0.12 * t)
        pts.append((r * math.cos(a), y, r * math.sin(a)))
        radios.append(r_tronco * (1.0 - 0.08 * t))
    d1, d2 = math.radians(rng.uniform(-10, 10)), math.radians(rng.uniform(-14, 14))
    brazo = [((0.5 * math.cos(a_brazo), horca + 0.4, 0.5 * math.sin(a_brazo)), r_tronco * 0.85),
             ((0.62 * largo * math.cos(a_brazo + d1), horca + 0.62 * subida, 0.62 * largo * math.sin(a_brazo + d1)), r_tronco * 0.62),
             ((largo * math.cos(a_brazo + d2), horca + subida, largo * math.sin(a_brazo + d2)), r_tronco * 0.36)]
    for (q, r) in brazo:
        pts.append(q)
        radios.append(r)
    tubo(p, pts, radios, CORTEZA, pasos=3, segmentos=6)
    return [brazo[1][0], brazo[2][0]]


def raiz_suelta(p, az, alcance, semilla, r0=0.19):
    """Raíz menor entre dos fustes: contrafuerte bajo que sale del pie, serpentea por el suelo y se hunde."""
    rng = random.Random(semilla)
    a = math.radians(az)
    d = rng.uniform(-0.4, 0.4)
    c = rng.choice((-1.0, 1.0)) * rng.uniform(0.15, 0.3)
    tubo(p, [(0.4 * math.cos(a), 0.4, 0.4 * math.sin(a)), (0.62 * math.cos(a), 0.14, 0.62 * math.sin(a)),
             (0.55 * alcance * math.cos(a + d * 0.4 + c), 0.05, 0.55 * alcance * math.sin(a + d * 0.4 + c)),
             (0.8 * alcance * math.cos(a + d * 0.7 - c * 0.5), 0.02, 0.8 * alcance * math.sin(a + d * 0.7 - c * 0.5)),
             (alcance * math.cos(a + d), -0.12, alcance * math.sin(a + d))], [r0 * 1.2, r0, r0 * 0.7, r0 * 0.45, 0.025], CORTEZA,
         pasos=3, segmentos=6)


def caja_mats(p, mats):
    """Caja (en ejes de Unity) de las caras de la pieza con esos materiales."""
    idx = {p.mats.index(m) for m in mats if m in p.mats}
    vs = {v for f in p.bm.faces if f.material_index in idx for v in f.verts}
    if not vs:
        return None
    cos = [de_blender(v.co) for v in vs]
    return [min(c[i] for c in cos) for i in range(3)], [max(c[i] for c in cos) for i in range(3)]


def encaje_arbol(p, radio_tronco, alto_tronco):
    caja = caja_mats(p, (SOMBRA, OSCURA, MEDIA, CLARA))
    if caja is None:
        return
    lo, hi = caja
    encaje(f"{p.name}: radio del tronco {radio_tronco:.2f} (colisión de 0 a {alto_tronco:.1f}); arranque de la copa "
           f"{lo[1]:.2f}; caja de la copa x {lo[0]:.2f}…{hi[0]:.2f}  y {lo[1]:.2f}…{hi[1]:.2f}  z {lo[2]:.2f}…{hi[2]:.2f} "
           f"({hi[0] - lo[0]:.1f} × {hi[2] - lo[2]:.1f} × {hi[1] - lo[1]:.1f})")


# ================================================================ Copas en cúpulas de hojas palmeadas (ronda 3)
#
# Ronda 3 (2026-11-25). Las copas de las rondas 1 y 2 eran placas en estrella picudas (0,62 m en `Arbol_Bosque`, 1,4 m en
# `Arbol_Fondo`) con el tono elegido casi al azar por racimo y una normal plana por placa: desde la cámara de la pintura
# se leían como camuflaje de papel recortado. Respaldo en Art/CorazonBlanco/region/respaldo/*_ronda2.*.
#
# Medido en la pintura (árbol del oeste, 44,1 px por metro; rejilla de 0,25 m sobre la copa ampliada ×12):
#   · cada «racimo» es una hoja palmeada de cinco o seis lóbulos romos (paletas más anchas cerca de la punta que en el
#     arranque), de 0,45 a 0,60 m de punta a punta; cada lóbulo mide 0,15–0,22 m de largo y 0,11–0,15 de ancho;
#   · las copas del fondo tienen el mismo grano en píxeles (10–15 px a 34 px por metro): no hay hojas grandes lejos;
#   · cada masa es una cúpula: arriba verde amarillento (142, 152, 122), cuerpo verde azulado (80, 100, 98) y (56, 78, 86),
#     borde de abajo azul oscuro (46, 66, 76) y (32, 46, 58), y los huecos entre masas, casi negros (22, 30, 39);
#   · lejos del árbol blanco baja todo un escalón: claros (96, 116, 108), cuerpo (56, 81, 92), huecos (20, 28, 38).
#
# La cámara de la pintura mira en horizontal desde 53 m de altura y 144 m al sur (lente desplazada): ve las copas con unos
# 20° de picado; la de juego, con 35°. Así que cada masa se resuelve para verse desde 20° a 55° sobre el horizonte y por
# los cuatro lados:
#   1. `nucleo_cupula`: cuerpo cerrado y barato (64 triángulos) en franjas de tono, un escalón más oscuro que las hojas
#      que lleva encima, para que lo que asoma entre los lóbulos se lea como hoja en sombra y no como un agujero negro;
#   2. hojas palmeadas tendidas sobre la cúpula con densidad uniforme (`_reparto_cupula`), casi planas arriba y vueltas
#      hacia fuera en el borde, montadas a distinta altura para que no se corten;
#   3. el tono va POR LÓBULO según la altura de su punta dentro de la masa, con un ruido suave de un metro: cambia poco a
#      poco de arriba abajo, nunca hoja a hoja;
#   4. todas las hojas de una masa llevan las normales de la cúpula (salen de un punto bajo su centro): la masa se
#      sombrea como un volumen blando, con la raya de sombra en su ladera;
#   5. el faldón: una corona de hojas oscuras que cuelga bajo el borde con las normales hacia fuera y abajo; es lo que
#      separa una masa de la que tiene detrás (como en la ronda 4 del árbol blanco, corazon_flor.py);
#   6. lo que queda debajo de otra masa se oscurece un escalón y se aclara de hojas: son los huecos por donde se ven las
#      ramas; lo que queda dentro de otra masa no se pone.

# Contorno de un lóbulo, en radios de la hoja (r) y en medios pasos entre lóbulos (ancho): el valle entre dos lóbulos, el
# hombro (donde la paleta es más ancha) y la punta. La punta roma lleva dos puntos (cinco triángulos por lóbulo) y es la
# de los árboles que se ven de cerca: la cámara de juego enseña 9,5 m de alto, así que a 1080p un lóbulo de 16 cm mide
# 18 px y un pico, por obtuso que sea, se nota. La barata (un punto, cuatro triángulos) es para faldones y árboles de fondo.
# El valle queda a 0,42: con 0,36 y el centro oscuro la hoja parecía un engranaje; con 0,5, un trébol.
LOBULO_VALLE = 0.38
LOBULO_ROMO = ((0.84, 0.76), (1.0, 0.38))
LOBULO_PICO = ((0.9, 0.76), (1.0, 0.0))

# Las seis tintas de la hoja, de la más oscura a la más clara. El juego pinta cada clave en dos tonos, a la luz y en sombra
# (Dibujo.shader), así que con tres claves hay seis; una cara sale siempre en su tono de sombra, mire adonde mire el
# árbol, si sus normales apuntan hacia abajo. Medidas en la pintura (k-medias de las copas de los dos árboles grandes):
#   0 hoja oscura en sombra (32, 46, 58)    1 hoja oscura a la luz (46, 66, 76)     2 hoja media en sombra (56, 78, 86)
#   3 hoja media a la luz (80, 100, 98)     4 hoja clara en sombra (96, 116, 108)   5 hoja clara a la luz (142, 152, 122)
# y por debajo de todas, el azul de los huecos (22, 30, 39), que es el cuerpo de la masa (HojaBosqueSombra).
# Cada lóbulo toma su tinta por la altura de su punta dentro de la masa y lleva la punta una tinta más clara: el tono sube
# poco a poco de abajo arriba y cada hoja se lee como una mano de puntas claras. (Con solo tres tonos por altura salía
# un 21 % de amarillo puro donde la pintura tiene un 9 %, y un 6 % de verde azulado oscuro donde tiene un 17 %.)
TINTAS = ((OSCURA, True), (OSCURA, False), (MEDIA, True), (MEDIA, False), (CLARA, True), (CLARA, False))


def malla_cupula(p, verts, caras, tintas, nc, nc_sombra):
    """Láminas con una tinta por cara (índice de TINTAS, o una clave de material para ir con las normales de `nc`). Las
    caras «a la luz» llevan las normales de la cúpula de su masa (salen de `nc`); las «en sombra», normales que salen de
    `nc_sombra`, un punto muy por encima: apuntan hacia abajo y el juego las deja en su tono de sombra. Cada grupo lleva
    sus propios vértices y cada cara se ordena para mirar hacia donde mira la hoja (hacia fuera de `nc`)."""
    B = [U(*p.T(tuple(v))) for v in verts]
    c_luz = U(*p.T(tuple(nc)))
    c_sombra = U(*p.T(tuple(nc_sombra)))
    grupos = {}
    for cara, tinta in zip(caras, tintas):
        mat, sombra = (tinta, False) if isinstance(tinta, str) else TINTAS[tinta]
        grupos.setdefault((mat, sombra), []).append(cara)
    for (mat, sombra), lista in grupos.items():
        c = c_sombra if sombra else c_luz
        vs = {}
        for i in {i for cara in lista for i in cara}:
            bv = p.bm.verts.new(B[i])
            n = B[i] - c
            bv[p.nrm] = n.normalized() if n.length > 1e-6 else Vector((0.0, 0.0, 1.0))
            bv[p.has_nrm] = 1
            vs[i] = bv
        indice = p.slot(mat)
        for cara in lista:
            n = (B[cara[1]] - B[cara[0]]).cross(B[cara[2]] - B[cara[0]])
            medio = sum((B[i] for i in cara), Vector()) / len(cara)
            orden = list(cara) if n.dot(medio - c_luz) >= 0.0 else list(reversed(cara))
            try:
                f = p.bm.faces.new([vs[i] for i in orden])
            except ValueError:
                continue
            f.material_index = indice
            f.smooth = True


def hoja_palmeada(p, centro, normal, punta, radio, tono, nc, nc_sombra, rng, lobulos=5, copa=0.2, caida=0.3, corta=0.3, roma=True,
                  abre=270.0):
    """Hoja palmeada: una mano abierta de `lobulos` paletas de punta roma que salen de `centro` en un abanico de `abre`
    grados, de `radio` metros del centro a la punta del dedo de en medio. `normal` es hacia dónde mira su cara y `punta`,
    hacia dónde apunta ese dedo; los de los lados son hasta un `corta` más cortos y por detrás queda la muesca del
    rabillo (una roseta cerrada de lóbulos iguales se leía como un copo o un engranaje). Acucharada: el centro levantado
    (`copa`, en radios) y cada punta caída a su manera (`caida`); de canto no es una raya. `tono` es una clave de
    material (toda la hoja igual, con las normales de `nc`) o una función `tono(punto)` que da la tinta de ese punto
    (0–5, con decimales): se pide para el centro y para la punta de cada lóbulo; la punta sube a la tinta siguiente solo
    en la mitad alta de su escalón, así el paso de una tinta a otra se reparte dentro de la hoja. `nc` y `nc_sombra`, los
    centros de las normales de su cúpula (ver `malla_cupula`). `roma`: punta de dos puntos (cinco triángulos por lóbulo)
    o de uno (cuatro). Devuelve sus triángulos."""
    n, t, s = marco(normal, punta)
    c = Vector(centro)
    abre = math.radians(abre)
    paso = abre / lobulos
    medio = paso / 2.0
    (rh, ah), (rp, ap) = LOBULO_ROMO if roma else LOBULO_PICO
    por = 5 if roma else 4

    def en(r, ang, cae):
        z = copa * (1.0 - r * r) - cae * max(0.0, r - 0.4) ** 2 / 0.36
        return c + (t * math.cos(ang) + s * math.sin(ang)) * (r * radio) + n * (z * radio)

    verts = [c + n * (copa * radio)]
    puntas = []
    # Valles: uno a cada lado del abanico y uno entre cada dos dedos.
    valles = [len(verts) + k for k in range(lobulos + 1)]
    for k in range(lobulos + 1):
        ang = -abre / 2.0 + k * paso + (rng.uniform(-0.12, 0.12) * paso if 0 < k < lobulos else 0.0)
        verts.append(en(LOBULO_VALLE * rng.uniform(0.88, 1.08) * (0.8 if k in (0, lobulos) else 1.0), ang, caida * 0.6))
    dedos = []
    for i in range(lobulos):
        a = -abre / 2.0 + (i + 0.5) * paso + rng.uniform(-0.08, 0.08) * paso
        lejos = abs(a) / (abre / 2.0)
        largo = (1.0 - corta * lejos ** 1.5) * rng.uniform(0.9, 1.07)
        cae = caida * rng.uniform(0.6, 1.4)
        tuerce = rng.uniform(-0.12, 0.12) * medio
        b = len(verts)
        verts.append(en(rh * largo, a - ah * medio, cae))
        if roma:
            verts.append(en(rp * largo, a + tuerce - ap * medio, cae))
            verts.append(en(rp * largo * rng.uniform(0.94, 1.0), a + tuerce + ap * medio, cae))
        else:
            verts.append(en(rp * largo, a + tuerce, cae))
        verts.append(en(rh * largo, a + ah * medio, cae))
        dedos.append(b)
        puntas.append(c + (t * math.cos(a + tuerce) + s * math.sin(a + tuerce)) * (largo * radio))
    caras, tintas = [], []
    liso = isinstance(tono, str)
    tope = len(TINTAS) - 1

    def escalon(valor):
        return max(0, min(tope, int(valor)))

    t_centro = tono if liso else escalon(tono(c) - 0.3)
    # El dorso, cerrado de valle a valle: sin él queda una muesca fina hasta el centro que el contorno del juego marca
    # como un punto oscuro en cada hoja.
    caras.append([0, valles[-1], valles[0]])
    tintas.append(t_centro)
    for i in range(lobulos):
        v0, v1, b = valles[i], valles[i + 1], dedos[i]
        nivel = None if liso else tono(puntas[i])
        t_lobulo = tono if liso else escalon(nivel)
        t_punta = tono if liso else escalon(nivel + 0.5)
        if roma:
            h0, p0, p1, h1 = b, b + 1, b + 2, b + 3
            caras += [[0, v0, v1], [v0, h0, h1], [v0, h1, v1], [h0, p0, p1], [h0, p1, h1]]
            tintas += [t_centro, t_lobulo, t_lobulo, t_punta, t_punta]
        else:
            h0, p0, h1 = b, b + 1, b + 2
            caras += [[0, v0, v1], [v0, h0, h1], [v0, h1, v1], [h0, p0, h1]]
            tintas += [t_centro, t_lobulo, t_lobulo, t_punta]
    malla_cupula(p, verts, caras, tintas, nc, nc_sombra)
    return por * lobulos + 1


def _reparto_cupula(rx, ry, rz, y0, cobertura, radio, fase):
    """Direcciones (de la esfera unidad) repartidas con densidad uniforme sobre la mitad de arriba del elipsoide, de la
    cima hasta la altura `y0` (en semiejes): tantas como hojas de `radio` hacen falta para cubrirla `cobertura` veces. En
    un elipsoide aplanado casi toda el área está arriba: repartir por alturas iguales amontona las hojas en el borde."""
    a = 0.5 * (rx + rz)
    k = (ry / a) ** 2
    pasos = 240
    tope = math.sqrt(1.0 - y0 * y0)
    acum = [0.0]
    for j in range(pasos):
        r = (j + 0.5) / pasos * tope
        acum.append(acum[-1] + r * math.sqrt(1.0 + k * r * r / (1.0 - r * r)))
    area = 2.0 * math.pi * rx * rz * acum[-1] * tope / pasos
    cuantas = max(5, int(round(cobertura * area / (math.pi * radio * radio))))
    dirs = []
    j = 0
    for i in range(cuantas):
        objetivo = (i + 0.5) / cuantas * acum[-1]
        while acum[j + 1] < objetivo:
            j += 1
        rho = (j + (objetivo - acum[j]) / (acum[j + 1] - acum[j])) / pasos * tope
        ang = fase + i * 2.39996
        dirs.append(Vector((rho * math.cos(ang), math.sqrt(max(0.0, 1.0 - rho * rho)), rho * math.sin(ang))))
    return dirs


def _festones(semilla, fuerza=1.0):
    """Contorno de una masa en planta: ninguna cúpula pintada es una elipse; se mete y se sale por lados. Devuelve
    g(ángulo) ≤ 1 (la masa solo se encoge: la caja de la copa no crece)."""
    rng = random.Random(semilla * 911 + 5)
    f2, f3, f5 = (rng.uniform(0.0, 2.0 * math.pi) for _ in range(3))

    def cruda(a):
        return 1.0 + fuerza * (0.12 * math.sin(2.0 * a + f2) + 0.09 * math.sin(3.0 * a + f3) + 0.05 * math.sin(5.0 * a + f5))
    tope = max(cruda(2.0 * math.pi * k / 90.0) for k in range(90))
    return lambda a: cruda(a) / tope


def _dentro(q, otra, k=1.0):
    c, r = otra
    return ((q[0] - c[0]) / (r[0] * k)) ** 2 + ((q[1] - c[1]) / (r[1] * k)) ** 2 + ((q[2] - c[2]) / (r[2] * k)) ** 2 < 1.0


def _tapada(q, otras):
    """Cuánto queda el punto `q` debajo de otra masa (0 nada, 1 de lleno): es la sombra de un piso sobre el de abajo."""
    peor = 0.0
    for (c, r) in otras:
        sube = c[1] - q[1]
        if sube < 0.25 * r[1] or sube > 2.4:
            continue
        e = math.hypot((q[0] - c[0]) / r[0], (q[2] - c[2]) / r[2])
        if e < 1.0:
            peor = max(peor, min(1.0, (1.0 - e) / 0.4))
    return peor


def nucleo_cupula(p, centro, radios, semilla, tintas, nc_arriba, nc_sombra, nc_abajo, lados=8, k=0.74, relieve=0.14, bulto=False):
    """Cuerpo cerrado de una masa: cúpula baja con panza, lo que se ve entre las hojas. En la pintura eso es oscuro (casi
    la mitad de los píxeles de una copa son rendijas y huecos). La mitad de arriba va en tres franjas (borde, ladera y
    cima) con las tintas `tintas`, tres escalones por debajo de las hojas que llevan encima; la panza, en el azul casi
    negro de los huecos, de una cara. Con `bulto`, a tamaño completo y con las tintas de las hojas: la fase de estructura.
    8 · `lados` triángulos."""
    rx, ry, rz = radios
    cx, cy, cz = centro
    rng = random.Random(semilla * 53 + 7)
    desfase = Vector((semilla * 7.13, semilla * 3.71, semilla * 1.93))
    feston = _festones(semilla)
    if bulto:
        k = 1.0
    fase = rng.uniform(0.0, 2.0 * math.pi)
    angulos = [fase + 2.0 * math.pi * (i + rng.uniform(-0.18, 0.18)) / lados for i in range(lados)]

    def anillo(y, encoge=1.0):
        r = math.sqrt(max(0.0, 1.0 - y * y))
        out = []
        for a in angulos:
            d = Vector((r * math.cos(a), y, r * math.sin(a)))
            kk = k * (1.0 + relieve * noise.noise(d * 1.7 + desfase))
            g = kk * feston(a) * encoge
            out.append(Vector((cx + d.x * rx * g, cy + d.y * ry * kk, cz + d.z * rz * g)))
        return out

    def punto(y):
        d = Vector((0.0, y, 0.0))
        kk = k * (1.0 + relieve * noise.noise(d * 1.7 + desfase))
        return Vector((cx, cy + y * ry * kk, cz))

    n = lados
    # Mitad de arriba: borde, ladera y cima.
    alturas = [-0.02, 0.42, 0.8]
    verts = []
    for y in alturas:
        verts += anillo(y, 0.9 if y < 0.0 else 1.0)
    verts.append(punto(0.97))
    caras, mats = [], []
    for j in range(2):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            caras += [[a, b, b + n], [a, b + n, a + n]]
            mats += [tintas[j]] * 2
    for i in range(n):
        caras.append([2 * n + i, 2 * n + (i + 1) % n, len(verts) - 1])
        mats.append(tintas[2])
    malla_cupula(p, verts, caras, mats, nc_arriba, nc_sombra)
    # Mitad de abajo: panza, con las caras hacia fuera (el azul de los huecos es de una sola cara en el juego).
    verts = anillo(-0.02, 0.9) + anillo(-0.42, 0.66) + [punto(-0.58)]
    caras = []
    for i in range(n):
        a, b = i, (i + 1) % n
        caras += [[a, b, b + n], [a, b + n, a + n], [n + a, n + b, 2 * n]]
    B = [U(*p.T(tuple(v))) for v in verts]
    medio = U(*p.T((cx, cy, cz)))
    c = U(*p.T(tuple(nc_abajo)))
    vs = []
    for co in B:
        bv = p.bm.verts.new(co)
        nn = co - c
        bv[p.nrm] = nn.normalized() if nn.length > 1e-6 else Vector((0.0, 0.0, -1.0))
        bv[p.has_nrm] = 1
        vs.append(bv)
    indice = p.slot(SOMBRA)
    for cara in caras:
        nn = (B[cara[1]] - B[cara[0]]).cross(B[cara[2]] - B[cara[0]])
        m = sum((B[i] for i in cara), Vector()) / len(cara)
        orden = list(cara) if nn.dot(m - medio) >= 0.0 else list(reversed(cara))
        try:
            f = p.bm.faces.new([vs[i] for i in orden])
        except ValueError:
            continue
        f.material_index = indice
        f.smooth = True
    return 8 * n


def cupula(p, centro, radios, semilla, radio, luz, otras=(), cobertura=1.05, lobulos=(5, 6, 6, 5), faldon=4, debajo=3,
           relieve=0.14, lados=8, tapa=1.6, roma=True, dentro=0.8, faldon_paso=1.7):
    """Una masa de la copa: `nucleo_cupula` cubierto de hojas palmeadas de `radio` metros (del centro a la punta).
    `luz` (0–1) es cuánta luz le llega: 0 en las masas bajas o lejanas (del azul oscuro en el borde al verde azulado
    arriba) y 1 en la cresta (del verde azulado al verde amarillento). `otras`, las demás masas del árbol [(centro,
    semiejes)], para no poner hojas dentro de ellas y oscurecer lo que les queda debajo (`tapa` tintas); `faldon`, los
    lóbulos de las hojas que cuelgan bajo el borde (0 = sin faldón); `debajo`, cuántas hojas oscuras miran al suelo (se
    ven a pie, desde debajo de la copa); `roma`, hojas de punta redonda (cinco triángulos por lóbulo) o baratas;
    `dentro`, la cobertura de la capa de hojas de dentro (0 = sin ella); `faldon_paso`, cada cuántos radios de hoja cuelga
    una del faldón. Devuelve (hojas de arriba, del faldón, de debajo, triángulos); las de dentro cuentan con las de arriba."""
    rx, ry, rz = radios
    cx, cy, cz = centro
    rng = random.Random(semilla * 7919 + 13)
    desfase = Vector((semilla * 7.13, semilla * 3.71, semilla * 1.93))
    feston = _festones(semilla)
    ancho = 0.5 * (rx + rz)
    # Tinta del borde y de la cima de esta masa (ver TINTAS): entre una y otra sube con la altura.
    t_borde, t_cima = 2.0 + 1.2 * luz, 3.1 + 2.9 * luz
    # Centros de las normales. A la luz: un punto a un radio por debajo del centro (la cima mira al cielo y el borde, 45°
    # hacia fuera). Las dos cámaras miran al norte y la luz del cielo viene del norte: ven siempre la ladera que la luz no
    # alumbra de lleno. Con las normales del elipsoide (horizontales en el borde) esa ladera entera quedaba en sombra y la
    # copa, negra; con 45° el borde se queda a dos tercios de luz y la masa se sombrea como un volumen blando.
    # En sombra: un punto muy por encima (las normales apuntan hacia abajo y algo hacia fuera).
    # Del borde para abajo (faldón y panza): un punto sobre el centro (miran hacia fuera y abajo).
    nc_arriba = (cx, cy - 1.0 * ancho, cz)
    nc_sombra = (cx, cy + 2.5 * max(rx, rz), cz)
    nc_abajo = (cx, cy + 0.8 * ancho, cz)

    def tinta_a(v, corre=0.0):
        return t_borde + (t_cima - t_borde) * max(0.0, min(1.0, v)) ** 0.85 + corre

    if SIN_HOJAS:
        cuerpo = [max(0, min(5, int(round(tinta_a(v))))) for v in (0.15, 0.6, 0.95)]
    else:
        # Bajo las hojas, siempre la tinta más oscura: en la pintura las rendijas entre hojas son azul oscuro también en
        # las masas que más luz reciben (percentil 15 de sus filas: (24–33, 36–49, 42–58)).
        cuerpo = [0, 0, 0]
    tris = nucleo_cupula(p, centro, radios, semilla, cuerpo, nc_arriba, nc_sombra, nc_abajo, lados=lados, relieve=relieve, bulto=SIN_HOJAS)
    if SIN_HOJAS:
        return (0, 0, 0, tris)

    def sobre(d, k=1.0):
        kk = k * (1.0 + relieve * noise.noise(d * 1.7 + desfase))
        g = kk * feston(math.atan2(d.z, d.x))
        return Vector((cx + d.x * rx * g, cy + d.y * ry * kk, cz + d.z * rz * g))

    def tono_en(pos, tap):
        """Tinta por altura dentro de la masa, con un ruido suave de un metro (la raya entre dos tintas ondula, no salta de
        hoja en hoja) y `tapa` tintas menos donde otra masa le hace sombra."""
        corre = 0.55 * noise.noise(Vector(pos) * 1.1 + desfase) + rng.uniform(-0.12, 0.12) - tapa * tap

        def tono(q):
            return tinta_a((q.y - cy) / ry, corre)
        return tono

    # ---- Dentro: una capa de hojas mayores y dos tintas más oscuras, pegada al cuerpo. En la pintura lo que se ve entre
    # dos manos claras no es una bola lisa: son más hojas, en sombra. Con la bola sola, de cerca la copa parecía un
    # balón oscuro con hojas pegadas. Baratas (punta de un punto, cuatro o cinco dedos).
    arriba = 0
    if dentro > 0.0:
        radio_d = radio * 1.3
        for i, d in enumerate(_reparto_cupula(rx, ry, rz, 0.05, dentro, radio_d, rng.uniform(0.0, 2.0 * math.pi))):
            nsup = Vector((d.x / rx, d.y / ry, d.z / rz)).normalized()
            fuera = Vector((d.x, 0.0, d.z))
            fuera = fuera.normalized() if fuera.length > 1e-3 else Vector((1.0, 0.0, 0.0))
            fuera = girar(fuera, ARR, rng.uniform(-25.0, 25.0))
            ladera = math.degrees(math.acos(max(-1.0, min(1.0, nsup.y))))
            vence = math.radians(min(80.0, ladera + 10.0 + rng.uniform(-8.0, 8.0)))
            mira = ARR * math.cos(vence) + fuera * math.sin(vence)
            punta = girar(fuera * math.cos(vence) - ARR * math.sin(vence), mira, rng.uniform(-90.0, 90.0))
            pos = sobre(d, 0.86) + nsup * (0.02 * (i % 2))
            if any(_dentro(pos, o, 0.86) for o in otras):
                continue
            tap = _tapada(pos, otras)
            fuente = tono_en(pos, tap)
            tris += hoja_palmeada(p, pos, mira, punta, radio_d * rng.uniform(0.9, 1.15), lambda q, f=fuente: f(q) - 1.6, nc_arriba,
                                  nc_sombra, rng, lobulos=rng.choice((4, 5)), copa=0.16, caida=0.25, roma=False,
                                  abre=rng.uniform(250.0, 310.0))
            arriba += 1
    # ---- Arriba: hojas tendidas sobre la cúpula, de la cima al borde.
    for i, d in enumerate(_reparto_cupula(rx, ry, rz, 0.1, cobertura, radio, rng.uniform(0.0, 2.0 * math.pi))):
        nsup = Vector((d.x / rx, d.y / ry, d.z / rz)).normalized()
        rho = math.hypot(d.x, d.z)
        fuera = Vector((d.x, 0.0, d.z))
        fuera = fuera.normalized() if fuera.length > 1e-3 else Vector((1.0, 0.0, 0.0))
        fuera = girar(fuera, ARR, rng.uniform(-20.0, 20.0))
        # Como las escamas de una piña abierta: cada hoja mira hacia fuera unos 24° más que la cúpula en ese punto (hasta 72°
        # de la vertical). Desde 20–35° sobre el horizonte se ve de cara en toda la ladera que mira a la cámara, su borde de
        # abajo vuela sobre la hoja siguiente y entre las dos asoma el cuerpo oscuro: esa rendija es la que las separa.
        ladera = math.degrees(math.acos(max(-1.0, min(1.0, nsup.y))))
        vence = math.radians(min(72.0, ladera + 24.0 + rng.uniform(-8.0, 8.0)))
        mira = ARR * math.cos(vence) + fuera * math.sin(vence)
        punta = girar(fuera * math.cos(vence) - ARR * math.sin(vence), mira, rng.uniform(-75.0, 75.0))
        # Montadas a tres alturas (6 cm de una a otra, la más baja a 7 cm del cuerpo): se solapan como tejas sin cortarse
        # ni parpadear, y el contorno a tinta del juego (salto de 12 cm visto en escorzo) perfila las de encima.
        pos = sobre(d) + nsup * (0.07 + 0.06 * (i % 3))
        if any(_dentro(pos, o, 0.82) for o in otras):
            continue
        tap = _tapada(pos, otras)
        if tap > 0.9 or (tap > 0.6 and rng.random() < 0.5):
            continue
        tris += hoja_palmeada(p, pos, mira, punta, radio * rng.uniform(0.9, 1.2), tono_en(pos, tap), nc_arriba, nc_sombra, rng,
                              lobulos=rng.choice(lobulos), copa=0.2, caida=0.3 + 0.25 * rho, roma=roma, abre=rng.uniform(245.0, 300.0))
        arriba += 1
    # ---- El faldón: corona de hojas oscuras que cuelga bajo el borde, mirando hacia fuera y abajo.
    cuelgan = 0
    if faldon:
        per = math.pi * (3.0 * (rx + rz) - math.sqrt((3.0 * rx + rz) * (rx + 3.0 * rz)))
        cuantas = max(5, int(round(per / (faldon_paso * radio))))
        fase = rng.uniform(0.0, 2.0 * math.pi)
        for i in range(cuantas):
            a = fase + 2.0 * math.pi * (i + rng.uniform(-0.25, 0.25)) / cuantas
            fuera = Vector((math.cos(a), 0.0, math.sin(a)))
            pos = sobre(Vector((math.cos(a) * 0.995, -0.1, math.sin(a) * 0.995)), 0.95)
            pos.y = cy - ry * rng.uniform(0.1, 0.42)
            if any(_dentro(pos, o, 0.9) for o in otras):
                continue
            vence = math.radians(rng.uniform(98.0, 128.0))
            mira = ARR * math.cos(vence) + fuera * math.sin(vence)
            punta = ABAJO + fuera * rng.uniform(0.1, 0.5) + girar(fuera, ARR, 90.0) * rng.uniform(-0.3, 0.3)
            tris += hoja_palmeada(p, pos, mira, punta, radio * rng.uniform(0.85, 1.05), OSCURA, nc_abajo, nc_sombra, rng,
                                  lobulos=faldon, copa=0.14, caida=0.2, corta=0.35, roma=False, abre=rng.uniform(200.0, 250.0))
            cuelgan += 1
    # ---- Debajo: unas hojas oscuras boca abajo que tapan la panza (a pie, desde debajo, no se ve un plano liso).
    abajo = 0
    fase = rng.uniform(0.0, 2.0 * math.pi)
    for i in range(debajo):
        a = fase + 2.0 * math.pi * i / debajo
        fuera = Vector((math.cos(a), 0.0, math.sin(a)))
        pos = Vector((cx + fuera.x * rx * 0.42, cy - ry * (0.62 + 0.05 * (i % 2)), cz + fuera.z * rz * 0.42))
        if any(_dentro(pos, o, 0.9) for o in otras):
            continue
        tris += hoja_palmeada(p, pos, (ABAJO + fuera * 0.3).normalized(), fuera, radio * 1.4, OSCURA, nc_abajo, nc_sombra, rng,
                              lobulos=5, copa=0.12, caida=0.2, roma=False, abre=320.0)
        abajo += 1
    return (arriba, cuelgan, abajo, tris)


# ================================================================ Árboles del bosque
#
# Rasgos (§8.5 y recortes det-arbol-bosque-oeste/este):
#  1. tronco pardo, grueso (~1,1 m) y retorcido: un haz de fustes que dan casi una vuelta; se abre en brazos;
#  2. las raíces son los mismos fustes, tendidos 1,5–2 m sobre el musgo, con la punta hundida, y alguna menor;
#  3. corteza con vetas (los surcos entre fustes) y motas azuladas (las da la textura);
#  4. copa de siete u ocho cúpulas aplanadas de hojas palmeadas (cinco o seis lóbulos romos, 0,5 m), en pisos;
#  5. cada cúpula, verde amarillenta arriba, verde azulada en el cuerpo y azul oscuro en el borde de abajo;
#  6. huecos casi negros entre cúpulas por donde asoman el tronco y las ramas;
#  7. faldón de hojas oscuras bajo el borde de cada cúpula;
#  8. follaje desde 3,2 (A), 4,35 (B) y 4,2 (C) m: más de 2,5 m sobre lo pisable;
#  9. dorso igual que el frente: cúpulas por los cuatro lados;
# 10. cada variante con otro reparto de brazos: A en Y (cuatro fustes y una guía), B alto con tres rumbos, C con seis
#     fustes y tres pisos.
# Luces de los pisos: 0,15–0,3 abajo, 0,4 en medio y 0,75 en la cresta. Con 1 en la cresta, la primera captura de Unity
# daba casquetes enteros de verde amarillento (8 % de la zona, 2–4 % en la pintura): arriba solo aclaran las puntas.

RADIO_HOJA_BOSQUE = 0.28      # del centro a la punta del lóbulo: hojas de 0,48–0,64 m, como las pintadas


def arbol_bosque(nombre, semilla, horca, fustes, masas, raices=(), radio=RADIO_HOJA_BOSQUE, vuelta=1.0, cobertura=1.2, dentro=0.8,
                 holgura=1.0, tiende=1.16, aplasta=0.8):
    """`fustes` = [(rumbo°, largo, subida, alcance de la raíz)]; `masas` = [(centro, semiejes, fuste, punto, luz 0–1)]
    (la masa cuelga del punto 0 o 1 del brazo de ese fuste); `raices` = [(rumbo°, alcance)] de las raíces menores.
    `holgura` escala en planta los semiejes de las masas: las hojas palmeadas van tendidas sobre la cúpula y vuelan menos
    que las placas de las rondas 1 y 2, así que la masa crece un poco para que la copa mida lo mismo que en el catálogo.
    `tiende` y `aplasta`: las masas pintadas son pisos anchos y bajos que se montan unos en otros, no pompones; cada masa
    se ensancha `tiende` veces hacia el eje del árbol (su borde de fuera no se mueve: la copa mide lo mismo) y su
    semieje vertical se queda en `aplasta`."""
    p = piece(nombre)
    rng = random.Random(semilla)
    # Núcleo: tapa los huecos entre fustes.
    p.sweep([(0.0, -0.12, 0.0), (0.0, 0.5, 0.0), (0.0, horca * 0.6, 0.0), (0.0, horca, 0.0), (0.0, horca + 0.35, 0.0)],
            [0.55, 0.42, 0.35, 0.3, 0.14], CORTEZA, segments=8)
    brazos = [fuste(p, az, largo, subida, alcance, horca, semilla * 31 + i, vuelta=vuelta * rng.uniform(0.85, 1.15))
              for i, (az, largo, subida, alcance) in enumerate(fustes)]
    for k, (az, alcance) in enumerate(raices):
        raiz_suelta(p, az, alcance, semilla * 7 + k)
    puestas = []
    for n, (centro, radios, i, j, parte) in enumerate(masas):
        c = (centro[0] + rng.uniform(-0.06, 0.06), centro[1] + rng.uniform(-0.04, 0.04), centro[2] + rng.uniform(-0.06, 0.06))
        rama_curva(p, brazos[i][j], (c[0], c[1] - radios[1] * 0.4, c[2]), 0.11, 0.05, comba=0.15)
        # El piso: más ancho hacia el eje (el borde de fuera se queda donde estaba) y más bajo.
        lejos = math.hypot(c[0], c[2])
        medio = 0.5 * (radios[0] + radios[2]) * holgura
        mete = min(lejos, (tiende - 1.0) * medio)
        if lejos > 1e-3:
            c = (c[0] - c[0] / lejos * mete, c[1], c[2] - c[2] / lejos * mete)
        puestas.append((c, (radios[0] * holgura * tiende, radios[1] * aplasta, radios[2] * holgura * tiende), parte))
    cuenta = [0, 0, 0, 0]
    for n, (c, radios, parte) in enumerate(puestas):
        otras = [(oc, orad) for k, (oc, orad, _p) in enumerate(puestas) if k != n]
        hecho = cupula(p, c, radios, semilla * 17 + n, radio, parte, otras=otras, cobertura=cobertura, dentro=dentro, faldon_paso=1.9)
        cuenta = [a + b for a, b in zip(cuenta, hecho)]
    encaje_arbol(p, 0.55, horca)
    print(f"[hojas] {nombre}: {cuenta[0]} arriba, {cuenta[1]} en los faldones, {cuenta[2]} debajo; {cuenta[3]} triángulos de copa")
    return p


if quiero("Arbol_Bosque_A"):
    # El del oeste (E57): tronco muy grueso que se abre a 2,7 m en Y (dos fustes a cada lado y una guía detrás); copa de
    # ~5,5 m entre ~3,1 y ~5,7 m, en tres pisos; la masa baja de delante va a la derecha y deja ver el tronco.
    arbol_bosque(
        "Arbol_Bosque_A", 11, 2.7,
        [(165.0, 1.5, 1.3, 1.9), (205.0, 1.4, 1.0, 1.6), (15.0, 1.5, 1.2, 1.8), (330.0, 1.3, 1.0, 1.7), (95.0, 0.9, 2.0, 1.5)],
        [((-1.35, 3.9, 0.25), (1.2, 0.52, 1.15), 0, 1, 0.15),
         ((1.3, 3.95, -0.25), (1.15, 0.52, 1.1), 3, 1, 0.25),
         ((-0.1, 4.0, 1.3), (1.25, 0.52, 1.05), 4, 0, 0.2),
         ((0.75, 3.75, -1.25), (0.95, 0.48, 0.85), 3, 0, 0.3),
         ((-0.75, 4.55, -0.35), (1.15, 0.5, 1.05), 1, 1, 0.42),
         ((0.85, 4.6, 0.6), (1.1, 0.5, 1.05), 2, 1, 0.42),
         ((0.05, 5.02, 0.15), (1.0, 0.42, 0.95), 4, 1, 0.75)],
        raices=((250.0, 1.4), (60.0, 1.3), (120.0, 1.2)), vuelta=1.25, holgura=1.04)

if quiero("Arbol_Bosque_B"):
    # El del este: tronco alto (horquilla a 3,8 m) con tres rumbos y una guía; copa de ~6 m entre ~4,2 y ~6,8 m, puesto en
    # el píxel del plano (1429, 881).
    arbol_bosque(
        "Arbol_Bosque_B", 23, 3.8,
        [(175.0, 1.5, 1.2, 1.8), (5.0, 1.5, 1.3, 1.9), (100.0, 1.3, 1.4, 1.6), (260.0, 1.0, 1.0, 1.7), (60.0, 0.6, 2.2, 1.5)],
        [((-1.5, 4.95, -0.15), (1.25, 0.53, 1.15), 0, 1, 0.15),
         ((1.4, 5.05, 0.3), (1.25, 0.53, 1.15), 1, 1, 0.15),
         ((0.2, 5.1, 1.55), (1.25, 0.53, 1.05), 2, 1, 0.2),
         ((-0.55, 4.8, -1.3), (1.0, 0.48, 0.9), 3, 1, 0.3),
         ((-0.6, 5.65, 0.4), (1.2, 0.5, 1.1), 2, 0, 0.42),
         ((1.0, 5.6, -0.6), (1.1, 0.5, 1.0), 1, 0, 0.42),
         ((0.2, 6.15, 0.05), (1.0, 0.42, 0.95), 4, 1, 0.75)],
        raices=((300.0, 1.5), (210.0, 1.3), (130.0, 1.1)), vuelta=1.15, cobertura=1.1, dentro=0.72, holgura=1.02)

if quiero("Arbol_Bosque_C"):
    # El más grande, para la primera fila de atrás: seis fustes, horquilla a 3,2 m, cuatro brazos y dos guías; copa de
    # ~7 m en tres pisos y una cresta, entre ~4,0 y ~7,8 m.
    arbol_bosque(
        "Arbol_Bosque_C", 37, 3.2,
        [(180.0, 1.9, 1.3, 2.0), (0.0, 1.9, 1.4, 2.0), (90.0, 1.8, 1.3, 1.8), (275.0, 1.7, 1.2, 1.9), (135.0, 1.1, 2.4, 1.6),
         (45.0, 0.8, 3.4, 1.5)],
        [((-1.95, 4.75, 0.05), (1.3, 0.56, 1.2), 0, 1, 0.15),
         ((1.95, 4.85, 0.2), (1.3, 0.56, 1.2), 1, 1, 0.15),
         ((0.0, 4.8, 1.95), (1.3, 0.55, 1.15), 2, 1, 0.2),
         ((0.4, 4.6, -1.85), (1.15, 0.52, 1.05), 3, 1, 0.3),
         ((-1.0, 5.7, -0.75), (1.25, 0.53, 1.15), 0, 0, 0.4),
         ((1.1, 5.8, 0.85), (1.25, 0.53, 1.15), 1, 0, 0.4),
         ((0.25, 6.62, 0.0), (1.15, 0.48, 1.05), 5, 0, 0.62),
         ((-0.1, 7.17, 0.2), (0.8, 0.38, 0.75), 5, 1, 0.75)],
        raices=((225.0, 1.5), (320.0, 1.4), (110.0, 1.3)), vuelta=1.1, cobertura=0.92, dentro=0.55, holgura=1.05)


# ================================================================ Árboles del fondo
#
# Rasgos (det-bosque-fondo): 1. diez pisos pequeños (cúpulas de 2,5–3 m) repartidos en tres alturas, no cinco sombreros
# de 4 m: en la pintura cada piso tiene tres o cuatro hojas de ancho; 2. verde azulado oscuro; 3. solo la cresta aclara;
# 4. tronco corto que asoma abajo y se abre en brazos pardos combados que se ven entre los pisos; 5. silueta festoneada
# por los lóbulos; 6. huecos casi negros entre pisos; 7. el mismo grano de hoja que los de cerca (en la pintura no hay
# hojas grandes lejos); 8. A redonda, B alargada. Luces bajas (0 a 0,4): en la primera captura de Unity la cresta clara ocupaba
# el 8 % de la zona del fondo donde la pintura tiene el 2 %. Hay más de cien y nadie pasa por debajo (quedan fuera del límite): hojas
# un quinto mayores (0,65–0,7 m), baratas (punta de un punto), faldón ralo de tres dedos y nada debajo.

RADIO_HOJA_FONDO = 0.33


def arbol_fondo(nombre, semilla, eje, radios_eje, masas, radio=RADIO_HOJA_FONDO, cobertura=0.84, dentro=0.42, holgura=1.0, tiende=1.14,
                aplasta=0.85):
    """`eje` y `radios_eje`: el tronco; `masas` = [(centro, semiejes, punto del eje del que sale su brazo, luz 0–1)].
    `tiende` y `aplasta`, como en `arbol_bosque`: cada piso se ensancha hacia el tronco (su borde de fuera no se mueve) y
    se queda más bajo; así los pisos se montan unos en otros y entre ellos no se ve el suelo de detrás."""
    p = piece(nombre)
    rng = random.Random(semilla)
    p.sweep(eje, radios_eje, CORTEZA, segments=7)
    giro = rng.uniform(0.0, 2 * math.pi)
    for k in range(4):
        a = giro + 2 * math.pi * (k + rng.uniform(-0.2, 0.2)) / 4
        largo = rng.uniform(0.7, 1.1)
        p.sweep([(0.3 * math.cos(a), 0.5, 0.3 * math.sin(a)), ((0.55 + 0.35 * largo) * math.cos(a), 0.12, (0.55 + 0.35 * largo) * math.sin(a)),
                 ((0.55 + largo) * math.cos(a + 0.2), -0.12, (0.55 + largo) * math.sin(a + 0.2))], [0.22, 0.16, 0.05], CORTEZA, segments=5)
    puestas = []
    for n, (c, radios, desde, luz) in enumerate(masas):
        # Brazo pardo que sale del tronco, se comba y entra en el piso por debajo: es lo que se ve en los huecos.
        a, b = Vector(eje[desde]), Vector((c[0], c[1] - radios[1] * 0.3, c[2]))
        lado = (b - a).cross(ARR)
        lado = lado.normalized() if lado.length > 1e-3 else Vector((1.0, 0.0, 0.0))
        codo = a.lerp(b, 0.55) + lado * (rng.uniform(-1.0, 1.0) * 0.2 * (b - a).length) - ARR * (0.14 * (b - a).length)
        grueso = 0.21 if desde <= 3 else 0.17
        tubo(p, [tuple(a), tuple(codo), tuple(b)], [grueso, grueso * 0.72, 0.07], CORTEZA, pasos=2, segmentos=5)
        lejos = math.hypot(c[0] - eje[desde][0], c[2] - eje[desde][2])
        medio = 0.5 * (radios[0] + radios[2]) * holgura
        mete = min(lejos, (tiende - 1.0) * medio)
        if lejos > 1e-3:
            c = (c[0] - (c[0] - eje[desde][0]) / lejos * mete, c[1], c[2] - (c[2] - eje[desde][2]) / lejos * mete)
        puestas.append((c, (radios[0] * holgura * tiende, radios[1] * aplasta, radios[2] * holgura * tiende), luz))
    cuenta = [0, 0, 0, 0]
    for n, (c, radios, luz) in enumerate(puestas):
        otras = [(oc, orad) for k, (oc, orad, _l) in enumerate(puestas) if k != n]
        hecho = cupula(p, c, radios, semilla * 17 + n, radio, luz, otras=otras, cobertura=cobertura, lobulos=(5, 5, 4), faldon=3,
                       roma=False, debajo=0, relieve=0.16, dentro=dentro, faldon_paso=2.8)
        cuenta = [a + b for a, b in zip(cuenta, hecho)]
    encaje_arbol(p, radios_eje[1] * 0.95, 2.5)
    print(f"[hojas] {nombre}: {cuenta[0]} arriba, {cuenta[1]} en los faldones, {cuenta[2]} debajo; {cuenta[3]} triángulos de copa")
    return p


if quiero("Arbol_Fondo_A"):
    # Redonda y en parasol, como las copas de det-bosque-fondo: 8,9 × 6,1 m entre 2,9 y 7,1 m; cinco pisos abajo, tres en
    # medio y dos en la cresta.
    arbol_fondo(
        "Arbol_Fondo_A", 51,
        [(0.0, -0.1, 0.0), (0.04, 0.7, 0.0), (0.1, 1.9, 0.05), (0.02, 3.0, 0.1), (-0.05, 4.0, 0.05), (0.0, 5.0, 0.0), (0.05, 5.9, 0.0)],
        [0.55, 0.46, 0.42, 0.38, 0.32, 0.24, 0.12],
        [((-2.65, 3.55, 0.45), (1.55, 0.62, 1.4), 3, 0.0),
         ((2.85, 3.65, 0.25), (1.55, 0.62, 1.4), 3, 0.0),
         ((-1.3, 3.5, -2.0), (1.5, 0.6, 1.3), 2, 0.0),
         ((1.5, 3.6, -1.9), (1.45, 0.6, 1.3), 3, 0.05),
         ((0.2, 3.7, 1.35), (1.5, 0.6, 1.2), 2, 0.0),
         ((-1.55, 4.95, -0.5), (1.5, 0.6, 1.35), 4, 0.14),
         ((1.6, 5.05, 0.4), (1.45, 0.6, 1.3), 4, 0.14),
         ((0.0, 4.85, -1.7), (1.3, 0.55, 1.15), 4, 0.1),
         ((-0.3, 6.05, 0.35), (1.3, 0.55, 1.2), 6, 0.3),
         ((0.75, 6.22, -0.5), (1.15, 0.52, 1.05), 6, 0.4)], holgura=1.02)

if quiero("Arbol_Fondo_B"):
    # Alargada: copa de 10 × 4,5 m (larga en x) entre 3,0 y 7,2 m; cinco pisos abajo, tres en medio y dos en la cresta.
    arbol_fondo(
        "Arbol_Fondo_B", 63,
        [(0.0, -0.1, 0.0), (-0.05, 0.7, 0.0), (-0.15, 1.9, 0.05), (-0.1, 3.0, 0.05), (0.05, 4.0, 0.0), (0.2, 5.0, -0.05), (0.25, 5.8, 0.0)],
        [0.52, 0.44, 0.4, 0.36, 0.3, 0.22, 0.12],
        [((-3.6, 3.7, 0.15), (1.5, 0.62, 1.35), 3, 0.0),
         ((-1.2, 3.8, 0.9), (1.5, 0.6, 1.4), 2, 0.05),
         ((1.3, 3.85, -0.6), (1.5, 0.6, 1.35), 3, 0.0),
         ((3.45, 3.9, 0.3), (1.45, 0.62, 1.35), 3, 0.0),
         ((-1.3, 3.7, -0.9), (1.3, 0.55, 1.1), 2, 0.0),
         ((-2.35, 5.05, -0.1), (1.5, 0.6, 1.3), 4, 0.14),
         ((0.3, 5.2, 0.45), (1.45, 0.6, 1.3), 5, 0.16),
         ((2.45, 5.3, -0.2), (1.4, 0.6, 1.25), 5, 0.14),
         ((-0.9, 6.22, 0.2), (1.25, 0.55, 1.15), 6, 0.3),
         ((1.1, 6.34, -0.1), (1.1, 0.5, 1.0), 6, 0.4)], holgura=1.03)


# ================================================================ Matas
#
# Recorte det-matas (y las matas oscuras de det-margaritas y det-remanso). Rasgos: 1. núcleo oscuro; 2. hojas lobuladas
# verde azuladas sueltas; 3. hojas de arriba más claras; 4. contorno irregular (varios bultos); 5. asienta en el suelo
# sin tallo a la vista; 6. dos caras; 7. A redonda; 8. B alargada y baja.


def mata(nombre, semilla, bultos, tam=0.23):
    p = piece(nombre)
    for k, (c, r, racimos, parte) in enumerate(bultos):
        masa(p, c, r, semilla * 13 + k, racimos, tam, clara=parte, hojas=(3, 4), nucleo=0.86, bajo=-0.65, relieve=0.12,
             caida=24.0, oscura=0.35, sub=2 if k == 0 else 1)
    caja = caja_mats(p, (MEDIA, CLARA, OSCURA))
    if caja:
        encaje(f"{nombre}: sin colisión; caja x {caja[0][0]:.2f}…{caja[1][0]:.2f}  y {caja[0][1]:.2f}…{caja[1][1]:.2f}  "
               f"z {caja[0][2]:.2f}…{caja[1][2]:.2f}")
    return p


if quiero("Mata_A"):
    mata("Mata_A", 71, [((0.0, 0.34, 0.0), (0.42, 0.32, 0.4), 12, 0.08),
                        ((0.22, 0.52, -0.12), (0.26, 0.2, 0.24), 6, 0.15),
                        ((-0.2, 0.5, 0.14), (0.26, 0.2, 0.25), 5, 0.15)])
if quiero("Mata_B"):
    mata("Mata_B", 73, [((-0.32, 0.27, 0.0), (0.38, 0.27, 0.36), 9, 0.08),
                        ((0.3, 0.25, 0.06), (0.36, 0.25, 0.34), 9, 0.08),
                        ((0.0, 0.4, -0.04), (0.3, 0.2, 0.28), 5, 0.15)])


# ================================================================ Lavanda
#
# Recorte det-lavanda. Rasgos: 1. espigas violetas gordas de florecillas en pisos, en racimo apretado; 2. cinco a nueve
# espigas; 3. tallos finos verdes a la vista bajo la espiga; 4. hojas finas y largas en la base; 5. espigas que se abren
# en abanico; 6. punta más clara; 7. dos caras; 8. A baja y ancha, B alta.


def color_lavanda(t, rng):
    if t > 0.72:
        return rng.peso([("LavandaClara", 0.7), ("Lavanda", 0.3)])
    if t > 0.35:
        return rng.peso([("Lavanda", 0.65), ("LavandaClara", 0.35)])
    return "Lavanda"


def lavanda(nombre, semilla, espigas, radio=0.072):
    p = piece(nombre)
    rng = Azar(semilla)
    for (x, z, alto, largo_espiga) in espigas:
        r = math.hypot(x, z)
        fuera = Vector((x, 0.0, z)) / r if r > 1e-3 else Vector((0.0, 0.0, 0.0))
        pie = Vector((x * 0.25, 0.0, z * 0.25))
        cima = Vector((x, alto, z)) + Vector((rng.u(-0.02, 0.02), 0.0, rng.u(-0.02, 0.02)))
        eje = (cima - pie).normalized()
        arranque = cima - eje * largo_espiga
        tallo(p, pie, arranque + eje * 0.04, 0.019, 0.016)
        faldas(p, arranque, cima, radio * rng.u(0.9, 1.1), color_lavanda, rng, puntas=6, paso=0.052, valle=0.92, caida=0.62,
               bulto=0.2)
    # Hojas finas y largas en la base, abiertas hacia fuera.
    n = 9
    for i in range(n):
        a = 2 * math.pi * i / n + rng.u(-0.3, 0.3)
        d = Vector((math.cos(a) * 0.7, 1.0, math.sin(a) * 0.7))
        hoja_larga(p, (math.cos(a) * 0.03, 0.0, math.sin(a) * 0.03), d, rng.u(0.22, 0.32), 0.05, 0.3,
                   rng.peso([(PLANTA, 3), (CLARA, 1)]), nc=(0.0, -0.3, 0.0), nup=0.4)
    caja = caja_mats(p, ("Lavanda", "LavandaClara"))
    if caja:
        encaje(f"{nombre}: sin colisión; cima de las espigas a {caja[1][1]:.2f}")
    return p


if quiero("Lavanda_A"):
    # Baja y ancha: siete espigas en abanico, 0,6 m.
    lavanda("Lavanda_A", 211, [(0.0, 0.02, 0.6, 0.3), (-0.17, 0.06, 0.53, 0.27), (0.17, 0.04, 0.55, 0.28), (-0.26, -0.08, 0.44, 0.24),
                               (0.27, -0.07, 0.45, 0.24), (-0.07, -0.16, 0.48, 0.25), (0.1, 0.18, 0.5, 0.26)])
if quiero("Lavanda_B"):
    # Alta: cinco espigas casi derechas, 0,9 m.
    lavanda("Lavanda_B", 223, [(0.02, 0.0, 0.9, 0.38), (-0.13, 0.05, 0.8, 0.34), (0.14, 0.06, 0.82, 0.35), (-0.06, -0.13, 0.72, 0.31),
                               (0.1, -0.11, 0.68, 0.3)], radio=0.08)


# ================================================================ Margaritas
#
# Recorte det-margaritas. Rasgos: 1. flores blancas de seis a ocho pétalos redondeados; 2. corazón naranja abultado;
# 3. cinco a nueve flores por corro; 4. tallos cortos; 5. hojas bajas; 6. flores a dos alturas; 7. dos caras;
# 8. A más tupida.


# Ronda 2 (pulido de color, 2026-11-25): en la escena las flores salían diminutas, de 14–17 cm de ancho (radio de pétalo de
# 7–8,5 cm), y desde la cámara de la pintura eran motas blancas. Medidas en det-margaritas (fila 905, 48 px por metro): las
# pintadas tienen de 10 a 15 px de ancho, de 20 a 31 cm, y una grande de 22 px. Ahora radio de pétalo de 10–13,5 cm (flores de
# 20–27 cm), corros de 0,26 y 0,22 m de radio, algo más altos, y hojas y tallos a la par. Respaldo de la ronda 1 en
# Art/CorazonBlanco/region/respaldo/*vegetacion*_ronda1.*.
def margaritas(nombre, semilla, flores, radio=0.26, alto=0.3, hojas=12):
    p = piece(nombre)
    rng = Azar(semilla)
    # Hojas bajas en roseta.
    for i in range(hojas):
        a = 2 * math.pi * i / hojas + rng.u(-0.3, 0.3)
        d = Vector((math.cos(a), 0.55, math.sin(a)))
        hoja_larga(p, (math.cos(a) * 0.03, 0.0, math.sin(a) * 0.03), d, rng.u(0.17, 0.25), 0.08, 0.45,
                   rng.peso([(PLANTA, 3), (CLARA, 1)]), nc=(0.0, -0.2, 0.0), nup=0.5)
    for i in range(flores):
        k = (i + 0.4) / flores
        a = i * 2.39996 + semilla
        r = radio * math.sqrt(k)
        x, z = r * math.cos(a), r * math.sin(a)
        alta = (i % 3 != 2)
        y = (alto if alta else alto * 0.6) - 0.05 * k + rng.u(-0.02, 0.02)
        tam = rng.u(0.10, 0.135) * (1.1 if i < 2 else 1.0)
        fuera = Vector((x, 0.0, z)) / max(r, 1e-3)
        normal = ARR + fuera * (0.2 + 0.7 * k) + Vector((0.0, 0.0, -0.2))
        centro = Vector((x, y, z))
        tallo(p, (x * 0.4, 0.0, z * 0.4), centro - normal.normalized() * 0.01, 0.02, 0.018)
        flor(p, centro, normal, tam, "FlorBlanca", "FlorCentro", rng, petalos=(6, 7, 8)[i % 3], giro=rng.u(0.0, 6.28),
             copa=rng.u(0.05, 0.2))
    return p


if quiero("Margaritas_A"):
    margaritas("Margaritas_A", 231, 9, radio=0.26, alto=0.3, hojas=12)
if quiero("Margaritas_B"):
    margaritas("Margaritas_B", 241, 6, radio=0.22, alto=0.26, hojas=9)


# ================================================================ Hierba con flores
#
# Recorte det-matas (y la hierba florida de det-margaritas). Rasgos: 1. briznas que se abren; 2. florecillas blancas o
# amarillas; 3. briznas de dos verdes; 4. unas cuantas vencidas; 5. mata redonda; 6. dos caras; 7. A con flores blancas;
# 8. B con amarillas.


def brizna_h(p, base, direccion, largo, ancho, mat, arco=0.35, tramos=3):
    """Brizna que sube y se vence hacia `direccion`: tira de `tramos` tramos que acaba en punta. 2 · tramos − 1 triángulos."""
    d = Vector(direccion).normalized()
    lado = d.cross(ARR).normalized()
    b = Vector(base)
    verts = []
    for j in range(tramos + 1):
        t = j / tramos
        c = b + ARR * (largo * t * (1.0 - 0.35 * t)) + d * (largo * (0.08 * t + arco * t ** 2.2))
        if j == tramos:
            verts.append(tuple(c))
        else:
            w = ancho / 2 * (1.0 - 0.85 * t)
            verts += [tuple(c - lado * w), tuple(c + lado * w)]
    caras = [[2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2] for j in range(tramos - 1)] + [[2 * (tramos - 1), 2 * (tramos - 1) + 1, 2 * tramos]]
    cara_hacia(p, verts, caras, mat, (d * 0.5 + ARR).normalized(), nc=(b.x, -0.4, b.z), nup=1.0)


def florecilla(p, centro, tam, mat, mat_c, rng):
    """Florecilla de cinco pétalos en abanico (10 triángulos) y botón (3)."""
    c = Vector(centro)
    n = (ARR + Vector((rng.u(-0.3, 0.3), 0.0, rng.u(-0.4, 0.1)))).normalized()
    _, t, s = marco(n)
    borde = []
    g = rng.u(0.0, 6.28)
    for i in range(5):
        a = g + 2 * math.pi * i / 5
        borde.append(tuple(c + (s * math.cos(a) + t * math.sin(a)) * tam + n * (0.15 * tam)))
        a2 = a + math.pi / 5
        borde.append(tuple(c + (s * math.cos(a2) + t * math.sin(a2)) * (tam * 0.45)))
    cara_hacia(p, [tuple(c)] + borde, [[0, 1 + j, 1 + (j + 1) % 10] for j in range(10)], mat, n, nc=tuple(c - n * 0.2), nup=0.3)
    tri = [tuple(c + (s * math.cos(g + k * 2.09) + t * math.sin(g + k * 2.09)) * (tam * 0.3) + n * (0.12 * tam)) for k in range(3)]
    cara_hacia(p, tri, [[0, 1, 2]], mat_c, n)


def hierba_flores(nombre, semilla, flor_mat, briznas=26, flores=8):
    p = piece(nombre)
    rng = Azar(semilla)
    for i in range(briznas):
        k = (i + 0.5) / briznas
        a = i * 2.39996 + semilla
        r = 0.12 * math.sqrt(k)
        base = (r * math.cos(a), 0.0, r * math.sin(a))
        fuera = Vector((math.cos(a), 0.0, math.sin(a)))
        vencida = rng.prob(0.18)
        largo = rng.u(0.3, 0.46) * (0.8 if vencida else 1.0)
        brizna_h(p, base, fuera + Vector((rng.u(-0.4, 0.4), 0.0, rng.u(-0.4, 0.4))), largo, rng.u(0.035, 0.05),
                 PLANTA if rng.prob(0.6) else CLARA, arco=(0.55 if vencida else rng.u(0.12, 0.3)))
    for i in range(flores):
        a = i * 2.39996 + semilla * 0.7
        r = rng.u(0.05, 0.24)
        y = rng.u(0.2, 0.32)
        x, z = r * math.cos(a), r * math.sin(a)
        tallo(p, (x * 0.7, y * 0.35, z * 0.7), (x, y, z), 0.015, 0.015, lados=3)
        # Ronda 2: de 7–10 cm de ancho a 12–17 cm; las pintadas entre la hierba miden 5–8 px (10–17 cm).
        florecilla(p, (x, y, z), rng.u(0.06, 0.085), flor_mat, "FlorCentro", rng)
    return p


if quiero("Hierba_Flores_A"):
    hierba_flores("Hierba_Flores_A", 251, "FlorBlanca")
if quiero("Hierba_Flores_B"):
    hierba_flores("Hierba_Flores_B", 263, "FlorAmarilla")


# ================================================================ Cojines de musgo
#
# Rasgos: 1. cojín abollado; 2. fleco que cuelga por el borde; 3. dos verdes; 4. motas claras; 5. asienta sin hueco (la
# base baja 2 cm por debajo del origen); 6. fleco en dos caras; 7. A redondo; 8. B alargado, para cantos.


def musgo_cojin(nombre, semilla, rx, rz, alto, fleco_n=6, motas=4):
    p = piece(nombre)
    rng = random.Random(semilla)
    borde = cojin(p, (0.0, alto * 0.3, 0.0), (rx, alto * 0.75, rz), semilla, relieve=0.3, lados=10, anillos=3)
    # Un segundo bulto más claro encima, desplazado: los dos verdes.
    cojin(p, (rx * 0.22, alto * 0.62, -rz * 0.12), (rx * 0.48, alto * 0.42, rz * 0.5), semilla + 5, relieve=0.3, lados=7, mat=CLARA)
    # Fleco: mechones cortos que cuelgan del borde (por el canto del sillar o de la roca donde se pone).
    for i in range(fleco_n):
        j = int((i + 0.5) * len(borde) / fleco_n) % len(borde)
        bx, bz = borde[j]
        f = Vector((bx, 0.0, bz)).normalized()
        lado = Vector((-f.z, 0.0, f.x))
        q = Vector((bx, -alto * 0.12, bz))
        fleco(p, tuple(q - lado * 0.06), tuple(q + lado * 0.06), (f.x, f.z), semilla + i, largo=(0.04, 0.09), ancho=0.08, cuantos=1)
    # Motas claras: brotes en pirámide baja sobre el cojín.
    for i in range(motas):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(0.15, 0.6)
        x, z = rx * r * math.cos(a), rz * r * math.sin(a)
        y = alto * 0.3 + alto * 0.75 * (1.0 - r * r) * 0.9
        m = 0.025
        p.hull([(x - m, y, z - m), (x + m, y, z - m), (x, y, z + m), (x, y + 0.035, z)], CLARA)
    return p


if quiero("Musgo_Cojin_A"):
    musgo_cojin("Musgo_Cojin_A", 281, 0.21, 0.2, 0.055)
if quiero("Musgo_Cojin_B"):
    musgo_cojin("Musgo_Cojin_B", 283, 0.4, 0.18, 0.055, fleco_n=8, motas=5)


# ================================================================ Rocas
#
# Las peñas pintadas (det-rocas-musgo, det-cascadas-bajas) son bloques facetados, casi columnas de cima plana, apiñados
# de dos a cinco, con grietas verticales entre ellos y un cojín grueso de musgo en cada cima que rebosa por el borde.
# Cada bloque es un casco convexo de esquinas matadas (`penasco`); las grietas, el hueco de 2–4 cm entre bloques; todo
# sin suavizar (las facetas son el dibujo). La base baja hasta −0,25: se hunde en el suelo.


def partir(puntos, co, no, hueco):
    """Parte el casco convexo de `puntos` por el plano (co, no) dejando `hueco`: devuelve los puntos de las dos mitades.
    (El `Trozo.parte` de sumergida_naturaleza.py, sin las grietas de color.)"""
    co, no = Vector(co), Vector(no).normalized()
    bm = bmesh.new()
    res = bmesh.ops.convex_hull(bm, input=[bm.verts.new(q) for q in puntos], use_existing_faces=False)
    sobra = list({g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)})
    if sobra:
        bmesh.ops.delete(bm, geom=sobra, context="VERTS")
    for s in (-1.0, 1.0):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=co + no * (s * hueco / 2.0),
                               plane_no=no)
    mitades = []
    for s in (-1.0, 1.0):
        mitades.append([tuple(v.co) for v in bm.verts if s * (v.co - co).dot(no) >= hueco / 2.0 - 1e-5])
    bm.free()
    return mitades


def penasco(p, centro, tam, semilla, giro=0.0, bisel=(0.1, 0.26), cima=0.86, inclina=None, panza=0.08, mat="Roca", abajo=-0.25,
            grieta=None):
    """Bloque de roca de `tam` = (ancho, alto sobre el suelo, fondo) con la base en `abajo` (hundida), las aristas
    verticales en chaflanes grandes (caras facetadas) y la cima plana algo inclinada. Con `grieta` (grados), una grieta
    vertical lo parte en dos. Devuelve la altura y el centro de su cima."""
    rng = random.Random(semilla * 97 + 3)
    w, h, d = tam
    y0, y1 = abajo, h
    hh = y1 - y0
    if inclina is None:
        inclina = (rng.uniform(-0.08, 0.08) * w, rng.uniform(-0.08, 0.08) * d)
    lad = (rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06))   # la cima, algo ladeada
    puntos = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            for sy in (-1, 1):
                if sy > 0:
                    k = cima * (1.0 + rng.uniform(-0.1, 0.08))
                    y = y1 * (1.0 + rng.uniform(-0.06, 0.02)) + lad[0] * sx * w + lad[1] * sz * d
                else:
                    k = 1.0 + rng.uniform(-0.03, 0.06)
                    y = y0
                bx, by, bz = w * rng.uniform(*bisel), (0.04 if sy < 0 else rng.uniform(0.1, 0.2)) * min(hh, w, d) * 1.6, d * rng.uniform(*bisel)
                x, z = sx * w / 2 * k, sz * d / 2 * k
                for q in ((x - sx * bx, y, z), (x, y - sy * by, z), (x, y, z - sz * bz)):
                    puntos.append((q[0] + rng.uniform(-0.02, 0.02) * w, q[1], q[2] + rng.uniform(-0.02, 0.02) * d))
    if panza > 0:
        for eje, lado in (("x", -1), ("x", 1), ("z", -1), ("z", 1)):
            if rng.random() < 0.85:
                u, v = rng.uniform(-0.25, 0.25), rng.uniform(0.3, 0.65)
                yy = y0 + v * hh
                if eje == "x":
                    puntos.append((lado * w / 2 * (0.94 + panza), yy, u * d))
                else:
                    puntos.append((u * w, yy, lado * d / 2 * (0.94 + panza)))
    g = math.radians(giro)
    c, s = math.cos(g), math.sin(g)
    final = []
    for (x, y, z) in puntos:
        t = (y - y0) / hh
        x, z = x + inclina[0] * t, z + inclina[1] * t
        final.append((centro[0] + x * c + z * s, y, centro[1] - x * s + z * c))
    if grieta is None:
        casco(p, final, mat)
    else:
        # Grieta vertical que parte el bloque: la mitad del lado de la normal queda algo baja y corrida.
        a = math.radians(grieta + giro)
        no = Vector((math.cos(a), 0.0, -math.sin(a)))
        co = Vector((centro[0], 0.0, centro[1])) + no * (rng.uniform(-0.15, 0.15) * min(w, d))
        m0, m1 = partir(final, co, no, 0.03)
        if len(m0) >= 4:
            casco(p, m0, mat)
        if len(m1) >= 4:
            casco(p, [(x + no.x * 0.015, y - 0.04 * (y > 0.0), z + no.z * 0.015) for (x, y, z) in m1], mat)
    cima_y = max(q[1] for q in final)
    arriba = [q for q in final if q[1] > cima_y - 0.08]
    cxx = sum(q[0] for q in arriba) / len(arriba)
    czz = sum(q[2] for q in arriba) / len(arriba)
    return cima_y, (cxx, czz), (w * cima * 0.5, d * cima * 0.5), giro


def musgo_cima(p, cima, semilla, cubre=1.03, alto=0.055, fleco_n=8, hacia=None):
    """Cojín de musgo sobre la cima de un bloque, que rebosa por el borde, con fleco colgando por los lados."""
    y, (cx, cz), (rx, rz), giro = cima
    rng = random.Random(semilla * 31 + 1)
    p.push(cx, 0.0, cz, yaw=giro)
    grande = max(rx, rz) > 0.3
    borde = cojin(p, (0.0, y + alto * 0.45, 0.0), (rx * cubre, alto, rz * cubre), semilla, relieve=0.12, lados=9 if grande else 8,
                  anillos=3 if grande else 2)
    fleco_n = fleco_n if grande else max(4, fleco_n - 4)
    for i in range(fleco_n):
        j = int((i + rng.uniform(0, 0.8)) * len(borde) / fleco_n) % len(borde)
        bx, bz = borde[j]
        f = Vector((bx, 0.0, bz)).normalized()
        if hacia is not None and f.dot(Vector((hacia[0], 0.0, hacia[1]))) > 0.6:
            continue          # por la cara lisa del agua no cuelga musgo
        lado = Vector((-f.z, 0.0, f.x))
        q = Vector((bx * 1.0, y - alto * 0.1, bz * 1.0))
        fleco(p, tuple(q - lado * 0.1), tuple(q + lado * 0.1), (f.x, f.z), semilla + 7 * i, largo=(0.1, 0.26), ancho=0.16, cuantos=1)
    p.pop()


def roca_musgo(nombre, semilla, bloques, hacia=None, grietas=()):
    """`bloques` = [((x, z), (ancho, alto, fondo), giro, musgo sí/no)]; `grietas` = {índice del bloque: grados}."""
    p = piece(nombre)
    grietas = dict(grietas)
    for k, (c, tam, giro, con_musgo) in enumerate(bloques):
        cima = penasco(p, c, tam, semilla * 11 + k, giro=giro, grieta=grietas.get(k))
        if con_musgo:
            musgo_cima(p, cima, semilla * 7 + k, hacia=hacia)
    caja = caja_mats(p, ("Roca",))
    if caja:
        encaje(f"{nombre}: colisión de caja x {caja[0][0]:.2f}…{caja[1][0]:.2f}  y {caja[0][1]:.2f}…{caja[1][1]:.2f}  "
               f"z {caja[0][2]:.2f}…{caja[1][2]:.2f}")
    return p


if quiero("Roca_Musgo_A"):
    # Pequeña: dos bloques casi cúbicos, el mayor detrás. 1,0 × 0,8 × 0,55.
    roca_musgo("Roca_Musgo_A", 301, [((-0.16, 0.1), (0.66, 0.55, 0.6), 8.0, True),
                                     ((0.29, -0.13), (0.48, 0.38, 0.5), -14.0, True)])
if quiero("Roca_Musgo_B"):
    # Mediana: tres bloques en escalón, una cara lisa al sur por donde corre el agua. 1,8 × 1,4 × 0,95.
    roca_musgo("Roca_Musgo_B", 311, [((-0.45, 0.15), (0.95, 0.95, 0.9), 4.0, True),
                                     ((0.42, 0.22), (0.8, 0.72, 0.85), -6.0, True),
                                     ((0.02, -0.45), (0.95, 0.42, 0.55), 3.0, True)], hacia=(0.0, -1.0),
               grietas={0: 75.0})
if quiero("Roca_Musgo_C"):
    # Grande: cinco bloques apiñados, el más alto en el centro de atrás, uno partido. 2,5 × 1,9 × 1,25.
    roca_musgo("Roca_Musgo_C", 321, [((-0.12, 0.3), (1.0, 1.25, 0.95), 5.0, True),
                                     ((-0.88, 0.08), (0.8, 0.95, 0.85), -10.0, True),
                                     ((0.74, 0.22), (0.82, 1.05, 0.85), 8.0, True),
                                     ((0.22, -0.52), (0.85, 0.6, 0.7), -4.0, True),
                                     ((-0.72, -0.58), (0.62, 0.4, 0.58), 14.0, True)], hacia=(0.0, -1.0),
               grietas={0: 80.0})


# ---------------------------------------------------------------- rocas grises
#
# Recorte det-roca-gris. Rasgos: 1. gris azulado; 2. dos bloques partidos por una grieta; 3. planos grandes; 4. musgo
# arriba; 5. aristas algo redondeadas; 6. base hundida; 7. volumen por todos lados; 8. B más alargada.


def contorno_redondo(w, d, k, r, rng, azar):
    """Rectángulo de semiejes (w/2·k, d/2·k) con las esquinas cortadas a `r` de su lado menor: ocho puntos."""
    bx, bz = w / 2 * k, d / 2 * k
    rr = min(bx, bz) * r
    pts = []
    for (sx, sz) in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        pts += [(sx * bx, sz * (bz - rr)), (sx * (bx - rr), sz * bz)]
    return [(x + rng.uniform(-azar, azar), z + rng.uniform(-azar, azar)) for (x, z) in pts]


def roca_gris(nombre, semilla, tam, corte, giro_corte, hundir=0.2):
    """Peña gris en almohada (aristas redondeadas, cima abombada) partida por una grieta oblicua; la mitad pequeña, algo
    caída y corrida."""
    p = piece(nombre)
    rng = random.Random(semilla)
    w, h, d = tam
    pts = []
    for (y, k, r) in ((-hundir, 0.94, 0.3), (h * 0.08, 1.0, 0.34), (h * 0.5, 1.0, 0.38), (h * 0.8, 0.9, 0.46), (h * 0.95, 0.7, 0.5),
                      (h, 0.45, 0.5)):
        for (x, z) in contorno_redondo(w, d, k, r, rng, 0.035 * max(w, d)):
            pts.append((x, y + (rng.uniform(-0.03, 0.02) if y > 0 else 0.0), z))
    a = math.radians(giro_corte)
    no = Vector((math.cos(a), 0.22, math.sin(a))).normalized()
    m0, m1 = partir(pts, Vector((corte, h * 0.5, 0.0)), no, 0.04)
    if len(m0) >= 4:
        casco(p, m0, "RocaGris")
    if len(m1) >= 4:
        # La grieta se abre arriba: la mitad del lado de la normal se aparta y baja algo.
        casco(p, [(x + no.x * 0.03 * max(0.0, y) / h, y - 0.04 * max(0.0, y) / h, z + no.z * 0.03 * max(0.0, y) / h) for (x, y, z) in m1],
              "RocaGris")
    # Musgo: un cojín a cada lado de la grieta, tendido sobre la cima.
    for k, (x, z, r) in enumerate(((corte - w * 0.22, d * 0.05, 0.26), (corte + w * 0.2, -d * 0.12, 0.18))):
        cojin(p, (x, h * 0.93, z), (w * r, 0.05, d * r * 0.9), semilla + k, relieve=0.3, lados=8, anillos=2)
    caja = caja_mats(p, ("RocaGris",))
    if caja:
        encaje(f"{nombre}: colisión de caja x {caja[0][0]:.2f}…{caja[1][0]:.2f}  y {caja[0][1]:.2f}…{caja[1][1]:.2f}  "
               f"z {caja[0][2]:.2f}…{caja[1][2]:.2f}")
    return p


if quiero("Roca_Gris_A"):
    roca_gris("Roca_Gris_A", 331, (1.2, 0.8, 1.0), 0.12, 20.0)
if quiero("Roca_Gris_B"):
    roca_gris("Roca_Gris_B", 341, (1.6, 0.9, 1.0), -0.2, -25.0)


# ---------------------------------------------------------------- piedras pasaderas
#
# Recorte det-med-nenufares-b. Rasgos: 1. planta redondeada; 2. cara de arriba plana; 3. musgo arriba; 4. canto mojado
# más oscuro; 5. base hundida en el agua; 6. un borde partido; 7. A casi redonda; 8. B alargada. Origen a ras de agua.


def pasadera(nombre, semilla, rx, rz, lados=8, partido=30.0):
    """Una sola piedra (casco de cuatro anillos): las caras de debajo de +0,035 son el canto mojado."""
    p = piece(nombre)
    rng = random.Random(semilla)
    g = rng.uniform(0, 6.28)
    poli = []
    for i in range(lados):
        a = g + 2 * math.pi * (i + rng.uniform(-0.18, 0.18)) / lados
        k = rng.uniform(0.92, 1.05)
        x, z = rx * k * math.cos(a), rz * k * math.sin(a)
        # El borde partido: un corte recto donde la piedra perdió un trozo.
        if abs(((math.degrees(a) - partido + 180) % 360) - 180) < 30:
            x, z = x * 0.8, z * 0.8
        poli.append((x, z))
    poli = antihorario(poli)
    pts = [(x * 0.94, -0.13, z * 0.94) for (x, z) in poli]
    pts += [(x * 1.02, 0.035, z * 1.02) for (x, z) in poli]
    pts += [(x, 0.09, z) for (x, z) in poli]
    pts += [(x, 0.125, z) for (x, z) in meter(poli, 0.045)]
    pts.append((0.0, 0.135, 0.0))
    caras = casco(p, pts, "Roca", sin=((0, -1, 0),))
    mojada = p.slot("PiedraOscura")
    for f in caras:
        if f.is_valid and f.calc_center_median().z < 0.03:     # z de Blender = y de Unity
            f.material_index = mojada
    cojin(p, (rx * 0.08, 0.12, -rz * 0.04), (rx * 0.74, 0.035, rz * 0.72), semilla, relieve=0.25, lados=9)
    encaje(f"{nombre}: cara de arriba a +0,13 sobre el agua; planta {2 * rx:.2f} × {2 * rz:.2f}")
    return p


if quiero("Piedra_Pasadera_A"):
    pasadera("Piedra_Pasadera_A", 351, 0.34, 0.3)
if quiero("Piedra_Pasadera_B"):
    pasadera("Piedra_Pasadera_B", 361, 0.38, 0.22, lados=9, partido=200.0)


# ================================================================ Nenúfares
#
# Recorte det-med-nenufares-a/b. Rasgos: 1. cuatro hojas redondas con su corte; 2. a ras de agua con el borde levantado;
# 3. una flor blanca rosada; 4. nervios marcados (los radios de la hoja suben y bajan); 5. tamaños distintos; 6. una
# hoja doblada; 7. dos caras; 8. origen a ras de agua.

PETALO = [(0.0, 0.0), (0.3, 0.22), (0.34, 0.55), (0.0, 1.0), (-0.34, 0.55), (-0.3, 0.22)]


def nenufares():
    p = piece("Nenufares")
    rng = Azar(371)
    hojas = ((20.0, 0.24, 0.2, False), (115.0, 0.22, 0.17, False), (205.0, 0.27, 0.23, True), (300.0, 0.2, 0.14, False))
    for k, (grados, lejos, r, doblada) in enumerate(hojas):
        a = math.radians(grados + rng.u(-6.0, 6.0))
        x, z = lejos * math.cos(a), lejos * math.sin(a)
        muesca = rng.u(0.0, 2.0 * math.pi)
        a0, a1 = muesca + math.radians(10.0), muesca + 2.0 * math.pi - math.radians(10.0)
        n = 12
        verts = [(x + 0.4 * r * math.cos(muesca), 0.012, z + 0.4 * r * math.sin(muesca))]
        for i in range(n + 1):
            b = a0 + (a1 - a0) * i / n
            rr = r * (1.0 + 0.05 * math.sin(3.0 * b + k))
            # Borde levantado y radios alternos: los nervios se leen como pliegues.
            yb = 0.03 + (0.008 if i % 2 else -0.004)
            q = (x + rr * math.cos(b), yb, z + rr * 0.96 * math.sin(b))
            if doblada and math.cos(b - muesca - math.pi) > 0.35:
                # La mitad de enfrente de la muesca, doblada hacia arriba 35° por la cuerda.
                t = (math.cos(b - muesca - math.pi) - 0.35) / 0.65
                q = (x + rr * math.cos(b) * (1.0 - 0.18 * t), yb + rr * 0.55 * t, z + rr * 0.96 * math.sin(b) * (1.0 - 0.18 * t))
            verts.append(q)
        cara_hacia(p, verts, [[0, i + 1, i + 2] for i in range(n)], "Nenufar", ARR, nc=(x, -1.5, z))
    # Flor: corona de fuera abierta, corona de dentro levantada y botón.
    cx, cz = 0.04, -0.02
    for (cuantos, grados, tam, fase) in ((8, 62.0, 0.11, 0.0), (6, 34.0, 0.09, 0.4)):
        for i in range(cuantos):
            a = 2.0 * math.pi * i / cuantos + fase
            d = Vector((math.cos(a), 0.0, math.sin(a)))
            th = math.radians(grados)
            punta = d * math.sin(th) + ARR * math.cos(th)
            mira = -d * math.cos(th) + ARR * math.sin(th)
            base = Vector((cx, 0.03, cz)) + d * 0.015
            n_, t_, s_ = marco(mira, punta)
            c = base + punta * (0.45 * tam)
            vs = [tuple(c + s_ * (u * tam) + t_ * ((v - 0.45) * tam)) for (u, v) in PETALO]
            cara_hacia(p, vs, [list(range(len(PETALO)))], "FlorBlanca", mira, nc=(cx, -0.25, cz), nup=0.3)
    elipsoide(p, (cx, 0.065, cz), 0.025, "FlorCentro", subdiv=1)
    return p


if quiero("Nenufares"):
    nenufares()


termina_corazon(collection_name="CorazonVegetacion", view="sur", fondo=FONDO_BOSQUE)
