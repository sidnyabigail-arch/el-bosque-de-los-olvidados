"""Casa de la campanera, C08. Kit de interior en metros de Unity. Frente local −Z.

Blender en background, ejecutar este archivo con -- /directorio/de/salida.
El .blend conserva el montaje en coordenadas de la estancia; cada malla tiene su pivote local.
"""
from math import cos, pi, sin, sqrt, tau
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from kit_formas import MATERIALS, U, bloque, elipsoide, piece, pieces

NOGAL='NaraNogal'; MIEL='NaraAbedul'; HIERRO='NaraHierro'; LATON='NaraBronce'
CREMA='NaraAvena'; PAPEL='NaraPapel'; AZUL='NaraIndigo'; TEAL='NaraPetroleo'; ROJO='NaraGrosella'
TERR='NaraGreda'; VERDE='NaraSalvia'; OSC='NaraPino'; LUZ='NaraChampan'
PALETA={
    NOGAL:(.14,.067,.045),MIEL:(.42,.23,.12),HIERRO:(.082,.09,.102),LATON:(.60,.35,.14),
    CREMA:(.76,.63,.42),PAPEL:(.88,.76,.55),AZUL:(.105,.17,.285),TEAL:(.055,.198,.208),
    ROJO:(.43,.10,.106),TERR:(.55,.226,.119),VERDE:(.275,.41,.232),OSC:(.088,.204,.150),
    LUZ:(.97,.71,.36),'NaraCiruela':(.245,.108,.162),'NaraNieve':(.67,.785,.815),
    'NaraHorizonte':(.475,.55,.64),'NaraCielo':(.35,.54,.63),'NaraJarabe':(.32,.096,.063)
}


def tabla(p,at,dim,mat,b=.009):
    bloque(p,at,dim,mat,bisel=b)


def hilo(p,points,r,mat,n=6):
    p.sweep(points,[r]*len(points),mat,segments=n)


def chapa(p,points,a,b,mat):
    n=len(points)
    v=[(x,y,z) for z in (a,b) for x,y in points]
    faces=[list(range(n)),list(range(n,2*n))[::-1]]
    faces.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
    p.mesh(v,faces,mat)


def torno(p,at,profile,mat,n=24):
    p.lathe(profile,mat,at,segments=n)


def ovalo(p,at,s,mat):
    elipsoide(p,at,s,mat,subdiv=2)


def rombo(p,x,y,z,w,h,mat):
    chapa(p,[(x,y+h),(x+w,y),(x,y-h),(x-w,y)],z,z+.0015,mat)


def hoja(p,base,punta,ancho,mat):
    a=Vector(base); b=Vector(punta); eje=b-a
    t=eje.cross(Vector((.14,.9,.32)))
    if t.length<.0001:t=eje.cross(Vector((1,0,0)))
    t.normalize()
    mid=a+eje*.54
    r=mid+Vector((0,ancho*.27,0))
    p.mesh([a,mid+t*ancho,b,mid-t*ancho,r],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],mat,double=True)


def rama(p,base,delta,largo_hoja,mat,seed):
    rng=random.Random(seed)
    a=Vector(base); d=Vector(delta)
    points=[a,a+d*.46+Vector((.012,0,.009)),a+d]
    hilo(p,points,.0035 if largo_hoja<.075 else .0055,'NaraPino')
    for k in range(1,6):
        t=.13+k*.132
        for j in (-1,1):
            ang=k*.67+j*1.48+rng.uniform(-.3,.3)
            l=largo_hoja*(1.25-.65*t)
            foot=a+d*t
            tip=foot+Vector((cos(ang)*l,j*.012+.020,sin(ang)*l))
            hoja(p,foot,tip,l*.23,mat if k%3 else VERDE)


def jarra(p,x,z,altura,r,mat):
    at=(x,0,z)
    torno(p,at,[(r*.47,.002),(r*.59,.012),(r*.85,.035),(r,.36*altura),
        (r*.95,.60*altura),(r*.63,.77*altura),(r*.68,.91*altura),
        (r*.83,altura),(r*.69,altura+.001),(r*.55,.87*altura)],mat)
    # Asa extruida y reborde pintado, boca oscura y angosta.
    hilo(p,[(x+r*.70,altura*.79,z),(x+r*1.20,altura*.83,z),
        (x+r*1.43,altura*.71,z),(x+r*1.42,altura*.55,z),
        (x+r*.89,altura*.38,z)],r*.125,mat,8)
    torno(p,at,[(r*.988,altura*.39),(r*.998,altura*.41)],CREMA)


