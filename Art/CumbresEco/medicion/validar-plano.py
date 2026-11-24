"""Contrasta el plano de Cumbres con el inventario, el gálibo, la pendiente y el grafo de C08. No sustituye Play."""
from pathlib import Path
from collections import deque
import sys
import json
import math

root = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
datos = json.loads((root/'plano-datos.json').read_text())
cam = datos['camara']
ox, H, oz = (cam['posicion'][k] for k in 'xyz')
def proj(point):
    m = cam['f'] / (point['z']-oz)
    return 768 + (point['x']-ox)*m, cam['horizonte']+(H-point['y'])*m

def ids(rows): return [row['id'] for row in rows]
for nombre in ('piezas','colocaciones','terrazas','rutas','estaciones','cauce','cierres','barandas','contactos','hacesRaiz'):
    assert len(set(ids(datos[nombre]))) == len(datos[nombre]), f'ID repetido en {nombre}'
catalogo = {p['id']:p for p in datos['piezas']}
for pieza in catalogo.values():
    assert (root/'referencia'/pieza['pintura']['archivo']).exists(), pieza['id']
    assert min(pieza['tamano'].values()) > 0 and pieza['origen'] and pieza['montaje'], pieza['id']
for collection in ('colocaciones','estaciones','cauce'):
    for a in datos[collection]:
        u,v = proj(a['mundo'])
        assert math.hypot(u-a['pintura']['x'],v-a['pintura']['y']) < .07, (a['id'],u,v,a['pintura'])
        if collection=='colocaciones': assert a['pieza'] in catalogo
for t in datos['terrazas']:
    vs = [a['mundo'] for a in t['puntos']]
    area = sum(a['x']*b['z']-b['x']*a['z'] for a,b in zip(vs,vs[1:]+vs[:1]))*.5
    assert area < 0 and all(q['y']==t['cota'] for q in vs), t['id']
maxGrado=0
for row in datos['rutas']:
    assert row['ancho']>=1.60, row['id']
    pts=[q['mundo'] for q in row['puntos']];total=0;pendiente=0
    for a,b in zip(pts,pts[1:]):
        dx,dy,dz=(b[k]-a[k] for k in 'xyz')
        total+=math.hypot(dx,dy,dz)
        pendiente=max(pendiente,math.degrees(math.atan2(abs(dy),math.hypot(dx,dz))))
    assert abs(total-row['longitud'])<.008 and abs(pendiente-row['pendienteMax'])<.03, row['id']
    assert pendiente<45;maxGrado=max(maxGrado,pendiente)
saltos=[]
for a,b in zip(datos['cauce'],datos['cauce'][1:]):
    assert b['mundo']['y'] < a['mundo']['y']
    if b['tipo']=='caida':
        assert a['tipo']=='labio' and abs(a['mundo']['z']-b['mundo']['z'])<.008
        saltos.append(round(a['mundo']['y']-b['mundo']['y'],2))
assert len(saltos)==5
est={p['id']:p for p in datos['estaciones']}
for e in datos['conexiones']:assert e['desde'] in est and e['hasta'] in est
def accesibles(flags):
    q=deque(['inicio']);s={'inicio'}
    while q:
        a=q.popleft()
        for e in datos['conexiones']:
            b=e['desde'] if e['hasta']==a else e['hasta'] if e['desde']==a else None
            if b and b not in s and (not e['requiere'] or e['requiere'] in flags):s.add(b);q.append(b)
    return s
casos=[
 ([],['atril1','exterior'],['atril2','palanca']),
 (['campana1'],['atril2','usar_anilla','atajo'],['atril3','palanca']),
 (['campana1','campana2'],['atril3','paso3'],['palanca','puerta_de_nara']),
 (['campana1','campana2','campana3'],['palanca','usar_discos_oficio'],['quicio_torre','frente_hoja_de_nara']),
 (['campana1','campana2','campana3','palanca_desde_arriba'],['atajo','palanca'],['quicio_torre']),
 (['campana1','campana2','campana3','oficio_reconocido'],['quicio_torre','frente_hoja_de_nara'],[])]
for flags,yes,no in casos:
    actual=accesibles(flags);assert set(yes)<=actual and not set(no)&actual, (flags,actual)
for v in datos['contactos']:
    a=est[v['sitio']]['mundo'].copy();a['y']+=.425
    dis=math.dist([a[k] for k in 'xyz'],[v['mundo'][k] for k in 'xyz'])
    assert dis < v['alcance'],(v['id'],dis)
print(f"{len(catalogo)} piezas con recorte, {len(datos['colocaciones'])} colocaciones y {len(est)} estaciones. {len(datos['rutas'])} rutas de ancho mínimo 1,60 m; pendiente máxima {maxGrado:.2f}°. Cinco caídas {saltos} m. Seis estados narrativos y tres alcances de interacción comprobados.")

# Comprobar las uniones físicas independientemente del píxel de su pivote.
obj = {q['id']:q for q in datos['colocaciones']}
def local(relieve, punto):
    centro = obj[relieve]['mundo']
    ang = math.radians(obj[relieve]['giroY'])
    dx, dz = punto['x']-centro['x'], punto['z']-centro['z']
    return dx*math.cos(ang)-dz*math.sin(ang), punto['y']-centro['y'], dx*math.sin(ang)+dz*math.cos(ang)

anclajes = 0
for pared in ('Pared_De_Escalada','Pared_Del_Glifo','Pared_Del_Taller'):
    ficha = catalogo[pared]
    cara = ficha['fachada']
    corona = cara['coronacion']
    assert abs(cara['zFrente']-obj[pared]['mundo']['z']-cara['zLocal']) < .001
    for fijacion in cara['apoyos']:
        tabla = obj[fijacion['tabla']]
        _,y,z = local(pared,tabla['mundo'])
        assert 0 < .5*catalogo[tabla['pieza']]['tamano']['z']-(cara['zLocal']-z) < .12
        for perno in fijacion['mensulasLocal']:
            a,b = next((a,b) for a,b in zip(corona,corona[1:]) if a['xLocal']<=perno['x']<=b['xLocal'])
            t = (perno['x']-a['xLocal'])/(b['xLocal']-a['xLocal'])
            borde = a['yLocal']+(b['yLocal']-a['yLocal'])*t
            assert perno['y'] < borde-.08 and perno['y'] > -ficha['tamano']['y']*.5
            assert abs(perno['z']-cara['zLocal']) < .001
            anclajes += 1
assert anclajes==22

izq = local('Reja_Del_Atajo',obj['Hoja_Atajo_Izquierda']['mundo'])
der = local('Reja_Del_Atajo',obj['Hoja_Atajo_Derecha']['mundo'])
assert abs(izq[2]-der[2])<.01
borde_izq = izq[0]+catalogo['Hoja_Atajo_Izquierda']['tamano']['x']
borde_der = der[0]-catalogo['Hoja_Atajo_Derecha']['tamano']['x']
assert abs(borde_izq-borde_der)<.025

for n in range(1,4):
    nombre = 'Disco_Oficio_'+str(n)
    x, y, z = local('Torre_De_Nara',obj[nombre]['mundo'])
    assert z+catalogo[nombre]['tamano']['z']*.5 < -2.47
print('22 anclajes de ménsula con respaldo, dos hojas de atajo en el mismo plano y tres ruedas delante de la torre.')
