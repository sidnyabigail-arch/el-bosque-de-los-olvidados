using Unity.Collections;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

namespace ElBosque.Rendering
{
    /// <summary>
    /// Pase de la luz volumétrica, en seis pasadas de RenderGraph:
    /// 0. «Lamparas» (16 × 16) y su suma (16 × 1): cuánto tapa la escena a cada luz con halo, midiendo la profundidad
    ///    en un disco alrededor de su núcleo. Sin ella, el farol de detrás de una pared brillaba por delante.
    /// 1. «Integra» (media resolución): para cada píxel, el rayo de la cámara se recorta a la capa de bruma y se
    ///    integra por pasos con la sombra en cascada del sol, las nubes del contrato de luz y la luz del cielo; los
    ///    halos de las luces puntuales se suman con una integral analítica (sin pasos, sin ruido). Escribe la luz
    ///    recogida y la transmitancia (RGBA16F) y la distancia de la escena a lo largo del rayo (R32F).
    /// 2 y 3. Desenfoque bilateral horizontal y vertical: borra el tramado 4×4 de los pasos sin cruzar bordes de
    ///    profundidad (el núcleo 1/2-1-1-1-1/2 suma por igual las cuatro fases del tramado).
    /// 4. «Compone» (resolución completa): reescala respetando la profundidad y mezcla sobre el color de la cámara
    ///    con «Blend One SrcAlpha»: color × transmitancia + luz. Sin copia del color.
    ///
    /// La posición del mundo se reconstruye con la inversa de vista-proyección en los dos extremos del rayo
    /// (plano cercano y profundidad de la escena): vale en ortográfica (ISO), en perspectiva (TER, INS) y con la
    /// matriz mezclada de las transiciones de CameraDirector.
    /// </summary>
    sealed class VolumetricLightPass : ScriptableRenderPass
    {
        const int MaxLights = 16;
        const int PassIntegrate = 0, PassBlurH = 1, PassBlurV = 2, PassComposite = 3, PassLamps = 4, PassSumLamps = 5;
        // Distancia máxima que se integra a lo largo del rayo (m): el cielo de TER no acumula bruma sin fin.
        const float MaxDistance = 150f;
        // Lado del cubo de ruido (vóxeles); se repite en las tres direcciones.
        const int NoiseSize = 32;

        static readonly int InvViewProjId = Shader.PropertyToID("_VolInvVP");
        static readonly int ViewProjId = Shader.PropertyToID("_VolVP");
        static readonly int SizeId = Shader.PropertyToID("_VolTamano");
        static readonly int LayerId = Shader.PropertyToID("_VolCapa");
        static readonly int DiffuseGroundFogId = Shader.PropertyToID("_VolBrumaDifusa");
        static readonly int GroundFogId = Shader.PropertyToID("_VolBaja");
        static readonly int SunId = Shader.PropertyToID("_VolSol");
        static readonly int SunDirId = Shader.PropertyToID("_VolSolDir");
        static readonly int SkyId = Shader.PropertyToID("_VolCielo");
        static readonly int NoiseId = Shader.PropertyToID("_VolRuido");
        static readonly int NoiseOffsetId = Shader.PropertyToID("_VolRuidoDesp");
        static readonly int StepsId = Shader.PropertyToID("_VolPasos");
        static readonly int HaloId = Shader.PropertyToID("_VolHalo");
        static readonly int LightPositionsId = Shader.PropertyToID("_VolLucesPos");
        static readonly int LightColorsId = Shader.PropertyToID("_VolLucesColor");
        static readonly int LightDirectionsId = Shader.PropertyToID("_VolLucesDir");
        static readonly int NoiseTextureId = Shader.PropertyToID("_VolRuidoTex");
        static readonly int VisibilityTextureId = Shader.PropertyToID("_VolVisTex");
        static readonly int LightTextureId = Shader.PropertyToID("_VolLuzTex");
        static readonly int DistanceTextureId = Shader.PropertyToID("_VolDistTex");
        static readonly int CameraDepthId = Shader.PropertyToID("_CameraDepthTexture");
        static readonly int ShadowmapId = Shader.PropertyToID("_MainLightShadowmapTexture");
        static readonly int BlitScaleBiasId = Shader.PropertyToID("_BlitScaleBias");

