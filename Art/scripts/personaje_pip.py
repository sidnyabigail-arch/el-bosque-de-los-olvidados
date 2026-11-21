"""Pip, el niño conejo (El bosque de los olvidados, H8): 0,60 m hasta lo alto del cráneo, chibi.

Hoja de concepto aprobada: Art/Personajes/conceptos/pip-v1.png. Base común: Art/scripts/personaje_base.py
(receta en Art/Personajes/LEEME.md; primer personaje hecho con ella: personaje_mora.py).

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_pip.py -- \
        Art/Personajes/pip/pip_v1.blend Art/Personajes/fbx/Pip.fbx Art/Personajes/pip/vistas [todo|hoja|nada]

Deja también `Art/Personajes/fbx/Carrete.fbx` (el carrete solo, con el origen en su base) junto a Pip.fbx.

Medidas tomadas de la hoja (vista de frente: cráneo en la fila 274 sin el copete, suelo en la 942 → 1113 px/m con
0,60 m hasta lo alto del cráneo; eje en la columna 196 de frente, 582 en tres cuartos y 986 de espaldas):
- cabeza de 0,35 a 0,60 m: 0,28 m de ancho (0,30 con los mechones de las mejillas) y más ancha abajo (z 0,40–0,45)
  que arriba: bollo de fondo casi plano; ojos a 0,473 m y ±0,066 m, de 0,070 × 0,084 m (iris 0,040 × 0,066);
  cejas finas a 0,53–0,555 m; nariz a 0,442 m (0,030 × 0,018); boca abierta de 0,372 a 0,418 m, 0,054 de ancho;
  cara crema de los ojos a la barbilla (±60° alrededor del frente); dos mechones por mejilla a 0,43 y 0,405 m;
- oreja derecha (−X) de pie: punta a 0,783 m, 0,113 m de ancho a 0,65–0,68 m, interior rosado de 0,063 m de 0,565
  a 0,75 m; oreja izquierda (+X) DOBLADA: sube del cráneo hasta 0,65 m y cae hacia fuera hasta x 0,165 y z 0,52,
  enseñando el pelo por delante y el rosa solo bajo el pliegue (así en el frente, los tres cuartos y el primer
  plano; de espaldas la hoja también la pinta beis);
- camisa de 0,15 a 0,35 m con manga corta hasta 0,265 m; peto con babero de 0,20 a 0,30 m y 0,11 m de ancho,
  botones de 0,027 m a ±0,038 y 0,287 m, tirantes de 0,024 m; pantalón corto con vuelta de 0,098 a 0,15 m y 0,21 m
  de ancho; piernas de 0,075 m de ancho; pies de 0,11 × 0,14 m y 0,06 de alto con tres surcos; rabo redondo de
  0,06 m a 0,17 m de altura;
- carrete de 0,082 m de diámetro y 0,082 m de alto, en las manos delante de la cintura (centro a 0,22 m); cinta
  violeta con lazo en la muñeca izquierda (a la derecha de la imagen de frente).
La hoja no es un plano: de frente la cabeza ya mira unos 15° hacia la derecha de la imagen y los dos iris miran
hacia allí. El modelo tiene la cara simétrica y la mirada al frente (iris hacia la nariz, como Mora); para la
comparación, la vista de frente gira la cabeza como la hoja.
"""

import copy
import math
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from personaje_base import *  # noqa: E402,F401,F403
from personaje_base import _giro_local, _guardar, _leer, _sobre_fondo  # noqa: E402

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/pip/pip_v1.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Pip.fbx")
VISTAS = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/pip/vistas")
QUE = args[3] if len(args) > 3 else "todo"
FBX_CARRETE = os.path.join(os.path.dirname(os.path.abspath(FBX)), "Carrete.fbx")
HOJA_PNG = os.path.join(RAIZ, "Art/Personajes/conceptos/pip-v1.png")
GATO_BLEND = os.path.join(RAIZ, "Art/Gato/gato_animaciones.blend")
MORA_BLEND = os.path.join(RAIZ, "Art/Personajes/mora/mora_v1.blend")

escena_vacia()

# ---------------------------------------------------------------- materiales (colores de la hoja, sRGB)

MATERIALES = {
    "Pelaje": color("#dcad86"),        # beis claro
    "PelajeSombra": color("#b48a66"),  # surcos entre los dedos de los pies
    "PelajeClaro": color("#e8c7a3"),   # crema: cara de los ojos a la barbilla, hocico, rabo
    "OrejaDentro": color("#d48a69"),   # rosado del interior de las orejas
    "Ojos": color("#f1d9bd"),          # blanco del ojo (cálido)
    "Iris": color("#563727"),
    "Brillo": (color("#ffffff"), 0.6),
    "Pestanas": color("#4b2f21"),      # contorno de los ojos, cejas y surco del hocico
    "Nariz": color("#7c4e35"),
    "Boca": color("#6c3a27"),          # dentro de la boca
    "Lengua": color("#c97c5c"),
    "Camisa": color("#e6cba8"),
    "Peto": color("#876944"),          # marrón verdoso apagado
    "Boton": color("#c68d56"),
}
VIOLETA = color("#9353a0")
MAT_CARRETE = {"Madera": color("#b97f55"), "MaderaOscura": color("#6a4128"), "Violeta": VIOLETA}
MAT_CINTA = {"Violeta": VIOLETA}

# ---------------------------------------------------------------- esqueleto (el del gato, con las medidas de Pip)

HUESOS = esqueleto_chibi(
    cadera=0.14, columna=0.185, pecho=0.245, cuello=0.31, base_cabeza=0.35, craneo=0.60,
    clavicula=(0.02, 0.30), hombro=(0.072, 0.0, 0.298), codo=(0.106, -0.004, 0.236),
    muneca=(0.135, -0.012, 0.178), fin_mano=(0.146, -0.016, 0.13),
    pierna_x=0.047, rodilla=(0.048, -0.004, 0.092), tobillo=(0.049, 0.0, 0.045),
    dedos=(0.052, -0.035, 0.014), punta=(0.054, -0.078, 0.014),
    oreja=((0.06, 0.012, 0.56), (0.07, 0.006, 0.66)),
    cola=((0.0, 0.066, 0.168), (-0.004, 0.088, 0.17), (-0.007, 0.104, 0.172), (-0.008, 0.115, 0.172)),
)
# Orejas largas: un hueso más en cada una, hijo de Oreja.L/R (las posiciones se fijan al hacer las orejas).
HUESOS["OrejaPunta.L"] = (HUESOS["Oreja.L"][1], (0.15, 0.0, 0.52), "Oreja.L")
HUESOS["OrejaPunta.R"] = (HUESOS["Oreja.R"][1], (-0.075, 0.006, 0.78), "Oreja.R")

pj = Personaje("Pip", HUESOS, MATERIALES)
FRENTE = Vector((0, 1, 0))     # proyectar desde delante: hacia +Y
DERECHA = Vector((1, 0, 0))    # u de la imagen de frente = +X (izquierda de Pip)


# ---------------------------------------------------------------- utilidades propias (candidatas a la base)


def tubo_ancho(p, nombre, puntos, radios, anchos, mat, huesos, seg=12, pasos=4, tapas=("redonda", "redonda"),
               deformar=None, matriz=None, tapa_k=0.85):
    """Como Personaje.tubo, pero con un `ancho` por punto (se interpola): la sección puede girar a lo largo. Guarda
    en la parte la curva y, por vértice, su posición a lo largo (t de 0 a 1) para pintar o doblar después."""
    P = curva(puntos, pasos)
    rs = [r if isinstance(r, (tuple, list)) else (r, r) for r in radios]
    RX = curva([r[0] for r in rs], pasos)
    RY = curva([r[1] for r in rs], pasos)
    A = curva([Vector(a) for a in anchos], pasos)
    n = len(P)
    T = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
    L = [0.0]
    for i in range(1, n):
        L.append(L[-1] + (P[i] - P[i - 1]).length)
    total = L[-1] or 1.0
    X = []
    for i in range(n):
        x = A[i] - T[i] * A[i].dot(T[i])
        if x.length < 1e-8:
            x = X[-1] if X else T[i].orthogonal()
        X.append(x.normalized())
    bm = p.bm

    def anillo(c, xa, ya, rx, ry, tpar):
        if rx < 1e-5 and ry < 1e-5:
            return [bm.verts.new(c)]
        out = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            dx, dy = math.cos(a) * rx, math.sin(a) * ry
            if deformar:
                ox, oy = deformar(tpar, a)
                dx, dy = dx + ox, dy + oy
            out.append(bm.verts.new(c + xa * dx + ya * dy))
        return out

    rings = [anillo(P[i], X[i], T[i].cross(X[i]), RX[i], RY[i], L[i] / total) for i in range(n)]
    for extremo in (0, 1):
        i = 0 if extremo == 0 else n - 1
        if len(rings[i]) == 1 or tapas[extremo] != "redonda":
            continue
        signo = -1.0 if extremo == 0 else 1.0
        r = (RX[i] + RY[i]) / 2
        extra = []
        for phi in (35.0, 62.0):
            f = math.radians(phi)
            c = P[i] + T[i] * signo * r * math.sin(f) * tapa_k
            extra.append(anillo(c, X[i], T[i].cross(X[i]), RX[i] * math.cos(f), RY[i] * math.cos(f), float(extremo)))
        extra.append([bm.verts.new(P[i] + T[i] * signo * r * tapa_k)])
        rings = (list(reversed(extra)) + rings) if extremo == 0 else (rings + extra)
    caras = []
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            quad = []
            for v in (r0[k % len(r0)], r0[j % len(r0)], r1[j % len(r1)], r1[k % len(r1)]):
                if v not in quad:
                    quad.append(v)
            if len(quad) >= 3:
                try:
                    caras.append(bm.faces.new(quad))
                except ValueError:
                    pass
    for extremo in (0, -1):
        ring = rings[extremo]
        if len(ring) >= 3:
            try:
                caras.append(bm.faces.new(ring if extremo == -1 else list(reversed(ring))))
            except ValueError:
                pass
    parte = p._parte(nombre, huesos, matriz)
    parte.curva = P
    return p._cerrar(parte, [v for ring in rings for v in ring], caras, mat)


