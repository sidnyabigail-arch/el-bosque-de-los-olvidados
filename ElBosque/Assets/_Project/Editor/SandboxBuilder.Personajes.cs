using System.Collections.Generic;
using System.IO;
using System.Linq;
using ElBosque.Combat;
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

        const string NpcMaterialFolder = Root + "/Materials/Personajes";

        /// <summary>
        /// Velocidad (m/s) de los clips de correr que da quien los modeló. La medida por el recorrido del pie solo vale para
        /// andar: corriendo hay fase de vuelo y sale corta (Correr de Pip medía 0,86 frente a 2,85, y Paso se iba al tope).
        /// </summary>
        static readonly Dictionary<string, float> AuthoredRunSpeed = new Dictionary<string, float>
        {
            ["Pip/Correr"] = 2.85f,
            ["Pip/CorrerCarrete"] = 1.29f,
        };

        static float RunSpeed(string character, string clip) =>
            AuthoredRunSpeed.TryGetValue($"{character}/{clip}", out float speed) ? speed : NpcImport.ClipSpeed(character, clip);

        /// <summary>Altura (m) del tablero del banco de Brumo: Martillar golpea a 0,325 m y 0,24 m por delante (personaje_brumo.py).</summary>
        // Brumo v2: el canto del mazo baja hasta 0,315 m (la testa, a 0,325 m e inclinada): el canto toca el tablero.
        const float BrumoBenchTop = 0.315f;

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
            NpcImport.PrepareSkeleton(visual, name);
            animator.runtimeAnimatorController = NpcImport.LoadController(name);
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
            return animator;
        }

        /// <summary>
        /// Tras volver a copiar los FBX (instalar.sh modelos, NpcImport.ImportAll): vuelve a poner en las copias de los modelos
        /// de la escena abierta los materiales dibujados, sacados de los del FBX nuevo (colores y orden de las ranuras pueden
        /// haber cambiado), el nombre del esqueleto y las medidas de los clips (zancada, brazo que señala), y la guarda. La
        /// malla y los huesos ya llegan solos con la reimportación.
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
            foreach (Animator animator in Object.FindObjectsByType<Animator>(FindObjectsInactive.Include))
            {
                string character = NpcImport.CharacterOf(PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(animator.gameObject));
                if (character == null || character == "Carrete") continue;
                NpcImport.PrepareSkeleton(animator.gameObject, character);
                NpcAnimator npc = animator.GetComponentInParent<NpcAnimator>(true);
                if (npc != null) SetNpcMeasures(npc, character);
                CortezaAnimator corteza = animator.GetComponentInParent<CortezaAnimator>(true);
                if (corteza != null) SetCortezaMeasures(corteza, corteza.GetComponent<Corteza>());
            }
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            Debug.Log($"[El Bosque] Personajes: materiales de {count} piezas puestos de nuevo en {scene.path}");
        }

        /// <summary>
        /// El CortezaAnimator de una Corteza modelada: su Animator, el «Cuerpo» que mueve Corteza.cs y el modelo que cuelga de
        /// él, con la zancada de Caminar medida en el clip y la moveSpeed de Corteza.cs para que no resbale.
        /// </summary>
        static CortezaAnimator AnimateCorteza(Corteza corteza, Animator animator, Transform body)
        {
            var animation = corteza.gameObject.AddComponent<CortezaAnimator>();
            SetRef(animation, "corteza", corteza);
            SetRef(animation, "animator", animator);
            SetRef(animation, "body", body);
            SetRef(animation, "visual", animator.transform);
            SetCortezaMeasures(animation, corteza);
            return animation;
        }

        static void SetCortezaMeasures(CortezaAnimator animation, Corteza corteza)
        {
            float walk = NpcImport.ClipSpeed("Corteza", "Caminar");
            if (walk > 0.05f) SetFloat(animation, "walkClipSpeed", walk);
            SetFloat(animation, "moveSpeed", new SerializedObject(corteza).FindProperty("moveSpeed").floatValue);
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
            SetNpcMeasures(animation, speaker);
            return animation;
        }

        /// <summary>Zancadas y brazo que señala, medidos en los clips del FBX (NpcImport); si no se pueden medir, los de Blender.</summary>
        static void SetNpcMeasures(NpcAnimator animation, string character)
        {
            NpcStepSpeed.TryGetValue(character, out var blender);
            float walk = NpcImport.ClipSpeed(character, "Caminar"), carry = NpcImport.ClipSpeed(character, "Llevar");
            // Sin medida ni dato de Blender (Elio) se queda el valor por defecto del componente.
            if (walk > 0.05f || blender.walk > 0f) SetFloat(animation, "walkClipSpeed", walk > 0.05f ? walk : blender.walk);
            if (carry > 0.05f || blender.carry > 0f) SetFloat(animation, "carryClipSpeed", carry > 0.05f ? carry : blender.carry);
            SetFloat(animation, "runClipSpeed", RunSpeed(character, "Correr"));
            SetFloat(animation, "runCarryClipSpeed", RunSpeed(character, "CorrerCarrete"));
            SetFloat(animation, "pointAngle", NpcImport.PointingAngle(character));
            // Pip v2 sujeta el carrete de lado con la mano derecha fuera de Llevar: se ve siempre que lo lleva.
            Set(animation, "heldAlwaysVisible", p => p.boolValue = character == "Pip");
        }

        [MenuItem("El Bosque/Sandbox/Mostrar a Nara junto a la entrada")]
        public static void AplicarNaraSandbox()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path != ScenePath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Sandbox en edición.");
            var world = scene.GetRootGameObjects().Single(g => g.name == "Mundo").transform;
            if (PrepararNaraSandbox(world, Object.FindAnyObjectByType<DialogueRunner>()))
                EditorSceneManager.MarkSceneDirty(scene);
        }

        static bool PrepararNaraSandbox(Transform world, DialogueRunner runner)
        {
            const string puesto = "Nara (muestra del reparto)";
            if (world.Find(puesto) != null) return false;
            var actor = Group(puesto, world);
            actor.localPosition = new Vector3(-2.35f, 0f, -6.35f);
            actor.localRotation = Quaternion.Euler(0f, 145f, 0f);
            NpcModel(actor, "Nara");
            var saludo = Dialogue("Nara_Sandbox", Node("inicio", lines: new[]
            {
                Line("", "Qué piedra tan lisa. Mi bastón resbala si lo apoyo justo aquí.", "Senalar")
            }));
            AddTalker(actor, "Nara", saludo, runner);
            AnimateNpc(actor, "Nara", runner);
            return true;
        }

        /// <summary>
        /// Versión dibujada de un material del FBX, propia de cada personaje («Mora Pelaje» en Materials/Personajes), con el
        /// mismo sombreado que Mat. En su propia carpeta: no comparte ni pisa los de las figuras de primitivas («Mora pelaje»
        /// de Greybox), que siguen en Sandbox.unity y en las versiones archivadas de Valdara.
        /// </summary>
        static Material NpcMat(string character, Material source)
        {
            if (source == null) return null;
            string name = $"{character} {source.name}";
            Color color = source.HasProperty("_BaseColor") ? source.GetColor("_BaseColor") : source.color;
            bool emissive = source.HasProperty("_EmissionColor") && source.GetColor("_EmissionColor").maxColorComponent > 0.01f;
            color = PixelArt.Recolor(name, color);
            if (!AssetDatabase.IsValidFolder(NpcMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Personajes");
            string path = $"{NpcMaterialFolder}/{name}.mat";
            bool atlasNara = character == "Nara" && source.name == "NaraTripo";
            Shader shader = Shader.Find(atlasNara ? "ElBosque/DibujoPersonaje" : "ElBosque/Dibujo");
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != shader)
            {
                material.shader = shader;
            }
            if (atlasNara)
            {
                const string atlasPath = Root + "/Art/Textures/Personajes/NaraTripo.png";
                var atlas = AssetDatabase.LoadAssetAtPath<Texture2D>(atlasPath);
                if (atlas == null)
                    throw new System.InvalidOperationException($"Falta el atlas de Nara en {atlasPath}.");
                material.SetTexture("_BaseMap", atlas);
                material.SetColor("_BaseColor", Color.white);
            }
            else
            {
                material.SetColor("_BaseColor", color);
                material.SetColor("_EmissionColor", emissive ? color * 1.5f : Color.black);
                PixelArt.ApplyTexture(material, name, color);
                Viento.Configure(material, name);
            }
            EditorUtility.SetDirty(material);
            return material;
        }

        /// <summary>
        /// Una sola vez, DESPUÉS de reconstruir Valdara con los materiales propios: devuelve su color a los tres materiales de
        /// las figuras de primitivas que la primera versión recoloreó (los usan Sandbox.unity y las versiones archivadas de
        /// Valdara) y borra los «Personaje Clave» que dejó en Greybox, solo los que ya no usa ningún archivo del proyecto.
        /// Devuelve lo que hizo.
        /// </summary>
        [MenuItem("El Bosque/Personajes: limpiar los materiales de la primera versión")]
        public static string CleanupOldNpcMaterials()
        {
            Mat("Mora pelaje", new Color(0.86f, 0.45f, 0.18f));
            Mat("Pip pelaje", new Color(0.72f, 0.6f, 0.5f));
            Mat("Brumo pelaje", new Color(0.45f, 0.45f, 0.47f));
            AssetDatabase.SaveAssets();

            // Los de la primera versión eran «Personaje Clave» con la clave del FBX en mayúscula («Mora Pelaje»); los de las
            // figuras de primitivas van en minúscula («Mora pelaje», «Mora crema») y no se tocan. Sin mirar las claves del FBX
            // de ahora, que pueden haber cambiado (Brumo v2).
            var candidates = new Dictionary<string, string>();
            foreach (string file in Directory.GetFiles(MaterialFolder, "*.mat"))
            {
                string name = Path.GetFileNameWithoutExtension(file);
                int space = name.IndexOf(' ');
                if (space < 0 || space + 1 >= name.Length || !char.IsUpper(name[space + 1])) continue;
                if (!new[] { "Mora", "Brumo", "Pip" }.Contains(name.Substring(0, space))) continue;
                string path = $"{MaterialFolder}/{Path.GetFileName(file)}";
                candidates[AssetDatabase.AssetPathToGUID(path)] = path;
            }
            var used = new HashSet<string>();
            string[] extensions = { ".unity", ".prefab", ".asset", ".mat", ".controller", ".playable", ".meta" };
            foreach (string file in Directory.EnumerateFiles("Assets", "*", SearchOption.AllDirectories).Where(f => extensions.Contains(Path.GetExtension(f))))
            {
                string text = File.ReadAllText(file);
                foreach (var candidate in candidates)
                    if (file.Replace('\\', '/') != candidate.Value + ".meta" && text.Contains(candidate.Key)) used.Add(candidate.Key);
            }
            foreach (var entry in candidates.Where(c => !used.Contains(c.Key))) AssetDatabase.DeleteAsset(entry.Value);
            AssetDatabase.SaveAssets();
            string report = $"3 materiales con su color de antes; {candidates.Count - used.Count} borrados de Greybox; siguen en uso: "
                + (used.Count == 0 ? "ninguno" : string.Join(", ", used.Select(g => candidates[g])));
            Debug.Log($"[El Bosque] Personajes: {report}");
            return report;
        }

        /// <summary>Línea con un gesto de un disparo de quien habla (estado de su Animator: «Senalar»).</summary>
        static DialogueLine Line(string speaker, string text, string gesture) =>
            new DialogueLine { speaker = speaker, text = text, gesture = gesture };

        /// <summary>Igual, girándose antes hacia <paramref name="target"/> (coordenadas de mundo) y volviendo después.</summary>
        static DialogueLine Line(string speaker, string text, string gesture, Vector3 target) =>
            new DialogueLine { speaker = speaker, text = text, gesture = gesture, aimGesture = true, gestureTarget = target };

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
