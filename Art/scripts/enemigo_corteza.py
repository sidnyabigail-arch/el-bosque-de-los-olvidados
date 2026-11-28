"""La Corteza, el enemigo del prototipo (El bosque de los olvidados, H8): defensa automática de madera, sin
conciencia, activada por un sello corrupto (C01.03). Guardián achaparrado y encorvado de losas de corteza,
ramas rotas y brazos de raíces trenzadas; 1,10 m hasta la punta de la rama, como la Corteza de primitivas.

Hoja aprobada: Art/Personajes/conceptos/corteza-v2.png. Base: Art/scripts/personaje_base.py (receta en
Art/Personajes/LEEME.md). Lo que usa el juego: ElBosque/Assets/_Project/Scripts/Combat/Corteza.cs.

    ~/blender/blender --background --factory-startup --python Art/scripts/enemigo_corteza.py -- \
        Art/Personajes/corteza/corteza_v4.blend Art/Personajes/fbx/Corteza.fbx Art/Personajes/corteza/vistas/v4 [todo|hoja|nada|ataque]

`hoja` saca solo las comparaciones con la hoja (zonas a 2× y el primer plano del sello); `todo` añade las poses de los
clips, la prueba de pesos y la Corteza junto al gato con el alcance del golpe; `nada`, solo .blend y FBX; `ataque`, las
vistas de la v4 (raíces, aviso, barrido, poses y desarmada) en la carpeta de vistas dada.
Junto a Corteza.fbx sale CortezaRaices.fbx: las piezas del ataque (ver «piezas del ataque», más abajo).

v4 (2026-11-24): el ataque deja de ser un zarpazo. Raíces (todas): Cargar clava los dos brazos en el suelo, Golpe es el
tirón con que brotan las raíces (las mueve Unity: CortezaRoots) y Recuperar la deja atascada hasta que los arranca.
Barrido (las Cortezas de la noche): CargarBarrido, Barrido (el brazo estirado barre ±110° a 1,4 m) y RecuperarBarrido.
Desarmada dura 84 f: sacudida, brazos inertes, cae con peso y las piezas se desprenden una tras otra. El cuerpo, el
esqueleto, el sello y los demás clips no cambian (v3 en tools/pendiente/corteza/respaldo/enemigo_corteza_v3.py).

Medidas de la hoja (vista de frente, suelo en la fila 750, eje en la columna 232). La Corteza de primitivas de
`SandboxBuilder.P04.cs` mide 1,1 m de alto, tronco de 0,55 m y unos 0,8 m de brazo a brazo; la hoja pedía «world height
1.10 m». Con 1,10 m hasta la punta de la rama mayor (fila 245) salen 460 px/m, y entonces el tronco mide 0,54 m y la
envergadura 0,79 m: las mismas medidas que la de primitivas. Resultado medido aquí: alto 1,100 m (la masa de losas
llega a ~0,88), ancho 0,826 m (con los brazos), fondo ~0,69 m. v3: losas principales esculpidas (OpenVDB) como cuñas con
grosor, cresta y canto redondeado, y musgo en matas con volumen.
- Losas principales calcadas de la hoja (15 de frente y 9 de espalda: cresta con muesca, capucha, la grande a la
  izquierda del sello, el escudo, plumas y flecos): cada vértice del contorno se apoya en el cuerpo con un rayo en la
  dirección de la vista y la losa se abre hacia fuera; debajo, relleno procedural corto (costados y cima).
- Losas: astillas gruesas con cresta, punta partida, canto y reverso casi negros (los huecos), filo claro en los bordes
  de arriba a la izquierda y vetas; se orientan por la cuerda del cuerpo y se abren 10–34°. Cresta asimétrica: picos
  altos a la izquierda de Corteza (+X); el hombro derecho, sin picos, con el musgo y la rama.
- Sello de 0,234 m de diámetro en (X +0,052, z 0,59): cuatro anillos (disco central 0,19 R, 0,23–0,42, 0,48–0,69 y
  0,73–1 R), grieta que entra a ~81° y sale a ~244° sin partir el disco, fracturas con luz a 185° y 346°, trozos
  desplazados y grietas finas. El sello es una malla aparte, rígida, hija del hueso `Sello`; su material 0 es
  `SelloPiedra` (el que tinta Corteza.cs).
- Brazo derecho (−X) de tres raíces trenzadas, cada una acabada en una garra en gancho; brazo izquierdo más fino con
  dos púas, dos garras y una pequeña. Patas de raíces trenzadas y pies de cuatro dedos en garra.
- Rama rota del hombro derecho (tronco 0,13 → 0,09 m, corte inclinado, horquilla, ramita y tocón), tocón de estaca en
  el hombro izquierdo. Musgo: matas blandas de poco relieve y borde de hojitas, calcadas de la hoja (hombro derecho,
  lo alto de la espalda y tres manchas bajas) y una por arriba, en oliva apagado.
- Espalda: losa central larga y dos huecos oscuros por los que sale la luz (larga a un lado, corta al otro).

Animación (30 fps), con los estados de Corteza.cs: Latente (Dormant), Emerger (salida del mojón, 0,9 s), Caminar
(Approach y Returning), Cargar (Windup, 0,8 s), Golpe (Strike, 0,2 s), Recuperar (Recovery, 1,3 s), CargarBarrido
(0,9 s), Barrido (8 f), RecuperarBarrido (1,2 s), Aturdida (Stunned, 0,8 s) y Desarmada (Disarmed, 2,8 s). Clavar y
barrer estiran las raíces de los brazos (traslación de ForeArm y Hand a lo largo del brazo); el giro y el estirón se
resuelven por bisección (`resolver_clavar`, `resolver_barrido`) para que las garras lleguen a su sitio.
En Desarmada los grupos de losas, la rama y el sello llevan transformaciones absolutas horneadas (`caida_losas`).
Por las traslaciones de hueso (golpe y derrumbe) el FBX es para un rig Generic en Unity (no Humanoid).
"""

import itertools
import math
import os
import random
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from personaje_base import *  # noqa: E402,F401,F403
from personaje_base import _giro_local, _guardar, _leer, _sobre_fondo  # noqa: E402

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/corteza/corteza_v4.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Corteza.fbx")
VISTAS = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/corteza/vistas")
QUE = args[3] if len(args) > 3 else "todo"
HOJA_PNG = os.path.join(RAIZ, "Art/Personajes/conceptos/corteza-v2.png")
GATO_BLEND = os.path.join(RAIZ, "Art/Gato/gato_animaciones.blend")

escena_vacia()

# ---------------------------------------------------------------- materiales (colores de la hoja, sRGB)
# El orden importa para el sello: su malla usa SelloPiedra, SelloFondo y Grieta, y sale con ese orden de materiales.
# Corteza.cs tinta el material 0 del Renderer `seal` (_EmissionColor): la piedra clara.

MATERIALES = {
    "SelloPiedra": color("#9c928b"),     # gris piedra cálido
    "SelloFondo": color("#1c1715"),      # surcos y fondo del sello, oscuros
    "Grieta": (color("#cfe4ff"), 4.0),   # luz blanco azulada de las grietas (emisiva)
    "Placa": color("#4c3f38"),           # corteza gris pizarra (la luz del estudio la aclara ~1,2×)
    "PlacaOscura": color("#3e332e"),
    "PlacaLinea": color("#2b2422"),      # vetas y grietas secas de la corteza
    "PlacaFilo": color("#6e5c50"),       # filo iluminado del borde de las losas (lo que mira arriba y a la izquierda)
    "PlacaCanto": color("#241a17"),      # cantos y reverso: los huecos casi negros entre losas
    "Hueco": color("#171311"),           # huecos casi negros entre las placas
    "Raiz": color("#4a3a32"),
    "RaizOscura": color("#2a201b"),
    "Garra": color("#4f3f37"),
    "Rama": color("#4f3d34"),
    "Astilla": color("#8f705e"),         # madera rota: puntas de ramas y púas
    "Musgo": color("#57522f"),           # oliva apagado
    "MusgoOscuro": color("#423e25"),
}

# ---------------------------------------------------------------- esqueleto
# El del gato (21 huesos con nombres Humanoid, sin orejas ni cola) con el brazo derecho largo y asimétrico, la columna
# encorvada hacia delante y huesos extra: sello, ramas, grupos de placas y garras.

HUESOS = esqueleto_chibi(
    cadera=0.27, columna=0.36, pecho=0.50, cuello=0.70, base_cabeza=0.74, craneo=0.88,
    clavicula=(0.05, 0.60), hombro=(0.21, 0.0, 0.60), codo=(0.275, -0.01, 0.43), muneca=(0.282, -0.04, 0.27),
    fin_mano=(0.28, -0.07, 0.18), pierna_x=0.11, rodilla=(0.118, -0.03, 0.16), tobillo=(0.12, -0.01, 0.06),
    dedos=(0.12, -0.07, 0.02), punta=(0.12, -0.13, 0.012), oreja=None, cola=None)
HUESOS["Spine1"] = ((0, 0, 0.50), (0, -0.02, 0.70), "Spine")
HUESOS["Neck"] = ((0, -0.02, 0.70), (0, -0.035, 0.74), "Spine1")
HUESOS["Head"] = ((0, -0.035, 0.74), (0, -0.08, 0.88), "Neck")
BRAZO_R = {"hombro": Vector((-0.25, 0.01, 0.645)), "codo": Vector((-0.36, -0.01, 0.43)),
           "muneca": Vector((-0.357, -0.05, 0.23)), "fin": Vector((-0.345, -0.08, 0.12))}
HUESOS["RightShoulder"] = ((-0.05, 0.0, 0.62), tuple(BRAZO_R["hombro"]), "Spine1")
HUESOS["RightArm"] = (tuple(BRAZO_R["hombro"]), tuple(BRAZO_R["codo"]), "RightShoulder")
HUESOS["RightForeArm"] = (tuple(BRAZO_R["codo"]), tuple(BRAZO_R["muneca"]), "RightArm")
HUESOS["RightHand"] = (tuple(BRAZO_R["muneca"]), tuple(BRAZO_R["fin"]), "RightForeArm")

# Sello: centro y normal (se ajusta la profundidad con el núcleo, más abajo).
SELLO_R = 0.117
SELLO_XZ = (0.052, 0.59)

HUESOS["Rama"] = ((-0.18, 0.05, 0.66), (-0.28, 0.025, 1.07), "Spine1")
HUESOS["Rama2"] = ((0.15, 0.03, 0.74), (0.21, 0.01, 0.9), "Head")
HUESOS["Garras.R"] = ((-0.355, -0.07, 0.21), (-0.355, -0.13, 0.08), "RightHand")
HUESOS["Garras.L"] = ((0.282, -0.06, 0.225), (0.282, -0.1, 0.13), "LeftHand")
PLACAS_HUESOS = {
    "Placas.Hombro.R": ((-0.2, 0.0, 0.7), (-0.33, 0.0, 0.58), "RightShoulder"),
    "Placas.Hombro.L": ((0.18, 0.0, 0.69), (0.3, 0.0, 0.58), "LeftShoulder"),
    "Placas.Pecho.R": ((-0.08, -0.17, 0.66), (-0.13, -0.22, 0.5), "Spine1"),
    "Placas.Pecho.L": ((0.1, -0.17, 0.66), (0.15, -0.22, 0.5), "Spine1"),
    "Placas.Espalda": ((0.0, 0.14, 0.72), (0.0, 0.22, 0.48), "Spine1"),
    "Placas.Vientre": ((0.0, -0.15, 0.47), (0.0, -0.2, 0.32), "Spine"),
    "Placas.Faldon.R": ((-0.13, -0.03, 0.36), (-0.2, -0.05, 0.18), "Hips"),
    "Placas.Faldon.L": ((0.13, -0.03, 0.36), (0.2, -0.05, 0.18), "Hips"),
    "Placas.Cola": ((0.0, 0.14, 0.36), (0.0, 0.2, 0.18), "Hips"),
}
HUESOS.update(PLACAS_HUESOS)

pj = Personaje("Corteza", HUESOS, MATERIALES)
rnd = random.Random(11)


def tabla(xs, ys, x):
    """Interpolación lineal en una tabla (xs crecientes)."""
    if x <= xs[0]:
        return ys[0]
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return ys[-1]


def nudoso(amp, freq, semilla):
    """Deformación de bola con bultos (nudos de raíz)."""
    o = Vector((semilla * 3.7, semilla * 1.3, 0.0))

    def f(q, d):
        k = 1.0 + amp * noise.noise(d * freq + o)
        return (q[0] * k, q[1] * k, q[2] * k)
    return f


# ---------------------------------------------------------------- núcleo (lo que se ve en los huecos)
# Secciones (z, cx, cy, rx, ry): encorvado (el centro avanza con la altura) y algo cargado al hombro derecho.
NUCLEO = [
    (0.22, 0.0, 0.01, 0.07, 0.06),
    (0.25, 0.0, 0.01, 0.11, 0.095),
    (0.29, -0.01, 0.0, 0.148, 0.13),
    (0.39, -0.015, -0.01, 0.183, 0.155),
    (0.49, -0.02, -0.025, 0.215, 0.175),
    (0.59, -0.025, -0.05, 0.232, 0.188),
    (0.68, -0.02, -0.09, 0.23, 0.186),
    (0.755, -0.012, -0.135, 0.198, 0.168),
    (0.81, 0.0, -0.168, 0.155, 0.143),
    (0.846, 0.03, -0.188, 0.115, 0.098),
    (0.862, 0.035, -0.194, 0.03, 0.03),
]


def eje_nucleo(z):
    zs = [s[0] for s in NUCLEO]
    return tabla(zs, [s[1] for s in NUCLEO], z), tabla(zs, [s[2] for s in NUCLEO], z)


def nucleo_forma(th, z):
    f = 1.0
    f += 0.07 * campana(th, 8.0, 40.0) * campana(z, 0.58, 0.12)        # pecho lleno bajo el sello
    f += 0.06 * campana(abs(th), 90.0, 30.0) * campana(z, 0.65, 0.08)   # hombros
    return f


nucleo = pj.loft("Nucleo", NUCLEO, "Hueco", ["Hips", "Spine", "Spine1", "Neck", "Head"], seg=13, pasos=1,
                 forma=nucleo_forma)
pj.pintar(nucleo, "PlacaOscura", lambda q: 0.745 - q.z)


def en_nucleo(th, z):
    """Punto y normal (hacia fuera) del núcleo en el ángulo `th` (0 delante, 90 a la izquierda) y la altura z."""
    cx, cy = eje_nucleo(z)
    t = math.radians(th)
    d = Vector((math.sin(t), -math.cos(t), 0.0))
    return pj.rayo(nucleo, Vector((cx, cy, z)) + d * 1.0, -d)


# ---------------------------------------------------------------- sello: dónde va (la malla se hace aparte)
p_sello, _n = pj.rayo(nucleo, Vector((SELLO_XZ[0], -1.0, SELLO_XZ[1])), Vector((0, 1, 0)))
S_N = Vector((0.0, -1.0, 0.07)).normalized()            # mira al frente, un poco hacia arriba (la cámara ISO)
S_U = Vector((1.0, 0.0, 0.0))
S_V = S_N.cross(S_U).normalized()                         # arriba
S_U = S_V.cross(S_N).normalized()
S_C = Vector((SELLO_XZ[0], p_sello.y - 0.04, SELLO_XZ[1]))   # plano trasero del sello, delante de las placas
pj.huesos["Sello"] = (tuple(S_C - S_N * 0.01), tuple(S_C + S_N * 0.08), "Spine1")


def en_sello(u, v, w=0.0):
    return S_C + S_U * u + S_V * v + S_N * w


# ---------------------------------------------------------------- placas de corteza


def contorno_losa(L, W, r, forma="a"):
    """Contorno de una losa de corteza (u, v): raíz en v = 0 y punta en v = −L. Las de la hoja son astillas gruesas con
    la punta afilada y partida («a»: una punta; «b»: dos puntas con una muesca; «c»: punta rota y roma)."""
    j = lambda s: r.uniform(-s, s)  # noqa: E731
    base = {
        "a": [(-0.5, 0.0), (-0.57, -0.36), (-0.4, -0.66), (-0.1, -1.0), (0.2, -0.7), (0.52, -0.4), (0.5, 0.0), (0.0, 0.05)],
        "b": [(-0.5, 0.0), (-0.56, -0.4), (-0.4, -0.8), (-0.22, -0.6), (0.04, -1.0), (0.24, -0.64), (0.42, -0.82),
              (0.55, -0.36), (0.5, 0.0), (0.0, 0.05)],
        "c": [(-0.49, 0.0), (-0.56, -0.5), (-0.34, -0.84), (-0.02, -0.95), (0.34, -0.78), (0.54, -0.34), (0.5, 0.0), (0.0, 0.06)],
    }[forma]
    return [(W * (x + j(0.035)), L * (y + (j(0.02) if y < -0.02 else 0.0))) for x, y in base]


PLACAS = []   # (parte, hueso, centro de la cara, normal, u, v, largo)
LINEAS_VETA = []   # vetas oscuras pendientes de trazar


def losa_malla(nombre, raiz, u, v2, n2, contorno, grueso, mat, hueso, cresta=0.013, chaf=0.006):
    """Losa facetada: cresta central en la cara de delante, canto biselado y fondo plano."""
    cx = sum(p[0] for p in contorno) / len(contorno)
    cy = sum(p[1] for p in contorno) / len(contorno)
    L = -min(p[1] for p in contorno)
    g = grueso / 2

    def P(x, y, h):
        return raiz + u * x + v2 * y + n2 * h
    ring_b = [pj.bm.verts.new(P(x, y, -g)) for x, y in contorno]
    ring_e = [pj.bm.verts.new(P(x, y, g - chaf)) for x, y in contorno]
    ring_f = []
    for x, y in contorno:
        d = math.hypot(x - cx, y - cy) or 1.0
        k = max(0.4, 1.0 - chaf * 1.6 / d)
        ring_f.append(pj.bm.verts.new(P(cx + (x - cx) * k, cy + (y - cy) * k, g)))
    punta_x = min(contorno, key=lambda p: p[1])[0]
    R_a = pj.bm.verts.new(P(cx * 0.5 + punta_x * 0.0, -0.1 * L, g + cresta * 0.7))
    R_b = pj.bm.verts.new(P(punta_x * 0.6, -0.74 * L, g + cresta))
    n = len(contorno)
    caras = []
    cantos, filos = [], []
    for i in range(n):
        j = (i + 1) % n
        fa = pj.bm.faces.new((ring_b[i], ring_b[j], ring_e[j], ring_e[i]))
        fb = pj.bm.faces.new((ring_e[i], ring_e[j], ring_f[j], ring_f[i]))
        caras += [fa, fb]
        cantos.append(fa)
        filos.append(fb)
    medio = -0.42 * L

    def cual(i):
        return R_a if contorno[i][1] > medio else R_b
    for i in range(n):
        j = (i + 1) % n
        ri, rj = cual(i), cual(j)
        if ri is rj:
            caras.append(pj.bm.faces.new((ring_f[i], ring_f[j], ri)))
        else:
            caras.append(pj.bm.faces.new((ring_f[i], ring_f[j], rj, ri)))
    reverso = pj.bm.faces.new(list(reversed(ring_b)))
    caras.append(reverso)
    parte = pj._parte(nombre, [hueso])
    verts = ring_b + ring_e + ring_f + [R_a, R_b]
    pj._cerrar(parte, verts, caras, mat, liso=False)
    # Cantos y reverso casi negros (los huecos); el bisel, claro donde mira a la luz de la hoja (arriba a la izquierda).
    luz = Vector((-0.45, -0.5, 0.74))
    for f in cantos + [reverso]:
        f.material_index = pj._mat("PlacaCanto")
    for f in filos:
        f.normal_update()
        f.material_index = pj._mat("PlacaFilo" if f.normal.dot(luz) > 0.25 else mat)
    return parte


def placa_en(nombre, p, n, punta, largo, ancho, tilt, hueso, mat=None, giro=0.0, grueso=0.034, hundir=0.014, forma=None, veta=0):
    """Losa que nace en `p` (superficie de normal `n`) y apunta hacia `punta`, separándose `tilt` grados hacia fuera."""
    t = Vector(punta)
    t = (t - n * n.dot(t)).normalized()
    v = -t                                  # de la punta a la raíz
    a = math.radians(tilt)
    v2 = (v * math.cos(a) - n * math.sin(a)).normalized()
    n2 = (n * math.cos(a) + v * math.sin(a)).normalized()
    if giro:
        v2 = Matrix.Rotation(math.radians(giro), 3, n2) @ v2
    u = v2.cross(n2).normalized()
    raiz = p - n * hundir + v2 * 0.012
    mat = mat or ("PlacaOscura" if rnd.random() < 0.3 else "Placa")
    forma = forma or rnd.choice("aabb" if largo > 0.17 else "aac")
    contorno = contorno_losa(largo, ancho, rnd, forma)
    parte = losa_malla(nombre, raiz, u, v2, n2, contorno, grueso, mat, hueso)
    PLACAS.append((parte, hueso, raiz - v2 * largo * 0.5 + n2 * grueso * 0.5, n2, u, v2, largo))
    if veta and rnd.random() < 0.6:
        LINEAS_VETA.append((parte, hueso, raiz, u, v2, n2, largo, ancho))
    return parte


def hueso_placa(th, z):
    a = ((th + 180.0) % 360.0) - 180.0
    if z >= 0.74:
        return "Head"
    if z >= 0.62:
        if -140 < a < -55:
            return "Placas.Hombro.R"
        if 55 < a < 140:
            return "Placas.Hombro.L"
        if abs(a) >= 140:
            return "Placas.Espalda"
        return "Placas.Pecho.R" if a < SELLO_XZ[0] * 200 else "Placas.Pecho.L"
    if z >= 0.52:
        if abs(a) >= 120:
            return "Placas.Espalda"
        if a < -70:
            return "Placas.Hombro.R"
        if a > 70:
            return "Placas.Hombro.L"
        return "Placas.Pecho.R" if a < 8 else "Placas.Pecho.L"
    if z >= 0.42:
        return "Placas.Vientre"
    if abs(a) >= 140:
        return "Placas.Cola"
    return "Placas.Faldon.R" if a < 0 else "Placas.Faldon.L"


def placa(th, z, largo, ancho, tilt, arriba=False, mat=None, giro=None, hueso=None, forma=None, veta=1):
    """Losa de una hilera: `th` = ángulo, `z` = altura de la raíz. Las que bajan se orientan por la cuerda del núcleo
    (de la raíz al punto `0,85·largo` más abajo), así siguen el cuerpo en vez de salir por la tangente."""
    p, n = en_nucleo(th, z)
    if giro is None:
        giro = rnd.uniform(-9, 9)
    if arriba:
        punta = Vector((0, 0, 1))
        n_ = n
    else:
        zf = max(0.16, z - 0.85 * largo)
        pf, _nf = en_nucleo(th, zf)
        punta = (pf - p).normalized()
        n_ = (n - punta * n.dot(punta)).normalized()
        # La cuerda de un cuerpo convexo corta por dentro: se saca la losa lo que asoma el núcleo por el medio.
        saca = 0.0
        for k in (0.2, 0.4, 0.6, 0.8):
            zz = z + (zf - z) * k
            ps_, _n2 = en_nucleo(th, zz)
            if ps_ is not None:
                saca = max(saca, (ps_ - (p + (pf - p) * k)).dot(n_))
        p = p + n_ * saca * 0.85
    return placa_en(f"Placa{len(PLACAS)}", p, n_, punta, largo, ancho, tilt, hueso or hueso_placa(th, z), mat=mat,
                    giro=giro, forma=forma, veta=veta)


