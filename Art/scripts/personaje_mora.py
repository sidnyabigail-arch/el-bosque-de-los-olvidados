"""Mora, la cartógrafa (El bosque de los olvidados, H8): zorra joven adulta de 0,90 m, chibi. Versión 2.

Hoja de concepto aprobada: Art/Personajes/conceptos/mora-v1.png. Base común: Art/scripts/personaje_base.py,
patas con dedos y comparación por zonas: Art/scripts/personaje_detalles.py (receta en Art/Personajes/LEEME.md).

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_mora.py -- \
        Art/Personajes/mora/mora_v2.blend Art/Personajes/fbx/Mora.fbx Art/Personajes/mora/vistas [todo|hoja|nada]

`hoja` saca solo las vistas y comparaciones con la hoja (también `cmp_Mora_detalles.jpg`, recortes a 2×);
`todo` añade las poses, la prueba con un clip del gato y Mora junto al gato; `nada`, solo .blend y FBX.
La v1 (`mora_v1.blend`, `Mora_v1.fbx`) se conserva; este script ya solo hace la v2.

Medidas tomadas de la hoja (vista de frente: cráneo en la fila 281, suelo en la 887 → 673 px/m con 0,90 m
hasta lo alto del cráneo, como el gato, cuyas orejas también sobresalen de sus 0,85 m). En la v2 se midieron
otra vez con rejilla y silueta por alturas:
- cabeza de 0,565 a 0,91 m, 0,42 m de ancho; picos de las mejillas a 0,70 m, ±0,25 m, y un mechón crema a
  0,65 m, ±0,24 m; mandíbula en U ancha (±0,21 m a 0,62 m; ±0,185 m a 0,60 m), barbilla plana, no en punta;
- orejas: punta a 1,075 m y x ±0,145; el borde de dentro nace casi en el centro de lo alto del cráneo
  (x ±0,015) y el de fuera baja recto por x ±0,23 hasta 0,75 m; mechón crema de tres pétalos de 0,10 × 0,13 m
  en la base, que asoma por encima del cráneo;
- ojos a 0,715 m y ±0,097 m: abertura de 0,10 × 0,096 m inclinada 11° (lo alto hacia fuera); iris alto y
  estrecho, de 0,058 × 0,086 m, pegado al lado de la nariz (el blanco es una media luna por fuera); ribete
  oscuro grueso (1,5 cm arriba) por encima y por fuera, con una sola pestaña arriba y fuera; brillo a la
  izquierda y arriba del iris en los dos ojos;
- cejas en media luna de 0,066 × 0,03 m a 0,818 m; nariz de 0,046 × 0,032 m a 0,668 m; boca en U de
  0,076 m, con las puntas a 0,641 m y el fondo a 0,624 m; el crema sube hasta lo alto de la nariz;
- pañuelo a 0,51–0,58 m; chaleco de 0,26 a 0,53 m; cinturón a 0,29–0,33 m; manos a 0,27–0,40 m, x ±0,205 m:
  puño suelto de tres dedos (surcos finos) y el pulgar delante y hacia dentro;
- muslo de 0,156 m de lado a 0,21 m y espinilla de 0,137 m; calcetines oscuros por debajo de 0,15 m; pies
  de 0,13 m de ancho y 0,088 m de alto con tres dedos (dos surcos), girados 12° hacia fuera;
- cola grande (0,24 × 0,33 m) con la mitad del extremo crema en zigzag.
El lápiz va tras la oreja izquierda (+X), como en el frente, los tres cuartos y el primer plano de la hoja
(en la espalda la hoja lo pinta al otro lado). El tubo de mapas cruza la espalda del hombro derecho a la
cadera izquierda; la correa pasa por el hombro izquierdo y cruza el pecho. En la hoja la cara de frente es
plana y en tres cuartos asoma un hocico corto: el modelo lleva un hocico de unos 6 cm.
La hoja no es coherente con la cola: de frente y en tres cuartos sale hacia la derecha de Mora hasta
x −0,31 m, junto a la pierna; de espaldas cuelga centrada. Manda la mayoría (frente y tres cuartos): de
espaldas, la comparación pone la cola como cuelga en la hoja (girada detrás con Tail1, `cola_atras`).
Las vistas se comparan con la cámara a 0° de elevación (la hoja no tiene picado) y con el eje en las columnas
229, 607 y 955, las que mejor encajan la silueta entera.
"""

import math
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import personaje_base as base  # noqa: E402
from personaje_base import *  # noqa: E402,F401,F403
from personaje_detalles import (interpolar, mano_con_dedos, panel_detalles, petalo, pie_con_dedos,  # noqa: E402
                                vistas_detalle)

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/mora/mora_v2.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Mora.fbx")
VISTAS = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/mora/vistas")
QUE = args[3] if len(args) > 3 else "todo"
HOJA_PNG = os.path.join(RAIZ, "Art/Personajes/conceptos/mora-v1.png")
GATO_BLEND = os.path.join(RAIZ, "Art/Gato/gato_animaciones.blend")
LUZ, AMBIENTE = 1.45, 0.92      # estudio: calibrado para que los colores iluminados salgan como en la hoja
# Recortes de cmp_Mora_detalles.jpg: (nombre, x, y, ancho, alto) en píxeles de la hoja.
FILAS_DETALLES = [2, 2, 4, 2, 2, 2]
DETALLES = [("cara_frente", 50, 290, 360, 220), ("cara_tresc", 440, 290, 320, 220), ("orejas", 50, 150, 350, 190),
            ("orejas_tresc", 450, 150, 300, 190), ("mano_der", 50, 590, 130, 130), ("mano_izq", 310, 590, 130, 130),
            ("mano_tresc", 465, 590, 130, 130), ("mano_espalda", 780, 590, 130, 130), ("pies", 120, 770, 240, 125),
            ("pies_tresc", 500, 770, 240, 125), ("cola", 20, 680, 160, 210), ("cola_espalda", 830, 640, 250, 255),
            ("pecho", 130, 490, 220, 250), ("espalda", 780, 490, 340, 220)]

escena_vacia()

# ---------------------------------------------------------------- materiales (colores de la hoja, sRGB)

MATERIALES = {
    "Pelaje": color("#e8782e"),        # naranja
    "PelajeClaro": color("#f3c899"),   # crema: hocico, pecho, punta de la cola, dentro de las orejas, cejas
    "PelajeOscuro": color("#6d3b25"),  # manos, calcetines, puntas de las orejas
    "Ojos": color("#f2d9c6"),          # blanco del ojo
    "Iris": color("#392217"),
    "Brillo": (color("#f2e6dc"), 0.35),
    "Pestanas": color("#2a1914"),      # párpado, pestañas y boca
    "Nariz": color("#653a29"),
    "Chaleco": color("#4e6159"),       # verde azulado apagado
    "Panuelo": color("#a94b3b"),
    "Cuero": color("#6b3f28"),         # cinturón, correa y bandas del tubo
    "CueroTubo": color("#7a4230"),     # tubo de mapas
    "Laton": color("#c79a52"),         # hebillas, botones, tapas del tubo, anilla
    "Piedra": color("#d8b68e"),        # plaquita testigo
    "Lapiz": color("#efaa35"),
    "Goma": color("#de8a74"),
    "Madera": color("#e9c9a0"),        # punta afilada del lápiz
    "Metal": color("#b8b2a6"),         # virola del lápiz y grafito
}

