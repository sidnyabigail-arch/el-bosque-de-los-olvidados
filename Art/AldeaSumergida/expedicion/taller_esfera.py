"""Reloj de mareas de nogal y esmalte. Coordenadas locales de Unity, frente hacia −Z."""
from math import cos, pi, sin, tau

from sumergida_base import bloque, piece


def _placa(p, borde, frente, fondo, material):
    """Contorno de carpintería recortada o de chapa, incluido el canto."""
    n = len(borde)
    verts = [(x, y, z) for z in (frente, fondo) for x, y in borde]
    caras = [list(range(n)), list(range(n, 2*n))[::-1]]
    caras.extend((i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n))
    p.mesh(verts, caras, material)


def _aro(p, x, y, perfil, material, n=56):
    """Sección de torno cerrada, continua alrededor del eje del reloj."""
    verts = [(x+r*sin(tau*i/n), y+r*cos(tau*i/n), z)
             for r, z in perfil for i in range(n)]
    caras = []
    for j in range(len(perfil)):
        k = (j+1) % len(perfil)
        for i in range(n):
            h = (i+1) % n
            caras.append((j*n+i, j*n+h, k*n+h, k*n+i))
    p.mesh(verts, caras, material)


def _trazo(p, puntos, radio, material):
    p.sweep(puntos, [radio]*len(puntos), material, segments=8)


def _rueda(p, x, y, r, dientes, z, fase, material):
    # Corona calada; el agujero entre cada par de radios deja ver el fondo de la caja.
    borde = []
    n = dientes*4
    for i in range(n):
        a = fase+i*tau/n
        exterior = r if i % 4 in (1, 2) else .84*r
        borde.append((sin(a), cos(a), exterior))
    verts = [(x+sx*(ext if fuera else .63*r), y+sy*(ext if fuera else .63*r), profundidad)
             for profundidad, fuera in ((z, True), (z, False), (z+.016, False), (z+.016, True))
             for sx, sy, ext in borde]
    p.mesh(verts, [(j*n+i, j*n+(i+1)%n, ((j+1)%4)*n+(i+1)%n, ((j+1)%4)*n+i)
                   for j in range(4) for i in range(n)], material)
    for i in range(3):
        a = fase+i*tau/3
        _trazo(p, [(x,y,z+.010),(x+.67*r*sin(a),y+.67*r*cos(a),z+.010)],.064*r,material)
    p.frustum((x,y,z+.019),(0,0,-1),r*.19,r*.14,.029,12,'OroPulido')


def _caja(p):
    nogal, veta, laton = 'MaderaAldeaOscura', 'MaderaAldea', 'LatonAldea'
    # La caja sube desde una peana moldurada hasta dos hombros curvos de madera.
    media = [(0,.046),(.365,.046),(.369,.114),(.338,.137),(.278,.150),
             (.255,.207),(.281,.273),(.344,.338),(.365,.40),
             (.365,.73),(.316,.812),(.242,.870),(.207,.934),
             (.173,.954),(.108,.957),(0,.990)]
    contorno = media + [(-x,y) for x,y in media[-2:0:-1]]
    _placa(p,contorno,.042,.270,nogal)
    for y, ancho, alto, fondo, mat, bisel in [
        (.024,.866,.048,.394,nogal,.013),(.052,.831,.017,.366,laton,.006),
        (.082,.804,.055,.347,veta,.012),(.115,.767,.023,.319,'MaderaAldeaClara',.008)]:
        bloque(p,(0,y,.12),(ancho,alto,fondo),mat,bisel=bisel)

    # Ventanilla del tren de ruedas, a la vista entre la esfera y la peana.
    ventana = [(-.216,.128),(.216,.128),(.241,.162),(.215,.214),
               (.135,.245),(-.135,.245),(-.215,.214),(-.241,.162)]
    _placa(p,ventana,-.008,.042,laton)
    _placa(p,[(x*.946,.18+(y-.18)*.855) for x,y in ventana],-.015,-.007,'Tinta')
    _rueda(p,-.117,.183,.053,11,-.036,.10,'Cobre')
    _rueda(p,-.019,.178,.052,11,-.039,.36,laton)
    _rueda(p,.083,.180,.057,12,-.036,.04,'Cobre')
    for signo in (-1,1):
        # Contrafuertes tallados como una ola que se recoge en el lateral.
        perfil=[(.226,.138),(.336,.142),(.365,.165),(.354,.201),
                (.334,.210),(.324,.190),(.297,.184),(.279,.197),
                (.291,.238),(.322,.279),(.356,.318),(.344,.330),
                (.291,.294),(.250,.245),(.227,.189)]
        _placa(p,[(signo*x,y) for x,y in perfil],-.025,.088,veta)
        _trazo(p,[(signo*x,y,-.031) for x,y in
                   [(.252,.176),(.263,.207),(.279,.244),(.304,.277),(.335,.312)]],
               .006,'Cobre')

    # Asa abatible de latón, entre dos goznes; remate de esmalte en forma de gota.
    for signo in (-1,1):
        bloque(p,(signo*.130,.944,.109),(.071,.079,.10),veta,bisel=.011)
        p.frustum((signo*.130,.944,.107),(0,0,-1),.028,.021,.085,16,laton)
    asa=[(-.130,.950,.10),(-.153,.993,.10),(-.147,1.053,.10),
         (-.115,1.099,.10),(-.064,1.124,.10),(0,1.133,.10),
         (.064,1.124,.10),(.115,1.099,.10),(.147,1.053,.10),
         (.153,.993,.10),(.130,.950,.10)]
    _trazo(p,asa,.018,laton)
    for ancho,mat,z in [(.047,laton,-.012),(.032,'EsmalteAzul',-.019)]:
        _placa(p,[(0,1.030),(-ancho,.976),(-.76*ancho,.949),(0,.934),
                  (.76*ancho,.949),(ancho,.976)],z,.035,mat)


