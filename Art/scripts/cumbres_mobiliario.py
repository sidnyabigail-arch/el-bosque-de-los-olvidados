"""Carpintería y remates independientes de las Cumbres del Eco. Orígenes y medidas del plano v3."""
import json
import math
from pathlib import Path
import sys
SCRIPTS=Path(__file__).resolve().parent
sys.path.insert(0,str(SCRIPTS))
from kit_formas import MATERIALS, Vector, bloque, elipsoide, piece, termina, tubo
from cumbres_puentes import ARTE, PALETA as PIEDRAS, losa, perfil

PALETA=dict(PIEDRAS)
PALETA.update({
    'CumMadera':'#946136','CumMaderaSol':'#bb8146','CumTesta':'#c69557',
    'CumDuramen':'#654b3d','CumMaderaVeta':'#986b47','CumHierro':'#4c4141','CumBronce':'#956337',
    'CumRemache':'#b79460','CumBarraVieja':'#815c42','CumGrana':'#8e4548','CumGranaLuz':'#a25a55',
    'CumDoblez':'#743b45','CumBordadoOro':'#e5aa4b','CumPuntada':'#d1924c',
    'CumEcoCuerpo':'#8871ae','CumEcoLuz':'#dbc0f6','CumEcoSombra':'#6f608b',
    'CumFanal':'#ffcc68','CumLuz':'#fff0ab','CumMusgoSeco':'#93965d'
})
MATERIALS.update({m:tuple(int(h[k:k+2],16)/255 for k in(1,3,5)) for m,h in PALETA.items()})
def ferrete(p, x,y,z,signo=1,r=.025,mat='CumHierro'):
    p.frustum((x,y,z),(0,0,signo),r*.84,r,.011,6,mat)

def viga(p,a,b,ancho,grueso,mat):
    """Madero entre dos puntos; conserva cuatro caras planas y testas visibles."""
    a,b=Vector(a),Vector(b);eje=(b-a).normalized()
    auxiliar=Vector((0,0,1)) if abs(eje.z)<.85 else Vector((0,1,0))
    derecha=eje.cross(auxiliar).normalized()*ancho/2
    espesor=eje.cross(derecha).normalized()*grueso/2
    p.hull([tuple(c+x*derecha+y*espesor) for c in (a,b) for x in (-1,1) for y in (-1,1)],mat)

def cajon(p,c,s,mat):
    x,y,z=c;w,h,d=s
    p.box(x-w/2,x+w/2,y-h/2,y+h/2,z-d/2,z+d/2,mat)

def banco(nombre,medio=False):
    """Abertura entre asiento y respaldo; patas traseras portantes, crucetas, tornillos de las dos testas."""
    p=piece(nombre)
    w,d=1.75,.52;alto=1.12 if medio else 1.06
    m='CumBarraVieja' if medio else 'CumMadera'
    luz='CumMadera' if medio else 'CumMaderaSol'
    for x in (-.68,.68):
        for z in (-.176,.178):
            cajon(p,(x,.218,z),(.109,.436,.101),'CumDuramen')
        viga(p,(x,.385,.146),(x,alto-.035,.211),.097,.083,m)
        cajon(p,(x,.392,0),(.131,.094,.465),m)
        viga(p,(x,.17,-.166),(x,.357,.112),.061,.063,luz)
    cajon(p,(0,.327,0),(1.44,.095,.065),m)
    # Tablas reales, testa de tono distinto y separaciones en ambas caras del asiento.
    for i in range(3):
        z=-.25+i*.172
        losa(p,-w/2,w/2,.443,.524,z,z+.156,luz if i!=1 else m,.015)
        # Tres listones distintos: trazos de veta afilados y un nudo corto respetan las juntas.
        for j in range(2):
            x=((-1)**i)*(.38-.50*j)+(.06 if medio else 0)
            zz=z+.043+j*.05;n=.16+i*.028
            perfil_veta=[(x-n,.525,zz),(x-.04,.525,zz+.005),(x+.04,.525,zz+.012),
                         (x+n,.525,zz+.006),(x+.045,.525,zz+.021),(x-.045,.525,zz+.011)]
            p.mesh(perfil_veta,[[0,1,2,3,4,5]],'CumMaderaVeta' if not medio else 'CumDuramen',double=True)
    for i in range(2):
        bottom=alto-.33 if i==0 else alto-.163
        bloque(p,(0,bottom+.074,.19),(w,.146,.096),m if i==0 else luz,.018)
        for x in (-.685,.685):
            ferrete(p,x,bottom+.067,.138,-1,.022)
            ferrete(p,x,bottom+.067,.24,1,.018,'CumBronce')
    for z in (-.183,.154):
        for x in (-.69,.69):
            p.frustum((x,.524,z),(0,1,0),.018,.014,.007,6,'CumBronce')
    return p