# ---------------------------------------------------------------- esqueleto (el del gato, con las medidas de Mora)

HUESOS = esqueleto_chibi(
    cadera=0.25, columna=0.31, pecho=0.40, cuello=0.50, base_cabeza=0.56, craneo=0.90,
    clavicula=(0.03, 0.495), hombro=(0.10, 0.0, 0.49), codo=(0.145, -0.005, 0.435),
    muneca=(0.18, -0.012, 0.38), fin_mano=(0.205, -0.016, 0.29),
    pierna_x=0.08, rodilla=(0.082, -0.005, 0.14), tobillo=(0.084, 0.0, 0.06),
    dedos=(0.085, -0.065, 0.022), punta=(0.085, -0.115, 0.022),
    oreja=((0.120, 0.02, 0.83), (0.145, -0.02, 1.05)),
    cola=((0.0, 0.09, 0.285), (-0.10, 0.115, 0.235), (-0.185, 0.11, 0.155), (-0.2526, 0.10, 0.035)),
)

pj = Personaje("Mora", HUESOS, MATERIALES)
FRENTE = Vector((0, 1, 0))     # proyectar desde delante: hacia +Y
DERECHA = Vector((1, 0, 0))    # u de la imagen de frente = +X (izquierda de Mora)

# ---------------------------------------------------------------- cabeza

Z0, HZ = 0.733, 0.168           # centro y media altura de la cabeza: de 0,565 a 0,901
CAB_C = Vector((0.0, 0.005, Z0))
ANILLOS = 34
# Perfil medido en la hoja: medio ancho de frente (sin picos), y fondo hacia delante y hacia atrás, por alturas.
ANCHO = [(0.565, 0.0), (0.569, 0.064), (0.577, 0.104), (0.589, 0.139), (0.605, 0.168), (0.622, 0.191), (0.64, 0.209),
         (0.66, 0.221), (0.68, 0.226), (0.70, 0.2225), (0.72, 0.216), (0.74, 0.206), (0.76, 0.195), (0.78, 0.184),
         (0.80, 0.171), (0.82, 0.155), (0.84, 0.1345), (0.86, 0.1125), (0.875, 0.0935), (0.886, 0.075), (0.895, 0.051),
         (0.899, 0.033), (0.901, 0.0)]
DELANTE_Y = [(0.565, 0.0), (0.569, 0.040), (0.577, 0.072), (0.589, 0.102), (0.605, 0.128), (0.622, 0.150), (0.64, 0.168),
             (0.66, 0.182), (0.70, 0.188), (0.74, 0.186), (0.78, 0.173), (0.82, 0.149), (0.84, 0.131), (0.86, 0.109),
             (0.875, 0.090), (0.886, 0.072), (0.895, 0.050), (0.899, 0.032), (0.901, 0.0)]
NUCA_Y = [(0.565, 0.0), (0.569, 0.045), (0.577, 0.075), (0.589, 0.100), (0.60, 0.120), (0.63, 0.146), (0.67, 0.155),
          (0.74, 0.155), (0.78, 0.148), (0.82, 0.130), (0.85, 0.108), (0.875, 0.083), (0.886, 0.068), (0.895, 0.048),
          (0.899, 0.031), (0.901, 0.0)]


def anillo_z(z):
    """La altura del anillo de vértices más cercano a z (los picos solo salen donde hay un anillo)."""
    zs = [Z0 + HZ * math.cos(math.pi * k / ANILLOS) for k in range(ANILLOS + 1)]
    return min(zs, key=lambda v: abs(v - z))


# Picos naranjas de las mejillas: (altura, azimut, cuánto sale, medio alto hacia arriba y hacia abajo, medio azimut).
PICOS = [(anillo_z(0.712), 99.0, 0.045, 0.044, 0.046, 23.0), (anillo_z(0.652), 114.0, 0.020, 0.028, 0.040, 22.0)]


HOCICO = 0.067


def cabeza_def(q, d):
    z = Z0 + HZ * d.z
    az = math.atan2(d.x, -d.y)
    rx = interpolar(ANCHO, z)
    ry = interpolar(DELANTE_Y if d.y < 0 else NUCA_Y, z)
    x, y = rx * math.sin(az), -ry * math.cos(az)
    ag = abs(math.degrees(az))
    dz = 0.0
    for zc, azc, sale, hs, hb, ha in PICOS:
        alto = max(0.0, 1.0 - abs(z - zc) / (hs if z > zc else hb)) ** (1.9 if z > zc else 1.25)
        lado = max(0.0, 1.0 - abs(ag - azc) / ha) ** 1.1
        k = sale * alto * lado
        x += k * math.sin(az)
        y += -k * math.cos(az) + 0.10 * k
    # Hocico corto y ancho, con la nariz en lo alto.
    y -= HOCICO * campana(x, 0.0, 0.080) * campana(z, 0.650, 0.050) * (1.0 if d.y < 0 else 0.0)
    return (x, y, z - Z0 + dz)


cabeza = pj.forma("Cabeza", CAB_C, (1.0, 1.0, 1.0), "Pelaje", ["Head"], seg=58, anillos=ANILLOS, deformar=cabeza_def)

# Borde del crema de frente, por |x| (bajo los ojos, sube en punta a la nariz y por fuera hasta la mejilla) y, más allá
# de la mejilla, por azimut.
BORDE_X = [(0.0, 0.6855), (0.02, 0.6830), (0.04, 0.6755), (0.06, 0.6685), (0.08, 0.6640), (0.10, 0.6625), (0.12, 0.6640),
           (0.14, 0.6690), (0.16, 0.6760), (0.18, 0.6850), (0.20, 0.6945), (0.218, 0.7030)]
BORDE_AZ = [(58.0, 0.692), (64.0, 0.700), (68.0, 0.697), (72.0, 0.684), (77.0, 0.660), (83.0, 0.630), (91.0, 0.598),
            (101.0, 0.568), (112.0, 0.550)]


def borde_crema(q):
    """Crema por debajo de esta línea: de frente, por |x| (lo que se ve en la hoja); por los lados y detrás, por azimut.
    Las dos se funden en una franja ancha para que el borde sea una curva sin quiebros."""
    az = abs(math.degrees(math.atan2(q.x, -q.y)))
    z = q.z + Z0
    k = suave(56.0, 72.0, az)
    zb = interpolar(BORDE_X, abs(q.x)) * (1 - k) + interpolar(BORDE_AZ, az) * k
    return z - zb


pj.pintar(cabeza, "PelajeClaro", borde_crema)


def en_cabeza(az, z, fuera=0.0):
    """Punto de la cabeza a ese azimut (0 delante, 90 a su izquierda) y altura, y su normal."""
    a = math.radians(az)
    p, n = pj.rayo(cabeza, Vector((0.6 * math.sin(a), -0.6 * math.cos(a), z)), (-math.sin(a), math.cos(a), 0))
    return p + n * fuera, n


