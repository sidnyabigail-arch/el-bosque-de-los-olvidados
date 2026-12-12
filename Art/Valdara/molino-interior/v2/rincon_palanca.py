"""Esquina de la palanca del molino (v2), adaptada de la viñeta ganadora A (Art/Valdara/comparacion-palanca/A/vineta.py)
a las medidas REALES del vestíbulo: palanca con eje en (1,20; 1,30; 7,33), compuerta SlidingGate de 1,4 × 2 m centrada en
x = −2,0 (vano x −2,7…−1,3, y 0…2,0) y viga del golpe a 2,55–2,80 m, 0,5 m delante del muro (z = 6,79…7,01).

Cada pieza lleva en su nombre qué es y en su docstring dónde va el origen. Marco de Unity (ver base.py).
Lo que la comparación ciega dijo de A y se corrige aquí: poleas de hierro con radios y horquilla (no discos grises), la
cadena abraza el tambor y las poleas, menos atrezo que compita con el pomo, remate de los extremos del muro, luz que
sostiene el rincón (la pone el constructor: foco con sombras desde el farol colgado de la viga).
"""
from base import *  # noqa: F401,F403

P = Vector((1.20, 1.30, 7.33))          # eje de la palanca (el objeto «Eje» del juego)
ZP = ZW - 0.20                          # plano de la vara y su pomo
ZG = ZW - 0.14                          # plano de los engranajes y del cuadrante
ZCH = ZW - 0.19                         # plano de cadenas y poleas
ZPLACA = ZW - 0.088                     # cara de delante del tablero
D_PIN = Vector((-0.38, 0.13, 0.0))      # del piñón (eje de la palanca) al engranaje grande
GEAR = Vector((P.x + D_PIN.x, P.y + D_PIN.y, ZG))
R_TAMBOR = 0.078
X_CADENA_TAMBOR = GEAR.x + R_TAMBOR
Y_POLEA = 2.66                          # eje de las poleas
R_POLEA = 0.105
X_COMP = -2.0                           # eje de la compuerta
X_P1 = X_COMP + R_POLEA
X_P2 = X_CADENA_TAMBOR - R_POLEA
LAMP = Vector((1.95, 1.98, 7.20))       # centro del farol colgante


def y_arriba(d):
    d = Vector(d).normalized()
    return (0, 0, 1) if abs(d.y) > 0.9 else (0, 1, 0)


def bar(f, a, b, w, h, bisel=0.008, **kw):
    """Barra de sección w × h entre a y b, con la cara de h hacia arriba (o hacia z si es vertical)."""
    f.barra(a, b, w, h, arriba=y_arriba(Vector(b) - Vector(a)), bisel=bisel, **kw)


def fase_engrane(centro_a, centro_b, dientes_a, dientes_b, eje=(0, 0, 1)):
    """Fases `giro` de dos ruedas que engranan: diente de A mirando a B y hueco de B mirando a A."""
    u, w, e = LF.base_ortonormal(eje)
    d = Vector(centro_b) - Vector(centro_a)
    ab = atan2(d.dot(w), d.dot(u))
    ba = ab + pi
    pa, pb = 2 * pi / dientes_a, 2 * pi / dientes_b
    return ab, ba - 0.5 * pb


