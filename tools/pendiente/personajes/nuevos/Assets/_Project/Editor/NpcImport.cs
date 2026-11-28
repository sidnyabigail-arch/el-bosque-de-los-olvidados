using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Importa los personajes de la aldea modelados en Blender (Art/Personajes: Mora, Brumo y Pip, más el carrete suelto)
    /// y les hace su controlador. A diferencia del gato van como Generic: sus clips son suyos (no se prestan) y así el
    /// Animator reproduce exactamente las poses de Blender, sin los límites de músculo del Humanoid, que recortarían el
    /// giro de muñeca de Martillar o la postura de las dos manos en el carrete. Los objetos colgados de huesos (mazo y
    /// lápiz de Brumo, carrete y cinta de Pip) quedan como GameObjects bajo su hueso: sin optimizar la jerarquía.
    /// Los clips se nombran y se ponen en bucle con CharacterImport.ConfigureClips.
    /// El controlador tiene un estado por clip y ninguna transición: los elige NpcAnimator con fundidos. «Paso» acelera
    /// Caminar y Llevar con la velocidad real. Si hay «Llevar» (Pip) añade la capa «Brazos»: los brazos de Llevar quietos
    /// encima del resto, para sujetar el carrete parado o hablando.
    /// Se puede repetir: tras exportar desde Blender, tools/pendiente/personajes/instalar.sh modelos copia los FBX a
    /// Art/Models (conservan su .meta y sus ajustes) y llama a <see cref="ImportAll"/>, que vuelve a sacar los clips del FBX
    /// (si cambian de duración) y rehace los estados del controlador sin cambiar el archivo, así las escenas no pierden la
    /// referencia; después SandboxBuilder.RefreshNpcModels pone los materiales dibujados en la escena abierta.
    /// </summary>
    public static class NpcImport
    {
        public static readonly string[] Characters = { "Mora", "Brumo", "Pip" };
        const string ModelFolder = "Assets/_Project/Art/Models";
        const string AnimationFolder = "Assets/_Project/Art/Animations";
        public const string ReelModel = ModelFolder + "/Carrete.fbx";
        const string StepParameter = "Paso";
        const string ArmsLayer = "Brazos";
        static readonly string[] WalkClips = { "Caminar", "Llevar" };
        static readonly string[] ArmBones =
        {
            "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "RightShoulder", "RightArm", "RightForeArm", "RightHand",
        };

        public static string ModelPath(string character) => $"{ModelFolder}/{character}.fbx";
        static string ControllerPath(string character) => $"{AnimationFolder}/{character}.controller";
        static string ArmsMaskPath(string character) => $"{AnimationFolder}/{character}_Brazos.mask";

        [MenuItem("El Bosque/Importar personajes de la aldea")]
        public static void ImportAll()
        {
            foreach (string character in Characters)
            {
                Configure(character);
                BuildController(character);
            }
            ConfigureProp(ReelModel);
            AssetDatabase.SaveAssets();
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
            if (AssetDatabase.LoadAssetAtPath<AnimatorController>(ControllerPath(character)) == null) BuildController(character);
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
                && clips.Length > 0 && clips.Any(c => c.name == "Reposo" && c.loopTime) && clips.All(c => !c.name.Contains("|"));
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
            AnimationClip[] clips = Clips(model);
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
            for (int i = 0; i < clips.Length; i++)
            {
                AnimatorState state = machine.AddState(clips[i].name, new Vector3(300f, 60f * i, 0f));
                state.motion = clips[i];
                if (WalkClips.Contains(clips[i].name))
                {
                    state.speedParameterActive = true;
                    state.speedParameter = StepParameter;
                }
                if (clips[i].name == "Reposo") machine.defaultState = state;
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
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath(character));
            var fresh = new AvatarMask();
            fresh.AddTransformPath(model.transform, true);
            for (int i = 0; i < fresh.transformCount; i++)
            {
                string transformPath = fresh.GetTransformPath(i);
                string bone = transformPath.Substring(transformPath.LastIndexOf('/') + 1);
                fresh.SetTransformActive(i, ArmBones.Contains(bone));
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
    }
}
