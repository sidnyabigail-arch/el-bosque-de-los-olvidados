"""Prototipo de la copa del árbol blanco del Corazón Blanco, ronda 6: la almohadilla de flor (El bosque de los olvidados).

NO es un kit: no escribe el FBX ni el .blend del árbol. Hace una almohadilla nueva y dos grupos de ellas, los saca tal
como los pintaría el juego y los monta junto a la pintura y junto a la ronda 5, para decidir si la copa entera se rehace
así. Todo lo que guarda va a la carpeta que se le pasa (`Art/CorazonBlanco/region/arbol/prototipo-ronda6/`).

    ~/blender/blender --background --factory-startup --python Art/scripts/corazon_copa_prototipo.py -- \
        Art/CorazonBlanco/region/arbol/prototipo-ronda6 [manos] [almohadilla] [grupos] [cifras] [valida] [sonda]

Sin más argumentos hace `manos`, `almohadilla`, `grupos` y `cifras`:
- `manos`: seis manos de cara a la misma escala que un recorte de la pintura a 8× (`cmp_mano.jpg`);
- `almohadilla`: dos almohadillas solas (a14, fría, y a21, cálida) junto a su recorte de la pintura, con la cámara de la
  pintura y la de juego, y la misma almohadilla de la ronda 5 (`corazon_flor.almohadilla`) en el mismo sitio y con el
  mismo render (`cmp_almohadilla_*.jpg`);
- `grupos`: dos zonas (arriba de la copa y el lóbulo bajo de la izquierda) con todas las almohadillas que caen en ellas
  y a su alrededor, sobre el tronco de la ronda 5 y unas ramas de prueba, junto al recorte de la pintura y a la misma zona
  con las almohadillas de la ronda 5 (`cmp_grupo_*.jpg`). La ronda 6 va con la tabla de colores que quedó en Unity al
  cerrarla (`TABLA_RONDA6`); la ronda 5, con la suya. `tabla_propuesta` es el ajuste de la emulación del que se partió;
- `cifras`: triángulos por almohadilla y de la copa entera con las dos recetas (`cifras.txt`);
- `valida`: el árbol entero de la ronda 5 con la cámara de la pintura, junto a la captura de Unity: es la prueba de que
  la emulación del juego de este guion se parece a lo que pinta Unity (`valida_emulacion.jpg`);
- `sonda`: de qué color sale cada clave de flor según dónde esté y hacia dónde mire su normal (por la salida);
- `calibra=<clases.txt>`: corrige la tabla de la ronda 6 con una medida de Unity (`clases_copa.py`);
- `arbol[=ruta.fbx]`: el árbol entero de la ronda 6 (por defecto, el FBX de la región) con su tabla de Unity, junto a
  la pintura y a la ronda 5 (`cmp_arbol_emulado.jpg`).

Cómo se emula el juego (sección 2): el color de cada esquina de cada cara se calcula con la misma cuenta que
`ElBosque/Assets/_Project/Shaders/Dibujo.shader`, con la luz direccional, el ambiente, las luces puntuales del árbol y de
la arena, la tabla de materiales y el posprocesado de `SandboxBuilder.Corazon*.cs` (copiados aquí con su procedencia), y
encima va el contorno de `Bordes.shader`. Las vistas previas de los kits (Workbench) no sirven para juzgar una copa. No
es Unity: faltan la viñeta, el balance de blancos, el resplandor y los volúmenes de luz; en seis zonas de la copa de la
ronda 5 sale de 0 a 16 niveles más clara que la captura de Unity.

Coordenadas de Unity (x este, y arriba, z norte), metros, como `kit_base`.
"""

import math
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from kit_formas import *  # noqa: E402,F401,F403
import corazon_flor  # noqa: E402  (ronda 5: solo se usa su `almohadilla`, para comparar)

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PINTURA = os.path.join(RAIZ, "Art/Regions/conceptos-v1/07-corazon-blanco-v2.png")
FBX_RONDA5 = os.path.join(RAIZ, "Art/CorazonBlanco/region/respaldo/Corazon_Arbol_ronda5.fbx")   # la copa de la ronda 5
CAPTURA_UNITY = os.path.join(RAIZ, "Art/CorazonBlanco/region/unity-vista-concepto.png")

# ================================================================ 1. La cámara de la pintura y el sitio del árbol
#
# REGION_CAMARA de tools/region/regiones/corazon.env: focal (px), fila del horizonte, altura, x y z de la cámara (m).
ANCHO, ALTO = 1536, 1024
F, H0, ALTURA, CAM_X, CAM_Z = 5899.0, -1666.0, 53.03, -0.17, -144.16
SITIO = Vector((0.0, 0.0, 7.2))      # el pie del árbol en la escena (CArbolPie); las piezas del árbol van con giro 0
ALTO_JUEGO = 9.5                      # metros de alto que enseña la cámara de juego (CameraRigISO.visibleHeight)
PICADO_JUEGO = 35.0


def de_pintura(px, py, fondo):
    """Punto (en las coordenadas del árbol, Unity) que la pintura dibuja en el píxel (px, py) si está `fondo` metros al
    norte del eje del tronco. Como `corazon_arbol.de_pintura`."""
    d = fondo + SITIO.z - CAM_Z
    return Vector(((px - ANCHO / 2.0) * d / F + CAM_X - SITIO.x, ALTURA - (py - H0) * d / F, fondo))


def a_pintura(q):
    """Píxel de la pintura en el que cae un punto del árbol."""
    d = q[2] + SITIO.z - CAM_Z
    return (ANCHO / 2.0 + (q[0] + SITIO.x - CAM_X) * F / d, F * (ALTURA - q[1]) / d + H0)


# ================================================================ 2. El juego, emulado
#
# Dibujo.shader, por píxel (aquí, por esquina de cara):
#   lit    = smoothstep(umbral − rampa, umbral + rampa, n·L) · sombra_arrojada
#   luz    = lerp(tono_de_sombra, 1 + 0,1·smoothstep(0,45, 0,95, n·L)·sombra, lit) · color_del_cielo + ambiente(n) · 0,45
#   luz   += Σ puntuales: color · saturate(atenuación) · (smoothstep(−0,2, 0,6, n·l) · 0,7 + 0,3) · 0,8
#   color  = color_base · luz + emisión
# Las normales no se vuelven en las caras traseras (las hojas son de dos caras). Las luces puntuales no arrojan sombra
# (JardinLight: LightShadows.None): atraviesan la copa, y una cara que les da la espalda recibe aún el 30 %.

def lin(c):
    """sRGB (0–1) → lineal, por canal."""
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def gam(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-9), 1 / 2.4) - 0.055)


# BuildCorazonLighting (SandboxBuilder.Corazon.cs) y SandboxBuilder.CorazonKit.cs: el cielo del anochecer.
CIELO_DIR = np.array([0.0, math.sin(math.radians(65.0)), math.cos(math.radians(65.0))])     # hacia la luz: norte y arriba
CIELO_COLOR = lin([0.63, 0.73, 1.0]) * 0.5
SOMBRA_ARROJADA = 0.55
AMB_CIELO, AMB_HORIZONTE, AMB_SUELO = np.array([0.05, 0.07, 0.13]), np.array([0.04, 0.05, 0.09]), np.array([0.02, 0.02, 0.035])


def _grupo(volumenes, intensidad=None, color=(1.0, 0.84, 0.6)):
    """Luz de un grupo de volúmenes del árbol, como BuildCorazonLights: centro pesado por el radio, alcance
    4,5 + 3·Σradios + lo que se aparta el más lejano."""
    suma = sum((Vector(c) * r for c, r in volumenes), Vector())
    radios = sum(r for _c, r in volumenes)
    centro = suma / radios
    aparta = max((Vector(c) - centro).length for c, _r in volumenes)
    return (tuple(centro + SITIO), color, intensidad if intensidad is not None else 0.5 + 0.7 * radios, 4.5 + 3.0 * radios + aparta)


# Luces puntuales que tocan la copa (posición en la escena, color sRGB, intensidad, alcance), de
# SandboxBuilder.CorazonEfectos.cs: las tres del árbol (CTreeLights por grupos), la alta sobre la copa y el resplandor
# sobre la arena (CArenaPool). Los faroles y los charcos de los caminos quedan lejos y no se ponen.
PUNTUALES = [
    _grupo([((0.45, 5.00, 0.70), 1.00), ((0.20, 5.60, 2.60), 0.95)], intensidad=4.0, color=(1.0, 0.8, 0.55)),      # cruz
    _grupo([((-1.70, 5.90, 0.50), 0.80), ((-4.00, 4.25, 0.20), 0.70), ((-3.00, 5.60, 2.30), 0.75)]),               # oeste
    _grupo([((2.40, 4.75, 0.50), 0.85), ((5.00, 4.45, 0.30), 0.70), ((3.20, 5.70, 2.20), 0.75)]),                  # este
    (tuple(Vector((0.3, 15.0, 0.3)) + SITIO), (0.9, 0.84, 1.0), 20.0, 13.0),                                        # sobre la copa
    ((0.0, 6.5, -1.0), (1.0, 0.78, 0.54), 22.0, 13.0),                                                              # arena: centro
    ((6.5, 4.5, 0.0), (1.0, 0.78, 0.54), 10.0, 10.5), ((3.25, 4.5, -5.63), (1.0, 0.78, 0.54), 10.0, 10.5),
    ((-3.25, 4.5, -5.63), (1.0, 0.78, 0.54), 10.0, 10.5), ((-6.5, 4.5, 0.0), (1.0, 0.78, 0.54), 10.0, 10.5),
]


def _cseen(r, g, b, pool=0.0, escala=(1.0, 1.0, 1.0)):
    """CSeen de SandboxBuilder.CorazonKit.cs (cara en penumbra) por CorazonBaseScale: el color base de las cortezas."""
    sombra = lin([0.6, 0.6, 0.8])
    luz = sombra * CIELO_COLOR + (AMB_CIELO * 0.6 + AMB_HORIZONTE * 0.4) * 0.45 + np.array([0.87, 0.5, 0.22]) * pool
    base = gam(np.minimum(lin(np.array([r, g, b]) / 255.0) / luz, 1.0))
    return tuple(base * np.array(escala))


# Clave → color base (sRGB, como llega a Material.SetColor), tono de sombra (sRGB), umbral, rampa y emisión (tal cual
# llega a _EmissionColor, que no se pasa a lineal). De CorazonMaterials, CorazonEmissionColors y CorazonBaseScale, a
# 2026-11-25 (árbol v4, ronda 5).
def _m(base, sombra, umbral, rampa, emision=(0.0, 0.0, 0.0)):
    return dict(base=tuple(base), sombra=tuple(sombra), umbral=umbral, rampa=rampa, emision=tuple(emision))