def taza(nombre,mat,contraste):
    p=piece(nombre)
    torno(p,(0,0,0),[(.052,0),(.057,.007),(.057,.015),(.064,.024),
        (.078,.059),(.081,.095),(.077,.116),(.077,.120),(.070,.120),(.068,.113),
        (.072,.089),(.063,.049),(.045,.028),(.006,.022)],mat,36)
    torno(p,(0,0,0),[(.0775,.114),(.0783,.117),(.0768,.121),(.0703,.121)],contraste,36)
    torno(p,(0,0,0),[(.0787,.068),(.0802,.073)],contraste,32)
    hilo(p,[(.070,.094,0),(.090,.101,0),(.111,.100,0),(.121,.087,0),
        (.124,.072,0),(.119,.055,0),(.102,.045,0),(.075,.041,0)],.0088,mat,10)
    # Ramita de enebro pintada sobre ambos costados, bajo el labio.
    for base in (pi*.52,pi*1.5):
        for k in range(5):
            ang=base+(k-2)*.20
            def pared(th,y):
                return (.0814*cos(th),y,.0814*sin(th))
            y=.084+(k-2)*.0015
            hilo(p,[pared(ang-.11,y-.003),pared(ang+.09,y)],.0015,contraste)
            hilo(p,[pared(ang-.02,y-.001),pared(ang+.075,y+.009)],.0014,contraste)


