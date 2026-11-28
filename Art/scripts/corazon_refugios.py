"""Kit «refugios» del Corazón Blanco (El bosque de los olvidados) → Corazon_Refugios.fbx.

Catálogo: §8.4 de Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md (sitios en §2 y §4.8, dorsos en §12). Referencia: la
pintura Art/Regions/conceptos-v1/07-corazon-blanco-v2.png y sus recortes de Art/CorazonBlanco/region/referencia/
(det-refugio-nara, det-campanas, det-campana-pedestal, det-nara, det-hilos-dorados, det-refugio-este, det-alfombra,
det-valla, det-valla-b, det-valla-arroyo, det-barandilla-arroyo).

    ~/blender/blender --background --factory-startup --python Art/scripts/corazon_refugios.py -- \
        Art/CorazonBlanco/region/refugios_v1.blend Art/CorazonBlanco/region/fbx/Corazon_Refugios.fbx \
        "Art/CorazonBlanco/region/vistas/{pieza}_{vista}.png" "Campanario,Refugio" sur,iso

- El tercer argumento es la ruta de las vistas previas («{pieza}» = el montaje, «{vista}» = la vista); el cuarto, los
  montajes (claves de MONTAJES, por comas; vacío = todos); el quinto, las vistas. Un montaje pone varias piezas en su
  sitio relativo: el campanario con su bastidor, sus campanas, su pedestal y el farol de la clave; el refugio con su
  mobiliario y su farol (Farol_Colgante es del kit «anillo» y se lee de su FBX, solo para la vista).
- Con la variable CORAZON_REFUGIOS_ENCAJE=<carpeta> escribe ahí encaje_campanario.json y encaje_refugio.json (las
  piezas montadas en coordenadas del padre) para la comparación en la pintura.

Piezas (16): Campanario_Nara, Bastidor_Campanas, Campana_A, Campana_B, Pedestal_Campana, Campana_Grande,
Refugio_Piedra_A/B/C, Jergon, Fardo_Mantas, Tinaja_Planta, Alfombra, Caja_Madera, Valla_A y Valla_B. Todas rectas en sus
ejes, frente hacia −z, con fondo y dorso, y cada cosa suelta (el juego hace sonar las campanas una a una y el usuario
mueve los muebles). La cantería es la de corazon_base.py; aquí se añade el bloque curvo (`bloque_f`) que necesitan la
concha, el murete y los arcos rebajados.
"""

import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from corazon_base import *  # noqa: E402,F401,F403
from corazon_base import _encender_emisivos  # noqa: E402

# ================================================================ Materiales nuevos de este kit
#
# El §5 del plano no tenía el encalado del interior del campanario (rasgo 7), las otras dos telas de las rayas del
# jergón, la lona granate, la madera gastada de las cajas, la tierra de la tinaja, la hoja seca, el bronce claro de
# la campana grande y el óxido de las zapatas. FlorCentro es la del kit «sello» (mismo color).

INFO_MATERIAL.update({
    "Encalado": ((214, 192, 156), "", False, "Interior encalado del campanario: rebota la luz cálida del farol"),
    "TelaCrema": ((222, 204, 170), "", True, "Rayas crema del jergón, mantas, cenefa de la alfombra"),
    "TelaNaranja": ((214, 122, 62), "", True, "Rayas naranjas del jergón, medallón de la alfombra"),
    "TelaGranate": ((122, 42, 48), "", True, "Mantas y lona granate"),
    "MaderaGastada": ((150, 122, 92), "", False, "Cajas y tablas viejas, más claras que Madera"),
    "Tierra": ((70, 50, 40), "", False, "Tierra de la tinaja"),
    "HojaSeca": ((160, 128, 78), "", True, "Hoja seca de la planta de la tinaja"),
    "BronceClaro": ((196, 150, 72), "", False, "Campana grande (bronce más claro que el de las campanas)"),
    "Oxido": ((125, 72, 48), "", False, "Óxido de las zapatas del bastidor"),
    "FlorCentro": ((225, 140, 55), "", False, "Botón anaranjado de las margaritas (la del kit «sello»)"),
})
from corazon_base import _vista_previa  # noqa: E402
MATERIALS.update({k: _vista_previa(c, b) for k, (c, b, _d, _n) in INFO_MATERIAL.items()})

ENC, MAD, MADG = "Encalado", "Madera", "MaderaGastada"
TELA, TCREMA, TNAR, TGRANATE = "Tela", "TelaCrema", "TelaNaranja", "TelaGranate"
HOJA_O, HOJA_C = "HojaBosque", "HojaBosqueClara"
RAIZ = "RaizOscura"

ENCAJE_JSON = {}


# ================================================================ Formas propias del kit
#
# `bloque_f`: un sillar curvo. Una función f(u, v, w) → (x, y, z) da la forma (u a lo largo de la hilada, v de canto,
# w el grueso); las caras de w = w0 y/o w = w1 son las vistas y llevan chaflán. Así salen con la misma función los
# sillares de la concha (u = ángulo en planta, v = altura, w = grueso), los del murete curvo, las dovelas de un arco
# rebajado (u = ángulo del arco, v = rosca, w = fondo) y las piedras de enjuta.


def bloque_f(p, f, u0, u1, v0, v1, w0, w1, mat, c=CHAFLAN, du=0.0, dv=0.0, nu=3, caras=(1,), mella=None, azar=0.0, rng=None):
    us = [u0 + (u1 - u0) * i / (nu - 1) for i in range(nu)]
    sg = 1.0 if w1 >= w0 else -1.0
    du = min(du, abs(u1 - u0) * 0.3)
    dv = min(dv, abs(v1 - v0) * 0.3)
    pts = []
    for k, w in ((0, w0), (1, w1)):
        if k in caras:
            hacia = sg if k == 0 else -sg
            for i, u in enumerate(us):
                for j, v in enumerate((v0, v1)):
                    rota = mella is not None and mella == (k, i, j)
                    pts.append(f(u, v, w + hacia * c * (2.6 if rota else 1.0)))
            ui = [u0 + du] + us[1:-1] + [u1 - du]
            for i, u in enumerate(ui):
                for j, v in enumerate((v0 + dv, v1 - dv)):
                    if mella is not None and mella == (k, i, j):
                        u = u + (2.0 * du if i == 0 else (-2.0 * du if i == nu - 1 else 0.0))
                        v = v + (2.0 * dv if j == 0 else -2.0 * dv)
                    pts.append(f(u, v, w))
        else:
            for u in us:
                pts += [f(u, v0, w), f(u, v1, w)]
    if azar and rng is not None:
        pts = [(x + rng.uniform(-azar, azar), y + rng.uniform(-azar, azar), z + rng.uniform(-azar, azar)) for (x, y, z) in pts]
    return casco(p, pts, mat)


def losa_xy(p, poli, z0, z1, mat, c=CHAFLAN, caras=(0, 1)):
    """Piedra de contorno convexo en el plano x–y (enjutas, dinteles) entre z0 (cara de delante) y z1, con chaflán en
    las caras vistas."""
    poli = antihorario(poli)
    dentro = meter(poli, c)
    pts = []
    for k, z in ((0, z0), (1, z1)):
        hacia = 1.0 if k == 0 else -1.0
        if k in caras:
            pts += [(x, y, z + hacia * c) for (x, y) in poli] + [(x, y, z) for (x, y) in dentro]
        else:
            pts += [(x, y, z) for (x, y) in poli]
    return casco(p, pts, mat)


def cortes_arco(rng, u0, u1, largo_medio, n_min=1, desfase=0.0, juego=0.18):
    """Cortes repartidos de u0 a u1 en piezas de unos `largo_medio` (en unidades de u), con algo de azar y desfase."""
    n = max(n_min, int(round((u1 - u0) / largo_medio)))
    paso = (u1 - u0) / n
    cs = [u0]
    for i in range(1, n):
        cs.append(u0 + paso * (i + desfase * (1 if i % 2 else -1) * 0.0) + paso * rng.uniform(-juego, juego))
    cs.append(u1)
    if desfase:
        cs = [u0] + [min(max(c + paso * desfase, u0 + paso * 0.3), u1 - paso * 0.3) for c in cs[1:-1]] + [u1]
    return sorted(cs)


def losa_inclinada(p, poli, y_fn, grueso, mat, b=0.03):
    """Losa de planta convexa [(x, z)] cuya cara de arriba sigue y_fn(x, z) (techos a un agua), con chaflán arriba."""
    poli = antihorario(poli)
    dentro = meter(poli, b)
    pts = [(x, y_fn(x, z) - grueso, z) for (x, z) in poli] + [(x, y_fn(x, z) - b, z) for (x, z) in poli]
    pts += [(x, y_fn(x, z), z) for (x, z) in dentro]
    return casco(p, pts, mat)


def tabla_inclinada(p, a, b, ancho, grueso, mat, semilla):
    """Tabla de a a b (puntos x, y, z), con la cara ancha hacia arriba, cantos matados y las puntas algo distintas."""
    rng = random.Random(semilla * 131 + 7)
    A, B = Vector(a), Vector(b)
    t = (B - A).normalized()
    lado = t.cross(ARRIBA).normalized()
    arriba = lado.cross(t).normalized()
    if arriba.y < 0:
        arriba = -arriba
    pts = []
    for P0 in (A, B):
        w = ancho / 2 * rng.uniform(0.86, 1.0)
        for s_ in (-1, 1):
            for (o, g) in ((w, 0.0), (w, grueso - 0.008), (w - 0.008, grueso)):
                pts.append(tuple(P0 + lado * (o * s_) + arriba * g))
    return casco(p, pts, mat)


def hoja_hiedra(p, at, normal, tip, size, mat, centro):
    leaf(p, at, normal, tip, size, mat, outline=TREFOIL, normal_center=centro, normal_up=0.2, cup=0.05)


def margarita(p, c, tam, semilla, petalos=11, normal=(0.0, 1.0, 0.0)):
    """Margarita blanca de corazón naranja (la de los nichos): corona de pétalos y botón abultado."""
    rng = random.Random(semilla)
    n = Vector(normal).normalized()
    u = n.orthogonal().normalized()
    v = n.cross(u)
    c = Vector(c)
    for i in range(petalos):
        a = 2 * math.pi * (i + rng.uniform(-0.15, 0.15)) / petalos
        d = u * math.cos(a) + v * math.sin(a)
        lado = n.cross(d)
        largo = tam * rng.uniform(0.85, 1.05)
        w = tam * 0.17
        pts = [c + d * (tam * 0.18) - lado * w * 0.6, c + d * (largo * 0.6) - lado * w + n * 0.004, c + d * largo + n * (-0.01),
               c + d * (largo * 0.6) + lado * w + n * 0.004, c + d * (tam * 0.18) + lado * w * 0.6]
        lamina(p, [tuple(q) for q in pts], [[0, 1, 2, 3, 4]], "FlorBlanca", tuple(c - n * 0.3), normal_up=0.4)
    elipsoide(p, tuple(c + n * 0.008), (tam * 0.24, tam * 0.13, tam * 0.24), "FlorCentro", subdiv=1)


def anilla(p, centro, eje, radio, grueso, mat=BRONCE, seg=6):
    ring(p, centro, eje, radio, grueso, grueso * 0.5, seg, mat)


# ================================================================ Campanario de Nara
#
# Rasgos (det-refugio-nara, det-campanas, det-hilos-dorados; la pintura de x 190–490, y 560–760):
#  1. Media cúpula de sillares en hiladas que se cierran hacia arriba: semielipsoide de 2,65 de radio en planta y 2,9
#     de alto (el borde pintado sube a plomo desde el suelo y se aplana arriba), grueso 0,30.
#  2. Arco de borde de dovelas grandes y claras que sobresalen 10 cm de la concha, con la clave marcada.
#  3. Murete curvo de 0,60 (dos hiladas y albardilla clara) y 0,28 de grueso por la mitad delantera. En la pintura el
#     frente del murete queda a ~1,45 del centro (pie en la fila 724): en planta es media elipse de 2,65 × 1,55. Entrada
#     de ~1,5 al sureste, entre el pedestal (al final del murete) y el pie derecho del arco.
#  4. Suelo de losas en abanico, a ras del suelo de fuera.
#  5. Musgo y hiedra por encima de la concha.
#  6. Dorso de sillares con musgo y hiedra (se ve desde el arroyo y por encima del pretil).
#  7. Interior encalado, más claro, y un zócalo de sillares al pie de la pared de dentro.
#  8. Gancho en la clave para Farol_Colgante (el farolillo pintado bajo el arco).
#  9. Zócalo de peñas por el oeste, sobre el arroyo (1,5 m más bajo).
# 10. Esquinas melladas y sillares de dos tonos (uno de cada tres más claro).

CAMP_A, CAMP_B, CAMP_H = 2.65, 2.60, 2.80     # concha: semiejes de fuera (x, z de atrás) y alto
CAMP_T = 0.30                                 # grueso de la concha
MUR_A, MUR_B, MUR_T = 2.65, 1.55, 0.28        # murete: semiejes de fuera (x, z de delante) y grueso (medido: frente a ~1,45)
MUR_HIL = (-0.10, 0.20, 0.42)                 # juntas del murete (enterrado 10 cm); albardilla de 0,42 a 0,60
MUR_ALTO = 0.60
ENTRADA = (42.0, 86.0)                        # hueco del murete: de 38° a 84° desde −z hacia +x (con giro 0°)
GANCHO_CAMP = (0.0, CAMP_H - CAMP_T - 0.14, 0.08)   # punta del gancho de la clave (origen del Farol_Colgante)
BAST_SITIO = (0.0, 0.0, 0.92)                 # origen del bastidor en el campanario
PED_SITIO = (1.10, 0.0, -0.95)                # pedestal: al final del murete, a la izquierda de la entrada (pintura, con giro 0°)
NARA_SITIO = (-0.25, 0.0, -0.45)
PED_GIRO = 35.0                               # el pedestal pintado enseña dos caras: girado 35° respecto al campanario


def _cupula(t):
    A, B, H = CAMP_A + t, CAMP_B + t, CAMP_H + t

    def f(th, y, _t=None):
        s = math.sqrt(max(0.0, 1.0 - (y / H) ** 2)) if H > 0 else 0.0
        return (A * s * math.cos(th), y, B * s * math.sin(th))
    return f


def f_cupula(th, y, t):
    return _cupula(t)(th, y)


def f_murete(ph, y, d):
    return ((MUR_A + d) * math.sin(ph), y, -(MUR_B + d) * math.cos(ph))


