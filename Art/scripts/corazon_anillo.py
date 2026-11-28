"""Kit «anillo» del Corazón Blanco (El bosque de los olvidados) → Corazon_Anillo.fbx.

Catálogo: §8.1 de Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md. Referencia: la pintura
Art/Regions/conceptos-v1/07-corazon-blanco-v2.png y sus recortes de Art/CorazonBlanco/region/referencia/.

    ~/blender/blender --background --factory-startup --python Art/scripts/corazon_anillo.py -- \
        Art/CorazonBlanco/region/anillo_v1.blend Art/CorazonBlanco/region/fbx/Corazon_Anillo.fbx \
        "Art/CorazonBlanco/region/vistas/{pieza}_{vista}.png" "<Pieza>+<Otra>,<Grupo2>" sur,iso

Piezas (23): Muro_Tramo_A/B/C, Muro_Remate_A/B, Pilar_Anillo, Escalinata_Entrada, Poste_Farol_Arco, Farol, Farol_Vidrio,
Farol_Grande, Farol_Grande_Vidrio, Farol_Colgante, Farol_Colgante_Vidrio, Escalera_Sendero, Ruina_Arco_Oeste,
Ruina_Arco_Este, Bloques_A/B/C y Losa_A/B/C. Todas rectas en sus ejes, con el frente hacia −z y su dorso trabajado.

La cantería (sillares, paños, albardillas, dovelas, peldaños, musgo) es la de corazon_base.py: la misma para toda la
región. Este kit solo decide las piezas.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from corazon_base import *  # noqa: E402,F401,F403

Z_FUERA = -MURO_GRUESO / 2        # cara de fuera del muro (mira a −z, al antepatio)
Z_DENTRO = MURO_GRUESO / 2        # cara de dentro (mira a +z, a la arena)
ALB_Z = (Z_FUERA - ALB_VUELO, Z_DENTRO + ALB_VUELO)
SIERRA = 0.11                     # diente de las testas de los tramos
PILAR_ALTO = 0.40                 # cara de arriba del pilar (medida con los faroles pintados: §4.1 del plano)
POSTE_ALTO = 1.10                 # cara de arriba del poste del arco


# ================================================================ Muro del anillo
#
# Rasgos de la pintura (det-muro-anillo, det-med-anillo-frente/oeste/este):
#  1. Por fuera, sillares lila grisáceos en dos hiladas; oscuros, en penumbra, de un tono bastante uniforme.
#  2. Juntas desiguales y hundidas (2–3 cm): el núcleo oscuro asoma entre sillares.
#  3. Albardilla de piezas gruesas, claras y casi cúbicas de canto redondeado, volada 4 cm por las dos caras; las
#     juntas entre piezas se ven como rayas oscuras.
#  4. Una pieza de albardilla movida 3 cm y otra girada 3°.
#  5. Por dentro, una sola hilada bajo la albardilla (la cara de la arena mide 0,35).
#  6. Zócalo de fuera 5 cm más ancho, casi enterrado.
#  7. Cojines de musgo en las juntas de la albardilla y en la arista de arriba; musgo en la junta bajo la albardilla.
#  8. Esquinas melladas y un sillar partido.
#  9. Un sillar algo más claro (SillarMedio) de cada tres.
# 10. Testas en sierra: cada hilada sale o entra SIERRA en las puntas, así dos tramos seguidos encajan diente a diente.


def muro_tramo(nombre, largo, semilla, falta_alb=(), una_alb=False, comba=0.0, grieta=False, partir=1, hundir=0):
    p = piece(nombre)
    x0, x1 = -largo / 2, largo / 2
    rng = random.Random(semilla)
    cont = [rng.randrange(3)]
    alb_y0 = PRETIL_ALTO - ALB_ALTO
    # 2. Núcleo: queda JUNTA_HONDA por detrás de las dos caras y asoma, oscuro, por las juntas.
    p.box(x0 - 0.02, x1 + 0.02, CIMIENTO, alb_y0 + 0.004, Z_FUERA + JUNTA_HONDA, Z_DENTRO - JUNTA_HONDA, PO)
    # 6. Zócalo de fuera, 5 cm más ancho, de piezas largas (casi no se ve).
    pano(p, x0, x1, HILADAS_FUERA[:2], Z_FUERA - 0.05, semilla * 10 + 1, lado=-1, largo=(0.7, 1.0), sale=0.008, mellas=0.0,
         sierra=SIERRA, fase=0, contador=cont, fondo=0.12)
    # 1, 8, 9, 10. Las dos hiladas de fuera.
    pano(p, x0, x1, HILADAS_FUERA[1:], Z_FUERA, semilla * 10 + 2, lado=-1, largo=SILLAR_LARGO, sale=0.016, mellas=0.3,
         sierra=SIERRA, fase=1, partir=partir, hundir=hundir, contador=cont)
    # 5. La hilada de dentro (a la arena).
    pano(p, x0, x1, HILADAS_DENTRO, Z_DENTRO, semilla * 10 + 3, lado=1, largo=(0.48, 0.72), sale=0.012, mellas=0.3,
         sierra=SIERRA, fase=1, contador=cont)
    # 3, 4. Albardilla.
    alb = albardilla(p, x0, x1, PRETIL_ALTO, semilla * 10 + 4, z0=ALB_Z[0], z1=ALB_Z[1], falta=falta_alb, una=una_alb, comba=comba)
    # Grieta vertical que cruza las dos hiladas de fuera (Tramo_C): una cuña oscura metida en la cara.
    if grieta:
        xg = x0 + largo * rng.uniform(0.35, 0.6)
        pts = []
        for (y, w) in ((HILADAS_FUERA[1] + 0.02, 0.012), ((HILADAS_FUERA[1] + alb_y0) / 2, 0.026), (alb_y0 - 0.01, 0.014)):
            dx = rng.uniform(-0.03, 0.03)
            pts += [(xg + dx - w, y, Z_FUERA - 0.02), (xg + dx + w, y, Z_FUERA - 0.02)]
        pts += [(xg, HILADAS_FUERA[1] + 0.02, Z_FUERA + 0.03), (xg, alb_y0 - 0.01, Z_FUERA + 0.03)]
        casco(p, pts, PO)
    # 7. Musgo.
    juntas = [a[1] for a in alb[:-1]]
    rng.shuffle(juntas)
    for k, xj in enumerate(juntas[:2]):
        zc = rng.uniform(-0.12, 0.12)
        cojin_musgo(p, (xj, PRETIL_ALTO - 0.012, zc), rng.uniform(0.07, 0.11), rng.uniform(0.06, 0.09), 0.025, semilla * 50 + k)
    xa = rng.uniform(x0 + 0.2, x1 - 0.2)
    cojin_musgo(p, (xa, PRETIL_ALTO - 0.018, ALB_Z[0] + 0.05), rng.uniform(0.1, 0.15), 0.06, 0.025, semilla * 50 + 7, fleco_hacia=(0.0, -1.0),
                fleco_largo=(0.04, 0.09))
    for (xa_, xb_, za, zb) in alb:
        if za is None:
            # 11 (Tramo_B). El hueco de la pieza que falta: núcleo a la vista y un cojín grande de musgo.
            cojin_musgo(p, ((xa_ + xb_) / 2, alb_y0, 0.0), (xb_ - xa_) * 0.42, 0.22, 0.07, semilla * 50 + 9, lados=7,
                        fleco_hacia=(0.0, -1.0), fleco_largo=(0.06, 0.14))
    xf = rng.uniform(x0 + 0.3, x1 - 0.5)
    fleco(p, (xf, alb_y0 - 0.005, Z_FUERA - 0.012), (xf + rng.uniform(0.25, 0.45), alb_y0 - 0.005, Z_FUERA - 0.012), (0.0, -1.0),
          semilla * 50 + 11, largo=(0.04, 0.1), ancho=0.07)
    xm = rng.uniform(x0 + 0.2, x1 - 0.2)
    cojin_musgo(p, (xm, SUELO_FUERA - 0.01, Z_FUERA - 0.06), 0.15, 0.06, 0.045, semilla * 50 + 13)
    encaje(f"{nombre}: largo {largo:.2f} entre testas (dientes de {SIERRA:.2f}); albardilla arriba a {PRETIL_ALTO:.2f}, "
           f"ancho {ALB_Z[1] - ALB_Z[0]:.2f}; cara de fuera z = {Z_FUERA:.3f} hasta {SUELO_FUERA:.2f}, de dentro z = {Z_DENTRO:.3f}; "
           f"cimiento a {CIMIENTO:.2f}; giro rumbo − 180°")
    return p


def muro_tramo_a():
    return muro_tramo("Muro_Tramo_A", 2.0, 11, partir=1)


def muro_tramo_b():
    # Los diez de A con otro aparejo y además: 11) falta una pieza de albardilla, con musgo en el hueco; 12) un sillar
    # de la hilada de abajo hundido 3 cm.
    return muro_tramo("Muro_Tramo_B", 1.5, 23, falta_alb=(1,), partir=0, hundir=1)


def muro_tramo_c():
    # Los diez de A con otro aparejo y además: 11) grieta vertical que cruza las dos hiladas; 12) albardilla de una
    # sola pieza larga, algo combada.
    return muro_tramo("Muro_Tramo_C", 1.0, 37, una_alb=True, comba=0.018, grieta=True, partir=0)


# ================================================================ Remates del muro
#
# Rasgos (det-muro-remate): 1) mismo aparejo y albardilla que los tramos; 2) el lado del tramo vecino recibe sus
# dientes; 3) A: el otro lado acaba en dos escalones rotos; 4) A: dos sillares caídos al pie, medio hundidos; 5) A:
# musgo en los escalones; 6) A: nada encima (las raíces del árbol pasan 0,4 m por arriba); 7) B: acaba en un sillar de
# esquina limpio con chaflán; 8) B: testa lisa, no tapa la jamba del nicho; 9) las dos caras trabajadas.
#
# Cómo encaja: el remate es un dado terminal 5 cm más grueso que el muro (0,60) y con la albardilla 2 cm más alta,
# como un pilar bajo. El tramo vecino mete su punta (hasta 0,25) DENTRO del remate, que tapa sus dientes. Es simétrico
# en z (las dos caras bajan con zócalo hasta −0,60): en el extremo en que el muro sigue hacia −x local se pone girado
# 180° (giro = rumbo) y su cara de dentro pasa a ser la de fuera.

REM_GRUESO = MURO_GRUESO + 0.05
REM_ALTO = PRETIL_ALTO + 0.02


def muro_remate(nombre, semilla, roto):
    p = piece(nombre)
    L = 0.70
    x0, x1 = -L / 2, L / 2
    rng = random.Random(semilla)
    cont = [1]
    zf, zd = -REM_GRUESO / 2, REM_GRUESO / 2
    h0, h1, h2, h3 = HILADAS_FUERA
    alb_y0 = REM_ALTO - ALB_ALTO
    # Perfil: hasta dónde llega cada hilada por el lado libre (−x).
    if roto:
        tope_hil = {0: (x0, x1), 1: (x0 + 0.03, x1), 2: (x0 + 0.17, x1)}
        alb_xa = x0 + 0.33
    else:
        tope_hil = {0: (x0, x1), 1: (x0, x1), 2: (x0, x1)}
        alb_xa = x0
    hil = [h0 - 0.0, h1, h2, h3]
    # Zócalo (5 cm más ancho, por las dos caras) y las dos hiladas de sillares pasantes.
    machon(p, x0 - 0.02, x1, hil[:2], zf - 0.04, zd + 0.04, semilla * 10 + 1, largo=(0.36, 0.5), mat=P, mellas=0.0, contador=cont,
           bisel=("A", "vertical"), nucleo=False)
    machon(p, x0, x1, hil[1:], zf, zd, semilla * 10 + 2, largo=(0.3, 0.5), mat=P, mellas=0.7 if roto else 0.15,
           tope=lambda k: tope_hil[k + 1], contador=cont, azar=0.012 if roto else 0.006)
    # Albardilla del lado del tramo (2 cm más gruesa que la del muro: arranca en la misma junta).
    albardilla(p, alb_xa, x1, REM_ALTO, semilla * 10 + 4, alto=REM_ALTO - h3, z0=zf - ALB_VUELO, z1=zd + ALB_VUELO, largo=(0.33, 0.4),
               movida=False, girada=roto)
    if roto:
        # 4. Dos sillares caídos al pie del lado roto, medio hundidos y girados.
        for k, (cx, cz, yaw, w, d, h) in enumerate(((x0 - 0.3, -0.12, 23.0, 0.42, 0.3, 0.24), (x0 - 0.12, 0.34, -38.0, 0.36, 0.26, 0.2))):
            p.push(cx, SUELO_FUERA - 0.07, cz, yaw=yaw)
            sillar(p, -w / 2, w / 2, 0.0, h, -d / 2, d / 2, P if k else PM, b=CHAFLAN, bisel=("todo",), sin=("B",), azar=0.012,
                   semilla=semilla * 3 + k, mellas=2)
            p.pop()
        # 5. Musgo en los escalones rotos.
        cojin_musgo(p, (x0 + 0.1, h2 - 0.004, 0.05), 0.12, 0.2, 0.04, semilla * 7 + 1, fleco_hacia=(-1.0, 0.0), fleco_largo=(0.06, 0.15))
        cojin_musgo(p, (x0 + 0.24, h3 - 0.004, -0.08), 0.1, 0.16, 0.035, semilla * 7 + 2)
        cojin_musgo(p, (x0 - 0.3, SUELO_FUERA + 0.14, -0.12), 0.12, 0.1, 0.03, semilla * 7 + 3)
    else:
        # 7. Sillar de esquina limpio y musgo discreto sobre la albardilla.
        cojin_musgo(p, (x1 - 0.2, REM_ALTO - 0.01, 0.12), 0.08, 0.07, 0.025, semilla * 7 + 4)
    encaje(f"{nombre}: dado terminal de {L:.2f} × {REM_GRUESO:.2f}, albardilla a {REM_ALTO:.2f} (2 cm sobre la de los tramos); el lado del "
           f"tramo es +x local y la punta del tramo entra hasta 0,25 en él; el lado {'roto' if roto else 'limpio'} es −x. Giro: el del tramo "
           f"vecino si el muro sigue hacia +x local; +180° si sigue hacia −x (es simétrico en z)")
    return p


def muro_remate_a():
    return muro_remate("Muro_Remate_A", 51, True)


def muro_remate_b():
    return muro_remate("Muro_Remate_B", 53, False)


# ================================================================ Pilar del anillo
#
# Rasgos (det-pilar-farol, det-med-anillo-oeste/este):
#  1. Sillares de cadena alternados, dos por hilada, con las juntas a las alturas de las hiladas del muro.
#  2. Apenas asoma de la albardilla (0,05): el farol pintado se apoya en un dado claro casi a ras del pretil.
#  3. Dado de remate de 0,68, claro y de canto redondeado, algo más ancho que la albardilla; arranca con ella.
#  4. Cara de arriba plana para Farol_Grande (0,40).
#  5. Anilla de latón en la cara de fuera del sombrerete (ahí se atan los hilos dorados de Nara).
#  6. Musgo en una esquina del sombrerete, con fleco.
#  7. Las dos caras iguales (dentro y fuera).
#  8. Zócalo 3 cm más ancho, como el del muro.


def pilar_anillo():
    p = piece("Pilar_Anillo")
    W = 0.62
    h = W / 2
    rng = random.Random(61)
    cap_y0 = HILADAS_FUERA[3]
    cursos = (HILADAS_FUERA[1], HILADAS_FUERA[2], cap_y0)
    p.box(-h + JUNTA_HONDA, h - JUNTA_HONDA, CIMIENTO, cap_y0 + 0.004, -h + JUNTA_HONDA, h - JUNTA_HONDA, PO)
    sillar(p, -h - 0.03, h + 0.03, CIMIENTO, cursos[0] - 0.006, -h - 0.03, h + 0.03, P, b=0.02, bisel=("A",), sin=("B",), azar=0.004,
           semilla=600)
    for k, (ya, yb) in enumerate(zip(cursos, cursos[1:])):
        corte = rng.uniform(-0.06, 0.06)
        j = 0.008
        sale = [rng.uniform(0.0, 0.012) for _ in range(4)]
        mat = [PM if (k + i) % 3 == 0 else P for i in range(2)]
        if k % 2 == 0:
            partes = [(-h - sale[0], corte - j, -h - sale[1], h + sale[2]), (corte + j, h + sale[3], -h - sale[1], h + sale[2])]
        else:
            partes = [(-h - sale[0], h + sale[3], -h - sale[1], corte - j), (-h - sale[0], h + sale[3], corte + j, h + sale[2])]
        for i, (xa, xb, za, zb) in enumerate(partes):
            sillar(p, xa, xb, ya + 0.007, yb - 0.007, za, zb, mat[i], b=CHAFLAN, bisel=("A", "vertical"), sin=("B",), azar=0.005,
                   semilla=610 + k * 2 + i, mellas=1 if (k + i) % 2 == 0 else 0)
    s = 0.34
    sillar_redondo(p, -s, s, cap_y0, PILAR_ALTO, -s, s, PC, r=0.055, abajo=0.0, azar=0.004, semilla=620)
    zf = -s - 0.004
    ya = cap_y0 + 0.1
    p.box(-0.016, 0.016, ya + 0.03, ya + 0.06, zf - 0.03, zf + 0.01, BRONCE)
    ring(p, (0.0, ya, zf - 0.03), "z", 0.03, 0.03, 0.015, 5, BRONCE)
    cojin_musgo(p, (0.25, PILAR_ALTO - 0.01, 0.23), 0.075, 0.065, 0.022, 631, fleco_hacia=(1.0, 0.3), fleco_largo=(0.04, 0.09))
    cojin_musgo(p, (-0.26, cursos[1] + 0.01, -h - 0.015), 0.07, 0.04, 0.025, 632)
    encaje(f"Pilar_Anillo: cara de arriba a {PILAR_ALTO:.2f} (dado de {2 * s:.2f}, desde {cap_y0:.2f}); encima va Farol_Grande "
           f"(+ Farol_Grande_Vidrio) con su origen en (0, {PILAR_ALTO:.2f}, 0); anilla de los hilos dorados en (0, {ya:.3f}, {zf - 0.03:.3f}) "
           f"(cara de fuera, −z); origen a la cota de la arena; giro rumbo − 180°")
    return p


# ================================================================ Faroles
#
# Farol (det-farol-zona, det-pilar-farol), lo que lo hace reconocible:
#  1. Jaula de hierro oscuro, más alta que ancha (cuerpo de 1 : 1,4; con el tejadillo, cerca de 1 : 1,7).
#  2. Dos vidrios por cara, rematados en arco apuntado, con parteluz; entre los arcos, el hierro.
#  3. Tejadillo a cuatro aguas con los aleros curvados hacia arriba en las esquinas, y faldón cóncavo.
#  4. Remate de bola con anilla.
#  5. Base de chapa en dos escalones.
#  6. Cuatro caras iguales.
#  7. Los vidrios, pieza aparte emisiva (…_Vidrio).
#  8. Encaje: centro del vidrio y anilla.


def tejadillo(p, ha, y0, alto, sube=0.02, canto=0.016, mat=HIERRO, cuerpo=None):
    """Tejadillo a cuatro aguas de alero ±ha desde y0, con las esquinas del alero levantadas `sube` y el faldón cóncavo
    hasta la punta (y0 + alto). Malla cerrada: anillos de ocho puntos (esquinas y medios de los lados)."""
    def anillo(a, y, alza):
        return [(a, y + alza, -a), (0.0, y, -a), (-a, y + alza, -a), (-a, y, 0.0), (-a, y + alza, a), (0.0, y, a), (a, y + alza, a), (a, y, 0.0)]

    cu = cuerpo if cuerpo is not None else ha * 0.8
    anillos = [anillo(cu, y0, 0.0), anillo(ha, y0 + sube * 0.2, sube), anillo(ha * 0.97, y0 + sube * 0.2 + canto, sube),
               anillo(ha * 0.66, y0 + alto * 0.3, sube * 0.15), anillo(ha * 0.24, y0 + alto * 0.75, 0.0)]
    verts = [v for a in anillos for v in a] + [(0.0, y0 + alto, 0.0)]
    caras = []
    for i in range(len(anillos) - 1):
        for j in range(8):
            a, b = i * 8 + j, i * 8 + (j + 1) % 8
            caras.append([a, b, b + 8, a + 8])
    top = len(verts) - 1
    last = (len(anillos) - 1) * 8
    for j in range(8):
        caras.append([last + j, last + (j + 1) % 8, top])
    caras.append(list(range(7, -1, -1)))
    p.mesh(verts, caras, mat, recalc=True)


def farol_hecho(nombre, ancho, alto, base, base_y, bola, alero, sube, montante=0.032, travesano=False, remate=0.0, tejado=None):
    """Farol de pie con su vidrio aparte. `base` = [(ancho, alto)] de los escalones de la chapa, de abajo arriba."""
    p = piece(nombre)
    v = piece(nombre + "_Vidrio")
    y = 0.0
    for (w, hgt) in base:
        p.box(-w / 2, w / 2, y, y + hgt, -w / 2, w / 2, HIERRO)
        y += hgt
    h = ancho / 2
    y0, y1 = y, y + alto
    m = montante
    banda = 0.026
    # Interior de hierro (se ve sobre los arcos de los vidrios) y bandas de abajo y arriba.
    p.box(-h + 0.012, h - 0.012, y0, y1, -h + 0.012, h - 0.012, HIERRO)
    p.box(-h, h, y0, y0 + banda, -h, h, HIERRO)
    p.box(-h - 0.004, h + 0.004, y1 - banda, y1, -h - 0.004, h + 0.004, HIERRO)
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.box(sx * h - m / 2 * (1 + sx), sx * h + m / 2 * (1 - sx), y0, y1, sz * h - m / 2 * (1 + sz), sz * h + m / 2 * (1 - sz), HIERRO)
    pm = 0.015
    p.box(-pm, pm, y0 + banda, y1 - banda, -h - 0.006, h + 0.006, HIERRO)
    p.box(-h - 0.006, h + 0.006, y0 + banda, y1 - banda, -pm, pm, HIERRO)
    vy0, vy1 = y0 + banda + 0.008, y1 - banda - 0.008
    if travesano:
        yt = vy0 + (vy1 - vy0) * 0.3
        p.box(-h - 0.006, h + 0.006, yt - 0.015, yt + 0.015, -h - 0.006, h + 0.006, HIERRO)
    # 2. Vidrios en arco apuntado: dos por cara, láminas que miran hacia fuera, 6 mm delante del interior.
    wv = h - m - pm - 0.01
    contorno = arco_apuntado(wv, vy1 - vy0, min(wv * 0.95, (vy1 - vy0) * 0.4), pasos=3)
    for (nx, nz) in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        for lado in (-1, 1):
            c = lado * (pm + 0.005 + wv / 2)
            pts = []
            for (u, vv) in contorno:
                t = c + u
                if nz:
                    pts.append((t * -nz, vy0 + vv, nz * (h - 0.006)))
                else:
                    pts.append((nx * (h - 0.006), vy0 + vv, t * nx))
            cara_plana(v, pts, VIDRIO, (nx, 0.0, nz))
    # 3. Tejadillo.
    ha = h + alero
    p.box(-h - 0.006, h + 0.006, y1, y1 + 0.012, -h - 0.006, h + 0.006, HIERRO)
    alto_t = tejado if tejado is not None else ancho * 0.55
    tejadillo(p, ha, y1 + 0.012, alto_t, sube=sube, cuerpo=h)
    # 4. Bola y anilla.
    yt = y1 + 0.012 + alto_t
    yb = yt + bola * 0.7 + remate
    perfil = [(0.0, yt - 0.01), (bola * 0.5, yt - 0.004), (bola * 0.45, yt + remate * 0.6 + 0.006), (bola, yb), (bola * 0.6, yb + bola * 0.8), (0.0, yb + bola)]
    p.lathe(perfil, HIERRO, segments=6, smooth=True)
    ya = yb + bola + 0.026
    ring(p, (0.0, ya, 0.0), "x", 0.026, 0.026, 0.013, 4, HIERRO)
    encaje(f"{nombre}: base de {base[0][0]:.2f} en y = 0; centro del vidrio (0, {(vy0 + vy1) / 2:.3f}, 0), vidrio de {2 * (h - 0.006):.2f} × "
           f"{vy1 - vy0:.2f}; anilla en (0, {ya:.3f}, 0); alto total {ya + 0.039:.2f}; ancho en el alero {2 * ha:.2f}")
    return p


def farol():
    # Las zonas seguras (sobre Peana_Farol, cara de arriba 0,14).
    # Medido en det-farol-zona (a 42,5 px/m): cuerpo de ≈ 0,3 y ≈ 0,55 de alto sin la peana (1 : 1,7 con el tejadillo).
    return farol_hecho("Farol", 0.27, 0.31, [(0.32, 0.02), (0.29, 0.016)], 0.0, bola=0.02, alero=0.026, sube=0.022, tejado=0.17)


def farol_grande():
    # Los pilares del pretil y los postes del arco. Los ocho de Farol y además: 9) travesaño bajo por cara; 10) alero
    # más volado (5 cm); 11) remate de bola más alto; 12) base escalonada que asienta en la albardilla.
    # Medido en la pintura (det-poste-farol-arco, det-pilar-farol): ≈ 0,47 de ancho y 0,65 de alto con el remate.
    return farol_hecho("Farol_Grande", 0.36, 0.37, [(0.47, 0.02), (0.42, 0.016), (0.38, 0.012)], 0.0, bola=0.026, alero=0.05, sube=0.03,
                       montante=0.04, travesano=True, remate=0.02, tejado=0.14)


# Farol colgante (det-refugio-este): 1) jaula de cuatro montantes; 2) un vidrio por cara, en arco apuntado; 3) tejadillo
# en punta; 4) base en pirámide invertida; 5) asa y tres eslabones; 6) gancho; 7) origen en la anilla de arriba;
# 8) vidrio aparte, emisivo.

def farol_colgante():
    p = piece("Farol_Colgante")
    v = piece("Farol_Colgante_Vidrio")
    # 6, 7. Gancho que acaba en la anilla de arriba (origen), y tres eslabones alternados.
    tubo(p, [(0.03, -0.035, 0.0), (0.034, -0.012, 0.0), (0.012, 0.004, 0.0), (-0.008, -0.01, 0.0), (-0.004, -0.04, 0.0)],
         [0.008, 0.009, 0.009, 0.009, 0.008], HIERRO, pasos=1, segmentos=4)
    y = -0.045
    for k in range(3):
        ring(p, (0.0, y - 0.022, 0.0), "z" if k % 2 == 0 else "x", 0.022, 0.016, 0.008, 4, HIERRO)
        y -= 0.036
    # Asa.
    ring(p, (0.0, y - 0.03, 0.0), "z", 0.04, 0.016, 0.008, 4, HIERRO)
    ytop = y - 0.055
    # 3. Tejadillo en punta (de la punta al alero).
    h = 0.07
    p.hull([(0.0, ytop + 0.01, 0.0)] + [(sx * 0.03, ytop - 0.03, sz * 0.03) for sx in (-1, 1) for sz in (-1, 1)], HIERRO)
    p.hull([(sx * 0.03, ytop - 0.03, sz * 0.03) for sx in (-1, 1) for sz in (-1, 1)] + [(sx * (h + 0.02), ytop - 0.07, sz * (h + 0.02)) for sx in (-1, 1) for sz in (-1, 1)]
           + [(sx * (h + 0.02), ytop - 0.082, sz * (h + 0.02)) for sx in (-1, 1) for sz in (-1, 1)], HIERRO)
    # 1. Cuerpo: interior, bandas y montantes.
    y1 = ytop - 0.082
    y0 = y1 - 0.15
    p.box(-h + 0.01, h - 0.01, y0, y1, -h + 0.01, h - 0.01, HIERRO)
    p.box(-h, h, y1 - 0.02, y1, -h, h, HIERRO)
    p.box(-h, h, y0, y0 + 0.02, -h, h, HIERRO)
    m = 0.024
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.box(sx * h - m / 2 * (1 + sx), sx * h + m / 2 * (1 - sx), y0, y1, sz * h - m / 2 * (1 + sz), sz * h + m / 2 * (1 - sz), HIERRO)
    # 2. Un vidrio por cara, en arco apuntado.
    wv = 2 * (h - m) - 0.008
    contorno = arco_apuntado(wv, (y1 - 0.024) - (y0 + 0.024), wv * 0.5, pasos=3)
    for (nx, nz) in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        pts = []
        for (u, vv) in contorno:
            if nz:
                pts.append((u * -nz, y0 + 0.024 + vv, nz * (h - 0.005)))
            else:
                pts.append((nx * (h - 0.005), y0 + 0.024 + vv, u * nx))
        cara_plana(v, pts, VIDRIO, (nx, 0.0, nz))
    # 4. Base en pirámide invertida y gota.
    p.hull([(sx * (h + 0.012), y0, sz * (h + 0.012)) for sx in (-1, 1) for sz in (-1, 1)] + [(sx * 0.025, y0 - 0.05, sz * 0.025) for sx in (-1, 1) for sz in (-1, 1)], HIERRO)
    p.lathe([(0.0, y0 - 0.085), (0.016, y0 - 0.07), (0.02, y0 - 0.055), (0.0, y0 - 0.048)], HIERRO, segments=5)
    encaje(f"Farol_Colgante: origen en la anilla de arriba (se cuelga ahí del gancho de la clave); centro del vidrio (0, {(y0 + y1) / 2:.3f}, 0); "
           f"abajo del todo a {y0 - 0.085:.2f}")
    return p


# ================================================================ Poste con farol del arco
#
# Rasgos (det-poste-farol-arco): 1) zócalo de 0,55 × 0,22; 2) fuste de dos sillares con junta; 3) albardilla de 0,52
# con chaflán; 4) cara de arriba para Farol_Grande; 5) musgo en el zócalo; 6) aristas melladas; 7) cuatro caras
# iguales; 8) un sillar algo girado.

def poste_farol(nombre, alto, zocalo, fuste, remate, alto_zocalo, alto_remate, semilla):
    """Poste de piedra para un Farol_Grande: zócalo ancho y bajo algo enterrado, fuste de dos sillares (el de arriba algo
    girado), remate grueso de canto redondeado y musgo en el zócalo. Medidas en metros (anchos de cada parte)."""
    p = piece(nombre)
    rng = random.Random(semilla)
    z, h, c = zocalo / 2, fuste / 2, remate / 2
    y1 = alto_zocalo
    y3 = alto - alto_remate
    y2 = y1 + (y3 - y1) * 0.48
    sillar_redondo(p, -z, z, -0.08, y1, -z, z, P, r=0.035, abajo=0.0, azar=0.006, semilla=semilla * 10, sin=((0, -1, 0),))
    sillar(p, -h, h, y1 + 0.008, y2, -h, h, PM, b=CHAFLAN, bisel=("A", "vertical"), sin=("B",), azar=0.006, semilla=semilla * 10 + 1, mellas=1)
    p.push(0.0, 0.0, 0.0, yaw=4.0)
    sillar(p, -h + 0.005, h - 0.005, y2 + 0.008, y3 - 0.006, -h + 0.005, h - 0.005, P, b=CHAFLAN, bisel=("A", "vertical"), sin=("B",),
           azar=0.006, semilla=semilla * 10 + 2, mellas=2)
    p.pop()
    p.box(-h + 0.02, h - 0.02, y1 - 0.04, y3 + 0.004, -h + 0.02, h - 0.02, PO)
    sillar_redondo(p, -c, c, y3, alto, -c, c, PC, r=0.05, abajo=0.014, azar=0.004, semilla=semilla * 10 + 3)
    cojin_musgo(p, (z * 0.6, y1 - 0.005, -z + 0.06), 0.12, 0.06, 0.03, semilla * 10 + 4, fleco_hacia=(0.0, -1.0), fleco_largo=(0.04, 0.09))
    cojin_musgo(p, (-z + 0.05, y1 - 0.005, z * 0.35), 0.06, 0.13, 0.03, semilla * 10 + 5)
    cojin_musgo(p, (rng.uniform(-z * 0.6, z * 0.6), -0.02, -z - 0.06), 0.17, 0.07, 0.04, semilla * 10 + 6)
    encaje(f"{nombre}: cara de arriba a {alto:.2f} sobre su origen (Farol_Grande encima, en (0, {alto:.2f}, 0)); zócalo de {zocalo:.2f} "
           f"enterrado 8 cm; remate de {remate:.2f}")
    return p


def poste_farol_arco():
    # Medido en la pintura (det-poste-farol-arco, a 47 px/m): zócalo de ≈ 0,7, fuste de ≈ 0,5–0,6 y albardilla gruesa de
    # ≈ 0,6: más robusto que los 0,45 del catálogo. Alto total 1,10, como el catálogo.
    return poste_farol("Poste_Farol_Arco", POSTE_ALTO, 0.68, 0.5, 0.62, 0.24, 0.224, 71)


def poste_farol_bajo():
    # Los postes exentos de dentro del anillo (P02 y P09, §4.1): medidos en la pintura a 41 px/m, cabeza a 0,83 y fuste de
    # ≈ 0,44. Mismo lenguaje que el del arco, más bajo y más fino.
    return poste_farol("Poste_Farol_Bajo", 0.83, 0.58, 0.44, 0.54, 0.18, 0.19, 73)


# ================================================================ Escalinata de la entrada al anillo
#
# Rasgos (oculta en la pintura; lenguaje del pretil): 1) cuatro peldaños de 0,10 de losas grandes; 2) dados de piedra
# a los lados que rematan el muro; 3) huellas de 0,30; 4) una losa partida; 5) musgo en las juntas; 6) peldaño de abajo
# hundido en la hierba; 7) canto con chaflán; 8) raíz central (J3) que baja por un costado.

def escalinata_entrada():
    p = piece("Escalinata_Entrada")
    rng = random.Random(81)
    ancho = 3.0
    xa, xb = -ancho / 2, ancho / 2
    sube = 0.10
    huella = 0.30
    zf = -0.60
    for k in range(4):
        y = sube * (k + 1)
        z0 = zf + huella * k
        z1 = (z0 + huella + 0.05) if k < 3 else 0.60
        peldano(p, xa, xb, z0, z1, y, 810 + k, grueso=0.14, losas=(3, 3), mat=LOSA, mat2=P, b=0.03, partida=(k == 1), hundido=0.02 if k == 0 else 0.0)
        p.box(xa + 0.02, xb - 0.02, -0.25, y - 0.14 + 0.002, z0 + 0.03, z1 - 0.01, PO)
    # 2. Dados a los lados: sillares pasantes y albardilla a la altura del pretil (0,35 sobre la arena = 0,75 aquí).
    for lado in (-1, 1):
        cx = lado * (ancho / 2 + 0.15)
        p.push(cx, 0.0, 0.0, yaw=90.0)
        machon(p, -0.6, 0.6, (-0.25, 0.14, 0.53), -0.15, 0.15, 820 + (lado > 0), largo=(0.4, 0.6), mat=P, mellas=0.4,
               bisel=("A", "vertical"))
        sillar_redondo(p, -0.62, 0.62, 0.53, 0.53 + ALB_ALTO, -0.19, 0.19, PC, r=0.05, abajo=0.0, azar=0.005, semilla=822 + (lado > 0))
        p.pop()
        cojin_musgo(p, (cx + lado * 0.02, 0.75 - 0.01, rng.uniform(-0.3, 0.3)), 0.1, 0.09, 0.025, 824 + (lado > 0))
    # 5. Musgo en las juntas de las huellas y al pie.
    for k in (0, 2):
        cojin_musgo(p, (rng.uniform(-1.2, 1.2), sube * (k + 1) - 0.004, zf + huella * k + rng.uniform(0.08, 0.22)), 0.09, 0.05, 0.02, 830 + k)
    cojin_musgo(p, (-1.0, 0.0, zf - 0.05), 0.2, 0.08, 0.04, 836)
    # 8. Raíz clara (la junta J3) que baja por el costado oeste, medio hundida en el suelo por los dos cabos.
    tubo(p, [(-1.05, 0.33, 0.75), (-1.2, 0.36, 0.3), (-1.28, 0.26, -0.05), (-1.32, 0.12, -0.38), (-1.3, -0.02, -0.75), (-1.15, -0.1, -1.05)],
         [0.1, 0.11, 0.1, 0.09, 0.075, 0.05], "CortezaBlanca", pasos=2, segmentos=6)
    tubo(p, [(-1.28, 0.2, -0.15), (-0.98, 0.17, -0.3), (-0.8, 0.13, -0.32)], [0.045, 0.035, 0.02], "CortezaBlanca", pasos=2, segmentos=5)
    encaje("Escalinata_Entrada: abajo a 0,00 local (−0,40 en el mundo) en z = −0,60; cuatro peldaños de 0,10 y huella de 0,30; "
           "arriba a +0,40 local (0,00, la arena) desde z = +0,30 hasta +0,60; dados con albardilla a +0,75 local (el pretil)")
    return p


# ================================================================ Escalera del sendero del este
#
# Rasgos (det-escalera-sendero): 1) cuatro peldaños de 0,12 de losas irregulares, dos o tres por peldaño; 2) dados de
# piedra a los lados, más altos que la escalera; 3) losas de arriba que siguen el sendero; 4) peldaño de abajo hundido;
# 5) musgo en juntas; 6) canto redondeado; 7) una losa levantada 1 cm; 8) sube hacia +z.

def escalera_sendero():
    p = piece("Escalera_Sendero")
    rng = random.Random(91)
    xa, xb = -0.55, 0.55
    huella = 0.30
    zf = -0.20
    for k in range(4):
        y = CONTRAHUELLA * (k + 1)
        z0 = zf + huella * k
        z1 = (z0 + huella + 0.05) if k < 3 else 1.20
        peldano(p, xa, xb, z0, z1, y, 910 + k, grueso=0.16, losas=(2, 3), mat=LOSA, mat2=P, b=0.03, redondo=True,
                levantada=(1 if k == 2 else None), hundido=0.025 if k == 0 else 0.0)
        p.box(xa + 0.02, xb - 0.02, -0.2, y - 0.16 + 0.002, z0 + 0.03, z1 - 0.01, PO)
    # 2. Dados a los lados (en la pintura, dos por lado y en peldaños distintos): bloques grandes que asoman una
    # contrahuella por encima del peldaño que flanquean. Entre ellos, el borde de los peldaños queda a la vista.
    for lado, pasos in ((-1, (0, 1)), (1, (0, 2))):
        for k in pasos:
            y = CONTRAHUELLA * (k + 1)
            z0 = zf + huella * k - 0.03
            z1 = z0 + 0.4
            alto = y + rng.uniform(0.1, 0.14)
            cx = lado * (0.55 + 0.15 + rng.uniform(-0.01, 0.02))
            p.push(cx, 0.0, (z0 + z1) / 2, yaw=rng.uniform(-5, 5))
            sillar_redondo(p, -0.16, 0.16, -0.15, alto, -(z1 - z0) / 2, (z1 - z0) / 2, P if (k + lado) % 3 else PM, r=0.045, abajo=0.0,
                           azar=0.012, semilla=920 + k * 2 + (lado > 0), sin=((0, -1, 0),))
            p.pop()
            if rng.random() < 0.6:
                cojin_musgo(p, (cx, alto - 0.008, (z0 + z1) / 2), 0.09, 0.11, 0.025, 930 + k * 2 + (lado > 0))
    # Por donde no hay dado, el costado de los peldaños: un murete bajo de sillares, a ras de cada huella.
    for lado in (-1, 1):
        for k in range(4):
            if (lado < 0 and k in (0, 1)) or (lado > 0 and k in (0, 2)):
                continue
            y = CONTRAHUELLA * (k + 1)
            z0 = zf + huella * k
            z1 = z0 + (huella if k < 3 else 0.6)
            sillar(p, lado * 0.555, lado * 0.72, -0.15, y - 0.02, z0 + 0.01, z1 - 0.01, P, b=CHAFLAN, bisel=("A", "vertical"), sin=("B",),
                   azar=0.01, semilla=950 + k * 2 + (lado > 0), mellas=1)
    # 5. Musgo en las juntas.
    for k in range(3):
        cojin_musgo(p, (rng.uniform(-0.4, 0.4), CONTRAHUELLA * (k + 1) - 0.004, zf + huella * k + rng.uniform(0.12, 0.25)), 0.07, 0.05, 0.018, 940 + k)
    cojin_musgo(p, (0.3, 0.0, zf - 0.06), 0.18, 0.07, 0.04, 945)
    encaje(f"Escalera_Sendero: origen al pie, 0,20 por detrás de la tabica de abajo (z = {zf:.2f}); abajo a 0,00 local (−0,40), "
           f"arriba a {4 * CONTRAHUELLA:.2f} local (+0,08 en el mundo) desde z = {zf + 3 * huella:.2f} hasta 1,20; cuatro peldaños de 0,12 y huella "
           f"de 0,30; ancho libre 1,10 entre dados; sube hacia +z")
    return p


# ================================================================ Ruinas de arco
#
# Arco del oeste, sobre el arroyo (det-ruina-arco-oeste): 1) arco de nueve dovelas grandes; 2) luz de 1,2 × 1,4 sobre el
# agua; 3) pila derecha de 2,2 y pila izquierda de 1,6; 4) dovelas desiguales, una a punto de caer; 5) musgo por arriba;
# 6) base mojada más oscura (0,3 m); 7) piedras sueltas al pie; 8) los dos frentes iguales (exento).

def ruina_arco_oeste():
    p = piece("Ruina_Arco_Oeste")
    rng = random.Random(101)
    # Medido en la pintura (a 45 px/m): el arco es lo más alto (≈ 1,85 sobre el agua), la pila izquierda llega a
    # ≈ 1,4 y la derecha se queda a la altura del arranque (≈ 0,9). El catálogo decía 1,6 y 2,2: manda la pintura.
    F = 0.8
    z0, z1 = -F / 2, F / 2
    cx, r, rosca, ys = 0.0, 0.5, 0.42, 0.76
    R = r + rosca
    hil = [-0.5, -0.02, 0.26, 0.51, 0.76, 1.04, 1.32]

    def ancho_extrados(y):
        dy = y - ys
        return math.sqrt(max(R * R - dy * dy, 0.0)) if 0 <= dy < R else (R if dy < 0 else 0.0)

    # Pila izquierda: por encima del arranque se ciñe al extradós, hasta 1,42.
    def tope_izq(k):
        ya, yb = hil[k], hil[k + 1]
        if yb <= ys + 0.02:
            return (-1.2, cx - r)
        return (-1.2, cx - ancho_extrados(min(yb, ys + R)) - 0.01)

    # Pila derecha: hasta el arranque y un trozo roto de la hilada siguiente en la esquina.
    def tope_der(k):
        ya, yb = hil[k], hil[k + 1]
        if yb <= ys + 0.02:
            return (cx + r, 1.2)
        if ya < ys + 0.3:
            return (max(cx + ancho_extrados(yb) + 0.01, 0.85), 1.2)
        return None

    # 6. Base mojada: las dos primeras hiladas (hasta 0,26 sobre el agua) de piedra oscura.
    cont = [0]
    for (t, nombre_mat) in ((tope_izq, None), (tope_der, None)):
        machon(p, -1.2, 1.2, hil[:3], z0, z1, 1010 + (t is tope_der), largo=(0.45, 0.6), mat=PO, clara=PO, mellas=0.3, tope=t, contador=cont)
        machon(p, -1.2, 1.2, hil[2:], z0, z1, 1020 + (t is tope_der), largo=(0.4, 0.6), mat=P, mellas=0.55,
               tope=lambda k, t=t: t(k + 2), contador=cont, azar=0.014)
    # 1, 2, 4. Arco de nueve dovelas grandes y desiguales, una a punto de caer.
    arco_dovelas(p, cx, ys, r, rosca, z0 + 0.02, z1 - 0.02, 1030, n=9, mat=PC, otro=P, sale=0.03, desigual=0.05, cae=6)
    # 5. Musgo por arriba: sobre las pilas y en el lomo del arco.
    cojin_musgo(p, (1.02, 1.04 - 0.01, 0.0), 0.16, 0.28, 0.05, 1040, fleco_hacia=(1.0, 0.0), fleco_largo=(0.06, 0.16))
    cojin_musgo(p, (-1.05, 1.32 - 0.012, 0.05), 0.13, 0.28, 0.05, 1041, fleco_hacia=(-1.0, 0.0), fleco_largo=(0.06, 0.16))
    for k, a in enumerate((70.0, 112.0)):
        ar = math.radians(a)
        cojin_musgo(p, (cx + (R + 0.02) * math.cos(ar), ys + (R + 0.02) * math.sin(ar) - 0.03, rng.uniform(-0.15, 0.15)), 0.14, 0.22, 0.045, 1042 + k)
    # Musgo a ras de agua en la base.
    for k, x in enumerate((-1.0, 0.85)):
        cojin_musgo(p, (x, 0.02, z0 - 0.04), 0.2, 0.08, 0.05, 1046 + k)
    # 7. Piedras sueltas al pie, medio hundidas en el agua.
    for k, (x, z, yaw, w, d, hh) in enumerate(((-0.2, -0.55, 18.0, 0.42, 0.34, 0.3), (0.35, 0.62, -25.0, 0.38, 0.3, 0.26), (1.35, -0.3, 40.0, 0.34, 0.3, 0.32))):
        p.push(x, -0.18, z, yaw=yaw)
        sillar(p, -w / 2, w / 2, 0.0, hh, -d / 2, d / 2, PO if k != 1 else P, b=CHAFLAN, bisel=("todo",), sin=("B",), azar=0.02, semilla=1050 + k, mellas=2)
        p.pop()
    encaje(f"Ruina_Arco_Oeste: origen a ras de agua (−1,90 en el mundo); luz libre de {2 * r:.1f} × {ys + r:.2f} entre x = {cx - r:+.2f} y "
           f"{cx + r:+.2f}; clave a {ys + R + 0.06:.2f}; pila izquierda hasta 1,32, derecha hasta 1,04; baja hasta −0,5 bajo el agua")
    return p


# Arco del este (det-ruina-arco-este): 1) medio arco que se corta en el aire; 2) pila izquierda entera; 3) cuatro
# dovelas; 4) bloques caídos al pie; 5) hundido entre matas; 6) musgo; 7) aristas melladas; 8) dorso igual.

def ruina_arco_este():
    p = piece("Ruina_Arco_Este")
    rng = random.Random(111)
    # Medido en la pintura (a 46 px/m): arco bajo y ancho que arranca de una pila baja (≈ 0,5) y llega casi entero a
    # la derecha, donde le falta la última dovela antes de una pila baja; detrás de esa pila, un lienzo suelto más alto
    # (≈ 1,8) de sillares apilados.
    F = 0.8
    z0, z1 = -F / 2, F / 2
    cx, r, rosca, ys = -0.25, 0.58, 0.3, 0.35
    R = r + rosca
    # 2. Pila izquierda entera, hasta el arranque, y su relleno sobre él.
    hil_i = [-0.15, 0.1, 0.35, 0.62]
    machon(p, -1.2, cx - r, hil_i[:3], z0, z1, 1110, largo=(0.32, 0.45), mat=P, mellas=0.6)
    machon(p, -1.2, cx - math.sqrt(R * R - 0.3 ** 2) - 0.01, hil_i[2:], z0, z1, 1111, largo=(0.25, 0.4), mat=PM, mellas=0.6)
    # 1, 3. El arco, al que le falta la dovela de la derecha: se corta en el aire antes de la pila derecha.
    arco_dovelas(p, cx, ys, r, rosca, z0 + 0.02, z1 - 0.02, 1120, n=6, mat=PC, otro=P, sale=0.025, desigual=0.05, faltan=(0,), clave=False)
    # Pila derecha, baja y rota, en la mitad de delante.
    machon(p, 0.58, 1.05, [-0.15, 0.1, 0.35, 0.62], z0, 0.06, 1130, largo=(0.22, 0.4), mat=P, mellas=0.6, azar=0.014,
           tope=lambda k: [(0.58, 1.05), (0.6, 1.05), (0.66, 1.0)][k])
    # Lienzo suelto detrás, más alto y roto arriba en escalones.
    hil_d = [-0.15, 0.18, 0.5, 0.8, 1.1, 1.4, 1.8]

    def tope_d(k):
        return [(0.5, 1.2), (0.5, 1.2), (0.52, 1.18), (0.55, 1.2), (0.62, 1.12), (0.72, 1.05)][k]
    machon(p, 0.5, 1.2, hil_d, 0.08, z1, 1131, largo=(0.25, 0.4), mat=P, mellas=0.6, tope=tope_d, azar=0.014)
    # 4. Bloques caídos al pie, girados y medio hundidos.
    for k, (x, z, yaw, w, d, hh, tilt) in enumerate(((0.2, -0.62, 22.0, 0.4, 0.3, 0.28, 0), (-0.1, 0.6, -30.0, 0.38, 0.3, 0.26, 0),
                                                     (1.35, -0.4, 64.0, 0.34, 0.28, 0.25, 0))):
        p.push(x, -0.1, z, yaw=yaw)
        sillar(p, -w / 2, w / 2, 0.0, hh, -d / 2, d / 2, PM if k == 0 else P, b=CHAFLAN, bisel=("todo",), sin=("B",), azar=0.02,
               semilla=1140 + k, mellas=2)
        p.pop()
    # 6. Musgo arriba y al pie (5: entre matas; las matas las pone el constructor).
    cojin_musgo(p, (-1.08, hil_i[3] - 0.01, 0.0), 0.1, 0.26, 0.05, 1150, fleco_hacia=(0.0, -1.0), fleco_largo=(0.06, 0.15))
    cojin_musgo(p, (0.88, 1.8 - 0.03, 0.25), 0.15, 0.13, 0.05, 1151, fleco_hacia=(1.0, 0.0), fleco_largo=(0.06, 0.15))
    cojin_musgo(p, (0.85, 0.62 - 0.01, -0.15), 0.14, 0.16, 0.04, 1153, fleco_hacia=(0.0, -1.0), fleco_largo=(0.05, 0.12))
    ar = math.radians(118.0)
    cojin_musgo(p, (cx + (R + 0.01) * math.cos(ar), ys + (R + 0.01) * math.sin(ar) - 0.03, 0.0), 0.14, 0.24, 0.04, 1152)
    for k, x in enumerate((-0.9, 0.9, 0.0)):
        cojin_musgo(p, (x, -0.02, z0 - 0.06 + (0.1 if k == 2 else 0.0)), 0.22, 0.1, 0.05, 1155 + k)
    encaje("Ruina_Arco_Este: origen a ras del suelo de fuera (−0,40), hundida 0,15; arco de cinco dovelas (luz de 1,16, clave a 1,23) sobre la "
           "pila izquierda, cortado antes de la pila derecha (0,62); lienzo suelto detrás hasta 1,8")
    return p


# ================================================================ Bloques sueltos
#
# Rasgos (det-bloques-sueltos, det-bloques-arco): 1) sillares de 0,40–0,50 con chaflán, del aparejo del pretil; 2) A:
# cuatro sillares, uno encima de otros dos; 3) B: dos tumbados, uno partido; 4) C: dos apilados y uno caído; 5) aristas
# melladas; 6) cojín de musgo arriba; 7) base medio enterrada 5 cm; 8) cada sillar con su giro de 2–8°.

def _bloque(p, x, y, z, w, h, d, yaw, mat, semilla, mellas=1, b=CHAFLAN):
    p.push(x, y, z, yaw=yaw)
    sillar(p, -w / 2, w / 2, 0.0, h, -d / 2, d / 2, mat, b=b, bisel=("todo",), sin=("B",) if y <= 0.0 else (), azar=0.012, semilla=semilla,
           mellas=mellas)
    p.pop()


def bloques_a():
    p = piece("Bloques_A")
    _bloque(p, -0.24, -0.05, -0.12, 0.46, 0.48, 0.42, 4.0, P, 1201)
    _bloque(p, 0.24, -0.05, -0.16, 0.44, 0.5, 0.44, -6.0, PM, 1202, mellas=2)
    _bloque(p, 0.02, -0.05, 0.24, 0.5, 0.44, 0.36, 3.0, P, 1203)
    _bloque(p, 0.04, 0.44, -0.02, 0.48, 0.42, 0.42, 8.0, P, 1204, mellas=2)
    cojin_musgo(p, (0.08, 0.86 - 0.012, 0.0), 0.16, 0.14, 0.04, 1205, fleco_hacia=(0.0, -1.0), fleco_largo=(0.05, 0.12))
    cojin_musgo(p, (0.3, 0.45 - 0.01, 0.12), 0.1, 0.08, 0.03, 1206)
    cojin_musgo(p, (-0.38, -0.02, -0.3), 0.16, 0.08, 0.045, 1207)
    return p


def bloques_b():
    # Dos sillares tumbados (largos y bajos), uno detrás de otro; el de delante, partido en dos con una grieta y el
    # trozo de la derecha algo caído y girado.
    p = piece("Bloques_B")
    _bloque(p, 0.02, -0.05, 0.13, 0.62, 0.34, 0.32, -5.0, P, 1211)
    p.push(-0.02, -0.05, -0.15, yaw=6.0)
    sillar(p, -0.33, -0.01, 0.0, 0.36, -0.15, 0.15, PM, b=CHAFLAN, bisel=("todo",), sin=("B",), azar=0.012, semilla=1212, mellas=1)
    p.push(0.18, -0.03, 0.0, yaw=-9.0)
    sillar(p, -0.16, 0.16, 0.0, 0.34, -0.15, 0.15, PM, b=CHAFLAN, bisel=("todo",), sin=("B",), azar=0.012, semilla=1213, mellas=2)
    p.pop()
    p.pop()
    cojin_musgo(p, (0.1, 0.29 - 0.008, 0.16), 0.15, 0.1, 0.03, 1214, fleco_hacia=(0.0, 1.0), fleco_largo=(0.04, 0.1))
    cojin_musgo(p, (-0.32, -0.02, -0.25), 0.14, 0.07, 0.04, 1215)
    return p


def bloques_c():
    p = piece("Bloques_C")
    _bloque(p, 0.0, -0.05, 0.0, 0.46, 0.5, 0.42, 3.0, P, 1221)
    _bloque(p, 0.02, 0.45, 0.01, 0.42, 0.5, 0.4, -7.0, PM, 1222, mellas=2)
    # El caído, tumbado al pie y medio hundido.
    p.push(-0.12, -0.08, -0.42, yaw=24.0)
    sillar(p, -0.24, 0.24, 0.0, 0.26, -0.15, 0.15, P, b=CHAFLAN, bisel=("todo",), sin=("B",), azar=0.015, semilla=1223, mellas=2)
    p.pop()
    cojin_musgo(p, (0.05, 0.95 - 0.012, 0.02), 0.14, 0.12, 0.035, 1224, fleco_hacia=(1.0, -0.4), fleco_largo=(0.05, 0.12))
    cojin_musgo(p, (-0.1, 0.17, -0.42), 0.1, 0.07, 0.025, 1225)
    return p


# ================================================================ Losas de los bordes de los caminos
#
# Rasgos (det-camino-losas): 1) contorno de cinco a siete lados irregulares; 2) canto redondeado; 3) cara de arriba algo
# abombada; 4) un borde partido; 5) grueso de 0,08 con la cara de abajo plana; 6) A con una grieta; 7) B con un
# desconchón en una esquina; 8) C casi redonda.

LOSA_Y0 = -0.05     # la losa se hunde 5 cm: asoma 3 cm sobre el suelo


def _corta(poli, punto, normal, separa):
    """Parte un polígono convexo por la recta que pasa por `punto` con normal `normal`; cada mitad se aparta `separa`."""
    def lado(q):
        return (q[0] - punto[0]) * normal[0] + (q[1] - punto[1]) * normal[1]

    mitades = []
    for s in (1, -1):
        out = []
        n = len(poli)
        for i in range(n):
            a, b = poli[i], poli[(i + 1) % n]
            da, db = s * lado(a), s * lado(b)
            if da >= 0:
                out.append(a)
            if da * db < 0:
                t = da / (da - db)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        mitades.append([(q[0] + s * normal[0] * separa, q[1] + s * normal[1] * separa) for q in out])
    return mitades


def losa_a():
    p = piece("Losa_A")
    # El contorno sale de una losa de prueba que no se exporta; la pieza son dos trozos separados por una grieta.
    prueba = Piece("_contorno")
    pts, _r = losa_suelta(prueba, (0.0, 0.0), 0.45, 0.3, 0.08, 1301, lados=7, mat=LOSA, y0=LOSA_Y0)
    prueba.bm.free()
    a, b = _corta(antihorario(pts), (0.08, 0.0), (0.94, 0.34), 0.008)
    for k, poli in enumerate((a, b)):
        cx = sum(q[0] for q in poli) / len(poli)
        cz = sum(q[1] for q in poli) / len(poli)
        prisma(p, poli, LOSA_Y0, LOSA_Y0 + 0.08 - 0.006 * k, LOSA, b=0.022, abajo=0.012, sin=(),
               alza=lambda x, z, cx=cx, cz=cz: 0.01 * max(0.0, 1.0 - ((x - cx) ** 2 + (z - cz) ** 2) / 0.12))
    cojin_musgo(p, (0.1, LOSA_Y0 + 0.08, 0.03), 0.05, 0.12, 0.012, 1302)
    return p


def losa_b():
    p = piece("Losa_B")
    losa_suelta(p, (0.0, 0.0), 0.35, 0.275, 0.08, 1311, lados=6, mat=LOSA, desconchon=40.0, partido=200.0, y0=LOSA_Y0)
    return p


def losa_c():
    p = piece("Losa_C")
    losa_suelta(p, (0.0, 0.0), 0.3, 0.225, 0.08, 1321, lados=7, mat=LOSA, redonda=True, partido=120.0, y0=LOSA_Y0)
    return p


# ================================================================ Piezas y exportación

PIEZAS = [muro_tramo_a, muro_tramo_b, muro_tramo_c, muro_remate_a, muro_remate_b, pilar_anillo, escalinata_entrada, poste_farol_arco, poste_farol_bajo,
          farol, farol_grande, farol_colgante, escalera_sendero, ruina_arco_oeste, ruina_arco_este, bloques_a, bloques_b, bloques_c,
          losa_a, losa_b, losa_c]

for hacer in PIEZAS:
    hacer()

encaje(f"Losa_A/B/C: cara de abajo a {LOSA_Y0:.2f} y de arriba a {LOSA_Y0 + 0.08:+.2f} sobre el origen (asoman 3 cm)")

termina_corazon(collection_name="CorazonAnillo", view="sur", fondo=FONDO_BOSQUE)