def conserva(p,x,z,r,h,mat,fruta,tapa):
    at=(x,0,z)
    torno(p,at,[(r*.72,.001),(r*.87,.008),(r*.96,.028),(r,.077),
        (r*.96,h*.69),(r*.91,h*.78),(r*.73,h*.84),(r*.73,h*.91)],mat,28)
    # Tapa de tela: la tela cae en festones distintos del perfil liso de la vasija.
    n=28;verts=[]
    for j in range(3):
        for i in range(n):
            a=tau*i/n; r2=r*([.61,.79,.91][j]+(.044*cos(7*a) if j==2 else 0))
            y=h*([1,.965,.820][j])+(.010*sin(7*a+.32) if j==2 else 0)
            verts.append((x+r2*cos(a),y,z+r2*sin(a)))
    faces=[list(range(n))]
    faces.extend((j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for i in range(n) for j in range(2))
    p.mesh(verts,faces,tapa,recalc=False)
    torno(p,at,[(r*.796,h*.926),(r*.813,h*.948)],MIEL,28)
    # Etiqueta curva con silueta de baya / pera, sin lenguaje inventado.
    n=8;verts=[]
    for k,y in enumerate([h*.265,h*.59]):
        for i in range(n+1):
            a=-pi/2+(i/n-.5)*1.30
            verts.append((x+(r+.0015)*cos(a),y+.002*cos(a*4),z+(r+.0015)*sin(a)))
    p.mesh(verts,[(i,i+1,n+2+i,n+1+i) for i in range(n)],PAPEL,double=True)
    if fruta=='baya':
        for dx,dy in [(-.012,0),(.012,0),(0,-.013)]:
            ovalo(p,(x+dx,h*.42+dy,z-r-.002),(.011,.013,.003),ROJO)
    else:
        ovalo(p,(x,h*.416,z-r-.003),(.016,.020,.004),fruta)
    hilo(p,[(x,h*.47,z-r-.003),(x+.009,h*.50,z-r-.003)],.0025,OSC)


def despensa():
    p=piece('DespensaDeInvierno')
    conserva(p,-.46,.055,.115,.293,'NaraJarabe','baya',CREMA)
    conserva(p,-.213,.073,.092,.235,TEAL,VERDE,'NaraCiruela')
    conserva(p,-.350,-.126,.082,.193,'NaraCiruela','baya',CREMA)
    jarra(p,.155,.111,.29,.075,'NaraHorizonte')
    # Registro semanal abierto al alcance de las patas. Lomo, bordes y dos columnas de asientos.
    tabla(p,(.160,.012,-.121),(.29,.024,.218),NOGAL,.006)
    for side in (-1,1):
        verts=[(.16,-.004+.030,-.22),(.16+side*.14,.037,-.21),
               (.16+side*.14,.040,-.025),(.16,.027,-.024)]
        p.mesh(verts,[(0,1,2,3)],PAPEL,double=True)
        for j in range(5):
            z=-.184+j*.028
            hilo(p,[(.16+side*.021,.032,z),(.16+side*.055,.036,z+.001),
                (.16+side*(.106+j%2*.012),.040,z-.002)],.0016,'NaraCiruela')
    # Cazo de agua, con asa libre. Un cordel ata un manojo de salvia junto al registro.
    x,z=.494,-.011
    torno(p,(x,0,z),[(.042,.004),(.066,.018),(.080,.062),(.082,.077),
          (.074,.078),(.070,.061),(.054,.029),(.027,.021)],HIERRO)
    torno(p,(x,0,z),[(.074,.070),(.074,.071)],'NaraCielo')
    hilo(p,[(x+.058,.065,z+.01),(x+.102,.083,z+.055),(x+.188,.102,z+.17)],.012,MIEL)
    for k in range(3):
        rama(p,(-.065,.019,-.155),(.090+k*.021,.014,.07+k*.023),.031,VERDE,41+k)


def huerto():
    p=piece('HuertoDeVentana')
    torno(p,(0,0,0),[(.118,.008),(.157,.026),(.188,.075),(.183,.089)],TERR)
    torno(p,(0,0,0),[(.104,.043),(.124,.074),(.158,.244),(.176,.249),(.174,.291),
                    (.156,.291),(.151,.268)],'NaraGreda')
    torno(p,(0,0,0),[(.154,.271),(.151,.273)],NOGAL)
    for k in range(11):
        a=tau*k/11
        rama(p,(.083*cos(a),.272,.083*sin(a)),
             (.112*cos(a),.21+.13*(k%3)/2,.112*sin(a)),.084,VERDE if k%2 else OSC,12+k)
    for k in range(3):
        a=k*2.13; x,z=.1*cos(a),.1*sin(a)
        hilo(p,[(x,.279,z),(x+.033,.522,z+.024),(x+.048,.642,z+.016)],.003,OSC)
        for j in range(5):
            b=j*tau/5
            ovalo(p,(x+.048+.013*cos(b),.643+.009*sin(b),z+.016+.012*sin(b)),(.011,.007,.007),PAPEL)


def ventana():
    p=piece('VidrieraDeLaNevada')
    # Vidriera de retales: el contorno recorta cada sierra y el firmamento a un arco común.
    r=.461; spring=.782
    cont=[(-r,.026),(r,.026)]+[(r*cos(i*pi/40),spring+r*sin(i*pi/40)) for i in range(41)]
    chapa(p,cont,-.010,.014,'NaraCielo')
    xsen=[-.460,-.370,-.290,-.205,-.135,-.070,.015,.092,.183,.252,.326,.406,.460]
    perfiles=[
        ([.49,.58,.54,.65,.59,.69,.63,.74,.65,.60,.64,.54,.51],'NaraHorizonte',-.016),
        ([.40,.43,.49,.47,.54,.60,.54,.47,.53,.56,.48,.44,.45],'NaraNieve',-.020),
        ([.25,.29,.35,.32,.37,.38,.35,.42,.46,.42,.37,.39,.33],AZUL,-.024)]
    for alturas,mat,z in perfiles:
        chapa(p,[(-.460,.027),(.460,.027)]+list(reversed(list(zip(xsen,alturas)))),z,z+.001,mat)
    p.frustum((-.17,.898,-.012),(0,0,-1),.077,.077,.005,28,'NaraChampan')
    for i in range(11):
        x=-.423+i*.082; y=.156+.077*sin(i*1.45); h=.08+.06*(i%4)/3
        chapa(p,[(x,y+h),(x-h*.24,y+h*.46),(x-h*.16,y+h*.46),
                 (x-h*.36,y),(x+h*.33,y),(x+h*.16,y+h*.46),(x+h*.23,y+h*.46)],
             -.030,-.027,'NaraPetroleo')
    for x in (-.48,.48):
        tabla(p,(x,.397,-.030),(.046,.80,.074),NOGAL)
    arco=[(.482*cos(i*pi/36),spring+.482*sin(i*pi/36),-.029) for i in range(37)]
    hilo(p,arco,.029,NOGAL,8)
    hilo(p,[(.459*cos(i*pi/36),spring+.459*sin(i*pi/36),-.032) for i in range(37)],.009,LATON)
    for x in [-.158,.158]:
        tabla(p,(x,(spring+sqrt(r*r-x*x))*.5,-.034),(.011,spring+sqrt(r*r-x*x),.014),HIERRO,.002)
    tabla(p,(0,.46,-.034),(.91,.013,.013),HIERRO,.002)
    tabla(p,(0,.012,-.041),(1.084,.065,.158),MIEL,.014)


def cortinas():
    p=piece('CortinasDeLana')
    hilo(p,[(-.655,1.135,-.14),(.655,1.135,-.14)],.015,LATON,10)
    for s in [-1,1]:
        ovalo(p,(s*.674,1.135,-.14),(.032,.024,.024),MIEL)
        # Los pliegues convergen donde ciñe el cordón y vuelven a abrirse bajo el nudo.
        ys=[1.116,1.07,.89,.66,.43,.285,.20,.06,-.035]
        internos=[.245,.255,.282,.313,.371,.413,.392,.370,.349]
        externos=[.63,.64,.64,.627,.600,.554,.571,.59,.607]
        def punto(t,row):
            x=internos[row]+(externos[row]-internos[row])*t
            zz=-.135-.032*cos(t*5*pi+row*.10)-.009*sin(row*.7)
            yy=ys[row]+(.016*cos(t*5*pi) if row==8 else 0)
            return (s*x,yy,zz)
        cols=16
        verts=[punto(j/cols,i) for i in range(len(ys)) for j in range(cols+1)]
        p.mesh(verts,[(i*(cols+1)+j,i*(cols+1)+j+1,(i+1)*(cols+1)+j+1,(i+1)*(cols+1)+j)
                       for i in range(len(ys)-1) for j in range(cols)],TEAL,double=True)
        for t,material in [(0,LATON),(.13,CREMA),(.85,AZUL)]:
            hilo(p,[(x,y,z-.003) for x,y,z in [punto(t,i) for i in range(len(ys))]],.004,material)
        for k in range(4):
            x=s*(.305+k*.09)
            tab=[(x,1.102,-.131),(x,1.147,-.133),(x,1.149,-.154),(x,1.107,-.151)]
            hilo(p,tab,.009,TEAL)
        hilo(p,[(s*.412,.294,-.175),(s*.473,.276,-.182),(s*.550,.294,-.156),
                (s*.568,.224,-.170)],.008,MIEL)
        torno(p,(s*.568,.154,-.171),[(.016,0),(.020,.010),(.008,.049),(.012,.055),(.009,.068)],LATON,12)


def libro(p,x,base,z,w,h,mat,lean):
    # El canto de páginas queda al este; lomo redondo y dos nervios hacia el banco.
    def caja(x1,x2,y1,y2,z1,z2,m):
        v=[(x+u+lean*v,base+v,z+d) for d in (z1,z2) for u,v in
           [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]]
        p.mesh(v,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],m)
    caja(-w*.42,w*.42,.008,h-.010,-.052,.093,CREMA)
    for s in (-1,1):caja(s*w*.45-.004,s*w*.45+.004,0,h,-.069,.098,mat)
    caja(-w*.49,w*.49,0,h,-.076,-.050,mat)
    for yy in [.045,h-.044]:
        caja(-w*.48,w*.48,yy,yy+.009,-.079,-.074,LATON)
    if w>.070:rombo(p,x+lean*h*.56,h*.56+base,z-.081,.013,.026,CREMA)


