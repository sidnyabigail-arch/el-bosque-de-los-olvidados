"""Viñeta «La esquina de la palanca del molino» (Valdara, C03.02–C03.04) — artista A.

    ~/blender/blender -b --python vineta.py -- vineta_vN.blend

Blender Z arriba, metros. Suelo en z = 0, cara del muro en y = 0, el cuarto hacia -Y. Todo dentro de
x ∈ [-1.6, 1.6], y ∈ [-1.2, 0.35], z ∈ [0, 3.2]. Genera las texturas (texturas/), los objetos con nombre,
los materiales pintados y la luz propia (farol colgado de la viga).
"""
import bpy
import sys
import os
import random
from math import pi, sin, cos, radians, atan2, degrees
from mathutils import Vector, Matrix

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lib_formas as LF
from lib_formas import Forma, objeto, cadena, arco, curva, tris
import lib_texturas as T

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SALIDA = os.path.abspath(argv[0] if argv else os.path.join(AQUI, "vineta_v1.blend"))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"
sc.render.engine = "CYCLES"
LF.init_coleccion("Vineta_Palanca")

# ===================================================================== materiales
IM = T.generar_todas(forzar=("--rehacer" in argv))
M = {}
M["piedra"] = T.material("Piedra_Calida", IM["Piedra"], tile=1.0, rug=0.88, bump=1.5, bump_dist=0.016, moho=1.0,
                         ao=0.55, borde=0.55, bevel_r=0.02, borde_col=(1.22, 1.12, 0.96))
M["mortero"] = T.material("Mortero_Oscuro", IM["Mortero"], tile=0.6, rug=0.95, bump=0.6, tinte=False, ao=0.35)
M["viga"] = T.material("Madera_Viga", IM["MaderaViga"], tile=1.0, rug=0.72, bump=0.5, ao=0.5, borde=0.45,
                       borde_col=(1.3, 1.15, 0.95), bevel_r=0.012)
M["tabla"] = T.material("Madera_Tabla", IM["MaderaTabla"], tile=1.0, rug=0.70, bump=0.55, ao=0.5, borde=0.5,
                        borde_col=(1.3, 1.15, 0.95), bevel_r=0.008)
M["miel"] = T.material("Madera_Miel", IM["MaderaMiel"], tile=0.8, rug=0.5, rug_var=0.15, bump=0.35, ao=0.4,
                       borde=0.35, bevel_r=0.008, coat=0.15)
M["hierro"] = T.material("Hierro_Forjado", IM["Hierro"], tile=0.5, rug=0.5, rug_var=0.2, metal=0.5, bump=0.6, mult=(1.35, 1.3, 1.3),
                         bump_dist=0.004, ao=0.5, borde=0.9, borde_col=(2.1, 1.9, 1.7), bevel_r=0.006)
M["laton"] = T.material("Laton_Pomo", IM["Laton"], tile=0.4, rug=0.3, rug_var=0.1, metal=0.85, bump=0.3,
                        bump_dist=0.003, ao=0.3, borde=0.5, borde_col=(1.2, 1.15, 1.0), bevel_r=0.006)
M["cuerda"] = T.material("Cuerda_Canamo", IM["Cuerda"], tile=0.25, rug=0.9, bump=0.9, bump_dist=0.004, ao=0.5)
M["saco"] = T.material("Saco_Arpillera", IM["Saco"], tile=1.0, rug=0.95, bump=0.7, bump_dist=0.004, ao=0.55,
                       tinte=False, hoja_uv=True)
M["cristal"] = T.material_emisivo("Farol_Cristal", IM["CristalFarol"], (1.0, 0.45, 0.09), 9.0, mezcla_img=0.4, transp=0.45)
M["llama"] = T.material_emisivo("Farol_Llama", None, (1.0, 0.80, 0.36), 90.0)


def obj(nombre, forma, mat, **kw):
    ob = objeto(nombre, forma, M[mat], **kw)
    return ob


# ===================================================================== constantes de composición
TOPE_MURO = 2.72
Y_ALTO = -0.19          # plano de cadenas, poleas, tambor
PIVOTE = Vector((-0.14, -0.20, 0.95))
FI = radians(13.1)       # inclinación de la vara hacia +x
DIR = Vector((sin(FI), 0.0, cos(FI)))
GEAR_C = Vector((-0.52, -0.14, 1.08))
PIN_C = Vector((-0.14, -0.14, 0.95))
R_POLEA = 0.105
Z_POLEA = 2.30
X_CAD_TAMBOR = GEAR_C.x + 0.078
X_P2 = X_CAD_TAMBOR - R_POLEA
X_COMP = -1.26
X_P1 = X_COMP + R_POLEA
FAROL = Vector((0.42, -0.27, 1.82))


