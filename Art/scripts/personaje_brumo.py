"""Brumo, el constructor (El bosque de los olvidados, H8): tejón adulto de 0,95 m, chibi, corpulento y bajo. Versión 2.

Hoja de concepto aprobada: Art/Personajes/conceptos/brumo-v1.png. Base común: Art/scripts/personaje_base.py
(receta en Art/Personajes/LEEME.md). La v1 se conserva en brumo_v1.blend y brumo/Brumo_v1.fbx.

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_brumo.py -- \
        Art/Personajes/brumo/brumo_v2.blend Art/Personajes/fbx/Brumo.fbx Art/Personajes/brumo/vistas [todo|hoja|nada]

`hoja` saca solo las vistas y comparaciones con la hoja; `todo` añade las poses de los clips, la prueba de pesos y
Brumo junto a Mora y al gato; `nada`, solo .blend y FBX.

Medidas tomadas de la hoja (vista de frente: cráneo en la fila 257, suelo en la 819 → 591,6 px/m con 0,95 m hasta
lo alto del cráneo; eje en la columna 216). La cámara mira 4° hacia abajo: lo que está delante sale más bajo en la
imagen (0,07 m por metro), y las cotas de aquí ya lo descuentan.
- cabeza: anchos de frente y de tres cuartos por altura en `CAB_T` (las mejillas, a 0,71 m, son lo más ancho: 0,55 m);
  hocico = bola de 0,245 × 0,19 m unida con suavidad a la cara, con el frente en y −0,326 (no un cono);
- orejas redondas de 0,15 m, centradas en x ±0,138 y z 0,912; la copa rosa se abre hacia fuera (el borde oscuro es
  más ancho por dentro) y tiene el fondo más oscuro;
- franja crema de 0,16 m arriba que se estrecha a 0,097 m entre los ojos; antifaz oscuro a los lados; mejillas gris
  claro con el borde de arriba convexo (de z 0,77 en el costado a 0,695 junto al hocico);
- ojos de 0,044 × 0,074 m a z 0,777 y x ±0,098; cejas asimétricas (punta fuera y abajo, cabo redondo dentro);
- camisa: hombros anchos pegados a la cabeza, manga corta abullonada y remango en banda de 0,07 m de alto y 0,12 m de
  ancho, inclinado 20° (en la hoja, 17° de frente y 16° de espalda), con centro en x ±0,237 y z 0,412;
- manos grandes (0,11 m de ancho; de 0,37 a 0,21 m de alto, x ±0,26), pelo más claro bajo el remango que cae en
  mechones sobre la mano oscura; la derecha es un puño de 0,12 × 0,15 m que rodea el mango;
- pies de 0,19 m de ancho y 0,08 m de alto, con tres dedos (dos surcos) girados hacia fuera;
- cola de 0,14 m de ancho, de z 0,23 a 0,075, con la punta crema en tres pétalos;
- mandil: peto con el borde a 0,48 m, tirantes de 0,06 m con botón de latón en el cabo, bolsillos de 0,17 × 0,145 m.

Las vistas de la hoja no son coherentes entre sí y decide la mayoría: (1) los tirantes bajan en V hasta la cinta, sin
cruzarse; (2) el límite de las mejillas por detrás sigue el frente y la espalda, no los tres cuartos (donde una
franja clara sube por la nuca); (3) la cabeza y las orejas de los tres cuartos están dibujadas un 4 % más grandes;
(4) la cola sale a un lado en los tres cuartos y centrada en la espalda; (5) en la espalda el brazo derecho cuelga
sin mazo, y así se compara (`vistas_brumo`).

Manos y pies: cada dedo es una pieza propia, rígida con `Hand` o `ToeBase`, en una pose fija (puño suelto a la
izquierda, puño cerrado en el mango a la derecha): en los clips no se deforman y el mazo no se despega de los dedos.
Bordes de pelo: `flecos` pone una fila de mechones finos (láminas) sobre la frontera de dos colores.
El mazo y el lápiz son objetos aparte, emparentados a los huesos `RightHand` y `Spine1`: en Unity cuelgan de esos
huesos y se pueden quitar. En la pose de descanso el brazo derecho cuelga y el mango del mazo apunta hacia delante;
todos los clips doblan el codo derecho (`SOSTENER`), así que en el juego el mazo está de pie como en la hoja.
"""

import math
import os
import random
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import personaje_base as base  # noqa: E402
from personaje_base import *  # noqa: E402,F401,F403
from personaje_detalles import panel_detalles  # noqa: E402

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/brumo/brumo_v2.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Brumo.fbx")
VISTAS = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/brumo/vistas")
QUE = args[3] if len(args) > 3 else "todo"
HOJA_PNG = os.path.join(RAIZ, "Art/Personajes/conceptos/brumo-v1.png")
GATO_BLEND = os.path.join(RAIZ, "Art/Gato/gato_animaciones.blend")
MORA_BLEND = os.path.join(RAIZ, "Art/Personajes/mora/mora_v1.blend")

escena_vacia()
AZAR = random.Random(7)

# ---------------------------------------------------------------- materiales (colores de la hoja, sRGB)

MATERIALES = {
    "Pelaje": color("#5e4c46"),        # antifaz, nuca, exterior de las orejas y piernas
    "PelajeMedio": color("#74625a"),   # antebrazos: el pelo más claro bajo el remango
    "PelajeOscuro": color("#4a3b35"),  # manos y pies
    "Surco": color("#382b27"),         # surcos entre los dedos
    "PelajeGris": color("#8a766c"),    # cola
    "Franja": color("#e6d2c0"),        # franja, hocico, cejas y punta de la cola
    "Mejilla": color("#bba696"),       # mejillas gris claro
    "MejillaClara": color("#d1bbaa"),  # transición entre el hocico y la mejilla
    "OrejaDentro": color("#c49e84"),
    "OrejaFondo": color("#9b745f"),    # hueco de la oreja
    "Ojos": color("#3a2418"),
    "Brillo": (color("#ffffff"), 0.6),
    "Nariz": color("#634538"),
    "Boca": color("#45302a"),
    "Camisa": color("#cdb59c"),
    "CamisaClara": color("#dbc0a3"),   # remangos y cuello
    "Cuero": color("#7c4e33"),         # mandil
    "CueroClaro": color("#8c5a3a"),    # bolsillos
    "CueroOscuro": color("#834f38"),   # tirantes, cinta y lazo (más rojizos)
    "Costura": color("#b9844f"),
    "Laton": color("#c9995a"),
    "Madera": color("#c98f5c"),        # mazo
    "MaderaOscura": color("#9c663c"),  # vetas y testas del mazo
    "Lapiz": color("#e2a94c"),
    "Goma": color("#ad5843"),
    "Metal": color("#b8b2a6"),
    "MaderaLapiz": color("#e5c49c"),
    "Mina": color("#4a3c36"),
}

# ---------------------------------------------------------------- esqueleto (el del gato, con las medidas de Brumo)

BRAZO = {"hombro": (0.168, 0.0, 0.47), "codo": (0.212, -0.005, 0.382), "muneca": (0.238, -0.012, 0.305),
         "fin": (0.252, -0.016, 0.205)}   # lado izquierdo (+X)
HUESOS = esqueleto_chibi(
    cadera=0.25, columna=0.30, pecho=0.37, cuello=0.50, base_cabeza=0.56, craneo=0.95,
    clavicula=(0.05, 0.48), hombro=BRAZO["hombro"], codo=BRAZO["codo"], muneca=BRAZO["muneca"], fin_mano=BRAZO["fin"],
    pierna_x=0.117, rodilla=(0.118, -0.004, 0.15), tobillo=(0.12, 0.0, 0.065),
    dedos=(0.122, -0.07, 0.025), punta=(0.122, -0.125, 0.025),
    oreja=((0.13, 0.035, 0.87), (0.15, 0.03, 0.98)),
    cola=((0.0, 0.16, 0.24), (0.0, 0.2, 0.2), (0.0, 0.215, 0.145), (0.0, 0.21, 0.085)),
)

pj = Personaje("Brumo", HUESOS, MATERIALES)
FRENTE = Vector((0, 1, 0))     # proyectar desde delante: hacia +Y
DETRAS = Vector((0, -1, 0))
DERECHA = Vector((1, 0, 0))    # u de la imagen de frente = +X (izquierda de Brumo)
IZQUIERDA = Vector((-1, 0, 0))
ARRIBA = Vector((0, 0, 1))


def tabla(xs, ys, x):
    """Interpolación lineal en una tabla (xs crecientes)."""
    if x <= xs[0]:
        return ys[0]
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return ys[-1]


