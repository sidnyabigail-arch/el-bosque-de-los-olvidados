"""Accesorios del gato protagonista (El bosque de los olvidados, H8): bufanda, campanita y bolso con su correa.

Referencia: Art/Gato/conceptos/gato-protagonista-chibi-v2.png (manda) y la v3, pixelada, para leer formas dudosas.
Medidas del cuerpo: Art/Personajes/gato/medidas.json (las escribe Art/scripts/personaje_gato.py, que monta estos
accesorios). Base de geometría: Art/scripts/personaje_base.py (receta y convenciones en Art/Personajes/LEEME.md).
Resumen, medidas y lo que sigue distinto: Art/Personajes/gato/MEDIDAS.md, sección «De accesorios».

Interfaz
--------
    import gato_accesorios as acc
    m = acc.cargar_medidas()                 # medidas.json mezclado con DEFECTO (m["fuente"] dice cuál se leyó)
    cuerpo = acc.Cuerpo([malla_en_reposo])   # superficie del gato EN REPOSO; sin ella, maniquí hecho con las medidas
    objs = acc.accesorios(m, cuerpo, coleccion=None)
    #   {"Gato_Bufanda", "Gato_Bufanda_Cabo", "Gato_Campanita", "Gato_Bolso", "Gato_Correa"} → objeto de malla
    huesos = acc.huesos_accesorios(m)        # {nombre: (cabeza, cola, padre)}: crearlos en el esqueleto

Por separado: `bufanda(m, cuerpo)` → (Gato_Bufanda, Gato_Bufanda_Cabo); `campanita(m, cuerpo)` → Gato_Campanita;
`bolso(m, cuerpo)` → (Gato_Bolso, Gato_Correa). Construyen en reposo, en metros, con los ejes del gato (mira a −Y, su
izquierda es +X, origen en el suelo). Devuelven objetos sueltos (en `coleccion` o en la de la escena), sin padre ni
modificador, con la propiedad `triangulos`: quien los monta los hace hijos del armature, les pone el modificador
Armature (o los une a `Gato_Malla`) y añade los huesos de `huesos_accesorios`. `montar(rig, objs, huesos)` lo hace.

Medidas que lee de medidas.json: `cuello.centro` y `cuello.radio` (las vueltas se escalan con radio / 0,058),
`bolso.normal_cara`, `huesos` (nombres y `posiciones`), `referencia.camara` y `referencia.pose` (solo los giros en grados
del tronco y de la cabeza: Hips, Spine, Spine1, Neck, Head; la de la cabeza, para que las vueltas no la atraviesen en la
pose de la ilustración), y, si no se le da `cuerpo`, `torso_secciones`, `cabeza`, `hombros`, `codos`,
`munecas` y `radio_brazo` para el maniquí. Lo que falte sale de `DEFECTO` (copia de medidas.json del 2026-11-25).

Lo que solo se ve en la ilustración se guarda en píxeles y profundidad (la raíz de `CABO_LARGO`, `CABO_CORTO_IMG`,
`CAMPANITA_IMG`, `BOLSO["pixel"]`, `CORREA_PECHO_IMG`, `CORREA_COSTADO_IMG`) y se pasa a reposo al construir con la
cámara y la pose de medidas.json (`desde_ilustracion`, `rayo_ilustracion`): si cambian la cámara, la pose del tronco o
el cuerpo, los accesorios siguen cayendo donde están en la ilustración.

Grupos de vértices (con los nombres de hueso de medidas.json → huesos):
- Gato_Bufanda: vuelta de abajo `Neck` + `Spine1` (mezcla por distancia), vuelta de arriba `Neck`, cabo corto `Spine1`.
  Las dos vueltas son gordas, con surcos de malla, lóbulos y bultos, y se tocan sin hueco (la de abajo crece donde haga
  falta).
- Gato_Bufanda_Cabo: `Bufanda1`…`Bufanda4` (huesos nuevos en cadena desde `Spine1`; pesos por la s de cada vértice a lo
  largo de la cinta, por tramos iguales que se mezclan con el siguiente). Es una sola cinta (`CABO_LARGO`, `Banda`).
- Gato_Campanita: `Campanita` (hueso nuevo, hijo de `Neck`, de la anilla al centro de la bola). Cuelga a plomo: en
  las vistas posadas, `colgar_campanita(rig)` le quita el giro del cuello; en el juego haría falta lo mismo.
- Gato_Bolso: `Hips`.
- Gato_Correa: `Spine1`, `Spine` y `Hips` (los dos más cercanos, inversa a la cuarta, como la ropa de la base).

Materiales (clave: color sRGB medido en la v2; Unity los llama «Gato <Clave>»): ver `MATERIALES`. La bufanda lleva
además UV («UVMap»: u a lo largo de la tela, v a lo ancho) y la textura de punto `TEXTURA_PUNTO` en los nodos de
`Bufanda` y `BufandaOscura` (ver «punto de la lana»); el color plano del material sigue siendo el de la tabla.

Vistas de comparación con la cámara y la pose de la ilustración, recortes a 2× y 4×, contornos, coincidencia (IoU), el
gato montado de frente, de espalda, de tres cuartos y posado, a tamaño de juego (unos 120 px), el busto de cerca
(`primer_plano.jpg`, para el punto) y la prueba de pesos:
    ~/blender/blender --background --factory-startup --python Art/scripts/gato_accesorios.py -- \
        [carpeta_vistas] [medidas.json] [blend_del_gato] [rapido] [guardar]
Por defecto: Art/Personajes/gato/vistas/accesorios, el medidas.json del gato y el modelo fino más nuevo
(`gato_v<N>.blend`; si no hay, el `blend_maniqui` que cite medidas.json). Del .blend se quitan los accesorios que lleva
unidos (`quitar_accesorios`), se apoyan los nuevos en una copia sin mechones ni manos (`cuerpo_apoyo`, como
`cuerpo_liso` de personaje_gato.py) y se posa con su acción `PoseReferencia` (`poner_pose_ref`).
`rapido` se salta `montado.jpg`, `tamano_juego.jpg`, `primer_plano.jpg` y `pesos.jpg`; `guardar` deja
`accesorios_montados.blend` en la carpeta de vistas. Las comparaciones usan una luz con poco ambiente (`LUZ_COMPARAR`)
para que el color no salga lavado. Cada ejecución vuelve a generar `TEXTURA_PUNTO` desde el código.
"""

import json
import math
import os
import shutil
import sys
import tempfile

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import personaje_base as base  # noqa: E402
from personaje_base import Personaje, campana, color, curva, suave  # noqa: E402,F401

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MEDIDAS_JSON = os.path.join(RAIZ, "Art/Personajes/gato/medidas.json")
REF_PNG = os.path.join(RAIZ, "Art/Gato/conceptos/gato-protagonista-chibi-v2.png")
REF_W, REF_H = 1217, 1293

# ---------------------------------------------------------------- materiales (sRGB medidos en la v2)
# Zonas iluminadas, sin el brillo del contraluz (percentiles 50–90 de luminancia de cada zona).

MATERIALES = {
    "Bufanda": color("#8a2f33"),          # rojo del punto, en la cara que da a la luz
    "BufandaOscura": color("#6b2430"),    # vetas del tejido y flecos (rojo más oscuro)
    "Bordado": color("#e2904c"),          # rama con hojas y líneas del cabo (dorado anaranjado; la v3 da #f4a44c)
    "Campanita": color("#e0943a"),        # oro de la cara de la campanita
    "CampanitaOscura": color("#8a5739"),  # canto de la cara de oro: latón tostado
    "Casquete": color("#5e3324"),         # casquete de arriba: bronce oscuro (tercio de arriba de la campanita)
    "CampanitaBrillo": (color("#fbd27c"), 0.25),   # brillo cálido arriba a la izquierda
    "Ranura": color("#2c1a17"),           # ojo de cerradura
    "Laton": color("#d69c52"),            # anilla, hebilla, hebijón y remaches
    "Cuero": color("#6c3f2c"),            # bolso y correa (cuero gastado, en las zonas iluminadas)
    "CueroClaro": color("#a9744d"),       # cantos y esquinas rozadas
    "Pespunte": color("#cf9462"),         # costura clara
}

# ---------------------------------------------------------------- punto de la lana (textura con UV)
# La bufanda lleva UV (u a lo largo de la tela, v a lo ancho) y una textura de punto pequeña que se repite: columnas de
# puntadas en V a lo largo de u, en tres tonos medidos en la caída iluminada de la v2 y con la media lineal igual al
# color `Bufanda`. En Blender, el color base de `Bufanda` y `BufandaOscura` es textura × (color / color Bufanda); el valor
# por defecto de «Base Color» sigue siendo el color plano, que es lo que leen el exportador FBX y `CharacterMat`.
# Con GATO_SIN_PUNTO=1 en el entorno, los materiales quedan lisos.
TEXTURA_PUNTO = os.path.join(RAIZ, "Art/Personajes/gato/texturas/punto_bufanda.png")
PUNTO_M = 0.064                           # metros por repetición: 16 × 16 puntadas de 4 mm (textura de 128 px)
CLAVES_PUNTO = ("Bufanda", "BufandaOscura")
PUNTO_TONOS = ((96, 29, 37), (138, 47, 51), (164, 62, 55))   # surco, punto, brillo de la hebra (sRGB, v2)


def _lineal(c):
    import numpy as np
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _srgb(c):
    import numpy as np
    c = np.clip(np.asarray(c, dtype=np.float64), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def textura_punto(ruta=TEXTURA_PUNTO, lado=128, celda=8, semilla=5):
    """Genera la textura de punto (`lado` × `lado`, se repite sin juntas) y la guarda en `ruta` (PNG). Cada celda de
    `celda` px es una puntada: una V de dos patas cortas, con el brillo de la hebra en su mitad de arriba; las columnas
    de puntadas van a lo largo de x (= u, a lo largo de la tela). Punto suelto, como el grano pintado: cada puntada
    tiene su tamaño (±18 %), su sitio, el giro y la curva de cada pata, su tono y su brillo; encima, manchas grandes
    que se repiten con la textura (más claras y más oscuras) y algo de pelusa por píxel. La media lineal es el color
    `Bufanda`, así de lejos (con mipmaps) se funde en él."""
    import numpy as np
    oscuro, medio, claro = (np.array(t) / 255.0 for t in PUNTO_TONOS)
    rng = np.random.default_rng(semilla)
    n = lado // celda
    esc = rng.uniform(0.82, 1.18, (n, n))             # tamaño de la puntada
    jx, jy = rng.normal(0.0, 0.07, (n, n)), rng.normal(0.0, 0.08, (n, n))
    gi = rng.normal(0.0, 0.16, (n, n, 2))              # giro de cada pata (rad)
    cu = rng.normal(0.0, 0.10, (n, n, 2))              # curva de cada pata
    grosor = rng.uniform(0.13, 0.18, (n, n))
    tono = rng.normal(0.0, 1.0, (n, n))
    luz = rng.uniform(0.25, 1.0, (n, n))
    var_col = rng.normal(0.0, 1.0, n)
    yy, xx = np.mgrid[0:lado, 0:lado].astype(np.float64) + 0.5
    ix0, iy0 = (xx // celda).astype(int), (yy // celda).astype(int)
    lx0, ly0 = (xx % celda) / celda, (yy % celda) / celda
    # Manchas grandes: suma de ondas que caben un número entero de veces en la textura (se repite sin juntas).
    manchas = np.zeros_like(xx)
    for _k in range(6):
        fx, fy = rng.integers(1, 4), rng.integers(-3, 4)
        manchas += np.sin(2 * np.pi * (fx * xx + fy * yy) / lado + rng.uniform(0, 2 * np.pi)) / 6 ** 0.5
    patas = (((0.20, 0.10), (0.42, 0.78)), ((0.80, 0.10), (0.58, 0.78)))
    mejor = np.full(xx.shape, np.inf)
    sel = np.zeros(xx.shape + (2,), dtype=int)
    loc_y = np.zeros_like(xx)
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            ix, iy = (ix0 + ox) % n, (iy0 + oy) % n
            cx, cy = lx0 - ox, ly0 - oy
            s = esc[iy, ix]
            # coordenadas en la puntada, escaladas alrededor de su centro y movidas
            qx = (cx - 0.5 - jx[iy, ix]) / s + 0.5
            qy = (cy - 0.45 - jy[iy, ix]) / s + 0.45
            for k, ((ax, ay), (bx, by)) in enumerate(patas):
                mx, my = (ax + bx) / 2, (ay + by) / 2
                a = gi[iy, ix, k] * (1 if k == 0 else -1)
                ca, sa = np.cos(a), np.sin(a)
                px, py = qx - mx, qy - my
                px, py = ca * px + sa * py, -sa * px + ca * py
                vx, vy = (bx - ax), (by - ay)
                h = np.clip((px * vx + py * vy) / (vx * vx + vy * vy) + 0.5, 0, 1)
                # curva: la pata se arquea hacia un lado (más en el medio)
                bend = cu[iy, ix, k] * 4 * h * (1 - h)
                nx, ny = vy / np.hypot(vx, vy), -vx / np.hypot(vx, vy)
                ex = px - (vx * (h - 0.5)) - nx * bend
                ey = py - (vy * (h - 0.5)) - ny * bend
                d = np.hypot(ex, ey) / grosor[iy, ix]
                m_ = d < mejor
                mejor = np.where(m_, d, mejor)
                sel[..., 0] = np.where(m_, ix, sel[..., 0])
                sel[..., 1] = np.where(m_, iy, sel[..., 1])
                loc_y = np.where(m_, qy, loc_y)
    six, siy = sel[..., 0], sel[..., 1]
    pata = np.clip(1.3 - mejor, 0.0, 1.0)
    brillo = np.clip(1.0 - np.abs(loc_y - 0.32) / 0.40, 0, 1) * np.clip(1.0 - mejor, 0, 1)
    t = pata * (0.80 + 0.20 * np.clip(luz[siy, six], 0, 1)) + 0.13 * tono[siy, six] + 0.07 * var_col[six]
    t = t + 0.10 * manchas + rng.normal(0.0, 0.05, xx.shape)                    # manchas y pelusa
    t = np.clip(t, 0, 1)[..., None]
    lo, me, cl = _lineal(oscuro), _lineal(medio), _lineal(claro)
    col = lo * (1 - t) + me * t
    b = np.clip(brillo * (0.35 + 0.55 * luz[siy, six] + 0.10 * manchas), 0, 1)[..., None] ** 1.5
    col = col * (1 - b) + cl * b
    col = np.transpose(col, (1, 0, 2))                   # columnas a lo largo de x
    col *= me / col.reshape(-1, 3).mean(0)              # media lineal = color Bufanda
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    base._guardar(_srgb(col).astype(np.float32), ruta, "PNG")
    return ruta


def _material_punto(mat, col):
    """Nodos del punto en `mat`: textura (UV, se repite) × (col / color Bufanda) → Base Color. No hace nada si ya los
    tiene o si GATO_SIN_PUNTO está puesto."""
    if os.environ.get("GATO_SIN_PUNTO"):
        return
    nt = mat.node_tree
    if nt.nodes.get("Punto"):
        return
    if not os.path.exists(TEXTURA_PUNTO):
        textura_punto()
    img = bpy.data.images.load(TEXTURA_PUNTO, check_existing=True)   # por ruta: un .blend cargado puede traer otra
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.name = "Punto"
    tex.image = img
    tex.interpolation = "Linear"
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    ref = MATERIALES["Bufanda"]
    tinte = tuple(c / max(r, 1e-6) for c, r in zip(col, ref))
    mix.inputs["B"].default_value = (*tinte, 1.0)
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], nt.nodes["Principled BSDF"].inputs["Base Color"])

# ---------------------------------------------------------------- medidas por defecto (medidas.json, segunda tanda del 2026-11-25)

DEFECTO = {'alto_total': 0.838,
    'coronilla': 0.758,
    'cabeza': {'centro': [0.0, -0.01, 0.635], 'radios_xyz': [0.195, 0.108, 0.123], 'barbilla_z': 0.512},
    'cuello': {'centro': [0.0, 0.0, 0.468],
               'radio': 0.058,
               'eje': [0.0, 0.0, 1.0],
               'z_desde': 0.433,
               'z_hasta': 0.513},
    'torso_secciones': {'secciones': [[0.13, 0.0, 0.0, 0.04, 0.036], [0.148, 0.0, 0.0, 0.078, 0.068],
                                      [0.173, 0.0, -0.002, 0.104, 0.09], [0.213, 0.0, -0.004, 0.118, 0.104],
                                      [0.263, 0.0, -0.006, 0.12, 0.108], [0.318, 0.0, -0.005, 0.11, 0.1],
                                      [0.368, 0.0, -0.003, 0.098, 0.09], [0.408, 0.0, -0.002, 0.088, 0.08],
                                      [0.443, 0.0, 0.0, 0.072, 0.068], [0.473, 0.0, 0.0, 0.06, 0.058],
                                      [0.518, 0.0, 0.0, 0.052, 0.05]]},
    'hombros': {'izquierdo': [0.086, 0.0, 0.423], 'derecho': [-0.086, 0.0, 0.423]},
    'codos': {'izquierdo': [0.108, -0.003, 0.341], 'derecho': [-0.108, -0.003, 0.341]},
    'munecas': {'izquierdo': [0.129, -0.008, 0.268], 'derecho': [-0.129, -0.008, 0.268]},
    'radio_brazo': 0.0374,
    'correa': {'hombro_izquierdo': [0.058, -0.02, 0.445],
               'pecho': [0.012, -0.083, 0.407],
               'vientre': [-0.044, -0.092, 0.345],
               'cadera_derecha': [-0.092, -0.069, 0.295],
               'espalda': [0.0, 0.092, 0.36],
               'ancho': 0.023},
    'bolso': {'centro': [-0.157, -0.07, 0.262],
              'ancho': 0.152,
              'alto': 0.15,
              'fondo': 0.055,
              'normal_cara': [-0.45, -0.89, 0.0]},
    'campanita': {'centro': [0.0, -0.105, 0.478], 'diametro': 0.05},
    'bufanda': {'z_desde': 0.431, 'z_hasta': 0.523, 'ancho_total_x': 0.295},
    'huesos': {'cadera': 'Hips',
               'columna': 'Spine',
               'pecho': 'Spine1',
               'cuello': 'Neck',
               'cabeza': 'Head',
               'hombro_izquierdo': 'LeftShoulder',
               'hombro_derecho': 'RightShoulder',
               'posiciones': {'Hips': {'cabeza': [0.0, 0.0, 0.188], 'cola': [0.0, 0.0, 0.258], 'padre': None},
                              'Spine': {'cabeza': [0.0, 0.0, 0.258], 'cola': [0.0, 0.0, 0.328], 'padre': 'Hips'},
                              'Spine1': {'cabeza': [0.0, 0.0, 0.328], 'cola': [0.0, 0.0, 0.438], 'padre': 'Spine'},
                              'Neck': {'cabeza': [0.0, 0.0, 0.438], 'cola': [0.0, 0.0, 0.503], 'padre': 'Spine1'},
                              'Head': {'cabeza': [0.0, 0.0, 0.503], 'cola': [0.0, 0.0, 0.758], 'padre': 'Neck'},
                              'LeftShoulder': {'cabeza': [0.025, 0.0, 0.428],
                                               'cola': [0.086, 0.0, 0.423],
                                               'padre': 'Spine1'},
                              'RightShoulder': {'cabeza': [-0.025, 0.0, 0.428],
                                                'cola': [-0.086, 0.0, 0.423],
                                                'padre': 'Spine1'}}},
    'referencia': {'camara': {'giro': -22.0,
                              'elevacion': 3.0,
                              'distancia': 3.5,
                              'objetivo': [-0.0165, 0.0, 0.398],
                              'focal_px': 4970.0},
                   'pose': [['Spine', {'Y': 1.5}], ['Spine1', {'Y': 1.5}],
                            ['Head', {'X': 1.5, 'Y': -10.0, 'Z': 5.0}]]}}

