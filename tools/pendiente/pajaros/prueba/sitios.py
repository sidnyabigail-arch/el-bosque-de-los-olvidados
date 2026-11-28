#!/usr/bin/env python3
"""Comprueba sitios de pájaros contra los datos de inspecciona.cs y mapa.py (sin Unity).

sitios.py <datos> <zona> <sitios.txt>
  sitios.txt: líneas «etiqueta x z [pieza]» (pieza = sobre qué se posa; sin ella, en el suelo).
  Por sitio dice: si su casilla choca a la altura del gato, a qué distancia queda la casilla pisable unida más cercana (el
  gato tiene que poder llegar a menos de ~2,5 m para que huya), la distancia al centro del sendero, las matas que lo
  taparían (hierba, helecho, arbusto, lupino… cuya caja, al 80 %, quede a menos de 0,1 m) y las piezas que tiene debajo.
"""
import math
import sys

datos, zona, fichero = sys.argv[1:4]
TALL = {"Hierba_A", "Hierba_B", "Hierba_C", "Helecho_A", "Helecho_B", "Arbusto_Verde_A", "Arbusto_Verde_B", "Arbusto", "Lupino_A",
        "Lupino_B", "Mata", "Flores_Violetas", "Flores_Blancas", "Juncos", "Seta_A", "Seta_B", "Setas"}

grid = {}
with open(f"{datos}/rejilla_{zona}.txt") as f:
    for line in f:
        if line.startswith("#"):
            continue
        p = line.split()
        if p[2] == "-":
            continue
        grid[(round(float(p[0]) * 2), round(float(p[1]) * 2))] = p
walk = []
with open(f"{datos}/pisable_{zona}.txt") as f:
    for line in f:
        x, z, _ = line.split()
        walk.append((float(x), float(z)))
pieces = []
with open(f"{datos}/piezas_{zona}.txt") as f:
    for line in f:
        if line.startswith("#"):
            continue
        name, parent, c, y, s, col = [t.strip() for t in line.split(" | ")]
        cx, cz = map(float, c.split())
        y0, y1 = map(float, y.split())
        sx, sz = map(float, s.split())
        pieces.append((name, parent, cx, cz, y0, y1, sx, sz, col == "1"))
spine = []
with open(f"{datos}/puntos.txt") as f:
    for line in f:
        if line.startswith("espina"):
            for t in line.split("]")[1].split():
                a, b = t.split(",")
                spine.append((float(a), float(b)))


def seg_dist(px, pz, line):
    best = 1e9
    for (ax, az), (bx, bz) in zip(line, line[1:]):
        dx, dz = bx - ax, bz - az
        t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / max(dx * dx + dz * dz, 1e-6)))
        best = min(best, math.hypot(px - (ax + dx * t), pz - (az + dz * t)))
    return best


with open(fichero) as f:
    for line in f:
        p = line.split()
        if len(p) < 3 or line.startswith("#"):
            continue
        label, x, z = p[0], float(p[1]), float(p[2])
        perch = p[3] if len(p) > 3 else None
        cell = grid.get((round(x * 2), round(z * 2)))
        blocked = cell[4] == "1" and cell[6] != "Gato" if cell else None
        near = min(math.hypot(x - wx, z - wz) for wx, wz in walk)
        tufts = sorted({n for (n, _, cx, cz, y0, y1, sx, sz, _) in pieces if n in TALL and y1 - y0 > 0.18
                        and abs(x - cx) < sx * 0.4 + 0.1 and abs(z - cz) < sz * 0.4 + 0.1})
        under = [(n, round(y1, 2), c) for (n, _, cx, cz, y0, y1, sx, sz, c) in pieces if n not in TALL
                 and abs(x - cx) < sx / 2 and abs(z - cz) < sz / 2 and y1 - y0 < 2.5 and not n.startswith(("Pajaro", "Sendero", "Suelo"))]
        out = f"{label:5} ({x:6.1f}, {z:7.1f}) {'sobre ' + perch if perch else 'suelo':22}"
        out += f" choca:{'SÍ ' + cell[6] if blocked else 'no'}  pisable a {near:.1f} m"
        if spine and zona == "sendero":
            out += f"  sendero a {seg_dist(x, z, spine):.1f} m"
        if tufts:
            out += f"  MATAS: {','.join(tufts)}"
        if under:
            out += f"  debajo: {under}"
        print(out)
