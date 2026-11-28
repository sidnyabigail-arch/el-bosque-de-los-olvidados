import bpy, bmesh, math, sys, glob, os
from mathutils import Vector
def angdiff(a, b, period):
    d = abs(a - b) % period
    return min(d, period - d)
def analiza(o):
    me = o.data; mw = o.matrix_world; rot = mw.to_3x3()
    me.calc_loop_triangles()
    vs = [mw @ v.co for v in me.vertices]
    if not vs: return None
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    dims = mx - mn
    hist = [0.0] * 90; wall = 0.0; total = 0.0
    for p in me.polygons:
        n = (rot @ p.normal).normalized(); a = p.area; total += a
        if abs(n.z) < 0.35:
            az = math.degrees(math.atan2(n.y, n.x)) % 180.0
            hist[int(az // 2) % 90] += a; wall += a
    orto = eje = None
    if wall > 0.15 * total and wall > 0.5:
        sm = [hist[i - 1] * 0.5 + hist[i] + hist[(i + 1) % 90] * 0.5 for i in range(90)]
        i1 = max(range(90), key=lambda i: sm[i]); a1 = i1 * 2 + 1
        cand = [i for i in range(90) if angdiff(i * 2 + 1, a1, 180) >= 20 and sm[i] >= 0.25 * sm[i1]]
        if cand:
            i2 = max(cand, key=lambda i: sm[i]); orto = abs(angdiff(i2 * 2 + 1, a1, 180) - 90)
        lx = rot @ Vector((1, 0, 0)); lxa = math.degrees(math.atan2(lx.y, lx.x)) % 180.0
        eje = angdiff(a1, lxa, 90)
    bm = bmesh.new(); bm.from_mesh(me); seen = set(); islas = 0
    for v in bm.verts:
        if v.index in seen: continue
        islas += 1; st = [v]; seen.add(v.index)
        while st:
            x = st.pop()
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
    bm.free()
    org = mw.translation; cen = (mn + mx) / 2
    return dict(n=o.name, tris=len(me.loop_triangles), dx=dims.x, dy=dims.y, dz=dims.z, islas=islas, orto=orto, eje=eje,
                desc=math.hypot(org.x - cen.x, org.y - cen.y), base=org.z - mn.z)
for f in sys.argv[sys.argv.index('--') + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f)
    rs = [r for r in (analiza(o) for o in bpy.data.objects if o.type == 'MESH') if r]
    huella = lambda r: max(r['dx'], r['dy'])
    con_eje = [r for r in rs if r['eje'] is not None]; con_orto = [r for r in rs if r['orto'] is not None]
    print('FBX %s | objetos=%d tris=%d | huella>12m: %d | muros girados>5°: %d/%d | muros no a escuadra>5°: %d/%d | origen fuera del centro>1m: %d' % (
        os.path.basename(f), len(rs), sum(r['tris'] for r in rs), sum(1 for r in rs if huella(r) > 12),
        sum(1 for r in con_eje if r['eje'] > 5), len(con_eje), sum(1 for r in con_orto if r['orto'] > 5), len(con_orto),
        sum(1 for r in rs if r['desc'] > 1.0)))
    for r in sorted(rs, key=lambda r: -huella(r))[:6]:
        print('   GRANDE %-34s %6.1f x %5.1f x %4.1f m  tris=%5d islas=%4d eje=%s orto=%s' % (r['n'][:34], r['dx'], r['dy'], r['dz'], r['tris'], r['islas'],
              'n/a' if r['eje'] is None else '%.0f°' % r['eje'], 'n/a' if r['orto'] is None else '%.0f°' % r['orto']))
    for r in sorted(con_orto, key=lambda r: -r['orto'])[:4]:
        if r['orto'] > 5: print('   TORCIDA %-34s escuadra falla %.0f°  (%.1f x %.1f x %.1f m)' % (r['n'][:34], r['orto'], r['dx'], r['dy'], r['dz']))
