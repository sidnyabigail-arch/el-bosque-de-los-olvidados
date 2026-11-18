using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Vistas de revisión de la Aldea Sumergida. «Concepto» reproduce la cámara adoptada para la pintura
    /// (Art/Regions/conceptos-v1/04-aldea-sumergida.png): mira al norte en horizontal con el encuadre
    /// desplazado bajo el horizonte; la focal, el horizonte y la altura están en SandboxBuilder.Sumergida.cs
    /// (SFocal, SHorizon, SCamHeight), junto a SPx, que pasa un píxel de la pintura a un punto del mundo.
    /// «ISO» es la cámara del juego alejada hasta ver la aldea entera. No tocan la cámara de juego.
    /// </summary>
    public static class SumergidaReview
    {
        const string ConceptOutput = "../Art/AldeaSumergida/unity-vista-concepto.png";
        const string IsoOutput = "../Art/AldeaSumergida/unity-vista-iso.png";
        // Cámara del concepto, en píxeles de la imagen de 1536×1024: focal y fila del horizonte.
        const float Focal = SandboxBuilder.SFocal, Horizon = SandboxBuilder.SHorizon, ConceptWidth = SandboxBuilder.SConceptWidth, ConceptHeight = SandboxBuilder.SConceptHeight;

        [MenuItem("El Bosque/Aldea Sumergida: capturar vista del concepto")]
        public static void CaptureConcept() => Capture(ConceptOutput, 1536, 1024, concept: true);

        [MenuItem("El Bosque/Aldea Sumergida: capturar vista ISO completa")]
        public static void CaptureIso() => Capture(IsoOutput, 1920, 1280, concept: false);

        [MenuItem("El Bosque/Aldea Sumergida: mirar la aldea en la vista de escena")]
        public static void FrameSceneView()
        {
            SceneView view = SceneView.lastActiveSceneView;
            if (view == null) return;
            view.orthographic = false;
            view.LookAt(new Vector3(0f, 1f, 4f), Quaternion.Euler(32f, 0f, 0f), 42f);
            view.Repaint();
        }

        /// <param name="crop">Recorte en píxeles del concepto (x, y, ancho, alto) para ver una zona ampliada.</param>
        public static string Capture(string path, int width, int height, bool concept, Rect? crop = null, float isoHeight = 46f, Vector3? isoFocus = null)
        {
            GameObject go = GameObject.Find("Mundo/Vista de revisión");
            if (go == null) return "Abre la Aldea Sumergida: falta la «Vista de revisión»";
            var camera = go.GetComponent<Camera>();
            Vector3 savedPosition = go.transform.position;
            Quaternion savedRotation = go.transform.rotation;
            bool savedOrtho = camera.orthographic;
            float savedSize = camera.orthographicSize;

            if (concept)
            {
                go.transform.SetPositionAndRotation(SandboxBuilder.SumergidaReviewPosition, Quaternion.identity);
                camera.orthographic = false;
                Rect area = crop ?? new Rect(0f, 0f, ConceptWidth, ConceptHeight);
                float n = camera.nearClipPlane, f = camera.farClipPlane;
                float left = (area.xMin - ConceptWidth / 2f) / Focal * n, right = (area.xMax - ConceptWidth / 2f) / Focal * n;
                float top = -(area.yMin - Horizon) / Focal * n, bottom = -(area.yMax - Horizon) / Focal * n;
                camera.projectionMatrix = Matrix4x4.Frustum(left, right, bottom, top, n, f);
            }
            else
            {
                Vector3 focus = isoFocus ?? new Vector3(0f, 0f, 6f);
                Quaternion rotation = Quaternion.Euler(35f, 0f, 0f);
                go.transform.SetPositionAndRotation(focus - rotation * Vector3.forward * 110f, rotation);
                camera.orthographic = true;
                camera.orthographicSize = isoHeight / 2f;
            }

            // Contorno fino del juego y sombras hasta el fondo del jardín.
            Shader.SetGlobalFloat("_ElBosqueOutlinePixels", Mathf.Max(1f, 1.5f * height / 1080f));
            var pipeline = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            float savedShadows = pipeline != null ? pipeline.shadowDistance : 0f;
            if (pipeline != null) pipeline.shadowDistance = 230f;

            // En edición las partículas no corren solas: se adelantan unos segundos para que salgan halos, pétalos y hojas.
            foreach (ParticleSystem particles in Object.FindObjectsByType<ParticleSystem>(FindObjectsInactive.Exclude))
                particles.Simulate(6f, false, true);

            var target = new RenderTexture(width, height, 24) { antiAliasing = 1 };
            camera.targetTexture = target;
            camera.Render();
            camera.targetTexture = null;
            RenderTexture.active = target;
            var image = new Texture2D(width, height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            image.Apply();
            RenderTexture.active = null;
            target.Release();

            if (pipeline != null) pipeline.shadowDistance = savedShadows;
            camera.ResetProjectionMatrix();
            camera.orthographic = savedOrtho;
            camera.orthographicSize = savedSize;
            go.transform.SetPositionAndRotation(savedPosition, savedRotation);

            string full = Path.GetFullPath(Path.Combine(Application.dataPath, "..", path));
            Directory.CreateDirectory(Path.GetDirectoryName(full));
            File.WriteAllBytes(full, image.EncodeToPNG());
            Object.DestroyImmediate(image);
            return full;
        }
    }
}
