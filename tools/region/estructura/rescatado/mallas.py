import re, sys, os, glob, collections, math
def guids(root):
    d = {}
    for meta in glob.glob(root + '/**/*.meta', recursive=True):
        g = re.search(r'^guid: ([0-9a-f]+)', open(meta, errors='ignore').read(), re.M)
        if g: d[g.group(1)] = meta[:-5]
    return d
G = guids('ElBosque/Assets/_Project/Art')
def mallas_asset(path):
    txt = open(path, encoding='utf-8', errors='ignore').read(); out = {}
    docs = re.split(r'^--- !u!(\d+) &(-?\d+).*$', txt, flags=re.M)
    for i in range(1, len(docs), 3):
        if docs[i] != '43': continue
        b = docs[i + 2]
        n = re.search(r'^  m_Name: (.*)$', b, re.M); e = re.search(r'm_Extent: \{x: ([-\d.e]+), y: ([-\d.e]+), z: ([-\d.e]+)\}', b)
        c = re.search(r'm_Center: \{x: ([-\d.e]+), y: ([-\d.e]+), z: ([-\d.e]+)\}', b); v = re.search(r'm_VertexCount: (\d+)', b)
        out[docs[i + 1]] = (n.group(1).strip() if n else '?', [2 * float(x) for x in e.groups()] if e else [0, 0, 0], [float(x) for x in c.groups()] if c else [0, 0, 0], int(v.group(1)) if v else 0)
    return out
for scene, carpeta in (('Subbosque.unity', 'Subbosque'), ('AldeaSumergida.unity', 'Sumergida')):
    txt = open('ElBosque/Assets/_Project/Scenes/' + scene, encoding='utf-8', errors='ignore').read()
    docs = re.split(r'^--- !u!(\d+) &(-?\d+).*$', txt, flags=re.M)
    name = {}; pos = {}; rot = {}; mesh = {}
    for i in range(1, len(docs), 3):
        cls, fid, b = docs[i], docs[i + 1], docs[i + 2]
        if cls == '1':
            m = re.search(r'^  m_Name: (.*)$', b, re.M); name[fid] = m.group(1).strip().strip('"') if m else '?'
        elif cls == '4':
            g = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', b)
            if not g: continue
            g = g.group(1)
            p = re.search(r'm_LocalPosition: \{x: ([-\d.e]+), y: ([-\d.e]+), z: ([-\d.e]+)\}', b); r = re.search(r'm_LocalRotation: \{x: ([-\d.e]+), y: ([-\d.e]+), z: ([-\d.e]+), w: ([-\d.e]+)\}', b)
            if not p or not r: continue
            pos[g] = [float(x) for x in p.groups()]; rot[g] = [float(x) for x in r.groups()]
        elif cls == '33':
            g = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', b)
            if not g: continue
            g = g.group(1); m = re.search(r'm_Mesh: \{fileID: (-?\d+)(?:, guid: ([0-9a-f]+))?', b)
            if m and m.group(2): mesh[g] = (m.group(1), m.group(2))
    cache = {}; gen = []; fbx_ident = fbx_tot = 0; yaws = set()
    for g, (fid, guid) in mesh.items():
        if g not in rot: continue
        p = G.get(guid, '')
        ident = abs(abs(rot[g][3]) - 1) < 1e-4
        if p.lower().endswith('.fbx'):
            fbx_tot += 1; fbx_ident += ident; yaws.add(round(math.degrees(2 * math.atan2(rot[g][1], rot[g][3])) / 5) * 5 % 360)
        elif p.endswith('.asset'):
            if p not in cache: cache[p] = mallas_asset(p)
            n, ext, cen, vc = cache[p].get(fid, ('?', [0, 0, 0], [0, 0, 0], 0))
            gen.append((max(ext[0], ext[2]), name.get(g, '?'), ext, cen, vc, pos[g], ident, os.path.basename(p)))
    print('=== %s' % scene)
    print('   piezas de FBX: %d; sin giro propio (giro ya metido en la malla): %d; giros distintos usados: %d' % (fbx_tot, fbx_ident, len(yaws)))
    en_origen = sum(1 for x in gen if max(abs(c) for c in x[5]) < 0.01 and x[6]); lejos = sum(1 for x in gen if max(abs(c) for c in x[5]) < 0.01 and math.hypot(x[3][0], x[3][2]) > 3)
    print('   mallas hechas por código: %d; objeto en (0,0,0) sin giro: %d; de esas, con la geometría a más de 3 m de su pivote: %d' % (len(gen), en_origen, lejos))
    for h, n, ext, cen, vc, p, ident, a in sorted(gen, reverse=True)[:12]:
        print('   %-40s %5.1f x %4.1f x %5.1f m  vértices=%6d  pivote→centro %5.1f m  (%s)' % (n[:40], ext[0], ext[1], ext[2], vc, math.hypot(cen[0], cen[2]), a))