# ===================================================================== muro
def muro():
    rng = random.Random(40)
    sill = Forma()
    z = 0.0
    n_p = 0
    while z < TOPE_MURO - 0.05:
        h = rng.choice([0.21, 0.24, 0.27, 0.30, 0.33])
        if TOPE_MURO - (z + h) < 0.18:
            h = TOPE_MURO - z
        x = -1.6 - rng.uniform(0.0, 0.32)
        while x < 1.6 - 0.05:
            w = rng.uniform(0.34, 0.68)
            x0, x1 = max(x, -1.6), min(x + w, 1.6)
            x += w
            if x1 - x0 < 0.16:
                continue
            xc, zc = (x0 + x1) / 2, z + h / 2
            if x0 >= -0.84 and x1 <= 0.26 and z >= 0.60 and z + h <= 1.48:
                continue          # tapado por el tablero del mecanismo
            if xc > -0.98 and zc < 0.52:
                continue          # tapado por el zócalo de madera
            if -1.50 < xc < -1.02 and zc < 2.44:
                continue          # hueco de la compuerta (se ve el mortero oscuro del fondo)
            yf = -0.012 + rng.uniform(-0.028, 0.010)
            yb = 0.10
            d = yb - yf
            cercanos = (-0.95 < xc < 0.95 and 0.75 < zc < 2.1)
            moho = max(0.0, 1.15 - zc / 1.6) * rng.uniform(0.25, 1.0)
            if rng.random() < 0.07:
                moho = max(moho, rng.uniform(0.3, 0.7))
            tinte = (rng.uniform(0.86, 1.07), rng.uniform(0.12, 0.88), moho, 1.0)
            sill.caja(((x0 + x1) / 2, yf + d / 2, zc), (x1 - x0 - 0.024, d, h - 0.024), bisel=rng.uniform(0.014, 0.030),
                      segs=2 if cercanos else 1, rot=(0, rng.uniform(-0.018, 0.018), 0), jit=0.0085, rng=rng,
                      off=(rng.random() * 4, rng.random() * 4), tinte=tinte)
            n_p += 1
        z += h
    obj("Muro_Sillares", sill, "piedra")
    # fondo de mortero (con juntas hundidas) y solera de madera en lo alto
    fon = Forma()
    fon.caja((0.0, 0.195, TOPE_MURO / 2), (3.2, 0.31, TOPE_MURO), bisel=0.0)
    obj("Muro_Fondo", fon, "mortero")
    sol = Forma()
    sol.caja((0.0, 0.14, TOPE_MURO + 0.08), (3.2, 0.42, 0.16), bisel=0.02, segs=2, grano="x", rng=rng)
    obj("Muro_Solera", sol, "viga")
    return n_p


# ===================================================================== zócalo y suelo
def zocalo():
    rng = random.Random(41)
    f = Forma()
    x = -0.98
    i = 0
    while x < 1.58:
        w = 0.14 + rng.uniform(-0.012, 0.012)
        x1 = min(x + w, 1.6)
        h = 0.60 + rng.uniform(-0.004, 0.004)
        f.caja(((x + x1) / 2, -0.048, h / 2), (x1 - x - 0.006, 0.055, h), bisel=0.0, grano="z",
               off=(0, rng.random() * 3), tinte=(rng.uniform(0.88, 1.08), rng.uniform(0.3, 0.7), 0, 1))
        x = x1
        i += 1
    obj("Zocalo_Tablas", f, "tabla")
    m = Forma()
    m.caja(((-0.98 + 1.6) / 2, -0.056, 0.635), (2.58, 0.10, 0.07), bisel=0.018, segs=2, grano="x")
    m.caja(((-0.98 + 1.6) / 2, -0.088, 0.55), (2.58, 0.03, 0.04), bisel=0.01, grano="x")
    m.caja(((-0.98 + 1.6) / 2, -0.072, 0.048), (2.58, 0.04, 0.095), bisel=0.01, segs=1, grano="x")
    obj("Zocalo_Moldura", m, "viga")


def suelo():
    rng = random.Random(42)
    f = Forma()
    base = Forma()
    base.caja((0, -0.6, -0.043), (3.2, 1.2, 0.008), bisel=0.0)
    obj("Suelo_Base", base, "mortero")
    ys = [0.0]
    while ys[-1] > -1.2:
        ys.append(ys[-1] - rng.uniform(0.19, 0.22))
    clavos = Forma()
    for fila in range(len(ys) - 1):
        ya, yb = ys[fila], max(ys[fila + 1], -1.2)
        x = -1.6 - rng.uniform(0.0, 1.1)
        while x < 1.6:
            L = rng.uniform(0.8, 1.9)
            x0, x1 = max(x, -1.6), min(x + L, 1.6)
            x += L
            if x1 - x0 < 0.12:
                continue
            ztop = rng.uniform(-0.004, 0.004)
            valor = rng.uniform(0.82, 1.08)
            if fila in (3, 4, 5) and -0.65 < (x0 + x1) / 2 < 0.65:
                valor *= 1.12     # camino gastado hacia la palanca
            f.caja(((x0 + x1) / 2, (ya + yb) / 2, ztop - 0.02), (x1 - x0 - 0.008, ya - yb - 0.008, 0.040),
                   bisel=0.006, segs=1, grano="x", off=(rng.random() * 3, rng.random() * 3),
                   tinte=(valor, rng.uniform(0.3, 0.7), 0, 1))
            for xn in (x0 + 0.055, x1 - 0.055):
                if x1 - x0 > 0.3 and -1.55 < xn < 1.55:
                    clavos.perno((xn, (ya + yb) / 2, ztop), (0, 0, 1), r=0.008, alto=0.006, seg=4)
    obj("Suelo_Tablas", f, "tabla")
    obj("Suelo_Clavos", clavos, "hierro")
    # carril de la caja: dos rieles de madera con fleje de hierro que llevan al tope bajo la palanca
    r = Forma()
    h = Forma()
    for xr in (-0.20, 0.20):
        r.caja((xr, -0.73, 0.02), (0.075, 0.86, 0.04), bisel=0.008, grano="y")
        h.caja((xr, -0.73, 0.047), (0.034, 0.84, 0.012), bisel=0.003, grano="y")
        for yy in (-1.12, -0.88, -0.64, -0.40):
            h.perno((xr, yy, 0.053), (0, 0, 1), r=0.011, alto=0.009, seg=6)
    r.caja((0.0, -0.22, 0.07), (0.66, 0.17, 0.14), bisel=0.02, segs=2, grano="x")
    h.caja((0.0, -0.215, 0.145), (0.62, 0.026, 0.012), bisel=0.003, grano="x")
    for xx in (-0.27, 0.27):
        h.perno((xx, -0.215, 0.151), (0, 0, 1), r=0.014, alto=0.01, seg=6)
    obj("Carril_Madera", r, "viga")
    obj("Carril_Hierro", h, "hierro")