# Medidas de los accesorios, en metros, tomadas en la v2 con 1420 px/m (la escala de medidas.json) y escaladas con el
# radio del cuello (k = radio / 0,058). Ver la tabla del final de MEDIDAS.md («De accesorios»).
BUF = {
    # Vueltas gordas: (delante θ = 0, a los lados θ = ±90°, detrás θ = 180°) de alto y grueso de la sección y de su vuelo
    # (grados que la sección se abre hacia fuera por abajo, como un cuello de capa); semiejes del recorrido (x; y delante;
    # y detrás); altura del centro; caída lateral (+ sube a la izquierda del gato); pliegue (hondo del surco que parte la
    # vuelta en dos bultos, fracción del grueso) y bultos (irregularidad de la sección).
    # La de abajo se abre sobre los hombros hasta el arranque del pecho; la de arriba monta encima en diagonal (alta a la
    # derecha del gato, baja a su izquierda) y se funde con ella.
    # Ronda 4: cada vuelta son dos rollos (`rollo`, `rollo_c`: la sección por fuera es la unión de dos elipses algo
    # adelantadas, ver `_radio_rollos`; el pliegue entre los dos llega a la mitad del grueso) en vez de un surco suave; `ax_izq` (semieje a la
    # izquierda del gato) y el grueso de los lados, menores: la masa salía de más sobre el hombro izquierdo. `n` y `seg`
    # son las secciones alrededor del cuello y los vértices de cada sección.
    "abajo": {"alto": (0.052, 0.076, 0.068), "grueso": (0.050, 0.043, 0.048), "vuelo": (12.0, 36.0, 24.0),
              "ax": 0.106, "ax_izq": 0.090, "by": 0.088, "by_det": 0.074, "z": (0.452, 0.448, 0.460), "caida": -0.004,
              "pliegue": 0.36, "surco": 0.30, "surco_a": 1.25, "bultos": 0.08, "lobulos": (7, 0.08),
              "rollo": 0.47, "rollo_c": 0.30, "n": 32, "seg": 16},
    "arriba": {"alto": (0.056, 0.054, 0.056), "grueso": (0.058, 0.047, 0.046), "vuelo": (6.0, 8.0, 0.0),
               "ax": 0.108, "ax_izq": 0.099, "by": 0.104, "by_det": 0.070, "z": (0.501, 0.505, 0.512), "caida": -0.008,
               "vuelo_lado": 0.0, "pliegue": 0.50, "surco": 0.28, "bultos": 0.08, "lobulos": (6, 0.13),
               "rollo": 0.47, "rollo_c": 0.30, "n": 32, "seg": 16},
}


# ---------------------------------------------------------------- medidas


def _v(p):
    return Vector(tuple(p))


def cargar_medidas(ruta=None):
    """medidas.json del gato mezclado con `DEFECTO` (lo que falte sale de ahí). Devuelve un dict con las claves de
    medidas.json y `fuente` = ruta leída o "defecto"."""
    ruta = MEDIDAS_JSON if ruta is None else ruta
    m = json.loads(json.dumps(DEFECTO))
    fuente = "defecto"
    if ruta and os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            leido = json.load(f)
        for k, v in leido.items():
            if isinstance(v, dict) and isinstance(m.get(k), dict):
                m[k].update(v)
            else:
                m[k] = v
        fuente = os.path.relpath(ruta, RAIZ) if ruta.startswith(RAIZ) else ruta
    m["fuente"] = fuente
    return m


def _escala(m):
    """Factor de tamaño de los accesorios respecto a las medidas con que se modelaron (radio del cuello 0,058)."""
    return m["cuello"]["radio"] / 0.058


def _hueso(m, clave):
    return m["huesos"].get(clave, DEFECTO["huesos"][clave])


def huesos_cuerpo(m):
    """{nombre: (cabeza, cola, padre)} de los huesos del cuerpo que usan los accesorios (para los pesos)."""
    pos = dict(DEFECTO["huesos"]["posiciones"])
    pos.update(m["huesos"].get("posiciones", {}))
    return {n: (tuple(d["cabeza"]), tuple(d["cola"]), d["padre"]) for n, d in pos.items()}


# ---------------------------------------------------------------- cámara y pose de la ilustración (medidas.json → referencia)
# Lo que solo se puede medir en la ilustración (el cabo largo, el cabo corto, dónde cuelga la campanita, la correa sobre el
# pecho, el bolso) se guarda como píxel + profundidad y se pasa a reposo al construir, con la cámara y la pose de
# medidas.json. Así, si el otro guion cambia la cámara, la pose del tronco o el cuerpo, los accesorios siguen cayendo
# donde están en la ilustración.


def ejes_camara(cam):
    """(derecha, arriba, hacia la cámara) de la cámara de la ilustración, en coordenadas del mundo."""
    g, e = math.radians(cam["giro"]), math.radians(cam["elevacion"])
    hacia = Vector((math.sin(g) * math.cos(e), -math.cos(g) * math.cos(e), math.sin(e)))
    der = Vector((math.cos(g), math.sin(g), 0.0))
    return der, hacia.cross(der), hacia


def proyectar(cam, p):
    """Píxel (x, y desde arriba) de la ilustración donde cae el punto `p` del mundo."""
    der, arr, hacia = ejes_camara(cam)
    C = Vector(cam["objetivo"]) + hacia * cam["distancia"]
    d = Vector(p) - C
    z = -d.dot(hacia)
    return REF_W / 2 + cam["focal_px"] * d.dot(der) / z, REF_H / 2 - cam["focal_px"] * d.dot(arr) / z


def desproyectar(cam, px, py, prof=0.0):
    """Punto del mundo que cae en el píxel (px, py) a `prof` metros por detrás (+) o por delante (−) del punto mirado."""
    der, arr, hacia = ejes_camara(cam)
    C = Vector(cam["objetivo"]) + hacia * cam["distancia"]
    z = cam["distancia"] + prof
    return C + der * (px - REF_W / 2) * z / cam["focal_px"] + arr * (REF_H / 2 - py) * z / cam["focal_px"] - hacia * z


def deformacion_pose(m, hueso):
    """Matriz reposo → pose de la ilustración para lo que sigue rígido a `hueso` (cadena del tronco: Hips, Spine,
    Spine1, Neck). Solo cuentan los giros en grados de medidas.json → referencia.pose (como `accion` de la base:
    sobre los ejes del armature, en la cabeza del hueso)."""
    pose = {h: g for h, g in m["referencia"].get("pose", []) if isinstance(g, dict)}
    pos = huesos_cuerpo(m)
    cadena = []
    b = hueso
    while b:
        cadena.append(b)
        b = pos[b][2] if b in pos else None
    M = Matrix.Identity(4)
    for b in reversed(cadena):
        g = pose.get(b)
        if not g:
            continue
        q = Quaternion()
        for eje in ("Z", "Y", "X"):
            if eje in g:
                q = Quaternion(base.EJES[eje], math.radians(g[eje])) @ q
        h = Vector(pos[b][0])
        M = M @ Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h)
    return M


def desde_ilustracion(m, hueso, px, py, prof, w=None):
    """Punto (y dirección `w` en ejes de cámara: derecha, arriba, hacia la cámara) medido en la ilustración → reposo."""
    cam = m["referencia"]["camara"]
    der, arr, hacia = ejes_camara(cam)
    Mi = deformacion_pose(m, hueso).inverted()
    p = Mi @ desproyectar(cam, px, py, prof)
    if w is None:
        return p
    return p, (Mi.to_3x3() @ (der * w[0] + arr * w[1] + hacia * w[2])).normalized()


def rayo_ilustracion(m, cuerpo, hueso, px, py):
    """Punto del cuerpo en reposo que se ve en el píxel (px, py) de la ilustración con el tronco posado: el rayo de la
    cámara se pasa a reposo con la deformación de `hueso` y se lanza contra el cuerpo en reposo."""
    cam = m["referencia"]["camara"]
    der, arr, hacia = ejes_camara(cam)
    C = Vector(cam["objetivo"]) + hacia * cam["distancia"]
    d = (desproyectar(cam, px, py, 0.0) - C).normalized()
    Mi = deformacion_pose(m, hueso).inverted()
    loc, nrm = cuerpo.rayo(Mi @ C, Mi.to_3x3() @ d, 10.0)
    return loc, nrm


# ---------------------------------------------------------------- superficie del cuerpo


class Cuerpo:
    """Superficie del cuerpo en reposo, para apoyar accesorios: objetos de malla (se toma la malla evaluada, en
    coordenadas del mundo) o, sin objetos, un maniquí hecho con las medidas (`maniqui_medidas`)."""

    def __init__(self, objetos=None, m=None):
        verts, caras = [], []
        if objetos:
            dg = bpy.context.evaluated_depsgraph_get()
            for ob in objetos:
                ev = ob.evaluated_get(dg)
                me = ev.to_mesh()
                base_i = len(verts)
                verts.extend(ob.matrix_world @ v.co for v in me.vertices)
                caras.extend([base_i + i for i in p.vertices] for p in me.polygons)
                ev.to_mesh_clear()
        else:
            ob = maniqui_medidas(m or cargar_medidas(), coleccion=None)
            verts = [v.co.copy() for v in ob.data.vertices]
            caras = [list(p.vertices) for p in ob.data.polygons]
            bpy.data.meshes.remove(ob.data)
        self.arbol = BVHTree.FromPolygons(verts, caras)

    def cercano(self, p):
        loc, nrm, _i, dist = self.arbol.find_nearest(Vector(p))
        return loc, nrm, dist

    def dentro(self, p, holgura=0.0):
        """Cuánto está `p` metido en el cuerpo (> 0 dentro; con `holgura`, también lo que está más cerca que eso)."""
        loc, nrm, _d = self.cercano(p)
        if loc is None:
            return -1.0, Vector((0, 0, 1))
        s = (Vector(p) - loc).dot(nrm)
        return holgura - s, nrm

    def apoyar(self, p, holgura):
        """`p` sacado del cuerpo hasta quedar a `holgura` de la superficie (si ya está fuera, no se mueve)."""
        pen, nrm = self.dentro(p, holgura)
        return Vector(p) + nrm * pen if pen > 0 else Vector(p)

    def rayo(self, origen, direccion, lejos=2.0):
        loc, nrm, _i, _d = self.arbol.ray_cast(Vector(origen), Vector(direccion).normalized(), lejos)
        if loc is not None and nrm.dot(Vector(direccion)) > 0:
            nrm = -nrm
        return loc, nrm


def maniqui_medidas(m, coleccion=None, nombre="Gato_Maniqui_Accesorios"):
    """Maniquí de volúmenes con las medidas (torso por secciones, cabeza, brazos): para apoyar los accesorios y verlos
    cuando no hay malla del gato."""
    huesos = huesos_cuerpo(m)
    pj = Pieza(nombre, huesos, {"Maniqui": color("#4a4250")})
    secc = [tuple(s) for s in m["torso_secciones"]["secciones"]]
    pj.loft("Torso", secc, "Maniqui", [_hueso(m, "pecho")], seg=24, pasos=2)
    c, r = m["cabeza"]["centro"], m["cabeza"]["radios_xyz"]
    pj.forma("Cabeza", c, r, "Maniqui", [_hueso(m, "cuello")], seg=24, anillos=16)
    rb = m.get("radio_brazo", 0.031)
    for lado in ("izquierdo", "derecho"):
        pts = [m["hombros"][lado], m["codos"][lado], m["munecas"][lado]]
        pj.tubo(f"Brazo{lado}", pts, [rb, rb, rb], "Maniqui", [_hueso(m, "pecho")], seg=10, pasos=2)
    return pj.objeto(nombre, coleccion)


# ---------------------------------------------------------------- piezas sueltas con pesos


class Pieza(Personaje):
    """Un `Personaje` de la base que acaba en un objeto de malla suelto (sin esqueleto) con sus grupos de vértices."""

    def objeto(self, nombre, coleccion=None, pesos=None):
        """Crea el objeto `nombre` con los materiales usados y un grupo de vértices por hueso usado. `pesos`
        opcional: {índice de parte: función(v) → {hueso: peso}} para pesos propios (cadenas)."""
        usados = sorted({f.material_index for f in self.bm.faces})
        claves = list(self.materiales)
        nuevo = {old: k for k, old in enumerate(usados)}
        for f in self.bm.faces:
            f.material_index = nuevo[f.material_index]
        self.bm.verts.index_update()
        permitidos, propios = {}, {}
        for i, parte in enumerate(self.partes):
            for v in parte.verts:
                if v.is_valid:
                    permitidos[v.index] = parte.huesos
                    if pesos and i in pesos:
                        propios[v.index] = pesos[i](v.co.copy())
        con_uv = self._poner_uv()
        mesh = bpy.data.meshes.new(nombre)
        self.bm.to_mesh(mesh)
        self.bm.free()
        ob = bpy.data.objects.new(nombre, mesh)
        if coleccion is not False:
            (coleccion or bpy.context.scene.collection).objects.link(ob)
        for old in usados:
            clave = claves[old]
            col, brillo = self.materiales[clave]
            mat = bpy.data.materials.get(clave) or bpy.data.materials.new(clave)
            mat.diffuse_color = (*col, 1.0)
            mat.use_nodes = True
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.75
            if brillo > 0:
                bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
                bsdf.inputs["Emission Strength"].default_value = brillo
            if con_uv and clave in CLAVES_PUNTO:
                _material_punto(mat, col)
            mesh.materials.append(mat)
        nombres = []
        for hs in permitidos.values():
            for h in hs:
                if h not in nombres:
                    nombres.append(h)
        grupos = {n: ob.vertex_groups.new(name=n) for n in nombres}
        segs = {n: (Vector(h), Vector(t)) for n, (h, t, _p) in self.huesos.items()}

        def dist(p, a, b):
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
            return (a + ab * t - p).length

        for v in mesh.vertices:
            if v.index in propios:
                for n, w in propios[v.index].items():
                    if w > 1e-4:
                        grupos.setdefault(n, ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)).add([v.index], w, "REPLACE")
                continue
            hs = permitidos.get(v.index)
            if not hs:
                continue
            if len(hs) == 1:
                grupos[hs[0]].add([v.index], 1.0, "REPLACE")
                continue
            ds = sorted((dist(v.co, *segs[n]), n) for n in hs)[:2]
            if ds[0][0] < 1e-5:
                grupos[ds[0][1]].add([v.index], 1.0, "REPLACE")
                continue
            inv = [(1.0 / d ** 4, n) for d, n in ds]
            tot = sum(w for w, _ in inv)
            for w, n in inv:
                grupos[n].add([v.index], w / tot, "REPLACE")
        tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
        ob["triangulos"] = tris
        print(f"[accesorios] {nombre}: {len(mesh.vertices)} vértices, {tris} triángulos, materiales "
              f"{[m_.name for m_ in mesh.materials]}, grupos {[g.name for g in ob.vertex_groups]}")
        return ob

    # ---- UV (solo las piezas de punto: la bufanda)

    def uv_vertices(self, pares):
        """Registra la UV de vértices sueltos: {BMVert: (u, v)} (las cintas la saben al construirse)."""
        if not hasattr(self, "_uv_vert"):
            self._uv_vert = {}
        self._uv_vert.update(pares)

    def uv_funcion(self, parte, f, periodos=(None, None)):
        """UV de las caras de `parte` con f(co) → (u, v); `periodos` desenrolla las coordenadas que dan la vuelta (las
        vueltas del cuello): un número entero de repeticiones, así la junta no se ve."""
        if not hasattr(self, "_uv_fn"):
            self._uv_fn = []
        self._uv_fn.append((parte, f, periodos))

    def _poner_uv(self):
        """Capa «UVMap» si alguna parte registró UV. Las caras sin UV propia (flecos, bordado, tapas) se proyectan por
        el eje dominante de su normal, a la escala del punto. Devuelve si hay capa."""
        por_vert = getattr(self, "_uv_vert", {})
        funciones = getattr(self, "_uv_fn", [])
        if not por_vert and not funciones:
            return False
        capa = self.bm.loops.layers.uv.get("UVMap") or self.bm.loops.layers.uv.new("UVMap")
        de_parte = {}
        for parte, f, per in funciones:
            for fc in parte.caras():
                de_parte[fc] = (f, per)
        for fc in self.bm.faces:
            lazo = list(fc.loops)
            if all(l_.vert in por_vert for l_ in lazo):
                uvs = [por_vert[l_.vert] for l_ in lazo]
            elif fc in de_parte:
                f, per = de_parte[fc]
                uvs = [list(f(l_.vert.co)) for l_ in lazo]
                for e, p in enumerate(per):
                    if p:
                        ref = uvs[0][e]
                        for uv in uvs[1:]:
                            uv[e] += p * round((ref - uv[e]) / p)
            else:
                n = fc.normal
                ax = max(range(3), key=lambda i: abs(n[i]))
                a, b = [i for i in range(3) if i != ax]
                uvs = [(l_.vert.co[a] / PUNTO_M, l_.vert.co[b] / PUNTO_M) for l_ in lazo]
            for l_, uv in zip(lazo, uvs):
                l_[capa].uv = (uv[0], uv[1])
        return True

    # ---- láminas finas pegadas (bordado, pespuntes)

    def lamina(self, nombre, puntos, normal, mat, huesos):
        """Polígono plano (bordado, pespunte) con la cara buena hacia `normal`."""
        vs = [self.bm.verts.new(Vector(p)) for p in puntos]
        f = self.bm.faces.new(vs)
        f.normal_update()
        if f.normal.dot(Vector(normal)) < 0:
            f.normal_flip()
        parte = self._parte(nombre, huesos)
        return self._cerrar(parte, vs, [f], mat, liso=False, recalcular=False)

    def tira(self, nombre, filas, normal_de, mat, huesos):
        """Tira de quads por pares de puntos [(a, b), ...] (líneas del bordado, tallos)."""
        vs = [(self.bm.verts.new(Vector(a)), self.bm.verts.new(Vector(b))) for a, b in filas]
        caras = []
        for (a0, b0), (a1, b1) in zip(vs, vs[1:]):
            f = self.bm.faces.new((a0, b0, b1, a1))
            f.normal_update()
            if f.normal.dot(normal_de(f.calc_center_median())) < 0:
                f.normal_flip()
            caras.append(f)
        parte = self._parte(nombre, huesos)
        return self._cerrar(parte, [v for par in vs for v in par], caras, mat, liso=False, recalcular=False)

    def pespunte(self, nombre, ruta, normales, mat, huesos, paso=0.0085, largo=0.0050, ancho=0.0014, sep=0.0009):
        """Costura de puntadas sueltas a lo largo de una polilínea 3D `ruta`, cada una un quad pegado sobre la
        superficie (`normales`: una por punto de la ruta)."""
        R = [Vector(p) for p in ruta]
        N = [Vector(n).normalized() for n in normales]
        L = [0.0]
        for a, b in zip(R, R[1:]):
            L.append(L[-1] + (b - a).length)
        total = L[-1]
        n_p = max(1, int(total / paso))
        hecho = 0

        def en(s):
            s = max(0.0, min(total, s))
            i = max(0, min(len(R) - 2, next((k for k in range(len(L) - 1) if L[k + 1] >= s), len(R) - 2)))
            t = (s - L[i]) / max(L[i + 1] - L[i], 1e-9)
            p = R[i].lerp(R[i + 1], t)
            n = N[i].lerp(N[i + 1], t).normalized()
            d = (R[i + 1] - R[i]).normalized()
            return p, n, d

        margen = (total - n_p * paso) / 2 + (paso - largo) / 2
        for k in range(n_p):
            s0 = margen + k * paso
            p0, n0, d0 = en(s0)
            p1, n1, _d1 = en(s0 + largo)
            lado0 = d0.cross(n0).normalized() * (ancho / 2)
            pts = [p0 - lado0 + n0 * sep, p1 - lado0 + n1 * sep, p1 + lado0 + n1 * sep, p0 + lado0 + n0 * sep]
            self.lamina(f"{nombre}{k}", pts, n0, mat, huesos)
            hecho += 1
        return hecho


