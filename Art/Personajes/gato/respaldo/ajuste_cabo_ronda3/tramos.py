"""Cabo largo por tramos con nombre (ángulos totales por tramo, suavizados en las juntas) y su ajuste acotado.

Herramienta de la tercera ronda de la bufanda (no la usa el módulo): ajusta los parámetros de `CABO_LARGO` de
Art/scripts/gato_accesorios.py a la ilustración, desde su cámara y con el tronco posado. Antes hay que sacar la máscara
roja con `mascara_ref.py` (deja mascara_bufanda.npy en esta carpeta); `ver_dev.py` enseña un resultado y `a_modulo.py` lo
pasa al módulo. El resultado de la ronda 3 es `parametros_ronda3.json` (el ajuste dio la raíz a 0,16 m de profundidad,
flotando detrás de la espalda; se dejó a mano en 0,04, acercando la cinta a lo largo de los rayos de la cámara).

  blender -b --factory-startup --python tramos.py -- ajustar <params.json> [iters] [semillas]
  blender -b --factory-startup --python tramos.py -- coste <params.json>
"""
import json
import math
import os
import sys

import numpy as np
from mathutils import Quaternion

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cabo_dev as cd  # noqa: E402

acc, base = cd.acc, cd.base
TRAMOS = ("raiz", "lomo", "pliegue", "caida")
NOMBRES = ["px", "py", "prof", "yaw", "pitch", "roll", "rampa", "rampa_p"]
for t in TRAMOS:
    NOMBRES += [f"l_{t}", f"f_{t}", f"t_{t}", f"g_{t}", f"p_{t}"]

LIM = {"px": (380, 486), "py": (500, 680), "prof": (0.0, 0.16), "yaw": (-30, 80), "pitch": (-80, 75),
       "roll": (-180, 180), "rampa": (0.006, 0.025), "rampa_p": (0.045, 0.09),
       "p_raiz": (-5, 5), "p_lomo": (-45, 45), "p_pliegue": (-60, 60), "p_caida": (-35, 35),
       "l_raiz": (0.03, 0.14), "f_raiz": (-150, 150), "t_raiz": (-90, 110), "g_raiz": (-30, 30),
       "l_lomo": (0.08, 0.22), "f_lomo": (-160, 0), "t_lomo": (-40, 40), "g_lomo": (-30, 30),
       "l_pliegue": (0.02, 0.08), "f_pliegue": (-180, -10), "t_pliegue": (-150, 150), "g_pliegue": (-40, 40),
       "l_caida": (0.10, 0.24), "f_caida": (-70, 70), "t_caida": (-60, 60), "g_caida": (-50, 50)}
ESC = {k: (b - a) / 6 for k, (a, b) in LIM.items()}


def limitar(p):
    for k in LIM:
        p.setdefault(k, 0.0 if k.startswith("p_") else (0.045 if k == "rampa_p" else 0.0))
    for k, (a, b) in LIM.items():
        p[k] = min(b, max(a, p[k]))
    return p


def caja(s, a, b, r):
    return 0.5 * (math.erf((s - a) / r) - math.erf((s - b) / r))


def marcos(p, m, ds=0.004):
    cam = m["referencia"]["camara"]
    der, arr, hacia = acc.ejes_camara(cam)
    P = acc.desproyectar(cam, p["px"], p["py"], p["prof"])
    yaw, pitch, roll = math.radians(p["yaw"]), math.radians(p["pitch"]), math.radians(p["roll"])
    T = (-der * math.cos(yaw) * math.cos(pitch) + hacia * math.sin(yaw) * math.cos(pitch) + arr * math.sin(pitch)).normalized()
    N = Quaternion(T, roll) @ (arr - T * arr.dot(T)).normalized()
    W = N.cross(T).normalized()
    lims, a = [], 0.0
    for t in TRAMOS:
        lims.append((a, a + p[f"l_{t}"], t))
        a += p[f"l_{t}"]
    L = a
    n = max(2, int(round(L / ds)))
    ds = L / n
    r = p["rampa"]
    rp = p.get("rampa_p", 0.05)

    def sesgo(x):
        v = 0.0
        for a0, b0, t in lims:
            v += math.radians(p.get(f"p_{t}", 0.0)) * caja(x, a0, b0, rp)
        return v
    out = []
    for i in range(n + 1):
        s = i * ds
        tt = s / L
        w = 0.112 + 0.024 * base.suave(0.45, 1.0, tt)
        g = 0.0155 - 0.0015 * tt
        psi = sesgo(s)
        Wf = (W * math.cos(psi) + T * math.sin(psi)) / math.cos(psi)
        out.append((P.copy(), T.copy(), Wf, N.copy(), w, g, s))
        if i == n:
            break
        sm = s + ds / 2
        fx = tx = gx = 0.0
        for a0, b0, t in lims:
            c = caja(sm, a0, b0, r) / max(b0 - a0, 1e-4)
            fx += math.radians(p[f"f_{t}"]) * c
            tx += math.radians(p[f"t_{t}"]) * c
            gx += math.radians(p[f"g_{t}"]) * c
        psi = sesgo(sm)
        D = W * math.cos(psi) + T * math.sin(psi)
        om = -D * fx + T * tx + N * gx
        ang = om.length * ds
        if ang > 1e-9:
            q = Quaternion(om.normalized(), ang)
            T, W = (q @ T).normalized(), q @ W
            W = (W - T * W.dot(T)).normalized()
            N = T.cross(W)
        P = P + T * ds
    return out, lims


