"""Base común de los kits de la Aldea Sumergida (El bosque de los olvidados, C07).

    from sumergida_base import *      # trae kit_formas y kit_base

Solo define materiales y funciones (no piezas): se puede importar desde cualquier kit de la región. El plano y
el catálogo están en Art/AldeaSumergida/PLANO-SUMERGIDA.md; la pintura, en
Art/Regions/conceptos-v1/04-aldea-sumergida.png.

Convenciones de la región:
- El agua está en y = 0. Lo que se hunde se modela hasta y = −1,5: el agua del juego deja ver lo sumergido.
- Coordenadas de Unity (x este, y arriba, z norte, metros). Origen de cada pieza en el centro de su planta, a
  ras de agua (o del suelo en que apoya). Frente hacia −z.
- Escala: la de la pintura por 1,6. En la fila py de la pintura, un metro son (py + 1500) / 38,1 píxeles, igual
  en horizontal que en vertical (43 px/m arriba, 55 en el centro, 63 abajo).
- Sin UV. Un material por superficie. Las tejas, las vigas y los sillares que se ven sueltos SE MODELAN: son lo
  que da el dibujo de la pintura; las texturas solo ponen el grano.

Lo que hay aquí (todo probado con sumergida_prototipo.py):
- Tejados: `faldon` (tejas sueltas en hiladas), `cumbrera`, `tejado` (dos aguas con cumbrera y tablas de borde).
- Muros en el marco local de una pared (`pared`): `muro_piedra`, `muro_entramado`, `hastial`, `ventana`,
  `puerta`, `arco_agua`.
- `chimenea`, `casa` (cuerpo de una casa a dos aguas: zócalo de piedra, planta de entramado y tejado).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kit_formas import *  # noqa: E402,F401,F403

# Colores de vista previa, medidos en la pintura (son lineales: la vista los aclara). Los de juego los pone Unity.
MATERIALS.update({
    # Tejados
    "TejaRoja": (0.60, 0.21, 0.16), "TejaClara": (0.72, 0.33, 0.24), "TejaOscura": (0.33, 0.13, 0.13), "TejaMusgo": (0.47, 0.40, 0.13),
    "TejadoSombra": (0.10, 0.06, 0.06),
    # Muros
    "YesoAldea": (0.62, 0.54, 0.47), "EntramadoAldea": (0.19, 0.12, 0.09), "PiedraAldea": (0.38, 0.36, 0.33),
    "PiedraAldeaClara": (0.55, 0.50, 0.46), "PiedraAldeaOscura": (0.20, 0.21, 0.20),
    # Madera de pasarelas, puertas y muebles
    "MaderaAldea": (0.40, 0.26, 0.18), "MaderaAldeaClara": (0.58, 0.40, 0.26), "MaderaAldeaOscura": (0.21, 0.13, 0.10),
    "CuerdaAldea": (0.58, 0.45, 0.28), "HierroAldea": (0.12, 0.11, 0.12), "LatonAldea": (0.62, 0.44, 0.16),
    # Luz
    "VentanaLuz": (1.0, 0.80, 0.36), "VentanaOscura": (0.06, 0.09, 0.10), "LuzFarolAldea": (1.0, 0.86, 0.52),
    # Verde
    "MusgoAldea": (0.36, 0.40, 0.13), "HiedraAldea": (0.22, 0.34, 0.11), "HiedraAldeaClara": (0.42, 0.50, 0.16),
    # Suelos y telas
    "Adoquin": (0.60, 0.50, 0.44), "LonaCrema": (0.74, 0.60, 0.47), "LonaRoja": (0.52, 0.22, 0.21), "TierraHuerto": (0.20, 0.14, 0.10),
    # Roca de los riscos
    "RiscoAldea": (0.17, 0.22, 0.29), "RiscoAldeaClaro": (0.30, 0.36, 0.44),
})

TEJAS = ["TejaRoja"] * 10 + ["TejaClara"] * 5 + ["TejaOscura"] * 4


# ================================================================ Tejados


def faldon(p, e0, e1, r0, r1, semilla, fila=0.36, teja=0.46, grueso=0.05, musgo=0.07, tablero=True):
    """Faldón de tejas sueltas entre el alero (e0 → e1) y la cumbrera (r0 → r1), puntos (x, y, z).

    Cada teja es una losa en cuña que monta sobre la hilada de abajo, con su ancho, su caída y su color; las
    hiladas van a matajunta. En la pintura las tejas son grandes: unas diez a lo largo de una casa y siete u
    ocho del alero a la cumbrera. `musgo` es la parte de tejas verdes, más cerca del alero."""
    e0, e1, r0, r1 = (Vector(v) for v in (e0, e1, r0, r1))
    rng = random.Random(semilla * 7919 + 17)

    def punto(u, v):
        return e0.lerp(e1, u).lerp(r0.lerp(r1, u), v)

    n = (e1 - e0).cross(r0 - e0)
    if n.y < 0.0:
        n = -n
    n.normalize()
    largo = ((r0 - e0).length + (r1 - e1).length) / 2.0
    filas = max(2, round(largo / fila))
    if tablero:
        # Tablero oscuro bajo las tejas: entre las juntas se ve sombra, no el cielo.
        p.mesh([tuple(punto(u, v) + n * 0.004) for (u, v) in ((0, 0), (1, 0), (1, 1), (0, 1))], [[0, 1, 2, 3]], "TejadoSombra", double=True)
    for j in range(filas):
        v0, v1 = j / filas, (j + 1) / filas
        ancho = (punto(1.0, (v0 + v1) / 2) - punto(0.0, (v0 + v1) / 2)).length
        cols = max(1, round(ancho / teja))
        medio = 0.5 if j % 2 else 0.0
        for i in range(-1 if medio else 0, cols):
            ua, ub = max((i + medio) / cols, 0.0), min((i + 1 + medio) / cols, 1.0)
            if ub - ua < 0.12 / cols:
                continue
            junta = rng.uniform(0.004, 0.012) / ancho
            vlo = v0 - 0.28 / filas - rng.uniform(0.0, 0.04) / largo
            alza = grueso + 0.012 + rng.uniform(0.0, 0.012)
            # El musgo sale en manchas (ruido), más cerca del alero; no salpicado teja a teja.
            mancha = noise.noise(Vector(((ua + ub) / 2 * ancho * 0.55 + semilla * 3.1, v0 * largo * 0.55 + semilla * 1.7, 0.0)))
            mat = "TejaMusgo" if mancha > 0.62 - musgo * (3.2 - 2.0 * v0) else rng.choice(TEJAS)
            a, b = punto(ua + junta, vlo) + n * alza, punto(ub - junta, vlo) + n * alza
            c, d = punto(ub - junta, v1) + n * 0.006, punto(ua + junta, v1) + n * 0.006
            p.hull([tuple(q) for q in (a, b, c, d)] + [tuple(q + n * grueso) for q in (a, b, c, d)], mat)


def cumbrera(p, r0, r1, semilla, pieza=0.42, ancho=0.2, alto=0.1):
    """Hilada de tejas de caballete a lo largo de la cumbrera (r0 → r1), cada una algo torcida."""
    r0, r1 = Vector(r0), Vector(r1)
    rng = random.Random(semilla * 613 + 5)
    eje = r1 - r0
    largo = eje.length
    eje.normalize()
    lado = eje.cross(ARRIBA).normalized()
    cuantas = max(1, round(largo / pieza))
    for i in range(cuantas):
        a = r0 + eje * (largo * i / cuantas - 0.02)
        b = r0 + eje * (largo * (i + 1) / cuantas + 0.02)
        sube = rng.uniform(-0.012, 0.015)
        pts = []
        for q, extra in ((a, 0.0), (b, 0.02)):
            for (s, y) in ((-1.0, -0.03), (-0.55, alto * 0.8), (0.0, alto), (0.55, alto * 0.8), (1.0, -0.03)):
                pts.append(tuple(q + lado * (s * (ancho / 2 + extra)) + ARRIBA * (y + sube + extra)))
        p.hull(pts, rng.choice(("TejaOscura", "TejaRoja", "TejaRoja")))


def tejado(p, x0, x1, z0, z1, alero, cumbre, semilla, vuelo=0.28, vuelo_hastial=0.22, tablas=True, **mas):
    """Tejado a dos aguas con la cumbrera a lo largo de x: faldones de tejas, caballete y tablas de borde en los
    hastiales. `alero` es la altura del muro bajo el tejado y `cumbre` la de la cumbrera; el faldón sigue su
    pendiente `vuelo` metros más allá del muro. Devuelve (zc, pendiente)."""
    zc = (z0 + z1) / 2.0
    pendiente = (cumbre - alero) / ((z1 - z0) / 2.0)
    baja = pendiente * vuelo
    xa, xb = x0 - vuelo_hastial, x1 + vuelo_hastial
    faldon(p, (xa, alero - baja, z0 - vuelo), (xb, alero - baja, z0 - vuelo), (xa, cumbre, zc), (xb, cumbre, zc), semilla, **mas)
    faldon(p, (xb, alero - baja, z1 + vuelo), (xa, alero - baja, z1 + vuelo), (xb, cumbre, zc), (xa, cumbre, zc), semilla + 1, **mas)
    cumbrera(p, (xa - 0.03, cumbre + 0.03, zc), (xb + 0.03, cumbre + 0.03, zc), semilla)
    if tablas:
        # Tablas de borde: perfilan el hastial bajo las tejas.
        for x in (xa + 0.03, xb - 0.03):
            for (za, zb) in ((z0 - vuelo, zc), (z1 + vuelo, zc)):
                p.hull([(x - 0.03, y, z) for (y, z) in ((alero - baja - 0.11, za), (alero - baja + 0.02, za), (cumbre - 0.02, zb), (cumbre - 0.15, zb))]
                       + [(x + 0.03, y, z) for (y, z) in ((alero - baja - 0.11, za), (alero - baja + 0.02, za), (cumbre - 0.02, zb), (cumbre - 0.15, zb))],
                       "MaderaAldeaOscura")
    return zc, pendiente


# ================================================================ Muros
#
# Las funciones de muro dibujan en el marco local de una pared: x de 0 a su largo, y hacia arriba, y la cara
# vista en z = 0 mirando a −z (el grueso va hacia +z). `pared(p, a, b)` abre ese marco para la pared que va
# del punto a al b en planta; la cara vista queda a la derecha de quien camina de a hacia b.


class pared:
    """Con `with pared(p, a, b) as largo:` lo que se dibuje va en el marco de la pared a → b (puntos x, z)."""

    def __init__(self, p, a, b, y=0.0):
        self.p, self.a, self.b, self.y = p, a, b, y

    def __enter__(self):
        dx, dz = self.b[0] - self.a[0], self.b[1] - self.a[1]
        self.p.push(self.a[0], self.y, self.a[1], yaw=math.degrees(math.atan2(-dz, dx)))
        return math.hypot(dx, dz)

    def __exit__(self, *_):
        self.p.pop()


def muro_piedra(p, largo, y0, y1, semilla, grueso=0.4, sillares=1.0, mat="PiedraAldea", clara="PiedraAldeaClara", huecos=(), desde=-0.3):
    """Muro de piedra en el marco de la pared: cuerpo liso y sillares sueltos que sobresalen 3–5 cm, más en las
    esquinas (cadenas) y repartidos por el paño. La textura pone el resto de las juntas. Los sillares solo van
    por encima de `desde` (bajo el agua no se distinguen) y fuera de los `huecos` [(x0, x1, y0, y1)].
    Con `sillares` = 0 el muro queda liso: para las caras que la cámara no ve."""
    rng = random.Random(semilla * 331 + 3)
    p.box(0.0, largo, y0, y1, 0.0, grueso, mat)
    if sillares <= 0.0:
        return
    alto = y1 - y0
    hilada = 0.26
    filas = max(1, int(alto / hilada))
    for j in range(filas):
        y = y0 + (j + 0.5) * alto / filas
        if y < desde:
            continue
        # Cadenas de esquina: largo y corto, alternando.
        for (x, sentido) in ((0.0, 1), (largo, -1)):
            w = 0.46 if (j % 2 == 0) else 0.28
            bloque(p, (x + sentido * w / 2, y, 0.05), (w, alto / filas - 0.03, 0.2), clara if rng.random() < 0.5 else mat, bisel=0.025,
                   azar=0.008, semilla=semilla * 100 + j * 2 + (sentido > 0))
        # Sillares sueltos por el paño.
        cuantos = int(sillares * largo / 1.5 + rng.random())
        for _ in range(cuantos):
            w = rng.uniform(0.3, 0.55)
            x = rng.uniform(0.6, max(0.61, largo - 0.6))
            if any(a - 0.05 < x + w / 2 and x - w / 2 < b + 0.05 and c - 0.05 < y < d + 0.05 for (a, b, c, d) in huecos):
                continue
            h = alto / filas - 0.035
            p.box(x - w / 2, x + w / 2, y - h / 2, y + h / 2, -rng.uniform(0.03, 0.05), 0.02, clara if rng.random() < 0.35 else mat)


def ventana(p, x, y, ancho=0.5, alto=0.62, luz=True, cruz=True, saliente=0.05):
    """Ventana en el marco de la pared, con centro en (x, y): cerco de madera, cristal encendido o apagado,
    parteluz en cruz y alféizar."""
    w, h = ancho / 2, alto / 2
    p.box(x - w, x + w, y - h, y + h, -0.015, 0.03, "VentanaLuz" if luz else "VentanaOscura")
    m = 0.055
    for (xa, xb, ya, yb) in ((x - w - m, x + w + m, y + h, y + h + m), (x - w - m, x + w + m, y - h - m, y - h),
                             (x - w - m, x - w, y - h, y + h), (x + w, x + w + m, y - h, y + h)):
        p.box(xa, xb, ya, yb, -saliente, 0.02, "EntramadoAldea")
    if cruz:
        p.box(x - 0.018, x + 0.018, y - h, y + h, -0.035, 0.0, "EntramadoAldea")
        p.box(x - w, x + w, y - 0.018, y + 0.018, -0.035, 0.0, "EntramadoAldea")
    p.box(x - w - 0.09, x + w + 0.09, y - h - m - 0.035, y - h - m, -saliente - 0.05, 0.02, "MaderaAldea")


def puerta(p, x, y0, ancho=0.7, alto=1.25, arco=True, mat="MaderaAldea"):
    """Puerta de tablas en el marco de la pared, con su pie en (x, y0): hoja de tablas, cerco, herrajes y, con
    `arco`, remate de medio punto."""
    w = ancho / 2
    tablas = max(3, round(ancho / 0.17))
    for i in range(tablas):
        xa = x - w + ancho * i / tablas
        p.box(xa + 0.006, xa + ancho / tablas - 0.006, y0, y0 + alto, -0.03, 0.02, mat if i % 2 else "MaderaAldeaClara")
    if arco:
        pts = [(x + w * math.cos(math.radians(a)), y0 + alto + w * math.sin(math.radians(a))) for a in range(0, 181, 20)]
        p.hull([(px_, py_, -0.03) for (px_, py_) in pts] + [(px_, py_, 0.02) for (px_, py_) in pts], mat)
        for a in range(0, 180, 20):
            a0, a1 = math.radians(a), math.radians(a + 20)
            p.hull([((x + r * math.cos(t)), y0 + alto + r * math.sin(t), z) for t in (a0, a1) for r in (w, w + 0.09) for z in (-0.06, 0.02)],
                   "EntramadoAldea")
    for xa in (x - w - 0.08, x + w):
        p.box(xa, xa + 0.08, y0, y0 + alto, -0.06, 0.02, "EntramadoAldea")
    for yy in (y0 + alto * 0.22, y0 + alto * 0.72):
        p.box(x - w + 0.02, x + w - 0.02, yy, yy + 0.05, -0.045, -0.03, "HierroAldea")
    p.box(x + w - 0.16, x + w - 0.1, y0 + alto * 0.48, y0 + alto * 0.54, -0.07, -0.03, "LatonAldea")


def muro_entramado(p, largo, y0, y1, semilla, grueso=0.16, montantes=None, riostras=True, ventanas=(), puertas=()):
    """Muro de entramado en el marco de la pared: paño de yeso y, sobresaliendo 4 cm, solera, carrera, pies
    derechos y riostras en diagonal. `ventanas` = [(x, y, ancho, alto, encendida)], `puertas` = [(x, ancho, alto)].
    Los pies derechos esquivan los huecos."""
    rng = random.Random(semilla * 173 + 9)
    p.box(0.0, largo, y0, y1, 0.0, grueso, "YesoAldea")
    v = 0.13
    sale = -0.045
    # Solera y carrera.
    p.box(-0.02, largo + 0.02, y0, y0 + v, sale, 0.03, "EntramadoAldea")
    p.box(-0.02, largo + 0.02, y1 - v, y1, sale, 0.03, "EntramadoAldea")
    huecos = [(x - w / 2 - 0.1, x + w / 2 + 0.1) for (x, _y, w, _h, _l) in ventanas] + [(x - w / 2 - 0.12, x + w / 2 + 0.12) for (x, w, _h) in puertas]
    if montantes is None:
        montantes = max(1, round(largo / 1.1) - 1)
    xs = [0.07, largo - 0.07] + [largo * (i + 1) / (montantes + 1) + rng.uniform(-0.06, 0.06) for i in range(montantes)]
    libres = sorted(x for x in xs if not any(a < x < b for (a, b) in huecos))
    for x in libres:
        p.box(x - v / 2, x + v / 2, y0, y1, sale, 0.03, "EntramadoAldea")
    if riostras and len(libres) >= 2:
        # Una riostra en cada paño de los extremos, de la solera a media altura del pie derecho de esquina.
        for (xa, xb) in ((libres[0], libres[1] if len(libres) > 1 else largo), (libres[-1], libres[-2] if len(libres) > 1 else 0.0)):
            if abs(xb - xa) < 0.5 or any(a < (xa + xb) / 2 < b for (a, b) in huecos):
                continue
            ancho = v * 0.8
            pts = []
            for (x, y) in ((xb, y0 + v), (xa, y0 + (y1 - y0) * 0.62)):
                pts += [(x, y - ancho / 2, sale + 0.005), (x, y + ancho / 2, sale + 0.005), (x, y - ancho / 2, 0.02), (x, y + ancho / 2, 0.02)]
            p.hull(pts, "EntramadoAldea")
    for (x, y, w, h, encendida) in ventanas:
        ventana(p, x, y, w, h, luz=encendida)
    for (x, w, h) in puertas:
        puerta(p, x, y0 + 0.02, w, h, arco=False)


def hastial(p, largo, y0, cumbre, semilla, grueso=0.16, entramado=True, ventana_alta=None):
    """Hastial (triángulo bajo el tejado) en el marco de la pared, de y0 a `cumbre` en el centro: paño y, si es
    de entramado, pendolón y dos tornapuntas. `ventana_alta` = (ancho, alto, encendida) pone una en el centro."""
    mat = "YesoAldea" if entramado else "PiedraAldea"
    p.hull([(x, y, z) for (x, y) in ((0.0, y0), (largo, y0), (largo / 2, cumbre)) for z in (0.0, grueso)], mat)
    if entramado:
        v = 0.12
        p.box(largo / 2 - v / 2, largo / 2 + v / 2, y0, cumbre - 0.1, -0.045, 0.03, "EntramadoAldea")
        alto = cumbre - y0
        for s in (-1, 1):
            xa = largo / 2 + s * largo * 0.3
            pts = []
            for (x, y) in ((xa, y0 + 0.02), (largo / 2 + s * 0.05, y0 + alto * 0.55)):
                pts += [(x, y - 0.05, -0.04), (x, y + 0.05, -0.04), (x, y - 0.05, 0.02), (x, y + 0.05, 0.02)]
            p.hull(pts, "EntramadoAldea")
    if ventana_alta:
        w, h, encendida = ventana_alta
        ventana(p, largo / 2, y0 + (cumbre - y0) * 0.38, w, h, luz=encendida)


def arco_agua(p, x, y0, ancho=0.9, alto=0.9, fondo=0.3):
    """Hueco en arco a ras de agua en un zócalo de piedra (marco de la pared): fondo oscuro y dovelas claras
    alrededor. Es lo que hace que los zócalos de la pintura no sean cajas."""
    w = ancho / 2
    recta = max(0.0, alto - w)
    pts = [(x - w, y0), (x + w, y0)] + [(x + w * math.cos(math.radians(a)), y0 + recta + w * math.sin(math.radians(a))) for a in range(0, 181, 20)]
    p.hull([(px_, py_, -0.03) for (px_, py_) in pts] + [(px_, py_, fondo) for (px_, py_) in pts], "PiedraAldeaOscura")
    for a in range(0, 180, 30):
        a0, a1 = math.radians(a + 2), math.radians(a + 28)
        p.hull([(x + r * math.cos(t), y0 + recta + r * math.sin(t), z) for t in (a0, a1) for r in (w + 0.01, w + 0.2) for z in (-0.07, 0.03)],
               "PiedraAldeaClara")
    for s in (-1, 1):
        if recta > 0.05:
            bloque(p, (x + s * (w + 0.1), y0 + recta / 2, -0.02), (0.2, recta, 0.1), "PiedraAldeaClara", bisel=0.02)


# ================================================================ Chimenea y casa


def chimenea(p, x, z, y0, y1, semilla, lado=0.55):
    """Chimenea de piedra: fuste con sillares que sobresalen, cornisa, remate y boca oscura."""
    rng = random.Random(semilla * 97 + 1)
    h = lado / 2
    p.box(x - h, x + h, y0, y1, z - h, z + h, "PiedraAldea")
    filas = max(2, int((y1 - y0) / 0.25))
    for j in range(filas):
        y = y0 + (j + 0.5) * (y1 - y0) / filas
        for (dx, dz, w, d) in ((0, -h, lado * 0.62, 0.1), (0, h, lado * 0.62, 0.1), (-h, 0, 0.1, lado * 0.62), (h, 0, 0.1, lado * 0.62)):
            if rng.random() < 0.7:
                bloque(p, (x + dx + rng.uniform(-0.1, 0.1) * (dx == 0), y, z + dz + rng.uniform(-0.1, 0.1) * (dz == 0)),
                       (w, (y1 - y0) / filas - 0.03, d), "PiedraAldeaClara" if rng.random() < 0.4 else "PiedraAldea", bisel=0.02, azar=0.006,
                       semilla=semilla * 10 + j)
    bloque(p, (x, y1 + 0.05, z), (lado + 0.16, 0.1, lado + 0.16), "PiedraAldeaClara", bisel=0.025)
    bloque(p, (x, y1 + 0.17, z), (lado + 0.02, 0.14, lado + 0.02), "PiedraAldea", bisel=0.025)
    p.box(x - h * 0.6, x + h * 0.6, y1 + 0.2, y1 + 0.245, z - h * 0.6, z + h * 0.6, "PiedraAldeaOscura")


def casa(p, ancho, fondo, zocalo, planta, cumbre, semilla, frente=None, trasera=None, izquierda=None, derecha=None, arcos=(1, 1),
         hondo=1.5, hastial_entramado=True, detalle=("frente", "derecha", "izquierda"), **tejas):
    """Cuerpo de una casa a dos aguas con la cumbrera a lo largo de x y el frente hacia −z.

    - Zócalo de piedra desde `hondo` bajo el agua hasta `zocalo`, con `arcos` huecos en arco a ras de agua en el
      frente y en el costado derecho.
    - Planta de entramado de `zocalo` a `zocalo + planta` (con `planta` = 0 la casa es toda de piedra). Cada lado
      admite un diccionario con `ventanas`, `puertas`, `montantes`, `riostras` (ver `muro_entramado`); los
      costados, además, `ventana_alta` para el hastial, que es de entramado o de piedra (`hastial_entramado`).
    - Tejado de tejas con la cumbrera a la altura `cumbre`.
    - `detalle`: los lados que ve la cámara una vez girada la casa en su sitio; los demás van lisos.
    Devuelve un diccionario con las medidas útiles para añadir chimeneas, buhardillas o anejos."""
    x0, x1, z0, z1 = -ancho / 2, ancho / 2, -fondo / 2, fondo / 2
    alero = zocalo + planta
    lados = {"frente": ((x0, z0), (x1, z0), frente or {}), "derecha": ((x1, z0), (x1, z1), derecha or {}),
             "trasera": ((x1, z1), (x0, z1), trasera or {}), "izquierda": ((x0, z1), (x0, z0), izquierda or {})}
    for k, (nombre, (a, b, datos)) in enumerate(lados.items()):
        with pared(p, a, b) as largo:
            cuantos = arcos[0] if nombre == "frente" else arcos[1] if nombre == "derecha" else 0
            centros = [largo * (i + 1) / (cuantos + 1) for i in range(cuantos)]
            muro_piedra(p, largo, -hondo, zocalo, semilla + k, sillares=1.0 if nombre in detalle else 0.0,
                        huecos=[(x - 0.62, x + 0.62, -0.4, zocalo) for x in centros])
            for x in centros:
                arco_agua(p, x, -0.35, 0.8, zocalo + 0.2)
            if planta > 0.05:
                muro_entramado(p, largo, zocalo, alero, semilla + 10 + k, ventanas=datos.get("ventanas", ()), puertas=datos.get("puertas", ()),
                               montantes=datos.get("montantes"), riostras=datos.get("riostras", True))
            else:
                for (x, y, w, h, encendida) in datos.get("ventanas", ()):
                    ventana(p, x, y, w, h, luz=encendida)
            if nombre in ("derecha", "izquierda"):
                hastial(p, largo, alero, cumbre - 0.06, semilla + 20 + k, entramado=hastial_entramado, ventana_alta=datos.get("ventana_alta"))
    tejado(p, x0, x1, z0, z1, alero, cumbre, semilla, **tejas)
    return {"x0": x0, "x1": x1, "z0": z0, "z1": z1, "alero": alero, "cumbre": cumbre, "zocalo": zocalo}


def buhardilla(p, x, z0, zc, alero, cumbre, semilla, ancho=0.9, alto=0.62, luz=True, a=0.42):
    """Buhardilla en el faldón del frente (el que baja hacia −z) de un tejado con el alero en z0 a la altura
    `alero` y la cumbrera en zc a la altura `cumbre`. `a` (0–1) es a qué altura del faldón asoma su frente.
    Cuerpo de yeso con su ventana y tejadillo propio a dos aguas, perpendicular al tejado."""
    zf = z0 + (zc - z0) * a
    yf = alero + (cumbre - alero) * a
    w = ancho / 2
    techo = yf + alto
    fondo = zf + (techo + 0.32 - yf) / ((cumbre - alero) / (zc - z0))    # donde el caballete de la buhardilla toca el faldón
    p.hull([(x + sx * w, y, z) for sx in (-1, 1) for (y, z) in ((yf - 0.1, zf), (techo, zf), (techo, min(fondo, zc)))], "YesoAldea")
    with pared(p, (x - w, zf), (x + w, zf)):
        for xa in (0.0, ancho - 0.07):
            p.box(xa, xa + 0.07, yf, techo, -0.04, 0.02, "EntramadoAldea")
        p.box(0.0, ancho, techo - 0.07, techo, -0.04, 0.02, "EntramadoAldea")
        ventana(p, w, yf + alto * 0.5, ancho * 0.52, alto * 0.62, luz=luz)
        hastial(p, ancho, techo, techo + 0.32, semilla, grueso=0.1, entramado=False)
    for (xa, xb) in ((x - w - 0.14, x), (x + w + 0.14, x)):
        faldon(p, (xa, techo - 0.06, zf - 0.14), (xa, techo - 0.06, min(fondo, zc)), (xb, techo + 0.34, zf - 0.14), (xb, techo + 0.34, min(fondo, zc)),
               semilla + (xa > x), fila=0.3, teja=0.36, musgo=0.0, tablero=True)
    cumbrera(p, (x, techo + 0.37, zf - 0.16), (x, techo + 0.37, min(fondo, zc)), semilla, pieza=0.36, ancho=0.16, alto=0.08)


def termina_aldea(collection_name="Sumergida", view="sur", agua=True, fondo=(0.05, 0.30, 0.30)):
    """Final de un kit de la aldea: como `termina()`, pero la vista previa lleva la lámina de agua en y = 0,
    translúcida. Sin ella las casas parecen el doble de altas: en la pintura están hundidas hasta el zócalo.

        blender --background --factory-startup --python <kit>.py -- <salida.blend> <salida.fbx> [vista.png [prefijos [vista]]]
    """
    if len(argv) < 2:
        raise SystemExit("Uso: ... -- <salida.blend> <salida.fbx> [vista.png [prefijos [sur|iso|bajo|este|cenital|norte]]]")
    medidas()
    preview = argv[2] if len(argv) > 2 and argv[2] not in ("", "-") else None
    only = [n for n in argv[3].split(",") if n] if len(argv) > 3 and argv[3] not in ("", "-") else None
    vista = argv[4] if len(argv) > 4 else view
    export(argv[0], argv[1], None, collection_name=collection_name)
    if not preview:
        return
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
    cam_data = bpy.data.cameras.new("Vista")
    cam_data.type = "ORTHO"
    cam = bpy.data.objects.new("Vista", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    coleccion = bpy.data.collections[collection_name]
    montadas = [n[:-1] for n in (only or []) if n.endswith("=")]
    prefijos = tuple(n.rstrip("=") for n in (only or []))
    vistas = [o for o in coleccion.objects if only is None or o.name.startswith(prefijos)]
    for o in coleccion.objects:
        o.hide_render = o not in vistas
    world = bpy.data.worlds.new("Fondo")
    world.color = fondo
    scene.world = world
    azimut, elevacion = (math.radians(v) for v in VIEWS[vista])
    cam.rotation_euler = (math.radians(90) - elevacion, 0, math.radians(180) - azimut)
    bpy.context.view_layer.update()
    giro = cam.matrix_world.to_3x3()
    derecha, arriba, atras = giro @ Vector((1, 0, 0)), giro @ Vector((0, 1, 0)), giro @ Vector((0, 0, 1))
    # Las piezas pedidas, en fila; las de un prefijo acabado en «=», montadas en el mismo sitio.
    plano = Vector((derecha.x, derecha.y, 0.0)).normalized()
    cursor, grupos = 0.0, {}
    for o in vistas:
        base = next((n for n in montadas if o.name.startswith(n)), o.name)
        if base not in grupos:
            miembros = [m for m in vistas if m.name.startswith(base)] if base in montadas else [o]
            radio = max((max(abs(v.co.x), abs(v.co.y)) for m in miembros for v in m.data.vertices), default=0.5)
            cursor += radio
            grupos[base] = plano * cursor
            cursor += radio + 0.6
        o.location = grupos[base]
    bpy.context.view_layer.update()
    esquinas = [o.matrix_world @ Vector(c) for o in vistas for c in o.bound_box]
    if agua:
        # Lámina de agua translúcida a ras de y = 0 (z = 0 en Blender), bajo todas las piezas de la vista.
        xs, ys = [c.x for c in esquinas], [c.y for c in esquinas]
        malla = bpy.data.meshes.new("_agua")
        m = 1.2
        malla.from_pydata([(min(xs) - m, min(ys) - m, 0.0), (max(xs) + m, min(ys) - m, 0.0), (max(xs) + m, max(ys) + m, 0.0), (min(xs) - m, max(ys) + m, 0.0)],
                          [], [(0, 1, 2, 3)])
        material = bpy.data.materials.new("_agua")
        material.diffuse_color = (0.05, 0.42, 0.42, 0.72)
        malla.materials.append(material)
        scene.collection.objects.link(bpy.data.objects.new("_agua", malla))
        # Lo sumergido no cuenta para el encuadre.
        esquinas = [Vector((c.x, c.y, max(c.z, -0.25))) for c in esquinas]
    centro = sum(esquinas, Vector()) / max(len(esquinas), 1)
    us = [(c - centro).dot(derecha) for c in esquinas]
    vs = [(c - centro).dot(arriba) for c in esquinas]
    cam.location = centro + derecha * ((min(us) + max(us)) / 2) + arriba * ((min(vs) + max(vs)) / 2) + atras * 150
    cam_data.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * 1800 / 1100, 0.5) * 1.1
    cam_data.clip_end = 500
    scene.render.filepath = preview
    bpy.ops.render.render(write_still=True)
