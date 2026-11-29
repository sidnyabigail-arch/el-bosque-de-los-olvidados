using System;
using ElBosque.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        public static void ApplyValdaraReflejos() => ApplyWater("Valdara");
        public static void ApplyJardinUltimoReflejos() => ApplyWater("JardinUltimo");
        public static void ApplyAldeaSumergidaReflejos() => ApplyWater("AldeaSumergida");
        public static void ApplyCorazonBlancoReflejos() => ApplyWater("CorazonBlanco");
        public static void ApplyPantanoOlvidoReflejos() => ApplyWater("PantanoOlvido");
        public static void ApplySubbosqueReflejos() => ApplyWater("Subbosque");
        public static void ApplyCumbresEcoReflejos() => ApplyWater("CumbresEco");

        [MenuItem("El Bosque/Luz viva/Aplicar reflejos en la región abierta")]
        public static void ApplyReflejos() => ApplyWater(SceneManager.GetActiveScene().name);

        static void ApplyWater(string region)
        {
            var scene = SceneManager.GetActiveScene();
            if (EditorApplication.isPlayingOrWillChangePlaymode || scene.path != $"Assets/_Project/Scenes/{region}.unity" ||
                !ReflectionSurface.Supports(region) || scene.isDirty)
                throw new InvalidOperationException($"Abre la escena guardada de {region} antes de aplicar sus reflejos.");
            if (MontaReflejos(scene, region) && !EditorSceneManager.SaveScene(scene))
                throw new InvalidOperationException($"No se pudo guardar {scene.path}.");
        }

        /// <summary>Añade la raíz antes del guardado habitual del constructor, también con una escena nueva.</summary>
        public static bool MontaReflejos(Scene scene, string region)
        {
            if (!scene.IsValid() || !scene.isLoaded || !ReflectionSurface.Supports(region))
                throw new InvalidOperationException($"Región de reflejos desconocida o descargada: {region}.");
            if (region == "PantanoOlvido") PreparaSueloMojable(scene);
            foreach (var root in scene.GetRootGameObjects())
            {
                if (root.name != "Reflejos") continue;
                if (!root.TryGetComponent(out ReflectionSurface _))
                    throw new InvalidOperationException("La raíz Reflejos existente pertenece a otro componente.");
                return false;
            }
            var surface = new GameObject("Reflejos");
            if (surface.scene != scene) SceneManager.MoveGameObjectToScene(surface, scene);
            surface.AddComponent<ReflectionSurface>();
            EditorSceneManager.MarkSceneDirty(scene);
            return true;
        }
    }
}