def oficio():
    p=piece('RepisaDeAfinacion')
    # Repisa larga: libros a un extremo, campana desmontada y herramientas al otro.
    tabla(p,(0,.032,0),(1.47,.064,.262),NOGAL,.013)
    tabla(p,(0,.054,-.126),(1.48,.022,.031),MIEL,.007)
    for x in [-.56,.54]:
        chapa(p,[(x-.043,0),(x+.044,0),(x+.032,-.14),(x,-.171),(x-.029,-.139)],
              .046,.110,MIEL)
        hilo(p,[(x,-.119,.074),(x,-.058,-.028),(x,-.014,-.100)],.017,NOGAL)
        p.frustum((x,-.084,.045),(0,0,-1),.011,.008,.008,10,LATON)
    for i,(x,w,h,mat,incl) in enumerate([(-.599,.092,.264,TEAL,-.09),(-.503,.077,.216,ROJO,-.08),
                   (-.412,.086,.304,NOGAL,-.06),(-.320,.070,.282,AZUL,.02),(-.243,.072,.209,MIEL,.10)]):
        libro(p,x,.065,-.012,w,h,mat,incl)
    # Badajo en cuero y campana de prueba con vuelta interior de fundición.
    x=.011
    torno(p,(x,.065,-.02),[(.094,.005),(.10,.011),(.102,.022),(.081,.033),(.065,.080),
         (.059,.126),(.049,.156),(.027,.173),(.014,.177)],LATON,32)
    torno(p,(x,.064,-.02),[(.103,.015),(.102,.020)],MIEL,32)
    hilo(p,[(x-.013,.242,-.018),(x-.018,.262,-.018),(x,.277,-.018),
        (x+.017,.266,-.018),(x+.016,.242,-.018)],.006,HIERRO)
    tabla(p,(.33,.094,-.004),(.261,.058,.189),MIEL)
    tabla(p,(.33,.117,-.002),(.254,.014,.186),NOGAL,.004)
    # Mango torneado del martillo con cabeza de doble cara.
    hilo(p,[(.222,.137,-.069),(.342,.139,-.015),(.444,.145,.022)],.014,MIEL)
    hilo(p,[(.411,.146,.070),(.466,.148,-.016)],.022,HIERRO,8)
    # Una cuerda de repuesto enrollada en un colgador lateral.
    p.frustum((.593,.094,.055),(0,0,-1),.019,.017,.16,14,LATON)
    for i in range(3):
        hilo(p,[(.594+(.048+.004*i)*cos(tau*j/23),-.035+.121*sin(tau*j/23),
                 -.087-.005*i) for j in range(24)],.006,CREMA)
    hilo(p,[(.625,-.104,-.097),(.653,-.175,-.100),(.65,-.209,-.091)],.006,CREMA)


