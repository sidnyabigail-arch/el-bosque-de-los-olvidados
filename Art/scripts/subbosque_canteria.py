"""Cantería del Subbosque, trazada con la cámara de 06-subbosque.png.

Blender -b --factory-startup -P Art/scripts/subbosque_canteria.py --
Art/Subbosque/canteria_v1.blend Art/Subbosque/fbx/Subbosque_Canteria.fbx
Para sus dos vistas por pieza, usar -- --vistas <blend> <carpeta>.
"""
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kit_formas import MATERIALS, bloque, piece, termina
from subbosque_arquitectura import UP, V, lin, prism, vistas_aisladas

def mundo(px,py,h):
    d=6400*(55.2-h)/(py+1950)
    return V(-3.483935+(px-768)*d/6400,h,-142.930677+d)


PIVOTES = {
    'Puente_De_Dos_Ojos': (649, 342, 1.4),
    'Puente_De_Dos_Ojos_Oriental': (649, 342, 1.4),
    'Puente_De_La_Cascada': (1288, 619, 2.4),
    'Fuente_Del_Manantial': (870, 795, 0),
}
# Transformaciones de los planos de alzado al centro de sus apoyos. El giro en
# el mundo se registra en el catálogo y se aplica en Unity, nunca al objeto.
APOYOS = {
    'Puente_De_Dos_Ojos': (-2.36111469, -5.36, 1.48615034, -19.88062348),
    'Puente_De_Dos_Ojos_Oriental': (2.25232263, -5.36, -.14997779, 51.17721635),
    'Puente_De_La_Cascada': (.63613, -6.36, .28741, 24.38969),
    'Fuente_Del_Manantial': (-.16498, 0, 1.10136, -9.34063),
}
PALETA = {
    'SB_Piedra': '7e6e92', 'SB_CalizaDeCanto':'9f8ca3', 'PizarraAzul':'655a82',
    'PiedraMalva':'71657f', 'PizarraNoche':'534769', 'MorteroArchivo':'564c64',
    'MusgoFrio':'6e7957', 'MusgoViejo':'80805d','SB_MusgoSeco':'ab9766',
    'HierroForja':'47394b', 'LatonArchivo':'bc8f53',
    'PetaloDeCueva':'d9dbe4', 'CristalMiel':'ffdb89', 'MaderaTallada':'694b48', 'AguaUmbria':'2f4a81', 'AguaCobalto':'436da9',
    'AguaCresta':'75b2e3', 'EspumaCascada':'c1dff6', 'HojasDeParra':'717956',
}
MATERIALS.update({name:tuple(min(1,lin(value[i:i+2])/.62) for i in (0,2,4))
                  for name,value in PALETA.items()})
MUR = ('PiedraMalva','PizarraAzul','PiedraMalva','SB_Piedra','MorteroArchivo')
ROSCAS = ('SB_Piedra','PiedraMalva','SB_Piedra','PizarraAzul','SB_CalizaDeCanto')


def front_face(p,pts,mat,normal):
    v1=pts[1]-pts[0]
    n=next((v1.cross(v-pts[0])for v in pts[2:] if v1.cross(v-pts[0]).length>.00000001),normal)
    ids=tuple(range(len(pts)))
    # Unity → Blender en kit_base refleja X. Orientar al exterior en su base.
    if n.dot(normal)>0:ids=tuple(reversed(ids))
    p.mesh(pts,[ids],mat,recalc=False)


