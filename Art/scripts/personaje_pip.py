"""Pip, el niño conejo (El bosque de los olvidados, H8): 0,60 m hasta lo alto del cráneo, chibi. Versión 2.

Hoja de concepto aprobada: Art/Personajes/conceptos/pip-v1.png. Base común: Art/scripts/personaje_base.py
(receta en Art/Personajes/LEEME.md); el panel de detalles sale de Art/scripts/personaje_detalles.py.

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_pip.py -- \
        Art/Personajes/pip/pip_v2.blend Art/Personajes/fbx/Pip.fbx Art/Personajes/pip/vistas [todo|hoja|nada]

Deja también `Carrete.fbx` (el carrete solo, con el origen en su base) junto a Pip.fbx. La v1 se conserva en
`Art/Personajes/pip/pip_v1.blend` y `Pip_v1.fbx`; este script ya solo hace la v2.

Medidas tomadas de la hoja (1113 px/m, suelo en la fila 942; eje en la columna 196 de frente, 582 en tres cuartos y
986 de espaldas). En la v2 se midieron por filas la silueta y las cajas de los rasgos, y se comprobó que las tres
vistas cuadran si de frente la cabeza mira 20° hacia la derecha de la imagen y el pecho 10°, y en tres cuartos todo
está a 40°:
- cabeza: cráneo a 0,589 m (el copete llega a 0,62), barbilla a 0,351 m, lo más ancho (±0,141) a 0,433 m; a la altura
  de los ojos la cara es casi plana (a 0,102 m del eje) y la mitad de abajo, del hocico a la barbilla, sobresale 2,3 cm
  más; la nuca llega a 0,142 m; nariz a 0,15 m del eje;
- ojos a ±0,0665 m y 0,463 m: abertura de 0,062 × 0,075 m y un párpado de hasta 1 cm por encima; iris de 0,038 × 0,068
  pegado al lado de la nariz, brillo ovalado arriba a la derecha de la imagen; cejas de 0,034 m a 0,5425 m; nariz de
  0,030 × 0,018 a 0,4395 m; boca en U de 0,052 m, de 0,4185 a 0,3735 m, con la lengua dentro; crema de ±58° alrededor
  del frente, de 0,428 m a la barbilla, con una cúpula que sube a 0,458 m alrededor de la nariz;
- mechones de las mejillas: dos pétalos por lado, pegados a la cara y despegados por detrás (puntas a ±0,155 m y 0,424,
  y ±0,145 m y 0,388); copete de dos pétalos que se inclinan hacia +X;
- oreja derecha (−X): hoja de 0,114 m de ancho (a 0,66 m), punta a 0,7835 m, la cara de dentro mira 17° hacia fuera y
  se vence 4 cm hacia delante; interior rosado de 0,065 m de ancho, de 0,56 a 0,7475 m, hundido, con reborde;
- oreja izquierda (+X): la base va de detrás de lo alto del cráneo a delante, al costado; sube hasta 0,65 m, se dobla y
  cae hacia fuera y hacia delante: solapa de 0,075 m de ancho con la punta en x 0,145 y z 0,512. El rosa se ve solo en
  el triángulo de dentro (así en frente, tres cuartos y primer plano; de espaldas la hoja pinta beis la solapa);
- camisa de hombros caídos (±0,043 m a 0,343; ±0,10 a 0,289) y manga corta con dobladillo; peto con babero (±0,045 m a
  0,303, se abre hacia abajo), tirantes de 0,027 m con lengüeta redonda y botones de 0,026 m a ±0,0355 y 0,285 m;
  espalda en trapecio de 0,2695 (±0,04) a 0,232 m (±0,07); pantalón en campana de ±0,071 m en la cintura (0,235) a
  ±0,098 m; vueltas de 0,034 m inclinadas (más altas por fuera), de ±0,1035 m; piernas de 0,076 m, casi juntas;
- pies de 0,109 × 0,132 m y 0,063 de alto, cúpula de lados casi verticales con cuatro dedos separados por surcos que
  suben hasta 0,045 m; rabo de bolas crema, de 0,067 × 0,070 m, a 0,168 m y un poco hacia −X;
- manos de 0,072 m de alto que abrazan el carrete con tres dedos gordos apilados (a ±2,4 cm) y el pulgar arriba;
- carrete de 0,083 m de diámetro y 0,064 m de alto (tapas de 0,011, bobina de 0,067 de diámetro con dos vueltas),
  inclinado 13° hacia quien mira, con el centro a 0,215 m; cinta violeta en la muñeca izquierda con colas en V.
La hoja no es un plano: de frente y en tres cuartos los dos iris miran hacia la derecha de la imagen y en el primer
plano hacia la nariz. El modelo tiene la cara simétrica y los iris hacia la nariz, como en el primer plano.

Lo propio de Pip:
- Huesos extra `OrejaPunta.L/R`, hijos de `Oreja.L/R` (28 en total, como en la v1).
- Agarre (`agarre`): el marco del carrete en la mano, en reposo. La palma mira hacia delante con el brazo colgando; los
  dedos rodean la bobina. El carrete (malla aparte, origen en su base) va emparentado a `RightHand` justo en ese marco
  y la IK (`alcanzar`) lleva las dos manos a él. No hay huesos de dedos: van rígidos con `Hand`.
- `Cinta_Violeta` (malla aparte, origen en el centro de la cinta) va emparentada a `LeftForeArm`. Las dos salen en
  Pip.fbx como nodos hijos de esos huesos; el carrete sale además solo en Carrete.fbx.
- Clips: Reposo (60 f), Hablar (48 f), Caminar (12 f), Llevar (12 f) y Sorpresa (64 f), con el mismo código que en la v1
  (en Llevar la IK vuelve a llevar las manos al carrete, ahora con los dedos alrededor). Nuevos, para el corto:
  Correr (10 f, bucle, sin carrete: carrerita a saltitos; el pie apoyado retrocede a 2,85 m/s → 0,95 m por ciclo),
  CorrerCarrete (10 f, bucle, trote abrazando el carrete: 1,29 m/s → 0,43 m por ciclo), Tropezar (22 f: las manos se
  separan y suelta el carrete en el fotograma 8; acaba encogido), Recoger (24 f, bucle, agachado, sin carrete) y
  Oreja (30 f: se toca la oreja doblada con la izquierda y aprieta el carrete contra el pecho con la derecha).
  `avance_por_ciclo` mide lo que avanza cada carrera para que no patine.
"""

import copy
import math
import os
import shutil
import sys
import tempfile

import bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from personaje_base import *  # noqa: E402,F401,F403
from personaje_base import _giro_local, _guardar, _leer, _sobre_fondo  # noqa: E402
from personaje_detalles import panel_detalles  # noqa: E402

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/pip/pip_v2.blend")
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
    "Pelaje": color("#cfa57c"),        # beis
    "PelajeSombra": color("#b1875f"),  # fondo de los surcos de los dedos de los pies
    "PelajeClaro": color("#dabb97"),   # crema: cara de los ojos a la barbilla, hocico, rabo
    "OrejaDentro": color("#d08766"),   # rosado del interior de las orejas
    "Ojos": color("#e4cbad"),          # blanco del ojo (cálido)
    "Iris": color("#4f3122"),
    "Brillo": (color("#f7e6cf"), 0.35),
    "Pestanas": color("#472c1f"),      # párpados, cejas y surco del hocico
    "Nariz": color("#6f452e"),         # nariz; también las costuras del peto
    "Boca": color("#985a3e"),          # dentro de la boca (y la sombra bajo el pliegue de la oreja doblada)
    "Lengua": color("#c67655"),
    "Camisa": color("#d4b893"),
    "Peto": color("#7c5c39"),          # marrón verdoso apagado
    "Boton": color("#c1894f"),
}
VIOLETA = color("#84418c")
MAT_CARRETE = {"Madera": color("#b07849"), "MaderaOscura": color("#6a4128"), "Violeta": VIOLETA}
MAT_CINTA = {"Violeta": VIOLETA}

# ---------------------------------------------------------------- esqueleto (el del gato, con las medidas de Pip)