# ---------------------------------------------------------------- cinta gruesa (cabos de la bufanda, correas)


class Cinta:
    """Banda de tela gruesa con los cantos redondeados, por fotogramas (P, W, ancho, grueso): P es el centro, W la
    dirección del ancho; la cara F (de fuera, con el bordado) mira hacia N = T × W."""

    def __init__(self, claves, pasos=4, oblicuas=()):
        """`oblicuas`: índices de fotogramas cuya W se respeta tal cual aunque no sea perpendicular a la línea central
        (un corte sesgado: el borde de un pliegue)."""
        self.P = curva([Vector(c[0]) for c in claves], pasos)
        fijas = {j * pasos: Vector(claves[j][1]).normalized() for j in oblicuas}
        Wc = curva([Vector(c[1]).normalized() for c in claves], pasos)
        self.w = curva([c[2] for c in claves], pasos)
        self.g = curva([c[3] for c in claves], pasos)
        n = len(self.P)
        self.T, self.W, self.N = [], [], []
        for i in range(n):
            a, b = self.P[max(i - 1, 0)], self.P[min(i + 1, n - 1)]
            t = (b - a).normalized()
            if i in fijas:
                w = fijas[i].copy()
            else:
                w = Wc[i] - t * Wc[i].dot(t)
                w.normalize()
            self.T.append(t)
            self.W.append(w)
            self.N.append(t.cross(w).normalized())
        self.L = [0.0]
        for i in range(1, n):
            self.L.append(self.L[-1] + (self.P[i] - self.P[i - 1]).length)

    def marco(self, s):
        """(P, T, W, N, ancho, grueso) a la distancia `s` del principio, por la línea central."""
        s = max(0.0, min(self.L[-1], s))
        i = next((k for k in range(len(self.L) - 1) if self.L[k + 1] >= s), len(self.L) - 2)
        t = (s - self.L[i]) / max(self.L[i + 1] - self.L[i], 1e-9)

        def lerp(a, b):
            return a + (b - a) * t
        W = self.W[i].lerp(self.W[i + 1], t).normalized()
        T = self.T[i].lerp(self.T[i + 1], t).normalized()
        return (self.P[i].lerp(self.P[i + 1], t), T, W, T.cross(W).normalized(), lerp(self.w[i], self.w[i + 1]),
                lerp(self.g[i], self.g[i + 1]))

    def punto(self, s, u, lado=1.0, sep=0.0):
        """Punto de la cara F (lado=1) o B (−1) en (s a lo largo, u a lo ancho desde el centro)."""
        P, _T, W, N, w, g = self.marco(s)
        return P + W * u + N * lado * (g / 2 + sep), N * lado

    def construir(self, pj, nombre, mat, huesos, lados=10, pot=0.45, tapas=(True, True)):
        filas, uv = [], {}
        for i in range(len(self.P)):
            fila = []
            for k in range(lados):
                a = 2 * math.pi * k / lados
                c, s = math.cos(a), math.sin(a)
                su = math.copysign(abs(c) ** pot, c) * self.w[i] / 2
                sn = math.copysign(abs(s) ** pot, s) * self.g[i] / 2
                v = pj.bm.verts.new(self.P[i] + self.W[i] * su + self.N[i] * sn)
                uv[v] = (self.L[i] / PUNTO_M, su / PUNTO_M)
                fila.append(v)
            filas.append(fila)
        if hasattr(pj, "uv_vertices"):
            pj.uv_vertices(uv)
        caras = []
        for f0, f1 in zip(filas, filas[1:]):
            for k in range(lados):
                k2 = (k + 1) % lados
                caras.append(pj.bm.faces.new((f0[k], f0[k2], f1[k2], f1[k])))
        if tapas[0]:
            caras.append(pj.bm.faces.new(list(reversed(filas[0]))))
        if tapas[1]:
            caras.append(pj.bm.faces.new(filas[-1]))
        parte = pj._parte(nombre, huesos)
        parte.cinta = self
        return pj._cerrar(parte, [v for f in filas for v in f], caras, mat)


# ---------------------------------------------------------------- bufanda


def _por_angulo(t3, th):
    """Valor de una tripleta (delante, lados, detrás) en el ángulo θ."""
    d, l, b = t3
    c = math.cos(th)
    return l + (d - l) * max(c, 0.0) + (b - l) * max(-c, 0.0)


def _vuelta_z(v, th):
    """Altura del centro de una vuelta en el ángulo θ (0 delante, 90 a la izquierda del gato)."""
    zd, zl, zb = v["z"]
    c = math.cos(th)
    return zl + (zd - zl) * max(c, 0.0) + (zb - zl) * max(-c, 0.0) + v.get("caida", 0.0) * math.sin(th)


def _vuelta_xy(v, th, k):
    by = v["by"] if math.cos(th) > 0 else v["by_det"]
    ax = v.get("ax_izq", v["ax"]) if math.sin(th) > 0 else v["ax"]     # ax_izq: semieje a la izquierda del gato
    return ax * k * math.sin(th), -by * k * math.cos(th)


def geometria_bufanda(m):
    """Recorridos de las dos vueltas (sin apoyar): {"abajo"/"arriba": función θ → centro de la sección}."""
    k = _escala(m)
    cc = _v(m["cuello"]["centro"])
    dz = cc.z - 0.47          # BUF está medido con el centro del cuello en z 0,47
    out = {}
    for nombre, v in BUF.items():
        def centro(th, v=v):
            x, y = _vuelta_xy(v, th, k)
            return Vector((cc.x + x, cc.y + y, _vuelta_z(v, th) + dz))
        out[nombre] = centro
    return out


def _recorrido_vuelta(m, cuerpo, v, centro, n=28, holgura=0.003):
    """Puntos del recorrido de una vuelta, empujados hacia fuera (y arriba) donde la sección se mete en el cuerpo."""
    k = _escala(m)
    cc = _v(m["cuello"]["centro"])
    pts = []
    for i in range(n):
        th = 2 * math.pi * i / n
        p = centro(th)
        alto, grueso = _por_angulo(v["alto"], th) * k / 2, _por_angulo(v["grueso"], th) * k / 2
        radial = Vector((p.x - cc.x, p.y - cc.y, 0)).normalized()
        for _it in range(6):
            peor, dirp = 0.0, None
            for a in range(12):
                ang = 2 * math.pi * a / 12
                q = p + Vector((0, 0, 1)) * math.cos(ang) * alto + radial * math.sin(ang) * grueso
                pen, nrm = cuerpo.dentro(q, holgura)
                if pen > peor:
                    peor, dirp = pen, nrm
            if peor <= 1e-4:
                break
            p = p + dirp * peor
        pts.append(p)
    return pts


def _hueco_vueltas(m, th):
    """Cuánto le falta a la vuelta de abajo para llegar 1 cm por encima del borde de abajo de la de arriba, en θ."""
    k = _escala(m)
    geo = geometria_bufanda(m)
    va, vb = BUF["arriba"], BUF["abajo"]
    baja_arriba = geo["arriba"](th).z - _por_angulo(va["alto"], th) * k / 2 * (1 - va["bultos"])
    alta_abajo = geo["abajo"](th).z + _por_angulo(vb["alto"], th) * k / 2 * (1 - vb["bultos"]) * math.cos(
        math.radians(_por_angulo(vb["vuelo"], th)))
    return max(0.0, baja_arriba + 0.010 * k - alta_abajo)


# Sombra pintada (BufandaOscura) entre los dos rollos de cada vuelta: de cuánto por encima a cuánto por debajo del
# pliegue (radianes de la sección). Es la sombra honda de la ilustración: la panza del rollo de arriba y el arranque
# del de abajo.
SOMBRA_ROLLO = (0.55, 0.62)


def _radio_rollos(a, ac, d, c=0.0, nucleo=0.55):
    """Radio (en la sección normalizada, 1 = la elipse) de la unión de dos elipses en la dirección `a`: centros a ±d a
    lo largo del eje perpendicular al surco (que está en `ac`) y a `c` hacia fuera, semiejes 1 − d a lo largo de ese eje
    y 1 − c a través (así siguen llegando a 1 por fuera). Con `c` > 0 los rollos son más redondos (menos anchos que
    altos de lo que serían) y un núcleo (elipse de semiejes 1 y `nucleo`) llena lo de dentro. En el surco queda
    c + (1 − c)·sqrt(1 − (d / (1 − d))²): con d = 0,48 y c = 0, el 39 %."""
    e = (math.cos(ac - math.pi / 2), math.sin(ac - math.pi / 2))      # eje de los rollos
    o = (-e[1], e[0])
    u = (math.cos(a), math.sin(a))
    ua, uo = u[0] * e[0] + u[1] * e[1], u[0] * o[0] + u[1] * o[1]     # dirección en (eje, a través)
    rv, ro = 1.0 - d, 1.0 - c
    A = ua * ua / (rv * rv) + uo * uo / (ro * ro)
    mejor = 1.0 / math.sqrt(ua * ua + (uo / nucleo) ** 2) if c > 0 else 0.0
    for ce in (d, -d):
        B = -2 * (ua * ce / (rv * rv) + uo * c / (ro * ro))
        C = ce * ce / (rv * rv) + c * c / (ro * ro) - 1
        disc = B * B - 4 * A * C
        if disc >= 0:
            mejor = max(mejor, (-B + math.sqrt(disc)) / (2 * A))
    return mejor


def _vuelta_gorda(pj, nombre, m, cuerpo, v, centro, hs, n=30, seg=14, semilla=0.0, crecer=None):
    """Vuelta gorda de punto: tubo cerrado alrededor del cuello con la sección que cambia por el camino (alto, grueso y
    vuelo de `v` por ángulo), bultos irregulares (ruido) y, si `v["pliegue"]`, un surco que serpentea por la cara de
    fuera y la parte en dos bultos (hondo en fracción del grueso; `v["surco"]`, su semiancho en radianes de la
    sección). Pinta las vetas del punto: el surco y franjas irregulares que siguen la tela. UV: u alrededor del cuello,
    v alrededor de la sección (con la junta abajo, donde se apoya)."""
    k = _escala(m)
    cc = _v(m["cuello"]["centro"])
    n, seg = v.get("n", n), v.get("seg", seg)
    pts = _recorrido_vuelta(m, cuerpo, v, centro, n=n)
    filas, marcos = [], []
    for i, p in enumerate(pts):
        th = 2 * math.pi * i / n
        rad = Vector((p.x - cc.x, p.y - cc.y, 0)).normalized()
        # vuelo_lado: + abre más la sección a la izquierda del gato y la inclina hacia fuera por arriba a su derecha
        beta = math.radians(_por_angulo(v["vuelo"], th) + v.get("vuelo_lado", 0.0) * math.sin(th))
        arr = Vector((0, 0, 1)) * math.cos(beta) - rad * math.sin(beta)
        fue = rad * math.cos(beta) + Vector((0, 0, 1)) * math.sin(beta)
        h2, t2 = _por_angulo(v["alto"], th) * k / 2, _por_angulo(v["grueso"], th) * k / 2
        if crecer is not None:
            # Crece hacia arriba lo que haga falta para fundirse con la otra vuelta (sin hueco entre las dos).
            e = crecer(th)
            p = p + Vector((0, 0, e / 2))
            h2 += e / 2
        ac = v.get("surco_a", math.pi / 2) + 0.38 * math.sin(1.5 * th + semilla)          # el surco serpentea
        fila = []
        ancho_s = v.get("surco", 0.36)
        for j in range(seg):
            # Un vértice cae siempre en el centro del surco: así el surco es de malla y no depende del muestreo.
            a = (ac if v["pliegue"] else 0.0) + 2 * math.pi * j / seg
            c_, s_ = math.cos(a), math.sin(a)
            f = 1.0 + v["bultos"] * noise.noise(Vector((1.7 * math.cos(th) + semilla, 1.7 * math.sin(th), 0.8 * a)))
            # Lóbulos: la tela se recoge en bultos grandes a lo largo de la vuelta (tres o cuatro por delante).
            nl, al = v.get("lobulos", (0, 0.0))
            f += al * math.cos(nl * th + semilla) * (0.6 + 0.4 * math.sin(a))
            if v.get("rollo"):
                # Dos rollos: la sección por fuera es la unión de dos elipses (centros a ±d a lo largo del eje
                # perpendicular al surco, radio 1 − d a lo largo de él y 1 a través), así cada rollo es redondo y
                # entre los dos queda un pliegue hondo y vivo. Por dentro (contra el cuello) sigue siendo la elipse.
                ro = _radio_rollos(a, ac, v["rollo"], v.get("rollo_c", 0.0))
                w_ = min(1.0, max(0.0, math.cos(a - ac) + 0.35) / 0.7)
                f *= 1.0 + (ro - 1.0) * w_ * w_ * (3 - 2 * w_)
            elif v["pliegue"]:
                f -= v["pliegue"] * math.exp(-((math.atan2(math.sin(a - ac), math.cos(a - ac))) / ancho_s) ** 2)
            x = math.copysign(abs(c_) ** 0.9, c_) * h2 * f
            y = math.copysign(abs(s_) ** 0.9, s_) * t2 * f
            fila.append(pj.bm.verts.new(p + arr * x + fue * y))
        filas.append(fila)
        marcos.append((p, arr, fue, ac))
    caras = []
    for i in range(n):
        f0, f1 = filas[i], filas[(i + 1) % n]
        for j in range(seg):
            j2 = (j + 1) % seg
            caras.append(pj.bm.faces.new((f0[j], f0[j2], f1[j2], f1[j])))
    parte = pj._parte(nombre, hs)
    pj._cerrar(parte, [w for f in filas for w in f], caras, "Bufanda")

    def coord(q):
        th = math.atan2(q.x - cc.x, -(q.y - cc.y)) % (2 * math.pi)
        x = th / (2 * math.pi) * n
        i0 = int(x) % n
        t = x - int(x)
        p0, a0, u0, ac0 = marcos[i0]
        p1, a1, u1, ac1 = marcos[(i0 + 1) % n]
        o = q - p0.lerp(p1, t)
        a = math.atan2(o.dot(u0.lerp(u1, t)), o.dot(a0.lerp(a1, t)))
        return th, a, ac0 + (ac1 - ac0) * t

    arriba = "arriba" in nombre

    def vetas(q):
        th, a, ac = coord(q)
        # 1) El surco que parte la vuelta en dos bultos (con rollos, la sombra honda entre los dos: la panza del de
        #    arriba y el arranque del de abajo, como en la ilustración).
        if v.get("rollo"):
            da = math.atan2(math.sin(a - ac), math.cos(a - ac))
            f = max(-SOMBRA_ROLLO[0] - da, da - SOMBRA_ROLLO[1])
        else:
            f = 0.84 - math.cos(a - ac) if v["pliegue"] else 1.0
        # 2) La sombra donde se juntan las dos vueltas: abajo en la de arriba, arriba en la de abajo.
        f = min(f, 0.76 - math.cos(a - (math.pi if arriba else 0.15)))
        # 3) Una veta que sigue la tela y serpentea por la cara de fuera, a trozos (con rollos, menos: la sombra la
        #    hacen los pliegues).
        a_s = math.pi / 2 + (0.85 if arriba else 0.55) * math.sin(2 * th + semilla) + 0.35
        on = math.sin(3 * th + 2 * semilla) + (-0.45 if v.get("rollo") else 0.15)
        f = min(f, max(0.955 - math.cos(a - a_s), -on))
        return f
    pj.pintar(parte, "BufandaOscura", vetas)
    # UV: un número entero de repeticiones alrededor del cuello y de la sección (sin junta visible).
    rm = sum((pts[i] - pts[(i + 1) % n]).length for i in range(n))
    nu = max(1, round(rm / PUNTO_M))
    rs = 2 * math.pi * math.sqrt((_por_angulo(v["alto"], 0.0) ** 2 + _por_angulo(v["grueso"], 0.0) ** 2) / 8) * k
    nv = max(1, round(rs / PUNTO_M))

    def uv(q):
        th, a, _ac = coord(q)
        return th / (2 * math.pi) * nu, (a % (2 * math.pi)) / (2 * math.pi) * nv
    pj.uv_funcion(parte, uv, (nu, nv))
    return parte