        static readonly MaterialPropertyBlock Block = new MaterialPropertyBlock();
        static readonly Vector3[] AmbientDirections =
        {
            Vector3.up, Vector3.down, Vector3.left, Vector3.right, Vector3.forward, Vector3.back,
        };
        static readonly Color[] AmbientSamples = new Color[6];

        // Desplazamiento del ruido acumulado con el tiempo de juego (se congela en pausa y no salta al cambiar el
        // viento o el tamaño). En unidades de la textura de ruido, que se repite cada 1.
        static Vector3 noiseOffset;
        static int noiseOffsetFrame = -1;
        static Texture3D noiseTexture;

        /// <summary>Valores del fotograma para el sombreador; los comparten las pasadas de una cámara.</summary>
        sealed class Parameters
        {
            public Matrix4x4 invViewProj, viewProj;
            public float diffuseGroundFog;
            public Vector4 size, layer, groundFog, sun, sunDir, sky, noise, noiseOffset, steps, halo;
            public readonly Vector4[] lightPositions = new Vector4[MaxLights];
            public readonly Vector4[] lightColors = new Vector4[MaxLights];
            public readonly Vector4[] lightDirections = new Vector4[MaxLights];
            public Texture3D noiseTexture;

            public void Apply(MaterialPropertyBlock block)
            {
                block.SetMatrix(InvViewProjId, invViewProj);
                block.SetMatrix(ViewProjId, viewProj);
                block.SetVector(SizeId, size);
                block.SetVector(LayerId, layer);
                block.SetVector(GroundFogId, groundFog);
                block.SetFloat(DiffuseGroundFogId, diffuseGroundFog);
                block.SetVector(SunId, sun);
                block.SetVector(SunDirId, sunDir);
                block.SetVector(SkyId, sky);
                block.SetVector(NoiseId, noise);
                block.SetVector(NoiseOffsetId, noiseOffset);
                block.SetVector(StepsId, steps);
                block.SetVector(HaloId, halo);
                block.SetVectorArray(LightPositionsId, lightPositions);
                block.SetVectorArray(LightColorsId, lightColors);
                block.SetVectorArray(LightDirectionsId, lightDirections);
                if (noiseTexture != null) block.SetTexture(NoiseTextureId, noiseTexture);
            }
        }

        sealed class PassData
        {
            public Material material;
            public int pass;
            public Parameters parameters;
            public TextureHandle depth;
            public TextureHandle shadows;
            public TextureHandle visibility;
            public TextureHandle light;
            public TextureHandle distance;
        }

        readonly Parameters parameters = new Parameters();
        readonly float[] lightScores = new float[MaxLights];
        readonly Plane[] lightFrustum = new Plane[6];
        Material material;
        VolumetricLight settings;
        VolumetricLightQuality quality;

        public VolumetricLightPass()
        {
            profilingSampler = new ProfilingSampler("Luz volumétrica");
            renderPassEvent = RenderPassEvent.BeforeRenderingPostProcessing;
        }

        public void Setup(Material material, VolumetricLight settings, VolumetricLightQuality quality)
        {
            this.material = material;
            this.settings = settings;
            this.quality = quality;
            renderPassEvent = RenderPassEvent.BeforeRenderingPostProcessing;
            // Lee la profundidad de la escena y compone sobre el color: hace falta una textura intermedia.
            ConfigureInput(ScriptableRenderPassInput.Depth);
            requiresIntermediateTexture = true;
        }

        public void Dispose()
        {
            if (noiseTexture != null) CoreUtils.Destroy(noiseTexture);
            noiseTexture = null;
        }