def tabla_suave(xs, ys, x):
    """Como `tabla`, con tangentes continuas (Hermite): para perfiles sin aristas."""
    n = len(xs)
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = max(k for k in range(n - 1) if xs[k] <= x)

    def m(k):
        if k == 0:
            return (ys[1] - ys[0]) / (xs[1] - xs[0])
        if k == n - 1:
            return (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
        return (ys[k + 1] - ys[k - 1]) / (xs[k + 1] - xs[k - 1])
    h = xs[i + 1] - xs[i]
    t = (x - xs[i]) / h
    return ((2 * t ** 3 - 3 * t * t + 1) * ys[i] + (t ** 3 - 2 * t * t + t) * h * m(i) + (-2 * t ** 3 + 3 * t * t) * ys[i + 1]
            + (t ** 3 - t * t) * h * m(i + 1))


def az(q):
    """Ángulo desde delante (0) hacia el costado (90) y la espalda (180), en grados."""
    return abs(math.degrees(math.atan2(q.x, -q.y)))


def ejes(x, y, z):
    """Giro 4×4 cuyas columnas son los ejes locales (para `forma(giro=...)`; puede ser un marco reflejado)."""
    return Matrix((x, y, z)).transposed().to_4x4()


def bola(d, radios, p=2.0):
    """Punto de un superelipsoide en la dirección `d`: p = 2 es una elipse; más, una caja de esquinas redondas."""
    n = (abs(d.x) ** p + abs(d.y) ** p + abs(d.z) ** p) ** (1.0 / p)
    return Vector((d.x * radios[0] / n, d.y * radios[1] / n, d.z * radios[2] / n))


# ---- mechones sobre la frontera de dos colores


def frontera(parte, clave_a, clave_b):
    """Cadenas de puntos de la frontera entre dos claves de `parte`: [[(punto, hacia_b), ...], ...]."""
    ia, ib = pj._mat(clave_a), pj._mat(clave_b)
    vecinas = {}
    aristas = []
    for e in {e for f in parte.caras() for e in f.edges}:
        if len(e.link_faces) == 2 and {f.material_index for f in e.link_faces} == {ia, ib}:
            fb = next(f for f in e.link_faces if f.material_index == ib)
            medio = (e.verts[0].co + e.verts[1].co) / 2
            aristas.append((e, (fb.calc_center_median() - medio).normalized()))
            for v in e.verts:
                vecinas.setdefault(v, []).append(len(aristas) - 1)
    usadas, cadenas = set(), []
    orden = sorted(vecinas, key=lambda v: len(vecinas[v]))      # los extremos (grado 1), primero
    for inicio in orden:
        while True:
            libre = [i for i in vecinas[inicio] if i not in usadas]
            if not libre:
                break
            v, cadena = inicio, []
            while True:
                libre = [i for i in vecinas[v] if i not in usadas]
                if not libre:
                    break
                i = libre[0]
                usadas.add(i)
                e, lado = aristas[i]
                otro = e.other_vert(v)
                if not cadena:
                    cadena.append((v.co.copy(), lado))
                cadena.append((otro.co.copy(), lado))
                v = otro
            if len(cadena) >= 3:
                cadenas.append(cadena)
    return cadenas


def remuestrear(cadena, paso):
    """Puntos cada `paso` metros a lo largo de la cadena: [(punto, tangente, lado)]."""
    tramos = [(a, b, la, (b - a).length) for (a, la), (b, _lb) in zip(cadena, cadena[1:]) if (b - a).length > 1e-6]
    total = sum(t[3] for t in tramos)
    n = max(1, int(total / paso))
    out, k, acumulado = [], 0, 0.0
    for i in range(n):
        s = (i + 0.5) * total / n
        while k < len(tramos) - 1 and acumulado + tramos[k][3] < s:
            acumulado += tramos[k][3]
            k += 1
        a, b, lado, largo = tramos[k]
        t = min(1.0, max(0.0, (s - acumulado) / largo))
        # Lado promediado con los tramos vecinos: la sierra de la malla no tuerce los mechones.
        lados = [tramos[j][2] for j in range(max(0, k - 2), min(len(tramos), k + 3))]
        out.append((a.lerp(b, t), (b - a).normalized(), sum(lados, Vector()).normalized()))
    return out


def flecos(nombre, sobre, cadenas, clave, huesos, paso=0.009, largo=0.008, ancho=0.011, peine=None, k_peine=0.6,
           separacion=0.0011, meter=0.003, filtro=None, azar=0.45):
    """Fila de mechones finos (5 vértices, pegados a la superficie) que salen de la frontera hacia su lado B: el borde
    de dos colores deja de ser un corte limpio. `peine(p)` → dirección del pelo; `filtro(p)` descarta puntos."""
    partes = sobre if isinstance(sobre, (list, tuple)) else [sobre]
    arbol = pj._bvh(partes)
    verts, caras = [], []
    for cadena in cadenas:
        for p, t, lado in remuestrear(cadena, paso):
            if filtro and not filtro(p):
                continue
            _loc, n, _i, _d = arbol.find_nearest(p)
            if n is None:
                continue
            if n.dot(p - Vector((0, 0.0, 0.75))) < 0 and partes[0].nombre == "Cabeza":
                n = -n
            t = (t - n * t.dot(n)).normalized()
            lado = (lado - n * lado.dot(n) - t * lado.dot(t))
            if lado.length < 1e-6:
                continue
            lado.normalize()
            d = lado
            if peine:
                pe = Vector(peine(p))
                pe = pe - n * pe.dot(n)
                d = lado + pe * k_peine
                d.normalize()
                if d.dot(lado) < 0.28:
                    d = (lado * 0.30 + pe.normalized() * 0.95).normalized()
            L = largo * (1.0 + azar * AZAR.uniform(-1, 1))
            w = ancho * (1.0 + 0.3 * AZAR.uniform(-1, 1))
            fila = []
            for q in (p - t * w * 0.5 - lado * meter, p + t * w * 0.5 - lado * meter, p + t * w * 0.28 + d * L * 0.5,
                      p - t * w * 0.28 + d * L * 0.5, p + d * L):
                loc, nq, _i, _d = arbol.find_nearest(q)
                if nq.dot(n) < 0:
                    nq = -nq
                fila.append(pj.bm.verts.new(loc + nq * separacion))
            nuevas = [pj.bm.faces.new((fila[0], fila[1], fila[2], fila[3])), pj.bm.faces.new((fila[3], fila[2], fila[4]))]
            for f in nuevas:
                f.normal_update()
                if f.normal.dot(n) < 0:
                    f.normal_flip()
            verts.extend(fila)
            caras.extend(nuevas)
    parte = pj._parte(nombre, huesos)
    return pj._cerrar(parte, verts, caras, clave, recalcular=False)


# ---------------------------------------------------------------- cabeza

CAB_C = Vector((0.0, 0.0, 0.754))
CAB_H, CAB_HB = 0.196, 0.189      # del centro al cráneo y a la base
# Secciones de la cabeza medidas en la hoja: (z, semiancho, semifondo, centro en y). Semiancho, de la silueta de
# frente; semifondo y centro, de las dos siluetas de tres cuartos a la misma altura.
ZB_AZ = [0, 24, 28, 34, 43, 56, 74, 90, 104, 118, 135, 152, 165, 180]
ZB_Z = [-0.083, -0.073, -0.062, -0.040, -0.014, 0.011, 0.016, 0.010, -0.008, -0.042, -0.095, -0.17, -0.2, -0.21]
CAB_T = [
    (0.5865, 0.173, 0.130, 0.008), (0.627, 0.232, 0.2080, 0.005), (0.668, 0.2545, 0.240, 0.002), (0.705, 0.2650, 0.249, 0.004),
    (0.735, 0.2685, 0.244, 0.008), (0.771, 0.2540, 0.231, 0.013), (0.811, 0.2305, 0.215, 0.012), (0.87, 0.196, 0.186, 0.010),
    (0.91, 0.1555, 0.146, 0.008), (0.935, 0.1045, 0.098, 0.005),
]
_DZ = [-1.0] + [(z - CAB_C.z) / (CAB_H if z > CAB_C.z else CAB_HB) for z, *_ in CAB_T] + [1.0]
_E = [math.sqrt(1 - dz * dz) for dz in _DZ[1:-1]]
_KX = [0.46] + [r[1] / e for r, e in zip(CAB_T, _E)] + [0.282]
_KY = [0.235] + [r[2] / e for r, e in zip(CAB_T, _E)] + [0.264]
_CY = [0.0] + [r[3] for r in CAB_T] + [0.0]
HOC = {"z": 0.667, "a": 0.125, "c": 0.088, "cb": 0.078, "y": -0.22, "b": 0.103}     # bola del hocico


def smin(a, b, k):
    h = max(0.0, 1.0 - abs(a - b) / k)
    return min(a, b) - h * h * k * 0.25


def cabeza_def(q, d):
    # Azimut concentrado delante (más columnas en la cara y menos en la nuca).
    phi = math.atan2(d.x, -d.y)
    phi -= 0.33 * math.sin(phi)
    e = math.sqrt(max(0.0, 1 - d.z * d.z))
    z = d.z * (CAB_H if d.z > 0 else CAB_HB)
    x = tabla_suave(_DZ, _KX, d.z) * e * math.sin(phi)
    y = tabla_suave(_DZ, _CY, d.z) - tabla_suave(_DZ, _KY, d.z) * e * math.cos(phi)
    za = CAB_C.z + z
    a = abs(math.degrees(math.atan2(x, -y)))
    hondo = tabla_suave(ZB_AZ, ZB_Z, a) + CAB_C.z - za
    cojin = 0.013 * suave(-0.004, 0.030, hondo) * (1 - suave(0.07, 0.15, hondo)) * suave(18, 40, a) * (1 - suave(100, 138, a))
    if cojin > 0:
        r = math.hypot(x, y - tabla_suave(_DZ, _CY, d.z))
        x += cojin * x / r
        y += cojin * (y - tabla_suave(_DZ, _CY, d.z)) / r
    if y < 0.05:
        # Frente algo plana sobre el hocico y cuencas: el «stop» de los tres cuartos.
        y += 0.010 * campana(za, 0.80, 0.06) * suave(0.05, -0.12, y) * campana(x, 0.0, 0.2)
        t = 1.0 - (x / HOC["a"]) ** 2 - ((za - HOC["z"]) / (HOC["c"] if za > HOC["z"] else HOC["cb"])) ** 2
        yb = HOC["y"] - HOC["b"] * math.sqrt(t) if t > 0 else HOC["y"] - 0.06 * t
        y = smin(y, yb, 0.05)
    return (x, y, z)


cabeza = pj.forma("Cabeza", CAB_C, (1, 1, 1), "Pelaje", ["Head"], seg=48, anillos=32, deformar=cabeza_def)


def mejilla(q):
    a = az(q)
    return q.z - tabla_suave(ZB_AZ, ZB_Z, a)


pj.pintar(cabeza, "Mejilla", mejilla)

FR_S = [-180, -110, -87, -80, -71, -61, -49, -30, 0, 30, 67, 85, 100, 116, 126, 150, 180]
FR_W = [0.046, 0.046, 0.0465, 0.0468, 0.0505, 0.0555, 0.0625, 0.0735, 0.0780, 0.0765, 0.0790, 0.0785, 0.0720, 0.0590, 0.0470, 0.036, 0.03]


def franja(q):
    s = math.degrees(math.atan2(q.y, q.z))
    f_franja = abs(q.x) - tabla_suave(FR_S, FR_W, s)
    if -175 < s < -97:      # por debajo de la nariz solo hay hocico
        f_franja = max(f_franja, 0.01)
    zc = HOC["z"] - CAB_C.z
    b = 0.086 if q.z > zc else 0.090
    f_hocico = max((q.x / 0.1225) ** 2 + ((q.z - zc) / b) ** 2 - 1.0, (q.y + 0.1) * 4)
    return min(f_franja, f_hocico * 0.1)


pj.pintar(cabeza, "Franja", franja)


def halo_hocico(q):
    zc = HOC["z"] - CAB_C.z
    b = 0.086 if q.z > zc else 0.090
    return max(math.hypot(q.x / 0.1225, (q.z - zc) / b) - 1.06, (q.y + 0.09) * 4)


pj.pintar(cabeza, "MejillaClara", halo_hocico, sobre="Mejilla")

# Mechones: la crema sobre el antifaz (pelo peinado hacia fuera y abajo; más largo por detrás) y el gris sobre el
# antifaz (peinado hacia atrás y arriba), con algunos mechones oscuros sobre la mejilla.
borde_franja = frontera(cabeza, "Franja", "Pelaje")
flecos("FlecosFranja", cabeza, borde_franja, "Franja", ["Head"], paso=0.0078, largo=0.0085, ancho=0.0055,
       peine=lambda p: (0, 0.2, 1.0), k_peine=2.6, azar=0.7, meter=0.0012,
       filtro=lambda p: p.y < 0.06 and p.z > 0.715)
flecos("FlecosNuca", cabeza, borde_franja, "Franja", ["Head"], paso=0.0105, largo=0.0180, ancho=0.0085,
       peine=lambda p: (0, 0, -1.0), k_peine=2.6, azar=0.6, filtro=lambda p: p.y >= 0.06)
flecos("FlecosMejilla", cabeza, frontera(cabeza, "Mejilla", "Pelaje"), "Mejilla", ["Head"], paso=0.0105, largo=0.0105, ancho=0.0075,
       peine=lambda p: (0.8 * (1 if p.x > 0 else -1), 0.9, 0.2), k_peine=2.4, azar=0.7, filtro=lambda p: p.z > 0.62)

# ---- orejas: copas redondas, por fuera oscuras y por dentro rosadas, abiertas hacia fuera


def oreja(s):
    lado = "L" if s > 0 else "R"
    c = Vector((s * 0.1385, 0.03, 0.911))
    giro = rot("Z", s * 21) @ rot("Y", s * 12)
    R = 0.0765
    cx, cz, ax, azz = s * 0.0115, -0.007, 0.0515, 0.055      # la copa rosa, corrida hacia fuera

    def copa(q, d):
        x, y, z = q
        r = math.hypot((x - cx) / ax, (z - cz) / azz)
        if d.y < 0:
            y += 0.046 * max(0.0, 1.0 - r * r) ** 0.8
            # Pliegue de dentro, junto a la cabeza (el bulto que asoma en los tres cuartos).
            y -= 0.016 * campana(x, -s * 0.018, 0.014) * campana(z, -0.016, 0.022) * max(0.0, 1.0 - r * r)
        return (x, y, z)

    p = pj.forma(f"Oreja{lado}", c, (R * 1.02, 0.034, R), "Pelaje", [f"Oreja.{lado}", "Head"], seg=19, anillos=12, deformar=copa, giro=giro)
    pj.pintar(p, "OrejaDentro", lambda q: max(math.hypot((q.x - cx) / ax, (q.z - cz) / azz) - 1.0, (q.y - 0.02) * 9))
    pj.pintar(p, "OrejaFondo", lambda q: math.hypot((q.x - cx + s * 0.016) / 0.022, (q.z - cz + 0.012) / 0.024) - 1.0, sobre="OrejaDentro")
    return p


orejas = [oreja(1), oreja(-1)]

# ---- cara: ojos, cejas, nariz, boca (proyectados desde delante, como se ven en la hoja)

OJO_Z = 0.777
OJO_X = 0.098


def ovalo(ax, ay, n=20, huevo=0.0):
    return [(ax * math.cos(2 * math.pi * k / n), ay * math.sin(2 * math.pi * k / n) * (1 - huevo * math.sin(2 * math.pi * k / n)))
            for k in range(n)]


for s in (1, -1):
    lado = "L" if s > 0 else "R"
    o = Vector((s * OJO_X, 0.0, OJO_Z))
    pj.calco(f"OjoHalo{lado}", cabeza, ovalo(0.0262, 0.0412), "PelajeMedio", ["Head"], o + Vector((0, 0, -0.002)), separacion=0.0010,
             escalas=(1.0, 0.5))
    pj.calco(f"Ojo{lado}", cabeza, ovalo(0.0225, 0.0375), "Ojos", ["Head"], o, separacion=0.0024, escalas=(1.0, 0.6, 0.2))
    pj.calco(f"Brillo{lado}", cabeza, ovalo(0.0062, 0.0078, 12), "Brillo", ["Head"], o + Vector((-s * 0.006, 0, 0.018)),
             separacion=0.0040, escalas=(1.0, 0.4))
    # Ceja: cabo redondo y grueso por dentro, punta más baja por fuera (proyectada y con un poco de relieve).
    ce = Vector((s * 0.1095, 0.0, 0.8555))
    linea = [(0.0365, -0.0225), (0.030, -0.0165), (0.017, -0.0035), (0.0, 0.0045), (-0.0152, 0.0070), (-0.0280, 0.0035), (-0.0345, 0.0)]
    pj.trazo(f"Ceja{lado}", cabeza, [(s * u, v) for u, v in linea], [0.005, 0.012, 0.0195, 0.0215, 0.0225, 0.020, 0.009], "Franja", ["Head"],
             ce, separacion=0.002, relieve=0.003)

# Nariz: ancha y redonda en lo alto del hocico, con dos orificios.
p_nariz, n_nariz = pj.en_superficie(cabeza, Vector((0, 0, 0.716)), DERECHA, FRENTE)


def nariz_def(q, d):
    x, y, z = q
    x *= 1.0 + 0.13 * d.z
    z *= 1.0 - 0.08 * abs(d.x)
    return (x, y, z)


nariz = pj.forma("Nariz", p_nariz + n_nariz * 0.012, (0.0535, 0.034, 0.0365), "Nariz", ["Head"], seg=20, anillos=12, deformar=nariz_def)
for s in (1, -1):
    pj.calco(f"Orificio{'L' if s > 0 else 'R'}", nariz, [(u * 1.0, v + s * u * 0.25) for u, v in ovalo(0.0095, 0.0062, 12)], "Ojos", ["Head"],
             Vector((s * 0.0265, 0, p_nariz.z - 0.013)), separacion=0.0012, escalas=(1.0, 0.4))
# Boca: sonrisa ancha con las comisuras hacia arriba y raya bajo la nariz.
BOCA_Z = 0.656
pj.trazo("Boca", cabeza, [(-0.067, 0.021), (-0.063, 0.0125), (-0.049, -0.0005), (-0.026, -0.0115), (0.0, -0.0155), (0.026, -0.0115), (0.049, -0.0005),
                          (0.063, 0.0125), (0.067, 0.021)],
         [0.0045, 0.006, 0.0068, 0.0068, 0.0065, 0.0068, 0.0068, 0.006, 0.0045], "Boca", ["Head"], Vector((0, 0, BOCA_Z)), separacion=0.002)
pj.trazo("Filtrum", cabeza, [(0.0, 0.034), (0.0, 0.012), (0.0, -0.014)], [0.0058, 0.0055, 0.005], "Boca", ["Head"],
         Vector((0, 0, BOCA_Z)), separacion=0.0022)

# ---------------------------------------------------------------- cuerpo (bajo la ropa)

TORSO = [
    (0.19, 0.0, 0.0, 0.10, 0.08),
    (0.22, 0.0, 0.0, 0.17, 0.14),
    (0.27, 0.0, 0.0, 0.192, 0.158),
    (0.33, 0.0, 0.0, 0.197, 0.162),
    (0.39, 0.0, 0.0, 0.19, 0.157),
    (0.44, 0.0, 0.004, 0.182, 0.15),
    (0.48, 0.0, 0.008, 0.176, 0.143),
    (0.515, 0.0, 0.01, 0.165, 0.128),
    (0.545, 0.0, 0.012, 0.140, 0.108),
    (0.575, 0.0, 0.012, 0.095, 0.08),
]
torso = pj.loft("Torso", TORSO, "Camisa", ["Hips", "Spine", "Spine1", "Neck"], seg=24, pasos=2)
# Garganta oscura: solo el hueco del cuello, entre las dos solapas.
pj.pintar(torso, "Pelaje", lambda q: max(abs(q.x) - (0.004 + (q.z - 0.524) * 2.0), 0.524 - q.z, q.y + 0.03))


def marco_mano(s):
    """Muñeca, fin y ejes de la mano en reposo: A (muñeca → dedos), U (hacia fuera, el dorso), W (delante, el pulgar)."""
    muneca, fin = (Vector((s * BRAZO[k][0], BRAZO[k][1], BRAZO[k][2])) for k in ("muneca", "fin"))
    A = (fin - muneca).normalized()
    W = Vector((0, -1, 0))
    W = (W - A * W.dot(A)).normalized()
    U = W.cross(A) * s
    U = U if U.x * s > 0 else -U
    return muneca, fin, A, U.normalized(), W


def pelo_mano(lado, parte, clave_huesos):
    """Mechones del antebrazo (claros) sobre la mano oscura."""
    flecos(f"FlecosMano{lado}", parte, frontera(parte, "PelajeMedio", "PelajeOscuro"), "PelajeMedio", clave_huesos, paso=0.0150, largo=0.028,
           ancho=0.021, separacion=0.0013, meter=0.004, azar=0.6)


def dedo(nombre, puntos, radios, huesos, seg=10):
    return pj.tubo(nombre, puntos, radios, "PelajeOscuro", huesos, seg=seg, pasos=2, tapa_k=0.95, tapas=("plana", "redonda"))


def mano_suelta(s):
    """Mano izquierda: zarpa colgando, tres dedos gordos recogidos hacia dentro y el pulgar delante (como la hoja)."""
    lado = "Left" if s > 0 else "Right"
    hueso = f"{lado}Hand"
    muneca, fin, A, U, W = marco_mano(s)
    C = muneca + A * 0.003 + U * 0.021 + W * 0.010

    def P(u, v, w):
        return C + U * u + A * v + W * w

    def palma_def(q, d):
        x, y, z = bola(d, (0.0545, 0.062, 0.069), 2.1)
        return (x - 0.014 * suave(0.1, -1.0, d.z), y, z)
    palma = pj.forma(f"Mano{lado}", C, (1, 1, 1), "PelajeMedio", [hueso, f"{lado}ForeArm"], seg=20, anillos=12, deformar=palma_def,
                     giro=ejes(U, W, -A))
    pj.pintar(palma, "PelajeOscuro", lambda q: q.z - 0.012)
    pelo_mano(lado, palma, [hueso, f"{lado}ForeArm"])
    for k, (w, r, baja) in enumerate(((0.0345, 0.0225, 0.0), (0.0, 0.0240, 0.006), (-0.0345, 0.0220, 0.0))):
        pts = [P(0.018, 0.018, w), P(0.013, 0.045 + baja, w), P(-0.007, 0.062 + baja, w), P(-0.028, 0.058 + baja, w * 0.96), P(-0.037, 0.044 + baja, w * 0.92)]
        dedo(f"Dedo{lado}{k}", pts, [r * 0.95, r, r, r * 0.98, r * 0.85], [hueso])
    dedo(f"Pulgar{lado}", [P(-0.006, 0.000, 0.044), P(-0.026, 0.024, 0.056), P(-0.036, 0.044, 0.052), P(-0.040, 0.051, 0.046)],
         [0.019, 0.0225, 0.0215, 0.018], [hueso])
    return palma


# ---- objeto: medidas del mazo, que la mano derecha comparte
MUNECA_R, FIN_R, A_R, U_R, W_R = marco_mano(-1)
F = (MUNECA_R + FIN_R) / 2 + U_R * 0.004 + Vector((0, -0.004, 0))   # centro del puño, en el eje del mango
H = W_R                                                              # mango, hacia la cabeza del mazo (delante en reposo)
K = (Vector((-1, 0, 0)) * math.cos(math.radians(20)) + A_R * math.sin(math.radians(20)))
K = (K - H * K.dot(H)).normalized()                                  # eje de la cabeza (sale hacia fuera y hacia los dedos)
R_MANGO = 0.0205
MAZO_C = F + H * 0.156
LARGO_CAB, RADIO_CAB = 0.168, 0.056


def puno():
    """Mano derecha: puño cerrado en el mango. Los dedos lo rodean por delante (de fuera hacia dentro) y el pulgar, por
    el otro lado, cierra sobre el índice."""
    hueso = "RightHand"
    Uo = (U_R - H * U_R.dot(H)).normalized()
    Ao = (A_R - H * A_R.dot(H) - Uo * A_R.dot(Uo)).normalized()

    def polar(th, r, w):
        a = math.radians(th)
        return F + (Uo * math.cos(a) + Ao * math.sin(a)) * r + H * w

    def dorso_def(q, d):
        x, y, z = bola(d, (0.053, 0.070, 0.060), 2.2)
        return (x, y, z)
    C = F + Uo * 0.029 - Ao * 0.019 - H * 0.004
    dorso = pj.forma("ManoRight", C, (1, 1, 1), "PelajeMedio", [hueso, "RightForeArm"], seg=20, anillos=12, deformar=dorso_def,
                     giro=ejes(Uo, H, -Ao))
    pj.pintar(dorso, "PelajeOscuro", lambda q: q.z - 0.002 + q.x * 0.85 + q.y * 0.30)
    pelo_mano("Right", dorso, [hueso, "RightForeArm"])
    R = R_MANGO + 0.0195
    for k, (w, r) in enumerate(((0.0385, 0.0245), (-0.0030, 0.0240), (-0.0420, 0.0215))):
        pts = [polar(th, rr, w * kw) for th, rr, kw in ((20, R * 1.0, 0.9), (62, R * 1.06, 1.0), (100, R * 1.04, 1.0), (138, R, 1.0), (172, R * 0.98, 1.0))]
        dedo(f"DedoRight{k}", pts, [r * 0.9, r, r, r, r * 0.88], [hueso])
    # Pulgar: sale de la palma por dentro y cierra junto al índice; de frente asoma a la derecha del mango.
    pts = [F - Uo * 0.012 - Ao * 0.050 + H * 0.010, F - Uo * 0.044 - Ao * 0.032 + H * 0.022, polar(188, R * 1.22, 0.034), polar(158, R * 1.28, 0.046)]
    dedo("PulgarRight", pts, [0.021, 0.0240, 0.0230, 0.019], [hueso])
    return dorso


for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    # Pierna corta y gruesa.
    pierna = pj.tubo(f"Pierna{lado}", [(s * 0.112, 0.0, 0.29), (s * 0.116, -0.002, 0.2), (s * 0.118, -0.004, 0.12), (s * 0.119, -0.004, 0.05)],
                     [0.083, 0.0905, 0.0915, 0.0905], "Pelaje", [f"{lado}UpLeg", f"{lado}Leg", "Hips"], seg=18, pasos=2,
                     tapas=("redonda", "plana"))

    # Pie: bloque redondo y plano por abajo, girado un poco hacia fuera, con tres dedos gordos delante.
    giro_p = s * 12.0
    c_pie = Vector((s * 0.129, -0.020, 0.0435))

    def pie_def(q, d):
        x, y, z = bola(d, (0.0945, 0.098 if d.y > 0 else 0.090, 0.0475), 2.7)
        return (x, y, max(z, -0.042))
    pie = pj.forma(f"Pie{lado}", c_pie, (1, 1, 1), "PelajeOscuro", [f"{lado}Foot", f"{lado}ToeBase"], seg=20, anillos=10, deformar=pie_def)
    for k, (dx, dy, rx, ry, rz, gz) in enumerate(((-0.0455, -0.062, 0.046, 0.046, 0.0400, -4.0), (0.0225, -0.064, 0.037, 0.046, 0.0405, 8.0),
                                                  (0.0630, -0.036, 0.0290, 0.044, 0.0380, 24.0))):
        centro = c_pie + Vector((s * dx, dy, 0.0))
        centro.z = 0.0405

        def dedo_def(q, d, rx=rx, ry=ry, rz=rz):
            x, y, z = bola(d, (rx, ry, rz), 2.5)
            return (x, y, max(z, -0.0390))
        pj.forma(f"DedoPie{lado}{k}", centro, (1, 1, 1), "PelajeOscuro", [f"{lado}ToeBase"], seg=12, anillos=7, deformar=dedo_def,
                 giro=rot("Z", s * gz))
    # Surcos entre los dedos: línea oscura por el frente, de la suela al empeine.
    dedos_pie = [p for p in pj.partes if p.nombre.startswith(f"DedoPie{lado}")]
    for k, (xs_, ang_s) in enumerate(((-0.006, 2.0), (0.0510, 20.0))):
        a = math.radians(ang_s) * s
        hacia = Vector((-math.sin(a), math.cos(a), 0))
        pj.trazo(f"Surco{lado}{k}", dedos_pie, [(0.0, 0.010), (0.0, 0.032), (0.0, 0.054), (0.0, 0.071)], [0.003, 0.0042, 0.0040, 0.0015], "Surco",
                 [f"{lado}ToeBase"], Vector((c_pie.x + s * xs_, c_pie.y - 0.05, 0.0)), derecha=(math.cos(a), math.sin(a), 0), hacia=hacia, separacion=0.0012,
                 pasos=2)
    # Pelo de la pierna sobre el empeine: mechones claros que caen por delante y los lados.
    linea = []
    for th in range(-100, 101, 10):
        a = math.radians(th)
        o = Vector((s * 0.119 + 0.2 * math.sin(a), -0.004 - 0.2 * math.cos(a), 0.074))
        p, n = pj.rayo([pierna, pie], o, (-math.sin(a), math.cos(a), 0))
        if p is not None:
            linea.append((p, Vector((0, 0, -1)) + Vector((math.sin(a), -math.cos(a), 0)) * 0.6))
    flecos(f"FlecosPie{lado}", [pierna, pie], [linea], "Pelaje", [f"{lado}Foot", f"{lado}Leg"], paso=0.016, largo=0.014, ancho=0.024,
           separacion=0.0015, meter=0.008)

    # Brazo: manga corta abullonada, remango en banda y antebrazo de pelo hasta la mano.
    muneca, fin, A, U, W = marco_mano(s)
    pj.tubo(f"Manga{lado}", [(s * 0.092, 0.012, 0.497), (s * 0.146, 0.016, 0.482), (s * 0.196, 0.010, 0.444), (s * 0.225, 0.000, 0.412)],
            [(0.076, 0.066), (0.092, 0.075), (0.083, 0.066), (0.055, 0.047)], "Camisa", [f"{lado}Shoulder", f"{lado}Arm", "Spine1"], seg=16, pasos=2, tapas=("plana", "plana"), ancho=(0, 1, 0))
    cc = Vector((s * 0.235, -0.004, 0.409))
    ang = math.radians(20)
    eje_p = Vector((s * math.sin(ang), 0.0, -math.cos(ang)))
    ref = Vector((0, 1, 0))
    ref2 = eje_p.cross(ref).normalized()
    anillo = [cc + ref * math.cos(a) * 0.0475 + ref2 * math.sin(a) * 0.0450 for a in [2 * math.pi * k / 10 for k in range(10)]]
    pj.tubo(f"Puno{lado}", anillo, [(0.0335, 0.0165)] * 10, "CamisaClara", [f"{lado}Arm", f"{lado}ForeArm"], seg=8, pasos=2, cerrado=True,
            ancho=eje_p)
    C_ant = muneca + A * 0.003 + U * (0.021 if s > 0 else 0.014) + W * 0.010
    pj.tubo(f"Antebrazo{lado}", [cc - eje_p * 0.012, cc + eje_p * 0.03, C_ant], [(0.045, 0.048), (0.0505, 0.0555), (0.0538, 0.0612)], "PelajeMedio",
            [f"{lado}Arm", f"{lado}ForeArm", f"{lado}Hand"], seg=14, pasos=2, ancho=U, tapas=("plana", "plana"))

mano_suelta(1)
puno()

# Cola: ancha arriba, cuelga bajo el mandil; punta crema en tres pétalos.


def cola_def(q, d):
    x, y, z = bola(d, (0.071, 0.060, 0.074), 2.3)
    k = 1.0 - 0.20 * suave(0.15, -1.0, d.z)
    return (x * k, y * k, z)


HUESOS_COLA = ["Hips", "Tail1", "Tail2", "Tail3"]
C_COLA, G_COLA = Vector((-0.016, 0.252, 0.174)), rot("X", 22)
cola = pj.forma("Cola", C_COLA, (1, 1, 1), "PelajeGris", HUESOS_COLA, seg=18, anillos=14, giro=G_COLA, deformar=cola_def)
for k, (x_p, z_p, rx, ry, rz, gy) in enumerate(((0.0, -0.046, 0.030, 0.040, 0.043, 0.0), (0.031, -0.036, 0.029, 0.040, 0.044, 13.0),
                                                (-0.031, -0.036, 0.029, 0.040, 0.044, -13.0))):
    pj.forma(f"PetaloCola{k}", C_COLA + G_COLA @ Vector((x_p, 0.006 - abs(x_p) * 0.1, z_p)), (1, 1, 1), "MejillaClara", HUESOS_COLA, seg=10, anillos=7,
             giro=G_COLA @ rot("Y", gy), deformar=lambda q, d, r=(rx, ry, rz): tuple(bola(d, r, 2.0)))


def punta_cola(q):
    """Crema de la punta: dos picos hacia arriba y el gris que baja en V por el centro (como la hoja)."""
    return q.z - (0.002 - 0.026 * campana(q.x, 0.0, 0.017) - 0.014 * suave(0.036, 0.056, abs(q.x)))


pj.pintar(cola, "MejillaClara", punta_cola)
# De frente, la hoja no enseña la cola en el hueco de las piernas: por delante va del color del pelo de las piernas.
pj.pintar(cola, "Pelaje", lambda q: max(abs(q.x) - 0.052, q.y + 0.014))
for p in [p for p in pj.partes if p.nombre.startswith("PetaloCola")]:
    pj.pintar(p, "Pelaje", lambda q: q.y + 0.012)
flecos("FlecosCola", cola, frontera(cola, "PelajeGris", "MejillaClara"), "PelajeGris", HUESOS_COLA, paso=0.013, largo=0.0065,
       ancho=0.013, peine=lambda p: (0, 0, -1), k_peine=1.0, filtro=lambda p: p.y > 0.2)

# ---------------------------------------------------------------- ropa: cuello de la camisa

cuello_pts, cuello_n = [], []
for k in range(19):
    a = math.radians(40 + 280 * k / 18)      # abierto por delante: ahí asoma la garganta
    atras = suave(70.0, 125.0, abs(180 - abs(math.degrees(a) - 180)))      # por detrás se abre y tapa la nuca, como en la hoja
    cuello_pts.append((( 0.112 + 0.014 * atras) * math.sin(a), 0.012 - (0.100 + 0.048 * atras) * math.cos(a), 0.553 + 0.017 * atras))
    cuello_n.append(Vector((math.sin(a) * (1 - 0.3 * atras), -math.cos(a) * (1 - 0.3 * atras), 0.9 - 1.75 * atras)).normalized())
cuello = pj.cinta("Cuello", cuello_pts, cuello_n, 0.056, 0.016, "CamisaClara", ["Neck", "Spine1"], pasos=2)
for s in (1, -1):
    # Solapa: plana y gruesa, con la punta redonda; el borde de fuera entra bajo el tirante.
    contorno = [(s * 0.030, 0.560), (s * 0.020, 0.546), (s * 0.010, 0.531), (s * 0.026, 0.521), (s * 0.045, 0.510), (s * 0.058, 0.504),
                (s * 0.066, 0.505), (s * 0.072, 0.511), (s * 0.079, 0.525), (s * 0.087, 0.542), (s * 0.090, 0.560), (s * 0.06, 0.566)]
    pico = pj.calco(f"PicoCuello{'L' if s > 0 else 'R'}", [torso, cuello], contorno, "CamisaClara", ["Spine1", "Neck"], Vector((0, 0, 0)),
                    separacion=0.016, escalas=(1.0, 0.6, 0.25))
    pj.engrosar(pico, 0.014)
    # Sombra de la solapa sobre la camisa (una línea, como la pinta la hoja).
    pj.trazo(f"SombraCuello{'L' if s > 0 else 'R'}", torso, [(s * 0.012, 0.526), (s * 0.030, 0.514), (s * 0.048, 0.5035), (s * 0.061, 0.4975), (s * 0.073, 0.5025),
                                                          (s * 0.082, 0.518), (s * 0.088, 0.532)], [0.004, 0.008, 0.009, 0.009, 0.009, 0.008, 0.004], "Mejilla",
             ["Spine1", "Neck"], Vector((0, 0, 0)), separacion=0.0012, pasos=2)
# Tapeta: el borde del delantero, del cuello al peto, y el botón.
pj.trazo("Tapeta", torso, [(0.010, 0.526), (0.011, 0.512), (0.0115, 0.478)], [0.0028, 0.0028, 0.0028], "Mejilla", ["Spine1"], Vector((0, 0, 0)),
         separacion=0.0012, pasos=2)
pb, nb = pj.rayo(torso, Vector((0.024, -0.5, 0.496)), FRENTE)
pj.forma("BotonCamisa", pb + nb * 0.004, (0.0115, 0.0115, 0.005), "Cuero", ["Spine1"], seg=12, anillos=6,
         giro=nb.to_track_quat("Z", "Y").to_matrix().to_4x4())

# ---------------------------------------------------------------- mandil: peto y faldón de una pieza

MANDIL = [
    (0.15, 0.0, 0.0, 0.236, 0.205),
    (0.21, 0.0, 0.0, 0.228, 0.197),
    (0.27, 0.0, -0.002, 0.217, 0.186),
    (0.33, 0.0, -0.003, 0.208, 0.175),
    (0.35, 0.0, -0.0025, 0.205, 0.1715),
    (0.36, 0.0, -0.0023, 0.2035, 0.1698),
    (0.37, 0.0, -0.002, 0.202, 0.168),
    (0.41, 0.0, 0.0, 0.197, 0.163),
    (0.45, 0.0, 0.004, 0.192, 0.159),
    (0.478, 0.0, 0.007, 0.185, 0.154),
]
ARCO_Z = [0.15, 0.352, 0.362, 0.370, 0.379, 0.390, 0.41, 0.45, 0.478]
ARCO_A = [180.0, 180.0, 138.0, 94.0, 70.0, 61.0, 56.0, 52.0, 49.5]
N_PRENDAS = len(pj.partes)      # desde aquí, lo que cuelga del mandil (para sus pesos)
mandil = pj.loft("Mandil", MANDIL, "Cuero", ["Hips", "Spine", "Spine1"], seg=31, pasos=2,
                 arco=lambda z: (-tabla(ARCO_Z, ARCO_A, z), tabla(ARCO_Z, ARCO_A, z)))
# Soldar la costura de atrás donde el faldón da la vuelta entera.
bmesh.ops.remove_doubles(pj.bm, verts=[v for v in mandil.verts if v.is_valid], dist=1e-5)
mandil.verts = [v for v in mandil.verts if v.is_valid]


def bajo(a):
    """Altura del bajo según el ángulo: delante y en los costados 0,147; el paño de atrás, más corto."""
    return 0.147 + 0.012 * suave(40.0, 90.0, a) + 0.046 * suave(132.0, 142.0, a)


for v in mandil.verts:
    if v.co.z < 0.33:
        a = abs(math.degrees(math.atan2(v.co.x, -v.co.y)))
        v.co.z = 0.33 - (0.33 - v.co.z) * (0.33 - bajo(a)) / (0.33 - 0.15)
pj.engrosar(mandil, 0.009)
# Dobladillo: línea de costura junto al bajo, delante y detrás.
for s_, hacia, der, xs in ((1, FRENTE, DERECHA, 0.205), (-1, DETRAS, IZQUIERDA, 0.15)):
    z0 = 0.165 if s_ > 0 else 0.222
    pj.trazo(f"Dobladillo{s_}", mandil, [(xs * k / 10, z0) for k in range(-10, 11)], [0.0026] * 21, "CueroOscuro", ["Hips", "Spine"],
             Vector((0, 0, 0)), derecha=der, hacia=hacia, separacion=0.0012, pasos=1)

pj.trazo("DobladilloPeto", mandil, [(0.108 * k / 6, 0.4655) for k in range(-6, 7)], [0.0022] * 13, "CueroOscuro", ["Spine1", "Spine"], Vector((0, 0, 0)),
         separacion=0.0012, pasos=1)

# Caídas de los costados por detrás (el mandil se cruza sobre el paño de atrás).
for s in (1, -1):
    def arco_caida(z, s=s):
        return (105.0, 131.0) if s > 0 else (-131.0, -105.0)
    caida = pj.loft(f"Caida{'L' if s > 0 else 'R'}", [(0.160, 0.0, 0.0, 0.249, 0.219), (0.26, 0.0, -0.002, 0.229, 0.199),
                                                      (0.366, 0.0, -0.002, 0.212, 0.179)],
                    "Cuero", ["Hips", "Spine"], seg=5, pasos=2, arco=arco_caida)
    pj.engrosar(caida, 0.010)


def rect(w, h, r=0.012, n=4, tramo=0.012, r_abajo=None):
    """Rectángulo de esquinas redondas (`r_abajo`: las de abajo) con los lados partidos cada `tramo`: sobre una
    superficie curva, un lado largo sin puntos queda por debajo de ella (la flecha de la cuerda) y asoma."""
    rb = r if r_abajo is None else r_abajo
    esquinas = []
    for (qx, qy, a0, rr) in ((w / 2 - r, h / 2 - r, 0, r), (-w / 2 + r, h / 2 - r, 90, r), (-w / 2 + rb, -h / 2 + rb, 180, rb),
                             (w / 2 - rb, -h / 2 + rb, 270, rb)):
        esquinas.append([(qx + rr * math.cos(math.radians(a0 + 90 * k / (n - 1))),
                          qy + rr * math.sin(math.radians(a0 + 90 * k / (n - 1)))) for k in range(n)])
    pts = []
    for i, arco_ in enumerate(esquinas):
        pts.extend(arco_)
        a, b = arco_[-1], esquinas[(i + 1) % 4][0]
        m = int(math.dist(a, b) / tramo)
        pts.extend((a[0] + (b[0] - a[0]) * k / (m + 1), a[1] + (b[1] - a[1]) * k / (m + 1)) for k in range(1, m + 1))
    return pts


def pespunte(nombre, sobre, linea, origen, huesos, paso=0.0215, largo=0.0125, ancho=0.0026, separacion=0.0025):
    """Costura discontinua: rayitas de `largo` cada `paso` a lo largo de la polilínea (u, v) proyectada desde delante."""
    tramos = list(zip(linea, linea[1:]))
    total = sum(math.dist(a, b) for a, b in tramos)
    n = int(total / paso)
    pos = [(i + 0.5) * total / n for i in range(n)]

    def punto(t):
        for a, b in tramos:
            lab = math.dist(a, b)
            if t <= lab:
                k = t / lab
                return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            t -= lab
        return linea[-1]
    for i, t in enumerate(pos):
        pj.trazo(f"{nombre}{i}", sobre, [punto(t - largo / 2), punto(t), punto(t + largo / 2)], [ancho] * 3, "Costura", huesos, origen,
                 separacion=separacion, pasos=1)


def en_u(w, h, m, r, arriba):
    """Polilínea en U (lado izquierdo, esquinas redondas, fondo, lado derecho) a `m` del borde de un bolsillo."""
    x, y = w / 2 - m, -h / 2 + m
    pts = [(-x, arriba)]
    for a in range(180, 271, 18):
        pts.append((-x + r + r * math.cos(math.radians(a)), y + r + r * math.sin(math.radians(a))))
    for a in range(270, 361, 18):
        pts.append((x - r + r * math.cos(math.radians(a)), y + r + r * math.sin(math.radians(a))))
    return pts + [(x, arriba)]


def bolsillo(nombre, cx, cz, w, h, huesos, doblez=0.036, r=0.028):
    """Bolsillo de parche con esquinas redondas abajo, solapa de dobladillo arriba y pespunte en U."""
    b = pj.calco(nombre, mandil, rect(w, h, 0.010, tramo=0.026, r_abajo=r), "CueroClaro", huesos, Vector((cx, 0, cz)), separacion=0.005,
                 escalas=(1.0, 0.55, 0.15))
    pj.engrosar(b, 0.006)
    t = pj.calco(f"{nombre}Doblez", [mandil, b], rect(w + 0.006, doblez, 0.008, n=3, tramo=0.02), "CueroClaro", huesos,
                 Vector((cx, 0, cz + h / 2 - doblez / 2 + 0.003)), separacion=0.0045, escalas=(1.0, 0.5))
    pj.engrosar(t, 0.004)
    m = 0.012
    pespunte(f"{nombre}Pespunte", [b, t], en_u(w, h, m, r * 0.72, h / 2 - 0.008), Vector((cx, 0, cz)), huesos)
    return b


bolsillo("BolsilloPecho", 0.062, 0.381, 0.135, 0.093, ["Spine", "Spine1"], doblez=0.026, r=0.024)
for s in (1, -1):
    bolsillo(f"Bolsillo{'L' if s > 0 else 'R'}", s * 0.1125, 0.2505, 0.168, 0.150, ["Hips", "Spine"])

BOCA_BOLSILLO, _n = pj.rayo([p for p in pj.partes if p.nombre == "BolsilloPechoDoblez"], Vector((0.083, -0.5, 0.424)), FRENTE)

# Tirantes: del botón suben por el pecho, pasan el hombro y bajan en V por la espalda hasta la cinta.
cuerpo = [torso, mandil]
for s in (1, -1):
    pts, nrm = [], []
    # Delante y detrás, rayos horizontales; sobre el hombro, rayos hacia un centro bajo la clavícula.
    for kind, x, z in (("f", 0.105, 0.446), ("f", 0.1095, 0.470), ("f", 0.114, 0.490), ("h", 0.119, 42.0), ("h", 0.123, 64.0), ("h", 0.125, 86.0),
                       ("h", 0.125, 110.0), ("h", 0.122, 134.0), ("b", 0.110, 0.49), ("b", 0.097, 0.445), ("b", 0.086, 0.410), ("b", 0.079, 0.385)):
        if kind == "h":
            psi = math.radians(z)
            fuera = Vector((0.0, -math.cos(psi), math.sin(psi)))
            p, n = pj.rayo(cuerpo, Vector((s * x, 0.0, 0.42)) + fuera * 0.6, -fuera)
        elif kind == "f":
            p, n = pj.rayo(cuerpo, Vector((s * x, -0.5, z)), FRENTE)
        else:
            p, n = pj.rayo(cuerpo, Vector((s * x, 0.5, z)), DETRAS)
        pts.append(p + n * 0.0075)
        nrm.append(n)
    pj.cinta(f"Tirante{'L' if s > 0 else 'R'}", pts, nrm, 0.058, 0.011, "CueroOscuro", ["Spine", "Spine1"], pasos=2)
    # Cabo redondo del tirante sobre el peto y su botón de latón.
    g = nrm[0].to_track_quat("Z", "Y").to_matrix().to_4x4()
    pj.forma(f"TiranteCabo{'L' if s > 0 else 'R'}", pts[0] + nrm[0] * 0.0005, (0.0292, 0.0292, 0.0062), "CueroOscuro", ["Spine1"], seg=14, anillos=4, giro=g,
             deformar=lambda q, d: tuple(bola(d, (0.0292, 0.0292, 0.0062), 3.0)))
    pj.forma(f"BotonPeto{'L' if s > 0 else 'R'}", pts[0] + nrm[0] * 0.009 + Vector((0, 0, 0.004)), (0.0185, 0.0185, 0.009), "Laton", ["Spine1"], seg=12,
             anillos=6, giro=g)

# Cinta de la cintura (de un costado del peto al otro por la espalda) y lazo en el centro de la espalda.
pts, nrm = [], []
for th in list(range(95, 181, 12)) + list(range(-179, -94, 12)) + [-95]:
    a = math.radians(th)
    p, n = pj.rayo(cuerpo, Vector((0.5 * math.sin(a), -0.5 * math.cos(a), 0.370)), (-math.sin(a), math.cos(a), 0))
    pts.append(p + n * 0.011)
    nrm.append(n)
cinta_ = pj.cinta("Cinta", pts, nrm, 0.056, 0.018, "CueroOscuro", ["Hips", "Spine"], pasos=2)
# Sombra bajo la cinta, sobre el paño de atrás (la hoja la separa así del mandil).
pj.trazo("SombraCinta", [mandil] + [p for p in pj.partes if p.nombre.startswith("Caida")], [(0.19 * k / 12, 0.3325) for k in range(-12, 13)],
         [0.0100] * 25, "Boca", ["Hips", "Spine"], Vector((0, 0, 0)), derecha=IZQUIERDA, hacia=DETRAS, separacion=0.0012, pasos=1)
p_lazo, n_lazo = pj.rayo(cuerpo, Vector((0, 0.5, 0.370)), DETRAS)
nudo = p_lazo + n_lazo * 0.020 + Vector((0.004, 0, 0.004))
pj.forma("Nudo", nudo, (1, 1, 1), "CueroOscuro", ["Hips", "Spine"], seg=12, anillos=8, deformar=lambda q, d: tuple(bola(d, (0.0305, 0.0175, 0.0285), 2.8)))
for s in (1, -1):
    # Fruncido de la cinta junto al nudo y dos caídas que se ensanchan hacia abajo.
    pj.forma(f"Fruncido{'L' if s > 0 else 'R'}", nudo + Vector((s * 0.044, -0.006, 0.0)), (1, 1, 1), "CueroOscuro", ["Hips", "Spine"], seg=10, anillos=6,
             deformar=lambda q, d, s=s: tuple(Vector((d.x * 0.033, d.y * 0.013, d.z * 0.029 * (0.72 + 0.28 * suave(-1.0, 0.6, d.x * s))))))
    pts, nrm = [], []
    for x, z in ((0.010, 0.366), (0.028, 0.334), (0.045, 0.302), (0.059, 0.272)):
        p, n = pj.rayo(cuerpo, Vector((s * x, 0.5, z)), DETRAS)
        pts.append(p + n * (0.022 - 0.004 * (0.366 - z) / 0.1))
        nrm.append(n)
    tira_ = pj.cinta(f"Lazo{'L' if s > 0 else 'R'}", pts, nrm, 0.064, 0.013, "CueroOscuro", ["Hips", "Spine"], pasos=2)
    filas = [tira_.verts[i:i + 6] for i in range(0, len(tira_.verts), 6)]
    for i, fila in enumerate(filas):
        k = 0.45 + 0.55 * suave(0.0, 0.75, i / (len(filas) - 1))
        if i == len(filas) - 1:
            k *= 0.86           # esquinas matadas en el cabo
        centro = sum((v.co for v in fila), Vector()) / 6
        for v in fila:
            v.co = centro + (v.co - centro) * k if i < len(filas) - 1 else centro + (v.co - centro) * k

# ---------------------------------------------------------------- montaje

PARTES_MANDIL = pj.partes[N_PRENDAS:]
pj.bm.verts.index_update()
VERTS_MANDIL = {v.index for p in PARTES_MANDIL for v in p.verts if v.is_valid}      # construir() conserva esta numeración
rig, malla = pj.construir()


def pesos_mandil():
    """El faldón sigue a los muslos (el de delante, más; el paño de atrás, muy poco) y así la rodilla no lo atraviesa:
    el peso depende solo del sitio, igual para el mandil y para lo que lleva encima (bolsillos, costuras)."""
    grupos = {g.name: g for g in malla.vertex_groups}
    nombre = {g.index: g.name for g in malla.vertex_groups}
    for i in VERTS_MANDIL:
        v = malla.data.vertices[i]
        co = v.co
        delante = suave(0.10, -0.06, co.y)
        k = (0.10 + 0.72 * delante) * suave(0.345, 0.175, co.z)
        if k <= 0.001:
            continue
        izq = suave(-0.085, 0.085, co.x)
        for g, w in [(g.group, g.weight) for g in v.groups]:
            grupos[nombre[g]].add([i], w * (1 - k), "REPLACE")
        for hueso, w in (("LeftUpLeg", k * izq), ("RightUpLeg", k * (1 - izq))):
            if w > 0.001:
                grupos[hueso].add([i], w, "REPLACE")


pesos_mandil()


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
    """Malla rígida hecha con otro `Personaje` (mismas claves de material), emparentada a un hueso del esqueleto sin
    moverla de donde se modeló: un objeto que se puede quitar (mazo, lápiz). Imprime sus triángulos."""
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
    print(f"[personaje] {nombre}: {tris} triángulos, {len(mesh.materials)} materiales, hijo del hueso {hueso}")
    return obj


# ---- mazo (en la mano derecha; en reposo el brazo cuelga y el mango apunta hacia delante)

pm = Personaje("Brumo_Mazo", HUESOS, MATERIALES)
KX = K.cross(H).normalized()
ts = [-LARGO_CAB / 2, -LARGO_CAB / 2 + 0.010, -0.0595, -0.0570, 0.0, 0.0570, 0.0595, LARGO_CAB / 2 - 0.010, LARGO_CAB / 2]
rs = [RADIO_CAB + 0.006 * (1 - (t / (LARGO_CAB / 2)) ** 2) for t in ts]
rs[0] = rs[-1] = RADIO_CAB - 0.009
G8 = rot("Z", 0)
ANCHO_MAZO = (H * math.cos(math.radians(22.5)) + KX * math.sin(math.radians(22.5))).normalized()
cab = pm.tubo("MazoCabeza", [MAZO_C + K * t for t in ts], rs, "Madera", ["RightHand"], seg=8, pasos=1, ancho=ANCHO_MAZO, tapas=("plana", "plana"))
for f in cab.caras():
    f.smooth = False
    k = abs((f.calc_center_median() - MAZO_C).dot(K))
    if k > LARGO_CAB / 2 - 0.002 or 0.0570 < k < 0.0595:
        f.material_index = pm._mat("MaderaOscura")
# Vetas de las tablillas por las caras y grietas en las testas.
for i, (cara, u0, u1, desv) in enumerate(((0, -0.050, 0.030, 0.006), (1, -0.015, 0.052, -0.008), (2, -0.052, 0.005, 0.010), (3, -0.035, 0.050, 0.0),
                                          (4, -0.050, 0.020, -0.006), (5, -0.010, 0.052, 0.008), (6, -0.052, 0.030, -0.010), (7, -0.030, 0.050, 0.004))):
    a = math.radians(45 * cara + 45)
    dir_r = (H * math.cos(a) + KX * math.sin(a)).normalized()
    pm.trazo(f"MazoVeta{i}", cab, [(u0, desv), ((u0 + u1) / 2, desv * 0.6), (u1, desv)], [0.0014, 0.0026, 0.0014], "MaderaOscura", ["RightHand"],
             MAZO_C + dir_r * 0.3, derecha=K, hacia=-dir_r, separacion=0.0012, pasos=1)
for s_ in (1, -1):
    for j, (a0, l0) in enumerate(((20, 0.036), (95, 0.040), (160, 0.030), (250, 0.038), (310, 0.026))):
        ca, sa = math.cos(math.radians(a0)), math.sin(math.radians(a0))
        pm.trazo(f"MazoGrieta{s_}{j}", cab, [(0.003 * ca, 0.003 * sa), (l0 * 0.6 * ca - 0.002 * sa, l0 * 0.6 * sa + 0.002 * ca), (l0 * ca, l0 * sa)],
                 [0.0026, 0.0020, 0.0012], "Cuero", ["RightHand"], MAZO_C + K * s_ * 0.3, derecha=H, hacia=-K * s_, separacion=0.0012, pasos=1)
mango_a = F - H * 0.108
mango_b = MAZO_C - H * (RADIO_CAB - 0.012)
mango = pm.tubo("MazoMango", [mango_a, mango_a + H * 0.012, F, mango_b], [R_MANGO * 0.93, R_MANGO * 1.03, R_MANGO, R_MANGO * 0.96], "Madera", ["RightHand"],
                seg=12, pasos=2, tapas=("plana", "plana"))
for j, (a0, w0, w1) in enumerate(((20, -0.10, -0.075), (75, 0.078, 0.092), (200, -0.10, -0.072), (300, -0.098, -0.08))):
    dir_r = (K * math.cos(math.radians(a0)) + KX * math.sin(math.radians(a0))).normalized()
    pm.trazo(f"MangoVeta{j}", mango, [(w0, 0), (w1, 0.001)], [0.0016, 0.0012], "MaderaOscura", ["RightHand"], F + dir_r * 0.2, derecha=H, hacia=-dir_r,
             separacion=0.0010, pasos=2)

# ---- lápiz de carpintero en el bolsillo del pecho (grueso, hexagonal; asoma por arriba, inclinado hacia fuera)

pl = Personaje("Brumo_Lapiz", HUESOS, MATERIALES)
LARGO_LAPIZ, R_LAPIZ = 0.128, 0.0190
dir_l = Vector((0.26, -0.30, 1.0)).normalized()
L1 = Vector((0.080, BOCA_BOLSILLO.y + R_LAPIZ + 0.0035, 0.424)) + dir_l * 0.086      # goma
L0 = L1 - dir_l * LARGO_LAPIZ


def en_lapiz(t):
    return L0 + (L1 - L0) * t


cuerpo_l = pl.tubo("Lapiz", [en_lapiz(0.22), en_lapiz(0.80)], [R_LAPIZ, R_LAPIZ], "Lapiz", ["Spine1"], seg=6, pasos=1, tapas=("plana", "plana"))
for f in cuerpo_l.caras():
    f.smooth = False
pl.tubo("LapizVirola", [en_lapiz(0.792), en_lapiz(0.815)], [R_LAPIZ * 1.0, R_LAPIZ * 1.0], "Metal", ["Spine1"], seg=12, pasos=1, tapas=("plana", "plana"))
pl.tubo("LapizGoma", [en_lapiz(0.81), en_lapiz(0.95), en_lapiz(0.985)], [R_LAPIZ * 1.02, R_LAPIZ * 1.02, R_LAPIZ * 0.82], "Goma", ["Spine1"], seg=12, pasos=1,
        tapas=("plana", "plana"))
pl.tubo("LapizPunta", [en_lapiz(0.225), en_lapiz(0.06)], [R_LAPIZ, 0.006], "MaderaLapiz", ["Spine1"], seg=6, pasos=1, tapas=("plana", "plana"))
pl.tubo("LapizMina", [en_lapiz(0.065), en_lapiz(0.0)], [0.0062, 0.0015], "Mina", ["Spine1"], seg=6, pasos=1, tapas=("plana", "plana"))

mazo = objeto_aparte(pm, "Brumo_Mazo", rig, "RightHand")
mazo["cabeza_centro"] = tuple(MAZO_C)     # para medir los golpes (en reposo, coordenadas del modelo)
mazo["cabeza_eje"] = tuple(K)
lapiz = objeto_aparte(pl, "Brumo_Lapiz", rig, "Spine1")

# ---------------------------------------------------------------- clips

# El brazo derecho sostiene el mazo en todos los clips: el codo doblado 60° pone el mango de pie (como en la hoja).
SOSTENER = {"RightArm": {"X": 13, "Y": -4, "Z": -7}, "RightForeArm": {"X": -72, "Y": -6, "Z": 7}, "RightHand": {"X": -6}}


def con_mazo(claves, largo, ciclo, sostener=SOSTENER):
    """Suma la pose de sostener el mazo a las claves que mueven esos huesos, y la fija al principio (y al final en
    las acciones de un disparo, que vuelven a ella en vez de al reposo)."""
    out = {f: dict(p) for f, p in claves.items()}
    for h, giros in sostener.items():
        for f, pose in out.items():
            if h in pose:
                g = dict(pose[h])
                for eje, v in giros.items():
                    g[eje] = g.get(eje, 0.0) + v
                pose[h] = g
        for f in ((0,) if ciclo else (0, largo)):
            out.setdefault(f, {})
            if h not in out[f]:
                out[f][h] = dict(giros)
    return out


def clips_con_mazo(construye):
    """Ejecuta funciones de clip de la base sumando `SOSTENER` a cada acción que crean."""
    original = base.accion

    def accion_con_mazo(rig_, nombre, largo, claves, ciclo):
        return original(rig_, nombre, largo, con_mazo(claves, largo, ciclo), ciclo)
    base.accion = accion_con_mazo
    try:
        return construye()
    finally:
        base.accion = original


# Cuerpo pesado: más lento y asentado que Mora. Habla y señala con la izquierda (la derecha lleva el mazo).
CLIPS = clips_con_mazo(lambda: {
    "Reposo": clip_reposo(rig, largo=72, respiro=2.2, cola=5.0, oreja=-10.0, brazos=2.5),
    "Hablar": clip_hablar(rig, largo=56, lado="Left", brazo=0.8),
    "Senalar": clip_senalar(rig, largo=44, lado="Left", alto=55.0, delante=28.0),
    "Caminar": clip_caminar(rig, largo=20, muslo=20.0, brazo=14.0, rebote=0.012, cola=6.0),
})

# Martillar (bucle de 30 f): golpea con la testa del mazo sobre un banco delante de la tripa (z ≈ 0,32 m, y ≈ −0,24).
# El mango sale del puño hacia delante y la cabeza está atravesada (eje hacia fuera, como en la hoja), así que el golpe
# es de giro de muñeca: arriba el mazo está de pie; al golpear, la mano gira ~100° hacia dentro y la testa baja
# vertical. Medido en Blender (v2): en el fotograma 13 el centro de la cabeza queda en (−0,01, −0,23, 0,41) con el eje a
# 13° de la vertical y la testa a z 0,325. El hombro adelanta la clavícula (25°) porque los brazos chibi no llegan más lejos. La izquierda
# sujeta la pieza sobre el banco y la cabeza mira el golpe.
BANCO_Z = 0.325
arriba = {"loc": (0, 0, 0.0), "Spine": {"X": 3}, "Spine1": {"X": 2, "Z": -3}, "Head": {"X": 12, "Z": -5},
          "RightShoulder": {"Z": 15}, "RightArm": {"X": -58, "Y": 12}, "RightForeArm": {"X": -62}, "RightHand": {"Z": -15, "X": -10},
          "LeftShoulder": {"Z": -10}, "LeftArm": {"X": -52, "Y": -6}, "LeftForeArm": {"X": -30}, "LeftHand": {"X": 15},
          "Tail1": {"Z": 3}, "Oreja.L": {}, "Oreja.R": {}}
alto = {**arriba, "Spine": {"X": 0}, "Spine1": {"X": 0, "Z": -5}, "RightShoulder": {"Z": 10}, "RightArm": {"X": -62, "Y": 18},
        "RightForeArm": {"X": -84}, "RightHand": {"Z": -40, "X": -14}, "Head": {"X": 9, "Z": -7}}
golpe = {"loc": (0, 0, -0.006), "Spine": {"X": 6}, "Spine1": {"X": 4, "Z": 2}, "Head": {"X": 16, "Z": -3},
         "RightShoulder": {"Z": 25}, "RightArm": {"X": -60, "Y": 10}, "RightForeArm": {"X": -30}, "RightHand": {"Z": 90, "X": -15},
         "LeftShoulder": {"Z": -10}, "LeftArm": {"X": -53, "Y": -6}, "LeftForeArm": {"X": -29}, "LeftHand": {"X": 15},
         "Tail1": {"Z": -3}, "Oreja.L": {"X": -6}, "Oreja.R": {"X": -6}}
rebote = {**golpe, "loc": (0, 0, -0.004), "Spine": {"X": 5}, "RightArm": {"X": -60, "Y": 11}, "RightForeArm": {"X": -38},
          "RightHand": {"Z": 72, "X": -14}, "Head": {"X": 15, "Z": -4}, "Oreja.L": {"X": 3}, "Oreja.R": {"X": 3}}
vuelta = {"Spine": {"X": 4}, "RightShoulder": {"Z": 18}, "RightArm": {"X": -59, "Y": 12}, "RightForeArm": {"X": -52},
          "RightHand": {"Z": 25, "X": -12}}
CLIPS["Martillar"] = accion(rig, "Martillar", 30, {0: arriba, 7: alto, 13: golpe, 16: rebote, 22: vuelta}, True)
reposo_rig(rig)

# ---------------------------------------------------------------- guardar, exportar y vistas

# Encuadre de la hoja brumo-v1.png: 591,6 px/m (0,95 m del cráneo al suelo = 562 px), suelo en la fila 819 y el eje
# de Brumo en las columnas 216 (frente), 596 (tres cuartos) y 977 (espalda).
HOJA = {"alto": 1024, "ancho": 1180, "px_por_m": 562 / 0.95, "suelo": 819, "fondo": (200, 192, 186),
        "centros": {"frente": 216, "tresc": 596, "espalda": 977}, "giros": {"tresc": -38.0}}
# Luz del estudio de Brumo: con la de la base la crema salía casi blanca. Medido en la hoja, la zona iluminada tiene el
# color del material.
LUZ_CLAVE, LUZ_MUNDO = 1.55, 0.585


def exportar_fbx_con(rig, objetos, ruta, animaciones=True):
    """`exportar_fbx` de la base con más objetos: la malla y los objetos emparentados a huesos (mazo, lápiz)."""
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


def cargar_personaje(ruta_blend, nombres):
    """Como `cargar_gato` para cualquier personaje: añade los objetos `nombres` desde una COPIA temporal de su .blend
    (sin tocar el original) y deja sus esqueletos sin acción. Devuelve {nombre: objeto}."""
    tmp = tempfile.mkdtemp(prefix="pj_")
    copia = os.path.join(tmp, "copia.blend")
    shutil.copyfile(ruta_blend, copia)
    with bpy.data.libraries.load(copia, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in nombres]
    out = {}
    for o in dst.objects:
        if o is None:
            continue
        bpy.context.scene.collection.objects.link(o)
        if o.animation_data:
            o.animation_data.action = None
        out[o.name] = o
    shutil.rmtree(tmp, ignore_errors=True)
    return out


def vista_con_otros(estudio, rigs, salida, separacion=0.68, px_por_m=500):
    """Varios personajes a escala en fila (el primero a la izquierda de la imagen): de frente, en tres cuartos y con la
    cámara ISO del juego (35° de elevación). Generaliza `vista_con_gato` de la base."""
    n = len(rigs)
    for i, r in enumerate(rigs):
        r.location.x = (i - (n - 1) / 2) * separacion
    bpy.context.view_layer.update()
    carpeta = tempfile.mkdtemp(prefix="grupo_")
    rutas = []
    for i, (giro, elev, suelo) in enumerate(((0.0, 6.0, 640), (-30.0, 8.0, 640), (-20.0, 35.0, 570))):
        ruta = os.path.join(carpeta, f"v{i}.png")
        estudio.vista(ruta, 1000, 700, px_por_m, suelo_px=suelo, giro=giro, elevacion=elev)
        rutas.append(ruta)
    tira(rutas, salida, fondo=estudio.fondo)
    shutil.rmtree(carpeta, ignore_errors=True)
    for r in rigs:
        r.location.x = 0.0
    bpy.context.view_layer.update()
    return salida


def vistas_brumo(carpeta, escala=1):
    """Como `vistas_de_hoja`, con la pose de cada vista de la hoja: de frente y en tres cuartos sostiene el mazo; de
    espaldas la hoja lo pinta con los dos brazos caídos y sin mazo. Devuelve {vista: ruta}."""
    os.makedirs(carpeta, exist_ok=True)
    out = {}
    for vista, giro in base.HOJA_VISTAS:
        giro = HOJA["giros"].get(vista, giro)
        mazo.hide_render = vista == "espalda"
        if vista == "espalda":
            poner_accion(rig, POSE_ESPALDA, 0)
        else:
            poner_accion(rig, POSE_HOJA, 0)
        ruta = os.path.join(carpeta, f"brumo_{vista}{'' if escala == 1 else f'_x{escala}'}.png")
        estudio.vista(ruta, 512 * escala, HOJA["alto"] * escala, HOJA["px_por_m"] * escala, suelo_px=HOJA["suelo"] * escala, giro=giro)
        out[vista] = ruta
    mazo.hide_render = False
    reposo_rig(rig)
    return out


# Zonas del panel de detalles: (nombre, x, y, ancho, alto) en píxeles de la hoja.
ZONAS = [
    ("cara", 46, 222, 340, 270), ("cara_tresc", 428, 222, 340, 270),
    ("orejas", 76, 224, 280, 100), ("orejas_tresc", 456, 224, 250, 100),
    ("mano_mazo", 10, 490, 150, 210), ("mano_suelta", 300, 480, 115, 225),
    ("mano_tresc", 428, 490, 200, 210), ("manos_espalda", 790, 530, 100, 175),
    ("pies", 70, 715, 300, 110), ("pies_tresc", 450, 690, 290, 135),
    ("cola", 905, 660, 160, 130), ("espalda", 835, 460, 290, 270),
    ("pecho", 100, 480, 240, 160), ("mandil", 70, 600, 300, 150),
]

estudio = Estudio(fondo=HOJA["fondo"], luz=LUZ_CLAVE)
_fondo = bpy.context.scene.world.node_tree.nodes["Background"]
_fondo.inputs["Color"].default_value, _fondo.inputs["Strength"].default_value = (1.0, 0.97, 0.95, 1.0), LUZ_MUNDO
for _m in bpy.data.materials:      # sin reflejo: aclaraba el cuero y el pelo oscuro (Unity solo lee el color)
    if _m.node_tree and "Principled BSDF" in _m.node_tree.nodes:
        _m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
estudio.vista("//brumo_tresc.png", 512, 1024, HOJA["px_por_m"], suelo_px=HOJA["suelo"], giro=-38.0, renderizar=False)
os.makedirs(os.path.dirname(os.path.abspath(BLEND)), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0      # sin copia .blend1 al regenerar
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND))
exportar_fbx_con(rig, [malla, mazo, lapiz], os.path.abspath(FBX), animaciones=True)