TABLA_UNITY = {
    "FlorBlanca": _m((242 / 255, 210 / 255, 130 / 255), (0.4, 0.31, 0.54), 0.25, 0.25, (0.31, 0.20, 0.45)),
    "FlorLila": _m((240 / 255, 200 / 255, 245 / 255), (0.62, 0.56, 0.78), 0.25, 0.25, (0.50, 0.34, 0.62)),
    "FlorCalida": _m((1.0, 186 / 255, 110 / 255), (1.0, 0.86, 0.62), 0.25, 0.45, (0.36, 0.23, 0.08)),
    "FlorDorada": _m((1.0, 198 / 255, 160 / 255), (1.0, 0.86, 0.62), 0.25, 0.45, (0.35, 0.27, 0.18)),
    "FlorSombra": _m((165 / 255, 152 / 255, 180 / 255), (0.7, 0.62, 0.78), 0.25, 0.25, (0.09, 0.08, 0.12)),
    "CortezaBlanca": _m(_cseen(148, 122, 122, 0.45, (1.38, 1.357, 1.54)), (0.5, 0.42, 0.45), 0.05, 0.45),   # CortezaBlancaArbol
    "CortezaMedia": _m(_cseen(150, 112, 114, 0.45, (0.848, 0.919, 0.99)), (0.5, 0.45, 0.5), 0.05, 0.45),
    "CortezaSombra": _m(_cseen(56, 40, 52, 0.2, (1.0, 1.22, 1.18)), (0.6, 0.6, 0.8), 0.05, 0.45),
    "CortezaLuz": _m(_cseen(150, 112, 106, 1.0, (1.12, 1.05, 0.92)), (0.6, 0.6, 0.8), 0.05, 0.45),
    "RaizOscura": _m(_cseen(70, 52, 62, 0.3), (0.6, 0.6, 0.8), 0.05, 0.45),
    # Lo que brilla (CGlow: base oscura y el color en la emisión). ArbolLuz es resplandor transparente en Unity
    # (LuzCorazon.shader): aquí, opaco y a media fuerza, solo para saber dónde está.
    "SaviaLuz": _m((0.2, 0.17, 0.11), (0.6, 0.6, 0.8), 0.05, 0.45, tuple(lin(np.array([250, 212, 140]) / 255.0 * 0.95))),
    "ArbolLuz": _m((0.2, 0.16, 0.1), (0.6, 0.6, 0.8), 0.05, 0.45, tuple(lin(np.array([255, 200, 120]) / 255.0 * 0.85))),
    "_fondo": _m((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.05, 0.45, tuple(lin(np.array([24, 33, 42]) / 255.0))),
}
TABLA = TABLA_UNITY
# Posprocesado de BuildCorazonAtmosphere: sin tonemapper, exposición +0,12, contraste 15, saturación 5.
EXPOSICION, CONTRASTE, SATURACION = 2.0 ** 0.12, 1.15, 1.05
TINTA, TINTA_FUERZA, TINTA_SALTO, TINTA_PX = (41, 26, 18), 0.65, 0.12, 1.5      # Bordes.shader con los valores de PixelArt.cs
FONDO = (24, 33, 42)          # lo que la pintura enseña entre los árboles de detrás
LEJOS = 400.0


def _escalon(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _logc(x):
    return 0.244161 * np.log10(5.555556 * np.maximum(x, 0.0) + 0.047996) + 0.386036


def _de_logc(x):
    return (np.power(10.0, (x - 0.386036) / 0.244161) - 0.047996) / 5.555556


def posprocesa(c):
    """Lineal → lineal, como el perfil de la escena: exposición, recorte a 1 (se gradúa en LDR), contraste en LogC
    alrededor del gris medio y saturación."""
    c = np.clip(c * EXPOSICION, 0.0, 1.0)
    c = _de_logc((_logc(c) - 0.4135884) * CONTRASTE + 0.4135884)
    luma = c @ np.array([0.2126, 0.7152, 0.0722])
    c = luma[..., None] + (c - luma[..., None]) * SATURACION
    return np.clip(c, 0.0, 1.0)


def luz_del_juego(P, N, tono, umbral, rampa, sombra=None):
    """La luz que el sombreador pone en cada punto `P` (n×3, Unity, en la escena) con normal `N`, antes de multiplicarla
    por el color base: cielo en rampa entre el tono de sombra (`tono`, lineal) y el blanco, ambiente y luces puntuales."""
    n = len(P)
    arrojada = np.ones(n) if sombra is None else 1.0 - SOMBRA_ARROJADA * (1.0 - sombra)
    mira = N @ CIELO_DIR
    lit = _escalon(umbral - rampa, umbral + rampa, mira) * arrojada
    realce = 1.0 + 0.1 * _escalon(0.45, 0.95, mira) * arrojada
    luz = (tono + (realce[:, None] - tono) * lit[:, None]) * CIELO_COLOR
    # Ambiente de tres colores, muestreado como el sombreador: con la normal a medias hacia arriba.
    na = N * 0.5 + np.array([0.0, 0.6, 0.0])
    y = na[:, 1] / np.maximum(np.linalg.norm(na, axis=1), 1e-9)
    amb = AMB_HORIZONTE + (AMB_CIELO - AMB_HORIZONTE) * np.maximum(y, 0.0)[:, None] + (AMB_SUELO - AMB_HORIZONTE) * np.maximum(-y, 0.0)[:, None]
    luz = luz + amb * 0.45
    for (pos, color, intensidad, alcance) in PUNTUALES:
        v = np.array(pos) - P
        d2 = np.maximum((v * v).sum(axis=1), 1e-6)
        ventana = np.clip(1.0 - (d2 / (alcance * alcance)) ** 2, 0.0, 1.0) ** 2
        # El sombreador recorta la atenuación a 1 ANTES de multiplicar por el color, que ya lleva la intensidad.
        aten = np.clip(ventana / d2, 0.0, 1.0)
        hacia = _escalon(-0.2, 0.6, (N * v).sum(axis=1) / np.sqrt(d2)) * 0.7 + 0.3
        luz = luz + (lin(color) * intensidad)[None, :] * (aten * hacia * 0.8)[:, None]
    return luz


def dibujo(P, N, claves, sombra=None, tabla=None):
    """El color (lineal, ya con el posprocesado) de cada punto `P` (n×3, Unity, en la escena) con normal `N` y clave de
    material `claves` (lista de n nombres). `sombra`: 1 al cielo, 0 tapado (por defecto, todo al cielo)."""
    tabla = tabla or TABLA
    nombres = sorted(set(claves))
    idx = np.array([nombres.index(k) for k in claves])
    mats = [tabla.get(k) or tabla["FlorSombra"] for k in nombres]
    base = lin(np.array([m["base"] for m in mats]))[idx]
    tono = lin(np.array([m["sombra"] for m in mats]))[idx]
    umbral = np.array([m["umbral"] for m in mats])[idx]
    rampa = np.array([m["rampa"] for m in mats])[idx] + 0.015
    emision = np.array([m["emision"] for m in mats])[idx]
    return posprocesa(base * luz_del_juego(P, N, tono, umbral, rampa, sombra) + emision)


def _sin_posproceso(c):
    """Lo contrario de `posprocesa`, sin la saturación: del color que se ve (lineal) al que sale del sombreador."""
    c = np.clip(np.asarray(c, dtype=np.float64), 1e-4, 0.999)
    return _de_logc((_logc(c) - 0.4135884) / CONTRASTE + 0.4135884) / EXPOSICION


# Tabla propuesta para la etapa 2 (NO está en Unity): las mismas cinco claves, con el color base y la emisión ajustados
# por mínimos cuadrados para que, con las luces de la escena, cada una salga del color medido en la pintura EN LA ZONA
# DONDE SE USA. En la pintura el tono va por la distancia a la luz del tronco (cálido y brillante dentro y abajo, lila
# fuera y arriba a la izquierda), así que la clave de cada mata se elige por su sitio (`zona_de`, `PALETAS`):
#   FlorBlanca  manos de delante de las matas templadas y cálidas: (244, 220, 214) en la cima, (252, 240, 216) junto a
#               la cruz. Con las normales hacia abajo, las manos de detrás de las templadas;
#   FlorLila    manos de las matas frías (borde de fuera y arriba a la izquierda): (206, 186, 232); hacia abajo, las de
#               detrás, (175, 153, 189). Hoy es la clave más clara y rosa de las cinco;
#   FlorCalida  manos de detrás de las matas cálidas, melocotón: (235, 187, 164). Hoy es amarillo vivo (las motas);
#   FlorDorada  el faldón de las matas cálidas: (247, 217, 177);
#   FlorSombra  el tambor: la sombra entre manos, (173, 144, 166) arriba, (145, 125, 156) en el borde, (162, 123, 113) dentro.
_CIMA, _CENTRO, _BORDE_O, _ARRIBA_IZQ, _BORDE_E, _BAJO = ((0.0, 9.3, -1.0), (0.5, 6.8, -4.0), (-9.0, 5.0, 0.0), (-4.5, 8.0, -1.5),
                                                          (8.8, 5.2, 0.0), (-6.0, 4.3, -4.2))
_N_FRENTE, _N_ABAJO, _N_FALDON = (0.0, 0.8, -0.6), (0.0, -0.95, -0.3), (0.0, -0.5, -0.87)
MUESTRAS_PINTURA = {
    # (sitio en el árbol, normal, color): el color de la pintura para ese papel en esa zona (clases de tono de cada zona:
    # claro para las manos de delante, medio para las de detrás, sombra para el tambor, luz para el faldón dorado).
    "FlorBlanca": ((_CIMA, _N_FRENTE, (244, 214, 214)), ((3.5, 7.8, -2.5), _N_FRENTE, (244, 216, 212)), (_CIMA, _N_FALDON, (236, 204, 208))),
    "FlorLila": ((_BORDE_O, _N_FRENTE, (200, 174, 214)), (_ARRIBA_IZQ, _N_FRENTE, (216, 190, 224)), (_BORDE_E, _N_FRENTE, (222, 192, 220)),
                 (_CIMA, _N_FRENTE, (218, 186, 208))),
    "FlorCalida": ((_CENTRO, _N_FRENTE, (251, 228, 200)), (_BAJO, _N_FRENTE, (248, 222, 190)), ((2.5, 6.5, 3.0), _N_FRENTE, (246, 220, 192))),
    "FlorDorada": ((_BAJO, _N_FALDON, (252, 238, 192)), ((0.5, 5.8, -4.0), _N_FALDON, (253, 244, 212)), ((-7.7, 4.3, -2.9), _N_FALDON, (246, 222, 180))),
    "FlorSombra": ((_CIMA, _N_ABAJO, (173, 144, 166)), (_BORDE_O, _N_ABAJO, (145, 125, 156)), (_BORDE_O, _N_FRENTE, (168, 146, 180)),
                   (_CENTRO, _N_FRENTE, (232, 186, 166)), (_BAJO, _N_FRENTE, (220, 176, 160)), (_CENTRO, _N_ABAJO, (170, 128, 120))),
}


# El matiz del color base de cada clave (lineal). El ajuste solo decide cuánto de claro es ese color base y la emisión:
# con el color base libre por canal salían bases azules o verdes que casaban en los sitios medidos y se torcían en cuanto
# la luz era otra (una flor dorada de base azul sale verdosa junto a la luz de la cruz).
MATIZ = {
    "FlorBlanca": (1.0, 0.86, 0.62), "FlorLila": (0.9, 0.85, 1.0), "FlorCalida": (1.0, 0.8, 0.6), "FlorDorada": (1.0, 0.85, 0.55),
    "FlorSombra": (1.0, 0.75, 0.65),
}
_PROPUESTA = {}


def ajusta(L, T, matiz, tope=None):
    """Color base (k · matiz) y emisión (por canal, ≥ 0) con los que `base · L + emisión` se acerca más a `T` (n×3, lineal,
    antes del posprocesado), dadas las luces `L` (n×3) de cada muestra. `tope`: lo más claro que puede ser el color base
    (lineal); el resto del color va a la emisión, que no depende de que llegue luz. Devuelve (base, emisión), lineales."""
    L, T, h = np.asarray(L, dtype=np.float64), np.asarray(T, dtype=np.float64), np.asarray(matiz, dtype=np.float64)
    libres = [True, True, True]
    for _ in range(4):
        # Incógnitas: k y la emisión de los canales libres (los que salen negativos se dejan en cero y se repite).
        cols = [(L * h).ravel()]
        for ch in range(3):
            if libres[ch]:
                e = np.zeros_like(L)
                e[:, ch] = 1.0
                cols.append(e.ravel())
        sol, *_r = np.linalg.lstsq(np.stack(cols, axis=1), T.ravel(), rcond=None)
        k = float(np.clip(sol[0], 0.02, (tope or 1.0) / h.max()))
        em, j = np.zeros(3), 1
        for ch in range(3):
            if libres[ch]:
                em[ch] = float(np.mean(T[:, ch] - k * h[ch] * L[:, ch]))
                j += 1
        if (em >= 0.0).all():
            break
        libres = [libres[ch] and em[ch] >= 0.0 for ch in range(3)]
        em = np.maximum(em, 0.0)
    return k * h, em


def tabla_propuesta():
    if _PROPUESTA:
        return _PROPUESTA
    tabla = _PROPUESTA
    tabla.update({k: dict(v) for k, v in TABLA_UNITY.items()})
    for clave, muestras in MUESTRAS_PINTURA.items():
        m = tabla[clave]
        P = np.array([Vector(q) + SITIO for (q, _n, _t) in muestras])
        N = np.array([Vector(nv).normalized() for (_q, nv, _t) in muestras])
        L = luz_del_juego(P, N, lin(np.array(m["sombra"])), m["umbral"], m["rampa"] + 0.015)
        T = _sin_posproceso(lin(np.array([t for (_q, _n, t) in muestras]) / 255.0))
        base, emision = ajusta(L, T, MATIZ[clave])
        m["base"], m["emision"] = tuple(gam(base)), tuple(emision)
        sale = gam(posprocesa(base * L + emision)) * 255.0
        print(f"[tabla] {clave}: color base sRGB ({', '.join(f'{v * 255:.0f}' for v in gam(base))}), emisión ({', '.join(f'{v:.3f}' for v in emision)})")
        for (q, _n, t), c in zip(muestras, sale):
            print(f"[tabla]    en {q}: pintado {t}, sale ({c[0]:.0f}, {c[1]:.0f}, {c[2]:.0f})")
    return tabla


def _de_blender_np(a):
    """Blender → Unity, la inversa de kit_base.U, por filas."""
    return np.stack([-a[:, 0], a[:, 2], -a[:, 1]], axis=1)


def hornea(objetos, tabla=None, con_sombra=True):
    """Calcula el color del juego en cada esquina de cada cara de `objetos` (ya en su sitio de la escena) y lo guarda en
    el atributo de color «Dibujo». La sombra arrojada del cielo, por rayos desde cada vértice (0,2 m de margen)."""
    bpy.context.view_layer.update()
    datos = []
    verts, tris, base = [], [], 0
    for o in objetos:
        me = o.data
        M = np.array(o.matrix_world, dtype=np.float64)
        co = np.empty(len(me.vertices) * 3, dtype=np.float32)
        me.vertices.foreach_get("co", co)
        pw = co.reshape(-1, 3).astype(np.float64) @ M[:3, :3].T + M[:3, 3]
        datos.append((o, M, pw))
        if con_sombra:
            me.calc_loop_triangles()
            t = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
            me.loop_triangles.foreach_get("vertices", t)
            verts.append(pw)
            tris.append(t.reshape(-1, 3) + base)
            base += len(pw)
    arbol = None
    if con_sombra and verts:
        arbol = BVHTree.FromPolygons(np.concatenate(verts).tolist(), np.concatenate(tris).tolist())
    hacia_luz = Vector(U(*CIELO_DIR))
    for (o, M, pw) in datos:
        me = o.data
        nl = len(me.loops)
        vi = np.empty(nl, dtype=np.int32)
        me.loops.foreach_get("vertex_index", vi)
        cn = np.empty(nl * 3, dtype=np.float32)
        me.corner_normals.foreach_get("vector", cn)
        nw = cn.reshape(-1, 3).astype(np.float64) @ np.linalg.inv(M[:3, :3])
        nw /= np.maximum(np.linalg.norm(nw, axis=1), 1e-9)[:, None]
        mi = np.empty(len(me.polygons), dtype=np.int32)
        me.polygons.foreach_get("material_index", mi)
        lt = np.empty(len(me.polygons), dtype=np.int32)
        me.polygons.foreach_get("loop_total", lt)
        nombres = [(s.material.name.split(".")[0] if s.material else "_fondo") for s in o.material_slots] or ["_fondo"]
        claves = [nombres[i] for i in np.repeat(mi, lt)]
        sombra = None
        if arbol is not None:
            sv = np.ones(len(pw))
            for k, q in enumerate(pw):
                if arbol.ray_cast(Vector(q) + hacia_luz * 0.2, hacia_luz, 40.0)[0] is not None:
                    sv[k] = 0.0
            sombra = sv[vi]
        color = dibujo(_de_blender_np(pw[vi]), _de_blender_np(nw), claves, sombra, tabla)
        rgba = np.concatenate([color, np.ones((nl, 1))], axis=1).astype(np.float32)
        attr = me.color_attributes.get("Dibujo") or me.color_attributes.new("Dibujo", "FLOAT_COLOR", "CORNER")
        attr.data.foreach_set("color", rgba.ravel())


def _material_dibujo():
    mat = bpy.data.materials.get("_dibujo")
    if mat:
        return mat
    mat = bpy.data.materials.new("_dibujo")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    atr = nt.nodes.new("ShaderNodeAttribute")
    atr.attribute_name = "Dibujo"
    emision = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(atr.outputs["Color"], emision.inputs["Color"])
    salida = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(emision.outputs[0], salida.inputs["Surface"])
    mat.use_backface_culling = False
    return mat


def _material_profundidad():
    mat = bpy.data.materials.get("_profundidad")
    if mat:
        return mat
    mat = bpy.data.materials.new("_profundidad")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    cam = nt.nodes.new("ShaderNodeCameraData")
    div = nt.nodes.new("ShaderNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = LEJOS
    nt.links.new(cam.outputs["View Z Depth"], div.inputs[0])
    emision = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(div.outputs[0], emision.inputs["Color"])
    salida = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(emision.outputs[0], salida.inputs["Surface"])
    mat.use_backface_culling = False
    return mat


def prepara_escena():
    escena = bpy.context.scene
    escena.render.engine = "BLENDER_EEVEE"
    escena.view_settings.view_transform = "Standard"
    escena.view_settings.look = "None"
    escena.render.film_transparent = False
    escena.render.image_settings.file_format = "PNG"
    escena.render.resolution_percentage = 100
    try:
        escena.eevee.taa_render_samples = 16
    except AttributeError:
        pass
    mundo = bpy.data.worlds.get("Fondo") or bpy.data.worlds.new("Fondo")
    mundo.use_nodes = True
    fondo = mundo.node_tree.nodes.get("Background")
    fondo.inputs["Color"].default_value = (*lin(np.array(FONDO) / 255.0), 1.0)
    fondo.inputs["Strength"].default_value = 1.0
    escena.world = mundo
    bpy.context.view_layer.material_override = _material_dibujo()
    return escena


def camara_pintura(escena, recorte, escala):
    """La cámara de la pintura con el encuadre `recorte` = (w, h, x, y) en píxeles de la pintura, a `escala` aumentos."""
    datos = bpy.data.cameras.new("Pintura")
    datos.type = "PERSP"
    datos.sensor_fit = "HORIZONTAL"
    datos.sensor_width = 36.0
    datos.lens = F * 36.0 / ANCHO
    datos.shift_y = -(ALTO / 2.0 - H0) / ANCHO
    datos.clip_start, datos.clip_end = 100.0, 260.0          # la copa queda a 140–160 m: así la profundidad no baila
    cam = bpy.data.objects.new("Pintura", datos)
    escena.collection.objects.link(cam)
    cam.location = U(CAM_X, ALTURA, CAM_Z)
    cam.rotation_euler = (math.radians(90.0), 0.0, math.radians(180.0))
    escena.camera = cam
    w, h, x, y = recorte
    escena.render.resolution_x, escena.render.resolution_y = ANCHO * escala, ALTO * escala
    escena.render.use_border = True
    escena.render.use_crop_to_border = True
    escena.render.border_min_x, escena.render.border_max_x = x / ANCHO, (x + w) / ANCHO
    escena.render.border_min_y, escena.render.border_max_y = 1.0 - (y + h) / ALTO, 1.0 - y / ALTO
    return cam


def camara_juego(escena, centro, ancho_m, alto_m, aumento=1.0, picado=PICADO_JUEGO, desde_norte=False):
    """La cámara de juego (ortográfica, `picado` grados, mirando al norte) centrada en `centro` (Unity, en la escena),
    con un cuadro de `ancho_m` × `alto_m` metros a la escala del juego a 1080p por `aumento`."""
    datos = bpy.data.cameras.new("Juego")
    datos.type = "ORTHO"
    px_m = 1080.0 / ALTO_JUEGO * aumento
    w, h = int(round(ancho_m * px_m)), int(round(alto_m * px_m))
    datos.ortho_scale = max(ancho_m, alto_m)
    datos.sensor_fit = "AUTO"
    datos.clip_start, datos.clip_end = 0.5, 400.0
    cam = bpy.data.objects.new("Juego", datos)
    escena.collection.objects.link(cam)
    e = math.radians(picado)
    hacia = Vector((0.0, -math.sin(e), math.cos(e) * (-1.0 if desde_norte else 1.0)))
    cam.location = U(*(Vector(centro) - hacia * 120.0))
    cam.rotation_euler = (-U(*hacia)).to_track_quat("Z", "Y").to_euler()
    escena.camera = cam
    escena.render.use_border = False
    escena.render.resolution_x, escena.render.resolution_y = w, h
    return cam


def _pixeles(ruta):
    img = bpy.data.images.load(ruta)
    w, h = img.size
    datos = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(datos)
    bpy.data.images.remove(img)
    return datos.reshape(h, w, 4)


def contorno(escena, ruta, alto_imagen):
    """El contorno a tinta de Bordes.shader sobre la imagen ya sacada (como en `corazon_bosque_vistas.contorno`):
    segunda pasada con la profundidad; se perfila el píxel de delante si algún vecino queda más de un salto detrás. En
    perspectiva el salto crece con la distancia (0,12 m · distancia/4): con la cámara de la pintura, a 150 m, solo se
    perfila lo que vuela más de 4,5 m; con la de juego, cada hoja que vuela 12 cm sobre lo de atrás."""
    capa = bpy.context.view_layer
    fondo = escena.world.node_tree.nodes.get("Background")
    color_fondo = tuple(fondo.inputs["Color"].default_value)
    muestras = escena.eevee.taa_render_samples
    previo = capa.material_override
    capa.material_override = _material_profundidad()
    fondo.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    escena.eevee.taa_render_samples = 1
    escena.render.image_settings.file_format = "OPEN_EXR"
    escena.render.image_settings.color_depth = "32"
    exr = os.path.splitext(ruta)[0] + "_prof.exr"
    escena.render.filepath = exr
    bpy.ops.render.render(write_still=True)
    capa.material_override = previo
    fondo.inputs["Color"].default_value = color_fondo
    escena.eevee.taa_render_samples = muestras
    escena.render.image_settings.file_format = "PNG"
    escena.render.image_settings.color_depth = "8"
    prof = _pixeles(exr)[:, :, 0].astype(np.float64) * LEJOS
    os.remove(exr)
    orto = escena.camera.data.type == "ORTHO"
    umbral = np.full_like(prof, TINTA_SALTO) if orto else TINTA_SALTO * np.maximum(1.0, prof * 0.25)
    px = max(1.0, TINTA_PX * alto_imagen / 1080.0)
    d = 0.7071
    detras = np.zeros_like(prof)
    suma = np.zeros_like(prof)
    h, w = prof.shape
    relleno = int(math.ceil(px)) + 1
    ancha = np.pad(prof, relleno, mode="edge")
    for (ox, oy) in ((-1, 0), (1, 0), (0, -1), (0, 1), (-d, -d), (d, d), (d, -d), (-d, d)):
        dx, dy = int(round(ox * px)), int(round(oy * px))
        vecino = ancha[relleno + dy:relleno + dy + h, relleno + dx:relleno + dx + w]
        salto = vecino - prof
        detras = np.maximum(detras, salto)
        suma += salto
    tinta = (detras > umbral) & (suma > umbral)
    f = tinta.astype(np.float64)
    suave = f.copy()
    borde = np.pad(f, 1, mode="edge")
    for (dx, dy) in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        suave += borde[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] * 0.5
    suave = np.clip(suave / 2.0, 0.0, 1.0) * TINTA_FUERZA
    img = bpy.data.images.load(ruta)
    datos = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(datos)
    datos = datos.reshape(h, w, 4)
    li = lin(datos[:, :, :3])
    li = li * (1.0 - suave[:, :, None]) + lin(np.array(TINTA) / 255.0)[None, None, :] * suave[:, :, None]
    datos[:, :, :3] = gam(li)
    img.pixels.foreach_set(datos.ravel())
    img.filepath_raw = ruta
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def saca(escena, ruta, alto_imagen=None):
    """Saca la vista de la cámara puesta, con su contorno, y quita la cámara."""
    escena.render.image_settings.file_format = "PNG"
    escena.render.filepath = ruta
    bpy.ops.render.render(write_still=True)
    contorno(escena, ruta, alto_imagen or escena.render.resolution_y)
    cam = escena.camera
    escena.camera = None
    bpy.data.objects.remove(cam, do_unlink=True)
    print(f"[vista] {ruta}")


def magick(*args):
    subprocess.run(["magick", *[str(a) for a in args]], check=True)


def rotulo(ruta, texto, alto=None, ancho=None):
    """Entrada de montaje: la imagen (a `alto` o a `ancho` px) con un rótulo debajo."""
    talla = ["-resize", f"x{alto}"] if alto else (["-resize", f"{ancho}x"] if ancho else [])
    return ["(", ruta, *talla, "-background", "#1c1c22", "-fill", "#d8d8e0", "-pointsize", "20",
            "-gravity", "south", "-splice", "0x36", "-annotate", "+0+7", texto, ")"]


def recorte_pintura(recorte, escala, ruta):
    w, h, x, y = recorte
    magick(PINTURA, "-crop", f"{w}x{h}+{x}+{y}", "+repage", "-filter", "Lanczos", "-resize", f"{w * escala}x{h * escala}!", ruta)
    return ruta


# ================================================================ piezas → objetos (sin exportar)

def a_objeto(p, sitio=SITIO):
    """Pasa una `Piece` a un objeto de Blender puesto en `sitio` (Unity), con sus materiales y sus normales de bola.
    Lo que hace `kit_base.export` con cada pieza, sin guardar ni exportar nada."""
    malla = bpy.data.meshes.new(p.name)
    p.bm.to_mesh(malla)
    for nombre in p.mats:
        mat = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
        mat.diffuse_color = (*MATERIALS[nombre][:3], 1.0)
        malla.materials.append(mat)
    from kit_base import _apply_soft_normals
    _apply_soft_normals(malla)
    o = bpy.data.objects.new(p.name, malla)
    bpy.context.scene.collection.objects.link(o)
    o.location = U(*sitio)
    return o


def triangulos(o):
    return sum(len(f.vertices) - 2 for f in o.data.polygons)


_RONDA5 = {}


def importa_ronda5():
    """Las piezas del árbol de la ronda 5 (el FBX del repositorio, que no se toca), puestas en su sitio. Una sola vez."""
    if _RONDA5 and all(o.name in bpy.data.objects for o in _RONDA5.values()):
        return _RONDA5
    _RONDA5.clear()
    antes = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=FBX_RONDA5)
    for o in [o for o in bpy.context.scene.objects if o not in antes and o.type == "MESH"]:
        _t, rot, esc = o.matrix_world.decompose()
        o.matrix_world = Matrix.Translation(U(*SITIO)) @ rot.to_matrix().to_4x4() @ Matrix.Diagonal(esc.to_4d())
        _RONDA5[o.name.split(".")[0]] = o
    bpy.context.view_layer.update()
    return _RONDA5


def solo(visibles):
    visibles = set(visibles)
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.hide_render = o not in visibles


# ================================================================ 3. La copa medida en la pintura (de corazon_arbol.py)
#
# Copiado de `Art/scripts/corazon_arbol.py` (ronda 5), que no se puede importar porque se ejecuta entero: las 57
# almohadillas medidas sobre la pintura (píxel del centro, ancho y alto), la envolvente de la copa, las del dorso y las
# de dentro, con el mismo sorteo. Así el prototipo pone sus almohadillas donde están las de la ronda 5 y la estimación de
# triángulos sale de la lista entera. Aquí todo va en coordenadas de Unity del árbol (x, alto, z norte).
ALMOHADILLAS = [
    ("a01", 680, 62, 70, 22), ("a02", 613, 90, 48, 24), ("a03", 675, 88, 75, 28), ("a04", 555, 121, 50, 22),
    ("a05", 608, 120, 58, 34), ("a06", 676, 120, 76, 34), ("a07", 501, 152, 52, 36), ("a08", 552, 156, 50, 46),
    ("a09", 606, 158, 58, 42), ("a10", 675, 152, 80, 44), ("a11", 463, 187, 50, 30), ("a12", 511, 195, 48, 48),
    ("a13", 558, 200, 48, 40), ("a14", 428, 212, 58, 34), ("a15", 486, 235, 58, 34), ("a16", 537, 232, 46, 26),
    ("a17", 418, 256, 58, 32), ("a18", 470, 262, 70, 34), ("a19", 612, 240, 75, 44), ("a20", 675, 198, 80, 36),
    ("a2b", 672, 230, 64, 30), ("a21", 535, 290, 80, 54), ("a22", 613, 305, 42, 28),
    ("c01", 752, 42, 50, 28), ("c02", 800, 44, 50, 28), ("c03", 735, 62, 55, 30), ("c04", 852, 70, 65, 44),
    ("c05", 788, 80, 75, 40), ("c06", 762, 118, 75, 44), ("c07", 838, 118, 75, 44), ("c08", 912, 95, 55, 50),
    ("c09", 715, 158, 70, 54), ("c10", 790, 150, 70, 40), ("c11", 892, 150, 85, 50), ("c12", 832, 175, 55, 40),
    ("c13", 907, 190, 65, 40),
    ("d01", 927, 86, 75, 32), ("d02", 955, 104, 50, 42), ("d04", 1002, 138, 45, 35), ("d05", 1052, 158, 55, 45),
    ("d06", 988, 172, 75, 45), ("d07", 1062, 208, 75, 55), ("d08", 1120, 235, 40, 50), ("d09", 965, 230, 70, 30),
    ("d10", 1032, 246, 65, 52), ("d11", 1082, 256, 45, 32), ("d12", 903, 268, 105, 45), ("d13", 935, 302, 110, 32),
    ("d14", 1026, 285, 52, 30),
    ("e01", 585, 222, 44, 28), ("e02", 632, 192, 44, 30), ("e03", 990, 118, 50, 30), ("e04", 960, 205, 50, 26),
    ("e05", 1030, 192, 50, 30), ("e06", 1098, 198, 40, 40), ("e07", 776, 30, 44, 20), ("e09", 845, 150, 40, 30),
]
COPA_X0, COPA_A, COPA_B = -0.15, 9.0, 5.6
PISOS_DORSO = [4.15, 4.95, 5.75, 6.5, 7.2, 7.9, 8.5]
LUZ_CRUZ = Vector((0.45, 5.0, 0.7))             # LUCES[0] de corazon_arbol.py: el volumen de luz de la cruz
CONSERVADOR = ((1.0, 3.5 - 7.2), 3.8)
ARR = Vector((0.0, 1.0, 0.0))
ABAJO = Vector((0.0, -1.0, 0.0))


def _suave(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def copa_r(x, z):
    return math.hypot((x - COPA_X0) / COPA_A, z / COPA_B)


def copa_h(r):
    if r > 1.02:
        return 4.16 - 6.0 * (r - 1.02)
    return 9.0 - 4.14 * r ** 1.78 - 0.7 * _suave(0.9, 1.02, r)


def sitio_pintado(px, py):
    """Dónde corta la envolvente de la copa el rayo del píxel (px, py). Devuelve (punto, holgura)."""
    mejor, dmin, previo = None, 1e9, None
    fondo = -7.5
    while fondo <= 3.5:
        q = de_pintura(px, py, fondo)
        r = copa_r(q.x, q.z)
        if r <= 1.08:
            g = q.y - copa_h(r)
            if g <= 0.0:
                if previo is not None:
                    f0, g0 = previo
                    return de_pintura(px, py, f0 + (fondo - f0) * g0 / (g0 - g)), 0.0
                return q, 0.0
            if g < dmin:
                mejor, dmin = q, g
            previo = (fondo, g)
        else:
            previo = None
        fondo += 0.05
    return mejor, dmin


def tono_luz(q):
    """0 lejos de la luz, 1 junto a la cruz (`_tono` de corazon_arbol.py, ronda 5)."""
    d = math.sqrt((q.x - 0.3) ** 2 + (0.8 * (q.z + 1.5)) ** 2 + (3.0 * max(0.0, q.y - 6.4)) ** 2)
    return 1.0 - _suave(3.4, 7.8, d)


def lista_de_la_copa():
    """Todas las almohadillas de la copa de la ronda 5, en su orden (el índice es su semilla): las medidas en la pintura,
    las del dorso y las de dentro. Cada una: nombre, centro `c`, semiejes `a` (a lo largo de `e1`) y `b` (de `e2`), medio
    grueso `t`, `fuera` (hacia fuera de la copa, en horizontal), radio normalizado `r` y de qué clase es."""
    rng = random.Random(1532026)
    pintadas = []
    for (nombre, px, py, w, h) in ALMOHADILLAS:
        q, holgura = sitio_pintado(px, py)
        escala = F / (q.z + SITIO.z - CAM_Z)
        crece = 1.10 if py < 150 else (1.08 if py < 215 else 1.05)
        a = 0.5 * w / escala * crece
        fondo = (h / escala - 0.953 * 0.56) / 0.302
        b = max(0.6 * a, min(1.2 * a, max(0.55, min(1.2, fondo / 2.0)) * crece))
        r = copa_r(q.x, q.z)
        fuera = Vector(((q.x - COPA_X0) / COPA_A ** 2, 0.0, q.z / COPA_B ** 2))
        fuera = fuera.normalized() if fuera.length > 1e-6 else Vector((0.0, 0.0, -1.0))
        if r < 0.80:
            salto = (0.26 if len(pintadas) % 2 else -0.22) * (1.0 if r > 0.3 else 0.4)
            q = q + Vector((0.0, salto, 0.0))
        pintadas.append(dict(nombre=nombre, c=q, a=a, b=b, t=0.28, e1=Vector((1.0, 0.0, 0.0)), e2=Vector((0.0, 0.0, 1.0)),
                             fuera=fuera, r=r, px=px, py=py, holgura=holgura, pintada=True, alto_visto=h / escala))
    dorso = []
    eje = math.sqrt((COPA_A ** 2 + COPA_B ** 2) / 2)
    for k, h in enumerate(PISOS_DORSO):
        lo, hi = 0.0, 1.02
        for _ in range(40):
            m = (lo + hi) / 2
            if copa_h(m) > h:
                lo = m
            else:
                hi = m
        r = (lo + hi) / 2
        n = max(3, round(2 * math.pi * eje * r / 2.0))
        fase = rng.uniform(0.0, 1.0)
        for j in range(n):
            f = 2 * math.pi * (j + fase + rng.uniform(-0.18, 0.18)) / n
            rr = r * rng.uniform(0.97, 1.03)
            x, z = COPA_X0 + COPA_A * rr * math.cos(f), COPA_B * rr * math.sin(f)
            if z < -0.3:
                continue
            c = Vector((x, h + rng.choice((-0.26, 0.24)) + rng.uniform(-0.06, 0.06), z))
            a, b = rng.uniform(0.95, 1.2), rng.uniform(0.65, 0.85)
            if any(((x - m["c"].x) / (m["a"] + 0.85)) ** 2 + ((z - m["c"].z) / (m["b"] + 0.85)) ** 2 < 1.0
                   and abs(c.y - m["c"].y) < 0.75 for m in pintadas):
                continue
            tang = Vector((-COPA_A * math.sin(f), 0.0, COPA_B * math.cos(f))).normalized()
            fuera = Vector((math.cos(f) / COPA_A, 0.0, math.sin(f) / COPA_B)).normalized()
            dorso.append(dict(nombre=f"p{k}_{j}", c=c, a=a, b=b, t=0.28, e1=tang, e2=fuera, fuera=fuera, r=rr, pintada=False))
    dorso.append(dict(nombre="cima_dorso", c=Vector((COPA_X0 + 0.3, 8.85, 1.5)), a=1.1, b=0.8, t=0.28, e1=Vector((1.0, 0.0, 0.0)),
                      e2=Vector((0.0, 0.0, 1.0)), fuera=Vector((0.0, 0.0, 1.0)), r=0.25, pintada=False))
    interior = []
    for k, r in enumerate((0.16, 0.34, 0.50)):
        n = max(3, round(2 * math.pi * eje * r / 2.3))
        fase = rng.uniform(0.0, 1.0)
        for j in range(n):
            f = 2 * math.pi * (j + fase + rng.uniform(-0.15, 0.15)) / n
            x, z = COPA_X0 + COPA_A * r * math.cos(f), COPA_B * r * math.sin(f)
            if r > 0.6 and z < -1.0:
                continue
            c = Vector((x, copa_h(r) - 0.75 + rng.uniform(-0.1, 0.1), z))
            tang = Vector((-COPA_A * math.sin(f), 0.0, COPA_B * math.cos(f))).normalized()
            fuera = Vector((math.cos(f) / COPA_A, 0.0, math.sin(f) / COPA_B)).normalized()
            interior.append(dict(nombre=f"i{k}_{j}", c=c, a=rng.uniform(1.0, 1.25), b=rng.uniform(0.8, 1.0), t=0.26, e1=tang,
                                 e2=fuera, fuera=fuera, r=r, pintada=False, dentro=True))
    todas = pintadas + dorso + interior
    (cx, cz), _alto = CONSERVADOR
    for k, al in enumerate(todas):
        c = al["c"]
        if (cx - 1.6 - al["a"] < c.x < cx + 1.6 + al["a"]) and (cz - 0.6 - al["b"] < c.z < cz + 0.6 + al["b"]):
            bajo = c.y - al["t"] - 0.45
            if bajo < 4.3:
                al["c"] = c + Vector((0.0, 4.3 - bajo, 0.0))
        al["k"] = k
        al["tono"] = max(tono_luz(al["c"]), 0.72) if al.get("dentro") else tono_luz(al["c"])
        vence = math.radians(5.0 + 11.0 * min(1.0, al["r"]))
        al["arriba"] = (ARR * math.cos(vence) + al["fuera"] * math.sin(vence)).normalized()
    return todas


def almohadilla_ronda5(p, al):
    """La almohadilla tal como la hace la ronda 5 (`construye_copa` de corazon_arbol.py). Devuelve sus triángulos."""
    if al["pintada"]:
        escala = 0.68 if (al["r"] < 0.70 or al["holgura"] > 0.0 or al["r"] > 0.96) else 0.80
    else:
        escala = 1.6 if al.get("dentro") else 1.55
    return corazon_flor.almohadilla(p, tuple(al["c"]), tuple(al["e1"]), tuple(al["e2"]), tuple(al["arriba"]), (al["a"], al["b"], al["t"]),
                                    semilla=500 + al["k"], tono=al["tono"], detalle=True, escala_hoja=escala,
                                    hacia_luz=tuple(LUZ_CRUZ - al["c"]), copete=not al.get("dentro"),
                                    en_sombra_total=bool(al.get("dentro")))


# ================================================================ 4. La almohadilla nueva: una mata de manos
#
# Medido en la pintura (rejillas a 10× de `120x80+700+20`, `120x80+400+195` y `120x80+470+255`; 39–40 px por metro en la
# copa, que mide 702 px = 19,2 m de ancho):
#   · la «flor» es una mano, como una hoja de roble: una palma ancha con 5 a 7 dedos cortos y romos en abanico. Mide
#     17–28 px de punta a punta (0,43–0,71 m; lo corriente, 22 px = 0,56 m); cada dedo, 4–5 px de ancho (0,10–0,13 m) y
#     5–9 de largo (0,13–0,23 m), de lados paralelos y punta redonda; los de en medio, más largos que los de los lados;
#   · una almohadilla es una mata suelta de 5 a 9 manos a la vista, de 45–80 px de ancho (1,15–2,0 m) y 22–54 de alto
#     (0,56–1,37 m): dos o tres filas de manos; las de arriba con los dedos hacia arriba, las de abajo hacia abajo y las
#     de los extremos de lado, cada una tapando un tercio de su vecina;
#   · el borde de la mata lo dibujan los dedos, y entre mata y mata quedan huecos por donde se ve el fondo o una rama: del
#     29 al 46 % de los píxeles de un recorte de copa son hueco oscuro;
#   · tres tonos por mata. Blanco en luz: (253, 242, 224) en la cima, (254, 253, 243) junto a la cruz, (216, 199, 239)
#     en el borde de la izquierda. Medio: (222, 189, 207), (235, 187, 164) y (175, 153, 189). Sombra entre manos:
#     (173, 144, 166), (162, 123, 113) y (145, 125, 156);
#   · por debajo de las matas de la mitad baja cuelga una fila de manos doradas, (247, 217, 177) con las yemas
#     (253, 249, 208).
#
# Lo que se probó y no vale (doce rondas; las imágenes de cada una no se guardan, solo lo aprendido):
#   · la cúpula de hojas palmeadas de corazon_vegetacion.py tal cual (manos tendidas sobre una cúpula con el cuerpo
#     oscuro): en verde funciona porque el cuerpo oscuro ES el color del hueco; en blanco, el cuerpo lila se come la mata
#     y queda una bola morada con asteriscos, o, cubriéndola más, un balón de fútbol (palmas de un tono y dedos de otro);
#   · manos en roseta que salen del centro de la mata (pompón): las que apuntan a quien mira se ven de punta y la mata
#     se lee como un fleco de pinchos;
#   · manos con una gemela mayor detrás: demasiadas manos del mismo tono montadas unas en otras se funden en una masa
#     con dientes;
#   · dedos en cuña (estrechos en el arranque y anchos en la yema, como en las hojas del bosque): la mano se lee como
#     un asterisco; y con el valle poco hondo, como un engranaje. El dedo pintado es de lados paralelos y sale de una
#     palma ancha (`mano` y `modo_manos`, que la saca a la misma escala que la pintura);
#   · un tono distinto en cada mano vecina: mosaico. El tono va por fila.
# Lo que queda está explicado en `mata_flor`. Los tonos salen de las cinco claves que ya hay y de hacia dónde miran las
# normales (el juego da otro color a la misma clave según le dé la luz alta, fría, o las de abajo, cálidas): `modo_sonda`.

RADIO_MANO = 0.29               # del centro de la palma a la yema del dedo de en medio: manos de 0,50–0,67 m
PALMA = 0.56                    # radio de la palma, en radios de la mano: de ahí nacen los dedos, pegados unos a otros

# Tintas: (clave, normales hacia abajo). Con la tabla de Unity de la ronda 5, en la cima / junto a la cruz / en el borde
# oeste salen (ver `sonda`):
BLANCO = ("FlorBlanca", False)      # (255, 232, 243) / (255, 255, 231) / (217, 187, 225)
ROSA = ("FlorBlanca", True)         # (255, 195, 216) / (255, 201, 213) / (185, 144, 207)
LILA = ("FlorSombra", False)        # (172, 156, 231) / (227, 176, 210) / (125, 122, 187): azulado en la cima; no se usa
SOMBRA = ("FlorSombra", True)       # (167, 136, 183) / (179, 140, 176) / (109, 100, 156)
ORO = ("FlorDorada", False)         # (255, 235, 217) / (255, 255, 194) / (231, 197, 183)
ORO_BAJO = ("FlorDorada", True)     # (255, 222, 167) / (255, 227, 161) / (229, 185, 146)
CREMA = ("FlorCalida", False)       # (255, 218, 137) / (255, 243, 119): amarillo vivo (las «motas» de la ronda 5): no se usa
# La paleta de una mata según su zona (`zona_de`): con qué tinta van sus manos de delante, las de detrás, el faldón y la
# panza. El tambor va siempre en SOMBRA. Vale con la tabla propuesta (`tabla_propuesta`): con la de hoy, FlorLila es la
# más clara y FlorCalida, amarilla.
PALETAS = {
    "calida": dict(frente=("FlorCalida", False), detras=("FlorSombra", False), faldon=ORO, panza=ORO, otra=BLANCO),
    "templada": dict(frente=BLANCO, detras=("FlorSombra", False), faldon=BLANCO, panza=SOMBRA, otra=ROSA),
    "fria": dict(frente=("FlorLila", False), detras=("FlorSombra", False), faldon=("FlorLila", False), panza=SOMBRA, otra=("FlorSombra", False)),
}


def marco(normal, punta):
    """Base ortonormal (n, t, s): n la normal, t la punta proyectada en el plano."""
    n = Vector(normal).normalized()
    t = Vector(punta)
    t = t - n * t.dot(n)
    t = t.normalized() if t.length > 1e-5 else n.orthogonal().normalized()
    return n, t, n.cross(t).normalized()


def girar(v, eje, grados):
    a = math.radians(grados)
    e = Vector(eje).normalized()
    v = Vector(v)
    return v * math.cos(a) + e.cross(v) * math.sin(a) + e * (e.dot(v) * (1.0 - math.cos(a)))


def malla_tintas(p, verts, caras, tintas, nc, nc_sombra):
    """Láminas con una tinta por cara. Las caras de una tinta «a la luz» llevan las normales de la cúpula de su mata
    (salen de `nc`, un punto bajo su centro); las de una tinta «hacia abajo», normales que salen de `nc_sombra`, un punto
    muy por encima. Cada grupo lleva sus propios vértices (la normal va por vértice) y cada cara se ordena hacia fuera."""
    B = [U(*p.T(tuple(v))) for v in verts]
    c_luz, c_sombra = U(*p.T(tuple(nc))), U(*p.T(tuple(nc_sombra)))
    grupos = {}
    for cara, tinta in zip(caras, tintas):
        grupos.setdefault(tinta, []).append(cara)
    for (mat, abajo), lista in grupos.items():
        c = c_sombra if abajo else c_luz
        vs = {}
        for i in {i for cara in lista for i in cara}:
            bv = p.bm.verts.new(B[i])
            n = B[i] - c
            bv[p.nrm] = n.normalized() if n.length > 1e-6 else Vector((0.0, 0.0, 1.0))
            bv[p.has_nrm] = 1
            vs[i] = bv
        indice = p.slot(mat)
        for cara in lista:
            n = (B[cara[1]] - B[cara[0]]).cross(B[cara[2]] - B[cara[0]])
            medio = sum((B[i] for i in cara), Vector()) / len(cara)
            orden = list(cara) if n.dot(medio - c_luz) >= 0.0 else list(reversed(cara))
            try:
                f = p.bm.faces.new([vs[i] for i in orden])
            except ValueError:
                continue
            f.material_index = indice
            f.smooth = True


def mano(p, centro, normal, punta, radio, tinta, nc, nc_sombra, rng, dedos=6, abre=270.0, copa=0.16, caida=0.28, corta=0.22,
         roma=True, grueso=1.0):
    """Una mano de flor, como las pintadas: una palma (`PALMA` del radio) de la que salen `dedos` dedos en un abanico de
    `abre` grados, de `radio` metros del centro a la yema del dedo de en medio. `normal`, hacia dónde mira su cara;
    `punta`, hacia dónde apunta ese dedo; los de los lados son hasta un `corta` más cortos y por detrás queda la muñeca.
    Cada dedo es de lados PARALELOS (tan ancho en la yema como en el arranque, 0,10–0,13 m) y acaba en redondo: tres
    puntos en la yema (seis triángulos por dedo; cuatro con `roma=False`, en pico, para lo que queda detrás). Los dedos
    nacen pegados en el borde de la palma y la muesca entre dos se abre hacia fuera. Con dedos en cuña (estrechos en el
    arranque) la mano se lee como un asterisco o un engranaje, no como una mano. Acucharada (`copa`) y con cada dedo
    caído a su manera (`caida`): de canto no es una raya. `tinta`: una tinta fija, o una función `tinta(punto, parte)`
    con parte «palma», «dedo» o «yema». Devuelve sus triángulos."""
    n, t, s = marco(normal, punta)
    c = Vector(centro)
    abre = math.radians(abre)
    paso = abre / dedos
    medio = paso / 2.0

    def alza(q, cae):
        r = (q - c).length / radio
        return q + n * ((copa * (1.0 - r * r) - cae * max(0.0, r - 0.4) ** 2 / 0.36) * radio)

    def polar(r, ang):
        return c + (t * math.cos(ang) + s * math.sin(ang)) * (r * radio)

    verts = [c + n * (copa * radio)]
    valles = [len(verts) + k for k in range(dedos + 1)]
    for k in range(dedos + 1):
        ang = -abre / 2.0 + k * paso
        verts.append(alza(polar(PALMA * (0.85 if k in (0, dedos) else rng.uniform(0.94, 1.06)), ang), caida * 0.5))
    semi = PALMA * radio * math.sin(medio) * grueso           # medio ancho del dedo, en metros
    arranques, yemas = [], []
    for i in range(dedos):
        ang = -abre / 2.0 + (i + 0.5) * paso
        lejos = abs(ang) / (abre / 2.0)
        largo = radio * (1.0 - corta * lejos ** 1.5) * rng.uniform(0.9, 1.08)
        cae = caida * rng.uniform(0.5, 1.5)
        ang = ang + rng.uniform(-0.10, 0.10) * paso
        eje = t * math.cos(ang) + s * math.sin(ang)
        lado = s * math.cos(ang) - t * math.sin(ang)
        w = semi * rng.uniform(0.95, 1.12)
        arranques.append(len(verts))
        verts.append(alza(c + eje * (0.80 * largo) - lado * w, cae))
        if roma:
            verts.append(alza(c + eje * (0.95 * largo) - lado * (0.62 * w), cae))
            verts.append(alza(c + eje * largo, cae))
            verts.append(alza(c + eje * (0.95 * largo) + lado * (0.62 * w), cae))
        else:
            verts.append(alza(c + eje * largo, cae))
        verts.append(alza(c + eje * (0.80 * largo) + lado * w, cae))
        yemas.append(c + eje * largo)
    fija = not callable(tinta)
    caras = [[0, valles[-1], valles[0]]]
    tintas = [tinta if fija else tinta(c, "palma")]
    for i in range(dedos):
        v0, v1, b = valles[i], valles[i + 1], arranques[i]
        t_palma = tinta if fija else tinta(c, "palma")
        t_dedo = tinta if fija else tinta(yemas[i], "dedo")
        t_yema = tinta if fija else tinta(yemas[i], "yema")
        if roma:
            h0, p0, pc, p1, h1 = b, b + 1, b + 2, b + 3, b + 4
            caras += [[0, v0, v1], [v0, h0, h1], [v0, h1, v1], [h0, p0, pc], [h0, pc, p1], [h0, p1, h1]]
            tintas += [t_palma, t_dedo, t_dedo, t_yema, t_yema, t_yema]
        else:
            h0, pc, h1 = b, b + 1, b + 2
            caras += [[0, v0, v1], [v0, h0, h1], [v0, h1, v1], [h0, pc, h1]]
            tintas += [t_palma, t_dedo, t_dedo, t_yema]
    malla_tintas(p, verts, caras, tintas, nc, nc_sombra)
    return (6 if roma else 4) * dedos + 1


def _festones(semilla, fuerza=1.0):
    """Contorno de la mata en planta: se mete y se sale por lados; g(ángulo) ≤ 1."""
    rng = random.Random(semilla * 911 + 5)
    f2, f3, f5 = (rng.uniform(0.0, 2.0 * math.pi) for _ in range(3))

    def cruda(al):
        return 1.0 + fuerza * (0.14 * math.sin(2.0 * al + f2) + 0.10 * math.sin(3.0 * al + f3) + 0.06 * math.sin(5.0 * al + f5))
    tope = max(cruda(2.0 * math.pi * k / 90.0) for k in range(90))
    return lambda al: cruda(al) / tope


def _dentro(q, otra, k=1.0):
    c, r = otra
    return ((q[0] - c[0]) / (r[0] * k)) ** 2 + ((q[1] - c[1]) / (r[1] * k)) ** 2 + ((q[2] - c[2]) / (r[2] * k)) ** 2 < 1.0


def _tapada(q, otras):
    """Cuánto queda `q` debajo de otra mata (0 nada, 1 de lleno)."""
    peor = 0.0
    for (c, r) in otras:
        sube = c[1] - q[1]
        if sube < 0.25 * r[1] or sube > 2.0:
            continue
        e = math.hypot((q[0] - c[0]) / r[0], (q[2] - c[2]) / r[2])
        if e < 1.0:
            peor = max(peor, min(1.0, (1.0 - e) / 0.4))
    return peor


CARA = 32.0                     # grados sobre la horizontal a los que mira la cara de cada mano de las gradas
COLUMNA = 1.5                   # separación entre manos de una misma fila, en radios de mano (0,43 m): se montan un quinto
HACIA_FUERA = 0.4               # cuánto se vuelven las manos hacia el eje corto de la mata (hacia fuera y hacia dentro de la copa)
GRADA = (0.30, 0.22)            # lo que cada grada se mete hacia el centro y lo que sube sobre la de delante (m)


def mata_flor(p, base, e1, e2, arriba, radios, semilla, zona="templada", otras=(), radio=RADIO_MANO, nivel=0, cuenta=None):
    """Una almohadilla de la copa: una mata de manos de flor en gradas. `base`, el centro de su borde (donde nacen las
    manos del faldón); `e1` y `e2`, sus dos ejes tendidos; `arriba`, su normal (algo vencida hacia fuera de la copa);
    `radios` = (a, b): hasta dónde llegan las yemas a lo largo de `e1` y de `e2`.

    En la pintura una mata son pocas manos grandes, de cara, en dos o tres filas: la de abajo con los dedos hacia abajo,
    las de arriba con los dedos hacia arriba, y cada una tapa un tercio de su vecina. Aquí eso se hace para cualquier
    lado, no para una cámara:
      · cuerpo: un tambor cerrado y en sombra (FlorSombra) que llena el centro; de él solo se ven rendijas entre mano
        y mano. No llega a las yemas: por fuera de él, entre dedo y dedo se ve el fondo;
      · faldón: una fila de manos alrededor del pie del tambor, una cada 0,43 m, con los dedos hacia fuera y hacia
        abajo; doradas (FlorDorada) en las matas bajas o de junto a la cruz, blancas con las normales hacia abajo en las
        demás (el juego las da un punto más rosadas que las de arriba);
      · gradas: de una a tres filas por encima, cada una 0,30 m más adentro y 0,22 más arriba, con los dedos hacia
        arriba; la última, casi de pie: sus dedos son el borde de arriba de la mata;
      · entre el faldón y la primera grada, pegada al tambor, una fila de manos en el tono medio con los dedos de lado:
        las manos «de detrás», que tapan casi todo el tambor;
      · en el centro, dos o tres manos medio levantadas que cierran la mata por arriba;
      · sueltas: dos manos en cada punta del eje largo, con los dedos hacia fuera.
    Todas las manos de las filas miran hacia SU lado de la mata, `CARA` grados sobre la horizontal: la cámara de la
    pintura mira con 20° y la de juego con 35°, así que las del lado de quien mira se ven de lleno, sea cual sea ese lado
    (las de los costados, vistas de canto, se vuelven algo hacia el eje corto: `HACIA_FUERA`). El tono va por fila, no
    por mano. Ninguna mano mira a una cámara: de lado y por detrás la mata es igual.
    `zona`: «calida», «templada» o «fria», la paleta de la mata (`PALETAS`). `otras`: las demás matas [(centro, (rx, ry, rz))]: no se ponen manos
    dentro de ellas, y lo que queda debajo de otra pierde las gradas. `nivel`: 0, la mata entera (las medidas en la
    pintura); 1, más rala, con la fila de detrás en pico y sin sueltas (las del dorso); 2, solo faldón y una grada, en
    pico (las de dentro de la copa, que se ven a trozos entre las demás). `cuenta`: diccionario donde suma manos por
    fila. Devuelve los triángulos."""
    rng = random.Random(semilla * 7919 + 61)
    c = Vector(base)
    n = Vector(arriba).normalized()
    e1 = Vector(e1)
    e1 = (e1 - n * e1.dot(n)).normalized()
    e2 = Vector(e2)
    e2 = e2 - n * e2.dot(n) - e1 * e2.dot(e1)
    e2 = e2.normalized() if e2.length > 1e-4 else n.cross(e1).normalized()
    a, b = radios[0], radios[1]
    ancho = 0.5 * (a + b)
    feston = _festones(semilla, 0.6)
    antes = len(p.bm.faces)
    cuenta = cuenta if cuenta is not None else {}
    pal = PALETAS[zona]
    # El pie del tambor: las palmas del faldón nacen ahí, y sus yemas llegan a los semiejes medidos.
    pa, pb = max(0.28, a - 0.62 * radio), max(0.28, b - 0.62 * radio)
    # Gradas: (lo que se mete, altura) de cada fila de arriba, mientras quede sitio.
    gradas = [(0.08, GRADA[1] + 0.03)]
    while min(pa, pb) - gradas[-1][0] - GRADA[0] > 0.20 and len(gradas) < (3 if nivel < 2 else 1):
        gradas.append((gradas[-1][0] + GRADA[0], gradas[-1][1] + GRADA[1]))
    cima = gradas[-1][1] + 0.10
    nc_arriba = c - n * (1.0 * ancho)
    nc_sombra = c + n * (2.5 * max(a, b))
    nc_abajo = c + n * (0.8 * ancho + cima)

    def en_planta(al, ra, rb):
        return e1 * (math.cos(al) * ra) + e2 * (math.sin(al) * rb)

    # ---- Cuerpo: tambor cerrado, en sombra. Panza dorada donde llega la luz de abajo.
    lados = 8
    fase = rng.uniform(0.0, 2.0 * math.pi)
    angulos = [fase + 2.0 * math.pi * (i + rng.uniform(-0.15, 0.15)) / lados for i in range(lados)]
    pie = [c + en_planta(al, pa * 0.82, pb * 0.82) * feston(al) - n * 0.06 for al in angulos]
    k_alto = max(0.35, (min(pa, pb) - gradas[-1][0] - 0.08) / min(pa, pb))
    hombro = [c + en_planta(al, pa * k_alto, pb * k_alto) * feston(al) + n * (cima - 0.06) for al in angulos]
    verts = pie + hombro + [c + n * (cima + 0.04)]
    caras = []
    for i in range(lados):
        j = (i + 1) % lados
        caras += [[i, j, lados + j], [i, lados + j, lados + i], [lados + i, lados + j, 2 * lados]]
    medio = pal["detras"]
    malla_tintas(p, verts, caras, [SOMBRA, SOMBRA, medio] * lados, nc_arriba, nc_sombra)
    panza = pal["panza"]
    malla_tintas(p, pie + [c - n * 0.20], [[i, (i + 1) % lados, lados] for i in range(lados)], [panza] * lados, nc_abajo, nc_sombra)

    def fila(nombre, mete, sube, apunta_a, tinta, k_radio=1.0, roma=True, paso=COLUMNA, luz=nc_arriba, alta=False, media=False,
             cara=CARA, otra=None, falta=0.0, tope=None):
        """Una fila de manos alrededor de la mata, `mete` metros hacia dentro del pie y a la altura `sube`. `apunta_a`:
        −1 dedos abajo, +1 arriba, 0 de lado. Con `media`, pegada al tambor (es la fila de detrás). `otra`: (tinta,
        cuántas de cada diez la llevan), para que dos manos vecinas no sean siempre del mismo tono. `falta`: qué parte
        de las manos no se pone (la mata no es una rueda: le faltan manos y las que hay no están a la misma distancia)."""
        ra, rb = max(0.12, pa - mete), max(0.12, pb - mete)
        per = math.pi * (3.0 * (ra + rb) - math.sqrt((3.0 * ra + rb) * (ra + 3.0 * rb)))
        cuantas = max(3, int(round(per / (paso * radio * k_radio))))
        if tope:
            cuantas = min(cuantas, tope)
        fase = rng.uniform(0.0, 2.0 * math.pi)
        for i in range(cuantas):
            al = fase + 2.0 * math.pi * (i + rng.uniform(-0.2, 0.2)) / cuantas
            fuera = en_planta(al, rb, ra).normalized()                      # la normal de la elipse en ese punto
            sale = 0.0 if media else rng.uniform(-0.05, 0.18)
            pos = c + en_planta(al, ra, rb) * feston(al) + fuera * sale + n * (sube + rng.uniform(-0.07, 0.07))
            # Las matas son pisos tendidos a lo largo del contorno de la copa y se miran sobre todo de través: las manos
            # de los extremos se vuelven un poco hacia el eje corto, para que desde fuera de la copa no queden de canto.
            fuera = (fuera + e2 * (HACIA_FUERA * (1.0 if fuera.dot(e2) >= 0.0 else -1.0))).normalized()
            fuera = girar(fuera, n, rng.uniform(-20.0, 20.0))
            ca = math.radians(cara + rng.uniform(-12.0, 12.0))
            mira = fuera * math.cos(ca) + n * math.sin(ca)
            arriba_en_plano = (n - mira * n.dot(mira)).normalized()
            if apunta_a == 0:
                apunta = n.cross(fuera) * rng.choice((-1.0, 1.0)) + arriba_en_plano * rng.uniform(-0.4, 0.4)
            else:
                apunta = girar(arriba_en_plano * apunta_a, mira, rng.uniform(-35.0, 35.0))
            talla = rng.uniform(0.82, 1.14)
            # El tono va por fila (por altura en la mata), como en la pintura; solo alguna mano suelta lleva otro. Con un
            # tono distinto en cada mano vecina la mata se vuelve un mosaico.
            esta = otra[0] if (otra is not None and rng.random() < otra[1]) else tinta
            if rng.random() < falta:
                continue
            if any(_dentro(pos, o, 0.75) for o in otras):
                continue
            if alta and _tapada(pos, otras) > 0.35:
                continue
            mano(p, pos + mira * (0.02 if media else 0.07), mira, apunta, radio * k_radio * talla, esta, luz,
                 nc_sombra, rng, dedos=rng.choice((5, 6, 6, 7)) if roma else rng.choice((5, 6)), copa=0.10, caida=0.16, corta=0.36,
                 roma=roma, abre=rng.uniform(245.0, 295.0))
            cuenta[nombre] = cuenta.get(nombre, 0) + 1

    paso = (COLUMNA, 1.8, 2.0)[nivel]
    # El faldón mira más de frente (20°): las manos del lado de atrás, que asoman por encima de la mata, se ven así como
    # manos y no como láminas de canto.
    fila("faldon", 0.0, 0.0, -1, pal["faldon"], luz=nc_abajo, falta=0.12, otra=(pal["otra"], 0.15),
         paso=paso, roma=nivel < 2, cara=20.0)
    if nivel < 2:
        # La fila de detrás tapa casi todo el tambor: de él solo quedan a la vista rendijas, que son la sombra entre manos.
        fila("detras", 0.05, 0.13, 0, medio, k_radio=1.05, paso=1.5 if nivel == 0 else 2.0, media=True, roma=nivel == 0)
    for k, (mete, sube) in enumerate(gradas):
        # La grada de arriba, más de pie: sus dedos son el borde de arriba de la mata.
        # Y más rala (una cada 0,55 m): entre mano y mano de la última fila se ve el cielo, como en el borde pintado.
        ultima = k == len(gradas) - 1
        fila("grada", mete, sube, 1, pal["frente"], alta=True, otra=(medio, 0.15), falta=0.12, cara=18.0 if ultima else CARA,
             paso=max(paso, 1.9) if ultima else paso, roma=nivel < 2)
        if k > 0 and nivel == 0:
            # En las matas grandes, otra fila de detrás entre grada y grada: tapa la ladera del tambor.
            fila("detras", mete - 0.5 * GRADA[0], sube - 0.5 * GRADA[1] + 0.02, 0, medio, k_radio=1.05, paso=1.6, media=True, alta=True)
    if nivel < 2:
        # Y en el centro, dos o tres manos medio levantadas que tapan la tapa del tambor para quien mira desde arriba.
        fila("centro", min(pa, pb) - 0.13, cima + 0.02, 1, pal["frente"], alta=True, paso=1.2, cara=52.0, tope=3 if nivel == 0 else 2)
    # ---- Sueltas: dos manos en cada punta del eje largo, con los dedos hacia fuera, una mirando a cada lado. Son las
    # que en la pintura alargan la mata por los extremos; sin ellas la mata es una bola.
    for lado in ((-1.0, 1.0) if nivel == 0 else ()):
        for mira_a in (-1.0, 1.0):
            if rng.random() < 0.2:
                continue
            pos = c + e1 * (lado * (pa + rng.uniform(0.08, 0.26))) + e2 * (mira_a * pb * rng.uniform(0.1, 0.5)) + n * rng.uniform(0.0, 0.3)
            if any(_dentro(pos, o, 0.75) for o in otras):
                continue
            ca = math.radians(rng.uniform(15.0, 40.0))
            mira = (e2 * mira_a * math.cos(ca) + n * math.sin(ca) + e1 * (lado * 0.25)).normalized()
            apunta = girar(e1 * lado, mira, rng.uniform(-40.0, 40.0))
            mano(p, pos, mira, apunta, radio * rng.uniform(0.85, 1.1), pal["frente"] if rng.random() < 0.6 else medio, nc_arriba, nc_sombra, rng,
                 dedos=rng.choice((5, 6)), copa=0.10, caida=0.16, corta=0.36, abre=rng.uniform(245.0, 290.0))
            cuenta["sueltas"] = cuenta.get("sueltas", 0) + 1
    # ---- Debajo: manos boca abajo que tapan la panza (a pie, desde debajo de la copa, no se ve un plano liso).
    fase = rng.uniform(0.0, 2.0 * math.pi)
    debajo = 3 if nivel < 2 else 2
    for i in range(debajo):
        al = fase + 2.0 * math.pi * i / debajo
        fuera = en_planta(al, 1.0, 1.0).normalized()
        pos = c + en_planta(al, pa * 0.35, pb * 0.35) - n * (0.22 + 0.03 * (i % 2))
        if any(_dentro(pos, o, 0.75) for o in otras):
            continue
        mano(p, pos, (-n + fuera * 0.3).normalized(), fuera, radio * 1.3, panza, nc_abajo, nc_sombra, rng,
             dedos=5, copa=0.12, caida=0.2, roma=False, abre=320.0)
        cuenta["debajo"] = cuenta.get("debajo", 0) + 1
    return len(p.bm.faces) - antes


ALTO_MATA = 0.72                # alto de una mata de faldón y una grada, de yema a yema (m)


def medidas_nuevas(al):
    """De la almohadilla de la ronda 5 (centro en la envolvente, semiejes a y b, 0,56 m de grueso) a la mata nueva. El
    ancho es el medido. El fondo no: la ronda 5 lo sacó del alto pintado suponiendo 0,56 m de grueso, y la mata nueva es
    más alta (0,72 m o más), así que con ese fondo se vería más alta que la pintada: se vuelve a sacar del alto pintado
    (visto con 20° de picado: alto visto = 0,94 · alto + 0,68 · fondo/2 · 2), sin bajar de 0,45 m ni pasar del anterior."""
    b = al["b"]
    if al["pintada"]:
        b = max(0.45, min(b, (al["alto_visto"] - 0.94 * ALTO_MATA) / 0.68))
    base = al["c"] - al["arriba"] * 0.08
    return base, (al["a"], b)


def como_otra(al):
    """La mata como elipsoide alineado con los ejes, para las pruebas de «dentro de otra» y «tapada por otra»."""
    base, (a, b) = medidas_nuevas(al)
    centro = base + Vector((0.0, 0.15, 0.0))
    if al["pintada"]:
        return (tuple(centro), (a, 0.45, b))
    m = 0.5 * (a + b)
    return (tuple(centro), (m, 0.45, m))


def calor_de(al):
    """Cuánto dorado lleva la mata por debajo (0–1). En la pintura el faldón es dorado junto a la cruz (`tono_luz`, como
    en la ronda 5) y en la mitad baja de la copa por delante, hasta las puntas de los lados: ahí lo alumbra desde abajo
    el resplandor de la arena. Lo segundo se saca de las propias luces de la escena (las del árbol y las de la arena,
    con la atenuación del sombreador): con FlorDorada donde no llegan sale pardo, no dorado."""
    q = al["c"] + SITIO
    total = 0.0
    for k, (pos, _color, intensidad, alcance) in enumerate(PUNTUALES):
        if k == 3:                      # la luz alta sobre la copa es fría
            continue
        d2 = (Vector(pos) - q).length_squared
        ventana = max(0.0, 1.0 - (d2 / (alcance * alcance)) ** 2) ** 2
        total += intensidad * min(1.0, ventana / max(d2, 1e-6))
    baja = 1.0 - _suave(5.4, 6.4, al["c"].y)
    return max(al["tono"], baja * _suave(0.15, 0.55, total))


def frio_de(al):
    """Cuánto lila lleva la mata (0–1): los lados de la copa desde unos 4 m del eje, y antes por la izquierda (medido en
    Unity contra la pintura: a x = −4 la copa pintada ya es lila, (216, 192, 231); a x = +4, todavía blanca rosada)."""
    c = al["c"]
    return _suave(0.45, 0.85, math.hypot((c.x - 1.0) / 7.0, c.z / 5.6))


def zona_de(al):
    """La paleta de la mata: cálida donde llega la luz del tronco o el resplandor de la arena, fría en el borde de fuera,
    templada (blanca rosada) en lo demás. El corte va por mata, corrido al azar para que no dibuje una raya."""
    u = random.Random(al["k"] * 31 + 7).uniform(-0.12, 0.12)
    c = al["c"]
    # Visto en Unity contra la pintura: el crema no sube de unos 7,5 m ni llega al borde de la derecha (como en corazon_arbol.py).
    calor = (calor_de(al) - 0.3 * max(0.0, c.y - 6.6)) * (1.0 - _suave(5.5, 7.5, c.x))
    if calor + u > 0.62:
        return "calida"
    return "fria" if frio_de(al) + u > 0.5 else "templada"


def almohadilla_nueva(p, al, todas=(), cuenta=None):
    """La almohadilla `al` de la lista de la copa, hecha como mata de manos. Devuelve sus triángulos."""
    base, radios = medidas_nuevas(al)
    otras = [como_otra(o) for o in todas if o is not al and (o["c"] - al["c"]).length < 3.2]
    # Las de dentro de la copa (bajo los pisos altos) ya no van enteras en sombra: cada mata nueva trae su propia sombra
    # (el tambor), y lo que la pintura enseña entre los pisos de arriba son más manos encendidas, no una masa lila.
    nivel = 0 if al["pintada"] else (2 if al.get("dentro") else 1)
    return mata_flor(p, base, al["e1"], al["e2"], al["arriba"], radios, semilla=600 + al["k"], zona=zona_de(al), otras=otras,
                     radio=RADIO_MANO * (1.0, 1.08, 1.15)[nivel], nivel=nivel, cuenta=cuenta)


def ramilla(p, puntos, r0, r1, mat="CortezaMedia", lados=5):
    tubo(p, [tuple(q) for q in puntos], [r0, r1], mat, pasos=3, segmentos=lados)


# Ramas a la vista entre los pisos, medidas en la pintura (píxeles): las de RAMAS_A_LA_VISTA de corazon_arbol.py que caen
# en las dos zonas de prueba.
RAMAS_PRUEBA = [
    [(770, 80), (760, 62), (745, 55)], [(770, 80), (785, 62), (800, 55)], [(765, 200), (760, 165), (757, 150), (765, 110), (770, 80)],
    [(757, 150), (740, 135), (728, 125), (705, 115)], [(705, 115), (680, 105), (660, 98)], [(840, 105), (860, 95), (885, 90)],
    [(813, 185), (825, 160), (830, 130), (840, 105)],
    [(635, 215), (620, 212), (582, 201), (545, 192), (505, 190)], [(505, 190), (480, 200), (455, 205)],
    [(540, 222), (560, 240), (575, 255)], [(582, 201), (570, 180), (560, 165)],
    # La rama grande de la izquierda, de la que cuelga el lóbulo bajo (medida en la pintura para esta prueba).
    [(690, 262), (640, 258), (590, 262), (545, 258), (505, 248), (470, 246), (440, 238)],
]


def ramas_de_prueba(p, recorte, margen=30):
    """Las ramas medidas que pasan por el recorte, 0,36 m por delante de la envolvente, como en la ronda 5."""
    w, h, x, y = recorte
    rng = random.Random(60411)
    for k, linea in enumerate(RAMAS_PRUEBA):
        if not any(x - margen <= px <= x + w + margen and y - margen <= py <= y + h + margen for (px, py) in linea):
            continue
        medidos = []
        for (px, py) in linea:
            q, _h = sitio_pintado(px, py)
            medidos.append(de_pintura(px, py, q.z - 0.36) - Vector((0.0, 0.15, 0.0)))
        ctrl = [medidos[0]]
        for qa, qb in zip(medidos, medidos[1:]):
            d = qb - qa
            lado = Vector((-d.y, d.x, 0.0))
            lado = lado.normalized() if lado.length > 1e-3 else Vector((1.0, 0.0, 0.0))
            ctrl += [qa.lerp(qb, 0.5) + lado * (rng.uniform(-0.16, 0.16) * d.length), qb]
        gruesa = k == len(RAMAS_PRUEBA) - 1
        ramilla(p, ctrl, 0.17 if gruesa else 0.105, 0.08 if gruesa else 0.04, mat="CortezaMedia", lados=8 if gruesa else 5)


# ================================================================ 5. Zonas de prueba, vistas y montajes

MATERIALS.update({
    "CortezaBlanca": corazon_flor.srgb(206, 176, 172), "CortezaMedia": corazon_flor.srgb(158, 124, 132),
    "CortezaSombra": corazon_flor.srgb(88, 64, 84),
})

# Recorte de la pintura (w, h, x, y) de cada zona, su aumento, y el cuadro de la cámara de juego (ancho y alto en metros).
ZONAS = {
    "arriba": dict(recorte=(200, 100, 685, 12), escala=4, cuadro=(6.6, 4.4), titulo="zona de arriba de la copa"),
    "bajo_izq": dict(recorte=(250, 135, 392, 192), escala=4, cuadro=(8.0, 5.0), titulo="lóbulo bajo de la izquierda"),
}
# Almohadillas que se sacan solas: su recorte y su aumento.
SOLAS = {
    "a14": dict(recorte=(76, 52, 390, 188), escala=8, cuadro=(3.2, 2.6), titulo="a14, borde de la izquierda (fría)"),
    "a21": dict(recorte=(104, 76, 484, 254), escala=8, cuadro=(3.8, 3.0), titulo="a21, lóbulo bajo de la izquierda (cálida)"),
}
CONTEXTO_R5 = ("Corazon_Arbol_Tronco", "Corazon_Arbol_Raices_Fondo", "Corazon_Arbol_Grieta", "Corazon_Arbol_Enredadera")


def en_recorte(al, recorte, margen=0):
    px, py = (al["px"], al["py"]) if al["pintada"] else a_pintura(al["c"])
    w, h, x, y = recorte
    return x - margen <= px <= x + w + margen and y - margen <= py <= y + h + margen


def pieza_de(nombre, lista, todas, nueva, recorte=None):
    """Una pieza con las almohadillas de `lista`, nuevas o como en la ronda 5, y las ramas de prueba del recorte."""
    p = piece(nombre)
    tris, cuenta = {}, {}
    for al in lista:
        tris[al["nombre"]] = almohadilla_nueva(p, al, todas, cuenta) if nueva else almohadilla_ronda5(p, al)
    if recorte:
        ramas_de_prueba(p, recorte)
    return p, tris, cuenta


def dos_vistas(escena, objetos, datos, centro, base, aumento=2, tabla=None):
    """`objetos` con la cámara de la pintura (su recorte) y con la de juego. Devuelve las dos rutas."""
    solo(objetos)
    hornea(objetos, tabla)
    camara_pintura(escena, datos["recorte"], datos["escala"])
    r1 = base + "_pintura.png"
    saca(escena, r1, alto_imagen=ALTO * datos["escala"])
    camara_juego(escena, centro, *datos["cuadro"], aumento=aumento)
    r2 = base + "_juego.png"
    saca(escena, r2, alto_imagen=1080 * aumento)
    return r1, r2


def montaje(salida, pint, nueva, vieja, titulo, datos, pie_nueva, pie_vieja):
    w, h, x, y = datos["recorte"]
    e = datos["escala"]
    ancho = w * e
    fila1 = [*rotulo(pint, f"pintura, {titulo} ({w}x{h}+{x}+{y}, a {e}×)", ancho=ancho),
             *rotulo(nueva[0], f"ronda 6 con su tabla de Unity (emulación), cámara de la pintura (20°). {pie_nueva}", ancho=ancho),
             *rotulo(vieja[0], f"ronda 5 con su tabla (la de Unity), misma cámara. {pie_vieja}", ancho=ancho)]
    medio = (3 * ancho + 2 * 8) // 2 - 4
    fila2 = [*rotulo(nueva[1], "ronda 6, cámara de juego (35°, ortográfica, contorno a tinta)", ancho=medio),
             *rotulo(vieja[1], "ronda 5, cámara de juego", ancho=medio)]
    magick("(", *fila1, "-bordercolor", "#1c1c22", "-border", "4x4", "+append", ")",
           "(", *fila2, "-bordercolor", "#1c1c22", "-border", "4x4", "+append", ")",
           "-background", "#1c1c22", "-gravity", "center", "-append", "-quality", "90", salida)
    print(f"[cmp] {salida}")


def modo_comparaciones(carpeta, que):
    """Las almohadillas solas (`que` = «almohadilla») o las zonas («grupos»), con las dos cámaras: la ronda 6 con la tabla
    de colores que quedó en Unity y la ronda 5 con la que tenía (la suya)."""
    todas = lista_de_la_copa()
    por_nombre = {al["nombre"]: al for al in todas}
    r5 = importa_ronda5()
    contexto = [r5[n] for n in CONTEXTO_R5 if n in r5]
    escena = prepara_escena()
    vistas = os.path.join(carpeta, "vistas")
    os.makedirs(vistas, exist_ok=True)
    propuesta = tabla_ronda6()
    casos = []
    if que == "almohadilla":
        for nombre, datos in SOLAS.items():
            casos.append((f"almohadilla_{nombre}", datos, [por_nombre[nombre]], None, [], datos["titulo"]))
    else:
        for nombre, datos in ZONAS.items():
            lista = [al for al in todas if en_recorte(al, datos["recorte"], 45 if al["pintada"] else 30)]
            casos.append((f"grupo_{nombre}", datos, lista, datos["recorte"], contexto, datos["titulo"]))
    hechos = []
    for (nombre, datos, lista, recorte, fondo_objs, titulo) in casos:
        pintadas = [al for al in lista if al["pintada"]]
        dentro = [al for al in pintadas if en_recorte(al, datos["recorte"])] or pintadas
        centro = sum((al["c"] for al in dentro), Vector()) / len(dentro) + SITIO
        aumento = 3 if not recorte else 2
        pn, tn, cuenta = pieza_de(f"Proto6_{nombre}", lista, todas if recorte else (), True, recorte)
        pv, tv, _c = pieza_de(f"Ronda5_{nombre}", lista, todas, False, recorte)
        on, ov = a_objeto(pn), a_objeto(pv)
        nueva = dos_vistas(escena, [on] + fondo_objs, datos, centro, os.path.join(vistas, f"{nombre}_ronda6"), aumento, tabla=propuesta)
        vieja = dos_vistas(escena, [ov] + fondo_objs, datos, centro, os.path.join(vistas, f"{nombre}_ronda5"), aumento)
        pint = recorte_pintura(datos["recorte"], datos["escala"], os.path.join(vistas, f"{nombre}_pintura.png"))
        n_p, n_o = len(pintadas), len(lista) - len(pintadas)
        cuantas = f"{n_p} almohadilla{'s' if n_p > 1 else ''}" + (f" medidas y {n_o} de dorso o de dentro" if n_o else "")
        montaje(os.path.join(carpeta, f"cmp_{nombre}.jpg"), pint, nueva, vieja, titulo, datos,
                f"{cuantas}, {sum(tn.values())} tri", f"{sum(tv.values())} tri")
        print(f"[proto] {nombre}: {cuantas}; ronda 6 {sum(tn.values())} triángulos {dict(cuenta)}; ronda 5 {sum(tv.values())}")
        for al in lista:
            print(f"[proto]   {al['nombre']:8s} c ({al['c'].x:+.1f}, {al['c'].y:.1f}, {al['c'].z:+.1f}) a {al['a']:.2f} b {al['b']:.2f} "
                  f"calor {calor_de(al):.2f} frío {frio_de(al):.2f} {zona_de(al):8s}: ronda 6 {tn[al['nombre']]:5d}  ronda 5 {tv[al['nombre']]:5d}")
        hechos += [on, ov]
    return hechos


def modo_manos(carpeta):
    """La pieza mínima: seis manos de cara, a la misma escala que un recorte de la pintura a 8× (316 px por metro),
    para comparar la forma del dedo y de la mano sin nada más."""
    recorte = (76, 52, 390, 188)
    p = piece("Proto6_manos")
    rng = random.Random(7)
    centro = Vector((-8.9, 5.0, 0.4))
    nc = centro + Vector((0.0, 0.0, 3.0))
    k = 0
    for fila_, (y, tinta) in enumerate(((0.36, BLANCO), (-0.30, ROSA))):
        for col in range(3):
            pos = centro + Vector((-0.62 + 0.62 * col, y, 0.0))
            apunta = girar(Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, -1.0)), (-50.0, 10.0, 60.0)[col] + 180.0 * fila_)
            mano(p, pos, Vector((0.0, 0.0, -1.0)), apunta, RADIO_MANO * (0.85, 1.0, 1.14)[col], tinta, nc, nc, rng,
                 dedos=(5, 6, 7)[(col + fila_) % 3], copa=0.10, caida=0.16, corta=0.36, abre=(250.0, 270.0, 295.0)[col])
            k += 1
    o = a_objeto(p)
    escena = prepara_escena()
    solo([o])
    hornea([o], con_sombra=False)
    vistas = os.path.join(carpeta, "vistas")
    os.makedirs(vistas, exist_ok=True)
    w, h = 76 * 8, 52 * 8
    datos = bpy.data.cameras.new("Frente")
    datos.type = "ORTHO"
    datos.ortho_scale = w / (8.0 * F / 149.0)
    cam = bpy.data.objects.new("Frente", datos)
    escena.collection.objects.link(cam)
    cam.location = U(*(centro + SITIO + Vector((0.0, 0.0, -50.0))))
    cam.rotation_euler = (math.radians(90.0), 0.0, math.radians(180.0))
    escena.camera = cam
    escena.render.use_border = False
    escena.render.resolution_x, escena.render.resolution_y = w, h
    ruta = os.path.join(vistas, "manos_de_cara.png")
    saca(escena, ruta, alto_imagen=1080 * 3)
    pint = recorte_pintura(recorte, 8, os.path.join(vistas, "manos_pintura.png"))
    magick(*rotulo(pint, "pintura a 8× (316 px por metro)", ancho=w), *rotulo(ruta, "seis manos del prototipo, de cara, a la misma escala", ancho=w),
           "-bordercolor", "#1c1c22", "-border", "4x4", "+append", "-quality", "90", os.path.join(carpeta, "cmp_mano.jpg"))
    bpy.data.objects.remove(o, do_unlink=True)


def modo_cifras(carpeta):
    """Triángulos por almohadilla y de la copa entera, con las dos recetas, y los del FBX de la ronda 5."""
    todas = lista_de_la_copa()
    lineas = []
    r5 = importa_ronda5()
    total_fbx = 0
    for nombre in sorted(r5):
        t = triangulos(r5[nombre])
        total_fbx += t
        lineas.append(f"FBX ronda 5  {nombre:28s} {t:7d}")
    copa_fbx = sum(triangulos(o) for n, o in r5.items() if "Copa" in n)
    lineas.append(f"FBX ronda 5  total {total_fbx} (tope 170 000); copa (Copa_O + Copa_C + Copa_E) {copa_fbx}; lo demás {total_fbx - copa_fbx}")
    clases = (("medidas en la pintura", lambda al: al["pintada"]), ("del dorso", lambda al: not al["pintada"] and not al.get("dentro")),
              ("de dentro", lambda al: bool(al.get("dentro"))))
    ronda5_total = 0
    for etiqueta, nueva in (("ronda 5 (corazon_flor.almohadilla)", False), ("ronda 6 (mata_flor)", True)):
        p = Piece("_cuenta")
        cuenta, por = {}, {}
        for al in todas:
            por[al["nombre"]] = almohadilla_nueva(p, al, todas, cuenta) if nueva else almohadilla_ronda5(p, al)
        total = sum(por.values())
        lineas.append("")
        lineas.append(f"{etiqueta}: {len(todas)} almohadillas, {total} triángulos" + (f"; manos por capa {dict(cuenta)}" if nueva else ""))
        for nombre, es in clases:
            vals = [por[al["nombre"]] for al in todas if es(al)]
            lineas.append(f"  {nombre:22s} {len(vals):3d} almohadillas: {sum(vals):6d} triángulos; por almohadilla {min(vals)}–{max(vals)}, media {sum(vals) / len(vals):.0f}")
        if nueva:
            resto = copa_fbx - ronda5_total
            lineas.append(f"  ramas y ramillas de la copa en la ronda 5 (copa del FBX − almohadillas): {resto}")
            lineas.append(f"  copa entera estimada: {total} + {resto} = {total + resto}; árbol: {total + resto + total_fbx - copa_fbx} de 170 000")
        else:
            ronda5_total = total
        p.bm.free()
    texto = "\n".join(lineas)
    print(texto)
    with open(os.path.join(carpeta, "cifras.txt"), "w") as f:
        f.write(texto + "\n")


def modo_valida(carpeta):
    """El árbol entero de la ronda 5 con esta emulación, junto a la captura de Unity y a la pintura."""
    piezas = importa_ronda5()
    escena = prepara_escena()
    objetos = [o for n, o in piezas.items() if "Luz" not in n]
    hornea(objetos)
    solo(objetos)
    recorte = (770, 450, 385, 10)
    vistas = os.path.join(carpeta, "vistas")
    os.makedirs(vistas, exist_ok=True)
    camara_pintura(escena, recorte, 2)
    ruta = os.path.join(vistas, "valida_emulacion_ronda5.png")
    saca(escena, ruta, alto_imagen=ALTO * 2)
    w, h, x, y = recorte
    unity = os.path.join(vistas, "valida_unity_ronda5.png")
    magick(CAPTURA_UNITY, "-crop", f"{w}x{h}+{x}+{y}", "+repage", "-filter", "Lanczos", "-resize", "200%", unity)
    pint = recorte_pintura(recorte, 2, os.path.join(vistas, "valida_pintura.png"))
    magick(*rotulo(pint, "pintura (770x450+385+10)", ancho=1100), *rotulo(unity, "ronda 5, captura de Unity (unity-vista-concepto.png)", ancho=1100),
           *rotulo(ruta, "ronda 5, emulación de este guion (sin los volúmenes de luz, sin SSAO ni bloom)", ancho=1100),
           "-background", "#1c1c22", "-append", "-quality", "88", os.path.join(carpeta, "valida_emulacion.jpg"))


def importa_fbx(ruta):
    """Las piezas de un FBX del árbol, puestas en su sitio de la escena."""
    antes = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=ruta)
    nuevos = {}
    for o in [o for o in bpy.context.scene.objects if o not in antes and o.type == "MESH"]:
        _t, rot, esc = o.matrix_world.decompose()
        o.matrix_world = Matrix.Translation(U(*SITIO)) @ rot.to_matrix().to_4x4() @ Matrix.Diagonal(esc.to_4d())
        nuevos[o.name.split(".")[0]] = o
    bpy.context.view_layer.update()
    return nuevos


