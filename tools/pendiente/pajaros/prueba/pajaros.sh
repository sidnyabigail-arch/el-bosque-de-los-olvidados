#!/usr/bin/env bash
# Prueba de los pájaros que huyen (2026-11-27) en el Editor compartido. Se carga con source. Usa sin cambiarlas las ayudas de la
# prueba del combate (tools/pendiente/combate/prueba/combate.sh, que carga las de personajes: mando virtual «Pers2Pad», entra_play,
# sal_play, lleva, errores, vista_juego, claves_antes, claves_borra…) y cambia solo adónde van los datos, las fotos, el registro y
# la copia de las partidas. El paseante (paseo.cs) y el oído (oido.cs) son de esta carpeta.
source /home/usuario/Projects/Game/tools/pendiente/combate/prueba/combate.sh
AQUI_PAJAROS=/home/usuario/Projects/Game/tools/pendiente/pajaros/prueba
SCRATCH=/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad
export ELBOSQUE_TMP=$SCRATCH/pajaros/tmp
mkdir -p "$ELBOSQUE_TMP"
# Datos de cada paseo (registro de huidas y de sonidos), fuera del repositorio; las vistas que se entregan, en capturas/.
CAP=$SCRATCH/pajaros/rafagas
DATOS=$SCRATCH/pajaros/datos
HOJAS=$AQUI_PAJAROS/capturas
COPIA=$SCRATCH/pajaros/partidas
LOG=$AQUI_PAJAROS/registro.txt
mkdir -p "$CAP" "$DATOS" "$COPIA" "$HOJAS"

# guion <archivo.cs> [sustituciones sed...]: ejecuta un guion C# de esta carpeta en el Editor (con __DATOS__ y __HOJAS__ ya puestos)
guion(){ local f=$1; shift; local code; code=$(sed -e "s#__DATOS__#$DATOS#g" -e "s#__HOJAS__#$HOJAS#g" "$@" "$AQUI_PAJAROS/$f"); ev "$code" "${GUION_SEG:-120}"; }
# oido <carpeta>: pone el registro de huidas y de sonidos; oido_off lo quita y dice cuántas líneas escribió.
oido(){ mkdir -p "$CAP/$1"; ev "$(sed -e "s#__DIR__#$CAP/$1#" "$AQUI_PAJAROS/oido.cs")" 60; }
oido_off(){ ev 'var cb = System.AppDomain.CurrentDomain.GetData("pajarosOidoCb") as UnityEngine.Events.UnityAction; if (cb != null) UnityEngine.Application.onBeforeRender -= cb; System.AppDomain.CurrentDomain.SetData("pajarosOidoCb", null); return "oído quitado: " + (System.AppDomain.CurrentDomain.GetData("pajarosOido") ?? "-");' 30; }
# pasea <ruta>: el paseante (paseo.cs) con la lista de puntos «x,z;x,z;…»; paseo dice cómo va.
pasea(){ ev "$(sed -e "s#__RUTA__#$1#" -e "s#__CORRE__#${2:-false}#" "$AQUI_PAJAROS/paseo.cs")" 60; }
paseo(){ ev 'return (string)System.AppDomain.CurrentDomain.GetData("pajarosPaseo") ?? "-";' 30; }
paseo_off(){ ev "var cb = System.AppDomain.CurrentDomain.GetData(\"pajarosPaseoCb\") as System.Action; if (cb != null) $IS.InputSystem.onBeforeUpdate -= cb; System.AppDomain.CurrentDomain.SetData(\"pajarosPaseoCb\", null); foreach (var d in $IS.InputSystem.devices) if (d.name == \"Pers2Pad\") $IS.InputSystem.QueueStateEvent((($IS.Gamepad)d), new $IS.LowLevel.GamepadState()); return \"paseante quitado\";" 30; }
# espera_paseo <segundos>: hasta que el paseante diga «acabado».
espera_paseo(){ local r; for i in $(seq 1 $(( $1 / 3 ))); do sleep 3; r=$(paseo); case "$r" in *acabado*) echo "$r"; return 0;; esac; done; echo "SIN ACABAR: $r"; return 1; }
# hora <tarde|noche|amanecer>
hora(){ local p; case "$1" in noche) p=Night;; amanecer) p=Dawn;; *) p=Evening;; esac
  ev "UnityEngine.Object.FindAnyObjectByType<ElBosque.Core.TimeOfDay>().Apply(ElBosque.Core.TimeOfDay.Phase.$p); return \"$1\";" 30; }
