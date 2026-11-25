"""Taller exterior de Nara, C08. Mallas a escuadra en ejes de Unity, frente hacia -Z."""
import json
import math
import random
import sys
from pathlib import Path

SCRIPTS=Path(__file__).resolve().parent
sys.path.insert(0,str(SCRIPTS))
import bpy
from kit_formas import MATERIALS, Vector, argv, elipsoide, piece, pieces, termina, tubo

ARTE=SCRIPTS.parent/'CumbresEco'
PALETA={
    'TalJunta':'#786c72','TalCal':'#bba5a1','TalCalLuz':'#d8bbac','TalCalGris':'#a596a2','TalCalRosa':'#c4aaa0','TalCalFria':'#928799',
    'TalMoldura':'#d3b4a3','TalPiedraFondo':'#645b68','TalRevoco':'#d4b59e','TalSombraRevoco':'#aa9392','TalLienzo':'#c5a890',
    'TalMadera':'#8b634b','TalMaderaClara':'#b88b60','TalMaderaParda':'#714c3f','TalMaderaSombra':'#56463d','TalTesta':'#d2a069',
    'TalTeja':'#ad5a49','TalTejaRoja':'#c36951','TalTejaRosa':'#ba786a','TalTejaSombra':'#92574f','TalTejaCanto':'#ce8162','TalBajoTeja':'#644d50',
    'TalLaton':'#b37b42','TalCobre':'#ac6e47','TalBronce':'#a87539','TalOro':'#edb95f','TalMetalSombra':'#765136','TalGarganta':'#654c45',
    'TalHierro':'#554f55','TalZinc':'#8a97a5','TalZincLuz':'#bdc0bb','TalZincSombra':'#586778',
    'TalCristal':'#c9ae77','TalCristalClaro':'#ffd68d','TalBrilloVidrio':'#ffe6ac','TalVentana':'#ffc65d','TalVentanaLuz':'#ffe4a4','TalVentanaOsc':'#e4aa5a',
    'TalAgua':'#548c9c','TalReflejo':'#98c5c1','TalAguaHondo':'#477781','TalHierba':'#829457','TalHoja':'#647950','TalHojaSol':'#aabd6d',
    'TalSarmiento':'#78805a','TalVioleta':'#9868b7','TalLila':'#ca91dd','TalFlor':'#ded3bc','TalFlorOro':'#dcaf54',
    'TalBarro':'#a37054','TalSuelo':'#6f5a44','TalTomate':'#c55337','TalTomateOro':'#de8245','TalTomateVerde':'#94a352',
    'TalLino':'#ead3ad','TalLinoSombra':'#d4bca2','TalTrapo':'#bc746d','TalTrapoSombra':'#a85f60','TalCuerda':'#b89769',
}
def lineal(v):
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

# El JSON usa sRGB como Unity. Los nodos de Blender reciben los mismos colores en espacio lineal.
MATERIALS.update({k:tuple(lineal(int(v[i:i+2],16)/255) for i in (1,3,5)) for k,v in PALETA.items()})
CAL=('TalCal','TalCalRosa','TalCalGris','TalCal','TalCalLuz','TalCalFria')
TEJA=('TalTeja','TalTejaRoja','TalTejaRosa','TalTeja','TalTejaSombra')
FOLLAJE=('TalHoja','TalHierba','TalHojaSol')

def cubo(p,x,y,z,w,h,d,m):
    p.box(x-w/2,x+w/2,y-h/2,y+h/2,z-d/2,z+d/2,m)

def tabla_entre(p,a,b,w,h,m):
    """Listón rectangular de sección constante, incluso si es vertical o una tornapunta."""
    a,b=Vector(a),Vector(b); eixo=(b-a).normalized()
    ayuda=Vector((0,0,1)) if abs(eixo.z)<.90 else Vector((0,1,0))
    v=eixo.cross(ayuda).normalized()*w*.5; t=eixo.cross(v).normalized()*h*.5
    vs=[tuple(o+i*v+j*t) for o in (a,b) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    p.mesh(vs,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)

def perfil(p,contorno,z0,z1,m):
    vs=[(x,y,z) for z in (z0,z1) for x,y in contorno]; n=len(contorno)
    caras=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    caras.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n));p.mesh(vs,caras,m)

def placa(p,carasuper,m,espesor=.04):
    vs=list(carasuper)+[(x,y-espesor,z) for x,y,z in carasuper]; n=len(carasuper)
    f=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    p.mesh(vs,f,m)

def rama(p,pts,r,m,n=7):
    p.sweep(pts,[r]*len(pts),m,segments=n,smooth=True)

def perno(p,x,y,z,r,m='TalOro'):
    p.frustum((x,y,z),(0,0,1),r,r,r*.5,8,m)

def gema(p,centro,rad,mat):
    x,y,z=centro;u,v,w=rad
    vs=[(x,y+v,z),(x+u,y,z),(x,y,z+w),(x-u,y,z),(x,y,z-w),(x,y-v,z)]
    p.mesh(vs,[(0,1,2),(0,2,3),(0,3,4),(0,4,1),(5,2,1),(5,3,2),(5,4,3),(5,1,4)],mat)

def cortada(p,centro,rad,mat,seed=1):
    elipsoide(p,centro,rad,mat,semilla=seed,relieve=.035,subdiv=1,liso=False)

def hoja(p,x,y,z,r,angulo,m):
    eje=Vector((math.cos(angulo),.22,math.sin(angulo)))*r
    ancho=Vector((-math.sin(angulo)*.46,.18,math.cos(angulo)*.46))*r
    base=Vector((x,y,z)); medio=base+.46*eje
    p.mesh([tuple(v) for v in (base,medio+ancho,base+eje,medio-ancho,medio+Vector((0,r*.27,0)),medio-Vector((0,r*.09,0)))],
           [(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)],m)

