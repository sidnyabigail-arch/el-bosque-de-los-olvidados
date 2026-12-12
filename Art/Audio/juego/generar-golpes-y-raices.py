#!/usr/bin/env python3
"""Foley original. Python 3 sin paquetes, sin audio externo ni cambios de escena.
La raíz de salida es obligatoria. Se puede regenerar en un directorio temporal vacío.
El generador de audio no reescribe el banco ni los metadatos de Unity.
"""
import argparse
from array import array
from hashlib import sha256
from math import cos, exp, pi, sin, sqrt, tanh
from pathlib import Path
from random import Random
import sys
import wave

HZ = 44100


def write(path, samples):
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = array('h', (round(x * 32767) for x in samples))
    if sys.byteorder != 'little':
        pcm.byteswap()
    with wave.open(str(path), 'wb') as out:
        out.setparams((1, 2, HZ, 0, 'NONE', ''))
        out.writeframes(pcm.tobytes())


class Sound:
    """Ruido excitado en bandas y filtrado por la madera, aire o tierra.
    Cada veta recibe una excitación propia. Ningún oscilador tonal.
    """
    def __init__(self, name, duration):
        self.name = name
        self.x = [0.] * round(duration * HZ)
        self.r = Random(int(sha256(('valdara-v2:' + name).encode()).hexdigest(), 16))

    def band(self, at, length, gain, hz, q, attack, decay, end=None):
        # Filtro de banda RBJ. Normalizar la excitación antes de aplicarle la
        # envolvente conserva los acentos pequeños entre un grano y el siguiente.
        n = round(length * HZ)
        start = round(at * HZ)
        y1 = y2 = z1 = z2 = 0.
        wavelet = []
        rnd = self.r.random
        step = ((end or hz) / hz) ** (1 / n)
        omega = 2 * pi * hz / HZ
        for i in range(n):
            if not i or end:
                alpha = sin(omega) / (2 * q)
                b = alpha / (1 + alpha)
                f = 2 * cos(omega) / (1 + alpha)
                g = (1 - alpha) / (1 + alpha)
                omega *= step
            z = 2 * rnd() - 1
            y = b * (z - z2) + f * y1 - g * y2
            z2, z1, y2, y1 = z1, z, y1, y
            wavelet.append(y)
        amp = gain / sqrt(sum(v*v for v in wavelet) / n)
        rise = 1 / (HZ * attack)
        fall = 1 / (HZ * decay)
        last = 1 / min(.020 * HZ, n * .21)
        for i in range(min(n, len(self.x) - start)):
            env = (1 - exp(-i * rise)) * exp(-i * fall) * min(1., (n-i-1)*last)
            self.x[start + i] += wavelet[i] * env * amp

    def grains(self, at, span, gain, count, low=500, high=4400, reverse=False):
        # Golpes irregulares de astillas, tierra y hojas, con cola más oscura.
        for _ in range(count):
            u = self.r.random() ** 1.7
            p = (1-u) if reverse else u
            hz = low * (high / low) ** self.r.random()
            d = self.r.uniform(.004, .019)
            self.band(at + span*p, d*4, gain * (1-u)**.75 * self.r.uniform(.24, 1.),
                      hz, self.r.uniform(.62, 2.3), .00055, d, .76 * hz)

    def wood(self, at, power, size=1., soft=False):
        # Palma y dos nudillos en contacto en menos de 5 ms. El panel, el
        # bastidor y la cámara de aire tienen resonancias inarmónicas cortas.
        r = self.r.uniform
        for hz, level, q, decay in [(102,.52,4,.052), (183,1,7.2,.043),
                                     (316,.77,9,.033), (483,.62,7,.024),
                                     (773,.34,5,.015), (1235,.28,3,.009)]:
            self.band(at + r(.0005,.0038), decay*5.4, power*level*r(.86,1.12),
                      hz*size*r(.96,1.04), q, .0016 if soft else .00072, decay)
        self.band(at, .031, power*(.22 if soft else .53), 1850*size, .64, .00044, .0045, 960)
        self.band(at+.0038, .029, power*.32, 765*size, 1.2, .0008, .007)

    def air(self, at, length, gain, rising=False):
        # Corriente ancha, con fricción de hojas en el borde.
        for f0, f1, amp in [(690,185,1.), (1640,530,.58), (3440,1890,.16)]:
            a, b = (f1,f0) if rising else (f0,f1)
            self.band(at, length, gain*amp, a, .8, length*.16, length*.38, b)

    def earth(self, at, length, gain, up=False):
        for freq, amp in [(88,1.), (176,.59), (346,.35)]:
            f, g = (freq*.7, freq*1.55) if up else (freq*1.4, freq*.7)
            self.band(at, length, amp*gain, f, .92, length*.088, length*.37, g)

    def snap(self, at, power, size=1.):
        self.wood(at,power,size)
        self.grains(at+.002, .058, power*.85, 9, 720, 4750)
        self.band(at+.004,.101,power*.46,1450,1.5,.0012,.017,475)

    def render(self, peak=.78, drive=2.05, room=False):
        # Reflexiones iniciales, sin repetir el golpe ni añadir cola metálica.
        if room:
            dry = self.x.copy()
            for ms, k in [(9.6,.151),(14.1,-.103),(22.7,.121),(36.1,.078),(50.5,-.043),(83,.033)]:
                n = round(ms*.001*HZ)
                for i in range(n,len(self.x)):
                    self.x[i] += k*dry[i-n]
        x0 = y0 = 0.
        hp = exp(-2*pi*42/HZ)
        for i, x in enumerate(self.x):
            y0 = hp*(y0+x-x0)
            x0 = x
            self.x[i] = y0*min(1., i/25., (len(self.x)-1-i)/(HZ*.021))
        top = max(map(abs,self.x))
        # Quitar el pequeño desplazamiento de continua de la curva de saturación.
        # La retirada de la media respeta el ataque y la salida a cero.
        data = [tanh(v*drive/top)*peak/tanh(drive) for v in self.x]
        weights = [min(1., i/120, (len(data)-i-1)/375) for i in range(len(data))]
        dc = sum(data) / sum(weights)
        return [v-dc*w for v,w in zip(data,weights)]


