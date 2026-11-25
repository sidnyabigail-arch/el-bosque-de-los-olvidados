"""Macizos de escalada de la v3. El frente es un campo de roca, con un plano de anclaje por ménsula."""
import bisect
import json
import math
import random
from pathlib import Path

from kit_formas import Vector, piece


def esquisto_de_poniente(p, ficha, sitios, rng):
    """Afloramiento foliado: diaclasas oblicuas, flancos de erosión y diez huellas planas para los herrajes."""
    from mathutils.geometry import delaunay_2d_cdt

    frente=ficha["fachada"]["zLocal"]
    perfil=[(v["xLocal"],v["yLocal"]) for v in ficha["fachada"]["coronacion"]]
    apoyos=[(v["x"],v["y"]) for t in ficha["fachada"]["apoyos"] for v in t["mensulasLocal"]]
    # El corte superior sigue las cotas medidas. Los extremos se vuelven ladera y la raíz baja bajo la tierra.
    borde=[(-4.34,-4.55),(-3.72,-5.37),(-2.21,-5.65),(-.85,-5.38),(.36,-5.73),
           (1.67,-5.52),(3.03,-5.26),(3.98,-4.53),(4.35,-3.53),(4.16,-2.22),
           (4.33,-1.25),(4.39,-.45),(4.18,.42),(4.45,1.38),(4.44,2.26)]
    borde+=list(reversed(perfil))
    borde += [(-4.49,4.22),(-4.14,3.51),(-4.44,2.80),(-4.30,1.99),
              (-4.45,.84),(-4.11,-.03),(-4.27,-.84),(-4.34,-1.97),(-4.56,-3.26)]
    xy=[Vector(t) for t in borde]
    def dentro(x,y):
        return sum(1 for (a,b),(c,d) in zip(borde,borde[1:]+borde[:1])
                   if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a)%2==1
    fallas=(-4.5,-3.07,-1.91,-.55,1.13,2.87,4.42)
    def diaclasa(c,k,y):
        return (c+.184*y+.12*math.sin(.57*y+1.21*k)+.12*math.sin(.87*y+.37*c)
                +.14*math.tanh((y-1.12+.13*c)*3.1))
    def afloran(v):
        """Cada banda nace en la raíz y se disloca al cruzar la segunda fractura."""
        x,y=v
        dist,k=min((abs(x-diaclasa(c,k,y)),k) for k,c in enumerate(fallas))
        eje=x-.184*y-.105*math.sin(.80*y+.35*x)-.13*math.tanh((y-1.12+.13*x)*3.1)
        # Algunas juntas mueren en una veta y reaparecen más arriba; no hay surcos paralelos de extremo a extremo.
        continuidad=.63+.37*math.tanh(1.85*math.sin(.58*y+.91*k))
        hendidura=continuidad*math.exp(-(dist/(.16+.027*math.sin(1.01*k)))**2)
        junta_horizontal=math.exp(-((y-1.12+.13*x)/.11)**2)*.12
        retorno_lateral=.64*max(0,(abs(x)-3.64)/.83)**1.3
        precorte=frente-.13+.35*hendidura+junta_horizontal+retorno_lateral
        precorte+=.215*math.sin(2.12*eje+.47)+.096*math.cos(y*1.72+x*.53)
        if y < -2.4:precorte-=.29*min(1,(-y-2.4)/2.1)
        cerca=min(math.hypot(x-ax,y-ay) for ax,ay in apoyos)
        t=min(1,max(0,(cerca-.214)/.49));t=t*t*(3-2*t)
        return frente+.012+(precorte-frente-.012)*t,hendidura
    for j in range(14):
        for i in range(13):
            x=-4.28+(i+.44*(j%2)+rng.uniform(-.18,.18))*.691
            y=-5.31+(j+rng.uniform(-.21,.21))*.77
            if dentro(x,y):xy.append(Vector((x,y)))
    # Muestras a ambos labios y en el fondo del surco. Así la falla existe en el volumen y al trasluz.
    aristas=[]
    for k,c in enumerate(fallas):
        anterior={}
        for j in range(12):
            y=-5.0+(j+.18*k%1)*.82
            for u in (-.15,0,.15):
                x=diaclasa(c,k,y)+u
                if not dentro(x,y):
                    anterior.pop(u,None)
                    continue
                pos=Vector((x,y))
                it=len(xy);xy.append(pos)
                if u in anterior:
                    ant=anterior[u];v0=xy[ant];paso=pos-v0
                    def dist_herraje(a):
                        h=Vector(a)-v0
                        t=min(1,max(0,h.dot(paso)/paso.length_squared))
                        return (h-paso*t).length
                    if all(dist_herraje(a)>.29 for a in apoyos):aristas.append((ant,it))
                anterior[u]=it
    # Indicar al triangulador la huella plana real de cada ménsula. El centro y las cuatro esquinas
    # comparten Z. El resto de cada laja puede entrar o salir con libertad.
    L=len(borde)
    caras_entrada=[tuple(range(L))]
    for x,y in apoyos:
        i=len(xy)
        for dx,dy in ((-.148,-.120),(.148,-.120),(.148,.120),(-.148,.120),(0,0)):
            xy.append(Vector((x+dx,y+dy)))
        aristas.extend((i+j,i+(j+1)%4) for j in range(4))
    uv,_,frentes,_,_,_=delaunay_2d_cdt(xy,aristas,caras_entrada,2,.00001)
    v=[Vector((a,b,afloran((a,b))[0])) for a,b in uv]
    indices=[];col=[];facetas=[]
    def anade(vertices,mat,exterior):
        # El cambio de ejes del kit invierte la lateralidad. La triangulación del croquis
        # puede recorrer en el mismo orden el frente y el fondo, que miran en sentidos opuestos.
        a,b,c=(v[i] for i in vertices)
        if (b-a).cross(c-a).dot(exterior)>0:
            vertices=vertices[::-1]
        indices.append(tuple(vertices));col.append(mat)
    for celda in frentes:
        for j in range(1,len(celda)-1):
            cc=(celda[0],celda[j],celda[j+1])
            a,b,c=[v[i] for i in cc];medio=(a+b+c)/3
            normal=(b-a).cross(c-a).normalized()
            if normal.z>0:normal.negate()
            _,hendidura=afloran((medio.x,medio.y))
            if hendidura>.67:mat="CumRocaFalla"
            elif normal.x<-.39 or normal.y>.34:mat="CumRocaLuz" if math.sin(.85*medio.x-.46*medio.y)>.73 else "CumRoca"
            elif normal.x>.45:mat="CumRocaCara"
            else:mat="CumRoca" if math.cos(medio.x*2.28-medio.y*.43)>.18 else "CumRocaCara"
            anade(cc,mat,normal)
            facetas.append((a,b,c,normal,medio))
    borde_frontal=[min(range(len(uv)),key=lambda i:(uv[i]-Vector(q)).length_squared) for q in borde]
    per=borde_frontal
    origen=Vector((0,-.11,.10))
    # Cuatro secciones sucesivamente más profundas rematan las hombreras y la caída posterior.
    # Los planos se orientan conforme a su flanco y las crestas alcanzan el dorso del risco.
    for capa,(fx,fy,dz) in enumerate(((1.017,.982,.51),(.975,.928,1.68),(.84,.816,3.13),(.61,.64,4.04))):
        prof=[]
        for i,(x,y) in enumerate(borde):
            a=math.atan2(y,1.13*x)
            ond=.045*math.cos(3*a+capa*.72)+.032*math.sin(5*a-capa*.42)
            xx=x*(fx+ond)-.16*capa+.10*math.sin(2.3*a)
            yy=y*(fy+.033*math.cos(3*a-capa*.9))-.19*capa
            if y<-3:yy-=.25*capa
            zz=frente+dz+.255*math.sin(2*a+capa*.47)+.226*math.cos(5*a-capa*.64)
            prof.append(len(v));v.append(Vector((xx,yy,zz)))
        for j in range(L):
            h=(j+1)%L
            quad=(per[j],per[h],prof[h],prof[j])
            for cc in ((quad[0],quad[1],quad[3]),(quad[1],quad[2],quad[3])):
                a,b,c=[v[i] for i in cc];m=(a+b+c)/3;n=(b-a).cross(c-a).normalized()
                if n.dot(m-origen)<0:n.negate()
                mat="CumRocaLuz" if n.y>.48 and math.cos(j*.73+capa)>.04 else "CumRocaFalla" if n.y<-.33 else "CumRocaCara" if n.x>.38 else "CumRoca"
                anade(cc,mat,n);facetas.append((a,b,c,n,m))
        per=prof
    # Un dorso abombado con espinazos laterales. Cada diaclasa sale al hombro y se pierde por la ladera.
    reverso=dict(zip(borde_frontal,per))
    for i,(x,y) in enumerate(uv):
        if i in reverso:continue
        az=math.atan2(y,1.13*x);radio=min(1,max(abs(x)/4.50,abs(y+.24)/5.30))
        ond=.045*math.cos(3*az+2.16)+.032*math.sin(5*az-1.26)
        xx=x*(.61+ond)-.48+radio*.10*math.sin(2.3*az)
        yy=y*(.64+.033*math.cos(3*az-2.7))-.57
        if y<-3:yy-=.75
        zz=frente+4.04+radio*(.255*math.sin(2*az+1.41)+.226*math.cos(5*az-1.92))
        zz+=(1-radio)*(.96+.38*math.sin(.9*x-1.18*y))
        reverso[i]=len(v);v.append(Vector((xx,yy,zz)))
    for celda in frentes:
        for j in range(1,len(celda)-1):
            cc=tuple(reverso[i] for i in (celda[0],celda[j],celda[j+1]))
            a,b,c=[v[i] for i in cc];m=(a+b+c)/3
            anade(cc,"CumRocaCara" if math.cos(m.x*1.45-.69*m.y)>.47 else "CumRoca",Vector((0,0,1)))
    hechas=p.mesh([tuple(q) for q in v],indices,"CumRoca",smooth=True,recalc=False)
    for face,mat in zip(hechas,col):face.material_index=p.slot(mat)
    # Bajo las dos tablas oblicuas, una costilla de esquisto llega hasta la trasera real del
    # puntal occidental. Su huella es estrecha para que permanezca visible el pliegue lateral.
    ox,oy,oz=(sitios[ficha["id"]]["mundo"][k] for k in "xyz")
    for registro in ficha["fachada"]["apoyos"]:
        tabla=sitios[registro["tabla"]]
        if tabla["pieza"]!="Plataforma_De_Eco":continue
        a=math.radians(tabla["giroY"]);m=tabla["mundo"]
        # La placa vertical del FBX está a Z .438, mide .13 de fondo y se ancla a X ±.345 del ancho.
        costado=-2.07*.345
        xx=m["x"]-ox+costado*math.cos(a)+.503*math.sin(a)
        yy=m["y"]-oy-.64*.57
        zz=m["z"]-oz-costado*math.sin(a)+.503*math.cos(a)
        canto=((-1,-.70),(-.72,-1),(.55,-.95),(1,-.62),(.91,.68),(.41,1),(-.61,.92),(-.98,.55))
        perfiles=[];caras=[];tonos=[]
        for largo,alto,espesor in ((.077,.317,.155),(.069,.284,.035),(.050,.254,-.012)):
            perfiles += [(xx+u*largo,yy+w*alto,zz+espesor-u*largo*math.tan(a)) for u,w in canto]
        for capa in range(2):
            for i in range(8):
                j=(i+1)%8;k0=capa*8
                caras.append((k0+i,k0+j,k0+j+8,k0+i+8))
                tonos.append("CumRocaCara" if i in (0,1,6,7) else "CumRoca")
        caras.extend((tuple(range(7,-1,-1)),tuple(range(16,24))));tonos.extend(("CumRoca","CumRocaCara"))
        cc=p.mesh(perfiles,caras,"CumRoca")
        for f,mat in zip(cc,tonos):f.material_index=p.slot(mat)
    # En varios hombros de la coronación hay pasto corto y florecillas asentadas en las grietas.
    # Las repisas del reto permanecen libres. Se plantan en el propio triángulo inclinado de la roca.
    cubiertas=[(a,b,c,n,m) for a,b,c,n,m in facetas if n.y>.61 and m.y>2.30 and (b-a).cross(c-a).length>.29]
    rng.shuffle(cubiertas)
    from kit_formas import brizna, elipsoide
    for a,b,c,n,m in cubiertas[:14]:
        for j in range(3):
            u=rng.uniform(.12,.39);v2=rng.uniform(.16,.43);base=a+(b-a)*u+(c-a)*v2
            g=rng.uniform(.045,.145)
            az=rng.uniform(0,math.tau)
            direccion=(.35*math.cos(az),1,.35*math.sin(az))
            brizna(p,tuple(base),direccion,g,g*.145,"CumHojaFresca" if j==1 else "CumHoja",tuple(base-n*.08),arco=.21)
        if rng.random()<.41:
            base=m+n*.044
            elipsoide(p,tuple(base),(.044,.037,.048),"CumFlor",subdiv=1,liso=False)
    # Depósitos de mineral y costras de liquen sobre el plano exacto de la chapa. De lejos dejan
    # una cara gris con luz cálida en los resaltes; de cerca, los depósitos tienen borde irregular.
    for a,b,c,n,m in facetas:
        area=(b-a).cross(c-a).length*.5
        if area<.038 or n.y<-.25:continue
        techo=m.y>2.15 and n.y>.27
        mat=rng.choice(("CumHoja","CumLiquenOro","CumHojaFresca")) if techo else "CumCuarzo"
        if rng.random()>(.91 if techo else .22):continue
        punto=a*.38+b*.31+c*.31+n*.004
        muesca=[punto+(a-punto)*.38,punto+(b-punto)*.23,punto+(c-punto)*.31]
        if (muesca[1]-muesca[0]).cross(muesca[2]-muesca[0]).dot(n)>0:muesca.reverse()
        p.mesh([tuple(q) for q in muesca],[(0,1,2)],mat,recalc=False)
    return p