def campanario_nara():
    p = piece("Campanario_Nara")
    rng = random.Random(1401)
    cont = [0]

    def tono():
        cont[0] += 1
        return PM if cont[0] % 3 == 0 else P

    # 1, 6, 10. La concha: hiladas horizontales de sillares curvos, cada vez más cortas hacia arriba.
    hil = [0.0, 0.38, 0.74, 1.08, 1.40, 1.68, 1.94, 2.17, 2.37, 2.54, 2.68, CAMP_H]
    for k, (ya, yb) in enumerate(zip(hil, hil[1:])):
        s = math.sqrt(max(0.0, 1.0 - ((ya + yb) / 2 / CAMP_H) ** 2))
        largo_m = rng.uniform(0.72, 0.92)
        perim = math.pi * (CAMP_A + CAMP_B) / 2 * s
        n = max(1, int(round(perim / largo_m)))
        cs = cortes_arco(rng, 0.0, math.pi, math.pi / n, desfase=0.5 if k % 2 else 0.0)
        r_med = (CAMP_A + CAMP_B) / 2 * max(s, 0.15)
        for i in range(len(cs) - 1):
            ja = 0.006 / r_med if i > 0 else 0.0
            jb = 0.006 / r_med if i < len(cs) - 2 else 0.0
            sale = rng.uniform(0.0, 0.025)
            mel = (1, rng.choice((0, 2)), rng.choice((0, 1))) if rng.random() < 0.3 else None
            bloque_f(p, f_cupula, cs[i] + ja, cs[i + 1] - jb, ya + (0.007 if k else 0.0), yb - 0.007, -CAMP_T, sale, tono(),
                     c=0.03, du=0.03 / r_med, dv=0.03, nu=2, caras=(1,), mella=(1, mel[1] // 2, mel[2]) if mel else None)
    # 7. Interior encalado: una lámina lisa por dentro de la concha, con las caras hacia el hueco.
    e = 0.025
    Ae, Be, He = CAMP_A - CAMP_T - e, CAMP_B - CAMP_T - e, CAMP_H - CAMP_T - e
    nth, nal = 14, 8
    verts = []
    for j in range(nal):
        al = (math.pi / 2) * j / nal
        for i in range(nth + 1):
            th = math.pi * i / nth
            verts.append((Ae * math.cos(al) * math.cos(th), He * math.sin(al), Be * math.cos(al) * math.sin(th)))
    verts.append((0.0, He, 0.0))
    top = len(verts) - 1
    caras = []
    for j in range(nal - 1):
        for i in range(nth):
            a = j * (nth + 1) + i
            caras.append([a, a + 1, a + nth + 2, a + nth + 1])
    for i in range(nth):
        a = (nal - 1) * (nth + 1) + i
        caras.append([a, a + 1, top])
    hechas = p.mesh(verts, caras, ENC, smooth=True, recalc=False)
    ojo = Vector(U(*p.T((0.0, 0.6, 0.0))))
    for f in hechas:
        f.normal_update()
        if f.normal.dot(ojo - f.calc_center_median()) < 0.0:
            f.normal_flip()
    # 7. Zócalo de sillares al pie de la pared de dentro (de 15° a 165°), una hilada de 0,32 que sale 14 cm.
    cs = cortes_arco(rng, math.radians(12), math.radians(168), 0.28)
    for i in range(len(cs) - 1):
        bloque_f(p, f_cupula, cs[i] + 0.004, cs[i + 1] - 0.004, -0.02, 0.30, -CAMP_T - e - 0.15, -CAMP_T + 0.02, tono(), c=0.025,
                 du=0.012, dv=0.025, caras=(0,), mella=(0, 0, 1) if i % 3 == 1 else None)
    # 2. Arco de borde: dovelas grandes y claras por el contorno del frente, de pie a pie, con la clave más alta.
    Ai, Hi = CAMP_A - CAMP_T, CAMP_H - CAMP_T

    def f_borde(ps, d, z):
        return ((Ai + d) * math.cos(ps), (Hi + d) * math.sin(ps), z)
    nd = 15
    cortes = [math.pi * i / nd + (math.pi / nd) * rng.uniform(-0.12, 0.12) * (0 < i < nd) for i in range(nd + 1)]
    for i in range(nd):
        clave = i == nd // 2
        ro = CAMP_T + (0.07 if clave else rng.uniform(0.015, 0.045))
        ri = -0.04 if clave else rng.uniform(-0.035, -0.015)
        zf = -0.10 - (0.04 if clave else rng.uniform(0.0, 0.035))
        a0, a1 = cortes[i] + 0.004, cortes[i + 1] - 0.004
        bloque_f(p, f_borde, a0, a1, ri, ro, zf, 0.32, PC if (clave or rng.random() < 0.8) else PM, c=0.035,
                 du=0.035 / Ai, dv=0.035, caras=(0,), mella=(0, rng.choice((0, 2)), 1) if rng.random() < 0.35 else None)
    # 8. Gancho de la clave: chapa en el intradós y un gancho en J.
    gx, gy, gz = GANCHO_CAMP
    p.box(-0.05, 0.05, Hi - 0.05, Hi - 0.015, gz - 0.05, gz + 0.05, HIERRO)
    tubo(p, [(0.0, Hi - 0.03, gz), (0.0, gy + 0.05, gz), (0.0, gy + 0.005, gz + 0.012), (0.028, gy + 0.004, gz), (0.03, gy + 0.03, gz)],
         [0.016, 0.016, 0.015, 0.014, 0.012], HIERRO, pasos=2, segmentos=5)
    # 3. Murete curvo: dos hiladas de sillares curvos y albardilla clara, de −90° a la entrada y de la entrada a +90°.
    tramos = [(-90.0, ENTRADA[0]), (ENTRADA[1], 90.0)]
    for (fa, fb) in tramos:
        a0, a1 = math.radians(fa), math.radians(fb)
        r_m = (MUR_A + MUR_B) / 2
        for k, (ya, yb) in enumerate(zip(MUR_HIL, MUR_HIL[1:])):
            cs = cortes_arco(rng, a0, a1, rng.uniform(0.58, 0.72) / r_m, desfase=0.5 if k % 2 else 0.0)
            for i in range(len(cs) - 1):
                ja = 0.006 / r_m if i > 0 else 0.0
                jb = 0.006 / r_m if i < len(cs) - 2 else 0.0
                sale = rng.uniform(0.0, 0.015)
                bloque_f(p, f_murete, cs[i] + ja, cs[i + 1] - jb, ya + (0.006 if k else 0.0), yb - 0.006, -MUR_T - sale * 0.5, sale, tono(),
                         c=0.03, du=0.03 / r_m, dv=0.03, nu=2, caras=(0, 1), mella=(1, rng.choice((0, 1)), 1) if rng.random() < 0.3 else None)
        # Albardilla: piezas claras de canto redondeado (chaflán doble), voladas 3 cm por las dos caras.
        cs = cortes_arco(rng, a0, a1, 0.52 / r_m)
        for i in range(len(cs) - 1):
            ja = 0.008 / r_m if i > 0 else 0.0
            jb = 0.008 / r_m if i < len(cs) - 2 else 0.0
            dy = rng.uniform(-0.01, 0.006)
            bloque_f(p, f_murete, cs[i] + ja, cs[i + 1] - jb, MUR_HIL[-1] + 0.004, MUR_ALTO + dy, -MUR_T - 0.03, 0.03, PC, c=0.045,
                     du=0.04 / r_m, dv=0.045, nu=2, caras=(0, 1))
    # Testas de la entrada: un sillar de canto en cada punta del hueco (la del pedestal y la de la concha).
    for fa, lado in ((ENTRADA[0], 1), (ENTRADA[1], -1)):
        a = math.radians(fa)
        cx, _y, cz = f_murete(a, 0.0, -MUR_T / 2)
        cojin_musgo(p, (cx, MUR_ALTO - 0.012, cz), 0.09, 0.08, 0.025, 1410 + lado)
    # 4. Suelo de losas en abanico, a ras (cara de arriba a 0,00): tres anillos de losas en sector.
    def borde(al):
        if math.sin(al) >= 0.0:
            ax, bz = CAMP_A - CAMP_T, CAMP_B - CAMP_T
        else:
            ax, bz = MUR_A - MUR_T, MUR_B - MUR_T
        return 1.0 / math.sqrt((math.cos(al) / ax) ** 2 + (math.sin(al) / bz) ** 2)
    anillos = [(0.0, 0.30, 5), (0.30, 0.64, 9), (0.64, 1.0, 13)]
    for k, (fa, fb, n) in enumerate(anillos):
        giro0 = rng.uniform(0.0, 2 * math.pi / n)
        for i in range(n):
            al0 = giro0 + 2 * math.pi * i / n
            al1 = giro0 + 2 * math.pi * (i + 1) / n
            if fa == 0.0:
                poli = [(0.0, 0.0)] + [(borde(a) * fb * math.cos(a), borde(a) * fb * math.sin(a)) for a in (al0, (al0 + al1) / 2, al1)]
            else:
                ext = [al0, al0 + (al1 - al0) / 3, al0 + 2 * (al1 - al0) / 3, al1] if k == 2 else [al0, al1]
                poli = [(borde(al0) * fa * math.cos(al0), borde(al0) * fa * math.sin(al0))]
                poli += [(borde(a) * fb * math.cos(a), borde(a) * fb * math.sin(a)) for a in ext]
                poli += [(borde(al1) * fa * math.cos(al1), borde(al1) * fa * math.sin(al1))]
            poli = meter(antihorario(poli), 0.012)
            y1 = rng.uniform(-0.006, 0.004)
            prisma(p, poli, -0.10, y1, LOSA if rng.random() < 0.7 else PM, b=0.02)
    # Umbral de la entrada: dos losas que llegan hasta la cara de fuera del murete.
    for i in range(2):
        a0 = math.radians(ENTRADA[0] + (ENTRADA[1] - ENTRADA[0]) * i / 2 + 1.0)
        a1 = math.radians(ENTRADA[0] + (ENTRADA[1] - ENTRADA[0]) * (i + 1) / 2 - 1.0)
        poli = [f_murete(a, 0.0, d) for (a, d) in ((a0, -MUR_T - 0.02), (a0, 0.02), (a1, 0.02), (a1, -MUR_T - 0.02))]
        poli = [(q[0], q[2]) for q in poli]
        prisma(p, meter(antihorario(poli), 0.006), -0.10, 0.0, LOSA, b=0.02)
    # 9. Zócalo de peñas por el oeste (de 110° a 255° en planta, desde +x hacia +z): peñas facetadas apiladas que bajan
    # hasta el agua (1,6 m), de 0,5–0,8 y con cojines de musgo; las de arriba asoman bajo el murete.
    for k, al in enumerate(range(110, 258, 21)):
        a = math.radians(al + rng.uniform(-6, 6))
        atras = math.sin(a) >= 0
        for piso, (yc, h) in enumerate(((-1.25, 0.7), (-0.62, 0.62), (-0.1, 0.42))):
            if piso == 2 and (rng.random() < 0.45 or not atras and al > 230):
                continue
            rr = (2.68 if atras else 2.2) + (0.22 if piso == 0 else (0.1 if piso == 1 else 0.02)) + rng.uniform(-0.05, 0.12)
            cx, cz = rr * math.cos(a), rr * math.sin(a) * (1.0 if atras else 1.0)
            if not atras:
                cz = -(MUR_B + 0.05 + (0.22 if piso == 0 else 0.1)) * math.sqrt(max(0.0, 1.0 - (cx / (MUR_A + 0.3)) ** 2))
            tam = (rng.uniform(0.55, 0.8), h * rng.uniform(0.85, 1.1), rng.uniform(0.5, 0.7))
            bloque(p, (cx, yc, cz), tam, PO if (k + piso) % 3 else P, bisel=0.09, azar=0.06, semilla=1420 + k * 3 + piso,
                   giro=-math.degrees(a) + 90 + rng.uniform(-15, 15))
            if piso >= 1 and rng.random() < 0.6:
                cojin_musgo(p, (cx, yc + tam[1] / 2 - 0.04, cz), 0.2, 0.16, 0.05, 1450 + k * 3 + piso, fleco_hacia=(math.cos(a), math.sin(a)),
                            fleco_largo=(0.07, 0.18))
    # 5, 6. Musgo arriba de la concha y en el lomo del arco; hiedra que baja por el dorso.
    for k, (th, y) in enumerate(((1.2, 2.83), (1.9, 2.78), (0.6, 2.62), (2.5, 2.55), (1.55, 2.6), (2.85, 2.15), (0.25, 2.1))):
        x, yy, z = f_cupula(th, y, 0.0)
        cojin_musgo(p, (x, yy - 0.03, z), rng.uniform(0.22, 0.34), rng.uniform(0.18, 0.28), 0.06, 1460 + k)
    for k, ps in enumerate((math.radians(80), math.radians(104), math.radians(36), math.radians(148))):
        x, y, _z = f_borde(ps, CAMP_T + 0.08, 0.0)
        cojin_musgo(p, (x, y - 0.04, 0.05), 0.2, 0.16, 0.05, 1470 + k, fleco_hacia=(0.0, -1.0), fleco_largo=(0.07, 0.18))
    centro = (0.0, 1.0, 0.0)
    for k in range(4):
        th0 = rng.uniform(0.9, 2.6)
        y0 = rng.uniform(2.6, 2.85)
        pts = []
        for j in range(7):
            th = th0 + (j / 6) * rng.uniform(-0.5, 0.5) + 0.12 * math.sin(j * 1.7 + k)
            y = y0 - (y0 - rng.uniform(0.6, 1.4)) * (j / 6) ** 1.2
            pts.append(f_cupula(min(max(th, 0.25), math.pi - 0.25), y, 0.035))
        tubo(p, pts, [0.03, 0.028, 0.026, 0.024, 0.022, 0.02, 0.016], RAIZ, pasos=2, segmentos=5)
        cur = curva(pts, 2)
        for j, q in enumerate(cur[1:-1:1]):
            qv = Vector(q)
            n = Vector((qv.x / CAMP_A ** 2, qv.y / CAMP_H ** 2, qv.z / CAMP_B ** 2)).normalized()
            lado = n.cross(Vector((0.0, -1.0, 0.0)))
            lado = lado.normalized() if lado.length > 1e-4 else Vector((1.0, 0.0, 0.0))
            for s_ in (-1, 1):
                if rng.random() < 0.35:
                    continue
                at = qv + lado * (s_ * rng.uniform(0.06, 0.12)) + n * 0.03
                tip = (Vector((0.0, -1.0, 0.0)) + lado * s_ * 0.6).normalized()
                hoja_hiedra(p, tuple(at), tuple(n), tuple(tip), rng.uniform(0.13, 0.2), HOJA_C if rng.random() < 0.4 else HOJA_O, centro)
    encaje(f"Campanario_Nara: origen en el centro del suelo (−0,40 del mundo), suelo a 0,00 local; concha de {2 * CAMP_A:.2f} de ancho y "
           f"{CAMP_H:.2f} de alto, con el plano del arco en z = 0 y el dorso hasta z = {CAMP_B:.2f}; murete por delante hasta z = −{MUR_B:.2f} "
           f"(albardilla a {MUR_ALTO:.2f}); entrada de {ENTRADA[0]:.0f}° a {ENTRADA[1]:.0f}° desde −z hacia +x (cuerda ≈ "
           f"{math.dist(f_murete(math.radians(ENTRADA[0]), 0, -MUR_T / 2), f_murete(math.radians(ENTRADA[1]), 0, -MUR_T / 2)):.2f}); "
           f"peñas del zócalo hasta −1,60 por el oeste local (−x/+z)")
    encaje(f"Campanario_Nara: Farol_Colgante (+ _Vidrio) con su origen en el gancho de la clave {GANCHO_CAMP}, giro 0")
    encaje(f"Campanario_Nara: Bastidor_Campanas en {BAST_SITIO} (giro 0), Pedestal_Campana en {PED_SITIO} (giro {PED_GIRO:+.0f}° respecto al campanario); "
           f"Nara en {NARA_SITIO}, mirando a −z")
    return p


# ================================================================ Bastidor de las campanas
#
# Rasgos (det-campanas): 1) seis pies de hierro (la pintura enseña seis, el catálogo decía cinco) de 0,09 con dos
# collarines; 2) zapata de cada pie, con óxido; 3) remate de bola en cada pie; 4) barra de arriba curva en planta
# (radio 1,9) y que sube un poco hacia el centro (1,42 en las puntas, 1,50 en medio); 5) cinco
# ganchos, uno entre cada dos pies; 6) tirantes cortos en las esquinas; 7) remaches en las uniones; 8) óxido en las
# zapatas.

BAST_R, BAST_ZC = 1.90, -1.30          # circunferencia de los pies: radio y centro (z) en ejes del bastidor
BAST_PIES = (-62.0, -37.2, -12.4, 12.4, 37.2, 62.0)
BAST_Y = (1.42, 1.42)                  # alto de la barra en las puntas y en medio: casi horizontal (en la pintura la subida hacia el
                                       # centro es sobre todo profundidad: los pies de en medio están 1 m más atrás)


def bast_punto(b):
    a = math.radians(b)
    return BAST_R * math.sin(a), BAST_ZC + BAST_R * math.cos(a)


def bast_y(b):
    t = max(-1.0, min(1.0, b / BAST_PIES[-1]))
    return BAST_Y[0] + (BAST_Y[1] - BAST_Y[0]) * math.cos(t * math.pi / 2)


def bast_ganchos():
    out = []
    for i in range(len(BAST_PIES) - 1):
        b = (BAST_PIES[i] + BAST_PIES[i + 1]) / 2
        x, z = bast_punto(b)
        out.append((x, bast_y(b) - 0.2, z))
    return out


def bastidor_campanas():
    p = piece("Bastidor_Campanas")
    for k, b in enumerate(BAST_PIES):
        x, z = bast_punto(b)
        yt = bast_y(b) + 0.06
        # 2, 8. Zapata cuadrada y pie acampanado, oxidados.
        p.push(x, 0.0, z, yaw=-b)
        p.box(-0.09, 0.09, -0.01, 0.03, -0.09, 0.09, "Oxido")
        p.hull([(sx * 0.065, 0.03, sz * 0.065) for sx in (-1, 1) for sz in (-1, 1)] + [(sx * 0.045, 0.1, sz * 0.045) for sx in (-1, 1) for sz in (-1, 1)],
               "Oxido")
        p.pop()
        # 1, 3. Fuste torneado con dos collarines y bola.
        perfil = [(0.0, 0.1), (0.045, 0.1), (0.045, 0.32), (0.066, 0.34), (0.045, 0.37), (0.045, yt - 0.12),
                  (0.064, yt - 0.095), (0.04, yt - 0.06), (0.04, yt), (0.066, yt + 0.045), (0.042, yt + 0.1), (0.0, yt + 0.11)]
        p.lathe(perfil, HIERRO, center=(x, 0.0, z), segments=6, smooth=True)
    # 4. Barra curva que pasa por los pies y sube hacia el centro.
    bs = [BAST_PIES[0] - 4.0 + (BAST_PIES[-1] - BAST_PIES[0] + 8.0) * i / 16 for i in range(17)]
    pts = []
    for b in bs:
        x, z = bast_punto(b)
        pts.append((x, bast_y(b), z))
    p.sweep(pts, [0.034] * len(pts), HIERRO, segments=6, smooth=True)
    for q in (pts[0], pts[-1]):
        p.lathe([(0.0, q[1] - 0.045), (0.045, q[1] - 0.02), (0.045, q[1] + 0.02), (0.0, q[1] + 0.045)], HIERRO, center=(q[0], 0.0, q[2]),
                segments=6)
    # 7. Remaches donde la barra cruza cada pie.
    for b in BAST_PIES:
        x, z = bast_punto(b)
        n = Vector((math.sin(math.radians(b)), 0.0, math.cos(math.radians(b))))
        for s_ in (1,):
            c = Vector((x, bast_y(b), z)) - n * (0.045 * s_)
            p.box(c.x - 0.018, c.x + 0.018, c.y - 0.018, c.y + 0.018, c.z - 0.018, c.z + 0.018, HIERRO)
    # 5. Ganchos: eslabón y gancho en J bajo la barra.
    for (x, y, z) in bast_ganchos():
        yb = y + 0.2
        tubo(p, [(x, yb - 0.01, z), (x, y + 0.06, z), (x, y + 0.012, z + 0.006), (x + 0.03, y + 0.008, z), (x + 0.034, y + 0.035, z)],
             [0.016, 0.015, 0.015, 0.014, 0.012], HIERRO, pasos=1, segmentos=5)
    # 6. Tirantes cortos en las esquinas (del pie de la punta a la barra) con su remache.
    for s_ in (-1, 1):
        b0 = BAST_PIES[0 if s_ < 0 else -1]
        b1 = b0 - s_ * 9.0
        x0, z0 = bast_punto(b0)
        x1, z1 = bast_punto(b1)
        a = (x0, bast_y(b0) - 0.42, z0)
        bq = (x1, bast_y(b1) - 0.005, z1)
        p.sweep([a, bq], [0.02, 0.02], HIERRO, segments=5)
        p.box(a[0] - 0.018, a[0] + 0.018, a[1] - 0.018, a[1] + 0.018, a[2] - 0.018, a[2] + 0.018, HIERRO)
    for i, g in enumerate(bast_ganchos()):
        encaje(f"Bastidor_Campanas: gancho {i + 1} (de −x a +x) en ({g[0]:+.3f}, {g[1]:.3f}, {g[2]:+.3f}) del bastidor; ahí va el origen "
               f"(el asa) de {CAMPANAS_ORDEN[i]}")
    encaje(f"Bastidor_Campanas: origen en el centro de su apoyo; pies sobre una circunferencia de r {BAST_R:.2f} con centro en z = {BAST_ZC:.2f}; "
           f"barra de {BAST_Y[0]:.2f} (puntas) a {BAST_Y[1]:.2f} (medio); bolas hasta {BAST_Y[1] + 0.17:.2f}")
    return p


CAMPANAS_ORDEN = ("Campana_B", "Campana_A", "Campana_B", "Campana_A", "Campana_B")


# ================================================================ Campanas
#
# Rasgos de las colgadas (det-campanas): 1) bronce; 2) hombro redondeado; 3) labio vuelto; 4) asa de corona; 5) badajo
# que asoma; 6) B con una banda en relieve; 7) A más estrecha; 8) origen en el asa (arriba). En la pintura miden
# ~0,43 de ancho y ~0,5 de alto con el asa, casi como la grande: el catálogo decía 0,30 y 0,36 de alto.

def _perfil_campana(R, Hb, yt, labio=1.1):
    """Perfil (r, y) de una campana de boca R y cuerpo Hb, con la corona a la altura yt (el cuerpo baja de yt a yt − Hb):
    hombro redondo, cintura algo cóncava, falda que se abre y labio grueso y vuelto (como las pintadas); por fuera del centro
    de arriba al labio y por dentro de vuelta. Sin tapas: es una malla cerrada."""
    return [(0.0, yt + 0.004), (0.4 * R, yt), (0.58 * R, yt - 0.035 * Hb), (0.645 * R, yt - 0.12 * Hb), (0.62 * R, yt - 0.3 * Hb),
            (0.64 * R, yt - 0.48 * Hb), (0.74 * R, yt - 0.68 * Hb), (0.9 * R, yt - 0.86 * Hb), (1.03 * R, yt - 0.95 * Hb),
            (labio * R, yt - Hb + 0.012), (labio * R, yt - Hb - 0.012), (0.95 * R, yt - Hb - 0.014), (0.86 * R, yt - 0.9 * Hb),
            (0.64 * R, yt - 0.62 * Hb), (0.53 * R, yt - 0.3 * Hb), (0.0, yt - 0.2 * Hb)]


def _corona(p, yt, alto, ancho, mat):
    """Asa de corona: dos arcos cruzados sobre el hombro, con la cima en yt + alto."""
    for eje in ("x", "z"):
        pts = []
        for i in range(5):
            a = math.pi * i / 4
            u = -ancho * math.cos(a)
            y = yt + alto * math.sin(a) * 0.86
            pts.append((u, y, 0.0) if eje == "x" else (0.0, y, u))
        p.sweep(pts, [0.017] * 5, mat, segments=4, smooth=True)
    p.lathe([(0.0, yt + alto - 0.03), (0.022, yt + alto - 0.015), (0.0, yt + alto + 0.002)], mat, segments=6)


def _badajo(p, y_fondo, R):
    p.sweep([(0.0, y_fondo + 0.3, 0.0), (0.0, y_fondo + 0.02, 0.0)], [0.015, 0.015], HIERRO, segments=5)
    p.lathe([(0.0, y_fondo - 0.035), (0.032, y_fondo - 0.02), (0.038, y_fondo + 0.005), (0.026, y_fondo + 0.04), (0.0, y_fondo + 0.05)],
            HIERRO, segments=6)


def campana(nombre, R, Hb, banda, semilla):
    p = piece(nombre)
    asa = 0.075
    yt = -asa
    p.lathe(_perfil_campana(R, Hb, yt), BRONCE, segments=10, smooth=True)
    _corona(p, yt, asa, 0.04, BRONCE)
    if banda:
        y = yt - 0.72 * Hb
        r = (0.74 * R + 0.88 * R) / 2 + 0.012
        p.lathe([(r - 0.012, y - 0.022), (r + 0.004, y - 0.016), (r + 0.004, y + 0.016), (r - 0.014, y + 0.022)], BRONCE, segments=10,
                cap=False)
    _badajo(p, yt - Hb - 0.03, R)
    encaje(f"{nombre}: origen en lo alto del asa; boca de Ø {2 * 1.1 * R:.2f} a {yt - Hb:.3f}; badajo hasta {yt - Hb - 0.065:.3f}")
    return p


def campana_a():
    return campana("Campana_A", 0.18, 0.39, False, 1501)


def campana_b():
    return campana("Campana_B", 0.215, 0.44, True, 1511)


# ================================================================ Pedestal y campana grande
#
# Pedestal (det-campana-pedestal): 1) basa moldurada en dos escalones; 2) fuste con cuatro paneles tallados de arco
# rebajado (campana, hojas, estrella, hoja); 3) cornisa con chaflán; 4) cara de arriba con un soporte de bronce; 5)
# aristas gastadas; 6) musgo en la basa; 7) cuatro caras distintas por su panel; 8) anilla de los hilos dorados en la
# cara +x (la que mira al pretil). Medido en la pintura: ~1,05 de alto hasta la cara de arriba (el catálogo decía 1,25).

PED_ALTO = 1.05


def _panel(p, cara, ancho, y0, y1, semilla, emblema):
    """Panel tallado en la cara `cara` (0 = −z, 1 = +x, 2 = +z, 3 = −x) del fuste de semiancho 0,25: moldura de arco
    rebajado y emblema en relieve."""
    h = 0.25
    yaw = {0: 0.0, 1: -90.0, 2: 180.0, 3: 90.0}[cara]
    p.push(0.0, 0.0, 0.0, yaw=yaw)
    zf = -h - 0.004
    w = ancho / 2
    yr = y1 - w * 0.55
    contorno = [(-w, y0), (w, y0), (w, yr)] + [(w * math.cos(a), yr + w * 0.55 * math.sin(a)) for a in (math.radians(v) for v in (45, 90, 135))] + [(-w, yr), (-w, y0)]
    p.sweep([(x, y, zf - 0.006) for (x, y) in contorno], [0.018] * len(contorno), PC, segments=3, smooth=False, caps=False)
    # Fondo del panel algo más oscuro y hundido (se lee tallado).
    losa_xy(p, [(-w + 0.02, y0 + 0.02), (w - 0.02, y0 + 0.02), (w - 0.02, yr), (0.0, y1 - 0.03), (-w + 0.02, yr)], zf + 0.002, zf + 0.02, PO,
            c=0.004, caras=(0,))
    yc = (y0 + y1) / 2
    if emblema == "campana":
        losa_xy(p, [(-0.03, yc + 0.08), (0.03, yc + 0.08), (0.05, yc + 0.0), (0.075, yc - 0.07), (-0.075, yc - 0.07), (-0.05, yc + 0.0)],
                zf - 0.02, zf + 0.002, PC, c=0.008, caras=(0,))
        losa_xy(p, [(-0.016, yc - 0.07), (0.016, yc - 0.07), (0.016, yc - 0.1), (-0.016, yc - 0.1)], zf - 0.016, zf + 0.002, PC, c=0.005, caras=(0,))
    elif emblema == "hoja":
        losa_xy(p, [(0.0, yc + 0.11), (0.05, yc + 0.04), (0.045, yc - 0.04), (0.0, yc - 0.1), (-0.045, yc - 0.04), (-0.05, yc + 0.04)],
                zf - 0.018, zf + 0.002, PC, c=0.008, caras=(0,))
        p.box(-0.006, 0.006, yc - 0.12, yc + 0.08, zf - 0.024, zf - 0.012, PO)
    elif emblema == "hojas":
        for s_ in (-1, 1):
            p.push(s_ * 0.035, yc, 0.0)
            losa_xy(p, [(0.0, 0.1), (s_ * 0.04, 0.03), (s_ * 0.03, -0.05), (0.0, -0.09), (-s_ * 0.02, -0.02)], zf - 0.018, zf + 0.002, PC, c=0.007,
                    caras=(0,))
            p.pop()
    else:
        pts = []
        for i in range(8):
            r = 0.085 if i % 2 == 0 else 0.035
            a = math.pi / 2 + math.pi * i / 4
            pts.append((r * math.cos(a), yc + r * math.sin(a)))
        for i in range(0, 8, 2):
            losa_xy(p, [(0.0, yc), pts[i - 1], pts[i], pts[(i + 1) % 8]], zf - 0.016, zf + 0.002, PC, c=0.005, caras=(0,))
    p.pop()


def pedestal_campana():
    p = piece("Pedestal_Campana")
    rng = random.Random(1601)
    # 1. Basa en dos escalones (algo enterrada) y moldura.
    sillar_redondo(p, -0.36, 0.36, -0.06, 0.1, -0.36, 0.36, P, r=0.035, abajo=0.0, azar=0.006, semilla=1602, sin=((0, -1, 0),))
    sillar_redondo(p, -0.32, 0.32, 0.1, 0.19, -0.32, 0.32, PM, r=0.03, abajo=0.01, azar=0.004, semilla=1603)
    # 2. Fuste de dos sillares con junta y el núcleo.
    sillar(p, -0.25, 0.25, 0.19, 0.58, -0.25, 0.25, P, b=0.028, bisel=("A", "vertical"), sin=("B",), azar=0.004, semilla=1604, mellas=1)
    sillar(p, -0.25, 0.25, 0.588, 0.86, -0.25, 0.25, P, b=0.028, bisel=("A", "vertical"), sin=("B",), azar=0.004, semilla=1605, mellas=1)
    _panel(p, 0, 0.3, 0.3, 0.76, 1606, "campana")
    _panel(p, 1, 0.3, 0.3, 0.76, 1607, "hojas")
    _panel(p, 2, 0.3, 0.3, 0.76, 1608, "estrella")
    _panel(p, 3, 0.3, 0.3, 0.76, 1609, "hoja")
    # 3. Cornisa con chaflán en dos piezas: moldura y losa de arriba.
    sillar_redondo(p, -0.3, 0.3, 0.86, 0.94, -0.3, 0.3, PC, r=0.03, abajo=0.012, azar=0.004, semilla=1610)
    sillar_redondo(p, -0.335, 0.335, 0.94, PED_ALTO, -0.335, 0.335, PC, r=0.04, abajo=0.012, azar=0.004, semilla=1611)
    # 4. Soporte de bronce: aro bajo donde asienta la boca de la campana.
    p.lathe([(0.2, PED_ALTO - 0.004), (0.25, PED_ALTO - 0.004), (0.255, PED_ALTO + 0.02), (0.24, PED_ALTO + 0.03), (0.21, PED_ALTO + 0.03),
             (0.2, PED_ALTO + 0.01)], BRONCE, segments=10, cap=False)
    # 8. Anilla de los hilos dorados en la cara +x de la cornisa.
    p.box(0.33, 0.35, 0.965, 1.025, -0.02, 0.02, BRONCE)
    anilla(p, (0.37, 0.995, 0.0), "z", 0.032, 0.02)
    # 6. Musgo en la basa.
    cojin_musgo(p, (-0.2, 0.19 - 0.006, -0.26), 0.12, 0.07, 0.03, 1612, fleco_hacia=(0.0, -1.0), fleco_largo=(0.04, 0.1))
    cojin_musgo(p, (0.3, 0.1 - 0.004, 0.18), 0.08, 0.12, 0.03, 1613)
    cojin_musgo(p, (0.05, -0.02, 0.4), 0.18, 0.08, 0.04, 1614)
    encaje(f"Pedestal_Campana: cara de arriba a {PED_ALTO:.2f}; Campana_Grande con su origen (la boca) en (0, {PED_ALTO + 0.03:.2f}, 0); anilla de "
           f"los hilos dorados en (0,37, 0,995, 0) (cara +x local); basa de 0,72 enterrada 6 cm")
    return p


def campana_grande():
    # Rasgos (det-campana-pedestal): 1) bronce más claro; 2) asa de corona; 3) banda decorada con hojas; 4) labio grueso
    # vuelto; 5) badajo; 6) anilla para los hilos dorados; 7) asienta en el soporte del pedestal; 8) origen en su boca.
    p = piece("Campana_Grande")
    R, Hb = 0.235, 0.48
    yt = Hb + 0.014
    perfil = [(r, y + Hb + 0.014) for (r, y) in _perfil_campana(R, Hb, 0.0, labio=1.1)]
    p.lathe(perfil, "BronceClaro", segments=11, smooth=True)
    _corona(p, yt, 0.09, 0.05, "BronceClaro")
    # 3. Banda con hojas en relieve a media altura y un cordón arriba.
    yb = yt - 0.62 * Hb
    rb = 0.71 * R + 0.012
    p.lathe([(rb - 0.012, yb - 0.035), (rb + 0.006, yb - 0.028), (rb + 0.006, yb + 0.028), (rb - 0.012, yb + 0.035)], BRONCE, segments=12,
            cap=False)
    for k in range(8):
        a = 2 * math.pi * k / 8
        c, s = math.cos(a), math.sin(a)
        r0 = rb + 0.004
        pts = []
        for (u, v) in ((0.0, 0.032), (0.018, 0.0), (0.0, -0.03), (-0.018, 0.0)):
            for dr in (0.0, 0.014):
                pts.append(((r0 + dr * (1 - abs(u) / 0.02 * 0.5)) * c - u * s, yb + v, (r0 + dr * (1 - abs(u) / 0.02 * 0.5)) * s + u * c))
        casco(p, pts, "BronceClaro")
    yc = yt - 0.12 * Hb
    p.lathe([(0.64 * R, yc - 0.012), (0.67 * R + 0.012, yc - 0.006), (0.67 * R + 0.012, yc + 0.006), (0.64 * R, yc + 0.012)], BRONCE,
            segments=12, cap=False)
    _badajo(p, 0.07, R)
    # 6. Anilla de los hilos dorados, en el hombro hacia +x.
    anilla(p, (0.6 * R + 0.035, yt - 0.03, 0.0), "z", 0.03, 0.018)
    encaje(f"Campana_Grande: origen en la boca (Ø {2 * 1.1 * R:.2f}); alto {yt + 0.09:.2f} con el asa; anilla de los hilos dorados en "
           f"({0.6 * R + 0.035:.3f}, {yt - 0.03:.3f}, 0) — es el punto de salida de los tres hilos")
    return p


# ================================================================ Refugios de piedra
#
# Refugio del este, A (det-refugio-este; pintura de x 995–1165, y 600–730), lo que lo hace reconocible:
#  1. Arco rebajado de dovelas grandes y desiguales: luz de 1,45, arranque a 0,80 y flecha de 0,62 (intradós a 1,42).
#     El vano está DESCENTRADO: su jamba izquierda es la cara de dentro del costado izquierdo (se ve el derrame largo).
#  2. Muros de sillares toscos de 0,4 en hiladas desiguales, sillares pasantes y casi cúbicos.
#  3. Techo de losas planas con musgo y fleco.
#  4. Fondo interior de sillar (lo alumbra el farol).
#  5. Costado izquierdo más bajo, con la esquina derrumbada: un murete de dos hiladas a la izquierda y piedras caídas.
#  6. Ventanillo ciego en el dorso: hueco tapiado con piedra oscura, alféizar y dintel claros.
#  7. Suelo interior de losas, a ras.
#  8. Gancho en la clave para Farol_Colgante.
#  9. Dorso de sillar entero (machones pasantes por las dos caras).
# 10. Piedras sueltas al pie y estribo bajo escalonado a la derecha del vano.

REF_T = 0.40


def arco_rebajado(p, xc, ys, a, f, rosca, z0, z1, semilla, n=9, mat=PC, otro=P, caras=(0, 1), faltan=(), desigual=0.06, rosca_v=None,
                  desfase=0.0, clave_sale=0.06):
    """Arco rebajado (semielipse de semiluz a y flecha f) de n dovelas, en el plano x–y de z0 a z1, con la rosca `rosca` en
    los riñones y `rosca_v` en la clave. Devuelve la función x_trasdós(y) (para enjutas y rellenos)."""
    rng = random.Random(semilla * 37 + 1)
    rv = rosca if rosca_v is None else rosca_v
    kv = rv / rosca

    def f_arc(ps, d, z):
        return (xc + (a + d) * math.cos(ps), ys + (f + d * kv) * math.sin(ps), z)
    paso = math.pi / n
    cortes = [min(max(paso * (i + desfase) + paso * rng.uniform(-0.12, 0.12), 0.0), math.pi) if 0 < i < n else paso * i for i in range(n + 1)]
    if desfase:
        cortes = [0.0] + [paso * (i + desfase) for i in range(n - 1)] + [math.pi]
        cortes = sorted(min(max(c + paso * rng.uniform(-0.1, 0.1) * (0 < k < len(cortes) - 1), 0.0), math.pi) for k, c in enumerate(cortes))
    for i in range(len(cortes) - 1):
        if i in faltan:
            continue
        clave = abs((cortes[i] + cortes[i + 1]) / 2 - math.pi / 2) < paso / 2
        ro = rosca + (clave_sale if clave else rng.uniform(-desigual * 0.5, desigual))
        zs = rng.uniform(0.0, 0.03) + (0.03 if clave else 0.0)
        bloque_f(p, f_arc, cortes[i] + 0.008, cortes[i + 1] - 0.008, -0.01, ro, z0 - zs, z1 + zs * 0.5,
                 mat if (clave or rng.random() < 0.7) else otro, c=0.04, du=0.04 / a, dv=0.04, caras=caras,
                 mella=(0, rng.choice((0, 2)), 1) if rng.random() < 0.45 else None, azar=0.008, rng=rng)
    A, F = a + rosca, f + rv

    def ext(y):
        dy = (y - ys) / F
        return A * math.sqrt(max(0.0, 1.0 - dy * dy)) if dy < 1.0 else 0.0
    return ext


def enjuta(p, xc, ext, lado, x_muro, ys, ytop, z0, z1, semilla, hiladas, mat=P):
    """Piedras de enjuta entre el trasdós del arco y el muro (lado +1 a la derecha, −1 a la izquierda)."""
    rng = random.Random(semilla)
    for k, (ya, yb) in enumerate(zip(hiladas, hiladas[1:])):
        if yb > ytop + 1e-6:
            yb = ytop
        if yb - ya < 0.06:
            continue
        xa, xb = xc + lado * (ext(ya) + 0.012), xc + lado * (ext(yb) + 0.012)
        borde = x_muro
        if lado * (borde - max(xa, xb, key=lambda v: lado * v)) < 0.08:
            continue
        poli = [(xa, ya + 0.006), (xb, yb - 0.006), (borde, yb - 0.006), (borde, ya + 0.006)]
        losa_xy(p, poli, z0 - rng.uniform(0.0, 0.015), z1 + rng.uniform(0.0, 0.01), PM if rng.random() < 0.3 else mat, c=0.035)


def techo_losas(p, x0, x1, z0, z1, y0, y1, semilla, nx=4, nz=4, quitar=(), musgos=4, fleco_lados=("S", "N")):
    rng = random.Random(semilla)
    xs = [x0] + sorted(x0 + (x1 - x0) * (i + rng.uniform(-0.15, 0.15)) / nx for i in range(1, nx)) + [x1]
    zs = [z0] + sorted(z0 + (z1 - z0) * (i + rng.uniform(-0.15, 0.15)) / nz for i in range(1, nz)) + [z1]
    for i in range(nx):
        for j in range(nz):
            if (i, j) in quitar:
                continue
            poli = [(xs[i] + 0.012, zs[j] + 0.012), (xs[i + 1] - 0.012, zs[j] + 0.012), (xs[i + 1] - 0.012, zs[j + 1] - 0.012), (xs[i] + 0.012, zs[j + 1] - 0.012)]
            poli = [(x + rng.uniform(-0.02, 0.02), z + rng.uniform(-0.02, 0.02)) for (x, z) in poli]
            dy = rng.uniform(-0.015, 0.012)
            prisma(p, poli, y0 + dy, y1 + dy, PC if rng.random() < 0.45 else PM, b=0.03, abajo=0.012, sin=())
    for k in range(musgos):
        cojin_musgo(p, (rng.uniform(x0 + 0.3, x1 - 0.3), y1 - 0.01, rng.uniform(z0 + 0.3, z1 - 0.3)), rng.uniform(0.18, 0.3), rng.uniform(0.14, 0.24),
                    0.06, semilla + 10 + k)
    for k, lado in enumerate(fleco_lados):
        zf = z0 - 0.01 if lado == "S" else z1 + 0.01
        xa = rng.uniform(x0 + 0.1, x1 - 0.9)
        cojin_musgo(p, (xa + 0.3, y1 - 0.01, zf + (0.12 if lado == "S" else -0.12)), 0.28, 0.12, 0.05, semilla + 30 + k,
                    fleco_hacia=(0.0, -1.0 if lado == "S" else 1.0), fleco_largo=(0.08, 0.2))


def suelo_losas(p, x0, x1, z0, z1, semilla, nx=3, nz=3, y1=0.0):
    rng = random.Random(semilla)
    xs = [x0] + sorted(x0 + (x1 - x0) * (i + rng.uniform(-0.2, 0.2)) / nx for i in range(1, nx)) + [x1]
    zs = [z0] + sorted(z0 + (z1 - z0) * (i + rng.uniform(-0.2, 0.2)) / nz for i in range(1, nz)) + [z1]
    for i in range(nx):
        for j in range(nz):
            poli = [(xs[i] + 0.01, zs[j] + 0.01), (xs[i + 1] - 0.01, zs[j] + 0.01), (xs[i + 1] - 0.01, zs[j + 1] - 0.01), (xs[i] + 0.01, zs[j + 1] - 0.01)]
            prisma(p, poli, y1 - 0.1, y1 + rng.uniform(-0.006, 0.003), LOSA if rng.random() < 0.7 else PM, b=0.018)


def muro_z(p, x, z0, z1, hiladas, semilla, grueso=REF_T, tope=None, largo=(0.46, 0.7), mellas=0.55):
    """Muro de sillares pasantes a lo largo de z (de z0 a z1), centrado en x."""
    p.push(x, 0.0, (z0 + z1) / 2, yaw=90.0)
    L = (z1 - z0) / 2
    # Con yaw 90, x local = −z del refugio: la hilada va de −L (z1) a +L (z0).
    machon(p, -L, L, hiladas, -grueso / 2, grueso / 2, semilla, largo=largo, mat=P, mellas=mellas, azar=0.012, b=0.04, bisel=("A", "vertical"),
           tope=(lambda k: None if tope(k) is None else (-(tope(k)[1] - (z0 + z1) / 2), -(tope(k)[0] - (z0 + z1) / 2))) if tope else None)
    p.pop()


def muro_x(p, z, x0, x1, hiladas, semilla, grueso=REF_T, tope=None, largo=(0.46, 0.72), mellas=0.55):
    machon(p, x0, x1, hiladas, z - grueso / 2, z + grueso / 2, semilla, largo=largo, mat=P, mellas=mellas, azar=0.012, b=0.04, tope=tope,
           bisel=("A", "vertical"))


def caidas(p, sitios, semilla):
    rng = random.Random(semilla)
    for k, (x, z, w) in enumerate(sitios):
        p.push(x, -0.06, z, yaw=rng.uniform(-40, 40))
        sillar(p, -w / 2, w / 2, 0.0, w * rng.uniform(0.55, 0.75), -w * 0.38, w * 0.38, P if k % 2 else PM, b=0.035, bisel=("todo",), sin=("B",),
               azar=0.02, semilla=semilla * 3 + k, mellas=2)
        p.pop()


def ventanillo_ciego(p, x0, x1, y0, y1, z_cara, semilla):
    """Ventanillo tapiado en una cara que mira a +z (z_cara): relleno oscuro metido 12 cm, alféizar y dintel claros."""
    rng = random.Random(semilla)
    zr = z_cara - 0.12
    for k in range(2):
        ya = y0 + (y1 - y0) * k / 2 + 0.006
        yb = y0 + (y1 - y0) * (k + 1) / 2 - 0.006
        xm = x0 + (x1 - x0) * rng.uniform(0.35, 0.65)
        for (xa, xb) in ((x0 + 0.006, xm - 0.006), (xm + 0.006, x1 - 0.006)):
            sillar(p, xa, xb, ya, yb, z_cara - REF_T + 0.03, zr, PO, b=0.02, bisel=("N", "vertical"), sin=(), azar=0.006, semilla=semilla + k * 7 + int(xa * 100))
    sillar_redondo(p, x0 - 0.08, x1 + 0.08, y0 - 0.08, y0, z_cara - 0.2, z_cara + 0.08, PC, r=0.025, abajo=0.008, azar=0.004, semilla=semilla + 31)


def gancho_techo(p, x, y_techo, z, largo=0.12):
    p.box(x - 0.05, x + 0.05, y_techo - 0.015, y_techo + 0.01, z - 0.05, z + 0.05, HIERRO)
    yp = y_techo - largo
    tubo(p, [(x, y_techo, z), (x, yp + 0.05, z), (x, yp + 0.005, z + 0.012), (x + 0.028, yp + 0.004, z), (x + 0.03, yp + 0.03, z)],
         [0.016, 0.016, 0.015, 0.014, 0.012], HIERRO, pasos=2, segmentos=5)
    return (x, yp, z)


REFA_ARCO = dict(xc=-0.205, a=0.725, ys=0.80, f=0.62, rosca=0.40, rosca_v=0.32)
REFA_D = 0.9                     # medio fondo: el frente está 0,9 por delante del origen (fondo 1,8; ver la cabecera del refugio)
REFA_ANILLOS = [  # bóveda que baja hacia el fondo: (z0, z1, flecha del intradós, rosca en la clave)
    (-0.48, 0.0, 0.50, 0.28),
    (0.0, 0.5, 0.40, 0.24),
    (0.5, 0.9, 0.32, 0.22),
]
REFA_SITIOS = {  # mobiliario en ejes del refugio A (posición, giro respecto al refugio), medido sobre la pintura
    "Alfombra": ((-0.42, 0.0, -1.27), 50.0),
    "Jergon": ((0.02, 0.0, -0.26), -90.0),
    "Fardo_Mantas": ((-0.58, 0.0, -0.6), 0.0),
    "Tinaja_Planta": ((0.32, 0.0, -0.95), 0.0),
    "Caja_Madera": ((-0.55, 0.0, 0.22), 8.0),
}


def relleno_curvo(p, z0, z1, xa, xb, capas, techo, semilla, largo=0.5):
    """Piedras de xa a xb en capas [(y0, y1)], con la cara de arriba de cada una cortada por techo(x) (un tímpano bajo un
    arco). Cada piedra es un polígono convexo en x–y, de z0 a z1."""
    rng = random.Random(semilla)
    for k, (y0, y1) in enumerate(capas):
        cs = cortes_arco(rng, xa, xb, largo, desfase=0.5 if k % 2 else 0.0)
        for i in range(len(cs) - 1):
            u0, u1 = cs[i] + (0.007 if i else 0.0), cs[i + 1] - (0.007 if i < len(cs) - 2 else 0.0)
            um = (u0 + u1) / 2
            t0, tm, t1 = (min(y1, techo(u)) - 0.006 for u in (u0, um, u1))
            if max(t0, tm, t1) - y0 < 0.06:
                continue
            poli = [(u0, y0 + 0.006), (u1, y0 + 0.006), (u1, max(t1, y0 + 0.02)), (um, max(tm, y0 + 0.02)), (u0, max(t0, y0 + 0.02))]
            losa_xy(p, poli, z0 - rng.uniform(0.0, 0.012), z1 + rng.uniform(0.0, 0.012), PM if rng.random() < 0.3 else P, c=0.035)


def refugio_piedra_a():
    # El refugio pintado es un nicho abovedado: el arco del frente cubre los dos machones enteros y por encima no hay muro
    # (solo verde y, detrás, el pretil del anillo). Con 2,4 m de fondo la cubierta asomaba ~40 px por encima del arco y
    # tapaba ese pretil: el fondo es de 1,8 y la bóveda baja hacia atrás en anillos (1,74 → 1,58 → 1,44 → 1,34 de
    # cumbrera), cada uno con su losa plana. Así, desde la cámara de la pintura, todo queda detrás del arco del frente.
    p = piece("Refugio_Piedra_A")
    ar = REFA_ARCO
    xc, a, ys, f, rosca, rv = ar["xc"], ar["a"], ar["ys"], ar["f"], ar["rosca"], ar["rosca_v"]
    xl, xr = xc - a, xc + a                     # jambas del vano: −0,93 y +0,52
    xo_l, xo_r = xl - rosca, xr + rosca         # caras de fuera de los costados: −1,33 y +0,92
    D = REFA_D
    rng = random.Random(1700)
    # 2. Costados de sillares toscos hasta el arranque (el izquierdo es el machón pintado de 0,45).
    muro_z(p, (xo_l + xl) / 2, -D, D, [0.0, 0.42, ys], 1701, grueso=rosca, largo=(0.42, 0.66))
    muro_z(p, (xr + xo_r) / 2, -D, D, [0.0, 0.4, ys], 1702, grueso=rosca, largo=(0.42, 0.66))
    # 1. Arco del frente: ocho dovelas grandes y claras que salen 4 cm.
    arco_rebajado(p, xc, ys, a, f, rosca, -D - 0.04, -D + 0.42, 1704, n=8, rosca_v=rv)
    # 3. Bóveda que baja hacia atrás, en anillos de dovelas a matajunta; en el primero falta una dovela del riñón
    #    izquierdo (la esquina derrumbada, 5). Una losa plana con musgo en la cumbrera de cada anillo.
    for k, (za, zb, fk, rk) in enumerate(REFA_ANILLOS):
        arco_rebajado(p, xc, ys, a, fk, rosca - 0.03, za + 0.008, zb - 0.008, 1715 + k * 11, n=7 if k % 2 == 0 else 8, mat=P, otro=PM,
                      caras=(0, 1), faltan=(6,) if k == 0 else (), desigual=0.04, rosca_v=rk, desfase=0.5 if k % 2 == 0 else 0.0, clave_sale=0.02)
        yt = ys + fk + rk
        w = 0.4 + rng.uniform(-0.04, 0.04)
        dx = rng.uniform(-0.04, 0.04)
        prisma(p, [(xc - w + dx, za + 0.02), (xc + w + dx, za + 0.02), (xc + w + dx, zb + (0.1 if k == 2 else -0.0)), (xc - w + dx, zb + (0.1 if k == 2 else 0.0))],
               yt - 0.05, yt + 0.07 + rng.uniform(-0.01, 0.01), PC if k != 1 else PM, b=0.03, abajo=0.01, sin=())
        cojin_musgo(p, (xc + rng.uniform(-0.2, 0.2), yt + 0.065, (za + zb) / 2), 0.22, 0.14, 0.05, 1720 + k,
                    fleco_hacia=(0.0, 1.0) if k == 2 else None, fleco_largo=(0.08, 0.2))
    an = math.radians(155)
    cojin_musgo(p, (xc + (a + 0.25) * math.cos(an), ys + 0.5 * math.sin(an) + 0.05, -0.25), 0.16, 0.18, 0.05, 1709)
    for k, (ps, z) in enumerate(((50, -0.25), (130, 0.25), (35, 0.7))):
        an = math.radians(ps)
        fk, rk = REFA_ANILLOS[min(k, 2)][2:]
        cojin_musgo(p, (xc + (a + rosca - 0.03) * math.cos(an), ys + (fk + rk) * math.sin(an) - 0.03, z), 0.18, 0.2, 0.05, 1723 + k)
    cojin_musgo(p, (xc + 0.15, ys + f + rv + 0.02, -D + 0.25), 0.24, 0.12, 0.05, 1726, fleco_hacia=(0.0, -1.0), fleco_largo=(0.08, 0.2))
    # 9, 6. Dorso: el anillo de atrás enmarca un tímpano de sillares (arco ciego) con el ventanillo tapiado.
    za, zb = REFA_ANILLOS[-1][0], D
    fb = REFA_ANILLOS[-1][2]
    techo = lambda x: ys + fb * math.sqrt(max(0.0, 1.0 - ((x - xc) / a) ** 2)) - 0.005  # noqa: E731
    zm, gz = (za + 0.02 + zb - 0.02) / 2, zb - za - 0.04
    yv0, yv1 = 0.42, 0.76
    muro_x(p, zm, xl, xr, [0.0, yv0], 1707, grueso=gz, largo=(0.36, 0.56))
    muro_x(p, zm, xl, xc - 0.19, [yv0, yv1], 1708, grueso=gz, largo=(0.3, 0.5))
    muro_x(p, zm, xc + 0.19, xr, [yv0, yv1], 1712, grueso=gz, largo=(0.3, 0.5))
    ventanillo_ciego(p, xc - 0.18, xc + 0.18, yv0, yv1, zb - 0.02, 1710)
    sillar_redondo(p, xc - 0.28, xc + 0.28, yv1 + 0.006, yv1 + 0.13, za + 0.04, zb + 0.03, PC, r=0.025, abajo=0.008, azar=0.004, semilla=1711)
    relleno_curvo(p, za + 0.02, zb - 0.02, xl, xc - 0.29, [(yv1, yv1 + 0.14)], techo, 1713, largo=0.4)
    relleno_curvo(p, za + 0.02, zb - 0.02, xc + 0.29, xr, [(yv1, yv1 + 0.14)], techo, 1716, largo=0.4)
    relleno_curvo(p, za + 0.02, zb - 0.02, xl, xr, [(yv1 + 0.14, ys + fb)], techo, 1714, largo=0.45)
    # 10. Estribo bajo y escalonado a la derecha del vano (pintado de 0,8) y piedras sueltas al pie.
    muro_z(p, xo_r + 0.205, -D, -0.3, [0.0, 0.4, 0.8], 1717, grueso=0.41, largo=(0.3, 0.45))
    muro_z(p, xo_r + 0.205, -0.3, 0.25, [0.0, 0.42], 1719, grueso=0.41, largo=(0.3, 0.45))
    cojin_musgo(p, (xo_r + 0.2, 0.8 - 0.01, -D + 0.3), 0.16, 0.2, 0.04, 1730, fleco_hacia=(1.0, 0.0), fleco_largo=(0.05, 0.14))
    # 5. Murete derrumbado a la izquierda (x −1,72…−1,33), losa caída y piedras caídas.
    muro_z(p, xo_l - 0.2, -D, -0.25, [0.0, 0.26, 0.46], 1718, tope=lambda k: [(-D, -0.25), (-D + 0.12, -0.42)][k], largo=(0.28, 0.42))
    p.push(xo_l - 0.12, 0.0, 0.05, yaw=25.0)
    prisma(p, [(-0.24, -0.2), (0.26, -0.22), (0.22, 0.2), (-0.26, 0.18)], 0.0, 0.11, PC, b=0.03, abajo=0.01, sin=())
    p.pop()
    caidas(p, [(-1.55, -1.25, 0.36), (-1.05, -1.32, 0.3), (1.45, -1.2, 0.3), (-1.5, 0.55, 0.32)], 1721)
    # 7. Suelo interior de losas (bajo el arco y dentro).
    suelo_losas(p, xl, xr, -D, za + 0.02, 1722, nx=2, nz=3)
    # 8. Gancho en la clave del arco del frente (algo a la derecha, como el farol pintado).
    g = gancho_techo(p, xc + 0.08, ys + f - 0.004, -D + 0.2)
    for k, (x, y, z) in enumerate(((xr + 0.1, 0.4, -D - 0.02), (xo_l + 0.15, 0.0, -D - 0.08), (0.4, 0.0, D + 0.1), (-0.8, 0.0, D + 0.08))):
        cojin_musgo(p, (x, y - 0.01, z), 0.16, 0.1, 0.04, 1731 + k, fleco_hacia=(0.0, -1.0) if z < 0 else None, fleco_largo=(0.04, 0.12))
    encaje(f"Refugio_Piedra_A: origen en el centro de la planta (de x {xo_l - 0.4:+.2f} a {xo_r + 0.41:+.2f} con el murete y el estribo; z ±{D:.2f}); "
           f"FRENTE A {D:.2f} POR DELANTE DEL ORIGEN (el plano decía 1,2: con fondo 1,8 el origen va en (+6,64, −0,40, −10,01)); vano y "
           f"bóveda de x {xl:+.2f} a {xr:+.2f} (luz {2 * a:.2f}), arranque a {ys:.2f}, intradós a {ys + f:.2f}, arco del frente hasta "
           f"{ys + f + rv + 0.06:.2f}; la bóveda baja a {ys + REFA_ANILLOS[-1][2] + REFA_ANILLOS[-1][3]:.2f} detrás; suelo a 0,00")
    encaje(f"Refugio_Piedra_A: Farol_Colgante (+ _Vidrio) con su origen en el gancho de la clave ({g[0]:+.3f}, {g[1]:.3f}, {g[2]:+.3f}), giro 0")
    for n, (q, gi) in REFA_SITIOS.items():
        encaje(f"Refugio_Piedra_A: {n} en ({q[0]:+.2f}, {q[1]:.2f}, {q[2]:+.2f}), giro {gi:+.0f}° respecto al refugio")
    return p, g


def refugio_piedra_b():
    # Los de A cambiando: sin arco, puerta adintelada con un dintel grande; lona granate tendida delante sobre dos palos;
    # techo de losas a un agua (baja hacia atrás); muros enteros, sin derrumbe; ventanillo ciego en el dorso.
    p = piece("Refugio_Piedra_B")
    rng = random.Random(1801)
    W, D, T = 1.2, 1.0, 0.38
    yf, yb = 1.62, 1.42                 # techo por dentro: delante y detrás
    xa, xb, yd = -0.62, 0.28, 1.2       # puerta: de xa a xb, alta yd
    hil = [0.0, 0.38, 0.8, yd, yf]
    # Costados (entre el frente y el dorso), con un remate en cuña bajo el techo inclinado.
    for lado in (-1, 1):
        muro_z(p, lado * (W - T / 2), -D + T, D - T, [0.0, 0.38, 0.8, 1.2, yb], 1802 + (lado > 0))
        losa_xy_z(p, lado * (W - T / 2), T, -D + T, D - T, yb, yf - (yf - yb) * T / (2 * D), yb, PM)
    # Frente: jambas y dintel.
    zf = -D + T / 2
    muro_x(p, zf, -W, xa, hil[:4], 1804, largo=(0.24, 0.44))
    muro_x(p, zf, xb, W, hil[:4], 1805, largo=(0.3, 0.5))
    sillar(p, xa - 0.22, xb + 0.2, yd + 0.006, yd + 0.3, -D - 0.02, -D + T + 0.01, PC, b=0.04, bisel=("todo",), sin=(), azar=0.01, semilla=1806, mellas=1)
    muro_x(p, zf, -W, xa - 0.23, [yd, yf], 1807, largo=(0.3, 0.5))
    muro_x(p, zf, xb + 0.21, W, [yd, yf], 1808, largo=(0.3, 0.5))
    muro_x(p, zf, xa - 0.21, xb + 0.19, [yd + 0.31, yf], 1809, largo=(0.3, 0.45))
    # Dorso con el ventanillo ciego.
    zt = D - T / 2
    muro_x(p, zt, -W, W, [0.0, 0.42, 0.74], 1810)
    muro_x(p, zt, -W, -0.22, [0.74, 1.1], 1811)
    muro_x(p, zt, 0.22, W, [0.74, 1.1], 1812)
    ventanillo_ciego(p, -0.2, 0.2, 0.74, 1.1, D, 1813)
    muro_x(p, zt, -W, W, [1.1, yb], 1814)
    # Techo a un agua: losas inclinadas (de yf + 0,14 delante a yb + 0,14 detrás).
    pend = (yf - yb) / (2 * D)
    for i in range(4):
        for j in range(3):
            x0 = -W - 0.1 + (2 * W + 0.2) * i / 4 + 0.012
            x1 = -W - 0.1 + (2 * W + 0.2) * (i + 1) / 4 - 0.012
            z0 = -D - 0.12 + (2 * D + 0.24) * j / 3 + 0.012
            z1 = -D - 0.12 + (2 * D + 0.24) * (j + 1) / 3 - 0.012
            dy = rng.uniform(-0.012, 0.012)
            losa_inclinada(p, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], lambda x, z, d0=dy: yf + 0.13 + d0 - pend * (z + D), 0.14,
                           PC if rng.random() < 0.45 else PM)
    for k in range(4):
        z = rng.uniform(-0.7, 0.7)
        cojin_musgo(p, (rng.uniform(-0.9, 0.9), yf + 0.11 - pend * (z + D), z), 0.24, 0.18, 0.05, 1820 + k)
    # Lona granate tendida del muro a dos palos, con su comba, y vientos a dos estacas.
    palos = [(-1.0, -1.95), (0.65, -1.95)]
    for k, (x, z) in enumerate(palos):
        tubo(p, [(x, -0.15, z), (x + 0.02 * (k - 0.5), 0.7, z), (x, 1.36, z)], [0.04, 0.035, 0.032], MAD, pasos=1, segmentos=6)
        p.lathe([(0.0, 1.34), (0.045, 1.36), (0.04, 1.4), (0.0, 1.42)], MAD, center=(x, 0.0, z), segments=6)
        maroma(p, (x, 1.33, z), (x + (-0.35 if k == 0 else 0.35), 0.02, z - 0.55), comba=0.03, grosor=0.016, mat=MAD)
        p.box(x + (-0.35 if k == 0 else 0.35) - 0.025, x + (-0.35 if k == 0 else 0.35) + 0.025, -0.1, 0.08, z - 0.575, z - 0.525, MAD)
    nx, nz = 7, 5
    verts = []
    for j in range(nz + 1):
        t = j / nz
        for i in range(nx + 1):
            s_ = i / nx
            x = -1.1 + 1.85 * s_
            z = -D - 0.02 + (palos[0][1] - (-D - 0.02)) * t
            y = 1.5 + (1.37 - 1.5) * t - 0.1 * math.sin(math.pi * t) * (0.6 + 0.4 * math.sin(math.pi * s_)) - 0.05 * math.sin(math.pi * s_) * t
            if j == nz:
                y -= 0.04 * math.sin(math.pi * s_ * 2) ** 2
            verts.append((x, y, z))
    caras = [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(nz) for i in range(nx)]
    lamina(p, verts, caras, TGRANATE, (-0.2, 3.0, -1.4), normal_up=0.2)
    # Listón donde se clava la lona al muro.
    p.box(-1.12, 0.77, 1.48, 1.54, -D - 0.06, -D - 0.0, MAD)
    suelo_losas(p, -W + T, W - T, -D, D - T, 1830, nx=3, nz=3)
    caidas(p, [(1.45, -0.5, 0.3), (-1.4, 0.7, 0.34)], 1831)
    for k, (x, z) in enumerate(((-0.9, -D - 0.06), (1.0, D + 0.06), (-1.25, 0.2))):
        cojin_musgo(p, (x, -0.01, z), 0.18, 0.1, 0.04, 1840 + k)
    encaje(f"Refugio_Piedra_B: origen en el centro de la planta ({2 * W:.2f} × {2 * D:.2f}, lona hasta z = {palos[0][1] - 0.6:.2f}); puerta "
           f"adintelada de x {xa:+.2f} a {xb:+.2f}, alta {yd:.2f}; techo a un agua de {yf:.2f} (delante) a {yb:.2f}; suelo a 0,00")
    return p


def losa_xy_z(p, x, grueso, z0, z1, y0, y_del, y_det, mat):
    """Piedra de remate en cuña sobre un costado (a lo largo de z) bajo un techo inclinado."""
    pts = []
    for dx in (-grueso / 2, grueso / 2):
        pts += [(x + dx, y0, z0), (x + dx, y0, z1), (x + dx, y_del, z0 + 0.0), (x + dx, y_det, z1)]
    casco(p, pts, mat)


def refugio_piedra_c():
    # Los de A cambiando: medio derrumbado, con el costado derecho caído y remendado con tablas; techo de tablas con
    # musgo (a un agua, hacia la derecha); arco de medio punto más ancho y simétrico; más ancho (3,0).
    p = piece("Refugio_Piedra_C")
    rng = random.Random(1901)
    W, D, T = 1.5, 1.1, 0.40
    y_t = 1.62
    xc, a, ys, f, rosca = -0.15, 0.68, 0.72, 0.52, 0.28
    hil = [0.0, 0.4, ys, 1.12, 1.38, y_t]
    # Costado izquierdo entero.
    muro_z(p, -W + T / 2, -D, D - T, hil, 1902)
    # Costado derecho caído: solo dos hiladas rotas, y las tablas que lo tapan.
    muro_z(p, W - T / 2, -D, D - T, [0.0, 0.36, 0.62], 1903, tope=lambda k: [(-D, D - T), (-D + 0.3, 0.2)][k], mellas=0.9)
    # Frente: jambas, arco y enjutas; la de la derecha, rota en escalones.
    z0, z1 = -D, -D + T
    muro_x(p, -D + T / 2, -W + T, xc - a, [0.0, 0.4, ys], 1904, largo=(0.2, 0.4))
    muro_x(p, -D + T / 2, xc + a, W - T, [0.0, 0.4, ys], 1905, largo=(0.2, 0.4))
    ext = arco_rebajado(p, xc, ys, a, f, rosca, z0 - 0.02, z1, 1906, n=9, faltan=(0,))
    enjuta(p, xc, ext, -1, -W + T - 0.01, ys, y_t, z0, z1, 1907, [ys, 1.05, 1.35, y_t])
    enjuta(p, xc, ext, 1, W - T + 0.02, ys, 1.0, z0, z1, 1908, [ys, 1.0])
    # Dorso entero con el ventanillo ciego, roto a la derecha.
    zb = D - T / 2
    muro_x(p, zb, -W, W, [0.0, 0.42, 0.78], 1909)
    muro_x(p, zb, -W, -0.62, [0.78, 1.12], 1910)
    muro_x(p, zb, -0.18, 0.7, [0.78, 1.12], 1911)
    ventanillo_ciego(p, -0.6, -0.2, 0.78, 1.12, D, 1912)
    muro_x(p, zb, -W, 0.55, [1.12, 1.38, y_t - 0.08], 1913, tope=lambda k: [(-W, 0.55), (-W, -0.4)][k])
    # Remiendo de tablas en el costado derecho: tablas de pie sobre dos travesaños, con clavos.
    xr = W - T / 2 + 0.05
    for k in range(9):
        z = -D + 0.45 + k * 0.165 + rng.uniform(-0.01, 0.01)
        alto = 1.45 + rng.uniform(-0.12, 0.08) - 0.12 * (k / 8)
        p.push(xr + rng.uniform(-0.01, 0.01), 0.0, z, yaw=rng.uniform(-2, 2))
        sillar(p, -0.016, 0.016, -0.05, alto, -0.075, 0.075, MADG if k % 3 else MAD, b=0.008, bisel=("A", "vertical"), sin=("B",), azar=0.006,
               semilla=1920 + k)
        p.pop()
    for y in (0.35, 1.15):
        p.push(xr + 0.04, 0.0, -D + 0.45 + 0.66, yaw=90.0 + rng.uniform(-3, 3))
        sillar(p, -0.78, 0.78, y - 0.05, y + 0.05, -0.018, 0.018, MAD, b=0.008, bisel=("todo",), sin=(), azar=0.006, semilla=1930 + int(y * 10))
        p.pop()
        for k in range(0, 9, 2):
            z = -D + 0.45 + k * 0.165
            p.box(xr + 0.055, xr + 0.07, y - 0.015, y + 0.015, z - 0.015, z + 0.015, HIERRO)
    # Techo de tablas a un agua (baja hacia +x) sobre tres vigas, con musgo.
    def y_viga(x):
        return y_t + 0.16 - 0.34 * (x + W + 0.1) / (2 * W + 0.22)
    for k, z in enumerate((-D + 0.25, 0.0, D - 0.25)):
        tubo(p, [(-W - 0.1, y_viga(-W - 0.1), z), (W + 0.12, y_viga(W + 0.12), z)], [0.07, 0.065], MAD, pasos=1, segmentos=6)
    n_t = 13
    for k in range(n_t):
        z = -D - 0.08 + (2 * D + 0.16) * (k + 0.5) / n_t
        if k == 9:
            continue
        x0 = -W - 0.12 + rng.uniform(-0.03, 0.03)
        x1 = W + 0.14 - rng.uniform(0.0, 0.25 if k % 4 == 0 else 0.05)
        dy = rng.uniform(-0.008, 0.008)
        tabla_inclinada(p, (x0, y_viga(x0) + 0.065 + dy, z), (x1, y_viga(x1) + 0.065 + dy, z), 0.16, 0.035, MADG if k % 3 else MAD, 1940 + k)
    for k in range(3):
        z = rng.uniform(-0.8, 0.8)
        x = rng.uniform(-1.0, 0.9)
        cojin_musgo(p, (x, y_viga(x) + 0.09, z), 0.3, 0.14, 0.05, 1960 + k)
    suelo_losas(p, -W + T, W - T, -D, D - T, 1970, nx=3, nz=3)
    caidas(p, [(1.75, -0.4, 0.34), (1.9, 0.3, 0.3), (1.6, 0.85, 0.36), (1.2, -1.45, 0.3)], 1971)
    encaje(f"Refugio_Piedra_C: origen en el centro de la planta ({2 * W:.2f} × {2 * D:.2f}); arco de luz {2 * a:.2f} centrado en x = {xc:+.2f}; "
           f"costado derecho caído y tapado con tablas; techo de tablas a {y_t + 0.15:.2f}; suelo a 0,00")
    return p


# ================================================================ Mobiliario del refugio
#
# Jergón (det-refugio-este): 1) colchón de esquinas redondeadas; 2) rayas crema, roja y naranja modeladas (cada raya
# es un volumen, con su costura hundida entre ellas); 3) cordón de la costura del borde; 4) almohada a un lado; 5)
# manta granate doblada encima; 6) se hunde en el centro; 7) apoyado en el suelo; 8) un pico de la manta cae al suelo.

def jergon():
    p = piece("Jergon")
    L, Wd, Hc = 1.2, 0.6, 0.30
    colores = [TCREMA, TELA, TNAR, TCREMA, TELA, TNAR, TCREMA]
    n = len(colores)
    xs = [-L / 2, -0.2, 0.2, L / 2]

    def y_top(x):
        return Hc - 0.025 * math.cos(math.pi * x / L) ** 2

    for i, mat in enumerate(colores):
        z0 = -Wd / 2 + Wd * i / n + 0.004
        z1 = -Wd / 2 + Wd * (i + 1) / n - 0.004
        for j in range(3):
            xa, xb = xs[j] + 0.003, xs[j + 1] - 0.003
            pts = []
            for x in (xa, xb):
                punta = (j == 0 and x == xa) or (j == 2 and x == xb)
                sx = 1.0 if x == xa else -1.0
                for z in (z0, z1):
                    lado = (i == 0 and z == z0) or (i == n - 1 and z == z1)
                    sz = 1.0 if z == z0 else -1.0
                    ix, iz = (0.07 if punta else 0.0), (0.05 if lado else 0.0)
                    yt = y_top(x) - (0.04 if punta else (0.025 if lado else 0.0))
                    pts.append((x + sx * ix, yt, z + sz * iz))
                    pts.append((x, Hc * 0.55, z))
                    pts.append((x + sx * ix * 0.3, Hc * 0.85 - (0.01 if punta else 0.0), z + sz * iz * 0.2))
                    pts.append((x + sx * ix * 0.4, 0.0, z + sz * iz * 0.4))
            casco(p, pts, mat)
    # 3. Costura del borde: un vivo crema a lo largo del canto de cada costado (en el redondeo de las rayas de fuera).
    for zc in (-Wd / 2 + 0.03, Wd / 2 - 0.03):
        p.sweep([(x, y_top(x) - 0.026, zc + (0.018 if zc < 0 else -0.018)) for x in (-L / 2 + 0.08, -0.2, 0.2, L / 2 - 0.08)], [0.015] * 4, TCREMA,
                segments=4, caps=True)
    # 4. Almohada blanda al lado de +x (en el refugio queda al fondo).
    sillar_redondo(p, L / 2 - 0.3, L / 2 - 0.04, Hc - 0.02, Hc + 0.1, -0.24, 0.24, TCREMA, r=0.045, abajo=0.03, azar=0.012, semilla=2001)
    # 5, 8. Manta granate doblada en medio, con un pico que cae por el costado −z hasta el suelo.
    yb = y_top(0.0) + 0.004
    pts = []
    for x in (0.0, 0.3):
        for z in (-Wd / 2 - 0.02, Wd / 2 + 0.02):
            pts += [(x, yb, z), (x + (0.02 if x < 0.1 else -0.02), yb + 0.05, z + (0.015 if z < 0 else -0.015))]
    pts += [(0.0, yb - 0.06, -Wd / 2 - 0.035), (0.3, yb - 0.06, -Wd / 2 - 0.035), (0.0, yb - 0.06, Wd / 2 + 0.035), (0.3, yb - 0.06, Wd / 2 + 0.035)]
    casco(p, pts, TGRANATE)
    pico = [(0.06, yb - 0.02, -Wd / 2 - 0.03), (0.24, yb - 0.02, -Wd / 2 - 0.03), (0.27, yb * 0.5, -Wd / 2 - 0.07), (0.2, 0.012, -Wd / 2 - 0.16),
            (0.1, 0.012, -Wd / 2 - 0.13), (0.04, yb * 0.5, -Wd / 2 - 0.065)]
    lamina(p, pico, [[0, 1, 2, 5], [5, 2, 3, 4]], TGRANATE, (0.15, yb * 0.5, 0.1), normal_up=0.2)
    encaje("Jergon: origen en el centro de su apoyo; largo en x (1,20), rayas a lo largo; almohada en +x; dentro del refugio A va girado "
           "−90° (largo hacia el fondo, la almohada detrás y el canto de rayas mirando al vano)")
    return p


def caja_tablas(p, x0, x1, z0, z1, y0, y1, semilla, mat=MADG, tablas=2, rota=None):
    """Caja de tablas horizontales (con su junta) y listones en las esquinas, para el fardo y la caja. `rota` = (cara, fila)
    de la tabla partida: dos trozos, el segundo algo caído."""
    rng = random.Random(semilla)
    g = 0.024
    h = (y1 - y0) / tablas
    for k in range(tablas):
        ya, yb = y0 + h * k + 0.007, y0 + h * (k + 1) - 0.007
        for cara in ("S", "N", "O", "E"):
            m = mat if rng.random() < 0.7 else MAD
            sale = rng.uniform(0.0, 0.006)
            if cara in ("S", "N"):
                za, zb = (z0 - g - sale, z0) if cara == "S" else (z1, z1 + g + sale)
                if rota == (cara, k):
                    xm = (x0 + x1) / 2 + rng.uniform(-0.05, 0.05)
                    p.box(x0 + 0.02, xm - 0.015, ya, yb, za, zb, m)
                    p.push(xm + 0.015, ya, (za + zb) / 2, yaw=0.0)
                    p.hull([(0.0, 0.0, -g / 2), (0.0, yb - ya, -g / 2), (0.0, 0.0, g / 2), (0.0, yb - ya, g / 2),
                            (x1 - 0.02 - xm, -0.03, -g / 2 - 0.01), (x1 - 0.02 - xm, yb - ya - 0.045, -g / 2 - 0.01),
                            (x1 - 0.02 - xm, -0.03, g / 2 - 0.01), (x1 - 0.02 - xm, yb - ya - 0.045, g / 2 - 0.01)], m)
                    p.pop()
                else:
                    p.box(x0 + 0.02, x1 - 0.02, ya, yb, za, zb, m)
            else:
                xa, xb = (x0 - g - sale, x0) if cara == "O" else (x1, x1 + g + sale)
                p.box(xa, xb, ya, yb, z0 + 0.02, z1 - 0.02, m)
    for sx in (x0 - 0.03, x1 - 0.01):
        for sz in (z0 - 0.03, z1 - 0.01):
            p.box(sx, sx + 0.04, y0, y1 + 0.004, sz, sz + 0.04, MAD)
    p.box(x0 + 0.01, x1 - 0.01, y0, y0 + 0.02, z0 + 0.01, z1 - 0.01, MAD)


def fardo_mantas():
    # Rasgos (det-refugio-este): 1) caja de tablas debajo; 2) tres mantas dobladas apiladas; 3) crema y granate; 4) bordes
    # algo caídos; 5) cordel atado; 6) flor blanca encima; 7) la de abajo sobresale; 8) apoyado contra la pared.
    p = piece("Fardo_Mantas")
    rng = random.Random(2101)
    caja_tablas(p, -0.27, 0.27, -0.21, 0.21, 0.0, 0.26, 2102, mat=MAD, tablas=2)
    y = 0.26
    for k, (mat, w, d, h, dx, dz) in enumerate(((TCREMA, 0.58, 0.48, 0.08, 0.02, 0.0), (TGRANATE, 0.52, 0.42, 0.075, -0.01, 0.01),
                                                (TCREMA, 0.5, 0.4, 0.08, 0.0, -0.01))):
        sillar_redondo(p, dx - w / 2, dx + w / 2, y, y + h, dz - d / 2, dz + d / 2, mat, r=0.035, abajo=0.012, azar=0.005, semilla=2103 + k)
        # 4. Borde caído por delante (la manta doblada cuelga un poco).
        casco(p, [(dx - w / 2 + 0.04, y + h * 0.5, dz - d / 2 + 0.02), (dx + w / 2 - 0.06, y + h * 0.5, dz - d / 2 + 0.02),
                  (dx - w / 2 + 0.05, y - 0.03, dz - d / 2 - 0.012), (dx + w / 2 - 0.08, y - 0.025, dz - d / 2 - 0.012),
                  (dx - w / 2 + 0.04, y + h * 0.5, dz - d / 2 + 0.05), (dx + w / 2 - 0.06, y + h * 0.5, dz - d / 2 + 0.05)], mat)
        y += h + 0.004
    # 5. Cordel atado en cruz por encima.
    yt = y - 0.004
    for eje in ("x", "z"):
        if eje == "x":
            pts = [(0.27, 0.27, 0.05), (0.26, yt + 0.012, 0.05), (0.0, yt + 0.016, 0.05), (-0.26, yt + 0.012, 0.05), (-0.27, 0.27, 0.05)]
        else:
            pts = [(-0.08, 0.27, 0.22), (-0.08, yt + 0.012, 0.21), (-0.08, yt + 0.016, 0.0), (-0.08, yt + 0.012, -0.21), (-0.08, 0.27, -0.22)]
        p.sweep(pts, [0.014] * 5, "Barro", segments=4, caps=True)
    # 6. Flor blanca encima.
    margarita(p, (0.1, yt + 0.02, -0.04), 0.07, 2110)
    elipsoide(p, (0.06, yt + 0.015, 0.02), (0.05, 0.012, 0.025), HOJA_C, subdiv=1)
    encaje(f"Fardo_Mantas: origen en el centro de su apoyo; alto {yt + 0.04:.2f}; la cara +z es la que va contra la pared")
    return p


def tinaja_planta():
    # Rasgos: 1) tinaja de barro panzuda (torno); 2) boca con labio; 3) un desconchón en el labio; 4) tierra dentro;
    # 5) planta de hojas largas que se vencen; 6) diez hojas; 7) una hoja seca; 8) apoyada en el suelo.
    p = piece("Tinaja_Planta")
    rng = random.Random(2201)
    perfil = [(0.0, 0.0), (0.13, 0.0), (0.19, 0.03), (0.215, 0.1), (0.205, 0.17), (0.17, 0.25), (0.13, 0.31), (0.12, 0.345), (0.12, 0.355),
              (0.105, 0.355), (0.11, 0.33), (0.0, 0.33)]
    p.lathe(perfil, "Barro", segments=11, smooth=True)
    # 2, 3. Labio de doce piezas: falta una (el desconchón) y otra está mellada.
    for k in range(9):
        if k == 3:
            continue
        a0, a1 = 2 * math.pi * k / 9, 2 * math.pi * (k + 1) / 9
        y1 = 0.385 - (0.02 if k == 4 else 0.0)
        pts = []
        for a in (a0, a1):
            for (r, y) in ((0.105, 0.35), (0.145, 0.35), (0.15, y1 - 0.01), (0.135, y1), (0.112, y1)):
                pts.append((r * math.cos(a), y, r * math.sin(a)))
        casco(p, pts, "Barro", liso=True)
    p.lathe([(0.0, 0.345), (0.108, 0.345), (0.1, 0.355), (0.0, 0.36)], "Tierra", segments=10)
    # 5, 6, 7. Planta de hojas largas que salen de la tierra y se vencen hacia fuera.
    luz = (0.0, 0.2, 0.0)
    for k in range(10):
        a = 2 * math.pi * k / 10 + rng.uniform(-0.2, 0.2)
        d = (math.cos(a), 0.0, math.sin(a))
        seca = k == 6
        brizna(p, (0.02 * d[0], 0.355, 0.02 * d[2]), d, rng.uniform(0.28, 0.4) * (0.8 if seca else 1.0), rng.uniform(0.07, 0.09),
               "HojaSeca" if seca else (HOJA_C if k % 4 else HOJA_O), luz, arco=rng.uniform(0.4, 0.75) * (1.6 if seca else 1.0))
    encaje("Tinaja_Planta: origen en el centro de su apoyo; boca a 0,385, planta hasta ~0,7")
    return p


def alfombra():
    # Rasgos (det-alfombra): 1) roja; 2) cenefa clara en relieve de 1 cm; 3) segunda cenefa interior (un filete); 4)
    # medallón central; 5) esquinas algo levantadas; 6) flecos cortos en los dos lados estrechos; 7) una arruga; 8) 3 cm.
    p = piece("Alfombra")
    L, Wd = 1.4, 1.0
    nx, nz = 6, 4

    def h(x, z):
        u, v = abs(x) / (L / 2), abs(z) / (Wd / 2)
        esquina = max(0.0, (u - 0.75) / 0.25) * max(0.0, (v - 0.6) / 0.4)
        arruga = 0.014 * math.exp(-((x - 0.28) / 0.06) ** 2) * (0.4 + 0.6 * (1 - v))
        return 0.02 + 0.025 * esquina + arruga

    xs = [-L / 2 + L * i / nx for i in range(nx + 1)]
    xs.insert(5, 0.28)
    xs.sort()
    zs = [-Wd / 2 + Wd * j / nz for j in range(nz + 1)]
    verts, idx = [], {}
    for j, z in enumerate(zs):
        for i, x in enumerate(xs):
            idx[("t", i, j)] = len(verts)
            verts.append((x, h(x, z), z))
    for j, z in enumerate(zs):
        for i, x in enumerate(xs):
            if i in (0, len(xs) - 1) or j in (0, len(zs) - 1):
                idx[("b", i, j)] = len(verts)
                verts.append((x, h(x, z) - 0.02 if (i in (0, len(xs) - 1) and j in (0, len(zs) - 1)) else 0.002, z))
    caras = []
    ni, nj = len(xs), len(zs)
    for j in range(nj - 1):
        for i in range(ni - 1):
            caras.append([idx[("t", i, j)], idx[("t", i + 1, j)], idx[("t", i + 1, j + 1)], idx[("t", i, j + 1)]])
    borde = [(i, 0) for i in range(ni)] + [(ni - 1, j) for j in range(1, nj)] + [(i, nj - 1) for i in range(ni - 2, -1, -1)] + [(0, j) for j in range(nj - 2, 0, -1)]
    for k in range(len(borde)):
        a, b = borde[k], borde[(k + 1) % len(borde)]
        caras.append([idx[("t", *a)], idx[("b", *a)], idx[("b", *b)], idx[("t", *b)]])
    caras.append([idx[("b", *q)] for q in borde])
    p.mesh(verts, caras, TELA, recalc=True)
    # 2, 3. Cenefa ancha clara y filete interior, en tiras que siguen la superficie.
    def tira(x0, x1, z0, z1, mat, alto=0.01):
        pts = []
        for x in (x0, x1):
            for z in (z0, z1):
                y = h(x, z)
                pts += [(x, y - 0.004, z), (x, y + alto, z)]
        casco(p, pts, mat)
    m, w = 0.07, 0.07
    for (x0, x1) in ((-L / 2 + m, -0.02), (0.02, L / 2 - m)):
        tira(x0, x1, -Wd / 2 + m, -Wd / 2 + m + w, TCREMA)
        tira(x0, x1, Wd / 2 - m - w, Wd / 2 - m, TCREMA)
    for (z0, z1) in ((-Wd / 2 + m + w + 0.01, -0.01), (0.01, Wd / 2 - m - w - 0.01)):
        tira(-L / 2 + m, -L / 2 + m + w, z0, z1, TCREMA)
        tira(L / 2 - m - w, L / 2 - m, z0, z1, TCREMA)
    f2 = m + w + 0.06
    for (x0, x1) in ((-L / 2 + f2, L / 2 - f2),):
        tira(x0, x1, -Wd / 2 + f2, -Wd / 2 + f2 + 0.03, TNAR, 0.008)
        tira(x0, x1, Wd / 2 - f2 - 0.03, Wd / 2 - f2, TNAR, 0.008)
    tira(-L / 2 + f2, -L / 2 + f2 + 0.03, -Wd / 2 + f2 + 0.03, Wd / 2 - f2 - 0.03, TNAR, 0.008)
    tira(L / 2 - f2 - 0.03, L / 2 - f2, -Wd / 2 + f2 + 0.03, Wd / 2 - f2 - 0.03, TNAR, 0.008)
    # 4. Medallón central: rombo crema con un óvalo naranja dentro.
    pts = []
    for (x, z) in ((0.0, 0.2), (0.24, 0.0), (0.0, -0.2), (-0.24, 0.0)):
        pts += [(x, h(x, z) - 0.004, z), (x * 0.92, h(x, z) + 0.01, z * 0.92)]
    casco(p, pts, TCREMA)
    pts = []
    for k in range(8):
        a = 2 * math.pi * k / 8
        x, z = 0.11 * math.cos(a), 0.08 * math.sin(a)
        pts += [(x, h(x, z) + 0.006, z), (x * 0.85, h(x, z) + 0.016, z * 0.85)]
    casco(p, pts, TNAR)
    # 6. Flecos en los lados estrechos.
    for s_ in (-1, 1):
        for k in range(5):
            z = -Wd / 2 + 0.12 + (Wd - 0.24) * k / 4
            x = s_ * L / 2
            p.box(min(x, x + s_ * 0.07), max(x, x + s_ * 0.07), 0.002, 0.012, z - 0.017, z + 0.017, TCREMA)
    encaje("Alfombra: origen en el centro, 1,40 (x) × 1,00 (z), 3 cm; en el refugio A va en el umbral, medio fuera")
    return p


def caja_madera():
    # Rasgos: 1) tablas con juntas; 2) listones en las esquinas; 3) asas de cuerda; 4) tapa algo abierta; 5) clavos;
    # 6) una tabla rota; 7) madera gastada; 8) apoyada en el suelo.
    p = piece("Caja_Madera")
    x0, x1, z0, z1 = -0.28, 0.28, -0.205, 0.205
    caja_tablas(p, x0, x1, z0, z1, 0.0, 0.4, 2301, tablas=3, rota=("S", 1))
    # 4. Tapa de tres tablas girada sobre el canto de atrás.
    p.push(0.0, 0.405, z1 + 0.02)
    for k in range(3):
        xa = x0 - 0.02 + (x1 - x0 + 0.04) * k / 3 + 0.006
        xb = x0 - 0.02 + (x1 - x0 + 0.04) * (k + 1) / 3 - 0.006
        pts = []
        ang = math.radians(14.0)
        for x in (xa, xb):
            for (zz, yy) in ((0.0, 0.0), (-(z1 - z0) - 0.04, 0.0), (0.0, 0.026), (-(z1 - z0) - 0.04, 0.026)):
                pts.append((x, yy * math.cos(ang) - zz * math.sin(ang), zz * math.cos(ang) + yy * math.sin(ang)))
        casco(p, pts, MADG if k != 1 else MAD)
    p.pop()
    # 3. Asas de cuerda en los costados.
    for s_ in (-1, 1):
        x = s_ * (x1 + 0.03)
        pts = [(x, 0.3, -0.09), (x + s_ * 0.03, 0.27, -0.06), (x + s_ * 0.04, 0.24, 0.0), (x + s_ * 0.03, 0.27, 0.06), (x, 0.3, 0.09)]
        p.sweep(pts, [0.015] * 5, "Barro", segments=4)
    # 5. Clavos en las tablas del frente.
    for y in (0.07, 0.2, 0.33):
        for x in (x0 + 0.04, x1 - 0.04):
            p.box(x - 0.015, x + 0.015, y - 0.015, y + 0.015, z0 - 0.03, z0 - 0.022, HIERRO)
    encaje("Caja_Madera: origen en el centro de su apoyo; 0,60 × 0,45 × 0,45 con la tapa entreabierta (bisagra en +z)")
    return p


# ================================================================ Vallas de madera
#
# Rasgos (det-valla, det-valla-b, det-barandilla-arroyo, det-valla-arroyo): 1) postes redondeados de 0,13, toscos;
# 2) remate de bola en cada poste; 3) postes algo torcidos; 4) A: un travesaño combado apoyado arriba; 5) B: tres postes
# y dos travesaños, el de abajo roto; 6) madera parda gastada, con vetas (secciones irregulares); 7) pie de cada poste
# hundido 0,15; 8) origen en el centro del tramo. Medido en la pintura: 1,3–1,4 m entre postes y 0,75–0,8 de alto con
# la bola (el catálogo decía 2,0 × 0,9).

VALLA_ALTO = 0.62


def poste_valla(p, x, z, semilla, alto=VALLA_ALTO):
    rng = random.Random(semilla)
    dx, dz = rng.uniform(-0.04, 0.04), rng.uniform(-0.03, 0.03)
    pts = [(x - dx * 0.2, -0.15, z - dz * 0.2), (x + dx * 0.4, alto * 0.5, z + dz * 0.4), (x + dx, alto, z + dz)]
    radios = [0.07, 0.064, 0.06]
    tubo(p, pts, radios, MAD, pasos=1, segmentos=7)
    top = (x + dx, alto, z + dz)
    p.lathe([(0.0, alto - 0.01), (0.062, alto - 0.005), (0.05, alto + 0.02), (0.035, alto + 0.03), (0.055, alto + 0.06), (0.04, alto + 0.095),
             (0.0, alto + 0.105)], MAD, center=(top[0], 0.0, top[2]), segments=7, smooth=True)
    return top


def valla_a():
    p = piece("Valla_A")
    xa, xb = -0.7, 0.7
    ta = poste_valla(p, xa, 0.0, 2401)
    tb = poste_valla(p, xb, 0.0, 2402)
    # 4. Travesaño combado, apoyado en los dos postes por delante (−z), un poco más largo que el tramo.
    y = VALLA_ALTO - 0.06
    pts = [(xa - 0.12, y + 0.01, -0.07), (xa, y, -0.075), (0.0, y - 0.045, -0.08), (xb, y - 0.005, -0.075), (xb + 0.1, y + 0.005, -0.07)]
    tubo(p, pts, [0.04, 0.045, 0.042, 0.045, 0.04], MAD, pasos=3, segmentos=6)
    for x in (xa, xb):
        p.box(x - 0.016, x + 0.016, y - 0.016, y + 0.016, -0.13, -0.11, HIERRO)
    cojin_musgo(p, (xa + 0.02, -0.01, 0.05), 0.12, 0.09, 0.04, 2403)
    encaje(f"Valla_A: origen en el centro del tramo; postes en x = {xa:+.2f} y {xb:+.2f} (largo útil {xb - xa:.2f}; con el travesaño, "
           f"de {xa - 0.12:+.2f} a {xb + 0.1:+.2f}); bolas a {VALLA_ALTO + 0.1:.2f}; el travesaño va por la cara −z")
    return p


def valla_b():
    p = piece("Valla_B")
    xs = (-0.72, 0.04, 0.74)
    for k, x in enumerate(xs):
        poste_valla(p, x, 0.0, 2501 + k, alto=VALLA_ALTO - 0.02 * k)
    # Travesaño de arriba entero, combado, por la cara −z.
    y = VALLA_ALTO - 0.1
    pts = [(xs[0] - 0.08, y + 0.01, -0.075), (xs[0], y, -0.08), ((xs[0] + xs[1]) / 2, y - 0.025, -0.08), (xs[1], y - 0.01, -0.08),
           ((xs[1] + xs[2]) / 2, y - 0.04, -0.08), (xs[2], y - 0.02, -0.08), (xs[2] + 0.08, y - 0.015, -0.075)]
    tubo(p, pts, [0.04, 0.044, 0.042, 0.044, 0.042, 0.044, 0.04], MAD, pasos=1, segmentos=6)
    # Travesaño de abajo: entero en el vano de la derecha; roto en el de la izquierda (un trozo cuelga hasta el suelo).
    yl = 0.3
    tubo(p, [(xs[1], yl, -0.075), ((xs[1] + xs[2]) / 2, yl - 0.02, -0.078), (xs[2], yl + 0.01, -0.075)], [0.036, 0.038, 0.036], MAD, pasos=1,
         segmentos=6)
    tubo(p, [(xs[1] + 0.02, yl, -0.075), (xs[1] - 0.18, yl - 0.02, -0.08), (xs[1] - 0.3, yl - 0.07, -0.085)], [0.036, 0.036, 0.03], MAD,
         pasos=1, segmentos=6)
    tubo(p, [(xs[0], yl + 0.01, -0.075), (xs[0] + 0.14, yl - 0.12, -0.1), (xs[0] + 0.22, 0.02, -0.14)], [0.036, 0.036, 0.03], MAD, pasos=1,
         segmentos=6)
    for x in xs:
        p.box(x - 0.016, x + 0.016, y - 0.016, y + 0.016, -0.135, -0.115, HIERRO)
    cojin_musgo(p, (xs[2] - 0.05, -0.01, 0.06), 0.13, 0.09, 0.04, 2504)
    encaje(f"Valla_B: origen en el centro del tramo; tres postes en x = {xs[0]:+.2f}, {xs[1]:+.2f}, {xs[2]:+.2f} (largo útil "
           f"{xs[2] - xs[0]:.2f}); travesaño de arriba a {y:.2f} y el de abajo, roto en el vano de −x; travesaños por la cara −z")
    return p


# ================================================================ Piezas

campanario_nara()
bastidor_campanas()
campana_a()
campana_b()
pedestal_campana()
campana_grande()
_ref_a, GANCHO_REFA = refugio_piedra_a()
refugio_piedra_b()
refugio_piedra_c()
jergon()
fardo_mantas()
tinaja_planta()
alfombra()
caja_madera()
valla_a()
valla_b()

# Campanas en los ganchos, en coordenadas del campanario.
CAMPANAS_EN_CAMP = []
for i, g in enumerate(bast_ganchos()):
    CAMPANAS_EN_CAMP.append((CAMPANAS_ORDEN[i], (BAST_SITIO[0] + g[0], BAST_SITIO[1] + g[1], BAST_SITIO[2] + g[2])))
for i, (n, q) in enumerate(CAMPANAS_EN_CAMP):
    encaje(f"Campanario_Nara: campana {i + 1} ({n}) con su asa en ({q[0]:+.3f}, {q[1]:.3f}, {q[2]:+.3f}) del campanario")
encaje(f"Campanario_Nara: Campana_Grande con su boca en ({PED_SITIO[0]:+.2f}, {PED_ALTO + 0.03:.2f}, {PED_SITIO[2]:+.2f}) del campanario")

# ================================================================ Montajes (vistas previas y comparación en la pintura)

MONT_CAMPANARIO = ([("Campanario_Nara", (0.0, 0.0, 0.0), 0.0), ("Bastidor_Campanas", BAST_SITIO, 0.0)]
                   + [(n, q, 0.0) for (n, q) in CAMPANAS_EN_CAMP]
                   + [("Pedestal_Campana", PED_SITIO, PED_GIRO), ("Campana_Grande", (PED_SITIO[0], PED_ALTO + 0.03, PED_SITIO[2]), PED_GIRO),
                      ("Farol_Colgante", GANCHO_CAMP, 0.0), ("Farol_Colgante_Vidrio", GANCHO_CAMP, 0.0)])
MONT_REFUGIO = ([("Refugio_Piedra_A", (0.0, 0.0, 0.0), 0.0)] + [(n, q, g) for n, (q, g) in REFA_SITIOS.items()]
                + [("Farol_Colgante", GANCHO_REFA, 0.0), ("Farol_Colgante_Vidrio", GANCHO_REFA, 0.0)])
MONTAJES = {
    "Campanario": MONT_CAMPANARIO,
    "Refugio": MONT_REFUGIO,
    "Campanas": [("Campana_A", (-0.3, 0.6, 0.0), 0.0), ("Campana_B", (0.3, 0.6, 0.0), 0.0), ("Campana_Grande", (1.0, 0.0, 0.0), 0.0)],
    "Pedestal": [("Pedestal_Campana", (0, 0, 0), 0.0), ("Campana_Grande", (0.0, PED_ALTO + 0.03, 0.0), 0.0)],
    "Bastidor": [("Bastidor_Campanas", (0, 0, 0), 0.0)] + [(CAMPANAS_ORDEN[i], g, 0.0) for i, g in enumerate(bast_ganchos())],
    "Muebles": [("Jergon", (0.0, 0.0, 0.0), 0.0), ("Fardo_Mantas", (1.1, 0.0, 0.0), 0.0), ("Tinaja_Planta", (1.75, 0.0, 0.0), 0.0),
                ("Caja_Madera", (2.4, 0.0, 0.0), 0.0), ("Alfombra", (0.9, 0.0, -1.0), 0.0)],
    "Vallas": [("Valla_A", (0.0, 0.0, 0.0), 0.0), ("Valla_B", (2.0, 0.0, 0.0), 0.0)],
}
for n in [p.name for p in pieces]:
    MONTAJES.setdefault(n, [(n, (0.0, 0.0, 0.0), 0.0)])

carpeta = os.environ.get("CORAZON_REFUGIOS_ENCAJE")
if carpeta:
    for clave, mont in (("campanario", MONT_CAMPANARIO), ("refugio", MONT_REFUGIO)):
        with open(os.path.join(carpeta, f"encaje_{clave}.json"), "w") as fh:
            json.dump([(n, list(q), g) for (n, q, g) in mont[1:]], fh)

# termina_corazon solo exporta (los argumentos de vistas son de este kit).
args_vistas = list(argv[2:])
del argv[2:]
termina_corazon(collection_name="CorazonRefugios", view="sur", fondo=FONDO_BOSQUE)

import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def _importa_farol():
    """Farol_Colgante y su vidrio del kit «anillo» (solo lectura), para ver el campanario y el refugio con su farol."""
    ruta = os.path.join(RAIZ_REPO, "Art/CorazonBlanco/region/fbx/Corazon_Anillo.fbx")
    if not os.path.exists(ruta):
        return {}
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=ruta)
    nuevos = [o for o in bpy.data.objects if o not in antes]
    out = {}
    for o in nuevos:
        if o.type == "MESH" and o.name in ("Farol_Colgante", "Farol_Colgante_Vidrio"):
            out[o.name] = o
        o.hide_render = True
        o.hide_viewport = True
    for o in nuevos:
        if o.type != "MESH":
            continue
        for i, m in enumerate(o.data.materials):
            base = m.name.split(".")[0] if m else ""
            if base in MATERIALS and base in bpy.data.materials:
                o.data.materials[i] = bpy.data.materials[base]
    return out