def objeto_suelto(p, nombre):
    """Malla aparte (sin pesos ni esqueleto) con los materiales por clave de `p`: el carrete y la cinta."""
    p.informe()
    usados = sorted({f.material_index for f in p.bm.faces})
    claves = list(p.materiales)
    nuevo = {old: k for k, old in enumerate(usados)}
    for f in p.bm.faces:
        f.material_index = nuevo[f.material_index]
    mesh = bpy.data.meshes.new(nombre)
    p.bm.to_mesh(mesh)
    p.bm.free()
    ob = bpy.data.objects.new(nombre, mesh)
    bpy.context.scene.collection.objects.link(ob)
    for old in usados:
        clave = claves[old]
        col, brillo = p.materiales[clave]
        mat = bpy.data.materials.get(clave) or bpy.data.materials.new(clave)
        mat.diffuse_color = (*col, 1.0)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.75
        mesh.materials.append(mat)
    tris = sum(len(q.vertices) - 2 for q in mesh.polygons)
    print(f"[objeto] {nombre}: {tris} triángulos, materiales {[m.name for m in mesh.materials]}")
    return ob


def fijar_pose(rig, pose):
    """Pone una pose {hueso: {eje: grados}} (convenio de la base) sin acción, para medir o renderizar."""
    if rig.animation_data:
        rig.animation_data.action = None
    for b in rig.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
        b.location = Vector()
    for n, g in pose.items():
        if n == "loc":
            hips = rig.pose.bones["Hips"]
            hips.location = hips.bone.matrix_local.to_quaternion().inverted() @ Vector(g)
            continue
        if n in rig.pose.bones:
            rig.pose.bones[n].rotation_quaternion = _giro_local(rig.pose.bones[n], g)
    bpy.context.view_layer.update()


def alcanzar(rig, base, variables, coste, pasos=(16.0, 8.0, 4.0, 2.0, 1.0, 0.5), vueltas=30, regular=2e-4):
    """IK sencilla por descenso de coordenadas: ajusta los grados de `variables` [(hueso, eje)] sobre la pose
    `base` hasta minimizar `coste(rig)` (+ un poco de la suma de cuadrados de los ángulos, para poses naturales).
    Devuelve la pose resultante."""
    vals = {v: base.get(v[0], {}).get(v[1], 0.0) for v in variables}

    def pose_de(vs):
        pz = copy.deepcopy(base)
        for (b, e), g in vs.items():
            pz.setdefault(b, {})[e] = round(g, 2)
        return pz

    def evaluar(vs):
        fijar_pose(rig, pose_de(vs))
        return coste(rig) + regular * sum(g * g for g in vs.values())

    mejor = evaluar(vals)
    for paso in pasos:
        for _ in range(vueltas):
            mejora = False
            for v in variables:
                for sg in (1.0, -1.0):
                    prueba = dict(vals)
                    prueba[v] += sg * paso
                    c = evaluar(prueba)
                    if c < mejor - 1e-9:
                        mejor, vals, mejora = c, prueba, True
                        break
            if not mejora:
                break
    pose = pose_de(vals)
    fijar_pose(rig, pose)
    print(f"[ik] coste {mejor:.4f}")
    return pose


def mezclar(a, b, t):
    """Pose intermedia (grados interpolados eje a eje; vale para ángulos moderados)."""
    out = {}
    for h in set(a) | set(b):
        if h == "loc":
            va, vb = Vector(a.get(h, (0, 0, 0))), Vector(b.get(h, (0, 0, 0)))
            out[h] = tuple(va.lerp(vb, t))
            continue
        ga, gb = a.get(h, {}), b.get(h, {})
        out[h] = {e: ga.get(e, 0.0) * (1 - t) + gb.get(e, 0.0) * t for e in set(ga) | set(gb)}
    return out


def unir(*poses):
    """Junta poses; las de la derecha mandan hueso a hueso (eje a eje)."""
    out = {}
    for pz in poses:
        for h, v in pz.items():
            if h == "loc":
                out[h] = v
            else:
                out.setdefault(h, {}).update(v)
    return out


def anadir_claves(rig, act, claves):
    """Añade claves {fotograma: pose} a una acción ya hecha (huesos que la función de la base no anima)."""
    rig.animation_data_create()
    rig.animation_data.action = act
    if hasattr(rig.animation_data, "action_slot") and rig.animation_data.action_slot is None and len(act.slots):
        rig.animation_data.action_slot = act.slots[0]
    previo = {}
    for f in sorted(claves):
        for n, g in claves[f].items():
            b = rig.pose.bones[n]
            b.rotation_mode = "QUATERNION"
            q = _giro_local(b, g)
            if n in previo and previo[n].dot(q) < 0:
                q.negate()
            previo[n] = q
            b.rotation_quaternion = q
            b.keyframe_insert("rotation_quaternion", frame=f, group=n)
    return act


def rebote_orejas(largo, periodo, desfase, amp_doblada, amp_tiesa, paso=1.5):
    """Rebote de las puntas de las orejas en bucle (periodo que divide a `largo`): la doblada sube y baja (Y), la
    de pie se cimbrea hacia delante y atrás (X), con retraso respecto al cuerpo."""
    claves = {}
    f = 0.0
    while f <= largo + 1e-6:
        c = math.cos(2 * math.pi * (f - desfase) / periodo)
        claves[round(f, 2)] = {"OrejaPunta.L": {"Y": amp_doblada * c}, "OrejaPunta.R": {"X": amp_tiesa * c}}
        f += paso
    return claves


# ---------------------------------------------------------------- cabeza

CAB_C = Vector((0.0, 0.008, 0.432))
CAB_A, CAB_P, CAB_ARRIBA, CAB_ABAJO = 0.141, 0.127, 0.168, 0.084
ANILLOS = 30
DZ_MECHON = (0.0, -math.cos(math.pi * 13 / ANILLOS))   # anillos 15 (ecuador, z 0,432) y 17 (z 0,403)


def cabeza_def(q, d):
    """Bola con la mitad de abajo en superelipse (fondo casi plano y mofletes anchos), cara algo plana, bulto del
    hocico, dos mechones en cada mejilla (en anillos de vértices, para que hagan pico) y nuca llena."""
    h = math.hypot(d.x, d.y)
    if d.z >= 0:
        esc, z = 1.0, CAB_ARRIBA * d.z
    else:
        esc = (h ** (2 / 3)) / h if h > 1e-9 else 0.0
        z = -CAB_ABAJO * (-d.z) ** (2 / 3)
    x, y = CAB_A * d.x * esc, CAB_P * d.y * esc
    delante = max(0.0, -d.y)
    # Cara algo plana por delante, sobre todo a la altura de los ojos.
    y *= 1.0 - 0.13 * delante ** 2 * campana(d.z, 0.1, 0.55)
    # Bulto del hocico, bajo y corto.
    y -= 0.010 * delante ** 6 * campana(d.x, 0.0, 0.24) * campana(d.z, -0.1, 0.22)
    # Mechones de las mejillas: crestas horizontales en el lateral, algo hacia atrás.
    lado = abs(d.x)
    for dz0, alto in zip(DZ_MECHON, (0.016, 0.013)):
        f = max(0.0, 1.0 - abs(d.z - dz0) / 0.1) ** 1.4
        x += math.copysign(alto * f * lado ** 8 * campana(d.y, 0.08, 0.4), d.x)
    # Nuca llena.
    y *= 1.0 + 0.05 * max(0.0, d.y)
    return (x, y, z)


