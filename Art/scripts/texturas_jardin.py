#!/usr/bin/env python3
"""Texturas pintadas del Jardín del Último Atardecer a partir del concepto (C05, estilo pintado).

Uso, desde la raíz del repositorio:
    python3 Art/scripts/texturas_jardin.py [--solo "Hierba,Sendero"] [--procesos 6]
    python3 Art/scripts/texturas_jardin.py --escala 0.5 --vista /tmp/prueba   # prueba rápida, fuera del proyecto
    python3 Art/scripts/texturas_jardin.py --vistas      # hoja de contacto y comparaciones con el concepto
    python3 Art/scripts/texturas_jardin.py --muestras    # vuelve a medir los colores del concepto

Hermano de texturas_concepto.py (Valdara), del que toma el ruido, las celdas y la escritura de PNG. Dibuja
una textura repetible por material en ElBosque/Assets/_Project/Art/Textures/Jardin/<material>.png (tabla
del §5 de Art/JardinUltimo/PLANO-JARDIN.md), sin dependencias: solo la biblioteca estándar, e ImageMagick
para medir el concepto y montar las vistas. SandboxBuilder.JardinKit.cs las carga con filtrado trilineal
y fija `_MapScale` con los metros de cada una (la tabla MATERIALES de abajo y la de JardinMaterials van a
la par).

De dónde sale cada cosa:
- Colores: medidos con k-means (ImageMagick) en zonas del concepto
  Art/Regions/conceptos-v1/02-jardin-ultimo-atardecer.png; las zonas están en MUESTRAS.
- Formas: dibujadas aquí a la resolución final (losas en hiladas con el trazo torcido a mano, hiladas
  concéntricas, la flor de ocho pétalos del mosaico, hojas de arce caídas, sillares, vetas...). El concepto
  tiene unos 66 px por metro junto a la fuente: ampliado solo daría manchas borrosas.
- Luz: el concepto ya trae la luz pintada y el juego la vuelve a poner (Shaders/Dibujo.shader con el sol
  de SandboxBuilder.BuildJardinLighting). Cada color se divide por esa luz en espacio lineal. Aquí el sol
  viene de detrás de la escena: los suelos y las caras de arriba están al sol y las caras verticales que
  ve la cámara, en sombra. Cada material se calibra con la luz de lo que más se ve de él en la pintura
  (columna «luz» de MATERIALES). Si cambia la luz del juego, se cambian las constantes y se vuelve a ejecutar.
- Orientación: el PNG se ve como el plano, con el este a la derecha y el norte arriba (el sombreador
  proyecta u = x, v = z en los suelos y v = altura en los muros).
"""

import argparse
import bisect
import math
import os
import random
import subprocess
import sys
import tempfile
from array import array
from concurrent.futures import ProcessPoolExecutor

sys.dont_write_bytecode = True  # importar al hermano no tiene que dejar cachés en Art/scripts
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from texturas_concepto import (a_bytes, azar, campo, fbm, gamma, gradiente, grietas_campo,  # noqa: E402
                               guardar_png, hileras, lineal, mezcla, sombreado, suave, suave_min, voronoi)

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SALIDA = os.path.join(RAIZ, "ElBosque", "Assets", "_Project", "Art", "Textures", "Jardin")
CONCEPTO = os.path.join(RAIZ, "Art", "Regions", "conceptos-v1", "02-jardin-ultimo-atardecer.png")
VISTAS = os.path.join(RAIZ, "Art", "JardinUltimo", "vistas", "texturas")

# ---------- Luz del juego ----------
# Sol y ambiente de SandboxBuilder.BuildJardinLighting; tono de sombra, realce y manchas de la hierba de
# SandboxBuilder.JMat (JardinShade, _HighlightBoost, _PatchDark y _PatchLight).
SOL, SOL_INTENSIDAD, SOL_ALTURA = (1.0, 0.8, 0.58), 1.25, 38.0
CIELO, HORIZONTE = (0.7, 0.6, 0.66), (0.62, 0.48, 0.44)
TONO_SOMBRA = (0.74, 0.56, 0.6)
REALCE, AMBIENTE = 0.1, 0.45
MANCHA_OSCURA, MANCHA_CLARA = (0.9, 0.92, 0.88), (1.08, 1.03, 0.9)


def _lineal_unity(c):
    """Como pasa Unity un color de material a lineal: por encima de 1 usa la potencia 2,2."""
    return c ** 2.2 if c >= 1.0 else lineal(c)


_sol = [lineal(c) * SOL_INTENSIDAD for c in SOL]
_cielo, _horizonte = [lineal(c) for c in CIELO], [lineal(c) for c in HORIZONTE]
# Realce de las caras de arriba: el sombreador lo gradúa con smoothstep(0,45, 0,95, n·sol) y en un suelo
# n·sol es el seno de la altura del sol.
_realce = 1.0 + REALCE * suave(0.45, 0.95, math.sin(math.radians(SOL_ALTURA)))
# El ambiente se pide en la dirección normal·0,5 + (0, 0,6, 0): recto hacia arriba en los suelos (cielo)
# y a unos 50° de altura en las caras verticales (0,77 de cielo y 0,23 de horizonte).
_alto_pared = 0.6 / math.hypot(0.6, 0.5)
# Las manchas grandes de la hierba: el escalón medio del sombreador cae cerca del 48 % entre las dos.
_mancha = [_lineal_unity(o) + (_lineal_unity(c) - _lineal_unity(o)) * 0.48 for o, c in zip(MANCHA_OSCURA, MANCHA_CLARA)]
LUZ = {
    # Suelos y caras de arriba: sol de lleno, con su realce, y ambiente de cielo.
    "sol": [s * _realce + AMBIENTE * c for s, c in zip(_sol, _cielo)],
    # Caras verticales que ve la cámara (muros, pilares, troncos, estatuas): sol × tono de sombra + ambiente.
    "sombra": [s * lineal(t) + AMBIENTE * (h + (c - h) * _alto_pared)
               for s, t, c, h in zip(_sol, TONO_SOMBRA, _cielo, _horizonte)],
}
LUZ["hierba"] = [l * k for l, k in zip(LUZ["sol"], _mancha)]

# Dirección de la luz pintada en la textura (x derecha, y abajo en el PNG, z fuera de la superficie).
# Suelo: el sol del juego visto desde arriba (Euler 38°, 220°: viene del noreste, la derecha y arriba del
# PNG). Muros: están en sombra y los alumbra el cielo, desde arriba y algo desde la derecha.
L_SUELO = (0.507, -0.604, 0.616)
L_MURO = (0.28, -0.7, 0.66)

# ---------- Colores del concepto (02-jardin-ultimo-atardecer.png) ----------
# Zonas medidas (ancho x alto + x + y) con `magick ... -kmeans`; ver --muestras. Las «al sol» calibran los
# materiales de luz «sol» y las «en sombra», los de luz «sombra».
MUESTRAS = {
    # Suelos y caras de arriba, al sol.
    "sendero (entrada)": "100x40+640+835", "sendero (arco)": "70x30+690+770", "sendero (izquierda)": "60x30+600+760",
    "anillo (este)": "50x60+1100+470", "anillo (sur)": "100x25+850+650",
    "bordillo del anillo": "15x35+1140+505", "bordillo de la entrada": "42x40+568+960", "bordillo (sur)": "60x30+960+640",
    "huellas de la escalinata": "90x4+870+252", "losas de alcoba (cierva)": "56x16+304+704",
    "losas de alcoba (coneja)": "80x20+1280+708", "remate de pilar (arriba)": "44x12+276+718",
    "mosaico: flor": "170x60+840+142", "mosaico: botón": "30x10+910+165", "mosaico: disco oscuro": "30x8+870+150",
    "mosaico: cenefa": "80x5+890+205", "mosaico: losas doradas": "60x10+895+212", "mosaico: banda (oeste)": "40x16+790+160",
    "mosaico: hiladas (SO)": "60x16+760+215", "mosaico: borde sur": "100x8+860+244",
    "hierba (entrada)": "60x25+300+790", "hierba (mirador)": "60x30+1230+465", "hierba (alcoba)": "60x20+1120+690",
    "hierba (santuario)": "50x25+905+705", "hojas en la hierba": "40x20+330+770", "hojas en el sendero": "50x25+570+965",
    "musgo (roca SO)": "75x30+272+912", "musgo (roca O)": "70x22+40+488",
    "tierra (maceta)": "20x8+362+420", "tierra (santuario)": "60x14+1040+770",
    # Caras verticales, en sombra.
    "sillares (pilar del arco)": "48x69+462+873", "sillares (columna del arco)": "30x60+838+850",
    "sillares (muro sur)": "94x40+983+920", "sillares (fuente)": "20x22+788+588", "contrahuellas": "90x5+870+258",
    "pilar de alcoba (cierva)": "26x34+292+732", "pilar de alcoba (coneja)": "28x28+1242+716",
    "remate de pilar (frente)": "58x13+457+850", "estela": "26x60+722+95", "mirador": "20x60+1345+270",
    "estatua coneja": "36x38+1350+626", "estatua cierva": "50x44+222+604", "cierva guardiana": "60x40+1140+110",
    "roca (sombra)": "36x35+287+952", "roca (luz)": "42x50+330+930", "roca (NE)": "80x70+1370+170",
    "tronco (SO)": "32x64+80+926", "tronco (arce del jardín)": "22x40+1195+320", "tronco al sol (NO)": "22x56+424+108",
    "banco (respaldo)": "54x24+928+723", "banco (asiento)": "56x17+937+743", "banco de la fuente": "60x40+695+380",
    "marco (poste)": "13x40+445+230", "marco (viga)": "50x8+330+300", "puerta del invernadero": "30x40+392+355",
}

