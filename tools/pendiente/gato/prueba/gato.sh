#!/usr/bin/env bash
# Prueba del gato de Tripo en Unity. Se carga con source. Usa sin cambiarlas las ayudas de la prueba del combate
# (tools/pendiente/combate/prueba/combate.sh, que carga las de personajes: mando virtual «Pers2Pad», entra_play, sal_play,
# lleva, camina, errores, registra, juega…) y cambia solo adónde van las ráfagas, las tiras, el registro y la copia de las
# partidas. El registrador y el jugador son los de esta carpeta (registrador.cs apunta además cola, cabo y pies).
source /home/usuario/Projects/Game/tools/pendiente/combate/prueba/combate.sh
AQUI_GATO=/home/usuario/Projects/Game/tools/pendiente/gato/prueba
SCRATCH=/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad
export ELBOSQUE_TMP=$SCRATCH/gato/tmp
mkdir -p "$ELBOSQUE_TMP"
CAP=$SCRATCH/gato/rafagas
HOJAS=$AQUI_GATO/capturas
COPIA=$SCRATCH/gato/partidas
LOG=$AQUI_GATO/registro.txt
mkdir -p "$CAP" "$COPIA" "$HOJAS"
registra(){ ev "$(sed -e "s#__DIR__#$CAP/$1#" "$AQUI_GATO/registrador.cs")" 60; }
juega(){ ev "$(sed -e "s#__MODO__#$1#" "$AQUI_GATO/jugador.cs")" 60; }
# guion <archivo.cs> [sustituciones sed...]: ejecuta un guion C# de esta carpeta en el Editor
guion(){ local f=$1; shift; local code; code=$(sed "$@" "$AQUI_GATO/$f"); ev "$code" "${GUION_SEG:-200}"; }
# vista_gato <nombre> <modo>: foto grande de la cámara de juego (y su recorte alrededor del gato) a capturas/
vista_gato(){ ev "$(sed -e "s#__OUT__#$HOJAS/$1#" -e "s#__MODO__#${2:-juego}#" "$AQUI_GATO/vista.cs")" 90; }
# foto <nombre> [lado del recorte]: vista_gato y su recorte ampliado ×3 sin suavizar (<nombre>_cerca.png). Dice la altura del gato.
foto(){ local r x y h; r=$(vista_gato "$1"); x=$(echo "$r" | awk '{print $1}'); y=$(echo "$r" | awk '{print $2}'); h=$(echo "$r" | awk '{print $3}')
  [[ "$x" =~ ^[0-9]+$ ]] || { echo "sin foto $1: $r"; return 1; }
  local s=${2:-200}; magick "$HOJAS/$1.png" -crop "${s}x${s}+$((x - s / 2))+$((y - s / 2))" +repage -filter point -resize 300% "$HOJAS/$1_cerca.png"
  echo "$1: gato de $h px en ($x, $y)"; }
# orienta <grados respecto a la cámara> [x z]: el gato (en su sitio o en x z) mirando a la cámara + grados (180 = de frente)
orienta(){ ev "var cat = $CAT; var f = UnityEngine.Vector3.ProjectOnPlane(UnityEngine.Camera.main.transform.forward, UnityEngine.Vector3.up).normalized;
  float yaw = UnityEngine.Mathf.Atan2(f.x, f.z) * UnityEngine.Mathf.Rad2Deg + ${1}f; var p = cat.transform.position; ${2:+p = new UnityEngine.Vector3(${2}f, p.y + 0.05f, ${3}f);}
  cat.Teleport(p, UnityEngine.Quaternion.Euler(0f, yaw, 0f)); return \"rumbo \" + yaw.ToString(\"0\");" 30; }
# junto_a <prefijo del nombre del NpcAnimator> [lado en m]: el gato a su lado (a la derecha en pantalla) mirando a la cámara
junto_a(){ ev "var cat = $CAT; ElBosque.Mission.NpcAnimator npc = null; foreach (var n in UnityEngine.Object.FindObjectsByType<ElBosque.Mission.NpcAnimator>(UnityEngine.FindObjectsInactive.Exclude)) if (n.name.StartsWith(\"$1\")) npc = n;
  if (npc == null) return \"no está $1\"; var cam = UnityEngine.Camera.main.transform; var f = UnityEngine.Vector3.ProjectOnPlane(cam.forward, UnityEngine.Vector3.up).normalized; var r = UnityEngine.Vector3.Cross(UnityEngine.Vector3.up, f);
  var p = npc.transform.position + r * ${2:-0.8}f; cat.Teleport(p + UnityEngine.Vector3.up * 0.05f, UnityEngine.Quaternion.LookRotation(-f));
  return npc.name + \" en \" + npc.transform.position.ToString(\"F1\");" 30; }
# inspecciona: el punto de inspección activo más cercano a la plaza; el gato delante (como P07) y A
inspecciona(){ ev "ElBosque.Interaction.InspectionPoint best = null; foreach (var p in UnityEngine.Object.FindObjectsByType<ElBosque.Interaction.InspectionPoint>(UnityEngine.FindObjectsInactive.Exclude)) if (best == null || p.InteractionPoint.magnitude < best.InteractionPoint.magnitude) best = p;
  if (best == null) return \"sin puntos de inspección\"; var ip = best.InteractionPoint; $CAT.Teleport(new UnityEngine.Vector3(ip.x, ip.y + 0.05f, ip.z - 0.75f), UnityEngine.Quaternion.identity); return best.name + \" \" + best.PersistentId + \" en \" + ip.ToString(\"F1\");" 30; }
# material <propiedad> <valor C#>: cambia el material del gato (Resources «Gato Textura»; es un archivo: material_vuelve lo deja como estaba)
material(){ ev "var m = UnityEngine.Resources.Load<UnityEngine.Material>(\"Gato Textura\"); m.Set${3:-Float}(\"$1\", $2); return \"$1 = \" + \"$2\";" 30; }
material_guarda(){ ev "var m = UnityEngine.Resources.Load<UnityEngine.Material>(\"Gato Textura\"); System.IO.File.WriteAllText(\"$ELBOSQUE_TMP/material.txt\", m.GetFloat(\"_MaxMip\") + \";\" + m.GetFloat(\"_MipBias\") + \";\" + UnityEngine.ColorUtility.ToHtmlStringRGBA(m.GetColor(\"_ShadeColor\"))); return \"guardado\";" 30; }
material_vuelve(){ local v; v=$(cat "$ELBOSQUE_TMP/material.txt"); IFS=';' read -r a b c <<< "$v"
  ev "var m = UnityEngine.Resources.Load<UnityEngine.Material>(\"Gato Textura\"); m.SetFloat(\"_MaxMip\", ${a}f); m.SetFloat(\"_MipBias\", ${b}f); UnityEngine.Color c; UnityEngine.ColorUtility.TryParseHtmlString(\"#$c\", out c); m.SetColor(\"_ShadeColor\", c); UnityEditor.EditorUtility.SetDirty(m); UnityEditor.AssetDatabase.SaveAssets(); return \"material como estaba: $v\";" 30; }
