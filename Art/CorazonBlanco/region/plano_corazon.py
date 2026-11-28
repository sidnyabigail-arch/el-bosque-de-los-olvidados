#!/usr/bin/env python3
"""Plano del Corazón Blanco: la cámara de la pintura, el inventario de lo pintado y las cifras del plano.

    python3 Art/CorazonBlanco/region/plano_corazon.py              # tablas del plano (Markdown)
    python3 Art/CorazonBlanco/region/plano_corazon.py px 775 504 0  # píxel (px, py) a la altura h → mundo
    python3 Art/CorazonBlanco/region/plano_corazon.py mundo 0 0 0   # punto del mundo (x, y, z) → píxel

Es la fuente de las cifras de `PLANO-CORAZON-BLANCO.md`: si cambia un número aquí, se cambia allí el mismo día.
Lo importa `comprobacion_camara.py` (Blender) para dibujar los hitos con la cámara de la pintura, y lo puede leer
el constructor de Unity mientras se afina (como el `SITIO` de la aldea); al cerrar, las cifras se copian al código.

Convenio (el de las regiones): metros, ejes de Unity, x = derecha de la pantalla, y = arriba, z = fondo. y = 0 es
el suelo de la arena; el origen, el centro del anillo a esa altura. Fuera del anillo el suelo está a -0,40.
"""
import math
import sys

# --- Cámara de la pintura (07-corazon-blanco-v2.png, 1536 x 1024). La midió ajusta_camara.py con siete círculos
# (medidas-camara.json, error < 3,4 %) y el gato (0,85 m). Escala jugable 1,6. ALTURA es sobre el suelo de la
# arena: el gato pintado pisa el suelo de fuera (-0,40), y su cámara literal da 33,39 · 1,6 = 53,43 m sobre él.
F, H0, ALTURA = 5899.0, -1666.0, 53.03
ANCHO, ALTO, CX = 1536, 1024, 768.0
CAM_X, CAM_Z = -0.17, -144.16
SUELO_FUERA = -0.40           # el antepatio, los caminos, los refugios y el claro que rodea el anillo


def distancia(py, h=0.0):
    """Metros al norte de la cámara de un punto a la altura h pintado en la fila py."""
    return F * (ALTURA - h) / (py - H0)


def mundo(px, py, h=0.0):
    """(x, z) del punto a la altura h que la pintura dibuja en (px, py)."""
    d = distancia(py, h)
    return CAM_X + (px - CX) * d / F, CAM_Z + d


def pixel(x, y, z):
    """Píxel de la pintura en el que cae el punto (x, y, z) del mundo."""
    d = z - CAM_Z
    return CX + (x - CAM_X) * F / d, H0 + F * (ALTURA - y) / d


def metros(npx, py, h=0.0):
    """Lo que miden npx píxeles (de ancho o de alto) de algo cuyo pie está en la fila py a la altura h."""
    return npx * distancia(py, h) / F


def brujula(x, z):
    """Rumbo desde el centro del anillo: 0 = norte (fondo), 90 = este (derecha), 180 = sur (cámara)."""
    return math.degrees(math.atan2(x, z)) % 360.0


def polar(rumbo, r, centro=(0.0, 0.0)):
    a = math.radians(rumbo)
    return centro[0] + r * math.sin(a), centro[1] + r * math.cos(a)


def giro_hacia(desde, hacia):
    """Giro de Unity (grados, sobre y) que pone el frente de una pieza (-z) mirando de `desde` hacia `hacia`."""
    dx, dz = hacia[0] - desde[0], hacia[1] - desde[1]
    return math.degrees(math.atan2(-dx, -dz))


def giro_tangente(rumbo):
    """Giro de un tramo del anillo: su largo (x local) sigue la tangente y su cara de fuera (-z local) mira afuera.
    En el rumbo 180 (el muro del sur) es 0; en el 90 (el este), -90."""
    return (rumbo % 360.0) - 180.0


# --- El anillo -------------------------------------------------------------------------------------------------
# Elipse del borde de fuera de la albardilla ajustada a nueve puntos: centro (775, 500), semiejes 417 x 149 px.
# Con la cámara: centro del círculo a 144,16 m (fila 504 en el suelo de la arena); radio 9,92 m por el alto y 10,19
# por el ancho de la elipse; se toma 10,05.
ANILLO_R_FUERA = 10.05
ANILLO_GRUESO = 0.55
ANILLO_R_DENTRO = ANILLO_R_FUERA - ANILLO_GRUESO       # 9,50: borde de lo pisable
ANILLO_R_EJE = ANILLO_R_FUERA - ANILLO_GRUESO / 2      # 9,78: eje de los tramos
PRETIL_ALTO = 0.35            # albardilla sobre el suelo de la arena; por fuera la cara mide 0,75 hasta -0,40
# El muro acaba contra las raíces del árbol en los rumbos 336 y 26 (columnas 620 y 945 de la pintura).
MURO_FIN_OESTE, MURO_FIN_ESTE = 336.0, 26.0
# Abertura de la entrada, oculta tras la copa del arco: de la columna 650 a la 835 a la altura de la albardilla.
ENTRADA_RUMBOS = (170.0, 196.0)   # de P05 a P06