cabeza = pj.forma("Cabeza", CAB_C, (1.0, 1.0, 1.0), "Pelaje", ["Head"], seg=40, anillos=ANILLOS, deformar=cabeza_def)


def crema_cara(q):
    """Cara crema: de los ojos a la barbilla, ±60° alrededor del frente, con las esquinas redondeadas."""
    az = math.degrees(math.atan2(q.x, -q.y))
    zt = -0.013 + 0.014 * campana(az, 0.0, 30.0)
    zb = -0.081
    zc, hz = (zt + zb) / 2, (zt - zb) / 2
    return ((abs(az) / 74.0) ** 4 + ((q.z - zc) / hz) ** 4) ** 0.25 - 1.0


pj.pintar(cabeza, "PelajeClaro", crema_cara)

# Copete: dos mechones gruesos en lo alto, entre las orejas.
for i, (base, dirc, largo, anch) in enumerate((((-0.004, 0.004, 0.596), (-0.42, -0.12, 1.0), 0.046, 0.03),
                                               ((0.022, 0.004, 0.594), (0.5, -0.1, 1.0), 0.034, 0.025))):
    pj.mechon(f"Copete{i}", base, dirc, largo, anch, 0.017, "Pelaje", ["Head"], ancho_dir=(1, 0, 0),
              curva_dir=(1 if i else -1, 0, -0.3), curvatura=0.18, seg=8, panza=0.7)

# ---- orejas

PSI = math.radians(10)        # las orejas miran un poco hacia fuera
R_PLIEGUE = 0.017             # radio del pliegue de la oreja doblada


def perfil_oreja(z0, z1, ancha=False):
    """Medio ancho y medio grueso de la oreja a lo largo (de la hoja: más ancha a 1/3 de la base). La doblada es
    más ancha arriba: en la hoja la solapa es una hoja grande de punta redonda."""
    filas = [(0.0, 0.036, 0.016), (0.22, 0.048, 0.016), (0.42, 0.0565, 0.015), (0.6, 0.055, 0.0145),
             (0.77, 0.046, 0.013), (0.88, 0.037, 0.0115), (0.955, 0.024, 0.009), (1.0, 0.0, 0.0)]
    if ancha:
        filas = [(0.0, 0.034, 0.016), (0.2, 0.043, 0.016), (0.38, 0.05, 0.015), (0.56, 0.056, 0.0145),
                 (0.72, 0.055, 0.0135), (0.84, 0.048, 0.0125), (0.93, 0.034, 0.011), (0.975, 0.02, 0.008), (1.0, 0.0, 0.0)]
    return [(z0 + (z1 - z0) * t, (w, g)) for t, w, g in filas]


def copa(t, a):
    """Hueco de la oreja: la cara de delante (seno < 0) se hunde en el centro."""
    if math.sin(a) >= 0:
        return (0.0, 0.0)
    return (0.0, 0.010 * (1 - abs(math.cos(a)) ** 1.6) * campana(t, 0.5, 0.32))


def dentro_oreja(z0, z1, ancho):
    """Rosa del hueco en el marco de la oreja (x a lo ancho, z a lo largo desde la raíz, y < 0 delante)."""
    zm, hl = (z0 + z1) / 2, (z1 - z0) / 2

    def f(q):
        u = (q.z - zm) / hl
        w = ancho * max(0.0, 1.0 - max(u, 0.0) ** 2 - 0.6 * min(u, 0.0) ** 2) ** 0.6 if abs(u) < 1.6 else 0.0
        return max(abs(q.x) - w, q.y + 0.0015, z0 - q.z)
    return f


def ejes_oreja(s, inclina, psi=PSI):
    n = Vector((s * math.sin(psi), -math.cos(psi), 0.0))            # cara de dentro de la oreja: delante y afuera
    u = Vector((s * math.sin(math.radians(inclina)), 0.0, math.cos(math.radians(inclina))))
    u = (u - n * u.dot(n)).normalized()
    w = u.cross(n).normalized()
    return w, u, n


# Oreja derecha (−X): de pie, casi vertical, con la punta redonda.
W_R, U_R, N_R = ejes_oreja(-1, 3.0)
RAIZ_R = Vector((-0.062, 0.016, 0.54))
LARGO_OREJA = 0.243
pts_r, rad_r = [], []
for zl, rr in perfil_oreja(0.0, LARGO_OREJA):
    curv = 0.004 * math.sin(math.pi * zl / LARGO_OREJA)          # leve curva hacia delante
    pts_r.append(RAIZ_R + U_R * zl + N_R * curv)
    rad_r.append(rr)
oreja_r = tubo_ancho(pj, "OrejaR", pts_r, rad_r, [W_R] * len(pts_r), "Pelaje", ["Oreja.R", "OrejaPunta.R", "Head"], seg=16,
                     pasos=3, deformar=copa, matriz=marco(RAIZ_R, W_R, U_R))
pj.pintar(oreja_r, "OrejaDentro", dentro_oreja(0.03, 0.212, 0.031))
HUESOS["Oreja.R"] = (tuple(RAIZ_R + U_R * 0.02), tuple(RAIZ_R + U_R * 0.125), "Head")
HUESOS["OrejaPunta.R"] = (tuple(RAIZ_R + U_R * 0.125), tuple(RAIZ_R + U_R * LARGO_OREJA), "Oreja.R")

# Oreja izquierda (+X): la misma oreja, doblada hacia delante por un pliegue en diagonal que sube hacia fuera, de
# modo que la solapa cae hacia fuera y abajo enseñando el pelo, y el rosa queda bajo el pliegue.
W_L, U_L, N_L = ejes_oreja(1, 13.0, psi=math.radians(-6))
RAIZ_L = Vector((0.058, 0.016, 0.545))
LARGO_L = 0.25
PLIEGUE_L = 0.072                 # altura del pliegue (a lo largo de la oreja, en el centro)
THETA = math.radians(25)          # el pliegue sube hacia fuera: la solapa cae a 2θ − inclinación − 90° = −45°
pts_l = [RAIZ_L + U_L * zl for zl, _ in perfil_oreja(0.0, LARGO_L, ancha=True)]
rad_l = [rr for _, rr in perfil_oreja(0.0, LARGO_L, ancha=True)]
oreja_l = tubo_ancho(pj, "OrejaL", pts_l, rad_l, [W_L] * len(pts_l), "Pelaje", ["Oreja.L", "OrejaPunta.L", "Head"], seg=16,
                     pasos=5, deformar=copa, matriz=marco(RAIZ_L, W_L, U_L))
E1 = (W_L * math.cos(THETA) + U_L * math.sin(THETA)).normalized()      # a lo largo del pliegue
E2 = (-W_L * math.sin(THETA) + U_L * math.cos(THETA)).normalized()     # hacia la solapa
C0 = RAIZ_L + U_L * PLIEGUE_L


def bajo_pliegue(q):
    """Distancia (con signo) al pliegue en el marco de la oreja: negativa por debajo."""
    return -q.x * math.sin(THETA) + (q.z - PLIEGUE_L) * math.cos(THETA)


rosa_l = dentro_oreja(0.03, 0.225, 0.031)
pj.pintar(oreja_l, "OrejaDentro", lambda q: max(rosa_l(q), bajo_pliegue(q) - 0.012))


def doblar(p):
    """Pliegue hacia delante (N_L) alrededor de la línea E1 que pasa por C0, con radio R_PLIEGUE."""
    rel = p - C0
    s1, d, h = rel.dot(E1), rel.dot(E2), rel.dot(N_L)
    if d <= 0:
        return p.copy(), 0.0
    R = R_PLIEGUE
    if d < math.pi * R:
        a = d / R
        rho = R - h
        eje = C0 + E1 * s1 + N_L * R
        return eje + E2 * (rho * math.sin(a)) - N_L * (rho * math.cos(a)), d
    return C0 + E1 * s1 - E2 * (d - math.pi * R) + N_L * (2 * R - h), d


def capa_media(p):
    rel = p - C0
    return doblar(p - N_L * rel.dot(N_L))[0]


CAB_RADIOS = Vector((CAB_A, CAB_P, CAB_ARRIBA))


def apartar(m, holgura=1.15):
    """Desplazamiento que saca el punto `m` fuera del elipsoide de la parte alta de la cabeza (×holgura): suave, para
    que la solapa caiga junto a la cabeza sin atravesarla."""
    rel = m - CAB_C
    e = Vector((rel.x / CAB_RADIOS.x, rel.y / CAB_RADIOS.y, rel.z / CAB_RADIOS.z))
    k = e.length
    if k >= holgura or k < 1e-6:
        return Vector((0, 0, 0))
    return rel * (holgura / k - 1.0)


