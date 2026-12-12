using System.Collections.Generic;
using ElBosque.Weather;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace ElBosque.Rendering
{
    /// <summary>Refleja únicamente las superficies de la región cargada, con sus mismas mallas y submallas.</summary>
    [DefaultExecutionOrder(510)]
    public sealed class ReflectionSurface : MonoBehaviour
    {
        public enum QualityLevel { Off, Low, Medium, High }
        public enum Technique { ScreenSpace, Planar, Automatic }
        public static QualityLevel Quality { get; set; } = QualityLevel.High;
        public static Technique Method { get; set; } = Technique.Automatic;
        [Range(0, 1)] public float intensity = 1f;

        static readonly int Settings = Shader.PropertyToID("_ElBosqueReflejos");
        static readonly int Character = Shader.PropertyToID("_CaracterAgua");
        static readonly int Planar = Shader.PropertyToID("_ElBosqueUsaEspejo");

        struct Surface
        {
            public MeshRenderer renderer;
            public Mesh mesh;
            public int submesh;
            public MaterialPropertyBlock properties;
        }
        struct Puddle
        {
            public Matrix4x4 matrix;
            public Matrix4x4 alCharco;
            public Bounds bounds;
            public MaterialPropertyBlock properties;
        }

        readonly List<Surface> water = new();
        readonly List<Surface> aguasVisibles = new();
        readonly List<Puddle> puddles = new();
        readonly Plane[] frustum = new Plane[6];
        Material overlay;
        Mesh puddleQuad;
        ReflectionLakePass lakePass;
        Camera view;
        float relojAgua;
        ReflectionPlane mirror;
        ClimaRegional lluvia;
        Mesh pavimento;
        Material barniz;
        MaterialPropertyBlock propiedadesSuelo;
        static readonly int Mojado = Shader.PropertyToID("_ElBosqueMojado");
        static readonly int Cubiertas = Shader.PropertyToID("_CubiertasPantano");
        static readonly int MapaCubiertas = Shader.PropertyToID("_MapaCubiertas");

        public static bool Supports(string name) => name is "Valdara" or "JardinUltimo" or "AldeaSumergida"
            or "CorazonBlanco" or "PantanoOlvido" or "Subbosque" or "CumbresEco";

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Reiniciar()
        {
            Quality = QualityLevel.High;
            Method = Technique.Automatic;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Listen()
        {
            SceneManager.sceneLoaded -= Enter;
            SceneManager.sceneLoaded += Enter;
            Shader.SetGlobalVector(Settings, Vector4.zero);
            Shader.SetGlobalFloat(Planar, 0);
        }

        static void Enter(Scene scene, LoadSceneMode mode)
        {
            if (!Supports(scene.name) || scene.path != $"Assets/_Project/Scenes/{scene.name}.unity") return;
            foreach (var root in scene.GetRootGameObjects())
                if (root.TryGetComponent(out ReflectionSurface _)) return;
            var go = new GameObject("Reflejos");
            SceneManager.MoveGameObjectToScene(go, scene);
            go.AddComponent<ReflectionSurface>();
        }

        static Vector2 Style(Material mat)
        {
            if (!mat || !mat.shader) return default;
            return mat.shader.name switch
            {
                "ElBosque/Agua" => new Vector2(.53f, .036f),
                "ElBosque/AguaClara" => new Vector2(.35f, .017f),
                "ElBosque/Estanque" when mat.GetFloat("_Fall") < .5f => new Vector2(.56f, .019f),
                "ElBosque/Pantano/AguaPintada" => new Vector2(.57f, .023f),
                "ElBosque/Subbosque/Agua de los manantiales" when mat.GetFloat("_Modo") < 1.5f || Mathf.Approximately(mat.GetFloat("_Modo"), 3) => new Vector2(.46f, .028f),
                "ElBosque/Cumbres/Río de deshielo" => new Vector2(.35f, .042f),
                _ => default
            };
        }

        void Start()
        {
            if (SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null)
            {
                enabled = false;
                return;
            }
            if (gameObject.scene.name == "AldeaSumergida")
            {
                lakePass = new ReflectionLakePass();
                RenderPipelineManager.beginCameraRendering += DrawLake;
            }
            // Recurso explícito para que el Player conserve el sombreador incluso en escenas antiguas.
            overlay = Resources.Load<Material>("ReflejoAgua");
            if (!overlay) { Debug.LogError("[Reflejos] Falta el material ReflejoAgua en Resources.", this); return; }
            var styles = new Dictionary<Vector2, MaterialPropertyBlock>();
            foreach (var root in gameObject.scene.GetRootGameObjects())
            foreach (var surface in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (!surface.TryGetComponent(out MeshFilter filter) || !filter.sharedMesh) continue;
                var materials = surface.sharedMaterials;
                for (int i = 0; i < materials.Length && i < filter.sharedMesh.subMeshCount; i++)
                {
                    Vector2 style = Style(materials[i]);
                    if (style.x == 0) continue;
                    if (!styles.TryGetValue(style, out var properties))
                    {
                        properties = Properties(style.x, style.y, false, false);
                        styles.Add(style, properties);
                    }
                    water.Add(new Surface { renderer = surface, mesh = filter.sharedMesh, submesh = i, properties = properties });
                }
            }
            aguasVisibles.Capacity = water.Count;
            MakePuddles(gameObject.scene.name);
            if (gameObject.scene.name == "PantanoOlvido")
            {
                foreach (var raiz in gameObject.scene.GetRootGameObjects())
                    if (raiz.TryGetComponent(out lluvia)) break;
                pavimento = Resources.Load<Mesh>("SueloMojablePantano");
                barniz = Resources.Load<Material>("SueloMojadoPantano");
                propiedadesSuelo = new MaterialPropertyBlock();
                propiedadesSuelo.SetVector(MapaCubiertas, ClimaRegional.RectanguloCarta(false));
            }
        }

        void OnEnable()
        {
            if (lakePass != null)
            {
                RenderPipelineManager.beginCameraRendering += DrawLake;
            }
        }

        void DrawLake(ScriptableRenderContext context, Camera camera)
        {
            // URP 17.5 prepara el renderer antes de beginCameraRendering y vacía la cola al FINAL de la cámara.
            Shader.SetGlobalFloat(ReflectionLakePass.UsesLakeBottom, 0);
            if (gameObject.scene != SceneManager.GetActiveScene() || camera != view || camera.cameraType != CameraType.Game ||
                GraphicsSettings.currentRenderPipeline is not UniversalRenderPipelineAsset rp || !rp.supportsCameraDepthTexture) return;
            if (camera.TryGetComponent(out UniversalAdditionalCameraData data))
                data.scriptableRenderer.EnqueuePass(lakePass);
        }

        static MaterialPropertyBlock Properties(float strength, float waves, bool isPuddle, bool rain)
        {
            var p = new MaterialPropertyBlock();
            p.SetVector(Character, new Vector4(strength, waves, isPuddle ? 1 : 0, rain ? 1 : 0));
            return p;
        }

        void MakePuddles(string region)
        {
            if (region != "Valdara" && region != "PantanoOlvido") return;
            puddleQuad = new Mesh { name = "Lámina de charco" };
            puddleQuad.vertices = new[]{new Vector3(-.5f,0,-.5f),new Vector3(-.5f,0,.5f),new Vector3(.5f,0,.5f),new Vector3(.5f,0,-.5f)};
            puddleQuad.uv = new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
            puddleQuad.triangles = new[]{0,1,2,0,2,3};
            puddleQuad.RecalculateNormals();
            bool rain = region == "PantanoOlvido";
            var film = Properties(rain ? .66f : .40f, .014f, true, rain);
            if (rain)
            {
                // Rellanos transitables y descubiertos del refugio, el meandro y el laboratorio.
                AddPuddle(-4.45f, 0f, -3.83f, .98f, .47f, 63f, film);
                AddPuddle(-8.91f, 0f, 12.19f, .95f, .46f, 72f, film);
                AddPuddle(5.74f, .777f, 10.42f, 1.10f, .63f, -82f, film);
            }
            else
            {
                AddPuddle(1.66f, 0, -.93f, .88f, .53f, 25, film);
                AddPuddle(-7.18f, 0, -27.35f, 1.1f, .53f, -33, film);
            }
        }

        void AddPuddle(float x, float y, float z, float width, float depth, float yaw, MaterialPropertyBlock p)
        {
            Vector3 pos = new Vector3(x, y, z);
            if (Physics.Raycast(pos + Vector3.up * .3f, Vector3.down, out var hit, .65f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)
                && hit.normal.y > .85f) pos.y = hit.point.y;
            pos.y += .024f;
            var matriz = Matrix4x4.TRS(pos, Quaternion.Euler(0, yaw, 0), new Vector3(width,1,depth));
            puddles.Add(new Puddle {
                matrix = matriz, alCharco = matriz.inverse,
                bounds = new Bounds(pos, new Vector3(width + depth,.08f,width + depth)), properties = p
            });
        }

        // La pisada toma la misma silueta irregular que dibuja «Reflejo y charco».
        public bool EsCharcoDeLluvia(Vector3 punto)
        {
            if (!lluvia) return false;
            foreach (var charco in puddles)
            {
                Vector3 local = charco.alCharco.MultiplyPoint3x4(punto);
                if (Mathf.Abs(local.y) > .12f) continue;
                Vector2 q = new Vector2(local.x * 2, local.z * 2);
                if (q.sqrMagnitude > 1.15f) continue;
                float orilla = q.magnitude + .09f * Mathf.Sin(4*q.x + 8*q.y) + .055f * Mathf.Cos(9*q.x - 3*q.y);
                if (orilla < .87f) return true;
            }
            return false;
        }

        // En una vista ortográfica, proyectar el centro y los semiejes de una caja da su
        // rectángulo envolvente exacto. La unión sobreestima la cobertura real, incluso en un meandro.
        static void IncluyeEnEncuadre(Bounds caja, Matrix4x4 aClip, ref Vector2 minimo, ref Vector2 maximo)
        {
            Vector3 centro = aClip.MultiplyPoint3x4(caja.center);
            Vector3 e = caja.extents;
            float dx = Mathf.Abs(aClip.m00) * e.x + Mathf.Abs(aClip.m01) * e.y + Mathf.Abs(aClip.m02) * e.z;
            float dy = Mathf.Abs(aClip.m10) * e.x + Mathf.Abs(aClip.m11) * e.y + Mathf.Abs(aClip.m12) * e.z;
            minimo.x = Mathf.Min(minimo.x, Mathf.Clamp01((centro.x - dx + 1f) * .5f));
            minimo.y = Mathf.Min(minimo.y, Mathf.Clamp01((centro.y - dy + 1f) * .5f));
            maximo.x = Mathf.Max(maximo.x, Mathf.Clamp01((centro.x + dx + 1f) * .5f));
            maximo.y = Mathf.Max(maximo.y, Mathf.Clamp01((centro.y + dy + 1f) * .5f));
        }

        bool PreparaEspejo(bool usarEspejo)
        {
            aguasVisibles.Clear();
            Vector2 minimo = Vector2.one, maximo = Vector2.zero;
            Matrix4x4 aClip = view.projectionMatrix * view.worldToCameraMatrix;
            bool periferica = usarEspejo && view.orthographic && aClip.m30 == 0f && aClip.m31 == 0f &&
                aClip.m32 == 0f && aClip.m33 == 1f;
            foreach (Surface superficie in water)
            {
                var r = superficie.renderer;
                if (!r || !r.enabled || r.forceRenderingOff || !r.gameObject.activeInHierarchy) continue;
                Bounds caja = r.bounds;
                if (!GeometryUtility.TestPlanesAABB(frustum, caja)) continue;
                aguasVisibles.Add(superficie);
                if (!periferica) continue;
                IncluyeEnEncuadre(caja, aClip, ref minimo, ref maximo);
                // Toda el agua debe caber en un solo borde exterior del 6 % y en un 2 % de pantalla.
                periferica = (minimo.x >= .94f || maximo.x <= .06f || minimo.y >= .94f || maximo.y <= .06f) &&
                    (maximo.x - minimo.x) * (maximo.y - minimo.y) <= .02f;
            }
            if (!usarEspejo || aguasVisibles.Count == 0) return false;
            mirror ??= new ReflectionPlane(transform);
            // El río principal y el de la llegada comparten cota en Valdara.
            float cota = gameObject.scene.name == "Valdara" ? -.385f : aguasVisibles[0].renderer.bounds.center.y;
            return mirror.Render(view, cota, periferica);
        }

        void LateUpdate()
        {
            if (gameObject.scene != SceneManager.GetActiveScene()) return;
            if (!view || !view.isActiveAndEnabled) view = Camera.main;
            bool active = overlay && view && Quality != QualityLevel.Off && intensity > 0 &&
                GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset rp && rp.supportsCameraOpaqueTexture;
            bool sceneColor = active && Quality >= QualityLevel.Medium;
            int steps = sceneColor ? (Quality == QualityLevel.High ? 17 : 10) : 0;
            if (!Vfx.Vfx.ReducedMotion) relojAgua += Time.deltaTime;
            Shader.SetGlobalVector(Settings, new Vector4(active ? intensity : 0,
                Vfx.Vfx.ReducedMotion ? 0 : 1, steps, relojAgua));
            Shader.SetGlobalFloat(Planar, 0);
            if (lluvia && lluvia.CartaDeAlturas && pavimento && barniz && view && Shader.GetGlobalFloat(Mojado) > .002f
                && GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset pipeline && pipeline.supportsCameraOpaqueTexture)
            {
                propiedadesSuelo.SetTexture(Cubiertas, lluvia.CartaDeAlturas);
                var suelo = new RenderParams(barniz) {
                    camera = view, worldBounds = pavimento.bounds, matProps = propiedadesSuelo,
                    shadowCastingMode = ShadowCastingMode.Off, receiveShadows = false,
                    lightProbeUsage = LightProbeUsage.Off, reflectionProbeUsage = ReflectionProbeUsage.Off,
                    motionVectorMode = MotionVectorGenerationMode.ForceNoMotion
                };
                Graphics.RenderMesh(suelo, pavimento, 0, Matrix4x4.identity);
            }
            if (!active) { ReleaseMirror(); return; }
            GeometryUtility.CalculateFrustumPlanes(view, frustum);
            var draw = new RenderParams(overlay) {
                camera = view, shadowCastingMode = ShadowCastingMode.Off, receiveShadows = false,
                lightProbeUsage = LightProbeUsage.Off, reflectionProbeUsage = ReflectionProbeUsage.Off,
                motionVectorMode = MotionVectorGenerationMode.ForceNoMotion
            };
            bool usarEspejo = Method == Technique.Planar ||
                (Method == Technique.Automatic && view.orthographic && Quality == QualityLevel.High);
            if (sceneColor)
            {
                if (PreparaEspejo(usarEspejo)) Shader.SetGlobalFloat(Planar, 1);
                foreach (Surface surface in aguasVisibles)
                {
                    var r = surface.renderer;
                    draw.layer = r.gameObject.layer;
                    draw.worldBounds = r.bounds;
                    draw.matProps = surface.properties;
                    Graphics.RenderMesh(draw, surface.mesh, surface.submesh, r.localToWorldMatrix);
                }
            }
            draw.layer = gameObject.layer;
            foreach (Puddle puddle in puddles)
            {
                if (!GeometryUtility.TestPlanesAABB(frustum, puddle.bounds)) continue;
                draw.worldBounds = puddle.bounds;
                draw.matProps = puddle.properties;
                Graphics.RenderMesh(draw, puddleQuad, 0, puddle.matrix);
            }
            if (!usarEspejo) ReleaseMirror();
        }

        void ReleaseMirror()
        {
            if (mirror == null) return;
            mirror.Dispose();
            mirror = null;
        }

        void OnDisable()
        {
            RenderPipelineManager.beginCameraRendering -= DrawLake;
            Shader.SetGlobalFloat(ReflectionLakePass.UsesLakeBottom, 0);
            Shader.SetGlobalVector(Settings, Vector4.zero);
            Shader.SetGlobalFloat(Planar, 0);
            ReleaseMirror();
        }

        void OnDestroy()
        {
            if (puddleQuad) Destroy(puddleQuad);
        }
    }
}
