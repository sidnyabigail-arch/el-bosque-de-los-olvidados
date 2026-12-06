#!/usr/bin/env bash
# Uso: tools/luz/volumetrica/registra.sh [--sin-alta]
# Frente V del plan «Luz viva». Con el cerrojo de Unity y fuera de Play:
#   1. refresca el proyecto y espera a que compile; cuenta los errores de la consola;
#   2. compila de forma síncrona las cuatro pasadas de Hidden/ElBosque/LuzVolumetrica para la API del Editor
#      (OpenGLCore) y lista los mensajes del compilador de sombreadores;
#   3. salvo con --sin-alta, da de alta la feature con LuzRenderer.Asegura<VolumetricLightFeature>("Luz volumétrica"),
#      le asigna el sombreador (para que entre en las compilaciones del juego) y guarda PC_Renderer.
# No abre ni cierra el Editor, no cambia de escena y no guarda escenas.
source "$(dirname "${BASH_SOURCE[0]}")/comun.sh"
editor_abierto || { echo "Unity está cerrado: no lo abro"; exit 1; }
toma_turno || exit 1
trap 'suelta_turno' EXIT
# Con el cerrojo puede quedar una recarga del dominio a medias (contesta con un error): se espera un minuto.
for i in $(seq 1 12); do estado=$(estado_editor); case "$estado" in LIBRE*|PLAY) break ;; esac; sleep 5; done
case "$estado" in LIBRE*|COMPILA) ;; *) echo "Editor ocupado ($estado): no hago nada"; exit 3 ;; esac

luz_log "refresco"
evl 'UnityEditor.AssetDatabase.Refresh(); return "ok";' 180 >/dev/null
for i in $(seq 1 120); do
  sleep 2
  r=$(evl 'return UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating ? "compila" : "listo";' 30)
  [ "$r" = listo ] && break
done
luz_log "compilación: $r · consola: $(UCMD_T=60 ucmd console get --tail 40 --level error | grep -oE '"consoleErrors":[0-9]*|"message":"[^"]{0,160}' | sort | uniq -c | head -6 | tr '\n' ' ')"

luz_log "sombreador:"
evl 'var sh = UnityEngine.Shader.Find("Hidden/ElBosque/LuzVolumetrica");
  if (sh == null) return "NO ENCUENTRO EL SOMBREADOR";
  var mat = new UnityEngine.Material(sh);
  bool asincrono = UnityEditor.ShaderUtil.allowAsyncCompilation;
  UnityEditor.ShaderUtil.allowAsyncCompilation = false;
  for (int p = 0; p < mat.passCount; p++) UnityEditor.ShaderUtil.CompilePass(mat, p, true);
  UnityEditor.ShaderUtil.allowAsyncCompilation = asincrono;
  var sb = new System.Text.StringBuilder("pasadas " + mat.passCount + " · soportado " + sh.isSupported + " · errores " + UnityEditor.ShaderUtil.ShaderHasError(sh));
  foreach (var m in UnityEditor.ShaderUtil.GetShaderMessages(sh)) sb.Append(" || " + m.severity + " " + m.platform + " " + System.IO.Path.GetFileName(m.file) + ":" + m.line + " " + m.message);
  UnityEngine.Object.DestroyImmediate(mat);
  return sb.ToString();' 120

[ "$1" = --sin-alta ] && exit 0
luz_log "alta en PC_Renderer:"
evl 'var f = ElBosque.EditorTools.LuzRenderer.Asegura<ElBosque.Rendering.VolumetricLightFeature>(ElBosque.EditorTools.LuzRenderer.LuzVolumetrica);
  var so = new UnityEditor.SerializedObject(f);
  so.FindProperty("shader").objectReferenceValue = UnityEngine.Shader.Find("Hidden/ElBosque/LuzVolumetrica");
  so.ApplyModifiedPropertiesWithoutUndo();
  ElBosque.EditorTools.LuzRenderer.Guarda(f);
  return ElBosque.EditorTools.LuzRenderer.Informe().Replace("\n", " | ");' 120
