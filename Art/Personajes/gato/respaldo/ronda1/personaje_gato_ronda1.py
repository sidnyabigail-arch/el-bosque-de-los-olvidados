"""El gato protagonista (El bosque de los olvidados, H8), modelado de nuevo para que sea igual a su ilustración.

Referencia: Art/Gato/conceptos/gato-protagonista-chibi-v2.png (1217 × 1293; la v3 es el mismo diseño pixelado).
Base común: Art/scripts/personaje_base.py y personaje_detalles.py (receta en Art/Personajes/LEEME.md).
Accesorios (bufanda, campanita, bolso y correa): Art/scripts/gato_accesorios.py, de otro autor; aquí solo se montan y se
unen a la malla. Si ese módulo falta o falla, el gato sale sin ellos (`[aviso]`).

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_gato.py -- \
        Art/Personajes/gato/gato_v1.blend Art/Personajes/fbx/Gato.fbx Art/Personajes/gato/vistas [todo|ref|nada|maniqui]

`ref` saca solo las comparaciones con la ilustración (cámara y pose de la referencia; unos 15 s, para iterar); `todo`
guarda .blend y FBX y añade los recortes a 2×, las vistas en reposo y la prueba de pesos; `nada`, solo .blend y FBX;
`maniqui` escribe el maniquí de volúmenes y las medidas (`gato_maniqui.blend`, `medidas.json`) para el módulo de
accesorios. Variables de entorno: `GATO_SIN_ACCESORIOS=1` (solo el cuerpo), `GATO_RECORTES=1` y `GATO_REPOSO=1` (con `ref`),
`GATO_SONDA=<json>` (píxeles de la ilustración → puntos del modelo, ver `sonda`) y `GATO_SILUETA=<png>` (silueta del render).
El FBX sale sin clips: las animaciones del juego (Art/scripts/gato_animaciones.py) se regeneran aparte sobre este esqueleto.

La ilustración no es una hoja de vistas: es una sola vista en perspectiva, de tres cuartos, con el gato posando. Por eso
la comparación no usa las vistas ortográficas de la base: el modelo se posa con el esqueleto (`POSE_REF`) y se mira desde
una cámara ajustada a la ilustración (`CAM_REF`). Lo que se mide en la imagen se pasa al modelo con `sonda` (rayo desde esa
cámara sobre el modelo posado, deshaciendo la pose) y lo que es silueta, con la sonda por plano.

Lo que se leyó en la ilustración (y decide la pose): la cámara mira al gato desde su derecha (22°), casi horizontal y a la
altura del vientre; el torso va casi vertical; la pierna derecha se abre 19° y el pie apunta a la cámara; la izquierda
queda algo atrás con el pie girado hacia fuera; la cabeza gira 5° más que el cuerpo y se ladea 10° hacia su derecha; el
brazo derecho va doblado al pecho y la cola sale hacia su derecha y se enrosca hacia arriba.

Escala. En `gato_chibi.py` los 0,85 m eran la coronilla y los ojos quedaban a 0,60 m (71 % de la coronilla). En la
ilustración los ojos están al 84 % de la coronilla: no se pueden tener a la vez la coronilla a 0,85 m y los ojos entre
0,58 y 0,64 m sin cambiar las proporciones. Se respeta la proporción de la ilustración y el tope de la altura de los ojos
(la cámara del juego): ojos a 0,640 m, coronilla (cráneo) a 0,758 m, copete de pelo a 0,79 m y punta de las orejas a
0,838 m.

Decisiones donde la ilustración no enseña: la espalda, la nuca y la raíz de la cola van en el gris oscuro del lomo, sin
manchas (el claro es solo hocico, barbilla, babero, dedos, yemas y punta de la cola); el dorso de las orejas, oscuro; las
plantas, oscuras en el talón y claras bajo los dedos, sin almohadillas. Las pupilas van giradas 8,5° en la cabeza
(`PUPILA_GIRO`) porque en la ilustración son verticales con la cabeza ladeada; con 0 quedan verticales en reposo. Los
mechones de los mofletes se midieron por separado en cada lado: los de su derecha quedan unos 2 cm más altos.
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import personaje_base as base  # noqa: E402
from personaje_base import *  # noqa: E402,F401,F403
from personaje_detalles import (interpolar, mano_con_dedos, petalo, pie_con_dedos, _ampliar)  # noqa: E402,F401

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/gato/gato_v1.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Gato.fbx")
VISTAS = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/gato/vistas")
QUE = args[3] if len(args) > 3 else "todo"
CARPETA = os.path.join(RAIZ, "Art/Personajes/gato")
REF_PNG = os.path.join(RAIZ, "Art/Gato/conceptos/gato-protagonista-chibi-v2.png")
SILUETA_REF = os.path.join(CARPETA, "referencia", "silueta_ref.png")
REF_W, REF_H = 1217, 1293

escena_vacia()

# ---------------------------------------------------------------- medidas (metros; el gato mira a −Y, su izquierda es +X)
# Todas las tablas de este guion están en el «espacio de medida» de la ilustración: 1420 px por metro a la distancia del
# gato, con la fila 1215 en z = 0. Las plantas de los pies quedan ahí en z = 0,002 (el suelo de la ilustración, a la
# distancia del eje del gato, está en la fila 1212). Al final, `rematar` baja todo esos 2 mm y lo escala para dejar los
# ojos a 0,640 m del suelo (queda en 1,000): ese es el espacio del juego, el del .blend, el FBX y `medidas.json`.
SUELO_TABLA = 0.002
OJOS_TABLA = 0.642          # altura de los ojos en el espacio de medida
OJOS_JUEGO = 0.640          # y en el juego: el tope de lo que admite la cámara (0,58–0,64)
ESCALA = OJOS_JUEGO / (OJOS_TABLA - SUELO_TABLA)


def T(p):
    """Del espacio de medida al del juego."""
    return Vector(((p[0]) * ESCALA, p[1] * ESCALA, (p[2] - SUELO_TABLA) * ESCALA))


def Tinv(p):
    return Vector((p[0] / ESCALA, p[1] / ESCALA, p[2] / ESCALA + SUELO_TABLA))


M = {
    "alto_orejas": 0.840, "coronilla": 0.760, "ojos_z": OJOS_TABLA,
    "cabeza": {"centro": (0.0, -0.010, 0.637), "radios": (0.195, 0.108, 0.123)},
    "cuello": {"centro": (0.0, 0.0, 0.470), "radio": 0.058, "eje": (0.0, 0.0, 1.0), "z0": 0.435, "z1": 0.515},
    "pecho": {"centro": (0.0, -0.002, 0.400), "radios": (0.088, 0.080)},
    "vientre": {"centro": (0.0, -0.006, 0.265), "radios": (0.120, 0.108)},
    "hombro": (0.086, 0.0, 0.425), "codo": (0.108, -0.003, 0.343), "muneca": (0.129, -0.008, 0.270),
    "fin_mano": (0.144, -0.012, 0.215), "radio_brazo": 0.034,
    "cadera": (0.072, 0.0, 0.190), "rodilla": (0.074, -0.005, 0.112), "tobillo": (0.076, 0.0, 0.046),
    "radio_pierna": 0.046,
    "cola": [(0.0, 0.085, 0.205), (0.0, 0.184, 0.169), (0.0, 0.2755, 0.160), (0.0, 0.349, 0.1865), (0.0, 0.385, 0.249),
             (0.0, 0.3707, 0.302)],
    "radio_cola": 0.034,
}

# ---------------------------------------------------------------- esqueleto: los 26 huesos de Gato.fbx y dos de cola

HUESOS = esqueleto_chibi(
    cadera=0.19, columna=0.26, pecho=0.33, cuello=0.44, base_cabeza=0.505, craneo=M["coronilla"],   # espacio de medida
    clavicula=(0.025, 0.43), hombro=M["hombro"], codo=M["codo"], muneca=M["muneca"], fin_mano=M["fin_mano"],
    pierna_x=M["cadera"][0], rodilla=M["rodilla"], tobillo=M["tobillo"], dedos=(0.078, -0.055, 0.020),
    punta=(0.078, -0.098, 0.020), oreja=((0.115, -0.030, 0.715), (0.1745, -0.014, 0.840)), cola=M["cola"][:4])
# La cola de la ilustración hace una S: dos huesos más (extra; los clips del juego solo mueven Tail1..3).
HUESOS["Tail4"] = (tuple(M["cola"][3]), tuple(M["cola"][4]), "Tail3")
HUESOS["Tail5"] = (tuple(M["cola"][4]), tuple(M["cola"][5]), "Tail4")
HUESOS_GATO_FBX = ["Hips", "Spine", "Spine1", "Neck", "Head", "Oreja.L", "Oreja.R", "Tail1", "Tail2", "Tail3"] + [
    f"{lado}{h}" for lado in ("Left", "Right") for h in ("UpLeg", "Leg", "Foot", "ToeBase", "Shoulder", "Arm", "ForeArm", "Hand")]

# Colores medidos en zonas iluminadas de la ilustración (sRGB). La luz de la escena es de atardecer: los claros salen
# cálidos (malva rosado) y así se dejan.
MATERIALES = {
    "Pelaje": color("#44374a"),        # gris carbón violáceo
    "PelajeClaro": color("#b0887c"),   # hocico, barbilla, babero, dedos, yemas, punta de la cola
    "Oreja": color("#da685c"),         # interior rosa salmón
    "OrejaClara": color("#dc8a7b"),    # mechones claros de la base de la oreja
    "Ojos": color("#e3ad82"),          # blanco del ojo (crema)
    "IrisBorde": color("#4a2a1c"),
    "Iris": color("#c56b24"),          # ámbar
    "IrisMedio": color("#e3902e"),     # paso entre el ámbar y el dorado
    "IrisClaro": color("#f9ba4b"),     # dorado de abajo
    "IrisOscuro": color("#33191a"),    # sombra del párpado en lo alto del iris
    "Pupila": color("#241a17"),
    "Brillo": (color("#fdf2cc"), 0.35),
    "Trazo": color("#1d181c"),         # contorno del ojo, pestaña, cejas y boca
    "Nariz": color("#ac5846"),
    "Bigote": color("#f3e6dc"),
}

# ---------------------------------------------------------------- orejas
# Grandes, altas y abiertas hacia fuera. Perfil de frente (cabeza derecha): por alturas, el borde de fuera y el de dentro.
# El borde de fuera baja casi recto y algo abierto hasta el moflete; el de dentro va en diagonal de la punta a lo alto
# del cráneo (por debajo sigue dentro de la cabeza).
OREJA_FUERA = [(0.640, 0.190), (0.660, 0.197), (0.690, 0.203), (0.725, 0.206), (0.760, 0.205), (0.790, 0.201), (0.817, 0.191),
               (0.833, 0.181), (0.840, 0.1745)]
OREJA_DENTRO = [(0.640, 0.020), (0.700, 0.020), (0.738, 0.025), (0.762, 0.043), (0.785, 0.077), (0.811, 0.117), (0.829, 0.145),
                (0.837, 0.162), (0.840, 0.1745)]
OREJA_GRUESO = [(0.640, 0.024), (0.700, 0.020), (0.770, 0.014), (0.812, 0.010), (0.833, 0.006), (0.840, 0.0)]
OREJA_PSI = 9.0         # grados que la oreja se abre hacia fuera (el borde de dentro queda más adelantado)
OREJA_Y_FUERA = -0.012  # fondo del borde de fuera
OREJA_Z0, OREJA_Z1 = 0.640, 0.840
# Interior rosa, de frente: borde de fuera (a un canto del borde de la oreja), borde de dentro por arriba y la diagonal
# de abajo, donde empieza el pelo de la base.
ROSA_CANTO = 0.009
ROSA_DENTRO = [(0.737, 0.092), (0.755, 0.100), (0.770, 0.112), (0.790, 0.130), (0.818, 0.152), (0.829, 0.168)]
ROSA_DIAGONAL = [(0.667, 0.176), (0.695, 0.154), (0.716, 0.130), (0.737, 0.092)]


def oreja(pj, s, sencilla=False):
    """Oreja por secciones HORIZONTALES (un `tubo` las pondría cruzadas a su eje, que va inclinado, y el borde de dentro
    subiría): en cada altura, un óvalo fino que va del borde de dentro al de fuera, girado `OREJA_PSI`; la cara de delante
    va hundida (pabellón) y el canto queda grueso alrededor. El rosa se pinta sobre la cara de delante."""
    L = "L" if s > 0 else "R"
    psi = math.radians(OREJA_PSI)
    ex = Vector((s * math.cos(psi), math.sin(psi), 0.0))      # hacia el borde de fuera (y algo atrás)
    ey = Vector((-s * math.sin(psi), math.cos(psi), 0.0))     # hacia atrás
    seg = 12 if sencilla else 22
    ts = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0) if sencilla else (0.0, 0.13, 0.26, 0.39, 0.52, 0.64, 0.75, 0.84, 0.91, 0.96, 0.99, 1.0)
    bm = pj.bm
    anillos = []
    for t in ts[:-1]:
        z = OREJA_Z0 + (OREJA_Z1 - OREJA_Z0) * t
        xo, xi = interpolar(OREJA_FUERA, z), interpolar(OREJA_DENTRO, z)
        hw = (xo - xi) / 2 / math.cos(psi)
        g = interpolar(OREJA_GRUESO, z)
        c = Vector((s * (xo + xi) / 2, OREJA_Y_FUERA - hw * math.sin(psi), z))
        fila = []
        for k in range(seg):
            a_ = 2 * math.pi * k / seg
            dx, dy = math.cos(a_) * hw, math.sin(a_) * g
            if dy < 0 and not sencilla:
                meseta = suave(0.985, 0.86, abs(math.cos(a_)))
                dy += (-math.sin(a_)) * g * 0.85 * meseta * suave(0.840, 0.800, z)
            fila.append(bm.verts.new(c + ex * dx + ey * dy))
        anillos.append(fila)
    punta = bm.verts.new((s * interpolar(OREJA_FUERA, OREJA_Z1), OREJA_Y_FUERA, OREJA_Z1))
    z0 = OREJA_Z0
    base = bm.verts.new((s * (interpolar(OREJA_FUERA, z0) + interpolar(OREJA_DENTRO, z0)) / 2, OREJA_Y_FUERA - 0.01, z0 - 0.01))
    caras = []
    for r0, r1 in zip(anillos, anillos[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            caras.append(bm.faces.new((r0[k], r0[j], r1[j], r1[k])))
    for k in range(seg):
        j = (k + 1) % seg
        caras.append(bm.faces.new((anillos[-1][k], anillos[-1][j], punta)))
        caras.append(bm.faces.new((anillos[0][j], anillos[0][k], base)))
    parte = pj._parte(f"Oreja{L}", [f"Oreja.{L}", "Head"])
    p = pj._cerrar(parte, [v for f in anillos for v in f] + [punta, base], caras, "Pelaje")
    if sencilla:
        return p

    def delante(q):
        """< 0 en la cara de delante de la oreja (su plano medio gira `psi`)."""
        z = max(OREJA_Z0, min(OREJA_Z1, q.z))
        xo, xi = interpolar(OREJA_FUERA, z), interpolar(OREJA_DENTRO, z)
        yc = OREJA_Y_FUERA - (xo - xi) / 2 * math.tan(psi)
        return (q.y - yc) - (s * q.x - (xo + xi) / 2) * math.tan(psi)

    def rosa_plano(q):
        z, xo = q.z, s * q.x
        dentro = interpolar(ROSA_DENTRO, z) - xo if z >= 0.737 else interpolar(ROSA_DIAGONAL, z) - xo
        return max(xo - (interpolar(OREJA_FUERA, z) - ROSA_CANTO), dentro, z - 0.829, 0.667 - z)

    def rosa(q):
        return max(rosa_plano(q), delante(q) + 0.0004)

    pj.pintar(p, "Oreja", rosa)
    # Pelo claro de la base: la mitad de abajo del rosa, con el borde deshilachado.
    pj.pintar(p, "OrejaClara", lambda q: max(rosa_plano(q) + 0.005, q.z - 0.745 - 0.004 * dientes(s * q.x, 55) - 0.25 * (s * q.x - 0.15),
                                             s * q.x - (interpolar(OREJA_FUERA, q.z) - 0.024)), sobre="Oreja")
    # Mechones oscuros de la base: hojas planas que salen de la cabeza en abanico y montan sobre el rosa.
    for i, (rx_, rz_, px_, pz_, anch) in enumerate(((0.092, 0.748, 0.146, 0.772, 0.026), (0.088, 0.730, 0.156, 0.741, 0.030),
                                                    (0.094, 0.712, 0.150, 0.712, 0.026))):
        def cara_y(x_, z_):
            xo_, xi_ = interpolar(OREJA_FUERA, z_), interpolar(OREJA_DENTRO, z_)
            return OREJA_Y_FUERA - (xo_ - xi_) / 2 * math.tan(psi) + (x_ - (xo_ + xi_) / 2) * math.tan(psi) - 0.004
        petalo(pj, f"OrejaMechon{i}{L}", (s * rx_, cara_y(rx_, rz_) + 0.004, rz_), (s * px_, cara_y(px_, pz_) - 0.002, pz_),
               (-s * math.sin(psi), -math.cos(psi), 0.0), anch, 0.010, "Pelaje", [f"Oreja.{L}", "Head"], comba=0.05, raiz=0.75, seg=6,
               pasos=1)
    return p


# ---------------------------------------------------------------- maniquí de volúmenes (para el agente de accesorios)

def maniqui(pj):
    """Volúmenes simples con las proporciones finales: lo que necesita quien modela bufanda, campanita y bolso."""
    c, r = M["cabeza"]["centro"], M["cabeza"]["radios"]
    pj.forma("Cabeza", c, r, "Pelaje", ["Head"], seg=24, anillos=16)
    for s in (1, -1):
        lado, L = ("Left", "L") if s > 0 else ("Right", "R")
        oreja(pj, s, sencilla=True)
        pj.tubo(f"Brazo{lado}", [(s * p[0], p[1], p[2]) for p in (M["hombro"], M["codo"], M["muneca"])],
                [M["radio_brazo"], M["radio_brazo"], M["radio_brazo"] + 0.002], "Pelaje",
                [f"{lado}Shoulder", f"{lado}Arm", f"{lado}ForeArm"], seg=10, pasos=2)
        pj.forma(f"Mano{lado}", (s * 0.139, -0.010, 0.236), (0.034, 0.030, 0.042), "Pelaje", [f"{lado}Hand"], seg=10, anillos=8)
        pj.tubo(f"Pierna{lado}", [(s * 0.070, 0.0, 0.205), (s * 0.074, -0.004, 0.125), (s * 0.076, 0.0, 0.047)],
                [0.062, M["radio_pierna"] + 0.004, M["radio_pierna"] - 0.002], "Pelaje", [f"{lado}UpLeg", f"{lado}Leg", "Hips"],
                seg=12, pasos=2)
        pj.forma(f"Pie{lado}", (s * 0.078, -0.028, 0.028), (0.050, 0.066, 0.026), "Pelaje", [f"{lado}Foot", f"{lado}ToeBase"],
                 seg=12, anillos=8)
    pj.loft("Torso", TORSO, "Pelaje", ["Hips", "Spine", "Spine1", "Neck"], seg=20, pasos=2)
    rc = M["radio_cola"]
    pj.tubo("Cola", M["cola"], [rc * 0.85, rc, rc, rc, rc * 1.2, rc * 1.1], "Pelaje", ["Tail1", "Tail2", "Tail3", "Tail4", "Tail5"],
            seg=10, pasos=3)


# Torso en pera: (z, cx, cy, rx, ry).
TORSO = [(0.130, 0.0, 0.0, 0.052, 0.044), (0.150, 0.0, 0.0, 0.090, 0.076), (0.175, 0.0, -0.002, 0.104, 0.090),
         (0.215, 0.0, -0.004, 0.118, 0.104), (0.265, 0.0, -0.006, 0.120, 0.108), (0.320, 0.0, -0.005, 0.110, 0.100),
         (0.370, 0.0, -0.003, 0.098, 0.090), (0.410, 0.0, -0.002, 0.088, 0.080), (0.445, 0.0, 0.0, 0.072, 0.068),
         (0.475, 0.0, 0.0, 0.060, 0.058), (0.520, 0.0, 0.0, 0.052, 0.050)]

# Babero claro, de frente (x, z), medido con la sonda sobre el modelo posado: contorno entero, del cuello hacia abajo por
# el lado izquierdo del gato y de vuelta por el derecho. No es simétrico: acaba en pico hacia su derecha.
BABERO = [(0.0, 0.480), (0.030, 0.478), (0.040, 0.455), (0.046, 0.430), (0.052, 0.409), (0.058, 0.382), (0.063, 0.354),
          (0.070, 0.333), (0.071, 0.304), (0.075, 0.270), (0.061, 0.276), (0.056, 0.260), (0.066, 0.241), (0.049, 0.254),
          (0.043, 0.231), (0.029, 0.216), (0.028, 0.199), (0.013, 0.190), (0.004, 0.176), (-0.009, 0.177), (-0.020, 0.164),
          (-0.028, 0.172), (-0.036, 0.160), (-0.041, 0.187), (-0.049, 0.202), (-0.053, 0.223), (-0.069, 0.231),
          (-0.058, 0.246), (-0.064, 0.258), (-0.066, 0.275), (-0.058, 0.281), (-0.058, 0.306), (-0.063, 0.316),
          (-0.053, 0.338), (-0.049, 0.370), (-0.044, 0.400), (-0.040, 0.430), (-0.038, 0.455), (-0.030, 0.478)]


# ---------------------------------------------------------------- utilidades propias


def dentro_poligono(u, v, pol):
    c = False
    n = len(pol)
    for i in range(n):
        (x0, y0), (x1, y1) = pol[i], pol[(i + 1) % n]
        if (y0 > v) != (y1 > v) and u < x0 + (v - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def dist_poligono(u, v, pol):
    """Distancia con signo al contorno: negativa dentro."""
    best = 1e9
    n = len(pol)
    for i in range(n):
        (x0, y0), (x1, y1) = pol[i], pol[(i + 1) % n]
        dx, dy = x1 - x0, y1 - y0
        L = dx * dx + dy * dy
        t = 0.0 if L < 1e-12 else max(0.0, min(1.0, ((u - x0) * dx + (v - y0) * dy) / L))
        best = min(best, math.hypot(u - x0 - dx * t, v - y0 - dy * t))
    return -best if dentro_poligono(u, v, pol) else best


def parche(pj, nombre, sobre, contorno, mat, huesos, origen=(0, 0, 0), derecha=(1, 0, 0), hacia=(0, 1, 0), separacion=0.0015,
           paso=0.012):
    """Lámina pegada a la superficie con un contorno cualquiera (no hace falta que sea en estrella, como en `calco`):
    polígono 2D [(u, v)] en metros en el plano de proyección que pasa por `origen` (u hacia `derecha`, v hacia arriba,
    mirando hacia `hacia`). Se triangula con puntos interiores cada `paso` para que siga la curva de la superficie.
    Baberos y manchas con el borde en picos, ojos. El marco de pintar es el del mundo: de frente, (u, v) = (q.x, q.z)."""
    partes = sobre if isinstance(sobre, (list, tuple)) else [sobre]
    arbol = pj._bvh(partes)
    d, h = Vector(derecha).normalized(), Vector(hacia).normalized()
    arriba = d.cross(h)
    O = Vector(origen)
    pol = [(float(u), float(v)) for u, v in contorno]
    us, vs = [p[0] for p in pol], [p[1] for p in pol]
    interior = []
    nu = max(1, int((max(us) - min(us)) / paso))
    nv = max(1, int((max(vs) - min(vs)) / paso))
    for i in range(nu + 1):
        for j in range(nv + 1):
            u = min(us) + (max(us) - min(us)) * (i + 0.5 * (j % 2)) / max(nu, 1)
            v = min(vs) + (max(vs) - min(vs)) * j / max(nv, 1)
            if dist_poligono(u, v, pol) < -paso * 0.35:
                interior.append((u, v))
    coords = [Vector(c) for c in pol + interior]
    res = geometry.delaunay_2d_cdt(coords, [], [list(range(len(pol)))], 1, 1e-7)
    verts = []
    for c in res[0]:
        o = O + d * c.x + arriba * c.y - h * 0.6
        loc, nrm, _i, _dist = arbol.ray_cast(o, h, 2.0)
        if loc is None:
            verts.append(None)
            continue
        if nrm.dot(h) > 0:
            nrm = -nrm
        verts.append(pj.bm.verts.new(loc + nrm * separacion))
    caras = []
    for f in res[2]:
        vs_ = [verts[i] for i in f]
        if None in vs_ or len(set(vs_)) < 3:
            continue
        try:
            caras.append(pj.bm.faces.new(vs_))
        except ValueError:
            pass
    pj._orientar(caras, h)
    parte = pj._parte(nombre, huesos)
    return pj._cerrar(parte, [v for v in verts if v is not None], caras, mat, recalcular=False)


def pico(pj, nombre, base, punta, normal, ancho, grueso, mat, huesos, comba=0.0, seg=6, perfil=None):
    """Pico de pelo de la silueta: cuña aplanada que va de `base` (enterrada) a `punta` y se afila casi recta, no en
    hoja. `ancho` va cruzado al pico y a `normal`; `grueso` a lo largo de `normal`; `comba` lo curva hacia `normal`."""
    b, p = Vector(base), Vector(punta)
    eje = p - b
    u = eje.normalized()
    n = Vector(normal) - u * Vector(normal).dot(u)
    n.normalize()
    ts = (0.0, 0.25, 0.5, 0.72, 0.9, 1.0)
    w = perfil or (1.0, 0.86, 0.62, 0.38, 0.15, 0.0)
    pts = [b + eje * t + n * (comba * eje.length * math.sin(math.pi * t)) for t in ts]
    rad = [(ancho * 0.5 * k, grueso * 0.5 * (0.35 + 0.65 * k) if k > 0 else 0.0) for k in w]
    return pj.tubo(nombre, pts, rad, mat, huesos, seg=seg, pasos=1, ancho=u.cross(n), tapas=("plana", "punta"))


def ovalo(ax, ay, n=32, c=(0.0, 0.0)):
    return [(c[0] + ax * math.cos(2 * math.pi * k / n), c[1] + ay * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ---------------------------------------------------------------- cabeza
# Cabeza muy ancha y baja, con los mofletes abajo. Perfil por alturas (medio ancho de frente; fondo hacia delante y
# hacia atrás desde el centro), como en la receta: la silueta de frente es la medida por construcción.

Z0, HZ, CY = 0.637, 0.123, -0.012
CAB_C = Vector((0.0, CY, Z0))
ANILLOS = 30
ANCHO = [(0.514, 0.0), (0.517, 0.058), (0.523, 0.098), (0.533, 0.132), (0.548, 0.160), (0.566, 0.181), (0.588, 0.194),
         (0.612, 0.197), (0.636, 0.191), (0.660, 0.181), (0.682, 0.168), (0.706, 0.151), (0.726, 0.130), (0.741, 0.105),
         (0.751, 0.078), (0.757, 0.046), (0.760, 0.0)]
DELANTE_Y = [(0.514, 0.0), (0.517, 0.042), (0.523, 0.070), (0.533, 0.090), (0.548, 0.101), (0.566, 0.105), (0.588, 0.106),
             (0.612, 0.104), (0.636, 0.101), (0.660, 0.099), (0.682, 0.095), (0.706, 0.088), (0.726, 0.077), (0.741, 0.063),
             (0.751, 0.048), (0.757, 0.029), (0.760, 0.0)]
NUCA_Y = [(0.514, 0.0), (0.517, 0.035), (0.523, 0.058), (0.533, 0.078), (0.548, 0.094), (0.566, 0.104), (0.588, 0.110),
          (0.612, 0.112), (0.636, 0.112), (0.660, 0.108), (0.682, 0.100), (0.706, 0.089), (0.726, 0.075), (0.741, 0.060),
          (0.751, 0.044), (0.757, 0.027), (0.760, 0.0)]
HOCICO = 0.042          # cuánto sale el hocico: ancho y romo, con la nariz en lo alto
CUENCA = 0.010          # la cara es más plana a la altura de los ojos que un óvalo


def cabeza_def(q, d):
    z = Z0 + HZ * d.z
    az = math.atan2(d.x, -d.y)
    rx = interpolar(ANCHO, z)
    ry = interpolar(DELANTE_Y if d.y < 0 else NUCA_Y, z)
    x, y = rx * math.sin(az), -ry * math.cos(az)
    if d.y < 0:
        hz = campana(z, 0.594, 0.040) if z > 0.594 else campana(z, 0.594, 0.052)
        y -= HOCICO * campana(x, 0.0, 0.062) * hz
        y += CUENCA * campana(abs(x), 0.082, 0.045) * campana(z, 0.645, 0.036)
    return (x, y, z - Z0)


# Mechones en pico de los mofletes, medidos por separado en cada lado (en la ilustración los de su derecha quedan unos
# 2 cm más altos): (raíz, punta, ancho en vertical, grueso en fondo).
MOFLETE = {
    -1: [((0.185, -0.018, 0.646), (0.214, -0.018, 0.643), 0.016, 0.020),
         ((0.168, -0.018, 0.612), (0.232, -0.018, 0.612), 0.060, 0.050),
         ((0.158, -0.018, 0.572), (0.202, -0.018, 0.558), 0.052, 0.046),
         ((0.136, -0.020, 0.550), (0.166, -0.018, 0.539), 0.040, 0.040)],
    1: [((0.150, -0.018, 0.640), (0.170, -0.018, 0.636), 0.016, 0.020),
        ((0.165, -0.018, 0.612), (0.227, -0.018, 0.593), 0.054, 0.050),
        ((0.162, -0.018, 0.566), (0.203, -0.018, 0.540), 0.038, 0.044),
        ((0.148, -0.020, 0.540), (0.172, -0.018, 0.525), 0.034, 0.038)],
}


# ---- ojos (de frente, en metros desde el centro del ojo; n crece hacia la nariz, v hacia arriba). Medidos con la sonda
# sobre el ojo derecho del gato, que la ilustración enseña de frente.
OJO_C = (0.082, 0.641)
OJO_FUERA = [(-0.0444, 0.0064), (-0.0428, 0.0130), (-0.0482, 0.0238), (-0.0372, 0.0228), (-0.0278, 0.0322), (-0.0193, 0.0365),
             (-0.0092, 0.0386), (0.0011, 0.0385), (0.0113, 0.0365), (0.0213, 0.0331), (0.0302, 0.0271), (0.0377, 0.0200),
             (0.0428, 0.0097), (0.0440, -0.0023), (0.0418, -0.0158), (0.0372, -0.0265), (0.0308, -0.0350), (0.0237, -0.0378),
             (0.0137, -0.0377), (0.0020, -0.0372), (-0.0100, -0.0352), (-0.0206, -0.0320), (-0.0292, -0.0274),
             (-0.0361, -0.0205), (-0.0407, -0.0126), (-0.0439, -0.0033)]      # contorno oscuro, con la pestaña de fuera
OJO_ABERTURA = [(-0.0408, 0.0044), (-0.0362, 0.0147), (-0.0286, 0.0226), (-0.0188, 0.0282), (-0.0080, 0.0308), (0.0038, 0.0306),
                (0.0147, 0.0285), (0.0247, 0.0244), (0.0330, 0.0172), (0.0388, 0.0082), (0.0408, -0.0023), (0.0392, -0.0142),
                (0.0346, -0.0252), (0.0284, -0.0335), (0.0200, -0.0362), (0.0085, -0.0362), (-0.0040, -0.0352),
                (-0.0165, -0.0322), (-0.0265, -0.0266), (-0.0338, -0.0192), (-0.0388, -0.0106), (-0.0410, -0.0024)]
IRIS_C, IRIS_R = (0.0145, -0.0020), (0.0262, 0.0305)
PUPILA_C, PUPILA_R = (0.0165, -0.0025), (0.0046, 0.0150)
PUPILA_GIRO = -8.5      # grados: en la ilustración las pupilas van verticales en la imagen con la cabeza ladeada, así que
                        # en la cabeza quedan giradas las dos hacia el mismo lado (0 = verticales con la cabeza derecha)

# ---- mancha clara del hocico, de frente (x, z): sube en pico hasta por encima de la nariz y se abre a los mofletes.
HOCICO_BORDE = [(0.0, 0.631), (0.014, 0.6275), (0.030, 0.6200), (0.050, 0.613), (0.067, 0.603), (0.077, 0.590), (0.087, 0.5745),
                (0.093, 0.557), (0.097, 0.541), (0.100, 0.527)]
# ---- flequillo: línea central de cada mechón, de frente (x, z), de la raíz a la punta; ancho y grueso.
FLEQUILLO = [
    ("C", [(0.034, 0.752), (0.001, 0.750), (-0.027, 0.744), (-0.050, 0.734)], 0.036, 0.020),
    ("D", [(0.028, 0.748), (-0.005, 0.732), (-0.032, 0.716), (-0.057, 0.703)], 0.042, 0.021),
    ("E", [(0.036, 0.750), (0.027, 0.720), (0.014, 0.690), (-0.003, 0.666)], 0.056, 0.022),
    ("F", [(0.048, 0.748), (0.058, 0.731), (0.060, 0.713), (0.057, 0.700)], 0.026, 0.016),
]
# ---- copete: picos de lo alto de la cabeza, en el plano y = −0,03: (raíz, punta, ancho).
COPETE = [((0.012, 0.778), (-0.040, 0.794), 0.030)]        # el mechón que se levanta hacia su derecha


def dientes_borde(pts, cada=0.008, largo=0.0035, semilla=7):
    """Añade a una polilínea piquitos de pelo hacia su izquierda (el lado de fuera si se recorre en sentido horario)."""
    out = []
    k = semilla
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(L / cada))
        nx, ny = -(y1 - y0) / (L or 1.0), (x1 - x0) / (L or 1.0)
        for i in range(n):
            t0, t1 = i / n, (i + 0.55) / n
            out.append((x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0))
            k = (k * 1103515245 + 12345) % 2147483648
            h = largo * (0.25 + 1.5 * (k / 2147483648.0) ** 2)
            out.append((x0 + (x1 - x0) * t1 + nx * h, y0 + (y1 - y0) * t1 + ny * h))
    out.append(pts[-1])
    return out


def cara(pj, P):
    """Ojos, cejas, nariz, boca, bigotes, mancha del hocico, flequillo y copete: todo colgado de `Head`."""
    cab = P["cabeza"]
    frente = Vector((0, 1, 0))

    # Mancha clara: por debajo de la barbilla se pinta la propia cabeza; por delante, una lámina con el borde en piquitos.
    pj.pintar(cab, "PelajeClaro", lambda q: max(q.z + Z0 - 0.5265, abs(math.degrees(math.atan2(q.x, -q.y))) - 82.0))
    arriba = dientes_borde([(-x, z) for x, z in reversed(HOCICO_BORDE)] + HOCICO_BORDE[1:], cada=0.0046, largo=0.0015)
    P["hocico"] = parche(pj, "Hocico", cab, arriba + [(0.100, 0.5205), (-0.100, 0.5205)], "PelajeClaro", ["Head"], separacion=0.0018,
                         paso=0.0075)

    for s in (1, -1):
        L = "L" if s > 0 else "R"

        def nv(q, s=s):
            return (-s * (q.x - s * OJO_C[0]), q.z - OJO_C[1])

        def mundo(pts, s=s):
            return [(s * OJO_C[0] - s * n, OJO_C[1] + v) for n, v in pts]

        ojo = parche(pj, f"Ojo{L}", [cab, P["hocico"]], mundo(OJO_FUERA), "Trazo", ["Head"], separacion=0.0022, paso=0.0068)
        abert = [(v_.x, v_.y) for v_ in curva([Vector((n_, v2_, 0)) for n_, v2_ in OJO_ABERTURA], 3, True)]

        def iris(q, k=1.0):
            n, v = nv(q)
            return math.hypot((n - IRIS_C[0]) / (IRIS_R[0] * k), (v - IRIS_C[1]) / (IRIS_R[1] * k)) - 1.0

        def abertura(q):
            n, v = nv(q)
            return dist_poligono(n, v, abert)

        pj.pintar(ojo, "Ojos", abertura)
        pj.pintar(ojo, "IrisBorde", lambda q: max(abertura(q), iris(q) * 0.02))
        pj.pintar(ojo, "Iris", lambda q: max(abertura(q) + 0.0012, iris(q, 0.90) * 0.02))
        # Dorado abajo (media luna que sube por los lados) y sombra del párpado arriba, como bandas del degradado.
        pj.pintar(ojo, "IrisMedio", lambda q: max(abertura(q) + 0.0012, iris(q, 0.89) * 0.02,
                                                  (nv(q)[1] - (IRIS_C[1] - 0.0020 + 16.0 * (nv(q)[0] - IRIS_C[0]) ** 2))))
        pj.pintar(ojo, "IrisClaro", lambda q: max(abertura(q) + 0.0012, iris(q, 0.88) * 0.02,
                                                  (nv(q)[1] - (IRIS_C[1] - 0.0125 + 22.0 * (nv(q)[0] - IRIS_C[0]) ** 2))))
        pj.pintar(ojo, "IrisOscuro", lambda q: max(abertura(q) + 0.0012, iris(q, 0.90) * 0.02,
                                                   (IRIS_C[1] + 0.0160 - 12.0 * (nv(q)[0] - IRIS_C[0]) ** 2) - nv(q)[1]))
        o = Vector((s * OJO_C[0] - s * PUPILA_C[0], 0.0, OJO_C[1] + PUPILA_C[1]))
        cg, sg = math.cos(math.radians(PUPILA_GIRO)), math.sin(math.radians(PUPILA_GIRO))
        pupila = [(u_ * cg - v_ * sg, u_ * sg + v_ * cg) for u_, v_ in
                  [(PUPILA_R[0] * math.cos(t) * (1.0 - 0.45 * abs(math.sin(t)) ** 2.5), PUPILA_R[1] * math.sin(t))
                   for t in [2 * math.pi * k / 16 for k in range(16)]]]
        pj.calco(f"Pupila{L}", [cab, P["hocico"]], pupila, "Pupila", ["Head"], o, separacion=0.0030, escalas=(1.0, 0.4))
        # El brillo cae al mismo lado en los dos ojos (hacia la izquierda del gato), arriba del iris.
        ob = Vector((s * OJO_C[0] - s * IRIS_C[0] + 0.0092, 0.0, OJO_C[1] + IRIS_C[1] + 0.0150))
        pj.calco(f"Brillo{L}", [cab, P["hocico"]], ovalo(0.0040, 0.0036, 12), "Brillo", ["Head"], ob, separacion=0.0038, escalas=(1.0, 0.4))
        # Ceja corta y gruesa.
        pj.trazo(f"Ceja{L}", cab, [(s * 0.053, 0.7170), (s * 0.066, 0.7145), (s * 0.080, 0.7085), (s * 0.093, 0.7000)],
                 [0.0060, 0.0098, 0.0092, 0.0030], "Trazo", ["Head"], Vector((0, 0, 0)), separacion=0.0016, pasos=3)
        # Bigotes: tres por lado, blancos y finos.
        for i, (z0, x1, y1, z1, largo_) in enumerate(((0.598, 0.188, -0.060, 0.603, 1.0), (0.587, 0.180, -0.055, 0.560, 1.0),
                                                      (0.577, 0.150, -0.070, 0.545, 0.8))):
            p0, n0 = pj.rayo([cab, P["hocico"]], Vector((s * 0.097, -0.6, z0)), frente)
            p3 = Vector((s * x1, y1, z1 - 0.005))
            p1 = p0 + (p3 - p0) * 0.35 + n0 * 0.010 + Vector((0, 0, 0.004))
            p2 = p0 + (p3 - p0) * 0.72 + n0 * 0.008 + Vector((0, 0, 0.003))
            pj.tubo(f"Bigote{i}{L}", [p0 - n0 * 0.002, p1, p2, p3], [0.00065, 0.0006, 0.0005, 0.0], "Bigote", ["Head"], seg=3, pasos=2,
                    tapas=("plana", "punta"))

    # Nariz: triángulo pequeño con las esquinas redondeadas, en lo alto del hocico (lámina: una bola hundida en el
    # hocico solo enseña un casquete ovalado).
    nariz = [(-0.0125, 0.0050), (-0.0088, 0.0064), (0.0, 0.0068), (0.0088, 0.0064), (0.0125, 0.0050), (0.0120, 0.0020),
             (0.0074, -0.0030), (0.0028, -0.0064), (0.0, -0.0071), (-0.0028, -0.0064), (-0.0074, -0.0030), (-0.0120, 0.0020)]
    pj.calco("Nariz", [cab, P["hocico"]], nariz, "Nariz", ["Head"], Vector((0.0, 0.0, 0.6078)), separacion=0.0034,
             escalas=(1.0, 0.62, 0.25))
    # Boca en «w» sonriente: una raya corta bajo la nariz y dos arcos con las puntas hacia arriba.
    sobre = [cab, P["hocico"]]
    pj.trazo("BocaCentro", sobre, [(0.0, 0.6030), (0.0, 0.5960), (0.0, 0.5890)], [0.0016, 0.0018, 0.0020], "Trazo", ["Head"],
             Vector((0, 0, 0)), separacion=0.0022)
    for s in (1, -1):
        pj.trazo(f"Boca{'L' if s > 0 else 'R'}", sobre, [(0.0, 0.5892), (s * 0.006, 0.5855), (s * 0.013, 0.5822), (s * 0.021, 0.5815),
                                                         (s * 0.028, 0.5835), (s * 0.033, 0.5872), (s * 0.0355, 0.5905)],
                 [0.0020, 0.0021, 0.0022, 0.0022, 0.0020, 0.0016, 0.0008], "Trazo", ["Head"], Vector((0, 0, 0)), separacion=0.0022,
                 pasos=3)

    # Flequillo: mechones en hoja tendidos sobre la frente, con la raíz hundida en el copete.
    for nombre, linea, ancho_, grueso in FLEQUILLO:
        pts, nrms = [], []
        n_ = len(linea)
        for i, (x, z) in enumerate(linea):
            pt, nr = pj.rayo(cab, Vector((x, -0.6, z)), frente)
            t = i / (n_ - 1)
            pts.append(pt + nr * (grueso * (0.10 + 0.34 * math.sin(math.pi * min(1.0, t * 1.15))) + 0.003 * t * t))
            nrms.append(nr)
        eje = (pts[-1] - pts[0]).normalized()
        rad = [(ancho_ * 0.5 * w, grueso * 0.5 * g) for w, g in zip((0.70, 1.0, 0.92, 0.0), (0.9, 1.0, 0.8, 0.0))]
        pj.tubo(f"Flequillo{nombre}", pts, rad, "Pelaje", ["Head"], seg=8, pasos=3, ancho=eje.cross(nrms[1]),
                tapas=("redonda", "punta"), tapa_k=0.5)
    # Copete: un montículo de pelo en lo alto y picos que hacen su silueta.
    pj.forma("Copete", (0.008, -0.034, 0.760), (0.052, 0.042, 0.031), "Pelaje", ["Head"], seg=14, anillos=8)
    for i, (b, t, anch) in enumerate(COPETE):
        petalo(pj, f"CopeteMechon{i}", (b[0], -0.032, b[1] - 0.010), (t[0], -0.030, t[1]), (0, 0, 1), anch, 0.020, "Pelaje", ["Head"],
               comba=0.16, raiz=0.9, seg=8, pasos=2)


def detallado(pj):
    P = {}
    P["cabeza"] = pj.forma("Cabeza", CAB_C, (1.0, 1.0, 1.0), "Pelaje", ["Head"], seg=48, anillos=ANILLOS, deformar=cabeza_def)
    P["orejas"] = [oreja(pj, 1), oreja(pj, -1)]
    # Mechones en pico de los mofletes (silueta): hojas con cuerpo, con la raíz dentro del moflete.
    for s in (1, -1):
        L = "L" if s > 0 else "R"
        for i, (b, t, anch, gr) in enumerate(MOFLETE[s]):
            pico(pj, f"Moflete{i}{L}", (s * b[0], b[1], b[2]), (s * t[0], t[1], t[2]), (0, -1, 0), anch, gr * 0.7, "Pelaje", ["Head"],
                 perfil=(1.0, 0.88, 0.66, 0.42, 0.18, 0.0))

    def torso_forma(th, z):
        a = abs(((th + 180) % 360) - 180)
        return 1.0 + 0.04 * campana(a, 0, 55) * campana(z, 0.25, 0.07) - 0.04 * suave(120, 180, a)

    P["torso"] = pj.loft("Torso", TORSO, "Pelaje", ["Hips", "Spine", "Spine1", "Neck"], seg=28, pasos=2, forma=torso_forma)
    # Babero: del cuello al vientre, con el borde en picos.
    P["babero"] = parche(pj, "Babero", P["torso"], BABERO, "PelajeClaro", ["Hips", "Spine", "Spine1", "Neck"],
                         separacion=0.0018, paso=0.0105)
    rb = M["radio_brazo"]
    for s in (1, -1):
        lado = "Left" if s > 0 else "Right"

        def lp(p, s=s):
            return (s * p[0], p[1], p[2])
        P[f"brazo{lado}"] = pj.tubo(f"Brazo{lado}", [lp((0.060, 0.0, 0.432)), lp(M["hombro"]), lp(M["codo"]), lp(M["muneca"])],
                                    [rb * 1.0, rb * 1.14, rb * 1.12, rb * 1.16], "Pelaje",
                                    [f"{lado}Shoulder", f"{lado}Arm", f"{lado}ForeArm"], seg=18, pasos=3)
        P[f"mano{lado}"] = mano_con_dedos(pj, f"Mano{lado}", lp((0.127, -0.008, 0.282)), lp((0.144, -0.012, 0.218)), (s * 0.90, -0.42, 0.0),
                                          (-s * 0.42, -0.90, 0.0), "Pelaje", f"{lado}Hand", f"{lado}ForeArm",
                                          radios=(0.0360, 0.0310, 0.0480), surcos=(0.50, 0.0, -0.50), hondo=0.0045, medio=0.07,
                                          relieve=0.0035, doblez=0.009, pulgar=(0.0140, 0.038), seg=16)
        P[f"pierna{lado}"] = pj.tubo(f"Pierna{lado}", [lp((0.064, 0.0, 0.228)), lp((0.071, -0.002, 0.178)), lp((0.074, -0.004, 0.128)),
                                                        lp((0.076, -0.002, 0.084)), lp((0.077, 0.0, 0.042))],
                                     [(0.058, 0.061), (0.055, 0.057), (0.045, 0.046), (0.040, 0.041), (0.041, 0.042)], "Pelaje",
                                     [f"{lado}UpLeg", f"{lado}Leg", "Hips"], seg=16, pasos=3, ancho=(1, 0, 0), tapas=("redonda", "plana"))
        P[f"pie{lado}"] = pie_con_dedos(pj, f"Pie{lado}", lp((0.079, -0.020, SUELO_TABLA + 0.025)), (0.050, 0.070, 0.040, 0.040), "Pelaje",
                                        [f"{lado}Foot", f"{lado}ToeBase"], fuera=(s, 0, 0), giro=8.0, surcos=(0.36, -0.36),
                                        hondo=0.007, medio=0.05, relieve=0.004, suela=SUELO_TABLA, seg=18)
    cara(pj, P)
    for s in (1, -1):
        lado = "Left" if s > 0 else "Right"
        # El empeine baja hacia los dedos (de lado, el pie es una cuña y no una losa).
        pie = P[f"pie{lado}"][0]
        for v_ in pie.verts:
            q_ = pie.local(v_.co)
            if q_.y > 0 and q_.x > 0:
                v_.co.z -= q_.y * 0.40 * min(1.0, q_.x / 0.070)
        # Dedos de los pies claros: la parte de delante del pie, con un arco sobre cada dedo.
        pj.pintar(pie, "PelajeClaro", lambda q: max(0.028 - q.x, q.y - (0.000 + 0.010 * abs(math.cos(math.pi * q.z / 0.036)) ** 0.6
                                                                          + 0.20 * (q.x - 0.028))))
        # Yemas claras en la punta de los dedos de la mano (y del pulgar).
        mano = P[f"mano{lado}"]
        pj.pintar(mano[0], "PelajeClaro", lambda q: max(q.y + 0.0375 - 0.006 * abs(math.cos(math.pi * 2.0 * q.z / 0.0360)), q.x - 0.010,
                                                         abs(q.z) - 0.031))
        if len(mano) > 1:
            pj.pintar(mano[1], "PelajeClaro", lambda q, m_=mano[1]: (Vector(m_.curva[-1]) - q).length - 0.0075)
    rc = M["radio_cola"]
    P["cola"] = pj.tubo("Cola", M["cola"] + [(0.0, 0.356, 0.330)], [rc * 0.98, rc * 1.04, rc * 1.06, rc * 1.08, rc * 1.18, rc * 1.26, rc * 0.95],
                        "Pelaje", ["Tail1", "Tail2", "Tail3", "Tail4", "Tail5"], seg=20, pasos=3)
    cola = P["cola"]
    Pc = cola.curva
    # Picos de pelo de la silueta, en la malla: codos, caderas, tobillos y el fleco de debajo de la cola. Anchos y cortos:
    # los finos se leen como púas.
    for s in (1, -1):
        lado = "Left" if s > 0 else "Right"
        cx_, cy_, cz_ = M["codo"]
        for i, (dz, largo_, anch) in enumerate(((0.016, 0.014, 0.046), (-0.010, 0.018, 0.050))):
            b_ = Vector((s * (cx_ + 0.004), cy_ + 0.010, cz_ + dz))
            pico(pj, f"Codo{i}{lado}", b_, b_ + Vector((s * 0.74, 0.40, -0.54)).normalized() * (largo_ + 0.026), (0, -1, 0), anch, 0.040,
                 "Pelaje", [f"{lado}Arm"])
        for i, (z_, largo_, anch) in enumerate(((0.212, 0.022, 0.050), (0.172, 0.020, 0.046))):
            b_ = Vector((s * 0.092, 0.010, z_))
            pico(pj, f"Cadera{i}{lado}", b_, b_ + Vector((s * 0.78, 0.15, -0.60)).normalized() * (largo_ + 0.036), (0, -1, 0), anch, 0.036,
                 "Pelaje", [f"{lado}UpLeg"])
        b_ = Vector((s * 0.078, 0.022, 0.078))
        pico(pj, f"Tobillo{lado}", b_, b_ + Vector((s * 0.20, 0.86, -0.46)).normalized() * 0.050, (1, 0, 0), 0.044, 0.032, "Pelaje",
             [f"{lado}Leg"])
    for i, (k, largo_) in enumerate(((0.18, 0.010), (0.28, 0.013), (0.38, 0.013), (0.48, 0.011))):
        j = int(k * (len(Pc) - 1))
        tg = (Pc[j + 1] - Pc[j - 1]).normalized()
        abajo = Vector((0, 0, -1)) - tg * (-tg.z)
        abajo = Vector((0, 1, 0)) if abajo.length < 0.2 else abajo.normalized()
        b_ = Pc[j] + abajo * (rc * 0.45)
        hueso_ = f"Tail{min(5, 1 + int(k * 5))}"
        pico(pj, f"ColaFleco{i}", b_, b_ + (abajo * 0.80 + tg * 0.60).normalized() * (largo_ + rc * 0.62), (1, 0, 0), 0.050, 0.040, "Pelaje",
             [hueso_])
    largo = [0.0]
    for a_, b_ in zip(Pc, Pc[1:]):
        largo.append(largo[-1] + (b_ - a_).length)

    def punta_cola(q):
        """Clara desde la punta hasta un borde en picos (diez dientes: la cola tiene veinte lados)."""
        i = min(range(len(Pc)), key=lambda k: (Pc[k] - q).length_squared)
        t = (Pc[min(i + 1, len(Pc) - 1)] - Pc[max(i - 1, 0)]).normalized()
        ex_ = Vector((1, 0, 0))
        ey_ = t.cross(ex_)
        ang = math.atan2((q - Pc[i]).dot(ey_), (q - Pc[i]).dot(ex_)) / 6.2832
        d = largo[-1] - (largo[i] + (q - Pc[i]).dot(t))
        return d - 0.052 - 0.011 * dientes(ang, 10) - 0.004 * math.sin(ang * 6.2832 * 3)

    pj.pintar(cola, "PelajeClaro", punta_cola)
    return P


# ---------------------------------------------------------------- construcción

def rematar(pj):
    """Pasa malla y huesos del espacio de medida al del juego (ver arriba) y devuelve los índices de cada parte."""
    for v in pj.bm.verts:
        v.co = T(v.co)
    pj.huesos = {n: (tuple(T(h)), tuple(T(t)), padre) for n, (h, t, padre) in pj.huesos.items()}
    pj.bm.verts.index_update()
    return {p_.nombre: [v.index for v in p_.verts if v.is_valid] for p_ in pj.partes}


def pesos_cadena(pj, malla, indices, cadena, ancho=0.5):
    """Pesos suaves para una cadena de huesos seguidos (cola, brazo, pierna, columna): cada vértice toma el hueso a cuya
    altura cae y, cerca de cada articulación (una fracción `ancho` del hueso), se funde con el vecino. Los de la base
    mezclan los dos más cercanos con una caída brusca, y al posar la cola o inclinar la columna salen quiebros."""
    segs = [(Vector(pj.huesos[h][0]), Vector(pj.huesos[h][1])) for h in cadena]
    grupos = {h: malla.vertex_groups[h] for h in cadena}
    todos = list(malla.vertex_groups)
    for i in indices:
        co = malla.data.vertices[i].co
        mejor, tm, dm = 0, 0.0, 1e9
        for k, (a, b) in enumerate(segs):
            ab = b - a
            t = (co - a).dot(ab) / ab.length_squared
            tc = max(0.0, min(1.0, t))
            d = (a + ab * tc - co).length
            if d < dm:
                mejor, tm, dm = k, tc, d
        w = {cadena[mejor]: 1.0}
        if tm < ancho and mejor > 0:
            f = 0.5 + 0.5 * suave(0.0, 1.0, tm / ancho)
            w = {cadena[mejor]: f, cadena[mejor - 1]: 1.0 - f}
        elif tm > 1.0 - ancho and mejor < len(cadena) - 1:
            f = 0.5 + 0.5 * suave(0.0, 1.0, (1.0 - tm) / ancho)
            w = {cadena[mejor]: f, cadena[mejor + 1]: 1.0 - f}
        for g in todos:
            g.remove([i])
        for h, x in w.items():
            if x > 1e-4:
                grupos[h].add([i], x, "REPLACE")


pj = Personaje("Gato", HUESOS, MATERIALES)
if QUE == "maniqui":
    maniqui(pj)
else:
    PARTES = detallado(pj)
INDICES = rematar(pj)
rig, malla = pj.construir()
for nombre_, cadena_, ancho_ in [("Cola", ["Tail1", "Tail2", "Tail3", "Tail4", "Tail5"], 0.5),
                                 ("Torso", ["Hips", "Spine", "Spine1", "Neck"], 0.5),
                                 ("Babero", ["Hips", "Spine", "Spine1", "Neck"], 0.5),      # igual que el torso que tiene debajo
                                 ("BrazoLeft", ["LeftShoulder", "LeftArm", "LeftForeArm"], 0.5),
                                 ("BrazoRight", ["RightShoulder", "RightArm", "RightForeArm"], 0.5),
                                 ("PiernaLeft", ["LeftUpLeg", "LeftLeg"], 0.35), ("PiernaRight", ["RightUpLeg", "RightLeg"], 0.35)]:
    if nombre_ in INDICES:
        pesos_cadena(pj, malla, INDICES[nombre_], cadena_, ancho_)

# ---------------------------------------------------------------- accesorios (módulo de otro autor: aquí solo se montan)


def atraviesa(objs, cuerpo, tolerancia=0.003):
    """Cuántos vértices de cada accesorio quedan metidos en el cuerpo más de `tolerancia`, con la pose que haya puesta."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev_ = cuerpo.evaluated_get(dg)
    me = ev_.to_mesh()
    arbol = BVHTree.FromPolygons([cuerpo.matrix_world @ v.co for v in me.vertices], [list(p_.vertices) for p_ in me.polygons])
    ev_.to_mesh_clear()
    out = {}
    for o in objs:
        eo = o.evaluated_get(dg)
        mo = eo.to_mesh()
        n, hondo = 0, 0.0
        for v in mo.vertices:
            p_ = o.matrix_world @ v.co
            loc, nrm, _i, _d = arbol.find_nearest(p_)
            if loc is None:
                continue
            dentro = -(p_ - loc).dot(nrm)
            if dentro > tolerancia:
                n += 1
                hondo = max(hondo, dentro)
        out[o.name] = (n, len(mo.vertices), hondo)
        eo.to_mesh_clear()
    return out


