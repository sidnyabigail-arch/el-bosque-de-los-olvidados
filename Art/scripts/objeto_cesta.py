"""Cestita de mimbre con flores para Pip (El bosque de los olvidados, H8): objeto suelto, como Carrete.fbx.

    ~/blender/blender --background --factory-startup --python Art/scripts/objeto_cesta.py -- \
        Art/Personajes/fbx/Cesta.fbx Art/Personajes/pip/vistas

Cesta redonda de 0,066 m de diámetro y 0,042 m de alto, con el asa en arco (0,10 m hasta lo alto) y llena de flores
como las del ramo de la hoja de Elio: margaritas blancas de botón amarillo y racimos violetas de lavanda, entre hojas.
El origen está en el centro de la base. Va colgada del antebrazo izquierdo de Pip (hueso `LeftForeArm`) mientras abraza
el carrete (`Llevar`, `CorrerCarrete`): el asa pasa por encima del antebrazo, junto al codo, y la cesta cuelga por fuera
de la cadera. El script lee una COPIA de `pip_v2.blend` para medir ese sitio en la pose y escribe el desplazamiento
(en el espacio del hueso de Blender y, para Unity, la posición con Pip en `CorrerCarrete` f0) y una vista de prueba.
No va dentro de Pip.fbx.
"""

import math
import os
import shutil
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from personaje_base import Personaje, color, campana, curva, _leer, _guardar, _sobre_fondo  # noqa: E402

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FBX = os.path.abspath(args[0]) if args else os.path.join(RAIZ, "Art/Personajes/fbx/Cesta.fbx")
VISTAS = os.path.abspath(args[1]) if len(args) > 1 else os.path.join(RAIZ, "Art/Personajes/pip/vistas")
PIP_BLEND = os.path.join(RAIZ, "Art/Personajes/pip/pip_v2.blend")

MAT = {
    "Mimbre": color("#bf8f55"),
    "MimbreOscuro": color("#8d6034"),
    "HojaVerde": color("#8b8230"),     # los colores del ramo de Elio
    "Petalo": color("#ecd3aa"),
    "CentroFlor": color("#dfa52b"),
    "Lavanda": color("#906685"),
}
R_BASE, R_BOCA, ALTO, ASA = 0.0265, 0.0330, 0.042, 0.058
HUESOS = {"Hips": ((0, 0, 0), (0, 0, 0.1), None)}
pc = Personaje("Cesta", HUESOS, MAT)
H = ["Hips"]


def radio(z, a):
    """Mimbre: hileras que se abomban y varillas que las cruzan, a tresbolillo."""
    t = z / ALTO
    r = R_BASE + (R_BOCA - R_BASE) * t ** 0.8
    fila = math.floor(z / 0.006)
    trenza = math.sin(math.pi * (z % 0.006) / 0.006)
    var = math.cos(16 * a + math.pi * fila)
    return r + 0.0010 * trenza * (0.6 + 0.4 * var)


SEG = 32
filas = [[Vector((0, 0, 0.0))]]
zs = [0.0005 + i * 0.0030 for i in range(int(ALTO / 0.0030))] + [ALTO]
for z in zs:
    filas.append([Vector((radio(z, 2 * math.pi * k / SEG) * math.cos(2 * math.pi * k / SEG),
                          radio(z, 2 * math.pi * k / SEG) * math.sin(2 * math.pi * k / SEG), z)) for k in range(SEG)])
# Por dentro, hacia abajo (la pared tiene grueso).
filas.append([Vector((q.x * 0.90, q.y * 0.90, ALTO - 0.001)) for q in filas[-1]])
filas.append([Vector((q.x * 0.88, q.y * 0.88, ALTO - 0.014)) for q in filas[-2]])
bm = pc.bm
vs = [[bm.verts.new(q) for q in f] for f in filas]
caras = []
for r0, r1 in zip(vs, vs[1:]):
    for k in range(SEG):
        j = (k + 1) % SEG
        quad = [v for v in dict.fromkeys((r0[k % len(r0)], r0[j % len(r0)], r1[j % len(r1)], r1[k % len(r1)]))]
        caras.append(bm.faces.new(quad))
