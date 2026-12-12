"""Cobertizo del este de Valdara: el cobertizo de herramientas con farol que se deshace ante el jugador.

Blender en segundo plano, desde la raíz del repo:

    ~/blender/blender --background --factory-startup --python Art/Valdara/cobertizo-este/cobertizo_este.py -- /tmp/cobertizo [final]

Sin `final` deja el .blend, el FBX y las vistas en la carpeta de salida (para revisar). Con `final` guarda
además la versión nueva del .blend (cobertizo_este_vN.blend, nunca sobrescribe), CobertizoEste.fbx en esta
carpeta, su copia en ElBosque/Assets/_Project/Art/Models/ y las vistas en vistas/.

Guion: «un cobertizo pequeño con un farol en el sector este. Las raíces blancas asoman bajo la hierba, el
cobertizo vibra y se deshace en tiras de madera y luz pálida. Queda una franja lisa de hierba.» Por eso no es
una malla: son piezas sueltas con su pivote (placement[nombre]) que el constructor de Unity recorre por
prefijo (Tira_, Tejado_, Raiz_, Farol_...).

Coordenadas de Unity: x este, y arriba, z norte, metros; frente (puerta) hacia −z; origen en el centro de la
huella en el suelo. Escala real con el gato (0,94 m de largo, 0,45 m de alto) y con Pip (1,2 m).
"""
import math
import os
import random
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'scripts'))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector, noise  # noqa: E402
from kit_base import MATERIALS, U, piece, pieces, _apply_soft_normals  # noqa: E402
from kit_formas import bloque, curva, de_blender, lamina, tubo  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
out = Path(args[0]).resolve()
out.mkdir(parents=True, exist_ok=True)
FINAL = 'final' in args[1:]
UNITY_FBX = HERE.parents[2] / 'ElBosque/Assets/_Project/Art/Models/CobertizoEste.fbx'
placement = {}

# Colores de vista previa en sRGB, cercanos a los de KitMaterials de Unity (allí manda la textura pintada).
# Todas las claves existen ya en SandboxBuilder.Kit.cs: no hay claves nuevas.
palette = dict(MaderaPip='9e734d', MaderaCalida='8c5c38', Viga='4d3321', TejadoPip='56637a',
               Hierro='4d4d54', LuzMiel='ffc766', Musgo='617a38', Piedra='8c8c94', Roca='85827a',
               TierraOscura='403326', RaizBlanca='ebebe0', CortezaArbol='6b472b')


def rgb(s):
    def lin(a):
        a = int(a, 16) / 255
        return ((a + .055) / 1.055) ** 2.4 if a > .04045 else a / 12.92
    return tuple(lin(s[i:i + 2]) for i in (0, 2, 4))


MATERIALS.update({k: rgb(v) for k, v in palette.items()})


def obj(name, pos=(0., 0., 0.), local=False):
    """Pieza con su pivote. Sin `local` la geometría se escribe en coordenadas del cobertizo y se desplaza
    al pivote; con `local`, ya relativa al pivote."""
    placement[name] = tuple(pos)
    p = piece(name)
    if not local:
        p.push(-pos[0], -pos[1], -pos[2])
    return p


# ---------------------------------------------------------------- medidas (m)
WX, WZ, PS = 0.94, 0.65, 0.10          # media huella exterior de los postes y su lado
Y_PIEDRA, Y_DURMIENTE, Y_DINTEL0, Y_DINTEL1 = 0.17, 0.27, 1.50, 1.60
PUERTA_X, JAMBA, PUERTA_Y0, PUERTA_ALTO = 0.375, 0.055, 0.20, 1.30
H_TABLERO, H_FASCIA, H_ALERO, H_CABIO = 0.76, 0.785, 0.80, 0.82   # alcance horizontal desde la cumbrera
X_TABLERO, X_VERGE = 1.03, 1.06
W_FRENTE = (0.595, 0.625)               # tablas de frente y fondo: |z| de la cara interior y exterior
W_LADO = (0.885, 0.915)                 # tablas de los hastiales: |x|


def yb(h):
    """Cara de arriba de los cabios (y del tablero sin panza) a `h` m de la cumbrera en horizontal."""
    return 2.04 - 0.70 * h


def panza(x, h):
    u = min(max((x + 1.06) / 2.12, 0.), 1.)
    s = min(max(h / 0.79, 0.), 1.)
    return math.sin(math.pi * u) * (0.02 * math.sin(math.pi * s) + 0.008 * (1 - s))


def dt(x, h):
    """Cara de arriba del tablero del tejado, con su panza."""
    return yb(h) + 0.03 - panza(x, h)


def techo(x, h):
    """Altura aproximada de la cara de arriba de las tablillas (para apoyar raíces y musgo)."""
    return dt(x, h) + 0.05


# Marcos de pared: (u a lo largo, mirando la pared desde fuera hacia la derecha; y; w hacia fuera).
FRENTE = lambda u, y, w: (u, y, -w)      # noqa: E731
FONDO = lambda u, y, w: (-u, y, w)       # noqa: E731
OESTE = lambda u, y, w: (-w, y, -u)      # noqa: E731
ESTE = lambda u, y, w: (w, y, u)         # noqa: E731


# ---------------------------------------------------------------- ayudas
def clavo(p, M, u, y, w, s=0.016):
    """Cabeza de clavo de forja: pirámide cuadrada de 3,2 cm."""
    p.hull([M(u - s, y - s, w - .003), M(u + s, y - s, w - .003), M(u + s, y + s, w - .003),
            M(u - s, y + s, w - .003), M(u, y, w + .011)], 'Hierro')


def tabla_pared(p, M, u0, u1, ybot, ytop, w0, w1, tramos, alabeo=0., inclina=(0., 0.), c=0.011, picos=()):
    """Tabla vertical con los dos cantos de fuera matados. `ybot(u)` y `ytop(u)` dan el corte de abajo y de
    arriba; `tramos` = [(y_hasta, material), ..., (None, material)] de abajo arriba (la madera oscura del pie
    es el primer tramo). `alabeo` saca la tabla hacia fuera por el medio; `inclina` = (du, dw) en la punta.
    `picos` son u donde el corte de arriba cambia de pendiente (la tabla que cruza la cumbrera)."""
    yb_c, yt_c = (ybot(u0) + ybot(u1)) / 2, (ytop(u0) + ytop(u1)) / 2
    cortes = [y for y, _ in tramos if y is not None]
    niveles = ['bot'] + cortes + ['top']
    mats = [m for _, m in tramos]
    if alabeo:
        extra = [yb_c + (yt_c - yb_c) * f for f in (.3, .5, .7)]
        todos = sorted(set(cortes + extra))
        niveles = ['bot'] + todos + ['top']
        mats = []
        for a in niveles[:-1]:
            ya = yb_c if a == 'bot' else a
            mats.append(next((m for y, m in tramos if y is None or ya < y - 1e-6), tramos[-1][1]))

    def secc(nivel):
        ys = (lambda u: ybot(u)) if nivel == 'bot' else (lambda u: ytop(u)) if nivel == 'top' else (lambda u: nivel)
        ym = yb_c if nivel == 'bot' else yt_c if nivel == 'top' else nivel
        t = min(max((ym - yb_c) / max(yt_c - yb_c, 1e-6), 0.), 1.)
        dw = alabeo * math.sin(math.pi * t) + inclina[1] * t
        du = inclina[0] * t
        pts = [(u0, w0), (u0, w1 - c), (u0 + c, w1), (u1 - c, w1), (u1, w1 - c), (u1, w0)]
        if nivel == 'top':
            pts += [(q, w) for q in picos if u0 + c < q < u1 - c for w in (w0, w1)]
        return [M(u + du, ys(u), w + dw) for (u, w) in pts]

    for a, b, m in zip(niveles, niveles[1:], mats):
        p.hull(secc(a) + secc(b), m)


def reparto(rng, a, b, n, hueco=0.015, borde=0.006):
    """n tablas de anchos distintos entre a y b con su junta."""
    pesos = [rng.uniform(.85, 1.15) for _ in range(n)]
    util = (b - a) - (n - 1) * hueco - 2 * borde
    x = a + borde
    out = []
    for w in pesos:
        ancho = util * w / sum(pesos)
        out.append((x, x + ancho))
        x += ancho + hueco
    return out