def esquisto_del_glifo(p, ficha, rng):
    """Frente trepable y dorso del farallón. Las cotas de los tres pares de anclajes son fijas."""
    from kit_formas import brizna

    f = ficha["fachada"]
    frente = f["zLocal"]
    base = -ficha["tamano"]["y"] * .5
    anclajes = [(q["x"], q["y"]) for tabla in f["apoyos"] for q in tabla["mensulasLocal"]]
    # Lectura del recorte: el paño central se hunde en una silla, las placas de la
    # derecha suben por detrás de la última tabla y su hombro cae hacia el pinar.
    corona = [(-3.70,1.03),(-3.50,1.61),(-3.21,1.76),(-3.05,2.30),(-2.48,2.39),
              (-2.34,2.19),(-1.73,2.12),(-1.50,1.94),(-.94,2.02),(-.79,2.37),
              (-.17,2.43),(.09,2.64),(.68,2.56),(.88,2.86),(1.47,2.93),
              (1.60,2.74),(2.04,2.85),(2.23,3.25),(2.62,3.41),(2.91,3.34),
              (3.01,2.89),(3.20,2.83),(3.34,2.15),(3.49,2.07),(3.70,1.30)]
    muestras = sorted({x for x,y in corona} | {x for x,y in anclajes})
    def cota(x):
        i = min(len(corona)-2, max(0,bisect.bisect_right(corona, (x,math.inf))-1))
        a,b = corona[i:i+2]
        return a[1] + (b[1]-a[1])*(x-a[0])/(b[0]-a[0])
    # Cada discontinuidad abre el canto de una placa. Se separan y reúnen a distintas
    # alturas. La distancia a los anclajes protege la huella plana bajo los herrajes.
    juntas = [(-3.04,.16),(-2.32,.20),(-1.48,.12),(-.78,.27),(.08,.10),
              (.87,.26),(1.60,.13),(2.23,.22),(3.06,.12)]
    franjas = sorted({0.,.09,.23,.39,.55,.73,.88,1.} |
                     {(y-base)/(cota(x)-base) for x,y in anclajes})
    def frente_rocoso(x, t):
        y = base+(cota(x)-base)*t
        ancho = min(1.,max(0.,(abs(x)-2.20)/1.50))
        lado = -1 if x<0 else 1
        distancia = min(math.hypot(x-a,y-b) for a,b in anclajes)
        proteccion = min(1.,max(0.,(distancia-.22)/.54))
        labio = max(amp*math.exp(-((x-j-.12*(1-t)*(y-1)-
                       .09*math.sin(y*.82+j))/.14)**2) for j,amp in juntas)
        ond = .15*math.sin(x*3.3-y*.45)+.08*math.cos(x*1.68+y*.92)
        # El pie sale de la ladera, la parte alta se retrae y dobla hacia el dorso.
        xx = x+lado*ancho*proteccion*((1-t)*.77-.15*t+.20*math.sin(4*t+x))
        zz = frente+.025+proteccion*(ond+labio+ancho**2*(.48+1.25*t)-
                                      .32*(1-t)**2)
        return Vector((xx,y,zz))

    vertices = []
    caras = []
    tintas = []
    def vertice(v):
        vertices.append(v)
        return len(vertices)-1
    def triangulo(indices, exterior, material):
        a,b,c = (vertices[i] for i in indices)
        if (b-a).cross(c-a).dot(Vector(exterior))>0:
            indices = tuple(reversed(indices))
        caras.append(indices)
        tintas.append(material)
    def banda(a,b,exterior,material):
        for j in range(len(a)-1):
            q = (a[j],a[j+1],b[j+1],b[j])
            tono = material(j) if callable(material) else material
            triangulo((q[0],q[1],q[3]),exterior,tono)
            triangulo((q[1],q[2],q[3]),exterior,tono)

    frontales = []
    for t in franjas:
        frontales.append([vertice(frente_rocoso(x,t)) for x in muestras])
    for j in range(len(franjas)-1):
        def tono_frente(i):
            v = vertices[frontales[j][i]]
            veta = math.sin(2.2*v.x-.26*v.y)+.36*math.sin(1.35*v.x+.65*v.y)
            return "CumRocaCara" if veta < -.81 else "CumRocaLuz" if veta > 1.06 else "CumRoca"
        banda(frontales[j],frontales[j+1],(0,0,-1),tono_frente)

    # La divisoria nace metro y medio por detrás de la pared. Cuatro quiebres
    # transversales le dan espesor y permiten que la silueta cambie al rodearla.
    techo = [frontales[-1]]
    for s in (.15,.33,.57,.78,1.):
        linea = []
        for i,x in enumerate(muestras):
            a = vertices[techo[0][i]]
            ancho = min(1.,max(0.,(abs(x)-2.2)/1.5))
            acarreo = math.sin(math.pi*s)
            xx = a.x*(1+.15*acarreo-.20*s)+.38*s
            cresta = (.51+.63*math.exp(-((x-2.1)/1.23)**2)+
                     .39*math.exp(-((x+2.3)/.81)**2)+.13*math.sin(3.0*x+.6))
            y = a.y+cresta*acarreo - s*s*(1.86+.34*math.sin(.82*x))
            z = a.z+s*(4.62+.61*math.sin(.79*x)+.30*math.cos(1.32*x)-.69*ancho)
            linea.append(vertice(Vector((xx,y,z))))
        banda(techo[-1],linea,(0,1,0),lambda i:"CumRocaCara" if s>.77 else
              "CumRoca" if math.cos(1.78*muestras[i]+3*s)>.21 else "CumRocaLuz")
        techo.append(linea)

    # Zapata y dos flancos comparten los vértices de cubierta. Los hombros son
    # pendientes en profundidad, incluso al mirar el macizo transversalmente.
    zocalo = frontales[0]
    for j in range(1,len(techo)):
        fila = []
        for idx in techo[j]:
            a = vertices[idx]
            fila.append(vertice(Vector((a.x*1.12, base-.24, a.z+.22))))
        banda(zocalo,fila,(0,-1,0),"CumRocaCara")
        for i,lado in ((0,-1),(-1,1)):
            if j == 1:
                # Abanico sobre el contorno articulado del frente.
                for abajo,arriba in zip(frontales,frontales[1:]):
                    triangulo((abajo[i],arriba[i],fila[i]),(lado,0,0),"CumRocaCara")
                triangulo((frontales[-1][i],techo[j][i],fila[i]),(lado,0,0),"CumRoca")
            else:
                banda([zocalo[i],techo[j-1][i]],[fila[i],techo[j][i]],(lado,0,0),"CumRoca")
        zocalo = fila
    banda(zocalo,techo[-1],(0,0,1),"CumRocaCara")

    fs = p.mesh([tuple(v) for v in vertices],caras,"CumRoca",recalc=False)
    for poligono,tono in zip(fs,tintas):
        poligono.material_index = p.slot(tono)
    # Pasto encamado en grietas concretas. Cada hoja nace en la superficie que se
    # renderiza y conserva su apoyo al acercarse desde el reverso del risco.
    for ids,tono in zip(caras,tintas):
        a,b,c = [vertices[i] for i in ids]
        normal = (c-a).cross(b-a).normalized()
        if normal.y<.79 or (b-a).cross(c-a).length<.12 or rng.random()>.20:
            continue
        for _ in range(rng.randint(2,4)):
            u = rng.uniform(.12,.34)
            v = rng.uniform(.16,.45)
            q = a+(b-a)*u+(c-a)*v
            brizna(p,tuple(q),(.26,.91,.18),rng.uniform(.06,.15),.018,
                   rng.choice(("CumHoja","CumHojaFresca")),tuple(q-normal*.11),arco=.25)
    return p


