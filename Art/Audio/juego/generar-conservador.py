#!/usr/bin/env python3
"""Genera las seis señales originales del Conservador en PCM mono. Sólo requiere Python."""
from array import array
from math import exp, pi, sin, tanh
from pathlib import Path
from random import Random
import sys
import wave

HZ = 44100
SALIDA = Path(__file__).resolve().parent / "sonidos"
SALIDA.mkdir(exist_ok=True)


class Toma:
    def __init__(self, nombre, duracion, semilla):
        self.nombre = nombre
        self.mezcla = [0.0] * round(duracion * HZ)
        self.azar = Random(semilla)

    def capa(self, inicio, duracion, funcion):
        base = round(inicio * HZ)
        for i in range(min(len(self.mezcla)-base, round(duracion * HZ))):
            self.mezcla[base + i] += funcion(i / HZ)

    def resonancia(self, inicio, duracion, frecuencia, amplitud, caida, ataque=.003, deriva=0.0):
        def cuerda(t):
            fase = 2*pi*(frecuencia*t + deriva*(1-exp(-12*t))/12)
            return amplitud * (1-exp(-t/ataque)) * exp(-t/caida) * sin(fase)
        self.capa(inicio, duracion, cuerda)

    def soplo(self, inicio, duracion, f0, f1, ancho, nivel, envolvente):
        # Resonador de variable de estado. La frecuencia es el centro de la banda, en Hz.
        bajo = banda = 0.0
        def soplo(t):
            nonlocal bajo, banda
            f = f0 * (f1/f0)**(t/duracion)
            k = 2*sin(pi*f/HZ)
            alto = self.azar.uniform(-1, 1) - bajo - ancho*banda
            banda += k*alto
            bajo += k*banda
            return nivel*banda*envolvente(t)
        self.capa(inicio, duracion, soplo)

    def guardar(self, pico):
        # Un único suelo de sala muy corto evita cortar en seco las fibras y los armónicos.
        for retraso, ganancia in ((.031,.115),(.061,.059)):
            n = round(retraso*HZ)
            for i in reversed(range(n, len(self.mezcla))):
                self.mezcla[i] += ganancia*self.mezcla[i-n]
        forma = []
        anterior = continua = 0.0
        for i, x in enumerate(self.mezcla):
            continua = x-anterior+.996*continua
            anterior = x
            fade = min(1, i/(.0015*HZ), (len(self.mezcla)-1-i)/(.018*HZ))
            forma.append(tanh(continua*1.20)*fade)
        escala = 32767*pico/max(abs(x) for x in forma)
        datos = array("h", (round(x*escala) for x in forma))
        if sys.byteorder != "little":
            datos.byteswap()
        with wave.open(str(SALIDA / ("conservador_"+self.nombre+".wav")), "wb") as wav:
            wav.setparams((1,2,HZ,0,"NONE","not compressed"))
            wav.writeframes(datos.tobytes())


def golpe_madera(toma, inicio, potencia, f, caida=.095):
    for armonico, ganancia in ((1,.8),(1.87,.33),(3.21,.27),(4.92,.12)):
        toma.resonancia(inicio,.46,f*armonico,potencia*ganancia,caida/(armonico**.48),deriva=18*armonico)
    toma.soplo(inicio,.056,3100,850,.80,.35*potencia,lambda t:exp(-t/.013))


def irrupcion():
    # Tres grietas ascendentes, luego una fractura que suena como si recorriera raíces huecas.
    t = Toma("irrupcion_aviso",.49,11)
    for inicio, f, v in ((.012,233,.45),(.125,294,.55),(.240,370,.68)):
        golpe_madera(t,inicio,v,f,.057)
    t.soplo(.018,.255,260,760,.55,.40,lambda s: sin(pi*s/.255)**.8)
    t.guardar(.70)
    t = Toma("irrupcion_golpe",.57,17)
    for j in range(6):
        golpe_madera(t,.01+j*.033,.98*exp(-.27*j),87+18*j,.13)
    t.soplo(.014,.30,440,1550,.60,.55,lambda s: exp(-s/.10))
    t.guardar(.88)


def barrido():
    # Una única aspiración elástica, seguida de un chasquido muy corto con cola de ramas.
    t = Toma("barrido_aviso",.50,23)
    t.soplo(.003,.20,1250,450,.39,.38,lambda s:(1-exp(-s/.019))*exp(-s/.083))
    t.soplo(.068,.345,510,2450,.42,.66,lambda s:sin(pi*s/.345)**.75)
    def cuerda(s):
        fase=2*pi*(160*s+410*s*s)
        return .16*sin(pi*s/.34)**.7*(sin(fase)+.40*sin(2*fase+.11))
    t.capa(.055,.34,cuerda)
    t.guardar(.73)
    t = Toma("barrido_golpe",.46,29)
    t.soplo(.001,.072,2800,1250,.46,1.1,lambda s:exp(-s/.030))
    t.soplo(.024,.26,2500,260,.62,.76,lambda s:(1-exp(-s/.007))*exp(-s/.095))
    golpe_madera(t,.014,.58,144,.073)
    golpe_madera(t,.087,.29,227,.052)
    t.guardar(.84)


def cerco():
    # Acorde grave de vasija y aliento: se distingue de las notas agudas de la campanilla del gato.
    t = Toma("cerco_aviso",.61,37)
    for inicio, f, amplitud in ((.005,155,.66),(.064,234,.47),(.132,335,.30)):
        t.resonancia(inicio,.54,f,amplitud,.18,.015)
        t.resonancia(inicio,.41,2.68*f,amplitud*.20,.16,.009)
    t.soplo(.01,.40,450,205,.48,.31,lambda s:sin(pi*s/.4)**.85)
    t.guardar(.71)
    t = Toma("cerco_golpe",.66,41)
    for j, f in enumerate((129,193,293,389)):
        t.resonancia(.005+.009*j,.61,f,.72/(1+.38*j),.17,.004,deriva=13)
    t.soplo(.006,.24,1020,195,.50,.55,lambda s:(1-exp(-s/.008))*exp(-s/.090))
    for inicio, f in ((.043,262),(.116,211),(.177,174)):
        golpe_madera(t,inicio,.24,f,.06)
    t.guardar(.85)


def embate():
    # El torso recoge su peso en dos apoyos; el sello de bronce roza al levantarse.
    t = Toma("embate_aviso",.52,43)
    for inicio, f, nivel in ((.003,82,.68),(.188,105,.86)):
        t.resonancia(inicio,.30,f,nivel,.086,deriva=44)
        t.resonancia(inicio,.28,2.2*f,nivel*.54,.067,deriva=35)
        t.soplo(inicio,.123,580,230,.72,.78*nivel,lambda s:exp(-s/.046))
    for f,v in ((776,.33),(1260,.20),(1744,.09)):
        t.resonancia(.223,.28,f,v,.080,.013)
    t.guardar(.76)
    t = Toma("embate_salida",.58,47)
    t.resonancia(.006,.49,71,.89,.14,.003,deriva=83)
    t.resonancia(.009,.32,165,.51,.12,.006,deriva=66)
    t.resonancia(.018,.23,327,.24,.079)
    t.soplo(.002,.39,830,180,.72,1.1,lambda s:(1-exp(-s/.013))*exp(-s/.13))
    t.soplo(.04,.25,2000,650,.68,.36,lambda s:sin(pi*s/.25)**1.4)
    t.guardar(.87)


if __name__ == "__main__":
    irrupcion()
    barrido()
    cerco()
    embate()
