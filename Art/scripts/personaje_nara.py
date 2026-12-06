"""Nara, la gata mayor de la campanilla (El bosque de los olvidados): gata chibi de 0,84 m hasta lo alto del pelo.

Hoja: Art/Personajes/conceptos/nara-v2.png (la v1 no vale). Base: personaje_base.py; ayudas: personaje_escultura.py.

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_nara.py -- \
        Art/Personajes/nara/nara_v1.blend Art/Personajes/fbx/Nara.fbx Art/Personajes/nara/revision [todo|hoja|nada]

Medidas (hoja → metros): pelo en la fila 349 y suelo en la 917 → 677 px/m; eje en la columna 213 de frente, 583 de perfil
(estricto, mirando a la derecha: giro −90) y 950 de espaldas. La hoja mira desde unos 4°. De frente la cabeza va girada unos
grados; aquí la cara es simétrica (media de los dos lados). La hoja no es un plano: el bastón y la cola cambian de sitio entre
vistas; el bastón va donde lo lleva de frente y la cola, detrás y algo a su derecha.
El brazo derecho se modela doblado con el bastón (objeto aparte «Nara_Baston», hijo de RightHand); los clips hablan y señalan
con la izquierda. Huesos extra: Oreja.L/R y Tail1…3.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import personaje_base as base  # noqa: E402
from personaje_base import *  # noqa: E402,F401,F403
from personaje_detalles import interpolar, petalo, pie_con_dedos  # noqa: E402
from personaje_escultura import *  # noqa: E402,F401,F403

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/nara/nara_v1.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Nara.fbx")
REVISION = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/nara/revision")
QUE = args[3] if len(args) > 3 else "todo"
HOJA_PNG = os.path.join(RAIZ, "Art/Personajes/conceptos/nara-v2.png")
PX, SUELO, ELEV = 677.0, 917, 4.0

escena_vacia()
random.seed(7)

MATERIALES = {
    "Pelo": color("#e9d3c7"), "PeloClaro": color("#f6e8dc"), "Pelaje": color("#e8cec1"), "PeloSombra": color("#c6a698"), "Hocico": color("#f0d6c5"),
    "Oreja": color("#d08a72"), "Nariz": color("#b9614f"), "Boca": color("#5a3427"), "Ceja": color("#f5e6da"), "Bigote": color("#f7efe6"),
    "Ojos": color("#f7e8dc"), "Iris": color("#663619"), "IrisClaro": color("#a76a35"), "Pupila": color("#241206"), "Brillo": (color("#fff6ea"), 0.5), "Pestanas": color("#2b170e"),
    "Gafas": color("#54382a"),
    "Chal": color("#63333b"), "ChalOscuro": color("#4f2830"), "ChalTrama": color("#7d4548"), "Bordado": color("#b4743f"), "Cordon": color("#9c5c39"), "Borla": color("#9c5c3a"),
    "Falda": color("#6b3239"), "FaldaOscura": color("#54242b"), "FaldaTrama": color("#874347"),
    "Delantal": color("#c69f85"), "DelantalTrama": color("#aa826a"), "Manga": color("#d0af9b"), "MangaTrama": color("#b58f7b"),
    "Laton": color("#bb8638"), "LatonOscuro": color("#8f5f25"), "Baston": color("#87502f"), "BastonOscuro": color("#4b2d1d"),
}

# ---------------------------------------------------------------- esqueleto

OREJA = (Vector((0.034, -0.004, 0.836)), Vector((0.166, 0.128, 0.748)), Vector((0.122, 0.066, 0.924)))
HUESOS = esqueleto_chibi(
    cadera=0.15, columna=0.21, pecho=0.31, cuello=0.49, base_cabeza=0.555, craneo=0.84,
    clavicula=(0.03, 0.470), hombro=(0.112, 0.0, 0.462), codo=(0.162, -0.008, 0.385), muneca=(0.177, -0.017, 0.280),
    fin_mano=(0.181, -0.020, 0.216), pierna_x=0.056, rodilla=(0.056, -0.003, 0.085), tobillo=(0.056, 0.0, 0.040),
    dedos=(0.056, -0.055, 0.016), punta=(0.056, -0.092, 0.016), oreja=((0.10, 0.060, 0.800), tuple(OREJA[2])),
    cola=((0.0, 0.125, 0.130), (-0.070, 0.190, 0.084), (-0.160, 0.188, 0.096), (-0.203, 0.154, 0.200)))
HUESOS["RightArm"] = ((-0.112, 0.0, 0.462), (-0.152, -0.044, 0.385), "RightShoulder")
HUESOS["RightForeArm"] = ((-0.152, -0.044, 0.385), (-0.100, -0.126, 0.378), "RightArm")
HUESOS["RightHand"] = ((-0.100, -0.126, 0.378), (-0.056, -0.181, 0.362), "RightForeArm")
pj = Personaje("Nara", HUESOS, MATERIALES)
FRENTE = Vector((0, 1, 0))
C0 = Vector((0, 0.003, 0.700))


def cara(d, Y):
    """(u, v) en metros del recorte ×4 de la cara: `d` = px desde el eje de la nariz, `Y` = fila del recorte."""
    return d / 4 / PX, (SUELO - 280 - Y / 4) / PX + 0.008


# ---------------------------------------------------------------- cabeza

c = Campo(((-0.24, -0.25, 0.53), (0.24, 0.24, 0.90)), 0.0040)
c.unir(elipsoide((0, 0.026, 0.700), (0.184, 0.130, 0.140)), 0.001)
c.unir(elipsoide((0, -0.024, 0.700), (0.128, 0.132, 0.122)), 0.055)            # la cara, más estrecha que el cráneo: de perfil se ve el ojo
c.unir(elipsoide((0, 0.016, 0.652), (0.184, 0.122, 0.090)), 0.045)             # mejillas llenas, abajo
c.unir(elipsoide((0, -0.112, 0.628), (0.092, 0.092, 0.062)), 0.050)            # hocico
for s in (1, -1):
    c.unir(elipsoide((s * 0.027, -0.174, 0.648), (0.032, 0.030, 0.026)), 0.014)
c.unir(elipsoide((0, -0.158, 0.612), (0.048, 0.036, 0.026)), 0.024)
c.unir(elipsoide((0, -0.150, 0.690), (0.026, 0.030, 0.030)), 0.030)            # puente de la nariz
cabeza = c.malla(pj, "Cabeza", "Pelaje", ["Head"], 2300, simetria=True)

# Hocico y mentón crema, con borde blando.
CREMA = dist_poligono(suaviza([cara(d, Y) for d, Y in ((0, 792), (60, 782), (120, 790), (180, 822), (230, 870), (300, 915), (330, 960), (260, 1100), (0, 1160), (-260, 1100),
                                                      (-330, 960), (-300, 915), (-230, 870), (-180, 822), (-120, 790), (-60, 782))], 3))
pintar_fino(pj, cabeza, "Hocico", lambda q: CREMA(q.x, q.z) if q.y < -0.03 else 0.05, 0.008)


def lam(nombre, pts, mat, sep, escalas=(1.0, 0.75, 0.5, 0.25)):
    return pj.calco(nombre, cabeza, pts, mat, ["Head"], Vector((0, 0, 0)), separacion=sep, escalas=escalas)


K = 0.925                                                                       # ojo de la izquierda de la hoja → ojo medio
OJO = [(335, 690), (350, 662), (380, 637), (420, 622), (465, 616), (505, 626), (530, 650), (543, 690), (546, 737), (480, 739), (400, 738), (360, 726), (340, 706)]
IRIS = [(436, 692), (438, 664), (450, 640), (472, 625), (505, 628), (530, 652), (543, 690), (546, 736), (500, 738), (462, 736), (444, 718)]
IRIS_BAJO = [(438, 706), (470, 700), (500, 704), (544, 700), (546, 734), (500, 737), (464, 734), (446, 720)]
PUPILA = [(493 + 25 * math.cos(2 * math.pi * k / 16), 694 + 30 * math.sin(2 * math.pi * k / 16)) for k in range(16)]
LASH = [((318, 700), 4), ((322, 680), 15), ((340, 652), 22), ((385, 624), 23), ((440, 609), 22), ((492, 612), 20), ((530, 640), 15), ((547, 690), 8), ((549, 725), 3)]
for lado, sg in (("R", -1), ("L", 1)):
    def e(p, sg=sg):
        return cara(sg * (652 - p[0]) * K, p[1])
    lam(f"Ojo{lado}", suaviza([e(q) for q in OJO], 2), "Ojos", 0.0016)
    lam(f"Iris{lado}", suaviza([e(q) for q in IRIS], 2), "Iris", 0.0028)
    lam(f"IrisBajo{lado}", suaviza([e(q) for q in IRIS_BAJO], 2), "IrisClaro", 0.0036, (1.0, 0.5))
    lam(f"Pupila{lado}", [e(q) for q in PUPILA], "Pupila", 0.0044, (1.0, 0.5))
    bx, by = e((499 if sg < 0 else 475, 664))
    lam(f"Brillo{lado}", [(bx + a, by + b) for a, b in ovalo(0.0046, 0.0046, 12)], "Brillo", 0.0052, (1.0, 0.4))

    def tr(nombre, linea, mat, sep, rel=0.0, pasos=3, sg=sg):
        pj.trazo(f"{nombre}{lado}", cabeza, [e(q) for q, _ in linea], [w / 4 / PX for _, w in linea], mat, ["Head"], Vector((0, 0, 0)), separacion=sep, relieve=rel, pasos=pasos)
    tr("Pestana", LASH, "Pestanas", 0.0046, 0.0012)
    tr("Rabillo", [((345, 688), 16), ((312, 680), 17), ((285, 670), 10), ((260, 658), 0)], "Pestanas", 0.0048, 0.001, 2)
    tr("Rabillo2", [((345, 662), 12), ((322, 655), 9), ((300, 648), 0)], "Pestanas", 0.0050, 0.0, 2)
    tr("Linea", [((322, 695), 5), ((345, 722), 6), ((380, 737), 6), ((460, 740), 5), ((552, 740), 3)], "Pestanas", 0.0030)
    tr("Pliegue", [((352, 618), 0), ((385, 578), 7), ((445, 550), 8), ((510, 553), 7), ((560, 600), 0)], "PeloSombra", 0.0012)
    tr("Ceja", [((540, 474), 14), ((520, 460), 44), ((475, 452), 56), ((425, 462), 52), ((378, 490), 42), ((340, 528), 28), ((312, 560), 14), ((292, 588), 0)], "Ceja", 0.0020, 0.0060, 2)
    for k_, (a_, b_) in enumerate((((510, 440), (474, 420)), ((458, 434), (420, 430)), ((405, 456), (370, 466)))):       # puntas de la ceja
        tr(f"CejaP{k_}", [(a_, 26), (((a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2), 18), (b_, 0)], "Ceja", 0.0030, 0.003, 1)
    tr("Arruga1", [((300, 742), 0), ((260, 728), 9), ((205, 738), 0)], "PeloClaro", 0.0012)
    tr("Arruga2", [((285, 715), 0), ((255, 704), 8), ((215, 708), 0)], "PeloClaro", 0.0012)
    tr("Entrecejo", [((612, 430), 0), ((604, 412), 6), ((596, 392), 0)], "PeloSombra", 0.0010, 0.0, 1)
    for k_, (a_, b_) in enumerate(((570, 828), (548, 815), (560, 850), (430, 852), (440, 884))):
        cx, cy = e((a_, b_))
        lam(f"Peca{lado}{k_}", [(cx + u, cy + v) for u, v in ovalo(0.0014, 0.0014, 6)], "Nariz", 0.0012, (1.0,))
    boca = [((652, 845), 8), ((617, 868), 8), ((580, 871), 8), ((545, 858), 8), ((522, 840), 9), ((512, 826), 3)]
    tr("Boca", boca, "Boca", 0.0012, 0.0010)
pj.trazo("Surco", cabeza, [cara(0, 800), cara(0, 822), cara(0, 846)], [0.0022, 0.0024, 0.0030], "Boca", ["Head"], Vector((0, 0, 0)), separacion=0.0014, relieve=0.0006)
sup_c = Superficie(pj, cabeza)
pn, nn = sup_c.rayo((0, -0.6, cara(0, 772)[1]), FRENTE)
pj.forma("Nariz", pn + Vector((0, 0.001, 0)), (0.0195, 0.0125, 0.0108), "Nariz", ["Head"], seg=16, anillos=9,
         deformar=lambda q, d: (q[0] * (0.62 + 0.45 * suave(-0.9, 0.5, d.z)), q[1], q[2]))
for s in (1, -1):
    for k_, pts in enumerate((((0.050, -0.160, 0.657), (0.142, -0.092, 0.662), (0.222, -0.010, 0.622)), ((0.054, -0.160, 0.647), (0.138, -0.098, 0.630), (0.210, -0.030, 0.586)),
                              ((0.054, -0.160, 0.638), (0.122, -0.110, 0.610), (0.180, -0.055, 0.562)))):
        pj.tubo(f"Bigote{k_}{'L' if s > 0 else 'R'}", [(a * s, b, c_) for a, b, c_ in pts], [0.0020, 0.0021, 0.0], "Bigote", ["Head"], seg=4, pasos=3)

# Gafas redondas en la punta del hocico.
for s in (1, -1):
    G = Vector((s * 0.0455, -0.199, 0.687))
    nG = Vector((s * 0.22, -1, 0.10)).normalized()
    uG = Vector((0, 0, 1)).cross(nG).normalized()
    vG = nG.cross(uG)
    pj.tubo(f"Aro{s}", [G + uG * (0.0205 * math.cos(2 * math.pi * k / 20)) + vG * (0.0215 * math.sin(2 * math.pi * k / 20)) for k in range(20)], [0.0024] * 20, "Gafas",
            ["Head"], seg=5, pasos=1, cerrado=True)
    pj.tubo(f"Patilla{s}", [G + Vector((s * 0.0200, 0.004, 0.004)), G + Vector((s * 0.024, 0.018, 0.005)), G + Vector((s * 0.027, 0.034, 0.005))], [0.0020] * 3, "Gafas", ["Head"], seg=5, pasos=2)
pj.tubo("Puente", [(-0.0255, -0.202, 0.692), (-0.012, -0.209, 0.699), (0, -0.211, 0.701), (0.012, -0.209, 0.699), (0.0255, -0.202, 0.692)], [0.0023] * 5, "Gafas", ["Head"], seg=5, pasos=2)

# ---------------------------------------------------------------- pelo peinado hacia atrás, moños y orejas


def sobre_craneo(p, fuera=0.0):
    """Lleva un punto a la superficie del cráneo (desde su centro) y lo separa `fuera`."""
    d = (Vector(p) - C0).normalized()
    q, n = sup_c.rayo(C0 + d * 0.5, -d)
    return q + n * fuera, n


c = Campo(((-0.24, -0.18, 0.54), (0.24, 0.24, 0.90)), 0.0036)
MECHAS = [                                                                       # de la frente a la nuca, por encima y por detrás de la cara
    ([(0.004, -0.080, 0.838), (0.040, -0.058, 0.846), (0.086, -0.018, 0.832), (0.130, 0.018, 0.794), (0.164, 0.056, 0.750), (0.178, 0.095, 0.708)], 0.022),
    ([(0.030, -0.088, 0.832), (0.076, -0.062, 0.826), (0.120, -0.026, 0.796), (0.156, 0.010, 0.750), (0.180, 0.058, 0.702), (0.172, 0.100, 0.668)], 0.021),
    ([(0.110, -0.070, 0.785), (0.150, -0.025, 0.752), (0.178, 0.030, 0.702), (0.178, 0.080, 0.655), (0.150, 0.118, 0.632)], 0.024),
    ([(0.160, -0.015, 0.728), (0.182, 0.030, 0.672), (0.178, 0.072, 0.622), (0.142, 0.114, 0.596)], 0.024),
    ([(0.176, 0.020, 0.655), (0.176, 0.050, 0.612), (0.150, 0.088, 0.580), (0.105, 0.114, 0.574)], 0.022),
    ([(0.150, 0.105, 0.790), (0.132, 0.130, 0.760), (0.095, 0.150, 0.735)], 0.028),    # por detrás, hacia los moños
    ([(0.176, 0.075, 0.745), (0.155, 0.112, 0.725), (0.110, 0.140, 0.705), (0.06, 0.150, 0.69)], 0.027),
    ([(0.180, 0.085, 0.690), (0.152, 0.118, 0.672), (0.105, 0.142, 0.655), (0.05, 0.150, 0.645)], 0.025),
    ([(0.172, 0.088, 0.640), (0.142, 0.118, 0.622), (0.095, 0.138, 0.610), (0.04, 0.142, 0.605)], 0.024),
    ([(0.145, 0.095, 0.590), (0.112, 0.115, 0.580), (0.06, 0.126, 0.578)], 0.020),
]
c.unir(elipsoide((0, 0.030, 0.708), (0.176, 0.130, 0.134)), 0.001)
for pts, r in MECHAS:
    for s in (1, -1):
        k = len(pts) - 1
        Q = [sobre_craneo((x * s, y, z), -0.006 + 0.007 * suave(0, 0.3, i / k)) for i, (x, y, z) in enumerate(pts)]
        m_ = Q[len(Q) // 2][1]
        c.unir(tubo_campo([q for q, _ in Q], [r * (0.22 + 0.78 * suave(0, 0.4, i / k)) * (1 - 0.25 * suave(0.7, 1, i / k)) for i in range(k + 1)], 4, aplana=(m_, 0.50)), 0.0025)
pelo = c.malla(pj, "Pelo", "Pelo", ["Head"], 3250, simetria=True)
sup_p = Superficie(pj, pelo)


def mono(nombre, centro, radios, polo, n, giro, tris, fase=0.0):
    """Moño: bola con surcos en espiral desde su polo, más una línea pintada en cada surco."""
    centro = Vector(centro)
    P = Vector(polo).normalized()
    U = P.cross(Vector((0, 0, 1))).normalized()
    V = P.cross(U)
    R = max(radios)
    cm = Campo((centro - Vector((R + 0.02,) * 3), centro + Vector((R + 0.02,) * 3)), 0.0033)
    cm.unir(elipsoide(centro, radios), 0.001)

    def talla(X, Y, Z):
        x, y, z = X - centro.x, Y - centro.y, Z - centro.z
        h = np.sqrt(x * x + y * y + z * z) + 1e-6
        a = np.arccos(np.clip((x * P.x + y * P.y + z * P.z) / h, -1, 1))
        f = np.arctan2(x * V.x + y * V.y + z * V.z, x * U.x + y * U.y + z * U.z)
        t = (f / (2 * math.pi) * n + giro * a + fase)
        d = np.abs(t - np.round(t)) * 2 * math.pi / n * np.sin(a) * h                # distancia al surco, en metros
        w = np.clip(np.sin(a) * 1.6, 0.0, 1.0)
        return 0.0085 * np.exp(-(d / 0.0065) ** 2) * w - 0.003 * w
    cm.tallar(talla)
    parte = cm.malla(pj, nombre, "Pelo", ["Head"], tris)
    sup = Superficie(pj, parte)
    for k in range(n):
        pts, nrm = [], []
        for j in range(11):
            a = math.radians(16 + 12.5 * j)
            f = 2 * math.pi * (k - giro * a - fase) / n
            d = P * math.cos(a) + (U * math.cos(f) + V * math.sin(f)) * math.sin(a)
            q, n_ = sup.rayo(centro + d * 0.3, -d)
            pts.append(q)
            nrm.append(n_)
        surco(pj, f"{nombre}L{k}", pts, nrm, [0.0026 * math.sin(math.pi * (j + 0.3) / 10.6) ** 0.5 for j in range(11)], "PeloSombra", ["Head"], 0.0018)
    return parte


mono("MonoAlto", (0, 0.118, 0.788), (0.110, 0.080, 0.083), (-0.14, 0.55, -0.80), 12, 0.30, 1100)
mono("MonoBajo", (0, 0.172, 0.654), (0.094, 0.080, 0.083), (-0.36, 0.42, 0.80), 11, -0.32, 1000)

# Líneas pintadas del peinado.
for i, pts in enumerate(([(0.030, -0.098, 0.826), (0.075, -0.065, 0.826), (0.120, -0.018, 0.798), (0.160, 0.035, 0.748), (0.180, 0.080, 0.706)],
                         [(0.085, -0.085, 0.800), (0.135, -0.040, 0.772), (0.168, 0.015, 0.728), (0.182, 0.065, 0.680), (0.170, 0.10, 0.648)],
                         [(0.140, -0.040, 0.755), (0.180, 0.025, 0.690), (0.182, 0.070, 0.640), (0.160, 0.105, 0.612)],
                         [(0.176, 0.010, 0.690), (0.182, 0.050, 0.635), (0.160, 0.090, 0.592)],
                         [(0.170, 0.095, 0.715), (0.130, 0.130, 0.695), (0.09, 0.150, 0.680)],
                         [(0.168, 0.100, 0.658), (0.125, 0.130, 0.640), (0.09, 0.142, 0.632)],
                         [(0.150, 0.105, 0.612), (0.110, 0.125, 0.598), (0.07, 0.135, 0.592)])):
    for s in (1, -1):
        trazo_sobre(pj, f"Linea{i}{s}", sup_p, [(x * s, y, z) for x, y, z in pts], 0.0024, "PeloSombra", ["Head"], C0, pasos=5, alza=0.0020)

for s, l in ((1, "L"), (-1, "R")):
    A, B, T = (Vector((q.x * s, q.y, q.z)) for q in OREJA)
    o = oreja_gato(pj, f"Oreja{l}", A, B, T, "Pelo", "Oreja", [f"Oreja.{l}", "Head"], hondo=0.17, espalda=0.20, curva_a=0.002, curva_b=0.024, canto=0.11, raiz=0.26, punta=0.15, recoge=0.80)
    for k_, (b_, p_, w) in enumerate((((0.066, -0.004, 0.818), (0.118, 0.034, 0.842), 0.030), ((0.085, 0.000, 0.806), (0.124, 0.034, 0.816), 0.024))):
        petalo(pj, f"Pelillo{l}{k_}", (b_[0] * s, b_[1], b_[2]), (p_[0] * s, p_[1], p_[2]), o.normal, w, 0.014, "Pelo", [f"Oreja.{l}", "Head"], raiz=0.7, seg=6, pasos=1)

# ---------------------------------------------------------------- vestido: cuerpo y falda de dos volantes


def pliegues(n, amp, z0, z1, f0=0.0):
    """Ondas del vuelo: crecen de z1 (arriba) a z0 (abajo)."""
    def f(th, z):
        t = math.radians(th)
        a = amp * suave(z1, z0, z)
        return 1.0 + a * (math.sin(n * t + f0) + 0.45 * math.sin((n + 4) * t + 1.3 + f0))
    return f


BAJO = [(0.036, 0, 0.004, 0.190, 0.160), (0.042, 0, 0.004, 0.1945, 0.1645), (0.090, 0, 0.004, 0.184, 0.156), (0.150, 0, 0.004, 0.168, 0.142)]
pj.loft("FaldaBaja", [(0.080, 0, 0.004, 0.11, 0.09), (0.045, 0, 0.004, 0.170, 0.145)] + BAJO, "Falda", ["Hips", "LeftUpLeg", "RightUpLeg"], seg=52, pasos=1,
        forma=pliegues(11, 0.045, 0.04, 0.17))
ALTO = [(0.134, 0, 0.004, 0.187, 0.159), (0.140, 0, 0.004, 0.1915, 0.1635), (0.165, 0, 0.004, 0.185, 0.157), (0.210, 0, 0.003, 0.172, 0.146), (0.260, 0, 0.002, 0.158, 0.134),
        (0.320, 0, 0, 0.140, 0.120), (0.380, 0, 0, 0.126, 0.108)]
fal = pliegues(9, 0.050, 0.135, 0.33, 0.6)
falda = pj.loft("FaldaAlta", [(0.170, 0, 0.004, 0.15, 0.125), (0.140, 0, 0.004, 0.182, 0.152)] + ALTO, "Falda", ["Hips", "Spine"], seg=56, pasos=1, forma=fal)
pj.loft("Cuerpo", [(0.36, 0, 0, 0.122, 0.104), (0.42, 0, 0, 0.116, 0.100), (0.48, 0, 0, 0.100, 0.088), (0.54, 0, 0, 0.070, 0.066)], "Falda", ["Spine", "Spine1"], seg=20, pasos=1)
pj.tubo("Garganta", [(0, 0.0, 0.50), (0, -0.004, 0.60)], [0.078, 0.070], "Pelaje", ["Neck", "Spine1"], seg=16, pasos=1)


def punto_falda(th, z, fuera=0.0):
    rx = (interpolar([(q[0], q[3]) for q in ALTO], z)) * fal(th, z) + fuera
    ry = (interpolar([(q[0], q[4]) for q in ALTO], z)) * fal(th, z) + fuera
    t = math.radians(th)
    return Vector((rx * math.sin(t), 0.003 - ry * math.cos(t), z)), Vector((math.sin(t) / rx, -math.cos(t) / ry, 0.12)).normalized()


# Delantal claro, con vuelo, por encima de la falda.
Z_DEL = [0.108, 0.114, 0.150, 0.200, 0.260, 0.320, 0.375]
del_ = pj.loft("Delantal", [(z, 0, 0.003, interpolar([(q[0], q[3]) for q in ALTO], max(z, 0.138)) + 0.014 + 0.012 * suave(0.2, 0.11, z),
                             interpolar([(q[0], q[4]) for q in ALTO], max(z, 0.138)) + 0.014 + 0.012 * suave(0.2, 0.11, z)) for z in Z_DEL], "Delantal", ["Hips", "Spine"], seg=26, pasos=1,
               arco=lambda z: (2.0 + 12 * suave(0.11, 0.36, z) - 4 * suave(0.2, 0.11, z), 33.0 + 2 * suave(0.2, 0.36, z) + 3 * suave(0.2, 0.11, z)),
               forma=lambda th, z: 1.0 + 0.030 * suave(0.36, 0.12, z) * math.sin(math.radians(th * 36)))
pj.engrosar(del_, 0.006)

# ---------------------------------------------------------------- chal

RX = [(0.24, 0.246), (0.29, 0.232), (0.34, 0.214), (0.387, 0.205), (0.43, 0.191), (0.468, 0.168), (0.50, 0.140), (0.527, 0.118), (0.56, 0.100)]
RY = [(0.24, 0.222), (0.29, 0.206), (0.34, 0.186), (0.387, 0.168), (0.43, 0.152), (0.468, 0.136), (0.50, 0.122), (0.527, 0.112), (0.56, 0.098)]
HEM = [(0, 0.452), (7, 0.440), (15, 0.416), (30, 0.394), (55, 0.380), (85, 0.372), (115, 0.362), (140, 0.348), (160, 0.322), (174, 0.300), (180, 0.296)]


def hem(th):
    t = (th + 180) % 360 - 180                                                   # sobre su brazo derecho, doblado, el borde sube
    return interpolar(HEM, abs(t)) + (0.026 * campana(t, -42, 26))


def chal_p(th, z, fuera=0.0):
    t = math.radians(th)
    onda = 1.0 + 0.022 * suave(0.46, 0.34, z) * math.sin(9 * t + 0.4)
    rx, ry = interpolar(RX, z) * onda + fuera, interpolar(RY, z) * onda + fuera
    lado = suave(0.2, 0.9, -math.sin(t))                                        # su brazo derecho, levantado, empuja el chal hacia delante
    return Vector((rx * math.sin(t), -ry * math.cos(t) - 0.012 * lado * suave(0.46, 0.39, z), z))


TH, FILAS = 56, 8
bm = pj.bm
filas = []
for j in range(FILAS):
    s_ = j / (FILAS - 1)
    fila = []
    for k in range(TH):
        th = 360.0 * k / TH - 180
        z1 = hem(th)
        z0 = 0.548 - 0.040 * max(0.0, math.cos(math.radians(th))) ** 2
        fila.append(bm.verts.new(chal_p(th, z0 + (z1 - z0) * s_)))
    filas.append(fila)
caras = [bm.faces.new((filas[j][k], filas[j + 1][k], filas[j + 1][(k + 1) % TH], filas[j][(k + 1) % TH])) for j in range(FILAS - 1) for k in range(TH)]
for f in caras:
    f.normal_update()
if sum(f.normal.dot(Vector((f.calc_center_median().x, f.calc_center_median().y, 0))) for f in caras) < 0:
    bmesh.ops.reverse_faces(bm, faces=caras)
CH = ["Spine1", "Spine", "Neck", "LeftArm", "RightArm"]
chal = pj._parte("Chal", CH)
pj._cerrar(chal, [v for f in filas for v in f], caras, "Chal", recalcular=False)
pj.engrosar(chal, 0.008)
sup_ch = Superficie(pj, chal)
EJE_CH = Vector((0, 0, 0.42))


def en_chal(th, sube):
    """Punto de la tela a `sube` metros por encima del borde."""
    return chal_p(th, hem(th) + sube, 0.001)


# Cuello vuelto: dos roscas de tela que bajan en pico hasta la campanilla.
def rosca(nombre, zb, zf, rx, ry, r, cy=0.0, mat="Chal"):
    pts, rs = [], []
    for k in range(24):
        t = 2 * math.pi * k / 24
        d = max(0.0, math.cos(t))
        z = zb + (zf - zb) * d ** 1.4 + 0.004 * math.sin(3 * t)
        pts.append(Vector((rx * math.sin(t) * (1 - 0.10 * d), cy - ry * math.cos(t), z)))
        rs.append((r * (1 - 0.30 * d ** 3), r * (0.85 - 0.25 * d ** 3)))
    pj.tubo(nombre, pts, rs, mat, ["Spine1", "Neck"], seg=8, pasos=1, cerrado=True, ancho=(0, 0, 1))


rosca("Rosca1", 0.552, 0.512, 0.103, 0.100, 0.025, 0.004)
rosca("Rosca2", 0.518, 0.474, 0.126, 0.122, 0.021, 0.004)
trazos_ch = []
# Bordado: tallo y hojas a cada lado, del pico de atrás al borde de delante; cordón y filete del borde.
for s in (1, -1):
    tallo = [en_chal(s * th, 0.050 + 0.004 * math.sin(th * 0.35)) for th in range(180, 18, -6)]
    trazo_sobre(pj, f"Tallo{s}", sup_ch, tallo, 0.0050, "Bordado", CH, EJE_CH, pasos=1)
    for i, th in enumerate(range(172, 20, -14)):
        a, b = en_chal(s * th, 0.050), en_chal(s * (th - 4), 0.050)
        d = (b - a).normalized()
        arriba = (en_chal(s * th, 0.075) - a).normalized()
        for k_, (sg, l_) in enumerate(((1, 0.038), (-1, 0.028))):
            p_ = a + d * (0.0 if sg > 0 else 0.014)
            hoja_bordada(pj, f"Hoja{s}{i}{k_}", sup_ch, p_ + arriba * sg * 0.003, d * 0.55 + arriba * sg, l_, 0.0215, "Bordado", CH, EJE_CH)
    for i, th in enumerate(range(165, 20, -14)):                                  # zarcillos finos entre hoja y hoja
        a = en_chal(s * th, 0.052)
        arriba = (en_chal(s * th, 0.075) - a).normalized()
        d = (en_chal(s * (th - 4), 0.052) - a).normalized()
        trazo_sobre(pj, f"Zarcillo{s}{i}", sup_ch, [a, a + arriba * 0.016 + d * 0.004, a + arriba * 0.024 + d * 0.012], 0.0026, "Bordado", CH, EJE_CH, pasos=2, puntas=(1.0, 0.0))
ths = [360.0 * k / 72 - 180 for k in range(72)]
pj.tubo("Cordon", [chal_p(th, hem(th) + 0.001, -0.002) for th in (360.0 * k / 54 - 180 for k in range(54))], [0.0062] * 54, "Cordon", CH, seg=4, pasos=1, cerrado=True)
for h_, w_ in ((0.0135, 0.0030),):
    pts = [sup_ch.cerca(en_chal(th, h_), EJE_CH) for th in ths + ths[:1]]
    surco(pj, "Filete", [q for q, _ in pts], [n for _, n in pts], [w_] * len(pts), "Bordado", CH)
for k in range(31):
    th = -174 + 348 * k / 30
    if abs(th) < 14:
        continue
    q = chal_p(th, hem(th) - 0.004, -0.001)
    fuera = Vector((q.x, q.y, 0)).normalized()
    borla(pj, f"Borla{k}", q, Vector((0, 0, -1)) + fuera * 0.12, 0.060, 0.0125, "Borla", CH, seg=6)
# Trama de la tela: arabescos tono sobre tono.
for k in range(64):
    th = -176 + 352 * (k + 0.5 * random.random()) / 64
    sube = random.choice((0.082, 0.102, 0.122, 0.142, 0.016 + 0.015))
    if abs(th) < 20 or hem(th) + sube > 0.505:
        sube = 0.085 + 0.02 * random.random()
    a = en_chal(th, sube)
    g = random.uniform(0, 6.28)
    ex, ez = (en_chal(th + 3, sube) - a).normalized(), (en_chal(th, sube + 0.01) - a).normalized()
    u, v = ex * math.cos(g) + ez * math.sin(g), ez * math.cos(g) - ex * math.sin(g)
    trazo_sobre(pj, f"Trama{k}", sup_ch, [a - u * 0.013, a - u * 0.006 + v * 0.005, a + u * 0.004 + v * 0.001, a + u * 0.012 + v * 0.006], 0.0026, "ChalTrama", CH, EJE_CH, pasos=3, alza=0.0008)

# Campanilla del broche.
CB = Vector((0.006, -0.140, 0.500))
pj.tubo("AnillaB", [CB + Vector((0.008 * math.cos(2 * math.pi * k / 10), -0.004, 0.008 * math.sin(2 * math.pi * k / 10))) for k in range(10)], [0.0026] * 10, "Laton", ["Spine1"], seg=5, pasos=1,
        cerrado=True)
pj.tubo("Campana", [CB + Vector((0, -0.010, z)) for z in (-0.006, -0.012, -0.018, -0.028, -0.040, -0.050, -0.056, -0.060)], [0.006, 0.012, 0.0175, 0.0200, 0.0220, 0.0260, 0.0290, 0.0265], "Laton",
        ["Spine1"], seg=18, pasos=1, tapas=("plana", "plana"))
pj.tubo("CampanaAro", [CB + Vector((0, -0.010, z)) for z in (-0.0455, -0.0475, -0.0495)], [0.0245, 0.0265, 0.0268], "LatonOscuro", ["Spine1"], seg=18, pasos=1, tapas=("plana", "plana"))
pj.forma("Badajo", CB + Vector((0, -0.010, -0.063)), (0.0085, 0.0085, 0.0085), "LatonOscuro", ["Spine1"], seg=10, anillos=6)

# ---------------------------------------------------------------- mangas, manos, pies y cola


def manga(lado, pts, rs, huesos):
    parte = pj.tubo(f"Manga{lado}", pts, rs, "Manga", huesos, seg=16, pasos=3, tapas=("redonda", "plana"), ancho=(0, 0, 1) if lado == "Right" else None)
    P = [Vector(p) for p in pts]
    eje = (P[-1] - P[-2]).normalized()
    ra = rs[-1] if isinstance(rs[-1], tuple) else (rs[-1], rs[-1])
    r = max(ra)
    pj.tubo(f"Puno{lado}", [P[-1] - eje * 0.030, P[-1] - eje * 0.027, P[-1] - eje * 0.002, P[-1] + eje * 0.004, P[-1] + eje * 0.002], [(ra[0] * q, ra[1] * q) for q in (1.00, 1.10, 1.16, 1.12, 0.86)],
            "Manga", huesos, seg=18, pasos=1, tapas=("plana", "plana"), ancho=(0, 0, 1) if lado == "Right" else None)
    sup = Superficie(pj, pj.partes[-1])
    x = eje.orthogonal().normalized()
    y = eje.cross(x)
    for i in range(12):                                                            # bordado del puño
        a = 2 * math.pi * i / 12
        d, d2 = x * math.cos(a) + y * math.sin(a), x * math.cos(a + 0.35) + y * math.sin(a + 0.35)
        c_ = P[-1] - eje * 0.014
        trazo_sobre(pj, f"PunoT{lado}{i}", sup, [c_ + d * r * 1.2 - eje * 0.009, c_ + d2 * r * 1.2, c_ + d * r * 1.2 + eje * 0.009], 0.0028, "MangaTrama", huesos, P[-1] - eje * 0.014, pasos=2, alza=0.0008)
    return parte


manga("Left", [(0.100, 0.0, 0.462), (0.146, -0.006, 0.395), (0.168, -0.012, 0.325), (0.177, -0.017, 0.276)], [0.040, 0.043, 0.044, 0.043], ["LeftArm", "LeftForeArm", "Spine1"])
manga("Right", [(-0.100, 0.0, 0.462), (-0.148, -0.036, 0.386), (-0.152, -0.078, 0.350), (-0.110, -0.128, 0.350)], [0.038, 0.043, (0.054, 0.048), (0.060, 0.048)], ["RightArm", "RightForeArm", "Spine1"])
c = Campo(((0.12, -0.09, 0.165), (0.24, 0.06, 0.30)), 0.0026)
c.unir(tubo_campo([(0.177, -0.017, 0.278), (0.180, -0.019, 0.240)], [0.027, 0.031]), 0.01)
c.unir(elipsoide((0.180, -0.019, 0.236), (0.033, 0.029, 0.030)), 0.010)
for x, y, z, r in ((0.160, -0.030, 0.212, 0.0145), (0.180, -0.033, 0.204, 0.0155), (0.199, -0.028, 0.212, 0.0145)):
    c.unir(tubo_campo([(0.181 + (x - 0.181) * 0.7, -0.018, 0.236), (x, y, z)], [r, r], 2), 0.0030)
c.unir(tubo_campo([(0.168, -0.038, 0.250), (0.154, -0.046, 0.232)], [0.0130, 0.0125], 2), 0.005)
c.malla(pj, "ManoLeft", "Pelo", ["LeftHand"], 520)
# Mano derecha, cerrada sobre el puño del bastón.
c = Campo(((-0.15, -0.26, 0.31), (0.0, -0.085, 0.42)), 0.0026)
c.unir(tubo_campo([(-0.104, -0.122, 0.380), (-0.076, -0.158, 0.374)], [0.028, 0.031]), 0.01)
c.unir(elipsoide((-0.060, -0.178, 0.370), (0.036, 0.034, 0.028)), 0.012)
for x, y, z, r in ((-0.082, -0.204, 0.352, 0.0150), (-0.057, -0.212, 0.350, 0.0160), (-0.032, -0.200, 0.354, 0.0150)):
    c.unir(tubo_campo([(x * 0.85 - 0.008, -0.188, 0.372), (x, y - 0.004, z + 0.008), (x, y + 0.004, z - 0.008)], [r, r, r * 0.95], 3), 0.0035)
c.unir(tubo_campo([(-0.084, -0.172, 0.362), (-0.090, -0.184, 0.344)], [0.0135, 0.0130], 2), 0.005)
c.malla(pj, "ManoRight", "Pelo", ["RightHand"], 560)
for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    pie_con_dedos(pj, f"Pie{lado}", (s * 0.0545, -0.006, 0.020), (0.0460, 0.088, 0.085, 0.036), "Pelo", [f"{lado}Foot", f"{lado}ToeBase"], fuera=(s, 0, 0), giro=4.0, surcos=(0.36, -0.36),
                  hondo=0.010, medio=0.05, seg=18)
    sup_pie = Superficie(pj, pj.partes[-1])
    for k_, dx in enumerate((-0.0155, 0.0155)):                                   # rayas de los dedos
        trazo_sobre(pj, f"Dedo{lado}{k_}", sup_pie, [(s * 0.0545 + dx, -0.094, 0.010), (s * 0.0545 + dx, -0.092, 0.026), (s * 0.0545 + dx * 0.9, -0.074, 0.044)], 0.0034, "PeloSombra",
                    [f"{lado}Foot", f"{lado}ToeBase"], (s * 0.0545, -0.02, 0.01), pasos=2, alza=0.0016, puntas=(1.0, 0.0))
    pj.tubo(f"Pierna{lado}", [(s * 0.055, 0.006, 0.125), (s * 0.055, 0.004, 0.035)], [0.042, 0.040], "Pelo", [f"{lado}UpLeg", f"{lado}Leg", f"{lado}Foot"], seg=12, pasos=2)
cola_h = ["Tail1", "Tail2", "Tail3"]
c = Campo(((-0.34, 0.05, 0.0), (0.08, 0.36, 0.28)), 0.0042)
COLA = [(0.0, 0.130, 0.120), (-0.050, 0.185, 0.084), (-0.110, 0.198, 0.080), (-0.166, 0.186, 0.098), (-0.200, 0.168, 0.142), (-0.202, 0.156, 0.184)]
c.unir(tubo_campo(COLA, [0.036, 0.050, 0.062, 0.070, 0.060, 0.030], 4), 0.001)
for k in range(10):                                                               # mechones que cierran la silueta de la cola
    a = 2 * math.pi * k / 10
    o_ = Vector((-0.184, 0.178, 0.112)) + Vector((0.054 * math.cos(a), 0.050 * math.sin(a), 0.008))
    c.unir(tubo_campo([(-0.150, 0.190, 0.092), o_, o_ + Vector((-0.012 - 0.012 * math.cos(a), -0.012, 0.052))], [0.030, 0.024, 0.003], 3), 0.005)
c.suelo(0.006, 0.006)
c.malla(pj, "Cola", "Pelo", cola_h, 950)

# Pliegues pintados: sombras que suben del bajo por los valles de la tela.
partes_ = {q.nombre: q for q in pj.partes}
for nombre, zs_, n_, tabla in (("FaldaAlta", (0.142, 0.19, 0.25, 0.30), 17, ALTO), ("FaldaBaja", (0.044, 0.07, 0.10, 0.13), 19, BAJO)):
    sup_ = Superficie(pj, partes_[nombre])
    for k in range(n_):
        th = 360 * k / n_ + 6 * math.sin(5 * k)
        t = math.radians(th)
        pts = []
        for z in zs_[:4 if k % 2 else 3]:
            d = Vector((math.sin(t + 0.25 * (z - zs_[0])), -math.cos(t + 0.25 * (z - zs_[0])), 0))
            q_, nq = sup_.rayo(Vector((0, 0, z)) + d * 0.5, -d)
            pts.append((q_, nq))
        surco(pj, f"Pliegue{nombre}{k}", [q for q, _ in pts], [n for _, n in pts], [0.0060, 0.0048, 0.0030, 0.0][:len(pts) - 1] + [0.0], "FaldaOscura", ["Hips", "Spine"] if nombre == "FaldaAlta" else ["Hips", "LeftUpLeg", "RightUpLeg"], 0.0012)

# Trama de la falda y el delantal.
sup_f = Superficie(pj, falda)
for k in range(60):
    th = 360 * (k + 0.6 * random.random()) / 60 - 180
    z = random.choice((0.158, 0.185, 0.212, 0.240, 0.268, 0.300))
    if -4 < th < 38 and z < 0.36:
        continue
    a, n_ = punto_falda(th, z, 0.001)
    g = random.uniform(0, 6.28)
    ex = n_.cross(Vector((0, 0, 1))).normalized()
    ez = ex.cross(n_)
    u, v = ex * math.cos(g) + ez * math.sin(g), ez * math.cos(g) - ex * math.sin(g)
    trazo_sobre(pj, f"TramaF{k}", sup_f, [a - u * 0.014, a - u * 0.006 + v * 0.006, a + u * 0.005 + v * 0.001, a + u * 0.014 + v * 0.007], 0.0028, "FaldaTrama", ["Hips", "Spine"], Vector((0, 0, z)), pasos=3,
                alza=0.0008)
sup_d = Superficie(pj, del_)
for i, z in enumerate((0.135, 0.165, 0.195, 0.225, 0.255, 0.285)):
    for j, th in enumerate((9, 16, 23, 29)):
        a, n_ = punto_falda(th + (3 if i % 2 else 0), z, 0.016)
        ex = n_.cross(Vector((0, 0, 1))).normalized()
        trazo_sobre(pj, f"TramaD{i}{j}", sup_d, [a - ex * 0.008 + Vector((0, 0, -0.008)), a + Vector((0, 0, 0.007)), a + ex * 0.008 + Vector((0, 0, -0.008))], 0.0026, "DelantalTrama", ["Hips", "Spine"],
                    Vector((0, 0, z)), pasos=2, alza=0.0010)

# ---------------------------------------------------------------- montaje, bastón y clips

rig, malla = pj.construir()
islas_rigidas(malla, "Borla", "Chal")


def objeto_aparte(constructor, nombre, hueso):
    """Malla rígida con materiales propios, hija de un hueso sin moverla de donde se modeló (como el mazo de Brumo)."""
    bm_ = constructor.bm
    usados = sorted({f.material_index for f in bm_.faces})
    claves = list(constructor.materiales)
    nuevo = {old: k for k, old in enumerate(usados)}
    for f in bm_.faces:
        f.material_index = nuevo[f.material_index]
    mesh = bpy.data.meshes.new(nombre)
    bm_.to_mesh(mesh)
    bm_.free()
    for old in usados:
        m = bpy.data.materials.get(claves[old])
        if m is None:
            m = bpy.data.materials.new(claves[old])
            m.use_nodes = True
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*constructor.materiales[claves[old]][0], 1)
            m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
            m.diffuse_color = (*constructor.materiales[claves[old]][0], 1)
        mesh.materials.append(m)
    ob = bpy.data.objects.new(nombre, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.parent_type, ob.parent_bone = rig, "BONE", hueso
    bpy.context.view_layer.update()
    ob.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    print(f"[personaje] {nombre}: {sum(len(p.vertices) - 2 for p in mesh.polygons)} triángulos, hijo del hueso {hueso}")
    return ob


pb = Personaje("Nara_Baston", HUESOS, MATERIALES)
BX, BY = -0.080, -0.183
pb.tubo("Vara", [(BX, BY, z) for z in (0.010, 0.06, 0.12, 0.18, 0.24)] + [(BX + 0.001, BY, 0.30), (BX + 0.005, BY - 0.001, 0.334), (BX + 0.024, BY - 0.005, 0.351), (BX + 0.050, BY - 0.011, 0.344),
        (BX + 0.065, BY - 0.015, 0.318), (BX + 0.064, BY - 0.015, 0.300)], [0.0125, 0.0135, 0.0126, 0.0138, 0.0128, 0.0140, 0.0150, 0.0156, 0.0152, 0.0146, 0.0135], "Baston", ["RightHand"], seg=10,
        pasos=2)
pb.tubo("Contera", [(BX, BY, 0.0), (BX, BY, 0.004), (BX, BY, 0.020), (BX, BY, 0.024)], [0.0165, 0.0190, 0.0170, 0.0130], "BastonOscuro", ["RightHand"], seg=12, pasos=1, tapas=("plana", "plana"))
baston = objeto_aparte(pb, "Nara_Baston", "RightHand")


def con_baston(construye, k=0.15):
    """El brazo del bastón se mueve poco en los clips."""
    original = base.accion

    def nueva(rig_, nombre, largo, claves, ciclo):
        out = {f: {h: ({e_: g * k for e_, g in v.items()} if h in ("RightArm", "RightForeArm", "RightHand", "RightShoulder") else v) for h, v in pose.items()} for f, pose in claves.items()}
        return original(rig_, nombre, largo, out, ciclo)
    base.accion = nueva
    try:
        return construye()
    finally:
        base.accion = original


CLIPS = con_baston(lambda: {
    "Reposo": clip_reposo(rig, largo=80, respiro=2.0, cola=7.0, oreja=-12.0, brazos=3.0),
    "Hablar": clip_hablar(rig, largo=56, lado="Left", brazo=0.7),
    "Senalar": clip_senalar(rig, largo=48, lado="Left", alto=46.0, delante=28.0),
    "Caminar": con_baston(lambda: clip_caminar(rig, largo=24, muslo=14.0, brazo=14.0, rebote=0.008, cola=6.0), 1.0),
})
reposo_rig(rig)


def exportar_con(ruta):
    """FBX de la base con el bastón: se exporta seleccionando también el objeto aparte."""
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    reposo_rig(rig)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in (rig, malla, baston):
        ob.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(filepath=ruta, use_selection=True, object_types={"ARMATURE", "MESH"}, mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z",
                             axis_up="Y", bake_space_transform=True, add_leaf_bones=False, use_armature_deform_only=True, bake_anim=True, bake_anim_use_all_actions=True,
                             bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0)


HOJA = {"alto": 1024, "ancho": 1160, "px_por_m": PX, "suelo": SUELO, "centros": {"frente": 213, "tresc": 583, "espalda": 950}, "giros": {"tresc": -90.0}, "fondo": (213, 204, 201)}
estudio = Estudio(luz=2.3, fondo=(213, 204, 201))
bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.78
bpy.context.scene.eevee.taa_render_samples = 48
estudio.vista("//nara.png", 512, 1024, PX, suelo_px=SUELO, giro=0, renderizar=False)
guardar_y_exportar(rig, malla, BLEND, [])
exportar_con(os.path.abspath(FBX))

if QUE in ("todo", "hoja"):
    laminas(estudio, rig, "Nara", HOJA_PNG, HOJA, [
        ("cara", 60, 285, 300, 265), ("perfil", 400, 280, 330, 265), ("nuca", 800, 285, 300, 260), ("cuerpo", 20, 530, 345, 395), ("cuerpo_perfil", 395, 530, 330, 395),
        ("espalda", 795, 530, 340, 395), ("mano", 140, 640, 90, 90), ("pies", 140, 880, 170, 45)], REVISION, elevacion={"frente": ELEV, "espalda": ELEV})
if QUE == "todo":
    hoja_de_poses(estudio, rig, [(CLIPS["Reposo"], 36), (CLIPS["Hablar"], 9), (CLIPS["Hablar"], 28), (CLIPS["Senalar"], 18), (CLIPS["Caminar"], 0), (CLIPS["Caminar"], 6)],
                  os.path.join(REVISION, "poses.jpg"), px_por_m=460, columnas=3)
comprobar_fbx(os.path.abspath(FBX))
for o in bpy.data.objects:
    if o.parent is not None:
        print(f"[fbx] {o.name}: hijo de {o.parent.name} ({o.parent_type} {o.parent_bone})")