# Mechones crema de las mejillas: dos hojas por lado que nacen bajo la piel de la mejilla y asoman hacia fuera y atrás
# (la punta de arriba la hace el borde pintado, bajo el pico naranja).
def mechon_pegado(nombre, s, az0, z0, az1, z1, sale, ancho_, grueso):
    """Mechón tendido sobre la cabeza: la raíz queda por debajo de la superficie y solo despega la punta (`sale` m)."""
    ts = (0.0, 0.22, 0.45, 0.68, 0.87, 1.0)
    hondo = (-1.15, -0.80, -0.38, -0.05, 0.16, 0.0)
    pts = []
    for t, h in zip(ts, hondo):
        p, n = en_cabeza(s * (az0 + (az1 - az0) * t), z0 + (z1 - z0) * t)
        pts.append(p + n * (h * grueso * 0.5 + sale * max(0.0, t - 0.35) ** 1.5 / 0.65 ** 1.5))
    n = en_cabeza(s * (az0 + az1) / 2, (z0 + z1) / 2)[1]
    rad = [(ancho_ * 0.5 * w, grueso * 0.5 * g) for w, g in zip((0.80, 0.97, 1.0, 0.80, 0.42, 0.0), (0.9, 1.0, 0.95, 0.75, 0.45, 0.0))]
    pj.tubo(nombre, pts, rad, "PelajeClaro", ["Head"], seg=8, pasos=2, ancho=(pts[-1] - pts[0]).normalized().cross(n),
            tapas=("redonda", "punta"), tapa_k=0.5)


for s in (1, -1):
    for i, dat in enumerate(((56, 0.640, 79, 0.660, 0.025, 0.062, 0.026), (68, 0.604, 93, 0.608, 0.004, 0.044, 0.020))):
        mechon_pegado(f"Mejilla{i}{'L' if s > 0 else 'R'}", s, *dat)

# ---- orejas

# Perfil medido de frente: (altura, x del centro, medio ancho, y del centro, medio grueso).
OREJA = [(0.76, 0.106, 0.098, 0.032, 0.046), (0.80, 0.1085, 0.1165, 0.024, 0.053), (0.86, 0.1145, 0.1185, 0.014, 0.056),
         (0.90, 0.1170, 0.1140, 0.007, 0.054), (0.93, 0.1215, 0.1035, 0.002, 0.050), (0.96, 0.126, 0.091, -0.004, 0.045),
         (1.0, 0.132, 0.071, -0.011, 0.037), (1.04, 0.139, 0.0445, -0.017, 0.026), (1.06, 0.1435, 0.0275, -0.020, 0.018),
         (1.072, 0.1465, 0.0155, -0.0215, 0.011), (1.0785, 0.148, 0.0, -0.022, 0.0)]
OREJA_PSI = 15.0
# Hueco crema, de frente: borde de dentro y de fuera por alturas.
HUECO_DENTRO = [(0.76, 0.075), (0.85, 0.077), (0.89, 0.082), (0.935, 0.0965), (0.976, 0.117), (1.00, 0.132), (1.022, 0.147)]
HUECO_FUERA = [(0.76, 0.160), (0.783, 0.171), (0.8275, 0.191), (0.87, 0.200), (0.917, 0.1975), (0.97, 0.182), (1.0, 0.166),
               (1.022, 0.147)]


def col_oreja(k):
    return [(f[0], f[k]) for f in OREJA]


def oreja(s):
    lado = "L" if s > 0 else "R"
    psi = math.radians(OREJA_PSI)
    ancho = Vector((math.cos(psi), s * math.sin(psi), 0))          # gira hacia fuera: el hueco mira algo al lado
    hacia = Vector((-math.sin(psi) * s, math.cos(psi), 0.0))       # hacia el hueco, desde delante
    puntos = [(s * cx, cy, z) for z, cx, _hw, cy, _t in OREJA]
    radios = [(hw * 1.03, t) for _z, _cx, hw, _cy, t in OREJA]

    def copa(t, a):
        if math.sin(a) >= 0:
            return (0.0, 0.0)
        z = 0.76 + t * 0.318
        hw, gr, cx = interpolar(col_oreja(2), z), interpolar(col_oreja(4), z), interpolar(col_oreja(1), z)
        if hw < 1e-4 or z > 1.03:
            return (0.0, 0.0)
        uo = s * math.cos(a)
        u0, u1 = (interpolar(HUECO_DENTRO, z) - cx) / hw, (interpolar(HUECO_FUERA, z) - cx) / hw
        meseta = suave(u0 - 0.16, u0 + 0.16, uo) * suave(u1 + 0.10, u1 - 0.14, uo)
        return (0.0, meseta * (-math.sin(a)) * gr * 0.42 * suave(1.03, 0.98, z))

    p = pj.tubo(f"Oreja{lado}", puntos, radios, "Pelaje", [f"Oreja.{lado}", "Head"], seg=24, pasos=2, ancho=ancho, deformar=copa)

    def de_lado(q):
        z = q.z
        cx, cy = interpolar(col_oreja(1), z), interpolar(col_oreja(3), z)
        return (q.y - cy) - (s * q.x - cx) * math.tan(psi)      # < 0: delante del plano medio de la oreja

    def dentro(q):
        z, xo = q.z, s * q.x
        return max(interpolar(HUECO_DENTRO, z) - xo, xo - interpolar(HUECO_FUERA, z), z - 1.022,
                   de_lado(q) - 0.45 * interpolar(col_oreja(4), z))

    pj.pintar(p, "PelajeClaro", dentro)

    def punta(q):
        z, xo = q.z, s * q.x
        u = (xo - interpolar(col_oreja(1), z)) / max(interpolar(col_oreja(2), z), 0.02)
        return 0.936 - 0.034 * max(-1.2, min(1.2, u)) + 0.0045 * dientes(xo + 0.6 * q.y, 46) + 0.002 * dientes(xo, 115, 0.3) - z

    pj.pintar(p, "PelajeOscuro", punta, sobre="Pelaje")

    # Mechón del oído: dos hojas crema grandes y una de relleno, del borde de dentro hacia arriba y afuera.
    nf = Vector((s * math.sin(psi), -math.cos(psi), 0.0))
    for i, (bx, bz, px, pz, anch, gr, yb, yp) in enumerate(((0.0960, 0.812, 0.1475, 0.945, 0.076, 0.044, -0.014, -0.044),
                                                            (0.1000, 0.815, 0.1760, 0.896, 0.066, 0.044, -0.018, -0.050))):
        petalo(pj, f"OrejaMechon{i}{lado}", (s * bx, yb, bz), (s * px, yp, pz), nf, anch, gr, "PelajeClaro",
               [f"Oreja.{lado}", "Head"], comba=0.10, raiz=0.85)
    return p


orejas = [oreja(1), oreja(-1)]

# ---- cara: ojos, cejas, nariz, boca (proyectados desde delante, como se ven en la hoja)

OJO_Z, OJO_X = 0.7155, 0.0945
OJO_A, OJO_B = 0.0495, 0.048        # media abertura del ojo: ancho y alto
INCLINA = 8.0                       # grados: lo alto del ojo cae hacia fuera


def girar(pts, grados):
    c, sn = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    return [(u * c - v * sn, u * sn + v * c) for u, v in pts]


def ovalo(ax, ay, n=32):
    return [(ax * math.cos(2 * math.pi * k / n), ay * math.sin(2 * math.pi * k / n)) for k in range(n)]


def recortar(pts, centro, k=0.975):
    """Mete en la abertura del ojo (elipse OJO_A × OJO_B, sin inclinar) un contorno dado alrededor de `centro`."""
    out = []
    for u, v in pts:
        uu, vv = u + centro[0], v + centro[1]
        r = math.hypot(uu / (OJO_A * k), vv / (OJO_B * k))
        if r > 1.0:
            uu, vv = uu / r, vv / r
        out.append((uu, vv))
    return out


