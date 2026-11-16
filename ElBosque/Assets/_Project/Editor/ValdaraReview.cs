using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Vista de revisión de Valdara: renderiza la cámara «Vista de revisión» (la aldea entera desde el
    /// sur, como Art/Valdara/rediseno-v4/valdara-aldea-redisenada-v4.png) con el estilo del juego y la
    /// guarda junto a la referencia. No toca la cámara de juego.
    /// </summary>
    public static class ValdaraReview
    {
        const string Output = "../Art/Valdara/rediseno-v4/unity-vista-revision.png";

        [MenuItem("El Bosque/Capturar vista de revisión de Valdara")]
        public static void Capture() => Capture(Output, 1536, 1024);

        public static string Capture(string path, int width, int height)
        {
            GameObject go = GameObject.Find("Mundo/Vista de revisión");
            if (go == null) return "Abre Valdara: falta la «Vista de revisión»";
            var camera = go.GetComponent<Camera>();
            // El contorno fino del juego y su gradación de color (el volumen de Ambiente), como en Play.
            Shader.SetGlobalFloat("_ElBosqueOutlinePixels", 1.5f);
            UniversalAdditionalCameraData data = camera.GetUniversalAdditionalCameraData();
            bool post = data.renderPostProcessing;
            data.renderPostProcessing = true;
            var target = new RenderTexture(width, height, 24) { antiAliasing = 1 };
            camera.targetTexture = target;
            camera.Render();
            camera.targetTexture = null;
            data.renderPostProcessing = post;
            RenderTexture.active = target;
            var image = new Texture2D(width, height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            image.Apply();
            RenderTexture.active = null;
            target.Release();
            string full = Path.GetFullPath(Path.Combine(Application.dataPath, "..", path));
            Directory.CreateDirectory(Path.GetDirectoryName(full));
            File.WriteAllBytes(full, image.EncodeToPNG());
            Object.DestroyImmediate(image);
            Debug.Log($"[El Bosque] Vista de revisión guardada en {full}");
            return full;
        }
    }
}
