"""Alma (El bosque de los olvidados): gata chibi violeta de 0,88 m hasta lo alto del pelo.

Hoja: Art/Personajes/conceptos/alma-v1.png. Base: personaje_base.py; ayudas: personaje_escultura.py.

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_alma.py -- \
        Art/Personajes/alma/alma_v1.blend Art/Personajes/fbx/Alma.fbx Art/Personajes/alma/revision [todo|hoja|nada]

Medidas (hoja → metros): pelo en la fila 298 y suelo en la 832 → 605 px/m; eje en la columna 238 de frente, 618 de perfil
(estricto, mirando a la derecha: giro −90) y 966 de espaldas. La hoja mira desde unos 4°. De frente la cabeza va girada unos
grados y el moño asoma por la izquierda de la imagen; aquí la cara es simétrica y el moño está centrado, como de espaldas.
La raya del pelo cae algo a su izquierda y los dos mechones de la frente son distintos, como en la hoja. La cola cambia de
sitio entre vistas: se deja a su derecha, donde se ve de frente. Huesos extra: Oreja.L/R y Tail1…3.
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
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/alma/alma_v1.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Alma.fbx")
REVISION = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/alma/revision")
QUE = args[3] if len(args) > 3 else "todo"
HOJA_PNG = os.path.join(RAIZ, "Art/Personajes/conceptos/alma-v1.png")
PX, SUELO, ELEV = 605.0, 832, 4.0

escena_vacia()

MATERIALES = {
    "Pelaje": color("#764958"), "PelajeClaro": color("#82515e"), "PelajeOscuro": color("#5f3a48"), "Crema": color("#e6bfa5"),
    "Pelo": color("#643547"), "PeloOscuro": color("#3a1a28"), "PeloClaro": color("#7d465b"), "Cola": color("#633f4b"),
    "Oreja": color("#cf7a71"), "OrejaPelo": color("#e0978b"), "Nariz": color("#b2564c"), "Boca": color("#5b2c2a"), "Ceja": color("#3b212e"), "Bigote": color("#f0d3b2"),
    "Ojos": color("#f6dfc6"), "Iris": color("#8a561c"), "IrisClaro": color("#dc9a2b"), "IrisLuz": color("#f0bd4c"), "Pupila": color("#2a1408"), "Brillo": (color("#fff4de"), 0.5),
    "Pestanas": color("#1c0e12"),
    "Chal": color("#e7bd8a"), "ChalSombra": color("#c9955f"), "Cordon": color("#dcae79"), "Bordado": color("#b9752f"), "Borla": color("#e2b074"), "BorlaSombra": color("#b98148"),
    "Vestido": color("#7c3041"), "VestidoOscuro": color("#571f2e"), "Cinto": color("#6b2838"),
}

# ---------------------------------------------------------------- esqueleto

OREJA = (Vector((0.044, -0.034, 0.868)), Vector((0.220, 0.145, 0.772)), Vector((0.150, 0.050, 0.972)))
COLA = [(0.0, 0.125, 0.140), (-0.055, 0.200, 0.095), (-0.130, 0.214, 0.092), (-0.200, 0.200, 0.116), (-0.240, 0.176, 0.175), (-0.228, 0.156, 0.228)]
HUESOS = esqueleto_chibi(
    cadera=0.16, columna=0.22, pecho=0.31, cuello=0.45, base_cabeza=0.51, craneo=0.87,
    clavicula=(0.035, 0.445), hombro=(0.112, 0.008, 0.440), codo=(0.160, 0.004, 0.335), muneca=(0.192, -0.018, 0.245),
    fin_mano=(0.203, -0.032, 0.178), pierna_x=0.064, rodilla=(0.064, -0.003, 0.10), tobillo=(0.064, 0.0, 0.045),
    dedos=(0.065, -0.058, 0.018), punta=(0.066, -0.098, 0.018), oreja=((0.132, 0.055, 0.82), tuple(OREJA[2])),
    cola=((0.0, 0.120, 0.145), (-0.080, 0.205, 0.092), (-0.190, 0.202, 0.112), (-0.230, 0.154, 0.245)))
pj = Personaje("Alma", HUESOS, MATERIALES)
FRENTE = Vector((0, 1, 0))
C0 = Vector((0, 0.010, 0.680))


def cara(d, Y):
    """(u, v) en metros del recorte ×3 de la cara: `d` = px desde el eje de la nariz, `Y` = fila del recorte."""
    return d / 3 / PX, (SUELO - 235 - Y / 3) / PX + 0.009


# ---------------------------------------------------------------- cabeza

c = Campo(((-0.28, -0.26, 0.47), (0.28, 0.26, 0.90)), 0.0046)
c.unir(elipsoide((0, 0.030, 0.685), (0.224, 0.160, 0.170)), 0.001)
c.unir(elipsoide((0, -0.040, 0.670), (0.165, 0.146, 0.152)), 0.060)            # la cara, más estrecha que el cráneo
c.unir(elipsoide((0, -0.068, 0.742), (0.135, 0.115, 0.096)), 0.050)            # frente
c.unir(elipsoide((0, 0.005, 0.605), (0.222, 0.140, 0.100)), 0.045)             # mejillas
c.unir(elipsoide((0, -0.085, 0.565), (0.120, 0.100, 0.062)), 0.050)            # mandíbula
c.unir(elipsoide((0, -0.135, 0.572), (0.078, 0.066, 0.046)), 0.040)            # hocico
for s in (1, -1):
    c.unir(elipsoide((s * 0.028, -0.178, 0.578), (0.034, 0.028, 0.026)), 0.016)
c.unir(elipsoide((0, -0.170, 0.612), (0.028, 0.032, 0.034)), 0.030)            # puente de la nariz
for s in (1, -1):                                                              # picos de pelo de la mejilla
    for (y, z, ty, tz) in ((0.010, 0.622, 0.030, 0.640), (0.018, 0.590, 0.044, 0.598), (0.020, 0.562, 0.046, 0.560)):
        x0 = 0.205 - 0.10 * max(0.0, 0.60 - z)
        c.unir(tubo_campo([(s * (x0 - 0.02), y - 0.03, z), (s * (x0 + 0.016), y, z), (s * (x0 + 0.034), ty, tz)], [0.026, 0.018, 0.002], 3, aplana=(Vector((s * 0.9, -0.3, 0.1)).normalized(), 0.6)), 0.008)
cabeza = c.malla(pj, "Cabeza", "Pelaje", ["Head"], 2500, simetria=True)

HOCICO = dist_poligono([(a / 3 / PX, (SUELO - 235 - b / 3) / PX + 0.009) for a, b in
                        ((0, 676), (45, 684), (100, 706), (150, 730), (205, 754), (188, 772), (222, 792), (196, 808), (206, 832), (172, 844), (150, 870), (90, 892), (0, 960),
                         (-90, 892), (-150, 870), (-172, 844), (-206, 832), (-196, 808), (-222, 792), (-188, 772), (-205, 754), (-150, 730), (-100, 706), (-45, 684))])
pintar_fino(pj, cabeza, "Crema", lambda q: HOCICO(q.x, q.z) if q.y < -0.05 else 0.05, 0.008)
CLARO = dist_poligono(suaviza([cara(a, b) for a, b in ((0, 300), (110, 330), (190, 430), (220, 520), (150, 500), (95, 540), (75, 620), (70, 690), (0, 720),
                                                      (-70, 690), (-75, 620), (-95, 540), (-150, 500), (-220, 520), (-190, 430), (-110, 330))], 3))
pj.pintar(cabeza, "PelajeClaro", lambda q: CLARO(q.x, q.z) if q.y < -0.06 else 0.05, sobre="Pelaje")


def lam(nombre, pts, mat, sep, escalas=(1.0, 0.75, 0.5, 0.25)):
    return pj.calco(nombre, cabeza, pts, mat, ["Head"], Vector((0, 0, 0)), separacion=sep, escalas=escalas)


K = 0.955
OJO = [(346, 610), (358, 588), (392, 568), (435, 560), (480, 570), (515, 606), (535, 650), (542, 694), (490, 704), (440, 700), (395, 684), (362, 652)]
IRIS = [(437, 642), (442, 602), (455, 574), (482, 570), (512, 602), (533, 647), (540, 692), (510, 702), (480, 702), (455, 690), (442, 668)]
IRIS_BAJO = [(440, 640), (460, 628), (490, 640), (522, 632), (537, 680), (538, 694), (508, 702), (480, 702), (456, 690), (444, 668)]
IRIS_LUZ = [(462, 684), (480, 676), (505, 674), (528, 680), (524, 694), (500, 700), (478, 698)]
PUPILA = [(491 + 24 * math.cos(2 * math.pi * k / 18), 632 + 39 * math.sin(2 * math.pi * k / 18)) for k in range(18)]
LASH = [((334, 628), 10), ((340, 602), 24), ((368, 566), 34), ((415, 548), 32), ((460, 548), 28), ((500, 576), 24), ((530, 628), 14), ((545, 690), 5)]
for lado, sg in (("R", -1), ("L", 1)):
    def e(p, sg=sg):
        return cara(sg * (617 - p[0]) * K, p[1])
    lam(f"Ojo{lado}", suaviza([e(q) for q in OJO], 2), "Ojos", 0.0016)
    lam(f"Iris{lado}", suaviza([e(q) for q in IRIS], 2), "Iris", 0.0028)
    lam(f"IrisBajo{lado}", suaviza([e(q) for q in IRIS_BAJO], 2), "IrisClaro", 0.0036, (1.0, 0.5))
    lam(f"IrisLuz{lado}", suaviza([e(q) for q in IRIS_LUZ], 2), "IrisLuz", 0.0043, (1.0, 0.5))
    lam(f"Pupila{lado}", [e(q) for q in PUPILA], "Pupila", 0.0050, (1.0, 0.5))
    bx, by = e((462 if sg < 0 else 512, 604))
    lam(f"Brillo{lado}", [(bx + a, by + b) for a, b in ovalo(0.0075, 0.0055, 14)], "Brillo", 0.0058, (1.0, 0.4))

    def tr(nombre, linea, mat, sep, rel=0.0, pasos=3):
        pj.trazo(f"{nombre}{lado}", cabeza, [e(q) for q, _ in linea], [w / 3 / PX for _, w in linea], mat, ["Head"], Vector((0, 0, 0)), separacion=sep, relieve=rel, pasos=pasos)
    tr("Pestana", LASH, "Pestanas", 0.0052, 0.0012)
    tr("Rabillo", [((352, 596), 30), ((325, 584), 30), ((308, 574), 16), ((292, 566), 0)], "Pestanas", 0.0054, 0.001, 2)
    tr("Rabillo2", [((372, 560), 14), ((352, 552), 9), ((336, 548), 0)], "Pestanas", 0.0056, 0.0, 2)
    tr("Costado", [((336, 606), 22), ((346, 640), 16), ((368, 674), 9), ((400, 696), 5), ((450, 706), 5), ((548, 702), 4)], "Pestanas", 0.0034)
    tr("Pliegue", [((392, 528), 0), ((430, 512), 5), ((480, 520), 6), ((520, 560), 5), ((540, 600), 0)], "PelajeOscuro", 0.0012)
    tr("Ceja", [((542, 452), 24), ((520, 450), 34), ((475, 446), 34), ((435, 452), 24), ((408, 464), 10), ((392, 474), 0)], "Ceja", 0.0016, 0.0026, 2)
    tr("Boca", [((617, 768), 8), ((592, 782), 8), ((564, 780), 8), ((542, 767), 8), ((530, 753), 4)], "Boca", 0.0012, 0.0010)
pj.trazo("Surco", cabeza, [cara(0, 730), cara(0, 750), cara(0, 769)], [0.0024, 0.0026, 0.0034], "Boca", ["Head"], Vector((0, 0, 0)), separacion=0.0014, relieve=0.0006)
sup_c = Superficie(pj, cabeza)
pn, nn = sup_c.rayo((0, -0.6, cara(0, 712)[1]), FRENTE)
pj.forma("Nariz", pn + Vector((0, 0.001, 0)), (0.0200, 0.0125, 0.0112), "Nariz", ["Head"], seg=16, anillos=9,
         deformar=lambda q, d: (q[0] * (0.62 + 0.45 * suave(-0.9, 0.5, d.z)), q[1], q[2]))
for s in (1, -1):
    for k_, pts in enumerate((((0.085, -0.160, 0.588), (0.165, -0.100, 0.608), (0.236, -0.030, 0.616)), ((0.100, -0.152, 0.582), (0.186, -0.085, 0.585), (0.252, -0.005, 0.572)),
                              ((0.088, -0.156, 0.572), (0.160, -0.105, 0.560), (0.222, -0.045, 0.532)))):
        pj.tubo(f"Bigote{k_}{'L' if s > 0 else 'R'}", [(a * s, b, c_) for a, b, c_ in pts], [0.0022, 0.0023, 0.0], "Bigote", ["Head"], seg=4, pasos=3)

# ---------------------------------------------------------------- pelo


def sobre_craneo(p, fuera=0.0):
    d = (Vector(p) - C0).normalized()
    q, n = sup_c.rayo(C0 + d * 0.6, -d)
    return q + n * fuera, n


def atras(X, Y, Z):
    return np.clip((Y - 0.04) / 0.05, 0.0, 1.0)


CAP, POLO = (0, 0.066, 0.740), (0, 0.28, 1.0)
c = Campo(((-0.28, -0.22, 0.50), (0.28, 0.30, 0.91)), 0.0042)
c.unir(elipsoide(CAP, (0.194, 0.186, 0.142)), 0.001)
c.tallar(surcos_bola(CAP, POLO, 18, 0.0, 0.5, hondo=0.0085, ancho=0.0070, relleno=0.002, peso=atras))
c.unir(elipsoide((0, 0.040, 0.640), (0.212, 0.150, 0.110)), 0.010)              # casco de abajo
LOCKS = [                                                                       # (puntos, radio, aplastado, separación): mechones de la frente; −x = su derecha
    ([(0.034, -0.130, 0.856), (-0.030, -0.100, 0.872), (-0.095, -0.056, 0.858), (-0.152, 0.000, 0.816), (-0.202, 0.056, 0.762), (-0.222, 0.102, 0.730), (-0.200, 0.150, 0.708)], 0.040, 0.55, 0.004),
    ([(0.038, -0.166, 0.842), (-0.012, -0.150, 0.852), (-0.066, -0.120, 0.836), (-0.128, -0.085, 0.782), (-0.184, -0.030, 0.726), (-0.226, 0.045, 0.680), (-0.234, 0.100, 0.670)], 0.042, 0.50, 0.012),
    ([(0.050, -0.128, 0.858), (0.100, -0.086, 0.858), (0.156, -0.026, 0.820), (0.200, 0.028, 0.772), (0.224, 0.078, 0.726), (0.206, 0.135, 0.704)], 0.040, 0.55, 0.004),
    ([(0.044, -0.166, 0.842), (0.076, -0.148, 0.846), (0.118, -0.110, 0.822), (0.164, -0.060, 0.768), (0.204, -0.005, 0.698), (0.224, 0.045, 0.655), (0.220, 0.088, 0.640)], 0.040, 0.50, 0.012),
]
c.unir(elipsoide((0.010, -0.050, 0.802), (0.110, 0.098, 0.066)), 0.004)          # raya del pelo
for pts, r, ap, fu in LOCKS:
    k = len(pts) - 1
    Q = [sobre_craneo(p, fu * suave(0, 0.2, i / k)) for i, p in enumerate(pts)]
    c.unir(tubo_campo([q for q, _ in Q], [r * (0.42 + 0.58 * suave(0, 0.45, i / k)) * (1 - 0.30 * suave(0.75, 1, i / k)) for i in range(k + 1)], 5, aplana=(Q[k // 2][1], ap)), 0.0025)
BANDAS = [                                                                      # de las sienes al moño, por debajo de las orejas
    ([(0.228, 0.085, 0.735), (0.212, 0.146, 0.705), (0.170, 0.192, 0.672), (0.128, 0.212, 0.648)], 0.036),
    ([(0.234, 0.078, 0.690), (0.214, 0.134, 0.655), (0.170, 0.172, 0.625), (0.125, 0.190, 0.605)], 0.035),
    ([(0.222, 0.070, 0.640), (0.198, 0.122, 0.610), (0.152, 0.154, 0.590), (0.11, 0.165, 0.58)], 0.032),
    ([(0.202, 0.072, 0.590), (0.174, 0.115, 0.570), (0.128, 0.140, 0.558), (0.09, 0.150, 0.555)], 0.028),
    ([(0.168, 0.078, 0.548), (0.135, 0.108, 0.536), (0.085, 0.125, 0.530)], 0.024),
]
for pts, r in BANDAS:
    for s in (1, -1):
        k = len(pts) - 1
        P_ = [Vector((x * s, y, z)) for x, y, z in pts]
        n_ = (P_[len(P_) // 2] - Vector((0, 0.02, 0.62))).normalized()
        c.unir(tubo_campo(P_, [r * (0.75 + 0.25 * suave(0, 0.4, i / k)) for i in range(k + 1)], 4, aplana=(n_, 0.62)), 0.0025)
pelo = c.malla(pj, "Pelo", "Pelo", ["Head"], 4900)
sup_p = Superficie(pj, pelo)
lineas_bola(pj, "Nuca", sup_p, CAP, POLO, 18, "PeloOscuro", ["Head"], 0.0, 0.5, 10.0, 84.0, 11, 0.0040, 0.0024, filtro=lambda q: q.y > 0.07)

# Moño con su trenza.
MC, MR, MP = Vector((0, 0.238, 0.584)), (0.112, 0.092, 0.084), (0.0, 0.50, 0.86)
c = Campo((MC - Vector((0.14, 0.13, 0.12)), MC + Vector((0.14, 0.13, 0.12))), 0.0036)
c.unir(elipsoide(MC, MR), 0.001)
c.tallar(surcos_bola(MC, MP, 13, 0.0, 0.5))
mono = c.malla(pj, "Mono", "Pelo", ["Head"], 1250, simetria=True)
lineas_bola(pj, "MonoL", Superficie(pj, mono), MC, MP, 13, "PeloOscuro", ["Head"], 0.0, 0.5, 14, 130, 11, 0.0042, 0.0026)
eje_t = [Vector((0.126 * math.sin(a), 0.216 + 0.030 * math.cos(a), 0.592 + 0.094 * math.cos(a))) for a in (math.radians(-112 + 224 * k / 44) for k in range(45))]
c = Campo(((-0.18, 0.13, 0.50), (0.18, 0.31, 0.74)), 0.0038)
for h in range(3):
    pts = []
    for k, q in enumerate(eje_t):
        tg = (eje_t[min(k + 1, 44)] - eje_t[max(k - 1, 0)]).normalized()
        u = tg.cross(Vector((0, 1, 0))).normalized()
        v = tg.cross(u)
        a = 2 * math.pi * (k / 44 * 2.6 + h / 3)
        pts.append(q + (u * math.cos(a) + v * math.sin(a)) * 0.0175)
    c.unir(tubo_campo(pts, [0.0170] * 45, 1), 0.002)
c.malla(pj, "Trenza", "Pelo", ["Head"], 1100)

# Líneas del peinado: por los mechones y las bandas.
for i, (pts, w, mat) in enumerate((
        ([(0.028, -0.162, 0.842), (-0.040, -0.140, 0.852), (-0.105, -0.100, 0.828), (-0.165, -0.040, 0.780), (-0.212, 0.030, 0.728), (-0.236, 0.085, 0.695)], 0.0062, "PeloOscuro"),
        ([(0.024, -0.175, 0.842), (-0.030, -0.158, 0.842), (-0.090, -0.125, 0.806), (-0.148, -0.080, 0.752), (-0.202, -0.010, 0.700), (-0.236, 0.055, 0.665)], 0.0040, "PeloOscuro"),
        ([(0.010, -0.165, 0.852), (-0.050, -0.140, 0.850), (-0.112, -0.100, 0.806), (-0.170, -0.045, 0.752), (-0.222, 0.030, 0.700)], 0.0036, "PeloClaro"),
        ([(0.010, -0.135, 0.862), (-0.060, -0.100, 0.866), (-0.130, -0.042, 0.832), (-0.185, 0.020, 0.784)], 0.0040, "PeloOscuro"),
        ([(0.000, -0.150, 0.856), (-0.070, -0.118, 0.856), (-0.135, -0.066, 0.816), (-0.190, -0.002, 0.764)], 0.0036, "PeloClaro"),
        ([(0.052, -0.162, 0.842), (0.096, -0.136, 0.840), (0.145, -0.084, 0.806), (0.187, -0.032, 0.756), (0.218, 0.022, 0.708), (0.234, 0.070, 0.675)], 0.0062, "PeloOscuro"),
        ([(0.058, -0.174, 0.825), (0.098, -0.155, 0.812), (0.143, -0.114, 0.772), (0.183, -0.062, 0.718), (0.214, -0.005, 0.668)], 0.0040, "PeloOscuro"),
        ([(0.064, -0.168, 0.834), (0.106, -0.142, 0.822), (0.152, -0.095, 0.782), (0.192, -0.040, 0.728)], 0.0036, "PeloClaro"),
        ([(0.070, -0.126, 0.858), (0.125, -0.072, 0.842), (0.175, -0.012, 0.798), (0.208, 0.045, 0.754)], 0.0040, "PeloOscuro"),
        ([(0.042, -0.166, 0.848), (0.042, -0.135, 0.868), (0.036, -0.100, 0.876)], 0.0040, "PeloOscuro"))):
    trazo_sobre(pj, f"Linea{i}", sup_p, pts, w, mat, ["Head"], C0, pasos=5, alza=0.0022)
for i, pts in enumerate(([(0.240, 0.085, 0.712), (0.222, 0.150, 0.682), (0.170, 0.202, 0.650), (0.115, 0.228, 0.628)], [(0.240, 0.080, 0.664), (0.215, 0.140, 0.633), (0.160, 0.184, 0.608), (0.11, 0.204, 0.595)],
                         [(0.222, 0.075, 0.615), (0.192, 0.128, 0.590), (0.140, 0.165, 0.574)], [(0.195, 0.080, 0.568), (0.160, 0.120, 0.553), (0.11, 0.148, 0.545)],
                         [(0.228, 0.110, 0.728), (0.200, 0.172, 0.696), (0.150, 0.220, 0.665)])):
    for s in (1, -1):
        trazo_sobre(pj, f"Banda{i}{s}", sup_p, [(x * s, y, z) for x, y, z in pts], 0.0046, "PeloOscuro", ["Head"], C0, pasos=4, alza=0.0026)

for s, l in ((1, "L"), (-1, "R")):
    A, B, T = (Vector((q.x * s, q.y, q.z)) for q in OREJA)
    o = oreja_gato(pj, f"Oreja{l}", A, B, T, "Pelo", "Oreja", [f"Oreja.{l}", "Head"], hondo=0.16, espalda=0.20, curva_a=0.006, curva_b=0.026, canto=0.17, raiz=0.26, punta=0.20, recoge=0.80)
    for k_, (b_, p_, w) in enumerate((((0.088, -0.018, 0.862), (0.150, 0.030, 0.890), 0.036), ((0.104, -0.010, 0.842), (0.160, 0.034, 0.858), 0.032), ((0.084, -0.014, 0.876), (0.122, 0.012, 0.906), 0.024))):
        petalo(pj, f"Pelillo{l}{k_}", (b_[0] * s, b_[1], b_[2]), (p_[0] * s, p_[1], p_[2]), o.normal, w, 0.014, "OrejaPelo", [f"Oreja.{l}", "Head"], raiz=0.7, seg=6, pasos=1)

# ---------------------------------------------------------------- vestido

NP = 16


def tabla(amp, z0, z1):
    """Falda de tablas: paneles redondos con el valle marcado, que crecen hacia el bajo."""
    def f(th, z):
        return 1.0 + amp * suave(z1, z0, z) * (abs(math.sin(math.radians(th * NP / 2))) ** 0.7 - 0.6)
    return f


FALDA = [(0.074, 0, 0, 0.190, 0.181), (0.079, 0, 0, 0.1965, 0.1870), (0.100, 0, 0, 0.1900, 0.1815), (0.150, 0, 0, 0.1735, 0.1660), (0.200, 0, 0, 0.156, 0.149), (0.250, 0, 0, 0.138, 0.131),
         (0.295, 0, 0, 0.121, 0.114), (0.325, 0, 0, 0.112, 0.105)]
ftab = tabla(0.075, 0.08, 0.31)
FH = ["Hips", "Spine", "LeftUpLeg", "RightUpLeg"]
falda = pj.loft("Falda", [(0.120, 0, 0, 0.12, 0.11), (0.080, 0, 0, 0.178, 0.170)] + FALDA, "Vestido", FH, seg=NP * 4, pasos=1, forma=ftab)
sup_f = Superficie(pj, falda)
for k in range(NP):
    t = math.radians(360.0 * k / NP)
    d = Vector((math.sin(t), -math.cos(t), 0))
    pts = [sup_f.rayo(Vector((0, 0, z)) + d * 0.5, -d) for z in (0.080, 0.130, 0.190, 0.250, 0.312)]
    surco(pj, f"Tabla{k}", [q for q, _ in pts], [n for _, n in pts], [0.0062, 0.0054, 0.0046, 0.0036, 0.0022], "VestidoOscuro", FH, 0.0014)
pj.loft("Cuerpo", [(0.318, 0, 0, 0.112, 0.105), (0.36, 0, 0, 0.118, 0.106), (0.395, 0, 0, 0.112, 0.100), (0.425, 0, 0, 0.095, 0.082), (0.435, 0, 0, 0.070, 0.062)], "Vestido", ["Spine", "Spine1"], seg=22, pasos=1)
pj.loft("Cinto", [(0.312, 0, 0, 0.110, 0.103), (0.315, 0, 0, 0.1185, 0.1115), (0.338, 0, 0, 0.1185, 0.1105), (0.341, 0, 0, 0.110, 0.103)], "Cinto", ["Spine", "Hips"], seg=28, pasos=1)
pj.cinta("Costura", [(0, -0.1065, 0.342), (0, -0.1075, 0.37), (0, -0.104, 0.41)], [Vector((0, -1, 0))] * 3, 0.0035, 0.003, "VestidoOscuro", ["Spine", "Spine1"], pasos=1)
pj.tubo("Garganta", [(0, 0.004, 0.400), (0, 0.002, 0.470), (0, 0.0, 0.560)], [0.092, 0.084, 0.080], "Pelaje", ["Neck", "Spine1"], seg=16, pasos=1)

# ---------------------------------------------------------------- chal

RX = [(0.30, 0.226), (0.34, 0.220), (0.364, 0.213), (0.40, 0.199), (0.45, 0.168), (0.48, 0.142), (0.515, 0.112)]
RY = [(0.30, 0.172), (0.34, 0.164), (0.364, 0.157), (0.40, 0.148), (0.45, 0.133), (0.48, 0.120), (0.515, 0.104)]
HEM = [(0, 0.420), (6, 0.412), (14, 0.394), (28, 0.380), (50, 0.372), (90, 0.366), (130, 0.362), (160, 0.351), (180, 0.346)]
CH = ["Spine1", "Spine", "Neck", "LeftArm", "RightArm"]
EJE_CH = Vector((0, 0, 0.42))


def hem(th):
    return interpolar(HEM, abs((th + 180) % 360 - 180))


def chal_p(th, z, fuera=0.0):
    t = math.radians(th)
    onda = 1.0 + 0.012 * suave(0.45, 0.36, z) * math.sin(8 * t)
    return Vector(((interpolar(RX, z) * onda + fuera) * math.sin(t), 0.006 - (interpolar(RY, z) * onda + fuera) * math.cos(t), z))


TH, FILAS = 56, 8
bm = pj.bm
filas = []
for j in range(FILAS):
    s_ = j / (FILAS - 1)
    fila = []
    for k in range(TH):
        th = 360.0 * k / TH - 180
        z1, z0 = hem(th), 0.508 - 0.086 * ((1 - abs(math.sin(math.radians(th)))) if abs(th) < 90 else 0.0) ** 0.85
        fila.append(bm.verts.new(chal_p(th, z0 + (z1 - z0) * s_)))
    filas.append(fila)
caras = [bm.faces.new((filas[j][k], filas[j + 1][k], filas[j + 1][(k + 1) % TH], filas[j][(k + 1) % TH])) for j in range(FILAS - 1) for k in range(TH)]
for f in caras:
    f.normal_update()
if sum(f.normal.dot(Vector((f.calc_center_median().x, f.calc_center_median().y, 0))) for f in caras) < 0:
    bmesh.ops.reverse_faces(bm, faces=caras)
chal = pj._parte("Chal", CH)
pj._cerrar(chal, [v for f in filas for v in f], caras, "Chal", recalcular=False)
pj.engrosar(chal, 0.008)
sup_ch = Superficie(pj, chal)


def en_chal(th, sube):
    return chal_p(th, hem(th) + sube, 0.001)


def rosca(nombre, zb, zf, rx, ry, r, cy, n=28):
    """Vuelta de tela del cuello: baja en pico por delante hasta el nudo."""
    pts, rs = [], []
    for k in range(n):
        t = 2 * math.pi * k / n
        d = max(0.0, math.cos(t))
        pts.append(Vector((rx * math.sin(t) * (1 - 0.06 * d), cy - ry * math.cos(t), zb + (zf - zb) * (1 - abs(math.sin(t)) if d > 0 else 0.0) ** 0.85)))
        rs.append((r * (1 - 0.35 * d ** 4), r * 0.72 * (1 - 0.25 * d ** 4)))
    pj.tubo(nombre, pts, rs, "Chal", ["Spine1", "Neck"], seg=8, pasos=1, cerrado=True, ancho=(0, 0, 1))
    sup = Superficie(pj, pj.partes[-1])
    for s in (1, -1):                                                             # arrugas de la vuelta
        for a0, a1, dz in ((28, 92, 0.004), (100, 165, -0.002)):
            ths_ = [math.radians(a0 + (a1 - a0) * i / 4) for i in range(5)]
            trazo_sobre(pj, f"{nombre}A{s}{a0}", sup, [(s * rx * 1.15 * math.sin(t), cy - ry * 1.15 * math.cos(t), zb + (zf - zb) * (1 - abs(math.sin(t)) if math.cos(t) > 0 else 0.0) ** 0.85 + dz) for t in ths_], 0.0028,
                        "ChalSombra", ["Spine1", "Neck"], Vector((0, cy, 0.46)), pasos=2, alza=0.0012)


rosca("Vuelta1", 0.512, 0.428, 0.106, 0.112, 0.027, 0.008)
rosca("Vuelta2", 0.484, 0.416, 0.134, 0.128, 0.021, 0.008)
pj.forma("Nudo", (0, -0.130, 0.419), (0.020, 0.016, 0.018), "Chal", ["Spine1"], seg=12, anillos=8)

for s in (1, -1):
    trazo_sobre(pj, f"Tallo{s}", sup_ch, [en_chal(s * th, 0.046) for th in range(180, 20, -6)], 0.0050, "Bordado", CH, EJE_CH, pasos=1)
    for i, th in enumerate(range(176, 24, -10)):
        a, b = en_chal(s * th, 0.046), en_chal(s * (th - 4), 0.046)
        d = (b - a).normalized()
        arriba = (en_chal(s * th, 0.066) - a).normalized()
        for k_, sg in enumerate((1, -1)):
            hoja_bordada(pj, f"Hoja{s}{i}{k_}", sup_ch, a + d * (0.0 if sg > 0 else 0.010) + arriba * sg * 0.003, d * 0.95 + arriba * sg, 0.036, 0.0165, "Bordado", CH, EJE_CH)
pj.tubo("Cordon", [chal_p(th, hem(th) + 0.002, -0.001) for th in (360.0 * k / 54 - 180 for k in range(54))], [0.0080] * 54, "Cordon", CH, seg=5, pasos=1, cerrado=True)
ths = [360.0 * k / 60 - 180 for k in range(61)]
pts = [sup_ch.cerca(en_chal(th, 0.016), EJE_CH) for th in ths]
surco(pj, "Filete", [q for q, _ in pts], [n for _, n in pts], [0.0026] * len(pts), "ChalSombra", CH)
for k, th in enumerate([a * s for a in (20, 38, 56, 76, 97, 118, 139, 160) for s in (1, -1)] + [180]):
    q = chal_p(th, hem(th) - 0.004, 0.002)
    ab = (Vector((0, 0, -1)) + Vector((q.x, q.y, 0)).normalized() * 0.14).normalized()
    pj.tubo(f"Borla{k}", [q, q + ab * 0.006, q + ab * 0.014, q + ab * 0.028, q + ab * 0.044, q + ab * 0.056], [0.006, 0.0110, 0.0090, 0.0190, 0.0190, 0.0090], "Borla", CH, seg=9, pasos=1,
            tapas=("plana", "plana"))
    sup_b = Superficie(pj, pj.partes[-1])
    fu = Vector((q.x, q.y, 0)).normalized()
    la = ab.cross(fu).normalized()
    for j in (-1, 1):
        d_ = (fu + la * 0.55 * j).normalized()
        pp = [sup_b.rayo(q + ab * h + d_ * 0.06, -d_) for h in (0.022, 0.030, 0.042, 0.050)]
        pp = [x for x in pp if x[0] is not None]
        if len(pp) >= 3:
            surco(pj, f"BorlaL{k}{j}", [x for x, _ in pp], [n for _, n in pp], [0.0010, 0.0022, 0.0022, 0.0010][:len(pp)], "BorlaSombra", CH, 0.0010)

# ---------------------------------------------------------------- brazos, manos, piernas y cola

for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    esp = Matrix.Scale(-1, 4, Vector((1, 0, 0))) if s < 0 else None

    def m(v, s=s):
        return Vector((v[0] * s, v[1], v[2]))
    pj.tubo(f"Manga{lado}", [m((0.095, 0.008, 0.445)), m((0.134, 0.007, 0.395)), m((0.156, 0.004, 0.345)), m((0.162, 0.003, 0.330))], [0.040, 0.046, 0.0500, 0.0440], "Vestido",
            [f"{lado}Shoulder", f"{lado}Arm", "Spine1"], seg=14, pasos=2, tapas=("redonda", "plana"))
    # Brazo de pelo con el borde en picos sobre los dedos claros.
    c = Campo(((0.10, -0.10, 0.14), (0.27, 0.07, 0.42)), 0.0030)
    c.unir(tubo_campo([(0.140, 0.006, 0.385), (0.160, 0.003, 0.335), (0.180, -0.010, 0.280), (0.192, -0.018, 0.240)], [0.038, 0.037, 0.034, 0.033], 3), 0.005)
    c.unir(elipsoide((0.197, -0.023, 0.222), (0.032, 0.037, 0.034)), 0.012)
    for dy, dz, dx, r in ((-0.052, 0.188, 0.196, 0.0150), (-0.026, 0.180, 0.204, 0.0160), (0.002, 0.186, 0.203, 0.0150)):
        c.unir(tubo_campo([(0.200, -0.023 + (dy + 0.023) * 0.8, 0.222), (dx + 0.004, dy, dz + 0.014), (dx - 0.006, dy, dz)], [r, r, r * 0.96], 3), 0.0032)
    c.unir(tubo_campo([(0.186, -0.046, 0.232), (0.176, -0.058, 0.212), (0.176, -0.054, 0.196)], [0.0140, 0.0135, 0.0130], 2), 0.005)
    brazo = c.malla(pj, f"Brazo{lado}", "Pelaje", [f"{lado}Arm", f"{lado}ForeArm", f"{lado}Hand"], 760, mover=esp)
    sup_m = Superficie(pj, brazo)
    eje_m = m((0.14, -0.14, -1.0)).normalized()
    cm_ = m((0.197, -0.023, 0.216))
    pj.pintar(brazo, "Crema", lambda q: -((q - cm_).dot(eje_m)) + 0.004 * dientes(math.atan2((q - cm_).y, (q - cm_).x * s), 1.4))
    for k_, dy in enumerate((-0.040, -0.012)):                                    # rayas entre los dedos
        trazo_sobre(pj, f"Raya{lado}{k_}", sup_m, [m((0.232, dy + 0.004, 0.208)), m((0.224, dy, 0.192)), m((0.212, dy - 0.001, 0.172))], 0.0034, "PelajeOscuro", [f"{lado}Hand"], m((0.195, -0.023, 0.20)),
                    pasos=3, alza=0.0016, puntas=(0.0, 1.0))
    # Pierna y pie de cuatro dedos claros.
    pj.tubo(f"Pierna{lado}", [m((0.064, 0.010, 0.145)), m((0.064, 0.014, 0.080)), m((0.064, 0.016, 0.030)), m((0.064, 0.016, 0.004))], [0.060, 0.061, 0.063, 0.058], "Pelaje", [f"{lado}UpLeg", f"{lado}Leg", f"{lado}Foot"], seg=14, pasos=1,
            tapas=("plana", "plana"))
    pie = pie_con_dedos(pj, f"Pie{lado}", (s * 0.065, 0.000, 0.022), (0.0570, 0.100, 0.085, 0.040), "Pelaje", [f"{lado}Foot", f"{lado}ToeBase"], fuera=(s, 0, 0), giro=3.0,
                        surcos=(0.52, 0.0, -0.52), hondo=0.010, medio=0.04, seg=18)[0]
    pj.pintar(pie, "Crema", lambda q: 0.046 - q.x + 0.004 * dientes(q.z, 60.0))
    sup_pie = Superficie(pj, pie)
    for k_, dx in enumerate((-0.0275, 0.0, 0.0275)):
        trazo_sobre(pj, f"Dedo{lado}{k_}", sup_pie, [(s * 0.066 + dx, -0.110, 0.010), (s * 0.066 + dx, -0.106, 0.028), (s * 0.066 + dx * 0.95, -0.084, 0.050)], 0.0036, "PelajeOscuro",
                    [f"{lado}Foot", f"{lado}ToeBase"], (s * 0.065, -0.02, 0.01), pasos=2, alza=0.0016, puntas=(1.0, 0.0))

c = Campo(((-0.36, 0.05, 0.0), (0.08, 0.34, 0.32)), 0.0046)
c.unir(tubo_campo(COLA, [0.038, 0.054, 0.068, 0.078, 0.070, 0.038], 4), 0.001)
for k in range(11):                                                               # mechones de la silueta
    a = 2 * math.pi * k / 11
    o_ = Vector((-0.212, 0.186, 0.130)) + Vector((0.066 * math.cos(a), 0.060 * math.sin(a), 0.0))
    c.unir(tubo_campo([(-0.170, 0.200, 0.100), o_, o_ + Vector((-0.016 - 0.010 * math.cos(a), -0.016, 0.062))], [0.034, 0.028, 0.003], 3), 0.005)
c.unir(tubo_campo([(-0.236, 0.162, 0.205), (-0.226, 0.150, 0.250), (-0.206, 0.140, 0.276)], [0.040, 0.024, 0.002], 3), 0.008)
c.suelo(0.010, 0.006)
cola = c.malla(pj, "Cola", "Cola", ["Tail1", "Tail2", "Tail3"], 1250)
sup_t = Superficie(pj, cola)
for k in range(12):                                                               # pelo pintado a lo largo de la cola
    a = 2 * math.pi * k / 12
    pts = [Vector((-0.120, 0.212, 0.092)) + Vector((0, 0.09 * math.sin(a), 0.09 * math.cos(a))), Vector((-0.190, 0.200, 0.112)) + Vector((-0.06 * math.cos(a + 0.5), 0.09 * math.sin(a), 0.09 * math.cos(a))),
           Vector((-0.236, 0.176, 0.170)) + Vector((-0.09 * math.cos(a + 0.4), 0.08 * math.sin(a), 0.05 * math.cos(a)))]
    trazo_sobre(pj, f"ColaL{k}", sup_t, pts, 0.0026, "PelajeOscuro", ["Tail1", "Tail2", "Tail3"], Vector((-0.2, 0.19, 0.13)), pasos=4, alza=0.0024)

# ---------------------------------------------------------------- montaje y clips

rig, malla = pj.construir()
islas_rigidas(malla, "Borla", "Chal")
islas_rigidas(malla, "BorlaSombra", "Chal")
CLIPS = {
    "Reposo": clip_reposo(rig, largo=72, respiro=2.2, cola=8.0, oreja=-14.0, brazos=3.0),
    "Hablar": clip_hablar(rig, largo=52, brazo=0.75),
    "Senalar": clip_senalar(rig, largo=44, alto=50.0, delante=28.0),
    "Caminar": clip_caminar(rig, largo=18, muslo=20.0, brazo=18.0, rebote=0.013, cola=8.0),
}
reposo_rig(rig)

HOJA = {"alto": 1024, "ancho": 1150, "px_por_m": PX, "suelo": SUELO, "centros": {"frente": 238, "tresc": 618, "espalda": 966}, "giros": {"tresc": -90.0}, "fondo": (215, 203, 199)}
estudio = Estudio(luz=2.3, fondo=(215, 203, 199))
bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.78
bpy.context.scene.eevee.taa_render_samples = 48
estudio.vista("//alma.png", 512, 1024, PX, suelo_px=SUELO, giro=0, renderizar=False)
guardar_y_exportar(rig, malla, BLEND, [FBX])

if QUE in ("todo", "hoja"):
    laminas(estudio, rig, "Alma", HOJA_PNG, HOJA, [
        ("cara", 35, 235, 370, 300), ("perfil", 410, 230, 350, 300), ("nuca", 785, 235, 360, 310), ("cuerpo", 30, 515, 370, 325), ("cuerpo_perfil", 435, 515, 320, 325),
        ("espalda", 805, 515, 340, 325), ("mano", 85, 660, 70, 80), ("pies", 150, 780, 175, 60)], REVISION, elevacion={"frente": ELEV, "espalda": ELEV})
if QUE == "todo":
    hoja_de_poses(estudio, rig, [(CLIPS["Reposo"], 36), (CLIPS["Hablar"], 9), (CLIPS["Hablar"], 28), (CLIPS["Senalar"], 16), (CLIPS["Caminar"], 0), (CLIPS["Caminar"], 5)],
                  os.path.join(REVISION, "poses.jpg"), px_por_m=450, columnas=3)
comprobar_fbx(os.path.abspath(FBX))
