"""Vestigios del relojero y copias de lectura. Unidades de Unity; el anverso mira a −Z."""
from math import cos, pi, sin, tau

from sumergida_base import bloque, piece


NOGAL = 'MaderaAldeaOscura'
VETA = 'MaderaAldea'
CUERO = 'CuerdaAldea'
BRONCE = 'LatonAldea'
ORO = 'OroPulido'
PAPEL = 'LonaCrema'
TINTA = 'Tinta'
HIERRO = 'HierroAldea'
LACRE = 'LonaRoja'


class Frente:
    """Plano de trabajo del papel o cuero; el relieve negativo queda por delante de la hoja."""
    def __init__(self, pieza, x=0, y=0, z=0, escala=1, pendiente=0):
        self.pieza = pieza
        self.x, self.y, self.z = x, y, z
        self.escala, self.pendiente = escala, pendiente

    def punto(self, x, y, z):
        return (self.x+x*self.escala, self.y+y*self.escala,
                self.z+(z+y*self.pendiente)*self.escala)

    def chapa(self, borde, frente, fondo, material):
        n=len(borde)
        vertices=[self.punto(x,y,z) for z in (frente,fondo) for x,y in borde]
        caras=[list(range(n)),list(range(n,2*n))[::-1]]
        caras.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
        self.pieza.mesh(vertices,caras,material)

    def linea(self, puntos, z, radio, material):
        self.pieza.sweep([self.punto(x,y,z) for x,y in puntos],
                         [radio*self.escala]*len(puntos),material,segments=6)


def _caja(p, centro, medidas, material, bisel):
    bloque(p,centro,medidas,material,bisel=bisel)


def _rect(x,y,w,h,c):
    return [(x-w/2+c,y-h/2),(x+w/2-c,y-h/2),(x+w/2,y-h/2+c),
            (x+w/2,y+h/2-c),(x+w/2-c,y+h/2),(x-w/2+c,y+h/2),
            (x-w/2,y+h/2-c),(x-w/2,y-h/2+c)]


def _muescas(f, n, x, y, escala, z):
    # Mismo marfil sobre tinta que en la esfera; los cortes se asientan en el soporte.
    w=(.022*n+.011*(n-1)+.018)*escala
    h=.074*escala
    f.chapa(_rect(x,y,w,h,.007*escala),z,z+.004,TINTA)
    for i in range(n):
        cx=x+(i-(n-1)*.5)*.033*escala
        f.chapa(_rect(cx,y,.021*escala,.059*escala,.003*escala),z-.0025,z,PAPEL)


def _escritura(f,x,y,ancho,z,clave):
    # Grupos de trazos de plumilla con pausas y remates; se leen como manuscrito sin texto literal.
    grupos=[(.00,.22),(.27,.59),(.64,.96)] if clave%2==0 else [(.00,.31),(.35,.53),(.58,.84)]
    for k,(a,b) in enumerate(grupos):
        longitud=(b-a)*ancho
        puntos=[(x+a*ancho+t*longitud,
                 y+.0025*sin((clave+k+1)*1.7+t*9)+.0035*v)
                for t,v in [(0,0),(.20,.2),(.35,1),(.42,-.7),(.59,.5),(.72,-.25),(1,.4)]]
        f.linea(puntos,z,.00125,TINTA)


