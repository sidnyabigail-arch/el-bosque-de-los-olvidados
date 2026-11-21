"""Kit de fauna del Sendero de las piedras blancas (El bosque de los olvidados, C01) → Sendero_Fauna.fbx.

La pintura (Art/Regions/conceptos-v1/01-SenderoValadara.png) no enseña estos animales: la referencia es el estilo
de las piezas del proyecto (formas claras, colores planos por material). Los personajes del mundo son animales
antropomórficos (zorros, tejones, conejos, sapos, polillas): la fauna silvestre es de otras especies.

    ~/blender/blender --background --factory-startup --python Art/scripts/sendero_fauna.py -- \
        Art/Sendero/sendero_fauna_v1.blend Art/Sendero/fbx/Sendero_Fauna.fbx

Con FAUNA_VISTAS=<carpeta> saca además, en la misma ejecución, dos vistas ampliadas de cada pieza
(<pieza>_<vista>.png) y su montaje cmp_<Pieza>.jpg (las dos lado a lado), que es lo que busca
tools/region/piezas.sh. FAUNA_VISTAS_SOLO="Pajaro,Pez" las limita.

Piezas (coordenadas de Unity: x este, y arriba, z norte, metros; frente de cada animal hacia +z, porque el
constructor los orienta con LookRotation hacia donde huyen):
- Pajaro_Posado_A (petirrojo, erguido) y Pajaro_Posado_B (carbonero, agachado picoteando): 0,16 de largo;
  origen en el suelo bajo las patas.
- Pajaro_Vuelo: el petirrojo con las alas abiertas en V (0,30 de envergadura, a lo largo de x: Unity estira x
  para el aleteo), patas recogidas y cola abierta; origen en el centro del cuerpo, y = 0 bajo el vientre.
- Caracol (0,09; concha en espiral con banda clara, dos antenas) y Escarabajo (0,05; élitros verdes con surco,
  seis patas, cuernecillo): origen en el suelo.
- Libelula: cuerpo de 0,08 y cuatro alas extendidas; origen en el centro de su caja.
- Pez_A (0,18, truchilla con banda rosada) y Pez_B (0,12, piscardo con banda oscura): cuerpo en S, origen en el
  centro del cuerpo.
Topes: 400 triángulos los pájaros, 250 los demás.

Cómo está hecho: todo es `piel`, una superficie por anillos con un material por cara. Cuerpos, cabezas, colas y
alas son anillos (elipses o rombos) a lo largo de un eje: la silueta sale de los radios de cada anillo y los
colores, de bandas y sectores del anillo (el pecho naranja, la banda de la concha, la raya del pez), con lindes
limpias y sin textura. Las alas de la libélula y las aletas son láminas de una cara (materiales de dos caras).
"""

import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kit_formas import *  # noqa: E402,F401,F403


def srgb(r, g, b):
    """Color sRGB 0–255 → lineal, que es como van los de MATERIALS (la vista los aclara)."""
    return tuple(round((c / 255.0) ** 2.2, 4) for c in (r, g, b))


# Claves nuevas. Los colores de juego los pone la tabla de Unity; estos (sRGB entre paréntesis) son los de la vista
# previa y los que se proponen para el juego, en la gama cálida de la pintura.
COLORES = {
    # Pájaros. Todo de una cara (sólidos cerrados).
    "FaunaPlumaParda": (128, 96, 62),        # petirrojo: dorso, píleo y coberteras
    "FaunaAlaParda": (92, 68, 46),           # petirrojo: rémiges y cola, más oscuras
    "FaunaPechoNaranja": (226, 112, 44),     # petirrojo: cara y pecho
    "FaunaVientreClaro": (236, 226, 206),    # vientre del petirrojo, mejillas y franja del ala del carbonero
    "FaunaPlumaNegra": (34, 34, 40),         # carbonero: capirote, babero y corbata
    "FaunaPlumaAzul": (104, 136, 168),       # carbonero: dorso y coberteras, gris azulado
    "FaunaPlumaPizarra": (66, 78, 96),       # carbonero: rémiges y cola
    "FaunaVientreAmarillo": (236, 198, 58),  # carbonero: pecho y vientre
    "FaunaPico": (44, 38, 36),               # picos
    "FaunaPata": (132, 108, 98),             # patas (pardo rosado grisáceo, vale para los dos)
    "FaunaOjo": (14, 12, 14),                # ojos de pájaro, de caracol y de pez (brilla un poco)
    # Caracol.
    "FaunaConcha": (138, 88, 52),            # concha parda
    "FaunaConchaBanda": (226, 196, 140),     # banda clara de la espiral y labio de la boca
    "FaunaCaracol": (150, 132, 112),         # cuerpo y antenas, gris pardo
    # Escarabajo.
    "FaunaElitro": (34, 86, 52),             # élitros y pronoto, verde oscuro BRILLANTE (especular, no emisivo)
    "FaunaEscarabajo": (30, 28, 26),         # cabeza, cuerno, vientre y patas
    # Libélula.
    "FaunaLibelula": (44, 150, 176),         # abdomen turquesa
    "FaunaLibelulaVerde": (120, 172, 84),    # tórax verde
    "FaunaLibelulaOscura": (26, 36, 46),     # raya dorsal, punta del abdomen y pterostigma
    "FaunaOjoLibelula": (40, 92, 120),       # ojos compuestos, azul verdoso oscuro
    "FaunaAlaLibelula": (214, 232, 240),     # alas: DOS CARAS y TRANSLÚCIDAS (alfa ~0,35), con un brillo tenue
    # Peces.
    "FaunaPezDorso": (98, 104, 58),          # dorso oliva (y la banda oscura del piscardo)
    "FaunaPezPlata": (196, 202, 198),        # costados plateados (brillo especular)
    "FaunaPezRosa": (214, 142, 132),         # banda rosada de la truchilla
    "FaunaAleta": (156, 146, 112),           # aletas: DOS CARAS, algo translúcidas (alfa ~0,8)
}
MATERIALS.update({k: srgb(*v) for k, v in COLORES.items()})

TOPES = {"Pajaro_": 400}
TOPE_RESTO = 250
X = Vector((1.0, 0.0, 0.0))


# ================================================================ La piel: superficies por anillos


def _newell(pts):
    n = Vector()
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