k_min = 9.0
for v in oreja_l.verts:
    if not v.is_valid:
        continue
    nuevo, d = doblar(v.co)
    if d > 0:
        m = capa_media(v.co)
        rel = m - CAB_C
        k_min = min(k_min, Vector((rel.x / CAB_RADIOS.x, rel.y / CAB_RADIOS.y, rel.z / CAB_RADIOS.z)).length)
        nuevo = nuevo + apartar(m, 1.10) * suave(0.0, 0.03, d)
    v.co = nuevo
print(f"[oreja] solapa: k mínimo frente al elipsoide de la cabeza {k_min:.3f} (1 = toca)")
punta_l = doblar(RAIZ_L + U_L * LARGO_L)[0]
HUESOS["Oreja.L"] = (tuple(RAIZ_L + U_L * 0.02), tuple(C0 + N_L * R_PLIEGUE), "Head")
HUESOS["OrejaPunta.L"] = (tuple(C0 + N_L * R_PLIEGUE), tuple(punta_l), "Oreja.L")
print(f"[oreja] punta de la oreja doblada en {tuple(round(c, 3) for c in punta_l)}")

# ---- cara: ojos, cejas, hocico, nariz, boca (proyectados desde delante, como se ven en la hoja)

OJO_Z = 0.473
OJO_X = 0.064


def ovalo(ax, ay, n=24, huevo=0.06):
    return [(ax * math.cos(2 * math.pi * k / n), ay * math.sin(2 * math.pi * k / n) * (1 - huevo * math.sin(2 * math.pi * k / n)))
            for k in range(n)]


for s in (1, -1):
    lado = "L" if s > 0 else "R"
    o = Vector((s * OJO_X, 0.0, OJO_Z))
    pj.calco(f"Ojo{lado}", cabeza, ovalo(0.035, 0.042, huevo=0.04), "Ojos", ["Head"], o, separacion=0.0015,
             escalas=(1.0, 0.7, 0.4, 0.12))
    # Iris grande y alto, hacia la nariz y apoyado abajo: el blanco queda como media luna por fuera y arriba.
    iris_c = o + Vector((-s * 0.0125, 0, -0.0045))
    pj.calco(f"Iris{lado}", cabeza, ovalo(0.0235, 0.0368, huevo=0.0), "Iris", ["Head"], iris_c, separacion=0.0028,
             escalas=(1.0, 0.6, 0.2))
    # Brillo arriba a la derecha de la imagen en los dos ojos, como en la hoja (la luz no se refleja).
    pj.calco(f"Brillo{lado}", cabeza, ovalo(0.0052, 0.006, 12, 0.0), "Brillo", ["Head"],
             iris_c + Vector((0.0075, 0, 0.0175)), separacion=0.004, escalas=(1.0, 0.4))
    # Contorno: grueso por arriba, desde abajo por fuera hasta el lado de la nariz.
    lin, anch = [], []
    for ang in range(-50, 215, 15):
        a = math.radians(ang)
        lin.append((s * math.cos(a) * 0.0355, math.sin(a) * 0.0425 * (1 - 0.04 * math.sin(a))))
        anch.append(0.0022 + 0.0060 * max(0.0, math.sin(math.radians(ang * 0.9 + 10))) ** 1.5)
    pj.trazo(f"Parpado{lado}", cabeza, lin, anch, "Pestanas", ["Head"], o, separacion=0.0042, relieve=0.0015)
    # Ceja: arco fino de fuera-abajo a dentro-arriba, sobre la mitad de fuera del ojo.
    pj.trazo(f"Ceja{lado}", cabeza, [(s * 0.031, 0.057), (s * 0.017, 0.072), (s * 0.002, 0.08), (-s * 0.011, 0.081),
                                     (-s * 0.016, 0.079)],
             [0.0015, 0.0052, 0.0065, 0.005, 0.0], "Pestanas", ["Head"], o, separacion=0.0018)

# Hocico: dos almohadillas crema bajo la nariz.
pa, na = pj.rayo(cabeza, Vector((0.0, -0.5, 0.427)), FRENTE)


def hocico_def(q, d):
    """Dos mofletes unidos: muesca del surco abajo en el centro (la «w» de encima de la boca)."""
    x, y, z = q
    if d.z < 0.2:
        z += 0.0055 * campana(x, 0.0, 0.0045) * suave(0.2, -0.6, d.z)
    y *= 1.0 - 0.25 * campana(x, 0.0, 0.006) * suave(0.0, -0.8, d.z)
    return (x, y, z)


almohadillas = [pj.forma("Hocico", pa - na * 0.0035, (0.0305, 0.0095, 0.0125), "PelajeClaro", ["Head"], seg=20, anillos=10,
                         deformar=hocico_def)]
p_nariz, n_nariz = pj.rayo([cabeza] + almohadillas, Vector((0, -0.5, 0.444)), FRENTE)


def nariz_def(q, d):
    x, y, z = q
    x *= 1.0 + 0.36 * d.z
    z *= 1.0 - 0.18 * abs(d.x)
    return (x, y, z)


pj.forma("Nariz", p_nariz + n_nariz * 0.004, (0.0172, 0.0105, 0.0108), "Nariz", ["Head"], seg=14, anillos=9, deformar=nariz_def)
# Surco del hocico, de la nariz a la boca.
pj.trazo("Surco", [cabeza] + almohadillas, [(0.0, 0.437), (0.0, 0.427), (0.0, 0.418)], [0.0026, 0.0024, 0.002], "Pestanas",
         ["Head"], Vector((0, 0, 0)), separacion=0.0015)
# Boca abierta: D tumbada bajo el hocico, con la lengua abajo.
BOCA_C = Vector((0.0, 0.0, 0.398))
boca = [(0.0285 * math.cos(math.pi * k / 14), 0.017 - 0.043 * math.sin(math.pi * k / 14) ** 0.8) for k in range(15)]
boca += [(-0.017, 0.0195), (-0.006, 0.0205), (0.0, 0.019), (0.006, 0.0205), (0.017, 0.0195)]
pj.calco("Boca", cabeza, boca, "Boca", ["Head"], BOCA_C, separacion=0.0012, escalas=(1.0, 0.7, 0.4, 0.15))
pj.calco("Lengua", cabeza, ovalo(0.0185, 0.0118, 18, 0.0), "Lengua", ["Head"], BOCA_C + Vector((0.002, 0, -0.0135)),
         separacion=0.0024, escalas=(1.0, 0.5))

# ---------------------------------------------------------------- cuerpo y ropa

TORSO = [  # camisa (el cuerpo de debajo no se ve): (z, cx, cy, rx, ry)
    (0.15, 0.0, 0.004, 0.088, 0.07),
    (0.19, 0.0, 0.002, 0.092, 0.075),
    (0.23, 0.0, 0.0, 0.09, 0.074),
    (0.27, 0.0, 0.0, 0.084, 0.068),
    (0.30, 0.0, 0.002, 0.078, 0.062),
    (0.325, 0.0, 0.004, 0.066, 0.055),
    (0.345, 0.0, 0.006, 0.05, 0.045),
    (0.365, 0.0, 0.006, 0.034, 0.032),
]
torso = pj.loft("Camisa", TORSO, "Camisa", ["Hips", "Spine", "Spine1", "Neck"], seg=24, pasos=2)

