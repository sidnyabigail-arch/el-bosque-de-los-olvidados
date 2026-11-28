"""Comprobación de la cámara de la pintura del Corazón Blanco sin Unity: los hitos del plano como volúmenes simples,
vistos con la misma proyección que tendrá CorazonReview (mira al norte en horizontal, encuadre desplazado).

    ~/blender/blender --background --factory-startup --python Art/CorazonBlanco/region/comprobacion_camara.py -- \\
        <salida.png> [<arbol.blend> <objeto,objeto,...>]

Saca la vista entera (1536 x 1024, fondo transparente). Con un .blend y una lista de objetos, añade además esos
objetos (sin guardar nada en el archivo de origen) en el sitio del tronco del plano: así se ve el árbol del usuario
con la cámara de la pintura. Con CENITAL=1 saca la planta vista desde arriba (40 x 46 m). Lo que cuenta no es que los pies caigan en su píxel (eso pasa por construcción) sino
que los círculos (anillo, gradas, zonas) casen con las elipses pintadas y que las alturas casen con lo pintado.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plano_corazon as P  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SALIDA = argv[0] if argv else "/tmp/corazon_camara.png"
ARBOL = argv[1] if len(argv) > 2 else None
OBJETOS = argv[2].split(",") if len(argv) > 2 else []

bpy.ops.wm.read_factory_settings(use_empty=True)
escena = bpy.context.scene


def U(x, y, z):
    return Vector((-x, -z, y))


COLORES = {
    "muro": (0.62, 0.55, 0.62, 1), "pilar": (0.75, 0.70, 0.76, 1), "farol": (1.0, 0.65, 0.15, 1),
    "sello": (0.85, 0.80, 0.70, 1), "zona": (0.95, 0.90, 0.75, 1), "nicho": (0.55, 0.45, 0.40, 1),
    "arbol": (0.92, 0.88, 0.95, 1), "copa": (1.0, 0.85, 0.95, 0.35), "arco": (0.45, 0.35, 0.38, 1),
    "figura": (0.1, 0.1, 0.1, 1), "refugio": (0.6, 0.5, 0.45, 1), "camino": (0.85, 0.70, 0.65, 1),
    "agua": (0.2, 0.5, 0.9, 1), "conducto": (0.55, 0.15, 0.85, 1), "caja": (0.1, 0.9, 0.3, 1),
}
mats = {}
for k, c in COLORES.items():
    m = bpy.data.materials.new(k)
    m.diffuse_color = c
    mats[k] = m


def objeto(nombre, bm, mat):
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mats[mat])
    o = bpy.data.objects.new(nombre, me)
    escena.collection.objects.link(o)
    return o


def caja(nombre, centro, tam, mat, giro=0.0):
    """Caja de Unity: centro de la base (x, y, z), tamaño (ancho, alto, fondo), giro sobre y."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    w, h, d = tam
    a = math.radians(giro)
    for v in bm.verts:
        lx, ly, lz = v.co.x * w, (v.co.y + 0.5) * h, v.co.z * d   # cubo de -0,5 a 0,5; y de la base a h
        # giro de Unity: x' = x cos + z sin ; z' = -x sin + z cos
        ux = lx * math.cos(a) + lz * math.sin(a)
        uz = -lx * math.sin(a) + lz * math.cos(a)
        v.co = U(centro[0] + ux, centro[1] + ly, centro[2] + uz)
    return objeto(nombre, bm, mat)


def cilindro(nombre, cx, cz, r, y0, y1, mat, lados=96, r_dentro=None, rumbos=None):
    """Cilindro (o corona, con r_dentro) de Unity entre las alturas y0 e y1; `rumbos` lo limita a un arco."""
    bm = bmesh.new()
    a0, a1 = rumbos if rumbos else (0.0, 360.0)
    n = max(3, int(lados * (a1 - a0) / 360.0))
    cerrado = rumbos is None
    anillos = []
    for rr in ([r, r_dentro] if r_dentro else [r]):
        fila_ = []
        for i in range(n if cerrado else n + 1):
            ang = math.radians(a0 + (a1 - a0) * i / n)
            x, z = cx + rr * math.sin(ang), cz + rr * math.cos(ang)
            fila_.append((bm.verts.new(U(x, y0, z)), bm.verts.new(U(x, y1, z))))
        anillos.append(fila_)
    m = len(anillos[0])
    for fila_ in anillos:
        for i in range(m if cerrado else m - 1):
            a, b = fila_[i], fila_[(i + 1) % m]
            bm.faces.new((a[0], b[0], b[1], a[1]))
    if r_dentro:
        fu, fd = anillos
        for i in range(m if cerrado else m - 1):
            j = (i + 1) % m
            bm.faces.new((fu[i][1], fu[j][1], fd[j][1], fd[i][1]))
            bm.faces.new((fu[i][0], fd[i][0], fd[j][0], fu[j][0]))
    else:
        bm.faces.new([p[1] for p in anillos[0]])
    return objeto(nombre, bm, mat)