# ===================================================================== viga, poste, ménsulas
def estructura():
    rng = random.Random(43)
    v = Forma()
    v.caja((0.0, -0.18, 2.59), (3.16, 0.26, 0.26), bisel=0.022, segs=2, jit=0.0, grano="x", rng=rng)
    obj("Viga_Alta", v, "viga")
    # herrajes de la viga: abrazaderas, placas bajo las poleas y gancho del farol
    h = Forma()
    for xs in (-0.90, 0.12, 1.02):
        h.caja((xs, -0.18, 2.72 + 0.006), (0.06, 0.28, 0.014), bisel=0.0)
        h.caja((xs, -0.311, 2.59), (0.06, 0.014, 0.28), bisel=0.003)
        h.caja((xs, -0.18, 2.46 - 0.006), (0.06, 0.28, 0.014), bisel=0.0)
        for dz in (-0.09, 0.09):
            h.perno((xs, -0.318, 2.59 + dz), (0, -1, 0), r=0.016, alto=0.014, seg=5)
    for xp in (X_P1, X_P2):
        h.caja((xp, Y_ALTO, 2.46 - 0.021), (0.16, 0.11, 0.014), bisel=0.0)
        for dx in (-0.055, 0.055):
            h.perno((xp + dx, Y_ALTO, 2.439), (0, 0, -1), r=0.012, alto=0.01, seg=5)
    # ojal y gancho del farol
    h.caja((FAROL.x, FAROL.y, 2.46 - 0.011), (0.10, 0.08, 0.012), bisel=0.003)
    h.torno((FAROL.x, FAROL.y, 2.45), (0, 0, -1), [(0.014, 0.0), (0.014, 0.05), (0.006, 0.05)], seg=6)
    h.tubo(arco((FAROL.x, FAROL.y, 2.395), 0.032, 90, 450, 14, (1, 0, 0), (0, 0, 1)), 0.0075, seg=5, tapas=False)
    obj("Viga_Herrajes", h, "hierro")
    # poste de apoyo y su basa de piedra
    p = Forma()
    p.caja((1.42, -0.18, 1.30), (0.17, 0.17, 2.32), bisel=0.028, segs=2, grano="z", rng=rng)
    p.caja((1.42, -0.18, 2.40), (0.27, 0.27, 0.10), bisel=0.02, segs=2, grano="x")
    obj("Poste_Apoyo", p, "viga")
    b = Forma()
    b.caja((1.42, -0.18, 0.07), (0.30, 0.30, 0.14), bisel=0.035, segs=2, off=(0.3, 0.4), tinte=(0.95, 0.4, 0.15, 1))
    obj("Poste_Basa", b, "piedra")
    t = Forma()
    t.barra((1.42, -0.18, 1.80), (0.90, -0.18, 2.465), 0.11, 0.13, arriba=(0, 1, 0), bisel=0.016, segs=2, grano="x")
    obj("Poste_Tornapunta", t, "viga")
    ph = Forma()
    for (px, pz) in ((1.42, 1.80), (0.90, 2.465)):
        ph.perno((px, -0.245, pz), (0, -1, 0), r=0.02, alto=0.016)
    ph.caja((1.42, -0.18, 1.80), (0.20, 0.016, 0.07), bisel=0.003, rot=(0, radians(-52), 0))
    obj("Poste_Herrajes", ph, "hierro")