class Fachada:
    """Alzado métrico: eje horizontal entre apoyos y eje vertical a plomo."""
    def __init__(self, name, p, izquierda, derecha, cota, seed):
        self.p=p
        dx,dy,dz,giro=APOYOS[name]
        self.org=mundo(*PIVOTES[name])+V(dx,dy,dz)
        rad=math.radians(giro); self.cos,self.sin=math.cos(rad),math.sin(rad)
        self.h=cota
        l_world=mundo(*izquierda,cota);r_world=mundo(*derecha,cota)
        self.l=self.local(l_world);self.r=self.local(r_world)
        self.a,self.b=izquierda,derecha
        self.rise=(derecha[1]-izquierda[1])/(derecha[0]-izquierda[0])
        self.vertical_mpp=((l_world.z+r_world.z)*.5+142.930677)/6400
        self.rng=random.Random(seed)
        axis=(self.r-self.l).normalized()
        self.ins=V(-axis.z,0,axis.x).normalized()
        if self.ins.z<0: self.ins=-self.ins

    def local(self,world):
        x,y,z=world-self.org
        return V(x*self.cos-z*self.sin,y,x*self.sin+z*self.cos)

    def world(self,local):
        x,y,z=local
        return self.org+V(x*self.cos+z*self.sin,y,-x*self.sin+z*self.cos)

    def at(self,x,y,prof=0):
        t=(x-self.a[0])/(self.b[0]-self.a[0])
        base=self.l.lerp(self.r,t)
        base.y+=(self.a[1]+self.rise*(x-self.a[0])-y)*self.vertical_mpp
        return base+self.ins*prof

    def top(self,x):
        (u,v),(r,s)=self.a,self.b
        return v+(x-u)*(s-v)/(r-u)

    def slab(self,poly,depth,material,recede=0,bevel=0):
        if len(poly)<3:return
        points=[self.at(x,y,recede)for x,y in poly]
        if bevel:
            center=sum(points,V(0,0,0))/len(points)
            face=[v+(center-v).normalized()*min(bevel,(center-v).length*.15)
                  for v in points]
            rim=[v+self.ins*bevel*.68 for v in points]
            back=[v+self.ins*depth for v in points]
            n=len(face)
            faces=[tuple(range(n)),tuple(reversed(range(2*n,3*n)))]
            for j in range(n):
                k=(j+1)%n
                faces.extend(((j,k,k+n,j+n),(j+n,k+n,k+2*n,j+2*n)))
            self.p.mesh(face+rim+back,faces,material)
        elif depth<.30 and recede>=0:
            # La cama común de mortero hace de fondo, el frente de cada
            # sillarejo queda en un plano distinto y evita caras soterradas.
            front_face(self.p,points,material,-self.ins)
        else:
            prism(self.p,points,self.ins*depth,material)

    def drape(self,x,y,count,length):
        """Musgo en la junta vertical, ancho cerca de la albardilla y disperso al pie."""
        rng=self.rng
        for k in range(count):
            t=(k+rng.random())/count
            u=x+.55*math.sin(6*t)+rng.uniform(-3,3)*(1-.62*t)
            v=y+t*length
            ww=rng.uniform(.6,2.0)*(1-.42*t);hh=ww*rng.uniform(.75,1.5)
            coords=[self.at(u-w*.86,v+z,-.035-rng.uniform(0,.01)) for w,z in
                    ((ww,0),(ww*.62,-hh*.80),(-ww*.30,-hh),(-ww,.1*hh),
                     (-ww*.40,hh),(ww*.69,hh*.68))]
            if k%3>0:coords=[coords[0],coords[2],coords[3],coords[5]]
            front_face(self.p,coords,rng.choice(('MusgoFrio','MusgoFrio','MusgoViejo','SB_MusgoSeco')),-self.ins)


class Ojo:
    def __init__(self,cx,py,r,w,ring=9,stones=13,bottom=454,tilt=0):
        self.x=cx;self.y=py;self.r=r;self.h=w;self.ring=ring;self.stones=stones
        self.bottom=bottom;self.tilt=tilt
    def spring(self,x):
        return self.y+self.tilt*(x-self.x)
    def point(self,t,extra=0):
        x=self.x+math.cos(t)*(self.r+extra)
        return x,self.spring(x)-math.sin(t)*(self.h+extra)
    def cielo(self,x):
        radius=self.r+self.ring
        d=(x-self.x)/radius
        return self.spring(x)-(self.h+self.ring)*math.sqrt(max(0,1-d*d))


def bloque_pano(f,left,right,y0,y1,o,material):
    # Los paños se interrumpen en el extradós; ninguna piedra esconde el vano.
    if right-left<.85:return
    runs=2 if o and right-left>9 else 1
    cols=[left+(right-left)*n/runs for n in range(runs+1)]
    if o:
        # Incluir cruces de la hilada y la curva donde el cielo corta sus esquinas.
        expanded=list(cols)
        for a,b in zip(cols,cols[1:]):
            for level in (y0,y1):
                da=o.cielo(a)-f.top(a)-level;db=o.cielo(b)-f.top(b)-level
                if da*db<0:
                    lo,hi=a,b
                    for _ in range(7):
                        mid=(lo+hi)*.5
                        if (o.cielo(mid)-f.top(mid)-level)*da>0:lo=mid
                        else:hi=mid
                    expanded.append((lo+hi)*.5)
        cols=sorted(expanded)
    q=[]
    for x in cols:
        top=f.top(x)+y0; bottom=min(f.top(x)+y1,o.cielo(x)) if o else f.top(x)+y1
        if bottom>=top-.06:q.append((x,top,max(top+.04,bottom)))
    if len(q)<2 or q[-1][0]-q[0][0]<.65:return
    coords=[(x,top)for x,top,_ in q]+[(x,bottom)for x,_,bottom in reversed(q)]
    f.slab(coords,.18,material,f.rng.uniform(.012,.026))