def _despejar_cabeza(m, cuerpo, partes, holgura=0.003):
    """En la pose de la ilustración la cabeza va ladeada y su mejilla derecha baja más de 1 cm sobre la vuelta de
    arriba, que sigue al cuello. Cada vértice de las vueltas se lleva a lo que ve la cabeza posada (cuello posado →
    reposo de la cabeza); si cae dentro del cuerpo, se aparta y se devuelve a reposo. Queda la huella de la mejilla y la
    bufanda no atraviesa ni en reposo ni en esa pose (con otros giros de la cabeza, sí puede rozar). Antes saca del
    cuerpo en reposo lo que los bultos y los lóbulos hayan metido."""
    Mn = deformacion_pose(m, _hueso(m, "cuello"))
    Mh = deformacion_pose(m, _hueso(m, "cabeza"))
    A = Mh.inverted() @ Mn
    B = A.inverted()
    z0 = huesos_cuerpo(m)[_hueso(m, "cabeza")][0][2] - 0.012 * _escala(m)
    movidos = 0
    for parte in partes:
        for v in parte.verts:
            if not v.is_valid:
                continue
            # En reposo: lo que los bultos y los lóbulos meten en el cuerpo, fuera.
            pen, nrm = cuerpo.dentro(v.co, 0.0015)
            if pen > 0:
                v.co = v.co + nrm * pen
                movidos += 1
            if v.co.z < z0:
                continue
            q = A @ v.co
            pen, nrm = cuerpo.dentro(q, holgura)
            if pen > 0:
                v.co = B @ (q + nrm * pen)
                movidos += 1
    return movidos


def _flecos(pj, nombre, cinta, n, largo, ancho, grueso, mat, huesos, margen=0.06, caida=0.7, pico=False):
    """Flecos en lágrima al final de una cinta (estrechos en la raíz, anchos y redondos abajo): cuelgan hacia T con
    algo de gravedad."""
    P, T, W, N, w, g = cinta.marco(cinta.L[-1])
    d = (T + Vector((0, 0, -1)) * caida).normalized()
    for j in range(n):
        u = (j / (n - 1) - 0.5) * w * (1 - 2 * margen)
        raiz = P + W * u - T * 0.004
        # Mechón de lana: ancho desde la raíz (en la ilustración no se estrechan arriba) y acabado en punta deshilachada.
        ts = (0.0, 0.25, 0.55, 0.80, 0.93, 1.0)
        rw = (0.40, 0.50, 0.50, 0.45, 0.32, 0.0)
        if pico:                     # el cabo corto acaba en picos (así se ve en la ilustración)
            ts, rw = (0.0, 0.35, 0.75, 1.0), (0.50, 0.46, 0.26, 0.0)
        pts = [raiz + d * largo * t for t in ts]
        rad = [(ancho * r, grueso * r * 1.1) for r in rw]
        pj.tubo(f"{nombre}{j}", pts, rad, mat, huesos, seg=6, pasos=1, ancho=W, tapas=("plana", "punta"))


def _hoja(pj, nombre, cinta, s, u, ang, largo, ancho, mat, huesos, sep=None):
    """Hoja del bordado: rombo redondeado de `largo` × `ancho`, girada `ang` (0 = hacia el principio de la cinta)."""
    sep = SEP_BORDADO if sep is None else sep
    ca, sa = math.cos(ang), math.sin(ang)
    forma = [(0.0, 0.0), (0.30, 0.42), (0.62, 0.50), (1.0, 0.0), (0.62, -0.50), (0.30, -0.42)]
    pts, nrm = [], None
    for (a, b) in forma:
        ds, du = a * largo * ca - b * ancho * sa, a * largo * sa + b * ancho * ca
        p, nrm = cinta.punto(s - ds, u + du, 1.0, sep)
        pts.append(p)
    pj.lamina(nombre, pts, nrm, mat, huesos)


# Separación del bordado sobre la cara de la cinta. Con 1,2 mm, donde la caída se tuerce y se dobla la cara de la malla
# (cuadriláteros alabeados entre filas) tapaba trozos de hojas y de las líneas; con 2,5 mm se ven enteras y de frente
# no se nota que flotan.
SEP_BORDADO = 0.0025


# Ramitas del bordado, medidas en la ilustración sobre el extremo del cabo: (u = posición a lo ancho, de −0,5 a 0,5;
# altura de la base sobre el borde de los flecos en m; tamaño relativo). Tallo inclinado hacia u > 0 y hojas en abanico.
RAMITAS = [(-0.36, 0.030, 0.90), (-0.16, 0.034, 1.0), (0.04, 0.028, 1.0), (0.24, 0.030, 1.0), (0.41, 0.022, 0.80)]


def bordado(pj, cinta, huesos, k=1.0):
    """Bordado del cabo largo: una línea gruesa cerca del borde de los flecos, otra fina arriba, y entre ellas cinco
    ramas de hojas abiertas en abanico (tallo inclinado, tres pares de hojas que se abren más abajo y una de punta)."""
    fin = cinta.L[-1]
    _P, _T, _W, _N, w, _g = cinta.marco(fin)
    for nombre, e, grosor in (("LineaBordado1", 0.012 * k, 0.0036 * k), ("LineaBordado2", 0.078 * k, 0.0022 * k)):
        filas = []
        for j in range(13):
            u = (j / 12 - 0.5) * w * 0.93
            a, _n = cinta.punto(fin - e - grosor / 2, u, 1.0, SEP_BORDADO)
            b, _n = cinta.punto(fin - e + grosor / 2, u, 1.0, SEP_BORDADO)
            filas.append((a, b))
        pj.tira(nombre, filas, lambda c, s=fin - e: cinta.punto(s, 0.0, 1.0)[1], "Bordado", huesos)
    inc = math.radians(22)
    largo_t = 0.036 * k
    for r, (fu, e0, tam) in enumerate(RAMITAS):
        u0 = fu * w
        s0 = fin - e0 * k
        L_ = largo_t * tam
        tallo = []
        for j in range(4):
            t = j / 3
            s = s0 - t * L_ * math.cos(inc)
            u = u0 + t * L_ * math.sin(inc)
            a, _n = cinta.punto(s, u - 0.0012 * k, 1.0, SEP_BORDADO - 0.0001)
            b, _n = cinta.punto(s, u + 0.0012 * k, 1.0, SEP_BORDADO - 0.0001)
            tallo.append((a, b))
        pj.tira(f"TalloBordado{r}", tallo, lambda c, s=s0: cinta.punto(s, 0.0, 1.0)[1], "Bordado", huesos)
        hojas = [(0.22, 1, 68, 0.0135), (0.22, -1, 68, 0.0135), (0.50, 1, 52, 0.0125), (0.50, -1, 52, 0.0125),
                 (0.76, 1, 36, 0.0110), (0.76, -1, 36, 0.0110), (1.0, 0, 0, 0.0105)]
        for h, (t, lado, abre, lh) in enumerate(hojas):
            s = s0 - t * L_ * math.cos(inc)
            u = u0 + t * L_ * math.sin(inc)
            _hoja(pj, f"HojaBordado{r}_{h}", cinta, s, u, inc + lado * math.radians(abre), lh * k * tam, 0.0062 * k * tam,
                  "Bordado", huesos)


# Medidas en la ilustración (píxel x, y; profundidad en metros respecto al punto mirado por la cámara, + más lejos).
# Se pasan a reposo con `desde_ilustracion` a través del hueso del tronco que los mueve (`Spine1`; la campanita,
# `Neck`).
#
# Cabo largo: ver `CABO_LARGO` (su raíz se mide en la ilustración).
# Cabo corto: cae por fuera del hombro izquierdo desde debajo de la vuelta de abajo; en la ilustración se ve casi de
# canto (unos 0,035 m) y acaba en dos picos.
CABO_CORTO_IMG = [
    (806, 580, 0.000, (0.45, 0.05, 0.89), 0.050, 0.015),
    (820, 612, -0.005, (0.55, 0.00, 0.83), 0.052, 0.014),
    (833, 642, -0.009, (0.62, -0.05, 0.78), 0.050, 0.013),
]
# Campanita: centro de la bola en la ilustración (bajo la barbilla, algo a la derecha del eje del cuello porque la cabeza
# va ladeada). Se busca la profundidad a la que queda colgada delante de la vuelta de arriba.
CAMPANITA_IMG = (693, 540)


def _cinta_ilustracion(m, filas, hueso, k):
    claves = []
    for px, py, prof, w, ancho, grueso in filas:
        p, wq = desde_ilustracion(m, hueso, px, py, prof, w)
        claves.append((p, wq, ancho * k, grueso * k))
    return claves


# ---------------------------------------------------------------- cabo largo: cinta de marco móvil
# Una sola cinta de punto con grosor a lo largo de una línea central en 3D. Se hace con un marco móvil (T a lo largo, W a
# lo ancho, N = T × W) que avanza desde la raíz y gira, tramo a tramo, con tres ángulos totales en grados:
#   flexión  (sobre W; + dobla hacia N): el arco del lomo y el pliegue;
#   torsión  (sobre T): la normal gira poco a poco: de la cara que da a la cámara en la raíz a la de arriba en el lomo,
#            y en el pliegue se vuelca hasta enseñar el derecho en la caída;
#   en el plano (sobre N): lo poco que cede el punto.
# Cada tramo reparte sus ángulos a lo largo de su largo y las juntas se suavizan con `rampa` (m), así no hay quiebros.
# El `sesgo` (°) gira las filas de la malla dentro de la tela (de W hacia T): un pliegue sesgado dobla la cinta sobre una
# línea oblicua, como un doblez de verdad, y la tela sale torcida hacia un lado (la caída se va hacia la izquierda de la
# imagen y por la derecha se ve el interior de la U). La flexión de cada tramo dobla sobre la dirección de sus filas; el
# sesgo pasa de un tramo a otro con `rampa_sesgo` (m), largo para que las filas no se crucen en los cantos.
# Tramos (ronda 4, seis): raíz (sube de detrás del hombro derecho, ancha y de cara a la cámara: es la tela oscura, el
# envés, que en la ilustración llena lo que hay entre el lomo y la caída), lomo y lomo2 (el arco grande de arriba, con la
# cara de arriba a la vista), pliegue (la tela se vuelca sobre una línea sesgada: la caída sale de debajo del lomo, torcida
# hacia la izquierda de la imagen) y caída y caida2 (baja en diagonal de cara a la cámara, ensanchándose hasta los flecos).
# La raíz se mide en la ilustración: píxel, profundidad (m, + más lejos que el punto mirado) y la dirección de T en ejes
# de la cámara (`guinada` hacia la cámara desde «izquierda de la imagen», `cabeceo` hacia arriba) y el giro de N sobre T
# (`alabeo`, desde «lo más arriba posible»). Los tramos son propios de la tela y no dependen de la cámara. Los valores
# salen de ajustar a la v2, contra el cuerpo real (modelo fino posado con su PoseReferencia, que tapa con el brazo, la mano
# y las vueltas: la cinta se rasteriza con profundidad), la silueta roja de la ilustración en la zona del cabo (IoU y
# distancia entre bordes), el rojo pintado entre el lomo y la caída que queda sin cubrir (el hueco), la base de los
# flecos, la dirección de la caída, la cara de arriba del lomo y la caída de cara a la cámara, sin filas cruzadas en los
# cantos y sin tocar el cuerpo (en reposo ni posado). Herramientas y resultados: Art/Personajes/gato/respaldo/
# ajuste_cabo_ronda4/ (la ronda 3, con el maniquí y cuatro tramos, en ajuste_cabo_ronda3/).
CABO_LARGO = {
    "px": 439.9, "py": 635.0, "prof": 0.04, "guinada": 55.5, "cabeceo": 30.8, "alabeo": -87.0,
    "rampa": 0.019, "rampa_sesgo": 0.045, "ancho": (0.112, 0.136), "grueso": (0.0155, 0.0140),
    # (nombre, largo m, flexión °, torsión °, en el plano °, sesgo °)
    "tramos": (("raiz", 0.06, 14.5, 37.2, -3.2, -3.9),
               ("lomo", 0.092, -66.7, 40.0, 10.2, 0.7),
               ("pliegue", 0.049, -88.4, 47.3, -15.9, -60.0),
               ("caida", 0.134, -10.7, -60.0, -25.7, -20.4)),
}


CABO_LADOS = 10          # vértices de la sección de la cinta (cantos redondos)
FLECOS_CAIDA = 1.0       # peso de la gravedad en la dirección de los flecos (0 = siguen la cinta)


def marcos_cabo(m, c=None, ds=0.004, reposo=True):
    """Fotogramas (P, T, W, N, ancho, grueso, s) del cabo largo de la raíz al final. En reposo (por defecto) o, con
    `reposo=False`, con el tronco en la pose de la ilustración (donde se mide)."""
    c = CABO_LARGO if c is None else c
    k = _escala(m)
    cam = m["referencia"]["camara"]
    der, arr, hacia = ejes_camara(cam)
    P = desproyectar(cam, c["px"], c["py"], c["prof"])
    gu, ca, al = math.radians(c["guinada"]), math.radians(c["cabeceo"]), math.radians(c["alabeo"])
    T = (-der * math.cos(gu) * math.cos(ca) + hacia * math.sin(gu) * math.cos(ca) + arr * math.sin(ca)).normalized()
    N = Quaternion(T, al) @ (arr - T * arr.dot(T)).normalized()
    W = N.cross(T).normalized()
    lims, a = [], 0.0
    for nombre, largo, fl, to, pl, se in c["tramos"]:
        lims.append((a, a + largo * k, math.radians(fl), math.radians(to), math.radians(pl), math.radians(se)))
        a += largo * k
    L = a
    n = max(2, int(round(L / ds)))
    ds = L / n
    r, rs = c["rampa"] * k, c["rampa_sesgo"] * k

    def caja(x, a0, b0, rr):
        return 0.5 * (math.erf((x - a0) / rr) - math.erf((x - b0) / rr))

    def sesgo(x):
        return sum(se * caja(x, a0, b0, rs) for a0, b0, _f, _t, _p, se in lims)
    out = []
    for i in range(n + 1):
        s = i * ds
        t = s / L
        w = c["ancho"][0] + (c["ancho"][1] - c["ancho"][0]) * suave(0.45, 1.0, t)
        if "ensanche" in c:       # (dónde, cuánto, semiancho) en fracción del largo: la tela se abre donde vuelca
            tc, extra, sa = c["ensanche"]
            w += extra * math.exp(-((t - tc) / sa) ** 2)
        w *= k
        g = (c["grueso"][0] + (c["grueso"][1] - c["grueso"][0]) * t) * k
        psi = sesgo(s)
        # W de la fila: va sesgada (D) y alargada para que el ancho medido de canto a canto siga siendo w.
        out.append((P.copy(), T.copy(), (W * math.cos(psi) + T * math.sin(psi)) / math.cos(psi), N.copy(), w, g, s))
        if i == n:
            break
        sm = s + ds / 2
        fx = tx = gx = 0.0
        for a0, b0, fl, to, pl, _se in lims:
            caja_ = caja(sm, a0, b0, r) / max(b0 - a0, 1e-4)
            fx, tx, gx = fx + fl * caja_, tx + to * caja_, gx + pl * caja_
        psi = sesgo(sm)
        D = W * math.cos(psi) + T * math.sin(psi)
        om = -D * fx + T * tx + N * gx
        ang = om.length * ds
        if ang > 1e-9:
            q = Quaternion(om.normalized(), ang)
            T, W = (q @ T).normalized(), q @ W
            W = (W - T * W.dot(T)).normalized()
            N = T.cross(W)
        P = P + T * ds
    if reposo:
        Mi = deformacion_pose(m, _hueso(m, "pecho")).inverted()
        R = Mi.to_3x3()
        out = [(Mi @ P_, (R @ T_).normalized(), R @ W_, (R @ N_).normalized(), w_, g_, s_)
               for P_, T_, W_, N_, w_, g_, s_ in out]
    return out


