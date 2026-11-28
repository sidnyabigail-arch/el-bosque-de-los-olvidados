#!/usr/bin/env bash
# Pasos de cada tanda de la prueba en Play del Corazón Blanco (los lanza corre.sh con su tope; no toman el cerrojo).
set -u
TANDA=${1:?}; export TANDA
source /home/usuario/Projects/Game/tools/pendiente/corazon/prueba/corazon.sh
( cd "$PROYECTO" && timeout 30 unity command console clear >/dev/null 2>&1 )
nota "entro en Play"
entra_play || { nota "no entró en Play"; exit 1; }
nota "en Play; $(pad_crea)"
sleep 2
nota "gato al empezar: $(pos)"
case "$TANDA" in
  vistas)
    # x y z giro nombre (la y, 5 cm sobre el suelo de cada sitio)
    while read -r x y z g n <&3; do
      [ -z "$x" ] && continue
      lleva "$x" "$y" "$z" "$g"; sleep 2.5
      nota "$n: $(pos) · ocultas: $(ocultos) · $(vista "$n")"
    done 3<<'PUNTOS'
0.2 -0.35 -24.0 0 01_camino_de_entrada
-0.4 -0.35 -15.9 0 02_arco_detras
-0.4 -0.35 -17.1 0 03_arco_debajo
-0.7 -0.35 -11.0 0 04_escalinata
0.0 0.05 -5.0 0 05_arena
0.15 0.85 1.7 0 06_sello
-7.26 0.17 1.36 333 07_nicho_NO
7.49 0.17 1.50 27 08_nicho_NE
4.03 0.0 -7.0 180 09_nicho_S_arena
0.0 0.05 4.0 0 10_bajo_la_copa
-9.67 -0.35 -11.62 300 11_campanario
6.38 -0.35 -11.79 350 12_refugio
9.6 0.13 -9.0 0 13_camino_este
10.5 -0.35 -18.3 0 14_escalera_este
-4.5 -0.35 -18.0 270 15_arroyo
PUNTOS
    nota "$(fps)"
    ;;
  recorrido1)
    # De la plaza del gato a la arena por el arco y la escalinata; el sello; los nichos NO, NE y S (pasándolo).
    lleva -0.3 -0.35 -21.0 0; sleep 2
    while read -r x z d n <&3; do
      [ -z "$x" ] && continue
      r=$(camina "$x" "$z" "$d" 25); nota "$n: $r · ocultas: $(ocultos)"
    done 3<<'TRAMOS'
-0.4 -17.1 0.4 bajo_el_arco
-0.4 -15.5 0.4 detras_del_arco
-0.7 -10.9 0.4 pie_de_la_escalinata
-0.6 -8.4 0.4 arriba_de_la_escalinata
0.0 -5.0 0.4 arena
0.1 -2.0 0.4 grada_1
0.15 1.4 0.4 disco_del_sello
0.0 -3.4 0.5 bajando_al_sur
-6.8 -3.6 0.5 zona_SO
-7.26 1.36 0.4 escalera_nicho_NO
-5.5 0.5 0.5 saliendo_del_nicho_NO
-4.3 6.0 0.5 zona_NO_bajo_la_copa
-4.5 -3.3 0.5 vuelta_al_sur
4.5 -3.3 0.5 cruzando_la_arena
4.92 4.4 0.4 frente_a_la_zona_NE
4.92 6.0 0.35 zona_NE_bajo_la_copa
4.92 4.0 0.4 saliendo_de_la_zona_NE
6.6 -0.2 0.45 frente_al_nicho_NE
7.49 1.5 0.35 escalera_nicho_NE
6.8 -3.6 0.5 zona_SE
4.03 -6.9 0.4 nicho_S_lado_arena
4.03 -8.6 0.4 nicho_S_lado_antepatio
TRAMOS
    nota "$(fps)"
    ;;
  recorrido1b)
    # Los tramos del recorrido 1 que se atascaron por la ruta (peana de la zona NE, costado del nicho NE) y el paso del nicho S.
    lleva 4.0 0.05 -3.3 0; sleep 2
    while read -r x z d n <&3; do
      [ -z "$x" ] && continue
      r=$(camina "$x" "$z" "$d" 25); nota "$n: $r · ocultas: $(ocultos)"
    done 3<<'TRAMOS'
