"""Casa del relojero, C07.03. Blender en segundo plano con -- RUTA_SALIDA.

La carpintería se monta en el origen de la estancia. La escala y las huellas
son las de SandboxBuilder.SumergidaViaje. El reloj y los papeles van en sus
propios pivotes para que el selector siga actuando sobre el registro elegido.
"""
from pathlib import Path
from math import cos, sin, pi, tau, atan2, hypot
import sys

aqui = Path(__file__).resolve().parent
sys.path[:0] = [str(aqui), str(aqui.parents[1] / 'scripts')]
from sumergida_base import MATERIALS, bloque, piece, export
from taller_esfera import _aro, _rueda, _placa
import taller_esfera
import taller_vestigios

MATERIALS.update({
    "OroPulido": (.92,.61,.24), "EsmalteAzul": (.035,.23,.265),
    "Tinta": (.024,.025,.045), "Cobre": (.60,.251,.125),
    "YesoLaguna": (.206,.34,.345), "YesoClaro": (.57,.52,.38),
    "CristalMarino": (.22,.57,.68), "CristalCielo": (.58,.79,.83),
    "Tejido": (.19,.08,.095), "PapelMiel": (.86,.61,.31), "Salvia": (.16,.35,.19)
})
N='MaderaAldeaOscura'
M='MaderaAldea'
V='MaderaAldeaClara'
B='LatonAldea'
G='OroPulido'
C='Cobre'
F='HierroAldea'
I='Tinta'
P='LonaCrema'
T='Tejido'
E='EsmalteAzul'
D='VentanaOscura'
R='LonaRoja'
L='LuzFarolAldea'


def caja(p,x,y,z,w,h,d,m,b=.01):
    if b:
        bloque(p,(x,y,z),(w,h,d),m,bisel=b)
    else:
        p.box(x-w/2,x+w/2,y-h/2,y+h/2,z-d/2,z+d/2,m)


def hilo(p, puntos, radio, mat, n=7):
    p.sweep(puntos,[radio]*len(puntos),mat,segments=n)


def disco(p,x,y,z,r,mat,depth=.018,seg=20):
    p.frustum((x,y,z),(0,0,-1),r,r,depth,seg,mat)


def aro(p,x,y,z,r,w,h,mat,n=28):
    _aro(p,x,y,[(r-w,z+h),(r,z+h),(r,z-h),(r-w,z-h)],mat,n)


def rombo(p,x,y,z,w,h,m):
    _placa(p,[(x-w,y),(x,y+h),(x+w,y),(x,y-h)],z-.003,z+.004,m)


def libreria(p,x,y,z,cantidad,escala=1):
    p.push(x,y,z,scale=escala)
    for j in range(cantidad):
        ancho=.061+.017*(j%3)
        altura=.219+sin(j*4)*.045
        c=j*.083
        color=(T,D,E,'PapelMiel',R,N)[j%6]
        caja(p,c,altura/2,0,ancho,altura,.154,color,.005)
        caja(p,c,altura,0,ancho*.77,.004,.13,P,0)
        for parte in (.24,.81):
            caja(p,c,altura*parte,-.079,ancho*.82,.012,.004,B,0)
    p.pop()


def farol(p,x,y,z,s):
    # Depósito abombado y asa separada de la chimenea. Aro de eclipse alrededor del vidrio.
    p.push(x,y,z,scale=s)
    p.lathe([(.102,0),(.106,.025),(.090,.044),(.069,.054),(.071,.073),(.09,.087)],C,segments=14)
    p.lathe([(.085,.086),(.11,.154),(.098,.247),(.067,.282)],L,segments=14)
    p.lathe([(.085,.279),(.105,.292),(.098,.312),(.055,.35),(.04,.378)],B,segments=14)
    p.lathe([(.04,.378),(.051,.393),(.022,.399)],F,segments=12)
    for side in (-1,1):
        hilo(p,[(side*.069,.06,0),(side*.124,.14,0),(side*.114,.264,0),(side*.07,.323,0)],.013,F)
    aro(p,0,.43,0,.052,.011,.009,B,14)
    p.pop()