# Ribete del ojo: grueso por ángulo, medido desde el lado de fuera (0° fuera, 90° arriba, 180° la nariz).
RIBETE = [(-34.0, 0.0), (-16.0, 0.0045), (0.0, 0.0076), (41.0, 0.0148), (75.0, 0.0165), (92.0, 0.0148), (110.0, 0.0105),
          (130.0, 0.0058), (156.0, 0.0030), (190.0, 0.0022), (204.0, 0.0)]

for s in (1, -1):
    lado = "L" if s > 0 else "R"
    inc = -s * INCLINA
    o = Vector((s * OJO_X, 0.0, OJO_Z))
    pj.calco(f"Ojo{lado}", cabeza, girar(ovalo(OJO_A, OJO_B), inc), "Ojos", ["Head"], o, separacion=0.0015,
             escalas=(1.0, 0.72, 0.4, 0.14))
    # Iris alto y estrecho, pegado al lado de la nariz: el blanco queda como una media luna por fuera.
    ic = (-s * 0.0205, -0.0015)
    iris = recortar(ovalo(0.0290, 0.0430), ic, 0.985)
    pj.calco(f"Iris{lado}", cabeza, girar(iris, inc), "Iris", ["Head"], o, separacion=0.0028, escalas=(1.0, 0.6, 0.2))
    # Brillo arriba a la izquierda de la imagen en los dos ojos (la luz no se refleja).
    bc = girar([(ic[0] - 0.0105, ic[1] + 0.0265)], inc)[0]
    pj.calco(f"Brillo{lado}", cabeza, ovalo(0.0080, 0.0091, 14), "Brillo", ["Head"], o + Vector((bc[0], 0, bc[1])),
             separacion=0.0038, escalas=(1.0, 0.4))
    # Ribete: por fuera y por arriba, grueso; acaba en punta junto a la nariz.
    lin, anch = [], []
    for k in range(31):
        ang = -34.0 + 238.0 * k / 30
        w = interpolar(RIBETE, ang)
        a = math.radians(ang)
        ux, vy = math.cos(a) * OJO_A, math.sin(a) * OJO_B
        nx, ny = math.cos(a) / OJO_A, math.sin(a) / OJO_B
        nn = math.hypot(nx, ny)
        lin.append((s * (ux + nx / nn * (w / 2 - 0.0014)), vy + ny / nn * (w / 2 - 0.0014)))
        anch.append(w + 0.0028 * suave(-34, -10, ang) * suave(204, 170, ang))
    pj.trazo(f"Parpado{lado}", cabeza, girar(lin, inc), anch, "Pestanas", ["Head"], o, separacion=0.0044, pasos=1, relieve=0.0015)
    # Una sola pestaña, arriba y fuera, en forma de cuerno que se curva hacia arriba.
    pj.trazo(f"Pestana{lado}", cabeza, [(s * 0.046, 0.0235), (s * 0.0555, 0.0295), (s * 0.0645, 0.0355), (s * 0.0705, 0.0425),
                                        (s * 0.0742, 0.0520)], [0.024, 0.021, 0.0140, 0.0075, 0.0], "Pestanas", ["Head"], o,
             separacion=0.0045)
    # Ceja: media luna crema; la punta de dentro, algo más baja.
    ceja = [(0.0350, -0.006), (0.0325, 0.0005), (0.028, 0.008), (0.018, 0.0155), (0.004, 0.0195), (-0.010, 0.0170),
            (-0.022, 0.0085), (-0.031, -0.005), (-0.0335, -0.013), (-0.030, -0.0178), (-0.020, -0.0125), (-0.008, -0.0085),
            (0.008, -0.0075), (0.022, -0.0085), (0.0305, -0.0108)]
    pj.calco(f"Ceja{lado}", cabeza, [(s * u * 1.04, v * 1.06) for u, v in ceja], "PelajeClaro", ["Head"], Vector((s * 0.0802, 0.0, 0.816)),
             separacion=0.0022, escalas=(1.0, 0.6, 0.25))

# Nariz: triángulo redondeado en lo alto del hocico.
p_nariz, n_nariz = pj.en_superficie(cabeza, Vector((0, 0, 0.667)), DERECHA, FRENTE)


def nariz_def(q, d):
    x, y, z = q
    x *= 1.0 + (0.62 * d.z if d.z < 0 else 0.10 * d.z)
    if d.z > 0:
        z *= 0.86
    return (x, y, z)


pj.forma("Nariz", p_nariz + Vector((0, -0.004, 0.001)), (0.0238, 0.0185, 0.0172), "Nariz", ["Head"], seg=18, anillos=12,
         deformar=nariz_def)
# Boca: sonrisa en U ancha bajo la nariz, con las puntas hacia arriba.
pj.trazo("Boca", cabeza, [(-0.038, 0.0172), (-0.0335, 0.0105), (-0.0245, 0.0040), (-0.0125, 0.0008), (0.0, 0.0), (0.0125, 0.0008),
                          (0.0245, 0.0040), (0.0335, 0.0105), (0.038, 0.0172)],
         [0.0020, 0.0030, 0.0037, 0.0041, 0.0042, 0.0041, 0.0037, 0.0030, 0.0020], "Nariz", ["Head"], Vector((0, 0, 0.624)),
         separacion=0.0020)

# ---------------------------------------------------------------- cuerpo

TORSO = [
    (0.19, 0.0, 0.005, 0.06, 0.05),
    (0.215, 0.0, 0.005, 0.12, 0.092),
    (0.255, 0.0, 0.0, 0.135, 0.104),
    (0.30, 0.0, -0.003, 0.132, 0.105),
    (0.36, 0.0, -0.004, 0.122, 0.100),
    (0.42, 0.0, -0.002, 0.110, 0.094),
    (0.47, 0.0, 0.002, 0.092, 0.084),
    (0.505, 0.0, 0.005, 0.076, 0.072),
    (0.54, 0.0, 0.005, 0.058, 0.056),
    (0.59, 0.0, 0.005, 0.048, 0.046),
]


def torso_forma(th, z):
    barriga = 0.05 * campana(th, 0, 50) * campana(z, 0.33, 0.08)
    espalda = -0.05 * suave(120, 180, abs(((th + 180) % 360) - 180))
    return 1.0 + barriga + espalda


torso = pj.loft("Torso", TORSO, "Pelaje", ["Hips", "Spine", "Spine1", "Neck"], seg=20, pasos=1, forma=torso_forma)
# Pecho y cuello crema; abajo acaba justo encima del cinturón, con un pequeño pico de pelo en el centro.
pj.pintar(torso, "PelajeClaro", lambda q: max(abs(math.degrees(math.atan2(q.x, -q.y))) - 46,
                                              0.326 + 0.013 * campana(q.x - 0.008, 0.0, 0.011) - q.z))