# Paletas: color tal como se ve en la pintura; las que llevan pesos son [(color, peso), ...].
# Losas de los caminos al sol: melocotón casi plano, con alguna más rosada. El rojo de la pintura está
# saturado (253) en todo el suelo al sol.
LOSA = [((253, 176, 121), 46), ((251, 168, 115), 28), ((243, 154, 107), 18), ((229, 137, 97), 8)]
# El paseo de la fuente es un punto más rosado y su bordillo, más claro.
LOSA_ANILLO = [((250, 165, 116), 50), ((241, 151, 105), 30), ((229, 137, 94), 15), ((252, 174, 122), 5)]
BORDILLO = [((254, 188, 140), 45), ((251, 178, 130), 30), ((253, 183, 135), 25)]
LOSA_PLATAFORMA = [((250, 166, 123), 40), ((241, 150, 107), 34), ((229, 138, 100), 14), ((251, 176, 132), 12)]
JUNTA = (180, 93, 64)
LOSA_CLARO, LOSA_CALIDO = (255, 198, 142), (255, 214, 166)
# Mosaico de la terraza: flor en naranjas y dorados sobre un disco de piedra rosa oscura, cenefa clara,
# dos bandas de losas grandes con algunas doradas e hiladas rosadas hasta el borde.
PETALO = [(250, 141, 78), (242, 133, 80), (236, 128, 82)]
PETALO_LUZ, PETALO_SOMBRA, PETALO_NERVIO = (253, 160, 86), (216, 116, 80), (204, 104, 72)
BOTON, BOTON_LUZ, BOTON_SOMBRA = (253, 170, 82), (254, 190, 106), (240, 134, 68)
SEPALO = [(247, 146, 70), (240, 130, 64)]
CONTORNO_FLOR = (150, 76, 60)
MOSAICO = {
    "disco": [((185, 105, 87), 50), ((179, 100, 84), 50)],
    "cenefa": [((249, 156, 97), 60), ((243, 147, 93), 40)],
    "banda": [((186, 103, 80), 46), ((200, 112, 84), 26), ((170, 92, 72), 12), ((250, 160, 94), 11), ((244, 134, 62), 5)],
    "banda 2": [((204, 115, 84), 40), ((188, 104, 79), 30), ((220, 128, 90), 16), ((249, 158, 95), 9), ((244, 138, 66), 5)],
    # Las hiladas de fuera pasan de la piedra oscura de las bandas a la clara del borde de la terraza.
    "hilada": [((206, 116, 84), 40), ((192, 107, 80), 28), ((220, 128, 90), 20), ((246, 150, 74), 6), ((180, 99, 75), 6)],
    "hilada clara": [((246, 154, 107), 40), ((237, 143, 99), 32), ((251, 163, 113), 18), ((224, 130, 92), 10)],
}
JUNTA_MOSAICO = (146, 76, 58)
# Césped de otoño al sol: ocre dorado, no verde.
HIERBA = [(74, 58, 24), (108, 74, 29), (134, 88, 34), (156, 99, 39), (174, 110, 40), (188, 120, 42), (214, 134, 42)]
HOJAS = [((251, 167, 38), 30), ((249, 146, 24), 28), ((238, 128, 40), 18), ((224, 104, 30), 12), ((248, 182, 68), 8),
         ((212, 84, 42), 4)]
HOJAS_ROJAS = [((238, 128, 40), 26), ((224, 104, 30), 26), ((214, 82, 44), 24), ((249, 146, 24), 16), ((190, 60, 40), 8)]
MUSGO = [(104, 70, 40), (128, 86, 39), (146, 96, 40), (166, 108, 40), (186, 118, 42), (222, 143, 47)]
TIERRA = [(70, 40, 20), (92, 51, 25), (114, 64, 31), (136, 76, 37), (158, 90, 46)]
# Piedra en las caras en sombra: sillares rosa tostado, piedra clara de remates y piedra de estatua.
SILLAR = [((176, 103, 81), 34), ((190, 112, 86), 26), ((162, 94, 75), 22), ((146, 84, 67), 10), ((202, 121, 92), 8)]
JUNTA_SILLAR = (112, 63, 51)
SILLAR_CLARO, SILLAR_CALIDO = (206, 126, 95), (216, 136, 102)
# La piedra clara se ve sobre todo por arriba (albardillas, remates, bordillos), al sol: se calibra con sus
# caras de arriba y, con el tono de sombra del juego, sus frentes salen como en la pintura (≈ 192, 111, 90).
PIEDRA_CLARA = [((253, 184, 135), 45), ((251, 177, 128), 35), ((247, 167, 119), 20)]
JUNTA_CLARA = (206, 120, 84)
ESTATUA = [(168, 100, 78), (180, 108, 84), (190, 115, 89), (199, 122, 94), (209, 130, 100)]
# Peñascos: malva tostado en sombra, con las caras de arriba más claras.
ROCA = [(92, 58, 54), (108, 69, 64), (122, 77, 70), (136, 85, 74), (152, 94, 78)]
ROCA_LUZ, ROCA_GRIETA = (178, 108, 86), (70, 43, 38)
CORTEZA = [(55, 27, 18), (77, 39, 29), (95, 49, 38), (117, 57, 38), (147, 70, 40)]
MADERA = [(128, 65, 45), (152, 77, 50), (170, 86, 53), (190, 96, 58)]
MADERA_VETA, MADERA_LUZ = (102, 53, 38), (208, 112, 68)
MARCO = [(106, 49, 31), (126, 58, 34), (144, 68, 38), (162, 77, 44)]
MARCO_VETA, MARCO_LUZ = (84, 39, 27), (186, 93, 54)

# ---------- Utilidades ----------


def elegir(paleta, a):
    """Color de una paleta con pesos para un azar `a` de 0 a 1."""
    a *= sum(peso for _, peso in paleta)
    for color, peso in paleta:
        a -= peso
        if a <= 0.0:
            return color
    return paleta[-1][0]