for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    # Manga corta, algo abombada, con vuelta.
    pj.tubo(f"Manga{lado}", [(s * 0.035, 0.0, 0.314), (s * 0.066, -0.001, 0.298), (s * 0.088, -0.003, 0.265)],
            [0.034, 0.0355, 0.0345], "Camisa", [f"{lado}Shoulder", f"{lado}Arm", "Spine1"], seg=14, pasos=3,
            tapas=("redonda", "plana"))
    pj.tubo(f"VueltaManga{lado}", [(s * 0.0858, -0.0028, 0.2695), (s * 0.0908, -0.0032, 0.2585)], [0.0365, 0.0358], "Camisa",
            [f"{lado}Arm"], seg=14, pasos=1, tapas=("plana", "plana"))
    # Brazo: del hombro (dentro de la manga) a la muñeca.
    pj.tubo(f"Brazo{lado}", [(s * 0.06, 0.0, 0.30), (s * 0.106, -0.004, 0.236), (s * 0.135, -0.012, 0.178)],
            [0.029, 0.0275, 0.026], "Pelaje", [f"{lado}Shoulder", f"{lado}Arm", f"{lado}ForeArm"], seg=12, pasos=3)
    muneca = Vector((s * 0.135, -0.012, 0.178))
    fin = Vector((s * 0.146, -0.016, 0.13))
    eje = (muneca - fin).normalized()
    giro = eje.to_track_quat("Z", "Y").to_matrix().to_4x4()

    def mano_def(q, d, s=s):
        x, y, z = q
        x *= 1.0 + 0.1 * campana(d.z, -0.4, 0.4)
        pulgar = campana(d.x * s, -0.55, 0.35) * campana(d.y, -0.75, 0.4) * campana(d.z, 0.05, 0.35)
        x -= s * 0.010 * pulgar
        y -= 0.010 * pulgar
        if d.z < 0.1 and d.y < 0.3:
            for gx in (-0.0115, 0.0, 0.0115):
                y += 0.0035 * campana(x, gx, 0.0028) * suave(0.1, -0.3, d.z) * (1 if d.y < 0 else 0.3)
        return (x, y, z)

    pj.forma(f"Mano{lado}", (muneca + fin) / 2 + Vector((s * 0.002, 0, -0.006)), (0.033, 0.029, 0.038), "Pelaje",
             [f"{lado}Hand", f"{lado}ForeArm"], seg=18, anillos=12, deformar=mano_def, giro=giro)

    # Pierna corta y gruesa.
    pj.tubo(f"Pierna{lado}", [(s * 0.048, 0.0, 0.15), (s * 0.049, -0.002, 0.095), (s * 0.05, 0.0, 0.05)],
            [0.037, 0.036, 0.034], "Pelaje", [f"{lado}UpLeg", f"{lado}Leg", "Hips"], seg=12, pasos=2,
            tapas=("redonda", "plana"))

    # Pie grande y redondo, un poco hacia fuera, con tres surcos entre los dedos.
    def pie_def(q, d):
        x, y, z = q
        z = max(z, -0.031)
        if d.y < -0.2 and d.z > -0.8:
            for gx in (-0.0195, 0.0, 0.0195):
                y += 0.0085 * campana(x, gx, 0.0048) * suave(-0.2, -0.65, d.y)
        return (x, y, z)

    pie = pj.forma(f"Pie{lado}", (s * 0.058, -0.024, 0.033), (0.055, 0.07, 0.036), "Pelaje", [f"{lado}Foot", f"{lado}ToeBase"],
                   seg=22, anillos=12, deformar=pie_def, giro=rot("Z", s * 8))
    # Surcos entre los cuatro dedos, dibujados (la malla es demasiado gruesa para hundirlos).
    gz = math.radians(s * 8)
    for gx in (-0.0195, 0.0, 0.0195):
        cxp = s * 0.058 + gx * math.cos(gz)
        pj.trazo(f"Dedos{lado}{gx:+.3f}", pie, [(cxp, 0.047), (cxp, 0.03), (cxp, 0.012)], [0.0, 0.0034, 0.0028],
                 "PelajeSombra", [f"{lado}ToeBase", f"{lado}Foot"], Vector((0, 0, 0)), separacion=0.0012)

    # Pernera del pantalón corto con la vuelta gruesa.
    cx = s * 0.052
    pj.loft(f"Pernera{lado}", [(z, cx, 0.0, r, r * 0.95) for z, r in
                                ((0.097, 0.052), (0.1015, 0.0605), (0.112, 0.0635), (0.135, 0.0635), (0.145, 0.0605),
                                 (0.1505, 0.051), (0.158, 0.0505), (0.19, 0.052))],
            "Peto", ["Hips", f"{lado}UpLeg"], seg=20, pasos=2)

# Culera del pantalón.
pj.loft("Pantalon", [(0.142, 0.0, 0.004, 0.088, 0.068), (0.158, 0.0, 0.003, 0.1, 0.079), (0.175, 0.0, 0.002, 0.1, 0.081),
                     (0.195, 0.0, 0.0, 0.097, 0.079), (0.218, 0.0, 0.0, 0.093, 0.075)], "Peto", ["Hips", "Spine"],
        seg=24, pasos=2)


def densificar(contorno, paso=0.006):
    """Mete puntos en los lados largos de un contorno: el calco sigue la curva del cuerpo sin cortarlo."""
    out = []
    for (a, b) in zip(contorno, contorno[1:] + contorno[:1]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / paso))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out


def rect(w, h, r=0.008, n=4):
    pts = []
    for (qx, qy, a0) in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180),
                         (w / 2 - r, -h / 2 + r, 270)):
        for k in range(n):
            a = math.radians(a0 + 90 * k / (n - 1))
            pts.append((qx + r * math.cos(a), qy + r * math.sin(a)))
    return pts


# Babero del peto (delante) y trasera (detrás), con los tirantes por encima de los hombros.
babero = pj.calco("Babero", torso, densificar(rect(0.112, 0.105, 0.01)), "Peto", ["Spine", "Spine1"],
                  Vector((0, 0, 0.2505)), separacion=0.004, escalas=(1.0, 0.8, 0.55, 0.3))
pj.engrosar(babero, 0.005)
trasera = pj.calco("Trasera", torso, densificar([(0.086, -0.04), (0.07, 0.03), (0.062, 0.039), (-0.062, 0.039),
                                                 (-0.07, 0.03), (-0.086, -0.04)]),
                   "Peto", ["Spine", "Spine1"], Vector((0, 0, 0.236)), derecha=(-1, 0, 0), hacia=(0, -1, 0),
                   separacion=0.004, escalas=(1.0, 0.8, 0.55, 0.3))
pj.engrosar(trasera, 0.005)
for s in (1, -1):
    lado = "L" if s > 0 else "R"
    pts, nrms = [], []
    for kind, x, z, sep in (("f", 0.040, 0.296, 0.008), ("f", 0.044, 0.322, 0.004), ("a", 0.048, 0.0, 0.004),
                            ("b", 0.046, 0.326, 0.004), ("b", 0.032, 0.28, 0.008)):
        if kind == "f":
            p, nn = pj.rayo(torso, Vector((s * x, -0.5, z)), FRENTE)
        elif kind == "b":
            p, nn = pj.rayo(torso, Vector((s * x, 0.5, z)), -FRENTE)
        else:
            p, nn = pj.rayo(torso, Vector((s * x, 0.004, 0.6)), (0, 0, -1))
        pts.append(p + nn * sep)
        nrms.append(nn)
    pj.cinta(f"Tirante{lado}", pts, nrms, 0.024, 0.005, "Peto", ["Spine1", "Spine"], pasos=3)
    pb, nb = pj.rayo(torso, Vector((s * 0.038, -0.5, 0.287)), FRENTE)
    pj.forma(f"Boton{lado}", pb + nb * 0.011, (0.0135, 0.0135, 0.005), "Boton", ["Spine1"], seg=12, anillos=6,
             giro=nb.to_track_quat("Z", "Y").to_matrix().to_4x4())

# Rabo: borla crema redonda, con lóbulos.
LOBULOS = [Vector((math.cos(a), 0.35, math.sin(a))).normalized() for a in [math.radians(30 + 72 * k) for k in range(5)]]


def rabo_def(q, d):
    k = 1.0 + sum(0.11 * max(0.0, d.dot(l)) ** 8 for l in LOBULOS)
    return (q[0] * k, q[1] * k, q[2] * k)


pj.forma("Rabo", (-0.006, 0.094, 0.172), (0.031, 0.028, 0.031), "PelajeClaro", ["Tail1", "Hips"], seg=16, anillos=12,
         deformar=rabo_def)

# ---------------------------------------------------------------- montaje

rig, malla = pj.construir()

# ---------------------------------------------------------------- carrete (malla aparte, origen en su base)

CARRETE_R, CARRETE_ALTO = 0.041, 0.082
pc = Personaje("Carrete", HUESOS, MAT_CARRETE)
for nombre, z0 in (("PestanaAbajo", 0.0), ("PestanaArriba", CARRETE_ALTO - 0.012)):
    pc.tubo(nombre, [(0, 0, z0), (0, 0, z0 + 0.0025), (0, 0, z0 + 0.0095), (0, 0, z0 + 0.012)],
            [CARRETE_R - 0.004, CARRETE_R, CARRETE_R, CARRETE_R - 0.004], "Madera", ["Hips"], seg=28, pasos=1,
            tapas=("plana", "plana"))
pc.tubo("Bobina", [(0, 0, 0.012), (0, 0, 0.016), (0, 0, 0.041), (0, 0, 0.066), (0, 0, 0.070)],
        [0.031, 0.0345, 0.0352, 0.0345, 0.031], "Violeta", ["Hips"], seg=28, pasos=1, tapas=("plana", "plana"))
for nombre, z0 in (("AgujeroAbajo", -0.0008), ("AgujeroArriba", CARRETE_ALTO - 0.0004)):
    pc.tubo(nombre, [(0, 0, z0), (0, 0, z0 + 0.0012)], [0.0125, 0.0125], "MaderaOscura", ["Hips"], seg=16, pasos=1,
            tapas=("plana", "plana"))
