"""Cumbres del Eco. Cantería de las tres espadañas, instrumentos de bronce y atriles.
Los modelos se construyen en X/Y/Z de Unity, con su anchura física en X y el frente en −Z.
El giro del edificio y el montaje de los bronces y atriles están en plano-datos.json.
"""
import json
import math
from pathlib import Path
import random
import sys

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
from kit_formas import MATERIALS, Vector, bloque, elipsoide, piece, termina, tubo

ARTE = SCRIPTS.parent / 'CumbresEco'
PALETA = {
    'CumCal': '#b7a4aa', 'CumCalClara': '#c5b4b3', 'CumCalLila': '#9b909e',
    'CumUmbria': '#686477', 'CumDorso': '#817985', 'CumSillarFrio': '#948792', 'CumJunta': '#6d6571', 'CumLiquen': '#889353', 'CumSombrero': '#b29d99',
    'CumNichoBasalto':'#4b414b','CumNichoCeniza':'#564b50','CumNichoLaja':'#494443',
    'CumCorteza': '#60483d', 'CumMadera': '#946136', 'CumMaderaSol': '#bb8146',
    'CumTesta': '#c69557', 'CumHierro': '#4c4141', 'CumBronce': '#956337',
    'CumDovelaRosa': '#c3a597', 'CumDovelaMiel': '#ceb29a', 'CumCalizaAtril': '#d5b9a1',
    'CumRebajeSigno': '#654c44', 'CumSignoSombra': '#544044', 'CumFilete': '#e4c5a3',
    'CumTejaArena': '#b46a54', 'CumTejaClara': '#bd7864', 'CumTejaMedia': '#a95c50',
    'CumTejaSombra': '#824b49', 'CumCeramicaCanto': '#975946', 'CumPizarraFondo': '#705653',
    'CumLaton': '#d49a45', 'CumLatonLuz': '#f1c36b', 'CumLatonOscuro': '#9b662f',
    'CumMetalBoca': '#705036', 'CumCampanaDentro': '#665046', 'CumPerno': '#8e795e',
    'CumFusteLuz': '#c2a995', 'CumLinoCuerda': '#99734e', 'CumPetaloCal': '#e6d1cb',
}
def lineal(s):
    c=int(s,16)/255
    return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4


MATERIALS.update({k:tuple(lineal(v[j:j+2]) for j in (1,3,5)) for k,v in PALETA.items()})
MAMPOSTERIA = ('CumCal','CumDovelaRosa','CumSombrero','CumDovelaMiel','CumCalClara')
TEJAS = ('CumTejaMedia','CumTejaArena','CumTejaClara','CumTejaMedia','CumTejaSombra')


def guarda_paleta(nombre, modelos):
    usados = {m for p in modelos for m in p.mats}
    destino = ARTE/'referencia'/'paletas'/(nombre+'.json')
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps({m:PALETA[m] for m in sorted(usados)},ensure_ascii=False,indent=2)+'\n')


def perfil_z(p, contorno, z0, z1, mat):
    """Sección en XY extruida en Z, con cara anterior y posterior. Admite un contorno cóncavo simple."""
    n=len(contorno)
    verts=[(x,y,z) for z in (z0,z1) for x,y in contorno]
    caras=[list(range(n-1,-1,-1)),list(range(n,2*n))]
    caras.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    p.mesh(verts,caras,mat)


def piedra_arco(p, centro, radio, espesor, inicio, fin, z0, z1, mat, clave=False):
    """Una dovela, con canto al sesgo perimetral y testa achaflanada en las dos fachadas."""
    x,y=centro
    real=espesor*(1.13 if clave else 1)
    def vertice(a,r,z):
        return (x+r*math.cos(a), y+r*math.sin(a), z)
    bisel=min(.024, .055*espesor)
    ang_bisel=bisel/(radio+.5*real)
    capas=[(z0,bisel,ang_bisel),(z0+bisel,0,0),(z1-bisel,0,0),(z1,bisel,ang_bisel)]
    verts=[]
    for z,rec,giro in capas:
        verts.extend([vertice(inicio+giro,radio+rec,z),vertice(inicio+giro,radio+real-rec,z),
                      vertice(fin-giro,radio+real-rec,z),vertice(fin-giro,radio+rec,z)])
    faces=[(3,2,1,0),(12,13,14,15)]
    faces.extend((k+i,k+(i+1)%4,k+4+(i+1)%4,k+4+i) for k in (0,4,8) for i in range(4))
    p.mesh(verts,faces,mat)