def cinta(nombre, puntos, ancho, mat, grueso=0.03):
    """Cinta por una polilínea de Unity (x, y, z)."""
    bm = bmesh.new()
    vs = []
    for i, p in enumerate(puntos):
        a = puntos[max(i - 1, 0)]
        b = puntos[min(i + 1, len(puntos) - 1)]
        tx, tz = b[0] - a[0], b[2] - a[2]
        l = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / l * ancho / 2, tx / l * ancho / 2
        vs.append((bm.verts.new(U(p[0] + nx, p[1] + grueso, p[2] + nz)), bm.verts.new(U(p[0] - nx, p[1] + grueso, p[2] - nz))))
    for (a, b), (c, d) in zip(vs, vs[1:]):
        bm.faces.new((a, b, d, c))
    return objeto(nombre, bm, mat)


# --- Anillo: muro por arcos, con la abertura de la entrada y los huecos de los nichos -----------------------------
for i, (a, b, _c) in enumerate(P.arcos_de_muro()):
    cilindro(f"Muro {i}", 0, 0, P.ANILLO_R_FUERA, P.SUELO_FUERA, P.PRETIL_ALTO, "muro", 360, P.ANILLO_R_DENTRO, (a, b))
for n, _px, _py, r in P.PILARES:
    x, z = P.polar(r, P.ANILLO_R_EJE)
    caja(n, (x, P.SUELO_FUERA, z), (0.62, 0.6 - P.SUELO_FUERA, 0.62), "pilar", P.giro_tangente(r))
    caja(n + " farol", (x, 0.6, z), (0.32, 0.5, 0.32), "farol", P.giro_tangente(r))

# --- Sello --------------------------------------------------------------------------------------------------------
for n, cx, cz, r, h in P.SELLO:
    cilindro(n, cx, cz, r, h - 0.2, h, "sello")

# --- Zonas seguras y sus faroles ----------------------------------------------------------------------------------
for n, px, py, _w in P.ZONAS:
    x, z = P.mundo(px, py, P.ZONA_ALTO)
    cilindro(n, x, z, 0.75, 0.0, P.ZONA_ALTO, "zona")
    for dx in (-0.72, 0.72):
        for dz in (-0.72, 0.72):
            caja(n + " farol", (x + dx, 0.0, z + dz), (0.3, 0.6, 0.3), "farol")

# --- Nichos -------------------------------------------------------------------------------------------------------
for n, px, py, h, g in P.NICHOS:
    xo, zo = P.origen_nicho(px, py, h, g)
    caja(n, (xo, h, zo), (P.NICHO_ANCHO, 2.9 if "NO" in n else 2.6, P.NICHO_FONDO), "nicho", g)
    fx, fz = P.mundo(px, py, h)
    atras = (math.sin(math.radians(g)), math.cos(math.radians(g)))
    caja(n + " escalera", (fx + atras[0] * 0.3, h, fz + atras[1] * 0.3), (1.6, 0.36, 0.6), "sello", g)

# --- Árbol: tronco y envolvente de la copa medida en la pintura ---------------------------------------------------
tx, tz = P.mundo(775, 401, 0.0)
if not ARBOL:
    cilindro("Tronco", tx, tz, 2.2, 0.0, 4.0, "arbol", 32)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
    for v in bm.verts:   # parasol de 19,2 x 13 m entre 3,0 y 9,6 m de alto
        v.co = U(tx + v.co.x * 9.6, 6.3 + v.co.z * 3.3, tz + v.co.y * 6.5)
    objeto("Copa (envolvente)", bm, "copa")

# --- Conductos ----------------------------------------------------------------------------------------------------
for n, pts in P.CONDUCTOS.items():
    ws = [P.mundo(px, py, P.CONDUCTO_ALTO) for px, py in pts]
    cinta(n, [(wx, 0.0, wz) for wx, wz in ws], 0.5, "conducto", 0.25)

# --- Exterior -----------------------------------------------------------------------------------------------------
ax, az = P.mundo(757, 815, P.SUELO_FUERA)
for s in (-1, 1):
    caja("Arco pata", (ax + s * 2.05, P.SUELO_FUERA, az), (1.1, 3.0, 1.2), "arco")
caja("Arco copa", (ax, P.SUELO_FUERA + 2.9, az), (5.2, 1.4, 1.2), "arco")
for n in ("Poste_Farol_Arco (izquierdo)", "Poste_Farol_Arco (derecho)"):
    px, py, h, g = P.SITIOS_EXTRA[n]
    x, z = P.mundo(px, py, h)
    caja(n, (x, h, z), (0.45, 1.1, 0.45), "pilar")
    caja(n + " farol", (x, h + 1.1, z), (0.4, 0.7, 0.4), "farol")
