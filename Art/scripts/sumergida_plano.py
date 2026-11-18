#!/usr/bin/env python3
"""Tablas del plano de la Aldea Sumergida a partir del constructor de Unity.

    python3 Art/scripts/sumergida_plano.py            # tablas en Markdown, para PLANO-SUMERGIDA.md
    python3 Art/scripts/sumergida_plano.py px 535 890 0.78     # un píxel de la pintura (con su altura) → mundo
    python3 Art/scripts/sumergida_plano.py mundo -3.6 0.78 -14.3   # un punto del mundo → píxel de la pintura

Lee las pasarelas (SWalk) y plataformas (SArea) de SandboxBuilder.SumergidaPlano.cs, que es donde se definen
(en píxeles de la pintura y altura sobre el agua), y las pasa a metros con la misma cámara que SPx.
"""
import os
import re
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PLANO = os.path.join(RAIZ, "ElBosque", "Assets", "_Project", "Editor", "SandboxBuilder.SumergidaPlano.cs")

# Cámara adoptada para la pintura (SandboxBuilder.Sumergida.cs).
F, H0, ANCHO, CAM_H, FILA_ORIGEN = 5000.0, -1500.0, 1536.0, 38.1, 560.0
D0 = F * CAM_H / (FILA_ORIGEN - H0)


def mundo(px, py, h=0.0):
    d = F * (CAM_H - h) / (py - H0)
    return ((px - ANCHO / 2) * d / F, h, d - D0)


def pixel(x, y, z):
    d = z + D0
    return (ANCHO / 2 + F * x / d, H0 + F * (CAM_H - y) / d)


def numeros(texto):
    return [float(n.rstrip("f")) for n in re.findall(r"-?\d+(?:\.\d+)?f?", texto)]


def lee():
    fuente = open(PLANO, encoding="utf-8").read()
    pasarelas, plataformas = [], []
    for m in re.finditer(r'SWalk\("([^"]+)",\s*"([^"]+)",\s*([\d.]+)f?,(.*?)\);', fuente, re.S):
        n = numeros(m.group(4))
        pasarelas.append((m.group(1), m.group(2), float(m.group(3)), [tuple(n[i:i + 3]) for i in range(0, len(n), 3)]))
    for m in re.finditer(r'SArea\("([^"]+)",\s*"([^"]+)",\s*([\d.]+)f?,(.*?)\);', fuente, re.S):
        n = numeros(m.group(4))
        plataformas.append((m.group(1), m.group(2), float(m.group(3)), [tuple(n[i:i + 2]) for i in range(0, len(n), 2)]))
    return pasarelas, plataformas


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "px":
        v = [float(a) for a in sys.argv[2:]]
        x, y, z = mundo(v[0], v[1], v[2] if len(v) > 2 else 0.0)
        print(f"x {x:+.2f}  y {y:.2f}  z {z:+.2f}")
        return
    if len(sys.argv) > 1 and sys.argv[1] == "mundo":
        v = [float(a) for a in sys.argv[2:]]
        px, py = pixel(*v)
        print(f"px {px:.0f}  py {py:.0f}")
        return
    pasarelas, plataformas = lee()
    print("| Pasarela | Material | Ancho | Puntos del eje en el mundo (x, altura, z) |")
    print("|---|---|---|---|")
    for nombre, clase, ancho, pts in pasarelas:
        w = " → ".join("({:+.1f}, {:.2f}, {:+.1f})".format(*mundo(*p)) for p in pts)
        print(f"| {nombre} | {clase} | {ancho:g} | {w} |")
    print()
    print("| Plataforma | Material | Altura | Contorno en el mundo (x, z) |")
    print("|---|---|---|---|")
    for nombre, clase, alto, pts in plataformas:
        w = ", ".join("({:+.1f}, {:+.1f})".format(*[c for i, c in enumerate(mundo(p[0], p[1], alto)) if i != 1]) for p in pts)
        print(f"| {nombre} | {clase} | {alto:g} | {w} |")


if __name__ == "__main__":
    main()
