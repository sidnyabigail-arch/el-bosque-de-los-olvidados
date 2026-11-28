#!/usr/bin/env python3
"""Mapa de colocación de los pájaros: la vista cenital de inspecciona.cs con lo pisable encima.

mapa.py <datos> <zona> <x0> <z0> <x1> <z1> <salida.png> [puntos.txt]
  Lee rejilla_<zona>.txt (cada 0,5 m) y cenital_<zona>_suelo.png (8 px/m, norte arriba) de <datos>. Pisable = sin choque a la
  altura del gato y unido por pasos de menos de 0,45 m de desnivel a donde aparece el gato (sendero) o a la plaza (aldea).
  Pinta en verde claro lo pisable, en rojo lo que choca, una cuadrícula cada 5 m con rótulos cada 10 m y, si se da
  puntos.txt (líneas «etiqueta x z [color]»), cada punto con su etiqueta. Solo usa la biblioteca estándar y magick.
"""
import os
import subprocess
import sys
from collections import deque

datos, zona = sys.argv[1], sys.argv[2]
x0, z0, x1, z1 = map(float, sys.argv[3:7])
salida = sys.argv[7]
puntos = sys.argv[8] if len(sys.argv) > 8 else None
PPM = 8.0
STEP = 0.5

cells = {}
with open(os.path.join(datos, f"rejilla_{zona}.txt")) as f:
    for line in f:
        if line.startswith("#"):
            continue
        p = line.split()
        if p[2] == "-":
            continue
        x, z = round(float(p[0]) * 2), round(float(p[1]) * 2)
        # El propio gato (su CharacterController) no cuenta: ni como obstáculo ni como suelo.
        stand = float(p[2]) if p[5] == "Gato" else float(p[3])
        cells[(x, z)] = (stand, p[4] == "1" and p[6] != "Gato", p[5], p[6])

start = (round(21.5 * 2), round(-140.5 * 2)) if zona == "sendero" else (round(-2 * 2), round(-15 * 2))
seen = {start}
queue = deque([start])
while queue:
    c = queue.popleft()
    y = cells[c][0]
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        n = (c[0] + d[0], c[1] + d[1])
        if n in seen or n not in cells:
            continue
        ny, blocked = cells[n][0], cells[n][1]
        if blocked or abs(ny - y) > 0.45:
            continue
        seen.add(n)
        queue.append(n)

with open(os.path.join(datos, f"pisable_{zona}.txt"), "w") as f:
    for c in sorted(seen):
        f.write(f"{c[0] / 2:.1f} {c[1] / 2:.1f} {cells[c][0]:.2f}\n")

w, h = int(round((x1 - x0) * PPM)), int(round((z1 - z0) * PPM))
img = bytearray(w * h * 4)
cell_px = int(STEP * PPM)
for (cx, cz), (y, blocked, _, _) in cells.items():
    if (cx, cz) in seen:
        rgba = (150, 255, 150, 70)
    elif blocked:
        rgba = (255, 60, 60, 60)
    else:
        continue
    px = int(round((cx / 2 - x0) * PPM - cell_px / 2))
    pz = int(round((z1 - cz / 2) * PPM - cell_px / 2))
    for yy in range(max(pz, 0), min(pz + cell_px, h)):
        for xx in range(max(px, 0), min(px + cell_px, w)):
            i = (yy * w + xx) * 4
            img[i:i + 4] = bytes(rgba)
raw = salida + ".rgba"
with open(raw, "wb") as f:
    f.write(img)

draw = []
gx = int(x0 // 5 * 5)
while gx <= x1:
    px = (gx - x0) * PPM
    color = "rgba(255,255,255,0.55)" if gx % 10 == 0 else "rgba(255,255,255,0.22)"
    draw += ["-stroke", color, "-draw", f"line {px:.0f},0 {px:.0f},{h}"]
    if gx % 10 == 0:
        draw += ["-stroke", "none", "-fill", "white", "-pointsize", "13", "-draw", f"text {px + 2:.0f},12 '{gx}'"]
    gx += 5
gz = int(z0 // 5 * 5)
while gz <= z1:
    pz = (z1 - gz) * PPM
    color = "rgba(255,255,255,0.55)" if gz % 10 == 0 else "rgba(255,255,255,0.22)"
    draw += ["-stroke", color, "-draw", f"line 0,{pz:.0f} {w},{pz:.0f}"]
    if gz % 10 == 0:
        draw += ["-stroke", "none", "-fill", "white", "-pointsize", "13", "-draw", f"text 2,{pz - 2:.0f} '{gz}'"]
    gz += 5
if puntos:
    with open(puntos) as f:
        for line in f:
            p = line.split()
            if len(p) < 3 or line.startswith("#"):
                continue
            label, x, z = p[0], float(p[1]), float(p[2])
            color = p[3] if len(p) > 3 else "yellow"
            px, pz = (x - x0) * PPM, (z1 - z) * PPM
            draw += ["-stroke", "black", "-strokewidth", "1", "-fill", color, "-draw", f"circle {px:.0f},{pz:.0f} {px + 4:.0f},{pz:.0f}"]
            if label != "-":
                draw += ["-stroke", "none", "-fill", color, "-pointsize", "14", "-draw", f"text {px + 6:.0f},{pz - 4:.0f} '{label}'"]
base = os.path.join(datos, f"cenital_{zona}_suelo.png")
subprocess.run(["magick", base, "(", "-size", f"{w}x{h}", "-depth", "8", f"rgba:{raw}", ")", "-compose", "over", "-composite"] + draw + [salida], check=True)
os.remove(raw)
print(f"{salida}: {len(seen)} casillas pisables unidas ({len(seen) * STEP * STEP:.0f} m²)")
