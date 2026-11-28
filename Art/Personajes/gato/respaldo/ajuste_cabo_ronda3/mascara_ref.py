import sys, os, numpy as np
sys.path.insert(0, "/home/usuario/Projects/Game/Art/scripts")
import gato_accesorios as acc, personaje_base as base
S = os.path.dirname(os.path.abspath(__file__))
mk = acc._mascaras_ref()["bufanda"]
np.save(os.path.join(S, "mascara_bufanda.npy"), mk)
ref = base._leer(acc.REF_PNG)[:, :, :3]
img = ref.copy()
img[mk] = img[mk] * 0.4 + np.array([0, 0.9, 1.0]) * 0.6
base._guardar(img[440:880, 60:900], os.path.join(S, "mascara_bufanda.jpg"))
print(mk.sum())
