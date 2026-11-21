using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Capturas de revisión del Sendero de las piedras blancas (escena Valdara): una vista oblicua desde el
    /// sureste, como la pintura, y una cenital con el mismo encuadre que el recorte de la vista superior
    /// (Art/Sendero/referencia/planta-sendero.jpg: arriba = este, derecha = sur).
    /// </summary>
    public static class SenderoReview
    {
        [MenuItem("El Bosque/Capturar sendero")]
        public static void CaptureAll() { CaptureConcept(); CaptureTop(); }

        public static string CaptureConcept() =>
            Render("../Art/Sendero/unity-vista-concepto.png", 1536, 1024, new Vector3(8f, 0f, -90f), Quaternion.Euler(38f, 45f, 0f), 44f);

        public static string CaptureTop() =>
            Render("../Art/Sendero/unity-vista-planta.png", 1720, 1400, new Vector3(0.45f, 0f, -65.65f), Quaternion.Euler(90f, 90f, 0f), 34.65f);

        /// <summary>Vista oblicua de cerca de un punto del sendero: para revisar zonas.</summary>
        public static string CaptureZone(string name, float x, float z, float size) =>
            Render($"../Art/Sendero/vistas/escena/zona_{name}.png", 1280, 853, new Vector3(x, 0f, z), Quaternion.Euler(38f, 45f, 0f), size);

        static string Render(string path, int width, int height, Vector3 target, Quaternion rotation, float size)
        {
            var go = new GameObject("Vista del sendero (temporal)") { hideFlags = HideFlags.HideAndDontSave };
            var camera = go.AddComponent<Camera>();
            camera.orthographic = true;
            camera.orthographicSize = size;
            camera.nearClipPlane = 1f;
            camera.farClipPlane = 400f;
            camera.transform.SetPositionAndRotation(target - rotation * Vector3.forward * 150f, rotation);
            Camera main = Camera.main;
            if (main != null)
            {
                camera.clearFlags = main.clearFlags;
                camera.backgroundColor = main.backgroundColor;
            }
            Shader.SetGlobalFloat("_ElBosqueOutlinePixels", 1.5f);
            UniversalAdditionalCameraData data = camera.GetUniversalAdditionalCameraData();
            data.renderPostProcessing = true;
            var texture = new RenderTexture(width, height, 24) { antiAliasing = 1 };
            camera.targetTexture = texture;
            camera.Render();
            camera.targetTexture = null;
            RenderTexture.active = texture;
            var image = new Texture2D(width, height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            image.Apply();
            RenderTexture.active = null;
            texture.Release();
            Object.DestroyImmediate(go);
            string full = Path.GetFullPath(Path.Combine(Application.dataPath, "..", path));
            Directory.CreateDirectory(Path.GetDirectoryName(full));
            File.WriteAllBytes(full, image.EncodeToPNG());
            Object.DestroyImmediate(image);
            return full;
        }
    }
}