def fachada_roca(nombre, semilla):
    fichas = json.loads((Path(__file__).resolve().parents[1] / "CumbresEco/plano-datos.json").read_text())
    ficha = next(f for f in fichas["piezas"] if f["id"] == nombre)
    f = ficha["fachada"]
    rng = random.Random(semilla)
    p = piece(nombre)
    if nombre == "Pared_De_Escalada":
        return esquisto_de_poniente(p, ficha, {s["id"]:s for s in fichas["colocaciones"]}, rng)
    if nombre == "Pared_Del_Glifo":
        return esquisto_del_glifo(p,ficha,rng)
    perfil = f["coronacion"]
    borde = [(v["xLocal"], v["yLocal"]) for v in perfil]
    frente = f["zLocal"]
    fondo = ficha["tamano"]["z"]
    base = -ficha["tamano"]["y"] / 2
    apoyos = [(a["x"], a["y"]) for t in f["apoyos"] for a in t["mensulasLocal"]]
    tinta = ("CumRocaCara", "CumRoca", "CumRocaCara", "CumRocaFalla", "CumRoca", "CumRocaLuz")
    centro = (borde[0][0] + borde[-1][0]) / 2

    def cara(puntos, fuera, mat):
        # kit_formas.U cambia de lateralidad. Forzar el orden al modelar placas abiertas.
        a, b, c = map(Vector, puntos[:3])
        orden = list(range(len(puntos)))
        if (b-a).cross(c-a).dot(Vector(fuera)) > 0:
            orden.reverse()
        p.mesh(puntos, [orden], mat, recalc=False)

    def y_techo(x):
        i = max(0, min(len(borde)-2, bisect.bisect_right([v[0] for v in borde], x)-1))
        a, b = borde[i:i+2]
        t = max(0, min(1, (x-a[0])/(b[0]-a[0])))
        return a[1] * (1-t) + b[1] * t

    def z_roca(x, y):
        estria = x*.98 - y*.28
        entrante = .105 * math.sin(estria*4.1) + .12 * math.cos(estria*2.3 + y*.41)
        junto = min(math.hypot(x-a, y-b) for a,b in apoyos)
        # Rebajes para que el empotramiento de cada ménsula toque la cara del risco.
        return frente + .025 + min(1, max(0, (junto-.18)/.53)) * entrante

    # Insertar cada herraje en la retícula frontal; las estrías continúan detrás de los tablones.
    xs = {a[0] for a in borde}
    xs.update(x for x,y in apoyos)
    anchors = sorted(xs)
    for a,b in zip(anchors, anchors[1:]):
        pasos = math.ceil((b-a)/.61)
        for k in range(1,pasos):
            xs.add(a+(b-a)*k/pasos)
    xs = sorted(xs)
    franjas = sorted({0.,.13,.27,.46,.64,.81,.94,1., *(
        max(.001, min(.999, (ay-base) / (y_techo(ax)-base))) for ax,ay in apoyos)})
    pared = []
    trasera = []
    for i,x in enumerate(xs):
        columna = []
        dorso = []
        yt = y_techo(x)
        for j,t in enumerate(franjas):
            y = base + (yt-base)*t
            columna.append((x, y, z_roca(x,y)))
            # El dorso se afina arriba, sin forzar su silueta en planta.
            dz = (1.0 - .16*t - .065*math.cos(x*1.7+t)) * fondo
            dorso.append((centro+(x-centro)*(1-.085*t), y-.28*t, frente+dz))
        pared.append(columna)
        trasera.append(dorso)
    for i in range(len(xs)-1):
        for j in range(len(franjas)-1):
            a,b,c,d=pared[i][j],pared[i+1][j],pared[i+1][j+1],pared[i][j+1]
            x,y=(a[0]+c[0])/2,(a[1]+c[1])/2
            veta = math.sin(1.31*x-.41*y)+.55*math.sin(2.2*x-.54*y+.22)
            mat = tinta[0 if veta<-.78 else 3 if veta<-.47 else 5 if veta>.92 else 1]
            cara([a,b,c], (0,0,-1), mat)
            cara([a,c,d], (0,0,-1), mat)
            if j==0:
                cara([a,b,trasera[i+1][j],trasera[i][j]], (0,-1,0), "CumRocaFalla")
        # Trasera continua y hombro de granito arriba.
        cara([trasera[i][0],trasera[i+1][0],trasera[i+1][-1],trasera[i][-1]], (0,0,1),"CumRoca")
        a,b=pared[i][-1],pared[i+1][-1]
        c,d=trasera[i+1][-1],trasera[i][-1]
        cara([a,b,c], (0,1,0),"CumRocaLuz")
        cara([a,c,d], (0,1,0),"CumRoca" if i%3==0 else "CumRocaLuz")
    for i,normal in ((0,(-1,0,0)),(-1,(1,0,0))):
        for j in range(len(franjas)-1):
            cara([pared[i][j],trasera[i][j],trasera[i][j+1],pared[i][j+1]],normal,"CumRocaCara")

    # Fisuras naturales de dos grosores. Los cantos tostados aparecen en una cara de cada plano,
    # las grietas profundas nacen en el talud y se interrumpen en la siguiente veta.
    for j in range(22):
        x = rng.uniform(xs[0]+.22,xs[-1]-.65)
        y = rng.uniform(base+.18,y_techo(x)-.72)
        largo = rng.uniform(.43,1.48)
        dx = rng.uniform(.09,.34)
        puntos = []
        for k,desv in enumerate((0,-.035,.045,.01)):
            u=k/3
            xx=x+dx*u+desv
            yy=min(y_techo(xx)-.035,y+largo*u)
            puntos.append((xx,yy,z_roca(xx,yy)-.021))
        for k,(a,b) in enumerate(zip(puntos,puntos[1:])):
            ancho = (.011,.022,.013)[k]
            cara([(a[0]-ancho,a[1],a[2]),(a[0]+ancho,a[1],a[2]),
                  (b[0]+ancho,b[1],b[2]),(b[0]-ancho*.45,b[1],b[2])],(0,0,-1),
                 "CumRocaFalla")
            if k==1:
                cara([(a[0]+ancho,a[1],a[2]-.002),(a[0]+ancho+.014,a[1]+.014,a[2]-.004),
                      (b[0]+ancho+.006,b[1],b[2]-.003)],(0,0,-1),"CumCuarzo")

    # Costra tumbada sobre el borde superior y pequeñas gotas adheridas al frente.
    for j in range(54):
        x=rng.uniform(xs[0]+.09,xs[-1]-.23)
        y=y_techo(x)
        ancho=rng.uniform(.045,.18)
        alto=rng.uniform(.045,.37)*(1+.30*math.cos(x*2.4))
        mat=("CumLiquenOro","CumHoja","CumHojaFresca")[j%3]
        a,b,c=(x,y+.009,frente+.05),(x+ancho,y_techo(x+ancho)+.01,frente+.11),(x+.045,y+.01,frente+.30)
        cara([a,b,c],(0,1,0),mat)
        xx=x+.08
        z=z_roca(xx,y-.02)-.03
        cara([(xx-ancho*.5,y-.03,z),(xx+ancho*.43,y-.03,z),
              (xx+ancho*.35,y-alto*.72,z_roca(xx,y-alto*.72)-.025),
              (xx,y-alto,z_roca(xx,y-alto)-.03)],(0,0,-1),mat)
    return p


