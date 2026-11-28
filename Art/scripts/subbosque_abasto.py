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
    """Frente a −z, ancho en x y apoyo en el centro físico de la pieza."""
    def __init__(self, cota, izquierda, derecha, fondo_m, centro_u=.5):
        a,b=cart(*izquierda,cota),cart(*derecha,cota)
        ancho=math.hypot(b[0]-a[0],b[2]-a[2])
        self.u=(ancho,0.0)
        self.v=(0.0,fondo_m)
        self.a=(-ancho*centro_u,-fondo_m*.5)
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
        # Pasamanería en relieve. Una banda cerrada tiene cara, reverso y
        # dos cantos: el FBX conserva el derecho aun al cambiar de base.
        nvert=len(verts);base=[(x,y-.004,z) for x,y,z in verts];caras=[]
        for i in range(n if cerrado else n-1):
            j=(i+1)%n;a,b,c,d=2*i,2*j,2*j+1,2*i+1
            caras.extend(((a,b,c,d),(a+nvert,d+nvert,c+nvert,b+nvert),
                          (a,a+nvert,b+nvert,b),(d,c,c+nvert,d+nvert)))
        if not cerrado:
            for k in (0,2*n-2):caras.append((k,k+1,k+1+nvert,k+nvert))
        p.mesh(verts+base,caras,mat)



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
    p=piece('Mesa_De_Comedor');m=Marco(0,(609,812),(697,785),.80);asiento(p,m,.73,True)
    p.push(dy=.10)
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
    p.pop()


def banco():
    p=piece('Banco_De_Comedor');m=Marco(0,(651,820),(725,797),.36);asiento(p,m,.40,False)


def alfombra():
    p=piece('Alfombra_Del_Mercado');m=Marco(.015,(679,847),(784,822),2.10);rng=random.Random(166)
    m.cajon(p,0,1,0,.016,0,1,'SBAb_Urdimbre');m.cajon(p,.014,.986,.016,.020,.015,.985,'SBAb_Estofado')
    # La cenefa del recorte es un doble cordón cobrizo con una línea
    # interior más fina. Su pie queda cosido al paño y el relieve asciende
    # entre 5 y 11 mm sobre él. Las intersecciones van a distinta cota.
    for margin,radius,h,mat in ((.024,.021,.026,'SBAb_Cenefa'),(.065,.014,.026,'SBAb_Cenefa'),
                                (.078,.006,.028,'SBAb_Lino')):
        m.trazo(p,[(margin,margin),(1-margin,margin),(1-margin,1-margin),(margin,1-margin)],
                radius,h,mat,True)
    # Friso de rombos y puntos espaciados en el vivo, también en los lados
    # cortos que quedan libres cuando se arriman dos bancos al tablero.
    for lado in range(4):
        count=13 if lado%2==0 else 10
        def orilla(t,d):
            return ((t,d),(1-d,t),(1-t,1-d),(d,1-t))[lado]
        for i in range(1,count):
            u=i/count;ww=.010 if lado%2==0 else .013
            pts=[orilla(u-ww,.046),orilla(u,.035),orilla(u+ww,.046),orilla(u,.057)]
            m.trazo(p,pts,.006,.029,'SBAb_Lino' if i%3==0 else 'SBAb_Cenefa',True)
    # Roseta central y lazos contrapuestos, compuestos con puntadas curvas
    # y remates bífidos como en el bordado viejo de la imagen.
    for j in range(6):
        a=j*math.tau/6
        def flor(t,r):
            return .50+math.cos(a+t)*r*.72,.50+math.sin(a+t)*r
        perfil=[flor(0,.039),flor(-.27,.095),flor(-.22,.15),flor(0,.188),
                flor(.22,.15),flor(.27,.095),flor(0,.039)]
        m.trazo(p,perfil,.012,.032,'SBAb_Cenefa')
    for sx in (-1,1):
        for sz in (-1,1):
            traza=[(.09,.05),(.135,.095),(.208,.105),(.275,.065),(.339,.021),
                   (.380,.027),(.396,.064),(.376,.09),(.352,.072)]
            m.trazo(p,[(.50+sx*u,.50+sz*v) for u,v in traza],.012,.029,'SBAb_Cenefa')
            traza=[(.204,.103),(.247,.157),(.275,.223),(.32,.269),(.359,.266),
                   (.368,.239),(.355,.216),(.335,.227)]
            m.trazo(p,[(.50+sx*u,.50+sz*v) for u,v in traza],.010,.031,'SBAb_Lino')
        relleno=[(.50+sx*.305,.5),(.50+sx*.327,.481),(.50+sx*.350,.5),(.50+sx*.327,.519)]
        m.trazo(p,relleno,.008,.031,'SBAb_Cenefa',True)
    for side in (-1,1):
        for j in range(24):
            v=.027+j*.041;u=0 if side==-1 else 1
            base=m.pos(u,.015,v);ext=u+side*rng.uniform(.023,.031)
            final=m.pos(ext,.001,v+rng.uniform(-.007,.007))
            tubo(p,[base,m.pos(u+.012*side,.010,v+.002),final],
                 [.010,.009,.003],'SBAb_Cenefa' if j%4 else 'SBAb_Lino',1,5)


