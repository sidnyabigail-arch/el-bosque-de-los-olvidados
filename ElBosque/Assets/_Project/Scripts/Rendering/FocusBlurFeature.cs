using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

namespace ElBosque.Rendering
{
    /// <summary>
    /// Desenfoque de maqueta (frente D del plan «Luz viva»): profundidad de campo propia, válida con la cámara
    /// ortográfica de ISO, con la perspectiva de TER e INS y con la matriz mezclada de las transiciones (la profundidad
    /// se reconstruye con las filas z y w de la proyección de GPU, sea cual sea). La gobierna el componente de volumen
    /// <see cref="FocusBlur"/>; con intensidad 0, o apagada en <see cref="FocusBlurSettings"/>, no se encola nada.
    ///
    /// Va antes del posprocesado de URP (el resplandor se aplica después, también a los discos de luz) y detrás de
    /// «Bordes» y de la luz volumétrica: el contorno y la bruma se desenfocan con la imagen. La interfaz (UI Toolkit)
    /// se dibuja después de la cámara y no se toca. La da de alta LuzRenderer.Asegura&lt;FocusBlurFeature&gt;("Desenfoque").
    ///
    /// Cuatro pases, los tres primeros a media resolución:
    /// 1. Reducción: cada píxel de media resolución resume 2×2 de la imagen con su círculo de confusión (CoC, con signo:
    ///    positivo detrás del foco, negativo delante). El color es la media de los píxeles del mismo lado del foco que el
    ///    CoC elegido, para que un borde nítido no tiña el fondo.
    /// 2. Desenfoque, con dos salidas: campo lejano (núcleo de discos escalado al CoC del centro; una muestra solo cuenta
    ///    con el menor de los dos CoC, así lo nítido no sangra sobre lo borroso) y campo cercano (lo de delante se reparte
    ///    por su propio radio y cubre lo que hay detrás). Las dos capas salen premultiplicadas por su cobertura.
    /// 3. Filtro de tienda 3×3 sobre las dos capas, para quitar el grano del muestreo.
    /// 4. Composición a resolución completa con el CoC de cada píxel: nítido, capa lejana encima según su CoC y capa
    ///    cercana encima de todo. Al ser capas premultiplicadas, ampliarlas no mete el color del gato en el fondo (sin halo).
    /// Los puntos brillantes (HDR) pueden pesar más en las dos capas y abren en discos suaves.
    /// </summary>
    [DisallowMultipleRendererFeature("Desenfoque de maqueta")]
    public sealed class FocusBlurFeature : ScriptableRendererFeature
    {
        public const string ShaderName = "Hidden/ElBosque/Desenfoque";

        [Tooltip("Hidden/ElBosque/Desenfoque (Shaders/Luz/Desenfoque.shader). Se busca solo si falta.")]
        [SerializeField] Shader shader;

        Material material;
        FocusBlurPass pass;

        /// <summary>El sombreador que usa la feature (lo fija el alta, para que entre en las compilaciones del juego).</summary>
        public Shader BlurShader
        {
            get => shader;
            set
            {
                shader = value;
                CoreUtils.Destroy(material);
                material = null;
            }
        }

        public override void Create()
        {
            if (shader == null) shader = UnityEngine.Shader.Find(ShaderName);
            pass ??= new FocusBlurPass();
            pass.renderPassEvent = RenderPassEvent.BeforeRenderingPostProcessing;
        }

        public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData renderingData)
        {
            if (!FocusBlurSettings.Active) return;
            // Solo la cámara del juego (también cuando se captura en una textura): ni la vista de escena, ni las
            // previsualizaciones, ni cámaras auxiliares sin posprocesado (reflejos).
            if (renderingData.cameraData.cameraType != CameraType.Game || !renderingData.cameraData.postProcessEnabled) return;
            VolumeStack stack = VolumeManager.instance.stack;
            FocusBlur settings = stack != null ? stack.GetComponent<FocusBlur>() : null;
            if (settings == null || !settings.IsActive()) return;
            if (!EnsureMaterial()) return;

            FocusBlurFocus.Frame focus = FocusBlurFocus.Resolve(renderingData.cameraData.camera, settings);
            if (!pass.Setup(material, settings, focus, FocusBlurSettings.Quality)) return;
            pass.ConfigureInput(ScriptableRenderPassInput.Depth);
            pass.requiresIntermediateTexture = true;
            renderer.EnqueuePass(pass);
        }