# ===================================================================== compuerta (marco + hoja)
def compuerta():
    rng = random.Random(44)
    mf = Forma()
    for xm in (-1.55, -0.97):
        mf.caja((xm, -0.18, 1.23), (0.10, 0.18, 2.46), bisel=0.014, segs=2, grano="z", rng=rng,
                off=(rng.random() * 3, 0))
    mf.caja((-1.26, -0.21, 0.02), (0.72, 0.28, 0.04), bisel=0.01, grano="x")
    obj("Compuerta_Marco", mf, "viga")
    hj = Forma()
    nt, x0, x1 = 6, -1.52, -1.00
    w = (x1 - x0) / nt
    for i in range(nt):
        hj.caja((x0 + w * (i + 0.5), -0.175, 0.04 + 0.96 + rng.uniform(-0.006, 0.006) - 0.0),
                (w - 0.006, 0.045, 1.90), bisel=0.0, grano="z", off=(rng.random() * 3, rng.random() * 3),
                tinte=(rng.uniform(0.85, 1.05), rng.uniform(0.3, 0.7), 0, 1))
    obj("Compuerta_Hoja", hj, "tabla")
    hh = Forma()
    for zz in (0.32, 0.98, 1.64):
        hh.caja((-1.26, -0.2015, zz), (0.50, 0.013, 0.075), bisel=0.003)
        for i in range(nt):
            hh.perno((x0 + w * (i + 0.5), -0.208, zz), (0, -1, 0), r=0.014, alto=0.012, seg=5)
    # anilla de izado en lo alto y asa
    hh.caja((-1.26, -0.2, 1.96), (0.16, 0.05, 0.025), bisel=0.004)
    hh.tubo(arco((-1.26, -0.2, 2.015), 0.032, 90, 450, 14, (1, 0, 0), (0, 0, 1)), 0.009, seg=5, tapas=False)
    obj("Compuerta_Herrajes", hh, "hierro")


# ===================================================================== mecanismo: tablero, engranajes, tambor
def mecanismo():
    rng = random.Random(45)
    tb = Forma()
    xs = [-0.86, -0.63, -0.40, -0.17, 0.06, 0.28]
    for i in range(5):
        xa, xb = xs[i], xs[i + 1]
        tb.caja(((xa + xb) / 2, -0.07, 1.04 + rng.uniform(-0.004, 0.004)), (xb - xa - 0.006, 0.05, 0.92),
                bisel=0.0, grano="z", off=(rng.random() * 3, rng.random() * 3),
                tinte=(rng.uniform(0.9, 1.05), rng.uniform(0.3, 0.7), 0, 1))
    obj("Tablero_Mecanismo", tb, "viga")
    fl = Forma()
    for zz in (0.68, 1.40):
        fl.caja((-0.29, -0.101, zz), (1.14, 0.014, 0.065), bisel=0.003)
        for xx in (-0.80, -0.55, -0.29, -0.03, 0.22):
            fl.perno((xx, -0.108, zz), (0, -1, 0), r=0.017, alto=0.013, seg=5)
    obj("Tablero_Flejes", fl, "hierro")

    # placa de hierro de la palanca, fijada al tablero
    pl = Forma()
    pts = [(-0.26, 0.66), (0.20, 0.66), (0.23, 0.72), (0.23, 1.22), (0.15, 1.35), (-0.02, 1.42), (-0.19, 1.35),
           (-0.27, 1.22), (-0.29, 0.72)]
    pl.poligono(pts, 0.022, origen=(0, -0.095, 0), bisel=0.005, segs=2, grano="y")
    for (bx, bz) in ((-0.02, 1.34), (-0.02, 0.69), (-0.22, 0.97), (0.185, 0.97)):
        pl.perno((bx, -0.117, bz), (0, -1, 0), r=0.018, alto=0.016, seg=5)
    obj("Palanca_Placa", pl, "hierro")

    # engranajes (mismo plano, y = -0.14)
    d = (PIN_C - GEAR_C)
    ag = atan2(-d.z, d.x)
    pg = 2 * pi / 16
    g = Forma()
    g.engranaje(GEAR_C, (0, 1, 0), 16, 0.238, 0.282, 0.200, 0.030, rayos=5, r_cubo=0.05, ancho_cubo=0.05,
                giro=ag - 0.5 * pg, grano="y")
    obj("Engranaje_Grande", g, "hierro", pivote=GEAR_C)
    dp = -d
    ap = atan2(-dp.z, dp.x)
    pn = Forma()
    pn.engranaje(PIN_C, (0, 1, 0), 8, 0.118, 0.162, 0.082, 0.030, rayos=4, r_cubo=0.032, ancho_cubo=0.03,
                 giro=ap, grano="y")
    obj("Engranaje_Pinon", pn, "hierro", pivote=PIN_C)
    # eje del engranaje grande, soportes y tambor de la cadena
    ej = Forma()
    ej.torno((GEAR_C.x, -0.097, GEAR_C.z), (0, -1, 0), [(0, 0), (0.02, 0), (0.02, 0.18), (0.0, 0.18)], seg=8)
    ej.caja((GEAR_C.x, -0.108, GEAR_C.z), (0.14, 0.026, 0.14), bisel=0.01, segs=2, rot=(0, radians(45), 0))
    for k in range(4):
        a = radians(45 + 90 * k)
        ej.perno((GEAR_C.x + 0.07 * cos(a) * 1.0, -0.12, GEAR_C.z + 0.07 * sin(a) * 1.0), (0, -1, 0), r=0.012, alto=0.011)
    obj("Engranaje_Eje", ej, "hierro")
    cap = Forma()
    cap.torno((GEAR_C.x, -0.2465, GEAR_C.z), (0, -1, 0), [(0, 0), (0.040, 0), (0.044, 0.008), (0.036, 0.024), (0.0, 0.032)], seg=12)
    obj("Engranaje_Capuchon", cap, "laton", pivote=(GEAR_C.x, -0.25, GEAR_C.z))
    tm = Forma()
    tm.torno((GEAR_C.x, -0.165, GEAR_C.z), (0, -1, 0),
             [(0, 0), (0.088, 0), (0.088, 0.012), (0.066, 0.015), (0.066, 0.066), (0.088, 0.069), (0.088, 0.082), (0, 0.082)],
             seg=16, grano="y")
    obj("Tambor_Cadena", tm, "miel", pivote=(GEAR_C.x, -0.2, GEAR_C.z))
    # pasador del contrapeso en la corona
    pc = Forma()
    pcx, pcz = GEAR_C.x - 0.15, GEAR_C.z - 0.175
    pc.torno((pcx, -0.12, pcz), (0, -1, 0), [(0, 0), (0.016, 0), (0.016, 0.085), (0.026, 0.088), (0.026, 0.1), (0, 0.1)], seg=8)
    obj("Engranaje_Pasador", pc, "hierro")
    return (pcx, pcz)