def knocks():
    # Lecho: una sola llamada. BedPerformance aporta los tres tiempos y la dinámica.
    s = Sound('Llamada',.354)
    s.wood(.001,1.,.94,True)
    s.band(.006,.248,.32,155,2,.004,.052)
    s.grains(.011,.060,.09,6,430,1180)
    yield s.name,s.render(.822,2.75,True)
    # Exterior: un único PlayAt, tres contactos diferentes. Duración disponible 850 ms.
    s = Sound('llamada_pip',.804)
    for at, force, size in [(.003,.77,1.17),(.182,.93,1.12),(.432,1.07,1.05)]:
        s.wood(at,force,size,False)
        s.band(at+.006,.184,.25*force,249,2.4,.0025,.045)
        s.grains(at+.010,.04,.092*force,6,700,1900)
    yield s.name,s.render(.825,2.38)


def forest(name, role, duration, scale=1.):
    s = Sound(name,duration)
    if role == 'emerge':
        s.earth(.005,.73,.88,True)
        s.grains(.009,.65,.63,49,280,3500)
        s.snap(.049,.51,.62*scale)
        s.snap(.201,.39,.85*scale)
        s.air(.12,.68,.56,True)
        s.grains(.315,.53,.32,30,450,2500)
    elif role == 'windup':
        s.air(.002,.53,.72,True)
        s.earth(.044,.48,.48,True)
        s.grains(.022,.30,.47,19,350,2620,True)
        s.snap(.051,.23,1.12*scale)
        s.snap(.315,.38,.78*scale)
    elif role == 'roots':
        s.earth(.001,.48,1.24)
        s.snap(.004,.80,.84*scale)
        s.snap(.063,.49,.96*scale)
        s.snap(.168,.28,1.25*scale)
        s.grains(.002,.35,.76,33,360,3700)
        s.air(.026,.37,.48)
    elif role == 'sweep':
        s.air(.001,.352,1.07)
        s.band(.030,.23,.47,140,.92,.021,.088,92)
        s.grains(.050,.156,.33,16,510,3560)
        s.wood(.114,.35,.68*scale)
    elif role == 'hit':
        s.snap(.002,.70,.99*scale)
        s.earth(.005,.168,.53)
        s.grains(.034,.139,.32,12,660,2860)
    elif role == 'fall':
        s.air(.005,.302,.42)
        s.earth(.023,.59,.94)
        s.snap(.048,.82,.59*scale)
        s.snap(.228,.42,.79*scale)
        s.wood(.487,.25,.94*scale)
        s.grains(.059,.865,.62,44,298,3200)
        s.grains(.61,.50,.19,15,370,2400)
    elif role == 'stun':
        s.wood(.003,.43,1.24*scale,True)
        s.air(.023,.33,.55)
        s.grains(.033,.19,.45,14,550,3200)
    elif role == 'seal':
        s.air(.001,.476,.53)
        s.grains(.006,.268,.19,24,1080,3900)
        s.band(.066,.278,.21,679,2,.011,.047,233)
    elif role == 'sink':
        s.earth(.018,1.19,.69)
        s.grains(.011,.91,.29,60,170,1720)
        s.air(.065,1.01,.34)
        s.grains(.52,.67,.18,22,245,1340)
    else:
        raise ValueError(role)
    peak = {'seal':.53,'stun':.63,'windup':.64,'emerge':.67,
            'fall':.71,'sink':.56,'sweep':.68}.get(role,.75)
    return name,s.render(peak,2.65 if role == 'hit' else 2.06)