def parche(p, centro, eu, ev, en, ru, rv, alto, semilla, mat='Musgo'):
    """Mancha de musgo abombada sobre una superficie (normal `en`): icosfera aplastada y abollada; la mitad
    de abajo queda metida en la superficie."""
    centro, eu, ev, en = Vector(centro), Vector(eu).normalized(), Vector(ev).normalized(), Vector(en).normalized()
    verts = bmesh.ops.create_icosphere(p.bm, subdivisions=1, radius=1.0)['verts']
    off = Vector((semilla * 7.13, semilla * 3.71, semilla * 1.93))
    for v in verts:
        d = v.co.normalized()
        k = 1.0 + 0.45 * noise.noise(d * 3.1 + off)
        hh = d.z * alto * k if d.z > 0 else d.z * alto * 0.35
        q = centro + eu * (d.x * ru * k) + ev * (d.y * rv * k) + en * hh
        v.co = U(*p.T(tuple(q)))
    caras = list({f for v in verts for f in v.link_faces})
    bmesh.ops.recalc_face_normals(p.bm, faces=caras)
    medio = U(*p.T(tuple(centro)))
    for f in caras:
        f.normal_update()
    if sum(1 for f in caras if f.normal.dot(f.calc_center_median() - medio) < 0) > len(caras) / 2:
        bmesh.ops.reverse_faces(p.bm, faces=caras)
    i = p.slot(mat)
    for f in caras:
        f.material_index = i
        f.smooth = True


def flecos(p, base_pts, cae, semilla, mat='Musgo'):
    """Mechones de musgo que cuelgan de unos puntos (láminas de una cara; el musgo es de dos caras en Unity)."""
    rng = random.Random(semilla)
    arriba = Vector((0, 1, 0))
    for b in base_pts:
        b = Vector(b)
        lado = Vector((rng.uniform(-1, 1), 0, rng.uniform(-1, 1))).normalized() * rng.uniform(.03, .05)
        largo = cae * rng.uniform(.5, 1.)
        pts = [b - lado, b + lado, b + lado * .4 - arriba * largo * .6, b - arriba * largo, b - lado * .5 - arriba * largo * .5]
        lamina(p, [tuple(v) for v in pts], [[0, 1, 2, 3, 4]], mat, tuple(b + arriba * .3), normal_up=.6)


# ---------------------------------------------------------------- cimiento: zócalo de piedra, umbral, durmiente
def cimiento():
    p = obj('Cimiento')
    rng = random.Random(4101)
    # Tierra pisada y oscura alrededor del pie: el desgaste del sitio (desaparece con el cobertizo).
    n = 30
    borde = []
    for i in range(n):
        a = math.tau * i / n
        cx, cz = math.cos(a), math.sin(a)
        # Rectángulo redondeado: superelipse con el contorno movido.
        r = 1.0 / (abs(cx) ** 4 / 1.06 ** 4 + abs(cz) ** 4 / 0.80 ** 4) ** .25
        r *= 1 + .07 * noise.noise(Vector((cx * 2.3, cz * 2.3, .4)))
        borde.append((r * cx, r * cz))
    vs = [(x, .012, z) for x, z in borde] + [(x * 1.02, -.03, z * 1.02) for x, z in borde] + [(0, .014, 0), (0, -.03, 0)]
    caras = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    caras += [(2 * n, (i + 1) % n, i) for i in range(n)] + [(2 * n + 1, n + i, n + (i + 1) % n) for i in range(n)]
    p.mesh(vs, caras, 'TierraOscura')
    # Sillares del zócalo bajo la línea de la pared: esquinas grandes y cantos de largo distinto.
    piedras = []
    cx, cz = WX - PS / 2, WZ - PS / 2
    for sx in (-1, 1):
        for sz in (-1, 1):
            piedras.append(((sx * cx, sz * cz), (.27, .25)))
    def fila(a, b, fijo, eje, n):
        cortes = reparto(rng, a, b, n, hueco=.018, borde=.0)
        for u0, u1 in cortes:
            m = (u0 + u1) / 2
            piedras.append((((m, fijo) if eje == 'x' else (fijo, m)), ((u1 - u0), .20) if eje == 'x' else (.20, (u1 - u0))))
    fila(-cx + .14, -PUERTA_X - .03, -cz, 'x', 2)       # frente, a los lados del umbral
    fila(PUERTA_X + .03, cx - .14, -cz, 'x', 2)
    fila(-cx + .14, cx - .14, cz, 'x', 4)               # fondo
    fila(-cz + .14, cz - .14, -cx, 'z', 3)              # oeste
    fila(-cz + .14, cz - .14, cx, 'z', 3)               # este
    for i, ((x, z), (sx, sz)) in enumerate(piedras):
        alto = rng.uniform(.20, .235)
        mat = 'Roca' if i % 3 == 1 else 'Piedra'
        bloque(p, (x, Y_PIEDRA - alto / 2 + rng.uniform(-.008, .006), z), (sx, alto, sz), mat, .035, .014, 50 + i,
               giro=rng.uniform(-3, 3))
    # Umbral: losa ancha que sale como peldaño (0,20 m: lo pisa Pip, no es un escalón alto).
    bloque(p, (0, .085, -cz - .07), (2 * PUERTA_X + .10, .23, .34), 'Piedra', .03, .01, 9)
    # Durmiente: viga sobre las piedras entre los postes (el frente se corta en la puerta).
    for (x0, x1) in ((-WX + PS, -PUERTA_X - JAMBA), (PUERTA_X + JAMBA, WX - PS)):
        bloque(p, ((x0 + x1) / 2, (Y_PIEDRA + Y_DURMIENTE) / 2, -WZ + .055), (x1 - x0, .10, .11), 'Viga', .015)
    bloque(p, (0, (Y_PIEDRA + Y_DURMIENTE) / 2, WZ - .055), (2 * (WX - PS), .10, .11), 'Viga', .015)
    for s in (-1, 1):
        bloque(p, (s * (WX - .05), (Y_PIEDRA + Y_DURMIENTE) / 2, 0), (.11, .10, 2 * (WZ - PS)), 'Viga', .015)
    # Entarimado interior oscuro: por las juntas de las tablas se ve dentro, no la hierba de detrás.
    bloque(p, (0, Y_DURMIENTE - .025, 0), (2 * (WX - PS) + .02, .05, 2 * (WZ - PS) + .02), 'Viga', .005)
    # Musgo en los cantos que dan al norte y en una esquina del frente.
    for k, (x, z, ru, rv) in enumerate([(-cx - .04, cz + .07, .13, .09), (.30, cz + .09, .16, .07),
                                         (cx + .08, cz - .25, .07, .14), (-cx - .06, -cz + .02, .09, .08)]):
        parche(p, (x, Y_PIEDRA + .005, z), (1, 0, 0), (0, 0, 1), (0, 1, 0), ru, rv, .035, 70 + k)
    flecos(p, [(-cx - .08, Y_PIEDRA - .01, cz + .14), (.24, Y_PIEDRA - .01, cz + .15), (.40, Y_PIEDRA - .01, cz + .15)],
           .09, 77)


