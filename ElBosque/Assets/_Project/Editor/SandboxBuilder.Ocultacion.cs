using System.Collections.Generic;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Rendering;
using Unity.Collections;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [MenuItem("El Bosque/Luz viva/Instalar ocultación suave")]
        public static void ApplyValdaraOcultacion()
        {
            var shader = AssetDatabase.LoadAssetAtPath<Shader>("Assets/_Project/Shaders/DibujoFantasma.shader");
            if (!shader) throw new System.InvalidOperationException("Falta el sombreador de ocultación.");
            var feature = LuzRenderer.Asegura<GhostFeature>(LuzRenderer.Fantasmas);
            feature.Shader = shader;
            feature.Ink = AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/Materials/Bordes.mat");
            var renderer = AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.Universal.ScriptableRendererData>(LuzRenderer.RendererPath);
            var ao = renderer.rendererFeatures.FirstOrDefault(f => f && f.name == LuzRenderer.OclusionAmbiental);
            if (ao)
            {
                var ajustes = new SerializedObject(ao).FindProperty("m_Settings");
                bool dibujaDespues = ajustes.FindPropertyRelative("AfterOpaque").boolValue;
                feature.ConfigureContact(ao, ajustes.FindPropertyRelative("Radius").floatValue,
                    dibujaDespues ? ajustes.FindPropertyRelative("Intensity").floatValue : 0f);
            }
            else feature.ConfigureContact(null, 0f, 0f);
            feature.Create();
            EditorUtility.SetDirty(feature);
            AssetDatabase.SaveAssetIfDirty(feature);
        }
    }

    // Solo modifica la copia de la escena que se escribe en el ejecutable. El dibujo
    // conserva su importación sin Read/Write. Una copia compacta de posiciones e
    // índices por malla distinta permite cocinar las consultas en cualquier Player.
    internal sealed class GeometriaOcultacionBuild : IProcessSceneWithReport
    {
        public int callbackOrder => 0;
        public void OnProcessScene(Scene scene, BuildReport report)
        {
            if (report == null) return;
            var roots = scene.GetRootGameObjects();
            var faders = roots.SelectMany(g => g.GetComponentsInChildren<OcclusionFader>(true)).ToArray();
            if (faders.Length == 0) return;
            var originals = roots.SelectMany(g => g.GetComponentsInChildren<IsoOccluder>(true))
                .SelectMany(g => g.GetComponentsInChildren<MeshFilter>(true)).Select(f => f.sharedMesh)
                .Where(m => m && !m.isReadable).Distinct().ToArray();
            var geometry = originals.Select(QueryMesh).ToArray();
            foreach (var fader in faders) fader.ConfigureBuildGeometry(originals, geometry);
        }

        static Mesh QueryMesh(Mesh source)
        {
            using var data = MeshUtility.AcquireReadOnlyMeshData(source);
            var mesh = data[0];
            using var vertices = new NativeArray<Vector3>(mesh.vertexCount, Allocator.Temp);
            mesh.GetVertices(vertices);
            var result = new Mesh { name = source.name + " (ocultación)", indexFormat = source.indexFormat };
            result.SetVertices(vertices);
            result.subMeshCount = mesh.subMeshCount;
            for (int s = 0; s < mesh.subMeshCount; s++)
            {
                var part = mesh.GetSubMesh(s);
                using var indices = new NativeArray<int>(part.indexCount, Allocator.Temp);
                mesh.GetIndices(indices, s, true);
                result.SetIndices(indices, part.topology, s, false);
            }
            result.bounds = source.bounds;
            return result;
        }
    }
}
