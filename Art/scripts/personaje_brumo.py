"""Brumo, el constructor (El bosque de los olvidados, H8): tejón adulto de 0,95 m, chibi, corpulento y bajo.

Hoja de concepto aprobada: Art/Personajes/conceptos/brumo-v1.png. Base común: Art/scripts/personaje_base.py
(receta en Art/Personajes/LEEME.md).

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_brumo.py -- \
        Art/Personajes/brumo/brumo_v1.blend Art/Personajes/fbx/Brumo.fbx Art/Personajes/brumo/vistas [todo|hoja|nada]

`hoja` saca solo las vistas y comparaciones con la hoja; `todo` añade las poses de los clips, la prueba de pesos y
Brumo junto a Mora y al gato; `nada`, solo .blend y FBX.

Medidas tomadas de la hoja (vista de frente: cráneo en la fila 257, suelo en la 819 → 591,6 px/m con 0,95 m hasta
lo alto del cráneo; eje en la columna 216):
- cabeza de 0,56 a 0,95 m y 0,55 m de ancho (las mejillas, a 0,70 m, son lo más ancho); el cráneo se estrecha arriba
  (0,41 m a 0,86 m) y la base es ancha y casi plana;
- orejas pequeñas y redondas de 0,13 m, centradas en x ±0,145 y z 0,93; asoman 4 cm sobre el cráneo;
- franja blanca de 0,16 m arriba que se estrecha a 0,09 m entre los ojos y baja hasta un hocico crema de 0,25 m de
  ancho; antifaz oscuro a los lados (ojos dentro); mejillas gris claro por debajo de una línea que va de z 0,77 en
  el costado a 0,68 junto al hocico; por detrás, la franja baja por la nuca entre dos zonas oscuras;
- ojos de 0,044 × 0,071 m a z 0,76 y x ±0,093; cejas crema a 0,85 m; nariz de 0,105 × 0,071 m a 0,70 m; boca a
  0,62–0,65 m;
- camisa clara con cuello de picos (garganta oscura entre ellos) y mangas cortas remangadas: rollo a 0,35–0,46 m;
- mandil de cuero: peto de 0,27 m de ancho con el borde a 0,478 m y botones de latón en las esquinas; bolsillo de
  pecho (0,135 × 0,09 m, a la izquierda de Brumo, a 0,33–0,42 m) con el lápiz; dos bolsillos grandes de
  0,17 × 0,144 m a 0,17–0,32 m, x ±0,11; bajo a 0,15 m y 0,47 m de ancho;
- manos a 0,22–0,37 m, x ±0,27; piernas cortas de 0,19 m de grueso en x ±0,117; pies de 0,2 m de ancho.
La hoja se contradice en dos cosas y decide la mayoría: los tirantes no se cruzan a la espalda (bajan en V hasta la
cinta de la cintura, con un lazo de dos caídas en el centro; así en la espalda y en el detalle del peto), y el
límite de las mejillas sigue el frente y la espalda, no los tres cuartos (donde sube más).

El mazo y el lápiz son objetos aparte, emparentados a los huesos `RightHand` y `Spine1`: en Unity cuelgan de esos
huesos y se pueden quitar. En la pose de descanso el brazo derecho cuelga y el mango del mazo apunta hacia delante;
todos los clips doblan el codo derecho 60° (`SOSTENER`), así que en el juego el mazo está de pie como en la hoja.
"""

import math
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import personaje_base as base  # noqa: E402
from personaje_base import *  # noqa: E402,F401,F403

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/brumo/brumo_v1.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Brumo.fbx")
VISTAS = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/brumo/vistas")
QUE = args[3] if len(args) > 3 else "todo"
HOJA_PNG = os.path.join(RAIZ, "Art/Personajes/conceptos/brumo-v1.png")
GATO_BLEND = os.path.join(RAIZ, "Art/Gato/gato_animaciones.blend")
MORA_BLEND = os.path.join(RAIZ, "Art/Personajes/mora/mora_v1.blend")

escena_vacia()

# ---------------------------------------------------------------- materiales (colores de la hoja, sRGB)

