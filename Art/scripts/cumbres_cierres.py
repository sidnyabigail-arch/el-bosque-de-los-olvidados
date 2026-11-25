"""Forja, carpintería y piedra de los cuatro cierres exteriores de C08 y las ruedas del oficio.
Las hojas tienen su propia malla y origen. Coordenadas Unity, frente local −Z.
"""
import math
from pathlib import Path
import sys

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
from kit_formas import bloque, elipsoide, piece, termina, tubo
from cumbres_campanarios import (MAMPOSTERIA, curva2, disco_z, guarda_paleta, perfil_z, piedra_arco,
                                 rosca, signo, sillares_pilastra)


def barrote(p,a,b,r,mat='CumHierro',lados=7):
    v=tuple(y-x for x,y in zip(a,b))
    p.frustum(a,v,r,r,math.sqrt(sum(t*t for t in v)),lados,mat)


def anilla(p,c,rx,ry,g,mat='CumHierro',prof=False,n=18):
    """Anilla oval en el plano XY o YZ; se cierra con el mismo aro, sin tapones superpuestos."""
    vs=[];caras=[];sectores=5
    for i in range(n):
        a=math.tau*i/n
        for j in range(sectores):
            b=math.tau*j/sectores
            x=(rx+g*math.cos(b))*math.cos(a);y=(ry+g*math.cos(b))*math.sin(a);z=g*math.sin(b)
            if prof:x,z=z,x
            vs.append((c[0]+x,c[1]+y,c[2]+z))
    for i in range(n):
        for j in range(sectores):caras.append((i*sectores+j,((i+1)%n)*sectores+j,((i+1)%n)*sectores+(j+1)%sectores,i*sectores+(j+1)%sectores))
    p.mesh(vs,caras,mat,smooth=True)


def fuste(p,x,w,h,d,cursos=5):
    sillares_pilastra(p,x,w*.89,d*.94,h-.17,cursos,int(abs(x)*723))
    bloque(p,(x,.10,0),(w,.2,d),'CumSombrero',.036)
    bloque(p,(x,h-.115,0),(w,.23,d),'CumDovelaRosa',.067)


def trasera(p,pts,mat='CumHierro',r=.032):
    for a,b in zip(pts,pts[1:]):barrote(p,a,b,r,mat,6)


def rastrillo():
    p=piece('Rastrillo_De_Tambor');w=3.78;h=4.22;d=.82
    for lado in (-1,1):
        x=lado*1.53
        fuste(p,x,.72,h,.72,6)
        bloque(p,(x,3.76,0),(.77,.46,.76),'CumCalizaAtril',.065)
        for z in (-.39,.39):
            disco_z(p,x,3.72,z,.16,.07,'CumHierro',12)
    barrote(p,(-w*.49,3.77,0),(w*.49,3.77,0),.168,'CumCorteza',14)
    for x in (-.81,.81):
        long=.58
        p.frustum((x-long/2,3.77,0),(1,0,0),.31,.31,long,20,'CumLatonOscuro')
        for i in range(4):
            p.frustum((x-.33+i*.19,3.77,0),(1,0,0),.371 if i in (0,3) else .31,.35,.083,18,'CumLaton')
        p.frustum((x-.23,3.77,0),(1,0,0),.322,.322,.45,16,'CumLinoCuerda')
        for i in range(6):
            p.frustum((x-.2+i*.065,3.77,0),(1,0,0),.333,.337,.022,14,'CumBronce')
        barrote(p,(x,3.72,.302),(x,1.98,.236),.031,'CumLinoCuerda',7)
    for x in (-.38,.38):
        p.frustum((x-.06,3.77,0),(1,0,0),.18,.18,.12,14,'CumLaton')
    return p


def peine():
    p=piece('Peine_Del_Rastrillo')
    for j in range(5):
        x=(j-2)*.44;alto=2.25-(.085 if j in (0,4) else 0)
        perfil_z(p,[(x-.086,.31),(x,.015),(x+.086,.31),(x+.09,alto),(x-.09,alto)],-.071,.071,'CumMadera' if j%2 else 'CumMaderaSol')
        perfil_z(p,[(x-.084,.31),(x,.002),(x+.084,.31),(x+.076,.49),(x-.076,.49)],-.078,.079,'CumLatonOscuro')
    for y in (.53,1.61):
        bloque(p,(0,y,0),(2.03,.108,.18),'CumHierro',.013)
        for j in range(5):disco_z(p,(j-2)*.44,y,-.094,.033,.021,'CumPerno',6)
    return p