HUESOS = esqueleto_chibi(
    cadera=0.14, columna=0.185, pecho=0.245, cuello=0.31, base_cabeza=0.35, craneo=0.59,
    clavicula=(0.02, 0.297), hombro=(0.064, 0.0, 0.29), codo=(0.099, -0.004, 0.232),
    muneca=(0.131, -0.012, 0.178), fin_mano=(0.142, -0.016, 0.13),
    pierna_x=0.046, rodilla=(0.0465, -0.004, 0.092), tobillo=(0.048, 0.0, 0.045),
    dedos=(0.054, -0.035, 0.014), punta=(0.057, -0.072, 0.014),
    oreja=((0.06, 0.03, 0.56), (0.07, 0.03, 0.66)),
    cola=((-0.004, 0.066, 0.166), (-0.009, 0.088, 0.168), (-0.012, 0.104, 0.169), (-0.013, 0.118, 0.169)),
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



def potencia(v, e):
    """Potencia con signo (superelipses)."""
    return math.copysign(abs(v) ** e, v)


def rejilla(p, nombre, anillos, mat, huesos, matriz=None, cerrar_base=False, cerrar_punta=False):
    """Malla por anillos cerrados del mismo número de puntos (o un solo punto: polo), de abajo arriba o de la base a la
    punta. Guarda los vértices por anillo en `parte.filas` y las caras en `parte.caras_filas[i][k]`, para pintar por
    líneas de la malla (`pintar_filas`)."""
    bm = p.bm
    filas = [[bm.verts.new(q) for q in an] for an in anillos]
    n = max(len(f) for f in filas)
    caras, por_fila = [], []
    for r0, r1 in zip(filas, filas[1:]):
        fila = []
        for k in range(n):
            j = (k + 1) % n
            quad = []
            for v in (r0[k % len(r0)], r0[j % len(r0)], r1[j % len(r1)], r1[k % len(r1)]):
                if v not in quad:
                    quad.append(v)
            fila.append(bm.faces.new(quad) if len(quad) >= 3 else None)
        por_fila.append(fila)
        caras += [f for f in fila if f is not None]
    if cerrar_base and len(filas[0]) >= 3:
        caras.append(bm.faces.new(list(reversed(filas[0]))))
    if cerrar_punta and len(filas[-1]) >= 3:
        caras.append(bm.faces.new(filas[-1]))
    parte = p._parte(nombre, huesos, matriz)
    parte.filas, parte.caras_filas = filas, por_fila
    return p._cerrar(parte, [v for f in filas for v in f], caras, mat)


def repartir_pesos(p, parte, tramos):
    """Reparte los anillos de una `rejilla` entre huesos: [(primer anillo, último anillo, [huesos])]. El último que
    nombra un vértice manda (así funciona `construir`)."""
    for i0, i1, huesos in tramos:
        sub = p._parte(f"{parte.nombre}·{i0}", huesos, parte.matriz)
        sub.verts = [v for f in parte.filas[i0:i1 + 1] for v in f]


def pintar_filas(p, parte, mat, quien):
    """Pinta las caras (i, k) de una `rejilla` donde quien(i, k) es verdadero."""
    m = p._mat(mat)
    for i, fila in enumerate(parte.caras_filas):
        for k, f in enumerate(fila):
            if f is not None and f.is_valid and quien(i, k):
                f.material_index = m


# ---------------------------------------------------------------- cabeza

ZC, ALTO_ARRIBA, ALTO_ABAJO = 0.433, 0.156, 0.0865    # centro, hasta el cráneo (0,589) y hasta la barbilla (0,3465)
CAB_A, CAB_P, CAB_Y = 0.141, 0.128, 0.02              # media anchura, media profundidad y centro (de la hoja)
CAB_C = Vector((0.0, CAB_Y, ZC))


def perfil_cabeza(el):
    """Altura y radio relativo de la cabeza a la elevación `el` (radianes): superelipses, más llena que una bola."""
    s, c = math.sin(el), max(0.0, math.cos(el))
    n = 2.3 if s >= 0 else 2.7
    return ZC + (ALTO_ARRIBA if s >= 0 else -ALTO_ABAJO) * abs(s) ** (2 / n), c ** (2 / n)


def punto_cabeza(az, el):
    """Punto de la cabeza. `az` en grados: 0 delante (−Y), + hacia +X. La mitad de abajo de la cara sobresale 2,3 cm
    (mofletes, hocico y barbilla) y alrededor de la nariz hay un bulto más."""
    z, rad = perfil_cabeza(math.radians(el))
    a = math.radians(az)
    x = CAB_A * rad * math.sin(a)
    y = CAB_Y - CAB_P * rad * math.cos(a)
    delante = max(0.0, math.cos(a))
    y -= 0.0235 * suave(0.447, 0.411, z) * delante ** 1.3 * min(1.0, rad / 0.5)
    y -= 0.0275 * math.exp(-(abs(x) / 0.031) ** 2.4 - ((z - 0.4435) / (0.0255 if z > 0.4435 else 0.026)) ** 2) * delante
    return Vector((x, y, z))


AZ_CABEZA = [0, 4, 8, 12, 16, 21, 27, 33, 40, 48, 57, 67, 78, 90, 104, 120, 138, 158]
AZ_CABEZA = [-a for a in reversed(AZ_CABEZA[1:])] + AZ_CABEZA + [180]
EL_CABEZA = [-78, -66, -56, -47, -39, -32, -26, -20.5, -15.5, -11, -7, -3, 1, 4.5, 8, 11.5, 15.5, 20, 25, 30.5, 37, 44, 52, 61, 71, 81]
cabeza = rejilla(pj, "Cabeza", [[(0.0, 0.004, ZC - ALTO_ABAJO)]] + [[punto_cabeza(az, el) for az in AZ_CABEZA] for el in EL_CABEZA]
                 + [[(0.0, CAB_Y, ZC + ALTO_ARRIBA)]], "Pelaje", ["Head"])


def crema_cara(q):
    """Cara crema: de debajo de los ojos a la barbilla, ±58° alrededor del frente, con una cúpula en el hocico (alturas
    reales: la hoja se ve desde 4° más arriba, así que lo que sobresale se pinta más bajo)."""
    az = abs(math.degrees(math.atan2(q.x, -(q.y - 0.01))))
    e = 4.0 if q.z > 0.3935 else 2.2
    ancho = (az / 58.0) ** e + (abs(q.z - 0.3935) / 0.0405) ** e
    f1 = ancho ** (1 / e) - 1.0
    f2 = math.hypot(q.x / 0.0365, (q.z - 0.4335) / 0.0345) - 1.0 if q.y < 0 else 9.0
    return min(f1, f2)


pj.pintar(cabeza, "PelajeClaro", crema_cara)


def petalo(nombre, puntos, radios, ancho_dir, mat="Pelaje", huesos=("Head",), seg=12, pasos=3):
    """Mechón gordo de punta redonda: tubo aplastado por `puntos`."""
    return tubo_ancho(pj, nombre, puntos, radios, [ancho_dir] * len(puntos), mat, list(huesos), seg=seg, pasos=pasos,
                      tapas=("redonda", "redonda"), tapa_k=0.9)


for s in (1, -1):
    lado = "L" if s > 0 else "R"
    # Dos pétalos en cada mejilla, pegados a la cara por delante y despegados por detrás.
    petalo(f"Mejilla{lado}0", [(s * 0.1050, -0.046, 0.4325), (s * 0.1250, -0.020, 0.4305), (s * 0.1385, 0.000, 0.4280), (s * 0.1470, 0.0115, 0.4265)],
           [(0.0150, 0.0070), (0.0180, 0.0095), (0.0165, 0.0095), (0.0105, 0.0072)], (0, 0.15, 1), seg=8, pasos=2)
    petalo(f"Mejilla{lado}1", [(s * 0.0930, -0.046, 0.3935), (s * 0.1130, -0.020, 0.3925), (s * 0.1265, 0.001, 0.3905), (s * 0.1350, 0.0125, 0.3890)],
           [(0.0140, 0.0070), (0.0165, 0.0092), (0.0155, 0.0090), (0.0098, 0.0068)], (0, 0.15, 1), seg=8, pasos=2)
# Copete: un pétalo alto y otro tumbado, los dos hacia +X.
petalo("Copete0", [(-0.0105, 0.029, 0.566), (-0.005, 0.0275, 0.588), (0.0045, 0.0255, 0.6045), (0.0100, 0.0245, 0.6115)],
       [(0.0165, 0.0135), (0.0185, 0.0150), (0.0160, 0.0130), (0.0105, 0.0095)], (1, 0, -0.45), seg=10, pasos=2)
petalo("Copete1", [(0.006, 0.016, 0.5765), (0.0175, 0.0145, 0.5855), (0.0295, 0.0135, 0.5915), (0.0360, 0.013, 0.5935)],
       [(0.0130, 0.0125), (0.0148, 0.0135), (0.0138, 0.0125), (0.0098, 0.0094)], (0.35, -0.5, 1), seg=10, pasos=2)

# ---- orejas


def oreja(nombre, izq, der, gruesos, huesos, pasos=2, seg=18, hueco=None, u_hueco=0.66, dentro=None, ex=0.8):
    """Oreja de cinta: borde izquierdo y derecho (en la imagen de frente) punto a punto, y medio grueso. Sección de
    superelipse; `hueco(t)` hunde la cara de dentro (la del lado W × T) entre ±u_hueco. `dentro`: dirección de la cara
    de dentro en el primer anillo."""
    L, R = curva([Vector(q) for q in izq], pasos), curva([Vector(q) for q in der], pasos)
    G = curva(list(gruesos), pasos)
    n = len(L)
    C = [(a + b) / 2 for a, b in zip(L, R)]
    largo = [0.0]
    for a, b in zip(C, C[1:]):
        largo.append(largo[-1] + (b - a).length)
    signo = 1.0
    anillos, marcos = [], []
    for i in range(n):
        W = (R[i] - L[i]) / 2
        T = (C[min(i + 1, n - 1)] - C[max(i - 1, 0)]).normalized()
        M = W.cross(T)
        if M.length < 1e-9:
            M = marcos[-1][2].copy()
        M.normalize()
        if i == 0 and dentro is not None and M.dot(Vector(dentro)) < 0:
            signo = -1.0
        M = M * signo
        marcos.append((C[i], W, M))
        t = largo[i] / (largo[-1] or 1.0)
        an = []
        for k in range(seg):
            a = 2 * math.pi * (k + 0.5) / seg
            u, m = potencia(math.cos(a), ex), potencia(math.sin(a), ex)
            h = 0.0
            if hueco and m > 0 and abs(u) < u_hueco:
                h = hueco(t) * (1 - (abs(u) / u_hueco) ** 2.2)
            an.append(C[i] + W * u + M * (m * G[i] - h))
        anillos.append(an)
    anillos[0] = anillos[0]
    parte = rejilla(pj, nombre, anillos[:-1] + [[C[-1]]], "Pelaje", huesos, cerrar_base=True)
    parte.marcos, parte.largo, parte.seg, parte.ex = marcos, largo, seg, ex
    return parte


# Oreja derecha (−X): de pie, la cara de dentro mira 17° hacia fuera y se vence hacia delante.
PSI = math.radians(17)
W_R = Vector((math.cos(PSI), -math.sin(PSI), 0.0))
N_R = Vector((-math.sin(PSI), -math.cos(PSI), 0.0))
EJE_R = [(0.535, -0.0615, 0.046, 0.030), (0.556, -0.0635, 0.0455, 0.0372), (0.578, -0.0655, 0.0445, 0.0432), (0.600, -0.0671, 0.043, 0.0488),
         (0.620, -0.0682, 0.041, 0.0534), (0.640, -0.0691, 0.0388, 0.0562), (0.660, -0.0698, 0.036, 0.0571), (0.680, -0.0704, 0.0325, 0.0560),
         (0.700, -0.0709, 0.028, 0.0528), (0.720, -0.0716, 0.0225, 0.0478), (0.738, -0.0728, 0.0175, 0.0412), (0.7545, -0.0745, 0.0125, 0.0333),
         (0.768, -0.0758, 0.0085, 0.0245), (0.777, -0.0767, 0.006, 0.0155), (0.7822, -0.0771, 0.0045, 0.0072), (0.7838, -0.0772, 0.004, 0.0001)]
G_R = [0.0155, 0.0155, 0.0155, 0.0155, 0.0155, 0.0155, 0.0152, 0.0148, 0.0143, 0.0137, 0.013, 0.012, 0.0105, 0.0085, 0.0055, 0.0005]


def hueco_r(t):
    return 0.0095 * suave(0.02, 0.2, t) * suave(0.93, 0.72, t)


izq_r = [Vector((x, y, z)) - W_R * hw for z, x, y, hw in EJE_R]
der_r = [Vector((x, y, z)) + W_R * hw for z, x, y, hw in EJE_R]
oreja_r = oreja("OrejaR", izq_r, der_r, G_R, ["Oreja.R", "OrejaPunta.R", "Head"], pasos=2, seg=18, hueco=hueco_r, u_hueco=0.66, dentro=N_R)


def eje_r(z):
    """Centro (x, y) de la oreja de pie a la altura z."""
    for (z0, x0, y0, _h0), (z1, x1, y1, _h1) in zip(EJE_R, EJE_R[1:]):
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0)
            return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
    return (EJE_R[0] if z < EJE_R[0][0] else EJE_R[-1])[1:3]


def rosa_r(q):
    """Rosa del hueco de la oreja de pie: óvalo alargado, ancho a 0,667 m, redondo arriba y en punta abajo."""
    ex_, ey = eje_r(q.z)
    u = (q.x - ex_) * W_R.x + (q.y - ey) * W_R.y
    m = (q.x - ex_) * N_R.x + (q.y - ey) * N_R.y
    v = (q.z - 0.664) / (0.0835 if q.z > 0.664 else 0.125)
    w = 0.0325 * max(0.0, 1 - abs(v) ** (2.1 if v > 0 else 1.9)) ** (0.5 if v > 0 else 0.75) if abs(v) < 1 else -0.02
    return max(abs(u) - w, -(m + 0.0015))


pj.pintar(oreja_r, "OrejaDentro", rosa_r)
HUESOS["Oreja.R"] = ((-0.0635, 0.0455, 0.553), (-0.069, 0.0388, 0.64), "Head")
HUESOS["OrejaPunta.R"] = ((-0.069, 0.0388, 0.64), (-0.0772, 0.004, 0.7838), "Oreja.R")

# Oreja izquierda (+X): medida en el plano que mira 30° hacia −X (a: hacia la derecha de la imagen; b: hacia quien mira).
EA = Vector((math.cos(math.radians(30)), -math.sin(math.radians(30)), 0.0))
EB = Vector((-math.sin(math.radians(30)), -math.cos(math.radians(30)), 0.0))


def abz(a, z, b):
    return EA * a + EB * b + Vector((0, 0, z))


FILAS_L = [  # (borde izquierdo a, z, b), (borde derecho a, z, b), medio grueso
    ((0.004, 0.572, -0.058), (0.108, 0.492, -0.044), 0.0125),
    ((0.0135, 0.600, -0.0626), (0.1145, 0.530, -0.046), 0.0125),
    ((0.0290, 0.6195, -0.0665), (0.1185, 0.562, -0.056), 0.0125),
    ((0.0430, 0.6330, -0.0690), (0.1200, 0.594, -0.066), 0.0125),
    ((0.0555, 0.6385, -0.0580), (0.1250, 0.6130, -0.0640), 0.0130),
    ((0.0590, 0.6200, -0.0435), (0.1360, 0.6125, -0.0590), 0.0135),
    ((0.0720, 0.5950, -0.0370), (0.1530, 0.5965, -0.0565), 0.0145),
    ((0.0855, 0.5680, -0.0330), (0.1628, 0.5710, -0.0550), 0.0150),
    ((0.0990, 0.5480, -0.0310), (0.1645, 0.5460, -0.0515), 0.0146),
    ((0.1150, 0.5315, -0.0320), (0.1605, 0.5275, -0.0465), 0.0132),
    ((0.1310, 0.5190, -0.0355), (0.1520, 0.5160, -0.0430), 0.0100),
    ((0.1425, 0.5118, -0.0400), (0.1430, 0.5118, -0.0402), 0.0010),
]
PASOS_L = 3
izq_l = [abz(*f[0]) for f in FILAS_L]
der_l = [abz(*f[1]) for f in FILAS_L]


def hueco_l(t):
    return 0.009 * suave(0.42, 0.3, t)