# ============================================================================= tablero y placa (fijos al muro)
def tablero_y_placa():
    """Tablero de roble contra el muro con dos pletinas que se doblan hasta la piedra y se anclan con pernos, y la placa de
    hierro de la palanca (origen en 0,0,0 del molino)."""
    import random
    rng = random.Random(45)
    pz = Pieza("Palanca_Tablero")
    x0, x1 = 0.46, 1.64
    xs = [x0 + (x1 - x0) * i / 5 for i in range(6)]
    for i in range(5):
        xa, xb = xs[i], xs[i + 1]
        pz["MolTablaV"].caja(((xa + xb) / 2, 1.39 + rng.uniform(-0.004, 0.004), ZW - 0.058), (xb - xa - 0.006, 0.92, 0.06),
                             bisel=0.006, grano="y", off=(rng.random() * 3, rng.random() * 3),
                             tinte=(rng.uniform(0.9, 1.05), rng.uniform(0.3, 0.7), 0, 1))
    # dos pletinas horizontales que cruzan el tablero y se doblan hasta la piedra (como en la viñeta B)
    for yy in (1.03, 1.73):
        pz["MolHierro"].caja(((x0 + x1) / 2, yy, ZW - 0.095), (x1 - x0 + 0.02, 0.075, 0.014), bisel=0.003)
        for xx in (x0 - 0.01, x1 + 0.01):
            pz["MolHierro"].caja((xx, yy, ZW - 0.058), (0.014, 0.075, 0.088), bisel=0.003)   # doblez hacia el muro
        for xx in xs[:-1]:
            pz["MolHierro"].perno((xx + 0.115, yy, ZW - 0.1), (0, 0, -1), r=0.017, alto=0.013, seg=5)
        for xx in (x0 + 0.03, x1 - 0.03):
            pz["MolLaton"].perno((xx, yy, ZW - 0.1), (0, 0, -1), r=0.02, alto=0.015, seg=6)    # cabezas de latón en los extremos
    # placa de hierro forjado de la palanca, fijada al tablero
    pl = pz["MolHierro"]
    cx = P.x
    pts = [(cx - 0.34, 0.99), (cx + 0.26, 0.99), (cx + 0.29, 1.05), (cx + 0.29, 1.62), (cx + 0.21, 1.76), (cx + 0.04, 1.84),
           (cx - 0.13, 1.76), (cx - 0.35, 1.62), (cx - 0.37, 1.05)]
    pl.poligono(pts, -0.022, origen=(0, 0, ZPLACA), eje_u=(1, 0, 0), eje_v=(0, 1, 0), bisel=0.005, segs=2)
    for (bx, by) in ((cx + 0.04, 1.74), (cx + 0.04, 1.03), (cx - 0.26, 1.34), (cx + 0.225, 1.34)):
        pl.perno((bx, by, ZPLACA - 0.022), (0, 0, -1), r=0.018, alto=0.016, seg=5)
        pz["MolLaton"].torno((bx, by, ZPLACA - 0.0215), (0, 0, -1),
                             [(0, 0), (0.02, 0), (0.019, 0.006), (0.013, 0.015), (0.0, 0.019)], seg=8)   # tapa de latón
    return pz


# ============================================================================= cuadrante dentado (fijo)
def cuadrante():
    """Cuadrante de hierro dentado sobre separadores atornillados; enseña el recorrido de la vara (−45°…+45°)."""
    pz = Pieza("Palanca_Cuadrante")
    he = pz["MolHierro"]
    R, ancho = 0.355, 0.034
    th = [-50 + 100 * i / 12 for i in range(13)]
    pts = [Vector((P.x + R * sin(radians(t)), P.y + R * cos(radians(t)), ZG)) for t in th]
    for a, b in zip(pts[:-1], pts[1:]):
        he.barra(a, b, 0.03, ancho, arriba=Vector((b.x - P.x, b.y - P.y, 0)), bisel=0.004)
    for t in range(-50, 51, 10):
        c = Vector((P.x + (R + 0.024) * sin(radians(t)), P.y + (R + 0.024) * cos(radians(t)), ZG))
        e = Vector((sin(radians(t)), cos(radians(t)), 0))
        he.barra(c - e * 0.008, c + e * 0.014, 0.03, 0.014, arriba=Vector((0, 0, 1)), bisel=0.0)
    for t in (-44, 0, 44):
        c = Vector((P.x + R * sin(radians(t)), P.y + R * cos(radians(t)), ZG))
        he.perno(c + Vector((0, 0, -0.032)), (0, 0, -1), r=0.014, alto=0.012, seg=5)
        he.torno(c + Vector((0, 0, 0.002)), (0, 0, 1), [(0, 0), (0.014, 0), (0.014, 0.016), (0, 0.016)], seg=6)
    return pz