ACCESORIOS, acc = {}, None
if QUE != "maniqui" and not os.environ.get("GATO_SIN_ACCESORIOS"):
    try:
        import gato_accesorios as acc
        _m = acc.cargar_medidas()
        ACCESORIOS = acc.accesorios(_m, acc.Cuerpo([malla]))
        acc.montar(rig, list(ACCESORIOS.values()), acc.huesos_accesorios(_m))
        for nombre_, (n_, tot_, hondo_) in atraviesa(ACCESORIOS.values(), malla).items():
            print(f"[accesorios] {nombre_}: {n_} de {tot_} vértices dentro del cuerpo (hasta {hondo_ * 1000:.1f} mm) en reposo")
    except Exception as e_:           # sin el módulo (o si falla), el cuerpo se entrega igual
        import traceback
        traceback.print_exc()
        print(f"[aviso] accesorios sin montar: {e_}")
        ACCESORIOS = {}

# ---------------------------------------------------------------- cámara y pose de la ilustración

# Cámara en perspectiva ajustada a la ilustración: giro alrededor del gato (negativo = desde su derecha), elevación,
# distancia, punto mirado y focal en píxeles de la referencia. Horizontal y a la altura del vientre: ve los pies algo
# desde arriba y la cabeza algo desde abajo, como la ilustración.
CAM_REF = {"giro": -22.0, "elevacion": 3.0, "distancia": 3.5, "objetivo": (-0.0165, 0.0, 0.400), "focal_px": 4970.0}