# Pose de la hoja (solo para comparar; se crea después de exportar y no sale en el FBX): la de sostener el mazo.
POSE_HOJA = accion(rig, "_Hoja", 1, {0: dict(SOSTENER)}, False)
POSE_ESPALDA = accion(rig, "_Espalda", 1, {0: {"RightArm": {"Y": -3}, "RightHand": {"Y": -10}}}, False)

if QUE in ("todo", "hoja"):
    vistas = vistas_brumo(VISTAS)
    montar_comparacion(HOJA_PNG, vistas, HOJA, os.path.join(VISTAS, "cmp_Brumo.jpg"),
                       superpuesta=os.path.join(VISTAS, "cmp_Brumo_contorno.jpg"),
                       recortes={"cara": (46, 222, 340, 280, os.path.join(VISTAS, "cmp_Brumo_cara.jpg"), 2),
                                 "cara_tresc": (428, 222, 340, 280, os.path.join(VISTAS, "cmp_Brumo_cara_tresc.jpg"), 2),
                                 "cuerpo": (10, 480, 420, 350, os.path.join(VISTAS, "cmp_Brumo_cuerpo.jpg"), 1),
                                 "espalda": (790, 480, 380, 350, os.path.join(VISTAS, "cmp_Brumo_espalda.jpg"), 1)})
    tmp = tempfile.mkdtemp(prefix="detalles_")
    panel_detalles(HOJA_PNG, vistas_brumo(tmp, 2), HOJA, ZONAS, os.path.join(VISTAS, "cmp_Brumo_detalles.jpg"), escala=2,
                   carpeta_pares=os.environ.get("BRUMO_PARES"))
    shutil.rmtree(tmp, ignore_errors=True)
    reposo_rig(rig)

