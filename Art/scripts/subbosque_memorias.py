"""Subbosque, C11: el pozo de entrada y cuatro épocas de la misma calle.

El hastial se extiende sobre X y la cumbrera sobre Z. Cada solar se expresa en
metros alrededor del centro de apoyo. La posición y el giro están en el plano.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_formas import MATERIALS, bloque, elipsoide, lamina, piece, tabla, termina, tubo


# Las claves sirven al constructor y a las vistas en Blender. El material del
# Workbench recibe valores lineales. Las muestras son tonos medios visibles sRGB.
def lin(v):
    v = v / 255
    return ((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92


PALETA = {
    'SB_Piedra': (126,110,146), 'SB_CalizaDeCanto': (159,140,163), 'SB_Junta': (80,66,92),
    'SB_LajaClara': (143,123,155), 'SB_LajaMedia': (124,108,143), 'SB_LajaOscura': (98,86,119),
    'SB_Grada': (197,166,153), 'SB_GradaClara': (222,188,164), 'SB_SombraAljibe': (65,50,73),
    'SB_Enlucido': (169,143,148), 'SB_EnlucidoSombra': (136,118,143),
    'SB_Roble': (95,73,76), 'SB_RobleLuz': (145,103,81), 'SB_Duela': (100,76,75),
    'SB_PizarraTeja': (100,87,113), 'SB_TejaVioleta': (120,101,122), 'SB_TejaMusgosa': (114,113,76),
    'SB_MusgoOliva': (145,145,88), 'SB_MusgoSeco': (171,151,102), 'SB_Hiedra': (100,111,68),
    'SB_VentanaLuz': (255,202,118), 'SB_VentanaPenumbra': (79,77,98), 'SB_Laton': (185,137,81),
    'SB_TejaVino': (137,84,94), 'SB_TejaArcilla': (163,99,96), 'SB_TejaApagada': (116,76,91),
    'SB_Forja': (86,72,81), 'SB_LuzAceite': (255,211,126),
    'SB_EcoEmision': (199,166,255), 'SB_EcoTrama': (143,117,215), 'SB_EcoBorde': (222,199,255), 'SB_EcoVelo': (165,140,229),
}
# El banco exterior ve la cara en sombra del sillar. La segunda comparación
# dejó esa familia 24–40 niveles por debajo del recorte: se compensa en lineal
# sin blanquear hierro, luces, teja roja ni el dibujo de los ecos.
for clave,rgb in PALETA.items():
    ganancia=2.55 if any(t in clave for t in ('Laja','Piedra','Caliza','Grada')) else 1.58
    if any(t in clave for t in ('Musgo','Enlucido','Roble','PizarraTeja','TejaVioleta')):ganancia=2.12
    if clave in ('SB_EcoTrama','SB_EcoBorde','SB_EcoEmision'):rgb=(rgb[0],max(60,rgb[1]-12),255)
    MATERIALS[clave]=tuple(min(.99,lin(c)*ganancia) for c in rgb)
PIEDRAS = ['SB_LajaOscura','SB_LajaMedia','SB_Piedra','SB_LajaClara']


def interp(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


class Fachada:
    """Crujía ortogonal de dimensiones físicas. Los voladizos tienen su propia medida."""
    def __init__(self,ancho,fondo,fondo_ornamentos,hasta_rellano=0):
        self.ancho=ancho
        self.fondo=fondo
        self.du=(ancho,0,0)
        self.dv=(0,0,fondo)
        self.base=(-ancho/2,0,-fondo/2)
        self.fondo_ornamentos=fondo_ornamentos
        self.hasta_rellano=hasta_rellano

    def q(self,u,h,v):
        # Los salientes y retranqueos de la fachada conservan sus centímetros
        # aunque la crujía cambie de fondo. No se estiran balcones ni dinteles.
        if v <= self.hasta_rellano:
            z=v*self.fondo_ornamentos
        elif v < 1:
            rellano=self.hasta_rellano*self.fondo_ornamentos
            z=rellano+(v-self.hasta_rellano)*(self.fondo-rellano)/(1-self.hasta_rellano)
        else:
            z=self.fondo+(v-1)*self.fondo_ornamentos
        return (self.base[0]+u*self.ancho,h,self.base[2]+z)

    def solido(self,p,u0,u1,h0,h1,v0,v1,mat):
        p.hull([self.q(u,h,v) for u in (u0,u1) for h in (h0,h1) for v in (v0,v1)],mat)

    def liston(self,p,a,b,r,mat):
        p.sweep([self.q(*a),self.q(*b)],[r,r],mat,segments=4,smooth=False)


def altura_del_faldon(alero,alto,quiebre,u,v):
    cresta=alero+(alto-alero)*(1-abs(u-quiebre)/(quiebre if u<quiebre else 1-quiebre))
    return cresta-.07*math.sin(math.pi*max(0,min(1,v)))


def cubierta(p,base,alero,alto,quiebre,variacion=0):
    rng=random.Random(330+variacion)
    def perfil(u,v):
        return base.q(u,altura_del_faldon(alero,alto,quiebre,u,v),v)
    def tramo(a,b,r,mat):
        p.sweep([a,b],[r,r],mat,segments=5,smooth=False)
    for lo,hi in [(-.065,quiebre),(quiebre,1.065)]:
        corners=[perfil(lo,-.075),perfil(hi,-.075),perfil(hi,1.08),perfil(lo,1.08)]
        for i in range(4):
            tramo(corners[i],corners[(i+1)%4],.07,'SB_Roble')
        # La tablazón acompaña el pequeño asiento longitudinal de la cubierta.
        # Una cara única y plana enterraba las tejas en el centro del faldón.
        for tramo_v in range(7):
            a=-.075+1.155*tramo_v/7;z=-.075+1.155*(tramo_v+1)/7
            paño=[perfil(lo,a),perfil(hi,a),perfil(hi,z),perfil(lo,z)]
            p.hull([(x,h-.013,y) for x,h,y in paño]+[(x,h-.112,y) for x,h,y in paño],
                   'SB_PizarraTeja')
        # Tejas con ancho variable y arranque desplazado media pieza en cada hilada.
        tejas=7
        for i in range(9):
            ext=-.065 if lo<quiebre else 1.065
            u0=ext+(quiebre-ext)*i/9;u1=ext+(quiebre-ext)*(i+1)/9
            desfase=.5*(i%2)
            for j in range(-1,tejas):
                a=max(-.075,-.075+1.155*(j+desfase)/tejas);b=min(1.08,-.075+1.155*(j+1+desfase)/tejas)
                if b-a<.014: continue
                verts=[perfil(u0,a+.003),perfil(u0,b-.003),perfil(u1,b-.003),perfil(u1,a+.003)]
                grosor=rng.uniform(.025,.055)
                p.hull([(x,h+.018+(grosor if k<2 else 0),z) for k,(x,h,z) in enumerate(verts)]+[(x,h+.004,z) for x,h,z in verts],rng.choice(['SB_TejaVino','SB_TejaArcilla','SB_TejaApagada','SB_TejaVino'] if variacion==7 else ['SB_PizarraTeja','SB_TejaVioleta','SB_TejaMusgosa','SB_PizarraTeja']))
                if variacion!=7 and rng.random()<.71:
                    # Lenguas de musgo con ápice colgante; se dejan huecos de pizarra.
                    for q in range(rng.randrange(3,7)):
                        u=rng.uniform(min(u0,u1),max(u0,u1)); v=rng.uniform(a,b); mw=rng.uniform(.021,.065); mh=rng.uniform(.023,.073)
                        up=1 if u<quiebre else -1
                        verts=[perfil(u,v-mw),perfil(u+up*mh,v-mw*.33),perfil(u+up*mh*.85,v+mw),perfil(u-up*mh*.45,v+mw*.32)]
                        verts=[(x,h+.09,z)for x,h,z in verts]
                        lamina(p,verts,[(0,1,2,3)],rng.choice(['SB_MusgoOliva','SB_MusgoSeco','SB_Hiedra']),verts[0],.8)
        for v in [j/23 for j in range(24)]:
            if variacion!=7 and rng.random()<.54:
                at=perfil(ext,v);tubo(p,[at,(at[0]-.02,at[1]-.1,at[2]),(at[0]+.015,at[1]-rng.uniform(.15,.30),at[2])],[.043,.035,.008], 'SB_MusgoSeco',2,4)


def remate_de_vivienda(p,b,h,roja):
    """Estructura de roble y huecos de servicio en las dos caras del callejón."""
    # Las carreras y los pies derechos son compartidos por paños contiguos.
    for lado in ('fondo','izquierda'):
        if lado=='fondo':
            def q(t,y,fuera):
                alero=1.053 if roja and y>=1.50 else 1.017
                return b.q(t,y,alero+fuera/b.fondo)
        else:
            def q(t,y,fuera):return b.q(-.012-fuera/b.ancho,y,t)
        def viga(a,y,c,z,r=.044):
            p.sweep([q(a,y,.036),q(c,z,.036)],[r,r],'SB_Roble',segments=4,smooth=False)
        def caja(a,c,lo,hi,offset,espesor,mat):
            p.hull([q(u,y,r) for u in (a,c) for y in (lo,hi) for r in (offset,offset+espesor)],mat)
        def ventana(mid,low,alto,ancho,con_postigo):
            iz=mid-ancho*.5;de=mid+ancho*.5
            caja(iz-.014,de+.014,low-.035,alto+.04,.018,.034,'SB_Roble')
            caja(iz,de,low,alto,.046,.021,'SB_VentanaPenumbra' if con_postigo else 'SB_VentanaLuz')
            for pos in (iz,mid,de):viga(pos,low,pos,alto,.024)
            caja(iz-.028,de+.03,low-.075,low-.021,.035,.093,'SB_RobleLuz')
            for y in (low+.40*(alto-low),alto):caja(iz,de,y-.018,y+.018,.063,.020,'SB_Roble')
            if con_postigo:
                for start in (iz-.10,de+.018):
                    for j in range(3):caja(start+j*.027,start+(j+1)*.027-.001,low+.017,alto-.008,.04,.026,'SB_Duela')
                    for hh in (low+.1,alto-.11):caja(start,start+.081,hh,hh+.026,.062,.023,'SB_Forja')
        for u in (.02,.34,.67,.98):viga(u,.14,u,h,.058)
        for y in (.23,1.58,h):viga(.006,y,.994,y,.065)
        for u in (.04,.69):
            viga(u,.32,u+.24,.78)
            if roja:viga(u,1.72,u+.25,2.18)
        if roja:
            ventana(.50,1.92,2.60,.235,True)
            if lado=='fondo':
                ventana(.81,.68,1.17,.185,False)
                # Portezuela de carbonera, remachada y cerrada, y una
                # contraventana abierta bajo el vuelo del segundo piso.
                caja(.125,.50,.23,1.17,.005,.029,'SB_Roble')
                for j in range(7):
                    t=.141+j*.049
                    caja(t,t+.046,.25,1.14,.034,.033,'SB_Duela' if j%3 else 'SB_RobleLuz')
                for y in (.38,.93):caja(.12,.49,y,y+.043,.066,.020,'SB_Forja')
                p.sweep([q(.156,.33,.083),q(.453,1.08,.083)],[.03,.03],'SB_RobleLuz',segments=4)
                for y in (.40,.95):
                    cen=q(.445,y,.097)
                    elipsoide(p,cen,(.023,.022,.020),'SB_Laton',2,0,1)
                for j in range(5):
                    t=.199+j*.153
                    p.sweep([q(t,1.43,.018),q(t,1.59,.162)],[.047,.05],
                            'SB_RobleLuz',segments=4,smooth=False)
                # La carpintería del ático queda delante del plano inclinado del hastial.
                viga(.29,3.22,.46,3.79,.043)
                viga(.70,3.22,.50,3.80,.043)
                caja(.405,.56,3.28,3.61,.127,.025,'SB_Roble')
                caja(.421,.544,3.31,3.58,.151,.016,'SB_VentanaPenumbra')
                for j in range(4):
                    caja(.42,.546,3.34+j*.055,3.36+j*.055,.169,.031,'SB_RobleLuz')
            else:
                ventana(.49,.66,1.29,.24,False)
                for t in (.05,.94):
                    viga(t,.32,.27 if t<.5 else .74,1.31,.054)
            # Aparejo expuesto en los dos encuentros del muro, con las juntas
            # de las hiladas alternadas y el canto visible desde el callejón.
            for j in range(4):
                for t in (.015,.877):
                    offset=.024 if j%2 else 0
                    caja(t+offset,t+.104,.21+j*.131,.331+j*.131,.007,.033,
                         PIEDRAS[(j+(2 if t>.5 else 0))%4])
        else:
            ventana(.50,.66,1.45,.25,lado=='izquierda')
        # Apoyos de piedra bajo los pies derechos y mechinales de las vigas.
        for j in range(10):
            caja(j*.10+.003,(j+1)*.10-.007,.05,.20,.000,.042,
                 PIEDRAS[(j+(1 if lado=='fondo' else 2))%len(PIEDRAS)])
        if roja:
            for u in (.08,.27,.46,.65,.84,.97):
                caja(u-.022,u+.022,1.49,1.63,.027,.13,'SB_RobleLuz')


def interior_de_fotografia(p,b):
    # Una tablazón vista desde la puerta, con un banco de trabajo en la pared
    # del fondo y un pequeño tragaluz. Toda la zona del umbral queda transitable.
    for k in range(10):
        b.solido(p,.043,.961,.006,.043,.048+k*.089,.048+(k+1)*.089-.001,'SB_RobleLuz' if k%4==0 else 'SB_Duela')
    for u in (.12,.88):
        b.liston(p,(u,1.85,.08),(u,1.85,.92),.065,'SB_Roble')
    for u in (.17,.56):
        for v in (.75,.88):b.solido(p,u-.018,u+.018,.045,.50,v-.019,v+.019,'SB_Roble')
    for i in range(4):
        b.solido(p,.13,.62,.50,.56,.72+.05*i,.769+.05*i,'SB_RobleLuz')
    for m,u in enumerate((.22,.33,.45)):
        b.solido(p,u,u+.06,.56,.579,.74,.83,'SB_CalizaDeCanto' if m%2 else 'SB_Grada')
    # Fotografías enmarcadas a altura de los ojos sobre el banco del revelado.
    # Hendiduras, siluetas y cristales se leen al asomarse desde la calle.
    for k,(v,w,y,alto) in enumerate(((.29,.15,.88,.38),(.48,.115,.81,.30),(.65,.13,1.02,.32))):
        b.solido(p,.043,.069,y,y+alto,v-w/2,v+w/2,'SB_RobleLuz')
        b.solido(p,.068,.074,y+.024,y+alto-.024,v-w/2+.008,v+w/2-.008,'SB_Grada')
        b.solido(p,.074,.078,y+.042,y+alto-.045,v-w/2+.016,v+w/2-.016,'SB_VentanaPenumbra')
        cen=b.q(.082,y+.56*alto,v)
        elipsoide(p,cen,(.032,.051,.037),'SB_EnlucidoSombra',91+k,0,1)
        cen=b.q(.082,y+.32*alto,v)
        elipsoide(p,cen,(.043,.061,.051),'SB_Roble',94+k,0,1)
    for u in (.24,.52):
        for kk in range(3):
            b.solido(p,u,u+.093,.56+.036*kk,.593+.036*kk,.745+.004*kk,.809+.004*kk,
                     ('SB_Duela','SB_Enlucido','SB_RobleLuz')[kk])

def casa_fotografia():
    p=piece('Casa_De_La_Fotografia'); b=Fachada(2.7685,3.20,2.7198)
    alero,alto,quiebre=1.90,4.05,.45
    for y0,y1,m in [(0,.20,'SB_Piedra'),(.20,.94,'SB_EnlucidoSombra'),(.94,alero,'SB_Enlucido')]:
        b.solido(p,0,1,y0,y1,0,.045,m)
        b.solido(p,0,1,y0,y1,.95,1,m)
        b.solido(p,0,.04,y0,y1,.04,.96,m)
        b.solido(p,.96,1,y0,y1,.04,.08,m)
        b.solido(p,.96,1,y0,y1,.390,.96,m)
        if y1>1.45:
            b.solido(p,.96,1,1.45,y1,.08,.390,m)
    for v in [0,1]:
        p.hull([b.q(u,y,d) for d in [v-.012,v+.012] for u,y in [(0,alero),(1,alero),(quiebre,alto)]],'SB_EnlucidoSombra')
        for x,z in [(0,quiebre),(1,quiebre)]:b.liston(p,(x,alero,v-.04),(z,alto,v-.04),.071,'SB_Roble')
        b.liston(p,(quiebre,alero,v-.04),(quiebre,alto,v-.04),.055,'SB_Roble')
        for h in [2.42,3.05]:
            t=(h-alero)/(alto-alero);b.liston(p,(quiebre*t,h,v-.045),(1-(1-quiebre)*t,h,v-.045),.067,'SB_Roble')
    for u in [0,.13,.83,1]:b.liston(p,(u,.12,-.03),(u,alero,-.03),.073,'SB_Roble')
    for a in [.14,.67]:b.liston(p,(a,1.97,-.035),(a+.17,2.38,-.035),.045,'SB_Roble')
    b.liston(p,(.07,alero,-.033),(.92,alero,-.033),.09,'SB_Roble'); b.liston(p,(0,.25,-.03),(1,.25,-.03),.07,'SB_RobleLuz')
    # Ventana frontal con parteluz y cuadrícula, más una buhardilla oscura.
    for left,right,low,high,mat in [(.35,.67,.67,1.52,'SB_VentanaLuz'),(.41,.53,2.65,3.0,'SB_VentanaPenumbra')]:
        b.solido(p,left,right,low,high,-.033,-.018,mat)
        for u in [left,left+.33*(right-left),left+.67*(right-left),right]:b.liston(p,(u,low,-.047),(u,high,-.047),.035,'SB_Roble')
        for h in [low,low+.32*(high-low),low+.66*(high-low),high]:b.liston(p,(left,h,-.047),(right,h,-.047),.034,'SB_Roble')
    for v in [0,.397,.65,.98]:b.liston(p,(1.02,.12,v),(1.02,alero,v),.079,'SB_Roble')
    for h in [.24,.75,alero]:
        b.liston(p,(1.016,h,.39),(1.016,h,1),.074,'SB_RobleLuz')
        if h==alero:b.liston(p,(1.016,h,0),(1.016,h,.39),.074,'SB_RobleLuz')
    for v in [.51,.81]:
        b.solido(p,1.013,1.035,.82,1.63,v-.095,v+.095,'SB_VentanaLuz')
        for j in [-1,0,1]:b.liston(p,(1.055,.81,v+.095*j),(1.055,1.68,v+.095*j),.032,'SB_Roble')
        for h in [.81,1.18,1.64]:b.liston(p,(1.054,h,v-.102),(1.054,h,v+.102),.036,'SB_Roble')
    for v in [.70]:
        b.solido(p,1.04,1.07,.26,.70,v,v+.15,'SB_Duela')
        b.liston(p,(1.07,.30,v),(1.07,.67,v+.15),.035,'SB_RobleLuz')
    # Friso inferior del costado, contrafuertes del hastial y alféizares tallados.
    for j in range(15):
        v=(j+.45)/15
        if .07<v<.39:continue
        b.solido(p,1.018,1.046,.25,.43,v-.022,v+.022,'SB_RobleLuz' if j%4 else 'SB_Duela')
    for x in [.13,.86]:
        b.liston(p,(x,.77,-.038),(x+.07,1.17,-.045),.054,'SB_RobleLuz')
    for v in [.51,.81]:
        b.solido(p,1.04,1.14,.75,.82,v-.13,v+.13,'SB_RobleLuz')
    for v in [.09,.49,.94]:
        b.liston(p,(1.033,alero-.25,v),(1.062,alero+.035,v+.11),.044,'SB_RobleLuz')
    remate_de_vivienda(p,b,alero,False)
    interior_de_fotografia(p,b)
    cubierta(p,b,alero,alto,quiebre)
    # Chimenea de sillares con cara abierta y cerco hollinado.
    x,_,z=b.q(.58,0,.64)
    # Las primeras hiladas se recortan contra el faldón bajo el propio cañón.
    # El mortero interior cierra las juntas también por el costado descendente.
    def asiento(px,pz):
        dx,dz=px-b.base[0],pz-b.base[2]
        u=(dx*b.du[0]+dz*b.du[2])/(b.ancho*b.ancho)
        v=(dx*b.dv[0]+dz*b.dv[2])/(b.fondo*b.fondo)
        return altura_del_faldon(alero,alto,quiebre,u,v)-.045
    def zocalo(x0,x1,z0,z1,low,high,material):
        esquinas=[(px,asiento(px,pz),pz) for px,pz in ((x0,z0),(x1,z0),(x1,z1),(x0,z1))]
        perfil=[]
        for a,c in zip(esquinas,esquinas[1:]+esquinas[:1]):
            if a[1]<high:perfil.append(a)
            if (a[1]<high)!=(c[1]<high):perfil.append(interp(a,c,(high-a[1])/(c[1]-a[1])))
        if len(perfil)>=3:
            p.hull([(px,min(high-.001,max(low,y)),pz) for px,y,pz in perfil]+
                   [(px,high,pz) for px,_,pz in perfil],material)
    minimo=min(asiento(x+dx,z+dz) for dx in [-.24,.24] for dz in [-.215,.215])
    zocalo(x-.232,x+.232,z-.210,z+.210,minimo-.02,3.855,'SB_Junta')
    for row in range(math.floor((minimo-3.85)/.17),0):
        mid=3.85+row*.17
        for j in range(3):
            bx=x+(j-1)*.16
            zocalo(bx-.076,bx+.076,z-.215,z+.215,mid-.0825,mid+.0825,PIEDRAS[(j+row)%4])
    for row in range(7):
        for j in range(3):
            bx=x+(j-1)*.16
            bloque(p,(bx,3.85+row*.17,z),(.152,.165,.43),PIEDRAS[(j+row)%4],.013)
    for s in [-1,1]:
        bloque(p,(x+s*.205,5.0,z),(.13,.19,.57),'SB_LajaClara',.014)
        bloque(p,(x,5.0,z+s*.215),(.29,.19,.14),'SB_LajaMedia',.014)


def casa_eco(nombre,ancho,fondo,fondo_ornamentos,alero,alto,ridge,segunda):
    """Restos de una casa sostenidos por jambas, tijeras y cabios luminosos.

    El extremo de la cubierta de la casa estrecha conserva un porche abierto.
    Sus frontones y jambas dejan un espesor perceptible desde dentro y fuera.
    """
    from mathutils import Vector
    p=piece(nombre); b=Fachada(ancho,fondo,fondo_ornamentos)
    frente=.125 if segunda else .060;fondo_muro=.975
    tinta='SB_EcoTrama'
    def barra(a,c,radio,mat):
        tubo(p,[a,c],[radio,radio],mat,1,6)
    def paño(puntos,espesor):
        p.hull([tuple(Vector(pos)+Vector(espesor)*lado) for pos in puntos for lado in (-.5,.5)],'SB_EcoVelo')
    def losa(u0,u1,y0,y1,v0,v1,mat):
        b.solido(p,u0,u1,y0,y1,v0,v1,mat)
    # Las cuatro zapatas y el umbral dibujan la huella completa de tres metros.
    for u in (0,1):
        for v in (0,1):
            losa(u-.044,u+.044,-.009,.072,v-.021,v+.021,'SB_EcoTrama')
        b.liston(p,(u,.043,0),(u,.043,1),.015,tinta)
    for v in (0,1):b.liston(p,(0,.044,v),(1,.044,v),.015,tinta)
    for v in (frente,fondo_muro):
        for u in (0,1):
            b.liston(p,(u,.06,v),(u,alero,v),.021,'SB_EcoBorde')
            for y in (.08,alero-.06):
                losa(u-.031,u+.031,y,y+.047,v-.021,v+.021,'SB_EcoEmision')
        b.liston(p,(0,alero,v),(1,alero,v),.018,'SB_EcoBorde')
        b.liston(p,(ridge,alero+.017,v),(ridge,alto-.035,v),.017,'SB_EcoEmision')
        # Fragmentos de frontón con cuatro caras de canto. El óculo central queda vacío.
        for a,c in ((.047,.29),(.71,.954)):
            y0=alero+.022
            def altura(u):return alero+(alto-alero)*(1-abs(u-ridge)/(ridge if u<ridge else 1-ridge))-.043
            paño([b.q(a,y0,v),b.q(c,y0,v),b.q(c,altura(c),v),b.q(a,altura(a),v)],(0,0,.045))
        for a,c in ((0,ridge),(ridge,1)):
            b.liston(p,(a,alero if a!=ridge else alto,v),(c,alto if c==ridge else alero,v),.023,'SB_EcoBorde')
    # Caras distintas, cada una con un zócalo bajo, travesaño y una abertura real.
    fachadas=[
        (lambda t,h:b.q(t,h,frente),(0,0,.046),[(.46,.05,.13)]),
        (lambda t,h:b.q(1-t,h,fondo_muro),(0,0,-.046),[(.47,.52,.14)]),
        (lambda t,h:b.q(1,h,frente+t*(fondo_muro-frente)),(-.042,0,0),
         [(.26,.58,.09),(.71,.58,.09)]),
        (lambda t,h:b.q(0,h,fondo_muro-t*(fondo_muro-frente)),(.042,0,0),[(.39,.62,.11)])]
    for face,(q,grosor,aberturas) in enumerate(fachadas):
        def rect(x0,x1,y0,y1):
            paño([q(x0,y0),q(x1,y0),q(x1,y1),q(x0,y1)],grosor)
        barra(q(0,alero-.045),q(1,alero-.045),.022,'SB_EcoBorde')
        for a,c in ((0,.18),(.83,1)):
            rect(a,c,.09,.25)
            rect(a,c,alero-.220,alero-.066)
        for x in (.016,.984):
            d=.085 if x<.5 else -.085
            barra(q(x,alero-.415),q(x+d,alero-.077),.017,tinta)
            rect(min(x,x+d*.17),max(x,x+d*.17),.255,alero-.214)
        for cx,base,half in aberturas:
            spring=alero-(.40 if base>.1 else .36)
            for sign in (-1,1):
                x=cx+sign*half
                barra(q(x,base),q(x,spring),.016,'SB_EcoEmision')
                rect(min(x,x+sign*.016),max(x,x+sign*.016),base+.008,spring-.04)
            points=[q(cx+half*math.cos(math.pi*j/10),spring+.205*math.sin(math.pi*j/10)) for j in range(11)]
            tubo(p,points,[.019],'SB_EcoBorde',1,6)
            barra(q(cx-half,base),q(cx+half,base),.018,tinta)
            if base>.10:
                barra(q(cx,base),q(cx,spring+.19),.013,tinta)
                rect(cx-half+.010,cx+half-.01,base+.008,base+.075)
        if segunda and face==1:
            for y in (.37,.62):barra(q(.13,y),q(.88,y),.012,tinta)
    # Cabios y piezas de pizarra espectral separados. El caballete llega hasta
    # la punta del hastial; los pares exteriores se reciben en el poste del porche.
    def roof(u,v):
        return b.q(u,altura_del_faldon(alero,alto,ridge,u,v),v)
    for a,c in ((-.052,ridge),(ridge,1.052)):
        for v in (frente,.35,.58,.80,fondo_muro):
            barra(roof(a,v),roof(c,v),.022 if v in (frente,fondo_muro) else .012,'SB_EcoBorde' if v in (frente,fondo_muro) else tinta)
        for i in range(5):
            u=a+(c-a)*i/4
            f=frente if i not in (0,4) or abs(u-ridge)>.001 else .012
            barra(roof(u,f),roof(u,.985),.018 if i in (0,4) else .011,tinta)
        for j in range(3):
            t=.18+j*.285
            for i in range(3):
                u=a+(c-a)*i/3;end=a+(c-a)*(i+.83)/3
                dy=.105 if (i+j)%2 else .080
                paño([roof(u,t),roof(end,t+.011),roof(end,t+dy),roof(u,t+dy-.02)],(0,.033,0))
    for v in (.014,.984):
        losa(ridge-.037,ridge+.037,alto-.039,alto+.057,v-.022,v+.022,'SB_EcoEmision')
    if segunda:
        # Mansarda lateral a dos aguas. La cumbrera nueva penetra la pendiente
        # de la casa y los dos pares inferiores se reciben en la carrera del muro.
        centro=.645
        cara=-.050
        hombro=alero+.45
        clave=hombro+.285
        for sign in (-1,1):
            costado=centro+sign*.116
            marco=[b.q(cara,alero-.021,costado),b.q(cara,hombro,costado),
                   b.q(cara,clave,centro)]
            for a,c in zip(marco,marco[1:]):
                barra(a,c,.025,'SB_EcoBorde')
            barra(marco[1],b.q(.305,hombro,costado),.018,tinta)
            tejado=[marco[1],marco[2],b.q(.460,clave,centro),b.q(.305,hombro,costado)]
            paño(tejado,(0,.029,0))
            paño([marco[0],marco[1],b.q(.305,hombro,costado)],(0,0,.041))
        barra(b.q(cara,clave,centro),b.q(.460,clave,centro),.022,'SB_EcoBorde')
        for y in (alero+.066,hombro-.022):
            barra(b.q(cara,y,centro-.116),b.q(cara,y,centro+.116),.018,'SB_EcoBorde')
        barra(b.q(cara,alero+.074,centro),b.q(cara,clave-.038,centro),.015,tinta)


def dovelas(p,b,centro,arranque,rx,ry,espesor,v0,v1,cuantas,semilla):
    rng=random.Random(semilla)
    for j in range(cuantas):
        a=math.pi*(j+.018)/cuantas;c=math.pi*(j+.982)/cuantas
        puntos=[]
        for v in [v0,v1]:
            for t in [a,c]:
                for k in [0,1]:
                    # El primer radio se expresa como fracción del ancho de la fachada.
                    puntos.append(b.q(centro+(rx+espesor*k)*math.cos(t),arranque+(ry+espesor*3*k)*math.sin(t),v))
        p.hull(puntos,rng.choice(PIEDRAS[1:]))


def vano(p,b,c,base,w,h,v,mat):
    plano=[b.q(c-w,base,v),b.q(c+w,base,v)]
    plano +=[b.q(c+w*math.cos(math.pi*i/12),base+h*.73+h*.27*math.sin(math.pi*i/12),v) for i in range(13)]
    # También se ve desde el interior; tiene una caja real con trasera.
    p.hull(plano+[(x+.014,yy,z+.035) for x,yy,z in plano],mat)


def taller():
    p=piece('Taller_De_Nara'); b=Fachada(1.7875,3.02,1.4028);rng=random.Random(290)
    # Comprimir solo la dimensión vertical de esta torre para casar la imposta
    # y ambas ojivas con las jambas medidas (4,54 m en el primer pase).
    q_metrica=b.q
    def forja(u,altura,v): return q_metrica(u,altura*.82,v)
    b.q=forja
    # Espadaña. Las dos luces superiores están abiertas; las juntas en la fábrica
    # dejan hueco también en la cara posterior, incluso desde la cámara TER.
    ancho=math.hypot(b.du[0],b.du[2]); altura_arco=1.73
    for fila in range(10):
        hy=.245; y=(fila+.5)*hy; offset=(fila%2)/2
        for j in range(-1,7):
            left=max(0,(j+offset)/6);right=min(1,(j+1+offset)/6)
            if right-left<.035:continue
            medio=(left+right)/2
            limite=.22*math.sqrt(max(0,1-((y-altura_arco)/.64)**2)) if y>altura_arco else .22
            if abs(medio-.49)<limite+.06:continue
            b.solido(p,left+.007,right-.007,y-hy*.47,y+hy*.47,-.05,.46,rng.choice(PIEDRAS))
    for c in [.49]:dovelas(p,b,c,altura_arco,.22,.63,.083,-.09,.42,11,50)
    for lado,c in [(-1,.22),(1,.76)]:
        for j in range(7):b.solido(p,c-.048,c+.048,j*.242+.008,(j+1)*.242,-.10,.42,PIEDRAS[j%4])
    # Imposta, tres pilares y dos ojivas de la planta superior.
    b.solido(p,-.035,1.035,2.38,2.53,-.09,.46,'SB_CalizaDeCanto')
    for i,u in enumerate([.09,.49,.90]):
        for j in range(6):
            b.solido(p,u-.082,u+.082,2.55+j*.235,2.767+j*.235,-.06,.40,PIEDRAS[(i+j)%4])
        b.solido(p,u-.108,u+.108,3.72,3.85,-.08,.43,'SB_LajaClara')
    for i,u in enumerate([.29,.70]):dovelas(p,b,u,3.81,.135,.37,.063,-.075,.405,9,830+i)
    for i in range(6):
        if i in [2,3,4]:
            b.solido(p,i/6+.01,(i+1)/6,4.25,4.45+(i%2)*.09,0,.37,PIEDRAS[i%4])
    # Restos del taller: a través del arco se distingue el tablado posterior.
    for j in range(7):
        a=b.q(.07+j*.14,0,.00);z=b.q(.07+j*.14,0,1.23)
        tabla(p,(a[0],a[2]),(z[0],z[2]),ancho*.135,.095,'SB_Duela',-.022,j)
    # En planta, la pared de campanas precede a un recinto de taller en ruinas.
    # La fábrica lateral sigue hasta el muro de carga posterior; un tramo
    # conservado de tejadillo da cobijo al banco contra ese muro.
    for u in (.015,.925):
        for j in range(6):
            l=.365+j*.165
            rows=(7,6,5,5,6,8)[j] if u<.5 else (6,5,4,3,5,7)[j]
            for k in range(rows):
                if (j in (2,3) and k in (2,3) and u<.5): continue
                b.solido(p,u,u+.069,k*.23+.014,(k+1)*.23-.005,l,l+.16,
                         PIEDRAS[(k+j+(2 if u>.5 else 0))%4])
            b.solido(p,u-.013,u+.083,rows*.23,rows*.23+.073,l-.004,l+.162,'SB_CalizaDeCanto')
    for fila in range(8):
        for j in range(7):
            if fila==7 and j in (2,5):continue
            lo=.047+.131*j
            b.solido(p,lo,lo+.128,.011+fila*.228,.226+fila*.228,1.23,1.32,PIEDRAS[(fila+j)%4])
    for u in (.11,.84):
        b.solido(p,u,u+.045,.032,.55,.97,1.19,'SB_Roble')
        b.liston(p,(u,.43,.86),(u,.63,1.15),.039,'SB_RobleLuz')
    for j in range(5):b.solido(p,.1,.9,.55,.61,.86+j*.063,.919+j*.063,'SB_RobleLuz')
    for u in (.07,.93):
        b.liston(p,(u,1.19,.83),(u,1.67,1.24),.067,'SB_Duela')
    for j in range(10):
        l=.024+j*.099;r=l+.095
        cor=[b.q(u,1.44+(v-.79)*.55,v) for u,v in [(l,.79),(r,.79),(r,1.37),(l,1.37)]]
        p.hull(cor+[(x,y-.046,z) for x,y,z in cor],PIEDRAS[j%4])
    # Pequeñas lenguas de liquen que siguen las juntas de los lados caídos.
    for j in range(19):
        x,y,z=b.q(rng.choice([.025,.12,.83]),rng.uniform(2.38,3.25),-.09)
        elipsoide(p,(x,y,z),(.045,.035,.028),'SB_Hiedra',j,.17,1)


def archivo():
    p=piece('Archivo_De_Piedra')
    # La escalera pública remata a 1,23 m de la fachada. Preservar allí
    # el borde de la L deja 0,85 m de altura para el gato bajo el rellano.
    # La profundidad adicional del almacén comienza detrás de este recorrido.
    b=Fachada(3.0344,3.45,2.05,hasta_rellano=.63)
    rng=random.Random(731)
    # En fachada hay dos puertas de 0,95 m con suelo al mismo nivel fuera y dentro.
    # Cada hilada se corta contra los dos intradoses. En ninguna sección se
    # atraviesa un bloque global de mortero para entrar al archivo.
    entradas=[(.30,-.05,1.10,.16,.30),(.73,1.59,2.80,.16,.30)]
    def frente(s,y,r): return b.q(s,y,r)
    def lienzo(q,ymax,puertas=()):
        for row in range(math.ceil(ymax/.255)):
            y0=.015+row*.255; y1=min(ymax,y0+.255)
            if y1-y0<.04:continue
            for j in range(-1,7):
                a=max(0,(j+.5*(row%2))/6)
                c=min(1,(j+1+.5*(row%2))/6)
                if c-a<.026:continue
                spans=[(a,c)]
                for mx,base,arranque,rx,ry in puertas:
                    if y1<=base or y0>=arranque+ry:continue
                    ancho=rx if y0<=arranque else rx*math.sqrt(max(0,1-((y0-arranque)/ry)**2))
                    spans=[span for l,r in spans for span in ((l,min(r,mx-ancho)),(max(l,mx+ancho),r)) if span[1]-span[0]>.012]
                for l,r in spans:
                    # Un lecho interior detrás de cada sillar cierra incluso
                    # mirando desde la habitación hacia una junta del contraluz.
                    p.hull([q(u,y,t) for u in (l,r) for y in (y0-.007,y1+.009)
                            for t in (.035,.105)],'SB_Junta')
                    p.hull([q(u,y,t) for u in (l+.0008,r-.0008) for y in (y0+.004,y1-.004)
                            for t in (rng.uniform(-.012,.002),.043)],rng.choice(PIEDRAS[1:]))
                    p.hull([q(u,y,t) for u in (l+.0014,r-.0014) for y in (y0+.005,y1-.004)
                            for t in (.102,.108)],PIEDRAS[1+(j+row)%3])
    lienzo(frente,3.6,entradas)
    lienzo(lambda s,y,r:b.q(1-s,y,1-r),3.6)
    lienzo(lambda s,y,r:b.q(r,y,.105+.79*s),3.6)
    lienzo(lambda s,y,r:b.q(1-r,y,.105+.79*s),3.6)
    for c,base,spring,rx,ry in entradas:
        dovelas(p,b,c,spring,rx,ry,.024,-.036,.112,13,round(250*c))
        for u in (c-rx-.014,c+rx+.014):
            for j in range(5):
                y=max(.023,base)+(spring-max(.023,base))*j/5
                b.solido(p,u-.015,u+.015,y,y+(spring-max(.023,base))/5-.004,-.042,.108,'SB_CalizaDeCanto')
    # El piso alto forma una L entre el final de la escalera de dos tramos
    # (oeste) y la puerta del balcón. El hueco llega hasta el primer rellano.
    for j in range(11):
        l=.025+j*.086
        b.solido(p,l,l+.0855,1.52,1.62,-.013,.34,'SB_RobleLuz' if j%3 else 'SB_Duela')
        if l<.286:
            b.solido(p,l,min(l+.0855,.286),1.52,1.62,.34,.965,'SB_RobleLuz' if j%3 else 'SB_Duela')
    b.solido(p,.025,.975,-.065,.025,.035,.96,'SB_LajaClara')
    for u in (.11,.42,.70,.94):
        b.solido(p,u-.016,u+.016,1.42,1.52,.05,.94 if u<.286 else .29,'SB_Roble')
    # Zócalos y cornisas poseen sección en L en las cuatro esquinas.
    for h in (.21,1.52,3.35,3.52):
        for l,r in ((0,.14),(.46,1)) if h<1.0 else ((0,1),):
            b.solido(p,l,r,h,h+.07,-.043,.04,'SB_CalizaDeCanto')
        b.solido(p,-.026,1.026,h,h+.07,.96,1.035,'SB_CalizaDeCanto')
        for u in (-.025,.967):b.solido(p,u,u+.059,h,h+.07,-.035,1.022,'SB_CalizaDeCanto')
    for u in (.055,.95):
        for v in (-.061,.973):
            b.solido(p,u-.034,u+.034,.18,3.43,v,v+.068,'SB_LajaClara')
            for h in (.17,1.51,3.29):b.solido(p,u-.048,u+.048,h,h+.10,v-.015,v+.084,'SB_CalizaDeCanto')
    for c in (.23,.48):
        vano(p,b,c,1.96,.085,.99,-.036,'SB_VentanaPenumbra')
        for k in (-1,0,1):b.liston(p,(c+.081*k,1.97,-.053),(c+.081*k,2.67,-.053),.022,'SB_Roble')
        b.liston(p,(c-.087,2.31,-.054),(c+.087,2.31,-.054),.022,'SB_Roble')
        dovelas(p,b,c,2.68,.085,.27,.015,-.061,-.015,9,round(100*c))
    for s in (.17,.49,.81):
        for side in ('fondo','costado'):
            if side=='fondo':
                def q(u,y,dist):return b.q(u,y,1+dist)
            else:
                def q(u,y,dist):return b.q(-dist,y,u)
            for y in (.48,2.04):
                if side=='costado' and s!=.49:continue
                def panel(w,y0,y1,dist,mat):
                    p.hull([q(u,hh,r) for u in (s-w,s+w) for hh in (y0,y1) for r in (dist,dist+.025)],mat)
                panel(.085,y,y+.67,.009,'SB_Roble')
                panel(.067,y+.05,y+.61,.032,'SB_VentanaLuz' if y<1 else 'SB_VentanaPenumbra')
                panel(.008,y+.04,y+.62,.053,'SB_Forja')
                panel(.068,y+.29,y+.32,.053,'SB_Forja')
                panel(.102,y-.048,y+.006,.028,'SB_CalizaDeCanto')
    b.solido(p,.45,1.052,1.43,1.59,-.593,.025,'SB_LajaClara')
    b.solido(p,.44,1.052,1.586,1.62,-.60,.035,'SB_CalizaDeCanto')
    for u in (.48,.73,1.012):
        b.solido(p,u-.028,u+.028,.10,1.46,-.546,-.467,'SB_LajaClara')
        b.solido(p,u-.047,u+.047,-.018,.17,-.557,-.452,'SB_CalizaDeCanto')
        b.solido(p,u-.047,u+.047,1.31,1.43,-.557,-.452,'SB_CalizaDeCanto')
    for u in [.457,.555,.648,.744,.842,.932,1.025]:
        b.solido(p,u-.014,u+.014,1.62,1.993,-.587,-.552,'SB_LajaClara')
    b.solido(p,.437,1.049,1.985,2.057,-.604,-.537,'SB_CalizaDeCanto')
    for u in (.463,1.027):
        for v in (-.44,-.27,-.09):
            b.solido(p,u-.014,u+.014,1.62,1.995,v-.014,v+.014,'SB_LajaClara')
        b.solido(p,u-.025,u+.025,1.985,2.057,-.58,.01,'SB_CalizaDeCanto')
    # Las baldas altas quedan sobre el último tramo y siguen siendo visibles
    # desde la galería; la escalera y su rellano giratorio quedan despejados.
    for h in (2.70,3.12):
        b.solido(p,.17,.80,h,h+.045,.847,.91,'SB_RobleLuz')
        for i in range(12):
            l=.19+i*.047
            b.solido(p,l,l+.032,h+.046,h+.18+(i%3)*.043,.866,.893,
                     ('SB_TejaApagada','SB_Piedra','SB_Duela')[i%3])
    # Frontón doble y óculo. El tejado existe a ambos lados de la cumbrera.
    for v in [0,.98]:
        p.hull([b.q(u,y,d) for d in [v-.045,v+.03] for u,y in [(-.03,3.55),(1.035,3.55),(.54,4.25)]],'SB_LajaMedia')
    for l,r0 in [(-.06,.54),(.54,1.06)]:
        y1=4.27 if l==.54 else 3.54;y2=4.27 if r0==.54 else 3.54
        pts=[b.q(l,y1,-.06),b.q(r0,y2,-.06),b.q(r0,y2,1.07),b.q(l,y1,1.07)]
        p.hull(pts+[(x,y-.10,z) for x,y,z in pts],'SB_LajaOscura')
        b.liston(p,(l,y1,-.075),(r0,y2,-.075),.066,'SB_CalizaDeCanto')
    center=b.q(.54,3.82,-.11)
    elipsoide(p,center,(.145,.178,.061),'SB_Laton',3,0,2)
    for k in range(4):
        ang=k*math.pi/2;x,y,z=center
        tubo(p,[(x,y,z-.07),(x+.095*math.sin(ang),y+.129*math.cos(ang),z-.068)],[.011],'SB_RobleLuz',1,4)


def pozo():
    p=piece('Pozo_De_Acceso');rng=random.Random(251)
    exterior=2.16; interior=1.67; altura=3.52
    def polar(a,r,h):return (r*math.cos(a),h,r*math.sin(a))
    def sector(a,b,r0,r1,h0,h1,m):
        # Un bloque por dovela; la malla sigue el intradós real sin superficies
        # coplanares internas entre las dos mitades del mismo sillar.
        verts=[polar(ang,r,h) for h in [h0,h1] for ang,r in [(a,r0),(a,r1),(b,r1),(b,r0)]]
        p.mesh(verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    # Boca de salida orientada al camino y umbral en arco rebajado.
    salida=-math.pi/2
    for fila in range(11):
        alto=.294;h=.035+fila*alto; delta=math.radians(360/24)
        for i in range(24):
            a=(i+.5*(fila%2))*delta;b=a+delta; ang=(a+b)/2
            def abre(tramos,centro,semi):
                for vuelta in (-1,0,1):
                    l=centro-semi+vuelta*2*math.pi
                    r=centro+semi+vuelta*2*math.pi
                    tramos=[q for s0,s1 in tramos for q in ((s0,min(l,s1)),(max(r,s0),s1))
                            if q[1]-q[0]>.009]
                return tramos
            tramos=[(a+delta*.015,b-delta*.015)]
            if h<2.65:
                hueco=.78 if h<=1.42 else .78*math.sqrt(max(0,1-((h-1.42)/1.23)**2))
                tramos=abre(tramos,salida,hueco)
            if h+alto>=1.17 and h<2.80:
                ancho=.437 if h<=2.29 else .437*math.sqrt(max(0,1-((h-2.29)/.52)**2))
                tramos=abre(tramos,math.radians(92),ancho)
            # La hornacina del retorno está excavada desde dentro. La piel
            # exterior continúa detrás de ella; ninguna puerta queda suspendida
            # de la pared posterior cuando se rodea el pozo desde la calle.
            if h+alto>=1.17 and h<2.80:
                aa=max(a+delta*.015,math.radians(59));bb=min(b-delta*.015,math.radians(125))
                if bb-aa>.009:
                    sector(aa,bb,exterior-.035,exterior+.019,h,h+alto-.009,rng.choice(PIEDRAS))
            for q0,q1 in tramos:
                sector(q0,q1,interior,exterior+rng.uniform(-.018,.022),h,h+alto-.009,rng.choice(PIEDRAS))
    # Dintel del arco de salida. Cada dovela utiliza la curvatura del cilindro.
    for i in range(12):
        a=.018+math.pi*i/12;b=math.pi*(i+1)/12-.018;pts=[]
        for t in [a,b]:
            for borde in [0,1]:
                ang=salida+(.78+borde*.118)*math.cos(t);h=1.42+(1.23+borde*.18)*math.sin(t)
                for r in [interior-.025,exterior+.036]:pts.append(polar(ang,r,h))
        p.hull(pts,PIEDRAS[(i+2)%4])
    for i in range(19):
        a=i*2*math.pi/19;b=(i+1)*2*math.pi/19;sector(a+.005,b-.005,interior-.10,exterior+.13,3.20,altura,rng.choice(['SB_Piedra','SB_LajaClara','SB_CalizaDeCanto']))
    # Detrás de la boca orientada al desembarco, la escalera pública entrega
    # a este vestíbulo a 1,18 m. El extremo opuesto es la puerta de retorno.
    # La única escalera exterior y sus pretiles proceden del trazado de Unity.
    inicio=(-.20647,1.18,-.69259)
    final=polar(math.radians(92),1.97,1.18)
    dx,dz=final[0]-inicio[0],final[2]-inicio[2]
    largo=math.hypot(dx,dz)
    ex,ez=dx/largo,dz/largo
    def estancia(dist,lado,y):
        return (inicio[0]+dist*ex-lado*ez,y,inicio[2]+dist*ez+lado*ex)
    def sillar(a,b,l,r,low,high,mat):
        p.hull([estancia(q,w,y) for q in (a,b) for w in (l,r) for y in (low,high)],mat)
    ancho=.79
    sillar(-.035,largo-.08,-ancho,ancho,.94,1.105,'SB_LajaOscura')
    sillar(.15,largo-.40,-ancho+.14,ancho-.14,-.045,.94,'SB_SombraAljibe')
    for fila in range(7):
        a=max(-.035,largo*fila/7-.035);b=largo*(fila+1)/7
        limites=(-ancho,-.24,.40,ancho) if fila%2 else (-ancho,-.50,.16,ancho)
        for j,(l,r) in enumerate(zip(limites,limites[1:])):
            sillar(a+.003,b-.003,l+.002,r-.002,1.102,1.18,PIEDRAS[(fila+j)%4])
    # Las paredes interiores traban los bordes del andén hasta el sillar
    # posterior. El frente de desembarco queda abierto de borde a borde.
    for lado in (-1,1):
        for m in range(5):
            a=.38+(largo-.38)*m/5;b=.38+(largo-.38)*(m+1)/5
            for fila in range(3):
                w=.058*(fila==2)
                sillar(a+.003,b-.003,lado*.79-w,lado*.79+lado*.14+w,
                       1.18+fila*.18,1.18+(fila+1)*.18-.005,PIEDRAS[(m+fila)%4])
    # La hoja de roble mira a lo largo de la estancia. Marco y dintel poseen
    # espesor y quedan encastrados por ambas caras en la fábrica del cilindro.
    hoja=largo-.028
    for j in range(9):
        l=-.63+1.26*j/9;r=-.63+1.26*(j+1)/9
        alto=2.29+.48*math.sqrt(max(0,1-((l+r)*.5/.63)**2))
        sillar(hoja,hoja+.10,l+.003,r-.003,1.18,alto,'SB_Duela' if j%3 else 'SB_RobleLuz')
    for lado in (-1,1):
        for j in range(6):
            a=1.18+1.11*j/6
            sillar(hoja-.085,hoja+.14,lado*.67-.064,lado*.67+.064,a,a+.179,PIEDRAS[j%4])
    for j in range(13):
        aa=(j+.018)*math.pi/13;bb=(j+.982)*math.pi/13
        pts=[estancia(d,(.63+ext*.17)*math.cos(t),2.29+(.49+ext*.16)*math.sin(t))
             for d in (hoja-.085,hoja+.14) for ext in (0,1) for t in (aa,bb)]
        p.hull(pts,PIEDRAS[(j+2)%4])
    for ht in (1.48,2.09):
        sillar(hoja-.032,hoja-.004,-.61,.47,ht,ht+.046,'SB_Forja')
        for lu in (-.51,.37):
            elipsoide(p,estancia(hoja-.042,lu,ht+.022),(.020,.018,.019),'SB_Laton',j,0,1)
    aro=[estancia(hoja-.079,.36+.055*math.cos(i*math.pi/7),1.79+.083*math.sin(i*math.pi/7))
         for i in range(15)]
    tubo(p,aro,[.012],'SB_Laton',1,5)
    # La junta de la boca dibuja las dos referencias que el viajero encuentra a ambos lados.
    for lado in (-1,1):
        ang=salida+lado*.85
        at=polar(ang,exterior+.045,1.28)
        tubo(p,[at,polar(ang,exterior+.046,1.60)],[.028,.018],'SB_Laton',2,5)
        e=polar(ang-.07,exterior+.052,1.51);c=polar(ang+.07,exterior+.052,1.54)
        tubo(p,[e,polar(ang,exterior+.056,1.60),c],[.013,.018,.012],'SB_Laton',2,4)
    # Tres enredaderas en el paramento húmedo y hojas lobuladas, en escala de la mampostería.
    for j in range(7):
        a=math.radians(-194+9*j);destino=rng.uniform(.50,2.1);pts=[polar(a+.05*math.sin(k*1.41+j),exterior+.042,3.37-k*(3.37-destino)/7)for k in range(8)]
        tubo(p,pts,[.024,.021,.012],'SB_Hiedra',3,4)
        for k in range(1,len(pts)):
            x,y,z=pts[k];s=rng.choice([-.09,.085]);coords=[(x,y+.11,z-.018),(x+s*.64,y+.06,z-.077),(x+s,y-.055,z-.09),(x+s*.20,y-.082,z-.049)]
            lamina(p,coords,[(0,1,2,3)],rng.choice(['SB_Hiedra','SB_MusgoOliva','SB_MusgoSeco']),pts[k-1],.18)
    # Farol de aceite empotrado junto a la jamba, en la cara interior del muro.
    # Los barrotes y la visera dejan libre el paso hacia la hoja de retorno.
    ang=math.radians(135)
    def soporte(a,r,h):return polar(ang+a,r,h)
    def placa(a,r0,r1,h0,h1,m):
        p.hull([soporte(t,r,h) for t in (-a,a) for r in (r0,r1) for h in (h0,h1)],m)
    placa(.075,interior-.023,interior+.035,1.82,2.18,'SB_Forja')
    placa(.046,interior-.097,interior-.018,1.89,2.12,'SB_VentanaLuz')
    for a in (-.050,.050):
        tubo(p,[soporte(a,interior-.099,1.88),soporte(a,interior-.099,2.13)],[.018],'SB_Laton',1,4)
    for h in (1.87,2.12):
        placa(.062,interior-.11,interior-.008,h,h+.023,'SB_Forja')


def casa_teja():
    p=piece('Casa_De_Teja');b=Fachada(1.8379,3.28,2.2449); rng=random.Random(612)
    # Dos viviendas se distinguen por el voladizo, el pigmento de la teja y los postigos.
    for u0,u1 in [(0,.05),(.95,1)]:
        b.solido(p,u0,u1,0,1.57,.03,.97,'SB_EnlucidoSombra')
    for v in [0,.95]:b.solido(p,0,1,0,1.57,v,v+.05,'SB_EnlucidoSombra')
    b.solido(p,-.035,1.045,1.52,1.67,-.045,1.04,'SB_Roble')
    b.solido(p,-.02,1.04,1.69,2.96,-.04,1.045,'SB_Enlucido')
    alero,alto,ridge=2.97,4.55,.48
    for v in [-.038,1.04]:
        p.hull([b.q(u,y,d) for d in [v-.026,v+.025] for u,y in [(-.02,alero),(1.04,alero),(ridge,alto)]],'SB_EnlucidoSombra')
        fuera=v+(.046 if v>.5 else -.046)
        for u in [0,1]:b.liston(p,(u,alero,fuera),(ridge,alto,fuera),.072,'SB_Roble')
        b.liston(p,(ridge,alero,fuera),(ridge,alto,fuera),.065,'SB_Roble')
        b.liston(p,(.13,3.32,fuera),(.83,3.32,fuera),.055,'SB_Roble')
    for u in [0,.22,.72,1]:
        b.liston(p,(u,.07,-.03),(u,alero,-.055),.071,'SB_Roble')
    for v in [0,.19,.55,1.02]:
        b.liston(p,(1.047,.08,v),(1.047,alero,v),.069,'SB_Roble')
        b.liston(p,(1.061,1.65,v),(1.055,1.91,min(v+.14,1.04)),.056,'SB_RobleLuz')
    for h in [.16,1.62,2.92]:
        b.liston(p,(0,h,-.069),(1.05,h,-.069),.084,'SB_Roble')
        b.liston(p,(1.068,h,0),(1.068,h,1.04),.073,'SB_RobleLuz')
    b.liston(p,(.15,1.71,-.071),(.36,2.08,-.071),.045,'SB_Roble')
    b.liston(p,(.72,1.72,-.071),(.98,2.53,-.071),.063,'SB_Roble')
    # Ménsulas y capotas pequeñas proyectan sombra sobre las ventanas gemelas.
    for v in [.34,.76]:
        b.solido(p,1.05,1.061,1.86,2.52,v-.078,v+.078,'SB_VentanaPenumbra')
        for j in [-1,0,1]:b.liston(p,(1.07,1.84,v+j*.079),(1.07,2.54,v+j*.079),.024,'SB_Roble')
        for h in [1.85,2.19,2.53]:b.liston(p,(1.075,h,v-.081),(1.075,h,v+.081),.034,'SB_RobleLuz')
    for side in [.32,.57]:
        b.solido(p,side,side+.13,1.93,2.50,-.071,-.032,'SB_VentanaPenumbra')
        b.solido(p,side-.026,side+.155,2.49,2.55,-.14,-.035,'SB_RobleLuz')
    for k in range(14):
        v=(k+.5)/14
        b.solido(p,1.055,1.10,1.42,1.64,v-.012,v+.012,'SB_Duela')
    # Puerta exterior en la cara larga visible; el plano de C11 usa la casa vecina para INS.
    for j in range(6):
        v=.39+j*.043;h=1.3+.14*math.sin((j+.5)*math.pi/6)
        b.solido(p,1.001,1.018,.03,h,v+.002,v+.041,'SB_Duela' if j%2 else 'SB_Roble')
    b.solido(p,1.023,1.16,.02,.12,.345,.69,'SB_Grada')
    remate_de_vivienda(p,b,alero,True)
    cubierta(p,b,alero,alto,ridge,7)
    x,_,z=b.q(.40,0,.61)
    for j in range(7):
        for k in range(2):bloque(p,(x+(k-.5)*.205,4.0+j*.18,z),(.201,.173,.32),rng.choice(PIEDRAS),.014)
    for off in [-1,1]:bloque(p,(x+.207*off,5.20,z),(.09,.14,.45),'SB_LajaClara',.015)
    for off in [-1,1]:bloque(p,(x,5.20,z+.16*off),(.35,.14,.093),'SB_LajaClara',.015)
    # Postigo del taller en el testero oeste y ventilación del zócalo. Los
    # goznes, batientes, alféizar y vierteaguas tienen contacto con el muro.
    for u in (.23,.53):
        b.solido(p,u,u+.21,.72,1.38,-.045,-.014,'SB_Roble')
        b.solido(p,u+.018,u+.192,.75,1.345,-.065,-.043,'SB_Duela')
        for j in range(3):
            a=u+.026+.057*j
            b.solido(p,a,a+.047,.762,1.33,-.081,-.065,'SB_RobleLuz' if j%2 else 'SB_Duela')
        b.liston(p,(u+.024,.80,-.089),(u+.185,1.27,-.089),.023,'SB_Roble')
        b.solido(p,u-.03,u+.24,.65,.72,-.10,-.015,'SB_Grada')
    # Caseta abuhardillada apoyada en la vertiente derecha.
    for v in [.53,.70]:b.solido(p,.72,.93,3.32,3.83,v,v+.02,'SB_EnlucidoSombra')
    b.solido(p,.90,.93,3.33,3.86,.54,.7,'SB_VentanaPenumbra')
    for v in [.52,.71]:b.liston(p,(.939,3.32,v),(.939,3.86,v),.033,'SB_Roble')
    for v,w in [(.51,.62),(.62,.73)]:
        v_h=4.06 if v==.62 else 3.82; w_h=4.06 if w==.62 else 3.82
        pts=[b.q(.64,v_h,v),b.q(.94,v_h-.03,v),b.q(.94,w_h-.03,w),b.q(.64,w_h,w)]
        p.hull(pts+[(x,y-.045,z)for x,y,z in pts],'SB_TejaVino')


def farol_colgante():
    p=piece('Farol_Colgante');p.push(dx=.03,dy=-.17,scale=1.48)
    tubo(p,[(-.27,0,.055),(-.20,.045,.03),(-.13,.10,-.023),(-.03,.09,-.065),(.015,.035,-.072),(.0,-.012,-.06)],[.035,.031,.020],'SB_Forja',3,7)
    circ=[(.032*math.cos(k*math.pi/8),-.042+.046*math.sin(k*math.pi/8),-.066)for k in range(17)]
    tubo(p,circ,[.014],'SB_Laton',1,5)
    tubo(p,[(0,-.081,-.065),(0,-.12,-.065),(0,-.150,-.065)],[.023,.021,.036],'SB_Laton',1,7)
    def ring(y,wide):return [(x*wide,y,z*wide-.065) for x,z in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    def two(h1,w1,h2,w2,m):p.hull(ring(h1,w1)+ring(h2,w2),m)
    two(-.128,.036,-.205,.161,'SB_Laton');two(-.201,.169,-.24,.155,'SB_Forja');two(-.244,.124,-.49,.111,'SB_LuzAceite')
    for a,b0 in zip(ring(-.235,.143),ring(-.50,.123)):tubo(p,[a,b0],[.017],'SB_Forja',1,5)
    two(-.495,.134,-.525,.137,'SB_Laton');two(-.52,.128,-.581,.024,'SB_Forja')
    p.pop()


pozo();casa_fotografia()
casa_eco('Casa_Eco_A',1.5781,3.00,1.9365,1.65,2.66,.47,False)
casa_eco('Casa_Eco_B',1.6626,3.00,1.6617,1.42,2.32,.55,True)
taller();archivo();casa_teja();farol_colgante()
# Guarda en la fuente y el FBX un material transparente también para los
# visores externos. Unity sustituye únicamente esta ranura por su propio shader.
import bpy
def ajustar_velo_para_exportar(_file):
    mat=bpy.data.materials.get('SB_EcoVelo')
    if mat is None:return
    alpha=.31
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Alpha'].default_value=alpha
    rgb=tuple(bsdf.inputs['Base Color'].default_value[:3])
    bsdf.inputs['Base Color'].default_value=(*rgb,alpha)
    mat.diffuse_color=(*rgb,alpha)
    mat.surface_render_method='BLENDED'
    mat.use_backface_culling=True
bpy.app.handlers.save_pre.append(ajustar_velo_para_exportar)
try:
    termina('Memorias del Subbosque',view='sur',fondo=(.135,.11,.19))
finally:
    bpy.app.handlers.save_pre.remove(ajustar_velo_para_exportar)