def plataforma(nombre,eco=False):
    """El canto superior es y=0. Ménsulas ancladas en la pared trasera (+Z)."""
    p=piece(nombre);w=2.07 if eco else 2.32;d=1.02;h=.64 if eco else .65
    perfil_m='CumEcoSombra' if eco else 'CumDuramen';superficie='CumEcoCuerpo' if eco else 'CumMaderaSol'
    if eco:
        contorno=[(-w/2+.065,-.17),(w/2-.065,-.17),(w/2,-.116),(w/2,-.052),(w/2-.05,0),(-w/2+.052,0),(-w/2,-.045),(-w/2,-.12)]
        perfil(p,contorno,-d/2,d/2,'CumEcoCuerpo')
        # La moldura recorre las dos caras y los dos laterales, con mayor luz donde dobla.
        for z in (-d/2+.013,d/2-.013):
            cajon(p,(0,-.033,z),(w-.094,.029,.030),'CumEcoLuz')
            cajon(p,(0,-.135,z),(w-.104,.024,.030),'CumEcoLuz')
        for x in (-w/2+.022,w/2-.022):
            cajon(p,(x,-.044,0),(.033,.036,d-.059),'CumEcoLuz')
    else:
        for i in range(3):
            za=-.51+i*.343
            losa(p,-w/2,w/2,-.177,0,za,za+.330,superficie if i!=1 else 'CumTesta',.024)
    for x in (-w*.345,w*.345):
        cajon(p,(x,-.16,.346),(.14,.10,.30),perfil_m)
        viga(p,(x,-.116,-.43),(x,-h+.025,.33),.139,.106,perfil_m)
        cajon(p,(x,-h*.57,.438),(.15,h*.85,.13),perfil_m)
        if eco:
            viga(p,(x-.037,-.14,-.419),(x-.037,-h+.03,.35),.026,.027,'CumEcoLuz')
        else:
            for z in (-.468,.46):p.frustum((x,-.002,z),(0,1,0),.039,.027,.007,7,'CumHierro')
            ferrete(p,x,-.086,-.509,-1,.04,'CumRemache')
    return p

