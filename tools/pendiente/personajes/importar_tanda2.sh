#!/usr/bin/env bash
# Importa como Generic, con NpcImport, a Lira, Timo, Nara y Alma (los FBX ya están en Art/Models) y comprueba que cada uno
# trae sus cuatro clips. No toca a los demás personajes ni coloca nada en escenas. Se puede repetir.
# Necesita el Editor abierto y fuera de Play; nunca lo abre. Uso: tools/pendiente/personajes/importar_tanda2.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../../region" && pwd)/comun.sh"
turno_unity
unity_libre || { echo "El Editor está cerrado o en Play: no hago nada"; exit 1; }
ESC=$(ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return s.path + " sucia=" + s.isDirty;')
echo "Escena al empezar: $ESC"
ev 'UnityEditor.AssetDatabase.Refresh(); return "refrescado";' 250
for _ in $(seq 1 60); do [ "$(ev 'return UnityEditor.EditorApplication.isCompiling.ToString();' 20)" = "False" ] && break; sleep 2; done
for p in Lira Timo Nara Alma; do
  ev "ElBosque.EditorTools.NpcImport.EnsureImported(\"$p\");
var path = ElBosque.EditorTools.NpcImport.ModelPath(\"$p\");
var imp = (UnityEditor.ModelImporter)UnityEditor.AssetImporter.GetAtPath(path);
var clips = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Where(System.Linq.Enumerable.OfType<UnityEngine.AnimationClip>(UnityEditor.AssetDatabase.LoadAllAssetsAtPath(path)), c => !c.name.StartsWith(\"__preview__\")));
var ctl = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>(\"Assets/_Project/Art/Animations/$p.controller\");
return \"$p: \" + imp.animationType + \", \" + clips.Length + \" clips (\" + string.Join(\", \", System.Linq.Enumerable.Select(clips, c => c.name + (c.isLooping ? \"*\" : \"\"))) + \"), controlador con \" + (ctl == null ? 0 : ctl.layers[0].stateMachine.states.Length) + \" estados\";" 200
done
echo "Comprobación de los clips copiados (todos los personajes, solo lectura):"
ev 'return ElBosque.EditorTools.NpcImport.Check();' 250
echo "Escena al acabar: $(ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return s.path + " sucia=" + s.isDirty;')"