def pena_de_la_gruta():
    """Bloque de granito agujereado desde el frente. La última sección cierra la cámara en el interior."""
    p=piece("Pena_De_La_Gruta")
    rng=random.Random(5086)
    base=-.52
    muestras=23

    def cara(v, exterior, mat):
        orden=list(range(len(v)))
        a,b,c=map(Vector,v[:3])
        if (b-a).cross(c-a).dot(Vector(exterior))>0:
            orden.reverse()
        p.mesh(v,[orden],mat,recalc=False)

    def banda(a,b,exterior,colores):
        for j in range(len(a)-1):
            q=[a[j],a[j+1],b[j+1],b[j]]
            normal=exterior(j) if callable(exterior) else exterior
            c=colores[(j*11+j//3)%len(colores)]
            cara([q[0],q[1],q[2]],normal,c)
            cara([q[0],q[2],q[3]],normal,c)

    aros=[]
    for tramo in range(6):
        anillo=[]
        for j in range(muestras):
            t=j/(muestras-1)*math.pi
            co=math.cos(t)
            si=math.sin(t)
            # El dintel de piedra se apoya en la roca: la garganta se estrecha hacia el fondo.
            if tramo==0:
                x=co*1.46
                y=base+si*3.7
                z=2.34+si*.20
            elif tramo==1:
                x=co*(1.74+.07*math.sin(5*t))
                y=base+si*4.22
                z=1.0+.22*math.sin(3.1*t)
            elif tramo==2:
                x=co*(1.90+.07*math.sin(3*t))
                y=base+si*4.57
                z=-.15+.14*math.sin(5*t)
            elif tramo==3:
                x=co*(3.36+.27*math.sin(4*t))
                y=base+si*(5.85+.26*math.cos(3*t))
                z=.30+.47*math.cos(4*t)
            elif tramo==4:
                x=co*(4.82+.24*math.cos(t*2))
                y=base+si*(6.42+.51*math.cos(4*t))
                z=1.52+.53*math.sin(3*t)
            else:
                x=co*(3.94+.53*si)
                y=base+si*(4.56+.33*math.sin(4*t))
                z=4.32+.55*math.cos(3*t)
            anillo.append((x,y,z))
        aros.append(anillo)
    for k in (0,1):
        banda(aros[k],aros[k+1],lambda j:(-aros[k][j][0],-aros[k][j][1]-.3,-.05),
              ("CumRocaFalla","CumRocaCara","CumRocaFalla","CumRoca"))
    banda(aros[2],aros[3],(0,.03,-1),("CumRocaCara","CumRoca","CumRocaLuz","CumRocaCara"))
    banda(aros[3],aros[4],(0,1,-.4),("CumRoca","CumRocaLuz","CumRoca","CumRocaCara","CumRocaLuz"))
    banda(aros[4],aros[5],(0,1,.8),("CumRocaCara","CumRoca","CumRocaLuz","CumRocaFalla"))
    for aro,z,afuera,mat in ((aros[0],2.40,(0,0,-1),"CumRocaFalla"),(aros[-1],4.8,(0,0,1),"CumRocaCara")):
        for j in range(muestras-1):
            cara([(0,base,z),aro[j],aro[j+1]],afuera,mat)
    # Vientre y piso de la oquedad también son superficies de roca, visibles a la altura del gato.
    for k in range(len(aros)-1):
        cara([aros[k][0],aros[k][-1],aros[k+1][-1],aros[k+1][0]],(0,-1,0),"CumRocaFalla")
    for j in range(2,muestras-2):
        a=Vector(aros[3][j]);b=Vector(aros[4][j])
        iz=Vector(aros[3][j-1]);de=Vector(aros[3][j+1])
        for k in range(3):
            t=rng.uniform(.1,.9)
            orig=a.lerp(b,t);orig.y+=.02
            u=(de-iz).normalized()
            planta=[orig-u*.085,orig+Vector((.02,.012,-.065)),orig+u*.19,orig+Vector((-.015,.02,.135))]
            cara(list(map(tuple,planta)),(0,1,0),"CumLiquenOro" if k==1 else "CumHoja")
    return p