        protected override void Dispose(bool disposing)
        {
            CoreUtils.Destroy(material);
            material = null;
        }

        bool EnsureMaterial()
        {
            if (material != null) return true;
            if (shader == null) shader = UnityEngine.Shader.Find(ShaderName);
            if (shader == null || !shader.isSupported) return false;
            material = CoreUtils.CreateEngineMaterial(shader);
            return material != null;
        }

        /// <summary>Los cuatro pases de render graph. Todo lo que leen las funciones de render va en <see cref="PassData"/>.</summary>
        sealed class FocusBlurPass : ScriptableRenderPass
        {
            const int ReducePass = 0;
            const int BlurPass = 1;
            const int FilterPass = 2;
            const int ComposePass = 3;
            const int KernelCapacity = 64;

            static readonly int BlitTextureId = Shader.PropertyToID("_BlitTexture");
            static readonly int BlitScaleBiasId = Shader.PropertyToID("_BlitScaleBias");
            static readonly int DepthId = Shader.PropertyToID("_DesenfoqueProfundidad");
            static readonly int FarLayerId = Shader.PropertyToID("_DesenfoqueLejos");
            static readonly int NearLayerId = Shader.PropertyToID("_DesenfoqueCerca");
            static readonly int ProjectionId = Shader.PropertyToID("_DesenfoqueProyeccion");
            static readonly int FarParamsId = Shader.PropertyToID("_DesenfoqueLejosParams");
            static readonly int NearParamsId = Shader.PropertyToID("_DesenfoqueCercaParams");
            static readonly int TexelId = Shader.PropertyToID("_DesenfoqueTexel");
            static readonly int SizeId = Shader.PropertyToID("_DesenfoqueTamano");
            static readonly int HighlightsId = Shader.PropertyToID("_DesenfoqueBrillos");
            static readonly int KernelId = Shader.PropertyToID("_DesenfoqueNucleo");
            static readonly int SamplesId = Shader.PropertyToID("_DesenfoqueMuestras");

            // Núcleos de discos concéntricos (como el bokeh de URP), con el centro primero: x, y en el disco unidad; z = radio.
            static readonly Vector4[] KernelHigh = BuildKernel(3, 7);
            static readonly Vector4[] KernelMedium = BuildKernel(2, 8);
            static readonly Vector4[] KernelLow = BuildKernel(2, 5);
            static readonly int SamplesHigh = KernelSamples(3, 7);
            static readonly int SamplesMedium = KernelSamples(2, 8);
            static readonly int SamplesLow = KernelSamples(2, 5);

            static readonly MaterialPropertyBlock Block = new MaterialPropertyBlock();
            static readonly ProfilingSampler ReduceSampler = new ProfilingSampler("Desenfoque · reducción");
            static readonly ProfilingSampler BlurSampler = new ProfilingSampler("Desenfoque · discos");
            static readonly ProfilingSampler FilterSampler = new ProfilingSampler("Desenfoque · filtro");
            static readonly ProfilingSampler ComposeSampler = new ProfilingSampler("Desenfoque · composición");

            /// <summary>Muestreadores de los cuatro pases (para medir su coste en GPU).</summary>
            public static ProfilingSampler[] Samplers => new[] { ReduceSampler, BlurSampler, FilterSampler, ComposeSampler };

            Material material;
            FocusBlurFocus.Frame focus;
            float intensity;
            Vector4 highlights;
            Vector4[] kernel;
            int samples;

            public FocusBlurPass()
            {
                profilingSampler = new ProfilingSampler("Desenfoque de maqueta");
            }

