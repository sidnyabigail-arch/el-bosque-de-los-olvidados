using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    /// <summary>La campaña parte de Inicio y usa la ranura normal. La vista previa conserva su propio constructor.</summary>
    public static class WindowsCampaign
    {
        static readonly string[] Story =
        {
            "Inicio", "Valdara", "JardinUltimo", "PantanoOlvido", "AldeaSumergida",
            "CumbresEco", "Subbosque", "CorazonBlanco"
        };

        public static void BuildFromCommandLine()
        {
            var args = Environment.GetCommandLineArgs();
            int output = Array.IndexOf(args, "-bosqueOutput");
            if (output < 0 || output + 1 >= args.Length)
                throw new ArgumentException("Indica la ruta de ElBosque.exe con -bosqueOutput.");
            Build(args[output + 1]);
        }

        public static void Build(string output)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling ||
                EditorApplication.isUpdating || BuildPipeline.isBuildingPlayer ||
                Enumerable.Range(0, SceneManager.sceneCount).Any(i => SceneManager.GetSceneAt(i).isDirty))
                throw new InvalidOperationException("Se necesita el Editor en reposo y las escenas guardadas.");

            const BuildTarget target = BuildTarget.StandaloneWindows64;
            if (!BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.Standalone, target) ||
                PlayerSettings.GetScriptingBackend(NamedBuildTarget.Standalone) != ScriptingImplementation.Mono2x)
                throw new InvalidOperationException("Se necesita Windows Build Support x64 y el backend Mono.");
            var args = Environment.GetCommandLineArgs();
            if (args.Contains("-bosquePlaza") || args.Contains("-bosqueMount") ||
                PlayerSettings.GetScriptingDefineSymbols(NamedBuildTarget.Standalone).Split(';').Contains("BOSQUE_PRUEBAS_PLAZA"))
                throw new InvalidOperationException("La campaña no admite la plaza de pruebas ni el acceso al Sandbox.");

            var scenes = Story.Select(name => "Assets/_Project/Scenes/" + name + ".unity").ToArray();
            foreach (var path in scenes)
                if (!AssetDatabase.LoadAssetAtPath<SceneAsset>(path))
                    throw new FileNotFoundException("Falta una escena de campaña.", path);

            string exe = Path.GetFullPath(output);
            if (!string.Equals(Path.GetExtension(exe), ".exe", StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("El destino debe ser un ejecutable .exe.", nameof(output));
            var folder = Directory.CreateDirectory(Path.GetDirectoryName(exe));
            if (folder.EnumerateFileSystemInfos().Any())
                throw new IOException("Usa una carpeta nueva para evitar mezclar versiones de Windows.");

            Debug.Log("Campaña Windows x64 · " + string.Join(" → ", Story));
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = scenes,
                locationPathName = exe,
                target = target,
                options = BuildOptions.CompressWithLz4HC | BuildOptions.StrictMode
            });
            var summary = report.summary;
            if (summary.result != BuildResult.Succeeded || summary.totalErrors != 0 || !File.Exists(exe))
                throw new BuildFailedException($"Campaña Windows · {summary.result} · {summary.totalErrors} errores");
            Debug.Log($"Campaña Windows lista · {summary.totalSize} bytes · {summary.totalWarnings} avisos · {exe}");
        }
    }
}