class Banda:
    """Cinta gruesa por fotogramas de `marcos_cabo`, con la interfaz de `Cinta` (`L`, `marco`, `punto`) para el bordado
    y los flecos. `cara` = +1 si el derecho (el bordado) es la cara +N, −1 si es la −N."""

    def __init__(self, fr, cara=1.0):
        self.fr = fr
        self.L = [f[6] for f in fr]
        self.cara = cara
        self.s_vert = {}

    def marco(self, s):
        s = max(0.0, min(self.L[-1], s))
        i = next((j for j in range(len(self.L) - 1) if self.L[j + 1] >= s), len(self.L) - 2)
        t = (s - self.L[i]) / max(self.L[i + 1] - self.L[i], 1e-9)
        a, b = self.fr[i], self.fr[i + 1]
        T = a[1].lerp(b[1], t).normalized()
        W = a[2].lerp(b[2], t)       # dirección de la fila (sesgada y alargada): el bordado y los flecos la siguen
        return (a[0].lerp(b[0], t), T, W, T.cross(W).normalized() * self.cara, a[4] + (b[4] - a[4]) * t,
                a[5] + (b[5] - a[5]) * t)

    def punto(self, s, u, lado=1.0, sep=0.0):
        P, _T, W, N, w, g = self.marco(s)
        return P + W * u + N * lado * (g / 2 + sep), N * lado

    def filas(self, paso=0.014, angulo=9.0, fino=(0.10, 0.009)):
        """Índices de los fotogramas que hacen falta: uno cada `paso` m y más donde la tela gira (pliegue). En los últimos
        `fino[0]` m (el bordado) una cada `fino[1]` m: entre filas la cara es un cuadrilátero alabeado y, si la cinta se
        tuerce, su diagonal tapaba trozos de las hojas."""
        sel = [0]
        ca = math.cos(math.radians(angulo))
        for i in range(1, len(self.fr) - 1):
            a, b = self.fr[sel[-1]], self.fr[i]
            p_ = fino[1] if b[6] > self.L[-1] - fino[0] else paso
            if b[6] - a[6] >= p_ or a[1].dot(b[1]) < ca or a[3].dot(b[3]) < ca:
                sel.append(i)
        if self.L[-1] - self.L[sel[-1]] < paso * 0.35 and len(sel) > 1:
            sel.pop()
        sel.append(len(self.fr) - 1)
        return sel

    def construir(self, pj, nombre, mat, huesos, lados=12, pot=0.45, paso=0.014):
        """Malla de la cinta: sección de cantos redondos (superelipse) por fila, tapas en la raíz y en el final. Guarda
        la UV (u a lo largo, v a lo ancho) y la s de cada vértice (para los pesos)."""
        filas, uv = [], {}
        for i in self.filas(paso):
            P, T, W, N, w, g, s = self.fr[i]
            fila = []
            for kk in range(lados):
                a = 2 * math.pi * kk / lados
                c_, s_ = math.cos(a), math.sin(a)
                su = math.copysign(abs(c_) ** pot, c_) * w / 2
                sn = math.copysign(abs(s_) ** pot, s_) * g / 2
                v = pj.bm.verts.new(P + W * su + N * sn)
                fila.append(v)
                uv[v] = (s / PUNTO_M, su / PUNTO_M)
                self.s_vert[_clave(v.co)] = s
            filas.append(fila)
        caras = []
        for f0, f1 in zip(filas, filas[1:]):
            for kk in range(lados):
                k2 = (kk + 1) % lados
                caras.append(pj.bm.faces.new((f0[kk], f0[k2], f1[k2], f1[kk])))
        caras.append(pj.bm.faces.new(list(reversed(filas[0]))))
        caras.append(pj.bm.faces.new(filas[-1]))
        parte = pj._parte(nombre, huesos)
        pj._cerrar(parte, [v for f in filas for v in f], caras, mat)
        pj.uv_vertices(uv)
        return parte

    def linea(self):
        return _Linea([f[0] for f in self.fr])


def _clave(co):
    return (round(co[0], 6), round(co[1], 6), round(co[2], 6))


def _pesos_banda(banda, cadena):
    """Pesos del cabo por la s de cada vértice (la de la cinta; los flecos y el bordado, la del vértice de la cinta más
    cercano): cada hueso de la cadena lleva un tramo igual y se mezcla con el siguiente."""
    from mathutils.kdtree import KDTree
    claves = list(banda.s_vert.items())
    arbol = KDTree(len(claves))
    for i, (c_, _s) in enumerate(claves):
        arbol.insert(c_, i)
    arbol.balance()
    n = len(cadena)
    L = banda.L[-1]

    def w(co):
        s = banda.s_vert.get(_clave(co))
        if s is None:
            _co, i, _d = arbol.find(co)
            s = claves[i][1]
        x = s / max(L, 1e-6) * n - 0.5
        a = max(0, min(n - 1, int(math.floor(x))))
        t = max(0.0, min(1.0, x - a))
        if x < 0:
            return {cadena[0]: 1.0}
        if a >= n - 1:
            return {cadena[-1]: 1.0}
        return {cadena[a]: 1.0 - t, cadena[a + 1]: t}
    return w


def bufanda(m, cuerpo=None, coleccion=None):
    """Bufanda roja de punto grueso: dos vueltas gordas al cuello (la de arriba monta sobre la de abajo), el cabo
    corto que cae sobre el hombro izquierdo y el cabo largo con el bordado y los flecos. Devuelve
    (Gato_Bufanda, Gato_Bufanda_Cabo)."""
    cuerpo = cuerpo or Cuerpo(m=m)
    k = _escala(m)
    cc = _v(m["cuello"]["centro"])
    cuello, pecho = _hueso(m, "cuello"), _hueso(m, "pecho")
    huesos = huesos_cuerpo(m)
    huesos.update(huesos_accesorios(m))
    geo = geometria_bufanda(m)

    pj = Pieza("Gato_Bufanda", huesos, MATERIALES)
    for i, nombre in enumerate(("abajo", "arriba")):
        hs = [cuello, pecho] if nombre == "abajo" else [cuello]
        _vuelta_gorda(pj, f"Vuelta_{nombre}", m, cuerpo, BUF[nombre], geo[nombre], hs, semilla=3.7 * i + 1.3,
                      crecer=(lambda th: _hueco_vueltas(m, th)) if nombre == "abajo" else None)
    _despejar_cabeza(m, cuerpo, [p_ for p_ in pj.partes if p_.nombre.startswith("Vuelta_")])
    # Cabo corto del hombro izquierdo (el otro extremo de la bufanda: asoma bajo la vuelta de abajo).
    claves = _cinta_ilustracion(m, CABO_CORTO_IMG, pecho, k)
    claves[0] = (cuerpo.apoyar(claves[0][0], 0.01 * k),) + claves[0][1:]
    corto = Cinta(claves, pasos=3)
    corto.construir(pj, "CaboCorto", "Bufanda", [pecho], lados=10)
    _flecos(pj, "FlecoCorto", corto, 2, 0.024 * k, 0.0240 * k, 0.0080 * k, "BufandaOscura", [pecho], margen=0.25, caida=0.2, pico=True)
    obj = pj.objeto("Gato_Bufanda", coleccion)

    # Cabo largo: una sola cinta (raíz, lomo, pliegue y caída) con el bordado y los flecos, y sus huesos en cadena.
    pc = Pieza("Gato_Bufanda_Cabo", huesos, MATERIALES)
    cadena = [f"Bufanda{i}" for i in range(1, 5)]
    banda = _cabo_largo(m)
    banda.construir(pc, "Cabo", "Bufanda", cadena, lados=CABO_LADOS)
    # Los flecos siguen la diagonal de la caída (su dirección al final), con poco peso: cuelgan al viento, no a plomo.
    _flecos(pc, "Fleco", banda, 6, 0.048 * k, 0.0165 * k, 0.0075 * k, "BufandaOscura", cadena, margen=0.09,
            caida=FLECOS_CAIDA)
    bordado(pc, banda, cadena, k)
    pesos = {i: _pesos_banda(banda, cadena) for i in range(len(pc.partes))}
    cabo = pc.objeto("Gato_Bufanda_Cabo", coleccion, pesos=pesos)
    return obj, cabo


def _cabo_largo(m):
    """El cabo largo en reposo como `Banda`. El derecho (bordado) es la cara que la caída enseña a la cámara de la
    ilustración."""
    fin = marcos_cabo(m, reposo=False)[-1]
    _der, _arr, hacia = ejes_camara(m["referencia"]["camara"])
    return Banda(marcos_cabo(m), cara=1.0 if fin[3].dot(hacia) > 0 else -1.0)


class _Linea:
    """Línea central de varias cintas seguidas (para los pesos y los huesos del cabo)."""

    def __init__(self, puntos):
        self.P = puntos
        self.L = [0.0]
        for a, b in zip(puntos, puntos[1:]):
            self.L.append(self.L[-1] + (b - a).length)

    def punto(self, s):
        s = max(0.0, min(self.L[-1], s))
        i = next((k for k in range(len(self.L) - 1) if self.L[k + 1] >= s), len(self.L) - 2)
        t = (s - self.L[i]) / max(self.L[i + 1] - self.L[i], 1e-9)
        return self.P[i].lerp(self.P[i + 1], t)


# ---------------------------------------------------------------- campanita


def _campanita_marco(m):
    """(centro, radio, eje arriba, delante) de la campanita en reposo: el centro sale del píxel de la ilustración
    (`CAMPANITA_IMG`) a la profundidad a la que cuelga delante de la vuelta de arriba."""
    k = _escala(m)
    geo = geometria_bufanda(m)
    va = BUF["arriba"]
    cc = _v(m["cuello"]["centro"])
    r = 0.0245 * k
    cuello = _hueso(m, "cuello")
    mejor = None
    for i in range(121):
        prof = -0.30 + 0.0025 * i
        q = desde_ilustracion(m, cuello, CAMPANITA_IMG[0], CAMPANITA_IMG[1], prof)
        th = math.atan2(q.x - cc.x, -(q.y - cc.y))
        frente = geo["arriba"](th)
        radial = Vector((frente.x - cc.x, frente.y - cc.y, 0)).normalized()
        esperado = frente + radial * (_por_angulo(va["grueso"], th) * k / 2 + r * 0.80)
        err = Vector((q.x - esperado.x, q.y - esperado.y)).length
        if mejor is None or err < mejor[0]:
            mejor = (err, q, radial)
    _e, c, radial = mejor
    # Cuelga algo inclinada: lo de arriba hacia la bufanda y lo de abajo hacia delante.
    arriba = (Vector((0, 0, 1)) - radial * 0.30).normalized()
    delante = (radial - arriba * radial.dot(arriba)).normalized()
    return c, r, arriba, delante


def campanita(m, cuerpo=None, coleccion=None):
    """Cascabel dorado colgado de una anilla que sale de la vuelta de arriba, bajo la barbilla: casquete tostado con
    costura en relieve, cara de oro, ojo de cerradura (agujero redondo y ranura hacia abajo), orejeta arriba y brillo
    cálido arriba a la izquierda. Devuelve Gato_Campanita."""
    k = _escala(m)
    huesos = huesos_cuerpo(m)
    huesos.update(huesos_accesorios(m))
    c, r, arriba, delante = _campanita_marco(m)
    lado = arriba.cross(delante).normalized()          # +X del gato (a la derecha de quien la mira de frente)
    R3 = Matrix((lado, -delante, arriba)).transposed()   # local x = izquierda del gato, y = atrás, z = arriba
    giro = R3.to_4x4()
    pj = Pieza("Gato_Campanita", huesos, MATERIALES)
    hs = ["Campanita"]
    costura = math.cos(math.radians(180 * 4 / 10))      # anillo 4 de 10: z local = 0,309

    bola_p = pj.forma("Bola", c, (r, r, r), "CampanitaOscura", hs, seg=12, anillos=10, giro=giro)
    # Banda del ecuador: el borde del casquete, que se arquea sobre la cara de oro (alto delante y detrás, bajo a los
    # lados, como una visera) y lleva remaches. El casquete, de bronce oscuro, es lo que queda por encima.
    def zb(phi):
        return r * (0.10 + 0.36 * math.sin(phi) ** 2)
    pj.pintar(bola_p, "Casquete", lambda q: zb(math.atan2(q.y, q.x)) - q.z)
    banda = []
    for i in range(16):
        phi = 2 * math.pi * i / 16
        z_ = zb(phi)
        rr = math.sqrt(max(r * r - z_ * z_, 0.0)) + 0.0010 * k
        banda.append(c + R3 @ Vector((math.cos(phi) * rr, math.sin(phi) * rr, z_)))
    pj.tubo("Banda", banda, [0.0019 * k] * 16, "CampanitaOscura", hs, seg=3, pasos=1, cerrado=True)
    for i in range(9):
        phi = math.radians(-90 - 72 + 18 * i)   # remaches por delante (−90° es el frente)
        z_ = zb(phi)
        rr = math.sqrt(max(r * r - z_ * z_, 0.0)) + 0.0029 * k
        pr = c + R3 @ Vector((math.cos(phi) * rr, math.sin(phi) * rr, z_))
        nrm = (pr - c).normalized()
        t1 = nrm.cross(R3 @ Vector((0, 0, 1))).normalized() * 0.0013 * k
        t2 = t1.cross(nrm).normalized() * 0.0013 * k
        pj.lamina(f"Remache{i}", [pr + t1, pr + t2, pr - t1, pr - t2], nrm, "Laton", hs)
    # Cara de oro: ventana bajo la costura (que se ve en arco por la inclinación), con canto tostado a los lados y abajo.
    ventana = []
    for i in range(18):
        t = 2 * math.pi * i / 18
        u, v = 0.80 * math.sin(t), -0.12 + 0.60 * math.cos(t)
        if v > 0.44 - 0.40 * u * u:            # arriba, la sigue la banda (en arco)
            v = 0.44 - 0.40 * u * u
        ventana.append((u * r, v * r))
    pj.calco("Ventana", bola_p, ventana, "Campanita", hs, origen=c, derecha=lado, hacia=-delante,
             separacion=0.0012 * k, escalas=(1.0, 0.72, 0.44, 0.16))
    # Ojo de cerradura: agujero redondo con la ranura hacia abajo (en la ilustración, de 0,3 r y hasta 0,75 r).
    ojo = [(0.0, 0.02), (0.12, -0.02), (0.18, -0.13), (0.13, -0.25), (0.065, -0.30), (0.065, -0.76), (-0.065, -0.76),
           (-0.065, -0.30), (-0.13, -0.25), (-0.18, -0.13), (-0.12, -0.02)]
    pj.calco("Ojo", bola_p, [(u * r, v * r) for u, v in ojo], "Ranura", hs, origen=c, derecha=lado, hacia=-delante,
             separacion=0.0016 * k, escalas=(1.0, 0.7, 0.4, 0.15))
    # Brillo cálido arriba a la izquierda de la cara de oro (a la izquierda de la imagen: derecha del gato).
    brillo = [(-0.36 * r + math.cos(a) * 0.17 * r, 0.06 * r + math.sin(a) * 0.10 * r) for a in [2 * math.pi * i / 8 for i in range(8)]]
    pj.calco("Brillo", bola_p, brillo, "CampanitaBrillo", hs, origen=c, derecha=lado, hacia=-delante,
             separacion=0.0016 * k, escalas=(1.0, 0.5))
    # Orejeta arriba y anilla que la atraviesa y se mete en la vuelta de arriba.
    top = c + arriba * (r * 1.02)
    pj.forma("Orejeta", top + arriba * 0.0035 * k, (0.0062 * k, 0.0050 * k, 0.0055 * k), "CampanitaOscura", hs, seg=8,
             anillos=5, giro=giro)
    ra, gr = 0.0140 * k, 0.0025 * k
    ca = top + arriba * (ra * 0.55)          # la anilla pasa por la orejeta
    anillo = [ca + lado * math.sin(a) * ra * 0.92 + arriba * math.cos(a) * ra for a in [2 * math.pi * i / 12 for i in range(12)]]
    pj.tubo("Anilla", anillo, [gr] * 12, "Laton", hs, seg=6, pasos=1, cerrado=True)
    return pj.objeto("Gato_Campanita", coleccion)


# ---------------------------------------------------------------- bolso y correa


# Bolso medido en la ilustración (más pequeño que la caja de medidas.json, que incluye la inclinación): ancho y alto
# del frente, fondo con el fuelle, centro en la ilustración (píxel y profundidad) e inclinación en su plano. La
# orientación de la cara es la de medidas.json → bolso.normal_cara.
BOLSO = {"ancho": 0.136, "alto": 0.136, "fondo": 0.052, "pixel": (452.5, 859.4), "prof": -0.123, "inclinacion": -7.0}


def _bolso_marco(m, cuerpo):
    """(centro, eu, ev, ew, ancho, alto, fondo) del bolso: eu a lo ancho hacia el centro del gato (donde entra la
    correa de delante), ev arriba, ew la cara de delante. Se aparta del cuerpo si se mete."""
    b = m["bolso"]
    W, H, D = BOLSO["ancho"] * _escala(m), BOLSO["alto"] * _escala(m), BOLSO["fondo"] * _escala(m)
    ew = _v(b["normal_cara"]).normalized()
    ev = Vector((0, 0, 1))
    eu = ev.cross(ew).normalized()
    if eu.x < 0:
        eu = -eu
    # Inclinado como en la ilustración: la esquina de dentro (la de la correa) algo más baja.
    rot = Matrix.Rotation(math.radians(BOLSO["inclinacion"]), 3, ew)
    eu, ev = (rot @ eu).normalized(), (rot @ ev).normalized()
    c = desde_ilustracion(m, _hueso(m, "cadera"), BOLSO["pixel"][0], BOLSO["pixel"][1], BOLSO["prof"])
    # Apartarlo del cuerpo: muestras del dorso y de los costados.
    for _it in range(8):
        peor = 0.0
        for iu in range(-4, 5):
            for iv in range(-3, 4):
                p = c + eu * (iu / 4) * W * 0.46 + ev * (iv / 3) * H * 0.42 - ew * D * 0.48
                pen, _n = cuerpo.dentro(p, 0.004)
                peor = max(peor, pen)
        if peor <= 1e-4:
            break
        c = c + ew * peor
    return c, eu, ev, ew, W, H, D


def _superelipse(x, p):
    return math.copysign(abs(x) ** p, x)