# Pose de la ilustración, de la raíz a las puntas. Cada hueso lleva giros en grados sobre los ejes del armature (como
# los clips), ("cam", (derecha, arriba, hacia la cámara)[, giro propio]): la dirección a la que apunta el hueso vista
# desde la cámara de la referencia, o ("px", (u, v), "lejos" | "cerca"[, giro propio]): el píxel de la ilustración donde
# cae la punta del hueso. Así se mide en la imagen. Con "plano" detrás, el hueso gira sobre sí mismo hasta quedar derecho
# (las plantas de los pies, que al inclinar la pierna se ladean).
POSE_REF = [
    ("Spine", {"Y": 1.5}), ("Spine1", {"Y": 1.5}), ("Head", {"X": 1.5, "Y": -10.0, "Z": 5.0}), ("Oreja.L", {"Y": 5.0}),
("RightArm", ("cam", (-0.58, -0.56, 0.59))), ("RightForeArm", ("cam", (0.86, 0.30, 0.40))),
    ("RightHand", ("cam", (0.92, -0.32, 0.22), 15.0)),
    ("LeftArm", ("cam", (0.30, -0.95, 0.10))), ("LeftForeArm", ("cam", (0.52, -0.84, 0.15))),
    ("LeftHand", ("cam", (0.30, -0.94, 0.15))),
    ("RightUpLeg", ("cam", (-0.33, -0.92, 0.20))), ("RightLeg", ("cam", (-0.14, -0.98, 0.15))),
    ("RightFoot", ("cam", (-0.10, -0.41, 0.90), "plano")), ("RightToeBase", ("cam", (-0.10, 0.0, 1.0), "plano")),
    ("LeftUpLeg", ("cam", (-0.26, -0.93, -0.26))), ("LeftLeg", ("cam", (0.12, -0.97, -0.20))),
    ("LeftFoot", ("cam", (0.80, -0.40, 0.45), "plano")), ("LeftToeBase", ("cam", (0.87, 0.0, 0.49), "plano")),
    ("Tail1", ("px", (482, 998), "lejos")), ("Tail2", ("px", (366, 1043), "lejos")),
    ("Tail3", ("px", (268, 1046), "cerca")), ("Tail4", ("px", (190, 998), "cerca")),
    ("Tail5", ("px", (196, 952), "cerca")),
]

