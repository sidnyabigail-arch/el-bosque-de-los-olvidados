"""IoU de la bufanda por zonas (cabo, flecos, cuello, hombro izquierdo) contra la máscara roja de la ilustración.
Uso: blender -b --python iou_zonas.py -- <carpeta_del_modulo>"""
import os
import sys

import numpy as np

carpeta = sys.argv[sys.argv.index("--") + 1]
sys.path.insert(0, "/home/usuario/Projects/Game/Art/scripts")
sys.path.insert(0, carpeta)
import gato_accesorios as acc  # noqa: E402
import personaje_base as base  # noqa: E402

D = os.path.dirname(os.path.abspath(__file__))
base.escena_vacia()
m = acc.cargar_medidas()
acc.m_global = m
rig, malla = acc.cargar_gato_blend(os.path.join("/home/usuario/Projects/Game", m["blend_maniqui"]))
base.reposo_rig(rig)
objs = acc.accesorios(m, acc.Cuerpo([malla]))
acc.montar(rig, list(objs.values()), acc.huesos_accesorios(m))
estudio = base.Estudio(luz=acc.LUZ_COMPARAR[0])
cam = m["referencia"]["camara"]
acc.poner_pose(rig, m["referencia"].get("pose", []), cam)
acc.colgar_campanita(rig)
acc.camara_ref(estudio, cam, 1)
mod = acc._mascaras(objs, malla, D)["bufanda"]
ref = acc._mascaras_ref()["bufanda"]
H, W = ref.shape
yy, xx = np.mgrid[0:H, 0:W]
linea = 724 + (xx - 118) * (780 - 724) / (293 - 118)
zonas = {
    "cabo (x<455, sin flecos)": (xx < 455) & (yy < linea + 3),
    "flecos": (xx < 330) & (yy >= linea + 3),
    "cuello (455..790)": (xx >= 455) & (xx < 790),
    "hombro izq (x>=790)": xx >= 790,
}
for n, z in zonas.items():
    a, b = mod & z, ref & z
    print(f"[zona] {n}: IoU {(a & b).sum() / max((a | b).sum(), 1):.3f}  modelo {a.sum()} px, ilustración {b.sum()} px")