# ============================================================================= vara, empuñadura, pomo (giran con la palanca)
def vara():
    """Vara de madera pulida, afilada hacia arriba, con empuñadura de cuerda enrollada y abrazaderas. Vertical, en reposo
    neutro (el juego la inclina ±35° alrededor del eje). Origen: el eje de la palanca P (1,20; 1,30; 7,33)."""
    pz = Pieza("Palanca_Vara", pivote=P)
    perfil = [(0.0, -0.11), (0.030, -0.11), (0.039, -0.09), (0.040, -0.02), (0.037, 0.18), (0.032, 0.34), (0.030, 0.47),
              (0.024, 0.51), (0.0, 0.51)]
    base = Vector((P.x, P.y, ZP))
    pz["MolMielV"].torno(base, (0, 1, 0), perfil, seg=12, grano="y")
    pf = [(0.0, 0.27)]
    h = 0.27
    while h < 0.46:
        pf += [(0.0385, h), (0.0440, h + 0.0095)]
        h += 0.019
    pf += [(0.0385, h), (0.0, h)]
    pz["MolCuerda"].torno(base, (0, 1, 0), pf, seg=9)
    he = pz["MolHierro"]
    for (h0, ww) in ((-0.095, 0.03), (0.07, 0.024), (0.24, 0.02), (0.47, 0.02)):
        r0 = 0.040 if h0 < 0.2 else 0.0345
        he.torno(base, (0, 1, 0), [(0.0, h0), (r0 + 0.005, h0), (r0 + 0.005, h0 + ww), (0.0, h0 + ww)], seg=12)
    # perno de eje con su horquilla, hacia el tablero, y tapa de latón delante
    he.torno((P.x, P.y, ZP + 0.0), (0, 0, 1), [(0, 0), (0.017, 0), (0.017, 0.12), (0, 0.12)], seg=8)
    he.torno((P.x, P.y, ZP - 0.036), (0, 0, -1), [(0, 0), (0.048, 0), (0.048, 0.008), (0, 0.008)], seg=12)
    pz["MolLaton"].torno((P.x, P.y, ZP - 0.044), (0, 0, -1),
                         [(0, 0), (0.037, 0), (0.040, 0.008), (0.034, 0.02), (0.0, 0.026)], seg=12)
    pz["MolLaton"].torno((P.x, P.y + 0.07, ZP), (0, 1, 0), [(0.0, 0), (0.034, 0), (0.034, 0.014), (0, 0.014)], seg=10)
    # pestillo: bloque de hierro en la vara, que roza el cuadrante
    he.caja((P.x, P.y + 0.30, ZP + 0.045), (0.026, 0.05, 0.05), bisel=0.005)
    pinon(pz)
    return pz


def pomo():
    """Pomo de latón torneado en pera, MALLA HIJA separada (el juego lo hace brillar con PalancaResalte). Origen: su centro,
    en la vara a 0,50 m del eje (el constructor lo cuelga de «Eje» en (0; 0,50; −0,055))."""
    c = Vector((P.x, P.y + 0.50, ZP))
    pz = Pieza("Palanca_Pomo", pivote=c)
    k = 1.22
    pf = [(0, 0), (0.030 * k, 0), (0.031 * k, 0.014), (0.024 * k, 0.022), (0.020 * k, 0.033), (0.027 * k, 0.045),
          (0.046 * k, 0.058), (0.056 * k, 0.076), (0.055 * k, 0.096), (0.046 * k, 0.114), (0.030 * k, 0.126),
          (0.014 * k, 0.133), (0, 0.135)]
    pz["MolLaton"].torno(c + Vector((0, -0.07, 0)), (0, 1, 0), pf, seg=20, grano="y")
    return pz


def pinon(pz):
    """Piñón de 8 dientes de hierro en el eje de la palanca, dentro de la malla de la vara (gira con ella). Fase tal que
    engrana con el engranaje grande con la vara vertical; el engranaje gira −½ del ángulo de la vara y sigue engranando."""
    ctr = Vector((P.x, P.y, ZG))
    giro_pin, _ = fase_engrane(ctr, GEAR, 8, 16)
    pz["MolHierro"].engranaje(ctr, (0, 0, 1), 8, 0.118, 0.162, 0.082, 0.030, rayos=4, r_cubo=0.032, ancho_cubo=0.03,
                              giro=giro_pin, grano="z")