# ---------------------------------------------------------------- estructura vista
def estructura():
    p = obj('Estructura')
    cx, cz = WX - PS / 2, WZ - PS / 2
    # Cuatro postes de esquina sobre las piedras.
    for sx in (-1, 1):
        for sz in (-1, 1):
            bloque(p, (sx * cx, (Y_PIEDRA + Y_DINTEL0) / 2, sz * cz), (PS, Y_DINTEL0 - Y_PIEDRA, PS), 'Viga', .016,
                   .004, 3 + sx + 2 * sz)
    # Dinteles de frente y fondo: asoman un poco por los lados, como cabezas de viga.
    for sz in (-1, 1):
        bloque(p, (0, (Y_DINTEL0 + Y_DINTEL1) / 2, sz * (WZ - .045)), (2.04, Y_DINTEL1 - Y_DINTEL0, .115), 'Viga', .018)
    # Marco de la puerta: dos jambas (la de la izquierda lleva el cerradero) y pernios en la derecha.
    for s in (-1, 1):
        bloque(p, (s * (PUERTA_X + JAMBA / 2), (PUERTA_Y0 + Y_DINTEL0) / 2, -WZ + .05), (JAMBA, Y_DINTEL0 - PUERTA_Y0, .10),
               'Viga', .012)
    for y in (PUERTA_Y0 + .235, PUERTA_Y0 + 1.135):
        bloque(p, (PUERTA_X + .03, y, -WZ - .005), (.05, .06, .02), 'Hierro', .006)
    bloque(p, (-PUERTA_X - .028, PUERTA_Y0 + .942, -WZ - .008), (.04, .07, .025), 'Hierro', .006)
    # Cumbrera de estructura (la viga, no el remate): asoma en los hastiales.
    bloque(p, (0, yb(0) - .05, 0), (2.18, .10, .09), 'Viga', .015)
    # Cabios a los dos lados: asoman bajo el alero con la punta cortada a plomo.
    for side in (-1, 1):
        for x in (-1.0, -.89, -.445, 0., .445, .89, 1.0):
            a, b = .02, H_CABIO
            p.hull([(x + s * .025, y, side * h) for s in (-1, 1) for h in (a, b) for y in (yb(h), yb(h) - .075)], 'Viga')
        # Tablero de alero (fascia) sobre las cabezas de los cabios.
        h0, h1 = H_TABLERO, H_FASCIA
        p.hull([(x, y, side * h) for x in (-X_VERGE, X_VERGE) for h in (h0, h1)
                for y in (yb(h) - .025, dt(0, h) + .012)], 'MaderaCalida')
    # Tablas de hastial (barge boards) que se cruzan en aspa sobre la cumbrera.
    for sx in (-1, 1):
        for side in (-1, 1):
            a, b = -.09, H_FASCIA
            p.hull([(sx * x, y, side * h) for x in (X_TABLERO, X_VERGE) for h in (a, b)
                    for y in (dt(sx * X_VERGE, max(h, 0)) + .015 - .7 * min(h, 0), yb(h) - .08)],
                   'MaderaCalida')
    # Tornapuntas bajo el vuelo de los hastiales: de la cabeza del dintel al cabio de borde.
    for sx in (-1, 1):
        for sz in (-1, 1):
            a = (sx * .99, Y_DINTEL1 - .01, sz * .45)
            b = (sx * .99, yb(.2) - .07, sz * .2)
            p.hull([(a[0] + d, a[1] + e, a[2]) for d in (-.02, .02) for e in (-.03, .03)] +
                   [(b[0] + d, b[1] + e, b[2]) for d in (-.02, .02) for e in (-.03, .03)], 'Viga')


# ---------------------------------------------------------------- tiras de pared
def muro(prefijo, grupos, M, u0, u1, w, ytop, rng, filas, oscuro=(.12, .24), nuevas=(), alabeadas=(), rajadas=(),
         podridas=(), alto_y=None):
    n = sum(grupos)
    tablas = reparto(rng, u0, u1, n)
    w0, w1 = w
    k = 0
    tiras = []
    for g, cuantas in enumerate(grupos):
        mias = tablas[k:k + cuantas]
        uc = (mias[0][0] + mias[-1][1]) / 2
        ymed = alto_y if alto_y is not None else (Y_DURMIENTE + ytop(uc)) / 2
        nombre = f'{prefijo}_{g + 1}'
        p = obj(nombre, M(uc, ymed, (w0 + w1) / 2))
        tiras.append((nombre, p, mias))
        for j, (a, b) in enumerate(mias):
            i = k + j
            base = Y_DURMIENTE + .004 + rng.uniform(0, .026) + (rng.uniform(.045, .075) if i in podridas else 0)
            sesgo = rng.uniform(-.008, .008)
            ybot = (lambda u, a=a, b=b, base=base, sesgo=sesgo: base + sesgo * ((u - a) / (b - a) - .5) * 2)
            recorte = rng.uniform(0, .008)
            yt = (lambda u, recorte=recorte: ytop(u) - recorte)
            mat = 'MaderaCalida' if i in nuevas else 'MaderaPip'
            pie = base + (rng.uniform(.04, .08) if i in nuevas else rng.uniform(*oscuro))
            tramos = [(pie, 'Viga'), (None, mat)]
            inclina = (rng.uniform(-.004, .004), rng.uniform(-.003, .005))
            picos = (0.,) if a < 0 < b and ytop(0) > ytop(a) + .01 else ()
            if i in rajadas:
                # Raja que baja desde la punta: dos medias tablas, la derecha vencida hacia fuera.
                m = a + (b - a) * rng.uniform(.4, .6)
                yr = base + (ytop(m) - base) * rng.uniform(.35, .5)
                tabla_pared(p, M, a, b, ybot, lambda u, yr=yr: yr, w0, w1, [(pie, 'Viga'), (None, mat)] if pie < yr else [(None, 'Viga')])
                tabla_pared(p, M, a, m - .004, lambda u, yr=yr: yr, yt, w0, w1, [(None, mat)], inclina=(-.003, .002))
                tabla_pared(p, M, m + .004, b, lambda u, yr=yr: yr, yt, w0, w1, [(None, mat)], inclina=(.009, .016),
                            picos=picos)
            else:
                tabla_pared(p, M, a, b, ybot, yt, w0, w1, tramos, alabeo=(rng.uniform(.012, .018) if i in alabeadas else 0.),
                            inclina=inclina, picos=picos)
            # Filas de clavos: durmiente, riostra (oculta) y dintel. La tabla alabeada ha soltado el del medio.
            for fila_y in filas:
                if i in alabeadas and abs(fila_y - .88) < .05:
                    continue
                if base + .04 < fila_y < yt((a + b) / 2) - .04:
                    clavo(p, M, (a + b) / 2 + rng.uniform(-.012, .012), fila_y + rng.uniform(-.012, .012), w1)
        k += cuantas
    return tiras


def paredes():
    rng = random.Random(2207)
    plano = lambda u: Y_DINTEL0  # noqa: E731
    filas = (Y_DURMIENTE + .05, .88, Y_DINTEL0 - .05)
    # Frente: cuatro tablas a cada lado de la puerta (la izquierda lleva el farol).
    xi, xd = -(WX - PS), -(PUERTA_X + JAMBA)
    izq = muro('Tira_Frente', [2, 2], FRENTE, xi, xd, W_FRENTE, plano, rng, filas, alabeadas={1}, podridas={0})
    der = muro('Tira_Frente_tmp', [2, 2], FRENTE, PUERTA_X + JAMBA, WX - PS, W_FRENTE, plano, rng, filas, nuevas={2},
               rajadas={3})
    for (nombre, p, _), nuevo in zip(der, ('Tira_Frente_3', 'Tira_Frente_4')):
        placement[nuevo] = placement.pop(nombre)
        p.name = nuevo
    frente = izq + [(p.name, p, t) for _, p, t in der]
    # Fondo (norte): más húmedo, el pie oscuro sube más; una tabla de remiendo cruzada.
    fondo = muro('Tira_Fondo', [4, 3, 4, 3], FONDO, -(WX - PS), WX - PS, W_FRENTE, plano, rng, filas, oscuro=(.18, .32),
                 nuevas={6}, alabeadas={10}, rajadas={2}, podridas={5, 12})
    # Hastiales: tablas enteras desde el durmiente hasta el corte del tejado.
    rake = lambda u: yb(abs(u)) - .012  # noqa: E731
    filas_l = (Y_DURMIENTE + .05, .88, Y_DINTEL0 - .05)
    oeste = muro('Tira_Izq', [3, 3, 3], OESTE, -(WZ - PS), WZ - PS, W_LADO, rake, rng, filas_l, alabeadas={4},
                 podridas={1}, alto_y=1.10)
    este = muro('Tira_Der', [3, 3, 3], ESTE, -(WZ - PS), WZ - PS, W_LADO, rake, rng, filas_l, nuevas={2}, rajadas={6},
                alto_y=1.10)
    # Remiendo: tabla atravesada sobre tres tablas del fondo, con sus clavos.
    p = dict((n, q) for n, q, _ in fondo)['Tira_Fondo_2']
    a, b = (-.12, .62), (.30, .80)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    nx, ny = -math.sin(ang) * .05, math.cos(ang) * .05
    w = W_FRENTE[1]
    p.hull([FONDO(x + s * nx, y + s * ny, ww) for (x, y) in (a, b) for s in (-1, 1) for ww in (w, w + .028)], 'MaderaCalida')
    for t in (.1, .9):
        clavo(p, FONDO, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, w + .028)
    # Musgo que sube por el pie del fondo y del oeste.
    tir = dict((n, q) for n, q, _ in fondo + oeste + frente)
    for nombre, M, u, y, ru, rv, s in [('Tira_Fondo_1', FONDO, -.62, .36, .12, .07, 81), ('Tira_Fondo_3', FONDO, .18, .33, .16, .06, 82),
                                       ('Tira_Fondo_4', FONDO, .66, .40, .07, .10, 83), ('Tira_Izq_3', OESTE, .38, .35, .10, .08, 84),
                                       ('Tira_Frente_1', FRENTE, -.80, .31, .06, .04, 85)]:
        o = Vector(M(u, y, W_LADO[1] if M is OESTE else W_FRENTE[1]))
        eu = Vector(M(1, 0, 0)) - Vector(M(0, 0, 0))
        en = Vector(M(0, 0, 1)) - Vector(M(0, 0, 0))
        parche(tir[nombre], tuple(o), eu, (0, 1, 0), en, ru * 1.3, rv * .8, .016, s)
    return frente, fondo, oeste, este