for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    # Pierna: muslo gordo y redondo (más fondo que ancho) que se recoge en la espinilla; calcetín oscuro.
    pierna = pj.tubo(f"Pierna{lado}", [(s * 0.066, 0.0, 0.285), (s * 0.0745, -0.002, 0.225), (s * 0.0755, -0.004, 0.18),
                                       (s * 0.0752, -0.003, 0.135), (s * 0.0780, -0.001, 0.09), (s * 0.0800, 0.0, 0.045)],
                     [(0.066, 0.080), (0.0785, 0.094), (0.0745, 0.084), (0.0632, 0.066), (0.0560, 0.0590), (0.0535, 0.0570)],
                     "Pelaje", [f"{lado}UpLeg", f"{lado}Leg", "Hips"], seg=16, pasos=2, ancho=(1, 0, 0), tapas=("redonda", "plana"))
    pj.pintar(pierna, "PelajeOscuro",
              lambda q, s=s: q.z - (0.150 - 0.28 * (0.076 - s * q.x) * (1 if s * q.x < 0.076 else 0.25))
              - 0.0028 * dientes(math.atan2(q.y, q.x - s * 0.075) / 6.283, 26)
              - 0.0014 * dientes(math.atan2(q.y, q.x - s * 0.075) / 6.283, 61, 0.4))

    # Pie con tres dedos, girado 12° hacia fuera.
    pie_con_dedos(pj, f"Pie{lado}", (s * 0.091, -0.020, 0.030), (0.0650, 0.095, 0.060, 0.058), "PelajeOscuro",
                  [f"{lado}Foot", f"{lado}ToeBase"], fuera=(s, 0, 0), giro=12.0)

    # Brazo: del hombro a la muñeca, cae en diagonal; oscuro desde media altura del antebrazo.
    brazo = pj.tubo(f"Brazo{lado}", [(s * 0.052, 0.0, 0.480), (s * 0.090, 0.0, 0.468), (s * 0.130, -0.004, 0.437),
                                     (s * 0.162, -0.009, 0.401), (s * 0.189, -0.014, 0.362)],
                    [0.036, 0.0425, 0.0425, 0.0405, 0.0375], "Pelaje", [f"{lado}Shoulder", f"{lado}Arm", f"{lado}ForeArm"],
                    seg=16, pasos=2)
    pj.pintar(brazo, "PelajeOscuro",
              lambda q, s=s: (q.z - 0.381) * 0.862 - (s * q.x - 0.183) * 0.507
              + 0.0026 * dientes(math.atan2(q.y, s * q.x - 0.18) / 6.283, 22))
    mano_con_dedos(pj, f"Mano{lado}", (s * 0.194, -0.014, 0.386), (s * 0.221, -0.020, 0.290), (s * 0.90, -0.42, 0.0),
                   (-s * 0.42, -0.90, 0.0), "PelajeOscuro", f"{lado}Hand", f"{lado}ForeArm")

# Cola: gran lágrima que sale hacia la derecha de Mora, junto a la pierna, con la mitad del extremo crema en zigzag.
COLA = [(0.0, 0.065, 0.300), (-0.045, 0.105, 0.280), (-0.108, 0.118, 0.228), (-0.172, 0.112, 0.167), (-0.2205, 0.106, 0.103),
        (-0.2430, 0.102, 0.060), (-0.2526, 0.100, 0.032)]
cola = pj.tubo("Cola", COLA, [0.034, 0.064, 0.102, 0.121, 0.099, 0.058, 0.0], "Pelaje", ["Tail1", "Tail2", "Tail3"],
               seg=22, pasos=3, ancho=(0, 1, 0))
pj.apoyar(cola, 0.004)


def punta_cola(q):
    """Crema más allá de un plano cruzado a la cola, con el borde en zigzag: once dientes, cada uno con su vértice (la
    malla tiene 22 lados), así las puntas salen afiladas."""
    P = cola.curva
    i = min(range(len(P)), key=lambda k: (P[k] - q).length_squared)
    t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
    ex = Vector((0, 1, 0)) - t * t.y
    ex.normalize()
    ey = t.cross(ex)
    ang = math.atan2((q - P[i]).dot(ey), (q - P[i]).dot(ex)) / 6.2832
    d = (q.x + 0.19) * -0.78 + (q.z - 0.165) * -0.625
    return 0.010 + 0.0185 * dientes(ang, 11) + 0.004 * math.sin(ang * 6.2832 * 3) - d


pj.pintar(cola, "PelajeClaro", punta_cola)

# ---------------------------------------------------------------- ropa

CHALECO = [
    (0.258, 0.0, -0.002, 0.164, 0.130),
    (0.30, 0.0, -0.004, 0.157, 0.129),
    (0.36, 0.0, -0.005, 0.143, 0.121),
    (0.42, 0.0, -0.003, 0.124, 0.112),
    (0.465, 0.0, 0.0, 0.110, 0.103),
    (0.50, 0.0, 0.004, 0.105, 0.093),
    (0.528, 0.0, 0.005, 0.096, 0.079),
    (0.546, 0.0, 0.006, 0.074, 0.066),
]
ABERTURA = [(0.258, 26.0), (0.31, 18.5), (0.40, 17.0), (0.46, 20.0), (0.53, 34.0), (0.548, 48.0)]


def abertura(z):
    for (z0, a0), (z1, a1) in zip(ABERTURA, ABERTURA[1:]):
        if z <= z1:
            t = max(0.0, min(1.0, (z - z0) / (z1 - z0)))
            return a0 + (a1 - a0) * t
    return ABERTURA[-1][1]


chaleco = pj.loft("Chaleco", CHALECO, "Chaleco", ["Hips", "Spine", "Spine1"], seg=30, pasos=2,
                  arco=lambda z: (abertura(z), 360.0 - abertura(z)))
# El bajo no es recto: pico bajo junto a la abertura y más alto a los lados y detrás.
for v in chaleco.verts:
    t = max(0.0, 1.0 - (v.co.z - 0.258) / 0.17)
    if t > 0:
        az = abs(math.degrees(math.atan2(v.co.x, -v.co.y)))
        v.co.z += t * t * (-0.013 + 0.034 * suave(24, 78, az) - 0.006 * suave(110, 180, az))


def engrosar_vivo(parte, grueso):
    """Engrosa una lámina y deja los cantos vivos (caras planas), como tela gruesa cortada."""
    fijas = set(parte.verts)
    pj.engrosar(parte, grueso)
    for f in parte.caras():
        n = sum(1 for v in f.verts if v in fijas)
        if 0 < n < len(f.verts):
            f.smooth = False
    return parte


engrosar_vivo(chaleco, 0.008)

# Ribete de la sisa: cordón alrededor del brazo, en el hombro.
for s in (1, -1):
    lado = "L" if s > 0 else "R"
    pts = []
    for k in range(16):
        a = 2 * math.pi * k / 16
        pts.append((s * (0.098 - 0.010 * math.cos(a)), 0.0 + 0.0535 * math.sin(a), 0.472 + 0.053 * math.cos(a)))
    pj.tubo(f"Sisa{lado}", pts, [0.0085] * 16, "Chaleco", ["Spine1", "Spine"], seg=6, pasos=1, cerrado=True)