def _sello(f,x,y,r,z,mitad=0):
    # Dos matrices conservan su borde irregular y la impronta de una gota estampada.
    if mitad:
        a0,a1=(pi/2,3*pi/2) if mitad<0 else (-pi/2,pi/2)
        borde=[(x+r*cos(a0+(a1-a0)*i/12),y+r*sin(a0+(a1-a0)*i/12)) for i in range(13)]
        borde.extend([(x+mitad*.13*r,y+mitad*.35*r),(x-mitad*.05*r,y-mitad*.18*r)])
    else:
        borde=[(x+r*(1+.09*sin(5*a)+.05*cos(3*a))*cos(a),
                y+r*(1+.08*sin(5*a)+.04*cos(3*a))*sin(a)) for a in [tau*i/24 for i in range(24)]]
    f.chapa(borde,z-.008,z,LACRE)
    start,end=(0,tau) if not mitad else ((.54*pi,1.46*pi) if mitad<0 else (-.46*pi,.46*pi))
    f.linea([(x+.76*r*cos(start+(end-start)*i/16),y+.76*r*sin(start+(end-start)*i/16))
             for i in range(17)],z-.009,.0019,'Cobre')
    if not mitad:
        f.linea([(x,y+.46*r),(x-.28*r,y+.02*r),(x-.21*r,y-.27*r),
                 (x,y-.38*r),(x+.22*r,y-.25*r),(x+.24*r,y+.02*r),(x,y+.46*r)],
                z-.010,.0018,'Cobre')


def _herraje(f,x,y,w,h,z):
    linea=_rect(x,y,w,h,min(.006,w*.18))
    f.linea(linea+[linea[0]],z,.005,ORO)
    f.linea([(x,y+h*.45),(x,y-.003)],z-.001,.003,BRONCE)


def _equipaje(p):
    cara=Frente(p)
    # Panza de cuero, tapa más clara y vivo cosido alrededor del fuelle.
    _caja(p,(0,.164,.076),(.574,.300,.238),CUERO,.033)
    _caja(p,(0,.244,.074),(.580,.141,.248),'MaderaAldea',.025)
    frente=_rect(0,.167,.558,.269,.032)
    cara.chapa(frente,-.052,-.035,CUERO)
    cara.linea(frente+[frente[0]],-.052,.0048,NOGAL)
    tapa=[(-.270,.262),(-.262,.292),(.260,.292),(.273,.267),(.261,.206),
          (.228,.192),(.136,.197),(0,.18),(-.134,.197),(-.235,.193),(-.261,.206)]
    cara.chapa(tapa,-.057,-.049,'MaderaAldeaClara')
    cara.linea(tapa[4:]+[tapa[0]],-.058,.0027,NOGAL)
    for signo in (-1,1):
        x=signo*.169
        cara.chapa(_rect(x,.165,.039,.283,.008),-.061,-.052,NOGAL)
        _caja(p,(x,.306,.075),(.039,.013,.197),NOGAL,.004)
        _herraje(cara,x,.177,.046,.046,-.071)
        for yi in [.062,.090,.116]:
            cara.chapa(_rect(x,yi,.006,.008,.002),-.064,-.061,TINTA)
        for yy,sy in [(.036,1),(.285,-1)]:
            vin=[(.223,0),(.260,0),(.277,.014),(.277,.046),(.269,.057),(.260,.033),(.246,.016)]
            cara.chapa([(signo*xx,yy+sy*dy) for xx,dy in vin],-.064,-.050,BRONCE)
        _caja(p,(signo*.212,.008,.075),(.076,.016,.157),NOGAL,.005)
        _caja(p,(signo*.095,.315,.054),(.045,.018,.055),BRONCE,.005)
    p.sweep([(-.099,.317,.055),(-.091,.366,.055),(-.066,.387,.055),
             (.065,.387,.055),(.091,.366,.055),(.099,.317,.055)],
            [.011,.015,.017,.017,.015,.011],NOGAL,segments=10)
    cara.linea([(.085,.315),(.068,.276),(.036,.251)],-.059,.0035,BRONCE)
    etiqueta=[(-.045,.246),(.014,.258),(.045,.244),(.052,.137),(-.030,.127),(-.047,.143)]
    cara.chapa(etiqueta,-.068,-.060,PAPEL)
    _muescas(cara,1,.005,.185,1.17,-.071)


