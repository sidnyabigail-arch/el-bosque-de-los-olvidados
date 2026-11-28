using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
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

        /// <summary>
        /// Locomoción por velocidad (reposo, caminar a 2,2 m/s y correr a 3,8 m/s), empujar y alcanzar
        /// mientras duran, y acciones de un disparo desde cualquier estado. Lo usa CatAnimation.
        /// </summary>
        public static AnimatorController BuildCatController()
        {
            AnimationClip[] clips = Clips(CatModel);
            AnimationClip Clip(string name) => clips.First(c => c.name == name);

            if (!AssetDatabase.IsValidFolder("Assets/_Project/Art/Animations")) AssetDatabase.CreateFolder("Assets/_Project/Art", "Animations");
            AssetDatabase.DeleteAsset(CatController);
            var controller = AnimatorController.CreateAnimatorControllerAtPath(CatController);
            controller.AddParameter("Velocidad", AnimatorControllerParameterType.Float);
            controller.AddParameter("Empujando", AnimatorControllerParameterType.Bool);
            controller.AddParameter("Sosteniendo", AnimatorControllerParameterType.Bool);
            foreach ((string trigger, _) in OneShots) controller.AddParameter(trigger, AnimatorControllerParameterType.Trigger);

            AnimatorStateMachine machine = controller.layers[0].stateMachine;
            AnimatorState locomotion = controller.CreateBlendTreeInController("Locomoción", out BlendTree tree, 0);
            tree.blendType = BlendTreeType.Simple1D;
            tree.blendParameter = "Velocidad";
            tree.useAutomaticThresholds = false;
            tree.AddChild(Clip("Reposo"), 0f);
            tree.AddChild(Clip("Caminar"), 2.2f);
            tree.AddChild(Clip("Correr"), 3.8f);
            machine.defaultState = locomotion;

            AddHeld(machine, locomotion, "Empujar", Clip("Empujar"), "Empujando");
            AddHeld(machine, locomotion, "Alcanzar", Clip("Alcanzar"), "Sosteniendo");

            foreach ((string trigger, string clip) in OneShots)
            {
                AnimatorState state = machine.AddState(trigger);
                state.motion = Clip(clip);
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
            AssetDatabase.SaveAssets();
            return controller;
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