        public override void RecordRenderGraph(RenderGraph renderGraph, ContextContainer frameData)
        {
            if (material == null || settings == null) return;
            var resourceData = frameData.Get<UniversalResourceData>();
            var cameraData = frameData.Get<UniversalCameraData>();
            var lightData = frameData.Get<UniversalLightData>();
            var shadowData = frameData.Get<UniversalShadowData>();
            if (resourceData.isActiveTargetBackBuffer || !resourceData.cameraDepthTexture.IsValid()) return;

            int fullWidth = Mathf.Max(1, cameraData.cameraTargetDescriptor.width);
            int fullHeight = Mathf.Max(1, cameraData.cameraTargetDescriptor.height);
            int halfWidth = Mathf.Max(1, (fullWidth + 1) / 2);
            int halfHeight = Mathf.Max(1, (fullHeight + 1) / 2);

            TextureHandle shadows = resourceData.mainShadowsTexture;
            bool sunShadows = shadows.IsValid() && shadowData.supportsMainLightShadows && lightData.mainLightIndex >= 0;
            FillParameters(cameraData, lightData, shadowData, sunShadows, fullWidth, fullHeight, halfWidth, halfHeight);

            // Texturas de media resolución, a partir de la descripción del color de la cámara.
            TextureDesc desc = renderGraph.GetTextureDesc(resourceData.activeColorTexture);
            desc.sizeMode = TextureSizeMode.Explicit;
            desc.width = halfWidth;
            desc.height = halfHeight;
            desc.slices = 1;
            desc.dimension = TextureDimension.Tex2D;
            desc.depthBufferBits = DepthBits.None;
            desc.msaaSamples = MSAASamples.None;
            desc.bindTextureMS = false;
            desc.useMipMap = false;
            desc.autoGenerateMips = false;
            desc.enableRandomWrite = false;
            desc.useDynamicScale = false;
            desc.useDynamicScaleExplicit = false;
            desc.isShadowMap = false;
            desc.vrUsage = VRTextureUsage.None;
            desc.filterMode = FilterMode.Point;
            desc.wrapMode = TextureWrapMode.Clamp;
            desc.clearBuffer = false;
            desc.format = GraphicsFormat.R16G16B16A16_SFloat;
            desc.name = "_VolLuz";
            TextureHandle light = renderGraph.CreateTexture(desc);
            desc.name = "_VolLuzH";
            TextureHandle lightH = renderGraph.CreateTexture(desc);
            desc.name = "_VolLuzV";
            TextureHandle lightV = renderGraph.CreateTexture(desc);
            desc.format = GraphicsFormat.R32_SFloat;
            desc.name = "_VolDist";
            TextureHandle distance = renderGraph.CreateTexture(desc);

            // 0. Visibilidad de las lámparas con halo (solo si hay alguna).
            TextureHandle visibility = TextureHandle.nullHandle;
            if (parameters.steps.z > 0f)
            {
                desc.width = MaxLights;
                // Cada fila integra 16 de los 256 puntos del disco en paralelo.
                desc.height = 16;
                desc.format = GraphicsFormat.R32G32_SFloat;
                desc.name = "_VolVisParcial";
                TextureHandle partialVisibility = renderGraph.CreateTexture(desc);
                using (var builder = renderGraph.AddRasterRenderPass<PassData>("Luz volumétrica: lámparas", out var data, profilingSampler))
                {
                    InitData(data, PassLamps, resourceData.cameraDepthTexture, TextureHandle.nullHandle, TextureHandle.nullHandle);
                    builder.UseTexture(resourceData.cameraDepthTexture, AccessFlags.Read);
                    builder.SetRenderAttachment(partialVisibility, 0, AccessFlags.WriteAll);
                    builder.SetRenderFunc(static (PassData d, RasterGraphContext context) => Draw(d, context));
                }
                desc.height = 1;
                desc.format = GraphicsFormat.R16G16_SFloat;
                desc.name = "_VolVis";
                visibility = renderGraph.CreateTexture(desc);
                using (var builder = renderGraph.AddRasterRenderPass<PassData>("Luz volumétrica: sumar muestras del halo", out var data, profilingSampler))
                {
                    InitData(data, PassSumLamps, TextureHandle.nullHandle, TextureHandle.nullHandle, TextureHandle.nullHandle);
                    data.visibility = partialVisibility;
                    builder.UseTexture(partialVisibility, AccessFlags.Read);
                    builder.SetRenderAttachment(visibility, 0, AccessFlags.WriteAll);
                    builder.SetRenderFunc(static (PassData d, RasterGraphContext context) => Draw(d, context));
                }
            }

            // 1. Integración.
            using (var builder = renderGraph.AddRasterRenderPass<PassData>("Luz volumétrica: integra", out var data, profilingSampler))
            {
                InitData(data, PassIntegrate, resourceData.cameraDepthTexture, TextureHandle.nullHandle, TextureHandle.nullHandle);
                builder.UseTexture(resourceData.cameraDepthTexture, AccessFlags.Read);
                if (sunShadows)
                {
                    // Se declara para que RenderGraph no libere ni reutilice el mapa de sombras antes de este pase.
                    data.shadows = shadows;
                    builder.UseTexture(shadows, AccessFlags.Read);
                }
                if (visibility.IsValid())
                {
                    data.visibility = visibility;
                    builder.UseTexture(visibility, AccessFlags.Read);
                }
                builder.SetRenderAttachment(light, 0, AccessFlags.WriteAll);
                builder.SetRenderAttachment(distance, 1, AccessFlags.WriteAll);
                builder.SetRenderFunc(static (PassData d, RasterGraphContext context) => Draw(d, context));
            }

            // 2 y 3. Desenfoque bilateral separable.
            using (var builder = renderGraph.AddRasterRenderPass<PassData>("Luz volumétrica: desenfoque H", out var data, profilingSampler))
            {
                InitData(data, PassBlurH, TextureHandle.nullHandle, light, distance);
                builder.UseTexture(light, AccessFlags.Read);
                builder.UseTexture(distance, AccessFlags.Read);
                builder.SetRenderAttachment(lightH, 0, AccessFlags.WriteAll);
                builder.SetRenderFunc(static (PassData d, RasterGraphContext context) => Draw(d, context));
            }
            using (var builder = renderGraph.AddRasterRenderPass<PassData>("Luz volumétrica: desenfoque V", out var data, profilingSampler))
            {
                InitData(data, PassBlurV, TextureHandle.nullHandle, lightH, distance);
                builder.UseTexture(lightH, AccessFlags.Read);
                builder.UseTexture(distance, AccessFlags.Read);
                builder.SetRenderAttachment(lightV, 0, AccessFlags.WriteAll);
                builder.SetRenderFunc(static (PassData d, RasterGraphContext context) => Draw(d, context));
            }

            // 4. Composición sobre el color de la cámara (mezcla por hardware, sin copia).
            using (var builder = renderGraph.AddRasterRenderPass<PassData>("Luz volumétrica: compone", out var data, profilingSampler))
            {
                InitData(data, PassComposite, resourceData.cameraDepthTexture, lightV, distance);
                builder.UseTexture(resourceData.cameraDepthTexture, AccessFlags.Read);
                builder.UseTexture(lightV, AccessFlags.Read);
                builder.UseTexture(distance, AccessFlags.Read);
                // Blend One SrcAlpha conserva parte del color y todo el alfa de destino.
                builder.SetRenderAttachment(resourceData.activeColorTexture, 0, AccessFlags.ReadWrite);
                builder.SetRenderFunc(static (PassData d, RasterGraphContext context) => Draw(d, context));
            }
        }