def _pliego(f, tipo):
    """Altura del papel de 0,27 m. Variaciones de contorno e imprenta por documento."""
    izq,der=-.141,.141
    bajo,alto=.046,.312
    if tipo==3:
        rasgo=[(-.008,.312),(.010,.279),(-.004,.255),(.011,.215),
               (-.012,.193),(.002,.159),(-.014,.133),(.004,.098),(-.015,.045)]
        izquierda=[(izq+.008,bajo),*[(x-.012,y) for x,y in reversed(rasgo)],(izq+.005,alto-.009),(izq,.212)]
        derecha=[*[(x+.013,y-.003) for x,y in rasgo],(der-.012,bajo-.002),
                 (der,.159),(der-.004,alto-.007),(.076,alto+.002)]
        f.chapa(izquierda,-.012,-.004,PAPEL)
        f.chapa(derecha,-.015,-.005,PAPEL)
        for i in range(4):
            yy=.253-i*.029
            _escritura(f,-.124,yy,.094,-.015,i)
            _escritura(f,.031,yy-.003,.094,-.018,i+3)
        _sello(f,-.022,.103,.046,-.015,-1)
        _sello(f,.027,.099,.046,-.018,1)
        # Corrección manuscrita en diagonal y margen roto.
        f.linea([(-.118,.274),(-.083,.277),(-.062,.272),(-.035,.281)],-.016,.002,LACRE)
    else:
        hoja=[(izq,bajo+.006),(der-.008,bajo),(der,alto-.032),
              (der-.027,alto),(izq+.005,alto-.005)]
        f.chapa(hoja,-.012,-.004,PAPEL)
        f.chapa([(der-.029,alto-.002),(der-.030,alto-.031),(der-.003,alto-.032)],-.015,-.012,'MaderaAldeaClara')
        if tipo==1:
            # Etiqueta dibujada de equipaje y manifiesto con casillas de cotejo.
            cont=_rect(-.066,.251,.084,.043,.005)
            f.linea(cont+[cont[0]],-.015,.0024,TINTA)
            f.linea([(-.084,.274),(-.081,.284),(-.051,.284),(-.048,.274)],-.015,.0024,TINTA)
            for x in (-.088,-.045):
                f.linea([(x,.231),(x,.270)],-.015,.002,BRONCE)
            for i in range(3):
                yy=.201-i*.036
                casilla=_rect(-.107,yy,.014,.014,.001)
                f.linea(casilla+[casilla[0]],-.015,.0015,TINTA)
                if i<2:f.linea([(-.114,yy),(-.108,yy-.005),(-.095,yy+.009)],-.017,.0015,LACRE)
                _escritura(f,-.085,yy,.157,-.015,i)
            _sello(f,.080,.087,.026,-.015)
        else:
            # Insignia del decreto: escudo de esmalte con gota, dos filetes y firma.
            f.chapa([(-.036,.287),(.033,.287),(.032,.259),(.019,.242),
                     (0,.231),(-.023,.244),(-.034,.258)],-.017,-.012,'EsmalteAzul')
            f.chapa([(0,.280),(-.010,.262),(-.008,.253),(0,.248),
                     (.009,.255),(.009,.263)],-.019,-.017,PAPEL)
            for i in range(3):
                _escritura(f,-.107,.213-i*.020,.215,-.015,i)
            f.linea([(-.109,.222),(.105,.221)],-.015,.0018,BRONCE)
            f.chapa([(.034,.123),(.062,.128),(.055,.060),(.043,.069),
                     (.031,.059)],-.016,-.013,'EsmalteAzul')
            _sello(f,.050,.113,.039,-.018)
            f.linea([(-.112,.109),(-.095,.103),(-.072,.125),(-.085,.099),
                     (-.059,.108),(-.044,.106),(-.021,.112)],-.015,.0017,TINTA)