def poste():
    p=piece('Poste_Con_Anilla');fuste(p,0,1.12,2.70,.74,4)
    z=-.325
    disco_z(p,0,1.91,z-.015,.151,.15,'CumHierro',12)
    anilla(p,(0,1.866,z-.078),.074,.135,.033,'CumLatonOscuro',True,12)
    anilla(p,(0,1.53,z-.108),.253,.282,.048,'CumLaton',False,22)
    tubo(p,[(.085,1.26,z-.108),(.118,1.13,z-.123),(.026,.91,z-.124),(-.03,.67,z-.117),(-.04,.59,z-.10)],[.023]*5,'CumLinoCuerda',pasos=3,segmentos=5)
    anilla(p,(-.044,.635,z-.09),.051,.067,.019,'CumBronce',False,10)
    return p


def farolin(p,x,y,z,b):
    bloque(p,(x,y+.045*b,z),(.87*b,.09,.9*b),'CumHierro',.022)
    perfil=[(.31,.05),(.29,.17),(.33,.47),(.21,.63)]
    p.lathe([(b*r,b*h) for r,h in perfil],'CumLatonLuz',center=(x,y,z),segments=6,smooth=False,phase=math.pi/6)
    for i in range(4):
        a=math.pi*.25+i*math.pi*.5
        barrote(p,(x+b*.28*math.cos(a),y+.12*b,z+b*.28*math.sin(a)),(x+b*.29*math.cos(a),y+.51*b,z+b*.29*math.sin(a)),.02,'CumHierro',5)
    p.lathe([(.40*b,.53*b),(.42*b,.55*b),(.16*b,.69*b),(.06*b,.80*b),(0,.92*b)],'CumBronce',center=(x,y,z),segments=6,smooth=False)


def reja():
    p=piece('Reja_Del_Atajo')
    for s in (-1,1):
        fuste(p,s*1.335,.85,2.22,.40,4)
        farolin(p,s*1.335,2.22,0,.62)
        for yy in (.24,1.38,2.02):
            bloque(p,(s*1.13,yy,-.044),(.68,.085,.265),'CumHierro',.012)
    return p


def hoja_atajo(n,s,w,h):
    p=piece(n)
    # Bisagra en x=0. A mediodía se ve la cara del forjado y desde el norte camisas y pernos.
    def alt(x):return h*(.742+.244*math.sin(math.pi*.57*x/w))
    for i in range(6):
        x=w*i/5;y=alt(x)
        barrote(p,(s*x,.12,.008),(s*x,y,.008),.031 if i not in (0,5) else .046)
        if i in (1,3):
            perfil_z(p,[(s*x-.048,y-.055),(s*x,y+.065),(s*x+.048,y-.055)],-.025,.025,'CumLatonOscuro')
    for y in (.12,.32):
        bloque(p,(s*w*.5,y,0),(w,.065,.090),'CumHierro',.012)
    for k,off in enumerate((0,-.27)):
        pts=[(s*w*j/10,alt(w*j/10)+off,.008) for j in range(11)]
        p.sweep(pts,[.046 if k==0 else .033]*len(pts),'CumHierro',segments=6)
    for i in range(3):
        x=(i+.54)*w/3;y=alt(x)-.14
        pts=[(s*(x+math.cos(t)*(.02+.110*k/17)),y+math.sin(t)*(.02+.105*k/17),-.012)
             for k in range(18) for t in [k/17*math.tau*1.12]]
        p.sweep(pts,[.020]*len(pts),'CumBronce',segments=4)
    for y in (.37,1.39):
        p.frustum((0,y-.105,.025),(0,1,0),.071,.071,.21,9,'CumBronce')
        disco_z(p,s*.07,y,-.044,.031,.026,'CumPerno',8)
    if s<0:
        # Sobre la hoja derecha se remacha la tranca transversal de la campanilla.
        bloque(p,(s*w*.48,1.095,-.063),(w*.83,.102,.089),'CumHierro',.016)
        for xx in (.14,.43,.82):disco_z(p,s*w*xx,1.095,-.114,.031,.019,'CumPerno',7)
    return p


def candado():
    p=piece('Candado_De_Campana')
    p.lathe([(.064,.59),(.14,.54),(.166,.48),(.168,.34),(.187,.24),(.231,.18),(.249,.123),(.234,.108),(.187,.14),(.14,.19),(.12,.41),(.065,.46)],'CumLaton',segments=16)
    # La campanilla pintada hace de carcasa; el grillete se ve por detrás de la corona.
    anilla(p,(0,.598,.012),.107,.148,.033,'CumBronce',False,16)
    elipsoide(p,(0,.066,0),(.073,.067,.068),'CumMetalBoca',subdiv=1)
    p.lathe([(.225,.138),(.265,.151),(.250,.177)],'CumLatonLuz',segments=10,cap=False)
    barrote(p,(0,.09,0),(0,.31,0),.027,'CumHierro')
    return p


