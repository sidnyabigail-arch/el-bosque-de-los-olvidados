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
    /// Malla, esqueleto y clips viven en el mismo FBX (Art/scripts/gato_animaciones.py).
    /// Tras exportar desde Blender: menú «El Bosque/Importar gato».
    /// </summary>
    public static class CharacterImport
    {
        const string CatModel = "Assets/_Project/Art/Models/Gato.fbx";
        const string CatController = "Assets/_Project/Art/Animations/Gato.controller";
        const string TempController = "Assets/_Project/Art/Animations/Gato_rehaciendo.controller";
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

        [MenuItem("El Bosque/Importar gato")]
        public static void ImportCat()
        {
            ConfigureHumanoid(CatModel);
            ConfigureClips(CatModel);
            BuildCatController();
        }

        public static void ConfigureHumanoid(string path)
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importAnimation = true;
            importer.animationType = ModelImporterAnimationType.Human;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;

            // La pose de referencia es la del modelo tal como sale de Blender.
            var instance = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(path));
            SkeletonBone[] skeleton = instance.GetComponentsInChildren<Transform>(true)
                .Select(t => new SkeletonBone { name = t.name, position = t.localPosition, rotation = t.localRotation, scale = t.localScale })
                .ToArray();
            Object.DestroyImmediate(instance);

            HumanDescription description = importer.humanDescription;
            description.human = Map.Select(m => new HumanBone { boneName = m.bone, humanName = m.human, limit = new HumanLimit { useDefaultValues = true } }).ToArray();
            description.skeleton = skeleton;
            importer.humanDescription = description;
            importer.SaveAndReimport();

            Avatar avatar = AvatarOf(path);
            Debug.Log($"[El Bosque] {path}: Avatar {(avatar != null && avatar.isValid && avatar.isHuman ? "humanoide válido" : "NO válido")}");
        }

        /// <summary>
        /// Un clip por acción de Blender, con su nombre y si es ciclo. Las caderas conservan su altura y
        /// su balanceo del clip: el movimiento real lo pone CatMotor, no la animación.
        /// </summary>
        public static void ConfigureClips(string path)
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            importer.clipAnimations = importer.defaultClipAnimations.Select(take =>
            {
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
            }
            AssetDatabase.SaveAssets();

            if (inPlace)
            {
                // El contenido nuevo encima del archivo de siempre (su .meta, con el GUID, se queda).
                File.Copy(TempController, CatController, true);
                AssetDatabase.DeleteAsset(TempController);
                AssetDatabase.ImportAsset(CatController, ImportAssetOptions.ForceUpdate);
                controller = AssetDatabase.LoadAssetAtPath<AnimatorController>(CatController);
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