LIT = ((190, 623), (377, 572))
RAIZ_FILA = ((452, 572), (425, 698))
CRESTA_Y = 517.0
IZQ_X = 213.0


def coste(p, esc, detalle=False):
    fr, lims = marcos(p, esc.m, ds=0.006)
    tris, A = cd.triangulos(fr, esc.proy)
    x0, y0, x1, y1 = cd.VENT
    mk = cd.raster(tris, (y1 - y0, x1 - x0), x0, y0) & ~esc.excl
    iou = (mk & esc.ref).sum() / max((mk | esc.ref).sum(), 1)
    E = 5.0 * (1 - iou)
    der, arr, hacia = acc.ejes_camara(esc.m["referencia"]["camara"])
    (a_r, b_r, _), (a_l, b_l, _), (a_p, b_p, _), (a_c, b_c, _) = lims
    # pliegue: la fila del medio del tramo del pliegue sobre la línea iluminada
    i_f = min(range(len(fr)), key=lambda i: abs(fr[i][6] - (a_p + b_p) / 2))
    e1, e2 = (A[i_f, 0] + A[i_f, 3]) / 2, (A[i_f, 1] + A[i_f, 2]) / 2
    t1, t2 = np.array(LIT[0]), np.array(LIT[1])
    dp = min(np.sum((e1 - t1) ** 2) + np.sum((e2 - t2) ** 2), np.sum((e1 - t2) ** 2) + np.sum((e2 - t1) ** 2))
    E += 1.0 * dp / 35.0 ** 2
    e1, e2 = (A[-1, 0] + A[-1, 3]) / 2, (A[-1, 1] + A[-1, 2]) / 2
    t1, t2 = np.array(cd.FLECOS[0]), np.array(cd.FLECOS[1])
    de = min(np.sum((e1 - t1) ** 2) + np.sum((e2 - t2) ** 2), np.sum((e1 - t2) ** 2) + np.sum((e2 - t1) ** 2))
    E += 1.0 * de / 20.0 ** 2
    # lomo: cara de arriba, cresta a la altura de la ilustración, extremo izquierdo
    pen_lomo, ymin, xmin, nl = 0.0, 1e9, 1e9, 0
    pen_caida, nc = 0.0, 0
    for i, (P, T, W, N, w, g, s) in enumerate(fr):
        if a_l + 0.02 < s < b_l:
            nv = N if N.dot(hacia) > 0 else -N
            pen_lomo += max(0.0, 0.55 - nv.dot(arr)) ** 2
            nl += 1
            ymin = min(ymin, A[i, :, 1].min())
        if a_l < s < b_p:
            xmin = min(xmin, A[i, :, 0].min())
        if s > b_p + 0.01:
            pen_caida += max(0.0, 0.6 - abs(N.dot(hacia))) ** 2
            nc += 1
    E += 8.0 * pen_lomo / max(nl, 1) + 6.0 * pen_caida / max(nc, 1)
    # raíz: se ve de cara (la zona oscura junto al brazo es tela, no un canto)
    pen_raiz, nr = 0.0, 0
    for (P, T, W, N, w, g, s) in fr:
        if s < b_r:
            pen_raiz += max(0.0, 0.55 - abs(N.dot(hacia))) ** 2
            nr += 1
    E += 6.0 * pen_raiz / max(nr, 1)
    E += 0.6 * ((ymin - CRESTA_Y) / 12.0) ** 2 + 0.6 * ((xmin - IZQ_X) / 12.0) ** 2
    pen = 0.0
    for (P, T, W, N, w, g, s) in fr[::2]:
        if s < 0.015:
            continue
        for u in (-0.5, 0.0, 0.5):
            q = P + W * (w * u)
            d1, _n = esc.posado.dentro(q, 0.008)
            d2, _n = esc.reposo.dentro(esc.Mi @ q, 0.008)
            pen += max(0.0, d1) ** 2 + max(0.0, d2) ** 2
    E += 3000.0 * pen
    # raíz: sale de detrás del hombro derecho, de canto vertical, por la zona oscura junto al cuerpo
    e1, e2 = (A[0, 0] + A[0, 3]) / 2, (A[0, 1] + A[0, 2]) / 2
    t1, t2 = np.array(RAIZ_FILA[0]), np.array(RAIZ_FILA[1])
    dr = min(np.sum((e1 - t1) ** 2) + np.sum((e2 - t2) ** 2), np.sum((e1 - t2) ** 2) + np.sum((e2 - t1) ** 2))
    E += 0.6 * dr / 25.0 ** 2
    # filas que se cruzan en los cantos (abanico): cada canto tiene que avanzar a lo largo de la cinta
    cruce = 0.0
    for i in range(len(fr) - 1):
        P0, T0, W0, N0, w0, _g, _s = fr[i]
        P1, _T, W1, _N, w1, _g1, _s1 = fr[i + 1]
        paso = (P1 - P0).length
        for u in (-0.5, 0.5):
            av = ((P1 + W1 * (w1 * u)) - (P0 + W0 * (w0 * u))).dot(T0)
            cruce += max(0.0, 0.35 * paso - av) ** 2 / max(paso, 1e-6) ** 2
    E += 2.0 * cruce
    if detalle:
        return E, {"iou": round(float(iou), 3), "pliegue_px": round(math.sqrt(dp / 2), 1),
                   "final_px": round(math.sqrt(de / 2), 1), "lomo": round(pen_lomo / max(nl, 1), 4),
                   "caida": round(pen_caida / max(nc, 1), 4), "cresta_y": round(float(ymin), 1),
                   "izq_x": round(float(xmin), 1), "pen": pen, "raiz_px": round(math.sqrt(dr / 2), 1),
                   "cruce": round(cruce, 3), "raiz_cara": round(pen_raiz / max(nr, 1), 4)}
    return E