        void InitData(PassData data, int pass, TextureHandle depth, TextureHandle light, TextureHandle distance)
        {
            // Todos los campos, en cada grabación: los PassData se reciclan entre fotogramas.
            data.material = material;
            data.pass = pass;
            data.parameters = parameters;
            data.depth = depth;
            data.shadows = TextureHandle.nullHandle;
            data.visibility = TextureHandle.nullHandle;
            data.light = light;
            data.distance = distance;
        }

        static void Draw(PassData data, RasterGraphContext context)
        {
            MaterialPropertyBlock block = Block;
            block.Clear();
            data.parameters.Apply(block);
            if (data.depth.IsValid()) block.SetTexture(CameraDepthId, (Texture)data.depth);
            if (data.shadows.IsValid()) block.SetTexture(ShadowmapId, (Texture)data.shadows);
            block.SetTexture(VisibilityTextureId, data.visibility.IsValid() ? (Texture)data.visibility : Texture2D.whiteTexture);
            if (data.light.IsValid()) block.SetTexture(LightTextureId, (Texture)data.light);
            if (data.distance.IsValid()) block.SetTexture(DistanceTextureId, (Texture)data.distance);
            // Todas las texturas que se leen y escriben aquí son intermedias (origen abajo a la izquierda): sin volteo.
            block.SetVector(BlitScaleBiasId, new Vector4(1f, 1f, 0f, 0f));
            context.cmd.DrawProcedural(Matrix4x4.identity, data.material, data.pass, MeshTopology.Triangles, 3, 1, block);
        }