def modo_arbol(carpeta, fbx):
    """El árbol entero de un FBX de la ronda 6 con su tabla de Unity, junto a la pintura y al de la ronda 5 con la
    suya: cámara de la pintura (zona 770x450+385+10) y cámara de juego. Es la comprobación de antes de ir a Unity."""
    escena = prepara_escena()
    vistas = os.path.join(carpeta, "vistas")
    os.makedirs(vistas, exist_ok=True)
    datos = dict(recorte=(770, 450, 385, 10), escala=2, cuadro=(22.0, 13.0))
    centro = Vector((0.0, 5.4, 0.0)) + SITIO
    rutas = {}
    for clave, ruta, tabla in (("ronda6", fbx, tabla_ronda6()), ("ronda5", FBX_RONDA5, None)):
        piezas = importa_ronda5() if ruta == FBX_RONDA5 else importa_fbx(ruta)
        objetos = [o for n, o in piezas.items() if "Luz" not in n]
        rutas[clave] = dos_vistas(escena, objetos, datos, centro, os.path.join(vistas, f"arbol_{clave}"), aumento=0.7, tabla=tabla)
    pint = recorte_pintura(datos["recorte"], 2, os.path.join(vistas, "arbol_pintura.png"))
    magick("(", *rotulo(pint, "pintura (770x450+385+10)", ancho=1300), *rotulo(rutas["ronda6"][0], "ronda 6 entera, emulación con su tabla de Unity, cámara de la pintura", ancho=1300), "+append", ")",
           "(", *rotulo(rutas["ronda5"][0], "ronda 5, emulación con la tabla de Unity, cámara de la pintura", ancho=1300), *rotulo(rutas["ronda6"][1], "ronda 6, emulación, cámara de juego (35°)", ancho=1300), "+append", ")",
           "-background", "#1c1c22", "-append", "-quality", "88", os.path.join(carpeta, "cmp_arbol_emulado.jpg"))
    print(f"[cmp] {os.path.join(carpeta, 'cmp_arbol_emulado.jpg')}")