# ---------------------------------------------------------------- tejado
TRAMOS = [(-1.07, -.35), (-.35, .35), (.35, 1.07)]


def tejado():
    rng = random.Random(3313)
    piezas = {}
    for side, lado in ((-1, 'Sur'), (1, 'Norte')):
        for t, (x0, x1) in enumerate(TRAMOS):
            xc = (x0 + x1) / 2
            nombre = f'Tejado_{lado}_{t + 1}'
            p = obj(nombre, (xc, dt(xc, .40) + .03, side * .40))
            piezas[(side, t)] = p
            # Tablero con panza: losa cerrada en rejilla.
            xa, xb = max(x0, -X_TABLERO), min(x1, X_TABLERO)
            nx, nh = 4, 4
            top = [(xa + (xb - xa) * i / nx, h, side * h) for j in range(nh + 1) for i in range(nx + 1)
                   for h in [H_TABLERO * j / nh]]
            top = [(x, dt(x, abs(z)) - .002, z) for x, _, z in top]
            bot = [(x, y - .03, z) for x, y, z in top]
            vs = top + bot
            nt = len(top)
            caras = []
            for j in range(nh):
                for i in range(nx):
                    a = j * (nx + 1) + i
                    caras += [(a, a + 1, a + nx + 2, a + nx + 1), (nt + a, nt + a + nx + 1, nt + a + nx + 2, nt + a + 1)]
            anillo = [i for i in range(nx + 1)] + [j * (nx + 1) + nx for j in range(1, nh + 1)] + \
                     [nh * (nx + 1) + i for i in range(nx - 1, -1, -1)] + [j * (nx + 1) for j in range(nh - 1, 0, -1)]
            for a, b in zip(anillo, anillo[1:] + anillo[:1]):
                caras.append((b, a, nt + a, nt + b))
            p.mesh(vs, caras, 'Viga')
    # Hiladas de tablillas solapadas, de alero a cumbrera; cada tablilla con su ancho, su canto y su asiento.
    expo, largo = .135, .27
    hiladas = [H_ALERO - i * expo for i in range(6)]
    for side in (-1, 1):
        for i, hb in enumerate(hiladas):
            x = -X_VERGE + rng.uniform(0, .09) * (i % 2 + .3)
            cuenta = 0
            while x < X_VERGE - .03:
                w = min(rng.uniform(.13, .26), X_VERGE - x)
                xa, xb = x, x + w
                x += w + rng.uniform(.012, .02)
                cuenta += 1
                xc = (xa + xb) / 2
                t = 0 if xc < -.35 else 1 if xc < .35 else 2
                p = piezas[(side, t)]
                # Tejas que faltan (se ve el tablero) y tejas corridas.
                if (side, i, cuenta) in ((-1, 3, 9), (1, 2, 4)):
                    continue
                giro, baja, alza = rng.uniform(-.045, .045), 0., rng.uniform(-.002, .006)
                if (side, i, cuenta) in ((-1, 2, 2), (1, 1, 10)):
                    giro, baja, alza = (.21, .06, .01) if side < 0 else (-.25, .045, .012)
                hb_i = hb + rng.uniform(-.02, .02) + baja
                ht = max(hb - largo + baja, -.005)
                romo = rng.random() < .45
                cs = .022
                contorno = [(xa, ht), (xb, ht), (xb, hb_i - (cs if romo else 0)), (xb - (cs if romo else 0), hb_i),
                            (xa + (cs if romo else 0), hb_i + rng.uniform(-.006, .006)), (xa, hb_i - (cs if romo else 0))]
                if giro:
                    cxm, chm = (xa + xb) / 2, (ht + hb_i) / 2
                    cg, sg = math.cos(giro), math.sin(giro)
                    contorno = [(cxm + (u - cxm) * cg - (v - chm) * sg * .6, chm + (u - cxm) * sg + (v - chm) * cg)
                                for u, v in contorno]
                pts = []
                tilt = rng.uniform(-.004, .004)
                for (u, v) in contorno:
                    f = min(max((v - ht) / max(hb_i - ht, 1e-6), 0), 1)
                    fondo = dt(u, max(v, 0)) + .002 + .022 * f * (1 if i > 0 else .4) + alza + tilt * f
                    grueso = .010 + .02 * f
                    pts += [(u, fondo, side * v), (u, fondo + grueso, side * v)]
                p.hull(pts, 'TejadoPip')
    # Musgo en el tejado: más en la cara norte y en la hilada baja, con fleco sobre el alero.
    for k, (side, x, h, ru, rv) in enumerate([(1, -.62, .66, .20, .12), (1, .25, .50, .15, .10), (1, .80, .70, .12, .09),
                                              (-1, .58, .70, .16, .08), (-1, -.20, .30, .10, .07)]):
        t = 0 if x < -.35 else 1 if x < .35 else 2
        en = Vector((0, 1, side * .70)).normalized()
        ev = Vector((0, -.70, side * 1.0)).normalized()
        parche(piezas[(side, t)], (x, techo(x, h) - .012, side * h), (1, 0, 0), ev, en, ru, rv, .04, 90 + k)
        if h > .6:
            flecos(piezas[(side, t)], [(x + d, techo(x, H_ALERO) - .03, side * (H_ALERO + .01)) for d in (-.08, .0, .07)],
                   .10, 95 + k)
    # Cumbrera de remate: dos tablas en V invertida que siguen la panza, con una mata de musgo.
    p = obj('Cumbrera', (0, dt(0, 0) + .07, 0))
    xs = [-1.09, -.55, 0., .55, 1.09]
    for side in (-1, 1):
        for xa, xb in zip(xs, xs[1:]):
            pts = []
            for x in (xa, xb):
                for h, e in ((-.012, .045), (.135, .038)):
                    base = dt(x, max(h, 0)) + e + (.012 if h < 0 else 0)
                    pts += [(x, base, side * h), (x, base + .032, side * h)]
            p.hull(pts, 'Viga')
    parche(p, (.62, dt(.62, 0) + .085, -.02), (1, 0, 0), (0, 0, 1), (0, 1, 0), .12, .10, .035, 99)


