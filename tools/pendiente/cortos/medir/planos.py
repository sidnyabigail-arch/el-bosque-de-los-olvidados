# Encuadres del corto «El carrete» en números, sin Unity: dónde cae cada actor en el cuadro (x e y de −1 a 1; las barras
# tapan |y| > 0,744) y cuánto ocupa su altura. Las posiciones salen de SandboxBuilder.Cortos.cs.
import math
V=lambda *a: list(a)
add=lambda a,b:[a[i]+b[i] for i in range(3)]
sub=lambda a,b:[a[i]-b[i] for i in range(3)]
mul=lambda a,k:[x*k for x in a]
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
ln=lambda a:math.sqrt(dot(a,a))
nrm=lambda a:mul(a,1/ln(a))
lerp=lambda a,b,u:[a[i]+(b[i]-a[i])*u for i in range(3)]
dist=lambda a,b:ln(sub(a,b))
def ease(u): u=min(max(u,0),1); return u*u*(3-2*u)
def project(cam,look,fov,p):
    f=nrm(sub(look,cam)); r=nrm(cross([0,1,0],f)); u=cross(f,r); d=sub(p,cam); z=dot(d,f); t=math.tan(math.radians(fov/2))
    if z<=0.05: return None
    return dot(d,r)/(z*t*16/9), dot(d,u)/(z*t), z
cat=V(-2,0.05,-15); frm=V(-5.2,0,-12.5); trip=V(-1.15,0,-12.5); stum=V(-.75,0,-12.55); hop1=V(-.87,0,-12.3); gath=V(-.72,0,-12.02)
fl=[V(-1,0,-12.05),V(-.58,0,-11.76),V(-.92,0,-11.74)]
puddle=V(2.62,0,-10.92); barrel=V(2.98,0,-10.2)
route=[V(-.1,0,-12.55),V(.75,0,-12.75),V(1.45,0,-12.55),V(1.9,0,-12.),V(2.12,0,-11.25)]
L=[0]
for i in range(1,len(route)): L.append(L[-1]+dist(route[i-1],route[i]))
def on_route(s):
    s=min(max(s,0),L[-1]); k=1
    while k<len(route)-1 and s>L[k]: k+=1
    return lerp(route[k-1],route[k],(s-L[k-1])/(L[k]-L[k-1]))
run=2.0; enter=.2; tripAt=enter+dist(frm,trip)/run; release=tripAt+8/30; landAt=release+.5; T=2*2/(0.85+.3); rolledAt=landAt+T
low=landAt+.5; flo=low+2.4; back=flo+3.2; end=back+1.6
print(f"suelta {release:.2f} · tropieza {tripAt:.2f} · cae {landAt:.2f} · deja de rodar en el corto {rolledAt:.2f} · plano bajo {low:.2f} · flores {flo:.2f} · vuelta {back:.2f} · fin {end:.2f} · camino {L[-1]:.2f} m")
creepT=2*(L[-1]-2)/.3
print(f"rueda solo hasta {rolledAt+creepT:.1f} s: {rolledAt+creepT-end:.1f} s con el jugador al mando")
def reel(t):
    if t<tripAt: return None
    if t<release: return None
    if t<landAt:
        u=(t-release)/.5; p=lerp(add(trip,[.14,.18,0]),route[0],u); p[1]+=.3*4*u*(1-u); return p
    if t<rolledAt:
        x=t-landAt; return on_route(.85*x+(.3-.85)*x*x/(2*T))
    x=min(t-rolledAt,creepT); return on_route(2+.3*x-.3*x*x/(2*creepT))
def pip(t):
    if t<enter: return frm
    if t<tripAt: return lerp(frm,trip,(t-enter)*run/dist(frm,trip))
    if t<tripAt+.42: return lerp(trip,stum,(t-tripAt)/.42)
    if t<flo+.1: return stum
    if t<flo+.45: return lerp(stum,hop1,(t-flo-.1)/.35)
    if t<flo+.95: return hop1
    if t<flo+1.35: return lerp(hop1,gath,(t-flo-.95)/.4)
    return gath
def shot(t):
    if t<tripAt-.35:
        u=ease(t/tripAt); return lerp(add(cat,[-.8,.62,-1.6]),add(cat,[-.72,.6,-1.42]),u),lerp(add(cat,[-.1,.4,2.4]),add(cat,[.02,.4,2.4]),u),40-2*u,"1 hombro del gato"
    if t<low:
        u=ease((t-tripAt+.35)/1.75); return lerp(V(.85,.4,-13.55),V(.82,.3,-13.45),u),lerp(add(trip,[.25,.42,0]),add(route[0],[.15,.08,-.04]),u),42-6*u,"2 el carrete salta"
    if t<flo:
        u=ease((t-low)/2.4); r=reel(t); return add(r,lerp([-.62,.2,-.34],[-.5,.24,-.6],u)),add(r,lerp([.55,.05,.3],[.45,.05,.7],u)),40-2*u,"3 a ras de suelo"
    return V(-1.85,1.25,-13.75),V(.35,.3,-12.0),32,"4 Pip y sus flores"
for t in [0,.6,1.2,1.8,2.4,2.54,2.75,2.95,3.1,3.25,3.4,3.7,3.9,4.5,5.2,6.2,6.4,7.0,7.6,8.2]:
    c,l,f,name=shot(t); out=[]
    items={"gato":(cat,.93),"pip":(pip(t),.78),"carrete":(reel(t),.08),"charco":(puddle,.02),"barril":(barrel,.66)}
    if t>=flo: items.update({f"flor{i}":(fl[i],.12) for i in range(3)})
    for k,(p,h) in items.items():
        if p is None: continue
        a=project(c,l,f,p); b=project(c,l,f,add(p,[0,h,0]))
        if a is None or b is None or abs((a[0]+b[0])/2)>1.6: continue
        out.append(f"{k} x {a[0]:+.2f} y {a[1]:+.2f}→{b[1]:+.2f} a {a[2]:.1f} m")
    print(f"{t:4.2f} {name}: "+"; ".join(out))
