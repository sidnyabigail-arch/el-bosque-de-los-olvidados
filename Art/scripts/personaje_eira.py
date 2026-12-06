"""Eira (El bosque de los olvidados): zorra chibi, hermana de Mora, de 0,88 m hasta lo alto del flequillo y 1,02 con orejas.

Hoja: Art/Personajes/conceptos/eira-v1.png. Base: personaje_base.py; ayudas: personaje_escultura.py.

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_eira.py -- \
        Art/Personajes/eira/eira_v1.blend Art/Personajes/fbx/Eira.fbx Art/Personajes/eira/revision [todo|hoja|nada]

Medidas (hoja → metros): flequillo en la fila 324 y suelo en la 816 → 560 px/m; eje en la columna 220 de frente, 598 de perfil
(estricto, mirando a la derecha: giro −90) y 951 de espaldas. De frente y de espaldas la hoja mira desde unos 4°. Distancias
entre vistas: el pico del flequillo cae a su izquierda de frente y hacia delante de perfil (aquí, en medio), los botones grandes
son dos de frente y tres de perfil (aquí dos), y la cola asoma a su derecha de frente y va centrada de espaldas (aquí centrada).
Huesos extra: Oreja.L/R y Tail1…3.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import personaje_base as base  # noqa: E402
from personaje_base import *  # noqa: E402,F401,F403
from personaje_detalles import interpolar, petalo, pie_con_dedos  # noqa: E402
from personaje_escultura import *  # noqa: E402,F401,F403

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/eira/eira_v1.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Eira.fbx")
REVISION = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/eira/revision")
QUE = args[3] if len(args) > 3 else "todo"
HOJA_PNG = os.path.join(RAIZ, "Art/Personajes/conceptos/eira-v1.png")
PX, SUELO, ELEV = 560.0, 816, 4.0

escena_vacia()

MATERIALES = {
    "Pelaje": color("#cf5c30"), "PelajeOscuro": color("#a8431f"), "Crema": color("#eebb90"), "CremaClara": color("#f6cba4"), "CremaOscura": color("#d79b6e"),
    "Pelo": color("#d4602f"), "PeloLinea": color("#b54a22"), "PeloClaro": color("#e0703f"),
    "PuntaOscura": color("#6b3022"), "Pata": color("#5a2c1e"), "PataOscura": color("#3a180f"),
    "Nariz": color("#55261b"), "NarizLuz": color("#9a6152"), "Boca": color("#5a2415"), "Ceja": color("#f8cfa8"),
    "Ojos": color("#fbdcc0"), "Iris": color("#8f5227"), "IrisOscuro": color("#4a2513"), "Pupila": color("#2a130a"), "Brillo": (color("#fff6e8"), 0.5), "Pestanas": color("#26120c"),
    "Chaqueta": color("#8a3033"), "ChaquetaOscura": color("#611e22"), "ChaquetaClara": color("#9c3c3c"), "Remiendo": color("#857f4f"), "Puntada": color("#dba86a"),
    "Boton": color("#c07d33"), "BotonOscuro": color("#8d551f"), "Camisa": color("#f3cda6"), "CamisaSombra": color("#d6a67c"), "BotonCamisa": color("#d8925f"),
    "Cinturon": color("#68351f"), "Hebilla": color("#c28a45"), "Pantalon": color("#77442a"), "PantalonOscuro": color("#4f2a18"), "Vuelta": color("#a1663c"),
}

# ---------------------------------------------------------------- esqueleto

HUESOS = esqueleto_chibi(
    cadera=0.185, columna=0.245, pecho=0.33, cuello=0.445, base_cabeza=0.50, craneo=0.86,
    clavicula=(0.035, 0.435), hombro=(0.100, 0.012, 0.422), codo=(0.155, 0.026, 0.355), muneca=(0.203, 0.035, 0.282),
    fin_mano=(0.222, 0.036, 0.205), pierna_x=0.077, rodilla=(0.077, 0.014, 0.110), tobillo=(0.077, 0.018, 0.045),
    dedos=(0.077, -0.030, 0.018), punta=(0.077, -0.062, 0.018), oreja=((0.150, 0.080, 0.790), (0.200, 0.102, 1.020)),
    cola=((0.0, 0.090, 0.240), (0.0, 0.165, 0.215), (0.0, 0.215, 0.150), (0.0, 0.262, 0.040)))
pj = Personaje("Eira", HUESOS, MATERIALES)
FRENTE = Vector((0, 1, 0))
O0 = Vector((0, 0, 0))
C0 = Vector((0, 0.020, 0.660))


def cara(d, Y):
    """(u, v) en metros del recorte ×3 de la cara (origen 40, 235): `d` = px desde el eje de la nariz, `Y` = fila."""
    return d / 3 / PX, (SUELO - 235 - Y / 3) / PX + 0.0135


# ---------------------------------------------------------------- cabeza

c = Campo(((-0.33, -0.28, 0.44), (0.33, 0.31, 0.88)), 0.0050)
c.unir(elipsoide((0, 0.060, 0.662), (0.234, 0.165, 0.188)), 0.001)             # cráneo
c.unir(elipsoide((0, -0.050, 0.690), (0.165, 0.148, 0.148)), 0.060)            # frente y cara
c.unir(elipsoide((0, 0.025, 0.573), (0.243, 0.152, 0.100)), 0.045)             # mejillas
c.unir(elipsoide((0, -0.080, 0.560), (0.165, 0.125, 0.083)), 0.050)            # mandíbula
c.unir(elipsoide((0, -0.150, 0.563), (0.085, 0.078, 0.042)), 0.045)            # hocico
for s in (1, -1):
    c.unir(elipsoide((s * 0.026, -0.200, 0.566), (0.036, 0.036, 0.026)), 0.018)
c.unir(elipsoide((0, -0.190, 0.592), (0.030, 0.040, 0.024)), 0.028)            # puente de la nariz
for s in (1, -1):                                                              # picos de las mejillas y de la nuca
    def t_(pts, radios, n, k, ap=0.6):
        c.unir(tubo_campo([(s * x, y, z) for x, y, z in pts], radios, 4, aplana=(Vector((s * n[0], n[1], n[2])).normalized(), ap)), k)
    t_([(0.180, 0.040, 0.640), (0.228, 0.080, 0.628), (0.268, 0.126, 0.618), (0.299, 0.162, 0.632)], [0.060, 0.046, 0.027, 0.001], (0.75, -0.6, 0), 0.016)
    t_([(0.185, 0.000, 0.588), (0.222, 0.035, 0.592), (0.244, 0.062, 0.600), (0.258, 0.086, 0.614)], [0.034, 0.026, 0.014, 0.001], (0.85, -0.5, 0), 0.006, 0.5)
    t_([(0.175, 0.010, 0.550), (0.222, 0.056, 0.548), (0.252, 0.098, 0.552), (0.275, 0.134, 0.566)], [0.046, 0.036, 0.021, 0.001], (0.80, -0.6, 0), 0.008)
    t_([(0.150, 0.000, 0.520), (0.184, 0.034, 0.511), (0.204, 0.060, 0.505), (0.220, 0.084, 0.510)], [0.034, 0.024, 0.013, 0.001], (0.80, -0.5, -0.3), 0.006)
c.unir(tubo_campo([(0, 0.150, 0.655), (0, 0.205, 0.632), (0, 0.242, 0.617), (0, 0.270, 0.626)], [0.105, 0.080, 0.045, 0.002], 4, aplana=(Vector((0, 0, 1)), 0.42)), 0.030)
c.unir(tubo_campo([(0, 0.130, 0.590), (0, 0.185, 0.568), (0, 0.218, 0.556), (0, 0.243, 0.566)], [0.110, 0.080, 0.042, 0.002], 4, aplana=(Vector((0, 0, 1)), 0.42)), 0.026)
cabeza = c.malla(pj, "Cabeza", "Pelaje", ["Head"], 3000, simetria=True)

MASC = dist_poligono([(th * 0.0040, z) for th, z in (
    (0, 0.6165), (8, 0.614), (15, 0.606), (24, 0.5975), (33, 0.5935), (46, 0.597), (60, 0.606), (74, 0.616), (88, 0.6215), (99, 0.620), (112, 0.617),
    (103, 0.598), (97, 0.582), (104, 0.578), (116, 0.574), (124, 0.5685), (117, 0.553), (108, 0.537), (101, 0.5225), (107, 0.5185), (118, 0.512), (112, 0.500), (104, 0.488), (90, 0.474), (90, 0.40), (-1, 0.40), (-1, 0.6165))])


def crema_cara(q):
    th = math.degrees(math.atan2(abs(q.x), -(q.y - 0.0)))
    return MASC(th * 0.0040, q.z)


pintar_fino(pj, cabeza, "Crema", crema_cara, 0.007)
sup_c = Superficie(pj, cabeza)


def lam(nombre, pts, mat, sep, escalas=(1.0, 0.75, 0.5, 0.25)):
    return pj.calco(nombre, cabeza, pts, mat, ["Head"], O0, separacion=sep, escalas=escalas)


K, EJE = 0.972, 560
OJO = [(280, 660), (292, 630), (318, 612), (350, 606), (395, 606), (430, 622), (455, 656), (469, 700), (467, 732), (445, 750), (410, 759), (372, 758), (334, 746), (304, 724), (287, 694)]
IRIS = [(420 + 46 * math.cos(2 * math.pi * k / 22), 683 + 66 * math.sin(2 * math.pi * k / 22)) for k in range(22)]
IRIS_ALTO = [(378, 665), (384, 640), (400, 622), (425, 617), (446, 634), (458, 660), (462, 682), (446, 668), (420, 662), (396, 668)]
PUPILA = [(420 + 23 * math.cos(2 * math.pi * k / 16), 682 + 36 * math.sin(2 * math.pi * k / 16)) for k in range(16)]
LASH = [((262, 634), 26), ((276, 612), 34), ((306, 593), 32), ((350, 588), 30), ((395, 594), 26), ((430, 614), 18), ((456, 652), 10), ((470, 704), 4)]
CEJA = [(318, 526), (326, 506), (346, 488), (372, 476), (402, 473), (430, 482), (450, 500), (461, 524), (455, 540), (440, 542), (418, 532), (388, 523), (352, 523), (330, 531)]
for lado, sg in (("R", -1), ("L", 1)):
    def e(p, sg=sg):
        return cara(sg * (EJE - p[0]) * K, p[1])
    lam(f"Ojo{lado}", suaviza([e(q) for q in OJO], 2), "Ojos", 0.0016)
    lam(f"IrisBorde{lado}", [e((420 + (x - 420) * 1.045, 683 + (y - 683) * 1.035)) for x, y in IRIS], "Pupila", 0.0024)
    lam(f"Iris{lado}", [e(q) for q in IRIS], "Iris", 0.0032)
    lam(f"IrisAlto{lado}", suaviza([e(q) for q in IRIS_ALTO], 2), "IrisOscuro", 0.0038, (1.0, 0.5))
    lam(f"Pupila{lado}", [e(q) for q in PUPILA], "Pupila", 0.0046, (1.0, 0.5))
    bx, by = e((396 if sg < 0 else 432, 646))
    lam(f"Brillo{lado}", [(bx + a, by + b) for a, b in ovalo(0.0062, 0.0076, 14)], "Brillo", 0.0056, (1.0, 0.4))

    def tr(nombre, linea, mat, sep, rel=0.0, pasos=3):
        pj.trazo(f"{nombre}{lado}", cabeza, [e(q) for q, _ in linea], [w / 3 / PX for _, w in linea], mat, ["Head"], O0, separacion=sep, relieve=rel, pasos=pasos)
    tr("Pestana", LASH, "Pestanas", 0.0050, 0.0014)
    tr("Rabillo", [((300, 600), 30), ((268, 615), 34), ((246, 610), 20), ((227, 594), 0)], "Pestanas", 0.0053, 0.001, 2)
    tr("Costado", [((264, 628), 30), ((272, 662), 20), ((283, 696), 12), ((306, 730), 6), ((340, 752), 4), ((392, 762), 3), ((440, 756), 3), ((468, 734), 3)], "Pestanas", 0.0034, 0.0, 2)
    tr("Pliegue", [((318, 572), 0), ((360, 563), 6), ((405, 570), 7), ((444, 594), 6), ((466, 632), 0)], "PelajeOscuro", 0.0012)
    tr("Boca", [((565, 842), 7), ((545, 850), 8), ((520, 848), 8), ((494, 835), 8), ((475, 819), 5)], "Boca", 0.0012, 0.0008)
    tr("Comisura", [((480, 815), 0), ((474, 820), 7), ((470, 830), 0)], "Boca", 0.0014, 0.0, 2)
    tr("Remate", [((545, 874), 4), ((520, 872), 3), ((500, 862), 0)], "CremaOscura", 0.0010, 0.0, 2)
lam("Ceja", suaviza([cara(-(EJE - x) * K, y) for x, y in CEJA], 2), "Ceja", 0.0026)
pj.trazo("Surco", cabeza, [cara(0, 790), cara(0, 815), cara(0, 842)], [0.0030, 0.0030, 0.0040], "Boca", ["Head"], O0, separacion=0.0014, relieve=0.0006)
pn, nn = sup_c.rayo((0, -0.6, 0.598), FRENTE)
pj.forma("Nariz", pn + Vector((0, 0.002, 0.000)), (0.0250, 0.0170, 0.0170), "Nariz", ["Head"], seg=18, anillos=10,
         deformar=lambda q, d: (q[0] * (0.50 + 0.52 * suave(-1.0, 0.35, d.z)), q[1], q[2]))

# ---------------------------------------------------------------- orejas


def oreja_zorro(nombre, s, huesos):
    """Oreja por anillos: cada anillo pasa por el borde de delante (a), el hueco (ai → m → bi), el borde de fuera (b) y el dorso."""
    A = [(0.010, -0.020, 0.800), (0.040, -0.012, 0.862), (0.084, 0.014, 0.916), (0.140, 0.056, 0.970), (0.180, 0.086, 1.008), (0.196, 0.099, 1.0195)]
    AI = [(0.098, -0.004, 0.800), (0.116, 0.003, 0.848), (0.143, 0.022, 0.900), (0.174, 0.052, 0.944), (0.196, 0.076, 0.984), (0.1975, 0.095, 1.0185)]
    BI = [(0.205, 0.066, 0.700), (0.244, 0.084, 0.755), (0.248, 0.098, 0.820), (0.230, 0.096, 0.900), (0.207, 0.083, 0.982), (0.2005, 0.096, 1.0185)]
    B = [(0.220, 0.080, 0.650), (0.272, 0.122, 0.712), (0.283, 0.138, 0.798), (0.268, 0.134, 0.896), (0.228, 0.120, 0.986), (0.2030, 0.103, 1.0195)]
    D = [(0.130, 0.130, 0.655), (0.180, 0.202, 0.712), (0.178, 0.219, 0.785), (0.172, 0.202, 0.862), (0.184, 0.155, 0.966), (0.199, 0.108, 1.0190)]
    HONDO = [0.020, 0.040, 0.046, 0.030, 0.002, 0.0]
    anillos = []
    cols = [curva([Vector(p) for p in col], 3) for col in (A, AI, BI, B, D)]
    hon = curva(HONDO, 3)
    for a, ai, bi, b, d, h in zip(*cols, hon):
        w = min(1.0, (b - a).length / 0.10)
        m = (ai + bi) * 0.5 + Vector((-0.45, 0.85, 0.10)) * h
        r1 = (a + ai) * 0.5 + Vector((0.25, -0.90, 0.25)) * 0.016 * w
        r2 = (bi + b) * 0.5 + Vector((0.75, -0.60, 0.0)) * 0.012 * w
        m1, m2 = ai.lerp(m, 0.55) + Vector((-0.45, 0.85, 0.10)) * h * 0.25, bi.lerp(m, 0.55) + Vector((-0.45, 0.85, 0.10)) * h * 0.25
        q1 = (b + d) * 0.5 + Vector((0.60, 0.62, 0.0)) * 0.026 * w
        q2 = (d + a) * 0.5 + Vector((-0.55, 0.70, 0.35)) * 0.018 * w
        anillos.append([a, r1, ai, m1, m, m2, bi, r2, b, q1, d, q2])
    filas = []
    for an in anillos:
        P = []
        n = len(an)
        for i, q in enumerate(an):
            P.append(q)
            if i not in (2, 3, 4, 5):                       # el hueco, sin puntos intermedios (canto marcado)
                P.append(base._catmull(an[i - 1], an[i], an[(i + 1) % n], an[(i + 2) % n], 0.5))
        filas.append([pj.bm.verts.new((v.x * s, v.y, v.z)) for v in P])
    n = len(filas[0])
    caras, dentro = [], []
    i_ai, i_bi = 4, 8                                      # posiciones de ai y bi en el anillo
    for j in range(len(filas) - 1):
        for k in range(n):
            f = pj.bm.faces.new((filas[j][k], filas[j][(k + 1) % n], filas[j + 1][(k + 1) % n], filas[j + 1][k]))
            caras.append(f)
            if i_ai <= k < i_bi and j < 11:
                dentro.append(f)
    caras.append(pj.bm.faces.new(filas[-1]))
    parte = pj._parte(nombre, huesos)
    pj._cerrar(parte, [v for f in filas for v in f], caras, "Pelaje")
    for f in dentro:
        f.material_index = pj._mat("Crema")
    return parte


def punta_oscura(q):
    x = abs(q.x)
    z = interpolar([(0.05, 0.905), (0.10, 0.886), (0.13, 0.873), (0.18, 0.853), (0.29, 0.843)], x)
    z += 0.024 * suave(0.10, 0.04, q.y - 0.4 * max(0.0, x - 0.14)) * suave(0.24, 0.16, x)
    a = math.atan2(q.x - math.copysign(0.18, q.x), q.y - 0.10)
    return z + 0.0045 * dientes(a, 5.2) - q.z


NO = Vector((0.45, -0.85, 0.25))
for s, l in ((1, "L"), (-1, "R")):
    oh = [f"Oreja.{l}", "Head"]
    o = oreja_zorro(f"Oreja{l}", s, oh)
    pj.pintar(o, "PuntaOscura", punta_oscura, sobre="Pelaje")
    for k_, (b_, p_, w) in enumerate((((0.200, 0.050, 0.722), (0.222, 0.070, 0.782), 0.044), ((0.160, 0.028, 0.772), (0.230, 0.078, 0.826), 0.066), ((0.118, 0.004, 0.812), (0.188, 0.052, 0.884), 0.070))):
        petalo(pj, f"Pelillo{l}{k_}", (b_[0] * s, b_[1], b_[2]), (p_[0] * s, p_[1], p_[2]), (NO.x * s, NO.y, NO.z), w, 0.026, "CremaClara", oh, comba=0.10, raiz=0.85, seg=10, pasos=2)

# ---------------------------------------------------------------- flequillo

ALTO = [(-0.104, -0.112, 0.822), (-0.066, -0.095, 0.850), (0.000, -0.058, 0.866), (0.068, -0.052, 0.850), (0.132, -0.066, 0.812), (0.192, -0.100, 0.760), (0.240, -0.165, 0.722), (0.278, -0.218, 0.724)]
BAJO = [(-0.104, -0.114, 0.820), (-0.066, -0.145, 0.846), (-0.022, -0.180, 0.818), (0.022, -0.196, 0.772), (0.076, -0.204, 0.738), (0.145, -0.206, 0.714), (0.212, -0.214, 0.706), (0.278, -0.222, 0.722)]
NM = 7
c = Campo(((-0.16, -0.30, 0.64), (0.33, 0.06, 0.92)), 0.0040)
MECH = []
for i in range(NM):
    u = i / (NM - 1)
    pts = []
    for k, (a, b) in enumerate(zip(ALTO, BAJO)):
        p = Vector(a).lerp(Vector(b), u)
        comba = math.sin(math.pi * u) * math.sin(math.pi * min(1.0, k / 7.0))
        pts.append(p + (p - Vector((0, 0.05, 0.62))).normalized() * 0.020 * comba)
    MECH.append(pts)
    c.unir(tubo_campo(pts, [0.006, 0.016, 0.0225, 0.0240, 0.0235, 0.0210, 0.0150, 0.001], 5, aplana=(Vector((0.35, -0.8, 0.45)).normalized(), 0.80)), 0.0025 if i else 0.001)
c.unir(tubo_campo([(0.010, -0.105, 0.815), (0.090, -0.115, 0.775), (0.165, -0.120, 0.735), (0.225, -0.165, 0.715)], [0.048, 0.052, 0.040, 0.012], 4), 0.004)
pelo = c.malla(pj, "Flequillo", "Pelo", ["Head"], 1900)
sup_p = Superficie(pj, pelo)
for i in range(NM - 1):
    pts = []
    for k in range(1, 7):
        p = (MECH[i][k] + MECH[i + 1][k]) * 0.5
        d = (p - C0).normalized()
        q, n_ = sup_p.rayo(p + d * 0.12, -d)
        pts.append((q, n_) if q is not None else None)
    pts = [x for x in pts if x]
    Q, N_ = curva([x[0] for x in pts], 4), curva([x[1] for x in pts], 4)
    Q2 = [sup_p.cerca(q, C0) for q in Q]
    m_ = len(Q2) - 1
    surco(pj, f"MechL{i}", [q for q, _ in Q2], [n for _, n in Q2], [0.0034 * math.sin(math.pi * (j + 0.15) / (m_ + 0.3)) ** 0.6 for j in range(m_ + 1)], "PeloLinea", ["Head"], 0.0018)

# ---------------------------------------------------------------- cuello y camisa

pj.tubo("Garganta", [(0, -0.004, 0.400), (0, -0.006, 0.450), (0, 0.0, 0.540)], [0.066, 0.064, 0.075], "Crema", ["Neck", "Spine1"], seg=18, pasos=1)
CAMH = ["Hips", "Spine", "Spine1"]
camisa = pj.loft("Camisa", [(0.240, 0, 0.000, 0.118, 0.110), (0.300, 0, -0.002, 0.116, 0.109), (0.360, 0, -0.006, 0.102, 0.103), (0.410, 0, -0.010, 0.085, 0.092), (0.440, 0, -0.010, 0.070, 0.076)], "Camisa", CAMH, seg=28, pasos=2)
sup_cam = Superficie(pj, camisa)
for s in (1, -1):
    trazo_sobre(pj, f"Tapeta{s}", sup_cam, [(s * 0.0115, -0.12, z) for z in (0.270, 0.320, 0.370, 0.415)], 0.0022, "CamisaSombra", CAMH, (0, 0, 0.34), pasos=2)
for k, z in enumerate((0.398, 0.342, 0.290)):
    q, n_ = sup_cam.rayo((0, -0.6, z), FRENTE)
    pj.forma(f"BotonCam{k}", q, (0.0075, 0.0035, 0.0085), "BotonCamisa", CAMH, seg=10, anillos=6)


def chapa(nombre, pts, grueso, mat, huesos, centro):
    """Lámina con cuerpo por un contorno 3D (en abanico desde su centro), engrosada hacia dentro."""
    vs = [pj.bm.verts.new(p) for p in pts]
    m = sum((Vector(p) for p in pts), Vector()) / len(pts)
    m += (m - Vector(centro)).normalized() * 0.003
    cv_ = pj.bm.verts.new(m)
    caras = [pj.bm.faces.new((vs[i], vs[(i + 1) % len(vs)], cv_)) for i in range(len(vs))]
    for f in caras:
        f.normal_update()
    if sum(f.normal.dot(m - Vector(centro)) for f in caras) < 0:
        bmesh.ops.reverse_faces(pj.bm, faces=caras)
    parte = pj._parte(nombre, huesos)
    pj._cerrar(parte, vs + [cv_], caras, mat, recalcular=False)
    return pj.engrosar(parte, grueso)


for s in (1, -1):                                                               # cuello de la camisa, en dos picos
    chapa(f"CuelloCam{s}", [(s * 0.004, -0.094, 0.437), (s * 0.012, -0.108, 0.425), (s * 0.026, -0.116, 0.402), (s * 0.034, -0.110, 0.414), (s * 0.052, -0.092, 0.448), (s * 0.062, -0.066, 0.474), (s * 0.050, -0.070, 0.470), (s * 0.024, -0.088, 0.452)],
          0.005, "Camisa", ["Spine1", "Neck"], (0, 0.02, 0.43))
    trazo_c = [(s * 0.005, -0.098, 0.434), (s * 0.014, -0.111, 0.421), (s * 0.026, -0.1185, 0.401), (s * 0.036, -0.112, 0.416), (s * 0.053, -0.094, 0.449)]
    surco(pj, f"CuelloCamL{s}", trazo_c, [Vector((0, -1, 0.2))] * 5, [0.0018, 0.0024, 0.0026, 0.0024, 0.0012], "CamisaSombra", ["Spine1", "Neck"], 0.0012)

# ---------------------------------------------------------------- chaqueta

JX = [(0.215, 0.153), (0.250, 0.150), (0.300, 0.141), (0.350, 0.128), (0.400, 0.110), (0.440, 0.092), (0.475, 0.075)]
JF = [(0.215, -0.139), (0.275, -0.130), (0.350, -0.122), (0.400, -0.114), (0.440, -0.100), (0.475, -0.085)]
JB = [(0.215, 0.146), (0.267, 0.139), (0.293, 0.130), (0.350, 0.108), (0.418, 0.083), (0.475, 0.068)]
HEM = [(0, 0.227), (25, 0.227), (50, 0.231), (90, 0.244), (130, 0.258), (180, 0.267)]
XO = [(0.215, 0.050), (0.300, 0.045), (0.370, 0.036), (0.410, 0.030), (0.440, 0.034), (0.475, 0.040)]
JH = ["Hips", "Spine", "Spine1"]
EJE_J = Vector((0, 0, 0.35))


def hem(th):
    return interpolar(HEM, abs((th + 180) % 360 - 180))


def jac(th, z, fuera=0.0):
    t = math.radians(th)
    f, b = interpolar(JF, z), interpolar(JB, z)
    return Vector(((interpolar(JX, z) + fuera) * math.sin(t), (f + b) / 2 - ((b - f) / 2 + fuera) * math.cos(t), z))


TH = 44
FILAS = [(0.0, 0.0), (0.10, 0.0), (0.22, 0.0), (0.36, 0.0), (0.50, 0.0), (0.64, 0.0), (0.78, 0.0), (0.872, 0.0), (0.880, 0.0035), (0.975, 0.0042), (0.996, 0.0015), (1.0, -0.0035)]
filas = []
for s_, fu in FILAS:
    fila = []
    for k in range(TH + 1):
        u = k / TH
        z0, z1 = 0.470, hem(0)
        z_ = z0 + (z1 - z0) * s_
        for _ in range(3):
            a0 = math.degrees(math.asin(min(0.9, interpolar(XO, z_) / interpolar(JX, z_))))
            th = a0 + (360 - 2 * a0) * u
            z_ = z0 + (hem(th) - z0) * s_
        z_ += 0.010 * suave(0.10, 0.0, min(u, 1 - u) * TH / 6) * suave(0.9, 1.0, s_)     # pico de la abertura, redondo
        fila.append(pj.bm.verts.new(jac(th, z_, fu)))
    filas.append(fila)
caras = [pj.bm.faces.new((filas[j][k], filas[j + 1][k], filas[j + 1][k + 1], filas[j][k + 1])) for j in range(len(FILAS) - 1) for k in range(TH)]
for f in caras:
    f.normal_update()
if sum(f.normal.dot(Vector((f.calc_center_median().x, f.calc_center_median().y, 0))) for f in caras) < 0:
    bmesh.ops.reverse_faces(pj.bm, faces=caras)
chaq = pj._parte("Chaqueta", JH)
pj._cerrar(chaq, [v for f in filas for v in f], caras, "Chaqueta", recalcular=False)
pj.engrosar(chaq, 0.011)
sup_j = Superficie(pj, chaq)


def linea_j(nombre, pts, ancho, mat="ChaquetaOscura", n=3, alza=0.0012, puntas=(1.0, 1.0)):
    """Línea pintada en la chaqueta por puntos (θ, z)."""
    P = [jac(th, z) for th, z in pts]
    Q = []
    for p in curva(P, n):
        d = Vector((p.x, p.y, 0)).normalized()
        q, n_ = sup_j.rayo(p + d * 0.06, -d)
        if q is not None:
            Q.append((q, n_))
    m = len(Q) - 1
    surco(pj, nombre, [q for q, _ in Q], [n_ for _, n_ in Q], [ancho * (puntas[0] if i == 0 else puntas[1] if i == m else 1.0) for i in range(m + 1)], mat, JH, alza)


linea_j("CosturaBajo", [(th, hem(th) + 0.030) for th in list(range(24, 345, 8))], 0.0022, n=1)
linea_j("CosturaEspalda", [(180, z) for z in (0.270, 0.320, 0.370, 0.43)], 0.0024, puntas=(0.5, 0.5))
for s in (1, -1):
    linea_j(f"CosturaBorde{s}", [(s * (math.degrees(math.asin(interpolar(XO, z) / interpolar(JX, z))) + 5.5), z) for z in (0.262, 0.300, 0.340, 0.375)], 0.0022, puntas=(0.5, 0.2))

# Remiendo con sus puntadas (a su derecha, −x).


def rem(u, v):
    """Punto del remiendo: u, v de −1 a 1."""
    return jac(-(43.0 + 21.0 * u + 2.0 * v), 0.318 + 0.047 * v + 0.004 * u)


NR = 8
g = []
for j in range(NR + 1):
    fila = []
    for k in range(NR + 1):
        u, v = -1 + 2 * k / NR, -1 + 2 * j / NR
        r = max(abs(u), abs(v)) / max(1e-6, (abs(u) ** 6 + abs(v) ** 6) ** (1 / 6)) if (u or v) else 1.0
        p = rem(u * r, v * r)
        d = Vector((p.x, p.y, 0)).normalized()
        q, n_ = sup_j.rayo(p + d * 0.06, -d)
        borde = suave(1.0, 0.75, max(abs(u), abs(v)))
        fila.append(pj.bm.verts.new(q + n_ * (0.0005 + 0.0050 * min(1.0, borde * 1.6))))
    g.append(fila)
caras = [pj.bm.faces.new((g[j][k], g[j][k + 1], g[j + 1][k + 1], g[j + 1][k])) for j in range(NR) for k in range(NR)]
for f in caras:
    f.normal_update()
    if f.normal.dot(Vector((f.calc_center_median().x, f.calc_center_median().y, 0))) < 0:
        bmesh.ops.reverse_faces(pj.bm, faces=[f])
remiendo = pj._parte("Remiendo", JH)
pj._cerrar(remiendo, [v for f in g for v in f], caras, "Remiendo", recalcular=False)
for k, (u, v, hu, hv) in enumerate([(x, 1.0, 0, 1) for x in (-0.55, 0.02, 0.60)] + [(x, -1.0, 0, 1) for x in (-0.60, 0.0, 0.60)] + [(1.0, y, 1, 0) for y in (-0.45, 0.45)] + [(-1.0, y, 1, 0) for y in (-0.45, 0.35)]):
    pts = []
    for t in (-0.24, -0.12, 0.0, 0.12, 0.24):
        p = rem(u + hu * t * 1.1, v + hv * t)
        d = Vector((p.x, p.y, 0)).normalized()
        q, n_ = sup_j.rayo(p + d * 0.06, -d)
        pts.append(q + n_ * (0.0065 if abs(t) < 0.2 else 0.0010))
    pj.tubo(f"Puntada{k}", pts, [0.0030] * 5, "Puntada", JH, seg=6, pasos=1)

# Botones: dos grandes a su izquierda y el pequeño a su derecha.
for k, (x, z, r) in enumerate(((0.075, 0.370, 0.0175), (0.090, 0.285, 0.0180))):
    q, n_ = sup_j.rayo((x, -0.6, z), FRENTE)
    G = n_.to_track_quat("Z", "Y").to_matrix().to_4x4()
    pj.forma(f"Boton{k}", q + n_ * 0.004, (r, r, 0.0085), "Boton", JH, seg=20, anillos=10, giro=G,
             deformar=lambda q_, d: (q_[0], q_[1], min(q_[2], 0.0062 - 0.0030 * suave(0.80, 0.55, math.hypot(d.x, d.y)) if d.z > 0 else q_[2])))
    aro = [q + n_ * 0.0082 + G.to_3x3() @ Vector((r * 0.66 * math.cos(a), r * 0.66 * math.sin(a), 0)) for a in (2 * math.pi * i / 18 for i in range(19))]
    surco(pj, f"BotonAro{k}", aro, [n_] * 19, [0.0022] * 19, "BotonOscuro", JH, 0.0022)
    for dx in (-0.003, 0.003):
        pj.forma(f"BotonOjo{k}{dx}", q + n_ * 0.0078 + G.to_3x3() @ Vector((dx, 0, 0)), (0.0016, 0.0016, 0.0014), "BotonOscuro", JH, seg=6, anillos=4)
q, n_ = sup_j.rayo((-0.050, -0.6, 0.372), FRENTE)
pj.forma("BotonChico", q, (0.0072, 0.0040, 0.0072), "BotonOscuro", JH, seg=10, anillos=6)

# Cuello de la chaqueta: por dentro sube al cuello y por fuera cae en dos solapas.
CRESTA = [(0.026, -0.121, 0.402), (0.040, -0.110, 0.428), (0.060, -0.086, 0.458), (0.079, -0.046, 0.476), (0.086, 0.010, 0.481), (0.066, 0.058, 0.482), (0.0, 0.078, 0.482)]
FUERA = [(0.076, -0.117, 0.391), (0.094, -0.106, 0.398), (0.112, -0.076, 0.415), (0.124, -0.026, 0.430), (0.122, 0.030, 0.438), (0.086, 0.082, 0.439), (0.0, 0.104, 0.438)]
DENTRO = [(0.030, -0.112, 0.402), (0.040, -0.100, 0.425), (0.054, -0.078, 0.448), (0.068, -0.042, 0.460), (0.074, 0.010, 0.464), (0.056, 0.048, 0.464), (0.0, 0.064, 0.464)]


def simet(L):
    P = [Vector(p) for p in L]
    return curva(P + [Vector((-p.x, p.y, p.z)) for p in reversed(P[:-1])], 3)


cr, fu_, de = simet(CRESTA), simet(FUERA), simet(DENTRO)
filas = []
for a, b, d in zip(cr, fu_, de):
    fu = Vector((a.x + b.x, a.y + b.y - 0.01, 0)).normalized()
    fila = [d, a, a.lerp(b, 0.30) + fu * 0.0120 + Vector((0, 0, 0.005)), a.lerp(b, 0.68) + fu * 0.0115 + Vector((0, 0, 0.003)), b.lerp(a, 0.06) + fu * 0.0075, b]
    filas.append([pj.bm.verts.new(p) for p in fila])
caras = [pj.bm.faces.new((filas[i][j], filas[i + 1][j], filas[i + 1][j + 1], filas[i][j + 1])) for i in range(len(filas) - 1) for j in range(5)]
for f in caras:
    f.normal_update()
arriba_ = [f for f in caras]
if sum(f.normal.dot(f.calc_center_median() - Vector((0, 0, 0.40))) for f in arriba_) < 0:
    bmesh.ops.reverse_faces(pj.bm, faces=caras)
cuello = pj._parte("CuelloChaq", ["Spine1", "Neck"])
pj._cerrar(cuello, [v for f in filas for v in f], caras, "Chaqueta", recalcular=False)
pj.engrosar(cuello, 0.010)

# ---------------------------------------------------------------- mangas, manos y piernas

DC = Vector((0.66, 0.10, -0.745)).normalized()                                  # eje de la vuelta de la manga
for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    esp = Matrix.Scale(-1, 4, Vector((1, 0, 0))) if s < 0 else None

    def m(v, s=s):
        return Vector((v[0] * s, v[1], v[2]))
    AH = [f"{lado}Shoulder", f"{lado}Arm", f"{lado}ForeArm", "Spine1"]
    pj.tubo(f"Manga{lado}", [m((0.068, 0.006, 0.440)), m((0.104, 0.014, 0.408)), m((0.140, 0.022, 0.366)), m((0.170, 0.030, 0.332)), m((0.186, 0.033, 0.314))], [0.034, 0.050, 0.0500, 0.0505, 0.0480], "Chaqueta",
            AH, seg=16, pasos=2, tapas=("redonda", "plana"))
    c0 = Vector((0.168, 0.0300, 0.336))
    pj.tubo(f"Vuelta{lado}", [m(c0 + DC * t) for t in (-0.002, 0.000, 0.007, 0.030, 0.048, 0.055, 0.053, 0.040)], [0.0470, 0.0530, 0.0575, 0.0590, 0.0590, 0.0545, 0.0470, 0.0430], "ChaquetaClara",
            [f"{lado}ForeArm"], seg=20, pasos=1, tapas=("plana", "plana"))
    c = Campo(((0.13, -0.06, 0.17), (0.32, 0.12, 0.36)), 0.0030)
    c.unir(tubo_campo([(0.175, 0.031, 0.325), (0.196, 0.035, 0.292), (0.210, 0.036, 0.262)], [0.036, 0.034, 0.033], 2), 0.004)
    c.unir(elipsoide((0.214, 0.035, 0.252), (0.0350, 0.0350, 0.0310)), 0.012)
    for pts, r in (([(0.200, 0.052, 0.240), (0.196, 0.061, 0.220), (0.194, 0.064, 0.205)], (0.0140, 0.0142, 0.0134)), ([(0.214, 0.042, 0.232), (0.218, 0.044, 0.214), (0.221, 0.046, 0.200)], (0.0142, 0.0146, 0.0138)),
                   ([(0.230, 0.026, 0.238), (0.243, 0.022, 0.222), (0.251, 0.021, 0.212)], (0.0140, 0.0144, 0.0136)), ([(0.228, 0.012, 0.258), (0.250, 0.000, 0.260), (0.268, -0.006, 0.256)], (0.0165, 0.0150, 0.0145))):
        c.unir(tubo_campo(pts, r, 3), 0.0032)
    c.malla(pj, f"Mano{lado}", "Pata", [f"{lado}ForeArm", f"{lado}Hand"], 1300, mover=esp)
    # Pierna y pie.
    PH = [f"{lado}UpLeg", f"{lado}Leg", f"{lado}Foot"]
    pierna = pj.tubo(f"Pierna{lado}", [m((0.077, 0.018, 0.140)), m((0.077, 0.018, 0.105)), m((0.077, 0.019, 0.072)), m((0.077, 0.020, 0.040)), m((0.077, 0.020, 0.010))], [0.0520, 0.0510, 0.0495, 0.0500, 0.0500], "Pelaje", PH, seg=20, pasos=2,
                     tapas=("plana", "plana"))
    pj.pintar(pierna, "Pata", lambda q, s=s: q.z - 0.0875 - 0.0035 * dientes(math.atan2(q.y - 0.018, q.x - s * 0.077), 2.6))
    pie_h = [f"{lado}Foot", f"{lado}ToeBase"]
    pie = pie_con_dedos(pj, f"Pie{lado}", (s * 0.077, 0.004, 0.022), (0.0570, 0.074, 0.068, 0.034), "Pata", pie_h, fuera=(s, 0, 0), giro=4.0, surcos=(0.50, -0.10), hondo=0.010, medio=0.045, seg=22)[0]
    sup_pie = Superficie(pj, pie)
    for k_, dx in enumerate((0.0285, -0.0060)):
        trazo_sobre(pj, f"Dedo{lado}{k_}", sup_pie, [(s * (0.081 + dx), -0.085, 0.008), (s * (0.081 + dx), -0.078, 0.028), (s * (0.079 + dx * 0.96), -0.052, 0.050)], 0.0038, "PataOscura", pie_h, (s * 0.077, 0.0, 0.01), pasos=3, alza=0.0016, puntas=(1.0, 0.0))

# ---------------------------------------------------------------- pantalón y cinturón

PTH = ["Hips", "LeftUpLeg", "RightUpLeg"]
c = Campo(((-0.18, -0.15, 0.10), (0.18, 0.16, 0.30)), 0.0046)
c.unir(elipsoide((0, 0.008, 0.222), (0.143, 0.119, 0.085)), 0.001)
for s in (1, -1):
    c.unir(tubo_campo([(s * 0.070, 0.014, 0.225), (s * 0.075, 0.015, 0.175), (s * 0.077, 0.016, 0.135)], [0.072, 0.070, 0.068], 2, aplana=(Vector((1, 0, 0)), 0.96)), 0.012)
pant = c.malla(pj, "Pantalon", "Pantalon", PTH, 1100, simetria=True)
sup_pt = Superficie(pj, pant)
CP = (0, 0.01, 0.20)


def lin_p(nombre, pts, w=0.0026, puntas=(0.4, 0.4), centro=CP):
    trazo_sobre(pj, nombre, sup_pt, pts, w, "PantalonOscuro", PTH, centro, pasos=3, alza=0.0014, puntas=puntas)


lin_p("Bragueta", [(0.0, -0.13, 0.245), (0.0, -0.12, 0.200), (0.0, -0.10, 0.172)])
lin_p("Bragueta2", [(0.030, -0.13, 0.235), (0.029, -0.12, 0.205), (0.018, -0.12, 0.186), (0.002, -0.12, 0.178)])
lin_p("Trasero", [(0.0, 0.14, 0.260), (0.0, 0.13, 0.200), (0.0, 0.10, 0.165)])
for s in (1, -1):
    lin_p(f"Bolsillo{s}", [(s * 0.105, -0.11, 0.235), (s * 0.122, -0.085, 0.222), (s * 0.146, -0.045, 0.216)])
    lin_p(f"Lateral{s}", [(s * 0.15, 0.015, 0.250), (s * 0.15, 0.015, 0.205), (s * 0.15, 0.016, 0.165)])
    lin_p(f"BolsilloT{s}", [(s * 0.052, 0.14, 0.246), (s * 0.052, 0.14, 0.220), (s * 0.066, 0.13, 0.206), (s * 0.090, 0.12, 0.210), (s * 0.098, 0.12, 0.240)])
    lado = "Left" if s > 0 else "Right"
    vu = pj.loft(f"VueltaPant{lado}", [(0.126, s * 0.0785, 0.016, 0.050, 0.056), (0.110, s * 0.0785, 0.016, 0.058, 0.066), (0.104, s * 0.0785, 0.016, 0.069, 0.079), (0.108, s * 0.0785, 0.016, 0.0735, 0.0840), (0.130, s * 0.0785, 0.016, 0.0752, 0.0865),
                                       (0.156, s * 0.0785, 0.016, 0.0768, 0.0880), (0.163, s * 0.0785, 0.016, 0.0745, 0.0860), (0.164, s * 0.0785, 0.016, 0.0690, 0.0800), (0.158, s * 0.0785, 0.016, 0.055, 0.065)], "Vuelta", [f"{lado}UpLeg"], seg=24, pasos=1, tapas=(False, False))
    sup_v = Superficie(pj, vu)
    trazo_sobre(pj, f"VueltaL{lado}", sup_v, [(s * 0.16, 0.030, z) for z in (0.162, 0.135, 0.108)], 0.0024, "PantalonOscuro", [f"{lado}UpLeg"], (s * 0.0785, 0.016, 0.135), pasos=2, puntas=(0.6, 0.6))
CNH = ["Hips", "Spine"]
pj.loft("Cinturon", [(0.228, 0, 0.0, 0.124, 0.110), (0.231, 0, 0.0, 0.132, 0.1185), (0.268, 0, 0.0, 0.130, 0.1185), (0.271, 0, 0.0, 0.122, 0.110)], "Cinturon", CNH, seg=32, pasos=1)
HB = [(-0.028, -0.024), (0.028, -0.024), (0.028, 0.024), (-0.028, 0.024)]
bm = pj.bm
yb, vs = -0.1185, []
for (esc, dy) in ((1.0, 0.004), (1.0, -0.006), (0.93, -0.009), (0.72, -0.009), (0.66, -0.006), (0.66, 0.004)):
    anillo = []
    for k in range(24):
        a = 2 * math.pi * (k + 0.5) / 24
        ca, sa = math.cos(a), math.sin(a)
        r = (abs(ca) ** 7 + abs(sa) ** 7) ** (-1 / 7)
        anillo.append(bm.verts.new((0.0285 * ca * r * esc, yb + dy, 0.250 + 0.0255 * sa * r * esc)))
    vs.append(anillo)
caras = [bm.faces.new((vs[i][k], vs[i][(k + 1) % 24], vs[(i + 1) % 6][(k + 1) % 24], vs[(i + 1) % 6][k])) for i in range(6) for k in range(24)]
heb = pj._parte("Hebilla", CNH)
pj._cerrar(heb, [v for an in vs for v in an], caras, "Hebilla")
for s in (1, -1):
    pj.forma(f"Pincho{s}", (s * 0.0165, yb - 0.0035, 0.250), (0.0050, 0.0035, 0.0026), "Hebilla", CNH, seg=8, anillos=6)

# ---------------------------------------------------------------- cola

TH_ = ["Tail1", "Tail2", "Tail3"]
c = Campo(((-0.14, -0.02, 0.0), (0.14, 0.36, 0.34)), 0.0052)
c.unir(tubo_campo([(0, 0.085, 0.245), (0, 0.150, 0.222), (0, 0.205, 0.178), (0, 0.238, 0.112), (0, 0.258, 0.056), (0, 0.268, 0.024)], [0.050, 0.094, 0.116, 0.088, 0.036, 0.002], 4, aplana=(Vector((1, 0, 0)), 0.84)), 0.001)
cola = c.malla(pj, "Cola", "Pelaje", TH_, 1100, simetria=True)


def punta_cola(q):
    y, z = q.y - 0.20, q.z - 0.17
    a = math.atan2(q.x / 0.84, 0.72 * y + 0.69 * z)
    t = a / (2 * math.pi) * 10
    diente = abs((t % 1.0) - 0.5) * 4 - 1                                        # 1 en el centro de la espalda (pico crema hacia arriba)
    return -(q.y * 0.69 - q.z * 0.72 - 0.020) - 0.020 * diente


pj.pintar(cola, "Crema", punta_cola)

# ---------------------------------------------------------------- montaje y clips

rig, malla = pj.construir()
CLIPS = {
    "Reposo": clip_reposo(rig, largo=66, respiro=2.4, cola=9.0, oreja=-16.0, brazos=3.0),
    "Hablar": clip_hablar(rig, largo=48, brazo=0.85),
    "Senalar": clip_senalar(rig, largo=42, alto=48.0, delante=25.0),
    "Caminar": clip_caminar(rig, largo=16, muslo=22.0, brazo=20.0, rebote=0.016, cola=9.0),
}
reposo_rig(rig)

HOJA = {"alto": 1024, "ancho": 1150, "px_por_m": PX, "suelo": SUELO, "centros": {"frente": 220, "tresc": 598, "espalda": 951}, "giros": {"tresc": -90.0}, "fondo": (218, 208, 203)}
estudio = Estudio(luz=2.3, fondo=(218, 208, 203))
bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.78
bpy.context.scene.eevee.taa_render_samples = 48
estudio.vista("//eira.png", 512, 1024, PX, suelo_px=SUELO, giro=0, renderizar=False)
guardar_y_exportar(rig, malla, BLEND, [FBX])

if QUE in ("todo", "hoja"):
    laminas(estudio, rig, "Eira", HOJA_PNG, HOJA, [
        ("cara", 40, 235, 360, 320), ("perfil", 430, 235, 340, 320), ("nuca", 780, 235, 345, 320), ("cuerpo", 50, 535, 340, 290), ("cuerpo_perfil", 405, 535, 330, 290),
        ("espalda", 780, 535, 340, 290), ("mano", 50, 620, 110, 100), ("pies", 130, 745, 180, 75)], REVISION, elevacion={"frente": ELEV, "espalda": ELEV})
if QUE == "todo":
    hoja_de_poses(estudio, rig, [(CLIPS["Reposo"], 33), (CLIPS["Hablar"], 8), (CLIPS["Hablar"], 24), (CLIPS["Senalar"], 15), (CLIPS["Caminar"], 0), (CLIPS["Caminar"], 4)],
                  os.path.join(REVISION, "poses.jpg"), px_por_m=450, columnas=3)
comprobar_fbx(os.path.abspath(FBX))
