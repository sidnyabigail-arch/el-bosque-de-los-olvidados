using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Importa los personajes de la aldea modelados en Blender (Art/Personajes: Mora, Brumo, Pip, Elio, Lira, Timo, Nara y Alma, más el carrete suelto)
    /// y les hace su controlador. A diferencia del gato van como Generic: sus clips son suyos (no se prestan) y así el
    /// Animator reproduce exactamente las poses de Blender, sin los límites de músculo del Humanoid, que recortarían el
    /// giro de muñeca de Martillar o la postura de las dos manos en el carrete. Los objetos colgados de huesos (mazo y
    /// lápiz de Brumo, carrete y cinta de Pip, bastón de Nara) quedan como GameObjects bajo su hueso: sin optimizar la jerarquía.
    /// Los clips se nombran y se ponen en bucle con CharacterImport.ConfigureClips.
    /// El controlador tiene un estado por clip y ninguna transición: los elige NpcAnimator con fundidos. «Paso» acelera
    /// Caminar y Llevar con la velocidad real. Si hay «Llevar» (Pip) añade la capa «Brazos»: los brazos de Llevar quietos
    /// encima del resto, para sujetar el carrete parado o hablando.
    /// Se puede repetir: tras exportar desde Blender, tools/pendiente/personajes/instalar.sh modelos copia los FBX a
    /// Art/Models (conservan su .meta y sus ajustes) y llama a <see cref="ImportAll"/>, que vuelve a sacar los clips del FBX
    /// (si cambian de duración) y rehace los estados del controlador sin cambiar el archivo, así las escenas no pierden la
    /// referencia; después SandboxBuilder.RefreshNpcModels pone los materiales dibujados en la escena abierta.
    /// El nodo del esqueleto (el armature de Blender, que se llama como el personaje) se renombra a «Esqueleto» en la escena
    /// (<see cref="PrepareSkeleton"/>): así GameObject.Find("Pip") o ("Mora") no lo devuelve. Las rutas de los clips del FBX
    /// llevan el nombre antiguo, así que el controlador usa copias con la ruta cambiada (Art/Animations/&lt;Personaje&gt;/).
    /// <see cref="Check"/> compara con el Animator las poses de las copias con las del FBX; si no coinciden, ImportAll no
    /// cambia los controladores.
    /// </summary>
    public static class NpcImport
    {
        /// <summary>Los que se importan si su FBX está en Art/Models.</summary>
        static readonly string[] Known = { "Mora", "Brumo", "Pip", "Corteza", "Elio", "Lira", "Timo", "Nara", "Alma" };
        public static string[] Characters => Known.Where(HasModel).ToArray();
        public static bool HasModel(string character) => AssetImporter.GetAtPath(ModelPath(character)) is ModelImporter;
        const string ModelFolder = "Assets/_Project/Art/Models";
        const string AnimationFolder = "Assets/_Project/Art/Animations";
        public const string ReelModel = ModelFolder + "/Carrete.fbx";
        public const string BasketModel = ModelFolder + "/Cesta.fbx";
        const string StepParameter = "Paso";
        const string ArmsLayer = "Brazos";
        /// <summary>Nombre del nodo del esqueleto en la escena.</summary>
        public const string SkeletonName = "Esqueleto";
        static readonly string[] WalkClips = { "Caminar", "Llevar", "Correr", "CorrerCarrete" };
        // Medidas sacadas de los clips (zancada y brazo que señala); se vacían al volver a importar.
        static readonly Dictionary<string, float> measured = new Dictionary<string, float>();
        static readonly string[] ArmBones =
        {
            "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "RightShoulder", "RightArm", "RightForeArm", "RightHand",
        };

        public static string ModelPath(string character) => $"{ModelFolder}/{character}.fbx";
        static string ClipFolder(string character) => $"{AnimationFolder}/{character}";
        static string ControllerPath(string character) => $"{AnimationFolder}/{character}.controller";
        static string ArmsMaskPath(string character) => $"{AnimationFolder}/{character}_Brazos.mask";

        [MenuItem("El Bosque/Importar personajes de la aldea")]
        public static void ImportAllMenu() => ImportAll();

        /// <summary>
        /// Importa los FBX, copia sus clips y rehace los controladores. Devuelve el informe de <see cref="Check"/>, que empieza
        /// por «OK» o por «FALLA»; si falla, los controladores se quedan como estaban.
        /// </summary>
        public static string ImportAll()
        {
            measured.Clear();
            foreach (string character in Characters)
            {
                Configure(character);
                BuildClips(character);
            }
            ConfigureProp(ReelModel);
            // La cesta del corto de Pip: solo se importa, no se coloca.
            if (AssetImporter.GetAtPath(BasketModel) is ModelImporter) ConfigureProp(BasketModel);
            string report = Check();
            if (report.StartsWith("OK"))
                foreach (string character in Characters) BuildController(character);
            AssetDatabase.SaveAssets();
            return report;
        }

        /// <summary>Nombre del personaje (o «Carrete») si la ruta es uno de sus FBX; si no, null.</summary>
        public static string CharacterOf(string assetPath)
        {
            if (assetPath == ReelModel) return "Carrete";
            return Characters.FirstOrDefault(c => assetPath == ModelPath(c));
        }

        /// <summary>Importa el FBX y hace el controlador solo si hace falta (lo usa el constructor de escenas).</summary>
        public static void EnsureImported(string character)
        {
            if (!IsConfigured(character)) Configure(character);
            bool missing = Clips(ModelPath(character)).Any(c => AssetDatabase.LoadAssetAtPath<AnimationClip>(ClipPath(character, c.name)) == null);
            if (missing) BuildClips(character);
            if (missing || AssetDatabase.LoadAssetAtPath<AnimatorController>(ControllerPath(character)) == null) BuildController(character);
        }

        /// <summary>Al sustituir una malla o sus animaciones, actualiza también las copias de los clips que usa el juego.</summary>
        public static void RefreshCharacter(string character)
        {
            if (!HasModel(character)) throw new System.InvalidOperationException("No se encuentra el modelo de " + character);
            measured.Clear();
            Configure(character);
            BuildClips(character);
            BuildController(character);
            AssetDatabase.SaveAssets();
        }

        public static void EnsureReelImported()
        {
            var importer = AssetImporter.GetAtPath(ReelModel) as ModelImporter;
            if (importer != null && importer.animationType != ModelImporterAnimationType.None) ConfigureProp(ReelModel);
        }

        public static RuntimeAnimatorController LoadController(string character) =>
            AssetDatabase.LoadAssetAtPath<AnimatorController>(ControllerPath(character)) ?? BuildController(character);

        static bool IsConfigured(string character)
        {
            var importer = AssetImporter.GetAtPath(ModelPath(character)) as ModelImporter;
            if (importer == null) return false;
            ModelImporterClipAnimation[] clips = importer.clipAnimations;
            return importer.animationType == ModelImporterAnimationType.Generic && !importer.optimizeGameObjects
                && clips.Length > 0 && clips.Any(c => c.loopTime) && clips.All(c => !c.name.Contains("|"));
        }

        public static void Configure(string character)
        {
            string path = ModelPath(character);
            var importer = AssetImporter.GetAtPath(path) as ModelImporter;
            if (importer == null)
            {
                Debug.LogError($"[El Bosque] No se encontró {path}: cópialo de Art/Personajes/fbx");
                return;
            }
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importAnimation = true;
            importer.animationType = ModelImporterAnimationType.Generic;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            // Mazo, lápiz, carrete y cinta son GameObjects colgados de huesos: la jerarquía tiene que quedar a la vista.
            importer.optimizeGameObjects = false;
            importer.SaveAndReimport();
            CharacterImport.ConfigureClips(path);
        }

        /// <summary>Objeto suelto sin esqueleto (el carrete): solo malla y materiales.</summary>
        static void ConfigureProp(string path)
        {
            var importer = AssetImporter.GetAtPath(path) as ModelImporter;
            if (importer == null)
            {
                Debug.LogError($"[El Bosque] No se encontró {path}: cópialo de Art/Personajes/fbx");
                return;
            }
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importAnimation = false;
            importer.animationType = ModelImporterAnimationType.None;
            importer.SaveAndReimport();
        }

        /// <summary>
        /// Un estado por clip (Reposo de entrada) y la capa de los brazos si hay Llevar. Si el controlador ya existe lo
        /// vacía y lo rehace en el mismo archivo: conserva su GUID y las escenas siguen apuntando a él.
        /// </summary>
        public static AnimatorController BuildController(string character)
        {
            string model = ModelPath(character);
            AnimationClip[] clips = GameClips(character);
            if (clips.Length == 0)
            {
                Debug.LogError($"[El Bosque] {model} no trae clips: impórtalo primero (El Bosque/Importar personajes de la aldea)");
                return null;
            }
            if (!AssetDatabase.IsValidFolder(AnimationFolder)) AssetDatabase.CreateFolder("Assets/_Project/Art", "Animations");
            string path = ControllerPath(character);
            var controller = AssetDatabase.LoadAssetAtPath<AnimatorController>(path);
            if (controller == null) controller = AnimatorController.CreateAnimatorControllerAtPath(path);
            else Clear(controller);
            controller.AddParameter(new AnimatorControllerParameter { name = StepParameter, type = AnimatorControllerParameterType.Float, defaultFloat = 1f });

            AnimatorStateMachine machine = controller.layers[0].stateMachine;
            string entry = new[] { "Reposo", "Latente" }.FirstOrDefault(n => clips.Any(c => c.name == n));
            for (int i = 0; i < clips.Length; i++)
            {
                AnimatorState state = machine.AddState(clips[i].name, new Vector3(300f, 60f * i, 0f));
                state.motion = clips[i];
                if (WalkClips.Contains(clips[i].name))
                {
                    state.speedParameterActive = true;
                    state.speedParameter = StepParameter;
                }
                // De entrada, Reposo; si no hay (la Corteza), Latente; si tampoco, el primero.
                if (clips[i].name == entry || (i == 0 && entry == null)) machine.defaultState = state;
            }

            AnimationClip carry = clips.FirstOrDefault(c => c.name == "Llevar");
            if (carry != null)
            {
                controller.AddLayer(ArmsLayer);
                AnimatorControllerLayer[] layers = controller.layers;
                AnimatorControllerLayer arms = layers[layers.Length - 1];
                arms.avatarMask = BuildArmsMask(character);
                arms.blendingMode = AnimatorLayerBlendingMode.Override;
                arms.defaultWeight = 0f;
                controller.layers = layers;
                // La postura de llevar, quieta (el primer dibujo de Llevar): las piernas y la cabeza siguen a la capa base.
                AnimatorState hold = controller.layers[layers.Length - 1].stateMachine.AddState("Sujetar");
                hold.motion = carry;
                hold.speed = 0f;
                controller.layers[layers.Length - 1].stateMachine.defaultState = hold;
            }
            EditorUtility.SetDirty(controller);
            AssetDatabase.SaveAssets();
            Debug.Log($"[El Bosque] {path}: {clips.Length} estados ({string.Join(", ", clips.Select(c => c.name))}){(carry != null ? " y capa «Brazos»" : "")}");
            return controller;
        }

        /// <summary>Deja el controlador con su capa base vacía: sin estados, parámetros ni más capas.</summary>
        static void Clear(AnimatorController controller)
        {
            while (controller.layers.Length > 1) controller.RemoveLayer(controller.layers.Length - 1);
            foreach (AnimatorControllerParameter parameter in controller.parameters) controller.RemoveParameter(parameter);
            AnimatorStateMachine machine = controller.layers[0].stateMachine;
            foreach (ChildAnimatorState child in machine.states) machine.RemoveState(child.state);
            foreach (AnimatorStateTransition transition in machine.anyStateTransitions) machine.RemoveAnyStateTransition(transition);
        }

        /// <summary>Máscara de transformaciones: solo los huesos de los dos brazos, de la clavícula a la mano.</summary>
        static AvatarMask BuildArmsMask(string character)
        {
            GameObject model = Model(character);
            string node = SkeletonNode(model);
            Transform[] transforms = model.GetComponentsInChildren<Transform>(true);
            // Las rutas, como las de la escena: con el esqueleto ya renombrado.
            var fresh = new AvatarMask { transformCount = transforms.Length };
            for (int i = 0; i < transforms.Length; i++)
            {
                fresh.SetTransformPath(i, Remap(AnimationUtility.CalculateTransformPath(transforms[i], model.transform), node));
                fresh.SetTransformActive(i, ArmBones.Contains(transforms[i].name));
            }
            // Si ya existe se sobrescribe en el mismo archivo (mismo GUID).
            string path = ArmsMaskPath(character);
            var mask = AssetDatabase.LoadAssetAtPath<AvatarMask>(path);
            if (mask == null)
            {
                AssetDatabase.CreateAsset(fresh, path);
                return fresh;
            }
            EditorUtility.CopySerialized(fresh, mask);
            mask.name = System.IO.Path.GetFileNameWithoutExtension(path);
            EditorUtility.SetDirty(mask);
            Object.DestroyImmediate(fresh);
            return mask;
        }

        static AnimationClip[] Clips(string path) =>
            AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__preview__")).ToArray();

        static GameObject Model(string character) => AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath(character));
        static string ClipPath(string character, string clip) => $"{ClipFolder(character)}/{clip}.anim";

        // ---------- Esqueleto renombrado ----------

        /// <summary>El nodo del esqueleto del FBX: el antecesor de Hips que cuelga de la raíz (se llama como el personaje).</summary>
        static string SkeletonNode(GameObject model)
        {
            if (model == null) return null;
            Transform t = model.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "Hips");
            while (t != null && t.parent != model.transform) t = t.parent;
            return t != null ? t.name : null;
        }

        /// <summary>
        /// Renombra el nodo del esqueleto de una copia del modelo y le quita el Avatar al Animator: con él buscaría los huesos
        /// por las rutas antiguas; sin él, un Animator Generic los busca por su ruta en la escena. Se puede repetir.
        /// </summary>
        public static void PrepareSkeleton(GameObject visual, string character)
        {
            string node = SkeletonNode(Model(character));
            Transform skeleton = string.IsNullOrEmpty(node) ? null : visual.transform.Find(node);
            if (skeleton != null) skeleton.name = SkeletonName;
            Animator animator = visual.GetComponent<Animator>();
            if (animator != null) animator.avatar = null;
        }

        static string Remap(string path, string node) =>
            string.IsNullOrEmpty(node) ? path
            : path == node ? SkeletonName
            : path.StartsWith(node + "/") ? SkeletonName + path.Substring(node.Length)
            : path;

        /// <summary>Los clips del controlador: las copias con la ruta del esqueleto renombrado (las hace si faltan).</summary>
        static AnimationClip[] GameClips(string character)
        {
            AnimationClip[] copies = Clips(ModelPath(character)).Select(c => AssetDatabase.LoadAssetAtPath<AnimationClip>(ClipPath(character, c.name))).ToArray();
            return copies.All(c => c != null) ? copies : BuildClips(character);
        }

        /// <summary>
        /// Copia cada clip del FBX en Art/Animations/&lt;Personaje&gt;/&lt;Clip&gt;.anim, con todas sus curvas y la ruta del esqueleto
        /// cambiada. Si la copia ya existe la sobrescribe en el mismo archivo (mismo GUID).
        /// </summary>
        static AnimationClip[] BuildClips(string character)
        {
            string node = SkeletonNode(Model(character));
            if (!AssetDatabase.IsValidFolder(AnimationFolder)) AssetDatabase.CreateFolder("Assets/_Project/Art", "Animations");
            if (!AssetDatabase.IsValidFolder(ClipFolder(character))) AssetDatabase.CreateFolder(AnimationFolder, character);
            var result = new List<AnimationClip>();
            foreach (AnimationClip source in Clips(ModelPath(character)))
            {
                EditorCurveBinding[] bindings = AnimationUtility.GetCurveBindings(source);
                AnimationCurve[] curves = bindings.Select(b => AnimationUtility.GetEditorCurve(source, b)).ToArray();
                for (int i = 0; i < bindings.Length; i++) bindings[i].path = Remap(bindings[i].path, node);
                var fresh = new AnimationClip { name = source.name, frameRate = source.frameRate };
                AnimationUtility.SetEditorCurves(fresh, bindings, curves);
                AnimationUtility.SetAnimationClipSettings(fresh, AnimationUtility.GetAnimationClipSettings(source));
                var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(ClipPath(character, source.name));
                if (clip == null)
                {
                    AssetDatabase.CreateAsset(fresh, ClipPath(character, source.name));
                    clip = fresh;
                }
                else
                {
                    EditorUtility.CopySerialized(fresh, clip);
                    EditorUtility.SetDirty(clip);
                    Object.DestroyImmediate(fresh);
                }
                result.Add(clip);
            }
            AssetDatabase.SaveAssets();
            return result.ToArray();
        }

        // ---------- Medidas de los clips ----------

        /// <summary>Copia del modelo en una escena de vista previa: no ensucia la escena abierta.</summary>
        static GameObject PreviewInstance(GameObject model, UnityEngine.SceneManagement.Scene scene) =>
            (GameObject)PrefabUtility.InstantiatePrefab(model, scene);

        static float Measure(string character, string what, string clipName, System.Func<AnimationClip, GameObject, float> measure)
        {
            string key = $"{character}/{what}";
            if (measured.TryGetValue(key, out float known)) return known;
            AnimationClip clip = Clips(ModelPath(character)).FirstOrDefault(c => c.name == clipName);
            float value = 0f;
            if (clip != null && clip.length > 0f)
            {
                var scene = EditorSceneManager.NewPreviewScene();
                try { value = measure(clip, PreviewInstance(Model(character), scene)); }
                finally { EditorSceneManager.ClosePreviewScene(scene); }
            }
            measured[key] = value;
            return value;
        }

        /// <summary>
        /// Metros por segundo a los que <paramref name="clipName"/> (Caminar, Llevar, Correr) no patina: lo que recorre cada pie
        /// adelante y atrás respecto a la raíz, por dos pasos por ciclo. 0 si el personaje no tiene ese clip.
        /// </summary>
        public static float ClipSpeed(string character, string clipName) => Measure(character, clipName, clipName, (clip, instance) =>
        {
            Transform[] feet = instance.GetComponentsInChildren<Transform>(true).Where(t => t.name == "LeftFoot" || t.name == "RightFoot").ToArray();
            int samples = Mathf.Max(16, Mathf.RoundToInt(clip.length * clip.frameRate) * 2);
            float stride = 0f;
            foreach (Transform foot in feet)
            {
                float low = float.MaxValue, high = float.MinValue;
                for (int k = 0; k <= samples; k++)
                {
                    clip.SampleAnimation(instance, clip.length * k / samples);
                    float z = instance.transform.InverseTransformPoint(foot.position).z;
                    low = Mathf.Min(low, z);
                    high = Mathf.Max(high, z);
                }
                stride += (high - low) / feet.Length;
            }
            return 2f * stride / clip.length;
        });

        /// <summary>
        /// Hacia dónde apunta la mano en lo alto de Senalar, en grados respecto al frente (+ = a su derecha): con ella
        /// NpcAnimator.PlayTowards gira el cuerpo para que la mano quede hacia el sitio. 0 si no tiene Senalar.
        /// </summary>
        public static float PointingAngle(string character) => Measure(character, "apunta", "Senalar", (clip, instance) =>
        {
            Transform root = instance.transform;
            Vector3 At(string bone)
            {
                Transform t = instance.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == bone);
                return t != null ? root.InverseTransformPoint(t.position) : Vector3.zero;
            }
            Vector3 leftRest = At("LeftHand"), rightRest = At("RightHand");
            // El brazo está arriba entre el 28 % y el 70 % del clip (personaje_base.clip_senalar).
            clip.SampleAnimation(instance, clip.length * 0.5f);
            bool left = (At("LeftHand") - leftRest).sqrMagnitude > (At("RightHand") - rightRest).sqrMagnitude;
            Vector3 arm = left ? At("LeftHand") - At("LeftArm") : At("RightHand") - At("RightArm");
            return new Vector2(arm.x, arm.z).sqrMagnitude > 1e-6f ? Mathf.Atan2(arm.x, arm.z) * Mathf.Rad2Deg : 0f;
        });

        // ---------- Comprobación ----------

        [MenuItem("El Bosque/Personajes: comprobar clips")]
        static void CheckMenu() => Check();

        /// <summary>
        /// Comprueba las copias de los clips en una escena de vista previa: cada curva encuentra su hueso con el esqueleto
        /// renombrado y sin Avatar, y en cinco momentos de cada clip el Animator deja la misma pose (todos los huesos) que el
        /// clip del FBX en el modelo sin tocar. Si el original no llega a moverse, la comparación no vale y también falla.
        /// Empieza por «OK» o por «FALLA».
        /// </summary>
        public static string Check()
        {
            bool good = true;
            var detail = new StringBuilder();
            foreach (string character in Characters)
            {
                GameObject model = Model(character);
                string node = SkeletonNode(model);
                if (node == null)
                {
                    good = false;
                    detail.Append($" {character}: sin modelo o sin Hips;");
                    continue;
                }
                var scene = EditorSceneManager.NewPreviewScene();
                try
                {
                    GameObject original = PreviewInstance(model, scene), renamed = PreviewInstance(model, scene);
                    PrepareSkeleton(renamed, character);
                    foreach (GameObject go in new[] { original, renamed }) go.GetComponent<Animator>().cullingMode = AnimatorCullingMode.AlwaysAnimate;
                    // Mismo modelo, mismo orden.
                    Transform[] a = original.GetComponentsInChildren<Transform>(true), b = renamed.GetComponentsInChildren<Transform>(true);
                    Quaternion[] rest = a.Select(t => t.localRotation).ToArray();
                    AnimationClip[] copies = GameClips(character);
                    var still = new List<string>();
                    int lost = 0;
                    float angle = 0f, offset = 0f, movedMost = 0f;
                    foreach (AnimationClip source in Clips(ModelPath(character)))
                    {
                        AnimationClip copy = copies.First(c => c.name == source.name);
                        EditorCurveBinding[] bindings = AnimationUtility.GetCurveBindings(copy);
                        lost += bindings.Count(x => AnimationUtility.GetAnimatedObject(renamed, x) == null);
                        float moved = 0f;
                        for (int k = 0; k < 5; k++)
                        {
                            float time = source.length * (k + 0.5f) / 5f;
                            PlayableGraph first = Evaluate(original.GetComponent<Animator>(), source, time), second = Evaluate(renamed.GetComponent<Animator>(), copy, time);
                            for (int i = 0; i < a.Length; i++)
                            {
                                moved = Mathf.Max(moved, Quaternion.Angle(a[i].localRotation, rest[i]));
                                angle = Mathf.Max(angle, Quaternion.Angle(a[i].localRotation, b[i].localRotation));
                                offset = Mathf.Max(offset, (a[i].localPosition - b[i].localPosition).magnitude);
                            }
                            first.Destroy();
                            second.Destroy();
                        }
                        if (moved < 0.5f) still.Add(source.name);
                        movedMost = Mathf.Max(movedMost, moved);
                    }
                    // Un clip casi quieto (Latente) no invalida la prueba; que no se mueva ninguno, sí.
                    bool fine = lost == 0 && movedMost >= 0.5f && angle < 0.5f && offset < 0.001f;
                    good &= fine;
                    detail.Append($" {character}: {copies.Length} clips, {lost} curvas sin hueso, diferencia máxima {angle:F3}° y {offset * 1000f:F2} mm"
                        + (still.Count > 0 ? $", casi quietos en la prueba: {string.Join(", ", still)}" : "") + (fine ? ";" : " — MAL;"));
                }
                finally
                {
                    EditorSceneManager.ClosePreviewScene(scene);
                }
            }
            string report = (good ? "OK" : "FALLA") + detail;
            if (good) Debug.Log($"[El Bosque] Personajes, clips con el esqueleto renombrado: {report}");
            else Debug.LogError($"[El Bosque] Personajes, clips con el esqueleto renombrado: {report}");
            return report;
        }

        /// <summary>Pone un clip en un instante con el Animator (como en el juego); hay que destruir el grafo después de leer la pose.</summary>
        static PlayableGraph Evaluate(Animator animator, AnimationClip clip, float time)
        {
            PlayableGraph graph = PlayableGraph.Create("Comprobar personajes");
            graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            AnimationClipPlayable playable = AnimationClipPlayable.Create(graph, clip);
            AnimationPlayableOutput.Create(graph, "Pose", animator).SetSourcePlayable(playable);
            playable.SetTime(time);
            graph.Evaluate(0f);
            return graph;
        }
    }
}
