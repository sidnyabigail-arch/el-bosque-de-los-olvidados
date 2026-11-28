#!/usr/bin/env python3
"""Medidas del gato en Play a partir de por_fotograma.txt del registrador (registrador.cs).

Uso: analiza.py <por_fotograma.txt>

- Resbalón de los pies: en los tramos de locomoción a velocidad constante (marcha ~2,2, marcha lenta ~1,0, carrera ~3,8
  m/s), cada pie (punta: hueso ToeBase) cuenta como apoyado cuando está a menos de 1,2 cm de su altura más baja del tramo.
  Apoyado, debería quedarse quieto en el mundo: su velocidad horizontal dividida por la del gato es lo que resbala (0 % =
  clavado; 100 % = arrastrado con el gato).
- Cola y cabo: cuánto varía la rotación local de Tail3 y Bufanda3 (grados entre el mínimo y el máximo de cada eje) en los
  mismos tramos. Si no se mueven, Humanoid no los está animando.
- Manos: altura mínima de las manos (hueso Hand) en cada estado de acción (p. ej. el remate).
"""
import math
import re
import sys
from collections import defaultdict


def parse(path):
    rows = []
    for line in open(path, encoding="utf-8"):
        if not line[0].isdigit():
            continue
        parts = line.rstrip("\n").split(" | ")
        head = parts[0].split()
        r = {"f": int(head[0]), "t": float(head[1]), "ts": float(head[3])}
        m = re.match(r"gato (\S+) (\S+) y(\S+) v(\S+) (.+?) paso", parts[1])
        if not m:
            continue
        r["x"], r["z"], r["yaw"], r["v"] = float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))
        r["fase"] = m.group(5)
        a = parts[2].split()
        r["estado"] = a[1] if len(a) > 1 else "-"
        r["accion"] = a[3] if len(a) > 3 and not a[3].startswith("incl") else ""
        for p in parts[3:]:
            if p.startswith("huesos"):
                hm = re.match(r"huesos (\S+) (\S+) pies (.+) , (.+) manos (.+) , (.+)$", p)
                if hm:
                    r["tail"] = [float(v) for v in hm.group(1).split("/")] if hm.group(1) != "-" else None
                    r["scarf"] = [float(v) for v in hm.group(2).split("/")] if hm.group(2) != "-" else None
                    r["lf"] = [float(v) for v in hm.group(3).split()]
                    r["rf"] = [float(v) for v in hm.group(4).split()]
                    r["lh"] = [float(v) for v in hm.group(5).split()]
                    r["rh"] = [float(v) for v in hm.group(6).split()]
        if "lf" in r:
            rows.append(r)
    return rows


def spread(values):
    """Grados entre el mínimo y el máximo de un ángulo (con la vuelta de 360 resuelta)."""
    vs = sorted(v % 360 for v in values)
    if not vs:
        return 0.0
    gaps = [(vs[(i + 1) % len(vs)] - vs[i]) % 360 for i in range(len(vs))]
    return 360 - max(gaps) if len(vs) > 1 else 0.0


def segments(rows, lo, hi, minlen=12):
    """Tramos seguidos de locomoción, sin acción, con el reloj normal y la velocidad entre lo y hi."""
    seg, out = [], []
    for r in rows:
        ok = r["estado"].startswith("Locomoción") and ">" not in r["estado"] and not r["accion"] and r["ts"] > 0.9 and lo <= r["v"] <= hi
        if ok:
            seg.append(r)
        else:
            if len(seg) >= minlen:
                out.append(seg)
            seg = []
    if len(seg) >= minlen:
        out.append(seg)
    return out


def slip(seg):
    res = {}
    for foot in ("lf", "rf"):
        low = min(r[foot][1] for r in seg)
        ratios = []
        for a, b in zip(seg, seg[1:]):
            if a[foot][1] - low < 0.012 and b[foot][1] - low < 0.012:
                dt = b["t"] - a["t"]
                if dt <= 0:
                    continue
                vf = math.hypot(b[foot][0] - a[foot][0], b[foot][2] - a[foot][2]) / dt
                vc = (a["v"] + b["v"]) / 2
                if vc > 0.3:
                    ratios.append(vf / vc)
        res[foot] = (sum(ratios) / len(ratios) if ratios else float("nan"), len(ratios))
    return res


def main():
    rows = parse(sys.argv[1])
    print(f"{len(rows)} fotogramas con huesos")
    for name, lo, hi in (("marcha lenta ~1,0 m/s", 0.85, 1.15), ("marcha 2,2 m/s", 2.1, 2.3), ("carrera 3,8 m/s", 3.7, 3.9)):
        segs = segments(rows, lo, hi)
        if not segs:
            print(f"{name}: sin tramos")
            continue
        for seg in segs:
            s = slip(seg)
            tail = [spread([r["tail"][k] for r in seg if r.get("tail")]) for k in range(3)]
            scarf = [spread([r["scarf"][k] for r in seg if r.get("scarf")]) for k in range(3)]
            print(f"{name}: f{seg[0]['f']}–f{seg[-1]['f']} ({len(seg)} f, v media {sum(r['v'] for r in seg) / len(seg):.2f}) · "
                  f"resbala izq {s['lf'][0] * 100:.0f} % ({s['lf'][1]} pasos de fotograma apoyado), der {s['rf'][0] * 100:.0f} % ({s['rf'][1]}) · "
                  f"Tail3 varía {tail[0]:.1f}/{tail[1]:.1f}/{tail[2]:.1f}°, Bufanda3 {scarf[0]:.1f}/{scarf[1]:.1f}/{scarf[2]:.1f}°")
    hands = defaultdict(lambda: [9, 9])
    for r in rows:
        if r["accion"]:
            h = hands[r["accion"]]
            h[0] = min(h[0], r["lh"][1])
            h[1] = min(h[1], r["rh"][1])
    ground = min(min(r["lf"][1], r["rf"][1]) for r in rows)
    for k, (l, rr) in sorted(hands.items()):
        print(f"{k}: manos a {(l - ground) * 100:.1f} / {(rr - ground) * 100:.1f} cm sobre el pie más bajo del registro (izq/der, lo más bajo)")


if __name__ == "__main__":
    main()