# ============================================================================= mecanismo (giran con la vara vía el constructor)
def engranaje_grande():
    """Engranaje grande de 16 dientes con su eje, soporte y tambor de madera donde se enrolla la cadena. Origen: su
    centro (el constructor lo gira −½ del ángulo de la vara: lleva el piñón por dentro de «Palanca_Vara»)."""
    pz = Pieza("Mecanismo_Engranaje", pivote=GEAR)
    ctr = Vector(GEAR)
    _, giro_g = fase_engrane(Vector((P.x, P.y, ZG)), GEAR, 8, 16)
    pz["MolHierro"].engranaje(ctr, (0, 0, 1), 16, 0.238, 0.282, 0.200, 0.030, rayos=5, r_cubo=0.05, ancho_cubo=0.05,
                              giro=giro_g, grano="z")
    he = pz["MolHierro"]
    he.torno((GEAR.x, GEAR.y, ZG + 0.043), (0, 0, 1), [(0, 0), (0.02, 0), (0.02, 0.18), (0.0, 0.18)], seg=8)   # eje
    he.caja((GEAR.x, GEAR.y, ZG + 0.03), (0.14, 0.14, 0.026), bisel=0.01, segs=2, rot=(0, 0, radians(45)))
    for k in range(4):
        a = radians(45 + 90 * k)
        he.perno((GEAR.x + 0.07 * cos(a), GEAR.y + 0.07 * sin(a), ZG + 0.043), (0, 0, 1), r=0.012, alto=0.011)
    pz["MolLaton"].torno((GEAR.x, GEAR.y, ZG - 0.106), (0, 0, -1),
                         [(0, 0), (0.040, 0), (0.044, 0.008), (0.036, 0.024), (0.0, 0.032)], seg=12)       # capuchón
    pz["MolMiel"].torno((GEAR.x, GEAR.y, ZG - 0.025), (0, 0, -1),
                        [(0, 0), (0.088, 0), (0.088, 0.012), (0.066, 0.015), (0.066, 0.066), (0.088, 0.069), (0.088, 0.082),
                         (0, 0.082)], seg=16, grano="z")                                                     # tambor
    return pz


def polea(nombre, cx):
    """Polea de hierro con llanta acanalada, seis radios y cubo, en horquilla de hierro atornillada al muro por una
    placa. Eje a lo largo de z; origen: el eje de la polea."""
    pz = Pieza(nombre, pivote=(cx, Y_POLEA, ZCH))
    he = pz["MolHierro"]
    c = Vector((cx, Y_POLEA, ZCH))
    R = 0.118
    perfil = [(0.0, -0.027), (0.07, -0.027), (R, -0.027), (R, -0.019), (R - 0.026, -0.010), (R - 0.030, 0.0),
              (R - 0.026, 0.010), (R, 0.019), (R, 0.027), (0.07, 0.027), (0.0, 0.027)]
    # llanta: solo el aro (los radios la unen al cubo; el centro queda vacío entre radios)
    aro = [(R - 0.034, -0.027), (R, -0.027), (R, -0.019), (R - 0.026, -0.010), (R - 0.030, 0.0), (R - 0.026, 0.010), (R, 0.019),
           (R, 0.027), (R - 0.034, 0.027), (R - 0.034, -0.027)]
    he.torno(c - Vector((0, 0, 0.027)), (0, 0, 1), [(r, h + 0.027) for r, h in aro], seg=26)
    for k in range(6):
        a = radians(30 + 60 * k)
        he.barra(c, c + Vector((cos(a), sin(a), 0)) * (R - 0.03), 0.014, 0.016, arriba=(0, 0, 1), bisel=0.002)
    he.torno(c - Vector((0, 0, 0.034)), (0, 0, 1), [(0, 0), (0.026, 0), (0.026, 0.068), (0, 0.068)], seg=10)
    # horquilla: dos tirantes finos con ojo en el eje (no tapan la polea), brazo al muro y placa atornillada
    ojo = [(0.05 * cos(radians(a)), 0.05 * sin(radians(a))) for a in range(60, -241, -30)]
    for sz in (-0.041, 0.041):
        he.poligono([(-0.025, 0.19), (0.025, 0.19)] + ojo, 0.012, origen=(cx, Y_POLEA, ZCH + sz - 0.006),
                    eje_u=(1, 0, 0), eje_v=(0, 1, 0), bisel=0.003)
    he.caja((cx, Y_POLEA + 0.19, (ZCH + ZW) / 2), (0.10, 0.025, ZW - ZCH + 0.05), bisel=0.004, segs=1)   # brazo al muro
    he.caja((cx, Y_POLEA + 0.19, ZW - 0.01), (0.17, 0.20, 0.02), bisel=0.004)                           # placa en el muro
    for dx, dy in ((-0.06, -0.07), (0.06, -0.07), (-0.06, 0.07), (0.06, 0.07)):
        he.perno((cx + dx, Y_POLEA + 0.19 + dy, ZW - 0.02), (0, 0, -1), r=0.012, alto=0.01, seg=5)
    he.torno((cx, Y_POLEA, ZCH - 0.062), (0, 0, 1), [(0, 0), (0.014, 0), (0.014, 0.124), (0, 0.124)], seg=8)   # eje
    for sz in (-0.066, 0.066):
        he.perno((cx, Y_POLEA, ZCH + sz), (0, 0, 1 if sz > 0 else -1), r=0.022, alto=0.016, seg=6)
    return pz