def piel(p, anillos, color, ini="tapa", fin="tapa", liso=True, cerrado=True, cara=None, ref_ini=None, ref_fin=None):
    """Superficie por anillos (listas de puntos de la misma longitud, en coordenadas de la pieza), con un material por
    cara: `color(i, k, centro, normal)` → clave (i = tramo entre el anillo i y el i+1, −1 y len−1 para las puntas;
    k = lado del anillo; centro y normal hacia fuera, en coordenadas de la pieza). Cada extremo se cierra con
    "tapa" (el polígono del anillo), con un punto (abanico en punta) o queda "abierto". Las caras miran hacia fuera
    del eje; con `cerrado=False` los anillos son líneas abiertas (una lámina) y miran hacia `cara`. `ref_ini` y
    `ref_fin` cambian el punto «de dentro» de cada extremo (una punta hundida, como la boca de la concha)."""
    n = len(anillos[0])
    A = [[Vector(q) for q in a] for a in anillos]
    medios = [sum(a, Vector()) / n for a in A]
    pts = [q for a in A for q in a]
    caras = []
    lados = n if cerrado else n - 1
    for i in range(len(A) - 1):
        ref = (medios[i] + medios[i + 1]) / 2
        for k in range(lados):
            j = (k + 1) % n
            caras.append(([i * n + k, i * n + j, (i + 1) * n + j, (i + 1) * n + k], ref, i, k))
    for extremo, ia, ic, vecino, ref in ((ini, 0, -1, 1, ref_ini), (fin, len(A) - 1, len(A) - 1, len(A) - 2, ref_fin)):
        if extremo == "abierto":
            continue
        if extremo == "tapa":
            if cerrado and n >= 3:
                dentro = Vector(ref) if ref is not None else (medios[vecino] if len(A) > 1 else medios[ia])
                caras.append(([ia * n + k for k in range(n)], dentro, ic, -1))
            continue
        pts.append(Vector(extremo))
        punta = len(pts) - 1
        dentro = Vector(ref) if ref is not None else medios[ia]
        for k in range(lados):
            caras.append(([ia * n + k, ia * n + (k + 1) % n, punta], dentro, ic, k))
    vs = [p.bm.verts.new(U(*p.T(tuple(q)))) for q in pts]
    hechas = []
    for (idx, ref, i, k) in caras:
        cu = [pts[m] for m in idx]
        centro = sum(cu, Vector()) / len(cu)
        nu = _newell(cu)
        hacia = Vector(cara) if (cara is not None and not cerrado) else centro - ref
        if nu.dot(hacia) < 0.0:
            nu = -nu
        mat = color(i, k, centro, nu.normalized() if nu.length > 1e-12 else nu)
        cb = [vs[m].co for m in idx]
        nb = _newell(cb)
        hb = (U(*p.T(tuple(centro + hacia))) - U(*p.T(tuple(centro)))) if (cara is not None and not cerrado) else \
            (sum(cb, Vector()) / len(cb) - U(*p.T(tuple(ref))))
        orden = idx if nb.dot(hb) >= 0.0 else list(reversed(idx))
        try:
            f = p.bm.faces.new([vs[m] for m in orden])
        except ValueError:
            continue
        f.material_index = p.slot(mat)
        f.smooth = liso
        hechas.append(f)
    return hechas


def uno(mat):
    """Color de toda una piel."""
    return lambda i, k, c, n: mat


def marco(t, lado=None, arriba=None):
    """Ejes (lado, arriba) de un anillo perpendicular a `t`. Con `arriba` el lado es `arriba × t`; si no, el lado es
    `lado` (por defecto +x: animales simétricos) y el arriba, `t × lado`. El arriba del anillo nunca mira al suelo:
    el ángulo 90° es siempre el lomo, vaya el eje hacia +z o hacia −z."""
    t = Vector(t).normalized()
    if arriba is not None:
        l = Vector(arriba).cross(t).normalized()
    else:
        l = Vector(lado if lado is not None else X)
        l = (l - t * l.dot(t)).normalized()
    a = t.cross(l).normalized()
    if a.y < -1e-6:
        a = -a
    return l, a


def elipse(c, t, rx, up, dn, segs, fase, lado=None, arriba=None, ancho_abajo=1.0, angulos=None):
    """Anillo elíptico alrededor de `c`, perpendicular a `t`: semiancho rx, semialto `up` por arriba y `dn` por abajo.
    `ancho_abajo` ensancha la mitad de abajo (el pie del caracol). `angulos` (grados) reparte los vértices a mano
    (una banda estrecha en el costado de un pez); si no, `segs` vértices iguales desde `fase`."""
    l, a = marco(t, lado, arriba)
    c = Vector(c)
    out = []
    for ang in (angulos or [fase + 360.0 * k / segs for k in range(segs)]):
        ang = math.radians(ang)
        s, co = math.sin(ang), math.cos(ang)
        out.append(c + l * (rx * co * (1.0 if s >= 0 else ancho_abajo)) + a * ((up if s >= 0 else dn) * s))
    return out


def tangentes(cs):
    cs = [Vector(c) for c in cs]
    out = []
    for i in range(len(cs)):
        d = cs[min(i + 1, len(cs) - 1)] - cs[max(i - 1, 0)]
        out.append(d.normalized())
    return out


def tronco(p, secciones, segs, fase, color, ini, fin, lado=None, arriba=None, liso=True, ancho_abajo=1.0, angulos=None):
    """Cuerpo por secciones [(centro, rx, up, dn)]: anillos perpendiculares al eje que pasa por los centros.
    `color(i, ang, centro, normal)` recibe el ángulo (grados) del centro de cada cara: 90 = arriba del eje,
    270 = abajo, 0 y 180 = los costados."""
    cs = [s[0] for s in secciones]
    ts = tangentes(cs)
    anillos = [elipse(c, t, rx, up, dn, segs, fase, lado=lado, arriba=arriba, ancho_abajo=ancho_abajo, angulos=angulos)
               for (c, rx, up, dn), t in zip(secciones, ts)]
    angs = angulos or [fase + 360.0 * k / segs for k in range(segs)]
    n = len(angs)

    def col(i, k, c, nn):
        if k < 0:
            return color(i, None, c, nn)
        a0, a1 = angs[k], angs[(k + 1) % n]
        if a1 <= a0:
            a1 += 360.0
        return color(i, ((a0 + a1) / 2) % 360.0, c, nn)

    return piel(p, anillos, col, ini=ini, fin=fin, liso=liso)


def cuenta(p, centro, r, hacia, mat, lados=5, plano=0.75):
    """Ojo: cuenta abombada de `lados` lados que asoma hacia `hacia`. 2·lados triángulos."""
    d = Vector(hacia).normalized()
    c = Vector(centro)
    l, a = marco(d, arriba=(0.0, 1.0, 0.0) if abs(d.y) < 0.9 else (0.0, 0.0, 1.0))
    anillo = [c + (l * math.cos(2 * math.pi * k / lados) + a * math.sin(2 * math.pi * k / lados)) * r for k in range(lados)]
    piel(p, [anillo], uno(mat), ini=tuple(c - d * (r * 0.5)), fin=tuple(c + d * (r * plano)))


def palo(p, puntos, radios, mat, lados=3, ini="abierto", fin="tapa", liso=True):
    """Tubo fino (patas, antenas, cuernos) por puntos dados, con un radio por punto; `fin` puede ser una punta."""
    ts = tangentes(puntos)
    anillos = [elipse(c, t, r, r, r, lados, 90.0, arriba=(0.0, 1.0, 0.0) if abs(t.y) < 0.95 else (0.0, 0.0, 1.0))
               for c, t, r in zip(puntos, ts, radios)]
    piel(p, anillos, uno(mat), ini=ini, fin=fin, liso=liso)


def lamina_tris(p, puntos, tris, mat, cara, liso=False):
    """Lámina de una cara a partir de puntos y triángulos dados, todos mirando hacia `cara`."""
    pts = [Vector(q) for q in puntos]
    vs = [p.bm.verts.new(U(*p.T(tuple(q)))) for q in pts]
    for t in tris:
        idx = list(t)
        c = sum((pts[m] for m in idx), Vector()) / 3
        hacia_b = U(*p.T(tuple(c + Vector(cara)))) - U(*p.T(tuple(c)))
        if _newell([vs[m].co for m in idx]).dot(hacia_b) < 0.0:
            idx.reverse()
        try:
            f = p.bm.faces.new([vs[m] for m in idx])
        except ValueError:
            continue
        f.material_index = p.slot(mat)
        f.smooth = liso