def pilar(nombre,farol=False):
    p=piece(nombre)
    w,d,h=(.86,.78,1.15) if farol else (.62,.60,1.13)
    bloque(p,(0,.077,0),(w,.154,d),'CumSombrero',.029)
    cajon(p,(0,h*.47,0),(w-.086,h*.67,d-.083),'CumJunta')
    for i in range(2):
        low=.155+(h-.32)*i/2;high=.155+(h-.32)*(i+1)/2
        bloque(p,(0,(low+high)/2,0),(w-.071,high-low-.008,d-.061),'CumCal' if i==1 else 'CumCalLila',.025,.002,i+6)
    bloque(p,(0,h-.084,0),(w-.012,.168,d-.015),'CumDovelaMiel' if farol else 'CumCalClara',.031)
    if not farol:
        p.frustum((0,h-.003,0),(0,1,0),.061,.049,.010,7,'CumVertiente')
        return p
    # Pie y cristal prismático; cuerpo cuadrado, caras hundidas, montantes rectos, cubrepicos y bola de remate.
    p.frustum((0,h,0),(0,1,0),.155,.10,.073,8,'CumBronce')
    p.frustum((0,h+.068,0),(0,1,0),.073,.05,.075,8,'CumHierro')
    def casco(y0,a,y1,b,mat):
        p.hull([(x*t,y,z*t) for y,t in ((y0,a),(y1,b)) for x in (-1,1) for z in (-1,1)],mat)
    casco(1.282,.095,1.333,.184,'CumHierro');casco(1.336,.138,1.688,.161,'CumFanal')
    casco(1.674,.184,1.704,.189,'CumBronce');casco(1.704,.235,1.866,.040,'CumHierro')
    for x in (-1,1):
        for z in (-1,1):
            viga(p,(x*.143,1.31,z*.144),(x*.163,1.69,z*.163),.025,.028,'CumHierro')
        perfil(p,[(-.042,1.415),(.017,1.385),(.057,1.484),(.013,1.607),(-.050,1.510)],x*.148,x*.158,'CumLuz')
    p.frustum((0,1.866,0),(0,1,0),.046,.026,.05,8,'CumBronce')
    elipsoide(p,(0,1.931,0),(.033,.029,.033),'CumBronce',subdiv=1)
    return p

def pendon():
    p=piece('Estandarte_De_Campana');w=.885;medio=w/2
    for x in (-.473,.473):
        cajon(p,(x,2.26,.007),(.074,.21,.16),'CumDuramen')
        p.frustum((x-.033,2.285,0),(1,0,0),.074,.074,.066,8,'CumBronce')
    p.frustum((-.58,2.285,0),(1,0,0),.045,.045,1.16,9,'CumMaderaSol')
    for x in (-.335,.335):
        cajon(p,(x,2.17,0),(.064,.20,.111),'CumPuntada')
    # Dos puntas caídas y un único pliegue longitudinal, bordado en las dos caras.
    secciones=[(-medio,.07),(-.36,0),(-.21,.145),(0,.383),(.21,.145),(.36,0),(medio,.07)]
    for i,((a,bajo),(b,otro)) in enumerate(zip(secciones,secciones[1:])):
        for cara in (-1,1):
            def pa(x,y):
                prof=.044*math.cos((x+.12)*6.9)+.010*math.sin(y*2.9)+cara*.012
                return (x,y,prof)
            p.mesh([pa(a,bajo),pa(b,otro),pa(b,2.14),pa(a,2.14)],[[0,1,2,3]],'CumGrana' if i%3 else 'CumGranaLuz',double=True)
            if i in (0,5):
                x=a+.024 if i==0 else b-.033
                q=[(x,bajo+.055),(x+.019,bajo+.078),(x+.019,2.105),(x,2.105)]
                p.mesh([(x,y,pa(x,y)[2]+cara*.003) for x,y in q],[[0,1,2,3]],'CumPuntada',double=True)
            # Puntadas que siguen los dos faldones por encima del orillo inferior.
            for n in range(2):
                ini=(n+.10)/2;fin=(n+.78)/2
                def punto(t,h):
                    xx=a+(b-a)*t;yy=bajo+(otro-bajo)*t+h
                    return (xx,yy,pa(xx,yy)[2]+cara*.003)
                p.mesh([punto(ini,.040),punto(fin,.040),punto(fin,.049),punto(ini,.049)],
                       [[0,1,2,3]],'CumPuntada',double=True)
    for cara in (-1,1):
        # Icono bordado: yugo, faldas curvas, boca y badajo. La campana conserva su perfil desde las dos orillas.
        a=[(-.246,.75),(-.193,.848),(-.162,.922),(-.146,1.22),(-.098,1.32),(-.045,1.356),(-.058,1.425),
           (0,1.485),(.058,1.425),(.045,1.356),(.098,1.32),(.146,1.22),(.162,.922),(.193,.848),(.246,.75)]
        z=.050 if cara>0 else -.031
        perfil(p,a+[(-.246,.728)],z,z+cara*.006,'CumBordadoOro')
        elipsoide(p,(0,.713,z),(.053,.045,.013),'CumBordadoOro',subdiv=1)
    return p