def cadena_izado():
    """Cadena de izado: anilla de la compuerta → polea 1 → tramo horizontal → polea 2 → tambor, que abraza (viñeta A,
    corregida: antes pasaba por delante). Origen 0,0,0. La parte vertical que baja a la compuerta es otra pieza (se estira)."""
    pz = Pieza("Mecanismo_Cadena")
    y = ZCH
    ruta = [Vector((X_P1 - R_POLEA, 2.05, y)), Vector((X_P1 - R_POLEA, Y_POLEA, y))]
    ruta += [Vector(p) for p in arco((X_P1, Y_POLEA, y), R_POLEA, 180, 90, 8, (1, 0, 0), (0, 1, 0))][1:]
    ruta += [Vector(p) for p in arco((X_P2, Y_POLEA, y), R_POLEA, 90, 0, 8, (1, 0, 0), (0, 1, 0))][1:]
    ruta += [Vector((X_CADENA_TAMBOR, GEAR.y, y))]
    ruta += [Vector(p) for p in arco((GEAR.x, GEAR.y, y), R_TAMBOR, 0, -150, 10, (1, 0, 0), (0, 1, 0))][1:]
    cadena(pz["MolHierro"], ruta, paso=0.040, a=0.0285, b=0.0185, hilo=0.0085, ref_plano=(0, 0, 1))
    return pz


# ============================================================================= compuerta: marco, guías, hoja, umbral con ranura
YC = 2.0                                  # techo del vano
X_CAD_COMP = X_P1 - R_POLEA               # x por donde baja la cadena de la compuerta
Z_HF = 7.565                              # cara delantera (hacia el vestíbulo) de las tablas de la hoja
Z_HB = 7.635                              # cara trasera


def marco_compuerta():
    """Dos jambas de roble con chapa de hierro y pernos, dintel de madera sobre el vano y el forro de hierro de las guías por
    el que corre la hoja (chapa en el canto del vano con labios delante y detrás de la hoja). Origen 0,0,0. Vano real:
    x −2,7…−1,3, y 0…2,0; muro de z 7,475 a 7,725; hoja entre z 7,565 y 7,635."""
    import random
    rng = random.Random(44)
    pz = Pieza("Marco_Compuerta")
    for xm in (-2.775, -1.225):
        pz["MolVigaV"].caja((xm, 1.10, ZW - 0.06), (0.15, 2.20, 0.12), bisel=0.014, segs=2, grano="y", rng=rng,
                            off=(rng.random() * 3, 0))
        pz["MolHierro"].caja((xm, 1.10, ZW - 0.1215), (0.11, 2.16, 0.011), bisel=0.002)               # chapa de refuerzo
        for yy in (0.18, 0.62, 1.06, 1.50, 1.90):
            pz["MolHierro"].perno((xm, yy, ZW - 0.1265), (0, 0, -1), r=0.015, alto=0.011, seg=5)
    pz["MolViga"].caja((-2.0, YC + 0.10, ZW - 0.07), (1.80, 0.20, 0.14), bisel=0.016, segs=2, grano="x", rng=rng)   # dintel
    for xm in (-2.775, -1.225):
        pz["MolHierro"].caja((xm, YC + 0.10, ZW - 0.1445), (0.19, 0.07, 0.011), bisel=0.003)          # abrazadera del dintel
        for dx in (-0.06, 0.06):
            pz["MolHierro"].perno((xm + dx, YC + 0.10, ZW - 0.15), (0, 0, -1), r=0.014, alto=0.011, seg=5)
    # forro de hierro de las guías: chapa en el canto del vano, y labios delante y detrás de la hoja
    for xv, s in ((-2.70, 1), (-1.30, -1)):
        z0, z1 = ZW - 0.12, 7.725
        pz["MolHierro"].caja((xv + s * 0.006, YC / 2, (z0 + z1) / 2), (0.012, YC, z1 - z0), bisel=0.002)
        for za, zb in ((Z_HF - 0.0125, Z_HF), (Z_HB, Z_HB + 0.0125)):
            pz["MolHierro"].caja((xv + s * 0.0275, YC / 2, (za + zb) / 2), (0.045, YC, zb - za), bisel=0.002)
        pz["MolHierro"].caja((xv + s * 0.025, YC / 2, ZW - 0.1175), (0.05, YC, 0.011), bisel=0.002)    # labio delantero del marco
        for yy in (0.15, 0.5, 0.85, 1.2, 1.55, 1.9):
            pz["MolHierro"].perno((xv + s * 0.03, yy, ZW - 0.1235), (0, 0, -1), r=0.012, alto=0.009, seg=5)
    # guarda-cadena: placa con ojo en el frente del dintel por donde la cadena entra hacia la hoja
    pz["MolHierro"].caja((X_CAD_COMP, YC + 0.10, ZW - 0.1445), (0.10, 0.12, 0.011), bisel=0.003)
    pz["MolHierro"].caja((X_CAD_COMP, YC + 0.045, ZW - 0.165), (0.07, 0.05, 0.06), bisel=0.004)
    pz["MolHierro"].perno((X_CAD_COMP - 0.032, YC + 0.14, ZW - 0.15), (0, 0, -1), r=0.012, alto=0.01, seg=5)
    pz["MolHierro"].perno((X_CAD_COMP + 0.032, YC + 0.14, ZW - 0.15), (0, 0, -1), r=0.012, alto=0.01, seg=5)
    return pz