# ================================================================ Pájaros
#
# Rasgos de un pajarillo de bosque, en este orden de peso para leerlo de lejos:
#  1. Cuerpo rechoncho en huevo y cabeza redonda grande, sin cuello a la vista: una sola silueta.
#  2. Pico corto y fino, oscuro.
#  3. Ojo grande y negro, en el costado de la cabeza.
#  4. Cola recta que sale de la rabadilla, más larga que el pico.
#  5. Alas plegadas en el costado, en punta hacia atrás, cruzando sobre la raíz de la cola.
#  6. Patas finas con el talón hacia atrás y cuatro dedos (tres delante, uno detrás).
#  7. El color por zonas, que da la especie:
#     A, petirrojo: dorso y píleo pardos, cara y pecho naranjas, vientre claro; rémiges y cola más oscuras.
#     B, carbonero: capirote, babero y corbata negros, mejillas blancas, dorso y alas gris azulado con una franja
#        blanca, pecho y vientre amarillos.
#  8. La postura: A erguido (cuerpo a 28°, cabeza alta); B agachado picoteando (cuerpo hacia delante, cola
#     levantada, pico en el suelo).


class Cuerpo:
    """Marco de un volumen: centro, eje (de atrás adelante) y arriba, girado `angulo` grados sobre x."""

    def __init__(self, centro, angulo):
        a = math.radians(angulo)
        self.c = Vector(centro)
        self.e = Vector((0.0, math.sin(a), math.cos(a)))
        self.u = Vector((0.0, math.cos(a), -math.sin(a)))

    def en(self, s, h=0.0, x=0.0):
        return self.c + self.e * s + self.u * h + X * x


# Secciones del cuerpo (s a lo largo del eje, h, rx, arriba, abajo) y de la cabeza, en sus marcos.
CUERPO_PAJARO = [(-0.037, 0.004, 0.010, 0.008, 0.009), (-0.028, 0.001, 0.020, 0.017, 0.020), (-0.015, 0.0, 0.027, 0.024, 0.029),
                 (0.000, 0.0, 0.030, 0.026, 0.031), (0.014, 0.0, 0.028, 0.023, 0.029)]
CABEZA_PAJARO = [(-0.010, -0.002, 0.020, 0.019, 0.019), (0.001, 0.0, 0.0205, 0.020, 0.0175), (0.011, -0.001, 0.0145, 0.014, 0.0125)]
# Ala plegada (lado +x), en el marco del cuerpo: (s, h del canto de arriba, x, h del de abajo, x, grueso). El tramo 1
# es estrecho: es la franja blanca del carbonero.
ALA_PLEGADA = [(0.012, 0.015, 0.0215, 0.001, 0.0265, 0.003), (0.000, 0.017, 0.0235, -0.012, 0.0295, 0.004),
               (-0.005, 0.0168, 0.0235, -0.0125, 0.0295, 0.004), (-0.017, 0.0145, 0.0225, -0.0125, 0.0285, 0.004),
               (-0.031, 0.0105, 0.018, -0.007, 0.021, 0.003), (-0.044, 0.0065, 0.012, -0.002, 0.0135, 0.002)]
ALA_PLEGADA_PUNTAS = ((0.019, 0.009, 0.021), (-0.053, 0.004, 0.0085))


def sector(ang):
    """Sector de una cara del anillo de 8 lados (fase 22,5°): «lomo» (90), «alto» (45, 135), «costado» (0, 180),
    «bajo» (225, 315), «vientre» (270); None para las tapas."""
    if ang is None:
        return None
    a = round(ang / 45.0) * 45 % 360
    return {90: "lomo", 45: "alto", 135: "alto", 0: "costado", 180: "costado", 225: "bajo", 315: "bajo", 270: "vientre"}[a]


# Zonas por tramo del cuerpo del pájaro: 0–3 cuerpo (de la rabadilla al pecho), 4 pecho → cuello, 5 cuello → nuca,
# 6 nuca → coronilla, 7 coronilla → cara, 8 punta de la cara; −1 la rabadilla. Cada fila: lomo, alto, costado,
# bajo, vientre.
PP, PN, VC = "FaunaPlumaParda", "FaunaPechoNaranja", "FaunaVientreClaro"
ZONAS_PETIRROJO = {
    0: (PP, PP, PP, VC, VC), 1: (PP, PP, PP, VC, VC), 2: (PP, PP, PP, PN, VC), 3: (PP, PP, PN, PN, PN),
    4: (PP, PP, PN, PN, PN), 5: (PP, PP, PN, PN, PN), 6: (PP, PP, PN, PN, PN), 7: (PP, PN, PN, PN, PN), 8: (PN,) * 5}
NE, AZ, AM = "FaunaPlumaNegra", "FaunaPlumaAzul", "FaunaVientreAmarillo"
ZONAS_CARBONERO = {
    0: (AZ, AZ, AZ, AM, NE), 1: (AZ, AZ, AM, AM, NE), 2: (AZ, AZ, AM, AM, NE), 3: (AZ, AZ, AM, AM, NE),
    4: (AZ, AZ, AM, AM, NE), 5: (NE, NE, NE, NE, NE), 6: (NE, NE, VC, VC, NE), 7: (NE, NE, VC, NE, NE), 8: (NE,) * 5}
ORDEN_SECTOR = ("lomo", "alto", "costado", "bajo", "vientre")


def zonas(tabla, rabadilla):
    def color(i, ang, c, n, n_cuerpo):
        if i < 0:
            return rabadilla
        fila = tabla[min(i, max(tabla))]
        s = sector(ang)
        return fila[ORDEN_SECTOR.index(s)] if s else fila[0]
    return color


color_petirrojo = zonas(ZONAS_PETIRROJO, PP)
color_carbonero = zonas(ZONAS_CARBONERO, AZ)


def cuerpo_pajaro(p, cu, ca, color, escala=1.0):
    """Cuerpo, cuello y cabeza en una sola piel de 8 lados: de la rabadilla a la cara."""
    secs = [(cu.en(s, h), rx * escala, up * escala, dn * escala) for (s, h, rx, up, dn) in CUERPO_PAJARO]
    cab = [(ca.en(s, h), rx * escala, up * escala, dn * escala) for (s, h, rx, up, dn) in CABEZA_PAJARO]
    # Cuello: entre el pecho y la nuca, algo hacia la garganta.
    a, b = secs[-1], cab[0]
    cuello = ((a[0] + b[0]) / 2 + (cu.u + ca.u) * (-0.0015 * escala), (a[1] + b[1]) / 2 * 0.93, (a[2] + b[2]) / 2 * 0.95,
              (a[3] + b[3]) / 2 * 0.95)
    secs = secs + [cuello] + cab
    n_cuerpo = len(CUERPO_PAJARO) - 1
    tronco(p, secs, 8, 22.5, lambda i, ang, c, n: color(i, ang, c, n, n_cuerpo),
           ini=tuple(cu.en(-0.048, 0.004)), fin=tuple(ca.en(0.0165, -0.0015)))


def pico(p, ca, largo, ancho, alto, baja=0.0):
    raiz = ca.en(0.0145, -0.0015)
    anillo = [raiz + X * ancho, raiz + ca.u * alto, raiz - X * ancho, raiz - ca.u * (alto * 0.9)]
    punta = ca.en(0.0145 + largo, -0.0015 - baja)
    piel(p, [anillo], uno("FaunaPico"), ini="tapa", fin=tuple(punta), liso=False)


def ojos(p, ca, r=0.0042, s=0.0035, h=0.0035, x=0.0158):
    for lado in (-1.0, 1.0):
        centro = ca.en(s, h, lado * x)
        hacia = X * lado * 0.85 + ca.e * 0.42 + ca.u * 0.18
        cuenta(p, centro, r, hacia, "FaunaOjo", lados=5, plano=0.7)


