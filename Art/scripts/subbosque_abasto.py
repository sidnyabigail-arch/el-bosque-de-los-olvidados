"""Abasto y galerías occidentales del Subbosque. Muebles y arcos en el marco de la pintura 06."""
import math
import os
import random
import sys

sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit_formas import MATERIALS, bloque, elipsoide, piece, tabla, termina, tubo


RGB={
    'SBAb_Roble':(118,78,66),'SBAb_Tabla':(160,107,75),'SBAb_Borde':(186,135,91),
    'SBAb_DuelaMiel':(170,115,79),'SBAb_DuelaOcre':(145,89,68),'SBAb_DuelaOscura':(120,81,67),
    'SBAb_Hierro':(95,87,97),'SBAb_Remache':(165,142,131),'SBAb_Forja':(70,64,68),
    'SBAb_VidrioLuz':(255,218,144),'SBAb_Cera':(233,193,137),'SBAb_Lino':(196,170,146),
    'SBAb_Estofado':(159,83,83),'SBAb_Urdimbre':(122,63,80),'SBAb_Cenefa':(210,142,93),
    'SBAb_Sillar':(132,111,151),'SBAb_SillarPardo':(117,103,134),'SBAb_Dovela':(147,127,158),
    'SBAb_Liquen':(128,139,86),'SBAb_LiquenSeco':(153,149,92),'SBAb_Junta':(83,72,97),
}
for k,rgb in RGB.items():
    gain=2.22 if 'Sillar' in k or 'Dovela' in k else 1.65
    MATERIALS[k]=tuple(min(.99,((v/255+.055)/1.055)**2.4*gain) for v in rgb)


def cart(px,py,h):
    d=6400*(55.2-h)/(py+1950)
    return (-3.483935+(px-768)*d/6400,h,-142.930677+d)