def hoja_compuerta():
    """Hoja de seis tablas verticales (anchos y largos distintos, fibra de verdad) con tres flejes de hierro remachados y
    anilla de izado. Origen: la base de la hoja, centrada en el muro (−2,0; 0; 7,6): el constructor la cuelga de
    «Compuerta del cuarto», que se hunde 2,05 m al abrir."""
    import random
    rng = random.Random(46)
    pz = Pieza("Hoja_Compuerta", pivote=(-2.0, 0.0, 7.6))
    nt, x0, x1 = 6, -2.66, -1.34
    anchos = [rng.uniform(0.85, 1.15) for _ in range(nt)]
    tot = sum(anchos)
    xs = [x0]
    for a in anchos:
        xs.append(xs[-1] + (x1 - x0) * a / tot)
    for i in range(nt):
        xa, xb = xs[i], xs[i + 1]
        y0 = 0.01 + rng.uniform(0, 0.012)
        y1 = 1.97 - rng.uniform(0, 0.014)
        pz["MolTablaV"].caja(((xa + xb) / 2, (y0 + y1) / 2, (Z_HF + Z_HB) / 2), (xb - xa - 0.006, y1 - y0, Z_HB - Z_HF),
                             bisel=0.005, segs=2, grano="y", off=(rng.random() * 3, rng.random() * 3),
                             tinte=(rng.uniform(0.85, 1.05), rng.uniform(0.3, 0.7), 0, 1))
    zf = Z_HF
    for yy in (0.34, 1.0, 1.66):
        pz["MolHierro"].caja((-2.0, yy, zf - 0.0065), (1.26, 0.085, 0.013), bisel=0.003)
        for xa, xb in zip(xs[:-1], xs[1:]):
            pz["MolHierro"].perno(((xa + xb) / 2, yy, zf - 0.0125), (0, 0, -1), r=0.014, alto=0.012, seg=5)
    pz["MolHierro"].caja((-2.0, 1.90, zf - 0.0125), (0.16, 0.07, 0.025), bisel=0.004)                  # chapa del gancho
    pz["MolHierro"].tubo(arco((-2.0, 1.93, zf - 0.034), 0.034, 0, 360, 14, (1, 0, 0), (0, 1, 0)), 0.009, seg=5, tapas=False)
    return pz


def cadena_compuerta():
    """Tramo de cadena que baja de la polea 1 hasta el guarda-cadena del dintel, donde entra hacia la hoja. Es estática (la
    cadena de la hoja queda tapada por el dintel). Origen: el borde izquierdo de la polea 1."""
    pz = Pieza("Cadena_Compuerta", pivote=(X_CAD_COMP, Y_POLEA, ZCH))
    cadena(pz["MolHierro"], [Vector((X_CAD_COMP, YC + 0.10, ZCH)), Vector((X_CAD_COMP, Y_POLEA, ZCH))], paso=0.040, a=0.0285,
           b=0.0185, hilo=0.0085, ref_plano=(0, 0, 1))
    return pz