def cola(p, cu, angulo, largo, estaciones, color, raiz=(-0.036, 0.004)):
    """Cola: losa en rombo que sale de la rabadilla. `angulo` (grados) la levanta respecto al eje del cuerpo;
    `estaciones` = [(fracción del largo, semiancho, semigrueso)]."""
    a = math.radians(angulo)
    d = -cu.e * math.cos(a) + cu.u * math.sin(a)
    nn = cu.u * math.cos(a) + cu.e * math.sin(a)
    r = cu.en(*raiz)
    anillos = []
    for (f, w, th) in estaciones:
        c = r + d * (largo * f)
        anillos.append([c + X * w, c + nn * th, c - X * w, c - nn * th])
    piel(p, anillos, color, ini="tapa", fin="tapa", liso=False)


def ala_plegada(p, cu, color, escala=1.0, fuera=0.0025):
    """Alas plegadas en los costados; `fuera` las separa del cuerpo lo justo para que no asome a través."""
    for lado in (-1.0, 1.0):
        anillos = []
        for (s, hu, xu, hl, xl, th) in ALA_PLEGADA:
            su = cu.en(s, hu * escala, lado * (xu * escala + fuera))
            lo = cu.en(s, hl * escala, lado * (xl * escala + fuera))
            v = lo - su
            nn = v.cross(cu.e).normalized()
            if nn.x * lado < 0:
                nn = -nn
            m = (su + lo) / 2
            anillos.append([su, m + nn * th, lo, m - nn * th * 0.5])
        (s0, h0, x0), (s1, h1, x1) = ALA_PLEGADA_PUNTAS
        piel(p, anillos, color, ini=tuple(cu.en(s0, h0 * escala, lado * (x0 * escala + fuera))),
             fin=tuple(cu.en(s1, h1 * escala, lado * (x1 * escala + fuera * 0.5))), liso=False)


def pata(p, cadera, talon, pie, dedos=True, giro=0.0, abre=1.0):
    """Pata fina: muslo escondido en la pluma, tarso del talón al pie y cuatro dedos (tres delante, uno detrás)."""
    palo(p, [cadera, talon, pie], [0.0032, 0.0023, 0.0019], "FaunaPata", lados=4, ini="abierto",
         fin=tuple(Vector(pie) - Vector((0.0, 0.0018, 0.0))))
    if not dedos:
        return
    base = Vector(pie) - Vector((0.0, 0.0012, 0.0))
    for (rumbo, largo) in ((-26.0 * abre, 0.0115), (0.0, 0.013), (26.0 * abre, 0.0115), (180.0, 0.0085)):
        a = math.radians(rumbo + giro)
        d = Vector((math.sin(a), 0.0, math.cos(a)))
        punta = base + d * largo
        punta.y = 0.0007
        raiz = base + d * 0.0015
        l, up = marco(d, arriba=(0.0, 1.0, 0.0))
        anillo = [raiz + l * 0.0015, raiz + up * 0.0016, raiz - l * 0.0015]
        piel(p, [anillo], uno("FaunaPata"), ini="abierto", fin=tuple(punta), liso=False)


def color_ala(primarias, coberteras, franja=None):
    """Ala plegada: el hombro (coberteras) de un color y desde el tramo 2 las rémiges de otro; `franja` = color del
    tramo 1, estrecho (la franja blanca del carbonero)."""
    def col(i, k, c, n):
        if i == 1:
            return franja or coberteras
        return coberteras if i <= 0 else primarias
    return col


ESCALA_POSADO = 1.06     # para los 0,13 m de alto del petirrojo


def pajaro_posado_a():
    """Petirrojo erguido."""
    p = piece("Pajaro_Posado_A")
    p.push(scale=ESCALA_POSADO)
    cu = Cuerpo((0.0, 0.064, -0.008), 30.0)
    ca = Cuerpo((0.0, 0.1055, 0.035), 6.0)
    cuerpo_pajaro(p, cu, ca, color_petirrojo)
    pico(p, ca, 0.0125, 0.0034, 0.003, baja=0.0012)
    ojos(p, ca)
    # Cola algo levantada sobre la línea del cuerpo, corta y ancha, de corte recto: así no sigue la punta del ala.
    cola(p, cu, 20.0, 0.044, [(0.0, 0.0065, 0.004), (0.45, 0.0125, 0.003), (1.0, 0.0160, 0.0019)], uno("FaunaAlaParda"),
         raiz=(-0.034, 0.006))
    ala_plegada(p, cu, color_ala("FaunaAlaParda", "FaunaPlumaParda"))
    for lado in (-1.0, 1.0):
        cadera = cu.en(0.006, -0.018, lado * 0.010)
        pata(p, tuple(cadera), (lado * 0.0115, 0.025, cadera.z - 0.006), (lado * 0.0125, 0.0045, cadera.z + 0.003),
             giro=lado * 8.0)
    p.pop()
    return p


def pajaro_posado_b():
    """Carbonero agachado, picoteando el suelo: cuerpo hacia delante, cola alta, pico abajo."""
    p = piece("Pajaro_Posado_B")
    p.push(scale=ESCALA_POSADO)
    cu = Cuerpo((0.0, 0.052, -0.012), -12.0)
    ca = Cuerpo((0.0, 0.031, 0.043), -55.0)
    cuerpo_pajaro(p, cu, ca, color_carbonero)
    pico(p, ca, 0.0100, 0.0038, 0.0036, baja=0.0005)
    ojos(p, ca)
    cola(p, cu, 16.0, 0.05, [(0.0, 0.0062, 0.004), (0.45, 0.0115, 0.003), (1.0, 0.0145, 0.0019)], uno("FaunaPlumaPizarra"))
    ala_plegada(p, cu, color_ala("FaunaPlumaPizarra", "FaunaPlumaAzul", franja="FaunaVientreClaro"))
    for lado in (-1.0, 1.0):
        cadera = cu.en(0.006, -0.018, lado * 0.010)
        pata(p, tuple(cadera), (lado * 0.0125, 0.019, cadera.z - 0.007), (lado * 0.0135, 0.0045, cadera.z + 0.004),
             giro=lado * 10.0)
    p.pop()
    return p


# Ala abierta del pájaro en vuelo (lado +x): (distancia por la envergadura desde el hombro, z del borde de ataque,
# z del borde de salida, grueso). Desde 0,085 son las primarias, con los «dedos» del borde de salida.
ALA_ABIERTA = [(0.000, 0.024, -0.020, 0.0035), (0.030, 0.034, -0.034, 0.0032), (0.060, 0.037, -0.039, 0.0028),
               (0.086, 0.033, -0.043, 0.0024), (0.099, 0.029, -0.032, 0.002), (0.110, 0.025, -0.042, 0.0018),
               (0.121, 0.019, -0.030, 0.0016), (0.132, 0.012, -0.037, 0.0014), (0.142, 0.004, -0.026, 0.0012)]
ALA_ABIERTA_PUNTA = (0.150, -0.016)


