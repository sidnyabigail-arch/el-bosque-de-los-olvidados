"""Kit «casas» de la Aldea Sumergida (El bosque de los olvidados, C07): las once casas del §4.1 del plano.

    ~/blender/blender --background --factory-startup --python Art/scripts/sumergida_casas.py -- \
        Art/AldeaSumergida/casas_v1.blend Art/AldeaSumergida/fbx/Sumergida_Casas.fbx \
        Art/AldeaSumergida/vistas/<pieza>_<vista>.png "<Prefijo>" <vista>

Variables de entorno para trabajar una casa sin tocar el FBX de todas (dando otras rutas de .blend y .fbx):
    CASAS_SOLO=Casa_Sur           construye solo esas piezas (separadas por comas)
    CASAS_PINTURA=Casa_Sur        saca además <pieza>_pintura.png: la casa en su SITIO vista con la cámara de la pintura
    CASAS_ALFA=1                  y <pieza>_alfa.png, sin fondo, para superponerla al recorte de la pintura
    CASAS_JUNTAS=1                todas las casas en una sola imagen de la pintura entera (casas_pintura.png)
    CASAS_PINTURA_DIR=<carpeta>   dónde dejar esas imágenes (por defecto, Art/AldeaSumergida/vistas)

Convenciones (las de sumergida_base.py): coordenadas de Unity, metros, agua en y = 0, origen en el centro de la
planta a ras de agua (la cabaña, en su suelo), frente (un alero) hacia −z y cumbrera a lo largo de x. Lo
hundido baja hasta y = −1,5. Sin UV.

**SITIO** (más abajo) es la tabla de encaje de las casas, copiada en el constructor de Unity (`BuildSumergidaBlockout`)
y en el §2 del plano; si se vuelve a medir una casa, se cambia en los tres sitios: píxel de la pintura donde cae el
origen de cada casa, altura de ese origen y giro. Cada casa se midió en la pintura con rejilla de 10 px y se
ajustó, con la cámara de la pintura (§1 del plano), hasta que su silueta cae sobre la pintada. De ahí salieron
tres cosas que el plano no decía:
- En la pintura cada casa enseña un hastial y un alero; con la cumbrera a lo largo de x, el giro que lo
  reproduce no es siempre el del §2 (en Central, Chimenea, Este y las Bajas cambia hasta de signo).
- El píxel del §2 era el centro de lo que se ve de la casa, no el de su planta a ras de agua: el de SITIO queda
  entre 15 y 55 px más abajo.
- Las casas pintadas son mucho más pequeñas que las del catálogo (plantas de 1,1 a 3,6 m) y varias tienen el
  hastial más ancho que el largo de la cumbrera. Están hechas con las proporciones de la pintura.
La pintura no es una proyección exacta (dibuja los hastiales casi de frente y los largos en fuga): el ajuste
deja entre 2 y 14 px de error según la casa; cada docstring dice sus medidas.

Al exportar se imprimen, además de `[medidas]`, los puntos de `[encaje]`: cristal de cada farol, centro de cada
ventana encendida (con hacia dónde mira) y boca de cada chimenea, en coordenadas de la pieza.

Lo que aquí se añade a la base, porque el prototipo se quedaba corto frente a la pintura:
- `faldon2`: tejas gordas de labio redondeado y lomo combado, sobre un faldón que no es plano (alero vencido,
  cumbrera en silla), con tejas resbaladas, zonas de teja vieja, vetas de musgo y huecos para lo que lo cruza.
- `caballete2` (tejas de medio cañón grandes), `tabla_borde`, `canecillos` (cabezas de viga bajo el alero),
  `tejado2` (dos aguas, también asimétrico, con tronco de cumbrera), `tejado_cruzado` y `buhardilla2`.
- `chimenea2`: sillares uno a uno en molinete, con corona y boca. `muro_sillares`: mampostería vista.
- `arco2` (dovelas con clave), `ventana2` (cerco grueso), `madero`/`riostra`/`viga`/`pilote` (entramado y pilotes).
- `mancha_musgo`/`cojin`/`fleco` (musgo que rebosa), `hiedra`, `flores`, `farol`.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sumergida_base import *  # noqa: E402,F401,F403

# Claves nuevas (color de vista previa, lineal). Hay que darlas de alta en la tabla de Unity.
MATERIALS.update({
    "TejaVieja": (0.40, 0.31, 0.30),     # teja desteñida, gris rosado: caballetes y bordes viejos. Una cara, no brilla
    "HumoAldea": (0.80, 0.82, 0.84),     # humo de la chimenea de la cabaña (pieza aparte). Dos caras, no brilla
})

SOLO = [n for n in os.environ.get("CASAS_SOLO", "").split(",") if n]

# Puntos de encaje que el constructor necesita (luces, halos, humo): (pieza, qué es, punto, hacia dónde mira).
# Los apuntan `ventana2`, `farol` y `chimenea2` al dibujar, en coordenadas de la pieza; se imprimen al exportar.
ENCAJE = []


def _apunta(p, que, punto, fuera=None):
    q = p.T(punto)
    d = None
    if fuera is not None:
        r = p.T((punto[0] + fuera[0], punto[1] + fuera[1], punto[2] + fuera[2]))
        d = tuple(round(r[i] - q[i], 2) for i in range(3))
    ENCAJE.append((p.name, que, tuple(round(v, 2) for v in q), d))

CABALLETE = ("TejaRoja", "TejaRoja", "TejaOscura", "TejaClara", "TejaRoja")
PIEDRAS = ("PiedraAldea", "PiedraAldeaClara")


# ================================================================ Utilidades


def _poli(puntos):
    """Largo de una polilínea y función `en(t)` que da el punto a la fracción t (0–1) de su recorrido."""
    P = [Vector(q) for q in puntos]
    tramos = [(P[i + 1] - P[i]).length for i in range(len(P) - 1)]
    total = sum(tramos) or 1.0

    def en(t):
        s = min(max(t, 0.0), 1.0) * total
        for i, largo in enumerate(tramos):
            if s <= largo or i == len(tramos) - 1:
                return P[i].lerp(P[i + 1], s / largo if largo > 1e-9 else 0.0)
            s -= largo
        return P[-1]

    return total, en


def viga(p, a, b, ancho, canto, mat, arriba=(0.0, 1.0, 0.0), sesgo=0.0, semilla=0):
    """Madero recto de `a` a `b` (x, y, z) con sección ancho × canto; el canto va en el plano del eje y `arriba`.
    Con `sesgo`, las puntas van cortadas torcidas (tablones sueltos, puntales, vigas caídas)."""
    a, b = Vector(a), Vector(b)
    eje = (b - a).normalized()
    lado = eje.cross(Vector(arriba))
    if lado.length < 1e-4:
        lado = eje.cross(Vector((1.0, 0.0, 0.0)))
    lado.normalize()
    alto = lado.cross(eje).normalized()
    rng = random.Random(semilla * 71 + 3)
    pts = []
    for q in (a, b):
        for sl in (-1, 1):
            for sa in (-1, 1):
                pts.append(tuple(q + lado * (sl * ancho / 2) + alto * (sa * canto / 2) + eje * (rng.uniform(-sesgo, sesgo) if sesgo else 0.0)))
    p.hull(pts, mat)


def poste(p, x, z, y0, y1, lado=0.2, mat="EntramadoAldea", fondo=None):
    """Pie derecho o pilote cuadrado, vertical, con centro en (x, z)."""
    h, f = lado / 2, (fondo or lado) / 2
    p.box(x - h, x + h, y0, y1, z - f, z + f, mat)


def pilote(p, x, z, y1, semilla, lado=0.2, hondo=1.5, mat="MaderaAldeaOscura"):
    """Pilote que baja al agua: algo torcido y más fino abajo."""
    rng = random.Random(semilla * 53 + 5)
    ix, iz = rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)
    pts = []
    for (yy, k, ox, oz) in ((-hondo, 0.82, ix, iz), (y1, 1.0, 0.0, 0.0)):
        h = lado / 2 * k
        pts += [(x + ox + sx * h, yy, z + oz + sz * h) for sx in (-1, 1) for sz in (-1, 1)]
    p.hull(pts, mat)


# ---- en el marco de una pared (`with pared(p, a, b)`): x a lo largo, y arriba, cara vista en z = 0 hacia −z


def madero(p, x0, x1, y0, y1, sale=0.055, mat="EntramadoAldea", dentro=0.03):
    """Viga o pie derecho del entramado: sobresale `sale` del paño."""
    p.box(x0, x1, y0, y1, -sale, dentro, mat)


def riostra(p, a, b, ancho=0.11, sale=0.05, mat="EntramadoAldea"):
    """Madero en diagonal entre dos puntos (x, y) del paño: jabalcones, tornapuntas, aspas."""
    (xa, ya), (xb, yb) = a, b
    largo = math.hypot(xb - xa, yb - ya) or 1.0
    nx, ny = -(yb - ya) / largo * ancho / 2, (xb - xa) / largo * ancho / 2
    p.hull([(x + s * nx, y + s * ny, z) for (x, y) in (a, b) for s in (-1, 1) for z in (-sale, 0.02)], mat)


def ventana2(p, x, y, ancho=0.4, alto=0.5, luz=True, marco=0.065, sale=0.065, cruz=True, repisa=True,
             mat_marco="EntramadoAldea", mat_cruz=None):
    """Ventana con centro en (x, y): cristal encendido o apagado, cerco grueso, parteluz en cruz y repisa."""
    w, h = ancho / 2, alto / 2
    p.box(x - w, x + w, y - h, y + h, -0.02, 0.03, "VentanaLuz" if luz else "VentanaOscura")
    if luz:
        _apunta(p, "ventana encendida", (x, y, -0.02), fuera=(0.0, 0.0, -1.0))
    for (xa, xb, ya, yb) in ((x - w - marco, x + w + marco, y + h, y + h + marco), (x - w - marco, x + w + marco, y - h - marco, y - h),
                             (x - w - marco, x - w, y - h, y + h), (x + w, x + w + marco, y - h, y + h)):
        p.box(xa, xb, ya, yb, -sale, 0.02, mat_marco)
    if cruz:
        m = mat_cruz or mat_marco
        p.box(x - 0.017, x + 0.017, y - h, y + h, -0.042, 0.0, m)
        p.box(x - w, x + w, y - 0.017, y + 0.017, -0.042, 0.0, m)
    if repisa:
        p.box(x - w - marco - 0.04, x + w + marco + 0.04, y - h - marco - 0.04, y - h - marco, -sale - 0.05, 0.02, "MaderaAldea")


def sillar(p, x0, x1, y0, y1, sale, mat, bisel=0.024, dentro=0.0):
    """Piedra vista del paño: la cara de fuera, más pequeña que el asiento, deja la junta en V."""
    b = min(bisel, (x1 - x0) * 0.3, (y1 - y0) * 0.3)
    p.hull([(x0, y0, dentro), (x1, y0, dentro), (x1, y1, dentro), (x0, y1, dentro),
            (x0 + b, y0 + b, -sale), (x1 - b, y0 + b, -sale), (x1 - b, y1 - b, -sale), (x0 + b, y1 - b, -sale)], mat)


def muro_sillares(p, largo, y0, y1, semilla, huecos=(), techo=None, hilada=0.24, piedra=0.4, sale=0.04, esquinas=(True, True),
                  claras=0.4, fondo=True, x0=0.0):
    """Paño de mampostería vista entre y0 e y1 (y de x0 a `largo`): lámina oscura (las juntas) y piedras sueltas
    por hiladas a matajunta, cada una con su ancho, su vuelo y su tono; cadenas largo-corto en las esquinas.
    `huecos` = [(xa, xb, ya, yb)] que las piedras esquivan; `techo(x)` = altura hasta la que llega el paño en x
    (hastiales). El cuerpo del muro lo pone quien llama; esto es solo su cara."""
    rng = random.Random(semilla * 331 + 3)
    if fondo:
        paso = 0.3 if techo else largo - x0
        x = x0
        while x < largo - 1e-6:
            xb = min(x + paso, largo)
            tope = y1 if techo is None else min(y1, min(techo(x), techo(xb)) - 0.02)
            if tope - y0 > 0.03:
                p.box(x, xb, y0, tope, -0.012, 0.01, "PiedraAldeaOscura")
            x = xb
    y, j = y0, 0
    while y < y1 - 0.07:
        hc = hilada * rng.uniform(0.82, 1.18)
        if y1 - (y + hc) < 0.1:
            hc = y1 - y
        wl = (0.5 if j % 2 == 0 else 0.3) if esquinas[0] else 0.0
        wr = (0.3 if j % 2 == 0 else 0.5) if esquinas[1] else 0.0
        medio = largo - x0 - wl - wr
        n = max(1, round(medio / piedra))
        pesos = [rng.uniform(0.65, 1.35) for _ in range(n)]
        suma = sum(pesos)
        cortes, x = [], x0 + wl
        if wl:
            cortes.append((x0, x0 + wl, True))
        for w in pesos:
            cortes.append((x, x + medio * w / suma, False))
            x += medio * w / suma
        if wr:
            cortes.append((largo - wr, largo, True))
        for (xa, xb, esquina) in cortes:
            trozos = [(xa, xb)]
            for (ha, hb, hy0, hy1) in huecos:
                if y + hc * 0.3 < hy1 and y + hc * 0.7 > hy0:
                    nuevos = []
                    for (a, b) in trozos:
                        if b <= ha or a >= hb:
                            nuevos.append((a, b))
                        else:
                            if ha - a > 0.09:
                                nuevos.append((a, ha))
                            if b - hb > 0.09:
                                nuevos.append((hb, b))
                    trozos = nuevos
            for (a, b) in trozos:
                yt = y + hc
                if techo is not None:
                    lim = min(techo(a), techo(b)) - 0.03
                    if lim - y < 0.09:
                        continue
                    yt = min(yt, lim)
                mat = "PiedraAldeaClara" if rng.random() < (0.7 if esquina else claras) else "PiedraAldea"
                s = sale * (rng.uniform(1.1, 1.6) if esquina else rng.uniform(0.5, 1.2))
                g = 0.009
                sillar(p, a + g, b - g, y + g, yt - g, 0.014 + s, mat)
        y += hc
        j += 1


def arco2(p, x, y0, ancho, alto, semilla, fondo=0.3, dovelas=7, canto=0.17, sale=0.07):
    """Hueco en arco de medio punto con el pie en y0 y la clave a y0 + alto: fondo oscuro, dovelas sueltas (la
    clave, más alta y más salida) y jambas. Devuelve el hueco (xa, xb, ya, yb) para `muro_sillares`."""
    rng = random.Random(semilla * 211 + 7)
    w = ancho / 2
    recta = max(0.0, alto - w)
    cy = y0 + recta
    borde = [(x - w, y0), (x + w, y0)] + [(x + w * math.cos(math.radians(a)), cy + w * math.sin(math.radians(a))) for a in range(0, 181, 20)]
    p.hull([(bx, by, -0.016) for (bx, by) in borde] + [(bx, by, fondo) for (bx, by) in borde], "PiedraAldeaOscura")
    for k in range(dovelas):
        a0 = math.radians(180.0 * k / dovelas + 1.5)
        a1 = math.radians(180.0 * (k + 1) / dovelas - 1.5)
        clave = k == dovelas // 2
        r1 = w + canto * (1.25 if clave else rng.uniform(0.9, 1.08))
        s = sale * (1.35 if clave else rng.uniform(0.8, 1.1))
        b = 0.012
        p.hull([(x + r * math.cos(t), cy + r * math.sin(t), 0.0) for t in (a0, a1) for r in (w + 0.004, r1)]
               + [(x + r * math.cos(t), cy + r * math.sin(t), -s) for t in (a0 + 0.03, a1 - 0.03) for r in (w + 0.004 + b, r1 - b)],
               "PiedraAldeaClara" if (clave or rng.random() < 0.6) else "PiedraAldea")
    if recta > 0.06:
        for sgn in (-1, 1):
            xa, xb = (x - w - canto, x - w - 0.004) if sgn < 0 else (x + w + 0.004, x + w + canto)
            sillar(p, xa, xb, y0, cy - 0.008, sale * 0.85, "PiedraAldeaClara" if rng.random() < 0.6 else "PiedraAldea")
    return (x - w - canto - 0.02, x + w + canto + 0.02, y0 - 0.05, cy + w + canto + 0.02)


# ================================================================ Tejados


class Faldon:
    """Superficie de un faldón: `punto(u, v)` con u a lo largo del alero (0–1) y v del alero (0) a la cumbrera
    (1). No es plana: el alero se vence en el centro (`comba`), la cumbrera hace silla (`comba_cumbre`) y todo
    ondula un poco, como un tablero viejo."""

    def __init__(self, e0, e1, r0, r1, comba=0.0, comba_cumbre=0.0, semilla=0, onda=0.012):
        self.e0, self.e1, self.r0, self.r1 = (Vector(v) for v in (e0, e1, r0, r1))
        n = (self.e1 - self.e0).cross(self.r0 - self.e0)
        if n.length < 1e-9:
            n = (self.e1 - self.e0).cross(self.r1 - self.e0)
        if n.y < 0.0:
            n = -n
        self.n = n.normalized()
        self.largo = ((self.r0 - self.e0).length + (self.r1 - self.e1).length) / 2.0
        self.ancho = ((self.e1 - self.e0).length + (self.r1 - self.r0).length) / 2.0
        self.comba, self.comba_cumbre, self.semilla, self.onda = comba, comba_cumbre, semilla, onda

    def punto(self, u, v):
        q = self.e0.lerp(self.e1, u).lerp(self.r0.lerp(self.r1, u), v)
        s = math.sin(math.pi * min(max(u, 0.0), 1.0))
        vv = min(max(v, 0.0), 1.0)
        baja = self.comba * s * (1.0 - vv) ** 2 + self.comba_cumbre * s * vv ** 2
        if self.onda:
            baja += self.onda * noise.noise(Vector((u * self.ancho * 0.9 + self.semilla * 2.3, v * self.largo * 0.9, self.semilla * 0.7)))
        return q - ARRIBA * baja


def _teja(p, f, ua, ub, vlo, vhi, alza, grueso, mat, redonda):
    """Una teja: losa en cuña con el labio de abajo grueso. `redonda`: esquinas del labio matadas y lomo combado."""
    n = f.n
    a, b, c, d = f.punto(ua, vlo), f.punto(ub, vlo), f.punto(ub, vhi), f.punto(ua, vhi)
    arr = 0.006
    if not redonda:
        pts = [a + n * alza, b + n * alza, c + n * arr, d + n * arr,
               a + n * (alza + grueso), b + n * (alza + grueso), c + n * (arr + grueso * 0.5), d + n * (arr + grueso * 0.5)]
    else:
        ab = b - a
        lomo = grueso * 0.3
        pts = [a + ab * 0.09 + n * alza, b - ab * 0.09 + n * alza, c + n * arr, d + n * arr,
               a + (d - a) * 0.13 + n * (alza + grueso * 0.8), b + (c - b) * 0.13 + n * (alza + grueso * 0.8),
               a + ab * 0.15 + n * (alza + grueso), b - ab * 0.15 + n * (alza + grueso),
               a.lerp(b, 0.5) + n * (alza + grueso + lomo),
               c + n * (arr + grueso * 0.5), d + n * (arr + grueso * 0.5), c.lerp(d, 0.5) + n * (arr + grueso * 0.5 + lomo * 0.6)]
    p.hull([tuple(q) for q in pts], mat)


def faldon2(p, f, semilla, fila=0.30, teja=0.32, grueso=0.07, musgo=0.07, redonda=True, omite=None, viejas=(), faltan=0.012,
            sueltas=2, tablero=True, mats=TEJAS, vetas=()):
    """Tejas sueltas sobre el faldón `f`, en hiladas a matajunta. Cada teja tiene su ancho, su vuelo y su color.
    `musgo`: parte de tejas verdosas, en vetas que bajan por la pendiente, más cerca del alero. `vetas` =
    [(u, v0, v1, ancho en metros)]: vetas de musgo puestas a mano donde las tiene la pintura. `viejas` =
    [(u0, u1, v0, v1, parte)]: zonas de teja desteñida. `faltan`: parte de tejas que faltan (se ve el tablero).
    `sueltas`: cuántas han resbalado. `omite(q)`: dice si el punto q queda bajo otra cosa (buhardilla, chimenea,
    otro tejado)."""
    rng = random.Random(semilla * 7919 + 17)
    n = f.n
    filas = max(2, round(f.largo / fila))
    if tablero:
        # Tablero oscuro bajo las tejas, con la misma comba: por las juntas y los huecos se ve sombra, no el cielo.
        nu, nv = 4, 2
        verts = [tuple(f.punto(i / nu, j / nv) - n * 0.012) for j in range(nv + 1) for i in range(nu + 1)]
        caras = [[j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i] for j in range(nv) for i in range(nu)]
        p.mesh(verts, caras, "TejadoSombra", double=True)
    cuales = []
    for j in range(filas):
        v0, v1 = j / filas, (j + 1) / filas
        ancho = (f.punto(1.0, (v0 + v1) / 2) - f.punto(0.0, (v0 + v1) / 2)).length
        cols = max(1, round(ancho / teja))
        medio = 0.5 if j % 2 else 0.0
        for i in range(-1 if medio else 0, cols):
            ua, ub = max((i + medio) / cols, 0.0), min((i + 1 + medio) / cols, 1.0)
            if ub - ua < 0.2 / cols:
                continue
            cuales.append((j, v0, v1, ua, ub, ancho))
    resbalan = set(rng.sample(range(len(cuales)), min(sueltas, len(cuales)))) if sueltas else set()
    for k, (j, v0, v1, ua, ub, ancho) in enumerate(cuales):
        um, vm = (ua + ub) / 2, (v0 + v1) / 2
        centro = f.punto(um, vm)
        # El azar se consume siempre igual, se dibuje o no la teja: quitar una no cambia las demás.
        junta = rng.uniform(0.004, 0.011) / ancho
        vlo = v0 - 0.30 / filas - rng.uniform(0.0, 0.035) / f.largo
        alza = 0.058 + rng.uniform(0.0, 0.014)
        tono = rng.choice(mats)
        falta = rng.random() < faltan and 0 < j < filas - 1
        vieja = rng.random()
        veta = rng.random()
        if omite is not None and omite(centro):
            continue
        if falta:
            continue
        mancha = noise.noise(Vector((um * ancho * 1.15 + semilla * 3.1, v0 * f.largo * 0.3 + semilla * 1.7, 0.0)))
        mat = "TejaMusgo" if mancha > 0.62 - musgo * (3.2 - 2.0 * v0) else tono
        for (u0, u1, w0, w1, parte) in viejas:
            if u0 <= um <= u1 and w0 <= vm <= w1 and vieja < parte:
                mat = "TejaVieja"
        for (uv, w0, w1, anc) in vetas:
            if abs(um - uv) * ancho < anc / 2 + 0.1 * veta and w0 <= vm <= w1 and veta < 0.85:
                mat = "TejaMusgo"
        baja = 0.0
        if k in resbalan and j > 0:
            baja = rng.uniform(0.25, 0.55) / filas
        _teja(p, f, ua + junta, ub - junta, vlo - baja, v1 - baja, alza + (0.02 if baja else 0.0), grueso, mat, redonda)


def caballete2(p, puntos, semilla, pieza=0.4, radio=0.135, mats=CABALLETE, viejas=None, fin=1.15):
    """Caballete de tejas de medio cañón a lo largo de la cumbrera (polilínea): cada pieza es medio tronco de
    cono que monta sobre la siguiente, algo torcida. `viejas` = (t0, t1): tramo de piezas desteñidas. La última
    de cada punta es más gorda (`fin`): es la que se ve de frente en el hastial."""
    rng = random.Random(semilla * 613 + 5)
    largo, en = _poli(puntos)
    cuantas = max(1, round(largo / pieza))
    for i in range(cuantas):
        t0, t1 = i / cuantas, (i + 1) / cuantas
        a, b = en(t0), en(t1)
        eje = (b - a).normalized()
        a, b = a - eje * 0.015, b + eje * 0.035
        lado = eje.cross(ARRIBA).normalized()
        alto = lado.cross(eje).normalized()
        if alto.y < 0.0:
            alto = -alto
        sube = rng.uniform(-0.01, 0.014)
        tuerce = rng.uniform(-0.02, 0.02)
        k = fin if i in (0, cuantas - 1) else 1.0
        pts = []
        for (q, r, giro) in ((a, radio * 0.9 * k, -tuerce), (b, radio * 1.1 * k, tuerce)):
            for fi in (-108, -66, -30, 0, 30, 66, 108):
                ang = math.radians(fi)
                pts.append(tuple(q + lado * (r * math.sin(ang) + giro) + alto * (r * math.cos(ang) - r * 0.32 + sube)))
        if viejas and viejas[0] <= (t0 + t1) / 2 <= viejas[1]:
            mat = "TejaVieja" if rng.random() < 0.85 else "TejaOscura"
        else:
            mat = rng.choice(mats)
        p.hull(pts, mat)


def tabla_borde(p, x, za, ya, zb, yb, grueso=0.09, canto=0.19, mat="MaderaAldeaOscura"):
    """Madero bajo el borde del tejado en un hastial (plano x): del alero (za, ya) a la cumbrera (zb, yb)."""
    dz, dy = zb - za, yb - ya
    largo = math.hypot(dz, dy) or 1.0
    nz, ny = -dy / largo, dz / largo
    if ny < 0.0:
        nz, ny = -nz, -ny
    pts = []
    for (z, y) in ((za, ya), (zb, yb)):
        for k in (0.014, 0.014 + canto):
            for sx in (-1, 1):
                pts.append((x + sx * grueso / 2, y - ny * k, z - nz * k))
    p.hull(pts, mat)


def canecillos(p, xs, z_muro, alero, pend, vuelo, sentido=-1, seccion=(0.075, 0.09), mat="EntramadoAldea"):
    """Cabezas de viga bajo el alero: salen del muro (z = z_muro) siguiendo la pendiente hasta casi el borde."""
    for x in xs:
        a = (x, alero - 0.08 + pend * 0.04, z_muro - sentido * 0.04)
        b = (x, alero - 0.08 - pend * (vuelo - 0.07), z_muro + sentido * (vuelo - 0.07))
        viga(p, a, b, seccion[0], seccion[1], mat)


def tejado2(p, x0, x1, z0, z1, alero, cumbre, semilla, zc=None, alero_t=None, vuelo=0.28, vuelo_t=None, vuelo_h=(0.24, 0.24),
            teja=0.32, fila=0.30, musgo=0.07, comba=0.035, comba_cumbre=0.03, omite=None, omite_t=None, viejas=(), viejas_t=(),
            caballete=CABALLETE, caballete_viejo=None, redonda_t=False, teja_t=None, fila_t=None, tablas=(True, True),
            troncos=(True, True), cabezas=True, faltan=0.012, pieza=0.4, radio=0.135, tramo_caballete=(0.0, 1.0), vetas=(), vetas_t=(),
            sueltas=2):
    """Tejado a dos aguas con la cumbrera a lo largo de x. El plano de las tejas pasa por (z0, alero) y
    (zc, cumbre) en el frente y por (z1, alero_t) en la trasera: con `zc` y `alero_t` distintos de los de
    simetría sale un tejado de faldón largo. Vuela `vuelo` más allá de los muros de alero y `vuelo_h` (izquierda,
    derecha) más allá de los hastiales. Pone faldones, caballete, tablas de borde, tronco de cumbrera asomando
    en cada hastial y cabezas de viga en el alero del frente. Devuelve lo necesario para colgarle cosas."""
    zc = (z0 + z1) / 2.0 if zc is None else zc
    alero_t = alero if alero_t is None else alero_t
    vuelo_t = vuelo if vuelo_t is None else vuelo_t
    pf = (cumbre - alero) / (zc - z0)
    pt = (cumbre - alero_t) / (z1 - zc)
    xa, xb = x0 - vuelo_h[0], x1 + vuelo_h[1]
    ff = Faldon((xa, alero - pf * vuelo, z0 - vuelo), (xb, alero - pf * vuelo, z0 - vuelo), (xa, cumbre, zc), (xb, cumbre, zc),
                comba=comba, comba_cumbre=comba_cumbre, semilla=semilla)
    ft = Faldon((xb, alero_t - pt * vuelo_t, z1 + vuelo_t), (xa, alero_t - pt * vuelo_t, z1 + vuelo_t), (xb, cumbre, zc), (xa, cumbre, zc),
                comba=comba, comba_cumbre=comba_cumbre, semilla=semilla + 1)
    faldon2(p, ff, semilla, fila=fila, teja=teja, musgo=musgo, omite=omite, viejas=viejas, faltan=faltan, vetas=vetas, sueltas=sueltas)
    faldon2(p, ft, semilla + 1, fila=fila_t or fila, teja=teja_t or teja, musgo=musgo, omite=omite_t, viejas=viejas_t,
            redonda=redonda_t, faltan=faltan, vetas=vetas_t, sueltas=sueltas)
    t0, t1 = tramo_caballete
    pts = [tuple(ff.punto(t0 + (t1 - t0) * i / 8, 1.0) + ARRIBA * 0.085) for i in range(9)]
    caballete2(p, pts, semilla, pieza=pieza, radio=radio, mats=caballete, viejas=caballete_viejo)
    for k, x in enumerate((xa + 0.05, xb - 0.05)):
        if tablas[k]:
            tabla_borde(p, x, z0 - vuelo + 0.03, alero - pf * (vuelo - 0.03), zc, cumbre)
            tabla_borde(p, x, z1 + vuelo_t - 0.03, alero_t - pt * (vuelo_t - 0.03), zc, cumbre)
        if troncos[k]:
            # Tronco de la cumbrera: su cabeza redonda asoma bajo la última teja del caballete.
            xm, xf = (xa - 0.05, x0 + 0.05) if k == 0 else (x1 - 0.05, xb + 0.05)
            p.frustum((xm, cumbre - 0.19, zc), (1.0, 0.0, 0.0), 0.08, 0.08, xf - xm, 8, "MaderaAldea", smooth=True)
    if cabezas:
        n = max(2, round((x1 - x0) / 0.5))
        canecillos(p, [x0 + 0.12 + (x1 - x0 - 0.24) * i / n for i in range(n + 1)], z0, alero, pf, vuelo)
    return {"ff": ff, "ft": ft, "pf": pf, "pt": pt, "xa": xa, "xb": xb, "zc": zc, "z0": z0, "z1": z1, "alero": alero,
            "alero_t": alero_t, "cumbre": cumbre, "vuelo": vuelo, "vuelo_t": vuelo_t,
            "yf": lambda z: alero + pf * (z - z0), "yt": lambda z: alero_t + pt * (z1 - z)}


def cuerpo_hastial(p, x0, x1, z0, z1, alero, cumbre, zc=None, alero_t=None, mat="YesoAldea", baja=0.05, z_fin=None):
    """Relleno bajo el tejado, de hastial a hastial: prisma triangular que apoya en el cuerpo de la casa (cuya tapa
    está a `alero − baja`) y queda algo por debajo del plano de las tejas. No baja por las paredes: así su cara
    no coincide con la del muro. En un tejado asimétrico, `z_fin` es donde la tapa plana del cuerpo deja de serlo."""
    zc = (z0 + z1) / 2.0 if zc is None else zc
    zb = z1 if z_fin is None else z_fin
    yb = (alero if (alero_t is None or z_fin is not None) else alero_t) - baja
    p.hull([(x, y, z) for x in (x0, x1) for (y, z) in ((alero - baja, z0), (yb, zb), (cumbre - baja - 0.03, zc))], mat)


def tejado_cruzado(p, x, zf, ye, yr, w, base, semilla, vuelo=0.2, vuelo_l=0.12, teja=0.3, fila=0.28, musgo=0.05, radio=0.11,
                   pieza=0.34, viejas=(), tablas=True, tronco=True, caballete_viejo=None, vetas=(), z_tope=None):
    """Tejadillo a dos aguas perpendicular a un faldón que sube hacia +z: buhardillas y hastiales cruzados.
    Su cumbrera va a lo largo de z en x, a la altura `yr`; sus aleros, a `ye`, a ±w de la cumbrera; el frente
    queda en z = zf (y vuela `vuelo` hacia −z). `base` = (z0, y0, pendiente) es el faldón grande: pasa por
    (z0, y0) y sube `pendiente` por metro hacia +z. Cada faldón del tejadillo es un rectángulo entero y sus tejas
    mueren donde se hunden en el grande (limahoya). Devuelve (faldones, omite): `omite(q)` dice qué tejas del
    faldón grande quedan debajo."""
    bz, by, bp = base

    def y_grande(z):
        return by + bp * (z - bz)

    pd = (yr - ye) / w
    z_fin = bz + (yr + 0.1 - by) / bp
    if z_tope is not None:
        z_fin = min(z_fin, z_tope)
    faldones = []
    for s in (-1, 1):
        xe = x + s * (w + vuelo_l)
        yb = ye - pd * vuelo_l
        e0, e1 = (xe, yb, zf - vuelo), (xe, yb, z_fin)
        r0, r1 = (x, yr, zf - vuelo), (x, yr, z_fin)
        f = Faldon(e1, e0, r1, r0, semilla=semilla + (s > 0), onda=0.006) if s > 0 else Faldon(e0, e1, r0, r1, semilla=semilla, onda=0.006)
        faldon2(p, f, semilla + (s > 0), fila=fila, teja=teja, musgo=musgo, faltan=0.0, sueltas=0, viejas=viejas, vetas=vetas,
                omite=lambda q: q.y < y_grande(q.z) - 0.02, tablero=False)
        # Tablero solo hasta la limahoya: más allá asomaría por debajo del faldón grande.
        za = bz + (yb - by) / bp
        p.mesh([(xe, yb - 0.01, zf - vuelo), (xe, yb - 0.01, za), (x, yr - 0.01, z_fin - 0.1 / bp), (x, yr - 0.01, zf - vuelo)], [[0, 1, 2, 3]],
               "TejadoSombra", double=True)
        faldones.append(f)
        if tablas:
            # Tabla de borde del frente, bajo las tejas.
            q0, q1 = Vector((xe - s * 0.03, yb, zf - vuelo + 0.045)), Vector((x, yr, zf - vuelo + 0.045))
            pts = []
            for q in (q0, q1):
                for k in (0.012, 0.13):
                    for dz in (-0.035, 0.035):
                        pts.append(tuple(q - ARRIBA * k + Vector((0.0, 0.0, dz))))
            p.hull(pts, "MaderaAldeaOscura")
    caballete2(p, [(x, yr + 0.07, zf - vuelo - 0.02), (x, yr + 0.07, z_fin - 0.08 / bp)], semilla, pieza=pieza, radio=radio, viejas=caballete_viejo)
    if tronco:
        p.frustum((x, yr - 0.16, zf - vuelo - 0.03), (0.0, 0.0, 1.0), 0.06, 0.06, vuelo + 0.08, 8, "MaderaAldea", smooth=True)

    def omite(q):
        return (zf + 0.05 < q.z and abs(q.x - x) < w + vuelo_l and yr - pd * abs(q.x - x) > y_grande(q.z) + 0.13)

    return faldones, omite


def buhardilla2(p, x, zf, base, semilla, ancho=0.5, alto=0.36, cumbre=0.24, luz=True, vuelo=0.14, vuelo_l=0.14, marco_claro=False,
                teja=0.26, fila=0.24, cerco="EntramadoAldea"):
    """Buhardilla sobre un faldón que sube hacia +z (`base` = (z0, y0, pendiente), como en `tejado_cruzado`): su
    frente está en z = zf. Cuerpo de yeso con cerco de madera, ventana, hastialillo y tejadillo propio de tejas.
    Devuelve `omite(q)` para quitar del faldón grande las tejas que quedan debajo."""
    bz, by, bp = base
    w = ancho / 2
    yf = by + bp * (zf - bz)
    yb, ye, ya = yf - 0.05, yf + alto, yf + alto + cumbre

    def z_de(y):
        return bz + (y - by) / bp

    # Cuerpo: el pentágono del frente y sus puntos llevados en horizontal hasta el faldón.
    p.hull([(x - w, yb, zf), (x + w, yb, zf), (x - w, ye, zf), (x + w, ye, zf), (x, ya, zf),
            (x - w, ye, z_de(ye)), (x + w, ye, z_de(ye)), (x, ya, z_de(ya)), (x - w, yb, zf + 0.1), (x + w, yb, zf + 0.1)], "YesoAldea")
    with pared(p, (x - w, zf), (x + w, zf)):
        madero(p, -0.01, 0.07, yb, ye, sale=0.04, mat=cerco)
        madero(p, ancho - 0.07, ancho + 0.01, yb, ye, sale=0.04, mat=cerco)
        madero(p, -0.01, ancho + 0.01, ye - 0.06, ye, sale=0.045, mat=cerco)
        madero(p, -0.03, ancho + 0.03, yb, yb + 0.07, sale=0.06, mat="MaderaAldea" if cerco == "EntramadoAldea" else cerco)
        p.hull([(xx, yy, zz) for (xx, yy) in ((0.0, ye), (ancho, ye), (w, ya)) for zz in (-0.02, 0.02)], "MaderaAldeaOscura")
        ventana2(p, w, yb + 0.07 + (ye - 0.06 - yb - 0.07) / 2, ancho - 0.22, ye - yb - 0.23, luz=luz, marco=0.04, sale=0.05, repisa=False,
                 mat_marco="MaderaAldeaClara" if marco_claro else "EntramadoAldea", mat_cruz="MaderaAldeaClara" if marco_claro else None)
    _f, omite = tejado_cruzado(p, x, zf, ye + 0.035, ya + 0.045, w, base, semilla, vuelo=vuelo, vuelo_l=vuelo_l, teja=teja, fila=fila,
                               radio=0.085, pieza=0.26, tronco=False)

    def omite_todo(q):
        return omite(q) or (abs(q.x - x) < w - 0.04 and zf + 0.06 < q.z < z_de(ye) - 0.02)

    return omite_todo


# ================================================================ Piedra suelta: chimeneas


def _piedra(p, xa, xb, ya, yb, za, zb, cara, sale, mat, b=0.016):
    """Sillar de una chimenea: caja con la cara de fuera (`cara`) más pequeña y algo salida."""
    if cara == "-z":
        pts = [(x, y, zb) for x in (xa, xb) for y in (ya, yb)] + [(x, y, za - sale) for x in (xa + b, xb - b) for y in (ya + b, yb - b)]
    elif cara == "+z":
        pts = [(x, y, za) for x in (xa, xb) for y in (ya, yb)] + [(x, y, zb + sale) for x in (xa + b, xb - b) for y in (ya + b, yb - b)]
    elif cara == "-x":
        pts = [(xb, y, z) for z in (za, zb) for y in (ya, yb)] + [(xa - sale, y, z) for z in (za + b, zb - b) for y in (ya + b, yb - b)]
    else:
        pts = [(xa, y, z) for z in (za, zb) for y in (ya, yb)] + [(xb + sale, y, z) for z in (za + b, zb - b) for y in (ya + b, yb - b)]
    p.hull(pts, mat)


def _molinete(h, t, par):
    """Las cuatro piedras de una hilada de chimenea de semilado h: cada una ocupa una cara y hace esquina; en
    las hiladas impares giran al revés, así las juntas alternan largo y corto como en una cadena."""
    if par:
        return [(-h, h - t, -h, -h + t, "-z"), (h - t, h, -h, h - t, "+x"), (-h + t, h, h - t, h, "+z"), (-h, -h + t, -h + t, h, "-x")]
    return [(-h + t, h, -h, -h + t, "-z"), (h - t, h, -h + t, h, "+x"), (-h, h - t, h - t, h, "+z"), (-h, -h + t, -h, h - t, "-x")]


def chimenea2(p, x, z, y0, y1, semilla, lado=0.7, hilada=0.27, desde=None, corona=True, claras=0.55, bisel=0.026):
    """Chimenea de piedra con los sillares marcados: alma oscura (las juntas), hiladas de cuatro piedras en
    molinete —cada hilada con su alto y su reparto—, corona que vuela, remate y boca. Por debajo de `desde` (lo
    hundido) va lisa."""
    rng = random.Random(semilla * 97 + 1)
    h = lado / 2
    desde = y0 if desde is None else max(desde, y0)
    if desde > y0:
        p.box(x - h, x + h, y0, desde, z - h, z + h, "PiedraAldea")
    p.box(x - h + 0.04, x + h - 0.04, desde, y1, z - h + 0.04, z + h - 0.04, "PiedraAldeaOscura")
    filas = max(2, round((y1 - desde) / hilada))
    pesos = [rng.uniform(0.8, 1.25) for _ in range(filas)]
    cotas, acum = [desde], 0.0
    for w_ in pesos:
        acum += w_
        cotas.append(desde + (y1 - desde) * acum / sum(pesos))
    g = 0.009
    for j in range(filas):
        ya, yb = cotas[j], cotas[j + 1]
        t = lado * rng.uniform(0.36, 0.5)
        for (xa, xb, za, zb, cara) in _molinete(h, t, j % 2 == 0):
            _piedra(p, x + xa + g, x + xb - g, ya + g, yb - g, z + za + g, z + zb - g, cara, rng.uniform(-0.004, 0.02),
                    "PiedraAldeaClara" if rng.random() < claras else "PiedraAldea", b=bisel)
    if not corona:
        return y1
    # Corona: hilada que vuela 5 cm, remate algo metido y boca oscura.
    v = 0.05
    for (xa, xb, za, zb, _c) in _molinete(h + v, (lado + 2 * v) * 0.36, True):
        bloque(p, (x + (xa + xb) / 2, y1 + 0.065, z + (za + zb) / 2), (xb - xa - 0.012, 0.13, zb - za - 0.012),
               "PiedraAldeaClara" if rng.random() < 0.7 else "PiedraAldea", bisel=0.028, azar=0.006, semilla=semilla * 7 + int(xa * 50))
    for (xa, xb, za, zb, _c) in _molinete(h + 0.012, lado * 0.3, False):
        bloque(p, (x + (xa + xb) / 2, y1 + 0.21, z + (za + zb) / 2), (xb - xa - 0.012, 0.16, zb - za - 0.012),
               "PiedraAldea" if rng.random() < 0.6 else "PiedraAldeaClara", bisel=0.028, azar=0.006, semilla=semilla * 11 + int(za * 50))
    p.box(x - h * 0.5, x + h * 0.5, y1, y1 + 0.24, z - h * 0.5, z + h * 0.5, "PiedraAldeaOscura")
    _apunta(p, "boca de chimenea", (x, y1 + 0.29, z))
    return y1 + 0.29


# ================================================================ Verde: musgo y hiedra


def cojin(p, centro, n, radio, semilla, alto=0.07, mat="MusgoAldea"):
    """Cojín bajo de musgo sobre una superficie de normal n: cúpula de contorno irregular, algo hundida."""
    rng = random.Random(semilla * 61 + 11)
    c, n = Vector(centro), Vector(n).normalized()
    u = n.orthogonal().normalized()
    w = n.cross(u)
    pts = [tuple(c + n * alto)]
    for i in range(7):
        a = 2.0 * math.pi * (i + rng.uniform(-0.3, 0.3)) / 7
        r = radio * rng.uniform(0.7, 1.15)
        d = u * math.cos(a) + w * math.sin(a)
        pts.append(tuple(c + d * r - n * 0.03))
        pts.append(tuple(c + d * (r * 0.62) + n * (alto * rng.uniform(0.6, 0.9))))
    p.hull(pts, mat, smooth=True)


def mancha_musgo(p, f, u, v, radio, semilla, largo=1.5, alza=0.1, bulto=0.06, puntas=11, mat="MusgoAldea", cuantos=None):
    """Mancha de musgo sobre las tejas del faldón `f`, centrada en (u, v): lámina baja de contorno irregular que
    sigue la comba del tejado, más larga cuesta abajo (`largo` veces su ancho). Los labios de las tejas asoman
    por el borde de la mancha; el centro, más alto, los tapa. De una cara (el musgo se dibuja por las dos)."""
    rng = random.Random(semilla * 29 + 3)
    n = f.n
    ru, rv = radio / f.ancho, radio * largo / f.largo
    verts = [tuple(f.punto(u, v) + n * (alza + bulto))]
    for k in range(puntas):
        a = 2.0 * math.pi * (k + rng.uniform(-0.3, 0.3)) / puntas
        r = rng.uniform(0.6, 1.15)
        cu, cv = math.cos(a), math.sin(a)
        verts.append(tuple(f.punto(u + cu * ru * r * 0.55, v + cv * rv * r * 0.55) + n * (alza + bulto * rng.uniform(0.55, 0.85))))
        verts.append(tuple(f.punto(u + cu * ru * r, v + cv * rv * r) + n * (alza - 0.04)))
    caras = []
    for k in range(puntas):
        a0, a1 = 1 + 2 * k, 1 + 2 * ((k + 1) % puntas)
        caras += [[0, a0, a1], [a0, a0 + 1, a1 + 1, a1]]
    lamina(p, verts, caras, mat, tuple(f.punto(u, v) - n * 0.6), normal_up=0.4)


def fleco(p, puntos, semilla, largo=0.18, ancho=0.06, fuera=(0.0, 0.0, -1.0), mat="MusgoAldea"):
    """Mechones de musgo que cuelgan de una línea (un alero, una viga): triángulos en punta, de una cara."""
    rng = random.Random(semilla * 43 + 9)
    fuera = Vector(fuera)
    for (q, t) in recorre(puntos, ancho * 1.5):
        if rng.random() < 0.2:
            continue
        cae = largo * rng.uniform(0.35, 1.0)
        w = ancho * rng.uniform(0.7, 1.2)
        base = q + t * rng.uniform(-0.02, 0.02)
        verts = [tuple(base - t * w), tuple(base + t * w), tuple(base - ARRIBA * cae + fuera * 0.015)]
        lamina(p, verts, [[0, 1, 2]], mat, tuple(base - fuera * 0.5 + ARRIBA * 0.2), normal_up=0.5)


def _hoja(p, at, normal, punta, tam, mat, luz):
    """Hoja de tres puntas, de una cara, con la normal «de bola» alrededor de `luz`."""
    normal = Vector(normal).normalized()
    punta = Vector(punta)
    punta = punta - normal * punta.dot(normal)
    punta = punta.normalized() if punta.length > 1e-6 else normal.orthogonal().normalized()
    lado = normal.cross(punta)
    at = Vector(at)
    verts = [tuple(at + lado * (u * tam) + punta * ((v - 0.45) * tam)) for (u, v) in TREFOIL] + [tuple(at)]
    k = len(TREFOIL)
    lamina(p, verts, [[k, i, (i + 1) % k] for i in range(k)], mat, luz, normal_up=0.3)


def hiedra(p, puntos, semilla, hojas=14, tam=0.11, ancho=0.1, normal=(0.0, 0.0, -1.0), mats=("HiedraAldea", "HiedraAldea", "HiedraAldeaClara")):
    """Hiedra pegada a un paño a lo largo de una línea (x, y, z): hojas que miran hacia fuera y caen."""
    rng = random.Random(semilla * 37 + 1)
    _largo, en = _poli(puntos)
    nrm = Vector(normal).normalized()
    lado = nrm.cross(ARRIBA).normalized()
    for i in range(hojas):
        q = en((i + rng.random()) / hojas) + lado * rng.uniform(-ancho, ancho) + nrm * rng.uniform(0.02, 0.05)
        punta = (-ARRIBA + lado * rng.uniform(-0.8, 0.8)).normalized()
        mira = (nrm + ARRIBA * rng.uniform(0.1, 0.5) + lado * rng.uniform(-0.3, 0.3)).normalized()
        _hoja(p, q, mira, punta, tam * rng.uniform(0.75, 1.3), rng.choice(mats), tuple(q - nrm * 0.4))


def flores(p, centro, radio, semilla, cuantas=7, alto=0.2, mats=("FlorAmarilla", "FlorNaranja")):
    """Mata de flores: tallos con hoja y una cabeza facetada cada uno."""
    rng = random.Random(semilla * 83 + 2)
    c = Vector(centro)
    for i in range(cuantas):
        a = rng.uniform(0.0, 2.0 * math.pi)
        r = radio * math.sqrt(rng.random())
        pie = c + Vector((r * math.cos(a), 0.0, r * math.sin(a)))
        h = alto * rng.uniform(0.6, 1.15)
        cabeza = pie + Vector((rng.uniform(-0.04, 0.04), h, rng.uniform(-0.04, 0.04)))
        brizna(p, tuple(pie), (math.cos(a), 0.0, math.sin(a)), h * 0.85, 0.05, "Tallo", tuple(c - ARRIBA * 0.3), arco=0.15)
        t = 0.045 * rng.uniform(0.8, 1.25)
        p.hull([tuple(cabeza + Vector(d) * t) for d in ((1, 0, 0), (-1, 0, 0), (0, 0.75, 0), (0, -0.6, 0), (0, 0, 1), (0, 0, -1))], rng.choice(mats))


# ================================================================ Faroles


def farol(p, x, y, z, tam=1.0):
    """Farol colgante con la anilla en (x, y, z): anilla, tejadillo en pirámide, cuatro montantes, vidrios
    encendidos y base. Con tam = 1 mide 0,27 de ancho y 0,43 de alto."""
    a = 0.085 * tam
    v = 0.05 * tam
    p.sweep([(x, y, z), (x, y - 0.08 * tam, z)], [0.016, 0.016], "HierroAldea", segments=5)
    techo = y - 0.07 * tam
    p.hull([(x + sx * (a + v), techo - 0.085 * tam, z + sz * (a + v)) for sx in (-1, 1) for sz in (-1, 1)] + [(x, techo, z)], "HierroAldea")
    arriba, abajo = techo - 0.085 * tam, techo - 0.305 * tam
    p.box(x - a, x + a, abajo, arriba, z - a, z + a, "LuzFarolAldea")
    m = 0.016 * max(tam, 1.0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.box(x + sx * (a + 0.004) - m, x + sx * (a + 0.004) + m, abajo - 0.01, arriba + 0.01, z + sz * (a + 0.004) - m, z + sz * (a + 0.004) + m, "HierroAldea")
    bloque(p, (x, abajo - 0.025 * tam, z), (2 * (a + v * 0.8), 0.05 * tam, 2 * (a + v * 0.8)), "HierroAldea", bisel=0.015)
    _apunta(p, "farol (centro del cristal)", (x, (arriba + abajo) / 2, z))
    return (x, (arriba + abajo) / 2, z)


def brazo_farol(p, pie, punta, mat="EntramadoAldea"):
    """Brazo de madera que sale de la pared (pie) hasta el punto del que cuelga el farol (punta), con jabalcón."""
    pie, punta = Vector(pie), Vector(punta)
    viga(p, pie, punta + (punta - pie).normalized() * 0.06, 0.06, 0.075, mat)
    viga(p, pie - ARRIBA * 0.3, pie.lerp(punta, 0.72) - ARRIBA * 0.03, 0.05, 0.055, mat)


# ================================================================ Las casas


def casa_central():
    """Casa central: entramado sobre pilotes, la más alta del centro de la aldea.

    En la pintura (det-casa-central.jpg) el hastial mira abajo a la izquierda y el alero con la puerta abajo a
    la derecha: con la cumbrera a lo largo de x eso es **vista iso, giro −43°** (el §2 dice +40°). Medida con
    la cámara de la pintura: el cuerpo tiene 2,4 m a lo largo de la cumbrera y 3,2 m de hastial (el catálogo
    dice 5,4 × 3,8), el suelo está a 1,22 m sobre el agua —no hay zócalo de piedra: va sobre pilotes y su puerta
    da a la pasarela alta (1,35)—, el alero a 2,44 y la cumbrera a 3,40.

    Rasgos:
    1. Tejado de tejas gordas, ocho o nueve por hilada y ocho hiladas, con una veta de musgo que baja de la
       cumbrera y tejas verdosas junto al borde izquierdo y en el alero.
    2. Hastial izquierdo: pendolón grueso bajo la punta de la cumbrera, triángulo de arriba en sombra, ventana
       encendida pegada al pendolón, pie derecho, peana, paño de yeso con riostra y viga del suelo.
    3. Viga clara y gruesa a la altura del alero, de la chimenea a media fachada, con la cabeza cortada.
    4. Chimenea de sillares marcados, exenta, pegada a la mitad de atrás del hastial, casi tan alta como la
       cumbrera.
    5. Segunda chimenea en la punta derecha de la cumbrera.
    6. Buhardilla pequeña junto al alero, a la derecha, con tejadillo ancho y ventana apagada de cerco claro.
    7. Frente bajo el alero: jabalcón en la esquina, ventana apagada de cerco claro con repisa mohosa, pie
       derecho, puerta de tablas y farol grande colgado de un brazo.
    8. Sobre pilotes: bajo la viga del suelo solo hay postes y agua.
    9. Cobertizo de tejas con postes detrás de la chimenea, a la izquierda.
    10. Tronco de cumbrera y teja gorda de caballete asomando en el hastial; cabezas de viga bajo el alero.
    """
    p = piece("Casa_Central")
    x0, x1, z0, z1 = -1.2, 1.2, -1.6, 1.6
    suelo, alero, cumbre = 1.22, 2.44, 3.4
    pf = (cumbre - alero) / (0.0 - z0)
    base = (z0, alero, pf)

    def y_tejado(z):
        return alero + pf * (z - z0) if z < 0.0 else alero + pf * (z1 - z)

    # Cuerpo de yeso. El triángulo del hastial izquierdo va metido y oscuro (en la pintura queda en sombra).
    p.box(x0, x1, suelo - 0.2, alero - 0.05, z0, z1, "YesoAldea")
    cuerpo_hastial(p, x0 + 0.16, x1, z0, z1, alero, cumbre)
    p.hull([(x, y, z) for x in (x0 + 0.12, x0 + 0.17) for (y, z) in ((alero - 0.06, z0 + 0.05), (alero - 0.06, z1 - 0.05), (cumbre - 0.1, 0.0))],
           "MaderaAldeaOscura")
    p.hull([(x, y, z) for x in (x0, x0 + 0.17) for (y, z) in ((alero - 0.06, -0.74), (alero - 0.06, z0), (y_tejado(-0.74) - 0.09, -0.74))], "YesoAldea")

    # 6. Buhardilla (antes que el tejado: da los huecos) y 5. segunda chimenea.
    omite_b = buhardilla2(p, 0.36, z0 + 0.15, base, 31, ancho=0.46, alto=0.3, cumbre=0.24, luz=False, marco_claro=True, vuelo=0.16, vuelo_l=0.2)
    cx2, cz2, l2 = 0.85, -0.2, 0.56

    # 1. Tejado.
    tj = tejado2(p, x0, x1, z0, z1, alero, cumbre, 21, vuelo=0.3, vuelo_h=(0.25, 0.25), teja=0.34, fila=0.28, musgo=0.05,
                 omite=omite_b,
                 vetas=[(0.5, 0.66, 1.0, 0.3), (0.09, 0.5, 0.8, 0.2), (0.1, 0.0, 0.14, 0.3), (0.76, 0.0, 0.14, 0.2)])
    ff = tj["ff"]
    mancha_musgo(p, ff, 0.5, 0.9, 0.2, 211, largo=1.9)
    mancha_musgo(p, ff, 0.55, 0.7, 0.13, 212)
    mancha_musgo(p, ff, 0.1, 0.66, 0.12, 213, largo=2.0)
    chimenea2(p, cx2, cz2, y_tejado(cz2 - l2 / 2) - 0.25, 3.48, 8, lado=l2, hilada=0.24)

    # Postes de esquina, vigas del suelo y 8. pilotes.
    for (x, z, s) in ((x0, z0, 1), (x1, z0, 2), (x1, z1, 3), (x0, z1, 4)):
        poste(p, x, z, suelo - 0.27, alero - 0.04, lado=0.22)
        pilote(p, x, z, suelo - 0.25, s, lado=0.2)
    for (x, z, s) in ((x0, 0.0, 5), (x1, 0.0, 6), (0.0, z0, 7), (0.0, z1, 8)):
        pilote(p, x, z, suelo - 0.25, s, lado=0.18)
    # Jabalcones de los pilotes bajo las vigas del suelo.
    for (xa, xb) in ((x0, x0 + 0.5), (0.0, -0.5), (0.0, 0.5), (x1, x1 - 0.5)):
        viga(p, (xa, suelo - 0.75, z0), (xb, suelo - 0.3, z0), 0.07, 0.09, "MaderaAldeaOscura")
    for (za, zb) in ((z0, z0 + 0.5), (0.0, -0.5), (0.0, 0.5), (z1, z1 - 0.5)):
        viga(p, (x0, suelo - 0.75, za), (x0, suelo - 0.3, zb), 0.07, 0.09, "MaderaAldeaOscura")

    # 2 y 3. Hastial izquierdo (x local: 0 = esquina de atrás, 3,2 = esquina del frente).
    with pared(p, (x0, z1), (x0, z0)) as largo:
        madero(p, -0.15, largo + 0.15, suelo - 0.27, suelo, sale=0.085)                         # viga del suelo, con las cabezas vistas
        madero(p, 1.42, 1.62, suelo, cumbre - 0.24, sale=0.075)                                  # pendolón, del suelo a la cumbrera
        madero(p, 2.16, 2.34, suelo, alero - 0.18, sale=0.07)                                    # pie derecho a la derecha de la ventana
        madero(p, 0.1, largo - 0.1, 1.62, 1.74, sale=0.06)                                       # peana
        # Viga clara del alero: de la chimenea a media fachada, con la cabeza cortada y una clavija.
        p.box(0.5, 2.36, alero - 0.19, alero, -0.12, 0.03, "MaderaAldea")
        p.box(2.2, 2.26, alero - 0.13, alero - 0.07, -0.145, -0.1, "EntramadoAldea")
        riostra(p, (2.38, 1.58), (3.02, 1.27), ancho=0.11)
        riostra(p, (0.95, 1.58), (0.35, 1.27), ancho=0.11)
        ventana2(p, 1.89, 1.99, 0.32, 0.38, luz=True, marco=0.06, sale=0.07)
        hiedra(p, [(2.68, 2.3, -0.02), (2.62, 1.95, -0.02)], 5, hojas=7, tam=0.08)
        hiedra(p, [(2.75, 1.55, -0.02), (2.8, 1.3, -0.02)], 6, hojas=5, tam=0.07)

    # 4. Chimenea grande, exenta, pegada a la mitad de atrás del hastial.
    chimenea2(p, x0 - 0.31, 1.3, -1.5, 2.91, 3, lado=0.56, hilada=0.26, desde=-0.3)

    # 7. Frente (x local: 0 = esquina izquierda).
    with pared(p, (x0, z0), (x1, z0)) as largo:
        madero(p, -0.15, largo + 0.15, suelo - 0.27, suelo, sale=0.085)
        madero(p, 0.0, largo, alero - 0.17, alero - 0.03, sale=0.07)                              # carrera
        madero(p, 1.1, 1.28, suelo, alero - 0.17, sale=0.07)                                      # pie derecho del centro
        madero(p, 1.8, 1.96, suelo, alero - 0.17, sale=0.07)                                      # jamba de la puerta
        madero(p, 0.1, 1.1, 1.38, 1.47, sale=0.06)
        riostra(p, (0.13, 1.92), (0.5, alero - 0.17), ancho=0.1)                                  # jabalcón de la esquina
        ventana2(p, 0.69, 1.76, 0.34, 0.32, luz=False, marco=0.055, mat_marco="MaderaAldeaClara", repisa=False)
        p.box(0.34, 1.04, 1.47, 1.54, -0.17, 0.02, "MaderaAldea")                                 # repisa
        cojin(p, (0.5, 1.56, -0.1), (0, 1, -0.2), 0.13, 41, alto=0.05)
        cojin(p, (0.84, 1.56, -0.1), (0, 1, -0.2), 0.1, 42, alto=0.05)
        hiedra(p, [(0.62, 1.4, -0.02), (0.6, 1.26, -0.02)], 7, hojas=4, tam=0.07)
        # Puerta de tablas, con el umbral a ras de la pasarela alta.
        for i in range(3):
            xa = 1.29 + 0.5 * i / 3
            p.box(xa + 0.005, xa + 0.162, suelo, 2.17, -0.035, 0.02, "MaderaAldea" if i % 2 else "MaderaAldeaClara")
        madero(p, 1.28, 1.8, 2.17, 2.27, sale=0.06)
        for yy in (1.42, 1.9):
            p.box(1.31, 1.78, yy, yy + 0.045, -0.05, -0.03, "HierroAldea")
        p.box(1.68, 1.74, 1.66, 1.72, -0.075, -0.03, "LatonAldea")
    # Farol grande colgado de un brazo, a la derecha de la puerta.
    fx, fz = 0.42, z0 - 0.3
    brazo_farol(p, (fx, alero - 0.12, z0 - 0.04), (fx, alero - 0.1, fz))
    farol(p, fx, alero - 0.13, fz, tam=1.3)
    # Rellano de la puerta: tablas a 1,33 (la pasarela alta, a 1,35, apoya encima) sobre dos pilotes.
    for i in range(4):
        tabla(p, (x0 + 1.0, z0 - 0.12 - 0.19 * i), (x1 + 0.15, z0 - 0.12 - 0.19 * i), 0.18, 0.06, "MaderaAldea" if i % 2 else "MaderaAldeaClara",
              y=1.27, semilla=40 + i)
    viga(p, (x0 + 1.0, 1.2, z0 - 0.7), (x1 + 0.15, 1.2, z0 - 0.7), 0.1, 0.14, "MaderaAldeaOscura")
    for (x, s) in ((x0 + 1.08, 9), (x1 + 0.07, 10)):
        pilote(p, x, z0 - 0.7, 1.2, s, lado=0.17)

    # Lados que la cámara no ve: entramado sencillo.
    with pared(p, (x1, z0), (x1, z1)) as largo:
        madero(p, -0.12, largo + 0.12, suelo - 0.27, suelo, sale=0.07)
        p.box(-0.25, largo + 0.25, alero - 0.17, alero + 0.01, -0.09, 0.03, "EntramadoAldea")
        madero(p, largo / 2 - 0.09, largo / 2 + 0.09, suelo, cumbre - 0.24, sale=0.065)
        madero(p, 0.1, largo - 0.1, 1.62, 1.74)
        riostra(p, (0.16, suelo + 0.04), (0.85, 1.6))
        riostra(p, (largo - 0.16, suelo + 0.04), (largo - 0.85, 1.6))
        ventana2(p, 2.35, 2.0, 0.32, 0.36, luz=False)
    with pared(p, (x1, z1), (x0, z1)) as largo:
        madero(p, -0.12, largo + 0.12, suelo - 0.27, suelo, sale=0.07)
        madero(p, 0.0, largo, alero - 0.17, alero - 0.03, sale=0.065)
        madero(p, largo / 2 - 0.08, largo / 2 + 0.08, suelo, alero - 0.17)
        madero(p, 0.1, largo - 0.1, 1.62, 1.74)

    # 9. Cobertizo detrás de la casa: tejadillo a un agua que cae hacia atrás; su punta izquierda asoma tras la chimenea.
    ax0, ax1, az0, az1 = x0 - 1.3, x0 + 0.9, z1 + 0.08, z1 + 1.2
    fc = Faldon((ax1, 1.72, az1 + 0.12), (ax0 - 0.12, 1.6, az1 + 0.12), (ax1, 2.16, az0), (ax0 - 0.12, 2.02, az0), semilla=44, comba=0.03)
    faldon2(p, fc, 44, musgo=0.14, faltan=0.03, sueltas=1, fila=0.28, teja=0.32)
    viga(p, (ax1, 2.04, az0 + 0.03), (ax0 - 0.2, 1.9, az0 + 0.03), 0.09, 0.15, "MaderaAldeaOscura")
    viga(p, (ax1, 1.6, az1), (ax0 - 0.2, 1.48, az1), 0.09, 0.13, "MaderaAldeaOscura")
    viga(p, (ax0, 1.88, az0 - 0.05), (ax0, 1.5, az1 + 0.15), 0.08, 0.11, "MaderaAldeaOscura")
    for (x, z, y, s) in ((ax0, az0 + 0.08, 1.86, 11), (ax0, az1, 1.46, 12), (ax1 - 0.1, az1, 1.56, 13)):
        pilote(p, x, z, y, s, lado=0.15)
    viga(p, (ax0, 1.2, az0 + 0.08), (ax0, 1.2, az1), 0.07, 0.09, "MaderaAldea")
    return p


def casa_chimenea():
    """Casa de la chimenea: de piedra, hundida hasta el alero, con el tejado más empinado de la aldea.

    En la pintura (det-casa-chimenea.jpg) el alero con el arco y la ventana mira abajo a la derecha y el
    hastial, tapado por la chimenea, abajo a la izquierda: **vista iso, giro −40°** (el §2 dice +40°). El origen
    es el centro de la casa de piedra; el anejo queda detrás y a la izquierda. Medida con la cámara de la
    pintura: cuerpo de 2,35 (cumbrera) × 2,26 (hastial), alero a 1,18 (el borde de las tejas, a 0,92) y cumbrera
    a 2,66: el tejado sube a 53°.

    Rasgos:
    1. Tejado muy empinado de tejas pequeñas, nueve hiladas, con vetas de musgo.
    2. Buhardilla grande y encendida junto al alero, a la izquierda, con el cerco gris.
    3. Chimenea de sillares pegada a la mitad de atrás del hastial, con el pie ensanchado en escalones hacia
       la izquierda.
    4. Tejadillo a un agua delante del hastial, entre la chimenea y la esquina, con musgo y flores amarillas;
       un trozo de tejado caído al pie de la chimenea.
    5. Frente de piedra de un metro sobre el agua: arco a ras de agua con dovelas claras y ventana encendida.
    6. Postes de madera en las esquinas del frente y carrera bajo el alero.
    7. Anejo de madera detrás, a la izquierda: tejado a dos aguas sobre postes con la cumbrera cruzada, de
       caballetes grises atados con cuerda.
    8. Tablones caídos apoyados en diagonal contra el anejo, marco de vigas bajo y resto de tejadillo a la
       izquierda.
    9. Hastial en sombra sobre el tejadillo: pendolón oscuro y paño gris.
    10. Tronco de cumbrera y tablas de borde gruesas.
    """
    p = piece("Casa_Chimenea")
    x0, x1, z0, z1 = -1.2, 1.15, -1.13, 1.13
    alero, cumbre = 1.18, 2.66
    pf = (cumbre - alero) / (0.0 - z0)
    base = (z0, alero, pf)

    p.box(x0, x1, -1.5, alero - 0.05, z0, z1, "PiedraAldea")
    cuerpo_hastial(p, x0, x1, z0, z1, alero, cumbre)

    # 2. Buhardilla encendida.
    omite_b = buhardilla2(p, -0.9, z0 + 0.14, base, 33, ancho=0.55, alto=0.46, cumbre=0.34, luz=True, vuelo=0.15, vuelo_l=0.15,
                          cerco="PiedraAldea", teja=0.27, fila=0.25)
    # 1. Tejado.
    tj = tejado2(p, x0, x1, z0, z1, alero, cumbre, 51, vuelo=0.2, vuelo_h=(0.2, 0.2), fila=0.26, teja=0.28, musgo=0.05, omite=omite_b,
                 teja_t=0.34, fila_t=0.32, comba=0.03, comba_cumbre=0.025, faltan=0.0, sueltas=1,
                 vetas=[(0.12, 0.14, 0.4, 0.15), (0.9, 0.0, 0.24, 0.15), (0.07, 0.82, 1.0, 0.15)])
    ff = tj["ff"]
    mancha_musgo(p, ff, 0.9, 0.12, 0.1, 221, largo=2.0)
    mancha_musgo(p, ff, 0.14, 0.3, 0.1, 222, largo=2.0)

    # 5 y 6. Frente de piedra (x local: 0 = esquina izquierda).
    with pared(p, (x0, z0), (x1, z0)) as largo:
        h1 = arco2(p, 0.87, -0.35, 0.53, 0.71, 3, canto=0.16)
        h2 = (1.4, 1.9, 0.18, 0.68)
        muro_sillares(p, largo - 0.1, -0.45, alero - 0.16, 61, huecos=[h1, h2], esquinas=(False, False), x0=0.1, hilada=0.22, piedra=0.36)
        ventana2(p, 1.65, 0.43, 0.32, 0.3, luz=True, marco=0.06, sale=0.07)
        madero(p, 0.0, largo, alero - 0.16, alero - 0.03, sale=0.07)
        hiedra(p, [(2.15, 0.45, -0.03), (2.2, 0.05, -0.03)], 7, hojas=7, tam=0.08)
        cojin(p, (1.65, 0.2, -0.13), (0, 1, -0.3), 0.14, 73, alto=0.05)
    for x in (x0, x1):
        poste(p, x, z0, -1.5, alero - 0.04, lado=0.2)

    # 9. Hastial izquierdo (x local: 0 = esquina de atrás; el frente, a 2,26): piedra abajo y, arriba, en sombra.
    with pared(p, (x0, z1), (x0, z0)) as largo:
        muro_sillares(p, largo - 0.1, -0.45, alero - 0.12, 62, esquinas=(True, False), hilada=0.22, piedra=0.36)
        p.box(-0.22, largo + 0.22, alero - 0.12, alero + 0.06, -0.09, 0.03, "EntramadoAldea")       # tirante
        madero(p, largo / 2 - 0.09, largo / 2 + 0.09, alero + 0.06, cumbre - 0.24, sale=0.07)        # pendolón
        riostra(p, (largo / 2 + 0.62, alero + 0.08), (largo / 2 + 0.09, alero + 0.75), ancho=0.1)
        riostra(p, (largo / 2 - 0.62, alero + 0.08), (largo / 2 - 0.09, alero + 0.75), ancho=0.1)
    with pared(p, (x1, z0), (x1, z1)) as largo:
        p.box(-0.22, largo + 0.22, alero - 0.12, alero + 0.06, -0.09, 0.03, "EntramadoAldea")
        madero(p, largo / 2 - 0.09, largo / 2 + 0.09, alero + 0.06, cumbre - 0.24, sale=0.07)

    # 3. Chimenea, con el pie ensanchado en escalones hacia la izquierda.
    lado = 0.56
    cx, cz = x0 - lado / 2 - 0.02, 0.51
    chimenea2(p, cx, cz, -1.5, 2.21, 4, lado=lado, hilada=0.25, desde=-0.3)
    rng = random.Random(77)
    for k, (xa, xb, tope) in enumerate(((cx - lado / 2 - 0.2, cx - lado / 2 + 0.02, 0.8), (cx - lado / 2 - 0.42, cx - lado / 2 - 0.2, 0.52),
                                        (cx - lado / 2 - 0.66, cx - lado / 2 - 0.42, 0.24))):
        p.box(xa, xb, -1.5, tope - 0.1, cz - 0.29, cz + 0.29, "PiedraAldea")
        y = -0.12
        while y < tope - 0.05:
            alto_ = min(rng.uniform(0.22, 0.3), tope - y)
            for (za, zb) in ((cz - 0.31, cz + rng.uniform(-0.06, 0.06)), (None, cz + 0.31)):
                if za is None:
                    za = ultimo
                ultimo = zb
                bloque(p, ((xa + xb) / 2 - 0.02, y + alto_ / 2, (za + zb) / 2), (xb - xa + 0.03, alto_ - 0.015, zb - za - 0.015), rng.choice(PIEDRAS),
                       bisel=0.03, azar=0.012, semilla=k * 20 + int(y * 10))
            y += alto_
    cojin(p, (cx - lado / 2 - 0.3, 0.55, cz), (-0.3, 1, -0.2), 0.16, 74)

    # 4. Tejadillo delante del hastial, entre la chimenea y la esquina del frente: cae hacia la izquierda (−x).
    tz0, tz1 = z0 - 0.22, cz - lado / 2 - 0.02
    ft = Faldon((x0 - 1.05, 0.52, tz0), (x0 - 1.05, 0.52, tz1), (x0 - 0.02, 0.9, tz0), (x0 - 0.02, 0.9, tz1), semilla=64, comba=0.04)
    faldon2(p, ft, 64, fila=0.36, teja=0.33, musgo=0.03, faltan=0.0, sueltas=1, vetas=[(0.8, 0.6, 1.0, 0.15)])
    mancha_musgo(p, ft, 0.76, 0.76, 0.22, 231, largo=1.0, bulto=0.09)
    mancha_musgo(p, ft, 0.5, 0.6, 0.13, 232, largo=1.0)
    flores(p, (x0 - 0.3, 0.92, tz1 - 0.22), 0.2, 9, cuantas=9, alto=0.3, mats=("FlorAmarilla",))
    flores(p, (x0 - 0.55, 0.82, tz1 - 0.55), 0.16, 19, cuantas=5, alto=0.22, mats=("FlorAmarilla",))
    for (z, sem) in ((tz0 + 0.1, 21), (tz1 - 0.12, 22)):
        pilote(p, x0 - 0.98, z, 0.5, sem, lado=0.15)
    viga(p, (x0 - 0.98, 0.45, tz0 - 0.08), (x0 - 0.98, 0.45, tz1 + 0.04), 0.1, 0.12, "MaderaAldeaOscura")
    viga(p, (x0 - 0.98, 0.42, tz0 + 0.1), (x0 - 0.05, 0.8, tz0 + 0.1), 0.08, 0.1, "MaderaAldeaOscura")
    viga(p, (x0 - 0.94, -0.2, tz0 + 0.1), (x0 - 0.52, 0.5, tz0 + 0.1), 0.06, 0.08, "MaderaAldeaOscura")
    # Trozo de tejado caído al pie de la chimenea.
    fk = Faldon((cx - 1.42, -0.1, cz - 0.42), (cx - 1.42, -0.1, cz + 0.12), (cx - 0.95, 0.24, cz - 0.42), (cx - 0.95, 0.24, cz + 0.12), semilla=66)
    faldon2(p, fk, 66, fila=0.3, teja=0.28, musgo=0.12, faltan=0.0, sueltas=0)

    # 7. Anejo de madera detrás, a la izquierda: cumbrera a lo largo de z.
    axr, aw, az0, az1 = -1.43, 0.62, 0.9, 2.7
    ay_al, ay_cu = 1.58, 2.08
    for sg in (-1, 1):
        xe = axr + sg * (aw + 0.12)
        ye = ay_al - (ay_cu - ay_al) / aw * 0.12
        fa = Faldon((xe, ye, az0 - 0.14), (xe, ye, az1 + 0.14), (axr, ay_cu, az0 - 0.14), (axr, ay_cu, az1 + 0.14), semilla=67 + (sg > 0),
                    comba=0.05, comba_cumbre=0.05)
        faldon2(p, fa, 67 + (sg > 0), fila=0.27, teja=0.3, musgo=0.12, faltan=0.05, sueltas=2, redonda=sg < 0, viejas=[(0.0, 1.0, 0.7, 1.0, 0.5)])
    cab = [(axr, ay_cu + 0.05, az0 - 0.16), (axr, ay_cu + 0.0, (az0 + az1) / 2), (axr, ay_cu + 0.05, az1 + 0.16)]
    caballete2(p, cab, 68, viejas=(0.0, 1.0), radio=0.125, pieza=0.36)
    for zz in (az0 + 0.5, az1 - 0.55):                       # cuerdas que atan los caballetes
        p.sweep([(axr - 0.2, ay_cu - 0.12, zz), (axr - 0.12, ay_cu + 0.07, zz), (axr, ay_cu + 0.15, zz), (axr + 0.12, ay_cu + 0.07, zz),
                 (axr + 0.2, ay_cu - 0.12, zz)], [0.02] * 5, "CuerdaAldea", segments=5)
    bloque(p, (axr, ay_cu + 0.2, az0 + 0.1), (0.24, 0.2, 0.22), "PiedraAldeaClara", bisel=0.03, azar=0.01, semilla=5)
    for (x, z, sem) in ((axr - aw, az0, 31), (axr - aw, az1, 32), (axr + aw, az1, 33), (axr + aw, az0 + 0.3, 34), (axr - aw, (az0 + az1) / 2, 35)):
        pilote(p, x, z, ay_al - 0.04, sem, lado=0.16)
    for x in (axr - aw, axr + aw):
        viga(p, (x, ay_al - 0.1, az0 - 0.12), (x, ay_al - 0.1, az1 + 0.12), 0.1, 0.13, "MaderaAldeaOscura")
    for z in (az0, az1):
        viga(p, (axr - aw - 0.1, ay_al - 0.08, z), (axr + aw + 0.1, ay_al - 0.08, z), 0.1, 0.12, "MaderaAldeaOscura")
        viga(p, (axr, ay_al - 0.04, z), (axr, ay_cu - 0.08, z), 0.09, 0.09, "MaderaAldeaOscura")
    viga(p, (axr - aw, 1.05, az1), (axr - aw, ay_al - 0.12, az1 - 0.45), 0.07, 0.08, "MaderaAldeaOscura")
    viga(p, (axr - aw, 1.0, az0 + 0.05), (axr - aw, ay_al - 0.12, az0 + 0.5), 0.07, 0.08, "MaderaAldeaOscura")
    fleco(p, [(axr - aw - 0.1, ye + 0.02, az0 + 0.2), (axr - aw - 0.1, ye + 0.02, az1)], 81, fuera=(-1, 0, 0), largo=0.2)
    # 8. Marco de vigas bajo, con sus pilotes, y resto de tejadillo a la izquierda.
    mx, my = axr - aw - 0.45, 0.75
    viga(p, (mx, my, az0 - 0.2), (mx, my, az1 + 0.1), 0.11, 0.14, "MaderaAldea")
    viga(p, (mx - 0.95, my - 0.02, az1), (axr - aw + 0.05, my - 0.02, az1), 0.1, 0.13, "MaderaAldea")
    viga(p, (mx - 0.05, my - 0.03, az0 - 0.1), (axr - aw + 0.05, my - 0.03, az0 - 0.1), 0.1, 0.12, "MaderaAldeaOscura")
    viga(p, (mx - 0.9, my - 0.14, az1 - 0.6), (mx - 0.9, my - 0.14, az1 + 0.1), 0.09, 0.11, "MaderaAldeaOscura")
    for (x, z, sem) in ((mx, az0 - 0.1, 36), (mx, az1, 37), (mx - 0.9, az1, 38), (mx, (az0 + az1) / 2, 39)):
        pilote(p, x, z, my - 0.05, sem, lado=0.15)
    viga(p, (mx, 0.1, az1 - 0.05), (mx - 0.5, my - 0.1, az1 - 0.05), 0.06, 0.08, "MaderaAldeaOscura")
    fr = Faldon((mx - 1.05, my + 0.02, az1 + 0.3), (mx - 1.05, my + 0.02, az1 - 0.35), (mx - 0.35, my + 0.2, az1 + 0.3), (mx - 0.35, my + 0.2, az1 - 0.35),
                semilla=69)
    faldon2(p, fr, 69, fila=0.33, teja=0.32, musgo=0.1, faltan=0.0, sueltas=0, mats=["TejaClara", "TejaRoja", "TejaRoja"])
    # Tablones caídos, claros, apoyados contra el anejo.
    viga(p, (axr - aw - 0.1, ay_al - 0.02, az0 - 0.4), (mx - 0.2, 0.3, az1 - 0.6), 0.22, 0.06, "MaderaAldeaClara", sesgo=0.06, semilla=1, arriba=(-1, 0, 0))
    viga(p, (axr - aw - 0.1, ay_al - 0.05, az0 + 1.25), (mx - 0.08, my + 0.03, az0 + 0.55), 0.18, 0.06, "MaderaAldeaClara", sesgo=0.06, semilla=2,
         arriba=(-1, 0, 0))
    viga(p, (axr - aw - 0.07, 1.28, az0 + 0.95), (mx - 0.04, my + 0.08, az0 + 1.5), 0.12, 0.05, "MaderaAldea", sesgo=0.04, semilla=3, arriba=(-1, 0, 0))
    flores(p, (mx + 0.08, my + 0.06, az0 + 0.2), 0.12, 29, cuantas=4, alto=0.55, mats=("FlorAmarilla",))
    return p


def casa_sur():
    """Casa del sur: baja y larga, de piedra, con dos arcos a ras de agua.

    En la pintura (det-casa-sur.jpg) el frente de los arcos mira abajo a la izquierda y el hastial con la
    ventana, abajo a la derecha: **vista este, giro +40°** (el §2 dice +25°). La pintura dibuja el hastial casi
    de frente y el largo en fuga: ninguna caja lo reproduce entero (el ajuste por mínimos cuadrados deja 14 px
    de error); da un cuerpo de 3,56 × 1,8 (el catálogo dice 5,2 × 3,2), alero a 1,06 y cumbrera a 1,50.

    Rasgos:
    1. Frente de mampostería con dos arcos a ras de agua, de dovelas claras.
    2. Hastial derecho: piedra con la ventana encendida a ras de agua, tirante y pendolón de madera, postes de
       esquina y tronco de cumbrera bajo una teja de caballete muy grande.
    3. Chimenea de sillares a caballo de la cumbrera, algo a la derecha del centro.
    4. Hastial cruzado de madera hacia el frente, sobre el arco izquierdo: tejadillo con tronco de cumbrera,
       tirante, pendolón y fondo oscuro.
    5. Puntal claro apoyado contra él desde el agua.
    6. Cobertizo de tejas viejas en la punta izquierda, sobre un armazón de vigas medio hundido.
    7. Caballete de tejas gordas, desteñidas en la mitad izquierda.
    8. Mucho musgo: una banda que rebosa por el alero del frente y cuelga, y matas junto a la chimenea.
    9. Tejado tendido, de cinco hiladas de tejas grandes.
    """
    p = piece("Casa_Sur")
    x0, x1, z0, z1 = -1.78, 1.78, -0.9, 0.9
    alero, cumbre = 1.06, 1.5
    pf = (cumbre - alero) / (0.0 - z0)
    base = (z0, alero, pf)

    p.box(x0, x1, -1.5, alero - 0.05, z0, z1, "PiedraAldea")
    cuerpo_hastial(p, x0, x1, z0, z1, alero, cumbre, mat="PiedraAldea")

    # 4. Hastial cruzado hacia el frente (su cumbrera va a lo largo de z) y 3. chimenea: dan los huecos del tejado.
    xc, wc, yrc = -0.56, 0.6, cumbre + 0.02
    zfc = z0 - 0.2
    _f, omite_c = tejado_cruzado(p, xc, zfc, alero + 0.02, yrc, wc, base, 14, vuelo=0.2, vuelo_l=0.14, teja=0.3, fila=0.27, musgo=0.06, radio=0.12,
                                 pieza=0.36, viejas=[(0.0, 1.0, 0.0, 1.0, 0.35)], z_tope=-0.02)
    cx, cz, lado = 0.55, 0.0, 0.52

    tj = tejado2(p, x0, x1, z0, z1, alero, cumbre, 11, vuelo=0.2, vuelo_h=(0.2, 0.2), teja=0.31, fila=0.28, musgo=0.04, comba=0.045, comba_cumbre=0.035,
                 omite=omite_c, faltan=0.0, sueltas=1, pieza=0.4, radio=0.14,
                 caballete_viejo=(0.0, 0.42), viejas=[(0.0, 0.16, 0.0, 1.0, 0.75)], viejas_t=[(0.84, 1.0, 0.0, 1.0, 0.75)], troncos=(False, True),
                 vetas=[(0.6, 0.0, 0.25, 0.25), (0.8, 0.0, 0.25, 0.25), (0.9, 0.7, 1.0, 0.15)])
    ff = tj["ff"]
    chimenea2(p, cx, cz, alero + 0.15, 2.01, 3, lado=lado, hilada=0.24)

    # 8. Musgo: banda en el alero del frente, que rebosa y cuelga, y matas arriba, junto a la chimenea.
    for i, (u, v, r) in enumerate(((0.53, 0.08, 0.15), (0.63, 0.14, 0.17), (0.73, 0.06, 0.15), (0.83, 0.13, 0.16), (0.7, 0.42, 0.12))):
        mancha_musgo(p, ff, u, v, r, 240 + i, largo=1.2, bulto=0.08)
    mancha_musgo(p, ff, 0.67, 0.86, 0.11, 250, largo=1.0)
    mancha_musgo(p, ff, 0.88, 0.95, 0.12, 251, largo=0.8)
    fleco(p, [tuple(ff.punto(0.46 + 0.44 * i / 9, -0.04) + ff.n * 0.09) for i in range(10)], 82, largo=0.3, ancho=0.07)
    for i, u in enumerate((0.52, 0.63, 0.74, 0.85)):
        cojin(p, tuple(ff.punto(u, -0.02) + ff.n * 0.1), (0, 0.6, -1), 0.14, 260 + i, alto=0.07)

    # 1. Frente de piedra con dos arcos (x local: 0 = esquina izquierda).
    with pared(p, (x0, z0), (x1, z0)) as largo:
        h1 = arco2(p, 1.24, -0.35, 0.5, 0.78, 5, canto=0.16)
        h2 = arco2(p, 2.13, -0.35, 0.58, 0.9, 6, canto=0.16)
        muro_sillares(p, largo - 0.1, -0.45, alero - 0.14, 15, huecos=[h1, h2], esquinas=(True, False), hilada=0.21, piedra=0.34, claras=0.5)
        madero(p, 1.6, 1.76, alero - 0.3, alero - 0.03, sale=0.07)                                           # zapata entre los arcos
        hiedra(p, [(2.85, 0.8, -0.04), (2.9, 0.3, -0.04)], 8, hojas=8, tam=0.08)

    # 2. Hastial derecho (x local: 0 = esquina del frente).
    with pared(p, (x1, z0), (x1, z1)) as largo:
        hv = (largo / 2 + 0.04 - 0.29, largo / 2 + 0.04 + 0.29, 0.0, 0.76)
        muro_sillares(p, largo - 0.1, -0.45, alero - 0.1, 16, huecos=[hv], esquinas=(False, False), x0=0.1, hilada=0.21, piedra=0.34)
        ventana2(p, largo / 2 + 0.04, 0.38, 0.4, 0.54, luz=True, marco=0.065, sale=0.07)
        p.box(-0.26, largo + 0.26, alero - 0.12, alero + 0.07, -0.1, 0.03, "EntramadoAldea")              # tirante con las cabezas fuera
        madero(p, largo / 2 - 0.09, largo / 2 + 0.09, alero + 0.07, cumbre - 0.22, sale=0.07)                # pendolón
        hiedra(p, [(largo - 0.14, 1.0, -0.04), (largo - 0.1, 0.45, -0.04)], 9, hojas=10, tam=0.09)
    for z in (z0, z1):
        poste(p, x1, z, -1.5, alero - 0.04, lado=0.2)

    # 4. Frente del hastial cruzado: tirante, pendolón, tornapuntas y fondo oscuro.
    viga(p, (xc - wc - 0.16, alero - 0.02, zfc), (xc + wc + 0.16, alero - 0.02, zfc), 0.12, 0.15, "EntramadoAldea")
    viga(p, (xc, alero + 0.05, zfc), (xc, yrc - 0.1, zfc), 0.1, 0.11, "EntramadoAldea")
    for sg in (-1, 1):
        viga(p, (xc + sg * (wc - 0.08), alero + 0.06, zfc), (xc + sg * 0.06, yrc - 0.16, zfc), 0.07, 0.08, "EntramadoAldea")
        viga(p, (xc + sg * (wc + 0.02), alero - 0.1, zfc + 0.02), (xc + sg * (wc + 0.02), alero - 0.1, z0 + 0.1), 0.1, 0.12, "EntramadoAldea")
    p.hull([(xx, yy, zz) for (xx, yy) in ((xc - wc, alero), (xc + wc, alero), (xc, yrc - 0.05)) for zz in (z0 - 0.03, z0 + 0.02)], "TejadoSombra")
    viga(p, (xc - wc + 0.02, 0.5, z0 - 0.05), (xc - wc + 0.02, alero - 0.1, zfc + 0.02), 0.07, 0.09, "EntramadoAldea")
    # 5. Puntal.
    viga(p, (xc - wc - 0.62, -0.3, zfc - 0.12), (xc - wc + 0.02, alero + 0.2, zfc - 0.06), 0.14, 0.06, "MaderaAldeaClara", sesgo=0.03, semilla=4,
         arriba=(0, 0, -1))

    # 6. Cobertizo de tejas viejas en la punta izquierda y armazón de vigas medio hundido en la esquina.
    lx, lz0, lz1 = x0 - 0.7, z0 - 0.15, 0.5
    fl = Faldon((lx, 0.8, lz1), (lx, 0.8, lz0), (x0 - 0.02, 1.12, lz1), (x0 - 0.02, 1.12, lz0), semilla=17, comba=0.05)
    faldon2(p, fl, 17, fila=0.29, teja=0.31, musgo=0.18, faltan=0.06, sueltas=1, mats=["TejaVieja", "TejaVieja", "TejaOscura", "TejaRoja"])
    mancha_musgo(p, fl, 0.75, 0.3, 0.16, 252, largo=1.0)
    viga(p, (lx + 0.1, 0.72, lz0 - 0.1), (lx + 0.1, 0.72, lz1 + 0.1), 0.1, 0.12, "MaderaAldeaOscura")
    viga(p, (lx + 0.1, 0.68, lz0 + 0.05), (x0, 1.0, lz0 + 0.05), 0.08, 0.1, "MaderaAldeaOscura")
    for (z, sem) in ((lz0, 44), (lz1 - 0.1, 45), ((lz0 + lz1) / 2, 46)):
        pilote(p, lx + 0.1, z, 0.7, sem, lado=0.14)
    fleco(p, [(lx - 0.02, 0.8, lz0 + 0.1), (lx - 0.02, 0.8, lz1 - 0.2)], 86, fuera=(-1, 0, 0), largo=0.22)
    vx, vz0, vz1 = x0 - 0.17, z0 - 0.8, z0 + 0.45
    viga(p, (vx, 0.42, vz0), (vx, 0.42, vz1), 0.1, 0.13, "MaderaAldeaOscura")
    viga(p, (vx - 0.1, 0.4, vz0 + 0.1), (x0 + 0.75, 0.4, vz0 + 0.1), 0.09, 0.12, "MaderaAldeaOscura")
    for (x, z, sem) in ((vx, vz0 + 0.1, 47), (x0 + 0.7, vz0 + 0.1, 48)):
        pilote(p, x, z, 0.46, sem, lado=0.14)
    viga(p, (vx, 0.0, vz0 + 0.55), (vx, 0.4, vz0 + 0.12), 0.06, 0.08, "MaderaAldeaOscura")
    with pared(p, (x0, z1), (x0, z0)) as largo:
        p.box(-0.2, largo + 0.2, alero - 0.12, alero + 0.07, -0.09, 0.03, "EntramadoAldea")
        madero(p, largo / 2 - 0.08, largo / 2 + 0.08, alero + 0.07, cumbre - 0.22, sale=0.06)
    return p


def casa_este():
    """Casa del este: pequeña, con el hastial hacia el lago, troncos en la cumbrera y porche por detrás.

    En la pintura (det-casa-este.jpg) el hastial mira abajo a la derecha y el alero con la jardinera abajo a
    la izquierda: **vista este, giro +44°** (el §2 dice −35°). Medida con la cámara de la pintura (1,5 px de
    error): cuerpo de 1,4 m a lo largo de la cumbrera por 2,32 de hastial (el catálogo dice 3,8 × 3,0), alero a
    1,45 y cumbrera a 2,06; el faldón de atrás sigue hasta 2,3 m del eje como porche.

    Rasgos:
    1. Hastial derecho: piedra abajo con una ventana encendida grande a ras de agua, tirante claro y grueso
       y, encima, entramado con una ventana apagada de cerco claro.
    2. Tablas de borde muy gruesas, tronco de cumbrera asomando y teja de caballete muy grande.
    3. El faldón de atrás sigue como porche, con un madero volado y dos postes en el agua.
    4. Troncos grises apilados sobre el tejado, junto a la cumbrera, en su mitad izquierda.
    5. Caballete de tejas gordas anaranjadas en la mitad derecha.
    6. Frente corto de entramado: ventana apagada y jardinera con flores amarillas y naranjas.
    7. Mancha de musgo abajo a la izquierda del faldón del frente.
    8. Tejas grandes: seis por hilada y cinco hiladas.
    9. Postes de esquina de madera que bajan al agua.
    """
    p = piece("Casa_Este")
    x0, x1, z0, z1 = -0.72, 0.68, -1.16, 1.16
    alero, cumbre = 1.45, 2.06
    zp, alero_p = 2.1, 0.82                      # el faldón de atrás llega, como porche, hasta zp (a la altura alero_p)
    pf = (cumbre - alero) / (0.0 - z0)
    pt = (cumbre - alero_p) / zp
    tirante = 0.84

    def y_atras(z):
        return cumbre - pt * z

    p.box(x0, x1, -1.5, tirante, z0, z1, "PiedraAldea")
    p.box(x0, x1, tirante, y_atras(z1) - 0.05, z0, z1, "YesoAldea")
    p.hull([(x, y, z) for x in (x0, x1) for (y, z) in ((y_atras(z1) - 0.05, z0), (alero - 0.05, z0), (y_atras(z1) - 0.05, z1), (cumbre - 0.08, 0.0))],
           "YesoAldea")

    tj = tejado2(p, x0, x1, z0, zp, alero, cumbre, 71, zc=0.0, alero_t=alero_p, vuelo=0.25, vuelo_t=0.2, vuelo_h=(0.2, 0.2), musgo=0.04,
                 teja=0.3, fila=0.31, teja_t=0.34, fila_t=0.33, faltan=0.0, sueltas=0, pieza=0.4, radio=0.145, comba=0.03, comba_cumbre=0.02,
                 caballete=("TejaClara", "TejaClara", "TejaRoja"), caballete_viejo=(0.0, 0.42), viejas=[(0.0, 0.45, 0.8, 1.0, 0.7)],
                 vetas=[(0.2, 0.05, 0.4, 0.35), (0.62, 0.55, 0.75, 0.2)])
    ff = tj["ff"]
    mancha_musgo(p, ff, 0.17, 0.26, 0.2, 251, largo=1.1, bulto=0.1, puntas=12)
    mancha_musgo(p, ff, 0.26, 0.4, 0.13, 252, largo=1.0, bulto=0.07)
    mancha_musgo(p, ff, 0.1, 0.1, 0.12, 253, largo=1.0, bulto=0.07)

    # 4. Troncos grises apilados sobre el faldón del frente, junto a la cumbrera.
    rng = random.Random(7)
    for k, (dz, dy, r, mat) in enumerate(((-0.52, 0.0, 0.085, "PiedraAldea"), (-0.35, 0.0, 0.08, "MaderaAldea"), (-0.43, 0.13, 0.075, "PiedraAldea"),
                                          (-0.2, 0.01, 0.07, "TejaVieja"))):
        xa = x0 - 0.15 + rng.uniform(-0.06, 0.06)
        y = cumbre + pf * dz + 0.21 + dy
        eje = Vector((1.0, rng.uniform(-0.03, 0.03), rng.uniform(-0.07, 0.07))).normalized()
        largo_t = rng.uniform(0.75, 1.0)
        p.frustum((xa, y, dz), tuple(eje), r, r * 0.9, largo_t, 7, mat, smooth=True)
    cojin(p, (x0 + 0.2, cumbre + 0.12, -0.4), (0, 1, -0.3), 0.12, 254, alto=0.05)

    # 1 y 2. Hastial derecho (x local: 0 = esquina del frente).
    with pared(p, (x1, z0), (x1, z1)) as largo:
        zm = largo / 2
        hv = (zm + 0.07 - 0.36, zm + 0.07 + 0.36, 0.06, 0.84)
        muro_sillares(p, largo - 0.1, -0.45, tirante, 74, huecos=[hv], esquinas=(False, False), x0=0.1, hilada=0.22, piedra=0.34)
        ventana2(p, zm + 0.07, 0.47, 0.5, 0.56, luz=True, marco=0.07, sale=0.075)
        p.box(-0.3, largo + 0.5, tirante, tirante + 0.17, -0.11, 0.03, "MaderaAldea")                # tirante claro, que sigue hacia el porche
        madero(p, zm - 0.42, zm - 0.3, tirante + 0.17, cumbre - 0.5, sale=0.06)
        madero(p, zm + 0.18, zm + 0.3, tirante + 0.17, cumbre - 0.45, sale=0.06)
        ventana2(p, zm - 0.06, 1.33, 0.28, 0.46, luz=False, marco=0.065, sale=0.07, mat_marco="MaderaAldeaClara")
        madero(p, zm - 0.3, zm + 0.18, 1.66, 1.75, sale=0.055)
        riostra(p, (0.14, tirante + 0.2), (zm - 0.44, tirante + 0.5), ancho=0.09)
        hiedra(p, [(largo - 0.3, 0.6, -0.05), (largo - 0.27, 0.1, -0.05)], 9, hojas=7, tam=0.08)
        hiedra(p, [(0.3, 0.7, -0.05), (0.28, 0.3, -0.05)], 10, hojas=5, tam=0.075)
    for z in (z0, z1):
        poste(p, x1, z, -1.5, tirante + 0.02, lado=0.19)
        poste(p, x1, z, tirante + 0.15, (alero if z < 0 else y_atras(z1)) - 0.04, lado=0.15)

    # 3. Porche: madero volado bajo la tabla de borde, viga de alero y dos postes en el agua.
    viga(p, (x1 + 0.12, tirante + 0.2, z1 - 0.25), (x1 + 0.12, y_atras(zp) - 0.12, zp - 0.2), 0.08, 0.12, "MaderaAldea")
    viga(p, (x0 - 0.15, y_atras(zp - 0.12) - 0.12, zp - 0.12), (x1 + 0.3, y_atras(zp - 0.12) - 0.12, zp - 0.12), 0.1, 0.12, "MaderaAldeaOscura")
    for (x, sem) in ((x1 + 0.1, 51), (x0 + 0.1, 52)):
        pilote(p, x, zp - 0.12, y_atras(zp - 0.12) - 0.14, sem, lado=0.15)
    viga(p, (x1 + 0.1, 0.25, zp - 0.12), (x1 + 0.1, tirante + 0.12, z1 + 0.25), 0.06, 0.08, "MaderaAldeaOscura")

    # 6. Frente de entramado con ventana y jardinera (x local: 0 = esquina izquierda).
    with pared(p, (x0, z0), (x1, z0)) as largo:
        muro_sillares(p, largo - 0.1, -0.45, 0.42, 75, esquinas=(True, False), hilada=0.22, piedra=0.34)
        madero(p, -0.08, largo + 0.08, 0.42, 0.56, sale=0.065)                                         # solera
        madero(p, 0.0, largo, alero - 0.17, alero - 0.03, sale=0.065)                                  # carrera
        madero(p, 0.86, 0.98, 0.56, alero - 0.17, sale=0.06)
        ventana2(p, 0.49, 0.83, 0.3, 0.3, luz=False, marco=0.06, sale=0.065, repisa=False)
        riostra(p, (1.0, 0.6), (1.28, 1.2), ancho=0.09)
        # Jardinera bajo la ventana.
        p.box(0.1, 1.0, 0.4, 0.58, -0.28, -0.06, "MaderaAldea")
        p.box(0.13, 0.97, 0.55, 0.6, -0.25, -0.08, "TierraHuerto")
        for xx in (0.2, 0.9):
            p.box(xx - 0.03, xx + 0.03, 0.24, 0.4, -0.2, -0.05, "MaderaAldeaOscura")
    flores(p, (x0 + 0.55, 0.6, z0 - 0.17), 0.3, 10, cuantas=13, alto=0.22)
    for z in (z0,):
        poste(p, x0, z, -1.5, alero - 0.04, lado=0.18)
    # Lados que no se ven.
    with pared(p, (x0, z1), (x0, z0)) as largo:
        p.box(-0.2, largo + 0.2, tirante, tirante + 0.15, -0.08, 0.03, "EntramadoAldea")
        madero(p, largo / 2 - 0.07, largo / 2 + 0.07, tirante + 0.15, cumbre - 0.25, sale=0.06)
    with pared(p, (x1, z1), (x0, z1)) as largo:
        madero(p, 0.0, largo, tirante, tirante + 0.13, sale=0.06)
        for i in range(3):
            xa = 0.4 + 0.48 * i / 3
            p.box(xa + 0.005, xa + 0.155, 0.3, 1.2, -0.035, 0.02, "MaderaAldea" if i % 2 else "MaderaAldeaClara")
    return p


def casa_piedra():
    """Casa de piedra: muros altos de mampostería, hastial con entramado y faldón largo hasta el agua.

    En la pintura (det-casa-piedra.jpg) el hastial mira abajo a la izquierda y el alero del porche abajo a la
    derecha: **vista iso, giro −45°** (el §2 dice −35°). El tejado es asimétrico: la cumbrera va a 0,72 m del
    frente y el faldón de atrás baja 2,5 m hasta casi el agua. Medida con la cámara de la pintura: 3,22 de
    hastial, alero del frente a 2,06, cumbrera a 2,56 y alero de atrás a 0,30. En la pintura mide 3,2 m a lo
    largo de la cumbrera; aquí mide 2,8, con el hastial izquierdo en su sitio pintado, porque por detrás de su
    punta derecha baja la «Bajada a la compuerta» (que no está en la pintura) y más allá pasa la subida al risco.
    El porche queda en la esquina derecha del frente: de él sale la «Pasarela de la compuerta».

    Rasgos:
    1. Hastial izquierdo de piedra con dos ventanas encendidas (una alta, sobre el arco; otra baja, a ras de
       agua, bajo el faldón largo) y un arco a ras de agua con dovelas.
    2. Triángulo de arriba: tirante, pendolón que cuelga por debajo del tirante y paño de yeso.
    3. Faldón de atrás largo, hasta casi el agua; su tabla de borde, con las tejas de canto, baja en diagonal
       por todo el hastial.
    4. Tronco de cumbrera asomando y teja de caballete muy grande, con una mata de musgo que cuelga.
    5. Poste de madera en la esquina del frente sobre un machón de sillares grandes y claros.
    6. Porche abierto al frente, con poste y suelo de tablas a la altura de la pasarela de la compuerta (1,05).
    7. Hiedra que baja por el muro en tiras.
    8. Faldón del frente corto, de cuatro hiladas, con manchas de musgo.
    """
    p = piece("Casa_Piedra")
    x0, x1, z0, z1 = -1.4, 1.4, -1.61, 1.61
    zc, alero, cumbre, alero_t = -0.89, 2.06, 2.56, 0.30
    pf = (cumbre - alero) / (zc - z0)
    pt = (cumbre - alero_t) / (z1 - zc)

    # Cuerpo de piedra: entero por detrás del porche; delante, el machón, el antepecho y el dintel.
    zk = zc + (cumbre - alero) / pt                    # hasta aquí la tapa del cuerpo es plana
    fp = z0 + 0.7                                      # fondo del porche
    xp0, xp1 = x0 + 1.1, x1 - 0.15                     # hueco del porche (queda el poste de la esquina)
    p.hull([(x, y, z) for x in (x0, x1) for (y, z) in ((-1.5, fp), (-1.5, z1), (alero - 0.05, fp), (alero_t - 0.05, z1), (alero - 0.05, zk))], "PiedraAldea")
    p.box(x0, xp0, -1.5, alero - 0.05, z0, fp, "PiedraAldea")
    p.box(xp0, x1, -1.5, 0.93, z0, fp, "PiedraAldea")
    p.box(xp0, x1, alero - 0.2, alero - 0.05, z0, fp, "PiedraAldea")
    p.box(xp0, x1, 0.93, alero - 0.2, fp - 0.025, fp + 0.01, "PiedraAldeaOscura")
    p.box(xp0, xp0 + 0.02, 0.97, alero - 0.2, z0 + 0.04, fp, "PiedraAldeaOscura")
    p.box(xp0, x1, alero - 0.22, alero - 0.2, z0 + 0.04, fp, "PiedraAldeaOscura")
    for i in range(3):                                 # puerta de tablas al fondo del porche
        xa = xp0 + 0.2 + 0.5 * i / 3
        p.box(xa + 0.005, xa + 0.162, 0.97, 1.75, fp - 0.06, fp - 0.02, "MaderaAldeaOscura" if i % 2 else "MaderaAldea")
    cuerpo_hastial(p, x0, x1, z0, z1, alero, cumbre, zc=zc, z_fin=zk)

    tj = tejado2(p, x0, x1, z0, z1, alero, cumbre, 81, zc=zc, alero_t=alero_t, vuelo=0.25, vuelo_t=0.2, vuelo_h=(0.2, 0.2), musgo=0.03,
                 teja=0.3, fila=0.25, teja_t=0.4, fila_t=0.36, faltan=0.0, sueltas=1, pieza=0.42, radio=0.14, comba=0.03,
                 vetas=[(0.16, 0.55, 1.0, 0.2)])
    ff = tj["ff"]
    # 4. Mata de musgo que cuelga junto a la punta de la cumbrera.
    mancha_musgo(p, ff, 0.17, 0.82, 0.2, 261, largo=1.5, bulto=0.13, puntas=13)
    mancha_musgo(p, ff, 0.22, 0.45, 0.13, 262, largo=1.5, bulto=0.09)
    mancha_musgo(p, ff, 0.12, 1.02, 0.14, 265, largo=1.0, bulto=0.12)
    mancha_musgo(p, ff, 0.78, 0.6, 0.1, 263)
    fleco(p, [tuple(ff.punto(0.12 + 0.14 * i / 4, 0.24) + ff.n * 0.12) for i in range(5)], 266, largo=0.2, fuera=(0, -0.5, -1))

    # 1 y 2. Hastial izquierdo (x local: 0 = atrás, donde el faldón largo llega al agua; 3,22 = esquina del frente).
    with pared(p, (x0, z1), (x0, z0)) as largo:
        xa = z1 - zc                                    # bajo la cumbrera
        tirante = 1.72

        def techo(x):
            return min(tirante, alero_t + pt * x - 0.04)

        h1 = (2.25 - 0.28, 2.25 + 0.28, 0.9, 1.52)
        h2 = (1.03 - 0.25, 1.03 + 0.25, -0.02, 0.42)
        h3 = arco2(p, 2.28, -0.35, 0.66, 0.7, 7, canto=0.17)
        muro_sillares(p, largo - 0.1, -0.45, tirante, 84, huecos=[h1, h2, h3], techo=techo, esquinas=(False, False), x0=0.05, hilada=0.23, piedra=0.38)
        ventana2(p, 2.25, 1.2, 0.38, 0.42, luz=True, marco=0.07, sale=0.07, mat_marco="PiedraAldea", mat_cruz="EntramadoAldea")
        ventana2(p, 1.03, 0.19, 0.34, 0.3, luz=True, marco=0.06, sale=0.065, repisa=False)
        xt = (tirante - alero_t) / pt
        p.box(xt - 0.12, largo + 0.24, tirante, tirante + 0.16, -0.1, 0.03, "EntramadoAldea")         # tirante
        madero(p, xa - 0.09, xa + 0.09, tirante - 0.2, cumbre - 0.22, sale=0.075)                     # pendolón, con la punta por debajo
        p.hull([(xa - 0.09, tirante - 0.2, zz) for zz in (-0.075, 0.03)] + [(xa + 0.09, tirante - 0.2, zz) for zz in (-0.075, 0.03)]
               + [(xa, tirante - 0.32, zz) for zz in (-0.075, 0.03)], "EntramadoAldea")
        riostra(p, (xa - 0.62, tirante + 0.17), (xa - 0.09, tirante + 0.5), ancho=0.1)
        hiedra(p, [(1.75, 1.7, -0.06), (1.72, 1.2, -0.06), (1.68, 0.5, -0.06)], 11, hojas=18, tam=0.09, ancho=0.07)
        hiedra(p, [(2.85, 1.7, -0.06), (2.88, 1.1, -0.06), (2.86, 0.6, -0.06)], 12, hojas=14, tam=0.085, ancho=0.06)
        hiedra(p, [(0.5, 0.65, -0.06), (0.46, 0.1, -0.06)], 13, hojas=8, tam=0.085, ancho=0.07)
        hiedra(p, [(2.0, 1.85, -0.07), (2.0, 1.5, -0.07)], 14, hojas=5, tam=0.08, ancho=0.05)
    # 5. Poste de madera de la esquina, sobre el machón.
    poste(p, x0 - 0.02, z0 - 0.02, 0.82, alero - 0.03, lado=0.2)

    # 5 y 6. Frente (x local: 0 = esquina izquierda): machón de sillares grandes y porche abierto en la esquina.
    with pared(p, (x0, z0), (x1, z0)) as largo:
        muro_sillares(p, 1.1, -0.45, alero - 0.17, 85, hilada=0.3, piedra=0.42, sale=0.065, esquinas=(True, True), claras=0.85, x0=0.0)
        muro_sillares(p, largo, -0.45, 0.92, 87, hilada=0.24, piedra=0.38, esquinas=(False, True), x0=1.1)
        madero(p, 0.0, largo + 0.05, alero - 0.17, alero - 0.03, sale=0.07)
        madero(p, 1.12, 1.28, 0.9, alero - 0.17, sale=0.09)                                              # poste junto al machón
        riostra(p, (1.28, alero - 0.5), (1.56, alero - 0.17), ancho=0.09, sale=0.07)
    poste(p, x1 - 0.08, z0 + 0.06, 0.9, alero - 0.03, lado=0.18)                                         # poste de la esquina
    viga(p, (x1 - 0.08, alero - 0.1, z0 + 0.06), (x1 - 0.08, alero - 0.1, fp + 0.05), 0.12, 0.14, "EntramadoAldea")
    viga(p, (x1 - 0.08, alero - 0.5, z0 + 0.1), (x1 - 0.08, alero - 0.17, z0 + 0.4), 0.07, 0.09, "EntramadoAldea")
    # Suelo del porche, a 1,03: sale 0,45 m por delante, hasta el arranque de la pasarela de la compuerta (1,05).
    for i in range(7):
        tabla(p, (xp0, z0 - 0.38 + 0.18 * i), (x1 + 0.02, z0 - 0.38 + 0.18 * i), 0.17, 0.06, "MaderaAldea" if i % 2 else "MaderaAldeaClara",
              y=0.97, semilla=60 + i)
    viga(p, (xp0, 0.9, z0 - 0.36), (x1, 0.9, z0 - 0.36), 0.1, 0.13, "MaderaAldeaOscura")
    for (x, sem) in ((xp0 + 0.08, 61), (x1 - 0.08, 62)):
        pilote(p, x, z0 - 0.36, 0.9, sem, lado=0.15)
    with pared(p, (x1, z0), (x1, z1)) as largo:
        p.box(0.7, zk - z0 - 0.1, 1.72, 1.88, -0.09, 0.03, "EntramadoAldea")
        madero(p, zc - z0 - 0.09, zc - z0 + 0.09, 1.88, cumbre - 0.22, sale=0.07)
        muro_sillares(p, largo - 0.1, -0.45, 1.6, 88, techo=lambda x: min(1.6, cumbre - pt * (x + z0 - zc) - 0.06) if x + z0 > zc else 1.6,
                      esquinas=(False, False), x0=0.72, hilada=0.26, piedra=0.4)
    return p


def _casa_baja(p, x0, x1, z0, z1, suelo, alero, cumbre, semilla, hastial, luz, ventanas_frente, ventana_hastial):
    """Cuerpo común de las casas bajas: entramado sobre pilotes con el suelo a la altura de la pasarela alta. El
    tejado lo pone cada una. `ventanas_frente` = [(x local, y, ancho, alto)]; `ventana_hastial` = (x local, y, ancho, alto)."""
    p.box(x0, x1, suelo - 0.18, alero - 0.05, z0, z1, "YesoAldea")
    cuerpo_hastial(p, x0, x1, z0, z1, alero, cumbre)
    for (x, z, s) in ((x0, z0, 1), (x1, z0, 2), (x1, z1, 3), (x0, z1, 4)):
        poste(p, x, z, suelo - 0.2, alero - 0.04, lado=0.17)
        pilote(p, x, z, suelo - 0.18, semilla + s, lado=0.16)
    for (xa, xb) in ((x0, x0 + 0.42), (x1, x1 - 0.42)):                                               # jabalcones de los pilotes
        viga(p, (xa, suelo - 0.62, z0), (xb, suelo - 0.22, z0), 0.06, 0.08, "MaderaAldeaOscura")
    for (za, zb) in ((z0, z0 + 0.42), (z1, z1 - 0.42)):
        for x in (x0, x1):
            viga(p, (x, suelo - 0.62, za), (x, suelo - 0.22, zb), 0.06, 0.08, "MaderaAldeaOscura")
    with pared(p, (x0, z0), (x1, z0)) as largo:
        madero(p, -0.1, largo + 0.1, suelo - 0.2, suelo, sale=0.065)
        madero(p, 0.0, largo, alero - 0.15, alero - 0.03, sale=0.065)
        ocupado = []
        for (x, y, w, h) in ventanas_frente:
            ventana2(p, x, y, w, h, luz=False, marco=0.05, sale=0.06, repisa=False)
            madero(p, x - w / 2 - 0.16, x - w / 2 - 0.06, suelo, alero - 0.15, sale=0.055)
            madero(p, x + w / 2 + 0.06, x + w / 2 + 0.16, suelo, alero - 0.15, sale=0.055)
            madero(p, x - w / 2 - 0.06, x + w / 2 + 0.06, y - h / 2 - 0.14, y - h / 2 - 0.05, sale=0.05)
            ocupado.append((x - w / 2 - 0.2, x + w / 2 + 0.2))
        for (xa, xb) in ((0.12, 0.5), (largo - 0.12, largo - 0.5)):
            if not any(a < (xa + xb) / 2 < b for (a, b) in ocupado):
                riostra(p, (xa, suelo + 0.04), (xb, alero - 0.2), ancho=0.09)
    lado = ((x0, z1), (x0, z0)) if hastial == "izquierdo" else ((x1, z0), (x1, z1))
    with pared(p, *lado) as largo:
        madero(p, -0.1, largo + 0.1, suelo - 0.2, suelo, sale=0.065)
        p.box(-0.24, largo + 0.24, alero - 0.14, alero + 0.03, -0.09, 0.03, "EntramadoAldea")
        madero(p, largo / 2 - 0.07, largo / 2 + 0.07, alero + 0.03, cumbre - 0.2, sale=0.06)
        x, y, w, h = ventana_hastial
        ventana2(p, x, y, w, h, luz=luz, marco=0.06, sale=0.065, mat_marco="EntramadoAldea" if luz else "MaderaAldeaClara")
        madero(p, 0.08, largo - 0.08, y - h / 2 - 0.2, y - h / 2 - 0.1, sale=0.05)
    otro = ((x1, z0), (x1, z1)) if hastial == "izquierdo" else ((x0, z1), (x0, z0))
    for lado2 in (otro, ((x1, z1), (x0, z1))):
        with pared(p, *lado2) as largo:
            madero(p, -0.1, largo + 0.1, suelo - 0.2, suelo, sale=0.06)
            madero(p, 0.0, largo, alero - 0.15, alero - 0.03, sale=0.06)
            madero(p, largo / 2 - 0.06, largo / 2 + 0.06, suelo, alero - 0.15)


def casa_baja_a():
    """Casa baja A: la de la izquierda bajo la casa del relojero. Casi solo se ve su tejado.

    En la pintura (det-casas-bajas.jpg, mitad izquierda) el alero mira al frente y algo a la derecha y el
    hastial a la izquierda: **vista iso, giro −22°** (el §2 dice +20°). Cuerpo de 1,9 × 1,5 sobre pilotes, con
    el suelo a la altura de la pasarela alta (1,35), que le pasa por delante a 13 cm; alero a 2,27 y cumbrera a
    2,53 (tejado tendido, 19°: con más pendiente no cabe en lo pintado).

    Rasgos: tejado tendido de tejas pequeñas, cinco hiladas, con tejas verdosas; caballete gris en la punta
    izquierda, que vuela sobre un poste; frente de entramado con una ventana apagada entre pies derechos;
    hastial izquierdo con ventana de cerco claro; dos puntales claros apoyados en el alero.
    """
    p = piece("Casa_Baja_A")
    x0, x1, z0, z1 = -0.94, 0.94, -0.73, 0.73
    suelo, alero, cumbre = 1.35, 2.27, 2.53
    _casa_baja(p, x0, x1, z0, z1, suelo, alero, cumbre, 91, "izquierdo", False, [(0.72, 1.8, 0.22, 0.3), (1.38, 1.8, 0.2, 0.3)], (0.5, 1.72, 0.26, 0.26))
    tj = tejado2(p, x0, x1, z0, z1, alero, cumbre, 91, vuelo=0.25, vuelo_h=(0.44, 0.2), teja=0.23, fila=0.22, musgo=0.05, pieza=0.3, radio=0.105,
                 caballete_viejo=(0.0, 0.3), viejas=[(0.0, 0.22, 0.55, 1.0, 0.7)], faltan=0.0, sueltas=1, comba=0.03, comba_cumbre=0.03,
                 vetas=[(0.3, 0.3, 0.6, 0.12), (0.72, 0.1, 0.35, 0.12)])
    # Poste que sostiene la punta izquierda de la cumbrera.
    pilote(p, x0 - 0.36, 0.0, cumbre - 0.22, 96, lado=0.15)
    viga(p, (x0 - 0.36, alero - 0.1, 0.0), (x0, alero - 0.1, 0.0), 0.08, 0.1, "EntramadoAldea")
    # Puntales claros apoyados en el alero; bajan hasta el agua (la pasarela alta les pasa por medio, a 1,35).
    viga(p, (x0 + 0.08, 2.17, z0 - 0.17), (x0 + 1.06, -0.3, z0 - 1.26), 0.1, 0.055, "MaderaAldeaClara", sesgo=0.03, semilla=5, arriba=(0, 0, -1))
    viga(p, (x1 - 0.26, 2.32, z0 + 0.19), (x1 + 0.06, -0.3, z0 - 1.47), 0.1, 0.055, "MaderaAldeaClara", sesgo=0.03, semilla=6, arriba=(0, 0, -1))
    return p


def casa_baja_b():
    """Casa baja B: la de la derecha bajo la casa del relojero, con la ventana encendida en el hastial.

    En la pintura (det-casas-bajas.jpg, mitad derecha) el hastial mira abajo a la derecha: **vista este,
    giro +49°** (el §2 dice −30°). Cuerpo de 1,9 × 1,8 sobre pilotes, suelo a 1,05, alero a 1,92 y cumbrera a
    2,33. En la pintura su hastial arranca donde el plano pone el eje de la pasarela alta: para no pisarla va
    1,4 m más al norte que lo pintado y 0,3 m más baja, y en la captura su tejado queda unos 14 px más alto.

    Rasgos: gran mancha de musgo que baja de la cumbrera por la mitad derecha del faldón; hastial con tirante,
    pendolón y ventana encendida grande; tablas de borde gruesas, tronco de cumbrera y teja de caballete muy
    grande; trepadoras a los lados de la ventana; frente con ventana apagada; tejas pequeñas, seis hiladas.
    """
    p = piece("Casa_Baja_B")
    x0, x1, z0, z1 = -0.95, 0.95, -0.9, 0.9
    suelo, alero, cumbre = 1.05, 1.92, 2.33
    _casa_baja(p, x0, x1, z0, z1, suelo, alero, cumbre, 95, "derecho", True, [(1.25, 1.42, 0.3, 0.28)], (0.9, 1.37, 0.4, 0.48))
    tj = tejado2(p, x0, x1, z0, z1, alero, cumbre, 95, vuelo=0.25, vuelo_h=(0.2, 0.2), teja=0.23, fila=0.22, musgo=0.04, pieza=0.32, radio=0.115,
                 faltan=0.0, sueltas=1, comba=0.03, comba_cumbre=0.03, vetas=[(0.72, 0.55, 1.0, 0.2), (0.86, 0.6, 1.0, 0.15)])
    ff = tj["ff"]
    for i, (u, v, r) in enumerate(((0.72, 0.9, 0.17), (0.84, 0.74, 0.15), (0.62, 0.72, 0.11))):
        mancha_musgo(p, ff, u, v, r, 280 + i, largo=1.3, bulto=0.07)
    with pared(p, (x1, z0), (x1, z1)):
        hiedra(p, [(0.42, 1.65, -0.05), (0.4, 1.3, -0.05), (0.43, 1.05, -0.05)], 14, hojas=10, tam=0.08, ancho=0.06)
        hiedra(p, [(1.42, 1.7, -0.05), (1.45, 1.3, -0.05), (1.42, 1.08, -0.05)], 15, hojas=10, tam=0.08, ancho=0.06)
    return p


def casa_norte():
    """Casa del norte: dos cuerpos con sus tejados escalonados, hundida hasta el tirante, y chimenea a la izquierda.

    En la pintura (det-casa-norte.jpg) los hastiales miran abajo a la derecha: **vista este, giro +44°** (el §2
    dice +35°). El origen es el centro de la planta de los dos cuerpos. Cuerpo principal de 1,36 × 1,72 (alero
    0,97, cumbrera 1,40) y cuerpo bajo de 1,3 × 1,64 (alero 0,70, cumbrera 1,10), a su derecha y algo adelantado.

    Rasgos: tejado alto a la izquierda y tejado bajo, muy musgoso, a la derecha; chimenea de sillares en la
    punta izquierda, más alta que la cumbrera; tablas de borde gruesas y troncos de cumbrera; hastial bajo con
    tirante, pendolón, postes de esquina y ventana encendida a ras de agua; trozo de tejado gris caído hacia el
    agua delante del cuerpo bajo; tejas pequeñas.
    """
    p = piece("Casa_Norte")
    # Cuerpo principal.
    x0, x1, z0, z1 = -1.33, 0.03, -0.77, 0.95
    alero, cumbre = 0.97, 1.40
    p.box(x0, x1, -1.5, alero - 0.05, z0, z1, "PiedraAldea")
    cuerpo_hastial(p, x0, x1, z0, z1, alero, cumbre)
    tejado2(p, x0, x1, z0, z1, alero, cumbre, 101, vuelo=0.25, vuelo_h=(0.1, 0.2), teja=0.25, fila=0.24, musgo=0.05, pieza=0.32, radio=0.115,
            faltan=0.0, sueltas=1, troncos=(False, True), tablas=(False, True), vetas=[(0.45, 0.6, 1.0, 0.15), (0.75, 0.0, 0.3, 0.15)])
    with pared(p, (x1, z0), (x1, z1)) as largo:
        p.box(-0.24, largo + 0.24, alero - 0.12, alero + 0.05, -0.09, 0.03, "EntramadoAldea")
        madero(p, largo / 2 - 0.07, largo / 2 + 0.07, alero + 0.05, cumbre - 0.2, sale=0.06)
    with pared(p, (x0, z0), (x1, z0)) as largo:
        muro_sillares(p, largo, -0.45, alero - 0.15, 102, esquinas=(True, False), hilada=0.21, piedra=0.32)
        madero(p, 0.0, largo, alero - 0.15, alero - 0.03, sale=0.06)
    # Cuerpo bajo, a la derecha y algo adelantado.
    a0, a1, b0, b1 = 0.03, 1.33, -0.95, 0.69
    al2, cu2 = 0.70, 1.10
    p.box(a0, a1, -1.5, al2 - 0.05, b0, b1, "PiedraAldea")
    cuerpo_hastial(p, a0, a1, b0, b1, al2, cu2)
    t2 = tejado2(p, a0, a1, b0, b1, al2, cu2, 105, vuelo=0.25, vuelo_h=(0.0, 0.2), teja=0.25, fila=0.24, musgo=0.08, pieza=0.32, radio=0.115,
                 faltan=0.0, sueltas=1, tablas=(False, True), troncos=(False, True), vetas=[(0.4, 0.3, 0.8, 0.15), (0.68, 0.0, 0.3, 0.15)])
    mancha_musgo(p, t2["ff"], 0.42, 0.6, 0.13, 291, largo=1.4, bulto=0.06)
    with pared(p, (a1, b0), (a1, b1)) as largo:
        zm = largo / 2
        hv = (zm - 0.25, zm + 0.25, -0.1, 0.46)
        muro_sillares(p, largo - 0.1, -0.45, al2 - 0.1, 106, huecos=[hv], esquinas=(False, False), x0=0.1, hilada=0.2, piedra=0.3)
        ventana2(p, zm, 0.2, 0.34, 0.4, luz=True, marco=0.06, sale=0.065, repisa=False)
        p.box(-0.24, largo + 0.24, al2 - 0.12, al2 + 0.05, -0.09, 0.03, "EntramadoAldea")
        madero(p, zm - 0.07, zm + 0.07, al2 + 0.05, cu2 - 0.2, sale=0.06)
    for z in (b0, b1):
        poste(p, a1, z, -1.5, al2 - 0.04, lado=0.17)
    with pared(p, (a0, b0), (a1, b0)) as largo:
        muro_sillares(p, largo - 0.1, -0.45, al2 - 0.15, 107, esquinas=(False, False), hilada=0.2, piedra=0.3)
        madero(p, 0.0, largo, al2 - 0.15, al2 - 0.03, sale=0.06)
    # Trozo de tejado gris caído hacia el agua, delante del cuerpo bajo.
    fk = Faldon((a0 + 0.05, -0.12, b0 - 0.7), (a0 + 0.8, -0.12, b0 - 0.62), (a0 + 0.05, 0.42, b0 - 0.08), (a0 + 0.8, 0.42, b0 - 0.08), semilla=108)
    faldon2(p, fk, 108, teja=0.25, fila=0.24, musgo=0.1, faltan=0.0, sueltas=0, mats=["TejaVieja", "TejaVieja", "TejaOscura"])
    mancha_musgo(p, fk, 0.5, 0.45, 0.12, 293, largo=1.0, bulto=0.05)
    # Chimenea en la punta izquierda, por delante de la cumbrera.
    chimenea2(p, x0 - 0.27, -0.41, -1.5, 1.64, 9, lado=0.5, hilada=0.24, desde=-0.3)
    return p


def casa_oeste_a():
    """Casa del oeste A: solo el tejado sobre postes, la más pequeña; queda detrás y a la izquierda de la B.

    En la pintura (det-casas-oeste.jpg, arriba a la izquierda) el hastial abierto mira abajo a la derecha:
    **vista este, giro +40°**. Planta de 1,1 × 1,1 (el catálogo dice 2,6 × 2,4): no cabe más entre el peñasco
    del refugio, la orilla y la casa B. Alero a 1,20 y cumbrera a 1,48. Va 0,6 m al oeste y 1,8 m al sur de
    lo pintado (allí está el peñasco), y en la captura su tejado queda unos 30 px más bajo.

    Rasgos: tejado sobre cuatro postes; hastial abierto con tirante, pendolón, jabalcones y tronco de
    cumbrera; fondo oscuro de tablas viejas por detrás y por la izquierda; caballete gris desteñido; hiladas de
    abajo grises; musgo que cuelga del alero por la izquierda; tejas pequeñas.
    """
    p = piece("Casa_Oeste_A")
    x0, x1, z0, z1 = -0.55, 0.55, -0.55, 0.55
    alero, cumbre = 1.20, 1.48
    tj = tejado2(p, x0, x1, z0, z1, alero, cumbre, 111, vuelo=0.25, vuelo_h=(0.2, 0.2), teja=0.23, fila=0.22, musgo=0.08, pieza=0.3, radio=0.105,
                 caballete_viejo=(0.0, 0.75), viejas=[(0.0, 1.0, 0.0, 0.3, 0.7), (0.0, 0.4, 0.3, 1.0, 0.3)], cabezas=False, faltan=0.03, sueltas=1,
                 comba=0.04, comba_cumbre=0.03, vetas=[(0.12, 0.0, 0.45, 0.2)])
    ff = tj["ff"]
    for (x, z, s) in ((x0, z0, 1), (x1, z0, 2), (x1, z1, 3), (x0, z1, 4)):
        pilote(p, x, z, alero - 0.02, 110 + s, lado=0.16)
    for x in (x0, x1):
        viga(p, (x, alero - 0.07, z0 - 0.2), (x, alero - 0.07, z1 + 0.2), 0.11, 0.14, "EntramadoAldea")       # tirantes
        viga(p, (x, alero, 0.0), (x, cumbre - 0.18, 0.0), 0.09, 0.1, "EntramadoAldea")                          # pendolones
    for z in (z0, z1):
        viga(p, (x0 - 0.1, alero - 0.1, z), (x1 + 0.1, alero - 0.1, z), 0.1, 0.12, "EntramadoAldea")
    for (za, zb) in ((z0, z0 + 0.3), (z1, z1 - 0.3)):                                                          # jabalcones del hastial
        viga(p, (x1, alero - 0.48, za), (x1, alero - 0.14, zb), 0.07, 0.09, "EntramadoAldea")
    viga(p, (x0, alero - 0.48, z0), (x0 + 0.3, alero - 0.14, z0), 0.07, 0.09, "EntramadoAldea")
    viga(p, (x1, alero - 0.48, z0), (x1 - 0.3, alero - 0.14, z0), 0.07, 0.09, "EntramadoAldea")
    viga(p, (x0, 0.45, z0), (x0, 0.45, z1), 0.07, 0.1, "MaderaAldeaOscura")                                    # travesaños bajos
    viga(p, (x0, 0.5, z1), (x1, 0.5, z1), 0.07, 0.1, "MaderaAldeaOscura")
    # Tablas viejas por detrás y por la izquierda: desde el lago el interior se ve oscuro, no el cielo.
    rng = random.Random(113)
    for i in range(6):
        xa = x0 + 0.06 + (x1 - x0 - 0.12) * i / 6
        p.box(xa + 0.01, xa + (x1 - x0 - 0.12) / 6 - 0.01, rng.uniform(-0.3, 0.25), alero - 0.12, z1 - 0.05, z1 - 0.01, "MaderaAldeaOscura")
    for i in range(6):
        za = z0 + 0.06 + (z1 - z0 - 0.12) * i / 6
        p.box(x0 + 0.01, x0 + 0.05, rng.uniform(-0.3, 0.4), alero - 0.12, za + 0.01, za + (z1 - z0 - 0.12) / 6 - 0.01, "MaderaAldeaOscura")
    p.hull([(xx, yy, zz) for xx in (x0 + 0.02, x0 + 0.06) for (yy, zz) in ((alero - 0.1, z0 + 0.1), (alero - 0.1, z1 - 0.1), (cumbre - 0.14, 0.0))],
           "MaderaAldeaOscura")
    mancha_musgo(p, ff, 0.14, 0.14, 0.16, 301, largo=1.0, bulto=0.08)
    fleco(p, [tuple(ff.punto(0.0 + 0.42 * i / 5, -0.04) + ff.n * 0.08) for i in range(6)], 84, largo=0.28, ancho=0.07)
    fleco(p, [(x0 - 0.2, alero - 0.2, z0 - 0.22), (x0 - 0.2, alero - 0.02, z0 + 0.25)], 87, largo=0.22, fuera=(-1, 0, 0))
    return p


def casa_oeste_b():
    """Casa del oeste B: de piedra, hundida, con el hastial de la ventana encendida hacia el lago.

    En la pintura (det-casas-oeste.jpg, derecha) el hastial mira abajo a la derecha: **vista este, giro +46°**.
    Planta de 2,2 × 1,34 (el catálogo dice 4,0 × 3,0), alero a 1,05 y cumbrera a 1,38. Va 1 m al sur de lo
    pintado, para quedar entera fuera del peñasco del refugio, y 0,2 m más alta de lo que pide la pintura: en la
    captura su tejado queda unos 10 px más bajo.

    Rasgos: hastial con tirante, pendolón, tronco de cumbrera y teja de caballete muy grande; ventana
    encendida casi a ras de agua; postes de esquina; faldón del frente vencido, con las hiladas de abajo grises
    que siguen hasta el agua en su mitad izquierda; mata de musgo amarillento sobre el caballete; una laja
    caída junto a la esquina.
    """
    p = piece("Casa_Oeste_B")
    x0, x1, z0, z1 = -1.1, 1.1, -0.67, 0.67
    alero, cumbre = 1.05, 1.38
    pf = (cumbre - alero) / (0.0 - z0)
    p.box(x0, x1, -1.5, alero - 0.05, z0, z1, "PiedraAldea")
    cuerpo_hastial(p, x0, x1, z0, z1, alero, cumbre)
    tj = tejado2(p, x0, x1, z0, z1, alero, cumbre, 121, vuelo=0.25, vuelo_h=(0.2, 0.2), teja=0.24, fila=0.23, musgo=0.05, pieza=0.34, radio=0.12,
                 comba=0.06, comba_cumbre=0.03, faltan=0.0, sueltas=1, viejas=[(0.0, 0.5, 0.0, 0.35, 0.75)],
                 vetas=[(0.3, 0.0, 0.3, 0.15), (0.62, 0.75, 1.0, 0.2)])
    ff = tj["ff"]
    mancha_musgo(p, ff, 0.6, 1.0, 0.16, 311, largo=0.7, bulto=0.1)
    mancha_musgo(p, ff, 0.52, 0.86, 0.1, 312, largo=1.2, bulto=0.06)
    # Hiladas de abajo, grises, que siguen hasta el agua en la mitad izquierda del frente.
    e0, e1 = ff.punto(0.0, 0.0), ff.punto(0.46, 0.0)
    baja = Vector((0.0, -pf * 0.62 - 0.1, -0.62))
    fk = Faldon(tuple(e0 + baja), tuple(e1 + baja * 0.8), tuple(e0 + ff.n * 0.0), tuple(e1), semilla=122, comba=0.03)
    faldon2(p, fk, 122, teja=0.24, fila=0.23, musgo=0.12, faltan=0.04, sueltas=1, mats=["TejaVieja", "TejaVieja", "TejaOscura", "TejaRoja"])
    p.frustum(tuple(e1 + baja * 0.8 + Vector((0.05, -0.02, 0.0))), (0.0, 0.0, 1.0), 0.07, 0.07, 0.25, 7, "MaderaAldea", smooth=True)
    for (x, sem) in ((x0 + 0.05, 125), (x0 + 0.95, 126)):
        pilote(p, x, z0 - 0.75, 0.38, sem, lado=0.14)
    # Laja caída junto a la esquina del hastial.
    viga(p, (x1 - 0.5, 0.92, z0 - 0.3), (x1 - 0.42, 0.45, z0 - 0.52), 0.34, 0.05, "TejaVieja", sesgo=0.03, semilla=7, arriba=(1, 0, 0))
    with pared(p, (x1, z0), (x1, z1)) as largo:
        zm = largo / 2
        hv = (zm - 0.23, zm + 0.23, 0.12, 0.72)
        muro_sillares(p, largo - 0.1, -0.45, alero - 0.1, 123, huecos=[hv], esquinas=(False, False), x0=0.1, hilada=0.2, piedra=0.3)
        ventana2(p, zm - 0.03, 0.42, 0.3, 0.4, luz=True, marco=0.06, sale=0.065, repisa=False)
        p.box(-0.24, largo + 0.24, alero - 0.12, alero + 0.05, -0.09, 0.03, "EntramadoAldea")
        madero(p, zm - 0.07, zm + 0.07, alero + 0.05, cumbre - 0.2, sale=0.06)
        hiedra(p, [(largo - 0.16, 0.8, -0.05), (largo - 0.14, 0.3, -0.05)], 16, hojas=6, tam=0.07)
    for z in (z0, z1):
        poste(p, x1, z, -1.5, alero - 0.04, lado=0.17)
    with pared(p, (x0, z0), (x1, z0)) as largo:
        muro_sillares(p, largo - 0.1, -0.45, alero - 0.15, 124, esquinas=(True, False), hilada=0.2, piedra=0.3)
        madero(p, 0.0, largo, alero - 0.15, alero - 0.03, sale=0.06)
    with pared(p, (x0, z1), (x0, z0)) as largo:
        p.box(-0.2, largo + 0.2, alero - 0.12, alero + 0.05, -0.08, 0.03, "EntramadoAldea")
        madero(p, largo / 2 - 0.07, largo / 2 + 0.07, alero + 0.05, cumbre - 0.2, sale=0.06)
    return p


def cabana_refugio():
    """Cabaña del refugio: en tierra, en la terraza del noroeste. Origen en su suelo (2,3 m sobre el agua).

    En la pintura (det-cabana.jpg) se ve casi de frente, con un poco del costado izquierdo: **vista iso,
    giro −18°** (el §2 dice −15°). Planta de 2,35 × 1,8 (el catálogo dice 3,6 × 2,8), muro de 1,6 y cumbrera a
    2,14. El tejado vuela 0,4 m por la izquierda, sobre el lado del toldo.

    Rasgos:
    1. Frente de entramado: postes de esquina, solera, dintel corrido a 1,1 m y carrera bajo el alero.
    2. Puerta a la izquierda, baja, con un aspa clara en el cuarterón de arriba y tablas abajo.
    3. Peldaño de piedra en dos alturas delante de la puerta.
    4. Ventana encendida a la derecha de la puerta, con cerco grueso y repisa.
    5. Tejado de once tejas por hilada y cinco hiladas, con caballete.
    6. Banda de musgo en la mitad izquierda del alero, que cuelga.
    7. Chimenea de sillares que sale del faldón del frente, a la izquierda, más alta que la cumbrera.
    8. Farol encendido colgado de un brazo en el costado izquierdo.
    9. Zócalo bajo de piedra; paño derecho con riostra.
    El humo va en pieza aparte (`Cabana_Refugio_Humo`, mismo origen).
    """
    p = piece("Cabana_Refugio")
    x0, x1, z0, z1 = -1.175, 1.175, -0.9, 0.9
    muro, cumbre = 1.6, 2.14
    pf = (cumbre - muro) / (0.0 - z0)
    p.box(x0, x1, 0.12, muro - 0.05, z0, z1, "YesoAldea")
    cuerpo_hastial(p, x0, x1, z0, z1, muro, cumbre)
    # 9. Zócalo de piedra.
    rng = random.Random(5)
    for (a, b) in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
        with pared(p, a, b) as largo:
            n = max(2, round(largo / 0.42))
            for i in range(n):
                bloque(p, (largo * (i + 0.5) / n, 0.07, 0.04), (largo / n - 0.015, 0.14, 0.2), rng.choice(PIEDRAS), bisel=0.02, azar=0.008, semilla=i)

    # 7. Chimenea y 5. tejado.
    cx, cz, lado = -0.655, -0.3, 0.5
    tj = tejado2(p, x0, x1, z0, z1, muro, cumbre, 131, vuelo=0.25, vuelo_h=(0.4, 0.14), teja=0.27, fila=0.27, musgo=0.03,
                 pieza=0.34, radio=0.12, faltan=0.0, sueltas=1, comba=0.03, comba_cumbre=0.02, vetas=[(0.2, 0.0, 0.3, 0.3), (0.38, 0.0, 0.25, 0.25)])
    ff = tj["ff"]
    chimenea2(p, cx, cz, muro + 0.1, 2.31, 6, lado=lado, hilada=0.24)
    mancha_musgo(p, ff, 0.33, 0.42, 0.12, 326, largo=0.9, bulto=0.07)                          # al pie de la chimenea
    # 6. Musgo en la mitad izquierda del alero, que cuelga.
    for i, (u, v, r) in enumerate(((0.12, 0.1, 0.15), (0.22, 0.16, 0.16), (0.32, 0.08, 0.14), (0.42, 0.14, 0.14), (0.27, 0.34, 0.1))):
        mancha_musgo(p, ff, u, v, r, 320 + i, largo=1.1, bulto=0.08)
    fleco(p, [tuple(ff.punto(0.06 + 0.44 * i / 9, -0.05) + ff.n * 0.09) for i in range(10)], 85, largo=0.22, ancho=0.06)

    for (x, z) in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
        poste(p, x, z, 0.12, muro - 0.04, lado=0.18)
    # 1–4. Frente (x local: 0 = esquina izquierda).
    with pared(p, (x0, z0), (x1, z0)) as largo:
        madero(p, 0.0, largo, 0.12, 0.24, sale=0.06)                                                  # solera
        madero(p, 0.0, largo, muro - 0.16, muro - 0.03, sale=0.065)                                   # carrera
        madero(p, 0.0, largo, 1.06, 1.22, sale=0.07)                                                  # dintel corrido
        madero(p, 0.19, 0.29, 0.24, 1.06)
        madero(p, 0.86, 0.96, 0.24, 1.06)
        madero(p, 1.62, 1.72, 0.24, 1.06)
        riostra(p, (0.06, 0.82), (0.19, 1.04), ancho=0.08)
        riostra(p, (1.76, 1.02), (2.22, 0.5), ancho=0.09)
        madero(p, 0.6, 0.7, 1.22, muro - 0.16)
        madero(p, 1.6, 1.7, 1.22, muro - 0.16)
        # Puerta: tablas abajo, cuarterón oscuro con aspa clara arriba.
        for i in range(3):
            xa = 0.29 + 0.57 * i / 3
            p.box(xa + 0.005, xa + 0.185, 0.2, 0.6, -0.035, 0.02, "MaderaAldea" if i % 2 else "MaderaAldeaClara")
        p.box(0.29, 0.86, 0.6, 0.65, -0.05, 0.02, "EntramadoAldea")
        p.box(0.29, 0.86, 0.65, 1.04, -0.02, 0.02, "MaderaAldeaOscura")
        riostra(p, (0.33, 0.68), (0.82, 1.01), ancho=0.05, sale=0.045, mat="MaderaAldeaClara")
        riostra(p, (0.82, 0.68), (0.33, 1.01), ancho=0.05, sale=0.045, mat="MaderaAldeaClara")
        p.box(0.75, 0.8, 0.42, 0.47, -0.07, -0.03, "LatonAldea")
        ventana2(p, 1.3, 0.72, 0.36, 0.44, luz=True, marco=0.07, sale=0.07)
    # 3. Peldaño de piedra, en dos alturas.
    bloque(p, (x0 + 0.57, 0.05, z0 - 0.3), (0.86, 0.1, 0.44), "PiedraAldeaClara", bisel=0.025, azar=0.01, semilla=1)
    bloque(p, (x0 + 0.57, 0.14, z0 - 0.17), (0.66, 0.1, 0.24), "PiedraAldea", bisel=0.025, azar=0.01, semilla=2)
    # 8. Farol colgado de un brazo en el costado izquierdo.
    brazo_farol(p, (x0 - 0.06, 0.8, 0.15), (x0 - 0.36, 0.84, 0.15))
    farol(p, x0 - 0.36, 0.81, 0.15, tam=0.8)
    # Costados y trasera.
    for (a, b) in (((x0, z1), (x0, z0)), ((x1, z0), (x1, z1))):
        with pared(p, a, b) as largo:
            madero(p, 0.0, largo, 0.12, 0.24, sale=0.06)
            madero(p, 0.0, largo, 1.06, 1.2, sale=0.06)
            p.box(-0.22, largo + 0.22, muro - 0.14, muro + 0.04, -0.08, 0.03, "EntramadoAldea")
            madero(p, largo / 2 - 0.07, largo / 2 + 0.07, 0.24, cumbre - 0.22, sale=0.06)
            riostra(p, (0.14, 0.28), (largo / 2 - 0.1, 1.04), ancho=0.09)
            riostra(p, (largo / 2 - 0.5, muro + 0.05), (largo / 2 - 0.07, muro + 0.3), ancho=0.08)
            riostra(p, (largo / 2 + 0.5, muro + 0.05), (largo / 2 + 0.07, muro + 0.3), ancho=0.08)
    with pared(p, (x1, z1), (x0, z1)) as largo:
        madero(p, 0.0, largo, 0.12, 0.24, sale=0.06)
        madero(p, 0.0, largo, muro - 0.16, muro - 0.03, sale=0.065)
        madero(p, 0.0, largo, 1.06, 1.2, sale=0.06)
        madero(p, largo / 2 - 0.06, largo / 2 + 0.06, 0.24, muro - 0.16)
    return p


def cabana_humo():
    """Humo de la chimenea de la cabaña: penacho de bolas blandas que sube y se tuerce. Pieza aparte (se puede
    animar, cambiar por partículas o no ponerla); mismo origen que la cabaña."""
    p = piece("Cabana_Refugio_Humo")
    x, z = -0.655, -0.3
    for i, (dy, r) in enumerate(((0.12, 0.09), (0.3, 0.12), (0.52, 0.15), (0.78, 0.19), (1.06, 0.21), (1.34, 0.18), (1.58, 0.13))):
        elipsoide(p, (x + 0.07 * math.sin(i * 1.3) + 0.03 * i, 2.62 + dy, z + 0.05 * math.cos(i * 1.7)), (r, r * 1.15, r), "HumoAldea",
                  semilla=i + 1, relieve=0.22, subdiv=1, frecuencia=2.2)
    return p


CASAS = [("Casa_Central", casa_central), ("Casa_Chimenea", casa_chimenea), ("Casa_Sur", casa_sur), ("Casa_Este", casa_este),
         ("Casa_Piedra", casa_piedra), ("Casa_Baja_A", casa_baja_a), ("Casa_Baja_B", casa_baja_b), ("Casa_Norte", casa_norte),
         ("Casa_Oeste_A", casa_oeste_a), ("Casa_Oeste_B", casa_oeste_b), ("Cabana_Refugio", cabana_refugio),
         ("Cabana_Refugio_Humo", cabana_humo)]


# ================================================================ Vista con la cámara de la pintura
#
# Sitio de cada casa en la pintura: píxel del origen de la pieza, altura de ese origen, giro (grados de Unity) y
# recorte del catálogo (ancho, alto, x, y). Con esto `vista_pintura` renderiza la casa donde la pondrá el
# constructor y con la cámara de la pintura (§1 del plano): el resultado se compara con el recorte casi a píxel.
# Son los datos de encaje para SBlock() en SandboxBuilder.SumergidaPlano.cs.
SITIO = {
    "Casa_Central": (646, 497, 0.0, -43.0, (300, 230, 480, 290)),
    "Casa_Chimenea": (547, 561, 0.0, -40.0, (350, 200, 320, 420)),
    "Casa_Sur": (600, 734, 0.0, 40.0, (280, 160, 450, 610)),
    "Casa_Este": (874, 707, 0.0, 44.0, (230, 160, 780, 560)),
    "Casa_Piedra": (1020, 545, 0.0, -45.0, (300, 200, 890, 390)),
    "Casa_Baja_A": (851, 450, 0.0, -22.0, (340, 110, 770, 300)),
    "Casa_Baja_B": (1015, 430, 0.0, 49.0, (340, 110, 770, 300)),
    "Casa_Norte": (583, 286, 0.0, 44.0, (190, 130, 495, 180)),
    "Casa_Oeste_A": (166, 466, 0.0, 40.0, (230, 150, 120, 335)),
    "Casa_Oeste_B": (262, 470, 0.0, 46.0, (230, 150, 120, 335)),
    "Cabana_Refugio": (295, 204, 2.3, -18.0, (190, 150, 195, 85)),
    "Cabana_Refugio_Humo": (295, 204, 2.3, -18.0, (190, 150, 195, 85)),
}


def suelo_de_pixel(px, py, h=0.0):
    """Punto del mundo (x, y, z) que la pintura dibuja en el píxel (px, py) a la altura h (§1 del plano)."""
    d = 5000.0 * (38.1 - h) / (py + 1500.0)
    return ((px - 768.0) * d / 5000.0, h, d - 92.48)


def vista_pintura(nombres, salida, recorte, escala=4, agua=True, coleccion="SumergidaCasas", fondo=(0.05, 0.30, 0.30)):
    """Renderiza las piezas `nombres`, cada una en su SITIO, con la cámara de la pintura, y guarda en `salida` el
    recorte (ancho, alto, x, y) de esa imagen ampliado `escala` veces. Sin `agua` sale con fondo transparente,
    para superponerla a la pintura. Va después de `termina_aldea` (el .blend y el FBX ya están guardados)."""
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
    for o in list(scene.collection.objects):
        if o.name.startswith("_agua"):
            bpy.data.objects.remove(o, do_unlink=True)
    for o in bpy.data.collections[coleccion].objects:
        o.hide_render = o.name not in nombres
        if o.name in nombres:
            px, py, h, giro, _ = SITIO[o.name]
            o.location = U(*suelo_de_pixel(px, py, h))
            o.rotation_euler = (0.0, 0.0, -math.radians(giro))
    if agua:
        malla = bpy.data.meshes.new("_agua")
        malla.from_pydata([(-70.0, -70.0, 0.0), (70.0, -70.0, 0.0), (70.0, 70.0, 0.0), (-70.0, 70.0, 0.0)], [], [(0, 1, 2, 3)])
        material = bpy.data.materials.get("_agua") or bpy.data.materials.new("_agua")
        material.diffuse_color = (0.05, 0.42, 0.42, 0.72)
        malla.materials.append(material)
        scene.collection.objects.link(bpy.data.objects.new("_agua", malla))
    mundo = bpy.data.worlds.get("Fondo") or bpy.data.worlds.new("Fondo")
    mundo.color = fondo
    scene.world = mundo
    scene.render.film_transparent = not agua
    datos = bpy.data.cameras.new("Pintura")
    datos.type = "PERSP"
    datos.sensor_fit = "HORIZONTAL"
    datos.sensor_width = 36.0
    datos.lens = 5000.0 * 36.0 / 1536.0                 # focal de 5000 px en una imagen de 1536 de ancho
    datos.shift_x = 0.0
    datos.shift_y = -(1024.0 / 2.0 + 1500.0) / 1536.0   # el horizonte queda en la fila −1500
    datos.clip_start, datos.clip_end = 1.0, 400.0
    camara = bpy.data.objects.new("Pintura", datos)
    scene.collection.objects.link(camara)
    camara.location = U(0.0, 38.1, -92.48)
    camara.rotation_euler = (math.radians(90.0), 0.0, math.radians(180.0))
    scene.camera = camara
    w, h, x, y = recorte
    scene.render.resolution_x, scene.render.resolution_y = 1536 * escala, 1024 * escala
    scene.render.resolution_percentage = 100
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = x / 1536.0, (x + w) / 1536.0
    scene.render.border_min_y, scene.render.border_max_y = 1.0 - (y + h) / 1024.0, 1.0 - y / 1024.0
    scene.render.image_settings.color_mode = "RGB" if agua else "RGBA"
    scene.render.filepath = salida
    bpy.ops.render.render(write_still=True)
    scene.render.use_border = False
    scene.render.film_transparent = False
    bpy.data.objects.remove(camara, do_unlink=True)


for nombre, hacer in CASAS:
    if not SOLO or nombre in SOLO:
        hacer()

for (_pieza, _que, _punto, _fuera) in ENCAJE:
    print(f"[encaje] {_pieza}: {_que} {_punto}" + (f" mira a {_fuera}" if _fuera else ""))

termina_aldea(collection_name="SumergidaCasas")

# CASAS_PINTURA=Casa_Sur[,Casa_Este...] saca además <carpeta>/<pieza>_pintura.png (con agua) y, con CASAS_ALFA=1,
# <pieza>_alfa.png (sin fondo). CASAS_JUNTAS=1 las saca todas en una sola imagen de la pintura entera.
_pintura = [n for n in os.environ.get("CASAS_PINTURA", "").split(",") if n]
_carpeta = os.environ.get("CASAS_PINTURA_DIR", "Art/AldeaSumergida/vistas")
if os.environ.get("CASAS_JUNTAS"):
    _todas = [n for (n, _f) in CASAS if not SOLO or n in SOLO]
    vista_pintura(_todas, os.path.join(_carpeta, "casas_pintura.png"), (1536, 1024, 0, 0), escala=2)
    if os.environ.get("CASAS_ALFA"):
        vista_pintura(_todas, os.path.join(_carpeta, "casas_alfa.png"), (1536, 1024, 0, 0), escala=2, agua=False)
for _n in _pintura:
    _con = [_n] + ([_n + "_Humo"] if _n == "Cabana_Refugio" else [])
    vista_pintura(_con, os.path.join(_carpeta, _n.lower() + "_pintura.png"), SITIO[_n][4])
    if os.environ.get("CASAS_ALFA"):
        vista_pintura(_con, os.path.join(_carpeta, _n.lower() + "_alfa.png"), SITIO[_n][4], agua=False)
