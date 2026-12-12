# Arnés común de la comparación «esquina de la palanca del molino» (Sonnet 5.5 xhigh frente a Opus 5.5 xhigh).
# Los dos agentes entregan un .blend con su viñeta; este guion la renderiza SIEMPRE con las mismas cámaras, la misma luz
# de referencia y el mismo gato de escala, para que la comparación sea justa. No lo modifiquéis: es del orquestador.
#
# Uso: ~/blender/blender -b <viñeta.blend> --python Art/Valdara/comparacion-palanca/render_comun.py -- <carpeta_salida>
#
# Contrato de la viñeta (Blender, Z arriba, metros):
#   - suelo en z = 0; la cara del muro en y = 0 y el interior del cuarto hacia -Y (la cámara mira hacia +Y);
#   - todo dentro de x ∈ [-1.6, 1.6], y ∈ [-1.2, 0.35], z ∈ [0, 3.2];
#   - el pomo de la palanca a 1.55 m de altura, centrado cerca de x = 0;
#   - nada llamado «REF_*» (son los objetos que añade este guion).
import bpy, sys, os, json, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
salida = os.path.abspath(argv[0] if argv else "/tmp/comparacion-palanca")
os.makedirs(salida, exist_ok=True)
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
GATO = os.path.join(RAIZ, "ElBosque", "Assets", "_Project", "Art", "Models", "Gato.fbx")
ALTO_GATO = 0.94   # medido en Unity (renderers del CatMotor)

scene = bpy.context.scene
propios = list(scene.objects)

# --- Estadísticas de la viñeta (antes de añadir referencias) ---
deps = bpy.context.evaluated_depsgraph_get()
tris = 0; mallas = 0; mats = set(); fuera = []
for o in propios:
    if o.type != 'MESH':
        continue
    mallas += 1
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    for s in o.material_slots:
        if s.material: mats.add(s.material.name)
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        if not (-1.7 <= w.x <= 1.7 and -1.3 <= w.y <= 0.45 and -0.05 <= w.z <= 3.3):
            fuera.append(o.name); break
    ev.to_mesh_clear()
luces = [o.name for o in propios if o.type == 'LIGHT']
def emite(m):
    if not (m.use_nodes and m.node_tree): return False
    for n in m.node_tree.nodes:
        if n.type == 'EMISSION': return True
        if n.type == 'BSDF_PRINCIPLED':
            s = n.inputs.get('Emission Strength')
            if s is not None and s.default_value > 0: return True
    return False
emisivos = sorted(m.name for m in bpy.data.materials if emite(m))

# --- Gato de escala ---
antes = set(bpy.data.objects)
if os.path.exists(GATO):
    bpy.ops.import_scene.fbx(filepath=GATO)
nuevos = [o for o in bpy.data.objects if o not in antes]
if nuevos:
    raiz = bpy.data.objects.new("REF_gato", None); scene.collection.objects.link(raiz)
    for o in nuevos:
        if o.parent is None: o.parent = raiz
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in nuevos if o.type == 'MESH' for c in o.bound_box]
    if pts:
        zmin = min(p.z for p in pts); zmax = max(p.z for p in pts)
        cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts)
        esc = ALTO_GATO / max(zmax - zmin, 1e-4)
        raiz.scale = (esc, esc, esc)
        raiz.location = (0.80 - cx * esc, -0.55 - cy * esc, -zmin * esc)
    gris = bpy.data.materials.new("REF_gato_gris"); gris.diffuse_color = (0.35, 0.33, 0.36, 1)
    gris.use_nodes = True
    b = gris.node_tree.nodes.get("Principled BSDF")
    if b: b.inputs["Base Color"].default_value = (0.35, 0.33, 0.36, 1); b.inputs["Roughness"].default_value = 0.8
    for o in nuevos:
        if o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(gris)

# --- Luz de referencia (igual para los dos) ---
w = scene.world or bpy.data.worlds.new("REF_mundo"); scene.world = w
w.use_nodes = True
bg = w.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.030, 0.028, 0.032, 1); bg.inputs[1].default_value = 1.0
def apunta(o, pos, mira):
    o.location = pos
    o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
def luz(nombre, pos, energia, color, tam, mira=(0, 0, 1.2)):
    d = bpy.data.lights.new(nombre, 'AREA'); d.energy = energia; d.color = color; d.size = tam
    o = bpy.data.objects.new(nombre, d); scene.collection.objects.link(o); apunta(o, pos, mira)
    return o
ventana = luz("REF_ventana", (-2.4, -2.2, 2.6), 260, (1.0, 0.93, 0.82), 1.6)
relleno = luz("REF_relleno", (2.6, -3.0, 1.8), 40, (0.70, 0.78, 1.0), 2.0)

# --- Cámaras fijas ---
def camara(nombre, pos, mira, lente):
    d = bpy.data.cameras.new(nombre); d.lens = lente; d.clip_start = 0.02
    o = bpy.data.objects.new(nombre, d); scene.collection.objects.link(o); apunta(o, pos, mira)
    return o
camaras = {
    "1_ter":     camara("REF_cam_ter", (1.7, -3.6, 1.75), (0.1, 0.0, 1.0), 28),
    "2_frontal": camara("REF_cam_frontal", (0.0, -4.2, 1.35), (0.0, 0.0, 1.35), 32),
    "3_detalle": camara("REF_cam_detalle", (0.55, -1.25, 1.62), (0.0, 0.0, 1.45), 35),
    "4_alta":    camara("REF_cam_alta", (2.9, -3.0, 3.1), (0.0, -0.2, 0.9), 30),
}

r = scene.render
r.engine = 'CYCLES'; scene.cycles.samples = 48; scene.cycles.use_denoising = True
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
r.image_settings.file_format = 'PNG'
try:
    scene.view_settings.view_transform = 'AgX'
except Exception:
    pass

for nombre, cam in camaras.items():
    scene.camera = cam
    r.filepath = os.path.join(salida, f"{nombre}.png")
    bpy.ops.render.render(write_still=True)

# Misma toma TER solo con la luz propia de la viñeta (la referencia al 8 %): ¿su lámpara ilumina el rincón?
ventana.data.energy *= 0.08; relleno.data.energy *= 0.08
scene.camera = camaras["1_ter"]
r.filepath = os.path.join(salida, "5_ter_su_luz.png")
bpy.ops.render.render(write_still=True)

with open(os.path.join(salida, "stats.json"), "w") as f:
    json.dump({"triangulos": tris, "mallas": mallas, "materiales": sorted(mats), "luces_propias": luces,
               "materiales_emisivos": emisivos, "fuera_del_volumen": fuera,
               "gato_importado": bool(nuevos)}, f, ensure_ascii=False, indent=1)
print("COMPARACION_OK", salida, tris, "tris")
