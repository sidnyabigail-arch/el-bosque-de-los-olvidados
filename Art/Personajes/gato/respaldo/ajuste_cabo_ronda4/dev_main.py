"""Como el main de gato_accesorios.py, pero con cambios en caliente (JSON: {"BUF": {...}, "cabo": params de
tramos4}) y la textura en el scratchpad. Uso:
  blender -b --factory-startup --python dev_main.py -- <carpeta> [cambios.json] [todo]
"""
import json
import os
import sys

import bpy

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/usuario/Projects/Game/Art/scripts")
sys.path.insert(0, D)
import gato_accesorios as acc  # noqa: E402
import personaje_base as base  # noqa: E402

args = base.argumentos()
carpeta = args[0]
cambios = {}
if len(args) > 1 and args[1].endswith(".json"):
    with open(args[1]) as fh:
        cambios = json.load(fh)
for nombre, v in cambios.get("BUF", {}).items():
    acc.BUF[nombre].update({k: tuple(x) if isinstance(x, list) else x for k, x in v.items()})
if "cabo" in cambios:
    import tramos4 as t4
    with open(cambios["cabo"]) as fh:
        acc.CABO_LARGO = t4.a_cabo(t4.limitar(json.load(fh)))
for k, v in cambios.get("globales", {}).items():
    setattr(acc, k, v)
import tempfile
acc.TEXTURA_PUNTO = os.path.join(tempfile.gettempdir(), "_punto_dev.png")
acc.textura_punto(ruta=acc.TEXTURA_PUNTO)
base.escena_vacia()
m = acc.cargar_medidas()
acc.m_global = m
rig, malla = acc.cargar_gato_blend(acc.blend_gato_mas_nuevo())
base.reposo_rig(rig)
acc.quitar_accesorios(malla)
apoyo = acc.cuerpo_apoyo(malla)
apoyo.hide_render = True
objs = acc.accesorios(m, acc.Cuerpo([apoyo]))
acc.montar(rig, list(objs.values()), acc.huesos_accesorios(m))
estudio = base.Estudio(luz=acc.LUZ_COMPARAR[0])
bpy.data.worlds["Estudio"].node_tree.nodes["Background"].inputs["Strength"].default_value = acc.LUZ_COMPARAR[1]
ev = bpy.context.scene.eevee
ev.use_raytracing = True
ev.use_fast_gi = True
ev.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
ev.fast_gi_distance = 0.12
cam = m["referencia"]["camara"]
if "luzarriba" in args:
    import math
    _cr = acc.camara_ref
    def _cr2(estudio_, cam_, escala=1):
        ob = _cr(estudio_, cam_, escala)
        g = math.radians(cam_["giro"])
        estudio_.luces[0].rotation_euler = (math.radians(35), 0, math.radians(200) + g)
        estudio_.luces[1].rotation_euler = (math.radians(60), 0, math.radians(-20) + g)
        return ob
    acc.camara_ref = _cr2
os.makedirs(carpeta, exist_ok=True)
acc.poner_pose_ref(rig, m, cam)
acc.colgar_campanita(rig)
_mm = acc._mascaras
def _mm2(objs_, man_, carp_):
    out = _mm(objs_, man_, carp_)
    import numpy as np
    ref = acc._mascaras_ref()["bufanda"]
    mk = out["bufanda"]
    img = np.zeros(ref.shape + (3,), dtype=np.float32)
    img[ref & mk] = 0.8
    img[ref & ~mk] = (1.0, 0.2, 0.2)
    img[mk & ~ref] = (0.2, 0.6, 1.0)
    base._guardar(img[440:880, 60:900], os.path.join(carp_, "dif_bufanda.png"), "PNG")
    return out
acc._mascaras = _mm2
acc.comparar(objs, malla, carpeta, estudio, cam)
if "todo" in args:
    acc.vistas_montado(objs, malla, rig, carpeta, estudio, cam)
    acc.vista_juego(objs, malla, rig, carpeta, estudio)
    acc.vista_primer_plano(rig, carpeta, estudio)
    acc.prueba_pesos(rig, carpeta, estudio)
if "cuello" in args:
    import numpy as np
    fondo = (120, 112, 128)
    x, y, w, h = 425, 440, 460, 240
    r = acc._render_zona(estudio, cam, carpeta, x, y, w, h, 3, fondo)
    ref = base._leer(acc.REF_PNG)[:, :, :3]
    a = np.repeat(np.repeat(ref[y:y + h, x:x + w], 3, axis=0), 3, axis=1)
    fila1 = np.concatenate([a, r], axis=1)
    base.reposo_rig(rig)
    bpy.context.scene.camera = estudio.cam
    vs = []
    for i, (giro, elev) in enumerate(((0.0, 6.0), (-90.0, 6.0), (90.0, 6.0), (180.0, 6.0))):
        ruta = os.path.join(carpeta, f"_c{i}.png")
        estudio.vista(ruta, 690, 520, 2600, centro=(0.0, 0.0), suelo_px=520 // 2 + int(0.47 * 2600), giro=giro, elevacion=elev)
        vs.append(base._sobre_fondo(base._leer(ruta), fondo))
        os.remove(ruta)
    fila2 = np.concatenate(vs, axis=1)
    W = max(fila1.shape[1], fila2.shape[1])
    def pad(f):
        return np.concatenate([f, np.ones((f.shape[0], W - f.shape[1], 3), dtype=np.float32) * 0.2], axis=1) if f.shape[1] < W else f[:, :W]
    base._guardar(np.concatenate([pad(fila1), pad(fila2)], axis=0), os.path.join(carpeta, "cuello_dev.jpg"))
