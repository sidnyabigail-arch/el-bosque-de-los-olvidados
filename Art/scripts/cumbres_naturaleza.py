"""Flora de las Cumbres y afloramientos. Una pieza centrada y editable por individuo o mata."""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit_formas import MATERIALS, Vector, bloque, elipsoide, lamina, piece, termina, tubo
from cumbres_muestras import pino, pigmento
from cumbres_paredes import fachada_roca, pena_de_la_gruta

PALETA={
    "CumRaizSombra":"928494","CumRaizHueso":"d9ccd0","CumRaizSol":"eee1dc",
    "CumFlor":"f1ebe0","CumFlorAzul":"a778c7","CumFlorMalva":"c79bd2","CumCentro":"d5a348",
    "CumTallo":"55674a","CumHoja":"75804e","CumHojaFresca":"99a16a","CumOcreHoja":"d69944",
    "CumAmbarHoja":"e7b757","CumHojaOro":"f2c963","CumOroUmbria":"9e7439","CumRocaLuz":"aba2ab",
    "CumRoca":"8b8799","CumRocaCara":"76788d","CumRocaFalla":"636477","CumCuarzo":"b6a8a6",
    "CumLiquenOro":"b2a260","CumMaceta":"b57b5c","CumMacetaBorde":"d09774","CumTierra":"53483d"
}
MATERIALS.update({k:pigmento(v) for k,v in PALETA.items()})
UP=Vector((0,1,0))

def tallo(p,base,punta,ancho,mat="CumTallo"):
    a=Vector(base);b=Vector(punta); c=(a+b)*.5
    c.x+=.015
    tubo(p,[a,c,b],[ancho,ancho*.8,ancho*.55],mat,pasos=1,segmentos=4)

def hoja_lanceolada(p,base,dir,largo,ancho,mat):
    base=Vector(base); dir=Vector(dir).normalized()
    lateral=dir.cross(UP)
    if lateral.length<.01: lateral=Vector((1,0,0))
    lateral.normalize()
    medio=base+dir*largo*.53+UP*largo*.13
    v=[base,medio+lateral*ancho*.5,medio+UP*.017,medio-lateral*ancho*.5,base+dir*largo]
    lamina(p,list(map(tuple,v)),[[0,1,2],[0,2,3],[1,4,2],[2,4,3]],mat,tuple(base-UP*.17),.65)

def margarita(p,centro,r,tono,rng):
    c=Vector(centro)
    base=rng.random()*math.tau
    for k in range(6):
        a=base+k*math.tau/6
        d=Vector((math.cos(a),rng.uniform(.13,.40),math.sin(a)))
        side=Vector((-d.z,0,d.x))
        v=[c,c+d*.57*r+side*.25*r,c+d*r+side*.13*r,c+d*1.03*r-side*.10*r,c+d*.54*r-side*.24*r]
        lamina(p,[tuple(x) for x in v],[[0,1,2,3,4]],tono,tuple(c-UP*.12),.82)
    p.frustum(tuple(c-UP*.008),(0,1,0),r*.23,r*.17,r*.18,6,"CumCentro")

def mata(nombre,seed,ancho,fondo,alto,tono,cuantos,base_y=0,p=None):
    p=piece(nombre) if p is None else p
    rng=random.Random(seed)
    for j in range(cuantos):
        a=j*2.40+rng.uniform(-.25,.25)
        dist=(.11+.77*math.sqrt(j/max(1,cuantos-1)))
        x=math.cos(a)*dist*ancho*.45; z=math.sin(a)*dist*fondo*.45
        h=alto*(1-dist*.35)*rng.uniform(.73,1)
        base=Vector((x,base_y,z))
        cima=base+Vector((math.cos(a)*ancho*.055,h,math.sin(a)*fondo*.065))
        tallo(p,base,cima,alto*.014)
        for n in range(2):
            phi=a+n*3+rng.uniform(-.25,.25)
            hoja_lanceolada(p,base+UP*(.02+h*.18*n),(math.cos(phi),.34,math.sin(phi)),alto*.52,alto*.15,"CumHojaFresca" if n else "CumHoja")
        margarita(p,cima,alto*rng.uniform(.14,.20),tono,rng)
    return p