            /// <summary>Prepara el fotograma. False si no hay nada que desenfocar (los dos radios quedan en nada).</summary>
            public bool Setup(Material blurMaterial, FocusBlur settings, FocusBlurFocus.Frame frame, FocusBlurQuality quality)
            {
                material = blurMaterial;
                focus = frame;
                intensity = settings.intensity.value;
                highlights = new Vector4(settings.highlightThreshold.value, settings.highlightBoost.value, 0f, 0f);
                switch (quality)
                {
                    case FocusBlurQuality.Low: kernel = KernelLow; samples = SamplesLow; break;
                    case FocusBlurQuality.Medium: kernel = KernelMedium; samples = SamplesMedium; break;
                    default: kernel = KernelHigh; samples = SamplesHigh; break;
                }
                return intensity * Mathf.Max(frame.Profile.NearRadius, frame.Profile.FarRadius) > 1e-4f;
            }

            sealed class PassData
            {
                internal Material material;
                internal int shaderPass;
                internal TextureHandle source;
                internal TextureHandle depth;
                internal TextureHandle farLayer;
                internal TextureHandle nearLayer;
                internal Vector4 projection;
                internal Vector4 farParams;
                internal Vector4 nearParams;
                internal Vector4 texel;
                internal Vector4 size;
                internal Vector4 highlights;
                internal Vector4[] kernel;
                internal int samples;
            }