def ala_abierta(p, hombro, diedro, lado):
    a = math.radians(diedro)
    envergadura = Vector((lado * math.cos(a), math.sin(a), 0.0))
    nn = Vector((-lado * math.sin(a), math.cos(a), 0.0))
    h = Vector(hombro)
    h.x *= lado
    anillos = []
    for (d, le, te, th) in ALA_ABIERTA:
        c = h + envergadura * d
        A, B = c + Vector((0.0, 0.0, le)), c + Vector((0.0, 0.0, te))
        m = (A + B) / 2
        anillos.append([A, m + nn * th, B, m - nn * th * 0.6])
    d, z = ALA_ABIERTA_PUNTA
    punta = h + envergadura * d + Vector((0.0, 0.0, z))

    def col(i, k, c, n):
        if n.y < 0.0:                            # por debajo, más claro
            return "FaunaPlumaParda"
        if ALA_ABIERTA[min(max(i, 0), len(ALA_ABIERTA) - 1)][0] >= 0.086 or i >= len(ALA_ABIERTA) - 1:
            return "FaunaAlaParda"               # primarias
        return "FaunaPlumaParda" if k == 0 else "FaunaAlaParda"   # coberteras delante, rémiges detrás

    piel(p, anillos, col, ini="tapa", fin=tuple(punta), liso=False)


def pajaro_vuelo():
    """El petirrojo en vuelo: cuerpo tendido, alas abiertas en V, cola abierta, patas recogidas."""
    p = piece("Pajaro_Vuelo")
    k = 0.92
    cu = Cuerpo((0.0, 0.0285, -0.004), 4.0)
    ca = Cuerpo((0.0, 0.040, 0.037), 2.0)
    cuerpo_pajaro(p, cu, ca, color_petirrojo, escala=k)
    pico(p, ca, 0.013, 0.0032, 0.0029, baja=0.001)
    ojos(p, ca, x=0.0148, h=0.003)
    # Cola abierta en abanico, de corte recto.
    cola(p, cu, 4.0, 0.05, [(0.0, 0.006, 0.0035), (0.45, 0.014, 0.0028), (1.0, 0.025, 0.0018)], uno("FaunaAlaParda"))
    for lado in (-1.0, 1.0):
        ala_abierta(p, (0.012, 0.041, 0.0), 24.0, lado)
        # Patas recogidas hacia atrás bajo el vientre.
        palo(p, [(lado * 0.007, 0.009, 0.004), (lado * 0.008, 0.004, -0.006), (lado * 0.0085, 0.0035, -0.014)],
             [0.003, 0.0022, 0.0018], "FaunaPata", lados=3, fin=(lado * 0.0085, 0.004, -0.019))
    return p


# ================================================================ Caracol
#
# Rasgos: concha en espiral bien marcada, más alta que el cuerpo, con la espiral a la vista desde los dos lados;
# parda con una banda clara que sigue la vuelta y el labio claro en la boca; cuerpo largo y bajo de suela plana
# que sale por delante y asoma por detrás en punta; cabeza alzada con dos antenas largas con el ojo en la punta (los
# dos tentáculos cortos no caben en el tope y de lejos no se ven).


def concha(p, centro, R_boca, W, vueltas, ancho, espira, psi_boca, segs=5):
    """Concha en espiral logarítmica: un tubo que crece `W` veces por vuelta y toca la vuelta anterior. El eje de la
    espiral va según x; la boca está en el ángulo `psi_boca` (grados en el plano yz: 0 = +z, 90 = +y, 270 = −y).
    `ancho` ensancha la sección según el eje (concha globosa); `espira` desplaza el ápice según x (cono de la espira)."""
    k = math.log(W) / (2.0 * math.pi)
    cc = math.tanh(math.pi * k)
    total = vueltas * 360.0
    # Ángulos (hacia atrás desde la boca) de cada anillo: uno a 7° para el labio, cada 45° la última vuelta, cada 90°
    # la anterior y de un salto hasta el ápice.
    pasos = [0.0, 7.0]
    th = 45.0
    while th < total - 1e-6:
        pasos.append(th)
        th += 45.0 if th < 360.0 else (90.0 if th < 720.0 else 150.0)
    pasos.append(total)
    centro = Vector(centro)
    anillos, datos = [], []
    for atras in reversed(pasos):               # del ápice a la boca
        u = 1.0 - atras / total
        R = R_boca * W ** (-atras / 360.0)
        r = cc * R
        psi = math.radians(psi_boca - atras)
        radial = Vector((0.0, math.sin(psi), math.cos(psi)))
        C = centro + radial * R + X * (espira * (1.0 - u))
        anillo = []
        for s in range(segs):
            phi = math.radians(54.0 + 360.0 * s / segs) if segs == 5 else math.radians(90.0 + 360.0 * (s + 0.5) / segs)
            anillo.append(C + X * (ancho * r * math.cos(phi)) + radial * (r * math.sin(phi)))
        anillos.append(anillo)
        datos.append(C)
    apice = datos[0] + X * 0.0015

    def col(i, kk, c, n):
        if i == len(anillos) - 1:
            return "FaunaConcha"                # la boca, hueca
        if i == len(anillos) - 2:
            return "FaunaConchaBanda"           # labio de la boca
        if kk in (1, 4) and i >= 2:             # a cada lado, junto a la periferia de cada vuelta: la banda clara
            return "FaunaConchaBanda"
        return "FaunaConcha"

    # La boca: un embudo que se hunde en la vuelta (una tapa plana se leía como una placa pegada).
    sale = (datos[-1] - datos[-2]).normalized()
    r_boca = cc * R_boca
    piel(p, anillos, col, ini=tuple(apice), fin=tuple(datos[-1] - sale * (r_boca * 0.9)), liso=True,
         ref_fin=tuple(datos[-1] - sale * (r_boca * 3.0)))
    return anillos


def caracol():
    p = piece("Caracol")
    # Cuerpo: suela plana, cola en punta detrás, cuello que se alza y cabeza.
    secs = [((0.0, 0.0030, -0.036), 0.0046, 0.0026, 0.0028), ((0.0, 0.0044, -0.025), 0.0074, 0.0038, 0.0040),
            ((0.0, 0.0052, -0.008), 0.0086, 0.0048, 0.0048), ((0.0, 0.0058, 0.012), 0.0080, 0.0052, 0.0054),
            ((0.0, 0.0090, 0.027), 0.0066, 0.0060, 0.0064), ((0.0, 0.0118, 0.035), 0.0058, 0.0052, 0.0054)]
    tronco(p, secs, 5, 54.0, lambda i, ang, c, n: "FaunaCaracol", ini=(0.0, 0.0014, -0.045), fin=(0.0, 0.0108, 0.0405),
           ancho_abajo=1.15)
    # Las dos antenas largas, con el ojo negro en la punta.
    for lado in (-1.0, 1.0):
        palo(p, [(lado * 0.0022, 0.0140, 0.0335), (lado * 0.0050, 0.0225, 0.0385), (lado * 0.0072, 0.0300, 0.0425)],
             [0.0014, 0.0011, 0.0010], "FaunaCaracol", lados=3, fin="abierto")
        cuenta(p, (lado * 0.0074, 0.0312, 0.0432), 0.0019, (lado * 0.3, 0.8, 0.5), "FaunaOjo", lados=4, plano=1.0)
    # Concha sobre el lomo, asentada en él, con la boca abajo y delante. La espira sale hacia −x: de ese lado se ve la
    # espiral en cono; del otro, la espiral plana con el ombligo.
    concha(p, (0.0004, 0.0280, -0.0095), 0.0190, 3.4, 2.4, 1.25, -0.014, 290.0)
    return p


# ================================================================ Escarabajo
#
# Rasgos: dos élitros abombados de verde oscuro brillante con el surco de la sutura en medio (por él se ve el
# vientre negro); pronoto más estrecho y también verde; cabeza negra pequeña con un cuernecillo que se levanta;
# seis patas negras con la rodilla alta, abiertas a los lados.