# ---------------------------------------------------------------- puerta (pivote en la bisagra, base del marco)
def puerta():
    piv = (PUERTA_X - .005, PUERTA_Y0, -WZ + .01)
    p = obj('Puerta', piv, local=True)
    rng = random.Random(5150)
    L, H = 2 * PUERTA_X - .012, PUERTA_ALTO - .02
    # Cinco tablas (local: la bisagra en x = 0 y la hoja hacia −x; tablas detrás del eje, travesaños delante).
    tablas = reparto(rng, -L, 0, 5, hueco=.008, borde=0)
    for i, (a, b) in enumerate(tablas):
        y0 = .02 + (.025 if i == 0 else rng.uniform(0, .01))
        y1 = H - rng.uniform(0, .01)
        mat = 'MaderaPip' if i == 3 else 'MaderaCalida'
        tabla_pared(p, lambda u, y, w: (u, y, -w), a, b, lambda u, y0=y0: y0, lambda u, y1=y1: y1, -.035, -.008,
                    [(y0 + rng.uniform(.06, .11), 'Viga'), (None, mat)])
    # Travesaños y tornapunta en Z, por fuera.
    F = lambda u, y, w: (u, y, -w)  # noqa: E731
    for yc in (.235, 1.135):
        p.hull([F(u, yc + e, w) for u in (-L + .03, -.02) for e in (-.055, .055) for w in (-.008, .022)], 'Viga')
    a, b = (-.10, .30), (-L + .09, 1.07)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    nx, ny = -math.sin(ang) * .045, math.cos(ang) * .045
    p.hull([F(x + s * nx, y + s * ny, w) for (x, y) in (a, b) for s in (-1, 1) for w in (-.008, .018)], 'Viga')
    # Herraje_Puerta: bisagras de tira con punta de lanza, nudillos, clavos, aldaba y picaporte.
    for yc in (.235, 1.135):
        p.hull([F(u, yc + e, w) for u, e in ((.012, -.024), (.012, .024), (-.40, -.019), (-.40, .019)) for w in (.022, .034)],
               'Hierro')
        p.hull([F(u, yc + e, w) for u, e in ((-.40, -.03), (-.40, .03), (-.46, 0)) for w in (.022, .034)], 'Hierro')
        p.frustum((.006, yc - .045, .012), (0, 1, 0), .018, .018, .09, 6, 'Hierro')
        for u in (-.08, -.25):
            clavo(p, F, u, yc, .034, s=.012)
    # Aldaba: placa y anilla colgando.
    p.hull([F(-L + .13 + d, .62 + e, w) for d in (-.04, .04) for e in (-.04, .04) for w in (.018, .028)], 'Hierro')
    ring_pts = [(-L + .13 + .045 * math.sin(a), .56 + .045 * math.cos(a) - .0, -.045 - .012 * math.cos(a)) for a in
                [k * math.tau / 10 for k in range(11)]]
    p.sweep(ring_pts, [.008] * len(ring_pts), 'Hierro', segments=5, caps=False)
    # Picaporte: tirador en D, pestillo y su guía.
    tubo(p, [(-L + .07, .70, -.022), (-L + .07, .71, -.065), (-L + .07, .78, -.075), (-L + .07, .85, -.065),
             (-L + .07, .86, -.022)], [.011, .011, .012, .011, .011], 'Hierro', pasos=3, segmentos=5)
    p.hull([F(u, .93 + e, w) for u in (-L - .03, -L + .22) for e in (-.012, .012) for w in (.022, .036)], 'Hierro')
    p.hull([F(u, .93 + e, w) for u in (-L + .14, -L + .19) for e in (-.03, .03) for w in (.022, .04)], 'Hierro')
    # Desencajada: la hoja cede por la punta, se separa arriba y queda entreabierta unos 6°.
    roll, lean, yaw = math.radians(1.2), math.radians(.8), math.radians(-6)
    for v in p.bm.verts:
        x, y, z = de_blender(v.co)
        x, y = x * math.cos(roll) - y * math.sin(roll), x * math.sin(roll) + y * math.cos(roll) + .012
        y, z = y * math.cos(lean) + z * math.sin(lean), z * math.cos(lean) - y * math.sin(lean)
        x, z = x * math.cos(yaw) + z * math.sin(yaw), -x * math.sin(yaw) + z * math.cos(yaw)
        v.co = U(x, y, z)


# ---------------------------------------------------------------- farol en ménsula junto a la puerta
def farol():
    x, ym, zw = -.64, 1.34, -W_FRENTE[1]
    zf = -.89
    piv = (x, ym, zw)
    p = obj('Farol_Soporte', piv)
    bloque(p, (x, 1.29, zw - .008), (.065, .22, .016), 'Hierro', .006)
    for y in (1.21, 1.37):
        clavo(p, FRENTE, x, y, -zw + .016, s=.013)
    # Brazo con voluta en la punta y tornapunta curvado.
    tubo(p, [(x, 1.36, zw - .01), (x, 1.365, -.76), (x, 1.37, zf - .01), (x, 1.40, -.955), (x, 1.45, -.958),
             (x, 1.475, -.925), (x, 1.462, -.893), (x, 1.438, -.902)],
         [.017, .016, .016, .014, .013, .012, .011, .010], 'Hierro', pasos=2, segmentos=5)
    tubo(p, [(x, 1.18, zw - .01), (x, 1.22, -.69), (x, 1.29, -.75), (x, 1.345, -.80), (x, 1.36, -.83)],
         [.013, .013, .012, .012, .011], 'Hierro', pasos=2, segmentos=5)
    tubo(p, [(x, 1.215, -.705), (x, 1.255, -.715), (x, 1.27, -.69), (x, 1.25, -.675)], [.009, .009, .008, .007],
         'Hierro', pasos=2, segmentos=4)
    # Gancho y cadena de tres eslabones alternos.
    def eslabon(cy, plano):
        pts = []
        for k in range(9):
            a = k * math.tau / 8
            dx, dy = .016 * math.sin(a), .026 * math.cos(a)
            pts.append((x + dx, cy + dy, zf) if plano == 'x' else (x, cy + dy, zf + dx))
        p.sweep(pts, [.0075] * len(pts), 'Hierro', segments=4, caps=False)
    for k, cy in enumerate((1.322, 1.282, 1.242)):
        eslabon(cy, 'x' if k % 2 else 'z')
    # Farol: anilla, tejadillo en pirámide, aro alto, cuatro montantes, base y pie.
    cyb = 1.198
    pts = [(x + .022 * math.sin(a), cyb + .022 * math.cos(a), zf) for a in [k * math.tau / 8 for k in range(9)]]
    p.sweep(pts, [.007] * len(pts), 'Hierro', segments=4, caps=False)
    p.frustum((x, 1.115, zf), (0, 1, 0), .108, .016, .062, 4, 'Hierro', phase=math.pi / 4)
    p.frustum((x, 1.098, zf), (0, 1, 0), .094, .094, .02, 4, 'Hierro', phase=math.pi / 4)
    p.frustum((x, 1.170, zf), (0, 1, 0), .018, .010, .012, 6, 'Hierro')
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.box(x + sx * .058 - .010, x + sx * .058 + .010, .955, 1.100, zf + sz * .058 - .010, zf + sz * .058 + .010,
                  'Hierro')
    p.frustum((x, .935, zf), (0, 1, 0), .085, .098, .022, 4, 'Hierro', phase=math.pi / 4)
    p.frustum((x, .905, zf), (0, 1, 0), .045, .075, .030, 4, 'Hierro', phase=math.pi / 4)
    # Cristal aparte (LuzMiel): un solo volumen dentro de los montantes; Unity lo enciende por separado.
    c = obj('Farol_Cristal', piv)
    c.frustum((x, .957, zf), (0, 1, 0), .079, .079, .141, 4, 'LuzMiel', phase=math.pi / 4)


# ---------------------------------------------------------------- props
def lena():
    base = (1.20, 0., -.26)
    p = obj('Lena', base)
    rng = random.Random(6262)
    filas = [(4, .055), (3, .155), (2, .252), (1, .345)]
    for n_fila, (n, y) in enumerate(filas):
        for i in range(n):
            xc = base[0] - (n - 1) * .0575 + i * .115 + rng.uniform(-.008, .008)
            r = rng.uniform(.047, .060)
            l = rng.uniform(.33, .41)
            z0 = base[2] - l / 2 + rng.uniform(-.03, .03)
            tz = rng.uniform(-.02, .02)
            yy = y + rng.uniform(-.006, .006)
            p.frustum((xc, yy, z0), (tz, 0, 1), r, r * rng.uniform(.92, 1.0), l, 6, 'CortezaArbol', phase=rng.uniform(0, 1))
            p.frustum((xc - tz * .002, yy, z0 - .008), (tz, 0, 1), r * .88, r * .9, .012, 6, 'MaderaCalida',
                      phase=rng.uniform(0, 1))
    for z in (base[2] - .13, base[2] + .13):
        bloque(p, (base[0] + .245, .21, z), (.045, .42, .045), 'Viga', .01, .006, int(z * 100))


def barril():
    base = (-1.17, 0., -.36)
    p = obj('Barril', base)
    bx, _, bz = base
    alto = .56
    r = lambda y: .172 + .033 * math.sin(math.pi * y / alto)  # noqa: E731
    n = 10
    for i in range(n):
        a0, a1 = math.tau * i / n + .012, math.tau * (i + 1) / n - .012
        pts = []
        for y in (0, alto / 2, alto):
            for a in (a0, a1):
                for rr in (r(y), r(y) - .022):
                    pts.append((bx + rr * math.cos(a), y, bz + rr * math.sin(a)))
        p.hull(pts, 'Viga' if i == 3 else 'MaderaCalida')
    for y0, y1 in ((.06, .095), (.43, .465), (.515, .545)):
        p.frustum((bx, y0, bz), (0, 1, 0), r(y0) + .009, r(y1) + .009, y1 - y0, 12, 'Hierro')
    p.frustum((bx, .50, bz), (0, 1, 0), r(.5) - .018, r(.5) - .018, .04, 12, 'MaderaCalida')


