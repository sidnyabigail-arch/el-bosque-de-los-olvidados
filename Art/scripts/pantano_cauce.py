"""Umbral natural del recodo sudeste. El agua del mapa pasa por el origen local.

blender -b -P pantano_cauce.py -- cauce.blend Pantano_Cauce.fbx
blender -b cauce.blend -P pantano_cauce.py -- vistas --vistas
"""
import math
import random
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

NOMBRE='Umbral_De_Cauce'
SITIO=(1424,863,-.34,0)
RECORTE=(232,97,1296,812)
# kit_formas prepara una escena vacía solamente al generar la malla.
if __name__!='__main__' or '--vistas' not in sys.argv:
    from kit_formas import MATERIALS, brizna, lamina, piece, termina
    from pantano_ribera import Ancla, srgb_lin, v

    ANCLA=Ancla(*SITIO[:3])

    PALETA={
        'PenaSol':(122,111,139),'PenaLateral':(91,85,107),'PenaGrieta':(66,60,78),
        'PizarraMalva':(107,100,122),'PiedraMusgo':(102,111,92),
        'SedaMusgo':(107,111,56),'SedaLuz':(143,138,67),
        'AguaPantano':(51,103,112),'EspumaVelada':(99,147,151),
        'EspumaPantano':(177,194,191),
    }
    MATERIALS.update({mat:tuple(srgb_lin(x)/.57 for x in rgb) for mat,rgb in PALETA.items()})


def cara(p,pts,mat,interior=None):
    # La cara mira al caudal o a la piel de la roca. Evita caras enfrentadas
    # en la misma posición, especialmente en las pequeñas manchas de espuma.
    centro=sum(pts,v(0,0,0))/len(pts)
    origen=interior if interior is not None else centro-v(0,1,0)
    lamina(p,[tuple(x) for x in pts],[list(range(len(pts)))],mat,tuple(origen),normal_up=.09)

def losa(p,x,y,alto,rx,rz,angulo,semilla,verde=False):
    """Corte de pizarra estratificada, con la cara larga siguiendo el cauce."""
    rng=random.Random(semilla)
    q=ANCLA.punto(x,y,alto)
    u=v(math.cos(angulo),0,math.sin(angulo))
    n=v(-math.sin(angulo),0,math.cos(angulo))
    def punto(a,b,h):
        return q+u*(rx*a)+n*(rz*b)+v(0,h,0)
    patron=[(-.97,-.54),(-.73,-.98),(-.14,-.80),(.50,-.91),(.97,-.30),
            (.89,.39),(.46,.79),(-.01,.96),(-.59,.76),(-.93,.23)]
    corona=[]; cuello=[]; pie=[]
    for i,(a,b) in enumerate(patron):
        a+=rng.uniform(-.07,.07);b+=rng.uniform(-.06,.06)
        corona.append(punto(.86*a,.78*b,b*.035*rng.uniform(.77,1.21)-abs(a)*.022))
        cuello.append(punto(a,b,-alto*rng.uniform(.42,.73)))
        pie.append(punto(a*1.02,b*1.05,-alto-.075))
    apex=q+v(0,.008,0)
    interior=q-v(0,alto*.63,0)
    for i,top in enumerate(corona):
        j=(i+1)%len(corona)
        mat='PenaLateral' if i not in (1,3,7) else 'PizarraMalva'
        cara(p,[pie[i],pie[j],cuello[j],cuello[i]],'PenaGrieta' if i%3 else mat,interior)
        cara(p,[cuello[i],cuello[j],corona[j],top],mat,interior)
        cara(p,[top,corona[j],apex], 'PenaSol' if i%4 else 'PizarraMalva')
        if i in (1,3,4,6):
            at=top.lerp(corona[j],.26); base=cuello[i].lerp(cuello[j],.41)
            af=at.lerp(base,.39)+u*.014
            cara(p,[at,at+u*.009,af+u*.004,base,af-u*.003],'PenaGrieta')
    if verde:
        for k in range(9):
            a=rng.uniform(-.72,.64);b=rng.uniform(-.23,.74)
            centro=punto(a,b,.013-.009*abs(a))
            radial=rng.uniform(.04,.12)
            pts=[]
            for i in range(8):
                t=math.tau*i/8
                rr=radial*rng.uniform(.65,1.24)
                pts.append(centro+u*rr*math.cos(t)+n*rr*.57*math.sin(t))
            cara(p,pts,'SedaLuz' if k%4==0 else 'SedaMusgo')
            if k%3==1:
                for j in range(3):
                    t=j*2.4+1.7
                    brizna(p,tuple(centro),(math.cos(t),0,math.sin(t)),rng.uniform(.037,.070),
                           .009,'SedaLuz' if j==1 else 'SedaMusgo',tuple(centro-v(0,.09,0)),arco=.65)