# Pilares con farol del pretil (Pilar_Anillo + Farol_Grande). Medidos con la pieza sobre la pintura (2026-11-24): el
# pie de cada farol pintado, leído en ampliaciones ×6 con rejilla, y el rumbo en el que el pie del farol de un pilar
# puesto en el eje del muro (r 9,78) cae sobre él. El pilar pintado apenas asoma de la albardilla: su cara de arriba
# (el pie del farol) está a PILAR_ALTO; con 0,62 los de delante y los del fondo no casaban.
PILAR_ALTO = 0.40
PILARES = [  # (nombre, px, py del pie del farol pintado, rumbo adoptado)
    ("P01", 1018, 383, 40.0), ("P03", 1176, 506, 97.0), ("P04", 1088, 597, 132.0), ("P05", 850, 631, 170.0),
    ("P06", None, None, 196.0), ("P07", 515, 609, 218.0), ("P08", 372, 505, 263.0), ("P10", 541, 378, 322.0),
    ("P11", 594, 363, 332.0),
]
# Postes con farol exentos, DENTRO del anillo (los que el plano llamaba P02 y P09: no están en el muro). Pie medido en
# el suelo de la arena y cabeza (pie del farol) a POSTE_EXENTO_ALTO; llevan Poste_Farol_Bajo + Farol_Grande.
POSTE_EXENTO_ALTO = 0.83
POSTES_EXENTOS = [  # (nombre, px, py del pie del poste, px, py del pie del farol)
    ("P02", 1147, 505, 1147, 471), ("P09", 400, 506, 400, 472),
]


def resto_pilar(px, py, rumbo, h=PILAR_ALTO, r=None):
    """Píxeles (dx, dy) que separan el pie del farol de un pilar en el eje (rumbo, r) del farol pintado (px, py)."""
    x, z = polar(rumbo, ANILLO_R_EJE if r is None else r)
    qx, qy = pixel(x, h, z)
    return qx - px, qy - py

# Tramos de muro: arcos libres entre pilares, nichos, entrada y árbol (rumbos de pilar a pilar; los nichos ocupan
# su ancho). El constructor los llena con Muro_Tramo_A/B/C (2,0 / 1,5 / 1,0 m de cuerda) y remata con Muro_Remate.
NICHOS_RUMBOS = {"NO": (285.5, 289.7), "NE": (68.5, 75.5), "S": (146.0, 162.0)}  # NO y NE: donde el nicho cruza el pretil (2026-11-24)


def arcos_de_muro():
    cortes = sorted([MURO_FIN_ESTE, MURO_FIN_OESTE] + [p[3] for p in PILARES] + [a for r in NICHOS_RUMBOS.values() for a in r]
                    + list(ENTRADA_RUMBOS))
    arcos = []
    for a, b in zip(cortes, cortes[1:]):
        medio = (a + b) / 2
        if any(r0 <= medio <= r1 for r0, r1 in NICHOS_RUMBOS.values()) or ENTRADA_RUMBOS[0] <= medio <= ENTRADA_RUMBOS[1]:
            continue
        if b <= MURO_FIN_ESTE or a >= MURO_FIN_OESTE:
            continue
        cuerda = 2 * ANILLO_R_EJE * math.sin(math.radians(b - a) / 2)
        arcos.append((a, b, cuerda))
    return arcos


# --- El sello: gradas concéntricas que retroceden hacia el árbol (los frentes casan con los pintados) -------------
SELLO = [  # (nombre, centro x, centro z, radio, altura de la cara de arriba)
    ("Grada 1", 0.00, 0.60, 3.30, 0.20),
    ("Grada 2", 0.05, 1.00, 2.75, 0.40),
    ("Grada 3", 0.10, 1.40, 2.20, 0.60),
    ("Disco del sello", 0.15, 1.73, 1.58, 0.80),
]

# --- Zonas seguras: borde de arriba del disco a 0,12 ------------------------------------------------------------
ZONAS = [("Zona segura NO", 605, 410, 58), ("Zona segura NE", 968, 412, 52),
         ("Zona segura SO", 490, 554, 48), ("Zona segura SE", 1062, 554, 54)]
ZONA_ALTO = 0.12            # pintado ~0,15; 0,12 es el peldaño más alto que sube el gato

# --- Nichos de los soportes: píxel del pie de la escalera (centro) y giro medido en la arista de los peldaños ----
NICHOS = [("Nicho NO (soporte 1)", 485, 487, 0.0, -27.0), ("Nicho NE (soporte 2)", 1082, 485, 0.0, 27.0),
          ("Nicho S (soporte 3)", 952, 672, SUELO_FUERA, 0.0)]
NICHO_ANCHO, NICHO_FONDO, NICHO_ESCALERA = 2.2, 2.0, 0.6