# ===================================================================== palanca (vara, pomo, cuadrante, herrajes)
def palanca():
    rng = random.Random(46)
    P = PIVOTE
    # vara: pértiga de madera pulida por las manos, afilada hacia arriba
    va = Forma()
    perfil = [(0.0, -0.11), (0.030, -0.11), (0.039, -0.09), (0.040, -0.02), (0.037, 0.18), (0.032, 0.34), (0.030, 0.5),
              (0.024, 0.545), (0.0, 0.545)]
    va.torno(P, DIR, perfil, seg=12, grano="z")
    obj("Palanca_Vara", va, "miel", pivote=P)
    # empuñadura de cuerda enrollada
    em = Forma()
    pf = [(0.0, 0.29)]
    h = 0.29
    while h < 0.50:
        pf += [(0.0385, h), (0.0440, h + 0.0095)]
        h += 0.019
    pf += [(0.0385, h), (0.0, h)]
    em.torno(P, DIR, pf, seg=9)
    obj("Palanca_Empunadura", em, "cuerda", pivote=P)
    # herrajes: abrazaderas, horquilla del pivote, cuadrante dentado, pestillo
    he = Forma()
    for (h0, ww) in ((-0.095, 0.03), (0.07, 0.024), (0.26, 0.02), (0.51, 0.02)):
        r0 = 0.040 if h0 < 0.2 else 0.0345
        he.torno(P, DIR, [(0.0, h0), (r0 + 0.005, h0), (r0 + 0.005, h0 + ww), (0.0, h0 + ww)], seg=12)
    he.torno(P - Vector((0, 0.13, 0)), (0, -1, 0), [(0, 0), (0.017, 0), (0.017, 0.16), (0, 0.16)], seg=8)
    he.torno((P.x, -0.236, P.z), (0, 1, 0), [(0, 0), (0.048, 0), (0.048, 0.008), (0, 0.008)], seg=12)
    R, ancho = 0.355, 0.034
    th = [-8 + 58 * i / 9 for i in range(10)]
    pts = [Vector((P.x + R * sin(radians(t)), -0.14, P.z + R * cos(radians(t)))) for t in th]
    for a, b in zip(pts[:-1], pts[1:]):
        he.barra(a, b, 0.03, ancho, arriba=Vector((b.x - P.x, 0, b.z - P.z)), bisel=0.004)
    for t in range(-8, 51, 7):
        c = Vector((P.x + (R + 0.022) * sin(radians(t)), -0.14, P.z + (R + 0.022) * cos(radians(t))))
        e = Vector((sin(radians(t)), 0, cos(radians(t))))
        he.barra(c - e * 0.008, c + e * 0.012, 0.030, 0.014, arriba=e, bisel=0.0)
    for t in (-6, 21, 48):
        c = Vector((P.x + R * sin(radians(t)), -0.1235, P.z + R * cos(radians(t))))
        he.perno(c + Vector((0, -0.032, 0)), (0, -1, 0), r=0.014, alto=0.012, seg=5)
        he.torno(c + Vector((0, 0.002, 0)), (0, 1, 0), [(0, 0), (0.014, 0), (0.014, 0.016), (0, 0.016)], seg=6)
    he.caja((P.x + (0.30) * sin(FI), -0.19, P.z + 0.30 * cos(FI)), (0.026, 0.05, 0.05), bisel=0.005, rot=(0, -FI, 0))
    obj("Palanca_Herrajes", he, "hierro", pivote=P)
    # latón: tapa del pivote, casquillo y capuchones (acento cálido que repite el pomo)
    la = Forma()
    la.torno((P.x, -0.2435, P.z), (0, -1, 0), [(0, 0), (0.037, 0), (0.040, 0.008), (0.034, 0.02), (0.0, 0.026)], seg=12)
    la.torno((P.x, -0.1555, P.z), (0, -1, 0), [(0, 0), (0.034, 0), (0.034, 0.014), (0, 0.014)], seg=10)
    for (bx, bz) in ((-0.22, 0.71), (0.17, 0.71), (-0.22, 1.20), (0.18, 1.20)):
        la.torno((bx, -0.117, bz), (0, -1, 0), [(0, 0), (0.02, 0), (0.019, 0.006), (0.013, 0.015), (0.0, 0.019)], seg=8)
    obj("Palanca_Latones", la, "laton", pivote=P)
    # pomo: pieza propia de latón, centrada a 1,55 m (x ≈ 0)
    pm = Forma()
    c = P + DIR * 0.616
    base = P + DIR * 0.531
    k = 1.22
    pf = [(0, 0), (0.030 * k, 0), (0.031 * k, 0.014), (0.024 * k, 0.022), (0.020 * k, 0.033), (0.027 * k, 0.045),
          (0.046 * k, 0.058), (0.056 * k, 0.076), (0.055 * k, 0.096), (0.046 * k, 0.114), (0.030 * k, 0.126),
          (0.014 * k, 0.133), (0, 0.135)]
    pf = [(r, h * 1.0) for r, h in pf]
    pm.torno(base - DIR * 0.004, DIR, pf, seg=20, grano="z")
    ob = obj("Palanca_Pomo", pm, "laton", pivote=c)
    ob.location = c
    return ob