# Puntos de control: (nombre, píxel de la ilustración, hueso, punto en reposo).
PUNTOS_REF = [
    ("ojo_R", (587, 320), "Head", (-0.082, -0.095, 0.641)),
    ("ojo_L", (797, 293), "Head", (0.082, -0.095, 0.641)),
    ("nariz", (739, 352), "Head", (0.0, -0.155, 0.609)),
    ("barbilla", (700, 478), "Head", (0.0, -0.085, 0.518)),
    ("coronilla", (628, 150), "Head", (0.0, -0.02, 0.750)),
    ("oreja_R", (377, 44), "Oreja.R", (-0.1745, -0.012, 0.840)),
    ("oreja_L", (835, 9), "Oreja.L", (0.1745, -0.012, 0.840)),
    ("pie_R", (468, 1218), "RightToeBase", (-0.078, -0.085, 0.002)),
    ("pie_L", (800, 1195), "LeftToeBase", (0.078, -0.085, 0.002)),
    ("entrepierna", (640, 1003), "Hips", (0.0, -0.03, 0.150)),
    ("codo_R", (462, 680), "RightForeArm", tuple(M["codo"][i] * (-1 if i == 0 else 1) for i in range(3))),
    ("puno_R", (605, 655), "RightHand", (-0.139, -0.010, 0.236)),
    ("mano_L", (865, 860), "LeftHand", (0.139, -0.010, 0.236)),
    ("cola", (190, 925), "Tail5", tuple(M["cola"][5])),
    ("pelvis", (632, 945), "Hips", (0.0, 0.0, 0.190)),
    ("cuello", (655, 498), "Head", (0.0, 0.0, 0.505)),
] + [(f"moflete{i}_R", px_, "Head", (-MOFLETE[-1][i][1][0], MOFLETE[-1][i][1][1], MOFLETE[-1][i][1][2]))
     for i, px_ in enumerate(((358, 338), (338, 387), (388, 461), (438, 481)))] + [
    (f"moflete{i}_L", px_, "Head", MOFLETE[1][i][1]) for i, px_ in ((1, (922, 337)), (2, (902, 412)), (3, (865, 437)))] + [
]


