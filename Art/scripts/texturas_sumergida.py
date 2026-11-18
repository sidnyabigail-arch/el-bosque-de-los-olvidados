#!/usr/bin/env python3
"""Texturas pintadas de la Aldea Sumergida a partir del concepto (C07, estilo pintado).

Uso, desde la raíz del repositorio:
    python3 Art/scripts/texturas_sumergida.py [--solo "Adoquin,Sillar"] [--procesos 6]
    python3 Art/scripts/texturas_sumergida.py --vistas      # hoja de contacto y comparaciones con el concepto
    python3 Art/scripts/texturas_sumergida.py --colores     # color medio que dará cada textura según la luz
    python3 Art/scripts/texturas_sumergida.py --muestras    # vuelve a medir los colores del concepto
    python3 Art/scripts/texturas_sumergida.py --salida /tmp/prueba --destino-vistas /tmp/prueba/vistas   # sin tocar el proyecto

Hermano de texturas_jardin.py (Jardín Último) y de texturas_concepto.py (Valdara), de los que toma el ruido,
las celdas, el sombreado y la escritura de PNG. Dibuja una textura repetible por material en
ElBosque/Assets/_Project/Art/Textures/Sumergida/<material>.png (tabla del §5 de
Art/AldeaSumergida/PLANO-SUMERGIDA.md), sin dependencias: solo la biblioteca estándar, e ImageMagick para
medir el concepto y montar las vistas. SandboxBuilder.SumergidaKit.cs las carga con filtrado trilineal y fija
`_MapScale` con los metros de cada una (la tabla MATERIALES de abajo y la de SumergidaMaterials van a la par).

De dónde sale cada cosa:
- Colores: medidos con k-medias (tools/region/muestra.sh) en zonas del concepto
  Art/Regions/conceptos-v1/04-aldea-sumergida.png; las zonas están en MUESTRAS.
- Formas: dibujadas aquí a la resolución final (adoquines en rombo con su junta y su canto de luz, sillares en
  hiladas desiguales con musgo en las juntas, yeso con desconchones y humedades, vetas, nudos y clavos, roca en
  planos altos con grietas...). El concepto tiene de 43 a 63 px por metro: ampliado solo daría manchas. Lo
  que se ve desde la cámara del juego son las formas de 3 cm para arriba; lo más fino es para verlo de cerca.
- Luz: el concepto ya trae la luz pintada y el juego la vuelve a poner (Shaders/Dibujo.shader con el sol de
  SandboxBuilder.BuildSumergidaLighting). Cada color se divide por esa luz en espacio lineal. Cada material
  se calibra con la luz de la columna «luz» de MATERIALES: «sol» para suelos y caras de arriba, «sombra» para
  los muros. Si cambia la luz del juego, se cambian las constantes y se vuelve a ejecutar.
- La sombra de los muros: el sol viene de la derecha y algo de detrás, así que solo están en sombra del todo
  las caras que miran a la izquierda; las que miran a la cámara reciben un poco de sol (× 1,26 en el rojo) y
  las que miran a la derecha, todo (× 2,5). La pintura tiene esos tres tonos. El de cada textura de muro es
  el de la cara en sombra con el que los otros dos salen como los pintados (ver los comentarios de las
  paletas, `luz_de_cara` y --colores).
- Teja y Lona no llevan color: son el grano y las manchas en gris claro, y el color lo pone el tinte de cada
  material. Su media en lineal es NIVEL_NEUTRO: el tinte (lineal) que da el color medido es el del material
  liso dividido por NIVEL_NEUTRO, `SSeen(r, g, b, sun: true).linear / 0.8f`.
- El tinte en el constructor: SMat lo calcula solo para toda textura (color de la clave ÷ color medio del
  PNG). Así una textura sale tal como está calibrada aquí solo si su clave lleva en SumergidaMaterials el
  color medio de la textura (el de --colores, columna «calibrada», con `sun: true` en las de luz «sol»).
- Orientación: el PNG se ve como el plano, con el este a la derecha y el norte arriba (el sombreador proyecta
  u = x, v = z en los suelos y v = altura en los muros). La veta de las maderas va a lo largo de x.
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

sys.dont_write_bytecode = True  # importar a los hermanos no tiene que dejar cachés en Art/scripts
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from texturas_concepto import (a_bytes, azar, campo, fbm, gamma, gradiente, guardar_png, hileras,  # noqa: E402
                               lineal, mezcla, sombreado, suave, suave_min, voronoi)
from texturas_jardin import (celdas_alargadas, celdas_hiladas, cuantil, desvio, elegir, leer_rgb,  # noqa: E402
                             rajas, suavizar)

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SALIDA = os.path.join(RAIZ, "ElBosque", "Assets", "_Project", "Art", "Textures", "Sumergida")
CONCEPTO = os.path.join(RAIZ, "Art", "Regions", "conceptos-v1", "04-aldea-sumergida.png")
VISTAS = os.path.join(RAIZ, "Art", "AldeaSumergida", "vistas", "texturas")

# ---------- Luz del juego ----------
# Sol y ambiente de SandboxBuilder.BuildSumergidaLighting (día cubierto junto al agua): el sol está a 50° de
# altura y con rumbo 255° (Quaternion.Euler(50, 255, 0)), a la derecha y algo detrás; tono de sombra de
# SandboxBuilder.SumergidaKit.cs (SumergidaShade). El sombreador suma el ambiente × 0,45.
SOL, SOL_INTENSIDAD, SOL_ALTURA, SOL_RUMBO = (1.0, 0.93, 0.8), 1.15, 50.0, 255.0
CIELO, HORIZONTE = (0.55, 0.68, 0.7), (0.45, 0.55, 0.55)
TONO_SOMBRA = (0.62, 0.7, 0.74)
AMBIENTE = 0.45

_sol = [lineal(c) * SOL_INTENSIDAD for c in SOL]
_cielo = [lineal(c) for c in CIELO]
# Las dos luces son las mismas cuentas que SumergidaSunLight (1.268, 1.163, 0.897) y SumergidaShadeLight
# (0.511, 0.625, 0.554) del constructor, para que una textura y un color liso calibrados con el mismo color
# de la pintura se vean iguales. Las dos toman el ambiente del cielo y dejan fuera dos detalles del
# sombreador: el realce de las caras que miran al sol (_HighlightBoost 0,1: un 6 % más de luz en un suelo) y
# la parte de HORIZONTE del ambiente de los muros (con ella la sombra sería (0.503, 0.610, 0.534)).
LUZ = {
    # Suelos y caras de arriba: sol de lleno y ambiente.
    "sol": [s + AMBIENTE * c for s, c in zip(_sol, _cielo)],
    # Caras que ve la cámara (muros, vigas, roca): sol × tono de sombra + ambiente.
    "sombra": [s * lineal(t) + AMBIENTE * c for s, t, c in zip(_sol, TONO_SOMBRA, _cielo)],
    # Grano sin color (Teja, Lona): no se divide por nada; el color y su luz van en el tinte del material.
    "neutra": [1.0, 1.0, 1.0],
}
# Media en lineal de las texturas de grano sin color.
NIVEL_NEUTRO = 0.8

# Hacia dónde está el sol (x derecha, y arriba, z fondo): (0.621, 0.766, 0.166).
_altura, _rumbo = math.radians(SOL_ALTURA), math.radians(SOL_RUMBO)
HACIA_EL_SOL = (-math.sin(_rumbo) * math.cos(_altura), math.sin(_altura), -math.cos(_rumbo) * math.cos(_altura))


def luz_de_cara(cara, umbral=0.05, rampa=0.465, realce=0.1):
    """Luz del juego (lineal) en una cara sin sombra arrojada, según el coseno `cara` entre su normal y el
    sol: la rampa de Dibujo.shader (_ShadeThreshold 0,05; _LightWrap 0,45 + 0,015) entre el tono de sombra y
    el sol, con el realce de las caras que lo miran de frente. Con cara ≤ −0,42 es LUZ["sombra"]; un suelo
    (0,77) recibe un 6 % más que LUZ["sol"], por el realce. Solo se usa en las vistas de control."""
    lit = suave(umbral - rampa, umbral + rampa, cara)
    brillo = 1.0 + realce * suave(0.45, 0.95, cara)
    return [s * (lineal(t) + (brillo - lineal(t)) * lit) + AMBIENTE * c for s, t, c in zip(_sol, TONO_SOMBRA, _cielo)]


def luz_de_muro(giro, lado="frente"):
    """Luz de un muro de un edificio girado `giro` grados (el giro del plano): su frente mira a −z; `lado`
    es «frente», «derecha» o «izquierda»."""
    g = math.radians(giro)
    normal = {"frente": (-math.sin(g), -math.cos(g)), "derecha": (math.cos(g), -math.sin(g)),
              "izquierda": (-math.cos(g), math.sin(g))}[lado]
    return luz_de_cara(normal[0] * HACIA_EL_SOL[0] + normal[1] * HACIA_EL_SOL[2])

# Dirección de la luz pintada en la textura (x derecha, y abajo en el PNG, z fuera de la superficie).
# Suelo: en la pintura el canto claro de los adoquines está en los lados que miran a la cámara y algo a la
# izquierda (abajo a la izquierda del PNG), no hacia el sol del juego. Muros: desde arriba y algo de la derecha.
L_SUELO = (-0.3, 0.58, 0.757)
L_MURO = (0.28, -0.7, 0.66)

# ---------- Colores del concepto (04-aldea-sumergida.png) ----------
# Zonas medidas (ancho x alto + x + y) con k-medias; ver --muestras. Las «al sol» calibran los materiales de
# luz «sol» y las «en sombra», los de luz «sombra».
MUESTRAS = {
    # Suelos y caras de arriba, al sol.
    "adoquines (centro)": "120x40+590+850", "adoquines (oeste)": "100x30+400+862", "adoquines (borde sur)": "90x30+620+900",
    "adoquines (un adoquín)": "60x30+585+870", "adoquines (junto a las cajas)": "50x25+430+878",
    "tablas (pasarela oeste)": "60x24+150+722", "tablas (pasarela oeste, punta)": "50x20+60+678",
    "tablas (pasarela oeste, muelle)": "60x20+235+770", "tablas (pasarela baja)": "40x14+700+556",
    "tablas (pasarela alta)": "50x10+790+412",
    "musgo (roca SO)": "50x16+150+955", "musgo (refugio)": "50x12+270+318", "musgo (juntas del muelle)": "120x40+590+850",
    "tierra (huerto)": "36x10+352+286", "tierra (huerto, este)": "40x10+385+300", "tierra (huerto, centro)": "20x8+372+290",
    "lona crema (puesto)": "40x24+860+712", "lona granate (puesto)": "26x24+832+716", "lona (toldo del refugio)": "70x25+150+145",
    "tejas (casa central)": "60x40+640+345", "tejas (casa de la chimenea)": "70x40+500+460", "tejas (relojero)": "60x40+1060+140",
    # Caras verticales, en sombra.
    "sillares (torre, frente dcha.)": "23x45+786+250", "sillares (torre, frente izq.)": "28x60+728+232",
    "sillares (compuerta, junto al arco)": "30x60+1262+432", "sillares (compuerta, abajo)": "70x40+1150+560",
    "sillares (compuerta, dcha.)": "40x70+1470+470", "sillares (casa de piedra)": "60x40+930+500",
    "sillares (muro del muelle)": "64x40+326+908",
    "piedra clara (dovelas)": "60x40+1290+415", "piedra clara (cornisa de la torre)": "60x8+742+208",
    "piedra clara (arco de la torre)": "30x14+770+222", "piedra clara (chimenea)": "22x50+452+455",
    "piedra clara (chimenea de la casa central)": "22x50+530+345",
    "yeso (casa central, paño alto)": "8x10+630+405",
    "yeso (casa central, paño bajo)": "5x8+629+448", "yeso (casa central, hastial al sol)": "6x8+663+441",
    "yeso (relojero, junto a la rueda)": "22x14+1052+234", "yeso (relojero, al sol)": "12x26+1126+190",
    "vigas (casa central)": "30x7+622+438", "vigas (casa central, pie derecho)": "7x34+649+400",
    "vigas (relojero)": "10x60+1108+200", "postes (pasarela oeste)": "12x34+176+694", "portón (compuerta)": "60x60+1380+560",
    "risco (norte, izq.)": "60x70+535+10", "risco (norte, centro)": "50x70+610+25", "risco (este, cerca)": "70x70+1250+90",
    "risco (este, abajo)": "60x60+1290+230", "risco (sureste)": "60x50+1440+690", "roca (orilla SO)": "70x50+70+905",
}

# Paletas: color tal como se ve en la pintura; las que llevan pesos son [(color, peso), ...].
# Adoquines del muelle al sol: rosa empolvado, alguno más gris lila y alguno más claro.
ADOQUIN = [((208, 179, 167), 32), ((200, 171, 161), 24), ((218, 189, 174), 16), ((192, 164, 156), 14), ((186, 166, 165), 9),
           ((227, 198, 181), 5)]
ADOQUIN_CLARO, ADOQUIN_CANTO = (228, 199, 182), (242, 215, 192)
# Mancha lila de cada adoquín y muescas del pincel (factor sobre el color).
ADOQUIN_MANCHA, ADOQUIN_MUESCA = (0.82, 0.81, 0.85), (0.7, 0.68, 0.73)
JUNTA_ADOQUIN, JUNTA_ADOQUIN_FONDO = (114, 97, 89), (88, 74, 70)
# Verdín y musgo: oliva amarillento, de la sombra a los toques de lima.
MUSGO = [(70, 76, 48), (98, 100, 54), (124, 124, 60), (146, 143, 62), (168, 163, 64), (192, 186, 80), (214, 208, 110)]
# Sillares en las caras en sombra: gris lila, alguno azulado. El tono es el de un muro en sombra del todo
# (frente de la compuerta: 130, 126, 130). Con él, la luz del juego da los otros dos tonos de la pintura: los
# muros que miran a la cámara (muelle, refugio: ≈ 126–140, 121–128, 118–126; el juego da 137, 130, 129) y las
# caras al sol (chimeneas: 187–195, 166–172, 163–167; el juego da 189, 164, 154).
SILLAR = [((128, 126, 126), 26), ((120, 118, 121), 22), ((137, 133, 133), 15), ((110, 110, 111), 12), ((108, 114, 117), 9),
          ((146, 140, 137), 8), ((128, 121, 117), 8)]
SILLAR_CLARO_T, SILLAR_CANTO = (150, 146, 146), (168, 164, 162)
JUNTA_SILLAR, JUNTA_SILLAR_FONDO = (70, 74, 66), (50, 56, 52)
MUSGO_MURO = [(62, 72, 50), (84, 92, 58), (106, 112, 66), (128, 132, 72), (146, 148, 72), (168, 166, 80)]
# Piedra clara de cadenas, dovelas, cornisas y chimeneas, en sombra: un punto más clara y más lila que los
# sillares. No lleva el tono de sus caras al sol ((195, 172, 167) en las chimeneas): calibrada en sombra, el
# juego las sube solo hasta ahí (≈ 207, 181, 173).
PIEDRA_CLARA = [((137, 135, 138), 34), ((145, 142, 144), 26), ((130, 128, 132), 22), ((153, 149, 150), 10), ((124, 122, 125), 8)]
PIEDRA_CLARA_T, PIEDRA_CLARA_CANTO = (158, 155, 158), (176, 174, 176)
JUNTA_CLARA, JUNTA_CLARA_FONDO = (108, 105, 102), (92, 91, 88)
# Yeso de los paños del entramado, en sombra: gris cálido. En la pintura va de (109, 112, 121) bajo los aleros a
# (165, 153, 148) abajo; el centro de la paleta es el tono con el que, con la luz del juego, el hastial al sol
# sale como el pintado (≈ 206, 175, 165 frente a 204, 179, 171) y el frente del relojero, a media luz, también.
YESO = [(120, 117, 121), (131, 126, 128), (140, 134, 134), (150, 142, 140), (160, 151, 146)]
YESO_HUMEDAD, YESO_VERDIN, YESO_VERDIN_LUZ = (112, 116, 128), (94, 106, 74), (128, 134, 80)
YESO_FONDO = [(108, 99, 96), (118, 108, 104), (128, 118, 113)]
YESO_GRIETA, YESO_CANTO = (94, 86, 86), (176, 172, 168)
# Tablas de las pasarelas al sol: salmón tostado, con sombras lilas y luces anaranjadas.
MADERA = [(168, 121, 104), (188, 132, 108), (205, 146, 115), (217, 156, 121), (229, 168, 130)]
MADERA_VETA, MADERA_LUZ, MADERA_SOMBRA, MADERA_NUDO = (128, 94, 80), (242, 196, 150), (158, 120, 116), (100, 70, 62)
# Vigas del entramado, postes y pilotes, en sombra: pardo oscuro algo violáceo.
MADERA_OSCURA = [(49, 42, 43), (64, 54, 53), (81, 67, 62), (96, 77, 67), (115, 89, 75)]
OSCURA_VETA, OSCURA_LUZ, OSCURA_SOMBRA, OSCURA_NUDO = (38, 33, 35), (138, 106, 86), (58, 52, 57), (32, 28, 29)
# Roca de los riscos, en sombra: gris azulado. Entre el tono de los planos oscuros de los riscos del norte
# (63–76, 87–99, 98–122) y el de los costados de las rocas cercanas (86–106, 93–108, 103–121): los planos
# claros y las cimas de la pintura (103–111, 123, 142–146; 155, 151, 158) los pone la luz del juego en las
# caras que miran al sol.
RISCO = [(52, 68, 82), (64, 81, 98), (75, 92, 110), (86, 101, 120), (99, 110, 128), (114, 121, 136), (131, 133, 146)]
RISCO_GRIETA, RISCO_LUZ = (36, 49, 61), (152, 152, 162)
# Tierra del huerto al sol.
TIERRA = [(70, 52, 46), (96, 70, 58), (122, 90, 70), (146, 109, 83), (166, 124, 94), (186, 140, 106)]
# Color con el que se enseñan en las vistas las texturas sin color (el de su material más corriente).
MUESTRA_NEUTRA = {"Teja": (190, 112, 100), "Lona": (228, 188, 157)}

RAIZ2 = math.sqrt(2.0)

# ---------- Celdas y trazos ----------


def hiladas_rombo(periodo, cantidad, variacion, semilla):
    """Altos de hilada (px, sin redondear) que suman `periodo`."""
    rnd = random.Random(semilla)
    altos = [1.0 + variacion * (rnd.random() * 2.0 - 1.0) for _ in range(cantidad)]
    escala = periodo / sum(altos)
    return [a * escala for a in altos]


def celdas_rombo(n, altos, largos, semilla, suavidad=1.5, tuerce=None):
    """Hiladas a 45° de los ejes de la textura (piezas en rombo), continuas al repetirse. Las hiladas corren
    hacia arriba a la derecha del PNG (el noreste del plano) y se apilan hacia abajo a la derecha.

    En los ejes girados a = (x − y)/√2 (a lo largo de la hilada) y b = (x + y)/√2 (a través), una textura de
    lado n se repite con los desplazamientos (P, P) y (−P, P), con P = n/√2. Por eso los altos de hilada
    suman P, cada hilada da la vuelta cada 2P y la hilada que queda P más abajo es la misma corrida P.
    altos: de hiladas_rombo(n/√2, ...); largos: (mínimo, máximo) en px; tuerce: dos campos de px que ondulan
    las juntas. Devuelve el id de cada pieza y la distancia en px a su borde."""
    rnd = random.Random(semilla)
    periodo = n / RAIZ2
    vuelta = 2.0 * periodo
    filas, arriba = [], 0.0
    for alto in altos:
        piezas, total = [], 0.0
        while total < vuelta:
            piezas.append(rnd.uniform(*largos))
            total += piezas[-1]
        escala = vuelta / total
        inicios, x = [], 0.0
        for largo in piezas:
            inicios.append(x)
            x += largo * escala
        filas.append((arriba, alto, rnd.uniform(0, vuelta), inicios, len(piezas)))
        arriba += alto
    tops = [f[0] for f in filas]
    ultima = len(filas) - 1
    ids = array("i", [0]) * (n * n)
    borde = campo(n)
    dx, dy = tuerce if tuerce else (None, None)
    for y in range(n):
        for x in range(n):
            i = y * n + x
            if dx is None:
                xw, yw = x + 0.5, y + 0.5
            else:
                xw, yw = x + 0.5 + dx[i], y + 0.5 + dy[i]
            a = (xw - yw) / RAIZ2
            b = ((xw + yw) / RAIZ2) % vuelta
            if b >= periodo:
                b -= periodo
                a -= periodo
            r = min(ultima, bisect.bisect_right(tops, b) - 1)
            top, alto, desfase, inicios, cantidad = filas[r]
            v = b - top
            s = (a - desfase) % vuelta
            k = bisect.bisect_right(inicios, s) - 1
            fin = inicios[k + 1] if k + 1 < cantidad else vuelta
            ids[i] = r * 1024 + k
            borde[i] = suave_min((s - inicios[k], fin - s, v, alto - v), suavidad)
    return ids, borde


def rayitas(n, semilla, cantidad, largo, angulo=0.0, abanico=0.25, grosor=0.6):
    """Trazos cortos y rectos (las muescas del pincel dentro de una piedra): campo de 0 a 1, continuo al
    repetirse. largo: (mínimo, máximo) en px; angulo en radianes, con `abanico` de variación."""
    rnd = random.Random(semilla)
    salida = campo(n)
    for _ in range(cantidad):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        a = angulo + rnd.uniform(-abanico, abanico)
        total = rnd.uniform(*largo)
        ca, sa = math.cos(a), math.sin(a)
        ancho0 = grosor * rnd.uniform(0.8, 1.3)
        pasos = max(2, int(total / 0.5))
        for k in range(pasos + 1):
            f = k / pasos
            px, py = x + ca * total * (f - 0.5), y + sa * total * (f - 0.5)
            ancho = ancho0 * (0.55 + 0.45 * math.sin(math.pi * f))
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1):
                    qx, qy = int(px) + ox, int(py) + oy
                    al = max(0.0, min(1.0, ancho - math.hypot(qx + 0.5 - px, qy + 0.5 - py) + 0.5))
                    j = (qy % n) * n + qx % n
                    if al > salida[j]:
                        salida[j] = al
    return salida


def torcer(n, valores, dx, dy, kx=1.0, ky=1.0):
    """El campo `valores` visto a través del desplazamiento (dx · kx, dy · ky) en px, con interpolación
    bilineal: los bordes de un campo a escalones salen limpios, sin diente de sierra. Continuo al repetirse."""
    salida = campo(n)
    for y in range(n):
        fila = y * n
        for x in range(n):
            i = fila + x
            fx, fy = x + dx[i] * kx, y + dy[i] * ky
            x0, y0 = math.floor(fx), math.floor(fy)
            tx, ty = fx - x0, fy - y0
            x0, y0 = x0 % n, y0 % n
            x1, a, b = (x0 + 1) % n, y0 * n, ((y0 + 1) % n) * n
            arriba = valores[a + x0] + (valores[a + x1] - valores[a + x0]) * tx
            abajo = valores[b + x0] + (valores[b + x1] - valores[b + x0]) * tx
            salida[i] = arriba + (abajo - arriba) * ty
    return salida


def bajo_junta(n, dentro):
    """Para cada píxel, cuántos píxeles tiene encima hasta la junta más cercana de su columna (0 en la
    junta), dando la vuelta a la textura: por ahí cuelga el musgo de los muros."""
    salida = campo(n, float(n))
    for x in range(n):
        cuenta = None
        for y in range(2 * n):
            i = (y % n) * n + x
            if dentro[i] <= 0.0:
                cuenta = 0.0
            elif cuenta is not None:
                cuenta += 1.0
            if cuenta is not None:
                salida[i] = cuenta
    return salida


def color_pieza(paleta, semilla, variacion=0.03):
    """Función id → color de la pieza: uno de la paleta con una variación pequeña de valor y de tono."""
    def color(pid):
        c = elegir(paleta, azar(pid, semilla, 1))
        k = 1.0 + variacion * (azar(pid, semilla, 2) * 2.0 - 1.0)
        t = variacion * 0.6 * (azar(pid, semilla, 3) * 2.0 - 1.0)
        return (c[0] * k * (1.0 + t), c[1] * k, c[2] * k * (1.0 - t))
    return color


def pintar_piezas(n, ids, borde, p, semilla):
    """Piezas de piedra con el trazo del concepto: color casi plano por pieza, junta oscura de grosor
    desigual, canto claro hacia la luz y oscuro al otro lado, la cara algo más clara hacia la luz (bombeo),
    manchas de pincel suaves (distintas en cada pieza) y musgo de borde nítido que llena parte de las juntas
    y en algunos corros se sube a la piedra (en los muros, además, cuelga de las juntas: `caida`).
    Devuelve R, G, B y, por píxel, cuánta piedra limpia hay (0 en la junta y en el musgo), para dibujar
    encima muescas y grietas."""
    m = p["metros"]
    px_m = n / m
    junta, bisel = p["junta"], p["bisel"]
    color_de = p["color"]
    jr, jg, jb = p["junta_color"]
    fr, fg, fb = p["junta_fondo"]
    celdas = m / p.get("mancha_m", 0.25)
    manchas = fbm(n, semilla + 1, [(celdas, 0.5), (celdas * 2.2, 0.3), (celdas * 5, 0.2)])
    grano = fbm(n, semilla + 2, [(max(2, n // 14), 0.5), (max(2, n // 6), 0.5)])
    trazo = fbm(n, semilla + 3, [(m * 2.5, 0.6), (m * 6, 0.4)])
    u_osc = cuantil(manchas, p.get("parte_oscura", 0.22))
    u_cla = cuantil(manchas, 1.0 - p.get("parte_clara", 0.14))
    filo = p.get("filo", 0.05)
    mo = p["mancha"]
    # Mancha del centro de la pieza (los adoquines pintados la llevan): (px desde el borde donde empieza, px
    # donde ya es plena, cuánto la deforma el ruido en px, fuerza).
    centro = p.get("centro")
    claro, canto = p["claro"], p["canto"]
    f_osc, f_cla = p.get("fuerza_oscura", 1.0), p.get("fuerza_clara", 0.45)
    # La junta engorda y adelgaza a lo largo del trazo.
    grosor = p.get("trazo", 0.35)
    dentro = array("f", [borde[i] - junta * (1.0 + grosor * (2.0 * trazo[i] - 1.0)) for i in range(n * n)])
    # Dos relieves: el canto (bisel corto y marcado) y el bombeo de la cara (ancho y suave).
    altura, lomo = campo(n), campo(n)
    tope = bisel * p.get("relieve", 0.5)
    ancho_lomo = p.get("bombeo_ancho", bisel * 5.0)
    tope_lomo = ancho_lomo * p.get("bombeo", 0.1)
    for i in range(n * n):
        d = dentro[i]
        if d > 0.0:
            t = d / bisel
            altura[i] = t * t * (3.0 - 2.0 * t) * tope if t < 1.0 else tope
            t = d / ancho_lomo
            lomo[i] = t * t * (3.0 - 2.0 * t) * tope_lomo if t < 1.0 else tope_lomo
    direccion = p.get("luz", L_SUELO)
    luz = sombreado(n, altura, direccion, p.get("fuerza", 0.55))
    luz_lomo = sombreado(n, lomo, direccion, 1.0)
    g_canto, piso = p.get("canto_fuerza", 4.0), p.get("piso", 0.82)
    g_amp = 2.0 * p.get("grano", 0.02)
    ocl, ancho_ocl = p.get("oclusion", 0.05), bisel * 1.8

    # Musgo: `verdin` dice dónde lo hay; `mata`, su tono y lo desigual de su borde.
    paleta_musgo = p.get("musgo")
    if paleta_musgo:
        corro = m / p.get("musgo_m", 1.7)      # celdas del corro de musgo más grande
        verdin = fbm(n, semilla + 4, [(max(1, corro), 0.45), (corro * 2.3, 0.33), (corro * 5.3, 0.22)])
        mata = fbm(n, semilla + 5, [(m * 5, 0.5), (m * 12, 0.5)])
        toque = fbm(n, semilla + 6, [(n // 9, 0.5), (n // 4, 0.5)])
        u_junta = cuantil(verdin, 1.0 - p.get("musgo_junta", 0.4))
        u_piedra = cuantil(verdin, 1.0 - p.get("musgo_piedra", 0.1))
        rampa = max(1e-6, (max(verdin) - u_piedra) * 0.6)
        ancho_musgo = p.get("musgo_ancho", 0.04 * px_m)
        orla = p.get("musgo_orla", 0.9)
        caida = p.get("caida", 0.0)
        if caida > 0.0:
            cae = bajo_junta(n, dentro)
            chorro = fbm(n, semilla + 7, [(m * 22, max(1, m * 1.5), 0.6), (m * 48, m * 3, 0.4)])
        u_toque = cuantil(toque, 0.76)
        t_musgo = p.get("musgo_tono", 0.3)
        # Huecos entre las esquinas romas de cuatro piezas: ahí el verdín se agarra casi siempre.
        hondo, u_hueco = p.get("musgo_hueco", 0.0), cuantil(mata, 1.0 - p.get("musgo_huecos", 0.6))
        # Musgo de las juntas a trozos (parte de la junta que queda sin él), no en rayas seguidas.
        roto = p.get("musgo_roto", 0.0)
        u_roto = cuantil(toque, roto) if roto > 0.0 else 0.0

    R, G, B = campo(n), campo(n), campo(n)
    piedra = campo(n)
    cache = {}
    for y in range(n):
        fila = y * n
        for x in range(n):
            i = fila + x
            d = dentro[i]
            g = grano[i]
            # --- Musgo: cuánto tapa aquí.
            tapa = 0.0
            if paleta_musgo:
                v = verdin[i]
                if v > u_junta:
                    alcance = orla * suave(u_junta, u_junta + 0.02, v)
                    if roto > 0.0:
                        alcance *= suave(u_roto - 0.03, u_roto + 0.03, toque[i])
                    if v > u_piedra:
                        alcance += ancho_musgo * suave(u_piedra, u_piedra + rampa, v) * (0.3 + 1.4 * mata[i])
                    if caida > 0.0:
                        tapa = alcance * 0.4 - d + 0.5
                        cuelga = alcance * caida * (0.25 + 1.75 * chorro[i]) - cae[i] + 0.5
                        if cuelga > tapa:
                            tapa = cuelga
                    else:
                        tapa = alcance - d + 0.5
                    tapa = 0.0 if tapa < 0.0 else 1.0 if tapa > 1.0 else tapa
                if hondo > 0.0 and tapa < 1.0 and d < -hondo and mata[i] > u_hueco:
                    a = -hondo - d + 0.5
                    a = 1.0 if a > 1.0 else a
                    tapa = a if a > tapa else tapa
            if tapa >= 1.0:
                t = t_musgo + 0.4 * mata[i] + 0.1 * (g - 0.5)
                if d < -0.5:
                    t -= 0.16
                if toque[i] > u_toque:
                    t += 0.22
                R[i], G[i], B[i] = gradiente(paleta_musgo, t)
                continue
            # --- Junta o piedra.
            if d <= -0.5:
                h = suave(-0.5, -junta, d)
                k = 0.94 + 0.12 * g
                cr, cg, cb = (jr + (fr - jr) * h) * k, (jg + (fg - jg) * h) * k, (jb + (fb - jb) * h) * k
            else:
                pid = ids[i]
                base = cache.get(pid)
                if base is None:
                    c = color_de(pid)
                    base = cache[pid] = (c[0], c[1], c[2], int(azar(pid, semilla, 7) * n), int(azar(pid, semilla, 8) * n),
                                         0.3 + 0.7 * azar(pid, semilla, 9))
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
                if centro:
                    a = centro[3] * base[5] * suave(centro[0], centro[1], d + (t - 0.5) * centro[2])
                    cr *= 1.0 - a * (1.0 - mo[0])
                    cg *= 1.0 - a * (1.0 - mo[1])
                    cb *= 1.0 - a * (1.0 - mo[2])
                # Bombeo: la mitad de la cara que mira a la luz, algo más clara y cálida; la otra, más fría.
                f = luz_lomo[i]
                if f > 1.0:
                    a = (f - 1.0) * 2.2
                    a = 0.6 if a > 0.6 else a
                    cr += (claro[0] - cr) * a
                    cg += (claro[1] - cg) * a
                    cb += (claro[2] - cb) * a
                    f = 1.0
                else:
                    f = 1.0 - (1.0 - f) * 1.1
                    cb /= 0.985 + 0.015 * f
                k = luz[i]
                if k > 1.0:
                    # Canto de luz: un trazo claro que va y viene a lo largo del borde.
                    a = (k - 1.0) * g_canto * (0.35 + 1.3 * trazo[i])
                    a = 1.0 if a > 1.0 else a
                    cr += (canto[0] - cr) * a
                    cg += (canto[1] - cg) * a
                    cb += (canto[2] - cb) * a
                else:
                    f *= piso if k < piso else k
                f *= 1.0 + g_amp * (g - 0.5)
                if d < ancho_ocl:
                    f *= 1.0 - ocl * (1.0 - d / ancho_ocl)
                cr, cg, cb = cr * f, cg * f, cb * f
                if d < 0.5:
                    a = d + 0.5
                    cr, cg, cb = jr + (cr - jr) * a, jg + (cg - jg) * a, jb + (cb - jb) * a
                    piedra[i] = a * (1.0 - tapa)
                else:
                    piedra[i] = 1.0 - tapa
            if tapa > 0.0:
                c = gradiente(paleta_musgo, t_musgo - 0.06 + 0.4 * mata[i])
                cr, cg, cb = cr + (c[0] - cr) * tapa, cg + (c[1] - cg) * tapa, cb + (c[2] - cb) * tapa
            R[i], G[i], B[i] = cr, cg, cb
    return R, G, B, piedra


def oscurecer(R, G, B, n, trazos, donde, factor, margen=0.9):
    """Aplica trazos oscuros (campo 0–1) solo sobre la piedra limpia (`donde` > margen)."""
    for i in range(n * n):
        a = trazos[i]
        if a > 0.0 and donde[i] > margen:
            R[i] *= 1.0 - a * (1.0 - factor[0])
            G[i] *= 1.0 - a * (1.0 - factor[1])
            B[i] *= 1.0 - a * (1.0 - factor[2])


# ---------- Suelo del muelle ----------


def adoquin(n, m):
    """Adoquines del muelle: piezas de unos 0,47 × 0,5 m en hiladas a 45° (en rombo, como en la pintura,
    porque la pieza del muelle no se gira), de esquinas romas, rosa empolvado con una mancha lila y un par de
    muescas, canto claro hacia la cámara, junta oscura fina y verdín que en algunos corros se come los bordes."""
    px_m = n / m
    altos = hiladas_rombo(n / RAIZ2, 6, 0.14, 601)
    ids, borde = celdas_rombo(n, altos, (0.38 * px_m, 0.64 * px_m), 602, suavidad=0.09 * px_m,
                              tuerce=desvio(n, m, 603, 0.03, (1.5, 4.0)))
    R, G, B, piedra = pintar_piezas(n, ids, borde, {
        "metros": m, "color": color_pieza(ADOQUIN, 604, 0.035), "junta": 0.0085 * px_m, "bisel": 0.03 * px_m, "trazo": 0.7,
        "junta_color": JUNTA_ADOQUIN, "junta_fondo": JUNTA_ADOQUIN_FONDO, "mancha": ADOQUIN_MANCHA, "mancha_m": 0.2,
        "claro": ADOQUIN_CLARO, "canto": ADOQUIN_CANTO, "luz": L_SUELO, "fuerza": 0.6, "canto_fuerza": 5.0, "piso": 0.86,
        "oclusion": 0.03, "bombeo": 0.05, "bombeo_ancho": 0.16 * px_m, "parte_oscura": 0.09, "parte_clara": 0.08,
        "fuerza_oscura": 0.7, "fuerza_clara": 0.4, "filo": 0.07, "centro": (0.08 * px_m, 0.15 * px_m, 0.12 * px_m, 0.85),
        "musgo": MUSGO, "musgo_junta": 0.5, "musgo_piedra": 0.07, "musgo_ancho": 0.045 * px_m, "musgo_orla": 1.1,
        "musgo_tono": 0.36, "musgo_hueco": 1.7, "musgo_huecos": 0.6, "musgo_roto": 0.45,
    }, 605)
    muescas = rayitas(n, 606, round(m * m * 9), (0.05 * px_m, 0.11 * px_m), 0.0, 0.22, 1.0)
    oscurecer(R, G, B, n, muescas, piedra, ADOQUIN_MUESCA)
    return R, G, B


# ---------- Piedra de muros ----------


def sillar(n, m):
    """Sillares grises de muros, torre y compuerta: hiladas desiguales (de 0,2 a 0,3 m, como las del kit) con
    piezas de 0,24 a 0,46 m y alguna partida en dos, cada una de su gris, con el canto de arriba claro y la
    cara más oscura hacia abajo; junta oscura, musgo en las juntas que cuelga a chorreones, muescas y grietas."""
    px_m = n / m
    ids, borde = celdas_hiladas(n, hileras(n, 0.25 * px_m, 0.22, 611), (0.24 * px_m, 0.46 * px_m), 612,
                                suavidad=0.025 * px_m, tuerce=desvio(n, m, 613, 0.006), partidas=0.08, ladeo=0.06)
    R, G, B, piedra = pintar_piezas(n, ids, borde, {
        "metros": m, "color": color_pieza(SILLAR, 614, 0.05), "junta": 0.009 * px_m, "bisel": 0.016 * px_m, "trazo": 0.45,
        "junta_color": JUNTA_SILLAR, "junta_fondo": JUNTA_SILLAR_FONDO, "mancha": (0.93, 0.93, 0.95), "mancha_m": 0.16,
        "claro": SILLAR_CLARO_T, "canto": SILLAR_CANTO, "luz": L_MURO, "fuerza": 0.55, "canto_fuerza": 4.0, "piso": 0.84,
        "oclusion": 0.07, "bombeo": 0.1, "bombeo_ancho": 0.085 * px_m, "parte_oscura": 0.2, "parte_clara": 0.14,
        "fuerza_oscura": 0.8, "fuerza_clara": 0.35, "filo": 0.06, "musgo": MUSGO_MURO, "musgo_junta": 0.5,
        "musgo_piedra": 0.15, "musgo_ancho": 0.022 * px_m, "musgo_orla": 1.4, "caida": 3.0, "musgo_tono": 0.42,
        "musgo_m": 0.8,
    }, 615)
    muescas = rayitas(n, 616, round(m * m * 18), (0.02 * px_m, 0.06 * px_m), 0.0, 0.6, 0.7)
    oscurecer(R, G, B, n, muescas, piedra, (0.7, 0.7, 0.74))
    grietas = rajas(n, 617, round(m * m * 1.5), (0.08 * px_m, 0.24 * px_m), 0.6)
    oscurecer(R, G, B, n, grietas, piedra, (0.6, 0.62, 0.66), 0.5)
    return R, G, B


def sillar_claro(n, m):
    """Piedra clara de cadenas, dovelas y remates: bloques grandes (hiladas de medio metro) de junta fina y
    poco marcada, porque esas piezas se modelan sueltas; casi lisa, con su canto claro y alguna muesca."""
    px_m = n / m
    ids, borde = celdas_hiladas(n, hileras(n, 0.5 * px_m, 0.06, 621), (0.55 * px_m, 0.95 * px_m), 622,
                                suavidad=0.02 * px_m, tuerce=desvio(n, m, 623, 0.004), ladeo=0.03)
    R, G, B, piedra = pintar_piezas(n, ids, borde, {
        "metros": m, "color": color_pieza(PIEDRA_CLARA, 624, 0.025), "junta": 0.005 * px_m, "bisel": 0.014 * px_m,
        "junta_color": JUNTA_CLARA, "junta_fondo": JUNTA_CLARA_FONDO, "mancha": (0.95, 0.95, 0.965), "mancha_m": 0.2,
        "claro": PIEDRA_CLARA_T, "canto": PIEDRA_CLARA_CANTO, "luz": L_MURO, "fuerza": 0.45, "canto_fuerza": 3.0, "piso": 0.9,
        "oclusion": 0.04, "bombeo": 0.04, "bombeo_ancho": 0.12 * px_m, "parte_oscura": 0.2, "parte_clara": 0.14,
        "fuerza_oscura": 0.8, "fuerza_clara": 0.35, "filo": 0.07, "musgo": MUSGO_MURO, "musgo_junta": 0.16,
        "musgo_piedra": 0.04, "musgo_ancho": 0.018 * px_m, "musgo_orla": 1.2, "caida": 2.4, "musgo_tono": 0.42,
        "musgo_m": 0.8,
    }, 625)
    muescas = rayitas(n, 626, round(m * m * 12), (0.02 * px_m, 0.06 * px_m), 0.0, 0.6, 0.7)
    oscurecer(R, G, B, n, muescas, piedra, (0.8, 0.8, 0.83))
    return R, G, B


def regueros(n, semilla, cantidad, largo, ancho, mordido=None, torcido=(0.3, 1.2)):
    """Regueros que bajan por un muro (musgo, humedad): manchas a plomo de borde nítido, redondas arriba y en
    punta abajo, con el borde mordido por el campo `mordido` y torcidas de `torcido` (mínimo, máximo, en
    partes de su medio ancho); continuos al repetirse. Devuelve cuánto tapan (0–1) y por dónde van (0 en la
    cabeza, 1 en la punta). largo y ancho: (mínimo, máximo) en px."""
    rnd = random.Random(semilla)
    tapa, tramo_ = campo(n), campo(n)
    for _ in range(cantidad):
        x0, y0 = rnd.uniform(0, n), rnd.uniform(0, n)
        total, w = rnd.uniform(*largo), rnd.uniform(*ancho) * 0.5
        onda, fase, vaiven = rnd.uniform(*torcido) * w, rnd.uniform(0, 6.28), rnd.uniform(0.03, 0.09)
        for k in range(int(total) + 1):
            f = k / total
            # Cabeza redonda, cuerpo que adelgaza despacio y punta fina.
            medio = w * min(1.0, (k + 0.5) / w) ** 0.5 * (1.0 - f) ** 0.55
            xc = x0 + onda * math.sin(fase + k * vaiven)
            y = int(y0) + k
            for px in range(int(xc - medio) - 1, int(xc + medio) + 2):
                j = (y % n) * n + px % n
                roe = (mordido[j] - 0.5) * 1.1 * medio if mordido else 0.0
                a = max(0.0, min(1.0, medio + roe - abs(px + 0.5 - xc) + 0.5))
                if a > tapa[j]:
                    tapa[j], tramo_[j] = a, f
    return tapa, tramo_


def yeso(n, m):
    """Yeso de los paños del entramado: gris cálido a pasadas de llana de arriba abajo, con regueros de
    humedad azulados y de verdín que bajan, algún desconchón que enseña el relleno del muro (el borde de
    arriba en sombra y el de abajo con luz), grietas finas y picaduras."""
    px_m = n / m
    grande = fbm(n, 631, [(max(1, m * 0.5), 0.4), (m * 1.5, 0.35), (m * 3.5, 0.25)])
    llana = fbm(n, 632, [(m * 4, m * 1.2, 0.55), (m * 9, m * 2.5, 0.45)])
    poro = fbm(n, 633, [(n // 10, 0.5), (n // 4, 0.5)])
    u_osc, u_cla = cuantil(llana, 0.18), cuantil(llana, 0.84)
    # Desconchones: en algunas celdas grandes, el interior de la celda encogido y con el borde mordido.
    ids, borde = voronoi(n, round(m / 0.5), round(m / 0.5), 0.9, 636)
    mordisco = fbm(n, 637, [(m * 6, 0.6), (m * 14, 0.4)])
    hueco = campo(n)
    for i in range(n * n):
        pid = ids[i]
        if azar(pid, 638) < 0.2:
            hueco[i] = borde[i] - (0.14 + 0.07 * azar(pid, 639)) * px_m + (mordisco[i] - 0.5) * 0.09 * px_m
        else:
            hueco[i] = -9.0
    grosor = 0.012 * px_m
    altura = array("f", [suave(1.0, -1.0, h) * grosor for h in hueco])
    luz = sombreado(n, altura, L_MURO, 0.9)
    grietas = rajas(n, 640, round(m * m * 1.5), (0.18 * px_m, 0.5 * px_m), 0.5)
    mojado, baja = regueros(n, 643, round(m * m * 1.5), (0.35 * px_m, 0.9 * px_m), (0.05 * px_m, 0.11 * px_m), mordisco,
                            (0.05, 0.25))
    verdin, tramo_ = regueros(n, 641, round(m * m * 2.2), (0.08 * px_m, 0.3 * px_m), (0.03 * px_m, 0.075 * px_m), mordisco)
    R, G, B = campo(n), campo(n), campo(n)
    for y in range(n):
        for x in range(n):
            i = y * n + x
            h = hueco[i]
            p = poro[i]
            if h > 1.0:
                # Relleno del muro a la vista: tres tonos de borde nítido.
                t = mordisco[((y * 3) % n) * n + (x * 3) % n]
                c = YESO_FONDO[0] if t < 0.4 else YESO_FONDO[1] if t < 0.62 else YESO_FONDO[2]
                k = 0.96 + 0.08 * p
                c = (c[0] * k, c[1] * k, c[2] * k)
            else:
                t = 0.5 + 0.56 * (grande[i] - 0.5) + 0.05 * (p - 0.5)
                v = llana[i]
                if v < u_osc:
                    t -= 0.14 * suave(u_osc, u_osc - 0.05, v)
                elif v > u_cla:
                    t += 0.14 * suave(u_cla, u_cla + 0.05, v)
                c = gradiente(YESO, t)
                # Reguero de humedad: más marcado arriba, se pierde hacia la punta.
                a = mojado[i]
                if a > 0.0:
                    c = mezcla(c, YESO_HUMEDAD, a * 0.45 * (1.0 - 0.8 * baja[i]))
                a = verdin[i]
                if a > 0.0:
                    c = mezcla(c, mezcla(YESO_VERDIN_LUZ, YESO_VERDIN, suave(0.1, 0.6, tramo_[i] + 0.3 * (p - 0.5))), a * 0.86)
                c = mezcla(c, YESO_GRIETA, grietas[i] * 0.6)
                if h > -1.0:
                    c = mezcla(c, YESO_FONDO[1], (h + 1.0) * 0.5)
            f = luz[i]
            if f > 1.0:
                c = mezcla(c, YESO_CANTO, min(1.0, (f - 1.0) * 1.4))
            else:
                f = max(0.66, f)
                c = (c[0] * f, c[1] * f, c[2] * f)
            R[i], G[i], B[i] = c
    # Picaduras: puntos oscuros pequeños, pocos.
    rnd = random.Random(642)
    for _ in range(round(m * m * 9)):
        cx, cy, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(0.004, 0.009) * px_m
        for py in range(int(cy - r) - 1, int(cy + r) + 2):
            for px in range(int(cx - r) - 1, int(cx + r) + 2):
                a = max(0.0, min(1.0, r - math.hypot(px + 0.5 - cx, py + 0.5 - cy) + 0.5)) * 0.3
                if a > 0.0:
                    i = (py % n) * n + px % n
                    R[i], G[i], B[i] = R[i] * (1.0 - a), G[i] * (1.0 - a), B[i] * (1.0 - a)
    return R, G, B


# ---------- Madera ----------


def vetas(n, semilla, cantidad, grosor=(0.45, 0.9), onda=3.0):
    """Vetas dibujadas: líneas finas a lo largo de x, algo onduladas, que se afinan y se cortan; continuas al
    repetirse. Devuelve un campo de 0 a 1."""
    rnd = random.Random(semilla)
    salida = campo(n)
    vuelta = 2.0 * math.pi
    for _ in range(cantidad):
        y0 = rnd.uniform(0, n)
        a1, a2, a3 = rnd.uniform(0.4, 1.0) * onda, rnd.uniform(0.0, 0.5) * onda, rnd.uniform(0.0, 0.25) * onda
        f1, f2, f3 = rnd.uniform(0, vuelta), rnd.uniform(0, vuelta), rnd.uniform(0, vuelta)
        g = rnd.uniform(*grosor)
        trozos, fase, entera = rnd.choice((1, 1, 2)), rnd.uniform(0, vuelta), rnd.random() < 0.4
        for x in range(n):
            t = vuelta * (x + 0.5) / n
            y = y0 + a1 * math.sin(t + f1) + a2 * math.sin(2 * t + f2) + a3 * math.sin(3 * t + f3)
            fuerza = 0.75 + 0.25 * math.sin(t + fase) if entera else max(0.0, min(1.0, 0.45 + 1.3 * math.sin(trozos * t + fase)))
            if fuerza <= 0.0:
                continue
            ancho = g * (0.45 + 0.55 * fuerza)
            base = int(math.floor(y))
            for oy in (-2, -1, 0, 1, 2):
                py = base + oy
                al = max(0.0, min(1.0, ancho - abs(py + 0.5 - y) + 0.5)) * min(1.0, fuerza * 1.6)
                j = (py % n) * n + x
                if al > salida[j]:
                    salida[j] = al
    return salida


def nudo(R, G, B, n, cx, cy, radio, oscuro, veta_c):
    """Nudo: ojo oscuro alargado según la veta, con dos anillos tenues que lo rodean como la veta al abrirse."""
    alcance_x, alcance_y = int(radio * 7) + 2, int(radio * 3.4) + 2
    for py in range(int(cy) - alcance_y, int(cy) + alcance_y + 1):
        for px in range(int(cx) - alcance_x, int(cx) + alcance_x + 1):
            dx, dy = (px + 0.5 - cx) / 2.1, py + 0.5 - cy
            d = math.hypot(dx, dy) / radio
            if d > 3.3:
                continue
            i = (py % n) * n + px % n
            if d < 1.0:
                a = max(0.0, min(1.0, (1.0 - d) * radio + 0.5))
                c = mezcla(oscuro, veta_c, 0.6 * d)
                R[i] += (c[0] - R[i]) * a
                G[i] += (c[1] - G[i]) * a
                B[i] += (c[2] - B[i]) * a
            else:
                for r0, fuerza in ((1.75, 0.42), (2.7, 0.24)):
                    a = max(0.0, min(1.0, 0.7 - abs(d - r0) * radio + 0.5)) * fuerza
                    if a > 0.0:
                        R[i] += (veta_c[0] - R[i]) * a
                        G[i] += (veta_c[1] - G[i]) * a
                        B[i] += (veta_c[2] - B[i]) * a


def clavo(R, G, B, n, cx, cy, radio):
    """Cabeza de clavo: punto de hierro oscuro con un brillo arriba a la izquierda y un cerco de óxido."""
    alcance = int(radio * 2.4) + 2
    for py in range(int(cy) - alcance, int(cy) + alcance + 1):
        for px in range(int(cx) - alcance, int(cx) + alcance + 1):
            dx, dy = px + 0.5 - cx, py + 0.5 - cy
            d = math.hypot(dx, dy)
            i = (py % n) * n + px % n
            cerco = max(0.0, min(1.0, radio * 2.2 - d)) * 0.22
            if cerco > 0.0:
                R[i], G[i], B[i] = R[i] * (1.0 - cerco * 0.8), G[i] * (1.0 - cerco), B[i] * (1.0 - cerco)
            a = max(0.0, min(1.0, radio - d + 0.5))
            if a > 0.0:
                brillo = max(0.0, min(1.0, 1.0 - math.hypot(dx + radio * 0.35, dy + radio * 0.35) / (radio * 0.6)))
                c = mezcla((58, 50, 52), (150, 140, 138), brillo * 0.8)
                R[i] += (c[0] - R[i]) * a
                G[i] += (c[1] - G[i]) * a
                B[i] += (c[2] - B[i]) * a


# Clavos de la textura (u, v en partes del lado): fuera de la franja de las tablas de pasarela, que ya los
# llevan modelados junto a las puntas.
CLAVOS = ((0.17, 0.33), (0.61, 0.58), (0.87, 0.29))


def madera(paleta, veta_c, luz_c, sombra_c, nudo_c, semilla, lineas, nudos, clavos, contraste=1.0, vertical=False):
    def dibujo(n, m):
        """Madera sin juntas (tablas y vigas son piezas del modelo), con la veta a lo largo de x: bandas
        largas de tono, pinceladas de luz y de sombra muy alargadas, vetas dibujadas (gruesas y tenues, y
        finas y oscuras), nudos y cabezas de clavo.

        Las tablas de las pasarelas son piezas sueltas con el origen en el centro de su cara de arriba y la
        textura va pegada a la pieza: todas enseñan la franja de ±0,12 m alrededor de v = 0 (el borde de
        abajo y el de arriba del PNG). En esa franja la madera cambia poco a lo largo de la tabla (una
        mancha o un nudo se repetirían en el mismo sitio de todas y dibujarían una raya a lo largo de la
        pasarela) y no hay nudos ni clavos."""
        px_m = n / m
        banda = fbm(n, semilla, [(1, m * 6, 0.4), (m * 2, m * 14, 0.35), (m * 4, m * 30, 0.25)])
        pincel = fbm(n, semilla + 1, [(1, m * 16, 0.5), (m * 3, m * 34, 0.5)])
        fibra = fbm(n, semilla + 2, [(m * 5, m * 90, 0.6), (m * 12, m * 128, 0.4)])
        # Franja de las tablas: cada fila se acerca a su media, así las bandas la recorren de punta a punta.
        for y in range(n):
            v = (n - (y + 0.5)) / px_m
            v = v - m if v > m / 2 else v
            peso = 0.55 * suave(0.21, 0.13, abs(v))
            if peso > 0.0:
                fila = slice(y * n, (y + 1) * n)
                for valores in (banda, pincel):
                    media = sum(valores[fila]) / n
                    valores[fila] = array("f", [x + (media - x) * peso for x in valores[fila]])
        u_som, u_luz = cuantil(pincel, 0.17), cuantil(pincel, 0.86)
        gruesas = vetas(n, semilla + 5, round(lineas * m * 0.6), grosor=(1.4, 2.8), onda=0.008 * px_m)
        finas = vetas(n, semilla + 3, round(lineas * m), onda=0.01 * px_m)
        R, G, B = campo(n), campo(n), campo(n)
        for i in range(n * n):
            c = gradiente(paleta, 0.5 + contraste * (0.54 * (banda[i] - 0.5) + 0.22 * (fibra[i] - 0.5)))
            t = pincel[i]
            if t < u_som:
                c = mezcla(c, sombra_c, 0.45 * contraste * suave(u_som, u_som - 0.04, t))
            elif t > u_luz:
                c = mezcla(c, luz_c, 0.45 * contraste * suave(u_luz, u_luz + 0.04, t))
            c = mezcla(c, veta_c, gruesas[i] * 0.4)
            R[i], G[i], B[i] = mezcla(c, veta_c, finas[i] * 0.66)
        # Nudos y clavos: solo en la parte media de la textura (ver arriba).
        rnd = random.Random(semilla + 4)
        for _ in range(round(nudos * m * m)):
            nudo(R, G, B, n, rnd.uniform(0, n), rnd.uniform(0.3, 0.7) * n, rnd.uniform(0.008, 0.014) * px_m, nudo_c, veta_c)
        if clavos:
            for u, v in CLAVOS:
                clavo(R, G, B, n, u * n, v * n, 0.011 * px_m)
        if vertical:
            # La veta a lo alto (postes y pies derechos): la misma madera, traspuesta. No está en la tabla
            # del plano; sirve para sacar una variante si hace falta.
            R, G, B = (array("f", [c[x * n + y] for y in range(n) for x in range(n)]) for c in (R, G, B))
        return R, G, B
    return dibujo


# ---------- Roca ----------


def grietas_a_plomo(n, semilla, cantidad, largo, inclinacion=0.35, grosor=1.2):
    """Grietas largas casi verticales, de pocos quiebros y en cuña (anchas en medio): campo de 0 a 1."""
    rnd = random.Random(semilla)
    salida = campo(n)
    for _ in range(cantidad):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        angulo = math.pi / 2 + rnd.uniform(-inclinacion, inclinacion)
        total = rnd.uniform(*largo)
        tramo, paso = rnd.uniform(14, 40), 0.0
        ancho0 = grosor * rnd.uniform(0.6, 1.4)
        while paso < total:
            if tramo <= 0.0:
                angulo = math.pi / 2 + rnd.uniform(-inclinacion, inclinacion)
                tramo = rnd.uniform(14, 40)
            x += math.cos(angulo) * 0.7
            y += math.sin(angulo) * 0.7
            paso += 0.7
            tramo -= 0.7
            ancho = ancho0 * max(0.0, math.sin(math.pi * paso / total)) ** 0.6 + 0.15
            alcance = int(ancho) + 1
            for oy in range(-alcance, alcance + 1):
                for ox in range(-alcance, alcance + 1):
                    px, py = int(x) + ox, int(y) + oy
                    a = max(0.0, min(1.0, ancho - math.hypot(px + 0.5 - x, py + 0.5 - y) + 0.5))
                    j = (py % n) * n + px % n
                    if a > salida[j]:
                        salida[j] = a
    return salida


def risco(n, m):
    """Roca de los riscos, para caras ya facetadas por el modelo: dentro de cada cara, planos altos y
    ladeados de medio metro, cada uno de un tono cercano (del azul de la sombra al gris lila) y con el borde
    que mira al cielo más claro; manchas de pincel de dos tonos; unas pocas grietas hondas en cuña, casi a
    plomo, y otras finas; pinceladas en diagonal y motas de luz."""
    px_m = n / m
    dx, dy = desvio(n, m, 651, 0.11, (0.75, 2.0))
    g0, bg0 = celdas_alargadas(n, 2 * round(m / 1.9), round(m / 2.1), 652)
    c0, _ = celdas_alargadas(n, 2 * round(m / 0.9), round(m / 1.0), 653)
    f0, _ = celdas_alargadas(n, 2 * round(m / 0.42), round(m / 0.5), 654)
    grano = fbm(n, 655, [(n // 20, 0.5), (n // 7, 0.5)])
    abre = fbm(n, 656, [(max(1, m * 0.75), 0.6), (m * 2, 0.4)])
    brocha = fbm(n, 664, [(m * 3, m * 1.5, 0.5), (m * 7, m * 3.5, 0.3), (m * 14, m * 8, 0.2)])
    u_abre = cuantil(abre, 0.62)
    u_osc, u_cla = cuantil(brocha, 0.24), cuantil(brocha, 0.8)
    # Tono de cada celda en tres tamaños: bloques (tres tonos), planos y facetas (más claro, igual o más oscuro).
    def escalones(ids, semilla, tono):
        tonos = {}
        return array("f", [tonos[c] if c in tonos else tonos.setdefault(c, tono(azar(c, semilla))) for c in ids])

    bloques = escalones(g0, 657, lambda t: float(int(t * 3.0)) * 0.4)
    planos = escalones(c0, 658, lambda t: 0.9 if t > 0.7 else -0.75 if t < 0.22 else 0.0)
    facetas = escalones(f0, 659, lambda t: 0.6 if t > 0.78 else -0.5 if t < 0.18 else 0.0)
    # Cada tamaño, torcido a su manera para que los bordes no sean rectos ni coincidan.
    nivel = array("f", [a + b + c for a, b, c in zip(torcer(n, bloques, dx, dy), torcer(n, planos, dx, dy, 0.7, 0.5),
                                                     torcer(n, facetas, dx, dy, 0.4, 0.3))])
    # Grieta honda a lo largo del borde de un bloque, solo donde `abre` lo permite: en cuña.
    al_borde = torcer(n, bg0, dx, dy)
    raja = campo(n)
    for i in range(n * n):
        v = abre[i]
        if v > u_abre:
            raja[i] = max(0.0, min(1.0, 0.034 * px_m * suave(u_abre, u_abre + 0.28, v) - al_borde[i] + 0.5))
    # Los planos se cortan con un borde de unos 3 cm, no a cuchillo; de ese borde sale la luz de cada canto.
    nivel = suavizar(n, suavizar(n, nivel))
    altura = array("f", [v * 0.03 * px_m for v in nivel])
    luz = sombreado(n, altura, L_MURO, 0.42)
    sueltas = grietas_a_plomo(n, 660, round(m * m * 0.55), (0.5 * px_m, 1.5 * px_m), 0.4, 0.014 * px_m)
    finas = rajas(n, 665, round(m * m * 1.1), (0.25 * px_m, 0.7 * px_m), 0.4)
    claras = rayitas(n, 661, round(m * m * 8), (0.06 * px_m, 0.18 * px_m), -1.15, 0.35, 1.2)
    oscuras = rayitas(n, 662, round(m * m * 8), (0.06 * px_m, 0.2 * px_m), -1.15, 0.35, 1.3)
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        t = 0.31 + 0.19 * nivel[i] + 0.04 * (grano[i] - 0.5)
        v = brocha[i]
        if v < u_osc:
            t -= 0.08 * suave(u_osc, u_osc - 0.03, v)
        elif v > u_cla:
            t += 0.08 * suave(u_cla, u_cla + 0.03, v)
        f = luz[i]
        if f > 1.0:
            t += (f - 1.0) * 1.1
        else:
            t -= (1.0 - f) * 0.8
        t += 0.09 * claras[i] - 0.09 * oscuras[i]
        c = gradiente(RISCO, t)
        a = raja[i] if raja[i] > sueltas[i] else sueltas[i]
        if finas[i] * 0.6 > a:
            a = finas[i] * 0.6
        R[i], G[i], B[i] = mezcla(c, RISCO_GRIETA, a * 0.85)
    # Motas de luz: desportilladuras claras, pocas.
    rnd = random.Random(663)
    for _ in range(round(m * m * 5)):
        cx, cy, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(0.012, 0.026) * px_m
        for py in range(int(cy - r) - 1, int(cy + r) + 2):
            for px in range(int(cx - r * 1.6) - 1, int(cx + r * 1.6) + 2):
                a = max(0.0, min(1.0, (1.0 - math.hypot((px + 0.5 - cx) / 1.6, py + 0.5 - cy) / r) * r + 0.5)) * 0.6
                if a > 0.0:
                    i = (py % n) * n + px % n
                    R[i] += (RISCO_LUZ[0] - R[i]) * a
                    G[i] += (RISCO_LUZ[1] - G[i]) * a
                    B[i] += (RISCO_LUZ[2] - B[i]) * a
    return R, G, B


# ---------- Musgo y tierra ----------


def pinceladas(R, G, B, n, m, semilla, paleta, capas, tono_local=None, luz=L_SUELO):
    """Toques de pincel por capas: cada capa es (toques por m², (radio mín, máx) en m, (tono mín, máx) en la
    paleta). Cada toque es una mancha ovalada de borde nítido, más clara por el lado de la luz."""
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
                        c = gradiente(paleta, t0 + 0.14 * (dx * luz[0] + dy * luz[1]) / ra - 0.05 * r)
                        i = (py % n) * n + px % n
                        R[i] += (c[0] - R[i]) * a
                        G[i] += (c[1] - G[i]) * a
                        B[i] += (c[2] - B[i]) * a


def musgo_aldea(n, m):
    """Musgo de tejados, muros y rocas, al sol: almohadillas pequeñas de verde amarillo sobre fondo oliva, cada
    una con su luz, y encima hojitas a toques, de la sombra a los toques de lima; en corros más claros y
    más oscuros."""
    px_m = n / m
    ids, borde = voronoi(n, round(m / 0.085), round(m / 0.085), 0.95, 661, suavidad=0.02 * px_m)
    corros = fbm(n, 662, [(m * 1.2, 0.55), (m * 3, 0.45)])
    fino = fbm(n, 663, [(n // 10, 0.5), (n // 4, 0.5)])
    altura = campo(n)
    for i in range(n * n):
        altura[i] = suave(0.0, 0.035 * px_m, borde[i]) * (0.4 + 0.6 * azar(ids[i], 664)) * 0.02 * px_m
    luz = sombreado(n, altura, L_SUELO, 0.5)
    local = array("f", [(v - 0.5) * 0.26 for v in corros])
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        t = 0.62 + local[i] + 0.1 * (azar(ids[i], 665) - 0.5) + 0.05 * (fino[i] - 0.5) + 0.22 * (luz[i] - 1.0)
        t -= 0.1 * (1.0 - suave(0.0, 0.012 * px_m, borde[i]))
        R[i], G[i], B[i] = gradiente(MUSGO, t)
    # Toques: unos pocos algo más oscuros, muchos del tono del musgo y algunos de lima.
    pinceladas(R, G, B, n, m, 666, MUSGO, [(30, (0.022, 0.04), (0.46, 0.54)), (80, (0.018, 0.034), (0.56, 0.7)),
                                           (40, (0.012, 0.022), (0.7, 0.84)), (12, (0.008, 0.014), (0.9, 1.0))], local)
    return R, G, B


def tierra_huerto(n, m):
    """Tierra cavada del huerto, al sol: terrones grandes y, entre ellos, tierra menuda; cada terrón con su
    tono, su lado claro hacia la luz y su sombra, alguna piedrecita y briznas de paja."""
    px_m = n / m
    ids, borde = voronoi(n, round(m / 0.16), round(m / 0.16), 0.95, 671, suavidad=0.035 * px_m)
    ids2, borde2 = voronoi(n, round(m / 0.05), round(m / 0.05), 0.95, 672, suavidad=0.01 * px_m)
    manchas = fbm(n, 673, [(m * 1.2, 0.5), (m * 3, 0.3), (m * 8, 0.2)])
    grano = fbm(n, 674, [(n // 10, 0.5), (n // 4, 0.5)])
    altura = campo(n)
    terron = {}
    for i in range(n * n):
        pid = ids[i]
        a = terron.get(pid)
        if a is None:
            a = terron[pid] = azar(pid, 675)
        # Solo la mitad de las celdas grandes son terrones que sobresalen; el resto es tierra menuda.
        # (El terrón es un lomo redondo: sube despacio desde el borde hasta su centro.)
        alto = suave(0.0, 0.07 * px_m, borde[i] - 0.008 * px_m) * (a - 0.45) * 2.0 if a > 0.45 else 0.0
        altura[i] = (alto * 0.034 + suave(0.0, 0.014 * px_m, borde2[i]) * (0.3 + 0.7 * azar(ids2[i], 676)) * 0.005) * px_m
    luz = sombreado(n, altura, L_SUELO, 0.5)
    R, G, B = campo(n), campo(n), campo(n)
    for i in range(n * n):
        a = terron[ids[i]]
        t = 0.57 + 0.3 * (manchas[i] - 0.5) + 0.12 * (azar(ids2[i], 677) - 0.5) + 0.06 * (grano[i] - 0.5)
        if a > 0.45:
            t += 0.2 * (a - 0.45) * suave(0.0, 0.03 * px_m, borde[i] - 0.008 * px_m)
        f = luz[i]
        if f > 1.0:
            t += (f - 1.0) * 0.5
            f = 1.0 + (f - 1.0) * 0.15
        else:
            f = max(0.78, f)
        c = gradiente(TIERRA, t)
        R[i], G[i], B[i] = c[0] * f, c[1] * f, c[2] * f
    # Piedrecitas claras y briznas de paja.
    pinceladas(R, G, B, n, m, 678, [(130, 114, 104), (160, 142, 128), (188, 170, 154)], [(7, (0.008, 0.018), (0.2, 0.9))])
    paja = rayitas(n, 679, round(m * m * 10), (0.03 * px_m, 0.08 * px_m), 0.0, 1.57, 0.55)
    for i in range(n * n):
        a = paja[i] * 0.7
        if a > 0.0:
            R[i] += (206 - R[i]) * a
            G[i] += (170 - G[i]) * a
            B[i] += (120 - B[i]) * a
    return R, G, B


# ---------- Grano sin color: tejas y lonas ----------


def neutro(k):
    """Pasa un campo de factores de luz (1 = el color del material) a un gris cuya media en lineal es
    NIVEL_NEUTRO. Devuelve R, G, B iguales."""
    media = sum(k) / len(k)
    escala = NIVEL_NEUTRO / media
    gris = array("f", [255.0 * gamma(v * escala) for v in k])
    return gris, array("f", gris), array("f", gris)


def teja(n, m):
    """Grano de las tejas de barro (gris claro: el color lo pone cada material): a favor de la pendiente
    (v), surcos oscuros de un dedo de ancho y franjas más anchas, unas oscuras y otras lavadas, que son lo
    que se ve de lejos; manchas de cocción suaves; y, para verlas de cerca, chorreones finos, poros y
    desportilladuras."""
    px_m = n / m
    franjas = fbm(n, 687, [(m * 9, m * 2, 0.55), (m * 18, m * 3, 0.45)])
    manchas = fbm(n, 681, [(m * 3.5, 0.5), (m * 8, 0.3), (m * 16, 0.2)])
    grano = fbm(n, 683, [(n // 10, 0.5), (n // 4, 0.5)])
    u_osc, u_cla = cuantil(manchas, 0.2), cuantil(manchas, 0.84)
    f_osc, f_cla = cuantil(franjas, 0.2), cuantil(franjas, 0.85)
    surcos = rayitas(n, 688, round(m * m * 13), (0.14 * px_m, 0.4 * px_m), math.pi / 2, 0.05, 2.1)
    chorreones = rayitas(n, 684, round(m * m * 40), (0.07 * px_m, 0.26 * px_m), math.pi / 2, 0.07, 0.62)
    luces = rayitas(n, 685, round(m * m * 12), (0.05 * px_m, 0.16 * px_m), math.pi / 2, 0.07, 0.7)
    k = campo(n, 1.0)
    for i in range(n * n):
        f = 1.0 + 0.04 * (grano[i] - 0.5)
        v = franjas[i]
        if v < f_osc:
            f *= 1.0 - 0.1 * suave(f_osc, f_osc - 0.04, v)
        elif v > f_cla:
            f *= 1.0 + 0.09 * suave(f_cla, f_cla + 0.04, v)
        f *= 1.0 - 0.2 * surcos[i]
        v = manchas[i]
        if v < u_osc:
            f *= 1.0 - 0.07 * suave(u_osc, u_osc - 0.06, v)
        elif v > u_cla:
            f *= 1.0 + 0.06 * suave(u_cla, u_cla + 0.06, v)
        f *= 1.0 + 0.1 * luces[i]
        f *= 1.0 - 0.22 * chorreones[i]
        k[i] = f
    # Poros oscuros y desportilladuras claras.
    rnd = random.Random(686)
    for cantidad, factor, radio in ((round(m * m * 70), 0.8, (0.003, 0.007)), (round(m * m * 16), 1.14, (0.004, 0.009))):
        for _ in range(cantidad):
            cx, cy, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(*radio) * px_m
            for py in range(int(cy - r) - 1, int(cy + r) + 2):
                for px in range(int(cx - r) - 1, int(cx + r) + 2):
                    a = max(0.0, min(1.0, r - math.hypot(px + 0.5 - cx, py + 0.5 - cy) + 0.5))
                    if a > 0.0:
                        k[(py % n) * n + px % n] *= 1.0 + a * (factor - 1.0)
    return neutro(k)


def pliegues(n, semilla, cantidad, largo, ancho, rumbo=math.pi / 2, abanico=0.45, curva=0.35):
    """Arrugas de tela: lomos y surcos largos y suaves, algo curvos, que siguen la caída de la lona (`rumbo`);
    continuos al repetirse. Devuelve un campo de alturas en px. largo y ancho: (mínimo, máximo) en px."""
    rnd = random.Random(semilla)
    salida = campo(n)
    for _ in range(cantidad):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n)
        angulo = rumbo + rnd.uniform(-abanico, abanico)
        total, w = rnd.uniform(*largo), rnd.uniform(*ancho)
        giro = rnd.uniform(-curva, curva) / total
        alto = w * rnd.uniform(0.2, 0.36) * rnd.choice((-1.0, 1.0))
        paso = 0.0
        while paso < total:
            perfil = math.sin(math.pi * paso / total) ** 0.8
            radio = w * (0.45 + 0.55 * perfil)
            alcance = int(radio) + 1
            ix, iy = int(x), int(y)
            for oy in range(-alcance, alcance + 1):
                for ox in range(-alcance, alcance + 1):
                    d = math.hypot(ix + ox + 0.5 - x, iy + oy + 0.5 - y) / radio
                    if d < 1.0:
                        h = alto * perfil * (1.0 - d * d) ** 2
                        j = ((iy + oy) % n) * n + (ix + ox) % n
                        if abs(h) > abs(salida[j]):
                            salida[j] = h
            angulo += giro * 3.0
            x += math.cos(angulo) * 3.0
            y += math.sin(angulo) * 3.0
            paso += 3.0
    return salida


def lona(n, m):
    """Grano de la lona (gris claro: el color lo pone el material): trama fina de hilos, ondas anchas y
    blandas a favor de la caída (v) con su lado de luz y su lado de sombra, algún pliegue fino marcado y
    manchas de humedad suaves."""
    px_m = n / m
    hilos = max(8, round(n / 4))        # un hilo cada 4 px: 1,6 cm de lona basta
    paso = 2.0 * math.pi * hilos / n
    rnd = random.Random(691)
    urdimbre = [1.0 + 0.03 * (rnd.random() - 0.5) + (-0.035 if rnd.random() < 0.05 else 0.0) for _ in range(hilos)]
    trama = [1.0 + 0.03 * (rnd.random() - 0.5) + (-0.035 if rnd.random() < 0.05 else 0.0) for _ in range(hilos)]
    manchas = fbm(n, 692, [(max(1, m * 0.75), 0.45), (m * 2, 0.33), (m * 5, 0.22)])
    lavado = fbm(n, 693, [(m * 1.5, 0.6), (m * 4, 0.4)])
    u_man, u_man2 = cuantil(manchas, 0.82), cuantil(manchas, 0.95)
    ondas = pliegues(n, 694, round(m * m * 2.2), (0.6 * px_m, 1.6 * px_m), (0.09 * px_m, 0.2 * px_m))
    finos = pliegues(n, 695, round(m * m * 1.2), (0.3 * px_m, 0.9 * px_m), (0.02 * px_m, 0.04 * px_m))
    altura = suavizar(n, suavizar(n, array("f", [a * 0.55 + b for a, b in zip(ondas, finos)])))
    luz = sombreado(n, altura, (0.5, -0.45, 0.74), 0.55)
    k = campo(n, 1.0)
    for y in range(n):
        cy = math.cos(paso * (y + 0.5))
        ty = trama[int((y + 0.5) * hilos / n) % hilos]
        for x in range(n):
            i = y * n + x
            # Tafetán: cada hilo pasa una vez por encima y otra por debajo.
            f = 1.0 + 0.03 * math.cos(paso * (x + 0.5)) * cy
            f *= urdimbre[int((x + 0.5) * hilos / n) % hilos] * ty
            f *= 1.0 + 0.05 * (lavado[i] - 0.5)
            v = manchas[i]
            if v > u_man:
                f *= 1.0 - 0.08 * suave(u_man, u_man + 0.05, v)
                if v > u_man2:
                    f *= 1.0 - 0.06 * suave(u_man2, u_man2 + 0.02, v)
            k[i] = f * max(0.8, min(1.12, luz[i]))
    return neutro(k)


# ---------- Tabla de materiales ----------
# nombre de archivo: (px de lado, metros que cubre, luz con la que se calibra, dibujo).
# Los metros tienen que coincidir con SandboxBuilder.SumergidaMaterials (y con el §5 del plano).

MATERIALES = {
    "Adoquin": (512, 4, "sol", adoquin),
    "Sillar": (512, 2, "sombra", sillar),
    "Sillar claro": (512, 2, "sombra", sillar_claro),
    "Yeso": (512, 2, "sombra", yeso),
    "Madera vieja": (256, 1, "sol", madera(MADERA, MADERA_VETA, MADERA_LUZ, MADERA_SOMBRA, MADERA_NUDO, 701, 14, 3, True)),
    "Madera oscura": (256, 1, "sombra", madera(MADERA_OSCURA, OSCURA_VETA, OSCURA_LUZ, OSCURA_SOMBRA, OSCURA_NUDO, 711,
                                               12, 2, False, 0.75)),
    "Teja": (256, 1, "neutra", teja),
    "Risco": (512, 4, "sombra", risco),
    "Musgo aldea": (512, 2, "sol", musgo_aldea),
    "Tierra huerto": (512, 2, "sol", tierra_huerto),
    "Lona": (512, 2, "neutra", lona),
}


def generar(nombre, salida=SALIDA, vista=None):
    n, metros, luz, dibujo = MATERIALES[nombre]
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
    guardar_png(os.path.join(salida, nombre + ".png"), n, filas)
    if vista:
        guardar_png(os.path.join(vista, nombre + ".png"), n, vistas_)
    # Color medio que se verá (la media se hace en lineal, como al alejarse la cámara) y nivel medio del PNG.
    a_lineal = [lineal(v / 255) for v in range(256)]
    visto = [round(255 * gamma(sum(a_lineal[v] for v in c) / len(c))) for c in (r8, g8, b8)]
    nivel = sum(sum(a_lineal[v] for v in c) / len(c) for c in (ar, ag, ab)) / 3.0
    return nombre, n, metros, luz, visto, nivel, saturados


def muestras():
    for nombre, zona in MUESTRAS.items():
        salida = subprocess.run(["magick", CONCEPTO, "-crop", zona, "+repage", "-kmeans", "6", "-format", "%c",
                                 "histogram:info:-"], capture_output=True, text=True).stdout
        grupos = sorted(((int(l.split(":")[0]), l.split("(")[1].split(")")[0]) for l in salida.splitlines() if "(" in l),
                        reverse=True)
        print(f"{nombre:42} {zona:16} " + " | ".join(color for _, color in grupos))


def colores(carpeta=SALIDA):
    """Color medio que dará en el juego cada textura ya generada, según la luz de la cara: con su luz de
    calibración, en sombra del todo, mirando a la cámara, mirando al sol (a la derecha) y de suelo (con el
    realce). Sirve para comparar con la pintura y para calcular tintes: tinte = color buscado / color medio,
    en lineal."""
    luces = (LUZ["sombra"], luz_de_muro(0), luz_de_cara(HACIA_EL_SOL[0]), luz_de_cara(HACIA_EL_SOL[1]))
    print(f"{'':14} {'calibrada':>15} {'en sombra':>15} {'hacia la cámara':>15} {'al sol':>15} {'suelo':>15}")
    for nombre, (_, _, luz, _) in MATERIALES.items():
        if luz == "neutra":
            _, _, png = leer_rgb(os.path.join(carpeta, nombre + ".png"))
            niveles = sorted(lineal(v / 255) for v in png[0::3])
            print(f"{nombre:14} sin color: el PNG va de {niveles[len(niveles) // 100]:.2f} a {niveles[-len(niveles) // 100]:.2f} en lineal "
                  f"(del 1 % más oscuro al 1 % más claro), media {sum(niveles) / len(niveles):.2f}")
            continue
        fila = [Textura(nombre, carpeta=carpeta).media()] + [Textura(nombre, l, carpeta).media() for l in luces]
        print(f"{nombre:14} " + " ".join(f"{'(%d, %d, %d)' % c:>15}" for c in fila) + f"   ({luz})")


# ---------- Vistas de control ----------
# Cámara de la pintura (SumergidaReview y §1 del plano): mira al norte en horizontal, focal 5000 px, horizonte
# en la fila −1500, a 38,1 m de altura y en z = −92,48. En la fila py un metro son (py + 1500) / 38,1 px.
CAM_F, CAM_ALTURA, CAM_Z, CAM_HORIZONTE = 5000.0, 38.1, -92.48, 1500.0
FONDO, TINTA = "#10181a", "#dce8e4"


def suelo_de_pixel(px, py, alto=0.0):
    """Punto (x, z) del plano horizontal de altura `alto` que se ve en el píxel (px, py) del concepto."""
    d = CAM_F * (CAM_ALTURA - alto) / (py + CAM_HORIZONTE)
    return (px - 768.0) * d / CAM_F, d + CAM_Z


def pixel_de_suelo(x, z, alto=0.0):
    d = z - CAM_Z
    return 768.0 + x * CAM_F / d, CAM_F * (CAM_ALTURA - alto) / d - CAM_HORIZONTE


def px_por_metro(py):
    """Escala de la pintura (px por metro) en lo que apoya a ras de agua en la fila py."""
    return (py + CAM_HORIZONTE) / CAM_ALTURA


def dentro_de(contorno):
    """Función (x, z) → si el punto cae dentro del polígono `contorno` [(x, z), ...]."""
    def dentro(x, z):
        cruza = False
        for k in range(len(contorno)):
            (x0, z0), (x1, z1) = contorno[k], contorno[(k + 1) % len(contorno)]
            if (z0 > z) != (z1 > z) and x < x0 + (z - z0) * (x1 - x0) / (z1 - z0):
                cruza = not cruza
        return cruza
    return dentro


class Textura:
    """Una textura generada tal como se verá en el juego: el PNG (albedo) por la luz que le toca (la de su
    fila de MATERIALES, otra de LUZ por su nombre, o tres factores en lineal). Las de grano sin color se
    enseñan con el color de MUESTRA_NEUTRA (o con el que se pida)."""

    def __init__(self, nombre, luz=None, carpeta=SALIDA, color=None):
        _, self.metros, propia, _ = MATERIALES[nombre]
        self.n, _, self.albedo = leer_rgb(os.path.join(carpeta, nombre + ".png"))
        if propia == "neutra":
            color = color or MUESTRA_NEUTRA[nombre]
            factores = [lineal(c / 255) / NIVEL_NEUTRO for c in color]
        else:
            factores = LUZ[luz or propia] if isinstance(luz or propia, str) else luz
        tablas = [bytes(min(255, int(255 * gamma(lineal(v / 255) * l) + 0.5)) for v in range(256)) for l in factores]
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
        """Color medio como se ve de lejos: la media se hace en lineal, como al reducirse la textura."""
        a_lineal = [lineal(v / 255) for v in range(256)]
        return tuple(round(255 * gamma(sum(a_lineal[v] for v in self.datos[c::3]) / (self.n * self.n))) for c in range(3))


def pegar(recorte, punto, muestras=4):
    """Recorte del concepto con una textura pegada encima: `punto(px, py)` da el color de la textura en ese
    punto de la pintura, o None donde se deja la pintura. Devuelve (ancho, alto, original, pegado)."""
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


def en_suelo(textura, dentro, alto=0.0):
    """Para `pegar`: la textura tendida a la altura `alto` donde `dentro(x, z)` lo permite."""
    def punto(px, py):
        x, z = suelo_de_pixel(px, py, alto)
        return textura.color(x, z) if dentro(x, z) else None
    return punto


def en_muro(textura, zona, px_m):
    """Para `pegar`: la textura de frente en el rectángulo `zona` (x, y, ancho, alto) de la pintura."""
    x0, y0, w, h = zona
    return lambda px, py: textura.color((px - x0) / px_m, -(py - y0) / px_m) if 0 <= px - x0 < w and 0 <= py - y0 < h else None


def planta(textura, x0, x1, z0, z1, px_m, alto=0.0, concepto=None):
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
                    c = textura.color(x0 + (i + si) / px_m, z1 - (j + sj) / px_m)
                    r, g, b = r + c[0], g + c[1], b + c[2]
            tex[o], tex[o + 1], tex[o + 2] = r // 4, g // 4, b // 4
    return w, h, bytes(orto), bytes(tex)


def retal(textura, ancho_m, alto_m, px_m, muestras=4):
    """Un trozo de la textura visto de frente a `px_m` px por metro (la escala de la pintura en esa zona)."""
    w, h = round(ancho_m * px_m), round(alto_m * px_m)
    datos = bytearray(w * h * 3)
    total = muestras * muestras
    for j in range(h):
        for i in range(w):
            r = g = b = 0
            for sj in range(muestras):
                for si in range(muestras):
                    c = textura.color((i + (si + 0.5) / muestras) / px_m, -(j + (sj + 0.5) / muestras) / px_m)
                    r, g, b = r + c[0], g + c[1], b + c[2]
            o = (j * w + i) * 3
            datos[o], datos[o + 1], datos[o + 2] = r // total, g // total, b // total
    return w, h, bytes(datos)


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
    print("  " + ruta)


def hoja_de_contacto(ruta, carpeta):
    """Todas las texturas: arriba como se verán con su luz (las de grano, con el color de un material) y
    debajo el albedo que se guarda en el PNG."""
    columnas = (len(MATERIALES) + 1) // 2
    with tempfile.TemporaryDirectory() as tmp:
        orden = ["magick", "montage"]
        for albedo in (False, True):
            for nombre, (_, metros, luz, _) in MATERIALES.items():
                t = Textura(nombre, carpeta=carpeta)
                archivo = os.path.join(tmp, f"{nombre}{'-albedo' if albedo else ''}.png")
                subprocess.run(["magick", "-size", f"{t.n}x{t.n}", "-depth", "8", "rgb:-", "-resize", "300x300", archivo],
                               input=t.albedo if albedo else t.datos, check=True)
                orden += ["-label", f"{nombre} (PNG)" if albedo else f"{nombre} · {t.n} px · {metros} m · {luz}", archivo]
            orden += ["-label", "", "null:"] * (2 * columnas - len(MATERIALES))
        subprocess.run(orden + ["-tile", f"{columnas}x4", "-geometry", "300x300+5+5", "-background", FONDO, "-fill", TINTA,
                                "-pointsize", "14", ruta], check=True)
    print("  " + ruta)


# Contorno del muelle y eje de la pasarela del oeste (§2 del plano), en metros del mundo.
MUELLE = [(-6.8, -12.1), (-2.9, -11.3), (-0.1, -11.3), (0.3, -14.1), (-1.0, -17.8), (-3.5, -16.5), (-6.3, -14.7), (-7.6, -13.5)]
MUELLE_ALTO = 0.78
PASARELA_OESTE = [(-14.9, -3.4), (-12.5, -5.7), (-10.5, -7.7), (-8.6, -9.8)]
PASARELA_ALTO, PASARELA_ANCHO = 0.6, 2.0


def tablas_en_pasarela(textura, eje, ancho, desde, hasta, alto):
    """Para `pegar`: una pasarela como la monta el constructor (BuildSumergidaWoodwork), con una tabla
    atravesada cada 25 cm de 0,23 m de ancho; cada tabla enseña la misma franja de la textura, con la veta a
    lo largo de la tabla. Solo entre los metros `desde` y `hasta` del eje; lo demás queda como la pintura."""
    tramos, s0 = [], 0.0
    for (ax, az), (bx, bz) in zip(eje, eje[1:]):
        largo = math.hypot(bx - ax, bz - az)
        tramos.append((ax, az, (bx - ax) / largo, (bz - az) / largo, largo, s0))
        s0 += largo
    hueco = (71, 56, 48)       # las rendijas entre tablas de la pintura

    def punto(px, py):
        x, z = suelo_de_pixel(px, py, alto)
        for ax, az, tx, tz, largo, inicio in tramos:
            a = (x - ax) * tx + (z - az) * tz
            if not 0.0 <= a < largo:
                continue
            s, lado = inicio + a, (x - ax) * -tz + (z - az) * tx
            if not (desde <= s < hasta and abs(lado) < ancho / 2 + 0.05):
                return None
            tabla = math.floor(s / 0.25)
            v = s - (tabla + 0.5) * 0.25
            # Cada tabla, corrida unos centímetros a lo largo, como las pone el constructor.
            corrida = (azar(tabla, 77) - 0.5) * 0.1
            if abs(v) > 0.115 or abs(lado - corrida) > ancho / 2 + 0.04:
                return hueco
            return textura.color(lado - corrida, v)
        return None
    return punto


def vistas_de_control(solo=None, carpeta=SALIDA, destino=VISTAS):
    """Hoja de contacto y, para cada textura, la pintura al lado de la textura a su escala y con su luz. Las
    principales, pegadas en su sitio con la cámara del concepto (y el suelo, también en planta); las demás,
    un retal junto al recorte."""
    os.makedirs(destino, exist_ok=True)
    quiere = lambda nombre: not solo or nombre in solo
    if not solo:
        hoja_de_contacto(os.path.join(destino, "hoja-de-contacto.png"), carpeta)
    concepto = leer_rgb(CONCEPTO)
    ruta = lambda nombre: os.path.join(destino, f"comparacion-{nombre.lower().replace(' ', '-')}.png")
    recorte = lambda zona: (zona[2], zona[3], leer_rgb(CONCEPTO, zona)[2])
    if quiere("Adoquin"):
        t = Textura("Adoquin", carpeta=carpeta)
        muelle = dentro_de(MUELLE)
        # Mitad este del muelle, hasta donde empiezan los sillares del borde: al oeste queda la pintura.
        zona = lambda x, z: -3.25 < x and z > -15.0 and muelle(x, z)
        w, h, a, b = pegar((380, 790, 400, 150), en_suelo(t, zona, MUELLE_ALTO))
        pw, ph, c, d = planta(t, -6.4, -0.4, -15.2, -11.6, 64, MUELLE_ALTO, concepto)
        montar(ruta("Adoquin"), [(w, h, a, 2), (w, h, b, 2)], "Adoquín (al sol): pintura | la textura pegada en la mitad este del muelle")
        montar(ruta("Adoquin").replace(".png", "-planta.png"), [(pw, ph, c, 2), (pw, ph, d, 2)],
               "Adoquín en planta, a 64 px/m: pintura | textura")
    if quiere("Sillar"):
        # El frente de la torre (girada −8°) recibe algo de sol; el de la compuerta (+30°) está en sombra; el
        # muro del muelle que mira a la cámara, casi en sombra.
        torre, sombra = Textura("Sillar", luz_de_muro(-8), carpeta), Textura("Sillar", carpeta=carpeta)
        muelle = Textura("Sillar", luz_de_muro(0), carpeta)
        w, h, a, b = pegar((690, 205, 140, 110), en_muro(torre, (727, 230, 29, 68), px_por_metro(303)))
        w2, h2, a2, b2 = pegar((1180, 400, 160, 140), en_muro(sombra, (1258, 436, 36, 66), px_por_metro(600)))
        w3, h3, a3, b3 = pegar((560, 930, 200, 94), en_muro(muelle, (655, 962, 46, 40), px_por_metro(980)))
        montar(ruta("Sillar"), [(w, h, a, 4), (w, h, b, 4), (w2, h2, a2, 3), (w2, h2, b2, 3)],
               "Sillar: torre, pintura | pegada a la izquierda de la puerta (a media luz) · compuerta, pintura | pegada junto al arco (en sombra)")
        montar(ruta("Sillar").replace(".png", "-muelle.png"), [(w3, h3, a3, 4), (w3, h3, b3, 4)],
               "Sillar: muro del muelle que mira a la cámara, pintura | pegada (casi en sombra)")
    if quiere("Yeso"):
        # Casa central (girada +40°): frente en sombra y hastial derecho al sol. Relojero (−8°): frente a media luz.
        sombra, sol = Textura("Yeso", carpeta=carpeta), Textura("Yeso", luz_de_muro(40, "derecha"), carpeta)
        media = Textura("Yeso", luz_de_muro(-8), carpeta)
        escala = px_por_metro(445)
        frente, hastial = en_muro(sombra, (627, 400, 15, 27), escala), en_muro(sol, (662, 440, 7, 11), escala)
        w, h, a, b = pegar((600, 385, 90, 80), lambda px, py: frente(px, py) or hastial(px, py))
        w2, h2, a2, b2 = pegar((1040, 180, 110, 80), en_muro(media, (1053, 236, 21, 17), px_por_metro(290)))
        rw, rh, r1 = retal(sombra, 1.6, 1.5, escala)
        _, _, r2 = retal(sol, 1.6, 1.5, escala)
        montar(ruta("Yeso"), [(w, h, a, 5), (w, h, b, 5), (w2, h2, a2, 4), (w2, h2, b2, 4), (rw, rh, r1, 4), (rw, rh, r2, 4)],
               "Yeso: casa central, pintura | pegada en un paño del frente (sombra) y en el hastial (sol) · relojero, pintura | "
               "pegada junto a la rueda (media luz) · 1,6 × 1,5 m en sombra | al sol")
    if quiere("Madera vieja"):
        t = Textura("Madera vieja", carpeta=carpeta)
        w, h, a, b = pegar((0, 630, 330, 220), tablas_en_pasarela(t, PASARELA_OESTE, PASARELA_ANCHO, 3.2, 7.6, PASARELA_ALTO))
        escala = px_por_metro(720)
        rw, rh, r = retal(t, 2.0, 1.0, escala)
        montar(ruta("Madera vieja"), [(w, h, a, 3), (w, h, b, 3), (rw, rh, r, 3)],
               "Madera vieja (al sol): pintura | un tramo de pasarela montado como en el juego (una tabla cada 25 cm) | la textura, 2 × 1 m")
    if quiere("Risco"):
        # Como dos caras de un pilar de roca: la de la izquierda en sombra y la de la derecha, que mira al sol.
        sombra, sol = Textura("Risco", carpeta=carpeta), Textura("Risco", luz_de_cara(HACIA_EL_SOL[0]), carpeta)

        def dos_caras(zona, escala):
            izquierda, derecha = en_muro(sombra, zona, escala), en_muro(sol, zona, escala)
            return lambda px, py: (izquierda if px < zona[0] + zona[2] / 2 else derecha)(px, py)

        w, h, a, b = pegar((500, 0, 200, 120), dos_caras((590, 8, 76, 100), px_por_metro(140)))
        w2, h2, a2, b2 = pegar((1210, 60, 190, 200), dos_caras((1290, 150, 90, 100), px_por_metro(330)))
        montar(ruta("Risco"), [(w, h, a, 3), (w, h, b, 3), (w2, h2, a2, 3), (w2, h2, b2, 3)],
               "Risco: norte, pintura | pegada, mitad izquierda en sombra y mitad derecha al sol · este, pintura | pegada igual")
    # Las demás: recorte de la pintura y un retal de la textura a la misma escala.
    otras = (
        ("Sillar claro", (1240, 400, 120, 90), 4, None, 2.0, 1.5, "dovelas de la compuerta"),
        ("Madera oscura", (600, 385, 90, 80), 5, None, 1.6, 1.4, "vigas de la casa central"),
        ("Teja", (600, 330, 120, 90), 4, None, 2.0, 1.5, "tejado de la casa central (con el color de «TejaRoja»)"),
        ("Musgo aldea", (110, 935, 110, 50), 4, None, 2.0, 0.9, "musgo de la roca del suroeste"),
        ("Tierra huerto", (330, 262, 100, 50), 5, None, 1.8, 0.9, "huerto del refugio"),
        ("Lona", (820, 700, 150, 90), 4, None, 2.4, 1.4, "toldo del puesto (con el color de «LonaCrema»)"),
    )
    for nombre, zona, zoom, luz, ancho, alto, sitio in otras:
        if quiere(nombre):
            t = Textura(nombre, luz, carpeta)
            rw, rh, r = retal(t, ancho, alto, px_por_metro(zona[1] + zona[3] / 2))
            montar(ruta(nombre), [(*recorte(zona), zoom), (rw, rh, r, zoom)],
                   f"{nombre} ({MATERIALES[nombre][2]}): {sitio} | la textura a la misma escala, {ancho} × {alto} m")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--solo", help="materiales separados por comas")
    parser.add_argument("--salida", default=SALIDA, help="carpeta de los PNG (por defecto, la del proyecto)")
    parser.add_argument("--vista", help="carpeta para el color tal como se verá en pantalla (sin dividir por la luz)")
    parser.add_argument("--procesos", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--muestras", action="store_true", help="vuelve a medir los colores del concepto")
    parser.add_argument("--vistas", action="store_true", help="hoja de contacto y comparaciones con el concepto")
    parser.add_argument("--destino-vistas", default=VISTAS, help="carpeta de las vistas de control")
    parser.add_argument("--colores", action="store_true", help="color medio que dará cada textura según la luz de la cara")
    args = parser.parse_args()
    if args.muestras:
        muestras()
        return
    if args.colores:
        colores(args.salida)
        return
    nombres = [s.strip() for s in args.solo.split(",")] if args.solo else list(MATERIALES)
    if args.vistas:
        vistas_de_control(nombres if args.solo else None, args.salida, args.destino_vistas)
        return
    os.makedirs(args.salida, exist_ok=True)
    if args.vista:
        os.makedirs(args.vista, exist_ok=True)
    print("luz al sol    (%.3f, %.3f, %.3f)\nluz en sombra (%.3f, %.3f, %.3f)" % (*LUZ["sol"], *LUZ["sombra"]))
    # Las grandes primero, para repartir mejor el trabajo.
    nombres.sort(key=lambda k: -MATERIALES[k][0])
    with ProcessPoolExecutor(max_workers=args.procesos) as pool:
        for nombre, n, metros, luz, visto, nivel, saturados in pool.map(
                generar, nombres, [args.salida] * len(nombres), [args.vista] * len(nombres)):
            aviso = f"  ({saturados} tonos recortados por la luz)" if saturados else ""
            print(f"{nombre:14} {n:4} px  {metros} m  {n / metros:5.1f} px/m  luz {luz:7} color medio visto ({visto[0]:3}, "
                  f"{visto[1]:3}, {visto[2]:3})  nivel medio del PNG en lineal {nivel:.3f}{aviso}", flush=True)


if __name__ == "__main__":
    main()