def tejido():
    p=piece('PañoDeLasDosTazas')
    # Tejido continuo: tramo horizontal, vuelta blanda sobre la arista frontal y caída corta.
    secciones=[(.39,.007),(.23,.007),(.05,.007),(-.16,.007),(-.365,.006),
               (-.407,.002),(-.427,-.011),(-.434,-.037),(-.440,-.088),(-.446,-.147)]
    def punto(x,i):
        z,y=secciones[i]
        frac=max(0,(i-4)/5)
        return (x,y+.0018*cos(26*x)+frac*.007*cos(34*x),z+frac*.0075*sin(x*19))
    def franja(x0,x1,mat):
        steps=max(1,int((x1-x0)/.032))
        vs=[punto(x0+(x1-x0)*k/steps,i) for i in range(len(secciones)) for k in range(steps+1)]
        p.mesh(vs,[(i*(steps+1)+k,i*(steps+1)+k+1,(i+1)*(steps+1)+k+1,(i+1)*(steps+1)+k)
                   for i in range(len(secciones)-1) for k in range(steps)],mat,double=True)
    # Orillos de lana con dientes de sierra y pequeños pinos del telar de montaña.
    cortes=[(-.284,-.272,ROJO),(-.272,-.262,CREMA),(-.262,-.249,TEAL),
            (-.249,-.243,MIEL),(-.243,-.199,AZUL),(-.199,.199,TEAL),
            (.199,.243,AZUL),(.243,.249,MIEL),(.249,.262,TEAL),(.262,.272,CREMA),(.272,.284,ROJO)]
    for a,b,m in cortes:franja(a,b,m)
    for i in range(11):
        z=-.335+i*.068
        for side in [-1,1]:
            x=side*.221
            pts=[(x,.011,z-.022),(x+side*.012,.011,z),(x,.011,z+.022),(x-side*.012,.011,z)]
            p.mesh(pts,[(0,1,2,3)],CREMA,double=True)
    for i in range(8):
        x=-.213+i*.061
        hilo(p,[(x-.026,-.061,-.452),(x,-.087,-.454),(x+.027,-.062,-.452)],.0028,CREMA)
    for i in range(29):
        x=-.270+i*.019
        a=punto(x,len(secciones)-1)
        hilo(p,[a,(x+.002,a[1]-.018,a[2]-.003),(x+.006*sin(i*.9),a[1]-.035,a[2]-.005)],
             .0028,CREMA if i%4 else ROJO,5)


