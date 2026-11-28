using System.Collections.Generic;
using System.IO;
using System.Linq;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Los personajes de la aldea modelados en Blender (Art/Personajes, NpcImport) en lugar de las figuras de primitivas:
    /// Mora (BuildMora), Brumo (BuildBadger, con su banco de trabajo) y Pip (BuildPipEvening y el de la noche). Cada uno
    /// conserva su raíz con la colisión, el Talker y el ScriptedWalk; el modelo va en «Visual» con su Animator, y
    /// NpcAnimator (en la raíz) elige la animación: reposo, Hablar con su línea en pantalla, Caminar al moverse y los gestos.
    /// Elio y la Corteza siguen siendo provisionales: no tienen modelo aprobado.
    /// </summary>
    public static partial class SandboxBuilder
    {
        /// <summary>
        /// Metros por segundo a los que Caminar (y Llevar) no patinan: recorrido del pie en un paso por dos pasos por ciclo,
        /// medido en los FBX con Blender (Mora 0,171 m en 16 dibujos, Brumo 0,131 m en 20, Pip 0,099 m en 12 y Llevar 0,081 m en 12).
        /// </summary>
        static readonly Dictionary<string, (float walk, float carry)> NpcStepSpeed = new Dictionary<string, (float, float)>
        {
            ["Mora"] = (0.64f, 0.64f),
            ["Brumo"] = (0.39f, 0.39f),
            ["Pip"] = (0.5f, 0.4f),
        };

        /// <summary>Altura (m) del tablero del banco de Brumo: Martillar golpea a 0,325 m y 0,24 m por delante (personaje_brumo.py).</summary>
        const float BrumoBenchTop = 0.325f;

        /// <summary>
        /// El modelo del personaje en «Visual» bajo <paramref name="character"/>, que mira a +Z con los pies en y = 0, con
        /// los materiales dibujados de cada personaje (como CharacterMat con el gato) y su controlador. Devuelve el Animator.
        /// </summary>
        static Animator NpcModel(Transform character, string name)
        {
            NpcImport.EnsureImported(name);
            string path = NpcImport.ModelPath(name);
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (model == null)
            {
                Debug.LogError($"[El Bosque] No se encontró {path}; cópialo de Art/Personajes/fbx");
                return null;
            }
            var visual = (GameObject)PrefabUtility.InstantiatePrefab(model, character);
            visual.name = "Visual";
            visual.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
            foreach (Renderer renderer in visual.GetComponentsInChildren<Renderer>(true))
                renderer.sharedMaterials = renderer.sharedMaterials.Select(m => NpcMat(name, m)).ToArray();
            Animator animator = visual.GetComponent<Animator>();
            if (animator == null) animator = visual.AddComponent<Animator>();
            animator.runtimeAnimatorController = NpcImport.LoadController(name);
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
            return animator;
        }

        /// <summary>
        /// Tras volver a copiar los FBX (instalar.sh modelos, NpcImport.ImportAll): vuelve a poner los materiales dibujados
        /// en las copias de los modelos de la escena abierta, sacados de los del FBX nuevo (colores y orden de las ranuras
        /// pueden haber cambiado), y la guarda. La malla, los huesos y los clips ya llegan solos con la reimportación.
        /// </summary>
        [MenuItem("El Bosque/Personajes: actualizar los modelos en la escena abierta")]
        public static void RefreshNpcModels()
        {
            int count = 0;
            foreach (Renderer renderer in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include))
            {
                var source = PrefabUtility.GetCorrespondingObjectFromSource(renderer);
                string character = source != null ? NpcImport.CharacterOf(AssetDatabase.GetAssetPath(source)) : null;
                if (character == null) continue;
                // El carrete suelto lleva los materiales del de la mano de Pip.
                if (character == "Carrete") character = "Pip";
                renderer.sharedMaterials = source.sharedMaterials.Select(m => NpcMat(character, m)).ToArray();
                count++;
            }
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            Debug.Log($"[El Bosque] Personajes: materiales de {count} piezas puestos de nuevo en {scene.path}");
        }

        /// <summary>Un objeto del modelo por su nombre (el carrete y la cinta de Pip, el mazo de Brumo).</summary>
        static GameObject NpcPart(Transform character, string part)
        {
            Transform visual = character.Find("Visual");
            if (visual == null) return null;
            Transform found = visual.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == part);
            return found != null ? found.gameObject : null;
        }

        /// <summary>
        /// El NpcAnimator del personaje: habla con <paramref name="runner"/> cuando la línea es de <paramref name="speaker"/>,
        /// camina al ritmo de su zancada y, si se pide, tiene su reposo propio (<paramref name="idleClip"/>).
        /// </summary>
        static NpcAnimator AnimateNpc(Transform character, string speaker, DialogueRunner runner, string idleClip = "Reposo")
        {
            Animator animator = character.GetComponentInChildren<Animator>();
            if (animator == null) return null;
            var animation = character.gameObject.AddComponent<NpcAnimator>();
            SetRef(animation, "animator", animator);
            SetRef(animation, "runner", runner);
            SetString(animation, "speaker", speaker);
            SetString(animation, "idleClip", idleClip);
            var cat = Object.FindAnyObjectByType<CatMotor>();
            if (cat != null) SetRef(animation, "listener", cat.transform);
            if (NpcStepSpeed.TryGetValue(speaker, out var step))
            {
                SetFloat(animation, "walkClipSpeed", step.walk);
                SetFloat(animation, "carryClipSpeed", step.carry);
            }
            return animation;
        }

        /// <summary>
        /// Versión dibujada de un material del FBX, una por personaje («Mora Pelaje»), como CharacterMat. Unity no distingue
        /// mayúsculas en las rutas de los assets: si ya existe un material que solo cambia en ellas (los de las figuras de
        /// primitivas, «Mora pelaje»), se reutiliza ese en vez de crear un archivo que choque con él.
        /// </summary>
        static Material NpcMat(string character, Material source)
        {
            if (source == null) return null;
            string name = $"{character} {source.name}";
            string existing = Directory.Exists(MaterialFolder)
                ? Directory.GetFiles(MaterialFolder, "*.mat").Select(Path.GetFileNameWithoutExtension)
                    .FirstOrDefault(n => string.Equals(n, name, System.StringComparison.OrdinalIgnoreCase))
                : null;
            if (existing != null) name = existing;
            Color color = source.HasProperty("_BaseColor") ? source.GetColor("_BaseColor") : source.color;
            bool emissive = source.HasProperty("_EmissionColor") && source.GetColor("_EmissionColor").maxColorComponent > 0.01f;
            return Mat(name, color, emissive);
        }

        /// <summary>Línea con un gesto de un disparo de quien habla (estado de su Animator: «Senalar»).</summary>
        static DialogueLine Line(string speaker, string text, string gesture) =>
            new DialogueLine { speaker = speaker, text = text, gesture = gesture };

        /// <summary>
        /// Banco de trabajo delante de Brumo, donde golpea con Martillar: el banco del kit a 0,775 (tablero a 0,325 m),
        /// atravesado y con el borde a 0,2 m de su tripa, como el de la vista de Blender. Va aparte del personaje porque
        /// Brumo se gira hacia el gato al hablar; después vuelve a mirar al banco (NpcAnimator.returnToStartYaw).
        /// </summary>
        static void BrumoBench(Transform parent, Vector3 brumoAt, float yaw)
        {
            const float scale = BrumoBenchTop / 0.42f;
            Vector3 at = brumoAt + Quaternion.Euler(0f, yaw, 0f) * new Vector3(0f, 0f, 0.33f);
            GameObject bench = Prop(parent, "Banco", at, yaw, new Vector3(1.1f, 0.42f, 0.32f), default, scale);
            bench.name = "Banco de trabajo de Brumo";
        }

        /// <summary>El carrete suelto (Carrete.fbx, origen en su base) con los mismos materiales que el de la mano de Pip.</summary>
        static GameObject ReelModel(Transform parent)
        {
            NpcImport.EnsureReelImported();
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(NpcImport.ReelModel);
            if (model == null)
            {
                Debug.LogError($"[El Bosque] No se encontró {NpcImport.ReelModel}; cópialo de Art/Personajes/fbx");
                return null;
            }
            var reel = (GameObject)PrefabUtility.InstantiatePrefab(model, parent);
            reel.name = "Carrete";
            reel.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
            foreach (Renderer renderer in reel.GetComponentsInChildren<Renderer>(true))
                renderer.sharedMaterials = renderer.sharedMaterials.Select(m => NpcMat("Pip", m)).ToArray();
            return reel;
        }
    }
}