def arbol_dorado():
    p=piece("Arbol_Dorado");rng=random.Random(342)
    pts=[(0,0,0),(-.10,.74,.02),(.02,1.25,.035),(.16,2.17,-.045),(.02,2.90,.0)]
    tubo(p,pts,[.18,.146,.12,.066,.018],"CumCorteza",pasos=3,segmentos=7)
    for k in range(4):
        a=k*1.63;d=Vector((math.cos(a),0,math.sin(a)))
        tubo(p,[tuple(d*.435),tuple(d*.25+UP*.07),tuple(d*.10+UP*.32)],[.009,.054,.07],"CumCorteza",pasos=2,segmentos=5)
    for j in range(8):
        a=j*2.40;h=1.20+j*.153
        alcance=.83 if j<5 else .68-j*.034
        d=Vector((math.cos(a),0,math.sin(a)))
        b=Vector((-.03,h,0)); c=b+d*(alcance*.54)+UP*.20; extremo=b+d*alcance+UP*.50
        tubo(p,[b,c,extremo],[.06,.043,.012],"CumCorteza",pasos=2,segmentos=5)
        for k in range(2):
            centro=extremo if not k else c+UP*.32
            # Follaje profundo, con varios manojos de hojas cuyo borde corta la silueta.
            baseMat=("CumOroUmbria","CumOcreHoja","CumAmbarHoja")[((j+k)%4)//2+int(j>5)]
            elipsoide(p,tuple(centro),(.33,.26,.29),baseMat,semilla=j*10+k,relieve=.18,subdiv=1,liso=False)
            for n in range(5):
                phi=n*2.4+j; direction=Vector((math.cos(phi),rng.uniform(-.24,.74),math.sin(phi))).normalized()
                lugar=centro+direction*rng.uniform(.16,.26)
                lateral=direction.cross(UP)
                if lateral.length<.01:lateral=Vector((1,0,0))
                v=lugar+lateral*rng.uniform(-.10,.10)
                largo=rng.uniform(.19,.30)
                w=lateral.normalized()*largo*.35; u=(direction+UP*.7).normalized()*largo
                # Un racimo dentado de avellano tiene una hoja frontal y dos lóbulos laterales.
                verts=[v,v+u*.28-w,v+u*.62-w*.55,v+u-w*.25,v+u*.75,
                       v+u*1.18+w*.28,v+u*.65+w*.63,v+u*.43+w*.98]
                p.mesh(list(map(tuple,verts)),[[0,1,2,3,4,5,6,7]],
                       ("CumAmbarHoja","CumOcreHoja","CumHojaOro")[(n+j+k)%3],double=False)
    return p

def bloque_roca(p,rng,centro,w,h,d,matA="CumRoca"):
    cx,cy,cz=centro; n=7
    ang=rng.random()*math.tau
    vers=[]
    anillos=[]
    offsetx=w*rng.uniform(-.18,.25);offsetz=d*rng.uniform(-.11,.15)
    forma=[rng.uniform(.75,1.03) for i in range(n)]
    for nivel,(y,r) in enumerate(((0,.87),(.19,1),(.70,.87),(1,.72))):
        anillo=[]
        for i in range(n):
            a=ang+math.tau*i/n
            fx=math.cos(a)*w*.5*r*forma[i]
            fz=math.sin(a)*d*.5*r*forma[i]
            py=y*h + ((i%3)-1)*h*(.035 if nivel else 0)
            anillo.append((cx+fx+offsetx*y+w*.15*y,cy+py+fx*.26*y,cz+fz+offsetz*y))
        anillos.append(anillo)
    mats=(matA,"CumRocaCara","CumRocaFalla","CumRocaLuz")
    for i in range(n):
        j=(i+1)%n
        for l in range(3):
            v=[anillos[l][i],anillos[l][j],anillos[l+1][j],anillos[l+1][i]]
            mat=mats[(i+(1 if l==1 else 0))%4]
            if l==2 and i%3==1:mat="CumRocaLuz"
            p.mesh(v,[[0,2,3],[0,1,2]],mat,recalc=False)
        v=[(cx+offsetx+w*.15,cy+h*1.026,cz+offsetz),anillos[3][j],anillos[3][i]]
        p.mesh(v,[[0,2,1]],"CumRocaLuz" if i%3 else matA,recalc=False)
    return (cx+offsetx+w*.15,cy+h*1.026,cz+offsetz)

def rocas(nombre,seed,w,h,d,muro=False):
    rng=random.Random(seed);p=piece(nombre)
    base=-h*.5 if muro else 0
    n=7 if muro else 4
    for j in range(n):
        a=j*2.40
        x=(j/(n-1)-.5)*w*.73 if muro else math.cos(a)*w*.23
        z=math.sin(a)*d*(.18 if muro else .20)
        ht=h*(1-.29*abs(x)/(w*.5))*rng.uniform(.69,.94) if j else h*.99
        wi=w*(.42 if muro else .61); de=d*rng.uniform(.69,.88)
        c=bloque_roca(p,rng,(x,base,z),wi,ht,de)
        # Placas en el pie y fallas oblicuas: la veta baja por una cara y vuelve bajo la visera.
        frente=z-de*.30
        if j%2==0:
            bloque_roca(p,rng,(x+wi*.14,base,frente),wi*.88,ht*(.39 if muro else .47),de*.66,"CumRocaCara")
        for i in range(3):
            u=(i+.55)/4
            x0=x+wi*(u-.50)*.77
            pts=[(x0-wi*.17,base+ht*.16,frente-de*.095),(x0,base+ht*.48,frente-de*.13),
                 (x0+wi*.15,base+ht*.64,frente-de*.10),(x0+wi*.23,base+ht*.81,frente-de*.04)]
            trazo=[(xp+v,yp,zp) for xp,yp,zp in pts for v in (-wi*.009,wi*.009)]
            p.mesh(trazo,[[0,1,3,2],[2,3,5,4],[4,5,7,6]],"CumRocaFalla",double=True)
        for k in range(8 if muro else 3):
            px,py,pz=c;dx=rng.uniform(-.14,.14)*wi;dz=rng.uniform(-.11,.11)*de
            color="CumLiquenOro" if k%3 else "CumHoja"
            verts=[(px+dx,py+.005,pz+dz),(px+dx+.09,py+.006,pz+dz-.035),(px+dx+.15,py+.012,pz+dz+.04),
                   (px+dx+.01,py+.014,pz+dz+.075)]
            p.mesh(verts,[[0,3,2],[0,2,1]],color,double=True)
    return p

def raices_grada():
    p=piece("Raices_En_La_Grada")
    for j in range(3):
        pts=[]
        for i in range(6):
            t=i/5;z=-.82+t*1.64
            pts.append((.074*math.sin(t*6.0+j*2)+.043*(j-1),.065+.25*math.sin(t*math.pi)**2+.022*j,z))
        radio=.058-j*.009
        tubo(p,pts,[radio*.42,radio*.88,radio,radio*.86,radio*.62,radio*.18],
             "CumRaizHueso" if j!=1 else "CumRaizSombra",pasos=3,segmentos=7)
        idx=2+j%2;x,y,z=pts[idx]
        tubo(p,[(x,y,z),(x+.07,y*.6,z+.14),(x+.14,.02,z+.32)], [.035,.021,.005],
             "CumRaizSol",pasos=2,segmentos=5)

def raices_puerta():
    p=piece("Raices_Del_Porton")
    for j in range(6):
        sign=1 if j%2 else -1
        a=1.50-j*.10
        pts=[(sign*(.23+j*.16),3.42,.11), (sign*(.33+j*.14),2.87,.05),
             (sign*(a-.28),2.25,-.11), (sign*(1.30-j*.12),1.49,-.17),
             (sign*(.97-j*.15),.82,-.16), (sign*(.20+j*.18),.04,-.22)]
        tubo(p,pts,[.10,.115,.10,.089,.067,.024],("CumRaizHueso","CumRaizSol","CumRaizSombra")[j%3],pasos=3,segmentos=7)
        for k in (2,4):
            x,y,z=pts[k]
            final_x=sign*(1.58-.06*j) if k==2 else -sign*.25
            tubo(p,[(x,y,z),(x+sign*.09,y-.21,z-.04),((x+final_x)*.5,y-.55,z+.04),(final_x,max(.035,y-1.0),-.17)],
                 [.06,.04,.028,.009],"CumRaizSol" if j%2 else "CumRaizHueso",pasos=2,segmentos=5)
    for dir in (-1,1):
        tubo(p,[(.86*dir,3.05,.02),(.69*dir,2.54,-.09),(.18*dir,2.16,-.23),
                (-.28*dir,1.74,-.21),(-.18*dir,1.06,-.15),(.59*dir,.12,-.21)],
             [.07,.083,.064,.062,.04,.012],"CumRaizHueso",pasos=2,segmentos=6)
    # Raíz longitudinal que une dos horquillas en la parte baja del umbral.
    tubo(p,[(-1.49,.075,-.16),(-.82,.13,-.26),(-.34,.10,-.19),(.76,.045,-.13)],
         [.037,.075,.059,.013],"CumRaizHueso",pasos=4,segmentos=6)

def maceta():
    p=piece("Maceta_De_Altura")
    for y,radio,alto,r2,mat in ((.01,.255,.11,.30,"CumMacetaBorde"),(.11,.29,.43,.414,"CumMaceta"),
            (.54,.414,.09,.42,"CumMacetaBorde"),(.64,.409,.058,.427,"CumMacetaBorde")):
        p.frustum((0,y,0),(0,1,0),radio,r2,alto,14,mat)
    p.frustum((0,.688,0),(0,1,0),.38,.378,.014,14,"CumTierra")
    mata("maceta",34,1.04,.95,.77,"CumFlor",8,.70,p)
    return p

if __name__=="__main__":
    pino("Pino_De_Cauce",5.69,4.20,3.75,106,5)
    arbol_dorado()
    mata("Cojin_De_Flores",73,1.71,.74,.66,"CumFlor",12)
    mata("Flores_De_Campanilla",195,1.1,.62,.48,"CumFlorAzul",10)
    maceta()
    rocas("Aguja_De_Esquisto",23,2.11,3.04,2.39)
    rocas("Laja_De_Cornisa",58,3.65,1.24,2.66)
    fachada_roca("Pared_De_Escalada",84)
    fachada_roca("Pared_Del_Taller",125)
    fachada_roca("Pared_Del_Glifo",190)
    pena_de_la_gruta()
    raices_grada()
    raices_puerta()
    termina("Flora y peñas de Cumbres","iso",(.27,.3,.35))