def tapa(ang, r0, largo, ancho, tilt, giro=0.0, forma="b"):
    """Losa de la cima: nace cerca del ápice y se tumba hacia fuera por la cúpula (cubre la cabeza vista desde la ISO)."""
    a = math.radians(ang)
    d = Vector((math.sin(a), -math.cos(a), 0.0))
    ap = Vector((0.03, -0.19, 0.0))
    q = ap + d * r0
    p, n = pj.rayo(nucleo, Vector((q.x, q.y, 1.4)), Vector((0, 0, -1)))
    r1 = ap + d * (r0 + largo * 0.85)
    pf, _nf = pj.rayo(nucleo, Vector((r1.x, r1.y, 1.4)), Vector((0, 0, -1)))
    if pf is None:
        pf = p + d * largo * 0.85 - Vector((0, 0, largo * 0.4))
    punta = (pf - p).normalized()
    n_ = (n - punta * n.dot(punta)).normalized()
    return placa_en(f"Tapa{len(PLACAS)}", p, n_, punta, largo, ancho, tilt, "Head", giro=giro + rnd.uniform(-6, 6), forma=forma,
                    grueso=0.036, veta=0)


# Relleno procedural (debajo de las losas calcadas): cubre el núcleo por los costados y por arriba. Delante y detrás
# va corto y pegado; las losas que se ven de frente y de espaldas son las calcadas de la hoja (más abajo).
VE = 0   # sin vetas en el relleno


def rel(th):
    """Apertura del relleno: pegado delante y detrás, abierto en los costados (donde no hay losas calcadas)."""
    a = abs(((th + 180.0) % 360.0) - 180.0)
    return 1.0 if 62 < a < 122 else 0.35


# Picos de la cresta solo por detrás (por delante están las dos losas calcadas con su muesca).
for th, L, W, tilt in ((140, 0.15, 0.12, 34), (180, 0.14, 0.12, 30)):
    placa(th, 0.765, L, W, tilt, arriba=True, giro=0.0, forma="b", veta=VE)

# Tapa: losas que salen del ápice y se tumban por la cúpula (la parte de arriba que ve la cámara ISO).
for ang, r0, L, W, tilt, g in ((-150, 0.02, 0.21, 0.13, 4, 0), (-100, 0.03, 0.2, 0.13, 6, 6), (-55, 0.02, 0.13, 0.11, 8, -6),
                               (110, 0.03, 0.15, 0.12, 6, -6), (160, 0.02, 0.21, 0.13, 4, 0)):
    tapa(ang, r0, L, W, tilt, g)

# Tejado de la cúpula.
for th in (-160, -118, -78, -38, 2, 122, 160):
    placa(th + rnd.uniform(-5, 5), 0.81, rnd.uniform(0.18, 0.22), rnd.uniform(0.14, 0.16), 16 * rel(th), veta=VE)

# Hombros; hombreras de los costados.
for th, L, W in ((-60, 0.22, 0.15), (-34, 0.18, 0.13), (58, 0.22, 0.15)):
    placa(th, 0.70, L, W, 24 * rel(th), veta=VE)
placa(-92, 0.73, 0.26, 0.19, 34, forma="b", veta=VE)            # hombrera derecha
placa(-112, 0.67, 0.24, 0.17, 26, veta=VE)
placa(88, 0.72, 0.23, 0.17, 30, forma="b", veta=VE)              # hombrera izquierda

# Pecho y costados.
for th, L, W, tilt in ((-126, 0.26, 0.17, 20), (-96, 0.25, 0.16, 26), (-66, 0.21, 0.14, 22),
                       (-42, 0.19, 0.13, 18), (62, 0.21, 0.15, 20), (88, 0.24, 0.16, 26), (126, 0.26, 0.17, 20)):
    placa(th, 0.59, L, W, tilt * rel(th), veta=VE)
placa(-130, 0.69, 0.26, 0.12, 6, giro=6.0, forma="a", veta=VE)
placa(131, 0.69, 0.26, 0.12, 6, giro=-6.0, forma="a", veta=VE)

# Vientre (con dos huecos a la espalda).
for th in (-128, -100, -72, -44, -16, 16, 44, 72, 100, 128):
    ancho = 0.1 if abs(th) > 110 else rnd.uniform(0.12, 0.14)
    placa(th + rnd.uniform(-4, 4), 0.48, rnd.uniform(0.18, 0.24), ancho, rnd.uniform(16, 26) * rel(th), veta=VE)

# Faldón: flecos estrechos y más cortos, con huecos por donde se ven las patas de raíz (z ≈ 0,2).
for th in (-150, -110, -80, -50, 50, 80, 110, 150):
    placa(th + rnd.uniform(-3, 3), 0.37, rnd.uniform(0.15, 0.2), rnd.uniform(0.09, 0.11), rnd.uniform(12, 22) * rel(th), forma="a",
          veta=VE)

# Astillas alrededor del sello: salen de debajo de su borde hacia fuera (el sello «engastado en corteza rota»).
for ang, L, W in ((100, 0.13, 0.08), (140, 0.12, 0.08), (178, 0.11, 0.075), (215, 0.1, 0.07), (40, 0.12, 0.075),
                  (5, 0.12, 0.08), (-30, 0.1, 0.07), (72, 0.11, 0.07)):
    a = math.radians(ang)
    radial = S_U * math.cos(a) + S_V * math.sin(a)
    o = en_sello(0, 0) + radial * (SELLO_R * 0.97)
    p, n = pj.rayo(nucleo, o + Vector((0, -0.6, 0)), Vector((0, 1, 0)))
    z = p.z
    hueso = "Placas.Pecho.L" if p.x > SELLO_XZ[0] else "Placas.Pecho.R"
    if z < 0.52:
        hueso = "Placas.Vientre"
    placa_en(f"Astilla{len(PLACAS)}", p, n, radial, L, W, 5, hueso, giro=rnd.uniform(-6, 6), forma="a", grueso=0.026)

# ---------------------------------------------------------------- escultura por campos de distancia (OpenVDB)
# Copiado de Art/scripts/personaje_elio.py (escultura, unir_suave, c_elipsoide): volumen con grosor y cantos
# redondeados, reducido después.


def escultura(p, nombre, campo, caja, mat, huesos, tris, paso=0.004, mover=None):
    import openvdb
    ejes = [np.arange(a, b + paso, paso, dtype=np.float32) for a, b in zip(*caja)]
    D = campo(*np.meshgrid(*ejes, indexing="ij")).astype(np.float32)
    grid = openvdb.FloatGrid(0.05)
    grid.copyFromArray(np.ascontiguousarray(D))
    pts, tri, quad = grid.convertToPolygons(isovalue=0.0, adaptivity=0.0)
    origen = np.array([e[0] for e in ejes])
    me = bpy.data.meshes.new("_escultura")
    me.from_pydata((np.array(pts) * paso + origen).tolist(), [], np.array(tri).tolist() + np.array(quad).tolist())
    ob = bpy.data.objects.new("_escultura", me)
    bpy.context.scene.collection.objects.link(ob)
    total = sum(len(f.vertices) - 2 for f in me.polygons)
    mod = ob.modifiers.new("Reducir", "DECIMATE")
    mod.ratio = min(1.0, tris / max(1, total))
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m2 = ev.to_mesh()
    verts = [p.bm.verts.new((mover @ v.co) if mover is not None else v.co) for v in m2.vertices]
    caras = []
    for f in m2.polygons:
        try:
            caras.append(p.bm.faces.new([verts[i] for i in f.vertices]))
        except ValueError:
            pass
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    parte = p._parte(nombre, huesos)
    return p._cerrar(parte, verts, caras, mat)


def unir_suave(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def c_elipsoide(X, Y, Z, c, r, giro=None):
    x, y, z = X - c[0], Y - c[1], Z - c[2]
    if giro is not None:
        m = giro.transposed()
        x, y, z = (m[0][0] * x + m[0][1] * y + m[0][2] * z, m[1][0] * x + m[1][1] * y + m[1][2] * z,
                   m[2][0] * x + m[2][1] * y + m[2][2] * z)
    k0 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2)
    k1 = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def d_poligono_np(U, V, pts):
    """Distancia con signo (negativa dentro) a un polígono 2D, sobre arrays."""
    d = np.full(U.shape, 1e3, dtype=np.float32)
    dentro = np.zeros(U.shape, dtype=bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((U - x0) * dx + (V - y0) * dy) / max(dx * dx + dy * dy, 1e-12), 0.0, 1.0)
        d = np.minimum(d, np.hypot(U - x0 - dx * t, V - y0 - dy * t))
        if abs(y1 - y0) > 1e-12:
            cruza = ((y0 > V) != (y1 > V)) & (U < (x1 - x0) * (V - y0) / (y1 - y0) + x0)
            dentro ^= cruza
    return np.where(dentro, -d, d)


def cuna(nombre, raiz, punta_p, n2, contorno3d, hueso, grueso=0.04, bisel=0.007, tris=150, mat="Placa"):
    """Losa esculpida: el contorno (3D, aplanado en el plano de la losa) extruido con un grosor que se afila hacia la
    punta y una cresta en el centro; cantos redondeados (`bisel`). Caras: delante Placa/PlacaOscura, canto claro donde
    mira a la luz, reverso oscuro."""
    v = (raiz - punta_p)
    v = (v - n2 * v.dot(n2)).normalized()
    u = v.cross(n2).normalized()
    pts = [((q - raiz).dot(u), (q - raiz).dot(v)) for q in contorno3d]
    L = max(1e-3, -min(p_[1] for p_ in pts))
    hw = max(abs(p_[0]) for p_ in pts) or 0.05
    todos = contorno3d + [q + n2 * grueso for q in contorno3d] + [q - n2 * grueso for q in contorno3d]
    lo = [min(q[i] for q in todos) - 0.02 for i in range(3)]
    hi = [max(q[i] for q in todos) + 0.02 for i in range(3)]

    def campo(X, Y, Z):
        dX, dY, dZ = X - raiz.x, Y - raiz.y, Z - raiz.z
        U = dX * u.x + dY * u.y + dZ * u.z
        V = dX * v.x + dY * v.y + dZ * v.z
        W = dX * n2.x + dY * n2.y + dZ * n2.z
        d2 = d_poligono_np(U, V, pts)
        t = np.clip(1.0 + V / L, 0.12, 1.0)                     # 1 en la raíz → 0,12 en la punta
        h = grueso * 0.5 * t * (1.0 - 0.38 * np.clip(np.abs(U) / hw, 0, 1))   # cresta central
        ax = d2 + bisel
        ay = np.abs(W) - h + bisel
        return np.sqrt(np.maximum(ax, 0) ** 2 + np.maximum(ay, 0) ** 2) + np.minimum(np.maximum(ax, ay), 0) - bisel
    parte = escultura(pj, nombre, campo, (lo, hi), mat, [hueso], tris, paso=0.0045)
    luz = Vector((-0.45, -0.5, 0.74))
    for f in parte.caras():
        f.smooth = False
        f.normal_update()
        c = f.normal.dot(n2)
        if c > 0.55:
            f.material_index = pj._mat(mat)
        elif c < -0.45:
            f.material_index = pj._mat("PlacaCanto")
        else:
            f.material_index = pj._mat("PlacaFilo" if f.normal.dot(luz) > 0.0 else "PlacaCanto")
    return parte


def mata_musgo(nombre, contorno_img, vista, hueso, alto=0.04, radio=0.034, paso_m=0.026):
    """Mata de musgo con volumen: elipsoides aplastados apoyados en lo que hay delante, dentro del contorno calcado,
    unidos con suavidad (borde lobulado de 3–5 cm de grueso)."""
    pts = [hoja_a_mundo(ix, iy, vista) for ix, iy in contorno_img]
    fuera = Vector((0, -1, 0)) if vista == "F" else Vector((0, 1, 0))
    f2 = d_poligono_np
    xs = [p_[0] for p_ in pts]
    zs = [p_[1] for p_ in pts]
    centros = []
    x = min(xs)
    fila = 0
    while x <= max(xs):
        z = min(zs) + (paso_m * 0.5 if fila % 2 else 0.0)
        while z <= max(zs):
            if f2(np.array([x]), np.array([z]), pts)[0] < -0.004:
                q, nn = pj.rayo(superficies, Vector((x, 0, z)) + fuera * 1.0, -fuera)
                if q is not None:
                    centros.append((q, nn))
            z += paso_m
        x += paso_m * 0.87
        fila += 1
    if not centros:
        return None
    lo = [min(c[0][i] for c in centros) - 0.07 for i in range(3)]
    hi = [max(c[0][i] for c in centros) + 0.07 for i in range(3)]

    def campo(X, Y, Z):
        d = None
        for k, (q, nn) in enumerate(centros):
            g = nn.to_track_quat("Z", "Y").to_matrix()
            r = radio * (0.85 + 0.3 * ((k * 37) % 7) / 7)
            e = c_elipsoide(X, Y, Z, q + nn * alto * 0.15, (r, r, alto * 0.55), g)
            d = e if d is None else unir_suave(d, e, 0.012)
        return d
    return escultura(pj, nombre, campo, (lo, hi), "Musgo", [hueso], 150 + 4 * len(centros), paso=0.005)

# ---------------------------------------------------------------- losas principales, calcadas de la hoja
# Contornos leídos en una rejilla sobre la hoja (px de un recorte a 2×: frente desde (60, 300), espalda desde (790, 300)).
# Cada losa se proyecta, en la dirección de la vista, sobre un plano tangente al cuerpo en su centro; después se inclina
# hacia fuera desde la raíz (las que apuntan abajo) o desde la base (las de la cresta, que caen hacia delante como una
# capucha). El orden es el de apilado: cada una queda por encima de las anteriores, como plumas.

def hoja_a_mundo(ix, iy, vista):
    x = (60 if vista == "F" else 790) + ix / 2
    y = 300 + iy / 2
    X = (x - 232) / 460 if vista == "F" else (940 - x) / 460
    return X, (750 - y) / 460


LOSAS_FRENTE = [   # (nombre, contorno img, punta, inclinación, hueso)
    ("FlecoI", [(170, 600), (212, 590), (232, 662), (200, 762), (175, 692)], "abajo", 12, "Placas.Faldon.R"),
    ("FlecoC", [(300, 652), (342, 640), (352, 702), (330, 782), (310, 722)], "abajo", 10, "Placas.Faldon.R"),
    ("FlecoD", [(400, 600), (452, 590), (472, 662), (440, 742), (415, 692)], "abajo", 12, "Placas.Faldon.L"),
    ("PlumaBajaD", [(525, 520), (572, 500), (582, 585), (562, 625), (530, 600)], "abajo", 18, "Placas.Vientre"),
    ("Escudo", [(288, 520), (342, 500), (362, 562), (330, 682), (300, 652), (280, 582)], "abajo", 12, "Placas.Vientre"),
    ("Rombo", [(200, 522), (242, 500), (282, 560), (262, 640), (222, 622), (196, 562)], "abajo", 14, "Placas.Vientre"),
    ("BajaD", [(470, 440), (528, 428), (560, 500), (525, 565), (468, 535)], "abajo", 14, "Placas.Pecho.L"),
    ("PlumaD", [(560, 360), (602, 378), (606, 470), (585, 505), (560, 452)], "abajo", 22, "Placas.Hombro.L"),
    ("AltaI", [(232, 330), (272, 300), (287, 400), (262, 480), (222, 522), (205, 430)], "abajo", 12, "Placas.Pecho.R"),
    ("HombroI2", [(30, 335), (120, 302), (150, 342), (100, 422), (40, 432)], "abajo", 24, "Placas.Hombro.R"),
    ("HombroI", [(60, 252), (150, 222), (232, 252), (182, 312), (110, 332), (40, 335)], "abajo", 22, "Placas.Hombro.R"),
    ("Capucha", [(170, 200), (240, 180), (290, 250), (262, 300), (205, 330), (160, 280)], "abajo", 14, "Placas.Pecho.R"),
    ("HombroD", [(495, 270), (590, 255), (598, 292), (575, 360), (548, 420), (515, 435), (490, 395)], "arriba", 18, "Placas.Hombro.L"),
    ("CrestaD", [(410, 148), (498, 122), (518, 138), (538, 238), (500, 268), (450, 292), (420, 252)], "arriba", 20, "Head"),
    ("CrestaI", [(238, 112), (300, 96), (372, 74), (430, 40), (408, 128), (398, 210), (340, 262), (262, 268), (232, 185)], "arriba",
     18, "Head"),
]
LOSAS_ESPALDA = [
    ("FlecoEspI", [(130, 600), (175, 590), (190, 660), (165, 740), (140, 690)], "abajo", 10, "Placas.Cola"),
    ("FlecoEspD", [(400, 560), (450, 550), (470, 640), (440, 720), (410, 660)], "abajo", 10, "Placas.Cola"),
    ("EspBajaD", [(330, 452), (420, 422), (410, 522), (342, 612), (302, 602), (312, 522)], "abajo", 10, "Placas.Espalda"),
    ("EspCentral", [(300, 352), (378, 346), (352, 470), (302, 600), (205, 725), (242, 560), (272, 450)], "abajo", 6, "Placas.Espalda"),
    ("EspIzq", [(170, 182), (255, 200), (250, 300), (200, 420), (135, 522), (130, 400), (140, 282)], "abajo", 10, "Placas.Espalda"),
    ("EspHombroI", [(60, 150), (140, 175), (150, 280), (100, 380), (40, 380), (50, 250)], "abajo", 20, "Placas.Hombro.L"),
    ("EspHombroD", [(440, 242), (522, 262), (562, 322), (610, 412), (562, 382), (502, 342), (462, 292)], "abajo", 20, "Placas.Hombro.R"),
    ("EspDer", [(342, 142), (420, 192), (462, 252), (466, 412), (432, 382), (382, 332), (356, 252)], "abajo", 12, "Placas.Espalda"),
    ("EspCentro", [(255, 192), (345, 142), (372, 250), (355, 332), (300, 345), (262, 262)], "abajo", 12, "Placas.Espalda"),
]


def losa_malla_3d(nombre, P, n2, grueso, mat, hueso, i_punta, raiz, profundidad, cresta=0.016, chaf=0.007):
    """Losa facetada a partir de un contorno en 3D (pegado al cuerpo): canto, bisel, cresta de la raíz a la punta."""
    g = grueso / 2
    C = sum(P, Vector()) / len(P)
    ring_b = [pj.bm.verts.new(q - n2 * g) for q in P]
    ring_e = [pj.bm.verts.new(q + n2 * (g - chaf)) for q in P]
    ring_f = []
    for q in P:
        d = (q - C).length or 1.0
        k = max(0.4, 1.0 - chaf * 1.6 / d)
        ring_f.append(pj.bm.verts.new(C + (q - C) * k + n2 * g))
    tip = P[i_punta]
    R_a = pj.bm.verts.new(profundidad(raiz.lerp(tip, 0.1)) + n2 * (g + cresta * 0.7))
    R_b = pj.bm.verts.new(profundidad(raiz.lerp(tip, 0.74)) + n2 * (g + cresta))
    n = len(P)
    caras, cantos, filos = [], [], []
    for i in range(n):
        j = (i + 1) % n
        fa = pj.bm.faces.new((ring_b[i], ring_b[j], ring_e[j], ring_e[i]))
        fb = pj.bm.faces.new((ring_e[i], ring_e[j], ring_f[j], ring_f[i]))
        caras += [fa, fb]
        cantos.append(fa)
        filos.append(fb)
    eje = (tip - raiz)
    medio = 0.42 * eje.length_squared

    def cual(i):
        return R_a if (P[i] - raiz).dot(eje) < medio else R_b
    for i in range(n):
        j = (i + 1) % n
        ri, rj = cual(i), cual(j)
        caras.append(pj.bm.faces.new((ring_f[i], ring_f[j], ri) if ri is rj else (ring_f[i], ring_f[j], rj, ri)))
    reverso = pj.bm.faces.new(list(reversed(ring_b)))
    caras.append(reverso)
    parte = pj._parte(nombre, [hueso])
    pj._cerrar(parte, ring_b + ring_e + ring_f + [R_a, R_b], caras, mat, liso=False)
    luz = Vector((-0.45, -0.5, 0.74))
    for f in cantos + [reverso]:
        f.material_index = pj._mat("PlacaCanto")
    for f in filos:
        f.normal_update()
        f.material_index = pj._mat("PlacaFilo" if f.normal.dot(luz) > 0.25 else mat)
    return parte


def losa_calcada(nombre, contorno_img, vista, punta, tilt, hueso, capa, grueso=0.034, base=0.03, paso=0.0045):
    """Losa calcada de la hoja: cada vértice del contorno se apoya en el cuerpo con un rayo en la dirección de la vista
    (sigue su curva), se separa `base + capa·paso` y se abre `tilt` grados desde la raíz."""
    pts = [hoja_a_mundo(ix, iy, vista) for ix, iy in contorno_img]
    fuera = Vector((0, -1, 0)) if vista == "F" else Vector((0, 1, 0))
    sep = base + capa * paso

    def prof_y(X, Z):
        zc = min(max(Z, 0.2), 0.84)
        q, _n = pj.rayo(nucleo, Vector((X, 0, zc)) + fuera * 1.0, -fuera)
        if q is None:
            cx_, cy_ = eje_nucleo(zc)
            q, _n = pj.rayo(nucleo, Vector((X, cy_, zc)) + fuera * 1.0 + Vector((0, 0, 0)), Vector((cx_ - X, 0, 0)).normalized()
                            if abs(cx_ - X) > 1e-4 else -fuera)
            if q is None:
                return cy_
        return q.y

    def profundidad(q):
        return Vector((q.x, prof_y(q.x, q.z), q.z)) + fuera * sep
    P = [profundidad(Vector((X, 0, Z))) for X, Z in pts]
    zs = [q.z for q in P]
    ref = max(zs) if punta == "abajo" else min(zs)
    k = math.tan(math.radians(tilt))
    # Se abre hacia fuera del cuerpo (los costados hacia el lado, como plumas), no hacia la cámara.
    cx_m = sum(p_[0] for p_ in pts) / len(pts)
    cz_m = sum(p_[1] for p_ in pts) / len(pts)
    ex, ey = eje_nucleo(min(max(cz_m, 0.2), 0.84))
    radial = Vector((cx_m - ex, 0.0, 0.0)) + fuera * 0.12
    dir_ab = (radial.normalized() * 0.6 + fuera * 0.4).normalized()
    flare = lambda q: q + dir_ab * k * abs(q.z - ref)  # noqa: E731
    P = [flare(q) for q in P]
    i_punta = min(range(len(P)), key=lambda i: P[i].z) if punta == "abajo" else max(range(len(P)), key=lambda i: P[i].z)
    lejos = sorted(range(len(P)), key=lambda i: -(P[i] - P[i_punta]).length)[:2]
    raiz = (P[lejos[0]] + P[lejos[1]]) / 2
    n2 = Vector()
    for a_, b_ in zip(P, P[1:] + P[:1]):
        n2 += Vector(((a_.y - b_.y) * (a_.z + b_.z), (a_.z - b_.z) * (a_.x + b_.x), (a_.x - b_.x) * (a_.y + b_.y)))
    n2.normalize()
    if n2.dot(fuera) < 0:
        n2 = -n2
    mat = "PlacaOscura" if capa % 3 == 1 else "Placa"
    parte = cuna(f"Losa{nombre}", raiz, P[i_punta], n2, P, hueso, grueso=0.044, mat=mat)
    L = (raiz - P[i_punta]).length
    v2 = (raiz - P[i_punta]).normalized()
    u = v2.cross(n2).normalized()
    PLACAS.append((parte, hueso, (raiz + P[i_punta]) / 2, n2, u, v2, L))
    CALCADAS.add(parte.nombre)
    return parte


CALCADAS = set()

for i, (nombre, cont, punta, tilt, hueso) in enumerate(LOSAS_FRENTE):
    losa_calcada(nombre, cont, "F", punta, tilt, hueso, i)
for i, (nombre, cont, punta, tilt, hueso) in enumerate(LOSAS_ESPALDA):
    losa_calcada(nombre, cont, "B", punta, tilt, hueso, i)

# Ninguna placa por delante del sello: las que lo taparían se acortan hacia su raíz (en la hoja el sello queda
# delante, engastado en la corteza, y como mucho una placa pisa un poco su borde).