def cubo():
    base = (.66, 0., -1.02)
    p = obj('Cubo', base)
    bx, _, bz = base
    p.lathe([(0, 0), (.098, 0), (.122, .215), (.13, .222), (.116, .224), (.094, .03), (0, .03)], 'Hierro',
            center=(bx, 0, bz), segments=10, smooth=False)
    p.frustum((bx, .17, bz), (0, 1, 0), .126, .129, .03, 10, 'Hierro')
    # Asa vencida hacia un lado, con sus orejas.
    for s in (-1, 1):
        bloque(p, (bx + s * .128, .20, bz), (.02, .05, .035), 'Hierro', .005)
    pts = []
    for k in range(9):
        a = math.pi * k / 8
        lx, ly = .13 * math.cos(a), .14 * math.sin(a)
        caida = math.radians(62)
        pts.append((bx + lx, .205 + ly * math.cos(caida), bz - ly * math.sin(caida)))
    p.sweep(pts, [.009] * len(pts), 'Hierro', segments=5)


# ---------------------------------------------------------------- raíces blancas
def raiz(nombre, nacimiento, camino, radios, ramas=(), zarcillos=()):
    """Raíz por curva: nace en el suelo (pivote) casi a plomo desde 16 cm bajo la hierba, repta con codos y
    nudos y afina a punta. `ramas` = [(puntos, radios)]; `zarcillos` = [(centro, radio, vueltas, eje_u, eje_v,
    sube)] espirales finas que se enroscan. Junto al nacimiento salen dos raicillas que se vuelven a hundir."""
    p = obj(nombre, nacimiento)
    rng = random.Random(sum(map(ord, nombre)) * 31)
    bx, _, bz = nacimiento
    c1 = Vector(camino[1])
    hacia = Vector((c1.x - bx, 0, c1.z - bz))
    hacia = hacia.normalized() if hacia.length > 1e-6 else Vector((1, 0, 0))
    lado = Vector((-hacia.z, 0, hacia.x))
    puntos = [(bx, -.16, bz), (bx + hacia.x * .035, .0, bz + hacia.z * .035)] + list(camino[1:])
    # Codos: cada punto intermedio se mueve un poco; los nudos engordan el radio a saltos.
    for k in range(2, len(puntos) - 1):
        x, y, z = puntos[k]
        puntos[k] = (x + rng.uniform(-.012, .012), y + rng.uniform(-.008, .008), z + rng.uniform(-.012, .012))
    rr = [radios[0] * 1.15] + [r * (1 + (.13 * math.sin(k * 2.3 + rng.uniform(0, 1)) if 0 < k < len(radios) - 2 else 0))
                                for k, r in enumerate(radios)]
    tubo(p, puntos, rr, 'RaizBlanca', pasos=2, segmentos=5)
    base = Vector(camino[1])
    for s_ in (-1, 1):
        q = base + lado * s_ * rng.uniform(.10, .15)
        tubo(p, [tuple(base), tuple(base.lerp(q, .5) + Vector((0, .015, 0))), tuple(q + hacia * .04 - Vector((0, .07, 0)))],
             [radios[1] * .45, radios[1] * .32, .004], 'RaizBlanca', pasos=2, segmentos=4)
    for pts, rs in ramas:
        tubo(p, pts, rs, 'RaizBlanca', pasos=2, segmentos=4)
    for (c, r0, vueltas, eu, ev, sube) in zarcillos:
        c, eu, ev = Vector(c), Vector(eu), Vector(ev)
        pts = []
        n = int(7 * vueltas)
        for k in range(n + 1):
            t = k / n
            a = t * vueltas * math.tau
            r_ = r0 * (1 - .75 * t)
            pts.append(tuple(c + eu * (r_ * math.cos(a)) + ev * (r_ * math.sin(a)) + Vector((0, sube * t, 0))))
        p.sweep(pts, [.014 * (1 - .8 * k / n) for k in range(n + 1)], 'RaizBlanca', segments=4)