def jardinera(p,x,y,z):
    p.push(x,y,z)
    p.lathe([(.075,0),(.099,.118),(.108,.12),(.108,.144),(.084,.149)],R,segments=12)
    for j in range(9):
        a=j*tau/9
        reach=.092+.117*(j%3)/2
        u,v=cos(a)*reach,sin(a)*reach
        h=.20+.09*(j%2)
        hilo(p,[(0,.122,0),(u*.36,h,v*.36),(u,h-.014,v)],.006,'Salvia',5)
        for n in range(3):
            q=.46+.22*n
            xx=u*q
            zz=v*q
            b=a+(-.9 if n%2 else .59)
            length=.09 if n<2 else .118
            dx,dz=cos(b)*length,sin(b)*length
            p.mesh([(xx,h,zz),(xx+dx*.36-dz*.28,h+.038,zz+dz*.36+dx*.28),
                    (xx+dx*.47,h+.048,zz+dz*.47),(xx+dx*.36+dz*.28,h+.038,zz+dz*.36-dx*.28),
                    (xx+dx,h-.03,zz+dz)],[(0,1,2),(2,1,4),(2,3,0),(4,3,2)],
                   ('Salvia','HiedraAldeaClara','HiedraAldea')[(j+n)%3],double=True)
    p.pop()


def marco(p,x,y,z,radio):
    # Ojo de buey estratificado: la montaña y el lago se recortan en el cristal.
    p.push(x,y,z,scale=radio)
    disco(p,0,0,0,1.13,N,.076,32)
    disco(p,0,0,-.08,.99,'CristalCielo',.018,36)
    perfil=[(-.99,.02),(-.76,.14),(-.46,.36),(-.12,.04),(.10,.19),
            (.25,.13),(.39,.29),(.64,.43),(.99,.05)]
    lago=perfil+[(cos(-i*pi/18),sin(-i*pi/18))for i in range(19)]
    _placa(p,lago,-.110,-.104,'CristalMarino')
    for i,(u,v,w) in enumerate([(-.42,-.23,.5),(.30,-.33,.63),(-.13,-.5,.76),(.16,-.68,.41)]):
        caja(p,u,v,-.118,w,.019,.012,'CristalCielo',0)
    aro(p,0,0,-.103,1.104,.091,.042,B)
    aro(p,0,0,-.128,1.022,.055,.034,N)
    for a in (.25*pi,.75*pi):
        u,v=cos(a)*.996,sin(a)*.996
        hilo(p,[(-u,-v,-.139),(u,v,-.139)],.034,N)
    for i in range(8):
        a=i*tau/8
        disco(p,1.063*cos(a),1.063*sin(a),-.157,.035,G,.016,8)
    p.pop()


def pared(p,w,altura,postes):
    # Un paño continuo de yeso evita las fugas de cielo entre listones.
    caja(p,0,altura/2,0,w,altura,.10,'YesoLaguna',0)
    caja(p,0,.531,-.052,w,1.056,.012,N,0)
    n=round(w/.237)
    for j in range(n):
        x=(j+.5)*w/n-w*.5
        caja(p,x,.535,-.079,w/n-.006,1.07,.043,(M,N,M,V,N)[j%5],.007)
    for y,h,d,m in [(.085,.17,.137,N),(.174,.025,.141,V),(1.045,.1,.137,N),
                    (1.113,.045,.16,V),(altura-.158,.25,.14,N),(altura-.308,.045,.155,M)]:
        caja(p,0,y,-.087,w,h,d,m)
    for x in postes:
        caja(p,x,altura/2,-.109,.14,altura,.168,N)
        caja(p,x,altura-.39,-.12,.226,.092,.20,M)
        caja(p,x,1.101,-.13,.17,.069,.189,B,.006)