oreja_l = oreja("OrejaL", izq_l, der_l, [f[2] for f in FILAS_L], ["OrejaPunta.L"], pasos=PASOS_L, hueco=hueco_l, u_hueco=0.75, dentro=EB, ex=0.82)
repartir_pesos(pj, oreja_l, [(0, 3 * PASOS_L - 1, ["Oreja.L"]), (3 * PASOS_L, 5 * PASOS_L, ["Oreja.L", "OrejaPunta.L"])])
# El pliegue, alisado: sin arista donde la cinta gira.
_pliegue = [v for f in oreja_l.filas[3 * PASOS_L - 1:6 * PASOS_L + 1] for v in f]
for _ in range(4):
    bmesh.ops.smooth_vert(pj.bm, verts=_pliegue, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)


def en_rosa_l(i, k):
    """Rosa de la oreja doblada: la cara de dentro del tramo que sube (hasta el pliegue)."""
    if i >= 4 * PASOS_L + 1:
        return False
    a = 2 * math.pi * (k + 1.0) / oreja_l.seg
    return math.sin(a) > 0 and -0.30 < potencia(math.cos(a), oreja_l.ex) < 0.9


# En la hoja este hueco está en sombra bajo el pliegue (rojizo oscuro, el de la boca) y rosa abajo, junto a la cabeza.
pintar_filas(pj, oreja_l, "Boca", en_rosa_l)
pintar_filas(pj, oreja_l, "OrejaDentro", lambda i, k: i < 2 * PASOS_L and en_rosa_l(i, k))
CIMA_L = (izq_l[4] + der_l[4]) / 2
HUESOS["Oreja.L"] = (tuple((izq_l[0] + der_l[0]) / 2), tuple(CIMA_L), "Head")
HUESOS["OrejaPunta.L"] = (tuple(CIMA_L), tuple(der_l[-1]), "Oreja.L")

# ---- cara: ojos, cejas, hocico, nariz, boca (proyectados desde delante, como se ven en la hoja)

OJO_Z, OJO_X = 0.4695, 0.0665      # la hoja lo pinta a 0,463 m: se ve desde 4° más arriba


def ovalo(ax, ay, n=24, huevo=0.0):
    return [(ax * math.cos(2 * math.pi * k / n), ay * math.sin(2 * math.pi * k / n) * (1 - huevo * math.sin(2 * math.pi * k / n)))
            for k in range(n)]


for s in (1, -1):
    lado = "L" if s > 0 else "R"
    o = Vector((s * OJO_X, 0.0, OJO_Z))
    pj.calco(f"Ojo{lado}", cabeza, ovalo(0.0318, 0.0378, 28), "Ojos", ["Head"], o, separacion=0.0014, escalas=(1.0, 0.8, 0.55, 0.28))
    # Iris alto, pegado al lado de la nariz: el blanco queda como media luna por fuera.
    iris_c = o + Vector((-s * 0.0125, 0, 0.0))
    pj.calco(f"Iris{lado}", cabeza, ovalo(0.0193, 0.0345, 28), "Iris", ["Head"], iris_c, separacion=0.0026, escalas=(1.0, 0.7, 0.35))
    # Brillo arriba a la derecha de la imagen en los dos ojos, como en la hoja (la luz no se refleja).
    pj.calco(f"Brillo{lado}", cabeza, ovalo(0.0053, 0.0077, 14), "Brillo", ["Head"], iris_c + Vector((0.0058, 0, 0.0190)),
             separacion=0.0038, escalas=(1.0, 0.4))
    # Párpado: grueso por arriba; por fuera baja hasta debajo de la mitad y por dentro acaba en el alto del iris.
    lin, anch = [], []
    for ang in (-52, -38, -24, -10, 5, 20, 35, 50, 65, 80, 95, 110, 124, 137, 149, 158):
        a = math.radians(ang)
        w = 0.0004 + 0.0100 * math.exp(-((ang - 98) / 46.0) ** 2) + 0.0026 * suave(-50, -10, ang) * suave(90, 40, ang)
        lin.append((s * math.cos(a) * (0.0312 + w * 0.42), math.sin(a) * (0.0372 + w * 0.42)))
        anch.append(w)
    anch[0] = anch[-1] = 0.0
    pj.trazo(f"Parpado{lado}", cabeza, lin, anch, "Pestanas", ["Head"], o, separacion=0.0040, relieve=0.0012, pasos=2)
    # Ceja: arco gordo, en punta por fuera y redondo por dentro.
    pj.trazo(f"Ceja{lado}", cabeza, [(s * 0.0885, 0.5315), (s * 0.0830, 0.5425), (s * 0.0745, 0.5500), (s * 0.0650, 0.5540), (s * 0.0565, 0.5545),
                                     (s * 0.0510, 0.5535), (s * 0.0488, 0.5528)],
             [0.0005, 0.0034, 0.0062, 0.0080, 0.0082, 0.0060, 0.0], "Pestanas", ["Head"], Vector((0, 0, 0)), separacion=0.0022, relieve=0.0008)

# Hocico: dos almohadillas crema bajo la nariz, unidas, con la muesca en medio: su borde de abajo es lo alto de la boca
# (la «w»). Por arriba se hunden en la cara y no dejan arista.
H_C = 0.4335


def hocico_def(q, d):
    x, y, z = q
    lobulo = math.exp(-((abs(x) - 0.0135) / 0.0115) ** 2)
    if d.z < 0.35:
        z += 0.0050 * math.exp(-(x / 0.0058) ** 2) * suave(0.35, -0.5, d.z)
        y *= 1.0 + 0.22 * lobulo * suave(0.35, -0.3, d.z)
    y *= 1.0 - 0.75 * suave(0.05, 0.85, d.z)
    return (x, y, z)


pa, _na = pj.rayo(cabeza, Vector((0.0, -0.5, H_C)), FRENTE)
almohadillas = [pj.forma("Hocico", pa + Vector((0, 0.0068, 0)), (0.0320, 0.0120, 0.0138), "PelajeClaro", ["Head"], seg=28, anillos=16,
                         deformar=hocico_def)]
p_nariz, n_nariz = pj.rayo([cabeza] + almohadillas, Vector((0, -0.5, 0.4500)), FRENTE)


def nariz_def(q, d):
    """Triángulo redondeado: ancho por arriba, más estrecho abajo."""
    x, y, z = q
    x *= 1.0 + 0.26 * d.z - 0.10 * max(0.0, -d.z)
    z = z * (0.90 if d.z > 0 else 1.0)
    return (x, y, z)


pj.forma("Nariz", p_nariz + Vector((0, -0.0022, 0.0004)), (0.0152, 0.0105, 0.0098), "Nariz", ["Head"], seg=18, anillos=11, deformar=nariz_def)
# Surco del hocico, de la nariz a la boca.
pj.trazo("Surco", [cabeza] + almohadillas, [(0.0, 0.4425), (0.0, 0.4355), (0.0, 0.4280)], [0.0016, 0.0016, 0.0012], "Pestanas",
         ["Head"], Vector((0, 0, 0)), separacion=0.0012)
# Boca abierta: U ancha por arriba y redonda abajo, con la lengua dentro.
BOCA_C = Vector((0.0, 0.0, 0.4065))


def borde_boca(t):
    """Contorno de la boca: t de 0 (comisura +X) a π (comisura −X) por abajo."""
    return (0.0288 * potencia(math.cos(t), 0.84) * (1 - 0.12 * math.sin(t) ** 2), 0.0194 - 0.0439 * math.sin(t) ** 1.2)


def techo_boca(x):
    """Lo alto de la boca: justo por debajo del borde de las almohadillas (la «w»), que sube hacia las comisuras."""
    w = H_C - 0.0120 + 0.0050 * math.exp(-(x / 0.0058) ** 2) + 0.0042 * ((abs(x) - 0.0135) / 0.0135) ** 2 - 0.0012
    return min(w, 0.4262) - BOCA_C.z


boca = [borde_boca(math.pi * k / 18) for k in range(19)] + [(x, techo_boca(x)) for x in (-0.024, -0.018, -0.0135, -0.009, -0.0045, 0.0, 0.0045, 0.009, 0.0135, 0.018, 0.024)]
pj.calco("Boca", cabeza, boca, "Boca", ["Head"], BOCA_C, separacion=0.0012, escalas=(1.0, 0.75, 0.5, 0.25))
# Lengua: la parte baja de la boca, con el lomo en arco.
lengua = []
for k in range(21):
    t = math.pi * k / 20
    x, z = borde_boca(t)
    if z < -0.003:
        lengua.append((x * 0.95, z * 0.965))
xs = max(q[0] for q in lengua)
lengua += [(-xs * math.cos(math.pi * k / 10), -0.003 + 0.0105 * math.sin(math.pi * k / 10) ** 0.8) for k in range(1, 10)]
pj.calco("Lengua", cabeza, lengua, "Lengua", ["Head"], BOCA_C, separacion=0.0024, escalas=(1.0, 0.6, 0.25))

# ---------------------------------------------------------------- cuerpo y ropa

TORSO = [  # camisa (el cuerpo de debajo no se ve): (z, cx, cy, rx, ry)
    (0.178, 0.0, 0.003, 0.0700, 0.0560),
    (0.20, 0.0, 0.002, 0.0690, 0.0590),
    (0.24, 0.0, 0.001, 0.0700, 0.0605),
    (0.275, 0.0, 0.001, 0.0715, 0.0605),
    (0.303, 0.0, 0.002, 0.0710, 0.0575),
    (0.322, 0.0, 0.003, 0.066, 0.053),
    (0.337, 0.0, 0.005, 0.0545, 0.0465),
    (0.3455, 0.0, 0.006, 0.0425, 0.0405),
    (0.352, 0.0, 0.006, 0.034, 0.034),
    (0.366, 0.0, 0.006, 0.030, 0.030),
]
torso = pj.loft("Camisa", TORSO, "Camisa", ["Hips", "Spine", "Spine1", "Neck"], seg=24, pasos=2)
# Cuello de la camisa: un reborde fino bajo la barbilla.
pj.tubo("Cuello", [(0.0395 * math.sin(2 * math.pi * k / 16), 0.006 - 0.0385 * math.cos(2 * math.pi * k / 16), 0.3475) for k in range(16)],
        [0.0042] * 16, "Camisa", ["Spine1", "Neck"], seg=5, pasos=1, cerrado=True)

# Pantalón en campana: cintura de ±0,071 m que se abre hasta las vueltas, con el pliegue entre las piernas.
PANTALON = [(0.1165, 0.0, 0.003, 0.020, 0.012), (0.1180, 0.0, 0.003, 0.070, 0.045), (0.1260, 0.0, 0.003, 0.0950, 0.0640), (0.1400, 0.0, 0.003, 0.0990, 0.0705),
            (0.1560, 0.0, 0.003, 0.0975, 0.0725), (0.1760, 0.0, 0.002, 0.0930, 0.0725), (0.1980, 0.0, 0.0015, 0.0865, 0.0705), (0.2170, 0.0, 0.001, 0.0805, 0.0685),
            (0.2320, 0.0, 0.001, 0.0765, 0.0670), (0.2365, 0.0, 0.001, 0.0740, 0.0645)]


def forma_pantalon(th, z):
    """Surco de la entrepierna delante y detrás, cada vez más hondo y estrecho hacia abajo."""
    d = min(abs((th + 180) % 360 - 180), abs((th % 360) - 180))
    return 1.0 - 0.07 * suave(0.185, 0.150, z) * math.exp(-(d / 20.0) ** 2) - 0.38 * suave(0.158, 0.124, z) * math.exp(-(d / 15.0) ** 2)


pantalon = pj.loft("Pantalon", PANTALON, "Peto", ["Hips", "Spine", "LeftUpLeg", "RightUpLeg"], seg=28, pasos=2, forma=forma_pantalon)
# La cintura va con las caderas y la columna; lo de abajo, también con los muslos.
alto = pj._parte("PantalonAlto", ["Hips", "Spine"])
alto.verts = [v for v in pantalon.verts if v.co.z > 0.165]
VUELTAS = {}
for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    # Vuelta gruesa, inclinada (más alta por fuera), abierta por abajo.
    b0, b1 = Vector((s * 0.0545, 0.001, 0.1045)), Vector((s * 0.0490, 0.001, 0.1425))
    ej = (b1 - b0).normalized()
    pts = [b0 + ej * t for t in (0.0080, 0.0005, 0.0, 0.0025, 0.0065, 0.0130, 0.0260, 0.0322, 0.0358, 0.0366)]
    VUELTAS[lado] = pj.tubo(f"Vuelta{lado}", pts, [(r, r * 1.21) for r in (0.0430, 0.0470, 0.0500, 0.0528, 0.0543, 0.0548, 0.0548, 0.0541, 0.0520, 0.0480)],
                            "Peto", ["Hips", f"{lado}UpLeg"], seg=18, pasos=1, ancho=(1, 0, 0), tapas=("plana", "plana"))
    # La pierna (gruesa, casi pegada a la otra) sale de la misma malla que el pie, más abajo.