def alfombra():
    p=piece('AlfombraDeTelar')
    def patch(vertices,material,y=.006):
        area=sum(x*vertices[(i+1)%len(vertices)][1]-z*vertices[(i+1)%len(vertices)][0]
                 for i,(x,z) in enumerate(vertices))
        if area<0:vertices=list(reversed(vertices))
        p.mesh([(x,y,z) for x,z in vertices],[tuple(range(len(vertices)))],material,recalc=False)
    def rect(x,z,w,h,material,y):
        patch([(x-w/2,z-h/2),(x+w/2,z-h/2),(x+w/2,z+h/2),(x-w/2,z+h/2)],material,y)
    rect(0,0,1.93,1.70,ROJO,.003)
    rect(0,0,1.85,1.62,CREMA,.005)
    rect(0,0,1.827,1.597,AZUL,.007)
    rect(0,0,1.65,1.43,TEAL,.009)
    for x in [-.865,.865]:
        for i in range(14):
            z=-.728+.112*i
            patch([(x-.026,z),(x,z+.034),(x+.026,z),(x,z-.034)],CREMA,.010)
    for z in [-.757,.757]:
        for i in range(17):
            x=-.800+i*.100
            patch([(x-.033,z),(x,z+.023),(x+.033,z),(x,z-.023)],CREMA,.010)
    for i in range(30):
        x=-.902+i*.062
        for s in [-1,1]:
            hilo(p,[(x,.004,s*.850),(x+.006*sin(i),.005,s*(.882+.008*(i%3)))],.0034,CREMA,5)


def cenefa():
    p=piece('FrisoDelTaller')
    tabla(p,(0,0,0),(1.98,.144,.079),NOGAL)
    tabla(p,(0,.070,-.034),(2,.032,.078),MIEL)
    tabla(p,(0,-.070,-.039),(2,.021,.066),MIEL)
    for i in range(9):
        x=-.87+i*.216
        rombo(p,x,0,-.041,.036,.021,TEAL)
        if i%2==0:rombo(p,x,0,-.045,.016,.010,CREMA)


def retablo():
    """Retablo fijo en el origen del vestíbulo. Los marcos y las tablillas siguen independientes."""
    p = piece('RetabloDeLasTablillas')
    centros = (-1.50, -.55, .40)
    centro = -.55

    # Un guardapolvo común une los tres puestos; los cantos se recortan en forma de ménsula.
    chapa(p, [(-1.945,1.66),(-1.89,1.73),(-1.78,1.73),(-1.74,1.76),
              (.64,1.76),(.68,1.73),(.79,1.73),(.845,1.66),
              (.80,1.59),(-1.90,1.59)], 2.738,2.814,NOGAL)
    tabla(p,(centro,1.739,2.743),(2.73,.036,.157),MIEL,.009)
    tabla(p,(centro,1.754,2.732),(2.66,.018,.165),NOGAL,.006)
    tabla(p,(centro,1.617,2.731),(2.65,.014,.018),MIEL,.004)
    # Una greca punteada toma su ritmo del friso del taller. Se repite igual en cada puesto.
    for x in centros:
        for desplazamiento in (-.15,-.075,0,.075,.15):
            rombo(p,x+desplazamiento,1.666,2.733,.021,.016,MIEL)
        # Placa de fondo embutida en el reverso de la ventana de cada marco.
        # El frente de las tablas instaladas queda más cerca de la sala que este plano.
        tabla(p,(x,1.242,2.819),(.480,.445,.014),HIERRO,.008)
        for lado in (-1,1):
            xx=x+lado*.276
            chapa(p,[(xx-.031,.980),(xx+.031,.980),(xx+.031,1.488),
                     (xx+.047,1.535),(xx+.055,1.591),(xx-.055,1.591),
                     (xx-.047,1.535),(xx-.031,1.488)],2.755,2.819,NOGAL)
            tabla(p,(xx,1.267,2.751),(.016,.504,.012),MIEL,.004)
        # Travesaño bajo, retirado del borde inferior de las tablillas (y=1,02).
        tabla(p,(x,.974,2.779),(.637,.064,.078),NOGAL,.012)
        tabla(p,(x,.993,2.747),(.620,.019,.048),MIEL,.005)
    # Paños verticales detrás de las juntas blancas entre sillares, con entrecalles estrechas.
    for x in (-1.025,-.075):
        tabla(p,(x,1.286,2.802),(.324,.679,.036),NOGAL,.009)
        chapa(p,[(x-.106,1.041),(x+.106,1.041),(x+.124,1.082),(x+.124,1.469),
                 (x+.085,1.519),(x-.085,1.519),(x-.124,1.469),(x-.124,1.082)],
              2.774,2.789,TEAL)
        # Herraje con remaches de montaje, ajeno a los signos narrativos del puzle.
        for y in (1.077,1.478):
            ovalo(p,(x,y,2.773),(.010,.010,.006),LATON)
    return p