def ajustar(esc, ruta, iters=700, semillas=2):
    with open(ruta) as fh:
        p0 = limitar(json.load(fh))
    claves = NOMBRES
    esc_ = np.array([ESC[k] for k in claves])
    x0 = np.array([p0[k] for k in claves]) / esc_

    def f(xn):
        return coste(limitar(dict(zip(claves, (xn * esc_).tolist()))), esc)
    mejor = (f(x0), x0)
    print("inicial", coste(limitar(dict(zip(claves, (x0 * esc_).tolist()))), esc, True), flush=True)
    rng = np.random.default_rng(3)
    for sem in range(semillas):
        xs = mejor[1] + (rng.normal(0, 0.25, len(x0)) if sem else 0)
        for _r in range(2):
            xs, v = cd.nelder_mead(f, xs, esc, [0.4] * len(x0), iters=iters)
        p = limitar(dict(zip(claves, (xs * esc_).tolist())))
        print("semilla", sem, v, coste(p, esc, True)[1], flush=True)
        if v < mejor[0]:
            mejor = (v, xs)
            with open(ruta.replace(".json", "_aj.json"), "w") as fh:
                json.dump(p, fh, indent=1)
    p = limitar(dict(zip(claves, (mejor[1] * esc_).tolist())))
    with open(ruta.replace(".json", "_aj.json"), "w") as fh:
        json.dump(p, fh, indent=1)
    print("mejor", mejor[0], coste(p, esc, True)[1], flush=True)


if __name__ == "__main__":
    args = base.argumentos()
    m = acc.cargar_medidas()
    esc = cd.Escena(m)
    if args[0] == "ajustar":
        ajustar(esc, args[1], int(args[2]) if len(args) > 2 else 700, int(args[3]) if len(args) > 3 else 2)
    else:
        with open(args[1]) as fh:
            print(coste(limitar(json.load(fh)), esc, True))