EJE_BRAZO = (Vector(HUESOS["LeftForeArm"][0]) - Vector(HUESOS["LeftArm"][0])).normalized()


def lado_x(v, s):
    return Vector((v[0] * s, v[1], v[2]))


for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    eje = lado_x(EJE_BRAZO, s)
    boca_m = lado_x((0.0790, -0.0020, 0.2665), s)
    # Manga corta en campana, con dobladillo.
    pj.tubo(f"Manga{lado}", [lado_x((0.034, 0.002, 0.322), s), lado_x((0.053, 0.0, 0.3105), s), lado_x((0.0665, -0.001, 0.2900), s), boca_m],
            [0.0215, 0.0262, 0.0285, 0.0300], "Camisa", [f"{lado}Shoulder", f"{lado}Arm", "Spine1"], seg=16, pasos=2,
            tapas=("redonda", "plana"))
    pj.tubo(f"Dobladillo{lado}", [boca_m - eje * 0.0085, boca_m - eje * 0.0065, boca_m + eje * 0.0005, boca_m + eje * 0.003, boca_m + eje * 0.001],
            [0.0300, 0.0318, 0.0324, 0.0308, 0.0270], "Camisa", [f"{lado}Arm"], seg=16, pasos=1, tapas=("plana", "plana"))
    # Brazo: del hombro (dentro de la manga) a la muñeca.
    pj.tubo(f"Brazo{lado}", [Vector(HUESOS[f"{lado}Arm"][0]), Vector(HUESOS[f"{lado}ForeArm"][0]), Vector(HUESOS[f"{lado}Hand"][0])],
            [0.0250, 0.0265, 0.0262], "Pelaje", [f"{lado}Shoulder", f"{lado}Arm", f"{lado}ForeArm"], seg=12, pasos=3)

# ---------------------------------------------------------------- manos: palma, tres dedos gordos y pulgar en torno al carrete

CARRETE_R, CARRETE_ALTO, TAPA, BOBINA_R = 0.0415, 0.064, 0.011, 0.0335


def agarre(lado):
    """Marco del carrete en la mano, en reposo: (centro, u1: hacia la palma, u2: hacia donde salen los dedos, eje de
    abajo arriba: del meñique al índice). La palma mira hacia delante con el brazo colgando y el pulgar hacia fuera."""
    s = 1.0 if lado == "Left" else -1.0
    w, f = Vector(HUESOS[f"{lado}Hand"][0]), Vector(HUESOS[f"{lado}Hand"][1])
    a = (f - w).normalized()
    p = Vector((0, -1, 0)) - a * a.dot(Vector((0, -1, 0)))
    p.normalize()
    z = p.cross(a) * s
    return w + a * 0.031 + p * 0.0655, -p, a, z.normalized()


for lado in ("Left", "Right"):
    O, u1, u2, zc = agarre(lado)

    def aro(fi, r, h, O=O, u1=u1, u2=u2, zc=zc):
        a = math.radians(fi)
        return O + (u1 * math.cos(a) + u2 * math.sin(a)) * r + zc * h

    H_MANO = [f"{lado}Hand", f"{lado}ForeArm"]
    giro_p = Matrix((u1, u2, zc)).transposed().to_4x4()     # columnas: grueso, largo y alto de la mano

    def palma_def(q, d):
        """Palma de peluche: dorso lleno, hueco suave hacia el carrete y más estrecha hacia la muñeca."""
        x, y, z = q
        if d.x < 0:
            x *= 0.80
        k = 1.0 - 0.20 * suave(0.1, 1.0, -d.y)
        return (x * (1.0 - 0.06 * suave(0.2, 1.0, -d.y)), y, z * k)

    pj.forma(f"Palma{lado}", O + u1 * 0.0635 + u2 * 0.006 - zc * 0.0105, (0.0275, 0.0360, 0.0372), "Pelaje", H_MANO, seg=16, anillos=12,
             deformar=palma_def, giro=giro_p)
    # Dedos gordos, casi pegados: solo las puntas se separan (surcos cortos, como en la hoja).
    for i, (h, r_, fin, rad) in enumerate(((0.0110, 0.0172, 33, 0.0500), (-0.0172, 0.0146, 35, 0.0488), (-0.0352, 0.0122, 31, 0.0505))):
        pts = [aro(4, 0.0625, h * 0.85), aro(17, 0.0590, h * 0.97), aro(28, rad + 0.0030, h), aro(fin, rad, h)]
        pj.tubo(f"Dedo{lado}{i}", pts, [r_ * 1.08, r_ * 1.10, r_ * 1.0, r_ * 0.90], "Pelaje", [f"{lado}Hand"], seg=9, pasos=2,
                ancho=zc, tapa_k=0.85)
    # Pulgar: sale del lado del índice, junto a la muñeca, y abraza el carrete por el otro lado, bajo la tapa.
    pj.tubo(f"Pulgar{lado}", [aro(-6, 0.0650, 0.0085), aro(-22, 0.0600, 0.0150), aro(-40, 0.0535, 0.0170), aro(-55, 0.0500, 0.0170)],
            [0.0135, 0.0135, 0.0125, 0.0108], "Pelaje", [f"{lado}Hand"], seg=8, pasos=2, tapa_k=0.9)

# ---------------------------------------------------------------- pies: cúpula con cuatro dedos tallados

PIE_A, PIE_L, PIE_ALTO = 0.0545, 0.0660, 0.0635
SURCOS = (-21.0, 12.0, 46.0)          # grados desde delante hacia fuera
AZ_PIE = sorted({-180.0, -140.0, -105.0, -78.0, -56.0, -42.0, 29.0, -4.5, 66.0, 84.0, 110.0, 145.0}
                | {g + d for g in SURCOS for d in (-9.5, -4.5, -1.1, 1.1, 4.5, 9.5)})
Z_PIE = (0.0, 0.0035, 0.009, 0.017, 0.025, 0.033, 0.040, 0.046, 0.0515, 0.056, 0.0595, 0.062)


def radio_pie(az, z):
    """Radio de la pata (relativo) en la dirección az (grados) a la altura z: cúpula de lados rectos, dedos algo
    abombados y surcos en V que se apagan hacia arriba."""
    t = min(1.0, z / PIE_ALTO)
    delante = max(0.0, math.cos(math.radians(az)))
    n = 2.7 - 0.55 * delante ** 2
    r = (1.0 - t ** n) ** (1 / n) * (1.0 + 0.10 * delante ** 4)
    r *= 0.93 + 0.07 * min(1.0, z / 0.0055) ** 0.6
    hondo = suave(0.0550, 0.036, z)
    g = 0.0
    for c in SURCOS:
        g = max(g, math.exp(-(max(0.0, abs(az - c) - 1.1) / 3.6) ** 1.2))
    r -= 0.105 * g * hondo * (1.0 - 0.35 * suave(0.020, 0.045, z))
    bordes = (-62.0,) + SURCOS + (82.0,)
    for a0, a1 in zip(bordes, bordes[1:]):
        if a0 < az < a1:
            # Cada dedo, una almohada: abombado en medio y más abajo que arriba.
            r += 0.050 * math.sin(math.pi * (az - a0) / (a1 - a0)) ** 0.8 * hondo * (1.0 - 0.4 * suave(0.02, 0.05, z))
    # Por detrás y por fuera el pie sube hacia la pierna sin escalón.
    atras = suave(62.0, 120.0, abs(az))
    r = max(r, atras * (0.60 + 0.20 * suave(0.066, 0.040, z)))
    return r


PIES = {}
for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    G = rot("Z", s * 5.0).to_3x3()
    c = Vector((s * 0.0615, -0.011, 0.0))
    anillos = []
    for z in Z_PIE:
        fila = []
        for az in AZ_PIE:
            a = math.radians(az)
            r = radio_pie(az, z)
            delante = math.cos(a)
            x = potencia(math.sin(a), 0.92) * PIE_A * r
            y = -potencia(delante, 0.92) * PIE_L * r
            # El empeine sube hacia el tobillo: lo más alto, un poco por detrás del centro.
            y += 0.010 * (z / PIE_ALTO) ** 2
            fila.append(c + G @ Vector((s * x, y, 0)) + Vector((0, 0, z)))
        anillos.append(fila if s > 0 else list(reversed(fila)))
    # Tobillo y pierna: del contorno del empeine al de la pierna, en curva por detrás y por fuera (por delante, pliegue),
    # y la pierna sube con los mismos anillos hasta dentro del pantalón: una sola malla, sin cruces.
    ultimo = anillos[-1]
    n_pie = len(anillos)
    for z, k, cx_, rx_, ry_ in ((0.0660, 0.50, 0.0475, 0.0390, 0.0412), (0.0735, 0.84, 0.0475, 0.0390, 0.0412), (0.0820, 0.97, 0.0473, 0.0390, 0.0412),
                                (0.0900, 1.0, 0.0472, 0.0388, 0.0410), (0.1020, 1.0, 0.0470, 0.0384, 0.0406), (0.1180, 1.0, 0.0468, 0.0382, 0.0404),
                                (0.1340, 1.0, 0.0466, 0.0372, 0.0394), (0.1460, 1.0, 0.0465, 0.0340, 0.0362)):
        pierna_c = Vector((s * cx_, 0.0005, 0.0))
        fila = []
        for q in ultimo:
            d = Vector((q.x - pierna_c.x, q.y - pierna_c.y, 0))
            d.normalize()
            borde = pierna_c + Vector((d.x * rx_, d.y * ry_, 0))
            m = Vector((q.x, q.y, 0)).lerp(borde, k)
            fila.append(Vector((m.x, m.y, z)))
        anillos.append(fila)
    pie = rejilla(pj, f"Pie{lado}", anillos, "Pelaje", [f"{lado}Foot", f"{lado}ToeBase"], cerrar_base=True, cerrar_punta=True)
    repartir_pesos(pj, pie, [(n_pie, n_pie + 2, [f"{lado}Foot", f"{lado}Leg"]), (n_pie + 3, n_pie + 5, [f"{lado}Leg", f"{lado}UpLeg"]),
                             (n_pie + 6, n_pie + 7, [f"{lado}UpLeg", "Hips"])])
    PIES[lado] = pie
    # Fondo de los surcos, en sombra: las caras que tocan la línea central de cada surco.
    n_az = len(AZ_PIE)

    def en_surco(i, k, s=s, n_az=n_az):
        idx = [k, (k + 1) % n_az]
        azs = [AZ_PIE[j] if s > 0 else AZ_PIE[n_az - 1 - j] for j in idx]
        return i <= 5 and any(all(abs(a - c_) < 1.2 for a in azs) for c_ in SURCOS)

    pintar_filas(pj, pie, "PelajeSombra", en_surco)


# ---- peto: babero, espalda, tirantes, botones y costuras


def densificar(contorno, paso=0.006):
    """Mete puntos en los lados largos de un contorno: el calco sigue la curva del cuerpo sin cortarlo."""
    out = []
    for (a, b) in zip(contorno, contorno[1:] + contorno[:1]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / paso))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out


# Babero: ±0,045 m arriba (z 0,303), se abre hacia la cintura.
babero = pj.calco("Babero", torso, densificar([(0.0410, 0.0590), (-0.0410, 0.0590), (-0.0460, 0.0550), (-0.0490, 0.0300), (-0.0550, 0.0010), (-0.0640, -0.0290),
                                               (0.0640, -0.0290), (0.0550, 0.0010), (0.0490, 0.0300), (0.0460, 0.0550)], 0.010), "Peto", ["Spine", "Spine1"],
                  Vector((0, 0, 0.2500)), separacion=0.0045, escalas=(1.0, 0.75, 0.45))
pj.engrosar(babero, 0.006)
trasera = pj.calco("Trasera", torso, densificar([(0.0400, 0.0295), (-0.0400, 0.0295), (-0.0430, 0.0270), (-0.0715, -0.0105), (0.0715, -0.0105), (0.0430, 0.0270)], 0.010),
                   "Peto", ["Spine", "Spine1"], Vector((0, 0, 0.2400)), derecha=(-1, 0, 0), hacia=(0, -1, 0),
                   separacion=0.0050, escalas=(1.0, 0.75, 0.45))
