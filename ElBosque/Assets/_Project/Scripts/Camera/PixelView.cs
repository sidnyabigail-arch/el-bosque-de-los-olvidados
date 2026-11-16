using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Grosor del contorno del estilo pintado de los conceptos (H8; sustituye al pixel art). Bordes.shader
    /// dibuja una línea oscura fina en la silueta de cada objeto; aquí se fija su grosor en píxeles de render
    /// (global _ElBosqueOutlinePixels), proporcional a la altura de la imagen: unos 1,5 píxeles a 1080p y
    /// nunca menos de 1, el mismo en ISO, TER e INS. La cámara ya no se ajusta a una rejilla de píxeles ni se
    /// dibuja a baja resolución: se mueve con suavidad y la escala del recurso de URP no se toca.
    /// Conserva el nombre y la referencia al director que asigna el constructor de escenas.
    /// </summary>
    [DefaultExecutionOrder(1000)]
    [RequireComponent(typeof(Camera))]
    public class PixelView : MonoBehaviour
    {
        static readonly int OutlinePixelsId = Shader.PropertyToID("_ElBosqueOutlinePixels");

        [SerializeField] CameraDirector director;
        [Tooltip("Grosor del contorno en píxeles para una imagen de 1080 de alto; escala con la resolución.")]
        [SerializeField] float outlinePixelsAt1080 = 1.5f;

        Camera cam;

        public CameraDirector Director => director;

        /// <summary>Grosor actual del contorno, en píxeles de render (los que mide Bordes.shader).</summary>
        public float OutlinePixels
        {
            get
            {
                var asset = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
                float renderHeight = cam.pixelHeight * (asset != null ? asset.renderScale : 1f);
                return Mathf.Max(1f, outlinePixelsAt1080 * renderHeight / 1080f);
            }
        }

        void OnEnable() => cam = GetComponent<Camera>();

        void LateUpdate() => Shader.SetGlobalFloat(OutlinePixelsId, OutlinePixels);
    }
}