def cuerpo_del_puente(f, xmin, xmax, ojos, grosor):
    """La portada tallada y el muro opuesto comparten una bóveda.
    La solera de cada pila baja al basamento del canal; por los ojos se ve
    el siguiente tramo de agua. El revestimiento frontal se modela aparte.
    """
    tramos = {xmin, xmax}
    for ojo in ojos:
        for j in range(25):
            x, _ = ojo.point(math.pi*j/24)
            if xmin<x<xmax:
                tramos.add(x)
    tramos = sorted(tramos)
    piso = -3.96 - f.org.y

    def base(x):
        v = f.at(x, f.top(x), .075)
        v.y = piso
        return v

    def limite(x, ojo):
        if ojo is None:
            return base(x)
        u = max(-1, min(1, (x-ojo.x)/ojo.r))
        y = ojo.spring(x)-ojo.h*math.sqrt(max(0, 1-u*u))
        return f.at(x,y,.075)

    def tras(p):
        return p+f.ins*grosor

    def cierre_entre(p,q,normal,mat):
        front_face(f.p,[p,q,tras(q),tras(p)],mat,normal)

    for l,r in zip(tramos,tramos[1:]):
        mid = .5*(l+r)
        o = next((o for o in ojos if abs(mid-o.x)<o.r),None)
        a,b = limite(l,o),limite(r,o)
        tl,tr=f.at(l,f.top(l),.075),f.at(r,f.top(r),.075)
        # El remate del tablero lo aporta el constructor. Se retranquea el
        # techo cuatro centímetros para que no parpadee a ras de calzada.
        tl-=UP*.04
        tr-=UP*.04
        front_face(f.p,[tras(a),tras(b),tras(tr),tras(tl)],'PiedraMalva',f.ins)
        cierre_entre(tl,tr,UP,'PizarraAzul')
        if o:
            grado = (mid-o.x)/o.r
            hacia = -UP*math.sqrt(max(0,1-grado*grado))-(f.r-f.l).normalized()*grado
            cierre_entre(a,b,hacia,'PizarraNoche')
        else:
            front_face(f.p,[a,tl,tr,b],'MorteroArchivo',-f.ins)
            cierre_entre(a,b,-UP,'PizarraNoche')
    eje=(f.r-f.l).normalized()
    for ojo in ojos:
        for lado in (-1,1):
            x=ojo.x+lado*ojo.r
            if xmin<x<xmax:
                cierre_entre(base(x),limite(x,ojo),-lado*eje,'PizarraAzul')
        # Segunda rosca: una hilada real de dovelas en la embocadura posterior.
        for j in range(ojo.stones):
            a=(j+.022)*math.pi/ojo.stones
            b=(j+.978)*math.pi/ojo.stones
            perfil=[ojo.point(a),ojo.point(a,ojo.ring*.83),ojo.point(b,ojo.ring*.83),ojo.point(b)]
            verts=[tras(f.at(x,y,.075))+f.ins*.014 for x,y in perfil]
            material='SB_CalizaDeCanto' if j==ojo.stones//2 else ROSCAS[j%len(ROSCAS)]
            prism(f.p,verts,f.ins*.068,material)
    for x,normal in [(xmin,-eje),(xmax,eje)]:
        ojo=next((o for o in ojos if abs(x-o.x)<=o.r),None)
        cierre_entre(limite(x,ojo),f.at(x,f.top(x),.075),normal,'SB_Piedra')

    # Por debajo de la línea que se ve en la pintura, los pilares continúan
    # hasta el lecho. Las dos caras del zócalo y las testas tienen hiladas:
    # un mismo sillar de 0,46 × 0,23 m se lee también bajo la calzada.
    pix_m=(xmax-xmin)/(f.at(xmax,f.top(xmax)) - f.at(xmin,f.top(xmin))).length
    juntas=[xmin]+[e for o in ojos for e in (o.x-o.r,o.x+o.r) if xmin<e<xmax]+[xmax]
    juntas=sorted(juntas)
    for izq,der in zip(juntas,juntas[1:]):
        if any(abs((izq+der)*.5-o.x)<o.r for o in ojos):
            continue
        max_h=f.at((izq+der)*.5,max(o.bottom for o in ojos),.075).y-piso
        cursos=max(1,round(max_h/.235)); h=max_h/cursos
        for j in range(cursos):
            long=.46*pix_m
            marks=[izq]
            x=izq+long*(.50 if j%2 else 1)
            while x<der-.07*pix_m:
                marks.append(x);x+=long
            marks.append(der)
            for k,(l,r) in enumerate(zip(marks,marks[1:])):
                if (r-l)<.05*pix_m: continue
                pl,pr=base(l+.009*pix_m),base(r-.009*pix_m)
                for vec,normal in ((-f.ins*.012,-f.ins),(f.ins*(grosor+.012),f.ins)):
                    v1=pl+vec+UP*(j*h+.014);v2=pr+vec+UP*(j*h+.014)
                    coords=[v1,v2,v2+UP*(h-.022),v1+UP*(h-.022)]
                    front_face(f.p,coords,('PiedraMalva','PizarraAzul','SB_Piedra')[(j+2*k)%3],normal)
        for x,sign in ((izq,-1),(der,1)):
            if x!=xmin and x!=xmax: continue
            start=base(x)+eje*(sign*.012)
            alto_liso=f.at(x,f.top(x),.075).y-piso
            rows=round(alto_liso/.24);stride=alto_liso/rows
            for j in range(rows):
                span=0; ancho=.45 if j%2 else .23
                while span<grosor-.025:
                    nxt=min(grosor,span+ancho)
                    lo=start+f.ins*(span+.009)+UP*(j*stride+.011)
                    hi=start+f.ins*(nxt-.009)+UP*(j*stride+.011)
                    front_face(f.p,[lo,hi,hi+UP*(stride-.02),lo+UP*(stride-.02)],
                               ('PiedraMalva','PizarraAzul','SB_Piedra')[(j+int(span*4))%3],eje*sign)
                    span=nxt;ancho=.45

    # Hiladas traseras sobre los macizos. Cada sillar termina en el extradós
    # cuando una hilada cruza el hueco; deja legible la rosca del otro extremo.
    y=min(f.top(xmin),f.top(xmax))+4
    while y < max(o.bottom for o in ojos)+12:
        x=xmin
        while x < xmax-.6:
            right=min(xmax,x+f.rng.uniform(11,21))
            coords=[(x+.3,y+.3),(right-.32,y+.3),(right-.32,y+7.4),(x+.3,y+7.4)]
            def piedra(px,py):
                if py<=f.top(px)+1:return False
                for o in ojos:
                    u=(px-o.x)/(o.r+o.ring)
                    if abs(u)<=1 and py>=o.spring(px)-(o.h+o.ring)*math.sqrt(1-u*u):
                        return False
                return True
            if all(piedra(px,py) for px,py in coords):
                front_face(f.p,[tras(f.at(px,py,.086)) for px,py in coords],f.rng.choice(MUR),f.ins)
            x=right
        y+=7.9


