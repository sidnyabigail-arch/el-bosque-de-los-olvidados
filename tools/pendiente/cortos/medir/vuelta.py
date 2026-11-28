# Recorrido de la cámara al volver de un plano a la isométrica (CameraDirector.Blend) y árboles que pasan cerca. Sin Unity.
# Uso: python3 -I vuelta.py <escena> ; los planos finales van escritos abajo.
import math, subprocess, sys, re, os
scene = sys.argv[1]
def vec(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return (math.sin(y)*math.cos(p), -math.sin(p), math.cos(y)*math.cos(p))
def blend(f0, yaw0, pitch0, d0, fov0, f1, yaw1, pitch1, h1, s):
    f = [a+(b-a)*s for a, b in zip(f0, f1)]
    yaw, pitch = yaw0+(yaw1-yaw0)*s, pitch0+(pitch1-pitch0)*s
    k0 = math.tan(math.radians(fov0/2)); h0 = 2*d0*k0
    h = math.exp(math.log(h0)+(math.log(h1)-math.log(h0))*s)
    k = k0*(1-s); ke = math.tan(math.radians(7))
    d = h/(2*k) if k >= ke else h/(2*ke)
    v = vec(yaw, pitch)
    return [f[i]-v[i]*d for i in range(3)], d
iso = ((-2.0, 0.45, -15.0), 45, 35, 9.5)
shots = {"carrete 4 cerrado": ((0.35, 0.3, -12.0), 51.5, 18.7, 2.97, 32)}
out = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "escena.py"), scene, "-9", "-22", "26",
                      "Arbol|Árbol|Arce|Frondoso|Tronco|Estandarte|Poste|Arco_|Senal"], capture_output=True, text=True).stdout
trees = []
for line in out.splitlines():
    if re.search(r"Telón|Tel.n de la|Recortes|Hojas", line): continue
    m = re.match(r"\s*[\d.]+\s+\(\s*([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)\) yaw\s+[-\d.]+ esc ([\d.]+)\s+(.*)", line)
    if m: trees.append((float(m[1]), float(m[2]), float(m[3]), float(m[4]), m[5]))
for name, (f0, y0, p0, d0, fv) in shots.items():
    print("==", name)
    for i in range(0, 21):
        raw = i/20; s = raw*raw*(3-2*raw)
        c, d = blend(f0, y0, p0, d0, fv, *iso, s)
        near = sorted((math.hypot(c[0]-x, c[2]-z), n.split("/")[-1], e, x, z) for x, y, z, e, n in trees if re.search("Arbol_|Arce|Frondoso|Estandarte|Arco", n))[:2]
        print(f"t={raw:.2f} cam=({c[0]:6.1f},{c[1]:5.1f},{c[2]:6.1f}) d={d:5.1f}  " + "; ".join(f"{n} esc {e} a {q:.1f} m" for q, n, e, x, z in near))
