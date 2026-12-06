using System.Collections.Generic;
using ElBosque.Cameras;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RendererUtils;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

namespace ElBosque.Rendering
{
    [DisallowMultipleRendererFeature("Ocultación suave")]
    public sealed class GhostFeature : ScriptableRendererFeature
    {
        public enum QualityLevel { Off, Low, Medium, High }
        public static QualityLevel Quality { get; set; } = QualityLevel.High;
        internal static int SampleCount => Quality == QualityLevel.Low ? 9 : Quality == QualityLevel.Medium ? 13 : 17;
        [SerializeField] Shader surface;
        [SerializeField] Material ink;
        [SerializeField] ScriptableRendererFeature ambientOcclusion;
        [SerializeField] Vector2 contact = new(.35f, 1.2f);
        public void ConfigureContact(ScriptableRendererFeature source, float radius, float intensity)
        {
            ambientOcclusion = source;
            contact = new Vector2(radius, intensity);
        }
        public Material Ink { get => ink; set => ink = value; }
        public Shader Shader { get => surface; set => surface = value; }
        static GhostFeature activeFeature;
        static Camera activeView;
        static int activeFrame;
        internal static void SelectFor(Camera view)
        {
            SurfaceShader = activeView == view && activeFeature && activeFeature.isActive &&
                Time.frameCount - activeFrame <= 1 ? activeFeature.surface : null;
        }
        internal static Shader SurfaceShader { get; private set; }
        internal static readonly List<IsoOccluder> Moving = new(32);
        static int lastFrame = -1;
        GhostPass pass;

        internal static void Advance(float dt)
        {
            if (lastFrame == Time.frameCount) return;
            lastFrame = Time.frameCount;
            for (int i = Moving.Count - 1; i >= 0; i--)
                if (!Moving[i] || !Moving[i].Advance(dt)) Moving.RemoveAt(i);
        }

        public override void Create()
        {
            pass = new GhostPass { renderPassEvent = RenderPassEvent.BeforeRenderingPostProcessing };
            pass.ConfigureInput(ScriptableRenderPassInput.Depth);
        }
        public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData data)
        {
            if (!surface || data.cameraData.cameraType != CameraType.Game) return;
            if (data.cameraData.camera.CompareTag("MainCamera"))
            {
                activeFeature = this;
                activeView = data.cameraData.camera;
                activeFrame = Time.frameCount;
            }
            if (Moving.Count == 0) return;
            pass.ink = ink;
            pass.contact = ambientOcclusion && ambientOcclusion.isActive ? contact : Vector2.zero;
            renderer.EnqueuePass(pass);
        }

        sealed class GhostPass : ScriptableRenderPass
        {
            public Material ink;
            public Vector2 contact;
            sealed class Data
            {
                public RendererListHandle list;
                public Color lineColor;
                public float threshold;
                public Vector4 contact;
            }
            static readonly int GhostContact = Shader.PropertyToID("_ElBosqueContactoFantasma");
            static readonly int GhostEyeDepth = Shader.PropertyToID("_ElBosqueDistanciaFantasma");
            static readonly int GhostInk = Shader.PropertyToID("_ElBosqueTintaFantasma");
            static readonly int GhostThreshold = Shader.PropertyToID("_ElBosqueUmbralFantasma");
            static readonly ShaderTagId Depth = new("ElBosqueGhostDepth");
            static readonly ShaderTagId Color = new("ElBosqueGhostColor");

            public override void RecordRenderGraph(RenderGraph graph, ContextContainer frame)
            {
                var res = frame.Get<UniversalResourceData>();
                var rendering = frame.Get<UniversalRenderingData>();
                var view = frame.Get<UniversalCameraData>();
                var desc = graph.GetTextureDesc(res.activeDepthTexture);
                desc.name = "Profundidad privada de los fantasmas";
                desc.format = GraphicsFormatUtility.GetDepthStencilFormat(24,8);
                desc.clearBuffer = true;
                var depth = graph.CreateTexture(desc);
                desc.name = "Distancia a la cara visible del fantasma";
                desc.format = GraphicsFormat.R32_SFloat;
                desc.clearColor = UnityEngine.Color.clear;
                desc.bindTextureMS = false;
                var eyeDepth = graph.CreateTexture(desc);

                RendererListHandle List(ShaderTagId tag) => graph.CreateRendererList(new RendererListDesc(tag,rendering.cullResults,view.camera) {
                    renderQueueRange = RenderQueueRange.all, sortingCriteria = SortingCriteria.CommonOpaque,
                    rendererConfiguration = rendering.perObjectData
                });
                using (var b = graph.AddRasterRenderPass<Data>("Fantasmas · superficie visible",out var d))
                {
                    d.list = List(Depth);
                    b.UseRendererList(d.list);
                    b.UseTexture(res.cameraDepthTexture);
                    b.SetRenderAttachmentDepth(depth,AccessFlags.Write);
                    b.SetRenderAttachment(eyeDepth, 0, AccessFlags.Write);
                    b.SetGlobalTextureAfterPass(eyeDepth, GhostEyeDepth);
                    b.SetRenderFunc(static (Data p,RasterGraphContext ctx) => ctx.cmd.DrawRendererList(p.list));
                }
                using (var b = graph.AddRasterRenderPass<Data>("Fantasmas · color uniforme",out var d))
                {
                    d.list = List(Color);
                    d.contact = new Vector4(contact.x, contact.y, 0, 0);
                    d.lineColor = ink ? ink.GetColor("_OutlineColor") : new Color(.16f,.10f,.07f,.65f);
                    if (QualitySettings.activeColorSpace == ColorSpace.Linear) d.lineColor = d.lineColor.linear;
                    d.threshold = ink ? ink.GetFloat("_DepthThreshold") : .12f;
                    b.UseTexture(eyeDepth);
                    b.UseTexture(res.cameraDepthTexture);
                    b.AllowGlobalStateModification(true);
                    b.UseRendererList(d.list);
                    if(res.mainShadowsTexture.IsValid()) b.UseTexture(res.mainShadowsTexture);
                    if(res.additionalShadowsTexture.IsValid()) b.UseTexture(res.additionalShadowsTexture);
                    b.SetRenderAttachment(res.activeColorTexture,0,AccessFlags.ReadWrite);
                    b.SetRenderAttachmentDepth(depth,AccessFlags.ReadWrite);
                    b.SetRenderFunc(static (Data p,RasterGraphContext ctx) =>
                    {
                        ctx.cmd.SetGlobalColor(GhostInk, p.lineColor);
                        ctx.cmd.SetGlobalVector(GhostContact, p.contact);
                        ctx.cmd.SetGlobalFloat(GhostThreshold, p.threshold);
                        ctx.cmd.DrawRendererList(p.list);
                    });
                }
            }
        }
    }
}