MATERIALES = {
    "Pelaje": color("#5e4c46"),        # antifaz, nuca, exterior de las orejas, brazos y piernas
    "PelajeOscuro": color("#4a3b35"),  # manos y pies
    "PelajeGris": color("#8a766c"),    # cola
    "Franja": color("#e6d2c0"),        # franja, hocico, cejas y punta de la cola
    "Mejilla": color("#bba696"),       # mejillas gris claro
    "OrejaDentro": color("#b48c76"),
    "Ojos": color("#3a2418"),
    "Brillo": (color("#ffffff"), 0.6),
    "Nariz": color("#5a3e32"),
    "Boca": color("#45302a"),
    "Camisa": color("#d8bfa3"),
    "Cuero": color("#7c4e33"),         # mandil
    "CueroClaro": color("#8c5a3a"),    # bolsillos
    "CueroOscuro": color("#874b34"),   # tirantes, cinta y lazo (más rojizos)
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


def tabla(xs, ys, x):
    """Interpolación lineal en una tabla (xs crecientes)."""
    if x <= xs[0]:
        return ys[0]
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return ys[-1]


def az(q):
    """Ángulo desde delante (0) hacia el costado (90) y la espalda (180), en grados."""
    return abs(math.degrees(math.atan2(q.x, -q.y)))


# ---------------------------------------------------------------- cabeza

CAB_C = Vector((0.0, 0.005, 0.754))
CAB_R = (0.276, 0.222, 0.196)
# Perfil de la silueta de frente: ancho medido / ancho de la elipse, por altura (d.z). Abajo es ancha y casi plana
# (mejillas y papada); arriba, el cráneo se estrecha y la coronilla es amplia.
U_T = [-1.0, -0.95, -0.9, -0.8, -0.7, -0.5, -0.3, -0.1, 0.1, 0.3, 0.5, 0.7, 0.85, 0.95, 1.0]
SX_T = [1.62, 1.52, 1.40, 1.24, 1.17, 1.10, 1.045, 0.99, 0.93, 0.89, 0.875, 0.89, 0.92, 0.94, 0.95]
HOCICO_Z = 0.665


def cabeza_def(q, d):
    x, y, z = q
    sx = tabla(U_T, SX_T, d.z)
    x *= sx
    y *= 1.0 + (sx - 1.0) * 0.7
    za = CAB_C.z + z
    delante = max(0.0, -d.y)
    # Nuca y mofletes llenos por detrás; frente algo plana sobre el hocico (el «stop» de los tres cuartos).
    if d.y > 0:
        y *= 1.06
    y *= 1.0 - 0.07 * delante * campana(za, 0.83, 0.07)
    # Hocico: bulto ancho y corto delante y abajo.
    y -= 0.1 * math.exp(-((x / 0.122) ** 2 + ((za - HOCICO_Z) / 0.09) ** 2)) * delante ** 1.5
    return (x, y, z)


cabeza = pj.forma("Cabeza", CAB_C, CAB_R, "Pelaje", ["Head"], seg=46, anillos=32, deformar=cabeza_def)

ZB_AZ = [0, 26, 37, 57, 75, 90, 110, 120, 135, 152, 165, 180]
ZB_Z = [-0.07, -0.066, -0.063, -0.034, -0.004, 0.012, -0.02, -0.045, -0.095, -0.17, -0.2, -0.21]


def mejilla(q):
    a = az(q)
    return q.z - (tabla(ZB_AZ, ZB_Z, a) + 0.003 * dientes(a / 360.0, 22))


pj.pintar(cabeza, "Mejilla", mejilla)

FR_S = [-180, -110, -95, -80, -62, -50, -30, 0, 30, 60, 90, 120, 150, 180]
FR_W = [0.046, 0.046, 0.047, 0.05, 0.06, 0.07, 0.078, 0.082, 0.08, 0.075, 0.068, 0.06, 0.054, 0.05]
HOC_ZC = HOCICO_Z - 0.005 - CAB_C.z


def franja(q):
    s = math.degrees(math.atan2(q.y, q.z))
    f_franja = abs(q.x) - tabla(FR_S, FR_W, s) + 0.0015 * dientes(s / 360.0, 60)
    b = 0.072 if q.z > HOC_ZC else 0.095
    f_hocico = max((q.x / 0.134) ** 2 + ((q.z - HOC_ZC) / b) ** 2 - 1.0, q.y)
    return min(f_franja, f_hocico * 0.1)


pj.pintar(cabeza, "Franja", franja)

# ---- orejas: copas redondas, por fuera oscuras y por dentro rosadas


def oreja(s):
    lado = "L" if s > 0 else "R"
    c = Vector((s * 0.143, 0.035, 0.928))
    giro = rot("Z", s * 15) @ rot("Y", s * 12)

    def copa(q, d):
        x, y, z = q
        r = math.sqrt(d.x * d.x + d.z * d.z)
        if d.y < 0:
            y += 0.034 * max(0.0, 1.0 - (r / 0.85) ** 2)
        return (x, y, z)

    p = pj.forma(f"Oreja{lado}", c, (0.066, 0.03, 0.064), "Pelaje", [f"Oreja.{lado}", "Head"], seg=18, anillos=12,
                 deformar=copa, giro=giro)
    pj.pintar(p, "OrejaDentro", lambda q: max(math.hypot(q.x + s * 0.006, q.z + 0.008) - 0.043, q.y - 0.012))
    return p


orejas = [oreja(1), oreja(-1)]

# ---- cara: ojos, cejas, nariz, boca (proyectados desde delante, como se ven en la hoja)

OJO_Z = 0.76
OJO_X = 0.093


def ovalo(ax, ay, n=20, huevo=0.0):
    return [(ax * math.cos(2 * math.pi * k / n), ay * math.sin(2 * math.pi * k / n) * (1 - huevo * math.sin(2 * math.pi * k / n)))
            for k in range(n)]


for s in (1, -1):
    lado = "L" if s > 0 else "R"
    o = Vector((s * OJO_X, 0.0, OJO_Z))
    pj.calco(f"Ojo{lado}", cabeza, ovalo(0.025, 0.039), "Ojos", ["Head"], o, separacion=0.0018, escalas=(1.0, 0.6, 0.2))
    pj.calco(f"Brillo{lado}", cabeza, ovalo(0.0078, 0.0078, 10), "Brillo", ["Head"], o + Vector((-s * 0.007, 0, 0.018)),
             separacion=0.0035, escalas=(1.0, 0.4))
    # Ceja: arco crema grueso sobre el ojo.
    ce = Vector((s * 0.11, 0.0, 0.85))
    pj.trazo(f"Ceja{lado}", cabeza, [(-0.041, -0.013), (-0.035, -0.002), (-0.02, 0.007), (0.0, 0.011), (0.02, 0.007), (0.035, -0.001), (0.041, -0.012)],
             [0.007, 0.021, 0.028, 0.031, 0.028, 0.021, 0.007], "Franja", ["Head"], ce, separacion=0.0018)

# Nariz: triángulo redondeado y grande en lo alto del hocico, con dos orificios.
p_nariz, n_nariz = pj.en_superficie(cabeza, Vector((0, 0, 0.697)), DERECHA, FRENTE)


def nariz_def(q, d):
    x, y, z = q
    x *= 1.0 + 0.22 * d.z
    z *= 1.0 - 0.1 * abs(d.x)
    if d.y < 0 and d.z < 0.2:
        for gx in (-0.02, 0.02):
            y += 0.009 * campana(x, gx, 0.008) * campana(z, -0.016, 0.01)
    return (x, y, z)


pj.forma("Nariz", p_nariz + n_nariz * 0.016, (0.053, 0.034, 0.036), "Nariz", ["Head"], seg=18, anillos=12, deformar=nariz_def)
# Boca: sonrisa ancha y raya bajo la nariz.
pj.trazo("Boca", cabeza, [(-0.07, 0.02), (-0.05, 0.0), (-0.026, -0.012), (0.0, -0.016), (0.026, -0.012), (0.05, 0.0),
                          (0.07, 0.02)],
         [0.003, 0.0055, 0.006, 0.006, 0.006, 0.0055, 0.003], "Boca", ["Head"], Vector((0, 0, 0.635)), separacion=0.002)
pj.trazo("Filtrum", cabeza, [(0.0, 0.03), (0.0, 0.012), (0.0, -0.015)], [0.0055, 0.0055, 0.005], "Boca", ["Head"],
         Vector((0, 0, 0.635)), separacion=0.002)

# ---------------------------------------------------------------- cuerpo (bajo la ropa)

TORSO = [
    (0.19, 0.0, 0.0, 0.10, 0.08),
    (0.22, 0.0, 0.0, 0.17, 0.14),
    (0.27, 0.0, 0.0, 0.192, 0.158),
    (0.33, 0.0, 0.0, 0.197, 0.162),
    (0.39, 0.0, 0.0, 0.19, 0.157),
    (0.44, 0.0, 0.004, 0.18, 0.15),
    (0.48, 0.0, 0.008, 0.172, 0.142),
    (0.515, 0.0, 0.01, 0.152, 0.124),
    (0.545, 0.0, 0.012, 0.112, 0.098),
    (0.575, 0.0, 0.012, 0.075, 0.068),
]
torso = pj.loft("Torso", TORSO, "Camisa", ["Hips", "Spine", "Spine1", "Neck"], seg=28, pasos=2)
# Garganta oscura entre los picos del cuello.
pj.pintar(torso, "Pelaje", lambda q: max(abs(q.x) - (0.008 + (q.z - 0.49) * 1.3), 0.49 - q.z, q.z - 0.545, q.y + 0.03))

for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    # Pierna corta y gruesa; pie ancho y redondo con tres surcos entre los dedos.
    pj.tubo(f"Pierna{lado}", [(s * 0.112, 0.0, 0.29), (s * 0.117, -0.002, 0.2), (s * 0.12, -0.004, 0.12), (s * 0.122, -0.004, 0.06)],
            [0.085, 0.094, 0.095, 0.092], "Pelaje", [f"{lado}UpLeg", f"{lado}Leg", "Hips"], seg=16, pasos=3,
            tapas=("redonda", "plana"))

    def pie_def(q, d):
        x, y, z = q
        z = max(z, -0.038)
        if d.y < -0.2 and d.z > -0.85:
            for gx in (-0.034, 0.0, 0.034):
                y += 0.012 * campana(x, gx, 0.0065) * suave(-0.2, -0.65, d.y)
        return (x, y, z)

    pj.forma(f"Pie{lado}", (s * 0.125, -0.035, 0.04), (0.1, 0.112, 0.042), "PelajeOscuro", [f"{lado}Foot", f"{lado}ToeBase"],
             seg=24, anillos=12, deformar=pie_def)

    # Brazo: manga corta abullonada, rollo del remango, antebrazo de pelo y mano de manopla.
    hombro, codo, muneca, fin = (Vector((s * p[0], p[1], p[2])) for p in (BRAZO["hombro"], BRAZO["codo"], BRAZO["muneca"],
                                                                         BRAZO["fin"]))
    eje_b = (codo - hombro).normalized()
    pj.tubo(f"Manga{lado}", [(s * 0.14, 0.0, 0.458), hombro + Vector((0, 0, -0.012)), hombro + eje_b * 0.05],
            [0.055, 0.059, 0.055], "Camisa", [f"{lado}Shoulder", f"{lado}Arm", "Spine1"], seg=14, pasos=3)
    cc = hombro + eje_b * 0.072
    eje_p = (eje_b + Vector((0, 0, -0.6))).normalized()      # el remango cae más vertical que el brazo
    ref = eje_p.orthogonal().normalized()
    ref2 = eje_p.cross(ref)
    pj.tubo(f"Puno{lado}", [cc + (ref * math.cos(a) + ref2 * math.sin(a)) * 0.057 for a in [2 * math.pi * k / 10 for k in range(10)]],
            [0.036] * 10, "Camisa", [f"{lado}Arm", f"{lado}ForeArm"], seg=8, pasos=2, cerrado=True)
    ante = pj.tubo(f"Antebrazo{lado}", [cc - eje_b * 0.01, codo + (muneca - codo) * 0.5, muneca], [0.052, 0.052, 0.05], "Pelaje",
                   [f"{lado}Arm", f"{lado}ForeArm", f"{lado}Hand"], seg=12, pasos=2)
    pj.pintar(ante, "PelajeOscuro", lambda q: q.z - 0.345 + 0.006 * dientes(math.atan2(q.y, q.x - s * 0.25) / 6.283, 7))
    eje_m = (muneca - fin).normalized()
    giro = eje_m.to_track_quat("Z", "Y").to_matrix().to_4x4()
    if s > 0:
        # Mano izquierda abierta: manopla con pulgar delante y surcos entre los dedos.
        def mano_def(q, d, s=s):
            x, y, z = q
            x *= 1.0 + 0.1 * campana(d.z, -0.4, 0.4)
            pulgar = campana(d.x * s, -0.55, 0.35) * campana(d.y, -0.75, 0.4) * campana(d.z, 0.05, 0.35)
            x -= s * 0.014 * pulgar
            y -= 0.014 * pulgar
            if d.z < 0.1 and d.y < 0.3:
                for gx in (-0.019, 0.0, 0.019):
                    y += 0.005 * campana(x, gx, 0.0045) * suave(0.1, -0.3, d.z) * (1 if d.y < 0 else 0.3)
            return (x, y, z)

        pj.forma(f"Mano{lado}", (muneca + fin) / 2 + Vector((0, 0, -0.005)), (0.056, 0.055, 0.064), "PelajeOscuro",
                 [f"{lado}Hand", f"{lado}ForeArm"], seg=20, anillos=14, deformar=mano_def, giro=giro)
    else:
        # Mano derecha cerrada en puño alrededor del mango (que la cruza hacia delante): nudillos hacia fuera.
        def puno_def(q, d, s=s):
            x, y, z = q
            pulgar = campana(d.x * s, -0.6, 0.35) * campana(d.y, -0.7, 0.4) * campana(d.z, 0.25, 0.35)
            y -= 0.012 * pulgar
            if d.x * s > 0.1:
                for gz in (-0.02, 0.0, 0.02):
                    x -= s * 0.005 * campana(z, gz, 0.0045) * suave(0.1, 0.6, d.x * s)
            return (x, y, z)

        pj.forma(f"Mano{lado}", (muneca + fin) / 2 + Vector((0, -0.004, 0.0)), (0.056, 0.054, 0.056), "PelajeOscuro",
                 [f"{lado}Hand", f"{lado}ForeArm"], seg=20, anillos=14, deformar=puno_def, giro=giro)

# Cola: corta y gorda, cuelga bajo el mandil; punta crema en llamas.
cola = pj.forma("Cola", (0.0, 0.215, 0.175), (0.074, 0.058, 0.088), "PelajeGris", ["Hips", "Tail1", "Tail2", "Tail3"], seg=18,
                anillos=12, giro=rot("X", 22), deformar=lambda q, d: (q[0] * (1 - 0.22 * suave(0.1, -1.0, d.z)),
                                                                       q[1] * (1 - 0.22 * suave(0.1, -1.0, d.z)), q[2]))
pj.pintar(cola, "Franja", lambda q: max(q.z + 0.026 + 0.02 * dientes(math.atan2(q.y, q.x) / 6.283, 5, 0.25), -q.y - 0.03))

# ---------------------------------------------------------------- ropa: cuello de la camisa

cuello_pts = []
for k in range(16):
    a = 2 * math.pi * k / 16
    cuello_pts.append((0.097 * math.sin(a), 0.012 - 0.092 * math.cos(a), 0.553 - 0.01 * math.cos(a)))
pj.cinta("Cuello", cuello_pts, lambda p: Vector((p.x, p.y - 0.012, 0.25)), 0.036, 0.014, "Camisa", ["Neck", "Spine1"],
         cerrada=True, pasos=2)
for s in (1, -1):
    pico = pj.calco(f"PicoCuello{'L' if s > 0 else 'R'}", torso,
                    [(s * 0.012, 0.548), (s * 0.05, 0.545), (s * 0.088, 0.532), (s * 0.072, 0.505), (s * 0.055, 0.493),
                     (s * 0.02, 0.51)], "Camisa", ["Spine1", "Neck"], Vector((0, 0, 0)), separacion=0.004, escalas=(1.0, 0.5))
    pj.engrosar(pico, 0.005)
pb, nb = pj.rayo(torso, Vector((0, -0.5, 0.487)), FRENTE)
pj.forma("BotonCamisa", pb + nb * 0.004, (0.009, 0.009, 0.004), "Cuero", ["Spine1"], seg=10, anillos=6,
         giro=nb.to_track_quat("Z", "Y").to_matrix().to_4x4())

# ---------------------------------------------------------------- mandil: peto y faldón de una pieza

MANDIL = [
    (0.15, 0.0, 0.0, 0.238, 0.205),
    (0.21, 0.0, 0.0, 0.228, 0.197),
    (0.27, 0.0, -0.002, 0.217, 0.186),
    (0.33, 0.0, -0.003, 0.208, 0.175),
    (0.37, 0.0, -0.002, 0.202, 0.168),
    (0.41, 0.0, 0.0, 0.197, 0.163),
    (0.45, 0.0, 0.004, 0.19, 0.158),
    (0.478, 0.0, 0.007, 0.18, 0.152),
]
ARCO_Z = [0.15, 0.33, 0.35, 0.37, 0.39, 0.41, 0.45, 0.478]
ARCO_A = [180.0, 180.0, 150.0, 90.0, 62.0, 57.0, 53.0, 50.5]
mandil = pj.loft("Mandil", MANDIL, "Cuero", ["Hips", "Spine", "Spine1"], seg=42, pasos=2,
                 arco=lambda z: (-tabla(ARCO_Z, ARCO_A, z), tabla(ARCO_Z, ARCO_A, z)))
# Soldar la costura de atrás donde el faldón da la vuelta entera.
bmesh.ops.remove_doubles(pj.bm, verts=[v for v in mandil.verts if v.is_valid], dist=1e-5)
mandil.verts = [v for v in mandil.verts if v.is_valid]


def bajo(a):
    """Altura del bajo según el ángulo: delante y en los costados 0,15; el paño de atrás, más corto."""
    return 0.15 + 0.046 * suave(140.0, 152.0, a)


for v in mandil.verts:
    if v.co.z < 0.33:
        a = abs(math.degrees(math.atan2(v.co.x, -v.co.y)))
        v.co.z = 0.33 - (0.33 - v.co.z) * (0.33 - bajo(a)) / (0.33 - 0.15)
pj.engrosar(mandil, 0.008)

# Caídas de los costados por detrás (el mandil se cruza sobre el paño de atrás).
for s in (1, -1):
    def arco_caida(z, s=s):
        return (118.0, 148.0) if s > 0 else (-148.0, -118.0)
    caida = pj.loft(f"Caida{'L' if s > 0 else 'R'}", [(0.155, 0.0, 0.0, 0.247, 0.214), (0.26, 0.0, -0.002, 0.226, 0.195),
                                                      (0.37, 0.0, -0.002, 0.211, 0.177)],
                    "Cuero", ["Hips", "Spine"], seg=6, pasos=2, arco=arco_caida)
    pj.engrosar(caida, 0.007)


def rect(w, h, r=0.012, n=4, tramo=0.012):
    """Rectángulo de esquinas redondas con los lados partidos cada `tramo`: sobre una superficie curva, un lado
    largo sin puntos queda por debajo de ella (la flecha de la cuerda) y la superficie asoma."""
    esquinas = []
    for (qx, qy, a0) in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180),
                         (w / 2 - r, -h / 2 + r, 270)):
        esquinas.append([(qx + r * math.cos(math.radians(a0 + 90 * k / (n - 1))),
                          qy + r * math.sin(math.radians(a0 + 90 * k / (n - 1)))) for k in range(n)])
    pts = []
    for i, arco_ in enumerate(esquinas):
        pts.extend(arco_)
        a, b = arco_[-1], esquinas[(i + 1) % 4][0]
        m = int(math.dist(a, b) / tramo)
        pts.extend((a[0] + (b[0] - a[0]) * k / (m + 1), a[1] + (b[1] - a[1]) * k / (m + 1)) for k in range(1, m + 1))
    return pts