def raices():
    fz, sx = -W_FRENTE[1], W_LADO[1]   # caras de las tablas
    # 1: la grande. Abraza el poste suroeste en zigzag, rebasa el alero y cruza el tejado hasta el otro lado.
    def esq(y, cara, r, sx_=-1, sz_=-1):
        if cara == 'd':
            return (sx_ * (WX + r * .6), y, sz_ * (WZ + r * .6))
        if cara == 'f':
            return (sx_ * (WX - .09), y, sz_ * (WZ + r))
        return (sx_ * (WX + r), y, sz_ * (WZ - .09))
    raiz('Raiz_1', (-1.32, 0, -1.06),
         [(-1.32, -.07, -1.06), (-1.21, .03, -.93), (-1.08, .07, -.80), (-1.00, .17, -.73), esq(.32, 'd', .06),
          esq(.47, 's', .055), esq(.63, 'd', .05), esq(.80, 'f', .05), esq(.98, 'd', .045), esq(1.15, 's', .042),
          esq(1.33, 'd', .04), (-.97, 1.47, -.72), (-1.09, 1.45, -.80), (-1.05, 1.58, -.87), (-.96, techo(-.96, .78) + .04, -.80),
          (-.86, techo(-.86, .64) + .035, -.64), (-.70, techo(-.70, .47) + .033, -.47), (-.67, techo(-.67, .30) + .03, -.30),
          (-.50, techo(-.50, .13) + .04, -.13), (-.44, dt(-.44, 0) + .13, .0), (-.40, techo(-.40, .14) + .03, .15),
          (-.31, techo(-.31, .32) + .02, .33), (-.37, techo(-.37, .45) - .01, .45)],
         [.075, .07, .065, .06, .058, .055, .052, .05, .047, .045, .042, .04, .038, .036, .034, .032, .03, .028, .026,
          .024, .02, .012, .004],
         ramas=[([esq(.98, 'd', .045), (-.84, .90, fz - .035), (-.76, .78, fz - .03), (-.70, .70, fz - .026),
                  (-.66, .64, fz - .022)], [.032, .028, .022, .014, .004]),
                ([(-.70, techo(-.70, .47) + .033, -.47), (-.88, techo(-.88, .40) + .03, -.40), (-1.02, techo(-1.0, .36) + .03, -.36),
                  (-1.09, techo(-1.0, .36) - .02, -.34), (-1.10, techo(-1.0, .36) - .12, -.30)], [.026, .022, .018, .012, .003]),
                ([(-1.08, .07, -.80), (-.95, .05, -.86), (-.80, .06, -.80), (-.70, .10, -.74)], [.04, .03, .018, .004])],
         zarcillos=[((-.66, .60, fz - .03), .04, 1.6, (1, 0, 0), (0, 1, 0), 0.),
                    ((-1.10, techo(-1.0, .36) - .16, -.30), .035, 1.4, (0, 0, 1), (0, 1, 0), -.04)])
    # 2: poste sureste, rama por las tablas de la derecha (sin tocar la puerta).
    raiz('Raiz_2', (1.16, 0, -1.12),
         [(1.16, -.07, -1.12), (1.06, .03, -.97), (.99, .08, -.80), (.99, .18, -.72), esq(.32, 'd', .055, 1),
          esq(.48, 'f', .05, 1), esq(.64, 'd', .048, 1), esq(.80, 's', .045, 1), esq(.97, 'd', .042, 1),
          esq(1.14, 'f', .04, 1), esq(1.30, 'd', .036, 1), (1.00, 1.43, -.58), (.99, 1.52, -.48), (.985, 1.58, -.40)],
         [.07, .065, .06, .056, .053, .05, .048, .045, .042, .04, .036, .03, .02, .012, .003],
         ramas=[([esq(.80, 's', .045, 1), (.80, .86, fz - .04), (.70, .97, fz - .034), (.60, 1.07, fz - .03),
                  (.53, 1.12, fz - .026)], [.034, .03, .024, .016, .004])],
         zarcillos=[((.52, 1.14, fz - .03), .035, 1.5, (1, 0, 0), (0, 1, 0), .02),
                    ((.985, 1.60, -.38), .03, 1.2, (0, 0, 1), (0, 1, 0), .03)])
    # 3: sube en diagonal por el hastial este hasta el aspa de la cumbrera y monta sobre ella.
    raiz('Raiz_3', (1.56, 0, .36),
         [(1.56, -.07, .36), (1.42, .03, .31), (1.22, .06, .22), (1.03, .14, .17), (sx + .04, .36, .11),
          (sx + .038, .62, .22), (sx + .036, .90, .08), (sx + .034, 1.20, .13), (sx + .032, 1.52, .03),
          (sx + .03, 1.74, -.08), (1.11, 1.86, -.12), (1.12, 2.03, -.06), (1.09, 2.16, .0),
          (.95, dt(.95, 0) + .13, .01), (.82, dt(.82, 0) + .125, .03), (.72, dt(.72, 0) + .12, .05)],
         [.068, .063, .058, .054, .05, .047, .044, .04, .036, .032, .028, .024, .02, .016, .01, .003],
         ramas=[([(sx + .036, .90, .08), (sx + .035, 1.02, .28), (sx + .034, 1.10, .42), (sx + .04, 1.16, .52),
                  (.96, 1.20, .62)], [.032, .028, .022, .014, .004])],
         zarcillos=[((sx + .04, .62, .30), .035, 1.3, (0, 0, 1), (0, 1, 0), .03)])
    # 4: trepa por el fondo, pasa entre dos cabios, rebasa el alero norte y sube por el tejado.
    bz = W_FRENTE[1]
    raiz('Raiz_4', (.56, 0, 1.32),
         [(.56, -.07, 1.32), (.48, .03, 1.12), (.42, .08, .88), (.40, .19, .72), (.34, .40, bz + .045),
          (.41, .70, bz + .042), (.29, 1.00, bz + .04), (.33, 1.30, bz + .038), (.24, 1.45, bz + .06),
          (.22, 1.43, .77), (.22, 1.45, .83), (.21, 1.60, .86), (.20, techo(.2, .68) + .03, .68),
          (.12, techo(.12, .48) + .028, .48), (.16, techo(.16, .30) + .025, .30), (.06, techo(.06, .22) + .02, .22),
          (-.03, techo(-.03, .27) + .012, .27), (-.04, techo(-.04, .34) - .012, .34)],
         [.07, .064, .06, .056, .052, .048, .045, .042, .038, .034, .03, .028, .024, .02, .015, .009, .003],
         ramas=[([(.29, 1.00, bz + .04), (.48, 1.08, bz + .035), (.66, 1.12, bz + .032), (.80, 1.20, bz + .03),
                  (.86, 1.30, bz + .03)], [.03, .026, .02, .012, .004]),
                ([(.42, .08, .88), (.20, .05, .92), (.02, .06, .84), (-.10, .09, .76)], [.038, .028, .016, .004])],
         zarcillos=[((.87, 1.32, bz + .03), .03, 1.4, (1, 0, 0), (0, 1, 0), .02)])
    # 5: se enrosca en el poste noroeste y termina sobre la cabeza del dintel.
    raiz('Raiz_5', (-1.26, 0, 1.16),
         [(-1.26, -.07, 1.16), (-1.14, .03, 1.00), (-1.02, .08, .82), (-.99, .18, .72), esq(.32, 'd', .055, -1, 1),
          esq(.50, 'f', .05, -1, 1), esq(.68, 'd', .047, -1, 1), esq(.86, 's', .044, -1, 1), esq(1.04, 'd', .04, -1, 1),
          esq(1.22, 'f', .036, -1, 1), esq(1.38, 'd', .032, -1, 1), (-1.04, 1.55, .66), (-1.07, 1.63, .60),
          (-1.04, 1.66, .52)],
         [.065, .06, .056, .052, .05, .047, .044, .041, .038, .034, .03, .024, .016, .008, .003],
         ramas=[([esq(.86, 's', .044, -1, 1), (-sx - .04, .95, .38), (-sx - .036, 1.05, .25), (-sx - .032, 1.02, .12),
                  (-sx - .03, .94, .05)], [.032, .027, .02, .012, .004])],
         zarcillos=[((-sx - .03, .92, .04), .035, 1.5, (0, 0, 1), (0, 1, 0), -.03)])
    # 6: diagonal por el hastial oeste hasta el aspa; una rama baja hacia el barril.
    raiz('Raiz_6', (-1.62, 0, -.08),
         [(-1.62, -.07, -.08), (-1.42, .03, -.04), (-1.18, .06, .05), (-1.02, .14, .02), (-sx - .04, .40, .10),
          (-sx - .038, .74, -.06), (-sx - .036, 1.08, .12), (-sx - .034, 1.42, -.02), (-sx - .032, 1.74, .07),
          (-1.11, 1.86, .12), (-1.12, 2.05, .05), (-1.10, 2.20, -.03), (-1.04, 2.26, -.08)],
         [.066, .061, .056, .052, .048, .044, .04, .036, .03, .024, .016, .008, .003],
         ramas=[([(-sx - .036, 1.08, .12), (-sx - .04, .98, -.14), (-sx - .045, .86, -.30), (-.99, .72, -.38),
                  (-1.03, .62, -.40)], [.032, .028, .022, .014, .004])],
         zarcillos=[((-1.05, .60, -.40), .035, 1.4, (1, 0, 0), (0, 0, 1), .01)])
    # 7: corta, por el pie de la pared izquierda del frente, bajo el farol.
    raiz('Raiz_7', (-.62, 0, -1.30),
         [(-.62, -.07, -1.30), (-.67, .03, -1.10), (-.62, .06, -.92), (-.58, .14, -.76), (-.55, .35, fz - .042),
          (-.66, .55, fz - .04), (-.57, .73, fz - .036), (-.70, .86, fz - .032), (-.75, .92, fz - .028)],
         [.055, .05, .046, .042, .038, .032, .024, .014, .003],
         ramas=[([(-.55, .35, fz - .042), (-.47, .42, fz - .036), (-.46, .52, fz - .03), (-.48, .58, fz - .025)],
                 [.03, .022, .014, .004])],
         zarcillos=[((-.47, .60, fz - .025), .03, 1.5, (1, 0, 0), (0, 1, 0), .02)])
    # 8: poste noreste, sube al tejado norte y da la vuelta por encima de la cumbrera hasta la cara sur.
    raiz('Raiz_8', (1.30, 0, 1.06),
         [(1.30, -.07, 1.06), (1.18, .03, .92), (1.02, .08, .80), (.99, .17, .72), esq(.32, 'd', .055, 1, 1),
          esq(.50, 's', .05, 1, 1), esq(.70, 'd', .047, 1, 1), esq(.90, 'f', .044, 1, 1), esq(1.10, 'd', .04, 1, 1),
          esq(1.30, 's', .036, 1, 1), (1.03, 1.45, .66), (1.10, 1.47, .78), (1.06, 1.60, .86),
          (.86, techo(.86, .64) + .03, .64), (.72, techo(.72, .42) + .028, .42), (.64, techo(.64, .20) + .026, .20),
          (.57, dt(.57, 0) + .13, .0), (.51, techo(.51, .14) + .022, -.14), (.46, techo(.46, .26) + .018, -.25),
          (.40, techo(.40, .22) + .015, -.20)],
         [.068, .063, .058, .054, .051, .048, .045, .042, .039, .036, .033, .03, .028, .026, .024, .022, .018, .012,
          .006, .002],
         ramas=[([(.72, techo(.72, .42) + .028, .42), (.92, techo(.92, .46) + .025, .46), (1.06, techo(1.0, .48), .48),
                  (1.09, techo(1.0, .48) - .10, .50)], [.024, .02, .014, .004])])
    # 9: rastrera del sureste: sube por la leña y se agarra a la pared este.
    raiz('Raiz_9', (1.48, 0, -.72),
         [(1.48, -.07, -.72), (1.38, .03, -.58), (1.32, .12, -.50), (1.29, .30, -.48), (1.22, .47, -.44),
          (1.12, .55, -.36), (1.02, .62, -.26), (sx + .035, .74, -.20), (sx + .03, .86, -.30), (sx + .028, .93, -.40)],
         [.06, .055, .05, .046, .042, .038, .032, .024, .014, .003],
         ramas=[([(1.32, .12, -.50), (1.18, .07, -.58), (1.02, .08, -.62), (.99, .16, -.68)], [.03, .024, .014, .004])],
         zarcillos=[((sx + .03, .95, -.42), .03, 1.3, (0, 0, 1), (0, 1, 0), .02)])


