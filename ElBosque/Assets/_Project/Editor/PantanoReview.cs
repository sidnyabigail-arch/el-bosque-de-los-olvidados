using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.EditorTools
{
    /// <summary>Capturas de C06 con la misma cámara de 3:2 y recortes de la guía.</summary>
    public static class PantanoReview
    {
        const string ConceptOutput = "../Art/PantanoOlvido/unity-vista-concepto.png";
        const string IsoOutput = "../Art/PantanoOlvido/unity-vista-iso.png";
        const float Focal = 4461f, Horizon = -877f, ConceptWidth = 1536f, ConceptHeight = 1024f;

        static bool renderInicialPendiente = true;

        [MenuItem("El Bosque/Pantano: capturar vista del concepto")]
        public static void CaptureConcept() => Capture(ConceptOutput, 1536, 1024, concept: true);

        [MenuItem("El Bosque/Pantano: capturar vista ISO completa")]
        public static void CaptureIso() => Capture(IsoOutput, 1920, 1280, concept: false);

        [MenuItem("El Bosque/Pantano: encuadrar vista de escena")]
        public static void FrameSceneView()
        {
            SceneView view = SceneView.lastActiveSceneView;
            if (view == null) return;
            view.orthographic = true;
            view.LookAt(SandboxBuilder.PantanoReviewFocus, Quaternion.Euler(30f, 0f, 0f), 13f * SandboxBuilder.PantanoMetersPerUnit);
            view.Repaint();
        }

        public static string Capture(string path, int width, int height, bool concept, Rect? crop = null)
        {
            GameObject go = GameObject.Find("Mundo/Vista de revisión");
            if (go == null) return "Abre el Pantano del Olvido: falta la Vista de revisión.";
            Camera camera = go.GetComponent<Camera>();
            Vector3 savedPosition = go.transform.position;
            Quaternion savedRotation = go.transform.rotation;
            bool savedOrtho = camera.orthographic;
            float savedSize = camera.orthographicSize;
            float savedFov = camera.fieldOfView;
            go.transform.SetPositionAndRotation(SandboxBuilder.PantanoReviewPosition, Quaternion.identity);
            camera.orthographic = false;
            camera.fieldOfView = 36f;
            Rect area = crop ?? new Rect(0f, 0f, ConceptWidth, ConceptHeight);
            float n = camera.nearClipPlane, f = camera.farClipPlane;
            float left = (area.xMin - ConceptWidth / 2f) / Focal * n, right = (area.xMax - ConceptWidth / 2f) / Focal * n;
            float top = -(area.yMin - Horizon) / Focal * n, bottom = -(area.yMax - Horizon) / Focal * n;
            camera.projectionMatrix = Matrix4x4.Frustum(left, right, bottom, top, n, f);

            if (!concept)
            {
                camera.ResetProjectionMatrix();
                camera.orthographic = true;
                camera.orthographicSize = 11f * SandboxBuilder.PantanoMetersPerUnit;
                Quaternion rotation = Quaternion.Euler(35f, 0f, 0f);
                go.transform.SetPositionAndRotation((new Vector3(0f, .75f, 4.1f) - rotation * Vector3.forward * 46f) * SandboxBuilder.PantanoMetersPerUnit, rotation);
            }
            float previousInkWidth = Shader.GetGlobalFloat("_ElBosqueOutlinePixels");
            Shader.SetGlobalFloat("_ElBosqueOutlinePixels", Mathf.Max(1f, 1.5f * height / 1080f));
            var pipeline = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            float savedShadows = pipeline != null ? pipeline.shadowDistance : 0f;
            if (pipeline != null) pipeline.shadowDistance = 190f;
            foreach (ParticleSystem particles in Object.FindObjectsByType<ParticleSystem>(FindObjectsInactive.Exclude))
                particles.Simulate(5f, false, true);

            var target = new RenderTexture(width, height, 24) { antiAliasing = 1 };
            camera.targetTexture = target;
            // URP prepara las sombras y la iluminación en el primer render tras la recarga.
            if (renderInicialPendiente)
            {
                camera.Render();
                renderInicialPendiente = false;
            }
            camera.Render();
            camera.targetTexture = null;
            RenderTexture.active = target;
            var image = new Texture2D(width, height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            image.Apply();
            RenderTexture.active = null;
            target.Release();
            Object.DestroyImmediate(target);

            Shader.SetGlobalFloat("_ElBosqueOutlinePixels", previousInkWidth);
            if (pipeline != null) pipeline.shadowDistance = savedShadows;
            camera.ResetProjectionMatrix();
            camera.orthographic = savedOrtho;
            camera.orthographicSize = savedSize;
            camera.fieldOfView = savedFov;
            go.transform.SetPositionAndRotation(savedPosition, savedRotation);
            string full = Path.GetFullPath(Path.Combine(Application.dataPath, "..", path));
            Directory.CreateDirectory(Path.GetDirectoryName(full));
            File.WriteAllBytes(full, image.EncodeToPNG());
            Object.DestroyImmediate(image);
            return full;
        }
    }
}