def pespunte(nombre, sobre, linea, origen, huesos, paso=0.016, largo=0.0085, ancho=0.0028, separacion=0.0035):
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
        p0, p1 = punto(t - largo / 2), punto(t + largo / 2)
        pj.trazo(f"{nombre}{i}", sobre, [p0, p1], [ancho, ancho], "Costura", huesos, origen, separacion=separacion, pasos=1)


def bolsillo(nombre, cx, cz, w, h, huesos):
    """Bolsillo de parche con dobladillo arriba y pespunte en U."""
    b = pj.calco(nombre, mandil, rect(w, h, tramo=0.02), "CueroClaro", huesos, Vector((cx, 0, cz)), separacion=0.003,
                 escalas=(1.0, 0.55, 0.15))
    pj.engrosar(b, 0.005)
    t = pj.calco(f"{nombre}Doblez", [mandil, b], rect(w + 0.004, 0.026, 0.008, n=3, tramo=0.02), "CueroClaro", huesos,
                 Vector((cx, 0, cz + h / 2 - 0.012)), separacion=0.004, escalas=(1.0, 0.5))
    pj.engrosar(t, 0.004)
    m = 0.013
    pespunte(f"{nombre}Pespunte", [b, t], [(-w / 2 + m, h / 2 - 0.03), (-w / 2 + m, -h / 2 + m), (w / 2 - m, -h / 2 + m),
                                          (w / 2 - m, h / 2 - 0.03)], Vector((cx, 0, cz)), huesos)
    pespunte(f"{nombre}PespunteDoblez", [b, t], [(-w / 2 + 0.008, h / 2 - 0.022), (w / 2 - 0.008, h / 2 - 0.022)],
             Vector((cx, 0, cz)), huesos, separacion=0.003)
    return b