# Cuello y solapas: placas planas sobre el chaleco; la solapa, en pico hacia fuera, queda bajo el cuello.
for s in (1, -1):
    lado = "L" if s > 0 else "R"
    for nombre, pts, gr, sep in (
            ("Cuello", [(0.034, 0.503), (0.0465, 0.4935), (0.077, 0.4975), (0.083, 0.513), (0.081, 0.537), (0.046, 0.537)], 0.010, 0.006),
            ("Solapa", [(0.028, 0.499), (0.051, 0.4945), (0.0665, 0.480), (0.037, 0.450), (0.029, 0.450)], 0.008, 0.004)):
        cu, cv = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        p0, n0 = pj.rayo(chaleco, Vector((s * cu, -0.5, cv)), FRENTE)
        eu = Vector((1, 0, 0)) - n0 * n0.x
        eu.normalize()
        ev = eu.cross(n0) * -1.0
        if ev.z < 0:
            ev = -ev
        kx, kz = 1.0 / max(eu.x, 0.4), 1.0 / max(ev.z, 0.4)
        pj.prisma(f"{nombre}{lado}", p0 + n0 * sep, [(s * (u - cu) * kx, (v - cv) * kz) for u, v in pts], gr, "Chaleco", ["Spine1"],
                  eje_u=eu, eje_v=ev, chaflan=0.0022)


def rect(w, h, r=0.008, n=4):
    pts = []
    for (qx, qy, a0) in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180),
                         (w / 2 - r, -h / 2 + r, 270)):
        for k in range(n):
            a = math.radians(a0 + 90 * k / (n - 1))
            pts.append((qx + r * math.cos(a), qy + r * math.sin(a)))
    return pts


# Bolsillos con tapa grande y botón de latón.
for s in (1, -1):
    lado = "L" if s > 0 else "R"
    cx, cz = s * 0.101, 0.312
    bol = pj.calco(f"Bolsillo{lado}", chaleco, rect(0.074, 0.066, 0.012), "Chaleco", ["Hips", "Spine"],
                   Vector((cx, 0, cz)), separacion=0.002, escalas=(1.0, 0.5))
    engrosar_vivo(bol, 0.004)
    tapa_pts = [(0.040, 0.026), (-0.034, 0.027), (-0.040, -0.014), (-0.032, -0.0225), (0.0, -0.026), (0.034, -0.0225), (0.043, -0.014)]
    tapa = pj.calco(f"TapaBolsillo{lado}", chaleco, [(s * u, v) for u, v in tapa_pts], "Chaleco", ["Hips", "Spine"],
                    Vector((cx, 0, cz + 0.036)), separacion=0.0105, escalas=(1.0, 0.5))
    engrosar_vivo(tapa, 0.008)
    pb, nb = pj.rayo(chaleco, Vector((cx + s * 0.003, -0.5, cz + 0.032)), FRENTE)
    pj.forma(f"Boton{lado}", pb + nb * 0.0135, (0.0118, 0.0118, 0.006), "Laton", ["Spine"], seg=12, anillos=8,
             giro=nb.to_track_quat("Z", "Y").to_matrix().to_4x4())

# Trabilla de la espalda: banda sobre el chaleco, de costado a costado.
tr_p, tr_n = [], []
for th in (98, 118, 140, 160, 180, 200, 220, 242, 262):
    a = math.radians(th)
    p, n = pj.rayo(chaleco, Vector((0.5 * math.sin(a), -0.5 * math.cos(a), 0.353)), (-math.sin(a), math.cos(a), 0))
    tr_p.append(p + n * (0.004 if 110 < th < 250 else 0.007))
    tr_n.append(Vector((n.x, n.y, 0)))
pj.cinta("Trabilla", tr_p, tr_n, 0.043, 0.010, "Chaleco", ["Spine", "Hips"], pasos=3)

# Cinturón con hebilla (asoma en la abertura del chaleco) y plaquita de piedra colgada a la izquierda.
cint = []
for k in range(20):
    a = 2 * math.pi * k / 20
    cint.append((0.140 * math.sin(a), -0.004 - 0.120 * math.cos(a), 0.308 - 0.004 * math.cos(a)))
pj.cinta("Cinturon", cint, lambda p: Vector((p.x, p.y + 0.004, 0)), 0.050, 0.009, "Cuero", ["Hips", "Spine"], cerrada=True,
         pasos=2)


def marco_hebilla(nombre, c, eu, ev, w, h, r, huesos):
    """Hebilla cuadrada de alambre grueso, de lados rectos y esquinas matadas."""
    pts = []
    k = 0.07
    for su, sv in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        ini, fin = ((1 - 2 * k, 1), (1, 1 - 2 * k)) if su * sv < 0 else ((1, 1 - 2 * k), (1 - 2 * k, 1))
        for a, b in (ini, fin):
            pts.append(Vector(c) + Vector(eu) * (su * w / 2 * a) + Vector(ev) * (sv * h / 2 * b))
    pj.tubo(nombre, pts, [r] * len(pts), "Laton", huesos, seg=8, pasos=1, cerrado=True)


marco_hebilla("Hebilla", (0.008, -0.1335, 0.306), (1, 0, 0), (0, 0, 1), 0.056, 0.049, 0.0052, ["Hips"])
anilla_c = Vector((0.078, -0.1395, 0.284))
pj.tubo("Anilla", [(anilla_c.x + 0.0125 * math.cos(a), anilla_c.y - 0.002 * math.sin(a), anilla_c.z + 0.0215 * math.sin(a))
                   for a in [2 * math.pi * k / 10 for k in range(10)]], [0.0046] * 10, "Laton", ["Hips"], seg=6, pasos=2,
        cerrado=True)
pj.forma("Remache", (0.078, -0.132, 0.307), (0.0115, 0.008, 0.0115), "Laton", ["Hips"], seg=12, anillos=8)
PLACA = [(-0.019, 0.038), (0.017, 0.040), (0.031, 0.018), (0.032, -0.018), (0.015, -0.040), (-0.018, -0.039), (-0.032, -0.016),
         (-0.031, 0.020)]
pj.prisma("Placa", anilla_c + Vector((0.0, 0.003, -0.046)), PLACA, 0.015, "Piedra", ["Hips"], eje_u=(1, 0, 0), eje_v=(0, 0, 1),
          chaflan=0.005)

# Pañuelo: rollo grueso al cuello, que baja en dos cabos hasta el nudo, y dos picos anchos como hojas.
cuello = []
for k in range(18):
    a = 2 * math.pi * k / 18
    fr = max(0.0, math.cos(a))
    cuello.append((0.074 * math.sin(a), 0.006 - 0.076 * math.cos(a), 0.552 - 0.032 * fr ** 2))
pj.tubo("Panuelo", cuello, [(0.0205 - 0.006 * max(0.0, math.cos(2 * math.pi * k / 18)), 0.0285 - 0.012 * max(0.0, math.cos(2 * math.pi * k / 18)))
                            for k in range(18)], "Panuelo", ["Neck", "Spine1"], seg=10, pasos=1, cerrado=True, ancho=None)
nudo = Vector((0.011, -0.100, 0.509))
pj.forma("NudoPanuelo", nudo, (0.0215, 0.0185, 0.0235), "Panuelo", ["Spine1"], seg=16, anillos=10)
for nombre, base_, punta_, anch in (("CaboPanueloL", (0.083, -0.034, 0.560), (0.017, -0.100, 0.513), 0.042),
                                    ("CaboPanueloR", (-0.081, -0.034, 0.562), (0.005, -0.100, 0.513), 0.044)):
    petalo(pj, nombre, base_, punta_, (0.45 if nombre.endswith("L") else -0.45, -1, 0.35), anch, 0.030, "Panuelo", ["Spine1", "Neck"],
           comba=0.07, raiz=0.95)