caras.append(bm.faces.new(list(reversed(vs[-1]))))
parte = pc._parte("Cuerpo", H)
pc._cerrar(parte, [v for f in vs for v in f], caras, "Mimbre")
# Varillas más oscuras: la mitad de las caras de cada hilera, alternando (trenzado de dos colores).
mo = pc._mat("MimbreOscuro")
for fc in caras:
    c = fc.calc_center_median()
    if 0.002 < c.z < ALTO - 0.002 and math.hypot(c.x, c.y) > R_BASE * 0.9:
        a = math.atan2(c.y, c.x)
        if (math.floor(c.z / 0.006) + math.floor(a * 16 / (2 * math.pi) * 2)) % 2 == 0 and abs(math.sin(math.pi * (c.z % 0.006) / 0.006)) < 0.45:
            fc.material_index = mo
# Borde: cordón trenzado alrededor de la boca, y otro en la base.
pc.tubo("Borde", [Vector(((R_BOCA + 0.0012) * math.cos(2 * math.pi * k / 36), (R_BOCA + 0.0012) * math.sin(2 * math.pi * k / 36),
                          ALTO + 0.0004 * math.sin(6 * math.pi * k / 36))) for k in range(36)],
        [0.0034] * 36, "MimbreOscuro", H, seg=6, pasos=1, cerrado=True)
pc.tubo("Pie", [Vector(((R_BASE - 0.0005) * math.cos(2 * math.pi * k / 30), (R_BASE - 0.0005) * math.sin(2 * math.pi * k / 30), 0.0022))
                for k in range(24)], [0.0024] * 24, "MimbreOscuro", H, seg=5, pasos=1, cerrado=True)
# Asa en arco, de lado a lado (eje X), con un cordón enrollado.
asa = [Vector(((R_BOCA - 0.001) * math.cos(math.pi * k / 16), 0.0, ALTO - 0.006 + (ASA + 0.006) * math.sin(math.pi * k / 16) ** 0.9))
       for k in range(17)]
pc.tubo("Asa", asa, [0.0034] * 17, "Mimbre", H, seg=7, pasos=1, tapas=("plana", "plana"))
P_ASA = curva(asa, 4)
pc.tubo("AsaCordon", [P_ASA[i] + Vector((0, 0.0034 * math.cos(i * 1.4), 0.0034 * math.sin(i * 1.4))) for i in range(len(P_ASA))],
        [0.0011] * len(P_ASA), "MimbreOscuro", H, seg=4, pasos=1, tapas=("plana", "plana"))

# Relleno de hojas y flores (margaritas blancas y lavanda violeta, como el ramo de Elio).
pc.forma("Relleno", (0, 0, ALTO - 0.004), (0.029, 0.029, 0.009), "HojaVerde", H, seg=14, anillos=7)
for i, (a, r_, z, inc) in enumerate(((20, 0.022, 0.006, 30), (140, 0.024, 0.005, 35), (255, 0.021, 0.006, 28), (320, 0.012, 0.009, 15), (80, 0.016, 0.008, 20))):
    d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
    base = Vector((0, 0, ALTO)) + d * (r_ * 0.6)
    punta = base + d * 0.016 + Vector((0, 0, z + 0.004))
    pc.mechon(f"Hoja{i}", base, punta - base, 0.019, 0.010, 0.0025, "HojaVerde", H, ancho_dir=d.cross(Vector((0, 0, 1))), curvatura=0.15, seg=6, panza=0.7)


def margarita(nombre, c, n, r, giro_p):
    """Margarita: cinco pétalos redondos y gruesos alrededor de un botón amarillo (la del ramo de Elio, más pequeña)."""
    n = Vector(n).normalized()
    R = n.to_track_quat("Z", "Y").to_matrix()
    for k in range(5):
        a = math.radians(giro_p + 72 * k)
        d = R @ Vector((math.cos(a), math.sin(a), 0.0))
        giro = Matrix((d, n.cross(d), n)).transposed().to_4x4()
        pc.forma(f"{nombre}P{k}", c + d * r * 0.60 + n * 0.0008 * (k % 2), (r * 0.47, r * 0.40, r * 0.16), "Petalo", H, seg=7, anillos=4, giro=giro)
    pc.forma(f"{nombre}Centro", c + n * r * 0.13, (r * 0.32, r * 0.32, r * 0.22), "CentroFlor", H, seg=8, anillos=4, giro=R.to_4x4())


