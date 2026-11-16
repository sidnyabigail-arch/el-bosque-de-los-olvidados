using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Hojas de otoño en Valdara: cada árbol que se ve suelta hojas que caen despacio, giran en el aire y
    /// el viento del suroeste lleva hacia el noreste (el mismo que mueve las copas). Un sistema de partículas
    /// pequeño por árbol (aldea, lindes del bosque y primera fila del bosque de fondo) y uno grande en la
    /// copa de la biblioteca, todos con semilla fija y precalentados: la escena sale igual en cada
    /// construcción y empieza con hojas en el aire. Fuera de pantalla se pausan; si una copa se oculta
    /// porque tapa al gato (IsoOccluder), sus hojas se ocultan con ella. Bajo los árboles de la aldea y
    /// la biblioteca quedan hojas caídas en una sola malla, sin colisión.
    /// Textura suave de cuatro hojas en gris cálido (se tiñen con el color de cada partícula) y colores de
    /// otoño que casan con los verdes oliva de Art/Regions/conceptos-v1/01-valdara.png.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string LeafTexturePath = Root + "/Art/Textures/Pixel/Hojas.png";
        const string LeafMaterialPath = Root + "/Materials/Hojas que caen.mat";
        const string FallenLeafMaterialPath = Root + "/Materials/Hojas caídas.mat";
        const string FallenLeafMeshPath = Root + "/Art/Models/Valdara_Hojas_Suelo.asset";
        const int LeafTile = 64;
        const int LeafShapes = 4;
        /// <summary>Tope de partículas vivas de toda la escena (suma de los máximos de cada sistema).</summary>
        const int LeafBudget = 1500;
        /// <summary>Velocidad media de caída (m/s): fija la vida de cada hoja según la altura de su copa.</summary>
        const float LeafFallSpeed = 0.63f;
        /// <summary>Viento de Valdara: del suroeste al noreste, como el vaivén de las copas.</summary>
        static readonly Vector3 LeafWind = new Vector3(0.8f, 0f, 0.6f);

        // Hojas de nervio central (haya, sauce, abedul): inicio y fin del limbo, ancho, redondez y dientes,
        // en fracciones de la loseta. La cuarta forma es de arce y se dibuja en polares (LeafLobes).
        static readonly float[,] LeafBlades =
        {
            { 0.16f, 0.95f, 0.25f, 0.75f, 0.035f },
            { 0.12f, 0.97f, 0.13f, 0.65f, 0f },
            { 0.2f, 0.9f, 0.34f, 0.5f, 0.02f },
        };
        // Lóbulos del arce: ángulo desde arriba (rad) y largo relativo.
        static readonly Vector2[] LeafLobes = { new Vector2(0f, 1f), new Vector2(0.95f, 0.9f), new Vector2(-0.95f, 0.9f), new Vector2(1.85f, 0.62f), new Vector2(-1.85f, 0.62f) };

        struct LeafSource
        {
            public Transform Parent;
            public Vector3 Center;
            public float Radius, HalfHeight, Rate, Life;
            public int Cap;
            public bool Ground;
        }

        /// <summary>Llamar con la aldea, el bosque y el bosque de fondo ya construidos.</summary>
        static void BuildFallingLeaves(Transform world)
        {
            Texture2D texture = LeafTexture();
            Material falling = LeafMaterial(LeafMaterialPath, texture, transparent: true);
            Material fallen = LeafMaterial(FallenLeafMaterialPath, texture, transparent: false);
            Gradient colors = LeafColors();

            var sources = new List<LeafSource>();
            // Ritmo base (hojas por segundo) de un árbol de copa media; las copas grandes sueltan más.
            void AddTrees(string path, float rate, float maxOutside, bool ground)
            {
                Transform group = world.Find(path);
                if (group == null)
                {
                    Debug.LogWarning($"[El Bosque] Hojas: no se encontró «{path}»");
                    return;
                }
                foreach (Transform tree in group)
                {
                    if (tree.name != "Árbol") continue;
                    // Del bosque de fondo, solo la primera fila: la que asoma desde la zona de juego.
                    if (PlayAreaDistance(new Vector3(tree.position.x, 0f, tree.position.z)) > maxOutside && !InsidePlayArea(tree.position)) continue;
                    if (!LeafCrown(tree, "Arbol_", 0.78f, 0.8f, 0.22f, out Vector3 center, out float radius, out float halfHeight)) continue;
                    float area = Mathf.Clamp(radius * radius / (2.2f * 2.2f), 0.6f, 1.8f);
                    sources.Add(new LeafSource { Parent = tree, Center = center, Radius = radius, HalfHeight = halfHeight, Rate = rate * area, Ground = ground });
                }
            }
            AddTrees("Aldea/Árboles de la aldea", 0.8f, float.MaxValue, true);
            AddTrees("Bosque", 0.45f, float.MaxValue, false);
            AddTrees("Bosque de fondo", 0.25f, 8f, false);

            // La copa de la biblioteca (unos 16 m de ancho a 14 m de altura): una lluvia de hojas sobre el claro.
            Transform crown = world.Find("Aldea/Biblioteca de Lira/Copa");
            if (crown != null && LeafCrown(crown, "Biblioteca_Arbol_Copa", 0.5f, 0.8f, 0.3f, out Vector3 libraryCenter, out float libraryRadius, out float libraryHalf))
                sources.Add(new LeafSource { Parent = crown, Center = libraryCenter, Radius = libraryRadius, HalfHeight = libraryHalf, Rate = 6.5f, Ground = true });
            else
                Debug.LogWarning("[El Bosque] Hojas: no se encontró la copa de la biblioteca");

            // Vida según la altura de la copa (la hoja llega más o menos al suelo) y tope de partículas por
            // sistema. Si la suma pasa del presupuesto, todos los ritmos bajan en la misma proporción.
            int total = 0;
            for (int i = 0; i < sources.Count; i++)
            {
                LeafSource s = sources[i];
                s.Life = Mathf.Max(3f, s.Center.y / LeafFallSpeed);
                s.Cap = Mathf.CeilToInt(s.Rate * s.Life * 1.12f * 1.1f) + 1;
                total += s.Cap;
                sources[i] = s;
            }
            float scale = total > LeafBudget ? (float)LeafBudget / total : 1f;
            int cap = 0;
            float live = 0f;
            Mesh quad = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            int decor = LayerMask.NameToLayer("Decorado");
            for (int i = 0; i < sources.Count; i++)
            {
                LeafSource s = sources[i];
                s.Rate *= scale;
                s.Cap = Mathf.Max(2, Mathf.FloorToInt(s.Cap * scale));
                cap += s.Cap;
                live += s.Rate * s.Life;
                LeafEmitter(s, (uint)(4801 + i * 7919), quad, falling, colors, decor);
            }

            int ground = BuildFallenLeaves(world, sources.Where(s => s.Ground), fallen, colors, decor);
            Debug.Log($"[El Bosque] Hojas: {sources.Count} emisores, {cap} partículas como máximo (unas {Mathf.RoundToInt(live)} en el aire), {ground} hojas en el suelo");
        }

        /// <summary>
        /// Centro de la copa (en el espacio de <paramref name="owner"/>), radio horizontal y media altura, a
        /// partir de los límites de la malla del kit: así sigue al modelo aunque cambie.
        /// </summary>
        static bool LeafCrown(Transform owner, string piece, float heightFraction, float widthFraction, float halfFraction,
            out Vector3 center, out float radius, out float halfHeight)
        {
            center = default;
            radius = halfHeight = 0f;
            MeshFilter filter = owner.GetComponentsInChildren<MeshFilter>().FirstOrDefault(f => f.name.StartsWith(piece) && f.sharedMesh != null);
            if (filter == null) return false;
            Bounds b = filter.sharedMesh.bounds;
            float size = filter.transform.lossyScale.x / owner.lossyScale.x;
            center = owner.InverseTransformPoint(filter.transform.TransformPoint(new Vector3(b.center.x, b.min.y + b.size.y * heightFraction, b.center.z)));
            radius = Mathf.Max(b.extents.x, b.extents.z) * size * widthFraction;
            halfHeight = b.size.y * size * halfFraction;
            return radius > 0.1f;
        }

        /// <summary>
        /// Sistema de una copa: hojas que nacen en la capa exterior de la copa, caen a 0,5–0,8 m/s, derivan
        /// con el viento, revolotean (ruido) y dan vueltas en 3D; aparecen y se desvanecen encogiendo.
        /// Hojas planas (malla Quad) con instanciado en GPU; sin sombras ni sondas.
        /// </summary>
        static void LeafEmitter(LeafSource source, uint seed, Mesh quad, Material material, Gradient colors, int layer)
        {
            var go = new GameObject("Hojas que caen");
            go.transform.SetParent(source.Parent, false);
            go.transform.localPosition = source.Center;
            go.transform.rotation = Quaternion.identity;
            if (layer >= 0) go.layer = layer;
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            ps.useAutoRandomSeed = false;
            ps.randomSeed = seed;

            var main = ps.main;
            main.duration = Mathf.Ceil(source.Life * 1.12f);
            main.loop = true;
            main.prewarm = true;
            main.startDelay = 0f;
            main.startLifetime = new ParticleSystem.MinMaxCurve(source.Life * 0.85f, source.Life * 1.12f);
            main.startSpeed = 0f;
            main.startSize = new ParticleSystem.MinMaxCurve(0.15f, 0.24f);
            main.startRotation3D = true;
            main.startRotationX = new ParticleSystem.MinMaxCurve(0f, 2f * Mathf.PI);
            main.startRotationY = new ParticleSystem.MinMaxCurve(0f, 2f * Mathf.PI);
            main.startRotationZ = new ParticleSystem.MinMaxCurve(0f, 2f * Mathf.PI);
            var tint = new ParticleSystem.MinMaxGradient(colors) { mode = ParticleSystemGradientMode.RandomColor };
            main.startColor = tint;
            main.gravityModifier = 0f;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.scalingMode = ParticleSystemScalingMode.Local;
            main.maxParticles = source.Cap;
            main.playOnAwake = true;
            // Fuera de pantalla no se simula: cuesta lo mismo con 10 árboles que con 200.
            main.cullingMode = ParticleSystemCullingMode.Pause;

            var emission = ps.emission;
            emission.enabled = true;
            emission.rateOverTime = source.Rate;

            var shape = ps.shape;
            shape.enabled = true;
            shape.shapeType = ParticleSystemShapeType.Sphere;
            shape.radius = source.Radius;
            shape.radiusThickness = 0.5f;
            shape.scale = new Vector3(1f, Mathf.Clamp(source.HalfHeight / source.Radius, 0.2f, 1f), 1f);
            shape.randomDirectionAmount = 0f;

            // Caída lenta y deriva hacia el noreste; cada hoja con su velocidad.
            var velocity = ps.velocityOverLifetime;
            velocity.enabled = true;
            velocity.space = ParticleSystemSimulationSpace.World;
            velocity.x = new ParticleSystem.MinMaxCurve(LeafWind.x * 0.18f, LeafWind.x * 0.55f);
            velocity.y = new ParticleSystem.MinMaxCurve(-0.78f, -0.48f);
            velocity.z = new ParticleSystem.MinMaxCurve(LeafWind.z * 0.18f, LeafWind.z * 0.55f);

            // Revoloteo: vaivén lateral suave, menos en vertical.
            var noise = ps.noise;
            noise.enabled = true;
            noise.separateAxes = true;
            noise.strengthX = 0.55f;
            noise.strengthY = 0.3f;
            noise.strengthZ = 0.55f;
            noise.frequency = 0.4f;
            noise.scrollSpeed = 0.25f;
            noise.damping = true;
            noise.octaveCount = 1;
            noise.quality = ParticleSystemNoiseQuality.Medium;

            // Volteretas en 3D: la hoja enseña la cara, el canto y el envés, y la luz cambia al girar.
            var rotation = ps.rotationOverLifetime;
            rotation.enabled = true;
            rotation.separateAxes = true;
            rotation.x = new ParticleSystem.MinMaxCurve(-3.5f, 3.5f);
            rotation.y = new ParticleSystem.MinMaxCurve(-2f, 2f);
            rotation.z = new ParticleSystem.MinMaxCurve(-1.5f, 1.5f);

            var fade = new Gradient();
            fade.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.07f), new GradientAlphaKey(1f, 0.78f), new GradientAlphaKey(0f, 1f) });
            var color = ps.colorOverLifetime;
            color.enabled = true;
            color.color = new ParticleSystem.MinMaxGradient(fade);

            var size = ps.sizeOverLifetime;
            size.enabled = true;
            size.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(
                new Keyframe(0f, 0.6f), new Keyframe(0.08f, 1f), new Keyframe(0.8f, 1f), new Keyframe(1f, 0.5f)));

            // Una de las cuatro hojas de la textura, al azar, toda la vida.
            var sheet = ps.textureSheetAnimation;
            sheet.enabled = true;
            sheet.mode = ParticleSystemAnimationMode.Grid;
            sheet.numTilesX = 1;
            sheet.numTilesY = LeafShapes;
            sheet.animation = ParticleSystemAnimationType.SingleRow;
            sheet.rowMode = ParticleSystemAnimationRowMode.Random;
            sheet.frameOverTime = new ParticleSystem.MinMaxCurve(0f);
            sheet.cycleCount = 1;

            var renderer = go.GetComponent<ParticleSystemRenderer>();
            renderer.renderMode = ParticleSystemRenderMode.Mesh;
            renderer.mesh = quad;
            renderer.alignment = ParticleSystemRenderSpace.World;
            renderer.enableGPUInstancing = true;
            renderer.sharedMaterial = material;
            renderer.sortMode = ParticleSystemSortMode.None;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            renderer.lightProbeUsage = LightProbeUsage.Off;
            renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
        }

        /// <summary>
        /// Hojas caídas bajo las copas de la aldea y de la biblioteca, corridas hacia donde sopla el viento:
        /// una sola malla de cuadros planos (una llamada de dibujo), sin colisión. Fuera del agua.
        /// </summary>
        static int BuildFallenLeaves(Transform world, IEnumerable<LeafSource> sources, Material material, Gradient colors, int layer)
        {
            var random = new System.Random(41);
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            var vertices = new List<Vector3>();
            var normals = new List<Vector3>();
            var uvs = new List<Vector2>();
            var tints = new List<Color>();
            var triangles = new List<int>();
            foreach (LeafSource source in sources)
            {
                Vector3 center = source.Parent.TransformPoint(source.Center);
                float area = source.Radius * source.Radius / (2.2f * 2.2f);
                int count = Mathf.Clamp(Mathf.RoundToInt(12f * area), 8, 80);
                for (int i = 0; i < count; i++)
                {
                    float angle = Range(0f, 2f * Mathf.PI), distance = source.Radius * 1.05f * Mathf.Sqrt(Range(0f, 1f));
                    Vector3 p = new Vector3(center.x + Mathf.Cos(angle) * distance, 0f, center.z + Mathf.Sin(angle) * distance) + LeafWind * Range(0.2f, 1f);
                    float half = Range(0.075f, 0.12f), yaw = Range(0f, 360f);
                    int tile = random.Next(LeafShapes);
                    // Las caídas, algo más pardas y oscuras que las que vuelan.
                    Color tint = colors.Evaluate(Range(0.35f, 1f)) * Range(0.78f, 0.95f);
                    if (ChannelClearance(p) < 0.3f) continue;
                    // Un poco por encima de caminos y losas; capas distintas para que no parpadeen al solaparse.
                    p.y = GroundHeight(p) + 0.012f + (i % 5) * 0.002f;
                    Quaternion turn = Quaternion.Euler(0f, yaw, 0f);
                    int first = vertices.Count;
                    foreach (Vector2 corner in new[] { new Vector2(-1f, -1f), new Vector2(-1f, 1f), new Vector2(1f, 1f), new Vector2(1f, -1f) })
                    {
                        vertices.Add(p + turn * new Vector3(corner.x * half, 0f, corner.y * half));
                        normals.Add(Vector3.up);
                        uvs.Add(new Vector2((corner.x + 1f) / 2f, (tile + (corner.y + 1f) / 2f) / LeafShapes));
                        tints.Add(new Color(tint.r, tint.g, tint.b, 1f));
                    }
                    triangles.AddRange(new[] { first, first + 1, first + 2, first, first + 2, first + 3 });
                }
            }

            // Se reescribe la misma malla para que el GUID no cambie entre construcciones.
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(FallenLeafMeshPath);
            if (mesh == null)
            {
                mesh = new Mesh { name = "Valdara_Hojas_Suelo" };
                AssetDatabase.CreateAsset(mesh, FallenLeafMeshPath);
            }
            mesh.Clear();
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.SetUVs(0, uvs);
            mesh.SetColors(tints);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateBounds();
            EditorUtility.SetDirty(mesh);

            var go = new GameObject("Hojas caídas");
            go.transform.SetParent(world, false);
            if (layer >= 0) go.layer = layer;
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = true;
            renderer.lightProbeUsage = LightProbeUsage.Off;
            renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
            return vertices.Count / 4;
        }

        /// <summary>
        /// Otoño que casa con los verdes oliva del concepto: pocas hojas oliva, muchas doradas y ámbar, y
        /// algunas óxido. Cada hoja toma un color al azar de este degradado.
        /// </summary>
        static Gradient LeafColors()
        {
            var gradient = new Gradient();
            gradient.SetKeys(new[]
            {
                new GradientColorKey(new Color(0.52f, 0.54f, 0.22f), 0f),
                new GradientColorKey(new Color(0.7f, 0.66f, 0.22f), 0.14f),
                new GradientColorKey(new Color(0.96f, 0.78f, 0.24f), 0.28f),
                new GradientColorKey(new Color(0.95f, 0.7f, 0.2f), 0.48f),
                new GradientColorKey(new Color(0.93f, 0.55f, 0.15f), 0.64f),
                new GradientColorKey(new Color(0.76f, 0.34f, 0.13f), 0.82f),
                new GradientColorKey(new Color(0.6f, 0.25f, 0.11f), 1f),
            }, new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 1f) });
            return gradient;
        }

        // ---------- Material ----------

        /// <summary>
        /// Partículas de URP con luz simple (el sol, el ambiente y los faroles: de noche las hojas se apagan
        /// con la escena), a doble cara y sin brillos. Las que caen se mezclan con transparencia (bordes
        /// suaves); las del suelo recortan el alfa, escriben profundidad y reciben sombra.
        /// </summary>
        static Material LeafMaterial(string path, Texture2D texture, bool transparent)
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Particles/Simple Lit");
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != shader)
            {
                material.shader = shader;
            }
            material.SetTexture("_BaseMap", texture);
            material.SetColor("_BaseColor", Color.white);
            // Lo mismo que deja el inspector de URP (BaseShaderGUI y ParticleGUI) para estas opciones.
            material.SetFloat("_Surface", transparent ? 1f : 0f);
            material.SetFloat("_Blend", 0f);
            material.SetFloat("_Cull", 0f);
            material.SetFloat("_AlphaClip", transparent ? 0f : 1f);
            material.SetFloat("_Cutoff", 0.5f);
            material.SetFloat("_SrcBlend", (float)(transparent ? BlendMode.SrcAlpha : BlendMode.One));
            material.SetFloat("_DstBlend", (float)(transparent ? BlendMode.OneMinusSrcAlpha : BlendMode.Zero));
            material.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
            material.SetFloat("_DstBlendAlpha", (float)(transparent ? BlendMode.OneMinusSrcAlpha : BlendMode.Zero));
            material.SetFloat("_ZWrite", transparent ? 0f : 1f);
            material.SetFloat("_AlphaToMask", transparent ? 0f : 1f);
            material.SetFloat("_ReceiveShadows", transparent ? 0f : 1f);
            material.SetFloat("_SpecularHighlights", 0f);
            material.SetFloat("_ColorMode", 0f);
            material.SetFloat("_FlipbookBlending", 0f);
            material.SetFloat("_SoftParticlesEnabled", 0f);
            material.SetFloat("_CameraFadingEnabled", 0f);
            material.SetFloat("_DistortionEnabled", 0f);
            void Keyword(string keyword, bool on)
            {
                if (on) material.EnableKeyword(keyword);
                else material.DisableKeyword(keyword);
            }
            Keyword("_SURFACE_TYPE_TRANSPARENT", transparent);
            Keyword("_ALPHATEST_ON", !transparent);
            Keyword("_RECEIVE_SHADOWS_OFF", transparent);
            foreach (string keyword in new[] { "_ALPHAPREMULTIPLY_ON", "_ALPHAMODULATE_ON", "_SPECULAR_COLOR", "_SPECGLOSSMAP", "_GLOSSINESS_FROM_BASE_ALPHA",
                "_NORMALMAP", "_EMISSION", "_FLIPBOOKBLENDING_ON", "_SOFTPARTICLES_ON", "_FADING_ON", "_DISTORTION_ON",
                "_COLOROVERLAY_ON", "_COLORCOLOR_ON", "_COLORADDSUBDIFF_ON" })
                Keyword(keyword, false);
            material.SetOverrideTag("RenderType", transparent ? "Transparent" : "TransparentCutout");
            material.renderQueue = (int)(transparent ? RenderQueue.Transparent : RenderQueue.AlphaTest);
            material.enableInstancing = true;
            material.doubleSidedGI = true;
            EditorUtility.SetDirty(material);
            return material;
        }

        // ---------- Textura ----------

        /// <summary>
        /// Cuatro hojas de 64×64 en columna (haya, sauce, abedul y arce), con el tallo abajo: gris cálido
        /// casi blanco con la mitad izquierda más clara, nervios, manchas suaves y el borde tostado. Bordes
        /// suavizados (4×4 muestras por píxel), filtro bilineal y mipmaps.
        /// </summary>
        static Texture2D LeafTexture()
        {
            const int samples = 4;
            int width = LeafTile, height = LeafTile * LeafShapes;
            var pixels = new Color32[width * height];
            for (int kind = 0; kind < LeafShapes; kind++)
                for (int py = 0; py < LeafTile; py++)
                    for (int px = 0; px < LeafTile; px++)
                    {
                        int covered = 0;
                        Vector3 sum = Vector3.zero;
                        for (int sy = 0; sy < samples; sy++)
                            for (int sx = 0; sx < samples; sx++)
                            {
                                float x = (px + (sx + 0.5f) / samples) / LeafTile, y = (py + (sy + 0.5f) / samples) / LeafTile;
                                if (!LeafSample(kind, x, y, out Vector3 c)) continue;
                                covered++;
                                sum += c;
                            }
                        // Fuera de la hoja, el mismo tono: sin halo oscuro al filtrar.
                        Vector3 rgb = covered > 0 ? sum / covered : new Vector3(0.85f, 0.8f, 0.75f);
                        // La forma 0 arriba; las filas de la textura cuentan desde abajo.
                        int row = (LeafShapes - 1 - kind) * LeafTile + py;
                        pixels[row * width + px] = new Color32(LeafByte(rgb.x), LeafByte(rgb.y), LeafByte(rgb.z), LeafByte((float)covered / (samples * samples)));
                    }

            var texture = new Texture2D(width, height, TextureFormat.RGBA32, false);
            texture.SetPixels32(pixels);
            byte[] png = texture.EncodeToPNG();
            Object.DestroyImmediate(texture);
            Directory.CreateDirectory(Path.GetDirectoryName(LeafTexturePath));
            if (!File.Exists(LeafTexturePath) || !File.ReadAllBytes(LeafTexturePath).SequenceEqual(png))
            {
                File.WriteAllBytes(LeafTexturePath, png);
                AssetDatabase.ImportAsset(LeafTexturePath);
            }
            var importer = (TextureImporter)AssetImporter.GetAtPath(LeafTexturePath);
            if (importer.filterMode != FilterMode.Bilinear || !importer.mipmapEnabled || !importer.alphaIsTransparency
                || importer.wrapMode != TextureWrapMode.Clamp || importer.textureCompression != TextureImporterCompression.Uncompressed)
            {
                importer.textureType = TextureImporterType.Default;
                importer.sRGBTexture = true;
                importer.alphaSource = TextureImporterAlphaSource.FromInput;
                importer.alphaIsTransparency = true;
                importer.mipmapEnabled = true;
                importer.filterMode = FilterMode.Bilinear;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.textureCompression = TextureImporterCompression.Uncompressed;
                importer.npotScale = TextureImporterNPOTScale.None;
                importer.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(LeafTexturePath);
        }

        static byte LeafByte(float v) => (byte)Mathf.RoundToInt(Mathf.Clamp01(v) * 255f);

        /// <summary>Color de la hoja <paramref name="kind"/> en (x, y) de su loseta (0–1, y hacia arriba), o nada.</summary>
        static bool LeafSample(int kind, float x, float y, out Vector3 color)
        {
            color = Vector3.zero;
            float edge, side, vein;
            bool inside = kind == 3 ? MapleLeaf(x, y, out edge, out side, out vein) : BladeLeaf(kind, x, y, out edge, out side, out vein);
            if (!inside)
            {
                if (!LeafStem(kind, x, y)) return false;
                color = new Vector3(0.58f, 0.5f, 0.42f);
                return true;
            }
            // Luz desde la izquierda, manchas suaves y nervios algo más claros.
            float v = 0.9f - 0.12f * side + (LeafNoise(x * 7f + kind * 13f, y * 7f, 50 + kind) - 0.5f) * 0.12f + vein * 0.12f;
            // Borde tostado (más oscuro y hacia el pardo) y alguna mancha seca.
            float burn = Mathf.Max(0f, (edge - 0.72f) / 0.28f);
            burn = Mathf.Clamp01(Mathf.Max(burn, Mathf.Max(0f, LeafNoise(x * 4f + 3f, y * 4f + kind, 60) - 0.72f) * 2.2f * edge));
            color = new Vector3(Mathf.Min(1f, v * (1f - 0.2f * burn)), Mathf.Min(1f, v * (1f - 0.32f * burn)), Mathf.Min(1f, v * (1f - 0.42f * burn)));
            return true;
        }

        /// <summary>Hoja de nervio central vertical: borde (0 en el nervio, 1 en el contorno), lado (−1…1) y nervios.</summary>
        static bool BladeLeaf(int kind, float x, float y, out float edge, out float side, out float vein)
        {
            edge = side = vein = 0f;
            float y0 = LeafBlades[kind, 0], y1 = LeafBlades[kind, 1], width = LeafBlades[kind, 2], power = LeafBlades[kind, 3], teeth = LeafBlades[kind, 4];
            float s = (y - y0) / (y1 - y0);
            if (s <= 0f || s >= 1f) return false;
            float w = kind == 2
                ? width * Mathf.Pow(Mathf.Sin(Mathf.PI * Mathf.Min(1f, Mathf.Pow(s, 1.15f))), power)
                : width * Mathf.Pow(Mathf.Sin(Mathf.PI * s), power) * (1f - 0.3f * s * s);
            w *= 1f + teeth * Mathf.Sin(s * 46f);
            float dx = x - 0.5f;
            if (Mathf.Abs(dx) >= w) return false;
            edge = Mathf.Abs(dx) / w;
            side = dx / w;
            if (Mathf.Abs(dx) < 0.012f * (1.2f - s)) vein = 1f;
            else
            {
                // Nervios laterales que suben hacia el borde.
                float k = (s - Mathf.Abs(dx) * 1.1f / (y1 - y0)) * 7f;
                if (k - Mathf.Floor(k) < 0.09f && edge < 0.8f && s < 0.9f) vein = 0.55f;
            }
            return true;
        }

        /// <summary>Hoja de arce de cinco lóbulos en polares, con nervios hacia la punta de cada lóbulo.</summary>
        static bool MapleLeaf(float x, float y, out float edge, out float side, out float vein)
        {
            edge = side = vein = 0f;
            float dx = x - 0.5f, dy = y - 0.46f;
            float d = Mathf.Sqrt(dx * dx + dy * dy);
            float angle = Mathf.Atan2(dx, dy);
            float lobe = 0f, near = float.MaxValue;
            foreach (Vector2 l in LeafLobes)
            {
                float da = Mathf.Abs(Mathf.Repeat(angle - l.x + Mathf.PI, 2f * Mathf.PI) - Mathf.PI);
                near = Mathf.Min(near, da);
                lobe = Mathf.Max(lobe, l.y * Mathf.Pow(Mathf.Max(0f, 1f - da / 0.7f), 1.3f));
            }
            float r = 0.12f + 0.34f * lobe;
            if (d >= r) return false;
            edge = d / r;
            side = dx / r;
            vein = near * d < 0.008f ? 1f : 0f;
            return true;
        }

        static bool LeafStem(int kind, float x, float y)
        {
            float top = kind == 3 ? 0.46f : LeafBlades[kind, 0] + 0.04f;
            float bottom = kind == 3 ? 0.03f : LeafBlades[kind, 0] - 0.12f;
            if (y < bottom || y > top) return false;
            float t = (y - bottom) / (top - bottom);
            // Tallo que se afina hacia abajo y se curva un poco.
            return Mathf.Abs(x - 0.5f + 0.025f * (1f - t) * (1f - t)) < 0.011f + 0.008f * t;
        }

        static float LeafHash(int x, int y, int seed)
        {
            unchecked
            {
                uint h = (uint)(x * 374761393 + y * 668265263 + seed * 1442695041);
                h = (h ^ (h >> 13)) * 1274126177u;
                h ^= h >> 16;
                return (h & 0xFFFFFF) / 16777215f;
            }
        }

        /// <summary>Ruido de valor suavizado (manchas de la hoja).</summary>
        static float LeafNoise(float x, float y, int seed)
        {
            int ix = Mathf.FloorToInt(x), iy = Mathf.FloorToInt(y);
            float fx = x - ix, fy = y - iy;
            fx = fx * fx * (3f - 2f * fx);
            fy = fy * fy * (3f - 2f * fy);
            float a = LeafHash(ix, iy, seed), b = LeafHash(ix + 1, iy, seed);
            float c = LeafHash(ix, iy + 1, seed), d = LeafHash(ix + 1, iy + 1, seed);
            return Mathf.Lerp(Mathf.Lerp(a, b, fx), Mathf.Lerp(c, d, fx), fy);
        }
    }
}