# La tabla de las claves de flor que quedó en Unity al cerrar la ronda 6 (SandboxBuilder.CorazonKit.cs, 2026-11-25): color
# base (sRGB 0–255) y emisión (tal cual). `modo_calibra` parte de ella; hay que ponerla al día si cambia allí. Se llegó a
# ella en seis construcciones: la emulación dio el punto de partida y el resto se midió en Unity (clases_copa.py y
# color10.py), porque Unity sale de 20 a 40 niveles más oscuro que la emulación en las flores.
TABLA_RONDA6 = {
    "FlorBlanca": ((160, 149, 128), (0.620, 0.480, 0.440)), "FlorLila": ((70, 66, 76), (0.680, 0.500, 0.700)),
    "FlorCalida": ((110, 98, 82), (0.760, 0.610, 0.330)), "FlorDorada": ((60, 54, 42), (0.800, 0.740, 0.560)),
    "FlorSombra": ((148, 130, 121), (0.270, 0.190, 0.205)),
}


def tabla_ronda6():
    """La tabla de materiales con las claves de flor como quedaron en Unity en la ronda 6. Es la que usan las
    comparaciones del prototipo (la emulación sale algo más clara que Unity con los mismos números)."""
    tabla = {k: dict(v) for k, v in TABLA_UNITY.items()}
    for clave, (base, emision) in TABLA_RONDA6.items():
        tabla[clave]["base"], tabla[clave]["emision"] = tuple(v / 255.0 for v in base), tuple(emision)
    return tabla


