using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.Rendering
{
    // Técnica alternativa para comparar en exactamente el mismo punto y con los mismos materiales.
    // El espejo ve también lo que queda fuera de la pantalla principal, a costa de otro render de la escena.
    sealed class ReflectionPlane
    {
        readonly Camera camera;
        readonly UniversalAdditionalCameraData data;
        readonly UniversalRenderPipeline.SingleCameraRequest request = new();
        RenderTexture target;
        float instanteMuestra, ultimaCota;
        Vector3 ultimaPosicion;
        Quaternion ultimaRotacion;
        Matrix4x4 ultimaProyeccion;
        bool tieneMuestra, muestraPeriferica;
        static readonly int Cota = Shader.PropertyToID("_ElBosqueCotaEspejo");
        static readonly int Texture = Shader.PropertyToID("_ElBosqueEspejo");
        static readonly int Projection = Shader.PropertyToID("_ElBosqueMatrizEspejo");

        public ReflectionPlane(Transform parent)
        {
            var go = new GameObject("Cámara del reflejo plano") { hideFlags = HideFlags.HideAndDontSave };
            go.transform.SetParent(parent, false);
            camera = go.AddComponent<Camera>();
            camera.enabled = false;
            data = go.AddComponent<UniversalAdditionalCameraData>();
            data.requiresColorOption = CameraOverrideOption.Off;
            data.requiresDepthOption = CameraOverrideOption.Off;
            data.renderPostProcessing = false;
            data.renderShadows = false;
        }

        public bool Render(Camera source, float height, bool periferica)
        {
            int w = Mathf.Max(64, source.pixelWidth / 2), h = Mathf.Max(64, source.pixelHeight / 2);
            if (!target || target.width != w || target.height != h)
            {
                ReleaseTarget();
                target = new RenderTexture(w, h, 24, RenderTextureFormat.DefaultHDR) {
                    name = "Reflejo plano", filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp
                };
                target.Create();
            }
            // La captura mantiene su propia matriz. Una franja periférica quieta puede reutilizarla
            // más tiempo. En cuanto la cámara se mueve o el agua vuelve al centro se toma otra.
            Matrix4x4 proyeccion = source.nonJitteredProjectionMatrix;
            float distancia2 = (source.transform.position - ultimaPosicion).sqrMagnitude;
            float giro = Quaternion.Angle(source.transform.rotation, ultimaRotacion);
            bool salto = !tieneMuestra || (muestraPeriferica && !periferica) || proyeccion != ultimaProyeccion ||
                Mathf.Abs(height - ultimaCota) > .08f || distancia2 > .36f || giro > 3f;
            bool bordeQuieto = periferica && distancia2 <= .0001f && giro <= .05f;
            float intervalo = bordeQuieto ? .24f : 1f / 24f;
            if (!salto && Time.time - instanteMuestra < intervalo) return true;
            camera.CopyFrom(source);
            // La geometría pintada usa Default y Decorado. Excluye el agua, los efectos transparentes y la interfaz.
            camera.cullingMask = source.cullingMask & ((1 << 0) | (1 << 8));
            camera.enabled = false;
            camera.cameraType = CameraType.Reflection;
            camera.targetTexture = target;
            camera.allowMSAA = false;
            camera.useOcclusionCulling = false;
            Matrix4x4 mirror = Matrix4x4.identity;
            mirror.m11 = -1;
            mirror.m13 = 2 * height;
            Vector3 position = mirror.MultiplyPoint(source.transform.position);
            camera.transform.SetPositionAndRotation(position,
                Quaternion.LookRotation(mirror.MultiplyVector(source.transform.forward), mirror.MultiplyVector(source.transform.up)));
            var view = source.worldToCameraMatrix * mirror;
            camera.worldToCameraMatrix = view;
            Vector3 normal = view.MultiplyVector(Vector3.up).normalized;
            Vector3 plane = view.MultiplyPoint(new Vector3(0, height + .015f, 0));
            camera.projectionMatrix = source.projectionMatrix;
            camera.projectionMatrix = camera.CalculateObliqueMatrix(new Vector4(normal.x, normal.y, normal.z, -Vector3.Dot(plane, normal)));
            request.destination = target;
            if (!RenderPipeline.SupportsRenderRequest(camera, request)) return false;
            bool culling = GL.invertCulling;
            try
            {
                GL.invertCulling = !culling;
                RenderPipeline.SubmitRenderRequest(camera, request);
            }
            finally { GL.invertCulling = culling; }
            tieneMuestra = true;
            ultimaCota = height;
            ultimaPosicion = source.transform.position;
            ultimaRotacion = source.transform.rotation;
            ultimaProyeccion = proyeccion;
            muestraPeriferica = periferica;
            instanteMuestra = Time.time;
            Shader.SetGlobalFloat(Cota, height);
            Shader.SetGlobalTexture(Texture, target);
            Shader.SetGlobalMatrix(Projection, GL.GetGPUProjectionMatrix(camera.projectionMatrix, true) * view);
            return true;
        }

        void ReleaseTarget()
        {
            tieneMuestra = false;
            if (!target) return;
            camera.targetTexture = null;
            target.Release();
            Object.Destroy(target);
        }
        public void Dispose()
        {
            Shader.SetGlobalTexture(Texture, null);
            ReleaseTarget();
            if (camera) Object.Destroy(camera.gameObject);
        }
    }
}