def carpinteria():
    # Cada junta de la piedra tiene un fondo, incluso al girar hacia el pórtico.
    p=piece('PuertaDeLaCampanera')
    tabla(p,(0,1.49,3.08),(8.24,3.04,.06),NOGAL)
    for lado in (-1,1):
        if lado<0: tabla(p,(-4.08,1.5,0),(.05,3.04,6.12),NOGAL)
        if lado>0:
            for s in (-1,1):
                tabla(p,(4.08,1.5,s*2.04),(.05,3.04,2.06),NOGAL)
        tabla(p,(lado*2.95,1.52,-3.12),(2.16,3.1,.08),NOGAL)
        # Zócalo a la altura de la mesa. Los perfiles del este se interrumpen al llegar al arco.
        for y,h,d,m in ((.38,.76,.06,MIEL),(.07,.134,.088,NOGAL),(.70,.089,.092,NOGAL),(.77,.022,.105,LATON)):
            tabla(p,(lado*2,y,2.828),(4,h,d),m)
            tabla(p,(lado*3,y,-2.828),(2,h,d),m)
            for s in (-1,1):
                tabla(p,(lado*3.816,y,s*2.025),(d,h,1.93),m)
        for j in range(10):
            x=lado*(.20+j*.4)
            tabla(p,(x,.38,2.79),(.037,.6,.039),NOGAL,.006)
            if j>4:tabla(p,(x,.38,-2.79),(.037,.6,.039),NOGAL,.006)
    tabla(p,(-3.825,.375,0),(.06,.75,2.24),MIEL)
    # Los paños laterales del arco tapan la franja que faltaba entre jamba y muro.
    tabla(p,(0,1.5,-3.303),(4.15,3.05,.054),NOGAL)
    for lado in (-1,1):
        for j in range(5):
            tabla(p,(lado*(1.293+j*.156),1.491,-3.016),(.153,2.99,.144),MIEL)
        for y in (.1,.79,1.82,2.70):
            tabla(p,(lado*1.598,y,-2.937),(.862,.094,.102),NOGAL)
        tabla(p,(lado*1.936,1.5,-2.906),(.121,3.0,.121),NOGAL)
    # Las hojas quedan dentro del arco. Los tiradores no rozan la cámara
    # cuando se acerca al límite sur del espacio de juego.
    for j in range(12):
        x=(j-5.5)*.145
        alto=1.75+sqrt(max(0,.887**2-x*x))
        tabla(p,(x,alto*.5,-3.210),(.144,alto,.12),NOGAL if j in (5,6) else MIEL)
    for lado in (-1,1):
        for y in (.27,1.55):
            tabla(p,(lado*.48,y,-3.141),(.68,.086,.053),HIERRO)
            for x in (.19,.65,.75):
                ovalo(p,(lado*x,y,-3.112),(.021,.021,.012),LATON)
        tabla(p,(lado*.145,.946,-3.124),(.099,.185,.048),HIERRO)
        hilo(p,[(lado*.145+.068*cos(i*tau/16),.904+.085*sin(i*tau/16),-3.060) for i in range(17)],.014,LATON)
        ovalo(p,(lado*.145,.99,-3.092),(.031,.031,.062),LATON)
    # Medallón del antiguo gremio encima de las dos hojas.
    for r,m,z in ((.30,NOGAL,-3.141),(.26,LATON,-3.122),(.229,TEAL,-3.104)):
        p.frustum((0,2.013,z),(0,0,1),r,r,.022,24,m)
    chapa(p,[(-.15,1.938),(-.102,1.986),(-.084,2.08),(0,2.137),
             (.084,2.08),(.102,1.986),(.15,1.938)],-3.086,-3.070,LUZ)
    ovalo(p,(0,1.919,-3.059),(.036,.036,.018),LATON)


