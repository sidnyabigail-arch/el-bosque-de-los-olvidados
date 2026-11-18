"""Kit «hitos» de la Aldea Sumergida (El bosque de los olvidados, C07): los tres edificios singulares.

    Torre_Reloj (+ Torre_Reloj_Esfera, Torre_Campana)      la torre del reloj
    Casa_Relojero (+ Casa_Relojero_Engranaje)               la casa del relojero, sobre pilotes
    Compuerta (+ Compuerta_Porton, Compuerta_Mecanismo)     la compuerta que baja el agua

Plano y catálogo: Art/AldeaSumergida/PLANO-SUMERGIDA.md (§4.2). Pintura: Art/Regions/conceptos-v1/04-aldea-sumergida.png;
recortes en Art/AldeaSumergida/referencia/det-torre.jpg, det-relojero.jpg y det-compuerta.jpg.

    ~/blender/blender --background --factory-startup --python Art/scripts/sumergida_hitos.py -- \
        Art/AldeaSumergida/hitos_v2.blend Art/AldeaSumergida/fbx/Sumergida_Hitos.fbx \
        Art/AldeaSumergida/vistas/<pieza>_<vista>.png "<Prefijo>" <vista>

Convenciones (las de sumergida_base): coordenadas de Unity, agua en y = 0, origen de cada edificio en el centro de
su planta a ras de agua, frente hacia −z, lo hundido hasta y = −1,5. Las piezas sueltas de la torre y de la
compuerta comparten el origen de su edificio; el engranaje del relojero gira y tiene el origen en su eje
(EJE_ENGRANAJE, en coordenadas de la casa).

Variables de entorno, solo para las vistas (el .blend y el FBX no cambian, salvo con la primera):
- HITOS_MONTAJE=1: el engranaje se dibuja en su sitio de la fachada, para que la vista montada («Casa_Relojero=»)
  lo enseñe colocado. Con ella hay que exportar a otra ruta: en el FBX el engranaje va con el origen en su eje.
- HITOS_PINTURA=<edificio>[,…]: saca además vistas/<edificio>_pintura.png, el edificio en su sitio con la cámara
  de la pintura y recortado como su recorte del catálogo (se compara casi a píxel).
- HITOS_PINTURA_SOLO=<pieza>:<edificio>:<ancho>x<alto>+<x>+<y>: lo mismo con una pieza suelta y otro recorte.
- HITOS_JUEGO=<edificio>[,…]: vistas/<edificio>_juego.png, con la cámara del juego (ortográfica, 35°) y su giro.

Datos de encaje para el constructor de Unity (todos en coordenadas de la pieza): T_ESFERA, EJE_ENGRANAJE, R_FAROLES,
R_HUMO, R_TERRAZA, R_HUECO_FRENTE, R_HUECO_COSTADO, C_FAROLES, C_EJE_Y/C_EJE_Z, C_PORTON y C_RELLANO. El diccionario
SITIO corrige el giro de la torre; el constructor ya no lee los guiones: el número está copiado en
BuildSumergidaBlockout (SandboxBuilder.SumergidaPlano.cs) y en el §2 del plano, y se cambia en los tres sitios.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sumergida_base import *  # noqa: E402,F401,F403

MONTAJE = os.environ.get("HITOS_MONTAJE") == "1"

# Claves nuevas de material (color de vista previa, lineal). Ninguna brilla ni es de dos caras. Al lado, el color
# que tienen en la pintura (0–255).
MATERIALS.update({
    "EsferaReloj": (0.84, 0.56, 0.32),     # crema de la esfera del reloj: (236, 196, 150)
    "BronceAldea": (0.44, 0.19, 0.08),     # bronce viejo de la campana: (176, 118, 78); a la luz (205, 152, 112)
    "PiedraCalida": (0.15, 0.085, 0.05),   # mampostería parda del interior de la compuerta: (70, 56, 46) en sombra
})

CLARAS = ("PiedraAldeaClara", "PiedraAldeaClara", "PiedraAldea")


# ================================================================ Ayudas de modelado


def arco_pts(cx, y0, a, b, n, t0=0.0, t1=180.0):
    """n + 1 puntos (x, y) de un arco de semiejes a (horizontal) y b (vertical) con centro en (cx, y0)."""
    return [(cx + a * math.cos(math.radians(t0 + (t1 - t0) * i / n)), y0 + b * math.sin(math.radians(t0 + (t1 - t0) * i / n)))
            for i in range(n + 1)]


def sillar(p, x0, x1, y0, y1, sale, mat, b=0.022, fondo=0.03):
    """Sillar que sobresale `sale` de la cara de un muro (marco de la pared): la cara vista lleva chaflán en sus
    cuatro lados, que es lo que dibuja la junta. 20 triángulos."""
    pts = [(x, y, -sale) for x in (x0 + b, x1 - b) for y in (y0 + b, y1 - b)]
    pts += [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (-sale + b, fondo)]
    p.hull(pts, mat)


def dado(p, x0, x1, y0, y1, z0, z1, mat, b=0.025):
    """Sillar suelto con las aristas de arriba y de abajo matadas (junta en V entre hiladas). 28 triángulos."""
    pts = [(x, y, z) for x in (x0 + b, x1 - b) for z in (z0 + b, z1 - b) for y in (y0, y1)]
    pts += [(x, y, z) for x in (x0, x1) for z in (z0, z1) for y in (y0 + b, y1 - b)]
    p.hull(pts, mat)


def madero(p, a, b, ancho, alto, mat):
    """Madero recto de sección ancho × alto entre dos puntos (x, y, z): vigas, jabalcones, pasamanos."""
    a, b = Vector(a), Vector(b)
    eje = (b - a).normalized()
    lado = eje.cross(ARRIBA)
    lado = lado.normalized() if lado.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    arriba = lado.cross(eje).normalized()
    p.hull([tuple(q + lado * (sx * ancho / 2.0) + arriba * (sy * alto / 2.0)) for q in (a, b) for sx in (-1, 1) for sy in (-1, 1)], mat)


def cadena(p, cx, cz, sx, sz, ya, yb, semilla, hilada=0.3, largo=0.46, corto=0.28, sale=0.05, tipo="fino", clara=0.5, otra=None):
    """Cadena de esquina: sillares largos y cortos alternados que abrazan la arista vertical (cx, cz) y sobresalen
    de las dos caras. (sx, sz) = hacia dónde mira la esquina. tipo: "fino" (todas las aristas matadas, 44
    triángulos por sillar), "dado" (28) o "caja" (12, para las esquinas que la cámara no ve). `otra` = (largo,
    corto) de la cara que corre a lo largo de z, si no son los mismos."""
    rng = random.Random(semilla * 53 + 7)
    n = max(1, round((yb - ya) / hilada))
    h = (yb - ya) / n
    for j in range(n):
        y0 = ya + j * h
        wx, wz = (largo, corto) if j % 2 == 0 else (corto, largo)
        if otra:
            wz = otra[1] if j % 2 == 0 else otra[0]
        wx += rng.uniform(-0.03, 0.03)
        wz += rng.uniform(-0.03, 0.03)
        s = sale + rng.uniform(-0.012, 0.018)
        xa, xb = sorted((cx + sx * s, cx - sx * wx))
        za, zb = sorted((cz + sz * s, cz - sz * wz))
        mat = "PiedraAldeaClara" if rng.random() < clara else "PiedraAldea"
        if tipo == "fino":
            bloque(p, ((xa + xb) / 2, y0 + h / 2, (za + zb) / 2), (xb - xa, h - 0.012, zb - za), mat, bisel=0.03, azar=0.006,
                   semilla=semilla * 100 + j)
        elif tipo == "dado":
            dado(p, xa, xb, y0 + 0.006, y0 + h - 0.006, za, zb, mat, b=0.03)
        else:
            p.box(xa, xb, y0 + 0.008, y0 + h - 0.008, za, zb, mat)


def sillares(p, largo, y0, y1, semilla, cuantos, huecos=(), prohibido=None, margen=0.45, hilada=0.3, sale=(0.03, 0.055),
             clara=0.35, ancho=(0.3, 0.58), mats=("PiedraAldeaClara", "PiedraAldea")):
    """Sillares sueltos que sobresalen del paño (marco de la pared), por hiladas, fuera de los `huecos`
    [(x0, x1, y0, y1)] y de donde `prohibido(x, y)` diga. El resto de las juntas las pone la textura.
    `mats` = (piedra clara, piedra del paño); `clara`, la parte de claras."""
    rng = random.Random(semilla * 331 + 3)
    filas = max(1, round((y1 - y0) / hilada))
    h = (y1 - y0) / filas
    puestos, intentos = [], 0
    while len(puestos) < cuantos and intentos < cuantos * 40:
        intentos += 1
        j = rng.randrange(filas)
        w = rng.uniform(*ancho)
        if largo - 2 * margen - w <= 0.0:
            continue
        x = rng.uniform(margen + w / 2, largo - margen - w / 2)
        ya, yb = y0 + j * h, y0 + (j + 1) * h
        if any(a - 0.04 < x + w / 2 and x - w / 2 < b + 0.04 and c < yb and ya < d for (a, b, c, d) in huecos):
            continue
        if prohibido and any(prohibido(xx, yy) for xx in (x - w / 2, x, x + w / 2) for yy in (ya, yb)):
            continue
        if any(jj == j and abs(x - xx) < (w + ww) / 2 + 0.04 for (jj, xx, ww) in puestos):
            continue
        puestos.append((j, x, w))
        sillar(p, x - w / 2, x + w / 2, ya + 0.012, yb - 0.012, rng.uniform(*sale), mats[0] if rng.random() < clara else mats[1])


def muro_arco(p, x0, x1, y0, y1, z0, z1, cx, ancho, arranque, flecha, mat, base=None, n=8):
    """Paño de muro (marco de la pared) entre x0–x1, y0–y1 y z0–z1 con un hueco en arco DE VERDAD: jambas rectas
    desde `base` hasta `arranque` y arco de semiejes ancho/2 × flecha. Va en piezas convexas."""
    a = ancho / 2.0
    base = y0 if base is None else base
    if cx - a - x0 > 1e-4:
        p.box(x0, cx - a, y0, y1, z0, z1, mat)
    if x1 - (cx + a) > 1e-4:
        p.box(cx + a, x1, y0, y1, z0, z1, mat)
    if base - y0 > 1e-4:
        p.box(cx - a, cx + a, y0, base, z0, z1, mat)
    pts = arco_pts(cx, arranque, a, flecha, n)
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if y1 - min(ya, yb) < 0.01:
            continue
        p.hull([(x, y, z) for (x, y) in ((xa, ya), (xb, yb), (xb, y1), (xa, y1)) for z in (z0, z1)], mat)


def dovelas(p, cx, y0, a, b, grueso, n, z0, z1, semilla=0, mats=CLARAS, bisel=0.025, junta=0.012, clave=0.0, var=0.025,
            t0=0.0, t1=180.0):
    """Rosca de dovelas alrededor de un arco de semiejes a × b con centro en (cx, y0), en el marco de la pared:
    cada dovela es una cuña con la cara vista achaflanada (20 triángulos), con su grueso y su saliente; con
    `clave`, la del centro es más alta y sale más."""
    rng = random.Random(semilla * 71 + 5)

    def punto(t, d):
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        nx, ny = b * c, a * s
        k = math.hypot(nx, ny) or 1.0
        return Vector((cx + a * c + d * nx / k, y0 + b * s + d * ny / k, 0.0))

    # Reparto por longitud de arco: en un arco rebajado las dovelas salen igual de anchas en la clave que en los
    # arranques (por ángulo saldrían el doble de anchas arriba).
    pasos = 180
    ts = [t0 + (t1 - t0) * k / pasos for k in range(pasos + 1)]
    acum = [0.0]
    for k in range(pasos):
        acum.append(acum[-1] + (punto(ts[k + 1], 0.0) - punto(ts[k], 0.0)).length)

    def en(s):
        """Ángulo a la fracción s (0–1) del desarrollo del arco."""
        objetivo = s * acum[-1]
        k = 0
        while k < pasos - 1 and acum[k + 1] < objetivo:
            k += 1
        return ts[k] + (ts[k + 1] - ts[k]) * (objetivo - acum[k]) / max(acum[k + 1] - acum[k], 1e-9)

    dj = math.degrees(junta / max(a, b))
    for i in range(n):
        ta = en(i / n) + dj
        tb = en((i + 1) / n) - dj
        es_clave = clave > 0.0 and n % 2 == 1 and i == n // 2
        g = grueso + (clave if es_clave else rng.uniform(-var, var))
        zf = z0 - (0.035 if es_clave else rng.uniform(0.0, 0.02))
        quad = [punto(ta, 0.0), punto(tb, 0.0), punto(tb, g), punto(ta, g)]
        medio = sum(quad, Vector()) / 4.0
        pts = []
        for q in quad:
            d = medio - q
            dentro = q + d.normalized() * min(bisel * 1.4, d.length * 0.4)
            pts += [(dentro.x, dentro.y, zf), (q.x, q.y, zf + bisel), (q.x, q.y, z1)]
        p.hull(pts, rng.choice(mats))


def aro(p, centro, eje, r0, r1, w0, w1, seg, mat, fase=0.0):
    """Aro de sección rectangular (radios r0–r1; de w0 a w1 a lo largo del eje "x", "y" o "z") en una sola malla
    cerrada: 8 triángulos por tramo."""
    cx, cy, cz = centro

    def m(u, v, w):
        if eje == "z":
            return (cx + u, cy + v, cz + w)
        if eje == "x":
            return (cx + w, cy + v, cz + u)
        return (cx + u, cy + w, cz + v)

    verts, caras = [], []
    for i in range(seg):
        ang = fase + 2.0 * math.pi * i / seg
        c, s = math.cos(ang), math.sin(ang)
        verts += [m(r0 * c, r0 * s, w0), m(r1 * c, r1 * s, w0), m(r1 * c, r1 * s, w1), m(r0 * c, r0 * s, w1)]
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(4):
            caras.append([4 * i + k, 4 * i + (k + 1) % 4, 4 * j + (k + 1) % 4, 4 * j + k])
    p.mesh(verts, caras, mat)


def engranaje(p, centro, eje, radio, dientes, grueso, llanta=0.12, diente=0.09, radios=8, cubo=0.16, mat="LatonAldea",
              mat_dientes=None, mat_radios=None, mat_cubo=None, ancho_radio=0.07, fase=0.0):
    """Rueda dentada en el plano perpendicular a `eje` ("z": de cara al frente; "x": montada en un eje a lo largo
    de x): llanta en tramos, un diente en cuña por tramo, radios y cubo con su bulón."""
    cx, cy, cz = centro

    def m(u, v, w):
        return (cx + u, cy + v, cz + w) if eje == "z" else (cx + w, cy + v, cz + u)

    g = grueso / 2.0
    r1 = radio - diente
    r0 = r1 - llanta
    for i in range(dientes):
        a0 = fase + 2.0 * math.pi * i / dientes
        a1 = fase + 2.0 * math.pi * (i + 1) / dientes
        p.hull([m(r * math.cos(a), r * math.sin(a), w) for a in (a0, a1) for r in (r0, r1) for w in (-g, g)], mat)
        am, da = (a0 + a1) / 2.0, (a1 - a0) * 0.27
        p.hull([m(r * math.cos(a), r * math.sin(a), w) for (r, k) in ((r1 - 0.02, 1.0), (radio, 0.72)) for a in (am - da * k, am + da * k)
                for w in (-g * 0.9, g * 0.9)], mat_dientes or mat)
    h = ancho_radio / 2.0
    for i in range(radios):
        a = fase + 2.0 * math.pi * i / radios
        c, s = math.cos(a), math.sin(a)
        p.hull([m(r * c - t * s, r * s + t * c, w) for r in (cubo * 0.7, r0 + 0.02) for t in (-h, h) for w in (-g * 0.6, g * 0.6)],
               mat_radios or mat)
    lados = max(8, min(12, dientes))
    for (r, k) in ((cubo, 1.2), (cubo * 0.5, 1.7)):
        p.hull([m(r * math.cos(2.0 * math.pi * i / lados), r * math.sin(2.0 * math.pi * i / lados), w) for i in range(lados) for w in (-g * k, g * k)],
               mat_cubo or mat)


def farol(p, x, y, z, alto=0.42, ancho=0.2):
    """Farol de hierro colgado de su anilla (x, y, z): tejadillo en pirámide, cristales encendidos más estrechos
    abajo, cuatro montantes, base y pinjante. Unos 110 triángulos."""
    w = ancho / 2.0
    p.box(x - 0.02, x + 0.02, y - 0.06, y, z - 0.02, z + 0.02, "HierroAldea")
    yc = y - 0.05
    p.hull([(x, yc, z)] + [(x + sx * (w + 0.04), yc - 0.1, z + sz * (w + 0.04)) for sx in (-1, 1) for sz in (-1, 1)], "HierroAldea")
    p.box(x - w - 0.04, x + w + 0.04, yc - 0.125, yc - 0.1, z - w - 0.04, z + w + 0.04, "HierroAldea")
    y1 = yc - 0.125
    y0 = y1 - (alto - 0.26)
    wb = w * 0.78
    p.hull([(x + sx * ww, yy, z + sz * ww) for (yy, ww) in ((y1, w - 0.012), (y0, wb - 0.012)) for sx in (-1, 1) for sz in (-1, 1)], "LuzFarolAldea")
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.hull([(x + sx * ww + dx, yy, z + sz * ww + dz) for (yy, ww) in ((y1, w), (y0, wb)) for dx in (-0.016, 0.016) for dz in (-0.016, 0.016)],
                   "HierroAldea")
    p.box(x - wb - 0.025, x + wb + 0.025, y0 - 0.03, y0, z - wb - 0.025, z + wb + 0.025, "HierroAldea")
    p.hull([(x, y0 - 0.1, z)] + [(x + sx * wb * 0.6, y0 - 0.03, z + sz * wb * 0.6) for sx in (-1, 1) for sz in (-1, 1)], "HierroAldea")


# Hoja de hiedra de tres puntas (u a lo ancho, v a lo largo; punta en v = 0,58), como la del kit de naturaleza:
# cuatro triángulos.
_HOJA_TRES = [(0.0, -0.42), (0.42, -0.12), (0.2, 0.08), (0.0, 0.58), (-0.2, 0.08), (-0.42, -0.12)]
_HOJA_TRES_CARAS = [(0, 1, 2), (0, 2, 4), (2, 3, 4), (0, 4, 5)]


# Hoja en rombo, con la misma punta que la de tres (v = 0,58): dos triángulos. Va dentro de los mantos, donde las
# hojas se pisan y su contorno no se lee; la de tres puntas, en los bordes y en las ristras.
_HOJA_ROMBO = [(0.0, -0.42), (0.4, 0.04), (0.0, 0.58), (-0.4, 0.04)]
_HOJA_ROMBO_CARAS = [(0, 1, 2), (0, 2, 3)]


def cortina(p, origen, normal, semilla, largo=2.0, ancho=1.0, manto=0.5, hojas=200, tam=0.12, claro=0.55, hebras=4, vuelo=0.06,
            canto=0.0, rombos=0.7, partes=(1.0, 0.72, 0.86, 0.6, 0.94, 0.66), ralas=1.0, sube=False, sesgo=(0.0, 0.0, 0.0),
            grosor=1.0):
    """Cortina de hiedra como las de la pintura: cuelga `largo` metros de un canto (`origen`, el centro del canto) por
    delante de un muro cuya cara mira hacia `normal`. Arriba, un manto cerrado de `ancho` metros que se estrecha y
    acaba en picos a `manto` × `largo`, sobre un paño oscuro con su contorno (entre las hojas no se ve la piedra); de
    los picos bajan `hebras` ristras de hojas apretadas que se deshilachan hacia la punta (la más larga llega a
    `largo`; las demás, a `partes` de él).
    - `vuelo`: lo que se aparta la cortina del canto, para pasar por delante de lo que sobresale debajo (dovelas);
      negativo, la cortina se arrima al muro por debajo de un canto que vuela (una cornisa).
    - `grosor`: lo que se separan las hojas del paño (1 = hasta 15 cm). En una cara que la cámara ve de canto, poco:
      lo que se aparta del muro se ve corrido fuera de la cara.
    - `canto`: fondo del remate de hojas tendidas sobre el canto (0, sin remate).
    - `hojas`: las del manto (las ristras llevan las suyas). Dentro del manto, rombos (2 triángulos) con
      probabilidad `rombos`; en el borde y en las ristras, hojas de tres puntas (4). `ralas` < 1 aclara las ristras.
    - `sube`: la mata trepa desde `origen` (abajo, a ras de agua): el manto es la mata del pie y las ristras, los
      tallos que suben por el muro. Las hojas cuelgan igual.
    - `sesgo`: lo que se tuercen las hojas hacia un lado (un vector que se suma a su normal): en una cara que la
      cámara ve de canto, hacia la cámara, para que no se vean de perfil.
    Los materiales de hiedra son de dos caras."""
    rng = random.Random(semilla * 211 + 17)
    o, n = Vector(origen), Vector(normal).normalized()
    sesgo = Vector(sesgo)
    abajo = Vector((0.0, -1.0, 0.0))
    crece = -abajo if sube else abajo
    lado = n.cross(abajo)
    lado = lado.normalized() if lado.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    medio, hondo = ancho / 2.0, manto * largo
    luz = tuple(o + crece * (largo * 0.3) - n * 1.0)
    grupos = {"HiedraAldea": ([], []), "HiedraAldeaClara": ([], [])}
    fase = rng.uniform(0.0, 6.28)
    us = [(-0.78 + 1.56 * (h + 0.5) / max(hebras, 1)) + rng.uniform(-0.12, 0.12) for h in range(hebras)]

    def borde(t):
        """Semiancho del manto, en partes de `medio`, a la hondura t (0 arriba, 1 abajo)."""
        t = min(max(t, 0.0), 1.0)
        return (1.0 - 0.42 * t ** 1.4) * (1.0 + 0.07 * math.sin(fase + 5.0 * t))

    def fondo(u):
        """Hasta dónde baja el manto (en partes de `hondo`) en la abscisa u: un lóbulo encima de cada ristra."""
        return 0.66 + 0.48 * max([math.exp(-((u - uh) / 0.17) ** 2) for uh in us] + [0.0]) + 0.05 * math.sin(fase + 9.0 * u)

    def plano(u, t, fuera=0.0):
        """Punto de la cortina: u (−1…1) a lo ancho, t a lo hondo (1 = `hondo`), `fuera` metros por delante del paño."""
        return o + lado * (u * medio * borde(min(t, 1.0))) + crece * (t * hondo) + n * (vuelo * min(1.0, t * 5.0) + 0.02 + fuera)

    def hoja(at, s, clara, abre=55.0, mira=None, rombo=False):
        """Una hoja con el centro en `at`: mira hacia fuera y algo hacia arriba, y la punta le cuelga."""
        giro = math.radians(rng.uniform(-abre, abre))
        pt = abajo * math.cos(giro) + lado * math.sin(giro)
        nrm = mira if mira is not None else (n + ARRIBA * rng.uniform(0.15, 0.7) + lado * rng.uniform(-0.5, 0.5) + sesgo)
        nrm = nrm.normalized()
        pt = pt - nrm * pt.dot(nrm)
        pt = pt.normalized() if pt.length > 1e-6 else lado
        co = nrm.cross(pt)
        forma, caras = (_HOJA_ROMBO, _HOJA_ROMBO_CARAS) if rombo else (_HOJA_TRES, _HOJA_TRES_CARAS)
        verts, cs = grupos["HiedraAldeaClara" if rng.random() < clara else "HiedraAldea"]
        i0 = len(verts)
        verts += [tuple(at + co * (u * s) + pt * (v * s)) for (u, v) in forma]
        cs += [[i0 + a, i0 + b, i0 + c] for (a, b, c) in caras]

    # 1. Paño oscuro con el contorno del manto: arriba recto, a los lados el borde y abajo en picos.
    contorno = [(-0.95, 0.03), (-0.45, -0.01), (0.0, 0.0), (0.45, -0.01), (0.95, 0.03)]
    lados = max(3, int(hondo / 0.22))
    contorno += [(0.92, (k + 1) / lados * fondo(0.9) * 0.9) for k in range(lados)]
    abajo_n = max(6, int(ancho / 0.09))
    for k in range(abajo_n + 1):
        u = 0.9 - 1.8 * k / abajo_n
        contorno.append((u, fondo(u) * (0.86 if k % 2 else 0.97)))
    contorno += [(-0.92, (lados - k) / lados * fondo(-0.9) * 0.9) for k in range(lados)]
    verts = [tuple(plano(0.0, 0.42))] + [tuple(plano(u, t)) for (u, t) in contorno]
    m = len(contorno)
    lamina(p, verts, [[0, 1 + i, 1 + (i + 1) % m] for i in range(m)], "HiedraAldea", luz, normal_up=0.2)
    # 2. Manto: hojas repartidas por toda su superficie, en dos o tres capas; más claras y salientes arriba.
    puestas = 0
    while puestas < hojas:
        u, t = rng.uniform(-1.0, 1.0), rng.uniform(-0.04, 1.3)
        if t > fondo(u) or rng.random() > borde(max(t, 0.0)):
            continue
        puestas += 1
        tt = max(t, 0.0)
        at = plano(u * 1.04, t, (rng.uniform(0.01, 0.05) + rng.random() * 0.09 * (1.0 - 0.5 * tt)) * grosor)
        dentro = abs(u) < 0.78 and t < fondo(u) - 0.12
        hoja(at, tam * rng.uniform(0.95, 1.3) * (1.0 - 0.18 * tt), claro * (1.25 - 0.6 * tt), rombo=dentro and rng.random() < rombos)
    # Remate tendido sobre el canto.
    if canto > 0.0:
        for _ in range(int(ancho / 0.1 * max(1.0, canto / 0.12))):
            at = o + lado * (rng.uniform(-1.0, 1.0) * medio) + ARRIBA * rng.uniform(0.02, 0.06) - n * rng.uniform(-0.02, canto)
            hoja(at, tam * rng.uniform(1.0, 1.25), claro * 1.15, abre=80.0, mira=ARRIBA + n * rng.uniform(0.0, 0.5) + lado * rng.uniform(-0.3, 0.3))
    # 3. Ristras: nacen dentro de los picos del manto y bajan ondulando; hojas apretadas a los dos lados, cada vez más
    #    chicas, ralas y oscuras; el último tramo es un sarmiento con hojitas sueltas.
    for h, uh in enumerate(us):
        t0 = fondo(uh) * 0.8
        a = plano(uh, t0, 0.03)
        l = max(largo * partes[h % len(partes)] * rng.uniform(0.92, 1.0) - t0 * hondo, 0.3)
        f2 = rng.uniform(0.0, 6.28)
        pasos = max(4, int(l / 0.1))
        camino = [a + crece * (l * j / pasos) + lado * (0.06 * math.sin(f2 + 3.5 * l * j / pasos) * (0.3 + j / pasos)) + n * (0.025 * math.sin(f2 + j))
                  for j in range(pasos + 1)]
        for j, q in enumerate(camino[:-1]):
            f = j / pasos
            for k in range(3 if f < 0.5 else 2):
                if rng.random() < f * 0.6 * ralas + (1.0 - ralas) * 0.4:
                    continue
                fuera = (-1.0 if (j + k) % 2 else 1.0) * rng.uniform(0.02, 0.1) * (1.0 - 0.55 * f)
                at = q + lado * fuera + abajo * rng.uniform(0.0, 0.06) + n * rng.uniform(0.01, 0.06) * grosor
                hoja(at, tam * rng.uniform(0.95, 1.2) * (1.0 - 0.45 * f), claro * (0.95 - 0.55 * f), abre=40.0, rombo=f < 0.3 and k == 2)
        sarmiento = camino[int(pasos * 0.55):]
        if len(sarmiento) >= 2:
            tubo(p, [tuple(q) for q in sarmiento], [0.016, 0.015], "HiedraAldea", pasos=1, segmentos=3, caps=False)    # nada más fino que 3 cm
    for mat, (verts, caras) in grupos.items():
        if caras:
            lamina(p, verts, caras, mat, luz, normal_up=0.35)


def verdin(p, largo, semilla, alto=0.34, sale=0.012, paso=0.17, base=-0.25):
    """Faja de verdín a ras de agua en el marco de una pared (x de 0 a `largo`): de `base` hasta `alto`, con el borde
    de arriba en picos que suben por las juntas. Lámina de musgo (dos caras), `sale` por delante del paño."""
    rng = random.Random(semilla * 89 + 7)
    n = max(2, int(largo / paso))
    verts, caras = [], []
    for i in range(n + 1):
        x = largo * i / n
        y = alto * (rng.uniform(0.45, 0.8) if i % 2 else rng.uniform(0.9, 1.35))
        verts += [(x, base, -sale), (x, y, -sale - 0.004 * (i % 2))]
    for i in range(n):
        a, b = 2 * i, 2 * i + 2
        caras += [[a, b, b + 1], [a, b + 1, a + 1]]
    lamina(p, verts, caras, "MusgoAldea", (largo / 2.0, alto * 0.5, 1.0), normal_up=0.0)


def musgo_losa(p, x0, x1, y, z0, z1, semilla, alto=0.05, cae=(), mat="MusgoAldea"):
    """Capa de musgo sobre una piedra cuya cara de arriba está en `y`: losa baja abombada y, por los lados `cae`
    ("S" = −z, "N" = +z, "O" = −x, "E" = +x), picos que cuelgan. Material de dos caras."""
    rng = random.Random(semilla * 61 + 11)
    cx, cz = (x0 + x1) / 2.0, (z0 + z1) / 2.0
    pts = [(x0, y - 0.015, z0), (x1, y - 0.015, z0), (x1, y - 0.015, z1), (x0, y - 0.015, z1)]
    for (fx, fz) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        pts.append((cx + (x1 - x0) / 2.0 * fx * rng.uniform(0.5, 0.85), y + alto * rng.uniform(0.6, 1.1),
                    cz + (z1 - z0) / 2.0 * fz * rng.uniform(0.5, 0.85)))
    p.hull(pts, mat)
    verts, caras = [], []
    for lado in cae:
        tramo = (x1 - x0) if lado in "SN" else (z1 - z0)
        n = 2 + int(tramo / 0.25)
        for i in range(n):
            ta, tb = i / n, (i + 1) / n
            cuelga = rng.uniform(0.07, 0.2)
            if lado in "SN":
                z = z0 - 0.012 if lado == "S" else z1 + 0.012
                tri = [(x0 + (x1 - x0) * ta, y, z), (x0 + (x1 - x0) * tb, y, z), (x0 + (x1 - x0) * (ta + tb) / 2.0, y - cuelga, z + (-0.01 if lado == "S" else 0.01))]
            else:
                x = x0 - 0.012 if lado == "O" else x1 + 0.012
                tri = [(x, y, z0 + (z1 - z0) * ta), (x, y, z0 + (z1 - z0) * tb), (x + (-0.01 if lado == "O" else 0.01), y - cuelga, z0 + (z1 - z0) * (ta + tb) / 2.0)]
            i0 = len(verts)
            verts += tri
            caras.append([i0, i0 + 1, i0 + 2])
    if caras:
        lamina(p, verts, caras, mat, (cx, y - 1.0, cz), normal_up=0.9)


def pilote(p, x, z, y1, semilla, lado=0.22, y0=-1.5, mat="MaderaAldeaOscura", verdin=True):
    """Pilote cuadrado, algo torcido y más grueso en el pie, con una faja de verdín a ras de agua."""
    rng = random.Random(semilla * 37 + 3)
    dx, dz = rng.uniform(-0.035, 0.035), rng.uniform(-0.035, 0.035)
    h = lado / 2.0
    p.hull([(x + (dx if y == y0 else 0.0) + sx * h * (1.1 if y == y0 else 1.0), y, z + (dz if y == y0 else 0.0) + sz * h * (1.1 if y == y0 else 1.0))
            for y in (y0, y1) for sx in (-1, 1) for sz in (-1, 1)], mat)
    if verdin:
        k = h + 0.012
        p.box(x - k, x + k, -0.2, 0.16 + rng.uniform(0.0, 0.1), z - k, z + k, "MusgoAldea")


# ================================================================ Torre del reloj
#
# Rasgos de la pintura (det-torre.jpg):
#  1. Fuste cuadrado de sillares grises, más alto que ancho (unas tres veces), hundido en el agua.
#  2. Cadenas de esquina de sillares grandes y claros que sobresalen de las dos caras, largos y cortos alternados.
#  3. Sillares sueltos que sobresalen del paño.
#  4. Puerta estrecha en arco de medio punto al pie del frente, con dovelas marcadas y el hueco oscuro.
#  5. Esfera grande (1,4 m) que casi toca la cornisa (pieza aparte).
#  6. Cornisa: una hilada de bloques grandes que vuela bajo el campanario, con musgo.
#  7. Campanario abierto entre cuatro machones de esquina; en el frente, la rosca del arco sube por encima del alero
#     y corta el tejado. Por dentro es oscuro: en el hueco solo se ve la campana.
#  8. Campana de bronce colgada de su yugo, en medio del arco del frente (pieza aparte).
#  9. Tejado piramidal bajo de tejas rojas, con mucho musgo a la izquierda, con caballetes en las limas y un remate en
#     pirámide sobre cada esquina del frente; el alero izquierdo sigue a nivel hasta la esquina de atrás.
# 10. Pináculos con sombrerete y remate de latón. En la pintura solo hay dos y asoman por DETRÁS del tejado: van
#     atrás (en las esquinas de delante la pintura pone el remate de la lima).
# 11. Ventana alta en arco en el costado izquierdo, medio tapada por la hiedra.
# 12. Hiedra verde amarilla que cae de la cornisa por el costado izquierdo y por la esquina del frente (sin tapar la
#     esfera), que sube del agua por el costado izquierdo hasta cerca del reloj, una mata a la derecha de la esfera
#     y un tallo junto a la puerta.
#
# Alturas medidas con la cámara de la pintura (§1 del plano) con la torre en su sitio: cornisa hasta 4,55, arranque
# de los arcos 5,47, clave 5,86, alero 5,42 y vértice 6,3. Lo que va atrás la cámara lo ve más alto de lo que lo pinta
# la pintura: por eso el alero de atrás a la izquierda baja (acampanado), los pináculos quedan con la punta a 6,3 y
# 6,15, y la campana va adelantada (T_CAMPANA). Repaso del 2026-11-18: hitos_v2.blend; la versión anterior, en
# hitos_v1.blend.

T_H = 1.05                 # semilado del fuste
T_YC, T_YP = 4.33, 4.55    # la cornisa va de YC a YP, que es el suelo del campanario
T_YA, T_RA = 5.47, 0.40    # arranque y radio de los arcos del campanario
T_HC = 0.98                # semilado del campanario (va algo metido respecto al fuste)
T_E, T_YE = 1.14, 5.42     # semilado y altura del alero
T_R1, T_Y1 = 0.80, 5.66    # donde quiebra el tejado: por debajo va más tendido
T_YT = 6.38                # vértice del tejado
T_ESFERA = (0.0, 3.5, -T_H)           # centro de la esfera en la cara del frente
# Dónde cuelga la campana (x, z) y la cara de abajo de su yugo. Va adelantada y a la derecha del centro: vista con la
# cámara de la pintura (la torre girada −20°, 17° desde arriba) queda centrada en el arco del frente y no tapada por
# su rosca, como en la pintura; más atrás se ve corrida a la izquierda y subida.
T_CAMPANA, T_YUGO = (0.3, -0.04), 5.27


def torre_reloj():
    p = piece("Torre_Reloj")
    H, G, L = T_H, 0.35, 2.0 * T_H
    YC, YP, YA, RA = T_YC, T_YP, T_YA, T_RA
    caras = [((-H, -H), (H, -H)), ((H, -H), (H, H)), ((H, H), (-H, H)), ((-H, H), (-H, -H))]     # frente, derecha, trasera, izquierda

    # 1. Fuste: núcleo y, por delante y por la izquierda, muros con sus huecos de verdad.
    p.box(-H + G, H, -1.5, YC, -H + G, H, "PiedraAldea")
    with pared(p, *caras[0]):
        pw, pa = 0.30, 1.37              # semiancho de la puerta y arranque de su arco
        muro_arco(p, 0.0, L, -1.5, YC, 0.0, G, L / 2, 2 * pw, pa, pw, "PiedraAldea", base=-0.6)
        p.box(L / 2 - pw - 0.08, L / 2 + pw + 0.08, -0.6, pa + pw + 0.1, G - 0.03, G + 0.02, "PiedraAldeaOscura")
        # 4. Rosca y jambas de la puerta.
        dovelas(p, L / 2, pa, pw, pw, 0.23, 7, -0.06, 0.12, semilla=3, clave=0.04)
        alto = (pa + 0.2) / 5
        for s in (-1, 1):
            for j in range(5):
                w = 0.30 if j % 2 == 0 else 0.21
                xa = L / 2 + s * pw
                sillar(p, min(xa, xa + s * w), max(xa, xa + s * w), -0.2 + j * alto + 0.008, -0.2 + (j + 1) * alto - 0.008, 0.05,
                       "PiedraAldeaClara" if (j + s) % 3 else "PiedraAldea")
        # 3. Sillares sueltos, fuera de la puerta y de la esfera.
        sillares(p, L, 0.05, YC, 21, 28, huecos=[(L / 2 - pw - 0.36, L / 2 + pw + 0.36, -1.0, pa + pw + 0.3)],
                 prohibido=lambda x, y: math.hypot(x - L / 2, y - T_ESFERA[1]) < 0.8, clara=0.15)
    with pared(p, *caras[3]):
        # 11. Ventana alta del costado izquierdo.
        vx = L / 2
        muro_arco(p, 0.0, L, -1.5, YC, 0.0, G, vx, 0.5, 3.45, 0.25, "PiedraAldea", base=2.0)
        p.box(vx - 0.27, vx + 0.27, 1.98, 3.72, 0.15, 0.19, "VentanaOscura")
        p.box(vx - 0.02, vx + 0.02, 2.0, 3.68, 0.1, 0.16, "EntramadoAldea")
        for y in (2.55, 3.1):
            p.box(vx - 0.25, vx + 0.25, y - 0.02, y + 0.02, 0.1, 0.16, "EntramadoAldea")
        dovelas(p, vx, 3.45, 0.25, 0.25, 0.17, 5, -0.05, 0.1, semilla=5)
        dado(p, vx - 0.38, vx + 0.38, 1.87, 2.0, -0.09, 0.1, "PiedraAldeaClara")
        for s in (-1, 1):
            for j in range(4):
                w = 0.24 if j % 2 == 0 else 0.16
                xa = vx + s * 0.25
                sillar(p, min(xa, xa + s * w), max(xa, xa + s * w), 2.0 + j * 0.3625 + 0.008, 2.3625 + j * 0.3625 - 0.008, 0.045, "PiedraAldeaClara")
        sillares(p, L, 0.05, YC, 22, 18, huecos=[(vx - 0.55, vx + 0.55, 1.75, 3.95)], clara=0.15)

    # 2. Cadenas de esquina: las dos del frente y la de atrás a la izquierda (se ve de perfil), con todas las
    #    aristas matadas; la otra, en cajas.
    cadena(p, -H, -H, -1, -1, -0.28, YC, 11, clara=0.75)
    cadena(p, H, -H, 1, -1, -0.28, YC, 12, clara=0.75)
    cadena(p, -H, H, -1, 1, -0.28, YC, 13, tipo="dado", clara=0.75)
    # (La esquina de atrás a la derecha no la ve ninguna de las dos cámaras: va sin cadena.)

    # 6. Cornisa: filete y una hilada de bloques que vuela 12 cm.
    cortes = [-0.14, 0.31, 0.83, 1.29, 1.81, L + 0.14]
    for k, (a, b) in enumerate(caras):
        with pared(p, a, b):
            p.box(-0.08, L + 0.08, YC - 0.07, YC, -0.08, 0.1, "PiedraAldea")
            if k in (0, 3):
                for i in range(5):
                    dado(p, cortes[i] + 0.008, cortes[i + 1] - 0.008, YC, YP, -0.12, 0.22, "PiedraAldeaClara" if (i + k) % 2 == 0 else "PiedraAldea", b=0.03)
            else:
                p.box(-0.12, L + 0.12, YC, YP, -0.12, 0.22, "PiedraAldea")
    # Suelo del campanario, en sombra: en la pintura el hueco del arco es oscuro de abajo arriba; claro, desde una
    # cámara que mira desde arriba, llenaba la mitad del hueco y parecía muro.
    p.box(-H + 0.15, H - 0.15, YP - 0.1, YP - 0.01, -H + 0.15, H - 0.15, "PiedraAldeaOscura")

    # 7. Campanario: cuatro machones de esquina de tres hiladas y un arco de dovelas por cara.
    alto = (YA + 0.02 - YP) / 3
    lado = T_HC - RA
    for sx in (-1, 1):
        for sz in (-1, 1):
            for j in range(3):
                bloque(p, (sx * (RA + lado / 2), YP + (j + 0.5) * alto, sz * (RA + lado / 2)), (lado, alto - 0.012, lado),
                       "PiedraAldeaClara" if (j + sx + sz) % 2 else "PiedraAldea", bisel=0.03, azar=0.006, semilla=300 + j * 7 + sx * 3 + sz)
    for k, (a, b) in enumerate(caras[:3]):
        with pared(p, a, b):
            dovelas(p, L / 2, YA, RA, RA, 0.18, 9, 0.04, 0.36, semilla=30 + k, clave=0.03)
    # (El arco de la izquierda no lleva rosca: la cámara lo ve de canto, asomaba por encima del tejado como una oreja,
    # y la pintura enseña ahí el alero seguido y el hueco oscuro debajo.)
    # 8. Interior en sombra detrás de la campana: las cámaras miran hacia atrás y a la derecha a través de los arcos
    #    del frente y de la izquierda, y lo que ven (machones de atrás, el arco trasero) lo tapa un fondo oscuro; el
    #    intradós derecho del arco del frente, que en la pintura está en sombra, lleva una chapa oscura.
    p.box(-T_HC + 0.02, T_HC - 0.02, YP - 0.01, YA - 0.04, 0.3, T_HC - 0.02, "PiedraAldeaOscura")
    p.box(RA - 0.03, RA - 0.012, YP - 0.01, YA + 0.01, -T_HC + 0.03, -RA, "PiedraAldeaOscura")

    # 9. Tejado piramidal, acampanado. Cada cara va en tres paños: dos bajos a los lados de la rosca del arco (que
    #    es la que corta el alero) y el de arriba, por detrás de ella.
    E, YE, R1, Y1, YT = T_E, T_YE, T_R1, T_Y1, T_YT
    hueco = RA + 0.2
    for k in range(4):
        p.push(quarter=k)
        m = (0.12, 0.45, 0.15, 0.25)[k]
        # (En las esquinas de atrás no hay paño bajo: ahí sube el pináculo, a continuación de su machón.)
        if k in (0, 3):
            faldon(p, (-E, YE, -E), (-hueco, YE, -E), (-R1, Y1, -R1), (-hueco, Y1, -R1), 60 + k * 3, fila=0.27, teja=0.3, musgo=m)
        elif k == 1:
            # Atrás a la izquierda (detrás del pináculo): en la pintura el alero izquierdo sigue a nivel hasta la
            # esquina de atrás, por delante del pináculo. Con la cámara mirando desde arriba, lo de atrás se ve más
            # alto: su alero baja 0,35 junto al arco y 0,57 en la esquina (acampanado) para que se vea a nivel con el
            # de delante.
            faldon(p, (-E - 0.06, YE - 0.57, -E - 0.06), (-hueco, YE - 0.35, -E), (-R1, Y1, -R1), (-hueco, Y1, -R1), 60 + k * 3, fila=0.27, teja=0.3,
                   musgo=m)
            cumbrera(p, (-E - 0.08, YE - 0.55, -E - 0.08), (-R1, Y1 + 0.03, -R1), 82, pieza=0.28, ancho=0.22, alto=0.09)
            # Y el paño de en medio, sobre el hueco de la izquierda (que no lleva rosca): el alero queda seguido.
            faldon(p, (-hueco, YE - 0.35, -E), (hueco, YE, -E), (-hueco, Y1, -R1), (hueco, Y1, -R1), 90, fila=0.27, teja=0.3, musgo=m)
        if k in (0, 1):
            faldon(p, (hueco, YE, -E), (E, YE, -E), (hueco, Y1, -R1), (R1, Y1, -R1), 61 + k * 3, fila=0.27, teja=0.3, musgo=m)
        faldon(p, (-R1, Y1, -R1), (R1, Y1, -R1), (-0.05, YT, -0.05), (0.05, YT, -0.05), 62 + k * 3, fila=0.3, teja=0.36, musgo=m)
        # Limas: caballetes del alero al quiebro y del quiebro al vértice.
        if k < 2:
            cumbrera(p, (E + 0.02, YE, -E - 0.02), (R1, Y1 + 0.03, -R1), 80 + k, pieza=0.28, ancho=0.22, alto=0.09)
        cumbrera(p, (R1, Y1 + 0.03, -R1), (0.07, YT + 0.01, -0.07), 70 + k, pieza=0.3, ancho=0.2, alto=0.09)
        if k < 2:
            # Esquinas del frente (k = 0, la derecha; k = 1, la izquierda): remate en pirámide sobre el machón.
            c, a = 0.93, 0.27
            p.hull([(c + sx * a, y, -c + sz * a) for sx in (-1, 1) for sz in (-1, 1) for y in (YE - 0.04, YE + 0.03)] + [(c - 0.05, YE + 0.3, -c + 0.05)],
                   "TejaClara")
        p.pop()
    p.hull([(sx * 0.13, YT - 0.06, sz * 0.13) for sx in (-1, 1) for sz in (-1, 1)] + [(0.0, YT + 0.12, 0.0)], "TejaOscura")
    p.lathe([(0.03, YT + 0.1), (0.055, YT + 0.16), (0.03, YT + 0.22), (0.0, YT + 0.34)], "LatonAldea", segments=6)

    # 10. Pináculos: sombrerete de piedra y remate de latón alto (en la pintura no llevan pirámide de piedra). El de
    #     la izquierda es una columna que sube de la cornisa en la esquina de atrás: el alero acampanado le pasa por
    #     delante y asoma por encima, como en la pintura; el de la derecha va adelantado sobre el costado derecho (en
    #     la esquina lo taparía el tejado y la pintura los enseña a los dos, uno a cada lado). Las puntas, a 6,3 y
    #     6,15 (antes 6,44): la pintura las pone bajas.
    for sx, x, z, pie, tapa in ((-1, -0.88, 0.88, YP, 5.74), (1, 0.98, 0.3, 5.74, 5.6)):
        if tapa - pie > 0.03:
            bloque(p, (x, (pie + tapa) / 2, z), (0.32, tapa - pie, 0.32), "PiedraAldea", bisel=0.03, azar=0.005, semilla=400 + sx * 5)
        bloque(p, (x, tapa + 0.06, z), (0.48, 0.12, 0.48), "PiedraAldeaClara", bisel=0.03)
        p.lathe([(0.05, tapa + 0.11), (0.09, tapa + 0.19), (0.055, tapa + 0.28), (0.028, tapa + 0.33), (0.0, tapa + 0.55)], "LatonAldea",
                center=(x, 0.0, z), segments=6)

    # 8. De dónde cuelga la campana: viga de lado a lado bajo las claves y pendolón hasta el vértice.
    madero(p, (T_CAMPANA[0], 5.68, -0.66), (T_CAMPANA[0], 5.68, 0.66), 0.12, 0.12, "MaderaAldeaOscura")
    p.box(-0.05, 0.05, 5.74, YT - 0.1, -0.05, 0.05, "MaderaAldeaOscura")

    # 12. Hiedra y musgo, donde la pinta la pintura: cuelga de la cornisa por la mitad de atrás del costado izquierdo y
    #     por la esquina del frente (sin tapar la esfera); sube del agua por el costado izquierdo hasta cerca del reloj;
    #     una mata a la derecha de la esfera y un tallo que trepa junto a la puerta.
    de_frente = (0.0, 0.0, -0.9)          # el costado izquierdo se ve de canto: sus hojas se tuercen hacia la cámara
    cortina(p, (-H - 0.14, YP, 0.6), (-1, 0, 0), 1, largo=1.8, ancho=0.85, manto=0.5, hojas=90, hebras=3, vuelo=-0.08, partes=(0.75, 0.9, 1.0),
            sesgo=de_frente, grosor=0.45, tam=0.15)
    cortina(p, (-0.83, YP, -H - 0.14), (0, 0, -1), 2, largo=2.1, ancho=0.6, manto=0.5, hojas=80, hebras=3, vuelo=0.04, partes=(0.72, 0.86, 1.0),
            tam=0.135)
    cortina(p, (-H - 0.14, YP, -0.8), (-1, 0, 0), 6, largo=1.7, ancho=0.42, manto=0.5, hojas=40, hebras=2, vuelo=-0.08, partes=(0.8, 1.0),
            sesgo=de_frente, grosor=0.45, tam=0.14)
    cortina(p, (-H - 0.065, -0.12, 0.45), (-1, 0, 0), 4, largo=2.95, ancho=1.15, manto=0.4, hojas=140, hebras=3, vuelo=0.0, sube=True,
            partes=(0.85, 1.0, 0.7), claro=0.5, sesgo=de_frente, grosor=0.45, tam=0.15)
    cortina(p, (0.74, 3.0, -H - 0.07), (0, 0, -1), 3, largo=1.5, ancho=0.62, manto=0.5, hojas=50, hebras=2, vuelo=0.03, partes=(1.0, 0.75))
    cortina(p, (-0.5, -0.1, -H - 0.06), (0, 0, -1), 5, largo=1.9, ancho=0.32, manto=0.3, hojas=16, hebras=2, vuelo=0.02, sube=True, partes=(1.0, 0.7))
    musgo_losa(p, -1.2, -0.75, YP, -1.27, -0.9, 1, cae=("S", "O"))
    musgo_losa(p, 0.3, 0.8, YP, -1.27, -1.0, 2, cae=("S",))
    return p


# ---- Esfera del reloj: aro oscuro, esfera crema, números romanos y agujas en relieve.

GLIFOS = {"I": (0.36, [((0.0, -0.5), (0.0, 0.5))]),
          "V": (0.66, [((-0.24, 0.5), (0.0, -0.5)), ((0.24, 0.5), (0.0, -0.5))]),
          "X": (0.66, [((-0.24, 0.5), (0.24, -0.5)), ((0.24, 0.5), (-0.24, -0.5))])}
ROMANOS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]


def torre_esfera():
    p = piece("Torre_Reloj_Esfera")
    cx, cy, zw = T_ESFERA
    R = 0.70

    def barra(a, b, ancho, z0, z1, mat):
        """Barra en el plano de la esfera, de a a b (coordenadas de la esfera), entre z0 y z1."""
        d = Vector((b[0] - a[0], b[1] - a[1], 0.0))
        d.normalize()
        nx, ny = -d.y * ancho / 2.0, d.x * ancho / 2.0
        p.hull([(cx + q[0] + s * nx, cy + q[1] + s * ny, z) for q in (a, b) for s in (-1, 1) for z in (z0, z1)], mat)

    aro(p, (cx, cy, 0.0), "z", R - 0.11, R, zw + 0.02, zw - 0.15, 20, "MaderaAldea")
    zf = zw - 0.085
    p.frustum((cx, cy, zf), (0.0, 0.0, 1.0), R - 0.09, R - 0.09, 0.1, 20, "EsferaReloj")
    # Números romanos, con la cabeza hacia fuera.
    alto, trazo = 0.125, 0.03
    for k, numero in enumerate(ROMANOS, start=1):
        ang = math.radians(90.0 - 30.0 * k)
        fuera = (math.cos(ang), math.sin(ang))
        dcha = (math.sin(ang), -math.cos(ang))
        total = sum(GLIFOS[g][0] for g in numero)
        s0 = -total / 2.0
        for g in numero:
            w, trazos = GLIFOS[g]
            for (sa, ta), (sb, tb) in trazos:
                pa = tuple(fuera[i] * (0.505 + ta * alto) + dcha[i] * ((s0 + w / 2.0 + sa) * alto) for i in range(2))
                pb = tuple(fuera[i] * (0.505 + tb * alto) + dcha[i] * ((s0 + w / 2.0 + sb) * alto) for i in range(2))
                barra(pa, pb, trazo, zf - 0.022, zf + 0.004, "HierroAldea")
            s0 += w
    # Agujas: la de las horas hacia las diez y la de los minutos hacia las dos.
    for (grados, largo, ancho, z0) in ((148.0, 0.36, 0.06, zf - 0.05), (32.0, 0.53, 0.05, zf - 0.075)):
        ang = math.radians(grados)
        d = (math.cos(ang), math.sin(ang))
        n = (-math.sin(ang), math.cos(ang))

        def pt(u, v, z):
            return (cx + d[0] * u + n[0] * v, cy + d[1] * u + n[1] * v, z)

        p.hull([pt(u, s * w, z) for (u, w) in ((-0.1, ancho * 0.5), (largo * 0.7, ancho * 0.3)) for s in (-1, 1) for z in (z0, z0 - 0.022)], "HierroAldea")
        p.hull([pt(u, v, z) for (u, v) in ((largo * 0.6, 0.0), (largo * 0.76, ancho * 1.0), (largo, 0.0), (largo * 0.76, -ancho * 1.0)) for z in (z0, z0 - 0.022)],
               "HierroAldea")
    p.frustum((cx, cy, zf - 0.115), (0.0, 0.0, 1.0), 0.045, 0.045, 0.12, 8, "HierroAldea")
    return p


def torre_campana():
    """Campana de bronce con su yugo de madera (travesaño y pendolón, la cruz que se ve en la pintura), badajo y
    cuerda gruesa hasta el suelo del campanario. Cuelga de la viga del campanario."""
    p = piece("Torre_Campana")
    p.push(T_CAMPANA[0], 0.0, T_CAMPANA[1])
    yy = T_YUGO                    # cara de abajo del yugo
    bloque(p, (0.0, yy + 0.05, 0.0), (0.72, 0.1, 0.11), "MaderaAldea", bisel=0.02)
    p.box(-0.05, 0.05, yy - 0.02, 5.63, -0.05, 0.05, "MaderaAldea")          # pendolón hasta la viga del campanario
    for x in (-0.14, 0.14):
        p.box(x - 0.025, x + 0.025, yy - 0.05, yy + 0.115, -0.07, 0.07, "HierroAldea")
    y0 = yy - 0.53
    perfil = [(0.30, 0.0), (0.315, 0.025), (0.30, 0.05), (0.27, 0.06), (0.262, 0.1), (0.25, 0.105), (0.215, 0.2), (0.186, 0.31), (0.172, 0.39), (0.14, 0.455),
              (0.07, 0.49), (0.0, 0.5)]
    p.lathe(perfil, "BronceAldea", center=(0.0, y0, 0.0), segments=14)
    p.box(-0.06, 0.06, yy - 0.05, yy, -0.045, 0.045, "BronceAldea")
    # Badajo, que asoma por debajo del vaso (en la pintura se ve bajo la campana), y el cabo de la cuerda hasta el suelo.
    p.frustum((0.0, y0 - 0.06, 0.0), (0.0, 1.0, 0.0), 0.035, 0.025, 0.28, 6, "HierroAldea")
    p.hull([(0.0, y0 - 0.15, 0.0), (0.0, y0 - 0.02, 0.0)] + [(0.065 * math.cos(i * math.pi / 3), y0 - 0.085, 0.065 * math.sin(i * math.pi / 3)) for i in range(6)],
           "HierroAldea")
    p.sweep([(0.0, y0 - 0.13, 0.0), (0.01, T_YP - 0.03, 0.01)], [0.03, 0.03], "CuerdaAldea", segments=5)
    p.pop()
    return p


# ================================================================ Casa del relojero
#
# Rasgos de la pintura (det-relojero.jpg):
#  1. Casa pequeña de entramado (yeso crema y vigas oscuras gruesas) subida sobre pilotes.
#  2. La pintura la dibuja en perspectiva caballera: la fachada (engranaje y puerta) de frente y todo lo que va
#     hacia el fondo, corrido a la izquierda. Por eso enseña a la vez la fachada y el hastial izquierdo.
#  3. Tejados cruzados de tejas rojas: el largo, con la cumbrera paralela a la fachada y mucho musgo en el faldón
#     del frente, y el del cuerpo de la puerta, que sale hacia delante con su hastial. Caballetes gordos.
#  4. Hastial izquierdo con ventana redonda en rueda (aro de madera, ocho radios, cristal encendido) y tirante.
#  5. Buhardilla de cajón con tapa de madera, arriba en el faldón del frente.
#  6. Dos chimeneas de piedra con cornisa por detrás de la cumbrera; la de la derecha, más gorda.
#  7. Fachada: a la izquierda el paño del engranaje (pieza aparte) sobre una repisa de piedra; a la derecha, la
#     puerta en arco con cerco claro y un farol a cada lado, y encima, en voladizo, una ventana encendida.
#  8. Letrero colgado de un brazo en la esquina derecha: tabla con un engranaje de latón.
#  9. Anejo bajo pegado al hastial izquierdo, con tejadillo muy empinado y ventana encendida en su testero.
# 10. Detrás del anejo, porche de postes con tejadillo; delante, balcón de tablas con cajas y un poste con cabeza
#     de piedra.
# 11. Terraza de tablas a 2,0 m ante la puerta y por el costado derecho, con barandas y un tiesto junto a la puerta.
# 12. Pilotes con jabalcones y riostras en aspa; escalerilla colgada bajo la repisa del engranaje.
#
# Cómo está hecha. Con el giro del plano (−8°) una casa a escuadra enseña la fachada y deja el hastial izquierdo
# de canto: no se parece a la pintura, que enseña los dos. La casa se modela a escuadra y luego se INCLINA en
# planta (`cizalla`): la fachada no se mueve y cada metro de fondo se corre RS metros a la izquierda, que es lo
# que mide la pintura (el tirante del hastial y la cumbrera del cuerpo de la puerta dan 0,9). La terraza, las
# barandas y los pilotes NO se inclinan: van donde manda el plano. Medidas tomadas con la cámara de la pintura.

F = 2.0                                    # suelo de la casa y de la terraza (plano §4.2)
RS = 0.9                                   # cizalla de la casa: lo que va 1 m hacia el fondo se corre 0,9 m a la izquierda
RX0, RXB, RX1 = -1.1, 0.5, 2.0             # fachada: paño del engranaje (RX0…RXB) y cuerpo de la puerta (RXB…RX1)
RZ0, RZ1 = -0.7, 1.1                       # frente y trasera de la casa
RZC = (RZ0 + RZ1) / 2.0                    # cumbrera del tejado largo
RXC = (RXB + RX1) / 2.0                    # cumbrera del hastial cruzado
RY1 = F + 1.5                              # carrera del primer piso y tirante del hastial
RVE = 0.2                                  # vuelo de los aleros
RYE, RYEB, RCA = F + 1.8, F + 1.57, F + 2.95       # tejado largo: canto del alero por delante y por detrás, y cumbrera
MA = (RCA - RYE) / (RZC - RZ0 + RVE)       # pendiente del faldón del frente
MAB = (RCA - RYEB) / (RZ1 + RVE - RZC)     # pendiente del faldón de atrás (el alero de atrás queda más bajo)
RYA, RYAB = RYE + RVE * MA, RYEB + RVE * MAB       # altura del tejado en el plano de los muros del frente y de atrás
RYBE, RCB = F + 2.09, F + 3.0              # hastial cruzado: canto de sus aleros y cumbrera (algo más alta que la larga)
MB = (RCB - RYBE) / (RXC - RXB + RVE)      # su pendiente
RYB = RYBE + RVE * MB                      # altura del hastial cruzado en sus muros
RVJ = 0.06                                 # lo que vuela el piso alto sobre la puerta
EJE_ENGRANAJE = (-0.16, F + 0.8, RZ0 - 0.15)
R_FAROLES = ((0.73, F + 1.12, RZ0 - 0.2), (1.79, F + 1.24, RZ0 - 0.2))        # anillas de los dos faroles
R_CHIMENEAS = ((0.82, 0.6, 0.25, F + 3.4), (1.8, 0.35, 0.36, F + 3.48))       # x, z (sin inclinar), lado y alto del fuste


def rx(x, z):
    """Abscisa en la que queda, con la casa ya inclinada, un punto que se modeló en (x, z)."""
    return x - RS * (z - RZ0)


# Boca de la chimenea gorda (de donde sale el humo), con la casa ya inclinada.
R_HUMO = (rx(R_CHIMENEAS[1][0], R_CHIMENEAS[1][1]), R_CHIMENEAS[1][3] + 0.245, R_CHIMENEAS[1][1])


def cizalla(p, s, z0):
    """Inclina en planta todo lo modelado hasta ahora en la pieza: cada punto se corre s metros hacia −x por cada
    metro de fondo (z − z0); el plano z = z0 no se mueve."""
    for v in p.bm.verts:
        v.co.x += s * (-v.co.y - z0)      # en Blender, x = −x de Unity e y = −z de Unity


def tablas_borde(p, x_pie, y_pie, x_cima, y_cima, z, semilla):
    """Tabla de borde gruesa de un hastial (marco de la pared), de un pie del alero a la cima, y su rollizo."""
    madero(p, (x_pie, y_pie - 0.12, z), (x_cima, y_cima - 0.12, z), 0.07, 0.2, "MaderaAldeaOscura")
    p.frustum((x_pie + (0.1 if x_cima > x_pie else -0.1), y_pie - 0.02, z - 0.06), (0.0, 0.0, 1.0), 0.06, 0.06, 0.1, 8, "MaderaAldeaClara")


def puerta_relojero(p, x, y0):
    """Puerta en arco (marco de la pared): hoja de tablas, cerco claro de dovelas con clave, tirador y umbral."""
    w, recta = 0.25, 0.9
    for i in range(4):
        xa = x - w + 2 * w * i / 4
        p.box(xa + 0.005, xa + 2 * w / 4 - 0.005, y0 + 0.02, y0 + recta, -0.04, 0.02, "MaderaAldea" if i % 2 else "MaderaAldeaOscura")
    pts = arco_pts(x, y0 + recta, w, w, 6)
    p.hull([(px_, py_, z) for (px_, py_) in pts for z in (-0.04, 0.02)], "MaderaAldea")
    p.box(x - 0.012, x + 0.012, y0 + 0.02, y0 + recta + w - 0.02, -0.05, -0.03, "EntramadoAldea")
    for yy in (y0 + 0.2, y0 + 0.74):
        p.box(x - w + 0.01, x + w - 0.01, yy, yy + 0.045, -0.052, -0.035, "HierroAldea")
    p.box(x + 0.07, x + 0.14, y0 + 0.47, y0 + 0.58, -0.07, -0.035, "LatonAldea")
    dovelas(p, x, y0 + recta, w, w, 0.11, 7, -0.075, 0.03, semilla=8, mats=("MaderaAldeaClara",), clave=0.035, var=0.008, bisel=0.016, junta=0.006)
    for s in (-1, 1):
        for j in range(3):
            xa = x + s * w
            sillar(p, min(xa, xa + s * 0.11), max(xa, xa + s * 0.11), y0 + j * recta / 3 + 0.004, y0 + (j + 1) * recta / 3 - 0.004, 0.075, "MaderaAldeaClara", b=0.016)
    p.box(x - 0.42, x + 0.42, y0, y0 + 0.04, -0.2, 0.0, "MaderaAldea")


def relojero_muros(p):
    # ---- Frente, paño del engranaje: entramado sin montantes (la repisa de piedra va después, sin inclinar).
    with pared(p, (RX0, RZ0), (RXB, RZ0)) as largo:
        muro_entramado(p, largo, F, RYA, 41, montantes=0, riostras=False)
        p.box(-0.08, 0.2, F, RYA, -0.08, 0.05, "EntramadoAldea")                          # poste de esquina, grueso
    # ---- Frente, cuerpo de la puerta: planta baja y piso alto con su hastial, en un voladizo corto.
    with pared(p, (RXB, RZ0), (RX1, RZ0)) as largo:
        m = largo / 2.0
        muro_entramado(p, largo, F, RY1, 42, montantes=0, riostras=False)
        puerta_relojero(p, m, F)
        p.box(-0.1, 0.1, F, RY1, -0.085, 0.05, "EntramadoAldea")                          # poste entre el engranaje y la puerta
        p.box(largo - 0.17, largo + 0.04, F, RY1, -0.08, 0.05, "EntramadoAldea")          # poste de la esquina derecha
        v = RVJ
        fondo = RZC - RZ0                                                                 # hasta la cumbrera larga
        p.hull([(x, y, z) for (x, y) in ((0.0, RY1), (largo, RY1), (largo, RYB), (m, RCB - 0.04), (0.0, RYB)) for z in (-v, fondo)], "YesoAldea")
        p.box(-0.14, largo + 0.04, RY1 - 0.11, RY1 + 0.09, -v - 0.1, 0.04, "EntramadoAldea")        # carrera
        for x in (0.0, largo - 0.06):                                                     # zapatas bajo la carrera
            p.hull([(x + dx, y, z) for dx in (-0.08, 0.08) for (y, z) in ((RY1 - 0.11, -v - 0.09), (RY1 - 0.11, -0.085), (RY1 - 0.42, -0.085))], "MaderaAldea")
        p.push(dz=-v)
        ventana(p, m, F + 2.0, 0.5, 0.5, luz=True)
        for x in (0.07, largo - 0.07):
            p.box(x - 0.08, x + 0.08, RY1 + 0.09, RYB, -0.05, 0.03, "EntramadoAldea")
        for s in (-1, 1):
            x = m + s * 0.4
            p.box(x - 0.045, x + 0.045, RY1 + 0.09, RYB + (m - 0.4) * MB - 0.06, -0.045, 0.03, "EntramadoAldea")
        yc = F + 2.4
        wc = (RCB - yc) / MB
        p.box(m - wc - 0.02, m + wc + 0.02, yc - 0.01, yc + 0.09, -0.05, 0.03, "EntramadoAldea")     # nudillo sobre la ventana
        p.box(m - 0.05, m + 0.05, yc + 0.09, RCB - 0.14, -0.045, 0.03, "EntramadoAldea")
        for s in (-1, 1):
            tablas_borde(p, m + s * (m + RVE + 0.02), RYBE - 0.02 * MB, m, RCB, -0.16, 0)
        p.frustum((m, RCB - 0.22, -0.25), (0.0, 0.0, 1.0), 0.075, 0.075, 0.14, 8, "MaderaAldeaClara")
        p.pop()
    # ---- Hastial izquierdo, con la ventana de rueda. En su marco, x = 0 es la esquina de atrás.
    with pared(p, (RX0, RZ1), (RX0, RZ0)) as largo:
        m = largo / 2.0
        muro_entramado(p, largo, F, RY1, 43, montantes=1, riostras=False)
        p.hull([(x, y, z) for (x, y) in ((0.0, RY1), (largo, RY1), (largo, RYA), (m, RCA - 0.05), (0.0, RYAB)) for z in (0.0, 0.16)], "YesoAldea")
        p.box(-0.12, largo + 0.1, RY1 - 0.1, RY1 + 0.1, -0.09, 0.04, "EntramadoAldea")              # tirante
        p.box(largo - 0.2, largo + 0.05, F, RYA, -0.08, 0.05, "EntramadoAldea")                     # poste de la esquina del frente
        p.box(-0.05, 0.17, F, RYAB, -0.075, 0.05, "EntramadoAldea")                                 # poste de la esquina de atrás
        yv, rv = F + 2.18, 0.25
        p.frustum((m, yv, -0.03), (0.0, 0.0, 1.0), rv, rv, 0.05, 12, "VentanaLuz")
        ring(p, (m, yv, -0.05), "z", rv + 0.04, 0.11, 0.045, 12, "MaderaAldea")
        for k in range(4):
            a = math.radians(45.0 * k + 22.5)
            c, s = math.cos(a), math.sin(a)
            p.hull([(m + u * c - w * s, yv + u * s + w * c, z) for u in (-rv, rv) for w in (-0.016, 0.016) for z in (-0.06, -0.025)], "MaderaAldea")
        p.frustum((m, yv, -0.075), (0.0, 0.0, 1.0), 0.05, 0.05, 0.05, 8, "MaderaAldeaClara")
        p.box(m + 0.405, m + 0.495, RY1 + 0.1, RYA + 0.45 * MA - 0.06, -0.045, 0.03, "EntramadoAldea")
        p.box(m - 0.495, m - 0.405, RY1 + 0.1, RYAB + 0.45 * MAB - 0.06, -0.045, 0.03, "EntramadoAldea")
        p.box(m - 0.05, m + 0.05, yv + rv + 0.08, RCA - 0.16, -0.045, 0.03, "EntramadoAldea")
        tablas_borde(p, largo + RVE + 0.02, RYE - 0.02 * MA, m, RCA, -0.2, 1)
        tablas_borde(p, -RVE - 0.02, RYEB - 0.02 * MAB, m, RCA, -0.2, 1)
        p.frustum((m, RCA - 0.24, -0.29), (0.0, 0.0, 1.0), 0.08, 0.08, 0.14, 8, "MaderaAldeaClara")
    # ---- Costado derecho y trasera: la cámara no los ve; van lisos.
    with pared(p, (RX1, RZ0), (RX1, RZ1)) as largo:
        p.hull([(x, y, z) for (x, y) in ((0.0, F), (largo, F), (largo, RYAB), (largo / 2, RCA - 0.05), (0.0, RYA)) for z in (0.0, 0.14)], "YesoAldea")
        p.box(-0.04, 0.17, F, RY1, -0.07, 0.05, "EntramadoAldea")
    with pared(p, (RX1, RZ1), (RX0, RZ1)) as largo:
        p.box(0.0, largo, F, RYAB, 0.0, 0.14, "YesoAldea")
    # ---- Forjado.
    p.box(RX0, RX1, F - 0.16, F, RZ0, RZ1, "MaderaAldeaOscura")


def relojero_tejados(p):
    ze, zt = RZ0 - RVE, RZ1 + RVE
    xl, xr = RX0 - 0.18, RX1 + 0.15

    def PA(x, s):
        """Punto del faldón del frente: s = 0 en el alero, 1 en la cumbrera."""
        return (x, RYE + s * (RCA - RYE), ze + s * (RZC - ze))

    def PT(x, s):
        """Punto del faldón de atrás."""
        return (x, RYEB + s * (RCA - RYEB), zt - s * (zt - RZC))

    xbl, xbr = RXB - RVE, RX1 + RVE
    zf = RZ0 - RVJ - 0.18                                   # alero del hastial cruzado, por delante de su muro
    s0 = (RYBE - RYE) / (RCA - RYE)                         # donde el alero del hastial cruzado toca el faldón largo
    z0v = PA(0.0, s0)[2]
    # El hastial cruzado es tan alto como el tejado largo: sus limahoyas suben hasta la cumbrera larga.
    xva, xvb = xbl + (RCA - RYBE) / MB, xbr - (RCA - RYBE) / MB
    k = (xva - xbl) / (1.0 - s0)                            # lo que avanza la limahoya en x por unidad de s
    xv0 = xbl - k * s0                                      # la limahoya izquierda, alargada hasta el alero
    sd = s0 + (xbr - xr) / k                                # donde la limahoya derecha se sale por el borde del tejado
    # Tejado largo, faldón del frente: el paño grande (el del musgo), el rincón bajo el alero del hastial cruzado y
    # el pico de la derecha. Detrás, un solo paño.
    faldon(p, PA(xl, 0.0), PA(xv0, 0.0), PA(xl, 1.0), PA(xva, 1.0), 51, fila=0.22, teja=0.27, musgo=0.07)
    # Musgo: matas tendidas sobre las tejas del paño grande, por el centro, como en la pintura (no van por tejas).
    largo = math.hypot(RCA - RYE, RZC - ze)
    ny, nz = (RZC - ze) / largo, -(RCA - RYE) / largo       # normal del faldón, hacia fuera
    rng = random.Random(4151)
    for (x, s, r) in ((-0.1, 0.42, 0.36), (0.28, 0.28, 0.27), (-0.45, 0.24, 0.22), (0.14, 0.62, 0.2), (0.6, 0.15, 0.18), (-0.62, 0.52, 0.15)):
        cx, cy, cz = PA(x, s)
        n = 9
        radios = [r * rng.uniform(0.55, 1.1) for _ in range(n)]
        verts = [(cx, cy + ny * 0.2, cz + nz * 0.2)]
        # Cojín bajo: cima, un anillo a media altura y el borde, a ras de las tejas.
        for (parte, alza, desfase) in ((0.55, 0.185, 0.5), (1.0, 0.118, 0.0)):
            for i in range(n):
                a = 2.0 * math.pi * (i + desfase) / n
                rr = radios[i] * parte
                qx, qy, qz = PA(x + rr * math.cos(a), s + rr * math.sin(a) / largo)
                verts.append((qx, qy + ny * alza, qz + nz * alza))
        caras = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            caras += [[1 + i, 1 + n + i, 1 + n + j], [1 + i, 1 + n + j, 1 + j]]
        lamina(p, verts, caras, "MusgoAldea", (cx, cy - 1.0, cz + 0.6), normal_up=0.5)
    faldon(p, PA(xv0, 0.0), PA(RXB - 0.02, 0.0), PA(xbl, s0), PA(RXB - 0.02, s0), 52, fila=0.2, teja=0.3, musgo=0.05)
    faldon(p, PA(xr - 0.02, sd), PA(xr, sd), PA(xvb, 1.0), PA(xr, 1.0), 53, fila=0.26, teja=0.3, musgo=0.05)
    faldon(p, PT(xr, 0.0), PT(xl, 0.0), PT(xr, 1.0), PT(xl, 1.0), 54, fila=0.45, teja=0.6, musgo=0.05)
    cumbrera(p, (xl - 0.06, RCA + 0.03, RZC), (xr + 0.06, RCA + 0.03, RZC), 55, pieza=0.36, ancho=0.3, alto=0.14)
    # Hastial cruzado: dos faldones hasta la cumbrera larga y su caballete, que sigue hasta la chimenea.
    faldon(p, (xbl, RYBE, zf), (xbl, RYBE, z0v), (RXC, RCB, zf), (xva, RCA, RZC), 56, fila=0.26, teja=0.3, musgo=0.08)
    faldon(p, (xbr, RYBE, z0v), (xbr, RYBE, zf), (xvb, RCA, RZC), (RXC, RCB, zf), 57, fila=0.26, teja=0.3, musgo=0.05)
    cumbrera(p, (RXC, RCB + 0.03, zf - 0.05), (RXC, RCB + 0.03, 0.7), 58, pieza=0.36, ancho=0.3, alto=0.14)
    # Tejas de borde por los hastiales.
    for (a, b, s) in (((xbl - 0.02, RYBE, zf + 0.04), (RXC, RCB, zf + 0.04), 59), ((xbr + 0.02, RYBE, zf + 0.04), (RXC, RCB, zf + 0.04), 60),
                      ((xl + 0.04, RYE, ze - 0.02), (xl + 0.04, RCA, RZC), 61), ((xl + 0.04, RYEB, zt + 0.02), (xl + 0.04, RCA, RZC), 62)):
        cumbrera(p, a, b, s, pieza=0.3, ancho=0.2, alto=0.08)
    # Tabla del alero y cabezas de los pares.
    p.box(xl + 0.06, RXB - 0.05, RYE - 0.1, RYE + 0.03, ze + 0.02, ze + 0.07, "MaderaAldeaOscura")
    for x in (-0.9, -0.5, -0.1, 0.3):
        madero(p, (x, RYA - 0.07, RZ0 + 0.02), (x, RYE - 0.04, ze + 0.05), 0.08, 0.1, "MaderaAldea")
    # 5. Buhardilla de cajón, pegada a la cumbrera en el faldón del frente.
    xa, xb = -0.84, -0.42
    _, yf, zb0 = PA(0.0, 0.6)
    p.hull([(x, y, z) for x in (xa, xb) for (y, z) in ((yf - 0.05, zb0), (yf + 0.42, zb0), (RCA, RZC))], "MaderaAldea")
    p.hull([(x, y, z) for x in (xa - 0.06, xb + 0.06) for (y, z) in ((yf + 0.42, zb0 - 0.08), (yf + 0.48, zb0 - 0.08), (RCA + 0.1, RZC), (RCA + 0.16, RZC))],
           "MaderaAldea")
    with pared(p, (xa, zb0), (xb, zb0)) as largo:
        ventana(p, largo / 2, yf + 0.22, 0.26, 0.24, luz=False, cruz=False)
        for x in (0.0, largo - 0.06):
            p.box(x, x + 0.06, yf, yf + 0.42, -0.035, 0.02, "EntramadoAldea")
    # 6. Chimeneas, por detrás de la cumbrera. Van finas: inclinadas, enseñan el frente y el costado.
    (xa, za, la, ya), (xb, zb, lb, yb) = R_CHIMENEAS
    chimenea(p, xa, za, RCA - 0.75, ya, 5, lado=la)
    p.frustum((xa, ya + 0.24, za), (0.0, 1.0, 0.0), 0.04, 0.04, 0.26, 6, "LatonAldea")
    chimenea(p, xb, zb, RCA - 0.55, yb, 6, lado=lb)


def relojero_anejo(p):
    """9. Anejo pegado al hastial izquierdo: cuerpo bajo y poco saliente, con tejadillo muy empinado."""
    XA, ZA0, ZA1 = RX0 - 0.45, -0.2, 0.95
    y_muro, y_arriba = F + 0.73, F + 1.4
    xe, y_alero = XA - 0.12, F + 0.55
    # Testero del frente, con la ventana encendida.
    with pared(p, (XA, ZA0), (RX0, ZA0)) as largo:
        p.hull([(x, y, z) for (x, y) in ((0.0, F), (largo, F), (largo, y_arriba), (0.0, y_muro)) for z in (0.0, 0.12)], "YesoAldea")
        p.box(-0.04, 0.07, F, y_muro, -0.05, 0.03, "EntramadoAldea")
        p.box(-0.04, largo, F, F + 0.09, -0.045, 0.03, "EntramadoAldea")
        ventana(p, 0.25, F + 0.44, 0.24, 0.4, luz=True)
    # Costado, con zócalo de piedra y ventana apagada.
    with pared(p, (XA, ZA1), (XA, ZA0)) as largo:
        muro_entramado(p, largo, F + 0.12, y_muro, 47, grueso=0.12, montantes=1, riostras=False, ventanas=[(0.38, F + 0.44, 0.26, 0.3, False)])
        for i in range(3):
            dado(p, largo * i / 3 + 0.005, largo * (i + 1) / 3 - 0.005, F - 0.02, F + 0.14, -0.07, 0.1, "PiedraAldeaClara" if i % 2 == 0 else "PiedraAldea", b=0.02)
    with pared(p, (RX0, ZA1), (XA, ZA1)) as largo:
        p.hull([(x, y, z) for (x, y) in ((0.0, F), (largo, F), (largo, y_muro), (0.0, y_arriba)) for z in (0.0, 0.12)], "YesoAldea")
    # Tejadillo, con sus tejas de borde por el frente.
    faldon(p, (xe, y_alero, ZA1 + 0.08), (xe, y_alero, ZA0 - 0.1), (RX0 + 0.02, y_arriba + 0.03, ZA1 + 0.08), (RX0 + 0.02, y_arriba + 0.03, ZA0 - 0.1), 63,
           fila=0.21, teja=0.24, musgo=0.03)
    cumbrera(p, (xe, y_alero + 0.02, ZA0 - 0.1), (RX0 + 0.02, y_arriba + 0.05, ZA0 - 0.1), 65, pieza=0.26, ancho=0.14, alto=0.06)
    p.box(xe + 0.02, xe + 0.08, y_alero - 0.08, y_alero + 0.02, ZA0 - 0.08, ZA1 + 0.06, "MaderaAldeaOscura")


def caja(p, cx, cz, lado, alto, giro, mat, y):
    """Caja de tablas con listones en las esquinas y cerco."""
    p.push(cx, y, cz, yaw=giro)
    h = lado / 2.0
    p.box(-h, h, 0.0, alto, -h, h, mat)
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.box(sx * h - 0.035, sx * h + 0.035, 0.0, alto + 0.02, sz * h - 0.035, sz * h + 0.035, "MaderaAldeaOscura")
    p.box(-h - 0.02, h + 0.02, alto - 0.07, alto, -h - 0.02, h + 0.02, "MaderaAldeaOscura")
    p.box(-h + 0.04, h - 0.04, alto - 0.03, alto + 0.012, -h + 0.04, h - 0.04, "MaderaAldeaClara")
    p.pop()


def relojero_balcon(p):
    """10. Balcón de tablas delante del anejo y porche con tejadillo detrás. Va con la casa ya inclinada: en
    coordenadas reales."""
    XB0, ZB0, ZB1 = -3.9, -0.25, 1.38
    XA = RX0 - 0.45

    def tope(z):
        """Hasta dónde llega el balcón por la derecha: el costado del anejo y, detrás de él, el hastial."""
        return rx(XA, z) - 0.03 if z < 0.97 else rx(RX0, RZ1) + 0.02

    for i in range(7):
        z = ZB0 + 0.116 + i * 0.233
        tabla(p, (XB0 - (0.05 if i % 3 == 1 else 0.0), z), (tope(z + 0.116), z), 0.223, 0.06, "MaderaAldea" if i % 2 else "MaderaAldeaClara", y=F - 0.06,
              semilla=100 + i)
    p.hull([(x, y, z) for (x, z) in ((XB0 + 0.02, ZB0 + 0.02), (tope(ZB0 + 0.25) - 0.02, ZB0 + 0.02), (tope(1.2) - 0.02, ZB1 - 0.02), (XB0 + 0.02, ZB1 - 0.02))
            for y in (F - 0.09, F - 0.055)], "MaderaAldeaOscura")
    madero(p, (XB0 - 0.04, F - 0.17, ZB0 + 0.08), (tope(ZB0 + 0.2), F - 0.17, ZB0 + 0.08), 0.14, 0.2, "MaderaAldeaOscura")
    madero(p, (XB0 + 0.08, F - 0.17, ZB0), (XB0 + 0.08, F - 0.17, ZB1), 0.14, 0.2, "MaderaAldeaOscura")
    madero(p, (XB0 - 0.04, F - 0.17, ZB1 - 0.08), (tope(1.2), F - 0.17, ZB1 - 0.08), 0.14, 0.2, "MaderaAldeaOscura")
    # Cajas.
    caja(p, -3.5, 0.52, 0.52, 0.46, 8.0, "MaderaAldea", F)
    caja(p, -2.98, 0.4, 0.4, 0.34, -12.0, "MaderaAldeaClara", F)
    # Cabeza de piedra del poste del frente (el pilote va con los demás).
    bloque(p, (-3.48, F + 0.06, ZB0 + 0.08), (0.3, 0.2, 0.3), "PiedraAldeaClara", bisel=0.03)
    # Porche: tejadillo tendido hacia la izquierda sobre postes, detrás del anejo.
    XP0, XP1, ZP0, ZP1 = -3.95, -2.9, 0.55, 1.42
    y0, y1 = F + 1.0, F + 1.3
    for (x, z) in ((-3.5, ZP0 + 0.08), (-3.05, ZP0 + 0.08), (-3.82, ZP1 - 0.1)):
        t = (x - XP0) / (XP1 - XP0)
        p.box(x - 0.055, x + 0.055, F, y0 + t * (y1 - y0) - 0.1, z - 0.055, z + 0.055, "MaderaAldea")
    for z in (ZP0 + 0.08, ZP1 - 0.1):
        madero(p, (XP0 - 0.05, y0 - 0.08, z), (XP1 + 0.25, y1 + 0.0, z), 0.08, 0.1, "MaderaAldeaOscura")
    faldon(p, (XP0, y0, ZP1), (XP0, y0, ZP0), (XP1, y1, ZP1), (XP1, y1, ZP0), 64, fila=0.3, teja=0.3, musgo=0.05)
    p.box(XP0 - 0.02, XP0 + 0.05, y0 - 0.1, y0 + 0.01, ZP0 + 0.02, ZP1 - 0.02, "MaderaAldeaOscura")


def baranda(p, puntos, y, alto=0.62, semilla=0):
    """Baranda de madera por unos puntos (x, z): un poste con cabeza en cada punto, pasamanos y travesaño."""
    rng = random.Random(semilla * 29 + 1)
    for (x, z) in puntos:
        h = 0.065
        p.box(x - h, x + h, y - 0.1, y + alto + 0.06, z - h, z + h, "MaderaAldea")
        p.box(x - h - 0.02, x + h + 0.02, y + alto + 0.06, y + alto + 0.11, z - h - 0.02, z + h + 0.02, "MaderaAldeaClara")
    for (a, b) in zip(puntos, puntos[1:]):
        sube = rng.uniform(-0.015, 0.015)
        madero(p, (a[0], y + alto - 0.05 + sube, a[1]), (b[0], y + alto - 0.05 - sube, b[1]), 0.08, 0.09, "MaderaAldeaClara")
        madero(p, (a[0], y + alto * 0.48, a[1]), (b[0], y + alto * 0.48 + sube, b[1]), 0.055, 0.06, "MaderaAldea")


# Suelo pisable de la terraza (coordenadas de la casa, y = F), como lo fija el plano (§4.2): franja del frente
# (x 0…3, z −1,7…−0,7) y costado derecho (x 2…3, z −0,7…2,1).
R_TZ0, R_TZ1 = -1.7, 2.1           # borde del frente y borde de atrás
R_TERRAZA = [(0.0, R_TZ0), (3.0, R_TZ0), (3.0, R_TZ1), (RX1, R_TZ1), (RX1, RZ0), (0.0, RZ0)]
R_HUECO_FRENTE = (0.25, 2.05)      # x libre en la baranda del frente: la escalera llega en diagonal, centrada en x = 1,16
R_HUECO_COSTADO = (-0.95, 0.35)    # z libre en la baranda del costado derecho: por ahí sale la subida al risco
R_ESCALERA = (1.16, F, R_TZ0)      # donde llega la escalera
R_SUBIDA = (3.0, F, -0.3)          # donde sale la subida al risco


def relojero_terraza(p):
    """11. Terraza: tablas a y = F exactos, largueros, barandas y tiestos. No se inclina: es la del plano."""
    XT0, XT1, ZT0, ZT1 = 0.0, 3.0, R_TZ0, R_TZ1
    # Franja del frente: cuatro hiladas de tablas a lo largo de la fachada, a matajunta.
    for i in range(4):
        z = ZT0 + 0.125 + i * 0.25
        corte = (1.3, 1.9, 1.1, 1.7)[i]
        tabla(p, (XT0 - (0.04 if i == 1 else 0.0), z), (corte, z), 0.24, 0.06, "MaderaAldeaClara" if i % 2 else "MaderaAldea", y=F - 0.06, semilla=200 + i)
        tabla(p, (corte, z), (XT1 + (0.05 if i == 2 else 0.0), z), 0.24, 0.06, "MaderaAldea" if i % 2 else "MaderaAldeaClara", y=F - 0.06, semilla=210 + i)
    # Costado derecho: tablas atravesadas.
    for i in range(11):
        z = RZ0 + 0.127 + i * 0.2545
        tabla(p, (RX1, z), (XT1 + (0.04 if i % 3 == 0 else 0.0), z), 0.245, 0.06, "MaderaAldea" if i % 2 else "MaderaAldeaClara", y=F - 0.06, semilla=230 + i)
    p.box(XT0 + 0.02, XT1 - 0.02, F - 0.09, F - 0.055, ZT0 + 0.02, RZ0, "MaderaAldeaOscura")
    p.box(RX1, XT1 - 0.02, F - 0.09, F - 0.055, RZ0, ZT1 - 0.02, "MaderaAldeaOscura")
    # Largueros de canto bajo los bordes.
    madero(p, (XT0 - 0.05, F - 0.17, ZT0 + 0.08), (XT1 + 0.05, F - 0.17, ZT0 + 0.08), 0.14, 0.2, "MaderaAldeaOscura")
    madero(p, (XT1 - 0.08, F - 0.17, ZT0), (XT1 - 0.08, F - 0.17, ZT1 + 0.05), 0.14, 0.2, "MaderaAldeaOscura")
    madero(p, (XT0 + 0.08, F - 0.17, ZT0), (XT0 + 0.08, F - 0.17, RZ0), 0.14, 0.2, "MaderaAldeaOscura")
    madero(p, (RX1 + 0.08, F - 0.17, RZ0 + 0.3), (RX1 + 0.08, F - 0.17, ZT1 + 0.05), 0.14, 0.2, "MaderaAldeaOscura")
    madero(p, (RX1, F - 0.17, ZT1 - 0.08), (XT1, F - 0.17, ZT1 - 0.08), 0.14, 0.2, "MaderaAldeaOscura")
    # Barandas: la del frente deja libre R_HUECO_FRENTE (la escalera) y la del costado, R_HUECO_COSTADO (la subida).
    # Por dentro del costado, donde la casa inclinada se aparta de la terraza, va otra.
    (_ha, hb), (ka, kb) = R_HUECO_FRENTE, R_HUECO_COSTADO
    zf, xc = ZT0 + 0.07, XT1 - 0.07
    baranda(p, [(XT0 + 0.09, RZ0 - 0.09), (XT0 + 0.09, zf)], F, semilla=3)
    baranda(p, [(hb + 0.07, zf), (xc, zf), (xc, ka - 0.07)], F, semilla=1)
    baranda(p, [(xc, kb + 0.07), (xc, 1.25), (xc, ZT1 - 0.07), (RX1 + 0.07, ZT1 - 0.07), (RX1 + 0.07, 1.05), (RX1 + 0.07, 0.25), (RX1 + 0.07, RZ0 + 0.12)], F,
            semilla=2)
    # Tiestos junto a la puerta: uno grande con una mata a la izquierda y otro chico a la derecha.
    for (tx, tz, k, semilla) in ((0.62, RZ0 - 0.3, 1.0, 77), (1.8, RZ0 - 0.22, 0.6, 78)):
        p.lathe([(0.1 * k, 0.0), (0.15 * k, 0.24 * k), (0.17 * k, 0.26 * k), (0.17 * k, 0.3 * k), (0.13 * k, 0.3 * k)], "TejaClara", center=(tx, F, tz), segments=8,
                smooth=False)
        p.hull([(tx + 0.13 * k * math.cos(i * math.pi / 4), F + 0.28 * k, tz + 0.13 * k * math.sin(i * math.pi / 4)) for i in range(8)] + [(tx, F + 0.31 * k, tz)],
               "TierraHuerto")
        rng = random.Random(semilla)
        for i in range(int(9 * k) + 2):
            a = i * 2.39996
            d = (math.cos(a), 0.0, math.sin(a))
            brizna(p, (tx + d[0] * 0.04 * k, F + 0.28 * k, tz + d[2] * 0.04 * k), d, rng.uniform(0.35, 0.6) * k, 0.11 * k,
                   "HiedraAldeaClara" if i % 3 else "HiedraAldea", (tx, F + 0.1, tz), arco=rng.uniform(0.2, 0.5))


def relojero_pilotes(p):
    """12. Pilotes, jabalcones y riostras en aspa. Los de la casa van bajo sus esquinas ya inclinadas."""
    y1 = F - 0.26
    zf = R_TZ0 + 0.08
    frente = [(0.14, zf), (2.12, zf), (2.92, zf)]
    costado = [(2.92, -0.3), (2.92, 0.95), (2.92, 2.02)]
    dentro = [(RX1 + 0.08, 1.0), (RX1 + 0.08, 2.02)]
    casa = [(RX0 + 0.1, RZ0 + 0.1), (RXB, RZ0 + 0.1), (RX1 - 0.1, RZ0 + 0.1), (rx(RX0 + 0.1, RZC), RZC), (rx(RX0 + 0.1, RZ1 - 0.1), RZ1 - 0.1),
            (rx(RXB, RZ1 - 0.1), RZ1 - 0.1), (rx(RX1 - 0.1, RZ1 - 0.1), RZ1 - 0.1)]
    balcon = [(-2.25, -0.17), (-3.8, 1.28), (-2.85, 1.28)]
    for i, (x, z) in enumerate(frente + costado + dentro + casa + balcon):
        pilote(p, x, z, y1, 500 + i, verdin=z < 0.5 or x > 2.5 or x < -2.0)
    pilote(p, -3.48, -0.17, F - 0.04, 530)
    # Collarín de cuerda del poste de la cabeza de piedra.
    p.box(-3.61, -3.35, F - 0.62, F - 0.5, -0.3, -0.04, "CuerdaAldea")
    # Jabalcones hacia los largueros.
    for (x, z) in frente:
        for s in (-1, 1):
            if 0.0 < x + s * 0.55 < 3.0:
                madero(p, (x, F - 0.95, z), (x + s * 0.55, F - 0.3, z), 0.09, 0.11, "MaderaAldea")
        madero(p, (x, F - 0.95, z), (x, F - 0.3, z + 0.55), 0.09, 0.11, "MaderaAldea")
    for (x, z) in costado:
        for s in (-1, 1):
            if -1.7 < z + s * 0.55 < 2.1:
                madero(p, (x, F - 0.95, z), (x, F - 0.3, z + s * 0.55), 0.09, 0.11, "MaderaAldea")
    for (x, z) in ((-3.48, -0.17), (-2.25, -0.17)):
        for s in (-1, 1):
            if -3.9 < x + s * 0.55 < -2.0:
                madero(p, (x, F - 0.95, z), (x + s * 0.55, F - 0.3, z), 0.09, 0.11, "MaderaAldea")
    # Riostras en aspa por el costado derecho (por el frente pasa la escalera).
    for (a, b) in ((frente[2], costado[0]), (costado[0], costado[1])):
        madero(p, (a[0], 0.35, a[1]), (b[0], F - 0.75, b[1]), 0.07, 0.1, "MaderaAldea")
        madero(p, (a[0] + 0.02, F - 0.75, a[1]), (b[0] + 0.02, 0.35, b[1]), 0.07, 0.1, "MaderaAldea")
    # Travesaños a media altura.
    madero(p, (frente[0][0], 0.9, zf), (frente[2][0], 0.9, zf), 0.08, 0.12, "MaderaAldeaOscura")
    madero(p, (2.92, 0.9, zf), (2.92, 0.9, 2.02), 0.08, 0.12, "MaderaAldeaOscura")
    madero(p, (-3.48, 0.9, -0.17), (-2.25, 0.9, -0.17), 0.08, 0.12, "MaderaAldeaOscura")
    # Escalerilla colgada bajo la repisa del engranaje.
    for x in (-0.42, -0.1):
        madero(p, (x, F - 0.2, RZ0 - 0.26), (x, F - 1.25, RZ0 - 0.32), 0.045, 0.045, "MaderaAldeaClara")
    for k in range(4):
        y = F - 0.4 - k * 0.24
        madero(p, (-0.44, y, RZ0 - 0.27 - k * 0.014), (-0.08, y, RZ0 - 0.27 - k * 0.014), 0.04, 0.04, "MaderaAldeaClara")


def relojero_detalles(p):
    # Repisa de piedra al pie del paño del engranaje, hasta donde empieza la terraza.
    cortes = [RX0 - 0.12, -0.62, -0.02]
    for i in range(2):
        dado(p, cortes[i] + 0.006, cortes[i + 1] - 0.006, F - 0.24, F + 0.02, RZ0 - 0.26, RZ0 + 0.1, "PiedraAldeaClara" if i == 0 else "PiedraAldea", b=0.03)
    # 7. Faroles a los lados de la puerta, colgados de la carrera.
    for (x, y, z) in R_FAROLES:
        p.box(x - 0.02, x + 0.02, RY1 - 0.14, RY1 - 0.11, z - 0.02, RZ0 - 0.1, "HierroAldea")
        p.box(x - 0.015, x + 0.015, y, RY1 - 0.11, z - 0.015, z + 0.015, "HierroAldea")
        farol(p, x, y, z, alto=0.44, ancho=0.2)
    # 8. Letrero: brazo de madera con herrajes, tornapunta y tabla con un engranaje de latón.
    xs, ys, zs = RX1 + 0.04, RY1 + 0.05, RZ0 - 0.1
    madero(p, (xs, ys, zs), (xs + 0.86, ys + 0.03, zs), 0.07, 0.08, "MaderaAldeaClara")
    p.box(xs - 0.02, xs + 0.1, ys - 0.1, ys + 0.1, zs - 0.06, zs + 0.06, "LatonAldea")
    p.box(xs + 0.8, xs + 0.9, ys - 0.03, ys + 0.09, zs - 0.05, zs + 0.05, "LatonAldea")
    madero(p, (xs, ys - 0.42, zs), (xs + 0.45, ys - 0.03, zs), 0.04, 0.045, "LatonAldea")
    cx, cy = xs + 0.56, F + 1.0
    for dx in (-0.12, 0.12):
        p.box(cx + dx - 0.015, cx + dx + 0.015, cy + 0.2, ys - 0.02, zs - 0.015, zs + 0.015, "HierroAldea")
    p.hull([(cx + x, cy + y, zs + z) for (x, y) in ((-0.21, 0.21), (0.21, 0.21), (0.21, -0.13), (0.0, -0.26), (-0.21, -0.13)) for z in (-0.025, 0.025)], "MaderaAldeaOscura")
    aro(p, (cx, cy, zs), "z", 0.07, 0.115, -0.045, -0.02, 8, "LatonAldea")
    for k in range(8):
        a = 2.0 * math.pi * (k + 0.5) / 8
        c, s = math.cos(a), math.sin(a)
        p.hull([(cx + r * c - t * s, cy + r * s + t * c, zs + z) for r in (0.105, 0.155) for t in (-0.022, 0.022) for z in (-0.045, -0.02)], "LatonAldea")


def casa_relojero():
    p = piece("Casa_Relojero")
    relojero_muros(p)
    relojero_tejados(p)
    relojero_anejo(p)
    cizalla(p, RS, RZ0)              # hasta aquí, la casa; lo que sigue va derecho, donde manda el plano
    relojero_balcon(p)
    relojero_terraza(p)
    relojero_pilotes(p)
    relojero_detalles(p)
    return p


def relojero_engranaje():
    """Engranaje de la fachada: llanta con dientes cuadrados, ocho radios y cubo. Gira sobre su eje (origen)."""
    p = piece("Casa_Relojero_Engranaje")
    if MONTAJE:
        p.push(*EJE_ENGRANAJE)
    engranaje(p, (0.0, 0.0, 0.0), "z", 0.58, 18, 0.11, llanta=0.13, diente=0.075, radios=8, cubo=0.1, mat="LatonAldea", ancho_radio=0.08,
              fase=math.radians(10.0))
    aro(p, (0.0, 0.0, 0.0), "z", 0.15, 0.19, -0.045, 0.045, 12, "LatonAldea")
    # Fondo oscuro entre los radios (gira con la rueda).
    p.frustum((0.0, 0.0, 0.02), (0.0, 0.0, 1.0), 0.4, 0.4, 0.035, 14, "MaderaAldeaOscura")
    return p


# ================================================================ Compuerta
#
# Rasgos de la pintura (det-compuerta.jpg):
#  1. Edificio macizo de sillares grises, ancho y bajo, con el techo plano a 4,3 m.
#  2. Arco grande rebajado (carpanel) en el frente, con una rosca de dovelas grandes y claras que llega al pretil.
#  3. Interior del arco de mampostería parda (lo encienden los faroles), con un madero de guía en el fondo.
#  4. Portón de tablones desiguales con dos fajas de hierro con clavos, dentro del arco (pieza aparte).
#  5. Eje de madera con collarines y rueda dentada grande a la izquierda, sobre dos postes (pieza aparte).
#  6. Un farol de hierro a cada lado del arco, colgado de su brazo.
#  7. Contrafuerte en cuña a la izquierda del arco, de toda la altura; su cara del canal lleva un arco pequeño.
#  8. Entablado con baranda que entra en el arco por la izquierda, a la altura de la plataforma (1,05).
#  9. Pretil: una hilada de bloques grandes con musgo en el borde del techo; rellano de losas detrás.
# 10. Ristras grandes de hiedra, densas arriba y deshilachadas abajo: la mayor cuelga del pretil por delante de la
#     rosca y del hueco del arco, a la derecha; otra baja por la esquina derecha y otra cubre la cuña de la izquierda.
# 11. Cadenas de esquina y sillares sueltos que sobresalen (los de junto al agua, más gruesos y con musgo); zócalo
#     escalonado de bloques con musgo al pie de la jamba derecha y verdín a ras de agua.
#
# Las medidas son las del plano (§4.2), en coordenadas de la pieza. La pieza va girada +30°: la cámara ve el
# frente y el costado derecho; lo que queda a la izquierda del arco (la cuña) lo ve por su cara del canal.

C_TOP = 4.3                                          # suelo del rellano del techo
CX0, CX1, CZ0, CZ1 = -3.25, 3.25, -2.5, 0.9          # cuerpo: 6,5 × 3,4
C_AX, C_AW, C_AY, C_AR = 1.025, 1.775, 2.85, 1.0     # arco: centro, semiancho, arranque y flecha (jambas en x = −0,75 y 2,8)
C_ZB = -1.2                                          # fondo del arco
C_A, C_B, C_C = (-3.25, -2.5), (-2.0, -3.45), (-1.2, -2.5)     # contrafuerte en cuña, en planta
C_YW = 1.05                                          # entablado que entra en el arco (la altura de la plataforma)
C_P, C_Q = (0.38, -3.38), (0.0, -2.05)               # su borde del canal: de la esquina de la plataforma al poste del engranaje
C_EJE_Y, C_EJE_Z = 2.1, -1.85                        # eje del mecanismo (a lo largo de x)
C_FAROLES = ((-0.98, 2.62, -2.86), (3.03, 2.62, -2.86))        # anillas de los dos faroles
C_PRETIL = 0.42                                      # grueso del pretil
C_PRETIL_IZQ = -0.1                                  # el pretil de la izquierda llega hasta aquí; detrás queda abierto
# Rellano pisable (y = C_TOP): por dentro del pretil. Se llega por el borde de atrás (z = CZ1), que no lo tiene.
C_RELLANO = [(CX0 + C_PRETIL, CZ0 + C_PRETIL), (CX1, CZ0 + C_PRETIL), (CX1, CZ1), (CX0 + C_PRETIL, CZ1)]


def pretil(p, a, b, y, semilla, fondo=0.42, alto=0.36, pieza=0.56, fino=True, musgo=0.3, cae=("S",)):
    """Hilada de bloques grandes a lo largo del eje a → b (x, z), apoyada en `y`: el bordillo de un rellano. La
    cara de fuera queda a la derecha de quien va de a a b. Algunos bloques llevan musgo encima."""
    rng = random.Random(semilla * 43 + 9)
    (ax, az), (bx, bz) = a, b
    largo = math.hypot(bx - ax, bz - az)
    n = max(1, round(largo / pieza))
    giro = math.degrees(math.atan2(-(bz - az), bx - ax))
    cortes = [0.0] + [(i + rng.uniform(-0.2, 0.2)) / n for i in range(1, n)] + [1.0]
    for i in range(n):
        t0, t1 = cortes[i], cortes[i + 1]
        tm = (t0 + t1) / 2.0
        w = (t1 - t0) * largo - 0.015
        h = alto + rng.uniform(-0.05, 0.03)
        f = fondo + rng.uniform(-0.03, 0.03)
        mat = "PiedraAldeaClara" if rng.random() < 0.45 else "PiedraAldea"
        p.push(ax + (bx - ax) * tm, y, az + (bz - az) * tm, yaw=giro + rng.uniform(-1.5, 1.5))
        if fino:
            bloque(p, (0.0, h / 2.0, 0.0), (w, h, f), mat, bisel=0.035, azar=0.008, semilla=semilla * 100 + i)
        else:
            dado(p, -w / 2, w / 2, 0.0, h, -f / 2, f / 2, mat, b=0.03)
        if rng.random() < musgo:
            musgo_losa(p, -w / 2 + 0.04, w / 2 - 0.04, h, -f / 2 + 0.02, f / 2 - 0.05, semilla * 10 + i, cae=cae)
        p.pop()


def entablado(p, contorno, hacia, y, semilla, ancho=0.22, grueso=0.06, mats=("MaderaAldea", "MaderaAldeaClara")):
    """Tablas a lo largo de `hacia` (x, z) que cubren un contorno convexo (puntos x, z), con la cara de arriba en
    `y`. Cada tabla se recorta para quedar dentro del contorno; debajo va un tablero oscuro que tapa las rendijas."""
    n = math.hypot(*hacia)
    ux, uz = hacia[0] / n, hacia[1] / n
    vx, vz = -uz, ux
    ss = [x * ux + z * uz for (x, z) in contorno]
    vs = [x * vx + z * vz for (x, z) in contorno]
    v0, v1 = min(vs), max(vs)
    cuantas = max(1, round((v1 - v0) / ancho))
    w = (v1 - v0) / cuantas

    def corte(c):
        """Tramo (s0, s1) de la recta v = c que queda dentro del contorno."""
        dentro = []
        for i in range(len(contorno)):
            j = (i + 1) % len(contorno)
            if (vs[i] - c) * (vs[j] - c) < 0.0:
                dentro.append(ss[i] + (ss[j] - ss[i]) * (c - vs[i]) / (vs[j] - vs[i]))
        return (min(dentro), max(dentro)) if len(dentro) >= 2 else None

    for i in range(cuantas):
        a, b = corte(v0 + i * w + 0.012), corte(v0 + (i + 1) * w - 0.012)
        if not a or not b:
            continue
        s0, s1 = max(a[0], b[0]) + 0.01, min(a[1], b[1]) - 0.01
        if s1 - s0 < 0.2:
            continue
        c = v0 + (i + 0.5) * w
        tabla(p, (s0 * ux + c * vx, s0 * uz + c * vz), (s1 * ux + c * vx, s1 * uz + c * vz), w - 0.012, grueso, mats[i % 2], y=y - grueso,
              semilla=semilla + i)
    p.hull([(x, yy, z) for (x, z) in contorno for yy in (y - grueso - 0.035, y - grueso + 0.005)], "MaderaAldeaOscura")


def compuerta():
    p = piece("Compuerta")
    Y1 = C_TOP - 0.03                # cara de arriba del cuerpo; encima va la losa del rellano
    ancho = CX1 - CX0
    acx = C_AX - CX0                 # centro del arco en el marco del frente
    fz = C_ZB - CZ0                  # fondo del arco en ese marco
    xj0 = C_AX - C_AW                # jamba izquierda
    xc = C_C[0] - CX0                # la cuña tapa el frente hasta aquí
    g = C_PRETIL
    CALIDA = ("PiedraCalida", "PiedraCalida")

    def intrados(x):
        """Altura del arco sobre la abscisa x del marco del frente."""
        return C_AY + C_AR * math.sqrt(max(0.0, 1.0 - ((x - acx) / C_AW) ** 2))

    # 1. Cuerpo: macizo detrás del arco; el frente, en dos capas con el hueco de verdad (la de dentro, parda).
    p.box(CX0, CX1, -1.5, Y1, C_ZB, CZ1, "PiedraAldea")
    with pared(p, (CX0, CZ0), (CX1, CZ0)):
        p.box(0.0, xc - 0.3, -1.5, Y1, 0.0, fz, "PiedraAldea")
        muro_arco(p, xc - 0.3, ancho, -1.5, Y1, 0.0, 0.22, acx, 2 * C_AW, C_AY, C_AR, "PiedraAldea", n=10)      # la tapa la rosca
        p.box(xc - 0.3, acx - C_AW - 0.25, -1.5, Y1, 0.22, fz, "PiedraAldea")
        p.box(acx + C_AW + 0.25, ancho, -1.5, Y1, 0.22, fz, "PiedraAldea")
        muro_arco(p, acx - C_AW - 0.25, acx + C_AW + 0.25, -1.5, Y1, 0.22, fz, acx, 2 * C_AW, C_AY, C_AR, "PiedraCalida", n=14)
        # 3. Fondo del arco, hueco oscuro por donde pasa el agua, madero de guía y viga.
        p.box(acx - C_AW, acx + C_AW, -1.5, C_AY + C_AR, fz - 0.03, fz + 0.02, "PiedraCalida")
        p.box(-0.08 - CX0, 1.98 - CX0, -1.5, 1.75, fz - 0.07, fz, "PiedraAldeaOscura")
        xg = 0.95 - CX0
        p.box(xg - 0.11, xg + 0.11, 1.2, intrados(xg) - 0.02, fz - 0.24, fz - 0.03, "MaderaAldeaOscura")
        p.box(xg + 0.11, acx + C_AW, 3.0, 3.18, fz - 0.17, fz - 0.03, "MaderaAldeaOscura")
        p.push(acx - C_AW, 0.0, fz - 0.03)
        sillares(p, 2 * C_AW, C_YW, C_AY + C_AR, 81, 34, margen=0.08, hilada=0.34, sale=(0.02, 0.04), ancho=(0.35, 0.6), mats=CALIDA,
                 huecos=[(0.6, 2.8, -2.0, 1.85), (xg - (acx - C_AW) - 0.17, xg - (acx - C_AW) + 0.17, 0.0, 9.0), (xg - (acx - C_AW), 9.0, 2.9, 3.25)],
                 prohibido=lambda x, y: y > intrados(x + acx - C_AW) - 0.1)
        p.pop()
        # 2. Rosca de dovelas grandes con clave.
        dovelas(p, acx, C_AY, C_AW, C_AR, 0.45, 15, -0.08, 0.3, semilla=91, clave=0.03, var=0.03, bisel=0.035, junta=0.016)
        # Jamba izquierda (el machón que alumbra el farol): sillares alternos desde el entablado hasta el arranque.
        alto = (C_AY - C_YW) / 5
        for j in range(5):
            w = 0.45 if j % 2 == 0 else 0.31
            sillar(p, acx - C_AW - w, acx - C_AW, C_YW + j * alto + 0.01, C_YW + (j + 1) * alto - 0.01, 0.07, "PiedraAldeaClara" if j % 3 else "PiedraAldea", b=0.03)
        # 11. Sillares sueltos en las enjutas.
        sillares(p, ancho, C_YW, Y1, 92, 16, margen=0.05, hilada=0.36, sale=(0.03, 0.06), ancho=(0.3, 0.5),
                 huecos=[(0.0, xc + 0.05, -2.0, 9.0), (ancho - 0.5, ancho, -2.0, 9.0)],
                 prohibido=lambda x, y: ((x - acx) / (C_AW + 0.58)) ** 2 + ((y - C_AY) / (C_AR + 0.58)) ** 2 < 1.0)
    # Cara del canal de la jamba izquierda: es la pared que más alumbra el farol.
    with pared(p, (xj0, CZ0 + 0.3), (xj0, C_ZB)) as largo:
        sillares(p, largo, C_YW, C_AY + 0.3, 82, 11, margen=0.04, hilada=0.36, sale=(0.02, 0.04), ancho=(0.3, 0.5), mats=CALIDA)
    # Esquina y costado derechos.
    cadena(p, CX1, CZ0, 1, -1, -0.3, C_AY, 99, hilada=0.35, largo=0.46, corto=0.32, sale=0.06, tipo="dado")
    cadena(p, CX1, CZ0, 1, -1, 3.72, Y1, 100, hilada=0.27, largo=0.46, corto=0.32, sale=0.06, tipo="dado")
    with pared(p, (CX1, CZ0), (CX1, CZ1)) as largo:
        sillares(p, largo, 0.2, Y1, 96, 22, margen=0.5, hilada=0.36, ancho=(0.4, 0.7))

    # 7. Contrafuerte en cuña: núcleo y, en la cara del canal (B → C), un paño de 0,3 con su arco de verdad.
    A, B, C = (Vector((q[0], 0.0, q[1])) for q in (C_A, C_B, C_C))
    d = (C - B).normalized()
    dentro = Vector((-d.z, 0.0, d.x))
    alto_a = (A - B).dot(dentro)                          # distancia de A a la cara B–C
    k = (alto_a - 0.3) / alto_a
    B2, C2 = A + (B - A) * k, A + (C - A) * k
    p.hull([(q.x, y, q.z) for q in (A, B2, C2) for y in (-1.5, Y1)], "PiedraAldea")
    nx, nr, ny = 0.51, 0.31, 2.2                          # arco pequeño: centro, radio y arranque
    with pared(p, C_B, C_C) as largo:
        xc2 = (C2 - B).dot(d)
        muro_arco(p, 0.0, xc2, -1.5, Y1, 0.0, 0.3, nx, 2 * nr, ny, nr, "PiedraAldea", base=C_YW - 0.1)
        p.hull([(x, y, z) for (x, z) in ((xc2, 0.0), (largo, 0.0), (xc2, 0.3)) for y in (-1.5, Y1)], "PiedraAldea")
        p.box(nx - nr, nx + nr, C_YW - 0.1, ny + nr, 0.24, 0.3, "PiedraAldeaOscura")
        dovelas(p, nx, ny, nr, nr, 0.19, 7, -0.05, 0.1, semilla=93, clave=0.03)
        alto = (ny - C_YW) / 3
        for j in range(3):
            w = 0.26 if j % 2 == 0 else 0.18
            sillar(p, nx + nr, nx + nr + w, C_YW + j * alto + 0.008, C_YW + (j + 1) * alto - 0.008, 0.05, "PiedraAldeaClara" if j != 1 else "PiedraAldea")
        # La jamba izquierda es la esquina B: sus sillares doblan a la otra cara.
        cadena(p, 0.0, 0.0, -1, -1, C_YW, ny, 97, hilada=alto, largo=nx - nr - 0.03, corto=nx - nr - 0.03, otra=(0.5, 0.32), sale=0.05, tipo="dado")
        cadena(p, 0.0, 0.0, -1, -1, ny + nr + 0.24, Y1, 98, hilada=0.38, largo=0.52, corto=0.34, sale=0.05, tipo="dado")
        sillares(p, largo, C_YW, Y1, 94, 7, margen=0.06, hilada=0.38, huecos=[(0.0, 0.6, 2.7, 9.0), (0.0, nx + nr + 0.3, 0.0, ny + nr + 0.24)], ancho=(0.26, 0.4))
    with pared(p, C_A, C_B) as largo:
        sillares(p, largo, 0.4, Y1, 95, 10, margen=0.1, hilada=0.38, huecos=[(largo - 0.6, largo, 0.0, 9.0)], ancho=(0.35, 0.55))

    # 9. Rellano de losas y pretil: por el frente, siguiendo la cuña, y por la izquierda hasta C_PRETIL_IZQ.
    p.box(CX0, CX1, Y1, C_TOP, CZ0 + 0.02, CZ1, "Adoquin")
    p.hull([(x, y, z) for (x, z) in ((C_A[0] + 0.03, C_A[1]), (C_B[0] + 0.02, C_B[1] + 0.05), (C_C[0] - 0.06, C_C[1])) for y in (Y1, C_TOP)], "Adoquin")
    pretil(p, (C_C[0] + 0.12, CZ0 + g / 2), (CX1 + 0.02, CZ0 + g / 2), Y1, 101, musgo=0.4)
    with pared(p, C_A, C_B) as largo:
        pretil(p, (0.0, g / 2), (largo + 0.02, g / 2), Y1, 102, musgo=0.5)
    with pared(p, C_B, C_C) as largo:
        pretil(p, (g + 0.01, g / 2), (largo + 0.05, g / 2), Y1, 103, pieza=0.45, musgo=0.3)
    pretil(p, (CX0 + g / 2, C_PRETIL_IZQ), (CX0 + g / 2, CZ0 + 0.1), Y1, 104, fino=False, musgo=0.3)
    for (x0, x1, s) in ((0.2, 0.95, 41), (1.9, 2.5, 42), (-2.3, -1.7, 43)):
        musgo_losa(p, x0, x1, C_TOP, CZ0 + g - 0.03, CZ0 + g + 0.3, s, alto=0.04)

    # 8. Entablado que entra en el arco por la izquierda: desde el borde de la plataforma de piedra (la línea
    #    C → P) hasta el poste del engranaje, y una franja por dentro, entre la jamba y el poste.
    K = (xj0, C_Q[1])
    hacia = (C_Q[0] - C_P[0], C_Q[1] - C_P[1])
    entablado(p, [C_C, C_P, C_Q, K], hacia, C_YW, 300)
    entablado(p, [K, (-0.34, C_Q[1]), (-0.34, C_ZB), (xj0, C_ZB)], (0.0, 1.0), C_YW, 310, ancho=0.2)
    n = math.hypot(*hacia)
    ux, uz = hacia[0] / n, hacia[1] / n
    ix, iz = -uz, ux                                      # hacia dentro del entablado
    borde = [(C_P[0] + ux * t * n + ix * 0.08, C_P[1] + uz * t * n + iz * 0.08) for t in (0.04, 0.5, 0.93)]
    madero(p, (borde[0][0], C_YW - 0.16, borde[0][1]), (borde[2][0], C_YW - 0.16, borde[2][1]), 0.12, 0.18, "MaderaAldeaOscura")
    pilote(p, borde[1][0], borde[1][1], C_YW - 0.22, 601, lado=0.18)
    baranda(p, borde, C_YW, alto=0.58, semilla=4)

    # 6. Faroles: pletina en el muro, brazo con tornapunta y farol.
    for (x, y, z) in C_FAROLES:
        p.box(x - 0.05, x + 0.05, y - 0.3, y + 0.14, CZ0 - 0.1, CZ0, "HierroAldea")
        p.box(x - 0.025, x + 0.025, y + 0.04, y + 0.09, z - 0.03, CZ0, "HierroAldea")
        madero(p, (x, y - 0.24, CZ0 - 0.08), (x, y + 0.05, z + 0.1), 0.035, 0.035, "HierroAldea")
        farol(p, x, y + 0.04, z, alto=0.6, ancho=0.3)

    # 11. Zócalo escalonado al pie de la jamba derecha: tres hiladas de bloques que bajan al agua, con musgo encima que
    #     cuelga por las juntas (en la pintura es lo más verde de la compuerta).
    for (x0, x1, y0, y1, z0, z1, giro, s) in ((2.52, 2.98, -0.45, 0.40, -3.32, -2.5, 3.0, 7), (2.98, 3.48, -0.45, 0.36, -3.22, -2.5, -4.0, 8),
                                              (3.22, 3.62, -0.45, 0.30, -2.62, -2.08, 5.0, 9), (2.66, 3.12, 0.40, 0.84, -3.04, -2.5, -3.0, 10),
                                              (3.12, 3.44, 0.36, 0.78, -2.92, -2.5, 4.0, 11), (2.86, 3.32, 0.84, 1.16, -2.84, -2.5, 6.0, 12)):
        bloque(p, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0 - 0.02, y1 - y0 - 0.02, z1 - z0), "PiedraAldeaClara" if s % 3 == 0 else "PiedraAldea",
               bisel=0.045, azar=0.02, semilla=s, giro=giro)
    for (x0, x1, y, z0, z1, s, cae) in ((2.56, 2.95, 0.39, -3.29, -3.03, 51, ("S", "O")), (3.01, 3.44, 0.35, -3.19, -2.93, 52, ("S", "E")),
                                        (3.26, 3.58, 0.29, -2.58, -2.12, 53, ("E",)), (2.7, 3.08, 0.83, -3.0, -2.86, 54, ("S",)),
                                        (2.9, 3.24, 1.15, -2.8, -2.56, 55, ("S", "O"))):
        musgo_losa(p, x0, x1, y, z0, z1, s, alto=0.06, cae=cae)
    # Sillares sueltos que sobresalen junto al agua en el costado derecho, alguno con musgo, y faja de verdín a ras
    # de agua por las caras que se ven.
    with pared(p, (CX1, CZ0), (CX1, CZ1)) as largo:
        for (x, y0, y1, w, sale, s, verde) in ((0.78, 0.12, 0.44, 0.52, 0.12, 21, True), (1.62, 0.5, 0.8, 0.44, 0.1, 22, False),
                                               (2.48, 0.08, 0.4, 0.58, 0.13, 23, True), (1.2, 0.92, 1.2, 0.38, 0.09, 24, False)):
            bloque(p, (x, (y0 + y1) / 2, (0.1 - sale) / 2), (w, y1 - y0, 0.1 + sale), "PiedraAldeaClara" if s % 2 else "PiedraAldea", bisel=0.035,
                   azar=0.012, semilla=s, giro=2.0 if s % 2 else -2.5)
            if verde:
                musgo_losa(p, x - w / 2 + 0.03, x + w / 2 - 0.03, y1, -sale + 0.01, 0.0, s, alto=0.05, cae=("S",))
        verdin(p, largo, 61)
    for (a, b, s) in ((C_A, C_B, 62), (C_B, C_C, 63)):
        with pared(p, a, b) as largo:
            verdin(p, largo, s)

    # 10. Hiedra en cortinas (receta de la pintura): la grande cuelga por delante de la rosca del arco y de su hueco;
    #     otra baja por la esquina derecha, en el costado; otra cubre la cara de la cuña que mira a la izquierda y la
    #     última asoma junto al arco pequeño.
    cortina(p, (2.15, C_TOP + 0.34, CZ0 - 0.03), (0, 0, -1), 11, largo=2.25, ancho=0.98, manto=0.5, hojas=230, hebras=4, vuelo=0.13, canto=0.2,
            partes=(0.78, 1.0, 0.86, 0.66))
    cortina(p, (CX1 + 0.03, C_TOP + 0.02, -1.95), (1, 0, 0), 16, largo=2.0, ancho=1.05, manto=0.45, hojas=150, hebras=3, vuelo=0.08, canto=0.1,
            partes=(0.7, 0.85, 1.0))
    with pared(p, C_A, C_B) as largo:
        cortina(p, (largo * 0.52, C_TOP + 0.33, -0.03), (0, 0, -1), 13, largo=2.2, ancho=1.35, manto=0.45, hojas=120, hebras=3, vuelo=0.05, canto=0.12,
                partes=(1.0, 0.62, 0.8))
    with pared(p, C_B, C_C) as largo:
        cortina(p, (largo - 0.3, C_TOP + 0.3, -0.03), (0, 0, -1), 14, largo=1.35, ancho=0.45, manto=0.4, hojas=34, hebras=2, vuelo=0.04, partes=(1.0, 0.7))
    return p


C_PORTON = (0.0, 1.9, -1.64)       # el portón va de x = 0 a 1,9, con la cara de delante en z = −1,64


def compuerta_porton():
    """Portón de tablones desiguales con dos fajas de hierro con clavos, pletina central y dos tirantes al eje."""
    p = piece("Compuerta_Porton")
    rng = random.Random(8101)
    x0, x1, zf = C_PORTON
    n = 8
    with pared(p, (x0, zf), (x1, zf)) as largo:
        for i in range(n):
            xa, xb = largo * i / n, largo * (i + 1) / n
            cima = 1.52 + rng.uniform(-0.1, 0.13)
            sillar(p, xa + 0.008, xb - 0.008, -0.7, cima, rng.uniform(0.0, 0.025), "MaderaAldea" if rng.random() < 0.6 else "MaderaAldeaOscura", b=0.018, fondo=0.12)
        for y in (0.48, 1.2):
            p.box(-0.05, largo + 0.05, y - 0.085, y + 0.085, -0.06, 0.0, "HierroAldea")
            for k in range(7):
                x = largo * (k + 0.5) / 7
                p.hull([(x + sx * 0.035, y + sy * 0.035, -0.06) for sx in (-1, 1) for sy in (-1, 1)] + [(x, y, -0.095)], "LatonAldea")
        p.box(largo / 2 - 0.035, largo / 2 + 0.035, -0.3, 1.12, -0.045, 0.0, "HierroAldea")
        for x in (0.46, 1.5):
            p.box(x - 0.07, x + 0.07, 1.1, 1.78, -0.075, -0.03, "HierroAldea")
            madero(p, (x, 1.75, -0.05), (x, C_EJE_Y - 0.1, C_EJE_Z - zf), 0.05, 0.04, "HierroAldea")
    return p


def compuerta_mecanismo():
    """Eje de madera con collarines y dos ruedas dentadas, sobre dos postes con su cojinete."""
    p = piece("Compuerta_Mecanismo")
    y, z = C_EJE_Y, C_EJE_Z
    xa, xb = C_AX - C_AW - 0.06, C_AX + C_AW + 0.06
    p.frustum((xa, y, z), (1.0, 0.0, 0.0), 0.16, 0.16, xb - xa, 12, "MaderaAldea")
    # Collarines de madera con su fleje (los de los extremos son los cojinetes, sobre los postes).
    for (x, r, w) in ((-0.16, 0.27, 0.3), (0.2, 0.23, 0.16), (0.47, 0.27, 0.22), (1.52, 0.27, 0.22), (2.09, 0.27, 0.3)):
        p.frustum((x - w / 2, y, z), (1.0, 0.0, 0.0), r, r, w, 12, "MaderaAldeaClara")
        aro(p, (x, y, z), "x", r - 0.01, r + 0.02, -0.04, 0.04, 12, "HierroAldea")
    # Rueda grande a la izquierda, entre la jamba y el poste, y rueda pequeña a la derecha.
    engranaje(p, (-0.52, y, z), "x", 0.72, 14, 0.18, llanta=0.14, diente=0.13, radios=6, cubo=0.2, mat="MaderaAldeaOscura", mat_dientes="MaderaAldeaClara",
              mat_radios="MaderaAldea", mat_cubo="MaderaAldea", ancho_radio=0.09)
    engranaje(p, (2.52, y, z), "x", 0.36, 10, 0.14, llanta=0.09, diente=0.075, radios=4, cubo=0.19, mat="MaderaAldeaOscura", mat_dientes="MaderaAldeaClara",
              mat_radios="MaderaAldea", mat_cubo="MaderaAldea", ancho_radio=0.08)
    # Postes con cojinete y jabalcón hacia el fondo.
    for (x0, x1) in ((-0.32, 0.0), (1.92, 2.26)):
        xm = (x0 + x1) / 2.0
        hx = (x1 - x0) / 2.0
        p.hull([(xm + sx * (hx if yy > -1.0 else hx + 0.02), yy, z + sz * (0.17 if yy > -1.0 else 0.19)) for yy in (-1.5, y - 0.2) for sx in (-1, 1) for sz in (-1, 1)],
               "MaderaAldea")
        bloque(p, (xm, y - 0.1, z), (2 * hx + 0.12, 0.24, 0.46), "MaderaAldeaOscura", bisel=0.03)
        p.box(xm - hx - 0.04, xm + hx + 0.04, y - 0.02, y + 0.2, z - 0.21, z - 0.15, "MaderaAldeaOscura")
        p.box(xm - hx - 0.04, xm + hx + 0.04, y - 0.02, y + 0.2, z + 0.15, z + 0.21, "MaderaAldeaOscura")
        p.box(xm - hx - 0.02, xm + hx + 0.02, 1.36, 1.48, z - 0.2, z + 0.2, "HierroAldea")
        madero(p, (xm, 1.0, z + 0.1), (xm, y - 0.3, z + 0.6), 0.1, 0.12, "MaderaAldeaOscura")
        p.box(xm - hx - 0.03, xm + hx + 0.03, -0.2, 0.2, z - 0.2, z + 0.2, "MusgoAldea")
    return p


torre_reloj()
torre_esfera()
torre_campana()
casa_relojero()
relojero_engranaje()
compuerta()
compuerta_porton()
compuerta_mecanismo()
termina_aldea(collection_name="SumergidaHitos")


# ================================================================ Vista con la cámara de la pintura
#
# Lugar de cada edificio según el plano (§2): píxel de la pintura, altura a la que se da ese píxel, giro (grados de
# Unity) y recorte del catálogo (ancho, alto, x, y). El origen de la pieza queda siempre a ras de agua, en la
# vertical de ese punto. `vista_pintura` renderiza el edificio ahí con la cámara de la pintura (§1 del plano): la
# imagen se compara con el recorte casi a píxel. Viene de sumergida_casas.py.
# No se llama SITIO a propósito: el constructor de Unity lee los SITIO de los kits y les da prioridad, y estos
# números son los del plano, que es quien manda en la terraza del relojero y en el rellano de la compuerta.
LUGAR = {
    "Torre_Reloj": (748.0, 303.0, 0.0, -8.0, (150, 320, 675, 0)),
    "Casa_Relojero": (1090.0, 290.0, 2.0, -8.0, (380, 260, 890, 90)),
    "Compuerta": (1395.0, 600.0, 0.0, 30.0, (330, 330, 1206, 400)),
}
# Lo que este kit corrige al plano, con el formato de sumergida_casas.py (píxel del origen, altura del origen, giro y
# recorte), copiado en el constructor de Unity y en el §2 del plano. Solo la torre, que no toca nada pisable:
# la pintura enseña más costado izquierdo del que da el giro de −8° (su frente mide 94 px y su costado 36).
SITIO = {
    "Torre_Reloj": (749, 303, 0.0, -20.0, (150, 320, 675, 0)),
}
LUGAR.update(SITIO)
CONJUNTO = {
    "Torre_Reloj": ("Torre_Reloj", "Torre_Reloj_Esfera", "Torre_Campana"),
    "Casa_Relojero": ("Casa_Relojero", "Casa_Relojero_Engranaje"),
    "Compuerta": ("Compuerta", "Compuerta_Porton", "Compuerta_Mecanismo"),
}


def suelo_de_pixel(px, py, h=0.0):
    """Punto del mundo (x, y, z) que la pintura dibuja en el píxel (px, py) a la altura h (§1 del plano)."""
    d = 5000.0 * (38.1 - h) / (py + 1500.0)
    return ((px - 768.0) * d / 5000.0, h, d - 92.48)


def vista_pintura(edificio, salida, solo=None, recorte=None, escala=4, coleccion="SumergidaHitos", fondo=(0.05, 0.30, 0.30)):
    """Renderiza un edificio con sus piezas sueltas (o solo las piezas `solo`) en su LUGAR, con la cámara de la
    pintura, y guarda en `salida` el recorte (ancho, alto, x, y) de esa imagen ampliado `escala` veces. Va después
    de `termina_aldea` (el .blend y el FBX ya están guardados)."""
    px, py, h, giro, corte = LUGAR[edificio]
    w, alto, x, y = recorte or corte
    ox, _, oz = suelo_de_pixel(px, py, h)
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    nombres = solo or CONJUNTO[edificio]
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
            # El engranaje del relojero tiene el origen en su eje: se lleva a su sitio de la fachada.
            dx, dy, dz = EJE_ENGRANAJE if (o.name == "Casa_Relojero_Engranaje" and not MONTAJE) else (0.0, 0.0, 0.0)
            o.location = U(ox + dx * c + dz * s, dy, oz - dx * s + dz * c)
            o.rotation_euler = (0.0, 0.0, -math.radians(giro))
    malla = bpy.data.meshes.new("_agua")
    malla.from_pydata([(-70.0, -70.0, 0.0), (70.0, -70.0, 0.0), (70.0, 70.0, 0.0), (-70.0, 70.0, 0.0)], [], [(0, 1, 2, 3)])
    material = bpy.data.materials.get("_agua") or bpy.data.materials.new("_agua")
    material.diffuse_color = (0.05, 0.42, 0.42, 0.72)
    malla.materials.append(material)
    scene.collection.objects.link(bpy.data.objects.new("_agua", malla))
    mundo = bpy.data.worlds.get("Fondo") or bpy.data.worlds.new("Fondo")
    mundo.color = fondo
    scene.world = mundo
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
    scene.render.resolution_x, scene.render.resolution_y = 1536 * escala, 1024 * escala
    scene.render.resolution_percentage = 100
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = x / 1536.0, (x + w) / 1536.0
    scene.render.border_min_y, scene.render.border_max_y = 1.0 - (y + alto) / 1024.0, 1.0 - y / 1024.0
    scene.render.filepath = salida
    bpy.ops.render.render(write_still=True)
    scene.render.use_border = False
    bpy.data.objects.remove(camara, do_unlink=True)


def vista_juego(edificio, salida, coleccion="SumergidaHitos", fondo=(0.05, 0.30, 0.30)):
    """Renderiza un edificio con sus piezas sueltas como lo verá la cámara del juego (§1 del plano): ortográfica,
    mirando al norte con 35° de elevación, y el edificio con el giro de su LUGAR. Es la vista con la que se
    comprueba que la casa inclinada del relojero se lee bien también desde más arriba que la pintura."""
    _px, _py, _h, giro, _corte = LUGAR[edificio]
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    nombres = CONJUNTO[edificio]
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
    visibles = []
    for o in bpy.data.collections[coleccion].objects:
        o.hide_render = o.name not in nombres
        if o.name in nombres:
            dx, dy, dz = EJE_ENGRANAJE if (o.name == "Casa_Relojero_Engranaje" and not MONTAJE) else (0.0, 0.0, 0.0)
            o.location = U(dx * c + dz * s, dy, -dx * s + dz * c)
            o.rotation_euler = (0.0, 0.0, -math.radians(giro))
            visibles.append(o)
    malla = bpy.data.meshes.new("_agua")
    malla.from_pydata([(-30.0, -30.0, 0.0), (30.0, -30.0, 0.0), (30.0, 30.0, 0.0), (-30.0, 30.0, 0.0)], [], [(0, 1, 2, 3)])
    material = bpy.data.materials.get("_agua") or bpy.data.materials.new("_agua")
    material.diffuse_color = (0.05, 0.42, 0.42, 0.72)
    malla.materials.append(material)
    scene.collection.objects.link(bpy.data.objects.new("_agua", malla))
    mundo = bpy.data.worlds.get("Fondo") or bpy.data.worlds.new("Fondo")
    mundo.color = fondo
    scene.world = mundo
    datos = bpy.data.cameras.new("Juego")
    datos.type = "ORTHO"
    camara = bpy.data.objects.new("Juego", datos)
    scene.collection.objects.link(camara)
    camara.rotation_euler = (math.radians(90.0 - 35.0), 0.0, math.radians(180.0))
    scene.camera = camara
    bpy.context.view_layer.update()
    giro_camara = camara.matrix_world.to_3x3()
    derecha, arriba, atras = giro_camara @ Vector((1, 0, 0)), giro_camara @ Vector((0, 1, 0)), giro_camara @ Vector((0, 0, 1))
    esquinas = [o.matrix_world @ Vector(q) for o in visibles for q in o.bound_box]
    esquinas = [Vector((q.x, q.y, max(q.z, -0.25))) for q in esquinas]
    centro = sum(esquinas, Vector()) / max(len(esquinas), 1)
    us = [(q - centro).dot(derecha) for q in esquinas]
    vs = [(q - centro).dot(arriba) for q in esquinas]
    camara.location = centro + derecha * ((min(us) + max(us)) / 2) + arriba * ((min(vs) + max(vs)) / 2) + atras * 150
    scene.render.resolution_x, scene.render.resolution_y = 1500, 1300
    scene.render.resolution_percentage = 100
    scene.render.use_border = False
    datos.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * 1500 / 1300, 0.5) * 1.08
    datos.clip_end = 500
    scene.render.filepath = salida
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camara, do_unlink=True)


# HITOS_PINTURA=Torre_Reloj[,Casa_Relojero,Compuerta] saca además <carpeta>/<edificio>_pintura.png.
# HITOS_PINTURA_SOLO=<pieza>:<edificio>:<ancho>x<alto>+<x>+<y> saca una pieza suelta en su sitio, con ese recorte.
_carpeta = os.environ.get("HITOS_PINTURA_DIR", "Art/AldeaSumergida/vistas")
for _n in [n for n in os.environ.get("HITOS_PINTURA", "").split(",") if n]:
    vista_pintura(_n, os.path.join(_carpeta, _n.lower() + "_pintura.png"))
# HITOS_JUEGO=<edificio>[,...] saca <carpeta>/<edificio>_juego.png, con la cámara del juego.
for _n in [n for n in os.environ.get("HITOS_JUEGO", "").split(",") if n]:
    vista_juego(_n, os.path.join(_carpeta, _n.lower() + "_juego.png"))
for _dato in [n for n in os.environ.get("HITOS_PINTURA_SOLO", "").split(",") if n]:
    _pieza, _edificio, _geo = _dato.split(":")
    _wh, _x, _y = _geo.split("+")
    _w, _h = _wh.split("x")
    vista_pintura(_edificio, os.path.join(_carpeta, _pieza.lower() + "_pintura.png"), solo=(_pieza,), recorte=(int(_w), int(_h), int(_x), int(_y)),
                  escala=max(4, min(10, 1200 // max(int(_w), int(_h)))))