pj.engrosar(trasera, 0.006)
for s in (1, -1):
    lado = "L" if s > 0 else "R"
    pts, nrms = [], []
    for kind, x, z, sep in (("f", 0.0360, 0.2915, 0.0090), ("f", 0.0390, 0.312, 0.0070), ("f", 0.0435, 0.333, 0.0052), ("a", 0.0450, 0.0, 0.0050),
                            ("b", 0.0455, 0.331, 0.0052), ("b", 0.0385, 0.300, 0.0060), ("b", 0.0310, 0.2640, 0.0075)):
        if kind == "f":
            p, nn = pj.rayo(torso, Vector((s * x, -0.5, z)), FRENTE)
        elif kind == "b":
            p, nn = pj.rayo(torso, Vector((s * x, 0.5, z)), -FRENTE)
        else:
            p, nn = pj.rayo(torso, Vector((s * x, 0.006, 0.6)), (0, 0, -1))
        pts.append(p + nn * sep)
        nrms.append(nn)
    pj.cinta(f"Tirante{lado}", pts, nrms, 0.0275, 0.0060, "Peto", ["Spine1", "Spine"], pasos=3)
    # Lengüeta redonda del tirante y botón con reborde.
    pb, nb = pj.rayo(torso, Vector((s * 0.0358, -0.5, 0.2900)), FRENTE)
    giro_b = nb.to_track_quat("Z", "Y").to_matrix().to_4x4()
    pj.forma(f"Lengueta{lado}", pb + nb * 0.0095, (0.0170, 0.0178, 0.0052), "Peto", ["Spine1"], seg=14, anillos=6, giro=giro_b)
    e1 = nb.orthogonal().normalized()
    e2 = nb.cross(e1)
    rejilla(pj, f"Boton{lado}", [[pb + nb * h + (e1 * math.cos(2 * math.pi * k / 16) + e2 * math.sin(2 * math.pi * k / 16)) * r for k in range(16)]
                                 for r, h in ((0.0112, 0.0120), (0.0130, 0.0135), (0.0137, 0.0158), (0.0131, 0.0176), (0.0117, 0.0183), (0.0107, 0.0177), (0.0070, 0.0179))]
            + [[pb + nb * 0.0181]], "Boton", ["Spine1"])

# Costuras, marcadas con una línea más oscura: centro delante y detrás, costados y bolsillos.
pj.trazo("CosturaDelante", pantalon, [(0.0, 0.228), (0.0, 0.200), (0.0, 0.172), (0.0, 0.152)], [0.0016] * 4, "Nariz", ["Hips"], Vector((0, 0, 0)), separacion=0.0008)
pj.trazo("CosturaDetras", pantalon, [(0.0, 0.230), (0.0, 0.205), (0.0, 0.180), (0.0, 0.152)], [0.0016] * 4, "Nariz", ["Hips"], Vector((0, 0, 0)),
         derecha=(-1, 0, 0), hacia=(0, -1, 0), separacion=0.0008)
for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    pj.trazo(f"CosturaPierna{lado}", pantalon, [(s * 0.0610, 0.190), (s * 0.0660, 0.168), (s * 0.0690, 0.146)], [0.0015] * 3, "Nariz", ["Hips", f"{lado}UpLeg"],
             Vector((0, 0, 0)), separacion=0.0008)
    pj.trazo(f"Bolsillo{lado}", pantalon, [(s * 0.0400, 0.212), (s * 0.0440, 0.1985), (s * 0.0520, 0.1905), (s * 0.0610, 0.1885), (s * 0.0720, 0.1905)], [0.0016] * 5, "Nariz",
             ["Hips"], Vector((0, 0, 0)), separacion=0.0008)
    pj.trazo(f"CosturaCuff{lado}", pantalon, [(s * 0.0745, 0.2000), (s * 0.0790, 0.1800), (s * 0.0825, 0.1560)], [0.0014] * 3, "Nariz", ["Hips", f"{lado}UpLeg"],
             Vector((0, 0, 0)), derecha=(-1, 0, 0), hacia=(0, -1, 0), separacion=0.0008)
# Costura de la cintura por detrás, donde acaba la trasera.
pj.trazo("CosturaCintura", [pantalon, trasera], [(-0.070, 0.2318), (-0.035, 0.2305), (0.0, 0.2300), (0.035, 0.2305), (0.070, 0.2318)], [0.0018] * 5, "Nariz", ["Hips", "Spine"],
         Vector((0, 0, 0)), derecha=(-1, 0, 0), hacia=(0, -1, 0), separacion=0.0010)

# Rabo: borla crema de bolas apretadas, algo hacia −X.
RABO_C = Vector((-0.013, 0.092, 0.1745))
for i, (dx, dy, dz, r) in enumerate(((0.0, 0.003, -0.0005, 0.0300), (0.0035, 0.003, 0.0125, 0.0215), (-0.0125, 0.003, 0.0042, 0.0212), (0.0138, 0.002, -0.0008, 0.0200),
                                     (-0.0088, 0.003, -0.0118, 0.0206), (0.0080, 0.003, -0.0130, 0.0206), (-0.0012, 0.0110, 0.0012, 0.0225))):
    pj.forma(f"Rabo{i}", RABO_C + Vector((dx, dy, dz)), (r, r, r), "PelajeClaro", ["Tail1", "Hips"] if i == 0 else ["Tail1"], seg=10, anillos=7)

# ---------------------------------------------------------------- montaje

rig, malla = pj.construir()

# ---------------------------------------------------------------- carrete (malla aparte, origen en su base)

pc = Personaje("Carrete", HUESOS, MAT_CARRETE)
for nombre, z0 in (("PestanaAbajo", 0.0), ("PestanaArriba", CARRETE_ALTO - TAPA)):
    pc.tubo(nombre, [(0, 0, z0 + t) for t in (0.0, 0.0012, 0.0035, TAPA - 0.0035, TAPA - 0.0012, TAPA)],
            [CARRETE_R - 0.0034, CARRETE_R - 0.0009, CARRETE_R, CARRETE_R, CARRETE_R - 0.0009, CARRETE_R - 0.0034], "Madera", ["Hips"], seg=30, pasos=1,
            tapas=("plana", "plana"))
# Bobina: vueltas de cinta, la de en medio más gorda, con los cantos marcados.
pc.tubo("Bobina", [(0, 0, z) for z in (0.0105, 0.0190, 0.0202, 0.0206, 0.0215, 0.0365, 0.0374, 0.0378, 0.0390, 0.0535)],
        [0.0325, 0.0330, 0.0328, 0.0337, 0.0345, 0.0345, 0.0337, 0.0326, 0.0330, 0.0325], "Violeta", ["Hips"], seg=26, pasos=1, tapas=("plana", "plana"))
for nombre, z0 in (("AgujeroAbajo", -0.0005), ("AgujeroArriba", CARRETE_ALTO - 0.0007)):
    pc.tubo(nombre, [(0, 0, z0), (0, 0, z0 + 0.0012)], [0.0135, 0.0135], "MaderaOscura", ["Hips"], seg=18, pasos=1, tapas=("plana", "plana"))
carrete = objeto_suelto(pc, "Carrete")

# ---------------------------------------------------------------- cinta de la muñeca izquierda (malla aparte)

CODO_L = Vector(HUESOS["LeftForeArm"][0])
MUNECA_L = Vector(HUESOS["LeftForeArm"][1])
EJE_ANT = (MUNECA_L - CODO_L).normalized()
FUERA = (Vector((1, 0, 0)) - EJE_ANT * EJE_ANT.x).normalized()       # lado de fuera de la muñeca
TANG = EJE_ANT.cross(FUERA).normalized()                              # tangente de la cinta en el lado de fuera
CINTA_C = MUNECA_L + EJE_ANT * -0.012
pcv = Personaje("Cinta", HUESOS, MAT_CINTA)
anillo_c = []
for k in range(18):
    a = 2 * math.pi * k / 18
    anillo_c.append(CINTA_C + (FUERA * math.cos(a) + TANG * math.sin(a)) * 0.0290)
pcv.cinta("Banda", anillo_c, lambda p: p - CINTA_C - EJE_ANT * (p - CINTA_C).dot(EJE_ANT), 0.0235, 0.0070, "Violeta", ["Hips"],
          cerrada=True, pasos=1)
# El lazo y sus colas se colocan después, con la pose de la hoja: el lazo mira afuera y las colas cuelgan.

# ---------------------------------------------------------------- poses con el carrete (IK sencilla)

BRAZOS = [(f"{l}{h}", e) for l in ("Right", "Left") for h, ejes in (("Arm", "XYZ"), ("ForeArm", "XYZ"), ("Hand", "XYZ"))
          for e in ejes]


def mano(rig, lado):
    pb = rig.pose.bones[f"{lado}Hand"]
    return (pb.head + pb.tail) / 2, (pb.tail - pb.head).normalized()


def agarre_pose(rig, lado):
    """El marco de `agarre` en la pose actual: (centro, u1, u2, eje)."""
    pb = rig.pose.bones[f"{lado}Hand"]
    m = pb.matrix @ pb.bone.matrix_local.inverted()
    O, u1, u2, zc = agarre(lado)
    r = m.to_3x3()
    return m @ O, r @ u1, r @ u2, r @ zc


def coste_sujetar(centro, sep=0.063, alto=-0.004):
    """Manos a los lados de `centro`, sin carrete (para «Sorpresa»): solo posición y dirección de la mano."""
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


def coste_carrete(centro, inclina=0.0, lados=("Right", "Left"), contacto=8.0, codo_x=0.086):
    """El carrete en `centro`, inclinado `inclina` grados hacia quien mira, con la palma de cada mano a su lado y algo
    por detrás (`contacto` grados)."""
    i = math.radians(inclina)
    eje = Vector((0, -math.sin(i), math.cos(i)))
    c, sn = math.cos(math.radians(contacto)), math.sin(math.radians(contacto))
    u = {"Right": Vector((-c, sn * math.cos(i), sn * math.sin(i))), "Left": Vector((c, sn * math.cos(i), sn * math.sin(i)))}

    def coste(r):
        t = 0.0
        for lado in lados:
            O, u1, _u2, zc = agarre_pose(r, lado)
            t += ((O - centro).length / 0.0025) ** 2 + 260.0 * (1 - zc.dot(eje)) + 160.0 * (1 - u1.dot(u[lado]))
            codo = r.pose.bones[f"{lado}ForeArm"].head
            t += (max(0.0, codo_x - abs(codo.x)) / 0.006) ** 2 + (max(0.0, codo.y - 0.03) / 0.01) ** 2
        return t
    return coste


reposo_rig(rig)
C_HOJA = Vector((0.0, -0.104, 0.2225))     # centro del carrete en la hoja: delante de la cintura (se pinta a 0,2155)
INCLINA_HOJA = 13.0
INICIO = {"RightArm": {"X": -15.0, "Z": 25.0}, "RightForeArm": {"X": -75.0}, "RightHand": {"Z": 80.0},
          "LeftArm": {"X": -15.0, "Z": -25.0}, "LeftForeArm": {"X": -75.0}, "LeftHand": {"Z": -80.0}}
POSE_HOJA = alcanzar(rig, INICIO, BRAZOS, coste_carrete(C_HOJA, INCLINA_HOJA), vueltas=60)
for _l in ("Right", "Left"):
    O, u1, u2, zc = agarre_pose(rig, _l)
    print(f"[ik] hoja {_l}: centro {tuple(round(v, 3) for v in O)} eje {tuple(round(v, 2) for v in zc)} palma {tuple(round(v, 2) for v in u1)} "
          f"codo {tuple(round(v, 3) for v in rig.pose.bones[_l + 'ForeArm'].head)}")

# El carrete va emparentado al hueso RightHand justo en el agarre de la mano derecha (con la pose de la hoja).
carrete.parent = rig
carrete.parent_type = "BONE"
carrete.parent_bone = "RightHand"
bpy.context.view_layer.update()
O, u1, u2, zc = agarre_pose(rig, "Right")
y_c = Vector((0, 1, 0)) - zc * zc.y
y_c.normalize()
x_c = y_c.cross(zc)
carrete.matrix_world = Matrix.Translation(O - zc * CARRETE_ALTO / 2) @ Matrix((x_c, y_c, zc)).transposed().to_4x4()
bpy.context.view_layer.update()