# Cabo suelto: sale de la bobina por detrás y a la izquierda y cuelga hasta casi la base.
cabo, nrm_cabo = [], []
for ang, r, z in ((-70, 0.0356, 0.048), (-40, 0.0358, 0.046), (-12, 0.0362, 0.043), (8, 0.043, 0.036), (16, 0.05, 0.02),
                  (20, 0.054, 0.006)):
    a = math.radians(ang + 150)
    dirr = Vector((math.sin(a), -math.cos(a), 0.0))
    cabo.append(dirr * r + Vector((0, 0, z)))
    nrm_cabo.append(dirr)
pc.cinta("Cabo", cabo, nrm_cabo, 0.028, 0.0028, "Violeta", ["Hips"], pasos=3)
carrete = objeto_suelto(pc, "Carrete")

# ---------------------------------------------------------------- cinta de la muñeca izquierda (malla aparte)

CODO_L = Vector(HUESOS["LeftForeArm"][0])
MUNECA_L = Vector(HUESOS["LeftForeArm"][1])
EJE_ANT = (MUNECA_L - CODO_L).normalized()
FUERA = (Vector((1, 0, 0)) - EJE_ANT * EJE_ANT.x).normalized()       # lado de fuera de la muñeca
TANG = EJE_ANT.cross(FUERA).normalized()                              # tangente de la cinta en el lado de fuera
CINTA_C = MUNECA_L + EJE_ANT * -0.005
pcv = Personaje("Cinta", HUESOS, MAT_CINTA)
anillo_c = []
for k in range(16):
    a = 2 * math.pi * k / 16
    anillo_c.append(CINTA_C + (FUERA * math.cos(a) + TANG * math.sin(a)) * 0.0305)
pcv.cinta("Banda", anillo_c, lambda p: p - CINTA_C - EJE_ANT * (p - CINTA_C).dot(EJE_ANT), 0.026, 0.0085, "Violeta", ["Hips"],
          cerrada=True, pasos=2)
NUDO = CINTA_C + FUERA * 0.04
pcv.forma("Nudo", NUDO, (0.0085, 0.0095, 0.0085), "Violeta", ["Hips"], seg=10, anillos=7,
          giro=FUERA.to_track_quat("Z", "Y").to_matrix().to_4x4())
CAIDA_CINTA = None   # dirección de las colas: se fija con la pose de la hoja (abajo)

# ---------------------------------------------------------------- poses con el carrete (IK sencilla)

BRAZOS = [(f"{l}{h}", e) for l in ("Right", "Left") for h, ejes in (("Arm", "XYZ"), ("ForeArm", "XY"), ("Hand", "XYZ"))
          for e in ejes]


def mano(rig, lado):
    pb = rig.pose.bones[f"{lado}Hand"]
    return (pb.head + pb.tail) / 2, (pb.tail - pb.head).normalized()


def coste_sujetar(centro, sep=0.063, alto=-0.004):
    obj = {"Right": centro + Vector((-sep, 0.006, alto)), "Left": centro + Vector((sep, 0.006, alto))}
    dirs = {"Right": Vector((0.3, -0.78, -0.55)).normalized(), "Left": Vector((-0.3, -0.78, -0.55)).normalized()}

    def coste(r):
        c = 0.0
        for lado in ("Right", "Left"):
            m, d = mano(r, lado)
            c += ((m - obj[lado]).length / 0.003) ** 2
            c += 15.0 * (1.0 - d.dot(dirs[lado]))
            codo = r.pose.bones[f"{lado}ForeArm"].head
            c += (max(0.0, 0.082 - abs(codo.x)) / 0.008) ** 2
        return c
    return coste


reposo_rig(rig)
C_HOJA = Vector((0.0, -0.1, 0.222))     # centro del carrete en la hoja: delante de la cintura
INICIO = {"RightArm": {"X": -15.0, "Z": 25.0}, "RightForeArm": {"X": -75.0}, "LeftArm": {"X": -15.0, "Z": -25.0},
          "LeftForeArm": {"X": -75.0}}
POSE_HOJA = alcanzar(rig, INICIO, BRAZOS, coste_sujetar(C_HOJA))
for _l in ("Right", "Left"):
    print(f"[ik] mano {_l}: {tuple(round(c, 3) for c in mano(rig, _l)[0])} dir {tuple(round(c, 2) for c in mano(rig, _l)[1])} "
          f"codo {tuple(round(c, 3) for c in rig.pose.bones[_l + 'ForeArm'].head)}")

# El carrete va emparentado al hueso RightHand con la pose de la hoja: derecho y centrado entre las manos.
carrete.parent = rig
carrete.parent_type = "BONE"
carrete.parent_bone = "RightHand"
bpy.context.view_layer.update()
carrete.matrix_world = Matrix.Translation(C_HOJA - Vector((0, 0, CARRETE_ALTO / 2)))
bpy.context.view_layer.update()

# Colas del lazo: a medio camino entre «abajo» con el brazo colgando y «abajo» con el carrete en las manos.
m_ant = rig.pose.bones["LeftForeArm"].matrix.to_3x3() @ rig.pose.bones["LeftForeArm"].bone.matrix_local.to_3x3().inverted()
CAIDA_CINTA = ((m_ant.inverted() @ Vector((0, 0, -1))) + Vector((0, 0, -1))).normalized()
for i, (sg, largo, abre) in enumerate(((1, 0.056, 0.32), (-1, 0.05, -0.22))):
    dv = (CAIDA_CINTA + TANG * abre + FUERA * 0.18).normalized()
    pts_cola = [NUDO + dv * 0.002, NUDO + dv * (largo * 0.5) + FUERA * 0.004, NUDO + dv * largo + FUERA * 0.001]
    pcv.cinta(f"Cola{i}", pts_cola, [FUERA] * 3, 0.0175, 0.0035, "Violeta", ["Hips"], pasos=3)
# Lazos: dos bucles abombados a lo largo de la cinta, algo hacia fuera.
for i, sg in enumerate((1, -1)):
    dv = (TANG * sg + FUERA * 0.4 - EJE_ANT * 0.12).normalized()
    giro_lazo = Matrix((dv, EJE_ANT, dv.cross(EJE_ANT))).transposed().to_4x4()
    pcv.forma(f"Lazo{i}", NUDO + dv * 0.019, (0.021, 0.015, 0.0068), "Violeta", ["Hips"], seg=14, anillos=8,
              giro=giro_lazo, deformar=lambda q, d: (q[0], q[1] * (0.5 + 0.5 * suave(-1.0, 0.1, d.x)), q[2]))
reposo_rig(rig)
cinta = objeto_suelto(pcv, "Cinta_Violeta")
for v in cinta.data.vertices:
    v.co -= CINTA_C
cinta.location = CINTA_C
cinta.parent = rig
cinta.parent_type = "BONE"
cinta.parent_bone = "LeftForeArm"
bpy.context.view_layer.update()
cinta.matrix_world = Matrix.Translation(CINTA_C)
bpy.context.view_layer.update()


def coste_llevar(centro, sep=0.063):
    """El carrete (que va con la mano derecha) derecho y en `centro`; la izquierda al otro lado."""
    def coste(r):
        mw = carrete.matrix_world
        c_car = mw @ Vector((0, 0, CARRETE_ALTO / 2))
        eje_car = (mw.to_3x3() @ Vector((0, 0, 1))).normalized()
        frente_car = (mw.to_3x3() @ Vector((0, -1, 0))).normalized()
        c = ((c_car - centro).length / 0.003) ** 2 + 400.0 * (1 - eje_car.z) + 40.0 * (1 - max(-1.0, frente_car.dot(Vector((0, -1, 0)))))
        lado_izq = c_car + (mw.to_3x3() @ Vector((1, 0, 0))).normalized() * sep + Vector((0, 0.006, -0.004))
        m, d = mano(r, "Left")
        c += ((m - lado_izq).length / 0.003) ** 2
        c += 15.0 * (1.0 - d.dot(Vector((-0.3, -0.78, -0.55)).normalized()))
        for lado in ("Right", "Left"):
            codo = r.pose.bones[f"{lado}ForeArm"].head
            c += (max(0.0, 0.082 - abs(codo.x)) / 0.008) ** 2
        return c
    return coste


C_LLEVAR = Vector((0.0, -0.11, 0.252))   # delante del pecho
POSE_LLEVAR = alcanzar(rig, POSE_HOJA, BRAZOS, coste_llevar(C_LLEVAR))
# Manos vacías, abiertas delante y algo más arriba (para «Sorpresa»).
POSE_MIRAR = alcanzar(rig, POSE_LLEVAR, BRAZOS, coste_sujetar(Vector((0.0, -0.11, 0.25)), sep=0.075, alto=0.0))
reposo_rig(rig)
print(f"[poses] hoja {POSE_HOJA}")
print(f"[poses] llevar {POSE_LLEVAR}")

# ---------------------------------------------------------------- animaciones


def solo_brazos(pose):
    return {h: v for h, v in pose.items() if any(h.startswith(l) for l in ("RightArm", "RightForeArm", "RightHand",
                                                                           "LeftArm", "LeftForeArm", "LeftHand"))}


