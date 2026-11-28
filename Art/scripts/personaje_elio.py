"""Elio, el padre de Pip (El bosque de los olvidados, H8): conejo adulto florista de 1,00 m hasta lo alto del cráneo.

Hoja de concepto aprobada: Art/Personajes/conceptos/elio-v2.png (la v1 se descartó: salía triste y con ojeras). Base
común: Art/scripts/personaje_base.py (receta en Art/Personajes/LEEME.md). Reutiliza ayudas de personaje_pip.py y
personaje_brumo.py copiadas aquí (no se importan: esos scripts se ejecutan enteros al importarlos).

    ~/blender/blender --background --factory-startup --python Art/scripts/personaje_elio.py -- \
        Art/Personajes/elio/elio_v1.blend Art/Personajes/fbx/Elio.fbx Art/Personajes/elio/vistas [todo|hoja|nada]

Deja también `Art/Personajes/fbx/Regadera.fbx` (la regadera sola, con el origen en su base) junto a Elio.fbx.

Medidas tomadas de la hoja (vista de frente: cráneo en la fila 302 bajo el mechón, suelo en la 939 → 637 px/m con
1,00 m hasta lo alto del cráneo, la altura que pide el encargo de la hoja; eje en la columna 211 de frente, 590 en
tres cuartos y 962 de espaldas; el «tres cuartos» de la hoja está girado 30°, no 40: lo dan los ojos, la nariz y
la separación de los pies; la cámara de la hoja mira desde unos 5° de altura):
- cabeza de 0,607 a 1,00 m y 0,51 m de ancho en z 0,758 (lo más ancho, las mejillas); por encima es casi media
  elipse de 0,242 de alto y por debajo de 0,151 (fondo redondo); ojos de 0,107 × 0,124 m a z 0,823 y x ±0,104 con
  iris de 0,065 × 0,093 desplazado 0,021 hacia la nariz y brillo arriba hacia dentro; párpado grueso por arriba y
  abierto por abajo; cejas en arco suave a 0,91–0,937; nariz rosa de 0,063 × 0,035 a 0,769; boca en «w» cerrada de
  0,115 de ancho con las comisuras hacia arriba (0,707–0,726); hocico y mejillas crema desde bajo los ojos (sube a
  0,80 alrededor de la nariz) hasta la barbilla (su borde está medido punto a punto en `BORDE_CREMA`); mechón claro
  de 0,157 × 0,11 m: dos hojas gruesas que nacen a la derecha de Elio, una sube en punta y otra cae por la frente;
- orejas de pie y gruesas: punta a 1,31 m, 0,18 m de ancho a z 1,10, raíz algo detrás (y 0,05); rosa en hoja,
  corrido hacia fuera (borde fino por fuera, ancho y en relieve por dentro), medido por color fila a fila;
- camisa crema de cuello de picos con botón a 0,532 m y mangas cortas remangadas (rollo a z 0,46, x ±0,195);
  antebrazos de 0,10 m de grueso que se funden con la mano sin muñeca; manos de 0,10 × 0,10 m: puño flojo con el
  pulgar delante y por dentro (pliegue hondo) y los dedos enroscados hacia el cuerpo; la derecha, cerrada sobre el
  ramo con tres dedos que lo rodean por delante;
- delantal verde oliva: peto de 0,19 m de ancho arriba (z 0,513) con botones a ±0,078 y 0,482; pretina a 0,41;
  faldón acampanado hasta 0,20 m con 0,41 m de ancho en el bajo, que da la vuelta y deja abierta la espalda
  (0,235 m); bolsillos de 0,13 × 0,14 m en x ±0,077, z 0,232–0,372, con tijeras (derecha de Elio) y una ramita
  (izquierda); manchas de tierra rojizas; tirantes de 0,031 m cruzados en X por la espalda (cruce a 0,485) hasta la
  pretina; lazada en el centro de la espalda a 0,414 m, de 0,20 m de ancho;
- pantalón corto marrón con vuelta hasta 0,116 m, perneras de 0,168 m de ancho en x ±0,093; pies como hogazas de 0,185 × 0,215 m y 0,10 de alto en x ±0,11, con DOS pliegues (tres dedos, a 0,21 y
  0,54 del ancho desde fuera); rabo de algodón crema de 0,147 × 0,134 m centrado a z 0,31;
- ramo en la mano derecha, delante del pecho: puño en x −0,205, z 0,395; de los tallos (z 0,29) a la lavanda
  (z 0,634), algo inclinado hacia el centro; papel de estraza en cucurucho, tres margaritas, un racimo morado,
  hojas y un lazo de cordel.
La hoja no es un plano: en la vista de frente el peto está unos 12 px a la derecha del eje del cuerpo (el cuerpo gira
un poco con el brazo del ramo) y el primer plano dibuja las orejas más cortas. Manda la vista de frente, simétrica.

Lo propio de Elio:
- Manos, antebrazos, piernas con pies, rabo, mechón y lazos de la espalda se esculpen como campos de distancia
  (`escultura`, con OpenVDB, que trae Blender) y se reducen a un número de triángulos: así se funden sin costuras y
  los pliegues entre dedos salen modelados. El brazo derecho se esculpe ya en la pose de la hoja (puño sobre el ramo)
  y se devuelve al reposo con la transformada del antebrazo.
- Huesos extra `OrejaPunta.L/R` (28 en total, como Pip): las orejas largas se cimbrean en los clips.
- `Elio_Ramo` es una malla aparte, emparentada al hueso `RightHand` con el origen en el puño; se puede desactivar en
  Unity. Todos los clips doblan el brazo derecho para llevar el ramo delante del pecho (`SOSTENER`, sacado con una
  IK sencilla); los clips de la base mueven ese brazo solo un 25 %.
- Clips: Reposo (72 f), Hablar (56 f, gesticula con la izquierda), Caminar (20 f), Saludar (54 f, un disparo con la
  izquierda en la puerta) y Sobresalto (54 f, un disparo: se tambalea hacia atrás tapando a Pip, que está a su
  izquierda, y se queda en esa pose).
- `Regadera` es un objeto suelto (sin hueso): sale solo en Regadera.fbx (cmp_Regadera.jpg la compara con la hoja).
- Claves de material nuevas respecto a Pip: `IrisClaro` (parte baja del iris), `MandilOscuro` (costuras), `Tierra`,
  `Bolsillo`, `Tijeras`, `Ramita`; los colores oscuros se bajan de azul porque el estudio los agrisa.
"""

import copy
import math
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import personaje_base as base  # noqa: E402
from personaje_base import *  # noqa: E402,F401,F403
from personaje_base import _giro_local, _guardar, _leer, _sobre_fondo  # noqa: E402

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = argumentos()
BLEND = args[0] if len(args) > 0 else os.path.join(RAIZ, "Art/Personajes/elio/elio_v1.blend")
FBX = args[1] if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Elio.fbx")
VISTAS = args[2] if len(args) > 2 else os.path.join(RAIZ, "Art/Personajes/elio/vistas")
QUE = args[3] if len(args) > 3 else "todo"
FBX_REGADERA = os.path.join(os.path.dirname(os.path.abspath(FBX)), "Regadera.fbx")
HOJA_PNG = os.path.join(RAIZ, "Art/Personajes/conceptos/elio-v2.png")
GATO_BLEND = os.path.join(RAIZ, "Art/Gato/gato_animaciones.blend")
PIP_BLEND = os.path.join(RAIZ, "Art/Personajes/pip/pip_v1.blend")

escena_vacia()

# ---------------------------------------------------------------- materiales (colores de la hoja, sRGB)

MATERIALES = {
    "Pelaje": color("#d4aa84"),        # beis cálido
    "PelajeSombra": color("#b68a64"),  # surcos entre los dedos de los pies
    "PelajeClaro": color("#efcfac"),   # crema: hocico, mejillas, barbilla y rabo
    "Mechon": color("#e4b892"),        # mechón de arriba, algo más claro
    "OrejaDentro": color("#ca8167"),   # rosa del interior de las orejas
    "Ojos": color("#efd5bb"),          # blanco del ojo (cálido)
    "Iris": color("#351a06"),
    "IrisClaro": color("#452409"),     # parte baja del iris
    "Brillo": (color("#ffffff"), 0.6),
    "Pestanas": color("#30190a"),      # párpado
    "Ceja": color("#7c552c"),
    "Nariz": color("#d98a70"),
    "Boca": color("#6e4128"),          # línea de la boca y surco del hocico
    "Camisa": color("#ecd3b2"),
    "BotonCamisa": color("#7a5236"),
    "Mandil": color("#716637"),        # verde oliva apagado
    "MandilOscuro": color("#655a33"),  # costuras
    "Bolsillo": color("#7a6c40"),      # bolsillos y su dobladillo, un punto más claros
    "Tierra": color("#7a5535"),        # manchas de tierra
    "Boton": color("#b8823f"),
    "Pantalon": color("#6f4723"),
    "Tijeras": color("#a8713f"),
    "Ramita": color("#938d2d"),
}
MAT_RAMO = {
    "Papel": color("#cf9655"),         # papel de estraza
    "Cordel": color("#dca869"),
    "Petalo": color("#ecd3aa"),
    "CentroFlor": color("#dfa52b"),
    "Lavanda": color("#906685"),
    "HojaVerde": color("#8b8230"),
    "Tallo": color("#7d8240"),
}
MAT_REGADERA = {"Regadera": color("#8a8150"), "RegaderaOscura": color("#4f4a2c"), "Oxido": color("#94603c")}

# ---------------------------------------------------------------- esqueleto (el del gato, con las medidas de Elio)

BRAZO = {"hombro": (0.15, 0.0, 0.53), "codo": (0.205, -0.006, 0.43), "muneca": (0.232, -0.014, 0.345),
         "fin": (0.245, -0.018, 0.258)}   # lado izquierdo (+X)
HUESOS = esqueleto_chibi(
    cadera=0.24, columna=0.31, pecho=0.40, cuello=0.54, base_cabeza=0.61, craneo=1.00,
    clavicula=(0.04, 0.53), hombro=BRAZO["hombro"], codo=BRAZO["codo"], muneca=BRAZO["muneca"], fin_mano=BRAZO["fin"],
    pierna_x=0.093, rodilla=(0.095, -0.006, 0.15), tobillo=(0.098, 0.0, 0.065),
    dedos=(0.104, -0.085, 0.022), punta=(0.106, -0.15, 0.022),
    oreja=((0.1, 0.02, 0.98), (0.11, 0.02, 1.15)),
    cola=((0.0, 0.12, 0.29), (0.0, 0.16, 0.295), (0.0, 0.19, 0.30), (0.0, 0.215, 0.30)),
)
# Orejas largas: un hueso más en cada una, hijo de Oreja.L/R (las posiciones se fijan al hacer las orejas).
HUESOS["OrejaPunta.L"] = (HUESOS["Oreja.L"][1], (0.13, 0.02, 1.31), "Oreja.L")
HUESOS["OrejaPunta.R"] = (HUESOS["Oreja.R"][1], (-0.13, 0.02, 1.31), "Oreja.R")

pj = Personaje("Elio", HUESOS, MATERIALES)
FRENTE = Vector((0, 1, 0))     # proyectar desde delante: hacia +Y
DETRAS = Vector((0, -1, 0))


# ---------------------------------------------------------------- ayudas (copiadas de Pip y Brumo; candidatas a la base)


def tabla(xs, ys, x):
    """Interpolación lineal en una tabla (xs crecientes)."""
    if x <= xs[0]:
        return ys[0]
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return ys[-1]


def tubo_ancho(p, nombre, puntos, radios, anchos, mat, huesos, seg=12, pasos=4, tapas=("redonda", "redonda"),
               deformar=None, matriz=None, tapa_k=0.85):
    """(Pip) Como Personaje.tubo, pero con un `ancho` por punto: la sección puede girar a lo largo."""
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


def _malla_de(p, nombre):
    """Malla (sin pesos) con los materiales por clave de `p`, enlazada a la escena en el origen."""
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
        if brillo > 0:
            bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
            bsdf.inputs["Emission Strength"].default_value = brillo
        mesh.materials.append(mat)
    tris = sum(len(q.vertices) - 2 for q in mesh.polygons)
    print(f"[objeto] {nombre}: {tris} triángulos, materiales {[m.name for m in mesh.materials]}")
    return ob


def objeto_colgado(p, nombre, rig, hueso, mundo):
    """(Brumo `objeto_aparte` + Pip `objeto_suelto`) Malla rígida hecha con otro `Personaje` en coordenadas locales,
    emparentada a un hueso con la matriz de mundo `mundo` en la pose actual del esqueleto: su origen es el de la malla
    local (el puño, para el ramo). Se puede quitar en Unity desactivando el objeto."""
    ob = _malla_de(p, nombre)
    ob.parent = rig
    ob.parent_type = "BONE"
    ob.parent_bone = hueso
    bpy.context.view_layer.update()
    ob.matrix_world = mundo
    bpy.context.view_layer.update()
    print(f"[personaje] {nombre}: hijo del hueso {hueso}")
    return ob


def fijar_pose(rig, pose):
    """(Pip) Pone una pose {hueso: {eje: grados}} (convenio de la base) sin acción, para medir o renderizar."""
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


