#!/usr/bin/env python3
"""Texturas pintadas y repetibles del Pantano del Olvido.

La paleta se tomó de muestras de `03-pantano-olvido.png`: agua teal, madera húmeda, piedra azul gris,
musgo oliva, corteza casi negra, juncos azulados y violetas en la copa. Se generan sin dependencias externas
y se proyectan en Unity mediante `Dibujo.shader`.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from texturas_concepto import azar, fbm, guardar_png, gamma, lineal, a_bytes  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "ElBosque", "Assets", "_Project", "Art", "Textures", "Pantano")
N = 256

PALETTE = {
    # Extremos medidos en las muestras de RECOMENDACIONES-PANTANO.md.
    "Agua": ((18, 77, 91), (46, 132, 137)),
    "Madera": ((52, 58, 60), (191, 133, 115)),
    "Piedra": ((52, 73, 87), (136, 146, 170)),
    "Musgo": ((64, 64, 42), (123, 116, 49)),
    "Corteza": ((42, 33, 37), (137, 114, 79)),
    "Juncos": ((46, 73, 78), (116, 143, 133)),
    "Fango": ((27, 44, 45), (70, 78, 71)),
    "Hierba": ((38, 63, 51), (104, 119, 68)),
    "TierraIsla": ((50, 46, 38), (120, 100, 64)),
    "Raiz": ((122, 116, 105), (224, 215, 191)),
    "Mascara": ((69, 52, 55), (175, 135, 125)),
    "MaderaClara": ((93, 51, 31), (194, 128, 72)),
}


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def make(kind):
    dark, light = PALETTE[kind]
    field = fbm(N, 1200 + len(kind) * 19, [(N * 0.9, 0.65), (N * 2.8, 0.35)])
    rows = []
    for y in range(N):
        row = bytearray(3 * N)
        for x in range(N):
            i = y * N + x
            n = field[i]
            if kind == "Agua":
                wave = 0.5 + 0.5 * math.sin(x * 0.11 + math.sin(y * 0.045) * 2.0)
                t = 0.28 + 0.55 * n + 0.12 * wave
                if y % 37 in (0, 1): t += 0.15
            elif kind == "Madera" or kind == "MaderaClara":
                # Tablas dibujadas: juntas quebradas, vetas largas y nudos discretos.
                grain = 0.5 + 0.5 * math.sin(y * 0.16 + math.sin(x * 0.03) * 2.5)
                seam = 0.16 if y % 38 < 2 or (x + (y // 38) * 13) % 71 < 2 else 0.0
                knot = 0.12 if ((x - 29) ** 2 + (y - 171) ** 2) % 997 < 18 else 0.0
                t = 0.16 + 0.56 * n + 0.22 * grain - seam + knot
            elif kind == "Piedra" or kind == "Mascara":
                cell = ((x // 32 + (y // 28) * 7) % 5) * 0.045
                t = 0.20 + 0.58 * n + cell
                if kind == "Piedra" and (x + (y // 28) * 11) % 48 < 2 or y % 39 < 2: t -= 0.14
                if kind == "Mascara":
                    brow = 0.10 * math.sin((x - 128) * 0.12) * math.exp(-((y - 90) / 55) ** 2)
                    t += brow
            elif kind == "Corteza":
                groove = 0.18 if (x + int(math.sin(y * .08) * 10)) % 27 < 3 else 0.0
                knots = 0.10 * (0.5 + 0.5 * math.sin(x * 0.25 + y * 0.03))
                t = 0.15 + 0.66 * n - groove + knots
            elif kind == "Juncos":
                t = 0.2 + 0.60 * n + 0.12 * (0.5 + 0.5 * math.sin(x * .13))
            elif kind == "Raiz":
                t = 0.2 + 0.62 * n + 0.1 * (0.5 + 0.5 * math.sin(x * .07 + y * .03))
            else:
                t = 0.18 + 0.70 * n
            if kind == "Musgo":
                # Grumos y flecos pequeños para que el material no parezca un degradado plano.
                fleck = 0.13 * (0.5 + 0.5 * math.sin(x * 0.31 + y * 0.19))
                t = 0.15 + 0.62 * n + fleck
            if kind == "Raiz":
                t = 0.18 + 0.58 * n + 0.12 * (0.5 + 0.5 * math.sin(x * 0.09 + y * 0.04))
            t = max(0.0, min(1.0, t))
            c = mix(dark, light, t)
            # Calibración suave a la luz fría y ambiente del pantano. La textura sigue siendo legible al cambiar
            # de la cámara de revisión a ISO, por eso no se aplasta el canal azul.
            r, g, b = [int(max(0, min(255, 255 * gamma(lineal(v / 255.0) / l)))) for v, l in zip(c, (0.98, 0.94, 0.90))]
            row[3 * x:3 * x + 3] = bytes((r, g, b))
        rows.append(bytes(row))
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    only = set(sys.argv[1].split(",")) if len(sys.argv) > 1 and sys.argv[1] else set(PALETTE)
    for kind in PALETTE:
        if kind not in only: continue
        guardar_png(os.path.join(OUT, kind + ".png"), N, make(kind))
        print(f"[pantano-textura] {kind}.png")


if __name__ == "__main__":
    main()