def bolso(m, cuerpo=None, coleccion=None):
    """Bandolera de cuero: cuerpo con fuelle, cara algo abombada y fondo redondo; tapa que cubre algo más de la mitad
    del frente, ceñida al cuerpo, con las esquinas redondeadas, los cantos claros y pespunte claro; hebilla de latón
    con su hebijón sobre el borde de la tapa, pasador cosido en la tapa y tira de abajo cosida al cuerpo; trabillas en
    las dos esquinas de arriba; esquinas rozadas. La correa (`_correa`) sale de la trabilla de dentro. Devuelve
    (Gato_Bolso, Gato_Correa)."""
    cuerpo = cuerpo or Cuerpo(m=m)
    huesos = huesos_cuerpo(m)
    cadera = _hueso(m, "cadera")
    c, eu, ev, ew, W, H, D = _bolso_marco(m, cuerpo)
    M3 = Matrix((eu, ew, ev)).transposed()          # local x = ancho, y = fondo (delante +), z = alto
    pj = Pieza("Gato_Bolso", huesos, MATERIALES)
    hs = [cadera]
    a, b_, h = W / 2, D / 2, H / 2
    bomba = 0.008

    def caja(q, d):
        eta = math.asin(max(-1.0, min(1.0, d.z)))
        om = math.atan2(d.y, d.x)
        e1 = 0.60 if d.z > 0 else 0.62       # arriba mullido (la tapa se ciñe encima); fondo redondo
        e2 = 0.30
        ce = _superelipse(math.cos(eta), e1)
        x = a * ce * _superelipse(math.cos(om), e2)
        y = b_ * ce * _superelipse(math.sin(om), e2)
        z = h * _superelipse(math.sin(eta), e1)
        y *= 1.0 - 0.16 * (z / h + 1) / 2      # fuelle algo más estrecho arriba
        if y > 0:
            y += bomba * (1 - (x / a) ** 2) * (1 - (z / h) ** 2)
        return Vector((x, y, z))
    cuerpo_b = pj.forma("CuerpoBolso", c, (1, 1, 1), "Cuero", hs, seg=16, anillos=12, deformar=caja, giro=M3.to_4x4())

    def borde(q):
        # Cantos claros: donde dos coordenadas normalizadas están cerca de su máximo.
        xs = sorted((abs(q.x) / a, abs(q.y) / b_, abs(q.z) / h))
        return 0.84 - xs[1]
    pj.pintar(cuerpo_b, "CueroClaro", borde)
    # Rozaduras en las esquinas de abajo (manchas claras irregulares).
    for sx in (-1, 1):
        pj.pintar(cuerpo_b, "CueroClaro", lambda q, sx=sx: ((q.x - sx * a * 0.78) / (a * 0.24)) ** 2 + ((q.z + h * 0.80) / (h * 0.18)) ** 2
                  + 0.5 * math.sin(q.x * 900) * math.sin(q.z * 700) - 1.0, sobre="Cuero")

    def L(x, y, z):
        return c + M3 @ Vector((x, y, z))
    arbol_b = pj._bvh([cuerpo_b])

    def rayo_b(o, d):
        d = Vector(d).normalized()
        loc, nrm, _i, _d = arbol_b.ray_cast(Vector(o), d, 1.0)
        if loc is None:
            return None, None
        return loc, (-nrm if nrm.dot(d) > 0 else nrm)

    def frente(x, z, sep=0.0):
        """Punto y normal de la cara de delante del cuerpo en (x, z) locales."""
        loc, nrm = rayo_b(L(x, b_ + 0.05, z), -ew)
        return loc + nrm * sep, nrm

    # Tapa: lámina ceñida al cuerpo, de atrás arriba por encima hasta el 58 % del frente.
    zt0 = h - 0.58 * H
    gt, hol = 0.0050, 0.0016
    Rc = 0.030                 # esquinas de abajo de la tapa, bien redondas
    comba = 0.007              # el borde de abajo de la tapa baja en curva por el medio

    def bajar(x, z):
        """El borde de abajo de la tapa no es recto: baja `comba` en el medio (y nada en las esquinas)."""
        rampa = max(0.0, min(1.0, (zt0 + 0.035 - z) / 0.035))
        return z - comba * max(0.0, 1.0 - (x / (a + 0.0035)) ** 2) * rampa
    perfil = [("atras", -b_ * 0.55, h - 0.010), ("arriba", -b_ * 0.70, 0.0), ("arriba", -b_ * 0.25, 0.0), ("arriba", b_ * 0.20, 0.0),
              ("arriba", b_ * 0.62, 0.0), ("arriba", b_ * 0.86, 0.0)]
    for z in (h - 0.010, h - 0.030, zt0 + 0.040, zt0 + 0.020, zt0 + 0.009, zt0 + 0.003, zt0):
        perfil.append(("delante", 0.0, z))

    def superficie(region, x, u, z):
        """Punto (y normal) de la cara de fuera de la tapa: proyección desde el centro del bolso sobre el cuerpo, a
        `hol` + medio grueso (así la tapa se ciñe también a las esquinas redondas de arriba)."""
        if region == "delante":
            obj_ = Vector((x, b_ + 0.004, z))
        elif region == "arriba":
            obj_ = Vector((x, u, h))
        else:
            obj_ = Vector((x, -b_ - 0.004, z))
        d = (M3 @ obj_).normalized()
        loc, nrm = rayo_b(c, d)
        if loc is None:
            return None, None
        if nrm.dot(d) < 0:
            nrm = -nrm
        return loc + nrm * (hol + gt / 2), nrm

    # Medio ancho de cada fila; abajo, las esquinas redondas.
    puntos0 = [superficie(r_, 0.0, u, z)[0] for (r_, u, z) in perfil]
    Lp = [0.0]
    for p0, p1 in zip(puntos0, puntos0[1:]):
        Lp.append(Lp[-1] + (p1 - p0).length)

    def medio(i):
        xs = a + 0.0035
        dfin = Lp[-1] - Lp[i]
        if dfin < Rc:
            xs = a + 0.0035 - Rc + math.sqrt(max(0.0, Rc * Rc - (Rc - dfin) ** 2))
        return xs
    cols = 9
    filas = []
    for i, (r_, u, z) in enumerate(perfil):
        wv = medio(i)
        fila = []
        for j in range(cols):
            x = (j / (cols - 1) * 2 - 1) * wv
            p, _n = superficie(r_, x, u, bajar(x, z) if r_ == "delante" else z)
            fila.append(pj.bm.verts.new(p))
        filas.append(fila)
    caras = []
    for f0, f1 in zip(filas, filas[1:]):
        for j in range(cols - 1):
            caras.append(pj.bm.faces.new((f0[j], f0[j + 1], f1[j + 1], f1[j])))
    tapa = pj._parte("Tapa", hs)
    pj._cerrar(tapa, [v for f in filas for v in f], caras, "Cuero", recalcular=False)
    for f in caras:
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - c) < 0:
            f.normal_flip()
    fijas = set(tapa.verts)
    pj.engrosar(tapa, gt)
    for f in tapa.caras():
        n_ = sum(1 for v in f.verts if v in fijas)
        if 0 < n_ < len(f.verts):
            f.smooth = False
            f.material_index = pj._mat("CueroClaro")
    arbol_t = pj._bvh([tapa])

    def tapa_en(x, i_f, sep=0.0):
        """Cara de fuera de la tapa en (x, fila fraccionaria i_f del perfil)."""
        i = max(0, min(len(perfil) - 2, int(i_f)))
        t = i_f - i
        r0, u0, z0 = perfil[i]
        r1, u1, z1 = perfil[i + 1]
        for f in (1.0, 0.96, 0.92, 0.85, 0.75):
            if r0 == "delante" or r1 == "delante":
                z = z0 + (z1 - z0) * t if r0 == r1 else (h - 0.004)
                o, d = L(x * f, b_ + 0.06, z), -ew
            else:
                o, d = L(x * f, u0 + (u1 - u0) * t, h + 0.06), -ev
            loc, nrm, _i, _d = arbol_t.ray_cast(o, d.normalized(), 1.0)
            if loc is not None:
                if nrm.dot(d) > 0:
                    nrm = -nrm
                return loc + nrm * sep, nrm
        p, nrm = superficie("delante", x * 0.8, 0.0, z0)
        return p + nrm * (gt / 2 + sep), nrm

    # Pespunte de la tapa: a 6 mm del borde, por los lados (desde la vuelta de arriba), las esquinas y abajo.
    ins = 0.0062
    i_ini = 6.4
    i_fin = len(perfil) - 1
    zf = [perfil[i][2] for i in range(len(perfil))]

    def i_de_z(z):
        for i in range(6, len(perfil) - 1):
            if zf[i] >= z >= zf[i + 1]:
                return i + (zf[i] - z) / max(zf[i] - zf[i + 1], 1e-9)
        return float(len(perfil) - 1)
    wfin = a + 0.0035
    ruta = []
    for t in range(5):
        z = (h - 0.014) + ((zt0 + Rc) - (h - 0.014)) * t / 4
        ruta.append((-(wfin - ins), i_de_z(bajar(-(wfin - ins), z))))
    for t in range(1, 6):
        ang = math.pi / 2 * t / 5
        x_ = -(wfin - Rc) - (Rc - ins) * math.cos(ang)
        ruta.append((x_, i_de_z(bajar(x_, zt0 + Rc - (Rc - ins) * math.sin(ang)))))
    for t in range(1, 4):
        x_ = -(wfin - Rc) + 2 * (wfin - Rc) * t / 4
        ruta.append((x_, i_de_z(bajar(x_, zt0 + ins))))
    for t in range(0, 6):
        ang = math.pi / 2 - math.pi / 2 * t / 5
        x_ = (wfin - Rc) + (Rc - ins) * math.cos(ang)
        ruta.append((x_, i_de_z(bajar(x_, zt0 + Rc - (Rc - ins) * math.sin(ang)))))
    for t in range(1, 5):
        z = (zt0 + Rc) + ((h - 0.014) - (zt0 + Rc)) * t / 4
        ruta.append((wfin - ins, i_de_z(bajar(wfin - ins, z))))
    p3 = [tapa_en(x, i_f) for x, i_f in ruta]
    pj.pespunte("PespunteTapa", [p for p, _n in p3], [n for _p, n in p3], "Pespunte", hs, paso=0.0090)
    # Pespunte del frente del cuerpo, por debajo de la tapa: lados y fondo.
    ruta_f = []
    zb = -h + 0.014
    for t in range(4):
        ruta_f.append((-a + 0.011, zt0 - 0.004 - (zt0 - 0.004 - zb - 0.026) * t / 3))
    for t in range(1, 6):
        ang = math.pi / 2 * t / 5
        ruta_f.append((-a + 0.011 + 0.026 * (1 - math.cos(ang)), zb + 0.026 * (1 - math.sin(ang))))
    for t in range(1, 4):
        ruta_f.append((-a + 0.037 + (2 * a - 0.074) * t / 3, zb))
    for t in range(1, 6):
        ang = math.pi / 2 * t / 5
        ruta_f.append((a - 0.037 + 0.026 * math.sin(ang), zb + 0.026 * (1 - math.cos(ang))))
    for t in range(1, 4):
        ruta_f.append((a - 0.011, zb + 0.026 + (zt0 - 0.004 - zb - 0.026) * t / 3))
    pf = [frente(x, z) for x, z in ruta_f]
    pj.pespunte("PespunteFrente", [p for p, _n in pf], [n for _p, n in pf], "Pespunte", hs, paso=0.0090)

    # Hebilla, algo hacia el lado de fuera, sobre el borde de la tapa (lo cruza por su tercio de arriba): pasador cosido
    # en la tapa que acaba en el travesaño, marco con hebijón y tira de abajo cosida al cuerpo que sube por el marco.
    xb = -0.022
    wb, hb, rb = 0.034, 0.029, 0.0022
    z_marco = bajar(xb, zt0) - 0.005
    # Pasador.
    pa, na = tapa_en(xb, i_de_z(zt0 + 0.036), 0.0016)
    pb, nb = tapa_en(xb, i_de_z(zt0 + 0.004), 0.0016)
    eje_v = (pa - pb).normalized()
    eje_u = eje_v.cross(nb).normalized()
    if eje_u.dot(eu) < 0:
        eje_u = -eje_u
    lp = (pa - pb).length
    cpas = (pa + pb) / 2
    pj.prisma("Pasador", cpas, _rect(0.026, lp, 0.003, n=2), 0.0032, "Cuero", hs, eje_u=eje_u, eje_v=eje_v)
    npas = eje_u.cross(eje_v).normalized()
    if npas.dot(nb) < 0:
        npas = -npas
    for sx in (-1, 1):
        pj.pespunte(f"PespuntePasador{sx}", [cpas + eje_u * sx * 0.0092 + eje_v * (lp / 2 - 0.003) + npas * 0.0017,
                                             cpas + eje_u * sx * 0.0092 - eje_v * (lp / 2 - 0.006) + npas * 0.0017],
                    [npas, npas], "Pespunte", hs, paso=0.0075, largo=0.0045, ancho=0.0012)
    # Tira de abajo (sobre el cuerpo; su parte de arriba queda bajo la tapa).
    t0_, n0_ = frente(xb, z_marco + 0.016, 0.0016)
    t1_, _n1 = frente(xb, z_marco - 0.036, 0.0016)
    ev2 = (t0_ - t1_).normalized()
    eu2 = ev2.cross(n0_).normalized()
    if eu2.dot(eu) < 0:
        eu2 = -eu2
    lt = (t0_ - t1_).length
    ctira = (t0_ + t1_) / 2
    w_, l_ = 0.028, lt
    punta = [(-w_ / 2, l_ / 2 - 0.003), (-w_ / 2 + 0.003, l_ / 2), (w_ / 2 - 0.003, l_ / 2), (w_ / 2, l_ / 2 - 0.003),
             (w_ / 2, -l_ / 2 + 0.011), (w_ / 4, -l_ / 2 + 0.003), (0.0, -l_ / 2), (-w_ / 4, -l_ / 2 + 0.003),
             (-w_ / 2, -l_ / 2 + 0.011)]
    pj.prisma("Tira", ctira, punta, 0.0032, "Cuero", hs, eje_u=eu2, eje_v=ev2)
    nt_ = eu2.cross(ev2).normalized()
    if nt_.dot(n0_) < 0:
        nt_ = -nt_
    pj.pespunte("PespunteTira", [ctira + eu2 * -0.0100 + ev2 * (lt / 2 - 0.030) + nt_ * 0.0017,
                                 ctira + eu2 * -0.0100 - ev2 * (lt / 2 - 0.006) + nt_ * 0.0017,
                                 ctira + eu2 * 0.0100 - ev2 * (lt / 2 - 0.006) + nt_ * 0.0017,
                                 ctira + eu2 * 0.0100 + ev2 * (lt / 2 - 0.030) + nt_ * 0.0017],
                [nt_] * 4, "Pespunte", hs, paso=0.0075, largo=0.0045, ancho=0.0012)
    # Marco de la hebilla, delante de la tapa.
    q, n_ = frente(xb, z_marco, hol + gt + 0.0034 + rb)
    marco_pts = [q + eu2 * u + ev2 * v for (u, v) in _rect(wb - 2 * rb, hb - 2 * rb, 0.0045, n=3)]
    pj.tubo("Hebilla", marco_pts, [rb] * len(marco_pts), "Laton", hs, seg=5, pasos=1, cerrado=True)
    top = q + ev2 * (hb / 2 - rb)
    pj.tubo("Hebijon", [top, top - ev2 * 0.016 - n_ * 0.0030], [0.0013, 0.0011], "Laton", hs, seg=5, pasos=1)

    # Trabillas: tiras cortas cosidas en las dos esquinas de arriba, justo bajo la esquina de la tapa; la correa entra
    # por arriba. La de fuera queda casi de canto (en la ilustración no se ve).
    trabillas = {}

    def cosida(nombre, t0, t1, n0, ancho_t):
        evt = (t0 - t1).normalized()
        eut = evt.cross(n0).normalized()
        lt_ = (t0 - t1).length
        ct = (t0 + t1) / 2
        pj.prisma(nombre, ct, _rect(ancho_t, lt_, 0.004, n=2), 0.0032, "Cuero", hs, eje_u=eut, eje_v=evt)
        nt = eut.cross(evt).normalized()
        if nt.dot(n0) < 0:
            nt = -nt
        e = ancho_t / 2 - 0.0033
        pj.pespunte(f"Pespunte{nombre}", [ct + eut * -e + evt * (lt_ / 2 - 0.004) + nt * 0.0017,
                                         ct + eut * -e - evt * (lt_ / 2 - 0.004) + nt * 0.0017,
                                         ct + eut * e - evt * (lt_ / 2 - 0.004) + nt * 0.0017,
                                         ct + eut * e + evt * (lt_ / 2 - 0.004) + nt * 0.0017],
                    [nt] * 4, "Pespunte", hs, paso=0.0072, largo=0.0042, ancho=0.0012)
        return nt
    # De dentro (la de la correa de delante): en la esquina de delante, justo bajo la esquina de la tapa.
    x = a - 0.012
    t0, n0 = frente(x, zt0 + 0.006, 0.0016)
    t1, _n1 = frente(x, zt0 - 0.024, 0.0016)
    nt = cosida("Trabilla", t0, t1, n0, 0.021)
    arriba_t, n_t = tapa_en(a - 0.006, i_de_z(zt0 + 0.012), 0.0035)
    trabillas[1] = (t0 + nt * 0.0035, arriba_t, n_t)
    # De fuera: cosida arriba, en el dorso, hacia el lado de fuera; la correa de la espalda llega desde el flanco y
    # entra por encima de la tapa (en la ilustración asoma ahí, entre el bolso y el brazo).
    t0, n0 = rayo_b(L(-a * 0.55, -b_ - 0.05, h - 0.008), ew)
    t1, _n1 = rayo_b(L(-a * 0.55, -b_ - 0.05, h - 0.040), ew)
    nt = cosida("TrabillaFuera", t0 + n0 * 0.0016, t1 + n0 * 0.0016, n0, 0.020)
    arriba_o, n_o = superficie("arriba", -a * 0.50, b_ * 0.05, h)
    trabillas[-1] = (t0 + n0 * 0.0051, arriba_o + n_o * (gt / 2 + 0.003), n0)
    obj = pj.objeto("Gato_Bolso", coleccion)
    correa = _correa(m, cuerpo, trabillas, (c, eu, ev, ew, a, b_, h), coleccion)
    return obj, correa


