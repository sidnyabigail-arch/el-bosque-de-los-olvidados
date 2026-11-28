"""Primer plano del extremo del cabo desde la cámara de la ilustración (4×), para ver el bordado."""
import json, os, sys
import bpy
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/usuario/Projects/Game/Art/scripts"); sys.path.insert(0, D)
import gato_accesorios as acc, personaje_base as base, tramos4 as t4
args = base.argumentos()
with open(args[0]) as fh:
    acc.CABO_LARGO = t4.a_cabo(t4.limitar(json.load(fh)))
if len(args) > 2:
    exec(args[2])
import tempfile
acc.TEXTURA_PUNTO = os.path.join(tempfile.gettempdir(), "_punto_dev.png"); acc.textura_punto(ruta=acc.TEXTURA_PUNTO)
base.escena_vacia(); m = acc.cargar_medidas()
rig, malla = acc.cargar_gato_blend(acc.blend_gato_mas_nuevo()); base.reposo_rig(rig); acc.quitar_accesorios(malla)
apoyo = acc.cuerpo_apoyo(malla); apoyo.hide_render = True
objs = acc.accesorios(m, acc.Cuerpo([apoyo])); acc.montar(rig, list(objs.values()), acc.huesos_accesorios(m))
estudio = base.Estudio(luz=acc.LUZ_COMPARAR[0])
bpy.data.worlds["Estudio"].node_tree.nodes["Background"].inputs["Strength"].default_value = acc.LUZ_COMPARAR[1]
cam = m["referencia"]["camara"]; acc.poner_pose_ref(rig, m, cam)
zona = [int(x) for x in os.environ.get("ZONA", "100,580,260,220").split(",")]
r = acc._render_zona(estudio, cam, D, *zona, 4, (120, 112, 128))
ref = base._leer(acc.REF_PNG)[:, :, :3]
import numpy as np
x, y, w, h = zona
a = np.repeat(np.repeat(ref[y:y + h, x:x + w], 4, axis=0), 4, axis=1)
r = np.concatenate([a, r], axis=1)
base._guardar(r, args[1])
