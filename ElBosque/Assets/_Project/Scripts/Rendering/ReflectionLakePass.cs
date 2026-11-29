using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RendererUtils;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.RenderGraphModule.Util;
using UnityEngine.Rendering.Universal;

namespace ElBosque.Rendering
{
    /// <summary>
    /// AguaClara necesita leer la hondura del fondo al componer el lago. Publica su propia lámina para
    /// Bordes en el previo, conservando aparte el fondo que usará la composición transparente.
    /// </summary>
    sealed class ReflectionLakePass : ScriptableRenderPass
    {
        static readonly ShaderTagId Depth = new("ElBosqueLagoProfundidad");
        static readonly ShaderTagId FloatDepth = new("ElBosqueLagoProfundidadColor");
        static readonly int CameraDepth = Shader.PropertyToID("_CameraDepthTexture");
        static readonly int CameraNormals = Shader.PropertyToID("_CameraNormalsTexture");
        static readonly int LakeBottom = Shader.PropertyToID("_ElBosqueFondoLago");
        internal static readonly int UsesLakeBottom = Shader.PropertyToID("_ElBosqueUsaFondoLago");
        sealed class Data { public RendererListHandle list; }

        public ReflectionLakePass()
        {
            renderPassEvent = RenderPassEvent.AfterRenderingPrePasses;
            ConfigureInput(ScriptableRenderPassInput.Depth | ScriptableRenderPassInput.Normal);
        }

        public override void RecordRenderGraph(RenderGraph graph, ContextContainer frame)
        {
            var resources = frame.Get<UniversalResourceData>();
            var depth = resources.cameraDepthTexture;
            var normals = resources.cameraNormalsTexture;
            if (!depth.IsValid() || !normals.IsValid()) return;
            // URP ya terminó el previo de opacos (y su copia si usa priming). El attachment de color
            // conserva su profundidad: los objetos opacos bajo el agua se siguen dibujando con normalidad.
            var fondoDesc = graph.GetTextureDesc(depth);
            bool depthBuffer = GraphicsFormatUtility.IsDepthFormat(fondoDesc.format);
            fondoDesc.name = "Hondura original bajo el lago";
            fondoDesc.clearBuffer = false;
            var fondo = graph.CreateTexture(fondoDesc);
            using (var copy = graph.AddBlitPass(depth, fondo, Vector2.one, Vector2.zero,
                       filterMode: RenderGraphUtils.BlitFilterMode.ClampNearest,
                       passName: "Conservar la profundidad del lecho", returnBuilder: true))
                copy.SetGlobalTextureAfterPass(fondo, LakeBottom);
            var rendering = frame.Get<UniversalRenderingData>();
            var camera = frame.Get<UniversalCameraData>().camera;
            var desc = new RendererListDesc(depthBuffer ? Depth : FloatDepth, rendering.cullResults, camera)
            {
                renderQueueRange = RenderQueueRange.transparent,
                sortingCriteria = SortingCriteria.CommonTransparent
            };
            using var builder = graph.AddRasterRenderPass<Data>("Agua clara · profundidad y normales", out var data);
            data.list = graph.CreateRendererList(desc);
            builder.UseRendererList(data.list);
            builder.SetRenderAttachment(normals, 0, AccessFlags.ReadWrite);
            if (depthBuffer) builder.SetRenderAttachmentDepth(depth, AccessFlags.ReadWrite);
            else
            {
                builder.SetRenderAttachment(depth, 1, AccessFlags.ReadWrite);
                builder.SetRenderAttachmentDepth(resources.activeDepthTexture, AccessFlags.Read);
            }
            builder.SetGlobalTextureAfterPass(depth, CameraDepth);
            builder.SetGlobalTextureAfterPass(normals, CameraNormals);
            builder.AllowGlobalStateModification(true);
            builder.SetRenderFunc(static (Data d, RasterGraphContext context) =>
            {
                context.cmd.SetGlobalFloat(UsesLakeBottom, 1);
                context.cmd.DrawRendererList(d.list);
            });
        }
    }
}