# Sitio en el árbol del centro de cada zona de clases_copa.py.
SITIO_ZONA = {"cima": (0.0, 9.0, -1.0), "arriba_izq": (-4.2, 8.0, -1.5), "arriba_der": (3.8, 7.9, -1.5), "centro": (0.5, 6.8, -4.0),
              "borde_izq": (-8.8, 5.2, -0.5), "borde_der": (7.5, 5.3, -1.0), "bajo_izq": (-6.0, 4.4, -4.2), "bajo_der": (4.8, 4.6, -4.5)}
CLAVE_CLASE = {"Sombra↓": ("FlorSombra", _N_ABAJO), "Sombra↑": ("FlorSombra", _N_FRENTE), "Lila": ("FlorLila", _N_FRENTE),
               "Blanca": ("FlorBlanca", _N_FRENTE), "Calida": ("FlorCalida", _N_FRENTE), "Dorada": ("FlorDorada", _N_FALDON)}


def modo_calibra(ruta):
    """Corrige la tabla de la ronda 6 con una medida de Unity (la salida de Art/CorazonBlanco/region/arbol/clases_copa.py).
    La emulación solo pone cuánta luz llega a cada sitio (cuánto cambia el color al cambiar el color base); el error
    de la emulación en cada zona se toma de la medida y se supone que no cambia. Imprime el color base y la emisión
    nuevos de cada clave y lo que se espera en cada zona."""
    import re
    filas = {}
    for linea in open(ruta):
        m = re.match(r"(\w+)\s+(\w+)\s+\(\s*(\d+),\s*(\d+),\s*(\d+)\)\s+\(\s*(\d+),\s*(\d+),\s*(\d+)\).*\s(\S+)\s*$", linea)
        if not m or m.group(9) not in CLAVE_CLASE:
            continue
        clave, normal = CLAVE_CLASE[m.group(9)]
        pint = [int(m.group(k)) for k in (3, 4, 5)]
        unity = [int(m.group(k)) for k in (6, 7, 8)]
        filas.setdefault(clave, []).append((m.group(1), m.group(2), normal, pint, unity))
    for clave, lista in filas.items():
        mat = TABLA_UNITY[clave]
        base0, em0 = lin(np.array(TABLA_RONDA6[clave][0]) / 255.0), np.array(TABLA_RONDA6[clave][1])
        P = np.array([Vector(SITIO_ZONA[z]) + SITIO for (z, _c, _n, _p, _u) in lista])
        N = np.array([Vector(nv).normalized() for (_z, _c, nv, _p, _u) in lista])
        L = luz_del_juego(P, N, lin(np.array(mat["sombra"])), mat["umbral"], mat["rampa"] + 0.015)
        x_pint = _sin_posproceso(lin(np.array([p for (_z, _c, _n, p, _u) in lista]) / 255.0))
        x_unity = _sin_posproceso(lin(np.array([u for (_z, _c, _n, _p, u) in lista]) / 255.0))
        # Lo que Unity pone de más o de menos sobre la cuenta de la emulación, por zona.
        error = x_unity - (base0 * L + em0)
        # Color base de 0,35 como mucho: una clave que solo se ve con luz sale negra o verdosa en el dorso de la copa.
        base, em = ajusta(L, x_pint - error, MATIZ[clave], tope=0.35)
        espera = gam(posprocesa(base * L + em + error)) * 255.0
        print(f"[calibra] {clave}: color base ({', '.join(f'{v * 255:.0f}' for v in gam(base))}) (era {TABLA_RONDA6[clave][0]}), "
              f"emisión ({', '.join(f'{v:.3f}' for v in em)}) (era {TABLA_RONDA6[clave][1]})")
        for (z, c, _n, p, u), e in zip(lista, espera):
            print(f"[calibra]    {z:11s} {c:7s} pintura {tuple(p)}, Unity {tuple(u)} → se espera ({e[0]:.0f}, {e[1]:.0f}, {e[2]:.0f})")