def origen_nicho(px, py, h, giro):
    """Centro de la planta del cuerpo del nicho: 0,6 m de escalera y 1,0 m de medio cuerpo detrás del pie."""
    x, z = mundo(px, py, h)
    atras = (math.sin(math.radians(giro)), math.cos(math.radians(giro)))
    return x + atras[0] * (NICHO_ESCALERA + NICHO_FONDO / 2), z + atras[1] * (NICHO_ESCALERA + NICHO_FONDO / 2)


# Sitios adoptados (2026-11-24), medidos superponiendo el kit «sello» a la pintura con pieza_en_pintura.sh. El origen
# de A y C es el de origen_nicho(); el de B se corrió de x = 8,30 a 8,10 porque su arco, su vano y su cristal caían
# 8 px a la derecha de los pintados. La escalera del kit tiene 0,46 de fondo, no 0,6: su pie queda 1,46 delante del
# origen. Coordenadas locales del nicho (frente hacia -z) para el cristal y la boca del conducto.
NICHO_ESCALERA_KIT = 0.46
NICHOS_KIT = {
    # nombre: origen (x, cota, z), giro, piedra hasta, con raíces y flores, luz, ancho del arco, vano hasta,
    #         cristal (x, y, z), boca del conducto (x, y, z), hacia dónde mira la boca (x, z)
    "Nicho NO (soporte 1)": dict(o=(-7.87, 0.0, 2.56), giro=-27.0, piedra=2.57, total=2.82, luz=1.26, arco=2.02, vano=2.13,
                                 cristal=(0.0, 0.56, -0.84), boca=(1.10, 0.22, -0.68), hacia=(1.0, 0.0)),
    "Nicho NE (soporte 2)": dict(o=(8.10, 0.0, 2.70), giro=27.0, piedra=2.58, total=2.84, luz=1.22, arco=1.90, vano=2.18,
                                 cristal=(0.0, 0.56, -0.84), boca=(-1.10, 0.22, -0.68), hacia=(-1.0, 0.0)),
    "Nicho S (soporte 3)": dict(o=(4.03, SUELO_FUERA, -7.75), giro=0.0, piedra=2.28, total=2.55, luz=1.00, arco=1.68, vano=1.88,
                                cristal=(0.0, 0.36, 0.0), boca=(-0.80, 0.60, 1.00), hacia=(0.0, 1.0)),
}


def local_a_mundo(o, giro, x, z):
    """(x, z) local de una pieza con origen o y giro (grados de Unity) → (x, z) del mundo."""
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    return o[0] + x * c + z * s, o[2] - x * s + z * c


def boca_nicho(n, fuera=0.4):
    """Boca del conducto de un nicho en el mundo y un punto `fuera` m por delante de ella (por donde llega el haz)."""
    d = NICHOS_KIT[n]
    bx, by, bz = d["boca"]
    b = local_a_mundo(d["o"], d["giro"], bx, bz)
    f = local_a_mundo(d["o"], d["giro"], bx + d["hacia"][0] * fuera, bz + d["hacia"][1] * fuera)
    return f, b


# --- Caminos y conductos (píxeles a su altura) -------------------------------------------------------------------
CAMINOS = {
    "Camino de entrada (eje)": ([(790, 1024), (772, 950), (760, 880), (757, 800), (755, 720), (752, 655)], SUELO_FUERA,
                                [75, 100, 110, 90, 70, 70]),
    # Medido otra vez el 2026-11-25 (rejilla de 10 px, los dos bordes en cada fila): la S del sendero del este.
    "Sendero del este, tramo alto": ([(1204, 467), (1213, 480), (1228, 500), (1240, 520), (1247, 540), (1246, 560), (1239, 575),
                                      (1224, 590), (1209, 605), (1194, 620), (1187, 640), (1189, 660), (1201, 680), (1215, 700),
                                      (1230, 720), (1248, 740), (1262, 756)], 0.08,
                                     [41, 40, 44, 43, 35, 37, 44, 52, 52, 52, 56, 56, 58, 48, 48, 48, 60]),
    "Sendero del este, tramo bajo": ([(1240, 838), (1205, 853), (1160, 866), (1100, 880), (1020, 895), (930, 908),
                                      (850, 915)], SUELO_FUERA, [60, 62, 64, 64, 62, 60, 60]),
}
CONDUCTOS = {
    "Conducto NO": [(700, 428), (655, 445), (610, 458), (565, 470), (528, 472)],
    "Conducto NE": [(870, 432), (925, 448), (985, 462), (1040, 468), (1062, 470)],
    "Conducto S": [(855, 438), (890, 470), (908, 498), (900, 532), (885, 556), (868, 570), (884, 590)],
}
CONDUCTO_ALTO = 0.20
# Cada conducto acaba en la boca de su nicho (NICHOS_KIT): a los puntos pintados se añaden, en el mundo, uno por
# delante de la boca y la boca misma, para que el haz llegue de frente y no rozando la jamba.
CONDUCTO_NICHO = {"Conducto NO": "Nicho NO (soporte 1)", "Conducto NE": "Nicho NE (soporte 2)", "Conducto S": "Nicho S (soporte 3)"}