def arco(p,x,y,r,e,z0,z1,n=9):
    for i in range(n):
        a=math.pi*i/n+.009;b=math.pi*(i+1)/n-.009
        ext=r+e*(1.15 if i==n//2 else 1)
        pts=[(x+rr*math.cos(t),y+rr*math.sin(t)) for t,rr in ((a,r),(a,ext),(b,ext),(b,r))]
        perfil(p,pts,z0-(.025 if i==n//2 else 0),z1,CAL[(5*i+2)%len(CAL)])

def muro_arco(p,w,base,corona,r,arranque,d,z):
    """Muro con hueco pasante y enjutas de sección real, a ambos lados de la luz."""
    for signo in (-1,1):
        ancho=w*.5-r; x=signo*(r+ancho*.5)
        cubo(p,x,(base+corona)*.5,z,ancho,corona-base,d,'TalJunta')
        for fila in range(max(1,round((corona-base)/.48))):
            nf=max(1,round((corona-base)/.48)); h=(corona-base)/nf
            partes=2 if fila in (1,4) and ancho>1.1 else 1
            for j in range(partes):
                xx=x-ancho/2+(j+.5)*ancho/partes
                cubo(p,xx,base+(fila+.5)*h,z,ancho/partes-.016,h-.023,d+.03,CAL[(fila*2+j+signo)%len(CAL)])
    for i in range(10):
        a=math.pi*i/10;b=math.pi*(i+1)/10
        xa=r*math.cos(a);xb=r*math.cos(b)
        perfil(p,[(xa,arranque+r*math.sin(a)),(xb,arranque+r*math.sin(b)),(xb,corona),(xa,corona)],z-d*.48,z+d*.48,CAL[(i//2)%4])
    arco(p,0,arranque,r,.23,z-d*.56-.07,z+d*.56,11)
    for s in (-1,1):
        for yy in [arranque,base+.21]:
            cubo(p,s*(r+.15),yy,z,.42,.16,d+.16,'TalMoldura')

def ventana(p,x,y,z,w,h,semilla=1):
    """Ventana de arco retranqueada, marco real con cristales ámbar y reja."""
    r=w*.5; arr=y+h-r
    pts=[(x-r,y),(x+r,y),(x+r,arr)]+[(x+r*math.cos(math.pi*i/10),arr+r*math.sin(math.pi*i/10)) for i in range(1,11)]
    perfil(p,pts,z-.04,z+.055,'TalVentana');arco(p,x,arr,r,.10,z-.105,z+.04,9)
    cubo(p,x,y-.015,z,w+.33,.12,.24,'TalMoldura')
    for xx in (x-r-.045,x,x+r+.045): cubo(p,xx,(y+arr)*.5,z-.075,.075,arr-y,.085,'TalMaderaParda')
    cubo(p,x,arr-.08,z-.075,w,.065,.08,'TalMaderaParda')
    tabla_entre(p,(x,arr-.08,z-.075),(x-r*.65,arr+r*.73,z-.075),.063,.065,'TalMaderaParda')
    tabla_entre(p,(x,arr-.08,z-.075),(x+r*.65,arr+r*.73,z-.075),.063,.065,'TalMaderaParda')
    cubo(p,x,y+(arr-y)*.43,z-.075,w,.055,.075,'TalMaderaParda')
    for s in (-1,1): cubo(p,x+s*r*.52,y+(arr-y)*.66,z-.051,.12,(arr-y)*.23,.019,'TalVentanaLuz')

def banda_oct(p,wx,dz,y,h,corte,m):
    cor=[(-wx+corte,-dz),(wx-corte,-dz),(wx,-dz+corte),(wx,dz-corte),(wx-corte,dz),(-wx+corte,dz),(-wx,dz-corte),(-wx,-dz+corte)]
    vs=[(x,yy,z) for yy in (y,y+h) for x,z in cor]
    p.mesh(vs,[tuple(range(8)),tuple(range(15,7,-1))]+[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)],m)
    return cor

def canecillo(p,x,y,z):
    """Zapata curva del eave: testa labrada que recibe el vuelo y se ve desde el patio."""
    perfil(p,[(x-.09,y+.14),(x+.09,y+.14),(x+.085,y-.07),(x+.058,y-.18),
             (x-.055,y-.18),(x-.087,y-.07)],z-.09,z+.05,'TalMaderaParda')
    tabla_entre(p,(x,y-.17,z+.05),(x,y+.085,z-.30),.104,.135,'TalMadera')
    cubo(p,x,y+.092,z-.12,.20,.074,.43,'TalMaderaParda')

def cubierta_torre(p):
    eave=9.21;rise=1.82;wx=3.125;dz=2.84
    cor=banda_oct(p,wx,dz,eave,.12,.62,'TalBajoTeja')
    def v(a,b,t,s,extra=0):
        return ((a[0]+(b[0]-a[0])*s)*(1-.96*t),eave+.13+rise*t+extra,(a[1]+(b[1]-a[1])*s)*(1-.96*t))
    for i,a in enumerate(cor):
        b=cor[(i+1)%8]; placa(p,[v(a,b,0,0),v(a,b,0,1),v(a,b,1,1),v(a,b,1,0)],'TalBajoTeja',.08)
        for banda in range(5):
            t0=banda/5;t1=(banda+1)/5
            n=max(1,round(math.dist(a,b)*(1-(t0+t1)*.48)/.63))
            for j in range(n):
                s0=(j+.018)/n;s1=(j+1-.018)/n
                placa(p,[v(a,b,t0,s0,.048),v(a,b,t0,s1,.048),v(a,b,t1-.011,s1,.020),v(a,b,t1-.011,s0,.020)],TEJA[(13*i+7*banda+3*j)%len(TEJA)],.047)
        rama(p,[v(a,b,.015,0,.044),v(a,b,1,0,.042)],.063,'TalTejaCanto',7)

def hoja_de_hiedra(p, base, radio, lado, giro, mat):
    """Limbo lobulado desplegado sobre la piedra; el envés sobresale entre juntas."""
    borde=((0,0),(-.55,.20),(-.41,-.07),(-.93,-.34),(-.36,-.42),
           (0,-1.12),(.39,-.49),(.85,-.38),(.42,-.12),(.58,.13))
    x,y,z=base
    def punto(u,v,prof):
        u*=lado
        return (x+radio*(u*math.cos(giro)-v*math.sin(giro)),
                y+radio*(v*math.cos(giro)+u*math.sin(giro)),z+radio*prof)
    n=len(borde)
    vertices=[punto(u,v,-.19+.12*abs(u)) for u,v in borde]
    vertices.extend((punto(0,-.33,-.48),punto(0,-.32,.035)))
    caras=[(i,(i+1)%n,n) for i in range(n)]+[((i+1)%n,i,n+1) for i in range(n)]
    p.mesh(vertices,caras,mat)


def hiedra_de_la_torre(p):
    rng=random.Random(1237)
    for giro,ancho,plano,ramales in ((0,4.75,-2.275,6),(90,4.55,-2.375,3),
                                     (180,4.75,-2.275,2),(270,4.55,-2.375,3)):
        p.push(yaw=giro)
        # Un cordón en la junta de la imposta alimenta los vástagos que caen por las esquinas.
        rama(p,[(u*ancho,5.74+.045*math.cos(u*6),plano-.28) for u in (-.48,-.25,0,.28,.48)],
             .037,'TalSarmiento',6)
        for j in range(ramales):
            lado=-1 if j%2==0 else 1
            x=lado*ancho*rng.uniform(.21,.45)
            largo=rng.uniform(.72,2.18)+(0.86 if j in (0,3) else 0)
            curva=rng.uniform(0,math.tau)
            def apoyo(t):
                hueco=max(0,1-5*t)
                return (x+.17*math.sin(5*t+curva),5.77-largo*t,
                        plano-.16-.16*hueco-.02*math.sin(12*t+curva))
            rama(p,[apoyo(t/5) for t in range(6)],.023,'TalSarmiento',5)
            pasos=round(largo/.235)
            for k in range(pasos):
                t=(k+.28)/pasos
                xx,yy,zz=apoyo(t)
                signo=1 if k%2 else -1
                xx+=signo*.035
                hoja_de_hiedra(p,(xx,yy,zz),rng.uniform(.135,.235)*(1-.25*t),
                               signo,signo*rng.uniform(.35,.98),rng.choice(FOLLAJE))
                if k%4==0 and t<.52:
                    hoja_de_hiedra(p,(xx-signo*.11,yy+.03,zz+.017),.16,-signo,-signo*.7,'TalHoja')
                    gema(p,(xx,yy-.11,zz-.065),(.050,.044,.045),'TalFlorOro')
        p.pop()


def torre():
    p=piece('Torre_De_Nara');an=4.75;fo=4.55;corn=5.66
    banda_oct(p,2.47,2.36,0,.35,.26,'TalCalGris')
    # Caras del tambor inferior. Los sillares tienen canto real; cada lienzo lleva zócalos y ventana.
    for i in range(4):
        ancho=(an,fo)[i%2];dist=(fo,an)[i%2]*.5
        p.push(yaw=90*i);z=-dist
        cubo(p,0,2.94,z,ancho,5.28,.24,'TalJunta')
        rng=random.Random(781+i)
        for f in range(8):
            h=.6425; y=.35+h*(f+.5)
            n=3 if f%2==0 else 4
            for j in range(n):
                xx=-ancho*.5+(j+.5)*ancho/n
                cubo(p,xx,y,z-.023,ancho/n-.022,h-.026,.24,rng.choice(CAL))
        if i!=2: ventana(p,0,3.24,z-.156,1.06,1.73)
        else:
            cubo(p,0,4.12,z-.15,.76,1.22,.16,'TalMaderaSombra')
            for j in range(5):cubo(p,0,3.66+.19*j,z-.24,.74,.09,.11,'TalMadera')
        for s in (-1,1):
            for j in range(6):
                cubo(p,s*(ancho*.5-.16),.36+.854*(j+.5),z-.058,.36 if j%2 else .51,.811,.29,CAL[(i+j+1)%4])
        p.pop()
    for y,w,h,m in ((.31,2.45,.15,'TalMoldura'),(2.72,2.42,.13,'TalCalGris'),(5.51,2.5,.18,'TalCalFria'),(5.69,2.63,.245,'TalMoldura')):
        banda_oct(p,w,w-.12,y,h,.16,m)
    for i in range(4):
        p.push(yaw=i*90); w=an if i%2==0 else fo; z=-(fo if i%2==0 else an)*.5
        muro_arco(p,w,5.925,9.17,1.0,7.62,.39,z)
        cubo(p,0,9.06,z,w+.12,.17,.51,'TalMoldura')
        for i_c in range(7):
            # Debajo de cada faldón una cornisa separa el barro cocido de la cal.
            xx=(i_c-3)*(w-.54)/6
            canecillo(p,xx,9.07,z-.22)
        if i==2:
            # Las contraventanas de la cara de barlovento protegen el yugo. Sus palas
            # dejan pasar luz real entre hiladas y dan profundidad al campanario.
            for j in range(11):
                yy=6.08+j*.20
                r=1.0 if yy<7.62 else math.sqrt(max(0,1-(yy-7.62)**2))
                p.push(0,yy,z+.10)
                for k in range(2):
                    mitad=r-.048
                    if mitad<=.08:continue
                    xx=(k-.5)*r
                    v=[(xx+dx*.5*mitad,du+.22*dz,dz) for dx,du,dz in
                       ((-1,0,-.10),(1,0,-.10),(1,.10,-.10),(-1,.10,-.10),
                        (-1,0,.10),(1,0,.10),(1,.10,.10),(-1,.10,.10))]
                    p.mesh(v,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],"TalMaderaSombra")
                p.pop()
        p.pop()
    banda_oct(p,2.56,2.46,9.1,.16,.23,'TalCalLuz')
    cubierta_torre(p)
    hiedra_de_la_torre(p)
    return p

def tejas_dos_aguas(p,w,d,y,pico,semilla,filas=5):
    """Cumbrera en X. Dos faldones enteros, canto oscuro y tejas solapadas sin ejes sesgados."""
    rng=random.Random(semilla);eje=w*.5;prof=d*.5
    def punto(x,t,lado,dy): return (x,y+(pico-y)*t+dy,lado*prof*(1-t))
    for s in (-1,1):
        placa(p,[punto(-eje,0,s,0),punto(eje,0,s,0),punto(eje,1,s,0),punto(-eje,1,s,0)],'TalBajoTeja',.14)
        for f in range(filas):
            n=max(3,round(w/.52)); limites=[-eje]+[-eje+(j+(.5 if f%2 else 0))*w/n for j in range(1,n)]+[eje]
            for a,b in zip(limites,limites[1:]):
                u,v=f/filas,(f+1)/filas
                placa(p,[punto(a+.009,u,s,.062),punto(b-.009,u,s,.062),punto(b-.009,v-.005,s,.027),punto(a+.009,v-.005,s,.027)],rng.choice(TEJA),.057)
    rama(p,[(-eje,pico+.04,0),(eje,pico+.04,0)],.085,'TalTejaCanto',8)
    for s in (-1,1):
        for u in (-1,1):
            tabla_entre(p,(s*(eje-.035),y-.06,u*prof),(s*(eje-.035),pico-.06,0),.14,.18,'TalMaderaParda')

def maceta(p,x,z,y,r,semilla,flores=False):
    rng=random.Random(semilla);p.lathe([(r*.64,0),(r*.79,.04),(r*.91,r*1.12),(r,r*1.15),(r,r*1.34),(r*.78,r*1.34)],'TalBarro',(x,y,z),10)
    for j in range(8):
        a=j*math.tau/8+rng.uniform(-.2,.2); base=(x+r*.2*math.cos(a),y+r*1.25,z+r*.2*math.sin(a))
        hoja(p,*base,r*(.87+rng.random()*.4),a,rng.choice(FOLLAJE))
        if flores and j%2==0:
            gema(p,(x+r*.67*math.cos(a),y+r*(1.6+rng.random()*.3),z+r*.67*math.sin(a)),(r*.23,r*.18,r*.23),'TalFlor')

def lampara(p,x,y,z,r):
    tabla_entre(p,(x,y+r*1.8,z+.18),(x,y+r*1.8,z),.055,.055,'TalHierro')
    p.lathe([(r*.35,0),(r*.65,r*.2),(r*.86,r*.34),(r*.76,r*1.62),(r*1.09,r*1.7),(r*.30,r*2.18),(r*.12,r*2.35)],
        'TalBronce',(x,y,z),6,smooth=False)
    p.lathe([(r*.81,r*.39),(r*.9,r*1.49)],'TalVentanaLuz',(x,y,z),6,phase=.1,smooth=False)
    for a in range(6):
        an=a*math.tau/6+.10
        rama(p,[(x+r*.84*math.cos(an),y+r*.37,z+r*.84*math.sin(an)),(x+r*.93*math.cos(an),y+r*1.53,z+r*.93*math.sin(an))],r*.038,'TalHierro',4)

def portico():
    p=piece('Portico_Enflorado');w=3.48;x=.70;z=-1.20;arranque=1.48
    # El vano libre se centra a x +0,70. La hoja de Nara se instala por separado en la bisagra +0,11.
    for s in (-1,1):
        limite=x+s*.635; exterior=-.68 if s<0 else w/2
        cubo(p,(exterior+limite)/2,1.39,z,abs(exterior-limite),2.78,.32,'TalRevoco')
        for j in range(4):
            cubo(p,x+s*.748,.19+j*.354,z-.12,.24,.33,.42,CAL[(s+j)%4])
    for i in range(9):
        a=math.pi*i/9;b=math.pi*(i+1)/9
        perfil(p,[(x+.635*math.cos(a),arranque+.635*math.sin(a)),(x+.635*math.cos(b),arranque+.635*math.sin(b)),
                  (x+.635*math.cos(b),2.78),(x+.635*math.cos(a),2.78)],z-.14,z+.15,'TalRevoco')
    arco(p,x,arranque,.635,.22,z-.28,z+.14,11)
    for s in (-1,1):
        if s>0:
            cubo(p,s*(w*.5-.06),1.44,.035,.18,2.85,2.35,'TalRevoco')
        else:
            cubo(p,s*(w*.5-.06),2.79,.035,.14,.16,2.35,'TalMaderaParda')
        for q in (-1,1): cubo(p,s*(w*.5-.045),1.51,q*1.16,.16,3.02,.18,'TalMaderaParda')
        tabla_entre(p,(s*(w*.5-.03),2.22,-1.06),(s*(w*.5-.03),2.98,-.25),.095,.1,'TalMadera')
    cubo(p,0,1.43,1.14,w,2.83,.24,'TalCalRosa')
    cubo(p,0,2.82,-1.20,w+.15,.20,.24,'TalMaderaParda')
    p.push(.53,0,0)
    for s in (-1,1):cubeta(p,s*1.34,2.75,0,2.30,1.55)
    tejas_dos_aguas(p,3.02,2.68,2.98,4.94,31,5);p.pop()
    for xz in range(5):
        zbro=-1.18+xz*.52
        tabla_entre(p,(-2.035,3.03,zbro),(-.68,3.38,zbro),.092,.085,'TalMaderaParda')
    rng=random.Random(260)
    for i in range(18):
        xx=-1.88+i*.23;z0=-1.25+rng.uniform(-.10,.14);y0=3.14+rng.uniform(-.06,.30)
        final=.3+rng.random()*.76
        rama(p,[(xx,y0,z0),(xx+.03,y0-.23,z0-.09),(xx+.04,y0-final,z0-.10)],.024,'TalSarmiento',5)
        for j in range(3):
            hoja(p,xx+.055*j,y0-.10*j,z0,.28+rng.random()*.13,rng.uniform(0,math.tau),rng.choice(FOLLAJE))
        # Un racimo de glicinia es grueso en la base y acaba en dos o tres flores colgantes.
        # La distribución deja claros entre los racimos para ver la celosía y la entrada.
        if i%6!=3:
            largo=rng.uniform(.58,1.10)
            capas=rng.randint(4,6)
            for j in range(capas):
                t=j/(capas-1)
                y=y0-.11-t*largo
                tallo=(xx+math.sin(t*2+i)*.055,y,z0-.17-.055*t)
                petalos=max(2,round(4-2*t))
                for k in range(petalos):
                    giro=i*.6+j*.82+k*math.tau/petalos
                    r=.115*(1-.62*t)
                    centro=(tallo[0]+r*math.cos(giro),y+.028*math.cos(giro),tallo[2]+r*math.sin(giro))
                    px,py,pz=centro
                    ala=r*.89;alto=.14*(1-.40*t)
                    p.mesh([(px-ala,py+.02,pz),(px+ala,py+.02,pz),(px,py-alto,pz-r*.19),(px,py+.004,pz-r*.77)],
                           [(0,1,3),(1,2,3),(2,0,3),(0,2,1)],
                           'TalLila' if math.sin(giro)<-.30 else 'TalVioleta')
    for j in range(5):
        xx=-.64+(j%2)*.18;yy=.46+j*.37
        cubo(p,xx,yy,-1.368,.19+.08*(j%2),.11,.03,CAL[(j+2)%4])
    lampara(p,-.24,1.52,-1.40,.24)
    maceta(p,-1.39,-1.24,0,.25,34,True);maceta(p,1.48,-1.2,0,.21,39,True)
    return p

def cubeta(p,x,y,z,ancho,alza):
    """Hastial lateral completo, con contorno en su plano ZY."""
    p.push(x,y,z,yaw=90);perfil(p,[(-ancho/2,0),(ancho/2,0),(0,alza)],-.075,.075,'TalLienzo')
    for a,b in (((-ancho/2,0),(0,alza)),((ancho/2,0),(0,alza)),((0,0),(0,alza))):
        tabla_entre(p,(a[0],a[1],-.076),(b[0],b[1],-.076),.12,.1,'TalMaderaParda')
    p.pop()

def casa():
    p=piece('Casa_De_La_Chimenea');w=3.4;d=3.67;alero=3.45;cum=4.77
    cubo(p,0,.25,0,w+.09,.50,d+.09,'TalCalGris')
    for i in range(4):
        ancho=(w,d)[i%2]; prof=(d,w)[i%2]/2; p.push(yaw=i*90)
        cubo(p,0,1.86,-prof,ancho,3.14,.17,'TalRevoco')
        for h in (.47,1.22,2.6,3.29):
            cubo(p,0,h,-prof-.08,ancho+.13,.095,.14,'TalMaderaParda' if h>2.5 else 'TalCalRosa')
        for s in (-1,1):
            cubo(p,s*(ancho/2-.065),1.84,-prof-.07,.16,3.2,.19,'TalMaderaParda')
            for j in range(3):
                cubo(p,s*(ancho/2-.15),.46+j*.32,-prof-.085,.30 if j%2==0 else .42,.23,.12,CAL[(j+i+1)%4])
            tabla_entre(p,(s*(ancho*.5-.16),2.52,-prof-.10),(s*(ancho*.5-.72),3.28,-prof-.10),.11,.10,'TalMadera')
        if i==3:
            # Puerta de servicio en la trasera de la leñera, con marco, tablas y tirador.
            cubo(p,-.15,1.04,-prof-.1,.9,1.93,.10,'TalMaderaSombra')
            for j in range(5):cubo(p,-.50+j*.17,1.03,-prof-.17,.15,1.85,.08,'TalMadera')
            perno(p,.13,.98,-prof-.24,.067)
        else: ventana(p,.05,1.07,-prof-.10,.97,1.44)
        p.pop()
    for s in (-1,1):
        cubeta(p,s*w/2,alero-.1,0,d,1.41)
        p.push(s*(w/2+.07),alero-.12,0,yaw=(-90 if s<0 else 90))
        cubo(p,0,.47,-.04,.49,.67,.08,'TalVentana');cubo(p,0,.48,-.11,.05,.71,.06,'TalMaderaParda')
        cubo(p,0,.54,-.11,.53,.05,.06,'TalMaderaParda');p.pop()
    tejas_dos_aguas(p,3.95,4.29,alero,cum,49,6)
    xx=.78;zz=.63
    cubo(p,xx,4.91,zz,.62,1.13,.64,'TalJunta')
    for j in range(4):
        cubo(p,xx,4.5+j*.255,zz,.66,.225,.68,TEJA[(j+1)%4])
    cubo(p,xx,5.55,zz,.8,.19,.82,'TalTejaCanto')
    for sx,sz in ((0,-.32),(0,.32),(-.31,0),(.31,0)):
        cubo(p,xx+sx,5.68,zz+sz,.72 if not sx else .12,.09,.12 if not sx else .72,'TalTeja')
    cubo(p,xx,5.62,zz,.50,.03,.50,'TalPiedraFondo')
    return p

def campanilla(p,x,y,z,radio,altura,pequena=False):
    # El perfil recorre boca interior, hombro, labio vuelto y contracanto interno.
    perfiles=[(.32,.79),(.44,.81),(.51,.79),(.57,.65),(.61,.42),(.70,.24),(.84,.15),(.99,.105),(1,.055),(.95,.025),(.82,.052),(.75,.09),(.58,.21),(.47,.39),(.37,.65),(.16,.71)]
    n=10 if pequena else 32
    p.lathe([(r*radio,v*altura)for r,v in perfiles],'TalBronce',(x,y,z),n,smooth=True,cap=False)
    for rr,yy in ((.98,.082),(.78,.174),(.53,.74)):
        p.lathe([((rr-.024)*radio,yy*altura),(rr*radio,(yy+.015)*altura),((rr-.025)*radio,(yy+.032)*altura)],'TalOro',(x,y,z),n,smooth=True,cap=False)
    p.lathe([(radio*.09,.16*altura),(radio*.08,.72*altura)],'TalMetalSombra',(x,y,z),6 if pequena else 10)
    cortada(p,(x,y+.10*altura,z),tuple([radio*.135]*3),'TalOro')
    tubo(p,[(x-radio*.15,y+.79*altura,z),(x-radio*.17,y+.92*altura,z),(x,y+.97*altura,z),(x+radio*.17,y+.92*altura,z),(x+radio*.15,y+.79*altura,z)],[radio*.081],'TalOro',pasos=2,segmentos=6)
    p.lathe([(radio*.11,.93*altura),(radio*.11,altura)],'TalHierro',(x,y,z),8)

def veleta():
    p=piece('Veleta_De_La_Campanera')
    p.lathe([(.14,0),(.16,.065),(.07,.12),(.052,.99),(.085,1.02),(.053,1.18),(.02,1.21)],'TalBronce',segments=12)
    campanilla(p,0,.22,0,.25,.57,True)
    tabla_entre(p,(-.81,.94,0),(.82,.94,0),.065,.07,'TalOro')
    perfil(p,[(-.92,1.105),(-.68,1.08),(-.49,.94),(-.7,.79),(-.91,.78),(-.78,.94)],-.039,.039,'TalBronce')
    gema(p,(.84,.94,0),(.078,.075,.078),'TalOro')
    return p

def campana_torre():
    p=piece('Campana_De_La_Torre');campanilla(p,0,0,0,.83,1.55);return p

def mecanismo():
    p=piece('Mecanismo_Del_Oficio')
    # La cara tallada queda por detrás de las tres ruedas hermanas, en sus ejes medidos.
    for s in (-1,1):
        x=s*1.27
        cubo(p,x,.105,.03,.32,.21,.60,'TalCalFria')
        for j in range(4):
            cubo(p,x,.24+j*.34,.04,.27,.32,.42,CAL[(j+2)%4])
        cubo(p,x,1.47,.015,.32,.13,.48,'TalMoldura')
    cubo(p,0,.13,.03,2.73,.21,.51,'TalCalGris')
    cubo(p,0,.34,.20,2.42,.11,.10,'TalMaderaParda')
    cubo(p,0,2.15,.05,2.76,1.13,.34,'TalMaderaParda')
    for xx in (-1.31,1.31): cubo(p,xx,2.18,-.08,.15,1.12,.28,'TalCobre')
    for yy in (1.66,2.69): cubo(p,0,yy,-.08,2.84,.15,.30,'TalMaderaClara')
    for xx in (-1.31,1.31):
        for yy in (1.67,2.69):perno(p,xx,yy,-.25,.055,'TalMetalSombra')
    for i,(xx,zz) in enumerate(((-1.13,-.55),(-.22,-.46),(.69,-.36))):
        p.frustum((xx,2.227,zz+.06),(0,0,1),.34,.30,-zz+.04,18,'TalGarganta',smooth=True)
        perfilaro=[(xx+.355*math.cos(k*math.tau/18),2.227+.355*math.sin(k*math.tau/18),zz+.07) for k in range(19)]
        rama(p,perfilaro,.020,'TalCobre',4)
        # Las tres varillas llegan a mandos al alcance de la pata y no forman parte de las ruedas.
        rama(p,[(xx,.62,-.26),(xx,.87,-.19),(xx,1.72,-.13)],.045,'TalBronce')
        p.frustum((xx,.62,-.30),(0,0,1),.102,.11,.10,12,'TalOro')
    cubo(p,0,1.45,.055,2.47,.16,.21,'TalMadera')
    campanilla(p,-.18,.48,-.10,.32,.81,True)
    rama(p,[(-.18,1.21,-.1),(-.18,1.46,-.08)],.045,'TalLaton')
    # Travesaño trasero, tuercas y tapas de mantenimiento.
    for xx in (-1.13,-.22,.69):
        perno(p,xx,2.22,.235,.13,'TalHierro')
    return p

def hoja_puerta():
    p=piece('Hoja_De_Nara');w=1.21;arr=1.50; r=w*.5
    def alto(x): return arr+math.sqrt(max(0,r*r-(x-r)**2))
    for i in range(8):
        x0=i*w/8+.005;x1=(i+1)*w/8-.005
        perfil(p,[(x0,.018),(x1,.018),(x1,alto(x1)),((x0+x1)/2,alto((x0+x1)/2)),(x0,alto(x0))],-.045,.046,('TalMadera','TalMaderaClara','TalMadera','TalMaderaParda')[i%4])
    for y in (.37,1.34):
        cubo(p,.59,y,.055,1.12,.115,.055,'TalMaderaParda')
        perfil(p,[(.014,y-.046),(.56,y-.035),(.62,y),(.56,y+.035),(.014,y+.046)],-.073,-.046,'TalHierro')
        for x in (.07,.44):perno(p,x,y,-.08,.022,'TalBronce')
        p.frustum((.025,y-.123,0),(0,1,0),.037,.037,.25,8,'TalHierro')
    tabla_entre(p,(.09,.45,.07),(1.08,1.25,.07),.08,.075,'TalMadera')
    perno(p,.99,.92,-.071,.079,'TalMetalSombra')
    cortada(p,(.99,.92,-.089),(.049,.048,.051),'TalOro')
    return p

def invernadero():
    p=piece('Invernadero_De_Laton');p.push(yaw=90);w=4.58;d=3.92;wh=w/2;dh=d/2;y0=.69;h=2.74;pico=4.10
    for s in (-1,1):
        cubo(p,0,.31,s*(dh-.09),w,.62,.18,'TalJunta')
        cubo(p,s*(wh-.09),.31,0,.18,.62,d-.24,'TalJunta')
        for i in range(6):
            cubo(p,-wh+(i+.5)*w/6,.34,s*(dh-.10),w/6-.026,.57,.21,CAL[(i+2)%4])
            cubo(p,s*(wh-.10),.34,-dh+(i+.5)*d/6,.21,.57,d/6-.026,CAL[(i+1)%4])
        cubo(p,0,.64,s*(dh-.09),w,.12,.2,'TalBronce')
        cubo(p,s*(wh-.09),.64,0,.20,.12,d-.2,'TalBronce')
    # Interior con dos bancos de cultivo, cajones y arriostramiento: visible por la puerta y las claraboyas.
    for s in (-1,1):
        xx=s*1.18
        cubo(p,xx,1.03,.1,.77,.12,3.76,'TalMaderaParda')
        for z in (-1.45,.12,1.46):
            cubo(p,xx,.60,z,.12,.86,.12,'TalMadera')
            maceta(p,xx,z,1.1,.21,64+round((z+2)*10),False)
            for j in range(3):
                zz=z+(j-1)*.17; yy=1.40+j*.08
                hoja(p,xx,yy,zz,.43,j*2.2+s,'TalHierba')
                if (j+s)%2: cortada(p,(xx+.11,yy,zz),(.095,.09,.09),'TalTomateOro',j+5)
                hoja(p,xx+.08,yy+.29,zz,.55,j*2.17-s,'TalHojaSol')
            rama(p,[(xx,1.19,z),(xx-.06,1.62,z),(xx+.07,1.93,z+.06)],.029,'TalSarmiento',5)
            for j in range(2):
                gema(p,(xx+.17*(1-2*j),1.54+.24*j,z+.04),(.095,.10,.084),('TalTomate','TalTomateOro')[j])
    # Dos luces de cultivo cuelgan de los nervios de la cubierta. El botánico tiene luz al anochecer.
    for z in (-.92,.92):
        cubo(p,0,3.72,z,.027,.69,.027,'TalHierro')
        p.frustum((0,3.23,z),(0,1,0),.21,.046,.15,6,'TalBronce')
        p.lathe([(.024,3.07),(.116,3.13),(.108,3.21),(.063,3.24)],'TalVentanaLuz',(0,0,z),6)
    def vidrio(a,b,c,d):
        # Un paño individual. El latón y los cultivos siguen siendo opacos al traducir materiales en Unity.
        p.card([a,b,c,d],'TalCristalClaro',double=False)
        A,B,C,D=map(Vector,(a,b,c,d))
        p.card([tuple(A.lerp(D,.78)),tuple(A.lerp(D,.96)),tuple(D.lerp(C,.22))],'TalCristal',double=True)
        p.card([tuple(B.lerp(C,.10)),tuple(B.lerp(C,.18)),tuple(B.lerp(A,.10))],'TalCristal',double=True)
    def reflejo(a,b,c):
        p.card([a,b,c],'TalBrilloVidrio',double=True)
    for s in (-1,1):
        z=s*(dh-.015)
        for i in range(4):
            xx=-wh+.04+i*(w-.08)/3
            tabla_entre(p,(xx,.66,z),(xx,h,z),.075,.075,'TalHierro')
        cubo(p,0,1.52,z,w-.035,.071,.071,'TalLaton')
        cubo(p,0,h,z,w,.095,.082,'TalHierro')
        for i in range(3):
            x0=-wh+.075+i*(w-.08)/3;x1=-wh-.0+(i+1)*(w-.08)/3
            for ya,yb in ((.72,1.46),(1.58,h-.045)):
                vidrio((x0,ya,z),(x1,ya,z),(x1,yb,z),(x0,yb,z))
            reflejo((x0+.08,h-.26,z-.013*s),(x0+.10,h-.13,z-.013*s),(x0+.26,h-.08,z-.013*s))
        for xx in (-wh,wh): tabla_entre(p,(xx,h,z),(0,pico-.04,z),.09,.10,'TalLaton')
        p.card([(-wh+.05,h+.036,z),(wh-.05,h+.036,z),(0,pico-.10,z)],'TalCristalClaro',double=False)
        p.card([(-wh+.05,h+.036,z),(-wh+.48,h+.036,z),(-wh+.27,h+.18,z)],'TalCristal',double=True)
        tabla_entre(p,(0,h,z),(0,pico-.08,z),.08,.08,'TalHierro')
    for s in (-1,1):
        xx=s*(wh-.045)
        for j in range(5):
            z=-dh+.055+j*(d-.11)/4
            tabla_entre(p,(xx,.66,z),(xx,h,z),.09,.09,'TalHierro')
            tabla_entre(p,(xx,h,z),(0,pico-.035,z),.097,.088,'TalLaton')
        for yy in (1.56,h):
            cubo(p,xx,yy,0,.09,.088,d-.03,'TalHierro')
        for j in range(4):
            za=-dh+.092+j*(d-.11)/4;zb=-dh+.018+(j+1)*(d-.11)/4
            for ya,yb in ((.71,1.49),(1.62,h-.055)):
                if s==1 and j==1: continue
                vidrio((xx,ya,za),(xx,ya,zb),(xx,yb,zb),(xx,yb,za))
            # El segundo paño de la vertiente tiene una hoja de ventilación abierta sobre una bisagra.
            for k in range(2):
                a=k*.5+.012;b=(k+1)*.5-.012
                lift=.16 if j==1 and k==1 else 0
                A=(xx*(1-a),h+(pico-h)*a+lift,za);B=(xx*(1-a),h+(pico-h)*a+lift,zb)
                C=(xx*(1-b),h+(pico-h)*b,zb);D=(xx*(1-b),h+(pico-h)*b,za)
                vidrio(A,B,C,D)
                if j==1 and k==1: tabla_entre(p,A,B,.056,.05,'TalBronce')
        tabla_entre(p,(xx*.5,(h+pico)*.5,-dh),(xx*.5,(h+pico)*.5,dh),.071,.071,'TalHierro')
    cubo(p,0,pico-.04,0,.11,.08,d,'TalBronce')
    # Hoja de servicio abierta en el lateral derecho, con pomo y travesaño.
    xc=wh-.07;za=-dh+.055+(d-.11)/4
    for yy in (.72,1.57,2.61):
        tabla_entre(p,(xc,yy,za),(xc-.73,yy,za+.55),.055,.065,'TalLaton')
    tabla_entre(p,(xc-.73,.7,za+.55),(xc-.73,2.61,za+.55),.065,.065,'TalHierro')
    vidrio((xc,.75,za),(xc-.73,.75,za+.55),(xc-.73,2.58,za+.55),(xc,2.58,za))
    p.pop()
    # Bajante del canalón a registro enterrado. La tubería intermedia continúa bajo el firme hasta el aljibe.
    canal=[(1.36,3.10,-2.05),(1.6,2.94,-2.11),(1.63,2.72,-2.14),(1.64,.26,-2.14),(1.57,.09,-2.13)]
    p.sweep(canal,[.07,.075,.075,.078,.083],'TalCobre',segments=9,smooth=True,caps=False)
    cubo(p,1.61,.035,-2.115,.37,.065,.33,'TalPiedraFondo')
    for xx in (1.48,1.60,1.72):cubo(p,xx,.077,-2.12,.043,.025,.29,'TalHierro')
    for yy in (.55,1.92):p.lathe([(.079,0),(.10,.012),(.10,.056),(.079,.067)],'TalLaton',(1.64,yy,-2.14),8,cap=False)
    return p

def aljibe():
    p=piece('Aljibe_Circular');rng=random.Random(49);e=1.585
    def hilada(y0,y1,outer,inner,n,desf):
        for j in range(n):
            ini=(j+desf)*math.tau/n+.003;fin=(j+1+desf)*math.tau/n-.003
            ang=[ini,(ini+fin)/2,fin];vs=[]
            for h in (y0,y1):
                vs.extend((r*math.sin(a),h,r*math.cos(a)) for r in (outer,inner) for a in ang)
            caras=[(0,1,7,6),(1,2,8,7),(5,4,10,11),(4,3,9,10),(0,6,9,3),(2,5,11,8),
                   (0,3,4,1),(1,4,5,2),(6,7,10,9),(7,8,11,10)]
            p.mesh(vs,caras,rng.choice(CAL[:5]))
    hilada(0,.23,e,1.22,14,.5);hilada(.235,.79,1.49,1.23,14,0)
    hilada(.80,1.36,1.49,1.23,14,.49);hilada(1.37,2.17,1.49,1.23,14,0)
    hilada(2.19,2.54,e,1.24,15,.4)
    # Agua bajo el labio, centro suficientemente hondo para la boca de descarga.
    p.lathe([(1.235,2.23),(1.235,2.25)],'TalAgua',segments=40,smooth=False)
    for radio,offset in ((.15,.025),(.29,.085)):
        pts=[(.21+radio*math.sin(a*.22),2.268,offset+radio*math.cos(a*.22)) for a in range(17)]
        rama(p,pts,.018,'TalReflejo',5)
    z=-1.49
    # El blasón frontal cruza las juntas. Su propia placa sigue el cilindro de mampostería.
    angulos=[math.pi+0.25+(i-4)*.135 for i in range(9)]
    vs=[(1.50*math.sin(a),h,1.50*math.cos(a)) for h in (.75,2.11) for a in angulos]
    p.mesh(vs,[(i,i+1,i+10,i+9) for i in range(8)],'TalCalRosa',recalc=False)
    p.push(yaw=14)
    for pts in [[(0,.84),(0,1.67)],[(0,1.23),(-.22,1.36),(-.35,1.52)],[(0,1.41),(.23,1.55),(.32,1.69)],[(-.19,1.36),(-.21,1.55)],[(.16,1.52),(.16,1.67)]]:
        rama(p,[(x,y,z-.038+abs(x)*.10) for x,y in pts],.032,'TalCalLuz',6)
    p.pop()
    return p

def tuberia():
    p=piece('Tuberia_Al_Aljibe');r=.119
    # Desde la boca de descarga (pivote 0) se asciende hasta la acometida, con ambos extremos abiertos.
    pts=[(0,0,0),(0,.70,0),(.025,.87,.01),(.12,.98,.025),(.27,1.03,.035),
         (.62,1.05,.04),(.79,1.16,.05),(.86,1.37,.07),(.88,1.52,.09),
         (1.0,1.59,.11),(1.11,1.53,.13),(1.15,1.37,.135),(1.15,.04,.14)]
    p.sweep(pts,[r]*len(pts),'TalCobre',segments=8,smooth=True,caps=False)
    p.lathe([(r*.73,.01),(r*.73,.09),(r*.99,.10),(r,.008),(r*.74,.008)],'TalMetalSombra',segments=12,cap=False)
    for x,y,z in ((0,.16,0),(0,.67,0),(1.15,.21,.14),(1.15,1.33,.135)):
        p.lathe([(r*.99,0),(r*1.27,.025),(r*1.24,.077),(r,.091)],'TalLaton',(x,y,z),9,cap=False)
    # Registro de la acometida enterrada en el labio del aljibe, con dos tornillos de fijación.
    p.lathe([(.17,.035),(.18,.054),(.16,.08)],'TalHierro',(1.15,0,.14),12,cap=False)
    for zz in (-.12,.12): p.frustum((1.15,.075,.14+zz),(0,1,0),.021,.021,.022,4,'TalBronce')
    p.frustum((.50,1.02,0),(0,0,-1),.08,.055,.18,9,'TalMetalSombra')
    centro=(.50,1.02,-.205)
    for k in range(3):
        a=k*math.tau/3
        rama(p,[centro,(centro[0]+.15*math.cos(a),centro[1]+.15*math.sin(a),centro[2])],.024,'TalBronce',4)
    rama(p,[(centro[0]+.15*math.cos(i*math.tau/12),centro[1]+.15*math.sin(i*math.tau/12),centro[2]) for i in range(13)],.026,'TalHierro',4)
    return p

def lenera():
    p=piece('Lenera');rng=random.Random(748)
    for xx in (-.96,.96):
        for z in (-.36,.36):cubo(p,xx,.64,z,.115,1.23,.105,'TalMaderaParda')
        tabla_entre(p,(xx,.25,.39),(xx,1.17,-.36),.078,.078,'TalMadera')
    for i in range(8): cubo(p,-.86+i*.249,.61,.39,.222,1.15,.09,'TalMadera')
    for xx in (-.6,.6): cubo(p,xx,.093,0,.23,.14,.76,'TalMaderaParda')
    for j in range(3):
        zz=-.45+j*.30
        placa(p,[(-1.06,1.36+j*.028,zz),(1.06,1.36+j*.028,zz),(1.06,1.39+j*.028,zz+.295),(-1.06,1.39+j*.028,zz+.295)],
              ('TalMaderaClara','TalMadera','TalMaderaParda')[j],.063)
    for fila in range(3):
        n=5-fila
        for j in range(n):
            x=(j-(n-1)/2)*.350+rng.uniform(-.012,.014); y=.22+fila*.315; z=-.36+rng.uniform(-.04,.055)
            r=rng.uniform(.156,.19); ang=rng.uniform(0,1)
            p.frustum((x,y,z),(0,0,1),r,r*.93,.68+rng.uniform(-.02,.04),9,'TalMaderaParda',phase=ang,smooth=False)
            p.frustum((x,y,z-.008),(0,0,1),r*.90,r*.90,.012,9,'TalTesta',phase=ang)
            for rr in (.42,.68):
                # La huella del anillo queda a ras de la testa; un trazo cortado con anchura real, sin un tubo invisible por detrás.
                pts=[(x+r*rr*math.cos(a*.55+ang),y+r*rr*.83*math.sin(a*.55+ang),z-.014) for a in range(8)]
                vs=[(xx,yy+q*.0035,zz) for xx,yy,zz in pts for q in (-1,1)]
                p.mesh(vs,[(2*k,2*k+1,2*k+3,2*k+2) for k in range(7)],'TalMadera',recalc=False)
    return p

def tendedero():
    p=piece('Tendedero_De_Dos_Panos')
    for s in (-1,1):
        x=s*1.74
        p.frustum((x,0,0),(0,1,0),.078,.066,2.49,10,'TalMadera',smooth=False)
        p.lathe([(.095,2.38),(.095,2.41),(.069,2.45)],'TalBronce',(x,0,0),10)
        cortada(p,(x,2.56,0),(.078,.09,.078),'TalMaderaClara')
    def cuerda(x): return 2.435-.22*(1-(x/1.74)**2)
    pts=[(x,cuerda(x),0) for x in [-1.74,-1.43,-1.13,-.82,-.5,0,.49,.81,1.1,1.41,1.74]]
    rama(p,pts,.028,'TalCuerda',7)
    for k,(x0,x1) in enumerate(((-1.32,-.16),(.06,1.27))):
        n=9;m=4;vs=[]
        for j in range(m+1):
            t=j/m
            for i in range(n+1):
                u=i/n;x=x0+(x1-x0)*u
                # La caída del borde inferior no copia la comba del cable; hay tensión en las pinzas.
                y=cuerda(x)-.02-t*(1.13+.04*math.sin(u*3.7))-.10*(1-t)*math.sin(u*math.pi)
                z=.03+.075*math.sin(u*12+k)*(.45+.55*t)+.105*t*t*math.sin(3*u+.33*k)
                vs.append((x,y,z))
        for i in range(n):
            caras=[]
            for j in range(m):
                q=j*(n+1)+i; caras.append((q,q+1,q+n+2,q+n+1))
            p.mesh(vs,caras,('TalLino','TalLinoSombra','TalTrapo','TalTrapoSombra')[2*k+(i%5==1)],double=True)
        for x in (x0+.035,x1-.035):cubo(p,x,cuerda(x)+.015,-.018,.046,.13,.065,'TalMaderaClara')
    return p

def bancal():
    p=piece('Bancal_De_Tomates');rng=random.Random(210)
    cubo(p,0,.28,0,4.32,.41,1.28,'TalSuelo')
    for s in (-1,1):
        for j in range(2):
            cubo(p,0,.14+.23*j,s*.675,4.48,.19,.093,('TalMadera','TalMaderaClara')[j])
            cubo(p,s*2.16,.14+.23*j,0,.10,.19,1.37,('TalMadera','TalMaderaClara')[j])
        for x in (-2.13,-.72,.72,2.13):
            cubo(p,x,.32,s*.683,.105,.64,.10,'TalMaderaParda')
            perno(p,x,.42,s*.707,.024,'TalHierro')
    for i in range(9):
        x=-1.92+i*.48;y=.5;z=(-.217 if i%2 else .217);alto=.47+rng.random()*.23
        tabla_entre(p,(x-.04,.44,z+.07),(x,1.13+rng.random()*.16,z+.07),.037,.035,'TalMadera')
        rama(p,[(x,y,z),(x-.06,y+.23,z+.015),(x,y+alto,z+.055)],.029,'TalSarmiento',5)
        for q in range(8):
            a=q*2.41+i*.8;hh=.55+rng.random()*.41
            hoja(p,x,hh,z,.23+rng.random()*.16,a,rng.choice(FOLLAJE))
        for q in range(4):
            a=rng.random()*math.tau;r=rng.uniform(.094,.122)
            cortada(p,(x+.17*math.cos(a),.66+rng.random()*.34,z+.17*math.sin(a)),(r,r*.91,r),rng.choice(('TalTomate','TalTomate','TalTomateOro','TalTomateVerde')),i*7+q)
    return p

def regadera():
    p=piece('Regadera'); n=14
    p.lathe([(.273,.042),(.289,.045),(.3,.098),(.299,.14),(.28,.20),(.26,.73),(.235,.77),(.226,.80),(.184,.81),(.165,.79),(.173,.73),(.208,.70),(.231,.25)],'TalZinc',(0,0,0),n,smooth=True,cap=False)
    p.lathe([(.278,.049),(.294,.055),(.29,.089)],'TalZincLuz',segments=n,cap=False)
    p.lathe([(.185,.76),(.18,.785),(.16,.78),(.16,.735)],'TalZincSombra',segments=n,cap=False)
    p.lathe([(.230,.23),(.23,.24)],'TalZincSombra',segments=n)
    tubo(p,[(.02,.75,.01),(.08,1.19,.01),(.22,1.39,.01),(.43,1.40,.01),(.535,1.24,.015),(.48,.79,.025),(.27,.58,.02)],[.033,.04,.04,.04,.04,.033,.031],'TalZincLuz',pasos=2,segmentos=6)
    poro=Vector((-.73,.81,.015));ini=Vector((-.235,.24,0));eje=(poro-ini).normalized()
    p.frustum(tuple(ini),tuple(eje),.115,.065,(poro-ini).length,12,'TalZinc')
    p.frustum(tuple(poro),tuple(eje),.078,.137,.095,14,'TalZincLuz')
    fin=poro+eje*.093
    p.frustum(tuple(fin),tuple(eje),.126,.112,.012,14,'TalZincSombra')
    u=Vector((0,0,1));v=eje.cross(u).normalized()
    for i in range(7):
        a=i*math.tau/7
        p.frustum(tuple(fin+eje*.014+(.068*math.cos(a))*u+(.068*math.sin(a))*v),tuple(eje),.011,.011,.005,5,'TalHierro')
    return p

def guarda_paleta():
    usados={nombre for modelo in pieces for nombre in modelo.mats}
    dest=ARTE/'referencia'/'paletas'/'Cumbres_Taller.json';dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps({k:PALETA[k] for k in sorted(usados)},ensure_ascii=False,indent=2)+'\n')

for constructor in (torre,veleta,portico,mecanismo,casa,invernadero,aljibe,tuberia,lenera,tendedero,bancal,regadera,campana_torre,hoja_puerta):
    constructor()
guarda_paleta()
# La malla de cristal comparte objeto con la cerrajería pero tiene un slot transparente nativo.
# La utilidad común exporta todos los materiales opacos; se vuelven a guardar estos dos archivos con su BSDF real.
bpy.context.preferences.filepaths.save_version=0
termina(collection_name='Cumbres_Taller',view='iso',fondo=(.22,.23,.26))
for nombre,brillo,aspereza in (('TalBronce',.51,.37),('TalLaton',.5,.36),('TalOro',.55,.28),
                                ('TalCobre',.53,.36),('TalZinc',.39,.43),('TalZincLuz',.36,.39)):
    bsdf=bpy.data.materials[nombre].node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Metallic'].default_value=brillo;bsdf.inputs['Roughness'].default_value=aspereza
for nombre,alpha in (('TalCristalClaro',.16),('TalCristal',.44)):
    mat=bpy.data.materials[nombre]; bsdf=mat.node_tree.nodes.get('Principled BSDF')
    rgba=tuple(mat.diffuse_color[:3])+(alpha,);mat.diffuse_color=rgba
    bsdf.inputs['Base Color'].default_value=rgba;bsdf.inputs['Alpha'].default_value=alpha
    bsdf.inputs['Roughness'].default_value=.29; mat.surface_render_method='DITHERED'
    bsdf.inputs['Emission Color'].default_value=(.96,.42,.05,1)
    bsdf.inputs['Emission Strength'].default_value=.16
for nombre in ('TalVentana','TalVentanaLuz','TalVentanaOsc'):
    mat=bpy.data.materials.get(nombre)
    if mat:
        bsdf=mat.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Emission Color'].default_value=tuple(mat.diffuse_color)
        bsdf.inputs['Emission Strength'].default_value=.74
bpy.ops.wm.save_as_mainfile(filepath=argv[0])
bpy.ops.export_scene.fbx(filepath=argv[1],use_selection=False,object_types={'MESH'},mesh_smooth_type='FACE',
    apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',bake_space_transform=True,bake_anim=False)