def rosca(p,x,y,r,grosor,z0,z1,n,semilla):
    rng=random.Random(semilla)
    for j in range(n):
        a=math.pi*j/n+.005;b=math.pi*(j+1)/n-.005
        clave=j==n//2
        fuera=.024 if clave else rng.uniform(-.004,.011)
        piedra_arco(p,(x,y),r,grosor,a,b,z0-fuera,z1+fuera,
                    'CumDovelaMiel' if clave else rng.choice(MAMPOSTERIA),clave)


def disco_z(p,x,y,z,radio,grosor,mat,lados=28):
    p.frustum((x,y,z-grosor*.5),(0,0,1),radio,radio,grosor,lados,mat)


def curva2(p,coordenadas,mapear,mat,talla):
    """Un solo trazo completamente sólido; se comparte entre la piedra vertical y la tapa de un atril."""
    pts=[mapear(x,y) for x,y in coordenadas]
    if len(pts)<2:return
    p.sweep(pts,[talla]*len(pts),mat,segments=5,smooth=True,caps=True)


def signo(p,nombre,mapear,tamano,grosor,mat='CumRebajeSigno'):
    def trazo(q):
        curva2(p,[(x*tamano,y*tamano) for x,y in q],mapear,mat,grosor)
    def ar(cx,cy,rx,ry,a,b,n=15):
        return [(cx+rx*math.cos(a+(b-a)*k/n),cy+ry*math.sin(a+(b-a)*k/n)) for k in range(n+1)]
    if nombre=='ondas':
        trazo(ar(0,0,.88,.88,0,math.tau,20))
        trazo(ar(0,0,.47,.47,0,math.tau,14))
        trazo(ar(0,0,.10,.10,0,math.tau,8))
    elif nombre=='espiral':
        # La vuelta nunca se cierra: el extremo central y el exterior se leen también desde arriba.
        trazo([(math.cos(t)*(.08+.82*i/35),math.sin(t)*(.08+.82*i/35))
               for i in range(36) for t in [math.pi*.25+math.tau*1.80*i/35]])
    elif nombre=='doble_arco':
        trazo(ar(0,-.39,.88,.88,.12,math.pi-.12))
        trazo([(-.71,-.35),(-.39,-.13),(0,-.39),(.26,-.25),(.47,-.18),(.76,-.34)])
    elif nombre=='arquerias':
        trazo(ar(0,-.36,.90,.88,.05,math.pi-.05))
        trazo(ar(0,-.36,.58,.57,.045,math.pi-.045))
    elif nombre=='lineas':
        for cy in (-.41,0,.41):
            trazo([(x,cy+.14*math.sin((x+.23)*2*math.pi)) for x in [(-.94+1.88*k/14) for k in range(15)]])
    elif nombre=='cumbre':
        trazo([(-.78,-.52),(-.29,.51),(-.06,.67),(.19,.48),(.50,-.08),(.79,-.46)])
        trazo([(-.31,.36),(-.1,.12),(.06,.23),(.27,.03)])
    elif nombre=='brote':
        trazo([(0,-.82),(0,-.2),(-.23,.32),(-.63,.56),(-.84,.47),(-.71,.15),(-.41,-.02),(0,-.10)])
        trazo([(0,-.16),(.25,.40),(.67,.61),(.85,.50),(.71,.28),(.38,.06),(0,-.10)])
    elif nombre=='gota':
        trazo([(0,.87),(-.30,.29),(-.59,-.22),(-.62,-.50),(-.36,-.71),(0,-.77),(.40,-.66),(.61,-.42),(.50,-.07),(0,.87)])
    elif nombre=='sol':
        trazo(ar(0,0,.43,.43,0,math.tau,14))
        for i in range(8):
            a=i*math.tau/8;trazo([(r*math.cos(a),r*math.sin(a)) for r in (.63,.83)])