# --- El arroyo del oeste: puntos del cauce con la cota del agua. La pintura no da cotas: se reparten 1,25 m de caída
# entre las cinco cascadas pintadas, de 0,25 m cada una (decisión del coordinador del 2026-11-25: la pintura enseña saltos
# cortos y orillas bajas; la primera versión ponía 0,5 m y salía un cañón). El píxel manda: con la cota nueva cada punto cae
# 0,7–2,8 m más al sur que con la vieja. Entre las filas 700 y 824 el cauce va 30–45 px a la izquierda del pintado, para
# que pase al pie del murete del campanario de Nara, sobre las peñas, como se ve en la pintura --------------------------------------------
ARROYO = [(205, 402, -0.40), (220, 418, -0.40), (222, 440, -0.65), (262, 468, -0.65), (310, 478, -0.65),
          (318, 500, -0.90), (300, 560, -0.90), (232, 700, -0.90), (210, 750, -0.90), (222, 785, -1.15),
          (300, 824, -1.15), (410, 845, -1.15), (405, 862, -1.15), (408, 885, -1.40), (440, 905, -1.40),
          (465, 915, -1.40), (468, 940, -1.65), (530, 962, -1.65), (610, 1000, -1.65), (650, 1024, -1.65)]

# --- Inventario de lo pintado -------------------------------------------------------------------------------------
# (número, elemento, px, py, h del punto de apoyo, ancho px, alto px, giro, recorte en referencia/, qué es)
INVENTARIO = [
    ("E01", "Anillo: muro y pretil", 775, 504, 0.0, 834, 30, None, "det-muro-anillo",
     "Pretil de sillares lila grisáceos con musgo; albardilla a 0,35 sobre la arena, cara de fuera de 0,75"),
    ("E02", "Abertura de la entrada del anillo", 742, 641, PRETIL_ALTO, 185, 0, 0.0, "det-arco-raices",
     "Oculta tras la copa del arco; se deduce del camino que sigue hasta el anillo"),
    ("E03", "Pilares con farol del pretil (11)", 515, 618, 0.6, 26, 46, None, "det-pilar-farol",
     "Pilar de sillar que sobresale 0,25 de la albardilla, con farol encima"),
    ("E04", "Suelo de la arena (adoquín lila en hiladas)", 775, 560, 0.0, 760, 0, None, "det-pavimento",
     "Adoquín rectangular, juntas de musgo y motas doradas"),
    ("E05", "Juntas de raíz del pavimento (6 sectores)", 757, 600, 0.05, 0, 0, None, "det-juntas-raiz",
     "Raíces claras tendidas sobre el adoquín que lo parten en sectores"),
    ("E06", "Sello: disco y tres gradas", 781, 446, 0.8, 128, 33, 0.0, "det-sello",
     "Disco de 3,2 m con aro de sillares y glifo; gradas de 0,20 que retroceden hacia el árbol"),
    ("E07", "Glifo del sello (nudo dorado encendido)", 781, 446, 0.8, 84, 22, 0.0, "det-sello-disco",
     "Nudo de cuatro lazos dorado y luminoso, embutido en el disco"),
    ("E08", "Raíces sobre las gradas", 760, 520, 0.4, 300, 70, None, "det-sello",
     "Raíces claras que trepan por los peldaños desde detrás y se abren en raicillas"),
    ("E09", "Zona segura NO", 605, 410, ZONA_ALTO, 58, 21, 0.0, "det-med-zona-no",
     "Disco bajo de piedra con glifo dorado y cuatro faroles en las diagonales"),
    ("E10", "Zona segura NE", 968, 412, ZONA_ALTO, 52, 19, 0.0, "det-med-zona-ne", "Igual que E09"),
    ("E11", "Zona segura SO", 490, 554, ZONA_ALTO, 48, 18, 0.0, "det-med-zona-so", "Igual que E09"),
    ("E12", "Zona segura SE", 1062, 554, ZONA_ALTO, 54, 20, 0.0, "det-zona-segura", "Igual que E09"),
    ("E13", "Faroles de las zonas seguras (16)", 1035, 582, ZONA_ALTO, 13, 25, 0.0, "det-farol-zona",
     "Farol cuadrado de bronce oscuro con tejadillo y peana de piedra"),
    ("E14", "Nicho NO con el soporte 1", 485, 487, 0.0, 83, 116, -27.0, "det-nicho-oeste",
     "Arco de sillares envuelto en raíces y flores blancas, cristal encendido, tres peldaños"),
    ("E15", "Nicho NE con el soporte 2", 1082, 485, 0.0, 75, 113, 27.0, "det-nicho-este",
     "Igual, con un rombo calado sobre el cristal"),
    ("E16", "Nicho S con el soporte 3", 952, 672, SUELO_FUERA, 77, 110, 0.0, "det-nicho-sur",
     "Igual, con remate en lis; encajado en el pretil y abierto al antepatio"),
    ("E17", "Cristales de los soportes (3)", 470, 435, 0.6, 32, 40, -27.0, "det-nicho-oeste",
     "Cristal de seis puntas en abanico, ámbar encendido"),
    ("E18", "Conducto NO (raíz morada)", 610, 458, CONDUCTO_ALTO, 180, 25, None, "det-conducto-oeste",
     "Haz de tres raíces moradas brillantes del tronco al nicho NO"),
    ("E19", "Conducto NE (raíz morada)", 985, 462, CONDUCTO_ALTO, 190, 25, None, "det-conducto-este", "Igual, al nicho NE"),
    ("E20", "Conducto S (raíz morada)", 900, 532, CONDUCTO_ALTO, 60, 160, None, "det-conducto-este",
     "Haz grueso en S que baja del manto del Conservador al nicho S"),
    ("E21", "Árbol del Corazón Blanco: tronco", 775, 401, 0.0, 170, 160, 0.0, "det-arbol-tronco",
     "Tronco trenzado de 4,4 m, corteza clara con vetas y motas doradas"),
    ("E22", "Copa del árbol", 768, 401, 0.0, 745, 376, 0.0, "det-arbol",
     "Parasol de 19 m de racimos de flor estrellada blanca con puntas lila, luz dorada por dentro"),
    ("E23", "Hueco del tronco (sitio del Conservador)", 840, 432, 0.3, 70, 95, 0.0, "det-arbol-raices-base",
     "Oquedad oscura entre dos contrafuertes, detrás del Conservador"),
    ("E24", "Grieta de luz del tronco", 760, 330, 1.8, 20, 90, 0.0, "det-arbol-tronco",
     "Hendidura vertical dorada y encendida en el frente del tronco"),
    ("E25", "Raíces de la base y del fondo (sustituyen al muro)", 775, 395, 0.0, 360, 90, 0.0, "det-arbol-raices-base",
     "Contrafuertes trenzados que bajan a la arena y cierran el fondo del anillo"),
    ("E26", "Conservador (personaje, otro encargo)", 815, 440, 0.3, 120, 140, 0.0, "det-conservador",
     "Máscara de madera blanca con astas, manto morado, medallón dorado; unos 3,5 m"),
    ("E27", "Antepatio entre el arco y el anillo", 757, 735, SUELO_FUERA, 420, 0, None, "det-arco-raices",
     "Hierba con flores y losas del camino"),
    ("E28", "Arco de raíces floridas (entrada)", 757, 815, SUELO_FUERA, 360, 200, 0.0, "det-arco-raices",
     "Dos patas de raíces trenzadas que se cruzan arriba, flores blancas, raíces tendidas por el suelo"),
    ("E29", "Postes con farol del arco (2)", 680, 848, SUELO_FUERA, 30, 85, 0.0, "det-poste-farol-arco",
     "Poste de piedra con zócalo y albardilla, farol grande encima"),
    ("E30", "Camino de entrada de losas", 760, 880, SUELO_FUERA, 110, 0, None, "det-camino-losas",
     "Losas irregulares grandes con hierba en las juntas; se ensancha donde está el gato"),
    ("E31", "Gato (sitio de la pintura)", 765, 887, SUELO_FUERA, 30, 65, 0.0, "det-gato", "Referencia de 0,85 m"),
    ("E32", "Refugio de Nara: concha de piedra", 335, 700, SUELO_FUERA, 235, 130, 0.0, "det-refugio-nara",
     "Media cúpula de sillares sobre un murete curvo, abierta al sureste, luz cálida dentro"),
    ("E33", "Bastidor con seis campanas", 335, 702, SUELO_FUERA, 160, 95, 0.0, "det-campanas",
     "Cinco pies de hierro con barra curva y seis campanas de bronce; farolillo en la clave"),
    ("E34", "Pedestal con la campana grande", 385, 718, SUELO_FUERA, 32, 85, 35.0, "det-campana-pedestal",
     "Pedestal de piedra con placas talladas y campana de bronce"),
    ("E35", "Nara (personaje)", 335, 708, SUELO_FUERA, 30, 58, 0.0, "det-nara", "Gata mayor con gafas, abrigo granate y bastón"),
    ("E36", "Hilos dorados de la campana al pretil (efecto)", 470, 650, 1.0, 190, 80, None, "det-hilos-dorados",
     "Tres cintas de luz que van de la campana a los pilares del pretil"),
    ("E37", "Refugio de piedra de los desplazados (este)", 1075, 700, SUELO_FUERA, 120, 82, -10.0, "det-refugio-este",
     "Nicho de sillares con arco, farol colgado, jergón a rayas, fardo de mantas, tinaja"),
    ("E38", "Alfombra roja del refugio", 1060, 707, SUELO_FUERA, 60, 18, -10.0, "det-alfombra", "Alfombra con cenefa"),
    ("E39", "Sendero del este (losas)", 1200, 640, 0.0, 44, 0, None, "det-med-sendero-este",
     "Sendero de losas que baja serpenteando por el este"),
    ("E40", "Escalera del sendero", 1265, 792, -0.16, 65, 55, 9.0, "det-escalera-sendero",
     "Cuatro peldaños de losa entre dados de piedra"),
    ("E41", "Vallas de madera (5 tramos)", 1172, 679, SUELO_FUERA, 45, 40, 60.0, "det-valla",
     "Postes con remate y un travesaño combado"),
    ("E42", "Ruina de arco (este)", 1110, 815, SUELO_FUERA, 110, 85, 10.0, "det-ruina-arco-este",
     "Medio arco de sillares con un pilar, hundido entre matas"),
    ("E43", "Bloques de sillar sueltos (5 grupos)", 905, 940, SUELO_FUERA, 45, 40, 15.0, "det-bloques-sueltos",
     "Cubos de sillar apilados con musgo"),
    ("E44", "Rocas grises (este)", 1265, 660, SUELO_FUERA, 60, 40, 0.0, "det-roca-gris", "Peñas facetadas grises con musgo"),
    ("E45", "Arroyo del oeste y sus pozas", 330, 818, -1.15, 0, 0, None, "det-remanso", "Agua azul con espuma blanca"),
    ("E46", "Cascada 1 (la alta)", 220, 440, -0.65, 35, 35, 0.0, "det-cascada-alta", "Salto de 0,25 m entre peñas"),
    ("E47", "Cascada 2", 318, 500, -0.9, 22, 25, 0.0, "det-cascada-alta", "Salto de 0,25 m"),
    ("E48", "Cascada 3", 256, 785, -1.15, 30, 40, 0.0, "det-cascada-media", "Salto de 0,25 m"),
    ("E49", "Cascada 4", 408, 885, -1.4, 30, 30, 0.0, "det-cascadas-bajas", "Salto de 0,25 m"),
    ("E50", "Cascada 5", 468, 940, -1.65, 30, 30, 0.0, "det-cascadas-bajas", "Salto de 0,25 m"),
    ("E51", "Ruina de arco sobre el arroyo (oeste)", 410, 845, -1.15, 110, 100, 10.0, "det-ruina-arco-oeste",
     "Arco de dovelas grandes sobre el agua, dos pilas desiguales"),
    ("E52", "Rocas con musgo de las orillas", 255, 735, -0.9, 90, 60, 0.0, "det-rocas-musgo", "Peñas lila oscuro con cojín de musgo"),
    ("E53", "Piedras pasaderas y nenúfares", 553, 952, -1.65, 37, 16, 0.0, "det-med-nenufares-b", "Piedras planas con musgo"),
    ("E54", "Barandillas de madera del arroyo (2)", 215, 470, -0.40, 45, 30, 30.0, "det-barandilla-arroyo",
     "Dos postes y un travesaño, como las vallas"),
    ("E55", "Macizos de lavanda", 565, 845, SUELO_FUERA, 25, 35, 0.0, "det-lavanda", "Espigas violetas de 0,6–0,9 m"),
    ("E56", "Margaritas blancas", 850, 870, SUELO_FUERA, 40, 15, 0.0, "det-margaritas", "Flores blancas de corazón naranja"),
    ("E57", "Árboles grandes del bosque (con tronco a la vista)", 130, 690, SUELO_FUERA, 230, 420, 0.0, "det-arbol-bosque-oeste",
     "Tronco pardo retorcido con raíces, copa verde azulada con racimos amarillentos"),
    ("E58", "Fondo de copas del bosque", 768, 120, 0.0, 1536, 300, None, "det-bosque-fondo", "Masa de copas oscuras"),
    ("E59", "Estelas moradas en el bosque (efecto)", 1240, 330, 2.5, 140, 30, None, "det-estelas-moradas",
     "Cintas moradas con puntos de luz que serpentean entre los troncos"),
    ("E60", "Matas y hierba con flores", 520, 870, SUELO_FUERA, 160, 60, None, "det-matas", "Matas verdes, lavanda, margaritas"),
]

