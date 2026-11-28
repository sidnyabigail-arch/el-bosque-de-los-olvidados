using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.Player
{
    /// <summary>
    /// El gato de Tripo (2026-11-26) en las escenas guardadas con el gato antiguo, sin reconstruirlas ni guardarlas. El modelo
    /// del jugador es una instancia de Art/Models/Gato.fbx y la escena guarda, encima, los diez materiales del gato antiguo
    /// («Gato Pelaje», «Gato Ojos»…): con el modelo nuevo, de un solo material, se quedaría el primero, de color plano. Al
    /// cargar cada escena (antes de los Start), a cada malla del gato («Gato_Malla» de un solo material) se le pone el
    /// material con textura que deja CharacterImport en Resources («Gato Textura»). Con el gato antiguo (diez materiales) o
    /// sin ese material no hace nada, así que volver al modelo antiguo no necesita tocar esto.
    /// </summary>
    public static class CatLook
    {
        /// <summary>Nombre en Resources del material (Materials/Personajes/Resources/Gato Textura.mat).</summary>
        public const string MaterialName = "Gato Textura";
        const string MeshName = "Gato_Malla";

        static Material look;
        static bool searched;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Install()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneLoaded += OnSceneLoaded;
            Apply();
        }

        static void OnSceneLoaded(Scene scene, LoadSceneMode mode) => Apply();

        /// <summary>Pone el material a los gatos de las escenas abiertas que lo necesiten. Devuelve cuántas mallas cambió.</summary>
        public static int Apply()
        {
            if (!searched)
            {
                look = Resources.Load<Material>(MaterialName);
                searched = true;
            }
            if (look == null) return 0;
            int changed = 0;
            foreach (CatAnimation cat in Object.FindObjectsByType<CatAnimation>(FindObjectsInactive.Include))
                foreach (SkinnedMeshRenderer renderer in cat.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    Mesh mesh = renderer.sharedMesh;
                    if (mesh == null || mesh.name != MeshName || mesh.subMeshCount != 1) continue;
                    Material[] current = renderer.sharedMaterials;
                    if (current.Length == 1 && current[0] == look) continue;
                    renderer.sharedMaterials = new[] { look };
                    changed++;
                }
            return changed;
        }
    }
}