for nombre, base_, punta_, anch in (("PicoPanueloL", (0.019, -0.106, 0.505), (0.074, -0.128, 0.446), 0.054),
                                    ("PicoPanueloR", (0.003, -0.106, 0.505), (-0.032, -0.132, 0.440), 0.052)):
    petalo(pj, nombre, base_, punta_, (0, -1, 0.25), anch, 0.020, "Panuelo", ["Spine1"], comba=0.10, raiz=0.40)

# Las habitantes de la estación comparten el rig, antes de añadir el equipo de cartografía.
# Exportar con -- <blend obviado> <fbx de salida> <vistas obviadas> eira|junco.
if QUE in ("eira", "junco"):
    if QUE == "eira":
        mano = [parte for parte in pj.partes if parte.nombre in ("ManoRight", "ManoRightPulgar")]
        arco = []
        radios = []
        for i in range(13):
            a = math.radians(200 + 155 * i / 12)
            x = -.204 + .017 * math.cos(a)
            z = .326 + .014 * math.sin(a)
            punto, normal = pj.rayo(mano, (x, -.22, z), (0, 1, 0))
            if punto is None:
                raise ValueError("La cicatriz debe apoyarse bajo el pulgar derecho")
            arco.append(punto + normal * .0012)
            radios.append(.0012 + .0024 * math.sin(math.pi * i / 12))
        pj.tubo("CicatrizMediaLuna", arco, radios, "PelajeClaro", ["RightHand"], seg=8, pasos=1)
    rig, malla = pj.construir()
    exportar_fbx(rig, malla, FBX, animaciones=False)
    raise SystemExit(0)

# ---------------------------------------------------------------- tubo de mapas y correa

TUBO_A = Vector((-0.142, 0.152, 0.543))   # arriba, tras el hombro derecho
TUBO_B = Vector((0.130, 0.172, 0.322))    # abajo, tras la cadera izquierda
eje_t = (TUBO_B - TUBO_A).normalized()
RT = 0.0405


def en_tubo(t):
    return TUBO_A + (TUBO_B - TUBO_A) * t


pj.tubo("Tubo", [en_tubo(0.02), en_tubo(0.98)], [RT, RT], "CueroTubo", ["Spine"], seg=18, pasos=1, tapas=("plana", "plana"))
for i, (t0, t1) in enumerate(((0.0, 0.10), (0.90, 1.0))):
    pj.tubo(f"TapaTubo{i}", [en_tubo(t0), en_tubo(t1)], [RT + 0.0055] * 2, "Laton", ["Spine"], seg=18, pasos=1,
            tapas=("plana", "plana"))
    # Fondo de cuero dentro del aro de latón.
    fin_t = 0.0 if i == 0 else 1.0
    pj.forma(f"FondoTubo{i}", en_tubo(fin_t), (RT - 0.003, RT - 0.003, 0.004), "CueroTubo", ["Spine"], seg=14, anillos=4,
             giro=eje_t.to_track_quat("Z", "Y").to_matrix().to_4x4())
for i, t in enumerate((0.15, 0.50, 0.85)):
    mg = 0.028 if i != 1 else 0.058
    pj.tubo(f"BandaTubo{i}", [en_tubo(t - mg), en_tubo(t + mg)], [RT + (0.0028 if i != 1 else 0.0036)] * 2, "Cuero" if i == 1 else "CueroTubo", ["Spine"],
            seg=18, pasos=1, tapas=("plana", "plana"))
# Hebilla en la banda del medio, por fuera.
fuera_t = Vector((0, 1, 0)) - eje_t * eje_t.y
fuera_t.normalize()
lado_t = eje_t.cross(fuera_t)
marco_hebilla("HebillaTubo", en_tubo(0.50) + fuera_t * (RT + 0.006), lado_t, eje_t, 0.046, 0.050, 0.0048, ["Spine"])

# Correa: del extremo de abajo del tubo, por la espalda al hombro izquierdo, cruza el pecho hasta debajo del brazo
# derecho y vuelve por el costado al extremo de arriba.
cuerpo = [torso, chaleco]
CORREA = [  # (ángulo θ, z, cuánto flota) sobre el chaleco: del hombro izquierdo, bajo el pañuelo, al costado derecho
    (52, 0.535, -0.004), (40, 0.515, 0.004), (26, 0.487, 0.0065), (10, 0.459, 0.007), (-12, 0.432, 0.0065), (-40, 0.404, 0.006),
    (-70, 0.389, 0.006), (-94, 0.385, 0.004), (-112, 0.386, -0.010),
]
pts_c, nrm_c = [], []
for th, z, flota in CORREA:
    a = math.radians(th)
    p, n = pj.rayo(cuerpo, Vector((0.5 * math.sin(a), -0.5 * math.cos(a), z)), (-math.sin(a), math.cos(a), 0))
    pts_c.append(p + n * flota)
    nrm_c.append(n)
correa = pj.cinta("Correa", pts_c, nrm_c, 0.036, 0.008, "Cuero", ["Spine1", "Spine"], pasos=4)
# Hebilla de la correa en el pecho (a la derecha de Mora).
i_c = min(range(len(correa.curva)), key=lambda k: (correa.curva[k] - Vector((-0.0557, -0.11, 0.4175))).length)
tg = (correa.curva[i_c + 1] - correa.curva[i_c - 1]).normalized()
a_c = math.atan2(correa.curva[i_c].x, -correa.curva[i_c].y)
nc = pj.rayo(correa, Vector((0.5 * math.sin(a_c), -0.5 * math.cos(a_c), correa.curva[i_c].z)), (-math.sin(a_c), math.cos(a_c), 0))[1]
marco_hebilla("HebillaCorrea", correa.curva[i_c] + nc * 0.0085, tg, tg.cross(nc).normalized(), 0.050, 0.052, 0.0052, ["Spine1"])

# ---------------------------------------------------------------- lápiz tras la oreja izquierda

# Sale de entre la cabeza y la oreja y asoma por delante de ella, con la goma hacia arriba y afuera.
L1 = Vector((0.2235, -0.020, 0.905))                   # goma
L0 = Vector((0.1300, -0.030, 0.791))                   # punta, dentro de la cabeza
RL = 0.0172


def en_lapiz(t):
    return L0 + (L1 - L0) * t


pj.tubo("Lapiz", [en_lapiz(0.20), en_lapiz(0.80)], [RL, RL], "Lapiz", ["Head"], seg=6, pasos=1, tapas=("plana", "plana"))
pj.tubo("LapizVirola", [en_lapiz(0.79), en_lapiz(0.885)], [RL + 0.0010] * 2, "Metal", ["Head"], seg=12, pasos=1,
        tapas=("plana", "plana"))
pj.tubo("LapizGoma", [en_lapiz(0.88), en_lapiz(0.97)], [RL - 0.0002, RL - 0.0008], "Goma", ["Head"], seg=12, pasos=1,
        tapas=("plana", "redonda"))
pj.tubo("LapizPunta", [en_lapiz(0.205), en_lapiz(0.05)], [RL, 0.0045], "Madera", ["Head"], seg=6, pasos=1,
        tapas=("plana", "plana"))
pj.tubo("LapizMina", [en_lapiz(0.055), en_lapiz(0.0)], [0.0046, 0.0], "Metal", ["Head"], seg=6, pasos=1, tapas=("plana", "punta"))

