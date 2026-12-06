import sys, numpy as np
from PIL import Image
def lee(p):
    im=Image.open(p).convert('RGB'); im=im.resize((960,int(960*im.height/im.width)),Image.LANCZOS)
    return np.asarray(im).astype(float)/255
def recorta_negro(a):
    # quita las bandas negras de cine
    f=a.max(axis=(1,2))>0.06; i=np.where(f)[0]
    return a[i[0]:i[-1]+1] if len(i) else a
def met(a):
    a=recorta_negro(a); L=(a*[0.2126,0.7152,0.0722]).sum(2)
    h,w=L.shape
    mx=a.max(2); mn=a.min(2); S=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-4),0)
    p=np.percentile(L,[5,50,95])
    # luz agrupada: luminancia media en bloques de 8x6; contraste entre bloques
    by,bx=6,8; B=np.array([[L[i*h//by:(i+1)*h//by, j*w//bx:(j+1)*w//bx].mean() for j in range(bx)] for i in range(by)])
    borde=np.concatenate([B[0],B[-1],B[1:-1,0],B[1:-1,-1]]).mean(); centro=B[2:4,2:6].mean()
    # temperatura: (R-B) medio en el 20% mas claro y en el 30% mas oscuro (sin negro puro)
    hi=a[L>=np.percentile(L,80)]; lo=a[(L<=np.percentile(L,35))&(L>0.02)]
    t=lambda x:(x[:,0]-x[:,2]).mean() if len(x) else 0
    # fracción de imagen en negro/sombra profunda y en luz
    return dict(p5=p[0],p50=p[1],p95=p[2],osc=(L<0.12).mean(),luz=(L>0.55).mean(),bloq=B.std()/max(B.mean(),1e-3),cb=centro/max(borde,1e-3),sat=S[L>0.05].mean(),tl=t(hi),ts=t(lo))
import glob
grupos=[l.split('=') for l in sys.argv[1:]]
print(f"{'grupo':34} p5   p50  p95  oscuro luz   bloques centro/borde sat  templuz tempsombra")
for nom,pat in grupos:
    ms=[met(lee(f)) for x in pat.split(',') for f in sorted(glob.glob(x))]
    if not ms: print(nom,'(nada)'); continue
    m={k:np.mean([d[k] for d in ms]) for k in ms[0]}
    print(f"{nom:34} {m['p5']:.2f} {m['p50']:.2f} {m['p95']:.2f}  {m['osc']*100:3.0f}%  {m['luz']*100:3.0f}%  {m['bloq']:.2f}    {m['cb']:.2f}      {m['sat']:.2f}  {m['tl']:+.2f}   {m['ts']:+.2f}   n={len(ms)}")