def palanca():
    p=piece('Palanca_De_Retorno');fuste(p,0,1.22,1.52,.96,3)
    bloque(p,(0,1.48,0),(1.24,.22,.99),'CumCalizaAtril',.063)
    for z in (-.215,.215):
        perfil_z(p,[(-.32,1.54),(-.30,1.75),(-.18,1.89),(0,1.96),(.18,1.89),(.30,1.72),(.32,1.54)],z-.055,z+.055,'CumHierro')
        disco_z(p,0,1.72,z,.095,.14,'CumPerno',12)
    barrote(p,(0,1.72,0),(.46,2.74,0),.088,'CumLaton',10)
    elipsoide(p,(.466,2.768,0),(.17,.183,.17),'CumLaton',subdiv=2)
    # Una placa limpia ocupa una sola piedra, sin junta atravesando su espiral.
    bloque(p,(0,.84,-.455),(.83,.68,.09),'CumDovelaMiel',.026)
    signo(p,'ondas',lambda x,y:(x,.84+y,-.508),.254,.025)
    return p


def cadena(p,x,y0,y1,z,deriva=0):
    # Eslabones ovalados alternan sus planos; los dos últimos permiten ver a través de la cadena.
    k=max(5,round((y1-y0)/.26))
    for j in range(k):
        t=j/(k-1)
        anilla(p,(x+deriva*t,y0+(y1-y0)*t,z),.083,.170,.035,'CumHierro' if j%3 else 'CumPerno',j%2==1,8)


def porton_cadenas():
    p=piece('Porton_Con_Cadenas')
    for s in (-1,1):
        x=s*1.445
        fuste(p,x,.71,4.55,.74,7)
        disco_z(p,x,3.80,-.315,.388,.105,'CumLatonOscuro',24)
        disco_z(p,x,3.80,-.377,.297,.060,'CumHierro',24)
        disco_z(p,x,3.80,-.417,.142,.047,'CumBronce',16)
        disco_z(p,x,3.80,-.455,.071,.040,'CumPerno',10)
        cadena(p,s*1.035,.44,3.70,-.405,s*.34)
        bloque(p,(s*1.01,.35,-.31),(.29,.23,.34),'CumLatonOscuro',.054)
    return p


def hoja_madera(n,w,h,d,alta=False):
    p=piece(n);n_tab=7 if alta else 6
    for i in range(n_tab):
        x=-w/2+(i+.5)*w/n_tab
        yhi=h-.065*(1-abs(x)/(w/2)) if alta else h-.035*(i%3)
        bloque(p,(x,yhi*.5,0),(w/n_tab-.008,yhi,d*.65),('CumMadera','CumMaderaSol','CumMadera','CumBronce')[i%4],.010)
        if i%2==0:
            for yy in (.31,.68):
                a=(x-.03,h*(yy-.03),-d*.335);b=(x-.018,h*(yy+.05),-d*.335)
                barrote(p,a,b,.007,'CumCorteza',4)
    for y in (.16*h,.75*h):
        for s in (-1,1):
            bloque(p,(0,y,s*d*.36),(w*.986,h*.050,d*.22),'CumHierro' if s<0 else 'CumCorteza',.011)
            for j in range(4):
                disco_z(p,(j-1.5)*w*.227,y,s*d*.486,.031 if alta else .047,.026,'CumPerno',7)
    if alta:
        for s in (-1,1):
            for j in range(3):disco_z(p,(j-1)*.57,h*.49,s*d*.354,.105,.032,'CumBronce',12)
    else:
        for i in (-1,1):disco_z(p,i*w*.235,h*.48,-d*.36,.093,.038,'CumHierro',9)
    return p


def rueda(n,d,glifo):
    p=piece(n);r=d/2
    disco_z(p,0,0,.018,r*.97,.116,'CumBronce',24)
    disco_z(p,0,0,-.041,r,.055,'CumSombrero',24)
    disco_z(p,0,0,-.065,r*.905,.041,'CumCalizaAtril',24)
    if glifo=='ondas':
        for a in (.66,.34):
            pts=[(r*a*math.cos(math.tau*j/17),r*a*math.sin(math.tau*j/17),-.088) for j in range(18)]
            p.sweep(pts,[.024]*len(pts),'CumRebajeSigno',segments=4)
        disco_z(p,0,0,-.09,.031,.017,'CumSignoSombra',8)
    else:
        signo(p,glifo,lambda x,y:(x,y,-.089),r*.84,.026)
    disco_z(p,0,0,.08,r*.215,.023,'CumHierro',10)
    return p