4.92 4.4 0.4 frente_a_la_zona_NE
4.92 6.0 0.35 zona_NE_bajo_la_copa
4.92 4.0 0.4 saliendo_de_la_zona_NE
6.6 -0.2 0.45 frente_al_nicho_NE
7.49 1.5 0.35 escalera_nicho_NE
6.8 -3.6 0.5 zona_SE
4.03 -6.9 0.4 nicho_S_lado_arena
4.03 -8.6 0.4 nicho_S_lado_antepatio
4.03 -9.6 0.5 antepatio_por_el_nicho_S
4.03 -6.9 0.4 vuelta_por_el_nicho_S
TRAMOS
    nota "$(fps)"
    ;;
  recorrido2)
    # Sin teletransporte (el de junto al refugio dejaba al gato sin moverse): de la salida al tramo bajo del sendero del este,
    # la escalera, la S hasta la punta, vuelta, bajada, la ruina y el refugio. Al final, el teletransporte de antes, con su contexto.
    while read -r x z d n <&3; do
      [ -z "$x" ] && continue
      r=$(camina "$x" "$z" "$d" 25); nota "$n: $r · ocultas: $(ocultos)"
    done 3<<'TRAMOS'
1.5 -22.0 0.6 junto_a_la_entrada
3.2 -21.7 0.5 tramo_bajo_oeste
6.8 -20.4 0.5 tramo_bajo
9.1 -19.0 0.4 tramo_bajo_curva
10.46 -17.6 0.35 pie_de_la_escalera
10.65 -15.5 0.4 cabeza_de_la_escalera
10.4 -14.3 0.4 sendero_curva_baja
9.5 -9.5 0.4 sendero_curva_media
11.2 -3.0 0.4 sendero_curva_alta
10.7 2.0 0.5 punta_del_sendero
10.6 -15.4 0.4 vuelta_a_la_escalera
10.4 -18.0 0.4 bajando_la_escalera
8.1 -19.7 0.5 tramo_bajo_otra_vez
5.3 -16.5 0.5 junto_a_la_ruina
6.4 -11.8 0.5 delante_del_refugio
TRAMOS
    nota "en el refugio: $(pos)"
    lleva 4.0 -0.35 -10.2 180; sleep 2
    nota "tras el teletransporte de antes: $(pos)"
    r=$(camina 6.4 -11.8 0.5 12); nota "del teletransporte al refugio: $r"
    nota "$(fps)"
    ;;
  recorrido3)
    # Del pie de la escalera del este por el tramo bajo a la entrada, el antepatio, el campanario y la orilla del arroyo.
    lleva 10.0 -0.35 -18.4 270; sleep 2
    while read -r x z d n <&3; do
      [ -z "$x" ] && continue
      r=$(camina "$x" "$z" "$d" 25); nota "$n: $r · ocultas: $(ocultos)"
    done 3<<'TRAMOS'
6.8 -20.4 0.5 tramo_bajo
3.2 -21.7 0.5 tramo_bajo_oeste
1.5 -22.0 0.6 junto_a_la_entrada
-0.4 -15.0 0.6 antepatio
-7.4 -11.4 0.5 entrada_del_campanario
-8.4 -11.0 0.4 umbral_del_campanario
-9.67 -11.3 0.4 dentro_del_campanario
-7.4 -11.6 0.5 saliendo_del_campanario
-3.5 -14.0 0.6 claro_del_oeste
-3.8 -16.9 0.5 orilla_del_arroyo
-1.0 -24.0 0.6 camino_de_entrada_abajo
0.2 -30.0 0.6 subida
TRAMOS
    nota "$(fps)"
    ;;
  copa)
    # Ocultación del árbol y del arco (2026-11-25b): el gato llevado a cada sitio y una vista con la cámara de juego. ETQ=antes|despues
    # (nombre de la vista: ../arreglos-2026-11-25b/<ETQ>_juego_<sitio>, fuera de las 16 de vistas/juego).
    ETQ=${ETQ:-prueba}
    while read -r x y z g n <&3; do
      [ -z "$x" ] && continue
      lleva "$x" "$y" "$z" "$g"; sleep 2.5
      nota "$n: $(pos) · ocultas: $(ocultos) · $(vista "../arreglos-2026-11-25b/${ETQ}_juego_$n")"
    done 3<<'PUNTOS'
0.0 0.05 4.0 0 10_bajo_la_copa
-0.5 0.05 5.0 0 junto_al_hueco
-4.4 0.19 5.5 0 zona_NO_bajo_la_copa
-3.0 0.05 7.5 0 costado_oeste_del_tronco
4.0 0.05 7.5 0 costado_este_del_tronco
-1.5 -0.32 -17.0 0 arco_rozando_la_pata
0.0 -0.32 -14.0 0 arco_detras_3m
PUNTOS
    ;;
  andando)
    # Andando bajo el árbol, alrededor del tronco y bajo el arco, con una vista al llegar; un tramo del bosque del este con los
    # fotogramas por segundo; y el teletransporte a (4,0, −10,2) tras el que una vez el gato no respondió.
    lleva 0.0 0.05 -3.0 0; sleep 2
    while read -r x z d n <&3; do
      [ -z "$x" ] && continue
      r=$(camina "$x" "$z" "$d" 20); nota "$n: $r · ocultas: $(ocultos) · $(vista "$n")"
    done 3<<'TRAMOS'