            public override void RecordRenderGraph(RenderGraph renderGraph, ContextContainer frameData)
            {
                var resources = frameData.Get<UniversalResourceData>();
                var cameraData = frameData.Get<UniversalCameraData>();
                if (material == null || resources.isActiveTargetBackBuffer) return;
                TextureHandle source = resources.cameraColor;
                TextureHandle depth = resources.cameraDepthTexture;
                if (!source.IsValid() || !depth.IsValid()) return;

                TextureDesc fullDesc = renderGraph.GetTextureDesc(source);
                int width = fullDesc.width, height = fullDesc.height;
                if (fullDesc.sizeMode != TextureSizeMode.Explicit || width <= 0 || height <= 0)
                {
                    width = cameraData.cameraTargetDescriptor.width;
                    height = cameraData.cameraTargetDescriptor.height;
                }
                int halfWidth = Mathf.Max(1, (width + 1) / 2);
                int halfHeight = Mathf.Max(1, (height + 1) / 2);

                // Radios en píxeles de media resolución: el tanto por ciento es de la altura de la pantalla.
                float pixelsPerPercent = halfHeight * 0.01f * intensity;
                FocusBlurProfile profile = focus.Profile;
                var farParams = new Vector4(focus.FarStart, 1f / Mathf.Max(0.05f, profile.FarRamp), profile.FarRadius * pixelsPerPercent, 0f);
                var nearParams = new Vector4(focus.NearStart, 1f / Mathf.Max(0.05f, profile.NearRamp), profile.NearRadius * pixelsPerPercent, 0f);

                // Filas z y w de la proyección de GPU: la profundidad de vista sale igual en ortográfica, en perspectiva y
                // con la matriz mezclada que pone CameraDirector en las transiciones.
                Matrix4x4 gpu = GL.GetGPUProjectionMatrix(cameraData.GetProjectionMatrix(), true);
                var projection = new Vector4(gpu.m22, gpu.m23, gpu.m32, gpu.m33);
                var texel = new Vector4(1f / halfWidth, 1f / halfHeight, 1f / width, 1f / height);
                var size = new Vector4(width, height, halfWidth, halfHeight);

                TextureDesc halfDesc = fullDesc;
                halfDesc.sizeMode = TextureSizeMode.Explicit;
                halfDesc.width = halfWidth;
                halfDesc.height = halfHeight;
                halfDesc.format = GraphicsFormat.R16G16B16A16_SFloat;
                halfDesc.msaaSamples = MSAASamples.None;
                halfDesc.bindTextureMS = false;
                halfDesc.useMipMap = false;
                halfDesc.autoGenerateMips = false;
                halfDesc.enableRandomWrite = false;
                halfDesc.filterMode = FilterMode.Bilinear;
                halfDesc.wrapMode = TextureWrapMode.Clamp;
                halfDesc.clearBuffer = false;
                halfDesc.discardBuffer = false;

                TextureHandle reduced = Create(renderGraph, halfDesc, "_DesenfoqueReducido");
                TextureHandle far = Create(renderGraph, halfDesc, "_DesenfoqueLejos");
                TextureHandle near = Create(renderGraph, halfDesc, "_DesenfoqueCerca");
                TextureHandle farFiltered = Create(renderGraph, halfDesc, "_DesenfoqueLejosFiltrado");
                TextureHandle nearFiltered = Create(renderGraph, halfDesc, "_DesenfoqueCercaFiltrado");

                TextureDesc outputDesc = fullDesc;
                outputDesc.msaaSamples = MSAASamples.None;
                outputDesc.bindTextureMS = false;
                outputDesc.clearBuffer = false;
                outputDesc.discardBuffer = false;
                outputDesc.filterMode = FilterMode.Bilinear;
                TextureHandle output = Create(renderGraph, outputDesc, "_DesenfoqueColor");

                // 1. Reducción a media resolución con el CoC de cada bloque.
                using (var builder = renderGraph.AddRasterRenderPass<PassData>(ReduceSampler.name, out var data, ReduceSampler))
                {
                    Fill(data, ReducePass, source, depth, TextureHandle.nullHandle, TextureHandle.nullHandle, projection, farParams, nearParams, texel, size);
                    builder.UseTexture(source, AccessFlags.Read);
                    builder.UseTexture(depth, AccessFlags.Read);
                    builder.SetRenderAttachment(reduced, 0, AccessFlags.Write);
                    builder.SetRenderFunc(static (PassData d, RasterGraphContext context) => Execute(d, context));
                }

                // 2. Discos: campo lejano y cercano a la vez (dos salidas).
                using (var builder = renderGraph.AddRasterRenderPass<PassData>(BlurSampler.name, out var data, BlurSampler))
                {
                    Fill(data, BlurPass, reduced, TextureHandle.nullHandle, TextureHandle.nullHandle, TextureHandle.nullHandle, projection, farParams, nearParams, texel, size);
                    builder.UseTexture(reduced, AccessFlags.Read);
                    builder.SetRenderAttachment(far, 0, AccessFlags.Write);
                    builder.SetRenderAttachment(near, 1, AccessFlags.Write);
                    builder.SetRenderFunc(static (PassData d, RasterGraphContext context) => Execute(d, context));
                }

                // 3. Filtro de tienda sobre las dos capas.
                using (var builder = renderGraph.AddRasterRenderPass<PassData>(FilterSampler.name, out var data, FilterSampler))
                {
                    Fill(data, FilterPass, TextureHandle.nullHandle, TextureHandle.nullHandle, far, near, projection, farParams, nearParams, texel, size);
                    builder.UseTexture(far, AccessFlags.Read);
                    builder.UseTexture(near, AccessFlags.Read);
                    builder.SetRenderAttachment(farFiltered, 0, AccessFlags.Write);
                    builder.SetRenderAttachment(nearFiltered, 1, AccessFlags.Write);
                    builder.SetRenderFunc(static (PassData d, RasterGraphContext context) => Execute(d, context));
                }

                // 4. Composición a resolución completa en una textura nueva, que pasa a ser el color de la cámara.
                using (var builder = renderGraph.AddRasterRenderPass<PassData>(ComposeSampler.name, out var data, ComposeSampler))
                {
                    Fill(data, ComposePass, source, depth, farFiltered, nearFiltered, projection, farParams, nearParams, texel, size);
                    builder.UseTexture(source, AccessFlags.Read);
                    builder.UseTexture(depth, AccessFlags.Read);
                    builder.UseTexture(farFiltered, AccessFlags.Read);
                    builder.UseTexture(nearFiltered, AccessFlags.Read);
                    builder.SetRenderAttachment(output, 0, AccessFlags.Write);
                    builder.SetRenderFunc(static (PassData d, RasterGraphContext context) => Execute(d, context));
                }

                resources.cameraColor = output;
            }