def arquitectura():
    p=piece('TallerDelLago')
    p.push(0,0,1.96)
    pared(p,4.99,2.87,[-2.31,-.67,.75,2.31])
    p.pop()
    for signo in [-1,1]:
        p.push(2.465*signo,0,0,yaw=90*signo)
        pared(p,4,2.87,[-1.85,1.83])
        if signo>0:
            marco(p,-.71,1.71,-.07,.376)
            caja(p,-.79,1.215,-.19,1.06,.065,.27,M)
            jardinera(p,-1.11,1.249,-.20)
            caja(p,.55,1.16,-.116,1.04,2.29,.13,N)
            for k in range(5):
                caja(p,.55+(k-2)*.178,1.097,-.189,.17,2.14,.049,M)
            for i in [-1,1]:
                caja(p,.55,.98+i*.76,-.23,.942,.073,.033,F)
            disco(p,.224,.76,-.25,.067,B,.05,12)
        else:
            marco(p,.10,1.67,-.07,.47)
            caja(p,.18,1.09,-.179,1.26,.074,.25,V)
            libreria(p,-.27,1.129,-.17,5)
            farol(p,.51,1.129,-.18,.84)
        p.pop()
    # Umbral bajo con jambas laterales; la cámara queda por dentro del muro.
    p.push(0,0,-2.035,yaw=180)
    pared(p,5,2.87,[-2.35,-.73,.83,2.35])
    for i in range(6):
        caja(p,1.44+(i-2.5)*.177,1.036,-.171,.171,2.08,.08,M)
    for h in (.26,1.62):
        caja(p,1.44,h,-.232,1.12,.082,.04,F)
    disco(p,1.075,.76,-.242,.064,G,.05,12)
    p.pop()

    # Entablado continuo, tapajuntas del rellano, cuatro peldaños y bocel.
    for altura,z,ancho,fondo,n in [(0,0,5,4,15),(.63,1.23,4.7,1.3,6)]:
        caja(p,0,altura-.054,z,ancho,.081,fondo,D,0)
        for j in range(n):
            centro=z-fondo/2+(j+.5)*fondo/n
            junta=(-1.10,.24,1.61,-.62,.915)[j%5]
            for a,b in [(-ancho/2,junta),(junta,ancho/2)]:
                caja(p,(a+b)/2,altura-.016,centro,b-a-.004,.033,fondo/n-.003,(M,V,M,M,N)[(j+(a==junta))%5],.006)
    caja(p,.635,.279,.617,3.432,.574,.099,N)
    for j in range(9):
        x=-.876+j*.375
        caja(p,x,.294,.553,.348,.428,.071,M)
        caja(p,x,.298,.516,.285,.353,.015,N)
        if j in (1,4,7):rombo(p,x,.286,.501,.062,.081,C)
    caja(p,.635,.58,.582,3.435,.104,.126,V)
    caja(p,.635,.509,.502,3.435,.023,.021,B,0)
    caja(p,-2.19,.30,.624,.386,.6,.11,N)
    for i in range(4):
        h=.156*(i+1)
        z=-.46+.27*i
        caja(p,-1.53,h/2-.017,z,.887,h-.034,.374,N)
        caja(p,-1.53,h-.025,z,.927,.05,.38,V,.012)
        caja(p,-1.53,h-.066,z-.188,.87,.029,.025,C,.004)
    # Estera del muelle de los testigos, borde tejido, desgaste de las tablas.
    for x,z,y,w,d in [(.178,-.544,.005,1.889,1.289),(.79,1.17,.635,2.46,.90)]:
        caja(p,x,y,z,w,.008,d,T,0)
        for s in (-1,1):
            for q,grosor,col in [(.034,.029,R),(.083,.013,'PapelMiel')]:
                caja(p,x,y+.005,z+s*(d/2-q),w-2*q,.002,grosor,col,0)
                caja(p,x+s*(w/2-q),y+.005,z,grosor,.002,d-2*q,col,0)
        for j in range(10):
            caja(p,x-w/2+.096+j*(w-.183)/9,y+.002,z-d/2-.026,.054,.006,.055,'PapelMiel',0)
    caja(p,0,2.865,0,4.97,.08,4.08,N)
    for j in range(11):
        caja(p,0,2.804,-1.87+j*.37,4.99,.05,.36,M)
    for z in (-1.85,-.87,.44,1.82):
        caja(p,0,2.683,z,4.92,.19,.16,N)

    # El óculo arroja un contraluz frío sobre el banco de cotejo.
    marco(p,-1.45,1.873,1.897,.536)
    caja(p,-1.498,1.253,1.678,1.19,.067,.338,M)
    for x in (-1.96,-1.071):
        caja(p,x,1.145,1.723,.09,.196,.192,N)
    jardinera(p,-1.885,1.287,1.644)
    libreria(p,-1.349,1.288,1.687,4,.854)

    # Arco ciego y péndulo de pared enmarcan la esfera útil sin añadir otro dial.
    caja(p,.061,1.467,1.859,1.117,1.43,.105,D)
    for side in (-1,1):
        x=.06+side*.543
        caja(p,x,1.605,1.78,.083,1.538,.109,N)
        caja(p,x,1.609,1.719,.015,1.516,.019,B)
        for h in (1.162,2.311):
            caja(p,x,h,1.766,.135,.103,.151,C)
        for k in range(2):
            q=.06+side*(.345+.086*k)
            length=.26+k*.08+(side>0)*.12
            hilo(p,[(q,2.214,1.71),(q,2.214-length,1.71)],.007,B)
            p.lathe([(.017,0),(.035,.027),(.035,.185),(.024,.212)],B,(q,1.997-length,1.71),10)
    caja(p,.06,2.287,1.762,1.271,.113,.232,N)
    caja(p,.06,2.351,1.738,1.312,.033,.212,V)
    for x,y,r,n,mat in [(-.117,2.018,.158,15,C),(.148,2.074,.111,12,B),(.259,1.914,.076,9,C)]:
        _rueda(p,x,y,r,n,1.665,.22,mat)
    for h in (1.664,2.16):
        caja(p,1.503,h,1.72,1.302,.064,.291,N)
        caja(p,1.503,h+.024,1.572,1.317,.033,.039,V)
        for x in (.97,2.036):
            caja(p,x,h-.117,1.764,.062,.207,.14,M)
    libreria(p,.972,1.698,1.725,5,1.109)
    jardinera(p,1.968,1.694,1.69)
    for k in range(2):
        caja(p,1.785,2.247+k*.108,1.71,.493,.104,.207,(T,D)[k])
        caja(p,1.785,2.247+k*.108,1.595,.067,.045,.023,B)
    for k in range(3):
        p.push(1.024+k*.159,2.199,1.708,yaw=-6+k*6)
        p.lathe([(.057,0),(.069,.033),(.067,.125),(.043,.161),(.043,.186)],(E,C,'Salvia')[k],segments=10)
        p.lathe([(.043,.173),(.048,.205)],N,segments=10)
        p.pop()