ARMS_LLEVAR = solo_brazos(POSE_LLEVAR)
ARMS_MIRAR = solo_brazos(POSE_MIRAR)

CLIPS = {}
# Reposo: el de la base, más vivo (respira más, abre más los brazos) y con las puntas de las orejas que siguen al
# tic de la oreja doblada.
CLIPS["Reposo"] = clip_reposo(rig, largo=60, respiro=4.0, cola=6.0, oreja=-20.0, brazos=6.0)
anadir_claves(rig, CLIPS["Reposo"], {
    0: {"OrejaPunta.L": {}, "OrejaPunta.R": {}}, 18: {"OrejaPunta.R": {"X": 5}}, 30: {"OrejaPunta.L": {"Y": 4}},
    38: {"OrejaPunta.R": {"X": -3}}, 43: {"OrejaPunta.L": {"Y": -14}}, 46: {"OrejaPunta.L": {"Y": 9}},
    50: {"OrejaPunta.L": {"Y": -3}}, 54: {"OrejaPunta.L": {}}, 60: {"OrejaPunta.L": {}, "OrejaPunta.R": {}}})
# Hablar: gesticula con la mano izquierda (la de la cinta) y asiente con rebote de orejas.
CLIPS["Hablar"] = clip_hablar(rig, largo=48, lado="Left", brazo=1.1)
anadir_claves(rig, CLIPS["Hablar"], rebote_orejas(48, 16, 2.0, 9.0, 7.0, paso=2.0))
# Caminar: pasos cortos y rápidos (12 f), con rebote de las orejas.
CLIPS["Caminar"] = clip_caminar(rig, largo=12, muslo=30.0, brazo=30.0, rebote=0.02, cola=6.0)
anadir_claves(rig, CLIPS["Caminar"], rebote_orejas(12, 6, 1.0, 11.0, 8.0))


def paso_caminar(m, rebote, inclina, cola=5.0):
    """Las poses de pierna y tronco de `clip_caminar` (base), sin los brazos."""
    contacto = {
        "loc": (0.005, 0, -0.004), "Spine": {"X": 4 + inclina, "Y": 3, "Z": 3}, "Head": {"Y": -3, "Z": -3},
        "LeftUpLeg": {"X": -m}, "LeftLeg": {"X": 6}, "LeftFoot": {"X": 12},
        "RightUpLeg": {"X": m * 0.85}, "RightLeg": {"X": m * 0.85}, "RightFoot": {"X": -12},
        "Oreja.L": {"X": 3}, "Oreja.R": {"X": 3}, "Tail1": {"Z": cola},
    }
    paso = {
        "loc": (0, 0, rebote), "Spine": {"X": 3 + inclina}, "Head": {"X": 2},
        "LeftUpLeg": {"X": -5}, "LeftLeg": {"X": 4}, "RightUpLeg": {"X": -m * 0.5}, "RightLeg": {"X": m * 1.6},
        "RightFoot": {"X": -10}, "Oreja.L": {"X": -8}, "Oreja.R": {"X": -8}, "Tail1": {"Z": 0},
    }
    return contacto, paso


# Llevar: camina con el carrete en las dos manos delante del pecho; el carrete sube y baja un poco con el paso.
contacto, paso = paso_caminar(24.0, 0.016, 2.0)
bote_abajo = {"RightForeArm": {"X": ARMS_LLEVAR["RightForeArm"].get("X", 0) + 3},
              "LeftForeArm": {"X": ARMS_LLEVAR["LeftForeArm"].get("X", 0) + 3}}
CLIPS["Llevar"] = accion(rig, "Llevar", 12, {
    0: unir(contacto, ARMS_LLEVAR), 3: unir(paso, ARMS_LLEVAR, bote_abajo),
    6: unir(espejo(contacto), ARMS_LLEVAR), 9: unir(espejo(paso), ARMS_LLEVAR, bote_abajo)}, True)
anadir_claves(rig, CLIPS["Llevar"], rebote_orejas(12, 6, 1.0, 10.0, 8.0))

# Sorpresa (un disparo, 64 f): se le cae el carrete, se para, se mira las manos vacías y se gira a mirar atrás
# por encima del hombro derecho. Acaba mirando atrás.
quieto = {"loc": (0, 0, 0), "Spine": {}, "Spine1": {}, "Head": {}, "Hips": {}, "LeftUpLeg": {}, "RightUpLeg": {},
          "LeftLeg": {}, "RightLeg": {}, "LeftFoot": {}, "RightFoot": {}, "Oreja.L": {}, "Oreja.R": {},
          "OrejaPunta.L": {}, "OrejaPunta.R": {}}
susto = {"loc": (0, 0, 0.012), "Spine": {"X": -5}, "Spine1": {"X": -3}, "Head": {"X": -8}, "Oreja.L": {"X": -12},
         "Oreja.R": {"X": -12}, "OrejaPunta.L": {"Y": -18}, "OrejaPunta.R": {"X": -10}}
cae = {"loc": (0, 0, -0.007), "LeftUpLeg": {"X": -10}, "LeftLeg": {"X": 18}, "LeftFoot": {"X": -8},
       "RightUpLeg": {"X": -10}, "RightLeg": {"X": 18}, "RightFoot": {"X": -8}, "OrejaPunta.L": {"Y": 14},
       "OrejaPunta.R": {"X": 10}, "Head": {"X": 4}}
mira_manos = {"loc": (0, 0, 0), "Head": {"X": 26, "Y": 4}, "Spine1": {"X": 8}, "Spine": {"X": 3}, "Oreja.L": {"X": 10},
              "Oreja.R": {"X": 12}, "OrejaPunta.L": {"Y": 10}, "OrejaPunta.R": {"X": 14}, "LeftUpLeg": {}, "LeftLeg": {},
              "LeftFoot": {}, "RightUpLeg": {}, "RightLeg": {}, "RightFoot": {}}
gira = {"Hips": {"Z": -12}, "LeftUpLeg": {"Z": 12}, "RightUpLeg": {"Z": 12}, "Spine": {"Z": -14, "X": 0},
        "Spine1": {"Z": -16, "X": 0}, "Head": {"Z": -42, "X": -6, "Y": -8}, "Oreja.L": {"X": -4, "Z": -8},
        "Oreja.R": {"X": -6}, "OrejaPunta.L": {"Y": -14}, "OrejaPunta.R": {"X": -10, "Z": 8}}
brazos_gira = mezclar(ARMS_MIRAR, {}, 0.55)
CLIPS["Sorpresa"] = accion(rig, "Sorpresa", 64, {
    0: unir(quieto, ARMS_LLEVAR),
    4: unir(quieto, susto, mezclar(ARMS_LLEVAR, ARMS_MIRAR, 0.5)),
    8: unir(quieto, cae, ARMS_MIRAR),
    13: unir(quieto, {"Head": {"X": 14}, "OrejaPunta.L": {"Y": -4}}, ARMS_MIRAR),
    20: unir(mira_manos, ARMS_MIRAR),
    26: unir(mira_manos, {"Head": {"X": 24, "Y": -5, "Z": 4}}, ARMS_MIRAR),
    31: unir(mira_manos, {"Head": {"X": 22, "Y": 3, "Z": -3}}, ARMS_MIRAR),
    36: unir(quieto, {"Head": {"X": 8, "Z": -14}, "Spine": {"Z": -4}, "OrejaPunta.L": {"Y": 6}}, mezclar(ARMS_MIRAR, brazos_gira, 0.5)),
    44: unir(quieto, gira, brazos_gira),
    49: unir(quieto, gira, {"Head": {"Z": -48, "X": -6, "Y": -9}, "OrejaPunta.L": {"Y": 12}, "OrejaPunta.R": {"X": 7, "Z": -4}},
             brazos_gira),
    55: unir(quieto, gira, {"Head": {"Z": -44, "X": -5, "Y": -8}, "OrejaPunta.L": {"Y": -4}, "OrejaPunta.R": {"X": -3}},
             brazos_gira),
    64: unir(quieto, gira, {"Head": {"Z": -45, "X": -5, "Y": -8}, "OrejaPunta.L": {}, "OrejaPunta.R": {}}, brazos_gira),
}, False)
reposo_rig(rig)

# ---------------------------------------------------------------- guardar y exportar


def exportar_pip(rig, objetos, ruta):
    """Como `exportar_fbx` de la base, pero con los objetos emparentados a huesos (carrete y cinta) dentro."""
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    reposo_rig(rig)
    bpy.ops.object.select_all(action="DESELECT")
    for o in [rig] + list(objetos):
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(
        filepath=ruta, use_selection=True, object_types={"ARMATURE", "MESH"}, mesh_smooth_type="FACE",
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        add_leaf_bones=False, use_armature_deform_only=True, bake_anim=True, bake_anim_use_all_actions=True,
        bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0)
    print(f"[personaje] FBX: {ruta}")


