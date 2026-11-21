"""Mora, la cartógrafa (El bosque de los olvidados, H8): zorra joven adulta de 0,90 m, chibi.

Hoja de concepto aprobada: Art/Personajes/conceptos/mora-v1.png. Base común: Art/scripts/personaje_base.py
(receta en Art/Personajes/LEEME.md).

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_mora.py -- \
        Art/Personajes/mora/mora_v1.blend Art/Personajes/fbx/Mora.fbx Art/Personajes/mora/vistas [todo|hoja|nada]

`hoja` saca solo las vistas y comparaciones con la hoja; `todo` añade las poses, la prueba con un clip del gato
y Mora junto al gato; `nada`, solo .blend y FBX.

Medidas tomadas de la hoja (vista de frente: cráneo en la fila 281, suelo en la 887 → 673 px/m con 0,90 m
hasta lo alto del cráneo, como el gato, cuyas orejas también sobresalen de sus 0,85 m):
- cabeza de 0,58 a 0,90 m, 0,43 m de ancho; picos de las mejillas a 0,70 m, ±0,25 m;
- orejas enormes: punta a 1,07 m y x ±0,16; la base va de lo alto del cráneo (x ±0,03) a detrás de la
  mejilla (x ±0,25, z 0,78);
- ojos a 0,72 m y ±0,097 m, de 0,10 × 0,11 m; cejas a 0,82 m; nariz a 0,67 m; boca a 0,63 m;
- pañuelo a 0,51–0,58 m; chaleco de 0,26 a 0,53 m; cinturón a 0,29–0,33 m; manos a 0,27–0,40 m, x ±0,21 m;
- calcetines oscuros por debajo de 0,15 m; pies de 0,14 m de ancho; cola que cuelga detrás hasta el suelo.
El lápiz va tras la oreja izquierda (+X), como en el frente, los tres cuartos y el primer plano de la hoja
(en la espalda la hoja lo pinta al otro lado). El tubo de mapas cruza la espalda del hombro derecho a la
cadera izquierda; la correa pasa por el hombro izquierdo y cruza el pecho. En la hoja la cara de frente es
plana y en tres cuartos asoma un hocico corto: el modelo lleva un hocico de unos 6 cm.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from personaje_base import *  # noqa: E402,F401,F403

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/mora/mora_v1.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Mora.fbx")
VISTAS = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/mora/vistas")
QUE = args[3] if len(args) > 3 else "todo"
HOJA_PNG = os.path.join(RAIZ, "Art/Personajes/conceptos/mora-v1.png")
GATO_BLEND = os.path.join(RAIZ, "Art/Gato/gato_animaciones.blend")

escena_vacia()

# ---------------------------------------------------------------- materiales (colores de la hoja, sRGB)

MATERIALES = {
    "Pelaje": color("#e0702f"),        # naranja
    "PelajeClaro": color("#efc596"),   # crema: hocico, pecho, punta de la cola, dentro de las orejas, cejas
    "PelajeOscuro": color("#64382a"),  # manos, calcetines, puntas de las orejas
    "Ojos": color("#f4e8da"),          # blanco del ojo
    "Iris": color("#3c2418"),
    "Brillo": (color("#ffffff"), 0.6),
    "Pestanas": color("#2a1914"),      # párpado, pestañas y boca
    "Nariz": color("#3a2219"),
    "Chaleco": color("#5b7068"),       # verde azulado apagado
    "Panuelo": color("#b0503f"),
    "Cuero": color("#7a4a2c"),         # cinturón, correa y bandas del tubo
    "CueroTubo": color("#6e3a28"),     # tubo de mapas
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
    oreja=((0.128, 0.03, 0.82), (0.155, 0.0, 1.04)),
    cola=((0.0, 0.10, 0.285), (-0.01, 0.215, 0.21), (-0.06, 0.245, 0.11), (-0.19, 0.17, 0.03)),
)

pj = Personaje("Mora", HUESOS, MATERIALES)
FRENTE = Vector((0, 1, 0))     # proyectar desde delante: hacia +Y
DERECHA = Vector((1, 0, 0))    # u de la imagen de frente = +X (izquierda de Mora)

# ---------------------------------------------------------------- cabeza

CAB_C = Vector((0.0, 0.005, 0.735))
CAB_R = (0.207, 0.182, 0.165)
PICO_DZ = -0.208     # anillo 17 de 30: el pico de las mejillas cae justo en un anillo de vértices


def cabeza_def(q, d):
    x, y, z = q
    lado = abs(d.x)
    # Cara ancha: el cráneo apenas se estrecha arriba y los mofletes se abren abajo.
    x *= 1.0 + 0.07 * campana(d.z, -0.25, 0.45) + 0.03 * campana(d.z, 0.2, 0.3) - 0.05 * suave(0.5, 1.0, d.z)
    # Picos de las mejillas: cresta horizontal y afilada a la altura de los ojos, que sale por los lados.
    cresta = max(0.0, 1.0 - abs(d.z - PICO_DZ) / 0.2) ** 1.6
    x += math.copysign(0.046 * cresta * lado ** 4 * (0.4 + 0.6 * suave(0.4, -0.2, d.y)), d.x)
    # Mandíbula ancha con la barbilla plana y dos festones de pelo por debajo del pico (anillos 20 y 22).
    x *= 1.0 + 0.1 * campana(d.z, -0.62, 0.25)
    for cz, alto in ((-0.5, 0.022), (-0.669, 0.013)):
        f = max(0.0, 1.0 - abs(d.z - cz) / 0.13) ** 1.5
        x += math.copysign(alto * f * lado ** 3 * suave(0.5, -0.3, d.y), d.x)
    # Cara algo plana por delante.
    delante = max(0.0, -d.y)
    y *= 1.0 - 0.10 * delante ** 2 * suave(-0.9, -0.2, d.z)
    # Hocico corto: bulto delante y abajo, más ancho que alto.
    y -= 0.088 * delante ** 4 * campana(d.x, 0.0, 0.25) * campana(d.z, -0.34, 0.2)
    # Barbilla que baja un poco por delante.
    z -= 0.014 * delante * campana(d.z, -0.85, 0.25)
    # Nuca llena.
    y *= 1.0 + 0.05 * max(0.0, d.y)
    return (x, y, z)


cabeza = pj.forma("Cabeza", CAB_C, CAB_R, "Pelaje", ["Head"], seg=44, anillos=30, deformar=cabeza_def)


def borde_crema(q):
    """Crema por debajo de esta línea (local): bajo los ojos delante, sube hasta el pico de las mejillas y
    baja por detrás."""
    az = abs(math.degrees(math.atan2(q.x, -q.y)))
    zb = -0.074 + 0.04 * suave(30, 80, az) - 0.22 * suave(110, 150, az)
    zb += 0.005 * dientes(az / 360.0, 18) * suave(40, 75, az)
    return q.z - zb


pj.pintar(cabeza, "PelajeClaro", borde_crema)


# ---- orejas


def oreja(s):
    lado = "L" if s > 0 else "R"
    psi = math.radians(16)
    ancho = Vector((math.cos(psi), s * math.sin(psi), 0))   # gira hacia fuera: el hueco mira algo al lado
    hacia = Vector((-math.sin(psi) * s, math.cos(psi), 0.0))   # hacia el hueco, desde delante
    puntos = [(s * 0.125, 0.04, 0.79), (s * 0.142, 0.026, 0.875), (s * 0.153, 0.012, 0.955), (s * 0.157, 0.003, 1.02),
              (s * 0.158, -0.001, 1.052), (s * 0.158, -0.003, 1.074)]
    radios = [(0.10, 0.036), (0.106, 0.031), (0.09, 0.025), (0.06, 0.018), (0.033, 0.012), (0.0, 0.0)]

    def copa(t, a):
        dx = 0.0
        if math.cos(a) * s > 0:          # borde de fuera más redondo
            dx = math.copysign(0.012 * campana(t, 0.35, 0.25), math.cos(a))
        if math.sin(a) >= 0:
            return (dx, 0.0)
        return (dx, 0.024 * (1 - abs(math.cos(a)) ** 1.6) * campana(t, 0.42, 0.33))

    p = pj.tubo(f"Oreja{lado}", puntos, radios, "Pelaje", [f"Oreja.{lado}", "Head"], seg=18, pasos=4, ancho=ancho,
                deformar=copa, matriz=marco(puntos[0], ancho, Vector(puntos[-1]) - Vector(puntos[0])), tapa_k=0.9)

    # Dentro crema: hoja grande pintada en la cara de delante (y < 0 en el marco de la oreja), con punta arriba.
    def dentro(q):
        xo = q.x if s > 0 else -q.x
        if q.z < 0.09:
            w = 0.074
        else:
            w = 0.074 * max(0.0, 1.0 - ((q.z - 0.09) / 0.14) ** 2) ** 0.8
        return max(abs(xo + 0.006) - w, q.y + 0.004)

    pj.pintar(p, "PelajeClaro", dentro)

    # Punta oscura, más baja por fuera; no tapa el crema de dentro (lo enmarca por arriba, como en la hoja).
    def punta(q):
        xo = q.x if s > 0 else -q.x
        return (0.165 - 0.28 * xo) + 0.006 * dientes(xo, 26) - q.z

    pj.pintar(p, "PelajeOscuro", punta, sobre="Pelaje")
    # Mechones crema tendidos en la base del hueco: un pétalo grande hacia arriba y dos pequeños a los lados.
    c = Vector((s * 0.135, -0.06, 0.905))
    for i, (u, v, giro, largo, anch) in enumerate(((0.0, -0.045, 0.0, 0.09, 0.05), (-0.034, -0.055, 0.5, 0.066, 0.038),
                                                    (0.034, -0.06, -0.45, 0.062, 0.036))):
        pb, nb = pj.en_superficie(p, c, ancho, hacia, u, v)
        if pb is None:
            continue
        d = (Vector((0, 0, 1)) * math.cos(giro) + ancho * math.sin(giro)).normalized()
        pj.mechon(f"OrejaMechon{i}{lado}", pb + nb * 0.003, d, largo, anch, 0.009, "PelajeClaro", [f"Oreja.{lado}", "Head"],
                  ancho_dir=ancho, curva_dir=hacia, curvatura=0.16, seg=6)
    return p


orejas = [oreja(1), oreja(-1)]

# ---- cara: ojos, cejas, nariz, boca (proyectados desde delante, como se ven en la hoja)

OJO_Z = 0.722
OJO_X = 0.098


def ovalo(ax, ay, n=24, huevo=0.06):
    return [(ax * math.cos(2 * math.pi * k / n), ay * math.sin(2 * math.pi * k / n) * (1 - huevo * math.sin(2 * math.pi * k / n)))
            for k in range(n)]


for s in (1, -1):
    lado = "L" if s > 0 else "R"
    o = Vector((s * OJO_X, 0.0, OJO_Z))
    pj.calco(f"Ojo{lado}", cabeza, ovalo(0.05, 0.055), "Ojos", ["Head"], o, separacion=0.0015, escalas=(1.0, 0.7, 0.4, 0.12))
    # Iris grande, hacia la nariz: el blanco queda como una media luna por fuera.
    iris_c = o + Vector((-s * 0.017, 0, -0.005))
    pj.calco(f"Iris{lado}", cabeza, ovalo(0.037, 0.046, huevo=0.0), "Iris", ["Head"], iris_c, separacion=0.0028,
             escalas=(1.0, 0.6, 0.2))
    # Brillo arriba a la izquierda de la imagen en los dos ojos (la luz no se refleja).
    pj.calco(f"Brillo{lado}", cabeza, ovalo(0.0105, 0.0115, 12, 0.0), "Brillo", ["Head"],
             iris_c + Vector((-0.012, 0, 0.017)), separacion=0.004, escalas=(1.0, 0.4))
    # Párpado de arriba: trazo grueso por el borde superior, más grueso por fuera, con pestaña hacia fuera.
    lin, anch = [], []
    for ang in range(176, 0, -16):
        a = math.radians(ang)
        lin.append((s * math.cos(a) * 0.051, math.sin(a) * 0.056 * (1 - 0.06 * math.sin(a))))
        anch.append(0.007 + 0.006 * (1 - ang / 180.0))
    lin += [(s * 0.062, 0.012), (s * 0.073, 0.026)]
    anch += [0.009, 0.0]
    pj.trazo(f"Parpado{lado}", cabeza, lin, anch, "Pestanas", ["Head"], o, separacion=0.0042, relieve=0.002)
    pj.trazo(f"Pestana{lado}", cabeza, [(s * 0.042, 0.034), (s * 0.054, 0.046), (s * 0.06, 0.055)], [0.007, 0.004, 0.0],
             "Pestanas", ["Head"], o, separacion=0.0042)
    # Ceja: medialuna crema sobre el ojo, algo hacia dentro.
    ce = Vector((s * 0.078, 0.0, 0.82))
    pj.trazo(f"Ceja{lado}", cabeza, [(-0.032, -0.009), (-0.016, 0.004), (0.0, 0.009), (0.016, 0.004), (0.032, -0.009)],
             [0.013, 0.026, 0.03, 0.026, 0.013], "PelajeClaro", ["Head"], ce, separacion=0.0015)

# Nariz: triángulo redondeado en la punta del hocico.
p_nariz, n_nariz = pj.en_superficie(cabeza, Vector((0, 0, 0.676)), DERECHA, FRENTE)


def nariz_def(q, d):
    x, y, z = q
    x *= 1.0 + 0.32 * d.z
    z *= 1.0 - 0.15 * abs(d.x)
    return (x, y, z)


pj.forma("Nariz", p_nariz + n_nariz * 0.007, (0.029, 0.018, 0.02), "Nariz", ["Head"], seg=14, anillos=9, deformar=nariz_def)
# Boca: sonrisa suave bajo la nariz.
pj.trazo("Boca", cabeza, [(-0.038, 0.007), (-0.02, -0.003), (0.0, -0.007), (0.02, -0.003), (0.038, 0.007)],
         [0.003, 0.0048, 0.005, 0.0048, 0.003], "Pestanas", ["Head"], Vector((0, 0, 0.635)), separacion=0.0018)

# ---------------------------------------------------------------- cuerpo

TORSO = [
    (0.19, 0.0, 0.005, 0.06, 0.05),
    (0.215, 0.0, 0.005, 0.12, 0.092),
    (0.255, 0.0, 0.0, 0.135, 0.104),
    (0.30, 0.0, -0.003, 0.132, 0.105),
    (0.36, 0.0, -0.004, 0.122, 0.100),
    (0.42, 0.0, -0.002, 0.112, 0.094),
    (0.47, 0.0, 0.002, 0.10, 0.086),
    (0.505, 0.0, 0.005, 0.082, 0.074),
    (0.54, 0.0, 0.005, 0.06, 0.056),
    (0.59, 0.0, 0.005, 0.048, 0.046),
]


def torso_forma(th, z):
    barriga = 0.04 * campana(th, 0, 50) * campana(z, 0.31, 0.07)
    espalda = -0.05 * suave(120, 180, abs(((th + 180) % 360) - 180))
    return 1.0 + barriga + espalda


torso = pj.loft("Torso", TORSO, "Pelaje", ["Hips", "Spine", "Spine1", "Neck"], seg=24, pasos=2, forma=torso_forma)
# Pecho crema (asoma entre las solapas del chaleco).
pj.pintar(torso, "PelajeClaro", lambda q: max(abs(math.degrees(math.atan2(q.x, -q.y))) - 38, 0.30 - q.z))

for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    # Pierna: muslo ancho que se estrecha hasta el tobillo; calcetín oscuro desde media espinilla.
    pierna = pj.tubo(f"Pierna{lado}", [(s * 0.068, 0.0, 0.27), (s * 0.079, -0.004, 0.19), (s * 0.083, -0.004, 0.12),
                                       (s * 0.084, -0.002, 0.055)],
                     [0.068, 0.07, 0.062, 0.057], "Pelaje", [f"{lado}UpLeg", f"{lado}Leg", "Hips"], seg=14, pasos=3,
                     tapas=("redonda", "plana"))
    pj.pintar(pierna, "PelajeOscuro", lambda q: q.z - 0.148 - 0.004 * dientes(math.atan2(q.y, q.x) / 6.283, 9))

    # Pie grande y redondo con tres surcos entre los dedos.
    def pie_def(q, d):
        x, y, z = q
        z = max(z, -0.034)
        if d.y < -0.25 and d.z > -0.75:
            for gx in (-0.022, 0.0, 0.022):
                y += 0.006 * campana(x, gx, 0.0048) * suave(-0.25, -0.7, d.y)
        return (x, y, z)

    pj.forma(f"Pie{lado}", (s * 0.086, -0.03, 0.034), (0.068, 0.088, 0.046), "PelajeOscuro", [f"{lado}Foot", f"{lado}ToeBase"],
             seg=22, anillos=12, deformar=pie_def)

    # Brazo: un tubo del hombro a la muñeca; la mano oscura desde media altura del antebrazo.
    brazo = pj.tubo(f"Brazo{lado}", [(s * 0.065, 0.0, 0.478), (s * 0.10, 0.0, 0.478), (s * 0.145, -0.005, 0.432),
                                     (s * 0.18, -0.012, 0.38)],
                    [0.04, 0.044, 0.041, 0.037], "Pelaje", [f"{lado}Shoulder", f"{lado}Arm", f"{lado}ForeArm"], seg=12, pasos=3)
    pj.pintar(brazo, "PelajeOscuro", lambda q: q.z - 0.41 + 0.004 * dientes(math.atan2(q.y, q.x - s * 0.15) / 6.283, 7))
    muneca = Vector((s * 0.18, -0.012, 0.38))
    fin = Vector((s * 0.214, -0.018, 0.28))
    eje = (muneca - fin).normalized()
    giro = eje.to_track_quat("Z", "Y").to_matrix().to_4x4()

    def mano_def(q, d, s=s):
        x, y, z = q
        # Dedos algo más anchos abajo; pulgar hacia delante y hacia dentro.
        x *= 1.0 + 0.1 * campana(d.z, -0.4, 0.4)
        pulgar = campana(d.x * s, -0.55, 0.35) * campana(d.y, -0.75, 0.4) * campana(d.z, 0.05, 0.35)
        x -= s * 0.013 * pulgar
        y -= 0.013 * pulgar
        if d.z < 0.1 and d.y < 0.3:
            for gx in (-0.017, 0.0, 0.017):
                y += 0.005 * campana(x, gx, 0.004) * suave(0.1, -0.3, d.z) * (1 if d.y < 0 else 0.3)
        return (x, y, z)

    pj.forma(f"Mano{lado}", (muneca + fin) / 2 + Vector((s * 0.002, 0, -0.005)), (0.047, 0.041, 0.064), "PelajeOscuro",
             [f"{lado}Hand", f"{lado}ForeArm"], seg=20, anillos=14, deformar=mano_def, giro=giro)

# Cola: gran lágrima que cuelga detrás, algo hacia la derecha de Mora, y descansa en el suelo; punta crema.
COLA = [(0.0, 0.06, 0.30), (0.0, 0.15, 0.275), (-0.01, 0.228, 0.205), (-0.035, 0.252, 0.13), (-0.065, 0.24, 0.06),
        (-0.088, 0.215, 0.012)]
cola = pj.tubo("Cola", COLA, [0.035, 0.068, 0.106, 0.12, 0.095, 0.024], "Pelaje", ["Hips", "Tail1", "Tail2", "Tail3"],
               seg=18, pasos=4)
pj.apoyar(cola, 0.004)


def punta_cola(q):
    """Crema en la mitad de abajo de la cola, con borde en sierra (en la hoja, la mitad que roza el suelo)."""
    ang = math.atan2(q.y - 0.235, q.x + 0.04)
    return q.z - (0.13 + 0.018 * dientes(ang / 6.283, 7) - 0.03 * suave(0.0, -0.1, q.x))


pj.pintar(cola, "PelajeClaro", punta_cola)

# ---------------------------------------------------------------- ropa

CHALECO = [
    (0.258, 0.0, -0.002, 0.162, 0.128),
    (0.30, 0.0, -0.004, 0.158, 0.128),
    (0.36, 0.0, -0.005, 0.146, 0.121),
    (0.42, 0.0, -0.003, 0.133, 0.113),
    (0.465, 0.0, 0.0, 0.125, 0.105),
    (0.50, 0.0, 0.004, 0.115, 0.095),
    (0.53, 0.0, 0.005, 0.088, 0.076),
]
ABERTURA = [(0.258, 21.0), (0.31, 18.0), (0.40, 15.0), (0.46, 19.0), (0.53, 36.0)]


def abertura(z):
    for (z0, a0), (z1, a1) in zip(ABERTURA, ABERTURA[1:]):
        if z <= z1:
            t = max(0.0, min(1.0, (z - z0) / (z1 - z0)))
            return a0 + (a1 - a0) * t
    return ABERTURA[-1][1]


chaleco = pj.loft("Chaleco", CHALECO, "Chaleco", ["Hips", "Spine", "Spine1"], seg=30, pasos=2,
                  arco=lambda z: (abertura(z), 360.0 - abertura(z)))
pj.engrosar(chaleco, 0.007)

# Solapas: picos que se doblan hacia fuera a cada lado de la abertura, arriba.
for s in (1, -1):
    solapa = pj.calco(f"Solapa{'L' if s > 0 else 'R'}", chaleco,
                      [(s * 0.036, 0.535), (s * 0.034, 0.44), (s * 0.06, 0.47), (s * 0.092, 0.512)], "Chaleco",
                      ["Spine1"], Vector((0, 0, 0)), separacion=0.003, escalas=(1.0, 0.5))
    pj.engrosar(solapa, 0.004)


def rect(w, h, r=0.008, n=4):
    pts = []
    for (qx, qy, a0) in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180),
                         (w / 2 - r, -h / 2 + r, 270)):
        for k in range(n):
            a = math.radians(a0 + 90 * k / (n - 1))
            pts.append((qx + r * math.cos(a), qy + r * math.sin(a)))
    return pts


# Bolsillos con tapa y botón de latón.
for s in (1, -1):
    lado = "L" if s > 0 else "R"
    cx, cz = s * 0.103, 0.325
    bol = pj.calco(f"Bolsillo{lado}", chaleco, rect(0.074, 0.058), "Chaleco", ["Hips", "Spine"],
                   Vector((cx, 0, cz)), separacion=0.002, escalas=(1.0, 0.5))
    pj.engrosar(bol, 0.004)
    tapa_pts = [(0.042, 0.016), (-0.042, 0.016), (-0.042, -0.006), (0.0, -0.016), (0.042, -0.006)]
    tapa = pj.calco(f"TapaBolsillo{lado}", chaleco, tapa_pts, "Chaleco", ["Hips", "Spine"],
                    Vector((cx, 0, cz + 0.033)), separacion=0.006, escalas=(1.0, 0.5))
    pj.engrosar(tapa, 0.004)
    pb, nb = pj.rayo(chaleco, Vector((cx, -0.5, cz + 0.022)), FRENTE)
    pj.forma(f"Boton{lado}", pb + nb * 0.011, (0.009, 0.009, 0.0045), "Laton", ["Spine"], seg=10, anillos=6,
             giro=nb.to_track_quat("Z", "Y").to_matrix().to_4x4())

# Cinturón con hebilla (asoma en la abertura del chaleco) y plaquita de piedra colgada a la izquierda.
cint = []
for k in range(20):
    a = 2 * math.pi * k / 20
    cint.append((0.139 * math.sin(a), -0.004 - 0.118 * math.cos(a), 0.305 - 0.004 * math.cos(a)))
pj.cinta("Cinturon", cint, lambda p: Vector((p.x, p.y + 0.004, 0)), 0.034, 0.008, "Cuero", ["Hips", "Spine"], cerrada=True,
         pasos=2)
hebilla_c = Vector((0.006, -0.128, 0.305))
pj.tubo("Hebilla", [(0.006 + 0.026, -0.128, 0.305 + 0.02), (0.006 - 0.026, -0.128, 0.305 + 0.02),
                    (0.006 - 0.026, -0.128, 0.305 - 0.02), (0.006 + 0.026, -0.128, 0.305 - 0.02)],
        [0.0045] * 4, "Laton", ["Hips"], seg=6, pasos=2, cerrado=True)
pj.prisma("PasadorHebilla", hebilla_c + Vector((0, -0.002, 0)), [(-0.003, -0.018), (0.003, -0.018), (0.003, 0.018), (-0.003, 0.018)],
          0.006, "Laton", ["Hips"])
anilla_c = Vector((0.078, -0.124, 0.278))
pj.tubo("Anilla", [(anilla_c.x + 0.012 * math.cos(a), anilla_c.y, anilla_c.z + 0.012 * math.sin(a))
                   for a in [2 * math.pi * k / 8 for k in range(8)]], [0.0032] * 8, "Laton", ["Hips"], seg=6, pasos=2, cerrado=True)
PLACA = [(-0.018, 0.034), (0.016, 0.036), (0.03, 0.016), (0.031, -0.016), (0.014, -0.036), (-0.016, -0.035), (-0.03, -0.014),
         (-0.029, 0.018)]
pj.prisma("Placa", anilla_c + Vector((0.0, -0.002, -0.048)), PLACA, 0.014, "Piedra", ["Hips"], eje_u=(1, 0, 0), eje_v=(0, 0, 1),
          chaflan=0.004)

# Pañuelo: banda al cuello, nudo delante con dos lazos y dos picos que caen.
cuello = []
for k in range(16):
    a = 2 * math.pi * k / 16
    cuello.append((0.074 * math.sin(a), 0.005 - 0.072 * math.cos(a), 0.54 - 0.014 * math.cos(a)))
pj.cinta("Panuelo", cuello, lambda p: Vector((p.x, p.y - 0.005, 0.15)), 0.05, 0.016, "Panuelo", ["Neck", "Spine1"], cerrada=True,
         pasos=2)
nudo = Vector((0.014, -0.082, 0.516))
pj.forma("NudoPanuelo", nudo, (0.026, 0.017, 0.022), "Panuelo", ["Spine1"], seg=12, anillos=8)
for nombre, d, largo, anch, cd in (("LazoPanueloL", (1.0, -0.2, 0.35), 0.05, 0.04, (0, 0, -1)),
                                   ("LazoPanueloR", (-1.0, -0.2, 0.3), 0.048, 0.04, (0, 0, -1)),
                                   ("PicoPanueloL", (0.6, -0.3, -0.75), 0.075, 0.052, (0, 0, -1)),
                                   ("PicoPanueloR", (-0.45, -0.35, -0.8), 0.07, 0.05, (0, 0, -1))):
    dv = Vector(d).normalized()
    pj.mechon(nombre, nudo + dv * 0.01, dv, largo, anch, 0.016, "Panuelo", ["Spine1"],
              ancho_dir=Vector((-dv.z, 0.0, dv.x)), curva_dir=cd, curvatura=0.2, seg=8)   # plano mirando al frente

# ---------------------------------------------------------------- tubo de mapas y correa

TUBO_A = Vector((-0.158, 0.165, 0.525))   # arriba, tras el hombro derecho
TUBO_B = Vector((0.14, 0.172, 0.322))     # abajo, tras la cadera izquierda
eje_t = (TUBO_B - TUBO_A).normalized()


def en_tubo(t):
    return TUBO_A + (TUBO_B - TUBO_A) * t


pj.tubo("Tubo", [en_tubo(0.02), en_tubo(0.98)], [0.041, 0.041], "CueroTubo", ["Spine"], seg=16, pasos=1, tapas=("plana", "plana"))
for i, (t0, t1) in enumerate(((-0.01, 0.07), (0.93, 1.01))):
    pj.tubo(f"TapaTubo{i}", [en_tubo(t0), en_tubo(t1)], [0.046, 0.046], "Laton", ["Spine"], seg=16, pasos=1,
            tapas=("plana", "plana"))
for i, t in enumerate((0.3, 0.68)):
    pj.tubo(f"BandaTubo{i}", [en_tubo(t - 0.035), en_tubo(t + 0.035)], [0.0435, 0.0435], "Cuero", ["Spine"], seg=16, pasos=1,
            tapas=("plana", "plana"))
# Hebilla en la banda de arriba, por fuera.
fuera_t = Vector((0, 1, 0)) - eje_t * eje_t.y
fuera_t.normalize()
hc = en_tubo(0.3) + fuera_t * 0.047
lado_t = eje_t.cross(fuera_t)
pj.tubo("HebillaTubo", [hc + lado_t * 0.018 + eje_t * 0.018, hc - lado_t * 0.018 + eje_t * 0.018, hc - lado_t * 0.018 - eje_t * 0.018,
                        hc + lado_t * 0.018 - eje_t * 0.018], [0.0038] * 4, "Laton", ["Spine"], seg=6, pasos=2, cerrado=True)

# Correa: del extremo de abajo del tubo, por la espalda al hombro izquierdo, cruza el pecho hasta debajo del brazo
# derecho y vuelve por el costado al extremo de arriba.
cuerpo = [torso, chaleco]
CORREA = [  # (ángulo θ, z) sobre el chaleco; el del hombro se apoya desde arriba
    ("t", 0.12), (150, 0.34), (128, 0.43), (110, 0.495), ("h", 0.0), (35, 0.50), (12, 0.46), (-12, 0.425),
    (-40, 0.395), (-75, 0.385), (-105, 0.41), (-130, 0.46), ("t", 0.9),
]
pts_c, nrm_c = [], []
for th, z in CORREA:
    if th == "t":
        pts_c.append(en_tubo(z) - Vector((0, 0.03, 0)))
        nrm_c.append(Vector((0, 1, 0)))
        continue
    if th == "h":
        p, n = pj.rayo(cuerpo, Vector((0.085, 0.01, 0.8)), (0, 0, -1))
    else:
        a = math.radians(th)
        p, n = pj.rayo(cuerpo, Vector((0.5 * math.sin(a), -0.5 * math.cos(a), z)), (-math.sin(a), math.cos(a), 0))
    pts_c.append(p + n * 0.005)
    nrm_c.append(n)
pj.cinta("Correa", pts_c, nrm_c, 0.03, 0.007, "Cuero", ["Spine1", "Spine"], pasos=3)
# Hebilla de la correa en el pecho (a la derecha de Mora).
pc, nc = pj.rayo(cuerpo, Vector((-0.5 * math.sin(math.radians(25)), -0.5 * math.cos(math.radians(25)), 0.41)),
                 (math.sin(math.radians(25)), math.cos(math.radians(25)), 0))
tg = (pts_c[7] - pts_c[8]).normalized()
lado_c = tg.cross(nc)
hc = pc + nc * 0.011
pj.tubo("HebillaCorrea", [hc + tg * 0.02 + lado_c * 0.02, hc - tg * 0.02 + lado_c * 0.02, hc - tg * 0.02 - lado_c * 0.02,
                          hc + tg * 0.02 - lado_c * 0.02], [0.004] * 4, "Laton", ["Spine1"], seg=6, pasos=2, cerrado=True)

# ---------------------------------------------------------------- lápiz tras la oreja izquierda

# Sale de entre la cabeza y la oreja y asoma por delante de ella, con la goma hacia arriba y afuera.
L1 = Vector((0.212, -0.016, 0.905))                    # goma
L0 = L1 - Vector((0.55, -0.06, 0.83)).normalized() * 0.175   # punta, dentro de la cabeza


def en_lapiz(t):
    return L0 + (L1 - L0) * t


pj.tubo("Lapiz", [en_lapiz(0.12), en_lapiz(0.86)], [0.0145, 0.0145], "Lapiz", ["Head"], seg=6, pasos=1, tapas=("plana", "plana"))
pj.tubo("LapizVirola", [en_lapiz(0.855), en_lapiz(0.925)], [0.0152, 0.0152], "Metal", ["Head"], seg=10, pasos=1,
        tapas=("plana", "plana"))
pj.tubo("LapizGoma", [en_lapiz(0.92), en_lapiz(1.0)], [0.014, 0.0135], "Goma", ["Head"], seg=10, pasos=1,
        tapas=("plana", "redonda"))
pj.tubo("LapizPunta", [en_lapiz(0.125), en_lapiz(0.03)], [0.0145, 0.0035], "Madera", ["Head"], seg=6, pasos=1,
        tapas=("plana", "plana"))
pj.tubo("LapizMina", [en_lapiz(0.035), en_lapiz(0.0)], [0.0034, 0.0], "Metal", ["Head"], seg=6, pasos=1, tapas=("plana", "punta"))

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
# de Mora en las columnas 236 (frente), 610 (tres cuartos) y 962 (espalda).
HOJA = {"alto": 1024, "ancho": 1180, "px_por_m": 606 / 0.90, "suelo": 887,
        "centros": {"frente": 236, "tresc": 610, "espalda": 962}, "giros": {"tresc": -36.0}}

# El .blend se guarda con el estudio (cámara de tres cuartos y luces, en su colección): F12 la renderiza.
estudio = Estudio()
estudio.vista("//mora_tresc.png", 512, 1024, HOJA["px_por_m"], suelo_px=HOJA["suelo"], giro=-36.0, renderizar=False)
os.makedirs(os.path.dirname(os.path.abspath(BLEND)), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND))
exportar_fbx(rig, malla, os.path.abspath(FBX), animaciones=True)

if QUE in ("todo", "hoja"):
    vistas = vistas_de_hoja(estudio, VISTAS, "mora", HOJA)
    montar_comparacion(HOJA_PNG, vistas, HOJA, os.path.join(VISTAS, "cmp_Mora.jpg"),
                       superpuesta=os.path.join(VISTAS, "cmp_Mora_contorno.jpg"),
                       recortes={"cara": (60, 150, 360, 360, os.path.join(VISTAS, "cmp_Mora_cara.jpg"), 2),
                                 "cara_tresc": (420, 150, 360, 360, os.path.join(VISTAS, "cmp_Mora_cara_tresc.jpg"), 2)})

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