def cuantil(valores, q):
    """Valor por debajo del cual queda la proporción q de un campo (sobre una muestra)."""
    orden = sorted(valores[::max(1, len(valores) // 20000)])
    return orden[min(len(orden) - 1, int(q * len(orden)))]


def desvio(n, m, semilla, amplitud_m, celdas=(1.5, 4.0)):
    """Dos campos de desplazamiento en px que tuercen las juntas como un trazo a mano."""
    a = 2.0 * amplitud_m * n / m
    octavas = [(m * celdas[0], 0.6), (m * celdas[1], 0.4)]
    return (array("f", [(v - 0.5) * a for v in fbm(n, semilla, octavas)]),
            array("f", [(v - 0.5) * a for v in fbm(n, semilla + 1, octavas)]))


def celdas_hiladas(n, altos, largos, semilla, suavidad=1.5, tuerce=None, partidas=0.0, ladeo=0.0):
    """Hiladas de piezas rectangulares continuas al repetirse, con el trazo de la pintura: `tuerce`
    (dos campos de px) ondula las juntas, `ladeo` inclina cada junta vertical (px por px) y `partidas`
    es la proporción de piezas partidas en dos a lo alto. altos: alto de cada hilada en px (suman n);
    largos: (mínimo, máximo) en px. Devuelve el id de cada pieza y la distancia en px a su borde."""
    rnd = random.Random(semilla)
    filas, arriba = [], 0
    for alto in altos:
        piezas, total = [], 0.0
        while total < n:
            piezas.append(rnd.uniform(*largos))
            total += piezas[-1]
        escala = n / total
        inicios, x = [], 0.0
        for largo in piezas:
            inicios.append(x)
            x += largo * escala
        cantidad = len(piezas)
        ladeos = [rnd.uniform(-ladeo, ladeo) for _ in range(cantidad)]
        cortes = [rnd.uniform(0.42, 0.58) if rnd.random() < partidas else 0.0 for _ in range(cantidad)]
        filas.append((arriba, alto, rnd.uniform(0, n), inicios, ladeos, cortes, cantidad))
        arriba += alto
    tops = [f[0] for f in filas]
    ids = array("i", [0]) * (n * n)
    borde = campo(n)
    dx, dy = tuerce if tuerce else (None, None)
    for y in range(n):
        for x in range(n):
            i = y * n + x
            if dx is None:
                xw, yw = x + 0.5, y + 0.5
            else:
                xw, yw = x + 0.5 + dx[i], (y + 0.5 + dy[i]) % n
            r = bisect.bisect_right(tops, yw) - 1
            top, alto, desfase, inicios, ladeos, cortes, cantidad = filas[r]
            v = yw - top
            dv = v - alto * 0.5
            xs = (xw - desfase) % n
            k = bisect.bisect_right(inicios, xs) - 1
            izq = inicios[k] + ladeos[k] * dv
            if xs < izq:
                k -= 1
                if k < 0:
                    k, xs = cantidad - 1, xs + n
                izq = inicios[k] + ladeos[k] * dv
            k1 = k + 1
            der = (inicios[k1] + ladeos[k1] * dv) if k1 < cantidad else (n + ladeos[0] * dv)
            if xs >= der:
                k = k1
                if k >= cantidad:
                    k, xs = 0, xs - n
                izq = inicios[k] + ladeos[k] * dv
                k1 = k + 1
                der = (inicios[k1] + ladeos[k1] * dv) if k1 < cantidad else (n + ladeos[0] * dv)
            corte = cortes[k]
            if corte > 0.0:
                vc = alto * corte
                if v < vc:
                    sub, v0, v1 = 1, v, vc - v
                else:
                    sub, v0, v1 = 2, v - vc, alto - v
            else:
                sub, v0, v1 = 0, v, alto - v
            ids[i] = (r * 1024 + k) * 4 + sub
            borde[i] = suave_min((xs - izq, der - xs, v0, v1), suavidad)
    return ids, borde


# Forma de los anillos del mosaico: la terraza es una elipse de semiejes 6,1 (x) y 4,8 (z) y en la pintura
# los anillos pasan de redondos en la flor a seguir esa elipse en el borde. El anillo ρ tiene semiejes
# ρ (x) y ρ·k(ρ) (z), con k = 1 en el centro y 4,8/6,1 lejos.
ACHATADO, RADIO_ACHATADO = 4.8 / 6.1, 2.6


def forma_terraza(tope=14.0, paso=0.004):
    k, dk = [], []
    for i in range(int(tope / paso) + 2):
        rho = i * paso
        e = math.exp(-(rho / RADIO_ACHATADO) ** 2)
        k.append(ACHATADO + (1.0 - ACHATADO) * e)
        dk.append(-(1.0 - ACHATADO) * e * 2.0 * rho / RADIO_ACHATADO ** 2)
    return k, dk, 1.0 / paso


def celdas_anillos(n, metros, anillos, semilla, suavidad=2.0, forma=None, tuerce=None):
    """Losas en anillos alrededor del centro del dibujo, que está en la esquina (0, 0) de la textura:
    con el dibujo pegado al objeto, su origen cae justo ahí (como «Losas de plaza» de Valdara).
    anillos: (radio exterior en m, piezas, clase, ángulo real) de dentro afuera; piezas es un número (iguales,
    desde el este) o el (mínimo, máximo) en m de su largo. forma: None para círculos o `forma_terraza()`
    para anillos que se achatan; en esos, «ángulo real» corta las piezas por el ángulo verdadero y no por
    el de la elipse. tuerce: dos campos (m) que ondulan el radio y el arco. Devuelve id (anillo·4096 +
    pieza) y distancia al borde en px."""
    px_m = n / metros
    bordes = [0.0] + [a[0] for a in anillos]
    rnd = random.Random(semilla)
    vuelta = 2.0 * math.pi
    cortes = []
    for k, (_, piezas, _, _) in enumerate(anillos):
        medio = (bordes[k] + bordes[k + 1]) * 0.5
        if isinstance(piezas, int):
            cortes.append(([vuelta * j / piezas for j in range(piezas)], 0.0))
            continue
        if forma:
            medio *= 0.5 * (1.0 + forma[0][min(len(forma[0]) - 1, int(medio * forma[2]))])
        angulos, a = [], 0.0
        while a < vuelta * medio:
            angulos.append(a)
            a += rnd.uniform(*piezas)
        cortes.append(([x * vuelta / a for x in angulos], rnd.uniform(0, vuelta)))
    ids = array("i", [0]) * (n * n)
    borde = campo(n)
    mitad = n / 2.0
    ultimo = len(anillos) - 1
    if forma:
        kt, dkt, inv_paso = forma
        tope = len(kt) - 1
    tr, tt = tuerce if tuerce else (None, None)
    for y in range(n):
        dy = y + 0.5
        dy = dy - n if dy > mitad else dy
        z = -dy / px_m
        for x in range(n):
            dx = x + 0.5
            dx = dx - n if dx > mitad else dx
            xm = dx / px_m
            i = y * n + x
            r = math.hypot(xm, z)
            th = math.atan2(z, xm)
            if forma:
                # ρ por punto fijo (converge rápido: k cambia despacio) y las escalas locales de la elipse.
                rho = r
                for _ in range(4):
                    kk = kt[min(tope, int(rho * inv_paso))]
                    rho = math.sqrt(xm * xm + (z / kk) ** 2)
                if rho < 1e-6:
                    rho = 1e-6
                j = min(tope, int(rho * inv_paso))
                kk = kt[j]
                c, s = xm / rho, z / (rho * kk)
                escala_r = (1.0 + rho * dkt[j] * s * s / kk) / math.sqrt(c * c + s * s / (kk * kk))
                escala_t = rho * math.sqrt(s * s + kk * kk * c * c)
                phi = math.atan2(s, c)
            else:
                rho, escala_r, escala_t, phi = r, 1.0, r, th
            if tr is not None:
                rho += tr[i]
            k = bisect.bisect_right(bordes, rho) - 1
            if k > ultimo:
                k = ultimo
            elif k < 0:
                k = 0
            angulos, fase = cortes[k]
            if anillos[k][3]:
                a, largo = th, r
            else:
                a, largo = phi, escala_t
            if tt is not None and largo > 1e-6:
                a += tt[i] / largo
            a = (a - fase) % vuelta
            p = bisect.bisect_right(angulos, a) - 1
            fin = angulos[p + 1] if p + 1 < len(angulos) else vuelta
            ids[i] = k * 4096 + p
            dentro = (rho - bordes[k]) * escala_r if k > 0 else 1e9
            if len(angulos) > 1:
                borde[i] = suave_min((dentro * px_m, (bordes[k + 1] - rho) * escala_r * px_m,
                                      (a - angulos[p]) * largo * px_m, (fin - a) * largo * px_m), suavidad)
            else:
                borde[i] = suave_min((dentro * px_m, (bordes[k + 1] - rho) * escala_r * px_m, 1e9), suavidad)
    return ids, borde


def rajas(n, semilla, cantidad, largo, quiebro=0.45):
    """Grietas largas de pocos quiebros (0 nada, 1 grieta), continuas al repetirse."""
    rnd = random.Random(semilla)
    salida = campo(n)
    for _ in range(cantidad):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        angulo = rnd.uniform(0, 2 * math.pi)
        total = rnd.uniform(*largo)
        tramo_, paso = rnd.uniform(8, 22), 0.0
        while paso < total:
            if tramo_ <= 0.0:
                angulo += rnd.uniform(-quiebro, quiebro)
                tramo_ = rnd.uniform(8, 22)
            x += math.cos(angulo) * 0.7
            y += math.sin(angulo) * 0.7
            paso += 0.7
            tramo_ -= 0.7
            ancho = 1.1 * max(0.0, math.sin(math.pi * paso / total)) ** 0.5 + 0.2
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1):
                    px, py = int(x) + ox, int(y) + oy
                    a = max(0.0, min(1.0, ancho - math.hypot(px + 0.5 - x, py + 0.5 - y) + 0.5))
                    j = (py % n) * n + px % n
                    if a > salida[j]:
                        salida[j] = a
    return salida


# ---------- Losas y sillares ----------


def color_pieza(paleta, semilla, variacion=0.03):
    """Función id → color de la pieza: uno de la paleta con una variación pequeña de valor y de tono."""
    def color(pid):
        c = elegir(paleta, azar(pid, semilla, 1))
        k = 1.0 + variacion * (azar(pid, semilla, 2) * 2.0 - 1.0)
        t = variacion * 0.7 * (azar(pid, semilla, 3) * 2.0 - 1.0)
        return (c[0] * k, c[1] * k * (1.0 + t), c[2] * k * (1.0 + 1.5 * t))
    return color


def pintar_losas(n, ids, borde, p, semilla):
    """Piezas de piedra con el trazo del concepto: color casi plano por pieza, junta fina y oscura,
    canto con un toque de luz hacia el sol y de sombra al otro lado, manchas de pincel de borde nítido
    (distintas en cada pieza) y un grano muy leve."""
    m = p["metros"]
    junta, bisel = p["junta"], p["bisel"]
    color_de = p["color"]
    jr, jg, jb = p.get("junta_color", JUNTA)
    manchas = fbm(n, semilla + 1, [(m * 1.3, 0.45), (m * 3.1, 0.33), (m * 7, 0.22)])
    grano = fbm(n, semilla + 2, [(max(2, n // 14), 0.5), (max(2, n // 6), 0.5)])
    u_osc = cuantil(manchas, p.get("parte_oscura", 0.18))
    u_cla = cuantil(manchas, 1.0 - p.get("parte_clara", 0.16))
    filo = p.get("filo", 0.012)
    relieve = p.get("relieve", 0.5)
    altura = campo(n)
    tope = bisel * relieve
    # La junta engorda y adelgaza a lo largo del trazo (de 0,6 a 1,4 veces su medio grosor).
    trazo = p.get("trazo", 0.4)
    dentro = array("f", [borde[i] - junta * (1.0 + trazo * (2.0 * manchas[i] - 1.0)) for i in range(n * n)])
    for i in range(n * n):
        d = dentro[i]
        if d > 0.0:
            t = d / bisel
            altura[i] = t * t * (3.0 - 2.0 * t) * tope if t < 1.0 else tope
    luz = sombreado(n, altura, p.get("luz", L_SUELO), p.get("fuerza", 0.3))
    mo = p.get("mancha", (0.975, 0.94, 0.915))
    claro = p.get("claro", LOSA_CLARO)
    calido = p.get("calido", LOSA_CALIDO)
    f_osc, f_cla = p.get("manchas", 1.0), 0.3 * p.get("manchas", 1.0)
    g_amp = 2.0 * p.get("grano", 0.03)
    ocl, ancho_ocl = p.get("oclusion", 0.04), bisel * 1.6
    R, G, B = campo(n), campo(n), campo(n)
    cache = {}
    for y in range(n):
        fila = y * n
        for x in range(n):
            i = fila + x
            d = dentro[i]
            g = grano[i]
            if d <= -0.5:
                k = 0.93 + 0.14 * g
                R[i], G[i], B[i] = jr * k, jg * k, jb * k
                continue
            pid = ids[i]
            base = cache.get(pid)
            if base is None:
                c = color_de(pid)
                base = cache[pid] = (c[0], c[1], c[2], int(azar(pid, semilla, 7) * n), int(azar(pid, semilla, 8) * n))
            cr, cg, cb = base[0], base[1], base[2]
            t = manchas[((y + base[4]) % n) * n + (x + base[3]) % n]
            if t < u_osc:
                a = f_osc * suave(u_osc, u_osc - filo, t)
                cr *= 1.0 - a * (1.0 - mo[0])
                cg *= 1.0 - a * (1.0 - mo[1])
                cb *= 1.0 - a * (1.0 - mo[2])
            elif t > u_cla:
                a = f_cla * suave(u_cla, u_cla + filo, t)
                cr += (claro[0] - cr) * a
                cg += (claro[1] - cg) * a
                cb += (claro[2] - cb) * a
            f = luz[i] * (1.0 + g_amp * (g - 0.5))
            if d < ancho_ocl:
                f *= 1.0 - ocl * (1.0 - d / ancho_ocl)
            if f > 1.0:
                a = (f - 1.0) * 0.9
                a = 1.0 if a > 1.0 else a
                cr += (calido[0] - cr) * a
                cg += (calido[1] - cg) * a
                cb += (calido[2] - cb) * a
                f = 1.0 + (f - 1.0) * 0.25
            cr, cg, cb = cr * f, cg * f, cb * f
            if d < 0.5:
                a = d + 0.5
                cr, cg, cb = jr + (cr - jr) * a, jg + (cg - jg) * a, jb + (cb - jb) * a
            R[i], G[i], B[i] = cr, cg, cb
    return R, G, B


def muescas(R, G, B, n, borde, margen, semilla, cantidad, largo, fuerza=0.3):
    """Muescas y grietas finas dentro de las piezas (no pisan las juntas)."""
    grietas = rajas(n, semilla, cantidad, largo, 0.7)
    for i in range(n * n):
        a = grietas[i]
        if a > 0.0 and borde[i] > margen:
            k = 1.0 - fuerza * a
            R[i], G[i], B[i] = R[i] * k, G[i] * k * 0.97, B[i] * k * 0.95


# ---------- Hojas caídas ----------

# Lóbulos de la hoja de arce: (ángulo desde la punta, largo, medio ancho angular).
LOBULOS = ((0.0, 1.0, 0.56), (1.02, 0.86, 0.56), (-1.02, 0.86, 0.56), (2.0, 0.56, 0.5), (-2.0, 0.56, 0.5))


def hoja_arce(R, G, B, n, cx, cy, tam, giro, color, fase, sombra=(-1.2, 1.6), fuerza_sombra=0.3):
    """Hoja de arce caída: cinco lóbulos en punta, nervios más oscuros y una sombra corta hacia la cámara y
    a la izquierda (el sol viene de detrás a la derecha). tam: largo del lóbulo central en px."""
    cg_, sg_ = math.cos(giro), math.sin(giro)
    oscuro = (color[0] * 0.8, color[1] * 0.66, color[2] * 0.62)
    claro = (min(255.0, color[0] * 1.03), min(255.0, color[1] * 1.12), min(255.0, color[2] * 1.3))
    alcance = int(tam * 1.1) + 3

    def alfa(dx, dy):
        u, v = dx * cg_ + dy * sg_, -dx * sg_ + dy * cg_
        r = math.hypot(u, v)
        if r > tam * 1.1:
            return 0.0, 0.0, 9.0
        th = math.atan2(v, u)
        limite, nervio = (0.42 if abs(th) < 2.75 else 0.16), 9.0
        for a, largo, ancho in LOBULOS:
            d = abs(th - a)
            if d > math.pi:
                d = 2.0 * math.pi - d
            if d < ancho:
                e = largo * (1.0 - (d / ancho) ** 1.25)
                if e > limite:
                    limite, nervio = e, d * r
        limite *= tam * (1.0 + 0.05 * math.cos(th * 9.0 + fase))
        return max(0.0, min(1.0, limite - r + 0.5)), (min(1.0, r / limite) if limite > 0.0 else 1.0), nervio

    for py in range(int(cy) - alcance, int(cy) + alcance + 1):
        for px in range(int(cx) - alcance, int(cx) + alcance + 1):
            dx, dy = px + 0.5 - cx, py + 0.5 - cy
            a, t, nervio = alfa(dx, dy)
            i = (py % n) * n + px % n
            if a < 1.0 and fuerza_sombra > 0.0:
                s = alfa(dx - sombra[0], dy - sombra[1])[0] * (1.0 - a) * fuerza_sombra
                if s > 0.0:
                    R[i], G[i], B[i] = R[i] * (1.0 - s * 0.85), G[i] * (1.0 - s), B[i] * (1.0 - s)
            if a <= 0.0:
                continue
            # Más oscura hacia el centro y en los nervios; el canto que mira al sol, más claro.
            c = mezcla(color, oscuro, 0.55 * (1.0 - t) ** 1.4)
            if nervio < 0.7 and t < 0.9:
                c = mezcla(c, oscuro, 0.6 * (1.0 - nervio / 0.7))
            sol = (dx * L_SUELO[0] + dy * L_SUELO[1]) / tam
            if sol > 0.0:
                c = mezcla(c, claro, min(1.0, sol * 0.9) * t)
            R[i] += (c[0] - R[i]) * a
            G[i] += (c[1] - G[i]) * a
            B[i] += (c[2] - B[i]) * a
    # Pecíolo.
    largo = tam * 0.4
    for k in range(int(largo * 2) + 1):
        f = k / (largo * 2.0)
        px = cx - cg_ * largo * f + sg_ * 0.15 * largo * f * f
        py = cy - sg_ * largo * f - cg_ * 0.15 * largo * f * f
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                qx, qy = int(px) + ox, int(py) + oy
                a = max(0.0, min(1.0, 0.75 - math.hypot(qx + 0.5 - px, qy + 0.5 - py) + 0.5))
                if a > 0.0:
                    i = (qy % n) * n + qx % n
                    R[i] += (oscuro[0] - R[i]) * a
                    G[i] += (oscuro[1] - G[i]) * a
                    B[i] += (oscuro[2] - B[i]) * a


def hojarasca(R, G, B, n, m, semilla, por_m2, tam_m, paleta=HOJAS, donde=None):
    """Hojas de arce caídas repartidas al azar. tam_m: (mínimo, máximo) del largo en metros; `donde(x, y)`
    da de 0 a 1 la probabilidad de aceptar una hoja en ese punto (px)."""
    px_m = n / m
    rnd = random.Random(semilla)
    sombra = (-0.011 * px_m, 0.014 * px_m)
    for k in range(round(por_m2 * m * m)):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        tam = (tam_m[0] + (tam_m[1] - tam_m[0]) * rnd.random() ** 1.6) * px_m * 0.62
        giro, fase, a, b = rnd.uniform(0, 2 * math.pi), rnd.uniform(0, 6.28), rnd.random(), rnd.random()
        if donde and b > donde(x, y):
            continue
        hoja_arce(R, G, B, n, x, y, tam, giro, elegir(paleta, a), fase, sombra)


def motas(R, G, B, n, m, semilla, por_m2, radio_m, paleta):
    """Motas alargadas (hojitas y pétalos diminutos) repartidas al azar."""
    px_m = n / m
    rnd = random.Random(semilla)
    for _ in range(round(por_m2 * m * m)):
        cx, cy = rnd.uniform(0, n), rnd.uniform(0, n)
        ra = rnd.uniform(*radio_m) * px_m
        rb = ra * rnd.uniform(0.45, 0.8)
        giro = rnd.uniform(0, math.pi)
        cg_, sg_ = math.cos(giro), math.sin(giro)
        color = elegir(paleta, rnd.random())
        alcance = int(ra) + 2
        for py in range(int(cy) - alcance, int(cy) + alcance + 1):
            for px in range(int(cx) - alcance, int(cx) + alcance + 1):
                dx, dy = px + 0.5 - cx, py + 0.5 - cy
                u, v = (dx * cg_ + dy * sg_) / ra, (-dx * sg_ + dy * cg_) / rb
                a = max(0.0, min(1.0, (1.0 - math.hypot(u, v)) * rb + 0.5))
                if a > 0.0:
                    i = (py % n) * n + px % n
                    R[i] += (color[0] - R[i]) * a
                    G[i] += (color[1] - G[i]) * a
                    B[i] += (color[2] - B[i]) * a


# ---------- Suelos ----------


def sendero(n, m):
    """Caminos: losas rosadas en hiladas irregulares (cada una de un alto, piezas de largos distintos,
    alguna partida en dos), con las juntas torcidas a mano y hojas sueltas."""
    px_m = n / m
    ids, borde = celdas_hiladas(n, hileras(n, 0.37 * px_m, 0.22, 401), (0.32 * px_m, 0.66 * px_m), 402,
                                suavidad=0.02 * px_m, tuerce=desvio(n, m, 403, 0.026), partidas=0.12, ladeo=0.2)
    R, G, B = pintar_losas(n, ids, borde, {
        "metros": m, "color": color_pieza(LOSA, 404, 0.03), "junta": 0.008 * px_m, "bisel": 0.026 * px_m,
    }, 405)
    muescas(R, G, B, n, borde, 0.03 * px_m, 406, round(m * m * 1.6), (0.03 * px_m, 0.1 * px_m), 0.22)
    hojarasca(R, G, B, n, m, 407, 0.8, (0.09, 0.2))
    return R, G, B


def anillo(n, m):
    """Paseo de la fuente: hiladas concéntricas de losas rosadas (cuatro entre los radios 5,04 y 5,91) con
    una hilada de bordillo más clara en cada borde del paseo (4,85–5,04 y 5,91–6,10). Dentro y fuera
    siguen las hiladas, por si el paseo se ensancha."""
    px_m = n / m
    largo, largo_bordillo = (0.28, 0.5), (0.28, 0.42)
    anillos = [(0.35, 1, "losa", False)]
    anillos += [(0.35 + k * 0.225, largo, "losa", False) for k in range(1, 21)]
    anillos.append((5.04, largo_bordillo, "bordillo", False))
    anillos += [(5.04 + k * 0.2175, largo, "losa", False) for k in range(1, 5)]
    anillos.append((6.10, largo_bordillo, "bordillo", False))
    while anillos[-1][0] < 11.6:
        anillos.append((anillos[-1][0] + 0.22, largo, "losa", False))
    tr, tt = desvio(n, m, 411, 0.007, (3.0, 8.0))
    tuerce = (array("f", [v / px_m for v in tr]), array("f", [v / px_m for v in tt]))
    ids, borde = celdas_anillos(n, m, anillos, 412, suavidad=0.018 * px_m, tuerce=tuerce)
    losa, bordillo = color_pieza(LOSA_ANILLO, 413, 0.02), color_pieza(BORDILLO, 414, 0.015)
    clases = [a[2] for a in anillos]
    R, G, B = pintar_losas(n, ids, borde, {
        "metros": m, "color": lambda pid: (bordillo if clases[pid >> 12] == "bordillo" else losa)(pid),
        "junta": 0.007 * px_m, "bisel": 0.026 * px_m,
    }, 415)
    muescas(R, G, B, n, borde, 0.03 * px_m, 416, round(m * m * 1.2), (0.03 * px_m, 0.09 * px_m), 0.22)
    hojarasca(R, G, B, n, m, 417, 0.55, (0.08, 0.19))
    return R, G, B


# Flor del mosaico, en metros desde el centro: botón, ocho pétalos (3,4 m de diámetro) y ocho sépalos.
FLOR_BOTON, FLOR_PETALO, FLOR_ANCHO = 0.44, (0.2, 1.7), 0.4
FLOR_SEPALO, FLOR_ANCHO_SEPALO, FLOR_CONTORNO = (1.15, 1.52), 0.07, 0.013


def flor_mosaico(R, G, B, n, m, semilla):
    """Flor dorada de ocho pétalos en el centro (la esquina de la textura): pétalos en punta hacia los
    ocho rumbos, con nervio central y una mitad algo más clara, sépalos pequeños entre ellos y botón."""
    px_m = n / m
    radio = FLOR_PETALO[1] + 0.03
    alcance = int(radio * px_m) + 2
    manchas = fbm(n, semilla, [(m * 2, 0.5), (m * 5, 0.5)])
    grano = fbm(n, semilla + 1, [(n // 14, 0.5), (n // 6, 0.5)])
    u_osc, u_cla = cuantil(manchas, 0.26), cuantil(manchas, 0.8)
    octavo, medio_px = math.pi / 4.0, 0.5 / px_m
    p0, p1 = FLOR_PETALO
    s0, s1 = FLOR_SEPALO
    for yy in range(-alcance, alcance + 1):
        z = -(yy + 0.5) / px_m
        for xx in range(-alcance, alcance + 1):
            x = (xx + 0.5) / px_m
            r = math.hypot(x, z)
            if r > radio:
                continue
            i = (yy % n) * n + xx % n
            th = math.atan2(z, x)
            t = manchas[i]
            d = FLOR_BOTON - r
            if d > -medio_px:
                c = BOTON_LUZ if r < 0.2 else BOTON
                if 0.2 <= r < 0.218 or 0.3 <= r < 0.31:
                    c = BOTON_SOMBRA
                elif t < u_osc:
                    c = mezcla(c, BOTON_SOMBRA, 0.45)
            else:
                k = round(th / octavo)
                a = th - k * octavo
                largo, ancho = r * math.cos(a), r * math.sin(a)
                s = (largo - p0) / (p1 - p0)
                d = -1.0
                if 0.0 < s < 1.0:
                    # Pétalo grueso, más ancho pasada la mitad; junto al botón se toca con sus vecinos y
                    # los separa una línea (la bisectriz entre los dos).
                    s = s ** 1.3
                    d = min(FLOR_ANCHO * (4.0 * s * (1.0 - s)) ** 0.7 - abs(ancho), r * math.sin(octavo * 0.5 - abs(a)) + 0.004)
                if d > -medio_px:
                    c = PETALO[k % 3]
                    c = mezcla(c, PETALO_LUZ, 0.7 * suave(0.5, 0.05, s) + (0.2 if ancho > 0.0 else 0.0))
                    if t < u_osc:
                        c = mezcla(c, PETALO_SOMBRA, 0.3)
                    elif t > u_cla:
                        c = mezcla(c, PETALO_LUZ, 0.25)
                    if abs(ancho) < 0.007 and s < 0.9:
                        c = mezcla(c, PETALO_NERVIO, 0.7)
                else:
                    k = math.floor(th / octavo)
                    a = th - (k + 0.5) * octavo
                    largo, ancho = r * math.cos(a), r * math.sin(a)
                    s = (largo - s0) / (s1 - s0)
                    if not 0.0 < s < 1.0:
                        continue
                    d = FLOR_ANCHO_SEPALO * 4.0 * s * (1.0 - s) - abs(ancho)
                    if d <= -medio_px:
                        continue
                    c = SEPALO[k % 2]
                    if t < u_osc:
                        c = mezcla(c, PETALO_SOMBRA, 0.4)
            g = 1.0 + 0.05 * (grano[i] - 0.5)
            c = mezcla(CONTORNO_FLOR, (c[0] * g, c[1] * g, c[2] * g), max(0.0, min(1.0, (d - FLOR_CONTORNO) * px_m + 0.5)))
            cubre = max(0.0, min(1.0, d * px_m + 0.5))
            R[i] += (c[0] - R[i]) * cubre
            G[i] += (c[1] - G[i]) * cubre
            B[i] += (c[2] - B[i]) * cubre


def mosaico(n, m):
    """Suelo de la terraza de la Guardiana: la flor dorada sobre un disco de piedra rosa oscura en 16
    gajos, cenefa clara, dos bandas de losas grandes con algunas doradas e hiladas rosadas que se van
    achatando hasta seguir la elipse de la terraza (una junta cae justo en su borde, ρ = 6,1)."""
    px_m = n / m
    anillos = [(FLOR_BOTON, 1, "disco", True), (2.05, 16, "disco", True), (2.21, (0.32, 0.5), "cenefa", False),
               (2.85, (0.62, 0.95), "banda", False), (3.45, (0.55, 0.85), "banda 2", False)]
    paso = (6.1 - 3.45) / 5.0
    while anillos[-1][0] < 13.4:
        anillos.append((anillos[-1][0] + paso, (0.55, 0.95), "hilada", False))
    tr, tt = desvio(n, m, 421, 0.008, (3.0, 8.0))
    tuerce = (array("f", [v / px_m for v in tr]), array("f", [v / px_m for v in tt]))
    ids, borde = celdas_anillos(n, m, anillos, 422, suavidad=0.02 * px_m, forma=forma_terraza(), tuerce=tuerce)
    colores = {clase: color_pieza(paleta, 423 + k, 0.025) for k, (clase, paleta) in enumerate(MOSAICO.items())}
    clases = [a[2] for a in anillos]
    # Cuánto se aclara cada hilada: nada junto a las bandas y del todo en el borde de la terraza (ρ = 6,1).
    aclara = [max(0.0, min(1.0, (a[0] - paso * 0.5 - 3.45) / (6.1 - paso - 3.45))) ** 3.5 for a in anillos]

    def color(pid):
        clase = clases[pid >> 12]
        c = colores[clase](pid)
        return mezcla(c, colores["hilada clara"](pid), aclara[pid >> 12]) if clase == "hilada" else c

    R, G, B = pintar_losas(n, ids, borde, {
        "metros": m, "color": color, "junta_color": JUNTA_MOSAICO,
        "junta": 0.008 * px_m, "bisel": 0.03 * px_m, "claro": (255, 186, 128), "calido": (255, 200, 150),
    }, 431)
    muescas(R, G, B, n, borde, 0.03 * px_m, 432, round(m * m * 1.0), (0.04 * px_m, 0.12 * px_m))
    flor_mosaico(R, G, B, n, m, 433)
    hojarasca(R, G, B, n, m, 434, 0.3, (0.09, 0.2), HOJAS_ROJAS)
    return R, G, B


def losa(n, m):
    """Losas grandes de plataformas y peldaños: hiladas de medio metro con piezas de 0,45 a 0,8 m."""
    px_m = n / m
    ids, borde = celdas_hiladas(n, hileras(n, 0.5 * px_m, 0.06, 441), (0.45 * px_m, 0.8 * px_m), 442,
                                suavidad=0.02 * px_m, tuerce=desvio(n, m, 443, 0.008), ladeo=0.04)
    R, G, B = pintar_losas(n, ids, borde, {
        "metros": m, "color": color_pieza(LOSA_PLATAFORMA, 444, 0.02), "junta": 0.006 * px_m, "bisel": 0.02 * px_m,
    }, 445)
    muescas(R, G, B, n, borde, 0.03 * px_m, 446, round(m * m * 2.0), (0.03 * px_m, 0.1 * px_m), 0.22)
    return R, G, B


def hierba(n, m):
    """Césped de otoño: ocre dorado con corros más oscuros de borde nítido, briznas cortas que apuntan
    hacia el fondo de la pantalla, motas doradas y hojas de arce caídas. Sin juntas."""
    px_m = n / m
    rnd = random.Random(451)
    grande = fbm(n, 452, [(max(2, m // 2), 0.4), (m, 0.35), (m * 2.5, 0.25)])
    medio = fbm(n, 453, [(m * 2.5, 0.5), (m * 6, 0.5)])
    fino = fbm(n, 454, [(n // 12, 0.5), (n // 5, 0.5)])
    u_osc, u_cla = cuantil(medio, 0.27), cuantil(medio, 0.8)
    tono = campo(n)
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        t = 0.63 + 0.16 * (grande[i] - 0.5) + 0.06 * (fino[i] - 0.5)
        v = medio[i]
        if v < u_osc:
            t -= 0.15 * suave(u_osc, u_osc - 0.015, v)
        elif v > u_cla:
            t += 0.09 * suave(u_cla, u_cla + 0.015, v)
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

    # Briznas: trazos cortos hacia arriba del PNG (el norte, el fondo de la pantalla), oscuros en la base
    # y dorados en la punta.
    arriba, grosor = -math.pi / 2, px_m / 128
    for _ in range(round(400 * m * m)):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        local = tono[(int(y) % n) * n + int(x) % n]
        oscura = rnd.random() < 0.55
        brizna(x, y, rnd.uniform(0.035, 0.1) * px_m, arriba + rnd.uniform(-0.5, 0.5), rnd.uniform(0.9, 1.5) * grosor,
               local + (-0.4 if oscura else -0.05), local + (-0.16 if oscura else 0.25), rnd.uniform(-0.3, 0.3))
    # Matas: abanicos de briznas verde oliva desde un mismo pie (los acentos oscuros del césped pintado).
    for _ in range(round(1.4 * m * m)):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        local = tono[(int(y) % n) * n + int(x) % n]
        for _ in range(rnd.randint(7, 13)):
            brizna(x + rnd.uniform(-0.035, 0.035) * px_m, y + rnd.uniform(-0.015, 0.015) * px_m,
                   rnd.uniform(0.07, 0.17) * px_m, arriba + rnd.uniform(-0.75, 0.75), rnd.uniform(1.1, 1.8) * grosor,
                   local - rnd.uniform(0.36, 0.52), local - rnd.uniform(0.02, 0.2), rnd.uniform(-0.4, 0.4))
    motas(R, G, B, n, m, 455, 7.0, (0.012, 0.028), HOJAS)
    hojarasca(R, G, B, n, m, 456, 1.7, (0.09, 0.24))
    hojarasca(R, G, B, n, m, 457, 0.36, (0.26, 0.44))
    return R, G, B


def toques(R, G, B, n, m, semilla, paleta, capas, tono_local=None, luz=L_SUELO):
    """Toques de pincel por capas (hojitas): cada capa es (toques por m², (radio mín, máx) en m, (tono mín,
    máx) en la paleta). Cada toque es una mancha ovalada, más clara por el lado de la luz."""
    px_m = n / m
    rnd = random.Random(semilla)
    for por_m2, radio, tono in capas:
        for _ in range(round(por_m2 * m * m)):
            cx, cy = rnd.uniform(0, n), rnd.uniform(0, n)
            ra = rnd.uniform(*radio) * px_m
            rb = ra * rnd.uniform(0.5, 0.85)
            giro = rnd.uniform(-0.9, 0.9)
            cg_, sg_ = math.cos(giro), math.sin(giro)
            t0 = rnd.uniform(*tono)
            if tono_local:
                t0 += tono_local[(int(cy) % n) * n + int(cx) % n]
            alcance = int(ra) + 2
            for py in range(int(cy) - alcance, int(cy) + alcance + 1):
                for px in range(int(cx) - alcance, int(cx) + alcance + 1):
                    dx, dy = px + 0.5 - cx, py + 0.5 - cy
                    u, v = (dx * cg_ + dy * sg_) / ra, (-dx * sg_ + dy * cg_) / rb
                    r = math.hypot(u, v)
                    a = max(0.0, min(1.0, (1.0 - r) * rb + 0.5))
                    if a > 0.0:
                        c = gradiente(paleta, t0 + 0.16 * (dx * luz[0] + dy * luz[1]) / ra - 0.06 * r)
                        i = (py % n) * n + px % n
                        R[i] += (c[0] - R[i]) * a
                        G[i] += (c[1] - G[i]) * a
                        B[i] += (c[2] - B[i]) * a


def musgo(n, m):
    """Musgo dorado de las rocas: hojitas por capas, de la sombra del fondo a los toques de luz, en corros
    más claros y más oscuros."""
    manchas = fbm(n, 462, [(m * 1.3, 0.55), (m * 3.2, 0.45)])
    fino = fbm(n, 463, [(n // 10, 0.5), (n // 4, 0.5)])
    local = array("f", [(v - 0.5) * 0.5 for v in manchas])
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        R[i], G[i], B[i] = gradiente(MUSGO, 0.1 + 0.22 * manchas[i] + 0.1 * (fino[i] - 0.5))
    toques(R, G, B, n, m, 464, MUSGO, [(150, (0.03, 0.055), (0.15, 0.4)), (120, (0.024, 0.045), (0.38, 0.6)),
                                       (60, (0.018, 0.034), (0.58, 0.8)), (14, (0.01, 0.02), (0.86, 1.0))], local)
    return R, G, B


def tierra(n, m):
    """Tierra de bancal: terrones oscuros, alguna piedrecita y restos de hojas."""
    px_m = n / m
    ids, borde = voronoi(n, round(m / 0.06), round(m / 0.06), 0.95, 471, suavidad=0.01 * px_m)
    manchas = fbm(n, 472, [(m * 1.2, 0.5), (m * 3, 0.3), (m * 8, 0.2)])
    grano = fbm(n, 473, [(n // 10, 0.5), (n // 4, 0.5)])
    altura = campo(n)
    cache = {}
    for i in range(n * n):
        pid = ids[i]
        a = cache.get(pid)
        if a is None:
            a = cache[pid] = azar(pid, 474)
        altura[i] = suave(0.0, 0.02 * px_m, borde[i]) * (0.3 + 0.7 * a) * 0.014 * px_m
    luz = sombreado(n, altura, L_SUELO, 0.45)
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        t = 0.18 + 0.5 * manchas[i] + 0.22 * cache[ids[i]] + 0.12 * (grano[i] - 0.5)
        f = luz[i]
        if f > 1.0:
            t += (f - 1.0) * 0.35
            f = 1.0 + (f - 1.0) * 0.2
        c = gradiente(TIERRA, t)
        R[i], G[i], B[i] = c[0] * f, c[1] * f, c[2] * f
    motas(R, G, B, n, m, 475, 9.0, (0.008, 0.02), [((176, 108, 80), 60), ((150, 90, 66), 40)])
    motas(R, G, B, n, m, 476, 4.0, (0.012, 0.03), HOJAS)
    return R, G, B


# ---------- Piedra de muros, remates y estatuas (caras en sombra) ----------


def sillares(n, m):
    """Sillares rosados de muros y pilares: hiladas de 0,29 m con piezas de 0,3 a 0,58 m, junta oscura,
    el canto de arriba algo más claro y alguna grieta."""
    px_m = n / m
    ids, borde = celdas_hiladas(n, hileras(n, 2.0 / 7.0 * px_m, 0.05, 481), (0.3 * px_m, 0.58 * px_m), 482,
                                suavidad=0.012 * px_m, tuerce=desvio(n, m, 483, 0.005), ladeo=0.03)
    R, G, B = pintar_losas(n, ids, borde, {
        "metros": m, "color": color_pieza(SILLAR, 484, 0.035), "junta_color": JUNTA_SILLAR,
        "junta": 0.007 * px_m, "bisel": 0.02 * px_m, "luz": L_MURO, "claro": SILLAR_CLARO, "calido": SILLAR_CALIDO,
        "mancha": (0.95, 0.93, 0.93), "oclusion": 0.08, "fuerza": 0.4, "parte_oscura": 0.22, "parte_clara": 0.18,
    }, 485)
    muescas(R, G, B, n, borde, 0.02 * px_m, 486, round(m * m * 5.0), (0.03 * px_m, 0.12 * px_m), 0.34)
    return R, G, B


def piedra_clara(n, m):
    """Piedra clara de albardillas, balaustres, remates y bordillos: bloques grandes (hiladas de medio
    metro) de junta fina y poco marcada, casi lisos."""
    px_m = n / m
    ids, borde = celdas_hiladas(n, hileras(n, 0.5 * px_m, 0.0, 491), (0.55 * px_m, 0.9 * px_m), 492,
                                suavidad=0.012 * px_m, tuerce=desvio(n, m, 493, 0.004))
    R, G, B = pintar_losas(n, ids, borde, {
        "metros": m, "color": color_pieza(PIEDRA_CLARA, 494, 0.02), "junta_color": JUNTA_CLARA,
        "junta": 0.005 * px_m, "bisel": 0.016 * px_m, "claro": (255, 198, 150), "calido": (255, 206, 160),
        "mancha": (0.985, 0.95, 0.93), "fuerza": 0.25, "oclusion": 0.03,
    }, 495)
    muescas(R, G, B, n, borde, 0.02 * px_m, 496, round(m * m * 2.5), (0.03 * px_m, 0.1 * px_m), 0.22)
    return R, G, B


def estatua(n, m):
    """Piedra crema lisa de las estatuas: manchas suaves de pincel, poro fino y alguna veta apenas visible."""
    px_m = n / m
    grande = fbm(n, 501, [(m * 1.2, 0.45), (m * 3, 0.35), (m * 7, 0.2)])
    pincel = fbm(n, 502, [(m * 3, m * 6, 0.55), (m * 7, m * 14, 0.45)])
    poro = fbm(n, 503, [(n // 10, 0.5), (n // 4, 0.5)])
    u_osc, u_cla = cuantil(pincel, 0.22), cuantil(pincel, 0.8)
    vetas = grietas_campo(n, 504, round(m * m * 1.5), (0.06 * px_m, 0.2 * px_m))
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        t = 0.5 + 0.3 * (grande[i] - 0.5) + 0.05 * (poro[i] - 0.5)
        v = pincel[i]
        if v < u_osc:
            t -= 0.16 * suave(u_osc, u_osc - 0.02, v)
        elif v > u_cla:
            t += 0.16 * suave(u_cla, u_cla + 0.02, v)
        c = gradiente(ESTATUA, t)
        k = 1.0 - 0.1 * vetas[i]
        R[i], G[i], B[i] = c[0] * k, c[1] * k, c[2] * k
    return R, G, B


def suavizar(n, valores):
    """Media de 3 × 3 (continua al repetirse): quita el diente de sierra de un campo en escalones."""
    filas = campo(n)
    for y in range(n):
        f = y * n
        for x in range(n):
            filas[f + x] = (valores[f + (x - 1) % n] + valores[f + x] + valores[f + (x + 1) % n]) / 3.0
    salida = campo(n)
    for y in range(n):
        a, f, b = ((y - 1) % n) * n, y * n, ((y + 1) % n) * n
        for x in range(n):
            salida[f + x] = (filas[a + x] + filas[f + x] + filas[b + x]) / 3.0
    return salida


def roca(n, m):
    """Peñascos: planos angulosos de malva tostado en cuatro tonos (caras de medio metro, con otras
    menores encima), el canto de cada plano algo más claro hacia el cielo y alguna grieta larga."""
    px_m = n / m
    grandes, _ = voronoi(n, round(m / 0.55), round(m / 0.55), 0.9, 511)
    chicas, _ = voronoi(n, round(m / 0.21), round(m / 0.21), 0.9, 512)
    grano = fbm(n, 513, [(n // 20, 0.5), (n // 7, 0.5)])
    manchas = fbm(n, 516, [(m * 1.2, 0.6), (m * 3, 0.4)])
    nivel = campo(n)
    c1, c2 = {}, {}
    for i in range(n * n):
        a, b = grandes[i], chicas[i]
        k = c1.get(a)
        if k is None:
            k = c1[a] = float(int(azar(a, 514) * 4.0))
        d = c2.get(b)
        if d is None:
            t = azar(b, 515)
            d = c2[b] = 0.55 if t > 0.82 else -0.55 if t < 0.16 else 0.0
        nivel[i] = k + d
    nivel = suavizar(n, nivel)
    altura = array("f", [v * 0.022 * px_m for v in nivel])
    luz = sombreado(n, altura, L_MURO, 0.3)
    grietas = rajas(n, 517, round(m * m * 0.6), (0.3 * px_m, 0.8 * px_m), 0.3)
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        c = gradiente(ROCA, 0.14 + 0.2 * nivel[i] + 0.12 * (manchas[i] - 0.5) + 0.06 * (grano[i] - 0.5))
        f = luz[i]
        if f > 1.0:
            c = mezcla(c, ROCA_LUZ, min(1.0, (f - 1.0) * 0.8))
        else:
            f = max(0.82, f)
            c = (c[0] * f, c[1] * f, c[2] * f)
        R[i], G[i], B[i] = mezcla(c, ROCA_GRIETA, grietas[i] * 0.75)
    return R, G, B


# ---------- Madera y corteza ----------


def celdas_alargadas(n, cx, cy, semilla, jitter=0.85, suavidad=0.0):
    """Celdas de Voronoi alargadas a lo alto, continuas al repetirse: como `voronoi`, pero midiendo con el
    alto encogido hasta que la celda es cuadrada (si no, los puntos al azar dan celdas redondas).
    Devuelve id y distancia al borde en px de ancho."""
    sx, sy = n / cx, n / cy
    e = sx / sy
    rnd = random.Random(semilla)
    # Las columnas impares van media celda más abajo, para que los extremos de las placas no se alineen.
    puntos = [[((i + 0.5 + jitter * (rnd.random() - 0.5)) * sx, (j + 0.5 + 0.5 * (i % 2) + jitter * (rnd.random() - 0.5)) * sy)
               for i in range(cx)] for j in range(cy)]
    ids = array("i", [0]) * (n * n)
    borde = campo(n)
    for y in range(n):
        gy, yc = int(y / sy), y + 0.5
        filas = []
        for dj in (-2, -1, 0, 1, 2):
            j = gy + dj
            jw = j % cy
            filas.append((jw, (j - jw) // cy * n, puntos[jw]))
        for x in range(n):
            gx, xc = int(x / sx), x + 0.5
            cand = []
            for jw, oy, fila in filas:
                for di in (-2, -1, 0, 1, 2):
                    i = gx + di
                    iw = i % cx
                    px, py = fila[iw]
                    px += (i - iw) // cx * n
                    py = (py + oy) * e
                    dx, dy = px - xc, py - yc * e
                    cand.append((dx * dx + dy * dy, px, py, jw * cx + iw))
            d1, p1x, p1y, id1 = min(cand)
            distancias = []
            for d2, px, py, i2 in cand:
                if i2 != id1 or d2 != d1:
                    sep = math.hypot(px - p1x, py - p1y)
                    if sep > 1e-6:
                        distancias.append((d2 - d1) / (2.0 * sep))
            ids[y * n + x] = id1
            borde[y * n + x] = suave_min(distancias, suavidad)
    return ids, borde


def corteza(n, m):
    """Corteza rojiza oscura: placas alargadas (unos 9 cm de ancho y 40 de alto) entre surcos hondos y
    ondulados, cada una con su tono, el canto que mira al cielo más claro y fibras finas dentro."""
    px_m = n / m
    ids0, borde0 = celdas_alargadas(n, 2 * round(m / 0.18), round(m / 0.42), 521, suavidad=0.01 * px_m)
    dx, dy = desvio(n, m, 522, 0.03, (1.0, 2.5))
    fibra = fbm(n, 523, [(m * 30, m * 5, 0.55), (m * 70, m * 11, 0.45)])
    manchas = fbm(n, 524, [(m * 1.5, m, 0.6), (m * 4, m * 2, 0.4)])
    tope = 0.02 * px_m
    ids, altura = array("i", [0]) * (n * n), campo(n)
    for y in range(n):
        for x in range(n):
            # Las placas se tuercen de lado para que los surcos ondulen.
            i = y * n + x
            j = (int(y + dy[i] * 0.5) % n) * n + int(x + dx[i]) % n
            ids[i] = ids0[j]
            altura[i] = suave(0.0, tope, borde0[j] - 0.003 * px_m) * tope
    luz = sombreado(n, altura, L_MURO, 0.5)
    R, G, B = campo(n), campo(n), campo(n)
    cache = {}
    for i in range(n * n):
        pid = ids[i]
        placa = cache.get(pid)
        if placa is None:
            placa = cache[pid] = 0.56 + 0.28 * (azar(pid, 526) - 0.5) + (0.2 if azar(pid, 525) > 0.84 else 0.0)
        h = altura[i] / tope
        t = (placa + 0.2 * (manchas[i] - 0.5) + 0.16 * (fibra[i] - 0.5)) * (0.3 + 0.7 * h)
        f = luz[i]
        if f > 1.0:
            t += (f - 1.0) * 0.4
            f = 1.0 + (f - 1.0) * 0.15
        else:
            f = max(0.75, f)
        c = gradiente(CORTEZA, t)
        R[i], G[i], B[i] = c[0] * f, c[1] * f, c[2] * f
    return R, G, B


def madera(paleta, veta_c, luz_c, semilla, vertical=False, grietas_m2=1.2):
    def dibujo(n, m):
        """Madera sin juntas (las tablas son piezas del modelo): veta larga, bandas de tono y alguna raja."""
        px_m = n / m
        largo = [(m * 2, m * 14, 0.5), (m * 5, m * 40, 0.3), (m * 12, m * 90, 0.2)]
        poros = [(n // 4, n // 2, 0.5), (n // 2, n, 0.5)]
        if vertical:
            largo, poros = [(b, a, w) for a, b, w in largo], [(b, a, w) for a, b, w in poros]
        veta = fbm(n, semilla, largo)
        poro = fbm(n, semilla + 1, poros)
        manchas = fbm(n, semilla + 2, [(m * 1.5, 0.6), (m * 4, 0.4)])
        grietas = grietas_campo(n, semilla + 3, round(m * m * grietas_m2), (0.06 * px_m, 0.25 * px_m))
        R, G, B = campo(n), campo(n), campo(n)
        for i in range(n * n):
            banda = (veta[i] * 7.0) % 1.0
            c = gradiente(paleta, 0.28 + 0.46 * manchas[i] + 0.3 * (poro[i] - 0.5))
            c = mezcla(c, veta_c, suave(0.58, 0.92, banda) * 0.42)
            c = mezcla(c, luz_c, suave(0.02, 0.16, banda) * suave(0.4, 0.2, banda) * 0.28)
            c = mezcla(c, veta_c, grietas[i] * 0.75)
            R[i], G[i], B[i] = c
        return R, G, B
    return dibujo


# ---------- Tabla de materiales ----------
# nombre de archivo: (px de lado, metros que cubre, luz con la que se calibra, dibujo).
# Los metros tienen que coincidir con SandboxBuilder.JardinMaterials (y con el §5 del plano).

MATERIALES = {
    "Sendero": (512, 4, "sol", sendero),
    "Anillo": (2048, 16, "sol", anillo),
    "Mosaico": (2048, 16, "sol", mosaico),
    "Hierba": (1024, 8, "hierba", hierba),
    "Piedra": (512, 2, "sombra", sillares),
    "Piedra clara": (512, 2, "sol", piedra_clara),
    "Losa": (512, 2, "sol", losa),
    "Roca": (512, 3, "sombra", roca),
    "Musgo": (512, 2, "sol", musgo),
    "Tierra": (512, 2, "sol", tierra),
    "Corteza": (512, 2, "sombra", corteza),
    "Madera": (256, 1, "sombra", madera(MADERA, MADERA_VETA, MADERA_LUZ, 531)),
    "Marco": (256, 1, "sombra", madera(MARCO, MARCO_VETA, MARCO_LUZ, 541, vertical=True, grietas_m2=0.8)),
    "Estatua": (512, 2, "sombra", estatua),
}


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
    filas, vistas_ = [], []
    for y in range(n):
        fila = bytearray(3 * n)
        fila[0::3], fila[1::3], fila[2::3] = ar[y * n:(y + 1) * n], ag[y * n:(y + 1) * n], ab[y * n:(y + 1) * n]
        filas.append(bytes(fila))
        if vista:
            v = bytearray(3 * n)
            v[0::3], v[1::3], v[2::3] = r8[y * n:(y + 1) * n], g8[y * n:(y + 1) * n], b8[y * n:(y + 1) * n]
            vistas_.append(bytes(v))
    if escala == 1.0:
        guardar_png(os.path.join(SALIDA, nombre + ".png"), n, filas)
    if vista:
        guardar_png(os.path.join(vista, nombre + ".png"), n, vistas_)
    media = [sum(c) / len(c) / 255 for c in (ar, ag, ab)]
    return nombre, n, metros, luz, media, saturados


def muestras():
    for nombre, zona in MUESTRAS.items():
        salida = subprocess.run(["magick", CONCEPTO, "-crop", zona, "+repage", "-kmeans", "6", "-format", "%c",
                                 "histogram:info:-"], capture_output=True, text=True).stdout
        grupos = sorted(((int(l.split(":")[0]), l.split("(")[1].split(")")[0]) for l in salida.splitlines() if "(" in l),
                        reverse=True)
        print(f"{nombre:28} {zona:16} " + " | ".join(color for _, color in grupos))


# ---------- Vistas de control ----------
# Cámara de la pintura (Editor/JardinReview.cs y §1 del plano): mira al norte en horizontal; el píxel
# (px, py) cae en el suelo a d = 77650 / (py + 1009) m al norte de la cámara, que está en (−0,6, −50,62).
CAM_F, CAM_FH, CAM_X, CAM_Z, CAM_HORIZONTE = 3324.0, 77650.0, -0.6, -50.62, 1009.0
FONDO, TINTA = "#1c1210", "#f4dcc0"


def suelo_de_pixel(px, py, alto=0.0):
    """Punto (x, z) del plano horizontal de altura `alto` que se ve en el píxel (px, py) del concepto."""
    d = (CAM_FH - CAM_F * alto) / (py + CAM_HORIZONTE)
    return (px - 768.0) * d / CAM_F + CAM_X, d + CAM_Z


def pixel_de_suelo(x, z, alto=0.0):
    d = z - CAM_Z
    return 768.0 + (x - CAM_X) * CAM_F / d, (CAM_FH - CAM_F * alto) / d - CAM_HORIZONTE


def leer_rgb(ruta, recorte=None):
    """(ancho, alto, bytes RGB de 8 bits) de una imagen o de un recorte (x, y, ancho, alto), con ImageMagick."""
    orden = ["magick", ruta] + (["-crop", "%dx%d+%d+%d" % (recorte[2], recorte[3], recorte[0], recorte[1]), "+repage"]
                                if recorte else [])
    medidas = subprocess.run(orden + ["-format", "%w %h", "info:"], capture_output=True, text=True, check=True).stdout
    ancho, alto = map(int, medidas.split())
    return ancho, alto, subprocess.run(orden + ["-depth", "8", "rgb:-"], capture_output=True, check=True).stdout


class Textura:
    """Una textura generada tal como se verá en el juego: el PNG (albedo) por la luz que le toca."""

    def __init__(self, nombre, luz=None):
        _, self.metros, propia, _ = MATERIALES[nombre]
        self.n, _, self.albedo = leer_rgb(os.path.join(SALIDA, nombre + ".png"))
        tablas = [bytes(int(255 * gamma(lineal(v / 255) * l) + 0.5) for v in range(256)) for l in LUZ[luz or propia]]
        vista = bytearray(len(self.albedo))
        for c in range(3):
            vista[c::3] = self.albedo[c::3].translate(tablas[c])
        self.datos = bytes(vista)
        self.px_m = self.n / self.metros

    def color(self, u, v):
        """Color en el punto (u, v) en metros: u al este (derecha) y v al norte o hacia arriba."""
        n = self.n
        o = ((math.floor(-v * self.px_m) % n) * n + math.floor(u * self.px_m) % n) * 3
        return self.datos[o], self.datos[o + 1], self.datos[o + 2]

    def media(self):
        return tuple(round(sum(self.datos[c::3]) / (self.n * self.n)) for c in range(3))


def pegar(recorte, punto, muestras=4):
    """Recorte del concepto con una textura pegada encima: `punto(px, py)` da el color de la textura en
    ese punto de la pintura, o None donde se deja la pintura. Devuelve (ancho, alto, original, pegado)."""
    x0, y0, w, h = recorte
    _, _, base = leer_rgb(CONCEPTO, recorte)
    salida = bytearray(base)
    total = muestras * muestras
    for j in range(h):
        for i in range(w):
            r = g = b = k = 0
            for sj in range(muestras):
                for si in range(muestras):
                    c = punto(x0 + i + (si + 0.5) / muestras, y0 + j + (sj + 0.5) / muestras)
                    if c:
                        r, g, b, k = r + c[0], g + c[1], b + c[2], k + 1
            if k:
                o = (j * w + i) * 3
                resto = 1.0 - k / total
                salida[o] = int(base[o] * resto + r / total + 0.5)
                salida[o + 1] = int(base[o + 1] * resto + g / total + 0.5)
                salida[o + 2] = int(base[o + 2] * resto + b / total + 0.5)
    return w, h, base, bytes(salida)


def en_suelo(textura, dentro, origen=(0.0, 0.0), alto=0.0):
    """Para `pegar`: la textura tendida en el suelo (o a una altura) donde `dentro(x, z)` lo permite."""
    def punto(px, py):
        x, z = suelo_de_pixel(px, py, alto)
        return textura.color(x - origen[0], z - origen[1]) if dentro(x, z) else None
    return punto


def en_muro(textura, zona, px_m):
    """Para `pegar`: la textura de frente en el rectángulo `zona` (x, y, ancho, alto) de la pintura."""
    x0, y0, w, h = zona
    return lambda px, py: textura.color((px - x0) / px_m, -(py - y0) / px_m) if 0 <= px - x0 < w and 0 <= py - y0 < h else None


def planta(textura, x0, x1, z0, z1, px_m, origen=(0.0, 0.0), alto=0.0, concepto=None):
    """Vista cenital de una zona: (ancho, alto, ortofoto del concepto, textura), a la misma escala."""
    w, h = round((x1 - x0) * px_m), round((z1 - z0) * px_m)
    cw, ch, img = concepto
    orto, tex = bytearray(w * h * 3), bytearray(w * h * 3)
    for j in range(h):
        z = z1 - (j + 0.5) / px_m
        for i in range(w):
            x = x0 + (i + 0.5) / px_m
            o = (j * w + i) * 3
            px, py = pixel_de_suelo(x, z, alto)
            if 0 <= px < cw - 1 and 0 <= py < ch - 1:
                ix, iy = int(px), int(py)
                fx, fy = px - ix, py - iy
                p = (iy * cw + ix) * 3
                for c in range(3):
                    a = img[p + c] * (1 - fx) + img[p + 3 + c] * fx
                    b = img[p + cw * 3 + c] * (1 - fx) + img[p + cw * 3 + 3 + c] * fx
                    orto[o + c] = int(a * (1 - fy) + b * fy + 0.5)
            r = g = b = 0
            for sj in (0.25, 0.75):
                for si in (0.25, 0.75):
                    c = textura.color(x0 + (i + si) / px_m - origen[0], z1 - (j + sj) / px_m - origen[1])
                    r, g, b = r + c[0], g + c[1], b + c[2]
            tex[o], tex[o + 1], tex[o + 2] = r // 4, g // 4, b // 4
    return w, h, bytes(orto), bytes(tex)


def montar(ruta, paneles, rotulo):
    """Une paneles (ancho, alto, bytes RGB, ampliación) en una fila, con un rótulo debajo."""
    with tempfile.TemporaryDirectory() as tmp:
        archivos = []
        for k, (w, h, datos, zoom) in enumerate(paneles):
            archivos.append(os.path.join(tmp, f"{k}.png"))
            subprocess.run(["magick", "-size", f"{w}x{h}", "-depth", "8", "rgb:-", "-filter", "point", "-resize",
                            f"{zoom * 100}%", "-bordercolor", FONDO, "-border", "5", archivos[-1]], input=datos, check=True)
        subprocess.run(["magick", *archivos, "-background", FONDO, "-gravity", "north", "+append", "-gravity", "south",
                        "-splice", "0x26", "-fill", TINTA, "-pointsize", "15", "-annotate", "+0+5", rotulo, ruta], check=True)
    print("  " + os.path.relpath(ruta, RAIZ))


def hoja_de_contacto(ruta):
    """Todas las texturas: arriba como se verán con su luz y debajo el albedo que se guarda en el PNG."""
    with tempfile.TemporaryDirectory() as tmp:
        orden = ["magick", "montage"]
        for albedo in (False, True):
            for nombre, (_, metros, luz, _) in MATERIALES.items():
                t = Textura(nombre)
                archivo = os.path.join(tmp, f"{nombre}{'-albedo' if albedo else ''}.png")
                subprocess.run(["magick", "-size", f"{t.n}x{t.n}", "-depth", "8", "rgb:-", "-resize", "300x300", archivo],
                               input=t.albedo if albedo else t.datos, check=True)
                orden += ["-label", f"{nombre} (albedo)" if albedo else f"{nombre} · {t.n} px · {metros} m · {luz}", archivo]
        subprocess.run(orden + ["-tile", "7x4", "-geometry", "300x300+5+5", "-background", FONDO, "-fill", TINTA,
                                "-pointsize", "14", ruta], check=True)
    print("  " + os.path.relpath(ruta, RAIZ))


def vistas_de_control(solo=None):
    """Hoja de contacto y, para las texturas principales, la pintura al lado de la textura a su escala:
    pegada en su sitio con la cámara del concepto y, en los suelos, también en planta."""
    os.makedirs(VISTAS, exist_ok=True)
    quiere = lambda nombre: not solo or nombre in solo
    if not solo:
        hoja_de_contacto(os.path.join(VISTAS, "hoja-de-contacto.png"))
    concepto = leer_rgb(CONCEPTO)
    ruta = lambda nombre: os.path.join(VISTAS, f"comparacion-{nombre.lower().replace(' ', '-')}.png")
    pie = "pintura | textura pegada en la pintura | pintura en planta | textura en planta"
    if quiere("Sendero"):
        t = Textura("Sendero")
        # Mitad derecha del sendero pintado (su eje pasa por x = −1,8 en z = −12 y se abre al norte).
        camino = lambda x, z: 0.0 < x - (-1.8 + (z + 12.0) * 0.075) < 0.93
        w, h, a, b = pegar((560, 800, 240, 224), en_suelo(t, camino))
        pw, ph, c, d = planta(t, -3.6, 0.4, -13.2, -9.2, 80, concepto=concepto)
        montar(ruta("Sendero"), [(w, h, a, 3), (w, h, b, 3), (pw, ph, c, 2), (pw, ph, d, 2)], "Sendero: " + pie)
    if quiere("Anillo"):
        t = Textura("Anillo")
        paseo = lambda x, z: 4.85 < math.hypot(x, z) < 6.1
        w, h, a, b = pegar((1010, 410, 200, 200), en_suelo(t, paseo))
        pw, ph, c, d = planta(t, 3.6, 7.6, -2.0, 2.0, 80, concepto=concepto)
        montar(ruta("Anillo"), [(w, h, a, 3), (w, h, b, 3), (pw, ph, c, 2), (pw, ph, d, 2)], "Anillo: " + pie)
    if quiere("Mosaico"):
        t = Textura("Mosaico")
        centro = (2.6, 13.2)
        terraza = lambda x, z: ((x - centro[0]) / 6.1) ** 2 + ((z - centro[1]) / 4.8) ** 2 < 1.0
        w, h, a, b = pegar((640, 90, 640, 190), en_suelo(t, terraza, centro, 0.6))
        pw, ph, c, d = planta(t, centro[0] - 6.2, centro[0] + 6.2, centro[1] - 4.9, centro[1] + 4.9, 44, centro, 0.6, concepto)
        montar(ruta("Mosaico"), [(w, h, a, 2), (w, h, b, 2)], "Mosaico: pintura | textura pegada en la pintura")
        montar(ruta("Mosaico") .replace(".png", "-planta.png"), [(pw, ph, c, 2), (pw, ph, d, 2)],
               "Mosaico en planta: pintura | textura")
    if quiere("Hierba"):
        t = Textura("Hierba")
        w, h, a, b = pegar((270, 740, 170, 110), en_suelo(t, lambda x, z: True))
        pw, ph, c, d = planta(t, -7.6, -3.6, -9.9, -6.9, 80, concepto=concepto)
        montar(ruta("Hierba"), [(w, h, a, 3), (w, h, b, 3), (pw, ph, c, 2), (pw, ph, d, 2)], "Hierba: " + pie)
    if quiere("Piedra"):
        t = Textura("Piedra")
        w, h, a, b = pegar((440, 800, 150, 170), en_muro(t, (462, 873, 48, 69), 83.5))
        w2, h2, a2, b2 = pegar((880, 830, 200, 140), en_muro(t, (983, 905, 94, 53), 83.5))
        montar(ruta("Piedra"), [(w, h, a, 3), (w, h, b, 3), (w2, h2, a2, 3), (w2, h2, b2, 3)],
               "Piedra (en sombra): pilar del arco, pintura | pegada · muro sur, pintura | pegada")
    if quiere("Piedra clara"):
        sombra, sol = Textura("Piedra clara", "sombra"), Textura("Piedra clara", "sol")
        w, h, a, b = pegar((380, 590, 160, 130), lambda px, py: (sol if py < 655 else sombra).color((px - 380) / 75.0, -(py - 590) / 75.0))
        montar(ruta("Piedra clara"), [(w, h, a, 3), (w, h, b, 3)],
               "Piedra clara: pintura (balaustrada) | la textura a 75 px/m: arriba al sol (caras de arriba), abajo en sombra")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--solo", help="materiales separados por comas")
    parser.add_argument("--vista", help="carpeta para el color tal como se verá en pantalla (sin dividir por la luz)")
    parser.add_argument("--procesos", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--muestras", action="store_true", help="vuelve a medir los colores del concepto")
    parser.add_argument("--vistas", action="store_true", help="hoja de contacto y comparaciones con el concepto")
    parser.add_argument("--escala", type=float, default=1.0,
                        help="tamaño reducido para pruebas rápidas: solo escribe en --vista, no en el proyecto")
    args = parser.parse_args()
    if args.muestras:
        muestras()
        return
    nombres = [s.strip() for s in args.solo.split(",")] if args.solo else list(MATERIALES)
    if args.vistas:
        vistas_de_control(nombres if args.solo else None)
        return
    if args.escala != 1.0 and not args.vista:
        parser.error("--escala no escribe en el proyecto: indica una carpeta con --vista")
    os.makedirs(SALIDA, exist_ok=True)
    if args.vista:
        os.makedirs(args.vista, exist_ok=True)
    # Las grandes primero, para repartir mejor el trabajo.
    nombres.sort(key=lambda k: -MATERIALES[k][0])
    with ProcessPoolExecutor(max_workers=args.procesos) as pool:
        for nombre, n, metros, luz, media, saturados in pool.map(generar, nombres, [args.vista] * len(nombres),
                                                                 [args.escala] * len(nombres)):
            aviso = f"  ({saturados} tonos recortados por la luz)" if saturados else ""
            print(f"{nombre:14} {n:5} px  {metros:3} m  {n / metros:6.1f} px/m  luz {luz:7}  albedo medio "
                  f"({media[0]:.2f}, {media[1]:.2f}, {media[2]:.2f}){aviso}", flush=True)


if __name__ == "__main__":
    main()
