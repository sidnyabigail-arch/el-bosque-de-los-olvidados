using System;
using ElBosque.Ambient;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // El constructor ya ha colocado el gato, la vegetación, el agua y los faroles.
        static void MontaAmbienteRegional(Scene escena, string region)
        {
            MontaReflejos(escena, region);
            MontaVida(escena, region);
            MontaLuz(escena, region);
        }

        public static string ApplyValdaraVida() => AplicarVida("Valdara");
        public static string ApplyJardinUltimoVida() => AplicarVida("JardinUltimo");
        public static string ApplyAldeaSumergidaVida() => AplicarVida("AldeaSumergida");
        public static string ApplyPantanoOlvidoVida() => AplicarVida("PantanoOlvido");
        public static string ApplySubbosqueVida() => AplicarVida("Subbosque");
        public static string ApplyCumbresEcoVida() => AplicarVida("CumbresEco");
        public static string ApplyCorazonBlancoVida() => AplicarVida("CorazonBlanco");

        /// <summary>Dentro de un constructor de región, después de colocar las piezas y antes de guardar.
        /// La escena puede seguir sin ruta. Una segunda llamada conserva el montaje que ya tiene.</summary>
        public static VidaAmbiental MontaVida(Scene escena, string nombre)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode || !escena.IsValid() || !escena.isLoaded)
                throw new InvalidOperationException("Se requiere una escena cargada en edición.");
            GameObject anterior = RaizVida(escena);
            if (anterior != null) return anterior.GetComponent<VidaAmbiental>();
            return VidaRegional.Crear(escena, nombre);
        }

        static GameObject RaizVida(Scene s)
        {
            GameObject anterior = null;
            foreach (GameObject raiz in s.GetRootGameObjects())
            {
                if (raiz.name != "Vida") continue;
                if (raiz.GetComponent<VidaAmbiental>() == null || anterior != null)
                    throw new InvalidOperationException("La raíz Vida está ocupada o duplicada.");
                anterior = raiz;
            }
            return anterior;
        }

        static string AplicarVida(string nombre)
        {
            var s = SceneManager.GetActiveScene();
            if (EditorApplication.isPlayingOrWillChangePlaymode || s.isDirty || s.name != nombre || !VidaRegional.Participa(s))
                throw new InvalidOperationException("Se requiere la escena guardada " + nombre + " abierta en edición.");
            GameObject anterior = RaizVida(s);
            // Conservar la versión anterior si faltase un recurso o una nueva versión del kit no tuviera anclas.
            VidaRegional.Crear(s);
            if (anterior != null) UnityEngine.Object.DestroyImmediate(anterior);
            EditorSceneManager.MarkSceneDirty(s);
            if (!EditorSceneManager.SaveScene(s)) throw new InvalidOperationException("No se pudo guardar " + s.path);
            return "Vida aplicada en " + nombre;
        }
    }
}