# ---------------------------------------------------------------- montaje, exportación y vistas
def montar():
    mats = {}
    for key in palette:
        m = bpy.data.materials.new(key)
        m.diffuse_color = (*MATERIALS[key], 1)
        try:
            m.use_nodes = True
        except AttributeError:
            pass
        node = m.node_tree.nodes.get('Principled BSDF')
        node.inputs['Base Color'].default_value = m.diffuse_color
        node.inputs['Roughness'].default_value = .85
        if key == 'LuzMiel':
            node.inputs['Emission Color'].default_value = m.diffuse_color
            node.inputs['Emission Strength'].default_value = 2.5
        mats[key] = m
    stats = []
    for part in pieces:
        cos = [de_blender(v.co) for v in part.bm.verts]
        mesh = bpy.data.meshes.new(part.name)
        part.bm.to_mesh(mesh)
        part.bm.free()
        for m in part.mats:
            mesh.materials.append(mats[m])
        _apply_soft_normals(mesh)
        ob = bpy.data.objects.new(part.name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = U(*placement[part.name])
        px, py, pz = placement[part.name]
        lo = [min(c[i] for c in cos) for i in range(3)]
        hi = [max(c[i] for c in cos) for i in range(3)]
        tris = sum(len(f.vertices) - 2 for f in mesh.polygons)
        stats.append((part.name, placement[part.name], (hi[0] - lo[0], hi[2] - lo[2], hi[1] - lo[1]),
                      (lo[0] + px, lo[1] + py, lo[2] + pz), (hi[0] + px, hi[1] + py, hi[2] + pz), tris, part.mats))
    bpy.context.view_layer.update()
    total = 0
    for name, piv, (a, f, h), lo, hi, tris, ms in stats:
        total += tris
        print(f'[pieza] {name}: pivote ({piv[0]:.3f}, {piv[1]:.3f}, {piv[2]:.3f})  caja {a:.2f} × {f:.2f} × {h:.2f}  '
              f'{tris} tri  {", ".join(ms)}')
    def caja(nombres):
        sel = [s for s in stats if any(s[0].startswith(n) for n in nombres)]
        lo = [min(s[3][i] for s in sel) for i in range(3)]
        hi = [max(s[4][i] for s in sel) for i in range(3)]
        return lo, hi, sum(s[5] for s in sel)
    for etiqueta, nombres in [('cobertizo (sin props ni raíces)', ['Cimiento', 'Estructura', 'Puerta', 'Tira', 'Tejado', 'Cumbrera', 'Farol']),
                              ('estructura (paredes, tejado, farol, puerta, cimiento)', ['Cimiento', 'Estructura', 'Puerta', 'Tira', 'Tejado', 'Cumbrera', 'Farol']),
                              ('props', ['Lena', 'Barril', 'Cubo']), ('raíces', ['Raiz']),
                              ('todo', [''])]:
        lo, hi, t = caja(nombres)
        print(f'[caja] {etiqueta}: x {lo[0]:.2f}…{hi[0]:.2f}  y {lo[1]:.2f}…{hi[1]:.2f}  z {lo[2]:.2f}…{hi[2]:.2f}  '
              f'({hi[0] - lo[0]:.2f} × {hi[2] - lo[2]:.2f} × {hi[1] - lo[1]:.2f})  {t} tri')
    print(f'[total] {total} triángulos en {len(stats)} piezas')


def exportar(blend, fbx):
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)
    bpy.ops.export_scene.fbx(filepath=str(fbx), use_selection=False, object_types={'MESH'}, mesh_smooth_type='FACE',
                             apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
                             bake_space_transform=True, bake_anim=False)


def vistas(carpeta):
    carpeta.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'Standard'
    sc.world = bpy.data.worlds.new('Fondo de la aldea')
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (*rgb('a9b48a'), 1)
    bg.inputs['Strength'].default_value = .85
    for pos, power, color, angle in [((-5, 9, -7), 2.6, (1, .86, .68), .15), ((6, 6, 5), .7, (.85, .9, 1), .4)]:
        lamp = bpy.data.lights.new('Sol', 'SUN')
        lamp.energy, lamp.color, lamp.angle = power, color, angle
        ob = bpy.data.objects.new('Sol', lamp)
        sc.collection.objects.link(ob)
        ob.rotation_euler = (-U(*pos)).to_track_quat('-Z', 'Y').to_euler()
    # Suelo de hierba y la caja del gato: solo para las vistas (ya se exportó el FBX).
    hierba = bpy.data.materials.new('Hierba')
    hierba.diffuse_color = (*rgb('76874a'), 1)
    hierba.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = hierba.diffuse_color
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=8)
    me = bpy.data.meshes.new('Suelo')
    bm.to_mesh(me)
    me.materials.append(hierba)
    suelo = bpy.data.objects.new('Suelo', me)
    sc.collection.objects.link(suelo)
    gato_mat = bpy.data.materials.new('Gato')
    gato_mat.diffuse_color = (*rgb('2b2a30'), 1)
    gato_mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = gato_mat.diffuse_color
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    me = bpy.data.meshes.new('Gato')
    bm.to_mesh(me)
    me.materials.append(gato_mat)
    gato = bpy.data.objects.new('Gato_referencia', me)
    gato.scale = (.94, .35, .45)               # Blender: x = −x de Unity, y = −z, z = y
    gato.location = U(-.15, .225, -1.45)
    sc.collection.objects.link(gato)
    cam_data = bpy.data.cameras.new('Vista')
    cam_data.type = 'ORTHO'
    cam = bpy.data.objects.new('Vista', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    piezas = [o for o in sc.objects if o.type == 'MESH' and o not in (suelo, gato)]

    def foto(nombre, az, el, raices=False, con_gato=False, centro=None, ancho=None, res=(1200, 900)):
        for o in piezas:
            o.hide_render = o.name.startswith('Raiz') and not raices
        gato.hide_render = not con_gato
        a, e = math.radians(az), math.radians(el)
        d = U(-math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)).normalized()
        rot = (-d).to_track_quat('-Z', 'Y')
        cam.rotation_euler = rot.to_euler()
        right, up = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0))
        if centro is None:
            vis = [o for o in piezas if not o.hide_render] + ([gato] if con_gato else [])
            esq = [o.matrix_world @ Vector(c) for o in vis for c in o.bound_box]
            c0 = sum(esq, Vector()) / len(esq)
            us = [(c - c0).dot(right) for c in esq]
            vs = [(c - c0).dot(up) for c in esq]
            c0 = c0 + right * ((min(us) + max(us)) / 2) + up * ((min(vs) + max(vs)) / 2)
            ancho = max(max(us) - min(us), (max(vs) - min(vs)) * res[0] / res[1]) * 1.1
        else:
            c0 = U(*centro)
        cam.location = c0 + d * 30
        cam_data.ortho_scale = ancho
        cam_data.clip_end = 100
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = 100
        sc.render.filepath = str(carpeta / f'{nombre}.png')
        bpy.ops.render.render(write_still=True)

    foto('sur', 0, 18)
    foto('juego_iso', 45, 35)
    foto('juego_sur', 0, 35)
    foto('dorso_noreste', 215, 30)
    foto('farol_puerta', 8, 14, centro=(-.15, .95, -.70), ancho=1.9, res=(1100, 1000))
    foto('detalle_tejado', 30, 40, centro=(-.55, 1.70, -.45), ancho=1.5, res=(1100, 900))
    foto('detalle_zocalo', 25, 16, centro=(-.70, .30, -.55), ancho=1.4, res=(1100, 800))
    foto('raices_iso', 45, 35, raices=True)
    foto('raices_noreste', 215, 30, raices=True)
    foto('gato', 20, 22, con_gato=True)


cimiento(); estructura(); paredes(); tejado(); puerta(); farol(); lena(); barril(); cubo(); raices()
nombres = [p.name for p in pieces]
assert len(nombres) == len(set(nombres)), 'nombres de pieza repetidos'
montar()
if FINAL:
    n = 1
    while (HERE / f'cobertizo_este_v{n}.blend').exists():
        n += 1
    blend = HERE / f'cobertizo_este_v{n}.blend'
    exportar(blend, HERE / 'CobertizoEste.fbx')
    UNITY_FBX.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / 'CobertizoEste.fbx', UNITY_FBX)
    print(f'[final] {blend.name}, CobertizoEste.fbx y copia en {UNITY_FBX}')
    vistas(HERE / 'vistas')
else:
    exportar(out / 'cobertizo_este_prueba.blend', out / 'CobertizoEste.fbx')
    vistas(out / 'vistas')