def escarabajo():
    p = piece("Escarabajo")
    g, y0, top, w = 0.0006, 0.0048, 0.0175, 0.0128
    estaciones = [(0.0065, 0.90, 0.88), (-0.002, 1.0, 1.0), (-0.0125, 0.94, 0.86), (-0.0200, 0.68, 0.58)]
    for lado in (-1.0, 1.0):
        anillos = []
        for (z, sw, sh) in estaciones:
            h = (top - y0) * sh
            perfil = [(g, y0 + 0.0008), (g, y0 + h * 0.97), (g + w * sw * 0.52, y0 + h * 0.97), (g + w * sw * 0.92, y0 + h * 0.62),
                      (g + w * sw * 0.96, y0)]
            anillos.append([Vector((lado * x, y, z)) for (x, y) in perfil])
        piel(p, anillos, uno("FaunaElitro"), ini="tapa", fin=(lado * (g + 0.0032), y0 + 0.0045, -0.0250))
    # Vientre negro (lo que asoma por el surco y bajo los élitros).
    tronco(p, [((0.0, 0.0068, 0.004), 0.0100, 0.0060, 0.0030), ((0.0, 0.0066, -0.009), 0.0105, 0.0065, 0.0030),
               ((0.0, 0.0062, -0.019), 0.0080, 0.0055, 0.0028)], 4, 45.0, lambda i, a, c, n: "FaunaEscarabajo",
           ini=(0.0, 0.0065, 0.0065), fin=(0.0, 0.0060, -0.0235))
    # Pronoto: escudo abombado, más ancho detrás que delante.
    tronco(p, [((0.0, 0.0085, 0.0055), 0.0108, 0.0072, 0.0035), ((0.0, 0.0088, 0.0105), 0.0100, 0.0068, 0.0035),
               ((0.0, 0.0082, 0.0145), 0.0074, 0.0050, 0.0032)], 5, 54.0, lambda i, a, c, n: "FaunaElitro",
           ini="tapa", fin="tapa")
    # Cabeza y cuernecillo.
    tronco(p, [((0.0, 0.0074, 0.0140), 0.0052, 0.0034, 0.0030), ((0.0, 0.0072, 0.0185), 0.0044, 0.0030, 0.0028)], 5, 54.0,
           lambda i, a, c, n: "FaunaEscarabajo", ini="tapa", fin=(0.0, 0.0068, 0.0222))
    palo(p, [(0.0, 0.0090, 0.0172), (0.0, 0.0122, 0.0202), (0.0, 0.0146, 0.0206)], [0.0017, 0.0012, 0.0007], "FaunaEscarabajo",
         lados=3, fin=(0.0, 0.0160, 0.0200))
    # Seis patas: cadera bajo el cuerpo, rodilla alta y por fuera de los élitros, tibia que baja casi a plomo y pie
    # en el suelo, más afuera: el codo se lee de lado y desde arriba.
    for lado in (-1.0, 1.0):
        for (cad, rod, pie) in (((0.004, 0.0062, 0.0100), (0.0150, 0.0140, 0.0160), (0.0185, 0.0003, 0.0250)),
                                ((0.005, 0.0060, 0.0005), (0.0180, 0.0145, 0.0030), (0.0230, 0.0003, 0.0010)),
                                ((0.005, 0.0060, -0.0080), (0.0170, 0.0140, -0.0130), (0.0215, 0.0003, -0.0250))):
            palo(p, [(lado * cad[0], cad[1], cad[2]), (lado * rod[0], rod[1], rod[2]), (lado * pie[0], pie[1], pie[2])],
                 [0.0010, 0.0010, 0.0006], "FaunaEscarabajo", lados=3, ini="abierto", fin="abierto", liso=True)
    return p


# ================================================================ Libélula
#
# Rasgos: abdomen largo y finísimo (dos tercios del largo) con raya dorsal oscura; tórax grueso; ojos compuestos
# enormes que casi se tocan; cuatro alas largas y estrechas extendidas a los lados, transparentes, con el
# pterostigma oscuro cerca de la punta; las de atrás más anchas en la base.


def centrar(p, ejes="xyz"):
    """Lleva el centro de la caja de la pieza al origen en los ejes de Unity pedidos."""
    cos = [de_blender(v.co) for v in p.bm.verts]
    d = Vector()
    for i, eje in enumerate("xyz"):
        if eje in ejes:
            d[i] = -(min(c[i] for c in cos) + max(c[i] for c in cos)) / 2
    mover = U(*d)
    for v in p.bm.verts:
        v.co += mover


def libelula():
    p = piece("Libelula")
    p.push(0.0, 0.0, 0.0)
    secs = [((0.0, 0.0005, 0.0275), 0.0030, 0.0030, 0.0030), ((0.0, 0.0012, 0.0220), 0.0044, 0.0050, 0.0046),
            ((0.0, 0.0006, 0.0130), 0.0042, 0.0046, 0.0044), ((0.0, 0.0000, 0.0065), 0.0024, 0.0024, 0.0024),
            ((0.0, 0.0000, 0.0025), 0.0021, 0.0021, 0.0021), ((0.0, 0.0000, -0.0060), 0.0019, 0.0019, 0.0019),
            ((0.0, -0.0003, -0.0160), 0.0016, 0.0016, 0.0016), ((0.0, -0.0006, -0.0260), 0.0016, 0.0016, 0.0016),
            ((0.0, -0.0009, -0.0350), 0.0017, 0.0017, 0.0017), ((0.0, -0.0012, -0.0410), 0.0014, 0.0014, 0.0014)]

    def col(i, ang, c, n):
        if i <= 2:
            return "FaunaLibelulaVerde"         # frente y tórax
        if i >= len(secs) - 2:
            return "FaunaLibelulaOscura"        # punta del abdomen
        if ang is not None and 60.0 < ang < 120.0:
            return "FaunaLibelulaOscura"        # raya dorsal del abdomen
        return "FaunaLibelula"

    tronco(p, secs, 5, 54.0, col, ini=(0.0, 0.0, 0.0315), fin=(0.0, -0.0013, -0.0455))
    for lado in (-1.0, 1.0):
        cuenta(p, (lado * 0.0030, 0.0018, 0.0300), 0.0040, (lado * 0.8, 0.35, 0.45), "FaunaOjoLibelula", lados=6, plano=0.9)
    # Alas: (raíz z, giro en planta, [(distancia, borde de ataque, borde de salida)]) — láminas de una cara.
    alas = [(0.0205, 7.0, [(0.0, 0.0020, -0.0030), (0.008, 0.0032, -0.0052), (0.022, 0.0036, -0.0058), (0.036, 0.0030, -0.0046),
                           (0.043, 0.0018, -0.0026)], 0.0475),
            (0.0130, -9.0, [(0.0, 0.0020, -0.0060), (0.008, 0.0032, -0.0095), (0.020, 0.0036, -0.0075), (0.034, 0.0030, -0.0052),
                            (0.041, 0.0018, -0.0028)], 0.0455)]
    for (z0, giro, estaciones, largo) in alas:
        for lado in (-1.0, 1.0):
            a = math.radians(giro)
            d = Vector((lado * math.cos(a), math.sin(math.radians(4.0)), math.sin(a)))
            ch = Vector((-lado * math.sin(a) * 0.0, 0.0, 1.0))
            raiz = Vector((lado * 0.0028, 0.0042, z0))
            anillos = []
            for (s, le, te) in estaciones:
                c = raiz + d * s
                anillos.append([c + ch * le, c + ch * ((le + te) / 2), c + ch * te])

            def colw(i, k, c, n, n_est=len(estaciones)):
                return "FaunaLibelulaOscura" if (i == n_est - 2 and k == 0) else "FaunaAlaLibelula"

            piel(p, anillos, colw, ini="abierto", fin=tuple(raiz + d * largo + ch * 0.0), cerrado=False,
                 cara=(0.0, 1.0, 0.0), liso=False)
    p.pop()
    centrar(p)                                   # origen en el centro de su caja
    return p