for i, (x, y, z, n, r) in enumerate(((0.011, -0.012, ALTO + 0.010, (0.25, -0.45, 1), 0.0125), (-0.013, -0.006, ALTO + 0.012, (-0.35, -0.3, 1), 0.0115),
                                     (0.004, 0.014, ALTO + 0.011, (0.1, 0.4, 1), 0.0110), (-0.006, -0.022, ALTO + 0.005, (-0.1, -0.9, 0.6), 0.0095))):
    margarita(f"Margarita{i}", Vector((x, y, z)), n, r, 18.0 * i)
# Racimos de lavanda: espigas de bolitas que asoman entre las margaritas.
for j, (x, y, inc) in enumerate(((0.019, 0.006, (0.35, 0.1, 1)), (-0.020, 0.012, (-0.35, 0.2, 1)), (0.0, -0.004, (0.0, -0.15, 1)))):
    d = Vector(inc).normalized()
    b = Vector((x, y, ALTO + 0.004))
    for k in range(6):
        p = b + d * (0.006 + 0.0048 * k) + Vector(((k % 2 - 0.5) * 0.0034, 0, 0))
        rr = 0.0042 - 0.0003 * k
        pc.forma(f"Lavanda{j}_{k}", p, (rr, rr, rr * 1.25), "Lavanda", H, seg=6, anillos=4)


def objeto_suelto(p, nombre):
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
        col, _b = p.materiales[clave]
        mat = bpy.data.materials.get(clave) or bpy.data.materials.new(clave)
        mat.diffuse_color = (*col, 1.0)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.8
        mesh.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = True
    print(f"[cesta] {nombre}: {sum(len(q.vertices) - 2 for q in mesh.polygons)} triángulos, materiales {[m.name for m in mesh.materials]}, "
          f"alto {max(v.co.z for v in mesh.vertices):.3f} m")
    return ob


# ---------------------------------------------------------------- dónde va en Pip: medido en una copia de pip_v2.blend

