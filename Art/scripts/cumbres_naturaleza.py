"""Flora de las Cumbres y afloramientos. Una pieza centrada y editable por individuo o mata."""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit_formas import MATERIALS, Vector, bloque, elipsoide, lamina, piece, termina, tubo
from cumbres_arbolado import aliso_dorado as arbol_dorado
from cumbres_muestras import pino, pigmento
from cumbres_cantera import afloramiento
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
        # Las estrías envuelven las fibras y cambian su posición entre nudo y nudo.
        # Un radio decreciente permite ver el hueco entre los ramales desde un costado.
        if max(radios)>.089:
            for lado in (-1,1):
                fibra=[];calibre=[]
                for k,((x,y,z),radio) in enumerate(zip(puntos,radios)):
                    ang=.77*lado+.28*math.sin(k*.79+lado)
                    fibra.append((x+math.sin(ang)*radio*.91,y,z-math.cos(ang)*radio*.91))
                    calibre.append(max(.003,radio*.15))
                tubo(p,fibra,calibre,"CumRaizSol" if lado<0 else "CumRaizSombra",pasos=pasos,segmentos=5)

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
    afloramiento("Aguja_De_Esquisto",23,2.11,3.04,2.39)
    afloramiento("Laja_De_Cornisa",58,3.65,1.24,2.66)
    fachada_roca("Pared_De_Escalada",84)
    fachada_roca("Pared_Del_Taller",125)
    fachada_roca("Pared_Del_Glifo",190)
    pena_de_la_gruta()
    raices_grada()
    raices_puerta()
    termina("Flora y peñas de Cumbres","iso",(.27,.3,.35))