        void FillParameters(UniversalCameraData cameraData, UniversalLightData lightData, UniversalShadowData shadowData,
            bool sunShadows, int fullWidth, int fullHeight, int halfWidth, int halfHeight)
        {
            VolumetricLight v = settings;
            Parameters p = parameters;

            // Inversa de vista-proyección de la GPU para una textura intermedia, con la multiplicación completa
            // (CameraDirector mezcla ortográfica y perspectiva y las multiplicaciones abreviadas no valen).
            Matrix4x4 projection = GL.GetGPUProjectionMatrix(cameraData.GetProjectionMatrix(), true);
            p.viewProj = projection * cameraData.GetViewMatrix();
            p.invViewProj = p.viewProj.inverse;
            p.size = new Vector4(fullWidth, fullHeight, halfWidth, halfHeight);

            float falloff = Mathf.Max(0.1f, v.heightFalloff.value);
            float baseHeight = v.baseHeight.value;
            p.layer = new Vector4(v.density.value, baseHeight, 1f / falloff, baseHeight + falloff * 4.5f);

            // Bruma baja: segunda capa, fina y sin pasos.
            float groundFalloff = Mathf.Max(0.05f, v.groundFogFalloff.value);
            float groundHeight = v.groundFogHeight.value;
            p.diffuseGroundFog = v.groundFogDiffuse.value ? 1f : 0f;
            p.groundFog = new Vector4(v.groundFogDensity.value, groundHeight, 1f / groundFalloff, groundHeight + groundFalloff * 4.5f);

            // Sol: la luz principal visible de la cámara (color lineal por intensidad) y la dirección hacia ella.
            Vector3 toSun = Vector3.up;
            Color sun = Color.black;
            if (lightData.mainLightIndex >= 0 && lightData.mainLightIndex < lightData.visibleLights.Length)
            {
                VisibleLight main = lightData.visibleLights[lightData.mainLightIndex];
                toSun = -(Vector3)main.localToWorldMatrix.GetColumn(2);
                sun = main.finalColor * v.sunTint.value.linear * v.sunStrength.value;
            }
            p.sun = new Vector4(sun.r, sun.g, sun.b, v.anisotropy.value);
            p.sunDir = new Vector4(toSun.x, toSun.y, toSun.z, sunShadows ? 1f : 0f);

            // Cielo: la sonda ambiente de la escena (la misma que ilumina las superficies), media en seis direcciones.
            RenderSettings.ambientProbe.Evaluate(AmbientDirections, AmbientSamples);
            Color ambient = Color.black;
            for (int i = 0; i < AmbientSamples.Length; i++) ambient += AmbientSamples[i];
            ambient = ambient / AmbientSamples.Length * v.ambientTint.value.linear * v.ambientStrength.value;
            p.sky = new Vector4(Mathf.Max(0f, ambient.r), Mathf.Max(0f, ambient.g), Mathf.Max(0f, ambient.b), v.ambientInShadow.value);

            // Ruido: tamaño, viento acumulado con el tiempo de juego; con movimiento reducido, quieto.
            float noiseSize = Mathf.Max(0.5f, v.noiseSize.value);
            if (noiseOffsetFrame != Time.frameCount)
            {
                noiseOffsetFrame = Time.frameCount;
                float dt = Application.isPlaying ? Mathf.Min(Time.deltaTime, 0.1f) : 0f;
                if (global::ElBosque.Vfx.Vfx.ReducedMotion) dt = 0f;
                Vector2 wind = v.wind.value;
                noiseOffset += new Vector3(-wind.x, -0.03f, -wind.y) * (dt / noiseSize);
                noiseOffset = new Vector3(Mathf.Repeat(noiseOffset.x, 1f), Mathf.Repeat(noiseOffset.y, 1f), Mathf.Repeat(noiseOffset.z, 1f));
            }
            p.noise = new Vector4(v.noiseStrength.value, 1f / noiseSize, shadowData.mainLightShadowCascadesCount, v.maxOpacity.value);
            p.noiseOffset = new Vector4(noiseOffset.x, noiseOffset.y, noiseOffset.z, v.intensity.value);
            p.noiseTexture = GetNoiseTexture();

            // Selecciona por el tamaño del halo. Una luz con mucho alcance directo puede quedar fuera de la toma.
            int count = 0;
            if (v.localLightStrength.value > 0f)
            {
                GeometryUtility.CalculateFrustumPlanes(cameraData.GetProjectionMatrix() * cameraData.GetViewMatrix(), lightFrustum);
                count = SelectLights(lightData, VolumetricLightSettings.MaxLights(quality), v.localLightRange.value);
            }
            int steps = VolumetricLightSettings.Steps(quality);
            p.steps = new Vector4(steps, 1f / steps, count, MaxDistance);
            float core = Mathf.Max(0.05f, v.localLightCore.value);
            p.halo = new Vector4(v.localLightStrength.value, v.localLightDensity.value, core * core, 0f);
        }