bolsillo("BolsilloPecho", 0.06, 0.374, 0.135, 0.09, ["Spine", "Spine1"])
for s in (1, -1):
    bolsillo(f"Bolsillo{'L' if s > 0 else 'R'}", s * 0.11, 0.243, 0.17, 0.144, ["Hips", "Spine"])

# Botones de latón en las esquinas del peto.
for s in (1, -1):
    pb, nb = pj.rayo(mandil, Vector((s * 0.105, -0.5, 0.457)), FRENTE)
    pj.forma(f"BotonPeto{'L' if s > 0 else 'R'}", pb + nb * 0.012, (0.017, 0.017, 0.008), "Laton", ["Spine1"], seg=10,
             anillos=6, giro=nb.to_track_quat("Z", "Y").to_matrix().to_4x4())

# Tirantes: del botón suben por el pecho, pasan el hombro y bajan en V por la espalda hasta la cinta.
cuerpo = [torso, mandil]
for s in (1, -1):
    pts, nrm = [], []
    # Delante y detrás, rayos horizontales; sobre el hombro, rayos hacia un centro bajo la clavícula.
    for kind, x, z in (("f", 0.106, 0.447), ("f", 0.112, 0.475), ("h", 0.116, 35.0), ("h", 0.119, 60.0), ("h", 0.121, 85.0),
                       ("h", 0.121, 110.0), ("h", 0.119, 135.0), ("b", 0.112, 0.49), ("b", 0.102, 0.445), ("b", 0.093, 0.405),
                       ("b", 0.088, 0.372)):
        if kind == "h":
            psi = math.radians(z)
            fuera = Vector((0.0, -math.cos(psi), math.sin(psi)))
            p, n = pj.rayo(cuerpo, Vector((s * x, 0.0, 0.42)) + fuera * 0.6, -fuera)
        elif kind == "f":
            p, n = pj.rayo(cuerpo, Vector((s * x, -0.5, z)), FRENTE)
        else:
            p, n = pj.rayo(cuerpo, Vector((s * x, 0.5, z)), DETRAS)
        pts.append(p + n * 0.006)
        nrm.append(n)
    pj.cinta(f"Tirante{'L' if s > 0 else 'R'}", pts, nrm, 0.054, 0.008, "CueroOscuro", ["Spine", "Spine1"], pasos=2)