# ================================================================ Peces
#
# Rasgos: cuerpo fusiforme aplastado de lado, en ligera S; dorso oliva, costados plateados, vientre claro; ojo
# grande y oscuro; aleta caudal ahorquillada, dorsal en lo alto del lomo, pectorales abiertas detrás de la
# cabeza, ventrales y anal. A (truchilla, 0,18): más alta, boca grande, banda rosada por la línea lateral y aleta
# adiposa. B (piscardo, 0,12): más cilíndrico, hocico romo, banda oscura por el costado y cola muy ahorquillada.


PERFIL_A = [(0.00, 0.000, 0.000, 0.000), (0.05, 0.30, 0.34, 0.30), (0.14, 0.55, 0.66, 0.60), (0.27, 0.80, 0.92, 0.86),
            (0.42, 0.88, 1.00, 0.98), (0.58, 0.80, 0.90, 0.88), (0.72, 0.62, 0.70, 0.68), (0.85, 0.40, 0.46, 0.44),
            (0.94, 0.28, 0.33, 0.31), (1.00, 0.24, 0.30, 0.28)]
PERFIL_B = [(0.00, 0.000, 0.000, 0.000), (0.05, 0.45, 0.40, 0.40), (0.15, 0.75, 0.74, 0.74), (0.30, 0.92, 0.95, 0.95),
            (0.45, 0.95, 1.00, 1.00), (0.60, 0.85, 0.88, 0.88), (0.74, 0.65, 0.66, 0.66), (0.86, 0.42, 0.44, 0.44),
            (0.95, 0.28, 0.30, 0.30), (1.00, 0.24, 0.27, 0.27)]


def pez(nombre, L, caudal, alto, ancho, perfil, onda, banda, ahorquillada, adiposa, ojo):
    """Pez de `L` de cuerpo (hocico a raíz de la cola) más `caudal`; `alto` y `ancho` = semialto y semiancho máximos.
    `onda` = (amplitud, fase): la S del cuerpo en x. `banda` = clave de la banda del costado."""
    p = piece(nombre)
    total = L + caudal
    z0 = total / 2                               # hocico en +z, el centro de la caja en el origen
    amp, fase = onda

    def eje(s):
        return Vector((amp * math.sin(math.pi * (1.6 * s + fase)) - amp * math.sin(math.pi * fase), 0.0, z0 - L * s))

    secs = []
    for (s, rx, up, dn) in perfil[1:]:
        secs.append((eje(s), ancho * rx, alto * up, alto * dn))

    def col(i, ang, c, n):
        if ang is None:
            return "FaunaPezPlata"
        if 52.0 < ang < 128.0:
            return "FaunaPezDorso"              # lomo
        if ang < 13.0 or ang > 347.0 or 167.0 < ang < 193.0:
            # Banda del costado: de las agallas a la cola (en el piscardo llega hasta el hocico).
            if 1 <= i <= len(secs) - 2 or (banda == "FaunaPezDorso" and i >= 0):
                return banda
            return "FaunaPezPlata"
        if 232.0 < ang < 308.0:
            return "FaunaVientreClaro"          # vientre
        return "FaunaPezPlata"                  # costados

    # Vértices del anillo a mano: lomo en arista (90°), banda estrecha en cada costado (±12°), vientre en arista.
    angulos = [12.0, 52.0, 90.0, 128.0, 168.0, 192.0, 232.0, 270.0, 308.0, 348.0]
    # Hocico: punta delante; la raíz de la cola queda tapada (la aleta caudal nace ahí).
    tronco(p, secs, 10, 0.0, col, ini=tuple(eje(0.0) + Vector((0.0, -alto * 0.08, 0.0))), fin="tapa", arriba=(0.0, 1.0, 0.0),
           angulos=angulos)
    # Ojos.
    for lado in (-1.0, 1.0):
        c = eje(0.10) + Vector((lado * ancho * 0.50, alto * 0.22, 0.0))
        cuenta(p, c, ojo, (lado * 1.0, 0.15, 0.25), "FaunaOjo", lados=5, plano=0.6)
    # Aleta caudal: en el plano vertical, siguiendo el final de la S.
    raiz = eje(1.0)
    t = (eje(1.0) - eje(0.94)).normalized()
    lado_t = Vector((0.0, 1.0, 0.0)).cross(t).normalized()
    alto_c = alto * (0.95 if ahorquillada > 0.5 else 0.85)
    pts = [raiz + Vector((0.0, alto * 0.26, 0.0)) - t * 0.0, raiz + t * (caudal * 0.98) + Vector((0.0, alto_c * 1.05, 0.0)),
           raiz + t * (caudal * (1.0 - ahorquillada * 0.55)), raiz + t * (caudal * 0.98) - Vector((0.0, alto_c * 1.05, 0.0)),
           raiz - Vector((0.0, alto * 0.26, 0.0))]
    lamina_tris(p, pts, [(0, 1, 2), (0, 2, 4), (4, 2, 3)], "FaunaAleta", lado_t)
    # Dorsal: en lo alto del lomo, alta delante y baja detrás.
    s0, s1 = (0.36, 0.56) if nombre == "Pez_A" else (0.42, 0.58)
    b0, b1 = eje(s0) + Vector((0.0, alto * 0.86, 0.0)), eje(s1) + Vector((0.0, alto * 0.72, 0.0))
    pico_d = eje(s0 + 0.06) + Vector((0.0, alto * 1.75, 0.0))
    fin_d = eje(s1 + 0.02) + Vector((0.0, alto * 1.05, 0.0))
    lamina_tris(p, [b0, pico_d, fin_d, b1], [(0, 1, 3), (1, 2, 3)], "FaunaAleta", lado_t)
    if adiposa:
        a0, a1 = eje(0.80) + Vector((0.0, alto * 0.45, 0.0)), eje(0.86) + Vector((0.0, alto * 0.36, 0.0))
        lamina_tris(p, [a0, eje(0.85) + Vector((0.0, alto * 0.75, 0.0)), a1], [(0, 1, 2)], "FaunaAleta", lado_t)
    # Anal, abajo detrás.
    c0, c1 = eje(0.68) + Vector((0.0, -alto * 0.62, 0.0)), eje(0.80) + Vector((0.0, -alto * 0.42, 0.0))
    lamina_tris(p, [c0, eje(0.74) + Vector((0.0, -alto * 1.25, 0.0)), eje(0.83) + Vector((0.0, -alto * 0.8, 0.0)), c1],
                [(0, 1, 3), (1, 2, 3)], "FaunaAleta", lado_t)
    # Pectorales y ventrales, abiertas hacia los lados y atrás.
    for lado in (-1.0, 1.0):
        for (s, h, largo, abre, baja) in ((0.25, -0.45, 0.13, 0.75, 0.25), (0.50, -0.85, 0.09, 0.55, 0.35)):
            r0 = eje(s) + Vector((lado * ancho * 0.55, alto * h, 0.0))
            r1 = eje(s + 0.05) + Vector((lado * ancho * 0.5, alto * (h - 0.05), 0.0))
            d = Vector((lado * abre, -baja, -1.0)).normalized()
            punta = r0 + d * (L * largo)
            punta2 = r1 + d * (L * largo * 0.6)
            lamina_tris(p, [r0, punta, punta2, r1], [(0, 1, 2), (0, 2, 3)], "FaunaAleta", (lado * 0.3, 1.0, 0.0))
    return p


