using System;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string SandboxSign = "Poste de viaje al Sandbox";
        const string SandboxScenePath = Root + "/Scenes/Sandbox.unity";

        public static void MountSandboxAccess()
        {
            var setup = EditorSceneManager.GetSceneManagerSetup();
            if (Enumerable.Range(0, SceneManager.sceneCount).Any(i => SceneManager.GetSceneAt(i).isDirty))
                throw new InvalidOperationException("Hay escenas abiertas con cambios sin guardar.");

            try
            {
                MountSandboxSign(ValdaraPath, false, ReadingCircle + new Vector3(-1.6f, 0f, -.65f));
                MountSandboxSign(SandboxScenePath, true, SpawnPoint + new Vector3(1.8f, 0f, 1.3f));
            }
            finally
            {
                if (setup.Any(scene => !string.IsNullOrEmpty(scene.path)))
                    EditorSceneManager.RestoreSceneManagerSetup(setup);
            }
        }

        static void MountSandboxSign(string path, bool returning, Vector3 position)
        {
            var scene = EditorSceneManager.OpenScene(path);
            var existing = scene.GetRootGameObjects().SingleOrDefault(o => o.name == SandboxSign);
            if (existing) UnityEngine.Object.DestroyImmediate(existing);
            var sign = Group(SandboxSign, null);
            Physics.SyncTransforms();
            if (Physics.Raycast(position + Vector3.up * 3f, Vector3.down, out var ground, 6f, ~0, QueryTriggerInteraction.Ignore))
                position.y = ground.point.y;
            sign.SetPositionAndRotation(position, Quaternion.Euler(0f, returning ? 0f : -25f, 0f));
            var wood = Mat("MaderaCalida", new Color(.55f, .36f, .22f));
            Part(PrimitiveType.Cube, "Poste", sign, new Vector3(0f, .7f, 0f), new Vector3(.13f, 1.4f, .13f), wood);
            Part(PrimitiveType.Cube, "Tabla", sign, new Vector3(0f, 1.22f, 0f), new Vector3(1.2f, .36f, .08f), wood);
            var inscription = Group("Rótulo", sign);
            inscription.localPosition = new Vector3(0f, 1.22f, -.05f);
            var letters = inscription.gameObject.AddComponent<TextMesh>();
            letters.font = AssetDatabase.LoadAssetAtPath<Font>(Root + "/UI/Fonts/Alegreya/Alegreya-Regular.ttf");
            letters.GetComponent<MeshRenderer>().sharedMaterial = letters.font.material;
            letters.text = returning ? "Valdara" : "Sandbox";
            letters.anchor = TextAnchor.MiddleCenter;
            letters.fontSize = 64;
            letters.characterSize = .14f;
            letters.color = new Color(.99f, .92f, .72f);
            var point = Group("Punto de interacción", sign);
            point.localPosition = new Vector3(0f, .79f, -.11f);
            var passage = sign.gameObject.AddComponent<SandboxPassage>();
            SetRef(passage, "point", point);
            SetRef(passage, "database", GardenDatabase());
            SetRef(passage, "saves", UnityEngine.Object.FindAnyObjectByType<SaveSystem>());
            SetRef(passage, "director", UnityEngine.Object.FindAnyObjectByType<CameraDirector>());
            Set(passage, "returnToValdara", p => p.boolValue = returning);
            if (!EditorSceneManager.SaveScene(scene)) throw new IOException("No se pudo guardar " + path);
        }

        public static void BuildWindowsPreview()
        {
            string[] args = Environment.GetCommandLineArgs();
            int index = Array.IndexOf(args, "-bosqueOutput");
            if (index < 0 || index + 1 >= args.Length) throw new ArgumentException("Falta -bosqueOutput con la ruta al .exe.");
            if (args.Contains("-bosqueMount")) MountSandboxAccess();
            string exe = Path.GetFullPath(args[index + 1]);
            Directory.CreateDirectory(Path.GetDirectoryName(exe));
            bool plaza = args.Contains("-bosquePlaza");
            var build = new BuildPlayerOptions
            {
                scenes = plaza
                    ? EditorBuildSettings.scenes.Where(scene => scene.enabled).Select(scene => scene.path).ToArray()
                    : new[] { Root + "/Scenes/Inicio.unity", ValdaraPath, Root + "/Scenes/JardinUltimo.unity", SandboxScenePath },
                locationPathName = exe,
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.CompressWithLz4HC
            };
            if (plaza) build.extraScriptingDefines = new[] { "BOSQUE_PRUEBAS_PLAZA" };
            var originalProduct = PlayerSettings.productName;
            BuildReport report;
            try
            {
                // Windows asigna una carpeta de partidas propia a cada nombre de producto.
                if (plaza) PlayerSettings.productName = "ElBosque - Pruebas de mapas";
                report = BuildPipeline.BuildPlayer(build);
            }
            finally
            {
                if (plaza) PlayerSettings.productName = originalProduct;
            }
            if (report.summary.result != BuildResult.Succeeded)
                throw new InvalidOperationException($"Windows: {report.summary.result} ({report.summary.totalErrors} errores).");
            Debug.Log($"Vista previa Windows compilada ({report.summary.totalSize} bytes): {exe}");
        }
    }
}