# ===================================================================== poleas, cadenas, contrapeso
def poleas_y_cadenas(pin):
    for nombre, cx in (("Polea_1", X_P1), ("Polea_2", X_P2)):
        f = Forma()
        yc = Y_ALTO
        perfil = [(0.0, -0.027), (0.07, -0.027), (0.118, -0.027), (0.118, -0.019), (0.092, -0.010), (0.088, 0.0),
                  (0.092, 0.010), (0.118, 0.019), (0.118, 0.027), (0.07, 0.027), (0.0, 0.027)]
        f.torno((cx, yc, Z_POLEA), (0, 1, 0), perfil, seg=24)
        R = 0.125
        pts = [(-0.045, 0.16), (0.045, 0.16)] + [(R * cos(radians(a)), R * sin(radians(a))) for a in range(50, -231, -20)]
        for sy in (0.0405, -0.0525):
            f.poligono(pts, 0.012, origen=(cx, yc + sy, Z_POLEA), bisel=0.003, segs=1)
        f.torno((cx, yc - 0.062, Z_POLEA), (0, 1, 0), [(0, 0), (0.014, 0), (0.014, 0.124), (0, 0.124)], seg=8)
        for sy in (-0.066, 0.066):
            f.perno((cx, yc + sy, Z_POLEA), (0, 1 if sy > 0 else -1, 0), r=0.022, alto=0.016, seg=6)
        f.perno((cx, yc + 0.0405 - 0.006, Z_POLEA + 0.145), (0, 0, 1), r=0.001, alto=0.001) if False else None
        obj(nombre, f, "hierro", pivote=(cx, yc, Z_POLEA))
    # cadena de izado: anilla de la compuerta -> polea 1 -> polea 2 -> tambor
    y = Y_ALTO
    ruta = [Vector((X_COMP, y, 2.03)), Vector((X_COMP, y, Z_POLEA))]
    ruta += [Vector(p) for p in arco((X_P1, y, Z_POLEA), R_POLEA, 180, 90, 8)][1:]
    ruta += [Vector(p) for p in arco((X_P2, y, Z_POLEA), R_POLEA, 90, 0, 8)][1:]
    ruta += [Vector((X_CAD_TAMBOR, y, GEAR_C.z))]
    ruta += [Vector(p) for p in arco((GEAR_C.x, y, GEAR_C.z), 0.078, 0, -150, 10)][1:]
    f = Forma()
    n1 = cadena(f, ruta, paso=0.040, a=0.0285, b=0.0185, hilo=0.0085)
    obj("Cadena_Izado", f, "hierro")
    # contrapeso colgado de la corona
    pcx, pcz = pin
    f = Forma()
    n2 = cadena(f, [Vector((pcx, -0.19, pcz - 0.005)), Vector((pcx, -0.19, pcz - 0.31))], paso=0.040, a=0.0285, b=0.0185,
                hilo=0.0085, inicio=0.01)
    obj("Cadena_Contrapeso", f, "hierro")
    cp = Forma()
    zt = pcz - 0.33
    cp.torno((pcx, -0.19, zt), (0, 0, -1), [(0, 0), (0.085, 0), (0.098, 0.03), (0.100, 0.10), (0.092, 0.19), (0.07, 0.22),
                                              (0, 0.225)], seg=14, off=(0.1, 0.2), tinte=(0.92, 0.3, 0.1, 1))
    cp.tubo(arco((pcx, -0.19, zt + 0.012), 0.03, 90, 450, 12, (1, 0, 0), (0, 1, 0)), 0.0085, seg=5, tapas=False)
    obj("Contrapeso", cp, "piedra")
    fl = Forma()
    for dz in (0.045, 0.16):
        fl.torno((pcx, -0.19, zt - dz), (0, 0, -1), [(0.0, 0.0), (0.105, 0.0), (0.105, 0.028), (0.0, 0.028)], seg=14)
    obj("Contrapeso_Flejes", fl, "hierro")
    return n1 + n2