        int SelectLights(UniversalLightData lightData, int max, float maxRange)
        {
            Parameters p = parameters;
            int count = 0;
            NativeArray<VisibleLight> lights = lightData.visibleLights;
            for (int i = 0; i < lights.Length; i++)
            {
                if (i == lightData.mainLightIndex) continue;
                VisibleLight light = lights[i];
                bool spot = light.lightType == LightType.Spot;
                if (!spot && light.lightType != LightType.Point) continue;
                float range = maxRange > 0f ? Mathf.Min(light.range, maxRange) : light.range;
                if (range <= 0.01f) continue;
                Vector3 position = light.localToWorldMatrix.GetColumn(3);
                if (!GeometryUtility.TestPlanesAABB(lightFrustum, new Bounds(position, Vector3.one * (range * 2f)))) continue;
                Color c = light.finalColor * (spot ? 0.55f : 1f);
                float score = (c.r * 0.2126f + c.g * 0.7152f + c.b * 0.0722f) * range;
                if (score <= 0f) continue;
                // Inserción ordenada (de mayor a menor) en las listas fijas, sin reservar memoria.
                int at = count;
                while (at > 0 && lightScores[at - 1] < score) at--;
                if (at >= max) continue;
                int last = Mathf.Min(count, max - 1);
                for (int k = last; k > at; k--)
                {
                    lightScores[k] = lightScores[k - 1];
                    p.lightPositions[k] = p.lightPositions[k - 1];
                    p.lightColors[k] = p.lightColors[k - 1];
                    p.lightDirections[k] = p.lightDirections[k - 1];
                }
                lightScores[at] = score;
                p.lightPositions[at] = new Vector4(position.x, position.y, position.z, range);
                p.lightColors[at] = new Vector4(c.r, c.g, c.b, 0f);
                Vector3 direction = spot ? ((Vector3)light.localToWorldMatrix.GetColumn(2)).normalized : Vector3.zero;
                p.lightDirections[at] = new Vector4(direction.x, direction.y, direction.z, spot ? Mathf.Cos(.5f * light.spotAngle * Mathf.Deg2Rad) : -1f);
                if (count < max) count++;
            }
            return count;
        }