0.0 4.0 0.4 17_andando_bajo_la_copa
-3.3 6.6 0.4 18_andando_costado_oeste_del_tronco
-4.4 5.5 0.4 19_andando_zona_NO
4.9 5.7 0.4 20_andando_zona_NE
3.6 7.2 0.4 21_andando_costado_este_del_tronco
TRAMOS
    lleva 0.0 -0.35 -21.0 0; sleep 2
    r=$(camina -0.4 -17.1 0.35 15); nota "22_andando_bajo_el_arco: $r · ocultas: $(ocultos) · $(vista 22_andando_bajo_el_arco)"
    r=$(camina 0.0 -14.0 0.4 15); nota "pasado el arco: $r · ocultas: $(ocultos) · $(vista 23_andando_pasado_el_arco)"
    nota "arena: $(fps)"
    # El árbol entero (o lo más posible) con la cámara de juego de verdad, con el gato en la arena.
    while read -r x y z g n <&3; do
      [ -z "$x" ] && continue
      lleva "$x" "$y" "$z" "$g"; sleep 2.5
      nota "$n: $(pos) · ocultas: $(ocultos) · $(vista "$n")"
    done 3<<'PUNTOS'
0.15 0.85 1.7 0 25_arbol_desde_el_sello
0.0 0.05 -5.0 0 26_arbol_desde_la_arena
-0.7 -0.35 -11.0 0 27_arbol_desde_la_escalinata
PUNTOS
    lleva 9.6 0.13 -9.0 0; sleep 2
    while read -r x z d n <&3; do
      [ -z "$x" ] && continue
      r=$(camina "$x" "$z" "$d" 20); nota "$n: $r"
    done 3<<'TRAMOS'
11.2 -3.0 0.4 bosque_este_curva_alta
10.7 2.0 0.5 bosque_este_punta
TRAMOS
    nota "bosque del este: $(fps) · $(vista 24_bosque_del_este)"
    lleva 4.0 -0.35 -10.2 180; sleep 2
    nota "tras el teletransporte a (4,0, −10,2): $(pos)"
    r=$(camina 6.4 -11.8 0.5 12); nota "del teletransporte al refugio: $r · $(pos)"
    ;;
  andando2)
    # Andando bajo el árbol rodeando el sello (su canto de atrás no deja bajar al norte): por el este a la zona NE, el costado
    # este del tronco, delante del hueco, bajo la copa, el costado oeste y la zona NO; una vista al llegar a cada sitio.
    lleva 4.0 0.05 -3.3 0; sleep 2
    while read -r x z d n <&3; do
      [ -z "$x" ] && continue
      r=$(camina "$x" "$z" "$d" 20)
      case "$n" in -*) nota "${n#-}: $r · ocultas: $(ocultos)" ;; *) nota "$n: $r · ocultas: $(ocultos) · $(vista "$n")" ;; esac
    done 3<<'TRAMOS'
4.92 4.4 0.4 -frente_a_la_zona_NE
4.92 6.0 0.35 20_andando_zona_NE
3.6 6.8 0.4 21_andando_costado_este_del_tronco
2.6 3.5 0.4 -delante_del_hueco_este
0.0 4.2 0.4 17_andando_bajo_la_copa
-1.8 4.0 0.4 -delante_del_contrafuerte
-3.3 6.4 0.4 18_andando_costado_oeste_del_tronco
-4.4 5.5 0.4 19_andando_zona_NO
TRAMOS
    nota "bajo el árbol: $(fps)"
    ;;
  subida)
    # La subida de C12.03 hasta el acceso del Subbosque, por la cinta y los dos claros.
    while read -r x z d n <&3; do
      [ -z "$x" ] && continue
      r=$(camina "$x" "$z" "$d" 25); nota "$n: $r · ocultas: $(ocultos)"
    done 3<<'TRAMOS'
0.2 -24.0 0.6 camino_de_entrada_abajo
0.3 -29.0 0.6 arranque_de_la_subida
-0.8 -32.0 0.6 subida_1
-3.0 -40.0 0.8 claro_A
0.2 -47.5 0.6 subida_2
4.0 -55.0 0.8 claro_B
2.6 -62.5 0.6 subida_3
0.0 -68.5 0.6 acceso_del_Subbosque
TRAMOS
    nota "al final: $(pos) · $(vista 16_subida_final)"
    nota "$(fps)"
    ;;
esac
nota "errores de consola: $(errores | tr '\n' ' ')"
nota "avisos más repetidos: $(avisos | tr '\n' ' ' | cut -c1-400)"
