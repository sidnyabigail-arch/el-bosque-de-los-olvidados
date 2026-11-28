#!/usr/bin/env python3
"""Texturas pintadas del Corazón Blanco a partir de su pintura (07-corazon-blanco-v2.png).

Uso, desde la raíz del repositorio:
    python3 Art/scripts/texturas_corazon.py [--solo "Adoquin arena,Sillar anillo"] [--procesos 6]
    python3 Art/scripts/texturas_corazon.py --vistas      # hoja de contacto junto a recortes de la pintura
    python3 Art/scripts/texturas_corazon.py --colores     # color medio que dará cada textura con su luz
    python3 Art/scripts/texturas_corazon.py --muestras    # vuelve a medir los colores de la pintura
    python3 Art/scripts/texturas_corazon.py --salida /tmp/prueba   # sin tocar el proyecto

Hermano de texturas_sumergida.py y texturas_jardin.py, de los que toma las celdas, el trazo de las piedras,
el musgo, la roca y la escritura de PNG. Dibuja una textura repetible por material en
ElBosque/Assets/_Project/Art/Textures/Corazon/<material>.png (tabla del §11 de
Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md). SandboxBuilder.CorazonKit.cs las carga con filtrado trilineal
y fija `_MapScale` con los metros de cada una (MATERIALES de abajo y CorazonMaterials van a la par).

De dónde sale cada cosa:
- Colores: medidos con k-medias (tools/region/muestra.sh) en zonas de la pintura; las zonas están en MUESTRAS.
- Formas: dibujadas a la resolución final, unos 170–256 px por metro: adoquines rectangulares en hiladas con su
  canto claro, juntas de musgo y motas doradas; piedra labrada a pinceladas con muescas y líquenes (los
  sillares del pretil están modelados uno a uno: la textura no les pinta juntas); losas grandes con hierba en
  las juntas; corteza de fibras retorcidas, clara y oscura; hierba con corros, briznas y florecillas; roca
  facetada; musgo de cojines. La pintura tiene de 31 a 50 px por metro: ampliada solo daría manchas.
- Luz: la pintura ya trae la luz pintada y el juego la vuelve a poner. Cada color se divide, en lineal, por la
  luz de SandboxBuilder.CorazonKit.cs (cielo del anochecer frío y tenue más el resplandor cálido de la arena,
  CArenaLight, en la parte que le llega a cada material). Si cambia allí, se cambia LUZ aquí y se vuelve a
  ejecutar. El constructor además tiñe cada textura con el color de su clave dividido por el color medio del
  PNG: así la tabla del constructor manda en el color medio y la textura, en el dibujo.
- Orientación: el PNG se ve como el plano, con el este a la derecha y el norte arriba (el sombreador proyecta
  u = x, v = z en los suelos y v = altura en los muros). Las fibras de las cortezas van a lo alto.
"""

import argparse
import math
import os
import random
import subprocess
import sys
import tempfile
from array import array
from concurrent.futures import ProcessPoolExecutor

sys.dont_write_bytecode = True  # importar a los hermanos no tiene que dejar cachés en Art/scripts
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import texturas_sumergida as ts  # noqa: E402
from texturas_concepto import (a_bytes, azar, campo, fbm, gamma, gradiente, guardar_png, hileras,  # noqa: E402
                               lineal, mezcla, sombreado, suave, voronoi)
from texturas_jardin import celdas_hiladas, cuantil, desvio, elegir, motas, rajas, suavizar  # noqa: E402
from texturas_sumergida import (L_MURO, L_SUELO, color_pieza, oscurecer, pinceladas, pintar_piezas,  # noqa: E402
                                rayitas, regueros)

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SALIDA = os.path.join(RAIZ, "ElBosque", "Assets", "_Project", "Art", "Textures", "Corazon")
CONCEPTO = os.path.join(RAIZ, "Art", "Regions", "conceptos-v1", "07-corazon-blanco-v2.png")
VISTAS = os.path.join(RAIZ, "Art", "CorazonBlanco", "region", "vistas", "texturas")

# ---------- Luz del juego (la de SandboxBuilder.CorazonKit.cs) ----------
# Cielo del anochecer: luz direccional fría y tenue del norte y de arriba; ambiente bajo y azul; tono de sombra
# azul lila. CArenaLight es lo que pone el resplandor del árbol en el suelo de la arena.
CIELO_LUZ, CIELO_INTENSIDAD = (0.63, 0.73, 1.0), 0.34
CIELO, HORIZONTE = (0.05, 0.07, 0.13), (0.04, 0.05, 0.09)      # ya en lineal, como en el constructor
TONO_SOMBRA = (0.6, 0.6, 0.8)
ARENA = (0.87, 0.5, 0.22)
REALCE, AMBIENTE = 1.09, 0.45

_dir = [lineal(c) * CIELO_INTENSIDAD for c in CIELO_LUZ]
_arriba = [d * REALCE + AMBIENTE * c for d, c in zip(_dir, CIELO)]
_sombra = [d * lineal(t) + AMBIENTE * (0.6 * c + 0.4 * h) for d, t, c, h in zip(_dir, TONO_SOMBRA, CIELO, HORIZONTE)]


def _con_arena(base, parte):
    return [b + parte * a for b, a in zip(base, ARENA)]