def recortar_contra_sello(margen=0.92):
    recortadas = []
    for (parte, hueso, c, n2, u, v2, L) in PLACAS:
        verts = [v for v in parte.verts if v.is_valid]
        raiz = c + v2 * L * 0.5
        if parte.nombre in CALCADAS:
            # Las calcadas no se acortan: lo que caería delante del sello se mete detrás de él.
            for v in verts:
                d = v.co - S_C
                r = (d - S_N * d.dot(S_N)).length
                if r < SELLO_R * 1.6:
                    # Cerca del sello, la losa baja por detrás de su cara trasera (el sello sobresale, engastado).
                    limite = -0.006 + 0.03 * suave(SELLO_R * 1.0, SELLO_R * 1.6, r)
                    if d.dot(S_N) > limite:
                        v.co -= S_N * (d.dot(S_N) - limite)
            continue

        def delante(vs):
            for v in vs:
                d = v - S_C
                if d.dot(S_N) > -0.002 and (d - S_N * d.dot(S_N)).length < SELLO_R * margen:
                    return True
            return False
        if not delante([v.co for v in verts]):
            continue
        originales = [v.co.copy() for v in verts]
        f = 1.0
        while f > 0.2:
            f -= 0.05
            nuevos = [o + v2 * ((o - raiz).dot(-v2)) * (1.0 - f) for o in originales]
            if not delante(nuevos):
                break
        for v, q in zip(verts, nuevos):
            v.co = q
        recortadas.append((parte.nombre, round(f, 2)))
    print(f"[placas] recortadas contra el sello: {recortadas}")


recortar_contra_sello()

# Vetas: rayas oscuras a lo largo de las losas (dos por losa en las que llevan `veta`).
for k, (parte, hueso, raiz, u, v2, n2, L, W) in enumerate(LINEAS_VETA):
    for lado, x0 in enumerate((-0.16, 0.14)):
        x = W * (x0 + rnd.uniform(-0.04, 0.04))
        y0, y1 = -L * rnd.uniform(0.08, 0.16), -L * rnd.uniform(0.5, 0.72)
        dx = W * rnd.uniform(-0.05, 0.05)
        pj.trazo(f"Veta{k}_{lado}", parte, [(x, y0), (x + dx, (y0 + y1) / 2), (x + dx * 1.6, y1)], [0.0034, 0.003, 0.0],
                 "PlacaLinea", [hueso], raiz, derecha=u, hacia=-n2, separacion=0.0012, pasos=1)

# ---------------------------------------------------------------- raíces: brazos y patas trenzados


def marco_transportado(P):
    n = len(P)
    T = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
    N = []
    ref = T[0].orthogonal().normalized()
    for t in T:
        ref = (ref - t * ref.dot(t)).normalized()
        N.append(ref.copy())
    B = [t.cross(nn) for t, nn in zip(T, N)]
    return T, N, B


def remuestrear(puntos, n):
    C = curva([Vector(p) for p in puntos], pasos=8)
    L = [0.0]
    for a, b in zip(C, C[1:]):
        L.append(L[-1] + (b - a).length)
    out = []
    for k in range(n):
        s = L[-1] * k / (n - 1)
        for i in range(len(C) - 1):
            if L[i + 1] >= s:
                t = (s - L[i]) / max(L[i + 1] - L[i], 1e-9)
                out.append(C[i].lerp(C[i + 1], t))
                break
        else:
            out.append(C[-1].copy())
    return out


def trenza(nombre, eje, radio_giro, radio_hebra, hebras, vueltas, huesos, seg=7, muestras=14, fase=0.0, alma=None,
           mats=("Raiz",), ref=None, destinos=None, desde=0.72):
    """Raíces trenzadas: `hebras` tubos en hélice alrededor del eje (radio_giro(s), radio_hebra(s), s de 0 a 1).
    `ref` orienta la fase de la hélice. Con `destinos`, cada hebra se abre al final hasta uno de esos puntos (la raíz
    de su garra), el que le queda más cerca. Devuelve {"partes", "finales": [(punto, tangente) por destino]}."""
    P = remuestrear(eje, muestras)
    T, N, B = marco_transportado(P)
    if ref is not None:
        r = Vector(ref)
        r = (r - T[0] * r.dot(T[0])).normalized()
        fase += math.atan2(r.dot(B[0]), r.dot(N[0]))
    S = [k / (muestras - 1) for k in range(muestras)]
    hilos = []
    for k in range(hebras):
        pts = []
        for i, s in enumerate(S):
            phi = 2 * math.pi * (vueltas * s + k / hebras) + fase
            pts.append(P[i] + (N[i] * math.cos(phi) + B[i] * math.sin(phi)) * radio_giro(s))
        hilos.append(pts)
    finales = []
    if destinos:
        i0 = min(range(muestras), key=lambda i: abs(S[i] - desde))
        mejor = min(itertools.permutations(range(len(destinos)), hebras),
                    key=lambda perm: sum((hilos[k][i0] - Vector(destinos[perm[k]])).length for k in range(hebras)))
        finales = [None] * len(destinos)
        for k in range(hebras):
            dest = Vector(destinos[mejor[k]])
            hilos[k] = [p.lerp(dest, suave(desde, 1.0, s)) for p, s in zip(hilos[k], S)]
            finales[mejor[k]] = (dest, (hilos[k][-1] - hilos[k][-3]).normalized())
    partes = []
    for k, pts in enumerate(hilos):
        partes.append(pj.tubo(f"{nombre}{k}", pts, [radio_hebra(s) for s in S], mats[k % len(mats)], huesos, seg=seg,
                              pasos=1, tapas=("plana", "plana")))
    if alma:
        partes.append(pj.tubo(f"{nombre}Alma", P, [alma(s) for s in S], "RaizOscura", huesos, seg=6, pasos=1,
                              tapas=("plana", "plana")))
    return {"partes": partes, "finales": finales, "hilos": hilos, "eje": P, "radios": [radio_hebra(s) for s in S]}


def espina(nombre, base, punta, r, huesos, curva_=None, clara=0.68):
    base, punta = Vector(base), Vector(punta)
    if huesos[0].startswith("Rama"):
        base, punta = base + OFF_RAMAS, punta + OFF_RAMAS
    mid = base.lerp(punta, 0.5) + (Vector(curva_) if curva_ else Vector())
    t = pj.tubo(nombre, [base, mid, punta], [r, r * 0.62, 0.0], "Rama", huesos, seg=6, pasos=2, tapas=("plana", "punta"))
    d = (punta - base).normalized()
    largo = (punta - base).length
    if clara:
        pj.pintar(t, "Astilla", lambda q: (base - q).dot(d) + largo * clara)
    return t


def junta(parte, t, ancho=0.0016):
    """Surco oscuro alrededor de una garra a la fracción t de su largo (la junta de la uña, como en la hoja)."""
    C = parte.curva
    L = [0.0]
    for a, b in zip(C, C[1:]):
        L.append(L[-1] + (b - a).length)
    objetivo = L[-1] * t
    i = max(1, min(len(C) - 2, next((k for k, x in enumerate(L) if x >= objetivo), len(C) - 2)))
    p, tg = C[i], (C[i + 1] - C[i - 1]).normalized()
    pj.pintar(parte, "RaizOscura", lambda q: abs((q - p).dot(tg)) - ancho)


def garra(nombre, puntos, radios, huesos, seg=7, mat="Garra", pasos=3):
    """Garra en gancho: tubo por los puntos que acaba en punta (radio 0). El primer tramo va metido en la raíz."""
    return pj.tubo(nombre, [Vector(p) for p in puntos], radios, mat, huesos, seg=seg, pasos=pasos,
                   tapas=("plana", "punta"))


def gancho(base, d0, giro_hacia, largo, curva_g, n=6):
    """Puntos de una garra en gancho: sale de `base` en la dirección d0 y se curva `curva_g` grados hacia `giro_hacia`
    a lo largo de `largo` metros (arco)."""
    d0 = Vector(d0).normalized()
    g = Vector(giro_hacia)
    g = (g - d0 * g.dot(d0)).normalized()
    pts = [Vector(base)]
    paso = largo / (n - 1)
    for k in range(1, n):
        th = math.radians(curva_g) * (k - 0.5) / (n - 1)
        pts.append(pts[-1] + (d0 * math.cos(th) + g * math.sin(th)) * paso)
    return pts


def radios_garra(n, r0, panza=1.08):
    """Garra gruesa que engorda un poco antes de afilarse (como las de la hoja) y acaba en punta."""
    out = []
    for k in range(n):
        t = k / (n - 1)
        out.append(r0 * (1.0 + (panza - 1.0) * math.sin(math.pi * min(t * 1.6, 1.0))) * (1 - t ** 1.7))
    out[-1] = 0.0
    return out


# ---- brazo derecho: grande, de tres raíces gruesas que se cruzan en X; cada raíz acaba en una garra en gancho.
# Medidas de la hoja (frente): la garra de fuera nace en X −0,417 z 0,21, se abre y baja hasta X −0,374 z 0; la del
# centro, de X −0,33 z 0,2 a X −0,272 z 0; la de dentro, de X −0,243 z 0,17 se abre hasta X −0,2 y vuelve a X −0,233
# z 0,03. En tres cuartos van hacia delante y la punta vuelve hacia atrás.
BR = ["RightShoulder", "RightArm", "RightForeArm", "RightHand"]
RAICES_R = [(-0.405, -0.05, 0.225), (-0.33, -0.07, 0.215), (-0.258, -0.06, 0.215)]
brazo_r = trenza("BrazoR", [(-0.19, 0.02, 0.655), (-0.27, 0.015, 0.59), (-0.33, 0.0, 0.5), (-0.36, -0.02, 0.4),
                            (-0.345, -0.04, 0.3), (-0.335, -0.055, 0.225)],
                 lambda s: 0.043 + 0.026 * campana(s, 0.68, 0.25), lambda s: 0.046 + 0.016 * campana(s, 0.66, 0.22) - 0.008 * suave(0.9, 1.0, s),
                 3, 1.15, BR, seg=7, muestras=14, alma=lambda s: 0.034 + 0.012 * suave(0.45, 0.8, s), ref=(0, -1, 0),
                 destinos=RAICES_R, desde=0.86)
# Veta: una raya oscura a lo largo de cada raíz, por su cara de fuera (se lee el trenzado).
for k, hilo in enumerate(brazo_r["hilos"]):
    vp = []
    for c, e, r in zip(hilo, brazo_r["eje"], brazo_r["radios"]):
        d = (c - e)
        d = d.normalized() if d.length > 1e-5 else Vector((-1, 0, 0))
        vp.append(c + d * r * 0.93)
    pj.tubo(f"VetaBrazoR{k}", vp[1:-2], [0.0048] * (len(vp) - 3), "RaizOscura", BR, seg=4, pasos=1, tapas=("plana", "plana"))
GARRAS_R = (   # (dirección de salida, hacia dónde se curva, largo, grados)
    ((-0.5, -0.45, -0.74), (0.75, 0.55, -0.2), 0.27, 100),
    ((0.1, -0.55, -0.83), (0.25, 0.95, 0.0), 0.25, 82),
    ((0.65, -0.4, -0.65), (-0.8, 0.5, -0.3), 0.23, 120),
)
for i, ((d0, hacia, largo, curva_g), (raiz, tang)) in enumerate(zip(GARRAS_R, brazo_r["finales"])):
    d = (tang * 0.5 + Vector(d0).normalized()).normalized()
    pts = [raiz - tang * 0.02] + gancho(raiz, d, hacia, largo, curva_g)
    g = garra(f"GarraR{i}", pts, [0.047] + radios_garra(len(pts) - 1, 0.046, 1.12), ["Garras.R"], seg=8, pasos=2)
    junta(g, 0.42)
espina("EspinaBrazoR", (-0.415, 0.0, 0.29), (-0.478, 0.005, 0.375), 0.025, ["RightForeArm"], curva_=(-0.006, 0.0, -0.006))
espina("EspinaHombroR", (-0.33, 0.05, 0.55), (-0.4, 0.1, 0.6), 0.018, ["RightArm"])

# ---- brazo izquierdo: corto y fino, dos púas en el antebrazo, dos garras en gancho y una pequeña en medio
# (hoja: la de dentro de X 0,246 z 0,23 a la punta en X 0,235 z 0,15; la de fuera de X 0,3 z 0,22, se abre a 0,311 y
# vuelve a X 0,267 z 0,115; la pequeña acaba en X 0,274 z 0,137).
BL = ["LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand"]
RAICES_L = [(0.25, -0.035, 0.24), (0.276, -0.045, 0.235), (0.3, -0.035, 0.238)]
brazo_l = trenza("BrazoL", [(0.17, 0.02, 0.62), (0.235, 0.012, 0.55), (0.27, 0.0, 0.45), (0.282, -0.02, 0.35),
                            (0.276, -0.035, 0.24)],
                 lambda s: 0.027, lambda s: 0.021 - 0.003 * suave(0.88, 1.0, s), 3, -1.3, BL, seg=6, muestras=14,
                 ref=(0, -1, 0), destinos=RAICES_L, desde=0.86)
pj.forma("ManoL", (0.276, -0.035, 0.252), (0.031, 0.026, 0.024), "Raiz", ["LeftHand", "LeftForeArm"], seg=10, anillos=6,
         deformar=nudoso(0.12, 2.4, 2))
GARRAS_L = (
    ((-0.75, -0.25, -0.62), (0.85, 0.2, -0.45), 0.11, 110, 0.021),
    ((0.05, -0.5, -0.86), (0.0, 0.9, 0.0), 0.08, 40, 0.014),
    ((0.75, -0.25, -0.62), (-0.85, 0.2, -0.45), 0.135, 115, 0.022),
)
for i, ((d0, hacia, largo, curva_g, r), (raiz, tang)) in enumerate(zip(GARRAS_L, brazo_l["finales"])):
    d = (tang * 0.5 + Vector(d0).normalized()).normalized()
    pts = [raiz - tang * 0.015] + gancho(raiz, d, hacia, largo, curva_g, n=5)
    garra(f"GarraL{i}", pts, [r] + radios_garra(len(pts) - 1, r), ["Garras.L"], seg=6, pasos=2)
espina("EspinaCodoL", (0.275, 0.0, 0.365), (0.335, 0.0, 0.41), 0.021, ["LeftForeArm", "LeftArm"], clara=0.0)
espina("EspinaAnteL", (0.29, -0.005, 0.31), (0.348, -0.01, 0.302), 0.017, ["LeftForeArm"], clara=0.0)

# ---- patas: tres raíces cruzadas y pies de cuatro dedos gruesos en abanico (0,21 m) con la uña clavada en el suelo
for sx in (1, -1):
    lado = "Left" if sx > 0 else "Right"
    trenza(f"Pierna{lado}", [(sx * 0.105, 0.01, 0.33), (sx * 0.112, -0.015, 0.22), (sx * 0.11, -0.02, 0.14),
                             (sx * 0.105, -0.02, 0.07)],
           lambda s: 0.036, lambda s: 0.029, 3, 1.0 * sx, [f"{lado}UpLeg", f"{lado}Leg", "Hips"], seg=6,
           muestras=10, ref=(0, -1, 0))
    c = Vector((sx * 0.105, -0.02, 0.055))
    pj.forma(f"Pie{lado}", c, (0.044, 0.04, 0.033), "Raiz", [f"{lado}Foot"], seg=10, anillos=6,
             deformar=nudoso(0.12, 2.5, 3 + sx))
    for k, (ang, L) in enumerate(((-64, 0.15), (-22, 0.165), (22, 0.165), (64, 0.15))):
        a = math.radians(ang * sx)
        d = Vector((math.sin(a), -math.cos(a), 0.0))
        pts = gancho(c + d * 0.028 + Vector((0, 0, -0.008)), d + Vector((0, 0, -0.05)), Vector((0, 0, -1)), L * 0.92, 42, n=5)
        garra(f"Dedo{lado}{k}", pts, radios_garra(len(pts), 0.0285, 1.12),
              [f"{lado}ToeBase" if abs(ang) < 40 else f"{lado}Foot"], seg=5, mat="Raiz", pasos=2)
    d = Vector((sx * 0.3, 1.0, 0.0)).normalized()
    pts = gancho(c + d * 0.02, d + Vector((0, 0, 0.2)), Vector((0, 0, -1)), 0.075, 80, n=4)
    garra(f"Talon{lado}", pts, radios_garra(len(pts), 0.02), [f"{lado}Foot"], seg=5, mat="Raiz", pasos=2)

# ---------------------------------------------------------------- ramas rotas


OFF_RAMAS = Vector((0.0, -0.045, 0.0))   # la cúpula encorvada lleva las ramas hacia delante


def rama(nombre, puntos, radios, huesos, plana=True, seg=8, corte=(0.0, 0.0)):
    """Rama: tubo; con `plana`, acaba en un corte (inclinado `corte` = (pendiente en x, en y)) de madera clara;
    si no, en una punta astillada clara."""
    P = [Vector(p) + OFF_RAMAS for p in puntos]
    t = pj.tubo(nombre, P, radios, "Rama", huesos, seg=seg, pasos=2, tapas=("plana", "plana" if plana else "punta"))
    d = (P[-1] - P[-2]).normalized()
    if plana:
        fin = P[-1]
        for v in t.verts:
            if v.is_valid and (v.co - fin).dot(d) > -0.004:
                v.co.z += corte[0] * (v.co.x - fin.x) + corte[1] * (v.co.y - fin.y)
        nc = Vector((-corte[0], -corte[1], 1.0)).normalized()
        pj.pintar(t, "Astilla", lambda q: -((q - fin).dot(nc) + 0.006))
        for f in t.caras():
            if f.material_index == pj._mat("Astilla"):
                f.smooth = False
    else:
        pj.pintar(t, "Astilla", lambda q: (P[-1] - q).dot(d) - 0.03)
    return t


# Rama mayor del hombro derecho (hoja: tronco de 0,09 m casi vertical que se inclina hacia fuera, de X −0,22 a z 0,8 a
# X −0,285 a z 1,09; corte inclinado, más alto por fuera, con una raja).
rama("RamaMayor", [(-0.16, 0.06, 0.6), (-0.215, 0.05, 0.8), (-0.235, 0.035, 0.92), (-0.285, 0.025, 1.06)],
     [0.075, 0.06, 0.046, 0.038], ["Rama"], corte=(0.55, 0.0), seg=10)
rama("RamaPunta2", [(-0.24, 0.035, 0.93), (-0.215, 0.03, 1.0), (-0.205, 0.028, 1.05)], [0.03, 0.026, 0.024], ["Rama"], seg=8,
     corte=(-0.5, 0.0))
espina("AstillaRama0", (-0.27, 0.03, 1.068), (-0.264, 0.03, 1.104), 0.014, ["Rama"], clara=0.95)
espina("AstillaRama1", (-0.298, 0.02, 1.05), (-0.305, 0.02, 1.08), 0.012, ["Rama"], clara=0.95)
espina("AstillaRama2", (-0.284, 0.045, 1.06), (-0.286, 0.05, 1.088), 0.011, ["Rama"], clara=0.95)
# Horquilla hacia +X: de la mitad del tronco sube a la derecha de la imagen y se abre en dos puntas rotas.
rama("RamaHorquilla", [(-0.235, 0.04, 0.87), (-0.17, 0.035, 0.945), (-0.12, 0.03, 0.995), (-0.086, 0.025, 1.04)],
     [0.03, 0.026, 0.02, 0.0], ["Rama"], plana=False, seg=7)
rama("RamaHorquilla2", [(-0.158, 0.035, 0.955), (-0.135, 0.032, 0.962), (-0.115, 0.03, 0.97)], [0.016, 0.012, 0.0],
     ["Rama"], plana=False, seg=5)
# Ramita hacia fuera (−X) con la punta partida, desde abajo del tronco.
rama("RamitaFuera", [(-0.24, 0.045, 0.79), (-0.3, 0.045, 0.845), (-0.378, 0.04, 0.905)], [0.03, 0.024, 0.0], ["Rama"],
     plana=False, seg=7)
espina("RamitaFueraPunta", (-0.35, 0.042, 0.88), (-0.383, 0.04, 0.88), 0.008, ["Rama"], clara=0.8)
# Tocón roto junto a la base (corte plano claro) y una ramita hacia atrás (se ve de espaldas).
rama("TocónRama", [(-0.14, 0.03, 0.8), (-0.11, 0.028, 0.86), (-0.09, 0.025, 0.9)], [0.036, 0.033, 0.03], ["Rama"],
     seg=7, corte=(-0.5, 0.0))
rama("RamitaAtras", [(-0.2, 0.06, 0.8), (-0.24, 0.13, 0.86), (-0.27, 0.18, 0.92)], [0.022, 0.016, 0.0], ["Rama"],
     plana=False, seg=6)
# Tocón del hombro izquierdo (X +0,22, z 0,92), corte claro.
rama("RamaHombroL", [(0.15, 0.03, 0.74), (0.18, 0.02, 0.84), (0.21, 0.012, 0.925)], [0.038, 0.032, 0.0], ["Rama2"], seg=7,
     plana=False)

# ---------------------------------------------------------------- musgo (solo donde lo pone la hoja)
# Hombro derecho: desde la base de la rama hacia delante y hacia el centro (frente: X −0,37…−0,07, z 0,70–0,86);
# franja por lo alto de la espalda (espalda: X +0,2…−0,05, z 0,66–0,82); manchas en placas bajas: delante a la
# derecha (X −0,18…−0,09, z 0,24–0,33), delante a la izquierda (X +0,1…+0,15, z 0,33–0,41) y detrás a la derecha.


# Matas blandas de poco relieve, calcadas de la hoja en la dirección de cada vista (se apoyan en lo primero que hay
# delante: losas, rama o núcleo) y una por arriba sobre el hombro derecho (lo que ve la cámara ISO).
MUSGO_FRENTE = [(80, 300), (100, 262), (128, 232), (150, 205), (170, 170), (205, 160), (228, 140), (262, 118), (292, 112),
                (310, 130), (296, 158), (272, 170), (262, 200), (246, 230), (236, 262), (222, 300), (205, 262), (188, 240),
                (170, 262), (150, 292), (128, 280), (108, 300)]
MUSGO_ESPALDA = [(60, 260), (90, 225), (130, 205), (170, 180), (215, 160), (260, 148), (300, 135), (345, 140), (372, 165),
                 (390, 205), (410, 240), (440, 250), (470, 248), (510, 262), (548, 290), (520, 305), (480, 290), (445, 282),
                 (420, 268), (395, 262), (372, 240), (352, 225), (330, 215), (300, 205), (270, 210), (240, 222), (205, 232),
                 (170, 245), (135, 262), (100, 282)]
MANCHAS = (("F", [(160, 600), (185, 590), (205, 605), (200, 635), (175, 640), (158, 625)], "Placas.Faldon.R"),
           ("F", [(440, 610), (465, 600), (482, 618), (475, 645), (450, 648)], "Placas.Faldon.L"),
           ("B", [(390, 590), (420, 580), (450, 600), (445, 635), (410, 640), (388, 620)], "Placas.Cola"))
superficies = [p for (p, *_r) in PLACAS] + [nucleo]


def dentar(contorno, salida=5.0):
    """Borde de hojitas: entre cada dos vértices, una punta hacia fuera (px de la rejilla)."""
    cx = sum(p[0] for p in contorno) / len(contorno)
    cy = sum(p[1] for p in contorno) / len(contorno)
    out = []
    for a, b in zip(contorno, contorno[1:] + contorno[:1]):
        out.append(a)
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        d = math.hypot(mx - cx, my - cy) or 1.0
        out.append((mx + (mx - cx) / d * salida, my + (my - cy) / d * salida))
    return out


def musgo_calcado(nombre, contorno_img, vista, hueso, grueso=0.007, escalas=(1.0, 0.8, 0.55, 0.3, 0.1)):
    pts = [hoja_a_mundo(ix, iy, vista) for ix, iy in dentar(contorno_img)]
    if vista == "F":
        cont, der, hac = [(X, Z) for X, Z in pts], (1, 0, 0), (0, 1, 0)
    else:
        cont, der, hac = [(-X, Z) for X, Z in pts], (-1, 0, 0), (0, -1, 0)
    m = pj.calco(nombre, superficies, cont, "Musgo", [hueso], Vector((0, 0, 0)), derecha=der, hacia=hac, separacion=0.004,
                 escalas=escalas)
    abombar(m, Vector(hac), 0.011)
    pj.engrosar(m, grueso)
    return m


