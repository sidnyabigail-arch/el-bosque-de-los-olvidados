"""Timo, el inventor (El bosque de los olvidados): sapo chibi de 0,77 m hasta lo alto del cráneo (0,82 con los ojos).

Hoja: Art/Personajes/conceptos/timo-v1.png. Base: personaje_base.py; ayudas: personaje_escultura.py.

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_timo.py -- \
        Art/Personajes/timo/timo_v1.blend Art/Personajes/fbx/Timo.fbx Art/Personajes/timo/revision [todo|hoja|nada]

Medidas (hoja → metros): cráneo en la fila 339 y suelo en la 755 → 540 px/m; eje en la columna 224 de frente, 585 de perfil
(estricto, mirando a la derecha: giro −90) y 978 de espaldas. La hoja mira desde unos 5°. Cabeza de 0,69 m de ancho; ojos
saltones que miran a 43° hacia fuera (mismo ancho de frente y de perfil); tímpanos de cobre en disco; garganta crema; mono
corto azul petróleo con cinturón, medidor en la cadera derecha y bobina en la izquierda; manos y pies de cuatro dedos con
la yema redonda. La hoja no es un plano: la bobina se ve entera de frente y de espaldas; aquí va en el costado.
Sin huesos extra (sin orejas ni cola).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import personaje_base as base  # noqa: E402
from personaje_base import *  # noqa: E402,F401,F403
from personaje_detalles import interpolar  # noqa: E402
from personaje_escultura import *  # noqa: E402,F401,F403

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/timo/timo_v1.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Timo.fbx")
REVISION = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/timo/revision")
QUE = args[3] if len(args) > 3 else "todo"
HOJA_PNG = os.path.join(RAIZ, "Art/Personajes/conceptos/timo-v1.png")
PX, SUELO, ELEV = 540.0, 754, 5.0

escena_vacia()

MATERIALES = {
    "Verde": color("#97842c"), "VerdeClaro": color("#b79b40"), "Mancha": color("#6b642b"), "Crema": color("#f0cba2"), "CremaVerde": color("#b39b3f"),
    "Iris": color("#e8a13a"), "IrisBorde": color("#f3cf95"), "OjoBorde": color("#21150a"), "Pupila": color("#22130a"), "Brillo": (color("#fff3e2"), 0.5),
    "Timpano": color("#bb7640"), "TimpanoDentro": color("#a0602f"), "Boca": color("#3c2c10"), "Parpado": color("#b09a45"),
    "Mono": color("#3f6068"), "MonoClaro": color("#55777d"), "MonoSolapa": color("#48696f"), "MonoOscuro": color("#2c474d"), "Cinto": color("#6f4327"), "CintoOscuro": color("#4d2c18"),
    "Laton": color("#b88a3a"), "LatonOscuro": color("#946a2b"), "Cobre": color("#c14c28"), "CobreClaro": color("#e27a48"), "Esfera": color("#f4dcb8"), "Aguja": color("#c23e2c"),
}
HUESOS = esqueleto_chibi(
    cadera=0.12, columna=0.17, pecho=0.24, cuello=0.31, base_cabeza=0.345, craneo=0.775,
    clavicula=(0.035, 0.305), hombro=(0.125, 0.012, 0.300), codo=(0.185, 0.026, 0.270), muneca=(0.224, 0.036, 0.236),
    fin_mano=(0.266, 0.048, 0.188), pierna_x=0.072, rodilla=(0.072, -0.003, 0.085), tobillo=(0.072, 0.0, 0.040),
    dedos=(0.074, -0.062, 0.018), punta=(0.075, -0.122, 0.018), oreja=None, cola=None)
pj = Personaje("Timo", HUESOS, MATERIALES)
FRENTE = Vector((0, 1, 0))

# ---------------------------------------------------------------- cabeza

c = Campo(((-0.40, -0.40, 0.28), (0.40, 0.32, 0.88)), 0.0052)
c.unir(elipsoide((0, -0.020, 0.512), (0.343, 0.288, 0.190)), 0.001)
c.unir(elipsoide((0, 0.018, 0.600), (0.272, 0.222, 0.172)), 0.06)
for s in (1, -1):
    c.unir(elipsoide((s * 0.166, -0.052, 0.700), (0.110, 0.102, 0.122)), 0.035)
    c.unir(elipsoide((s * 0.260, -0.040, 0.600), (0.085, 0.130, 0.060)), 0.05)


def ejes_ojo(s):
    th = math.radians(36)
    n = Vector((s * math.sin(th), -math.cos(th), 0.04)).normalized()
    u = Vector((-s * math.cos(th), -math.sin(th), 0.0)).normalized()
    v = Vector((0, 0, 1)) - n * n.z
    return Vector((s * 0.188, -0.158, 0.704)), u, v.normalized(), n


for s in (1, -1):                                                             # la cuenca: el ojo asoma entero de frente y de perfil
    E, u, v, n = ejes_ojo(s)
    g_ = Matrix((u, v, n)).transposed().to_4x4()
    c.unir(elipsoide(E - n * 0.034, (0.116, 0.114, 0.044), g_), 0.020)          # borde verde alrededor del ojo
    c.restar(elipsoide(E + n * 0.076, (0.190, 0.175, 0.084), g_), 0.004)
# Morro y labio de abajo, después de vaciar las cuencas para que no los recorten.
c.unir(elipsoide((0, -0.228, 0.532), (0.175, 0.096, 0.056)), 0.05)            # labio de abajo
c.unir(elipsoide((0, -0.222, 0.600), (0.160, 0.112, 0.058)), 0.035)           # morro de arriba: asoma sobre la mandíbula
cabeza = c.malla(pj, "Cabeza", "Verde", ["Head"], 5600, simetria=True)

# Crema: garganta y mejillas (borde medido de perfil); entre las comisuras, la línea de la boca.
PERFIL = dist_poligono(suaviza([(-0.50, 0.560), (-0.14, 0.556), (-0.098, 0.553), (-0.055, 0.536), (0.010, 0.496), (0.058, 0.448),
                                (0.084, 0.407), (0.092, 0.350)], 3, False) + [(0.092, 0.20), (-0.50, 0.20)])
ZC = [(0.0, 0.573), (0.04, 0.578), (0.083, 0.594), (0.096, 0.604), (0.153, 0.590), (0.227, 0.572), (0.280, 0.563), (0.315, 0.553)]


def boca_z(x):
    return interpolar(ZC, abs(x))


def crema(q):
    if q.y < -0.10:
        return q.z - boca_z(q.x)
    return PERFIL(q.y, q.z) + 0.004 * math.sin(40 * q.y)


def manchas(lista, plano):
    def f(q):
        m = 0.05
        for a, b, ra, rb in lista:
            if plano == "lado":
                if abs(q.x) < 0.17:
                    continue
                u, v = q.y - a, q.z - b
            elif plano == "espalda":
                if q.y < 0.02:
                    continue
                u, v = abs(q.x) - a, q.z - b
            else:
                if q.y > 0.0:
                    continue
                u, v = abs(q.x) - a, q.z - b
            m = min(m, (math.hypot(u / ra, v / rb) - 1.0) * min(ra, rb))
        return m
    return f


pintar_fino(pj, cabeza, "Crema", crema, 0.010)
pintar_fino(pj, cabeza, "CremaVerde", manchas([(-0.128, 0.524, 0.030, 0.026), (-0.062, 0.468, 0.040, 0.036)], "lado"), 0.008, sobre="Crema")
_lado = manchas([(0.160, 0.618, 0.027, 0.030), (0.168, 0.520, 0.034, 0.042), (0.110, 0.555, 0.018, 0.016), (0.035, 0.524, 0.015, 0.013), (0.140, 0.457, 0.010, 0.010), (0.112, 0.690, 0.022, 0.018)], "lado")
_esp = manchas([(0.0, 0.722, 0.082, 0.044), (0.110, 0.645, 0.044, 0.032), (0.0, 0.588, 0.043, 0.030), (0.140, 0.705, 0.022, 0.015)], "espalda")
_fre = manchas([(0.0, 0.762, 0.052, 0.034), (0.046, 0.701, 0.012, 0.010)], "frente")
pintar_fino(pj, cabeza, "Mancha", lambda q: min(_lado(q), _esp(q), _fre(q)), 0.008, sobre="Verde")

# Boca, orificios de la nariz y mejilla.
lin = [(-0.092, 0.606)] + [(x, boca_z(x)) for x in (-0.083, -0.065, -0.04, -0.015, 0.015, 0.04, 0.065, 0.083)] + [(0.092, 0.606)]
pj.trazo("Boca", cabeza, lin, [0.002, 0.0056, 0.0062, 0.0062, 0.0062, 0.0062, 0.0062, 0.0062, 0.0056, 0.002], "Boca", ["Head"], Vector((0, 0, 0)), separacion=0.002,
         relieve=0.001)
for s in (1, -1):
    pj.calco(f"Nariz{s}", cabeza, [(s * 0.040 + u, 0.640 + v) for u, v in ovalo(0.0125, 0.0085, 16, -s * 32)], "Boca", ["Head"], Vector((0, 0, 0)), separacion=0.0018,
             escalas=(1.0, 0.5))

# ---------------------------------------------------------------- ojos y tímpanos

for s, l in ((1, "L"), (-1, "R")):
    E, u, v, n = ejes_ojo(s)
    giro = Matrix((u, v, n)).transposed().to_4x4()
    A, B = 0.0985, 0.0955
    def casquete(q, d, k=0.50):
        rr = math.hypot(d.x, d.y)
        z = (0.0985 / k) * (math.sqrt(1 - (rr * k) ** 2) - math.sqrt(1 - k * k)) if d.z > 0 else -0.012 * -d.z
        return (d.x * A, d.y * B, z)
    ojo = pj.forma(f"Ojo{l}", E, (1, 1, 1), "Iris", ["Head"], seg=36, anillos=22, giro=giro, deformar=casquete)
    pj.pintar(ojo, "IrisBorde", lambda q: 0.915 - math.hypot((q.x - 0.004) / A, q.y / B))
    pj.pintar(ojo, "Pupila", lambda q: math.hypot((q.x - 0.040) / 0.0445, (q.y + 0.002) / 0.0500) - 1.0)
    pj.tubo(f"Aro{l}", [E + n * 0.003 + u * (A * 1.02 * math.cos(2 * math.pi * k / 28)) + v * (B * 1.02 * math.sin(2 * math.pi * k / 28)) for k in range(28)],
            [0.0088] * 28, "OjoBorde", ["Head"], seg=6, pasos=1, cerrado=True)
    origen = E + u * 0.046 + v * 0.024
    der = u if s < 0 else -u
    pj.calco(f"Brillo{l}", ojo, ovalo(0.0130, 0.0130, 16), "Brillo", ["Head"], origen + n * 0.2, derecha=der, hacia=-n, separacion=0.0022, escalas=(1.0, 0.5))
    origen2 = E - u * 0.020 + v * 0.034
    pj.calco(f"Reflejo{l}", ojo, ovalo(0.0150, 0.0075, 14), "IrisBorde", ["Head"], origen2 + n * 0.2, derecha=der, hacia=-n, separacion=0.0018, escalas=(1.0, 0.5))
    # Tímpano: disco de cobre con aro y botón.
    nt = Vector((s * 0.955, 0.16, 0.14)).normalized()
    T = Vector((s * 0.318, 0.036, 0.634))
    g = nt.to_track_quat("Z", "Y").to_matrix().to_4x4()
    pj.forma(f"Timpano{l}", T, (0.074, 0.074, 0.026), "Timpano", ["Head"], seg=28, anillos=10, giro=g,
             deformar=lambda q, d: (q[0], q[1], q[2] * (1.0 - 0.35 * suave(0.75, 0.2, math.hypot(d.x, d.y)))))
    ex, ey = g.to_3x3() @ Vector((1, 0, 0)), g.to_3x3() @ Vector((0, 1, 0))
    pj.tubo(f"AroT{l}", [T + nt * 0.013 + ex * (0.064 * math.cos(2 * math.pi * k / 24)) + ey * (0.064 * math.sin(2 * math.pi * k / 24)) for k in range(24)],
            [0.0115] * 24, "Timpano", ["Head"], seg=8, pasos=1, cerrado=True)
    pj.forma(f"TimpanoD{l}", T + nt * 0.0185, (0.053, 0.053, 0.006), "TimpanoDentro", ["Head"], seg=24, anillos=6, giro=g)
    pj.forma(f"TimpanoB{l}", T + nt * 0.024, (0.009, 0.009, 0.006), "Timpano", ["Head"], seg=10, anillos=6, giro=g)

# ---------------------------------------------------------------- mono

MONO = [(0.098, 0, 0.0, 0.110, 0.095), (0.104, 0, 0.0, 0.160, 0.145), (0.124, 0, 0.0, 0.184, 0.168), (0.150, 0, 0.0, 0.191, 0.180), (0.190, 0, 0.0, 0.190, 0.183),
        (0.230, 0, 0.0, 0.184, 0.177), (0.270, 0, 0.0, 0.172, 0.163), (0.310, 0, 0.0, 0.154, 0.145), (0.345, 0, 0.0, 0.120, 0.112)]
mono = pj.loft("Mono", MONO, "Mono", ["Hips", "Spine", "Spine1", "LeftUpLeg", "RightUpLeg"], seg=32, pasos=2)


def punto(th, z, fuera=0.0):
    rx = interpolar([(q[0], q[3]) for q in MONO], z) + fuera
    ry = interpolar([(q[0], q[4]) for q in MONO], z) + fuera
    t = math.radians(th)
    return Vector((rx * math.sin(t), -ry * math.cos(t), z)), Vector((math.sin(t) / rx, -math.cos(t) / ry, 0.0)).normalized()


def banda(nombre, z, fuera, ancho, grueso, mat, huesos, a0=0, a1=360, n=36):
    cerrada = a1 - a0 >= 360
    pts = [punto(a0 + (a1 - a0) * k / n, z, fuera) for k in range(n + (0 if cerrada else 1))]
    return pj.cinta(nombre, [q[0] for q in pts], [q[1] for q in pts], ancho, grueso, mat, huesos, cerrada=cerrada, pasos=1)


def placa(nombre, th, z, contorno, mat, huesos, fuera=0.0, grueso=0.008, sep=0.003):
    """Placa cosida a la superficie del mono, mirando hacia el ángulo `th` (bolsillos, solapas, hebilla)."""
    p0, n0 = punto(th, z)
    der = Vector((0, 0, 1)).cross(n0) if False else n0.cross(Vector((0, 0, 1))) * -1.0
    parte = pj.calco(nombre, mono, contorno, mat, huesos, p0 + n0 * 0.1, derecha=der, hacia=-n0, separacion=sep + grueso, escalas=(1.0, 0.82, 0.5, 0.2))
    pj.engrosar(parte, grueso)
    return p0, n0


def redondo(w, h, r=0.010, n=4):
    out = []
    for qx, qy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        out += [(qx + r * math.cos(math.radians(a0 + 90 * k / (n - 1))), qy + r * math.sin(math.radians(a0 + 90 * k / (n - 1)))) for k in range(n)]
    return out


SOLAPA = [(-0.049, 0.018), (0.049, 0.018), (0.049, -0.006), (0.020, -0.013), (0.0, -0.021), (-0.020, -0.013), (-0.049, -0.006)]


def boton(nombre, th, z, r, fuera, huesos):
    p0, n0 = punto(th, z, fuera)
    pj.forma(nombre, p0, (r, r, r * 0.55), "Laton", huesos, seg=14, anillos=7, giro=n0.to_track_quat("Z", "Y").to_matrix().to_4x4())


for s in (1, -1):
    placa(f"Bolsillo{s}", s * 34, 0.246, redondo(0.090, 0.074), "Mono", ["Spine1", "Spine"], grueso=0.006)
    placa(f"Solapa{s}", s * 34, 0.272, SOLAPA, "MonoSolapa", ["Spine1", "Spine"], grueso=0.013)
    boton(f"BotonP{s}", s * 34, 0.268, 0.0135, 0.014, ["Spine1"])
    # Bolsillo de pierna.
    placa(f"Cargo{s}", s * 72, 0.122, redondo(0.080, 0.056), "Mono", ["Hips", f"{'Left' if s > 0 else 'Right'}UpLeg"], grueso=0.012)
    placa(f"CargoS{s}", s * 72, 0.142, [(a * 0.9, b) for a, b in SOLAPA], "MonoSolapa", ["Hips", f"{'Left' if s > 0 else 'Right'}UpLeg"], grueso=0.018)
    boton(f"BotonC{s}", s * 72, 0.136, 0.0125, 0.020, ["Hips"])
    # Perneras con vuelta.
    lado = "Left" if s > 0 else "Right"
    pj.loft(f"Pernera{lado}", [(0.098, s * 0.078, 0, 0.05, 0.05), (0.078, s * 0.078, 0, 0.074, 0.092), (0.0565, s * 0.0795, 0, 0.077, 0.098), (0.0545, s * 0.0795, 0, 0.081, 0.103),
                              (0.057, s * 0.0795, 0, 0.0845, 0.107), (0.076, s * 0.080, 0, 0.0855, 0.111), (0.080, s * 0.080, 0, 0.083, 0.108), (0.104, s * 0.084, 0, 0.091, 0.132),
                              (0.140, s * 0.088, 0, 0.094, 0.150)], "Mono", ["Hips", f"{lado}UpLeg", f"{lado}Leg"], seg=20, pasos=1)
banda("Cinto", 0.180, 0.006, 0.046, 0.012, "Cinto", ["Hips", "Spine"], n=40)
for k, a in enumerate((-60, 62, 118, -118, 162, -162)):
    p0, n0 = punto(a, 0.180, 0.015)
    pj.cinta(f"Trabilla{k}", [p0 + Vector((0, 0, dz)) - n0 * (0.008 if abs(dz) > 0.03 else 0) for dz in (-0.034, -0.026, 0, 0.026, 0.034)], [n0] * 5, 0.018, 0.006, "Mono", ["Hips", "Spine"], pasos=1)
# Hebilla: marco de latón y pasador.
p0, n0 = punto(0, 0.180, 0.018)
marco_h = [p0 + Vector((x, 0.012 * (x / 0.045) ** 2, z)) for x, z in ((-0.043, -0.028), (0, -0.0295), (0.043, -0.028), (0.0445, 0), (0.043, 0.028), (0, 0.0295), (-0.043, 0.028), (-0.0445, 0))]
pj.cinta("Hebilla", marco_h, [Vector((0, -1, 0))] * 8, 0.011, 0.011, "Laton", ["Hips", "Spine"], cerrada=True, pasos=2)
pj.tubo("Pasador", [p0 + Vector((-0.044, 0.006, 0)), p0 + Vector((-0.02, -0.004, 0))], [0.0045, 0.0045], "Laton", ["Hips", "Spine"], seg=8, pasos=1)
# Tapeta y botón de arriba.
placa("Tapeta", 0, 0.245, redondo(0.030, 0.115, 0.004), "Mono", ["Spine", "Spine1"], grueso=0.005)
boton("BotonA", 0, 0.268, 0.0120, 0.008, ["Spine1"])
# Escote crema, cuello de camisa y sus dos picos.
pj.calco("Escote", mono, [(-0.085, 0.345), (0.085, 0.345), (0.045, 0.322), (0.0, 0.287), (-0.045, 0.322)], "Crema", ["Spine1", "Neck"], Vector((0, 0, 0)), separacion=0.003,
         escalas=(1.0, 0.6, 0.2))
cuello = pj.loft("Cuello", [(0.283, 0, 0.004, 0.196, 0.186), (0.300, 0, 0.004, 0.190, 0.180), (0.330, 0, 0.004, 0.172, 0.160), (0.352, 0, 0.004, 0.150, 0.138)], "Mono",
                 ["Spine1", "Neck"], seg=40, pasos=1, arco=lambda z: (46, 314))
pj.engrosar(cuello, 0.011)
for s in (1, -1):
    for nombre, pts, sep in (("SolapaA", [(0.172, 0.358), (0.176, 0.322), (0.148, 0.296), (0.104, 0.290), (0.068, 0.326), (0.070, 0.358)], 0.016),
                             ("SolapaB", [(0.072, 0.350), (0.066, 0.318), (0.054, 0.300), (0.004, 0.276), (0.002, 0.288), (0.030, 0.318), (0.050, 0.350)], 0.012)):
        b_ = pj.calco(f"{nombre}{s}", mono, [(s * a, b) for a, b in pts], "MonoSolapa", ["Spine1", "Neck"], Vector((0, 0, 0)), separacion=sep, escalas=(1.0, 0.8, 0.5, 0.2))
        pj.engrosar(b_, 0.008)
for s in (1, -1):
    lado = "Left" if s > 0 else "Right"

    def m(v, s=s):
        return Vector((v[0] * s, v[1], v[2]))
    pj.tubo(f"Manga{lado}", [m((0.085, 0.006, 0.312)), m((0.135, 0.012, 0.300)), m((0.180, 0.024, 0.278))], [0.048, 0.056, 0.053], "Mono",
            [f"{lado}Shoulder", f"{lado}Arm", "Spine1"], seg=16, pasos=3)
    eje = m((0.040, 0.012, -0.036)).normalized()
    cp = m((0.193, 0.028, 0.266))
    pj.tubo(f"Vuelta{lado}", [cp - eje * 0.026, cp - eje * 0.021, cp, cp + eje * 0.018, cp + eje * 0.022], [0.048, 0.0565, 0.0590, 0.0575, 0.046], "MonoClaro",
            [f"{lado}Arm", f"{lado}ForeArm"], seg=16, pasos=1, tapas=("plana", "plana"))
    # Antebrazo y mano palmeada: cuatro dedos largos con la yema redonda.
    ca = Campo(((0.16, -0.05, 0.10), (0.37, 0.16, 0.31)), 0.0028)
    ca.unir(tubo_campo([(0.198, 0.030, 0.262), (0.224, 0.037, 0.236), (0.244, 0.042, 0.216)], [0.036, 0.034, 0.036]), 0.01)
    ca.unir(elipsoide((0.250, 0.044, 0.208), (0.034, 0.044, 0.034)), 0.016)
    for (x1, y1, z1), (x2, y2, z2) in (((0.280, 0.082, 0.222), (0.314, 0.100, 0.222)), ((0.280, 0.064, 0.196), (0.304, 0.080, 0.170)),
                                       ((0.262, 0.038, 0.180), (0.270, 0.044, 0.143)), ((0.240, 0.018, 0.184), (0.226, 0.002, 0.152))):
        ca.unir(tubo_campo([(0.252, 0.046, 0.206), (x1, y1, z1), (x2, y2, z2)], [0.018, 0.0165, 0.0170], 4), 0.011)
        ca.unir(elipsoide((x2, y2, z2), (0.0198, 0.0198, 0.0198)), 0.008)
    mano = ca.malla(pj, f"Mano{lado}", "VerdeClaro", [f"{lado}ForeArm", f"{lado}Hand"], 1000, mover=Matrix.Scale(-1, 4, Vector((1, 0, 0))) if s < 0 else None)
    pj.pintar(mano, "Verde", lambda q, s=s: min((q - m(t)).length - r for t, r in (((0.214, 0.000, 0.252), 0.012), ((0.234, 0.004, 0.236), 0.013), ((0.222, 0.030, 0.270), 0.016),
                                                                                  ((0.240, 0.020, 0.252), 0.010), ((0.205, 0.058, 0.232), 0.013))))
    # Pie: empeine y cuatro dedos gordos.
    cf = Campo(((0.0, -0.16, -0.02), (0.16, 0.13, 0.13)), 0.0034)
    cf.unir(tubo_campo([(0.073, 0.010, 0.110), (0.073, 0.012, 0.045)], [0.058, 0.060]), 0.01)
    cf.unir(elipsoide((0.074, 0.010, 0.026), (0.064, 0.094, 0.048)), 0.03)
    for x, y, r in ((0.024, -0.092, 0.0215), (0.060, -0.106, 0.0235), (0.098, -0.098, 0.0235), (0.129, -0.070, 0.0205)):
        cf.unir(tubo_campo([(0.074 + (x - 0.074) * 0.75, -0.03, 0.030), (x, y, 0.024)], [r * 0.95, r], 2), 0.0045)
    cf.suelo(0.0, 0.004)
    cf.malla(pj, f"Pie{lado}", "VerdeClaro", [f"{lado}Leg", f"{lado}Foot", f"{lado}ToeBase"], 950, mover=Matrix.Scale(-1, 4, Vector((1, 0, 0))) if s < 0 else None)

# ---------------------------------------------------------------- medidor y bobina

pm, nm = punto(-41, 0.160, 0.036)
gm = nm.to_track_quat("Z", "Y").to_matrix()
um = Vector((0, 0, 1)).cross(nm).normalized()
H_ = ["Hips", "Spine"]
pj.tubo("Medidor", [pm - nm * 0.018, pm - nm * 0.014, pm + nm * 0.006, pm + nm * 0.012], [0.046, 0.053, 0.054, 0.049], "Laton", H_, seg=28, pasos=1, tapas=("plana", "plana"))
pj.tubo("MedidorCara", [pm + nm * 0.010, pm + nm * 0.0135], [0.0425, 0.0425], "Esfera", H_, seg=28, pasos=1, tapas=("plana", "plana"))
for k in range(12):
    a = 2 * math.pi * k / 12
    d = um * math.sin(a) + Vector((0, 0, 1)) * math.cos(a)
    lar = 0.008 if k % 3 else 0.011
    pj.cinta(f"Marca{k}", [pm + nm * 0.0142 + d * (0.037 - lar), pm + nm * 0.0142 + d * 0.037], [nm] * 2, 0.0022, 0.0014, "CintoOscuro", H_, pasos=1)
d = (um * 0.62 + Vector((0, 0, 1)) * 0.78).normalized()
if d.dot(um) > 0:
    d = d
pj.mechon("Aguja", pm + nm * 0.016 - d * 0.014, d, 0.046, 0.0065, 0.003, "Aguja", H_, ancho_dir=d.cross(nm))
pj.forma("AgujaC", pm + nm * 0.016, (0.0075, 0.0075, 0.005), "Aguja", H_, seg=10, anillos=6, giro=gm.to_4x4())
pj.tubo("MedidorCuello", [pm + Vector((0, 0, 0.049)), pm + Vector((0, 0, 0.064))], [0.0085, 0.0085], "Laton", H_, seg=10, pasos=1)
pj.tubo("MedidorAnilla", [pm + Vector((0, 0, 0.076)) + um * (0.013 * math.cos(2 * math.pi * k / 12)) + Vector((0, 0, 0.013 * math.sin(2 * math.pi * k / 12))) for k in range(12)],
        [0.0042] * 12, "Laton", H_, seg=6, pasos=1, cerrado=True)
pb, nb = punto(59, 0.168, 0.036)
Z1 = Vector((0, 0, 1))
pj.tubo("Bobina", [pb - Z1 * 0.030, pb + Z1 * 0.030], [0.029, 0.029], "Cobre", H_, seg=18, pasos=1, tapas=("plana", "plana"))
for k in range(7):
    z = -0.0255 + 0.0085 * k
    pj.tubo(f"Hilo{k}", [pb + Z1 * z + Vector((0.0295 * math.cos(2 * math.pi * j / 16), 0.0295 * math.sin(2 * math.pi * j / 16), 0)) for j in range(16)], [0.0040] * 16,
            "CobreClaro" if k % 2 else "Cobre", H_, seg=4, pasos=1, cerrado=True)
for z, r in ((0.034, 0.041), (-0.034, 0.041)):
    pj.tubo(f"Brida{z}", [pb + Z1 * (z - 0.007), pb + Z1 * (z - 0.005), pb + Z1 * (z + 0.005), pb + Z1 * (z + 0.007)], [r * 0.93, r, r, r * 0.93], "Laton", H_, seg=20, pasos=1,
            tapas=("plana", "plana"))
for z, r in ((0.050, 0.0125), (-0.048, 0.0125)):
    pj.forma(f"Perilla{z}", pb + Z1 * z, (r, r, r), "LatonOscuro", H_, seg=12, anillos=8)
pj.cinta("BobinaLazo", [pb - nb * 0.030 + Z1 * dz for dz in (-0.03, 0.0, 0.03)], [nb] * 3, 0.030, 0.022, "CintoOscuro", H_, pasos=1)

# ---------------------------------------------------------------- montaje y clips

rig, malla = pj.construir()
CLIPS = {
    "Reposo": clip_reposo(rig, largo=72, respiro=2.4, brazos=4.0),
    "Hablar": clip_hablar(rig, largo=48, brazo=0.75),
    "Senalar": clip_senalar(rig, largo=44, alto=50.0, delante=30.0),
    "Caminar": clip_caminar(rig, largo=18, muslo=20.0, brazo=16.0, rebote=0.014),
}
reposo_rig(rig)

HOJA = {"alto": 1024, "ancho": 1170, "px_por_m": PX, "suelo": SUELO, "centros": {"frente": 224, "tresc": 585, "espalda": 978},
        "giros": {"tresc": -90.0}, "fondo": (215, 204, 200)}
estudio = Estudio(luz=2.3, fondo=(215, 204, 200))
bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.78
bpy.context.scene.eevee.taa_render_samples = 48
estudio.vista("//timo.png", 512, 1024, PX, suelo_px=SUELO, giro=0, renderizar=False)
guardar_y_exportar(rig, malla, BLEND, [FBX])

if QUE in ("todo", "hoja"):
    laminas(estudio, rig, "Timo", HOJA_PNG, HOJA, [
        ("cara", 30, 300, 390, 290), ("perfil", 430, 290, 340, 300), ("cuerpo", 45, 560, 360, 205), ("cuerpo_perfil", 470, 560, 240, 205),
        ("espalda", 790, 310, 380, 280), ("cuerpo_espalda", 805, 560, 345, 205), ("mano", 50, 590, 90, 95), ("pies", 145, 710, 165, 55)],
        REVISION, elevacion={"frente": ELEV, "espalda": ELEV})
if QUE == "todo":
    hoja_de_poses(estudio, rig, [(CLIPS["Reposo"], 36), (CLIPS["Hablar"], 9), (CLIPS["Hablar"], 28), (CLIPS["Senalar"], 16), (CLIPS["Caminar"], 0), (CLIPS["Caminar"], 5)],
                  os.path.join(REVISION, "poses.jpg"), px_por_m=480, columnas=3)
comprobar_fbx(os.path.abspath(FBX))