def ejes_camara(cam=None):
    """(derecha, arriba, hacia la cámara) de la cámara de la referencia, en coordenadas del mundo."""
    cam = CAM_REF if cam is None else cam
    g, e = math.radians(cam["giro"]), math.radians(cam["elevacion"])
    hacia = Vector((math.sin(g) * math.cos(e), -math.cos(g) * math.cos(e), math.sin(e)))
    der = Vector((math.cos(g), math.sin(g), 0.0))
    return der, hacia.cross(der), hacia


# Recortes a 2× de la comparación: (nombre, x, y, ancho, alto) en píxeles de la ilustración.
RECORTES = [("cara", 480, 180, 420, 310), ("orejas", 330, 0, 580, 330), ("mano_pecho", 420, 570, 280, 180),
            ("mano_caida", 760, 720, 190, 220), ("pies", 380, 1030, 500, 220), ("cola", 100, 850, 380, 280),
            ("pecho", 520, 580, 340, 440)]


def poner_pose(rig, pose):
    """Pone una pose: lista ordenada [(hueso, giros)] (o dict de giros, como los clips)."""
    reposo_rig(rig)
    der, arr, hacia = ejes_camara()
    for hueso, giros in (pose.items() if isinstance(pose, dict) else pose):
        if hueso == "loc":
            h = rig.pose.bones["Hips"]
            h.location = h.bone.matrix_local.to_quaternion().inverted() @ Vector(giros)
        elif isinstance(giros, dict):
            b = rig.pose.bones[hueso]
            b.rotation_quaternion = base._giro_local(b, giros)
        else:
            b = rig.pose.bones[hueso]
            b.rotation_quaternion = Quaternion()
            bpy.context.view_layer.update()
            if giros[0] == "px":
                # La punta del hueso cae en ese píxel de la ilustración: de los dos puntos del rayo que quedan a un hueso
                # de distancia de la articulación, el de detrás («lejos») o el de delante («cerca»).
                C = T(CAM_REF["objetivo"]) + hacia * CAM_REF["distancia"] * ESCALA
                dr = ((der * (giros[1][0] - REF_W / 2) + arr * (REF_H / 2 - giros[1][1])) / CAM_REF["focal_px"] - hacia).normalized()
                o = C - b.matrix.translation
                bq, cq = dr.dot(o), o.length_squared - b.bone.length ** 2
                disc = max(0.0, bq * bq - cq)
                t = -bq + (math.sqrt(disc) if giros[2] == "lejos" else -math.sqrt(disc))
                d = (C + dr * t) - b.matrix.translation
                giros = (giros[0], None) + tuple(giros[3:])
            else:
                d = der * giros[1][0] + arr * giros[1][1] + hacia * giros[1][2]
            m0 = b.matrix.to_3x3()
            q = (m0 @ Vector((0, 1, 0))).rotation_difference(d.normalized())
            q0 = m0.to_quaternion()
            b.rotation_quaternion = q0.inverted() @ q @ q0
            for extra in giros[2:]:
                if extra == "plano":
                    # Gira el hueso sobre sí mismo hasta que lo que en reposo mira arriba vuelva a mirar arriba (plantas).
                    bpy.context.view_layer.update()
                    r_ = (b.matrix @ b.bone.matrix_local.inverted()).to_3x3()
                    eje = (b.matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
                    ahora = r_ @ Vector((0, 0, 1))
                    ahora = (ahora - eje * ahora.dot(eje)).normalized()
                    meta = Vector((0, 0, 1)) - eje * eje.z
                    if meta.length > 1e-4:
                        meta.normalize()
                        ang = math.atan2(eje.dot(ahora.cross(meta)), ahora.dot(meta))
                        b.rotation_quaternion = b.rotation_quaternion @ Quaternion((0, 1, 0), ang)
                else:
                    b.rotation_quaternion = b.rotation_quaternion @ Quaternion((0, 1, 0), math.radians(extra))
        bpy.context.view_layer.update()


def camara_ref(estudio, cam=None, escala=1):
    """Coloca la cámara en perspectiva de la ilustración y deja la escena lista para renderizar a su tamaño."""
    cam = CAM_REF if cam is None else cam
    sc = bpy.context.scene
    if "VistaRef" in bpy.data.objects:
        ob = bpy.data.objects["VistaRef"]
    else:
        cd = bpy.data.cameras.new("VistaRef")
        ob = bpy.data.objects.new("VistaRef", cd)
        estudio.coleccion.objects.link(ob)
    ob.data.type = "PERSP"
    ob.data.sensor_fit = "HORIZONTAL"
    ob.data.sensor_width = 36.0
    ob.data.lens = cam["focal_px"] / REF_W * 36.0
    ob.data.clip_start, ob.data.clip_end = 0.1, 100.0
    g, e = math.radians(cam["giro"]), math.radians(cam["elevacion"])
    hacia_cam = Vector((math.sin(g) * math.cos(e), -math.cos(g) * math.cos(e), math.sin(e)))
    ob.location = T(cam["objetivo"]) + hacia_cam * cam["distancia"] * ESCALA
    ob.rotation_euler = (math.pi / 2 - e, 0.0, g)
    sc.camera = ob
    sc.render.resolution_x, sc.render.resolution_y = REF_W * escala, REF_H * escala
    sc.render.resolution_percentage = 100
    for lo, b in zip(estudio.luces, ((52, 0, -28), (70, 0, 140))):
        lo.rotation_euler = (math.radians(b[0]), 0, math.radians(b[2]) + g)
    bpy.context.view_layer.update()
    return ob


def proyectar(cam, puntos):
    """Píxeles de la ilustración (x, y desde arriba) de unos puntos del mundo, con la cámara `cam` (dict)."""
    g, e = math.radians(cam["giro"]), math.radians(cam["elevacion"])
    hacia = Vector((math.sin(g) * math.cos(e), -math.cos(g) * math.cos(e), math.sin(e)))
    C = T(cam["objetivo"]) + hacia * cam["distancia"] * ESCALA
    der = Vector((math.cos(g), math.sin(g), 0.0))
    arr = hacia.cross(der)
    out = []
    for p in puntos:
        d = Vector(p) - C
        z = -d.dot(hacia)
        out.append((REF_W / 2 + cam["focal_px"] * d.dot(der) / z, REF_H / 2 - cam["focal_px"] * d.dot(arr) / z))
    return out


def punto_posado(rig, hueso, p):
    """Dónde queda, con la pose puesta, un punto dado en reposo y en el espacio de medida."""
    b = rig.pose.bones[hueso]
    return rig.matrix_world @ (b.matrix @ b.bone.matrix_local.inverted() @ T(p))


def render_ref(estudio, salida, escala=1):
    camara_ref(estudio, escala=escala)
    bpy.context.scene.render.filepath = salida
    bpy.ops.render.render(write_still=True)
    return salida


def comparar_ref(estudio, rig, carpeta, prefijo="cmp_Gato", recortes=(), fondo=(120, 112, 128)):
    """Posa el modelo como en la ilustración y saca: el contorno superpuesto, el lado a lado entero y recortes a 2×."""
    os.makedirs(carpeta, exist_ok=True)
    poner_pose(rig, POSE_REF)
    if acc is not None and hasattr(acc, "colgar_campanita") and "Campanita" in rig.pose.bones:
        acc.colgar_campanita(rig)
    tmp = os.path.join(carpeta, "_ref_x1.png")
    render_ref(estudio, tmp, 1)
    r = base._leer(tmp)
    ref = base._leer(REF_PNG)[:, :, :3]
    alfa = r[:, :, 3]
    m = alfa > 0.5
    borde = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    borde = borde | np.roll(borde, 1, 0) | np.roll(borde, 1, 1)
    sup = ref.copy()
    sup[borde] = (0.0, 0.95, 1.0)
    for nombre, px, hueso, p in PUNTOS_REF:
        u, v = proyectar(CAM_REF, [punto_posado(rig, hueso, p)])[0]
        print(f"[puntos] {nombre:<12} ref {px[0]:5.0f},{px[1]:5.0f}  modelo {u:6.0f},{v:6.0f}  ({u - px[0]:+4.0f},{v - px[1]:+4.0f})")
        for (cx, cy, col) in ((px[0], px[1], (1.0, 1.0, 0.0)), (u, v, (1.0, 0.0, 1.0))):
            x0, y0 = int(round(cx)), int(round(cy))
            sup[max(0, y0 - 4):y0 + 5, max(0, x0 - 1):x0 + 2] = col
            sup[max(0, y0 - 1):y0 + 2, max(0, x0 - 4):x0 + 5] = col
    base._guardar(sup, os.path.join(carpeta, f"{prefijo}_contorno.jpg"))
    lado = base._sobre_fondo(r, fondo)
    base._guardar(np.concatenate([ref, np.ones((REF_H, 8, 3), dtype=np.float32) * 0.1, lado], axis=1),
                  os.path.join(carpeta, f"{prefijo}.jpg"))
    if recortes:
        tmp2 = os.path.join(carpeta, "_ref_x2.png")
        render_ref(estudio, tmp2, 2)
        r2 = base._sobre_fondo(base._leer(tmp2), fondo)
        for nombre, x, y, w, h in recortes:
            a = _ampliar(ref[y:y + h, x:x + w], 2)
            b = r2[2 * y:2 * (y + h), 2 * x:2 * (x + w)]
            base._guardar(np.concatenate([a, np.ones((2 * h, 6, 3), dtype=np.float32) * 0.1, b], axis=1),
                          os.path.join(carpeta, f"{prefijo}_{nombre}.jpg"))
        os.remove(tmp2)
    # La silueta del render, para medirla contra la de la ilustración.
    if os.environ.get("GATO_SILUETA"):
        base._guardar(np.repeat(m[:, :, None].astype(np.float32), 3, axis=2), os.environ["GATO_SILUETA"], "PNG")
    os.remove(tmp)
    reposo_rig(rig)


def sonda(rig, malla, puntos):
    """Pasa píxeles de la ilustración a puntos del modelo en reposo: con el modelo posado (POSE_REF), lanza desde la cámara
    de la referencia un rayo por cada píxel y deshace la pose del hueso que mueve la cara tocada. Para la cabeza (rígida)
    da de frente (x, z) directamente: así se miden ojos, hocico, cejas y manchas sobre el propio modelo.
    `puntos` = {nombre: [(u, v), ...]}. Imprime `[sonda] nombre hueso [(x, y, z), ...]`, en el espacio de medida."""
    poner_pose(rig, POSE_REF)
    der, arr, hacia = ejes_camara()
    C = T(CAM_REF["objetivo"]) + hacia * CAM_REF["distancia"] * ESCALA
    dg = bpy.context.evaluated_depsgraph_get()
    ev_ = malla.evaluated_get(dg)
    inv = malla.matrix_world.inverted()
    grupos = {g.index: g.name for g in malla.vertex_groups}
    out = {}
    for nombre, pxs in puntos.items():
        fila, huesos_ = [], set()
        if nombre.startswith("plano:"):
            # «plano:<hueso>:<y>:<nombre>»: corta el rayo con el plano y = cte del hueso en reposo (lo que es silueta y no
            # superficie: orejas, mechones, picos).
            _p, hueso, y0, _n = nombre.split(":")
            b = rig.pose.bones[hueso]
            mi = (b.matrix @ b.bone.matrix_local.inverted()).inverted()
            c0 = Tinv(mi @ C)
            for (u, v) in pxs:
                d = mi.to_3x3() @ ((der * (u - REF_W / 2) + arr * (REF_H / 2 - v)) / CAM_REF["focal_px"] - hacia)
                t = (float(y0) - c0.y) / d.y
                q = c0 + d * t
                fila.append((round(q.x, 4), round(q.y, 4), round(q.z, 4)))
            out[nombre] = fila
            print(f"[sonda] {nombre} ['{hueso}'] {fila}")
            continue
        for (u, v) in pxs:
            d = (der * (u - REF_W / 2) + arr * (REF_H / 2 - v)) / CAM_REF["focal_px"] - hacia
            ok, loc, _n, cara = ev_.ray_cast(inv @ C, (inv.to_3x3() @ d).normalized())
            if not ok:
                fila.append(None)
                continue
            vi = malla.data.polygons[cara].vertices[0]
            g = max(malla.data.vertices[vi].groups, key=lambda x: x.weight)
            b = rig.pose.bones[grupos[g.group]]
            p = Tinv((b.matrix @ b.bone.matrix_local.inverted()).inverted() @ (malla.matrix_world @ loc))
            fila.append((round(p.x, 4), round(p.y, 4), round(p.z, 4)))
            huesos_.add(b.name)
        out[nombre] = fila
        print(f"[sonda] {nombre} {sorted(huesos_)} {fila}")
    reposo_rig(rig)
    return out


def vistas_reposo(estudio, rig, carpeta, px_por_m=900.0):
    """Frente, perfil, espalda y tres cuartos en reposo (ortográficas), sueltas y en una tira."""
    os.makedirs(carpeta, exist_ok=True)
    reposo_rig(rig)
    bpy.context.scene.camera = estudio.cam
    rutas = []
    for nombre, giro in (("frente", 0.0), ("tresc", -40.0), ("perfil", -90.0), ("espalda", 180.0)):
        ruta = os.path.join(carpeta, f"gato_{nombre}.png")
        estudio.vista(ruta, 760, 860, px_por_m, suelo_px=820, giro=giro, elevacion=0.0,
                      centro=(0.0, 0.13) if nombre == "perfil" else (0.0, 0.0))
        rutas.append(ruta)
    tira(rutas, os.path.join(carpeta, "reposo_gato.jpg"), fondo=(120, 112, 128))
    return rutas


def escribir_medidas(ruta_json, blend_maniqui):
    """`medidas.json`: lo que necesita el módulo de accesorios (metros; el gato mira a −Y, su izquierda es +X, z arriba)."""
    def J(p):
        return [round(c, 4) for c in T(p)]

    def lados(p):
        q = J(p)
        return {"izquierdo": q, "derecho": [-q[0], q[1], q[2]]}
    E = ESCALA
    datos = {
        "unidades": "metros",
        "ejes": "Blender: +Z arriba; el gato mira a -Y; su izquierda es +X; origen en el suelo entre los pies",
        "pose": "reposo (brazos caídos algo abiertos, piernas rectas); la pose de la ilustración se pone con los huesos",
        "alto_total": J((0, 0, M["alto_orejas"]))[2], "coronilla": J((0, 0, M["coronilla"]))[2], "copete": J((0, 0, 0.792))[2],
        "ojos_z": J((0, 0, M["ojos_z"]))[2],
        "cabeza": {"centro": J(M["cabeza"]["centro"]), "radios_xyz": [round(r * E, 4) for r in M["cabeza"]["radios"]],
                   "barbilla_z": J((0, 0, 0.514))[2],
                   "nota": "elipsoide sin mofletes ni hocico; los mechones de los mofletes llegan a x = ±0.24 entre z 0.53 y 0.66 "
                           "y el hocico a y = -0.155 (nariz en z 0.607)"},
        "cuello": {"centro": J(M["cuello"]["centro"]), "radio": round(M["cuello"]["radio"] * E, 4), "eje": M["cuello"]["eje"],
                   "z_desde": J((0, 0, M["cuello"]["z0"]))[2], "z_hasta": J((0, 0, M["cuello"]["z1"]))[2],
                   "nota": "el cuello casi no existe: entre los hombros y la barbilla solo cabe la bufanda"},
        "pecho": {"centro": J(M["pecho"]["centro"]), "radio_x": round(M["pecho"]["radios"][0] * E, 4),
                  "radio_y": round(M["pecho"]["radios"][1] * E, 4)},
        "vientre": {"centro": J(M["vientre"]["centro"]), "radio_x": round(M["vientre"]["radios"][0] * E, 4),
                    "radio_y": round(M["vientre"]["radios"][1] * E, 4)},
        "torso_secciones": {"formato": "[z, centro_x, centro_y, radio_x, radio_y] de abajo arriba; sección elíptica",
                            "secciones": [[round((t[0] - SUELO_TABLA) * E, 4)] + [round(c * E, 4) for c in t[1:]] for t in TORSO]},
        "hombros": lados(M["hombro"]), "codos": lados(M["codo"]), "munecas": lados(M["muneca"]),
        "radio_brazo": round(M["radio_brazo"] * 1.1 * E, 4),
        "caderas": lados(M["cadera"]), "radio_muslo": 0.058,
        "cola_raiz": J(M["cola"][0]), "radio_cola": round(M["radio_cola"] * E, 4),
        "correa": {
            "recorrido": "del hombro IZQUIERDO del gato (+X) cruza el pecho hasta la cadera DERECHA (-X) y vuelve por la espalda",
            "hombro_izquierdo": [0.058, -0.020, 0.445], "pecho": [0.012, -0.083, 0.407], "vientre": [-0.044, -0.092, 0.345],
            "cadera_derecha": [-0.092, -0.069, 0.295], "espalda": [0.0, 0.092, 0.360], "ancho": 0.023,
            "nota": "puntos sobre la superficie del maniquí, medidos en la ilustración; apóyala con un rayo sobre el cuerpo"},
        "bolso": {"centro": [-0.157, -0.070, 0.262], "ancho": 0.152, "alto": 0.150, "fondo": 0.055,
                  "normal_cara": [-0.45, -0.89, 0.0],
                  "nota": "cuelga delante de la cadera derecha; la esquina de arriba por donde entra la correa está en (-0.092, -0.070, 0.297)"},
        "campanita": {"centro": [0.0, -0.105, 0.478], "diametro": 0.050,
                      "nota": "delante del cuello, bajo la barbilla, sobre la bufanda; en la ilustración cuelga 0.03 por debajo del borde de la barbilla"},
        "bufanda": {"z_desde": 0.431, "z_hasta": 0.523, "ancho_total_x": 0.295,
                    "nota": "vuelta gruesa que tapa cuello y hombros (más ancha que el pecho); el cabo sale por detrás del hombro derecho (-X) y cuelga 0.25 m"},
        "huesos": {"cadera": "Hips", "columna": "Spine", "pecho": "Spine1", "cuello": "Neck", "cabeza": "Head",
                   "hombro_izquierdo": "LeftShoulder", "hombro_derecho": "RightShoulder",
                   "posiciones": {n: {"cabeza": J(h), "cola": J(t), "padre": p} for n, (h, t, p) in HUESOS.items()}},
        "referencia": {"imagen": "Art/Gato/conceptos/gato-protagonista-chibi-v2.png", "px_por_m": round(1420 / ESCALA, 1), "fila_suelo": 1212,
                       "camara": {"giro": CAM_REF["giro"], "elevacion": CAM_REF["elevacion"],
                                  "distancia": round(CAM_REF["distancia"] * ESCALA, 4),
                                  "objetivo": [round(c, 4) for c in T(CAM_REF["objetivo"])], "focal_px": CAM_REF["focal_px"]},
                       "pose": [[h, (list(v) if isinstance(v, tuple) else v)] for h, v in POSE_REF],
                       "nota_pose": "giros en grados sobre los ejes del armature, [\"cam\", [derecha, arriba, hacia la cámara], giro propio] "
                                    "o [\"px\", [u, v], \"lejos\"|\"cerca\"]: ver poner_pose en personaje_gato.py"},
        "blend_maniqui": os.path.relpath(blend_maniqui, RAIZ),
    }
    with open(ruta_json, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1, default=lambda o: list(o))
    print(f"[medidas] {ruta_json}")


# ---------------------------------------------------------------- estudio, guardar y vistas

estudio = Estudio(luz=1.45)
bpy.data.worlds["Estudio"].node_tree.nodes["Background"].inputs["Strength"].default_value = 0.92
ev = bpy.context.scene.eevee
ev.use_raytracing = True
ev.use_fast_gi = True
ev.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
ev.fast_gi_distance = 0.12
for m_ in malla.data.materials:
    m_.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.08
for lo_ in estudio.luces:        # sombras blandas: con la malla gruesa del cuerpo, la sombra propia sale a facetas
    for attr_, val_ in (("use_shadow_jitter", True), ("shadow_jitter_overblur", 20.0), ("shadow_filter_radius", 3.0)):
        if hasattr(lo_.data, attr_):
            setattr(lo_.data, attr_, val_)

def prueba_pesos(rig, malla, pose, nombre):
    """Con la pose puesta: vértices sin peso y aristas que se estiran o encogen de más respecto al reposo."""
    reposo_rig(rig)
    me = malla.data
    sin_peso = sum(1 for v in me.vertices if not v.groups)
    dg = bpy.context.evaluated_depsgraph_get()
    r0 = [v.co.copy() for v in malla.evaluated_get(dg).to_mesh().vertices]
    poner_pose(rig, pose)
    dg = bpy.context.evaluated_depsgraph_get()
    r1 = [v.co.copy() for v in malla.evaluated_get(dg).to_mesh().vertices]
    peor, mal, donde = 1.0, 0, {}
    nombres = {g.index: g.name for g in malla.vertex_groups}
    for e in me.edges:
        a_, b_ = e.vertices
        l0 = (r0[a_] - r0[b_]).length
        if l0 < 0.002:
            continue
        k = (r1[a_] - r1[b_]).length / l0
        if k > 2.0 or k < 0.5:
            mal += 1
            h_ = nombres[max(me.vertices[a_].groups, key=lambda g: g.weight).group]
            donde[h_] = donde.get(h_, 0) + 1
        peor = max(peor, k, 1.0 / max(k, 1e-6))
    print(f"[pesos] {nombre}: {len(me.vertices)} vértices, {sin_peso} sin peso; {mal} de {len(me.edges)} aristas cambian de largo "
          f"más del doble (la peor, ×{peor:.2f}){' en ' + str(donde) if donde else ''}")
    reposo_rig(rig)


POSE_EXTREMA = {"LeftArm": {"Y": -95}, "RightArm": {"X": -80}, "RightForeArm": {"X": -70}, "LeftUpLeg": {"X": -60}, "LeftLeg": {"X": 70},
                "Head": {"Z": 30, "X": 10}, "Spine": {"X": 15, "Z": -10}, "Tail1": {"Z": 35}, "Tail2": {"X": 25}, "Tail4": {"X": -30},
                "Oreja.L": {"X": -30}, "Oreja.R": {"Y": -25}}

# Los accesorios se unen a la malla del gato: un solo objeto con todos los materiales, como el Gato.fbx del juego.
TRIS_CUERPO = sum(len(p_.vertices) - 2 for p_ in malla.data.polygons)
if ACCESORIOS:
    poner_pose(rig, POSE_REF)
    if hasattr(acc, "colgar_campanita"):
        acc.colgar_campanita(rig)
    for nombre_, (n_, tot_, hondo_) in atraviesa(ACCESORIOS.values(), malla).items():
        print(f"[accesorios] {nombre_}: {n_} de {tot_} vértices dentro del cuerpo (hasta {hondo_ * 1000:.1f} mm) con la pose")
    reposo_rig(rig)
    bpy.ops.object.select_all(action="DESELECT")
    for o_ in ACCESORIOS.values():
        for md_ in list(o_.modifiers):
            o_.modifiers.remove(md_)
        o_.select_set(True)
    malla.select_set(True)
    bpy.context.view_layer.objects.active = malla
    bpy.ops.object.join()
    ACCESORIOS_UNIDOS, ACCESORIOS = True, {}
    for m_ in malla.data.materials:
        m_.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.08
else:
    ACCESORIOS_UNIDOS = False
TRIS = sum(len(p_.vertices) - 2 for p_ in malla.data.polygons)
print(f"[personaje] total {TRIS} triángulos (cuerpo {TRIS_CUERPO}, accesorios {TRIS - TRIS_CUERPO}), {len(malla.data.materials)} materiales, "
      f"{len(rig.data.bones)} huesos")

if os.environ.get("GATO_SONDA"):
    with open(os.environ["GATO_SONDA"], encoding="utf-8") as f_:
        sonda(rig, malla, json.load(f_))
if QUE == "maniqui":
    comparar_ref(estudio, rig, VISTAS)
    os.makedirs(CARPETA, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(CARPETA, "gato_maniqui.blend"))
    escribir_medidas(os.path.join(CARPETA, "medidas.json"), os.path.join(CARPETA, "gato_maniqui.blend"))
else:
    if QUE in ("todo", "nada"):
        # La pose de la ilustración queda en el .blend como acción de un fotograma (no sale en el FBX).
        poner_pose(rig, POSE_REF)
        if acc is not None and ACCESORIOS_UNIDOS and hasattr(acc, "colgar_campanita"):
            acc.colgar_campanita(rig)
        act_ = bpy.data.actions.new("PoseReferencia")
        act_.use_fake_user = True
        rig.animation_data_create()
        rig.animation_data.action = act_
        for b_ in rig.pose.bones:
            b_.keyframe_insert("rotation_quaternion", frame=0, group=b_.name)
            b_.keyframe_insert("location", frame=0, group=b_.name)
        reposo_rig(rig)
        camara_ref(estudio)
        os.makedirs(os.path.dirname(os.path.abspath(BLEND)), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND))
        exportar_fbx(rig, malla, os.path.abspath(FBX), animaciones=False)
    if QUE in ("todo", "ref"):
        comparar_ref(estudio, rig, VISTAS, recortes=RECORTES if (QUE == "todo" or os.environ.get("GATO_RECORTES")) else ())
    if QUE == "todo" or os.environ.get("GATO_REPOSO"):
        vistas_reposo(estudio, rig, VISTAS)
    if QUE == "todo":
        prueba_pesos(rig, malla, POSE_REF, "pose de la ilustración")
        prueba_pesos(rig, malla, POSE_EXTREMA, "pose extrema")
        bpy.context.scene.camera = estudio.cam
        extremo = accion(rig, "_Extremo", 1, {0: POSE_EXTREMA}, False)
        hoja_de_poses(estudio, rig, [(extremo, 0, 0.0), (extremo, 0, -90.0), (extremo, 0, 160.0)], os.path.join(VISTAS, "pesos_extremos.jpg"),
                      px_por_m=520, alto=600, ancho=460)
        bpy.data.actions.remove(extremo)
        comprobar_fbx(os.path.abspath(FBX))