class Marco:
    def __init__(self,sitio,izq,der,fondo):
        px,py,h=sitio;a=cart(*izq,h);b=cart(*der,h);c=cart(*fondo,h);o=cart(px,py,h)
        self.u=(b[0]-a[0],b[2]-a[2])
        profundidad=(c[0]-b[0],c[2]-b[2])
        mano=1 if self.u[0]*profundidad[1]-self.u[1]*profundidad[0]>0 else -1
        factor=mano*math.hypot(*profundidad)/math.hypot(*self.u)
        self.v=(-self.u[1]*factor,self.u[0]*factor)
        # El escorzo proporciona el centro, el largo, el fondo y el giro. La
        # trama del tapete, las cuatro patas y la sillería se construyen a escuadra.
        self.a=(a[0]-o[0]+.5*(profundidad[0]-self.v[0]),
                a[2]-o[2]+.5*(profundidad[1]-self.v[1]))
    def pos(self,u,h,v):return (self.a[0]+u*self.u[0]+v*self.v[0],h,self.a[1]+u*self.u[1]+v*self.v[1])
    def cajon(self,p,u0,u1,h0,h1,v0,v1,mat):
        pts=[self.pos(u,h,v) for h in [h0,h1] for u,v in [(u0,v0),(u1,v0),(u1,v1),(u0,v1)]]
        p.mesh(pts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    def trazo(self,p,puntos,ancho,h,mat,cerrado=False):
        # Cinta dibujada a ras del tejido, con ancho en metros independiente del eje.
        xs=[self.pos(u,h,v) for u,v in puntos];verts=[];n=len(xs)
        for i,(x,y,z) in enumerate(xs):
            a=xs[(i-1)%n] if cerrado else xs[max(0,i-1)];b=xs[(i+1)%n] if cerrado else xs[min(n-1,i+1)]
            dx,dz=b[0]-a[0],b[2]-a[2];l=math.hypot(dx,dz) or 1
            verts.extend([(x-dz/l*ancho,y,z+dx/l*ancho),(x+dz/l*ancho,y,z-dx/l*ancho)])
        # Cara de arriba; el sentido queda uniforme incluso si los ejes originales están invertidos.
        caras=[]
        for i in range(n if cerrado else n-1):
            j=(i+1)%n;inds=[2*i,2*j,2*j+1,2*i+1];a,b,c=(verts[k] for k in inds[:3]);ny=(b[2]-a[2])*(c[0]-a[0])-(b[0]-a[0])*(c[2]-a[2]);caras.append(inds if ny>0 else inds[::-1])
        p.mesh(verts,caras,mat,recalc=False)


def asiento(p,m,altura,mesa):
    # Tablones longitudinales completos. La irregularidad afecta el canto, no la altura del tablero.
    n=4 if mesa else 2
    for j in range(n):
        u0,u1=.01,.99; vv=(j+.5)/n; a=m.pos(u0,0,vv);b=m.pos(u1,0,vv)
        tabla(p,(a[0],a[2]),(b[0],b[2]),math.hypot(*m.v)/n*.99,.075 if mesa else .07,'SBAb_Tabla' if j%3 else 'SBAb_Borde',altura-.065,j+40)
    for u in [.095,.905]:
        for v in ([.12,.88] if mesa else [.25,.75]):
            m.cajon(p,u-.026,u+.027,.01,altura-.08,v-.055,v+.052,'SBAb_Roble')
            m.cajon(p,u-.031,u+.031,.015,.065,v-.061,v+.060,'SBAb_DuelaOscura')
        m.cajon(p,u-.029,u+.029,.14,.18,.16,.84,'SBAb_Roble')
    for v in [.14,.86]:m.cajon(p,.065,.936,altura-.165,altura-.075,v-.035,v+.035,'SBAb_Roble')
    m.cajon(p,.095,.91,.12,.16,.480,.52,'SBAb_DuelaOscura')


def mesa():
    p=piece('Mesa_De_Comedor');m=Marco((634,798,0),(609,812),(697,785),(672,773));asiento(p,m,.63,True)
    x,_,z=m.pos(.57,0,.52)
    # Farol de sobremesa. La luz queda dentro de las cuatro caras, bajo un sombrero perforado.
    def anillo(y,d):return [(x+u*d,y,z+v*d) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    def perfil(y0,r0,y1,r1,mat):p.hull(anillo(y0,r0)+anillo(y1,r1),mat)
    perfil(.635,.115,.67,.121,'SBAb_Forja');perfil(.68,.089,.96,.095,'SBAb_VidrioLuz')
    for a,b in zip(anillo(.66,.110),anillo(.98,.114)):tubo(p,[a,b],[.015],'SBAb_Forja',1,5)
    perfil(.97,.133,1.06,.042,'SBAb_Forja');perfil(1.06,.035,1.10,.026,'SBAb_Remache')
    cable=[(x+.035*math.cos(j*math.pi/8),1.13+.049*math.sin(j*math.pi/8),z)for j in range(17)]
    tubo(p,cable,[.009],'SBAb_Forja',1,5)
    # La mesa de la pintura tiene dos pequeñas tazas y un paño doblado.
    for u,v in [(.21,.77),(.84,.31)]:
        xx,_,zz=m.pos(u,0,v)
        p.lathe([(.029,.64),(.043,.654),(.047,.698),(.037,.700),(.034,.684)],'SBAb_Lino',center=(xx,0,zz),segments=9)
    m.cajon(p,.13,.22,.631,.641,.28,.48,'SBAb_Lino')


def banco():
    p=piece('Banco_De_Comedor');m=Marco((680,819,0),(651,820),(725,797),(717,792));asiento(p,m,.33,False)


def alfombra():
    p=piece('Alfombra_Del_Mercado');m=Marco((703,816,.015),(679,847),(784,822),(710,781));rng=random.Random(166)
    m.cajon(p,0,1,0,.016,0,1,'SBAb_Urdimbre');m.cajon(p,.014,.986,.016,.020,.015,.985,'SBAb_Estofado')
    for margin,radius in [(.035,.018),(.065,.008)]:
        m.trazo(p,[(margin,margin),(1-margin,margin),(1-margin,1-margin),(margin,1-margin)],radius,.022,'SBAb_Cenefa',True)
    for u in [.18,.37,.60,.81]:
        for v,s in [(.18,1),(.82,-1)]:
            contour=[(u-.046,v),(u-.024,v+.040*s),(u+.007,v+.064*s),(u+.04,v+.02*s),(u+.003,v-.014*s),(u-.007,v+.010*s)]
            m.trazo(p,contour,.009,.024,'SBAb_Cenefa')
    for axis in [-1,1]:
        pts=[]
        for i in range(29):
            u=.17+.66*i/28;v=.50+axis*.095*math.sin(3.6*math.pi*i/28);pts.append((u,v))
        m.trazo(p,pts,.011,.025,'SBAb_Cenefa')
    for u in [.24,.39,.61,.76]:m.trazo(p,[(u,.5),(u+.026,.46),(u+.053,.5),(u+.027,.54)],.008,.026,'SBAb_Lino',True)
    # Orillo fino en el lado corto, dispuesto sobre la piedra y separado de la jugabilidad.
    for j in range(22):
        v=.02+j*.045;orig=m.pos(.004,.013,v);tip=m.pos(-rng.uniform(.008,.025),.004,v+.004)
        tubo(p,[orig,tip],[.010,.003],'SBAb_Estofado',1,3)


def barril():
    p=piece('Barril_Aduelado');p.push(scale=.84);rng=random.Random(165);cx,cz=0,.05
    h=1.04;perfil=[(.33,.025),(.37,.095),(.42,.31),(.44,.57),(.414,.82),(.355,1.00),(.340,h)]
    # Duela individual curvada en cinco estaciones y con cara interior en la boca, que queda abierta.
    for j in range(20):
        a=(j+.018)*2*math.pi/20;b=(j+.985)*2*math.pi/20;vs=[]
        for r,y in perfil:
            y*=.88
            for angle,rad in [(a,r),(b,r),(b,r-.033),(a,r-.033)]:vs.append((cx+rad*math.cos(angle),y,cz+rad*math.sin(angle)))
        faces=[]
        for k in range(len(perfil)-1):
            for l in range(4):faces.append((4*k+l,4*k+(l+1)%4,4*(k+1)+(l+1)%4,4*(k+1)+l))
        faces.extend([(3,2,1,0),tuple(4*(len(perfil)-1)+i for i in range(4))]);p.mesh(vs,faces,rng.choice(['SBAb_DuelaMiel','SBAb_DuelaOcre','SBAb_DuelaOscura']))
    for radi,y in [(.379,.11*.88),(.387,.94*.88)]:
        p.lathe([(radi-.018,y-.061),(radi+.002,y-.049),(radi+.009,y+.032),(radi-.012,y+.056)],'SBAb_Hierro',center=(cx,0,cz),segments=24)
        for k in range(8):
            a=k*math.pi/4;tubo(p,[(cx+radi*math.cos(a),y,cz+radi*math.sin(a)),(cx+(radi+.019)*math.cos(a),y,cz+(radi+.019)*math.sin(a))],[.014],'SBAb_Remache',1,5)
    p.lathe([(.302,.048),(.325,.056),(.337,.071)],'SBAb_DuelaOscura',center=(cx,0,cz),segments=20)
    p.pop()


def arco(nombre,pivote,a,b,c,alto,coronado):
    p=piece(nombre);m=Marco(pivote,a,b,c);rng=random.Random(326 if coronado else 212)
    ancho=math.hypot(*m.u);d=math.hypot(*m.v)
    # Dos jambas que llevan el arco sin una base de piedra atravesando el paso.
    pie=alto*.49; radios=[.38,.52]; curva=alto*.39; sillar=['SBAb_Sillar','SBAb_SillarPardo','SBAb_Dovela']
    for lado,u in enumerate([.055,.945]):
        for j in range(5):
            y0=j*pie/5+.006; y1=(j+1)*pie/5-.005
            asp=rng.uniform(-.008,.014);m.cajon(p,u-.066-asp,u+.069+asp,y0,y1,0,1,rng.choice(sillar))
        m.cajon(p,u-.089,u+.096,pie-.046,pie+.043,-.045,1.05,'SBAb_Dovela')
    n=13 if coronado else 11
    for j in range(n):
        a0=math.pi*(j+.014)/n;a1=math.pi*(j+.985)/n;pts=[]
        for depth in [-.016,1.02]:
            for t,rr,k in [(a0,radios[0],0),(a0,radios[1],1),(a1,radios[1],1),(a1,radios[0],0)]:
                pts.append(m.pos(.5+rr*math.cos(t),pie+(curva+.28*k)*math.sin(t),depth))
        p.mesh(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],rng.choice(sillar))
    if coronado:
        # Relleno de tímpano a ambos lados y albardilla rota.
        for j in range(7):
            u=(j+.5)/7; minimo=pie+(curva+.27)*math.sqrt(max(0,1-((u-.5)/.52)**2));yfin=alto+.19+rng.uniform(-.04,.06)
            if yfin-minimo>.08:m.cajon(p,u-.067,u+.067,minimo-.02,yfin,0,1,rng.choice(sillar))
            if j%4!=0:m.cajon(p,u-.070,u+.071,yfin-.045,yfin+.10,-.036,1.025,'SBAb_SillarPardo')
        for j in [0,1,2,4,6]:
            u=(j+.5)/7;m.cajon(p,u-.05,u+.056,alto+.22,alto+.26,-.02,.7,'SBAb_Liquen')
    else:
        # Un paño roto continúa la jamba oeste; queda claramente separado del vano limpio.
        for j in range(6):
            for i in range(2 if j<3 else 1):
                l=-.236+i*.125;m.cajon(p,l,l+.118,j*.30+.011,(j+1)*.30,0,.83,rng.choice(sillar))
        for j in range(3):m.cajon(p,-.243,-.11,1.80+j*.24,2.02+j*.24,.04,.74,rng.choice(sillar))
    # Líquen que sigue las fracturas y remates de las jambas; pequeños triángulos de hoja sobre el canto.
    for j in range(38 if coronado else 27):
        a0=rng.uniform(.05,3.10);u=.5+(.485+rng.uniform(-.017,.017))*math.cos(a0);h=pie+(curva+.245)*math.sin(a0)
        w=rng.uniform(.021,.052);v=rng.uniform(-.056,.24);pts=[m.pos(u-w,h,v),m.pos(u,h+.04,v-.02),m.pos(u+w,h,v+.04),m.pos(u,h-.07,v-.03)]
        p.mesh(pts,[(0,1,2),(0,2,3)],rng.choice(['SBAb_Liquen','SBAb_LiquenSeco']),recalc=False)
    for j in range(31):
        t=rng.uniform(.12,3.08);u=.5+.51*math.cos(t);h=pie+(curva+.276)*math.sin(t)
        if coronado and j%3:h=alto+.18+rng.uniform(-.035,.026)
        pos=m.pos(u,h,rng.uniform(-.05,.94))
        elipsoide(p,pos,(rng.uniform(.027,.077),.020,rng.uniform(.028,.065)),rng.choice(['SBAb_Liquen','SBAb_LiquenSeco']),1600+j,.23,1,1.7,False)
    for j in range(8):
        u=rng.choice([.06,.92])+rng.uniform(-.039,.039);y=rng.uniform(.36,pie-.16)
        m.cajon(p,u-.014,u+.009,y,y+.043,-.017,0,'SBAb_Liquen')


mesa();banco();alfombra();barril()
arco('Arco_Roto_A',(333,565,.55),(297,562),(387,557),(383,546),1.85,False)
arco('Arco_Roto_B',(134,503,.55),(77,501),(184,491),(179,480),1.85,True)
termina('Abasto del Subbosque',view='sur',fondo=(.135,.11,.19))