def _coloca(miembros, fuentes):
    dups = []
    for (nombre, pos, giro) in miembros:
        o = fuentes.get(nombre)
        if o is None:
            continue
        d = bpy.data.objects.new(nombre + "_m", o.data)
        bpy.context.scene.collection.objects.link(d)
        _t, rot, esc = o.matrix_world.decompose()
        d.matrix_world = Matrix.Translation(U(*pos)) @ Matrix.Rotation(-math.radians(giro), 4, "Z") @ rot.to_matrix().to_4x4() @ Matrix.Diagonal(esc.to_4d())
        dups.append(d)
    return dups


def _render(dups, vista, ruta, fondo, resolucion=(1600, 1100)):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.view_settings.view_transform = "Standard"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_object_outline = True
    sh.show_cavity = True
    sh.cavity_type = "WORLD"
    sh.show_shadows = True
    sh.shadow_intensity = 0.35
    sh.show_backface_culling = bool(os.environ.get("CORAZON_CARAS"))
    scene.render.resolution_x, scene.render.resolution_y = resolucion
    cam = bpy.data.objects.get("Vista")
    if cam is None:
        cam = bpy.data.objects.new("Vista", bpy.data.cameras.new("Vista"))
        cam.data.type = "ORTHO"
        scene.collection.objects.link(cam)
    scene.camera = cam
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Fondo")
    scene.world.color = fondo
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = o not in dups
    az, el = (math.radians(v) for v in VIEWS[vista])
    cam.rotation_euler = (math.radians(90) - el, 0, math.radians(180) - az)
    bpy.context.view_layer.update()
    g = cam.matrix_world.to_3x3()
    der, arr, atr = g @ Vector((1, 0, 0)), g @ Vector((0, 1, 0)), g @ Vector((0, 0, 1))
    esq = [o.matrix_world @ Vector(c) for o in dups for c in o.bound_box]
    centro = sum(esq, Vector()) / max(len(esq), 1)
    us = [(c - centro).dot(der) for c in esq]
    vs = [(c - centro).dot(arr) for c in esq]
    cam.location = centro + der * ((min(us) + max(us)) / 2) + arr * ((min(vs) + max(vs)) / 2) + atr * 150
    cam.data.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * resolucion[0] / resolucion[1], 0.3) * 1.08
    cam.data.clip_end = 500
    scene.render.filepath = ruta
    bpy.ops.render.render(write_still=True)
    _encender_emisivos(dups, ruta)


