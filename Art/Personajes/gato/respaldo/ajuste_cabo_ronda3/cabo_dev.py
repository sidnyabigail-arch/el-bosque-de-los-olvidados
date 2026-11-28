"""Prototipo del cabo largo como cinta de marco móvil, ajustada a la ilustración (solo scratchpad).

Uso:
  blender --background --factory-startup --python cabo_dev.py -- ajustar [semillas] [iter]
  blender --background --factory-startup --python cabo_dev.py -- ver
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, "/home/usuario/Projects/Game/Art/scripts")
import gato_accesorios as acc  # noqa: E402
import personaje_base as base  # noqa: E402

DEV = os.path.dirname(os.path.abspath(__file__))
PARAMS = os.path.join(DEV, "params.json")

# ------------------------------------------------------------------ modelo

NK = 6      # nudos de curvatura y torsión
NG = 4      # nudos de curvatura en el plano


def nombres():
    n = ["px", "py", "prof", "yaw", "pitch", "roll", "L", "sf", "Af", "wf", "Rf"]
    n += [f"kn{i}" for i in range(NK)] + [f"tw{i}" for i in range(NK)] + [f"kg{i}" for i in range(NG)]
    return n


def a_dict(x):
    return dict(zip(nombres(), [float(v) for v in x]))


def interp(knots, t):
    """Lineal a trozos por nudos repartidos en [0, 1]."""
    n = len(knots)
    f = t * (n - 1)
    i = min(int(f), n - 2)
    a = f - i
    return knots[i] * (1 - a) + knots[i + 1] * a


def ancho(s, L):
    t = s / L
    return 0.104 + 0.032 * base.suave(0.45, 1.0, t)


def grueso(s, L):
    return 0.0155 - 0.0015 * (s / L)


def marcos(p, m, ds=0.004):
    """Fotogramas (P, T, W, N, w, g, s) en el espacio posado (mundo), desde la raíz a lo largo de la cinta."""
    cam = m["referencia"]["camara"]
    der, arr, hacia = acc.ejes_camara(cam)
    P = acc.desproyectar(cam, p["px"], p["py"], p["prof"])
    yaw, pitch, roll = math.radians(p["yaw"]), math.radians(p["pitch"]), math.radians(p["roll"])
    # T0: yaw desde «izquierda de la imagen» (−der) girando hacia la cámara, pitch hacia arriba.
    T = (-der * math.cos(yaw) * math.cos(pitch) + hacia * math.sin(yaw) * math.cos(pitch) + arr * math.sin(pitch)).normalized()
    # N0 de partida: lo más hacia arriba posible, girado `roll` sobre T.
    N = (arr - T * arr.dot(T)).normalized()
    N = Quaternion(T, roll) @ N
    W = N.cross(T).normalized()
    L = p["L"]
    kn = [p[f"kn{i}"] for i in range(NK)]
    tw = [p[f"tw{i}"] for i in range(NK)]
    kg = [p[f"kg{i}"] for i in range(NG)]
    n = max(2, int(round(L / ds)))
    ds = L / n
    out = []
    for i in range(n + 1):
        s = i * ds
        out.append((P.copy(), T.copy(), W.copy(), N.copy(), ancho(s, L), grueso(s, L), s))
        if i == n:
            break
        t = (s + ds / 2) / L
        k = interp(kn, t)
        # Pliegue en U: bulto de curvatura de ángulo total Af (grados) centrado en sf (fracción) y de semiancho wf (m).
        d = (s + ds / 2 - p["sf"] * L) / max(p["wf"], 1e-3)
        k += math.radians(p["Af"]) / (math.sqrt(math.pi) * max(p["wf"], 1e-3)) * math.exp(-d * d)
        tau = interp(tw, t) + math.radians(p["Rf"]) / (math.sqrt(math.pi) * max(p["wf"], 1e-3)) * math.exp(-d * d)
        g = interp(kg, t)
        om = -W * k + T * tau + N * g
        a = om.length * ds
        if a > 1e-9:
            q = Quaternion(om.normalized(), a)
            T, W, N = q @ T, q @ W, q @ N
            # reortonormaliza
            T.normalize()
            W = (W - T * W.dot(T)).normalized()
            N = T.cross(W)
        P = P + T * ds
    return out


# ------------------------------------------------------------------ proyección y raster

class Proy:
    def __init__(self, cam):
        der, arr, hacia = acc.ejes_camara(cam)
        self.C = np.array(Vector(cam["objetivo"]) + hacia * cam["distancia"])
        self.d, self.a, self.h = np.array(der), np.array(arr), np.array(hacia)
        self.f = cam["focal_px"]

    def __call__(self, P):
        P = np.asarray(P) - self.C
        z = -(P @ self.h)
        return np.stack([acc.REF_W / 2 + self.f * (P @ self.d) / z, acc.REF_H / 2 - self.f * (P @ self.a) / z], -1)


VENT = (80, 490, 480, 870)   # x0, y0, x1, y1


def raster(tris, shape, x0, y0):
    """tris: (n, 3, 2) en píxeles. Máscara booleana de la ventana."""
    H, W = shape
    mk = np.zeros(shape, dtype=bool)
    for t in tris:
        xs, ys = t[:, 0] - x0, t[:, 1] - y0
        a, b = int(max(0, math.floor(xs.min()))), int(min(W - 1, math.ceil(xs.max())))
        c, d = int(max(0, math.floor(ys.min()))), int(min(H - 1, math.ceil(ys.max())))
        if a > b or c > d:
            continue
        gx, gy = np.meshgrid(np.arange(a, b + 1) + 0.5, np.arange(c, d + 1) + 0.5)
        (x1, y1), (x2, y2), (x3, y3) = zip(xs, ys)
        e1 = (x2 - x1) * (gy - y1) - (y2 - y1) * (gx - x1)
        e2 = (x3 - x2) * (gy - y2) - (y3 - y2) * (gx - x2)
        e3 = (x1 - x3) * (gy - y3) - (y1 - y3) * (gx - x3)
        dentro = ((e1 >= 0) & (e2 >= 0) & (e3 >= 0)) | ((e1 <= 0) & (e2 <= 0) & (e3 <= 0))
        mk[c:d + 1, a:b + 1] |= dentro
    return mk


def triangulos(fr, proy):
    """Triángulos proyectados de las cuatro caras largas de la cinta (arriba, abajo y los dos cantos)."""
    pts = []
    for (P, T, W, N, w, g, s) in fr:
        pts.append([P + W * (w / 2) + N * (g / 2), P - W * (w / 2) + N * (g / 2), P - W * (w / 2) - N * (g / 2),
                    P + W * (w / 2) - N * (g / 2)])
    A = proy(np.array([[list(v) for v in fila] for fila in pts]).reshape(-1, 3)).reshape(len(pts), 4, 2)
    tris = []
    for i in range(len(pts) - 1):
        for k in range(4):
            k2 = (k + 1) % 4
            q = [A[i, k], A[i, k2], A[i + 1, k2], A[i + 1, k]]
            tris.append([q[0], q[1], q[2]])
            tris.append([q[0], q[2], q[3]])
    return np.array(tris), A


# ------------------------------------------------------------------ escena

class Escena:
    def __init__(self, m):
        base.escena_vacia()
        self.m = m
        blend = os.path.join(acc.RAIZ, m.get("blend_maniqui", "Art/Personajes/gato/gato_maniqui.blend"))
        self.rig, self.malla = acc.cargar_gato_blend(blend)
        base.reposo_rig(self.rig)
        self.reposo = acc.Cuerpo([self.malla])
        acc.poner_pose(self.rig, m["referencia"].get("pose", []), m["referencia"]["camara"])
        self.posado = acc.Cuerpo([self.malla])
        self.Mi = acc.deformacion_pose(m, acc._hueso(m, "pecho")).inverted()
        self.proy = Proy(m["referencia"]["camara"])
        mk = np.load(os.path.join(DEV, "mascara_bufanda.npy"))
        x0, y0, x1, y1 = VENT
        ref = mk[y0:y1, x0:x1].copy()
        yy, xx = np.mgrid[y0:y1, x0:x1]
        excl = (xx >= 455) | ((xx > 330) & (yy > 735))
        # bajo la línea de la base de los flecos
        (fx0, fy0), (fx1, fy1) = FLECOS
        linea = fy0 + (xx - fx0) * (fy1 - fy0) / (fx1 - fx0)
        excl |= yy > linea + 3
        self.excl = excl
        self.ref = ref & ~excl


PLIEGUE = ((190, 623), (377, 572))   # línea iluminada del pliegue en la ilustración
FLECOS = ((118, 724), (293, 780))    # base de los flecos (borde del final de la cinta)
RAIZ_PX = (448, 598)


def coste(p, esc, detalle=False):
    fr = marcos(p, esc.m, ds=0.006)
    tris, A = triangulos(fr, esc.proy)
    x0, y0, x1, y1 = VENT
    mk = raster(tris, (y1 - y0, x1 - x0), x0, y0) & ~esc.excl
    inter = (mk & esc.ref).sum()
    union = (mk | esc.ref).sum()
    iou = inter / max(union, 1)
    E = 4.0 * (1 - iou)
    L = p["L"]
    # pliegue
    i_f = min(range(len(fr)), key=lambda i: abs(fr[i][6] - p["sf"] * L))
    e1, e2 = A[i_f, 0:2].mean(0), A[i_f, 2:4].mean(0)
    t1, t2 = np.array(PLIEGUE[0]), np.array(PLIEGUE[1])
    dp = min(np.sum((e1 - t1) ** 2) + np.sum((e2 - t2) ** 2), np.sum((e1 - t2) ** 2) + np.sum((e2 - t1) ** 2))
    E += 1.5 * dp / 30.0 ** 2
    # final
    e1, e2 = (A[-1, 0] + A[-1, 3]) / 2, (A[-1, 1] + A[-1, 2]) / 2
    t1, t2 = np.array(FLECOS[0]), np.array(FLECOS[1])
    de = min(np.sum((e1 - t1) ** 2) + np.sum((e2 - t2) ** 2), np.sum((e1 - t2) ** 2) + np.sum((e2 - t1) ** 2))
    E += 1.0 * de / 25.0 ** 2
    # caras: el lomo enseña la de arriba
    cam = esc.m["referencia"]["camara"]
    der, arr, hacia = acc.ejes_camara(cam)
    pen_cara = 0.0
    for (P, T, W, N, w, g, s) in fr:
        if 0.06 * L < s < p["sf"] * L - p["wf"] * 1.2:
            nv = N if N.dot(hacia) > 0 else -N
            pen_cara += max(0.0, 0.25 - nv.dot(arr)) ** 2
    E += 6.0 * pen_cara / max(1, len(fr))
    # el lomo se ve escorzado (poco alto en la imagen) y la caída de cara a la cámara
    pen_lomo, pen_caida = 0.0, 0.0
    for i, (P, T, W, N, w, g, s) in enumerate(fr):
        if 0.22 * L < s < p["sf"] * L - p["wf"] * 1.2:
            alto = abs(A[i, 0:2].mean(0)[1] - A[i, 2:4].mean(0)[1])
            pen_lomo += max(0.0, alto - 75.0) ** 2 / 30.0 ** 2
        if s > p["sf"] * L + p["wf"] * 1.5:
            pen_caida += max(0.0, 0.45 - abs(N.dot(hacia))) ** 2
    E += 3.0 * pen_lomo / max(1, len(fr)) + 4.0 * pen_caida / max(1, len(fr))
    # final de cara a la cámara (con el bordado)
    Nf = fr[-1][3]
    E += 1.0 * max(0.0, 0.55 - abs(Nf.dot(hacia))) ** 2
    # no atravesar el cuerpo (posado y en reposo)
    pen = 0.0
    for (P, T, W, N, w, g, s) in fr[::2]:
        if s < 0.02:
            continue
        for u in (-0.5, 0.0, 0.5):
            q = P + W * (w * u)
            d1, _n = esc.posado.dentro(q, 0.008)
            d2, _n = esc.reposo.dentro(esc.Mi @ q, 0.008)
            pen += max(0.0, d1) ** 2 + max(0.0, d2) ** 2
    E += 3000.0 * pen
    # suavidad
    kn = [p[f"kn{i}"] for i in range(NK)]
    tw = [p[f"tw{i}"] for i in range(NK)]
    E += 0.0004 * (sum((a - b) ** 2 for a, b in zip(kn, kn[1:])) + sum((a - b) ** 2 for a, b in zip(tw, tw[1:])))
    E += 0.0004 * sum(p[f"kg{i}"] ** 2 for i in range(NG)) * 4
    # raíz
    r = A[0].mean(0)
    E += 0.5 * np.sum((r - np.array(RAIZ_PX)) ** 2) / 20.0 ** 2
    if detalle:
        return E, {"lomo": float(pen_lomo), "caida": float(pen_caida), "iou": float(iou), "pliegue_px": float(math.sqrt(dp / 2)), "final_px": float(math.sqrt(de / 2)),
                   "pen": float(pen), "cara": float(pen_cara)}
    return E


INICIAL = {"px": 445, "py": 615, "prof": 0.05, "yaw": 0.0, "pitch": 28.0, "roll": -90.0, "L": 0.40,
           "sf": 0.48, "Af": -110.0, "wf": 0.02, "Rf": -80.0}
for i in range(NK):
    INICIAL[f"kn{i}"] = [0.0, -2.0, -4.0, 0.0, 0.0, 0.0][i]
    INICIAL[f"tw{i}"] = [20.0, 5.0, 0.0, 0.0, 0.0, 0.0][i]
for i in range(NG):
    INICIAL[f"kg{i}"] = 0.0
ESCALAS = {"px": 15, "py": 15, "prof": 0.03, "yaw": 25, "pitch": 20, "roll": 30, "L": 0.06, "sf": 0.1, "Af": 40,
           "wf": 0.008, "Rf": 40.0}
for i in range(NK):
    ESCALAS[f"kn{i}"] = 5.0
    ESCALAS[f"tw{i}"] = 5.0
for i in range(NG):
    ESCALAS[f"kg{i}"] = 1.5
LIMITES = {"L": (0.30, 0.50), "sf": (0.35, 0.70), "Af": (-220.0, -110.0), "Rf": (-200.0, 200.0), "wf": (0.012, 0.028), "prof": (-0.02, 0.12)}


def limitar(p):
    for k, (a, b) in LIMITES.items():
        p[k] = min(b, max(a, p[k]))
    return p


def nelder_mead(f, x0, esc, paso, iters=1500, tol=1e-6):
    n = len(x0)
    pts = [np.array(x0, dtype=float)]
    for i in range(n):
        x = np.array(x0, dtype=float)
        x[i] += paso[i]
        pts.append(x)
    vals = [f(x) for x in pts]
    for it in range(iters):
        orden = np.argsort(vals)
        pts = [pts[i] for i in orden]
        vals = [vals[i] for i in orden]
        if abs(vals[-1] - vals[0]) < tol:
            break
        c = np.mean(pts[:-1], axis=0)
        xr = c + (c - pts[-1])
        fr = f(xr)
        if fr < vals[0]:
            xe = c + 2 * (c - pts[-1])
            fe = f(xe)
            if fe < fr:
                pts[-1], vals[-1] = xe, fe
            else:
                pts[-1], vals[-1] = xr, fr
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = c + 0.5 * (pts[-1] - c)
            fc = f(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                for i in range(1, len(pts)):
                    pts[i] = pts[0] + 0.5 * (pts[i] - pts[0])
                    vals[i] = f(pts[i])
    i = int(np.argmin(vals))
    return pts[i], vals[i]


def ajustar(esc, semillas=4, iters=1500):
    claves = nombres()
    if os.path.exists(PARAMS):
        with open(PARAMS) as fh:
            p0 = json.load(fh)
        for k in claves:
            p0.setdefault(k, INICIAL.get(k, 0.0))
    else:
        p0 = dict(INICIAL)
    x0 = np.array([p0[k] for k in claves])
    esc_ = np.array([ESCALAS[k] for k in claves])

    def f(xn):
        p = limitar(a_dict(xn * esc_))
        return coste(p, esc)
    mejor = (coste(limitar(a_dict(x0)), esc), x0 / esc_)
    print("inicial", mejor[0], coste(limitar(a_dict(x0)), esc, True)[1])
    rng = np.random.default_rng(7)
    for sem in range(semillas):
        xs = mejor[1] + (rng.normal(0, 0.35, len(x0)) if sem > 0 else 0)
        for _r in range(3):
            xs, v = nelder_mead(f, xs, esc, [0.5] * len(x0), iters=iters)
        p = limitar(a_dict(xs * esc_))
        print("semilla", sem, v, coste(p, esc, True)[1])
        if v < mejor[0]:
            mejor = (v, xs)
            with open(PARAMS, "w") as fh:
                json.dump(p, fh, indent=1)
    p = limitar(a_dict(mejor[1] * esc_))
    with open(PARAMS, "w") as fh:
        json.dump(p, fh, indent=1)
    print("mejor", mejor[0], coste(p, esc, True)[1])
    return p


if __name__ == "__main__":
    args = base.argumentos()
    m = acc.cargar_medidas()
    esc = Escena(m)
    if args and args[0] == "ajustar":
        ajustar(esc, int(args[1]) if len(args) > 1 else 3, int(args[2]) if len(args) > 2 else 1200)
    else:
        with open(PARAMS) as fh:
            p = json.load(fh)
        print(coste(p, esc, True))