def abombar(parte, hacia, alto):
    """Levanta el centro de una mata (cúpula suave): más cuanto más lejos del borde."""
    vs = [v for v in parte.verts if v.is_valid]
    c = sum((v.co for v in vs), Vector()) / len(vs)
    h = hacia.normalized()
    plano = lambda q: (q - c) - h * (q - c).dot(h)  # noqa: E731
    dmax = max(plano(v.co).length for v in vs) or 1.0
    for v in vs:
        t = 1.0 - min(1.0, plano(v.co).length / dmax)
        v.co -= h * alto * (1.0 - (1.0 - t) ** 2)


mata_musgo("MusgoFrente", MUSGO_FRENTE, "F", "Placas.Hombro.R")
mata_musgo("MusgoEspalda", MUSGO_ESPALDA, "B", "Placas.Espalda", alto=0.035)
for i, (vista, cont, hueso) in enumerate(MANCHAS):
    mata_musgo(f"MusgoMancha{i}", cont, vista, hueso, alto=0.014, radio=0.026, paso_m=0.02)
# Por arriba: mata lobulada sobre el hombro derecho (desde la base de la rama hacia el centro).
_cont = [(0.15 * (1 + 0.1 * math.sin(5 * a_)) * math.cos(a_), 0.11 * (1 + 0.1 * math.sin(5 * a_ + 1)) * math.sin(a_))
         for a_ in [2 * math.pi * k / 20 for k in range(20)]]
_m = pj.calco("MusgoArriba", superficies, _cont, "Musgo", ["Placas.Hombro.R"], Vector((-0.16, -0.06, 1.2)), derecha=(1, 0, 0),
              hacia=(0, 0, -1), separacion=0.005, escalas=(1.0, 0.7, 0.4, 0.15))
pj.engrosar(_m, 0.007)

# ---------------------------------------------------------------- grietas luminosas en la corteza
# La grieta del sello sigue por la corteza: arriba, larga y brillante; abajo, hacia la izquierda de la imagen.
FRENTE = Vector((0, 1, 0))
DETRAS = Vector((0, -1, 0))
caras_pecho = [p for (p, h, *_r) in PLACAS if h in ("Placas.Pecho.L", "Placas.Pecho.R", "Head", "Placas.Vientre")]


def sello_uv(u, v):
    """Punto (X, Z) de la imagen de frente para un punto (u, v) del sello en metros."""
    p = en_sello(u, v)
    return (p.x, p.z)


# Medida en la hoja (en R desde el centro): entra arriba a ~81°, pasa justo a la derecha del disco central y sale abajo
# a ~244°.
GRIETA_SELLO = [(0.15, 0.98), (0.1, 0.64), (0.22, 0.34), (0.25, 0.02), (0.05, -0.4), (-0.2, -0.64), (-0.44, -0.92)]


def grieta(nombre, sobre_, linea, anchos, huesos, hacia=FRENTE, derecha=(1, 0, 0), borde=2.3):
    """Grieta luminosa: fisura oscura (Hueco) y, encima, la luz más estrecha; polilínea sin suavizar (quebrada)."""
    pj.trazo(f"{nombre}Borde", sobre_, linea, [w * borde for w in anchos], "Hueco", huesos, Vector((0, 0, 0)),
             derecha=derecha, hacia=hacia, separacion=0.0032, pasos=1)
    pj.trazo(nombre, sobre_, linea, anchos, "Grieta", huesos, Vector((0, 0, 0)), derecha=derecha, hacia=hacia,
             separacion=0.0046, pasos=1)


g0 = sello_uv(GRIETA_SELLO[0][0] * SELLO_R, GRIETA_SELLO[0][1] * SELLO_R)
grieta("GrietaArriba", caras_pecho + [nucleo], [(g0[0], g0[1] - 0.008), (g0[0] - 0.006, g0[1] + 0.022),
                                             (g0[0] + 0.006, g0[1] + 0.045), (g0[0] + 0.001, g0[1] + 0.068),
                                             (g0[0] + 0.012, g0[1] + 0.094), (g0[0] + 0.006, g0[1] + 0.118),
                                             (g0[0] + 0.012, g0[1] + 0.14)],
       [0.011, 0.012, 0.011, 0.009, 0.008, 0.006, 0.0], ["Placas.Pecho.L"])
g1 = sello_uv(GRIETA_SELLO[-1][0] * SELLO_R, GRIETA_SELLO[-1][1] * SELLO_R)
grieta("GrietaAbajo", caras_pecho + [nucleo], [(g1[0] + 0.002, g1[1] + 0.008), (g1[0] - 0.007, g1[1] - 0.026),
                                            (g1[0] - 0.01, g1[1] - 0.05), (g1[0] - 0.022, g1[1] - 0.082)],
       [0.009, 0.008, 0.006, 0.0], ["Placas.Vientre"])
g2 = sello_uv(-SELLO_R * 0.99, -SELLO_R * 0.09)
grieta("GrietaIzquierda", caras_pecho + [nucleo], [(g2[0] + 0.004, g2[1]), (g2[0] - 0.012, g2[1] - 0.004),
                                                (g2[0] - 0.026, g2[1] + 0.002)],
       [0.006, 0.005, 0.0], ["Placas.Pecho.R"])
# Espalda: luz en los dos huecos a los lados de la placa larga (la de la izquierda de la imagen, larga y arriba; la
# de la derecha, corta y abajo).
for k, (x0, zs) in enumerate(((0.078, (0.47, 0.53, 0.59, 0.65, 0.7)), (-0.082, (0.42, 0.46, 0.5)))):
    linea = [(-(x0 + (0.006 if i % 2 else -0.005)), z) for i, z in enumerate(zs)]
    pj.trazo(f"GrietaEspalda{k}", nucleo, linea, [0.0] + [0.014] * (len(zs) - 2) + [0.0], "Grieta", ["Spine", "Spine1"],
             Vector((0, 0, 0)), derecha=(-1, 0, 0), hacia=DETRAS, separacion=0.003)

# ---------------------------------------------------------------- montaje del cuerpo

rig, malla = pj.construir()


def material(clave):
    """El material de la clave, creado como en `Personaje.construir` si la malla del cuerpo no lo usa."""
    mat = bpy.data.materials.get(clave)
    if mat:
        return mat
    col, brillo = pj.materiales[clave]
    mat = bpy.data.materials.new(clave)
    mat.diffuse_color = (*col, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.75
    if brillo > 0:
        bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
        bsdf.inputs["Emission Strength"].default_value = brillo
    return mat


def objeto_aparte(constructor, nombre, rig, hueso):
    """Malla rígida hecha con otro `Personaje` (mismas claves de material), hija de un hueso sin moverla de donde se
    modeló (como el mazo de Brumo). Los materiales salen en el orden de MATERIALES."""
    bm = constructor.bm
    usados = sorted({f.material_index for f in bm.faces})
    claves = list(constructor.materiales)
    nuevo = {old: k for k, old in enumerate(usados)}
    for f in bm.faces:
        f.material_index = nuevo[f.material_index]
    mesh = bpy.data.meshes.new(nombre)
    bm.to_mesh(mesh)
    bm.free()
    for old in usados:
        mesh.materials.append(material(claves[old]))
    obj = bpy.data.objects.new(nombre, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = hueso
    bpy.context.view_layer.update()
    obj.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    print(f"[personaje] {nombre}: {tris} triángulos, materiales {[m.name for m in mesh.materials]}, hijo del hueso {hueso}")
    return obj


# ---------------------------------------------------------------- el sello (malla aparte, rígida, hija de `Sello`)
# Como el primer plano de la hoja: disco central (0,19 R) con un surco fino, anillo interior (0,23–0,42 R), surco,
# anillo medio (0,48–0,69 R), surco, anillo exterior ancho (0,73–1 R). La grieta principal entra arriba a la derecha
# (≈ 70°), pasa a la derecha del disco central y sale abajo a la izquierda (≈ 250°); el anillo exterior tiene además
# dos fracturas con luz a 185° y 346°. Los trozos están algo desplazados y hay grietas finas oscuras en la piedra.

ps = Personaje("Corteza_Sello", HUESOS, MATERIALES)


def segmento(nombre, a0, a1, r0, r1, w0, w1, mat="SelloPiedra", c=0.009, paso=12.0, dr=0.0, dw=0.0, giro=0.0):
    """Trozo de anillo en relieve (de a0 a a1 grados, radios r0–r1, de w0 a w1 hacia fuera) con el canto matado."""
    n = max(2, int(math.ceil((a1 - a0) / paso)))
    perfil = [(r0, w0), (r1, w0), (r1, w1 - c), (r1 - c, w1), (r0 + c, w1), (r0, w1 - c)]
    filas = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n + giro)
        ca, sa = math.cos(a), math.sin(a)
        filas.append([ps.bm.verts.new(en_sello((r + dr) * ca, (r + dr) * sa, w + dw)) for r, w in perfil])
    caras = []
    m = len(perfil)
    for f0, f1 in zip(filas, filas[1:]):
        for k in range(m):
            k2 = (k + 1) % m
            caras.append(ps.bm.faces.new((f0[k], f0[k2], f1[k2], f1[k])))
    caras.append(ps.bm.faces.new(list(reversed(filas[0]))))
    caras.append(ps.bm.faces.new(filas[-1]))
    parte = ps._parte(nombre, ["Sello"])
    return ps._cerrar(parte, [v for f in filas for v in f], caras, mat, liso=False)


def circulo(r, n):
    return [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]


GS = [Vector((u * SELLO_R, v * SELLO_R)) for u, v in GRIETA_SELLO]


def cortes_grieta(r):
    """Ángulos (grados) donde la polilínea de la grieta principal corta la circunferencia de radio r."""
    out = []
    for a, b in zip(GS, GS[1:]):
        d = b - a
        A, B, C = d.dot(d), 2 * a.dot(d), a.dot(a) - r * r
        disc = B * B - 4 * A * C
        if disc < 0:
            continue
        for sg in (-1.0, 1.0):
            t = (-B + sg * math.sqrt(disc)) / (2 * A)
            if 0.0 <= t <= 1.0:
                p = a + d * t
                out.append(math.degrees(math.atan2(p.y, p.x)) % 360.0)
    return out


W0, W1 = -0.014, 0.026
ps.prisma("SelloDisco", en_sello(0, 0, -0.016), circulo(SELLO_R * 0.985, 28), 0.026, "SelloFondo", ["Sello"],
          eje_u=S_U, eje_v=S_V, chaflan=0.002)
ANILLOS = ((0.73 * SELLO_R, SELLO_R, (185.0, 346.0), 0.003, 16.0), (0.48 * SELLO_R, 0.69 * SELLO_R, (), 0.0025, 20.0),
           (0.233 * SELLO_R, 0.424 * SELLO_R, (), 0.002, 30.0))
SEGMENTOS = []
for k, (r0, r1, extra, desplaza, paso) in enumerate(ANILLOS):
    cortes = sorted(cortes_grieta((r0 + r1) / 2) + list(extra))
    hueco = math.degrees(0.012 / ((r0 + r1) / 2))
    for j, a in enumerate(cortes):
        b = cortes[(j + 1) % len(cortes)] + (360.0 if j == len(cortes) - 1 else 0.0)
        rr = random.Random(100 + 10 * k + j)
        SEGMENTOS.append(segmento(f"Anillo{k}_{j}", a + hueco / 2, b - hueco / 2, r0, r1, W0, W1, paso=paso,
                                  dr=rr.uniform(-1, 1) * desplaza, dw=rr.uniform(-0.0025, 0.0025),
                                  giro=rr.uniform(-1.2, 1.2)))
centro_sello = ps.prisma("SelloCentro", en_sello(0, 0, (W0 + W1) / 2), circulo(0.186 * SELLO_R, 16), W1 - W0, "SelloPiedra",
                         ["Sello"], eje_u=S_U, eje_v=S_V, chaflan=0.0025)
SEGMENTOS.append(centro_sello)

# Luz: tiras emisivas por debajo de la cara de los anillos (se ven en los cortes y cruzan los surcos), más anchas en
# el centro del corte y afiladas en los extremos, como en la hoja.


def tira_luz(nombre, puntos, anchos, w=0.006):
    verts, caras = [], []
    for i, (q, an) in enumerate(zip(puntos, anchos)):
        a_, b_ = puntos[max(i - 1, 0)], puntos[min(i + 1, len(puntos) - 1)]
        t = (b_ - a_)
        t = t.normalized() if t.length > 1e-9 else Vector((1.0, 0.0))
        perp = Vector((-t.y, t.x)) * an * 0.5
        verts.append((ps.bm.verts.new(en_sello(q.x + perp.x, q.y + perp.y, w)), ps.bm.verts.new(en_sello(q.x - perp.x, q.y - perp.y, w))))
    for (a0, a1), (b0, b1) in zip(verts, verts[1:]):
        caras.append(ps.bm.faces.new((a0, b0, b1, a1)))
    parte = ps._parte(nombre, ["Sello"])
    ps._cerrar(parte, [v for par in verts for v in par], caras, "Grieta", liso=False, recalcular=False)
    for f in caras:
        f.normal_update()
        if f.normal.dot(S_N) < 0:
            f.normal_flip()


GLUZ, ANCHOS_LUZ = [], []
for a, b in zip(GS, GS[1:]):
    for t in (0.0, 0.34, 0.67):
        q = a.lerp(b, t)
        if q.length < SELLO_R * 0.985:
            GLUZ.append(q)
GLUZ.append(GS[-1].normalized() * SELLO_R * 0.985 if GS[-1].length > SELLO_R * 0.985 else GS[-1])
for i in range(len(GLUZ)):
    u_ = i / (len(GLUZ) - 1)
    ANCHOS_LUZ.append(0.0055 + 0.0055 * math.sin(math.pi * u_) ** 0.6)
tira_luz("SelloLuz", GLUZ, ANCHOS_LUZ)
for a in (185.0, 346.0):
    d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a))))
    t = Vector((-d.y, d.x))
    q = [d * r + t * o for r, o in ((0.7 * SELLO_R, 0.0), (0.85 * SELLO_R, 0.0015), (0.975 * SELLO_R, -0.001))]
    tira_luz(f"SelloLuz{int(a)}", q, [0.0036, 0.0052, 0.003])

# Grietas finas oscuras sobre la piedra (en R): arriba a la izquierda del anillo exterior, abajo a la derecha,
# a la izquierda del anillo medio y del interior.
FISURAS = (
    ([(-0.5, 0.9), (-0.44, 0.83), (-0.41, 0.77), (-0.36, 0.74)], 0.0022),
    ([(-0.44, 0.83), (-0.52, 0.76)], 0.0016),
    ([(0.58, -0.8), (0.5, -0.74), (0.47, -0.76)], 0.002),
    ([(0.99, 0.12), (0.88, 0.1), (0.78, 0.14)], 0.0018),
    ([(-0.69, -0.24), (-0.6, -0.2), (-0.5, -0.15)], 0.002),
    ([(-0.43, 0.06), (-0.34, 0.03), (-0.25, 0.06)], 0.0018),
)
for i, (linea, w) in enumerate(FISURAS):
    ps.trazo(f"Fisura{i}", SEGMENTOS, [(u * SELLO_R, v * SELLO_R) for u, v in linea], [w * 0.6] + [w] * (len(linea) - 2)
             + [0.0], "SelloFondo", ["Sello"], en_sello(0, 0, 0), derecha=S_U, hacia=-S_N, separacion=0.0012, pasos=2)

sello = objeto_aparte(ps, "Corteza_Sello", rig, "Sello")

# ---------------------------------------------------------------- clips
# Poses como en la base (giros en grados sobre los ejes del armature; ver `espejo` en personaje_base.py), más:
#   "L": (x, y, z) traslada ese hueso en metros (ejes del armature en reposo, en el marco de su padre ya posado);
#   "loc" en la raíz de la pose mueve las caderas, como en la base.
# Las acciones de un disparo acaban en la pose de su último fotograma si se da (Cargar, Golpe, Desarmada).


def fcurvas(act):
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    out = []
    for capa in act.layers:
        for tira_ in capa.strips:
            for bolsa in tira_.channelbags:
                out.extend(bolsa.fcurves)
    return out


def accion_c(rig, nombre, largo, claves, ciclo, lineal=False):
    act = bpy.data.actions.new(nombre)
    act.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = act
    for b in rig.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
        b.location = Vector()
    # Todos los huesos llevan clave al principio y al final: ningún clip hereda la pose de otro (ni en Blender ni
    # al hornear el FBX ni en Unity).
    animados = {b.name for b in rig.pose.bones} | {"loc"} | {b for pose in claves.values() for b in pose}
    fot = {f: dict(p) for f, p in claves.items()}
    primero = dict(fot.get(0, {}))
    ultimo = dict(fot.get(largo, {}))
    for b in animados:
        if b not in primero:
            primero[b] = {} if b != "loc" else (0, 0, 0)
        if b not in ultimo:
            ultimo[b] = primero[b] if ciclo else ({} if b != "loc" else (0, 0, 0))
    fot[0], fot[largo] = primero, ultimo
    hips = rig.pose.bones["Hips"]
    previo = {}
    for f in sorted(fot):
        for n, valor in fot[f].items():
            if n == "loc":
                hips.location = hips.bone.matrix_local.to_quaternion().inverted() @ Vector(valor)
                hips.keyframe_insert("location", frame=f, group="Hips")
                continue
            if n not in rig.pose.bones:
                raise KeyError(f"{nombre}: hueso desconocido {n}")
            b = rig.pose.bones[n]
            if "Q" in valor:
                q = valor["Q"].copy()
            else:
                q = _giro_local(b, {k: v for k, v in valor.items() if k in ("X", "Y", "Z")})
            if n in previo and previo[n].dot(q) < 0:
                q.negate()
            previo[n] = q
            b.rotation_quaternion = q
            b.keyframe_insert("rotation_quaternion", frame=f, group=n)
            if n != "Hips":
                b.location = valor["P"] if "P" in valor else b.bone.matrix_local.to_3x3().inverted() @ Vector(valor.get("L", (0, 0, 0)))
                b.keyframe_insert("location", frame=f, group=n)
    act.frame_range = (0, largo)
    act["claves"] = sorted(fot)
    if lineal:
        for fc in fcurvas(act):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
    return act


def pies_min():
    """z mínima de los pies en la pose actual (malla deformada)."""
    pts = puntos_de_malla()
    return min(pts[i].z for i in PIES)


def puntos_de_malla():
    dg = bpy.context.evaluated_depsgraph_get()
    ev = malla.evaluated_get(dg)
    me = ev.to_mesh()
    pts = [malla.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return pts


PIES = [v.index for v in malla.data.vertices
        if any(malla.vertex_groups[g.group].name in ("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase") and g.weight > 0.5
               for g in v.groups)]


def asentar_clip(act, hasta=None):
    """En cada clave, sube la cadera hasta que el pie más bajo quede en el suelo (la pose no atraviesa el terreno)."""
    for f in list(act["claves"]):
        if hasta is not None and f >= hasta:
            continue
        poner_accion(rig, act, f)
        z = pies_min()
        if z < -0.004:
            hips = rig.pose.bones["Hips"]
            hips.location = hips.location + hips.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, -z))
            hips.keyframe_insert("location", frame=f, group="Hips")
    if bpy.context.scene.frame_current != 0:
        pass


def asentar_pose(pose):
    """La pose con la cadera subida hasta que ningún pie quede bajo el suelo (para las poses que se resuelven)."""
    aplicar_pose(pose)
    z = pies_min()
    if z < -0.004:
        p = {k: (dict(v) if isinstance(v, dict) else v) for k, v in pose.items()}
        p["loc"] = (p["loc"][0], p["loc"][1], p["loc"][2] - z)
        return p
    return pose


def sobre(base_, cambios):
    """Pose `base_` con los huesos de `cambios` sustituidos (y la raíz `loc`)."""
    out = {k: (dict(v) if isinstance(v, dict) else v) for k, v in base_.items()}
    out.update(cambios)
    return out


EJE_BRAZO_R = (BRAZO_R["codo"] - BRAZO_R["hombro"]).normalized()
EJE_ANTE_R = (BRAZO_R["muneca"] - BRAZO_R["codo"]).normalized()


def estirar(k):
    """Raíces del brazo derecho estiradas k metros (la mitad en el codo y la mitad en la muñeca)."""
    return {"RightForeArm": tuple(EJE_BRAZO_R * (k * 0.5)), "RightHand": tuple(EJE_ANTE_R * (k * 0.5))}


def con_estiron(pose, k):
    out = sobre(pose, {})
    for h, v in estirar(k).items():
        d = dict(out.get(h, {}))
        d["L"] = v
        out[h] = d
    return out


def placas_sueltas(k, signo=1.0):
    """Grupos de placas abiertos hacia fuera (k = 1: sueltas del todo para el aturdimiento)."""
    s = k * signo
    return {
        "Placas.Hombro.R": {"Y": 22 * s, "X": -6 * s, "L": (-0.02 * k, 0.0, 0.02 * k)},
        "Placas.Hombro.L": {"Y": -22 * s, "X": -5 * s, "L": (0.02 * k, 0.0, 0.02 * k)},
        "Placas.Pecho.R": {"X": -16 * s, "Z": 6 * s, "L": (0.0, -0.02 * k, 0.0)},
        "Placas.Pecho.L": {"X": -14 * s, "Z": -6 * s, "L": (0.0, -0.02 * k, 0.0)},
        "Placas.Espalda": {"X": 18 * s, "L": (0.0, 0.02 * k, 0.0)},
        "Placas.Vientre": {"X": -10 * s},
        "Placas.Faldon.R": {"Y": 14 * s},
        "Placas.Faldon.L": {"Y": -14 * s},
        "Placas.Cola": {"X": 14 * s},
        "Head": {"X": -6 * s, "Y": 5 * s},
    }


GRUPOS = list(PLACAS_HUESOS) + ["Head"]
REPOSO_PLACAS = {g: {"L": (0, 0, 0)} if g != "Head" and g != "Placas.Vientre" and not g.startswith("Placas.Faldon")
                 and g != "Placas.Cola" else {} for g in GRUPOS}

CLIPS = {}

# ---- Latente (Dormant): quieta, con crujidos sueltos de la madera. Bucle de 90 f.
CLIPS["Latente"] = accion_c(rig, "Latente", 90, {
    0: {"loc": (0, 0, 0), "Spine": {}, "Spine1": {}, "Head": {}, "RightArm": {}, "LeftArm": {}, "Rama": {},
        "Placas.Hombro.R": {}, "Placas.Pecho.L": {}, "Garras.R": {}, "Garras.L": {}, "Sello": {}},
    22: {"Spine1": {"Y": -1.2, "X": 1.0}, "RightArm": {"X": 1.5}},
    30: {"Placas.Hombro.R": {}},
    32: {"Placas.Hombro.R": {"Y": 6, "X": -3}},              # una placa se levanta y cae
    36: {"Placas.Hombro.R": {"Y": 1}},
    40: {"Placas.Hombro.R": {}},
    48: {"Spine1": {"Y": 0.8, "X": 2.0}, "Head": {}, "RightArm": {"X": -1.0}, "LeftArm": {"Y": -2}},
    50: {"Head": {"Z": 4, "X": 3}},                           # crujido de la corona
    56: {"Head": {"Z": 3.2, "X": 2.4}, "Rama": {}},
    58: {"Rama": {"Y": 3}},
    63: {"Rama": {}, "Garras.R": {}},
    66: {"Garras.R": {"X": -14}},                             # la garra grande se cierra un poco
    72: {"Garras.R": {"X": -12}, "Garras.L": {}},
    74: {"Garras.L": {"X": -16}},
    80: {"Garras.R": {}, "Garras.L": {}, "Placas.Pecho.L": {}},
    82: {"Placas.Pecho.L": {"X": -4}},
    86: {"Placas.Pecho.L": {}},
}, True)

# ---- Caminar (Approach, Returning): andar pesado y torcido, cargado al brazo grande. Bucle de 18 f.
INCL = {"Spine": {"X": 4}, "Spine1": {"X": 5, "Z": -4}}
contacto_d = {"loc": (-0.012, 0, -0.026), "Spine": {"X": 4, "Y": -6, "Z": 6}, "Spine1": {"X": 6, "Z": -2, "Y": -2},
              "Head": {"X": 3, "Y": 2},
              "RightUpLeg": {"X": -30}, "RightLeg": {"X": 10}, "RightFoot": {"X": 14},
              "LeftUpLeg": {"X": 24}, "LeftLeg": {"X": 16}, "LeftFoot": {"X": -10},
              "RightArm": {"X": 14, "Y": 4}, "RightForeArm": {"X": 6}, "LeftArm": {"X": -16, "Y": -6}, "LeftForeArm": {"X": -12},
              "Garras.R": {"X": 6}, "Placas.Hombro.R": {"Y": 2}, "Rama": {"Y": -2}}