def porton_discos():
    p=piece('Porton_De_Tres_Discos')
    for lado in (-1,1):
        x=lado*1.91
        # Pilas de cuatro sillares enteros con tapa separada, visibles de perfil en el tablero.
        for ii in range(4):bloque(p,(x,.322+ii*.645,0),(.55,.631,.57),MAMPOSTERIA[(ii+(1 if lado>0 else 2))%len(MAMPOSTERIA)],.029)
        bloque(p,(x,2.57,0),(.57,.10,.62),'CumSombrero',.019)
        farolin(p,x,2.62,0,.50)
    # Pantalla fija pintada sobre la baranda del puente; la hoja transversal es independiente.
    ancho=3.22;pts=[(-ancho/2,.27),(-ancho/2,1.57)]
    pts.extend((ancho*.5*math.cos(math.pi-math.pi*i/24),1.55+1.23*math.sin(math.pi*i/24)) for i in range(25))
    pts.extend(((ancho/2,.27),));perfil_z(p,pts,-.205,.254,'CumCorteza')
    for i in range(9):
        x=-ancho/2+(i+.5)*ancho/9;top=1.55+1.21*math.sqrt(max(0,1-(x/(ancho/2))**2))
        bloque(p,(x,(.33+top)/2,-.213),(ancho/9-.016,top-.33,.064),('CumMadera','CumMaderaSol','CumMadera')[i%3],.017)
    for yy in (.31,1.95):
        bloque(p,(0,yy,.262),(ancho*.83,.16,.105),'CumMadera',.023)
    for s in (-1,1):
        curve=[(ancho*.5*math.cos(math.pi*i/20),1.55+1.22*math.sin(math.pi*i/20),s*.258) for i in range(21)]
        p.sweep(curve,[.093]*len(curve),'CumLatonOscuro',segments=5)
    for j,nom in enumerate(('ondas','espiral','doble_arco')):
        x=(j-1)*1.020
        disco_z(p,x,1.46,-.261,.499,.10,'CumHierro',18)
        disco_z(p,x,1.46,-.32,.445,.065,'CumCalizaAtril',18)
        if nom=='ondas':
            for radio in (.27,.138):
                con=[(x+radio*math.cos(math.tau*i/14),1.46+radio*math.sin(math.tau*i/14),-.352) for i in range(15)]
                p.sweep(con,[.034]*len(con),'CumRebajeSigno',segments=4)
            disco_z(p,x,1.46,-.351,.040,.023,'CumRebajeSigno',8)
        else:signo(p,nom,lambda u,y:(x+u,1.46+y,-.356),.397,.037)
    bloque(p,(0,2.87,0),(.52,.53,.66),'CumCalLila',.038)
    bloque(p,(0,3.20,0),(.36,.30,.51),'CumDovelaRosa',.022)
    return p


def glifo(p,c,tam,normal=-1):
    x,y,z=c
    def rama(q):
        pts=[(x+u*tam,y+v*tam,z) for u,v in q]
        p.sweep(pts,[.041*tam]*len(pts),'CumFilete',segments=4)
    rama([(0,-.83),(0,-.07),(-.02,.39),(0,.88)])
    for i in (-1,1):
        for yy,span in ((-.46,.43),(-.13,.35),(.20,.27)):
            rama([(0,yy),(span*i*.42,yy+.15),(span*i,yy+.34)])
            if yy<0:rama([(span*i*.46,yy+.16),(span*i*.48,yy+.31)])
    rama([(-.11,-.84),(0,-.80),(.12,-.84)])


def glifo_pared():
    p=piece('Glifo_De_Pared')
    # Tallado aplicado sobre la roca del muro: el apoyo es la propia pared, sin una segunda losa.
    glifo(p,(0,0,0),1.30)
    return p