# Cada material, con la luz de lo que más se ve de él (la misma «pool» que su clave en CorazonMaterials).
LUZ = {
    "arena": _con_arena(_arriba, 1.0),        # suelo de la arena: cielo de lleno y todo el resplandor
    "anillo": _con_arena(_sombra, 0.4),       # caras del anillo que miran a la cámara
    "camino": _con_arena(_arriba, 0.35),      # losas de los caminos, fuera del anillo
    "corteza": _con_arena(_sombra, 0.35),     # tronco del árbol y raíces claras
    "raiz": _con_arena(_sombra, 0.3),         # raíces oscuras
    "hierba": _con_arena(_arriba, 0.2),       # hierba del claro (media distancia)
    "musgo": _con_arena(_arriba, 0.3),
    "sombra": _sombra,                        # rocas y troncos del bosque, lejos del árbol
}

# ---------- Colores de la pintura (07-corazon-blanco-v2.png) ----------
# Zonas medidas (ancho x alto + x + y) con k-medias; ver --muestras.
MUESTRAS = {
    "adoquín (oeste)": "90x40+540+540", "adoquín (este)": "90x40+930+540", "adoquín (sur)": "120x20+640+605",
    "adoquín (detalle)": "60x30+600+560",
    "pretil, cara (oeste)": "80x22+380+575", "pretil, cara (sur)": "60x18+470+612", "pretil, albardilla": "80x10+600+640",
    "losas (entrada)": "40x40+740+960", "losas (junto al gato)": "50x70+748+900", "losas (sendero)": "30x40+1200+620",
    "tronco": "50x70+700+280", "tronco (luz)": "30x40+760+300", "raíz oscura (arco)": "20x30+575+690",
    "hierba (junto al pretil)": "40x16+600+800", "hierba (este)": "30x14+1210+650", "hierba (sombra)": "30x16+1100+742",
    "hierba (cálida)": "30x16+1050+720",
    "roca (orilla)": "50x30+330+760", "ruina (arco este)": "30x20+1075+765", "musgo (roca)": "30x10+140+680",
    "tronco del bosque (este)": "20x60+1400+330", "tronco del bosque (oeste)": "20x60+120+300",
}

# Paletas: color tal como se ve en la pintura; las que llevan pesos son [(color, peso), ...].
# Adoquín de la arena, al resplandor: malva rosado, alguno más gris y alguno más cálido. Media ≈ (151, 122, 121).
ADOQUIN = [((150, 120, 121), 30), ((141, 113, 117), 22), ((160, 128, 125), 18), ((132, 106, 113), 12),
           ((168, 134, 127), 10), ((146, 121, 112), 8)]
ADOQUIN_CLARO, ADOQUIN_CANTO = (180, 146, 140), (212, 176, 164)
ADOQUIN_MANCHA, ADOQUIN_MUESCA = (0.86, 0.84, 0.9), (0.72, 0.7, 0.76)
JUNTA_ADOQUIN, JUNTA_ADOQUIN_FONDO = (92, 74, 80), (64, 52, 60)
# Musgo de las juntas de la arena y de las losas: oliva gris (la pintura no tiene verde vivo).
MUSGO_JUNTA = [(58, 64, 50), (76, 84, 60), (94, 102, 70), (112, 118, 78), (130, 134, 86), (150, 150, 96)]
# Motas doradas del suelo (polen de la copa).
MOTAS_DORADAS = [((236, 196, 104), 50), ((222, 176, 88), 30), ((246, 220, 150), 20)]
# Piedra labrada del pretil, nichos y campanario, en la cara que mira a la cámara: gris lila con pinceladas más
# claras y más oscuras. Media ≈ (123, 105, 98); las juntas las modela el kit.
PIEDRA = [(94, 82, 88), (106, 92, 96), (118, 102, 102), (128, 110, 108), (140, 120, 116), (156, 134, 128)]
PIEDRA_LIQUEN = [(92, 98, 80), (110, 114, 88), (128, 130, 98)]
# Losas grandes de los caminos: lila, con hierba en las juntas. Media ≈ (150, 125, 130).
LOSA = [((150, 125, 132), 30), ((158, 131, 132), 24), ((140, 117, 127), 20), ((164, 138, 136), 14), ((132, 112, 124), 12)]
LOSA_CLARO, LOSA_CANTO = (174, 148, 148), (198, 172, 166)
JUNTA_LOSA, JUNTA_LOSA_FONDO = (88, 92, 70), (64, 70, 56)
# Corteza blanca del árbol y las raíces claras: fibras lila gris con luces cálidas. Media ≈ (160, 128, 124).
CORTEZA_BLANCA = [(96, 74, 86), (124, 96, 100), (146, 114, 114), (166, 132, 128), (190, 154, 146), (218, 182, 170)]
# Raíz oscura del arco, los nichos y la enredadera. Media ≈ (70, 52, 62).
RAIZ_OSCURA = [(34, 26, 34), (48, 36, 44), (62, 46, 54), (76, 57, 64), (94, 72, 78), (120, 94, 98)]
# Hierba del claro: oliva gris con corros azul verdosos y luces cálidas. Media ≈ (126, 120, 96) con resplandor.
HIERBA = [(56, 68, 64), (72, 86, 76), (92, 100, 82), (110, 112, 88), (126, 122, 92), (144, 134, 98), (166, 150, 104)]
FLORES = [((236, 230, 222), 50), ((246, 232, 190), 20), ((200, 176, 228), 18), ((236, 206, 110), 12)]
# Roca de peñas y ruinas, en sombra: gris lila. Media ≈ (96, 86, 98).
ROCA = [(50, 48, 60), (64, 60, 72), (78, 72, 86), (92, 84, 98), (108, 96, 108), (126, 112, 122), (146, 130, 138)]
ROCA_GRIETA, ROCA_LUZ = (38, 36, 48), (170, 152, 158)
# Musgo de cojines de las rocas: oliva gris. Media ≈ (108, 116, 90).
MUSGO = [(56, 62, 50), (72, 80, 60), (90, 98, 72), (106, 114, 84), (122, 128, 92), (140, 142, 100), (160, 158, 112)]
# Troncos del bosque, en sombra: pardo violáceo. Media ≈ (66, 50, 54).
CORTEZA_PARDA = [(30, 24, 30), (42, 33, 38), (56, 43, 48), (70, 53, 56), (86, 66, 68), (106, 82, 82)]