fuentes = {o.name: o for o in bpy.data.collections["CorazonRefugios"].objects}
fuentes.update(_importa_farol())
if args_vistas and args_vistas[0] not in ("", "-"):
    patron = args_vistas[0]
    pedidos = [n for n in (args_vistas[1].split(",") if len(args_vistas) > 1 and args_vistas[1] not in ("", "-") else MONTAJES) if n]
    vistas = (args_vistas[2] if len(args_vistas) > 2 else "sur").split(",")
    for n in pedidos:
        dups = _coloca(MONTAJES[n], fuentes)
        for v in vistas:
            ruta = patron.replace("{pieza}", n).replace("{vista}", v)
            _render(dups, v, ruta, FONDO_BOSQUE)
            print(f"[vista] {ruta}")
        for d in dups:
            bpy.data.objects.remove(d, do_unlink=True)

# FBX de montaje (temporal, nunca a fbx/): cada montaje unido en un objeto en ejes de su padre, para comparar el
# campanario con sus cinco campanas en la pintura (vista_pintura.py pone cada nombre una sola vez).
ruta_montaje = os.environ.get("CORAZON_REFUGIOS_MONTAJE")
if ruta_montaje:
    hechos = []
    for nombre, miembros in (("Montaje_Campanario", MONT_CAMPANARIO), ("Montaje_Refugio", MONT_REFUGIO)):
        dups = []
        for (pieza, pos, giro) in miembros:
            o = fuentes.get(pieza)
            if o is None:
                continue
            d = bpy.data.objects.new(nombre + "_p", o.data.copy())
            bpy.context.scene.collection.objects.link(d)
            _t, rot, esc = o.matrix_world.decompose()
            d.matrix_world = Matrix.Translation(U(*pos)) @ Matrix.Rotation(-math.radians(giro), 4, "Z") @ rot.to_matrix().to_4x4() @ Matrix.Diagonal(esc.to_4d())
            dups.append(d)
        bpy.ops.object.select_all(action="DESELECT")
        for d in dups:
            d.hide_viewport = False
            d.hide_render = False
            d.select_set(True)
        bpy.context.view_layer.objects.active = dups[0]
        bpy.ops.object.join()
        j = bpy.context.view_layer.objects.active
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        j.name = nombre
        j.data.name = nombre
        hechos.append(j)
    bpy.ops.object.select_all(action="DESELECT")
    for j in hechos:
        j.select_set(True)
    bpy.ops.export_scene.fbx(filepath=ruta_montaje, use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE",
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True, bake_anim=False)
    print(f"[montajes] {ruta_montaje}: {', '.join(j.name for j in hechos)}")
