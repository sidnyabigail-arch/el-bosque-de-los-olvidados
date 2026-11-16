#!/usr/bin/env python3
"""Texturas pintadas de Valdara a partir del concepto (H8, estilo pintado).

Uso, desde la raíz del repositorio:
    python3 Art/scripts/texturas_concepto.py [--solo "Hierba,Losas"] [--vista DIR] [--procesos 6]
    python3 Art/scripts/texturas_concepto.py --muestras     # vuelve a medir los colores del concepto

Dibuja una textura continua (sin juntas al repetirse) por material en
ElBosque/Assets/_Project/Art/Textures/Referencia/<material>.png, sin dependencias: solo la biblioteca
estándar. Editor/PixelArt.cs las carga con filtrado trilineal y mipmaps y fija `_MapScale` con los
metros que cubre cada una (la tabla METROS de abajo y la de PixelArt.ReferenceTiles van a la par).

De dónde sale cada cosa:
- Colores: medidos con k-means (ImageMagick) en zonas del concepto
  Art/Regions/conceptos-v1/01-valdara.png; las zonas están en MUESTRAS. Valdara v4 solo es plano.
- Formas: dibujadas aquí a la resolución final (piedras de Voronoi con bisel y juntas con musgo,
  tejas en hileras, tablas con veta, hojas lobuladas por capas, briznas de hierba...), porque el
  concepto tiene ~24 px por metro y ampliarlo a 128 px por metro solo daría manchas borrosas.
- Luz: el concepto ya trae la luz pintada y el juego la vuelve a poner (Shaders/Dibujo.shader con el
  sol de tarde de SandboxBuilder.BuildLighting). Cada color se divide por esa luz en espacio lineal,
  así que lo que se ve en pantalla en una cara al sol es el color del concepto. Si cambia la luz del
  juego, se cambian SOL/CIELO/HORIZONTE y se vuelve a ejecutar.
"""

import argparse
import bisect
import math
import os
import random
import struct
import subprocess
import sys
import zlib
from array import array
from concurrent.futures import ProcessPoolExecutor

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SALIDA = os.path.join(RAIZ, "ElBosque", "Assets", "_Project", "Art", "Textures", "Referencia")
CONCEPTO = os.path.join(RAIZ, "Art", "Regions", "conceptos-v1", "01-valdara.png")

# ---------- Luz del juego ----------


