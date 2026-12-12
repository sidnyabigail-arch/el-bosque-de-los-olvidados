"""Base del kit v2 del interior del molino de Valdara (R1, ronda 2, 2026-12-09).

Todas las piezas se modelan en el MARCO DE UNITY del molino (x a la derecha mirando hacia dentro, y arriba, z hacia el
fondo; origen en el umbral de la puerta; cara del muro divisorio hacia el vestíbulo en z = 7,475). Se construyen con las
formas de la viñeta ganadora (lib_formas.py, de Art/Valdara/comparacion-palanca/A) y, al crear el objeto, se pasan al
marco de Blender que espera el exportador FBX (como Art/scripts/kit_base.py: B = (-x, -z, y)).

Una pieza = un objeto = una malla con varios materiales (una ranura por clave). Las claves de material son las que
traduce el constructor de Unity (Editor/SandboxBuilder.MolinoInteriorKit.cs): Mol* (ver MATERIALES).
"""
import bpy
import bmesh
import json
import math
import os
import sys
from math import pi, sin, cos, radians, atan2
from mathutils import Vector, Matrix

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lib_formas as LF  # noqa: E402
from lib_formas import Forma, cadena, arco, curva, tris  # noqa: E402,F401
import lib_texturas as T  # noqa: E402

RAIZ = os.path.abspath(os.path.join(AQUI, "..", "..", "..", ".."))
GATO = os.path.join(RAIZ, "ElBosque", "Assets", "_Project", "Art", "Models", "Gato.fbx")

# Pared del vestíbulo (cara hacia −z del muro divisorio, de 0,25 m centrado en z = 7,6).
ZW = 7.475

# ----------------------------------------------------------------------------- materiales
# clave: color plano para el FBX (el juego pone la textura pintada por clave).
MATERIALES = {
    "MolPiedra": (0.62, 0.50, 0.36), "MolMortero": (0.16, 0.12, 0.10),
    "MolViga": (0.30, 0.20, 0.13), "MolVigaV": (0.30, 0.20, 0.13),
    "MolTabla": (0.45, 0.30, 0.18), "MolTablaV": (0.45, 0.30, 0.18),
    "MolMiel": (0.70, 0.45, 0.22), "MolMielV": (0.70, 0.45, 0.22),
    "MolHierro": (0.18, 0.18, 0.20), "MolLaton": (0.78, 0.60, 0.25),
    "MolCuerda": (0.62, 0.52, 0.36), "MolSaco": (0.85, 0.78, 0.60),
    "MolCristal": (1.0, 0.72, 0.28),    # en Unity: «Luz miel»
}


def crea_materiales_vista(IM):
    """Materiales pintados de la viñeta A (solo vista previa en Blender)."""
    M = {}
    M["MolPiedra"] = T.material("MolPiedra", IM["Piedra"], tile=1.0, rug=0.88, bump=0.9, bump_dist=0.012, moho=0.0,
                                ao=0.55, borde=0.55, bevel_r=0.02, borde_col=(1.22, 1.12, 0.96))
    M["MolMortero"] = T.material("MolMortero", IM["Mortero"], tile=0.6, rug=0.95, bump=0.6, tinte=False, ao=0.35)
    viga = dict(tile=1.0, rug=0.72, bump=0.5, ao=0.5, borde=0.45, borde_col=(1.3, 1.15, 0.95), bevel_r=0.012)
    M["MolViga"] = T.material("MolViga", IM["MaderaViga"], **viga)
    tabla = dict(tile=1.0, rug=0.70, bump=0.55, ao=0.5, borde=0.5, borde_col=(1.3, 1.15, 0.95), bevel_r=0.008)
    M["MolTabla"] = T.material("MolTabla", IM["MaderaTabla"], **tabla)
    M["MolMiel"] = T.material("MolMiel", IM["MaderaMiel"], tile=0.8, rug=0.5, rug_var=0.15, bump=0.35, ao=0.4,
                              borde=0.35, bevel_r=0.008, coat=0.15)
    M["MolHierro"] = T.material("MolHierro", IM["Hierro"], tile=0.5, rug=0.5, rug_var=0.2, metal=0.5, bump=0.6,
                                mult=(1.35, 1.3, 1.3), bump_dist=0.004, ao=0.5, borde=0.9, borde_col=(2.1, 1.9, 1.7),
                                bevel_r=0.006)
    M["MolLaton"] = T.material("MolLaton", IM["Laton"], tile=0.4, rug=0.3, rug_var=0.1, metal=0.85, bump=0.3,
                               bump_dist=0.003, ao=0.3, borde=0.5, borde_col=(1.2, 1.15, 1.0), bevel_r=0.006)
    M["MolCuerda"] = T.material("MolCuerda", IM["Cuerda"], tile=0.25, rug=0.9, bump=0.9, bump_dist=0.004, ao=0.5)
    M["MolSaco"] = T.material("MolSaco", IM["Saco"], tile=1.0, rug=0.95, bump=0.7, bump_dist=0.004, ao=0.55,
                              tinte=False, hoja_uv=True)
    M["MolCristal"] = T.material_emisivo("MolCristal", IM["CristalFarol"], (1.0, 0.45, 0.09), 9.0, mezcla_img=0.4,
                                         transp=0.45)
    M["MolVigaV"], M["MolTablaV"], M["MolMielV"] = M["MolViga"], M["MolTabla"], M["MolMiel"]
    return M


