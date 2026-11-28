"""Pasa los parámetros de un ajuste de tramos4.py al bloque CABO_LARGO de gato_accesorios.py (número de tramos libre).
Uso: python3 a_modulo4.py <params.json>"""
import json
import sys

p = json.load(open(sys.argv[1]))
mod = "/home/usuario/Projects/Game/Art/scripts/gato_accesorios.py"
s = open(mod).read()
orden = p.get("orden", ["raiz", "lomo", "pliegue", "caida"])


def r(x, n=1):
    return round(float(x), n)


filas = []
for i, t in enumerate(orden):
    pre = '    "tramos": (' if i == 0 else '               '
    fin = ")," if i == len(orden) - 1 else ","
    filas.append(f'{pre}("{t}", {r(p["l_" + t], 3)}, {r(p["f_" + t])}, {r(p["t_" + t])}, {r(p["g_" + t])}, '
                 f'{r(p.get("p_" + t, 0))}){fin}')
bloque = (f'CABO_LARGO = {{\n'
          f'    "px": {r(p["px"])}, "py": {r(p["py"])}, "prof": {r(p["prof"], 3)}, "guinada": {r(p["yaw"])}, '
          f'"cabeceo": {r(p["pitch"])}, "alabeo": {r(p["roll"])},\n'
          f'    "rampa": {r(p["rampa"], 3)}, "rampa_sesgo": {r(p["rampa_p"], 3)}, "ancho": ({r(p["a0"], 3)}, 0.136), '
          f'"grueso": (0.0155, 0.0140),\n'
          f'    # (nombre, largo m, flexión °, torsión °, en el plano °, sesgo °)\n'
          + "\n".join(filas) + "\n}\n")
a = s.index("CABO_LARGO = {")
b = s.index("\n}\n", a) + 3
s = s[:a] + bloque + s[b:]
open(mod, "w").write(s)
print(bloque)
