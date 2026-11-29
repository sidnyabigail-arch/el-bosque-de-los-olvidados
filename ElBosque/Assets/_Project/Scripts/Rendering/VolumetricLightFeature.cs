using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.Rendering
{
    /// <summary>
    /// Feature de URP de la luz volumétrica (frente V del plan «Luz viva»). La da de alta en el renderer
    /// <c>LuzRenderer.Asegura&lt;VolumetricLightFeature&gt;("Luz volumétrica")</c>, que la coloca después de «Bordes»
    /// y antes de «Desenfoque»: así la bruma vela también el contorno y el desenfoque la recibe ya puesta.
    ///
    /// Solo encola su pase si el volumen <see cref="VolumetricLight"/> de la cámara tiene intensidad mayor que 0,
    /// si <see cref="VolumetricLightSettings"/> lo permite y si la cámara usa posprocesado (la de juego y la vista de
    /// escena; no las cámaras auxiliares de reflejos o capturas, que no lo llevan).
    /// </summary>
    [DisallowMultipleRendererFeature("Luz volumétrica")]
    [Tooltip("Bruma con altura, haces del sol con su sombra y halos de las luces puntuales. Se gobierna con el volumen «El Bosque/Luz volumétrica».")]
    public sealed class VolumetricLightFeature : ScriptableRendererFeature
    {
        internal const string ShaderName = "Hidden/ElBosque/LuzVolumetrica";

        [SerializeField, Tooltip("Sombreador de la luz volumétrica (Hidden/ElBosque/LuzVolumetrica). Al quedar referenciado aquí, entra en las compilaciones del juego.")]
        Shader shader;

        Material material;
        VolumetricLightPass pass;

        // La referencia al sombreador la guarda tools/luz/volumetrica/registra.sh al dar de alta la feature; sin
        // ella, Shader.Find vale en el Editor pero el sombreador podría no entrar en una compilación del juego.
        public override void Create() => pass ??= new VolumetricLightPass();

        public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData renderingData)
        {
            if (!VolumetricLightSettings.IsOn) return;
            ref CameraData cameraData = ref renderingData.cameraData;
            if (cameraData.cameraType == CameraType.Preview || cameraData.cameraType == CameraType.Reflection) return;
            if (!cameraData.postProcessEnabled || UniversalRenderer.IsOffscreenDepthTexture(ref cameraData)) return;

            VolumetricLight settings = VolumeManager.instance.stack.GetComponent<VolumetricLight>();
            if (settings == null || !settings.IsActive()) return;
            if (!EnsureMaterial()) return;

            pass.Setup(material, settings, VolumetricLightSettings.Quality);
            renderer.EnqueuePass(pass);
        }

        bool EnsureMaterial()
        {
            if (material != null) return true;
            if (shader == null) shader = Shader.Find(ShaderName);
            if (shader == null || !shader.isSupported) return false;
            material = CoreUtils.CreateEngineMaterial(shader);
            return material != null;
        }

        protected override void Dispose(bool disposing)
        {
            CoreUtils.Destroy(material);
            material = null;
            pass?.Dispose();
        }
    }
}
