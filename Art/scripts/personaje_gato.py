"""El gato protagonista (El bosque de los olvidados, H8), modelado de nuevo para que sea igual a su ilustración.

Referencia: Art/Gato/conceptos/gato-protagonista-chibi-v2.png (1217 × 1293; la v3 es el mismo diseño pixelado).
Base común: Art/scripts/personaje_base.py y personaje_detalles.py (receta en Art/Personajes/LEEME.md).
Accesorios (bufanda, campanita, bolso y correa): Art/scripts/gato_accesorios.py, de otro autor; aquí solo se montan y se
unen a la malla. Si ese módulo falta o falla, el gato sale sin ellos (`[aviso]`).

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_gato.py -- \
        Art/Personajes/gato/gato_v3.blend Art/Personajes/fbx/Gato.fbx Art/Personajes/gato/vistas [todo|ref|nada|maniqui]

`ref` saca solo las comparaciones con la ilustración (cámara y pose de la referencia; unos 15 s, para iterar); `todo`
guarda .blend y FBX y añade los recortes a 2×, las vistas en reposo, los primeros planos, la vista a tamaño de juego y la
prueba de pesos; `nada`, solo .blend y FBX; `maniqui` escribe el maniquí de volúmenes y las medidas (`gato_maniqui.blend`,
`medidas.json`) para el módulo de accesorios. Para iterar, saca todo a una carpeta temporal (los tres primeros argumentos).
Variables de entorno: `GATO_SIN_ACCESORIOS=1` (solo el cuerpo), `GATO_RECORTES=1`, `GATO_REPOSO=1`, `GATO_JUEGO=1` y
`GATO_DETALLE=1` (o `mano,pie,cola,cabeza`) con `ref`; `GATO_SONDA=<json>` (píxeles de la ilustración → puntos del modelo, ver
`sonda`); `GATO_SILUETA=<png>` (silueta del render); `GATO_SOLO=manos` (solo antebrazos y manos, para mirarlas sueltas);
`GATO_LUZ=clave,relleno,mundo`; `GATO_DEPURA=1` (orientación de manos y altura de pies en la pose);
`GATO_DEBUG_PESOS=<pieza>` (lista las aristas que fallan la prueba de pesos); `GATO_ORBITA=<hueso>[:px/m]` (primeros planos
de un hueso CON la pose, desde ocho lados: `orbita_<hueso>.jpg`) y, para probar la pose sin editar el guion, `GATO_CAM`,
`GATO_CABEZA`, `GATO_BRAZO_R/L`, `GATO_MANO_R/L`, `GATO_PISA`, `GATO_HUNDE`, `GATO_POLO` y `GATO_COLA` (ver `POSE_REF`).
El FBX sale sin clips: las animaciones del juego (Art/scripts/gato_animaciones.py) se regeneran aparte sobre este esqueleto.

La ilustración no es una hoja de vistas: es una sola vista en perspectiva, de tres cuartos, con el gato posando. Por eso
la comparación no usa las vistas ortográficas de la base: el modelo se posa con el esqueleto (`POSE_REF`) y se mira desde
una cámara ajustada a la ilustración (`CAM_REF`). Lo que se mide en la imagen se pasa al modelo con `sonda` (rayo desde esa
cámara sobre el modelo posado, deshaciendo la pose) y lo que es silueta, con la sonda por plano.

Lo que se leyó en la ilustración (y decide la pose): la cámara mira al gato desde su derecha (22°), casi horizontal y a la
altura del vientre; el torso va casi vertical; la pierna derecha se abre 19° y el pie apunta a la cámara; la izquierda
queda algo atrás con el pie girado hacia fuera; la cabeza gira 5° más que el cuerpo y se ladea 10° hacia su derecha; el
brazo derecho va doblado al pecho, con la mano en puño, y la cola sale hacia su derecha y se enrosca hacia arriba.

Escala. En `gato_chibi.py` los 0,85 m eran la coronilla y los ojos quedaban a 0,60 m (71 % de la coronilla). En la
ilustración los ojos están al 84 % de la coronilla: no se pueden tener a la vez la coronilla a 0,85 m y los ojos entre
0,58 y 0,64 m sin cambiar las proporciones. Se respeta la proporción de la ilustración y el tope de la altura de los ojos
(la cámara del juego): ojos a 0,640 m, coronilla (cráneo) a 0,758 m, copete de pelo a 0,79 m y punta de las orejas a
0,838 m.

Decisiones donde la ilustración no enseña: la espalda, la nuca y la raíz de la cola van en el gris oscuro del lomo, sin
manchas (el claro es solo hocico, barbilla, babero, puntas de los dedos y punta de la cola); el dorso de las orejas,
oscuro; las plantas, oscuras.

Ronda 2 (2026-11-25). EN REPOSO EL GATO ES SIMÉTRICO Y RECTO: pupilas verticales (`PUPILA_GIRO` = 0) y mofletes iguales a
los dos lados. La inclinación y la asimetría de la ilustración son de la pose y de la perspectiva y van en `POSE_REF`; por
eso, en la comparación, los iris salen ladeados 10° con la cabeza (pintados van verticales) y los mofletes quedan 1 cm
bajos a su derecha y 1 cm altos a su izquierda. Lo que cambió en esta ronda:
- Pelo: mechones tendidos repartidos alrededor de mofletes, brazos, caderas, piernas, lomo y cola (`Pelo`, `mechon`); bordes
  entre pelo oscuro y claro en dientes finos, desiguales y peinados (`borde_pelo`); trama de pinceladas en el color, con
  UV propias (`poner_uv`, `poner_trama`: ver ahí lo que el sombreador del juego admite y lo que no).
- Manos con palma, tres dedos sueltos y pulgar (`mano_gato`) y tres huesos añadidos por mano (`Dedos1`, `Dedos2`, `Pulgar`
  + `.L`/`.R`), fuera de los 26 del gato. Pies de dedos redondos (`pie_gato`); la pierna acaba en el pie, sin escalón.
- Ojos: iris alto, cortado por los dos párpados, en seis tonos por anillos, dos brillos y sombra del párpado; nariz más
  pequeña y oscura; cola fina junto al cuerpo y gruesa hacia la punta, que es clara solo al final; flequillo y copete
  medidos mechón a mechón; interior de las orejas en dos tonos con manchas pálidas.
- Pesos de brazos, piernas y cola anillo a anillo (`pesos_tubo`): ya no hay aristas que se estiren al doble en la pose.
- La luz del estudio es neutra y está calibrada para que el color que se ve sea el del material (`cmp_Gato_colores.jpg`).
- Los accesorios se apoyan en una copia del cuerpo sin mechones ni manos (`cuerpo_liso`).

Ronda 3 (2026-11-26). La ronda 2 queda en Art/Personajes/gato/respaldo/ronda2/. Lo que cambió:
- Cámara: se comprobó la sospecha de que debía tener 8° de elevación y NO: se queda en 3° (ver MEDIDAS.md). Lo que
  dejaba los pies en el aire era la cadera: al abrir las piernas baja 7,8 mm (`("loc", …)`, y la cámara baja con ella).
  Las piernas se posan con `("pisa", …)` (`pisar`): pie plano en el suelo, en su píxel, por cinemática inversa y sin
  estirar la pierna; la que sobra se dobla hacia atrás, como el corvejón de un gato (`POLO`).
- Manos (`mano_gato`): dedos más gordos y cortos que se montan, con una raya oscura (`Trazo`) pintada en el surco entre
  dedos vecinos, nudillos en lo alto del dorso y la yema y la punta en el claro apagado. El dorso de cada mano se orienta
  con `("mira", vector, dirección de cámara)`. El puño del pecho enseña los nudillos y los tres dedos, no el dorso plano.
- Pelo: PELILLOS en vez de hojas (`FINO`, `pelo`): 4–9 mm de ancho, 2–3 de grueso, casi a ras. La cola lleva además
  mechones planos por debajo (los que deshilachan su contorno), pinceladas oscuras que nacen en el oscuro y entran en la
  punta clara (el paso entre los dos colores ya no es una corona de dientes) y la punta en cúpula, con la trama marcada.
- Claro en tres tonos (`PelajeClaro`, `PelajeClaro2`, `PelajeClaro3`): el de la ilustración no es uniforme.
- Iris en degradado continuo: textura `gato_iris.png` con UV propias (`textura_iris`, `poner_iris`); los seis tonos planos
  siguen siendo el color de cada material.
- Flequillo: mechones más finos, con el borde ondulado y barbas a los lados, y mechones sueltos entre los grandes.
- El tronco acaba en la entrepierna medida (z 0,150), no 3,5 cm más abajo: entre los muslos se ve fondo, como en la pintura.
"""

import json
import math

import bmesh
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import personaje_base as base  # noqa: E402
from personaje_base import *  # noqa: E402,F401,F403
from personaje_detalles import (interpolar, petalo, _ampliar, _anillos_con_surcos, _gajo, _matriz, _superelipse)  # noqa: E402,F401

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/gato/gato_v3.blend")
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

# Colores medidos en la ilustración (sRGB), en el centro de cada zona y lejos del contraluz naranja (ronda 2: el pelo
# claro se volvió a medir en el centro del hocico, #b28a7e y #ac8478, y del babero, #b3897b, #ae8478 y #af8578; sale el
# mismo #b0887c de la ronda 1. Lo que lo hacía rosado en las comparaciones era la luz del estudio, no el material:
# `cmp_Gato_colores.jpg` los pone uno junto al otro sin luz). La luz de la escena pintada es de atardecer.
MATERIALES = {
    "Pelaje": color("#453745"),        # gris carbón violáceo (frente #413442, coronilla #4a3b49, brazo #423443)
    "PelajeClaro": color("#b0887c"),   # hocico, barbilla y babero (centro del hocico (173, 133, 121); del babero (173, 132, 119))
    # Ronda 3: el claro de la ilustración no es uniforme. Lejos de la cara es más bajo y más gris:
    "PelajeClaro2": color("#9c746c"),  # punta de la cola (158, 116, 108), bajo del babero (153, 116, 108), yemas de las manos (152–160, 111–121, 103–113)
    "PelajeClaro3": color("#8e6b65"),  # dedos de los pies (138–141, 104–106, 99–101)
    "Oreja": color("#d6685e"),         # interior de la oreja (medido #ce5f57, #d66a60, #d96a61; la otra, #de705d)
    "OrejaSombra": color("#c1625c"),   # el interior hacia la base, algo más apagado (#c3655f, #b65b59)
    "OrejaClara": color("#cb786c"),    # manchas pálidas del interior, junto al pelo de la base (#c8766a)
    "Ojos": color("#e5ad7e"),          # esclerótica a la luz (#e3aa7c, #e7ae81)
    "OjosSombra": color("#c38f6e"),    # la esclerótica bajo el párpado (#c08d6d)
    "Iris0": color("#452628"),         # iris: de la sombra del párpado, arriba…
    "Iris1": color("#743c27"),
    "Iris2": color("#b45f24"),
    "Iris3": color("#dc8029"),
    "Iris4": color("#f0a33e"),
    "Iris5": color("#fab745"),         # …al dorado claro de abajo
    "Brillo": (color("#fdf2cc"), 0.35),
    "Trazo": color("#211a1c"),         # contorno del ojo, pestaña, pupila, cejas y boca
    "Nariz": color("#8c4841"),         # cuerpo de la nariz (#994f44; el filo de arriba, #d47450, es luz)
    "Bigote": color("#f3e6dc"),
}

# ---------------------------------------------------------------- orejas
# Grandes, altas y abiertas hacia fuera. Perfil de frente (cabeza derecha): por alturas, el borde de fuera y el de dentro.
# El borde de fuera baja casi recto y algo abierto hasta el moflete; el de dentro va en diagonal de la punta a lo alto
# del cráneo (por debajo sigue dentro de la cabeza).
OREJA_FUERA = [(0.640, 0.190), (0.660, 0.197), (0.690, 0.203), (0.725, 0.206), (0.760, 0.205), (0.790, 0.201), (0.817, 0.191),
               (0.833, 0.181), (0.840, 0.1745)]
