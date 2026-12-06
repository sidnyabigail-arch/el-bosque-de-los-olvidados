"""Desde la raíz del proyecto: blender -b -P parpados.py -- <carpeta de salida> [carpeta para las vistas]."""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path.cwd() / "Art/scripts"))
import gato_tripo_textura as atlas

dest, *preview = [Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:]]
bpy.ops.wm.open_mainfile(filepath=atlas.BLEND, load_ui=False)
cat = bpy.data.objects["Gato_Malla"]
tex = atlas.Texeles(cat.data)
original = Path.cwd()/"ElBosque/Assets/_Project/Art/Textures/Personajes/gato_tripo_color_neutro.png"
img = atlas.gt._leer_imagen(str(original))[:,:,:3].copy()
rgb = img[tex.cubierto].copy()
x, y, z = tex.pos.T
for (cx, cz), (rx, rz) in atlas.OJOS:
    u, v = (x-cx)/rx, (z-cz)/rz
    r = np.hypot(u/1.08,(v-.07)/.85)
    face = y < -.036
    # El borde superior toma el pelo de la frente. Una línea continua repite la curvatura e inclinación del ojo.
    mask = (1-np.clip((r-1.00)/.14,0,1))*face
    angular = np.sign(cx)*u
    ring = (r>1.13)&(r<1.36)&(v>.1)&face
    coat = np.median(rgb[ring], axis=0)
    grain = .005*np.sin(24*u + 5*v + 5*np.sin(4*v)) + .004*np.sin(28*u-9*v)
    lid = coat[None,:] + (.015*np.maximum(0,1-r*r) + grain)[:,None]*[.90,.73,1]
    line = -.13 + .26*u*u + .08*angular
    taper = np.clip((1-np.abs(u))/.25,0,1)
    crease = np.exp(-((v-line)/(.025+.040*taper))**2)*taper
    rim = np.exp(-((v-line+.13)/.09)**2)*taper
    lid += rim[:,None]*[.035,.024,.036]
    lid = lid*(1-crease[:,None]) + np.array([.10,.062,.09])*crease[:,None]
    rgb = rgb*(1-mask[:,None]) + lid*mask[:,None]
img[tex.cubierto] = rgb
# Dilatar el color por las islas estrechas también evita que el mipmap devuelva pigmento del iris.
img, _, _ = atlas.rellenar(img, tex.cubierto)
dest.mkdir(parents=True, exist_ok=True)
out = dest/"GatoDormido.png"
atlas._guardar(img, str(out))
if preview:
    r = atlas.Render(cat,bpy.data.objects["Gato"])
    for source,label in [(original,"despierto"),(out,"dormido")]:
        r.materiales(label,str(source))
        r.vista(str(preview[0]/(label+".png")),r.mats[label][1],8,3,(440,360),1080,(0,-.04,.657),False,False,False)
