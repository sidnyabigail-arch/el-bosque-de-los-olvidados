using ElBosque.Cameras;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RendererUtils;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

namespace ElBosque.Rendering
{
    /// <summary>La tinta se dibuja con su malla después de la luz y el desenfoque de la habitación.</summary>
    public sealed class BookInkFeature : ScriptableRendererFeature
    {
        InkPass ink;
        public override void Create() => ink = new InkPass {
            renderPassEvent = RenderPassEvent.AfterRenderingPostProcessing
        };
        public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData data)
        {
            if (data.cameraData.camera.TryGetComponent<CameraDirector>(out var director) && director.Reading)
                renderer.EnqueuePass(ink);
        }
        sealed class InkPass : ScriptableRenderPass
        {
            static readonly ShaderTagId Tag = new ShaderTagId("ElBosqueFolio");
            sealed class PassData
            {
                public RendererListHandle sheets;
            }
            public override void RecordRenderGraph(RenderGraph graph, ContextContainer frame)
            {
                var res = frame.Get<UniversalResourceData>();
                var camera = frame.Get<UniversalCameraData>().camera;
                var desc = new RendererListDesc(Tag, frame.Get<UniversalRenderingData>().cullResults,
                                                camera) { sortingCriteria = SortingCriteria.CommonTransparent,
                                                          renderQueueRange = RenderQueueRange.transparent };
                using var builder = graph.AddRasterRenderPass<PassData>("Lectura · tinta y papel", out var data);
                data.sheets = graph.CreateRendererList(desc);
                builder.UseRendererList(data.sheets);
                builder.SetRenderAttachment(res.activeColorTexture, 0, AccessFlags.ReadWrite);
                builder.SetRenderFunc(static (PassData p, RasterGraphContext ctx) => ctx.cmd.DrawRendererList(p.sheets));
            }
        }
    }
}