OREJA_DENTRO = [(0.640, 0.020), (0.700, 0.020), (0.738, 0.024), (0.762, 0.039), (0.785, 0.072), (0.811, 0.112), (0.829, 0.142),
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

    def xo(q):
        return s * q.x
    # Degradado: vivo arriba y más apagado hacia la base, con el paso en diagonal y a brochazos.
    pj.pintar(p, "OrejaSombra", lambda q: q.z - (0.722 + 0.45 * (xo(q) - 0.150)) - 0.006 * dientes(xo(q), 60) - 0.004 * dientes(q.z, 85), sobre="Oreja")
    # Manchas pálidas del interior (poco contraste): dos, de borde irregular, junto al pelo de la base. Van en láminas
    # (`parche`), que no dependen de la malla de la oreja: pintadas no caben entre sus vértices. (No usar aquí
    # bmesh.ops.subdivide_edges para afinar la malla: añade una capa de datos e invalida todas las referencias del guion.)
    rnd = random.Random(23)
    for i, ((x0, z0), (x1, z1), r_) in enumerate((((0.160, 0.742), (0.149, 0.764), 0.0115), ((0.158, 0.703), (0.147, 0.724), 0.0105))):
        ux, uz = (x1 - x0) / math.hypot(x1 - x0, z1 - z0), (z1 - z0) / math.hypot(x1 - x0, z1 - z0)
        borde = []
        for k in range(20):
            a_ = 2 * math.pi * k / 20
            cx_, cz_ = (x1, z1) if math.cos(a_) > 0 else (x0, z0)
            rr = r_ * rnd.uniform(0.80, 1.14)
            borde.append((s * (cx_ + (ux * math.cos(a_) - uz * math.sin(a_)) * rr), cz_ + (uz * math.cos(a_) + ux * math.sin(a_)) * rr))
        if s < 0:
            borde.reverse()
        parche(pj, f"OrejaClara{i}{L}", p, borde, "OrejaClara", [f"Oreja.{L}", "Head"], separacion=0.0016, paso=0.0075)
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


# Radios de la cola: raíz, uniones de los huesos y punta. Ronda 2: 0,0235 · 0,0278 · 0,0338 · 0,0368 · 0,0395 · 0,0420 · 0,0404
# (los que tiene `medidas.json`). Ronda 3: más gruesa junto al cuerpo y sin bulbo en la punta; con el pelo mide lo que la
# pintada (unos 100 px a todo lo largo: ver MEDIDAS.md).
RADIOS_COLA = [float(x) for x in os.environ.get("GATO_COLA", "0.0255,0.0315,0.0350,0.0368,0.0388,0.0405,0.0402").split(",")]

# Torso en pera: (z, cx, cy, rx, ry).
TORSO_BAJO = [(0.130, 0.0, 0.0, 0.052, 0.044), (0.150, 0.0, 0.0, 0.090, 0.076), (0.175, 0.0, -0.002, 0.104, 0.090)]   # maniquí (rondas 1 y 2)
# Ronda 3: el tronco acaba en la entrepierna (z 0,150 en la ilustración: fila 993–1003), no 3,5 cm más abajo: entre los
# muslos se ve fondo hasta ahí, como en la pintura (la V invertida entre las piernas).
TORSO_FINO = [(0.166, 0.0, 0.0, 0.050, 0.042), (0.182, 0.0, -0.002, 0.094, 0.080)]
TORSO = TORSO_BAJO + [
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


def ovalo(ax, ay, n=32, c=(0.0, 0.0)):
    return [(c[0] + ax * math.cos(2 * math.pi * k / n), c[1] + ay * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ---------------------------------------------------------------- pelo: mechones tendidos sobre la malla
# El pelo de la silueta no son picos planos puestos de frente (de perfil se ven de canto, como remaches): son mechones
# pequeños con cuerpo, tendidos sobre la superficie en la dirección del pelo y repartidos alrededor de cada miembro. Los
# que caen en el contorno, desde donde se mire, lo deshilachan; los que miran a la cámara se leen como pelo que monta.

MECHONES = []      # (vértices, raíz, piezas anfitrionas, caras, punta, ancho): al montar toman los pesos del anfitrión


def mechon(pj, parte, raiz, punta, normal, ancho, grueso, comba=0.0, seg=4, mat="Pelaje", anfitrion=None,
           cortes=(0.0, 0.46, 0.80), perfil=(0.74, 1.0, 0.54)):
    """Un mechón: hoja con cuerpo que va de `raiz` (enterrada) a `punta`, de sección en rombo (`seg` = 4) u ovalada.
    `normal` es hacia donde mira su lomo (el `grueso` va en esa dirección y el `ancho`, cruzado); `comba` lo arquea hacia
    ella. Sin tapa en la raíz: queda dentro de la pieza de la que sale."""
    b, p = Vector(raiz), Vector(punta)
    eje = p - b
    largo = eje.length
    u = eje / largo
    n = Vector(normal) - u * Vector(normal).dot(u)
    n = n.normalized() if n.length > 1e-6 else u.orthogonal().normalized()
    w = u.cross(n)
    bm = pj.bm
    filas = []
    for t, k in zip(cortes, perfil):
        c = b + eje * t + n * (comba * largo * math.sin(math.pi * t))
        filas.append([bm.verts.new(c + w * (math.cos(2 * math.pi * j / seg) * ancho * 0.5 * k)
                                   + n * (math.sin(2 * math.pi * j / seg) * grueso * 0.5 * (0.45 + 0.55 * k))) for j in range(seg)])
    cima = bm.verts.new(p)
    caras = []
    for r0, r1 in zip(filas, filas[1:]):
        for j in range(seg):
            j2 = (j + 1) % seg
            caras.append(bm.faces.new((r0[j], r1[j], r1[j2], r0[j2])))
    for j in range(seg):
        caras.append(bm.faces.new((filas[-1][j], cima, filas[-1][(j + 1) % seg])))
    verts = [v for f in filas for v in f] + [cima]
    pj._cerrar(parte, verts, caras, mat, recalcular=False)
    MECHONES.append((verts, b.copy(), anfitrion, caras, p.copy(), ancho))
    return verts


class Pelo:
    """Planta mechones sobre una pieza (o varias): lanza un rayo hasta su superficie y tiende ahí el mechón, peinado
    hacia `flujo`, con la raíz enterrada y la punta algo levantada. Todos van a una misma Parte, con los huesos del
    anfitrión; al montar, cada mechón copia los pesos del punto del que sale y se mueve entero con él."""

    def __init__(self, pj, nombre, anfitrion, semilla=1):
        self.pj = pj
        self.anf = list(anfitrion) if isinstance(anfitrion, (list, tuple)) else [anfitrion]
        self.arbol = pj._bvh(self.anf)
        huesos = []
        for a in self.anf:
            for h in a.huesos:
                if h not in huesos:
                    huesos.append(h)
        self.parte = pj._parte(nombre, huesos)
        self.rnd = random.Random(semilla)
        self.n = 0

    def brote(self, desde, hacia, flujo, largo, ancho, grueso=None, alza=14.0, giro=0.0, comba=0.05, mat="Pelaje", seg=4,
              hundir=0.55, **kw):
        """Mechón donde el rayo `desde` → `hacia` toca al anfitrión. `alza` = grados que se despega de la superficie;
        `giro` = grados que se desvía del flujo. Devuelve la punta (o None si el rayo no toca)."""
        desde, hacia = Vector(desde), Vector(hacia).normalized()
        loc, nrm, _i, _d = self.arbol.ray_cast(desde, hacia, 1.0)
        if loc is None:
            return None
        if nrm.dot(hacia) > 0:
            nrm = -nrm
        f = Vector(flujo)
        f = f - nrm * f.dot(nrm)
        if f.length < 1e-5:
            return None
        f.normalize()
        if giro:
            f = Quaternion(nrm, math.radians(giro)) @ f
        # Fino y tendido: la raíz va bien enterrada y solo asoma la mitad de la punta, casi paralela a la superficie.
        # Los mechones gordos y levantados se leen como bultos (alcachofa) en cuanto miran a la cámara.
        grueso = ancho * 0.42 if grueso is None else grueso
        a_ = math.radians(alza)
        raiz = loc - nrm * (grueso * hundir) - f * (largo * 0.42)
        punta = loc + (f * math.cos(a_) + nrm * math.sin(a_)) * (largo * 0.58)
        mechon(self.pj, self.parte, raiz, punta, nrm, ancho, grueso, comba=comba, seg=seg, mat=mat, anfitrion=self.anf, **kw)
        self.n += 1
        return punta

    def collar(self, centro, eje, n, largo, ancho, ref=None, arco=(0.0, 360.0), flujo=None, alza=(9.0, 20.0), lejos=0.25,
               escala=None, salto=0.0, giro=14.0, mat="Pelaje", seg=4, hundir_=0.55, grueso_k=None, comba_=(-0.06, 0.12), **kw):
        """Corona de `n` mechones alrededor del `eje` que pasa por `centro`, mirando desde fuera hacia él. Ángulos en
        grados desde `ref`, creciendo hacia eje × ref. `flujo` (por defecto, el eje) es hacia dónde va el pelo: un vector o
        una función del radio. `escala(radio)` → factor de tamaño (0 = sin mechón): más pelo detrás que delante, huecos."""
        eje, c = Vector(eje).normalized(), Vector(centro)
        ref = Vector(ref) if ref is not None else eje.orthogonal()
        ref = (ref - eje * ref.dot(eje)).normalized()
        otro = eje.cross(ref)
        r = self.rnd
        for k in range(n):
            ang = math.radians(arco[0] + (arco[1] - arco[0]) * (k + 0.5 + r.uniform(-0.32, 0.32)) / n)
            rad = ref * math.cos(ang) + otro * math.sin(ang)
            e = escala(rad) if escala else 1.0
            lg, an, al, gi, co, sa = r.uniform(*largo), r.uniform(*ancho), r.uniform(*alza), r.uniform(-giro, giro), r.uniform(*comba_), r.uniform(-salto, salto)
            if e <= 0.05:
                continue
            fl = flujo(rad) if callable(flujo) else (flujo if flujo is not None else eje)
            an_ = an * (0.55 + 0.45 * e)
            self.brote(c + rad * lejos + eje * sa, -rad, fl, lg * e, an_, grueso=None if grueso_k is None else an_ * grueso_k, alza=al, giro=gi,
                       comba=co, mat=mat, seg=seg, hundir=hundir_, **kw)


# ---------------------------------------------------------------- manos con dedos de verdad
# Palma, tres dedos sueltos y pulgar. Los dedos se doblan con dos huesos por mano (`Dedos1.L/R` en los nudillos y
# `Dedos2.L/R` a media falange, los tres a la vez) y el pulgar con uno (`Pulgar.L/R`): son huesos añadidos, hijos de
# `Hand`, que los 26 del gato no conocen; los clips que no los muevan dejan la mano en su reposo, entreabierta.
DEDO_R, DEDO_L1, DEDO_L2 = 0.0138, 0.0180, 0.0150         # radio y largo de las dos falanges (ronda 3: más gordos y cortos)
DEDO_PASO = 0.0236                                        # separación entre dedos vecinos: se montan 4 mm y entre ellos queda un surco
DEDO_REPOSO = (24.0, 42.0)                                # grados que van doblados en reposo (nudillo, falange)
NUDILLO_ALTO = 0.0100                                     # los nudillos, arriba del dorso: el dedo sale de él sin escalón
EJE_DEDO = {}                                             # hueso → eje (en el armature) sobre el que se cierra el dedo


def marco_mano(s):
    """Marco de la mano del lado `s` en reposo: muñeca, dirección del hueso, dorso, fila de dedos (hacia el pulgar),
    palma y el eje sobre el que se cierran los dedos."""
    W = Vector((s * M["muneca"][0], M["muneca"][1], M["muneca"][2]))
    E = Vector((s * M["fin_mano"][0], M["fin_mano"][1], M["fin_mano"][2]))
    d = (E - W).normalized()
    dorso = Vector((s * 0.90, -0.42, 0.0))
    dorso = (dorso - d * dorso.dot(d)).normalized()
    fila = Vector((-s * 0.42, -0.90, 0.0))
    fila = (fila - d * fila.dot(d) - dorso * fila.dot(dorso)).normalized()
    palma = -dorso
    return W, d, dorso, fila, palma, d.cross(palma).normalized()


def _pulgar(s):
    W, d, dorso, fila, palma, eje = marco_mano(s)
    return W + d * 0.017 + fila * 0.0270 + palma * 0.0070, (d * 0.74 + fila * 0.34 + palma * 0.52).normalized()


def huesos_manos(H):
    """Añade a `H` los huesos de los dedos (reposo, espacio de medida) y apunta sus ejes de cierre."""
    for s in (1, -1):
        lado, L = ("Left", "L") if s > 0 else ("Right", "R")
        W, d, dorso, fila, palma, eje = marco_mano(s)
        d1 = Quaternion(eje, math.radians(DEDO_REPOSO[0])) @ d
        d2 = Quaternion(eje, math.radians(DEDO_REPOSO[0] + DEDO_REPOSO[1])) @ d
        K = W + d * 0.041 + dorso * NUDILLO_ALTO
        J = K + d1 * DEDO_L1
        H[f"Dedos1.{L}"] = (tuple(K), tuple(J), f"{lado}Hand")
        H[f"Dedos2.{L}"] = (tuple(J), tuple(J + d2 * (DEDO_L2 + DEDO_R)), f"Dedos1.{L}")
        T0, td = _pulgar(s)
        H[f"Pulgar.{L}"] = (tuple(T0), tuple(T0 + td * 0.038), f"{lado}Hand")
        EJE_DEDO[f"Dedos1.{L}"] = EJE_DEDO[f"Dedos2.{L}"] = tuple(eje)
        cierra = (palma * 0.6 - fila * 0.8)
        cierra = (cierra - td * cierra.dot(td)).normalized()
        EJE_DEDO[f"Pulgar.{L}"] = tuple(td.cross(cierra).normalized())


def _dist_polilinea(q, pts):
    mejor = 1e9
    for a, b in zip(pts, pts[1:]):
        ab = b - a
        t = max(0.0, min(1.0, (q - a).dot(ab) / ab.length_squared))
        mejor = min(mejor, (a + ab * t - q).length)
    return mejor


def mano_gato(pj, s):
    """Mano del lado `s`: dorso redondo y gordo, tres dedos gordos y cortos que se montan un poco (entre ellos queda un
    surco, que va pintado con una raya oscura como en la ilustración) y el pulgar delante, hacia dentro. La yema y la
    punta de cada dedo van en el claro apagado de las extremidades (`PelajeClaro2`), con el borde en arco."""
    lado, L = ("Left", "L") if s > 0 else ("Right", "R")
    W, d, dorso, fila, palma, eje = marco_mano(s)
    partes = {}
    partes["palma"] = pj.forma(f"Mano{lado}", W + d * 0.0262 + dorso * 0.0012, (0.0376, 0.0292, 0.0352), "Pelaje",
                               [f"{lado}Hand", f"{lado}ForeArm"], seg=14, anillos=9, giro=_matriz(fila, dorso, -d))
    r = DEDO_R
    d1 = Quaternion(eje, math.radians(DEDO_REPOSO[0])) @ d
    d2 = Quaternion(eje, math.radians(DEDO_REPOSO[0] + DEDO_REPOSO[1])) @ d
    pn = Quaternion(eje, math.radians(DEDO_REPOSO[0] + DEDO_REPOSO[1])) @ palma

    def yema(parte, punta_, dir_, palma_, r_, fase=0.0):
        """Claro en la yema (el lado de la palma, hasta media falange) y en el casquete de la punta, que se ve también
        desde el dorso como una uña ancha. El borde ondula un poco."""
        def f(q):
            v = q - punta_
            a, p_ = v.dot(dir_), v.dot(palma_)
            lat = (v - dir_ * a - palma_ * p_).length
            onda = 0.0011 * math.sin(lat * 520.0 + fase) + 0.0007 * math.sin(lat * 1130.0 + 2.0 * fase)
            pad = max(0.48 * r_ - p_, -a - 0.80 * r_ + onda)             # yema: solo lo que mira a la palma, hasta casi 1 radio atrás
            cap = -0.14 * r_ - a + onda - 0.45 * max(0.0, p_)           # casquete: la punta entera (desde el dorso asoma como una media luna)
            return min(pad, cap)
        pj.pintar(parte, "PelajeClaro2", f)

    ejes = []
    partes["dedos"] = []
    for i, (off, mas, gordo) in enumerate(((DEDO_PASO, -0.0012, 1.0), (0.0, 0.0022, 1.04), (-DEDO_PASO, -0.0010, 0.98))):
        K = W + d * (0.041 + mas) + fila * off + dorso * NUDILLO_ALTO
        J = K + d1 * DEDO_L1
        C = J + d2 * DEDO_L2
        rr = r * gordo
        dedo = pj.tubo(f"Dedo{i}{lado}", [K - d1 * 0.013, K, J, C], [rr * 0.92, rr, rr * 1.06, rr * 1.03], "Pelaje",
                       [f"Dedos1.{L}", f"Dedos2.{L}"], seg=12, pasos=2, ancho=fila, tapas=("plana", "redonda"), tapa_k=0.92)
        yema(dedo, C, d2, pn, rr, fase=1.7 * i + (0.0 if s > 0 else 0.9))
        partes["dedos"].append(dedo)
        ejes.append(([K - d1 * 0.013, K, J, C, C + d2 * rr * 0.4], rr))
    # La raya oscura entre dedos vecinos: en cada dedo, la tira de su superficie pegada al de al lado.
    for i, dedo in enumerate(partes["dedos"]):
        for j in (i - 1, i + 1):
            if 0 <= j < 3:
                pts_j, rj = ejes[j]
                pj.pintar(dedo, "Trazo", lambda q, pts_j=pts_j, rj=rj: _dist_polilinea(q, pts_j) - (rj * 1.05 + 0.0015))
    T0, td = _pulgar(s)
    C = T0 + td * 0.024
    partes["pulgar"] = pj.tubo(f"Pulgar{lado}", [T0 - td * 0.014, T0, T0 + td * 0.012, C], [r * 0.98, r * 1.08, r * 1.10, r * 1.04],
                               "Pelaje", [f"Pulgar.{L}"], seg=12, pasos=2, ancho=fila, tapas=("plana", "redonda"), tapa_k=0.92)
    yema(partes["pulgar"], C, td, (palma - fila * 0.4).normalized(), r * 1.04, fase=4.1)
    return partes


def pie_gato(pj, nombre, centro, radios, mat, huesos, delante=(0, -1, 0), fuera=(1, 0, 0), giro=8.0, surcos=(0.36, -0.36),
             hondo=0.0085, medio=0.055, relieve=0.0080, suela=0.0, seg=20):
    """Pata de pie de una pieza, como `pie_con_dedos` de la base pero con los dedos redondos (la de la base los saca
    cuadrados: es la superelipse de la puntera): empeine redondo, suela plana y tres dedos altos y abombados, cada uno
    con su punta en arco también visto desde arriba. `radios` = (medio ancho, largo delante, largo detrás, alto)."""
    c = Vector(centro)
    d0 = Vector(delante).normalized()
    f0 = Vector(fuera) - d0 * Vector(fuera).dot(d0)
    f0.normalize()
    g_ = math.radians(giro)
    dl = d0 * math.cos(g_) + f0 * math.sin(g_)
    fu = f0 * math.cos(g_) - d0 * math.sin(g_)
    arriba = Vector((0, 0, 1))
    rx, rf, rb, ru = radios
    us = _anillos_con_surcos(surcos, medio)
    N = len(us) - 1

    def pata(q, d):
        u = us[int(round(math.acos(max(-1.0, min(1.0, d.z))) / math.pi * N))]
        psi = math.atan2(d.y, d.x)                         # 0 delante, 90 arriba, 180 talón, 270 suela
        a, b = math.cos(psi), math.sin(psi)
        k = _superelipse(a, b, 2.15)
        f = max(0.0, 1.0 - abs(u) ** 2.4) ** (1 / 2.4)
        gajo = _gajo(u, surcos)
        largo = (rf if a > 0 else rb) * f ** (0.75 if a > 0 else 1.0)
        if a > 0:
            largo *= 1.0 - 0.10 * gajo * gajo * suave(0.2, 0.9, a)      # cada dedo, redondo visto desde arriba
        px, pz = largo * a * k, (ru * f ** 0.8 if b > 0 else c.z * 1.30 * f ** 0.55) * b * k
        delante_ = suave(0.05, 0.42, a) * suave(0.97, 0.78, b)
        r = math.hypot(px, pz) or 1.0
        sale = delante_ * relieve * (1.0 - gajo * gajo) ** 0.75
        for g in surcos:
            if abs(u - g) < 1e-6:
                sale -= hondo * delante_
        px, pz = px * (1 + sale / r), pz * (1 + sale / r)
        return (px, max(pz, suela - c.z), rx * u * (1.0 - 0.12 * suave(0.0, -0.9, a)))

    return [pj.forma(nombre, c, (1, 1, 1), mat, list(huesos), seg=seg, anillos=N, deformar=pata, giro=_matriz(dl, arriba, fu))]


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


# Mechones grandes de los mofletes: la punta de cada uno de frente (x, z) y su ancho en vertical. En la ilustración los
# de su derecha quedan unos 2 cm más altos que los de su izquierda; aquí van SIMÉTRICOS, en la media de los dos lados
# (ronda 2: la asimetría es del dibujo y de la pose, no de la malla). Las puntas están en el plano y = −0,018: es el
# único fondo en el que la sonda da el mismo ancho a los dos lados (0,233 y 0,227; con las puntas 2 cm más atrás salían
# 0,223 y 0,240). Cada mechón nace 5 cm por delante de su punta, dentro de la cabeza, y sale hacia fuera y hacia atrás:
# de frente hace la silueta y de perfil se ve tendido, no de canto.
MOFLETE = [(0.212, 0.642, 0.020), (0.230, 0.602, 0.058), (0.203, 0.549, 0.046), (0.169, 0.533, 0.036)]
MOFLETE_Y = -0.018


# ---- ojos (de frente, en metros desde el centro del ojo; n crece hacia la nariz, v hacia arriba). Medidos con la sonda
# sobre los dos ojos (ronda 2): abertura de 0,088 × 0,075 y un iris alto, de 0,054 × 0,069, pegado al lado de la nariz,
# que llena la abertura de arriba abajo y queda cortado por los dos párpados. El contorno es grueso arriba.
OJO_C = (0.082, 0.641)
OJO_FUERA = [(-0.0444, 0.0064), (-0.0428, 0.0130), (-0.0494, 0.0252), (-0.0372, 0.0240), (-0.0278, 0.0336), (-0.0193, 0.0382),
             (-0.0092, 0.0405), (0.0011, 0.0406), (0.0113, 0.0386), (0.0213, 0.0348), (0.0302, 0.0284), (0.0377, 0.0206),
             (0.0428, 0.0097), (0.0440, -0.0023), (0.0418, -0.0158), (0.0372, -0.0265), (0.0308, -0.0350), (0.0237, -0.0378),
             (0.0137, -0.0377), (0.0020, -0.0372), (-0.0100, -0.0352), (-0.0206, -0.0320), (-0.0292, -0.0274),
             (-0.0361, -0.0205), (-0.0407, -0.0126), (-0.0439, -0.0033)]      # contorno oscuro, con la pestaña de fuera
OJO_ABERTURA = [(-0.0406, 0.0034), (-0.0360, 0.0128), (-0.0286, 0.0200), (-0.0188, 0.0254), (-0.0080, 0.0280), (0.0038, 0.0280),
                (0.0147, 0.0262), (0.0247, 0.0226), (0.0330, 0.0162), (0.0388, 0.0078), (0.0412, -0.0023), (0.0398, -0.0142),
                (0.0352, -0.0252), (0.0288, -0.0340), (0.0200, -0.0366), (0.0085, -0.0364), (-0.0040, -0.0352),
                (-0.0165, -0.0322), (-0.0265, -0.0266), (-0.0338, -0.0192), (-0.0388, -0.0106), (-0.0410, -0.0024)]
IRIS_C, IRIS_R = (0.0170, -0.0016), (0.0272, 0.0360)
# Degradado del iris: anillos alrededor de un punto bajo (como lo pinta la ilustración), de dentro afuera. Radio en m.
IRIS_FOCO = 0.0085            # altura del foco sobre el borde de abajo del iris
IRIS_ANILLOS = [("Iris5", 0.0080), ("Iris4", 0.0145), ("Iris3", 0.0240), ("Iris2", 0.0292), ("Iris1", 0.0415)]   # el resto, Iris0
PUPILA_C, PUPILA_R = (0.0180, -0.0020), (0.0040, 0.0152)
# Ronda 3: el iris pintado es un degradado continuo, casi vertical, de pardo oscuro arriba a dorado abajo, con un
# resplandor más claro abajo, junto a la pupila. Va en una textura pequeña con UV propias (`textura_iris`); los seis tonos
# planos de los anillos se quedan como color de cada material, por si la textura no llega. Medianas de cada fila del iris
# del ojo derecho del gato (sin pupila ni brillos): altura sobre el borde de abajo del iris (m) → sRGB.
IRIS_UV_K = 1.10
IRIS_DEGRADADO = [(0.000, (226, 168, 68)), (0.005, (232, 170, 66)), (0.009, (238, 159, 57)), (0.0134, (235, 152, 52)), (0.0176, (224, 134, 43)),
                  (0.022, (210, 118, 39)), (0.026, (204, 112, 37)), (0.030, (183, 97, 35)), (0.0345, (140, 71, 35)), (0.039, (106, 55, 38)),
                  (0.043, (96, 50, 42)), (0.047, (90, 49, 44)), (0.051, (76, 43, 43)), (0.056, (62, 34, 39)), (0.062, (56, 29, 34)),
                  (0.075, (52, 28, 32))]
IRIS_ESTIRA = 0.90            # el iris del modelo va ladeado con la cabeza y sus párpados cortan algo distinto: el dorado sube un poco
IRIS_RESPLANDOR = ((250, 186, 72), 0.010, 0.0150)      # color, altura del centro sobre el borde de abajo y radio
PUPILA_GIRO = 0.0       # las pupilas van verticales en reposo; en la ilustración lo que se ladea es la cabeza (va en la pose)

# ---- mancha clara del hocico, de frente (x, z): sube en pico hasta por encima de la nariz y se abre a los mofletes.
HOCICO_BORDE = [(0.0, 0.631), (0.014, 0.6275), (0.030, 0.6200), (0.050, 0.613), (0.067, 0.603), (0.077, 0.590), (0.087, 0.5745),
                (0.093, 0.557), (0.097, 0.541), (0.100, 0.527)]
# ---- flequillo: mechones en hoja que salen de un remolino en (0,013, 0,759) y montan unos sobre otros como aspas. De
# cada uno, su línea central de frente (x, z) de la raíz a la punta (medida con la sonda sobre un recorte a 5×), su ancho,
# la capa (los de capa más alta van encima) y cuánto se redondea la punta. Son todos distintos: uno enorme y redondeado
# que baja por el centro hasta entre los ojos (B), uno ancho hacia la ceja derecha (A), dos más cortos hacia la oreja
# derecha (D y E), uno fino que se abre hacia la oreja izquierda (C) y uno pequeño que asoma entre A y B (I).
FLEQUILLO = [
    ("E", [(0.015, 0.7600), (-0.012, 0.7640), (-0.037, 0.7625), (-0.060, 0.7565)], 0.026, 0, 0.0),
    ("D", [(0.006, 0.7560), (-0.020, 0.7465), (-0.042, 0.7370), (-0.061, 0.7297)], 0.027, 1, 0.0),
    ("C", [(0.025, 0.7554), (0.051, 0.7425), (0.063, 0.7275), (0.068, 0.7150)], 0.015, 1, 0.0),
    ("I", [(0.002, 0.7460), (-0.012, 0.7220), (-0.022, 0.7050), (-0.030, 0.6930)], 0.022, 1, 0.0),
    ("A", [(0.006, 0.7550), (-0.021, 0.7350), (-0.040, 0.7160), (-0.0574, 0.7005)], 0.036, 2, 0.0),
    ("B", [(0.012, 0.7570), (0.023, 0.7230), (0.018, 0.6890), (0.001, 0.6653)], 0.052, 3, 0.22),
]
# ---- copete: el montículo de lo alto (su silueta, medida: z 0,756 en x −0,047, 0,770 en x 0,004 y 0,762 en x 0,044) y el
# cuerno que se levanta de él y se riza hacia la derecha del gato, en el plano y = −0,035: línea central (x, z) y ancho.
COPETE_C, COPETE_R = (0.000, -0.036, 0.739), (0.062, 0.044, 0.030)
COPETE = [([(0.050, 0.7570), (0.034, 0.7740), (0.008, 0.7805), (-0.0226, 0.7850)], 0.024)]


def borde_pelo(pts, flujo, largo, cada=(0.0026, 0.0058), semilla=7, fuera=1.0):
    """Borde de pelo entre dos colores: sustituye una polilínea 2D (el borde, recorrido con el color claro a la derecha
    si `fuera` = 1) por otra con dientes finos, desiguales y peinados. Cada diente tiene su ancho (`cada`, metros), su largo
    (`largo(p)` da el máximo en ese punto; la mayoría salen cortos y alguno, largo) y apunta hacia `flujo(p)`, la
    dirección del pelo ahí, de modo que no sale una sierra regular sino mechones que montan sobre el otro color."""
    rnd = random.Random(semilla)
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1e-6:
            continue
        tx, ty = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = -ty * fuera, tx * fuera
        s_ = 0.0
        while s_ < L - 1e-6:
            w = min(rnd.uniform(*cada), L - s_)
            ax, ay = x0 + tx * s_, y0 + ty * s_
            out.append((ax - nx * rnd.uniform(0.0, 0.0006), ay - ny * rnd.uniform(0.0, 0.0006)))
            mx, my = ax + tx * w * rnd.uniform(0.35, 0.85), ay + ty * w * rnd.uniform(0.35, 0.85)
            h = largo((mx, my)) * (0.18 + 0.82 * rnd.random() ** 2.4)
            fx, fy = flujo((mx, my))
            k = fx * nx + fy * ny                     # cuánto sale el pelo del borde
            if k < 0.25:                              # pelo que corre a lo largo del borde: el diente se tumba, pero sale
                fx, fy = fx + nx * (0.45 - k), fy + ny * (0.45 - k)
                m_ = math.hypot(fx, fy) or 1.0
                fx, fy = fx / m_, fy / m_
            if h > 0.0004 and w > 0.0012:
                out.append((mx + fx * h, my + fy * h))
            s_ += w
    out.append(pts[-1])
    return out


def cara(pj, P):
    """Ojos, cejas, nariz, boca, bigotes, mancha del hocico, flequillo y copete: todo colgado de `Head`."""
    cab = P["cabeza"]
    frente = Vector((0, 1, 0))

    # Mancha clara: por debajo de la barbilla se pinta la propia cabeza; por delante, una lámina cuyo borde va en
    # mechoncitos finos y desiguales que salen del hocico: cortos entre los ojos y largos hacia los mofletes.
    pj.pintar(cab, "PelajeClaro", lambda q: max(q.z + Z0 - 0.5265, abs(math.degrees(math.atan2(q.x, -q.y))) - 82.0))
    arriba = borde_pelo([(-x, z) for x, z in reversed(HOCICO_BORDE)] + HOCICO_BORDE[1:],
                        flujo=lambda p: ((p[0]) / (math.hypot(p[0], p[1] - 0.612) or 1.0), (p[1] - 0.612) / (math.hypot(p[0], p[1] - 0.612) or 1.0)),
                        largo=lambda p: 0.0016 + 0.0100 * suave(0.612, 0.545, p[1]), semilla=11, fuera=1.0)
    P["hocico"] = parche(pj, "Hocico", cab, arriba + [(0.100, 0.5205), (-0.100, 0.5205)], "PelajeClaro", ["Head"], separacion=0.0018,
                         paso=0.0075)

    for s in (1, -1):
        L = "L" if s > 0 else "R"

        def nv(q, s=s):
            return (-s * (q.x - s * OJO_C[0]), q.z - OJO_C[1])

        def mundo(pts, s=s):
            return [(s * OJO_C[0] - s * n, OJO_C[1] + v) for n, v in pts]

        ojo = parche(pj, f"Ojo{L}", [cab, P["hocico"]], mundo(OJO_FUERA), "Trazo", ["Head"], separacion=0.0022, paso=0.0066)
        abert = [(v_.x, v_.y) for v_ in curva([Vector((n_, v2_, 0)) for n_, v2_ in OJO_ABERTURA], 3, True)]

        def iris(q, k=1.0):
            n, v = nv(q)
            return math.hypot((n - IRIS_C[0]) / (IRIS_R[0] * k), (v - IRIS_C[1]) / (IRIS_R[1] * k)) - 1.0

        def abertura(q):
            n, v = nv(q)
            return dist_poligono(n, v, abert)

        def anillo(q):
            n, v = nv(q)
            return math.hypot((n - IRIS_C[0]) / 1.10, v - (IRIS_C[1] - IRIS_R[1] + IRIS_FOCO))

        pj.pintar(ojo, "Ojos", abertura)
        # La sombra del párpado sobre la esclerótica: una franja pegada al borde de arriba.
        pj.pintar(ojo, "OjosSombra", lambda q: max(abertura(q), -abertura(q) - 0.0120, 0.0005 - nv(q)[1] - 0.10 * nv(q)[0]), sobre="Ojos")
        # Iris: un filo oscuro fino y dentro el degradado, en anillos alrededor de un foco bajo: oscuro arriba (lo tapa la
        # sombra del párpado) y dorado claro abajo. El iris es más alto que la abertura: lo cortan los dos párpados.
        pj.pintar(ojo, "Trazo", lambda q: max(abertura(q), iris(q) * 0.02))
        pj.pintar(ojo, "Iris0", lambda q: max(abertura(q) + 0.0007, iris(q, 0.957) * 0.02))
        for clave, radio in reversed(IRIS_ANILLOS):
            pj.pintar(ojo, clave, lambda q, radio=radio: max(abertura(q) + 0.0007, iris(q, 0.957) * 0.02, anillo(q) - radio))
        # UV del iris para su textura de degradado (`textura_iris`): la caja del iris, con un margen, en [0, 1]².
        capa_uv = pj.bm.loops.layers.uv["UVMap"]
        mats_iris = {pj._mat(f"Iris{i}") for i in range(6)}
        for f_ in ojo.caras():
            if f_.material_index in mats_iris:
                for l_ in f_.loops:
                    n_, v_ = nv(l_.vert.co)
                    l_[capa_uv].uv = (0.5 + (n_ - IRIS_C[0]) / (IRIS_UV_K * 2 * IRIS_R[0]), 0.5 + (v_ - IRIS_C[1]) / (IRIS_UV_K * 2 * IRIS_R[1]))
        o = Vector((s * OJO_C[0] - s * PUPILA_C[0], 0.0, OJO_C[1] + PUPILA_C[1]))
        cg, sg = math.cos(math.radians(PUPILA_GIRO)), math.sin(math.radians(PUPILA_GIRO))
        pupila = [(u_ * cg - v_ * sg, u_ * sg + v_ * cg) for u_, v_ in
                  [(PUPILA_R[0] * math.cos(t) * (1.0 - 0.50 * abs(math.sin(t)) ** 2.2), PUPILA_R[1] * math.sin(t))
                   for t in [2 * math.pi * k / 16 for k in range(16)]]]
        pj.calco(f"Pupila{L}", [cab, P["hocico"]], pupila, "Trazo", ["Head"], o, separacion=0.0030, escalas=(1.0, 0.4))
        # Brillos: uno grande, de borde irregular, arriba y a la izquierda del gato en los dos ojos, y otro pequeño al
        # otro lado de la pupila.
        xi, zi = s * OJO_C[0] - s * IRIS_C[0], OJO_C[1] + IRIS_C[1]
        gota = [(0.0047 * math.cos(t) * (1.0 + 0.18 * math.sin(3 * t + 0.6)), 0.0054 * math.sin(t) * (1.0 + 0.14 * math.cos(2 * t + 0.5)))
                for t in [2 * math.pi * k / 14 for k in range(14)]]
        pj.calco(f"Brillo{L}", [cab, P["hocico"]], gota, "Brillo", ["Head"], Vector((xi + 0.0068, 0.0, zi + 0.0172)), separacion=0.0038,
                 escalas=(1.0, 0.4))
        pj.calco(f"Brillito{L}", [cab, P["hocico"]], ovalo(0.0015, 0.0015, 6), "Brillo", ["Head"], Vector((xi - 0.0112, 0.0, zi + 0.0130)),
                 separacion=0.0038, escalas=(1.0,))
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
            pj.tubo(f"Bigote{i}{L}", [p0 - n0 * 0.002, p1, p2, p3], [0.00052, 0.00050, 0.00042, 0.0], "Bigote", ["Head"], seg=3, pasos=2,
                    tapas=("plana", "punta"))

    # Nariz: triángulo pequeño (0,021 × 0,012, medido) con las esquinas redondeadas, en lo alto del hocico (lámina: una
    # bola hundida en el hocico solo enseña un casquete ovalado).
    nariz = [(-0.0118, 0.0044), (-0.0084, 0.0055), (0.0, 0.0056), (0.0084, 0.0055), (0.0118, 0.0044), (0.0110, 0.0018),
             (0.0066, -0.0026), (0.0026, -0.0054), (0.0, -0.0061), (-0.0026, -0.0054), (-0.0066, -0.0026), (-0.0110, 0.0018)]
    pj.calco("Nariz", [cab, P["hocico"]], nariz, "Nariz", ["Head"], Vector((0.0, 0.0, 0.6086)), separacion=0.0028,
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

    # Copete: un montículo de pelo en lo alto y el cuerno que hace su silueta.
    P["copete"] = pj.forma("Copete", COPETE_C, COPETE_R, "Pelaje", ["Head"], seg=14, anillos=8)
    for i, (linea, anch) in enumerate(COPETE):
        pts = [Vector((x, -0.035, z)) for x, z in linea]
        rad = [(anch * 0.5 * w, anch * 0.40 * w) for w in (0.95, 0.92, 0.66, 0.0)]
        pj.tubo(f"CopeteMechon{i}", [pts[0] + Vector((0.008, 0.0, -0.014))] + pts, [rad[0]] + rad, "Pelaje", ["Head"], seg=8, pasos=3,
                ancho=(0, 1, 0), tapas=("plana", "punta"))
    # Flequillo (ronda 3): mechones tendidos sobre la frente que salen del remolino y montan unos sobre otros. Ya no son
    # hojas lisas e iguales: cada uno es más fino, con el borde ondulado, y lleva barbas (mechoncitos que se le abren a los
    # lados y junto a la punta, cada uno de su tamaño), que es lo que hace irregular el borde en la ilustración.
    sobre_f = [cab, P["copete"]]
    grueso = 0.0078
    rnd = random.Random(29)
    barbas = pj._parte("FlequilloBarbas", ["Head"])
    for nombre, linea, ancho_, capa, redonda in FLEQUILLO:
        pts, nrms = [], []
        n_ = len(linea)
        for i, (x, z) in enumerate(linea):
            for baja in range(8):         # los mechones de lo alto rozan el copete: si el rayo pasa por encima, baja
                pt, nr = pj.rayo(sobre_f, Vector((x, -0.6, z - 0.003 * baja)), frente)
                if pt is not None:
                    break
            t = i / (n_ - 1)
            pts.append(pt + nr * (grueso * 0.05 + 0.0030 * capa * (1.0 - 0.35 * t) + grueso * 0.32 * math.sin(math.pi * min(1.0, t * 1.2)) + 0.0030 * t * t))
            nrms.append(nr)
        eje = (pts[-1] - pts[0]).normalized()
        lado_ = eje.cross(nrms[1]).normalized()
        rad = [(ancho_ * 0.5 * w, grueso * 0.5 * g) for w, g in zip((0.50, 1.0, 0.80 + 0.10 * redonda, 0.34 * redonda), (0.9, 1.0, 0.85, 0.5 * redonda))]
        f1, f2, k1, k2 = rnd.uniform(0.0, 6.28), rnd.uniform(0.0, 6.28), rnd.uniform(1.6, 2.6), rnd.uniform(3.4, 5.0)

        def ondas(t, a_, f1=f1, f2=f2, k1=k1, k2=k2, w=ancho_):
            """El borde entra y sale (distinto a cada lado) y la hoja se alabea un poco."""
            c_ = math.cos(a_)
            lado_s = 1.0 if c_ > 0 else -1.0
            m = math.sin(math.pi * min(1.0, t * 1.15))
            return (c_ * w * 0.5 * m * (0.13 * math.sin(2 * math.pi * k1 * t + f1 + 1.9 * lado_s) + 0.08 * math.sin(2 * math.pi * k2 * t + f2 * lado_s)),
                    0.0012 * m * math.sin(2 * math.pi * k1 * t + f2) * abs(c_))
        pj.tubo(f"Flequillo{nombre}", pts, rad, "Pelaje", ["Head"], seg=8, pasos=4, ancho=lado_,
                tapas=("redonda", "redonda" if redonda else "punta"), tapa_k=0.5, deformar=ondas)
        # Barbas: de dos a cuatro por lado, más largas hacia la punta.
        cur = curva(pts, 4)
        nb = max(3, int(round(ancho_ / 0.007)))
        for kb in range(nb):
            t = rnd.uniform(0.30, 0.94)
            i0 = min(len(cur) - 2, int(t * (len(cur) - 1)))
            c0 = cur[i0].lerp(cur[i0 + 1], t * (len(cur) - 1) - i0)
            tg = (cur[i0 + 1] - cur[i0]).normalized()
            sd = 1.0 if kb % 2 == 0 else -1.0
            medio = ancho_ * 0.5 * (1.0 if t < 0.55 else max(0.25, 1.0 - 1.5 * (t - 0.55)))
            nr = nrms[min(len(nrms) - 1, int(round(t * (len(nrms) - 1))))]
            ld = tg.cross(nr).normalized() * sd
            ang = math.radians(rnd.uniform(14.0, 38.0))
            dr = tg * math.cos(ang) + ld * math.sin(ang)
            lg = ancho_ * rnd.uniform(0.34, 0.62) * (0.8 + 0.5 * t)
            b0 = c0 + ld * medio * rnd.uniform(0.42, 0.70) + nr * (grueso * 0.10)
            mechon(pj, barbas, b0 - dr * lg * 0.40, b0 + dr * lg * 0.60 - nr * 0.0012, nr, lg * rnd.uniform(0.34, 0.50), grueso * 0.42, comba=0.04,
                   seg=4, anfitrion=[cab], cortes=(0.0, 0.50), perfil=(0.90, 0.82))
    # Y mechones sueltos, cortos, que asoman entre los grandes (los de la ilustración son de tamaños muy distintos).
    for (x0, z0, x1, z1, an) in ((-0.004, 0.752, -0.046, 0.7215, 0.013), (0.020, 0.752, 0.047, 0.7335, 0.012), (0.010, 0.748, 0.004, 0.7060, 0.014),
                                 (-0.010, 0.758, -0.050, 0.7480, 0.011), (0.022, 0.757, 0.058, 0.7520, 0.011)):
        p0, n0 = pj.rayo(sobre_f, Vector((x0, -0.6, z0)), frente)
        p1, n1 = pj.rayo(sobre_f, Vector((x1, -0.6, z1)), frente)
        if p0 is None or p1 is None:
            continue
        mechon(pj, barbas, p0 + n0 * 0.002, p1 + n1 * 0.0105, n1, an, grueso * 0.55, comba=0.10, seg=6, anfitrion=[cab],
               cortes=(0.0, 0.40, 0.75), perfil=(0.80, 1.0, 0.62))


def detallado(pj):
    P = {}
    if os.environ.get("GATO_SOLO") == "manos":        # para mirar las manos sueltas (con GATO_DETALLE=mano)
        for s in (1, -1):
            lado = "Left" if s > 0 else "Right"
            P[f"brazo{lado}"] = pj.tubo(f"Brazo{lado}", [(s * p_[0], p_[1], p_[2]) for p_ in (M["codo"], M["muneca"])],
                                        [M["radio_brazo"] * 1.2] * 2, "Pelaje", [f"{lado}ForeArm"], seg=18, pasos=3)
            P[f"mano{lado}"] = mano_gato(pj, s)
        return P
    P["cabeza"] = pj.forma("Cabeza", CAB_C, (1.0, 1.0, 1.0), "Pelaje", ["Head"], seg=48, anillos=ANILLOS, deformar=cabeza_def)
    P["orejas"] = [oreja(pj, 1), oreja(pj, -1)]

    def torso_forma(th, z):
        a = abs(((th + 180) % 360) - 180)
        return 1.0 + 0.04 * campana(a, 0, 55) * campana(z, 0.25, 0.07) - 0.04 * suave(120, 180, a)

    P["torso"] = pj.loft("Torso", TORSO_FINO + TORSO[len(TORSO_BAJO):], "Pelaje", ["Hips", "Spine", "Spine1", "Neck"], seg=28, pasos=2, forma=torso_forma)
    # Babero: del cuello al vientre. Los picos grandes son los medidos; el borde entre ellos va en mechoncitos finos y
    # desiguales, peinados hacia abajo y hacia fuera (por encima de z 0,44 lo tapa la bufanda y va liso).
    borde = borde_pelo(BABERO + [BABERO[0]],
                       flujo=lambda p: (0.50 * max(-1.0, min(1.0, p[0] / 0.03)) / math.hypot(0.50 * max(-1.0, min(1.0, p[0] / 0.03)), 1.0),
                                        -1.0 / math.hypot(0.50 * max(-1.0, min(1.0, p[0] / 0.03)), 1.0)),
                       largo=lambda p: 0.0 if p[1] > 0.44 else 0.0020 + 0.0075 * suave(0.44, 0.30, p[1]), cada=(0.0030, 0.0064),
                       semilla=5)[:-1]
    P["babero"] = parche(pj, "Babero", P["torso"], borde, "PelajeClaro", ["Hips", "Spine", "Spine1", "Neck"],
                         separacion=0.0018, paso=0.0105)
    # El bajo del babero es más apagado (medido: (174–178, 131–136, 118–122) de la fila 700 a la 850 y (158, 119, 109) en la
    # 910): los últimos 5 cm van en `PelajeClaro2`, con el borde a brochazos.
    pj.pintar(P["babero"], "PelajeClaro2", lambda q: q.z - babero_bajo(q.x))
    rb = M["radio_brazo"]
    for s in (1, -1):
        lado = "Left" if s > 0 else "Right"

        def lp(p, s=s):
            return (s * p[0], p[1], p[2])
        P[f"brazo{lado}"] = pj.tubo(f"Brazo{lado}", [lp((0.058, 0.0, 0.432)), lp(M["hombro"]), lp(M["codo"]), lp(M["muneca"])],
                                    [rb * 1.0, rb * 1.14, rb * 1.12, rb * 0.97], "Pelaje",
                                    [f"{lado}Shoulder", f"{lado}Arm", f"{lado}ForeArm"], seg=18, pasos=3)
        P[f"mano{lado}"] = mano_gato(pj, s)
        # La pierna se abre hacia los lados hasta el ancho del pie (por detrás no: el talón se recoge hacia delante) y
        # acaba redonda, casi en el suelo; el pie queda debajo y solo asoman los dedos por delante: sin escalón de «zapato» ni talón que sobresalga cuando el pie gira (en la
        # ilustración el pie es la base de la pierna).
        P[f"pierna{lado}"] = pj.tubo(f"Pierna{lado}", [lp((0.064, 0.0, 0.228)), lp((0.071, -0.002, 0.178)), lp((0.074, -0.004, 0.128)),
                                                        lp((0.076, -0.005, 0.084)), lp((0.077, -0.006, 0.052)), lp((0.0775, -0.012, 0.030))],
                                     [(0.062, 0.063), (0.060, 0.059), (0.046, 0.044), (0.040, 0.035), (0.0435, 0.0345), (0.0455, 0.0340)], "Pelaje",
                                     [f"{lado}UpLeg", f"{lado}Leg", "Hips"], seg=16, pasos=3, ancho=(1, 0, 0), tapa_k=0.5)
        P[f"pie{lado}"] = pie_gato(pj, f"Pie{lado}", lp((0.079, -0.020, SUELO_TABLA + 0.027)), (0.051, 0.071, 0.038, 0.037), "Pelaje",
                                   [f"{lado}Foot", f"{lado}ToeBase"], fuera=(s, 0, 0), giro=8.0, suela=SUELO_TABLA)
    for s in (1, -1):
        lado = "Left" if s > 0 else "Right"
        P[f"brazo{lado}"].n0, P[f"pierna{lado}"].n0 = len(P[f"brazo{lado}"].verts), len(P[f"pierna{lado}"].verts)
    cara(pj, P)
    for s in (1, -1):
        lado = "Left" if s > 0 else "Right"
        # El empeine baja algo hacia los dedos, que quedan altos y redondos.
        pie = P[f"pie{lado}"][0]
        for v_ in pie.verts:
            q_ = pie.local(v_.co)
            if q_.y > 0 and q_.x > 0:
                v_.co.z -= q_.y * 0.26 * min(1.0, q_.x / 0.070)
        # Dedos de los pies claros: el borde sube en arco sobre cada dedo, baja en los surcos y, visto de lado, va en
        # diagonal (el pelo oscuro del empeine llega más adelante por arriba que por la planta). Los costados del pie
        # quedan oscuros y los surcos entre dedos, también: una raya fina, como en la ilustración.
        pj.pintar(pie, "PelajeClaro3", lambda q: max((0.0100 + 0.52 * (q.y + 0.029) + 0.0090 * (1.0 - abs(math.cos(math.pi * q.z / 0.0367)) ** 0.7)) - q.x,
                                                         abs(q.z) - 0.0468))
        pj.pintar(pie, "Pelaje", lambda q: abs(abs(q.z) - 0.01836) - 0.0010, sobre="PelajeClaro3")
    # (El claro es solo la bola y un poco más: 6 cm por fuera de la curva y casi nada por dentro, medido.)
    # Cola (ronda 3): gruesa casi desde el cuerpo (`RADIOS_COLA`) y acabada en cúpula. La punta clara son los últimos
    # 5,5 cm, con el borde casi liso; el paso de color lo hacen las pinceladas oscuras de `pelo`.
    fin = Vector(M["cola"][5]) + (Vector((0.0, 0.356, 0.330)) - Vector(M["cola"][5])).normalized() * 0.019
    P["cola"] = pj.tubo("Cola", M["cola"] + [tuple(fin)], RADIOS_COLA, "Pelaje",
                        ["Tail1", "Tail2", "Tail3", "Tail4", "Tail5"], seg=20, pasos=3, tapa_k=0.82)
    cola = P["cola"]
    cola.n0 = len(cola.verts)
    Pc = cola.curva
    largo = [0.0]
    for a_, b_ in zip(Pc, Pc[1:]):
        largo.append(largo[-1] + (b_ - a_).length)
    P["cola_largo"] = largo
    rnd = random.Random(17)
    flecos = [rnd.uniform(-1.0, 1.0) for _ in range(20)]

    def punta_cola(q):
        """Clara desde la punta hasta un borde casi liso, algo ondulado (las pinceladas oscuras que entran en el claro son
        pelillos: ver `pelo`). Medido: el claro ocupa los últimos 5,5 cm (78 px), casi igual por los dos lados."""
        i = min(range(len(Pc)), key=lambda k: (Pc[k] - q).length_squared)
        t = (Pc[min(i + 1, len(Pc) - 1)] - Pc[max(i - 1, 0)]).normalized()
        ex_ = Vector((1, 0, 0))
        ey_ = t.cross(ex_)
        ang = (math.atan2((q - Pc[i]).dot(ey_), (q - Pc[i]).dot(ex_)) / 6.2832) % 1.0
        k = ang * 20.0
        j = int(k) % 20
        f = flecos[j] + (flecos[(j + 1) % 20] - flecos[j]) * (k - int(k))
        d = largo[-1] - (largo[i] + (q - Pc[i]).dot(t))
        cv = Pc[min(i + 2, len(Pc) - 1)] - Pc[i] * 2 + Pc[max(i - 2, 0)]
        lado_ = (q - Pc[i]).normalized().dot(-cv.normalized()) if cv.length > 1e-6 else 0.0
        return d - COLA_CLARO + 0.004 * lado_ - 0.009 * f

    pj.pintar(cola, "PelajeClaro2", punta_cola)
    pelo(pj, P)
    return P


# Ronda 3: PELILLOS, no hojas. Los mechones de la ronda 2 (15–23 mm de ancho, 6–10 de grueso) se leían de cerca como
# escamas: cada uno era una hoja con su contorno, su cara iluminada y su sombra. Ahora el pelo se lee por la trama del
# color y por pelillos finos (5–10 mm de ancho, 2–3 de grueso, dos anillos y la punta: 12 triángulos) tendidos casi a ras,
# que solo se notan donde cruzan el contorno. Los grandes que quedan son los de los mofletes, que son silueta medida.
FINO = {"cortes": (0.0, 0.50), "perfil": (0.62, 1.0), "grueso_k": 0.34, "comba_": (-0.02, 0.10)}
COLA_CLARO = 0.020      # la punta clara empieza a esta distancia del final de la curva de la cola (más el casquete: 5,5 cm)


def babero_bajo(x):
    """Altura (espacio de medida) del borde entre el claro del babero y su bajo apagado: una onda suave."""
    return 0.2290 + 0.0045 * math.sin(x * 70.0 + 0.8) + 0.0022 * math.sin(x * 190.0 + 2.1)


def pelo(pj, P):
    """Los pelillos de todo el cuerpo: mofletes, brazos, caderas, piernas, lomo y la cola entera."""
    cab = P["cabeza"]
    arriba = Vector((0.0, 0.0, 1.0))
    # ---- mofletes: los grandes de la silueta, con la punta por detrás de la raíz…
    grandes = pj._parte("MofleteGrande", ["Head"])
    for s in (1, -1):
        for tx, tz, anch in MOFLETE:
            punta = Vector((s * tx, MOFLETE_Y, tz))
            raiz = Vector((s * (tx - 0.080), MOFLETE_Y - 0.048, tz + 0.012))
            u = (punta - raiz).normalized()
            mechon(pj, grandes, raiz, punta, arriba.cross(u) * s, anch, anch * 0.52, comba=0.05, seg=6, anfitrion=[cab],
                   cortes=(0.0, 0.34, 0.62, 0.84), perfil=(0.80, 1.0, 0.74, 0.40))
    # …y, alrededor y por detrás, pelillos peinados hacia atrás y hacia abajo: de perfil hacen la gorguera.
    pc = Pelo(pj, "PeloCabeza", cab, semilla=21)

    def atras(rad):
        t = arriba.cross(rad) * (1.0 if rad.x > 0 else -1.0)
        return t * 0.80 + rad * 0.22 + Vector((0, 0, -0.50))
    for z, n, lg in ((0.630, 3, (0.022, 0.032)), (0.604, 4, (0.024, 0.038)), (0.578, 4, (0.026, 0.040)), (0.553, 4, (0.026, 0.040)),
                     (0.534, 3, (0.022, 0.034))):
        for s in (1, -1):
            pc.collar((0.0, CY, z), arriba, n, lg, (0.0050, 0.0085), ref=(0, -1, 0), arco=(s * 72.0, s * 152.0), flujo=atras,
                      lejos=0.40, salto=0.010, **{**FINO, 'alza': (6.0, 15.0)})
    pc.collar((0.0, CY, 0.548), arriba, 6, (0.022, 0.036), (0.0050, 0.0085), ref=(0, -1, 0), arco=(152.0, 208.0),
              flujo=Vector((0.0, 0.30, -1.0)), lejos=0.40, salto=0.012, **{**FINO, 'alza': (5.0, 13.0)})
    for s in (1, -1):
        lado = "Left" if s > 0 else "Right"

        def lp(p, s=s):
            return Vector((s * p[0], p[1], p[2]))
        hombro, codo, muneca = lp(M["hombro"]), lp(M["codo"]), lp(M["muneca"])
        e1, e2 = (codo - hombro).normalized(), (muneca - codo).normalized()
        detras = Vector((s * 0.55, 0.83, 0.0))                 # hacia fuera y atrás: donde el pelo es más largo

        def por_fuera(rad, detras=detras, s=s):
            return 0.66 + 0.44 * max(0.0, rad.dot(detras)) if rad.x * s > -0.25 else 0.0
        # ---- brazos: tras el codo, a lo largo del antebrazo y un puño de pelo sobre la mano. El lado de dentro, liso
        # (roza el cuerpo y, en el derecho, la correa).
        pb = Pelo(pj, f"PeloBrazo{lado}", P[f"brazo{lado}"], semilla=31 if s > 0 else 37)
        pb.collar(hombro + (codo - hombro) * 0.50, e1, 7, (0.018, 0.028), (0.0038, 0.0068), ref=(s, 0, 0), escala=por_fuera, salto=0.012, **FINO)
        pb.collar(codo - e1 * 0.004, e2, 10, (0.022, 0.034), (0.0042, 0.0072), ref=(s, 0, 0), escala=por_fuera, salto=0.010,
                  **{**FINO, 'alza': (8.0, 20.0)})
        pb.collar(codo + (muneca - codo) * 0.36, e2, 8, (0.018, 0.030), (0.0038, 0.0068), ref=(s, 0, 0), escala=por_fuera, salto=0.010, **FINO)
        pb.collar(codo + (muneca - codo) * 0.68, e2, 8, (0.018, 0.028), (0.0038, 0.0068), ref=(s, 0, 0), escala=por_fuera, salto=0.008, **FINO)
        pb.collar(muneca - e2 * 0.012, e2, 9, (0.016, 0.026), (0.0038, 0.0062), ref=(s, 0, 0), escala=por_fuera, salto=0.005,
                  **{**FINO, 'alza': (9.0, 18.0)})
        # ---- caderas y piernas: pelillos en la cadera y el muslo (por fuera y por detrás; delante de la derecha cuelga el
        # bolso), tras la rodilla y una campana de pelo sobre el pie.
        pp = Pelo(pj, f"PeloPierna{lado}", [P[f"pierna{lado}"], P["torso"]], semilla=41 if s > 0 else 47)
        abajo = Vector((0.0, 0.0, -1.0))
        detras_p = Vector((s * 0.60, 0.80, 0.0))

        def cadera(rad, s=s, detras_p=detras_p):
            if rad.y < (0.30 if s < 0 else -0.55) or (rad.x * s < 0.10 and rad.y < 0.55):
                return 0.0
            return 0.72 + 0.40 * max(0.0, rad.dot(detras_p))

        def rodilla(rad, s=s, detras_p=detras_p):
            return 0.0 if (rad.x * s < -0.10 and rad.y < 0.45) else 0.70 + 0.40 * max(0.0, rad.dot(detras_p))
        for z_, n_ in ((0.224, 8), (0.196, 9), (0.166, 9)):
            pp.collar((s * 0.069, 0.0, z_), abajo, n_, (0.020, 0.032), (0.0042, 0.0072), ref=(s, 0, 0), escala=cadera, salto=0.010, lejos=0.22,
                      **FINO)
        pk = Pelo(pj, f"PeloPata{lado}", P[f"pierna{lado}"], semilla=43 if s > 0 else 49)
        pk.collar((s * 0.074, -0.003, 0.132), abajo, 8, (0.018, 0.030), (0.0038, 0.0068), ref=(s, 0, 0), escala=rodilla, salto=0.010, **FINO)
        pk.collar((s * 0.075, -0.003, 0.104), abajo, 8, (0.018, 0.028), (0.0038, 0.0068), ref=(s, 0, 0), escala=rodilla, salto=0.008, **FINO)
        pk.collar((s * 0.076, -0.003, 0.078), abajo, 12, (0.018, 0.030), (0.0038, 0.0068), ref=(s, 0, 0),
                  escala=lambda rad, detras_p=detras_p: 0.0 if rad.y < -0.35 else 0.66 + 0.46 * max(0.0, rad.dot(detras_p)), salto=0.008,
                  **{**FINO, 'alza': (10.0, 22.0)})
    # ---- lomo: sobre la raíz de la cola y en la parte baja de la espalda (los costados los tapan los brazos; el pecho y
    # la espalda alta, la bufanda y la correa).
    pt = Pelo(pj, "PeloLomo", P["torso"], semilla=51)
    pt.collar((0.0, 0.0, 0.305), arriba, 4, (0.020, 0.030), (0.0042, 0.0072), ref=(0, -1, 0), arco=(128.0, 186.0), flujo=Vector((0, 0, -1)), salto=0.012, **FINO)
    pt.collar((0.0, 0.0, 0.255), arriba, 7, (0.020, 0.032), (0.0042, 0.0072), ref=(0, -1, 0), arco=(126.0, 234.0), flujo=Vector((0, 0, -1)), salto=0.012, **FINO)
    pt.collar((0.0, 0.0, 0.205), arriba, 7, (0.020, 0.032), (0.0042, 0.0072), ref=(0, -1, 0), arco=(120.0, 240.0), flujo=Vector((0, 0.2, -1)), salto=0.010, **FINO)
    # ---- cola: pelillos a todo lo largo, algo más largos por el lado de fuera de la curva (por debajo), que es donde la
    # ilustración deshilacha el contorno.
    cola, largo = P["cola"], P["cola_largo"]
    Pc = cola.curva
    pco = Pelo(pj, "PeloCola", cola, semilla=61)

    def en(dist):
        """Índice de la curva a `dist` metros de su principio."""
        return min(range(len(Pc)), key=lambda k: abs(largo[k] - dist))

    def marco_cola(j):
        tg = (Pc[min(j + 1, len(Pc) - 1)] - Pc[max(j - 1, 0)]).normalized()
        cv = Pc[min(j + 2, len(Pc) - 1)] - Pc[j] * 2 + Pc[max(j - 2, 0)]
        cv = cv - tg * cv.dot(tg)
        fuera = -cv.normalized() if cv.length > 1e-5 else Vector((0, 0, -1))
        return tg, fuera
    total = largo[-1]

    def sitio(dist):
        """Punto de la curva de la cola a `dist` metros de su principio (interpolado) y su marco (tangente, lado de fuera)."""
        dist = max(0.0, min(total, dist))
        k = max(0, min(len(Pc) - 2, max(i for i in range(len(Pc)) if largo[i] <= dist + 1e-9)))
        f_ = (dist - largo[k]) / max(1e-9, largo[k + 1] - largo[k])
        tg, fuera = marco_cola(k if f_ < 0.5 else k + 1)
        return Pc[k].lerp(Pc[k + 1], f_), tg, fuera

    d_ = 0.036
    while d_ < total - COLA_CLARO - 0.012:
        c_, tg, fuera = sitio(d_)
        talla = 0.75 + 0.25 * min(1.0, d_ / 0.12)
        pco.collar(c_, tg, 8, (0.020 * talla, 0.034 * talla), (0.0038, 0.0068), ref=fuera, lejos=0.12,
                   escala=lambda rad, fuera=fuera: 0.62 + 0.52 * max(0.0, rad.dot(fuera)), salto=0.012, **{**FINO, 'alza': (4.0, 15.0)})
        d_ += 0.025
    # Por debajo (el lado de fuera de la curva), mechones algo mayores y planos, peinados hacia la punta: son los que
    # deshilachan el contorno de abajo en la ilustración. De lado se ven de canto, como picos; desde abajo, tendidos.
    d_ = 0.070
    while d_ < total - COLA_CLARO - 0.030:
        c_, tg, fuera = sitio(d_ + pco.rnd.uniform(-0.006, 0.006))
        otro_ = tg.cross(fuera)
        for lado_k in (pco.rnd.uniform(-0.55, -0.10), pco.rnd.uniform(0.10, 0.55)):
            rad = (fuera + otro_ * lado_k).normalized()
            pco.brote(c_ + rad * 0.12, -rad, tg + fuera * 0.10, pco.rnd.uniform(0.026, 0.042), pco.rnd.uniform(0.0075, 0.0115), grueso=0.0026,
                      alza=pco.rnd.uniform(10.0, 22.0), giro=pco.rnd.uniform(-8.0, 8.0), comba=0.08, cortes=(0.0, 0.45, 0.78), perfil=(0.70, 1.0, 0.58))
        d_ += 0.030
    # El paso del oscuro al claro: pinceladas de pelo oscuro que nacen DENTRO del oscuro y entran en el claro, tendidas a
    # ras: muchas, finas y de largos desiguales (la mayoría cortas, alguna larga), como en la ilustración. El borde pintado
    # en la malla va debajo, en zigzag ancho; lo que se ve son ellas.
    rnd = pco.rnd
    N_P = 54
    for k in range(N_P):
        ang = 2 * math.pi * (k + rnd.uniform(0.1, 0.9)) / N_P
        entra = 0.004 + 0.021 * rnd.random() ** 2.2            # cuánto entra en el claro
        dentro = rnd.uniform(0.005, 0.011)                      # y cuánto tiene de raíz en el oscuro
        L_ = entra + dentro
        c_, tg, fuera = sitio(total - (COLA_CLARO + dentro - 0.42 * L_))
        otro_ = tg.cross(fuera)
        rad = fuera * math.cos(ang) + otro_ * math.sin(ang)
        pco.brote(c_ + rad * 0.12, -rad, tg, L_, rnd.uniform(0.0038, 0.0078), grueso=0.0016, alza=rnd.uniform(-3.0, 2.0),
                  giro=rnd.uniform(-13.0, 13.0), comba=0.04, hundir=0.12, cortes=(0.0, 0.46), perfil=(1.0, 0.70))
    # La punta clara, esponjosa: pocos pelillos claros a ras, donde el casquete es más ancho (rompen el contorno liso); lo
    # demás lo hace la trama del color, más marcada en el claro.
    c_, tg, fuera = sitio(total)
    otro = tg.cross(fuera)
    for atras_, n_ in ((0.008, 8), (-0.004, 7)):
        c2, tg2, fuera2 = sitio(total - max(0.0, atras_))
        pco.collar(c2 + tg2 * max(0.0, -atras_), tg2, n_, (0.010, 0.017), (0.0030, 0.0052), ref=fuera2, lejos=0.12, salto=0.004, giro=22.0,
                   mat="PelajeClaro2", **{**FINO, "alza": (4.0, 14.0), "grueso_k": 0.28})
    for incl, n_ in ((40.0, 6),):
        for k in range(n_):
            ang = 2 * math.pi * (k + rnd.uniform(0.2, 0.8)) / n_
            rad = fuera * math.cos(ang) + otro * math.sin(ang)
            desde = Pc[-1] + (rad * math.cos(math.radians(incl)) + tg * math.sin(math.radians(incl))) * 0.12
            pco.brote(desde, Pc[-1] - desde, tg + rad * 0.25, rnd.uniform(0.009, 0.014), rnd.uniform(0.0028, 0.0046), grueso=0.0012,
                      alza=rnd.uniform(5.0, 14.0), giro=rnd.uniform(-24.0, 24.0), comba=0.06, mat="PelajeClaro2", cortes=FINO["cortes"],
                      perfil=FINO["perfil"])
    # El bajo del babero: pinceladas del claro de arriba que caen sobre la zona apagada y tapan el borde entre los dos tonos.
    pbb = Pelo(pj, "PeloBabero", P["babero"], semilla=71)
    for k in range(20):
        x_ = -0.052 + 0.104 * (k + pbb.rnd.uniform(0.15, 0.85)) / 20
        entra = 0.005 + 0.020 * pbb.rnd.random() ** 1.8
        dentro = pbb.rnd.uniform(0.006, 0.012)
        L_ = entra + dentro
        z_ = babero_bajo(x_) + dentro - 0.42 * L_
        pbb.brote((x_, -0.5, z_), (0, 1, 0), Vector((0.35 * x_ / 0.05, 0.0, -1.0)), L_, pbb.rnd.uniform(0.0045, 0.0090),
                  grueso=0.0012, alza=pbb.rnd.uniform(-1.0, 2.0), giro=pbb.rnd.uniform(-12.0, 12.0), comba=0.03, mat="PelajeClaro", hundir=0.10,
                  cortes=(0.0, 0.46), perfil=(1.0, 0.70))
    print(f"[pelo] {len(MECHONES)} mechones y pelillos")


# ---------------------------------------------------------------- trama de pelo: UV y textura
# El color del pelo lleva una trama de pinceladas en dos tonos cercanos. Dibujo.shader (el del juego) admite textura
# (`_BaseMap` × `_BaseColor`), pero la proyecta por la POSICIÓN del píxel (eje dominante, `_MapScale` repeticiones por
# metro, `_MapObjectSpace` para las piezas que se mueven) y no lee UV: en una malla con esqueleto la textura se quedaría
# quieta mientras el brazo pasa por ella. Por eso la malla lleva sus UV (capa «UVMap»), pensadas para una textura
# repetida: en cada pieza, la V corre a lo largo de su eje (el pelo va de la raíz a la punta) y la U le da un número
# entero de vueltas, así no hay costura. En Blender la trama se ve con esas UV; en el juego hará falta que el sombreador
# las lea (o aceptar la proyección por posición): es decisión de la fase de Unity.
TRAMA_M = 0.064                                         # metros que cubre una repetición
TRAMA_CLAVES = {"Pelaje": ("oscuro", 0.74), "PelajeClaro": ("claro", 0.86), "PelajeClaro2": ("claro", 0.86), "PelajeClaro3": ("claro", 0.86)}      # material → (archivo, tono de fondo lineal; las pinceladas valen 1)
UV_COMO = {"Hocico": "Cabeza", "Babero": "Torso"}       # láminas pegadas: la proyección de la pieza que tienen debajo


def _marcos(pts):
    """Por cada tramo del eje: (tangente, m1, m2), con m1 llevado de tramo en tramo sin girar."""
    m = (pts[1] - pts[0]).normalized().orthogonal().normalized()
    out = []
    for a, b in zip(pts, pts[1:]):
        t = (b - a).normalized()
        m = m - t * m.dot(t)
        m = m.normalized() if m.length > 1e-6 else t.orthogonal().normalized()
        out.append((t, m, t.cross(m)))
    return out


def _uv_punto(p, pts, acum, marcos, vueltas):
    mejor = None
    n = len(pts) - 1
    for k in range(n):
        t, m1, m2 = marcos[k]
        L = acum[k + 1] - acum[k]
        x = (p - pts[k]).dot(t)
        xc = max(0.0, min(L, x))
        d = (pts[k] + t * xc - p).length_squared
        if mejor is None or d < mejor[0]:
            xx = x if (k == 0 and x < 0) or (k == n - 1 and x > L) else xc
            r = p - (pts[k] + t * xx)
            mejor = (d, acum[k] + xx, math.atan2(r.dot(m2), r.dot(m1)))
    return mejor[2] / (2 * math.pi) * vueltas, mejor[1] / TRAMA_M


def poner_uv(pj):
    """UV de las caras con pelo (ver arriba). Cada mechón usa su propio eje, de la raíz a la punta."""
    capa = pj.bm.loops.layers.uv["UVMap"]
    con_pelo = {pj._mat(k) for k in TRAMA_CLAVES}
    hechas = set()

    def poner(caras, pts, radio):
        pts = [Vector(q) for q in pts]
        acum = [0.0]
        for a, b in zip(pts, pts[1:]):
            acum.append(acum[-1] + (b - a).length)
        marcos = _marcos(pts)
        vueltas = max(1, int(round(2 * math.pi * radio / TRAMA_M)))
        for f in caras:
            if not f.is_valid or f in hechas or f.material_index not in con_pelo:
                continue
            hechas.add(f)
            uvs = [_uv_punto(l.vert.co, pts, acum, marcos, vueltas) for l in f.loops]
            u0 = uvs[0][0]
            for l, (u, v) in zip(f.loops, uvs):
                while u - u0 > vueltas / 2:
                    u -= vueltas
                while u - u0 < -vueltas / 2:
                    u += vueltas
                l[capa].uv = (u, v)

    for _vs, raiz, _anf, caras, punta, ancho in MECHONES:
        poner(caras, [raiz, punta], ancho * 0.45)
    ejes = {}
    for parte in pj.partes:
        vs = [v for v in parte.verts if v.is_valid]
        if not vs:
            continue
        if hasattr(parte, "curva") and len(parte.curva) > 1:
            pts = [Vector(q) for q in parte.curva]
        else:
            cx, cy = sum(v.co.x for v in vs) / len(vs), sum(v.co.y for v in vs) / len(vs)
            pts = [Vector((cx, cy, max(v.co.z for v in vs))), Vector((cx, cy, min(v.co.z for v in vs)))]
        ejes[parte.nombre] = pts
    for parte in pj.partes:
        vs = [v for v in parte.verts if v.is_valid]
        if not vs:
            continue
        pts = ejes.get(UV_COMO.get(parte.nombre, parte.nombre), ejes[parte.nombre])
        acum_r = 0.0
        for v in vs[::max(1, len(vs) // 60)]:
            acum_r += min(((v.co - a) - (b - a) * max(0.0, min(1.0, (v.co - a).dot(b - a) / (b - a).length_squared))).length
                          for a, b in zip(pts, pts[1:]))
        poner(parte.caras(), pts, acum_r / len(vs[::max(1, len(vs) // 60)]))


def trama_pelo(n=256, semilla=3, mechas=250):
    """Máscara repetible (0–1) de pinceladas de pelo a lo largo de V: cortas, finas, algo curvas y desiguales."""
    rnd = random.Random(semilla)
    m = np.zeros((n, n), dtype=np.float32)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    for _ in range(mechas):
        cx, cy = rnd.uniform(0, n), rnd.uniform(0, n)
        largo = rnd.uniform(0.11, 0.24) * n
        ancho = rnd.uniform(0.014, 0.026) * n
        ang, curv, fuerza = rnd.gauss(0.0, 0.17), rnd.uniform(-0.3, 0.3), rnd.uniform(0.5, 1.0)
        dx = (xx - cx + n / 2) % n - n / 2
        dy = (yy - cy + n / 2) % n - n / 2
        ca, sa = math.cos(ang), math.sin(ang)
        t = dx * sa + dy * ca
        s_ = dx * ca - dy * sa - curv * t * t / largo
        k = np.clip(1.0 - (np.abs(t) / (largo / 2)) ** 2, 0.0, 1.0)
        g = np.clip(1.0 - np.abs(s_) / (ancho * (0.30 + 0.70 * k) + 1e-6), 0.0, 1.0) * (k > 0)
        m = np.maximum(m, g * fuerza)
    return m


def poner_trama(malla):
    """Escribe las texturas de la trama (una por tono de pelo: gris neutro para multiplicar por el color) junto al .blend,
    en `texturas/`, y las pone en los materiales de pelo con las UV. El color del material no cambia: la trama se compensa
    con su media, así el tono medio sigue siendo el medido."""
    mascara = trama_pelo()
    carpeta = os.path.join(os.path.dirname(os.path.abspath(BLEND)), "texturas")
    os.makedirs(carpeta, exist_ok=True)
    for clave, (archivo, fondo) in TRAMA_CLAVES.items():
        mat = bpy.data.materials.get(clave)
        if mat is None:
            continue
        lin = fondo + (1.0 - fondo) * mascara
        media = float(lin.mean())
        srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055)
        ruta = os.path.join(carpeta, f"gato_pelo_{archivo}.png")
        base._guardar(np.repeat(srgb[:, :, None], 3, axis=2).astype(np.float32), ruta, "PNG")
        img = bpy.data.images.load(ruta, check_existing=False)
        img.name = f"gato_pelo_{archivo}"
        img.pack()
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.name, tex.image = "Trama", img
        por = nt.nodes.new("ShaderNodeMix")
        por.data_type, por.blend_type = "RGBA", "MULTIPLY"
        por.inputs[0].default_value = 1.0
        por.inputs[6].default_value = bsdf.inputs["Base Color"].default_value
        esc = nt.nodes.new("ShaderNodeVectorMath")
        esc.name, esc.operation = "TramaMedia", "SCALE"
        esc.inputs["Scale"].default_value = 1.0 / media
        nt.links.new(tex.outputs["Color"], por.inputs[7])
        nt.links.new(por.outputs[2], esc.inputs[0])
        nt.links.new(esc.outputs["Vector"], bsdf.inputs["Base Color"])
        print(f"[trama] {clave}: {ruta} (fondo {fondo:.2f}, media {media:.3f}; en el juego, _BaseColor = color / {media:.3f}, "
              f"_MapScale = {1.0 / TRAMA_M:.1f})")


def textura_iris(ancho=64, alto=96):
    """Degradado del iris (sRGB, alto × ancho × 3, fila 0 arriba) en la caja de UV del iris: ver `IRIS_DEGRADADO`."""
    def lin(c):
        c = np.asarray(c, dtype=np.float64) / 255.0
        return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    hs = np.array([h for h, _c in IRIS_DEGRADADO])
    cs = np.array([lin(c) for _h, c in IRIS_DEGRADADO])
    v, u = np.mgrid[0:alto, 0:ancho].astype(np.float64)
    nn = (((u + 0.5) / ancho) - 0.5) * IRIS_UV_K * 2 * IRIS_R[0]            # desde el centro del iris, hacia la nariz
    vv = (0.5 - ((v + 0.5) / alto)) * IRIS_UV_K * 2 * IRIS_R[1]            # y hacia arriba
    h = vv + IRIS_R[1]                                                     # altura sobre el borde de abajo
    # El degradado sigue algo la curva del párpado de abajo: en los lados la misma altura es un poco más oscura.
    h = (h + 0.0030 * (nn / IRIS_R[0]) ** 2) * IRIS_ESTIRA
    out = np.stack([np.interp(h, hs, cs[:, k]) for k in range(3)], axis=2)
    col, hc, rad = IRIS_RESPLANDOR
    g = np.exp(-(((nn - (PUPILA_C[0] - IRIS_C[0])) / (rad * 1.15)) ** 2 + ((vv + IRIS_R[1] - hc) / rad) ** 2)) * 0.46
    out = out * (1.0 - g[:, :, None]) + lin(col)[None, None, :] * g[:, :, None]
    e = np.clip(np.hypot(nn / IRIS_R[0], vv / IRIS_R[1]), 0.0, 1.2)
    out = out * (1.0 - 0.12 * np.clip((e - 0.78) / 0.22, 0.0, 1.0) ** 2)[:, :, None]        # el canto del iris, algo más oscuro
    return np.where(out <= 0.0031308, out * 12.92, 1.055 * np.power(np.maximum(out, 1e-9), 1 / 2.4) - 0.055)


def poner_iris(malla):
    """Escribe `texturas/gato_iris.png` y la pone como color de los seis materiales del iris (con las UV del ojo). El valor
    por defecto de «Base Color» de cada uno sigue siendo su tono plano: es lo que sale si la textura no llega."""
    carpeta = os.path.join(os.path.dirname(os.path.abspath(BLEND)), "texturas")
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, "gato_iris.png")
    base._guardar(textura_iris().astype(np.float32), ruta, "PNG")
    if os.environ.get("GATO_SIN_IRIS"):
        return
    img = bpy.data.images.load(ruta, check_existing=False)
    img.name = "gato_iris"
    img.pack()
    for i in range(6):
        mat = bpy.data.materials.get(f"Iris{i}")
        if mat is None:
            continue
        nt = mat.node_tree
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.name, tex.image, tex.extension = "Degradado", img, "EXTEND"
        nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    print(f"[iris] {ruta} (64 × 96; en el juego, _BaseMap de Iris0…Iris5 con _BaseColor blanco, sin repetir)")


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


def pesos_tubo(pj, malla, parte, indices, cadena, uniones, seg, tapas=("redonda", "redonda")):
    """Pesos de un tubo (brazo, pierna, cola) a lo largo de una cadena de huesos, ANILLO A ANILLO: todos los vértices de
    un anillo toman el peso que le toca al centro del anillo, así no hay saltos alrededor (proyectando cada vértice sobre
    el hueso más cercano, los del lado de dentro de un codo o de una axila caen unas veces en un hueso y otras en el
    siguiente, y las aristas entre ellos se estiran varias veces su largo: eran los estirones del hombro). La zona de
    mezcla de cada articulación va en metros: `uniones` = [(antes, después)], una por unión de la cadena."""
    segs = [(Vector(pj.huesos[h][0]), Vector(pj.huesos[h][1])) for h in cadena]
    pts = [segs[0][0]] + [b for _a, b in segs]
    acum = [0.0]
    for a, b in zip(pts, pts[1:]):
        acum.append(acum[-1] + (b - a).length)

    def donde(co):
        mejor, sm, dm = 0, 0.0, 1e9
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            ab = b - a
            t = (co - a).dot(ab) / ab.length_squared
            tc = max(0.0, min(1.0, t))
            d = (a + ab * tc - co).length
            if d < dm:
                tt = t if (k == 0 and t < 0) or (k == len(pts) - 2 and t > 1) else tc
                mejor, sm, dm = k, acum[k] + tt * ab.length, d
        return sm

    n0 = parte.n0
    orig, extra = indices[:n0], indices[n0:]
    ini = 1 if tapas[0] == "redonda" else 0
    fin = 1 if tapas[1] != "plana" else 0
    grupos = []
    if (n0 - ini - fin) % seg == 0:
        if ini:
            grupos.append(orig[:1])
        cuerpo_ = orig[ini:n0 - fin]
        grupos += [cuerpo_[i:i + seg] for i in range(0, len(cuerpo_), seg)]
        if fin:
            grupos.append(orig[-1:])
    else:                                   # no cuadra con anillos enteros: cada vértice por su cuenta
        print(f"[aviso] {parte.nombre}: {n0} vértices no son anillos de {seg}")
        grupos = [[i] for i in orig]
    param = {}
    me = malla.data
    for g in grupos:
        c = Vector((0.0, 0.0, 0.0))
        for i in g:
            c += me.vertices[i].co
        sm = donde(c / len(g))
        for i in g:
            param[i] = sm
    if extra:                               # vértices que añadió `pintar` al cortar: el peso del vecino original
        from mathutils import kdtree as _kdt
        kd = _kdt.KDTree(len(orig))
        for i in orig:
            kd.insert(me.vertices[i].co, i)
        kd.balance()
        for i in extra:
            param[i] = param[kd.find(me.vertices[i].co)[1]]
    grupos_v = {h: malla.vertex_groups[h] for h in cadena}
    todos = list(malla.vertex_groups)
    for i, sm in param.items():
        paso = [1.0]
        for j, (antes, despues) in enumerate(uniones):
            paso.append(suave(acum[j + 1] - antes, acum[j + 1] + despues, sm))
        paso.append(0.0)
        for g in todos:
            g.remove([i])
        for k, h in enumerate(cadena):
            w = paso[k] - paso[k + 1]
            if w > 1e-4:
                grupos_v[h].add([i], w, "REPLACE")


huesos_manos(HUESOS)
pj = Personaje("Gato", HUESOS, MATERIALES)
pj.bm.loops.layers.uv.new("UVMap")       # antes de crear nada: añadir una capa de datos invalida las referencias a la malla
if QUE == "maniqui":
    maniqui(pj)
else:
    PARTES = detallado(pj)
INDICES = rematar(pj)
MECHONES_IDX = [([v.index for v in vs if v.is_valid], T(raiz), [a.nombre for a in (anf or [])]) for vs, raiz, anf, _c, _p, _a in MECHONES]
if QUE != "maniqui":
    poner_uv(pj)
rig, malla = pj.construir()
for nombre_, cadena_, ancho_ in [("Torso", ["Hips", "Spine", "Spine1", "Neck"], 0.5),
                                 ("Babero", ["Hips", "Spine", "Spine1", "Neck"], 0.5)]:      # igual que el torso que tiene debajo
    if nombre_ in INDICES:
        pesos_cadena(pj, malla, INDICES[nombre_], cadena_, ancho_)
if QUE != "maniqui" and "cola" in PARTES:
    pesos_tubo(pj, malla, PARTES["cola"], INDICES["Cola"], ["Tail1", "Tail2", "Tail3", "Tail4", "Tail5"],
               [(0.046, 0.044), (0.042, 0.038), (0.036, 0.034), (0.046, 0.052)], seg=20)
    for lado_, L_ in (("Left", "L"), ("Right", "R")):
        pesos_tubo(pj, malla, PARTES[f"brazo{lado_}"], INDICES[f"Brazo{lado_}"], [f"{lado_}Shoulder", f"{lado_}Arm", f"{lado_}ForeArm"],
                   [(0.030, 0.054), (0.030, 0.034)], seg=18)
        pesos_tubo(pj, malla, PARTES[f"pierna{lado_}"], INDICES[f"Pierna{lado_}"], [f"{lado_}UpLeg", f"{lado_}Leg"],
                   [(0.028, 0.028)], seg=16)
        for i_ in range(3):
            pesos_cadena(pj, malla, INDICES[f"Dedo{i_}{lado_}"], [f"Dedos1.{L_}", f"Dedos2.{L_}"], 0.5)
elif QUE == "maniqui":
    for nombre_, cadena_, ancho_ in [("Cola", ["Tail1", "Tail2", "Tail3", "Tail4", "Tail5"], 0.5),
                                     ("BrazoLeft", ["LeftShoulder", "LeftArm", "LeftForeArm"], 0.5),
                                     ("BrazoRight", ["RightShoulder", "RightArm", "RightForeArm"], 0.5),
                                     ("PiernaLeft", ["LeftUpLeg", "LeftLeg"], 0.35), ("PiernaRight", ["RightUpLeg", "RightLeg"], 0.35)]:
        if nombre_ in INDICES:
            pesos_cadena(pj, malla, INDICES[nombre_], cadena_, ancho_)
# Cada mechón toma los pesos del punto del que sale y se mueve entero con él (sin estirarse).
if MECHONES_IDX:
    from mathutils import kdtree as _kd
    _arboles = {}
    for _idx, _raiz, _anf in MECHONES_IDX:
        clave_ = tuple(_anf)
        if clave_ not in _arboles:
            ids_ = [i for n_ in _anf for i in INDICES.get(n_, [])]
            kd_ = _kd.KDTree(len(ids_))
            for i in ids_:
                kd_.insert(malla.data.vertices[i].co, i)
            kd_.balance()
            _arboles[clave_] = kd_
        _co, i0_, _d = _arboles[clave_].find(_raiz)
        pesos_ = [(malla.vertex_groups[g.group], g.weight) for g in malla.data.vertices[i0_].groups]
        for g in malla.vertex_groups:
            g.remove(_idx)
        for g, w in pesos_:
            g.add(_idx, w, "REPLACE")
if QUE != "maniqui":
    poner_trama(malla)
    poner_iris(malla)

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


LISO_SIN = ("Mano", "Dedo", "Pulgar")      # piezas que no cuentan como apoyo de los accesorios (además de los mechones)


def cuerpo_liso(malla):
    """Copia de la malla sin los mechones ni las manos, con su esqueleto. Los accesorios se apoyan en ella: su módulo
    decide si un punto está dentro del cuerpo por la normal de la cara más cercana y lo saca por ahí. Los mechones (conos
    abiertos que montan sobre la malla) y los dedos (la mano derecha cuelga, en reposo, justo donde va el bolso) le dan
    falsos «dentro»: la correa y el bolso salían despedidos. Sin ellos monta igual que sobre el cuerpo de la ronda 1
    (correa de 844 vértices, bolso sin tocar el cuerpo). El pelo de las zonas que tapan no lleva mechones."""
    ob = malla.copy()
    ob.data = malla.data.copy()
    ob.name = "_cuerpo_liso"
    bpy.context.scene.collection.objects.link(ob)
    bm_ = bmesh.new()
    bm_.from_mesh(ob.data)
    bm_.verts.ensure_lookup_table()
    fuera_ = {i for idx_, _r, _a in MECHONES_IDX for i in idx_}
    for pref_ in list(LISO_SIN) + [x for x in os.environ.get("GATO_LISO_SIN", "").split(",") if x]:
        for nombre_p, ids_ in INDICES.items():
            if nombre_p.startswith(pref_):
                fuera_.update(ids_)
    bmesh.ops.delete(bm_, geom=[bm_.verts[i] for i in fuera_], context="VERTS")
    bm_.to_mesh(ob.data)
    bm_.free()
    bpy.context.view_layer.update()
    return ob


def quitar_liso():
    global CUERPO_LISO
    if CUERPO_LISO is not None:
        me_ = CUERPO_LISO.data
        bpy.data.objects.remove(CUERPO_LISO)
        bpy.data.meshes.remove(me_)
        CUERPO_LISO = None


ACCESORIOS, acc, CUERPO_LISO = {}, None, None
if QUE != "maniqui" and not os.environ.get("GATO_SIN_ACCESORIOS"):
    try:
        if os.environ.get("GATO_ACCESORIOS_DIR"):      # otra copia del módulo (una versión congelada, para comparar)
            sys.path.insert(0, os.environ["GATO_ACCESORIOS_DIR"])
        import gato_accesorios as acc
        _m = acc.cargar_medidas()
        CUERPO_LISO = cuerpo_liso(malla)
        if os.environ.get("GATO_DEPURA"):
            for o_ in (malla, CUERPO_LISO):
                dg_ = bpy.context.evaluated_depsgraph_get()
                me_ = o_.evaluated_get(dg_).to_mesh()
                cs_ = [o_.matrix_world @ v.co for v in me_.vertices]
                print(f"[depura] {o_.name}: {len(cs_)} vértices, {len(me_.polygons)} caras, x {min(c.x for c in cs_):.3f}…{max(c.x for c in cs_):.3f}, "
                      f"y {min(c.y for c in cs_):.3f}…{max(c.y for c in cs_):.3f}, z {min(c.z for c in cs_):.3f}…{max(c.z for c in cs_):.3f}")
        ACCESORIOS = acc.accesorios(_m, acc.Cuerpo([CUERPO_LISO]))
        acc.montar(rig, list(ACCESORIOS.values()), acc.huesos_accesorios(_m))
        for nombre_, (n_, tot_, hondo_) in atraviesa(ACCESORIOS.values(), CUERPO_LISO).items():
            print(f"[accesorios] {nombre_}: {n_} de {tot_} vértices dentro del cuerpo (hasta {hondo_ * 1000:.1f} mm) en reposo")
    except Exception as e_:           # sin el módulo (o si falla), el cuerpo se entrega igual
        import traceback
        traceback.print_exc()
        print(f"[aviso] accesorios sin montar: {e_}")
        ACCESORIOS = {}
        quitar_liso()

# ---------------------------------------------------------------- cámara y pose de la ilustración

# Cámara en perspectiva ajustada a la ilustración: giro alrededor del gato (negativo = desde su derecha), elevación,
# distancia, punto mirado y focal en píxeles de la referencia. Horizontal y a la altura del vientre: ve los pies algo
# desde arriba y la cabeza algo desde abajo, como la ilustración.
CAM_REF = {"giro": -22.0, "elevacion": 3.0, "distancia": 3.5, "objetivo": (-0.0165, 0.0, 0.400), "focal_px": 4970.0}
if os.environ.get("GATO_CAM"):               # pruebas: «elevacion=8,distancia=3.5,…»
    for _par in os.environ["GATO_CAM"].split(","):
        _k, _v = _par.split("=")
        CAM_REF[_k] = float(_v)

# Pose de la ilustración, de la raíz a las puntas. Cada hueso lleva giros en grados sobre los ejes del armature (como
# los clips), ("cam", (derecha, arriba, hacia la cámara)[, giro propio]): la dirección a la que apunta el hueso vista
# desde la cámara de la referencia, o ("px", (u, v), "lejos" | "cerca"[, giro propio]): el píxel de la ilustración donde
# cae la punta del hueso. Así se mide en la imagen. Con "plano" detrás, el hueso gira sobre sí mismo hasta quedar derecho
# (las plantas de los pies, que al inclinar la pierna se ladean).
# Manos: dirección del hueso (cámara), hacia dónde mira el dorso (cámara) y cuánto se cierran nudillos, falanges y pulgar.
MANO_R = [float(x) for x in os.environ.get("GATO_MANO_R", "0.74,-0.18,0.65,-0.60,0.35,0.72,-10,20,60").split(",")]
MANO_L = [float(x) for x in os.environ.get("GATO_MANO_L", "0.25,-0.95,0.18,0.97,0.15,-0.15,20,30,-10").split(",")]
CABEZA = [float(x) for x in os.environ.get("GATO_CABEZA", "1.5,-10.0,5.0").split(",")]
BRAZO_R = [float(x) for x in os.environ.get("GATO_BRAZO_R", "-0.55,-0.52,0.66,0.80,0.28,0.56").split(",")]
BRAZO_L = [float(x) for x in os.environ.get("GATO_BRAZO_L", "0.30,-0.95,0.10,0.58,-0.80,0.15").split(",")]
POLO = [float(x) for x in os.environ.get("GATO_POLO", "180,180").split(",")]
PISA = [float(x) for x in os.environ.get("GATO_PISA", "468,1227,0,812,1201,56").split(",")]
HUNDE = float(os.environ.get("GATO_HUNDE", "0.0078"))
POSE_REF = [
    ("loc", (0.0, 0.0, -HUNDE)),
    ("Spine", {"Y": 1.5}), ("Spine1", {"Y": 1.5}), ("Head", dict(zip("XYZ", CABEZA))), ("Oreja.L", {"Y": 5.0}),
    ("RightArm", ("cam", tuple(BRAZO_R[0:3]))), ("RightForeArm", ("cam", tuple(BRAZO_R[3:6]))),
    ("RightHand", ("cam", tuple(MANO_R[0:3]), ("mira", tuple(marco_mano(-1)[2]), tuple(MANO_R[3:6])))),
    ("LeftArm", ("cam", tuple(BRAZO_L[0:3]))), ("LeftForeArm", ("cam", tuple(BRAZO_L[3:6]))),
    ("LeftHand", ("cam", tuple(MANO_L[0:3]), ("mira", tuple(marco_mano(1)[2]), tuple(MANO_L[3:6])))),
    ("pisa", ("Right", PISA[0:2], PISA[2])), ("pisa", ("Left", PISA[3:5], PISA[5])),
    # La cola (ronda 2): los dos últimos huesos van casi en el plano de la imagen, como en la ilustración, donde la
    # punta se ve de lado (antes el último apuntaba 54° hacia la cámara y la punta clara se veía de frente, como una
    # bola pegada a una cola fina). Lo que la cola tiene de más larga que su dibujo se lo lleva el arranque, hacia atrás.
    ("Tail1", ("px", (482, 998), "lejos")), ("Tail2", ("px", (410, 1035), "lejos")),
    ("Tail3", ("px", (298, 1052), "cerca")), ("Tail4", ("px", (205, 1016), "cerca")),
    ("Tail5", ("px", (191, 950), "cerca")),
    # Las manos: la derecha, en puño contra el pecho; la izquierda cuelga algo más cerrada que en reposo.
    ("Dedos1.R", ("dedo", MANO_R[6])), ("Dedos2.R", ("dedo", MANO_R[7])), ("Pulgar.R", ("dedo", MANO_R[8])),
    ("Dedos1.L", ("dedo", MANO_L[6])), ("Dedos2.L", ("dedo", MANO_L[7])), ("Pulgar.L", ("dedo", MANO_L[8])),
]

POSE_LOC = next((tuple(v) for h, v in POSE_REF if h == "loc"), (0.0, 0.0, 0.0))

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
    ("cola", (191, 950), "Tail5", tuple(M["cola"][5])),
    ("pelvis", (632, 945), "Hips", (0.0, 0.0, 0.190)),
    ("cuello", (655, 498), "Head", (0.0, 0.0, 0.505)),
] + [(f"moflete{i}_R", px_, "Head", (-MOFLETE[i][0], MOFLETE_Y, MOFLETE[i][1]))
     for i, px_ in enumerate(((358, 338), (338, 387), (388, 461), (438, 481)))] + [
    (f"moflete{i}_L", px_, "Head", (MOFLETE[i][0], MOFLETE_Y, MOFLETE[i][1])) for i, px_ in ((1, (922, 337)), (2, (902, 412)), (3, (865, 437)))]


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


PIE_APOYO = (0.078, -0.085)        # punto de la planta (reposo, lado izquierdo) que `pisa` lleva al píxel: bajo los dedos


def centro_camara(cam=None):
    """Dónde está la cámara de la referencia. Si la pose baja la cadera (`("loc", …)`), la cámara baja con ella: la
    cámara de `medidas.json` está dada respecto al cuerpo en reposo (así la leen los accesorios)."""
    cam = CAM_REF if cam is None else cam
    _der, _arr, hacia = ejes_camara(cam)
    return T(cam["objetivo"]) + hacia * cam["distancia"] * ESCALA + Vector(POSE_LOC)


def pisar(rig, lado, px, giro_pie, quiet=False):
    """Pierna por cinemática inversa: pone el pie del `lado` plano en el suelo (z = 0), con el punto de apoyo de la
    planta (`PIE_APOYO`) en el píxel `px` de la ilustración y los dedos apuntando `giro_pie` grados a la derecha de la
    imagen respecto a «hacia la cámara». La pierna no se estira: si no llega, queda recta hacia el tobillo y se avisa de
    cuánto falta; si sobra, dobla la rodilla hacia donde apunta el pie."""
    s = 1.0 if lado == "Left" else -1.0
    der, arr, hacia = ejes_camara()
    C = centro_camara()
    up, lo, ft, toe = (rig.pose.bones[f"{lado}{n}"] for n in ("UpLeg", "Leg", "Foot", "ToeBase"))
    for b in (up, lo, ft, toe):
        b.rotation_quaternion = Quaternion()
        b.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    dr = (der * (px[0] - REF_W / 2) + arr * (REF_H / 2 - px[1])) / CAM_REF["focal_px"] - hacia
    G = C + dr * (-C.z / dr.z)
    hh = Vector((hacia.x, hacia.y, 0.0)).normalized()
    a = math.radians(giro_pie)
    d = hh * math.cos(a) + der * math.sin(a)
    Rz = Matrix.Rotation(math.atan2(d.x, -d.y), 3, "Z")
    apoyo = T((s * PIE_APOYO[0], PIE_APOYO[1], SUELO_TABLA))
    A = G + Rz @ (ft.bone.head_local - apoyo)
    H = up.matrix.translation.copy()
    L1, L2 = (lo.bone.head_local - up.bone.head_local).length, (ft.bone.head_local - lo.bone.head_local).length
    v = A - H
    falta = v.length - (L1 + L2)
    dist = min(v.length, L1 + L2 - 1e-6)
    u = v.normalized()
    a_ = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist)
    h_ = math.sqrt(max(0.0, L1 * L1 - a_ * a_))
    # Hacia dónde se dobla la pierna si sobra largo: `POLO` grados desde la dirección de los dedos (0 = rodilla hacia
    # delante; ±180 = hacia el talón, como el corvejón de un gato).
    polo = Matrix.Rotation(math.radians(POLO[0 if lado == "Right" else 1]), 3, "Z") @ d
    polo = polo - u * polo.dot(u)
    polo = polo.normalized() if polo.length > 1e-6 else Vector((0, -1, 0))
    K = H + u * a_ + polo * h_
    for b, meta in ((up, K), (lo, H + u * dist)):
        bpy.context.view_layer.update()
        m0 = b.matrix.to_3x3()
        q = (m0 @ Vector((0, 1, 0))).rotation_difference((meta - b.matrix.translation).normalized())
        q0 = m0.to_quaternion()
        b.rotation_quaternion = q0.inverted() @ q @ q0
    bpy.context.view_layer.update()
    ft.matrix = Matrix.Translation(ft.matrix.translation) @ (Rz @ ft.bone.matrix_local.to_3x3()).to_4x4()
    ft.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    if not quiet:
        print(f"[pisa] {lado}: tobillo a ({v.dot(der):+.3f} der, {v.dot(hh):+.3f} a cámara, {v.z:+.3f}) de la cadera; "
              f"{'faltan' if falta > 0 else 'sobran'} {abs(falta) * 1000:.1f} mm de pierna; rodilla doblada {math.degrees(2 * math.atan2(h_, a_)) if a_ > 0 else 0:.0f}°; "
              f"el tobillo queda a z {ft.matrix.translation.z:.4f} (reposo {ft.bone.head_local.z:.4f})")


def poner_pose(rig, pose):
    """Pone una pose: lista ordenada [(hueso, giros)] (o dict de giros, como los clips)."""
    reposo_rig(rig)
    der, arr, hacia = ejes_camara()
    for hueso, giros in (pose.items() if isinstance(pose, dict) else pose):
        if hueso == "loc":
            h = rig.pose.bones["Hips"]
            h.location = h.bone.matrix_local.to_quaternion().inverted() @ Vector(giros)
        elif hueso == "pisa":
            pisar(rig, *giros)
        elif isinstance(giros, dict):
            b = rig.pose.bones[hueso]
            b.rotation_quaternion = base._giro_local(b, giros)
        elif giros[0] == "dedo":
            # Cierra (grados positivos) o abre un dedo sobre su eje de reposo (`EJE_DEDO`).
            b = rig.pose.bones[hueso]
            r0 = b.bone.matrix_local.to_quaternion()
            b.rotation_quaternion = r0.inverted() @ Quaternion(Vector(EJE_DEDO[hueso]), math.radians(giros[1])) @ r0
        else:
            b = rig.pose.bones[hueso]
            b.rotation_quaternion = Quaternion()
            bpy.context.view_layer.update()
            if giros[0] == "px":
                # La punta del hueso cae en ese píxel de la ilustración: de los dos puntos del rayo que quedan a un hueso
                # de distancia de la articulación, el de detrás («lejos») o el de delante («cerca»).
                C = centro_camara()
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
                elif isinstance(extra, (tuple, list)) and extra[0] == "mira":
                    # ("mira", vector del reposo, (derecha, arriba, a cámara)): gira el hueso sobre sí mismo hasta que ese
                    # vector (el dorso de la mano) mire lo más posible hacia esa dirección de la cámara.
                    bpy.context.view_layer.update()
                    r_ = (b.matrix @ b.bone.matrix_local.inverted()).to_3x3()
                    eje = (b.matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
                    ahora = r_ @ Vector(extra[1])
                    ahora = (ahora - eje * ahora.dot(eje)).normalized()
                    meta = der * extra[2][0] + arr * extra[2][1] + hacia * extra[2][2]
                    meta = meta - eje * meta.dot(eje)
                    if meta.length > 1e-4:
                        meta.normalize()
                        b.rotation_quaternion = b.rotation_quaternion @ Quaternion((0, 1, 0), math.atan2(eje.dot(ahora.cross(meta)), ahora.dot(meta)))
                elif isinstance(extra, str) and extra.startswith("suelo"):
                    # Baja el hueso hasta la altura que tiene en reposo: el pie pisa el suelo. Al abrir las piernas como
                    # en la ilustración los pies suben (5–12 mm): con las caderas donde están, las piernas del modelo
                    # no llegan. La pierna se estira ese poco SOLO en esta pose; ver «lo que sigue distinto».
                    bpy.context.view_layer.update()
                    m_ = b.matrix.copy()
                    m_.translation.z -= (b.head.z - b.bone.head_local.z) * (float(extra.split(":")[1]) if ":" in extra else 1.0)
                    b.matrix = m_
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
    ob.location = centro_camara(cam)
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
    C = centro_camara(cam)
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
    der_, arr_, hac_ = ejes_camara()
    for s_, lado_ in ((1, "Left"), (-1, "Right")) if os.environ.get("GATO_DEPURA") else ():
        _W, d_, dorso_, fila_, _palma, _eje = marco_mano(s_)
        b_ = rig.pose.bones[f"{lado_}Hand"]
        R_ = (b_.matrix @ b_.bone.matrix_local.inverted()).to_3x3()
        print(f"[manos] {lado_}: " + "  ".join(f"{n_} ({(R_ @ v_).dot(der_):+.2f}, {(R_ @ v_).dot(arr_):+.2f}, {(R_ @ v_).dot(hac_):+.2f})"
                                               for n_, v_ in (("hueso", d_), ("dorso", dorso_), ("pulgar", fila_))) + "  (derecha, arriba, a cámara)")
    for h_ in ("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase") if os.environ.get("GATO_DEPURA") else ():
        b_ = rig.pose.bones[h_]
        print(f"[pies] {h_}: cabeza z {b_.head.z:+.4f} (reposo {b_.bone.head_local.z:+.4f}), cola z {b_.tail.z:+.4f} (reposo {b_.bone.tail_local.z:+.4f})")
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
    comparar_colores(tmp, os.path.join(carpeta, f"{prefijo}_colores.jpg"))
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
    C = centro_camara()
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


# ---------------------------------------------------------------- colores uno junto al otro y vista a tamaño de juego

# Dónde se mide cada color en la ilustración (x, y, ancho, alto): centros de cada zona, lejos del contraluz naranja.
MUESTRAS_COLOR = [
    ("PelajeClaro", "hocico", (690, 402, 14, 14)), ("PelajeClaro", "babero", (694, 752, 30, 30)),
    ("PelajeClaro2", "punta cola", (165, 905, 60, 50)), ("PelajeClaro2", "bajo babero", (690, 900, 24, 20)),
    ("PelajeClaro3", "dedos pie", (440, 1175, 70, 22)), ("Pelaje", "frente", (636, 236, 26, 22)),
    ("Pelaje", "brazo", (516, 656, 26, 22)), ("Oreja", "oreja", (396, 146, 26, 22)), ("Ojos", "ojo", (546, 322, 12, 12)),
    ("Iris5", "iris abajo", (602, 350, 14, 8)), ("Iris2", "iris medio", (584, 318, 10, 8)), ("Nariz", "nariz", (736, 351, 8, 5)),
]


def _rotular(ruta, textos, y0, paso_x, x0=4, tam=13):
    """Rótulos con ImageMagick, si está: [(texto, columna)] a partir de x0 + columna·paso_x, en la fila y0."""
    import shutil
    import subprocess
    if not shutil.which("magick"):
        return
    orden = ["magick", ruta, "-fill", "#f0ece8", "-pointsize", str(tam)]
    for texto, col, fila in textos:
        orden += ["-annotate", f"+{x0 + col * paso_x}+{y0 + fila * (tam + 3)}", texto]
    subprocess.run(orden + ["-quality", "92", ruta], check=False)


def comparar_colores(render_x1, salida, lado=96):
    """Cada color de la ilustración junto al del material, SIN luz. Tres filas por muestra: el recorte de la ilustración
    (centro de la zona, lejos del contraluz), el color plano del material (sRGB tal cual) y el mismo recorte del render.
    Debajo, los valores (mediana). Es la prueba de que un color es el medido y de cuánto lo mueve la luz del estudio."""
    ref = base._leer(REF_PNG)[:, :, :3]
    r = base._sobre_fondo(base._leer(render_x1), (120, 112, 128))
    n = len(MUESTRAS_COLOR)
    sep = 10
    lienzo = np.ones((lado * 3 + 2 * 4 + 72, n * (lado + sep) + sep, 3), dtype=np.float32) * 0.13
    textos = []

    def srgb(c):
        c = np.clip(np.asarray(c, dtype=np.float64), 0, 1)
        return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)

    def hx(c):
        return "#" + "".join(f"{int(round(float(v) * 255)):02x}" for v in c)
    for i, (clave, nombre, (x, y, w, h)) in enumerate(MUESTRAS_COLOR):
        if clave not in MATERIALES:
            continue
        x0 = sep + i * (lado + sep)
        a, b = ref[y:y + h, x:x + w], r[y:y + h, x:x + w]
        fy, fx = (np.arange(lado) * h) // lado, (np.arange(lado) * w) // lado
        col = srgb(MATERIALES[clave][0] if isinstance(MATERIALES[clave][0], (tuple, list)) else MATERIALES[clave])
        lienzo[0:lado, x0:x0 + lado] = a[fy][:, fx]
        lienzo[lado + 4:2 * lado + 4, x0:x0 + lado] = col
        lienzo[2 * lado + 8:3 * lado + 8, x0:x0 + lado] = b[fy][:, fx]
        ma, mb = np.median(a.reshape(-1, 3), axis=0), np.median(b.reshape(-1, 3), axis=0)
        print(f"[colores] {clave:<12} {nombre:<11} ilustración {hx(ma)}  material {hx(col)}  render {hx(mb)}")
        textos += [(f"{nombre}", i, 0), (f"il. {hx(ma)}", i, 1), (f"mat {hx(col)}", i, 2), (f"rend {hx(mb)}", i, 3)]
    base._guardar(lienzo, salida)
    _rotular(salida, [(t, c, f) for t, c, f in textos], lado * 3 + 22, lado + sep, x0=sep, tam=12)


# El juego: Dibujo.shader (rampa suave entre el tono de sombra y el de luz según la normal, sombra arrojada) y el contorno
# de Bordes.shader (un píxel se perfila si algún vecino queda más de 12 cm detrás). Valores de PixelArt.cs y CharacterMat.
JUEGO_SOMBRA = (0.6, 0.5, 0.62)          # _ShadeColor de los personajes
JUEGO_UMBRAL, JUEGO_RAMPA = 0.05, 0.465  # _ShadeThreshold y _LightWrap + _ShadeSoftness
JUEGO_TINTA, JUEGO_TINTA_FUERZA, JUEGO_SALTO, JUEGO_TINTA_PX = (41, 26, 18), 0.65, 0.12, 1.5
JUEGO_PX_M_1080 = 1080 / 9.5             # la cámara ISO enseña 9,5 m de alto
JUEGO_FONDO = (104, 124, 84)             # hierba del juego a la sombra, para ver el contorno sobre algo


def _material_juego(orig, sol):
    """Copia del material con la tinta del juego (emisión): color × rampa(normal · luz) × sombra arrojada."""
    mat = bpy.data.materials.new("_juego_" + orig.name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    bsdf = orig.node_tree.nodes.get("Principled BSDF")
    col = tuple(bsdf.inputs["Base Color"].default_value)[:3]
    brillo = bsdf.inputs["Emission Strength"].default_value
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    punto = nt.nodes.new("ShaderNodeVectorMath")
    punto.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], punto.inputs[0])
    punto.inputs[1].default_value = sol
    rampa = nt.nodes.new("ShaderNodeMapRange")
    rampa.interpolation_type = "SMOOTHSTEP"
    rampa.inputs["From Min"].default_value, rampa.inputs["From Max"].default_value = JUEGO_UMBRAL - JUEGO_RAMPA, JUEGO_UMBRAL + JUEGO_RAMPA
    nt.links.new(punto.outputs["Value"], rampa.inputs["Value"])
    difuso = nt.nodes.new("ShaderNodeBsdfDiffuse")
    difuso.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    difuso.inputs["Normal"].default_value = sol
    a_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(difuso.outputs[0], a_rgb.inputs[0])
    total = nt.nodes.new("ShaderNodeMath")
    total.operation = "MULTIPLY"
    total.use_clamp = True
    nt.links.new(rampa.outputs["Result"], total.inputs[0])
    nt.links.new(a_rgb.outputs["Color"], total.inputs[1])
    mezcla = nt.nodes.new("ShaderNodeMix")
    mezcla.data_type = "RGBA"
    mezcla.inputs["A"].default_value = (*[c * k for c, k in zip(col, JUEGO_SOMBRA)], 1.0)
    mezcla.inputs["B"].default_value = (*col, 1.0)
    nt.links.new(total.outputs[0], mezcla.inputs["Factor"])
    salida_col = mezcla.outputs["Result"]
    trama = orig.node_tree.nodes.get("Trama")
    if trama is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = trama.image
        tex.interpolation = trama.interpolation
        por = nt.nodes.new("ShaderNodeMix")
        por.data_type = "RGBA"
        por.blend_type = "MULTIPLY"
        por.inputs["Factor"].default_value = 1.0
        nt.links.new(salida_col, por.inputs["A"])
        nt.links.new(tex.outputs["Color"], por.inputs["B"])
        escala_n = orig.node_tree.nodes.get("TramaMedia")
        salida_col = por.outputs["Result"]
        if escala_n is not None:
            esc = nt.nodes.new("ShaderNodeVectorMath")
            esc.operation = "SCALE"
            esc.inputs["Scale"].default_value = escala_n.inputs["Scale"].default_value
            nt.links.new(salida_col, esc.inputs[0])
            salida_col = esc.outputs["Vector"]
    emision = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(salida_col, emision.inputs["Color"])
    if brillo > 0:
        emision.inputs["Strength"].default_value = 1.0 + brillo
    fin = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(emision.outputs[0], fin.inputs["Surface"])
    return mat


def _material_profundidad(lejos=50.0):
    mat = bpy.data.materials.new("_profundidad")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    cam = nt.nodes.new("ShaderNodeCameraData")
    div = nt.nodes.new("ShaderNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = lejos
    nt.links.new(cam.outputs["View Z Depth"], div.inputs[0])
    emision = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(div.outputs[0], emision.inputs["Color"])
    fin = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(emision.outputs[0], fin.inputs["Surface"])
    return mat


def _tinta(color, prof, px):
    """Contorno de Bordes.shader sobre `color` (sRGB, alto × ancho × 3) con la profundidad en metros (`prof`)."""
    d = 0.7071
    h, w = prof.shape
    detras, suma = np.zeros_like(prof), np.zeros_like(prof)
    relleno = int(math.ceil(px)) + 1
    ancha = np.pad(prof, relleno, mode="edge")
    for (ox, oy) in ((-1, 0), (1, 0), (0, -1), (0, 1), (-d, -d), (d, d), (d, -d), (-d, d)):
        dx, dy = int(round(ox * px)), int(round(oy * px))
        salto = ancha[relleno + dy:relleno + dy + h, relleno + dx:relleno + dx + w] - prof
        detras = np.maximum(detras, salto)
        suma += salto
    f = ((detras > JUEGO_SALTO) & (suma > JUEGO_SALTO)).astype(np.float64)
    borde = np.pad(f, 1, mode="edge")
    suave_ = f.copy()
    for (dx, dy) in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        suave_ += borde[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] * 0.5
    suave_ = (np.clip(suave_ / 2.0, 0.0, 1.0) * JUEGO_TINTA_FUERZA)[:, :, None]
    lin = np.where(color <= 0.04045, color / 12.92, ((color + 0.055) / 1.055) ** 2.4)
    lin = lin * (1.0 - suave_) + np.array(base.color(JUEGO_TINTA))[None, None, :] * suave_
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.maximum(lin, 1e-9), 1 / 2.4) - 0.055).astype(np.float32)


def vista_juego(estudio, rig, malla, carpeta, alto_gato=120, sobre=4):
    """El gato como lo enseña el juego y a su tamaño: unos `alto_gato` píxeles de alto, tinta en dos tonos y contorno.
    Fila de arriba a tamaño real y debajo ampliada ×4 sin suavizar. Columnas: la ilustración reducida a ese tamaño, el
    modelo con su cámara y su pose, y la cámara del juego (ortográfica, 35° de picado) de frente, de tres cuartos, de
    lado y de espaldas en reposo. Se renderiza a ×`sobre` y se reduce promediando (lo que hacen el antialias y los
    mipmaps del juego): si los mechones o la trama se vuelven ruido, aquí se ve."""
    os.makedirs(carpeta, exist_ok=True)
    sc = bpy.context.scene
    capa = bpy.context.view_layer
    fondo = np.array(JUEGO_FONDO, dtype=np.float32) / 255.0
    # Luz del juego: un sol que da 1 de frente (energía π) y nada más; el mundo, negro, para que la sonda de sombra sea 0 o 1.
    bg = sc.world.node_tree.nodes["Background"]
    mundo0 = bg.inputs["Strength"].default_value
    bg.inputs["Strength"].default_value = 0.0
    for lo in estudio.luces:
        lo.hide_render = True
    sol_d = bpy.data.lights.new("_SolJuego", "SUN")
    sol_d.energy, sol_d.angle = math.pi, math.radians(4.0)
    sol = bpy.data.objects.new("_SolJuego", sol_d)
    estudio.coleccion.objects.link(sol)
    originales = list(malla.data.materials)
    prof_mat = _material_profundidad()
    muestras0 = sc.eevee.taa_render_samples
    gi0 = sc.eevee.use_fast_gi
    sc.eevee.use_fast_gi = False

    def sacar(nombre, preparar, px_m):
        """Render de color a ×sobre (reducido) y profundidad a ×1; devuelve la imagen compuesta sobre el fondo."""
        g = preparar(sobre)
        # El sol, delante, arriba y a la izquierda de la imagen, gira con la cámara.
        d = Vector((math.sin(g + math.radians(-35.0)) * math.cos(math.radians(50.0)),
                    -math.cos(g + math.radians(-35.0)) * math.cos(math.radians(50.0)), math.sin(math.radians(50.0))))
        sol.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        juego = [_material_juego(m_, d) for m_ in originales]
        for i, m_ in enumerate(juego):
            malla.data.materials[i] = m_
        ruta = os.path.join(carpeta, f"_juego_{nombre}.png")
        sc.render.filepath = ruta
        bpy.ops.render.render(write_still=True)
        a = base._leer(ruta)
        hh, ww = a.shape[0] // sobre, a.shape[1] // sobre
        a = a[:hh * sobre, :ww * sobre].reshape(hh, sobre, ww, sobre, 4).mean(axis=(1, 3))
        for i, m_ in enumerate(originales):
            malla.data.materials[i] = m_
        for m_ in juego:
            bpy.data.materials.remove(m_)
        preparar(1)
        capa.material_override = prof_mat
        sc.eevee.taa_render_samples = 1
        sc.render.image_settings.file_format = "OPEN_EXR"
        sc.render.image_settings.color_depth = "32"
        exr = os.path.join(carpeta, f"_juego_{nombre}.exr")
        sc.render.filepath = exr
        bpy.ops.render.render(write_still=True)
        capa.material_override = None
        sc.eevee.taa_render_samples = muestras0
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_depth = "8"
        p = base._leer(exr)
        prof = np.where(p[:hh, :ww, 3] > 0.5, p[:hh, :ww, 0].astype(np.float64) * 50.0, 1000.0)
        os.remove(exr)
        os.remove(ruta)
        alfa = a[:, :, 3:4]
        rgb = np.where(alfa > 1e-4, a[:, :, :3] / np.maximum(alfa, 1e-4), 0.0)       # el render sale premultiplicado
        color = rgb * alfa + fondo * (1 - alfa)
        return _tinta(color.astype(np.float64), prof, max(1.0, JUEGO_TINTA_PX * px_m / JUEGO_PX_M_1080))

    celdas = []
    # 1) La ilustración reducida: el gato mide 1206 px de alto en ella.
    k = alto_gato / 1206.0
    ref = base._leer(REF_PNG)[:, :, :3]
    hh, ww = int(round(REF_H * k)), int(round(REF_W * k))
    ys = np.minimum((np.arange(hh + 1) / k).astype(int), REF_H)
    xs = np.minimum((np.arange(ww + 1) / k).astype(int), REF_W)
    peq = np.zeros((hh, ww, 3), dtype=np.float32)
    for j in range(hh):
        for i in range(ww):
            peq[j, i] = ref[ys[j]:max(ys[j + 1], ys[j] + 1), xs[i]:max(xs[i + 1], xs[i] + 1)].reshape(-1, 3).mean(axis=0)
    celdas.append(peq)
    # 2) El modelo con la cámara y la pose de la ilustración, a ese mismo tamaño.
    poner_pose(rig, POSE_REF)
    if acc is not None and hasattr(acc, "colgar_campanita") and "Campanita" in rig.pose.bones:
        acc.colgar_campanita(rig)

    def cam_ref(esc):
        camara_ref(estudio)
        sc.render.resolution_x, sc.render.resolution_y = ww * esc, hh * esc
        return math.radians(CAM_REF["giro"])
    celdas.append(sacar("ref", cam_ref, 1420.0 * k))
    # 3) La cámara del juego: ortográfica, 35° de picado; el gato en pie ocupa `alto_gato` px.
    px_m = alto_gato / (0.838 * math.cos(math.radians(35.0)) + 0.12)
    an, al = int(alto_gato * 1.25), int(alto_gato * 1.22)
    for nombre, giro, pose in (("pose", -25.0, POSE_REF), ("frente", 0.0, None), ("tresc", -40.0, None), ("lado", -90.0, None),
                               ("espalda", 160.0, None)):
        if pose is None:
            reposo_rig(rig)
        else:
            poner_pose(rig, pose)
            if acc is not None and hasattr(acc, "colgar_campanita") and "Campanita" in rig.pose.bones:
                acc.colgar_campanita(rig)

        def cam_juego(esc, giro=giro, nombre=nombre):
            sc.camera = estudio.cam
            estudio.vista("", an * esc, al * esc, px_m * esc, suelo_px=al * esc * 0.93, giro=giro, elevacion=35.0,
                          centro=(0.0, 0.10 if nombre in ("lado",) else 0.0), renderizar=False)
            return math.radians(giro)
        celdas.append(sacar(nombre, cam_juego, px_m))
    reposo_rig(rig)
    bg.inputs["Strength"].default_value = mundo0
    sc.eevee.use_fast_gi = gi0
    for lo in estudio.luces:
        lo.hide_render = False
    bpy.data.objects.remove(sol)
    bpy.data.materials.remove(prof_mat)
    alto = max(c.shape[0] for c in celdas)
    fila = []
    for c in celdas:
        if c.shape[0] < alto:
            c = np.concatenate([np.ones((alto - c.shape[0], c.shape[1], 3), dtype=np.float32) * fondo, c], axis=0)
        fila += [c, np.ones((alto, 3, 3), dtype=np.float32) * 0.1]
    fila = np.concatenate(fila[:-1], axis=1)
    base._guardar(fila, os.path.join(carpeta, "juego_gato.png"), "PNG")
    grande = np.repeat(np.repeat(fila, 4, axis=0), 4, axis=1)
    margen = np.ones((alto + 12, grande.shape[1], 3), dtype=np.float32) * 0.1
    margen[6:6 + alto, 6:6 + fila.shape[1]] = fila
    base._guardar(np.concatenate([margen, grande], axis=0), os.path.join(carpeta, "juego_gato_x4.png"), "PNG")
    print(f"[juego] {os.path.join(carpeta, 'juego_gato_x4.png')}: gato de {alto_gato} px, {px_m:.0f} px/m "
          f"(a 1080p son {JUEGO_PX_M_1080:.0f} px/m: {alto_gato * JUEGO_PX_M_1080 / px_m:.0f} px), contorno de "
          f"{max(1.0, JUEGO_TINTA_PX * px_m / JUEGO_PX_M_1080):.1f} px")


def vistas_detalle_reposo(estudio, rig, carpeta, zonas=None):
    """Primeros planos en reposo, desde cuatro lados, de las zonas que la comparación con la ilustración solo enseña
    desde un punto: manos, pies, punta de la cola y cabeza. Una tira por zona: `detalle_<zona>.jpg`."""
    os.makedirs(carpeta, exist_ok=True)
    reposo_rig(rig)
    bpy.context.scene.camera = estudio.cam
    todas = {"mano": ((0.139, -0.012, 0.236), 3300.0, 440, (0.0, -60.0, -120.0, 180.0, 90.0, 22.0)),
             "pie": ((0.079, -0.030, 0.045), 3200.0, 440, (0.0, -45.0, -90.0, 180.0)),
             "cola": ((0.0, 0.300, 0.255), 1900.0, 520, (0.0, -60.0, -90.0, 180.0)),
             "cabeza": ((0.0, 0.0, 0.660), 1150.0, 600, (0.0, -45.0, -90.0, -135.0, 180.0))}
    for nombre, (c, px_m, lado, giros) in todas.items():
        if zonas and nombre not in zonas:
            continue
        rutas = []
        c = T(c)
        for i, g in enumerate(giros):
            ruta = os.path.join(carpeta, f"_det_{nombre}_{i}.png")
            estudio.vista(ruta, lado, lado, px_m, centro=(c.x, c.y), objetivo_z=c.z, giro=g, elevacion=8.0)
            rutas.append(ruta)
        tira(rutas, os.path.join(carpeta, f"detalle_{nombre}.jpg"), fondo=(120, 112, 128))
        for r_ in rutas:
            os.remove(r_)


def orbita_pose(estudio, rig, carpeta, hueso, px_m=3000.0, lado=440, giros=(-22.0, -75.0, 30.0, 100.0), elevaciones=(3.0, 55.0)):
    """Primeros planos de un hueso CON LA POSE de la ilustración, desde varios lados (el primero, la dirección de su
    cámara): para ver cómo queda de verdad una mano o un pie que la comparación solo enseña desde un punto.
    `GATO_ORBITA=<hueso>[:px_por_m]` con `ref`."""
    os.makedirs(carpeta, exist_ok=True)
    poner_pose(rig, POSE_REF)
    bpy.context.scene.camera = estudio.cam
    c = rig.matrix_world @ rig.pose.bones[hueso].tail
    rutas = []
    for e in elevaciones:
        for i, g in enumerate(giros):
            ruta = os.path.join(carpeta, f"_orb_{hueso}_{int(e)}_{i}.png")
            estudio.vista(ruta, lado, lado, px_m, centro=(c.x, c.y), objetivo_z=c.z, giro=g, elevacion=e)
            rutas.append(ruta)
    tira(rutas, os.path.join(carpeta, f"orbita_{hueso}.jpg"), fondo=(120, 112, 128), columnas=len(giros))
    for r_ in rutas:
        os.remove(r_)
    reposo_rig(rig)


def _pose_para_medidas():
    """La pose de `POSE_REF` con solo lo que entiende `gato_accesorios.poner_pose`: giros en grados, "cam" y "px" sobre
    huesos del esqueleto, con sus extras numéricos y "plano". Fuera quedan "loc", "pisa", "dedo" y los extras "mira"."""
    out = []
    for h, v in POSE_REF:
        if h not in HUESOS:
            continue
        if isinstance(v, dict):
            out.append([h, v])
        elif v[0] in ("cam", "px"):
            n = 2 if v[0] == "cam" else 3
            out.append([h, [v[0]] + [list(x) if isinstance(x, (tuple, list)) else x for x in v[1:n]]
                        + [x for x in v[n:] if isinstance(x, (int, float)) or x == "plano"]])
    return out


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
        "radios_cola": {"valores": [round(r * E, 4) for r in RADIOS_COLA],
                        "nota": "la cola no es de radio constante: radio en la raíz, en cada unión de sus cinco huesos y en la punta; "
                                "radio_cola es el de media cola"},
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
                       "pose": _pose_para_medidas(),
                       "nota_pose": "giros en grados sobre los ejes del armature, [\"cam\", [derecha, arriba, hacia la cámara], giro propio] "
                                    "o [\"px\", [u, v], \"lejos\"|\"cerca\"]: ver poner_pose en personaje_gato.py. Aquí no van la bajada de "
                                    "la cadera, las piernas (\"pisa\") ni los dedos de POSE_REF: el módulo de accesorios no los entiende"},
        "blend_maniqui": os.path.relpath(blend_maniqui, RAIZ),
    }
    with open(ruta_json, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1, default=lambda o: list(o))
    print(f"[medidas] {ruta_json}")


# ---------------------------------------------------------------- estudio, guardar y vistas

# Luz del estudio, calibrada: neutra (el fondo cálido de las hojas de los otros personajes teñía de rosa el pelo claro y
# lo oscurecía un 20 %) y con la energía justa para que una superficie que mira a la cámara salga con el color de su
# material. Así lo que se compara con la ilustración es el color medido y no el color más la luz del estudio.
LUZ_CLAVE, LUZ_RELLENO, LUZ_MUNDO = [float(x) for x in os.environ.get("GATO_LUZ", "1.1,0.4,0.86").split(",")]
estudio = Estudio(luz=LUZ_CLAVE)
estudio.luces[1].data.energy = LUZ_RELLENO
_bg = bpy.data.worlds["Estudio"].node_tree.nodes["Background"]
_bg.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
_bg.inputs["Strength"].default_value = LUZ_MUNDO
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
    """Con la pose puesta: vértices sin peso y aristas que se estiran o encogen de más respecto al reposo. El cuerpo
    (los primeros `N_CUERPO` vértices) y los accesorios se cuentan aparte; del cuerpo dice además en qué piezas caen."""
    reposo_rig(rig)
    me = malla.data
    sin_peso = sum(1 for v in me.vertices if not v.groups)
    dg = bpy.context.evaluated_depsgraph_get()
    r0 = [v.co.copy() for v in malla.evaluated_get(dg).to_mesh().vertices]
    poner_pose(rig, pose)
    dg = bpy.context.evaluated_depsgraph_get()
    r1 = [v.co.copy() for v in malla.evaluated_get(dg).to_mesh().vertices]
    pieza = {}
    for nombre_p, ids in INDICES.items():
        for i in ids:
            pieza[i] = nombre_p
    cuenta = {"cuerpo": [0, 0, 1.0, {}], "accesorios": [0, 0, 1.0, {}]}
    nombres = {g.index: g.name for g in malla.vertex_groups}
    for e in me.edges:
        a_, b_ = e.vertices
        l0 = (r0[a_] - r0[b_]).length
        if l0 < 0.002:
            continue
        c = cuenta["cuerpo" if max(a_, b_) < N_CUERPO else "accesorios"]
        c[1] += 1
        k = (r1[a_] - r1[b_]).length / l0
        if k > 2.0 or k < 0.5:
            c[0] += 1
            h_ = pieza.get(a_) if max(a_, b_) < N_CUERPO else nombres[max(me.vertices[a_].groups, key=lambda g: g.weight).group]
            h_ = f"{h_} ({'estira' if k > 1 else 'encoge'})"
            c[3][h_] = c[3].get(h_, 0) + 1
            if os.environ.get("GATO_DEBUG_PESOS") and os.environ["GATO_DEBUG_PESOS"] in h_:
                print(f"[dbg] {h_} k={k:.2f} l0={l0 * 1000:.1f} mm  {tuple(round(x, 3) for x in r0[a_])} {tuple(round(x, 3) for x in r0[b_])}  "
                      f"{[(nombres[g.group], round(g.weight, 2)) for g in me.vertices[a_].groups]} {[(nombres[g.group], round(g.weight, 2)) for g in me.vertices[b_].groups]}")
        c[2] = max(c[2], k, 1.0 / max(k, 1e-6))
    print(f"[pesos] {nombre}: {len(me.vertices)} vértices, {sin_peso} sin peso")
    for que, (mal, total, peor, donde) in cuenta.items():
        if total:
            print(f"[pesos]   {que}: {mal} de {total} aristas cambian de largo más del doble (la peor, ×{peor:.2f})"
                  f"{' en ' + str(donde) if donde else ''}")
    reposo_rig(rig)


POSE_EXTREMA = {"LeftArm": {"Y": -95}, "RightArm": {"X": -80}, "RightForeArm": {"X": -70}, "LeftUpLeg": {"X": -60}, "LeftLeg": {"X": 70},
                "Head": {"Z": 30, "X": 10}, "Spine": {"X": 15, "Z": -10}, "Tail1": {"Z": 35}, "Tail2": {"X": 25}, "Tail4": {"X": -30},
                "Oreja.L": {"X": -30}, "Oreja.R": {"Y": -25}}

# Los accesorios se unen a la malla del gato: un solo objeto con todos los materiales, como el Gato.fbx del juego.
TRIS_CUERPO = sum(len(p_.vertices) - 2 for p_ in malla.data.polygons)
N_CUERPO = len(malla.data.vertices)
if ACCESORIOS:
    poner_pose(rig, POSE_REF)
    if hasattr(acc, "colgar_campanita"):
        acc.colgar_campanita(rig)
    for nombre_, (n_, tot_, hondo_) in atraviesa(ACCESORIOS.values(), CUERPO_LISO).items():
        print(f"[accesorios] {nombre_}: {n_} de {tot_} vértices dentro del cuerpo (hasta {hondo_ * 1000:.1f} mm) con la pose")
    reposo_rig(rig)
    quitar_liso()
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
    for h_ in [x for x in os.environ.get("GATO_ORBITA", "").split(",") if x]:
        orbita_pose(estudio, rig, VISTAS, h_.split(":")[0], px_m=float(h_.split(":")[1]) if ":" in h_ else 3000.0)
    if QUE == "todo" or os.environ.get("GATO_REPOSO"):
        vistas_reposo(estudio, rig, VISTAS)
    if QUE == "todo" or os.environ.get("GATO_DETALLE"):
        vistas_detalle_reposo(estudio, rig, VISTAS, (os.environ.get("GATO_DETALLE") or "").split(",") if os.environ.get("GATO_DETALLE", "1") not in ("", "1") else None)
    if QUE == "todo" or os.environ.get("GATO_JUEGO"):
        vista_juego(estudio, rig, malla, VISTAS)
    if QUE == "todo":
        prueba_pesos(rig, malla, POSE_REF, "pose de la ilustración")
        prueba_pesos(rig, malla, POSE_EXTREMA, "pose extrema")
        bpy.context.scene.camera = estudio.cam
        extremo = accion(rig, "_Extremo", 1, {0: POSE_EXTREMA}, False)
        hoja_de_poses(estudio, rig, [(extremo, 0, 0.0), (extremo, 0, -90.0), (extremo, 0, 160.0)], os.path.join(VISTAS, "pesos_extremos.jpg"),
                      px_por_m=520, alto=600, ancho=460)
        bpy.data.actions.remove(extremo)
        comprobar_fbx(os.path.abspath(FBX))
