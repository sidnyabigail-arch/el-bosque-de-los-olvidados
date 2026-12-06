"""Crea el gesto de Embate sobre el esqueleto del Conservador y exporta sólo la animación.

Abrir conservador_sandbox_v4.blend en Blender y pasar tras -- la fuente .blend y el FBX de destino.
"""
from math import cos, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector


def rotacion(flexion, ladeo, torsion):
    return (Quaternion((0, 0, 1), radians(torsion)) @ Quaternion((0, 1, 0), radians(ladeo))
            @ Quaternion((1, 0, 0), radians(flexion)))


def local(nombre, giro, padre):
    ejes = rig.data.bones[nombre].matrix_local.to_quaternion()
    return ejes.inverted() @ padre.inverted() @ giro @ ejes


def colocar_hueso(nombre, giro, padre, frame):
    h = rig.pose.bones[nombre]
    q = local(nombre, giro, padre)
    if nombre in ultima:
        q.make_compatible(ultima[nombre])
    ultima[nombre] = q.copy()
    h.rotation_quaternion = q
    h.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=nombre)


def apuntar(nombre, altura, rumbo, lado):
    altura, rumbo = radians(altura), radians(rumbo)
    vector = Vector((lado * cos(rumbo) * cos(altura), -sin(rumbo) * cos(altura), sin(altura)))
    h = rig.data.bones[nombre]
    return (h.tail_local - h.head_local).normalized().rotation_difference(vector), vector


def brazo(sufijo, medidas, pecho, frame):
    # Las direcciones de los dos tramos se expresan en el espacio del modelo para dibujar la silueta.
    signo = -1 if sufijo == "D" else 1
    alto, azimut, alto_codo, azimut_codo, pulso = medidas
    h, c, m = (n + "_" + sufijo for n in ("Brazo", "Antebrazo", "Mano"))
    hombro, _ = apuntar(h, alto, azimut, signo)
    codo, eje = apuntar(c, alto_codo, azimut_codo, signo)
    colocar_hueso(h, hombro, pecho, frame)
    colocar_hueso(c, codo, hombro, frame)
    colocar_hueso(m, Quaternion(eje, radians(signo * pulso)) @ codo, codo, frame)


def traslado(nombre, vector, frame):
    h = rig.pose.bones[nombre]
    h.location = h.bone.matrix_local.to_quaternion().inverted() @ vector
    h.keyframe_insert(data_path="location", frame=frame, group=nombre)


def pose(frame, cola, cuerpo, rostro, derecha, izquierda, retroceso, compresion):
    base, pecho, cabeza = (rotacion(*angulos) for angulos in (cola, cuerpo, rostro))
    colocar_hueso("Base", base, Quaternion(), frame)
    colocar_hueso("Torso", pecho, base, frame)
    colocar_hueso("Cabeza", cabeza, pecho, frame)
    # La falda pivota sobre el extremo de raíz que se apoya en el suelo, incluso en el contrapeso.
    apoyo = min((base @ p).z for p in ruedo)
    traslado("Base", Vector((0, retroceso, -apoyo + cota_original)), frame)
    # El torso puede recogerse dentro de la falda sin alterar el tamaño de la máscara ni de las manos.
    traslado("Torso", base.inverted() @ Vector((0, 0, -compresion)), frame)
    brazo("D", derecha, pecho, frame)
    brazo("I", izquierda, pecho, frame)


fuente, fbx = (Path(s).resolve() for s in sys.argv[sys.argv.index("--") + 1:])
for out in (fuente, fbx):
    out.parent.mkdir(parents=True, exist_ok=True)
escena = bpy.context.scene
rig = next(o for o in escena.objects if o.type == "ARMATURE")
malla = next(o for o in escena.objects if o.type == "MESH")
rig.animation_data.action = None
for act in list(bpy.data.actions):
    bpy.data.actions.remove(act)
for h in rig.pose.bones:
    h.matrix_basis = Matrix.Identity(4)
    h.rotation_mode = "QUATERNION"