# Lazo: en el lado de la muñeca que, con el carrete en las manos, mira afuera y algo al frente (como en la hoja).
m_ant = rig.pose.bones["LeftForeArm"].matrix.to_3x3() @ rig.pose.bones["LeftForeArm"].bone.matrix_local.to_3x3().inverted()
LADO_LAZO = m_ant.inverted() @ Vector((0.86, -0.5, 0.12)).normalized()
LADO_LAZO = (LADO_LAZO - EJE_ANT * LADO_LAZO.dot(EJE_ANT)).normalized()
CAIDA_CINTA = (m_ant.inverted() @ Vector((0.04, -0.10, -1))).normalized()       # abajo, con el carrete en las manos
ARRIBA_LAZO = -CAIDA_CINTA
FRENTE_LAZO = (m_ant.inverted() @ Vector((0, -1, 0))).normalized()
DERECHA_LAZO = (m_ant.inverted() @ Vector((1, 0, 0))).normalized()
NUDO = CINTA_C + LADO_LAZO * 0.0385
pcv.forma("Nudo", NUDO, (0.0085, 0.0090, 0.0095), "Violeta", ["Hips"], seg=12, anillos=8,
          giro=Matrix((DERECHA_LAZO, -FRENTE_LAZO, ARRIBA_LAZO)).transposed().to_4x4())


def cola_lazo(nombre, puntos, anchos, cara, muesca, grueso=0.0034):
    """Cola de cinta: tira que se ensancha y acaba en V (cola de golondrina)."""
    P = curva([Vector(q) for q in puntos], 4)
    A = curva(list(anchos), 4)
    bm = pcv.bm
    filas = []
    for i, q in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = Vector(cara) - t * Vector(cara).dot(t)
        n.normalize()
        w = t.cross(n)
        corte = -t * muesca if i == len(P) - 1 else Vector((0, 0, 0))
        fila = []
        for u, extra in ((-1, 0.0), (0, 1.0), (1, 0.0)):
            base = q + w * (u * A[i] / 2) + corte * extra
            comba = n * (0.0016 * (1 - abs(u)))
            fila.append((bm.verts.new(base + comba + n * grueso / 2), bm.verts.new(base + comba - n * grueso / 2)))
        filas.append(fila)
    caras = []
    for f0, f1 in zip(filas, filas[1:]):
        for k in range(2):
            caras.append(bm.faces.new((f0[k][0], f0[k + 1][0], f1[k + 1][0], f1[k][0])))
            caras.append(bm.faces.new((f0[k][1], f1[k][1], f1[k + 1][1], f0[k + 1][1])))
        caras.append(bm.faces.new((f0[0][0], f1[0][0], f1[0][1], f0[0][1])))
        caras.append(bm.faces.new((f0[2][0], f0[2][1], f1[2][1], f1[2][0])))
    for k in range(2):
        a, b = filas[-1][k], filas[-1][k + 1]
        caras.append(bm.faces.new((a[0], b[0], b[1], a[1])))
        a, b = filas[0][k], filas[0][k + 1]
        caras.append(bm.faces.new((a[0], a[1], b[1], b[0])))
    parte = pcv._parte(nombre, ["Hips"])
    return pcv._cerrar(parte, [v for f in filas for par in f for v in par], caras, "Violeta")


D, F_, U_ = DERECHA_LAZO, FRENTE_LAZO, ARRIBA_LAZO
cola_lazo("Cola0", [NUDO - U_ * 0.003, NUDO - U_ * 0.020 + D * 0.002 + F_ * 0.004, NUDO - U_ * 0.042 + D * 0.0045 + F_ * 0.003, NUDO - U_ * 0.062 + D * 0.0075],
          [0.011, 0.0190, 0.0250, 0.0290], F_ + D * 0.35, 0.0125)
cola_lazo("Cola1", [NUDO - U_ * 0.003 - F_ * 0.002, NUDO - U_ * 0.018 - F_ * 0.012 + D * 0.004, NUDO - U_ * 0.036 - F_ * 0.019 + D * 0.006, NUDO - U_ * 0.052 - F_ * 0.024 + D * 0.008],
          [0.011, 0.017, 0.022, 0.0250], F_ * 0.6 + D, 0.0115)
# Dos bucles abombados que salen del nudo: uno hacia fuera y otro hacia atrás, algo levantados.
for i, (dv, largo, alto_) in enumerate(((D * 1.0 + F_ * 0.25 + U_ * 0.40, 0.0290, 0.0080), (-D * 0.15 - F_ * 0.55 + U_ * 0.85, 0.0255, 0.0075))):
    # Lazada aplanada: una lágrima estrecha que sale del nudo y vuelve; la cara de la cinta mira hacia fuera y al frente.
    dv = dv.normalized()
    eje_w = (F_ - dv * F_.dot(dv)).normalized()
    normal_lazo = dv.cross(eje_w)
    pts_l = []
    for k in range(14):
        t = 2 * math.pi * k / 14
        r_ = 0.5 * (1 - math.cos(t))
        pts_l.append(NUDO + dv * (largo * r_ ** 0.85) + eje_w * (alto_ * math.sin(t) * (0.35 + 0.65 * r_)) + normal_lazo * (0.002 * math.sin(t)))
    centro_l = NUDO + dv * largo * 0.55
    pcv.cinta(f"Lazo{i}", pts_l, lambda p, c=centro_l, nl=normal_lazo: (p - c) - nl * (p - c).dot(nl), 0.0200, 0.0032, "Violeta", ["Hips"],
              cerrada=True, pasos=2)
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

C_LLEVAR = Vector((0.0, -0.112, 0.250))   # delante del pecho
POSE_LLEVAR = alcanzar(rig, POSE_HOJA, BRAZOS, coste_carrete(C_LLEVAR, 4.0), vueltas=60)
# Manos vacías, abiertas delante y algo más arriba (para «Sorpresa»).
POSE_MIRAR = alcanzar(rig, INICIO, BRAZOS, coste_sujetar(Vector((0.0, -0.11, 0.25)), sep=0.075, alto=0.0))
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
gira = {"Hips": {"Z": -20}, "LeftUpLeg": {"Z": 20}, "RightUpLeg": {"Z": 20}, "Spine": {"Z": -18, "X": 0},
        "Spine1": {"Z": -20, "X": 0}, "Head": {"Z": -50, "X": -6, "Y": -8}, "Oreja.L": {"X": -4, "Z": -8},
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
    49: unir(quieto, gira, {"Head": {"Z": -56, "X": -6, "Y": -9}, "OrejaPunta.L": {"Y": 12}, "OrejaPunta.R": {"X": 7, "Z": -4}},
             brazos_gira),
    55: unir(quieto, gira, {"Head": {"Z": -51, "X": -5, "Y": -8}, "OrejaPunta.L": {"Y": -4}, "OrejaPunta.R": {"X": -3}},
             brazos_gira),
    64: unir(quieto, gira, {"Head": {"Z": -52, "X": -5, "Y": -8}, "OrejaPunta.L": {}, "OrejaPunta.R": {}}, brazos_gira),
}, False)
reposo_rig(rig)
# ---------------------------------------------------------------- clips nuevos (para el corto): Correr, CorrerCarrete, Tropezar,
# Recoger y Oreja. Los de arriba (Reposo, Hablar, Caminar, Llevar, Sorpresa) siguen como en la v1.

PIE_IDX = {}
for _lado in ("Left", "Right"):
    _gs = {malla.vertex_groups[n].index for n in (f"{_lado}Foot", f"{_lado}ToeBase")}
    PIE_IDX[_lado] = [v.index for v in malla.data.vertices if any(g.group in _gs and g.weight > 0.5 for g in v.groups)]


