#!/usr/bin/env bash
# Uso: prueba_renderer.sh
# Prueba de LuzRenderer (Editor/LuzRenderer.cs) sobre una copia temporal de PC_Renderer.asset (prueba_renderer.cs).
# Toma el cerrojo de Unity, no entra en Play y no guarda escenas. Antes y después compara el PC_Renderer.asset de verdad
# (suma md5 del archivo y LuzRenderer.Lista()): tiene que quedar igual.
source "$(dirname "$0")/lib.sh"
editor_abierto || { echo "Unity está cerrado: no lo abro"; exit 1; }
toma_turno || exit 1
estado=$(estado_editor)
case "$estado" in LIBRE*) ;; *) echo "Unity no está libre ($estado): no pruebo"; suelta_turno; exit 1 ;; esac
md5a=$(md5sum "$PROYECTO/Assets/Settings/PC_Renderer.asset" | cut -c1-12)
# Que Unity vea LuzRenderer.cs si aún no lo ha compilado.
if [ "$(evl 'return System.Type.GetType("ElBosque.EditorTools.LuzRenderer, ElBosque.Editor") != null ? "si" : "no";' 30)" != si ]; then
  [ "$(bash "$RAIZ/tools/region/compila.sh" luzprueba 2>/dev/null | tail -1)" = 4 ] || { echo "El proyecto no compila fuera de Unity: no refresco"; suelta_turno; exit 1; }
  evl 'UnityEditor.AssetDatabase.Refresh(); return "refresh";' 120 >/dev/null
  for i in $(seq 1 90); do
    sleep 2
    r=$(evl 'return (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) ? "compila" : (System.Type.GetType("ElBosque.EditorTools.LuzRenderer, ElBosque.Editor") != null ? "listo" : "falta");' 60)
    [ "$r" = listo ] && break
  done
  echo "LuzRenderer en el Editor: $r"
fi
r=$(evf "$LUZ_DIR/prueba_renderer.cs" 120)
echo "$r"
f=$(echo "$r" | sed -n 's/.*informe en //p')
[ -f "$f" ] && cat "$f"
md5b=$(md5sum "$PROYECTO/Assets/Settings/PC_Renderer.asset" | cut -c1-12)
echo "PC_Renderer.asset: md5 $md5a antes, $md5b después $([ "$md5a" = "$md5b" ] && echo '(igual)' || echo '(CAMBIÓ)')"
echo "git: $(git -C "$RAIZ" status --porcelain -- ElBosque/Assets/Settings/PC_Renderer.asset | head -1)"
echo "Escena: $(evl 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return s.path + (s.isDirty ? " (CON CAMBIOS)" : "");' 30)"
suelta_turno
