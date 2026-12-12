"""Tramos independientes de la campaña. Ejecutar uno desde el inicio indicado por su descripción."""
import argparse
import time
from acciones import talk, use
from mando_ruta import buttons, control, state, walk

BIBLIOTECA = [(-15.4,3.1),(-13.2,2.4),(-9,1.1),(-7,4.8),(-6.3,6.6),(-9.6,12),(-12.6,17.5),(-14.6,23),(-18.2,25.1),(-22.6,26.4),(-26.4,27.2),(-30,29),(-33.2,30.7),(-37,31.4),(-41.5,33.2)]
TIMO = list(reversed(BIBLIOTECA[4:])) + [(-3.8,8.2),(2.8,8.2),(6.3,6.6),(10,11),(13.4,16.8),(16.8,22)]
ARCO = [(7,1),(6.3,6.6),(10,11),(13.4,16.8),(16.8,22),(21.5,24.6),(24.2,30),(24.8,36),(24.6,41),(23.6,44.2),(22.4,45.6),(18.2,45.6),(14,45.6),(11,48.3),(6,52.4),(4.5,54.7)]
CARPINTERIA = [(4.2,-4.2),(.55,-5.3),(-4.6,-5),(-9.8,-2.5),(-13.4,2.4),(-15.4,4)]
TALLER_MOSAICO = [(-10.02,6.97),(-7.94,8.69),(-5.61,8.22),(-3.72,5.93),(-1.88,3.71),(-.57,1.5)]
ANDEN = [(.03,-2.45),(.43,-3.76),(.83,-4.87),(1.41,-5.68),(1.62,-6.34),(1.77,-6.84),(2.16,-7.65),(2.82,-9.31)]

def path(points,radius=.65):
    for x,z in points:
        walk(x,z,radius)

def available(timeout=45):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        s=state()
        if not s['cutscene'] and not s['locked'] and not s['dialogue']:
            return
        if s['dialogue']:
            raise RuntimeError('El juego espera una respuesta: '+str(s['choices']))
        time.sleep(.25)
    raise TimeoutError('El juego mantiene el control: '+s['objective'])

def interact(identifier,hold=.52,choice=None):
    use(identifier,hold)
    deadline=time.monotonic()+(10 if "goodbye." in identifier or "speaker." in identifier else 2)
    while not state()["dialogue"] and time.monotonic()<deadline:
        time.sleep(.12)
    if state()['dialogue']:
        # Si surge una elección no documentada, conservarla para quien juega.
        talk(choice if choice is not None else '__decisión pendiente del jugador__')

def inspect(identifier):
    interact(identifier)
    deadline=time.monotonic()+5
    while time.monotonic()<deadline:
        if state()['mode'].lower()=='ins':break
        time.sleep(.12)
    else: raise RuntimeError('No abrió la inspección '+identifier)
    time.sleep(1.6)
    control('.16','Escape')
    time.sleep(.6)

def bridge_to_lira():
    s=state()
    if s["x"]>-39:
        nearest=min(range(len(BIBLIOTECA)),key=lambda i:(BIBLIOTECA[i][0]-s["x"])**2+(BIBLIOTECA[i][1]-s["z"])**2)
        path(BIBLIOTECA[nearest:])
    elif s["z"]<37.3 and s["x"]>-42:
        path([(-41.5,33.2)])
    path([(-44.72,35.28),(-42.81,37.19),(-41.58,38.42)],.34)
    interact('valdara.biblioteca.entrada')
    time.sleep(1.4)

def speakers(prefix,choice=None):
    interact(prefix+'.0',choice=choice)
    path(CARPINTERIA)
    interact(prefix+'.1',choice=choice)
    bridge_to_lira()
    interact(prefix+'.2',choice=choice)
    interact('valdara.biblioteca.salida');time.sleep(1.4)
    path(TIMO)
    interact(prefix+'.3',choice=choice)

def goodbyes():
    """Desde la entrada sur que devuelve el mirador. Visitar los cuatro puestos."""
    entrada=[(-4,-22),(-3.3,-18.4),(-3.2,-14.3),(-1.45,-9),(3,-5.2),(6.6,-2.7)]
    s=state()
    nearest=min(range(len(entrada)),key=lambda i:(entrada[i][0]-s["x"])**2+(entrada[i][1]-s["z"])**2)
    path(entrada[nearest:])
    speakers('valdara.crisis.goodbye')
    path([(14.8,23.9),(12.4,18.4),(10.7,12.4),(7.6,7.4),(5.6,3.6)])
    interact('valdara.crisis.detector.0')
    interact('valdara.crisis.name.0')
    print("Abrir el cuaderno > Lugares > La firma en la lista de mechas; volver a hablar con la vecina.")

def stay():
    """Desde la vecina después de leer la firma de Ciro en Lugares."""
    interact('valdara.crisis.name.0',choice='La firma en la lista de mechas')
    path([(5.4,-2.6),(3.5,-5.5),(-1.45,-9),(-2.8,-14.3)])
    if state()["z"]>-19:walk(-3.3,-22.5,2.1)
    interact('valdara.crisis.nara.0')
    if state()["z"]< -19:walk(-3.2,-14.3,1.7)
    path([(-2.8,-10.5),(0,-8.4),(2.3,-5.62)])
    interact('valdara.crisis.return.0')