def tramo(x):
    """Dos cotas reales en el labio. Los números de imagen son del borde superior y del pie."""
    if x<1389:
        t=(x-1322)/67
        return 856.3-9.5*t+.85*math.sin(2*math.pi*t), 868.8-6.2*t, .079+.018*t
    t=(x-1389)/104
    return 845.6-9.7*t+1.4*math.sin(2*math.pi*t), 863.8-5.8*t+1.3*math.sin(4.7*t), .126+.069*t

def seccion(x):
    up,toe,h=tramo(x)
    cresta=ANCLA.punto(x,up,h)
    pie=ANCLA.punto(x+1.3,toe,.009)
    # La lámina toma agua desde el plano del río, corona la roca y toca el nivel inferior.
    return [cresta+v(.018,-h-.009,.32),cresta+v(.006,-h*.40,.19),
            cresta+v(-.006,-.009,.064),cresta,
            cresta.lerp(pie,.30)+v(0,.020,-.020),cresta.lerp(pie,.71)+v(0,.004,-.016),
            pie,pie+v(.009,-.005,-.072)]

def lomo(p,x0,x1):
    n=max(4,int((x1-x0)/3))
    cortes=[seccion(x0+(x1-x0)*j/n) for j in range(n+1)]
    # Sin una cuerda blanca continua: el verde del caudal asoma entre las lenguas de espuma.
    for i,(a,b) in enumerate(zip(cortes,cortes[1:])):
        for k in range(len(a)-1):
            cara(p,[a[k],b[k],b[k+1],a[k+1]],'AguaPantano',a[k]-v(0,.17,-.21 if 2<k<6 else 0))
        # Esquisto oscuro detrás de la cortina, visible en los cortes pequeños.
        aa=a[3]+v(0,-.020,.024);ba=b[3]+v(0,-.021,.024)
        cara(p,[aa,ba,b[6]+v(0,-.035,.028),a[6]+v(0,-.036,.028)],'PenaLateral',aa+v(0,-.04,.14))

def lengua(p,x,ancho,desde,hasta,mat,semilla):
    """Pincel irregular pegado a la película de agua, que cambia de ancho en cada pliegue."""
    rng=random.Random(semilla)
    vert=[]
    for k in range(desde,hasta+1):
        t=(k-desde)/(hasta-desde)
        w=ancho*max(.10,math.sin(t*math.pi)**.38)*rng.uniform(.71,1.27)
        m=x+math.sin(t*math.pi*1.4)*rng.uniform(.23,1.35)
        for lado in (-1,1):
            q=seccion(m+lado*w)[k]
            # En las secciones verticales, la separación va hacia aguas abajo.
            capa=.010 if mat=='EspumaPantano' else .0045
            q+=v(0,capa if k<=3 or k>=6 else capa*.59, -capa*1.2 if k>=3 else .0004)
            vert.append(tuple(q))
    caras=[[j*2,2*j+1,2*j+3,2*j+2] for j in range(hasta-desde)]
    luz=tuple(seccion(x)[5]-v(.01,.17,-.11))
    lamina(p,vert,caras,mat,luz,normal_up=.82)

def pincel(p,a,b,ancho,mat,ondulacion=.013):
    delta=b-a
    if delta.length<.001: return
    side=v(-delta.z,0,delta.x).normalized()
    pts=[]
    for t,ww in ((0,.12),(.29,.78),(.61,1.),(.85,.64),(1,.08)):
        c=a.lerp(b,t)+side*(math.sin(t*math.pi)*ondulacion)
        pts.append((c+side*ancho*ww,c-side*ancho*ww))
    for i in range(len(pts)-1):
        cara(p,[pts[i][0],pts[i][1],pts[i+1][1],pts[i+1][0]],mat)