def alcanzar(rig, base_pose, variables, coste, pasos=(16.0, 8.0, 4.0, 2.0, 1.0, 0.5), vueltas=30, regular=2e-4):
    """(Pip) IK sencilla por descenso de coordenadas sobre los grados de `variables` [(hueso, eje)]."""
    vals = {v: base_pose.get(v[0], {}).get(v[1], 0.0) for v in variables}

    def pose_de(vs):
        pz = copy.deepcopy(base_pose)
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
    """(Pip) Pose intermedia (grados interpolados eje a eje)."""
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
    """(Pip) Junta poses; las de la derecha mandan hueso a hueso (eje a eje)."""
    out = {}
    for pz in poses:
        for h, v in pz.items():
            if h == "loc":
                out[h] = v
            else:
                out.setdefault(h, {}).update(v)
    return out


def anadir_claves(rig, act, claves):
    """(Pip) Añade claves {fotograma: pose} a una acción ya hecha (huesos que la función de la base no anima)."""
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


def rebote_orejas(largo, periodo, desfase, amp, paso=1.5, retraso=0.8):
    """Cimbreo de las puntas de las dos orejas de pie (X), en bucle si `periodo` divide a `largo`; la derecha va un
    poco detrás de la izquierda."""
    claves = {}
    f = 0.0
    while f <= largo + 1e-6:
        cl = math.cos(2 * math.pi * (f - desfase) / periodo)
        cr = math.cos(2 * math.pi * (f - desfase - retraso) / periodo)
        claves[round(f, 2)] = {"OrejaPunta.L": {"X": amp * cl}, "OrejaPunta.R": {"X": amp * cr}}
        f += paso
    return claves


def densificar(contorno, paso=0.006):
    """(Pip) Mete puntos en los lados largos de un contorno: el calco sigue la curva del cuerpo sin cortarlo."""
    out = []
    for (a, b) in zip(contorno, contorno[1:] + contorno[:1]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / paso))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out


def rect(w, h, r=0.012, n=4, tramo=0.012):
    """(Brumo) Rectángulo de esquinas redondas con los lados partidos cada `tramo`."""
    esquinas = []
    for (qx, qy, a0) in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180),
                         (w / 2 - r, -h / 2 + r, 270)):
        esquinas.append([(qx + r * math.cos(math.radians(a0 + 90 * k / (n - 1))),
                          qy + r * math.sin(math.radians(a0 + 90 * k / (n - 1)))) for k in range(n)])
    pts = []
    for i, arco_ in enumerate(esquinas):
        pts.extend(arco_)
        a, b = arco_[-1], esquinas[(i + 1) % 4][0]
        m = int(math.dist(a, b) / tramo)
        pts.extend((a[0] + (b[0] - a[0]) * k / (m + 1), a[1] + (b[1] - a[1]) * k / (m + 1)) for k in range(1, m + 1))
    return pts


def mancha(r, semilla, n=16, ax=1.0):
    """Contorno de una mancha de tierra: círculo con lóbulos irregulares (radio medio `r`, `ax` = ancho/alto)."""
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        rr = r * (1.0 + 0.16 * math.sin(3 * a + semilla) + 0.10 * math.sin(5 * a + 2.1 * semilla))
        pts.append((rr * math.cos(a) * ax, rr * math.sin(a)))
    return pts


def ovalo(ax, ay, n=24, huevo=0.06):
    return [(ax * math.cos(2 * math.pi * k / n), ay * math.sin(2 * math.pi * k / n) * (1 - huevo * math.sin(2 * math.pi * k / n)))
            for k in range(n)]


# ---------------------------------------------------------------- escultura con campos de distancia
# Manos, pies, rabo, mechón y lazada son volúmenes que se funden unos con otros: con piezas sueltas se ven las
# costuras. Aquí se describen como un campo (distancia con signo, en metros) sobre una rejilla, se saca la
# superficie con OpenVDB (viene con Blender) y se reduce al número de triángulos pedido.


def escultura(p, nombre, campo, caja, mat, huesos, tris, paso=0.004, mover=None):
    """Parte nueva de `p` con la superficie `campo(X, Y, Z) = 0` (arrays de numpy) dentro de `caja` ((x0, y0, z0),
    (x1, y1, z1)), reducida a unos `tris` triángulos. `mover` (Matrix) recoloca los vértices al final."""
    import openvdb
    ejes = [np.arange(a, b + paso, paso, dtype=np.float32) for a, b in zip(*caja)]
    D = campo(*np.meshgrid(*ejes, indexing="ij")).astype(np.float32)
    grid = openvdb.FloatGrid(0.05)
    grid.copyFromArray(np.ascontiguousarray(D))
    pts, tri, quad = grid.convertToPolygons(isovalue=0.0, adaptivity=0.0)
    origen = np.array([e[0] for e in ejes])
    me = bpy.data.meshes.new("_escultura")
    me.from_pydata((np.array(pts) * paso + origen).tolist(), [], np.array(tri).tolist() + np.array(quad).tolist())
    ob = bpy.data.objects.new("_escultura", me)
    bpy.context.scene.collection.objects.link(ob)
    total = sum(len(f.vertices) - 2 for f in me.polygons)
    mod = ob.modifiers.new("Reducir", "DECIMATE")
    mod.ratio = min(1.0, tris / max(1, total))
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m2 = ev.to_mesh()
    verts = [p.bm.verts.new((mover @ v.co) if mover is not None else v.co) for v in m2.vertices]
    caras = []
    for f in m2.polygons:
        try:
            caras.append(p.bm.faces.new([verts[i] for i in f.vertices]))
        except ValueError:
            pass
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    parte = p._parte(nombre, huesos)
    return p._cerrar(parte, verts, caras, mat)