def hall():
    """Después de las dos evacuaciones. Desde el puente sur al interior de la casa."""
    path([(-4,-22),(-3.3,-18.4),(-3.2,-14.3),(-2.8,-10.5),(0,-8.4),(-3.2,-5.2),(-5.3,-2.1),(-5,2.5)])
    interact('valdara.crisis.witnessbrumo.0')
    interact('valdara.crisis.enterhall.0');time.sleep(1.5)
    interact('valdara.crisis.inspectecho.0')
    inspect('valdara.crisis.surco_de_la_casa')
    use('valdara.crisis.dismissrefugees.0', .52)
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        screen = state()
        if screen['dialogue']:
            if screen['speaker'] != 'Eco de Brumo' or not screen['line'].startswith('Déjame quedarme'):
                raise RuntimeError('Diálogo inesperado tras la evacuación: ' + str((screen['speaker'], screen['line'])))
            talk('__decisión pendiente del jugador__')
            break
        time.sleep(.12)
    else:
        raise TimeoutError('El eco no pidió permanecer al salir los refugiados')
    interact('valdara.crisis.entercellar.0')
    print('En el sótano abre con zarpa las raíces de ambos conductos y toca R junto a cada conducto abierto.')

def well():
    """Desde el sótano con los conductos separados. Sostener la red y confirmar la transferencia."""
    interact('valdara.crisis.leavecellar.0');time.sleep(1.4)
    interact('valdara.crisis.leavehall.0');time.sleep(1.4)
    for i,name in enumerate(('Cambio','Memoria','Despedida')):
        interact('valdara.crisis.support.'+str(i),1.15,choice='Conectar el testimonio de '+name)
    interact('valdara.crisis.transfer.0',choice='Confirmar la transferencia')
    interact('valdara.pozo_hacia_subbosque')

def rescue():
    """Desde la llegada del pozo al Subbosque. Abrir ambos sentidos del atajo y comprobar las entregas."""
    for name in ('fijar_regreso','abrir_atajo','atajo_mercado','atajo_terraza','atajo_mercado','reparar_entrada'):
        interact('subbosque.'+name,1.8)
        time.sleep(1.6)
        if state()["context"] == "Menu":
            control(".18","Escape")
            time.sleep(.4)
    interact('subbosque.derivacion_refugio',1.8)
    interact('subbosque.reparar_entrada',1.8)
    interact('subbosque.voz_cuarto_contiguo')
    inspect('subbosque.leer_entregas')
    interact('subbosque.vivencia_pip_elio')
    interact('subbosque.cinta_salida')
    print('Acompañar a Pip y Elio acortando el paso si se quedan atrás. Elegir la cinta en el poste.')

def photo_road():
    """Desde el poste tras la decisión de la cinta hasta la calle de la fotografía."""
    interact('subbosque.atajo_mercado');time.sleep(1.5)
    path(reversed(TALLER_MOSAICO))
    print('Entrar por el hueco de la casa; leer la emulsión antes de cortar la raíz y contrastar la fotografía.')

def reliefs():
    """Desde la calle oeste tras cotejar la fotografía. Leer las tres placas y la orden reciente."""
    path([(-10.04,8.62),(-9.54,9.09),(-8.66,9.60),(-7.64,10.03),(-6.69,10.21)])
    for name in ('archivo_evacuacion','archivo_reparacion','archivo_despedida','orden_retencion'):
        inspect('subbosque.'+name)
    print('Subir al taller del campanario; mantener E sobre la mordaza y luego escuchar el registro independiente.')

def reader():
    """Desde la calle al salir del taller con el registro de Nara; seguir el puente hasta los tres atriles."""
    path(TALLER_MOSAICO)
    path(ANDEN,.35)
    for item in ('memoria','cambio','despedida'):
        interact('subbosque.colocar_testimonio_'+item,1.9)
    inspect('subbosque.filtro_identificado')
    interact('subbosque.copia_asamblea',1.9)
    time.sleep(1)
    available(100)
    path(reversed(ANDEN),.38)
    interact('subbosque.atajo_terraza');time.sleep(1.5)
    interact('subbosque.desde_pozo')

def assembly():
    """Desde el pozo de Valdara con la copia. Escuchar las cuatro decisiones y volver a la plaza."""
    interact('valdara.final.assembly.0')
    speakers('valdara.final.speaker','decides')
    path([(14.8,23.9),(12.4,18.4),(10.7,12.4),(7.6,7.4),(5.6,3.6)])
    interact('valdara.final.witness.0')
    interact('valdara.final.leave.0')
    interact('valdara.final.depart.0')

def north():
    """Desde Mora después del reparto. El arco norte está al otro lado del puente oriental."""
    path(ARCO)
    interact('valdara.salida_hacia_corazon')

