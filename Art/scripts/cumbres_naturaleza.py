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
    nucleo=(cx+offsetx*.30,cy+h*.22,cz+offsetz*.30)
    for i in range(n):
        j=(i+1)%n
        for l in range(3):
            v=[anillos[l][i],anillos[l][j],anillos[l+1][j],anillos[l+1][i]]
            # Una veta recorre la misma laja en altura, incluso donde bisela.
            # El núcleo bajo redondea el canto erosionado sin borrar la silueta rota.
            exposicion=math.cos(ang+math.tau*(i+.5)/n-.65)
            mat="CumRocaCara" if exposicion<-.42 else matA
            if l==2 and exposicion>.58:mat="CumRocaLuz"
            p.mesh(v,[[0,2,3],[0,1,2]],mat,recalc=False,normal_center=nucleo,normal_up=.22)
        v=[(cx+offsetx+w*.15,cy+h*1.026,cz+offsetz),anillos[3][j],anillos[3][i]]
        p.mesh(v,[[0,2,1]],"CumRocaLuz",recalc=False)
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
    # Ambos extremos tienen el mismo eje y diámetro. Dos módulos consecutivos forman
    # una raíz continua sobre las juntas de los peldaños incluso desde su cara trasera.
    eje=[(0,.088,-.82),(-.02,.092,-.58),(-.065,.100,-.30),
         (-.023,.156,-.07),(.052,.124,.20),(.042,.097,.51),(0,.088,.82)]
    tubo(p,eje,[.083,.085,.088,.100,.091,.081,.083],"CumRaizHueso",pasos=3,segmentos=8)
    tubo(p,[(-.034,.101,-.74),(-.093,.109,-.51),(-.101,.19,-.31),
            (-.060,.263,-.08),(.021,.20,.08),(.036,.143,.26)],
         [.029,.042,.060,.049,.034,.016],"CumRaizSombra",pasos=3,segmentos=6)
    # Los dedos se separan a distintas cotas. Uno asciende por el canto, el otro
    # se aplasta contra la losa; las puntas no se repiten como una trenza simétrica.
    tubo(p,[(-.052,.117,-.32),(-.105,.177,-.18),(-.125,.27,-.045),
            (-.153,.352,.055),(-.167,.41,.17)],
         [.066,.054,.042,.025,.005],"CumRaizSol",pasos=2,segmentos=7)
    tubo(p,[(.019,.148,.04),(.084,.103,.11),(.124,.064,.20),
            (.153,.044,.32),(.179,.020,.48)],
         [.065,.051,.038,.024,.005],"CumRaizHueso",pasos=2,segmentos=6)
    tubo(p,[(.091,.088,.14),(.120,.132,.22),(.161,.161,.33)],
         [.031,.018,.003],"CumRaizSol",pasos=2,segmentos=5)

def raices_puerta():
    p=piece("Raices_Del_Porton")
    hueso,sol,sombra="CumRaizHueso","CumRaizSol","CumRaizSombra"
    # El eje del portón dista 33 cm del origen de la raíz en Z. La vara madre
    # atraviesa el intradós de la clave (Y=4,09); los dos hombros entran en sus dovelas.
    # Se conservan las puntas sobre la losa, delante de las tablas del cierre.
    def ramal(puntos,radios,material,segmentos=7,pasos=2):
        tubo(p,puntos,radios,material,pasos=pasos,segmentos=segmentos)

    ramal([(.04,4.22,-.57),(.04,3.96,-.56),(.05,3.62,-.53),
           (-.04,3.24,-.49),(-.33,2.86,-.43),(-.69,2.49,-.37),
           (-.99,2.06,-.33),(-1.13,1.47,-.27),(-1.03,.91,-.22),
           (-.92,.30,-.21),(-.92,.04,-.22)],
          [.304,.300,.269,.232,.195,.161,.124,.104,.084,.056,.024],hueso,9,3)
    ramal([(.065,3.69,-.52),(.14,3.35,-.49),(.43,2.96,-.45),
           (.81,2.55,-.40),(1.12,2.01,-.35),(1.24,1.46,-.31),
           (1.05,.99,-.25),(.85,.49,-.22),(.74,.04,-.22)],
          [.204,.208,.186,.150,.126,.101,.084,.054,.020],hueso,8,3)
    # Bifurcación central. Las dos hebras nacen en cámbium común y por delante de las tablas.
    ramal([(-.34,2.85,-.43),(-.39,2.51,-.37),(-.28,2.12,-.33),
           (-.17,1.80,-.34),(-.26,1.38,-.33),(-.23,.78,-.27),(-.2,.04,-.22)],
          [.124,.117,.104,.101,.091,.078,.025],sol)
    ramal([(.76,2.60,-.39),(.74,2.17,-.34),(.56,1.81,-.29),
           (.24,1.55,-.26),(-.11,1.23,-.27),(-.34,.89,-.29),(-.56,.04,-.22)],
          [.103,.096,.086,.076,.067,.056,.022],sombra)
    # Las ramas finas exteriores salen de juntas distintas y se enlazan con los troncos principales.
    ramal([(-1.24,3.64,-.61),(-1.08,3.45,-.54),(-.84,3.37,-.43),
           (-.62,3.24,-.36),(-.65,2.98,-.30),(-.69,2.49,-.37)],
          [.10,.094,.078,.065,.054,.041],sombra)
    ramal([(1.12,3.72,-.62),(1.06,3.49,-.50),(.82,3.31,-.44),
           (.68,3.11,-.40),(.65,2.87,-.36),(.81,2.55,-.40)],
          [.085,.080,.073,.060,.055,.042],sol)
    # Las ramificaciones de los márgenes quiebran el perfil del abanico a tres alturas.
    ramal([(-.65,2.52,-.37),(-1.08,2.38,-.32),(-1.40,2.25,-.28),
           (-1.60,2.02,-.21),(-1.65,1.78,-.15)],[.104,.081,.060,.035,.009],sol,6)
    ramal([(.37,3.06,-.45),(.76,2.93,-.35),(1.08,2.70,-.30),
           (1.47,2.45,-.26),(1.60,2.17,-.18)],[.105,.093,.077,.043,.013],hueso,7)
    for lado,pie_externo,pie_interno in ((-1,1.57,.59),(1,1.52,1.10)):
        ramal([(lado*1.15,1.65,-.29),(lado*1.35,1.38,-.29),
               (lado*1.50,1.07,-.26),(lado*1.45,.52,-.24),(lado*pie_externo,.06,-.22)],
              [.095,.079,.062,.037,.015],hueso,6)
        ramal([(lado*1.41,.98,-.26),(lado*1.32,.56,-.27),
               (lado*1.19,.21,-.28),(lado*pie_interno,.04,-.22)],
              [.056,.043,.034,.012],sol,6)
    ramal([(-.22,.68,-.27),(-.10,.46,-.31),(.06,.21,-.29),(.38,.04,-.22)],
          [.067,.049,.034,.012],hueso,6)
    ramal([(-.34,.88,-.29),(-.63,.60,-.30),(-.78,.28,-.25),(-1.10,.04,-.22)],
          [.055,.042,.027,.008],sombra,6)
    ramal([(.76,1.76,-.26),(.63,1.46,-.28),(.57,1.18,-.27),(.44,.99,-.24)],
          [.054,.041,.027,.007],sol,5)
    ramal([(-1.49,.075,-.16),(-.82,.13,-.26),(-.34,.10,-.19),(.76,.045,-.13)],
          [.037,.075,.059,.013],hueso,6,3)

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