def _esfera(p):
    y=.55
    # Bisel exterior abombado, junta de tinta y labio de metal bruñido.
    p.frustum((0,y,.245),(0,0,-1),.320,.378,.22,64,'MaderaAldea')
    _aro(p,0,y,[(.331,.043),(.366,.052),(.386,.027),(.384,-.016),
                (.369,-.044),(.334,-.042)],'MaderaAldeaOscura',64)
    _aro(p,0,y,[(.355,-.025),(.372,-.031),(.378,-.046),
                (.371,-.061),(.353,-.062)],'LatonAldea',64)
    _aro(p,0,y,[(.343,-.053),(.368,-.062),(.362,-.073),(.347,-.078),
                (.337,-.066)],'OroPulido',64)
    p.frustum((0,y,-.043),(0,0,-1),.350,.344,.033,64,'EsmalteAzul')
    _aro(p,0,y,[(.327,-.074),(.335,-.074),(.335,-.080),(.327,-.080)],'LatonAldea')
    # Rosa interior de oleaje: líneas curvas cerradas, alejadas de las marcas de lectura.
    for desfase in (0,pi):
        puntos=[]
        for i in range(65):
            a=tau*i/64
            r=.130+.033*cos(3*a+desfase)
            puntos.append((r*sin(a),y+r*cos(a),-.080))
        _trazo(p,puntos,.0038,'VentanaOscura')
    # Los cartuchos giran alrededor del eje, con ranuras de marfil paralelas de canto biselado.
    for cantidad in (1,2,3):
        a=tau*(cantidad-1)/3
        def punto(u,v):
            return (u*cos(a)+v*sin(a), y-u*sin(a)+v*cos(a))
        w=.037+.023*(cantidad-1)
        silueta=[(-w+.013,.211),(w-.013,.211),(w,.227),(w,.291),
                 (w-.011,.306),(-w+.011,.306),(-w,.291),(-w,.227)]
        _placa(p,[punto(u,v) for u,v in silueta],-.085,-.076,'LatonAldea')
        _placa(p,[punto(u*.90,.259+(v-.259)*.90) for u,v in silueta],-.089,-.084,'Tinta')
        for i in range(cantidad):
            u=(i-(cantidad-1)/2)*.043
            veta=[(-.012,.223),(.011,.223),(.014,.230),(.014,.287),
                  (.008,.295),(-.012,.295),(-.014,.287),(-.014,.230)]
            _placa(p,[punto(u+dx,v) for dx,v in veta],-.097,-.088,'LonaCrema')


def _aguja(p):
    # Hoja de lanza bicolor: la punta se detiene antes del cartucho, incluso al señalarlo.
    hoja=[(0,.202),(-.039,.090),(-.017,.041),(-.013,-.052),(-.030,-.084),
          (0,-.107),(.030,-.084),(.013,-.052),(.017,.041),(.039,.090)]
    _placa(p,hoja,-.009,.005,'OroPulido')
    _placa(p,[(0,.185),(-.026,.088),(0,.056)],-.014,-.008,'LonaCrema')
    _placa(p,[(0,.185),(0,.056),(.026,.088)],-.014,-.008,'LonaRoja')
    p.frustum((0,0,.005),(0,0,-1),.043,.038,.026,24,'LatonAldea')
    p.frustum((0,0,-.021),(0,0,-1),.030,.020,.013,20,'EsmalteAzul')
    p.frustum((0,0,-.034),(0,0,-1),.011,.008,.004,12,'OroPulido')


def crear():
    reloj=piece('RelojDeMareas')
    _caja(reloj)
    _esfera(reloj)
    aguja=piece('AgujaDeMareas')
    _aguja(aguja)
    return reloj, aguja