def house():
    """Dentro de la casa falsa, junto a la cocina. Deshacer la copia con la campanilla real."""
    for target in ('kitchenwindow','kitchencups','falsebell'):
        interact('corazon.final.'+target+'.0')
    control('.23','r')
    print('Al recobrar el control, volver a entrar en el anillo desde el círculo para liberar las tres ligaduras.')

def seal():
    """Tras la renuncia. Encajar los tres principios junto al árbol y tocar la campanilla."""
    for i in range(3):
        interact('corazon.final.principle.'+str(i))
    from acciones import focus
    focus('corazon.final.lastseal.0')
    control('.23','r')
    time.sleep(1)
    available(100)
    print('Salida por el sendero sur al poste corazon.desde_valdara. Valdara continúa con el amanecer.')

def lamp_table():
    """Desde la mesa de preparación. Preparar el puente nordeste, sujetar la mecha y confirmar la evacuación."""
    interact('valdara.crisis.lampplan.0',choice='puente nordeste')
    interact('valdara.crisis.repairlamp.0',hold=1.6)
    interact('valdara.crisis.upgrade.0',choice='Reservas de aceite y caldos')
    interact('valdara.crisis.defend.0',choice='Confirmar el reparto')

def bridge_east():
    """Tras confirmar el puente nordeste. Encender el farol para iniciar su defensa."""
    path([(5.3,-4.7),(6.9,-1.8)]+ARCO[:11])
    # Al pisar la cabecera arranca la Corteza; conservar el movimiento hasta la lámpara.
    from acciones import step
    for _ in range(20):
        s=state()
        if s.get("combat"):
            import subprocess,sys
            from mando_ruta import root
            subprocess.run([sys.executable,str(root/"combate.py")],check=True)
            s=state()
        lamp=next(c for c in s["contacts"] if c["id"]=="valdara.crisis.bridgelamp.1")
        dx,dz=lamp["x"]-s["x"],lamp["z"]-s["z"]
        if dx*dx+dz*dz<2:break
        step(dx,dz,.42)
    interact('valdara.crisis.bridgelamp.1',1.15)
    print('Encendido el farol. Desarmar la Corteza de la cabecera con zarpa y un pulso R durante su aviso.')

def bridge_south():
    """Junto al farol nordeste tras desarmar la Corteza. Dar la señal y regresar hasta el puente sur."""
    interact('valdara.crisis.escort.1')
    time.sleep(3)
    path(list(reversed(ARCO[:12]))+[(6.9,-1.8),(5.3,-4.7),(3,-6),(0,-8.4),(-2.8,-10.5),(-3.2,-14.3),(-3.3,-18.4),(-4,-22)])
    interact('valdara.crisis.bridgelamp.0',1.15)
    print('Desarmar la Corteza del puente sur y dar la señal en valdara.crisis.escort.0.')

def clearing(index):
    """Desde el refugio del claro correspondiente. Escuchar el aviso antes de abrir el encuentro."""
    prefix='corazon.final.'
    for action in ('refuge','defences','encounter'):
        interact(prefix+action+'.'+str(index))
    print('La raíz señala el conducto. Abrir con zarpa, apartarse en los avisos y aplicar R al punto expuesto.')

def clear_first():
    """En el refugio del primer claro."""
    clearing(0)

def clear_second():
    """En el refugio del segundo claro."""
    clearing(1)

def return_to_valdara():
    """Junto al poste del sendero sur del Corazón una vez restaurado el pacto."""
    interact('corazon.desde_valdara')
    print('Esperar al amanecer. Primero reparar el cierre de la cabaña; después escribir y entregar la carta.')

ROUTES={'c09-despedidas':('Valdara',goodbyes),'c09-ciro':('Valdara',stay),
        'c10-mesa':('Valdara',lamp_table),'c10-puente-nordeste':('Valdara',bridge_east),
        'c10-puente-sur':('Valdara',bridge_south),'c10-casa':('Valdara',hall),'c10-pozo':('Valdara',well),
        'c11-refugio':('Subbosque',rescue),'c11-calle-oeste':('Subbosque',photo_road),
        'c11-relieves':('Subbosque',reliefs),'c11-lector':('Subbosque',reader),
        'c12-asamblea':('Valdara',assembly),'c12-arco':('Valdara',north),
        'c12-claro-1':('CorazonBlanco',clear_first),'c12-claro-2':('CorazonBlanco',clear_second),
        'c13-salida':('CorazonBlanco',return_to_valdara),'c13-casa':('CorazonBlanco',house),'c13-pacto':('CorazonBlanco',seal)}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tramo',choices=list(ROUTES)+['listar'])
    args=parser.parse_args()
    if args.tramo=='listar':
        for key,(scene,fn) in ROUTES.items(): print(key,scene,fn.__doc__)
    else:
        scene,fn=ROUTES[args.tramo]
        if state()['scene']!=scene: raise SystemExit('La ruta empieza en '+scene)
        print(fn.__doc__,flush=True)
        try: fn()
        finally: buttons(set())