# La roca y el musgo se dibujan con risco() y musgo_aldea() de la aldea, que leen sus paletas del módulo: aquí se
# les ponen las del Corazón (también en los procesos hijos, que importan este módulo).
ts.RISCO, ts.RISCO_GRIETA, ts.RISCO_LUZ = ROCA, ROCA_GRIETA, ROCA_LUZ
ts.MUSGO = MUSGO


# ---------- Suelo de la arena ----------


def adoquin_arena(n, m):
    """Adoquín de la arena: piezas casi cuadradas de 0,34 a 0,56 m en hiladas de 0,36 m a lo largo de x (la cámara de la
    pintura mira 20° hacia abajo y aplasta el fondo a un tercio: los adoquines que se pintan de 2:1 son casi cuadrados) (como en
    la pintura, que las tiende de este a oeste), esquinas romas, malva con una mancha más lila, canto claro hacia
    la cámara, junta oscura fina, musgo que en algunos corros llena la junta y motas doradas de polen."""
    px_m = n / m
    ids, borde = celdas_hiladas(n, hileras(n, 0.36 * px_m, 0.14, 901), (0.34 * px_m, 0.56 * px_m), 902,
                                suavidad=0.035 * px_m, tuerce=desvio(n, m, 903, 0.012), ladeo=0.05)
    R, G, B, piedra = pintar_piezas(n, ids, borde, {
        "metros": m, "color": color_pieza(ADOQUIN, 904, 0.04), "junta": 0.011 * px_m, "bisel": 0.026 * px_m, "trazo": 0.6,
        "junta_color": JUNTA_ADOQUIN, "junta_fondo": JUNTA_ADOQUIN_FONDO, "mancha": ADOQUIN_MANCHA, "mancha_m": 0.18,
        "claro": ADOQUIN_CLARO, "canto": ADOQUIN_CANTO, "luz": L_SUELO, "fuerza": 0.6, "canto_fuerza": 4.5, "piso": 0.86,
        "oclusion": 0.05, "bombeo": 0.06, "bombeo_ancho": 0.12 * px_m, "parte_oscura": 0.12, "parte_clara": 0.1,
        "fuerza_oscura": 0.7, "fuerza_clara": 0.4, "filo": 0.07, "centro": (0.05 * px_m, 0.1 * px_m, 0.08 * px_m, 0.5),
        "musgo": MUSGO_JUNTA, "musgo_junta": 0.22, "musgo_piedra": 0.04, "musgo_ancho": 0.03 * px_m, "musgo_orla": 1.0,
        "musgo_tono": 0.22, "musgo_hueco": 1.4, "musgo_huecos": 0.55, "musgo_roto": 0.4, "musgo_m": 1.2,
    }, 905)
    muescas = rayitas(n, 906, round(m * m * 10), (0.03 * px_m, 0.08 * px_m), 0.0, 0.3, 0.9)
    oscurecer(R, G, B, n, muescas, piedra, ADOQUIN_MUESCA)
    grietas = rajas(n, 907, round(m * m * 0.8), (0.06 * px_m, 0.18 * px_m), 0.6)
    oscurecer(R, G, B, n, grietas, piedra, (0.66, 0.64, 0.7), 0.5)
    motas(R, G, B, n, m, 908, 5.0, (0.008, 0.016), MOTAS_DORADAS)
    return R, G, B


# ---------- Piedra labrada ----------


