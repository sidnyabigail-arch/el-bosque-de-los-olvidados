"""Lira, la bibliotecaria (El bosque de los olvidados): polilla chibi de 0,90 m hasta lo alto del cráneo.

Hoja: Art/Personajes/conceptos/lira-v1.png. Base: personaje_base.py; ayudas: personaje_escultura.py.

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_lira.py -- \
        Art/Personajes/lira/lira_v1.blend Art/Personajes/fbx/Lira.fbx Art/Personajes/lira/revision [todo|hoja|nada]

Medidas (hoja → metros): cráneo en la fila 384 y suelo en la 784 → 444 px/m; eje en la columna 217 de frente, 578 de
perfil (perfil estricto, mirando a la derecha: giro −90) y 950 de espaldas. Cabeza de 0,61 × 0,58 × 0,51 m centrada a
z 0,644, más los mechones de los lados (±0,42 m). Antenas: la curva del raquis está medida de frente y de perfil y los dos
peines de barbas salen en un plano girado (fuera-atrás y dentro-delante). Cuello de pelusa de 14 bolas a z 0,345; túnica
hasta z 0,052; delantal verde; alas en hoja a la espalda.
La hoja no es un plano: de frente las alas llegan a ±0,355 m y de espaldas a ±0,268: se hacen a ±0,31. Los brillos de los
ojos van los dos a la izquierda de la imagen, como en la hoja.
Huesos extra: Antena.L/R, AntenaPunta.L/R y Ala.L/R.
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
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/lira/lira_v1.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Lira.fbx")
REVISION = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/lira/revision")
QUE = args[3] if len(args) > 3 else "todo"
HOJA_PNG = os.path.join(RAIZ, "Art/Personajes/conceptos/lira-v1.png")
PX, SUELO, EJE, ELEV = 444.0, 782, 217.5, 5.0

escena_vacia()


def fx(col):
    return (col - EJE) / PX


def fz(fila):
    return (SUELO - fila) / PX


def cara(x, y):
    """Punto (u, v) en metros del recorte ×3 de la cara (origen 70, 380 en la hoja). La hoja mira desde unos 5° de altura:
    lo que está delante se dibuja más abajo."""
    u = fx(70 + x / 3)
    y_ = -0.288 * math.sqrt(max(0.06, 1.0 - (u / 0.306) ** 2))
    return u, fz(380 + y / 3) / math.cos(math.radians(ELEV)) - y_ * math.tan(math.radians(ELEV))


MATERIALES = {
    "Pelaje": color("#f0c8a0"), "PelajeCara": color("#f6d2ad"), "PelajeClaro": color("#fee2c5"), "Mecha": color("#ebc299"), "Mechon": color("#f8d4b0"),
    "Cuello": color("#f9d7b3"), "Piel": color("#f8d7b6"),
    "Raquis": color("#a2602f"), "Pluma": color("#e3a978"), "PlumaSombra": color("#b87646"),
    "Ojos": color("#fbe0c4"), "Iris": color("#341604"), "IrisClaro": color("#5c2b0c"), "Pupila": color("#200c02"),
    "Brillo": (color("#fff2e0"), 0.5), "Pestanas": color("#221004"), "Ceja": color("#d1946a"), "Nariz": color("#80502f"),
    "Boca": color("#a9713f"),
    "Tunica": color("#8c4645"), "TunicaOscura": color("#73393a"), "Delantal": color("#93833c"), "DelantalOscuro": color("#776a30"),
    "Laton": color("#d9a544"), "Ficha": color("#f6d8b6"), "FichaNaranja": color("#e2a45a"),
    "Pies": color("#875233"), "PiesSombra": color("#54301c"),
    "Ala": color("#ae6a3e"), "AlaDentro": color("#c58551"), "AlaBorde": color("#cf8f5a"), "AlaBanda": color("#eec095"),
    "OceloAro": color("#f2c67e"), "OceloCentro": color("#8a502f"),
}

# ---------------------------------------------------------------- esqueleto

RAQUIS = [(0.064, -0.050, 0.862), (0.078, 0.000, 0.960), (0.092, 0.022, 1.040), (0.114, 0.026, 1.113), (0.158, 0.010, 1.205),
          (0.224, -0.036, 1.262), (0.292, -0.090, 1.284), (0.358, -0.145, 1.264), (0.404, -0.190, 1.212), (0.417, -0.215, 1.138)]
HUESOS = esqueleto_chibi(
    cadera=0.13, columna=0.18, pecho=0.25, cuello=0.33, base_cabeza=0.385, craneo=0.90,
    clavicula=(0.04, 0.315), hombro=(0.125, 0.0, 0.308), codo=(0.185, -0.004, 0.268), muneca=(0.236, -0.010, 0.224),
    fin_mano=(0.272, -0.014, 0.172), pierna_x=0.056, rodilla=(0.056, -0.003, 0.085), tobillo=(0.057, 0.0, 0.040),
    dedos=(0.057, -0.050, 0.016), punta=(0.057, -0.098, 0.016), oreja=None, cola=None)
for s, l in ((1, "L"), (-1, "R")):
    def e(p, s=s):
        return (p[0] * s, p[1], p[2])
    HUESOS[f"Antena.{l}"] = (e(RAQUIS[0]), e(RAQUIS[3]), "Head")
    HUESOS[f"AntenaPunta.{l}"] = (e(RAQUIS[3]), e(RAQUIS[7]), f"Antena.{l}")
    HUESOS[f"Ala.{l}"] = (e((0.05, 0.10, 0.31)), e((0.18, 0.20, 0.12)), "Spine1")

pj = Personaje("Lira", HUESOS, MATERIALES)
FRENTE = Vector((0, 1, 0))

# ---------------------------------------------------------------- cabeza con mechones (campo de distancia)

CZ = 0.644
c = Campo(((-0.46, -0.36, 0.34), (0.46, 0.36, 0.94)), 0.0052)
c.unir(elipsoide((0, 0.0, CZ), (0.304, 0.292, 0.257)), 0.001)
c.unir(elipsoide((0, 0.060, 0.590), (0.342, 0.222, 0.250)), 0.02)            # melena: los valles entre mechones de la hoja
c.unir(elipsoide((0, -0.02, 0.555), (0.285, 0.262, 0.165)), 0.05)             # mejillas llenas, abajo
c.unir(elipsoide((0, -0.205, 0.545), (0.120, 0.112, 0.078)), 0.06)            # hocico
cabeza = c.malla(pj, "Cabeza", "Pelaje", ["Head"], 3200, simetria=True)

# Hocico y mejillas, algo más claros que la frente y la nuca.
pj.pintar(cabeza, "PelajeCara", lambda q: (q.z - 0.565 - 0.12 * max(0.0, abs(q.x) - 0.10)) if q.y < 0.06 else 0.05)

# Parches claros alrededor de los ojos y hocico claro (proyectados desde delante).
CARA = [(376, 486), (374, 400), (366, 310), (348, 235), (305, 165), (240, 130), (165, 142), (112, 190), (90, 255), (78, 330), (84, 410),
        (104, 462), (150, 494), (220, 512), (300, 512), (345, 500)]
_cara = dist_poligono(suaviza([(abs(cara(x, y)[0]), cara(x, y)[1]) for x, y in CARA], 3))
pintar_fino(pj, cabeza, "PelajeClaro", lambda q: _cara(abs(q.x), q.z) if q.y < -0.02 else 0.05, 0.010)


def lam(nombre, pts, mat, sep, escalas=(1.0, 0.75, 0.5, 0.25), origen=None):
    return pj.calco(nombre, cabeza, pts, mat, ["Head"], Vector((0, 0, 0)), separacion=sep, escalas=escalas)


def espejo_x(pts):
    return [(895 - x, y) for x, y in pts]


OJO = [(373, 486), (362, 425), (342, 372), (315, 325), (285, 293), (250, 276), (215, 273), (180, 284), (155, 310), (143, 345), (140, 388),
       (150, 428), (172, 462), (205, 486), (245, 499), (290, 502), (340, 496)]
IRIS = [(373, 486), (362, 425), (342, 372), (316, 325), (290, 300), (264, 304), (243, 328), (231, 365), (228, 405), (236, 445), (256, 478),
        (290, 499), (338, 495)]
IRIS_BAJO = [(371, 484), (360, 440), (345, 415), (325, 450), (300, 462), (275, 452), (252, 415), (236, 420), (240, 448), (260, 478), (292, 496), (338, 492)]
PUPILA = [(340, 400), (335, 435), (318, 458), (300, 462), (282, 450), (270, 420), (270, 385), (280, 352), (302, 338), (324, 350)]
LID = [((374, 488), 3), ((368, 440), 9), ((352, 378), 15), ((326, 322), 22), ((296, 284), 30), ((258, 262), 33), ((215, 256), 34), ((175, 266), 35),
       ((146, 292), 34), ((129, 335), 22), ((131, 388), 14), ((146, 432), 9), ((182, 474), 2)]
FLICK = [((158, 280), 24), ((128, 296), 34), ((106, 286), 22), ((89, 258), 0)]
for lado, f in (("R", lambda p: p), ("L", espejo_x)):
    lam(f"Ojo{lado}", suaviza([cara(*q) for q in f(OJO)], 2), "Ojos", 0.0022)
    lam(f"Iris{lado}", suaviza([cara(*q) for q in f(IRIS)], 2), "Iris", 0.0042)
    lam(f"IrisBajo{lado}", suaviza([cara(*q) for q in f([(371, 480), (364, 440), (340, 424), (290, 420), (240, 418), (233, 430), (244, 456), (262, 482), (292, 496), (338, 492)])], 2),
        "IrisClaro", 0.0054, (1.0, 0.5))
    lam(f"Pupila{lado}", suaviza([cara(*q) for q in f(PUPILA)], 2), "Pupila", 0.0064, (1.0, 0.5))
    for nombre, linea, w in (("Parpado", LID, 1.0), ("Pestana", FLICK, 1.0)):
        pts = f([q for q, _ in linea])
        pj.trazo(f"{nombre}{lado}", cabeza, [cara(*q) for q in pts], [a / 3 / PX * w for _, a in linea], "Pestanas", ["Head"],
                 Vector((0, 0, 0)), separacion=0.0066, relieve=0.002)
    cx, cy = cara(*f([(330, 230)])[0])
    giro = -50 if lado == "R" else 50
    lam(f"Ceja{lado}", [(cx + u, cy + v) for u, v in ovalo(0.0385, 0.0205, 22, giro)], "Ceja", 0.0022, (1.0, 0.5))
for lado, (x, y), g in (("R", (261, 341), 80), ("L", (577, 347), 60)):
    cx, cy = cara(x, y)
    lam(f"Brillo{lado}", [(cx + u, cy + v) for u, v in ovalo(0.0140, 0.0105, 16, g)], "Brillo", 0.0078, (1.0, 0.4))

# Nariz pequeña y boca en «w».
pn, nn = pj.rayo(cabeza, Vector((0, -0.6, 0.5595)), FRENTE)
pj.forma("Nariz", pn + nn * 0.002, (0.0185, 0.011, 0.0100), "Nariz", ["Head"], seg=14, anillos=8,
         deformar=lambda q, d: (q[0] * (0.72 + 0.45 * suave(-0.7, 0.6, d.z)), q[1], q[2]))
for s in (1, -1):
    boca = [(447.5, 571), (430, 578), (412, 580), (390, 574), (372, 562), (361, 549)]
    pj.trazo(f"Boca{'L' if s < 0 else 'R'}", cabeza, [cara(x if s > 0 else 895 - x, y) for x, y in boca],
             [0.0046, 0.0046, 0.0046, 0.0044, 0.004, 0.0044], "Boca", ["Head"], Vector((0, 0, 0)), separacion=0.002, relieve=0.0015)
pj.trazo("Surco", cabeza, [cara(447.5, 556), cara(447.5, 564), cara(447.5, 571)], [0.0015, 0.0025, 0.004], "Boca", ["Head"], Vector((0, 0, 0)),
         separacion=0.0015)

# Melena: una sola pieza esculpida. La nuca es un casco liso; por los lados salen las llamas, con el contorno medido de
# perfil y las puntas de espaldas. Por delante el corte entre llama y casco es limpio (k pequeño); hacia atrás se funden.


def pr(X, Y):
    """(y, z) en metros del recorte ×3 del perfil (origen 430, 365 en la hoja)."""
    return -(430 + X / 3 - 578) / PX, (SUELO - 365 - Y / 3) / PX


# Llamas: (contorno de perfil, x en la raíz / medio / punta con su columna, grueso hacia fuera).
ATRAS = [
    ([(370, 95), (250, 100), (190, 92), (144, 58), (150, 120), (175, 165), (220, 188), (290, 178), (370, 150)], ((360, 0.110), (240, 0.158), (144, 0.200)), 0.030),
    ([(330, 170), (250, 190), (205, 200), (158, 172), (166, 225), (200, 262), (250, 270), (330, 260)], ((310, 0.215), (220, 0.240), (158, 0.262)), 0.024),
    ([(500, 235), (400, 222), (320, 236), (244, 214), (258, 280), (290, 326), (335, 350), (395, 338), (500, 300)], ((490, 0.225), (420, 0.265), (340, 0.308), (244, 0.342)), 0.028),
    ([(500, 345), (390, 348), (325, 365), (262, 342), (274, 400), (305, 452), (350, 485), (415, 498), (500, 470)], ((500, 0.262), (430, 0.328), (340, 0.376), (262, 0.420)), 0.030),
    ([(470, 488), (360, 490), (305, 504), (242, 486), (254, 545), (290, 590), (345, 618), (410, 625), (470, 605)], ((470, 0.262), (410, 0.312), (330, 0.356), (242, 0.410)), 0.030),
    ([(340, 620), (260, 645), (220, 668), (176, 680), (205, 716), (262, 738), (340, 730)], ((330, 0.200), (250, 0.240), (176, 0.280)), 0.026),
]
DELANTE = [                                                                               # mejillas
    ([(600, 470), (500, 500), (440, 532), (381, 536), (400, 574), (435, 598), (480, 606), (600, 590)], ((570, 0.240), (460, 0.325), (381, 0.362)), 0.030),
    ([(620, 600), (500, 622), (440, 640), (368, 644), (398, 678), (440, 694), (500, 692), (620, 640)], ((590, 0.175), (470, 0.268), (368, 0.312)), 0.030),
]
NUCA = [                                                                                  # pocas, anchas y pegadas
    ([(330, 285), (256, 305), (215, 300), (176, 276), (186, 340), (214, 388), (260, 402), (330, 390)], ((330, 0.290), (250, 0.308), (176, 0.312)), 0.024),
    ([(330, 420), (256, 428), (215, 422), (170, 400), (180, 455), (212, 500), (260, 515), (330, 505)], ((330, 0.290), (250, 0.312), (170, 0.318)), 0.024),
]


def lamina_llama(campo, contorno, xs, T, k):
    """Suma la llama en los dos lados: su contorno de perfil, abombada hacia fuera y maciza hacia dentro, para que de
    espaldas cierre hasta el casco."""
    pol = suaviza([pr(*q) for q in contorno], 3)
    f2 = dist_poligono(pol)
    tabla = sorted((pr(X, 0)[0], x) for X, x in xs)
    ys, zs = [q[0] for q in pol], [q[1] for q in pol]
    xx = [x for _, x in xs]
    for s in (1, -1):
        lados = sorted((s * (min(xx) - 0.16), s * (max(xx) + T)))
        sub, (X, Y, Z) = campo._sub(((lados[0] - 0.03, min(ys) - 0.03, min(zs) - 0.03), (lados[1] + 0.03, max(ys) + 0.03, max(zs) + 0.03)), 0.0)
        Yl, Zl = Y[0, :, 0], Z[0, 0, :]
        d2 = np.array([[f2(float(y), float(z)) for z in Zl] for y in Yl], dtype=np.float32)
        e = np.clip(-d2 / 0.042, 0.0, 1.0)
        t = T * (1.0 - (1.0 - e) ** 2) ** 0.75
        den = 0.150 * np.clip(-d2 / 0.050, 0.0, 1.0) ** 0.8
        xm = np.interp(Yl, [q[0] for q in tabla], [q[1] for q in tabla])[None, :, None]
        D = np.maximum(np.maximum(X * s - xm - t[None], xm - den[None] - X * s), np.where(d2 > 0, d2, -0.05)[None]).astype(np.float32)
        campo.D[sub] = mezcla(campo.D[sub], D, k)


caja = ((-0.47, -0.26, 0.34), (0.47, 0.36, 0.94))
cl, cm = Campo(caja, 0.0044), Campo(caja, 0.0044)
for q in ATRAS + DELANTE:
    lamina_llama(cl, *q, 0.002)
cm.unir(elipsoide((0, 0.012, CZ), (0.300, 0.290, 0.255)), 0.001)
cm.unir(elipsoide((0, 0.070, 0.590), (0.335, 0.225, 0.238)), 0.03)
cm.unir(elipsoide((0, 0.160, 0.478), (0.180, 0.105, 0.055)), 0.06)
for q in NUCA:
    lamina_llama(cm, *q, 0.010)
_y = cm.ejes[1][None, :, None]
cm.D = mezcla(cm.D, cl.D, 0.004 + 0.040 * np.clip((_y - 0.05) / 0.08, 0.0, 1.0).astype(np.float32))
melena = cm.malla(pj, "Melena", "Pelaje", ["Head"], 8600, simetria=True)
pj.pintar(melena, "Mecha", lambda q: 0.352 + 0.25 * (q.z - 0.62) ** 2 - abs(q.x) if q.z < 0.72 and q.y > 0.04 else 0.05)


def hoja_sobre(nombre, a, b, ancho, grueso, alza, pegada=0.004):
    """Hoja tumbada sobre la melena, de `a` a `b` (se proyectan a ella); la punta despega `alza`."""
    C = Vector((0, 0.01, 0.645))
    da, db = (Vector(a) - C).normalized(), (Vector(b) - C).normalized()
    pts, nn = [], None
    for t in (0.0, 0.2, 0.42, 0.65, 0.85, 1.0):
        d = da.lerp(db, t).normalized()
        q_, n_ = pj.rayo([melena, cabeza], C + d * 0.7, -d)
        pts.append(q_ + n_ * (-0.012 if t == 0 else pegada + alza * t * t))
        nn = n_ if t == 0.42 else nn
    pj.tubo(nombre, pts, [(ancho * 0.5 * w, grueso * 0.5 * g) for w, g in ((0.55, 0.8), (0.85, 1.0), (1.0, 1.0), (0.80, 0.8), (0.42, 0.5), (0.0, 0.0))], "Mechon", ["Head"],
            seg=8, pasos=2, ancho=(pts[-1] - pts[0]).cross(nn), tapas=("redonda", "punta"), tapa_k=0.6)


# Copete de hojas en lo alto, por delante y por detrás.


def hoja_pelo(nombre, base_, punta, ancho, grueso=0.03, comba=0.10, normal=None):
    b, p_ = Vector(base_), Vector(punta)
    n = Vector(normal) if normal else Vector((b.x * 0.5, p_.y, 0.6))
    petalo(pj, nombre, b, p_, n, ancho, grueso, "Mechon", ["Head"], comba=comba, raiz=0.7, seg=8, pasos=2)


hoja_pelo("Copete0", (0, -0.085, 0.885), (0, -0.247, 0.787), 0.084, 0.030, 0.16, (0, -0.8, 0.6))
hoja_pelo("Copete1", (0, -0.06, 0.865), (0, -0.045, 0.942), 0.062, 0.036, 0.0, (0, -1, 0.1))
hoja_sobre("CopeteA", (0, 0.10, 0.93), (0, 0.34, 0.730), 0.140, 0.036, 0.000, 0.009)
for s in (1, -1):
    hoja_pelo(f"CopeteB{s}", (s * 0.018, -0.085, 0.888), (s * 0.056, -0.205, 0.822), 0.055, 0.028, 0.14, (s * 0.3, -0.8, 0.6))
    hoja_pelo(f"CopeteC{s}", (s * 0.018, -0.075, 0.890), (s * 0.094, -0.150, 0.852), 0.052, 0.026, 0.12, (s * 0.4, -0.7, 0.6))
    hoja_sobre(f"CopeteD{s}", (s * 0.028, 0.06, 0.93), (s * 0.135, 0.225, 0.800), 0.096, 0.032, 0.008, 0.004)

# ---------------------------------------------------------------- antenas plumosas

for s, l in ((1, "L"), (-1, "R")):
    P = [Vector((q[0] * s, q[1], q[2])) for q in RAQUIS]
    H = [f"Antena.{l}", f"AntenaPunta.{l}", "Head"]
    pj.tubo(f"Raquis{l}", P, [0.0190, 0.0180, 0.0168, 0.0158, 0.0152, 0.0155, 0.0172, 0.0185, 0.0140, 0.0], "Raquis", H, seg=8, pasos=3)
    linea = curva(P, 6)
    n = len(linea)
    # (posición 0…1 en el raquis, largo hacia fuera, largo hacia dentro, ancho)
    for i, (t, fuera, dentro, w) in enumerate(((0.06, 0.105, 0.055, 0.044), (0.115, 0.145, 0.072, 0.060), (0.18, 0.190, 0.086, 0.078), (0.25, 0.218, 0.092, 0.090),
                                               (0.32, 0.222, 0.092, 0.092), (0.39, 0.208, 0.086, 0.086), (0.46, 0.180, 0.076, 0.076), (0.53, 0.142, 0.062, 0.062),
                                               (0.595, 0.104, 0.045, 0.048))):
        k = int(t * (n - 1))
        q, tan = linea[k], (linea[min(k + 1, n - 1)] - linea[k - 1]).normalized()
        for lado, largo in ((1, fuera), (-1, dentro)):
            plano = Vector((s * 0.90, 0.43, 0.0)) if lado > 0 else Vector((s * 0.95, 0.26, 0.0))
            lat = (plano - tan * plano.dot(tan)).normalized()         # fuera y atrás, perpendicular al raquis
            nrm = (lat.cross(tan) * s).normalized()
            d = (lat * lado + tan * (0.42 if lado > 0 else 1.5)).normalized()
            q0 = q - tan * w * 0.12 + lat * lado * 0.009
            fin = q0 + d * largo + tan * (0.02 if lado > 0 else 0.0)
            ws = w * (1.0 if lado > 0 else 0.52)
            # Barba: hoja ancha y fina, con la raíz ancha pegada al raquis y la punta subida; monta sobre la de arriba.
            eje_ = fin - q0
            pts = [q0 + eje_ * t - tan * (ws * 0.20 * math.sin(math.pi * t)) + nrm * (0.010 * (1 - t)) for t in (0.0, 0.28, 0.56, 0.78, 0.92, 1.0)]
            pj.tubo(f"Barba{l}{i}{'f' if lado > 0 else 'd'}", pts, [(ws * 0.40, 0.0050), (ws * 0.50, 0.0058), (ws * 0.46, 0.0052), (ws * 0.31, 0.0044), (ws * 0.14, 0.0034), (0.0, 0.0)],
                    "Pluma", H, seg=6, pasos=1, ancho=(tan - d * tan.dot(d)), tapas=("redonda", "punta"))
            ab = -(tan - d * tan.dot(d)).normalized() * ws * 0.47
            pj.tubo(f"Nervio{l}{i}{'f' if lado > 0 else 'd'}", [pts[0] + ab * 0.75, pts[1] + ab, pts[2] + ab * 0.94, pts[3] + ab * 0.62],
                    [0.0085, 0.0082, 0.0070, 0.0], "PlumaSombra", H, seg=4, pasos=1)

# ---------------------------------------------------------------- cuello de pelusa

c = Campo(((-0.27, -0.27, 0.22), (0.27, 0.23, 0.43)), 0.0046)
c.unir(elipsoide((0, -0.01, 0.35), (0.19, 0.155, 0.055)), 0.001)
for k in range(14):
    a = 2 * math.pi * k / 14
    delante = max(0.0, math.cos(a))
    cx, cy = 0.172 * math.sin(a), -0.012 - 0.148 * math.cos(a)
    z = 0.352 - 0.016 * delante ** 2
    rz = 0.056 + 0.014 * delante ** 2
    giro = Matrix.Rotation(a, 4, "Z")
    c.unir(elipsoide((cx, cy, z), (0.053, 0.058, rz), giro), 0.0055)
c.malla(pj, "CuelloPelusa", "Cuello", ["Neck", "Spine1"], 1700, simetria=True)

# ---------------------------------------------------------------- túnica, mangas y delantal

TUNICA = [(0.062, 0, 0.0, 0.217, 0.170), (0.074, 0, 0.0, 0.221, 0.173), (0.110, 0, 0.0, 0.207, 0.164),
          (0.160, 0, 0.0, 0.187, 0.152), (0.205, 0, 0.0, 0.172, 0.140), (0.255, 0, 0.0, 0.160, 0.130), (0.300, 0, 0.0, 0.142, 0.118),
          (0.350, 0, 0.0, 0.100, 0.090)]
tunica = pj.loft("Tunica", [(0.110, 0, 0, 0.09, 0.07), (0.076, 0, 0, 0.19, 0.145), (0.0595, 0, 0, 0.206, 0.160)] + TUNICA, "Tunica", ["Hips", "Spine", "Spine1"], seg=32, pasos=2)


def punto(th, z, fuera=0.0):
    """Punto de la túnica en el ángulo `th` (0 = delante) y altura `z`, separado `fuera`, y su normal."""
    zs = [q[0] for q in TUNICA]
    rx = interpolar([(q[0], q[3]) for q in TUNICA], z) + fuera
    ry = interpolar([(q[0], q[4]) for q in TUNICA], z) + fuera
    t = math.radians(th)
    return Vector((rx * math.sin(t), -ry * math.cos(t), z)), Vector((math.sin(t) / rx, -math.cos(t) / ry, 0.15)).normalized()


def aro(nombre, z, fuera, ancho, grueso, mat, huesos, a0=0, a1=360, n=36, dz=lambda th: 0.0):
    ths = [a0 + (a1 - a0) * k / n for k in range(n + (0 if a1 - a0 >= 360 else 1))]
    pts = [punto(th, z + dz(th), fuera) for th in ths]
    return pj.cinta(nombre, [q[0] for q in pts], [q[1] for q in pts], ancho, grueso, mat, huesos, cerrada=a1 - a0 >= 360, pasos=1)


aro("Bajo", 0.087, 0.001, 0.0035, 0.004, "TunicaOscura", ["Hips"], n=40)

# Mangas abombadas con puño vuelto.
for s in (1, -1):
    lado = "Left" if s > 0 else "Right"

    def m(v, s=s):
        return Vector((v[0] * s, v[1], v[2]))
    pj.tubo(f"Manga{lado}", [m((0.10, 0.0, 0.318)), m((0.150, 0.0, 0.298)), m((0.195, -0.004, 0.262)), m((0.224, -0.008, 0.234))],
            [0.050, 0.060, 0.061, 0.050], "Tunica", [f"{lado}Shoulder", f"{lado}Arm", f"{lado}ForeArm", "Spine1"], seg=16, pasos=3)
    eje = m((0.047, -0.006, -0.040)).normalized()
    cp = m((0.226, -0.008, 0.231))
    pj.tubo(f"Puno{lado}", [cp - eje * 0.021, cp - eje * 0.016, cp, cp + eje * 0.016, cp + eje * 0.021], [0.050, 0.0600, 0.0645, 0.0600, 0.046],
            "Tunica", [f"{lado}ForeArm"], seg=16, pasos=1, tapas=("plana", "plana"))

    # Mano abierta: dorso redondo, tres dedos y pulgar separados.
    ca = Campo(((0.19, -0.085, 0.085), (0.335, 0.070, 0.26)), 0.0026)
    ca.unir(tubo_campo([(0.228, -0.008, 0.236), (0.252, -0.010, 0.208)], [0.029, 0.033]), 0.01)
    ca.unir(elipsoide((0.257, -0.008, 0.200), (0.032, 0.040, 0.034)), 0.012)
    for (x0, y0, z0), (x1, y1, z1), (x2, y2, z2), r in (
            ((0.262, 0.020, 0.194), (0.288, 0.034, 0.178), (0.297, 0.039, 0.164), 0.0150),
            ((0.268, 0.000, 0.190), (0.294, 0.004, 0.168), (0.301, 0.006, 0.150), 0.0160),
            ((0.260, -0.022, 0.186), (0.278, -0.032, 0.158), (0.281, -0.035, 0.141), 0.0152),
            ((0.245, -0.036, 0.204), (0.236, -0.056, 0.180), (0.233, -0.061, 0.158), 0.0150)):
        ca.unir(tubo_campo([(x0, y0, z0), (x1, y1, z1), (x2, y2, z2)], [r, r, r * 0.95], 4), 0.0045)
    ca.malla(pj, f"Mano{lado}", "Piel", [f"{lado}Hand"], 700, mover=Matrix.Scale(s, 4, Vector((1, 0, 0))) if s < 0 else None)

# Delantal: peto, pretina, faldón y bolsillo con fichas.
APRON = 46.0
delantal = pj.loft("Faldon", [(z, 0, 0, interpolar([(q[0], q[3]) for q in TUNICA], z) + 0.011, interpolar([(q[0], q[4]) for q in TUNICA], z) + 0.011)
                              for z in (0.078, 0.11, 0.145, 0.185, 0.22)], "Delantal", ["Hips", "Spine"], seg=26, pasos=1,
                   arco=lambda z: (-(APRON - (z - 0.066) * 55), APRON - (z - 0.066) * 55))
pj.engrosar(delantal, 0.010)
peto = pj.loft("Peto", [(z, 0, 0, interpolar([(q[0], q[3]) for q in TUNICA], z) + 0.012, interpolar([(q[0], q[4]) for q in TUNICA], z) + 0.012)
                        for z in (0.205, 0.235, 0.265, 0.295)], "Delantal", ["Spine", "Spine1"], seg=20, pasos=1,
               arco=lambda z: (-(54 - (z - 0.195) * 60), 54 - (z - 0.195) * 60))
pj.engrosar(peto, 0.009)
aro("Pretina", 0.213, 0.014, 0.030, 0.012, "Delantal", ["Spine", "Hips"], n=40, dz=lambda th: -0.006 * max(0.0, math.cos(math.radians(th))))
aro("CosturaFaldon", 0.091, 0.0145, 0.0030, 0.003, "DelantalOscuro", ["Hips"], -47, 47, n=22)
for s in (1, -1):
    pts = [punto(s * 40, z, 0.017) for z in (0.225, 0.262, 0.30, 0.335)]
    pj.cinta(f"Tirante{s}", [q[0] for q in pts], [q[1] for q in pts], 0.042, 0.011, "Delantal", ["Spine1"], pasos=2)
    pb, nb = punto(s * 39, 0.253, 0.024)
    pj.forma(f"Boton{s}", pb, (0.0215, 0.0215, 0.0105), "Laton", ["Spine1"], seg=16, anillos=8, giro=nb.to_track_quat("Z", "Y").to_matrix().to_4x4())
    pj.forma(f"BotonC{s}", pb + nb * 0.007, (0.0125, 0.0125, 0.007), "Laton", ["Spine1"], seg=12, anillos=6, giro=nb.to_track_quat("Z", "Y").to_matrix().to_4x4())


DZ = 0.012


def bolsa(nombre, cz, rx, ry, rz, yc):
    """Bulto de esquinas redondas pegado al delantal: se curva con la túnica."""
    def f(q, d):
        def se(v, r):
            return math.copysign(abs(v) ** 0.52 * r, v)
        x, z = se(d.x, rx), se(d.z, rz)
        return (x, d.y * ry + 0.034 * (x / 0.10) ** 2, z)
    pj.forma(nombre, (0, yc, cz), (1, 1, 1), "Delantal", ["Hips", "Spine"], seg=22, anillos=12, deformar=f)


bolsa("Bolsillo", 0.133 + DZ, 0.0985, 0.034, 0.046, -0.168)
bolsa("Solapa", 0.164 + DZ, 0.1035, 0.038, 0.011, -0.166)
yb = -(interpolar([(q[0], q[4]) for q in TUNICA], 0.19) + 0.030)
for nombre, cx, cz, w, h, dy, mat in (("FichaA", -0.066, 0.190, 0.050, 0.040, 0.004, "FichaNaranja"), ("FichaB", 0.0, 0.195, 0.086, 0.056, 0.008, "FichaNaranja"),
                                      ("FichaC", 0.052, 0.189, 0.060, 0.040, 0.003, "Ficha"), ("FichaD", 0.0, 0.184, 0.142, 0.044, -0.004, "Ficha")):
    cz += DZ
    pj.prisma(nombre, (cx, yb + dy, cz), [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2 - 0.004), (w / 2 - 0.004, h / 2), (-w / 2 + 0.004, h / 2), (-w / 2, h / 2 - 0.004)],
              0.006, mat, ["Spine", "Hips"], chaflan=0.001)

# Lazo de la espalda.
LZ = Vector((0, 0.184, 0.150))
for s in (1, -1):
    petalo(pj, f"Lazo{s}", LZ, LZ + Vector((s * 0.108, 0.008, 0.004)), (0, 1, 0.1), 0.074, 0.036, "Delantal", ["Hips"], raiz=0.45, seg=10)
    pts = [LZ + Vector((s * 0.012, 0.0, -0.005)), LZ + Vector((s * 0.036, 0.004, -0.042)), LZ + Vector((s * 0.058, -0.002, -0.080))]
    pj.cinta(f"LazoCola{s}", pts, [Vector((0, 1, 0.3))] * 3, 0.046, 0.010, "Delantal", ["Hips"], pasos=2)
pj.forma("Nudo", LZ + Vector((0, 0.010, 0)), (0.022, 0.018, 0.026), "Delantal", ["Hips"], seg=12, anillos=8)

# ---------------------------------------------------------------- patas

for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    pie_con_dedos(pj, f"Pie{lado}", (s * 0.0575, -0.012, 0.022), (0.0560, 0.092, 0.090, 0.044), "Pies", [f"{lado}Foot", f"{lado}ToeBase"],
                  fuera=(s, 0, 0), giro=3.0, surcos=(0.36, -0.36), hondo=0.011, medio=0.05, seg=24)
    pj.tubo(f"Pierna{lado}", [(s * 0.056, 0.012, 0.125), (s * 0.056, 0.012, 0.075), (s * 0.057, 0.010, 0.040)], [0.050, 0.050, 0.050], "Pies",
            [f"{lado}UpLeg", f"{lado}Leg", f"{lado}Foot"], seg=14, pasos=1)

# ---------------------------------------------------------------- alas

ALA = [(-0.010, 0.290), (0.022, 0.234), (0.052, 0.182), (0.096, 0.137), (0.148, 0.099), (0.200, 0.073), (0.244, 0.064), (0.280, 0.076), (0.306, 0.106),
       (0.315, 0.146), (0.308, 0.192), (0.288, 0.236), (0.258, 0.276), (0.210, 0.312), (0.120, 0.335), (0.04, 0.325)]
ALA = [(x * (1.0 + 0.075 * suave(0.1, 0.28, x)), z) for x, z in suaviza(ALA, 2)]
_ala = dist_poligono(ALA)
Y_ALA = [(0.05, 0.262), (0.10, 0.258), (0.145, 0.246), (0.20, 0.212), (0.25, 0.172), (0.30, 0.128), (0.335, 0.100)]


def y_ala(x, z):
    return interpolar(Y_ALA, z) - 0.60 * max(0.0, x - 0.06) + 0.10 * max(0.0, x - 0.06) ** 2


def ala(s):
    l = "L" if s > 0 else "R"
    n = len(ALA)
    cx, cz = 0.150, 0.195
    anillos = [1.0, 0.955, 0.86, 0.70, 0.52, 0.32, 0.12]
    bm = pj.bm
    filas = [[bm.verts.new((s * (cx + (x - cx) * k), y_ala(cx + (x - cx) * k, cz + (z - cz) * k), cz + (z - cz) * k)) for x, z in ALA] for k in anillos]
    centro = bm.verts.new((s * cx, y_ala(cx, cz), cz))
    caras = [bm.faces.new((f0[k], f0[(k + 1) % n], f1[(k + 1) % n], f1[k])) for f0, f1 in zip(filas, filas[1:]) for k in range(n)]
    caras += [bm.faces.new((filas[-1][k], filas[-1][(k + 1) % n], centro)) for k in range(n)]
    for f in caras:
        f.normal_update()
    if sum(f.normal.y for f in caras) < 0:
        bmesh.ops.reverse_faces(bm, faces=caras)
    parte = pj._parte(f"Ala{l}", [f"Ala.{l}"])
    pj._cerrar(parte, [v for f in filas for v in f] + [centro], caras, "Ala", recalcular=False)
    pj.engrosar(parte, 0.014)

    def detras(q):
        return q.y > y_ala(abs(q.x), q.z) - 0.006
    banda = dist_poligono(suaviza([(0.012, 0.268), (0.050, 0.234), (0.100, 0.212), (0.158, 0.206), (0.208, 0.222), (0.240, 0.258), (0.236, 0.292),
                                   (0.262, 0.262), (0.270, 0.212), (0.250, 0.174), (0.200, 0.156), (0.142, 0.160), (0.088, 0.180), (0.044, 0.212)], 3))
    pj.pintar(parte, "AlaDentro", lambda q: 1.0 if detras(q) else -1.0)
    pj.pintar(parte, "AlaBanda", lambda q: banda(abs(q.x), q.z), sobre="Ala")
    pj.pintar(parte, "AlaBorde", lambda q: -(_ala(abs(q.x), q.z) + 0.0115), sobre="Ala")
    for cara_, hacia, dx in (("T", (0, -1, 0), (-1, 0, 0)), ("D", (0, 1, 0), (1, 0, 0))):
        for mat, r, sep in (("OceloAro", 0.0315, 0.0015), ("OceloCentro", 0.0165, 0.0030)):
            pj.calco(f"{mat}{l}{cara_}", parte, ovalo(r, r, 20), mat, [f"Ala.{l}"], Vector((s * 0.256, 0.2, 0.128)), derecha=dx, hacia=hacia, separacion=sep,
                     escalas=(1.0, 0.5))
    return parte


for s in (1, -1):
    ala(s)

# ---------------------------------------------------------------- montaje y clips

rig, malla = pj.construir()
CLIPS = con_huesos({"Oreja": "Antena"}, lambda: {
    "Reposo": clip_reposo(rig, largo=72, respiro=2.2, oreja=-7.0, brazos=3.0),
    "Hablar": clip_hablar(rig, largo=56, brazo=0.75),
    "Senalar": clip_senalar(rig, largo=44, alto=48.0, delante=30.0),
    "Caminar": clip_caminar(rig, largo=20, muslo=20.0, brazo=14.0, rebote=0.012),
})
for nombre, largo, ciclos, antena, aleteo in (("Reposo", 72, 2, 3.0, 2.5), ("Hablar", 56, 3, 4.0, 4.0), ("Caminar", 20, 2, 6.0, 6.0), ("Senalar", 44, 1, 4.0, 4.0)):
    anadir_claves(rig, CLIPS[nombre], vaiven(largo, ciclos, {
        "AntenaPunta.L": ("X", antena, 0.10), "AntenaPunta.R": ("X", antena, 0.16), "Ala.L": ("Z", aleteo, 0.0), "Ala.R": ("Z", -aleteo, 0.0)},
        paso=2 if largo < 30 else 4))
reposo_rig(rig)

HOJA = {"alto": 1024, "ancho": 1170, "px_por_m": PX, "suelo": SUELO, "centros": {"frente": 217, "tresc": 578, "espalda": 950},
        "giros": {"tresc": -90.0}, "fondo": (218, 205, 200)}
estudio = Estudio(luz=2.3, fondo=(218, 205, 200))
bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.78
bpy.context.scene.eevee.taa_render_samples = 48
estudio.vista("//lira.png", 512, 1024, PX, suelo_px=SUELO, giro=0, renderizar=False)
guardar_y_exportar(rig, malla, BLEND, [FBX])

if QUE in ("todo", "hoja"):
    laminas(estudio, rig, "Lira", HOJA_PNG, HOJA, [
        ("cara", 60, 370, 320, 250), ("perfil", 430, 370, 310, 250), ("antenas", 20, 190, 400, 210), ("antenas_perfil", 440, 190, 270, 210),
        ("cuerpo", 50, 590, 340, 205), ("cuerpo_perfil", 440, 590, 270, 205), ("espalda", 780, 590, 340, 205), ("nuca", 760, 360, 380, 250),
        ("mano", 70, 670, 80, 60), ("pies", 150, 745, 140, 50)], REVISION, elevacion={"frente": ELEV, "espalda": ELEV})
if QUE == "todo":
    hoja_de_poses(estudio, rig, [(CLIPS["Reposo"], 36), (CLIPS["Hablar"], 9), (CLIPS["Hablar"], 28), (CLIPS["Senalar"], 16), (CLIPS["Caminar"], 0), (CLIPS["Caminar"], 5)],
                  os.path.join(REVISION, "poses.jpg"), px_por_m=360, columnas=3)
comprobar_fbx(os.path.abspath(FBX))