# Cinta de la cintura (de un costado del peto al otro por la espalda) y lazo en el centro de la espalda.
pts, nrm = [], []
for th in list(range(95, 181, 12)) + list(range(-179, -94, 12)) + [-95]:
    a = math.radians(th)
    p, n = pj.rayo(cuerpo, Vector((0.5 * math.sin(a), -0.5 * math.cos(a), 0.366)), (-math.sin(a), math.cos(a), 0))
    pts.append(p + n * 0.007)
    nrm.append(n)
pj.cinta("Cinta", pts, nrm, 0.048, 0.01, "CueroOscuro", ["Hips", "Spine"], pasos=2)
p_lazo, n_lazo = pj.rayo(cuerpo, Vector((0, 0.5, 0.366)), DETRAS)
nudo = p_lazo + n_lazo * 0.02
pj.forma("Nudo", nudo, (0.034, 0.016, 0.03), "CueroOscuro", ["Hips", "Spine"], seg=12, anillos=8,
         deformar=lambda q, d: (q[0] * (1 + 0.12 * abs(d.z)), q[1], q[2] * (1 + 0.1 * abs(d.x))))
for s in (1, -1):
    # Dos caídas anchas que bajan en V invertida desde el nudo.
    pts, nrm = [], []
    for x, z in ((0.014, 0.36), (0.036, 0.322), (0.056, 0.285), (0.066, 0.262)):
        p, n = pj.rayo(cuerpo, Vector((s * x, 0.5, z)), DETRAS)
        pts.append(p + n * (0.02 - 0.006 * (0.36 - z) / 0.1))
        nrm.append(n)
    pj.cinta(f"Lazo{'L' if s > 0 else 'R'}", pts, nrm, 0.058, 0.012, "CueroOscuro", ["Hips", "Spine"], pasos=2)