def _rect(w, h, r, n=3):
    """Contorno de rectángulo de w × h con las esquinas redondeadas (radio r, n puntos por esquina)."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n):
            a = math.radians(a0 + 90 * i / max(n - 1, 1))
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# Recorrido de la correa. Lo que se ve en la ilustración se mide en ella: el tramo del pecho (recta del hombro izquierdo al
# bolso, de abajo arriba) y el trozo que asoma bajo el brazo derecho; cada píxel se apoya en el cuerpo en reposo con
# `rayo_ilustracion`. Lo que no se ve (encima del hombro y la espalda) va por (θ en grados alrededor del eje, 0 delante y
# 90 a la izquierda del gato; z): una diagonal coherente del hombro izquierdo al costado derecho.
CORREA_PECHO_IMG = [(568, 782), (585, 764), (605, 742), (630, 715), (655, 688), (680, 661), (705, 634), (728, 610)]
CORREA_ESPALDA = [(66.0, 0.452), (92.0, 0.458), (118.0, 0.446), (148.0, 0.418), (180.0, 0.390), (-150.0, 0.364),
                  (-124.0, 0.342)]
CORREA_COSTADO_IMG = [(470, 722), (490, 714)]


def _punto_correa(m, cuerpo, px, py, holgura):
    """Punto de la correa (apoyado en el cuerpo) que se ve en el píxel (px, py) de la ilustración."""
    pecho, columna = _hueso(m, "pecho"), _hueso(m, "columna")
    loc, nrm = rayo_ilustracion(m, cuerpo, pecho, px, py)
    if loc is not None and loc.z < huesos_cuerpo(m)[pecho][0][2]:
        loc, nrm = rayo_ilustracion(m, cuerpo, columna, px, py)
    if loc is None:
        return None
    return loc + nrm * holgura


def _en_cuerpo(m, cuerpo, th, z, holgura):
    """Punto de la superficie del cuerpo a la altura z en el ángulo θ (un rayo desde fuera hacia el eje)."""
    t = math.radians(th)
    d = Vector((math.sin(t), -math.cos(t), 0.0))
    eje = Vector((0.0, 0.0, z))
    loc, nrm = cuerpo.rayo(eje + d * 0.5, -d, 0.6)
    if loc is None:
        loc, nrm, _d = cuerpo.cercano(eje + d * 0.1)
    return loc + nrm * holgura, nrm


def _rayo_parte(pj, parte, origen, direccion):
    arbol = pj._bvh([parte])
    d = Vector(direccion).normalized()
    loc, nrm, _i, _d = arbol.ray_cast(Vector(origen), d, 1.0)
    if loc is None:
        return None, None
    if nrm.dot(d) > 0:
        nrm = -nrm
    return loc, nrm


def _correa(m, cuerpo, trabillas, marco_bolso, coleccion):
    """Correa ancha con pespunte en los dos bordes: de la trabilla de dentro del bolso sube por el pecho (puntos de la
    ilustración apoyados en el cuerpo, `CORREA_PECHO_IMG`) hasta el hombro izquierdo, baja por la espalda
    (`CORREA_ESPALDA`), asoma bajo el brazo derecho (`CORREA_COSTADO_IMG`) y entra por arriba del bolso, cosida en el
    dorso."""
    k = _escala(m)
    ancho = 0.0195 * k
    gr = 0.0040 * k
    hol = gr / 2 + 0.0015
    huesos = huesos_cuerpo(m)
    hs = [_hueso(m, "pecho"), _hueso(m, "columna"), _hueso(m, "cadera")]
    c, eu, ev, ew, a, b_, h = marco_bolso
    kz = m["cuello"]["centro"][2] / 0.47
    sobre = [_punto_correa(m, cuerpo, px, py, hol) for px, py in CORREA_PECHO_IMG]
    sobre += [_en_cuerpo(m, cuerpo, th, z * kz, hol)[0] for th, z in CORREA_ESPALDA]
    sobre += [_punto_correa(m, cuerpo, px, py, hol) for px, py in CORREA_COSTADO_IMG]
    sobre = [p for p in sobre if p is not None]
    t_in, top_in, n_in = trabillas[1]
    t_out, top_out, n_out = trabillas[-1]
    # Extremos: baja por fuera de la esquina de la tapa hasta la trabilla.
    guia = [t_in, top_in + ev * 0.010, top_in + ev * 0.022 + n_in * 0.004] + sobre + \
        [top_out + ev * 0.003 + eu * 0.006, t_out]
    pts = curva(guia, 3)
    libres = 3 * 3      # muestras del extremo de dentro que no se apoyan (cuelgan hasta el bolso)
    libres_fuera = 2 * 3
    for _it in range(3):
        pts = pts[:libres] + [cuerpo.apoyar(p, hol) for p in pts[libres:-libres_fuera]] + pts[-libres_fuera:]
        pts = [pts[0]] + [(pts[i - 1] + pts[i] * 2 + pts[i + 1]) / 4 for i in range(1, len(pts) - 1)] + [pts[-1]]
    nrms = []
    for i, p in enumerate(pts):
        if i < libres - 2:
            nrm = n_in
        elif i > len(pts) - libres_fuera + 1:
            nrm = n_out
        else:
            _l, nrm, _d = cuerpo.cercano(p)
            nrm = nrm.copy()
        nrms.append(nrm)
    # Suavizar las normales (el tramo libre empalma con el apoyado).
    for _it in range(3):
        nrms = [nrms[0]] + [(nrms[i - 1] + nrms[i] * 2 + nrms[i + 1]).normalized() for i in range(1, len(nrms) - 1)] + [nrms[-1]]
    pj = Pieza("Gato_Correa", huesos, MATERIALES)
    parte = _cinta_plana(pj, "Correa", pts, nrms, ancho, gr, "Cuero", hs)
    # Pespuntes a los dos bordes, por la cara de fuera.
    for lado in (1, -1):
        ruta, nr = [], []
        for i in range(len(pts)):
            a_, b2 = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            t = (b2 - a_).normalized()
            n0 = (nrms[i] - t * nrms[i].dot(t)).normalized()
            ruta.append(pts[i] + t.cross(n0).normalized() * lado * (ancho / 2 - 0.0027 * k) + n0 * gr / 2)
            nr.append(n0)
        pj.pespunte(f"PespunteCorrea{lado}", ruta, nr, "Pespunte", hs, paso=0.0115, largo=0.0060, ancho=0.0013)
    return pj.objeto("Gato_Correa", coleccion)


def _cinta_plana(pj, nombre, P, N, ancho, grueso, mat, huesos):
    """Banda de sección rectangular (4 vértices por fila) por los puntos P con la cara de fuera hacia N."""
    filas = []
    w, g = ancho / 2, grueso / 2
    for i in range(len(P)):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = (N[i] - t * N[i].dot(t)).normalized()
        s = t.cross(n).normalized()
        filas.append([pj.bm.verts.new(P[i] + s * su + n * sv) for su, sv in ((w, g), (-w, g), (-w, -g), (w, -g))])
    caras = []
    for f0, f1 in zip(filas, filas[1:]):
        for k in range(4):
            k2 = (k + 1) % 4
            caras.append(pj.bm.faces.new((f0[k], f0[k2], f1[k2], f1[k])))
    caras.append(pj.bm.faces.new(list(reversed(filas[0]))))
    caras.append(pj.bm.faces.new(filas[-1]))
    parte = pj._parte(nombre, huesos)
    pj._cerrar(parte, [v for f in filas for v in f], caras, mat)
    for f in caras:
        f.smooth = False
    return parte


# ---------------------------------------------------------------- huesos nuevos


def huesos_accesorios(m):
    """Huesos que piden los accesorios: {nombre: (cabeza, cola, padre)} en reposo. `Bufanda1..4` siguen el cabo
    largo de la raíz a los flecos (cadena desde el pecho); `Campanita` va de la anilla (donde se cuelga) al centro de
    la bola, hijo del cuello."""
    k = _escala(m)
    cc = _v(m["cuello"]["centro"])
    largo = _cabo_largo(m).linea()
    out = {}
    padre = _hueso(m, "pecho")
    for i in range(4):
        h = largo.punto(largo.L[-1] * i / 4)
        t = largo.punto(largo.L[-1] * (i + 1) / 4)
        out[f"Bufanda{i + 1}"] = (tuple(round(x, 4) for x in h), tuple(round(x, 4) for x in t), padre)
        padre = f"Bufanda{i + 1}"
    c, r, arriba, _d = _campanita_marco(m)
    top = c + arriba * (r * 1.02 + 0.0115 * k * 2)
    out["Campanita"] = (tuple(round(x, 4) for x in top), tuple(round(x, 4) for x in c), _hueso(m, "cuello"))
    return out


def accesorios(m=None, cuerpo=None, coleccion=None):
    """Los cinco objetos: {"Gato_Bufanda", "Gato_Bufanda_Cabo", "Gato_Campanita", "Gato_Bolso", "Gato_Correa"}."""
    m = m or cargar_medidas()
    cuerpo = cuerpo or Cuerpo(m=m)
    b, cabo = bufanda(m, cuerpo, coleccion)
    ca = campanita(m, cuerpo, coleccion)
    bo, co = bolso(m, cuerpo, coleccion)
    out = {o.name: o for o in (b, cabo, ca, bo, co)}
    total = sum(o["triangulos"] for o in out.values())
    print(f"[accesorios] total {total} triángulos ({m['fuente']})")
    return out


# ---------------------------------------------------------------- vistas de comparación (solo al ejecutar el guion)


def cargar_gato_blend(ruta):
    """Añade el armature «Gato» y su malla «Gato_Malla» desde una copia del .blend (sin tocar el original)."""
    tmp = tempfile.mkdtemp(prefix="gato_acc_")
    copia = os.path.join(tmp, "copia.blend")
    shutil.copyfile(ruta, copia)
    with bpy.data.libraries.load(copia, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("Gato", "Gato_Malla")]
        dst.actions = [n for n in src.actions if n.startswith("PoseReferencia")]
    rig = malla = None
    for o in dst.objects:
        if o is None:
            continue
        bpy.context.scene.collection.objects.link(o)
        if o.type == "ARMATURE":
            rig = o
        else:
            malla = o
    shutil.rmtree(tmp, ignore_errors=True)
    # La pose de la ilustración del modelo fino: el guion del gato la guarda como acción «PoseReferencia» (con usuario
    # falso, sin asignar: deja el esqueleto en reposo al guardar).
    acts = [a for a in dst.actions if a is not None]
    if rig and rig.animation_data and rig.animation_data.action:
        if rig.animation_data.action.name.startswith("PoseReferencia"):
            acts.insert(0, rig.animation_data.action)
        rig.animation_data.action = None
    if rig and acts:
        _ACCION_REF[rig.name] = acts[0]
    return rig, malla


_ACCION_REF = {}        # armature → acción «PoseReferencia» de su .blend (la pose de la ilustración del modelo fino)


def quitar_accesorios(malla):
    """Quita de `malla` las caras con materiales de accesorios (el .blend del gato los lleva ya unidos) y renombra esos
    materiales para que el módulo cree los suyos. Devuelve cuántas caras quitó."""
    me = malla.data
    nombres = [mt.name.split(".")[0] if mt else "" for mt in me.materials]
    malos = {i for i, n in enumerate(nombres) if n in MATERIALES}
    if not malos:
        return 0
    bm = bmesh.new()
    bm.from_mesh(me)
    caras = [f for f in bm.faces if f.material_index in malos]
    bmesh.ops.delete(bm, geom=caras, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    for i in malos:
        me.materials[i].name = me.materials[i].name + "_cuerpo"
    return len(caras)


def cuerpo_apoyo(malla, minimo=60, sin=("LeftHand", "RightHand", "Dedos", "Pulgar")):
    """Copia de la malla del modelo fino sin mechones (islas de menos de `minimo` vértices) ni manos (islas cuyo hueso
    dominante empieza por `sin`), con su esqueleto: como `cuerpo_liso` de personaje_gato.py, para apoyar los
    accesorios cuando se cargan desde un .blend."""
    ob = malla.copy()
    ob.data = malla.data.copy()
    ob.name = "_cuerpo_apoyo"
    bpy.context.scene.collection.objects.link(ob)
    grupos = {g.index: g.name for g in ob.vertex_groups}
    dom = [grupos[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else "" for v in ob.data.vertices]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    visto, fuera = set(), []
    for v in bm.verts:
        if v.index in visto:
            continue
        pila, isla = [v], []
        visto.add(v.index)
        while pila:
            x = pila.pop()
            isla.append(x)
            for e in x.link_edges:
                o = e.other_vert(x)
                if o.index not in visto:
                    visto.add(o.index)
                    pila.append(o)
        cuenta = {}
        for x in isla:
            cuenta[dom[x.index]] = cuenta.get(dom[x.index], 0) + 1
        d = max(cuenta, key=cuenta.get)
        if len(isla) < minimo or d.startswith(sin):
            fuera.extend(isla)
    bmesh.ops.delete(bm, geom=fuera, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    bpy.context.view_layer.update()
    return ob


# Cuánto baja (o se mueve) la cadera en la pose de la ilustración del modelo fino (`("loc", …)` en POSE_REF de
# personaje_gato.py: al abrir las piernas el cuerpo baja 7,8 mm). La cámara de medidas.json está dada respecto al cuerpo
# en reposo, así que en las vistas posadas la cámara baja con la cadera (como `centro_camara` del guion del gato) y lo que
# cuelga del tronco cae en los mismos píxeles. Lo pone `poner_pose_ref` y lo usa `camara_ref`.
CAM_DESPLAZAMIENTO = Vector()


def desplazamiento_cadera(rig, hueso="Hips"):
    """Desplazamiento en el mundo de la cabeza de la cadera posada respecto a la de reposo."""
    pb = rig.pose.bones.get(hueso)
    if pb is None:
        return Vector()
    bpy.context.view_layer.update()
    return rig.matrix_world @ pb.head - rig.matrix_world @ pb.bone.head_local


def poner_pose_ref(rig, m, cam):
    """La pose de la ilustración: la acción «PoseReferencia» del .blend del gato si la traía (la del modelo fino), si
    no la de medidas.json (`poner_pose`). Se copia hueso a hueso y se quita la acción. Deja en `CAM_DESPLAZAMIENTO` lo que
    se mueve la cadera (la cámara de las vistas posadas se mueve con ella)."""
    global CAM_DESPLAZAMIENTO
    act = _ACCION_REF.get(rig.name)
    if act is None:
        poner_pose(rig, m["referencia"].get("pose", []), cam)
        CAM_DESPLAZAMIENTO = Vector()
        return
    base.poner_accion(rig, act, 0)
    guardado = {b.name: (b.rotation_quaternion.copy(), b.location.copy(), b.scale.copy()) for b in rig.pose.bones}
    rig.animation_data.action = None
    for b in rig.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion, b.location, b.scale = guardado[b.name]
    bpy.context.view_layer.update()
    CAM_DESPLAZAMIENTO = desplazamiento_cadera(rig)


def blend_gato_mas_nuevo():
    """El modelo fino más nuevo de Art/Personajes/gato (gato_v<N>.blend), o None."""
    carpeta = os.path.join(RAIZ, "Art/Personajes/gato")
    vs = []
    for n in os.listdir(carpeta):
        if n.startswith("gato_v") and n.endswith(".blend") and n[6:-6].isdigit():
            vs.append((int(n[6:-6]), os.path.join(carpeta, n)))
    return max(vs)[1] if vs else None


def montar(rig, objs, huesos_nuevos):
    """Añade los huesos nuevos al esqueleto y hace los accesorios hijos del armature con su modificador."""
    bpy.context.view_layer.objects.active = rig
    for o in bpy.context.selected_objects:
        o.select_set(False)
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    for n, (h, t, p) in huesos_nuevos.items():
        b = eb.get(n) or eb.new(n)
        b.head, b.tail = h, t
    for n, (h, t, p) in huesos_nuevos.items():
        eb[n].parent = eb[p]
        eb[n].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in objs:
        o.parent = rig
        md = o.modifiers.new("Armature", "ARMATURE")
        md.object = rig


def poner_pose(rig, pose, cam):
    """La pose de la ilustración de medidas.json (como `poner_pose` de personaje_gato.py): giros en grados sobre los ejes
    del armature, ["cam", (derecha, arriba, hacia la cámara)[, giro propio]] o ["px", (u, v), "lejos"|"cerca"] (la punta
    del hueso cae en ese píxel)."""
    base.reposo_rig(rig)
    der, arr, hacia = ejes_camara(cam)
    C = Vector(cam["objetivo"]) + hacia * cam["distancia"]
    for hueso, giros in pose:
        if hueso not in rig.pose.bones:
            continue
        b = rig.pose.bones[hueso]
        if hueso == "loc":
            continue
        if isinstance(giros, dict):
            b.rotation_quaternion = base._giro_local(b, giros)
        else:
            b.rotation_quaternion = Quaternion()
            bpy.context.view_layer.update()
            if giros[0] == "px":
                dr = ((der * (giros[1][0] - REF_W / 2) + arr * (REF_H / 2 - giros[1][1])) / cam["focal_px"] - hacia).normalized()
                o = C - b.matrix.translation
                bq, cq = dr.dot(o), o.length_squared - b.bone.length ** 2
                disc = max(0.0, bq * bq - cq)
                t = -bq + (math.sqrt(disc) if giros[2] == "lejos" else -math.sqrt(disc))
                d = (C + dr * t) - b.matrix.translation
                extras = list(giros[3:])
            else:
                d = der * giros[1][0] + arr * giros[1][1] + hacia * giros[1][2]
                extras = list(giros[2:])
            m0 = b.matrix.to_3x3()
            q = (m0 @ Vector((0, 1, 0))).rotation_difference(d.normalized())
            q0 = m0.to_quaternion()
            b.rotation_quaternion = q0.inverted() @ q @ q0
            for extra in extras:
                if extra == "plano":
                    # Gira el hueso sobre sí mismo hasta que lo que en reposo mira arriba vuelva a mirar arriba.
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
                elif isinstance(extra, (int, float)):
                    b.rotation_quaternion = b.rotation_quaternion @ Quaternion((0, 1, 0), math.radians(extra))
        bpy.context.view_layer.update()


def colgar_campanita(rig, hueso="Campanita"):
    """La campanita cuelga a plomo: el hueso conserva su orientación de reposo en el mundo aunque el cuello se
    ladee (sigue solo la posición de su cabeza). Para las vistas posadas; en el juego haría falta lo mismo (un
    componente que la mantenga vertical o un muelle)."""
    if hueso not in rig.pose.bones:
        return
    pb = rig.pose.bones[hueso]
    padre = pb.parent
    bpy.context.view_layer.update()
    deform = padre.matrix @ padre.bone.matrix_local.inverted()
    cabeza = deform @ pb.bone.head_local
    pb.matrix = Matrix.Translation(cabeza) @ pb.bone.matrix_local.to_3x3().to_4x4()
    bpy.context.view_layer.update()


def camara_ref(estudio, cam, escala=1):
    sc = bpy.context.scene
    ob = bpy.data.objects.get("VistaRefAcc")
    if ob is None:
        ob = bpy.data.objects.new("VistaRefAcc", bpy.data.cameras.new("VistaRefAcc"))
        estudio.coleccion.objects.link(ob)
    ob.data.type = "PERSP"
    ob.data.sensor_fit = "HORIZONTAL"
    ob.data.sensor_width = 36.0
    ob.data.lens = cam["focal_px"] / REF_W * 36.0
    ob.data.clip_start, ob.data.clip_end = 0.1, 100.0
    g, e = math.radians(cam["giro"]), math.radians(cam["elevacion"])
    hacia = Vector((math.sin(g) * math.cos(e), -math.cos(g) * math.cos(e), math.sin(e)))
    ob.location = Vector(cam["objetivo"]) + hacia * cam["distancia"] + CAM_DESPLAZAMIENTO
    ob.rotation_euler = (math.pi / 2 - e, 0.0, g)
    sc.camera = ob
    sc.render.resolution_x, sc.render.resolution_y = REF_W * escala, REF_H * escala
    sc.render.resolution_percentage = 100
    for lo, b in zip(estudio.luces, ((52, 0, -28), (70, 0, 140))):
        lo.rotation_euler = (math.radians(b[0]), 0, math.radians(b[2]) + g)
    bpy.context.view_layer.update()
    return ob


# Luz de las comparaciones (sol, ambiente). La del estudio de los personajes (1,45 / 0,92) lava el color: con menos
# ambiente los colores iluminados salen como en la ilustración.
LUZ_COMPARAR = (1.6, 0.45)
GRUPOS = {"bufanda": ["Gato_Bufanda", "Gato_Bufanda_Cabo"], "campanita": ["Gato_Campanita"], "bolso": ["Gato_Bolso"],
          "correa": ["Gato_Correa"]}
# Recortes de la ilustración (x, y, ancho, alto) para comparar a 2×.
RECORTES = [("bufanda_cuello", 430, 455, 420, 220), ("cabo", 90, 505, 400, 360), ("campanita", 640, 465, 105, 120),
            ("bolso", 330, 700, 280, 290), ("hebilla", 370, 815, 110, 125), ("correa", 520, 560, 260, 260),
            ("trabilla", 495, 735, 125, 140), ("caida_hombro", 715, 465, 165, 240)]


def _render(salida):
    bpy.context.scene.render.filepath = salida
    bpy.ops.render.render(write_still=True)
    return base._leer(salida)


def _mascaras(objs, maniqui, carpeta):
    """Máscara visible de cada grupo: el resto de accesorios y el gato tapan (holdout)."""
    import numpy as np
    sc = bpy.context.scene
    sc.eevee.taa_render_samples = 4
    out = {}
    todos = list(objs.values()) + [maniqui]
    for g, nombres in GRUPOS.items():
        for o in todos:
            o.is_holdout = o.name not in nombres
        r = _render(os.path.join(carpeta, f"_mascara_{g}.png"))
        out[g] = r[:, :, 3] > 0.5
        os.remove(os.path.join(carpeta, f"_mascara_{g}.png"))
    for o in todos:
        o.is_holdout = False
    sc.eevee.taa_render_samples = 32
    return out


def _mascaras_ref():
    """Máscaras de los accesorios en la ilustración, por color y zona (para el contorno amarillo y la coincidencia)."""
    import numpy as np
    a = base._leer(REF_PNG)[:, :, :3]
    H, W = a.shape[:2]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    yy, xx = np.mgrid[0:H, 0:W]

    def cerrar(mk, n=2):
        def dil(x):
            y = x.copy()
            for dy in range(-n, n + 1):
                for dx in range(-n, n + 1):
                    y |= np.roll(np.roll(x, dy, 0), dx, 1)
            return y
        return ~dil(~dil(mk))
    out = {}
    rojo = (r > 0.2) & (r > g * 1.8) & (r > b * 1.3)
    out["bufanda"] = cerrar(rojo & (xx > 90) & (xx < 870) & (yy > 455) & (yy < 870))
    oro = (r > 0.35) & (g > 0.2) & (b < g * 0.85) & (r > b * 1.6) & (r < g * 2.3)
    out["campanita"] = cerrar(oro & (xx > 650) & (xx < 740) & (yy > 470) & (yy < 585), 1)
    cuero = (r > 0.22) & (r > b * 1.3) & (g > b * 1.02) & (r < g * 1.9) & (r > g * 1.08)
    out["bolso"] = cerrar(cuero & (xx > 330) & (xx < 600) & (yy > 735) & (yy < 980))
    p0, p1 = np.array([752.0, 583.0]), np.array([555.0, 795.0])
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    t = (xx - p0[0]) * d[0] + (yy - p0[1]) * d[1]
    s = (xx - p0[0]) * -d[1] + (yy - p0[1]) * d[0]
    out["correa"] = cerrar(cuero & (t > -5) & (t < np.linalg.norm(p1 - p0) + 5) & (np.abs(s) < 30) & (r < 0.62))
    return out


def _borde(mk):
    import numpy as np
    b = mk & ~(np.roll(mk, 1, 0) & np.roll(mk, -1, 0) & np.roll(mk, 1, 1) & np.roll(mk, -1, 1))
    return b | np.roll(b, 1, 0) | np.roll(b, 1, 1)


def comparar(objs, maniqui, carpeta, estudio, cam, fondo=(120, 112, 128)):
    """Render desde la cámara de la ilustración, lado a lado entero, contornos y recortes a 2× por accesorio."""
    import numpy as np
    os.makedirs(carpeta, exist_ok=True)
    camara_ref(estudio, cam, 2)
    r2 = _render(os.path.join(carpeta, "_ref_x2.png"))
    os.remove(os.path.join(carpeta, "_ref_x2.png"))
    camara_ref(estudio, cam, 1)
    masc = _mascaras(objs, maniqui, carpeta)
    ref = base._leer(REF_PNG)[:, :, :3]
    mref = _mascaras_ref()
    r1 = r2.reshape(REF_H, 2, REF_W, 2, 4).mean(axis=(1, 3))
    lado = base._sobre_fondo(r1, fondo)
    base._guardar(np.concatenate([ref, np.ones((REF_H, 8, 3), dtype=np.float32) * 0.1, lado], axis=1),
                  os.path.join(carpeta, "cmp_accesorios.jpg"))
    sup = ref.copy()
    colores = {"bufanda": (0.0, 0.95, 1.0), "campanita": (1.0, 0.2, 1.0), "bolso": (0.3, 1.0, 0.3), "correa": (1.0, 1.0, 0.2)}
    informe = {}
    for g, mk in masc.items():
        sup[_borde(mk)] = colores[g]
        inter = (mk & mref[g]).sum()
        union = (mk | mref[g]).sum()
        def caja(x):
            ys, xs = np.nonzero(x)
            return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None
        informe[g] = {"IoU": round(float(inter / max(union, 1)), 3), "px_modelo": int(mk.sum()), "px_ilustracion": int(mref[g].sum()),
                      "caja_modelo": caja(mk), "caja_ilustracion": caja(mref[g])}
    # La bufanda por zonas: cabo sin flecos, flecos, cuello y hombro izquierdo (la línea es la base de los flecos).
    yy, xx = np.mgrid[0:REF_H, 0:REF_W]
    linea = 724 + (xx - 118) * (780 - 724) / (293 - 118)
    zonas = {"cabo": (xx < 455) & (yy < linea + 3), "flecos": (xx < 330) & (yy >= linea + 3),
             "cuello": (xx >= 455) & (xx < 790), "hombro_izquierdo": xx >= 790}
    informe["bufanda"]["zonas"] = {}
    for z, mz in zonas.items():
        a_, b_ = masc["bufanda"] & mz, mref["bufanda"] & mz
        informe["bufanda"]["zonas"][z] = round(float((a_ & b_).sum() / max((a_ | b_).sum(), 1)), 3)
    base._guardar(sup, os.path.join(carpeta, "cmp_accesorios_contorno.jpg"))
    r2f = base._sobre_fondo(r2, fondo)
    for nombre, x, y, w, h in RECORTES:
        a = np.repeat(np.repeat(ref[y:y + h, x:x + w], 2, axis=0), 2, axis=1)
        b = r2f[2 * y:2 * (y + h), 2 * x:2 * (x + w)]
        c = np.repeat(np.repeat(sup[y:y + h, x:x + w], 2, axis=0), 2, axis=1)
        sep = np.ones((2 * h, 6, 3), dtype=np.float32) * 0.1
        base._guardar(np.concatenate([a, sep, b, sep, c], axis=1), os.path.join(carpeta, f"cmp_{nombre}.jpg"))
    # Detalle a 4× de lo pequeño (campanita, hebilla, trabilla), con el render recortado a esa zona.
    for nombre, x, y, w, h in DETALLE_4X:
        b = _render_zona(estudio, cam, carpeta, x, y, w, h, 4, fondo)
        a = np.repeat(np.repeat(ref[y:y + h, x:x + w], 4, axis=0), 4, axis=1)
        sep = np.ones((4 * h, 8, 3), dtype=np.float32) * 0.1
        base._guardar(np.concatenate([a, sep, b], axis=1), os.path.join(carpeta, f"cmp_{nombre}_4x.jpg"))
    camara_ref(estudio, cam, 1)
    for g, d in informe.items():
        print(f"[comparar] {g}: {d}")
    with open(os.path.join(carpeta, "coincidencia.json"), "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=1)
    return informe


DETALLE_4X = [("campanita", 645, 468, 95, 115), ("hebilla", 380, 830, 85, 105), ("trabilla", 510, 750, 80, 120)]


def _render_zona(estudio, cam, carpeta, x, y, w, h, escala, fondo):
    """Render de la cámara de la ilustración a `escala`, solo la zona (x, y, w, h) de la ilustración."""
    sc = bpy.context.scene
    camara_ref(estudio, cam, escala)
    sc.render.use_border = True
    sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x = x / REF_W, (x + w) / REF_W
    sc.render.border_min_y, sc.render.border_max_y = 1 - (y + h) / REF_H, 1 - y / REF_H
    r = _render(os.path.join(carpeta, "_zona.png"))
    os.remove(os.path.join(carpeta, "_zona.png"))
    sc.render.use_border = False
    sc.render.use_crop_to_border = False
    out = base._sobre_fondo(r, fondo)
    H, W = h * escala, w * escala
    if out.shape[0] != H or out.shape[1] != W:
        import numpy as np
        o2 = np.ones((H, W, 3), dtype=np.float32) * (np.array(fondo) / 255.0)
        o2[:min(H, out.shape[0]), :min(W, out.shape[1])] = out[:H, :W]
        out = o2
    return out


def vistas_montado(objs, maniqui, rig, carpeta, estudio, cam, fondo=(120, 112, 128)):
    """`montado.jpg`: de frente, de espalda y de tres cuartos por su derecha (reposo), y desde la cámara de la
    ilustración (posado)."""
    import numpy as np
    rutas = []
    base.reposo_rig(rig)
    sc = bpy.context.scene
    for i, giro in enumerate((0.0, 180.0, -40.0)):
        sc.camera = estudio.cam
        ruta = os.path.join(carpeta, f"_mont_{i}.png")
        estudio.vista(ruta, 800, 900, 900, suelo_px=860, giro=giro, elevacion=4.0)   # 0,89 m: cabe el cabo
        rutas.append(ruta)
    poner_pose_ref(rig, m_global, cam)
    colgar_campanita(rig)
    camara_ref(estudio, cam, 1)
    ruta = os.path.join(carpeta, "_mont_ref.png")
    r = _render(ruta)
    sc.camera = estudio.cam
    imgs = [base._sobre_fondo(base._leer(x), fondo) for x in rutas]
    ref = base._sobre_fondo(r, fondo)
    # La vista de la ilustración, entera, reducida a 900 px de alto.
    ys = (np.arange(900) * REF_H / 900).astype(int)
    xs = (np.arange(int(REF_W * 900 / REF_H)) * REF_H / 900).astype(int)
    ref = ref[ys][:, xs]
    base._guardar(np.concatenate(imgs + [ref], axis=1), os.path.join(carpeta, "montado.jpg"))
    for x in rutas + [ruta]:
        os.remove(x)
    base.reposo_rig(rig)


def vista_juego(objs, maniqui, rig, carpeta, estudio, alto_px=120, fondo=(120, 112, 128)):
    """`tamano_juego.jpg`: el gato montado a unos `alto_px` de alto con la cámara del juego (35° desde arriba), de tres
    cuartos por los dos lados y de espaldas, y al lado lo mismo ampliado ×4 sin suavizar (píxel a píxel)."""
    import numpy as np
    base.reposo_rig(rig)
    sc = bpy.context.scene
    sc.camera = estudio.cam
    alto_m = 0.85
    ppm = alto_px / alto_m
    rutas = []
    for i, giro in enumerate((-30.0, 30.0, 160.0)):
        ruta = os.path.join(carpeta, f"_juego_{i}.png")
        estudio.vista(ruta, int(alto_px * 1.2), int(alto_px * 1.25), ppm, suelo_px=int(alto_px * 1.15), giro=giro, elevacion=35.0)
        rutas.append(ruta)
    imgs = [base._sobre_fondo(base._leer(x), fondo) for x in rutas]
    fila = np.concatenate(imgs, axis=1)
    grande = np.repeat(np.repeat(fila, 4, axis=0), 4, axis=1)
    pequena = np.ones((fila.shape[0], grande.shape[1], 3), dtype=np.float32) * (np.array(fondo) / 255.0)
    pequena[:, :fila.shape[1]] = fila
    base._guardar(np.concatenate([pequena, grande], axis=0), os.path.join(carpeta, "tamano_juego.jpg"))
    for x in rutas:
        os.remove(x)


def vista_primer_plano(rig, carpeta, estudio, px_por_m=2600, fondo=(120, 112, 128)):
    """`primer_plano.jpg`: el busto de cerca (como en los cortos animados), en reposo, de tres cuartos por su derecha
    (donde vuela el cabo), de frente y de espaldas, para ver el punto de la lana. A unos 2 600 px/m una puntada mide
    unos 10 px."""
    import numpy as np
    base.reposo_rig(rig)
    sc = bpy.context.scene
    sc.camera = estudio.cam
    rutas = []
    for i, (giro, ancho) in enumerate(((-35.0, 1100), (0.0, 900), (150.0, 1100))):
        ruta = os.path.join(carpeta, f"_pp_{i}.png")
        estudio.vista(ruta, ancho, 760, px_por_m, centro=(-0.08 if giro else 0.0, 0.0), suelo_px=int(0.63 * px_por_m),
                      giro=giro, elevacion=8.0)
        rutas.append(ruta)
    imgs = [base._sobre_fondo(base._leer(x), fondo) for x in rutas]
    sep = np.ones((760, 8, 3), dtype=np.float32) * 0.1
    fila = [imgs[0], sep, imgs[1], sep, imgs[2]]
    base._guardar(np.concatenate(fila, axis=1), os.path.join(carpeta, "primer_plano.jpg"))
    for x in rutas:
        os.remove(x)


def prueba_pesos(rig, carpeta, estudio):
    """`pesos.jpg`: el gato montado con el tronco, el cuello y los huesos nuevos doblados (cada pose de frente y de
    espaldas), para ver que nada se rompe."""
    poses = [
        {},
        {"Spine": {"X": 12, "Y": 8}, "Spine1": {"X": 10, "Z": 15}, "Neck": {"Y": 15, "X": -10}},
        {"Bufanda1": {"Z": -20}, "Bufanda2": {"Z": -20, "X": 15}, "Bufanda3": {"X": 25}, "Bufanda4": {"X": 25},
         "Campanita": {"X": 30}},
        {"Spine": {"X": -10, "Z": -20}, "Spine1": {"Y": -12}, "Neck": {"Z": 25}, "Bufanda2": {"Y": 20}, "Bufanda3": {"Y": 25}},
        # el cabo ondea: cada hueso de la cadena al revés que el anterior
        {"Bufanda1": {"X": -15, "Y": 10}, "Bufanda2": {"Z": 30, "X": -10}, "Bufanda3": {"Z": -35, "Y": -15},
         "Bufanda4": {"Z": 35, "X": 20}},
    ]
    sc = bpy.context.scene
    sc.camera = estudio.cam
    rutas = []
    for i, pose in enumerate(poses):
        base.reposo_rig(rig)
        for h, g in pose.items():
            if h in rig.pose.bones:
                b = rig.pose.bones[h]
                b.rotation_quaternion = base._giro_local(b, g)
        bpy.context.view_layer.update()
        for j, giro in enumerate((-35.0, 150.0)):
            ruta = os.path.join(carpeta, f"_pesos_{i}_{j}.png")
            estudio.vista(ruta, 620, 560, 560, suelo_px=530, giro=giro, elevacion=8.0)
            rutas.append(ruta)
    base.tira(rutas, os.path.join(carpeta, "pesos.jpg"), columnas=4)
    for x in rutas:
        os.remove(x)
    base.reposo_rig(rig)


if __name__ == "__main__":
    banderas = {"rapido", "guardar"}
    todos = base.argumentos()
    args = [a for a in todos if a not in banderas]
    carpeta = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/gato/vistas/accesorios")
    ruta_m = args[1] if len(args) > 1 else MEDIDAS_JSON
    base.escena_vacia()
    m_global = cargar_medidas(ruta_m)
    blend = args[2] if len(args) > 2 else (blend_gato_mas_nuevo() or os.path.join(
        RAIZ, m_global.get("blend_maniqui", "Art/Personajes/gato/gato_maniqui.blend")))
    print(f"[accesorios] cuerpo: {os.path.relpath(blend, RAIZ)}; medidas: {m_global['fuente']}")
    textura_punto()            # la textura del repo sale siempre del código
    rig, malla = cargar_gato_blend(blend)
    base.reposo_rig(rig)
    quitar_accesorios(malla)
    apoyo = cuerpo_apoyo(malla)
    apoyo.hide_render = True
    cuerpo = Cuerpo([apoyo])
    objs = accesorios(m_global, cuerpo)
    nuevos = huesos_accesorios(m_global)
    print("[huesos]", nuevos)
    montar(rig, list(objs.values()), nuevos)
    estudio = base.Estudio(luz=LUZ_COMPARAR[0])
    bpy.data.worlds["Estudio"].node_tree.nodes["Background"].inputs["Strength"].default_value = LUZ_COMPARAR[1]
    ev = bpy.context.scene.eevee
    ev.use_raytracing = True
    ev.use_fast_gi = True
    ev.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
    ev.fast_gi_distance = 0.12
    cam = m_global["referencia"]["camara"]
    os.makedirs(carpeta, exist_ok=True)
    poner_pose_ref(rig, m_global, cam)
    colgar_campanita(rig)
    comparar(objs, malla, carpeta, estudio, cam)
    if "rapido" not in todos:
        vistas_montado(objs, malla, rig, carpeta, estudio, cam)
        vista_juego(objs, malla, rig, carpeta, estudio)
        vista_primer_plano(rig, carpeta, estudio)
        prueba_pesos(rig, carpeta, estudio)
    base.reposo_rig(rig)
    if "guardar" in todos:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(carpeta, "accesorios_montados.blend"))