def pies_z(rig):
    """Lo más bajo de cada pie y la y de ese punto, con la pose actual: {lado: (z, y)}."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = malla.evaluated_get(dg)
    me = ev.to_mesh()
    mw = malla.matrix_world
    out = {}
    for lado, idx in PIE_IDX.items():
        best = None
        for i in idx:
            p = mw @ me.vertices[i].co
            if best is None or p.z < best.z:
                best = p
        out[lado] = (best.z, best.y)
    ev.to_mesh_clear()
    return out


def apoyar(claves, en_el_aire=(), sobre=0.0):
    """Ajusta la altura de las caderas ("loc" z) de cada clave para que el pie más bajo toque el suelo; en las claves
    `en_el_aire`, que vaya `sobre` metros por encima. Devuelve las claves cambiadas."""
    out = {}
    for f, pose in sorted(claves.items()):
        pz = copy.deepcopy(pose)
        loc = list(pz.get("loc", (0.0, 0.0, 0.0)))
        loc[2] = 0.0
        pz["loc"] = tuple(loc)
        fijar_pose(rig, pz)
        z = min(v[0] for v in pies_z(rig).values())
        loc[2] = -z + (sobre if f in en_el_aire else 0.0)
        pz["loc"] = tuple(loc)
        out[f] = pz
    reposo_rig(rig)
    return out


def avance_por_ciclo(act, largo, sub=4, umbral=0.005):
    """Velocidad del pie apoyado (hacia atrás) y metros por ciclo, para que el clip no patine: (m/s, m por ciclo).
    Sigue la bola del pie (cabeza de ToeBase) mientras ese pie toca el suelo."""
    rig.animation_data_create()
    rig.animation_data.action = act
    if hasattr(rig.animation_data, "action_slot") and rig.animation_data.action_slot is None and len(act.slots):
        rig.animation_data.action_slot = act.slots[0]
    sc = bpy.context.scene
    prev, dy, dt = None, 0.0, 0.0
    for k in range(largo * sub + 1):
        sc.frame_set(k // sub, subframe=(k % sub) / sub)
        p = pies_z(rig)
        bola = {l: (rig.matrix_world @ rig.pose.bones[f"{l}ToeBase"].head).y for l in p}
        if prev:
            for lado in p:
                if p[lado][0] < umbral and prev[0][lado][0] < umbral:
                    dy += bola[lado] - prev[1][lado]
                    dt += 1.0 / (30 * sub)
        prev = (p, bola)
    reposo_rig(rig)
    v = dy / dt if dt else 0.0
    return v, v * largo / 30.0


# Pierna en la carrera, fotograma a fotograma (ciclo de 10): (muslo, rodilla, inclinación del pie respecto al suelo) en
# grados; + baja la punta. El pie de Pip es más largo que su espinilla: si no se levanta la punta al doblar la rodilla,
# cuelga hasta el suelo. CARRERA: el pie apoya del fotograma 0 (talón, delante) al 1 (punta, detrás) y luego vuela:
# carrerita a saltitos. TROTE: apoya de 0 a 2, más corto, con el carrete en brazos.
CARRERA = [(-38, 8, -12), (48, 2, 58), (40, 50, 60), (22, 95, 55), (0, 118, 40), (-20, 112, 20), (-42, 92, 5), (-58, 62, -5), (-60, 32, -10), (-46, 15, -10)]
TROTE = [(-21, 14, -8), (4, 34, 0), (28, 10, 45), (30, 52, 50), (14, 90, 38), (-8, 104, 20), (-26, 88, 5), (-38, 56, -4), (-36, 30, -8), (-28, 18, -8)]


def zancada(t, tabla):
    muslo, rodilla, incl = tabla[int(t) % 10]
    return muslo, rodilla, incl - (muslo + rodilla)


def pose_carrera(f, tabla, brazos=True, giro=7.0):
    """Pose de la carrera en el fotograma f (ciclo de 10, el pie izquierdo toca en f0 y el derecho en f5)."""
    li, ri = zancada(f, tabla), zancada(f + 5, tabla)
    fase = math.cos(2 * math.pi * f / 10)           # 1: pierna izquierda delante
    pz = {"LeftUpLeg": {"X": li[0]}, "LeftLeg": {"X": li[1]}, "LeftFoot": {"X": li[2]},
          "RightUpLeg": {"X": ri[0]}, "RightLeg": {"X": ri[1]}, "RightFoot": {"X": ri[2]},
          "Hips": {"Z": -giro * fase}, "Spine": {"X": 9.0, "Z": giro * 0.6 * fase}, "Spine1": {"X": 3.0, "Z": giro * 0.5 * fase},
          "Head": {"X": -8.0 + 2.0 * math.cos(2 * math.pi * (f - 1) / 5), "Z": -giro * 0.4 * fase},
          "Tail1": {"Z": 9.0 * fase}, "Tail2": {"Z": 6.0 * math.cos(2 * math.pi * (f - 1.5) / 10)},
          "Oreja.L": {"X": -10.0 + 7.0 * math.cos(2 * math.pi * (f - 1.5) / 5)}, "Oreja.R": {"X": -12.0 + 6.0 * math.cos(2 * math.pi * (f - 1.5) / 5)}}
    if brazos:
        pz.update({"RightArm": {"X": -48.0 * fase, "Y": 10.0}, "LeftArm": {"X": 48.0 * fase, "Y": -10.0},
                   "RightForeArm": {"X": -78.0 - 10.0 * max(0.0, fase)}, "LeftForeArm": {"X": -78.0 - 10.0 * max(0.0, -fase)}})
    return pz


def clip_carrera(nombre, tabla, brazos, giro, aire, extra=None):
    claves = {f: unir(pose_carrera(f, tabla, brazos is None, giro), brazos(f) if brazos else {}, extra(f) if extra else {}) for f in range(10)}
    claves = apoyar(claves, en_el_aire=aire.keys(), sobre=0.0)
    for f, h in aire.items():
        loc = list(claves[f]["loc"])
        loc[2] += h
        claves[f]["loc"] = tuple(loc)
    claves[10] = claves[0]
    act = accion(rig, nombre, 10, claves, True)
    anadir_claves(rig, act, rebote_orejas(10, 5, 1.5, 14.0, 10.0, paso=1.0))
    return act


# Correr: carrerita de pasos rápidos y bote, sin el carrete (Unity lo oculta), los brazos doblados que van y vienen.
CLIPS["Correr"] = clip_carrera("Correr", CARRERA, None, 7.0, {2: 0.012, 3: 0.020, 4: 0.012, 7: 0.012, 8: 0.020, 9: 0.012})


# CorrerCarrete: la misma carrera, más corta, abrazando el carrete con las dos manos (que botan con el paso).
def brazos_carrete(f):
    b = math.cos(2 * math.pi * (f - 1) / 5)
    return {"RightForeArm": {**ARMS_LLEVAR["RightForeArm"], "X": ARMS_LLEVAR["RightForeArm"].get("X", 0) + 4 * b},
            "LeftForeArm": {**ARMS_LLEVAR["LeftForeArm"], "X": ARMS_LLEVAR["LeftForeArm"].get("X", 0) + 4 * b},
            "RightArm": ARMS_LLEVAR["RightArm"], "LeftArm": ARMS_LLEVAR["LeftArm"], "RightHand": ARMS_LLEVAR["RightHand"],
            "LeftHand": ARMS_LLEVAR["LeftHand"]}


CLIPS["CorrerCarrete"] = clip_carrera("CorrerCarrete", TROTE, brazos_carrete, 3.0, {3: 0.006, 4: 0.008, 8: 0.006, 9: 0.008})

# Tropezar (un disparo, 22 f): engancha el pie de atrás, se va hacia delante, abre los brazos y suelta el carrete (las
# manos se separan en el fotograma SUELTA), recupera el paso y acaba encogido, de pie, mirando al frente.
SUELTA = 8


def sustituir(base, pose):
    """Como `unir`, pero los huesos de `pose` se sustituyen enteros (sin heredar los ejes que no nombra)."""
    out = copy.deepcopy(base)
    for h, v in pose.items():
        out[h] = copy.deepcopy(v)
    return out


inicio = pose_carrera(0, TROTE, False, 3.0)
inicio.update(brazos_carrete(0))
abierto = {"LeftArm": {"X": -40.0, "Y": -78.0}, "RightArm": {"X": -40.0, "Y": 78.0}, "LeftForeArm": {"X": -22.0}, "RightForeArm": {"X": -22.0},
           "LeftHand": {}, "RightHand": {}}
encogido = {"LeftUpLeg": {"X": -24.0}, "LeftLeg": {"X": 44.0}, "LeftFoot": {"X": -20.0}, "RightUpLeg": {"X": -22.0}, "RightLeg": {"X": 42.0},
            "RightFoot": {"X": -20.0}, "Hips": {}, "Spine": {"X": 8.0}, "Spine1": {"X": 7.0}, "Head": {"X": -9.0},
            "LeftShoulder": {"Y": -14.0}, "RightShoulder": {"Y": 14.0}, "LeftArm": {"X": -42.0, "Y": 8.0}, "RightArm": {"X": -42.0, "Y": -8.0},
            "LeftForeArm": {"X": -118.0, "Z": -10.0}, "RightForeArm": {"X": -118.0, "Z": 10.0}, "LeftHand": {"X": -15.0}, "RightHand": {"X": -15.0},
            "Oreja.L": {"X": 16.0}, "Oreja.R": {"X": 18.0, "Y": -6.0}, "OrejaPunta.L": {"Y": 10.0}, "OrejaPunta.R": {"X": 12.0},
            "Tail1": {"Z": 0.0}, "Tail2": {}}
claves_t = {
    0: inicio,
    2: unir(inicio, {"RightUpLeg": {"X": 40.0}, "RightLeg": {"X": 55.0}, "RightFoot": {"X": -10.0}, "LeftUpLeg": {"X": 10.0}, "LeftLeg": {"X": 20.0},
                     "Spine": {"X": 18.0}, "Head": {"X": -4.0}, "Oreja.L": {"X": 8.0}, "Oreja.R": {"X": 8.0}}),
    5: unir(inicio, {"LeftUpLeg": {"X": -58.0}, "LeftLeg": {"X": 48.0}, "LeftFoot": {"X": 10.0}, "RightUpLeg": {"X": 44.0}, "RightLeg": {"X": 22.0},
                     "RightFoot": {"X": -25.0}, "Hips": {"X": 6.0}, "Spine": {"X": 30.0}, "Spine1": {"X": 10.0}, "Head": {"X": -22.0},
                     "Oreja.L": {"X": 26.0}, "Oreja.R": {"X": 24.0}, "OrejaPunta.L": {"Y": 22.0}, "OrejaPunta.R": {"X": 18.0}},
            ),
    SUELTA: sustituir(unir(inicio, {"LeftUpLeg": {"X": -50.0}, "LeftLeg": {"X": 55.0}, "LeftFoot": {"X": -6.0}, "RightUpLeg": {"X": 30.0}, "RightLeg": {"X": 60.0},
                                    "RightFoot": {"X": -20.0}, "Hips": {"X": 8.0}, "Spine": {"X": 28.0}, "Spine1": {"X": 8.0}, "Head": {"X": -20.0},
                                    "Oreja.L": {"X": 20.0}, "Oreja.R": {"X": 16.0}, "OrejaPunta.L": {"Y": 8.0}, "OrejaPunta.R": {"X": 6.0}}), abierto),
    11: sustituir(unir(inicio, {"LeftUpLeg": {"X": -20.0}, "LeftLeg": {"X": 30.0}, "LeftFoot": {"X": -10.0}, "RightUpLeg": {"X": -40.0}, "RightLeg": {"X": 45.0},
                                "RightFoot": {"X": 0.0}, "Hips": {"X": 3.0}, "Spine": {"X": 14.0}, "Spine1": {"X": 4.0}, "Head": {"X": -12.0},
                                "Oreja.L": {"X": -14.0}, "Oreja.R": {"X": -10.0}, "OrejaPunta.L": {"Y": -16.0}, "OrejaPunta.R": {"X": -12.0}}),
                  {"LeftArm": {"X": -10.0, "Y": -88.0}, "RightArm": {"X": -10.0, "Y": 88.0}, "LeftForeArm": {"X": -34.0}, "RightForeArm": {"X": -34.0},
                   "LeftHand": {"X": -10.0}, "RightHand": {"X": -10.0}}),
    14: sustituir(mezclar(encogido, inicio, 0.35), {k: encogido[k] for k in ("LeftArm", "RightArm", "LeftForeArm", "RightForeArm", "LeftHand", "RightHand")}),
    15: unir(encogido, {"Spine": {"X": 4.0}, "LeftUpLeg": {"X": -16.0}, "LeftLeg": {"X": 30.0}, "LeftFoot": {"X": -14.0},
                                                 "RightUpLeg": {"X": -14.0}, "RightLeg": {"X": 28.0}, "RightFoot": {"X": -14.0},
                                                 "OrejaPunta.L": {"Y": 12.0}, "OrejaPunta.R": {"X": 8.0}}),
    19: encogido,
    22: unir(encogido, {"Spine1": {"X": 6.0}, "Head": {"X": -8.0}, "OrejaPunta.L": {"Y": 6.0}, "OrejaPunta.R": {"X": 7.0}}),
}
claves_t[5] = sustituir(claves_t[5], {k: v for k, v in mezclar(brazos_carrete(0), abierto, 0.3).items()})
del claves_t[15]
claves_t = apoyar(claves_t)
CLIPS["Tropezar"] = accion(rig, "Tropezar", 22, claves_t, False)

# Recoger (bucle, 24 f): agachado, coge flores del suelo con la derecha y las junta contra el pecho con la izquierda.
agachado = {"LeftUpLeg": {"X": -72.0, "Z": 8.0}, "LeftLeg": {"X": 98.0}, "LeftFoot": {"X": -26.0}, "RightUpLeg": {"X": -66.0, "Z": -8.0},
            "RightLeg": {"X": 96.0}, "RightFoot": {"X": -30.0}, "Spine": {"X": 8.0}, "Spine1": {"X": 4.0},
            "LeftArm": {"X": -32.0, "Y": -4.0}, "LeftForeArm": {"X": -112.0, "Z": -16.0}, "LeftHand": {"X": -10.0, "Z": -20.0},
            "Tail1": {"Z": 4.0}, "Oreja.L": {"X": 6.0}, "Oreja.R": {"X": 4.0}}
coge = {"RightArm": {"X": -62.0, "Y": 4.0}, "RightForeArm": {"X": -4.0}, "RightHand": {"X": 22.0}, "Head": {"X": 12.0, "Z": -6.0},
        "Spine": {"X": 16.0}, "Spine1": {"X": 8.0}}
junta = {"RightArm": {"X": -34.0, "Y": -6.0}, "RightForeArm": {"X": -108.0, "Z": 18.0}, "RightHand": {"X": -6.0, "Z": 16.0},
         "Head": {"X": 4.0, "Z": 4.0}, "Spine": {"X": 8.0}, "Spine1": {"X": 4.0}}
claves_r = {0: unir(agachado, coge), 4: unir(agachado, coge, {"RightHand": {"X": 26.0, "Z": -10.0}, "Head": {"X": 18.0, "Z": -4.0}}),
            8: unir(agachado, mezclar(coge, junta, 0.35), {"OrejaPunta.L": {"Y": 6.0}}), 13: unir(agachado, junta),
            16: unir(agachado, junta, {"LeftHand": {"X": -4.0, "Z": -26.0}, "RightHand": {"X": -2.0, "Z": 22.0}, "Head": {"X": 8.0}}),
            20: unir(agachado, mezclar(junta, coge, 0.6), {"OrejaPunta.L": {"Y": -4.0}})}
claves_r = apoyar(claves_r)
claves_r[24] = claves_r[0]
CLIPS["Recoger"] = accion(rig, "Recoger", 24, claves_r, True)

# Oreja (un disparo, 30 f): gesto tímido al presentarse. La derecha aprieta el carrete contra el pecho; la izquierda
# sube a la oreja doblada, la aparta un poco y vuelve.
C_PECHO = Vector((-0.012, -0.113, 0.272))
BRAZO_D = [(f"Right{h}", e) for h, ejes in (("Arm", "XYZ"), ("ForeArm", "XYZ"), ("Hand", "XYZ")) for e in ejes]
BRAZO_I = [("LeftShoulder", "Y")] + [(f"Left{h}", e) for h, ejes in (("Arm", "XYZ"), ("ForeArm", "XYZ"), ("Hand", "XYZ")) for e in ejes]
POSE_PECHO = alcanzar(rig, {k: v for k, v in POSE_LLEVAR.items() if k.startswith("Right")}, BRAZO_D,
                      coste_carrete(C_PECHO, -6.0, lados=("Right",), contacto=10.0), vueltas=60)
CABEZA_TIMIDA = {"Head": {"Y": 18.0, "Z": 10.0, "X": -2.0}, "Neck": {"Y": 5.0}, "Spine1": {"Y": 4.0}, "OrejaPunta.L": {"Y": 14.0}}


def coste_oreja(r):
    """Las yemas de la mano izquierda en la punta de la oreja doblada (con la cabeza ladeada), el codo fuera del cuerpo."""
    O, u1, u2, _zc = agarre_pose(r, "Left")
    yemas = O + (u1 * 0.6 + u2 * 0.8) * 0.052
    punta = r.pose.bones["OrejaPunta.L"].tail
    c = ((yemas - punta).length / 0.004) ** 2
    codo = r.pose.bones["LeftForeArm"].head
    c += (max(0.0, 0.10 - codo.x) / 0.008) ** 2
    return c


POSE_OREJA = alcanzar(rig, unir(POSE_PECHO, CABEZA_TIMIDA, {"LeftArm": {"X": -40.0, "Y": -50.0}, "LeftForeArm": {"X": -90.0}}), BRAZO_I,
                      coste_oreja, vueltas=60)
_palma = agarre_pose(rig, "Left")
fijar_pose(rig, POSE_OREJA)
_o, _u1, _u2, _zc = agarre_pose(rig, "Left")
print(f"[oreja] yemas {tuple(round(v, 3) for v in (_o + (_u1 * 0.6 + _u2 * 0.8) * 0.052))} punta {tuple(round(v, 3) for v in rig.pose.bones['OrejaPunta.L'].tail)}")
reposo_rig(rig)
mano_oreja = {k: v for k, v in POSE_OREJA.items() if k.startswith("Left")}
pecho = {k: v for k, v in POSE_PECHO.items() if k.startswith("Right")}
claves_o = {
    0: {"Head": {}, "Neck": {}, "Spine1": {}, "Spine": {}, "OrejaPunta.L": {}, "Hips": {}, "LeftShoulder": {}},
    7: unir(pecho, mezclar({}, mano_oreja, 0.45), {"Head": {"Y": 6.0, "X": 3.0}, "Spine": {"X": 3.0}}),
    12: unir(pecho, mano_oreja, CABEZA_TIMIDA, {"Spine": {"X": 3.0}, "Hips": {"Z": 3.0}}),
    16: unir(pecho, mano_oreja, CABEZA_TIMIDA, {"Head": {"Y": 19.0, "Z": 8.0, "X": -4.0}, "OrejaPunta.L": {"Y": 6.0}, "Hips": {"Z": -2.0}, "Spine": {"X": 2.0},
                                                "LeftHand": {**mano_oreja.get("LeftHand", {}), "X": mano_oreja.get("LeftHand", {}).get("X", 0.0) - 10.0}}),
    20: unir(pecho, mano_oreja, CABEZA_TIMIDA, {"OrejaPunta.L": {"Y": 16.0}, "Hips": {"Z": 3.0}}),
    23: unir(pecho, mano_oreja, CABEZA_TIMIDA, {"Head": {"Y": 18.0, "Z": 9.0, "X": -5.0}, "OrejaPunta.L": {"Y": 4.0},
                                                "LeftHand": {**mano_oreja.get("LeftHand", {}), "X": mano_oreja.get("LeftHand", {}).get("X", 0.0) - 8.0}}),
    27: unir(mezclar(pecho, {}, 0.4), mezclar(mano_oreja, {}, 0.6), {"Head": {"Y": 5.0, "X": -2.0}, "OrejaPunta.L": {"Y": -6.0}}),
}
CLIPS["Oreja"] = accion(rig, "Oreja", 30, claves_o, False)
reposo_rig(rig)
for _n in ("Correr", "CorrerCarrete"):
    _v, _d = avance_por_ciclo(CLIPS[_n], 10)
    print(f"[clips] {_n}: el pie apoyado va hacia atrás a {-_v:.2f} m/s → avanza {-_d:.3f} m por ciclo de 10 f")
print(f"[clips] Tropezar: el carrete sale de las manos en el fotograma {SUELTA}")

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


# Encuadre de la hoja pip-v1.png: 1113 px/m (0,60 m del copete al suelo = 668 px), suelo en la fila 942 y el eje de
# Pip en las columnas 196 (frente), 582 (tres cuartos) y 986 (espalda).
HOJA = {"alto": 1024, "ancho": 1180, "px_por_m": 668 / 0.60, "suelo": 942, "fondo": (206, 197, 193),
        "centros": {"frente": 196, "tresc": 582, "espalda": 986}, "giros": {"tresc": -40.0}}

estudio = Estudio(fondo=(206, 197, 193), luz=2.2)
estudio.vista("//pip_tresc.png", 512, 1024, HOJA["px_por_m"], suelo_px=HOJA["suelo"], giro=-40.0, renderizar=False)
os.makedirs(os.path.dirname(os.path.abspath(BLEND)), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0      # sin copia «.blend1» al reescribir
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND))
if QUE != "hoja":
    exportar_pip(rig, [malla, carrete, cinta], os.path.abspath(FBX))
    exportar_carrete(FBX_CARRETE)

# ---------------------------------------------------------------- vistas

# Pose de la hoja: el carrete delante de la cintura; de frente la cabeza mira 20° hacia la derecha de la imagen y el
# pecho 10°; en tres cuartos y de espaldas, sin giro.
POSES_HOJA = {"frente": unir(POSE_HOJA, {"Spine": {"Z": 5}, "Spine1": {"Z": 5}, "Head": {"Z": 10}}),
              "tresc": POSE_HOJA, "espalda": POSE_HOJA}


def vistas_pip(carpeta, escala=1, prefijo="pip"):
    """Las tres vistas con el encuadre de la hoja (a `escala` veces su resolución) y la pose de la hoja."""
    os.makedirs(carpeta, exist_ok=True)
    out = {}
    for vista, giro in HOJA_VISTAS:
        fijar_pose(rig, POSES_HOJA[vista])
        ruta = os.path.join(carpeta, f"{prefijo}_{vista}.png")
        estudio.vista(ruta, 512 * escala, HOJA["alto"] * escala, HOJA["px_por_m"] * escala, suelo_px=HOJA["suelo"] * escala,
                      giro=HOJA["giros"].get(vista, giro))
        out[vista] = ruta
    reposo_rig(rig)
    return out


def primer_plano(salida, px_por_m=940.0, giro=0.0):
    """La cabeza del primer plano de la hoja (a la derecha) junto a la del modelo, a la misma escala, ×2."""
    sheet = _leer(HOJA_PNG)[:, :, :3]
    x0, y0, w, h = 1180, 50, 340, 430
    a = sheet[y0:y0 + h, x0:x0 + w]
    tmp = os.path.join(tempfile.mkdtemp(prefix="pip_"), "cabeza.png")
    fijar_pose(rig, {})
    estudio.vista(tmp, w * 2, h * 2, px_por_m * 2, suelo_px=((470 - y0) + 0.351 * px_por_m) * 2, giro=giro, elevacion=3.0)
    b = _sobre_fondo(_leer(tmp), estudio.fondo)
    a = np.repeat(np.repeat(a, 2, axis=0), 2, axis=1)
    _guardar(np.concatenate([a, np.ones((h * 2, 6, 3), dtype=np.float32) * 0.15, b], axis=1), salida)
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


RECORTES = [  # (zona, x, y, w, h) en píxeles de la hoja
    ("cara_frente", 18, 315, 360, 250), ("cara_tresc", 405, 315, 350, 250),
    ("oreja_recta_frente", 30, 60, 170, 250), ("oreja_recta_tresc", 420, 60, 170, 250),
    ("oreja_doblada_frente", 195, 195, 210, 200), ("oreja_doblada_tresc", 560, 195, 210, 200),
    ("oreja_doblada_espalda", 795, 195, 230, 200), ("copete_espalda", 900, 195, 230, 200),
    ("manos_frente", 65, 625, 300, 160), ("manos_tresc", 470, 625, 300, 160),
    ("peto_frente", 65, 545, 300, 160), ("peto_tresc", 455, 545, 300, 160),
    ("pantalon_frente", 60, 720, 280, 150), ("pantalon_tresc", 450, 700, 280, 150),
    ("pies_frente", 60, 850, 290, 105), ("pies_tresc", 450, 850, 290, 105),
    ("rabo_espalda", 860, 640, 260, 210), ("pies_espalda", 840, 845, 290, 105),
]

if QUE in ("todo", "hoja"):
    vistas = vistas_pip(VISTAS)
    montar_comparacion(HOJA_PNG, vistas, HOJA, os.path.join(VISTAS, "cmp_Pip.jpg"),
                       superpuesta=os.path.join(VISTAS, "cmp_Pip_contorno.jpg"),
                       recortes={"cara": (18, 230, 372, 340, os.path.join(VISTAS, "cmp_Pip_cara.jpg"), 2),
                                 "cara_tresc": (405, 230, 360, 340, os.path.join(VISTAS, "cmp_Pip_cara_tresc.jpg"), 2),
                                 "cuerpo": (40, 540, 340, 410, os.path.join(VISTAS, "cmp_Pip_cuerpo.jpg"), 2)})
    tmp_d = tempfile.mkdtemp(prefix="pip_det_")
    finas = vistas_pip(tmp_d, escala=2)
    panel_detalles(HOJA_PNG, finas, HOJA, RECORTES, os.path.join(VISTAS, "cmp_Pip_detalles.jpg"), escala=2, columnas=2,
                   carpeta_pares=os.environ.get("PIP_PARES"))
    shutil.rmtree(tmp_d, ignore_errors=True)
    primer_plano(os.path.join(VISTAS, "cmp_Pip_primer_plano.jpg"))


def hoja_de_poses_pip(poses, salida, columnas=5, px_por_m=640, ancho=380, alto=560):
    """Como `hoja_de_poses` de la base, con el carrete visible o no en cada pose: (acción, fotograma, giro, carrete)."""
    carpeta = tempfile.mkdtemp(prefix="poses_")
    rutas = []
    for i, (act, f, g, con_carrete) in enumerate(poses):
        carrete.hide_render = not con_carrete
        poner_accion(rig, act, f)
        ruta = os.path.join(carpeta, f"pose_{i:02d}.png")
        estudio.vista(ruta, ancho, alto, px_por_m, suelo_px=alto * 0.94, giro=g, elevacion=8.0)
        rutas.append(ruta)
    carrete.hide_render = False
    tira(rutas, salida, fondo=estudio.fondo, columnas=columnas)
    shutil.rmtree(carpeta, ignore_errors=True)
    reposo_rig(rig)


if QUE == "todo":
    # Fila 1: Reposo f30, Hablar f8 y f24, Caminar f0 y f3. Fila 2: Llevar f0 y f3, Sorpresa f5, f22 y f60 (sin carrete).
    # Fila 3: Correr f0, f2 y f4 (sin carrete) y CorrerCarrete f0 y f3. Fila 4: Tropezar f5, f8, f11 y f22 y Recoger f0.
    # Fila 5: Recoger f13 y Oreja f7, f16 y f23 (esta, desde el otro lado).
    hoja_de_poses_pip([(CLIPS["Reposo"], 30, -30, True), (CLIPS["Hablar"], 8, -30, True), (CLIPS["Hablar"], 24, -30, True),
                       (CLIPS["Caminar"], 0, -30, True), (CLIPS["Caminar"], 3, -30, True), (CLIPS["Llevar"], 0, -30, True),
                       (CLIPS["Llevar"], 3, -30, True), (CLIPS["Sorpresa"], 5, -30, False),
                       (CLIPS["Sorpresa"], 22, -30, False), (CLIPS["Sorpresa"], 60, -30, False),
                       (CLIPS["Correr"], 0, -50, False), (CLIPS["Correr"], 2, -50, False), (CLIPS["Correr"], 4, -50, False),
                       (CLIPS["CorrerCarrete"], 0, -50, True), (CLIPS["CorrerCarrete"], 3, -50, True),
                       (CLIPS["Tropezar"], 5, -50, True), (CLIPS["Tropezar"], 8, -50, False), (CLIPS["Tropezar"], 11, -50, False),
                       (CLIPS["Tropezar"], 22, -30, False), (CLIPS["Recoger"], 0, -40, False), (CLIPS["Recoger"], 13, -40, False),
                       (CLIPS["Oreja"], 7, -20, True), (CLIPS["Oreja"], 16, -20, True), (CLIPS["Oreja"], 23, 20, True)],
                      os.path.join(VISTAS, "poses_pip.jpg"))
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

if QUE != "hoja":
    comprobar_fbx(os.path.abspath(FBX))
    for o in bpy.data.objects:
        if o.parent is not None:
            print(f"[fbx] {o.name}: hijo de {o.parent.name} ({o.parent_type} {o.parent_bone})")
    comprobar_fbx(FBX_CARRETE)
    for o in bpy.data.objects:
        if o.type == "MESH":
            zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
            print(f"[fbx] Carrete.fbx: {o.name} z {min(zs):.3f}…{max(zs):.3f}, origen {tuple(round(c, 3) for c in o.matrix_world.translation)}")