if QUE == "todo":
    # Poses de los clips (fila 1: descanso del FBX, reposo, hablar ×2; fila 2: señalar ×2, caminar ×2).
    hoja_de_poses(estudio, rig, [(None, 0), (CLIPS["Reposo"], 36), (CLIPS["Hablar"], 9), (CLIPS["Hablar"], 28),
                                 (CLIPS["Senalar"], 14), (CLIPS["Senalar"], 30), (CLIPS["Caminar"], 0), (CLIPS["Caminar"], 5)],
                  os.path.join(VISTAS, "poses_brumo.jpg"), columnas=4)
    # Martillar con un banco de referencia (solo en la vista): arriba, en alto, golpe, rebote; y de perfil.
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.02, -0.33, BANCO_Z - 0.02))
    banco = bpy.context.active_object
    banco.scale = (0.36, 0.26, 0.04)
    banco.name = "Banco"
    for c in banco.users_collection:
        c.objects.unlink(banco)
    estudio.coleccion.objects.link(banco)
    banco.data.materials.append(material("Madera"))
    poner_accion(rig, CLIPS["Martillar"], 13)
    cabeza_w = mazo.matrix_world @ Vector(mazo["cabeza_centro"])
    eje_w = (mazo.matrix_world.to_3x3() @ Vector(mazo["cabeza_eje"])).normalized()
    print(f"[martillar] golpe (f13): centro de la cabeza {tuple(round(v, 3) for v in cabeza_w)}, testa baja a "
          f"z {cabeza_w.z - abs(eje_w.z) * LARGO_CAB / 2:.3f}, eje a {math.degrees(math.acos(min(1.0, abs(eje_w.z)))):.0f}° de la vertical")
    hoja_de_poses(estudio, rig, [(CLIPS["Martillar"], 0), (CLIPS["Martillar"], 7), (CLIPS["Martillar"], 13),
                                 (CLIPS["Martillar"], 16), (CLIPS["Martillar"], 7, -90.0), (CLIPS["Martillar"], 13, -90.0)],
                  os.path.join(VISTAS, "poses_brumo_martillar.jpg"), columnas=3)
    banco.hide_render = True
    # Pesos al límite: brazos arriba, pierna adelante, cabeza girada, cola a un lado.
    extremo = accion(rig, "_Extremo", 1, {0: {"LeftArm": {"Y": -95}, "RightArm": {"X": -80}, "RightForeArm": {"X": -70},
                                              "LeftUpLeg": {"X": -60}, "LeftLeg": {"X": 70}, "Head": {"Z": 30, "X": 10},
                                              "Spine": {"X": 15, "Z": -10}, "Tail1": {"Z": 35}, "Tail2": {"X": 25},
                                              "Oreja.L": {"X": -30}, "Oreja.R": {"Y": -25}}}, False)
    hoja_de_poses(estudio, rig, [(extremo, 0, 0.0), (extremo, 0, -90.0), (extremo, 0, 160.0)],
                  os.path.join(VISTAS, "pesos_extremos.jpg"))
    bpy.data.actions.remove(extremo)

    # Brumo (con el mazo de pie), Mora y el gato del juego, a escala y desde copias de sus .blend.
    mora = cargar_personaje(MORA_BLEND, ("Mora", "Mora_Malla"))
    gato, gato_malla, _ = cargar_gato(GATO_BLEND)
    poner_accion(rig, POSE_HOJA, 0)
    vista_con_otros(estudio, [rig, mora["Mora"], gato], os.path.join(VISTAS, "brumo_mora_y_gato.jpg"))
    reposo_rig(rig)

comprobar_fbx(os.path.abspath(FBX))
