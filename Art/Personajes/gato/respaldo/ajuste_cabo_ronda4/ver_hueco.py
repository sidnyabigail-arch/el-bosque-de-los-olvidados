import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tramos4 as t4
m = t4.acc.cargar_medidas(); dat = t4.Datos(m)
p = t4.limitar(json.load(open(sys.argv[sys.argv.index("--") + 1])))
rojo, banda, A = t4.mascara(p, dat)
ref = t4.base._leer(t4.acc.REF_PNG)[:, :, :3]
x0, y0, x1, y1 = t4.VENT
img = ref[y0:y1, x0:x1].copy() * 0.6
img[rojo] = img[rojo] * 0.5 + np.array([0.2, 0.5, 1.0]) * 0.5
img[dat.zona_hueco & ~rojo] = (1.0, 1.0, 0.0)
img[dat.ref & ~rojo & ~dat.zona_hueco] = (1.0, 0.2, 0.2)
t4.base._guardar(np.repeat(np.repeat(img, 2, 0), 2, 1)[160:560, 380:800], os.path.abspath(sys.argv[-1]))
print("hueco px", int((dat.zona_hueco & ~rojo).sum()), "de", int(dat.zona_hueco.sum()))
