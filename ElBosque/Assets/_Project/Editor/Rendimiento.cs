using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Ajustes de rendimiento de las escenas construidas (H8). En TER e INS la cámara está en perspectiva y
    /// alcanza mucho más mundo que en ISO; CameraDirector acorta entonces el plano lejano y las sombras, y
    /// deja de dibujar a media distancia la capa «Decorado» que se asigna aquí. Además apaga el pase
    /// «Contorno» de Dibujo.shader en los materiales sin contorno: se dibujaba entero y luego se descartaba
    /// (clip), duplicaba las llamadas de dibujo y, al alternar dos pases por objeto, impedía que el SRP
    /// Batcher agrupara (un SetPass por objeto). La imagen no cambia.
    /// No marca nada como estático: las piezas del kit proyectan la textura y el viento en espacio de objeto.
    /// Se puede volver a ejecutar.
    /// </summary>
    public static class Rendimiento
    {
        /// <summary>Capa del decorado pequeño; CameraDirector la busca por este nombre.</summary>
        public const string DecorLayer = "Decorado";
        const string OutlinePass = "SRPDefaultUnlit";

        // Relleno suelto: matas, flores, matorrales, rocas y setas del decorado y del sotobosque.
        static readonly string[] DecorGroups = { "Decorado", "Bosque de fondo/Sotobosque" };
        // Piezas diminutas en cualquier parte (huertos, jardineras, orillas). Los matorrales sueltos de otros
        // grupos no entran: forman setos y lindes que no deben abrirse.
        static readonly string[] TinyPieces = { "Mata", "Flores_Violetas", "Flores_Blancas", "Setas", "Juncos", "Nenufares" };

        /// <summary>Al final de la construcción, antes de guardar la escena.</summary>
        public static void Apply(Transform world)
        {
            int decor = AssignDecorLayer(world);
            int materials = DisableEmptyOutlinePass(world);
            Debug.Log($"[El Bosque] Rendimiento: {decor} piezas en la capa «{DecorLayer}»; pase de contorno vacío apagado en {materials} materiales");
        }

        [MenuItem("El Bosque/Rendimiento: aplicar a la escena abierta")]
        static void ApplyToOpenScene()
        {
            GameObject world = GameObject.Find("Mundo");
            if (world == null)
            {
                Debug.LogWarning("[El Bosque] Rendimiento: abre una escena construida (falta «Mundo»)");
                return;
            }
            Apply(world.transform);
            AssetDatabase.SaveAssets();
        }

        /// <summary>
        /// Pasa a la capa «Decorado» lo que solo se dibuja: sin colisión ni lógica, así ninguna física ni
        /// prueba cambia (las rocas grandes conservan su colisión en Default). Devuelve cuántas piezas.
        /// </summary>
        public static int AssignDecorLayer(Transform world)
        {
            int layer = EnsureLayer(DecorLayer);
            if (layer < 0)
            {
                Debug.LogWarning($"[El Bosque] Rendimiento: no queda ninguna capa libre para «{DecorLayer}»");
                return 0;
            }

            int count = 0;
            void Assign(Renderer renderer)
            {
                if (renderer.gameObject.layer == layer || renderer.GetComponent<Collider>() != null) return;
                renderer.gameObject.layer = layer;
                count++;
            }
            foreach (string path in DecorGroups)
            {
                Transform group = world.Find(path);
                if (group == null) continue;
                foreach (Renderer renderer in group.GetComponentsInChildren<Renderer>(true)) Assign(renderer);
            }
            foreach (Renderer renderer in world.GetComponentsInChildren<Renderer>(true))
            {
                if (System.Array.IndexOf(TinyPieces, renderer.name) >= 0) Assign(renderer);
            }
            if (count > 0) EditorSceneManager.MarkSceneDirty(world.gameObject.scene);
            return count;
        }

        /// <summary>
        /// Apaga el pase de contorno de Dibujo.shader en los materiales con grosor 0 (lo dibuja Bordes.shader en
        /// pantalla) y lo vuelve a encender si alguno lo usa. Mismo umbral que el clip() del pase.
        /// Solo los materiales que dibuja esta escena: recorrer todo el proyecto reescribía los de otras regiones,
        /// que pueden estar en obras de otra persona.
        /// </summary>
        public static int DisableEmptyOutlinePass(Transform world)
        {
            var used = new System.Collections.Generic.HashSet<Material>();
            foreach (Renderer renderer in world.GetComponentsInChildren<Renderer>(true))
            {
                foreach (Material shared in renderer.sharedMaterials)
                {
                    if (shared != null && AssetDatabase.Contains(shared)) used.Add(shared);
                }
            }

            int changed = 0;
            foreach (Material material in used)
            {
                if (material.shader == null || material.shader.name != "ElBosque/Dibujo") continue;
                bool outline = material.HasProperty("_OutlineWidth") && material.GetFloat("_OutlineWidth") >= 0.01f;
                if (material.GetShaderPassEnabled(OutlinePass) == outline) continue;
                material.SetShaderPassEnabled(OutlinePass, outline);
                EditorUtility.SetDirty(material);
                changed++;
            }
            return changed;
        }

        /// <summary>
        /// Índice de la capa; si no existe (TagManager sin ella) la crea en la primera capa de usuario libre.
        /// </summary>
        static int EnsureLayer(string name)
        {
            int layer = LayerMask.NameToLayer(name);
            if (layer >= 0) return layer;
            Object[] settings = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset");
            if (settings.Length == 0) return -1;
            var tagManager = new SerializedObject(settings[0]);
            SerializedProperty layers = tagManager.FindProperty("layers");
            for (int i = 8; i < layers.arraySize; i++)
            {
                SerializedProperty entry = layers.GetArrayElementAtIndex(i);
                if (!string.IsNullOrEmpty(entry.stringValue)) continue;
                entry.stringValue = name;
                tagManager.ApplyModifiedPropertiesWithoutUndo();
                return i;
            }
            return -1;
        }
    }
}