# ---------------------------------------------------------------- montaje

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
MUNECA_R = Vector((-BRAZO["muneca"][0], BRAZO["muneca"][1], BRAZO["muneca"][2]))
FIN_R = Vector((-BRAZO["fin"][0], BRAZO["fin"][1], BRAZO["fin"][2]))
F = (MUNECA_R + FIN_R) / 2 + Vector((0, -0.004, 0))        # centro del puño
A = (FIN_R - MUNECA_R).normalized()                         # muñeca → dedos
H = (Vector((0, -1, 0)) - A * A.y * -1).normalized()     # mango, hacia la cabeza (delante)
K = (Vector((-1, 0, 0)) * math.cos(math.radians(20)) + A * math.sin(math.radians(20)))
K = (K - H * K.dot(H)).normalized()                       # eje de la cabeza (sale hacia fuera y hacia los dedos)
MAZO_C = F + H * 0.13
LARGO_CAB, RADIO_CAB = 0.172, 0.064
cab = pm.tubo("MazoCabeza", [MAZO_C - K * LARGO_CAB / 2, MAZO_C - K * (LARGO_CAB / 2 - 0.012), MAZO_C + K * (LARGO_CAB / 2 - 0.012),
                             MAZO_C + K * LARGO_CAB / 2],
              [RADIO_CAB - 0.01, RADIO_CAB, RADIO_CAB, RADIO_CAB - 0.01], "Madera", ["RightHand"], seg=16, pasos=1,
              ancho=H, tapas=("plana", "plana"))