def unir_suave(a, b, k):
    """Unión de dos campos con un filete de unos `k` metros (k pequeño deja un pliegue)."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def cortar_suave(a, b, k):
    """Intersección suave (para fondos planos)."""
    return -unir_suave(-a, -b, k)


def c_elipsoide(X, Y, Z, c, r, giro=None):
    """Distancia aproximada a un elipsoide de centro `c` y radios `r`, girado por la Matrix 3×3 `giro`."""
    x, y, z = X - c[0], Y - c[1], Z - c[2]
    if giro is not None:
        m = giro.transposed()
        x, y, z = (m[0][0] * x + m[0][1] * y + m[0][2] * z, m[1][0] * x + m[1][1] * y + m[1][2] * z,
                   m[2][0] * x + m[2][1] * y + m[2][2] * z)
    k0 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2)
    k1 = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def c_tubo(X, Y, Z, puntos, radios, pasos=4):
    """Distancia a un tubo redondo por la curva que pasa por `puntos`, con un radio por punto."""
    P = curva(puntos, pasos)
    R = curva(list(radios), pasos)
    d = np.full(X.shape, 1.0, dtype=np.float32)
    for a, b, ra, rb in zip(P, P[1:], R, R[1:]):
        ab = b - a
        l2 = max(ab.length_squared, 1e-12)
        t = np.clip(((X - a.x) * ab.x + (Y - a.y) * ab.y + (Z - a.z) * ab.z) / l2, 0.0, 1.0)
        dd = np.sqrt((X - a.x - ab.x * t) ** 2 + (Y - a.y - ab.y * t) ** 2 + (Z - a.z - ab.z * t) ** 2) - (ra + (rb - ra) * t)
        d = np.minimum(d, dd)
    return d


def s_suave(a, b, x):
    """`suave` de la base, sobre arrays."""
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def dist_poligono(pts):
    """Función (u, v) → distancia con signo a un polígono cerrado (negativa dentro): bordes pintados lisos."""
    segs = list(zip(pts, pts[1:] + pts[:1]))

    def f(u, v):
        mejor, dentro = 1e9, False
        for (x0, y0), (x1, y1) in segs:
            dx, dy = x1 - x0, y1 - y0
            t = max(0.0, min(1.0, ((u - x0) * dx + (v - y0) * dy) / max(dx * dx + dy * dy, 1e-12)))
            mejor = min(mejor, math.hypot(u - x0 - dx * t, v - y0 - dy * t))
            if (y0 > v) != (y1 > v) and u < (x1 - x0) * (v - y0) / (y1 - y0) + x0:
                dentro = not dentro
        return -mejor if dentro else mejor
    return f


def suavizar2(pts, pasos=4):
    return [(v.x, v.y) for v in curva([Vector((a, b, 0.0)) for a, b in pts], pasos)]


def hoja_fina(p, nombre, base, punta, ancho, normal, mat, huesos, grueso=0.006, tramos=7, comba=0.0, panza=0.45):
    """Hoja de planta: lente aplanada de `base` a `punta`, con un nervio hundido en el centro de las dos caras."""
    b, t = Vector(base), Vector(punta)
    eje = t - b
    n = Vector(normal)
    n = (n - eje * (n.dot(eje) / eje.length_squared)).normalized()
    lado = eje.normalized().cross(n)
    filas = []
    for i in range(tramos + 1):
        k = i / tramos
        w = ancho * 0.5 * math.sin(math.pi * k ** (0.66 + 0.5 * (panza - 0.45))) ** 0.72 if 0 < i < tramos else 0.0
        g = grueso * 0.5 * (0.35 + 0.65 * math.sin(math.pi * k))
        c = b + eje * k + n * (comba * math.sin(math.pi * k))
        if w <= 0:
            filas.append([p.bm.verts.new(c)])
        else:
            filas.append([p.bm.verts.new(q) for q in (c + lado * w, c + lado * w * 0.5 + n * g, c + n * g * 0.35, c - lado * w * 0.5 + n * g,
                                                      c - lado * w, c - n * g * 0.6)])
    caras = []
    for f0, f1 in zip(filas, filas[1:]):
        for k in range(6):
            q = []
            for v in (f0[k % len(f0)], f0[(k + 1) % 6 % len(f0)], f1[(k + 1) % 6 % len(f1)], f1[k % len(f1)]):
                if v not in q:
                    q.append(v)
            if len(q) >= 3:
                caras.append(p.bm.faces.new(q))
    parte = p._parte(nombre, huesos)
    return p._cerrar(parte, [v for f in filas for v in f], caras, mat)


def rig_de_medida():
    """Esqueleto provisional con los mismos huesos, para calcular poses antes de modelar (se borra después)."""
    arm = bpy.data.armatures.new("_medida")
    r = bpy.data.objects.new("_medida", arm)
    bpy.context.scene.collection.objects.link(r)
    bpy.context.view_layer.objects.active = r
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (h, t, _p) in HUESOS.items():
        eb = arm.edit_bones.new(n)
        eb.head, eb.tail = h, t
    for n, (_h, _t, padre) in HUESOS.items():
        if padre:
            arm.edit_bones[n].parent = arm.edit_bones[padre]
    bpy.ops.object.mode_set(mode="OBJECT")
    return r


# ---------------------------------------------------------------- pose de la hoja: el ramo delante del pecho (IK sencilla)
# Se calcula antes de modelar: el brazo derecho se esculpe ya en esa pose (el puño cerrado sobre el ramo, como en la
# hoja) y se devuelve a la de reposo con la transformada del antebrazo, que lo lleva rígido.

T_MANO = Vector((-0.204, -0.172, 0.402))                     # centro del puño en la hoja (frente y tres cuartos)
T_CODO = Vector((-0.238, -0.055, 0.425))
BRAZO_DER = [("RightShoulder", "Y"), ("RightShoulder", "Z"), ("RightArm", "X"), ("RightArm", "Y"), ("RightArm", "Z"),
             ("RightForeArm", "X"), ("RightForeArm", "Y"), ("RightForeArm", "Z")]


def mano(rig_, lado):
    pb_ = rig_.pose.bones[f"{lado}Hand"]
    return (pb_.head + pb_.tail) / 2, (pb_.tail - pb_.head).normalized()


def coste_ramo(r):
    c = ((mano(r, "Right")[0] - T_MANO).length / 0.003) ** 2
    return c + ((r.pose.bones["RightForeArm"].head - T_CODO).length / 0.02) ** 2


_medida = rig_de_medida()
_mejor = None
for _ini in ({"RightArm": {"X": -20.0, "Y": 30.0}, "RightForeArm": {"X": -70.0, "Z": 20.0}},
             {"RightArm": {"X": -35.0, "Y": 45.0}, "RightForeArm": {"X": -60.0, "Y": -30.0}},
             {"RightArm": {"X": -10.0, "Y": 20.0, "Z": -40.0}, "RightForeArm": {"X": -80.0}},
             {"RightShoulder": {"Y": 8.0}, "RightArm": {"X": -25.0, "Y": 15.0, "Z": 40.0}, "RightForeArm": {"X": -50.0, "Z": 40.0}}):
    _pz = alcanzar(_medida, _ini, BRAZO_DER, coste_ramo, regular=4e-4)
    _c = coste_ramo(_medida)
    if _mejor is None or _c < _mejor:
        _mejor, POSE_HOJA = _c, _pz
fijar_pose(_medida, POSE_HOJA)
SOSTENER = {h: dict(v) for h, v in POSE_HOJA.items()}
M_MANO, D_MANO = (v.copy() for v in mano(_medida, "Right"))
CODO_POSE = _medida.pose.bones["RightForeArm"].head.copy()
_pb = _medida.pose.bones["RightForeArm"]
A_REPOSO_DER = (_pb.matrix @ _pb.bone.matrix_local.inverted()).inverted()       # pose de la hoja → reposo (antebrazo)
print(f"[ik] puño {tuple(round(c, 3) for c in M_MANO)} codo {tuple(round(c, 3) for c in CODO_POSE)} {POSE_HOJA}")
bpy.data.objects.remove(_medida)

# ---------------------------------------------------------------- cabeza

CAB_C = Vector((0.0, 0.012, 0.758))
CAB_A, CAB_P, CAB_ARRIBA, CAB_ABAJO = 0.255, 0.222, 0.242, 0.151
ANILLOS = 30


def cabeza_def(q, d):
    """Bollo: media elipse alta arriba y baja abajo (fondo redondo, apenas más lleno que una elipse), cara algo plana,
    hocico que asoma un poco y nuca llena."""
    h = math.hypot(d.x, d.y)
    if d.z >= 0:
        esc, z = 1.0, CAB_ARRIBA * d.z
    else:
        k = 0.95
        esc = (h ** k) / h if h > 1e-9 else 0.0
        z = -CAB_ABAJO * (-d.z) ** k
    x, y = CAB_A * d.x * esc, CAB_P * d.y * esc
    delante = max(0.0, -d.y)
    y *= 1.0 - 0.145 * delante ** 2 * campana(d.z, 0.30, 0.42)                           # cara algo plana en los ojos
    y -= 0.044 * delante ** 3 * campana(d.x, 0.0, 0.42) * campana(d.z, -0.20, 0.36)     # hocico y mofletes
    y *= 1.0 + 0.04 * max(0.0, d.y)                                                     # nuca llena
    return (x, y, z)


cabeza = pj.forma("Cabeza", CAB_C, (1.0, 1.0, 1.0), "Pelaje", ["Head"], seg=32, anillos=28, deformar=cabeza_def)


def fila(y_px, y=-0.2):
    """Altura (m) del punto que la vista de frente de la hoja dibuja en la fila `y_px`, si está a `y` de profundidad."""
    return (939 - y_px) / 635.5 - 0.0698 * y


# Borde de la crema medido en la hoja (px desde el eje de la cara, fila): cúpula sobre la nariz, bajo los ojos y moflete
# redondo que no llega al contorno. Se proyecta desde delante.
BORDE_CREMA = [(0, 429), (17, 430.5), (27, 434), (36, 439.5), (45, 446), (56, 450.5), (74, 452.5), (94, 451.5), (109, 452.5),
               (119, 457), (127.5, 466), (133, 476), (134.5, 486), (132.5, 498), (126, 512), (117, 524), (106, 536)]
_pol = suavizar2([(a / 637.0, fila(b, -0.21 + 0.1 * (a / 134.0) ** 2)) for a, b in BORDE_CREMA], 3)
_pol = _pol + [(0.150, 0.632), (0.130, 0.612), (0.095, 0.596), (0.0, 0.575), (-0.03, 0.575), (-0.03, _pol[0][1])]
_borde = dist_poligono(_pol)


def crema_cara(q):
    return _borde(abs(q.x), q.z + CAB_C.z) if q.y < -0.012 else 0.05


def afinar(p, parte, f, margen):
    """Parte en cuatro las caras cercanas a la línea f = 0 (a menos de `margen`): el borde pintado sale curvo."""
    caras = [c for c in parte.caras() if min(abs(f(parte.local(v.co))) for v in c.verts) < margen
             or abs(f(parte.local(c.calc_center_median()))) < margen]
    res = bmesh.ops.subdivide_edges(p.bm, edges=list({e for c in caras for e in c.edges}), cuts=1, use_grid_fill=True)
    # La pieza es una isla de la malla: se recogen todos sus vértices andando por las aristas desde uno nuevo.
    pila = [g for g in res["geom_inner"] if isinstance(g, bmesh.types.BMVert)][:1]
    isla = set(pila)
    while pila:
        v = pila.pop()
        for e in v.link_edges:
            w = e.other_vert(v)
            if w not in isla:
                isla.add(w)
                pila.append(w)
    parte.verts = list(isla)


afinar(pj, cabeza, crema_cara, 0.0075)
pj.pintar(cabeza, "PelajeClaro", crema_cara)

# Mechón: dos hojas gruesas que nacen a la derecha de Elio; una sube y acaba en punta, la otra cae sobre la frente
# hacia su izquierda (medidas en el recorte ×3 de la hoja).


def campo_mechon(X, Y, Z):
    arriba = c_tubo(X, Y * 1.25 + 0.006, Z, [(-0.062, 0.0, 0.982), (-0.020, -0.020, 1.012), (0.008, -0.032, 1.038), (0.022, -0.038, 1.069)],
                    [0.013, 0.031, 0.029, 0.007])
    abajo = c_tubo(X, Y * 1.1 + 0.007, Z, [(-0.06, -0.012, 0.986), (-0.028, -0.062, 0.986), (0.014, -0.09, 0.992),
                                          (0.054, -0.088, 1.004), (0.088, -0.074, 1.022)],
                   [0.010, 0.022, 0.030, 0.0225, 0.003])
    return unir_suave(arriba, abajo, 0.004)


escultura(pj, "Mechon", campo_mechon, ((-0.09, -0.15, 0.93), (0.12, 0.05, 1.1)), "Mechon", ["Head"], 420, paso=0.0035)

# ---- orejas: largas, gruesas, de pie, algo abiertas, con el rosa en forma de hoja corrido hacia fuera

PSI = math.radians(6)          # la cara de dentro mira un poco hacia fuera
INCLINA = 6.0                  # grados de apertura
LARGO_OREJA = 0.368
RAIZ_X, RAIZ_Y, RAIZ_Z = 0.098, 0.05, 0.95

# Medio ancho y medio grueso a lo largo (medidos fila a fila en la vista de frente).
FILAS_OREJA = [(0.0, 0.056, 0.032), (0.12, 0.071, 0.034), (0.262, 0.0850, 0.035), (0.4, 0.0903, 0.034), (0.537, 0.0865, 0.032),
               (0.674, 0.0762, 0.029), (0.79, 0.0622, 0.026), (0.877, 0.0465, 0.022), (0.94, 0.0305, 0.017), (0.979, 0.0155, 0.010),
               (1.0, 0.0, 0.0)]
# Rosa: (altura en la oreja, medio ancho, desvío hacia fuera), medido por color en la hoja.
ROSA = [(-0.03, 0.004, 0.012), (0.02, 0.0135, 0.0125), (0.0455, 0.0212, 0.0125), (0.0835, 0.0322, 0.0135), (0.121, 0.0408, 0.0146),
        (0.159, 0.0468, 0.0138), (0.197, 0.0487, 0.0120), (0.2345, 0.0455, 0.0095), (0.2725, 0.0368, 0.0065), (0.305, 0.0255, 0.0035),
        (0.329, 0.0125, 0.0015), (0.342, 0.0, 0.001)]
_rosa = curva([Vector(f) for f in ROSA], 5)


def rosa_en(z):
    if z <= _rosa[0].x or z >= _rosa[-1].x:
        return 0.0, 0.0
    zs = [v.x for v in _rosa]
    return tabla(zs, [v.y for v in _rosa], z), tabla(zs, [v.z for v in _rosa], z)


def copa_de(s):
    """Hueco de la oreja: la cara de delante (seno < 0) se hunde donde va el rosa, con el borde de dentro en relieve."""
    def copa(t, a):
        if math.sin(a) >= 0:
            return (0.0, 0.0)
        xo = s * math.cos(a)                       # +1 hacia fuera de la cabeza
        hondo = 0.026 * campana(xo, 0.16, 0.5) * campana(t, 0.45, 0.36)
        return (0.0, hondo - 0.005 * campana(xo, -0.75, 0.25) * campana(t, 0.42, 0.4))
    return copa


def dentro_oreja(s, largo):
    def f(q):
        w, desvio = rosa_en(q.z)
        if q.y > -0.0005:
            return 0.02
        return abs(q.x - s * desvio) - w if w > 0 else 0.02
    return f


def ejes_oreja(s, inclina, psi=PSI):
    n = Vector((s * math.sin(psi), -math.cos(psi), 0.0))            # cara de dentro de la oreja: delante y afuera
    u = Vector((s * math.sin(math.radians(inclina)), 0.0, math.cos(math.radians(inclina))))
    u = (u - n * u.dot(n)).normalized()
    w = u.cross(n).normalized()
    return w, u, n


for s in (1, -1):
    lado = "L" if s > 0 else "R"
    W, U, N = ejes_oreja(s, INCLINA)
    raiz = Vector((s * RAIZ_X, RAIZ_Y, RAIZ_Z))
    pts, rad = [], []
    for t, w_, g_ in FILAS_OREJA:
        pts.append(raiz + U * (LARGO_OREJA * t) + N * (0.008 * math.sin(math.pi * t)))      # leve curva hacia delante
        rad.append((w_, g_))
    oreja = tubo_ancho(pj, f"Oreja{lado}", pts, rad, [W] * len(pts), "Pelaje", [f"Oreja.{lado}", f"OrejaPunta.{lado}", "Head"],
                       seg=14, pasos=2, deformar=copa_de(s), matriz=marco(raiz, W, U))
    pj.pintar(oreja, "OrejaDentro", dentro_oreja(s, LARGO_OREJA))
    HUESOS[f"Oreja.{lado}"] = (tuple(raiz + U * 0.03), tuple(raiz + U * 0.19), "Head")
    HUESOS[f"OrejaPunta.{lado}"] = (tuple(raiz + U * 0.19), tuple(raiz + U * LARGO_OREJA), f"Oreja.{lado}")

# ---- cara: ojos, cejas, nariz y boca (proyectados desde delante, como se ven en la hoja)

OJO_Z = 0.8295
OJO_X = 0.1045

for s in (1, -1):
    lado = "L" if s > 0 else "R"
    o = Vector((s * OJO_X, 0.0, OJO_Z))
    pj.calco(f"Ojo{lado}", cabeza, ovalo(0.0515, 0.0600, n=28, huevo=0.02), "Ojos", ["Head"], o, separacion=0.0015,
             escalas=(1.0, 0.6, 0.2))
    iris_c = o + Vector((-s * 0.0208, 0, -0.0046))
    pj.calco(f"Iris{lado}", cabeza, ovalo(0.0320, 0.0462, n=26, huevo=0.0), "Iris", ["Head"], iris_c, separacion=0.0028,
             escalas=(1.0, 0.6, 0.2))
    # Reflejo castaño suave en la parte baja del iris (la hoja lo aclara de abajo arriba).
    pj.calco(f"IrisBajo{lado}", cabeza, ovalo(0.0235, 0.0165, n=18, huevo=0.0), "IrisClaro", ["Head"],
             iris_c + Vector((0, 0, -0.0245)), separacion=0.0034, escalas=(1.0, 0.45))
    pj.calco(f"Brillo{lado}", cabeza, ovalo(0.0084, 0.0100, 14, 0.0), "Brillo", ["Head"],
             iris_c + Vector((-s * 0.0133, 0, 0.0263)), separacion=0.0042, escalas=(1.0, 0.4))
    # Párpado: media luna gruesa por arriba (11 mm) que se afina por fuera hasta media altura y por dentro junto al iris.
    lin, anch = [], []
    for ang in range(-40, 191, 15):
        a = math.radians(ang)
        lin.append((s * math.cos(a) * 0.0525, math.sin(a) * 0.0605))
        arco = math.sin(math.radians(max(0.0, min(180.0, (ang + 40) * 180.0 / 230.0))))
        anch.append(0.0006 + 0.0108 * arco ** 1.3 * (0.82 + 0.18 * math.sin(a)))
    pj.trazo(f"Parpado{lado}", cabeza, lin, anch, "Pestanas", ["Head"], o, separacion=0.0042, relieve=0.0015, pasos=2)
    # Ceja: punta fina y baja por fuera; gruesa, alta y redonda por dentro.
    ceja = [(-0.0365, 0.0838), (-0.0235, 0.0979), (-0.0066, 0.1087), (0.0118, 0.1135), (0.0275, 0.1141), (0.0372, 0.1128), (0.0408, 0.1122)]
    pj.trazo(f"Ceja{lado}", cabeza, [(-s * u, v + 0.0035) for u, v in ceja], [0.0012, 0.0078, 0.0125, 0.0150, 0.0156, 0.0126, 0.006],
             "Ceja", ["Head"], o, separacion=0.0022, relieve=0.002)

# Nariz rosa: triángulo redondeado del revés (0,064 × 0,037 m).
p_nariz, n_nariz = pj.rayo(cabeza, Vector((0, -0.6, 0.783)), FRENTE)
NARIZ_Z = [-1.0, -0.75, -0.4, -0.05, 0.3, 0.6, 0.85, 1.0]
NARIZ_W = [0.0, 0.0115, 0.0195, 0.0275, 0.0322, 0.0312, 0.0235, 0.0]


def nariz_def(q, d):
    ancho = 0.0322 * math.sqrt(max(1e-6, 1 - d.z ** 2))
    k = tabla(NARIZ_Z, NARIZ_W, d.z) / ancho if abs(d.z) < 0.999 else 1.0
    return (q[0] * k, q[1] * (0.75 + 0.25 * max(0.0, d.z)), q[2])


pj.forma("Nariz", p_nariz + n_nariz * 0.004, (0.0322, 0.0175, 0.0186), "Nariz", ["Head"], seg=16, anillos=10, deformar=nariz_def)
# Surco del hocico y boca en «w» cerrada con las comisuras hacia arriba.
pj.trazo("Surco", cabeza, [(0.0, 0.766), (0.0, 0.748), (0.0, 0.729)], [0.0049, 0.0049, 0.0049], "Boca", ["Head"],
         Vector((0, 0, 0)), separacion=0.0018, relieve=0.0012)
for s in (1, -1):
    boca = [(0.0, 0.7305), (0.0105, 0.7240), (0.0205, 0.7210), (0.0300, 0.7208), (0.0400, 0.7245), (0.0490, 0.7315), (0.0545, 0.7385),
            (0.0562, 0.7415)]
    pj.trazo(f"Boca{'L' if s > 0 else 'R'}", cabeza, [(s * u, v) for u, v in boca],
             [0.0045, 0.0049, 0.0049, 0.0049, 0.0049, 0.0049, 0.0046, 0.0025], "Boca", ["Head"], Vector((0, 0, 0)), separacion=0.0018,
             relieve=0.0012)

# ---------------------------------------------------------------- cuerpo: camisa, brazos, manos, piernas y pies

TORSO = [  # camisa (z, cx, cy, rx, ry): hombros anchos y caídos (medidos en la espalda de la hoja)
    (0.33, 0.0, 0.004, 0.150, 0.120),
    (0.42, 0.0, 0.0, 0.150, 0.118),
    (0.47, 0.0, 0.0, 0.147, 0.113),
    (0.515, 0.0, 0.002, 0.142, 0.107),
    (0.55, 0.0, 0.004, 0.134, 0.101),
    (0.58, 0.0, 0.006, 0.119, 0.093),
    (0.603, 0.0, 0.008, 0.098, 0.082),
    (0.62, 0.0, 0.010, 0.070, 0.064),
]
torso = pj.loft("Camisa", TORSO, "Camisa", ["Hips", "Spine", "Spine1", "Neck"], seg=20, pasos=2)

HOMBRO, CODO, MUNECA = (Vector(BRAZO[k]) for k in ("hombro", "codo", "muneca"))
MANGAS = []
ROLLO_C, ROLLO_EJE = Vector((0.194, -0.004, 0.457)), Vector((0.515, -0.03, -0.857)).normalized()

for s in (1, -1):
    lado = "Left" if s > 0 else "Right"

    def m(v, s=s):
        return Vector((v[0] * s, v[1], v[2]))

    # Manga caída del cuello al rollo, y rollo de la manga remangada (0,11 × 0,043 m) con canto redondo y un doblez.
    MANGAS.append(pj.tubo(f"Manga{lado}", [m((0.092, 0.002, 0.572)), m((0.140, 0.0, 0.522)), m(ROLLO_C - ROLLO_EJE * 0.004)],
                          [0.036, 0.0475, 0.0505], "Camisa", [f"{lado}Shoulder", f"{lado}Arm", "Spine1"], seg=14, pasos=3,
                          tapas=("redonda", "plana")))
    e = m(ROLLO_EJE)
    c = m(ROLLO_C)
    pj.tubo(f"Rollo{lado}", [c - e * 0.024, c - e * 0.0205, c - e * 0.008, c + e * 0.004, c + e * 0.018, c + e * 0.0225],
            [0.0485, 0.0545, 0.0575, 0.0575, 0.056, 0.049], "Camisa", [f"{lado}Arm"], seg=15, pasos=1, tapas=("plana", "plana"))
    # Brazo de pelo dentro de la manga.
    pj.tubo(f"Brazo{lado}", [m(HOMBRO.lerp(CODO, 0.38)), m(HOMBRO.lerp(CODO, 0.7)), m(CODO)], [0.030, 0.040, 0.045], "Pelaje",
            [f"{lado}Shoulder", f"{lado}Arm", f"{lado}ForeArm"], seg=10, pasos=1)


def campo_brazo_izq(X, Y, Z):
    """Antebrazo y mano izquierdos en reposo, de una pieza y sin muñeca marcada (hoja): puño flojo con el pulgar
    delante y por dentro, separado por un pliegue, y cuatro dedos enroscados hacia el cuerpo."""
    brazo = c_tubo(X, Y, Z, [(0.196, -0.004, 0.447), (0.213, -0.006, 0.400), (0.2315, -0.009, 0.350)], [0.0465, 0.0495, 0.0480])
    Z = Z - 0.005
    palma = c_elipsoide(X, Y, Z, (0.2405, -0.006, 0.327), (0.0445, 0.041, 0.045))
    d = unir_suave(brazo, palma, 0.030)
    dedos = None
    for y, r, baja in ((-0.031, 0.0215, 0.0), (-0.0095, 0.0220, -0.003), (0.0125, 0.0210, 0.0), (0.0320, 0.0185, 0.007)):
        dd = c_tubo(X, Y, Z, [(0.2600, y * 0.92, 0.322), (0.2610, y, 0.296 + baja), (0.2460, y, 0.2785 + baja), (0.2270, y, 0.2805 + baja),
                              (0.2185, y * 0.95, 0.293 + baja)], [r, r, r * 0.98, r * 0.92, r * 0.80], 3)
        dedos = dd if dedos is None else unir_suave(dedos, dd, 0.0050)
    d = unir_suave(d, dedos, 0.009)
    d = unir_suave(d, c_elipsoide(X, Y, Z, (0.2410, -0.024, 0.298), (0.0270, 0.0290, 0.0250)), 0.010)     # el hueco del puño, lleno
    pulgar = c_tubo(X, Y, Z, [(0.2230, -0.028, 0.345), (0.2140, -0.049, 0.322), (0.2110, -0.056, 0.302), (0.2115, -0.055, 0.292)],
                    [0.021, 0.0245, 0.0240, 0.0215], 3)
    return unir_suave(d, pulgar, 0.0036)


escultura(pj, "AntebrazoIzq", campo_brazo_izq, ((0.13, -0.10, 0.235), (0.30, 0.075, 0.50)), "Pelaje",
          ["LeftArm", "LeftForeArm", "LeftHand"], 860, paso=0.0024)


def campo_brazo_der(X, Y, Z):
    """Antebrazo y puño derechos en la pose de la hoja (coordenadas de esa pose): dorso grande hacia fuera y delante y
    tres dedos gordos que rodean el ramo por delante, con las yemas hacia el centro del cuerpo."""
    c_ = CODO_POSE
    brazo = c_tubo(X, Y, Z, [c_, c_.lerp(T_MANO, 0.45), T_MANO], [0.0465, 0.0500, 0.0480])
    palma = c_elipsoide(X, Y, Z, (-0.2080, -0.172, 0.402), (0.0580, 0.0540, 0.0560))
    d = unir_suave(brazo, palma, 0.030)
    dedos = None
    for (xa, ya, za), (xb, yb, zb), r in (((-0.200, -0.206, 0.4245), (-0.1625, -0.210, 0.4225), 0.0212),
                                          ((-0.200, -0.212, 0.3890), (-0.1600, -0.214, 0.3865), 0.0208),
                                          ((-0.203, -0.205, 0.3560), (-0.1690, -0.208, 0.3535), 0.0190)):
        dd = c_tubo(X, Y, Z, [(xa - 0.016, ya + 0.016, za), (xa, ya, za), (xb, yb, zb), (xb + 0.008, yb + 0.022, zb)],
                    [r, r, r * 0.98, r * 0.85], 3)
        dedos = dd if dedos is None else unir_suave(dedos, dd, 0.0045)
    d = unir_suave(d, dedos, 0.008)
    pulgar = c_tubo(X, Y, Z, [(-0.200, -0.168, 0.440), (-0.178, -0.160, 0.440), (-0.160, -0.168, 0.428)], [0.021, 0.0205, 0.017], 3)
    return unir_suave(d, pulgar, 0.006)


escultura(pj, "AntebrazoDer", campo_brazo_der, ((-0.31, -0.26, 0.30), (-0.11, 0.02, 0.50)), "Pelaje", ["RightForeArm", "RightHand"],
          860, paso=0.0024, mover=A_REPOSO_DER)

# Piernas cortas y pies como hogazas, de una pieza: suela plana, costados rectos y dos pliegues hondos que separan tres
# dedos (en la hoja: a 0,21 y 0,54 del ancho desde fuera), curvados hacia dentro al subir.


def campo_pierna(s):
    def campo(X, Y, Z):
        x = X * s
        g = math.radians(5.0)
        u, v = (x - 0.1085) * math.cos(g) + (Y + 0.008) * math.sin(g), -(x - 0.1085) * math.sin(g) + (Y + 0.008) * math.cos(g)
        zt = np.maximum(Z - 0.030, 0.0)
        # Hogaza: elipse de planta que sube como media elipse; el empeine baja hacia la punta.
        alto = 0.0755 - 0.006 * s_suave(0.0, -0.11, v)
        k0 = np.sqrt((u / 0.0925) ** 2 + (v / 0.1085) ** 2 + (zt / alto) ** 2)
        k1 = np.sqrt((u / 0.0925 ** 2) ** 2 + (v / 0.1085 ** 2) ** 2 + (zt / alto ** 2) ** 2)
        pie = k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)
        pie = cortar_suave(pie, 0.002 - Z, 0.015)
        delante = s_suave(-0.028, -0.066, v)
        for u0, inclina, hondo in ((0.0520, -0.16, 0.0090), (-0.0075, -0.20, 0.0090)):
            uc = u0 + inclina * np.maximum(Z - 0.01, 0.0) * (0.4 + 8.0 * np.maximum(Z - 0.01, 0.0))
            mask = delante * s_suave(0.106, 0.060, Z) * (0.35 + 0.65 * s_suave(0.002, 0.024, Z))
            pie = pie + hondo * np.exp(-np.abs(u - uc) / 0.0055) * mask
        for uc, ancho in ((0.074, 0.018), (0.021, 0.024), (-0.044, 0.030)):      # dedos algo abombados
            pie = pie - 0.0036 * np.exp(-((u - uc) / ancho) ** 2) * delante * s_suave(0.085, 0.04, Z)
        pierna = c_tubo(X * s, Y, Z, [(0.0905, 0.0, 0.215), (0.0905, 0.0, 0.14), (0.0915, 0.002, 0.07)], [0.0655, 0.0668, 0.0660])
        return unir_suave(pie, pierna, 0.0075)
    return campo


for s in (1, -1):
    lado = "Left" if s > 0 else "Right"
    caja = ((0.0, -0.135, -0.006), (0.215, 0.12, 0.225)) if s > 0 else ((-0.215, -0.135, -0.006), (0.0, 0.12, 0.225))
    pierna_s = escultura(pj, f"Pierna{lado}", campo_pierna(s), caja, "Pelaje", [f"{lado}UpLeg", f"{lado}Leg", f"{lado}Foot", f"{lado}ToeBase"], 800,
              paso=0.0028)

    pj.apoyar(pierna_s, 0.002)

    # Pernera del pantalón corto: tubo ancho con vuelta marcada y la boca metida hacia dentro (sin tapa a la vista).
    cx = s * 0.0935
    pj.loft(f"Pernera{lado}", [(z, cx, -0.002, r, r * 0.97) for z, r in
                               ((0.148, 0.068), (0.127, 0.0700), (0.1205, 0.0790), (0.1215, 0.0862), (0.1290, 0.0880), (0.1470, 0.0875),
                                (0.1500, 0.0845), (0.1540, 0.0845), (0.1950, 0.0860), (0.2350, 0.0860))],
            "Pantalon", ["Hips", f"{lado}UpLeg"], seg=14, pasos=1)

# Culera y cintura del pantalón (la camisa va metida por dentro; la pretina tapa el borde).
pantalon = pj.loft("Pantalon", [(0.222, 0.0, 0.004, 0.09, 0.07), (0.224, 0.0, 0.003, 0.150, 0.116), (0.236, 0.0, 0.002, 0.167, 0.13),
                                (0.27, 0.0, 0.0, 0.163, 0.131), (0.33, 0.0, 0.002, 0.159, 0.129), (0.385, 0.0, 0.002, 0.155, 0.126),
                                (0.402, 0.0, 0.0, 0.150, 0.120), (0.404, 0.0, 0.0, 0.11, 0.09)], "Pantalon", ["Hips", "Spine"], seg=22,
                   pasos=1)

# ---------------------------------------------------------------- camisa: escote, cuello de picos, tapeta y botón

# Pelo del escote (en sombra bajo la cabeza) y, encima, el cuello de la camisa con los dos picos.
pj.calco("Escote", torso, densificar([(-0.052, 0.618), (0.052, 0.618), (0.0, 0.5655)], 0.010), "PelajeSombra", ["Spine1", "Neck"],
         Vector((0, 0, 0)), separacion=0.0030, escalas=(1.0, 0.6, 0.2))
for s in (1, -1):
    lado = "L" if s > 0 else "R"
    cinta_v = pj.calco(f"CuelloV{lado}", torso, densificar([(s * 0.050, 0.6165), (s * 0.034, 0.586), (s * 0.006, 0.5565), (s * -0.004, 0.5635),
                                                         (s * 0.001, 0.5690), (s * 0.030, 0.6010)], 0.012), "Camisa", ["Spine1", "Neck"],
                       Vector((0, 0, 0)), separacion=0.0062, escalas=(1.0, 0.45))
    pj.engrosar(cinta_v, 0.0035)
    pico = pj.calco(f"PicoCuello{lado}", torso, densificar([(s * 0.040, 0.6185), (s * 0.0805, 0.6195), (s * 0.0790, 0.600), (s * 0.0730, 0.5625),
                                                         (s * 0.0680, 0.5600), (s * 0.0345, 0.5850), (s * 0.028, 0.6030)], 0.012),
                    "Camisa", ["Spine1", "Neck"], Vector((0, 0, 0)), separacion=0.0125, escalas=(1.0, 0.6, 0.25))
    pj.engrosar(pico, 0.0075)
tapeta = pj.calco("Tapeta", torso, densificar([(-0.0125, 0.5590), (0.0020, 0.5640), (0.0195, 0.5740), (0.0195, 0.5205), (-0.0125, 0.5205)], 0.011), "Camisa",
                  ["Spine1", "Spine"], Vector((0, 0, 0)), separacion=0.0040, escalas=(1.0, 0.6, 0.2))
pj.engrosar(tapeta, 0.003)
pb, nb = pj.rayo(torso, Vector((0, -0.5, 0.5445)), FRENTE)
pj.forma("BotonCamisa", pb + nb * 0.006, (0.0096, 0.0096, 0.0045), "BotonCamisa", ["Spine1"], seg=12, anillos=6,
         giro=nb.to_track_quat("Z", "Y").to_matrix().to_4x4())
# Cuello por detrás: banda vuelta que asoma bajo la cabeza.
pts, nrm = [], []
for th in range(100, 261, 16):
    a = math.radians(th)
    pts.append(Vector((0.1150 * math.sin(a), 0.010 - 0.099 * math.cos(a), 0.606)))
    nrm.append(Vector((math.sin(a), -math.cos(a), 0.30)))
pj.cinta("CuelloAtras", pts, nrm, 0.040, 0.014, "Camisa", ["Neck", "Spine1"], pasos=2)

# ---------------------------------------------------------------- delantal: faldón, peto, pretina, bolsillos

FALDON = [
    (0.198, 0.0, -0.010, 0.2105, 0.186),
    (0.26, 0.0, -0.007, 0.1985, 0.172),
    (0.32, 0.0, -0.004, 0.1850, 0.158),
    (0.375, 0.0, -0.001, 0.1735, 0.145),
    (0.412, 0.0, 0.0, 0.1650, 0.136),
]
faldon = pj.loft("Faldon", FALDON, "Mandil", ["Hips", "Spine"], seg=32, pasos=1,
                 arco=lambda z: (-tabla([0.198, 0.412], [144.0, 146.0], z), tabla([0.198, 0.412], [144.0, 146.0], z)))
for v in faldon.verts:                                                  # el bajo cae por delante y sube en los costados
    if v.co.z < 0.30:
        a = abs(math.atan2(v.co.x, -v.co.y))
        v.co.z += 0.0165 * math.sin(min(a, math.pi / 2)) ** 2 * (0.30 - v.co.z) / 0.102
pj.engrosar(faldon, 0.008)

PETO = [(0.396, 0.0, 0.0, 0.1600, 0.129), (0.425, 0.0, 0.0, 0.1575, 0.126), (0.455, 0.0, 0.0, 0.1545, 0.1225),
        (0.49, 0.0, 0.001, 0.1500, 0.1165), (0.5225, 0.0, 0.003, 0.1440, 0.1095)]
PETO_Z = [0.396, 0.425, 0.455, 0.49, 0.5225]
PETO_HW = [0.148, 0.134, 0.1195, 0.107, 0.0985]                          # medio ancho: se abre en curva hacia la cintura


def arco_peto(z):
    rx = tabla(PETO_Z, [f_[3] for f_ in PETO], z)
    a = math.degrees(math.asin(min(0.99, tabla(PETO_Z, PETO_HW, z) / rx)))
    return (-a, a)


peto = pj.loft("Peto", PETO, "Mandil", ["Spine", "Spine1"], seg=16, pasos=1, arco=arco_peto)
pj.engrosar(peto, 0.007)

# Pretina delante y cinta de atar por detrás: una banda que da la vuelta a la cintura, algo más alta por detrás.
pts, nrm = [], []
for th in range(0, 360, 15):
    a = math.radians(th)
    fuera = Vector((math.sin(a), -math.cos(a), 0.0))
    p, n = pj.rayo([faldon, peto, pantalon, torso], Vector((0, 0.0, 0.410 - 0.0125 * math.cos(a))) + fuera * 0.6, -fuera)
    pts.append(p + n * 0.0042)
    nrm.append(Vector((n.x, n.y, 0.0)).normalized())
pretina = pj.cinta("Pretina", pts, nrm, 0.036, 0.0075, "Mandil", ["Hips", "Spine"], cerrada=True, pasos=1)

# Lazada de la espalda (0,20 m): nudo de banda, dos lazos gruesos que caen hacia fuera con un pliegue, y dos puntas.
p_lazo, n_lazo = pj.rayo([pretina], Vector((0, 0.6, 0.422)), DETRAS)
nudo = Vector((0.0, p_lazo.y + 0.014, 0.421))
pj.forma("Nudo", nudo, (0.0235, 0.0175, 0.0265), "Mandil", ["Hips", "Spine"], seg=12, anillos=8,
         deformar=lambda q, d: (q[0] * (0.86 + 0.22 * d.z ** 2), q[1], q[2]))


def campo_lazo(s):
    def campo(X, Y, Z):
        x, y, z = X * s, Y - nudo.y, Z - nudo.z
        ala = c_elipsoide(x, y, z, (0.0600, 0.002, -0.0170), (0.0450, 0.0200, 0.0410), Matrix.Rotation(math.radians(19), 3, "Y"))
        cuello = c_tubo(x, y, z, [(0.006, 0.0, 0.0), (0.030, 0.001, -0.007)], [0.0115, 0.0185])
        d = unir_suave(ala, cuello, 0.018)
        u, w = x, z + 0.004 + 0.27 * (x - 0.02)                        # pliegue a lo largo del lazo
        return d + 0.0075 * np.exp(-(w / 0.0065) ** 2) * s_suave(0.098, 0.060, u) * s_suave(-0.004, 0.008, y)
    return campo


for s in (1, -1):
    lado = "L" if s > 0 else "R"
    caja = ((-0.004, nudo.y - 0.04, 0.34), (0.125, nudo.y + 0.045, 0.48)) if s > 0 else ((-0.125, nudo.y - 0.04, 0.34),
                                                                                       (0.004, nudo.y + 0.045, 0.48))
    escultura(pj, f"Lazo{lado}", campo_lazo(s), caja, "Mandil", ["Hips", "Spine"], 180, paso=0.0032)
    caida = [nudo + Vector((s * 0.010, -0.004, -0.014)), nudo + Vector((s * 0.034, -0.004, -0.050)), nudo + Vector((s * 0.062, -0.006, -0.098))]
    pj.cinta(f"Caida{lado}", caida, [Vector((s * 0.2, 1, 0.1))] * 3, 0.036, 0.0075, "Mandil", ["Hips", "Spine"], pasos=3)

# Tirantes: salen del borde del peto, suben casi rectos, pasan el hombro y bajan cruzados por la espalda a la pretina.
cuerpo_alto = [torso, peto] + MANGAS
for s in (1, -1):
    pts, nrm = [], []
    for kind, x, z in (("f", 0.0815, 0.500), ("f", 0.0825, 0.5225), ("f", 0.0860, 0.550), ("f", 0.0905, 0.580), ("h", 0.0935, 60.0),
                       ("h", 0.0945, 88.0), ("h", 0.0930, 118.0), ("b", 0.0870, 0.590), ("b", 0.0460, 0.548), ("b", 0.0, 0.4985),
                       ("b", -0.0360, 0.466), ("b", -0.0610, 0.442), ("b", -0.0720, 0.424)):
        if kind == "h":
            psi = math.radians(z)
            fuera = Vector((0.0, -math.cos(psi), math.sin(psi)))
            p, n = pj.rayo(cuerpo_alto, Vector((s * x, 0.0, 0.52)) + fuera * 0.6, -fuera)
        elif kind == "f":
            p, n = pj.rayo(cuerpo_alto, Vector((s * x, -0.5, z)), FRENTE)
            n = (n + Vector((0, -0.9, 0))).normalized()                # el tirante mira al frente (no gira con el hombro)
        else:
            p, n = pj.rayo([torso, pantalon], Vector((s * x, 0.5, z)), DETRAS)
        sep = 0.0060 + (0.0075 * campana(x, 0.0, 0.034) if (kind == "b" and s < 0) else 0.0)
        pts.append(p + n * sep)
        nrm.append(n)
    pj.cinta(f"Tirante{'L' if s > 0 else 'R'}", pts, nrm, 0.0335, 0.0075, "Mandil", ["Spine", "Spine1"], pasos=2)

# Botones del peto, en las esquinas de arriba.
for s in (1, -1):
    pb, nb = pj.rayo(peto, Vector((s * 0.0785, -0.5, 0.4925)), FRENTE)
    pj.forma(f"BotonPeto{'L' if s > 0 else 'R'}", pb + nb * 0.0125, (0.0154, 0.0154, 0.0070), "Boton", ["Spine1"], seg=10,
             anillos=5, giro=nb.to_track_quat("Z", "Y").to_matrix().to_4x4())

# Dobladillo del bajo y costura del peto: dos líneas en relieve, como las marca la hoja.
for nombre, z0, sobre, hw in (("CosturaBajo", 0.2185, faldon, 0.168), ("CosturaPeto", 0.5035, peto, 0.062)):
    linea = [(hw * k / 8, z0 + (0.010 * (k / 8) ** 2 if nombre == "CosturaBajo" else 0.0)) for k in range(-8, 9)]
    pj.trazo(nombre, sobre, linea, [0.0020] * len(linea), "MandilOscuro", ["Hips", "Spine"] if nombre == "CosturaBajo" else ["Spine1"],
             Vector((0, 0, 0)), separacion=0.0008, pasos=1)


def bolsillo(nombre, cx, cz, w, h, huesos):
    """(Brumo, sin pespuntes: la hoja no los dibuja) Bolsillo de parche grueso con el dobladillo arriba."""
    b = pj.calco(nombre, faldon, rect(w, h, r=0.022, n=4, tramo=0.034), "Bolsillo", huesos, Vector((cx, 0, cz)), separacion=0.0068,
                 escalas=(1.0, 0.9))
    pj.engrosar(b, 0.0095)
    t = pj.calco(f"{nombre}Doblez", [faldon, b], rect(w - 0.004, 0.0215, 0.007, n=3, tramo=0.034), "Bolsillo", huesos,
                 Vector((cx, 0, cz + h / 2 - 0.0115)), separacion=0.0020, escalas=(1.0, 0.5))
    pj.engrosar(t, 0.003)
    return b, t


BOLS_X, BOLS_Z, BOLS_W, BOLS_H = 0.0795, 0.3125, 0.131, 0.137
bolsillos = []
for s in (1, -1):
    bolsillos += list(bolsillo(f"Bolsillo{'L' if s > 0 else 'R'}", s * BOLS_X, BOLS_Z, BOLS_W, BOLS_H, ["Hips", "Spine"]))


def en_faldon(x, z, fuera=0.0):
    p_, n_ = pj.rayo([faldon, pretina, peto], Vector((x, -0.5, z)), FRENTE)
    return p_ + Vector((0, -1, 0)) * fuera, n_


# Tijeras en el bolsillo derecho de Elio (izquierda de la imagen): dos ojos ovalados que asoman y se juntan abajo.
for i, (dx, incl) in enumerate(((-0.006, 10.0), (0.036, -22.0))):
    c0, _n = en_faldon(-BOLS_X + dx, 0.4135, 0.012)
    g = math.radians(incl)
    ea, eb = Vector((math.cos(g), 0.0, math.sin(g))), Vector((-math.sin(g), 0.0, math.cos(g)))
    aro = []
    for k in range(14):
        a = 2 * math.pi * k / 14
        aro.append(c0 + ea * (0.0168 * math.cos(a)) * (1.0 + 0.10 * math.sin(a)) + eb * (0.0245 * math.sin(a)))
    pj.tubo(f"Tijera{i}", aro, [0.0052] * 14, "Tijeras", ["Hips", "Spine"], seg=7, pasos=1, cerrado=True)
    abajo, _n = en_faldon(-BOLS_X + 0.014, 0.362, 0.004)
    pj.tubo(f"TijeraBrazo{i}", [c0 - eb * 0.0225 + ea * (0.004 if i == 0 else -0.004), abajo], [0.0058, 0.0062], "Tijeras", ["Hips", "Spine"],
            seg=7, pasos=1, tapas=("redonda", "plana"))

# Ramita en el bolsillo izquierdo: dos hojas anchas verde claro, con el nervio marcado.
for i, (xb, zb, xt, zt, w) in enumerate(((0.0640, 0.366, 0.0545, 0.4340, 0.036), (0.0850, 0.364, 0.1200, 0.4450, 0.034))):
    b0, _n = en_faldon(xb, zb, 0.010)
    t0, _n = en_faldon(xt, zt, 0.0)
    t0.y = b0.y + 0.002
    hoja_fina(pj, f"Ramita{i}", b0, t0, w, (0.1 if i else -0.1, -1, 0.1), "Ramita", ["Hips", "Spine"], grueso=0.010, comba=0.006)

# Manchas de tierra: sobre el faldón y los bolsillos, donde las pinta la hoja (bordes redondeados, color cercano al mandil).
MANCHAS = [(-0.1040, 0.2640, 0.0150, 1.5, 1.0, 1), (-0.0620, 0.2850, 0.0090, 1.0, 4.4, 1), (-0.1060, 0.2260, 0.0100, 1.7, 3.0, 0),
           (-0.0700, 0.2270, 0.0075, 1.6, 5.1, 0), (0.0960, 0.3260, 0.0150, 1.45, 4.0, 1), (0.1180, 0.3200, 0.0095, 1.2, 0.7, 1),
           (0.1200, 0.2240, 0.0080, 1.6, 6.0, 0), (0.0200, 0.2250, 0.0065, 1.5, 7.0, 0)]
for i, (mx, mz, mr, ax, sem, en_bolsillo) in enumerate(MANCHAS):
    pj.calco(f"Mancha{i}", bolsillos if en_bolsillo else [faldon], mancha(mr, sem, n=15, ax=ax), "Tierra", ["Hips", "Spine"],
             Vector((mx, 0, mz)), separacion=0.0012, escalas=(1.0, 0.45))

# Rabo de algodón (0,147 × 0,134 m): una bola lisa con el borde de nube, bastante atrás (asoma en el tres cuartos).
RABO_C = Vector((0.004, 0.208, 0.312))


def campo_rabo(X, Y, Z):
    d = c_elipsoide(X, Y, Z, RABO_C, (0.0600, 0.0640, 0.0540))
    for k in range(7):
        a = math.radians(12 + 360 / 7 * k)
        r = 0.0335 if k % 2 else 0.0305
        bola = np.sqrt((X - RABO_C.x - 0.0415 * math.cos(a)) ** 2 + (Y - RABO_C.y - 0.004) ** 2
                       + (Z - RABO_C.z - 0.0360 * math.sin(a)) ** 2) - r
        d = unir_suave(d, bola, 0.0045)
    return d


escultura(pj, "Rabo", campo_rabo, (tuple(RABO_C - Vector((0.095, 0.085, 0.085))), tuple(RABO_C + Vector((0.095, 0.085, 0.085)))),
          "PelajeClaro", ["Tail1", "Hips"], 400, paso=0.0036)

# ---------------------------------------------------------------- montaje

rig, malla = pj.construir()

# ---------------------------------------------------------------- ramo (malla aparte, origen en el puño)
# Modelado en la pose de la hoja con las posiciones medidas en la vista de frente (columna y fila → x y z a una
# profundidad dada) y guardado respecto al puño.

pr = Personaje("Elio_Ramo", HUESOS, MAT_RAMO)
H_RAMO = ["RightHand"]


def hj(col, fil, y):
    """Punto de la hoja (columna y fila de la vista de frente) a la profundidad `y`, respecto al puño."""
    return Vector(((col - 211) / 637.0, y, fila(fil, y))) - M_MANO


def en_mundo(x, y, z):
    return Vector((x, y, z)) - M_MANO


# Cucurucho: hoja de papel enrollada, con la boca en V por delante y las puntas altas a los lados; los bordes se montan
# uno sobre otro en el centro del frente.
BASE_C, BOCA_C = Vector((-0.172, -0.182, 0.398)), Vector((-0.160, -0.178, 0.5))
filas_c = []
SEG_C, FIL_C = 18, 4
for j in range(FIL_C + 1):
    t = j / FIL_C
    fila_c = []
    for k in range(SEG_C + 1):
        th = 2 * math.pi * k / SEG_C
        c_ = math.cos(th)
        monta = 0.007 * max(0.0, 1.0 - th / 1.1) * t
        rx = 0.024 + (0.1025 + monta - 0.024) * t ** 0.86
        ry = 0.023 + (0.066 + monta - 0.023) * t ** 0.86
        zr = 0.456 + 0.060 * min(1.0, abs((th + math.pi) % (2 * math.pi) - math.pi) / 1.25) + 0.020 * max(0.0, -c_)
        centro = BASE_C.lerp(BOCA_C, t)
        z = BASE_C.z + (zr - BASE_C.z) * t
        fila_c.append(pr.bm.verts.new(en_mundo(centro.x + rx * math.sin(th), centro.y - ry * c_, z)))
    filas_c.append(fila_c)
caras_c = [pr.bm.faces.new((f0[k], f0[k + 1], f1[k + 1], f1[k])) for f0, f1 in zip(filas_c, filas_c[1:]) for k in range(SEG_C)]
cono = pr._parte("Cucurucho", H_RAMO)
pr._cerrar(cono, [v for f in filas_c for v in f], caras_c, "Papel", recalcular=False)
bmesh.ops.recalc_face_normals(pr.bm, faces=caras_c)
if sum(1 for f in caras_c if f.normal.dot(f.calc_center_median() - en_mundo(*BOCA_C.lerp(BASE_C, 0.5))) > 0) < len(caras_c) / 2:
    bmesh.ops.reverse_faces(pr.bm, faces=caras_c)
pr.engrosar(cono, 0.0045)
pr.forma("Relleno", en_mundo(-0.166, -0.172, 0.448), (0.050, 0.030, 0.020), "HojaVerde", H_RAMO, seg=10, anillos=5)
# Mango: los tallos envueltos dentro del puño y, debajo, cinco tiras de papel abiertas en abanico.
pr.tubo("Mango", [en_mundo(-0.178, -0.186, 0.338), en_mundo(-0.174, -0.183, 0.37), en_mundo(-0.172, -0.182, 0.41)],
        [0.0205, 0.0215, 0.0245], "Papel", H_RAMO, seg=10, pasos=1, tapas=("plana", "plana"))
for i, (col, fil, y, dz) in enumerate(((78, 754, -0.200, 0.0), (93, 755, -0.212, 0.0), (104, 753, -0.190, 0.0), (112, 750, -0.206, 0.0),
                                       (124, 741, -0.196, 0.0))):
    fin_t = hj(col, fil, y)
    ini_t = en_mundo(-0.176 + (col - 103) * 0.00085, (y - 0.19) / 2, 0.356)
    pr.cinta(f"Tira{i}", [ini_t, ini_t.lerp(fin_t, 0.55) + Vector((0, -0.002, 0)), fin_t], [Vector((0.12 * (i - 2) / 2, -1, 0.1))] * 3, 0.0185, 0.0075,
             "Papel", H_RAMO, pasos=1)
# Cordel: vuelta bajo el puño y lazo redondo que asoma a la derecha de los dedos, con una punta.
pr.cinta("Cordel", [en_mundo(-0.177 + 0.0235 * math.sin(2 * math.pi * k / 10), -0.186 - 0.0235 * math.cos(2 * math.pi * k / 10), 0.338)
                    for k in range(10)], lambda p: Vector((p.x - en_mundo(-0.177, 0, 0).x, p.y - en_mundo(0, -0.186, 0).y, 0.0)),
         0.009, 0.005, "Cordel", H_RAMO, cerrada=True, pasos=1)
aro_c = hj(126.5, 695, -0.215)
pr.tubo("LazoCordel", [aro_c + Vector((0.0105 * math.cos(2 * math.pi * k / 12), 0.003 * math.cos(2 * math.pi * k / 12), 0.0115 * math.sin(2 * math.pi * k / 12)))
                       for k in range(12)], [0.0038] * 12, "Cordel", H_RAMO, seg=5, pasos=1, cerrado=True)
pr.cinta("PuntaCordel", [aro_c + Vector((-0.006, 0.0, -0.010)), aro_c + Vector((-0.003, -0.002, -0.030)), aro_c + Vector((0.004, 0.0, -0.047))],
         [Vector((0, -1, 0))] * 3, 0.008, 0.004, "Cordel", H_RAMO, pasos=1)
# Hojas: anchas, con nervio (punta, base, ancho, profundidad), medidas una a una.
for i, (pc, pf, bc, bf, w, y, n) in enumerate(((48.5, 546, 88, 586, 0.043, -0.182, (-0.15, -1, 0.15)), (97.5, 536.5, 95, 584, 0.040, -0.176, (0, -1, 0.1)),
                                               (34, 587.5, 78, 604, 0.038, -0.196, (-0.1, -1, 0.35)), (168.5, 576, 143, 602, 0.030, -0.184, (0.2, -1, 0.1)),
                                               (182, 597, 146, 619, 0.035, -0.204, (0.2, -1, 0.25)), (67.5, 622, 99, 647, 0.033, -0.226, (-0.1, -1, 0.3)),
                                               (121, 622, 104, 648, 0.025, -0.232, (0.2, -1, 0.2)))):
    hoja_fina(pr, f"Hoja{i}", hj(bc, bf, y + 0.012), hj(pc, pf, y), w, n, "HojaVerde", H_RAMO, grueso=0.010, comba=0.005)
pr.tubo("Tallo", [hj(92, 606, -0.224), hj(97, 628, -0.230), hj(102, 649, -0.226)], [0.0045, 0.0045, 0.004], "Tallo", H_RAMO, seg=6, pasos=1)


def margarita(nombre, c, n, r, giro_p):
    """Margarita: cinco pétalos redondos y gruesos alrededor de un botón amarillo."""
    n = Vector(n).normalized()
    R = n.to_track_quat("Z", "Y").to_matrix()
    for k in range(5):
        a = math.radians(giro_p + 72 * k)
        d = R @ Vector((math.cos(a), math.sin(a), 0.0))
        giro = Matrix((d, n.cross(d), n)).transposed().to_4x4()
        pr.forma(f"{nombre}P{k}", c + d * r * 0.60 + n * 0.002 * (k % 2), (r * 0.47, r * 0.40, r * 0.15), "Petalo", H_RAMO, seg=8, anillos=5, giro=giro)
    pr.forma(f"{nombre}Centro", c + n * r * 0.13, (r * 0.315, r * 0.315, r * 0.20), "CentroFlor", H_RAMO, seg=9, anillos=5, giro=R.to_4x4())


margarita("Margarita0", hj(90, 591.5, -0.232), (-0.08, -1.0, 0.18), 0.0475, 96.0)
margarita("Margarita1", hj(134, 620, -0.242), (0.12, -1.0, 0.12), 0.0365, 84.0)
# Racimo morado: bolitas ovaladas en cono, la punta a 0,636 m.
for i, (col, fil, y, r) in enumerate(((134.5, 543.5, -0.196, 0.0135), (124, 556, -0.200, 0.0140), (143.5, 557.5, -0.200, 0.0140),
                                      (133.5, 567, -0.213, 0.0150), (117, 572, -0.198, 0.0142), (149, 576.5, -0.200, 0.0150),
                                      (133.5, 587, -0.216, 0.0165), (118, 589, -0.200, 0.0150), (151, 598, -0.206, 0.0160),
                                      (139, 606, -0.200, 0.0150), (127, 603, -0.196, 0.0150))):
    pr.forma(f"Bolita{i}", hj(col, fil, y), (r, r, r * 1.22), "Lavanda", H_RAMO, seg=7, anillos=5)

fijar_pose(rig, POSE_HOJA)
M_RAMO = Matrix.Translation(M_MANO)
ramo = objeto_colgado(pr, "Elio_Ramo", rig, "RightHand", M_RAMO)
reposo_rig(rig)

# ---------------------------------------------------------------- regadera (objeto suelto, origen en su base)

pg = Personaje("Regadera", HUESOS, MAT_REGADERA)
H_REG = ["Hips"]
# Medidas de la hoja (recorte de abajo a la derecha, ~650 px/m): cuerpo algo cónico de 0,135 m de alto y 0,158 m de
# ancho en el aro de abajo, labio grueso arriba, asa plana que nace en el labio por delante y baja a media altura por
# detrás, pitorro grueso desde abajo y alcachofa grande mirando arriba y adelante con siete agujeros.
cuerpo_reg = pg.tubo("Cuerpo", [(0, 0, 0.008), (0, 0, 0.065), (0, 0, 0.118)], [0.0705, 0.0655, 0.0600], "Regadera", H_REG, seg=24,
                     pasos=2, tapas=("plana", "plana"))
pg.tubo("AroAbajo", [(0, 0, 0.0), (0, 0, 0.004), (0, 0, 0.013), (0, 0, 0.0185)], [0.0745, 0.0790, 0.0790, 0.0720], "Regadera", H_REG,
        seg=24, pasos=1, tapas=("plana", "plana"))
pg.tubo("Labio", [(0.0618 * math.cos(2 * math.pi * k / 18), 0.0618 * math.sin(2 * math.pi * k / 18), 0.1235) for k in range(18)],
        [0.0108] * 18, "Regadera", H_REG, seg=8, pasos=1, cerrado=True)
pg.forma("Boca", (0, 0, 0.1215), (0.055, 0.055, 0.0015), "RegaderaOscura", H_REG, seg=20, anillos=4)
pg.tubo("Asa", [(0, -0.041, 0.130), (0, -0.032, 0.172), (0, 0.006, 0.201), (0, 0.054, 0.192), (0, 0.087, 0.152), (0, 0.088, 0.100),
                (0, 0.069, 0.060)], [(0.0125, 0.0085)] * 7, "Regadera", H_REG, seg=10, pasos=3, ancho=(1, 0, 0))
pg.tubo("Pitorro", [(0, -0.050, 0.046), (0, -0.083, 0.068), (0, -0.110, 0.092), (0, -0.124, 0.106)], [0.0245, 0.019, 0.0158, 0.0145],
        "Regadera", H_REG, seg=14, pasos=2, tapas=("plana", "plana"))
eje_p = Vector((0, -0.62, 0.78)).normalized()
c_rose = Vector((0, -0.131, 0.115))
giro_rose = eje_p.to_track_quat("Z", "Y").to_matrix().to_4x4()
pg.forma("Alcachofa", c_rose, (0.0345, 0.0345, 0.0115), "Regadera", H_REG, seg=20, anillos=8, giro=giro_rose,
         deformar=lambda q, d: (q[0], q[1], q[2] * (0.55 if d.z > 0 else 1.0)))
ex_r = eje_p.cross(Vector((1, 0, 0))).normalized()
cara_rose = c_rose + eje_p * 0.0066
for i, (u, v) in enumerate([(0, 0)] + [(0.0185 * math.cos(2 * math.pi * k / 6 + 0.3), 0.0185 * math.sin(2 * math.pi * k / 6 + 0.3)) for k in range(6)]):
    pg.forma(f"Agujero{i}", cara_rose + Vector((u, 0, 0)) + ex_r * v, (0.0036, 0.0036, 0.0016), "RegaderaOscura", H_REG, seg=8, anillos=4,
             giro=giro_rose)
for i, (ang, z, r, sem) in enumerate(((25.0, 0.030, 0.0135, 1.0), (52.0, 0.050, 0.0085, 2.0), (66.0, 0.024, 0.0105, 3.0), (34.0, 0.084, 0.0065, 4.0),
                                     (78.0, 0.092, 0.0075, 5.0), (8.0, 0.058, 0.0070, 6.0))):
    a = math.radians(ang)
    n_ = Vector((math.cos(a), math.sin(a), 0.0))
    pg.calco(f"Oxido{i}", cuerpo_reg, mancha(r, sem, n=14), "Oxido", H_REG, Vector((0, 0, z)), derecha=Vector((-math.sin(a), math.cos(a), 0.0)),
             hacia=-n_, separacion=0.0012, escalas=(1.0, 0.5))
regadera = _malla_de(pg, "Regadera")
regadera.location = (0.55, -0.05, 0.0)

# ---------------------------------------------------------------- clips

BRAZO_R = ("RightShoulder", "RightArm", "RightForeArm", "RightHand")


def con_ramo(claves, largo, ciclo, k=0.25):
    """El brazo derecho lleva el ramo en todos los clips: a cada clave de esos huesos se le suma `SOSTENER` y lo que
    pedía el clip se reduce a `k`; la pose se fija al principio (y al final en los de un disparo)."""
    out = {f: dict(p) for f, p in claves.items()}
    for f, pose in out.items():
        for h in BRAZO_R:
            if h in pose:
                g = {e: v * k for e, v in pose[h].items()}
                for e, v in SOSTENER.get(h, {}).items():
                    g[e] = g.get(e, 0.0) + v
                pose[h] = g
    for f in ((0,) if ciclo else (0, largo)):
        out.setdefault(f, {})
        for h, giros in SOSTENER.items():
            if h not in out[f]:
                out[f][h] = dict(giros)
    return out


def clips_con_ramo(construye, k=0.25):
    """(Brumo `clips_con_mazo`) Ejecuta funciones de clip de la base pasando sus claves por `con_ramo`."""
    original = base.accion

    def accion_con_ramo(rig_, nombre, largo, claves, ciclo):
        return original(rig_, nombre, largo, con_ramo(claves, largo, ciclo, k), ciclo)
    base.accion = accion_con_ramo
    try:
        return construye()
    finally:
        base.accion = original


def accion_ramo(nombre, largo, claves, ciclo):
    """Clip propio: las claves del brazo derecho son desvíos sobre `SOSTENER` (k = 1)."""
    return accion(rig, nombre, largo, con_ramo(claves, largo, ciclo, 1.0), ciclo)


# Adulto sereno: respira despacio, habla con la izquierda (la derecha lleva el ramo) y camina tranquilo.
CLIPS = clips_con_ramo(lambda: {
    "Reposo": clip_reposo(rig, largo=72, respiro=2.6, cola=4.0, oreja=-12.0, brazos=3.0),
    "Hablar": clip_hablar(rig, largo=56, lado="Left", brazo=0.9),
    "Caminar": clip_caminar(rig, largo=20, muslo=22.0, brazo=18.0, rebote=0.014, cola=5.0),
})
anadir_claves(rig, CLIPS["Reposo"], rebote_orejas(72, 36, 4.0, 3.0, paso=3.0))
anadir_claves(rig, CLIPS["Hablar"], rebote_orejas(56, 28, 2.0, 5.0, paso=2.0))
anadir_claves(rig, CLIPS["Caminar"], rebote_orejas(20, 10, 1.0, 8.0, paso=1.0))

# Saludar (un disparo, 54 f): en la puerta, levanta la mano izquierda, la mueve tres veces con la cabeza ladeada y
# las orejas atentas, y vuelve al reposo.
arriba_mano = {"LeftShoulder": {"Z": -4}, "LeftArm": {"Y": -62, "X": -12}, "LeftForeArm": {"Y": -72, "X": -8}, "LeftHand": {"Y": -6}}
CLIPS["Saludar"] = accion_ramo("Saludar", 54, {
    0: {"loc": (0, 0, 0), "Spine": {}, "Spine1": {}, "Head": {}, "LeftShoulder": {}, "LeftArm": {}, "LeftForeArm": {},
        "LeftHand": {}, "Oreja.L": {}, "Oreja.R": {}, "OrejaPunta.L": {}, "OrejaPunta.R": {}, "Tail1": {}},
    5: {"loc": (0, 0, -0.004), "Spine": {"X": 2}, "LeftArm": {"Y": -10, "X": 5}, "LeftForeArm": {"X": -20},
        "Oreja.L": {"X": 4}, "Oreja.R": {"X": 4}},
    11: unir({"loc": (0, 0, 0.006), "Spine": {"X": -2, "Y": -2}, "Spine1": {"Y": -3}, "Head": {"Y": 7, "X": -3, "Z": 4},
              "Oreja.L": {"X": -8, "Y": 4}, "Oreja.R": {"X": -8, "Y": 4}, "OrejaPunta.L": {"X": 8}, "OrejaPunta.R": {"X": 8},
              "Tail1": {"Z": 8}}, arriba_mano),
    16: {"LeftForeArm": {"Y": -88, "X": -8}, "LeftHand": {"Y": -16}, "OrejaPunta.L": {"X": -5}, "OrejaPunta.R": {"X": -3}},
    21: {"LeftForeArm": {"Y": -60, "X": -8}, "LeftHand": {"Y": 10}, "Head": {"Y": 8, "X": -2, "Z": 5}, "OrejaPunta.L": {"X": 5},
         "OrejaPunta.R": {"X": 6}},
    26: {"LeftForeArm": {"Y": -88, "X": -8}, "LeftHand": {"Y": -16}, "OrejaPunta.L": {"X": -4}, "OrejaPunta.R": {"X": -4}},
    31: {"LeftForeArm": {"Y": -60, "X": -8}, "LeftHand": {"Y": 10}, "Tail1": {"Z": -6}},
    36: {"LeftForeArm": {"Y": -84, "X": -8}, "LeftHand": {"Y": -12}, "Head": {"Y": 6, "X": -1, "Z": 3}},
    41: {"loc": (0, 0, 0.002), "LeftArm": {"Y": -30, "X": -6}, "LeftForeArm": {"Y": -30, "X": -14}, "LeftHand": {"Y": 0},
         "Head": {"Y": 3, "X": 1}, "Oreja.L": {"X": -2}, "Oreja.R": {"X": -2}, "OrejaPunta.L": {"X": 3}, "OrejaPunta.R": {"X": 2},
         "Spine": {"X": 0}, "Spine1": {}},
    48: {"loc": (0, 0, 0), "LeftArm": {"Y": -4}, "LeftForeArm": {"X": -6}, "Head": {"Y": 1}, "Tail1": {"Z": 2}},
}, False)

# Sobresalto (un disparo, 54 f): el marco de la puerta se pliega delante. Da un respingo, retrocede dos pasos
# tambaleándose, barre a Pip (a su izquierda y algo delante) con el brazo izquierdo para taparlo, aprieta el ramo
# contra el pecho y se queda agachado y echado atrás, con las orejas pegadas y la mirada en la puerta.
QUIETO = {"loc": (0, 0, 0), "Hips": {}, "Spine": {}, "Spine1": {}, "Neck": {}, "Head": {}, "LeftShoulder": {}, "LeftArm": {},
          "LeftForeArm": {}, "LeftHand": {}, "RightArm": {}, "RightForeArm": {}, "RightHand": {}, "LeftUpLeg": {}, "LeftLeg": {},
          "LeftFoot": {}, "RightUpLeg": {}, "RightLeg": {}, "RightFoot": {}, "Oreja.L": {}, "Oreja.R": {}, "OrejaPunta.L": {},
          "OrejaPunta.R": {}, "Tail1": {}}
TAPAR = {"LeftShoulder": {"Z": 6}, "LeftArm": {"Y": -48, "X": -34, "Z": 10}, "LeftForeArm": {"X": -18, "Y": -6},
         "LeftHand": {"X": 8, "Y": 6}}
APRETAR = {"RightArm": {"X": 4, "Y": -4}, "RightForeArm": {"X": -8}}
OREJAS_ATRAS = {"Oreja.L": {"X": -42, "Y": -8}, "Oreja.R": {"X": -42, "Y": 8}, "OrejaPunta.L": {"X": -18}, "OrejaPunta.R": {"X": -18}}


def agachado(caida, inclina, giro_cuerpo):
    """Tronco echado atrás y girado hacia Pip, caderas abajo (las piernas se ajustan luego con `pies_al_suelo`)."""
    return {"loc": (0.012, 0.135, -caida), "Hips": {"Z": giro_cuerpo * 0.5}, "Spine": {"X": -inclina, "Z": giro_cuerpo * 0.5},
            "Spine1": {"X": -inclina * 0.5, "Z": giro_cuerpo * 0.3}, "Head": {"X": inclina * 1.1, "Z": 14, "Y": -3}, "Tail1": {"Z": -6}}


def pies_al_suelo(pose, adelante=(0.0, 0.0)):
    """Dobla caderas, rodillas y tobillos para que, con las caderas bajadas, los tobillos sigan a su altura de reposo
    y las plantas planas (IK sencilla sobre X). `adelante` adelanta un pie (m) respecto del otro."""
    variables = [(f"{l}{h}", "X") for l in ("Left", "Right") for h in ("UpLeg", "Leg", "Foot")]
    tob = {l: Vector(HUESOS[f"{l}Foot"][0]) for l in ("Left", "Right")}
    punta = {l: Vector(HUESOS[f"{l}ToeBase"][1]) for l in ("Left", "Right")}
    fijar_pose(rig, pose)
    hips0 = rig.pose.bones["Hips"].head.copy()

    def coste(r):
        c = 0.0
        for i, l in enumerate(("Left", "Right")):
            t = r.pose.bones[f"{l}Foot"].head
            p_ = r.pose.bones[f"{l}ToeBase"].tail
            c += ((t.z - tob[l].z) / 0.002) ** 2 + ((p_.z - punta[l].z) / 0.002) ** 2
            c += ((t.y - (hips0.y + adelante[i])) / 0.01) ** 2
        return c
    inicial = unir(pose, {"LeftUpLeg": {"X": -20}, "LeftLeg": {"X": 40}, "LeftFoot": {"X": -20}, "RightUpLeg": {"X": -20},
                          "RightLeg": {"X": 40}, "RightFoot": {"X": -20}})
    return alcanzar(rig, inicial, variables, coste, regular=1e-5)


POSE_FIN = pies_al_suelo(unir(QUIETO, agachado(0.032, 10.0, 12.0), TAPAR, APRETAR, OREJAS_ATRAS), adelante=(-0.02, 0.03))
POSE_ATERRIZA = pies_al_suelo(unir(QUIETO, agachado(0.04, 13.0, 9.0), TAPAR, APRETAR, OREJAS_ATRAS,
                                   {"LeftArm": {"Y": -52, "X": -38, "Z": 12}, "OrejaPunta.L": {"X": -8}, "OrejaPunta.R": {"X": -6}}),
                              adelante=(-0.02, 0.03))
reposo_rig(rig)
CLIPS["Sobresalto"] = accion_ramo("Sobresalto", 54, {
    0: dict(QUIETO),
    3: unir(QUIETO, {"loc": (0, 0.008, 0.018), "Spine": {"X": -6}, "Spine1": {"X": -5}, "Head": {"X": -10},
                     "Oreja.L": {"X": -8, "Y": 4}, "Oreja.R": {"X": -8, "Y": -4}, "OrejaPunta.L": {"X": -12}, "OrejaPunta.R": {"X": -12},
                     "LeftArm": {"Y": -22, "X": -8}, "LeftForeArm": {"X": -35}, "RightForeArm": {"X": -10}, "Tail1": {"Z": 10}}),
    8: unir(QUIETO, {"loc": (0.0, 0.05, 0.006), "Hips": {"Z": 5}, "Spine": {"X": -12, "Z": 4}, "Spine1": {"X": -7},
                     "Head": {"X": -4, "Z": 9}, "RightUpLeg": {"X": 26}, "RightLeg": {"X": 32}, "RightFoot": {"X": 8},
                     "LeftUpLeg": {"X": -6}, "LeftLeg": {"X": 8}, "LeftArm": {"Y": -40, "X": -22, "Z": 6}, "LeftForeArm": {"X": -24},
                     "RightArm": {"X": 3}, "RightForeArm": {"X": -8}, "Oreja.L": {"X": -24}, "Oreja.R": {"X": -24},
                     "OrejaPunta.L": {"X": 10}, "OrejaPunta.R": {"X": 8}, "Tail1": {"Z": -8}}),
    13: unir(QUIETO, {"loc": (0.008, 0.1, 0.004), "Hips": {"Z": 9}, "Spine": {"X": -15, "Z": 6}, "Spine1": {"X": -8, "Z": 3},
                      "Head": {"X": 2, "Z": 12}, "LeftUpLeg": {"X": 24}, "LeftLeg": {"X": 34}, "LeftFoot": {"X": 6},
                      "RightUpLeg": {"X": -4}, "RightLeg": {"X": 10}, "LeftArm": {"Y": -50, "X": -32, "Z": 10},
                      "LeftForeArm": {"X": -20, "Y": -4}, "RightArm": {"X": 4, "Y": -4}, "RightForeArm": {"X": -8},
                      "Oreja.L": {"X": -34, "Y": -6}, "Oreja.R": {"X": -34, "Y": 6}, "OrejaPunta.L": {"X": -10},
                      "OrejaPunta.R": {"X": -12}, "Tail1": {"Z": 6}}),
    18: POSE_ATERRIZA,
    23: unir(mezclar(POSE_ATERRIZA, POSE_FIN, 0.7), {"Head": {"X": 13, "Z": 16, "Y": -4}, "OrejaPunta.L": {"X": 6},
                                                     "OrejaPunta.R": {"X": 8}}),
    29: unir(POSE_FIN, {"OrejaPunta.L": {"X": -24}, "OrejaPunta.R": {"X": -22}}),
    36: POSE_FIN,
    54: POSE_FIN,
}, False)
reposo_rig(rig)

# ---------------------------------------------------------------- guardar y exportar


def exportar_fbx_con(rig_, objetos, ruta, animaciones=True):
    """(Brumo) `exportar_fbx` de la base con más objetos: la malla y los objetos emparentados a huesos (el ramo)."""
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    reposo_rig(rig_)
    bpy.ops.object.select_all(action="DESELECT")
    rig_.select_set(True)
    for o in objetos:
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig_
    opciones = dict(
        filepath=ruta, use_selection=True, object_types={"ARMATURE", "MESH"}, mesh_smooth_type="FACE",
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        add_leaf_bones=False, use_armature_deform_only=True, bake_anim=animaciones,
    )
    if animaciones:
        opciones.update(bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                        bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0)
    bpy.ops.export_scene.fbx(**opciones)
    print(f"[personaje] FBX: {ruta}")


def exportar_regadera(ruta):
    """La regadera sola, en el origen (su base en el suelo), sin esqueleto ni animación."""
    guardado = regadera.matrix_world.copy()
    regadera.matrix_world = Matrix.Identity(4)
    bpy.ops.object.select_all(action="DESELECT")
    regadera.select_set(True)
    bpy.context.view_layer.objects.active = regadera
    bpy.ops.export_scene.fbx(
        filepath=ruta, use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE",
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True, bake_anim=False)
    regadera.matrix_world = guardado
    bpy.context.view_layer.update()
    print(f"[personaje] FBX: {ruta}")


# Encuadre de la hoja elio-v2.png: 637 px/m (1,00 m del cráneo al suelo), suelo en la fila 939 y el eje de Elio en
# las columnas 211 (frente), 590 (tres cuartos) y 962 (espalda).
HOJA = {"alto": 1024, "ancho": 1170, "px_por_m": 637.0, "suelo": 939,
        "centros": {"frente": 211, "tresc": 590, "espalda": 962}, "giros": {"tresc": -30.0}}

estudio = Estudio(luz=2.2)
bpy.context.scene.eevee.taa_render_samples = 96       # vistas sin grano
estudio.vista("//elio_tresc.png", 512, 1024, HOJA["px_por_m"], suelo_px=HOJA["suelo"], giro=-30.0, renderizar=False)
os.makedirs(os.path.dirname(os.path.abspath(BLEND)), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0      # sin copia «.blend1» al reescribir
reposo_rig(rig)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND))
exportar_fbx_con(rig, [malla, ramo], os.path.abspath(FBX), animaciones=True)
exportar_regadera(FBX_REGADERA)

# ---------------------------------------------------------------- vistas


def vistas_elio(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    regadera.hide_render = True
    out = {}
    for vista, giro in HOJA_VISTAS:
        fijar_pose(rig, POSE_HOJA)
        ruta = os.path.join(carpeta, f"elio_{vista}.png")
        estudio.vista(ruta, 512, HOJA["alto"], HOJA["px_por_m"], suelo_px=HOJA["suelo"], giro=HOJA["giros"].get(vista, giro))
        out[vista] = ruta
    reposo_rig(rig)
    return out


def primer_plano(salida, px_por_m=592.0, giro=0.0):
    """La cabeza del primer plano de la hoja (a la derecha) junto a la del modelo, a la misma escala, ×2."""
    sheet = _leer(HOJA_PNG)[:, :, :3]
    x0, y0, w, h = 1184, 30, 330, 430
    a = sheet[y0:y0 + h, x0:x0 + w]
    tmp = os.path.join(tempfile.mkdtemp(prefix="elio_"), "cabeza.png")
    fijar_pose(rig, {})
    ramo.hide_render = True
    estudio.vista(tmp, w, h, px_por_m, centro=(-(1349 - x0 - w / 2) / px_por_m, 0.0), suelo_px=(785 - y0), giro=giro,
                  elevacion=3.0)
    ramo.hide_render = False
    b = _sobre_fondo(_leer(tmp), estudio.fondo)
    par = np.concatenate([a, np.ones((h, 4, 3), dtype=np.float32) * 0.15, b], axis=1)
    par = np.repeat(np.repeat(par, 2, axis=0), 2, axis=1)
    _guardar(par, salida)
    shutil.rmtree(os.path.dirname(tmp), ignore_errors=True)


def vista_regadera(salida, px_por_m=650.0):
    """La regadera de la hoja (abajo a la derecha) junto a la del modelo, a la misma escala, ×2."""
    sheet = _leer(HOJA_PNG)[:, :, :3]
    x0, y0, w, h = 1325, 465, 190, 165
    a = sheet[y0:y0 + h, x0:x0 + w]
    ocultos = [o for o in (rig, malla, ramo) if not o.hide_render]
    for o in ocultos:
        o.hide_render = True
    guardado = regadera.matrix_world.copy()
    regadera.matrix_world = Matrix.Identity(4)
    regadera.hide_render = False
    tmp = os.path.join(tempfile.mkdtemp(prefix="elio_"), "regadera.png")
    estudio.vista(tmp, w, h, px_por_m, centro=(0.0, -0.010), suelo_px=150, giro=62.0, elevacion=9.0)
    regadera.matrix_world = guardado
    regadera.hide_render = True
    for o in ocultos:
        o.hide_render = False
    b = _sobre_fondo(_leer(tmp), estudio.fondo)
    par = np.concatenate([a, np.ones((h, 4, 3), dtype=np.float32) * 0.15, b], axis=1)
    _guardar(np.repeat(np.repeat(par, 2, axis=0), 2, axis=1), salida)
    shutil.rmtree(os.path.dirname(tmp), ignore_errors=True)


if QUE in ("todo", "hoja"):
    vistas = vistas_elio(VISTAS)
    montar_comparacion(HOJA_PNG, vistas, HOJA, os.path.join(VISTAS, "cmp_Elio.jpg"),
                       superpuesta=os.path.join(VISTAS, "cmp_Elio_contorno.jpg"),
                       recortes={"cara": (40, 250, 350, 320, os.path.join(VISTAS, "cmp_Elio_cara.jpg"), 2),
                                 "cara_tresc": (420, 250, 350, 320, os.path.join(VISTAS, "cmp_Elio_cara_tresc.jpg"), 2),
                                 "orejas": (60, 90, 330, 260, os.path.join(VISTAS, "cmp_Elio_orejas.jpg"), 2),
                                 "cuerpo": (20, 530, 390, 420, os.path.join(VISTAS, "cmp_Elio_cuerpo.jpg"), 2),
                                 "espalda": (775, 530, 380, 420, os.path.join(VISTAS, "cmp_Elio_espalda.jpg"), 2),
                                 "cuello": (130, 535, 170, 100, os.path.join(VISTAS, "cmp_Elio_cuello.jpg"), 4),
                                 "manos": (295, 660, 130, 140, os.path.join(VISTAS, "cmp_Elio_mano.jpg"), 3),
                                 "mano_ramo": (15, 520, 200, 260, os.path.join(VISTAS, "cmp_Elio_mano_ramo.jpg"), 2),
                                 "manos_espalda": (770, 670, 390, 130, os.path.join(VISTAS, "cmp_Elio_manos_espalda.jpg"), 2),
                                 "pies": (60, 845, 300, 100, os.path.join(VISTAS, "cmp_Elio_pies.jpg"), 3),
                                 "pies_tresc": (445, 845, 300, 105, os.path.join(VISTAS, "cmp_Elio_pies_tresc.jpg"), 2)})
    primer_plano(os.path.join(VISTAS, "cmp_Elio_primer_plano.jpg"))
    vista_regadera(os.path.join(VISTAS, "cmp_Regadera.jpg"))


def cargar_personaje(ruta_blend, nombres):
    """(Brumo) Añade los objetos `nombres` desde una COPIA temporal de otro .blend, sin tocar el original."""
    tmp = tempfile.mkdtemp(prefix="pj_")
    copia = os.path.join(tmp, "copia.blend")
    shutil.copyfile(ruta_blend, copia)
    with bpy.data.libraries.load(copia, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in nombres]
    out = {}
    for o in dst.objects:
        if o is None:
            continue
        bpy.context.scene.collection.objects.link(o)
        if o.animation_data:
            o.animation_data.action = None
        out[o.name] = o
    shutil.rmtree(tmp, ignore_errors=True)
    return out


def vista_con_otros(estudio_, rigs, salida, separacion=0.7, px_por_m=440):
    """(Brumo) Varios personajes a escala en fila: de frente, en tres cuartos y con la cámara ISO del juego."""
    n = len(rigs)
    for i, r in enumerate(rigs):
        r.location.x = (i - (n - 1) / 2) * separacion
    bpy.context.view_layer.update()
    carpeta = tempfile.mkdtemp(prefix="grupo_")
    rutas = []
    for i, (giro, elev, suelo) in enumerate(((0.0, 6.0, 660), (-30.0, 8.0, 660), (-20.0, 35.0, 590))):
        ruta = os.path.join(carpeta, f"v{i}.png")
        estudio_.vista(ruta, 1000, 720, px_por_m, suelo_px=suelo, giro=giro, elevacion=elev)
        rutas.append(ruta)
    tira(rutas, salida, fondo=estudio_.fondo)
    shutil.rmtree(carpeta, ignore_errors=True)
    for r in rigs:
        r.location.x = 0.0
    bpy.context.view_layer.update()
    return salida


if QUE == "todo":
    regadera.hide_render = True
    # Fila 1: Reposo, Hablar ×2, Caminar ×2. Fila 2: Saludar ×2, Sobresalto f8, f18 y f54 (pose sostenida).
    hoja_de_poses(estudio, rig, [(CLIPS["Reposo"], 36), (CLIPS["Hablar"], 9), (CLIPS["Hablar"], 28), (CLIPS["Caminar"], 0),
                                 (CLIPS["Caminar"], 5), (CLIPS["Saludar"], 16), (CLIPS["Saludar"], 21),
                                 (CLIPS["Sobresalto"], 8), (CLIPS["Sobresalto"], 18), (CLIPS["Sobresalto"], 54, -60.0)],
                  os.path.join(VISTAS, "poses_elio.jpg"), columnas=5, px_por_m=400, alto=620)
    extremo = accion(rig, "_Extremo", 1, {0: {"LeftArm": {"Y": -95}, "RightArm": {"X": -80}, "RightForeArm": {"X": -70},
                                              "LeftUpLeg": {"X": -60}, "LeftLeg": {"X": 70}, "Head": {"Z": 30, "X": 10},
                                              "Spine": {"X": 15, "Z": -10}, "Tail1": {"Z": 35},
                                              "Oreja.L": {"X": -30}, "OrejaPunta.L": {"X": -30}, "Oreja.R": {"Y": -25},
                                              "OrejaPunta.R": {"X": 30}}}, False)
    hoja_de_poses(estudio, rig, [(extremo, 0, 0.0), (extremo, 0, -90.0), (extremo, 0, 160.0)],
                  os.path.join(VISTAS, "pesos_extremos.jpg"), px_por_m=400, alto=620)
    bpy.data.actions.remove(extremo)

    # Elio (con el ramo, en la pose de la hoja), Pip y el gato del juego, a escala y desde copias de sus .blend.
    pip = cargar_personaje(PIP_BLEND, ("Pip", "Pip_Malla", "Cinta_Violeta", "Carrete"))
    if "Carrete" in pip:
        pip["Carrete"].hide_render = True       # en reposo cuelga junto a la cadera sin pose pensada
    gato, gato_malla, _ = cargar_gato(GATO_BLEND)
    fijar_pose(rig, POSE_HOJA)
    vista_con_otros(estudio, [rig, pip["Pip"], gato], os.path.join(VISTAS, "elio_pip_gato.jpg"))
    reposo_rig(rig)

comprobar_fbx(os.path.abspath(FBX))
for o in bpy.data.objects:
    if o.parent is not None:
        print(f"[fbx] {o.name}: hijo de {o.parent.name} ({o.parent_type} {o.parent_bone})")
comprobar_fbx(FBX_REGADERA)
for o in bpy.data.objects:
    if o.type == "MESH":
        zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
        print(f"[fbx] Regadera.fbx: {o.name} z {min(zs):.3f}…{max(zs):.3f}, origen {tuple(round(c, 3) for c in o.matrix_world.translation)}")