def sillares_pilastra(p,x,ancho,fondo,altura,pisos,semilla):
    colores=random.Random(semilla)
    bloque(p,(x,altura*.5,0),(ancho-.046,altura-.015,fondo-.064),'CumJunta',.018)
    alto=altura/pisos
    for j in range(pisos):
        mat=colores.choice(MAMPOSTERIA)
        # Cada piedra llega de fachada a dorso; los quicios no son chapas encoladas al frente.
        if j in (1,pisos-2) and ancho>.72:
            ratio=.55 if j%2 else .43;izq=x-ancho*.5
            for k,(a,b) in enumerate(((0,ratio),(ratio,1))):
                bloque(p,(izq+ancho*(a+b)*.5,(j+.5)*alto,0),(ancho*(b-a)-.009,alto-.012,fondo),
                    mat if k==0 else colores.choice(MAMPOSTERIA),.026,0)
        else:
            bloque(p,(x,(j+.5)*alto,0),(ancho,alto-.011,fondo),mat,.027,0)
    for xx in (-.24,.24):
        p.frustum((x+ancho*xx,.095,-fondo*.502),(0,0,-1),.026,.030,.012,6,'CumLiquen')


def tejado(p,ancho,fondo,alto_cima,caida,semilla):
    """Dos faldones enteros. Los canales de las tejas caen perpendicularmente a la cumbrera."""
    rng=random.Random(semilla);medio=ancho*.5;canto=.13
    for signo_x in (-1,1):
        def vert(t,z,lift=0):return (signo_x*t,alto_cima-caida*t/medio+lift,z)
        verts=[vert(t,z,h) for h in (-.14,-.018) for t,z in [(0,-fondo/2),(medio,-fondo/2),(medio,fondo/2),(0,fondo/2)]]
        p.mesh(verts,[(0,1,2,3),(4,5,6,7),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],'CumPizarraFondo')
        columnas=max(3,round(fondo/.32));filas=max(4,round(medio/.43));dz=fondo/columnas
        for i in range(filas):
            t0=medio*i/filas;t1=medio*(i+1)/filas
            # Solape de unos centímetros en el sentido de la pendiente y juntas alternadas en planta.
            bordes=[-fondo*.5]+[(-fondo*.5+(j+(.46 if i%2 else 0))*dz) for j in range(1,columnas)]+[fondo*.5]
            for j,(z0,z1) in enumerate(zip(bordes,bordes[1:])):
                zz0=z0+.008;zz1=z1-.008
                a=t0 if i==0 else t0-.024;b=t1+.008 if i==filas-1 else t1+.013
                sub=rng.uniform(-.012,.012)
                contour=[(a,zz0+.011),(b-.029,zz0),(b,zz0+.034),(b,zz1-.027),(b-.028,zz1),(a,zz1-.012)]
                pts=[vert(t,z,sub+h) for h in (.002,.075) for t,z in contour]
                n=len(contour);faces=[list(range(n-1,-1,-1)),list(range(n,2*n))]+[(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
                p.mesh(pts,faces,rng.choice(TEJAS))
    # Cumbreras de arcilla formadas alrededor del eje horizontal, en segmentos superpuestos.
    n=max(4,round(fondo/.33))
    for i in range(n):
        a=-fondo*.5+fondo*i/n;b=-fondo*.5+fondo*(i+1)/n
        p.frustum((0,alto_cima+.045,a),(0,0,1),.105,.119,b-a-.009,8,
                  'CumTejaClara' if i%3==0 else 'CumTejaArena',phase=math.pi/8)


def hornacina(p,r,resorte,prof,idx):
    """El bronce recorta su silueta sobre una hornacina. Se ve la sillería también desde detrás."""
    rng=random.Random(510+idx)
    paso=.43+.012*idx; imposta=.91
    tope=resorte+r
    def semiluz(y,base,radio):
        if y<=base:return radio
        return math.sqrt(max(0,radio*radio-(y-base)**2))
    # La pequeña poterna del reverso admite al gato y tiene su propio arco de descarga.
    # Su rosca y la del frente conservan profundidades distintas cuando se miran de lado.
    niveles=sorted({.08,.39,.68,imposta,imposta+paso*.45,imposta+paso*.80,imposta+paso,
                    resorte,resorte+.49*r,resorte+.78*r,resorte+.94*r,tope})
    for y0,y1 in zip(niveles,niveles[1:]):
        if y1-y0<.027:continue
        y0+=.004; y1-=.004
        for lado in (-1,1):
            def punto(y,t):
                exterior=semiluz(y,resorte,r);interior=semiluz(y,imposta,paso)
                return lado*(interior+(exterior-interior)*t),y
            fila=round(y0*8)
            cortes=(0,.53,1) if fila%2==0 else (0,1)
            for a,b in zip(cortes,cortes[1:]):
                forma=[punto(y0,a+.006),punto(y0,b-.006),punto(y1,b-.006),punto(y1,a+.006)]
                frente=prof*(.39+.052*(1-abs((a+b)*.5)))+rng.uniform(-.009,.009)
                perfil_z(p,forma,frente,prof*.50,rng.choice(("CumNichoBasalto","CumNichoCeniza","CumNichoCeniza","CumNichoBasalto")))
    for k in range(7):
        a=k*math.pi/7+.006;b=(k+1)*math.pi/7-.006
        piedra_arco(p,(0,imposta),paso,.105,a,b,prof*.39,prof*.51,"CumNichoCeniza",k==3)
    # Dos nervios llevan el empuje desde la rosca al muro posterior. El claro sigue teniendo un intradós real.
    for ang in (math.pi*.18,math.pi*.82):
        x=r*math.cos(ang);y=resorte+r*math.sin(ang)
        bloque(p,(x,y,prof*.14),(.07,.065,prof*.61),"CumNichoBasalto",.015)
    # Lajas oscuras desde la boca al paso posterior. La luz entra de ambas caras,
    # el gato cruza la misma abertura y la silueta se recorta contra basalto mate.
    profundidad=prof*1.06
    for indice in range(3):
        x=(-1+2*(indice+.5)/3)*r
        bloque(p,(x,.063,prof*.24),(2*r/3-.014,.108,profundidad),
               "CumNichoLaja" if indice!=1 else "CumNichoBasalto",.018)


def espadana(nombre,w,h,d,idx,emblema):
    p=piece(nombre);body=w*.84;prof=d*.78;r=w*(.205,.22,.235)[idx]
    clave=h*(.545,.546,.601)[idx];resorte=clave-r;alero=h*.718
    grosor=.23+.045*idx
    pilar=(body-2*r)*.5;xp=r+pilar*.5
    for a in (-1,1):
        sillares_pilastra(p,a*xp,pilar,prof,resorte,3+idx,132+idx*190+a)
        bloque(p,(a*xp,.11,0),(pilar+.11,.22,prof+.12),'CumSombrero',.041)
        bloque(p,(a*xp,resorte-.06,0),(pilar+.065,.14,prof+.07),'CumDovelaMiel',.028)
    # La mampostería entre la rosca y el alero llega a ambas caras.
    outer=r+grosor
    # Filas trabadas: cada sillar tiene testas, lecho, contralecho y dos caras de fachada.
    cima=h-.190
    def borde(y):return body*.5*min(1,max(.005,(cima-y)/(cima-alero)))
    def hueco(y):return math.sqrt(max(0,outer*outer-(y-resorte)**2))
    limites=sorted({resorte,resorte+outer*.43,resorte+outer*.76,resorte+outer,alero,
                   alero+(cima-alero)*.33,alero+(cima-alero)*.68,cima})
    rng=random.Random(788+idx)
    for fila,(y0,y1) in enumerate(zip(limites,limites[1:])):
        if y1-y0<.035: continue
        a=y0+.007;b=y1-.007
        for lado in (-1,1):
            hueco_a=hueco(a); hueco_b=hueco(b)
            cantidad=max(1,round((borde(a)+borde(b)-hueco_a-hueco_b)/(2*.65)))
            cortes=[0]+[min(.97,(j+(.23 if fila%2 else -.12))/cantidad) for j in range(1,cantidad)]+[1]
            for t0,t1 in zip(cortes,cortes[1:]):
                def x(y,libre,t):return lado*(libre+(borde(y)-libre)*t)
                du=.004 if t1-t0>.05 else 0
                contorno=[(x(a,hueco_a,t0+du),a),(x(a,hueco_a,t1-du),a),
                          (x(b,hueco_b,t1-du),b),(x(b,hueco_b,t0+du),b)]
                perfil_z(p,contorno,-prof*.5,prof*.5,rng.choice(MAMPOSTERIA))
    hornacina(p,r,resorte,prof,idx)
    rosca(p,0,resorte,r,grosor,-prof*.5-.022,prof*.5+.022,11+idx*2,314+idx)
    for sy in (-1,1):
        z=sy*(prof*.5+.019)
        if sy<0:
            y=alero+.023
            signo(p,emblema,lambda x,yy:(x,y+yy,z-.015),h*(.099 if emblema!='arquerias' else .115),.026+.005*idx)
        else:
            # Labra del reverso, mechinales del yugo y dos bandas de junta.
            for x in (-r*.70,r*.70):
                disco_z(p,x,resorte+r*.76,z,.070,.027,'CumPerno',8)
                curva2(p,[(0,0),(.085,.018)],lambda xx,yy:(x+xx,alero*.82+yy,z+.008),'CumJunta',.013)
    # Dintel de madera real desde la izquierda hasta la derecha del intradós; asa central de hierro.
    # Dos tirantes apoyados sobre las mejillas llevan el eje hasta el plano frontal de la campana pintada.
    camp_x=(.031,.035,.135)[idx]; camp_z=(-.804,-.935,-1.09)[idx]
    corona=(2.159,2.214,3.241)[idx]; yu=corona+.080
    for xx in (-r*.57,r*.57):
        bloque(p,(xx,yu+.067,(camp_z+.10)*.5),(.130,.16,.10-camp_z+.13),'CumCorteza',.020)
        for zz in (camp_z+.08,.04):
            bloque(p,(xx,yu+.076,zz),(.147,.179,.080),'CumHierro',.012)
    # Un eje inserto por ambos lados termina en la montura de bronce del asa.
    bloque(p,(camp_x,yu,camp_z),(r*1.39,.115,.123),'CumMadera',.015)
    for xx in (camp_x-.075,camp_x+.075):
        bloque(p,(xx,yu-.049,camp_z),(.048,.146,.111),'CumHierro',.009)
    tejado(p,w,d,h-.166,h*.266,532+idx)
    return p


def campana(nombre,w,h,idx):
    p=piece(nombre);r=w*.498
    # Perfil del vaso desde la corona al interior. Las cuatro caras oscuras del labio tienen espesor real.
    perfil=[(.055,.848),(.30,.834),(.53,.78),(.622,.714),(.667,.674),(.673,.65),
            (.632,.632),(.641,.48),(.676,.38),(.721,.31),(.793,.263),(.887,.225),
            (.937,.223),(.954,.209),(.948,.196),(.99,.167),(1,.14),(.967,.123),(.86,.122),
            (.828,.15),(.827,.175),(.735,.22),(.62,.32),(.56,.47),(.53,.637),(.43,.712),(.24,.756),(.055,.762)]
    n=(22,26,29)[idx];verts=[]
    for ra,yy in perfil:
        for j in range(n):
            a=math.tau*j/n;verts.append((ra*r*math.cos(a),yy*h,ra*r*math.sin(a)))
    caras=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
           for j in range(len(perfil)-1) for i in range(n)]
    caras.extend([list(range(n-1,-1,-1)),list(range((len(perfil)-1)*n,len(perfil)*n))])
    fundido=p.mesh(verts,caras,'CumLaton',smooth=True)
    for i,cara in enumerate(fundido[:(len(perfil)-1)*n]):
        capa=i//n
        if capa in (4,12,15):cara.material_index=p.slot('CumLatonLuz')
        if capa in (5,13,16):cara.material_index=p.slot('CumLatonOscuro')
        if capa>=17:cara.material_index=p.slot('CumCampanaDentro')
    p.lathe([(.155*r,.802*h),(.182*r,.843*h),(.095*r,.870*h)],'CumLatonOscuro',segments=13)
    ancho_asa=.085*w
    pts=[(-ancho_asa*.6,.844*h,0),(-ancho_asa,.897*h,0),(-ancho_asa*.79,.958*h,0),
         (0,.976*h,0),(ancho_asa*.79,.958*h,0),(ancho_asa,.897*h,0),(ancho_asa*.6,.844*h,0)]
    tubo(p,pts,[.022*w]*len(pts),'CumLatonOscuro',pasos=2,segmentos=6)
    p.lathe([(.040*r,.76*h),(.050*r,.31*h),(.064*r,.18*h),(.12*r,.101*h)],'CumMetalBoca',segments=10)
    elipsoide(p,(.007,.076*h,-.014),(.131*r,.077*h,.131*r),'CumLatonOscuro',semilla=878+idx,subdiv=2)
    return p


def atril(nombre,w,h,d,serie,idx):
    p=piece(nombre)
    for lado in (-1,1):
        x=lado*w*.345
        bloque(p,(x,h*.15,0),(w*.144,h*.30,d*.74),'CumSombrero',.063)
        bloque(p,(x,h*.24,0),(w*.13,h*.31,d*.64),'CumDovelaMiel',.038)
    for q in (-1,1):
        bloque(p,(q*w*.345,h*.34,d*.102),(w*.123,h*.26,d*.58),'CumCalClara',.031)
    bloque(p,(0,h*.32,.14*d),(w*.735,h*.13,d*.28),'CumCal',.045)
    # La tablilla se inclina hacia el jugador, como un facistol. Parte trasera y cara inferior independientes.
    frente=-d*.495;fondo=d*.499;yla=h*.45;ylb=h*.987
    def alto(z):return yla+(ylb-yla)*(z-frente)/(fondo-frente)
    outline=[(-w*.47,frente+.055),(-w*.44,frente),(w*.44,frente),(w*.47,frente+.055),(w*.50,fondo-.045),(w*.45,fondo),(-w*.45,fondo),(-w*.50,fondo-.045)]
    vs=[(x,alto(z)+dh,z) for dh in (-h*.19,0) for x,z in outline]
    N=len(outline);p.mesh(vs,[list(range(N-1,-1,-1)),list(range(N,2*N))]+[(j,(j+1)%N,(j+1)%N+N,j+N) for j in range(N)],'CumCalizaAtril')
    for zl in [frente+.056,fondo-.05]:
        curva2(p,[(-w*.427,0),(w*.427,0)],lambda x,_:(x,alto(zl)+.012,zl),'CumFilete',.020)
    for j,n in enumerate(serie):
        cx=(j-(len(serie)-1)*.5)*(w*.79/len(serie))
        def pos(x,v):
            zz=(frente+fondo)*.5+v*.83
            return(cx+x,alto(zz)+.014,zz)
        signo(p,n,pos,min(w*.394/len(serie),d*.42),.027+.002*idx)
    return p


def construir():
    piezas=[]
    fichas=[
        ('Baja','Bajo',3.75,4.47,1.60,.78,1.05,3.12,1.05,.95,'ondas',['ondas','lineas','brote']),
        ('Media','Medio',4.08,4.28,1.85,1.22,1.48,3.25,1.17,1.,'espiral',['espiral','brote','lineas']),
        ('Alta','Alto',5.25,5.84,2.12,2.20,2.27,4.25,1.28,1.02,'arquerias',['lineas','gota','sol','cumbre'])]
    for i,(nombre,atr,w,h,d,bw,bh,aw,ah,ad,e,melodia) in enumerate(fichas):
        piezas.extend([espadana('Espadana_'+nombre,w,h,d,i,e),
                      campana('Campana_'+nombre,bw,bh,i),atril('Atril_'+atr,aw,ah,ad,melodia,i)])
    guarda_paleta('Cumbres_Campanarios',piezas)


if __name__=='__main__':
    construir()
    termina('Cumbres · tres espadañas y sus melodías','iso',(.16,.17,.20))