# Testas más oscuras y vetas a lo largo (las tablillas de la hoja).
pm.pintar(cab, "MaderaOscura", lambda q: abs((q - MAZO_C).dot(K)) * -1 + LARGO_CAB / 2 - 0.006, partes_extra=())
for i, ang in enumerate((-60, 0, 60, 120, 180, 240)):
    a = math.radians(ang + 15)
    dir_r = (H * math.cos(a) + K.cross(H) * math.sin(a)).normalized()
    origen = MAZO_C + dir_r * 0.3
    pm.trazo(f"MazoVeta{i}", cab, [(-LARGO_CAB / 2 + 0.016, 0.0), (LARGO_CAB / 2 - 0.016, 0.0)], [0.0035, 0.0035],
             "MaderaOscura", ["RightHand"], origen, derecha=K, hacia=-dir_r, separacion=0.0015, pasos=1)
mango_a = F - H * 0.13
mango_b = MAZO_C - H * (RADIO_CAB - 0.01)
pm.tubo("MazoMango", [mango_a, F, mango_b], [0.019, 0.017, 0.0165], "Madera", ["RightHand"], seg=10, pasos=2,
        tapas=("redonda", "plana"))

# ---- lápiz de carpintero en el bolsillo del pecho (asoma por arriba, inclinado hacia fuera)