def barril():
    p=piece('Barril_Aduelado');p.push(scale=.84);rng=random.Random(165);cx,cz=0,0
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


def cajon_mercancias():
    """Cajón de un solo bulto de abasto. Las duelas y el fondo cierran el volumen."""
    p=piece('Cajon_De_Mercancias')
    ancho,fondo,altura=.46,.44,.39
    hx,hz=ancho*.5,fondo*.5
    claro,medio,oscuro='SBAb_DuelaMiel','SBAb_Tabla','SBAb_Roble'
    # Los paneles van encajados entre las cuatro cantoneras, que son los apoyos.
    for sx in (-1,1):
        for sz in (-1,1):
            bloque(p,(sx*(hx-.021),altura/2,sz*(hz-.021)),(.042,altura,.042),medio,.004)
    for j in range(4):
        x=-.182+(j+.5)*.091
        tabla(p,(x,-.179),(x,.179),.091,.022,oscuro,.023,23+j,.002)
        tabla(p,(x,-.181),(x,.181),.091,.021,(medio,claro,medio,'SBAb_DuelaOcre')[j],.343,65+j,.002)
    for lado in range(4):
        lateral=lado%2==1; signo=1 if lado in (1,2) else -1
        medio_lado=(hz if lateral else hx)-.042
        largo=medio_lado*2
        def xyz(u,y,dist):
            return ((hx+dist)*signo,y,u) if lateral else (u,y,(hz+dist)*signo)
        def duela(u,y,dist,w,h,esp,mat,bisel=.003):
            bloque(p,xyz(u,y,dist),(esp,h,w) if lateral else (w,h,esp),mat,bisel)
        def tirante(a,b):
            dx,dy=b[0]-a[0],b[1]-a[1];largo=math.hypot(dx,dy)
            ox=-dy*.014/largo;oy=dx*.014/largo
            perfil=[(a[0]+ox,a[1]+oy),(b[0]+ox,b[1]+oy),
                    (b[0]-ox,b[1]-oy),(a[0]-ox,a[1]-oy)]
            vertices=[xyz(u,y,dist) for dist in (-.015,-.005) for u,y in perfil]
            p.mesh(vertices,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'SBAb_DuelaMiel')
        for fila in range(3):
            mat=('SBAb_DuelaOcre','SBAb_DuelaOscura','SBAb_Tabla')[(fila+lado)%3]
            duela(0,.074+(fila+.5)*.080,-.027,largo,.078,.025,mat)
        duela(0,.061,-.012,largo,.065,.025,oscuro)
        duela(0,.348,-.009,largo,.074,.028,medio)
        end=medio_lado-.012
        tirante((-end,.095),(end,.309))
        if not lateral:
            # Dos medias diagonales en la misma cara, ajustadas a la primera.
            tirante((-end,.309),(-.016,.214))
            tirante((.016,.193),(end,.095))
        for u in (-medio_lado+.014,medio_lado-.014):
            for y in (.061,.349):
                tubo(p,[xyz(u,y,.002),xyz(u,y,.006)],[.006,.005],'SBAb_Forja',1,5)


def arco(nombre,a,b,fondo,alto,coronado):
    p=piece(nombre);m=Marco(.55,a,b,fondo,.5 if coronado else .396);rng=random.Random(326 if coronado else 212)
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
        for j in range(2):
            y=1.80+j*.153
            m.cajon(p,-.241,-.112,y+.006,y+.150,.04,.74,rng.choice(sillar))
        # Piedra inferior más ancha y canto astillado con liquen sobre la testa.
        m.cajon(p,-.227,-.145,2.103,2.113,.12,.47,'SBAb_Liquen')
        # Cada soportal está arruinado por los cuatro costados: verdín en las
        # juntas posteriores y mordidas de piedra en el costado del paño roto.
        for k in range(5):
            m.cajon(p,-.239,-.228,.16+k*.28,.21+k*.28,.13,.42,'SBAb_LiquenSeco')
    for j in range(5):
        for u in (.056,.945):
            m.cajon(p,u-.044,u+.048,j*pie/5+.037,j*pie/5+.06,1.002,1.011,
                    rng.choice(('SBAb_SillarPardo','SBAb_Liquen')))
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


mesa();banco();alfombra();barril();cajon_mercancias()
arco('Arco_Roto_A',(297,562),(387,557),.65,1.85,False)
arco('Arco_Roto_B',(77,501),(184,491),.69,1.85,True)
termina('Abasto del Subbosque',view='sur',fondo=(.135,.11,.19))