def creacion():
    carpinteria();retablo()
    ventana();cortinas();despensa();huerto();oficio();tejido();alfombra();cenefa()
    taza('TazaDeNara',TEAL,CREMA);taza('TazaDeAlma',PAPEL,'NaraCiruela')


# Coordenadas locales del grupo de la torre. Las mallas se colocan sin escala.
MONTAJE={
 'PuertaDeLaCampanera':[(0,0,0,0)],
 'RetabloDeLasTablillas':[(0,0,0,0)],
 'VidrieraDeLaNevada':[(-2.9,1.04,2.82,0),(2.1,1.04,2.82,0),(-3.80,1.10,.35,-90)],
 'CortinasDeLana':[(-2.9,1.04,2.82,0),(-3.80,1.10,.35,-90)],
 'DespensaDeInvierno':[(-3.35,.812,.27,-90)],
 'HuertoDeVentana':[(-3.36,.008,1.73,0)],
 'RepisaDeAfinacion':[(.05,2.052,2.683,0)],
 'PañoDeLasDosTazas':[(-1.67,.810,.70,0)],
 'AlfombraDeTelar':[(-1.42,.012,.68,0)],
 'FrisoDelTaller':[(x,2.68,2.812,0) for x in (-3,-1,1,3)],
 'TazaDeNara':[(-1.28,.812,1.015,0)],
 'TazaDeAlma':[(-1.02,.812,.69,0)]
}


def exportar(carpeta):
    import json
    import bpy
    carpeta=Path(carpeta);carpeta.mkdir(exist_ok=True,parents=True)
    MATERIALS.update(PALETA)
    creacion()
    materiales={}
    for name,rgb in PALETA.items():
        m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
        shader=m.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value=(*rgb,1)
        shader.inputs['Roughness'].default_value=.78 if name not in (LATON,HIERRO) else .48
        shader.inputs['Metallic'].default_value=.38 if name in (LATON,HIERRO) else 0
        materiales[name]=m
    kit=bpy.data.collections.new('Mallas · pivotes de montaje')
    bpy.context.scene.collection.children.link(kit)
    montaje=bpy.data.collections.new('Casa de Nara · montaje local')
    bpy.context.scene.collection.children.link(montaje)
    informe={}
    for p in pieces:
        m=bpy.data.meshes.new(p.name); p.bm.to_mesh(m)
        for name in p.mats:m.materials.append(materiales[name])
        m.update();m.calc_loop_triangles()
        informe[p.name]=dict(triangulos=len(m.loop_triangles),materiales=p.mats)
        obj=bpy.data.objects.new(p.name,m);kit.objects.link(obj)
        for i,(x,y,z,yaw) in enumerate(MONTAJE[p.name]):
            ins=bpy.data.objects.new(p.name+' · '+str(i+1),m)
            montaje.objects.link(ins);ins.location=U(x,y,z);ins.rotation_euler.z=-yaw*pi/180
        p.bm.free()
    # El FBX contiene una sola copia de cada malla en origen; la fuente abre el montaje.
    for obj in list(bpy.context.selected_objects):obj.select_set(False)
    for obj in kit.objects:obj.select_set(True)
    bpy.context.view_layer.objects.active=kit.objects[0]
    bpy.ops.export_scene.fbx(filepath=str(carpeta/'CasaNaraInvierno_v1.fbx'),use_selection=True,
        object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',bake_space_transform=True,bake_anim=False,
        use_mesh_modifiers=True,add_leaf_bones=False)
    for obj in kit.objects:obj.select_set(False)
    kit.hide_viewport=True;kit.hide_render=True
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(carpeta/'CasaNaraInvierno_v3.blend'))
    (carpeta/'montaje.json').write_text(json.dumps({'montaje':MONTAJE,'paleta_lineal':PALETA,'mallas':informe},
        indent=2,ensure_ascii=False))
    print('Mallas',len(informe),'triángulos únicos',sum(v['triangulos'] for v in informe.values()))


if __name__=='__main__':
    exportar(sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else '/tmp/casa-nara-1212')