paso_d = {"loc": (-0.004, 0, 0.012), "Spine": {"X": 5, "Y": -2, "Z": 2}, "Spine1": {"X": 5, "Z": -4},
          "Head": {"X": 4},
          "RightUpLeg": {"X": -4}, "RightLeg": {"X": 4}, "RightFoot": {},
          "LeftUpLeg": {"X": -18}, "LeftLeg": {"X": 44}, "LeftFoot": {"X": -14},
          "RightArm": {"X": 2, "Y": 2}, "RightForeArm": {"X": 2}, "LeftArm": {"X": -4, "Y": -4}, "LeftForeArm": {"X": -6},
          "Garras.R": {"X": -4}, "Placas.Hombro.R": {"Y": -1}, "Rama": {"Y": 1}}
contacto_i = {"loc": (0.008, 0, -0.018), "Spine": {"X": 4, "Y": 4, "Z": -5}, "Spine1": {"X": 6, "Z": -6, "Y": 1},
              "Head": {"X": 3, "Y": -2},
              "LeftUpLeg": {"X": -26}, "LeftLeg": {"X": 10}, "LeftFoot": {"X": 14},
              "RightUpLeg": {"X": 24}, "RightLeg": {"X": 16}, "RightFoot": {"X": -10},
              "RightArm": {"X": -10, "Y": 3}, "RightForeArm": {"X": -2}, "LeftArm": {"X": 12, "Y": -4}, "LeftForeArm": {"X": -4},
              "Garras.R": {"X": -6}, "Placas.Hombro.R": {"Y": 3}, "Rama": {"Y": 2}}
paso_i = {"loc": (0.0, 0, 0.008), "Spine": {"X": 5, "Y": 1, "Z": -2}, "Spine1": {"X": 5, "Z": -5},
          "Head": {"X": 4},
          "LeftUpLeg": {"X": -4}, "LeftLeg": {"X": 4}, "LeftFoot": {},
          "RightUpLeg": {"X": -18}, "RightLeg": {"X": 44}, "RightFoot": {"X": -14},
          "RightArm": {"X": 4, "Y": 4}, "RightForeArm": {"X": 4}, "LeftArm": {"X": 2, "Y": -4}, "LeftForeArm": {"X": -6},
          "Garras.R": {"X": 2}, "Placas.Hombro.R": {"Y": 0}, "Rama": {"Y": -1}}
for _pose in (contacto_d, paso_d, contacto_i, paso_i):
    _pose["RightArm"] = dict(_pose["RightArm"], X=_pose["RightArm"].get("X", 0) - 10)
    _pose["RightForeArm"] = dict(_pose["RightForeArm"], X=_pose["RightForeArm"].get("X", 0) - 24)
    _pose["loc"] = (_pose["loc"][0], _pose["loc"][1], _pose["loc"][2] * 0.6)
CLIPS["Caminar"] = accion_c(rig, "Caminar", 18, {0: contacto_d, 4: paso_d, 9: contacto_i, 13: paso_i}, True)

# ---- Medir y resolver las garras de los dos brazos (para clavarlas en el suelo y para el barrido).
IDX_GARRAS = {lado: [v.index for v in malla.data.vertices
                     if any(g.group == malla.vertex_groups[f"Garras.{lado}"].index and g.weight >= 0.5 for g in v.groups)]
              for lado in ("R", "L")}
PUNTAS = {lado: [malla.data.vertices[i].co.copy() for i in idx] for lado, idx in IDX_GARRAS.items()}
PUNTAS_R = PUNTAS["R"]
LADO = {"R": "Right", "L": "Left"}
EJES_BRAZO = {"R": (EJE_BRAZO_R, EJE_ANTE_R),
              "L": ((Vector(HUESOS["LeftArm"][1]) - Vector(HUESOS["LeftArm"][0])).normalized(),
                    (Vector(HUESOS["LeftForeArm"][1]) - Vector(HUESOS["LeftForeArm"][0])).normalized())}


def aplicar_pose(pose):
    """Pone la pose en el esqueleto sin claves (para medir). Admite giros por eje y también «Q»/«P» (los de con_M)."""
    if rig.animation_data:
        rig.animation_data.action = None
    for b in rig.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
        b.location = Vector()
    for n, valor in pose.items():
        if n == "loc":
            h = rig.pose.bones["Hips"]
            h.location = h.bone.matrix_local.to_quaternion().inverted() @ Vector(valor)
            continue
        b = rig.pose.bones[n]
        if "Q" in valor:
            b.rotation_quaternion = valor["Q"].copy()
        else:
            b.rotation_quaternion = _giro_local(b, {k: v for k, v in valor.items() if k in ("X", "Y", "Z")})
        if n != "Hips":
            b.location = valor["P"].copy() if "P" in valor else b.bone.matrix_local.to_3x3().inverted() @ Vector(valor.get("L", (0, 0, 0)))
    bpy.context.view_layer.update()


def puntas_lado(lado):
    pb = rig.pose.bones[f"Garras.{lado}"]
    M = rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted()
    return [M @ co for co in PUNTAS[lado]]


def puntas_garra():
    return puntas_lado("R")


def con_estiron_lado(pose, k, lado):
    """Raíces del brazo `lado` estiradas k metros (la mitad en el codo y la mitad en la muñeca)."""
    out = sobre(pose, {})
    a, b = EJES_BRAZO[lado]
    for h, v in ((f"{LADO[lado]}ForeArm", a * (k * 0.5)), (f"{LADO[lado]}Hand", b * (k * 0.5))):
        d = dict(out.get(h, {}))
        d["L"] = tuple(v)
        out[h] = d
    return out


def apoyar(pose):
    """La pose con la cadera subida o bajada hasta que el pie más bajo toque el suelo (z = 0)."""
    aplicar_pose(pose)
    z = pies_min()
    p = sobre(pose, {})
    loc = p.get("loc", (0, 0, 0))
    p["loc"] = (loc[0], loc[1], loc[2] - z)
    return p


def sin_cabeza(d):
    return {k: v for k, v in d.items() if k != "Head"}


def resolver_clavar(nombre, pose, objetivo):
    """Brazos clavados en el suelo: para cada lado de `objetivo` = {lado: (alcance, altura)}, el giro X del brazo y el
    estirón k para que el punto más adelantado de sus garras quede a `alcance` m por delante y el más bajo en z = `altura`
    (bajo tierra). La pose se apoya antes en el suelo. Devuelve la pose resuelta."""
    pose = apoyar(pose)
    for lado, (alcance, altura) in objetivo.items():
        hueso = f"{LADO[lado]}Arm"

        def medir(x, k, pose=pose, hueso=hueso, lado=lado):
            aplicar_pose(con_estiron_lado(sobre(pose, {hueso: dict(pose.get(hueso, {}), X=x)}), k, lado))
            pts = puntas_lado(lado)
            return -min(q.y for q in pts), min(q.z for q in pts)

        def x_para(k):
            # El brazo baja al crecer X hasta quedar vertical; después vuelve a subir por detrás: se busca en el tramo de
            # delante, entre arriba (−170°) y el giro de la z más baja.
            fondo = min(range(-170, 31, 10), key=lambda x: medir(x, k)[1])
            lo, hi = -170.0, float(fondo)
            if medir(hi, k)[1] > altura:
                return hi
            for _ in range(18):
                mid = (lo + hi) / 2
                if medir(mid, k)[1] > altura:
                    lo = mid
                else:
                    hi = mid
            return (lo + hi) / 2
        lo, hi = 0.0, 0.5
        for _ in range(13):
            k = (lo + hi) / 2
            if medir(x_para(k), k)[0] < alcance:
                lo = k
            else:
                hi = k
        k = (lo + hi) / 2
        x = x_para(k)
        r, z = medir(x, k)
        print(f"[clavar] {nombre} {lado}: brazo X {x:.1f}°, raíces estiradas {k:.3f} m → garras a {r:.3f} m, más baja z {z:.3f}")
        pose = con_estiron_lado(sobre(pose, {hueso: dict(pose.get(hueso, {}), X=round(x, 2))}), round(k, 4), lado)
    return pose


def angulo_radio(p):
    """Ángulo desde el frente (−Y), positivo hacia su izquierda (+X de Blender), y distancia horizontal al centro."""
    return math.degrees(math.atan2(p.x, -p.y)), math.hypot(p.x, p.y)


def punta_lejana(lado="R"):
    pts = puntas_lado(lado)
    return max(pts, key=lambda q: math.hypot(q.x, q.y))


# Reparto del giro del tronco en el barrido: cadera, columna, pecho y hombro derecho (los muslos compensan la cadera
# para que los pies no se arrastren del todo).
REPARTO = {"Hips": 0.35, "Spine": 0.22, "Spine1": 0.18, "RightShoulder": 0.25}


def con_giro(pose, total):
    p = sobre(pose, {})
    for h, w in REPARTO.items():
        p[h] = dict(p.get(h, {}), Z=round(total * w, 2))
    hz = total * REPARTO["Hips"]
    for h in ("LeftUpLeg", "RightUpLeg"):
        p[h] = dict(p.get(h, {}), Z=round(-hz * 0.8, 2))
    return p


def resolver_barrido(nombre, pose, angulo, radio, altura, kmax=0.7):
    """Brazo derecho tendido hacia fuera: giro del tronco (REPARTO), elevación (RightArm Y) y estirón k para que la garra
    más lejana quede a `angulo` grados del frente (negativo = a su derecha), a `radio` m del centro y su punto más bajo
    a z = `altura`. Devuelve (pose, ángulo, radio, z) medidos."""
    total = angulo + 90.0
    pose = apoyar(con_giro(pose, total))
    for _ronda in range(4):
        def medir(y, k, pose=pose):
            aplicar_pose(con_estiron_lado(sobre(pose, {"RightArm": dict(pose.get("RightArm", {}), Y=y)}), k, "R"))
            pts = puntas_lado("R")
            return max(math.hypot(q.x, q.y) for q in pts), min(q.z for q in pts)

        def y_para(k):
            lo, hi = 5.0, 140.0          # la garra sube al crecer Y (brazo hacia fuera y arriba)
            if medir(lo, k)[1] > altura:
                return lo
            if medir(hi, k)[1] < altura:
                return hi
            for _ in range(16):
                mid = (lo + hi) / 2
                if medir(mid, k)[1] < altura:
                    lo = mid
                else:
                    hi = mid
            return (lo + hi) / 2
        lo, hi = 0.0, kmax
        for _ in range(13):
            k = (lo + hi) / 2
            if medir(y_para(k), k)[0] < radio:
                lo = k
            else:
                hi = k
        k = (lo + hi) / 2
        k_fin = k
        y = y_para(k)
        pose = con_estiron_lado(sobre(pose, {"RightArm": dict(pose.get("RightArm", {}), Y=round(y, 2))}), round(k, 4), "R")
        aplicar_pose(pose)
        a, r = angulo_radio(punta_lejana())
        if abs(a - angulo) < 2.0:
            break
        total += angulo - a
        pose = apoyar(con_giro(pose, total))
    aplicar_pose(pose)
    p = punta_lejana()
    a, r = angulo_radio(p)
    z = min(q.z for q in puntas_lado("R"))
    print(f"[barrido] {nombre}: giro del tronco {total:.1f}°, brazo Y {pose['RightArm'].get('Y', 0):.1f}°, "
          f"raíces estiradas {k_fin:.3f} m → garra a {a:.1f}° y {r:.3f} m, más baja z {z:.3f}")
    return pose, a, r, z


def temblor(pose, amp, signo, placas=0.25):
    """La pose con un temblor pequeño del tronco, la cabeza y el sello, y las placas castañeteando."""
    p = sobre(pose, {})
    for h, (eje, g) in (("Spine", ("Z", 3.0)), ("Spine1", ("Y", 2.0)), ("Head", ("Z", -4.0)), ("Sello", ("Z", 3.0))):
        d = dict(p.get(h, {}))
        d[eje] = d.get(eje, 0) + g * amp * signo
        p[h] = d
    for h, v in sin_cabeza(placas_sueltas(placas * amp, signo)).items():
        p[h] = v
    return p


# ---- Ataque de raíces (todas las Cortezas). Cargar (Windup, 24 f = 0,8 s): se echa atrás con los dos brazos arriba
# (f6), los clava de golpe en el suelo delante (f9 impacto, f11 asentada) y empuja temblando con el sello encendido:
# de sus brazos sale la grieta por donde van a brotar las raíces (CortezaRoots en Unity). Acaba en CLAVADA.
OBJ_CLAVAR = {"R": (0.43, -0.09), "L": (0.38, -0.075)}
CUERPO_CLAVADA = {"loc": (0.0, -0.07, -0.05), "Spine": {"X": 26}, "Spine1": {"X": 18}, "Head": {"X": 16}, "Neck": {},
                  "RightShoulder": {"Z": 12}, "LeftShoulder": {"Z": -12},
                  "RightArm": {"X": -60, "Y": -8}, "RightForeArm": {"X": -8}, "RightHand": {"X": -12}, "Garras.R": {"X": -18},
                  "LeftArm": {"X": -60, "Y": 8}, "LeftForeArm": {"X": -8}, "LeftHand": {"X": -6}, "Garras.L": {"X": -18},
                  "LeftUpLeg": {"X": -30, "Y": -4}, "LeftLeg": {"X": 36}, "LeftFoot": {"X": -6},
                  "RightUpLeg": {"X": -26, "Y": 4}, "RightLeg": {"X": 32}, "RightFoot": {"X": -6},
                  "Placas.Hombro.R": {"Y": -5, "L": (0, 0, 0)}, "Placas.Hombro.L": {"Y": 5, "L": (0, 0, 0)},
                  "Placas.Pecho.R": {"X": 3, "L": (0, 0, 0)}, "Placas.Pecho.L": {"X": 3, "L": (0, 0, 0)},
                  "Rama": {"Y": 4, "X": 4}, "Sello": {"X": -8}}
CLAVADA = resolver_clavar("f11 (clavada)", CUERPO_CLAVADA, OBJ_CLAVAR)
IMPACTO_CLAVAR = resolver_clavar("f9 (impacto)", sobre(CUERPO_CLAVADA, {
    "loc": (0.0, -0.08, -0.07), "Spine": {"X": 31}, "Spine1": {"X": 22}, "Head": {"X": 22}, "Sello": {"X": -2},
    **sin_cabeza(placas_sueltas(0.45))}), {"R": (0.45, -0.12), "L": (0.40, -0.10)})
ARRIBA_RAICES = apoyar({"loc": (0.0, 0.05, 0.0), "Spine": {"X": -14}, "Spine1": {"X": -10}, "Head": {"X": -16}, "Neck": {},
                        "RightShoulder": {"Z": -6}, "LeftShoulder": {"Z": 6},
                        "RightArm": {"X": -158, "Y": 14}, "RightForeArm": {"X": -22}, "RightHand": {"X": -14}, "Garras.R": {"X": 34},
                        "LeftArm": {"X": -150, "Y": -14}, "LeftForeArm": {"X": -26}, "LeftHand": {"X": -8}, "Garras.L": {"X": 34},
                        "LeftUpLeg": {"X": -18}, "LeftLeg": {"X": 16}, "LeftFoot": {"X": 2},
                        "RightUpLeg": {"X": 10}, "RightLeg": {"X": 18}, "RightFoot": {"X": -10},
                        "Placas.Hombro.R": {"Y": 14, "L": (0, 0, 0.01)}, "Placas.Hombro.L": {"Y": -14, "L": (0, 0, 0.01)},
                        "Placas.Pecho.R": {"X": -8, "L": (0, 0, 0)}, "Placas.Pecho.L": {"X": -8, "L": (0, 0, 0)},
                        "Rama": {"Y": -5}, "Sello": {"X": -6}})
CLIPS["Cargar"] = accion_c(rig, "Cargar", 24, {
    0: {k: ({} if isinstance(v, dict) else (0, 0, 0)) for k, v in CLAVADA.items()},
    3: apoyar({"loc": (0, 0.01, -0.02), "Spine": {"X": 6}, "Spine1": {"X": 4}, "Head": {"X": 5}, "RightArm": {"X": 12},
               "LeftArm": {"X": 12}, "LeftUpLeg": {"X": -6}, "LeftLeg": {"X": 12}, "RightUpLeg": {"X": -6}, "RightLeg": {"X": 12}}),
    6: ARRIBA_RAICES,
    8: sobre(ARRIBA_RAICES, {"loc": (0.0, -0.02, -0.02), "Spine": {"X": 10}, "Spine1": {"X": 6}, "Head": {"X": 4},
                             "RightArm": {"X": -78, "Y": 0}, "LeftArm": {"X": -76, "Y": 0}, "Garras.R": {"X": 10},
                             "Garras.L": {"X": 10}}),
    9: IMPACTO_CLAVAR,
    11: CLAVADA,
    14: temblor(CLAVADA, 1.0, 1.0),
    16: temblor(CLAVADA, 1.0, -1.0, 0.2),
    18: temblor(CLAVADA, 1.3, 1.0),
    20: temblor(CLAVADA, 1.3, -1.0, 0.3),
    22: temblor(CLAVADA, 1.6, 1.0, 0.35),
    24: CLAVADA,
}, False)

# ---- Golpe (Strike, 6 f = 0,2 s), el brote: desde CLAVADA, tirón brusco del cuerpo hacia arriba y atrás, como quien
# levanta una palanca; las garras siguen enterradas en el mismo sitio (se resuelven otra vez) y las placas vibran.
TIRON_A = resolver_clavar("Golpe f2", sobre(CUERPO_CLAVADA, {
    "loc": (0.0, -0.05, -0.03), "Spine": {"X": 12}, "Spine1": {"X": 6}, "Head": {"X": -6}, "Sello": {"X": -12},
    "LeftUpLeg": {"X": -20, "Y": -4}, "LeftLeg": {"X": 24}, "RightUpLeg": {"X": -18, "Y": 4}, "RightLeg": {"X": 22},
    **sin_cabeza(placas_sueltas(0.5))}), {"R": (0.43, -0.11), "L": (0.38, -0.095)})
TIRON = resolver_clavar("Golpe f6 (tirón)", sobre(CUERPO_CLAVADA, {
    "loc": (0.0, -0.03, -0.01), "Spine": {"X": 3}, "Spine1": {"X": -2}, "Head": {"X": -16}, "Sello": {"X": -14},
    "LeftUpLeg": {"X": -12, "Y": -4}, "LeftLeg": {"X": 14}, "RightUpLeg": {"X": -10, "Y": 4}, "RightLeg": {"X": 12},
    "Rama": {"Y": -6, "X": -6}, **sin_cabeza(placas_sueltas(0.4))}), {"R": (0.43, -0.12), "L": (0.38, -0.10)})
CLIPS["Golpe"] = accion_c(rig, "Golpe", 6, {
    0: CLAVADA,
    2: TIRON_A,
    4: sobre(TIRON, {**sin_cabeza(placas_sueltas(0.3, -1.0)), "Head": {"X": -12}}),
    6: TIRON,
}, False)

# ---- Recuperar (Recovery, 39 f = 1,3 s): se desploma hacia delante, atascada con los brazos enterrados y la cabeza
# baja (expuesta), forcejea; hacia f21–25 arranca los brazos del suelo con un tirón y vuelve al reposo con dos pasos.
ATASCADA = resolver_clavar("Recuperar f4 (atascada)", sobre(CUERPO_CLAVADA, {
    "loc": (0.0, -0.08, -0.07), "Spine": {"X": 34}, "Spine1": {"X": 24}, "Head": {"X": 26}, "Sello": {"X": -4},
    "Rama": {"Y": 6, "X": 8}}), {"R": (0.43, -0.10), "L": (0.38, -0.085)})
ARRANCA = apoyar({"loc": (0.0, 0.02, 0.0), "Spine": {"X": -6}, "Spine1": {"X": -5}, "Head": {"X": -10}, "Neck": {},
                  "RightShoulder": {"Z": 4}, "LeftShoulder": {"Z": -4},
                  "RightArm": {"X": -46, "Y": 16}, "RightForeArm": {"X": -46, "L": (0, 0, 0)}, "RightHand": {"X": -14, "L": (0, 0, 0)},
                  "Garras.R": {"X": 26}, "LeftArm": {"X": -44, "Y": -16}, "LeftForeArm": {"X": -50, "L": (0, 0, 0)},
                  "LeftHand": {"L": (0, 0, 0)}, "Garras.L": {"X": 26},
                  "LeftUpLeg": {"X": -14}, "LeftLeg": {"X": 20}, "RightUpLeg": {"X": 4}, "RightLeg": {"X": 14},
                  "Placas.Hombro.R": {"Y": 10, "L": (0, 0, 0.006)}, "Placas.Hombro.L": {"Y": -10, "L": (0, 0, 0.006)},
                  "Rama": {"Y": -4}, "Sello": {"X": -4}})
CLIPS["Recuperar"] = accion_c(rig, "Recuperar", 39, {
    0: TIRON,
    4: ATASCADA,
    8: temblor(ATASCADA, 1.6, 1.0, 0.2),
    12: temblor(ATASCADA, 1.6, -1.0, 0.2),
    16: temblor(ATASCADA, 1.2, 1.0, 0.15),
    21: sobre(ATASCADA, {"Spine": {"X": 37}, "Spine1": {"X": 26}, "Head": {"X": 22}}),
    25: ARRANCA,
    30: apoyar({"loc": (0.0, -0.02, -0.012), "Spine": {"X": 8, "Z": -2}, "Spine1": {"X": 5}, "Head": {"X": 2},
                "RightShoulder": {}, "LeftShoulder": {}, "RightArm": {"X": -8, "Y": 4}, "RightForeArm": {"X": -12, "L": (0, 0, 0)},
                "RightHand": {"L": (0, 0, 0)}, "Garras.R": {"X": 4}, "LeftArm": {"X": -6, "Y": -6}, "LeftForeArm": {"X": -8, "L": (0, 0, 0)},
                "LeftHand": {"L": (0, 0, 0)}, "Garras.L": {},
                "LeftUpLeg": {"X": -6}, "LeftLeg": {"X": 34}, "LeftFoot": {"X": -6},
                "RightUpLeg": {"X": 14}, "RightLeg": {"X": 10}, "RightFoot": {"X": -6}, "Rama": {}, "Sello": {}}),
    34: {"loc": (0.0, -0.01, -0.006), "Spine": {"X": 3}, "Spine1": {"X": 2}, "RightArm": {"X": -2}, "RightForeArm": {"X": -6},
         "LeftUpLeg": {"X": 8}, "LeftLeg": {"X": 6}, "RightUpLeg": {"X": -6}, "RightLeg": {"X": 22}},
}, False)

# ---- Barrido (Cortezas de la noche). CargarBarrido (27 f = 0,9 s): se agacha y gira el tronco a su derecha; el brazo
# largo va atrás y abajo con las garras rozando el suelo detrás a su derecha; el izquierdo, delante para equilibrar.
CUERPO_BARRIDO = {"loc": (0.0, 0.0, -0.04), "Spine": {"X": 10}, "Spine1": {"X": 6}, "Head": {"X": 2}, "Neck": {},
                  "RightArm": {"X": 0}, "RightForeArm": {"X": -6}, "RightHand": {"X": -4}, "Garras.R": {"X": 14},
                  "LeftArm": {"X": -46, "Y": -18}, "LeftForeArm": {"X": -20}, "Garras.L": {"X": 10},
                  "LeftUpLeg": {"X": -22, "Y": -10}, "LeftLeg": {"X": 32}, "LeftFoot": {"X": -6},
                  "RightUpLeg": {"X": -14, "Y": 12}, "RightLeg": {"X": 28}, "RightFoot": {"X": -6},
                  "Placas.Hombro.R": {"Y": 6, "L": (0, 0, 0)}, "Rama": {"Y": -3}, "Sello": {"X": -4}}