def gruta():
    p=piece('Porton_De_Raices');w=5.76;h=5.34;d=1.92
    cen=1.80;rad=1.91;esp=.74
    for s in (-1,1):
        xp=s*(rad+esp/2)
        sillares_pilastra(p,xp,esp,d*.91,cen,3,585+s)
        bloque(p,(xp,.12,0),(esp+.20,.24,d),'CumCalLila',.052)
        for j in range(2):glifo(p,(xp,(j+.62)*cen/2,-d*.465),.37+j*.02)
    def point(a,r):
        # Dovela de la clave en punta y lomo suavemente inclinado de los dos flancos.
        return r*math.cos(a),cen+r*math.sin(a)+.38*math.sin(a)**4
    n=9
    for j in range(n):
        a=math.pi*j/n+.004;b=math.pi*(j+1)/n-.004
        contour=[point(a,rad),point(a,rad+esp),point((a+b)/2,rad+esp+(.51 if j==4 else .035)),point(b,rad+esp),point(b,rad)]
        # Cara tallada, cantos redondeados y junta delgada en profundidad.
        # La clave pesa sobre el intradós, con la tinta del glifo delante del bisel.
        frente=-d*.472-(.045 if j==4 else .014*(j%3))
        cx=sum(x for x,y in contour)/5;cy=sum(y for x,y in contour)/5
        anillos=[]
        for z,factor in [(frente,.89),(frente+.048,1),(d*.44-.04,1),(d*.44,.94)]:
            anillos.extend((cx+(x-cx)*factor,cy+(y-cy)*factor,z) for x,y in contour)
        caras=[(4,3,2,1,0),(15,16,17,18,19)]
        caras.extend((k+i,k+(i+1)%5,k+5+(i+1)%5,k+5+i) for k in (0,5,10) for i in range(5))
        p.mesh(anillos,caras,('CumCalLila','CumSombrero','CumCal','CumDovelaRosa')[j%4])
        theta=(a+b)*.5;xx,yy=point(theta,rad+esp*.52)
        glifo(p,(xx,yy,frente-.012),.295 if j!=4 else .43)
    # Dos raíces de corteza vieja velan los flancos. Las enredaderas se agarran a la piedra
    # y terminan al ras de la clave; el escudo y el paso central siguen visibles.
    for lado in (-1,1):
        corteza=[(lado*2.72,.15,-.19),(lado*2.62,.86,-.31),(lado*2.72,1.56,-.35),
                 (lado*2.51,2.37,-.45),(lado*2.59,2.88,-.45),(lado*2.30,3.40,-.46),
                 (lado*1.72,3.83,-.40),(lado*1.14,4.28,-.26),(lado*.68,4.65,-.10)]
        tubo(p,corteza,[.11,.14,.13,.15,.16,.14,.11,.073,.025],'CumCorteza',pasos=3,segmentos=8)
        for j in (2,3,4,5,6):
            x,y,z=corteza[j]
            tubo(p,[(x,y,z),(x+lado*.12,y+.23,z-.04),(x+lado*.19,y+.43,z+.09)],
                 [.060,.039,.009],'CumMadera',pasos=2,segmentos=5)
    # Cara de roca/tablones tras el vano. Raíces de la escena descansan por delante. El sendero C08 acaba aquí.
    perfil=[(-rad,0)]+[point(math.pi-math.pi*i/20,rad-.016) for i in range(21)]+[(rad,0)]
    perfil_z(p,perfil,d*.17,d*.35,'CumCorteza')
    for j in range(12):
        x=-rad+(j+.5)*rad/6;ang=math.acos(x/rad);y=point(ang,rad-.033)[1]-.03
        bloque(p,(x,y*.5,d*.15),(rad/6-.016,y,d*.065),('CumCorteza','CumMadera','CumMetalBoca')[j%3],.012)
    bloque(p,(0,.095,-.05),(w,.19,d),'CumCalLila',.064)
    return p


def construir():
    piezas=[rastrillo(),peine(),poste(),reja(),candado(),palanca(),porton_cadenas(),
        hoja_madera('Hoja_Encadenada',2.14,3.10,.22),glifo_pared(),porton_discos(),
        hoja_madera('Hoja_Del_Puente_Alto',2.17,2.26,.28,True),gruta(),
        hoja_atajo('Hoja_Atajo_Izquierda',1,.97,2.15),hoja_atajo('Hoja_Atajo_Derecha',-1,.99,2.16)]
    for i,(d,s) in enumerate(((.76,'ondas'),(.78,'espiral'),(.77,'doble_arco')),1):
        piezas.append(rueda('Disco_Oficio_'+str(i),d,s))
    guarda_paleta('Cumbres_Cierres',piezas)


if __name__=='__main__':
    construir()
    termina('Cumbres · forja de los cierres y ruedas del oficio','iso',(.16,.17,.20))