# Más sitios de piezas sueltas (para el constructor; px, py, h, giro).
SITIOS_EXTRA = {
    "Poste_Farol_Arco (izquierdo)": (680, 848, SUELO_FUERA, 0.0),
    "Poste_Farol_Arco (derecho)": (833, 850, SUELO_FUERA, 0.0),
    "Bloques 1": (615, 855, SUELO_FUERA, 10.0), "Bloques 2": (895, 862, SUELO_FUERA, -15.0),
    "Bloques 3": (905, 940, SUELO_FUERA, 15.0), "Bloques 4": (1152, 728, SUELO_FUERA, 30.0),
    "Bloques 5": (1092, 760, SUELO_FUERA, 0.0),
    "Barandilla del arroyo 1": (215, 470, -0.40, 30.0), "Barandilla del arroyo 2": (395, 905, -0.95, -15.0),
    "Roca gris 1": (1265, 660, SUELO_FUERA, 0.0), "Roca gris 2": (1240, 600, 0.0, 30.0),
    "Roca gris 3": (1130, 935, SUELO_FUERA, -20.0), "Roca gris 4": (1420, 820, SUELO_FUERA, 10.0),
    "Árbol grande del oeste": (132, 690, SUELO_FUERA, 0.0), "Árbol grande del este": (1429, 881, SUELO_FUERA, 0.0),
    "Árbol del noroeste": (250, 330, 0.0, 0.0), "Árbol del noreste": (1300, 420, 0.0, 40.0),
    "Lavanda 1": (565, 845, SUELO_FUERA, 0.0), "Lavanda 2": (930, 850, SUELO_FUERA, 0.0),
    "Lavanda 3": (960, 932, SUELO_FUERA, 0.0), "Lavanda 4": (1335, 760, SUELO_FUERA, 0.0),
    "Lavanda 5": (250, 530, -0.40, 0.0), "Lavanda 6": (1240, 625, 0.0, 0.0),
}