for nombre, (px, py, h, mat, tam, g) in {
    "Gato pintado (1,36 m)": (765, 887, P.SUELO_FUERA, "figura", (0.5, 1.36, 0.35), 0.0),
    "Nara pintada (1,31 m)": (335, 708, P.SUELO_FUERA, "figura", (0.55, 1.31, 0.4), 0.0),
    "Conservador (3,5 m)": (815, 440, 0.3, "figura", (1.6, 3.5, 1.0), 0.0),
    "Refugio este": (1075, 700, P.SUELO_FUERA, "refugio", (2.7, 1.9, 2.4), -10.0),
    "Pedestal campana": (385, 718, P.SUELO_FUERA, "pilar", (0.6, 1.25, 0.6), -30.0),
    "Ruina oeste": (410, 845, -1.9, "muro", (2.4, 2.2, 0.8), 10.0),
    "Ruina este": (1110, 815, P.SUELO_FUERA, "muro", (2.4, 1.8, 0.8), 10.0),
}.items():
    x, z = P.mundo(px, py, h)
    off = 1.2 if nombre.startswith("Refugio") else 0.0          # el píxel es el del frente; la caja, su centro
    caja(nombre, (x + math.sin(math.radians(g)) * off, h, z + math.cos(math.radians(g)) * off), tam, mat, g)
x, z = P.mundo(335, 700, P.SUELO_FUERA)
cilindro("Concha de Nara", x, z, 2.6, P.SUELO_FUERA, P.SUELO_FUERA + 2.9, "refugio", 48, 2.3, (240.0, 420.0))   # concha abierta al rumbo 150 (giro -30)
for n, (pts, h, anchos) in P.CAMINOS.items():
    ws = [P.mundo(px, py, h) for px, py in pts]
    cinta(n, [(wx, h, wz) for wx, wz in ws], 1.6, "camino")
cinta("Arroyo", [(P.mundo(px, py, h)[0], h, P.mundo(px, py, h)[1]) for px, py, h in P.ARROYO], 1.2, "agua")
# Cajas de 1 m en hitos del suelo de fuera
for px, py in ((640, 760), (880, 760), (600, 980), (980, 990), (1300, 900), (200, 960)):
    x, z = P.mundo(px, py, P.SUELO_FUERA)
    caja(f"Caja 1 m ({px},{py})", (x, P.SUELO_FUERA, z), (1, 1, 1), "caja")

# --- El árbol de un .blend (solo lectura): se añaden sus objetos y se ponen en el sitio del tronco -----------------
if ARBOL:
    with bpy.data.libraries.load(ARBOL, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in OBJETOS]
    for o in dst.objects:
        if o is None:
            continue
        escena.collection.objects.link(o)
        for mod in o.modifiers:
            if mod.type == "SUBSURF":
                mod.show_render = False     # sin subdivisión: la silueta es la misma
        # En el archivo del usuario el frente del árbol mira a -Y (su cámara está en -Y). Con U(), el sur (-z de
        # Unity) es +Y de Blender: se gira 180° sobre Z y se lleva al sitio del tronco del plano.
        o.matrix_world = Matrix.Translation(U(tx, 0.0, tz)) @ Matrix.Rotation(math.pi, 4, "Z") @ o.matrix_world
        for m in o.data.materials:
            if m and m.use_nodes:
                b = next((nd for nd in m.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)
                if b:
                    m.diffuse_color = tuple(b.inputs["Base Color"].default_value)

# --- Cámara de la pintura (la de vista_pintura.py y la clase de revisión) -----------------------------------------
escena.render.engine = "BLENDER_WORKBENCH"
escena.view_settings.view_transform = "Standard"
sh = escena.display.shading
sh.light = "STUDIO"
sh.color_type = "MATERIAL"
sh.show_object_outline = True
sh.show_cavity = True
sh.cavity_type = "WORLD"
escena.render.film_transparent = True
datos = bpy.data.cameras.new("Pintura")
datos.sensor_fit = "HORIZONTAL"
datos.sensor_width = 36.0
datos.lens = P.F * 36.0 / P.ANCHO
datos.shift_y = -(P.ALTO / 2.0 - P.H0) / P.ANCHO
datos.clip_start, datos.clip_end = 1.0, 800.0
cam = bpy.data.objects.new("Pintura", datos)
escena.collection.objects.link(cam)
cam.location = U(P.CAM_X, P.ALTURA, P.CAM_Z)
cam.rotation_euler = (math.radians(90.0), 0.0, math.radians(180.0))
escena.camera = cam
escena.render.resolution_x, escena.render.resolution_y = P.ANCHO, P.ALTO
if os.environ.get("CENITAL"):
    # Planta vista desde arriba: x a la derecha, z (el fondo) hacia arriba de la imagen; 40 x 46 m, 20 px por metro.
    datos.type = "ORTHO"
    datos.shift_x = datos.shift_y = 0.0
    datos.ortho_scale = 46.0
    cam.location = U(-1.0, 120.0, -6.5)
    cam.rotation_euler = (0.0, 0.0, math.radians(180.0))
    escena.render.resolution_x, escena.render.resolution_y = 800, 920
    escena.render.film_transparent = False
    mundo_b = bpy.data.worlds.new("Fondo")
    mundo_b.color = (0.10, 0.16, 0.14)
    escena.world = mundo_b
escena.render.resolution_percentage = 100
escena.render.image_settings.color_mode = "RGBA"
escena.render.filepath = SALIDA
bpy.ops.render.render(write_still=True)
print("[camara]", SALIDA)