# ---------------------------------------------------------------- montaje y animaciones

rig, malla = pj.construir()

# Clips (formato del gato: 30 fps, ciclos que cierran en su primera pose). Mora es diestra: habla y señala con
# la derecha; la cola grande se mece más que la del gato.
CLIPS = {
    "Reposo": clip_reposo(rig, largo=60, respiro=3.0, cola=9.0, oreja=-20.0),
    "Hablar": clip_hablar(rig, largo=48, lado="Right"),
    "Senalar": clip_senalar(rig, largo=40, lado="Right", alto=64.0, delante=22.0),
    "Caminar": clip_caminar(rig, largo=16, muslo=26.0, brazo=24.0, rebote=0.02, cola=12.0),
}
reposo_rig(rig)

# ---------------------------------------------------------------- guardar, exportar y vistas

# Encuadre de la hoja mora-v1.png: 673 px/m (0,90 m del cráneo al suelo = 606 px), suelo en la fila 887 y el eje
# de Mora en las columnas 229 (frente), 607 (tres cuartos) y 955 (espalda): las que mejor encajan la silueta entera
# (en la hoja la cabeza queda unos 10 px más a la izquierda que los pies).
HOJA = {"alto": 1024, "ancho": 1180, "px_por_m": 606 / 0.90, "suelo": 887,
        "centros": {"frente": 229, "tresc": 607, "espalda": 955}, "giros": {"tresc": -36.0}}

# El .blend se guarda con el estudio (cámara de tres cuartos y luces, en su colección): F12 la renderiza.
# Luz más baja que la de fábrica: así el naranja iluminado sale como en la hoja y no quemado.
estudio = Estudio(luz=LUZ)
bpy.data.worlds["Estudio"].node_tree.nodes["Background"].inputs["Strength"].default_value = AMBIENTE
ev = bpy.context.scene.eevee            # sombra de contacto (surcos, pliegues), como en la pintura
ev.use_raytracing = True
ev.use_fast_gi = True
ev.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
ev.fast_gi_distance = 0.12
frente_luz = bpy.data.objects.new("Frente", bpy.data.lights.new("Frente", "SUN"))   # relleno bajo y de frente
frente_luz.data.energy = 0.30
frente_luz.data.angle = math.radians(40)
frente_luz.rotation_euler = (math.radians(112), 0.0, math.radians(-10))
estudio.coleccion.objects.link(frente_luz)
for m in malla.data.materials:          # fieltro: sin brillo
    m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.08
estudio.vista("//mora_tresc.png", 512, 1024, HOJA["px_por_m"], suelo_px=HOJA["suelo"], giro=-36.0, renderizar=False)
os.makedirs(os.path.dirname(os.path.abspath(BLEND)), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND))
exportar_fbx(rig, malla, os.path.abspath(FBX), animaciones=True)


def cola_atras():
    """La cola como cuelga en la vista de espaldas de la hoja: centrada detrás (en frente y tres cuartos sale a un lado)."""
    reposo_rig(rig)
    for hueso, giros in {"Tail1": {"Z": -84.0, "X": -8.0}}.items():
        b = rig.pose.bones[hueso]
        b.rotation_quaternion = base._giro_local(b, giros)
    bpy.context.view_layer.update()


if QUE in ("todo", "hoja"):
    vistas = vistas_de_hoja(estudio, VISTAS, "mora", HOJA, elevacion=0.0)
    finas = vistas_detalle(estudio, tempfile.mkdtemp(prefix="mora_"), "mora", HOJA, escala=2, elevacion=0.0)
    cola_atras()
    estudio.vista(vistas["espalda"], 512, HOJA["alto"], HOJA["px_por_m"], suelo_px=HOJA["suelo"], giro=180.0, elevacion=0.0)
    estudio.vista(finas["espalda"], 1024, 2 * HOJA["alto"], 2 * HOJA["px_por_m"], suelo_px=2 * HOJA["suelo"], giro=180.0, elevacion=0.0)
    reposo_rig(rig)
    montar_comparacion(HOJA_PNG, vistas, HOJA, os.path.join(VISTAS, "cmp_Mora.jpg"),
                       superpuesta=os.path.join(VISTAS, "cmp_Mora_contorno.jpg"),
                       recortes={"cara": (60, 150, 360, 360, os.path.join(VISTAS, "cmp_Mora_cara.jpg"), 2),
                                 "cara_tresc": (420, 150, 360, 360, os.path.join(VISTAS, "cmp_Mora_cara_tresc.jpg"), 2)})
    panel_detalles(HOJA_PNG, finas, HOJA, DETALLES, os.path.join(VISTAS, "cmp_Mora_detalles.jpg"), escala=2, columnas=FILAS_DETALLES,
                   carpeta_pares=os.environ.get("MORA_PARES"))
    shutil.rmtree(os.path.dirname(finas["frente"]), ignore_errors=True)

if QUE == "todo":
    # Poses de los cuatro clips (en orden: reposo f30, hablar f8 y f24, señalar f12 y f28, caminar f0, f4, f8).
    hoja_de_poses(estudio, rig, [(CLIPS["Reposo"], 30), (CLIPS["Hablar"], 8), (CLIPS["Hablar"], 24), (CLIPS["Senalar"], 12),
                                 (CLIPS["Senalar"], 28), (CLIPS["Caminar"], 0), (CLIPS["Caminar"], 4), (CLIPS["Caminar"], 8)],
                  os.path.join(VISTAS, "poses_mora.jpg"), columnas=4)
    # Pesos al límite: brazos arriba, pierna adelante, cabeza girada, cola a un lado.
    extremo = accion(rig, "_Extremo", 1, {0: {"LeftArm": {"Y": -95}, "RightArm": {"X": -80}, "RightForeArm": {"X": -70},
                                              "LeftUpLeg": {"X": -60}, "LeftLeg": {"X": 70}, "Head": {"Z": 30, "X": 10},
                                              "Spine": {"X": 15, "Z": -10}, "Tail1": {"Z": 35}, "Tail2": {"X": 25},
                                              "Oreja.L": {"X": -30}, "Oreja.R": {"Y": -25}}}, False)
    hoja_de_poses(estudio, rig, [(extremo, 0, 0.0), (extremo, 0, -90.0), (extremo, 0, 160.0)], os.path.join(VISTAS, "pesos_extremos.jpg"))
    bpy.data.actions.remove(extremo)

    # El gato del juego, desde una copia de su .blend: a escala junto a Mora y su clip «Caminar» puesto en Mora.
    gato, gato_malla, gato_clips = cargar_gato(GATO_BLEND, acciones=True)
    vista_con_gato(estudio, rig, gato, os.path.join(VISTAS, "mora_y_gato.jpg"))
    gato.hide_render = gato_malla.hide_render = True
    hoja_de_poses(estudio, rig, [(gato_clips["Caminar"], 0), (gato_clips["Caminar"], 3), (gato_clips["Caminar"], 6),
                                 (gato_clips["Reposo"], 30), (gato_clips["Usar"], 8), (gato_clips["Ataque"], 4),
                                 (gato_clips["Resonar"], 8), (gato_clips["Empujar"], 0)],
                  os.path.join(VISTAS, "prueba_clips_gato.jpg"), columnas=4)

comprobar_fbx(os.path.abspath(FBX))