# ================================================================ Construcción y exportación

pajaro_posado_a()
pajaro_posado_b()
pajaro_vuelo()
caracol()
escarabajo()
libelula()
pez("Pez_A", 0.150, 0.030, 0.0155, 0.0085, PERFIL_A, (0.006, 0.15), "FaunaPezRosa", 0.35, True, 0.0034)
pez("Pez_B", 0.102, 0.018, 0.0092, 0.0068, PERFIL_B, (-0.005, 0.35), "FaunaPezDorso", 0.85, False, 0.0026)

for _p in pieces:
    _tope = next((t for pre, t in TOPES.items() if _p.name.startswith(pre)), TOPE_RESTO)
    _t = _p.triangles()
    print(f"[tope] {_p.name}: {_t} triángulos (tope {_tope}){'  ¡PASA DEL TOPE!' if _t > _tope else ''}")
    _cuenta = {}
    for _f in _p.bm.faces:
        _m = _p.mats[_f.material_index]
        _cuenta[_m] = _cuenta.get(_m, 0) + len(_f.verts) - 2
    print(f"[reparto] {_p.name}: " + ", ".join(f"{k} {v}" for k, v in _cuenta.items()))

termina(collection_name="SenderoFauna", view="sur", fondo=srgb(96, 112, 46))


# ---------------------------------------------------------------- vistas previas ampliadas
#
# Cada pieza sola, encuadrada a su tamaño, en dos vistas. Los animales de suelo van sobre tierra; los que vuelan,
# sobre el verde del bosque; los peces, sobre agua. Sin descartar caras traseras: alas y aletas son láminas de una
# cara (en Unity, materiales de dos caras).

TIERRA, HIERBA, AGUA, BOSQUE = srgb(150, 108, 80), srgb(96, 112, 46), srgb(52, 92, 100), srgb(46, 62, 50)
# vista: (giro desde el sur hacia el oeste, elevación) como VIEWS de kit_base. Los animales miran a +z (norte):
# «frente34» los ve de frente y de lado; «lado» de perfil (lado izquierdo); «encima» desde arriba y detrás.
VISTAS_FAUNA = {"frente34": (138, 22), "lado": (90, 8), "encima": (150, 52), "frente": (180, 10), "juego": (25, 35)}
VISTAS_PIEZA = {
    "Pajaro_Posado_A": (("frente34", "lado"), TIERRA, True),
    "Pajaro_Posado_B": (("frente34", "lado"), TIERRA, True),
    "Pajaro_Vuelo": (("encima", "frente"), BOSQUE, False),
    "Caracol": (("lado", "frente34"), HIERBA, True),
    "Escarabajo": (("encima", "lado"), TIERRA, True),
    "Libelula": (("encima", "lado"), BOSQUE, False),
    "Pez_A": (("encima", "lado"), AGUA, False),
    "Pez_B": (("encima", "lado"), AGUA, False),
}
TRANSLUCIDOS = {"FaunaAlaLibelula": 0.38, "FaunaAleta": 0.8}


def vistas_fauna(carpeta, solo=None):
    os.makedirs(carpeta, exist_ok=True)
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
    shading.show_backface_culling = False
    scene.render.resolution_x, scene.render.resolution_y = 1000, 760
    for nombre, alfa in TRANSLUCIDOS.items():
        m = bpy.data.materials.get(nombre)
        if m is not None:
            m.diffuse_color = (*m.diffuse_color[:3], alfa)
            for atributo, valor in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
                try:
                    setattr(m, atributo, valor)
                except (AttributeError, TypeError):
                    pass
    datos = bpy.data.cameras.new("VistaFauna")
    datos.type = "ORTHO"
    datos.clip_start = 0.001
    datos.clip_end = 50
    cam = bpy.data.objects.new("VistaFauna", datos)
    scene.collection.objects.link(cam)
    scene.camera = cam
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Fondo")
    suelo_mat = bpy.data.materials.new("_suelo")
    malla = bpy.data.meshes.new("_suelo")
    malla.from_pydata([(-5.0, -5.0, 0.0), (5.0, -5.0, 0.0), (5.0, 5.0, 0.0), (-5.0, 5.0, 0.0)], [], [(0, 1, 2, 3)])
    malla.materials.append(suelo_mat)
    suelo = bpy.data.objects.new("_suelo", malla)
    scene.collection.objects.link(suelo)
    objetos = {o.name: o for o in bpy.data.collections["SenderoFauna"].objects}
    for nombre, (vistas, fondo, con_suelo) in VISTAS_PIEZA.items():
        if solo and not any(nombre.startswith(s) for s in solo):
            continue
        o = objetos[nombre]
        for otro in objetos.values():
            otro.hide_render = otro is not o
        o.location = (0.0, 0.0, 0.0)
        suelo.hide_render = not con_suelo
        suelo_mat.diffuse_color = (*fondo, 1.0)
        scene.world.color = fondo
        bpy.context.view_layer.update()
        hechas = []
        # FAUNA_JUEGO=1 añade la vista con la elevación de la cámara del juego (no entra en el montaje).
        for vista in list(vistas) + (["juego"] if os.environ.get("FAUNA_JUEGO") else []):
            azimut, elevacion = (math.radians(v) for v in VISTAS_FAUNA[vista])
            cam.rotation_euler = (math.radians(90) - elevacion, 0, math.radians(180) - azimut)
            bpy.context.view_layer.update()
            giro = cam.matrix_world.to_3x3()
            derecha, arriba, atras = giro @ Vector((1, 0, 0)), giro @ Vector((0, 1, 0)), giro @ Vector((0, 0, 1))
            esquinas = [o.matrix_world @ v.co for v in o.data.vertices]
            centro = sum(esquinas, Vector()) / len(esquinas)
            us = [(c - centro).dot(derecha) for c in esquinas]
            vs = [(c - centro).dot(arriba) for c in esquinas]
            cam.location = centro + derecha * ((min(us) + max(us)) / 2) + arriba * ((min(vs) + max(vs)) / 2) + atras * 5
            aspecto = scene.render.resolution_x / scene.render.resolution_y
            datos.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * aspecto) * 1.3
            ruta = os.path.join(carpeta, f"{nombre.lower()}_{vista}.png")
            scene.render.filepath = ruta
            bpy.ops.render.render(write_still=True)
            if vista in vistas:
                hechas.append(ruta)
            print(f"[vista] {ruta}")
        # Montaje para tools/region/piezas.sh: las dos vistas lado a lado (no hay recorte de la pintura).
        cmp = os.path.join(carpeta, f"cmp_{nombre}.jpg")
        orden = ["magick"]
        for ruta in hechas:
            orden += ["(", ruta, "-resize", "x720", "-bordercolor", "#1c1c22", "-border", "14", ")"]
        orden += ["-background", "#1c1c22", "-gravity", "center", "+append", "-quality", "86", cmp]
        try:
            subprocess.run(orden, check=True)
            print(f"[cmp] {cmp}")
        except (OSError, subprocess.CalledProcessError) as error:
            print(f"[cmp] no se pudo montar {cmp}: {error}")


if os.environ.get("FAUNA_VISTAS"):
    vistas_fauna(os.environ["FAUNA_VISTAS"], [n for n in os.environ.get("FAUNA_VISTAS_SOLO", "").split(",") if n] or None)