# Vallas del sendero del este (2026-11-25): pie de los dos postes de cada tramo pintado, y la cota del suelo en que están.
VALLAS_SENDERO = {
    "Valla 1 (izquierda, arriba)": ("Valla_A", (1163, 662), (1182, 697), 0.08),
    "Valla 2 (derecha)": ("Valla_B", (1237, 715), (1291, 741), 0.08),
    "Valla 5 (derecha, sobre la escalera)": ("Valla_A", (1291, 741), (1304, 763), 0.08),
    "Valla 3 (izquierda de la escalera)": ("Valla_B", (1177, 802), (1227, 787), SUELO_FUERA),
    "Valla 4 (fuera de la curva de abajo)": ("Valla_A", (1175, 882), (1210, 873), SUELO_FUERA),
}
# Escalera del sendero: tabica de abajo pintada en (1262, 818) a −0,40 y meseta en (1268, 765) a +0,08.
ESCALERA_SENDERO = ((1262, 818, SUELO_FUERA), (1268, 765, 0.08))


def fila(n, nombre, px, py, h, wpx, hpx, giro, recorte, que):
    x, z = mundo(px, py, h)
    ancho = metros(wpx, py, h) if wpx else 0.0
    alto = metros(hpx, py, h) if hpx else 0.0
    g = "—" if giro is None else f"{giro:+.0f}°"
    medidas = (f"{ancho:.1f}" if ancho else "—") + " × " + (f"{alto:.1f}" if alto else "—")
    return f"| {n} | {nombre} | ({px}, {py}) | {h:+.2f} | ({x:+.1f}, {z:+.1f}) | {medidas} | {g} | `{recorte}` | {que} |"