def modo_sonda():
    """De qué color sale cada clave según el sitio y la normal."""
    sitios = [("cima (0, 9,3, −1)", (0.0, 9.3, -1.0)), ("medio oeste (−4, 7, −3)", (-4.0, 7.0, -3.0)),
              ("centro frente (0,5, 6,5, −4)", (0.5, 6.5, -4.0)), ("lóbulo bajo oeste (−7,5, 4,6, −2)", (-7.5, 4.6, -2.0)),
              ("borde oeste (−9, 5, 0)", (-9.0, 5.0, 0.0)), ("dorso (0, 7, 4)", (0.0, 7.0, 4.0))]
    normales = [("arriba", (0, 1, 0)), ("a la cámara 45°", (0, 0.707, -0.707)), ("al sur", (0, 0, -1)),
                ("abajo-sur", (0, -0.707, -0.707)), ("abajo", (0, -1, 0))]
    for nombre, q in sitios:
        print(f"[sonda] {nombre}")
        for clave in ("FlorBlanca", "FlorLila", "FlorCalida", "FlorDorada", "FlorSombra"):
            fila = []
            for _nn, nv in normales:
                c = dibujo(np.array([Vector(q) + SITIO]), np.array([nv], dtype=np.float64), [clave])
                fila.append("(%3d, %3d, %3d)" % tuple(int(round(v * 255)) for v in gam(c[0])))
            print(f"[sonda]   {clave:11s} " + "  ".join(fila))
    print("[sonda]   normales: " + " | ".join(n for n, _v in normales))