tmp = tempfile.mkdtemp(prefix="cesta_")
shutil.copyfile(PIP_BLEND, os.path.join(tmp, "pip.blend"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(tmp, "pip.blend"))
pc_bm = pc   # la malla de la cesta sigue en memoria (bmesh), independiente del archivo
cesta = objeto_suelto(pc, "Cesta")
rig = bpy.data.objects["Pip"]
sc = bpy.context.scene


def poner(act, f):
    rig.animation_data_create()
    rig.animation_data.action = bpy.data.actions[act]
    if hasattr(rig.animation_data, "action_slot") and len(bpy.data.actions[act].slots):
        rig.animation_data.action_slot = bpy.data.actions[act].slots[0]
    sc.frame_set(f)
    bpy.context.view_layer.update()


poner("CorrerCarrete", 0)
pb = rig.pose.bones["LeftForeArm"]
codo, muneca = rig.matrix_world @ pb.head, rig.matrix_world @ pb.tail
eje = (muneca - codo).normalized()
fuera = Vector((1, 0, 0)) - eje * eje.x
fuera.normalize()
# El asa pasa por encima del antebrazo, a un tercio del codo; la cesta cuelga hacia fuera de la cadera, algo ladeada.
gancho = codo + eje * 0.016 + Vector((0, 0, 0.027)) + fuera * 0.012
ladeo = math.radians(24)
arriba = Vector((-math.sin(ladeo), 0.0, math.cos(ladeo)))         # la boca hacia el cuerpo: la base cuelga hacia +X (fuera)
x_c = eje.cross(arriba).normalized()                              # el asa (eje X local) cruza el antebrazo
if x_c.x < 0:
    x_c = -x_c
y_c = arriba.cross(x_c).normalized()
x_c = y_c.cross(arriba).normalized()
rot_c = Matrix((x_c, y_c, arriba)).transposed()
base = gancho - arriba * (ALTO + ASA + 0.0034)
M = Matrix.Translation(base) @ rot_c.to_4x4()
cesta.matrix_world = M
local = (rig.matrix_world @ pb.matrix).inverted() @ M
t, q = local.to_translation(), local.to_quaternion()
print(f"[cesta] hueso LeftForeArm (Blender, espacio del hueso posado): posición {tuple(round(v, 4) for v in t)} m, "
      f"giro (w, x, y, z) {tuple(round(v, 4) for v in q)}")
u = Vector((-base.x, base.z, -base.y))
print(f"[cesta] en Unity, con Pip en CorrerCarrete f0 y su raíz en el origen: origen de la cesta en ({u.x:.4f}, {u.y:.4f}, {u.z:.4f}) m, "
      f"con la boca ladeada {math.degrees(ladeo):.0f}° hacia el cuerpo (la base cuelga por fuera de la cadera); el asa por encima del antebrazo")
# La cesta, emparentada al hueso con ese desplazamiento, para revisar la pose en otros clips.
cesta.parent = rig
cesta.parent_type = "BONE"
cesta.parent_bone = "LeftForeArm"
bpy.context.view_layer.update()
cesta.matrix_world = M
bpy.context.view_layer.update()
carrete = bpy.data.objects["Carrete"]


def vista(salida, giro, act, f, px_por_m=900.0, w=520, h=640, cz=0.25, elev=10.0):
    poner(act, f)
    cam = bpy.data.objects["Vista"]
    cam.data.ortho_scale = max(w, h) / px_por_m
    g, e = math.radians(giro), math.radians(elev)
    d = Vector((math.sin(g) * math.cos(e), -math.cos(g) * math.cos(e), math.sin(e)))
    cam.location = Vector((0, 0, cz)) + d * 5
    cam.rotation_euler = (math.pi / 2 - e, 0, g)
    for lo, b in zip([bpy.data.objects["Clave"], bpy.data.objects["Relleno"]], ((52, 0, -28), (70, 0, 140))):
        lo.rotation_euler = (math.radians(b[0]), 0, math.radians(b[2]) + g)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = salida
    bpy.ops.render.render(write_still=True)
    return salida


rutas = [vista(os.path.join(tmp, f"v{i}.png"), g, a, f) for i, (g, a, f) in enumerate(((-30, "CorrerCarrete", 0), (-30, "CorrerCarrete", 5),
                                                                                       (30, "Llevar", 3), (0, "Llevar", 0)))]
imgs = [_sobre_fondo(_leer(r), (206, 197, 193)) for r in rutas]
cerca = vista(os.path.join(tmp, "cerca.png"), 55, "Llevar", 0, px_por_m=2200.0, w=520, h=640, cz=0.19, elev=12.0)
imgs.append(_sobre_fondo(_leer(cerca), (206, 197, 193)))
os.makedirs(VISTAS, exist_ok=True)
_guardar(np.concatenate(imgs, axis=1), os.path.join(VISTAS, "pip_cesta.jpg"))
print(f"[cesta] vista: {os.path.join(VISTAS, 'pip_cesta.jpg')}")

# ---------------------------------------------------------------- exportar la cesta sola, con el origen en su base

cesta.parent = None
cesta.matrix_world = Matrix.Identity(4)
bpy.ops.object.select_all(action="DESELECT")
cesta.select_set(True)
bpy.context.view_layer.objects.active = cesta
os.makedirs(os.path.dirname(FBX), exist_ok=True)
nuevo = os.path.join(os.path.dirname(FBX), "." + os.path.basename(FBX) + ".nuevo")
bpy.ops.export_scene.fbx(filepath=nuevo, use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_ALL",
                         axis_forward="-Z", axis_up="Y", bake_space_transform=True, bake_anim=False)
os.replace(nuevo, FBX)
print(f"[cesta] FBX: {FBX}")
shutil.rmtree(tmp, ignore_errors=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
for o in bpy.data.objects:
    zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
    print(f"[fbx] Cesta.fbx: {o.name}, {sum(len(p.vertices) - 2 for p in o.data.polygons)} triángulos, z {min(zs):.3f}…{max(zs):.3f}, "
          f"materiales {[m.name for m in o.data.materials]}")