def _atril(p,n):
    # Dos patas y travesaño trasero quedan visibles al mirar el canto.
    for signo in (-1,1):
        _caja(p,(signo*.107,.009,.045),(.063,.018,.145),NOGAL,.005)
        p.sweep([(signo*.109,.016,.102),(signo*.109,.19,.041)],
                [.010,.012],VETA,segments=6)
    f=Frente(p,z=-.025,pendiente=.17)
    f.chapa(_rect(0,.188,.353,.348,.019),.0,.024,NOGAL)
    f.chapa(_rect(0,.185,.331,.328,.013),-.003,.0,'MaderaAldeaClara' if n==1 else VETA)
    _pliego(f,n)
    # Lengüeta de registro sobre la pestaña superior; no invade el sello ni la escritura.
    _muescas(f,n,0,.330,.62,-.016)
    f.chapa(_rect(0,.029,.365,.022,.007),-.029,.003,BRONCE)


def _orden(p):
    f=Frente(p)
    _caja(p,(0,.055,.069),(.690,.110,.279),NOGAL,.015)
    _caja(p,(0,.065,-.062),(.636,.065,.036),VETA,.008)
    _caja(p,(0,.114,.068),(.697,.019,.285),'MaderaAldeaClara',.007)
    # El fondo entelado con la orden se ve a través del hueco central.
    papel=Frente(p,x=0,y=.141,z=.002,escala=1.23,pendiente=.07)
    papel.chapa(_rect(0,.178,.345,.335,.012),.0,.024,NOGAL)
    _pliego(papel,2)
    for s in (-1,1):
        x=s*.270
        _caja(p,(x,.355,-.045),(.034,.465,.045),HIERRO,.006)
        _caja(p,(x,.142,-.046),(.055,.042,.053),BRONCE,.005)
        f.linea([(s*.164,.131),(s*.164,.338),(s*.165,.444),
                 (s*.178,.512),(s*.208,.542),(s*.228,.530),
                 (s*.226,.505),(s*.211,.502)],-.061,.009,HIERRO)
        f.linea([(s*.266,.436),(s*.243,.440),(s*.228,.461),
                 (s*.234,.481),(s*.247,.476)],-.063,.0065,BRONCE)
        f.chapa([(x,.628),(x+.020,.594),(x+.013,.573),
                 (x-.012,.573),(x-.019,.594)],-.067,-.035,HIERRO)
    ar=[(-.271,.543),(-.228,.554),(-.136,.595),(-.054,.616),
        (0,.620),(.054,.616),(.136,.595),(.228,.554),(.271,.543)]
    f.linea(ar,-.052,.013,HIERRO)
    f.linea([(x,y-.019) for x,y in ar],-.054,.0055,BRONCE)
    # Escudete de cierre remachado a la arquería: dos muescas sobre la cerradura.
    f.chapa([(-.071,.630),(-.054,.651),(.054,.651),(.071,.630),
             (.062,.558),(0,.540),(-.062,.558)],-.071,-.040,'EsmalteAzul')
    _muescas(f,2,0,.598,1.13,-.075)
    _caja(p,(0,.159,-.056),(.55,.020,.03),HIERRO,.005)


def _roto(p):
    for s in (-1,1):
        _caja(p,(s*.136,.012,.061),(.072,.024,.216),NOGAL,.006)
        p.sweep([(s*.144,.019,.157),(s*.144,.260,.040)],[.014,.015],VETA,segments=6)
    f=Frente(p,z=-.047,escala=1.25,pendiente=.20)
    f.chapa(_rect(0,.195,.345,.354,.017),0,.023,NOGAL)
    f.chapa(_rect(0,.185,.329,.309,.012),-.004,0,'VentanaOscura')
    _pliego(f,3)
    f.chapa(_rect(0,.031,.342,.027,.006),-.030,.010,VETA)
    # La traviesa forma parte del atril, con la misma clave que el documento de mesa.
    _muescas(f,3,0,.343,.86,-.010)


def crear():
    _equipaje(piece('Equipaje'))
    _orden(piece('OrdenEnrejada'))
    _roto(piece('LacrePartido'))
    for n,nombre in enumerate(('Solicitud','Mandato','Reclamo'),1):
        _atril(piece(nombre),n)