def lineal(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def gamma(v):
    v = 0.0 if v < 0.0 else 1.0 if v > 1.0 else v
    return v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


# Sol de tarde y luz ambiente de SandboxBuilder.BuildLighting; _HighlightBoost = 0.1 en PixelArt.
SOL, SOL_INTENSIDAD = (1.0, 0.85, 0.62), 1.2
CIELO, HORIZONTE = (0.62, 0.62, 0.7), (0.55, 0.5, 0.4)
_sol = [lineal(c) * SOL_INTENSIDAD for c in SOL]
_ambiente = [0.45 * (0.8 * lineal(c) + 0.2 * lineal(h)) for c, h in zip(CIELO, HORIZONTE)]
# Manchas grandes de la hierba (PixelArt.ApplyTexture: _PatchDark y _PatchClara); el escalón medio
# del shader cae cerca del 48 % entre las dos.
MANCHA_OSCURA, MANCHA_CLARA = (0.9, 0.95, 0.93), (1.05, 1.03, 0.97)
_mancha = [lineal(o) + (lineal(c) - lineal(o)) * 0.48 for o, c in zip(MANCHA_OSCURA, MANCHA_CLARA)]
LUZ = {
    # Suelos, tejados y copas: de cara al sol reciben además el realce.
    "suelo": [s * 1.1 + a for s, a in zip(_sol, _ambiente)],
    # Paredes y troncos al sol, sin realce.
    "pared": [s + a for s, a in zip(_sol, _ambiente)],
}
LUZ["hierba"] = [l * m for l, m in zip(LUZ["suelo"], _mancha)]

# Dirección de la luz pintada en la textura (x derecha, y abajo en el PNG, z fuera de la superficie).
# Suelo: el sol del juego visto desde arriba (viene del este y del sur). Objetos: de arriba a la derecha.
L_SUELO = (0.426, 0.609, 0.669)
L_OBJETO = (0.45, -0.6, 0.66)

# ---------- Colores del concepto (01-valdara.png) ----------
# Zonas medidas (ancho x alto + x + y) con `magick ... -kmeans`; ver --muestras.
MUESTRAS = {
    "plaza": "80x30+440+525", "camino": "60x30+30+450", "losas sueltas": "80x50+150+910",
    "tejado": "60x35+340+365", "tejado 2": "60x30+570+745", "casa grande": "160x120+780+150",
    "muro": "60x35+705+330", "escalera": "60x40+800+350", "copa clara": "90x90+10+280",
    "copa oscura": "90x90+1400+830", "corteza": "35x60+110+140", "roca": "45x30+340+940",
    "pasarela": "30x30+1455+650", "valla": "70x30+225+735", "hierba": "40x20+180+990",
}

PLAZA = [(232, 178, 145), (220, 167, 136), (206, 154, 125), (214, 168, 150), (198, 158, 144), (238, 190, 160)]
CAMINO = [(236, 185, 153), (222, 172, 138), (209, 159, 121), (202, 163, 142), (228, 182, 160)]
LOSAS = [(226, 182, 162), (210, 166, 142), (198, 160, 143), (234, 192, 168), (216, 176, 160)]
LOSA_SUELTA = [(220, 186, 174), (201, 168, 148), (212, 178, 162), (228, 196, 184)]
JUNTA_TIERRA = (88, 66, 46)
JUNTA_MUSGO = [(110, 104, 50), (137, 128, 62), (152, 142, 66)]
HIERBA = {
    "honda": (63, 69, 43), "oscura": (82, 84, 56), "media_oscura": (115, 106, 54),
    "media": (148, 135, 62), "clara": (168, 149, 64), "luz": (186, 164, 84),
}
FLORES = [(242, 234, 226), (236, 214, 208), (196, 170, 224), (172, 142, 210), (236, 206, 92)]
TEJADO = [(109, 82, 81), (132, 81, 81), (118, 86, 84), (100, 70, 72), (138, 104, 98), (124, 92, 88)]
TEJADO_PIP = [(138, 84, 78), (150, 92, 82), (126, 76, 72), (144, 100, 90), (132, 88, 80)]
TEJA_SOMBRA, TEJA_LUZ = (56, 40, 43), (172, 132, 116)
MUSGO = [(96, 92, 46), (126, 114, 64), (142, 141, 45), (164, 156, 72)]
ENLUCIDO = {"base": (220, 168, 126), "clara": (234, 188, 148), "oscura": (198, 146, 110), "grieta": (150, 108, 82)}
VIGA = [(117, 69, 44), (143, 84, 52), (90, 54, 43), (64, 38, 29)]
PIEDRA = [(186, 156, 138), (170, 142, 126), (198, 168, 150), (160, 136, 124), (178, 152, 140)]
PIEDRA_MOLINO = [(196, 160, 135), (180, 146, 122), (210, 174, 148), (170, 142, 122), (188, 158, 140)]
ZOCALO = [(150, 128, 118), (135, 116, 108), (165, 142, 130), (142, 124, 116)]
JUNTA_PIEDRA = (59, 44, 34)
ROCA = [(131, 123, 127), (143, 136, 140), (120, 112, 112), (156, 148, 150)]
ROCA_LUZ, ROCA_SOMBRA = (182, 170, 170), (84, 78, 73)
PIEDRA_BLANCA = [(220, 186, 174), (206, 172, 156), (230, 198, 188)]
MADERA = {"tablas": [(166, 123, 81), (148, 106, 70), (130, 93, 63), (176, 132, 90)],
          "veta": (98, 70, 52), "junta": (52, 46, 39), "luz": (203, 147, 118)}
CORTEZA = {"surco": (52, 35, 27), "oscura": (74, 54, 41), "media": (94, 70, 53), "cresta": (121, 97, 71),
           "luz": (146, 118, 88)}
COPA = [(19, 31, 31), (37, 52, 46), (62, 75, 56), (88, 97, 61), (120, 122, 60), (156, 149, 61)]
COPA_CLARA = [(62, 61, 45), (86, 84, 52), (106, 102, 62), (132, 123, 65), (159, 144, 70), (185, 162, 79),
              (206, 184, 98)]
SETO = [(32, 43, 39), (52, 64, 48), (76, 88, 56), (104, 110, 58), (132, 128, 60), (160, 150, 66)]
TIERRA = {"clara": [(176, 140, 105), (160, 125, 92), (190, 154, 118)],
          "oscura": [(80, 58, 41), (66, 48, 35), (96, 70, 50)],
          "borde": [(142, 112, 82), (128, 100, 74), (156, 124, 92)]}

# Maderas: el tono relativo de cada una sale de la paleta que ya tenía PixelArt (respecto a MaderaCalida).
TINTE_MADERA = {
    "MaderaCalida": (0.62, 0.41, 0.23), "Suelo madera": (0.64, 0.46, 0.28), "Puerta": (0.47, 0.27, 0.14),
    "Madera de Pip": (0.72, 0.51, 0.31), "Madera nueva": (0.8, 0.6, 0.36), "Caja": (0.66, 0.47, 0.27),
    "Valla": (0.58, 0.4, 0.24),
}

# ---------- Utilidades ----------


def suave(a, b, x):
    t = (x - a) / (b - a)
    t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
    return t * t * (3.0 - 2.0 * t)


def mezcla(c1, c2, t):
    return (c1[0] + (c2[0] - c1[0]) * t, c1[1] + (c2[1] - c1[1]) * t, c1[2] + (c2[2] - c1[2]) * t)


def gradiente(paleta, t):
    """Color en una rampa de la paleta (t de 0 a 1)."""
    t = 0.0 if t < 0.0 else 0.999999 if t >= 1.0 else t
    f = t * (len(paleta) - 1)
    i = int(f)
    return mezcla(paleta[i], paleta[i + 1], f - i)


def azar(*valores):
    """Número de 0 a 1 que depende solo de los valores (sin estado)."""
    h = 2166136261
    for v in valores:
        h = ((h ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 1274126177) & 0xFFFFFFFF
    h ^= h >> 16
    return h / 4294967295.0


def campo(n, valor=0.0):
    return array("f", [valor]) * (n * n)


def _ejes(n, celdas):
    paso = n / celdas
    i0, i1, t = [], [], []
    for x in range(n):
        f = (x + 0.5) / paso - 0.5
        i = math.floor(f)
        r = f - i
        i0.append(i % celdas)
        i1.append((i + 1) % celdas)
        t.append(r * r * (3.0 - 2.0 * r))
    return i0, i1, t


def ruido(n, cx, semilla, cy=None):
    """Ruido de valor continuo al repetirse: cx × cy celdas en la textura."""
    cy = cy or cx
    rnd = random.Random(semilla)
    red = [[rnd.random() for _ in range(cx)] for _ in range(cy)]
    xi0, xi1, xt = _ejes(n, cx)
    yi0, yi1, yt = _ejes(n, cy)
    salida = campo(n)
    for y in range(n):
        a, b, ty = red[yi0[y]], red[yi1[y]], yt[y]
        fila = [a[c] + (b[c] - a[c]) * ty for c in range(cx)]
        f0 = [fila[i] for i in xi0]
        f1 = [fila[i] for i in xi1]
        salida[y * n:(y + 1) * n] = array("f", [u + (v - u) * t for u, v, t in zip(f0, f1, xt)])
    return salida


def fbm(n, semilla, octavas):
    """Suma de octavas de ruido, normalizada de 0 a 1. Cada octava: (celdas, peso) o (cx, cy, peso)."""
    total = None
    for k, o in enumerate(octavas):
        cx, cy, w = (o[0], o[0], o[1]) if len(o) == 2 else o
        f = ruido(n, max(1, min(n, int(cx))), semilla * 7919 + k * 104729, max(1, min(n, int(cy))))
        total = array("f", [v * w for v in f]) if total is None else array("f", [a + v * w for a, v in zip(total, f)])
    lo, hi = min(total), max(total)
    k = 1.0 / (hi - lo) if hi > lo else 0.0
    return array("f", [(v - lo) * k for v in total])


def sombreado(n, altura, luz, fuerza):
    """Factor de luz pintada (1 en plano) a partir de un campo de alturas en píxeles."""
    lx, ly, lz = luz
    salida = campo(n, 1.0)
    for y in range(n):
        arriba = ((y - 1) % n) * n
        abajo = ((y + 1) % n) * n
        fila = y * n
        for x in range(n):
            gx = (altura[fila + (x + 1) % n] - altura[fila + (x - 1) % n]) * 0.5
            gy = (altura[abajo + x] - altura[arriba + x]) * 0.5
            inv = 1.0 / math.sqrt(gx * gx + gy * gy + 1.0)
            s = (-gx * lx - gy * ly + lz) * inv / lz
            salida[fila + x] = 1.0 + fuerza * (s - 1.0)
    return salida


def voronoi(n, cx, cy, jitter, semilla, escalonado=False, suavidad=0.0):
    """Celdas de piedra continuas al repetirse: id y distancia en píxeles al borde de la celda.
    Con suavidad, las esquinas se redondean (mínimo suave de las distancias a cada vecino)."""
    sx, sy = n / cx, n / cy
    rnd = random.Random(semilla)
    puntos = []
    for j in range(cy):
        fila = []
        for i in range(cx):
            ox = 0.5 * sx if escalonado and j % 2 else 0.0
            fila.append(((i + 0.5 + jitter * (rnd.random() - 0.5)) * sx + ox,
                         (j + 0.5 + jitter * (rnd.random() - 0.5)) * sy))
        puntos.append(fila)
    ids = array("i", [0]) * (n * n)
    borde = campo(n)
    rx = (-2, -1, 0, 1, 2) if escalonado or jitter > 0.85 else (-1, 0, 1)
    ry = (-2, -1, 0, 1, 2) if jitter > 0.85 else (-1, 0, 1)
    for y in range(n):
        gy = int(y / sy)
        yc = y + 0.5
        vecinos_fila = []
        for dj in ry:
            j = gy + dj
            jw = j % cy
            vecinos_fila.append((jw, (j - jw) // cy * n, puntos[jw]))
        for x in range(n):
            gx = int(x / sx)
            xc = x + 0.5
            cand = []
            for jw, oy, fila in vecinos_fila:
                for di in rx:
                    i = gx + di
                    iw = i % cx
                    px, py = fila[iw]
                    px += (i - iw) // cx * n
                    py += oy
                    dx, dy = px - xc, py - yc
                    cand.append((dx * dx + dy * dy, px, py, jw * cx + iw))
            mejor = min(cand)
            d1, p1x, p1y, id1 = mejor
            distancias = []
            for d2, px, py, i2 in cand:
                if i2 == id1 and d2 == d1:
                    continue
                sep = math.sqrt((px - p1x) ** 2 + (py - p1y) ** 2)
                if sep > 1e-6:
                    distancias.append((d2 - d1) / (2.0 * sep))
            ids[y * n + x] = id1
            borde[y * n + x] = suave_min(distancias, suavidad)
    return ids, borde


def suave_min(distancias, k):
    """Mínimo que redondea las esquinas (mínimo suave polinómico de las tres distancias menores)."""
    d = sorted(distancias)[:3]
    e = d[0]
    if k <= 0.0:
        return e
    for b in d[1:]:
        h = max(k - abs(e - b), 0.0) / k
        e = min(e, b) - h * h * k * 0.25
    return e


def celdas_filas(n, altos, largos, semilla, suavidad=1.5):
    """Hileras de piezas rectangulares (sillares, tejas, tablas) continuas al repetirse.
    altos: alturas de cada hilera en px (suman n); largos: (mínimo, máximo) en px.
    Devuelve id, distancia al borde y la posición dentro de la pieza (u, v de 0 a 1)."""
    rnd = random.Random(semilla)
    hileras = []
    arriba = 0
    for alto in altos:
        piezas, total = [], 0.0
        while total < n:
            largo = rnd.uniform(*largos)
            piezas.append(largo)
            total += largo
        escala = n / total
        if len(piezas) > 1 and piezas[-1] * escala < largos[0] * 0.6:
            ultimo = piezas.pop()
            escala = n / (total - ultimo)
        inicios, x = [], 0.0
        for largo in piezas:
            inicios.append(x)
            x += largo * escala
        hileras.append((arriba, alto, rnd.uniform(0, n), inicios, [p * escala for p in piezas]))
        arriba += alto
    ids = array("i", [0]) * (n * n)
    borde = campo(n)
    us, vs = campo(n), campo(n)
    tops = [h[0] for h in hileras]
    for y in range(n):
        r = bisect.bisect_right(tops, y) - 1
        top, alto, desfase, inicios, piezas = hileras[r]
        v = y + 0.5 - top
        for x in range(n):
            xs = (x + 0.5 - desfase) % n
            k = bisect.bisect_right(inicios, xs) - 1
            u = xs - inicios[k]
            largo = piezas[k]
            i = y * n + x
            ids[i] = r * 1000 + k
            borde[i] = suave_min((u, largo - u, v, alto - v), suavidad)
            us[i] = u / largo
            vs[i] = v / alto
    return ids, borde, us, vs


def hileras(n, alto_medio, variacion, semilla):
    """Alturas de hilera que suman n."""
    rnd = random.Random(semilla)
    cantidad = max(1, round(n / alto_medio))
    altos = [alto_medio * (1 + variacion * (rnd.random() * 2 - 1)) for _ in range(cantidad)]
    escala = n / sum(altos)
    altos = [max(4, int(round(a * escala))) for a in altos]
    altos[-1] += n - sum(altos)
    return altos


# ---------- Piedras (plaza, caminos, losas, muros) ----------


def pintar_piedras(n, ids, borde, p, semilla):
    """Piedras con bisel, color propio, juntas de tierra o musgo, musgo en los bordes y luz pintada."""
    junta, bisel = p["junta"], p["bisel"]
    colores = p["colores"]
    m = p.get("metros", 4)
    manchas = fbm(n, semilla + 1, [(m, 0.5), (m * 2, 0.3), (m * 4, 0.2)])
    grano = fbm(n, semilla + 2, [(n // 16, 0.4), (n // 6, 0.35), (n // 3, 0.25)])
    musgo = fbm(n, semilla + 3, [(m * 2, 0.5), (m * 5, 0.3), (m * 11, 0.2)])
    borde_ruido = fbm(n, semilla + 4, [(m * 6, 0.6), (m * 14, 0.4)])
    irregular = p.get("irregular", 1.0)
    altura = campo(n)
    bombeo = p.get("bombeo", 0.3)
    for i in range(n * n):
        e = borde[i] + irregular * (borde_ruido[i] - 0.5) * 2.0
        borde[i] = e
        d = e - junta
        if d > 0.0:
            t = d / bisel
            t = 1.0 if t > 1.0 else t
            r = d / (bisel * 4.0)
            r = 1.0 if r > 1.0 else r
            altura[i] = (t * t * (3 - 2 * t) * (1 - bombeo) + bombeo * r + 0.18 * (grano[i] - 0.5)) * bisel * p.get("relieve", 1.0)
    luz = sombreado(n, altura, p.get("luz", L_SUELO), p.get("fuerza", 0.9))
    variacion = p.get("variacion", 0.07)
    musgo_junta = p.get("musgo_junta", 0.6)
    musgo_piedra = p.get("musgo", 0.15)
    junta_colores = p.get("junta_colores", JUNTA_MUSGO)
    tierra = p.get("junta_tierra", JUNTA_TIERRA)
    calido = p.get("calido", (255, 226, 190))
    R, G, B = campo(n), campo(n), campo(n)
    cache = {}
    for i in range(n * n):
        d = borde[i] - junta
        g = grano[i]
        if d <= 0.0:
            # Junta: tierra oscura o musgo, más honda en el centro.
            fondo = suave(-junta, 0.0, d)
            mm = suave(1.0 - musgo_junta - 0.08, 1.0 - musgo_junta + 0.08, musgo[i])
            c = mezcla(tierra, gradiente(junta_colores, 0.3 + 0.7 * g), mm)
            k = (0.72 + 0.28 * fondo) * (0.9 + 0.2 * g)
            R[i], G[i], B[i] = c[0] * k, c[1] * k, c[2] * k
            continue
        pid = ids[i]
        base = cache.get(pid)
        if base is None:
            a = azar(pid, semilla, 1)
            c1 = colores[int(a * len(colores))]
            c2 = colores[int(azar(pid, semilla, 2) * len(colores))]
            c = mezcla(c1, c2, azar(pid, semilla, 3) * 0.5)
            k = 1.0 + variacion * (azar(pid, semilla, 4) * 2 - 1)
            base = cache[pid] = (c[0] * k, c[1] * k, c[2] * k)
        k = (1.0 + p.get("manchas", 0.07) * (manchas[i] - 0.5) * 2) * (1.0 + p.get("grano", 0.08) * (g - 0.5) * 2)
        c = (base[0] * k, base[1] * k, base[2] * k)
        # Musgo que sube desde las juntas.
        if musgo_piedra > 0.0:
            mm = suave(1.0 - musgo_piedra, 1.0 - musgo_piedra + 0.1, musgo[i] * 0.85 + 0.3 * (1.0 - suave(0.0, bisel * 2.0, d)))
            if mm > 0.0:
                c = mezcla(c, gradiente(MUSGO, 0.2 + 0.8 * g), mm * 0.85)
        ao = 1.0 - p.get("oclusion", 0.15) * (1.0 - suave(0.0, bisel, d))
        f = luz[i] * ao
        if f > 1.0:
            c = mezcla(c, calido, min(1.0, (f - 1.0) * 0.9))
            f = 1.0 + (f - 1.0) * 0.4
        R[i], G[i], B[i] = c[0] * f, c[1] * f, c[2] * f
    return R, G, B


def celdas_radiales(n, metros, anillos, largo_m, semilla, suavidad=2.0):
    """Losas en anillos alrededor del centro de la textura, que está en la esquina (0, 0): con el
    dibujo pegado al objeto, el centro del cilindro de la plaza cae justo ahí.
    anillos: radios de los bordes de cada anillo en metros; largo_m: (mín, máx) del arco de cada losa."""
    px_m = n / metros
    bordes = [r * px_m for r in anillos]
    rnd = random.Random(semilla)
    cortes = []
    for k in range(len(bordes) - 1):
        medio = (bordes[k] + bordes[k + 1]) * 0.5
        vuelta = 2 * math.pi * medio
        angulos, a = [], 0.0
        while a < vuelta:
            angulos.append(a)
            a += rnd.uniform(*largo_m) * px_m
        escala = 2 * math.pi / a
        fase = rnd.uniform(0, 2 * math.pi)
        cortes.append(([x * escala for x in angulos], fase))
    ids = array("i", [0]) * (n * n)
    borde = campo(n)
    mitad = n / 2.0
    for y in range(n):
        dy = y + 0.5
        dy = dy - n if dy > mitad else dy
        for x in range(n):
            dx = x + 0.5
            dx = dx - n if dx > mitad else dx
            r = math.hypot(dx, dy)
            k = bisect.bisect_right(bordes, r) - 1
            i = y * n + x
            if k < 0 or k >= len(cortes):
                ids[i] = -1
                borde[i] = 0.0
                continue
            angulos, fase = cortes[k]
            th = (math.atan2(dy, dx) - fase) % (2 * math.pi)
            s = bisect.bisect_right(angulos, th) - 1
            fin = angulos[s + 1] if s + 1 < len(angulos) else 2 * math.pi
            ids[i] = k * 4096 + s
            borde[i] = suave_min((r - bordes[k], bordes[k + 1] - r, (th - angulos[s]) * r, (fin - th) * r), suavidad)
    return ids, borde


# ---------- Materiales ----------


def plaza(n, m):
    """Plaza: losas grandes en anillos concéntricos alrededor del pozo, juntas con musgo y hierba."""
    rnd = random.Random(5)
    anillos, r = [0.0, 0.85], 0.85
    while r < m * 0.75:
        r += rnd.uniform(0.55, 0.72)
        anillos.append(r)
    ids, borde = celdas_radiales(n, m, anillos, (0.55, 1.0), 6, suavidad=2.4 * n / m / 100)
    px_m = n / m
    return pintar_piedras(n, ids, borde, {
        "colores": PLAZA, "junta": 0.011 * px_m, "bisel": 0.06 * px_m, "metros": m, "musgo_junta": 0.65,
        "musgo": 0.1, "irregular": 0.008 * px_m, "bombeo": 0.35, "variacion": 0.06,
    }, 7)


def borde_plaza(n, m):
    """Cenefa de la plaza y anillo del pozo: piezas largas y algo más grises en anillos."""
    px_m = n / m
    anillos = [0.0, 0.85, 1.3, 1.75, 2.2, 2.6, 3.1]
    r = 3.1
    while r < 9.5:
        r += 0.5
        anillos.append(min(r, 9.5))
    anillos += [9.97, 10.5, 11.0, 14.5]
    ids, borde = celdas_radiales(n, m, anillos, (0.7, 1.1), 8, suavidad=1.2)
    colores = [mezcla(c, (150, 130, 125), 0.35) for c in PLAZA]
    return pintar_piedras(n, ids, borde, {
        "colores": colores, "junta": 0.018 * px_m, "bisel": 0.06 * px_m, "metros": m, "musgo_junta": 0.5,
        "musgo": 0.12, "irregular": 0.01 * px_m, "bombeo": 0.3,
    }, 9)


def camino(n, m):
    """Camino empedrado: cantos alargados en hileras sueltas con musgo entre ellos (concepto)."""
    px_m = n / m
    celdas_x, celdas_y = round(m / 0.36), round(m / 0.24)
    ids, borde = voronoi(n, celdas_x, celdas_y, 0.55, 21, escalonado=True, suavidad=0.03 * px_m)
    return pintar_piedras(n, ids, borde, {
        "colores": CAMINO, "junta": 0.008 * px_m, "bisel": 0.04 * px_m, "metros": m, "musgo_junta": 0.6,
        "musgo": 0.12, "irregular": 0.008 * px_m, "bombeo": 0.45,
    }, 22)


def losas(n, m):
    """Losas del patio, puentes y caminos de la biblioteca: lajas poligonales con juntas de musgo."""
    px_m = n / m
    celdas = round(m / 0.5)
    ids, borde = voronoi(n, celdas, celdas, 0.85, 31, suavidad=0.025 * px_m)
    return pintar_piedras(n, ids, borde, {
        "colores": LOSAS, "junta": 0.01 * px_m, "bisel": 0.05 * px_m, "metros": m, "musgo_junta": 0.7,
        "musgo": 0.12, "irregular": 0.009 * px_m, "bombeo": 0.3,
    }, 32)


def sendero(n, m):
    """Sendero: lajas claras sueltas entre hierba (pasos del concepto, abajo a la izquierda)."""
    px_m = n / m
    celdas = round(m / 0.62)
    ids, borde = voronoi(n, celdas, celdas, 0.8, 41, suavidad=0.05 * px_m)
    piedra = pintar_piedras(n, ids, borde, {
        "colores": LOSA_SUELTA, "junta": 0.07 * px_m, "bisel": 0.06 * px_m, "metros": m, "musgo_junta": 1.0,
        "musgo": 0.08, "irregular": 0.03 * px_m, "bombeo": 0.3, "oclusion": 0.35,
    }, 42)
    hierba_fondo = hierba(n, m, briznas=0.55, flores=0.5, semilla=43)
    junta = 0.07 * px_m
    R, G, B = piedra
    for i in range(n * n):
        t = suave(junta - 2.0, junta + 0.5, borde[i])
        if t < 1.0:
            R[i] = hierba_fondo[0][i] + (R[i] - hierba_fondo[0][i]) * t
            G[i] = hierba_fondo[1][i] + (G[i] - hierba_fondo[1][i]) * t
            B[i] = hierba_fondo[2][i] + (B[i] - hierba_fondo[2][i]) * t
    return R, G, B


def muro(colores, junta_color, metros_hilera, largo, musgo, semilla):
    def dibujo(n, m):
        px_m = n / m
        ids, borde, _, _ = celdas_filas(n, hileras(n, metros_hilera * px_m, 0.18, semilla),
                                        (largo[0] * px_m, largo[1] * px_m), semilla + 1, suavidad=0.03 * px_m)
        return pintar_piedras(n, ids, borde, {
            "colores": colores, "junta": 0.018 * px_m, "bisel": 0.05 * px_m, "metros": m, "musgo_junta": 0.55,
            "musgo": musgo, "irregular": 0.012 * px_m, "bombeo": 0.4, "luz": L_OBJETO, "junta_tierra": junta_color,
            "variacion": 0.09,
        }, semilla + 2)
    return dibujo


def zocalo(n, m):
    """Zócalo de las casas: mampostería de piedras irregulares, más oscura."""
    px_m = n / m
    celdas = round(m / 0.28)
    ids, borde = voronoi(n, celdas, round(celdas * 1.3), 0.8, 51, suavidad=0.03 * px_m)
    return pintar_piedras(n, ids, borde, {
        "colores": ZOCALO, "junta": 0.022 * px_m, "bisel": 0.06 * px_m, "metros": m, "musgo_junta": 0.5,
        "musgo": 0.18, "irregular": 0.02 * px_m, "bombeo": 0.55, "luz": L_OBJETO, "junta_tierra": JUNTA_PIEDRA,
    }, 52)


def talud(n, m):
    """Orillas del río: cantos grises redondeados medio hundidos entre hierba y tierra húmeda."""
    px_m = n / m
    celdas = round(m / 0.42)
    ids, borde = voronoi(n, celdas, celdas, 0.9, 61, suavidad=0.06 * px_m)
    piedra = pintar_piedras(n, ids, borde, {
        "colores": ROCA, "junta": 0.06 * px_m, "bisel": 0.12 * px_m, "metros": m, "musgo_junta": 0.4,
        "musgo": 0.22, "irregular": 0.05 * px_m, "bombeo": 0.7, "relieve": 1.2, "oclusion": 0.4,
        "junta_tierra": (58, 52, 38), "calido": (210, 196, 190),
    }, 62)
    fondo = hierba(n, m, briznas=0.8, flores=0.15, semilla=63, oscura=True)
    tapado = fbm(n, 64, [(m * 2, 0.6), (m * 5, 0.4)])
    junta = 0.06 * px_m
    R, G, B = piedra
    for i in range(n * n):
        # Algunas piedras quedan cubiertas de hierba para que la orilla no sea un mosaico de cantos.
        t = suave(junta - 2.0, junta + 1.0, borde[i]) * (1.0 - suave(0.62, 0.7, tapado[i]))
        if t < 1.0:
            R[i] = fondo[0][i] + (R[i] - fondo[0][i]) * t
            G[i] = fondo[1][i] + (G[i] - fondo[1][i]) * t
            B[i] = fondo[2][i] + (B[i] - fondo[2][i]) * t
    return R, G, B


def roca(n, m):
    """Rocas grandes: caras planas grises con aristas suaves, grietas, líquenes y musgo arriba."""
    px_m = n / m
    celdas = round(m / 0.55)
    ids, borde = voronoi(n, celdas, celdas, 0.9, 71, suavidad=0.05 * px_m)
    grano = fbm(n, 72, [(n // 24, 0.4), (n // 8, 0.35), (n // 3, 0.25)])
    manchas = fbm(n, 73, [(m, 0.5), (m * 3, 0.3), (m * 7, 0.2)])
    liquen = fbm(n, 74, [(m * 6, 0.5), (m * 16, 0.5)])
    musgo = fbm(n, 75, [(m * 2, 0.6), (m * 5, 0.4)])
    lx, ly, lz = L_OBJETO
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        pid = ids[i]
        # Cada cara tiene su inclinación: luz plana por cara y arista algo más clara.
        ax = (azar(pid, 1) - 0.5) * 1.1
        ay = (azar(pid, 2) - 0.5) * 1.1
        s = (-ax * lx - ay * ly + lz) / math.sqrt(ax * ax + ay * ay + 1.0) / lz
        e = borde[i]
        arista = 1.0 - suave(0.0, 0.05 * px_m, e)
        grieta = 1.0 - suave(0.0, 0.012 * px_m, e - 0.004 * px_m) if azar(pid, 3) < 0.55 else 0.0
        c = gradiente(ROCA, azar(pid, 4) * 0.6 + manchas[i] * 0.4)
        k = (0.94 + 0.12 * grano[i]) * (1.0 + 0.55 * (s - 1.0)) * (1.0 + 0.12 * arista)
        if k > 1.0:
            c = mezcla(c, ROCA_LUZ, min(1.0, (k - 1.0) * 1.4))
        c = (c[0] * k, c[1] * k, c[2] * k)
        c = mezcla(c, ROCA_SOMBRA, grieta * 0.75)
        if liquen[i] > 0.78:
            c = mezcla(c, (176, 172, 150), suave(0.78, 0.84, liquen[i]) * 0.6)
        mm = suave(0.66, 0.74, musgo[i] - 0.25 * ay)
        if mm > 0.0:
            c = mezcla(c, gradiente(MUSGO, 0.15 + 0.7 * grano[i]), mm * 0.8)
        R[i], G[i], B[i] = c
    return R, G, B


def piedra_blanca(n, m):
    """Piedra blanca (pasos y piedras sueltas): superficie clara moteada con alguna grieta fina."""
    px_m = n / m
    ids, borde = voronoi(n, round(m / 0.7), round(m / 0.7), 0.9, 81)
    manchas = fbm(n, 82, [(m, 0.4), (m * 3, 0.35), (m * 8, 0.25)])
    grano = fbm(n, 83, [(n // 16, 0.4), (n // 6, 0.35), (n // 3, 0.25)])
    altura = campo(n)
    for i in range(n * n):
        altura[i] = (manchas[i] * 0.6 + grano[i] * 0.4) * 0.03 * px_m
    luz = sombreado(n, altura, L_SUELO, 0.6)
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        c = gradiente(PIEDRA_BLANCA, manchas[i])
        grieta = (1.0 - suave(0.0, 0.006 * px_m, borde[i])) if azar(ids[i], 5) < 0.4 else 0.0
        c = mezcla(c, (160, 128, 112), grieta * 0.7)
        k = luz[i] * (0.96 + 0.08 * grano[i])
        R[i], G[i], B[i] = c[0] * k, c[1] * k, c[2] * k
    return R, G, B


def tejado(colores, semilla):
    def dibujo(n, m):
        """Tejas planas de barro ciruela en hileras: sombra bajo cada hilera, canto claro y musgo."""
        px_m = n / m
        ids, borde, us, vs = celdas_filas(n, hileras(n, 0.27 * px_m, 0.06, semilla), (0.26 * px_m, 0.38 * px_m),
                                          semilla + 1, suavidad=0.025 * px_m)
        grano = fbm(n, semilla + 2, [(n // 16, 0.4), (n // 6, 0.35), (n // 3, 0.25)])
        manchas = fbm(n, semilla + 3, [(m, 0.5), (m * 3, 0.3), (m * 6, 0.2)])
        musgo = fbm(n, semilla + 4, [(m * 1.5, 0.45), (m * 4, 0.35), (m * 10, 0.2)])
        R, G, B = campo(n), campo(n), campo(n)
        junta = 0.012 * px_m
        for i in range(n * n):
            pid = ids[i]
            v, u, e = vs[i], us[i], borde[i]
            c = colores[int(azar(pid, semilla) * len(colores))]
            c = mezcla(c, colores[int(azar(pid, semilla, 1) * len(colores))], 0.4)
            # Arriba, la sombra de la hilera de encima; abajo, el canto de la teja al sol.
            k = 0.62 + 0.38 * suave(0.0, 0.32, v)
            k *= 1.0 + 0.08 * (0.5 - u) + 0.1 * (manchas[i] - 0.5) + 0.1 * (grano[i] - 0.5)
            k *= 1.0 + 0.06 * (azar(pid, semilla, 2) - 0.5) * 2
            c = (c[0] * k, c[1] * k, c[2] * k)
            if v > 0.86:
                c = mezcla(c, TEJA_LUZ, suave(0.86, 0.97, v) * 0.55)
            if e < junta:
                c = mezcla(c, TEJA_SOMBRA, suave(junta, junta * 0.2, e) * 0.85)
            # Musgo en manchas, más en las juntas y en la parte de abajo de cada teja.
            mm = suave(0.68, 0.76, musgo[i] + 0.12 * (1.0 - suave(0.0, junta * 6, e)) + 0.05 * v)
            if mm > 0.0:
                c = mezcla(c, gradiente(MUSGO, 0.1 + 0.6 * grano[i] * (0.6 + 0.4 * v)), mm * 0.75)
            R[i], G[i], B[i] = c
        return R, G, B
    return dibujo


def enlucido(n, m):
    """Enlucido crema: manchas suaves de llana, poro fino, alguna grieta y desconchón."""
    px_m = n / m
    grande = fbm(n, 91, [(m, 0.45), (m * 3, 0.35), (m * 7, 0.2)])
    llana = fbm(n, 92, [(m * 8, m * 3, 0.5), (m * 20, m * 8, 0.5)])
    poro = fbm(n, 93, [(n // 12, 0.4), (n // 5, 0.35), (n // 2, 0.25)])
    desconchon = fbm(n, 94, [(m * 3, 0.5), (m * 7, 0.5)])
    grietas = grietas_campo(n, 95, cantidad=round(m * m * 0.6), largo=(0.08 * px_m, 0.3 * px_m))
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        t = grande[i] * 0.6 + llana[i] * 0.4
        c = mezcla(ENLUCIDO["oscura"], ENLUCIDO["base"], suave(0.15, 0.55, t))
        c = mezcla(c, ENLUCIDO["clara"], suave(0.62, 0.9, t))
        k = 0.97 + 0.06 * poro[i]
        c = (c[0] * k, c[1] * k, c[2] * k)
        dz = desconchon[i]
        if dz > 0.9:
            # Desconchón: asoma la piedra con el borde del enlucido en sombra.
            a = suave(0.9, 0.92, dz)
            c = mezcla(c, mezcla((150, 120, 104), (120, 96, 84), poro[i]), a * 0.8)
        c = mezcla(c, ENLUCIDO["grieta"], grietas[i] * 0.7)
        R[i], G[i], B[i] = c
    return R, G, B


def grietas_campo(n, semilla, cantidad, largo):
    """Grietas finas: caminos al azar suavizados (0 nada, 1 grieta)."""
    rnd = random.Random(semilla)
    salida = campo(n)
    for _ in range(cantidad):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        angulo = rnd.uniform(0, 2 * math.pi)
        total = rnd.uniform(*largo)
        paso = 0.0
        while paso < total:
            angulo += rnd.uniform(-0.5, 0.5)
            x += math.cos(angulo) * 0.7
            y += math.sin(angulo) * 0.7
            paso += 0.7
            ancho = 0.9 * (1.0 - paso / total) + 0.3
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1):
                    px, py = int(x) + ox, int(y) + oy
                    d = math.hypot(px + 0.5 - x, py + 0.5 - y)
                    a = max(0.0, min(1.0, ancho - d + 0.5))
                    j = (py % n) * n + px % n
                    if a > salida[j]:
                        salida[j] = a
    return salida


def madera(nombre, semilla):
    tinte = [lineal(c) / lineal(b) for c, b in zip(TINTE_MADERA[nombre], TINTE_MADERA["MaderaCalida"])]

    def ajustar(c):
        return tuple(255 * gamma(lineal(v / 255) * t) for v, t in zip(c, tinte))

    tablas_c = [ajustar(c) for c in MADERA["tablas"]]
    veta_c, junta_c, luz_c = ajustar(MADERA["veta"]), ajustar(MADERA["junta"]), ajustar(MADERA["luz"])

    def dibujo(n, m):
        """Tablas de 20 cm con veta, nudos, juntas oscuras y canto de luz."""
        px_m = n / m
        ids, borde, us, vs = celdas_filas(n, hileras(n, 0.2 * px_m, 0.1, semilla), (0.9 * px_m, 2.2 * px_m),
                                          semilla + 1, suavidad=0.01 * px_m)
        veta = fbm(n, semilla + 2, [(m * 2, m * 14, 0.5), (m * 5, m * 40, 0.3), (m * 12, m * 90, 0.2)])
        poro = fbm(n, semilla + 3, [(n // 4, n // 2, 0.5), (n // 2, n, 0.5)])
        R, G, B = campo(n), campo(n), campo(n)
        junta = 0.01 * px_m
        for i in range(n * n):
            pid = ids[i]
            base = tablas_c[int(azar(pid, semilla) * len(tablas_c))]
            # Veta: bandas que siguen la tabla y se curvan con el ruido.
            banda = (veta[i] * 9.0 + azar(pid, semilla, 1) * 3.0) % 1.0
            anillo = suave(0.55, 0.9, banda) * 0.6 + 0.4 * suave(0.6, 0.8, poro[i])
            c = mezcla(base, veta_c, anillo * 0.45)
            v = vs[i]
            k = 1.0 + 0.12 * (1.0 - suave(0.0, 0.25, v)) - 0.14 * suave(0.75, 1.0, v)
            c = (c[0] * k, c[1] * k, c[2] * k)
            if v < 0.12:
                c = mezcla(c, luz_c, (1.0 - v / 0.12) * 0.35)
            e = borde[i]
            if e < junta * 2.5:
                c = mezcla(c, junta_c, suave(junta * 2.5, junta * 0.5, e))
            R[i], G[i], B[i] = c
        # Nudos y clavos.
        rnd = random.Random(semilla + 4)
        for _ in range(round(m * m * 1.2)):
            nudo(R, G, B, n, rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(0.012, 0.025) * px_m, veta_c, junta_c)
        return R, G, B
    return dibujo


def nudo(R, G, B, n, cx, cy, radio, veta_c, oscuro):
    for py in range(int(cy - radio * 2.5), int(cy + radio * 2.5) + 1):
        for px in range(int(cx - radio * 4), int(cx + radio * 4) + 1):
            dx, dy = (px + 0.5 - cx) / 2.2, py + 0.5 - cy
            d = math.hypot(dx, dy) / radio
            if d > 2.2:
                continue
            i = (py % n) * n + px % n
            c = (R[i], G[i], B[i])
            if d < 1.0:
                c = mezcla(oscuro, veta_c, d * 0.7)
            else:
                c = mezcla(c, veta_c, (1.0 - (d - 1.0) / 1.2) * 0.5 * (0.5 + 0.5 * math.cos(d * 9.0)))
            R[i], G[i], B[i] = c


def viga(n, m):
    """Vigas de madera oscura: veta larga y alguna raja, sin juntas."""
    px_m = n / m
    veta = fbm(n, 101, [(m * 2, m * 12, 0.5), (m * 5, m * 36, 0.3), (m * 12, m * 80, 0.2)])
    poro = fbm(n, 102, [(n // 4, n // 2, 0.5), (n // 2, n, 0.5)])
    manchas = fbm(n, 103, [(m, 0.6), (m * 3, 0.4)])
    rajas = grietas_campo(n, 104, round(m * m * 1.5), (0.1 * px_m, 0.35 * px_m))
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        banda = (veta[i] * 8.0) % 1.0
        c = gradiente([VIGA[2], VIGA[0], VIGA[1]], 0.35 + 0.4 * manchas[i] + 0.2 * (poro[i] - 0.5))
        c = mezcla(c, VIGA[3], suave(0.6, 0.92, banda) * 0.4)
        c = mezcla(c, VIGA[3], rajas[i] * 0.8)
        R[i], G[i], B[i] = c
    return R, G, B


def valla(n, m):
    """Madera de vallas y barandas: veta sin juntas (las piezas son estrechas)."""
    tinte = [lineal(c) / lineal(b) for c, b in zip(TINTE_MADERA["Valla"], TINTE_MADERA["MaderaCalida"])]
    px_m = n / m
    veta = fbm(n, 111, [(m * 2, m * 14, 0.5), (m * 5, m * 40, 0.3), (m * 12, m * 90, 0.2)])
    poro = fbm(n, 112, [(n // 4, n // 2, 0.5), (n // 2, n, 0.5)])
    manchas = fbm(n, 113, [(m, 0.6), (m * 3, 0.4)])
    rajas = grietas_campo(n, 114, round(m * m * 1.2), (0.08 * px_m, 0.3 * px_m))
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        banda = (veta[i] * 9.0) % 1.0
        c = gradiente([MADERA["tablas"][2], MADERA["tablas"][1], MADERA["tablas"][0]], 0.3 + 0.5 * manchas[i] + 0.2 * (poro[i] - 0.5))
        c = mezcla(c, MADERA["veta"], suave(0.55, 0.9, banda) * 0.45)
        c = mezcla(c, MADERA["junta"], rajas[i] * 0.8)
        c = tuple(255 * gamma(lineal(v / 255) * t) for v, t in zip(c, tinte))
        R[i], G[i], B[i] = c
    return R, G, B


def corteza(n, m):
    """Corteza: fibras verticales que se retuercen, surcos hondos, placas y musgo."""
    px_m = n / m
    torsion = fbm(n, 121, [(m * 2, m, 0.6), (m * 5, m * 2, 0.4)])
    placas = fbm(n, 122, [(m * 10, m * 3, 0.6), (m * 22, m * 6, 0.4)])
    grano = fbm(n, 123, [(n // 8, 0.5), (n // 3, 0.5)])
    musgo = fbm(n, 124, [(m * 2, 0.5), (m * 5, 0.3), (m * 11, 0.2)])
    fibras = round(m * 22)
    altura = campo(n)
    for y in range(n):
        for x in range(n):
            i = y * n + x
            w = (x / n + (torsion[i] - 0.5) * 0.12) * fibras
            perfil = 1.0 - abs(2.0 * (w % 1.0) - 1.0)
            perfil = suave(0.15, 0.85, perfil) * (0.55 + 0.45 * suave(0.35, 0.6, placas[i]))
            altura[i] = (perfil + 0.15 * (grano[i] - 0.5)) * 0.03 * px_m
    luz = sombreado(n, altura, L_OBJETO, 0.8)
    paleta = [CORTEZA["surco"], CORTEZA["oscura"], CORTEZA["media"], CORTEZA["cresta"], CORTEZA["luz"]]
    R, G, B = campo(n), campo(n), campo(n)
    tope = 0.03 * px_m
    for i in range(n * n):
        h = altura[i] / tope
        c = gradiente(paleta, 0.1 + 0.75 * h)
        f = luz[i]
        c = (c[0] * f, c[1] * f, c[2] * f)
        mm = suave(0.66, 0.74, musgo[i]) * suave(0.2, 0.5, h)
        if mm > 0.0:
            c = mezcla(c, gradiente(MUSGO, 0.1 + 0.6 * grano[i]), mm * 0.85)
        R[i], G[i], B[i] = c
    return R, G, B


def hojas(paleta, capas, semilla, fondo_t=0.0):
    def dibujo(n, m):
        """Hojas lobuladas por capas: las de abajo más oscuras y frías, las de arriba claras; cada hoja
        con su volumen, nervio y canto oscuro, y sombra de las de encima."""
        px_m = n / m
        rnd = random.Random(semilla)
        z = campo(n, -1.0)
        R, G, B = campo(n), campo(n), campo(n)
        fondo = gradiente(paleta, fondo_t)
        for i in range(n * n):
            R[i], G[i], B[i] = fondo
        lx, ly, lz = L_OBJETO
        total_capas = len(capas)
        for capa, (densidad, radio, tono) in enumerate(capas):
            cantidad = round(densidad * m * m)
            for _ in range(cantidad):
                cx, cy = rnd.uniform(0, n), rnd.uniform(0, n)
                rr = rnd.uniform(radio[0], radio[1]) * px_m
                fase = rnd.uniform(0, 2 * math.pi)
                lobulos = rnd.choice((5, 5, 6, 7))
                t0 = min(0.98, max(0.0, rnd.uniform(tono[0], tono[1])))
                z0 = capa + rnd.random() * 0.6
                for py in range(int(cy - rr) - 1, int(cy + rr) + 2):
                    for px in range(int(cx - rr) - 1, int(cx + rr) + 2):
                        dx, dy = px + 0.5 - cx, py + 0.5 - cy
                        r = math.hypot(dx, dy)
                        if r > rr:
                            continue
                        th = math.atan2(dy, dx) - fase
                        lobo = abs(math.cos(lobulos * 0.5 * th))
                        limite = rr * (0.62 + 0.38 * lobo ** 0.6)
                        if r > limite:
                            continue
                        t = r / limite
                        zz = z0 + (1.0 - t * t) * 0.5
                        i = (py % n) * n + px % n
                        if zz <= z[i]:
                            continue
                        z[i] = zz
                        # Volumen de cúpula y nervio central de cada lóbulo.
                        nx, ny = dx / rr * 0.9, dy / rr * 0.9
                        nz = math.sqrt(max(0.05, 1.0 - nx * nx - ny * ny))
                        s = (nx * lx + ny * ly + nz * lz) / lz
                        tono_px = t0 + 0.22 * (s - 1.0) + 0.06 * (1.0 - t)
                        if lobo > 0.97 and t < 0.85:
                            tono_px -= 0.06
                        if t > 0.86:
                            tono_px -= 0.12 * suave(0.86, 1.0, t)
                        R[i], G[i], B[i] = gradiente(paleta, tono_px)
        # Sombra de las hojas de encima (desplazada contra la luz) y hueco oscuro entre capas.
        desplazamiento = (int(round(-lx * 0.05 * px_m)), int(round(-ly * 0.05 * px_m)))
        sombra = campo(n, 1.0)
        for y in range(n):
            for x in range(n):
                i = y * n + x
                j = ((y - desplazamiento[1]) % n) * n + (x - desplazamiento[0]) % n
                if z[j] > z[i] + 0.35:
                    sombra[i] = 0.62
        for i in range(n * n):
            k = sombra[i] * (0.6 + 0.4 * min(1.0, (z[i] + 1.0) / (total_capas + 1.0)))
            R[i], G[i], B[i] = R[i] * k, G[i] * k, B[i] * k
        return R, G, B
    return dibujo


def hierba(n, m, briznas=1.0, flores=1.0, semilla=131, oscura=False):
    """Pradera: manchas de verde oliva y amarillento, briznas finas con la punta clara y florecillas."""
    px_m = n / m
    rnd = random.Random(semilla)
    grande = fbm(n, semilla + 1, [(max(1, m // 2), 0.45), (m, 0.35), (m * 3, 0.2)])
    medio = fbm(n, semilla + 2, [(m * 4, 0.5), (m * 9, 0.5)])
    grano = fbm(n, semilla + 3, [(n // 10, 0.5), (n // 4, 0.5)])
    paleta = [HIERBA["honda"], HIERBA["oscura"], HIERBA["media_oscura"], HIERBA["media"], HIERBA["clara"], HIERBA["luz"]]
    desvio = -0.18 if oscura else 0.0
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        t = 0.3 + 0.32 * grande[i] + 0.2 * (medio[i] - 0.5) + 0.12 * (grano[i] - 0.5) + desvio
        R[i], G[i], B[i] = gradiente(paleta, t)
    # Briznas: trazos cortos que apuntan hacia arriba en pantalla (arriba a la derecha en el PNG en ISO).
    cantidad = round(briznas * 520 * m * m)
    for _ in range(cantidad):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        i = (int(y) % n) * n + int(x) % n
        local = 0.3 + 0.32 * grande[i] + 0.2 * (medio[i] - 0.5) + desvio
        largo = rnd.uniform(0.035, 0.09) * px_m
        angulo = -math.pi / 4 + rnd.uniform(-0.75, 0.75)
        ancho = rnd.uniform(0.9, 1.6) * px_m / 128
        oscuro = rnd.random() < 0.35
        pasos = max(2, int(largo / 0.7))
        cx_, cy_ = math.cos(angulo), math.sin(angulo)
        curva = rnd.uniform(-0.25, 0.25)
        for k in range(pasos + 1):
            f = k / pasos
            a = angulo + curva * f
            px = x + math.cos(a) * largo * f
            py = y + math.sin(a) * largo * f
            r = ancho * (1.0 - 0.6 * f)
            t = local + (-0.28 if oscuro else -0.12) + (0.5 if not oscuro else 0.25) * f
            c = gradiente(paleta, t)
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1):
                    qx, qy = int(px) + ox, int(py) + oy
                    d = math.hypot(qx + 0.5 - px, qy + 0.5 - py)
                    al = max(0.0, min(1.0, r - d + 0.5))
                    if al <= 0.0:
                        continue
                    j = (qy % n) * n + qx % n
                    R[j] += (c[0] - R[j]) * al
                    G[j] += (c[1] - G[j]) * al
                    B[j] += (c[2] - B[j]) * al
    # Florecillas blancas, malvas y amarillas, en grupitos.
    for _ in range(round(flores * 7 * m * m)):
        x0, y0 = rnd.uniform(0, n), rnd.uniform(0, n)
        color = FLORES[min(len(FLORES) - 1, int(rnd.random() ** 1.6 * len(FLORES)))]
        for _ in range(rnd.choice((1, 1, 2, 3))):
            flor(R, G, B, n, x0 + rnd.uniform(-0.06, 0.06) * px_m, y0 + rnd.uniform(-0.06, 0.06) * px_m,
                 rnd.uniform(0.011, 0.018) * px_m, color)
    return R, G, B


def flor(R, G, B, n, cx, cy, radio, color):
    sombra = (color[0] * 0.55, color[1] * 0.55, color[2] * 0.6)
    centro = (236, 196, 80)
    for py in range(int(cy - radio) - 2, int(cy + radio) + 3):
        for px in range(int(cx - radio) - 2, int(cx + radio) + 3):
            dx, dy = px + 0.5 - cx, py + 0.5 - cy
            r = math.hypot(dx, dy)
            th = math.atan2(dy, dx)
            limite = radio * (0.7 + 0.3 * abs(math.cos(2.5 * th)))
            i = (py % n) * n + px % n
            if r < limite + 0.5:
                al = max(0.0, min(1.0, limite - r + 0.5))
                c = mezcla(color, sombra, max(0.0, (dx * L_SUELO[0] + dy * L_SUELO[1]) / radio * -0.4))
                if r < radio * 0.3:
                    c = centro
                R[i] += (c[0] - R[i]) * al
                G[i] += (c[1] - G[i]) * al
                B[i] += (c[2] - B[i]) * al


def musgo(n, m):
    """Musgo: almohadillas pequeñas y abultadas de verde oliva."""
    px_m = n / m
    ids, borde = voronoi(n, round(m / 0.05), round(m / 0.05), 0.9, 141)
    grano = fbm(n, 142, [(n // 8, 0.5), (n // 3, 0.5)])
    manchas = fbm(n, 143, [(m * 2, 0.6), (m * 5, 0.4)])
    altura = campo(n)
    for i in range(n * n):
        altura[i] = suave(0.0, 0.025 * px_m, borde[i]) * 0.02 * px_m
    luz = sombreado(n, altura, L_SUELO, 0.7)
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        c = gradiente(MUSGO, 0.15 + 0.5 * manchas[i] + 0.25 * azar(ids[i], 1) + 0.1 * grano[i])
        f = luz[i]
        R[i], G[i], B[i] = c[0] * f, c[1] * f, c[2] * f
    return R, G, B


def mata(n, m):
    """Matas de hierba alta: briznas verticales, oscuras en la base y amarillentas en la punta."""
    px_m = n / m
    rnd = random.Random(151)
    paleta = [HIERBA["honda"], HIERBA["oscura"], HIERBA["media_oscura"], HIERBA["media"], HIERBA["clara"], HIERBA["luz"]]
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        R[i], G[i], B[i] = paleta[1]
    for _ in range(round(900 * m * m)):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        largo = rnd.uniform(0.08, 0.22) * px_m
        angulo = -math.pi / 2 + rnd.uniform(-0.35, 0.35)
        ancho = rnd.uniform(1.0, 2.0) * px_m / 128
        base_t = rnd.uniform(0.1, 0.45)
        pasos = max(2, int(largo / 0.8))
        for k in range(pasos + 1):
            f = k / pasos
            px = x + math.cos(angulo) * largo * f
            py = y + math.sin(angulo) * largo * f
            r = ancho * (1.0 - 0.7 * f)
            c = gradiente(paleta, base_t + 0.55 * f)
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1):
                    qx, qy = int(px) + ox, int(py) + oy
                    al = max(0.0, min(1.0, r - math.hypot(qx + 0.5 - px, qy + 0.5 - py) + 0.5))
                    if al > 0.0:
                        j = (qy % n) * n + qx % n
                        R[j] += (c[0] - R[j]) * al
                        G[j] += (c[1] - G[j]) * al
                        B[j] += (c[2] - B[j]) * al
    return R, G, B


def tierra(paleta, piedras, hierba_borde, semilla):
    def dibujo(n, m):
        """Tierra: manchas, grumos, guijarros con su sombra y, en los bordes, matas de hierba."""
        px_m = n / m
        grande = fbm(n, semilla, [(m, 0.4), (m * 3, 0.35), (m * 8, 0.25)])
        grano = fbm(n, semilla + 1, [(n // 12, 0.4), (n // 5, 0.35), (n // 2, 0.25)])
        altura = campo(n)
        for i in range(n * n):
            altura[i] = (grande[i] * 0.3 + grano[i] * 0.7) * 0.012 * px_m
        luz = sombreado(n, altura, L_SUELO, 0.7)
        R, G, B = campo(n), campo(n), campo(n)
        for i in range(n * n):
            c = gradiente(paleta, 0.2 + 0.6 * grande[i] + 0.2 * (grano[i] - 0.5))
            f = luz[i]
            R[i], G[i], B[i] = c[0] * f, c[1] * f, c[2] * f
        rnd = random.Random(semilla + 2)
        for _ in range(round(piedras * m * m)):
            guijarro(R, G, B, n, rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(0.012, 0.035) * px_m,
                     mezcla(LOSA_SUELTA[rnd.randrange(len(LOSA_SUELTA))], ROCA[rnd.randrange(len(ROCA))], rnd.random()))
        if hierba_borde > 0.0:
            fondo = hierba(n, m, briznas=0.7, flores=0.3, semilla=semilla + 3)
            tapado = fbm(n, semilla + 4, [(m * 2, 0.5), (m * 5, 0.3), (m * 12, 0.2)])
            for i in range(n * n):
                t = suave(1.0 - hierba_borde, 1.0 - hierba_borde + 0.12, tapado[i])
                if t > 0.0:
                    R[i] += (fondo[0][i] - R[i]) * t
                    G[i] += (fondo[1][i] - G[i]) * t
                    B[i] += (fondo[2][i] - B[i]) * t
        return R, G, B
    return dibujo


def guijarro(R, G, B, n, cx, cy, radio, color):
    lx, ly, lz = L_SUELO
    sombra = (color[0] * 0.45, color[1] * 0.42, color[2] * 0.4)
    for py in range(int(cy - radio) - 3, int(cy + radio) + 4):
        for px in range(int(cx - radio) - 3, int(cx + radio) + 4):
            dx, dy = (px + 0.5 - cx) / radio, (py + 0.5 - cy) / (radio * 0.8)
            r = math.hypot(dx, dy)
            i = (py % n) * n + px % n
            # Sombra arrojada, contra la luz.
            sx, sy = dx + lx * 0.5, dy + ly * 0.5
            rs = math.hypot(sx, sy)
            if r > 1.0 and rs < 1.15:
                k = 1.0 - 0.35 * suave(1.15, 0.7, rs)
                R[i], G[i], B[i] = R[i] * k, G[i] * k, B[i] * k
                continue
            if r <= 1.0:
                nz = math.sqrt(max(0.0, 1.0 - r * r))
                s = (dx * lx + dy * ly + nz * lz) / lz
                c = mezcla(sombra, color, suave(0.2, 1.1, s))
                if s > 1.15:
                    c = mezcla(c, (250, 232, 214), (s - 1.15) * 0.8)
                al = max(0.0, min(1.0, (1.0 - r) * radio + 0.5))
                R[i] += (c[0] - R[i]) * al
                G[i] += (c[1] - G[i]) * al
                B[i] += (c[2] - B[i]) * al


# ---------- Tabla de materiales ----------
# nombre: (px de lado, metros que cubre, luz con la que se calibra, dibujo)
# Los metros tienen que coincidir con PixelArt.ReferenceTiles (allí van como repeticiones por metro).

MATERIALES = {
    "Hierba": (1024, 8, "hierba", lambda n, m: hierba(n, m)),
    "Camino": (512, 4, "suelo", camino),
    "Sendero": (512, 4, "suelo", sendero),
    "Losas": (512, 4, "suelo", losas),
    "Losas de plaza": (2048, 20, "suelo", plaza),
    "Borde de plaza": (1024, 20, "suelo", borde_plaza),
    "Borde de camino": (512, 4, "suelo", tierra(TIERRA["borde"], 26, 0.45, 161)),
    "Tierra clara": (256, 2, "suelo", tierra(TIERRA["clara"], 30, 0.0, 171)),
    "Tierra oscura": (256, 2, "suelo", tierra(TIERRA["oscura"], 14, 0.0, 181)),
    "Talud": (512, 4, "suelo", talud),
    "Tejado": (512, 4, "suelo", tejado(TEJADO, 191)),
    "Tejado de Pip": (512, 4, "suelo", tejado(TEJADO_PIP, 201)),
    "Enlucido": (512, 4, "pared", enlucido),
    "Viga": (256, 2, "pared", viga),
    "Piedra": (512, 4, "pared", muro(PIEDRA, JUNTA_PIEDRA, 0.3, (0.35, 0.65), 0.16, 211)),
    "Piedra del molino": (512, 4, "pared", muro(PIEDRA_MOLINO, JUNTA_PIEDRA, 0.34, (0.45, 0.8), 0.12, 221)),
    "Zócalo": (256, 2, "pared", zocalo),
    "Roca": (512, 4, "suelo", roca),
    "PiedraBlanca": (256, 2, "suelo", piedra_blanca),
    "MaderaCalida": (256, 2, "pared", madera("MaderaCalida", 231)),
    "Suelo madera": (256, 2, "suelo", madera("Suelo madera", 241)),
    "Puerta": (256, 2, "pared", madera("Puerta", 251)),
    "Madera de Pip": (256, 2, "pared", madera("Madera de Pip", 261)),
    "Madera nueva": (256, 2, "pared", madera("Madera nueva", 271)),
    "Caja": (256, 2, "pared", madera("Caja", 281)),
    "Valla": (256, 2, "pared", valla),
    "Corteza de árbol": (256, 2, "pared", corteza),
    "Copa": (512, 4, "suelo", hojas(COPA, [(26, (0.13, 0.2), (0.12, 0.42)), (24, (0.12, 0.19), (0.3, 0.62)),
                                           (16, (0.11, 0.17), (0.5, 0.82))], 291, fondo_t=0.0)),
    "Copa clara": (512, 4, "suelo", hojas(COPA_CLARA, [(26, (0.13, 0.2), (0.15, 0.45)),
                                                       (24, (0.12, 0.19), (0.38, 0.7)),
                                                       (18, (0.11, 0.17), (0.6, 0.95))], 301, fondo_t=0.05)),
    "Seto": (256, 2, "suelo", hojas(SETO, [(60, (0.07, 0.11), (0.1, 0.45)), (56, (0.065, 0.1), (0.35, 0.7)),
                                           (40, (0.06, 0.09), (0.55, 0.95))], 311, fondo_t=0.0)),
    "Musgo": (256, 2, "suelo", musgo),
    "Mata": (256, 2, "suelo", mata),
}


# ---------- PNG ----------


def guardar_png(ruta, n, filas):
    def bloque(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos) & 0xFFFFFFFF)

    crudo = b"".join(b"\x00" + f for f in filas)
    png = b"\x89PNG\r\n\x1a\n" + bloque(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 2, 0, 0, 0))
    png += bloque(b"IDAT", zlib.compress(crudo, 9)) + bloque(b"IEND", b"")
    with open(ruta, "wb") as f:
        f.write(png)


def a_bytes(canal):
    return bytes(0 if v < 0 else 255 if v > 255 else int(v + 0.5) for v in canal)


def generar(nombre, vista=None, escala=1.0):
    n, metros, luz, dibujo = MATERIALES[nombre]
    n = int(n * escala) // 4 * 4
    R, G, B = dibujo(n, metros)
    r8, g8, b8 = a_bytes(R), a_bytes(G), a_bytes(B)
    # Del color que se ve en el concepto al albedo que, con la luz del juego, da ese color.
    tablas = [bytes(int(255 * gamma(lineal(v / 255) / l) + 0.5) for v in range(256)) for l in LUZ[luz]]
    saturados = sum(1 for v, l in ((r8, LUZ[luz][0]), (g8, LUZ[luz][1]), (b8, LUZ[luz][2]))
                    for x in set(v) if lineal(x / 255) / l > 1.0)
    ar, ag, ab = r8.translate(tablas[0]), g8.translate(tablas[1]), b8.translate(tablas[2])
    filas, vistas = [], []
    for y in range(n):
        fila = bytearray(3 * n)
        fila[0::3], fila[1::3], fila[2::3] = ar[y * n:(y + 1) * n], ag[y * n:(y + 1) * n], ab[y * n:(y + 1) * n]
        filas.append(bytes(fila))
        if vista:
            v = bytearray(3 * n)
            v[0::3], v[1::3], v[2::3] = r8[y * n:(y + 1) * n], g8[y * n:(y + 1) * n], b8[y * n:(y + 1) * n]
            vistas.append(bytes(v))
    guardar_png(os.path.join(SALIDA, nombre + ".png"), n, filas)
    if vista:
        guardar_png(os.path.join(vista, nombre + ".png"), n, vistas)
    media = [sum(c) / len(c) / 255 for c in (ar, ag, ab)]
    return nombre, n, metros, media, saturados


def muestras():
    for nombre, zona in MUESTRAS.items():
        salida = subprocess.run(["magick", CONCEPTO, "-crop", zona, "+repage", "-kmeans", "6", "-format", "%c",
                                 "histogram:info:-"], capture_output=True, text=True).stdout
        grupos = sorted(((int(l.split(":")[0]), l.split("(")[1].split(")")[0]) for l in salida.splitlines() if "(" in l),
                        reverse=True)
        print(f"{nombre:14} {zona:16} " + " | ".join(color for _, color in grupos))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--solo", help="materiales separados por comas")
    parser.add_argument("--vista", help="carpeta para el color tal como se verá en pantalla (sin dividir por la luz)")
    parser.add_argument("--procesos", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--muestras", action="store_true", help="vuelve a medir los colores del concepto")
    parser.add_argument("--escala", type=float, default=1.0, help="tamaño reducido para pruebas rápidas (no publicar)")
    args = parser.parse_args()
    if args.muestras:
        muestras()
        return
    nombres = [s.strip() for s in args.solo.split(",")] if args.solo else list(MATERIALES)
    os.makedirs(SALIDA, exist_ok=True)
    if args.vista:
        os.makedirs(args.vista, exist_ok=True)
    # Las grandes primero, para repartir mejor el trabajo.
    nombres.sort(key=lambda k: -MATERIALES[k][0])
    with ProcessPoolExecutor(max_workers=args.procesos) as pool:
        for nombre, n, metros, media, saturados in pool.map(generar, nombres, [args.vista] * len(nombres), [args.escala] * len(nombres)):
            aviso = f"  ({saturados} tonos recortados por la luz)" if saturados else ""
            print(f"{nombre:18} {n:5} px  {metros:3} m  {n / metros:6.1f} px/m  albedo medio "
                  f"({media[0]:.2f}, {media[1]:.2f}, {media[2]:.2f}){aviso}", flush=True)


if __name__ == "__main__":
    main()