# ===================================================================== farol, luz
def farol():
    F = FAROL
    S = 1.28
    zb = F.z - 0.115 * S
    zt = F.z + 0.085 * S
    hexs = dict(seg=6, giro0=pi / 6)
    # armazón de hierro: base, montantes, platillo del techo
    h = Forma()
    h.torno((F.x, F.y, zb), (0, 0, 1), [(0, 0), (0.060 * S, 0), (0.078 * S, 0.012), (0.098 * S, 0.022), (0.098 * S, 0.034),
                                         (0.088 * S, 0.04), (0.0, 0.04)], **hexs)
    for k in range(6):
        a = pi / 6 + k * pi / 3
        px, py = F.x + 0.088 * S * cos(a), F.y + 0.088 * S * sin(a)
        h.barra((px, py, zb + 0.03), (px, py, zt), 0.013, 0.013, arriba=(cos(a), sin(a), 0), bisel=0.002)
        h.perno((px, py, zt + 0.0), (0, 0, 1), r=0.011, alto=0.012, seg=5)
    h.torno((F.x, F.y, zt - 0.006), (0, 0, 1), [(0, 0), (0.100 * S, 0), (0.104 * S, 0.012), (0.092 * S, 0.018), (0.0, 0.018)], **hexs)
    obj("Farol", h, "hierro", pivote=F)
    # latón: sombrerete, chimenea, aro de colgar y copa
    la = Forma()
    la.torno((F.x, F.y, zt + 0.012), (0, 0, 1), [(0.0, 0), (0.094 * S, 0), (0.072 * S, 0.038 * S), (0.034 * S, 0.062 * S),
                                                  (0.0, 0.066 * S)], **hexs)
    z2 = zt + 0.012 + 0.066 * S
    la.torno((F.x, F.y, z2 - 0.004), (0, 0, 1), [(0, 0), (0.030 * S, 0), (0.030 * S, 0.026), (0.040 * S, 0.030),
                                                  (0.040 * S, 0.040), (0.0, 0.044)], seg=10)
    la.tubo(arco((F.x, F.y, z2 + 0.074), 0.028 * S, -90, 270, 12, (1, 0, 0), (0, 0, 1)), 0.0085, seg=5, tapas=False)
    la.torno((F.x, F.y, zb - 0.012), (0, 0, 1), [(0, 0), (0.050 * S, 0), (0.060 * S, 0.012), (0.0, 0.016)], seg=10)
    obj("Farol_Latones", la, "laton", pivote=F)
    # cristales (solo emiten; no proyectan sombra para que salga la luz)
    c = Forma()
    c.torno((F.x, F.y, zb + 0.034), (0, 0, 1), [(0, 0), (0.0775 * S, 0), (0.0775 * S, 0.162 * S), (0, 0.162 * S)], **hexs)
    g = obj("Farol_Cristal", c, "cristal", pivote=F)
    g.visible_shadow = False
    ll = Forma()
    ll.torno((F.x, F.y, F.z - 0.07 * S), (0, 0, 1), [(0, 0), (0.010, 0.008), (0.024, 0.03), (0.021, 0.06), (0.010, 0.095),
                                                      (0, 0.125)], seg=10)
    l = obj("Farol_Llama", ll, "llama", pivote=(F.x, F.y, F.z - 0.07 * S))
    l.visible_shadow = False
    # cadena del farol: del gancho de la viga al aro del farol
    f = Forma()
    cadena(f, [Vector((F.x, F.y, 2.455 - 0.045)), Vector((F.x, F.y, z2 + 0.074 + 0.028 * S))], paso=0.040, a=0.0285,
           b=0.0185, hilo=0.0085, inicio=0.005)
    obj("Farol_Cadena", f, "hierro")
    # la luz propia de la viñeta
    ld = bpy.data.lights.new("Farol_Luz", "POINT")
    ld.energy = 85.0
    ld.color = (1.0, 0.62, 0.28)
    ld.shadow_soft_size = 0.035
    lo = bpy.data.objects.new("Farol_Luz", ld)
    LF.COL.objects.link(lo)
    lo.location = (F.x, F.y, F.z)
    return lo