ATRAS, A_ATRAS, R_ATRAS, Z_ATRAS = resolver_barrido("CargarBarrido f27 (atrás)", sobre(CUERPO_BARRIDO, {"Head": {"X": 4, "Z": 18}}),
                                                    -125.0, 0.95, 0.005, kmax=0.3)
CLIPS["CargarBarrido"] = accion_c(rig, "CargarBarrido", 27, {
    0: {k: ({} if isinstance(v, dict) else (0, 0, 0)) for k, v in ATRAS.items()},
    7: apoyar(sobre(con_giro(CUERPO_BARRIDO, -18.0), {"Head": {"X": 2, "Z": 10}, "RightArm": {"X": 20, "Y": 34},
                                                       "LeftArm": {"X": -30, "Y": -12}})),
    15: sobre(ATRAS, {"Spine": dict(ATRAS["Spine"], X=13), "Head": {"X": 6, "Z": 20}}),
    19: temblor(ATRAS, 1.0, 1.0, 0.2),
    23: temblor(ATRAS, 1.2, -1.0, 0.25),
    27: ATRAS,
}, False)

# ---- Barrido (Strike, 8 f ≈ 0,27 s): el brazo de raíz, estirado, barre en horizontal desde detrás a su derecha hasta
# delante a su izquierda; el tronco gira con él. Cada clave se resuelve (ángulo, alcance y altura de la garra).
BARRIDO_CLAVES = {1: (-108.0, 1.22, 0.10), 2: (-72.0, 1.42, 0.14), 3: (-28.0, 1.44, 0.16), 4: (18.0, 1.44, 0.17),
                  5: (54.0, 1.43, 0.18), 6: (80.0, 1.40, 0.19), 8: (100.0, 1.30, 0.21)}
BARRIDO_POSES = {0: ATRAS}
for _f, (_a, _r, _z) in BARRIDO_CLAVES.items():
    _cuerpo = sobre(CUERPO_BARRIDO, {"Head": {"X": 2, "Z": max(-14.0, min(18.0, -_a * 0.12))}, "Garras.R": {"X": 6},
                                     "Placas.Hombro.R": {"Y": -4, "L": (0, 0, 0)}, "Rama": {"Y": 5}})
    BARRIDO_POSES[_f] = resolver_barrido(f"Barrido f{_f}", _cuerpo, _a, _r, _z)[0]
CLIPS["Barrido"] = accion_c(rig, "Barrido", 8, BARRIDO_POSES, False, lineal=True)
BARRIDO_FIN = BARRIDO_POSES[8]

# ---- RecuperarBarrido (Recovery, 36 f = 1,2 s): la inercia la hace girar de más y trastabillar; el brazo se arrastra
# por el suelo a su izquierda; desequilibrada ~0,6 s; vuelve al reposo.
_giro_fin = sum(BARRIDO_FIN.get(h, {}).get("Z", 0.0) for h in REPARTO)
PASADA, _, _, _ = resolver_barrido("RecuperarBarrido f4 (se pasa)", sobre(CUERPO_BARRIDO, {
    "loc": (0.03, 0.0, -0.05), "Spine": {"X": 14, "Y": 8}, "Head": {"X": 6, "Z": -12},
    "RightUpLeg": {"X": -24, "Y": 14}, "RightLeg": {"X": 44}}), 112.0, 1.05, 0.005, kmax=0.45)
ARRASTRA, _, _, _ = resolver_barrido("RecuperarBarrido f10 (arrastra)", sobre(CUERPO_BARRIDO, {
    "loc": (0.045, 0.02, -0.03), "Spine": {"X": 16, "Y": 10}, "Spine1": {"X": 8, "Y": 4}, "Head": {"X": 10, "Z": -8},
    "LeftUpLeg": {"X": -30, "Y": -14}, "LeftLeg": {"X": 40}}), 104.0, 0.80, 0.005, kmax=0.25)
CLIPS["RecuperarBarrido"] = accion_c(rig, "RecuperarBarrido", 36, {
    0: BARRIDO_FIN,
    4: PASADA,
    10: ARRASTRA,
    16: temblor(sobre(ARRASTRA, {"Spine": dict(ARRASTRA["Spine"], X=18, Y=6)}), 1.0, 1.0, 0.2),
    22: apoyar(sobre(con_giro({"loc": (0.02, 0.0, -0.02), "Spine": {"X": 8}, "Spine1": {"X": 4}, "Head": {"X": 4},
                               "RightArm": {"Y": 18, "X": -6}, "RightForeArm": {"X": -8, "L": (0, 0, 0)},
                               "RightHand": {"L": (0, 0, 0)}, "LeftArm": {"X": -10, "Y": -8}}, 40.0), {})),
    28: apoyar({"loc": (0.0, -0.01, -0.012), "Spine": {"X": 6, "Z": 6}, "Spine1": {"X": 3, "Z": 4}, "Head": {"X": 2},
                "Hips": {"Z": 4}, "RightShoulder": {"Z": 3}, "RightArm": {"X": -6, "Y": 4}, "RightForeArm": {"X": -10, "L": (0, 0, 0)},
                "RightHand": {"L": (0, 0, 0)}, "LeftArm": {"X": -4, "Y": -6},
                "LeftUpLeg": {"X": -6, "Z": -3}, "LeftLeg": {"X": 34}, "LeftFoot": {"X": -6},
                "RightUpLeg": {"X": 14, "Z": -3}, "RightLeg": {"X": 10}, "RightFoot": {"X": -6}}),
    32: {"loc": (0.0, -0.01, -0.006), "Spine": {"X": 3}, "Spine1": {"X": 2}, "RightArm": {"X": -2}, "RightForeArm": {"X": -6},
         "LeftUpLeg": {"X": 8}, "LeftLeg": {"X": 6}, "RightUpLeg": {"X": -6}, "RightLeg": {"X": 22}},
}, False)

# ---- Aturdida (Stunned, 24 f = 0,8 s): el pulso la sacude; las placas se sueltan y vuelven a encajar.
CLIPS["Aturdida"] = accion_c(rig, "Aturdida", 24, {
    0: {"loc": (0, 0, 0), "Spine": {}, "Spine1": {}, "RightArm": {}, "LeftArm": {}, "RightForeArm": {}, "LeftForeArm": {},
        "Garras.R": {}, "Garras.L": {}, "Sello": {}, "Rama": {}, "Rama2": {}, **REPOSO_PLACAS},
    3: {"loc": (0.0, 0.06, 0.012), "Spine": {"X": -14}, "Spine1": {"X": -8}, "RightArm": {"Y": 30, "X": 10},
        "LeftArm": {"Y": -34, "X": 8}, "RightForeArm": {"X": -10}, "LeftForeArm": {"X": -16},
        "Garras.R": {"X": 30}, "Garras.L": {"X": 30}, "Sello": {"X": -8, "Z": 4}, "Rama": {"Y": -8, "X": -6},
        "Rama2": {"Y": 10}, **placas_sueltas(1.0)},
    8: {"loc": (0.03, 0.04, -0.01), "Spine": {"X": -6, "Y": 10, "Z": 6}, "Spine1": {"X": -2, "Y": 4},
        "RightArm": {"Y": 8, "X": -6}, "LeftArm": {"Y": -12, "X": 14}, "Sello": {"X": 4, "Z": -3}, "Rama": {"Y": 6},
        "Rama2": {"Y": -6}, **placas_sueltas(0.55, -1.0)},
    13: {"loc": (-0.025, 0.02, -0.015), "Spine": {"X": 2, "Y": -8, "Z": -6}, "Spine1": {"X": 2, "Y": -3, "Z": 5},
         "RightArm": {"Y": 18, "X": 8}, "RightForeArm": {"X": -26}, "LeftArm": {"Y": -6, "X": -6}, "Sello": {"X": -3}, "Rama": {"Y": -5},
         "Rama2": {"Y": 4}, **placas_sueltas(0.6)},
    18: {"loc": (0.01, 0.0, -0.005), "Spine": {"X": 1, "Y": 3, "Z": 2}, "Spine1": {"Y": 1}, "RightArm": {"Y": 2},
         "LeftArm": {"Y": -2}, "Sello": {"X": 1}, "Rama": {"Y": 2}, "Rama2": {}, "Garras.R": {"X": 6}, "Garras.L": {"X": 6},
         **placas_sueltas(0.2, -1.0)},
}, False)

# ---- Desarmada (Disarmed, 84 f = 2,8 s): el sello se agita y las placas castañetean; los brazos caen inertes; ceden
# las rodillas y el tronco cae hacia delante con peso; después las placas, las ramas y el sello se desprenden UNA TRAS
# OTRA (ORDEN_CAIDA), rebotan y quedan tumbados alrededor: un montón de corteza y raíces, quieto (Unity lo hunde).
# Las piezas que se desprenden llevan una transformación absoluta (calculada con el tronco ya caído): cada grupo de
# losas se tumba con su cara hacia arriba y toca el suelo.


def verts_de(hueso):
    gi = malla.vertex_groups[hueso].index
    return [v for v in malla.data.vertices if any(g.group == gi and g.weight > 0.99 for g in v.groups)]


def caida_losas(hueso, xy, giro=0.0, inclinar=0.0, z_extra=0.0):
    """Matriz (espacio del armature) que tumba un grupo de losas: su normal media hacia arriba, girado `giro` grados en
    el suelo, con el centro en `xy` y apoyado en z = 0."""
    vs = verts_de(hueso)
    idx = {v.index for v in vs}
    C0 = sum((v.co for v in vs), Vector()) / len(vs)
    N = Vector()
    for p in malla.data.polygons:
        if all(i in idx for i in p.vertices):
            N += p.normal * p.area
    N.normalize()
    R = Quaternion((0, 0, 1), math.radians(giro)) @ N.rotation_difference(Vector((0, 0, 1)))
    R = Quaternion((1, 0.3, 0), math.radians(inclinar)) @ R
    zmin = min((R @ (v.co - C0)).z for v in vs)
    T = Vector((xy[0], xy[1], -zmin + 0.006 + z_extra))
    return Matrix.Translation(T) @ R.to_matrix().to_4x4() @ Matrix.Translation(-C0)


def caida_eje(puntos, hueso_dir, destino_dir, xy, giro=0.0):
    """Matriz que tumba una pieza alargada (rama): gira su eje hasta `destino_dir` y la apoya en el suelo."""
    C0 = sum(puntos, Vector()) / len(puntos)
    R = Quaternion((0, 0, 1), math.radians(giro)) @ Vector(hueso_dir).normalized().rotation_difference(Vector(destino_dir).normalized())
    zmin = min((R @ (p - C0)).z for p in puntos)
    T = Vector((xy[0], xy[1], -zmin + 0.004))
    return Matrix.Translation(T) @ R.to_matrix().to_4x4() @ Matrix.Translation(-C0)


SUELO_CUERPO = {"loc": (0.0, -0.02, -0.165), "Spine": {"X": 44, "Z": -4}, "Spine1": {"X": 40, "Y": -5}, "Head": {"X": 24, "Z": 6},
                "Neck": {}, "LeftUpLeg": {"X": -78, "Y": -20}, "LeftLeg": {"X": 104}, "LeftFoot": {"X": -24},
                "RightUpLeg": {"X": -72, "Y": 18}, "RightLeg": {"X": 108}, "RightFoot": {"X": -26},
                "RightShoulder": {}, "RightArm": {"Y": 62, "X": -90}, "RightForeArm": {"X": -8}, "RightHand": {}, "Garras.R": {"X": 16},
                "LeftShoulder": {}, "LeftArm": {"Y": -60, "X": -90}, "LeftForeArm": {"X": -10}, "Garras.L": {"X": 16}}
CAIDAS = {   # grupo: (xy, giro, inclinación)
    "Placas.Hombro.R": ((-0.44, -0.28), 25, 8), "Placas.Hombro.L": ((0.42, -0.24), -20, -8),
    "Placas.Pecho.R": ((-0.26, -0.64), -14, 6), "Placas.Pecho.L": ((0.2, -0.72), 18, -6),
    "Placas.Faldon.R": ((-0.42, 0.06), 30, -6), "Placas.Faldon.L": ((0.42, 0.08), -28, 6), "Placas.Cola": ((-0.12, 0.42), 8, -5),
}


def con_M(pose, ms):
    """Pose más matrices absolutas de algunos huesos: {hueso: Matrix}; devuelve la pose con sus cuaternios y
    posiciones de pose (`Q`, `P`), calculados con el cuerpo en esa pose."""
    aplicar_pose({k: v for k, v in pose.items()})
    out = {k: (dict(v) if isinstance(v, dict) else v) for k, v in pose.items()}

    def prof(h):
        n, b = 0, rig.data.bones[h]
        while b.parent:
            n, b = n + 1, b.parent
        return n
    for h in sorted(ms, key=prof):
        pb = rig.pose.bones[h]
        pb.matrix = ms[h] @ pb.bone.matrix_local
        bpy.context.view_layer.update()
        out[h] = {"Q": pb.rotation_quaternion.copy(), "P": pb.location.copy()}
    aplicar_pose({})
    return out


LARGO_DESARMADA = 84
# Llegada al suelo de cada pieza que se desprende, una tras otra (fotograma del primer contacto).
ORDEN_CAIDA = [("Placas.Hombro.R", 50), ("Rama", 54), ("Placas.Pecho.L", 57), ("Placas.Hombro.L", 60),
               ("Placas.Faldon.R", 63), ("Sello", 66), ("Rama2", 69), ("Placas.Pecho.R", 72), ("Placas.Faldon.L", 75),
               ("Placas.Cola", 78)]


def clip_desarmada(dz=0.0):
    # Las matrices de caída se calculan con las piezas en reposo (el sello se lee de su objeto: con el esqueleto posado
    # saldría de otro sitio).
    reposo_rig(rig)
    cuerpo = dict(SUELO_CUERPO)
    cuerpo["loc"] = (cuerpo["loc"][0], cuerpo["loc"][1], cuerpo["loc"][2] + dz)
    ms = {h: caida_losas(h, xy, g, inc) for h, (xy, g, inc) in CAIDAS.items()}
    rama_pts = [v.co.copy() for v in verts_de("Rama")]
    ms["Rama"] = caida_eje(rama_pts, (-0.1, -0.03, 0.42), (-0.92, 0.3, 0.04), (-0.62, -0.42), 0.0)
    rama2_pts = [v.co.copy() for v in verts_de("Rama2")]
    ms["Rama2"] = caida_eje(rama2_pts, (0.06, -0.02, 0.2), (0.9, -0.2, 0.05), (0.5, -0.38), 0.0)
    sello_pts = [sello.matrix_world @ v.co for v in sello.data.vertices]
    C0 = sum(sello_pts, Vector()) / len(sello_pts)
    R = Quaternion((1, 0, 0), math.radians(-18)) @ (Quaternion((0, 0, 1), math.radians(-20)) @ S_N.rotation_difference(Vector((0, -0.3, 0.95)).normalized()))
    zmin = min((R @ (p - C0)).z for p in sello_pts)
    ms["Sello"] = Matrix.Translation(Vector((0.3, -0.62, -zmin + 0.006))) @ R.to_matrix().to_4x4() @ Matrix.Translation(-C0)
    fin = con_M(cuerpo, ms)
    MS = {h: fin[h] for h in ms}

    def qp(h, dz_=0.0, M=None):
        """La pose de una pieza en su sitio final (o con la matriz M) subida dz_ m."""
        M = Matrix.Translation(Vector((0, 0, dz_))) @ (M if M is not None else ms[h])
        return con_M(cuerpo, {h: M})[h]

    def ladeado(h, grados, eje, desplaza):
        """El sitio final de la pieza, ladeada `grados` sobre `eje` (por su centro) y corrida `desplaza` m: el sello que
        aún rueda antes de quedarse plano."""
        pts = sello_pts if h == "Sello" else [v.co.copy() for v in verts_de(h)]
        c = ms[h] @ (sum(pts, Vector()) / len(pts))
        Rl = Quaternion(Vector(eje).normalized(), math.radians(grados)).to_matrix().to_4x4()
        M = Matrix.Translation(c + Vector(desplaza)) @ Rl @ Matrix.Translation(-c) @ ms[h]
        zs = [(M @ p).z for p in pts]
        return Matrix.Translation(Vector((0, 0, max(0.0, 0.004 - min(zs))))) @ M

    def suelta(k, signo=1.0):
        return {k_: v for k_, v in sin_cabeza(placas_sueltas(k, signo)).items()}

    brazos_inertes = {"RightArm": {"Y": 6, "X": -8}, "LeftArm": {"Y": -6, "X": -8}, "RightForeArm": {"X": -4},
                      "LeftForeArm": {"X": -4}, "Garras.R": {"X": -6}, "Garras.L": {"X": -6}}
    claves = {
        0: {},
        # Sacudida: el sello se agita, las placas castañetean, la cabeza tiembla.
        4: {"Spine": {"X": -6, "Y": 3}, "Spine1": {"X": -4, "Z": 3}, "Head": {"X": -8, "Z": 6}, "Sello": {"X": -10, "Z": 5},
            "Rama": {"Y": -6}, **suelta(0.55)},
        7: {"Spine": {"X": 3, "Y": -4}, "Spine1": {"X": 2, "Z": -3}, "Head": {"X": 2, "Z": -7}, "Sello": {"X": 6, "Z": -5},
            "Rama": {"Y": 4}, **suelta(0.45, -1.0)},
        10: {"Spine": {"X": -4, "Y": 3}, "Spine1": {"X": -3, "Z": 2}, "Head": {"X": -6, "Z": 5}, "Sello": {"X": -8, "Z": 3},
             "Rama": {"Y": -4}, **suelta(0.5)},
        13: {"Spine": {"X": 2, "Y": -2}, "Spine1": {"X": 1, "Z": -2}, "Head": {"X": 0, "Z": -4}, "Sello": {"X": 4, "Z": -2},
             "Rama": {"Y": 2}, **suelta(0.3, -1.0)},
        # Un último espasmo de los brazos y caen inertes: las garras golpean el suelo.
        16: {"Spine": {"X": -4}, "Spine1": {"X": -3}, "Head": {"X": -10}, "Sello": {"X": -4},
             "RightArm": {"Y": 24, "X": -24}, "LeftArm": {"Y": -24, "X": -24}, "RightForeArm": {"X": -20}, "LeftForeArm": {"X": -24},
             "Garras.R": {"X": 22}, "Garras.L": {"X": 22}, **suelta(0.3)},
        22: {"loc": (0.0, 0.0, -0.012), "Spine": {"X": 8}, "Spine1": {"X": 6}, "Head": {"X": 10}, "Sello": {"X": 2},
             **brazos_inertes, **suelta(0.2, -1.0)},
        25: {"loc": (0.0, 0.0, -0.006), "Spine": {"X": 6}, "Spine1": {"X": 5}, "Head": {"X": 8},
             **sobre(brazos_inertes, {"RightArm": {"Y": 9, "X": -12}, "LeftArm": {"Y": -9, "X": -12}})},
        # Ceden las rodillas y el tronco cae hacia delante con peso.
        28: {"loc": (0.0, 0.0, -0.035), "Spine": {"X": 10}, "Spine1": {"X": 7}, "Head": {"X": 12},
             "LeftUpLeg": {"X": -14}, "LeftLeg": {"X": 26}, "RightUpLeg": {"X": -12}, "RightLeg": {"X": 28}, **brazos_inertes},
        34: {"loc": (0.0, -0.02, -0.11), "Spine": {"X": 26, "Z": -2}, "Spine1": {"X": 20}, "Head": {"X": 14},
             "LeftUpLeg": {"X": -54, "Y": -12}, "LeftLeg": {"X": 82}, "RightUpLeg": {"X": -48, "Y": 10}, "RightLeg": {"X": 86},
             "RightArm": {"Y": 34, "X": -58}, "LeftArm": {"Y": -32, "X": -58}, "Rama": {"Y": -10, "X": 8}, "Sello": {"X": 10},
             **suelta(0.3)},
        40: {**cuerpo, "loc": (cuerpo["loc"][0], cuerpo["loc"][1], cuerpo["loc"][2] + 0.03), **suelta(0.25, -1.0)},
        42: {**cuerpo, **suelta(0.4)},
        44: {**cuerpo, "loc": (cuerpo["loc"][0], cuerpo["loc"][1], cuerpo["loc"][2] + 0.018),
             "Spine": dict(cuerpo["Spine"], X=cuerpo["Spine"]["X"] - 3), **suelta(0.3, -1.0)},
        46: {**cuerpo, **suelta(0.15)},
    }
    # Espalda y vientre siguen pegadas al tronco caído (un caparazón); el resto se desprende de una en una: sigue en su
    # sitio, se despega y sube, cae, rebota y se asienta.
    claves[46].update({"Placas.Espalda": {"X": 6, "L": (0, 0.01, 0)}, "Placas.Vientre": {"X": -8}})
    for h, a in ORDEN_CAIDA:
        claves.setdefault(a - 6, {})[h] = {"L": (0, 0, 0)} if h.startswith("Placas") and h in PLACAS_HUESOS else {}
        claves.setdefault(a - 3, {})[h] = qp(h, dz_=0.17)
        if h == "Sello":
            # Cae de canto, rueda un poco y se queda plano.
            claves.setdefault(a, {})[h] = qp(h, M=ladeado(h, 55.0, (1, 0.4, 0), (-0.06, 0.05, 0.0)))
            claves.setdefault(a + 2, {})[h] = qp(h, dz_=0.02, M=ladeado(h, 30.0, (1, 0.4, 0), (-0.035, 0.03, 0.0)))
            claves.setdefault(a + 4, {})[h] = qp(h, M=ladeado(h, 12.0, (1, 0.4, 0), (-0.012, 0.01, 0.0)))
            claves.setdefault(a + 6, {})[h] = MS[h]
        else:
            claves.setdefault(a, {})[h] = qp(h, dz_=0.0)
            claves.setdefault(a + 2, {})[h] = qp(h, dz_=0.035)
            claves.setdefault(a + 4, {})[h] = MS[h]
            claves.setdefault(a + 5, {})[h] = qp(h, dz_=0.007)
            claves.setdefault(a + 6, {})[h] = MS[h]
        claves.setdefault(LARGO_DESARMADA, {})[h] = MS[h]
    # Desde que está en el suelo, el cuerpo no se mueve: en cada clave posterior va entero (así nada interpola raro).
    for f in sorted(claves):
        if f < 46:
            continue
        claves[f] = {**{k: v for k, v in cuerpo.items()}, **claves[f]}
        claves[f].setdefault("Placas.Espalda", {"X": 6, "L": (0, 0.01, 0)})
        claves[f].setdefault("Placas.Vientre", {"X": -8})
    return accion_c(rig, "Desarmada", LARGO_DESARMADA, claves, False)


DESARMADA_HUESOS = list(CAIDAS) + ["Rama", "Rama2", "Sello"]
CLIPS["Desarmada"] = clip_desarmada()

# ---- Emerger (27 f = 0,9 s): sale del mojón encogida (el script la sube 1,2 m) y se despliega al final: brazos que
# se abren, placas que se ahuecan y un asentamiento con crujido. Acaba en el reposo (= primer fotograma de Latente).
ENCOGIDA = {"loc": (0.0, 0.02, 0.0), "Spine": {"X": 22}, "Spine1": {"X": 18}, "Head": {"X": 20},
            "RightShoulder": {"Y": -8}, "RightArm": {"X": -34, "Y": -12}, "RightForeArm": {"X": -70}, "Garras.R": {"X": -36},
            "LeftShoulder": {"Y": 8}, "LeftArm": {"X": -36, "Y": 14}, "LeftForeArm": {"X": -80}, "Garras.L": {"X": -36},
            "LeftUpLeg": {"X": -50}, "LeftLeg": {"X": 90}, "RightUpLeg": {"X": -50}, "RightLeg": {"X": 90},
            "LeftFoot": {"X": -20}, "RightFoot": {"X": -20},
            "Placas.Hombro.R": {"Y": -10, "L": (0, 0, 0)}, "Placas.Hombro.L": {"Y": 10, "L": (0, 0, 0)},
            "Placas.Pecho.R": {"X": 8, "L": (0, 0, 0)}, "Placas.Pecho.L": {"X": 8, "L": (0, 0, 0)},
            "Placas.Espalda": {"X": -8, "L": (0, 0, 0)}, "Placas.Faldon.R": {"Y": -8}, "Placas.Faldon.L": {"Y": 8},
            "Placas.Cola": {"X": -8}, "Rama": {"Y": -10, "X": 10}, "Rama2": {"Y": 8}, "Sello": {}}
