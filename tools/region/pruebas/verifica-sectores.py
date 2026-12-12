#!/usr/bin/env python3
"""C05.04. python3 verifica-sectores.py [ruta a GardenGuardian.cs]. Sin Unity."""
from math import cos, sin, radians, pi, tau, hypot, sqrt
from pathlib import Path
import re
import sys

project = Path(__file__).resolve().parents[3] / "ElBosque/Assets/_Project"
source = Path(sys.argv[1]) if len(sys.argv) > 1 else project / "Scripts/Mission/GardenGuardian.cs"
fight = source.read_text()
plan = (project / "Editor/SandboxBuilder.JardinPlano.cs").read_text()
setup = (project / "Editor/SandboxBuilder.JardinGuardiana.cs").read_text()
cat = (project / "Editor/SandboxBuilder.cs").read_text()
num = r"(-?[0-9.]+)f"


def read(code, pattern):
    match = re.search(pattern, code)
    if not match:
        sys.exit("Revisar el montaje o la fórmula de " + pattern)
    return tuple(map(float, match.groups()))


def scalar(name, code=fight):
    return read(code, re.escape(name) + r"\s*=\s*" + num)[0]


def position(name, code):
    return complex(*read(code, name + r" = new Vector3\(" + num + r", [^,]+, " + num))


def check(condition, message):
    if not condition:
        sys.exit("FALLO · " + message)


def turn(a):
    return complex(cos(a), sin(a))


def dot(a, b):
    return (a.conjugate() * b).real


def distance(p, a, b):
    v = b - a
    return abs(p - a - v * min(1, max(0, dot(p-a, v) / abs(v)**2))) if v else abs(p-a)


def apart(a, b, c, d):
    u, v = b-a, d-c
    if ((u.conjugate()*(c-a)).imag * (u.conjugate()*(d-a)).imag < 0 and
            (v.conjugate()*(a-c)).imag * (v.conjugate()*(b-c)).imag < 0):
        return 0.
    return min(distance(a,c,d), distance(b,c,d), distance(c,a,b), distance(d,a,b))


def edges(path):
    return list(zip(path, path[1:]))


center, start = position("Center", fight), position("from", fight)
check(center == position("JTerrace", plan), "Los avisos no se centran en la terraza")
tx, tz = scalar("JTerraceX", plan), scalar("JTerraceZ", plan)
n = int(read(plan, r'JTerraceX, JTerraceZ, JTerraceHeight, (\d+)\);')[0])
rx, rz = read(fight, r"local.x / " + num + r", local.z / " + num)
check((rx, rz) == read(fight, r"direction.x / " + num + r", direction.z / " + num), "Recortes distintos")
radius, reach = scalar("ChargeRadius"), read(fight, r"Mathf.Min\(" + num + r",\s*exit")[0]
check("ChargeRadius*ChargeRadius" in fight and "ChargeRadius*2" in fight, "Revisar ancho de golpe y aviso")
body = scalar("controller.radius", cat) + scalar("controller.skinWidth", cat)
stairs = position("JTerraceStairs", plan)
top = stairs.imag + read(plan, r"top = JTerraceStairs.z \+ " + num)[0] + read(plan, r"top \+ " + num)[0]
width = read(plan, r'Escalinata \(rampa\).*?, ' + num + r"\);")[0]
# Cada lado del prisma es un semiplano. El máximo de la elipse en su normal
# más el radio cubre ambos extremos y toda la cápsula para cualquier rumbo.
normals = [complex(cos(tau*(i+.5)/n)/tx, sin(tau*(i+.5)/n)/tz) for i in range(n)]
edge = cos(pi/n)
margin = min((edge-hypot(rx*v.real,rz*v.imag))/abs(v) for v in normals) - radius
check(margin >= 0, f"El golpe sobresale {-margin:.3f} m del suelo")
check(center.imag - rz - radius >= top, "El golpe invade la escalinata")
print(f"Recorte {rx:g} × {rz:g} m, radio {radius:g}. Margen suelo {margin:.3f} m, escalera {center.imag-rz-radius-top:.3f} m.")

# Dos itinerarios en el mosaico hasta la boca de la rampa, en metros X/Z.
paths = [[complex(x, z) for x, z in points] for points in (
    [(1.94,top), (.77,9.19), (.72,10.03)],
    [(2.70,top), (2.76,8.66), (3.12,9.08), (4.21,10.07)])]