# ===================================================================== placa de mantenimiento
def placa_mantenimiento():
    cx, cz, y0 = 0.64, 1.12, -0.012
    f = Forma()
    f.poligono([(-0.115, -0.15), (0.115, -0.15), (0.125, -0.13), (0.125, 0.13), (0.115, 0.15), (-0.115, 0.15),
                (-0.125, 0.13), (-0.125, -0.13)], 0.022, origen=(cx, y0, cz), bisel=0.005, segs=1, grano="y")
    for (dx, dz) in ((-0.092, -0.122), (0.092, -0.122), (-0.092, 0.122), (0.092, 0.122)):
        f.perno((cx + dx, y0 - 0.022, cz + dz), (0, -1, 0), r=0.016, alto=0.014, seg=5)
    obj("Placa_Mantenimiento", f, "hierro")
    r = Forma()
    yy = y0 - 0.022
    r.tubo(arco((cx, yy - 0.004, cz + 0.015), 0.066, 0, 360, 16, (1, 0, 0), (0, 0, 1))[:-1] +
           [arco((cx, yy - 0.004, cz + 0.015), 0.066, 0, 360, 16, (1, 0, 0), (0, 0, 1))[0]], 0.0075, seg=5, tapas=False)
    for k in range(8):
        a = radians(k * 45 + 22.5)
        r.barra((cx, yy - 0.004, cz + 0.015), (cx + 0.066 * cos(a), yy - 0.004, cz + 0.015 + 0.066 * sin(a)), 0.011, 0.007,
                arriba=(0, -1, 0), bisel=0.0)
    r.torno((cx, yy, cz + 0.015), (0, -1, 0), [(0, 0), (0.022, 0), (0.022, 0.009), (0.0, 0.012)], seg=10)
    # tres muescas de mantenimiento (gota, rueda, casa) abajo, como marcas de la red
    for i, dx in enumerate((-0.06, 0.0, 0.06)):
        r.caja((cx + dx, yy - 0.003, cz - 0.105), (0.04, 0.006, 0.026), bisel=0.002)
    obj("Placa_Emblema", r, "laton")


# ===================================================================== atrezo
def atrezo():
    rng = random.Random(47)
    # saco de harina con la rueda estampada, apoyado en el poste: boca arremangada
    sx, sy = 1.17, -0.33
    s = Forma()
    perfil = [(0.0, 0.0), (0.13, 0.0), (0.195, 0.03), (0.228, 0.14), (0.218, 0.28), (0.19, 0.40), (0.172, 0.46),
              (0.188, 0.49), (0.192, 0.52), (0.165, 0.545), (0.13, 0.525), (0.09, 0.545), (0.0, 0.56)]
    s.torno((sx, sy, 0.0), (0, 0, 1), perfil, seg=20, escala=(1.0, 0.82),
            uvf=lambda p, n: ((p.x - (sx - 0.22)) / 0.44, (p.z) / 0.56))
    for v in s.bm.verts:
        dx, dy = v.co.x - sx, v.co.y - sy
        a = atan2(dy, dx)
        kk = 1.0 + 0.04 * sin(v.co.z * 21 + a * 3) + 0.03 * sin(a * 5 + v.co.z * 7)
        v.co.x = sx + dx * kk
        v.co.y = sy + dy * kk
    obj("Saco_Harina", s, "saco")
    # rollo de cuerda en el suelo, a la izquierda
    cc = Forma()
    ruta = []
    for i in range(0, 56):
        t = i / 55.0
        a = t * 4.6 * 2 * pi
        r = 0.21 - 0.075 * t
        ruta.append(Vector((-0.80 + r * cos(a), -0.52 + r * sin(a), 0.0165 + 0.0155 * t * 4.6)))
    cc.tubo(ruta, 0.0165, seg=5)
    obj("Cuerda_Rollo", cc, "cuerda")
    # clavija de madera con el mazo colgado de un lazo de cuerda
    mx = 1.0
    cl = Forma()
    cl.torno((mx, -0.01, 1.50), (0, -1, 0), [(0, 0), (0.018, 0), (0.018, 0.085), (0.028, 0.09), (0.028, 0.10), (0, 0.10)], seg=8,
             grano="y")
    obj("Clavija_Mazo", cl, "miel")
    mz = Forma()
    mz.barra((mx, -0.067, 1.47), (mx, -0.067, 1.06), 0.04, 0.036, arriba=(1, 0, 0), bisel=0.008, segs=1, grano="z")
    mz.torno((mx - 0.075, -0.067, 1.085), (1, 0, 0), [(0, 0), (0.048, 0), (0.054, 0.012), (0.054, 0.138), (0.048, 0.15),
                                                     (0, 0.15)], seg=12, grano="x")
    obj("Mazo", mz, "miel")
    mf = Forma()
    for dx in (0.0, 0.138):
        mf.torno((mx - 0.075 + dx, -0.067, 1.085), (1, 0, 0), [(0.0, 0), (0.057, 0), (0.057, 0.012), (0.0, 0.012)], seg=12)
    mf.tubo(arco((mx, -0.067, 1.47), 0.03, 90, 450, 14, (1, 0, 0), (0, 0, 1)), 0.0045, seg=5, tapas=False)
    obj("Mazo_Flejes", mf, "hierro")


# ===================================================================== ejecución
n_piedras = muro()
zocalo()
suelo()
estructura()
compuerta()
pin = mecanismo()
palanca()
poleas_y_cadenas(pin)
luz = farol()
placa_mantenimiento()
atrezo()

# mundo oscuro por defecto (el arnés lo sustituye)
w = bpy.data.worlds.new("Mundo_Vineta")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.028, 0.032, 1.0)
sc.world = w
sc.cycles.samples = 48
sc.cycles.use_denoising = True

total = 0
for ob in sorted(LF.COL.objects, key=lambda o: o.name):
    if ob.type == "MESH":
        n = tris(ob)
        total += n
        print("  %-24s %6d tris" % (ob.name, n))
print("TOTAL_TRIS", total, "piedras", n_piedras)

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=SALIDA, compress=True)
print("GUARDADO", SALIDA)
