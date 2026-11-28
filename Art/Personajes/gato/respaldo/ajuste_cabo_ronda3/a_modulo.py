"""Pasa los parámetros del prototipo (tramos.py) al bloque CABO_LARGO de gato_accesorios.py."""
import json
import re
import sys

p = json.load(open(sys.argv[1]))
mod = "/home/usuario/Projects/Game/Art/scripts/gato_accesorios.py"
s = open(mod).read()


def r(x, n=1):
    return round(float(x), n)


bloque = f'''CABO_LARGO = {{
    "px": {r(p["px"])}, "py": {r(p["py"])}, "prof": {r(p["prof"], 3)}, "guinada": {r(p["yaw"])}, "cabeceo": {r(p["pitch"])}, "alabeo": {r(p["roll"])},
    "rampa": {r(p["rampa"], 3)}, "rampa_sesgo": {r(p["rampa_p"], 3)}, "ancho": (0.112, 0.136), "grueso": (0.0155, 0.0140),
    # (nombre, largo m, flexión °, torsión °, en el plano °, sesgo °)
    "tramos": (("raiz", {r(p["l_raiz"], 3)}, {r(p["f_raiz"])}, {r(p["t_raiz"])}, {r(p["g_raiz"])}, {r(p.get("p_raiz", 0))}),
               ("lomo", {r(p["l_lomo"], 3)}, {r(p["f_lomo"])}, {r(p["t_lomo"])}, {r(p["g_lomo"])}, {r(p.get("p_lomo", 0))}),
               ("pliegue", {r(p["l_pliegue"], 3)}, {r(p["f_pliegue"])}, {r(p["t_pliegue"])}, {r(p["g_pliegue"])}, {r(p.get("p_pliegue", 0))}),
               ("caida", {r(p["l_caida"], 3)}, {r(p["f_caida"])}, {r(p["t_caida"])}, {r(p["g_caida"])}, {r(p.get("p_caida", 0))})),
}}
'''
a = s.index("CABO_LARGO = {")
b = s.index("\n}\n", a) + 3
s = s[:a] + bloque + s[b:]
open(mod, "w").write(s)
print(bloque)