            static TextureHandle Create(RenderGraph renderGraph, TextureDesc desc, string name)
            {
                desc.name = name;
                return renderGraph.CreateTexture(desc);
            }

            /// <summary>Rellena todos los campos que lee la función de render (los PassData se reciclan entre fotogramas).</summary>
            void Fill(PassData data, int shaderPass, TextureHandle source, TextureHandle depth, TextureHandle farLayer, TextureHandle nearLayer,
                Vector4 projection, Vector4 farParams, Vector4 nearParams, Vector4 texel, Vector4 size)
            {
                data.material = material;
                data.shaderPass = shaderPass;
                data.source = source;
                data.depth = depth;
                data.farLayer = farLayer;
                data.nearLayer = nearLayer;
                data.projection = projection;
                data.farParams = farParams;
                data.nearParams = nearParams;
                data.texel = texel;
                data.size = size;
                data.highlights = highlights;
                data.kernel = kernel;
                data.samples = samples;
            }

            /// <summary>
            /// Un triángulo a pantalla completa con todos los valores en un bloque de propiedades: el bloque se copia al
            /// grabar la orden, así que los cuatro pases no se pisan aunque compartan material.
            /// </summary>
            static void Execute(PassData data, RasterGraphContext context)
            {
                MaterialPropertyBlock block = Block;
                block.Clear();
                if (data.source.IsValid()) block.SetTexture(BlitTextureId, (Texture)data.source);
                if (data.depth.IsValid()) block.SetTexture(DepthId, (Texture)data.depth);
                if (data.farLayer.IsValid()) block.SetTexture(FarLayerId, (Texture)data.farLayer);
                if (data.nearLayer.IsValid()) block.SetTexture(NearLayerId, (Texture)data.nearLayer);
                block.SetVector(BlitScaleBiasId, new Vector4(1f, 1f, 0f, 0f));
                block.SetVector(ProjectionId, data.projection);
                block.SetVector(FarParamsId, data.farParams);
                block.SetVector(NearParamsId, data.nearParams);
                block.SetVector(TexelId, data.texel);
                block.SetVector(SizeId, data.size);
                block.SetVector(HighlightsId, data.highlights);
                block.SetVectorArray(KernelId, data.kernel);
                block.SetFloat(SamplesId, data.samples);
                context.cmd.DrawProcedural(Matrix4x4.identity, data.material, data.shaderPass, MeshTopology.Triangles, 3, 1, block);
            }

            /// <summary>
            /// Anillos concéntricos de 1·n, 2·n… puntos (el último en el borde del disco), cada anillo girado medio paso para
            /// que las muestras no se alineen. Siempre 64 entradas: el tamaño de una matriz de sombreador no puede cambiar.
            /// </summary>
            static Vector4[] BuildKernel(int rings, int pointsPerRing)
            {
                var kernel = new Vector4[KernelCapacity];
                int count = 0;
                kernel[count++] = Vector4.zero;
                float bias = 1f / pointsPerRing;
                for (int ring = 1; ring <= rings; ring++)
                {
                    float radius = (ring + bias) / (rings + bias);
                    int points = ring * pointsPerRing;
                    float offset = ring * 0.5f * (2f * Mathf.PI / points);
                    for (int i = 0; i < points && count < KernelCapacity; i++)
                    {
                        float angle = offset + 2f * Mathf.PI * i / points;
                        kernel[count++] = new Vector4(Mathf.Cos(angle) * radius, Mathf.Sin(angle) * radius, radius, 0f);
                    }
                }
                return kernel;
            }

            /// <summary>Muestras de <see cref="BuildKernel"/>: el centro y n·(1 + 2 + … + anillos).</summary>
            static int KernelSamples(int rings, int pointsPerRing) => Mathf.Min(KernelCapacity, 1 + pointsPerRing * rings * (rings + 1) / 2);
        }
    }
}