def guardian(role, warning, seconds):
    key = 'conservador_' + role + ('_aviso' if warning else '_salida' if role == 'embate' else '_golpe')
    s = Sound(key,seconds)
    # Conservador: mantener duraciones y gestos distintos sin notas electrónicas.
    if role == 'irrupcion':
        if warning:
            for at, size in [(.002,.69),(.119,.94),(.248,1.2)]:
                s.snap(at,.54,size)
            s.earth(.004,.384,.40,True)
        else:
            s.earth(.001,.499,1.18)
            s.snap(.002,.90,.59)
            s.snap(.098,.59,.80)
            s.grains(.005,.38,.64,37,322,3200)
    elif role == 'barrido':
        s.air(.001,.452 if warning else .35,1.2,warning)
        s.grains(.025,.274,.32,18,570,3500,warning)
        if not warning:
            s.snap(.075,.56,.92)
    elif role == 'cerco':
        for at in ([.005,.294] if warning else [.002,.108,.207,.333]):
            s.wood(at,.56,.70 if warning else .85)
            s.grains(at+.002,.13,.51,19,270,2950)
        s.air(.003,.534,.47,warning)
    elif role == 'embate':
        s.earth(.003,.488,1.34,warning)
        s.air(.023,.438,.77,warning)
        s.grains(.012,.294,.42,26,261,2013,warning)
        if not warning:
            s.snap(.032,.64,.64)
    return key,s.render(.68 if warning else .76,2.25)


def sounds():
    yield from knocks()
    for name, role, seconds in [
        ('corteza_emerge','emerge',.91),('corteza_aviso','windup',.567),
        ('corteza_raices','roots',.51),('corteza_barrido','sweep',.382),
        ('corteza_cae','fall',1.21)]:
        yield forest(name,role,seconds)
        yield forest(name+'_02',role,seconds,1.12)
    for name,role,seconds in [
        ('corteza_aturdida','stun',.37),('corteza_sello_apaga','seal',.5),
        ('corteza_se_hunde','sink',1.295)]:
        yield forest(name,role,seconds)
    for i in range(1,4):
        yield forest(f'corteza_recibe_{i:02}','hit',.268,.83+.127*i)
    for role, a, b in [('irrupcion',.49,.57),('barrido',.50,.46),('cerco',.61,.66),('embate',.52,.58)]:
        yield guardian(role,True,a)
        yield guardian(role,False,b)


# Compensaciones en dB sobre el pico de cada render. EBU R128 M, ventana
# de 400 ms. El soplo acompaña al impacto y el sello acompaña a la caída.
def trim(name):
    if name.startswith('conservador_'):
        return {'barrido':(-7.5,-5.), 'cerco':(-5.8,-6.9),
                'embate':(-7.2,-3.5),'irrupcion':(-6.1,-4.4)
                }[name.split('_')[1]][0 if name.endswith('aviso') else 1]
    for prefix, db in [('corteza_aviso',-7.4),('corteza_emerge',-5.9),
            ('corteza_aturdida',-6.3),('corteza_barrido',-4.6),
            ('corteza_raices',-3.2),('corteza_cae',-5.3),
            ('corteza_sello',-7.9),('corteza_se_hunde',-8.),
            ('corteza_recibe_03',-.45),('corteza_recibe',-3.2),
            ('llamada_pip',-1.)]:
        if name.startswith(prefix):
            return db
    return 0.


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--salida', required=True, type=Path, help='Raíz de la copia de trabajo o directorio de ensayo')
    root = parser.parse_args().salida.resolve()
    for name, samples in sounds():
        gain = 10 ** (trim(name)/20)
        samples = [x*gain for x in samples]
        direct = name == 'Llamada'
        if not direct:
            write(root/'Art/Audio/juego/sonidos'/(name+'.wav'),samples)
        folder = 'CortosValdara' if direct else 'Juego'
        write(root/'ElBosque/Assets/_Project/Audio'/folder/(name+'.wav'),samples)
        print(name, len(samples), flush=True)
