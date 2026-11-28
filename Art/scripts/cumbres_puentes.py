"""Puentes de piedra de Cumbres y una huella del taller. Origen del puente en el eje del tablero.
El perfil de cantería sigue las cotas y el eje de la clave documentados en la pintura v3.
Las compuertas, las linternas, los pendones, los pilares y sus pasamanos se colocan uno por uno en Unity.
"""
import json
import math
from pathlib import Path
import random
import sys

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
from kit_formas import MATERIALS, bloque, piece, termina

ARTE = SCRIPTS.parent / 'CumbresEco'
PALETA = {
    'CumCal': '#b7a4aa', 'CumCalClara': '#c5b4b3', 'CumCalLila': '#9b909e', 'CumSombrero': '#b29d99',
    'CumJunta': '#6d6571', 'CumLiquen': '#889353', 'CumJuntaFria': '#555767', 'CumArcoHumedo': '#787785',
    'CumLajaRosa': '#b99990', 'CumDovelaRosa': '#c3a597', 'CumDovelaMiel': '#ceb29a',
    'CumVertiente': '#8c8591', 'CumBajoBoveda': '#6b707d', 'CumCalEnSombra': '#9e959e',
    'CumCofiaHumeda': '#978897', 'CumDovelaAlSol': '#cfafa3', 'CumLiquenSeco': '#a49d56', 'CumMusgoOscuro': '#717747', 'CumCantoAdoquin': '#b69b92'
}
MATERIALS.update({m:tuple(int(c[i:i+2],16)/255 for i in (1,3,5)) for m,c in PALETA.items()})
CAL = ('CumCal','CumCalLila','CumSombrero','CumLajaRosa','CumCalEnSombra')
DOVELAS = ('CumDovelaAlSol','CumLajaRosa','CumDovelaRosa','CumSombrero','CumCalClara')


def paleta(nombre, modelos):
    archivo = ARTE / 'referencia' / 'paletas' / (nombre+'.json')
    archivo.parent.mkdir(parents=True,exist_ok=True)
    archivos={k:PALETA[k] for k in sorted({m for p in modelos for m in p.mats})}
    archivo.write_text(json.dumps(archivos,indent=2)+'\n')


def perfil(p, contorno, delante, detras, mat):
    """Sección simple en XY con ambos testeros y cada cara del retorno."""
    xy=[]
    for pt in contorno:
        if not xy or math.dist(pt,xy[-1])>1e-5:xy.append(pt)
    if len(xy)>1 and math.dist(xy[0],xy[-1])<1e-5:xy.pop()
    if len(xy)<3:return
    n=len(xy)
    p.mesh([(x,y,z) for z in (delante,detras) for x,y in xy],
           [list(range(n)),list(range(n,n*2))[::-1]]+[[i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n)],mat)


def careo(p,cadena,signo,prof,mat):
    """Sillar aparejado al macizo continuo; sólo se cortan su cara vista y su canto superior."""
    pts=[]
    for a in cadena:
        if len(pts)>1:
            u,v=pts[-2:]
            if abs((v[0]-u[0])*(a[1]-v[1])-(v[1]-u[1])*(a[0]-v[0]))<1e-6:pts.pop()
        if not pts or math.dist(pts[-1],a)>1e-6:pts.append(a)
    if len(pts)<3:return
    xy=[(x,y,signo*prof) for x,y in pts]
    n=len(xy);h,l=pts[-2:]
    xy.extend([(x,y+.006,signo*(prof-.035)) for x,y in (h,l)])
    # U de kit_base invierte el sentido entre los sistemas Unity y Blender.
    f=list(range(n)) if signo<0 else list(range(n-1,-1,-1))
    sup=[n-2,n,n+1,n-1] if signo>0 else [n-1,n+1,n,n-2]
    p.mesh(xy,[f,sup],mat,recalc=False)