def barras(nombre,corta):
    p=piece(nombre);w,alto,grosor=(1.62,.62,.15) if corta else (1.90,1.04,.20)
    # El encastre se lee aún cuando el tramo se separa de sus postes en el editor.
    for i,y in enumerate((.105,alto-.071) if corta else (.29,.88)):
        h=.104 if corta and i==0 else .137
        bloque(p,(0,y,0),(w-.054,h,grosor-.019),'CumMadera' if i==0 else 'CumBarraVieja',.016)
        for x in (-w/2+.029,w/2-.029):
            cajon(p,(x,y,0),(.055,h*.56,grosor*.60),'CumTesta')
            for signo in (-1,1):ferrete(p,x*.89,y,signo*(grosor-.023)/2,signo,.017,'CumBronce')
    return p

def rasero_de_mirador():
    """El gato puede mirar por encima desde el camino. El larguero inferior mantiene su encastre."""
    p=piece('Pasamano_De_Mirador')
    for y,alto,ancho,mat in ((.105,.104,.131,'CumMadera'),(.331,.094,.141,'CumMaderaSol')):
        bloque(p,(0,y,0),(1.566,alto,ancho),mat,.016)
        for signo in (-1,1):
            cajon(p,(signo*.783,y,0),(.054,alto*.62,.088),'CumTesta')
            for cara in (-1,1):
                ferrete(p,signo*.696,y,cara*(ancho*.5-.003),cara,.013,'CumRemache')
    # Los extremos llevan una abrazadera envejecida. Las vetas se hunden en el canto
    # y se leen desde los dos caminos; los cuatro lados de la pieza permanecen completos.
    for lado in (-1,1):
        x=lado*.646
        bloque(p,(x,.331,0),(.047,.102,.146),'CumHierro',.007)
        for cara in (-1,1):
            ferrete(p,x,.333,cara*.073,cara,.011,'CumBronce')
        for k,largo in enumerate((.27,.15)):
            xx=lado*(.23+.13*k); zz=lado*.028
            p.hull([(xx-largo/2,.3779,zz),(xx+.06,.3786,zz+.005),(xx+largo/2,.3788,zz),
                    (xx-.048,.3780,zz-.004),(xx,.377,zz)],'CumMaderaVeta')
    return p

def poste():
    p=piece('Poste_De_Madera');w=.2
    bloque(p,(0,.462,0),(.19,.924,.185),'CumMadera',.013)
    cajon(p,(0,.94,0),(.187,.07,.190),'CumDuramen')
    p.hull([(x,y,z) for x in (-.10,.10) for z in (-.10,.10) for y in (.972,1.11+.11*z+.035*x)],'CumTesta')
    for altura in (.29,.87):
        for signo in (-1,1):cajon(p,(signo*.096,altura,0),(.006,.084,.104),'CumDuramen')
    return p

if __name__=='__main__':
    modelos=[banco('Banco_Bajo'),banco('Banco_Medio',True),plataforma('Plataforma_De_Mensulas'),
        plataforma('Plataforma_De_Eco',True),pilar('Pilar_De_Pretil'),pilar('Pilar_Linterna',True),pendon(),
        barras('Valla_De_Camino',False),barras('Pasamano_De_Madera',True),rasero_de_mirador(),poste()]
    usados={m for p in modelos for m in p.mats};destino=ARTE/'referencia'/'paletas'/'Cumbres_Mobiliario.json'
    destino.parent.mkdir(parents=True,exist_ok=True)
    destino.write_text(json.dumps({m:PALETA[m] for m in sorted(usados)},indent=2)+'\n')
    termina(collection_name='Cumbres · Mobiliario y barandas',fondo=(.32,.35,.40))
