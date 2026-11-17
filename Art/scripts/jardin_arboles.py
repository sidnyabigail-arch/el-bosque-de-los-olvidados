"""Kit «árboles» del Jardín del Último Atardecer (PLANO-JARDIN.md, §4.5): arces de otoño, matorrales y rocas.

    ~/blender/blender --background --factory-startup --python Art/scripts/jardin_arboles.py -- \
        Art/JardinUltimo/arboles_v1.blend Art/JardinUltimo/fbx/Jardin_Arboles.fbx \
        Art/JardinUltimo/vistas/arboles_<algo>.png [Prefijo1,Prefijo2 [sur|iso|bajo]]

Referencia: Art/Regions/conceptos-v1/02-jardin-ultimo-atardecer.png. Los árboles de la pintura son matas
separadas, como nubes, de hojas grandes de lóbulos romos; arriba claras y abajo oscuras, con huecos oscuros
por donde se ven ramas gruesas; los troncos son gruesos y retorcidos, con nervios de corteza y raíces.

Todo sale de semillas fijas: el kit es idéntico en cada ejecución.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_base import *  # noqa: E402,F401,F403

# Claves nuevas (colores de vista previa; los de juego los pone Unity). Son hojas: láminas de dos caras.
MATERIALS.update({
    "HojaDorada": (1.0, 0.84, 0.34),   # luces de los arces dorados
    "HojaOliva": (0.70, 0.64, 0.22),   # hoja menuda amarillo verdosa de los matorrales y fleco del musgo
})

CORTEZA = "CortezaOtono"
ARRIBA = Vector((0.0, 1.0, 0.0))
SIN_HOJAS = bool(os.environ.get("JARDIN_SIN_HOJAS"))  # solo para revisar troncos y ramas en la vista previa


# ---------------------------------------------------------------- hoja de arce de la pintura
#
# Las hojas del concepto no son estrellas de puntas finas: son manchas de cinco lóbulos gruesos y romos, con
# senos estrechos. El contorno se da por lóbulos (eje, largo y puntos de la punta) alrededor del centro de la
# hoja; la punta mira a +v.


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


# Hoja principal: ápice en punta roma (tres puntos) y cuatro lóbulos de dos puntos (hombro y punta). 14 triángulos.
HOJA = _forma([(0, 0.55, [(-20, 0.84), (0, 1.0), (20, 0.84)]),
               (66, 0.52, [(-20, 0.9), (12, 1.0)]),
               (130, 0.45, [(-19, 0.9), (12, 1.0)])], [0.28, 0.28], 0.19)
# Hoja sencilla para lo que se ve de lejos: cinco lóbulos romos de dos puntos. 13 triángulos.
HOJA_LEJOS = _forma([(0, 0.52, [(-19, 0.96), (19, 0.96)]),
                     (67, 0.52, [(-19, 0.96), (19, 0.96)]),
                     (132, 0.46, [(-18, 0.96), (18, 0.96)])], [0.29, 0.29], 0.2)
# Hoja menuda de los matorrales y del fleco del musgo: óvalo apuntado. 4 triángulos.
_HOJITA = [(0.0, -0.5), (0.3, -0.22), (0.34, 0.1), (0.0, 0.5), (-0.34, 0.1), (-0.3, -0.22)]
HOJITA = (_HOJITA, _triangular(_HOJITA))


def hoja(p, en, normal, punta, tam, mat, forma=HOJA, luz=None, ancho=1.0, pliegue=0.0):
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
    # `Piece.mesh` da a cada vértice la normal que sale de `normal_center`: con el centro muy lejos, detrás de
    # la hoja, todos los vértices llevan la misma normal `luz`.
    centro = tuple(en - Vector(luz).normalized() * 1000.0) if luz is not None else None
    # `pliegue` dobla la hoja por el nervio central (los lados suben o bajan): de canto no queda en una raya.
    p.mesh([tuple(en + lado * (u * tam * ancho) + punta * (v * tam) + normal * (pliegue * tam * (abs(u) - 0.2))) for (u, v) in puntos],
           triangulos, mat, normal_center=centro, recalc=False)


# ---------------------------------------------------------------- matas
#
# Una mata es un elipsoide abollado del color de la sombra (para que entre las hojas se vea oscuro) cubierto
# de hojas grandes. La cámara del juego mira siempre desde 18–35° sobre el horizonte, sea cual sea el giro del
# árbol, así que las hojas se orientan para verse de cara desde ahí:
# - «pétalos»: miran hacia fuera y hacia arriba, como las escamas de una piña abierta;
# - «aletas»: salen de la mata en planos verticales, con la punta hacia fuera; recortan la silueta.
# Cada hoja lleva una sola normal (la de la mata, con un desvío propio): tonos planos, claros arriba y oscuros
# abajo, y las hojas del casquete son del material claro.


def bola(p, centro, radios, mat, semilla=0, relieve=0.1, subdiv=2, frecuencia=1.6, liso=True):
    """Elipsoide abollado, como `Piece.blob` (mismo ruido), pero con las caras siempre hacia fuera: `blob` las
    reorienta con normales sin actualizar y, estirado o girado, a veces sale del revés (se vería por dentro,
    porque estos materiales solo se dibujan por la cara exterior). subdiv: 1 = 20 caras, 2 = 80."""
    verts = bmesh.ops.create_icosphere(p.bm, subdivisions=subdiv, radius=1.0)["verts"]
    desfase = Vector((semilla * 7.13, semilla * 3.71, semilla * 1.93))
    medio = Vector(U(*p.T(tuple(centro))))
    for v in verts:
        d = v.co.normalized()
        k = 1.0 + relieve * noise.noise(d * frecuencia + desfase)
        v.co = U(*p.T((centro[0] + d.x * radios[0] * k, centro[1] + d.y * radios[1] * k, centro[2] + d.z * radios[2] * k)))
    indice = p.slot(mat)
    for f in {f for v in verts for f in v.link_faces}:
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - medio) < 0.0:
            f.normal_flip()
        f.material_index = indice
        f.smooth = liso


def _girar(v, eje, angulo):
    """Gira el vector `v` alrededor del eje unitario `eje`."""
    c, s = math.cos(angulo), math.sin(angulo)
    return v * c + eje.cross(v) * s + eje * eje.dot(v) * (1.0 - c)


def mata(p, centro, radios, principal, clara, sombra, semilla, hojas=70, tam=0.6, giro=0.0, bajo=-0.35,
         fuera=None, parte_clara=0.36, parte_aleta=0.3, relieve=0.26, forma=HOJA, nucleo=0.6, subdiv=1, arriba=0.3,
         desvio=0.22):
    """Mata de hojas centrada en `centro` con semiejes `radios` (x, y, z) girada `giro` grados.
    `fuera` = dirección (x, z) desde el eje del árbol: ese lado lleva más hojas que el que mira al tronco.
    `bajo` (−1…1) = hasta dónde bajan las hojas por debajo del ecuador."""
    rx, ry, rz = radios
    rng = random.Random(semilla * 7919 + 13)
    desfase = Vector((semilla * 7.13, semilla * 3.71, semilla * 1.93))
    frecuencia = 1.6
    p.push(centro[0], centro[1], centro[2], yaw=giro)
    if nucleo > 0:
        bola(p, (0.0, 0.0, 0.0), (rx * nucleo, ry * nucleo, rz * nucleo), sombra, semilla, relieve, subdiv, frecuencia)
    if SIN_HOJAS:
        p.pop()
        return
    fuera_local = None
    if fuera is not None and (abs(fuera[0]) + abs(fuera[1])) > 1e-6:
        g = math.radians(giro)
        f = Vector((fuera[0], 0.0, fuera[1])).normalized()
        # Inversa del giro de `push`: de coordenadas de la pieza a las de la mata.
        fuera_local = Vector((f.x * math.cos(g) - f.z * math.sin(g), 0.0, f.x * math.sin(g) + f.z * math.cos(g)))
    media = 0.8 if fuera_local is not None else 1.0
    candidatos = max(1, int(round(hojas / media)))
    for i in range(candidatos):
        t = (i + 0.5) / candidatos
        y = 1.0 - t * (1.0 - bajo)
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = i * 2.39996 + semilla * 1.7
        d = Vector((r * math.cos(a), y, r * math.sin(a)))
        if fuera_local is not None:
            # El lado que mira al tronco queda tapado por las otras matas: menos hojas ahí (salvo arriba).
            peso = min(1.0, 0.58 + 0.42 * max(0.0, d.dot(fuera_local) + 0.4) + 0.5 * max(0.0, d.y - 0.45))
            if rng.random() > peso:
                continue
        k = 1.0 + relieve * noise.noise(d * frecuencia + desfase)
        base = Vector((d.x * rx, d.y * ry, d.z * rz)) * k
        n = Vector((d.x / rx, d.y / ry, d.z / rz)).normalized()
        escala = tam * rng.uniform(0.84, 1.2)
        # Tonos agrupados, como en la pintura: el casquete de arriba es claro (con alguna hoja del color base)
        # y la falda queda del color base.
        casquete = d.y + rng.uniform(-0.2, 0.2) > 1.0 - 1.35 * parte_clara
        mat = clara if (clara and casquete and rng.random() < 0.82) else principal
        # Normal de sombreado: la de la mata (bola), algo hacia arriba y con un desvío propio de cada hoja.
        luz = (n * 0.5 + d * 0.5 + ARRIBA * arriba
               + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * desvio).normalized()
        acimut = Vector((n.x, 0.0, n.z))
        if acimut.length < 0.3:
            g = rng.uniform(0.0, 2 * math.pi)
            acimut = Vector((math.cos(g), 0.0, math.sin(g)))
        acimut.normalize()
        if abs(d.y) < 0.5 and rng.random() < parte_aleta:
            # Aleta: la punta sale de la mata (algo caída) en un plano vertical; se ve de cara cuando queda en el
            # borde de la mata y de canto cuando queda en el centro: recorta la silueta desde cualquier lado.
            punta = (n + Vector((0.0, -rng.uniform(0.0, 0.45), 0.0))).normalized()
            tangente = punta.cross(ARRIBA)
            tangente = tangente.normalized() if tangente.length > 0.2 else acimut.cross(ARRIBA)
            cara = _girar(tangente, punta, math.radians(rng.uniform(-45.0, 45.0)))
            en = base * rng.uniform(0.9, 1.0) + punta * (escala * 0.3)
        else:
            # Pétalo: mira hacia fuera y hacia arriba esté donde esté (la cámara mira desde 18–35° de altura),
            # así que se ve de cara en todo el lado de la mata que mira a la cámara. En la cresta las hojas se
            # levantan más (asoman enteras por encima de la mata) y en la falda cuelgan.
            if d.y > 0.6:
                elevacion = rng.uniform(18.0, 42.0)
            elif d.y > 0.0:
                elevacion = rng.uniform(28.0, 52.0)
            else:
                elevacion = rng.uniform(12.0, 36.0)
            elevacion = math.radians(elevacion)
            hacia = _girar(acimut, ARRIBA, math.radians(rng.uniform(-30.0, 30.0)))
            cara = hacia * math.cos(elevacion) + ARRIBA * math.sin(elevacion)
            sube = (ARRIBA - cara * cara.y).normalized()
            # Arriba, las puntas suben; abajo, cuelgan.
            vuelta = rng.uniform(-75.0, 75.0) + (180.0 if rng.random() > 0.5 + 0.9 * d.y else 0.0)
            punta = _girar(sube, cara, math.radians(vuelta))
            en = base * rng.uniform(0.95, 1.1)
        hoja(p, en, cara, punta, escala, mat, forma=forma, luz=luz, ancho=rng.uniform(0.9, 1.08),
             pliegue=rng.choice((-1.0, 1.0)) * rng.uniform(0.12, 0.3))
    p.pop()


# ---------------------------------------------------------------- troncos


class Esqueleto:
    """Esqueleto de un árbol para `Piece.skin`: nodos con radio unidos por aristas. El primero es la base."""

    def __init__(self):
        self.pos, self.radio, self.aristas = [], [], []

    def nodo(self, padre, pos, radio):
        self.pos.append(tuple(pos))
        self.radio.append(radio)
        if padre is not None:
            self.aristas.append((padre, len(self.pos) - 1))
        return len(self.pos) - 1

    def cadena(self, padre, puntos, radios):
        """Añade una rama de varios nodos seguidos; devuelve sus índices."""
        indices = []
        for pos, radio in zip(puntos, radios):
            padre = self.nodo(padre, pos, radio)
            indices.append(padre)
        return indices

    def piel(self, p, niveles=1):
        p.skin(self.pos, self.aristas, self.radio, CORTEZA, levels=niveles, root=0)


def raices(esqueleto, base, semilla, cuantas=5, radio_tronco=0.6, largo=1.25, grosor=0.2):
    """Raíces que se abren desde la base del tronco, a ras de suelo, y se hunden en la punta."""
    rng = random.Random(semilla * 53 + 7)
    x0, _, z0 = esqueleto.pos[base]
    for i in range(cuantas):
        a = 2 * math.pi * (i + rng.uniform(-0.28, 0.28)) / cuantas + semilla * 0.9
        tramo = largo * rng.uniform(0.7, 1.3)
        g = grosor * rng.uniform(0.8, 1.25)
        giro = rng.uniform(-0.45, 0.45)
        r1, r2 = radio_tronco + 0.42 * tramo, radio_tronco + tramo
        esqueleto.cadena(base, [(x0 + r1 * math.cos(a + giro * 0.4), 0.02 + g * 0.25, z0 + r1 * math.sin(a + giro * 0.4)),
                                (x0 + r2 * math.cos(a + giro), -0.1, z0 + r2 * math.sin(a + giro))], [g, g * 0.25])


def _eje(cadena, y):
    """Centro y radio del tronco a la altura `y`. `cadena`: [((x, y, z), radio)] de abajo arriba."""
    if y <= cadena[0][0][1]:
        return Vector(cadena[0][0]), cadena[0][1]
    for (a, ra), (b, rb) in zip(cadena, cadena[1:]):
        if y <= b[1]:
            t = (y - a[1]) / max(b[1] - a[1], 1e-6)
            return Vector(a).lerp(Vector(b), t), ra + (rb - ra) * t
    return Vector(cadena[-1][0]), cadena[-1][1]


def nervios(p, cadena, semilla, cuantos=5, desde=0.25, alto=3.2, grosor=0.12, vuelta=0.3, pasos=6):
    """Nervios de corteza: cordones que suben pegados al tronco girando despacio y se funden con él arriba.
    Dan el tronco retorcido de la pintura."""
    rng = random.Random(semilla * 31 + 5)
    for i in range(cuantos):
        angulo = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / cuantos + semilla * 0.9
        sentido = vuelta * rng.uniform(0.6, 1.4)
        tope = alto * rng.uniform(0.75, 1.1)
        g = grosor * rng.uniform(0.8, 1.25)
        puntos, radios = [], []
        for k in range(pasos + 1):
            t = k / pasos
            y = desde + (tope - desde) * t
            centro, radio = _eje(cadena, y)
            a = angulo + sentido * y
            grueso = g * (1.0 - 0.5 * t) * (0.6 if k == 0 else 1.0)
            # La piel alisada queda algo por dentro del radio del esqueleto; los extremos se hunden en el tronco.
            fondo = radio * 0.9 - grueso * (0.35 + (0.7 if k in (0, pasos) else 0.0))
            puntos.append((centro.x + math.cos(a) * fondo, y, centro.z + math.sin(a) * fondo))
            radios.append(grueso)
        p.sweep(puntos, radios, CORTEZA, segments=6)


def rama_curva(p, desde, hasta, r0, r1, comba=0.3, segmentos=5, tramos=3):
    """Rama de `desde` a `hasta` que sale con poca pendiente y se levanta al final (con comba negativa, cae)."""
    a, b = Vector(desde), Vector(hasta)
    puntos, radios = [], []
    for k in range(tramos + 1):
        t = k / tramos
        q = a.lerp(b, t)
        q.y -= comba * math.sin(math.pi * t) * (b - a).length * 0.35
        puntos.append(tuple(q))
        radios.append(r0 + (r1 - r0) * t)
    p.sweep(puntos, radios, CORTEZA, segments=segmentos)


PALETAS = {
    "Rojo": ("HojaRoja", "HojaNaranja", "FollajeRojoSombra"),
    "Naranja": ("HojaNaranja", "HojaAmarilla", "FollajeNaranjaSombra"),
    "Dorado": ("HojaAmarilla", "HojaDorada", "FollajeDoradoSombra"),
}


# ---------------------------------------------------------------- arces altos (norte): 9–10 m
#
# Como el arce naranja de la esquina noroeste de la pintura: tronco grueso y retorcido, desnudo hasta media
# altura; una rama maestra baja y larga, casi horizontal, con una mata colgando en la punta; otras dos que
# suben más, y una guía. Las matas de abajo dejan una ventana (hacia −z con giro 0) por donde se ven el
# tronco, la horquilla y las ramas.

# (radio desde la horquilla, ángulo°, altura, semiejes, rama de la que cuelga, nodo, hojas)
ALTO_MATAS = [
    (3.7, -15.0, 4.9, (1.5, 0.85, 1.3), "A", 2, 72),
    (2.2, 12.0, 5.95, (1.35, 0.9, 1.25), "A", 1, 66),
    (3.1, -62.0, 5.45, (1.3, 0.85, 1.2), "A", 0, 64),
    (3.25, 125.0, 5.8, (1.45, 0.95, 1.35), "B", 2, 72),
    (3.0, 66.0, 5.35, (1.35, 0.9, 1.25), "D", 1, 66),
    (3.2, 200.0, 5.5, (1.5, 0.95, 1.35), "C", 2, 74),
    (2.15, 85.0, 7.1, (1.35, 0.9, 1.25), "G", 1, 66),
    (2.2, 205.0, 6.9, (1.35, 0.9, 1.25), "G", 1, 66),
    (2.05, 325.0, 7.25, (1.35, 0.9, 1.25), "G", 2, 66),
    (0.95, 30.0, 8.3, (1.3, 0.88, 1.2), "G", 3, 66),
    (1.0, 200.0, 7.95, (1.25, 0.85, 1.15), "G", 3, 62),
]


def arce_alto(nombre, color, semilla, giro=0.0):
    p = piece(nombre)
    principal, clara, sombra = PALETAS[color]
    rng = random.Random(semilla)
    b = [rng.uniform(-0.15, 0.15) for _ in range(8)]
    cadena = [((0.0, 0.12, 0.0), 0.68), ((0.03 + b[0] * 0.3, 0.55, b[1] * 0.3), 0.58), ((0.09 + b[0], 1.0, b[1]), 0.53),
              ((0.2 + b[2], 1.9, 0.1 + b[3]), 0.48), ((0.02 + b[4], 2.8, 0.12 + b[5]), 0.45), ((-0.1 + b[6], 3.5, b[7]), 0.46)]
    e = Esqueleto()
    tronco = e.cadena(None, [c[0] for c in cadena], [c[1] for c in cadena])
    raices(e, tronco[0], semilla, cuantas=5, radio_tronco=0.55, largo=1.3, grosor=0.24)
    hx, hy, hz = cadena[-1][0]
    g0 = math.radians(giro)

    def polar(radio, grados, y):
        a = math.radians(grados) + g0
        return (hx + radio * math.cos(a), y, hz + radio * math.sin(a))

    ramas = {}
    ramas["G"] = e.cadena(tronco[-1], [(hx + 0.12, 4.6, hz + 0.05), (hx + 0.3, 5.7, hz + 0.1), (hx + 0.1, 6.85, hz), (hx + 0.2, 7.7, hz + 0.05)],
                          [0.32, 0.24, 0.16, 0.1])
    desvio = [rng.uniform(-8.0, 8.0) for _ in range(4)]
    ramas["A"] = e.cadena(tronco[-1], [polar(1.1, -15 + desvio[0], hy + 0.28), polar(2.35, -12 + desvio[0], hy + 0.5),
                                       polar(3.4, -16 + desvio[0], hy + 0.9)], [0.3, 0.23, 0.15])
    ramas["B"] = e.cadena(tronco[-1], [polar(1.0, 128 + desvio[1], hy + 0.7), polar(1.95, 124 + desvio[1], hy + 1.4),
                                       polar(2.7, 126 + desvio[1], hy + 2.0)], [0.27, 0.2, 0.13])
    ramas["C"] = e.cadena(tronco[-1], [polar(1.0, 198 + desvio[2], hy + 0.65), polar(1.9, 202 + desvio[2], hy + 1.3),
                                       polar(2.6, 200 + desvio[2], hy + 1.75)], [0.27, 0.2, 0.13])
    ramas["D"] = e.cadena(ramas["G"][0], [polar(1.0, 62 + desvio[3], 5.0), polar(2.0, 66 + desvio[3], 5.15)], [0.2, 0.13])
    e.piel(p)
    nervios(p, cadena, semilla, cuantos=5, alto=3.4, grosor=0.16)

    for n, (radio, grados, y, radios, de, nodo, hojas) in enumerate(ALTO_MATAS):
        grados += rng.uniform(-7.0, 7.0)
        c = polar(radio * rng.uniform(0.94, 1.06), grados, y + rng.uniform(-0.15, 0.15))
        radios = tuple(r * rng.uniform(0.94, 1.06) for r in radios)
        rama_curva(p, e.pos[ramas[de][nodo]], (c[0], c[1] - radios[1] * 0.3, c[2]), 0.15 if de != "G" else 0.12, 0.06,
                   comba=0.22 if de != "G" else 0.1)
        mata(p, c, radios, principal, clara, sombra, semilla * 17 + n, hojas=hojas, tam=0.74,
             giro=-(grados + giro) + 90.0, fuera=(c[0] - hx, c[2] - hz) if radio > 1.0 else None)
    return p


# ---------------------------------------------------------------- arces bajos (sur, este y oeste): 3,2–3,6 m
#
# Como el arce rojo del suroeste de la pintura: tronco grueso e inclinado que se abre a 1,35 m en cuatro ramas;
# copa ancha y tendida detrás y a los lados del tronco, abierta por delante (−z) para que se vean el tronco y
# la horquilla; una rama baja, casi horizontal, lleva una mata aparte hacia el lado al que se inclina.
# El de `espejo` se inclina hacia −x.

# (centro, semiejes, giro°, hojas, parte clara, rama, nodo)
BAJO_MATAS = [
    ((-1.25, 2.12, 0.55), (1.15, 0.58, 0.95), 10.0, 124, 0.36, "L", 1),  # masa grande de delante, a la izquierda
    ((-2.1, 1.75, 0.4), (0.76, 0.48, 0.72), -25.0, 70, 0.3, "L", 1),     # extremo izquierdo, más bajo
    ((0.05, 2.77, 1.05), (0.9, 0.5, 0.82), 0.0, 100, 0.42, "M", 1),      # cima, detrás del tronco
    ((1.15, 2.25, 0.45), (0.8, 0.5, 0.75), 20.0, 90, 0.52, "M", 1),      # delante a la derecha, la más anaranjada
    ((1.66, 1.34, -0.1), (0.78, 0.55, 0.7), 5.0, 86, 0.4, "R", 1),       # mata baja de la rama horizontal
    ((1.0, 2.62, 1.75), (0.9, 0.52, 0.8), 0.0, 78, 0.38, "B", 1),        # detrás a la derecha, alta
    ((-1.2, 2.6, 1.6), (0.95, 0.52, 0.82), 15.0, 80, 0.36, "B", 1),      # detrás a la izquierda, alta
]


def arce_bajo(nombre, color, semilla, espejo=False):
    p = piece(nombre)
    principal, clara, sombra = PALETAS[color]
    rng = random.Random(semilla)
    s = -1.0 if espejo else 1.0

    def E(v):
        return (s * v[0], v[1], v[2])

    cadena = [(E((0.0, 0.08, 0.0)), 0.42), (E((0.1, 0.5, 0.0)), 0.33), (E((0.27, 0.95, 0.03)), 0.29), (E((0.42, 1.35, 0.05)), 0.28)]
    e = Esqueleto()
    tronco = e.cadena(None, [c[0] for c in cadena], [c[1] for c in cadena])
    raices(e, tronco[0], semilla, cuantas=5, radio_tronco=0.34, largo=0.85, grosor=0.16)
    ramas = {
        "L": e.cadena(tronco[-1], [E((0.05, 1.8, 0.3)), E((-0.6, 2.05, 0.55))], [0.19, 0.13]),
        "M": e.cadena(tronco[-1], [E((0.72, 1.85, 0.3)), E((0.9, 2.2, 0.5))], [0.2, 0.13]),
        "R": e.cadena(tronco[-1], [E((0.95, 1.38, -0.05)), E((1.45, 1.3, -0.1))], [0.15, 0.1]),
        "B": e.cadena(tronco[-1], [E((0.35, 1.8, 0.85)), E((0.2, 2.0, 1.4))], [0.16, 0.1]),
    }
    e.piel(p)
    nervios(p, cadena, semilla, cuantos=5, desde=0.2, alto=1.4, grosor=0.105, vuelta=0.7, pasos=5)

    for n, (centro, radios, giro, hojas, parte, de, nodo) in enumerate(BAJO_MATAS):
        c = E((centro[0] + rng.uniform(-0.06, 0.06), centro[1] + rng.uniform(-0.04, 0.04), centro[2] + rng.uniform(-0.06, 0.06)))
        radios = tuple(r * rng.uniform(0.96, 1.04) for r in radios)
        rama_curva(p, e.pos[ramas[de][nodo]], (c[0], c[1] - radios[1] * 0.3, c[2]), 0.1, 0.05, comba=0.15)
        mata(p, c, radios, principal, clara, sombra, semilla * 17 + n, hojas=hojas, tam=0.54, giro=s * giro, bajo=-0.25,
             fuera=(c[0] + s * 0.1, c[2] - 0.9), parte_clara=parte)
    return p


# ---------------------------------------------------------------- arces de jardín: 2,2 m
#
# Los dos arces ornamentales de la pintura: copa redondeada de seis matas pequeñas sobre un tronco corto y
# retorcido que se abre en tres ramas; la copa queda algo retrasada para que el tronco se vea por delante.
# El naranja lleva las matas de la izquierda rojas, como el de la pintura.

# (centro, semiejes, hojas, lado)
JARDIN_MATAS = [
    ((0.05, 1.62, 0.32), (0.62, 0.38, 0.6), 52, "centro"),
    ((0.52, 1.4, -0.02), (0.53, 0.34, 0.47), 38, "derecha"),
    ((-0.52, 1.37, 0.0), (0.53, 0.34, 0.47), 38, "izquierda"),
    ((0.68, 1.38, 0.62), (0.49, 0.33, 0.48), 33, "derecha"),
    ((-0.68, 1.36, 0.64), (0.49, 0.33, 0.48), 33, "izquierda"),
    ((0.0, 1.4, 0.98), (0.55, 0.34, 0.46), 33, "centro"),
]


def arce_jardin(nombre, color, semilla, bicolor=None):
    p = piece(nombre)
    rng = random.Random(semilla)
    cadena = [((0.0, 0.05, 0.0), 0.21), ((0.05, 0.3, 0.0), 0.16), ((-0.02, 0.6, 0.02), 0.15)]
    e = Esqueleto()
    tronco = e.cadena(None, [c[0] for c in cadena], [c[1] for c in cadena])
    raices(e, tronco[0], semilla, cuantas=4, radio_tronco=0.17, largo=0.42, grosor=0.08)
    e.cadena(tronco[-1], [(0.3, 0.98, 0.06), (0.5, 1.3, 0.12)], [0.095, 0.055])
    e.cadena(tronco[-1], [(-0.3, 1.0, 0.1), (-0.52, 1.3, 0.18)], [0.095, 0.055])
    e.cadena(tronco[-1], [(0.02, 1.08, 0.32), (0.05, 1.45, 0.55)], [0.095, 0.055])
    e.piel(p)
    nervios(p, cadena, semilla, cuantos=3, desde=0.1, alto=0.62, grosor=0.055, vuelta=1.4, pasos=4)
    for n, (centro, radios, hojas, lado) in enumerate(JARDIN_MATAS):
        principal, clara, sombra = PALETAS[bicolor if (bicolor and lado == "izquierda") else color]
        c = (centro[0] + rng.uniform(-0.04, 0.04), centro[1] + rng.uniform(-0.03, 0.03), centro[2] + rng.uniform(-0.04, 0.04))
        mata(p, c, radios, principal, clara, sombra, semilla * 17 + n, hojas=hojas, tam=0.38, fuera=(c[0], c[2] - 0.4),
             parte_aleta=0.2, nucleo=0.58, bajo=-0.2)
    return p


# ---------------------------------------------------------------- arces de relleno del bosque: 8–9 m
#
# Se ven de lejos y hay decenas: tronco de un solo tubo, tres ramas y cinco matas de pocas hojas grandes.


def arce_fondo(nombre, color, semilla):
    p = piece(nombre)
    principal, clara, sombra = PALETAS[color]
    rng = random.Random(semilla)
    b = [rng.uniform(-0.18, 0.18) for _ in range(6)]
    eje = [(0.0, -0.1, 0.0), (0.05, 0.6, 0.0), (0.12 + b[0], 1.7, b[1]), (b[2], 3.0, 0.1 + b[3]), (-0.1 + b[4], 4.1, b[5]),
           (0.05, 5.2, 0.0), (0.1, 6.3, 0.0), (0.1, 7.1, 0.0)]
    p.sweep(eje, [0.52, 0.42, 0.38, 0.34, 0.3, 0.24, 0.16, 0.08], CORTEZA, segments=7)
    giro = rng.uniform(0.0, 2 * math.pi)
    for k in range(4):
        a = giro + 2 * math.pi * (k + rng.uniform(-0.2, 0.2)) / 4
        largo = rng.uniform(0.6, 1.0)
        p.sweep([(0.3 * math.cos(a), 0.48, 0.3 * math.sin(a)), ((0.55 + 0.35 * largo) * math.cos(a), 0.1, (0.55 + 0.35 * largo) * math.sin(a)),
                 ((0.55 + largo) * math.cos(a + 0.2), -0.1, (0.55 + largo) * math.sin(a + 0.2))], [0.21, 0.16, 0.05], CORTEZA, segments=5)
    matas = []
    for k in range(3):
        a = giro + 2 * math.pi * (k + rng.uniform(-0.15, 0.15)) / 3
        matas.append(((2.0 * math.cos(a), rng.uniform(4.9, 5.5), 2.0 * math.sin(a)), (1.55, 0.9, 1.35), -math.degrees(a) + 90.0, eje[4]))
    a = giro + rng.uniform(0.0, 6.28)
    matas.append(((0.9 * math.cos(a), 6.5, 0.9 * math.sin(a)), (1.4, 0.88, 1.3), 0.0, eje[5]))
    matas.append(((0.1, 7.45, 0.0), (1.25, 0.82, 1.2), 0.0, None))
    for n, (c, radios, giro_mata, desde) in enumerate(matas):
        if desde is not None:
            rama_curva(p, desde, (c[0], c[1] - 0.3, c[2]), 0.16, 0.07, comba=0.2, segmentos=5, tramos=2)
        mata(p, c, radios, principal, clara, sombra, semilla * 17 + n, hojas=31, tam=1.0, giro=giro_mata, forma=HOJA_LEJOS,
             nucleo=0.74, parte_aleta=0.22)
    return p


# ---------------------------------------------------------------- matorrales
#
# Bolas de hoja menuda con relieve: una mata grande apoyada en el suelo y tres bultos encima.


def arbusto(nombre, colores, semilla):
    p = piece(nombre)
    principal, clara, sombra = colores
    rng = random.Random(semilla)
    mata(p, (0.0, 0.38, 0.0), (0.5, 0.4, 0.48), principal, clara, sombra, semilla * 17, hojas=176, tam=0.19, bajo=-0.8,
         forma=HOJITA, nucleo=0.88, subdiv=2, parte_aleta=0.0, relieve=0.18, parte_clara=0.3)
    giro = rng.uniform(0.0, 6.28)
    for k in range(3):
        a = giro + 2 * math.pi * k / 3 + rng.uniform(-0.3, 0.3)
        r = rng.uniform(0.22, 0.3)
        mata(p, (r * math.cos(a), rng.uniform(0.52, 0.6), r * math.sin(a)), (0.29, 0.24, 0.29), principal, clara, sombra,
             semilla * 17 + 1 + k, hojas=46, tam=0.18, bajo=-0.2, forma=HOJITA, nucleo=0.84, parte_aleta=0.0, relieve=0.15,
             parte_clara=0.42)
    return p


# ---------------------------------------------------------------- rocas
#
# Peñascos de caras planas (sin suavizar): cada bloque es la envolvente convexa de una caja de esquinas
# matadas; cada esquina de arriba se mete, sube o baja por su cuenta y alguna panza rompe los planos grandes.
# Encima, un cojín de musgo dorado que rebosa por los bordes, con fleco de hojitas y alguna hoja de arce caída.


def bloque(p, centro, tam, semilla, giro=0.0, bisel=(0.1, 0.4), cima=0.8, inclina=None, panza=0.07, azar=1.0, mat="Roca"):
    """Bloque de roca de `tam` = (ancho, alto, fondo) centrado en `centro`. `azar` = 0 lo deja regular."""
    rng = random.Random(semilla * 97 + 3)
    w, h, d = tam
    if inclina is None:
        inclina = (rng.uniform(-0.1, 0.1) * w * azar, rng.uniform(-0.1, 0.1) * d * azar)
    puntos = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            for sy in (-1, 1):
                if sy > 0:
                    k = cima * (1.0 + azar * rng.uniform(-0.18, 0.14))
                    alto = h / 2 * (1.0 + azar * rng.uniform(-0.16, 0.05))
                else:
                    k = 1.0 + azar * rng.uniform(-0.05, 0.1)
                    alto = h / 2
                bx, by, bz = w * rng.uniform(*bisel), h * rng.uniform(*bisel) * (0.3 if sy < 0 else 0.8), d * rng.uniform(*bisel)
                x, y, z = sx * w / 2 * k, sy * alto, sz * d / 2 * k
                for q in ((x - sx * bx, y, z), (x, y - sy * by, z), (x, y, z - sz * bz)):
                    puntos.append((q[0] + rng.uniform(-0.03, 0.03) * w * azar, q[1] + rng.uniform(-0.02, 0.02) * h * azar,
                                   q[2] + rng.uniform(-0.03, 0.03) * d * azar))
    if panza > 0:
        for eje, lado in (("x", -1), ("x", 1), ("z", -1), ("z", 1)):
            if rng.random() < 0.75:
                u, v = rng.uniform(-0.2, 0.2), rng.uniform(-0.25, 0.15)
                if eje == "x":
                    puntos.append((lado * w / 2 * (0.92 + panza), v * h, u * d))
                else:
                    puntos.append((u * w, v * h, lado * d / 2 * (0.92 + panza)))
    g = math.radians(giro)
    c, s = math.cos(g), math.sin(g)
    final = []
    for (x, y, z) in puntos:
        t = (y + h / 2) / h
        x, z = x + inclina[0] * t, z + inclina[1] * t
        final.append((centro[0] + x * c + z * s, centro[1] + y, centro[2] - x * s + z * c))
    p.hull(final, mat)
    return final


def musgo(p, centro, radios, semilla, fleco=12, caidas=(), subdiv=2):
    """Cojín de musgo sobre una roca: elipsoide abollado que rebosa por los bordes de la cima, con un fleco de
    hojitas que cuelga de su borde en dos filas, y hojas de arce caídas encima (`caidas` = sus materiales)."""
    rng = random.Random(semilla * 61 + 11)
    rx, ry, rz = radios
    cx, cy, cz = centro
    bola(p, centro, radios, "Musgo", semilla, 0.2, subdiv, 2.6)
    menudo = min(1.0, rx / 0.3)
    for i in range(fleco):
        a = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / max(fleco, 1)
        latitud = math.radians(rng.uniform(-28.0, -8.0) if i % 2 else rng.uniform(-55.0, -30.0))
        fuera = Vector((math.cos(a), 0.0, math.sin(a)))
        tam = rng.uniform(0.15, 0.22) * menudo
        en = Vector((cx + rx * 1.03 * math.cos(latitud) * fuera.x, cy + ry * math.sin(latitud) - tam * 0.3,
                     cz + rz * 1.03 * math.cos(latitud) * fuera.z))
        hoja(p, en, (fuera + ARRIBA * rng.uniform(0.1, 0.4)).normalized(), -ARRIBA + fuera * 0.12, tam, "HojaOliva", forma=HOJITA,
             luz=(fuera + ARRIBA * 0.6).normalized(), ancho=rng.uniform(1.0, 1.35))
    for mat in caidas:
        a = rng.uniform(0.0, 2 * math.pi)
        r = rng.uniform(0.15, 0.55)
        fuera = Vector((math.cos(a), 0.0, math.sin(a)))
        en = (cx + r * rx * fuera.x, cy + ry * math.sqrt(1.0 - r * r) * 1.22 + 0.03, cz + r * rz * fuera.z)
        hoja(p, en, (ARRIBA + fuera * rng.uniform(0.1, 0.4)).normalized(), (math.cos(a * 3.1), 0.0, math.sin(a * 3.1)),
             rng.uniform(0.26, 0.32), mat, forma=HOJA_LEJOS, luz=ARRIBA)


def roca(nombre, bloques, musgos):
    p = piece(nombre)
    for b in bloques:
        bloque(p, *b[:3], **(b[3] if len(b) > 3 else {}))
    for m in musgos:
        musgo(p, *m[:3], **(m[3] if len(m) > 3 else {}))
    return p


# ================================================================ piezas del catálogo (§4.5)

arce_alto("Arce_Alto_Rojo", "Rojo", 5, giro=140.0)
arce_alto("Arce_Alto_Naranja", "Naranja", 3, giro=0.0)
arce_alto("Arce_Alto_Dorado", "Dorado", 8, giro=250.0)

# El rojo se inclina hacia +x (como el del suroeste de la pintura) y el naranja hacia −x. Los «_Espejo» no están en
# el catálogo: son los mismos árboles inclinados hacia el otro lado (el rojo del sureste de la pintura se inclina a −x).
arce_bajo("Arce_Bajo_Rojo", "Rojo", 11)
arce_bajo("Arce_Bajo_Naranja", "Naranja", 14, espejo=True)
arce_bajo("Arce_Bajo_Rojo_Espejo", "Rojo", 12, espejo=True)
arce_bajo("Arce_Bajo_Naranja_Espejo", "Naranja", 15)

arce_jardin("Arce_Jardin_Naranja", "Naranja", 21, bicolor="Rojo")
arce_jardin("Arce_Jardin_Rojo", "Rojo", 23)

arce_fondo("Arce_Fondo_Rojo", "Rojo", 31)
arce_fondo("Arce_Fondo_Naranja", "Naranja", 32)
arce_fondo("Arce_Fondo_Dorado", "Dorado", 33)

arbusto("Arbusto_Dorado", ("HojaOliva", "HojaAmarilla", "FollajeVerdeSombra"), 41)
arbusto("Arbusto_Naranja", ("HojaNaranja", "HojaAmarilla", "FollajeNaranjaSombra"), 42)
arbusto("Arbusto_Rojo", ("HojaRoja", "HojaNaranja", "FollajeRojoSombra"), 43)

# Peñasco ancho: bloque principal, hombro a la izquierda y pie delante a la derecha. 2,1 × 1,5.
roca("Roca_Grande_A",
     [((0.1, 0.62, 0.05), (1.4, 1.35, 1.15), 51, {"giro": 8.0, "cima": 0.8}),
      ((-0.6, 0.4, -0.1), (0.9, 0.9, 0.9), 52, {"giro": -18.0, "cima": 0.82}),
      ((0.66, 0.2, -0.4), (0.55, 0.48, 0.55), 53, {"giro": 30.0})],
     [((0.1, 1.13, 0.03), (0.68, 0.28, 0.56), 54, {"fleco": 16, "caidas": ("HojaNaranja", "HojaRoja")}),
      ((-0.62, 0.73, -0.1), (0.45, 0.2, 0.45), 55, {"fleco": 10})])
# Peñasco de pie, más alto que ancho, algo vencido. 1,7 × 1,6.
roca("Roca_Grande_B",
     [((0.0, 0.7, 0.0), (1.2, 1.5, 1.0), 56, {"giro": -10.0, "cima": 0.76, "inclina": (0.12, 0.05)}),
      ((0.56, 0.36, 0.08), (0.75, 0.8, 0.75), 57, {"giro": 22.0, "cima": 0.8}),
      ((-0.46, 0.19, -0.36), (0.5, 0.45, 0.48), 58, {"giro": -35.0})],
     [((0.1, 1.25, 0.03), (0.54, 0.26, 0.46), 59, {"fleco": 14, "caidas": ("HojaRoja",)}),
      ((0.6, 0.65, 0.08), (0.36, 0.17, 0.36), 60, {"fleco": 9})])
roca("Roca_Media_A",
     [((0.0, 0.26, 0.0), (0.74, 0.6, 0.66), 61, {"giro": 12.0, "cima": 0.8}),
      ((0.27, 0.13, -0.2), (0.36, 0.32, 0.36), 62, {"giro": -25.0})],
     [((0.0, 0.47, 0.0), (0.35, 0.16, 0.3), 63, {"fleco": 11, "caidas": ("HojaNaranja",)})])
roca("Roca_Media_B",
     [((0.0, 0.2, 0.0), (0.72, 0.48, 0.62), 64, {"giro": -20.0, "cima": 0.78}),
      ((-0.26, 0.11, 0.2), (0.36, 0.3, 0.36), 65, {"giro": 15.0})],
     [((0.02, 0.35, 0.0), (0.32, 0.14, 0.28), 66, {"fleco": 10})])
roca("Roca_Pequena",
     [((0.0, 0.1, 0.0), (0.36, 0.26, 0.32), 67, {"giro": 20.0, "cima": 0.8})],
     [((0.0, 0.18, 0.0), (0.15, 0.08, 0.13), 68, {"fleco": 5, "subdiv": 1})])

# Cascada: dos peñas al fondo, pilas a los lados y, entre ellas, la repisa por cuyo labio cae el agua hacia −z.
# La repisa es regular (azar = 0): su cima, el lecho del agua, queda a y = 0,85 entre z = 0,25 (pie de las peñas) y
# el labio, en z = −0,27, de x = −0,29 a x = 0,29. La lámina de agua la pone Unity.
roca("Cascada_Rocas",
     [((-0.42, 0.72, 0.64), (1.0, 1.5, 0.78), 71, {"giro": 6.0, "cima": 0.84}),
      ((0.5, 0.6, 0.66), (0.95, 1.26, 0.74), 82, {"giro": -8.0, "cima": 0.86}),
      ((-0.7, 0.44, -0.02), (0.66, 0.98, 0.8), 72, {"giro": -6.0}),
      ((-0.8, 0.22, -0.5), (0.46, 0.52, 0.48), 73, {"giro": 25.0}),
      ((-0.55, 1.08, 0.22), (0.44, 0.36, 0.44), 74, {"giro": 40.0}),
      ((0.7, 0.48, -0.08), (0.66, 1.06, 0.82), 75, {"giro": 5.0, "cima": 0.88}),
      ((0.8, 0.19, -0.52), (0.44, 0.44, 0.44), 76, {"giro": -30.0}),
      ((0.0, 0.4, 0.02), (0.74, 0.9, 0.6), 77, {"cima": 0.96, "bisel": (0.05, 0.1), "panza": 0.0, "azar": 0.0})],
     [((-0.38, 1.36, 0.64), (0.4, 0.2, 0.32), 78, {"fleco": 8, "caidas": ("HojaNaranja",)}),
      ((0.5, 1.2, 0.66), (0.38, 0.17, 0.3), 83, {"fleco": 7}),
      ((-0.55, 1.24, 0.22), (0.22, 0.1, 0.22), 79, {"fleco": 6}),
      ((0.7, 0.96, -0.08), (0.3, 0.15, 0.36), 80, {"fleco": 8, "caidas": ("HojaRoja",)})])

finish()
