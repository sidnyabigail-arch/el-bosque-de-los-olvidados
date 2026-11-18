"""Formas de modelado para los kits de Blender, encima de kit_base.py (El bosque de los olvidados).

    from kit_formas import *      # trae también todo kit_base: Piece, piece, MATERIALS, U, leaf, export...

A diferencia de los kits (que se ejecutan enteros al importarlos), este módulo solo define funciones: se
puede importar desde cualquier kit. Todo está probado en Blender 5.2.1 con Art/scripts/ejemplos_pantano.py.

Qué hay:
- Curvas y tubos: `curva`, `remuestra`, `tubo`, `recorre`.
- Sólidos: `elipsoide` (sustituye a Piece.blob), `bloque` (caja con chaflanes), `tabla`, `maroma`.
- Láminas con normales «de bola»: `lamina`, `fronda`, `brizna`, `musgo`.
- Formas orgánicas: `fundir` (une volúmenes en una talla), `tocar`, `trazo` (líneas de malla sobre la talla).
- Final de un kit: `medidas` (datos de encaje para Unity) y `termina` (como `finish`, con color de fondo).

Convenciones de kit_base: coordenadas de Unity (x este, y arriba, z norte, metros), origen de la pieza en su
apoyo, frente hacia −z, sin UV, un material por superficie con clave declarada en MATERIALS.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from kit_base import *  # noqa: E402,F401,F403

ARRIBA = Vector((0.0, 1.0, 0.0))


def curva(puntos, pasos=4):
    """Curva suave (Catmull-Rom) que pasa por los puntos de control, con `pasos` tramos entre cada dos."""
    P = [Vector(q) for q in puntos]
    n = len(P)
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        for s in range(pasos):
            t = s / pasos
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t))
    out.append(P[-1])
    return [tuple(v) for v in out]


def remuestra(valores, n):
    """`n` valores repartidos sobre la lista dada, interpolando (los radios a lo largo de una curva)."""
    if len(valores) == 1 or n == 1:
        return [valores[0]] * n
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(valores) - 1)
        k = min(int(t), len(valores) - 2)
        out.append(valores[k] + (valores[k + 1] - valores[k]) * (t - k))
    return out


def tubo(p, puntos, radios, mat, pasos=4, segmentos=8, **mas):
    """Tubo liso por unos puntos de control, con el radio que se quiera en cada uno: ramas, raíces, nervios
    del tronco, cejas. Devuelve los puntos de la curva (para colgar o apoyar cosas en ella)."""
    pts = curva(puntos, pasos)
    p.sweep(pts, remuestra(radios, len(pts)), mat, segments=segmentos, **mas)
    return pts


def recorre(pts, paso):
    """Puntos a `paso` metros unos de otros a lo largo de una polilínea, cada uno con su tangente."""
    P = [Vector(q) for q in pts]
    out = []
    resto = 0.0
    for i in range(len(P) - 1):
        tramo = P[i + 1] - P[i]
        largo = tramo.length
        if largo < 1e-9:
            continue
        t = tramo / largo
        s = resto
        while s <= largo:
            out.append((P[i] + t * s, t))
            s += paso
        resto = s - largo
    return out


def elipsoide(p, centro, radios, mat, semilla=0, relieve=0.0, subdiv=2, frecuencia=1.8, liso=True):
    """Elipsoide con las caras hacia fuera. `radios` = número o (rx, ry, rz). Con `relieve`, abollado con ruido
    (matas, musgo, rocas redondas). Sustituye a `Piece.blob`, que a veces sale del revés."""
    if not isinstance(radios, (tuple, list)):
        radios = (radios, radios, radios)
    verts = bmesh.ops.create_icosphere(p.bm, subdivisions=subdiv, radius=1.0)["verts"]
    desfase = Vector((semilla * 7.13, semilla * 3.71, semilla * 1.93))
    for v in verts:
        d = v.co.normalized()
        k = 1.0 + (relieve * noise.noise(d * frecuencia + desfase) if relieve else 0.0)
        v.co = U(*p.T((centro[0] + d.x * radios[0] * k, centro[1] + d.y * radios[1] * k, centro[2] + d.z * radios[2] * k)))
    caras = list({f for v in verts for f in v.link_faces})
    bmesh.ops.recalc_face_normals(p.bm, faces=caras)
    medio = U(*p.T(tuple(centro)))
    for f in caras:
        f.normal_update()
    if sum(1 for f in caras if f.normal.dot(f.calc_center_median() - medio) < 0.0) > len(caras) / 2:
        bmesh.ops.reverse_faces(p.bm, faces=caras)
    indice = p.slot(mat)
    for f in caras:
        f.material_index = indice
        f.smooth = liso


def bloque(p, centro, tam, mat, bisel=0.03, azar=0.0, semilla=0, giro=0.0):
    """Sillar, dado o peñasco: caja de `tam` = (ancho x, alto y, fondo z) con TODAS las aristas matadas y,
    con `azar`, las esquinas movidas. Es un casco convexo de 24 puntos: cada esquina se abre en tres."""
    hx, hy, hz = tam[0] / 2, tam[1] / 2, tam[2] / 2
    b = min(bisel, hx * 0.45, hy * 0.45, hz * 0.45)
    rng = random.Random(semilla * 977 + 13)
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                x = sx * hx + rng.uniform(-azar, azar)
                y = sy * hy + rng.uniform(-azar, azar)
                z = sz * hz + rng.uniform(-azar, azar)
                pts += [(x, y - sy * b, z - sz * b), (x - sx * b, y, z - sz * b), (x - sx * b, y - sy * b, z)]
    p.push(centro[0], centro[1], centro[2], yaw=giro)
    p.hull(pts, mat)
    p.pop()


def tabla(p, a, b, ancho, grueso, mat, y=0.0, semilla=0, canto=0.012):
    """Tabla de `a` a `b` (puntos x, z en planta) entre y e y + grueso: cantos de arriba matados, las dos
    puntas cortadas algo torcidas y un ancho distinto en cada una. Casco convexo de 12 puntos."""
    rng = random.Random(semilla * 131 + 7)
    dx, dz = b[0] - a[0], b[1] - a[1]
    largo = math.hypot(dx, dz) or 1.0
    tx, tz = dx / largo, dz / largo
    nx, nz = -tz, tx
    pts = []
    for (cx, cz) in (a, b):
        w = ancho / 2 * rng.uniform(0.88, 1.0)
        sesgo = rng.uniform(-0.035, 0.035)
        for lado in (-1, 1):
            ex, ez = cx + tx * sesgo * lado, cz + tz * sesgo * lado
            for (fuera, yy) in ((w, y), (w, y + grueso - canto), (w - canto, y + grueso)):
                pts.append((ex + nx * fuera * lado, yy, ez + nz * fuera * lado))
    p.hull(pts, mat)


def maroma(p, a, b, comba=0.12, grosor=0.04, mat="Cuerda", paso=0.08):
    """Maroma combada entre dos puntos (x, y, z). El radio sube y baja cada `paso`: se leen los cordones
    retorcidos sin modelarlos."""
    a, b = Vector(a), Vector(b)
    n = max(6, int((b - a).length / paso))
    pts, radios = [], []
    for i in range(n + 1):
        t = i / n
        q = a.lerp(b, t)
        q.y -= comba * 4.0 * t * (1.0 - t)
        pts.append(tuple(q))
        radios.append(grosor * (1.0 if i % 2 else 0.76))
    p.sweep(pts, radios, mat, segments=6, smooth=True)


def lamina(p, verts, caras, mat, luz, normal_up=0.3):
    """Láminas de una cara (hojas, musgo, barbas) con normales «de bola» alrededor del punto `luz`: se
    iluminan como un volumen. Ordena cada cara para que mire hacia donde miran esas normales: en el juego
    da igual (estos materiales se dibujan por las dos caras), pero la vista previa de Blender deja en negro
    las láminas que quedan de espaldas y engaña al juzgar el color."""
    B = [U(*p.T(v)) for v in verts]
    c = U(*p.T(tuple(luz)))
    arriba = Vector((0.0, 0.0, 1.0))
    orden = []
    for cara in caras:
        n = (B[cara[1]] - B[cara[0]]).cross(B[cara[2]] - B[cara[0]])
        medio = sum((B[i] for i in cara), Vector()) / len(cara)
        hacia = (medio - c).normalized() + arriba * normal_up
        orden.append(list(cara) if n.dot(hacia) >= 0.0 else list(reversed(cara)))
    p.mesh(verts, orden, mat, recalc=False, normal_center=luz, normal_up=normal_up)


def musgo(p, centro, radios, semilla, fleco=8, largo=0.22, mat="Musgo"):
    """Cojín de musgo: elipsoide abollado y, colgando de su borde, un fleco de mechones en punta. El material
    de musgo se dibuja por las dos caras (como las hojas): los mechones son láminas de una cara."""
    rng = random.Random(semilla * 61 + 11)
    c = Vector(centro)
    elipsoide(p, centro, radios, mat, semilla=semilla, relieve=0.22, frecuencia=2.6)
    luz = tuple(c - ARRIBA * 1.2)
    for i in range(fleco):
        a = 2.0 * math.pi * (i + rng.uniform(-0.3, 0.3)) / max(fleco, 1)
        fuera = Vector((math.cos(a), 0.0, math.sin(a)))
        lado = Vector((-fuera.z, 0.0, fuera.x))
        base = c + Vector((fuera.x * radios[0] * 1.0, -radios[1] * 0.3, fuera.z * radios[2] * 1.0))
        cae = largo * rng.uniform(0.45, 1.0)
        w = rng.uniform(0.07, 0.12)
        pts = [base - lado * w, base + lado * w, base + lado * (w * 0.55) - ARRIBA * (cae * 0.6) + fuera * 0.02,
               base - ARRIBA * cae + fuera * 0.03, base - lado * (w * 0.6) - ARRIBA * (cae * 0.5) + fuera * 0.02]
        lamina(p, [tuple(v) for v in pts], [[0, 1, 2, 3, 4]], mat, luz, normal_up=0.9)


def fronda(p, base, direccion, largo, ancho, caida, mat, luz, normal_up=0.35):
    """Fronda dentada que sale de `base` hacia `direccion` y se vence hacia abajo (`caida` = cuánto baja la
    punta, en largos). Es una tira con nervio central: se puede curvar, cosa que una hoja plana no."""
    d = Vector(direccion).normalized()
    lado = d.cross(ARRIBA)
    lado = lado.normalized() if lado.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    base = Vector(base)
    # (posición a lo largo, semiancho): dientes que apuntan hacia la punta.
    perfil = [(0.0, 0.05), (0.20, 0.30), (0.23, 0.11), (0.44, 0.34), (0.47, 0.11), (0.66, 0.30), (0.69, 0.09),
              (0.85, 0.20), (0.87, 0.05), (1.0, 0.0)]
    verts, caras = [], []
    for (v, w) in perfil:
        centro = base + d * (largo * v) - ARRIBA * (caida * largo * v * v)
        # El borde cae un poco respecto al nervio: la fronda hace tejadillo.
        cae = ARRIBA * (0.12 * w * ancho)
        verts += [tuple(centro - lado * (w * ancho) - cae), tuple(centro), tuple(centro + lado * (w * ancho) - cae)]
    for k in range(len(perfil) - 1):
        i, j = 3 * k, 3 * (k + 1)
        caras += [[i, i + 1, j + 1, j], [i + 1, i + 2, j + 2, j + 1]]
    lamina(p, verts, caras, mat, luz, normal_up=normal_up)


def brizna(p, base, direccion, largo, ancho, mat, luz, arco=0.4):
    """Hoja larga y estrecha que sube y se abre hacia `direccion` (espadañas, juncos, hierba alta)."""
    d = Vector(direccion).normalized()
    lado = d.cross(ARRIBA).normalized()
    base = Vector(base)
    verts, caras = [], []
    n = 5
    for j in range(n + 1):
        t = j / n
        centro = base + ARRIBA * (largo * t * (1.0 - 0.3 * t)) + d * (largo * (0.06 * t + arco * t ** 3))
        if j == n:
            verts.append(tuple(centro))
        else:
            w = ancho / 2 * (1.0 - 0.9 * t ** 1.5)
            verts += [tuple(centro - lado * w), tuple(centro + lado * w)]
    for j in range(n - 1):
        caras.append([2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2])
    caras.append([2 * (n - 1), 2 * (n - 1) + 1, 2 * n])
    lamina(p, verts, caras, mat, luz, normal_up=1.2)


# ---- formas orgánicas: se modela con «barro» (volúmenes cerrados que se solapan) y se funde


def de_blender(co):
    """Blender → Unity (inversa de `U`)."""
    return Vector((-co.x, co.z, -co.y))


def fundir(destino, bulto, mat, voxel=0.02, suavizado=4, triangulos=4000, suelo=None, hundir=0.012):
    """Funde los volúmenes cerrados de `bulto` (un Piece suelto, que no está en `pieces`) en una sola malla:
    remallado por vóxeles, alisado de las juntas, asiento plano en y = `suelo` (si se da) y reducción a
    `triangulos`. La añade a `destino` y devuelve un árbol BVH de la superficie (ver `tocar`).
    Viene de jardin_estatuas.py: es lo que evita el aspecto de primitivas pegadas."""
    malla = bpy.data.meshes.new("_bulto")
    bulto.bm.to_mesh(malla)
    bulto.bm.free()
    obj = bpy.data.objects.new("_bulto", malla)
    bpy.context.scene.collection.objects.link(obj)
    rem = obj.modifiers.new("Remesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = voxel
    rem.adaptivity = 0.0
    if suavizado:
        liso = obj.modifiers.new("Smooth", "SMOOTH")
        liso.factor = 0.5
        liso.iterations = suavizado
    dg = bpy.context.evaluated_depsgraph_get()
    fundida = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
    if suelo is not None:
        co = np.empty(len(fundida.vertices) * 3, dtype=np.float32)
        fundida.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        co[:, 2] = np.maximum(co[:, 2], suelo + hundir) - hundir
        fundida.vertices.foreach_set("co", co.ravel())
        fundida.update()
    obj2 = bpy.data.objects.new("_fundida", fundida)
    bpy.context.scene.collection.objects.link(obj2)
    total = sum(len(poly.vertices) - 2 for poly in fundida.polygons)
    if triangulos and total > triangulos:
        dec = obj2.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = triangulos / total
    dg = bpy.context.evaluated_depsgraph_get()
    final = bpy.data.meshes.new_from_object(obj2.evaluated_get(dg), depsgraph=dg)
    vs = [destino.bm.verts.new(v.co) for v in final.vertices]
    indice = destino.slot(mat)
    for poly in final.polygons:
        try:
            cara = destino.bm.faces.new([vs[i] for i in poly.vertices])
        except ValueError:
            continue
        cara.material_index = indice
        cara.smooth = True
    arbol = BVHTree.FromPolygons([v.co.copy() for v in final.vertices], [tuple(poly.vertices) for poly in final.polygons])
    for o in (obj, obj2):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in (malla, fundida, final):
        bpy.data.meshes.remove(m)
    return arbol


def tocar(arbol, origen, direccion, lejos=20.0):
    """Primer punto de la superficie fundida desde `origen` hacia `direccion`: (punto, normal) o None."""
    hit, normal, _, _ = arbol.ray_cast(U(*origen), U(*direccion).normalized(), lejos)
    if hit is None:
        return None
    return de_blender(hit), de_blender(normal)


def trazo(p, arbol, puntos, grosor, mat, desde=-3.0, pasos=4):
    """Línea dibujada con malla sobre una superficie fundida: proyecta los puntos (x, y) desde delante
    (z = `desde`, mirando a +z) y tiende un cordón medio hundido. Para ojos cerrados, bocas e incrustaciones:
    lo que en la pintura es un trazo y ninguna textura sin UV puede dar."""
    en_piel = []
    for (x, y, _z) in curva([(x, y, 0.0) for (x, y) in puntos], pasos):
        toque = tocar(arbol, (x, y, desde), (0.0, 0.0, 1.0))
        if toque is not None:
            en_piel.append(tuple(toque[0]))
    if len(en_piel) >= 2:
        radios = [grosor * 0.45] + [grosor] * (len(en_piel) - 2) + [grosor * 0.45]
        p.sweep(en_piel, radios, mat, segments=6, smooth=True)


# ---------------------------------------------------------------- final de un kit


def medidas():
    """Imprime, por pieza, su caja en ejes de Unity (ancho × fondo × alto), sus triángulos y sus materiales.
    Son los datos de encaje que necesita el constructor: alturas de apoyo, radios, vuelos. Va antes de
    exportar, porque `export` libera las mallas."""
    for p in pieces:
        cos = [de_blender(v.co) for v in p.bm.verts]
        if not cos:
            continue
        lo = [min(c[i] for c in cos) for i in range(3)]
        hi = [max(c[i] for c in cos) for i in range(3)]
        print(f"[medidas] {p.name}: x {lo[0]:.2f}…{hi[0]:.2f}  y {lo[1]:.2f}…{hi[1]:.2f}  z {lo[2]:.2f}…{hi[2]:.2f}  "
              f"({hi[0] - lo[0]:.2f} × {hi[2] - lo[2]:.2f} × {hi[1] - lo[1]:.2f})  {p.triangles()} triángulos  {', '.join(p.mats)}")


def termina(collection_name="Kit", view="sur", fondo=(0.33, 0.27, 0.2)):
    """Final de un kit, como `finish()`: lee la línea de órdenes, imprime las medidas y exporta. `fondo` es
    el color de la vista previa: conviene el del sitio donde irá la pieza (agua, césped, piedra), porque la
    silueta se juzga contra él.

        blender --background --factory-startup --python <kit>.py -- <salida.blend> <salida.fbx> [vista.png [prefijos [vista]]]
    """
    if len(argv) < 2:
        raise SystemExit("Uso: ... -- <salida.blend> <salida.fbx> [vista.png [prefijos [sur|iso|bajo|este|cenital|norte]]]")
    medidas()
    export(argv[0], argv[1], argv[2] if len(argv) > 2 and argv[2] not in ("", "-") else None,
           only=[n for n in argv[3].split(",") if n] if len(argv) > 3 and argv[3] not in ("", "-") else None,
           collection_name=collection_name, view=argv[4] if len(argv) > 4 else view, background=fondo)