def escritorio():
    p=piece('BancoDeArchivo')
    # Origen de la mesa original (.1 m desplazado a la izquierda del soporte de lectura).
    for x in (-.363,.814):
        for z in (-.171,.145):
            p.lathe([(.049,0),(.047,.057),(.035,.076),(.049,.111),(.031,.17),(.053,.257)],N,(x,0,z),10)
    caja(p,.22,.239,0,1.321,.108,.391,N)
    for i in range(3):
        x=.219+(i-1)*.421
        caja(p,x,.24,-.215,.391,.092,.061,M)
        disco(p,x,.24,-.248,.024,B,.023,12)
    caja(p,.217,.307,-.033,1.406,.062,.497,V,.016)
    caja(p,.244,.340,-.047,.552,.010,.365,E,.004)
    farol(p,-.29,.339,-.077,.928)
    p.lathe([(.049,0),(.063,.049),(.032,.08),(.035,.106)],D,(.675,.339,-.118),10)
    hilo(p,[(.671,.427,-.12),(.721,.58,-.12),(.81,.677,-.12)],.006,B)
    _placa(p,[(.704,.535),(.75,.651),(.828,.7),(.802,.609),(.748,.567)],-.131,-.111,'PapelMiel')
    for i in range(3):
        caja(p,.663,.346+i*.012,.065,.195,.011,.128,(P,'PapelMiel',P)[i],.002)


if __name__=='__main__':
    destino=Path(sys.argv[sys.argv.index('--')+1])
    destino.mkdir(exist_ok=True,parents=True)
    arquitectura()
    escritorio()
    taller_esfera.crear()
    taller_vestigios.crear()
    export(str(destino/'Relojeria_v1.blend'),str(destino/'Relojeria_v1.fbx'),collection_name="Taller de las tres fechas")