def principal():
    args = argv
    if not args:
        raise SystemExit("Uso: ... -- <carpeta de salida> [manos] [almohadilla] [grupos] [cifras] [valida] [sonda]")
    carpeta = os.path.abspath(args[0])
    os.makedirs(carpeta, exist_ok=True)
    modos = args[1:] or ["manos", "almohadilla", "grupos", "cifras"]
    if "sonda" in modos:
        modo_sonda()
    if "valida" in modos:
        modo_valida(carpeta)
    if "manos" in modos:
        modo_manos(carpeta)
    if "cifras" in modos:
        modo_cifras(carpeta)
    for m in modos:
        if m.startswith("calibra="):
            modo_calibra(m.partition("=")[2])
        if m.startswith("arbol"):
            modo_arbol(carpeta, m.partition("=")[2] or os.path.join(RAIZ, "Art/CorazonBlanco/region/fbx/Corazon_Arbol.fbx"))
    guardar = []
    if "almohadilla" in modos:
        guardar += modo_comparaciones(carpeta, "almohadilla")
    if "grupos" in modos:
        guardar += modo_comparaciones(carpeta, "grupos")
    if guardar:
        # El .blend del prototipo: solo las piezas de prueba (ronda 6 y ronda 5), con su color del juego horneado.
        for o in list(bpy.context.scene.objects):
            if o not in guardar:
                bpy.data.objects.remove(o, do_unlink=True)
        for o in guardar:
            o.hide_render = False
        bpy.context.view_layer.material_override = None
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(carpeta, "copa_prototipo_ronda6.blend"))
        print(f"[proto] {os.path.join(carpeta, 'copa_prototipo_ronda6.blend')}")


principal()
