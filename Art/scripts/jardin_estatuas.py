"""Kit «estatuas» del Jardín del Último Atardecer (El bosque de los olvidados).

Piezas (Art/JardinUltimo/PLANO-JARDIN.md §4.4): Cierva_Guardiana, Cierva_Astas, Cervatilla, Estatua_Cierva,
Estatua_Coneja, Estela_Raices, Santuario_Raices y Santuario_Cristales. Sin interfaz:

    ~/blender/blender --background --factory-startup --python Art/scripts/jardin_estatuas.py -- \
        Art/JardinUltimo/estatuas_v1.blend Art/JardinUltimo/fbx/Jardin_Estatuas.fbx \
        Art/JardinUltimo/vistas/estatuas_kit.png [prefijos [vista]]

Técnica. Las figuras (cierva, cervatilla y las dos estatuas) se esculpen sumando volúmenes lisos que se
solapan (`tubo`, `huso`, `bola`, `falda`) en un bulto aparte; `fundir` los une con un remallado por vóxeles,
alisa las juntas, aplana el asiento y reduce la malla al presupuesto de triángulos. En los animales las masas
grandes se funden primero con mucho alisado y el detalle fino (cabeza, orejas, cañas) después, con poco. Lo que lleva otro material
(orejas por dentro, párpados, guirnalda, ramo, naranjas, motas) se añade después sobre la superficie ya
fundida, que se consulta con `tocar` y `pegar`. Raíces y astas son tubos de sección variable que se solapan.

Variables de entorno solo para trabajar (no cambian lo exportado si no se usan):
    ESTATUAS_SOLO=Cierva,Estela      construye solo las piezas que empiezan así
    ESTATUAS_VISTAS=sur,iso,pintura  renderiza además esas vistas en <vista>_<nombre>.png (tamaño: ESTATUAS_RES=1200x900)
    ESTATUAS_CONTEXTO=1              añade bultos de las piezas vecinas (estela, tarima, peana, pedestal) para ver el encaje
    ESTATUAS_DEPURA=1                imprime los vértices extremos de cada pieza
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from kit_base import *  # noqa: E402,F401,F403

# Claves nuevas (colores de vista previa; ver el informe del kit).
MATERIALS.update({
    # Interior de las orejas y pezuñas de la Guardiana: rosa pálido, sin brillo, una cara.
    "CiervaRosa": (0.93, 0.70, 0.66),
    # Párpados, hocicos y ojos de las figuras: trazo oscuro cálido, sin brillo, una cara.
    "TrazoOscuro": (0.33, 0.18, 0.16),
})

# Vistas de comprobación propias: «pintura» imita la proyección del concepto (fondo comprimido a un tercio);
# «juego_cierva» y «juego_coneja» son la cámara del juego cuando Unity gira las estatuas ∓70° en su alcoba.
VIEWS.update({
    "pintura": (0, 19), "frente": (0, 6), "oeste": (90, 15), "oriente": (-90, 15),
    "juego_cierva": (70, 35), "juego_coneja": (-70, 35), "pintura_cierva": (70, 19), "pintura_coneja": (-70, 19),
    "noreste": (-135, 30), "noroeste": (135, 30),
})

SOLO = [s for s in os.environ.get("ESTATUAS_SOLO", "").split(",") if s]


def quiere(nombre):
    return not SOLO or any(nombre.startswith(s) for s in SOLO)


# ---------------------------------------------------------------- utilidades de modelado


def de_blender(co):
    """Blender → Unity (inversa de `U`)."""
    return Vector((-co.x, co.z, -co.y))


class Marco:
    """Sistema local de una parte del cuerpo: `p(adelante, arriba, izquierda)` da el punto en la pieza."""

    def __init__(self, origen, adelante, arriba=(0.0, 1.0, 0.0), giro=0.0):
        self.o = Vector(origen)
        self.f = Vector(adelante).normalized()
        self.l = self.f.cross(Vector(arriba)).normalized()
        self.u = self.l.cross(self.f).normalized()
        if giro:
            a = math.radians(giro)
            self.u, self.l = (self.u * math.cos(a) + self.l * math.sin(a)), (self.l * math.cos(a) - self.u * math.sin(a))

    def p(self, f=0.0, u=0.0, l=0.0):
        return self.o + self.f * f + self.u * u + self.l * l

    def v(self, f=0.0, u=0.0, l=0.0):
        return self.f * f + self.u * u + self.l * l


def rumbo(guinada, cabeceo):
    """Dirección a partir de la guiñada (0° = −z, el frente; 90° = −x; −90° = +x) y el cabeceo (+ hacia arriba)."""
    g, c = math.radians(guinada), math.radians(cabeceo)
    return Vector((-math.sin(g) * math.cos(c), math.sin(c), -math.cos(g) * math.cos(c)))


def _par(r):
    return (float(r[0]), float(r[1])) if isinstance(r, (tuple, list)) else (float(r), float(r))


def curva(puntos, radios=None, pasos=4):
    """Curva suave (Catmull-Rom) por los puntos de control, con `pasos` tramos entre cada dos. Los radios
    (números o pares) se interpolan sin pasarse de los valores vecinos."""
    pts = [Vector(q) for q in puntos]
    n = len(pts)
    rs = [_par(r) for r in radios] if radios is not None else None
    out_p, out_r = [], []
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        for k in range(pasos):
            t = k / pasos
            t2, t3 = t * t, t * t * t
            out_p.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
            if rs:
                s = t * t * (3 - 2 * t)
                out_r.append((rs[i][0] + (rs[i + 1][0] - rs[i][0]) * s, rs[i][1] + (rs[i + 1][1] - rs[i][1]) * s))
    out_p.append(pts[-1])
    if rs:
        out_r.append(rs[-1])
        return out_p, out_r
    return out_p


_CASQUETE = ((0.5, 0.866), (0.866, 0.5))


def tubo(p, puntos, radios, mat, lado=(0.0, 0.0, 1.0), segmentos=10, smooth=True, puntas=(True, True), giro=0.0):
    """Tubo liso de sección elíptica por unos puntos. Cada radio es un número o un par (a, b): `a` es el
    semieje hacia `lado` y `b`, el perpendicular. `puntas` redondea el principio y el final; un radio 0 cierra
    en punta. `giro` (grados por metro) retuerce la sección a lo largo del tubo."""
    pts = [Vector(q) for q in puntos]
    rs = [_par(r) for r in radios]
    n = len(pts)
    lado = Vector(lado).normalized()
    tangentes = []
    for i in range(n):
        t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        tangentes.append(t.normalized() if t.length > 1e-9 else Vector((0.0, 1.0, 0.0)))
    # Casquetes: anillos de más antes del principio y después del final.
    estaciones = []
    if puntas[0] and rs[0][0] > 1e-6:
        r = (rs[0][0] + rs[0][1]) / 2
        estaciones.append((pts[0] - tangentes[0] * r, tangentes[0], (0.0, 0.0)))
        for d, k in reversed(_CASQUETE):
            estaciones.append((pts[0] - tangentes[0] * (r * d), tangentes[0], (rs[0][0] * k, rs[0][1] * k)))
    for i in range(n):
        estaciones.append((pts[i], tangentes[i], rs[i]))
    if puntas[1] and rs[-1][0] > 1e-6:
        r = (rs[-1][0] + rs[-1][1]) / 2
        for d, k in _CASQUETE:
            estaciones.append((pts[-1] + tangentes[-1] * (r * d), tangentes[-1], (rs[-1][0] * k, rs[-1][1] * k)))
        estaciones.append((pts[-1] + tangentes[-1] * r, tangentes[-1], (0.0, 0.0)))
    verts, anillos = [], []
    recorrido = 0.0
    previo = None
    for (c, t, (ra, rb)) in estaciones:
        if previo is not None:
            recorrido += (c - previo).length
        previo = c
        s = lado - t * lado.dot(t)
        s = s.normalized() if s.length > 1e-5 else t.orthogonal().normalized()
        b = t.cross(s)
        if giro:
            a = math.radians(giro) * recorrido
            s, b = s * math.cos(a) + b * math.sin(a), b * math.cos(a) - s * math.sin(a)
        if ra <= 1e-6 or rb <= 1e-6:
            anillos.append([len(verts)])
            verts.append(tuple(c))
            continue
        anillo = []
        for k in range(segmentos):
            a = 2 * math.pi * k / segmentos
            anillo.append(len(verts))
            verts.append(tuple(c + s * (ra * math.cos(a)) + b * (rb * math.sin(a))))
        anillos.append(anillo)
    caras = []
    for i in range(len(anillos) - 1):
        r0, r1 = anillos[i], anillos[i + 1]
        if len(r0) == 1 and len(r1) == 1:
            continue
        for k in range(segmentos):
            j = (k + 1) % segmentos
            cara = []
            for v in (r0[k % len(r0)], r0[j % len(r0)], r1[j % len(r1)], r1[k % len(r1)]):
                if v not in cara:
                    cara.append(v)
            if len(cara) >= 3:
                caras.append(cara)
    for anillo in (anillos[0], anillos[-1]):
        if len(anillo) >= 3:
            caras.append(list(anillo))
    p.mesh(verts, caras, mat, smooth=smooth)


def huso(p, a, b, ra, mat, rb=None, lado=(0.0, 0.0, 1.0), pasos=8, segmentos=12, afilado=1.0):
    """Elipsoide con el eje de `a` a `b`: semieje `ra` hacia `lado` y `rb` en la otra dirección.
    `afilado` < 1 lo engorda hacia los extremos (cápsula); > 1 lo afila (huso)."""
    a, b = Vector(a), Vector(b)
    rb = ra if rb is None else rb
    puntos, radios = [], []
    for i in range(pasos + 1):
        ang = math.pi * i / pasos
        puntos.append(a.lerp(b, 0.5 - 0.5 * math.cos(ang)))
        k = math.sin(ang) ** afilado if 0 < i < pasos else 0.0
        radios.append((ra * k, rb * k))
    tubo(p, puntos, radios, mat, lado=lado, segmentos=segmentos, puntas=(False, False))


def bola(p, centro, radios, mat, subdivisions=3):
    """Elipsoide con los ejes del mundo: `radios` es un número o (rx, ry, rz)."""
    rx, ry, rz = radios if isinstance(radios, (tuple, list)) else (radios, radios, radios)
    p.blob(tuple(centro), 1.0, mat, scale=(rx, ry, rz), jitter=0.0, subdivisions=subdivisions)


def fundir(destino, bulto, mat, voxel=0.02, suavizado=4, triangulos=4000, suelo=0.0, hundir=0.012):
    """Funde los volúmenes cerrados de `bulto` (un Piece suelto) en una sola malla: remallado por vóxeles,
    alisado de las juntas, asiento plano en y = `suelo` y reducción a `triangulos`. La añade a `destino` con
    el material `mat` y devuelve un árbol BVH de la superficie (ver `tocar` y `pegar`). El corte del asiento se
    hace `hundir` más arriba y la figura baja otro tanto: lo redondo apoya en una cara plana, sin rendijas."""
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
    d = U(*direccion).normalized()
    hit, normal, _, _ = arbol.ray_cast(U(*origen), d, lejos)
    if hit is None:
        return None
    return de_blender(hit), de_blender(normal)


def pegar(arbol, punto):
    """Punto de la superficie fundida más cercano a `punto`: (punto, normal)."""
    hit, normal, _, _ = arbol.find_nearest(U(*punto))
    return de_blender(hit), de_blender(normal)






def rama(p, puntos, radios, mat, segmentos=6, pasos=3, lado=(0.0, 0.0, 1.0), puntas=(True, True), giro=0.0):
    """Tubo curvo por unos puntos de control (astas, patas, raíces). Devuelve los puntos y radios de la curva."""
    pts, rad = curva(puntos, radios, pasos=pasos)
    tubo(p, pts, rad, mat, lado=lado, segmentos=segmentos, puntas=puntas, giro=giro)
    return pts, rad


def mover(p, dx=0.0, dy=0.0, dz=0.0):
    """Desplaza toda la pieza (para dejar el origen en el centro del apoyo)."""
    bmesh.ops.translate(p.bm, verts=p.bm.verts[:], vec=U(dx, dy, dz))


def caja(p):
    """Caja de la pieza en ejes de Unity: (mínimo, máximo)."""
    cs = [de_blender(v.co) for v in p.bm.verts]
    return (Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs))),
            Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs))))


def dato(pieza, nombre, punto, dz=0.0):
    """Punto de interés para el constructor de Unity (se imprime al exportar)."""
    print(f"[est] {pieza} · {nombre}: ({punto[0]:.2f}, {punto[1]:.2f}, {punto[2] + dz:.2f})")


def medidas():
    """Imprime la caja, los triángulos y los materiales de cada pieza (para el informe y el constructor)."""
    for p in pieces:
        if not p.bm.verts:
            continue
        lo, hi = caja(p)
        por_mat = {}
        for f in p.bm.faces:
            nombre = p.mats[f.material_index]
            por_mat[nombre] = por_mat.get(nombre, 0) + len(f.verts) - 2
        reparto = ", ".join(f"{k} {v}" for k, v in sorted(por_mat.items(), key=lambda kv: -kv[1]))
        print(f"[est] {p.name}: x {lo.x:.2f}…{hi.x:.2f}  y {lo.y:.2f}…{hi.y:.2f}  z {lo.z:.2f}…{hi.z:.2f}  "
              f"({hi.x - lo.x:.2f} × {hi.z - lo.z:.2f} × {hi.y - lo.y:.2f})  {p.triangles()} tri  [{reparto}]")
        if os.environ.get("ESTATUAS_DEPURA"):
            cs = [de_blender(v.co) for v in p.bm.verts]
            for eje in range(3):
                a, b = min(cs, key=lambda c: c[eje]), max(cs, key=lambda c: c[eje])
                print(f"[est]     extremos en {'xyz'[eje]}: ({a.x:.2f}, {a.y:.2f}, {a.z:.2f}) y ({b.x:.2f}, {b.y:.2f}, {b.z:.2f})")


# ---------------------------------------------------------------- la Guardiana


def pezuna(b, talon, hacia, mat, largo=0.21, grosor=0.07):
    """Menudillo y pezuña hendida: dos dedos en punta desde `talon` hacia `hacia`."""
    talon = Vector(talon)
    hacia = Vector(hacia).normalized()
    lateral = Vector((0.0, 1.0, 0.0)).cross(hacia).normalized()
    bola(b, talon - hacia * 0.03 + Vector((0.0, 0.02, 0.0)), grosor * 1.5, mat, subdivisions=1)
    for s in (-1, 1):
        a = talon + lateral * (s * grosor * 0.55) - hacia * 0.02
        c = talon + lateral * (s * grosor * 0.8) + hacia * largo
        huso(b, a, c, grosor, mat, rb=grosor * 1.05, pasos=5, segmentos=8, afilado=0.7)


def cierva_guardiana():
    """Gran cierva blanca tumbada, cabeza hacia −x, vista desde −z: patas delanteras dobladas (la del fondo,
    estirada hacia delante), anca y pata trasera recogidas del lado de la cámara, cuello erguido y cabeza
    inclinada con los ojos cerrados. 3,3 m de largo con el manto; coronilla a 1,85 y orejas a 2,1."""
    g = piece("Cierva_Guardiana")
    W = "CiervaBlanca"

    # --- Masas grandes: se funden aparte con mucho alisado para que hombros, pecho y ancas no dejen juntas.
    n = Piece("_nucleo")
    # Tronco: de la grupa al pecho (a = medio ancho en z, b = medio alto).
    lomo = [((1.50, 0.40, 0.02), (0.10, 0.16)), ((1.33, 0.50, 0.02), (0.31, 0.40)), ((1.05, 0.56, 0.0), (0.41, 0.52)),
            ((0.72, 0.55, 0.0), (0.42, 0.52)), ((0.36, 0.60, 0.0), (0.40, 0.54)), ((0.05, 0.64, 0.0), (0.37, 0.52)),
            ((-0.18, 0.62, 0.0), (0.30, 0.42)), ((-0.28, 0.60, 0.0), (0.16, 0.24))]
    rama(n, [q for q, _ in lomo], [r for _, r in lomo], W, segmentos=20)
    # Pecho y paletillas.
    bola(n, (-0.14, 0.60, -0.02), (0.29, 0.42, 0.35), W)
    bola(n, (0.06, 0.56, -0.31), (0.27, 0.34, 0.15), W)
    bola(n, (0.06, 0.56, 0.31), (0.27, 0.34, 0.15), W)
    # Cuello: grueso en la base, inclinado hacia delante.
    cuello = [((0.14, 0.70, 0.0), (0.33, 0.45)), ((0.07, 1.00, -0.01), (0.285, 0.40)), ((-0.05, 1.28, -0.04), (0.225, 0.31)),
              ((-0.19, 1.52, -0.08), (0.19, 0.26)), ((-0.32, 1.70, -0.11), (0.185, 0.235))]
    pts, rad = rama(n, [q for q, _ in cuello], [r for _, r in cuello], W, segmentos=16)
    # Brazo de la pata delantera del fondo: largo y grueso hacia delante, con el codo marcado.
    rama(n, [(0.0, 0.54, 0.30), (-0.45, 0.58, 0.34), (-0.92, 0.585, 0.35), (-1.24, 0.43, 0.33), (-1.45, 0.28, 0.31)],
         [0.30, 0.28, 0.25, 0.19, 0.15], W, segmentos=12)
    bola(n, (-0.95, 0.66, 0.35), (0.21, 0.18, 0.20), W)
    # Antebrazo de la pata delantera de la cámara.
    rama(n, [(-0.02, 0.32, -0.34), (-0.42, 0.23, -0.44), (-0.78, 0.14, -0.50)], [0.18, 0.15, 0.12], W, segmentos=12)
    # Ancas: la de la cámara, redonda y alta; la del fondo, más plana.
    bola(n, (0.95, 0.43, -0.36), (0.47, 0.40, 0.21), W, subdivisions=3)
    rama(n, [(0.64, 0.30, -0.47), (0.95, 0.20, -0.54), (1.24, 0.13, -0.56)], [0.15, 0.13, 0.11], W, segmentos=10, pasos=2)
    bola(n, (0.97, 0.36, 0.33), (0.42, 0.34, 0.17), W)

    b = Piece("_bulto")
    fundir(b, n, W, voxel=0.02, suavizado=14, triangulos=None, suelo=None)

    # --- Detalle: cabeza, orejas, crin, cañas, pezuñas y rabo.
    # Crin: dientes pequeños por la nuca, de la cruz a la cabeza.
    dientes = 11
    for i in range(dientes):
        t = 0.06 + 0.84 * (i + 0.5) / dientes
        k = min(int(t * (len(pts) - 1)), len(pts) - 2)
        e = t * (len(pts) - 1) - k
        c = pts[k].lerp(pts[k + 1], e)
        tan = (pts[k + 1] - pts[k]).normalized()
        atras = Vector((0.0, 0.0, 1.0)).cross(tan).normalized()
        if atras.x < 0:
            atras = -atras
        rb = rad[k][1] + (rad[k + 1][1] - rad[k][1]) * e
        base = c + atras * (rb - 0.04)
        huso(b, base - tan * 0.015, base + atras * 0.105 + tan * 0.045, 0.05, W, rb=0.042, pasos=4, segmentos=6, afilado=0.7)

    # Cabeza: cuña honda, inclinada hacia abajo y vuelta hacia la cámara.
    cab = Marco((-0.46, 1.61, -0.13), rumbo(52, -44))
    perfil = [((-0.11, 0.0), (0.13, 0.13)), ((-0.035, 0.01), (0.24, 0.215)), ((0.065, 0.01), (0.27, 0.245)),
              ((0.165, -0.005), (0.235, 0.225)), ((0.26, -0.03), (0.185, 0.195)), ((0.34, -0.05), (0.145, 0.168)),
              ((0.405, -0.062), (0.13, 0.15)), ((0.445, -0.068), (0.118, 0.132))]
    rama(b, [cab.p(f, u) for (f, u), _ in perfil], [r for _, r in perfil], W, lado=cab.l, segmentos=16)
    for s in (-1, 1):
        # Ángulo de la quijada y arco de la ceja.
        huso(b, cab.p(-0.05, -0.14, s * 0.10), cab.p(0.20, -0.17, s * 0.06), 0.10, W, rb=0.09, lado=cab.l, pasos=5, segmentos=8)
        huso(b, cab.p(0.02, 0.165, s * 0.17), cab.p(0.22, 0.11, s * 0.13), 0.06, W, rb=0.06, lado=cab.l, pasos=5, segmentos=8)
    # Orejas: la de la cámara, levantada; la del fondo, tendida hacia delante.
    orejas = [(1, Vector((0.66, 0.64, -0.38)), 0.46, 0.135), (-1, Vector((-0.94, 0.10, 0.22)), 0.44, 0.115)]
    forros = []
    for s, hacia, largo, medio in orejas:
        raiz = cab.p(-0.12, 0.15, s * 0.225)
        hacia = hacia.normalized()
        # La cara interior mira adelante y a la cámara.
        cara = cab.f * 0.5 + Vector((0.0, 0.0, -1.0))
        cara = (cara - hacia * cara.dot(hacia)).normalized()
        ancho = cara.cross(hacia).normalized()
        ejes = [0.0, 0.16, 0.42, 0.70, 0.90, 1.0]
        anchos = [0.5, 0.78, 1.0, 0.8, 0.38, 0.0]
        tubo(b, [raiz + hacia * (largo * t) - cara * (0.025 * math.sin(math.pi * t)) for t in ejes],
             [(medio * w, 0.034 if w > 0 else 0.0) for w in anchos], W, lado=ancho, segmentos=10, puntas=(True, False))
        forros.append((raiz, hacia, cara, ancho, largo, medio))

    # Pata delantera del fondo: rodilla en la punta y caña doblada debajo, con la pezuña junto a la otra rodilla.
    bola(b, (-1.47, 0.23, 0.31), (0.155, 0.165, 0.155), W)
    rama(b, [(-1.46, 0.15, 0.27), (-1.22, 0.105, 0.17), (-0.99, 0.095, 0.10)], [0.12, 0.098, 0.092], W, segmentos=10, pasos=2)
    pezuna(b, (-0.99, 0.085, 0.10), Vector((1.0, 0.0, -0.3)), W)
    # Pata delantera de la cámara: rodilla y caña recogida por fuera.
    bola(b, (-0.79, 0.135, -0.50), 0.13, W)
    rama(b, [(-0.80, 0.10, -0.55), (-0.62, 0.09, -0.60), (-0.46, 0.085, -0.60)], [0.095, 0.085, 0.08], W, segmentos=10, pasos=2)
    pezuna(b, (-0.46, 0.075, -0.60), Vector((1.0, 0.0, 0.12)), W, largo=0.19)
    # Pata trasera de la cámara: corvejón atrás y caña larga hacia delante, por fuera de la otra pezuña.
    rama(b, [(1.26, 0.115, -0.57), (0.85, 0.09, -0.67), (0.42, 0.085, -0.74), (0.13, 0.08, -0.76)],
         [0.105, 0.085, 0.078, 0.076], W, segmentos=10)
    pezuna(b, (0.13, 0.075, -0.76), Vector((-1.0, 0.0, 0.0)), W)
    # Caña de la pata trasera del fondo.
    rama(b, [(1.17, 0.10, 0.50), (0.75, 0.085, 0.56), (0.35, 0.08, 0.56)], [0.10, 0.08, 0.075], W, segmentos=8, pasos=2)
    pezuna(b, (0.35, 0.07, 0.56), Vector((-1.0, 0.0, 0.0)), W)
    # Rabo.
    huso(b, (1.42, 0.66, -0.03), (1.58, 0.27, -0.06), 0.09, W, rb=0.08, pasos=6, segmentos=8, afilado=0.8)

    arbol = fundir(g, b, W, voxel=0.02, suavizado=4, triangulos=5800)

    # Forro rosa de las orejas, pegado a su cara interior.
    for raiz, hacia, cara, ancho, largo, medio in forros:
        eje, radios = [], []
        for t, w in ((0.14, 0.3), (0.3, 0.62), (0.5, 0.74), (0.7, 0.56), (0.86, 0.24)):
            hit = tocar(arbol, raiz + hacia * (largo * t) + cara * 0.4, -cara)
            if hit:
                eje.append(hit[0] - cara * 0.004)
                radios.append((medio * w, 0.014))
        if len(eje) >= 3:
            tubo(g, eje, radios, "CiervaRosa", lado=ancho, segmentos=8)

    # Párpados cerrados: un arco oscuro a cada lado, pegado a la superficie.
    for s in (-1, 1):
        arco = []
        for i in range(7):
            t = i / 6
            fuera = cab.p(0.09 + 0.16 * t, 0.07 - 0.045 * math.sin(math.pi * t), s * 0.5)
            hit = tocar(arbol, fuera, -cab.l * s)
            if hit:
                arco.append(hit[0] + hit[1] * 0.003)
        if len(arco) >= 3:
            tubo(g, arco, [0.012, 0.017, 0.019, 0.019, 0.019, 0.017, 0.012][:len(arco)], "TrazoOscuro", segmentos=6)
    # Hocico: almohadilla oscura en la punta.
    punta = pegar(arbol, cab.p(0.75, -0.075))[0]
    huso(g, punta - cab.f * 0.06 - cab.u * 0.012, punta + cab.f * 0.014 - cab.u * 0.012, 0.066, "TrazoOscuro", rb=0.052, lado=cab.l,
         pasos=4, segmentos=8)

    # Pezuñas rosadas de las tres patas que se ven: fundas sobre los dedos ya fundidos.
    for talon, hacia, largo in (((-0.99, 0.085, 0.10), (1.0, 0.0, -0.3), 0.21), ((-0.46, 0.075, -0.60), (1.0, 0.0, 0.12), 0.19),
                                ((0.13, 0.075, -0.76), (-1.0, 0.0, 0.0), 0.21)):
        talon, hacia = Vector(talon), Vector(hacia).normalized()
        lateral = Vector((0.0, 1.0, 0.0)).cross(hacia).normalized()
        for s in (-1, 1):
            huso(g, talon + lateral * (s * 0.045) + hacia * 0.05, talon + lateral * (s * 0.057) + hacia * (largo + 0.006), 0.068,
                 "CiervaRosa", rb=0.072, pasos=4, segmentos=6, afilado=0.7)

    guirnalda(g, arbol)
    # Datos para el constructor (ya con el desplazamiento de `cierva`).
    arriba, abajo = Vector((0.0, 3.0, 0.0)), Vector((0.0, -1.0, 0.0))
    for nombre, x, z in (("lomo", 0.80, 0.0), ("cruz", 0.40, 0.0), ("grupa", 1.30, 0.0)):
        dato(g.name, nombre + " (sin el manto)", tocar(arbol, Vector((x, 0.0, z)) + arriba, abajo)[0], DZ_CIERVA)
    coronilla = cab.p(-0.02, 0.0, 0.0)
    dato(g.name, "coronilla", tocar(arbol, Vector((coronilla.x, 3.0, coronilla.z)), abajo)[0], DZ_CIERVA)
    dato(g.name, "hocico", punta, DZ_CIERVA)
    dato(g.name, "centro de la cabeza", cab.o, DZ_CIERVA)
    return g, cab


# Pétalos de la guirnalda: el de fuera, redondeado (ocho triángulos), y la mancha clara del centro (seis).
PETALO8 = [(0.0, 0.0), (0.22, 0.14), (0.33, 0.45), (0.25, 0.80), (0.0, 1.0), (-0.25, 0.80), (-0.33, 0.45), (-0.22, 0.14)]
PETALO6 = [(0.0, 0.06), (0.25, 0.3), (0.25, 0.7), (0.0, 0.94), (-0.25, 0.7), (-0.25, 0.3)]


def petalo(p, at, mira, tip, size, borde, centro, luz, normal_up=0.45):
    """Pétalo de dos tonos como los de la pintura: borde rosa o coral y centro claro, un poco por encima."""
    leaf(p, at, mira, tip, size, borde, outline=PETALO8, normal_center=luz, normal_up=normal_up)
    if centro:
        leaf(p, Vector(at) + Vector(mira).normalized() * 0.006, mira, tip, size * 0.8, centro, outline=PETALO6, normal_center=luz,
             normal_up=normal_up)


def guirnalda(g, arbol):
    """Manto de pétalos rosas y coral de centro claro sobre el lomo, de la cruz a la grupa; cae un poco por
    los costados y remata en un penacho de pétalos de pie en la cruz."""
    eje = Vector((0.0, 0.50, 0.0))
    puestos = 0
    filas = 13
    for fila in range(filas):
        # Ángulo alrededor del lomo: 0 arriba, positivo hacia la cámara (−z).
        phi = math.radians(-52.0 + 108.0 * fila / (filas - 1))
        borde = abs(fila - 5.8) / 6.2  # 0 en el espinazo, 1 en los flecos
        columnas = 19
        for col in range(columnas):
            s = (col + (0.5 if fila % 2 else 0.0)) / (columnas - 1)
            if s > 1.0:
                continue
            # A lo largo: de la cruz a la grupa; al final los rayos se abren para envolver la grupa.
            psi = math.radians(max(0.0, (s - 0.80) / 0.20) * 80.0)
            x = 0.30 + 1.05 * min(s, 0.80) / 0.80
            radial = Vector((math.sin(psi), math.cos(psi) * math.cos(phi), -math.cos(psi) * math.sin(phi)))
            centro = Vector((x, eje.y, eje.z))
            hit = tocar(arbol, centro + radial * 1.6, -radial)
            if not hit:
                continue
            punto, normal = hit
            # Sin pétalos sobre el cuello; el borde de abajo arranca alto en la cruz y baja hacia la grupa.
            limite = 0.96 - 0.30 * min(max((punto.x - 0.3) / 0.9, 0.0), 1.0) - 0.55 * max(0.0, punto.x - 1.25)
            if punto.y < limite + 0.13 * rand(fila, col) or punto.x < 0.26 + 0.6 * max(0.0, punto.y - 1.10):
                continue
            # La punta cae por el costado y hacia atrás.
            lado_caida = Vector((0.0, -math.sin(abs(phi)), -math.cos(phi) * (1 if phi > 0 else -1)))
            caida = lado_caida * (0.3 + borde) + Vector((0.7, -0.25, 0.0))
            tip = caida - normal * caida.dot(normal)
            if tip.length < 1e-4:
                continue
            tip.normalize()
            giro = math.radians((rand(fila * 7 + 1, col) - 0.5) * 36.0)
            tip = tip * math.cos(giro) + normal.cross(tip) * math.sin(giro)
            alza = math.radians(12.0 + 20.0 * rand(fila * 5 + 2, col))
            mira = (normal * math.cos(alza) - tip * math.sin(alza)).normalized()
            size = 0.20 + 0.045 * rand(fila * 3 + 4, col)
            fuera = "FlorCoral" if rand(fila * 11 + 5, col) < 0.5 + 0.2 * borde else "FlorRosa"
            dentro = "FlorCrema" if rand(fila * 13 + 6, col) < 0.85 - 0.25 * borde else None
            petalo(g, punto + normal * 0.03 + tip * (size * 0.22), mira, tip, size, fuera, dentro, tuple(centro))
            puestos += 1
    # Penacho de la cruz: cuatro pétalos medio de pie, en abanico, donde el manto toca el cuello.
    for k in range(4):
        hit = tocar(arbol, Vector((0.33 + 0.035 * k, 2.0, -0.09 + 0.06 * k)), Vector((0.0, -1.0, 0.0)))
        if not hit:
            continue
        tip = Vector((-0.25 + 0.17 * k, 1.0, -0.25 + 0.12 * k)).normalized()
        petalo(g, hit[0] + tip * 0.06, Vector((-0.45, 0.25, -0.86)), tip, 0.18, ("FlorRosa", "FlorCoral")[k % 2], "FlorCrema",
               (0.4, 0.7, 0.0))
        puestos += 1
    print(f"[est] guirnalda: {puestos} pétalos")


def cierva_astas(cab):
    """Astas de luz de la Guardiana: un candelabro ancho, más tendido hacia el lomo, hasta 2,75 m."""
    p = piece("Cierva_Astas")
    A = "AstaLuz"
    lejos = cab.p(-0.13, 0.19, -0.10)   # asta derecha de la cierva (la del fondo; a la izquierda en pantalla)
    cerca = cab.p(-0.13, 0.19, 0.10)    # asta izquierda (la de la cámara; se tiende sobre el cuello)
    D = Vector
    # Asta del fondo: tronco hacia delante y arriba, con tres puntas en tridente.
    rama(p, [lejos - D((0.0, 0.07, 0.0)), lejos + D((-0.07, 0.12, 0.02)), (-0.82, 2.12, -0.09), (-0.96, 2.24, -0.07), (-1.03, 2.40, -0.06)],
         [0.078, 0.069, 0.06, 0.05, 0.042], A, segmentos=8, pasos=2)
    rama(p, [(-0.76, 2.07, -0.10), (-0.80, 2.28, -0.08), (-0.79, 2.50, -0.07), (-0.81, 2.67, -0.07)], [0.055, 0.05, 0.045, 0.041], A,
         puntas=(False, True))
    rama(p, [lejos + D((-0.04, 0.06, 0.01)), (-0.60, 2.18, -0.10), (-0.55, 2.44, -0.10), (-0.52, 2.69, -0.11)],
         [0.06, 0.053, 0.046, 0.041], A, puntas=(False, True))
    # Asta de la cámara: sube y se tiende hacia atrás sobre el cuello, con puntas hacia arriba y un garfio al final.
    rama(p, [cerca - D((0.0, 0.07, 0.0)), cerca + D((0.02, 0.14, 0.01)), (-0.36, 2.24, -0.24), (-0.20, 2.36, -0.22), (0.02, 2.42, -0.20),
             (0.26, 2.42, -0.19), (0.48, 2.40, -0.18), (0.62, 2.47, -0.17), (0.69, 2.62, -0.17)],
         [0.078, 0.069, 0.063, 0.058, 0.054, 0.05, 0.046, 0.043, 0.041], A, segmentos=8, pasos=2)
    rama(p, [(-0.31, 2.28, -0.23), (-0.23, 2.48, -0.22), (-0.17, 2.69, -0.21)], [0.054, 0.047, 0.041], A, puntas=(False, True))
    rama(p, [(0.06, 2.42, -0.20), (0.19, 2.58, -0.19), (0.29, 2.74, -0.18)], [0.054, 0.047, 0.041], A, puntas=(False, True))
    rama(p, [(0.40, 2.41, -0.18), (0.50, 2.32, -0.18), (0.58, 2.31, -0.18)], [0.046, 0.041, 0.038], A, pasos=2, puntas=(False, True))
    return p


# El cuerpo se modela con el espinazo en z = 0 y las patas hacia la cámara; al final se corre para dejar el
# origen en el centro del apoyo.
DZ_CIERVA = 0.12


def cierva():
    g, cab = cierva_guardiana()
    astas = cierva_astas(cab)
    dato(astas.name, "nacimiento del asta del fondo", cab.p(-0.13, 0.19, -0.10), DZ_CIERVA)
    dato(astas.name, "nacimiento del asta de la cámara", cab.p(-0.13, 0.19, 0.10), DZ_CIERVA)
    for p in (g, astas):
        mover(p, dz=DZ_CIERVA)


# ---------------------------------------------------------------- la cervatilla de la fuente


def ojo(p, arbol, marco, f, u, lado, largo, alto, mat="TrazoOscuro", inclinacion=0.0, grosor=0.012):
    """Ojo almendrado pegado a la superficie de la cabeza, en el costado `lado` (+1 izquierdo, −1 derecho).
    Devuelve (punto, normal, eje) o None."""
    hit = tocar(arbol, marco.p(f, u, lado * 0.6), -marco.l * lado)
    if not hit:
        return None
    punto, normal = hit
    a = math.radians(inclinacion)
    eje = marco.f * math.cos(a) + marco.u * math.sin(a)
    eje = (eje - normal * eje.dot(normal)).normalized()
    alto_dir = normal.cross(eje).normalized()
    huso(p, punto - eje * (largo / 2) + normal * 0.002, punto + eje * (largo / 2) + normal * 0.002, alto / 2, mat, rb=grosor,
         lado=alto_dir, pasos=5, segmentos=8)
    return punto, normal, eje


def mota(p, punto, normal, radio, mat="CristalLuz", alto=0.006):
    """Mota de luz: botón hexagonal bajo, pegado a la superficie."""
    t1 = normal.orthogonal().normalized()
    t2 = normal.cross(t1)
    puntos = [tuple(punto + normal * alto)]
    for i in range(6):
        a = math.pi * i / 3
        puntos.append(tuple(punto + (t1 * math.cos(a) + t2 * math.sin(a)) * radio - normal * 0.005))
    p.hull(puntos, mat)


def cervatilla():
    """Cervatilla de luz dorada, de pie y de perfil, mirando a +x (su costado derecho da a la cámara):
    cabeza redonda de cría, orejas grandes, cuello erguido, patas largas y finas y rabo corto levantado."""
    c = piece("Cervatilla")
    E = "EspirituDorado"

    # --- Masas grandes (a = medio ancho en z, b = medio alto).
    n = Piece("_nucleo")
    lomo = [((-0.36, 0.90, 0.0), (0.08, 0.10)), ((-0.28, 0.90, 0.0), (0.135, 0.165)), ((-0.12, 0.875, 0.0), (0.15, 0.19)),
            ((0.08, 0.84, 0.0), (0.15, 0.20)), ((0.28, 0.84, 0.0), (0.145, 0.20)), ((0.38, 0.86, 0.0), (0.12, 0.165)),
            ((0.44, 0.87, 0.0), (0.06, 0.09))]
    rama(n, [q for q, _ in lomo], [r for _, r in lomo], E, segmentos=16)
    for s in (-1, 1):
        bola(n, (-0.24, 0.84, s * 0.075), (0.17, 0.19, 0.09), E)
        bola(n, (0.29, 0.82, s * 0.08), (0.09, 0.14, 0.05), E)
    # Cuello erguido, algo adelantado.
    rama(n, [(0.33, 0.90, 0.0), (0.41, 1.04, 0.0), (0.47, 1.16, 0.0), (0.51, 1.25, 0.0)],
         [(0.13, 0.19), (0.105, 0.14), (0.095, 0.115), (0.095, 0.105)], E, segmentos=12)
    # Muslos (el de la cámara, hacia atrás; el del fondo, adelantado) y brazos.
    rama(n, [(-0.25, 0.80, -0.09), (-0.29, 0.62, -0.095), (-0.36, 0.43, -0.09)], [(0.07, 0.12), (0.058, 0.085), (0.042, 0.052)], E,
         segmentos=10)
    rama(n, [(-0.22, 0.80, 0.09), (-0.19, 0.60, 0.095), (-0.135, 0.42, 0.09)], [(0.07, 0.115), (0.058, 0.08), (0.042, 0.052)], E,
         segmentos=10)
    rama(n, [(0.27, 0.78, -0.085), (0.255, 0.62, -0.085), (0.247, 0.45, -0.085)], [(0.055, 0.075), (0.046, 0.056), (0.04, 0.044)], E,
         segmentos=10)
    rama(n, [(0.36, 0.78, 0.085), (0.355, 0.62, 0.085), (0.355, 0.45, 0.085)], [(0.055, 0.075), (0.046, 0.056), (0.04, 0.044)], E,
         segmentos=10)
    b = Piece("_bulto")
    fundir(b, n, E, voxel=0.012, suavizado=12, triangulos=None, suelo=None)

    # --- Detalle: cabeza, orejas, cañas, cascos y rabo.
    cab = Marco((0.555, 1.322, -0.012), rumbo(-78, -12))
    perfil = [((-0.15, 0.0), (0.08, 0.08)), ((-0.08, 0.005), (0.144, 0.147)), ((0.0, 0.007), (0.168, 0.172)),
              ((0.08, 0.0), (0.154, 0.158)), ((0.135, -0.023), (0.12, 0.124)), ((0.178, -0.046), (0.092, 0.094)),
              ((0.205, -0.057), (0.076, 0.078))]
    rama(b, [cab.p(f, u) for (f, u), _ in perfil], [r for _, r in perfil], E, lado=cab.l, segmentos=14)
    # Orejas grandes: la derecha (cámara) tendida hacia atrás y afuera; la izquierda, de pie.
    for s, hacia, largo, medio in ((-1, Vector((-0.55, 0.74, -0.38)), 0.34, 0.095), (1, Vector((-0.10, 0.90, 0.42)), 0.31, 0.082)):
        raiz = cab.p(-0.085, 0.12, s * 0.098)
        hacia = hacia.normalized()
        cara = Vector((0.75, 0.0, -0.66)) if s < 0 else Vector((0.45, 0.0, -0.9))
        cara = (cara - hacia * cara.dot(hacia)).normalized()
        ancho = cara.cross(hacia).normalized()
        ejes = [0.0, 0.18, 0.45, 0.72, 0.92, 1.0]
        anchos = [0.45, 0.8, 1.0, 0.78, 0.36, 0.0]
        tubo(b, [raiz + hacia * (largo * t) - cara * (0.018 * math.sin(math.pi * t)) for t in ejes],
             [(medio * w, 0.024 if w > 0 else 0.0) for w in anchos], E, lado=ancho, segmentos=10, puntas=(True, False))
    # Cañas y cascos: rodilla o corvejón, caña fina, menudillo y casco en punta.
    patas = [((0.247, 0.47, -0.085), (0.245, 0.36, -0.085), (0.245, 0.22, -0.085), (0.25, 0.085, -0.085)),
             ((0.355, 0.47, 0.085), (0.36, 0.36, 0.085), (0.37, 0.22, 0.085), (0.38, 0.085, 0.085)),
             ((-0.355, 0.45, -0.09), (-0.375, 0.39, -0.09), (-0.38, 0.22, -0.09), (-0.385, 0.085, -0.09)),
             ((-0.14, 0.44, 0.09), (-0.125, 0.385, 0.09), (-0.09, 0.22, 0.09), (-0.06, 0.085, 0.09))]
    for arriba, rodilla, cana, menudillo in patas:
        rama(b, [arriba, rodilla, cana, menudillo], [0.041, 0.044, 0.031, 0.037], E, segmentos=8, pasos=3)
        m = Vector(menudillo)
        huso(b, m + Vector((-0.012, 0.0, 0.0)), m + Vector((0.032, -0.10, 0.0)), 0.036, E, rb=0.04, pasos=5, segmentos=8, afilado=0.6)
    # Rabo corto levantado.
    huso(b, (-0.33, 0.97, 0.0), (-0.41, 1.16, 0.0), 0.05, E, rb=0.045, pasos=6, segmentos=8, afilado=0.8)

    arbol = fundir(c, b, E, voxel=0.012, suavizado=3, triangulos=4000)

    # Ojos oscuros con un brillo, y la punta del hocico clara.
    for s in (-1, 1):
        hecho = ojo(c, arbol, cab, 0.085, 0.035, s, 0.08, 0.075, grosor=0.016)
        if hecho:
            punto, normal, eje = hecho
            brillo = punto + eje * 0.012 + cab.u * 0.014 + normal * 0.013
            c.hull([tuple(brillo + d * 0.013) for d in (cab.f, -cab.f, cab.u, -cab.u, normal, -normal)], "CristalLuz")
    punta = pegar(arbol, cab.p(0.45, -0.062))[0]
    huso(c, punta - cab.f * 0.03, punta + cab.f * 0.012, 0.03, "CristalLuz", rb=0.026, lado=cab.l, pasos=4, segmentos=8)

    # Motas de luz por el lomo y los costados, en hileras.
    puestas = 0
    for fila, grados in enumerate((0.0, 22.0, -22.0, 43.0, -43.0, 63.0, -63.0)):
        phi = math.radians(grados)
        radial = Vector((0.0, math.cos(phi), -math.sin(phi)))
        for k in range(10):
            x = -0.33 + 0.072 * k + 0.036 * (fila % 2) + 0.03 * (rand(fila, k) - 0.5)
            if x > 0.30 - 0.003 * abs(grados) or rand(fila * 3 + 1, k) < 0.15:
                continue
            hit = tocar(arbol, Vector((x, 0.86, 0.0)) + radial * 0.6, -radial)
            if not hit or hit[0].y < 0.82:
                continue
            mota(c, hit[0], hit[1], 0.026 + 0.016 * rand(fila * 5 + 2, k))
            puestas += 1
    print(f"[est] cervatilla: {puestas} motas")
    dato(c.name, "coronilla", tocar(arbol, Vector((cab.o.x, 3.0, cab.o.z)), Vector((0.0, -1.0, 0.0)))[0])
    dato(c.name, "lomo", tocar(arbol, Vector((0.0, 3.0, 0.0)), Vector((0.0, -1.0, 0.0)))[0])
    dato(c.name, "centro de la cabeza", cab.o)
    return c


# ---------------------------------------------------------------- las dos estatuas de piedra


def falda(p, anillos, mat, segmentos=48):
    """Sólido de anillos horizontales con pliegues (túnicas, capas). Cada anillo es
    (y, cx, cz, a, b, pliegue, n, fase): semiejes `a` (x) y `b` (z); `pliegue` es la hondura relativa de los
    `n` pliegues, de valle marcado y lomo redondo."""
    verts, filas = [], []
    for (y, cx, cz, a, b, pliegue, n, fase) in anillos:
        fila = []
        for k in range(segmentos):
            t = 2 * math.pi * k / segmentos
            onda = 1.0 + pliegue * (2.0 * abs(math.sin(0.5 * n * t + fase)) - 1.0) if pliegue else 1.0
            fila.append(len(verts))
            verts.append((cx + a * onda * math.cos(t), y, cz + b * onda * math.sin(t)))
        filas.append(fila)
    caras = []
    for i in range(len(filas) - 1):
        for k in range(segmentos):
            j = (k + 1) % segmentos
            caras.append([filas[i][k], filas[i][j], filas[i + 1][j], filas[i + 1][k]])
    caras.append(list(filas[0]))
    caras.append(list(filas[-1]))
    p.mesh(verts, caras, mat, smooth=True)


def flor(p, centro, normal, radio, mat, boton="FlorAmarilla", petalos=6, copa=0.4, giro=0.0, luz=None):
    """Flor abierta: corona de pétalos planos y un botón en el centro."""
    centro = Vector(centro)
    normal = Vector(normal).normalized()
    t1 = normal.orthogonal().normalized()
    t2 = normal.cross(t1)
    for i in range(petalos):
        a = giro + 2 * math.pi * i / petalos
        d = t1 * math.cos(a) + t2 * math.sin(a)
        tip = (d + normal * copa).normalized()
        mira = (normal - d * copa).normalized()
        leaf(p, centro + tip * (radio * 0.45), mira, tip, radio, mat, outline=PETALO6, normal_center=luz, normal_up=0.3)
    aro = [tuple(centro + (t1 * math.cos(math.pi * i / 3) + t2 * math.sin(math.pi * i / 3)) * (radio * 0.24) + normal * (radio * 0.1))
           for i in range(6)]
    p.hull(aro + [tuple(centro + normal * (radio * 0.3)), tuple(centro)], boton)


def oreja(b, raiz, hacia, cara, largo, medio, mat, grosor=0.02, borde=0.0):
    """Oreja en hoja desde `raiz` hacia `hacia`; `cara` es hacia dónde mira su interior. Con `borde`, lleva un
    reborde grueso a cada lado y queda acanalada por dentro."""
    raiz = Vector(raiz)
    hacia = Vector(hacia).normalized()
    cara = Vector(cara)
    cara = (cara - hacia * cara.dot(hacia)).normalized()
    ancho = cara.cross(hacia).normalized()
    ejes = [0.0, 0.16, 0.42, 0.70, 0.90, 1.0]
    anchos = [0.5, 0.8, 1.0, 0.8, 0.38, 0.0]
    centro = [raiz + hacia * (largo * t) - cara * (0.02 * math.sin(math.pi * t)) for t in ejes]
    tubo(b, centro, [(medio * w, grosor if w > 0 else 0.0) for w in anchos], mat, lado=ancho, segmentos=10, puntas=(True, False))
    if borde:
        for s in (-1, 1):
            canto = [c + ancho * (s * medio * w * 0.86) + cara * (borde * 0.6) for c, w in zip(centro, anchos)]
            tubo(b, canto, [borde * (0.9 if 0 < i < 5 else 0.6) for i in range(6)], mat, segmentos=6)
    return cara, ancho


def cuello_cruzado(b, hombro_y, pecho_y, cruce_y, mat, ancho=0.075, pecho_z=-0.09, cruce_z=-0.12, hombro_z=0.0):
    """Solapas cruzadas de la túnica: dos bandas en uve del cuello a la cintura."""
    for s in (-1, 1):
        rama(b, [(s * ancho, hombro_y, hombro_z), (s * ancho * 0.72, pecho_y, pecho_z), (-s * 0.02, cruce_y, cruce_z)],
             [(0.034, 0.022), (0.034, 0.022), (0.03, 0.02)], mat, lado=(1.0, 0.0, 0.0), segmentos=8, pasos=3)


def estatua_cierva():
    """Dama cierva sentada, de piedra crema, con túnica cruzada, mangas de campana, astas pequeñas y un ramo de
    flores en el regazo. Frente a −z; cabeza a 1,35 m y astas hasta 1,72. Cabe en el pedestal de radio 0,48.
    En la pintura mira al este-sureste: conviene girarla unos −65° en Unity."""
    e = piece("Estatua_Cierva")
    P = "EstatuaCrema"
    b = Piece("_bulto")

    # Túnica: cae de la cintura a la base en cono, con la cola hacia atrás; delante asoman el regazo y las piernas.
    falda(b, [(0.00, 0.0, 0.09, 0.36, 0.36, 0.07, 11, 0.3), (0.05, 0.0, 0.09, 0.345, 0.345, 0.07, 11, 0.3),
              (0.25, 0.0, 0.11, 0.27, 0.285, 0.055, 11, 0.3), (0.45, 0.0, 0.14, 0.21, 0.21, 0.035, 11, 0.3),
              (0.60, 0.0, 0.15, 0.165, 0.14, 0.015, 11, 0.3), (0.68, 0.0, 0.14, 0.15, 0.12, 0.0, 11, 0.3)], P)
    # Regazo largo y rodillas.
    rama(b, [(0.0, 0.50, 0.10), (0.0, 0.51, -0.10), (0.0, 0.515, -0.30)], [(0.10, 0.185), (0.10, 0.19), (0.095, 0.185)], P,
         lado=(0.0, 1.0, 0.0), segmentos=14)
    for s in (-1, 1):
        bola(b, (s * 0.092, 0.50, -0.32), 0.098, P)
    # Piernas: la túnica cuelga de las rodillas en pliegues rectos; asoman los pies.
    falda(b, [(0.00, 0.0, -0.335, 0.205, 0.10, 0.10, 5, 0.9), (0.25, 0.0, -0.33, 0.19, 0.095, 0.08, 5, 0.9),
              (0.45, 0.0, -0.32, 0.18, 0.09, 0.04, 5, 0.9), (0.53, 0.0, -0.30, 0.16, 0.08, 0.0, 5, 0.9)], P, segmentos=40)
    for s in (-1, 1):
        bola(b, (s * 0.078, 0.04, -0.405), (0.056, 0.048, 0.068), P)
    # Torso, hombros y pecho.
    rama(b, [(0.0, 0.64, 0.14), (0.0, 0.80, 0.125), (0.0, 0.93, 0.11), (0.0, 1.02, 0.11)],
         [(0.15, 0.115), (0.155, 0.115), (0.165, 0.115), (0.13, 0.085)], P, lado=(1.0, 0.0, 0.0), segmentos=14)
    for s in (-1, 1):
        bola(b, (s * 0.175, 0.985, 0.11), 0.085, P)
    bola(b, (0.0, 0.90, 0.035), (0.12, 0.09, 0.07), P)
    # Faja y solapas cruzadas.
    falda(b, [(0.615, 0.0, 0.14, 0.172, 0.142, 0.0, 1, 0.0), (0.70, 0.0, 0.135, 0.17, 0.136, 0.0, 1, 0.0)], P, segmentos=24)
    cuello_cruzado(b, 1.03, 0.92, 0.71, P, pecho_z=-0.04, cruce_z=-0.018, hombro_z=0.02)
    # Cuello.
    rama(b, [(0.0, 0.98, 0.11), (0.0, 1.08, 0.095), (0.0, 1.17, 0.08)], [0.066, 0.058, 0.062], P, segmentos=10)

    # Cabeza de cierva: algo vuelta a su derecha y hacia abajo, hocico largo, orejas grandes tendidas.
    cab = Marco((0.0, 1.215, 0.05), rumbo(15, -8))
    perfil = [((-0.098, 0.0), (0.063, 0.069)), ((-0.046, 0.006), (0.109, 0.115)), ((0.023, 0.0115), (0.121, 0.129)),
              ((0.092, 0.0), (0.104, 0.11)), ((0.155, -0.023), (0.074, 0.08)), ((0.207, -0.038), (0.058, 0.062)),
              ((0.242, -0.046), (0.048, 0.05))]
    rama(b, [cab.p(f, u) for (f, u), _ in perfil], [r for _, r in perfil], P, lado=cab.l, segmentos=14)
    for s in (-1, 1):
        huso(b, cab.p(0.0, 0.086, s * 0.08), cab.p(0.115, 0.058, s * 0.063), 0.034, P, rb=0.034, lado=cab.l, pasos=4, segmentos=8)
        oreja(b, cab.p(-0.058, 0.078, s * 0.10), cab.l * (s * 0.78) + cab.u * 0.16 - cab.f * 0.6, cab.l * (s * 0.5) + cab.f * 0.8 - cab.u * 0.15,
              0.28, 0.08, P, grosor=0.021)
    # Brazos: manga de campana del hombro al codo, abierta abajo, y antebrazo fino hacia el ramo.
    for s in (-1, 1):
        rama(b, [(s * 0.175, 0.99, 0.11), (s * 0.21, 0.85, 0.105), (s * 0.225, 0.70, 0.07), (s * 0.22, 0.61, 0.03)],
             [0.068, 0.076, (0.082, 0.098), (0.08, 0.108)], P, lado=(1.0, 0.0, 0.0), segmentos=12, puntas=(True, False))
        rama(b, [(s * 0.215, 0.69, 0.05), (s * 0.155, 0.655, -0.12), (s * 0.085, 0.645, -0.24)], [0.046, 0.041, 0.037], P, segmentos=8)
        bola(b, (s * 0.07, 0.645, -0.265), (0.042, 0.04, 0.046), P)

    arbol = fundir(e, b, P, voxel=0.012, suavizado=3, triangulos=4200)

    # Ojos rasgados y hocico.
    for s in (-1, 1):
        ojo(e, arbol, cab, 0.083, 0.035, s, 0.085, 0.045, inclinacion=18.0, grosor=0.015)
    punta = pegar(arbol, cab.p(0.46, -0.046))[0]
    huso(e, punta - cab.f * 0.025, punta + cab.f * 0.009, 0.026, "TrazoOscuro", rb=0.018, lado=cab.l, pasos=4, segmentos=8)
    # Astas pequeñas, de piedra: tronco abierto hacia fuera y tres puntas cortas.
    for s in (-1, 1):
        base = cab.p(-0.035, 0.115, s * 0.052)
        D = lambda f, u, l: base + cab.f * f + cab.u * u + cab.l * (l * s)  # noqa: E731
        rama(e, [D(0.0, -0.03, 0.0), D(-0.015, 0.09, 0.045), D(-0.04, 0.21, 0.11), D(-0.05, 0.33, 0.145)], [0.04, 0.036, 0.031, 0.025], P,
             segmentos=6, pasos=2)
        rama(e, [D(-0.012, 0.08, 0.037), D(0.06, 0.155, 0.055), D(0.095, 0.255, 0.06)], [0.031, 0.027, 0.022], P, segmentos=5, pasos=2,
             puntas=(False, True))
        rama(e, [D(-0.035, 0.19, 0.095), D(-0.11, 0.245, 0.145), D(-0.14, 0.32, 0.165)], [0.03, 0.026, 0.022], P, segmentos=5, pasos=2,
             puntas=(False, True))
        rama(e, [D(-0.045, 0.27, 0.13), D(0.005, 0.315, 0.165), D(0.03, 0.375, 0.18)], [0.027, 0.024, 0.02], P, segmentos=5, pasos=2,
             puntas=(False, True))
    # Ramo en el regazo: tallos entre las manos y una media bola de flores crema y rosa.
    centro = Vector((0.0, 0.71, -0.335))
    rama(e, [(0.0, 0.60, -0.24), (0.0, 0.655, -0.29), tuple(centro)], [0.03, 0.036, 0.05], "HojaVerde", segmentos=6, pasos=2)
    bola(e, centro, (0.13, 0.115, 0.115), "HojaVerde", subdivisions=2)
    eje = Vector((0.0, 0.55, -0.83)).normalized()
    t1 = Vector((1.0, 0.0, 0.0))
    t2 = eje.cross(t1)
    colores = ["FlorCrema", "FlorRosa", "FlorCrema", "FlorCrema", "FlorRosa"]
    puestas = [(0.0, 0.0)] + [(0.62, i * 2 * math.pi / 5 + 0.3) for i in range(5)] + [(1.15, i * 2 * math.pi / 7) for i in range(7)]
    for i, (abre, a) in enumerate(puestas):
        d = (eje * math.cos(abre) + (t1 * math.cos(a) + t2 * math.sin(a)) * math.sin(abre)).normalized()
        flor(e, centro + d * (0.142 + 0.012 * rand(i, 3)), d, 0.066 + 0.012 * rand(i, 1), colores[i % len(colores)],
             giro=rand(i, 2) * 6.28, luz=tuple(centro))
    for i in range(6):
        a = i * 2 * math.pi / 6 + 0.5
        d = (eje * -0.15 + (t1 * math.cos(a) + t2 * math.sin(a))).normalized()
        leaf(e, centro + d * 0.17, (eje * 0.8 + d * 0.3).normalized(), d, 0.17, "HojaVerde", outline=PETALO6, normal_center=tuple(centro),
             normal_up=0.3)
    dato(e.name, "coronilla", tocar(arbol, Vector((cab.o.x, 3.0, cab.o.z)), Vector((0.0, -1.0, 0.0)))[0])
    dato(e.name, "centro del ramo", centro)
    return e


def estatua_coneja():
    """Dama coneja de pie, de piedra crema, con túnica larga de pliegues, esclavina con caídas a los lados,
    orejas largas y un cuenco de naranjas en las manos. Frente a −z; 1,9 m con las orejas; cabeza a 1,6.
    En la pintura mira al oeste-suroeste: conviene girarla unos +60° en Unity."""
    e = piece("Estatua_Coneja")
    P = "EstatuaCrema"
    b = Piece("_bulto")

    # Túnica acampanada de la cintura a la base.
    falda(b, [(0.00, 0.0, 0.03, 0.37, 0.41, 0.085, 10, 0.2), (0.06, 0.0, 0.03, 0.355, 0.395, 0.085, 10, 0.2),
              (0.30, 0.0, 0.03, 0.285, 0.31, 0.07, 10, 0.2), (0.55, 0.0, 0.025, 0.215, 0.215, 0.05, 10, 0.2),
              (0.75, 0.0, 0.02, 0.165, 0.145, 0.025, 10, 0.2), (0.87, 0.0, 0.02, 0.15, 0.12, 0.0, 10, 0.2)], P)
    for s in (-1, 1):
        bola(b, (s * 0.088, 0.045, -0.375), (0.062, 0.05, 0.085), P)
    # Torso.
    rama(b, [(0.0, 0.84, 0.02), (0.0, 0.98, 0.015), (0.0, 1.08, 0.01), (0.0, 1.16, 0.01)],
         [(0.15, 0.115), (0.16, 0.12), (0.165, 0.12), (0.12, 0.085)], P, lado=(1.0, 0.0, 0.0), segmentos=14)
    # Esclavina sobre los hombros, de borde ondulado, y solapas en uve.
    falda(b, [(0.93, 0.0, 0.035, 0.27, 0.20, 0.075, 9, 0.5), (0.97, 0.0, 0.03, 0.265, 0.195, 0.07, 9, 0.5),
              (1.10, 0.0, 0.02, 0.22, 0.16, 0.03, 9, 0.5), (1.19, 0.0, 0.012, 0.15, 0.115, 0.0, 9, 0.5),
              (1.26, 0.0, 0.01, 0.09, 0.085, 0.0, 9, 0.5)], P, segmentos=36)
    cuello_cruzado(b, 1.25, 1.12, 0.99, P, ancho=0.07, pecho_z=-0.128, cruce_z=-0.162, hombro_z=-0.045)
    # Caídas de la esclavina: dos bandas que cuelgan por los costados hasta la rodilla, con el borde en picos.
    for s, fin in ((1, 0.43), (-1, 0.55)):
        rama(b, [(s * 0.16, 1.12, 0.07), (s * 0.215, 0.90, 0.115), (s * 0.245, 0.68, 0.155), (s * 0.255, fin, 0.185)],
             [(0.085, 0.032), (0.10, 0.036), (0.098, 0.036), (0.075, 0.03)], P, lado=(0.0, 0.0, 1.0), segmentos=10, puntas=(True, False))
        for k in (-1, 0, 1):
            huso(b, (s * 0.255, fin + 0.03, 0.185 + k * 0.055), (s * 0.26, fin - 0.085, 0.19 + k * 0.06), 0.03, P, rb=0.026,
                 pasos=4, segmentos=6, afilado=0.7)
    # Cuello corto.
    rama(b, [(0.0, 1.18, 0.005), (0.0, 1.29, -0.005)], [0.076, 0.076], P, segmentos=10, pasos=2)

    # Cabeza de coneja: redonda, mofletes llenos, hocico corto; algo vuelta a su izquierda.
    cab = Marco((0.0, 1.41, -0.02), rumbo(-15, -5))
    perfil = [((-0.12, 0.0), (0.08, 0.086)), ((-0.063, 0.0115), (0.15, 0.16)), ((0.0, 0.017), (0.172, 0.19)),
              ((0.069, 0.006), (0.16, 0.172)), ((0.126, -0.029), (0.12, 0.126)), ((0.167, -0.057), (0.087, 0.09)),
              ((0.193, -0.069), (0.069, 0.069))]
    rama(b, [cab.p(f, u) for (f, u), _ in perfil], [r for _, r in perfil], P, lado=cab.l, segmentos=14)
    for s in (-1, 1):
        bola(b, cab.p(0.075, -0.07, s * 0.075), 0.085, P)
    # Orejas largas con reborde: la izquierda, tendida hacia atrás y afuera; la derecha, de pie.
    oreja(b, cab.p(-0.04, 0.15, 0.08), Vector((0.26, 0.86, 0.44)), Vector((0.75, 0.0, -0.66)), 0.39, 0.092, P, grosor=0.018, borde=0.024)
    oreja(b, cab.p(-0.04, 0.15, -0.08), Vector((-0.10, 0.99, -0.03)), Vector((-0.45, 0.0, -0.9)), 0.345, 0.084, P, grosor=0.018, borde=0.024)
    # Brazos: manga corta bajo la esclavina y antebrazos hacia el cuenco.
    for s in (-1, 1):
        rama(b, [(s * 0.175, 1.12, 0.01), (s * 0.20, 0.98, 0.0), (s * 0.207, 0.86, -0.02)], [0.062, 0.066, 0.07], P, segmentos=10)
        rama(b, [(s * 0.207, 0.87, -0.02), (s * 0.19, 0.79, -0.13), (s * 0.155, 0.735, -0.26)], [0.055, 0.05, 0.044], P, segmentos=10)
        bola(b, (s * 0.145, 0.715, -0.32), (0.05, 0.045, 0.06), P)
    # Cuenco.
    b.lathe([(0.0, 0.63), (0.09, 0.63), (0.16, 0.68), (0.198, 0.75), (0.205, 0.775), (0.18, 0.785), (0.0, 0.785)], P,
            center=(0.0, 0.0, -0.345), segments=16)

    arbol = fundir(e, b, P, voxel=0.012, suavizado=3, triangulos=4400)

    # Ojos rasgados y hocico.
    for s in (-1, 1):
        ojo(e, arbol, cab, 0.098, 0.035, s, 0.092, 0.047, inclinacion=20.0, grosor=0.015)
    punta = pegar(arbol, cab.p(0.40, -0.063))[0]
    huso(e, punta - cab.f * 0.02, punta + cab.f * 0.008, 0.022, "TrazoOscuro", rb=0.016, lado=cab.l, pasos=4, segmentos=8)
    # Naranjas apiladas en el cuenco, con un par de hojas.
    cuenco = Vector((0.0, 0.785, -0.345))
    pila = [(0.125, 0.035, 7, 0.0), (0.075, 0.135, 5, 0.4), (0.0, 0.225, 1, 0.0)]
    k = 0
    for radio, alto, cuantas, fase in pila:
        for i in range(cuantas):
            a = fase + 2 * math.pi * i / cuantas
            c = cuenco + Vector((radio * math.cos(a), alto + 0.01 * rand(k, 1), radio * math.sin(a)))
            e.blob(tuple(c), 0.075, "Naranja", jitter=0.05, seed=k, subdivisions=2)
            k += 1
    for i, a in enumerate((0.6, 2.4, 4.4)):
        d = Vector((math.cos(a), 0.35, math.sin(a))).normalized()
        leaf(e, cuenco + Vector((0.15 * math.cos(a), 0.12, 0.15 * math.sin(a))), Vector((0.0, 1.0, 0.0)), d, 0.15, "HojaVerde",
             outline=PETALO6, normal_center=tuple(cuenco), normal_up=0.4)
    dato(e.name, "coronilla", tocar(arbol, Vector((cab.o.x, 3.0, cab.o.z + 0.05)), Vector((0.0, -1.0, 0.0)))[0])
    dato(e.name, "centro del cuenco (borde)", cuenco)
    return e


# ---------------------------------------------------------------- raíces blancas y cristales


def rumbo_suelo(grados):
    """Dirección en el suelo: 0° = −z (hacia la cámara), positivo hacia +x."""
    a = math.radians(grados)
    return Vector((math.sin(a), 0.0, -math.cos(a)))


def girar_suelo(d, grados):
    a = math.radians(grados)
    return Vector((d.x * math.cos(a) - d.z * math.sin(a), 0.0, d.x * math.sin(a) + d.z * math.cos(a)))


def brote(p, base, direccion, largo, grosor, semilla, mat, suelo=0.0, lado=1, punta=0.014, segmentos=5):
    """Raíz lateral: sale de `base` hacia `direccion`, se curva de vuelta hacia la raíz madre y acaba en punta
    fina, un poco levantada."""
    d = Vector((direccion.x, 0.0, direccion.z)).normalized()
    curva_lat = Vector((d.z, 0.0, -d.x)) * (-lado)
    pts, rs = [Vector(base) - d * 0.05], [grosor * 0.6]
    for t, k, vuelta in ((0.34, 0.74, 0.02), (0.68, 0.48, 0.10), (1.0, 0.0, 0.24)):
        r = grosor * k + punta * (1.0 - k)
        q = Vector(base) + d * (largo * t) + curva_lat * (largo * vuelta)
        q.y = suelo + r * 0.72 + (0.045 * rand(semilla, 3) if t == 1.0 else 0.0)
        pts.append(q)
        rs.append(r)
    rama(p, pts, rs, mat, segmentos=segmentos, pasos=2, puntas=(False, True))


def raiz_tendida(p, previo, radios, grados, largo, semilla, mat="RaizBlanca", suelo=0.0, brotes=1, garra=3, segmentos=6, fino=0.04,
                 punta=0.014, pasos=3, sentido=0, guia=1.0):
    """Raíz que llega por los puntos `previo` y sigue tendida por el suelo hacia `grados` un trecho `largo`:
    serpentea, se afina poco a poco y acaba en una garra de `garra` puntas (la guía, que prolonga la raíz, y
    brazos a los lados); a media raíz le sale algún brote. Con `sentido` ±1, guía, brazos y brotes tuercen
    siempre hacia ese lado (para no salirse por detrás de la estela)."""
    e = rumbo_suelo(grados)
    lat = Vector((e.z, 0.0, -e.x))
    inicio = Vector(previo[-1])
    r0 = _par(radios[-1])[0]
    pts, rs = [Vector(q) for q in previo], list(radios)
    tramos = max(4, int(round(largo / 0.27)))
    fase = rand(semilla) * 6.28
    ondas = 1.2 + 1.2 * rand(semilla, 1)
    ancho = (0.08 + 0.08 * rand(semilla, 2)) * min(1.0, largo / 0.9)
    tendida = []
    for i in range(1, tramos + 1):
        t = i / tramos
        r = (r0 + (fino - r0) * t ** 0.85) * (0.93 + 0.14 * rand(semilla, 60 + i) if i < tramos else 1.0)
        # El serpenteo arranca suave para no hacer codo al tocar el suelo.
        desvio = math.sin(fase + t * ondas * math.pi) * ancho * (t ** 0.8) * (0.4 + 0.8 * t)
        pos = inicio + e * (largo * t) + lat * desvio
        pos.y = suelo + r * 0.72 + 0.04 * max(0.0, math.sin(fase * 2.0 + t * 4.4)) * (1.0 - t)
        pts.append(pos)
        rs.append(r)
        tendida.append((pos, r))
    # Guía: prolonga la raíz, se curva un poco y se afina hasta la punta, algo levantada.
    nudo = pts[-1]
    d = (girar_suelo(pts[-1] - pts[-2], 0.0).normalized() + e).normalized()
    tuerce = (rand(semilla, 41) - 0.5) * 36.0
    if sentido:
        tuerce = sentido * (8.0 + abs(tuerce))
    dg = girar_suelo(d, tuerce).normalized()
    vuelve = Vector((dg.z, 0.0, -dg.x)) * (1.0 if tuerce > 0 else -1.0)
    Lg = (0.30 + 0.14 * rand(semilla, 40)) * guia
    for t, k in ((0.4, 0.66), (0.75, 0.36), (1.0, 0.0)):
        r = fino * k + punta * (1.0 - k)
        q = nudo + dg * (Lg * t) + vuelve * (Lg * 0.2 * t * t)
        q.y = suelo + r * 0.72 + (0.045 if t == 1.0 else 0.0)
        pts.append(q)
        rs.append(r)
    rama(p, pts, rs, mat, segmentos=segmentos, pasos=pasos, puntas=(False, True))
    # Brazos de la garra, a uno y otro lado de la guía.
    for k in range(garra - 1):
        lado = sentido or (1 if (k + int(rand(semilla, 31) * 2)) % 2 else -1)
        abre = lado * (34.0 + 14.0 * rand(semilla, 32 + k))
        brote(p, nudo, girar_suelo(d, abre), 0.24 + 0.12 * rand(semilla, 44 + k), fino * 0.9, semilla * 5 + k, mat, suelo=suelo, lado=lado,
              punta=punta)
    for k in range(brotes):
        t = 0.34 + 0.34 * (k + 0.7 * rand(semilla, 5 + k)) / max(brotes, 1)
        i = min(max(int(t * tramos), 0), tramos - 2)
        base, rb = tendida[i]
        lado = sentido or (1 if (k + int(rand(semilla, 9) * 2)) % 2 else -1)
        d2 = girar_suelo(tendida[i + 1][0] - base, lado * (30.0 + 22.0 * rand(semilla, 12 + k)))
        brote(p, base, d2, 0.42 + 0.3 * rand(semilla, 15 + k), rb * 0.66, semilla * 7 + k, mat, suelo=suelo, lado=lado, punta=punta)
    return pts, rs


def estela_raices():
    """Raíces blancas que abrazan una estela (losa de 0,8 × 0,3 × 2,0 en el origen; frente a −z): suben trenzadas
    por la cara y los cantos hasta 1,3 m y se abren en abanico por el suelo, con brotes y puntas finas."""
    p = piece("Estela_Raices")
    pie = Vector((0.0, 0.0, -0.20))
    # Raíces de la cara: (rumbo en el suelo, trecho tendido, altura a la que nacen, brotes, puntas de la garra).
    frente = [(-86.0, 1.34, 1.02, 1, 3), (-55.0, 1.10, 1.17, 1, 2), (-21.0, 0.80, 1.30, 0, 3), (14.0, 0.88, 1.26, 1, 2), (46.0, 1.16, 1.14, 0, 3),
              (80.0, 1.26, 0.98, 1, 2)]
    for i, (grados, largo, alto, brotes, garra) in enumerate(frente):
        e = rumbo_suelo(grados)
        s = math.sin(math.radians(grados))
        trenza = 0.03 * math.sin(i * 2.4)
        previo = [(0.03 * s + trenza, alto, -0.165), (0.09 * s - trenza, alto - 0.28, -0.18), (0.25 * s + trenza * 0.5, 0.62, -0.205),
                  tuple(pie + e * 0.31 + Vector((0.0, 0.38, 0.0))), tuple(pie + e * 0.56 + Vector((0.0, 0.19, 0.0))),
                  tuple(pie + e * 0.86 + Vector((0.0, 0.095, 0.0)))]
        radios = [0.02, 0.062, 0.105, 0.138, 0.152, 0.142]
        raiz_tendida(p, previo, radios, grados, largo, semilla=11 + i * 3, brotes=brotes, garra=garra, fino=0.058 if i in (0, 1, 4, 5) else 0.052)
    # Raíces de los cantos: bajan por los lados de la losa y salen hacia los costados sin irse hacia atrás (la
    # estela del fondo queda a menos de un metro de la balaustrada de la terraza).
    for i, (lado, grados, largo, alto, brotes, garra, guia) in enumerate(((-1, -98.0, 1.0, 0.92, 1, 2, 1.0), (1, 96.0, 1.08, 0.86, 1, 2, 1.0),
                                                                            (-1, -122.0, 0.2, 0.6, 0, 1, 0.5), (1, 120.0, 0.2, 0.66, 0, 1, 0.5))):
        e = rumbo_suelo(grados)
        previo = [(lado * 0.425, alto, -0.03), (lado * 0.44, alto - 0.3, 0.0), (lado * 0.50, 0.32, 0.03 - 0.02 * e.z),
                  tuple(Vector((lado * 0.56, 0.165, 0.04)) + e * 0.10), tuple(Vector((lado * 0.56, 0.07, 0.04)) + e * 0.34)]
        radios = [0.018, 0.052, 0.082, 0.104, 0.10]
        raiz_tendida(p, previo, radios, grados, largo, semilla=41 + i * 5, brotes=brotes, garra=garra, pasos=3 if i < 2 else 2,
                     sentido=-lado, fino=0.052 if i < 2 else 0.038, guia=guia, segmentos=6 if i < 2 else 5)
    # Dos raíces cortas por detrás, para que el abrazo cierre.
    for lado in (-1, 1):
        rama(p, [(lado * 0.22, 0.62, 0.165), (lado * 0.27, 0.34, 0.20), (lado * 0.31, 0.16, 0.29), (lado * 0.38, 0.05, 0.40),
                 (lado * 0.50, 0.03, 0.50), (lado * 0.64, 0.045, 0.55)], [0.016, 0.04, 0.055, 0.05, 0.03, 0.014], "RaizBlanca", segmentos=5,
             pasos=2, puntas=(False, True))
    return p


def enredar(p, pts, rad, mat, vueltas, radio, separa=0.01, fase=0.0, segmentos=5, tramo=(0.0, 1.0)):
    """Zarcillo que sube en hélice alrededor de un tubo (puntos y radios de `curva`)."""
    n = len(pts)
    i0, i1 = int(tramo[0] * (n - 1)), int(tramo[1] * (n - 1))
    normal = None
    helice = []
    for i in range(i0, i1 + 1):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if normal is None:
            normal = t.orthogonal().normalized()
        normal = (normal - t * normal.dot(t)).normalized()
        bi = t.cross(normal)
        a = fase + 2 * math.pi * vueltas * (i - i0) / max(i1 - i0, 1)
        helice.append(pts[i] + (normal * math.cos(a) + bi * math.sin(a)) * (_par(rad[i])[0] + separa))
    tubo(p, helice, [radio * 0.7] + [radio] * (len(helice) - 2) + [radio * 0.7], mat, segmentos=segmentos)


# Medidas de Santuario_Base (jardin_arquitectura.py): peldaños a 0,12 (radio 1,35) y 0,24 (radio 1,0); corona de
# dados entre los radios 0,60 y 0,86, hasta y = 0,47, con tierra dentro a 0,42; velas a 0,73 del centro (rumbos
# −139°, −21°, 41° y 131°) y losa con emblema apoyada por fuera hacia −55°.
SANTUARIO_TIERRA = 0.42
SANTUARIO_CORONA = 0.47
SANTUARIO_TARIMA = 0.24
SANTUARIO_PELDANO = 0.12


def santuario_raices():
    """Escultura del santuario: dos raíces gruesas que suben retorcidas en forma de ocho hasta 2,3 m y dejan dos
    huecos para los cristales; zarcillos oscuros enredados arriba y raíces que se derraman por la corona y los
    peldaños. Origen en el suelo, en el centro de la tarima; nace de la tierra de la corona (y = 0,42); frente a −z."""
    p = piece("Santuario_Raices")
    R, Z = "RaizBlanca", "CortezaOtono"
    y0 = SANTUARIO_TIERRA
    # Cepa de la que nace todo, medio enterrada.
    bola(p, (0.0, y0 - 0.01, 0.0), (0.36, 0.085, 0.29), R, subdivisions=2)
    # Las dos raíces del ocho: (x, y, z). Se cruzan a 1,40 (una pasa por delante) y se anudan arriba.
    izq = [(-0.12, y0 + 0.02, 0.05), (-0.30, 0.53, 0.03), (-0.46, 0.72, -0.02), (-0.505, 0.93, -0.05), (-0.44, 1.16, -0.05),
           (-0.27, 1.31, -0.08), (0.0, 1.40, -0.085), (0.25, 1.53, -0.055), (0.36, 1.72, 0.0), (0.30, 1.94, 0.04), (0.14, 2.10, 0.05),
           (0.0, 2.17, 0.02)]
    der = [(0.12, y0 + 0.02, -0.05), (0.29, 0.54, -0.03), (0.455, 0.71, 0.02), (0.495, 0.93, 0.05), (0.43, 1.16, 0.05),
           (0.27, 1.30, 0.08), (0.0, 1.40, 0.085), (-0.22, 1.52, 0.055), (-0.335, 1.71, 0.0), (-0.29, 1.93, -0.04), (-0.14, 2.10, -0.05),
           (0.0, 2.17, -0.02)]
    gruesos = [0.115, 0.115, 0.112, 0.108, 0.098, 0.086, 0.074, 0.068, 0.064, 0.058, 0.052, 0.046]
    lazos = []
    for camino in (izq, der):
        pts, rad = rama(p, camino, gruesos, R, segmentos=8, pasos=4)
        lazos.append((pts, rad))
    # Nudo y rizo de la punta.
    rama(p, [(0.0, 2.15, 0.0), (0.055, 2.215, -0.03), (0.02, 2.285, 0.02), (-0.045, 2.26, 0.01), (-0.035, 2.205, -0.035)],
         [0.045, 0.04, 0.035, 0.03, 0.024], R, segmentos=6, pasos=3)
    # Raíces finas que acompañan a las gruesas por el lazo de abajo, y zarcillos oscuros enredados arriba.
    for i, (pts, rad) in enumerate(lazos):
        enredar(p, pts, rad, Z, 1.5, 0.036, separa=0.002, fase=1.0 + i * 3.1, tramo=(0.05, 0.5))
        enredar(p, pts, rad, Z, 2.5, 0.026, separa=0.006, fase=0.4 + i * 2.2, tramo=(0.44, 0.985))
        enredar(p, pts, rad, Z, 2.5, 0.022, separa=0.006, fase=0.4 + i * 2.2 + math.pi, tramo=(0.5, 0.97))
    # Raíces que se derraman: salen de la cepa y pasan sobre la corona; las largas bajan por fuera al peldaño y
    # las cortas se quedan encima. (rumbo, alcance, larga, brote)
    derrame = [(-160.0, 0.92, False, 0), (-112.0, 1.24, True, 1), (-82.0, 0.95, False, 0), (-36.0, 1.26, True, 1), (5.0, 1.16, True, 0),
               (58.0, 1.27, True, 1), (95.0, 0.96, False, 1), (146.0, 1.12, True, 0)]
    for i, (grados, alcance, larga, con_brote) in enumerate(derrame):
        e = rumbo_suelo(grados)
        lat = Vector((e.z, 0.0, -e.x))
        onda = (0.05 + 0.05 * rand(i, 1)) * (1 if i % 2 else -1)
        tramo = [(0.12, y0 + 0.03, 0.0, 0.10), (0.38, y0 + 0.05, onda, 0.09), (0.62, SANTUARIO_CORONA + 0.045, -onda * 0.6, 0.076)]
        if larga:
            tramo += [(0.80, SANTUARIO_CORONA + 0.03, onda * 0.5, 0.066), (0.915, 0.39, onda * 0.7, 0.058),
                      (0.955, SANTUARIO_TARIMA + 0.05, onda * 0.4, 0.05), (1.05, SANTUARIO_TARIMA - 0.03, 0.0, 0.04),
                      (alcance - 0.08, SANTUARIO_PELDANO + 0.022, -onda * 0.8, 0.028), (alcance + 0.05, SANTUARIO_PELDANO + 0.04, -onda * 1.6, 0.014)]
        else:
            tramo += [(0.76, SANTUARIO_CORONA + 0.03, onda * 0.7, 0.05), (alcance - 0.04, SANTUARIO_CORONA + 0.022, onda * 1.6, 0.03),
                      (alcance + 0.06, SANTUARIO_CORONA + 0.06, onda * 2.4, 0.014)]
        pts = [e * d + lat * o + Vector((0.0, y, 0.0)) for d, y, o, _ in tramo]
        rama(p, pts, [r for _, _, _, r in tramo], R, segmentos=6, pasos=2, puntas=(False, True))
        if con_brote:
            k = 2 if not larga else 1
            base = pts[k] + (pts[k + 1] - pts[k]) * 0.5
            lado = 1 if i % 2 else -1
            brote(p, base, girar_suelo(pts[k + 1] - pts[k], lado * 42.0), 0.34, tramo[k][3] * 0.6, 200 + i, R, suelo=base.y - 0.03,
                  lado=lado)
    return p


def santuario_cristales():
    """Los dos cristales del santuario, facetados y en punta. Mismo origen que Santuario_Raices: el de abajo
    (0,55 × 0,75) tiene el centro a y = 0,90 y el de arriba (0,40 × 0,60), a y = 1,75."""
    p = piece("Santuario_Cristales")
    C = "CristalLuz"
    giro = -math.pi / 2  # una arista hacia la cámara
    p.lathe([(0.0, -0.375), (0.14, -0.17), (0.275, 0.11), (0.235, 0.20), (0.0, 0.375)], C, center=(0.0, 0.90, 0.0), segments=6,
            smooth=False, phase=giro)
    p.lathe([(0.0, -0.30), (0.20, 0.035), (0.165, 0.12), (0.0, 0.30)], C, center=(0.0, 1.75, 0.0), segments=6, smooth=False,
            phase=giro + math.pi / 6)
    dato(p.name, "centro del cristal de abajo (0,55 × 0,75)", (0.0, 0.90, 0.0))
    dato(p.name, "centro del cristal de arriba (0,40 × 0,60)", (0.0, 1.75, 0.0))
    return p


# ---------------------------------------------------------------- construcción

if quiere("Cierva"):
    cierva()
if quiere("Cervatilla"):
    cervatilla()
if quiere("Estatua_Cierva"):
    estatua_cierva()
if quiere("Estatua_Coneja"):
    estatua_coneja()
if quiere("Estela_Raices"):
    estela_raices()
if quiere("Santuario_Raices"):
    santuario_raices()
if quiere("Santuario_Cristales"):
    santuario_cristales()



def contexto():
    """Bultos de las piezas vecinas (estela, tarima del santuario, peana de la fuente, pedestal de las alcobas)
    para comprobar el encaje en las vistas. Solo con ESTATUAS_CONTEXTO=1; no forman parte del kit."""
    if quiere("Estela_Raices"):
        c = piece("Estela_Raices_Contexto")
        c.box(-0.5, 0.5, 0.0, 0.09, -0.225, 0.225, "PiedraJardin")
        c.box(-0.455, 0.455, 0.09, 0.15, -0.19, 0.19, "PiedraJardin")
        c.hull([(x, y, z) for (x, y) in ((-0.4, 0.13), (0.4, 0.13), (0.4, 1.70), (0.34, 1.845), (0.0, 2.0), (-0.34, 1.845), (-0.4, 1.70))
                for z in (-0.15, 0.15)], "PiedraClara")
    if quiere("Santuario_Raices"):
        c = piece("Santuario_Base_Contexto")
        c.lathe([(0.0, 0.0), (1.35, 0.0), (1.35, 0.12), (1.0, 0.12), (1.0, 0.24), (0.86, 0.24), (0.86, 0.47), (0.60, 0.47), (0.60, 0.42),
                 (0.0, 0.42)], "PiedraJardin", segments=20, smooth=False)
    if quiere("Cervatilla"):
        c = piece("Cervatilla_Contexto")
        c.lathe([(0.0, -0.3), (0.7, -0.3), (0.7, -0.22), (0.43, -0.22), (0.43, -0.025), (0.42, 0.0), (0.0, 0.0)],
                "PiedraClara", segments=20, smooth=False)
    for nombre in ("Estatua_Cierva", "Estatua_Coneja"):
        if quiere(nombre):
            c = piece(nombre + "_Contexto")
            c.lathe([(0.0, -0.46), (0.50, -0.46), (0.50, -0.37), (0.43, -0.33), (0.43, -0.13), (0.50, -0.095), (0.50, -0.02), (0.48, 0.0),
                     (0.0, 0.0)], "PiedraClara", segments=12, smooth=False)


medidas()
if os.environ.get("ESTATUAS_CONTEXTO"):
    contexto()


def vistas_extra():
    """Vistas de comprobación de más (ESTATUAS_VISTAS), con el mismo montaje que `export`."""
    nombres = [v for v in os.environ.get("ESTATUAS_VISTAS", "").split(",") if v]
    if not nombres or len(argv) < 3:
        return
    escena = bpy.context.scene
    cam = escena.camera
    solo = [n for n in argv[3].split(",") if n] if len(argv) > 3 and argv[3] not in ("", "-") else None
    montadas = [n[:-1] for n in (solo or []) if n.endswith("=")]
    visibles = [o for o in bpy.data.collections["Kit"].objects if not o.hide_render]
    ancho, alto = (int(v) for v in os.environ.get("ESTATUAS_RES", "1200x900").split("x"))
    escena.render.resolution_x, escena.render.resolution_y = ancho, alto
    for nombre in nombres:
        az, el = (math.radians(a) for a in VIEWS[nombre])
        cam.rotation_euler = (math.radians(90) - el, 0, math.radians(180) - az)
        bpy.context.view_layer.update()
        rot = cam.matrix_world.to_3x3()
        right, up, back = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0)), rot @ Vector((0, 0, 1))
        if solo:
            flat = Vector((right.x, right.y, 0.0)).normalized()
            cursor, grupos = 0.0, {}
            for o in visibles:
                base = next((n for n in montadas if o.name.startswith(n)), o.name)
                if base not in grupos:
                    miembros = [m for m in visibles if m.name.startswith(base)] if base in montadas else [o]
                    radio = max((max(abs(v.co.x), abs(v.co.y)) for m in miembros for v in m.data.vertices), default=0.5)
                    cursor += radio
                    grupos[base] = flat * cursor
                    cursor += radio + 0.5
                o.location = grupos[base]
            bpy.context.view_layer.update()
        esquinas = [o.matrix_world @ Vector(c) for o in visibles for c in o.bound_box]
        centro = sum(esquinas, Vector()) / max(len(esquinas), 1)
        us = [(c - centro).dot(right) for c in esquinas]
        vs = [(c - centro).dot(up) for c in esquinas]
        cam.location = centro + right * ((min(us) + max(us)) / 2) + up * ((min(vs) + max(vs)) / 2) + back * 150
        w, h = max(us) - min(us), max(vs) - min(vs)
        # La escala ortográfica vale para el lado mayor de la imagen.
        cam.data.ortho_scale = (max(w, h * ancho / alto, 0.5) if ancho >= alto else max(w * alto / ancho, h, 0.5)) * 1.06
        raiz, ext = os.path.splitext(argv[2])
        escena.render.filepath = f"{raiz}_{nombre}{ext}"
        bpy.ops.render.render(write_still=True)


finish()
vistas_extra()