def exportar_carrete(ruta):
    """El carrete solo, en el origen (su base en el suelo), sin esqueleto ni animación."""
    guardado = (carrete.parent, carrete.parent_type, carrete.parent_bone, carrete.matrix_parent_inverse.copy(),
                carrete.matrix_basis.copy())
    carrete.parent = None
    carrete.matrix_world = Matrix.Identity(4)
    bpy.ops.object.select_all(action="DESELECT")
    carrete.select_set(True)
    bpy.context.view_layer.objects.active = carrete
    bpy.ops.export_scene.fbx(
        filepath=ruta, use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE",
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True, bake_anim=False)
    carrete.parent, carrete.parent_type, carrete.parent_bone = guardado[0], guardado[1], guardado[2]
    carrete.matrix_parent_inverse = guardado[3]
    carrete.matrix_basis = guardado[4]
    bpy.context.view_layer.update()
    print(f"[personaje] FBX: {ruta}")


# Encuadre de la hoja pip-v1.png: 1113 px/m (0,60 m del cráneo al suelo = 668 px), suelo en la fila 942 y el eje de
# Pip en las columnas 196 (frente), 582 (tres cuartos) y 986 (espalda).
HOJA = {"alto": 1024, "ancho": 1180, "px_por_m": 668 / 0.60, "suelo": 942,
        "centros": {"frente": 196, "tresc": 582, "espalda": 986}, "giros": {"tresc": -40.0}}

estudio = Estudio(luz=2.2)
estudio.vista("//pip_tresc.png", 512, 1024, HOJA["px_por_m"], suelo_px=HOJA["suelo"], giro=-40.0, renderizar=False)
os.makedirs(os.path.dirname(os.path.abspath(BLEND)), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND))
exportar_pip(rig, [malla, carrete, cinta], os.path.abspath(FBX))
exportar_carrete(FBX_CARRETE)

# ---------------------------------------------------------------- vistas

# Pose de la hoja: el carrete delante de la cintura; de frente la cabeza mira un poco hacia la derecha de la imagen.
POSES_HOJA = {"frente": unir(POSE_HOJA, {"Head": {"Z": 13}, "Spine1": {"Z": 4}}),
              "tresc": unir(POSE_HOJA, {"Head": {"Z": 6}}), "espalda": POSE_HOJA}


def vistas_pip(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    out = {}
    for vista, giro in HOJA_VISTAS:
        fijar_pose(rig, POSES_HOJA[vista])
        ruta = os.path.join(carpeta, f"pip_{vista}.png")
        estudio.vista(ruta, 512, HOJA["alto"], HOJA["px_por_m"], suelo_px=HOJA["suelo"], giro=HOJA["giros"].get(vista, giro))
        out[vista] = ruta
    reposo_rig(rig)
    return out


def primer_plano(salida, px_por_m=928.0, giro=-8.0):
    """La cabeza del primer plano de la hoja (a la derecha) junto a la del modelo, a la misma escala, ×2."""
    sheet = _leer(HOJA_PNG)[:, :, :3]
    x0, y0, w, h = 1180, 50, 340, 430
    a = sheet[y0:y0 + h, x0:x0 + w]
    tmp = os.path.join(tempfile.mkdtemp(prefix="pip_"), "cabeza.png")
    fijar_pose(rig, {})
    estudio.vista(tmp, w, h, px_por_m, suelo_px=(247 - y0) + 0.60 * px_por_m, giro=giro, elevacion=3.0)
    b = _sobre_fondo(_leer(tmp), estudio.fondo)
    par = np.concatenate([a, np.ones((h, 4, 3), dtype=np.float32) * 0.15, b], axis=1)
    par = np.repeat(np.repeat(par, 2, axis=0), 2, axis=1)
    _guardar(par, salida)
    shutil.rmtree(os.path.dirname(tmp), ignore_errors=True)


def cargar_objetos(ruta_blend, nombres):
    """Trae objetos de una COPIA temporal de otro .blend (Mora), sin tocar el original."""
    tmp = tempfile.mkdtemp(prefix="pj_")
    copia = os.path.join(tmp, "copia.blend")
    shutil.copyfile(ruta_blend, copia)
    with bpy.data.libraries.load(copia, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in nombres]
    out = {}
    for o in dst.objects:
        if o is not None:
            bpy.context.scene.collection.objects.link(o)
            out[o.name] = o
            if o.type == "ARMATURE" and o.animation_data:
                o.animation_data.action = None
    shutil.rmtree(tmp, ignore_errors=True)
    return out


def vista_trio(salida, otros, px_por_m=470):
    """Pip, el gato y Mora a escala, lado a lado (de frente, tres cuartos y con la cámara ISO del juego)."""
    xs = [-0.62, 0.0, 0.64]
    rig.location.x = xs[0]
    for o, x in zip(otros, xs[1:]):
        o.location.x = x
    fijar_pose(rig, POSE_HOJA)
    carpeta = tempfile.mkdtemp(prefix="trio_")
    rutas = []
    for i, (giro, elev) in enumerate(((0.0, 6.0), (-30.0, 8.0), (-20.0, 35.0))):
        ruta = os.path.join(carpeta, f"v{i}.png")
        estudio.vista(ruta, 900, 620, px_por_m, suelo_px=560, giro=giro, elevacion=elev)
        rutas.append(ruta)
    tira(rutas, salida, fondo=estudio.fondo)
    shutil.rmtree(carpeta, ignore_errors=True)
    rig.location.x = 0.0
    for o in otros:
        o.location.x = 0.0
    reposo_rig(rig)


if QUE in ("todo", "hoja"):
    vistas = vistas_pip(VISTAS)
    montar_comparacion(HOJA_PNG, vistas, HOJA, os.path.join(VISTAS, "cmp_Pip.jpg"),
                       superpuesta=os.path.join(VISTAS, "cmp_Pip_contorno.jpg"),
                       recortes={"cara": (30, 230, 360, 340, os.path.join(VISTAS, "cmp_Pip_cara.jpg"), 2),
                                 "cara_tresc": (405, 230, 360, 340, os.path.join(VISTAS, "cmp_Pip_cara_tresc.jpg"), 2),
                                 "cuerpo": (40, 540, 340, 410, os.path.join(VISTAS, "cmp_Pip_cuerpo.jpg"), 2)})
    primer_plano(os.path.join(VISTAS, "cmp_Pip_primer_plano.jpg"))

if QUE == "todo":
    hoja_de_poses(estudio, rig, [(CLIPS["Reposo"], 30), (CLIPS["Hablar"], 8), (CLIPS["Hablar"], 24), (CLIPS["Caminar"], 0),
                                 (CLIPS["Caminar"], 3), (CLIPS["Llevar"], 0), (CLIPS["Llevar"], 3), (CLIPS["Sorpresa"], 5),
                                 (CLIPS["Sorpresa"], 22), (CLIPS["Sorpresa"], 56)],
                  os.path.join(VISTAS, "poses_pip.jpg"), px_por_m=640, columnas=5)
    extremo = accion(rig, "_Extremo", 1, {0: {"LeftArm": {"Y": -95}, "RightArm": {"X": -80}, "RightForeArm": {"X": -70},
                                              "LeftUpLeg": {"X": -60}, "LeftLeg": {"X": 70}, "Head": {"Z": 30, "X": 10},
                                              "Spine": {"X": 15, "Z": -10}, "Tail1": {"Z": 35},
                                              "Oreja.L": {"X": -30}, "OrejaPunta.L": {"Y": -30}, "Oreja.R": {"Y": -25},
                                              "OrejaPunta.R": {"X": 30}}}, False)
    hoja_de_poses(estudio, rig, [(extremo, 0, 0.0), (extremo, 0, -90.0), (extremo, 0, 160.0)],
                  os.path.join(VISTAS, "pesos_extremos.jpg"), px_por_m=640)
    bpy.data.actions.remove(extremo)

    mora = cargar_objetos(MORA_BLEND, ("Mora", "Mora_Malla"))
    gato, gato_malla, _clips = cargar_gato(GATO_BLEND, acciones=False)
    vista_trio(os.path.join(VISTAS, "pip_mora_gato.jpg"), [gato, mora["Mora"]])

comprobar_fbx(os.path.abspath(FBX))
for o in bpy.data.objects:
    if o.parent is not None:
        print(f"[fbx] {o.name}: hijo de {o.parent.name} ({o.parent_type} {o.parent_bone})")
comprobar_fbx(FBX_CARRETE)
for o in bpy.data.objects:
    if o.type == "MESH":
        zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
        print(f"[fbx] Carrete.fbx: {o.name} z {min(zs):.3f}…{max(zs):.3f}, origen {tuple(round(c, 3) for c in o.matrix_world.translation)}")
