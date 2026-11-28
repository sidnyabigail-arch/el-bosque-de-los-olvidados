import re, sys, os, glob, collections
def carga(path):
    txt = open(path, encoding='utf-8', errors='ignore').read()
    docs = re.split(r'^--- !u!(\d+) &(-?\d+).*$', txt, flags=re.M)
    go = {}; tr = {}; mf = {}; mc = 0; comps = collections.Counter()
    for i in range(1, len(docs), 3):
        cls, fid, body = docs[i], docs[i + 1], docs[i + 2]
        if cls == '1':
            m = re.search(r'^  m_Name: (.*)$', body, re.M); go[fid] = (m.group(1).strip().strip('"') if m else '?')
        elif cls in ('4', '224'):
            g = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', body); f = re.search(r'm_Father: \{fileID: (-?\d+)\}', body)
            tr[fid] = (g.group(1) if g else None, f.group(1) if f else '0')
        elif cls == '33':
            g = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', body); m = re.search(r'm_Mesh: \{fileID: (-?\d+)(?:, guid: ([0-9a-f]+))?', body)
            if g and m: mf[g.group(1)] = (m.group(1), m.group(2))
        elif cls == '64': mc += 1
        comps[cls] += 1
    return go, tr, mf, mc, comps
def guids(root):
    d = {}
    for meta in glob.glob(root + '/**/*.meta', recursive=True):
        try:
            g = re.search(r'^guid: ([0-9a-f]+)', open(meta).read(), re.M)
            if g: d[g.group(1)] = meta[:-5]
        except Exception: pass
    return d
G = guids('ElBosque/Assets/_Project/Art') | guids('ElBosque/Assets/_Project/Scenes')
for scene in sys.argv[1:]:
    go, tr, mf, mc, comps = carga(scene)
    kids = collections.defaultdict(list)
    for t, (g, f) in tr.items(): kids[f].append(t)
    def cuenta(t): return 1 + sum(cuenta(c) for c in kids[t])
    src = collections.Counter(); porasset = collections.Counter()
    for g, (fid, guid) in mf.items():
        p = G.get(guid, 'integrada/otra' if guid else 'sin malla')
        tipo = 'FBX' if p.lower().endswith('.fbx') else ('malla generada (.asset)' if p.endswith('.asset') else p)
        src[tipo] += 1; porasset[os.path.basename(p)] += 1
    print('ESCENA %s: objetos=%d con malla=%d colisiones de malla=%d' % (os.path.basename(scene), len(go), len(mf), mc))
    print('   origen de las mallas:', dict(src))
    print('   mallas más repetidas:', porasset.most_common(8))
    raices = sorted(kids['0'], key=lambda t: -cuenta(t))
    for t in raices[:6]:
        print('   RAIZ %-28s %5d objetos' % (go.get(tr[t][0], '?')[:28], cuenta(t)))
        for c in sorted(kids[t], key=lambda t: -cuenta(t))[:14]:
            print('        %-34s %5d' % (go.get(tr[c][0], '?')[:34], cuenta(c)))