def piedra_labrada(n, m):
    """Cara de los sillares del pretil, los nichos y el campanario (modelados uno a uno: aquí no hay juntas).
    Gris lila a pinceladas de 5 a 20 cm, más claro arriba de cada pasada, con picaduras y muescas, alguna grieta
    fina, manchas de humedad que bajan y algún liquen oliva."""
    px_m = n / m
    grande = fbm(n, 911, [(max(1, m * 0.6), 0.45), (m * 1.6, 0.35), (m * 4, 0.2)])
    brocha = fbm(n, 912, [(m * 5, m * 2.5, 0.5), (m * 11, m * 5, 0.3), (m * 22, m * 10, 0.2)])
    poro = fbm(n, 913, [(n // 10, 0.5), (n // 4, 0.5)])
    u_osc, u_cla = cuantil(brocha, 0.2), cuantil(brocha, 0.82)
    # Relieve suave de las pasadas: la luz de arriba aclara su borde de arriba.
    altura = array("f", [(b - 0.5) * 0.012 * px_m for b in brocha])
    luz = sombreado(n, altura, L_MURO, 0.6)
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        t = 0.5 + 0.5 * (grande[i] - 0.5) + 0.05 * (poro[i] - 0.5)
        v = brocha[i]
        if v < u_osc:
            t -= 0.16 * suave(u_osc, u_osc - 0.04, v)
        elif v > u_cla:
            t += 0.16 * suave(u_cla, u_cla + 0.04, v)
        f = luz[i]
        t += (f - 1.0) * 0.9
        R[i], G[i], B[i] = gradiente(PIEDRA, t)
    # Humedad que baja desde las juntas de arriba, a trozos.
    mordido = fbm(n, 914, [(m * 6, 0.6), (m * 14, 0.4)])
    mojado, baja = regueros(n, 915, round(m * m * 1.2), (0.2 * px_m, 0.6 * px_m), (0.04 * px_m, 0.1 * px_m), mordido,
                            (0.05, 0.3))
    for i in range(n * n):
        a = mojado[i]
        if a > 0.0:
            k = 1.0 - 0.12 * a * (1.0 - 0.8 * baja[i])
            R[i] *= k
            G[i] *= k
            B[i] *= k * 1.02
    # Líquenes: toques oliva en corros pequeños.
    corros = fbm(n, 916, [(m * 1.5, 0.6), (m * 4, 0.4)])
    u_corro = cuantil(corros, 0.86)
    local = array("f", [0.0 if c < u_corro else 0.3 for c in corros])
    rnd = random.Random(917)
    for _ in range(round(m * m * 140)):
        cx, cy = rnd.uniform(0, n), rnd.uniform(0, n)
        if local[(int(cy) % n) * n + int(cx) % n] <= 0.0:
            continue
        r = rnd.uniform(0.006, 0.016) * px_m
        c = PIEDRA_LIQUEN[rnd.randrange(len(PIEDRA_LIQUEN))]
        for py in range(int(cy - r) - 1, int(cy + r) + 2):
            for px in range(int(cx - r) - 1, int(cx + r) + 2):
                a = max(0.0, min(1.0, r - math.hypot(px + 0.5 - cx, py + 0.5 - cy) + 0.5)) * 0.85
                if a > 0.0:
                    j = (py % n) * n + px % n
                    R[j] += (c[0] - R[j]) * a
                    G[j] += (c[1] - G[j]) * a
                    B[j] += (c[2] - B[j]) * a
    limpio = campo(n, 1.0)
    muescas = rayitas(n, 918, round(m * m * 10), (0.015 * px_m, 0.04 * px_m), 0.0, 0.7, 0.7)
    oscurecer(R, G, B, n, muescas, limpio, (0.84, 0.82, 0.86), 0.5)
    grietas = rajas(n, 919, round(m * m * 0.9), (0.1 * px_m, 0.3 * px_m), 0.55)
    oscurecer(R, G, B, n, grietas, limpio, (0.62, 0.6, 0.66), 0.5)
    # Picaduras oscuras y desportilladuras claras.
    rnd = random.Random(920)
    for cantidad, factor, radio in ((round(m * m * 90), 0.82, (0.003, 0.007)), (round(m * m * 24), 1.14, (0.004, 0.01))):
        for _ in range(cantidad):
            cx, cy, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(*radio) * px_m
            for py in range(int(cy - r) - 1, int(cy + r) + 2):
                for px in range(int(cx - r) - 1, int(cx + r) + 2):
                    a = max(0.0, min(1.0, r - math.hypot(px + 0.5 - cx, py + 0.5 - cy) + 0.5))
                    if a > 0.0:
                        j = (py % n) * n + px % n
                        k = 1.0 + a * (factor - 1.0)
                        R[j] *= k
                        G[j] *= k
                        B[j] *= k
    return R, G, B


# ---------- Losas de los caminos ----------


def losa_camino(n, m):
    """Losas grandes de los caminos: hiladas de 0,65 a 0,95 m con piezas de 0,7 a 1,2 m (las pintadas junto al gato miden
    0,8 × 0,9 m), de esquinas muy romas y
    borde algo mordido, lila con su canto claro, juntas anchas de tierra con hierba y musgo, muescas y motas."""
    px_m = n / m
    ids, borde = celdas_hiladas(n, hileras(n, 0.8 * px_m, 0.18, 931), (0.7 * px_m, 1.2 * px_m), 932,
                                suavidad=0.08 * px_m, tuerce=desvio(n, m, 933, 0.03, (1.5, 5.0)), partidas=0.12, ladeo=0.12)
    R, G, B, piedra = pintar_piezas(n, ids, borde, {
        "metros": m, "color": color_pieza(LOSA, 934, 0.045), "junta": 0.022 * px_m, "bisel": 0.03 * px_m, "trazo": 0.8,
        "junta_color": JUNTA_LOSA, "junta_fondo": JUNTA_LOSA_FONDO, "mancha": (0.88, 0.86, 0.92), "mancha_m": 0.3,
        "claro": LOSA_CLARO, "canto": LOSA_CANTO, "luz": L_SUELO, "fuerza": 0.55, "canto_fuerza": 4.0, "piso": 0.86,
        "oclusion": 0.05, "bombeo": 0.06, "bombeo_ancho": 0.2 * px_m, "parte_oscura": 0.14, "parte_clara": 0.12,
        "fuerza_oscura": 0.7, "fuerza_clara": 0.4, "filo": 0.07,
        "musgo": MUSGO_JUNTA, "musgo_junta": 0.75, "musgo_piedra": 0.05, "musgo_ancho": 0.035 * px_m, "musgo_orla": 2.4,
        "musgo_tono": 0.4, "musgo_hueco": 2.0, "musgo_huecos": 0.7, "musgo_m": 1.4,
    }, 935)
    # Briznas que salen de las juntas.
    rnd = random.Random(936)
    for _ in range(round(m * m * 260)):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        if piedra[(int(y) % n) * n + int(x) % n] > 0.05:
            continue
        largo, ang = rnd.uniform(0.02, 0.06) * px_m, -math.pi / 2 + rnd.uniform(-0.6, 0.6)
        c = gradiente(MUSGO_JUNTA, rnd.uniform(0.35, 0.95))
        for k in range(int(largo / 0.7) + 1):
            f = k * 0.7 / largo
            px, py = x + math.cos(ang) * largo * f, y + math.sin(ang) * largo * f
            j = (int(py) % n) * n + int(px) % n
            a = 0.85 * (1.0 - 0.5 * f)
            R[j] += (c[0] - R[j]) * a
            G[j] += (c[1] - G[j]) * a
            B[j] += (c[2] - B[j]) * a
    muescas = rayitas(n, 937, round(m * m * 8), (0.04 * px_m, 0.12 * px_m), 0.0, 0.4, 1.0)
    oscurecer(R, G, B, n, muescas, piedra, (0.74, 0.72, 0.78))
    grietas = rajas(n, 938, round(m * m * 0.6), (0.15 * px_m, 0.4 * px_m), 0.6)
    oscurecer(R, G, B, n, grietas, piedra, (0.66, 0.64, 0.7), 0.5)
    motas(R, G, B, n, m, 939, 2.5, (0.008, 0.016), MOTAS_DORADAS)
    return R, G, B


# ---------- Cortezas ----------


def fibras(n, m, semilla, por_metro, torsion_m, placas_m, paleta, surco_paleta=0.0, motas_doradas=0.0, musgo=0.0,
           contraste=1.0):
    """Corteza de fibras a lo alto (v): cordones redondeados que se retuercen, con el surco entre ellos más hondo,
    la luz de arriba en su lomo, alguna placa donde los cordones se aplanan, motas doradas y musgo en los surcos.
    `contraste` baja el salto entre surco y lomo: en piezas grandes (el tronco) un surco marcado cada pocos
    centímetros se lee como vetas de tabla."""
    px_m = n / m
    torsion = fbm(n, semilla, [(m * 1.5, max(1, m * 0.6), 0.6), (m * 4, m * 1.5, 0.4)])
    ancho = fbm(n, semilla + 1, [(m * 8, m * 2, 0.6), (m * 18, m * 4, 0.4)])
    placas = fbm(n, semilla + 2, [(m * placas_m, m * 2, 0.6), (m * placas_m * 2, m * 4, 0.4)])
    grano = fbm(n, semilla + 3, [(n // 8, 0.5), (n // 3, 0.5)])
    cuantos = round(m * por_metro)
    altura = campo(n)
    for y in range(n):
        for x in range(n):
            i = y * n + x
            w = (x / n + (torsion[i] - 0.5) * torsion_m / m + (ancho[i] - 0.5) * 0.4 / cuantos) * cuantos
            # Cordón redondeado: medio coseno, con el surco estrecho entre dos cordones.
            perfil = (0.5 - 0.5 * math.cos(2.0 * math.pi * (w % 1.0))) ** 0.6
            perfil = perfil * (0.65 + 0.35 * suave(0.3, 0.65, placas[i]))
            altura[i] = (perfil + 0.12 * (grano[i] - 0.5)) * 0.025 * px_m
    luz = sombreado(n, altura, L_MURO, 0.8)
    tope = 0.025 * px_m
    musgo_c = fbm(n, semilla + 4, [(m * 2, 0.5), (m * 5, 0.3), (m * 11, 0.2)]) if musgo > 0.0 else None
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        h = max(0.0, min(1.0, altura[i] / tope))
        t = surco_paleta + (1.0 - surco_paleta) * (0.52 + contraste * 0.6 * (h - 0.5)) + 0.06 * (grano[i] - 0.5)
        f = luz[i]
        t += (f - 1.0) * 1.2 * contraste
        c = gradiente(paleta, t)
        if musgo_c is not None:
            mm = suave(0.7, 0.78, musgo_c[i]) * suave(0.45, 0.15, h) * musgo
            if mm > 0.0:
                c = mezcla(c, gradiente(MUSGO, 0.2 + 0.5 * grano[i]), mm)
        R[i], G[i], B[i] = c
    if motas_doradas > 0.0:
        motas(R, G, B, n, m, semilla + 5, motas_doradas, (0.006, 0.014), MOTAS_DORADAS)
    return R, G, B


def corteza_blanca(n, m):
    """Corteza del Corazón y de las raíces claras: fibras finas de 4 cm y casi sin contraste (los cordones grandes los
    modela el kit), lila rosado a pinceladas, con motas doradas. Sin bandas: el sombreador proyecta la textura por ejes
    del mundo y en una raíz tendida las fibras quedan a veces de través; con fibras finas y suaves no se leen como
    cebra (lo vio el coordinador en las patas del arco y las raíces del suelo)."""
    R, G, B = fibras(n, m, 941, 24, 0.2, 3, CORTEZA_BLANCA, motas_doradas=0.0, contraste=0.12)
    # Pinceladas grandes y suaves de la corteza pintada: más rosada en unas, más gris lila en otras.
    manchas = fbm(n, 945, [(max(1, m * 0.8), 0.5), (m * 2.2, 0.3), (m * 5, 0.2)])
    for i in range(n * n):
        k = 1.0 + 0.16 * (manchas[i] - 0.5)
        R[i] *= k
        G[i] *= k * (1.0 - 0.02 * (manchas[i] - 0.5))
        B[i] *= k * (1.0 + 0.04 * (manchas[i] - 0.5))
    motas(R, G, B, n, m, 946, 3.0, (0.006, 0.013), MOTAS_DORADAS)
    return R, G, B


def raiz_oscura(n, m):
    """Raíces oscuras del arco, los nichos y la enredadera: fibras de 4,5 cm casi negras, suaves por lo mismo que la corteza clara, con el lomo violáceo."""
    return fibras(n, m, 951, 22, 0.2, 4, RAIZ_OSCURA, contraste=0.3)


def corteza_parda(n, m):
    """Troncos del bosque: cordones anchos pardo violáceo con surcos hondos y musgo en algunos."""
    return fibras(n, m, 961, 6, 0.4, 2.5, CORTEZA_PARDA, musgo=0.8, contraste=0.8)


# ---------- Hierba ----------


def hierba_claro(n, m):
    """Hierba del claro: oliva gris con corros azul verdosos de borde nítido, briznas cortas que apuntan al fondo
    de la pantalla (el norte), matas más oscuras y florecillas blancas, crema, lila y amarillas."""
    px_m = n / m
    rnd = random.Random(971)
    grande = fbm(n, 972, [(max(2, m // 2), 0.4), (m, 0.35), (m * 2.5, 0.25)])
    medio = fbm(n, 973, [(m * 2.5, 0.5), (m * 6, 0.5)])
    fino = fbm(n, 974, [(n // 12, 0.5), (n // 5, 0.5)])
    u_osc, u_cla = cuantil(medio, 0.3), cuantil(medio, 0.8)
    tono = campo(n)
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        t = 0.55 + 0.18 * (grande[i] - 0.5) + 0.06 * (fino[i] - 0.5)
        v = medio[i]
        if v < u_osc:
            t -= 0.16 * suave(u_osc, u_osc - 0.015, v)
        elif v > u_cla:
            t += 0.1 * suave(u_cla, u_cla + 0.015, v)
        tono[i] = t
        R[i], G[i], B[i] = gradiente(HIERBA, t)

    def brizna(x, y, largo, angulo, ancho, tono0, tono1, curva):
        pasos = max(2, int(largo / 0.7))
        for k in range(pasos + 1):
            f = k / pasos
            a = angulo + curva * f
            px, py = x + math.cos(a) * largo * f, y + math.sin(a) * largo * f
            r = ancho * (1.0 - 0.6 * f)
            c = gradiente(HIERBA, tono0 + (tono1 - tono0) * f)
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1):
                    qx, qy = int(px) + ox, int(py) + oy
                    al = max(0.0, min(1.0, r - math.hypot(qx + 0.5 - px, qy + 0.5 - py) + 0.5))
                    if al > 0.0:
                        j = (qy % n) * n + qx % n
                        R[j] += (c[0] - R[j]) * al
                        G[j] += (c[1] - G[j]) * al
                        B[j] += (c[2] - B[j]) * al

    arriba, grosor = -math.pi / 2, px_m / 128
    for _ in range(round(300 * m * m)):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        local = tono[(int(y) % n) * n + int(x) % n]
        oscura = rnd.random() < 0.55
        brizna(x, y, rnd.uniform(0.03, 0.09) * px_m, arriba + rnd.uniform(-0.5, 0.5), rnd.uniform(0.9, 1.4) * grosor,
               local + (-0.36 if oscura else -0.05), local + (-0.14 if oscura else 0.22), rnd.uniform(-0.3, 0.3))
    for _ in range(round(1.2 * m * m)):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        local = tono[(int(y) % n) * n + int(x) % n]
        for _ in range(rnd.randint(7, 12)):
            brizna(x + rnd.uniform(-0.03, 0.03) * px_m, y + rnd.uniform(-0.012, 0.012) * px_m,
                   rnd.uniform(0.06, 0.15) * px_m, arriba + rnd.uniform(-0.75, 0.75), rnd.uniform(1.1, 1.7) * grosor,
                   local - rnd.uniform(0.34, 0.5), local - rnd.uniform(0.02, 0.18), rnd.uniform(-0.4, 0.4))
    # Florecillas: cinco pétalos y botón; pocas, en corros.
    corro = fbm(n, 975, [(m * 1.2, 0.6), (m * 3, 0.4)])
    u_corro = cuantil(corro, 0.6)
    for _ in range(round(m * m * 9)):
        cx, cy = rnd.uniform(0, n), rnd.uniform(0, n)
        if corro[(int(cy) % n) * n + int(cx) % n] < u_corro:
            continue
        color = elegir(FLORES, rnd.random())
        radio = rnd.uniform(0.012, 0.022) * px_m
        giro = rnd.uniform(0, 2 * math.pi)
        for p in range(5):
            a = giro + p * 2 * math.pi / 5
            motas_petalo(R, G, B, n, cx + math.cos(a) * radio * 0.55, cy + math.sin(a) * radio * 0.55, radio * 0.55, color)
        motas_petalo(R, G, B, n, cx, cy, radio * 0.32, (226, 150, 70))
    return R, G, B


def motas_petalo(R, G, B, n, cx, cy, r, color):
    for py in range(int(cy - r) - 1, int(cy + r) + 2):
        for px in range(int(cx - r) - 1, int(cx + r) + 2):
            a = max(0.0, min(1.0, r - math.hypot(px + 0.5 - cx, py + 0.5 - cy) + 0.5))
            if a > 0.0:
                j = (py % n) * n + px % n
                R[j] += (color[0] - R[j]) * a
                G[j] += (color[1] - G[j]) * a
                B[j] += (color[2] - B[j]) * a


# ---------- Roca y musgo (los dibujos de la aldea con las paletas del Corazón) ----------


def roca(n, m):
    """Peñas y ruinas: planos facetados de medio metro, gris lila de la sombra a la luz, con grietas en cuña."""
    return ts.risco(n, m)


def musgo(n, m):
    """Musgo de cojines de las rocas y de los flecos de los muros: oliva gris, con toques claros."""
    return ts.musgo_aldea(n, m)


# ---------- Tabla de materiales ----------
# nombre de archivo: (px de lado, metros que cubre, luz con la que se calibra, dibujo).
# Los metros tienen que coincidir con SandboxBuilder.CorazonMaterials (y con el §11 del plano).

MATERIALES = {
    "Adoquin arena": (512, 3, "arena", adoquin_arena),
    "Sillar anillo": (512, 2, "anillo", piedra_labrada),
    "Losa camino": (512, 3, "camino", losa_camino),
    "Corteza blanca": (512, 2, "corteza", corteza_blanca),
    "Raiz oscura": (256, 1, "raiz", raiz_oscura),
    "Hierba claro": (512, 4, "hierba", hierba_claro),
    "Roca": (512, 3, "sombra", roca),
    "Musgo": (512, 2, "musgo", musgo),
    "Corteza parda": (512, 2, "sombra", corteza_parda),
}


def generar(nombre, salida=SALIDA, vista=None):
    n, metros, luz, dibujo = MATERIALES[nombre]
    R, G, B = dibujo(n, metros)
    r8, g8, b8 = a_bytes(R), a_bytes(G), a_bytes(B)
    # Del color que se ve en la pintura al albedo que, con la luz del juego, da ese color. Con la luz tenue del
    # anochecer los tonos claros pasarían de 1: en ese canal la luz se sube hasta que el más claro quepa. No cambia
    # nada en el juego, porque el constructor tiñe cada textura con el color de su clave dividido por el color medio
    # del PNG (canal a canal y en lineal): solo evita recortar las luces del dibujo.
    luces = [max(l, max(lineal(x / 255) for x in set(v)) / 0.98) for v, l in ((r8, LUZ[luz][0]), (g8, LUZ[luz][1]),
                                                                              (b8, LUZ[luz][2]))]
    saturados = sum(1 for l, l0 in zip(luces, LUZ[luz]) if l > l0)
    tablas = [bytes(min(255, int(255 * gamma(min(1.0, lineal(v / 255) / l)) + 0.5)) for v in range(256)) for l in luces]
    ar, ag, ab = r8.translate(tablas[0]), g8.translate(tablas[1]), b8.translate(tablas[2])
    filas, vistas_ = [], []
    for y in range(n):
        fila = bytearray(3 * n)
        fila[0::3], fila[1::3], fila[2::3] = ar[y * n:(y + 1) * n], ag[y * n:(y + 1) * n], ab[y * n:(y + 1) * n]
        filas.append(bytes(fila))
        if vista:
            v = bytearray(3 * n)
            v[0::3], v[1::3], v[2::3] = r8[y * n:(y + 1) * n], g8[y * n:(y + 1) * n], b8[y * n:(y + 1) * n]
            vistas_.append(bytes(v))
    os.makedirs(salida, exist_ok=True)
    guardar_png(os.path.join(salida, nombre + ".png"), n, filas)
    if vista:
        os.makedirs(vista, exist_ok=True)
        guardar_png(os.path.join(vista, nombre + ".png"), n, vistas_)
    a_lineal = [lineal(v / 255) for v in range(256)]
    visto = [round(255 * gamma(sum(a_lineal[v] for v in c) / len(c))) for c in (r8, g8, b8)]
    return nombre, n, metros, luz, visto, saturados


def muestras():
    for nombre, zona in MUESTRAS.items():
        salida = subprocess.run(["magick", CONCEPTO, "-crop", zona, "+repage", "-kmeans", "4", "-format", "%c",
                                 "histogram:info:-"], capture_output=True, text=True).stdout
        grupos = sorted(((int(l.split(":")[0]), l.split("(")[1].split(")")[0]) for l in salida.splitlines() if "(" in l),
                        reverse=True)
        print(f"{nombre:28} {zona:16} " + " | ".join(color for _, color in grupos))


# Recorte de la pintura que enseña cada material, para la hoja de vistas (a la misma escala aproximada: la
# textura se reduce a los px por metro que tiene la pintura en esa fila).
RECORTES = {
    "Adoquin arena": ("120x60+560+530", 41), "Sillar anillo": ("100x40+380+570", 46), "Losa camino": ("80x80+730+900", 48),
    "Corteza blanca": ("70x70+690+270", 36), "Raiz oscura": ("40x40+560+680", 46), "Hierba claro": ("120x60+560+780", 47),
    "Roca": ("80x50+320+750", 46), "Musgo": ("60x30+130+672", 45), "Corteza parda": ("30x60+1395+320", 38),
}


def vistas(carpeta=SALIDA, destino=VISTAS):
    """Hoja de contacto: para cada material, la textura como se verá (multiplicada por su luz) a la escala de la
    pintura y ampliada, junto al recorte de la pintura ampliado igual."""
    os.makedirs(destino, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        _vistas(destino, tmp)


def _vistas(destino, tmp):
    filas = []
    for nombre, (zona, px_m) in RECORTES.items():
        n, metros, luz, _ = MATERIALES[nombre]
        visto = os.path.join(destino, nombre + ".png")
        if not os.path.exists(visto):
            continue
        ancho, alto = (int(v) for v in zona.split("+")[0].split("x"))
        # La textura repetida hasta cubrir lo mismo que el recorte, a la escala de la pintura.
        lado = max(8, round(metros * px_m))
        a = os.path.join(tmp, nombre + "_a.png")
        b = os.path.join(tmp, nombre + "_b.png")
        subprocess.run(["magick", visto, "-resize", f"{lado}x{lado}!", "-write", "mpr:t", "+delete",
                        "-size", f"{ancho}x{alto}", "tile:mpr:t", "-filter", "point", "-resize", "400%", a], check=True)
        subprocess.run(["magick", CONCEPTO, "-crop", zona, "+repage", "-filter", "point", "-resize", "400%", b], check=True)
        fila = os.path.join(tmp, nombre + "_fila.png")
        subprocess.run(["magick", b, a, "+append", "-gravity", "NorthWest", "-fill", "white", "-pointsize", "22",
                        "-annotate", "+8+6", f"{nombre}: pintura | textura con su luz", fila], check=True)
        filas.append(fila)
    hoja = os.path.join(destino, "hoja-texturas.jpg")
    subprocess.run(["magick", *filas, "-background", "#10181a", "-gravity", "West", "-append", "-quality", "88", hoja],
                   check=True)
    # Y las texturas a su tamaño, en una hoja aparte.
    sueltas = [os.path.join(destino, n + ".png") for n in MATERIALES if os.path.exists(os.path.join(destino, n + ".png"))]
    subprocess.run(["magick", "montage", *sueltas, "-tile", "5x", "-geometry", "256x256+4+4", "-background", "#10181a",
                    os.path.join(destino, "contacto-texturas.jpg")], check=True)
    print(hoja)


def colores(carpeta=SALIDA):
    """Color medio de cada PNG (albedo, en sRGB) y lo que dará con su luz: ese es el que el constructor
    debe llevar en su clave para que el tinte salga neutro."""
    from texturas_jardin import leer_rgb
    for nombre, (_, _, luz, _) in MATERIALES.items():
        ruta = os.path.join(carpeta, nombre + ".png")
        if not os.path.exists(ruta):
            continue
        _, _, png = leer_rgb(ruta)
        medias = [sum(lineal(v / 255) for v in png[c::3]) / (len(png) // 3) for c in range(3)]
        visto = [round(255 * gamma(min(1.0, m * l))) for m, l in zip(medias, LUZ[luz])]
        print(f"{nombre:16} albedo ({', '.join(str(round(255 * gamma(m))) for m in medias)})  visto con su luz ({luz}) "
              f"({', '.join(str(v) for v in visto)})")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--solo", help="materiales separados por comas")
    parser.add_argument("--procesos", type=int, default=6)
    parser.add_argument("--vistas", action="store_true")
    parser.add_argument("--colores", action="store_true")
    parser.add_argument("--muestras", action="store_true")
    parser.add_argument("--salida", default=SALIDA)
    parser.add_argument("--destino-vistas", default=VISTAS)
    args = parser.parse_args()
    if args.muestras:
        muestras()
        return
    if args.colores:
        colores(args.salida)
        return
    if args.vistas:
        vistas(args.salida, args.destino_vistas)
        return
    nombres = [n.strip() for n in args.solo.split(",")] if args.solo else list(MATERIALES)
    with ProcessPoolExecutor(max_workers=args.procesos) as pool:
        trabajos = [pool.submit(generar, n, args.salida, args.destino_vistas) for n in nombres]
        for t in trabajos:
            nombre, n, metros, luz, visto, saturados = t.result()
            aviso = f"  ({saturados} canales con la luz subida para no recortar)" if saturados else ""
            print(f"{nombre:16} {n} px, {metros} m, luz {luz}: se verá de media ({visto[0]}, {visto[1]}, {visto[2]}){aviso}")


if __name__ == "__main__":
    main()