ABIERTA = {"loc": (0.0, 0.0, 0.025), "Spine": {"X": -8}, "Spine1": {"X": -6}, "Head": {"X": -12},
           "RightShoulder": {"Y": 6}, "RightArm": {"X": -18, "Y": 34}, "RightForeArm": {"X": -14}, "Garras.R": {"X": 34},
           "LeftShoulder": {"Y": -6}, "LeftArm": {"X": -16, "Y": -40}, "LeftForeArm": {"X": -18}, "Garras.L": {"X": 34},
           "LeftUpLeg": {"X": -4}, "LeftLeg": {"X": 4}, "RightUpLeg": {"X": -4}, "RightLeg": {"X": 4},
           "LeftFoot": {}, "RightFoot": {},
           "Placas.Hombro.R": {"Y": 18, "L": (-0.01, 0, 0.01)}, "Placas.Hombro.L": {"Y": -18, "L": (0.01, 0, 0.01)},
           "Placas.Pecho.R": {"X": -12, "L": (0, -0.01, 0)}, "Placas.Pecho.L": {"X": -12, "L": (0, -0.01, 0)},
           "Placas.Espalda": {"X": 12, "L": (0, 0.01, 0)}, "Placas.Faldon.R": {"Y": 14}, "Placas.Faldon.L": {"Y": -14},
           "Placas.Cola": {"X": 12}, "Rama": {"Y": 8, "X": -6}, "Rama2": {"Y": -8}, "Sello": {"X": -6}}
CLIPS["Emerger"] = accion_c(rig, "Emerger", 27, {
    0: ENCOGIDA,
    8: sobre(ENCOGIDA, {"Spine": {"X": 18}, "Head": {"X": 14}, "Rama": {"Y": -6, "X": 6}}),
    14: sobre(ENCOGIDA, {"Spine": {"X": 8}, "Spine1": {"X": 8}, "Head": {"X": 4}, "RightArm": {"X": -24, "Y": 6},
                         "LeftArm": {"X": -24, "Y": -8}, "RightForeArm": {"X": -40}, "LeftForeArm": {"X": -44},
                         "LeftUpLeg": {"X": -24}, "LeftLeg": {"X": 44}, "RightUpLeg": {"X": -24}, "RightLeg": {"X": 44}}),
    18: ABIERTA,
    22: {"loc": (0.0, 0.0, -0.02), "Spine": {"X": 5}, "Spine1": {"X": 3}, "Head": {"X": 4},
         "RightShoulder": {}, "RightArm": {"X": 4, "Y": 4}, "RightForeArm": {"X": 4}, "Garras.R": {"X": -8},
         "LeftShoulder": {}, "LeftArm": {"X": 4, "Y": -4}, "LeftForeArm": {"X": 2}, "Garras.L": {"X": -8},
         "LeftUpLeg": {"X": -10}, "LeftLeg": {"X": 18}, "RightUpLeg": {"X": -10}, "RightLeg": {"X": 18},
         "Placas.Hombro.R": {"Y": -3, "L": (0, 0, 0)}, "Placas.Hombro.L": {"Y": 3, "L": (0, 0, 0)},
         "Placas.Pecho.R": {"X": 2, "L": (0, 0, 0)}, "Placas.Pecho.L": {"X": 2, "L": (0, 0, 0)},
         "Placas.Espalda": {"X": -2, "L": (0, 0, 0)}, "Placas.Faldon.R": {}, "Placas.Faldon.L": {},
         "Placas.Cola": {}, "Rama": {"Y": -3}, "Rama2": {"Y": 2}, "Sello": {"X": 2}},
    24: {"Head": {"X": -2, "Z": 3}, "Rama": {"Y": 2}, "Spine": {"X": -1}},
}, False)

# ---- asentado: en las claves, la cadera sube hasta que ningún pie atraviese el suelo; Desarmada, el cuerpo entero.
for _n in ("Caminar", "Cargar", "Golpe", "Recuperar", "CargarBarrido", "Barrido", "RecuperarBarrido", "Aturdida"):
    asentar_clip(CLIPS[_n])
poner_accion(rig, CLIPS["Desarmada"], LARGO_DESARMADA)
_caidos = {v.index for h in DESARMADA_HUESOS if h in malla.vertex_groups for v in verts_de(h)}
_zmin = min(p.z for i, p in enumerate(puntos_de_malla()) if i not in _caidos)
print(f"[desarmada] cuerpo final: z mínima {_zmin:.3f} (sin las piezas sueltas) → se sube {max(0.0, -_zmin):.3f} m")
if _zmin < -0.003:
    bpy.data.actions.remove(CLIPS["Desarmada"])
    CLIPS["Desarmada"] = clip_desarmada(-_zmin)
asentar_clip(CLIPS["Desarmada"], hasta=40)   # hasta tocar el suelo; después, las piezas sueltas van en absoluto
reposo_rig(rig)

# ---------------------------------------------------------------- piezas del ataque (CortezaRaices.fbx)
# Mallas sueltas, sin esqueleto, en la colección «CortezaRaices» (otro FBX). Misma convención que el cuerpo: el frente de
# la Corteza es −Y (en Unity, +Z). Unity (CortezaRoots) las sube, tiembla y hunde por código; aquí están en su sitio de
# reposo, colocadas sobre la zona que daña cada ataque:
# - raíces: franja de 1,6 m por delante y 0,9 m de ancho (Corteza.strikeReach / strikeHalfWidth);
# - barrido: abanico de 1,45 m de radio y ±110° (Corteza.sweepRadius / sweepHalfAngle).
# Las raíces y puntas tienen el origen en el centro de su base, en el suelo (z = 0); grietas y terrones, en el centro de
# la Corteza. Fuera del modo «ataque» no salen en los renders (hide_render).

MATERIALES_RAICES = dict(MATERIALES, TierraGrieta=color("#20160f"), TierraRemovida=color("#6a4a33"),
                         PuntaClara=color("#cbbba0"))   # madera blanqueada: las puntas que asoman y las de las raíces
HUESO_SUELTO = {"Pieza": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.1), None)}
COL_RAICES = bpy.data.collections.new("CortezaRaices")
bpy.context.scene.collection.children.link(COL_RAICES)
PIEZAS = {}      # nombre: objeto
DATOS_PIEZAS = {}  # nombre: (base, alto, radio)


def mat_pieza(clave):
    mat = bpy.data.materials.get(clave)
    if mat:
        return mat
    valor = MATERIALES_RAICES[clave]
    col, brillo = (tuple(valor[0]), float(valor[1])) if isinstance(valor[0], (tuple, list)) else (tuple(valor), 0.0)
    mat = bpy.data.materials.new(clave)
    mat.diffuse_color = (*col, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    if brillo > 0:
        bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
        bsdf.inputs["Emission Strength"].default_value = brillo
    return mat


def pieza(constructor, nombre, ubicacion=(0.0, 0.0, 0.0)):
    """El bmesh de `constructor` como objeto suelto de COL_RAICES, con el origen en `ubicacion` (la malla se hizo con el
    origen ya ahí: coordenadas locales)."""
    bm = constructor.bm
    usados = sorted({f.material_index for f in bm.faces})
    claves = list(constructor.materiales)
    nuevo = {old: k for k, old in enumerate(usados)}
    for f in bm.faces:
        f.material_index = nuevo[f.material_index]
    mesh = bpy.data.meshes.new(nombre)
    bm.to_mesh(mesh)
    bm.free()
    for old in usados:
        mesh.materials.append(mat_pieza(claves[old]))
    obj = bpy.data.objects.new(nombre, mesh)
    COL_RAICES.objects.link(obj)
    obj.location = Vector(ubicacion)
    obj.hide_render = True
    PIEZAS[nombre] = obj
    return obj


def radio_en(radios, t):
    """Radio del tubo a la fracción t de su largo (los radios dados en puntos repartidos por igual)."""
    n = len(radios) - 1
    i = min(n - 1, int(t * n))
    u = t * n - i
    return radios[i] * (1 - u) + radios[i + 1] * u


def raiz_gruesa(nombre, base, alto, r0, hacia, semilla, ramitas=2, hebras=3):
    """Raíz de ataque, como los brazos de la Corteza: `hebras` raíces trenzadas alrededor de un alma oscura, que salen
    del suelo con la base abierta en contrafuerte (sigue 0,09 m por debajo), suben curvándose hacia `hacia` con la punta
    algo vencida hacia delante y se separan arriba en puntas de madera blanqueada (la punta partida); raicillas cortas."""
    c = Personaje(nombre, HUESO_SUELTO, MATERIALES_RAICES)
    rr = random.Random(semilla)
    d = Vector((hacia[0], hacia[1], 0.0)).normalized()
    lado = Vector((-d.y, d.x, 0.0))
    ph = rr.uniform(0, 6.28)
    n = 12
    P = []
    for i in range(n):
        t = i / (n - 1)
        off = d * (alto * 0.48 * t ** 1.5) + lado * (alto * 0.08 * math.sin(t * 3.0 + ph))
        off += Vector((0, -1, 0)) * (alto * 0.07 * max(0.0, (t - 0.75) / 0.25) ** 2)
        P.append(Vector((off.x, off.y, -0.09 + (alto + 0.09) * t)))
    T, N, B = marco_transportado(P)
    envolvente = [1.75, 1.22, 1.0, 0.92, 0.8, 0.62, 0.34, 0.0]

    def env(t):
        return radio_en(envolvente, t) * r0
    vueltas = rr.uniform(0.8, 1.2) * (1 if rr.random() < 0.5 else -1)
    fase = rr.uniform(0, 6.28)
    for k in range(hebras):
        fin = 1.0 - 0.07 * k                        # cada hebra acaba a una altura: la punta se abre en púas
        pts, rads = [], []
        for i in range(n):
            t = i / (n - 1) * fin
            # Punto del eje a la fracción t (interpolado entre muestras).
            x = t * (n - 1)
            i0 = min(n - 2, int(x))
            e = P[i0].lerp(P[i0 + 1], x - i0)
            nn = N[i0].lerp(N[i0 + 1], x - i0).normalized()
            bb = B[i0].lerp(B[i0 + 1], x - i0).normalized()
            phi = 2 * math.pi * (vueltas * t + k / hebras) + fase
            abre = 0.035 * max(0.0, (t - 0.8) / 0.2) ** 1.5   # arriba las hebras se separan
            pts.append(e + (nn * math.cos(phi) + bb * math.sin(phi)) * (env(t) * 0.5 + abre))
            rads.append(env(t) * 0.58 * (1.0 + 0.12 * math.sin(7 * t + k * 2.0)) + (0.012 if i < n - 1 else 0.0))
        rads[-1] = 0.0
        hebra = c.tubo(f"{nombre}Hebra{k}", pts, rads, "Raiz", ["Pieza"], seg=8, pasos=2, tapas=("plana", "punta"),
                       deformar=lambda t, a, k=k: (math.cos(a) * 0.004 * math.sin(3 * a + 5 * t + k),
                                                   math.sin(a) * 0.004 * math.sin(3 * a + 5 * t + k)))
        c.pintar(hebra, "PuntaClara", lambda q: alto * 0.8 - q.z)
        # Junta oscura de la hebra (se lee el trenzado): una raya por su cara de fuera.
        vp = []
        for i in range(1, n - 3):
            q0, q1 = pts[i], P[min(i, n - 1)]
            dq = (q0 - q1)
            dq = dq.normalized() if dq.length > 1e-6 else Vector((1, 0, 0))
            vp.append(q0 + dq * rads[i] * 0.93)
        c.tubo(f"{nombre}Veta{k}", vp, [0.0055] * (len(vp) - 1) + [0.0], "RaizOscura", ["Pieza"], seg=4, pasos=1,
               tapas=("plana", "punta"))
    c.tubo(f"{nombre}Alma", P[:-2], [env(i / (n - 1)) * 0.6 for i in range(n - 2)], "RaizOscura", ["Pieza"], seg=7, pasos=2,
           tapas=("plana", "redonda"))
    # Raicillas: cortas, se abren hacia fuera y arriba, con la punta clara.
    for k in range(ramitas):
        t = 0.25 + 0.22 * k + rr.uniform(-0.04, 0.04)
        i = int(t * (n - 1))
        phi = fase + 2.4 * k + 1.0
        dirn = (N[i] * math.cos(phi) + B[i] * math.sin(phi)).normalized()
        r = env(t)
        b0 = P[i] + dirn * r * 0.75
        dd = (dirn * 0.75 + Vector((0, 0, 0.55))).normalized()
        largo = alto * rr.uniform(0.2, 0.28)
        q1 = b0 + dd * largo * 0.55
        q2 = q1 + (dd + Vector((0, 0, 0.35)) + dirn * 0.2).normalized() * largo * 0.45
        ram = c.tubo(f"{nombre}Raicilla{k}", [b0, q1, q2], [r * 0.34, r * 0.2, 0.0], "Raiz", ["Pieza"], seg=7, pasos=3,
                     tapas=("plana", "punta"))
        dl = (q2 - b0).normalized()
        c.pintar(ram, "PuntaClara", lambda q, b0=b0, dl=dl, L=(q2 - b0).length: (b0 - q).dot(dl) + L * 0.72)
    obj = pieza(c, nombre, base)
    DATOS_PIEZAS[nombre] = (Vector(base), alto, r0)
    return obj


def punta_aviso(nombre, base, alto, r0, hacia, semilla):
    """Punta pequeña de raíz que asoma en el aviso: clara, curvada, con la base de corteza."""
    c = Personaje(nombre, HUESO_SUELTO, MATERIALES_RAICES)
    rr = random.Random(semilla)
    d = Vector((hacia[0], hacia[1], 0.0)).normalized()
    pts = [Vector((0, 0, -0.05)), d * alto * 0.05 + Vector((0, 0, alto * 0.35)), d * alto * 0.2 + Vector((0, 0, alto * 0.75)),
           d * alto * 0.36 + Vector((0, 0, alto))]
    radios = [r0 * 1.2, r0, r0 * 0.55, 0.0]
    fase = rr.uniform(0, 6.28)
    t_ = c.tubo(f"{nombre}T", pts, radios, "Raiz", ["Pieza"], seg=9, pasos=3, tapas=("plana", "punta"),
                deformar=lambda t, a: (math.cos(a) * radio_en(radios, t) * 0.14 * math.sin(4 * a + fase),
                                       math.sin(a) * radio_en(radios, t) * 0.14 * math.sin(4 * a + fase)))
    c.pintar(t_, "PuntaClara", lambda q: alto * 0.3 - q.z)
    obj = pieza(c, nombre, base)
    DATOS_PIEZAS[nombre] = (Vector(base), alto, r0)
    return obj


def quebrar(puntos, salto, semilla, pasos=3):
    """Línea quebrada: cada tramo partido en `pasos` con desvíos laterales de hasta `salto` m (grieta en la tierra)."""
    rr = random.Random(semilla)
    P = [Vector((p[0], p[1], 0.0)) for p in puntos]
    out = [P[0]]
    for a, b in zip(P, P[1:]):
        t_ = (b - a)
        perp = Vector((-t_.y, t_.x, 0.0)).normalized() if t_.length > 1e-9 else Vector((1, 0, 0))
        for k in range(1, pasos + 1):
            q = a.lerp(b, k / pasos)
            if k < pasos:
                q = q + perp * rr.uniform(-salto, salto)
            out.append(q)
    return out


def franja(c, nombre, puntos, anchos, mat, z_arriba, z_abajo=-0.012, solo_arriba=False):
    """Tira con relieve por la línea `puntos` (z = 0): cara de arriba a `z_arriba`, costados hasta `z_abajo` y tapas
    (con `solo_arriba`, solo la cara de arriba: una mancha plana)."""
    vs, caras = [], []
    n = len(puntos)
    filas = []
    for i, (p, w) in enumerate(zip(puntos, anchos)):
        a_, b_ = puntos[max(i - 1, 0)], puntos[min(i + 1, n - 1)]
        t_ = (b_ - a_)
        t_ = t_.normalized() if t_.length > 1e-9 else Vector((1, 0, 0))
        perp = Vector((-t_.y, t_.x, 0.0)) * max(w, 0.0015) * 0.5
        fila = [c.bm.verts.new(p + perp + Vector((0, 0, z_arriba))), c.bm.verts.new(p - perp + Vector((0, 0, z_arriba))),
                c.bm.verts.new(p - perp + Vector((0, 0, z_abajo))), c.bm.verts.new(p + perp + Vector((0, 0, z_abajo)))]
        filas.append(fila)
        vs.extend(fila)
    for f0, f1 in zip(filas, filas[1:]):
        for k in range(1 if solo_arriba else 4):
            j = (k + 1) % 4
            try:
                caras.append(c.bm.faces.new((f0[k], f1[k], f1[j], f0[j])))
            except ValueError:
                pass
    for fila, rev in (() if solo_arriba else ((filas[0], False), (filas[-1], True))):
        try:
            caras.append(c.bm.faces.new(list(reversed(fila)) if not rev else fila))
        except ValueError:
            pass
    parte = c._parte(nombre, ["Pieza"])
    c._cerrar(parte, vs, caras, mat, liso=False, recalcular=True)
    return parte


def grieta_doble(c, nombre, puntos, ancho0, ancho1, semilla):
    """Grieta de tierra: tierra removida alrededor, borde oscuro y un alma de luz (material Grieta, el del sello) un poco
    más alta y más fina. Unity enciende y apaga el alma (CortezaRoots)."""
    n = len(puntos)
    anchos = [ancho0 + (ancho1 - ancho0) * (i / max(1, n - 1)) for i in range(n)]
    franja(c, f"{nombre}Tierra", puntos, [w * 2.3 for w in anchos], "TierraRemovida", 0.003, z_abajo=0.0, solo_arriba=True)
    franja(c, f"{nombre}Borde", puntos, anchos, "TierraGrieta", 0.006)
    franja(c, f"{nombre}Luz", puntos, [w * 0.3 for w in anchos], "Grieta", 0.009, z_abajo=0.0)


# ---- raíces gruesas: a lo largo de la franja, alternando lados, cada una distinta.
RAICES_ATAQUE = (   # (x, y, alto, radio de base, hacia)
    (0.04, -0.50, 0.50, 0.090, (0.5, -0.8)),
    (-0.18, -0.70, 0.66, 0.105, (-0.8, -0.5)),
    (0.20, -0.92, 0.74, 0.118, (0.8, -0.45)),
    (-0.12, -1.13, 0.72, 0.112, (-0.7, -0.6)),
    (0.15, -1.34, 0.60, 0.100, (0.6, -0.7)),
    (-0.05, -1.55, 0.47, 0.090, (-0.3, -0.9)),
)
for _i, (_x, _y, _h, _r, _d) in enumerate(RAICES_ATAQUE):
    raiz_gruesa(f"Raiz_{_i}", (_x, _y, 0.0), _h, _r, _d, 300 + _i, ramitas=2 if _h > 0.55 else 1)

PUNTAS_AVISO = (   # (x, y, alto, radio, hacia)
    (0.14, -0.44, 0.12, 0.028, (0.6, -0.6)), (-0.24, -0.58, 0.14, 0.03, (-0.7, -0.4)),
    (0.30, -0.80, 0.15, 0.033, (0.8, -0.3)), (-0.02, -0.86, 0.11, 0.026, (0.2, -0.9)),
    (0.08, -1.06, 0.16, 0.035, (0.5, -0.8)), (-0.27, -1.22, 0.13, 0.03, (-0.8, -0.5)),
    (0.24, -1.45, 0.12, 0.028, (0.7, -0.6)), (-0.14, -1.66, 0.10, 0.025, (-0.4, -0.9)),
)
for _i, (_x, _y, _h, _r, _d) in enumerate(PUNTAS_AVISO):
    punta_aviso(f"Punta_{_i}", (_x, _y, 0.0), _h, _r, _d, 400 + _i)

# ---- Grieta_Raices: la grieta principal sale de entre los brazos clavados y recorre la franja; las ramas llegan a los
# bordes y un contorno quebrado (en varios trozos, no un marco) dibuja el área.
_cg = Personaje("Grieta_Raices", HUESO_SUELTO, MATERIALES_RAICES)
_principal = quebrar([(0.0, -0.27), (0.03, -0.6), (-0.04, -0.95), (0.04, -1.3), (-0.02, -1.72)], 0.035, 11, pasos=4)
grieta_doble(_cg, "Principal", _principal, 0.06, 0.03, 11)
_rr = random.Random(12)
for _k, (_y0, _sx) in enumerate(((-0.36, 1), (-0.48, -1), (-0.66, 1), (-0.8, -1), (-0.98, 1), (-1.12, -1), (-1.3, 1),
                                 (-1.44, -1), (-1.6, 1), (-1.68, -1))):
    _x0 = 0.02 * _sx
    _xe = _sx * _rr.uniform(0.40, 0.48)
    _ye = _y0 - _rr.uniform(0.06, 0.16)
    _linea = quebrar([(_x0, _y0), ((_x0 + _xe) * 0.5, (_y0 + _ye) * 0.5 + _rr.uniform(-0.03, 0.03)), (_xe, _ye)], 0.025, 20 + _k)
    grieta_doble(_cg, f"Rama{_k}", _linea, 0.034, 0.012, 20 + _k)


def contorno_franja(n=44):
    """Contorno redondeado de la franja (algo más ancho que la zona de daño), como superelipse."""
    cx, cy, ax, ay, e = 0.0, -1.0, 0.5, 0.78, 3.2
    out = []
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        c_, s_ = math.cos(a), math.sin(a)
        x = cx + ax * math.copysign(abs(c_) ** (2 / e), c_)
        y = cy + ay * math.copysign(abs(s_) ** (2 / e), s_)
        out.append((x, y))
    return out


_cont = contorno_franja()
_trozos = ((1, 9), (10, 17), (18, 26), (28, 35), (36, 43))   # con huecos entre trozo y trozo
for _k, (_a, _b) in enumerate(_trozos):
    grieta_doble(_cg, f"Contorno{_k}", quebrar(_cont[_a:_b + 1], 0.022, 40 + _k, pasos=2), 0.03, 0.026, 40 + _k)
pieza(_cg, "Grieta_Raices")

# ---- Terrones_Raices: tierra rota alrededor de la base de cada raíz.
_ct = Personaje("Terrones_Raices", HUESO_SUELTO, MATERIALES_RAICES)
_rr = random.Random(13)
for _i, (_x, _y, _h, _r, _d) in enumerate(RAICES_ATAQUE):
    for _k in range(2 if _i in (0, 5) else 3):
        _a = _rr.uniform(0, 6.28)
        _dist = _r * _rr.uniform(1.7, 2.4)
        _s = _rr.uniform(0.03, 0.065)
        _c = Vector((_x + math.cos(_a) * _dist, _y + math.sin(_a) * _dist, _s * 0.25))
        _ct.forma(f"Terron{_i}_{_k}", _c, (_s, _s * _rr.uniform(0.7, 1.0), _s * 0.6), "TierraRemovida" if _k else "TierraGrieta",
                  ["Pieza"], seg=8, anillos=5, deformar=nudoso(0.25, 3.0, 50 + _i * 3 + _k),
                  giro=Matrix.Rotation(_a, 4, "Z"))
pieza(_ct, "Terrones_Raices")

# ---- Grieta_Barrido: abanico de radio 0,35–1,5 m y ±110°: arco exterior quebrado, grietas radiales y un arco medio roto.


def dir_ang(a):
    return Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0.0))


_cb = Personaje("Grieta_Barrido", HUESO_SUELTO, MATERIALES_RAICES)
_arco = [dir_ang(a) * 1.48 for a in range(-112, 113, 8)]
grieta_doble(_cb, "Arco", quebrar(_arco, 0.03, 60, pasos=2), 0.04, 0.04, 60)
for _k, _a in enumerate((-104, -76, -46, -16, 16, 46, 76, 104)):
    _rad = [dir_ang(_a + 3 * math.sin(r * 5)) * r for r in (0.36, 0.7, 1.05, 1.47)]
    grieta_doble(_cb, f"Radial{_k}", quebrar(_rad, 0.025, 70 + _k), 0.026, 0.034, 70 + _k)
