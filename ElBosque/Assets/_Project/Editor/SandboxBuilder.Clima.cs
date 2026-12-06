using System;
using System.IO;
using System.IO.Compression;
using ElBosque.Weather;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [MenuItem("El Bosque/Luz viva/Aplicar clima/Pantano del Olvido")]
        public static void ApplyPantanoClima() => AplicaClima("PantanoOlvido");

        [MenuItem("El Bosque/Luz viva/Aplicar clima/Cumbres del Eco")]
        public static void ApplyCumbresClima() => AplicaClima("CumbresEco");

        static void AplicaClima(string destino)
        {
            var escena = SceneManager.GetActiveScene();
            if (EditorApplication.isPlayingOrWillChangePlaymode || !ClimaRegional.TieneClima(escena) || escena.name != destino || escena.isDirty)
                throw new InvalidOperationException("Abre la escena guardada " + destino + " fuera de Play.");
            MontarClima(escena, destino);
            HorneaAlturasDeClima(escena);
            EditorSceneManager.MarkSceneDirty(escena);
            if (!EditorSceneManager.SaveScene(escena))
                throw new InvalidOperationException("No se pudo guardar " + escena.path);
        }

        // También se llama desde el constructor de la región, antes de su primer SaveScene.
        public static void MontarClima(Scene escena, string destino)
        {
            if ((destino != "PantanoOlvido" && destino != "CumbresEco") ||
                !escena.IsValid() || !escena.isLoaded || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("La escena no admite el clima " + destino + ".");
            if (destino == "CumbresEco") HorneaSueloNevado(escena);
            var plantilla = Resources.Load<GameObject>(ClimaRegional.Recurso);
            if (!plantilla || !plantilla.TryGetComponent<ClimaRegional>(out _))
                throw new InvalidOperationException("Falta el prefab del clima.");
            foreach (var raiz in escena.GetRootGameObjects())
                if (raiz.name == "Clima")
                {
                    if (!raiz.TryGetComponent<ClimaRegional>(out _))
                        throw new InvalidOperationException("Ya existe una raíz Clima con contenido ajeno.");
                    return;
                }
            var instancia = (GameObject)PrefabUtility.InstantiatePrefab(plantilla, escena);
            instancia.name = "Clima";
        }

        static void HorneaAlturasDeClima(Scene escena)
        {
            // BlendOp Max conserva el triángulo más alto de cada columna, incluido el vidrio de los invernaderos.
            // La carta pertenece al frente C; las mallas y los materiales originales se consultan en solo lectura.
            bool nieve = escena.name == "CumbresEco";
            Vector4 rect = ClimaRegional.RectanguloCarta(nieve);
            var shader = AssetDatabase.LoadAssetAtPath<Shader>(Root + "/Shaders/ClimaPrecipitacion.shader");
            if (!shader || !shader.isSupported) throw new InvalidOperationException("No se puede hornear la carta de clima.");
            int ancho = ClimaRegional.Resolucion;
            var mat = new Material(shader);
            mat.SetVector("_Rectangulo", rect);
            var rt = RenderTexture.GetTemporary(ancho, ancho, 0, RenderTextureFormat.RHalf, RenderTextureReadWrite.Linear);
            var viejo = RenderTexture.active;
            var lectura = new Texture2D(ancho, ancho, TextureFormat.RHalf, false, true);
            var mando = CommandBufferPool.Get("Clima: carta de alturas");
            try
            {
                mando.SetRenderTarget(rt);
                float suelo = nieve ? -26f : -.629f;
                mando.ClearRenderTarget(false, true, new Color((suelo + 60f) / 128f, 0f, 0f));
                foreach (var raiz in escena.GetRootGameObjects())
                {
                    if (raiz.name != "Mundo") continue;
                    foreach (var filtro in raiz.GetComponentsInChildren<MeshFilter>())
                    {
                        var malla = filtro.sharedMesh;
                        if (!malla || !filtro.TryGetComponent<MeshRenderer>(out var r) || !r.enabled) continue;
                        var caja = r.bounds;
                        if (caja.max.x < rect.x || caja.max.z < rect.y ||
                            caja.min.x > rect.x + 1f / rect.z || caja.min.z > rect.y + 1f / rect.w) continue;
                        if (filtro.name == "Bruma entre las raíces" || (caja.size.x < .25f && caja.size.z < .25f)) continue;
                        for (int parte = 0; parte < malla.subMeshCount; parte++)
                            mando.DrawMesh(malla, filtro.transform.localToWorldMatrix, mat, parte, 1);
                    }
                }
                Graphics.ExecuteCommandBuffer(mando);
                RenderTexture.active = rt;
                lectura.ReadPixels(new Rect(0, 0, ancho, ancho), 0, 0, false);
                var datos = lectura.GetRawTextureData();
                string ruta = Root + "/Scripts/Weather/Resources/Clima/Alturas" + escena.name + ".bytes";
                using (var memoria = new MemoryStream())
                {
                    using (var gzip = new GZipStream(memoria, System.IO.Compression.CompressionLevel.Optimal, true))
                        gzip.Write(datos, 0, datos.Length);
                    File.WriteAllBytes(ruta, memoria.ToArray());
                }
                AssetDatabase.ImportAsset(ruta);
            }
            finally
            {
                RenderTexture.active = viejo;
                CommandBufferPool.Release(mando);
                RenderTexture.ReleaseTemporary(rt);
                UnityEngine.Object.DestroyImmediate(lectura);
                UnityEngine.Object.DestroyImmediate(mat);
            }
        }
    }
}