def losa(p, x0,x1,y0,y1,z0,z1, mat, bisel=.026):
    """Piedra de junta oscura y testa cortada. El tablero se recorre también de este a oeste."""
    ch=min(bisel,(x1-x0)*.18,(z1-z0)*.18)
    base=[(x0+ch,z0),(x1-ch,z0),(x1,z0+ch),(x1,z1-ch),
          (x1-ch,z1),(x0+ch,z1),(x0,z1-ch),(x0,z0+ch)]
    p.mesh([(x,y,z) for y in [y0,y1] for x,z in base],
        [list(range(8)),list(range(15,7,-1))]+[[i,(i+1)%8,(i+1)%8+8,i+8] for i in range(8)],mat)


def puente(ficha, semilla):
    p=piece(ficha['id'])
    rng=random.Random(semilla)
    ancho,alto,fondo=[ficha['tamano'][k] for k in 'xyz']
    centro=ficha['vano']['centroLocalX']
    radio=ficha['vano']['anchoVano']/2
    clave=ficha['vano']['claveLocalY']; arranque=clave-radio
    pie=-alto; izq=-ancho/2; der=ancho/2; z=fondo/2
    anillo=.408 if ficha['id'].endswith('Bajo') else .458
    ext=radio+anillo
    lados=13 if ficha['id'].endswith('Bajo') else 15

    def polar(r,theta):
        y=arranque+r*math.sin(theta)
        # Sobre la clave baja apenas quedan 37 cm hasta el paso. Las dos dovelas altas son de extradós
        # rebajado para que la coronación no atraviese las losas transitables.
        return (centro+r*math.cos(theta),min(-.141,y) if r>radio+.03 else y)
    # Dos estribos apoyados en la roca y una bóveda de cañón abierta de extremo a extremo.
    # Los lados, el intradós, la clave y las juntas de los dovelajes tienen caras propias.
    contorno=[(izq,-.15),(der,-.15),(der,pie),(centro+radio,pie),(centro+radio,arranque)]
    contorno += [polar(radio,math.pi*i/(2*lados)) for i in range(1,2*lados+1)]
    contorno += [(centro-radio,pie),(izq,pie)]
    perfil(p,contorno,-z+.085,z-.085,'CumJuntaFria')
    for j in range(lados):
        t=math.pi*j/lados; t1=math.pi*(j+1)/lados
        for cara in (-1,1):
            a=t+.007; b=t1-.007; centro_arco=(a+b)/2
            cuña=[polar(radio+.012,a),polar(radio+.011,centro_arco),polar(radio+.012,b),
                  polar(ext+.006,b),polar(ext+(.060 if j==lados//2 else .005),centro_arco),polar(ext+.006,a)]
            perfil(p,cuña,cara*(z-.10),cara*(z-rng.uniform(.006,.022)),
                   DOVELAS[(j*3+semilla+(1 if cara>0 else 0))%len(DOVELAS)])
        # Intradós de piedra con juntas laterales: franjas que llegan a las claves de ambas fachadas.
        for hilada in range(3):
            za=-z+.085+hilada*(fondo-.17)/3
            zb=za+(fondo-.17)/3-.014
            a,b=t+.004,t1-.004
            puntos=[(*polar(radio-.004,a),za),(*polar(radio-.004,b),za),
                    (*polar(radio-.004,b),zb),(*polar(radio-.004,a),zb)]
            # Superficie orientada hacia el río; el macizo conserva el volumen independientemente.
            p.mesh(puntos,[[0,1,2,3]],('CumBajoBoveda','CumArcoHumedo','CumVertiente')[(j+hilada)%3],double=True)

    # Los sillares de frente recortan su lecho contra la rosca. Los de abajo tienen la marca del agua.
    def linea(x):
        dx=abs(x-centro)
        return arranque+math.sqrt(max(0,ext*ext-dx*dx)) if dx<ext else pie
    for signo in (-1,1):
        fila=0; suelo=pie
        while suelo<-.19:
            top=min(-.19,suelo+rng.uniform(.41,.55))
            x=izq
            while x<der-.002:
                siguiente=min(der,x+rng.uniform(.67,1.15)*(0.62 if x==izq and fila%2 else 1))
                x1=x+.011; x2=siguiente-.011
                # Parte admisible del sillar a cada lado de la rosca, también al cambiar de contrahuella.
                dx=math.sqrt(max(0,ext**2-(max(top-arranque,0))**2)) if top<arranque+ext else 0
                rangos=[(x1,min(x2,centro-dx)),(max(x1,centro+dx),x2)] if dx>0 else [(x1,x2)]
                for l,h in rangos:
                    if h-l<.045:continue
                    muestras=[l,(l+h)/2,h]
                    for extremo in (centro-ext,centro+ext):
                        if l+.006<extremo<h-.006: muestras.extend((extremo-.003,extremo+.003))
                    cadena=[(v,min(top-.012,max(suelo+.014,linea(v)+.016))) for v in sorted(muestras)]
                    tono=rng.choice(CAL) if suelo>pie+.76 else rng.choice(('CumArcoHumedo','CumCalEnSombra','CumVertiente'))
                    careo(p,cadena+[(h,top-.006),(l,top-.006)],signo,z-.035+rng.uniform(-.009,.008),tono)
                x=siguiente
            suelo=top;fila+=1
        # Impostas de remate y las pilastras que continúan el dovelaje debajo del arranque.
        for lado in (-1,1):
            cx=centro+lado*(radio+anillo/2)
            n=max(1,round((arranque-pie)/.39))
            for j in range(n):
                low=pie+(arranque-pie)*j/n;high=pie+(arranque-pie)*(j+1)/n
                perfil(p,[(cx-anillo/2,low+.01),(cx+anillo/2,low+.01),
                          (cx+anillo/2,high-.01),(cx-anillo/2,high-.01)], signo*(z-.09),signo*(z-.012),
                       DOVELAS[(j+2*lado)%len(DOVELAS)])
        # Plinto trabado sobre la imposta: en la pintura el anillo sube desde una hilada de tizones y
        # la cabeza de algunos de esos tizones recoge la luz de poniente al mirar desde el cauce.
        for lado in (-1,1):
            x=centro+lado*(radio+anillo/2)
            perfil(p,[(x-anillo*.61,arranque-.075),(x+anillo*.61,arranque-.075),
                      (x+anillo*.55,arranque+.022),(x-anillo*.55,arranque+.022)],
                   signo*(z-.045),signo*z,'CumCofiaHumeda')
        # Pequeña cornisa biselada y lista de sombra bajo los cantos del tablero.
        n=int(ancho/1.13)+1
        for j in range(n):
            x0=izq+j*ancho/n+.010;x1=izq+(j+1)*ancho/n-.010
            puntos=[(x0,-.22),(x1,-.22),(x1,-.148),(x0,-.148)]
            careo(p,puntos,signo,z-.006,'CumSombrero' if j%4 else 'CumCalClara')
    # Camino de losas alargadas a matajunta. La rosca y el tablero no llevan una baranda fundida.
    p.box(izq,der,-.19,-.069,-z+.018,z-.018,'CumJunta')
    for f in range(3):
        x=izq;za=-z+f*fondo/3;zb=za+fondo/3
        while x<der-.002:
            xp=min(der,x+rng.uniform(.82,1.26)*(.52 if x==izq and f%2 else 1))
            if xp-x>.045:
                losa(p,x+.006,xp-.006,-.145,0,za+.009,zb-.009,
                    rng.choice(('CumDovelaRosa','CumCal','CumSombrero','CumLajaRosa')), .024)
            x=xp
    # Lenguas localizadas de líquen en las juntas, nunca una capa uniforme sobre el vano.
    for signo in (-1,1):
        for mx in (izq+ancho*.15,centro+ext*.85,der-ancho*.10):
            for j in range(6):
                x=mx+rng.uniform(-.26,.26);y=-.19-rng.uniform(.02,.32);f=rng.uniform(.045,.10)
                if y<linea(x):continue
                puntos=[(x,y,signo*(z-.014)),(x+f,y+.018,signo*(z-.006)),
                        (x+f*.28,y-f*.60,signo*z),(x-.036,y-.035,signo*(z-.002))]
                p.mesh(puntos,[[0,1,2,3]],rng.choice(('CumLiquen','CumLiquenSeco','CumMusgoOscuro')),double=True)
    # Hiedra de hoja redonda y mechones de raíz que siguen la junta de cada estribo.
    for signo in (-1,1):
        for extremo in (-1,1):
            for rama in range(3):
                x0=centro+extremo*(ext+.22+rama*.28); y0=-.22-rng.uniform(.04,.23)
                coords=[]
                for t in range(rng.randint(5,8)):
                    x=x0+math.sin(t*.61+rama)*.16+extremo*t*.027; y=y0-t*.143
                    if linea(x)>y or x<izq+.15 or x>der-.15:continue
                    coords.append((x,y))
                    ancho=rng.uniform(.062,.104);desv=(-1)**t
                    hoj=[(x,y),(x+ancho*desv,y+.007),(x+ancho*1.4*desv,y-.034),
                         (x+ancho*desv,y-.093),(x+.004,y-.064)]
                    verts=[(xx,yy,signo*(z+.010)) for xx,yy in hoj]
                    orden=[0,1,2,3,4]
                    if desv==signo:orden.reverse()
                    # Una cuña plegada desde la cara exterior; el dorso ya lo ocupa la piedra.
                    p.mesh(verts,[orden],rng.choice(('CumLiquen','CumLiquenSeco','CumMusgoOscuro')))
                if len(coords)>1:
                    for a,b in zip(coords,coords[1:]):
                        xx,yy=a;xxx,yyy=b
                        p.mesh([(xx-.010,yy,signo*z),(xx+.010,yy,signo*z),(xxx+.012,yyy,signo*z),(xxx-.010,yyy,signo*z)],
                               [[0,1,2,3]],'CumMusgoOscuro',double=True)
    return p


def huella(ficha):
    p=piece(ficha['id'])
    w,h,d=(ficha['tamano'][k] for k in 'xyz')
    p.box(-w/2+.018,w/2-.018,0,h-.042,-d/2+.023,d/2-.015,'CumJunta')
    cortes=(-w/2,-.42,.28,w/2)
    for i,(a,b) in enumerate(zip(cortes,cortes[1:])):
        losa(p,a+.005,b-.005,.007,h,-d/2+.004,d/2-.004,DOVELAS[(i*2+1)%len(DOVELAS)],.027)
        # Nariz pulida. La junta inclinada se lee desde el pie y en las caras laterales.
        perfil(p,[(a+.023,h-.027),(b-.023,h-.027),(b-.016,h-.006),(a+.021,h-.006)],-d/2,-d/2+.016,'CumCantoAdoquin')
    # Vetas cortas y desportillado en el canto de los dos bloques externos.
    for x,z in ((-.82,-.16),(.76,.12),(-.34,-.16)):
        p.mesh([(x,h+.0007,z),(x+.105,h+.0007,z+.013),(x+.16,h+.0007,z+.011),(x+.061,h+.0007,z+.004)],
               [[0,1,2,3]],'CumCantoAdoquin',double=True)
    return p


if __name__=='__main__':
    fichas={p['id']:p for p in json.loads((ARTE/'plano-datos.json').read_text())['piezas']}
    modelos=[puente(fichas['Puente_Bajo'],21),puente(fichas['Puente_Alto'],54),huella(fichas['Escalera_Al_Taller'])]
    paleta('Cumbres_Puentes',modelos)
    termina(collection_name='Cumbres · Puentes de la quebrada',fondo=(.32,.35,.40))