def retorno(p,rng):
    # Las rayas de espuma se agrupan en la base; después se abren y disminuyen.
    for x in (1331,1349,1368,1384,1397,1412,1427,1446,1461,1480,1488):
        at=seccion(x)[6]+v(0,.002,-.032)
        for rep in range(2):
            end=at+v(rng.uniform(.064,.153),0,rng.uniform(-.016,.014))
            pincel(p,at,end,rng.uniform(.014,.029),'EspumaPantano',ondulacion=.008)
            at=end+v(.005,.001,rng.uniform(-.022,.015))
    for centro in (1355,1380,1407,1429,1458,1483):
        for j in range(rng.randint(11,20)):
            x=centro+rng.uniform(-10,10)
            at=seccion(x)[6]+v(.0,rng.uniform(-.001,.004),-rng.uniform(.007,.135))
            largo=rng.uniform(.014,.106)*(1-.28*(j%2))
            pincel(p,at,at+v(largo,.0,rng.uniform(-.019,.015)),rng.uniform(.004,.013),
                   'EspumaPantano' if j%4 else 'EspumaVelada',ondulacion=rng.uniform(.002,.008))
    # Corriente de retorno alrededor de la piedra que aflora delante del brazo oriental.
    arco=[(1436,880),(1439,885),(1448,889),(1462,891),(1478,890),(1492,887),(1506,882),(1505,879)]
    for anillo,offset in enumerate((.0,3.1,6.4)):
        for i,((xa,ya),(xb,yb)) in enumerate(zip(arco,arco[1:])):
            if anillo and (i+anillo)%3==1: continue
            a=ANCLA.punto(xa-anillo*.48,ya+offset,.011+anillo*.001)
            b=ANCLA.punto(xb-anillo*.48,yb+offset,.011+anillo*.001)
            for j in range(3):
                t=j/3+rng.uniform(.005,.043)
                fin=min(1.,t+rng.uniform(.19,.34))
                pincel(p,a.lerp(b,t),a.lerp(b,fin),rng.uniform(.006,.014)/(1+anillo*.27),
                       'EspumaPantano' if anillo==0 and i%3!=0 else 'EspumaVelada',ondulacion=.003)
    for k in range(28):
        x=rng.uniform(1352,1473); y=rng.uniform(871,890)
        at=ANCLA.punto(x,y,rng.uniform(.0075,.010))
        pincel(p,at,at+v(rng.uniform(.025,.12),0,rng.uniform(-.015,.014)),
               rng.uniform(.0024,.008),'EspumaVelada' if k%4 else 'EspumaPantano',ondulacion=.005)

def cauce():
    p=piece(NOMBRE);rng=random.Random(82)
    # El escalón bajo pasa bajo la punta de la tarima. La tierra verde nace solo en los hombros.
    for datos in [(1316,864,.146,.16,.095,.26,16,True),(1333,861,.083,.15,.103,-.21,71,False),
                  (1360,855,.048,.20,.062,.29,53,False),(1383,855,.068,.10,.069,.47,19,False),
                  (1491,847,.211,.125,.114,-.47,35,True),(1505,852,.226,.177,.125,-.26,83,True),
                  (1515,861,.114,.116,.119,-.32,78,False),(1465,867,.139,.187,.141,.23,29,False),
                  (1450,883,.036,.063,.039,-.28,88,False)]:
        losa(p,*datos)
    lomo(p,1321,1387)
    lomo(p,1388,1492)
    # Caídas separadas por franjas de agua verde sin espuma. Los paños y sus
    # reflejos tienen anchos y nacimientos diferentes, tal como en la pintura.
    for x,w0,w1,start,fin in ((1338,3,.7,4,7),(1351,5,1.6,5,7),(1365,2,1.3,5,7),
            (1376,3,1.6,3,7),(1383,2.6,.7,4,6),(1393,5.0,2.0,3,7),
            (1405,1.9,.8,4,7),(1417,4.7,2.9,3,7),(1423,3.2,2.1,4,7),
            (1439,5.1,3.1,4,7),(1453,2,1.5,5,7),(1462,4.5,1.7,4,7),
            (1473,2.6,1.1,5,7),(1488,3.8,2.8,3,7)):
        lengua(p,x,w0,max(1,start-2),fin,'EspumaVelada',x)
        lengua(p,x+.40,w1,start,fin,'EspumaPantano',x+33)
    retorno(p,rng)

if __name__=='__main__':
    if '--vistas' in sys.argv:
        import pantano_ribera_vistas as vistas
        vistas.SITIOS=[(NOMBRE,*SITIO,RECORTE)]
        vistas.capturar()
    else:
        cauce()
        termina(collection_name='Umbral del recodo',fondo=(.08,.17,.19))