def arcade(f,xmin,xmax,arches,bottom):
    rng=f.rng
    for ojo in arches: ojo.tilt=f.rise
    # Paramento por hiladas desfasadas con dos profundidades de junta.
    split=[xmin,xmax]
    for o in arches:split.extend((max(xmin,o.x-o.r-o.ring),min(xmax,o.x+o.r+o.ring)))
    split=sorted(set(x for x in split if xmin<=x<=xmax))
    # Cama de junta continua detrás de los sillares. Los tajos siguen el
    # extradós y dejan visibles los vanos desde ambos extremos del canal.
    for a,b in zip(split,split[1:]):
        ojo=next((o for o in arches if abs((a+b)*.5-o.x)<=o.r+o.ring),None)
        intervals=max(1,round((b-a)/5))
        for i in range(intervals):
            x=a+(b-a)*i/intervals;r=a+(b-a)*(i+1)/intervals
            va=ojo.cielo(x) if ojo else bottom
            vb=ojo.cielo(r) if ojo else bottom
            coords=[f.at(x,f.top(x),.048),f.at(r,f.top(r),.048),f.at(r,vb,.048),f.at(x,va,.048)]
            front_face(f.p,coords,'MorteroArchivo',-f.ins)
    yy=5.5; row=0
    while yy<bottom-min(f.top(xmin+(xmax-xmin)*k/16) for k in range(17)):
        ht=rng.uniform(8.1,11.7);x=xmin-rng.uniform(0,16)
        while x<xmax:
            x1=x+rng.uniform(12.8,20)
            for a,b in zip(split,split[1:]):
                lo=max(a,x+.38);hi=min(b,x1-.36)
                if hi<=lo:continue
                o=next((o for o in arches if abs((lo+hi)*.5-o.x)<=o.r+o.ring),None)
                bloque_pano(f,lo,hi,yy+.25,min(yy+ht-.42,bottom-f.top((lo+hi)/2)),o,
                            rng.choice(MUR if row<6 else ('PizarraAzul','PiedraMalva','PizarraNoche')))
            x=x1
        yy+=ht;row+=1
    for eye in arches:
        for i in range(eye.stones):
            a=math.pi*i/eye.stones+.0075;b=math.pi*(i+1)/eye.stones-.0075
            extra=eye.ring*(1.15 if i==eye.stones//2 else rng.uniform(.94,1.04))
            outline=[eye.point(a),eye.point(a,extra),eye.point(b,extra),eye.point(b)]
            material='SB_CalizaDeCanto' if i==eye.stones//2 else rng.choice(ROSCAS)
            f.slab(outline,.67,material,-.018,.021)
            pa,pb=f.at(*eye.point(a)),f.at(*eye.point(b))
            # Intradós retorna hacia el fondo del canal en tramos de cantería.
            verts=[pa+f.ins*.11,pb+f.ins*.11,pb+f.ins*.72,pa+f.ins*.72]
            # Lado del intradós que mira hacia el centro del vano.
            inward=f.at(eye.x,eye.y)-verts[0]
            front_face(f.p,verts,'PizarraNoche',inward)
        for side in (-1,1):
            x0=eye.x+side*eye.r
            x1=x0+side*eye.ring
            y=eye.spring(x0)
            while y<eye.bottom-1:
                row=min(eye.bottom,y+rng.uniform(8.9,13))
                f.slab([(x0,y+.40),(x1,y+.40),(x1,row-.35),(x0,row-.35)],.70,
                       rng.choice(ROSCAS[:-1]),-.014,.015)
                y=row
    # Coronamiento ceñido al cielo de los arcos. No incluye tablero ni pretil.
    x=xmin
    while x<xmax-.7:
        r=min(xmax,x+rng.uniform(13,23))
        f.slab([(x+.25,f.top(x)-.2),(r-.28,f.top(r)-.2),(r-.3,f.top(r)+5.45),(x+.26,f.top(x)+5.45)],
               .21,rng.choice(ROSCAS),-.041,.018)
        x=r
    cuerpo_del_puente(f,xmin,xmax,arches,1.50 if f.h<2 else 1.83)


def two_eyes():
    n='Puente_De_Dos_Ojos';p=piece(n)
    f=Fachada(n,p,(490,340),(647,320),1.4,288)
    arcade(f,490,647,[Ojo(501,394,21,17,5.5,9,434,-.07),Ojo(598,388,39,39,9,13,450,-.08)],451)
    # La rosca occidental encuadra una ventana miel al fondo del abrigo.
    # El hueco a su derecha y debajo sigue abierto al cauce.
    back=Fachada(n,p,(540,324),(621,312),1.4,77)
    eye=Ojo(565,403,6.8,8,2.9,7,423,-.03)
    outline=[eye.point(math.pi*i/12)for i in range(13)]
    outline.extend(((eye.x-eye.r,eye.bottom),(eye.x+eye.r,eye.bottom)))
    back.slab(outline,.21,'CristalMiel',-.01)
    for i in range(7):
        a=math.pi*i/7+.01;b=math.pi*(i+1)/7-.01
        back.slab([eye.point(a),eye.point(a,2.7),eye.point(b,2.7),eye.point(b)],.16,'SB_Piedra',-.08)
    for px in (558,572):
        back.slab([(px-1.1,402),(px+1.2,402),(px+1.2,423),(px-1.1,423)],.15,'SB_Piedra',-.075)
    for dx in (-2.3,2.3):
        back.slab([(565+dx-.4,396),(565+dx+.4,396),(565+dx+.4,422),(565+dx-.4,422)],.015,'MaderaTallada',-.11)
    for v in (404,415):
        back.slab([(558,v-.55),(572,v-.55),(572,v+.6),(558,v+.6)],.014,'MaderaTallada',-.11)
    back.slab([(554,423),(573,422),(575,424),(554,426)],.25,'SB_CalizaDeCanto',-.10)
    for x,y,c,l in ((526,346,36,37),(552,344,19,23),(642,332,47,45)):
        f.drape(x,y,c,l)
    n='Puente_De_Dos_Ojos_Oriental';p=piece(n)
    f=Fachada(n,p,(647,320),(791,385),1.4,580)
    arcade(f,647,791,[Ojo(700,423,37,33,8,13,456,.19)],456)
    for x,y,c,l in ((651,344,46,45),(754,382,24,43),(778,389,15,29)):
        f.drape(x,y,c,l)


def waterfall():
    n='Puente_De_La_Cascada';p=piece(n)
    f=Fachada(n,p,(1207,614),(1400,648),2.4,909)
    arcade(f,1207,1398,[Ojo(1266,699,45,47,10,13,752,.14)],751)
    for x,y,c,l in ((1220,626,31,28),(1334,640,75,57),(1360,653,33,31),(1378,654,27,35)):
        f.drape(x,y,c,l)


def captacion_trasera(f, coronacion, crest):
    """Arqueta maciza de captación detrás de la boca, con registro e hiladas a tizón."""
    rng=random.Random(834)
    extremo_izq,extremo_der=coronacion[0][0],coronacion[-1][0]
    def fondo(x):
        u=(x-extremo_izq)/(extremo_der-extremo_izq)
        return .37+.52*math.sin(math.pi*u)**.83
    def vertice(x,y,retranqueo=0):
        return f.at(x,y,fondo(x)+retranqueo)
    def piel(primera,segunda,material):
        n=len(primera)
        caras=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        caras += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        f.p.mesh(primera+segunda,caras,material)
    # El núcleo gira hacia las dos testas. Cada intervalo tiene su propia
    # solera y coronación, con espesor real también bajo las juntas de la piel.
    for (a,ya),(b,yb) in zip(coronacion,coronacion[1:]):
        traza=[(a,ya+.40),(b,yb+.40),(b,740),(a,740)]
        piel([f.at(x,y,.16) for x,y in traza],[vertice(x,y,-.033) for x,y in traza],'MorteroArchivo')
    piedras=('PiedraMalva','SB_Piedra','PizarraAzul','PiedraMalva','SB_CalizaDeCanto')
    # Sillares de 31–47 cm por 19–21 cm; alternar llagas con media pieza a
    # soga. Los hombros siguen la curva del muro al volver hacia la portada.
    for fila in range(8):
        base=740-fila*9.6
        x=extremo_izq-(fila%2)*8
        while x<extremo_der:
            fin=x+rng.uniform(15,22)
            a=max(x,extremo_izq)+.26;b=min(fin,extremo_der)-.26
            if b>a+.5:
                muestras=[a,(a+b)/2,b]
                paso=[(u,max(base-9.28,crest(u)+.18)) for u in muestras]
                paso=[(u,v) for u,v in paso if v<base-.45]
                if len(paso)>=2:
                    perfil=paso+[(u,base-.18) for u,_ in reversed(paso)]
                    centro_x=sum(u for u,_ in perfil)/len(perfil)
                    centro_y=sum(v for _,v in perfil)/len(perfil)
                    relieve=rng.uniform(.006,.025)
                    cara=[vertice(u+(centro_x-u)*.038,v+(centro_y-v)*.063,relieve)
                          for u,v in perfil]
                    canto=[vertice(u,v,relieve-.011) for u,v in perfil]
                    tronco=[vertice(u,v,-.046) for u,v in perfil]
                    mat=rng.choice(piedras)
                    piel(cara,canto,mat)
                    piel(canto,tronco,mat)
            x=fin
    # Las dos esquinas no terminan en un corte liso. Los tizones se meten
    # en profundidad desde el testero hasta el plano de las dovelas.
    for x,signo in ((extremo_izq,-1),(extremo_der,1)):
        for fila in range(2):
            y0=740-fila*9.55-.2;y1=max(crest(x)+.3,y0-9.10)
            for i in range(2):
                a=.162+i*.106;b=a+.103
                c=[f.at(x,y0,a),f.at(x,y0,b),f.at(x,y1,b),f.at(x,y1,a)]
                prism(f.p,c,(f.r-f.l).normalized()*(signo*.016),piedras[(i+fila)%len(piedras)])
    for i,((a,ya),(b,yb)) in enumerate(zip(coronacion,coronacion[1:])):
        l=a+.15;r=b-.15
        if r<=l: continue
        # Remates acuñados por debajo y con dos pendientes que escurren el agua.
        perfil=[f.at(l,crest(l),.18),f.at(r,crest(r),.18),
                vertice(r,crest(r)+.55,.02),vertice(l,crest(l)+.55,.02)]
        piel(perfil,[v+UP*.026 for v in perfil],piedras[(i+1)%len(piedras)])
    # Registro detrás del surtidor. El bastidor, las cinco pletinas y los
    # tiradores tienen espesor y dejan leer la piedra de fondo entre barras.
    x0,x1=872,893
    umbral,centro,radio=727,711,(x1-x0)/2
    cx=(x0+x1)/2
    arco=[(cx+radio*math.cos(math.pi*i/14),centro-radio*math.sin(math.pi*i/14)) for i in range(15)]
    contorno=[(x1,umbral)]+arco+[(x0,umbral)]
    prism(f.p,[vertice(x,y,.027) for x,y in contorno],f.ins*.012,'PizarraNoche')
    trayecto=[vertice(x,y,.063) for x,y in contorno+[contorno[0]]]
    f.p.sweep(trayecto,[.024]*len(trayecto),'SB_CalizaDeCanto',segments=5)
    for u in (-.68,-.34,0,.34,.68):
        x=cx+u*radio;techo=centro-radio*math.sqrt(1-u*u)
        ini=vertice(x,techo+.65,.060);fin=vertice(x,umbral-.65,.060)
        f.p.sweep([ini,fin],[.010,.011],'HierroForja',segments=6)
    for y in (716,723):
        f.p.sweep([vertice(x0+.7,y,.062),vertice(x1-.7,y,.062)],
                  [.013,.013],'HierroForja',segments=6)
    # Liquen asentado en las juntas: dos ondulaciones discretas que acompañan
    # las piedras del testero dejando su lectura y el acceso al registro.
    for x,y in ((836,721),(849,710),(856,698),(865,688),(902,683),(911,698),(920,712)):
        for j in range(rng.randint(3,5)):
            xx=x+rng.uniform(-3,3);yy=max(crest(xx)+.8,y+rng.uniform(-2.5,2.5))
            if yy>739:continue
            ancho=rng.uniform(1.0,2.4);alto=rng.uniform(.6,1.3)
            perfil=[(xx-ancho,yy),(xx-ancho*.45,yy-alto),(xx+ancho*.67,yy-alto*.65),
                    (xx+ancho,yy+.12),(xx+ancho*.3,yy+alto),(xx-ancho*.63,yy+alto*.72)]
            cara=[vertice(u,v,.029) for u,v in perfil]
            prism(f.p,cara,f.ins*.012,rng.choice(('MusgoViejo','MusgoFrio','SB_MusgoSeco')))


def piedra_arco_pilon(f):
    # El brocal se asienta en un contrafuerte escalonado de verdín.
    # La junta superior sube hasta la corona de la boca y cae hacia los hombros.
    coronacion=[(824,720),(832,710),(839,703),(844,692),(851,687),(856,678),
                (865,675),(870,669),(881,665),(891,665),(903,671),(910,678),
                (917,690),(922,704),(927,711),(935,719)]
    def crest(x):
        for (a,b),(c,d) in zip(coronacion,coronacion[1:]):
            if x<=c:return b+(d-b)*(x-a)/(c-a)
        return coronacion[-1][1]
    f.top=crest
    eye=Ojo(884,691,12,11.5,7.7,7,701,f.rise)
    captacion_trasera(f,coronacion,crest)
    rng=f.rng
    for row in range(8):
        y=664+9.75*row
        x=820-rng.uniform(0,17)
        while x<935:
            nxt=min(937,x+rng.uniform(10,15))
            cols=[max(824,min(935,x+(nxt-x)*k/5))for k in range(6)]
            pts=[]
            for u in cols:
                cap=max(y+.30,crest(u))
                if cap>=y+9.5 or u<=823.9 or u>935:continue
                if eye.x-13<=u<=eye.x+13 and y+5<701 and y+5>eye.cielo(u):continue
                if not pts or u-pts[-1][0]>.05:pts.append((u,cap))
            if len(pts)>=2 and pts[-1][0]-pts[0][0]>.8:
                polygon=pts+[(pts[-1][0],y+9.5),(pts[0][0],y+9.5)]
                f.slab(polygon,.17,rng.choice(('SB_Piedra','SB_Piedra','PiedraMalva','PizarraAzul')),rng.uniform(.008,.04))
            x=nxt+.48
    # Rosca con cada dovela calada y clave ligeramente salida.
    for i in range(7):
        a=math.pi*i/7+.012;b=math.pi*(i+1)/7-.012
        points=[eye.point(a),eye.point(a,8.2 if i==3 else 7.4),eye.point(b,8.2 if i==3 else 7.4),eye.point(b)]
        f.slab(points,.24,'SB_CalizaDeCanto' if i in (0,3,5) else 'SB_Piedra',-.045,.017)
    recess=[eye.point(math.pi*i/12) for i in range(13)]
    recess.extend([(eye.x-eye.r,eye.bottom),(eye.x+eye.r,eye.bottom)])
    f.slab(recess,.03,'PizarraNoche',.013)
    for x in range(837,930,5):
        y=crest(x)
        if 851<x<910 or rng.random()<.56:
            yy=rng.uniform(3,7);xx=rng.uniform(3,8)
            outline=[(x-xx*.48,y+1),(x-xx*.30,y-yy*.48),(x+xx*.15,y-yy*.72),
                     (x+xx*.62,y-yy*.5),(x+xx*.49,y+yy*.38),(x+xx*.17,y+yy*.66),
                     (x-xx*.32,y+yy*.46)]
            f.slab(outline,.14,rng.choice(('MusgoFrio','MusgoViejo','SB_MusgoSeco')),0,.0)
    # Bloques salientes de hombro atrapados debajo del musgo: dan cuerpo
    # al contrafuerte desde tres cuartos y no invaden el agua del pilón.
    for x,y,r,h in ((830,722,6,5),(837,704,6.2,9),(848,695,7.5,9),
                     (854,676,5.4,4),(911,686,7.3,7.2),(920,701,5.8,9),
                     (929,720,8,5.6)):
        profile=[(x-r,y+h*.7),(x-r*.89,y-h*.35),(x-r*.4,y-h),
                 (x+r*.2,y-h*1.15),(x+r*.86,y-h*.70),(x+r,y+h*.48),(x+r*.42,y+h)]
        f.slab(profile,.30,rng.choice(('SB_Piedra','PiedraMalva','SB_CalizaDeCanto')),-.091,.031)
    # Umbrías y media luna húmeda de la salida calada.
    rim=[f.at(*eye.point(math.pi*t/12),.14)for t in range(13)]
    f.p.sweep(rim,[.022]*len(rim),'PizarraAzul',segments=5)
    for x,y,c,l in ((840,707,15,22),(854,685,20,34),(871,668,23,16),(899,666,23,21),(919,699,14,30)):
        f.drape(x,y,c,l)


def fountain():
    n='Fuente_Del_Manantial';p=piece(n)
    f=Fachada(n,p,(826,665),(930,658),1.66,930)
    center=f.local(mundo(861,751,.42))
    piedra_arco_pilon(f)
    # Dos anillos de bloques con los cantos desconchados alrededor del zócalo.
    rng=random.Random(460)
    def site(a,r,h):
        return V(center.x+math.cos(a)*r,h,center.z+math.sin(a)*r)
    r=1.51
    for course,(height,hb,tiles) in enumerate(((.015,.235,16),(.24,.48,19))):
        for i in range(tiles):
            a=math.tau*(i+course*.47)/tiles+.0065;b=a+math.tau/tiles-.014
            rough=r+rng.uniform(-.035,.022);inner=rough-rng.uniform(.24,.31)
            h=hb+rng.uniform(-.023,.023)
            paths=[(a+.016,inner+.015),(a+.005,rough-.065),(a+.033,rough),
                   (b-.03,rough+.009),(b-.005,rough-.04),(b,inner+.025),(b-.025,inner-.015),(a+.038,inner)]
            low=[site(angle,rr,height) for angle,rr in paths]
            shoulder=[site(angle,rr,h-.034) for angle,rr in paths]
            cap=[site((a+b)*.5+(angle-(a+b)*.5)*.985,rr+(inner+.13-rr)*.10,h) for angle,rr in paths]
            color=rng.choice(('SB_Piedra','PiedraMalva','SB_CalizaDeCanto','SB_CalizaDeCanto'))
            k=len(low)
            # Las testas quedan a la vista desde la puerta, el nivel inferior y el
            # pasillo que bordea el pilón. Cada bloque lleva base, cara interna,
            # testas, chaflán y coronación aunque el agua baje de la mitad.
            anillo=low+shoulder+cap
            caras=[tuple(reversed(range(k))),tuple(range(2*k,3*k))]
            for j in range(k):
                n=(j+1)%k
                caras.extend([(j,n,n+k,j+k),(j+k,n+k,n+2*k,j+2*k)])
            p.mesh(anillo,caras,color)
    # La superficie es circular en planta. Unity anima las ondas a partir del punto de impacto.
    water=.346
    surface=[site(i*math.tau/50,1.30,water)for i in range(50)]
    front_face(p,surface,'AguaCobalto',UP)
    splash=f.local(mundo(875,746,water))
    # Flores blancas de la mampostería en ambos hombros, plantadas fuera del vaso.
    for sign in (-1,1):
        for i in range(4):
            a=(.55 if sign>0 else 2.56)+rng.uniform(-.24,.26)
            base=site(a,1.53+rng.random()*.15,.04)
            h=rng.uniform(.50,.83);tip=base+V(.04*sign,h,rng.uniform(-.06,.06))
            p.sweep([base,base.lerp(tip,.55)+V(.02,.01,0),tip],[.019,.017,.01],'HojasDeParra',segments=4)
            for j in range(4):
                t=j*math.tau/4+i;d=V(math.cos(t)*.08,.028,math.sin(t)*.06)
                across=V(-math.sin(t)*.038,.034,math.cos(t)*.032)
                v=[tip,tip+.43*d+across,tip+d+UP*.02,tip+.50*d-across]
                front_face(p,v,'PetaloDeCueva',UP)
            # Hojas anchas verde oliva junto a la piedra húmeda.
            for j in range(3):
                z=.09+.13*j; a=1.7*j+sign
                direction=V(.13*math.cos(a),.06,.12*math.sin(a))
                shoulder=V(-.045*math.sin(a),.03,.045*math.cos(a))
                at=base+UP*z
                front_face(p,[at,at+.48*direction+shoulder,at+direction,at+.48*direction-shoulder],'MusgoViejo',UP)
    mouth=f.world(f.at(887,688,.0))
    print('[caño] salida',tuple(round(i,4)for i in mouth),'impacto',tuple(round(i,4)for i in f.world(splash)))


def herrajes_y_pretiles():
    # Un tramo es una pieza editable. X recorre la calle, Z cruza el pretil;
    # la base se sitúa sobre la huella, también en el último escalón de un tramo.
    p=piece('Pretil_De_Canteria')
    bloque(p,(0,.067,0),(1.60,.134,.126),'MorteroArchivo',.009)
    juntas=(-.80,-.443,-.038,.364,.80)
    for j,(a,b) in enumerate(zip(juntas,juntas[1:])):
        bloque(p,((a+b)/2,.072,0),(b-a-.007,.136,.146),
               ('PiedraMalva','SB_Piedra','PizarraAzul','SB_Piedra')[j],.011)

    p=piece('Pilar_De_Pretil')
    bloque(p,(0,.033,0),(.190,.066,.210),'SB_CalizaDeCanto',.012)
    bloque(p,(0,.099,0),(.168,.070,.185),'PiedraMalva',.009)
    bloque(p,(0,.228,0),(.153,.191,.171),'SB_Piedra',.008)
    bloque(p,(0,.326,0),(.147,.011,.165),'MorteroArchivo',.002)
    bloque(p,(0,.417,0),(.154,.173,.171),'SB_Piedra',.008)
    bloque(p,(0,.516,0),(.177,.028,.193),'PiedraMalva',.005)

    p=piece('Remate_De_Pretil')
    bloque(p,(0,.014,0),(.197,.028,.207),'PiedraMalva',.005)
    bloque(p,(0,.043,0),(.240,.037,.250),'SB_CalizaDeCanto',.007)
    bloque(p,(0,.061,0),(.218,.008,.228),'SB_Piedra',.003)

    p=piece('Pasamanos_Con_Barrotes')
    bloque(p,(0,.336,0),(1.60,.068,.070),'HierroForja',.009)
    bloque(p,(0,.163,0),(1.60,.034,.039),'HierroForja',.004)
    for x in (-.4,0,.4):
        bloque(p,(x,.161,0),(.040,.322,.044),'HierroForja',.004)
        bloque(p,(x,.273,0),(.053,.025,.053),'PizarraNoche',.004)
        bloque(p,(x,.017,0),(.052,.034,.052),'PizarraNoche',.003)

    p=piece('Murete_De_Jamba')
    bloque(p,(0,.255,0),(.996,.51,.245),'MorteroArchivo',.006)
    for j,seams in enumerate(((-.5,-.14,.20,.5),(-.5,-.33,.06,.5),(-.5,-.07,.30,.5))):
        for k,(a,b) in enumerate(zip(seams,seams[1:])):
            bloque(p,((a+b)/2,.087+j*.169,0),(b-a-.006,.164,.265),
                   ('PiedraMalva','SB_Piedra','PizarraAzul','SB_CalizaDeCanto')[(j+k)%4],.011)
    bloque(p,(0,.538,0),(.995,.056,.282),'PiedraMalva',.006)
    for a,b in ((-.5,-.047),(-.043,.5)):
        bloque(p,((a+b)*.5,.603,0),(b-a,.074,.320),'SB_CalizaDeCanto',.012)


if __name__=='__main__':
    if '--vistas' in sys.argv:
        i=sys.argv.index('--vistas')
        vistas_aisladas(sys.argv[i+1],sys.argv[i+2])
    else:
        two_eyes();waterfall();fountain();herrajes_y_pretiles()
        termina(collection_name='SubbosqueCanteria',view='sur',fondo=(.17,.13,.22))