def umbral_compuerta():
    """Umbral de piedra de la compuerta con la ranura por la que se hunde la hoja: forrada de hierro, el fondo oscuro. Origen
    0,0,0. Cubre z 7,355…7,725 y x −2,7…−1,3; 3 cm sobre el suelo."""
    pz = Pieza("Umbral_Compuerta")
    x0, x1, y1 = -2.7, -1.3, 0.032
    zf0, zf1, zb0, zb1 = ZW - 0.12, Z_HF - 0.03, Z_HB + 0.03, 7.725
    for (za, zb, off) in ((zf0, zf1, (0.2, 0.3)), (zb0, zb1, (0.6, 0.1))):
        pz["MolPiedra"].caja(((x0 + x1) / 2, y1 / 2, (za + zb) / 2), (x1 - x0, y1, zb - za), bisel=0.006, off=off,
                             tinte=(1.0, 0.5, 0.1, 1))
    pz["MolMortero"].caja(((x0 + x1) / 2, 0.0, (zf1 + zb0) / 2), (x1 - x0 - 0.004, 0.02, zb0 - zf1), bisel=0.0)   # fondo
    for z in (zf1, zb0):
        pz["MolHierro"].caja(((x0 + x1) / 2, y1 - 0.003, z + (0.005 if z == zb0 else -0.005)), (x1 - x0, 0.007, 0.012),
                             bisel=0.002)
    return pz


# ============================================================================= luz: farol colgado de la viga con brazo y cadena
def farol():
    """Farol hexagonal de hierro y latón colgado de la viga por una cadena corta y un brazo de forja con voluta (viñeta B).
    El cristal va aparte, material «Luz miel» (MolCristal), para la luz viva. Origen: el centro de la llama."""
    F = LAMP
    pz = Pieza("Farol_Colgante", pivote=F)
    S = 1.28
    yb = F.y - 0.115 * S
    yt = F.y + 0.085 * S
    hexs = dict(seg=6, giro0=pi / 6)
    he = pz["MolHierro"]
    he.torno((F.x, yb, F.z), (0, 1, 0), [(0, 0), (0.060 * S, 0), (0.078 * S, 0.012), (0.098 * S, 0.022), (0.098 * S, 0.034),
                                          (0.088 * S, 0.04), (0.0, 0.04)], **hexs)
    for k in range(6):
        a = pi / 6 + k * pi / 3
        px, pzz = F.x + 0.088 * S * cos(a), F.z + 0.088 * S * sin(a)
        he.barra((px, yb + 0.03, pzz), (px, yt, pzz), 0.013, 0.013, arriba=(cos(a), 0, sin(a)), bisel=0.002)
        he.perno((px, yt, pzz), (0, 1, 0), r=0.011, alto=0.012, seg=5)
    he.torno((F.x, yt - 0.006, F.z), (0, 1, 0), [(0, 0), (0.100 * S, 0), (0.104 * S, 0.012), (0.092 * S, 0.018), (0.0, 0.018)],
             **hexs)
    la = pz["MolLaton"]
    la.torno((F.x, yt + 0.012, F.z), (0, 1, 0), [(0.0, 0), (0.094 * S, 0), (0.072 * S, 0.038 * S), (0.034 * S, 0.062 * S),
                                                  (0.0, 0.066 * S)], **hexs)
    y2 = yt + 0.012 + 0.066 * S
    la.torno((F.x, y2 - 0.004, F.z), (0, 1, 0), [(0, 0), (0.030 * S, 0), (0.030 * S, 0.026), (0.040 * S, 0.030),
                                                  (0.040 * S, 0.040), (0.0, 0.044)], seg=10)
    la.tubo(arco((F.x, y2 + 0.074, F.z), 0.028 * S, -90, 270, 12, (1, 0, 0), (0, 1, 0)), 0.0085, seg=5, tapas=False)
    la.torno((F.x, yb - 0.012, F.z), (0, 1, 0), [(0, 0), (0.050 * S, 0), (0.060 * S, 0.012), (0.0, 0.016)], seg=10)
    # cristal y llama
    pz["MolCristal"].torno((F.x, yb + 0.034, F.z), (0, 1, 0), [(0, 0), (0.0775 * S, 0), (0.0775 * S, 0.162 * S), (0, 0.162 * S)],
                           **hexs)
    # cadena, hasta el gancho del brazo de forja
    y_gancho = 2.50
    cadena(he, [Vector((F.x, y_gancho - 0.04, F.z)), Vector((F.x, y2 + 0.074 + 0.028 * S, F.z))], paso=0.040, a=0.0285,
           b=0.0185, hilo=0.0085, ref_plano=(1, 0, 0), inicio=0.005)
    # brazo de forja: pletina atornillada a la cara de la viga que mira al muro (z 7,01), con voluta y gancho
    zb = 7.01
    he.caja((F.x, 2.62, zb + 0.01), (0.10, 0.15, 0.02), bisel=0.004)                                      # placa en la viga
    for dy in (-0.05, 0.05):
        he.perno((F.x, 2.62 + dy, zb - 0.002), (0, 0, -1), r=0.014, alto=0.012, seg=5)
    he.barra((F.x, 2.60, zb + 0.01), (F.x, 2.60, F.z + 0.02), 0.03, 0.022, arriba=(0, 1, 0), bisel=0.004)
    he.tubo(arco((F.x, 2.60 - 0.03, F.z - 0.0), 0.03, 90, 450, 14, (0, 0, 1), (0, 1, 0)), 0.0085, seg=5, tapas=False)
    he.torno((F.x, y_gancho, F.z), (0, 1, 0), [(0.014, 0.0), (0.014, 0.10), (0.006, 0.10)], seg=6)
    return pz


