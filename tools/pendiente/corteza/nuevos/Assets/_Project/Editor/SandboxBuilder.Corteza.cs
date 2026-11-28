using System.Collections.Generic;
using System.Linq;
using ElBosque.Combat;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Ataques de la Corteza modelada (v4): las piezas de Art/Personajes/fbx/CortezaRaices.fbx (raíces gruesas, puntas,
    /// grietas y terrones del ataque de raíces; abanico de grietas del barrido), colocadas en Blender sobre la zona que daña
    /// cada ataque, en dos grupos hijos de la Corteza que anima <see cref="CortezaRoots"/>: «Marca del golpe» (el nombre de
    /// la marca rectangular de antes, que buscan las autopruebas) y «Marca del barrido». Sustituyen a la marca rectangular.
    /// BuildCorteza (P04) lo usa al construir; <see cref="ApplyCortezaAttacks"/> lo pone en las Cortezas de la escena abierta
    /// sin reconstruirla (Valdara). Las Cortezas de un encuentro con dos o más (la noche) también barren.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string CortezaRootsModel = "Assets/_Project/Art/Models/CortezaRaices.fbx";

        static bool HasCortezaRoots => AssetImporter.GetAtPath(CortezaRootsModel) is ModelImporter;

        /// <summary>Solo mallas y materiales, como el carrete suelto (sin esqueleto ni animaciones).</summary>
        static void EnsureCortezaRootsImported()
        {
            if (!(AssetImporter.GetAtPath(CortezaRootsModel) is ModelImporter importer)) return;
            if (importer.animationType == ModelImporterAnimationType.None && !importer.importAnimation && !importer.importCameras
                && !importer.importLights && importer.materialImportMode == ModelImporterMaterialImportMode.ImportViaMaterialDescription) return;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importAnimation = false;
            importer.animationType = ModelImporterAnimationType.None;
            importer.SaveAndReimport();
        }

        /// <summary>
        /// Pone a <paramref name="corteza"/> sus dos grupos de piezas y el CortezaRoots (quita antes la marca rectangular o
        /// una versión anterior de estos) y deja su campo telegraph vacío. Con <paramref name="sweep"/> también barre.
        /// Devuelve false sin tocar nada si CortezaRaices.fbx no está en el proyecto.
        /// </summary>
        static bool AddCortezaAttack(Corteza corteza, bool sweep)
        {
            if (!HasCortezaRoots) return false;
            EnsureCortezaRootsImported();
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(CortezaRootsModel);
            if (model == null) return false;
            Transform root = corteza.transform;
            foreach (string old in new[] { "Marca del golpe", "Marca del barrido" })
                for (Transform found = root.Find(old); found != null; found = root.Find(old)) Object.DestroyImmediate(found.gameObject);
            CortezaRoots previous = corteza.GetComponent<CortezaRoots>();
            if (previous != null) Object.DestroyImmediate(previous);

            Transform rootsMark = Group("Marca del golpe", root);
            Transform sweepMark = Group("Marca del barrido", root);
            var pieces = (GameObject)PrefabUtility.InstantiatePrefab(model, rootsMark);
            pieces.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
            // Suelta del FBX para poder repartir las piezas entre los dos grupos (las mallas siguen siendo las del FBX).
            PrefabUtility.UnpackPrefabInstance(pieces, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            pieces.name = "Raíces";
            Transform fan = pieces.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.StartsWith("Grieta_Barrido"));
            if (fan != null) fan.SetParent(sweepMark, true);
            foreach (Renderer renderer in rootsMark.GetComponentsInChildren<Renderer>(true).Concat(sweepMark.GetComponentsInChildren<Renderer>(true)))
            {
                renderer.sharedMaterials = renderer.sharedMaterials.Select(m => NpcMat("Corteza", m)).ToArray();
                // Las grietas son planas: reciben sombra, no la echan. Raíces, puntas y terrones tienen volumen y sí.
                if (renderer.name.StartsWith("Grieta")) renderer.shadowCastingMode = ShadowCastingMode.Off;
            }
            rootsMark.gameObject.SetActive(false);
            sweepMark.gameObject.SetActive(false);

            var roots = corteza.gameObject.AddComponent<CortezaRoots>();
            SetRef(roots, "corteza", corteza);
            SetRef(roots, "rootsMark", rootsMark.gameObject);
            SetRef(roots, "sweepMark", sweepMark.gameObject);
            SetRef(corteza, "telegraph", null);
            Set(corteza, "sweepEnabled", p => p.boolValue = sweep);
            return true;
        }

        [MenuItem("El Bosque/Corteza: raíces, barrido y derrota en la escena abierta")]
        static void ApplyCortezaAttacksMenu() => Debug.Log($"[El Bosque] Corteza: {ApplyCortezaAttacks()}");

        /// <summary>
        /// Pone los ataques nuevos a las Cortezas modeladas de la escena abierta (las de primitivas se quedan con la marca
        /// simple) y la guarda. Se puede repetir. Empieza por «OK» o por «FALLA».
        /// </summary>
        public static string ApplyCortezaAttacks()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) return "FALLA: Unity está en Play";
            if (!HasCortezaRoots) return $"FALLA: falta {CortezaRootsModel} (cópialo de Art/Personajes/fbx)";
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            // Las de un encuentro con dos o más Cortezas (la noche) también barren.
            var crowded = new HashSet<Corteza>();
            foreach (EncounterController encounter in Object.FindObjectsByType<EncounterController>(FindObjectsInactive.Include))
            {
                SerializedProperty list = new SerializedObject(encounter).FindProperty("enemies");
                if (list == null || list.arraySize < 2) continue;
                for (int i = 0; i < list.arraySize; i++)
                    if (list.GetArrayElementAtIndex(i).objectReferenceValue is Corteza member) crowded.Add(member);
            }
            var done = new List<string>();
            int primitive = 0;
            foreach (Corteza corteza in Object.FindObjectsByType<Corteza>(FindObjectsInactive.Include))
            {
                if (corteza.gameObject.scene != scene) continue;
                if (corteza.GetComponent<CortezaAnimator>() == null)
                {
                    primitive++;
                    continue;
                }
                bool sweep = crowded.Contains(corteza);
                if (!AddCortezaAttack(corteza, sweep)) return $"FALLA: no se pudo cargar {CortezaRootsModel}";
                done.Add($"{CortezaPath(corteza.transform)}{(sweep ? " (raíces y barrido)" : " (raíces)")}");
            }
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            return $"OK {done.Count} en {scene.path}: {string.Join("; ", done)}" + (primitive > 0 ? $"; {primitive} de primitivas sin tocar" : "");
        }

        static string CortezaPath(Transform t)
        {
            var names = new List<string>();
            for (; t != null; t = t.parent) names.Insert(0, t.name);
            return string.Join("/", names);
        }
    }
}