pl = Personaje("Brumo_Lapiz", HUESOS, MATERIALES)
L1 = Vector((0.1, -0.155, 0.476))                              # goma
dir_l = Vector((0.24, -0.05, 1.0)).normalized()
L0 = L1 - dir_l * 0.13


def en_lapiz(t):
    return L0 + (L1 - L0) * t


pl.tubo("Lapiz", [en_lapiz(0.1), en_lapiz(0.86)], [0.0125, 0.0125], "Lapiz", ["Spine1"], seg=6, pasos=1, tapas=("plana", "plana"))
pl.tubo("LapizVirola", [en_lapiz(0.855), en_lapiz(0.91)], [0.0132, 0.0132], "Metal", ["Spine1"], seg=10, pasos=1,
        tapas=("plana", "plana"))
pl.tubo("LapizGoma", [en_lapiz(0.905), en_lapiz(1.0)], [0.0125, 0.012], "Goma", ["Spine1"], seg=10, pasos=1,
        tapas=("plana", "redonda"))
pl.tubo("LapizPunta", [en_lapiz(0.105), en_lapiz(0.02)], [0.0125, 0.003], "MaderaLapiz", ["Spine1"], seg=6, pasos=1,
        tapas=("plana", "plana"))

mazo = objeto_aparte(pm, "Brumo_Mazo", rig, "RightHand")
mazo["cabeza_centro"] = tuple(MAZO_C)     # para medir los golpes (en reposo, coordenadas del modelo)
mazo["cabeza_eje"] = tuple(K)
lapiz = objeto_aparte(pl, "Brumo_Lapiz", rig, "Spine1")

# ---------------------------------------------------------------- clips

# El brazo derecho sostiene el mazo en todos los clips: el codo doblado 60° pone el mango de pie (como en la hoja).
SOSTENER = {"RightArm": {"X": -18, "Y": -12}, "RightForeArm": {"X": -50}}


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
# vertical. Medido en Blender: en el fotograma 13 el centro de la cabeza queda en (−0,04, −0,24, 0,41) con el eje a
# 14° de la vertical. El hombro adelanta la clavícula (25°) porque los brazos chibi no llegan más lejos. La izquierda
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
HOJA = {"alto": 1024, "ancho": 1180, "px_por_m": 562 / 0.95, "suelo": 819,
        "centros": {"frente": 216, "tresc": 596, "espalda": 977}, "giros": {"tresc": -38.0}}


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


estudio = Estudio()
estudio.vista("//brumo_tresc.png", 512, 1024, HOJA["px_por_m"], suelo_px=HOJA["suelo"], giro=-38.0, renderizar=False)
os.makedirs(os.path.dirname(os.path.abspath(BLEND)), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND))
exportar_fbx_con(rig, [malla, mazo, lapiz], os.path.abspath(FBX), animaciones=True)

# Pose de la hoja (solo para comparar; se crea después de exportar y no sale en el FBX): la de sostener el mazo.
POSE_HOJA = accion(rig, "_Hoja", 1, {0: dict(SOSTENER)}, False)

if QUE in ("todo", "hoja"):
    poner_accion(rig, POSE_HOJA, 0)
    vistas = vistas_de_hoja(estudio, VISTAS, "brumo", HOJA)
    montar_comparacion(HOJA_PNG, vistas, HOJA, os.path.join(VISTAS, "cmp_Brumo.jpg"),
                       superpuesta=os.path.join(VISTAS, "cmp_Brumo_contorno.jpg"),
                       recortes={"cara": (46, 222, 340, 280, os.path.join(VISTAS, "cmp_Brumo_cara.jpg"), 2),
                                 "cara_tresc": (428, 222, 340, 280, os.path.join(VISTAS, "cmp_Brumo_cara_tresc.jpg"), 2),
                                 "cuerpo": (10, 480, 420, 350, os.path.join(VISTAS, "cmp_Brumo_cuerpo.jpg"), 1),
                                 "espalda": (790, 480, 380, 350, os.path.join(VISTAS, "cmp_Brumo_espalda.jpg"), 1)})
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