# ============================================================================= viga del golpe y poste
def viga_del_golpe():
    """Viga alta de pared a pared (x ±3,85; y 2,55…2,80; z 6,79…7,01), publicada para R2 (e1/viga.md). Con cuatro
    abrazaderas de hierro con pernos, jabalcones a las dos paredes y un calce central que sube a 2,86. Origen: (0; 0; 6,9)."""
    import random
    rng = random.Random(43)
    pz = Pieza("Viga_del_golpe", pivote=(0, 0, 6.9))
    pz["MolViga"].caja((0, 2.675, 6.90), (7.70, 0.25, 0.22), bisel=0.022, segs=2, grano="x", rng=rng, jit=0.0)
    he = pz["MolHierro"]
    for x in (-3.55, -1.2, 1.2, 3.55):
        he.caja((x, 2.675, 6.90), (0.07, 0.272, 0.242), bisel=0.004)
        for dy in (-0.07, 0.07):
            he.perno((x, 2.675 + dy, 6.781), (0, 0, -1), r=0.016, alto=0.014, seg=5)
    # jabalcones a las paredes y calce central
    for s in (-1, 1):
        bar(pz["MolViga"], (s * 3.85, 2.05, 6.9), (s * 3.3, 2.56, 6.9), 0.11, 0.14, bisel=0.012, segs=2)
        he.caja((s * 3.78, 2.12, 6.9), (0.05, 0.09, 0.15), bisel=0.003)
    pz["MolMiel"].caja((0, 2.83, 6.90), (0.30, 0.06, 0.16), bisel=0.01, segs=2)
    return pz


def poste_soporte_a():
    """Poste cuadrado de 2,55 m con basa de piedra, capitel, abrazaderas de hierro y tornapunta, bajo la viga (en x = ±3,0;
    z = 6,9). Origen: pie del poste."""
    pz = Pieza("Poste_Soporte_A")
    pz["MolPiedra"].caja((0, 0.08, 0), (0.34, 0.16, 0.34), bisel=0.035, segs=2, off=(0.3, 0.4), tinte=(0.95, 0.4, 0.15, 1))
    pz["MolVigaV"].caja((0, 1.33, 0), (0.17, 2.34, 0.17), bisel=0.028, segs=2, grano="y")
    pz["MolViga"].caja((0, 2.45, 0), (0.28, 0.12, 0.28), bisel=0.02, segs=2, grano="x")
    for y in (0.55, 1.45):
        pz["MolHierro"].caja((0, y, 0), (0.20, 0.08, 0.20), bisel=0.004)
        for dx in (-0.1, 0.1):
            pz["MolHierro"].perno((dx, y, -0.0), (1 if dx > 0 else -1, 0, 0), r=0.014, alto=0.011, seg=5)
    for s in (-1, 1):
        bar(pz["MolViga"], (s * 0.07, 1.95, 0), (s * 0.5, 2.5, 0), 0.10, 0.13, bisel=0.014, segs=2)
        pz["MolHierro"].perno((s * 0.07, 1.95, -0.07), (0, 0, -1), r=0.02, alto=0.016)
    return pz


def construye_palanca():
    tablero_y_placa()
    cuadrante()
    vara()
    pomo()
    engranaje_grande()
    polea("Polea_Palanca", X_P2)
    polea("Polea_Compuerta", X_P1)
    cadena_izado()
    cadena_compuerta()
    marco_compuerta()
    hoja_compuerta()
    umbral_compuerta()
    farol()
    viga_del_golpe()
    poste_soporte_a()
