"""Kit de plantas del Sendero de las piedras blancas (El bosque de los olvidados, C01) → Sendero_Plantas.fbx.

Catálogo, medidas y topes: tabla «Kit Sendero_Arboles.fbx» del §3 de Art/Sendero/PLANO-SENDERO.md (el FBX se
llama ahora Sendero_Plantas; los demás árboles, copas y arbustos de esa tabla se reutilizan de otras regiones).
Referencia: Art/Regions/conceptos-v1/01-SenderoValadara.png; recortes en Art/Sendero/referencia/.

    ~/blender/blender --background --factory-startup --python Art/scripts/sendero_plantas.py -- \
        Art/Sendero/sendero_plantas_v1.blend Art/Sendero/fbx/Sendero_Plantas.fbx \
        Art/Sendero/vistas/<pieza>_<vista>.png "<Prefijo>" <sur|iso|este|bajo|pintura>

Piezas: Arbol_Arco_Oeste, Arbol_Arco_Este, Arbol_Viejo_A, Helecho_A/B, Lupino_A/B, Seta_A/B, Raiz_A/B y
Hierba_A/B/C.

Convenciones (las de kit_base): coordenadas de Unity (x este, y arriba, z norte, metros), frente hacia −z, sin
UV, un material por superficie. Origen de cada pieza en el suelo, en el centro de su pie. Excepciones:
- Arbol_Arco_Oeste y Arbol_Arco_Este: origen en el centro de la base de cada tronco. Forman el arco puestos a
  4,5 m uno de otro sobre el eje x, sin giro: el oeste en (−2,25, 0, 0) y el este en (+2,25, 0, 0) respecto al
  centro del vano; el sendero cruza el vano a lo largo de z. Así sale la vista «arco» (SENDERO_LOTE="arco>...").
- Seta_B (setas de repisa): origen al pie de la corteza en que nacen; el tronco queda detrás, en +z (los pies de
  las setas salen del plano z = 0,06).

Los árboles son la receta de `arbol_frondoso` de sumergida_naturaleza.py (Esqueleto, raíces, nervios, ramas a
las matas y `mata_arbol`), con las funciones copiadas aquí porque aquel kit no se puede importar (se ejecuta
entero). Cambian dos cosas para caber en los topes del plano: la madera (tronco, ramas, raíces y cordones de
corteza) se funde en una sola talla y se reduce a su presupuesto (`fundir_madera`), y el musgo no son bultos sino
las caras de la talla que miran a la luz (`musgo_en_caras`). La hoja es la palmeada de cinco folíolos de la
pintura (HOJA_SENDERO).

Solo para revisar (no cambian las piezas del kit):
- SENDERO_LOTE="Arbol_Viejo_A:sur,iso;arco>Arbol_Arco:sur,pintura" saca varias vistas en una sola ejecución,
  cada una en <carpeta>/<alias o primer prefijo en minúsculas>_<vista>.png, con un suelo debajo. La carpeta es
  SENDERO_VISTAS o la de la vista pedida en la línea de órdenes (por defecto, Art/Sendero/vistas). El alias
  «arco» monta los dos árboles del arco en su sitio con un gato de 0,85 m en el vano; «vano» añade además el
  contorno del vano libre (3 m × 3,2 m) en rojo.
- SENDERO_SOLO="Arbol,Seta" construye solo las piezas que empiezan así y SENDERO_SIN_HOJAS=1 deja los árboles
  sin hojas; con cualquiera de las dos el .blend y el FBX tienen que ir a una carpeta temporal.

Todo sale de semillas fijas: el kit es idéntico en cada ejecución.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kit_formas import *  # noqa: E402,F401,F403

SOLO = [s for s in os.environ.get("SENDERO_SOLO", "").split(",") if s]
SIN_HOJAS = bool(os.environ.get("SENDERO_SIN_HOJAS"))
ABAJO = Vector((0.0, -1.0, 0.0))

if (SOLO or SIN_HOJAS) and any(os.sep + os.path.join("Art", "Sendero") + os.sep in os.path.abspath(a) for a in argv[:2]):
    raise SystemExit("Con SENDERO_SOLO o SENDERO_SIN_HOJAS el .blend y el FBX van a una carpeta temporal, no a Art/Sendero")


def quiero(nombre):
    """¿Se construye esta pieza? (todas, salvo que SENDERO_SOLO pida unas pocas)."""
    return not SOLO or any(nombre.startswith(s) for s in SOLO)


def medido(r, g, b):
    """Color medido en la pintura (sRGB, 0–255) → lineal, que es como van los de MATERIALS (la vista los aclara)."""
    def lineal(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (round(lineal(r), 3), round(lineal(g), 3), round(lineal(b), 3))


# Claves nuevas, con el color medido en la pintura (sRGB 0–255; k-medias de ImageMagick sobre recortes de
# 01-SenderoValadara.png). Los colores de juego los pone Unity. El bosque del sendero es más oscuro y de sombra
# más azulada que el de la aldea: por eso no se reutilizan las claves de allí.
MATERIALS.update({
    # Madera: una cara (sólidos cerrados).
    "SenderoCorteza": medido(110, 80, 56),        # corteza parda rojiza de los troncos del arco (#533B2B … #745832)
    # Musgo de la corteza: caras de la talla; como el resto de musgos, de dos caras.
    "SenderoMusgo": medido(150, 134, 56),         # musgo amarillo al sol (#958037, #857E3B)
    # Copas: hojas de dos caras, viento de árbol.
    "SenderoHojaClara": medido(170, 154, 74),     # hoja al sol, amarilla (#A2944A, #B19544)
    "SenderoHojaMedia": medido(92, 110, 82),      # hoja a media luz, verde (#54634E … #777C4B)
    "SenderoHojaOscura": medido(52, 78, 76),      # hoja en sombra, verde azulado (#384B47, #2B4130)
    "SenderoFollajeSombra": medido(30, 50, 50),   # interior de las matas (#223636; lo más hondo, #0F1B1D)
    # Helechos: dos caras, viento de planta.
    "SenderoHelecho": medido(128, 134, 68),       # fronda al sol (#85884A, #767F41)
    "SenderoHelechoOscuro": medido(66, 88, 58),   # fronda en sombra (#3C483A, #516138)
    # Lupinos: dos caras, viento de planta.
    "SenderoLupino": medido(128, 98, 156),        # flor, tono medio (#846798, #725488)
    "SenderoLupinoClaro": medido(186, 146, 214),  # flor al sol, lila claro (#A57EBF, #C68CE0)
    "SenderoLupinoOscuro": medido(82, 64, 112),   # flor en sombra (#5C4B7F)
    # Tallos y hojas bajas: dos caras, viento de planta.
    "SenderoTallo": medido(90, 102, 60),          # tallos y hojas de la roseta a la luz (#5D6743)
    "SenderoMata": medido(62, 78, 52),            # hoja baja en sombra, verde (#4F5337, #404831)
    # Setas: una cara (sólidos).
    "SenderoSeta": medido(156, 106, 76),          # sombrero pardo (#92614B, #B58668 en las luces)
    "SenderoSetaClara": medido(206, 160, 118),    # centro del sombrero, al sol (#CE9C79)
    "SenderoSetaPie": medido(196, 174, 146),      # pie y láminas, crema (#C8B8A0)
    # Hierba del suelo: dos caras, viento de planta.
    "SenderoHierba": medido(100, 102, 60),        # brizna a media luz (#5E5D3A)
    "SenderoHierbaClara": medido(168, 150, 60),   # brizna al sol, amarilla (#AD9738)
    "SenderoFlorBlanca": medido(214, 202, 192),   # florecillas blancas (#D1C3BB)
})

# Topes de triángulos del plano (§3). `medidas_y_topes` avisa de las piezas que se pasan.
TOPES = {"Arbol_Viejo_A": 4500, "Arbol_Arco_Oeste": 3500, "Arbol_Arco_Este": 3500, "Helecho_": 300, "Lupino_": 250,
         "Seta_": 150, "Raiz_": 200, "Hierba_": 60}


# ================================================================ Ayudas copiadas de sumergida_naturaleza.py


def girar(v, eje, grados):
    """Gira el vector `v` alrededor de `eje` (fórmula de Rodrigues)."""
    v, k = Vector(v), Vector(eje).normalized()
    a = math.radians(grados)
    return v * math.cos(a) + k.cross(v) * math.sin(a) + k * (k.dot(v) * (1.0 - math.cos(a)))


def orientar(p):
    """Deja cada lámina (cara con normales «de bola») con su cara de delante hacia las cámaras de las vistas previas
    (el sur y arriba). En el juego da igual: hojas, flores y musgo se dibujan por las dos caras; pero la vista previa
    de Blender deja casi negras las caras que ve por detrás y engaña al juzgar el color."""
    hacia_camara = U(0.0, 0.57, -0.82)
    p.bm.normal_update()
    for cara in p.bm.faces:
        if all(v[p.has_nrm] for v in cara.verts) and cara.normal.dot(hacia_camara) < 0.0:
            cara.normal_flip()


class Azar:
    """Números al azar con semilla fija (de jardin_flores.py)."""

    def __init__(self, semilla):
        self._r = random.Random(semilla)

    def u(self, a=0.0, b=1.0):
        return a + (b - a) * self._r.random()

    def prob(self, p):
        return self._r.random() < p

    def peso(self, pares):
        """Elige un material entre [(material, peso), ...]."""
        x = self._r.random() * sum(w for _, w in pares)
        for m, w in pares:
            x -= w
            if x <= 0.0:
                return m
        return pares[-1][0]


def _contorno(lobulos, senos, peciolo=0.16):
    """Contorno de una hoja simétrica. `lobulos`: [(eje° desde la punta, largo, [(desvío°, factor)…])] del
    ápice (eje 0) y del lado derecho, de arriba abajo; `senos`: radio del seno que sigue a cada lóbulo."""
    def polar(angulo, radio):
        a = math.radians(90.0 - angulo)
        return (radio * math.cos(a), radio * math.sin(a))

    derecha = []
    for k, (eje, largo, puntas) in enumerate(lobulos):
        derecha += [polar(eje + d, largo * f) for (d, f) in puntas if eje > 0 or d >= 0]
        if k + 1 < len(lobulos):
            derecha.append(polar((eje + lobulos[k + 1][0]) / 2.0, senos[k]))
    return [polar(180.0, peciolo)] + list(reversed(derecha)) + [(-x, y) for (x, y) in derecha if abs(x) > 1e-9]


def _triangular(puntos):
    """Triangula un polígono simple (recorte de orejas, eligiendo la oreja menos afilada): n − 2 triángulos."""
    n = len(puntos)
    orden = list(range(n))
    if sum(puntos[i][0] * puntos[(i + 1) % n][1] - puntos[(i + 1) % n][0] * puntos[i][1] for i in range(n)) < 0:
        orden.reverse()

    def cruz(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def calidad(a, b, c):
        lados = [math.dist(a, b), math.dist(b, c), math.dist(c, a)]
        return cruz(a, b, c) / (max(lados) ** 2)

    triangulos = []
    while len(orden) > 3:
        mejor, mejor_q = None, -1.0
        for k in range(len(orden)):
            ia, ib, ic = orden[k - 1], orden[k], orden[(k + 1) % len(orden)]
            a, b, c = puntos[ia], puntos[ib], puntos[ic]
            if cruz(a, b, c) <= 1e-9:
                continue
            dentro = False
            for j in orden:
                if j in (ia, ib, ic):
                    continue
                q = puntos[j]
                if cruz(a, b, q) >= -1e-9 and cruz(b, c, q) >= -1e-9 and cruz(c, a, q) >= -1e-9:
                    dentro = True
                    break
            if not dentro and calidad(a, b, c) > mejor_q:
                mejor, mejor_q = k, calidad(a, b, c)
        if mejor is None:
            break
        triangulos.append((orden[mejor - 1], orden[mejor], orden[(mejor + 1) % len(orden)]))
        orden.pop(mejor)
    if len(orden) == 3:
        triangulos.append(tuple(orden))
    return triangulos


def _forma(lobulos, senos, peciolo=0.16):
    puntos = _contorno(lobulos, senos, peciolo)
    return (puntos, _triangular(puntos))


# Hoja de las copas de la pintura: palmeada, cinco folíolos anchos de punta roma que salen de un centro, con senos
# hondos (det-arbol-viejo-a, det-copa). Cada folíolo: dos hombros y la punta. 18 triángulos; mide de ancho más o
# menos `tam`.
HOJA_SENDERO = _forma([(0, 0.56, [(-24, 0.8), (0, 1.0), (24, 0.8)]),
                       (72, 0.53, [(-23, 0.8), (0, 1.0), (24, 0.82)]),
                       (144, 0.42, [(-22, 0.8), (0, 1.0), (24, 0.82)])], [0.17, 0.15], 0.1)
# Hoja de lupino: siete folíolos estrechos en estrella. 12 triángulos.
HOJA_LUPINO = _forma([(0, 0.5, [(0, 1.0)]), (51, 0.48, [(0, 1.0)]), (103, 0.44, [(0, 1.0)]), (154, 0.36, [(0, 1.0)])],
                     [0.13, 0.12, 0.11], 0.06)


def hoja_arbol(p, en, normal, punta, tam, mat, forma=HOJA_SENDERO, luz=None, ancho=1.0, pliegue=0.0):
    """Una hoja plana de una cara (los materiales de hoja se dibujan por los dos lados): `en` es su centro,
    `normal` hacia dónde mira y `punta` hacia dónde apunta. `luz` es la normal con la que se ilumina la hoja
    entera (la de la mata, no la de la lámina): cada hoja queda de un tono plano, como en la pintura."""
    normal = Vector(normal).normalized()
    punta = Vector(punta)
    punta = punta - normal * punta.dot(normal)
    punta = punta.normalized() if punta.length > 1e-6 else normal.orthogonal().normalized()
    lado = normal.cross(punta)
    en = Vector(en)
    puntos, triangulos = forma
    centro = tuple(en - Vector(luz).normalized() * 1000.0) if luz is not None else None
    p.mesh([tuple(en + lado * (u * tam * ancho) + punta * (v * tam) + normal * (pliegue * tam * (abs(u) - 0.2))) for (u, v) in puntos],
           triangulos, mat, normal_center=centro, recalc=False)


def mata_arbol(p, centro, radios, principal, clara, sombra, semilla, hojas=70, tam=0.6, giro=0.0, bajo=-0.35,
               fuera=None, parte_clara=0.36, parte_aleta=0.3, relieve=0.26, forma=HOJA_SENDERO, nucleo=0.6, subdiv=1,
               arriba=0.3, desvio=0.22, atras=1.0):
    """Mata de hojas (la de sumergida_naturaleza.py): elipsoide abollado del color de la sombra, para que entre las
    hojas se vea oscuro, cubierto de hojas grandes. `radios` = semiejes (x, y, z), girada `giro` grados. `fuera` =
    dirección (x, z) desde el eje del árbol: ese lado lleva más hojas que el que mira al tronco. `bajo` (−1…1) =
    hasta dónde bajan las hojas por debajo del ecuador. `atras` = parte de las hojas que se conservan en la cara
    norte (la que la cámara del juego no ve); las que se quitan se reparten por el resto. «Pétalos» que miran
    hacia fuera y arriba y «aletas» en planos verticales que recortan la silueta. Cada hoja lleva una sola normal:
    tonos planos, claros arriba."""
    rx, ry, rz = radios
    rng = random.Random(semilla * 7919 + 13)
    desfase = Vector((semilla * 7.13, semilla * 3.71, semilla * 1.93))
    frecuencia = 1.6
    p.push(centro[0], centro[1], centro[2], yaw=giro)
    if nucleo > 0:
        elipsoide(p, (0.0, 0.0, 0.0), (rx * nucleo, ry * nucleo, rz * nucleo), sombra, semilla=semilla, relieve=relieve,
                  subdiv=subdiv, frecuencia=frecuencia)
    if SIN_HOJAS:
        p.pop()
        return
    g = math.radians(giro)
    fuera_local = None
    if fuera is not None and (abs(fuera[0]) + abs(fuera[1])) > 1e-6:
        f = Vector((fuera[0], 0.0, fuera[1])).normalized()
        fuera_local = Vector((f.x * math.cos(g) - f.z * math.sin(g), 0.0, f.x * math.sin(g) + f.z * math.cos(g)))
    media = (0.8 if fuera_local is not None else 1.0) * (1.0 - 0.3 * (1.0 - atras))
    candidatos = max(1, int(round(hojas / media)))
    for i in range(candidatos):
        t = (i + 0.5) / candidatos
        y = 1.0 - t * (1.0 - bajo)
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = i * 2.39996 + semilla * 1.7
        d = Vector((r * math.cos(a), y, r * math.sin(a)))
        if fuera_local is not None:
            peso = min(1.0, 0.58 + 0.42 * max(0.0, d.dot(fuera_local) + 0.4) + 0.5 * max(0.0, d.y - 0.45))
            if rng.random() > peso:
                continue
        # Norte de la pieza (z del mundo) con el giro de `push`.
        if -d.x * math.sin(g) + d.z * math.cos(g) > 0.3 and rng.random() > atras:
            continue
        k = 1.0 + relieve * noise.noise(d * frecuencia + desfase)
        base = Vector((d.x * rx, d.y * ry, d.z * rz)) * k
        n = Vector((d.x / rx, d.y / ry, d.z / rz)).normalized()
        escala = tam * rng.uniform(0.84, 1.2)
        casquete = d.y + rng.uniform(-0.2, 0.2) > 1.0 - 1.35 * parte_clara
        mat = clara if (clara and casquete and rng.random() < 0.82) else principal
        luz = (n * 0.5 + d * 0.5 + ARRIBA * arriba
               + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * desvio).normalized()
        acimut = Vector((n.x, 0.0, n.z))
        if acimut.length < 0.3:
            g = rng.uniform(0.0, 2 * math.pi)
            acimut = Vector((math.cos(g), 0.0, math.sin(g)))
        acimut.normalize()
        if abs(d.y) < 0.5 and rng.random() < parte_aleta:
            punta = (n + Vector((0.0, -rng.uniform(0.0, 0.45), 0.0))).normalized()
            tangente = punta.cross(ARRIBA)
            tangente = tangente.normalized() if tangente.length > 0.2 else acimut.cross(ARRIBA)
            cara = girar(tangente, punta, rng.uniform(-45.0, 45.0))
            en = base * rng.uniform(0.9, 1.0) + punta * (escala * 0.3)
        else:
            if d.y > 0.6:
                elevacion = rng.uniform(18.0, 42.0)
            elif d.y > 0.0:
                elevacion = rng.uniform(28.0, 52.0)
            else:
                elevacion = rng.uniform(12.0, 36.0)
            elevacion = math.radians(elevacion)
            hacia = girar(acimut, ARRIBA, rng.uniform(-30.0, 30.0))
            cara = hacia * math.cos(elevacion) + ARRIBA * math.sin(elevacion)
            sube = (ARRIBA - cara * cara.y).normalized()
            vuelta = rng.uniform(-75.0, 75.0) + (180.0 if rng.random() > 0.5 + 0.9 * d.y else 0.0)
            punta = girar(sube, cara, vuelta)
            en = base * rng.uniform(0.95, 1.1)
        hoja_arbol(p, en, cara, punta, escala, mat, forma=forma, luz=luz, ancho=rng.uniform(0.9, 1.08),
                   pliegue=rng.choice((-1.0, 1.0)) * rng.uniform(0.12, 0.3))
    p.pop()


def rama_curva(p, desde, hasta, r0, r1, mat, comba=0.3, segmentos=5, tramos=3):
    """Rama de `desde` a `hasta` que sale con poca pendiente y se levanta al final (con comba negativa, cae)."""
    a, b = Vector(desde), Vector(hasta)
    puntos, radios = [], []
    for k in range(tramos + 1):
        t = k / tramos
        q = a.lerp(b, t)
        q.y -= comba * math.sin(math.pi * t) * (b - a).length * 0.35
        puntos.append(tuple(q))
        radios.append(r0 + (r1 - r0) * t)
    p.sweep(puntos, radios, mat, segments=segmentos)


def cojin(p, centro, radios, semilla=0, pendiente=(0.0, 0.0), relieve=0.22, lados=8, anillos=2, mat="SenderoMusgo"):
    """Cojín de musgo: cúpula baja de contorno irregular con el borde hundido. Triángulos: lados · (2 · anillos − 1)."""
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


def hoja_larga(p, base, direccion, largo, ancho, caida, mat, nc=None, nup=0.0, tramos=2):
    """Hoja larga que sale de `base` hacia `direccion` y se arquea hacia abajo (`caida` = cuánto baja la punta,
    en partes del largo). Triángulos: 2 · tramos − 1."""
    b = Vector(base)
    d = Vector(direccion).normalized()
    lado = d.cross(ARRIBA)
    lado = lado.normalized() if lado.length > 1e-4 else Vector((1.0, 0.0, 0.0))
    verts, caras = [], []
    for k in range(tramos):
        s = k / tramos
        centro = b + d * (largo * s) - ARRIBA * (caida * largo * s * s)
        w = ancho * 0.5 * (0.5 + 0.5 * min(1.0, s / 0.4)) * (1.0 if s < 0.55 else 1.0 - 0.5 * (s - 0.55) / 0.45)
        verts += [tuple(centro - lado * w), tuple(centro + lado * w)]
    verts.append(tuple(b + d * largo - ARRIBA * (caida * largo)))
    for k in range(tramos - 1):
        caras.append([2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2])
    caras.append([2 * (tramos - 1), 2 * (tramos - 1) + 1, 2 * tramos])
    p.mesh(verts, caras, mat, normal_center=nc, normal_up=nup, recalc=False)


def perfil_espiga(t):
    """Radio relativo de una espiga (t = 0 abajo, 1 en la punta): ancha abajo y afilada arriba."""
    return (0.8 + 0.2 * min(1.0, t / 0.16)) * (1.0 - 0.62 * t ** 1.4)


def perfil_racimo(t):
    """Radio relativo de un racimo que cuelga (t = 0 en la punta de abajo, 1 arriba, donde nace)."""
    return (0.26 + 0.74 * min(1.0, t / 0.7) ** 0.8) * (1.0 - 0.28 * max(0.0, (t - 0.8) / 0.2))


def faldas(p, abajo, arriba, radio, color, rng, perfil=perfil_espiga, puntas=5, paso=0.062, caida=0.85, valle=0.76,
           nc=None, nup=0.2, bulto=0.12, remate=True):
    """Espiga de flores: pisos de florecillas apilados de `abajo` a `arriba`. Cada piso es una falda en estrella de
    `puntas` pétalos que caen hacia fuera y tapan el arranque del piso de debajo; los pisos van girados medio paso.
    `color(t, rng)` da el material de cada pétalo (t = 0 abajo, 1 arriba). Triángulos: 2 · puntas por piso
    (+ `puntas` del remate)."""
    abajo, arriba = Vector(abajo), Vector(arriba)
    eje = arriba - abajo
    largo = eje.length
    eje = eje / largo
    u = eje.orthogonal().normalized()
    v = eje.cross(u)
    pisos = max(3, int(round(largo / paso)))
    dz = largo / pisos
    giro = rng.u(0.0, 2.0 * math.pi)
    if nc is None:
        nc = tuple(abajo + eje * (largo * 0.25))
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
    malla_colores(p, verts, caras, nc=nc, nup=nup)


# ================================================================ Madera fundida y musgo


def fundir_madera(destino, bulto, mat, voxel=0.04, suavizado=1, triangulos=1300, suelo=0.0, hundir=0.03, aplanar=()):
    """`fundir` de kit_formas con dos añadidos: `aplanar` = [(centro, normal, radio)] cepilla la talla contra ese
    plano (en coordenadas de Unity) en un círculo de `radio` antes de reducirla (la cara lisa de la marca de tiza),
    y devuelve las caras añadidas a `destino` (para pintarles el musgo)."""
    malla = bpy.data.meshes.new("_bulto")
    bulto.bm.to_mesh(malla)
    bulto.bm.free()
    obj = bpy.data.objects.new("_bulto", malla)
    bpy.context.scene.collection.objects.link(obj)
    rem = obj.modifiers.new("Remesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = voxel
    rem.adaptivity = 0.0
    if suavizado:
        liso = obj.modifiers.new("Smooth", "SMOOTH")
        liso.factor = 0.5
        liso.iterations = suavizado
    dg = bpy.context.evaluated_depsgraph_get()
    fundida = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
    co32 = np.empty(len(fundida.vertices) * 3, dtype=np.float32)
    fundida.vertices.foreach_get("co", co32)
    co = co32.reshape(-1, 3).astype(np.float64)
    if suelo is not None:
        co[:, 2] = np.maximum(co[:, 2], suelo + hundir) - hundir
    for (centro, normal, radio) in aplanar:
        c = np.array(tuple(U(*centro)))
        n = np.array(tuple(U(*normal)))
        n = n / np.linalg.norm(n)
        d = (co - c) @ n
        lateral = np.linalg.norm((co - c) - np.outer(d, n), axis=1)
        peso = np.clip((radio * 1.35 - lateral) / (radio * 0.35), 0.0, 1.0)
        co -= np.outer(np.where(d > 0.0, d * peso, 0.0), n)
    fundida.vertices.foreach_set("co", co.astype(np.float32).ravel())
    fundida.update()
    obj2 = bpy.data.objects.new("_fundida", fundida)
    bpy.context.scene.collection.objects.link(obj2)
    total = sum(len(poly.vertices) - 2 for poly in fundida.polygons)
    if triangulos and total > triangulos:
        dec = obj2.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = triangulos / total
    dg = bpy.context.evaluated_depsgraph_get()
    final = bpy.data.meshes.new_from_object(obj2.evaluated_get(dg), depsgraph=dg)
    vs = [destino.bm.verts.new(v.co) for v in final.vertices]
    indice = destino.slot(mat)
    caras = []
    for poly in final.polygons:
        try:
            cara = destino.bm.faces.new([vs[i] for i in poly.vertices])
        except ValueError:
            continue
        cara.material_index = indice
        cara.smooth = True
        caras.append(cara)
    for o in (obj, obj2):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in (malla, fundida, final):
        bpy.data.meshes.remove(m)
    return caras


def musgo_en_caras(p, caras, semilla, luz=(-0.45, 0.85, -0.25), umbral=0.8, evita=(), mat="SenderoMusgo", desde=0.08):
    """Musgo pintado en la madera: las caras que miran a la luz (arriba y al oeste, de donde viene la luz de la
    pintura) pasan a musgo, en manchas que da un ruido. `evita` = [(punto, radio)] donde no se pone (la marca)."""
    indice = p.slot(mat)
    L = Vector(luz).normalized()
    desfase = Vector((semilla * 5.3, semilla * 2.9, semilla * 1.7))
    for f in caras:
        if not f.is_valid:
            continue
        f.normal_update()
        n = de_blender(f.normal)
        c = de_blender(f.calc_center_median())
        if c.y < desde or any((c - Vector(q)).length < r for (q, r) in evita):
            continue
        s = n.dot(L) + 0.4 * noise.noise(c * 1.7 + desfase) + 0.25 * noise.noise(c * 5.0 + desfase)
        if s > umbral:
            f.material_index = indice


def marcos(puntos):
    """Tangente y marco de transporte paralelo (normal, binormal) en cada punto de una curva."""
    P = [Vector(q) for q in puntos]
    n = len(P)
    T = []
    for i in range(n):
        t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        T.append(t.normalized() if t.length > 1e-9 else ARRIBA.copy())
    ref = Vector((1.0, 0.0, 0.0)) if abs(T[0].x) < 0.9 else Vector((0.0, 0.0, 1.0))
    N = (ref - T[0] * ref.dot(T[0])).normalized()
    out = []
    for i in range(n):
        N = N - T[i] * N.dot(T[i])
        N = N.normalized() if N.length > 1e-9 else T[i].orthogonal().normalized()
        out.append((T[i], N, T[i].cross(N)))
    return P, out


def ruta(cadena, ramas, clave, hasta=None):
    """Puntos (Vector, radio) desde el pie del tronco hasta el final de la rama `clave` (o hasta su nodo `hasta`)."""
    if clave == "T":
        pts = [(Vector(c[0]), c[1]) for c in cadena]
        propios = len(cadena)
    else:
        de, nodo, puntos, radios = ramas[clave]
        pts = ruta(cadena, ramas, de, nodo) + [(Vector(q), r) for q, r in zip(puntos, radios)]
        propios = len(puntos)
    if hasta is not None:
        pts = pts[: len(pts) - propios + hasta + 1]
    return pts


def cordones(p, camino, semilla, cuantos=5, grosor=0.3, vueltas=0.5, desde=0.15, mat="SenderoCorteza"):
    """Cordones de corteza que suben retorciéndose por el tronco y siguen por una rama: el tronco «de soga» de la
    pintura, con surcos entre cordón y cordón. `camino` = [(punto, radio)] (ver `ruta`); `grosor` = radio del
    cordón en partes del radio del tronco; `vueltas` = vueltas completas en todo el camino (con signo)."""
    rng = random.Random(semilla * 31 + 5)
    pts = curva([tuple(q) for q, _ in camino], 3)
    radios = remuestra([r for _, r in camino], len(pts))
    P, fr = marcos(pts)
    s = [0.0]
    for i in range(1, len(P)):
        s.append(s[-1] + (P[i] - P[i - 1]).length)
    largo = s[-1]
    for k in range(cuantos):
        a0 = 2.0 * math.pi * (k + rng.uniform(-0.2, 0.2)) / cuantos
        vuelta = vueltas * rng.uniform(0.8, 1.2)
        g = grosor * rng.uniform(0.8, 1.15)
        s0 = desde + rng.uniform(0.0, 0.3)
        s1 = largo * rng.uniform(0.8, 1.0)
        idx = [i for i in range(len(P)) if s0 <= s[i] <= s1]
        if len(idx) < 3:
            continue
        cp, cr = [], []
        for j, i in enumerate(idx):
            u = (s[i] - s0) / max(s1 - s0, 1e-6)
            a = a0 + 2.0 * math.pi * vuelta * s[i] / largo
            _, N, B = fr[i]
            # `grosor` es parte del radio del tronco en ese punto: el cordón adelgaza con la rama.
            gg = radios[i] * g * (1.0 - 0.2 * u)
            fuera = radios[i] - gg * (1.6 if j in (0, len(idx) - 1) else 0.95)
            cp.append(tuple(P[i] + (N * math.cos(a) + B * math.sin(a)) * fuera))
            cr.append(gg * (0.6 if j in (0, len(idx) - 1) else 1.0))
        p.sweep(cp, cr, mat, segments=6)


def raices_tubo(p, pie, semilla, raices, radio_tronco=0.6, mat="SenderoCorteza"):
    """Raíces que se abren desde la base del tronco en las direcciones pedidas: [(ángulo° desde +x hacia +z,
    largo, grosor)]. Nacen dentro del tronco, gruesas, hacen codo y se hunden en punta (la `raices` de la aldea,
    sin azar en el rumbo: las del lado del vano son cortas y bajas). Tubos cerrados: se funden con el tronco."""
    rng = random.Random(semilla * 53 + 7)
    x0, _, z0 = pie
    for (angulo, tramo, g) in raices:
        a = math.radians(angulo)
        giro = rng.uniform(-0.45, 0.45)
        puntos = [(x0 + radio_tronco * 0.35 * math.cos(a), 0.35 + g, z0 + radio_tronco * 0.35 * math.sin(a))]
        for (k, y, vuelta) in ((0.28, 0.1 + g * 0.6, 0.15), (0.64, 0.03 + g * 0.25, 0.6), (1.0, -0.12, 1.0)):
            r = radio_tronco + k * tramo
            puntos.append((x0 + r * math.cos(a + giro * vuelta), y, z0 + r * math.sin(a + giro * vuelta)))
        tubo(p, puntos, [g * 1.3, g * 1.15, g * 0.7, g * 0.22], mat, pasos=3, segmentos=8)


# Paletas de las matas: (hoja, hoja clara del casquete, interior).
AL_SOL = ("SenderoHojaMedia", "SenderoHojaClara", "SenderoFollajeSombra")
EN_SOMBRA = ("SenderoHojaOscura", "SenderoHojaMedia", "SenderoFollajeSombra")


def arbol_sendero(nombre, semilla, cadena, ramas, matas, raices, cuerdas, tam=0.8, madera=1300, voxel=0.045,
                  radio_pie=0.6, aplanar=(), luz=(-0.75, 0.45, -0.5), umbral=0.74, cojines=(), densidad=1.0, encoge=1.0,
                  atras=0.6, nucleo=0.55, bajo=-0.15, nube=0):
    """Árbol viejo del sendero (la receta de `arbol_frondoso`). `cadena` = [((x, y, z), radio)] del tronco, de
    abajo arriba; `ramas` = {clave: (de, nodo, puntos, radios)}, `de` = "T" (tronco) u otra rama ya dada; `matas`
    = [(centro, semiejes, rama, nodo, hojas, paleta, parte clara)]; `raices` = [(ángulo, largo, grosor)];
    `cuerdas` = [(rama, cuántos, grosor, vueltas)] cordones de corteza del pie al final de esa rama. Tronco, ramas,
    raíces y cordones son tubos cerrados que se funden en una sola talla de `madera` triángulos (la piel del Skin,
    con ocho aristas en el pie, deja agujeros y el remallado la borra); luego el musgo y las matas."""
    p = piece(nombre)
    rng = random.Random(semilla)
    bulto = Piece("_bulto_" + nombre)
    pos = {"T": [Vector(c[0]) for c in cadena]}
    # Alma del tronco y de las ramas con cordones: más delgada, porque los cordones la envuelven y dan el grueso.
    con_cuerda = {"T"}
    for (clave, *_resto) in cuerdas:
        while clave != "T":
            con_cuerda.add(clave)
            clave = ramas[clave][0]
    tubo(bulto, [(cadena[0][0][0], -0.25, cadena[0][0][2])] + [c[0] for c in cadena], [cadena[0][1] * 0.72] + [c[1] * 0.72 for c in cadena],
         "SenderoCorteza", pasos=3, segmentos=12)
    raices_tubo(bulto, cadena[0][0], semilla, raices, radio_tronco=radio_pie)
    for clave, (de, nodo, puntos, radios) in ramas.items():
        nace = pos[de][nodo]
        k = 0.72 if clave in con_cuerda else 1.0
        tubo(bulto, [tuple(nace)] + list(puntos), [radios[0] * 1.08 * k] + [r * k for r in radios], "SenderoCorteza", pasos=3, segmentos=10)
        pos[clave] = [Vector(q) for q in puntos]
    for k, (clave, cuantos, grosor, vueltas) in enumerate(cuerdas):
        cordones(bulto, ruta(cadena, ramas, clave), semilla * 7 + k, cuantos=cuantos, grosor=grosor, vueltas=vueltas)
    hx, _, hz = cadena[-1][0]
    puestas = []
    for (centro, radios, de, nodo, hojas, paleta, parte) in matas:
        c = (centro[0] + rng.uniform(-0.1, 0.1), centro[1] + rng.uniform(-0.08, 0.08), centro[2] + rng.uniform(-0.1, 0.1))
        radios = tuple(r * encoge * rng.uniform(0.95, 1.05) for r in radios)
        rama_curva(bulto, tuple(pos[de][nodo]), (c[0], c[1] - radios[1] * 0.3, c[2]), 0.13, 0.075, "SenderoCorteza", comba=0.2)
        puestas.append((c, radios, hojas, paleta, parte))
    if os.environ.get("SENDERO_BULTO"):
        # Solo para revisar: la madera sin fundir, tal como entra en `fundir_madera`.
        malla = bpy.data.meshes.new("_crudo")
        bulto.bm.to_mesh(malla)
        bulto.bm.free()
        vs = [p.bm.verts.new(v.co) for v in malla.vertices]
        caras = [p.bm.faces.new([vs[i] for i in poly.vertices]) for poly in malla.polygons]
        for f in caras:
            f.material_index = p.slot("SenderoCorteza")
        bpy.data.meshes.remove(malla)
    else:
        caras = fundir_madera(p, bulto, "SenderoCorteza", voxel=voxel, triangulos=madera, aplanar=aplanar)
    musgo_en_caras(p, caras, semilla, luz=luz, umbral=umbral, evita=[(c, r * 1.4) for (c, _, r) in aplanar])
    for k, (centro, radios) in enumerate(cojines):
        cojin(p, centro, radios, semilla + k, relieve=0.25, lados=7)
    if nube:
        # Interior de la copa en una sola nube: los núcleos de todas las matas fundidos y reducidos a `nube`
        # triángulos. Sale más barato que un núcleo por mata y entre hoja y hoja no se ven bolas facetadas.
        bulto_nube = Piece("_nube_" + nombre)
        for n, (c, radios, *_resto) in enumerate(puestas):
            elipsoide(bulto_nube, c, tuple(r * nucleo for r in radios), "SenderoFollajeSombra", semilla=semilla + n, relieve=0.28,
                      subdiv=2, frecuencia=1.8)
        fundir_madera(p, bulto_nube, "SenderoFollajeSombra", voxel=0.08, suavizado=2, triangulos=nube, suelo=None)
    for n, (c, radios, hojas, paleta, parte) in enumerate(puestas):
        lejos = math.hypot(c[0] - hx, c[2] - hz)
        mata_arbol(p, c, radios, paleta[0], paleta[1], paleta[2], semilla * 17 + n, hojas=int(round(hojas * densidad)), tam=tam,
                   giro=-math.degrees(math.atan2(c[2] - hz, c[0] - hx)) + 90.0,
                   fuera=(c[0] - hx, c[2] - hz) if lejos > 1.0 else None, parte_clara=parte, atras=atras,
                   nucleo=0.0 if nube else nucleo,
                   bajo=bajo)
    return p


# ================================================================ Árboles del arco de entrada
#
# Recorte: det-arco-entrada.jpg (600x370+820+560). Rasgos:
#  1. Dos árboles viejos distintos a los lados del sendero; sus troncos se inclinan uno hacia el otro.
#  2. Las ramas mayores se cruzan arriba y se enroscan: el vano es un arco apuntado de 3 m × 3,2 m.
#  3. El del oeste sube vencido hacia el vano y se dobla casi a escuadra en una rama que pasa por delante.
#  4. El del este sube casi a plomo, más grueso; su rama cruza por detrás y otra sube abierta al este.
#  5. Troncos «de soga»: cordones de corteza que suben retorcidos y siguen por la rama del arco.
#  6. Raíces gruesas que se abren; una larga y rastrera hacia fuera (al oeste en el árbol del oeste).
#  7. Musgo amarillo en el lomo de las ramas y en el lado de la luz (arriba a la izquierda).
#  8. Copa de matas de hojas grandes por encima del arco, claras arriba y verde azulado oscuro abajo.
#  9. Cara lisa a 1,3 m en el tronco del este, hacia el vano y la cámara: allí va la marca de tiza.

ARCO_SEPARACION = 4.5      # entre los orígenes de los dos árboles, sobre x
# Cara de la marca de tiza en Arbol_Arco_Este (coordenadas de la pieza): centro, normal y radio de lo cepillado.
MARCA_NORMAL = Vector((-0.55, 0.0, -0.835)).normalized()
MARCA_CENTRO = Vector((-0.07, 1.3, 0.03)) + MARCA_NORMAL * 0.42
MARCA_RADIO = 0.3


def arbol_arco_oeste():
    # El tronco sube vencido hacia el vano y se curva sin quiebro en la rama del arco, que pasa por delante.
    return arbol_sendero(
        "Arbol_Arco_Oeste", 41,
        [((0.0, 0.1, 0.0), 0.76), ((0.04, 0.7, 0.0), 0.67), ((0.16, 1.35, -0.02), 0.62), ((0.38, 1.95, -0.04), 0.58),
         ((0.7, 2.5, -0.05), 0.54), ((1.1, 2.95, -0.06), 0.49)],
        {"P": ("T", 5, [(1.6, 3.38, -0.08), (2.15, 3.68, -0.1), (2.7, 3.74, -0.06), (3.2, 3.58, 0.04), (3.55, 3.3, 0.12)],
               [0.42, 0.37, 0.31, 0.25, 0.18]),
         "U": ("T", 4, [(0.55, 3.4, 0.25), (0.35, 4.3, 0.35), (0.15, 5.1, 0.3)], [0.36, 0.28, 0.2]),
         "R": ("T", 5, [(1.3, 3.75, 0.65), (1.5, 4.5, 1.2)], [0.24, 0.17]),
         "Q": ("P", 1, [(2.3, 4.4, 0.25), (2.4, 5.1, 0.3)], [0.2, 0.14])},
        [((0.2, 6.3, 0.2), (1.4, 0.9, 1.3), "U", 2, 21, AL_SOL, 0.45),
         ((-1.1, 5.0, -0.3), (1.25, 0.8, 1.15), "U", 1, 18, EN_SOMBRA, 0.4),
         ((1.7, 6.5, -0.1), (1.35, 0.85, 1.25), "Q", 1, 20, AL_SOL, 0.42),
         ((2.6, 5.2, -0.4), (1.15, 0.75, 1.05), "Q", 0, 16, EN_SOMBRA, 0.4),
         ((0.6, 5.0, 1.2), (1.25, 0.8, 1.15), "R", 1, 12, EN_SOMBRA, 0.3),
         ((-0.9, 4.2, 0.9), (1.05, 0.7, 1.0), "U", 0, 10, EN_SOMBRA, 0.3),
         ((1.2, 5.4, -0.6), (1.1, 0.7, 1.0), "Q", 0, 16, AL_SOL, 0.4)],
        [(180, 1.25, 0.3), (215, 0.9, 0.28), (255, 0.7, 0.26), (295, 0.45, 0.22), (140, 0.8, 0.26), (95, 0.6, 0.22)],
        [("P", 4, 0.38, 0.55), ("U", 2, 0.3, 0.4)],
        tam=0.82, madera=1350, voxel=0.035, radio_pie=0.62, densidad=1.4)


def arbol_arco_este():
    # Más grueso y casi a plomo; arriba se curva hacia el vano en una rama que cruza por detrás y por encima de la
    # del oeste; otra rama sube abierta al este. Cara lisa a 1,3 m para la marca de tiza.
    return arbol_sendero(
        "Arbol_Arco_Este", 43,
        [((0.0, 0.1, 0.0), 0.78), ((-0.03, 0.75, 0.02), 0.71), ((-0.08, 1.45, 0.03), 0.67), ((-0.16, 2.15, 0.04), 0.63),
         ((-0.32, 2.8, 0.06), 0.59), ((-0.6, 3.3, 0.1), 0.52)],
        {"P": ("T", 5, [(-1.05, 3.65, 0.18), (-1.6, 3.9, 0.25), (-2.2, 3.98, 0.3), (-2.8, 3.82, 0.25), (-3.25, 3.5, 0.15)],
               [0.42, 0.36, 0.3, 0.24, 0.17]),
         "D": ("T", 4, [(0.15, 3.7, 0.0), (0.6, 4.6, -0.1), (0.95, 5.5, 0.0)], [0.4, 0.3, 0.2]),
         "A": ("T", 3, [(0.05, 3.2, 0.65), (0.0, 4.2, 1.25)], [0.28, 0.2]),
         "S": ("P", 1, [(-1.7, 4.6, 0.15), (-1.8, 5.3, 0.2)], [0.24, 0.16])},
        [((0.3, 6.6, 0.1), (1.4, 0.9, 1.3), "D", 2, 21, AL_SOL, 0.45),
         ((1.5, 5.2, -0.3), (1.25, 0.8, 1.15), "D", 1, 18, EN_SOMBRA, 0.4),
         ((-1.3, 6.3, 0.2), (1.35, 0.85, 1.25), "S", 1, 20, AL_SOL, 0.42),
         ((-2.3, 5.0, 0.5), (1.15, 0.75, 1.05), "P", 3, 13, EN_SOMBRA, 0.38),
         ((0.2, 5.0, 1.2), (1.25, 0.8, 1.15), "A", 1, 12, EN_SOMBRA, 0.3),
         ((1.4, 4.2, 0.8), (1.05, 0.7, 1.0), "D", 0, 10, EN_SOMBRA, 0.3),
         ((-1.1, 5.5, -0.5), (1.1, 0.7, 1.0), "S", 0, 16, AL_SOL, 0.4)],
        [(0, 1.0, 0.3), (320, 0.9, 0.28), (275, 0.6, 0.26), (245, 0.4, 0.2), (60, 0.8, 0.26), (110, 0.6, 0.22)],
        [("P", 4, 0.38, -0.5), ("D", 3, 0.32, -0.4)],
        tam=0.82, madera=1350, voxel=0.035, radio_pie=0.66, densidad=1.4,
        aplanar=[(tuple(MARCA_CENTRO), tuple(MARCA_NORMAL), MARCA_RADIO)])


if quiero("Arbol_Arco_Oeste"):
    arbol_arco_oeste()
if quiero("Arbol_Arco_Este"):
    arbol_arco_este()


# ================================================================ Árbol viejo A
#
# Recorte: det-arbol-viejo-a.jpg (420x450+760+40). Rasgos:
#  1. Tronco muy grueso (1,5 m en el pie) retorcido en S: se va a la izquierda, a la derecha y vuelve.
#  2. Cordones de corteza en espiral de arriba abajo.
#  3. A 4 m se abre en tres o cuatro ramas gruesas: una larga a la izquierda que sube, otra que sube recta,
#     otra casi tendida a la derecha bajo la copa, y una hacia atrás.
#  4. Raíces que se abren hasta 2 m, gruesas, con codo.
#  5. Musgo amarillo en el lado de la luz (oeste y arriba) y en el lomo de las raíces.
#  6. Copa enorme de 14 ramilletes de hojas grandes en capas: claros y amarillos arriba, verde azulado abajo.
#  7. La copa de la derecha cuelga más baja, sobre la rama tendida.
#  8. Racimos lilas que cuelgan entre las hojas (glicina en el árbol).


def arbol_viejo_a():
    p = arbol_sendero(
        "Arbol_Viejo_A", 61,
        [((0.0, 0.1, 0.0), 0.95), ((-0.25, 0.75, 0.02), 0.82), ((-0.18, 1.45, 0.04), 0.74), ((0.25, 2.15, 0.02), 0.7),
         ((0.5, 2.85, -0.02), 0.68), ((0.32, 3.55, -0.04), 0.67), ((0.0, 4.15, 0.0), 0.68)],
        {"I": ("T", 6, [(-0.95, 4.65, 0.1), (-1.95, 5.15, 0.2), (-2.85, 5.85, 0.15), (-3.45, 6.55, 0.1)], [0.46, 0.36, 0.26, 0.17]),
         "S": ("T", 6, [(0.15, 5.05, 0.3), (0.0, 6.05, 0.5), (0.2, 7.0, 0.4)], [0.44, 0.31, 0.19]),
         "D": ("T", 5, [(1.05, 3.95, -0.15), (2.15, 4.25, -0.35), (3.25, 4.55, -0.5), (4.05, 4.95, -0.5)], [0.42, 0.33, 0.24, 0.15]),
         "A": ("T", 6, [(0.5, 4.85, 0.9), (0.8, 5.65, 1.9), (0.9, 6.35, 2.8)], [0.36, 0.26, 0.17]),
         "F": ("S", 0, [(-0.4, 5.65, -0.8), (-0.9, 6.35, -1.7)], [0.26, 0.17])},
        [((0.2, 7.5, 0.4), (1.7, 0.92, 1.5), "S", 2, 14, AL_SOL, 0.5),
         ((-2.0, 7.0, -0.6), (1.6, 0.9, 1.4), "I", 3, 13, AL_SOL, 0.45),
         ((2.1, 7.1, 0.4), (1.6, 0.9, 1.5), "S", 2, 13, AL_SOL, 0.45),
         ((0.3, 7.0, 2.6), (1.6, 0.9, 1.5), "A", 2, 11, EN_SOMBRA, 0.4),
         ((-0.4, 6.8, -2.2), (1.5, 0.85, 1.4), "F", 1, 12, AL_SOL, 0.42),
         ((-3.6, 6.1, 0.4), (1.45, 0.88, 1.45), "I", 3, 11, AL_SOL, 0.36),
         ((3.5, 5.9, -0.7), (1.5, 0.85, 1.4), "D", 3, 12, AL_SOL, 0.38),
         ((-2.2, 5.9, 2.3), (1.45, 0.85, 1.4), "A", 1, 9, EN_SOMBRA, 0.3),
         ((2.4, 6.0, 2.5), (1.45, 0.85, 1.4), "A", 2, 9, EN_SOMBRA, 0.3),
         ((1.5, 6.0, -2.3), (1.45, 0.85, 1.4), "S", 1, 11, EN_SOMBRA, 0.36),
         ((-2.6, 5.6, -2.0), (1.35, 0.8, 1.3), "F", 1, 10, EN_SOMBRA, 0.32),
         ((3.9, 4.7, -0.9), (1.3, 0.8, 1.3), "D", 3, 10, EN_SOMBRA, 0.32),
         ((-3.3, 4.9, -1.0), (1.2, 0.75, 1.2), "I", 1, 9, EN_SOMBRA, 0.28),
         ((0.6, 5.0, 3.3), (1.3, 0.8, 1.2), "A", 1, 8, EN_SOMBRA, 0.26)],
        [(170, 1.4, 0.34), (215, 1.1, 0.32), (262, 0.9, 0.3), (310, 1.2, 0.32), (10, 1.0, 0.3), (75, 0.9, 0.28),
         (125, 1.0, 0.29)],
        [("I", 3, 0.32, 0.55), ("D", 3, 0.3, 0.5), ("S", 2, 0.3, 0.45), ("A", 2, 0.28, 0.4)],
        tam=0.85, madera=1500, voxel=0.045, radio_pie=0.78, nucleo=0.55, atras=0.75, bajo=-0.2, densidad=2.0, umbral=0.82)
    # Racimos lilas que cuelgan bajo la copa, delante, a los dos lados del tronco (det-arbol-viejo-a: cuatro).
    rng = Azar(611)
    for (x, y, z, largo) in ((-1.9, 5.0, -1.5, 0.9), (1.25, 4.75, -1.9, 1.0), (1.75, 4.6, -1.55, 0.7)):
        faldas(p, (x, y - largo, z), (x, y, z), 0.16, color_racimo, rng, perfil=perfil_racimo, puntas=5, paso=0.12,
               caida=1.05, valle=0.72, nup=0.25, bulto=0.16)
    return p


def color_racimo(t, rng):
    """Racimo que cuelga: claro abajo (la punta, al sol) y oscuro arriba, junto a la rama."""
    if t < 0.3:
        return rng.peso([("SenderoLupinoClaro", 0.6), ("SenderoLupino", 0.4)])
    if t < 0.75:
        return rng.peso([("SenderoLupino", 0.6), ("SenderoLupinoClaro", 0.25), ("SenderoLupinoOscuro", 0.15)])
    return rng.peso([("SenderoLupinoOscuro", 0.55), ("SenderoLupino", 0.45)])


if quiero("Arbol_Viejo_A"):
    arbol_viejo_a()


# ================================================================ Helechos
#
# Recorte: det-helechos.jpg (180x120+290+660). Rasgos:
#  1. Mata de 6–9 frondes que salen de un centro y se abren en abanico.
#  2. Cada fronde sube y se arquea: la punta cae.
#  3. Folíolos en peine a los dos lados del nervio, separados por muescas, inclinados hacia la punta.
#  4. Fronde ancha a un tercio y afilada en la punta.
#  5. Amarillo verdoso las de arriba (al sol), verde oscuro las de abajo y las de atrás.


def fronda_pinnada(p, base, acimut, largo, alza, caida, ancho, pinnas, mat, luz, tuerce=0.0):
    """Fronde de helecho: nervio que sale de `base` hacia `acimut` (grados desde +x hacia +z), sube con pendiente
    `alza` y se vence (`caida`); a cada lado, `pinnas` folíolos en peine con muesca entre uno y otro. Dos
    triángulos por folíolo."""
    a = math.radians(acimut)
    d = Vector((math.cos(a), 0.0, math.sin(a)))
    lado0 = Vector((-d.z, 0.0, d.x))
    b = Vector(base)

    def eje(t):
        return b + d * (largo * t) + ARRIBA * (largo * (alza * t - caida * t * t)) + lado0 * (tuerce * largo * t * t)

    rib = [eje(k / pinnas) for k in range(pinnas + 1)]
    verts, caras = [], []
    for k in range(pinnas):
        m0, m1 = rib[k], rib[k + 1]
        tg = (m1 - m0)
        seg = tg.length
        tg = tg / seg
        s = tg.cross(ARRIBA)
        s = s.normalized() if s.length > 1e-6 else lado0
        t = (k + 0.5) / pinnas
        w = ancho * (0.55 + 0.45 * min(1.0, t / 0.3)) * (1.0 - 0.85 * max(0.0, (t - 0.35) / 0.65) ** 1.3)
        for signo in (-1.0, 1.0):
            q0 = m0 + s * (signo * w * 0.85) + tg * (seg * 0.1) - ARRIBA * (w * 0.15)
            q1 = m0 + s * (signo * w) + tg * (seg * 0.62) - ARRIBA * (w * 0.3)
            i = len(verts)
            verts += [tuple(m0), tuple(q0), tuple(q1), tuple(m1)]
            caras.append([i, i + 1, i + 2, i + 3])
    lamina(p, verts, caras, mat, luz, normal_up=0.5)


def helecho(nombre, semilla, frondes):
    """Mata de helecho. `frondes` = [(acimut°, largo, alza, caida, ancho, pinnas)]; las que suben más son claras."""
    p = piece(nombre)
    rng = Azar(semilla)
    luz = (0.0, -0.25, 0.0)
    for (acimut, largo, alza, caida, ancho, pinnas) in frondes:
        a = math.radians(acimut)
        base = (math.cos(a) * 0.04, 0.02, math.sin(a) * 0.04)
        clara = alza - caida * 0.5 > 0.35 or rng.prob(0.3)
        mat = "SenderoHelecho" if clara and rng.prob(0.85) else "SenderoHelechoOscuro"
        fronda_pinnada(p, base, acimut + rng.u(-6, 6), largo, alza, caida, ancho, pinnas, mat, luz, tuerce=rng.u(-0.15, 0.15))
    return p


if quiero("Helecho_A"):
    # Mata alta, frondes de 0,45–0,6 m que suben y se vencen; las de atrás más derechas.
    helecho("Helecho_A", 71, [(90, 0.62, 2.1, 1.45, 0.1, 10), (35, 0.6, 1.8, 1.35, 0.095, 10), (145, 0.6, 1.75, 1.35, 0.095, 10),
                              (330, 0.55, 1.45, 1.3, 0.09, 10), (205, 0.55, 1.4, 1.3, 0.09, 10), (265, 0.5, 1.25, 1.3, 0.085, 10),
                              (300, 0.45, 1.6, 1.45, 0.08, 9)])
if quiero("Helecho_B"):
    # Más baja y tendida: frondes más largas y anchas que se abren hacia los lados, una más alta detrás.
    helecho("Helecho_B", 73, [(70, 0.66, 1.55, 1.35, 0.105, 10), (15, 0.62, 1.2, 1.2, 0.1, 10), (160, 0.62, 1.15, 1.2, 0.1, 10),
                              (215, 0.58, 0.9, 1.05, 0.1, 9), (320, 0.58, 0.85, 1.05, 0.1, 9), (265, 0.52, 0.8, 1.0, 0.095, 9),
                              (115, 0.5, 1.9, 1.5, 0.085, 9)])


# ================================================================ Lupinos
#
# Recortes: det-lupinos-a.jpg (110x70+540+490) y det-lupinos-b.jpg (130x70+150+420). Rasgos:
#  1. 3–5 espigas derechas de 0,25–0,35 m, apretadas, gordas abajo y en punta arriba.
#  2. Lila claro arriba y a la luz, violeta en medio, violeta oscuro abajo.
#  3. Tallo verde corto a la vista entre la roseta y la espiga.
#  4. Roseta de hojas palmeadas verdes, abiertas casi a ras de suelo.
#  5. La B, más suelta: espigas inclinadas hacia fuera y una espiga corta todavía en botón.


def color_lupino(t, rng):
    """Espiga de lupino: violeta con motas lila claro de arriba abajo; la punta, más clara."""
    if t > 0.8:
        return rng.peso([("SenderoLupinoClaro", 0.6), ("SenderoLupino", 0.4)])
    if t > 0.3:
        return rng.peso([("SenderoLupino", 0.55), ("SenderoLupinoClaro", 0.35), ("SenderoLupinoOscuro", 0.1)])
    return rng.peso([("SenderoLupino", 0.55), ("SenderoLupinoOscuro", 0.3), ("SenderoLupinoClaro", 0.15)])


def perfil_lupino(t):
    """Espiga rolliza, casi del mismo grueso hasta arriba y con la punta roma."""
    return (0.85 + 0.15 * min(1.0, t / 0.15)) * (1.0 - 0.45 * t ** 2.2)


# Hoja ancha de la roseta del lupino (det-lupinos-a, -b): óvalo romo. 4 triángulos.
_ANCHA = [(0.0, -0.5), (0.36, -0.28), (0.42, 0.12), (0.0, 0.52), (-0.42, 0.12), (-0.36, -0.28)]
HOJA_ANCHA = (_ANCHA, _triangular(_ANCHA))


def tallo_plano(p, a, b, ancho, mat="SenderoTallo"):
    """Tallo como cinta de dos triángulos (el material de tallo se dibuja por las dos caras)."""
    a, b = Vector(a), Vector(b)
    eje = (b - a).normalized()
    lado = eje.cross(Vector((0.0, 0.0, 1.0)))
    lado = lado.normalized() if lado.length > 1e-4 else Vector((1.0, 0.0, 0.0))
    w0, w1 = lado * ancho, lado * (ancho * 0.7)
    lamina(p, [tuple(a - w0), tuple(a + w0), tuple(b + w1), tuple(b - w1)], [[0, 1, 2, 3]], mat, tuple(a - Vector((0.0, 0.3, 0.0))),
           normal_up=0.6)


def lupino(nombre, semilla, espigas, hojas):
    """Lupino: espigas `(x, z, alto, largo de la espiga)` sobre una roseta de `hojas` hojas anchas."""
    p = piece(nombre)
    rng = Azar(semilla)
    giro = rng.u(0.0, 2.0 * math.pi)
    for i in range(hojas):
        a = giro + 2.0 * math.pi * (i + rng.u(-0.2, 0.2)) / hojas
        r = rng.u(0.08, 0.16)
        fuera = Vector((math.cos(a), 0.0, math.sin(a)))
        en = fuera * r + ARRIBA * rng.u(0.08, 0.2)
        normal = (ARRIBA * 1.0 + fuera * rng.u(0.35, 0.9)).normalized()
        punta = fuera + Vector((0.0, 0.35, 0.0))
        mat = "SenderoTallo" if rng.prob(0.4) else "SenderoMata"
        hoja_arbol(p, en, normal, punta, rng.u(0.17, 0.23), mat, forma=HOJA_ANCHA, luz=(normal + ARRIBA * 0.6).normalized(),
                   pliegue=0.15)
    for (x, z, alto, espiga) in espigas:
        r = math.hypot(x, z)
        fuera = Vector((x, 0.0, z)) / r if r > 1e-3 else Vector((0.0, 0.0, 0.0))
        eje = (ARRIBA + fuera * (0.12 + 0.35 * r) + Vector((rng.u(-0.04, 0.04), 0.0, rng.u(-0.04, 0.04)))).normalized()
        pie = Vector((x * 0.4, 0.0, z * 0.4))
        cima = pie + eje * alto
        arranque = cima - eje * espiga
        tallo_plano(p, pie + ARRIBA * 0.05, arranque + eje * 0.04, 0.014)
        faldas(p, arranque, cima, 0.06 + 0.035 * espiga, color_lupino, rng, perfil=perfil_lupino, puntas=5, paso=0.075,
               valle=0.92, caida=1.0, bulto=0.2, nup=0.7)
    return p


if quiero("Lupino_A"):
    lupino("Lupino_A", 81, [(0.0, 0.03, 0.7, 0.36), (-0.13, -0.05, 0.56, 0.32), (0.14, -0.03, 0.6, 0.33), (0.05, 0.14, 0.5, 0.3)], 7)
if quiero("Lupino_B"):
    lupino("Lupino_B", 83, [(-0.06, 0.02, 0.64, 0.34), (0.18, 0.08, 0.52, 0.3), (-0.19, 0.1, 0.46, 0.28), (0.08, -0.16, 0.3, 0.16)], 8)


# ================================================================ Setas
#
# Recortes: det-setas-suelo.jpg (90x70+60+690) y det-setas-tronco.jpg (70x60+990+340). Rasgos:
#  1. Tres setas de pie largo y fino, crema.
#  2. Sombrero ancho y plano (dos o tres veces el alto), con mamelón en el centro y el borde algo caído.
#  3. Pardo con el centro más claro; láminas crema por debajo.
#  4. Cada una a su altura; la A en el suelo, la B saliendo de la corteza de un tronco (repisa).


def _orienta(p, caras, dentro):
    """Pone las caras mirando lejos del punto `dentro` (coordenadas de la pieza)."""
    c = U(*p.T(tuple(dentro)))
    for f in caras:
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - c) < 0.0:
            f.normal_flip()


def seta(p, pie, cima, radio, rng, eje_sombrero=None, lados=7):
    """Seta: pie de cuatro caras de `pie` a `cima` y sombrero de radio `radio` (láminas debajo, mamelón arriba).
    43 triángulos."""
    pie, cima = Vector(pie), Vector(cima)
    eje_pie = (cima - pie).normalized()
    r = max(0.011, radio * 0.12)
    u0 = eje_pie.orthogonal().normalized()
    v0 = eje_pie.cross(u0)
    anillo = []
    for (c, rr) in ((pie, r * 1.25), (cima, r)):
        for i in range(4):
            a = math.pi * 0.5 * i + 0.4
            anillo.append(tuple(c + (u0 * math.cos(a) + v0 * math.sin(a)) * rr))
    caras = p.mesh(anillo, [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)], "SenderoSetaPie", smooth=True, recalc=False)
    _orienta(p, caras, tuple((pie + cima) / 2.0))
    eje = Vector(eje_sombrero).normalized() if eje_sombrero else eje_pie
    u = eje.orthogonal().normalized()
    v = eje.cross(u)
    alto = radio * rng.u(0.26, 0.34)
    fase = rng.u(0.0, 2.0 * math.pi)
    jit = [rng.u(0.9, 1.06) for _ in range(lados)]

    def aro(rr, h, borde=False):
        out = []
        for i in range(lados):
            a = fase + 2.0 * math.pi * i / lados
            k = jit[i] if borde else 1.0
            out.append(tuple(cima + eje * h + (u * math.cos(a) + v * math.sin(a)) * (rr * k)))
        return out

    dentro, borde = aro(radio * 0.2, -0.004), aro(radio, -alto * 0.3, borde=True)
    caras = p.mesh(dentro + borde, [[i, (i + 1) % lados, lados + (i + 1) % lados, lados + i] for i in range(lados)],
                   "SenderoSetaPie", smooth=True, recalc=False)
    _orienta(p, caras, tuple(cima + eje * (alto * 0.6)))
    # Ala parda y, en el centro, el mamelón más claro.
    medio = aro(radio * 0.5, alto * 0.62)
    caras = [[i, (i + 1) % lados, lados + (i + 1) % lados, lados + i] for i in range(lados)]
    _orienta(p, p.mesh(borde + medio, caras, "SenderoSeta", smooth=True, recalc=False), tuple(cima + eje * (alto * 0.05)))
    caras = [[i, (i + 1) % lados, lados] for i in range(lados)]
    _orienta(p, p.mesh(medio + [tuple(cima + eje * alto)], caras, "SenderoSetaClara", smooth=True, recalc=False),
             tuple(cima + eje * (alto * 0.05)))


if quiero("Seta_A"):
    p = piece("Seta_A")
    rng = Azar(91)
    seta(p, (0.02, -0.02, 0.04), (0.0, 0.3, 0.0), 0.115, rng, eje_sombrero=(0.08, 1.0, -0.12))
    seta(p, (0.11, -0.02, -0.05), (0.16, 0.19, -0.08), 0.09, rng, eje_sombrero=(0.2, 1.0, -0.2))
    seta(p, (-0.08, -0.02, -0.06), (-0.13, 0.11, -0.09), 0.068, rng, eje_sombrero=(-0.3, 1.0, -0.25))

if quiero("Seta_B"):
    # Al pie de un tronco (det-setas-tronco): los pies nacen en la corteza (plano z = 0,06; el tronco queda
    # detrás), a distinta altura, y suben largos y algo vencidos hacia fuera; sombreros escalonados.
    p = piece("Seta_B")
    rng = Azar(93)
    seta(p, (-0.07, 0.1, 0.06), (-0.11, 0.33, -0.03), 0.09, rng, eje_sombrero=(-0.15, 1.0, -0.15))
    seta(p, (0.02, 0.0, 0.05), (0.06, 0.2, -0.06), 0.11, rng, eje_sombrero=(0.08, 1.0, -0.2))
    seta(p, (0.15, 0.03, 0.06), (0.21, 0.13, -0.02), 0.065, rng, eje_sombrero=(0.35, 1.0, -0.15))


# ================================================================ Raíces sueltas
#
# Recorte: det-raices-mojon.jpg (160x50+640+440). Rasgos:
#  1. Raíz que repta sobre la hierba con codos, gruesa en un extremo y en punta hundida en el otro.
#  2. Lomos que se levantan del suelo y vuelven a hundirse.
#  3. Se bifurca: dedos que se agarran al suelo.
#  4. Parda rojiza; el lomo al sol lo da la luz (sin musgo pegado: en la pintura no lo llevan).


def raiz(nombre, semilla, tramos, lados=(5, 5)):
    """Raíz suelta: `tramos` = [(puntos de control, radios)]; el primero es el cuerpo y los demás, ramales. Las dos
    puntas quedan bajo el suelo: los tubos van abiertos."""
    p = piece(nombre)
    for k, (puntos, radios) in enumerate(tramos):
        tubo(p, puntos, radios, "SenderoCorteza", pasos=2, segmentos=lados[0] if k == 0 else lados[1], caps=False)
    return p


if quiero("Raiz_A"):
    # Larga y serpenteante, con un ramal hacia delante y la punta que se hunde.
    raiz("Raiz_A", 101, [
        ([(-1.12, -0.08, 0.05), (-0.88, 0.09, -0.02), (-0.55, 0.12, -0.18), (-0.22, 0.05, 0.02), (0.12, 0.13, 0.16), (0.48, 0.06, 0.02),
          (0.82, 0.06, -0.16), (1.1, -0.04, -0.08)], [0.12, 0.115, 0.1, 0.075, 0.08, 0.055, 0.045, 0.02]),
        ([(0.12, 0.08, 0.1), (0.3, 0.05, 0.3), (0.5, -0.03, 0.42)], [0.05, 0.035, 0.012]),
    ])
if quiero("Raiz_B"):
    # Más corta de cuerpo: se levanta en una rodilla y acaba en tres dedos abiertos.
    raiz("Raiz_B", 103, [
        ([(-1.1, -0.06, 0.0), (-0.8, 0.07, -0.05), (-0.45, 0.16, 0.0), (-0.15, 0.15, 0.04), (0.2, 0.06, 0.0), (0.5, 0.04, -0.03)],
         [0.13, 0.12, 0.1, 0.09, 0.075, 0.06]),
        ([(0.45, 0.05, -0.03), (0.75, 0.04, -0.2), (1.1, -0.04, -0.3)], [0.05, 0.035, 0.012]),
        ([(0.45, 0.05, -0.02), (0.8, 0.05, 0.02), (1.05, -0.04, 0.05)], [0.045, 0.032, 0.012]),
        ([(0.45, 0.05, 0.0), (0.7, 0.04, 0.2), (0.9, -0.04, 0.33)], [0.04, 0.03, 0.01]),
    ], lados=(5, 4))


# ================================================================ Hierba
#
# Recorte: det-suelo-hierba.jpg (240x120+620+480). Rasgos:
#  1. Matas bajas (0,25 m) de briznas anchas que se abren y se vencen.
#  2. Amarillo verdoso al sol, verde oliva y verde oscuro abajo.
#  3. La C con florecillas blancas sueltas por encima.
# Baratas (≤ 60 triángulos): tres triángulos por brizna, tres por flor y uno por tallo de flor.


def hierba(nombre, semilla, briznas, abre, alto, mats, flores=0):
    p = piece(nombre)
    rng = Azar(semilla)
    for i in range(briznas):
        k = (i + 0.5) / briznas
        a = i * 2.39996 + rng.u(-0.3, 0.3) + semilla
        r0 = 0.14 * math.sqrt(k)
        e = math.radians(abre[0] + (abre[1] - abre[0]) * k + rng.u(-6.0, 6.0))
        d = Vector((math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)))
        largo = alto * rng.u(0.75, 1.05) * (1.15 - 0.35 * k)
        hoja_larga(p, (math.cos(a) * r0, 0.0, math.sin(a) * r0), d, largo, rng.u(0.05, 0.075), rng.u(0.15, 0.45) * (0.6 + k),
                   rng.peso(mats), nc=(0.0, -0.3, 0.0), nup=0.5)
    for i in range(flores):
        a = i * 2.39996 + 1.3
        r = 0.18 * math.sqrt((i + 0.6) / flores)
        c = Vector((math.cos(a) * r, rng.u(0.12, 0.19), math.sin(a) * r))
        tallo_plano(p, (c.x * 0.6, 0.0, c.z * 0.6), tuple(c), 0.006, mat="SenderoTallo")
        rr = rng.u(0.022, 0.03)
        g = rng.u(0.0, 6.28)
        borde = [tuple(c + Vector((math.cos(g + j * 1.2566) * rr, 0.004, math.sin(g + j * 1.2566) * rr))) for j in range(5)]
        lamina(p, borde, [[0, 1, 2, 3, 4]], "SenderoFlorBlanca", tuple(c - Vector((0.0, 0.3, 0.0))), normal_up=0.8)
    return p


if quiero("Hierba_A"):
    hierba("Hierba_A", 111, 19, (70.0, 32.0), 0.26, [("SenderoHierba", 5), ("SenderoHierbaClara", 3), ("SenderoMata", 2)])
if quiero("Hierba_B"):
    hierba("Hierba_B", 113, 19, (84.0, 42.0), 0.28, [("SenderoHierba", 4), ("SenderoMata", 4), ("SenderoHierbaClara", 2)])
if quiero("Hierba_C"):
    hierba("Hierba_C", 117, 10, (75.0, 35.0), 0.22, [("SenderoHierbaClara", 4), ("SenderoHierba", 4), ("SenderoMata", 2)], flores=6)


# ================================================================ Exportación y vistas

VIEWS.update({"pintura": (-12, 28)})
FONDO = (0.09, 0.12, 0.1)


def _material_vista(nombre, color):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.diffuse_color = (*color, 1.0)
    return m


def _objeto_vista(nombre, verts, caras, mat):
    viejo = bpy.data.objects.get(nombre)
    if viejo is not None:
        bpy.data.objects.remove(viejo, do_unlink=True)
    malla = bpy.data.meshes.new(nombre)
    malla.from_pydata(verts, [], caras)
    malla.materials.append(mat)
    o = bpy.data.objects.new(nombre, malla)
    bpy.context.scene.collection.objects.link(o)
    return o


def _gato(x, z):
    """Gato de prueba de 0,85 m (cuerpo, cabeza y orejas), solo para ver la escala en la vista del arco."""
    bm = bmesh.new()
    for (cy, rx, ry) in ((0.3, 0.17, 0.3), (0.66, 0.16, 0.15)):
        res = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0)
        for v in res["verts"]:
            v.co = U(x + v.co.x * rx, cy + v.co.z * ry, z + v.co.y * rx)
    for sx in (-1.0, 1.0):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=0.06, radius2=0.0, depth=0.12)
        for v in res["verts"]:
            v.co = U(x + sx * 0.09 + v.co.x, 0.79 + v.co.z, z + v.co.y)
    malla = bpy.data.meshes.new("_gato")
    bm.to_mesh(malla)
    bm.free()
    malla.materials.append(_material_vista("_gato", (0.02, 0.02, 0.025)))
    viejo = bpy.data.objects.get("_gato")
    if viejo is not None:
        bpy.data.objects.remove(viejo, do_unlink=True)
    o = bpy.data.objects.new("_gato", malla)
    bpy.context.scene.collection.objects.link(o)
    return o


def _vano():
    """Contorno del vano libre que pide el plano (3 m de ancho en el suelo, 3,2 m de alto), en rojo."""
    pts = [(1.5 * math.cos(math.pi * i / 24), 3.2 * math.sin(math.pi * i / 24)) for i in range(25)]
    verts, caras = [], []
    for i, (x, y) in enumerate(pts):
        for (dx, dy) in ((0.0, 0.0), (0.0, 0.05)):
            verts.append(tuple(U(x, y + dy - (0.05 if i in (0, 24) else 0.0), -0.02)))
    for i in range(24):
        caras.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    # El ancho pisable del sendero (2,4 m) hasta la altura del gato con margen (1,2 m).
    for (a, b) in ((-1.2, -1.16), (1.16, 1.2)):
        n = len(verts)
        verts += [tuple(U(a, 0.0, -0.02)), tuple(U(b, 0.0, -0.02)), tuple(U(b, 1.2, -0.02)), tuple(U(a, 1.2, -0.02))]
        caras.append((n, n + 1, n + 2, n + 3))
    return _objeto_vista("_vano", verts, caras, _material_vista("_vano", (0.9, 0.05, 0.05)))


def vistas(lote, carpeta, coleccion="SenderoPlantas", fondo=FONDO):
    """Saca varias vistas previas en una sola ejecución, con un suelo debajo de las piezas. `lote` =
    "alias>Prefijo1,Prefijo2:vista1,vista2;…" (el alias es opcional). Con el alias «arco» o «vano», los dos árboles
    del arco van montados en su sitio con un gato de prueba; «vano» dibuja también el vano libre."""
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
    scene.render.resolution_x, scene.render.resolution_y = 1800, 1100
    cam = scene.camera
    if cam is None:
        cam_data = bpy.data.cameras.new("Vista")
        cam_data.type = "ORTHO"
        cam = bpy.data.objects.new("Vista", cam_data)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam_data = cam.data
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Fondo")
    scene.world.color = fondo
    objetos = bpy.data.collections[coleccion].objects
    mat_suelo = _material_vista("_suelo", (0.11, 0.09, 0.05))
    for trabajo in [t for t in lote.split(";") if t.strip()]:
        nombres, _, lista = trabajo.strip().partition(":")
        alias, _, nombres = nombres.rpartition(">")
        only = [n for n in nombres.split(",") if n]
        montadas = [n[:-1] for n in only if n.endswith("=")]
        prefijos = tuple(n.rstrip("=") for n in only)
        visibles = [o for o in objetos if o.name.startswith(prefijos)]
        if not visibles:
            print(f"[lote] ninguna pieza empieza por {prefijos}")
            continue
        for o in objetos:
            o.hide_render = o not in visibles
        for nombre in ("_gato", "_vano", "_suelo"):
            viejo = bpy.data.objects.get(nombre)
            if viejo is not None:
                bpy.data.objects.remove(viejo, do_unlink=True)
        extra = ([_gato(0.0, -0.4)] + ([_vano()] if alias == "vano" else [])) if alias in ("arco", "vano") else []
        for vista in [v for v in (lista or "sur").split(",") if v]:
            azimut, elevacion = (math.radians(v) for v in VIEWS[vista])
            cam.rotation_euler = (math.radians(90) - elevacion, 0, math.radians(180) - azimut)
            bpy.context.view_layer.update()
            giro = cam.matrix_world.to_3x3()
            derecha, arriba, atras = giro @ Vector((1, 0, 0)), giro @ Vector((0, 1, 0)), giro @ Vector((0, 0, 1))
            if alias in ("arco", "vano"):
                for o in visibles:
                    o.location = U(-ARCO_SEPARACION / 2.0 if o.name.endswith("Oeste") else ARCO_SEPARACION / 2.0, 0.0, 0.0)
            else:
                plano = Vector((derecha.x, derecha.y, 0.0)).normalized()
                cursor, grupos = 0.0, {}
                for o in visibles:
                    base = next((n for n in montadas if o.name.startswith(n)), o.name)
                    if base not in grupos:
                        miembros = [m for m in visibles if m.name.startswith(base)] if base in montadas else [o]
                        radio = max((max(abs(v.co.x), abs(v.co.y)) for m in miembros for v in m.data.vertices), default=0.5)
                        cursor += radio
                        grupos[base] = plano * cursor
                        cursor += radio + 0.4
                    o.location = grupos[base]
            bpy.context.view_layer.update()
            esquinas = [o.matrix_world @ Vector(c) for o in visibles + extra for c in o.bound_box]
            xs, ys = [c.x for c in esquinas], [c.y for c in esquinas]
            m = 0.25 + 0.06 * max(max(xs) - min(xs), max(ys) - min(ys))
            suelo = _objeto_vista("_suelo", [(min(xs) - m, min(ys) - m, -0.004), (max(xs) + m, min(ys) - m, -0.004),
                                             (max(xs) + m, max(ys) + m, -0.004), (min(xs) - m, max(ys) + m, -0.004)],
                                  [(0, 1, 2, 3)], mat_suelo)
            esquinas = [Vector((c.x, c.y, max(c.z, 0.0))) for c in esquinas]
            centro = sum(esquinas, Vector()) / max(len(esquinas), 1)
            us = [(c - centro).dot(derecha) for c in esquinas]
            vs = [(c - centro).dot(arriba) for c in esquinas]
            cam.location = centro + derecha * ((min(us) + max(us)) / 2) + arriba * ((min(vs) + max(vs)) / 2) + atras * 150
            cam_data.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * 1800 / 1100, 0.5) * 1.1
            cam_data.clip_end = 500
            ruta_png = os.path.join(carpeta, f"{(alias or prefijos[0]).lower()}_{vista}.png")
            scene.render.filepath = ruta_png
            bpy.ops.render.render(write_still=True)
            print(f"[lote] {ruta_png}")
            bpy.data.objects.remove(suelo, do_unlink=True)
        for o in extra:
            bpy.data.objects.remove(o, do_unlink=True)


def avisa_topes():
    for p in pieces:
        tope = next((t for (pre, t) in TOPES.items() if p.name.startswith(pre)), None)
        tris = p.triangles()
        if tope is not None and tris > tope:
            print(f"[tope] {p.name}: {tris} triángulos, tope {tope}")


for _p in pieces:
    orientar(_p)
avisa_topes()
termina(collection_name="SenderoPlantas", view="sur", fondo=FONDO)

_lote = os.environ.get("SENDERO_LOTE", "")
if _lote:
    _carpeta = os.environ.get("SENDERO_VISTAS") or (
        os.path.dirname(os.path.abspath(argv[2])) if len(argv) > 2 and argv[2] not in ("", "-")
        else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Sendero", "vistas"))
    vistas(_lote, os.path.abspath(_carpeta))
