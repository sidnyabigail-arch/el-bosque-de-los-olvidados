using System.IO;
using System.Linq;
using System.Text;
using ElBosque.Combat;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Importa los personajes chibi generados en Blender (Art/scripts) como Humanoid con un mapeo fijo
    /// de sus huesos estilo Mixamo. El mapeo automático confunde las orejas con los ojos, y con un
    /// mapeo común las animaciones se pueden compartir entre todos los personajes bípedos.
    /// Malla, esqueleto y clips viven en el mismo FBX (Art/scripts/gato_animaciones_v2.py → Art/Personajes/fbx/Gato_Animado.fbx,
    /// copiado aquí como Gato.fbx sin cambiar su .meta: tools/pendiente/gato/instalar.sh).
    /// Tras exportar desde Blender: menú «El Bosque/Importar gato».
    /// El gato de Tripo (2026-11-26) lleva una sola malla con un material y su textura pintada sobre la UV: el material del
    /// FBX se cambia por <see cref="CatMaterial"/> (sombreador ElBosque/DibujoPersonaje, que lee la UV), que vive en una
    /// carpeta Resources para que Player/CatLook lo ponga en las escenas guardadas con el gato antiguo. El avatar se crea
    /// con los brazos en cruz (el reposo del modelo es una A) para que los límites de músculo no recorten los brazos
    /// arriba, y los clips llevan todos los huesos que Humanoid no conoce (cola, orejas, bufanda, campanita, bolso, dedos).
    /// </summary>
    public static class CharacterImport
    {
        const string CatModel = "Assets/_Project/Art/Models/Gato.fbx";
        const string CatController = "Assets/_Project/Art/Animations/Gato.controller";
        const string TempController = "Assets/_Project/Art/Animations/Gato_rehaciendo.controller";
        /// <summary>Material del gato con textura (Player/CatLook lo carga por su nombre de Resources).</summary>
        public const string CatMaterial = "Assets/_Project/Materials/Personajes/Resources/Gato Textura.mat";
        const string CatTextures = "Assets/_Project/Art/Textures/Personajes";
        /// <summary>La textura de Tripo sin la luz naranja pintada (Art/scripts/gato_tripo_textura.py): la que se usa.</summary>
        public const string CatTextureNeutral = CatTextures + "/gato_tripo_color_neutro.png";
        /// <summary>La de Tripo tal cual, con su contraluz pintado.</summary>
        public const string CatTextureOriginal = CatTextures + "/gato_tripo_color.png";
        const string TexturedShader = "ElBosque/DibujoPersonaje";
        const float WalkThreshold = 2.2f;
        const float RunThreshold = 3.8f;
        /// <summary>Marcha lenta (stick a medias): el mismo ciclo, más despacio, para que no resbale.</summary>
        const float SlowWalkThreshold = 1.0f;
        /// <summary>
        /// Tope de la aceleración de un ciclo para que no resbale: más deprisa, las piernas del chibi se emborronan. Con los
        /// ciclos de gato_chibi.py (2026-11-26) la marcha necesitaría ×2,9 y se queda en este tope: sigue resbalando algo
        /// hasta que lleguen los clips con la zancada del contrato (CatMoves.Clips).
        /// </summary>
        const float MaxStrideScale = 1.6f;

        static readonly (string bone, string human)[] Map =
        {
            ("Hips", "Hips"), ("Spine", "Spine"), ("Spine1", "Chest"), ("Neck", "Neck"), ("Head", "Head"),
            ("LeftUpLeg", "LeftUpperLeg"), ("LeftLeg", "LeftLowerLeg"), ("LeftFoot", "LeftFoot"), ("LeftToeBase", "LeftToes"),
            ("RightUpLeg", "RightUpperLeg"), ("RightLeg", "RightLowerLeg"), ("RightFoot", "RightFoot"), ("RightToeBase", "RightToes"),
            ("LeftShoulder", "LeftShoulder"), ("LeftArm", "LeftUpperArm"), ("LeftForeArm", "LeftLowerArm"), ("LeftHand", "LeftHand"),
            ("RightShoulder", "RightShoulder"), ("RightArm", "RightUpperArm"), ("RightForeArm", "RightLowerArm"), ("RightHand", "RightHand"),
        };

        /// <summary>
        /// Ciclos (el resto son acciones de un disparo que vuelven a la locomoción). Hablar, Martillar y Llevar son de los
        /// personajes de la aldea (NpcImport); su Senalar y la Sorpresa de Pip van una sola vez.
        /// </summary>
        static readonly string[] Loops =
        {
            "Reposo", "Caminar", "Correr", "Alcanzar", "Empujar", "Dormir",
            // Personajes de la aldea (NpcImport): Pip corre con el carrete y lo recoge en bucle; Tropezar y Oreja, una vez.
            "Hablar", "Martillar", "Llevar", "CorrerCarrete", "Recoger",
            // La Corteza: Latente; Emerger, Cargar, Golpe, Recuperar, Aturdida y Desarmada, una vez.
            "Latente",
        };

        /// <summary>Acciones de un disparo: disparador del Animator y clip.</summary>
        static readonly (string trigger, string clip)[] OneShots =
        {
            ("Ataque", "Ataque"), ("Esquiva", "Esquiva"), ("Impacto", "Impacto"), ("Usar", "Usar"),
            ("Resonar", "Resonar"), ("Subir", "Subir"), ("Despertar", "Despertar"),
        };

        /// <summary>Lo que dijo la última importación del gato (material, avatar, brazos en cruz, clips y máscaras).</summary>
        public static string LastImportSummary { get; private set; } = "";

        [MenuItem("El Bosque/Importar gato")]
        public static void ImportCat()
        {
            var summary = new StringBuilder();
            AssetDatabase.ImportAsset(CatModel, ImportAssetOptions.ForceUpdate);
            if (IsTexturedCat())
            {
                Material material = EnsureCatMaterial();
                summary.AppendLine(RemapMaterials(CatModel, material));
            }
            else summary.AppendLine("Modelo con varios materiales (el gato antiguo): sin textura ni material nuevo.");
            summary.AppendLine(ConfigureHumanoid(CatModel));
            ConfigureClips(CatModel);
            summary.AppendLine(DescribeClips(CatModel));
            BuildCatController();
            summary.Append(LastSummary);
            LastImportSummary = summary.ToString();
            Debug.Log("[El Bosque] Gato importado:\n" + LastImportSummary);
        }

        /// <summary>El FBX del gato es el de Tripo: una sola malla con un solo material (el antiguo tiene diez).</summary>
        static bool IsTexturedCat()
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(CatModel);
            SkinnedMeshRenderer renderer = model != null ? model.GetComponentInChildren<SkinnedMeshRenderer>(true) : null;
            return renderer != null && renderer.sharedMesh != null && renderer.sharedMesh.subMeshCount == 1 && renderer.sharedMesh.uv.Length > 0;
        }

        [MenuItem("El Bosque/Gato: textura sin la luz pintada")]
        static void UseNeutralTexture() => SetCatTexture(CatTextureNeutral);

        [MenuItem("El Bosque/Gato: textura original de Tripo")]
        static void UseOriginalTexture() => SetCatTexture(CatTextureOriginal);

        /// <summary>Cambia la textura del material del gato (las dos están importadas igual).</summary>
        public static void SetCatTexture(string texturePath)
        {
            Material material = EnsureCatMaterial();
            ConfigureCatTexture(texturePath);
            material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(texturePath));
            EditorUtility.SetDirty(material);
            AssetDatabase.SaveAssets();
            Debug.Log($"[El Bosque] Gato Textura usa {texturePath}");
        }

        /// <summary>
        /// El material del gato con su textura (lo crea la primera vez; después solo comprueba el sombreador y que tenga
        /// textura: los ajustes que se hagan a mano se conservan).
        /// </summary>
        public static Material EnsureCatMaterial()
        {
            Shader shader = Shader.Find(TexturedShader);
            if (shader == null) throw new System.InvalidOperationException($"Falta el sombreador {TexturedShader} (Shaders/DibujoPersonaje.shader)");
            string folder = Path.GetDirectoryName(CatMaterial).Replace('\\', '/');
            if (!AssetDatabase.IsValidFolder(folder)) AssetDatabase.CreateFolder(Path.GetDirectoryName(folder).Replace('\\', '/'), Path.GetFileName(folder));
            var material = AssetDatabase.LoadAssetAtPath<Material>(CatMaterial);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, CatMaterial);
            }
            else if (material.shader != shader) material.shader = shader;
            if (material.GetTexture("_BaseMap") == null)
            {
                ConfigureCatTexture(CatTextureNeutral);
                material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(CatTextureNeutral));
            }
            EditorUtility.SetDirty(material);
            AssetDatabase.SaveAssets();
            return material;
        }

        /// <summary>
        /// La textura del atlas: color (sRGB), con mipmaps y filtro trilineal (el sombreador limita el mip), sin repetir y
        /// con la compresión de más calidad (con la normal, los bloques de 4×4 mezclarían islas vecinas de otro color).
        /// </summary>
        static void ConfigureCatTexture(string path)
        {
            if (!(AssetImporter.GetAtPath(path) is TextureImporter importer)) return;
            importer.textureType = TextureImporterType.Default;
            importer.sRGBTexture = true;
            importer.alphaSource = TextureImporterAlphaSource.None;
            importer.mipmapEnabled = true;
            importer.mipmapFilter = TextureImporterMipFilter.BoxFilter;
            importer.ignoreMipmapLimit = true;
            importer.filterMode = FilterMode.Trilinear;
            importer.anisoLevel = 4;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.maxTextureSize = 2048;
            importer.textureCompression = TextureImporterCompression.CompressedHQ;
            importer.SaveAndReimport();
        }

        /// <summary>Cada material del FBX pasa a ser el del gato (el de Tripo tiene uno, «Textura»).</summary>
        static string RemapMaterials(string path, Material material)
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            var names = AssetDatabase.LoadAllAssetsAtPath(path).OfType<Material>().Select(m => m.name)
                .Concat(importer.GetExternalObjectMap().Keys.Where(k => k.type == typeof(Material)).Select(k => k.name)).Distinct().ToArray();
            foreach (string name in names)
                importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), name), material);
            importer.SaveAndReimport();
            return $"Material: {string.Join(", ", names)} → {Path.GetFileName(CatMaterial)} ({TexturedShader}, {AssetDatabase.GetAssetPath(material.GetTexture("_BaseMap"))})";
        }

        /// <summary>
        /// Humanoid con el mapeo fijo y el avatar de este modelo. La pose de referencia del avatar es la del modelo con los
        /// brazos en cruz (<see cref="ArmsAcross"/>): los límites de músculo de Humanoid se miden desde esa cruz, y con el
        /// reposo en A como referencia (el de Tripo cuelga los brazos a 48° de la vertical) los brazos arriba de Ataque3 y
        /// Despertar se pasarían del tope. La malla y los clips no cambian: solo la referencia del avatar.
        /// </summary>
        public static string ConfigureHumanoid(string path)
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importAnimation = true;
            importer.animationType = ModelImporterAnimationType.Human;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;

            // La pose del modelo tal como sale de Blender, en una escena aparte (no ensucia la escena abierta), con los brazos
            // llevados a la cruz. El nombre de la raíz, como siempre («Gato(Clone)»): no choca con el del esqueleto («Gato»).
            var scene = EditorSceneManager.NewPreviewScene();
            SkeletonBone[] skeleton;
            string arms;
            try
            {
                var instance = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path), scene);
                instance.name += "(Clone)";
                instance.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                arms = ArmsAcross(instance.transform);
                skeleton = instance.GetComponentsInChildren<Transform>(true)
                    .Select(t => new SkeletonBone { name = t.name, position = t.localPosition, rotation = t.localRotation, scale = t.localScale })
                    .ToArray();
            }
            finally
            {
                EditorSceneManager.ClosePreviewScene(scene);
            }

            HumanDescription description = importer.humanDescription;
            description.human = Map.Select(m => new HumanBone { boneName = m.bone, humanName = m.human, limit = WideLimit(m.human) }).ToArray();
            description.skeleton = skeleton;
            importer.humanDescription = description;
            importer.SaveAndReimport();

            Avatar avatar = AvatarOf(path);
            string result = $"Avatar {(avatar != null && avatar.isValid && avatar.isHuman ? "humanoide válido" : "NO válido")}; {arms}; límites de músculo ×{LimitScale} los de Unity";
            Debug.Log($"[El Bosque] {path}: {result}");
            return result;
        }

        /// <summary>
        /// Cuántas veces los límites de músculo por defecto de Unity se dan a cada hueso. Los clips solo se reproducen en este
        /// mismo avatar (no se pasan a otro), así que unos límites más anchos no cambian nada de lo que cabe y solo evitan
        /// recortes: con los de Unity, Correr se pasaba en el pie (Up-Down 2,5 veces el tope, Twist 2,2; las puntas de los pies
        /// quedaban a 4,8 cm de donde las pone Blender) y Derrota, Empujar, Esquiva y Ataque3 en rodillas, pies y manos.
        /// </summary>
        const float LimitScale = 2.5f;

        static HumanLimit WideLimit(string humanName)
        {
            int bone = System.Array.IndexOf(HumanTrait.BoneName, humanName);
            Vector3 min = Vector3.zero, max = Vector3.zero;
            bool any = false;
            for (int dof = 0; dof < 3; dof++)
            {
                int muscle = bone < 0 ? -1 : HumanTrait.MuscleFromBone(bone, dof);
                if (muscle < 0) continue;
                any = true;
                min[dof] = Mathf.Max(-175f, HumanTrait.GetMuscleDefaultMin(muscle) * LimitScale);
                max[dof] = Mathf.Min(175f, HumanTrait.GetMuscleDefaultMax(muscle) * LimitScale);
            }
            return any ? new HumanLimit { useDefaultValues = false, min = min, max = max, center = Vector3.zero } : new HumanLimit { useDefaultValues = true };
        }

        /// <summary>
        /// Lleva brazo, antebrazo y mano de cada lado a la horizontal, hacia fuera (la cruz que Humanoid toma como referencia;
        /// es lo que hace «Enforce T-Pose» en la ventana del avatar). Gira cada hueso en el mundo lo justo para que su hijo
        /// quede en la línea del hombro; los hombros y lo demás no se tocan. Devuelve cuánto bajaban los brazos.
        /// </summary>
        static string ArmsAcross(Transform root)
        {
            var found = root.GetComponentsInChildren<Transform>(true).GroupBy(t => t.name).ToDictionary(g => g.Key, g => g.First());
            var report = new StringBuilder("brazos en cruz para el avatar:");
            foreach (string side in new[] { "Left", "Right" })
            {
                if (!found.TryGetValue(side + "Arm", out Transform arm) || !found.TryGetValue(side + "ForeArm", out Transform fore) || !found.TryGetValue(side + "Hand", out Transform hand))
                {
                    report.Append($" falta el brazo {side}");
                    continue;
                }
                Vector3 outward = new Vector3(Mathf.Sign(root.InverseTransformPoint(fore.position).x - root.InverseTransformPoint(arm.position).x), 0f, 0f);
                outward = root.TransformDirection(outward);
                float drop = Vector3.Angle(fore.position - arm.position, outward);
                Transform tip = hand.childCount > 0 ? hand.GetChild(0) : null;
                foreach ((Transform bone, Transform child) in new[] { (arm, fore), (fore, hand), (hand, tip) })
                {
                    if (child == null) continue;
                    Vector3 along = child.position - bone.position;
                    if (along.sqrMagnitude < 1e-8f) continue;
                    bone.rotation = Quaternion.FromToRotation(along, outward) * bone.rotation;
                }
                report.Append($" {side} {drop:0}° desde la cruz");
            }
            return report.ToString();
        }

        /// <summary>Resumen de los clips: dibujos, bucle y si llevan las curvas de los huesos que Humanoid no conoce.</summary>
        static string DescribeClips(string path)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            Animator animator = model.GetComponentInChildren<Animator>();
            var human = new System.Collections.Generic.HashSet<Transform>();
            if (animator != null && animator.isHuman)
                foreach (HumanBodyBones b in System.Enum.GetValues(typeof(HumanBodyBones)))
                    if (b != HumanBodyBones.LastBone && animator.GetBoneTransform(b) != null) human.Add(animator.GetBoneTransform(b));
            string[] extra = model.GetComponentsInChildren<Transform>(true)
                .Where(t => t != model.transform && t.parent != model.transform && !human.Contains(t) && t.GetComponent<Renderer>() == null)
                .Select(t => AnimationUtility.CalculateTransformPath(t, model.transform)).ToArray();
            var sb = new StringBuilder($"Clips ({extra.Length} huesos fuera de Humanoid):");
            foreach (AnimationClip clip in Clips(path).OrderBy(c => c.name))
            {
                var paths = new System.Collections.Generic.HashSet<string>(AnimationUtility.GetCurveBindings(clip).Select(b => b.path));
                int with = extra.Count(p => paths.Contains(p));
                sb.Append($" {clip.name} {Mathf.RoundToInt(clip.length * clip.frameRate)} f{(clip.isLooping ? " bucle" : "")} extra {with}/{extra.Length};");
            }
            return sb.ToString();
        }

        /// <summary>
        /// Un clip por acción de Blender, con su nombre y si es ciclo. Las caderas conservan su altura y
        /// su balanceo del clip: el movimiento real lo pone CatMotor, no la animación.
        /// </summary>
        public static void ConfigureClips(string path)
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            // Humanoid solo convierte en músculos sus huesos: los demás (cola, orejas, bufanda, campanita, bolso, dedos) entran
            // como curvas de transformación si la máscara del clip los lleva. Máscara con todo el modelo, explícita.
            AvatarMask mask = null;
            if (importer.animationType == ModelImporterAnimationType.Human)
            {
                mask = new AvatarMask();
                mask.AddTransformPath(AssetDatabase.LoadAssetAtPath<GameObject>(path).transform, true);
            }
            importer.clipAnimations = importer.defaultClipAnimations.Select(take =>
            {
                if (mask != null)
                {
                    // Sin «Create From This Model» la máscara no se guarda y el clip Humanoid queda solo con músculos.
                    take.maskType = ClipAnimationMaskType.CreateFromThisModel;
                    take.ConfigureClipFromMask(mask);
                }
                string name = take.takeName.Contains("|") ? take.takeName.Substring(take.takeName.LastIndexOf('|') + 1) : take.takeName;
                take.name = name;
                take.loopTime = Loops.Contains(name);
                take.loopPose = take.loopTime;
                take.lockRootRotation = true;
                take.keepOriginalOrientation = true;
                take.lockRootHeightY = true;
                take.keepOriginalPositionY = true;
                take.lockRootPositionXZ = true;
                take.keepOriginalPositionXZ = true;
                return take;
            }).ToArray();
            importer.SaveAndReimport();
            Debug.Log($"[El Bosque] {path}: {Clips(path).Length} clips ({string.Join(", ", Clips(path).Select(c => c.name))})");
        }

        /// <summary>Lo que montó la última vez <see cref="BuildCatController"/>: cada estado, su clip y si es sustituto.</summary>
        public static string LastSummary { get; private set; } = "";

        [MenuItem("El Bosque/Gato: rehacer el controlador (sin reimportar)")]
        static void RebuildMenu()
        {
            BuildCatController();
            Debug.Log("[El Bosque] Gato.controller rehecho:\n" + LastSummary);
        }

        /// <summary>
        /// Locomoción por velocidad, continua: reposo, marcha lenta (1 m/s), marcha (2,2 m/s) y carrera (3,8 m/s); cada ciclo
        /// con la escala de tiempo que hace que sus pies no resbalen a esa velocidad (se mide en el clip: lo que recorre cada pie
        /// respecto a la raíz). Empujar y alcanzar mientras duran; las acciones de un disparo de siempre, desde cualquier estado,
        /// con su disparador (las usan también los cortos); y los estados de la tabla de clips de <see cref="CatMoves"/> (golpe,
        /// revés, remate, esquiva atrás, derrota, giro, frenada, arranque), que CatAnimation pone por su nombre. Cada estado
        /// usa su clip definitivo si el FBX lo trae con los dibujos que pide la tabla; si no, el sustituto a su velocidad (y en
        /// espejo si se indica). Se rehace sin cambiar el GUID del archivo: las escenas, que lo usan, no pierden la referencia.
        /// </summary>
        public static AnimatorController BuildCatController()
        {
            AnimationClip[] clips = Clips(CatModel);
            AnimationClip Clip(string name) => clips.FirstOrDefault(c => c.name == name);
            var summary = new StringBuilder();

            if (!AssetDatabase.IsValidFolder("Assets/_Project/Art/Animations")) AssetDatabase.CreateFolder("Assets/_Project/Art", "Animations");
            bool inPlace = AssetDatabase.LoadAssetAtPath<AnimatorController>(CatController) != null;
            string path = inPlace ? TempController : CatController;
            AssetDatabase.DeleteAsset(TempController);
            if (!inPlace) AssetDatabase.DeleteAsset(CatController);
            var controller = AnimatorController.CreateAnimatorControllerAtPath(path);
            controller.AddParameter("Velocidad", AnimatorControllerParameterType.Float);
            controller.AddParameter("Empujando", AnimatorControllerParameterType.Bool);
            controller.AddParameter("Sosteniendo", AnimatorControllerParameterType.Bool);
            foreach ((string trigger, _) in OneShots) controller.AddParameter(trigger, AnimatorControllerParameterType.Trigger);

            AnimatorStateMachine machine = controller.layers[0].stateMachine;
            AnimatorState locomotion = controller.CreateBlendTreeInController("Locomoción", out BlendTree tree, 0);
            tree.blendType = BlendTreeType.Simple1D;
            tree.blendParameter = "Velocidad";
            tree.useAutomaticThresholds = false;
            AnimationClip walk = Definitive(Clip("Caminar"), CatMoves.ClipFor("Caminar")) ?? Clip("Caminar");
            AnimationClip run = Definitive(Clip("Correr"), CatMoves.ClipFor("Correr")) ?? Clip("Correr");
            float walkNatural = NaturalSpeed(walk);
            float runNatural = NaturalSpeed(run);
            float walkScale = StrideScale(WalkThreshold, walkNatural);
            float runScale = StrideScale(RunThreshold, runNatural);
            tree.AddChild(Clip("Reposo"), 0f);
            tree.AddChild(walk, SlowWalkThreshold);
            tree.AddChild(walk, WalkThreshold);
            tree.AddChild(run, RunThreshold);
            ChildMotion[] children = tree.children;
            children[1].timeScale = walkScale * SlowWalkThreshold / WalkThreshold;
            children[2].timeScale = walkScale;
            children[3].timeScale = runScale;
            tree.children = children;
            machine.defaultState = locomotion;
            summary.AppendLine($"Locomoción: Caminar no resbala a {walkNatural:0.00} m/s a 1× → ×{walkScale:0.00} a {WalkThreshold} m/s (resbala {Slip(WalkThreshold, walkNatural * walkScale)}); Correr a {runNatural:0.00} m/s → ×{runScale:0.00} a {RunThreshold} m/s (resbala {Slip(RunThreshold, runNatural * runScale)})");

            AddHeld(machine, locomotion, "Empujar", Clip("Empujar"), "Empujando");
            AddHeld(machine, locomotion, "Alcanzar", Clip("Alcanzar"), "Sosteniendo");

            foreach ((string trigger, string clip) in OneShots)
            {
                AnimatorState state = machine.AddState(trigger);
                CatMoves.ClipSpec spec = CatMoves.ClipFor(trigger);
                if (spec != null) summary.AppendLine(Assign(state, spec, Clip));
                else state.motion = Clip(clip);
                AnimatorStateTransition enter = machine.AddAnyStateTransition(state);
                enter.AddCondition(AnimatorConditionMode.If, 0f, trigger);
                enter.duration = 0.05f;
                enter.hasExitTime = false;
                // Golpes seguidos: cada uno vuelve a empezar el zarpazo.
                enter.canTransitionToSelf = trigger == "Ataque";
                AnimatorStateTransition exit = state.AddTransition(locomotion);
                exit.hasExitTime = true;
                exit.exitTime = 0.85f;
                exit.duration = 0.12f;
            }

            // Los de la tabla que no son de disparador: CatAnimation los pone por su nombre y vuelve a la locomoción al acabar.
            foreach (CatMoves.ClipSpec spec in CatMoves.Clips)
            {
                if (spec.Loop || OneShots.Any(o => o.trigger == spec.State)) continue;
                AnimatorState state = machine.AddState(spec.State);
                summary.AppendLine(Assign(state, spec, Clip));
                // La derrota se sostiene hasta el fundido; el resto, por si nadie lo quita, vuelve solo.
                if (spec.State == CatMoves.Defeat.State) continue;
                AnimatorStateTransition exit = state.AddTransition(locomotion);
                exit.hasExitTime = true;
                exit.exitTime = 0.95f;
                exit.duration = 0.1f;
                // La media vuelta está animada hacia la izquierda: hacia la derecha, el mismo clip en espejo (Humanoid
                // espeja los músculos; la cola, el cabo y lo demás que no es Humanoid suenan igual que hacia la izquierda).
                if (spec.State != CatMoves.Locomotion.PivotState) continue;
                AnimatorState right = machine.AddState(CatMoves.Locomotion.PivotRightState);
                right.motion = state.motion;
                right.speed = state.speed;
                right.mirror = !state.mirror;
                AnimatorStateTransition rightExit = right.AddTransition(locomotion);
                rightExit.hasExitTime = true;
                rightExit.exitTime = 0.95f;
                rightExit.duration = 0.1f;
                summary.AppendLine($"{CatMoves.Locomotion.PivotRightState}: {(state.motion != null ? state.motion.name : "-")} en espejo{(right.mirror ? "" : " (el sustituto ya iba en espejo: sin espejo)")}");
            }
            AssetDatabase.SaveAssets();

            if (inPlace)
            {
                // El contenido nuevo encima del archivo de siempre (su .meta, con el GUID, se queda).
                File.Copy(TempController, CatController, true);
                AssetDatabase.DeleteAsset(TempController);
                AssetDatabase.ImportAsset(CatController, ImportAssetOptions.ForceUpdate);
                controller = AssetDatabase.LoadAssetAtPath<AnimatorController>(CatController);
                // Copiado del temporal, se llamaría «Gato_rehaciendo» por dentro.
                if (controller.name != "Gato")
                {
                    controller.name = "Gato";
                    EditorUtility.SetDirty(controller);
                    AssetDatabase.SaveAssets();
                }
            }
            LastSummary = summary.ToString();
            return controller;
        }

        /// <summary>El clip definitivo si existe con los dibujos que pide la tabla; si no, null.</summary>
        static AnimationClip Definitive(AnimationClip clip, CatMoves.ClipSpec spec)
        {
            if (clip == null || spec == null) return clip;
            int frames = Mathf.RoundToInt(clip.length * clip.frameRate);
            return frames == spec.Frames ? clip : null;
        }

        /// <summary>Pone en el estado el clip definitivo o el sustituto, y devuelve la línea del resumen.</summary>
        static string Assign(AnimatorState state, CatMoves.ClipSpec spec, System.Func<string, AnimationClip> find)
        {
            AnimationClip definitive = Definitive(find(spec.Clip), spec);
            if (definitive != null)
            {
                state.motion = definitive;
                state.speed = 1f;
                state.mirror = false;
                return $"{spec.State}: {spec.Clip} ({spec.Frames} f), definitivo";
            }
            AnimationClip substitute = find(spec.Substitute);
            state.motion = substitute;
            state.speed = spec.SubstituteSpeed;
            state.mirror = spec.SubstituteMirror;
            return $"{spec.State}: falta {spec.Clip} de {spec.Frames} f → {spec.Substitute}{(substitute == null ? " (¡NO ESTÁ!)" : "")} ×{spec.SubstituteSpeed:0.00}{(spec.SubstituteMirror ? " en espejo" : "")}";
        }

        static string Slip(float speed, float covered) => covered > 0.05f ? $"{Mathf.Max(0f, speed - covered) / speed:P0}" : "?";

        /// <summary>Escala de tiempo para que un ciclo que no resbala a <paramref name="natural"/> m/s no resbale a <paramref name="speed"/>.</summary>
        static float StrideScale(float speed, float natural) => natural > 0.2f ? Mathf.Clamp(speed / natural, 0.6f, MaxStrideScale) : 1f;

        /// <summary>
        /// Metros por segundo a los que un ciclo de marcha o carrera no resbala: lo que recorre cada pie adelante y atrás
        /// respecto a la raíz, por dos pasos por ciclo (como NpcImport.ClipSpeed), con los huesos Humanoid de los pies (vale
        /// para el modelo nuevo, con otros nombres). Se muestrea con AnimationClip.SampleAnimation en una escena de vista previa
        /// (un PlayableGraph no se evalúa ahí). 0 si no se puede medir.
        /// </summary>
        public static float NaturalSpeed(AnimationClip clip)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(CatModel);
            if (clip == null || model == null || clip.length <= 0f) return 0f;
            var scene = EditorSceneManager.NewPreviewScene();
            try
            {
                var instance = (GameObject)PrefabUtility.InstantiatePrefab(model, scene);
                Animator animator = instance.GetComponentInChildren<Animator>();
                if (animator == null || !animator.isHuman) return 0f;
                Transform root = animator.transform;
                Transform[] feet = { animator.GetBoneTransform(HumanBodyBones.LeftFoot), animator.GetBoneTransform(HumanBodyBones.RightFoot) };
                if (feet[0] == null || feet[1] == null) return 0f;
                int samples = Mathf.Max(24, Mathf.RoundToInt(clip.length * clip.frameRate) * 4);
                var low = new float[2] { float.MaxValue, float.MaxValue };
                var high = new float[2] { float.MinValue, float.MinValue };
                for (int k = 0; k <= samples; k++)
                {
                    clip.SampleAnimation(instance, clip.length * k / samples);
                    for (int f = 0; f < 2; f++)
                    {
                        float z = root.InverseTransformPoint(feet[f].position).z;
                        low[f] = Mathf.Min(low[f], z);
                        high[f] = Mathf.Max(high[f], z);
                    }
                }
                float stride = ((high[0] - low[0]) + (high[1] - low[1])) * 0.5f;
                return 2f * stride / clip.length;
            }
            finally
            {
                EditorSceneManager.ClosePreviewScene(scene);
            }
        }

        static void AddHeld(AnimatorStateMachine machine, AnimatorState locomotion, string name, AnimationClip clip, string parameter)
        {
            AnimatorState state = machine.AddState(name);
            state.motion = clip;
            AnimatorStateTransition enter = locomotion.AddTransition(state);
            enter.AddCondition(AnimatorConditionMode.If, 0f, parameter);
            enter.hasExitTime = false;
            enter.duration = 0.12f;
            AnimatorStateTransition exit = state.AddTransition(locomotion);
            exit.AddCondition(AnimatorConditionMode.IfNot, 0f, parameter);
            exit.hasExitTime = false;
            exit.duration = 0.15f;
        }

        public static AnimatorController LoadCatController() =>
            AssetDatabase.LoadAssetAtPath<AnimatorController>(CatController) ?? BuildCatController();

        static Avatar AvatarOf(string path) => AssetDatabase.LoadAllAssetsAtPath(path).OfType<Avatar>().FirstOrDefault();

        static AnimationClip[] Clips(string path) =>
            AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__preview__")).ToArray();
    }
}