def tablas():
    print("## Inventario (E01–E60)\n")
    print("| N.º | Elemento | Píxel | h | (x, z) m | Ancho × alto pintado (m) | Giro | Recorte | Qué es |")
    print("|---|---|---|---|---|---|---|---|---|")
    for e in INVENTARIO:
        print(fila(*e))
    print("\n## Pilares del pretil\n")
    print(f"| Pilar | Pie del farol pintado | Rumbo | (x, z) sobre el eje del muro | Resto con el pilar a {PILAR_ALTO:.2f} (px) |")
    print("|---|---|---|---|---|")
    for n, px, py, r in PILARES:
        x, z = polar(r, ANILLO_R_EJE)
        resto = "— (tapado)" if px is None else "{:+.0f}, {:+.0f}".format(*resto_pilar(px, py, r))
        print(f"| {n} | {'—' if px is None else f'({px}, {py})'} | {r:.0f}° | ({x:+.2f}, {z:+.2f}) | {resto} |")
    print("\n## Postes exentos con farol\n")
    for n, fx, fy, hx, hy in POSTES_EXENTOS:
        x, z = mundo(fx, fy, 0.0)
        qx, qy = pixel(x, POSTE_EXENTO_ALTO, z)
        print(f"- {n}: pie ({fx}, {fy}) → ({x:+.2f}, 0, {z:+.2f}), rumbo {brujula(x, z):.0f}°, r = {math.hypot(x, z):.2f}; cabeza a "
              f"{POSTE_EXENTO_ALTO:.2f} (resto {qx - hx:+.0f}, {qy - hy:+.0f} px)")
    print("\n## Arcos de muro\n")
    print("| De | A | Cuerda (m) |")
    print("|---|---|---|")
    total = 0
    for a, b, c in arcos_de_muro():
        total += c
        print(f"| {a:.0f}° | {b:.0f}° | {c:.2f} |")
    print(f"\nTotal de muro: {total:.1f} m.")
    print("\n## Sello\n")
    for n, cx, cz, r, h in SELLO:
        fx, fy = pixel(cx, h, cz - r)
        print(f"- {n}: centro ({cx:+.2f}, {cz:+.2f}), radio {r:.2f}, cara de arriba a {h:.2f}; borde delantero en la fila {fy:.0f}")
    print("\n## Zonas seguras\n")
    for n, px, py, w in ZONAS:
        x, z = mundo(px, py, ZONA_ALTO)
        print(f"- {n}: ({x:+.2f}, {z:+.2f}), rumbo {brujula(x, z):.0f}°, r = {math.hypot(x, z):.2f}; disco pintado {metros(w, py, ZONA_ALTO):.2f} m")
    print("\n## Nichos\n")
    for n, px, py, h, g in NICHOS:
        d = NICHOS_KIT[n]
        xo, h, zo = d["o"]
        xp, zp = local_a_mundo(d["o"], g, 0.0, -NICHO_FONDO / 2 - NICHO_ESCALERA_KIT)
        b = local_a_mundo(d["o"], g, d["boca"][0], d["boca"][2])
        print(f"- {n}: origen del cuerpo ({xo:+.2f}, {h:+.2f}, {zo:+.2f}), rumbo {brujula(xo, zo):.0f}°, r = {math.hypot(xo, zo):.2f}; giro "
              f"{g:+.0f}° (radial sería {giro_hacia((xo, zo), (0, 0)):+.0f}°); pie de la escalera ({xp:+.2f}, {zp:+.2f}); piedra hasta "
              f"{d['piedra']:.2f} sobre el origen ({d['total']:.2f} con raíces y flores); luz {d['luz']:.2f}, arco de {d['arco']:.2f}, vano hasta "
              f"{d['vano']:.2f}; cristal en ({d['cristal'][0]:.2f}, {d['cristal'][1]:.2f}, {d['cristal'][2]:+.2f}) local; boca del conducto en "
              f"({d['boca'][0]:+.2f}, {d['boca'][1]:.2f}, {d['boca'][2]:+.2f}) local = ({b[0]:+.2f}, {h + d['boca'][1]:+.2f}, {b[1]:+.2f}) del "
              f"mundo, mirando a ({d['hacia'][0]:+.0f}, 0, {d['hacia'][1]:+.0f}) local")
    print("\n## Caminos\n")
    for n, (pts, h, anchos) in CAMINOS.items():
        s = " → ".join(f"({mundo(px, py, h)[0]:+.1f}, {mundo(px, py, h)[1]:+.1f})" for px, py in pts)
        a = ", ".join(f"{metros(w, py, h):.1f}" for (px, py), w in zip(pts, anchos))
        print(f"- {n} (a {h:+.2f}): {s}. Ancho pintado: {a} m")
    print("\n## Conductos\n")
    for n, pts in CONDUCTOS.items():
        ws = [mundo(px, py, CONDUCTO_ALTO) for px, py in pts] + list(boca_nicho(CONDUCTO_NICHO[n]))
        largo = sum(math.dist(a, b) for a, b in zip(ws, ws[1:]))
        print(f"- {n}: " + " → ".join(f"({x:+.1f}, {z:+.1f})" for x, z in ws) + f"; {largo:.1f} m")
    print("\n## Arroyo\n")
    print(" → ".join(f"({mundo(px, py, h)[0]:+.1f}, {mundo(px, py, h)[1]:+.1f}, {h:+.2f})" for px, py, h in ARROYO))
    print("\n## Sitios sueltos\n")
    for n, (px, py, h, g) in SITIOS_EXTRA.items():
        x, z = mundo(px, py, h)
        print(f"- {n}: ({x:+.1f}, {h:+.2f}, {z:+.1f}), giro {g:+.0f}°")
    print("\n## Vallas del sendero del este\n")
    for n, (pieza, a, b, h) in VALLAS_SENDERO.items():
        (xa, za), (xb, zb) = mundo(*a, h), mundo(*b, h)
        print(f"- {n} ({pieza}): postes en ({xa:+.2f}, {za:+.2f}) y ({xb:+.2f}, {zb:+.2f}) a {h:+.2f}; {math.hypot(xb - xa, zb - za):.2f} m, "
              f"rumbo de un poste al otro {math.degrees(math.atan2(xb - xa, zb - za)) % 360:.0f}°")
    (a, b) = ESCALERA_SENDERO
    (xa, za), (xb, zb) = mundo(*a), mundo(*b)
    print(f"\n- Escalera del sendero: tabica de abajo ({xa:+.2f}, {za:+.2f}), meseta ({xb:+.2f}, {zb:+.2f}); {math.hypot(xb - xa, zb - za):.2f} m, "
          f"giro {math.degrees(math.atan2(xb - xa, zb - za)):+.1f}°")
    print("\n## Lo que abarca la pintura\n")
    for nombre, py, h in (("borde de arriba (suelo de la arena)", 0, 0.0), ("centro", 512, 0.0), ("borde de abajo (suelo de fuera)", 1024, SUELO_FUERA)):
        d = distancia(py, h)
        print(f"- {nombre}: z = {CAM_Z + d:+.1f}, ancho {ANCHO * d / F:.1f} m, {F / d:.1f} px/m")


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "px":
        px, py = float(sys.argv[2]), float(sys.argv[3])
        h = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
        x, z = mundo(px, py, h)
        print(f"({px:.0f}, {py:.0f}) a {h:+.2f} → x = {x:+.2f}, z = {z:+.2f}  (rumbo {brujula(x, z):.0f}°, r = {math.hypot(x, z):.2f}; {F / distancia(py, h):.1f} px/m)")
    elif len(sys.argv) >= 5 and sys.argv[1] == "mundo":
        x, y, z = (float(v) for v in sys.argv[2:5])
        px, py = pixel(x, y, z)
        print(f"({x:+.2f}, {y:+.2f}, {z:+.2f}) → píxel ({px:.0f}, {py:.0f})")
    else:
        tablas()
