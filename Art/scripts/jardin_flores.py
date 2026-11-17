"""Kit «flores» del Jardín del Último Atardecer (El bosque de los olvidados) → Jardin_Flores.fbx.

Catálogo y medidas: §4.6 de Art/JardinUltimo/PLANO-JARDIN.md. Referencia: la pintura
Art/Regions/conceptos-v1/02-jardin-ultimo-atardecer.png (recortes en Art/JardinUltimo/referencia/).

    ~/blender/blender --background --factory-startup --python Art/scripts/jardin_flores.py -- \
        Art/JardinUltimo/flores_v1.blend Art/JardinUltimo/fbx/Jardin_Flores.fbx \
        Art/JardinUltimo/vistas/flores_<algo>.png [Prefijo1,Prefijo2 [sur|iso|bajo|este|cenital|norte]]

Solo para revisar (no cambian las piezas del kit):
- JARDIN_FANTASMAS=1 añade piezas «_Fantasma» (arco de entrada, mirador, fuente, esquina del invernadero y
  maceta, a grandes rasgos) para ver en las vistas cómo encajan las piezas acopladas: «Arco_Entrada=» monta
  las hojas sobre su fantasma. No van en la exportación definitiva: con esa variable, el .blend y el FBX
  se mandan a una carpeta temporal.
- JARDIN_PX_POR_METRO=114 repite la vista a la escala del juego (228 = al doble).

Cómo está hecho:
- Flores y hojas son láminas de una cara (sus materiales se dibujan por las dos) con normales «de bola»
  (`normal_center`): cada macizo se ilumina como un volumen.
- Las espigas de lupino y los racimos de glicina son pisos de florecillas apilados (`faldas`): cada piso es
  una falda en estrella que cae sobre el de debajo, con un color por pétalo.
- Las piezas que se acoplan a otras usan las medidas del catálogo, en las constantes de cada apartado. La
  taza de la fuente sigue al kit de monumentos (borde a 1,35 y radio 1,20, o los de MONUMENTOS_TAZA_Y y
  MONUMENTOS_TAZA_R), no al catálogo.
- En los arcos y el mirador, lo que mece el viento de las plantas (materiales de flor y tallo a menos de
  1 m del origen y por debajo de 1,3 m) se deja fuera de esa zona: no se mueve media pieza.
- Todo sale de semillas fijas (`Azar`): el kit es idéntico en cada ejecución.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_base import *  # noqa: E402,F401

FANTASMAS = os.environ.get("JARDIN_FANTASMAS", "") == "1"

# Claves nuevas (ver el informe del kit). En Unity: dos caras y viento de planta, como las flores.
# - HojaLima: verde amarillento de las hojas del arco de la cierva, la glicina y las plantas de maceta.
# - FlorRosaClara: rosa pálido de las puntas de los lupinos, las luces de la glicina y el corazón de los lotos.
MATERIALS.update({
    "HojaLima": (0.70, 0.68, 0.22),
    "FlorRosaClara": (1.0, 0.72, 0.70),
})

ARRIBA = Vector((0.0, 1.0, 0.0))
ABAJO = Vector((0.0, -1.0, 0.0))


# ---------------------------------------------------------------- utilidades


class Azar:
    """Números al azar con semilla fija. Solo usa `random()`, que no cambia entre versiones de Python."""

    def __init__(self, semilla):
        self._r = random.Random(semilla)

    def u(self, a=0.0, b=1.0):
        return a + (b - a) * self._r.random()

    def prob(self, p):
        return self._r.random() < p

    def elegir(self, opciones):
        return opciones[min(int(self._r.random() * len(opciones)), len(opciones) - 1)]

    def peso(self, pares):
        """Elige un material entre [(material, peso), ...]."""
        x = self._r.random() * sum(w for _, w in pares)
        for m, w in pares:
            x -= w
            if x <= 0.0:
                return m
        return pares[-1][0]


def marco(normal, punta=(0.0, 1.0, 0.0)):
    """Base de una lámina: (normal, punta, lado), con lado = normal × punta como en `kit_base.leaf`."""
    n = Vector(normal).normalized()
    t = Vector(punta)
    t = t - n * t.dot(n)
    t = t.normalized() if t.length > 1e-6 else n.orthogonal().normalized()
    return n, t, n.cross(t)


def girar(v, eje, grados):
    """Gira el vector `v` alrededor de `eje` (fórmula de Rodrigues)."""
    v, k = Vector(v), Vector(eje).normalized()
    a = math.radians(grados)
    return v * math.cos(a) + k.cross(v) * math.sin(a) + k * (k.dot(v) * (1.0 - math.cos(a)))


def curva(puntos, pasos=4):
    """Curva suave (Catmull-Rom) que pasa por los puntos de control."""
    pts = [Vector(q) for q in puntos]
    salida = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for k in range(pasos):
            t = k / pasos
            salida.append(0.5 * ((2.0 * p1) + (p2 - p0) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t * t
                                 + (3.0 * p1 - p0 - 3.0 * p2 + p3) * t ** 3))
    salida.append(pts[-1])
    return salida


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


# ---------------------------------------------------------------- flores, hojas y tallos

# Contornos de hoja convexos (u a lo ancho, v a lo largo), además de MAPLE y TREFOIL de kit_base.
LANZA = [(0.0, 0.0), (0.17, 0.3), (0.19, 0.58), (0.0, 1.0), (-0.19, 0.58), (-0.17, 0.3)]
OVAL = [(0.0, 0.0), (0.2, 0.2), (0.27, 0.5), (0.0, 1.0), (-0.27, 0.5), (-0.2, 0.2)]


def flor(p, centro, normal, radio, mat, mat_centro="FlorAmarilla", petalos=6, giro=0.0, ancho=1.0, copa=0.12,
         nc=None, nup=0.25, rng=None, redonda=False):
    """Margarita grande de la pintura: `petalos` pétalos de punta redondeada y un botón en el centro.
    `normal` es hacia dónde mira; `copa` levanta las puntas (positivo) o las deja caer (negativo).
    Sin `nc`, cada flor se ilumina como una cúpula suave. Triángulos: 4 por pétalo (5 si `redonda`) + 6."""
    n, t, s = marco(normal)
    c = Vector(centro)
    if nc is None:
        nc = tuple(c - n * (radio * 1.3))
    medio = math.pi / petalos
    borde = []
    for i in range(petalos):
        a = giro + 2.0 * medio * i
        largo = radio * (rng.u(0.86, 1.06) if rng else 1.0)
        k = medio * ancho
        puntos = [(0.30, -medio), (0.72, -0.80 * k)]
        puntos += [(0.97, -0.34 * k), (0.97, 0.34 * k)] if redonda else [(1.0, 0.0)]
        puntos.append((0.72, 0.80 * k))
        for (r, da) in puntos:
            rr = r * (radio if r < 0.5 else largo)
            d = s * math.cos(a + da) + t * math.sin(a + da)
            borde.append(tuple(c + d * rr + n * (copa * radio * r * r)))
    m = len(borde)
    p.mesh([tuple(c - n * (0.02 * radio))] + borde, [[0, 1 + j, 1 + (j + 1) % m] for j in range(m)], mat,
           normal_center=nc, normal_up=nup, recalc=False)
    # Botón: pirámide baja de seis lados.
    aro = []
    for j in range(6):
        a = giro + j * math.pi / 3.0
        aro.append(tuple(c + (s * math.cos(a) + t * math.sin(a)) * (0.21 * radio) + n * (0.03 * radio)))
    p.mesh(aro + [tuple(c + n * (0.11 * radio))], [[6, j, (j + 1) % 6] for j in range(6)], mat_centro,
           normal_center=nc, normal_up=nup, recalc=False)


def hoja(p, centro, normal, punta, tam, mat, contorno=LANZA, nc=None, nup=0.0):
    """Hoja plana: los contornos convexos van en un solo polígono (n − 2 triángulos); MAPLE y TREFOIL, con
    `kit_base.leaf` (un triángulo por punto del contorno)."""
    if contorno is MAPLE or contorno is TREFOIL:
        leaf(p, centro, normal, punta, tam, mat, outline=contorno, normal_center=nc, normal_up=nup)
        return
    n, t, s = marco(normal, punta)
    c = Vector(centro)
    p.mesh([tuple(c + s * (u * tam) + t * ((v - 0.45) * tam)) for (u, v) in contorno], [list(range(len(contorno)))], mat,
           normal_center=nc, normal_up=nup, recalc=False)


def brizna(p, base, direccion, largo, ancho, caida, mat, nc=None, nup=0.0, tramos=2, ondas=0.0):
    """Hoja larga que sale de `base` hacia `direccion` y se arquea hacia abajo (`caida` = cuánto baja la punta,
    en fracción del largo). `ondas` estrecha un tramo sí y otro no (frondas de helecho).
    Triángulos: 2 · tramos − 1."""
    b = Vector(base)
    d = Vector(direccion).normalized()
    lado = d.cross(ARRIBA)
    lado = lado.normalized() if lado.length > 1e-4 else Vector((1.0, 0.0, 0.0))
    verts, caras = [], []
    for k in range(tramos):
        s = k / tramos
        centro = b + d * (largo * s) - ARRIBA * (caida * largo * s * s)
        # Estrecha en el pie, ancha hacia la mitad y afilada hacia la punta.
        w = ancho * 0.5 * (0.5 + 0.5 * min(1.0, s / 0.4)) * (1.0 if s < 0.55 else 1.0 - 0.5 * (s - 0.55) / 0.45)
        if ondas and k % 2 == 0 and k:
            w *= 1.0 - ondas
        verts += [tuple(centro - lado * w), tuple(centro + lado * w)]
    verts.append(tuple(b + d * largo - ARRIBA * (caida * largo)))
    for k in range(tramos - 1):
        caras.append([2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2])
    caras.append([2 * (tramos - 1), 2 * (tramos - 1) + 1, 2 * tramos])
    p.mesh(verts, caras, mat, normal_center=nc, normal_up=nup, recalc=False)


def tallo(p, a, b, r0, r1, mat="Tallo", lados=3):
    """Tallo recto: prisma abierto de `lados` caras (el material de tallo se dibuja por las dos)."""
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


def sarmiento(p, puntos, r0, r1, mat="CortezaOtono", pasos=3, lados=5):
    """Tallo leñoso que trepa: tubo suave por los puntos de control, de radio r0 (pie) a r1 (punta)."""
    pts = curva(puntos, pasos)
    n = len(pts)
    p.sweep([tuple(q) for q in pts], [r0 + (r1 - r0) * i / (n - 1) for i in range(n)], mat, segments=lados)
    return pts


def perfil_lupino(t):
    """Radio relativo de una espiga de lupino (t = 0 abajo, 1 en la punta): ancha abajo y afilada arriba."""
    return (0.8 + 0.2 * min(1.0, t / 0.16)) * (1.0 - 0.62 * t ** 1.4)


def perfil_racimo(t):
    """Radio relativo de un racimo que cuelga (t = 0 en la punta de abajo, 1 arriba, donde nace)."""
    return (0.26 + 0.74 * min(1.0, t / 0.7) ** 0.8) * (1.0 - 0.28 * max(0.0, (t - 0.8) / 0.2))


def faldas(p, abajo, arriba, radio, color, rng, perfil=perfil_lupino, puntas=5, paso=0.062, caida=0.85, valle=0.76,
           nc=None, nup=0.2, bulto=0.12, remate=True):
    """Espiga de lupino o racimo de glicina: pisos de florecillas apilados de `abajo` a `arriba`. Cada piso es
    una falda en estrella de `puntas` pétalos que caen hacia fuera y tapan el arranque del piso de debajo;
    los pisos van girados medio paso. `color(t, rng)` da el material de cada pétalo (t = 0 abajo, 1 arriba).
    Triángulos: 2 · puntas por piso (+ `puntas` del remate)."""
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
        # Capullo de la punta (arriba en los lupinos) o tapa del arranque (arriba en los racimos).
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


def mata(p, centro, radio, rng, hojas, tam, mats, nucleo=None, aplastado=0.75, bajo=-0.45, contorno=MAPLE, nup=0.3,
         atras=1.0, excluir=None, semilla=0, nucleo_sub=1, nucleo_k=0.8, levante=(8.0, 34.0), giro_max=85.0):
    """Mata de hojas sueltas, como `kit_base.leaf_clump` pero con varios materiales, hojas que se pueden
    descartar (`excluir(punto)`, para no meterlas en la piedra) y menos hojas por detrás (`atras` = parte
    de las hojas del lado norte que se conservan). `mats` = [(material, peso)] o función (normal, rng)."""
    c = Vector(centro)
    if nucleo:
        p.blob(tuple(c), radio * nucleo_k, nucleo, scale=(1.0, aplastado, 1.0), seed=semilla, jitter=0.2,
               subdivisions=nucleo_sub, freq=2.0)
    giro0 = rng.u(0.0, 2.0 * math.pi)
    for i in range(hojas):
        t = (i + 0.5) / hojas
        y = 1.0 - t * (1.0 - bajo)
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = i * 2.39996 + giro0
        n = Vector((r * math.cos(a), y, r * math.sin(a)))
        k = rng.u(0.86, 1.1)
        giro, lev, escala, suerte = rng.u(-giro_max, giro_max), rng.u(*levante), rng.u(0.8, 1.25), rng.u()
        mat = mats(n, rng) if callable(mats) else rng.peso(mats)
        if n.z > 0.25 and suerte > atras:
            continue
        en = c + Vector((n.x * radio, n.y * radio * aplastado, n.z * radio)) * k
        if excluir and excluir(en):
            continue
        punta = ABAJO - n * ABAJO.dot(n)
        punta = punta.normalized() if punta.length > 0.15 else Vector((math.cos(a), 0.0, math.sin(a)))
        punta = girar(punta, n, giro)
        lev = math.radians(lev)
        cara = (n * math.cos(lev) - punta * math.sin(lev)).normalized()
        hoja(p, en, cara, punta, tam * escala, mat, contorno, nc=tuple(c), nup=nup)


# ---------------------------------------------------------------- macizos del suelo


def color_espiga(sombra, cuerpo, luz, punta, calido="FlorCoral"):
    """Reparto de colores de una espiga: oscura abajo, cada vez más clara hacia la punta y con motas
    (algunas cálidas, como las espigas rosa salmón de la pintura)."""

    def color(t, rng):
        if t > 0.82:
            return rng.peso([(cuerpo, 0.25), (luz, 0.45), (punta, 0.3)])
        if t > 0.55:
            return rng.peso([(cuerpo, 0.48), (luz, 0.37), (calido, 0.15)])
        if t > 0.25:
            return rng.peso([(sombra, 0.1), (cuerpo, 0.62), (luz, 0.13), (calido, 0.15)])
        return rng.peso([(sombra, 0.5), (cuerpo, 0.42), (calido, 0.08)])

    return color


VERDES = [("HojaVerde", 5), ("Tallo", 3), ("HojaLima", 1)]


def mata_verde(p, radio, alto, rng, semilla, hojas=20, tam=0.2):
    """Mata baja de hojas verdes de la que salen las flores: interior oscuro y hojas apuntadas."""
    mata(p, (0.0, alto * 0.4, 0.0), radio, rng, hojas, tam, VERDES, nucleo="FollajeVerdeSombra", aplastado=alto / radio * 0.6,
         bajo=-0.05, contorno=OVAL, semilla=semilla, levante=(15.0, 45.0), giro_max=40.0)


def lupinos(nombre, semilla, espigas, sombra, cuerpo, luz, punta):
    """Mata de lupinos: espigas altas y apretadas sobre una mata de hojas verdes. `espigas` = [(x, z, alto)]."""
    p = piece(nombre)
    rng = Azar(semilla)
    mata_verde(p, 0.44, 0.32, rng, semilla, hojas=24, tam=0.185)
    color = color_espiga(sombra, cuerpo, luz, punta)
    for (x, z, alto) in espigas:
        r = math.hypot(x, z)
        fuera = Vector((x, 0.0, z)) / r if r > 1e-3 else Vector((0.0, 0.0, 0.0))
        pie = Vector((x * 0.8, 0.0, z * 0.8))
        inclinacion = 0.2 * r / 0.45 + rng.u(-0.03, 0.03)
        eje = (ARRIBA + fuera * inclinacion + Vector((rng.u(-0.04, 0.04), 0.0, rng.u(-0.04, 0.04)))).normalized()
        arranque = pie + eje * (alto * rng.u(0.38, 0.44))
        cima = pie + eje * alto
        tallo(p, pie, arranque + eje * 0.05, 0.02, 0.017)
        tallo(p, arranque, cima - eje * 0.06, 0.03, 0.012, mat=cuerpo)
        faldas(p, arranque, cima, 0.1 + 0.02 * alto, color, rng, valle=0.84, caida=1.05)
        # Una hoja a media altura del tallo.
        a = rng.u(0.0, 2.0 * math.pi)
        d = Vector((math.cos(a), rng.u(0.5, 0.9), math.sin(a)))
        brizna(p, pie + eje * (alto * rng.u(0.2, 0.3)), d, rng.u(0.2, 0.26), 0.1, 0.4, rng.peso([("Tallo", 2), ("HojaLima", 1)]),
               nc=(0.0, -0.3, 0.0), nup=0.35)
    return p


lupinos("Lupinos_Rosa", 11,
        [(0.02, 0.12, 1.0), (-0.27, 0.2, 0.86), (0.3, 0.17, 0.9), (-0.42, -0.08, 0.7), (0.43, -0.13, 0.75), (-0.13, -0.27, 0.66),
         (0.17, -0.31, 0.62)],
        "FlorMagenta", "FlorRosa", "FlorRosaClara", "FlorCrema")
lupinos("Lupinos_Magenta", 23,
        [(-0.04, 0.15, 0.97), (0.26, 0.24, 0.82), (-0.33, 0.1, 0.84), (0.4, -0.06, 0.7), (-0.2, -0.26, 0.68), (0.14, -0.3, 0.6)],
        "FlorMagenta", "FlorMagenta", "FlorRosa", "FlorRosaClara")


def corro(nombre, semilla, mat, mat_centro, flores=8, radio=0.36, alto=0.34, petalos=6, mat2=None):
    """Corro de margaritas grandes sobre hojas verdes: un ramo en cúpula que mira un poco al frente (−z)."""
    p = piece(nombre)
    rng = Azar(semilla)
    mata_verde(p, radio * 0.95, 0.17, rng, semilla, hojas=18, tam=0.17)
    for i in range(flores):
        k = (i + 0.35) / flores
        a = i * 2.39996 + semilla
        r = radio * math.sqrt(k)
        x, z = r * math.cos(a), r * math.sin(a)
        tam = rng.u(0.105, 0.135) * (1.08 if i < 2 else 1.0)
        y = alto - tam * 0.35 - 0.1 * k - rng.u(0.0, 0.03)
        fuera = Vector((x, 0.0, z)) / max(r, 1e-3)
        normal = ARRIBA + fuera * (0.25 + 0.95 * k) + Vector((0.0, 0.0, -0.35))
        centro = Vector((x, y, z))
        tallo(p, (x * 0.45, 0.02, z * 0.45), centro - normal.normalized() * 0.01, 0.016, 0.014)
        flor(p, centro, normal, tam, mat2 if (mat2 and i % 3 == 2) else mat, mat_centro, petalos=petalos,
             giro=rng.u(0.0, 6.28), copa=rng.u(0.05, 0.22), rng=rng, nup=0.3, redonda=True)
    return p


corro("Flores_Crema", 31, "FlorCrema", "FlorAmarilla")
corro("Flores_Naranja", 32, "FlorNaranja", "FlorAmarilla", mat2="FlorAmarilla")
corro("Flores_Coral", 33, "FlorCoral", "FlorAmarilla", mat2="FlorRosa")
corro("Flores_Amarillas", 34, "FlorAmarilla", "FlorNaranja", petalos=5)


def mata_hojas_doradas():
    """Mata baja de hojas doradas, como las que rodean la fuente y los macizos."""
    p = piece("Mata_Hojas_Doradas")
    rng = Azar(41)
    mata(p, (0.0, 0.17, 0.0), 0.33, rng, 21, 0.25, [("HojaAmarilla", 6), ("FlorAmarilla", 3), ("HojaNaranja", 1)],
         nucleo="FollajeDoradoSombra", aplastado=0.62, bajo=-0.1, semilla=41)


def hierba_mata():
    """Mata de hierba: briznas anchas que se abren desde el pie."""
    p = piece("Hierba_Mata")
    rng = Azar(43)
    for i in range(26):
        a = i * 2.39996 + rng.u(-0.3, 0.3)
        k = (i + 0.5) / 26
        e = math.radians(84.0 - 46.0 * k + rng.u(-6.0, 6.0))
        r0 = 0.07 * math.sqrt(k)
        d = Vector((math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)))
        brizna(p, (math.cos(a) * r0, 0.0, math.sin(a) * r0), d, rng.u(0.3, 0.46) * (1.0 - 0.3 * k), rng.u(0.04, 0.055),
               rng.u(0.15, 0.4) * (0.5 + k), rng.peso([("Tallo", 4), ("HojaVerde", 3), ("HojaLima", 2), ("FlorAmarilla", 1)]),
               nc=(0.0, -0.25, 0.0), nup=0.4, tramos=3)


mata_hojas_doradas()
hierba_mata()


def hojas_suelo(nombre, semilla, mats):
    """Hojas de arce caídas, casi planas (entre 1 y 3 cm del suelo y algo inclinadas para no parpadear)."""
    p = piece(nombre)
    rng = Azar(semilla)
    for i in range(12):
        a = i * 2.39996 + rng.u(-0.4, 0.4)
        r = 0.66 * math.sqrt((i + 0.6) / 12.0)
        tam = rng.u(0.17, 0.26)
        # Inclinación pequeña: ningún vértice sale de la franja de 1 a 3 cm.
        tope = math.degrees(math.asin(min(1.0, 0.008 / (0.62 * tam))))
        b = rng.u(0.0, 2.0 * math.pi)
        normal = girar(ARRIBA, (math.cos(b), 0.0, math.sin(b)), rng.u(0.5, 1.0) * tope)
        g = rng.u(0.0, 2.0 * math.pi)
        leaf(p, (r * math.cos(a), 0.02, r * math.sin(a)), normal, (math.cos(g), 0.0, math.sin(g)), tam, rng.peso(mats))


hojas_suelo("Hojas_Suelo_A", 51, [("HojaNaranja", 6), ("HojaAmarilla", 4), ("HojaRoja", 2)])
hojas_suelo("Hojas_Suelo_B", 52, [("HojaAmarilla", 6), ("HojaNaranja", 4), ("HojaRoja", 2)])


def nenufares():
    """Hojas de nenúfar y lotos rosas. El origen va en la lámina de agua."""
    p = piece("Nenufares")
    rng = Azar(61)

    def hoja_agua(x, z, r, giro):
        pts = [(x, 0.014, z)]
        for k in range(12):
            a = giro + math.radians(22.0 + 316.0 * k / 11.0)
            rr = r * rng.u(0.93, 1.05)
            pts.append((x + rr * math.cos(a), 0.012 + 0.006 * rng.u(), z + rr * 0.92 * math.sin(a)))
        p.mesh(pts, [[0, k + 1, k + 2] for k in range(11)], "Nenufar", normal_center=(x, -1.0, z), recalc=False)

    def loto(x, z, r, giro):
        c = Vector((x, 0.02, z))
        # Tres coronas de pétalos: (pétalos, largo relativo, elevación en grados, ancho relativo, material).
        coronas = ((8, 1.0, 14.0, 0.5, "Loto"), (6, 0.74, 38.0, 0.5, "Loto"), (5, 0.46, 62.0, 0.5, "FlorRosaClara"))
        for (n, radio, elev, ancho, mat) in coronas:
            for i in range(n):
                a = giro + 2.0 * math.pi * (i + 0.5 * (n % 2)) / n + rng.u(-0.08, 0.08)
                d = Vector((math.cos(a), 0.0, math.sin(a)))
                lado = Vector((-math.sin(a), 0.0, math.cos(a)))
                e = math.radians(elev + rng.u(-5.0, 5.0))
                largo = r * radio * rng.u(0.92, 1.06)
                eje = d * math.cos(e) + ARRIBA * math.sin(e)
                base = c + d * (0.12 * r * radio)
                medio = base + eje * (largo * 0.5) + ARRIBA * (0.06 * largo)
                w = largo * ancho * 0.5
                p.mesh([tuple(base), tuple(medio - lado * w), tuple(base + eje * largo), tuple(medio + lado * w)], [[0, 1, 2, 3]], mat,
                       normal_center=(x, -0.15, z), normal_up=0.3, recalc=False)
        aro = [(x + 0.16 * r * math.cos(k * math.pi / 3.0), 0.02 + 0.2 * r, z + 0.16 * r * math.sin(k * math.pi / 3.0)) for k in range(6)]
        p.mesh(aro + [(x, 0.02 + 0.3 * r, z)], [[6, k, (k + 1) % 6] for k in range(6)], "FlorAmarilla",
               normal_center=(x, -0.15, z), normal_up=0.3, recalc=False)

    hoja_agua(-0.22, 0.14, 0.23, 0.4)
    hoja_agua(0.2, 0.2, 0.2, 2.3)
    hoja_agua(0.27, -0.16, 0.22, 4.4)
    hoja_agua(-0.12, -0.3, 0.17, 5.6)
    hoja_agua(-0.36, -0.14, 0.12, 1.5)
    loto(-0.02, -0.02, 0.17, 0.3)
    loto(0.3, 0.3, 0.12, 1.1)


nenufares()


def planta_maceta():
    """Planta verde amarillenta de las macetas del invernadero: frondas anchas que suben y se abren. Origen en
    la tierra de la maceta (Unity la pone a 0,40 sobre el pie de `Maceta`)."""
    p = piece("Planta_Maceta")
    rng = Azar(71)
    nc = (0.0, -0.05, 0.0)
    claras = [("HojaLima", 5), ("Tallo", 2), ("HojaAmarilla", 1)]
    oscuras = [("HojaVerde", 2), ("Tallo", 2), ("HojaLima", 1)]
    # Frondas de fuera (más abiertas y oscuras) y de dentro (erguidas y claras).
    for i in range(22):
        k = (i + 0.5) / 22
        a = i * 2.39996 + rng.u(-0.25, 0.25)
        e = math.radians(88.0 - 50.0 * k + rng.u(-4.0, 4.0))
        d = Vector((math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)))
        largo = rng.u(0.42, 0.5) * (1.0 - 0.1 * k)
        r0 = 0.02 + 0.07 * k
        brizna(p, (math.cos(a) * r0, 0.0, math.sin(a) * r0), d, largo, rng.u(0.17, 0.21), rng.u(0.15, 0.4) * (0.3 + 1.2 * k),
               rng.peso(claras if k < 0.6 else oscuras), nc=nc, nup=0.4, tramos=5, ondas=0.42)


planta_maceta()


# ---------------------------------------------------------------- arco de entrada
#
# Medidas de `Arco_Entrada` (§4.1): hueco de 2,2 de ancho; columnas de 0,5 × 0,6 hasta el arranque a 1,65;
# arco de medio punto de radio interior 1,1 y exterior 1,5 con centro a 1,65; 0,6 de fondo. Origen en el
# suelo, en el centro del hueco. A los lados, los pilares con farol (0,8 × 0,8 × 1,5 y farol de 0,72) a
# x = ±2,1 de este origen.

ARCO_LUZ = 1.1        # medio ancho del hueco
ARCO_COLUMNA = 0.5    # ancho de cada columna
ARCO_ARRANQUE = 1.65  # altura del centro del arco
ARCO_INTERIOR = 1.1
ARCO_EXTERIOR = 1.5
ARCO_FONDO = 0.3      # medio fondo
PILAR_X = 2.1         # centro de los pilares con farol
PILAR_MEDIO = 0.4


def en_arco(v, margen=0.05):
    """¿Está el punto dentro de la piedra del arco de entrada o de sus pilares con farol?"""
    x, y, z = v
    if abs(z) < PILAR_MEDIO + margen and abs(abs(x) - PILAR_X) < PILAR_MEDIO + margen and y < 2.25:
        return True
    if abs(z) > ARCO_FONDO + margen:
        return False
    if ARCO_LUZ - margen < abs(x) < ARCO_LUZ + ARCO_COLUMNA + margen and y < ARCO_ARRANQUE:
        return True
    d = math.hypot(x, y - ARCO_ARRANQUE)
    return y >= ARCO_ARRANQUE and ARCO_INTERIOR - margen < d < ARCO_EXTERIOR + margen


def en_hueco(v, margen=0.0):
    """¿Está el punto en el paso del arco (lo que tiene que quedar libre)?"""
    x, y, z = v
    if abs(x) >= ARCO_LUZ - margen or abs(z) > 1.2:
        return False
    return y < ARCO_ARRANQUE + math.sqrt(max(0.0, (ARCO_INTERIOR - margen) ** 2 - x * x))


def arco_entrada_hojas():
    """Hojas de otoño y flores grandes sobre el arco de entrada, como en la pintura: a la izquierda, hojas de
    arce (granates en el hombro, rojas, naranjas y amarillas hacia la clave); a la derecha, flores grandes
    rosas y crema; por las columnas trepan dos sarmientos con hojas doradas y una flor rosa al pie."""
    p = piece("Arco_Entrada_Hojas")
    rng = Azar(81)

    def tapa_farol(v):
        """¿Taparía el cristal del farol visto con la cámara del juego (35° desde el sur)?"""
        x, y, z = v
        return abs(x) > PILAR_X - 0.26 and 0.819 * y + 0.574 * z < 1.8

    def fuera(v):
        return en_arco(v) or en_hueco(v, -0.08) or tapa_farol(v)

    # ---- matas de hojas (centro, radio, hojas, tamaño, materiales, interior)
    granates = [("HojaRoja", 9), ("FlorMagenta", 1)]
    coral = [("HojaRoja", 7), ("HojaNaranja", 3)]
    naranjas = [("HojaNaranja", 6), ("HojaAmarilla", 2), ("HojaRoja", 2)]
    doradas = [("HojaNaranja", 6), ("HojaAmarilla", 4)]
    fondo = [("HojaRoja", 4), ("HojaNaranja", 3), ("HojaAmarilla", 3)]
    matas = [
        ((-1.66, 2.5, -0.2), 0.44, 38, 0.38, granates, "FollajeRojoSombra"),
        ((-1.3, 2.34, -0.32), 0.36, 26, 0.36, coral, "FollajeRojoSombra"),
        ((-1.25, 2.96, -0.04), 0.44, 36, 0.38, naranjas, "FollajeNaranjaSombra"),
        ((-0.7, 3.3, 0.0), 0.44, 36, 0.38, doradas, "FollajeNaranjaSombra"),
        ((-0.1, 3.44, 0.04), 0.42, 34, 0.38, doradas, "FollajeNaranjaSombra"),
        ((-0.95, 3.12, 0.34), 0.42, 20, 0.38, granates, "FollajeRojoSombra"),
        ((-0.3, 3.3, 0.36), 0.36, 14, 0.36, coral, "FollajeRojoSombra"),
        # Lado derecho: follaje menudo que sirve de fondo a las flores.
        ((0.5, 3.36, 0.06), 0.33, 22, 0.27, doradas, "FollajeNaranjaSombra"),
        ((1.05, 3.1, 0.02), 0.33, 22, 0.27, fondo, "FollajeRojoSombra"),
        ((1.5, 2.62, -0.1), 0.35, 22, 0.27, fondo, "FollajeRojoSombra"),
        ((1.72, 2.14, -0.2), 0.32, 20, 0.27, fondo, "FollajeRojoSombra"),
    ]
    for k, (c, r, n, tam, mats, nucleo) in enumerate(matas):
        mata(p, c, r, rng, n, tam, mats, nucleo=nucleo, aplastado=0.8, bajo=-0.55, atras=0.5, excluir=fuera, semilla=81 + k,
             nucleo_sub=2, nucleo_k=0.72)

    # ---- flores grandes (x, y, z, radio, material)
    flores = [
        (-0.09, 3.06, -0.46, 0.235, "FlorRosa"),
        (0.38, 3.32, -0.3, 0.2, "FlorCrema"), (0.74, 3.34, -0.22, 0.21, "FlorCrema"), (0.52, 3.04, -0.44, 0.15, "FlorCrema"),
        (0.98, 3.04, -0.38, 0.2, "FlorCrema"), (1.2, 2.88, -0.38, 0.17, "FlorCoral"),
        (1.34, 2.62, -0.44, 0.23, "FlorRosa"), (1.38, 2.22, -0.48, 0.2, "FlorCoral"), (1.68, 2.38, -0.4, 0.22, "FlorCrema"),
        (1.62, 1.98, -0.52, 0.19, "FlorRosa"), (1.8, 2.1, -0.4, 0.17, "FlorCrema"), (1.74, 1.7, -0.52, 0.2, "FlorCrema"),
        (1.52, 2.86, -0.2, 0.17, "FlorCrema"), (0.2, 3.5, -0.1, 0.17, "FlorCoral"),
        (1.08, 3.3, -0.12, 0.16, "FlorRosa"), (1.56, 2.5, -0.46, 0.15, "FlorCrema"), (1.2, 2.44, -0.5, 0.14, "FlorCrema"),
        (1.5, 1.8, -0.54, 0.14, "FlorCoral"), (0.72, 3.06, -0.46, 0.13, "FlorRosa"),
        # Detrás, para que el arco no quede pelado por el norte.
        (0.75, 3.2, 0.42, 0.19, "FlorCrema"), (1.4, 2.6, 0.42, 0.19, "FlorRosa"), (-0.2, 3.2, 0.5, 0.19, "FlorCrema"),
    ]
    for (x, y, z, r, mat) in flores:
        normal = Vector((0.12 * x, 0.5, -1.0 if z < 0.0 else 1.0)) + Vector((rng.u(-0.2, 0.2), rng.u(-0.1, 0.2), 0.0))
        flor(p, (x, y, z), normal, r, mat, "FlorAmarilla", petalos=7 if mat == "FlorCrema" else 8, giro=rng.u(0.0, 6.28),
             copa=rng.u(0.08, 0.2), rng=rng, nup=0.3, redonda=True)

    # ---- sarmientos y hojas de las columnas
    def hoja_suelta(x, y, z, tam, mat, giro=None, normal=(0.0, 0.35, -1.0)):
        n = Vector(normal) + Vector((rng.u(-0.25, 0.25), rng.u(-0.1, 0.25), 0.0))
        punta = girar(ABAJO, (0.0, 0.0, 1.0), giro if giro is not None else rng.u(-70.0, 70.0))
        en = Vector((x, y, z))
        leaf(p, en, n, punta, tam, mat, normal_center=tuple(en - n.normalized() * 0.4), normal_up=0.3)

    zc = -ARCO_FONDO - 0.1
    sarmiento(p, [(-1.36, 0.0, zc - 0.04), (-1.56, 0.4, zc), (-1.34, 0.82, zc + 0.02), (-1.52, 1.24, zc), (-1.4, 1.62, zc - 0.03),
                  (-1.56, 2.0, zc + 0.02), (-1.46, 2.36, zc + 0.08)], 0.05, 0.028)
    sarmiento(p, [(-1.62, 0.0, zc - 0.03), (-1.5, 0.3, zc - 0.04), (-1.24, 0.66, zc - 0.02), (-1.3, 1.1, zc - 0.03),
                  (-1.6, 1.5, zc - 0.03), (-1.66, 1.86, zc - 0.02)], 0.035, 0.022)
    sarmiento(p, [(1.48, 0.0, zc - 0.04), (1.3, 0.36, zc), (1.5, 0.76, zc + 0.02), (1.58, 1.16, zc), (1.38, 1.58, zc - 0.03),
                  (1.5, 1.98, zc + 0.02), (1.6, 2.3, zc + 0.06)], 0.048, 0.028)
    sarmiento(p, [(1.26, 0.0, zc - 0.03), (1.42, 0.5, zc - 0.04), (1.64, 0.9, zc - 0.02), (1.5, 1.36, zc - 0.04), (1.3, 1.7, zc - 0.02)],
              0.032, 0.022)
    # Izquierda: hojas doradas abajo, una flor rosa al pie y hojas granates arriba, junto al farol.
    for (x, y, z, tam, mat) in [(-1.72, 0.9, -0.5, 0.31, "HojaAmarilla"), (-1.47, 1.04, -0.5, 0.33, "HojaNaranja"),
                                (-1.8, 0.62, -0.54, 0.3, "HojaNaranja"), (-1.38, 0.62, -0.5, 0.32, "HojaAmarilla"),
                                (-1.6, 1.36, -0.5, 0.3, "HojaAmarilla"), (-1.3, 1.52, -0.48, 0.28, "HojaNaranja"),
                                (-1.84, 1.66, -0.54, 0.34, "HojaRoja"), (-1.7, 1.93, -0.52, 0.34, "HojaRoja"),
                                (-1.52, 0.2, -0.52, 0.24, "HojaAmarilla")]:
        hoja_suelta(x, y, z, tam, mat)
    flor(p, (-1.66, 0.34, -0.56), (-0.1, 0.4, -1.0), 0.21, "FlorRosa", "FlorAmarilla", petalos=8, giro=0.3, copa=0.15, rng=rng,
         nup=0.3, redonda=True)
    # Derecha: lo mismo, con menos hojas.
    for (x, y, z, tam, mat) in [(1.54, 1.04, -0.5, 0.32, "HojaAmarilla"), (1.67, 0.68, -0.54, 0.31, "HojaNaranja"),
                                (1.46, 0.52, -0.5, 0.28, "HojaAmarilla"), (1.4, 1.34, -0.48, 0.27, "HojaNaranja"),
                                (1.72, 1.38, -0.52, 0.28, "HojaAmarilla"), (1.5, 0.18, -0.52, 0.22, "HojaNaranja")]:
        hoja_suelta(x, y, z, tam, mat)
    flor(p, (1.72, 0.3, -0.56), (0.1, 0.4, -1.0), 0.2, "FlorRosa", "FlorAmarilla", petalos=8, giro=0.9, copa=0.15, rng=rng,
         nup=0.3, redonda=True)

    for (x, y, z, tam, mat) in [(1.16, 3.24, -0.3, 0.3, "HojaAmarilla"), (1.44, 3.0, -0.24, 0.3, "HojaAmarilla"),
                                (0.26, 3.6, 0.0, 0.3, "HojaNaranja"), (1.86, 2.5, -0.2, 0.28, "HojaAmarilla")]:
        hoja_suelta(x, y, z, tam, mat, normal=(0.0, 0.7, -1.0))

    # ---- lo que cuelga dentro del arco, arriba a los lados (el paso queda libre)
    for (x, y, z, tam, mat) in [(-0.6, 2.48, -0.3, 0.3, "HojaNaranja"), (-0.48, 2.3, -0.34, 0.26, "HojaNaranja"),
                                (-0.78, 2.2, -0.32, 0.28, "HojaAmarilla"), (-0.92, 2.0, -0.36, 0.26, "HojaNaranja"),
                                (-0.98, 1.72, -0.36, 0.26, "HojaAmarilla")]:
        hoja_suelta(x, y, z, tam, mat)
    sarmiento(p, [(0.86, 2.42, -0.34), (0.7, 2.32, -0.38), (0.78, 2.08, -0.4), (0.95, 1.94, -0.38), (0.9, 1.74, -0.36)], 0.025, 0.018,
              pasos=2, lados=4)
    for (x, y, z, tam) in [(0.6, 2.34, -0.4, 0.2), (0.86, 2.0, -0.42, 0.22), (0.93, 1.72, -0.4, 0.2)]:
        hoja_suelta(x, y, z, tam, "HojaVerde")
    return p


arco_entrada_hojas()


# ---------------------------------------------------------------- arcos floridos de las alcobas
#
# Arco de celosía de 2,2 × 0,5 × 2,4 (§4.6): dos arcos de madera, delante y detrás, unidos por travesaños
# como una escalera curvada, sobre dos zócalos de piedra. Origen en el suelo, en el centro del paso; el
# frente mira a −z. Unity lo pone al fondo de la alcoba, detrás de la estatua.

CELOSIA_MEDIO = 1.1                  # medio ancho exterior (zócalos)
CELOSIA_FONDO = 0.25                 # medio fondo exterior
CELOSIA_ALTO = 2.4
CELOSIA_GRUESO = 0.09                # escuadría de postes y arcos
CELOSIA_FUERA = CELOSIA_MEDIO - 0.02           # cara exterior de los postes
CELOSIA_EJE = CELOSIA_FUERA - CELOSIA_GRUESO / 2
CELOSIA_ARRANQUE = CELOSIA_ALTO - CELOSIA_FUERA
CELOSIA_Z = CELOSIA_FONDO - 0.02 - CELOSIA_GRUESO / 2


def liston(p, a, b, grueso, mat="MaderaBanco"):
    """Listón de sección cuadrada entre dos puntos."""
    a, b = Vector(a), Vector(b)
    p.frustum(tuple(a), tuple(b - a), grueso * 0.7071, grueso * 0.7071, (b - a).length, 4, mat, phase=math.pi / 4)


def celosia(p):
    """La madera del arco de celosía."""
    g, m = CELOSIA_GRUESO, "MaderaBanco"
    niveles = [0.46, 0.74, 1.02, CELOSIA_ARRANQUE]
    for lado in (-1.0, 1.0):
        x0, x1 = sorted((lado * CELOSIA_FUERA, lado * (CELOSIA_FUERA - g)))
        for z in (-CELOSIA_Z, CELOSIA_Z):
            p.box(x0, x1, 0.0, CELOSIA_ARRANQUE + 0.02, z - g / 2, z + g / 2, m)
        p.box(x0 - 0.02, x1 + 0.02, 0.0, 0.18, -CELOSIA_FONDO, CELOSIA_FONDO, "PiedraJardin")
        xm = lado * CELOSIA_EJE
        for y in niveles:
            liston(p, (xm, y, -CELOSIA_Z), (xm, y, CELOSIA_Z), 0.05)
        for y0, y1 in zip([0.18] + niveles[:-1], niveles):
            liston(p, (xm, y0 + 0.02, -CELOSIA_Z), (xm, y1 - 0.02, CELOSIA_Z), 0.035)
            liston(p, (xm, y0 + 0.02, CELOSIA_Z), (xm, y1 - 0.02, -CELOSIA_Z), 0.035)
    tramos = 12
    for z in (-CELOSIA_Z, CELOSIA_Z):
        for i in range(tramos):
            a0, a1 = math.pi * i / tramos, math.pi * (i + 1) / tramos
            p.hull([(r * math.cos(a), CELOSIA_ARRANQUE + r * math.sin(a), z + dz) for a in (a0, a1)
                    for r in (CELOSIA_FUERA - g, CELOSIA_FUERA) for dz in (-g / 2, g / 2)], m)
    for i in range(1, tramos):
        a = math.pi * i / tramos
        x, y = CELOSIA_EJE * math.cos(a), CELOSIA_ARRANQUE + CELOSIA_EJE * math.sin(a)
        liston(p, (x, y, -CELOSIA_Z), (x, y, CELOSIA_Z), 0.05)


def camino_celosia(s):
    """Punto del eje del arco de celosía y dirección hacia fuera, para s de 0 (pie izquierdo) a 1 (pie derecho)."""
    poste, arco = CELOSIA_ARRANQUE, math.pi * CELOSIA_EJE
    d = s * (2.0 * poste + arco)
    if d < poste:
        return Vector((-CELOSIA_EJE, d, 0.0)), Vector((-1.0, 0.0, 0.0))
    d -= poste
    if d < arco:
        a = math.pi - d / CELOSIA_EJE
        fuera = Vector((math.cos(a), math.sin(a), 0.0))
        return fuera * CELOSIA_EJE + Vector((0.0, CELOSIA_ARRANQUE, 0.0)), fuera
    return Vector((CELOSIA_EJE, poste - (d - arco), 0.0)), Vector((1.0, 0.0, 0.0))


def sarmiento_celosia(p, rng, s0, s1, z, r0=0.03, r1=0.018, pasos=18):
    """Sarmiento que sube por el arco de celosía ondulando por delante (z < 0) o por detrás."""
    puntos = []
    for k in range(pasos + 1):
        c, fuera = camino_celosia(s0 + (s1 - s0) * k / pasos)
        puntos.append(tuple(c + fuera * (0.02 + 0.06 * math.sin(k * 1.9)) + Vector((0.0, 0.0, z + 0.04 * math.cos(k * 1.3)))))
    sarmiento(p, puntos, r0, r1, pasos=2, lados=4)


def con_viento(v, margen=0.1):
    """¿Cae el punto donde el viento de las plantas mueve flores y tallos (a menos de 1 m del origen y por
    debajo de 1,3 m)? En los arcos esas láminas se quedan fuera: si no, se mecería solo la cara interior
    de los postes."""
    return v[1] < 0.07 or (math.hypot(v[0], v[2]) < 1.0 + margen and v[1] < 1.3 + margen + 0.1)


def arco_flores_crema():
    """Arco de la alcoba de la cierva: celosía cubierta de flores crema grandes y hojas verde amarillentas."""
    p = piece("Arco_Flores_Crema")
    rng = Azar(91)
    celosia(p)
    sarmiento_celosia(p, rng, 0.0, 0.56, -CELOSIA_FONDO - 0.02)
    sarmiento_celosia(p, rng, 1.0, 0.5, -CELOSIA_FONDO - 0.02)
    hojas = [("HojaLima", 6), ("HojaVerde", 2), ("Tallo", 2), ("HojaAmarilla", 1)]
    n = 19
    for k in range(n):
        s = 0.035 + 0.93 * k / (n - 1) + rng.u(-0.012, 0.012)
        c, fuera = camino_celosia(s)
        alto = math.sin(math.pi * s)                    # 0 en los pies, 1 en la clave
        radio = 0.2 + 0.1 * alto + rng.u(-0.02, 0.03)
        c = c + fuera * (0.04 + 0.1 * (1.0 - alto)) + Vector((0.0, 0.0, rng.u(-0.05, 0.05)))
        mata(p, c, radio, rng, 16, 0.22, hojas, nucleo="FollajeVerdeSombra", aplastado=0.9, bajo=-0.75, contorno=OVAL,
             atras=0.6, excluir=con_viento, semilla=91 + k, nucleo_k=0.55)
        # Flores grandes por delante y por fuera; alguna por detrás.
        candidatas = [fuera * 0.25 + Vector((0.0, 0.25, -1.0)), fuera * 1.0 + Vector((0.0, 0.3, -0.75)),
                      fuera * -0.5 + Vector((0.0, 0.1, -1.0)), fuera * 1.0 + Vector((0.0, 0.5, -0.1))]
        cuantas = 3 if k % 2 == 0 else 2
        inicio = k % 4
        elegidas = [candidatas[(inicio + j) % 4] for j in range(cuantas)]
        if k % 3 == 0:
            elegidas.append(fuera * 0.4 + Vector((0.0, 0.3, 1.0)))
        for d in elegidas:
            d = (d + Vector((rng.u(-0.25, 0.25), rng.u(-0.2, 0.2), 0.0))).normalized()
            tam = rng.u(0.115, 0.15)
            en_flor = c + d * (radio * 1.02 + 0.03)
            if con_viento(en_flor, tam):
                continue
            flor(p, en_flor, d + Vector((0.0, 0.2, 0.0)), tam, "FlorCrema", "FlorAmarilla", petalos=6,
                 giro=rng.u(0.0, 6.28), copa=rng.u(0.06, 0.2), rng=rng, nup=0.3, redonda=True)
    return p


def racimo_frutos(p, arriba, largo, rng, frutos=9, semilla=0):
    """Racimo de frutos redondos que cuelga de `arriba`: ancho donde nace y en punta abajo."""
    alto = Vector(arriba)
    tallo(p, alto + Vector((0.0, 0.12, 0.0)), alto - Vector((0.0, 0.03, 0.0)), 0.016, 0.014, mat="CortezaOtono")
    giro = rng.u(0.0, 6.28)
    for i in range(frutos):
        t = (i + 0.5) / frutos
        ancho = 0.1 * (1.0 - 0.8 * t) + 0.012
        a = i * 2.39996 + giro
        c = alto + Vector((ancho * math.cos(a), -0.03 - largo * t ** 0.85, ancho * math.sin(a)))
        r = rng.u(0.046, 0.058) * (1.0 - 0.18 * t)
        mat = "FlorAmarilla" if (t < 0.5 and rng.prob(0.4)) else "Naranja"
        p.blob(tuple(c), r, mat, seed=semilla * 17 + i, jitter=0.0, subdivisions=1)


def arco_naranjos():
    """Arco de la alcoba de la coneja: celosía cubierta de hojas naranjas, con racimos de frutos que cuelgan."""
    p = piece("Arco_Naranjos")
    rng = Azar(101)
    celosia(p)
    sarmiento_celosia(p, rng, 0.0, 0.5, -CELOSIA_FONDO - 0.02, r0=0.035)
    sarmiento_celosia(p, rng, 1.0, 0.55, -CELOSIA_FONDO - 0.02, r0=0.035)
    hojas = [("HojaNaranja", 6), ("HojaRoja", 3), ("HojaAmarilla", 1)]
    # (s, radio): poco en el poste izquierdo, cargado arriba y por todo el lado derecho, como en la pintura.
    estaciones = [(0.06, 0.2), (0.17, 0.22), (0.27, 0.3), (0.34, 0.33), (0.41, 0.36), (0.48, 0.36), (0.55, 0.36), (0.62, 0.36),
                  (0.69, 0.35), (0.76, 0.33), (0.83, 0.3), (0.9, 0.28), (0.96, 0.26)]
    for k, (s, radio) in enumerate(estaciones):
        c, fuera = camino_celosia(s)
        c = c + fuera * 0.06 + Vector((0.0, 0.0, rng.u(-0.05, 0.05)))
        mata(p, c, radio, rng, 17 if radio > 0.29 else 12, 0.31, hojas, nucleo="FollajeNaranjaSombra", aplastado=0.85, bajo=-0.6,
             atras=0.55, semilla=101 + k, nucleo_k=0.72)
    # Racimos de frutos: cuelgan por dentro del arco y por delante.
    for k, (x, y, z, largo) in enumerate([(-0.66, 1.92, -0.2, 0.34), (-0.28, 2.1, -0.24, 0.4), (0.24, 2.12, -0.2, 0.36),
                                          (0.68, 1.9, -0.24, 0.42), (-0.9, 1.72, -0.3, 0.3), (0.05, 2.14, 0.2, 0.34)]):
        racimo_frutos(p, (x, y, z), largo, rng, frutos=9 if z < 0.0 else 6, semilla=k)
    # Flores naranjas entre las hojas.
    for (s, lado) in [(0.3, -1.0), (0.44, -1.0), (0.57, -1.0), (0.7, -1.0), (0.86, -1.0), (0.2, -1.0), (0.5, 1.0)]:
        c, fuera = camino_celosia(s)
        d = (fuera * 0.7 + Vector((rng.u(-0.2, 0.2), 0.35, lado))).normalized()
        flor(p, c + d * 0.4, d + Vector((0.0, 0.2, 0.0)), rng.u(0.1, 0.125), "FlorNaranja", "FlorAmarilla", petalos=5,
             giro=rng.u(0.0, 6.28), copa=0.15, rng=rng, nup=0.3, redonda=True)
    return p


arco_flores_crema()
arco_naranjos()


# ---------------------------------------------------------------- glicina del mirador
#
# Medidas de `Mirador` (§4.2): anillo de radio 1,2 a y ≈ 2,2 sobre seis columnas (a 1,12 del centro);
# cúpula abierta de ocho nervios hasta 3,0 con remate. Origen en el suelo, en el centro; frente a −z.

MIRADOR_ANILLO_R = 1.2
MIRADOR_ANILLO_Y = 2.2
MIRADOR_CUPULA_Y = 3.0


def color_glicina(tono):
    """Colores de un racimo de glicina: `tono` 0 = rosa, 1 = lila. Más claro arriba, donde le da la luz."""

    def color(t, rng):
        if t > 0.7:
            return rng.peso([("FlorRosaClara", 0.25), ("FlorRosa", 0.5 - 0.25 * tono), ("FlorLila", 0.25 + 0.25 * tono)])
        if t > 0.3:
            return rng.peso([("FlorRosa", 0.6 - 0.3 * tono), ("FlorLila", 0.3 + 0.3 * tono), ("FlorRosaClara", 0.1)])
        return rng.peso([("FlorLila", 0.4 + 0.2 * tono), ("FlorRosa", 0.35 - 0.2 * tono), ("FlorMagenta", 0.25)])

    return color


def racimo_glicina(p, arriba, largo, radio, tono, rng):
    alto = Vector(arriba)
    faldas(p, alto - Vector((0.0, largo, 0.0)), alto, radio, color_glicina(tono), rng, perfil=perfil_racimo, puntas=5, paso=0.085,
           caida=1.05, valle=0.72, nup=0.25, bulto=0.16)


def ramillete(p, centro, radio, rng, flores, mats, boton, nucleo, hojas=0, mats_hoja=None, tam=0.1, semilla=0):
    """Mata redonda de florecillas de cinco pétalos que miran hacia fuera, con alguna hoja suelta."""
    c = Vector(centro)
    p.blob(tuple(c), radio * 0.5, nucleo, scale=(1.0, 0.8, 1.0), seed=semilla, jitter=0.2, subdivisions=1, freq=2.0)
    giro = rng.u(0.0, 6.28)
    for j in range(flores):
        y = 1.0 - (j + 0.5) / flores * 1.25
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = j * 2.39996 + giro
        d = Vector((r * math.cos(a), y, r * math.sin(a)))
        flor(p, c + Vector((d.x * radio, d.y * radio * 0.8, d.z * radio)), d + Vector((0.0, 0.25, 0.0)), tam * rng.u(0.85, 1.15),
             rng.peso(mats), boton, petalos=5, giro=rng.u(0.0, 6.28), copa=0.2, rng=rng, nup=0.3)
    if hojas:
        mata(p, c, radio * 1.05, rng, hojas, 0.2, mats_hoja, aplastado=0.8, bajo=-0.5, contorno=OVAL, semilla=semilla)


def mirador_glicinas():
    """Glicina del mirador: guirnalda de flores y hojas sobre el anillo, racimos rosas y lilas que cuelgan
    alrededor (más y más largos por delante) y un penacho de flores en lo alto de la cúpula."""
    p = piece("Mirador_Glicinas")
    rng = Azar(111)
    R, Y = MIRADOR_ANILLO_R, MIRADOR_ANILLO_Y
    hojas = [("HojaLima", 6), ("HojaVerde", 2), ("Tallo", 2), ("HojaAmarilla", 1)]
    rosas = [("FlorRosa", 5), ("FlorRosaClara", 2), ("FlorLila", 3)]
    cremas = [("FlorCrema", 5), ("FlorAmarilla", 2), ("FlorRosaClara", 2)]

    def en_anillo(grados, r, y):
        """Punto a `grados` del frente (0 = −z, positivo hacia +x)."""
        a = math.radians(grados)
        return Vector((r * math.sin(a), y, -r * math.cos(a)))

    # Guirnalda sobre el anillo: ramilletes rosas, y a la izquierda más hojas y flores crema, como en la pintura.
    n = 15
    for k in range(n):
        grados = -180.0 + 360.0 * (k + 0.5) / n + rng.u(-4.0, 4.0)
        delante = 0.5 + 0.5 * math.cos(math.radians(grados))
        radio = 0.2 + 0.07 * delante + rng.u(-0.015, 0.025)
        c = en_anillo(grados, R + 0.04, Y + 0.14 + rng.u(-0.03, 0.05))
        if -150.0 < grados < -45.0:
            mata(p, c, radio, rng, 18, 0.22, hojas, nucleo="FollajeVerdeSombra", aplastado=0.8, bajo=-0.5, contorno=OVAL,
                 semilla=111 + k, nucleo_k=0.5)
            ramillete(p, c + Vector((0.0, 0.04, 0.0)), radio * 0.95, rng, 3, cremas, "FlorAmarilla", "FollajeVerdeSombra", tam=0.12,
                      semilla=211 + k)
        else:
            ramillete(p, c, radio, rng, 7 if delante > 0.3 else 5, rosas, "FlorCrema", "FlorRosa", hojas=5, mats_hoja=hojas,
                      tam=0.135, semilla=111 + k)

    # Racimos: (grados desde el frente, largo, radio, tono).
    racimos = [(-98, 0.92, 0.18, 0.7), (-80, 0.5, 0.15, 0.3), (-62, 0.66, 0.17, 0.2), (-44, 0.78, 0.18, 0.5), (-27, 0.56, 0.16, 0.1),
               (-9, 0.72, 0.18, 0.3), (9, 0.54, 0.16, 0.6), (26, 0.82, 0.18, 0.2), (44, 0.62, 0.17, 0.4), (61, 0.9, 0.18, 0.6),
               (79, 0.52, 0.15, 0.2), (97, 0.94, 0.18, 0.8),
               (126, 0.5, 0.15, 0.4), (154, 0.44, 0.14, 0.6), (180, 0.56, 0.15, 0.3), (-154, 0.44, 0.14, 0.5), (-126, 0.5, 0.15, 0.7)]
    for (grados, largo, radio, tono) in racimos:
        arriba = en_anillo(grados + rng.u(-3.0, 3.0), R + 0.16 + rng.u(-0.02, 0.03), Y + 0.06)
        racimo_glicina(p, arriba, largo, radio, tono, rng)
        if abs(grados) < 100 and rng.prob(0.7):
            # Un racimo corto pegado al grande, algo más atrás.
            otro = en_anillo(grados + rng.u(8.0, 11.0) * rng.elegir([-1.0, 1.0]), R + 0.05, Y + 0.06)
            racimo_glicina(p, otro, largo * rng.u(0.45, 0.65), radio * 0.85, min(1.0, tono + 0.3), rng)

    # Cúpula: penacho de flores en lo alto, dos ramilletes en los nervios de arriba y racimos cortos por dentro.
    cima = Vector((0.0, MIRADOR_CUPULA_Y + 0.1, 0.0))
    ramillete(p, cima, 0.3, rng, 10, rosas, "FlorCrema", "FlorRosa", hojas=7, mats_hoja=hojas, tam=0.15, semilla=140)
    for k, (grados, t) in enumerate([(-125.0, 0.74), (70.0, 0.78)]):
        # t = 0 en el anillo, 1 en la cima de la cúpula (cuarto de elipse).
        r = (R - 0.02) * math.cos(t * math.pi / 2.0)
        y = Y + 0.1 + (MIRADOR_CUPULA_Y - Y - 0.1) * math.sin(t * math.pi / 2.0)
        ramillete(p, en_anillo(grados, r, y + 0.06), 0.2, rng, 5, rosas, "FlorCrema", "FlorRosa", hojas=5, mats_hoja=hojas,
                  tam=0.125, semilla=150 + k)
    for (grados, r, largo) in [(-20, 0.16, 0.42), (150, 0.2, 0.3), (60, 0.34, 0.34)]:
        racimo_glicina(p, en_anillo(grados, r, MIRADOR_CUPULA_Y - 0.1 - 0.5 * r), largo, 0.12, 0.8, rng)
    return p


mirador_glicinas()


# ---------------------------------------------------------------- hiedra roja
#
# Trepa por la esquina izquierda de la fachada del invernadero. Unity la pone en esa esquina sin girarla
# respecto del edificio: el origen es el pie de la esquina, la fachada es el plano z = 0 hacia +x y el
# costado es el plano x = 0 hacia +z. El edificio ocupa x > 0, z > 0; la hiedra no entra ahí.


def hiedra_roja():
    """Hiedra roja de la esquina del invernadero: 1,2 de ancho y 3 de alto, ancha en el pie y en lo alto."""
    p = piece("Hiedra_Roja")
    rng = Azar(121)

    def dentro(v):
        return (v[0] > 0.02 and v[2] > 0.02) or v[1] < 0.05

    # Sarmientos pegados a la esquina.
    sarmiento(p, [(0.1, 0.0, -0.08), (-0.04, 0.5, -0.07), (0.08, 1.0, -0.06), (-0.05, 1.5, -0.06), (0.06, 2.1, -0.06), (0.0, 2.7, -0.05)],
              0.045, 0.02, lados=4)
    sarmiento(p, [(0.42, 0.0, -0.08), (0.3, 0.4, -0.06), (0.12, 0.8, -0.06), (0.2, 1.3, -0.05)], 0.03, 0.018, lados=4)
    sarmiento(p, [(-0.08, 0.0, 0.3), (-0.07, 0.5, 0.2), (-0.06, 1.0, 0.26), (-0.06, 1.6, 0.16)], 0.03, 0.018, lados=4)
    # Matas: (x, y, z, radio). En la fachada (z < 0) y dando la vuelta a la esquina por el costado (x < 0).
    matas = [(0.26, 0.22, -0.16, 0.34), (0.56, 0.18, -0.12, 0.23), (-0.14, 0.24, 0.2, 0.28), (-0.14, 0.2, 0.58, 0.23),
             (0.14, 0.62, -0.14, 0.3), (-0.14, 0.72, 0.28, 0.25),
             (0.0, 1.06, -0.12, 0.28), (0.3, 1.26, -0.1, 0.23),
             (-0.08, 1.52, -0.06, 0.27), (-0.14, 1.66, 0.3, 0.21),
             (0.08, 1.96, -0.1, 0.27),
             (-0.04, 2.36, -0.08, 0.28), (0.34, 2.52, -0.1, 0.24), (-0.14, 2.46, 0.3, 0.22),
             (0.12, 2.74, -0.08, 0.23), (0.5, 2.74, -0.08, 0.19)]
    for k, (x, y, z, radio) in enumerate(matas):
        abajo = max(0.0, 1.0 - y / 1.2)
        mats = [("HojaRoja", 6.0 - 2.0 * abajo), ("HojaNaranja", 2.5 + 2.5 * abajo), ("HojaAmarilla", 0.3 + 1.2 * abajo)]
        mata(p, (x, y, z), radio, rng, 16 if radio > 0.24 else 12, 0.26, mats, nucleo="FollajeRojoSombra", aplastado=0.95, bajo=-0.7,
             excluir=dentro, semilla=121 + k, nucleo_k=0.6)
    return p


hiedra_roja()


# ---------------------------------------------------------------- enredadera de la fuente
#
# Medidas de `Fuente` (Art/scripts/jardin_monumentos.py; la taza ya no es la del catálogo): borde de la taza
# a y = 1,35 y radio 1,20; la banda de sillares baja 0,30 y se estrecha hasta 1,10. Las dos primeras medidas
# se pueden cambiar con MONUMENTOS_TAZA_Y y MONUMENTOS_TAZA_R, las mismas variables que lee aquel kit. Agua
# del estanque a y = 0,38. Vertederos a −8°, −42°, 188° y 222° (desde +x hacia +z): los tallos cuelgan entre
# ellos. Brocal: semiejes 2,85 × 2,3, 0,45 de ancho y 0,5 de alto.

FUENTE_TAZA_R = float(os.environ.get("MONUMENTOS_TAZA_R", "1.20"))
FUENTE_TAZA_Y = float(os.environ.get("MONUMENTOS_TAZA_Y", "1.35"))
FUENTE_TAZA_BANDA = 0.30             # alto de la banda de sillares de la taza
FUENTE_TAZA_MERMA = 0.10             # lo que se estrecha la banda de arriba abajo
FUENTE_AGUA_Y = 0.38


def enredadera_fuente():
    """Tallos de hojas amarillas que nacen en la taza, se tienden sobre el borde, bajan pegados a los sillares
    y cuelgan hacia el agua: dos largos al frente, a los lados (como en la pintura), y otros más cortos
    alrededor. Y dos matas doradas que caen del brocal a los lados de la placa del frente."""
    p = piece("Enredadera_Fuente")
    rng = Azar(131)
    R, Y = FUENTE_TAZA_R, FUENTE_TAZA_Y
    doradas = [("HojaAmarilla", 7), ("HojaNaranja", 2), ("HojaVerde", 1)]

    def cara(y):
        """Radio de la cara de fuera de la banda de sillares a la altura y."""
        return R - FUENTE_TAZA_MERMA * min(1.0, max(0.0, (Y - y) / FUENTE_TAZA_BANDA))

    def colgante(grados, largo, hojas, ancho=0.22, tam=0.18):
        """Tallo que cuelga `largo` metros por debajo del borde, con `hojas` hojas en el tramo que queda al aire.
        Sobre el borde las hojas se tienden en un manto de medio ancho `ancho` y bajan por los sillares en una
        cortina que se estrecha: el arranque es una caída de hojas, no una bola."""
        a = math.radians(grados)
        radial = Vector((math.cos(a), 0.0, math.sin(a)))
        lateral = Vector((-math.sin(a), 0.0, math.cos(a)))

        def en(r, y, d=0.0):
            return radial * r + lateral * d + ARRIBA * y

        banda = min(largo, FUENTE_TAZA_BANDA)
        resto = largo - banda
        control = [en(R - 0.25, Y - 0.02), en(R - 0.12, Y + 0.03), en(R + 0.02, Y + 0.012),
                   en(cara(Y - 0.5 * banda) + 0.035, Y - 0.5 * banda, 0.03), en(cara(Y - banda) + 0.04, Y - banda, -0.02)]
        if resto > 0.05:
            # Al aire: cae a plomo y se arrima un poco al pedestal.
            tramos = max(1, int(round(resto / 0.22)))
            r0 = cara(Y - banda) + 0.04
            for k in range(1, tramos + 1):
                t = k / tramos
                control.append(en(r0 - 0.2 * t * t * resto, Y - banda - resto * t, 0.06 * math.sin(k * 2.1 + grados)))
        pts = sarmiento(p, [tuple(q) for q in control], 0.028, 0.016, mat="HojaVerde", pasos=2, lados=3)

        def hoja_dorada(en_hoja, normal, punta, centro, nup):
            leaf(p, en_hoja, normal, punta, tam * rng.u(0.85, 1.2), rng.peso(doradas), outline=TREFOIL, normal_center=tuple(centro),
                 normal_up=nup)

        # Manto sobre el borde: hojas tendidas que se abren a los lados y asoman por el canto.
        cuantas = max(3, int(round(8 * ancho / 0.22)))
        for i in range(cuantas):
            d = ancho * (2.0 * (i + 0.5) / cuantas - 1.0) + rng.u(-0.03, 0.03)
            r = R - rng.u(0.0, 0.24) * (1.0 - 0.5 * abs(d) / ancho)
            en_hoja = en(r, Y + 0.02 + 0.03 * rng.u(), d)
            normal = ARRIBA + radial * rng.u(0.0, 0.5) + lateral * rng.u(-0.3, 0.3)
            hoja_dorada(en_hoja, normal, girar(radial, ARRIBA, rng.u(-60.0, 60.0)), en_hoja - ARRIBA * 0.5, 0.2)
        # Cortina sobre la cara de fuera de los sillares: hojas que cuelgan y se van juntando hacia abajo.
        cuantas = max(3, int(round(10 * ancho / 0.22 * banda / FUENTE_TAZA_BANDA)))
        for i in range(cuantas):
            t = (i + 0.5) / cuantas
            y = Y - 0.02 - (banda - 0.04) * t
            d = ancho * (1.0 - 0.6 * t) * rng.u(-1.0, 1.0)
            en_hoja = en(cara(y) + rng.u(0.035, 0.07), y, d)
            normal = radial + ARRIBA * rng.u(0.15, 0.5) + lateral * rng.u(-0.5, 0.5)
            hoja_dorada(en_hoja, normal, girar(ABAJO, radial, rng.u(-40.0, 40.0)), en(cara(y) - 0.3, y, d), 0.3)
        # Hojas del tramo que cuelga al aire.
        colgando = [q for q in pts if q.y < Y - banda + 0.02]
        for i in range(hojas if colgando else 0):
            q = colgando[min(len(colgando) - 1, int(len(colgando) * (i + rng.u(0.0, 0.9)) / hojas))]
            fuera = (radial + lateral * rng.u(-0.9, 0.9) + ARRIBA * rng.u(0.1, 0.5)).normalized()
            en_hoja = q + fuera * rng.u(0.04, 0.09) + lateral * rng.u(-0.09, 0.09)
            hoja_dorada(en_hoja, fuera, girar(ABAJO, radial, rng.u(-65.0, 65.0)), q - radial * 0.25, 0.3)

    # Los dos largos llegan casi al agua (0,97 m por debajo del borde); el resto se queda en los sillares.
    hasta_el_agua = Y - FUENTE_AGUA_Y
    colgante(241.0, hasta_el_agua - 0.02, 32, ancho=0.23)
    colgante(299.0, hasta_el_agua - 0.05, 30, ancho=0.21)
    colgante(271.0, 0.4, 4, ancho=0.12, tam=0.16)
    colgante(205.0, 0.46, 5, ancho=0.1, tam=0.16)
    colgante(335.0, 0.5, 6, ancho=0.1, tam=0.16)
    colgante(66.0, 0.7, 12, ancho=0.16)
    colgante(124.0, 0.62, 10, ancho=0.14)

    # Matas doradas del brocal, a los lados de la placa del frente: caen por la cara de fuera.
    rng = Azar(132)
    for lado in (-1.0, 1.0):
        x = lado * 0.98
        z = -2.3 * math.sqrt(1.0 - (x / 2.85) ** 2)
        mata(p, (x, 0.6, z + 0.2), 0.3, rng, 24, 0.2, doradas, nucleo="FollajeDoradoSombra", aplastado=0.7, bajo=-0.2,
             contorno=TREFOIL, semilla=160 + int(lado), nucleo_k=0.55)
        for i in range(10):
            en_hoja = Vector((x + rng.u(-0.3, 0.3), rng.u(0.14, 0.5), z - rng.u(0.03, 0.09)))
            leaf(p, en_hoja, (rng.u(-0.3, 0.3), 0.35, -1.0), girar(ABAJO, (0.0, 0.0, 1.0), rng.u(-50.0, 50.0)), 0.19 * rng.u(0.8, 1.2),
                 rng.peso(doradas), outline=TREFOIL, normal_center=tuple(en_hoja + Vector((0.0, -0.1, 0.4))), normal_up=0.3)
    return p


enredadera_fuente()


# ---------------------------------------------------------------- fantasmas (solo para las vistas)


def fantasma_arco():
    """El arco de entrada del catálogo, con sus pilares y faroles, para ver cómo le sientan las hojas."""
    p = piece("Arco_Entrada_Fantasma")
    for lado in (-1.0, 1.0):
        x0, x1 = sorted((lado * ARCO_LUZ, lado * (ARCO_LUZ + ARCO_COLUMNA)))
        p.box(x0, x1, 0.0, ARCO_ARRANQUE, -ARCO_FONDO, ARCO_FONDO, "PiedraJardin")
        p.box(x0 - 0.06, x1 + 0.06, 0.0, 0.3, -ARCO_FONDO - 0.06, ARCO_FONDO + 0.06, "PiedraJardin")
        p.box(x0 - 0.06, x1 + 0.06, ARCO_ARRANQUE - 0.2, ARCO_ARRANQUE, -ARCO_FONDO - 0.06, ARCO_FONDO + 0.06, "PiedraClara")
        # Pilar con farol.
        cx = lado * PILAR_X
        p.box(cx - 0.4, cx + 0.4, 0.0, 1.5, -0.4, 0.4, "PiedraJardin")
        p.box(cx - 0.44, cx + 0.44, 1.38, 1.5, -0.44, 0.44, "PiedraClara")
        p.box(cx - 0.16, cx + 0.16, 1.5, 2.0, -0.16, 0.16, "LuzFarol")
        p.hull([(cx + a, 2.0, b) for a in (-0.24, 0.24) for b in (-0.24, 0.24)] + [(cx, 2.22, 0.0)], "Hierro")
        # Muro.
        x2, x3 = sorted((lado * 2.5, lado * 4.2))
        p.box(x2, x3, 0.0, 0.75, -0.25, 0.25, "PiedraJardin")
        p.box(x2, x3, 1.09, 1.19, -0.13, 0.13, "PiedraClara")
    dovelas = 11
    for i in range(dovelas):
        a0, a1 = math.pi * i / dovelas, math.pi * (i + 1) / dovelas
        p.hull([(r * math.cos(a), ARCO_ARRANQUE + r * math.sin(a), z) for a in (a0, a1) for r in (ARCO_INTERIOR, ARCO_EXTERIOR)
                for z in (-ARCO_FONDO, ARCO_FONDO)], "PiedraJardin" if i % 2 else "PiedraClara")
    p.box(-0.17, 0.17, ARCO_ARRANQUE + ARCO_INTERIOR - 0.03, 3.3, -ARCO_FONDO - 0.05, ARCO_FONDO + 0.05, "PiedraClara")
    p.box(-2.6, 2.6, -0.02, 0.0, -1.6, 1.2, "LosaJardin")


def fantasma_mirador():
    """El mirador del catálogo: base de dos peldaños, seis columnas, anillo y cúpula de ocho nervios."""
    p = piece("Mirador_Fantasma")
    p.lathe([(0.0, 0.0), (1.45, 0.0), (1.45, 0.12), (1.3, 0.12), (1.3, 0.24), (0.0, 0.24)], "LosaJardin", segments=24)
    for k in range(6):
        a = math.radians(60.0 * k)
        p.lathe([(0.17, 0.24), (0.17, 0.42), (0.1, 0.46), (0.1, 2.0), (0.15, 2.06), (0.15, 2.14)], "PiedraClara",
                center=(1.12 * math.cos(a), 0.0, 1.12 * math.sin(a)), segments=8)
    p.lathe([(1.02, 2.14), (1.24, 2.14), (1.24, 2.3), (1.02, 2.3), (1.02, 2.14)], "PiedraClara", segments=24, cap=False)
    for k in range(8):
        a = 2.0 * math.pi * (k + 0.5) / 8.0
        pts = [(1.2 * math.cos(t) * math.cos(a), 2.3 + 0.7 * math.sin(t), 1.2 * math.cos(t) * math.sin(a))
               for t in [math.pi / 2.0 * i / 7.0 for i in range(8)]]
        p.sweep(pts, [0.05] * 8, "PiedraClara", segments=5)
    p.lathe([(0.0, 2.95), (0.1, 2.98), (0.06, 3.08), (0.0, 3.15)], "PiedraClara", segments=8)


def fantasma_fuente():
    """La fuente del kit de monumentos, a grandes rasgos: brocal, pedestal y taza."""
    p = piece("Enredadera_Fuente_Fantasma")
    n = 28
    for i in range(n):
        a0, a1 = 2.0 * math.pi * i / n, 2.0 * math.pi * (i + 1) / n
        p.hull([((2.85 - w) * math.cos(a), y, (2.3 - w) * math.sin(a)) for a in (a0, a1) for w in (0.0, 0.45) for y in (0.0, 0.5)],
               "PiedraJardin" if i % 2 else "PiedraClara")
    p.hull([(2.42 * math.cos(2.0 * math.pi * i / 24), y, 1.87 * math.sin(2.0 * math.pi * i / 24)) for i in range(24)
            for y in (0.3, 0.38)], "Agua")
    r, y = FUENTE_TAZA_R, FUENTE_TAZA_Y
    p.lathe([(0.0, 0.1), (0.9, 0.1), (0.9, 0.6), (0.68, 0.6), (0.68, y - 0.51), (0.79, y - 0.4),
             (r - FUENTE_TAZA_MERMA, y - FUENTE_TAZA_BANDA), (r, y), (r - 0.28, y), (r - 0.28, y - 0.07), (0.0, y - 0.07)],
            "PiedraJardin", segments=16, smooth=False)
    p.lathe([(0.0, y - 0.07), (0.36, y - 0.07), (0.36, y - 0.025), (0.0, y - 0.025)], "PiedraClara", segments=12, smooth=False)


def fantasma_invernadero():
    """La esquina de la fachada del invernadero: zócalo de piedra y muro."""
    p = piece("Hiedra_Roja_Fantasma")
    p.box(0.02, 2.4, 0.0, 0.6, 0.02, 2.2, "PiedraJardin")
    p.box(0.05, 2.4, 0.6, 3.0, 0.05, 2.2, "Vidrio")
    for (x0, x1, z0, z1) in ((0.02, 0.16, 0.02, 0.16), (0.98, 1.1, 0.02, 0.1), (0.02, 0.1, 1.5, 1.62)):
        p.box(x0, x1, 0.6, 3.0, z0, z1, "MarcoInvernadero")
    p.box(0.02, 2.4, 2.9, 3.0, 0.02, 0.12, "MarcoInvernadero")
    p.box(0.02, 0.12, 2.9, 3.0, 0.02, 2.2, "MarcoInvernadero")


def fantasma_maceta():
    """La maceta del catálogo (0,42 de alto y 0,24 de radio en la boca), con la planta a 0,40."""
    p = piece("Planta_Maceta_Fantasma")
    p.lathe([(0.0, -0.4), (0.15, -0.4), (0.22, -0.06), (0.25, -0.05), (0.25, 0.02), (0.2, 0.02), (0.2, -0.02), (0.0, -0.02)], "Barro",
            segments=12)


if FANTASMAS:
    fantasma_maceta()
    fantasma_arco()
    fantasma_mirador()
    fantasma_fuente()
    fantasma_invernadero()


# ---------------------------------------------------------------- exportación


def orientar(p):
    """Deja cada lámina con la cara del lado de sus normales de bola. En el juego da igual (los materiales
    de hoja y flor se dibujan por las dos caras con la normal del vértice), pero la vista previa de Blender
    ilumina del revés las caras que quedan de espaldas a su normal."""
    p.bm.normal_update()
    for cara in p.bm.faces:
        if all(v[p.has_nrm] for v in cara.verts):
            suma = Vector((0.0, 0.0, 0.0))
            for v in cara.verts:
                suma += Vector(v[p.nrm])
            if cara.normal.dot(suma) < 0.0:
                cara.normal_flip()


for _p in pieces:
    orientar(_p)

finish()

# Para revisar a la escala del juego: JARDIN_PX_POR_METRO=114 repite la vista con esa escala (a 1080p la
# cámara del juego enseña 9,5 m de alto: unos 114 píxeles por metro).
_escala = os.environ.get("JARDIN_PX_POR_METRO")
if _escala and bpy.context.scene.camera is not None and len(argv) > 2:
    _escena = bpy.context.scene
    _escena.camera.data.ortho_scale = _escena.render.resolution_x / float(_escala)
    bpy.ops.render.render(write_still=True)