def crea_materiales_planos():
    P = {}
    for k, c in MATERIALES.items():
        m = bpy.data.materials.new(k)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*c, 1.0)
        b.inputs["Roughness"].default_value = 0.9
        m.diffuse_color = (*c, 1.0)
        P[k] = m
    return P


# ----------------------------------------------------------------------------- piezas
PIEZAS = {}


def B(p):
    v = Vector(p)
    return Vector((-v.x, -v.z, v.y))


class Pieza:
    """Una malla con una Forma por clave de material. `pivote` (marco de Unity) es el origen del objeto."""

    def __init__(self, nombre, pivote=(0, 0, 0), grupo=""):
        assert nombre not in PIEZAS, nombre
        self.nombre = nombre
        self.pivote = Vector(pivote)
        self.grupo = grupo
        self.f = {}
        PIEZAS[nombre] = self

    def __getitem__(self, mat):
        if mat not in self.f:
            self.f[mat] = Forma()
        return self.f[mat]


def _suaviza(bm, ang=55):
    lim = radians(ang)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        try:
            a = e.calc_face_angle()
        except ValueError:
            a = None
        e.smooth = a is not None and a < lim


def a_objeto(pz, col, mats):
    claves = sorted(pz.f.keys())
    bm = bmesh.new()
    for i, k in enumerate(claves):
        f = pz.f[k]
        n0 = len(bm.faces)
        tmp = bpy.data.meshes.new("tmp")
        f.bm.to_mesh(tmp)
        f.bm.free()
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
        bm.faces.ensure_lookup_table()
        for fc in bm.faces:
            if fc.index >= n0:
                fc.material_index = i
        bm.faces.index_update()
    for v in bm.verts:
        v.co = B(v.co)
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _suaviza(bm)
    me = bpy.data.meshes.new(pz.nombre)
    bm.to_mesh(me)
    bm.free()
    pb = B(pz.pivote)
    me.transform(Matrix.Translation(-pb))
    ob = bpy.data.objects.new(pz.nombre, me)
    col.objects.link(ob)
    ob.location = pb
    for k in claves:
        me.materials.append(mats[k])
    wn = ob.modifiers.new("Normales", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    wn.weight = 50
    wn.mode = "FACE_AREA"
    pz.objeto = ob
    pz.claves = claves
    return ob


def inicia():
    """Escena vacía, colecciones y materiales."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.render.engine = "CYCLES"
    col = bpy.data.collections.new("MolinoInterior_v2")
    sc.collection.children.link(col)
    LF.COL = col
    IM = T.generar_todas(forzar=False)
    return sc, col, IM


def exporta(col, blend, fbx, nombres=None):
    """Guarda el .blend (con materiales pintados) y el FBX (materiales planos, un objeto por pieza)."""
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    sel = [o for o in col.objects if o.type == "MESH" and (nombres is None or o.name in nombres)]
    bpy.ops.object.select_all(action="DESELECT")
    for o in sel:
        o.select_set(True)
    bpy.context.view_layer.objects.active = sel[0]
    bpy.ops.export_scene.fbx(
        filepath=fbx, use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE",
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        bake_anim=False, path_mode="STRIP", embed_textures=False,
    )


# ----------------------------------------------------------------------------- vista previa
def _apunta(o, pos, mira):
    o.location = pos
    o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def _gpu():
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        for tipo in ("OPTIX", "CUDA"):
            try:
                pr.compute_device_type = tipo
                pr.get_devices()
                if any(d.type == tipo for d in pr.devices):
                    for d in pr.devices:
                        d.use = d.type == tipo
                    bpy.context.scene.cycles.device = "GPU"
                    return tipo
            except Exception:
                continue
    except Exception:
        pass
    return "CPU"


def vista(sc, col, ruta, cam, mira, lente=30, luces=(), ancho=1280, alto=720, muestras=40, gato=None, ocultar=(),
          ambiente=(0.045, 0.040, 0.040), relleno=0.0):
    """Renderiza una vista con la cámara en `cam` mirando a `mira` (marco de Unity). `luces`: [(pos, vatios, color)].
    `gato`: (x, z, yaw) en el marco de Unity, de pie en el suelo."""
    _gpu()
    for o in list(sc.objects):
        if o.name.startswith("VISTA_"):
            bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new("VISTA_cam")
    cd.lens = lente
    cd.clip_start = 0.02
    co = bpy.data.objects.new("VISTA_cam", cd)
    sc.collection.objects.link(co)
    _apunta(co, B(cam), B(mira))
    sc.camera = co
    for i, (pos, w, c) in enumerate(luces):
        ld = bpy.data.lights.new("VISTA_luz%d" % i, "POINT")
        ld.energy = w
        ld.color = c
        ld.shadow_soft_size = 0.035
        lo = bpy.data.objects.new("VISTA_luz%d" % i, ld)
        sc.collection.objects.link(lo)
        lo.location = B(pos)
    if relleno > 0:
        ld = bpy.data.lights.new("VISTA_relleno", "AREA")
        ld.energy = relleno
        ld.size = 3.0
        ld.color = (1.0, 0.92, 0.80)
        lo = bpy.data.objects.new("VISTA_relleno", ld)
        sc.collection.objects.link(lo)
        _apunta(lo, B((0.0, 2.9, 3.5)), B((0.0, 1.0, 7.0)))
    w = sc.world or bpy.data.worlds.new("VISTA_mundo")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (*ambiente, 1.0)
    bg.inputs[1].default_value = 1.0
    nuevos = []
    if gato and os.path.exists(GATO):
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=GATO)
        nuevos = [o for o in bpy.data.objects if o not in antes]
        raiz = bpy.data.objects.new("VISTA_gato", None)
        sc.collection.objects.link(raiz)
        for o in nuevos:
            if o.parent is None:
                o.parent = raiz
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in nuevos if o.type == "MESH" for c in o.bound_box]
        zmin, zmax = min(p.z for p in pts), max(p.z for p in pts)
        cx, cy = sum(p.x for p in pts) / len(pts), sum(p.y for p in pts) / len(pts)
        esc = 0.94 / max(zmax - zmin, 1e-4)
        raiz.scale = (esc, esc, esc)
        pb = B((gato[0], 0.0, gato[1]))
        raiz.location = (pb.x - cx * esc, pb.y - cy * esc, -zmin * esc)
        raiz.rotation_euler = (0, 0, radians(-gato[2]) + pi)
        gris = bpy.data.materials.new("VISTA_gris")
        gris.use_nodes = True
        b = gris.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (0.35, 0.30, 0.34, 1)
        b.inputs["Roughness"].default_value = 0.8
        for o in nuevos:
            o.name = "VISTA_" + o.name
            if o.type == "MESH":
                o.data.materials.clear()
                o.data.materials.append(gris)
    ocultos = [o for o in col.objects if any(o.name.startswith(p) for p in ocultar)]
    for o in ocultos:
        o.hide_render = True
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples = muestras
    sc.cycles.use_denoising = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = ancho, alto, 100
    r.image_settings.file_format = "PNG"
    try:
        sc.view_settings.view_transform = "AgX"
    except Exception:
        pass
    r.filepath = ruta
    bpy.ops.render.render(write_still=True)
    for o in ocultos:
        o.hide_render = False
    for o in list(sc.objects):
        if o.name.startswith("VISTA_"):
            bpy.data.objects.remove(o, do_unlink=True)