# La unión real empieza donde se solapan el prisma y el ancho de la rampa.
limits = [(edge-(top-center.imag)*v.imag)/v.real+center.real for v in normals]
left = max(stairs.real-width/2, max(x for x in limits if x < center.real))
right = min(stairs.real+width/2, min(x for x in limits if x > center.real))
px, pz = read(plan, r"pillar = new Vector3\(JTerraceStairs.x \+ side \* " + num + r", JStairPillar, JTerraceStairs.z \+ " + num)
half = read(plan, r'Pilar de la escalinata .+new Vector3\(' + num)[0]/2
for path in paths:
    check(left+body <= path[0].real <= right-body, "Salida fuera de la unión con la rampa")
    for side, limit in ((-1,left), (1,right)):
        corner = stairs + complex(side*(px-half),pz+half)
        check(min(distance(p,a,b) for a,b in edges(path) for p in (corner,complex(limit,top))) >= body,
              "Retirada demasiado cerca de la esquina del pilar o del final de la rampa")
    check(all(dot(p-center,v) <= edge for v in normals for p in path), "Retirada fuera de la terraza")

# Mismo límite por dirección que BeginCharge. Para cubrir los ángulos entre
# muestras se resta la cota de desplazamiento de la punta durante medio paso.
def scale(p):
    return complex(p.real/rx, p.imag/rz)


o = scale(start-center)
count = 3600
bound = reach * hypot(1, max(rx,rz)/min(rx,rz)/sqrt(1-abs(o)**2)) * pi/count


def shot(d):
    u = scale(d)
    b = dot(o,u)
    t = (sqrt(b*b + abs(u)**2*(1-abs(o)**2))-b)/abs(u)**2
    end = start + d*min(t,reach)
    return [min(apart(a,b,start,end) for a,b in edges(path))-radius for path in paths]


headings = [turn(tau*i/count) for i in range(count)]
headings += [(p-start)/abs(p-start) for p in (stairs, *(path[0] for path in paths))]
gaps = [shot(d) for d in headings]
steps = int(read(fight, r"Steps = (\d+)")[0])
inner, outer = scalar("Inner"), scalar("Outer")
span = read(fight, r"Max\(0,\s*" + num + r"\s*\*Mathf.Sin")[0]
branch = radians(scalar("BranchAngle"))
offset = read(setup, r"bindings\[i\].TransformPoint\(new Vector3\(0,[^,]+," + num)[0]
line = next(line for line in plan.split("static void BuildJardinTerrace", 1)[1].splitlines() if "foreach (var (x, z, yaw)" in line)
knots = sorted(tuple(map(float,m)) for m in re.findall(r"\(" + num + ", " + num + ", " + num + r"\)", line))
check(len(knots) == 3, "Faltan las tres estelas")
for name, (x,z,yaw) in zip(("corola","sol","gotas"), knots):
    stem = complex(x,z) + 1j*offset*turn(-radians(yaw)) - center
    for side in (-1,1):
        leaf_edges = []
        for axis in (stem/abs(stem), stem/abs(stem)*turn(side*branch)):
            for sign in (-1,1):
                # El contorno lineal por filas coincide con la malla y con Contains.
                rim = [center + axis*complex(inner+(outer-inner)*i/steps, sign*span*sin(pi*i/steps))
                       for i in range(steps+1)]
                check(all(dot(p-center,v) < edge and p.imag > top for p in rim for v in normals),
                      f"Hoja fuera del mosaico en {name}")
                leaf_edges.extend(edges(rim))
        clear = [min(apart(a,b,c,d) for a,b in edges(path) for c,d in leaf_edges) for path in paths]
        gap, i = min((max(min(s-bound,u) for s,u in zip(pair,clear)),i) for i,pair in enumerate(gaps))
        check(gap >= body, f"{name} lado {side:+d}, rumbo {i*360/count:.1f}°, ancho garantizado {gap*2:.3f} m")
        print(f"{name:6s} lado {side:+d} · ancho libre de avisos ≥ {2*gap:.3f} m")
print(f"OK · {len(gaps)*6} combinaciones, mínimo del gato con piel {2*body:.2f} m.")
