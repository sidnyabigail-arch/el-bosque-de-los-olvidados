using System;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Cameras;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string CarpetaDetalle = Root + "/Art/Models/Sendero/DetalleTER";

        [MenuItem("El Bosque/Rendimiento/Aplicar niveles de detalle de Valdara")]
        public static void ApplyValdaraDetalleTER()
        {
            Scene escena = SceneManager.GetActiveScene();
            if (EditorApplication.isPlayingOrWillChangePlaymode || escena.isDirty || escena.path != ValdaraPath)
                throw new InvalidOperationException("Abre Valdara guardada y fuera de Play.");
            var director = escena.GetRootGameObjects().SelectMany(r => r.GetComponentsInChildren<CameraDirector>(true)).Single();
            PrepararDetalleTER(GameObject.Find("Mundo").transform, director);
            EditorSceneManager.MarkSceneDirty(escena);
            if (!EditorSceneManager.SaveScene(escena)) throw new InvalidOperationException("No se pudo guardar Valdara.");
        }

        static void PrepararDetalleTER(Transform mundo, CameraDirector director)
        {
            if (!AssetDatabase.IsValidFolder(CarpetaDetalle))
                AssetDatabase.CreateFolder(Root + "/Art/Models/Sendero", "DetalleTER");
            var especies = new List<DetalleBosqueTER.Especie>();
            var arboles = mundo.GetComponentsInChildren<MeshFilter>(true)
                .Where(f => f.sharedMesh && (f.name is "Arbol_A" or "Arbol_B" or "Arbol_C" or
                    "Arbol_Frondoso_A" or "Arbol_Frondoso_B" or "Arbol_Viejo_A" or
                    "Arce_Bajo_Rojo" or "Arce_Bajo_Naranja" or "Arce_Fondo_Dorado" or "Arce_Fondo_Naranja" or "Arce_Fondo_Rojo"));
            foreach (var grupo in arboles.GroupBy(f => f.sharedMesh))
            {
                Mesh original = grupo.Key;
                // La etiqueta invalida la copia cuando cambia el FBX. El GUID de la malla generada se mantiene.
                string huella = AssetDatabase.GetAssetDependencyHash(AssetDatabase.GetAssetPath(original)).ToString();
                string ruta = CarpetaDetalle + "/" + grupo.First().name + ".asset";
                Mesh lod = AssetDatabase.LoadAssetAtPath<Mesh>(ruta);
                if (!lod || Array.IndexOf(AssetDatabase.GetLabels(lod), huella) < 0)
                {
                    Mesh copia = UnityEngine.Object.Instantiate(original);
                    copia.name = original.name;
                    MeshLodUtility.GenerateMeshLods(copia, 3);
                    if (!lod) { lod = copia; AssetDatabase.CreateAsset(lod, ruta); }
                    else { EditorUtility.CopySerialized(copia, lod); UnityEngine.Object.DestroyImmediate(copia); }
                    AssetDatabase.SetLabels(lod, new[] { huella });
                    EditorUtility.SetDirty(lod);
                    AssetDatabase.SaveAssetIfDirty(lod);
                }
                if (lod.lodCount < 2) throw new InvalidOperationException("No se generaron niveles de detalle en " + ruta);
                especies.Add(new DetalleBosqueTER.Especie { original = original, conDetalle = lod, ejemplares = grupo.ToArray() });
            }
            if (!director.TryGetComponent(out DetalleBosqueTER detalle)) detalle = director.gameObject.AddComponent<DetalleBosqueTER>();
            detalle.Configurar(especies.ToArray());
            EditorUtility.SetDirty(detalle);
        }
    }
}
