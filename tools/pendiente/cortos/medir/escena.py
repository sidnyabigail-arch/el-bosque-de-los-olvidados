# Lee una escena de Unity (YAML) y lista los objetos cercanos a un punto con su posición en el mundo. Sin Unity.
# Uso: python3 -I escena.py <escena.unity> <x> <z> <radio> [filtro]
import math, re, sys
path, cx, cz, radius = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
filt = sys.argv[5] if len(sys.argv) > 5 else None
objs, cur = {}, None
head = re.compile(r"^--- !u!(\d+) &(-?\d+)")
for line in open(path, encoding="utf-8", errors="replace"):
    m = head.match(line)
    if m:
        cur = {"cls": int(m.group(1)), "id": m.group(2)}
        objs[cur["id"]] = cur
        continue
    if cur is None:
        continue
    s = line.strip()
    if s.startswith("m_Name:"): cur["name"] = s[7:].strip()
    elif s.startswith("m_GameObject:"): cur["go"] = re.search(r"fileID: (-?\d+)", s).group(1)
    elif s.startswith("m_Father:"): cur["father"] = re.search(r"fileID: (-?\d+)", s).group(1)
    elif s.startswith("m_LocalPosition:"): cur["p"] = [float(v) for v in re.findall(r"[xyz]: (-?[\d.e+-]+)", s)]
    elif s.startswith("m_LocalRotation:"): cur["r"] = [float(v) for v in re.findall(r"[xyzw]: (-?[\d.e+-]+)", s)]
    elif s.startswith("m_LocalScale:"): cur["s"] = [float(v) for v in re.findall(r"[xyz]: (-?[\d.e+-]+)", s)]
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return [aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz]
def qrot(q, v):
    x, y, z, w = q
    t = [2*(y*v[2]-z*v[1]), 2*(z*v[0]-x*v[2]), 2*(x*v[1]-y*v[0])]
    return [v[0]+w*t[0]+(y*t[2]-z*t[1]), v[1]+w*t[1]+(z*t[0]-x*t[2]), v[2]+w*t[2]+(x*t[1]-y*t[0])]
cache = {}
def world(tid):
    if tid in cache: return cache[tid]
    t = objs.get(tid)
    if t is None or "p" not in t: return ([0,0,0],[0,0,0,1],[1,1,1])
    p, r, sc = t["p"], t.get("r",[0,0,0,1]), t.get("s",[1,1,1])
    f = t.get("father","0")
    if f != "0" and f in objs:
        fp, fr, fs = world(f)
        lp = qrot(fr, [p[0]*fs[0], p[1]*fs[1], p[2]*fs[2]])
        res = ([fp[k]+lp[k] for k in range(3)], qmul(fr, r), [fs[k]*sc[k] for k in range(3)])
    else: res = (p, r, sc)
    cache[tid] = res
    return res
def pathname(tid):
    names = []
    while tid and tid != "0" and tid in objs:
        t = objs[tid]; names.append(objs.get(t.get("go",""),{}).get("name","?")); tid = t.get("father","0")
    return "/".join(reversed(names)).encode().decode("unicode_escape", "replace")
rows = []
for tid, t in objs.items():
    if t["cls"] != 4: continue
    p, r, sc = world(tid)
    d = math.hypot(p[0]-cx, p[2]-cz)
    if d > radius: continue
    name = pathname(tid)
    if filt and not re.search(filt, name, re.I): continue
    yaw = math.degrees(math.atan2(2*(r[3]*r[1]+r[0]*r[2]), 1-2*(r[1]**2+r[0]**2)))
    rows.append((d, p, yaw, sc, name))
for d, p, yaw, sc, name in sorted(rows):
    print(f"{d:5.1f}  ({p[0]:7.2f},{p[1]:6.2f},{p[2]:7.2f}) yaw {yaw:6.1f} esc {sc[0]:.2f}  {name}")