        /// <summary>
        /// Cubo de ruido de valor suave que se repite en las tres direcciones (dos octavas), creado una vez por
        /// código: no hay recurso que importar ni que olvidar en la compilación.
        /// </summary>
        static Texture3D GetNoiseTexture()
        {
            if (noiseTexture != null) return noiseTexture;
            var texture = new Texture3D(NoiseSize, NoiseSize, NoiseSize, GraphicsFormat.R8_UNorm, TextureCreationFlags.None)
            {
                name = "Ruido de la luz volumétrica",
                wrapMode = TextureWrapMode.Repeat,
                filterMode = FilterMode.Bilinear,
                hideFlags = HideFlags.HideAndDontSave,
            };
            var voxels = new byte[NoiseSize * NoiseSize * NoiseSize];
            for (int z = 0; z < NoiseSize; z++)
            for (int y = 0; y < NoiseSize; y++)
            for (int x = 0; x < NoiseSize; x++)
            {
                float n = ValueNoise(x, y, z, 4) * 0.65f + ValueNoise(x, y, z, 8) * 0.35f;
                voxels[x + NoiseSize * (y + NoiseSize * z)] = (byte)Mathf.Clamp(Mathf.RoundToInt(n * 255f), 0, 255);
            }
            texture.SetPixelData(voxels, 0);
            texture.Apply(false, true);
            noiseTexture = texture;
            return noiseTexture;
        }

        // Ruido de valor con «cells» celdas por lado del cubo, interpolación suave y periodo exacto del cubo.
        static float ValueNoise(int x, int y, int z, int cells)
        {
            float scale = (float)cells / NoiseSize;
            float fx = x * scale, fy = y * scale, fz = z * scale;
            int x0 = Mathf.FloorToInt(fx), y0 = Mathf.FloorToInt(fy), z0 = Mathf.FloorToInt(fz);
            float tx = Smooth(fx - x0), ty = Smooth(fy - y0), tz = Smooth(fz - z0);
            float Lattice(int i, int j, int k) => Hash((i % cells + cells) % cells, (j % cells + cells) % cells, (k % cells + cells) % cells, cells);
            float a = Mathf.Lerp(Lattice(x0, y0, z0), Lattice(x0 + 1, y0, z0), tx);
            float b = Mathf.Lerp(Lattice(x0, y0 + 1, z0), Lattice(x0 + 1, y0 + 1, z0), tx);
            float c = Mathf.Lerp(Lattice(x0, y0, z0 + 1), Lattice(x0 + 1, y0, z0 + 1), tx);
            float d = Mathf.Lerp(Lattice(x0, y0 + 1, z0 + 1), Lattice(x0 + 1, y0 + 1, z0 + 1), tx);
            return Mathf.Lerp(Mathf.Lerp(a, b, ty), Mathf.Lerp(c, d, ty), tz);
        }

        static float Smooth(float t) => t * t * (3f - 2f * t);

        static float Hash(int x, int y, int z, int salt)
        {
            unchecked
            {
                uint h = (uint)(x * 73856093) ^ (uint)(y * 19349663) ^ (uint)(z * 83492791) ^ (uint)(salt * 2654435761u);
                h ^= h >> 13;
                h *= 0x5bd1e995;
                h ^= h >> 15;
                return (h & 0xFFFFFF) / 16777215f;
            }
        }
    }
}
