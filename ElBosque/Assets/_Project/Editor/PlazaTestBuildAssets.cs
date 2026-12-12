using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEngine;

namespace ElBosque.Editor
{
    public sealed class PlazaTestBuildAssets : BuildPlayerProcessor
    {
        public override void PrepareForBuild(BuildPlayerContext context)
        {
            const string symbol = "BOSQUE_PRUEBAS_PLAZA";
            var options = context.BuildPlayerOptions;
            var target = NamedBuildTarget.FromBuildTargetGroup(BuildPipeline.GetBuildTargetGroup(options.target));
            if (Array.IndexOf(options.extraScriptingDefines ?? Array.Empty<string>(),symbol)<0 &&
                Array.IndexOf(PlayerSettings.GetScriptingDefineSymbols(target).Split(';'),symbol)<0) return;
            var path = Path.GetFullPath(Path.Combine(Application.dataPath,"../PruebasPlaza/Partidas"));
            context.AddAdditionalPathToStreamingAssets(path,"PruebasPlaza");
        }
    }
}