accion = bpy.data.actions.new("Embate")
accion.use_fake_user = True
rig.animation_data.action = accion
ultima = {}
ruedo = [v.co.copy() for v in malla.data.vertices if v.co.z < .28]
cota_original = min(p.z for p in ruedo)
D, I = (-54,18,-64,48,-10), (-49,25,-50,66,6)
# Cada pose contiene los ejes de la falda, el pecho y la mirada, los brazos, y el apoyo del peso.
# La máscara se mantiene dirigida al carril mientras el sello y los hombros se enroscan y desenroscan.
poses = [
    (1,  (0,0,0),    (0,0,0),     (0,0,0),     D, I,                                       0, 0),
    (5,  (-3,1,-5),  (-9,-2,-9),  (5,-2,4),    (-41,-8,-50,22,6), (-48,36,-46,74,9),       .06, .04),
    (11, (-5,-3,-8), (12,-11,-31),(9,-5,3),    (-27,-34,-28,-12,20), (-49,54,-34,96,-18),  .16, .22),
    (16, (-6,-5,-9), (23,-18,-37),(16,-9,4),   (-19,-42,-20,-18,30), (-58,64,-38,113,-26), .22, .32),
    (19, (-4,-4,-8), (28,-20,-29),(18,-7,2),   (-19,-50,-23,-30,24), (-58,73,-45,108,-22), .19, .35),
    (21, (16,-2,-4), (46,-14,-11),(29,-7,-5),   (-20,7,-49,42,-7), (-8,-49,-8,-44,28),      .25, .28),
    (24, (39,-4,3),  (59,-11,5),  (43,-6,-6),  (-39,28,-67,62,4), (4,-71,20,-61,30),       .72, .23),
    (28, (46,-4,3),  (60,-9,5),  (46,-5,-6),  (-46,34,-62,64,8), (11,-78,27,-65,40),     .87, .25),
    (33, (40,-3,4),  (54,-7,12),  (36,-2,-8),  (-54,42,-61,68,8), (7,-72,21,-56,35),      .75, .22),
    (36, (23,6,8),  (35,10,23),  (22,4,-8),   (-43,52,-33,63,4), (-19,-24,-5,-1,18),       .34, .18),
    (40, (-8,6,7),   (-13,6,19),  (1,2,-4),    (-14,45,0,74,22), (-23,4,-9,28,10),        -.06, .20),
    (43, (-10,1,0),  (-7,-1,7),   (4,0,1),     (-24,36,-21,62,12), (-34,11,-30,37,8),     -.03, .09),
    (46, (3,-2,-3),  (4,-2,-3),   (-2,0,0),    (-48,19,-49,46,-5), (-47,22,-47,59,5),       .02, .02),
    (49, (0,0,0),    (0,0,0),     (0,0,0),     D, I,                                       0, 0),
]
for p in poses:
    pose(*p)
for curva in accion.layers[0].strips[0].channelbags[0].fcurves:
    for k in curva.keyframe_points:
        k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
# Cambia el pétalo que toca el firme durante la frenada. Interpolar la altura entre
# dos apoyos distintos dejaría un fotograma suspendido. Hornear esa altura, no la carrera.
base = rig.pose.bones["Base"]
arriba_local = base.bone.matrix_local.to_quaternion().inverted() @ Vector((0, 0, 1))
apoyos = []
for frame in range(1, 50):
    escena.frame_set(frame)
    evaluada = malla.evaluated_get(bpy.context.evaluated_depsgraph_get())
    suelo = min(v.co.z for v in evaluada.data.vertices)
    apoyos.append(base.location.copy() + (cota_original - suelo) * arriba_local)
for frame, apoyo in enumerate(apoyos, 1):
    base.location = apoyo
    base.keyframe_insert(data_path="location", frame=frame, group="Base")

escena.render.fps = 30
escena.frame_start, escena.frame_end = 1, 49
for nombre, f in (("Preparar",1),("Despegar",19),("Morder la piedra",33),("Llegar",40),("Asentar",49)):
    escena.timeline_markers.new(nombre, frame=f)
escena.frame_set(1)
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.fbx(
    filepath=str(fbx), use_selection=True, object_types={"ARMATURE"}, add_leaf_bones=False,
    axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_ALL",
    bake_anim_use_nla_strips=False, bake_anim_use_all_actions=True,
    bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0, path_mode="STRIP")

# Guardar el rig con el modelo texturado de referencia para retocar el gesto en Blender.
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        vista = area.spaces.active
        vista.overlay.show_overlays = False
        vista.shading.color_type = "TEXTURE"
        vista.region_3d.view_rotation = Vector((6, 4, -3.8)).to_track_quat("-Z","Y")
        vista.region_3d.view_location = (0, -.22, 1.35)
        vista.region_3d.view_distance = 5.45
        vista.region_3d.view_perspective = "ORTHO"
escena.frame_set(27)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(fuente), compress=True)