for _k, (_a0, _a1) in enumerate(((-98, -54), (-38, 6), (24, 66), (82, 106))):
    _arco_m = [dir_ang(a) * (0.95 + 0.04 * math.sin(a * 0.1)) for a in range(_a0, _a1 + 1, 6)]
    grieta_doble(_cb, f"ArcoMedio{_k}", quebrar(_arco_m, 0.022, 90 + _k, pasos=2), 0.024, 0.02, 90 + _k)
pieza(_cb, "Grieta_Barrido")


def exportar_raices(ruta):
    """CortezaRaices.fbx: las piezas sueltas de COL_RAICES, con las opciones de ejes del cuerpo y sin animaciones."""
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in COL_RAICES.objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = COL_RAICES.objects[0]
    bpy.ops.export_scene.fbx(filepath=ruta, use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE",
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
                             add_leaf_bones=False, bake_anim=False)
    print(f"[raices] FBX: {ruta}")


def unity(p):
    """Un punto de Blender en ejes de Unity (x a su derecha, y arriba, z delante)."""
    return Vector((-p.x, p.z, -p.y))


for _n, _o in PIEZAS.items():
    _pts = [_o.matrix_world @ v.co for v in _o.data.vertices]
    _xs, _ys, _zs = [unity(p).x for p in _pts], [unity(p).y for p in _pts], [unity(p).z for p in _pts]
    _tris = sum(len(p.vertices) - 2 for p in _o.data.polygons)
    _base = unity(_o.location)
    _extra = ""
    if _n in DATOS_PIEZAS:
        _b, _h, _r = DATOS_PIEZAS[_n]
        _extra = f" · base Unity ({_base.x:+.2f}, {_base.z:+.2f}), alto {max(_ys):.3f} m sobre el suelo, radio de base {_r:.3f}"
    print(f"[raices] {_n}: {_tris} triángulos, materiales {[m.name for m in _o.data.materials]}{_extra}; caja Unity "
          f"x {min(_xs):+.2f}…{max(_xs):+.2f}, y {min(_ys):+.3f}…{max(_ys):+.3f}, z {min(_zs):+.2f}…{max(_zs):+.2f}")


# ---------------------------------------------------------------- medidas


def puntos_evaluados(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    pts = [obj.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return pts


def indices_grupo(obj, nombre, minimo=0.5):
    gi = obj.vertex_groups[nombre].index
    return [v.index for v in obj.data.vertices if any(g.group == gi and g.weight >= minimo for g in v.groups)]


def caja(pts):
    xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


reposo_rig(rig)
todo_reposo = puntos_evaluados(malla) + [sello.matrix_world @ v.co for v in sello.data.vertices]
(x0, x1), (y0, y1), (z0, z1) = caja(todo_reposo)
tris_cuerpo = sum(len(p.vertices) - 2 for p in malla.data.polygons)
tris_sello = sum(len(p.vertices) - 2 for p in sello.data.polygons)
print(f"[medidas] reposo: alto {z1:.3f} m (suelo {z0:.3f}), ancho X {x0:.3f}…{x1:.3f} ({x1 - x0:.3f} m), "
      f"fondo Y {y0:.3f}…{y1:.3f} ({y1 - y0:.3f} m); triángulos {tris_cuerpo} + sello {tris_sello} = {tris_cuerpo + tris_sello}")
sc = en_sello(0, 0, W1)
print(f"[medidas] sello: centro de la cara ({sc.x:.3f}, {sc.y:.3f}, {sc.z:.3f}), diámetro {2 * SELLO_R:.3f} m")
def garras_en(act, f):
    """Puntos de las garras de cada lado con la acción en el fotograma f (malla deformada)."""
    poner_accion(rig, act, f)
    pts = puntos_evaluados(malla)
    return {lado: [pts[i] for i in IDX_GARRAS[lado]] for lado in ("R", "L")}


for _nombre in ("Cargar", "Golpe", "Recuperar"):
    _act = CLIPS[_nombre]
    _filas, _bajo = [], []
    for _f in range(int(_act.frame_range[1]) + 1):
        _g = garras_en(_act, _f)
        _zr, _zl = min(p.z for p in _g["R"]), min(p.z for p in _g["L"])
        _yr, _yl = -min(p.y for p in _g["R"]), -min(p.y for p in _g["L"])
        _filas.append(f"f{_f} R z{_zr:+.3f} a{_yr:.2f} · L z{_zl:+.3f} a{_yl:.2f}")
        if _zr < 0.0 and _zl < 0.0:
            _bajo.append(_f)
    print(f"[garras] {_nombre}: las dos bajo tierra en {_bajo}")
    for _fila in _filas:
        print(f"[garras]   {_fila}")
for _nombre in ("CargarBarrido", "Barrido", "RecuperarBarrido"):
    _act = CLIPS[_nombre]
    for _f in range(int(_act.frame_range[1]) + 1):
        _g = garras_en(_act, _f)["R"]
        _p = max(_g, key=lambda q: math.hypot(q.x, q.y))
        _a, _r = angulo_radio(_p)
        _u = unity(_p)
        print(f"[barrido] {_nombre} f{_f}: garra más lejana a {_a:+.1f}° del frente (− = a su derecha), {_r:.3f} m del "
              f"centro, Unity ({_u.x:+.2f}, {_u.z:+.2f}); más baja z {min(q.z for q in _g):+.3f}")
# Desarmada: primer contacto de cada pieza que se desprende (z mínima < 1,2 cm tras despegarse).
_grupo = {h: [v.index for v in verts_de(h)] for h in DESARMADA_HUESOS if h != "Sello"}
for _h, _a in ORDEN_CAIDA:
    _llega = None
    for _f in range(_a - 6, LARGO_DESARMADA + 1):
        poner_accion(rig, CLIPS["Desarmada"], _f)
        if _h == "Sello":
            _z = min((sello.matrix_world @ v.co).z for v in sello.data.vertices)
        else:
            _pts = puntos_evaluados(malla)
            _z = min(_pts[i].z for i in _grupo[_h])
        if _f >= _a - 3 and _z < 0.012:
            _llega = _f
            break
    print(f"[desarmada] {_h}: se despega en f{_a - 6}, toca el suelo en f{_llega} (previsto f{_a}), quieta desde f{_a + 6}")
for nombre, act in CLIPS.items():
    largo = int(act.frame_range[1])
    peor = (9.0, 0)
    for f in range(0, largo + 1):
        poner_accion(rig, act, f)
        z = min(p.z for p in puntos_evaluados(malla))
        zs = min((sello.matrix_world @ v.co).z for v in sello.data.vertices)
        peor = min(peor, (min(z, zs), f))
    print(f"[clips] {nombre}: {largo} f, z mínima {peor[0]:.3f} m (f{peor[1]})")
poner_accion(rig, CLIPS["Desarmada"], LARGO_DESARMADA)
pts = puntos_evaluados(malla) + [sello.matrix_world @ v.co for v in sello.data.vertices]
(dx0, dx1), (dy0, dy1), (dz0, dz1) = caja(pts)
print(f"[desarmada] montón final: alto {dz1:.3f} m, X {dx0:.3f}…{dx1:.3f}, Y {dy0:.3f}…{dy1:.3f}, z mín {dz0:.3f}")
reposo_rig(rig)

# ---------------------------------------------------------------- guardar, exportar y vistas

# Zonas que se comparan a 2× con la hoja (x, y, ancho, alto en px de la hoja; aumento).
ZONAS = {
    "pecho": (130, 360, 230, 220, 2),       # sello, grieta y placas de alrededor (frente)
    "manoR": (10, 545, 170, 220, 2),        # brazo y garras grandes (frente)
    "manoL": (290, 520, 110, 200, 2),       # brazo pequeño, púas y garras (frente)
    "pies": (120, 675, 240, 90, 2),         # patas y dedos (frente)
    "rama": (40, 235, 200, 200, 2),         # rama mayor y musgo del hombro (frente)
    "cima": (150, 300, 230, 120, 2),        # lo alto de la cúpula (frente)
    "espalda": (830, 330, 220, 260, 2),     # placa larga, huecos con luz y musgo (espalda)
    "tresc": (415, 240, 380, 530, 1),       # tres cuartos entero
}
HOJA = {"alto": 1024, "ancho": 1180, "px_por_m": 460.0, "suelo": 750,
        "centros": {"frente": 232, "tresc": 600, "espalda": 940}, "giros": {"tresc": -40.0}}


def exportar_fbx_con(rig, objetos, ruta, animaciones=True):
    """`exportar_fbx` de la base con más objetos: la malla y el sello emparentado al hueso `Sello`."""
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    reposo_rig(rig)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    for o in objetos:
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    opciones = dict(
        filepath=ruta, use_selection=True, object_types={"ARMATURE", "MESH"}, mesh_smooth_type="FACE",
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        add_leaf_bones=False, use_armature_deform_only=True, bake_anim=animaciones,
    )
    if animaciones:
        opciones.update(bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                        bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0)
    bpy.ops.export_scene.fbx(**opciones)
    print(f"[personaje] FBX: {ruta}")


estudio = Estudio()
estudio.vista("//corteza_tresc.png", 512, 1024, HOJA["px_por_m"], suelo_px=HOJA["suelo"], giro=-40.0, renderizar=False)
os.makedirs(os.path.dirname(os.path.abspath(BLEND)), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND))
exportar_fbx_con(rig, [malla, sello], os.path.abspath(FBX), animaciones=True)
FBX_RAICES = os.path.join(os.path.dirname(os.path.abspath(FBX)), "CortezaRaices.fbx")
exportar_raices(FBX_RAICES)


def primer_plano_sello(salida):
    """El detalle del sello de la hoja (arriba a la derecha y el disco suelto) | render de frente del sello."""
    hoja = _leer(HOJA_PNG)[:, :, :3]
    det = hoja[40:405, 1160:1505]
    disco = hoja[690:1010, 1205:1495]
    ruta = os.path.join(tempfile.mkdtemp(prefix="sello_"), "sello.png")
    c = en_sello(0, 0, 0)
    estudio.vista(ruta, 420, 365, 1500.0, centro=(c.x, c.y), giro=0.0, elevacion=4.0, objetivo_z=c.z)
    r = _sobre_fondo(_leer(ruta), estudio.fondo)
    ruta2 = os.path.join(os.path.dirname(ruta), "sello_tresc.png")
    estudio.vista(ruta2, 320, 365, 1500.0, centro=(c.x, c.y), giro=-40.0, elevacion=20.0, objetivo_z=c.z)
    r2 = _sobre_fondo(_leer(ruta2), estudio.fondo)
    alto = 365
    pad = lambda a: np.concatenate([a, np.ones((alto - a.shape[0], a.shape[1], 3), dtype=np.float32) * 0.83], axis=0)  # noqa: E731
    sep = np.ones((alto, 6, 3), dtype=np.float32) * 0.15
    _guardar(np.concatenate([det, sep, pad(disco[:alto]), sep, r, sep, r2], axis=1), salida)
    shutil.rmtree(os.path.dirname(ruta), ignore_errors=True)


if QUE in ("todo", "hoja"):
    vistas = vistas_de_hoja(estudio, VISTAS, "corteza", HOJA)
    montar_comparacion(HOJA_PNG, vistas, HOJA, os.path.join(VISTAS, "cmp_Corteza.jpg"),
                       superpuesta=os.path.join(VISTAS, "cmp_Corteza_contorno.jpg"),
                       recortes={z: (x, y, w, h, os.path.join(VISTAS, f"cmp_Corteza_{z}.jpg"), e)
                                 for z, (x, y, w, h, e) in ZONAS.items()})
    primer_plano_sello(os.path.join(VISTAS, "cmp_Corteza_sello.jpg"))


def tira_poses(poses, salida, ancho=420, alto=560, px_por_m=330.0, columnas=None, centro=(0.0, 0.0), suelo=None):
    """Una imagen por pose [(acción o None, fotograma, giro, elevación, rótulo)]: como `hoja_de_poses` de la base,
    con el encuadre desplazado (para el golpe, que avanza)."""
    carpeta = tempfile.mkdtemp(prefix="poses_")
    rutas = []
    for i, (act, f, g, e) in enumerate(poses):
        if act is None:
            reposo_rig(rig)
        else:
            poner_accion(rig, act, f)
        ruta = os.path.join(carpeta, f"pose_{i:02d}.png")
        estudio.vista(ruta, ancho, alto, px_por_m, centro=centro, suelo_px=suelo or alto * 0.92, giro=g, elevacion=e)
        rutas.append(ruta)
    tira(rutas, salida, fondo=estudio.fondo, columnas=columnas)
    shutil.rmtree(carpeta, ignore_errors=True)
    reposo_rig(rig)


if QUE == "todo":
    C = CLIPS
    # Fila 1: Latente, Emerger (encogida, desplegándose, abierta), Caminar ×2. Fila 2: Cargar ×2, Golpe ×2, Recuperar ×2.
    # Fila 3: Aturdida ×2, Desarmada ×4.
    tira_poses([(C["Latente"], 33, -30, 8), (C["Emerger"], 0, -30, 8), (C["Emerger"], 14, -30, 8), (C["Emerger"], 18, -30, 8),
                (C["Caminar"], 0, -30, 8), (C["Caminar"], 4, -30, 8),
                (C["Cargar"], 6, -30, 8), (C["Cargar"], 24, -30, 8), (C["Golpe"], 2, -60, 8), (C["Golpe"], 4, -60, 8),
                (C["Recuperar"], 14, -60, 8), (C["Recuperar"], 31, -30, 8),
                (C["Aturdida"], 3, -30, 8), (C["Aturdida"], 13, -30, 8), (C["Desarmada"], 10, -30, 8),
                (C["Desarmada"], 20, -30, 8), (C["Desarmada"], 30, -30, 8), (C["Desarmada"], 48, -30, 8)],
               os.path.join(VISTAS, "poses_corteza.jpg"), columnas=6, centro=(0.0, -0.15))
    # El ataque de perfil y con la cámara ISO: reposo, cargar (arriba), golpe f3, f4, f6 y recuperar f20.
    ataque = [(None, 0), (C["Cargar"], 24), (C["Golpe"], 3), (C["Golpe"], 4), (C["Golpe"], 6), (C["Recuperar"], 20)]
    tira_poses([(a, f, -90, 6) for a, f in ataque] + [(a, f, -45, 35) for a, f in ataque],
               os.path.join(VISTAS, "poses_corteza_ataque.jpg"), ancho=420, alto=520, px_por_m=210.0, columnas=6,
               centro=(0.0, -0.7))
    # Pesos al límite.
    extremo = accion_c(rig, "_Extremo", 1, {0: {"RightArm": {"X": -170, "Y": 30}, "RightForeArm": {"X": -60},
                                                "LeftArm": {"Y": -95}, "LeftForeArm": {"X": -70},
                                                "LeftUpLeg": {"X": -60}, "LeftLeg": {"X": 70}, "Head": {"Z": 30, "X": 10},
                                                "Spine": {"X": 15, "Z": -20}, "Spine1": {"Y": 10}}}, False)
    tira_poses([(extremo, 0, 0.0, 6), (extremo, 0, -90.0, 6), (extremo, 0, 160.0, 6)],
               os.path.join(VISTAS, "pesos_extremos.jpg"))
    bpy.data.actions.remove(extremo)

    # Con el gato del juego: de frente lado a lado y, con la cámara ISO y de perfil, el gato a 1,6 m del golpe con la
    # marca del suelo (0,9 × 1,6 m, como «Marca del golpe» en SandboxBuilder.P04.cs).
    gato, gato_malla, _ = cargar_gato(GATO_BLEND)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, -0.8, 0.002))
    marca = bpy.context.active_object
    marca.name = "MarcaGolpe"
    marca.scale = (0.9, 1.6, 1.0)
    for col in marca.users_collection:
        col.objects.unlink(marca)
    estudio.coleccion.objects.link(marca)
    m_aviso = bpy.data.materials.new("_Aviso")
    m_aviso.use_nodes = True
    bs = m_aviso.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color("#e6592a"), 1.0)
    bs.inputs["Emission Color"].default_value = (*color("#e6592a"), 1.0)
    bs.inputs["Emission Strength"].default_value = 0.4
    marca.data.materials.append(m_aviso)
    carpeta = tempfile.mkdtemp(prefix="gato_")
    rutas = []
    # 1) de frente, en reposo, lado a lado.
    marca.hide_render = True
    rig.location.x, gato.location.x = -0.5, 0.5
    bpy.context.view_layer.update()
    reposo_rig(rig)
    estudio.vista(os.path.join(carpeta, "v0.png"), 940, 760, 430.0, suelo_px=700, giro=0.0, elevacion=6.0)
    rutas.append(os.path.join(carpeta, "v0.png"))
    # 2) y 3) golpe (f4) con el gato a 1,6 m, mirándola; ISO del juego y de perfil.
    rig.location.x = 0.0
    gato.location = (0.0, -1.6, 0.0)
    gato.rotation_euler = (0.0, 0.0, math.pi)
    marca.hide_render = False
    poner_accion(rig, CLIPS["Golpe"], 4)
    for i, (g, e, cy) in enumerate(((-45.0, 35.0, -0.8), (-90.0, 6.0, -0.8))):
        ruta = os.path.join(carpeta, f"v{i + 1}.png")
        estudio.vista(ruta, 900, 760, 330.0, centro=(0.0, cy), suelo_px=620 if e > 20 else 690, giro=g, elevacion=e)
        rutas.append(ruta)
    tira(rutas, os.path.join(VISTAS, "corteza_gato.jpg"), fondo=estudio.fondo)
    shutil.rmtree(carpeta, ignore_errors=True)
    reposo_rig(rig)

if QUE == "ataque":
    # Vistas de la v4 (no pisan las de v3): suelo de tierra del sendero para que las grietas se lean y lo enterrado no se
    # vea, y el gato del juego para la escala. Nada de esto está en el .blend ni en los FBX (ya guardados).
    os.makedirs(VISTAS, exist_ok=True)
    C = CLIPS
    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, -0.5, -0.0004))
    suelo = bpy.context.active_object
    suelo.name = "_Suelo"
    for col in suelo.users_collection:
        col.objects.unlink(suelo)
    estudio.coleccion.objects.link(suelo)
    m_suelo = bpy.data.materials.new("_Tierra")
    m_suelo.use_nodes = True
    bsdf = m_suelo.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color("#8a6e4e"), 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
    suelo.data.materials.append(m_suelo)
    gato, gato_malla, _ = cargar_gato(GATO_BLEND)
    REPOSO_PIEZAS = {n: o.location.copy() for n, o in PIEZAS.items()}

    def piezas(raices=False, puntas=False, grieta=False, terrones=False, abanico=False, asomar=None):
        """Qué piezas se ven; con `asomar` (m), las puntas bajan hasta asomar solo eso."""
        for n, o in PIEZAS.items():
            o.location = REPOSO_PIEZAS[n].copy()
            ver = ((raices and n.startswith("Raiz_")) or (puntas and n.startswith("Punta_")) or (grieta and n == "Grieta_Raices")
                   or (terrones and n == "Terrones_Raices") or (abanico and n == "Grieta_Barrido"))
            o.hide_render = not ver
            if ver and asomar is not None and n.startswith("Punta_"):
                o.location.z = -(DATOS_PIEZAS[n][1] - asomar)

    def coloca_gato(x, y, giro, visible=True):
        gato.location = (x, y, 0.0)
        gato.rotation_euler = (0.0, 0.0, math.radians(giro))
        gato.hide_render = gato_malla.hide_render = not visible
        bpy.context.view_layer.update()

    def tira_v4(tomas, salida, ancho, alto, px_por_m, centro, suelo_px, columnas=None):
        """Una imagen por toma [(acción o None, fotograma, giro, elevación, preparar)]: `preparar()` pone piezas y gato."""
        carpeta = tempfile.mkdtemp(prefix="v4_")
        rutas = []
        for i, (act, f, g, e, preparar) in enumerate(tomas):
            preparar()
            if act is None:
                reposo_rig(rig)
            else:
                poner_accion(rig, act, f)
            ruta = os.path.join(carpeta, f"t_{i:02d}.png")
            if e > 80:
                estudio.vista(ruta, ancho, alto, px_por_m, centro=centro, suelo_px=alto / 2, giro=g, elevacion=e, objetivo_z=0.0)
            else:
                estudio.vista(ruta, ancho, alto, px_por_m, centro=centro, suelo_px=suelo_px, giro=g, elevacion=e)
            rutas.append(ruta)
        tira(rutas, salida, fondo=estudio.fondo, columnas=columnas)
        shutil.rmtree(carpeta, ignore_errors=True)
        reposo_rig(rig)

    def ataque():
        piezas(raices=True, grieta=True, terrones=True)
        coloca_gato(0.95, -0.9, -90.0)

    def aviso():
        piezas(puntas=True, grieta=True, asomar=0.05)
        coloca_gato(0.95, -0.9, -90.0)

    def barrido():
        piezas(abanico=True)
        coloca_gato(0.0, -1.85, 180.0)

    def solo():
        piezas()
        coloca_gato(0.0, 0.0, 0.0, visible=False)

    # 1) Raíces brotadas (Cargar f24 = clavada; Golpe f6 = el tirón): ISO del juego, perfil y tres cuartos bajo.
    tira_v4([(C["Cargar"], 24, -45.0, 35.0, ataque), (C["Golpe"], 6, -90.0, 6.0, ataque), (C["Golpe"], 6, -28.0, 12.0, ataque)],
            os.path.join(VISTAS, "raices_ataque.jpg"), 900, 760, 300.0, (0.0, -0.75), 560)
    # 2) El aviso: grietas y puntas asomando 5 cm, raíces escondidas (Cargar f20, empujando).
    tira_v4([(C["Cargar"], 20, -45.0, 35.0, aviso), (C["Cargar"], 20, -20.0, 55.0, aviso)],
            os.path.join(VISTAS, "raices_aviso.jpg"), 900, 760, 300.0, (0.0, -0.75), 560)
    # 3) Barrido con su abanico: ISO arriba y cenital abajo.
    tomas_b = [(C["CargarBarrido"], 27), (C["Barrido"], 3), (C["Barrido"], 6), (C["RecuperarBarrido"], 12)]
    tira_v4([(a, f, -45.0, 35.0, barrido) for a, f in tomas_b] + [(a, f, 0.0, 89.0, barrido) for a, f in tomas_b],
            os.path.join(VISTAS, "barrido.jpg"), 700, 620, 150.0, (0.0, -0.3), 440, columnas=4)
    # 4) Poses del ataque de raíces.
    tira_v4([(C["Cargar"], f, -60.0, 8.0, solo) for f in (6, 10, 24)] + [(C["Golpe"], 6, -60.0, 8.0, solo)]
            + [(C["Recuperar"], f, -60.0, 8.0, solo) for f in (10, 26, 39)],
            os.path.join(VISTAS, "poses_v4.jpg"), 520, 560, 270.0, (0.0, -0.2), 500)
    # 5) Desarmada pieza a pieza.
    tira_v4([(C["Desarmada"], f, -35.0, 22.0, solo) for f in (0, 10, 22, 34, 44, 54, 64, LARGO_DESARMADA)],
            os.path.join(VISTAS, "desarmada_v4.jpg"), 520, 480, 250.0, (0.0, -0.15), 390, columnas=4)
    print(f"[vistas] v4 en {VISTAS}")

comprobar_fbx(os.path.abspath(FBX))
for o in bpy.data.objects:
    if o.parent is not None:
        print(f"[fbx] {o.name}: hijo de {o.parent.name} ({o.parent_type} {o.parent_bone})")
    if o.type == "MESH":
        print(f"[fbx] {o.name}: materiales {[m.name for m in o.data.materials]}")
comprobar_fbx(FBX_RAICES)
for o in bpy.data.objects:
    if o.type == "MESH":
        print(f"[fbx raices] {o.name}: posición {tuple(round(c, 3) for c in o.location)}, materiales {[m.name for m in o.data.materials]}")
