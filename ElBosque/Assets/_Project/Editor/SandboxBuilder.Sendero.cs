using System.Collections.Generic;
using System.IO;
using System.Linq;
using ElBosque.Audio;
using ElBosque.Cameras;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Sendero de las piedras blancas (C01.01): el tramo de bosque cerrado por el que se llega a Valdara, al
    /// sur del río. El recorrido sale de la vista superior pintada y el aspecto, de la pintura del sendero
    /// (Art/Sendero/PLANO-SENDERO.md). Los árboles son los de la Aldea Sumergida y el Jardín con materiales
    /// más oscuros; las piezas propias vienen de Art/Sendero/fbx.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string SenderoModelFolder = Root + "/Art/Models/Sendero";
        const string SenderoMaterialFolder = Root + "/Materials/Sendero";
        const string SenderoMeshFolder = Root + "/Art/Models/Sendero";
        const float SenderoWidth = 2.4f;

        /// <summary>Centro del vano del arco de dos árboles: inicio del juego. Va antes que el recorrido, que lo usa.</summary>
        static readonly Vector3 SenderoArch = new Vector3(22f, 0f, -144f);

        /// <summary>Centro del sendero, del puente A (norte) al arco de la entrada (sur). Plano §2.</summary>
        static readonly Vector3[] SenderoRoute =
        {
            new Vector3(-5f, 0f, -32.4f), new Vector3(-4.5f, 0f, -33.7f), new Vector3(0.4f, 0f, -35.5f), new Vector3(3.4f, 0f, -39.4f),
            new Vector3(3.9f, 0f, -45.4f), new Vector3(2.4f, 0f, -49.8f), new Vector3(-1.5f, 0f, -52.3f), new Vector3(-3.5f, 0f, -56.7f),
            new Vector3(-3.5f, 0f, -62.7f), new Vector3(-1.8f, 0f, -66.1f), new Vector3(-2f, 0f, -70.6f), new Vector3(-0.5f, 0f, -75.5f),
            new Vector3(3.4f, 0f, -79f), new Vector3(9.4f, 0f, -78f), new Vector3(13.8f, 0f, -79f), new Vector3(16.8f, 0f, -84f),
            new Vector3(18f, 0f, -89.9f), new Vector3(19.8f, 0f, -96.3f),
            // Dos tramos más de bosque hacia el sur, hasta el arco por el que se entra.
            new Vector3(21.5f, 0f, -101f), new Vector3(20f, 0f, -107f), new Vector3(14f, 0f, -112f), new Vector3(7f, 0f, -114f),
            new Vector3(2f, 0f, -119f), new Vector3(3f, 0f, -126f), new Vector3(9f, 0f, -131f), new Vector3(16f, 0f, -133f),
            new Vector3(21f, 0f, -138f), SenderoArch, new Vector3(23f, 0f, -148f), new Vector3(26.5f, 0f, -154f),
        };

        // Ramales de tierra más estrechos: del sendero al mojón y el paso empedrado por el hueco del muro.
        static readonly Vector3[] SenderoToMilestone = { new Vector3(3.9f, 0f, -45.4f), new Vector3(6.6f, 0f, -47.2f), new Vector3(9.2f, 0f, -49.4f) };
        static readonly Vector3[] SenderoWallGap = { new Vector3(-1.9f, 0f, -65.8f), new Vector3(1.6f, 0f, -65.4f), new Vector3(4.6f, 0f, -62.2f) };
        static readonly Vector3 SenderoMilestone = new Vector3(10.8f, 0f, -48.3f);
        // Claro del mojón: elipse (centro, semiejes en x y z).
        static readonly Vector3 SenderoGlade = new Vector3(8.2f, 0f, -53.2f);
        static readonly Vector2 SenderoGladeRadii = new Vector2(5.4f, 8.2f);

        // Combate de la Corteza (C01.03) en el claro del mojón: la Corteza sale del mojón roto hacia el suroeste, de cara
        // a la cámara isométrica (giro 45°: el gato abajo, ella arriba en pantalla). El encuentro (9 × 9 m, girado 45°)
        // ocupa el claro sin pisar el sendero; se entra por el ramal, que pasa junto a la raíz de práctica.
        /// <summary>Centro del encuentro: 2 m delante de la Corteza, que queda a 1,25 m del mojón.</summary>
        static readonly Vector3 SenderoArena = new Vector3(8.5f, 0f, -50.6f);
        const float SenderoArenaYaw = 45f;
        const float SenderoArenaSize = 9f;
        /// <summary>
        /// Raíz inmóvil para practicar el golpe (C01.03: primero la raíz, después el ataque anunciado): junto al ramal, fuera
        /// del encuentro y dentro del claro isométrico (<see cref="SenderoIsoGlade"/>), porque el golpe solo existe en ISO.
        /// Antes, en (6, −45,4), quedaba en la tercera persona del sendero y el tutorial no se podía hacer (2026-11-26).
        /// </summary>
        static readonly Vector3 SenderoArenaRoot = new Vector3(7.1f, 0f, -44.9f);
        /// <summary>
        /// Hueco isométrico en la tercera persona del sendero: el claro del mojón, el ramal desde la raíz de práctica y el
        /// encuentro (rectángulo del mundo, x y z). Deja fuera el sendero (borde este en x ≈ 5,1 a esa altura) con el margen
        /// de salida de CameraZone (0,6 m): andar por el sendero no cambia de cámara.
        /// </summary>
        static readonly Rect SenderoIsoGlade = Rect.MinMaxRect(5.3f, -62f, 15f, -43f);
        /// <summary>Punto de control tras una derrota: en el sendero, a la entrada del ramal, mirando al claro.</summary>
        static readonly Vector3 SenderoArenaRetry = new Vector3(3.6f, 0f, -46.6f);
        /// <summary>Segunda tabla del puente, al pie del mojón, detrás de la Corteza.</summary>
        static readonly Vector3 SenderoPlank = new Vector3(11f, 0.03f, -50.3f);
        /// <summary>Hasta dónde se camina hacia el sur: el arco. Más allá el camino exterior solo se ve.</summary>
        const float SenderoSouthEnd = -145.2f;
        static readonly Rect SenderoZone = Rect.MinMaxRect(-44f, -178f, 54f, -32.6f);

        // Hitos que ninguna copa debe tapar desde la cámara del juego: muros, mojón y puesto de Mora.
        static readonly Vector3[] SenderoSights =
        {
            new Vector3(0.5f, 0f, -62.6f), new Vector3(0.7f, 0f, -68.9f), new Vector3(-4.9f, 0f, -67.4f), new Vector3(10.8f, 0f, -48.3f), new Vector3(-1f, 0f, -33.8f),
        };

        static List<Vector3> senderoSpine;
        /// <summary>Troncos de los árboles modelados: los recortes solo van detrás de ellos.</summary>
        static readonly List<Vector3> senderoTrunks = new List<Vector3>();

        /// <summary>El sendero suavizado (Catmull-Rom), un punto cada ~0,5 m.</summary>
        static List<Vector3> SenderoSpine()
        {
            if (senderoSpine != null) return senderoSpine;
            return senderoSpine = Smooth(SenderoRoute, 0.5f);
        }

        static List<Vector3> Smooth(Vector3[] points, float step)
        {
            var result = new List<Vector3>();
            for (int i = 0; i < points.Length - 1; i++)
            {
                Vector3 a = points[Mathf.Max(i - 1, 0)], b = points[i], c = points[i + 1], d = points[Mathf.Min(i + 2, points.Length - 1)];
                int n = Mathf.Max(1, Mathf.CeilToInt(Vector3.Distance(b, c) / step));
                for (int k = 0; k < n; k++)
                {
                    float t = k / (float)n;
                    result.Add(0.5f * (2f * b + (c - a) * t + (2f * a - 5f * b + 4f * c - d) * t * t + (3f * b - a - 3f * c + d) * t * t * t));
                }
            }
            result.Add(points[points.Length - 1]);
            return result;
        }

        static float PolylineDistance(IList<Vector3> line, float x, float z)
        {
            float best = float.MaxValue;
            for (int i = 1; i < line.Count; i++)
            {
                Vector3 a = line[i - 1], d = line[i] - a;
                float t = Mathf.Clamp01(((x - a.x) * d.x + (z - a.z) * d.z) / Mathf.Max(d.x * d.x + d.z * d.z, 1e-5f));
                float dx = x - (a.x + d.x * t), dz = z - (a.z + d.z * t);
                best = Mathf.Min(best, dx * dx + dz * dz);
            }
            return Mathf.Sqrt(best);
        }

        static bool InSenderoZone(Vector3 p) => SenderoZone.Contains(new Vector2(p.x, p.z));

        // Claros apartados del sendero, con algo que encontrar en cada uno (centro y radio).
        static readonly (Vector3 center, float radius)[] SenderoSideGlades =
        {
            (new Vector3(-10.2f, 0f, -72.4f), 4.4f), (new Vector3(15.6f, 0f, -71.6f), 4.8f), (new Vector3(7.4f, 0f, -37.4f), 3.6f), (new Vector3(11.4f, 0f, -89.6f), 3.8f),
            (new Vector3(-4.6f, 0f, -122.4f), 4.2f), (new Vector3(15.4f, 0f, -124.6f), 4.4f),
        };

        /// <summary>
        /// Distancia a lo pisable (≤ 0 dentro). Se puede salir de la tierra y andar entre los troncos: una franja de
        /// 2,5 a 5 m a cada lado, de borde irregular, más los claros apartados.
        /// </summary>
        static float SenderoClearance(float x, float z)
        {
            float roam = 2.5f + 2.5f * Mathf.PerlinNoise(x * 0.11f + 31f, z * 0.11f + 17f);
            float d = SenderoDirt(x, z) - roam;
            foreach (var (center, radius) in SenderoSideGlades)
                d = Mathf.Min(d, Mathf.Sqrt((x - center.x) * (x - center.x) + (z - center.z) * (z - center.z)) - radius);
            return d;
        }

        /// <summary>Distancia a la tierra del sendero (≤ 0 dentro): la cinta, los ramales y el claro del mojón.</summary>
        static float SenderoDirt(float x, float z)
        {
            float d = PolylineDistance(SenderoSpine(), x, z) - (SenderoWidth / 2f + 0.25f);
            d = Mathf.Min(d, PolylineDistance(SenderoToMilestone, x, z) - 1.1f);
            d = Mathf.Min(d, PolylineDistance(SenderoWallGap, x, z) - 0.9f);
            float gx = (x - SenderoGlade.x) / SenderoGladeRadii.x, gz = (z - SenderoGlade.z) / SenderoGladeRadii.y;
            d = Mathf.Min(d, (Mathf.Sqrt(gx * gx + gz * gz) - 1f) * Mathf.Min(SenderoGladeRadii.x, SenderoGladeRadii.y));
            return d;
        }

        static bool SenderoWalkable(float x, float z) => z > SenderoSouthEnd && SenderoClearance(x, z) <= 0f;

        // ---------- Materiales y piezas ----------

        static readonly Color SenderoShade = new Color(0.44f, 0.54f, 0.6f);

        static JardinMaterial NLeaf(string name, float r, float g, float b) => new JardinMaterial
        {
            Name = "Sendero " + name, Color = new Color(r / 255f, g / 255f, b / 255f), TwoSided = true, Wind = JardinWind.Tree,
            ShadeThreshold = 0.25f, LightWrap = 0.35f,
        };

        static JardinMaterial NPlant(string name, float r, float g, float b) => new JardinMaterial
        {
            Name = "Sendero " + name, Color = new Color(r / 255f, g / 255f, b / 255f), TwoSided = true, Wind = JardinWind.Plant,
            ShadeThreshold = 0.25f, LightWrap = 0.35f,
        };

        static JardinMaterial NSolid(string name, float r, float g, float b, string tile = null, float meters = 2f, bool world = false) => new JardinMaterial
        {
            Name = "Sendero " + name, Color = new Color(r / 255f, g / 255f, b / 255f), Tile = tile, Meters = meters, ObjectSpace = !world, Shuffle = world,
        };

        // Clave de Blender → material del juego. Colores medidos en la pintura del sendero (cara a la luz).
        static readonly Dictionary<string, JardinMaterial> SenderoMaterials = new Dictionary<string, JardinMaterial>
        {
            ["SenderoSuelo"] = new JardinMaterial { Name = "Sendero suelo de hierba", Color = new Color(0.26f, 0.3f, 0.15f), Tile = "Hierba", Meters = 5f, ObjectSpace = false, Shuffle = true, Patches = true },
            ["SenderoTierra"] = NSolid("tierra", 150, 118, 84, "Tierra sendero", 4f, world: true),
            ["SenderoTierraBorde"] = NSolid("tierra del borde", 104, 90, 58, "Tierra sendero", 4f, world: true),
            ["SenderoRoca"] = NSolid("roca", 104, 98, 104, "Roca", 2f),
            // Kit de plantas (Art/scripts/sendero_plantas.py) y árboles reutilizados.
            ["SenderoCorteza"] = NSolid("corteza", 110, 80, 56, "Corteza", 2.4f),
            ["SenderoMusgo"] = new JardinMaterial { Name = "Sendero musgo", Color = new Color(98 / 255f, 108 / 255f, 50 / 255f), TwoSided = true, ShadeThreshold = 0.25f, LightWrap = 0.35f },
            ["SenderoHojaClara"] = NLeaf("hoja clara", 112, 122, 60),
            ["SenderoHojaMedia"] = NLeaf("hoja media", 62, 86, 58),
            ["SenderoHojaOscura"] = NLeaf("hoja oscura", 36, 62, 58),
            ["SenderoFollajeSombra"] = NSolid("follaje en sombra", 22, 40, 40),
            ["SenderoHelecho"] = NPlant("helecho", 128, 134, 68),
            ["SenderoHelechoOscuro"] = NPlant("helecho oscuro", 66, 88, 58),
            ["SenderoLupino"] = NPlant("lupino", 128, 98, 156),
            ["SenderoLupinoClaro"] = NPlant("lupino claro", 186, 146, 214),
            ["SenderoLupinoOscuro"] = NPlant("lupino oscuro", 82, 64, 112),
            ["SenderoTallo"] = NPlant("tallo", 90, 102, 60),
            ["SenderoMata"] = NPlant("mata", 62, 78, 52),
            ["SenderoSeta"] = NSolid("seta", 156, 106, 76),
            ["SenderoSetaClara"] = NSolid("seta clara", 206, 160, 118),
            ["SenderoSetaPie"] = NSolid("pie de seta", 196, 174, 146),
            ["SenderoHierba"] = NPlant("hierba", 100, 102, 60),
            ["SenderoHierbaClara"] = NPlant("hierba clara", 168, 150, 60),
            ["SenderoFlorBlanca"] = NPlant("florecilla", 214, 202, 192),
            // Kit de fauna (Art/scripts/sendero_fauna.py).
            ["FaunaPlumaParda"] = NSolid("fauna PlumaParda", 128, 96, 62),
            ["FaunaAlaParda"] = NSolid("fauna AlaParda", 92, 68, 46),
            ["FaunaPechoNaranja"] = NSolid("fauna PechoNaranja", 226, 112, 44),
            ["FaunaVientreClaro"] = NSolid("fauna VientreClaro", 236, 226, 206),
            ["FaunaPlumaNegra"] = NSolid("fauna PlumaNegra", 34, 34, 40),
            ["FaunaPlumaAzul"] = NSolid("fauna PlumaAzul", 104, 136, 168),
            ["FaunaPlumaPizarra"] = NSolid("fauna PlumaPizarra", 66, 78, 96),
            ["FaunaVientreAmarillo"] = NSolid("fauna VientreAmarillo", 236, 198, 58),
            ["FaunaPico"] = NSolid("fauna Pico", 44, 38, 36),
            ["FaunaPata"] = NSolid("fauna Pata", 132, 108, 98),
            ["FaunaOjo"] = NSolid("fauna Ojo", 14, 12, 14),
            ["FaunaConcha"] = NSolid("fauna Concha", 138, 88, 52),
            ["FaunaConchaBanda"] = NSolid("fauna ConchaBanda", 226, 196, 140),
            ["FaunaCaracol"] = NSolid("fauna Caracol", 150, 132, 112),
            ["FaunaElitro"] = NSolid("fauna Elitro", 34, 86, 52),
            ["FaunaEscarabajo"] = NSolid("fauna Escarabajo", 30, 28, 26),
            ["FaunaLibelula"] = NSolid("fauna Libelula", 44, 150, 176),
            ["FaunaLibelulaVerde"] = NSolid("fauna LibelulaVerde", 120, 172, 84),
            ["FaunaLibelulaOscura"] = NSolid("fauna LibelulaOscura", 26, 36, 46),
            ["FaunaOjoLibelula"] = NSolid("fauna OjoLibelula", 40, 92, 120),
            ["FaunaPezDorso"] = NSolid("fauna PezDorso", 98, 104, 58),
            ["FaunaPezPlata"] = NSolid("fauna PezPlata", 196, 202, 198),
            ["FaunaPezRosa"] = NSolid("fauna PezRosa", 214, 142, 132),
            ["FaunaAlaLibelula"] = new JardinMaterial { Name = "Sendero fauna AlaLibelula", Color = new Color(214 / 255f, 232 / 255f, 240 / 255f), TwoSided = true },
            ["FaunaAleta"] = new JardinMaterial { Name = "Sendero fauna Aleta", Color = new Color(156 / 255f, 146 / 255f, 112 / 255f), TwoSided = true },
            // Kit de piedra (Art/scripts/sendero_piedra.py).
            ["LosaSendero"] = NSolid("losa blanca", 214, 198, 186, "Piedra clara", 1.2f),
            ["PiedraMuroSendero"] = NSolid("sillar del muro", 150, 136, 128, "Sillar", 1.6f),
            ["PiedraMuroSenderoClara"] = NSolid("sillar claro del muro", 184, 168, 154, "Sillar claro", 1.6f),
            ["JuntaSendero"] = NSolid("junta", 44, 40, 36),
            ["MusgoSendero"] = new JardinMaterial { Name = "Sendero musgo de piedra", Color = new Color(124 / 255f, 128 / 255f, 54 / 255f), TwoSided = true, ShadeThreshold = 0.25f, LightWrap = 0.35f },
            ["HiedraSendero"] = NLeaf("hiedra", 112, 124, 38),
            ["HiedraSenderoClara"] = NLeaf("hiedra clara", 176, 172, 62),
            ["PiedraMojon"] = NSolid("piedra del mojón", 160, 128, 108, "Piedra", 1.4f),
            ["PenaSendero"] = NSolid("peña", 128, 112, 120, "Roca", 1.6f),
            ["Pergamino"] = new JardinMaterial { Name = "Sendero pergamino", Color = new Color(224 / 255f, 172 / 255f, 120 / 255f), TwoSided = true },
            ["TintaMapa"] = new JardinMaterial { Name = "Sendero tinta del mapa", Color = new Color(118 / 255f, 72 / 255f, 46 / 255f), TwoSided = true },
            ["CintaRoja"] = new JardinMaterial { Name = "Sendero cinta roja", Color = new Color(178 / 255f, 66 / 255f, 42 / 255f), TwoSided = true },
            ["MaderaSendero"] = NSolid("madera de la banqueta", 192, 122, 84, "Madera vieja", 1.2f),
            ["RaizMojon"] = NSolid("raíz", 150, 96, 70, "Corteza", 1.6f),
        };

        // Piezas de otras regiones con los colores de este bosque: clave original → clave del sendero.
        static readonly Dictionary<string, string> SenderoReused = new Dictionary<string, string>
        {
            ["CortezaAldea"] = "SenderoCorteza", ["CortezaOtono"] = "SenderoCorteza", ["CortezaPino"] = "SenderoCorteza",
            ["HojaVerdeAldea"] = "SenderoHojaMedia", ["HojaVerdeOscuraAldea"] = "SenderoHojaOscura", ["HojaVerdeClaraAldea"] = "SenderoHojaClara",
            ["HojaNaranja"] = "SenderoHojaMedia", ["HojaRoja"] = "SenderoHojaOscura", ["HojaAmarilla"] = "SenderoHojaClara",
            ["HojaOliva"] = "SenderoHojaOscura", ["HojaDorada"] = "SenderoHojaClara",
            ["FollajeRojoSombra"] = "SenderoFollajeSombra", ["FollajeNaranjaSombra"] = "SenderoFollajeSombra", ["FollajeVerdeSombra"] = "SenderoFollajeSombra",
            ["FollajeDoradoSombra"] = "SenderoFollajeSombra",
            ["MusgoAldea"] = "SenderoMusgo", ["Musgo"] = "SenderoMusgo", ["Roca"] = "SenderoRoca", ["RiscoAldea"] = "SenderoRoca", ["PiedraAldea"] = "SenderoRoca",
        };

        static Dictionary<string, (Mesh mesh, Material[] materials)> senderoPieces;
        static readonly Dictionary<string, Material> senderoMaterialCache = new Dictionary<string, Material>();
        static readonly HashSet<string> senderoMissing = new HashSet<string>();

        static void LoadSenderoPieces()
        {
            senderoPieces = new Dictionary<string, (Mesh, Material[])>();
            senderoMaterialCache.Clear();
            senderoMissing.Clear();
            foreach (string folder in new[] { SenderoModelFolder, SumergidaModelFolder, JardinModelFolder })
            {
                if (!AssetDatabase.IsValidFolder(folder)) continue;
                foreach (string guid in AssetDatabase.FindAssets("t:Model", new[] { folder }))
                {
                    var model = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
                    if (model == null) continue;
                    foreach (MeshFilter filter in model.GetComponentsInChildren<MeshFilter>(true))
                        if (filter.sharedMesh != null && !senderoPieces.ContainsKey(filter.name))
                            senderoPieces[filter.name] = (filter.sharedMesh, filter.GetComponent<MeshRenderer>().sharedMaterials);
                }
            }
        }

        static Bounds SenderoBounds(string piece) =>
            senderoPieces.TryGetValue(piece, out var found) ? found.mesh.bounds : new Bounds(Vector3.up * 0.5f, Vector3.one);

        /// <summary>Copia una pieza (solo dibujo). Si aún no está en ningún FBX deja un objeto vacío y lo apunta.</summary>
        static GameObject NKit(string piece, Transform parent, Vector3 position, float yaw = 0f, float scale = 1f, bool shadows = true)
        {
            if (senderoPieces == null) LoadSenderoPieces();
            var go = new GameObject(piece);
            go.transform.SetParent(parent, false);
            go.transform.SetLocalPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));
            go.transform.localScale = Vector3.one * scale;
            if (!senderoPieces.TryGetValue(piece, out var found))
            {
                senderoMissing.Add(piece);
                return go;
            }
            go.AddComponent<MeshFilter>().sharedMesh = found.mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = found.materials.Select(m => NMat(m != null ? m.name : "SenderoRoca")).ToArray();
            if (!shadows) renderer.shadowCastingMode = ShadowCastingMode.Off;
            return go;
        }

        static Texture2D SenderoTexture(string file)
        {
            foreach (string folder in new[] { Root + "/Art/Textures/Sendero", SumergidaTextureFolder, Root + "/Art/Textures/Jardin" })
            {
                string path = $"{folder}/{file}.png";
                if (File.Exists(path)) return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            }
            return null;
        }

        static Color TextureMean(Texture2D texture)
        {
            string path = AssetDatabase.GetAssetPath(texture);
            var image = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            Color mean = Color.gray;
            if (image.LoadImage(File.ReadAllBytes(path)))
            {
                Color32[] pixels = image.GetPixels32();
                double r = 0, g = 0, b = 0;
                int step = Mathf.Max(1, pixels.Length / 16384), count = 0;
                for (int i = 0; i < pixels.Length; i += step, count++)
                {
                    Color c = ((Color)pixels[i]).linear;
                    r += c.r; g += c.g; b += c.b;
                }
                mean = new Color((float)(r / count), (float)(g / count), (float)(b / count));
            }
            Object.DestroyImmediate(image);
            return mean;
        }

        /// <summary>Material del juego para una clave de Blender, con los colores de este bosque.</summary>
        static Material NMat(string key)
        {
            if (SenderoReused.TryGetValue(key, out string mapped)) key = mapped;
            if (senderoMaterialCache.TryGetValue(key, out Material cached) && cached != null) return cached;
            if (!SenderoMaterials.TryGetValue(key, out JardinMaterial spec))
            {
                // Clave de una pieza reutilizada que aquí no cambia de color: su material de origen.
                if (SumergidaMaterials.ContainsKey(key) || JardinMaterials.ContainsKey(key)) return senderoMaterialCache[key] = SMat(key);
                Debug.LogWarning($"[El Bosque] Sendero: material de Blender sin traducir: «{key}»");
                spec = NSolid(key, 255, 0, 255);
            }
            if (!AssetDatabase.IsValidFolder(SenderoMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Sendero");
            string path = $"{SenderoMaterialFolder}/{spec.Name}.mat";
            Shader shader = Shader.Find("ElBosque/Dibujo");
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != shader) material.shader = shader;

            Texture2D tile = spec.Tile != null ? SenderoTexture(spec.Tile) : null;
            material.SetTexture("_BaseMap", tile);
            Color tint = Color.white;
            if (tile != null)
            {
                // La textura pone el dibujo; el tinte lleva su color medio al medido en la pintura.
                Color mean = TextureMean(tile), target = spec.Color.linear;
                tint = new Color(Mathf.Clamp(target.r / Mathf.Max(mean.r, 0.02f), 0.05f, 3f), Mathf.Clamp(target.g / Mathf.Max(mean.g, 0.02f), 0.05f, 3f),
                    Mathf.Clamp(target.b / Mathf.Max(mean.b, 0.02f), 0.05f, 3f));
            }
            material.SetColor("_BaseColor", tile != null ? tint.gamma : spec.Color);
            material.SetFloat("_MapScale", 1f / spec.Meters);
            material.SetFloat("_MapObjectSpace", spec.ObjectSpace ? 1f : 0f);
            material.SetFloat("_TileShuffle", spec.Shuffle && tile != null ? 1f : 0f);
            material.SetColor("_ShadeColor", spec.Shade ?? SenderoShade);
            material.SetFloat("_HighlightBoost", 0.1f);
            material.SetFloat("_ShadeThreshold", spec.ShadeThreshold);
            material.SetFloat("_LightWrap", spec.LightWrap);
            material.SetFloat("_PatchStrength", spec.Patches ? 0.9f : 0f);
            material.SetColor("_PatchDark", new Color(0.62f, 0.78f, 0.74f));
            material.SetColor("_PatchLight", new Color(1.22f, 1.14f, 0.8f));
            material.SetColor("_EmissionColor", Color.black);
            material.SetFloat("_Cull", spec.TwoSided ? (float)CullMode.Off : (float)CullMode.Back);
            bool tree = spec.Wind == JardinWind.Tree, plant = spec.Wind == JardinWind.Plant;
            material.SetFloat("_WindStrength", tree ? 0.05f : plant ? 0.03f : 0f);
            material.SetFloat("_WindStart", tree ? 1f : 0f);
            material.SetFloat("_WindHeight", tree ? 4.5f : 0.7f);
            material.SetFloat("_WindCeiling", 1000f);
            material.SetFloat("_WindRadius", 1000f);
            EditorUtility.SetDirty(material);
            return senderoMaterialCache[key] = material;
        }

        // ---------- Construcción ----------

        static void BuildSendero(Transform world)
        {
            senderoSpine = null;
            senderoTrunks.Clear();
            LoadSenderoPieces();
            Transform root = Group("Sendero", world);
            BuildSenderoPath(root);
            MarcarCurvasDeLlegada(root);
            BuildSenderoLandmarks(root);
            BuildSenderoForest(root);
            BuildSenderoImpostors(root);
            // Los recortes son fotos tomadas con la luz de la tarde: este componente los tiñe cuando la luz cambia
            // (noche, amanecer). La referencia es la luz de ahora mismo, que es con la que se acaban de fotografiar.
            Light sunLight = Object.FindObjectsByType<Light>(FindObjectsInactive.Exclude, FindObjectsSortMode.None).FirstOrDefault(l => l.type == LightType.Directional);
            var follower = root.gameObject.AddComponent<ElBosque.Cameras.BakedLightFollower>();
            Renderer[] baked = root.GetComponentsInChildren<MeshRenderer>(true)
                .Where(r => r.sharedMaterial != null && r.sharedMaterial.name.StartsWith("Sendero recorte")).ToArray<Renderer>();
            SetRef(follower, "sun", sunLight);
            Set(follower, "renderers", prop => { prop.arraySize = baked.Length; for (int i = 0; i < baked.Length; i++) prop.GetArrayElementAtIndex(i).objectReferenceValue = baked[i]; });
            Set(follower, "tint", prop => prop.colorValue = new Color(0.74f, 0.82f, 0.82f, 1f));
            Vector3 dayLight = ElBosque.Cameras.BakedLightFollower.Measure(sunLight);
            Set(follower, "reference", prop => prop.vector3Value = dayLight);
            Debug.Log($"[El Bosque] Sendero: {baked.Length} mallas de recorte siguen la luz (referencia {dayLight})");
            int decor = LayerMask.NameToLayer(Rendimiento.DecorLayer);
            if (decor >= 0)
                foreach (string group in new[] { "Sotobosque", "Hierba" })
                    foreach (Transform piece in root.Find(group)) piece.gameObject.layer = decor;
            BuildSenderoBlockers(root);
            BuildSenderoCamera(root);
            BuildSenderoLife(root);
            // Capítulo 1 (SandboxBuilder.Capitulo1.cs): el camino de fuera que desaparece, la marca de tiza y el muro.
            BuildSenderoLostRoad(root);
            BuildSenderoWallStep(root);
            BuildSenderoAmbience(root);
            if (senderoMissing.Count > 0)
                Debug.LogWarning("[El Bosque] Sendero: piezas que aún no están en los FBX: " + string.Join(", ", senderoMissing.OrderBy(n => n)));
        }

        /// <summary>
        /// Bosque del sendero (§14.4): de los límites del sur hasta el arco de raíces, con el ambiente de día o de noche
        /// según <see cref="TimeOfDay"/>. Prioridad 0: la orilla norte, que cae dentro de la caja, es de la aldea.
        /// </summary>
        static void BuildSenderoAmbience(Transform root)
        {
            const float west = -44f, east = 54f, south = -158f;
            Transform zone = Group("Ambiente del bosque", root);
            zone.position = new Vector3((west + east) / 2f, 10f, (south + EntranceArch.z) / 2f);
            zone.gameObject.AddComponent<AmbienceZone>().Configure(SoundKeys.AmbForestDay, SoundKeys.AmbForestNight, null,
                new Vector3(east - west, 40f, EntranceArch.z - south));
        }

        /// <summary>Cinta de tierra con el borde irregular, sobre otra algo más ancha de tierra con hierba.</summary>
        public static void ApplyHitosDelPrimerRecodo()
        {
            var escena = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (escena.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición.");
            var mundo = escena.GetRootGameObjects().Single(obj => obj.name == "Mundo");
            var sendero = mundo.transform.Find("Sendero");
            if (!sendero) throw new System.InvalidOperationException("Falta el sendero de llegada.");
            MarcarCurvasDeLlegada(sendero);
            ConfigurarEncuadreDelSendero(sendero.Find("Zona TER del bosque").GetComponent<ElBosque.Cameras.CameraZone>());
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(escena);
        }

        static void MarcarCurvasDeLlegada(Transform sendero)
        {
            const string nombre = "Balizas de los dos primeros recodos";
            Remove(sendero, nombre);
            Transform grupo = Group(nombre, sendero);
            GuiarHaciaMora(grupo);
            var madera = Mat("MaderaCalida", new Color(.55f, .36f, .22f));
            var cal = Mat("Cal de los hitos del sendero", new Color(.91f, .84f, .66f));
            // En el borde exterior de cada giro el indicador apunta a la salida que el caminante va a descubrir.
            foreach (int indice in new[] { 26, 23 })
            {
                Vector3 centro = SenderoRoute[indice];
                Vector3 salida = (SenderoRoute[indice-1] - centro).normalized;
                Vector3 lateral = Vector3.Cross(Vector3.up, salida);
                Vector3 llegada = (centro - SenderoRoute[indice + 1]).normalized;
                // En el segundo giro, anticipar la señal evita que la copa de la derecha tape la punta.
                Vector3 posicion = indice == 26
                    ? centro - lateral * 1.2f
                    : centro - llegada * 3.2f - Vector3.Cross(Vector3.up, llegada) * 1.35f;
                posicion.y = GroundHeight(posicion);
                Transform hito = Group("Hito del camino a Valdara", grupo);
                hito.localPosition = posicion;
                hito.localRotation = Quaternion.LookRotation(Vector3.Cross(salida, Vector3.up));
                Part(PrimitiveType.Cube, "Poste de roble", hito, new Vector3(0,.50f,0),new Vector3(.105f,1f,.105f), madera);
                foreach(float altura in new[]{.57f,.65f})
                    Part(PrimitiveType.Cube,"Anillo de cal",hito,new Vector3(0,altura,0),new Vector3(.110f,.033f,.110f),cal);
                Part(PrimitiveType.Cube,"Brazo de la señal",hito,new Vector3(.035f,.88f,0),new Vector3(.67f,.133f,.105f), madera);
                float giro = Mathf.Sign(Vector3.SignedAngle(llegada, salida, Vector3.up));
                // El brazo apunta a la salida. Desde el tramo anterior se lee la curva pintada sobre la tabla de frente.
                Transform cartel = Group("Tabla de orientación de la curva", hito);
                cartel.localPosition = new Vector3(0, 1.13f, 0);
                cartel.rotation = Quaternion.LookRotation(llegada);
                Part(PrimitiveType.Cube, "Tabla de roble", cartel, Vector3.zero, new Vector3(.66f,.40f,.09f), madera);
                // En la primera curva la salida está 35° a la izquierda. Una esquina de 90° manda al césped.
                Transform flecha = Group("Giro pintado", cartel);
                if (indice == 26)
                {
                    float angulo = Vector3.SignedAngle(llegada, salida, Vector3.up);
                    flecha.localRotation = Quaternion.Euler(0, 0, giro * 90f - angulo);
                    var codo = new Vector3(-.085f * giro, .036f, 0);
                    flecha.localScale = new Vector3(.82f, .82f, 1f);
                    flecha.localPosition = codo - flecha.localRotation * Vector3.Scale(codo, flecha.localScale) + Vector3.down * .044f;
                }
                Part(PrimitiveType.Cube, "Trazo que llega", cartel, new Vector3(-.085f*giro,indice == 26 ? -.084f : -.04f,-.048f),
                     new Vector3(.054f,.18f,.012f), cal);
                Part(PrimitiveType.Cube, "Trazo que dobla", flecha, new Vector3(.04f*giro,.036f,-.048f),
                     new Vector3(.292f,.054f,.012f), cal);
                foreach (int arriba in new[] { -1, 1 })
                    Part(PrimitiveType.Cube,"Punta del giro",flecha,new Vector3(.132f*giro,.036f+arriba*.040f,-.049f),
                         new Vector3(.133f,.047f,.014f),cal,Quaternion.Euler(0,0,-arriba*giro*35f));
                for (int lado=-1; lado<=1; lado+=2)
                {
                    Part(PrimitiveType.Cube,"Trazo de cal",hito,new Vector3(.04f,.88f,lado*.056f),new Vector3(.35f,.026f,.009f),cal);
                    foreach(int alto in new[]{-1,1})
                        Part(PrimitiveType.Cube,"Punta de la flecha",hito,new Vector3(.205f,.88f+alto*.017f,lado*.056f),
                            new Vector3(.081f,.025f,.009f),cal, Quaternion.Euler(0,0,-alto*29f));
                }
            }
        }

        static void BuildSenderoPath(Transform root)
        {
            Transform paths = Group("Tierra", root);
            // La cinta de dentro acaba en punta justo pasado el arco de entrada. Del arco al sur sigue «Camino de fuera»,
            // un poco más alta y solapada con ella para que no se note la junta: al empezar se ve el camino por el que se
            // llegó; cuando el gato se adentra, desaparece con sus losas (C01.01, BuildSenderoLostRoad).
            List<Vector3> spine = SenderoSpine();
            int cut = spine.FindIndex(p => p.z < SenderoArch.z - 1.6f);
            List<Vector3> inside = spine.GetRange(0, cut + 1), outsideLine = spine.GetRange(cut - 6, spine.Count - (cut - 6));
            Ribbon(paths, "Sendero_Borde", inside, SenderoWidth + 1.1f, 0.55f, 0.008f, NMat("SenderoTierraBorde"), 3);
            Ribbon(paths, "Sendero_Tierra", inside, SenderoWidth, 0.28f, 0.014f, NMat("SenderoTierra"), 5);
            Transform outside = Group("Camino de fuera", root);
            Ribbon(outside, "Sendero_Fuera_Borde", outsideLine, SenderoWidth + 1.1f, 0.55f, 0.010f, NMat("SenderoTierraBorde"), 13);
            Ribbon(outside, "Sendero_Fuera_Tierra", outsideLine, SenderoWidth, 0.28f, 0.016f, NMat("SenderoTierra"), 15);
            Transform outsideSlabs = Group("Losas del camino de fuera", outside);
            Ribbon(paths, "Ramal_Mojon_Borde", Smooth(SenderoToMilestone, 0.5f), 2.4f, 0.5f, 0.007f, NMat("SenderoTierraBorde"), 7);
            Ribbon(paths, "Ramal_Mojon", Smooth(SenderoToMilestone, 0.5f), 1.5f, 0.25f, 0.013f, NMat("SenderoTierra"), 9);
            Ribbon(paths, "Paso_Muro", Smooth(SenderoWallGap, 0.5f), 1.2f, 0.2f, 0.013f, NMat("SenderoTierra"), 11);

            // Losas blancas: una cada 2,7 m, alternando lados, giradas a su aire.
            Transform slabs = Group("Losas", root);
            var random = new System.Random(23);
            float walked = 0f, next = 1.4f;
            int count = 0;
            for (int i = 1; i < spine.Count; i++)
            {
                walked += Vector3.Distance(spine[i - 1], spine[i]);
                if (walked < next) continue;
                next += 2.4f + (float)random.NextDouble() * 0.7f;
                Vector3 along = (spine[i] - spine[i - 1]).normalized, side = new Vector3(along.z, 0f, -along.x);
                float offset = (count % 2 == 0 ? 0.42f : -0.42f) + ((float)random.NextDouble() - 0.5f) * 0.3f;
                Vector3 p = spine[i] + side * offset;
                NKit("Losa_" + "ABCDE"[count % 5], p.z < SenderoArch.z - 0.8f ? outsideSlabs : slabs, new Vector3(p.x, GroundHeight(p) + 0.016f, p.z), (float)random.NextDouble() * 360f, 1f, shadows: false);
                count++;
            }
        }

        /// <summary>Malla de una cinta sobre el terreno; el ancho varía con ruido para que el borde no sea una regla.</summary>
        static void Ribbon(Transform parent, string name, List<Vector3> line, float width, float wobble, float lift, Material material, int seed)
        {
            var vertices = new List<Vector3>();
            var triangles = new List<int>();
            for (int i = 0; i < line.Count; i++)
            {
                Vector3 along = (line[Mathf.Min(i + 1, line.Count - 1)] - line[Mathf.Max(i - 1, 0)]).normalized;
                var side = new Vector3(along.z, 0f, -along.x);
                // Extremos en punta roma: la cinta se estrecha en su último metro.
                float taper = Mathf.Clamp01(Mathf.Min(i, line.Count - 1 - i) / 3f) * 0.45f + 0.55f;
                for (int s = -1; s <= 1; s += 2)
                {
                    float noise = (Mathf.PerlinNoise(i * 0.31f + seed * 7.1f, s * 3.7f + seed) - 0.5f) * 2f * wobble
                        + (Mathf.PerlinNoise(i * 1.3f + seed, s * 9.1f) - 0.5f) * wobble * 0.6f;
                    Vector3 p = line[i] + side * (s * (width / 2f * taper + noise));
                    vertices.Add(new Vector3(p.x, GroundHeight(p) + lift, p.z));
                }
                if (i == 0) continue;
                int b = vertices.Count - 4;
                triangles.AddRange(new[] { b, b + 2, b + 1, b + 1, b + 2, b + 3 });
            }
            var mesh = new Mesh { name = name };
            mesh.SetVertices(vertices);
            mesh.SetTriangles(triangles, 0);
            mesh.SetNormals(Enumerable.Repeat(Vector3.up, vertices.Count).ToList());
            mesh.RecalculateBounds();
            if (!AssetDatabase.IsValidFolder(SenderoMeshFolder)) AssetDatabase.CreateFolder(Root + "/Art/Models", "Sendero");
            string path = $"{SenderoMeshFolder}/{name}.asset";
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(mesh, path);
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
        }

        static void BuildSenderoLandmarks(Transform root)
        {
            Transform marks = Group("Hitos", root);
            Vector3 G(float x, float z) => new Vector3(x, GroundHeight(new Vector3(x, 0f, z)), z);

            // Arco de dos árboles viejos: por él se entra al juego.
            // A 4,5 m uno de otro y girados −19° sobre el centro del vano (S16) para que el sendero lo cruce de frente.
            SenderoTree(marks, "Arbol_Arco_Oeste", SenderoArch.x - 2.21f, SenderoArch.z - 0.43f, -11f, 1f, occluder: true, trunk: 0.6f);
            SenderoTree(marks, "Arbol_Arco_Este", SenderoArch.x + 2.21f, SenderoArch.z + 0.43f, -11f, 1f, occluder: true, trunk: 0.65f);

            // Mojón roto en su claro, con sus raíces y la roca vecina.
            Hard(NKit("Mojon_Roto", marks, G(SenderoMilestone.x, SenderoMilestone.z), 205f)).name = "Mojón roto";
            NKit("Raiz_A", marks, G(9.9f, -49.6f), 30f);
            NKit("Raiz_B", marks, G(11.6f, -49.9f), 140f);
            Hard(NKit("Roca_Orilla_A", marks, G(8.9f, -59.6f), 40f, 1.5f));
            Hard(NKit("Roca_Orilla_B", marks, G(12.4f, -52.6f), 200f, 1.2f));

            // Muro bajo en ruinas: dos tramos al este con el paso empedrado entre ellos y uno suelto al oeste.
            Hard(NKit("Muro_Bajo_A", marks, G(0.5f, -62.6f), 84f));
            Hard(NKit("Muro_Bajo_B", marks, G(0.7f, -68.9f), 98f));
            Hard(NKit("Muro_Bajo_C", marks, G(-4.9f, -67.4f), 76f));
            NKit("Sillar_Suelto_A", marks, G(-0.2f, -64.4f), 30f);
            NKit("Sillar_Suelto_B", marks, G(-4.4f, -65.6f), 120f);

            // Puesto de Mora junto al puente.
            Hard(NKit("Roca_Mapa", marks, G(-0.6f, -33.4f), 200f));
            Hard(NKit("Banqueta", marks, G(-1.7f, -34.2f), 20f));

            // Claros apartados: algo que encontrar en cada uno.
            // Corro de setas al oeste del muro.
            for (int i = 0; i < 9; i++)
            {
                float a = i * Mathf.PI * 2f / 9f;
                NKit(i % 2 == 0 ? "Seta_A" : "Seta_B", marks, G(-10.2f + Mathf.Cos(a) * 1.5f, -72.4f + Mathf.Sin(a) * 1.5f), -a * Mathf.Rad2Deg + 90f, i % 3 == 0 ? 1.5f : 1.1f);
            }
            // Ruina de un muro más viejo, con un sillar que alguien usó de asiento y losas apiladas como hito.
            Hard(NKit("Muro_Bajo_C", marks, G(16.8f, -70.2f), 215f));
            Hard(NKit("Sillar_Suelto_A", marks, G(14.4f, -72.6f), 40f, 1.3f));
            for (int i = 0; i < 4; i++)
                NKit("Losa_" + "ACEB"[i], marks, new Vector3(16.4f, 0.03f + i * 0.07f, -73.6f), i * 55f, 1f - i * 0.16f);
            // Remanso junto al río: una roca para sentarse a mirar el agua.
            Hard(NKit("Roca_Media_A", marks, G(8.4f, -36.6f), 70f, 1.2f));
            // Claro del sur: raíces en espiral alrededor de una losa sola.
            NKit("Losa_D", marks, new Vector3(11.4f, 0.03f, -89.6f), 20f, 1.3f);
            for (int i = 0; i < 3; i++)
                NKit(i % 2 == 0 ? "Raiz_A" : "Raiz_B", marks, G(11.4f + Mathf.Cos(i * 2.1f) * 1.9f, -89.6f + Mathf.Sin(i * 2.1f) * 1.9f), -i * 120f, 1f);

            // Tramos del sur: un tronco de muro caído entre helechos y un segundo corro, de lupinos.
            Hard(NKit("Muro_Bajo_B", marks, G(-5.4f, -123.6f), 150f));
            NKit("Sillar_Suelto_B", marks, G(-3.4f, -121.2f), 70f);
            for (int i = 0; i < 7; i++)
            {
                float a = i * Mathf.PI * 2f / 7f;
                NKit(i % 2 == 0 ? "Lupino_A" : "Lupino_B", marks, G(15.4f + Mathf.Cos(a) * 1.7f, -124.6f + Mathf.Sin(a) * 1.7f), a * 57f, 1.25f);
            }
            Hard(NKit("Roca_Media_B", marks, G(15.4f, -124.6f), 30f, 1.1f));

            NKit("Seta_A", marks, G(8.6f, -83.2f), 0f, 1.3f);
            NKit("Seta_A", marks, G(9.2f, -83.7f), 130f, 1f);
        }

        /// <summary>Añade a una pieza dibujada una caja de colisión de su tamaño.</summary>
        static GameObject Hard(GameObject go)
        {
            var filter = go.GetComponent<MeshFilter>();
            if (filter == null || filter.sharedMesh == null) return go;
            Bounds bounds = filter.sharedMesh.bounds;
            var box = go.AddComponent<BoxCollider>();
            box.center = bounds.center;
            box.size = bounds.size;
            return go;
        }

        /// <summary>Árbol plantado; con <paramref name="occluder"/> se desvanece cuando tapa al gato.</summary>
        static void SenderoTree(Transform parent, string piece, float x, float z, float yaw, float scale, bool occluder, float trunk = 0f)
        {
            Transform tree = Group(piece, parent);
            tree.localPosition = new Vector3(x, GroundHeight(new Vector3(x, 0f, z)) - 0.1f, z);
            NKit(piece, tree, Vector3.zero, yaw, scale);
            if (trunk > 0f)
            {
                var body = tree.gameObject.AddComponent<CapsuleCollider>();
                body.center = new Vector3(0f, 1.2f, 0f);
                body.radius = trunk;
                body.height = 2.6f;
            }
            if (!occluder) return;
            tree.gameObject.AddComponent<IsoOccluder>();
            Bounds bounds = SenderoBounds(piece);
            float bottom = Mathf.Max(2.4f, bounds.max.y * scale * 0.35f), top = Mathf.Max(bounds.max.y * scale, bottom + 0.5f);
            float width = Mathf.Max(bounds.size.x, bounds.size.z) * scale * 0.7f;
            var crown = new GameObject("Ocultación").AddComponent<BoxCollider>();
            crown.transform.SetParent(tree, false);
            crown.center = new Vector3(0f, (bottom + top) / 2f, 0f);
            crown.size = new Vector3(width, top - bottom, width);
        }

        /// <summary>
        /// Bosque cerrado: árboles grandes pegados al sendero, relleno más barato detrás y, entre los troncos,
        /// matorral, helechos, lupinos, rocas y hierba. Nada se planta sobre lo pisable ni en el cauce.
        /// </summary>
        static void BuildSenderoForest(Transform root)
        {
            Transform forest = Group("Bosque del sendero", root);
            Transform under = Group("Sotobosque", root);
            Transform grass = Group("Hierba", root);
            var random = new System.Random(41);
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            string Pick(params string[] names) => names[random.Next(names.Length)];

            // Árboles: rejilla con desorden. Cerca del sendero, los grandes; lejos, los de fondo.
            var trunks = new List<Vector3>();
            int arenaCleared = 0;
            for (float x = SenderoZone.xMin; x < SenderoZone.xMax; x += 3.1f)
            {
                for (float z = SenderoZone.yMin; z < SenderoZone.yMax; z += 3.1f)
                {
                    var p = new Vector3(x + Range(-1.3f, 1.3f), 0f, z + Range(-1.3f, 1.3f));
                    if (!InSenderoZone(p)) continue;
                    float clearance = SenderoClearance(p.x, p.z), dirt = SenderoDirt(p.x, p.z);
                    // Dentro de la franja pisable también hay árboles: se camina entre sus troncos. Los claros, libres.
                    if (dirt < 1.6f || ChannelClearance(p) < 2.6f) continue;
                    if (SenderoSideGlades.Any(g => (g.center - p).sqrMagnitude < (g.radius - 0.5f) * (g.radius - 0.5f))) continue;
                    if (SenderoSights.Any(sight => (sight - p).sqrMagnitude < 9f)) continue;
                    // Los troncos de los árboles del arco y el vano entre ellos quedan libres.
                    if (Vector3.Distance(p, SenderoArch) < 6f) continue;
                    // El sendero es de tercera persona (no hay copa que tape); solo el combate del claro del mojón es
                    // isométrico: ahí no se planta un árbol cuya copa tape el claro desde la cámara (CoversSenderoArena).
                    // Se decide igual que antes y solo se deja sin plantar, sin cambiar el sorteo: el resto del bosque
                    // sale idéntico.
                    bool covers = CoversSenderoArena(p);
                    // Lejos de lo pisable solo se ven copas y troncos de relleno: más juntos, baratos y sin sombra.
                    // Más lejos van los árboles de recorte (BuildSenderoImpostors): cuatro triángulos cada uno.
                    if (clearance > SenderoImpostorStart(p.z)) continue;
                    bool near = dirt < 9f;
                    float spacing = near ? 4.3f : 3.7f;
                    if (trunks.Any(t => (t - p).sqrMagnitude < spacing * spacing)) continue;
                    trunks.Add(p);
                    senderoTrunks.Add(p);
                    if (near)
                    {
                        string piece = Pick("Arbol_Frondoso_A", "Arbol_Frondoso_B", "Arbol_Viejo_A", "Arce_Bajo_Rojo", "Arce_Bajo_Naranja");
                        float yaw = Range(0f, 360f), scale = Range(1.05f, 1.45f);
                        if (covers) arenaCleared++;
                        else SenderoTree(forest, piece, p.x, p.z, yaw, scale, occluder: clearance < 6f, trunk: clearance < 1.5f ? 0.6f : 0f);
                    }
                    else
                    {
                        string piece = Pick("Arce_Fondo_Dorado", "Arce_Fondo_Naranja", "Arce_Fondo_Rojo");
                        float yaw = Range(0f, 360f), scale = Range(1.25f, 1.75f);
                        if (covers) arenaCleared++;
                        else NKit(piece, forest, new Vector3(p.x, -0.1f, p.z), yaw, scale, shadows: clearance < 6f);
                    }
                }
            }

            Debug.Log($"[El Bosque] Sendero: {arenaCleared} árboles sin plantar para que sus copas no tapen el claro del combate");

            // Sotobosque: denso junto al borde, más ralo hacia dentro. No pasa de 14 m: detrás solo se ven copas.
            for (float x = SenderoZone.xMin; x < SenderoZone.xMax; x += 1.5f)
            {
                for (float z = SenderoZone.yMin; z < SenderoZone.yMax; z += 1.5f)
                {
                    var p = new Vector3(x + Range(-0.7f, 0.7f), 0f, z + Range(-0.7f, 0.7f));
                    float clearance = SenderoClearance(p.x, p.z), dirt = SenderoDirt(p.x, p.z);
                    if (dirt < 0.35f || clearance > 7f || ChannelClearance(p) < 1.4f) continue;
                    if (trunks.Any(t => (t - p).sqrMagnitude < 0.9f)) continue;
                    p.y = GroundHeight(p);
                    float roll = Range(0f, 1f), yaw = Range(0f, 360f);
                    if (clearance < 0.6f)
                    {
                        // Dentro de lo pisable, solo plantas bajas y ralas; más tupidas en la orla de la tierra.
                        if (dirt > 1.3f) roll *= 2.6f;
                        // Orla del sendero: plantas bajas que no tapan el paso.
                        if (roll < 0.3f) NKit(Pick("Helecho_A", "Helecho_B"), under, p, yaw, Range(0.8f, 1.2f), shadows: false);
                        else if (roll < 0.48f) NKit(Pick("Lupino_A", "Lupino_B"), under, p, yaw, Range(0.8f, 1.2f), shadows: false);
                        else if (roll < 0.53f) NKit(Pick("Guijarro_A", "Guijarro_B", "Guijarro_C"), under, p, yaw, Range(0.8f, 1.4f), shadows: false);
                        else if (roll < 0.57f) NKit(Pick("Seta_A", "Seta_B"), under, p, yaw, Range(0.8f, 1.2f), shadows: false);
                    }
                    else if (roll < 0.3f) NKit(Pick("Arbusto_Verde_A", "Arbusto_Verde_B"), under, p, yaw, Range(0.9f, 1.5f), shadows: false);
                    else if (roll < 0.52f) NKit(Pick("Helecho_A", "Helecho_B"), under, p, yaw, Range(1f, 1.5f), shadows: false);
                    else if (roll < 0.6f) NKit(Pick("Lupino_A", "Lupino_B"), under, p, yaw, Range(0.9f, 1.3f), shadows: false);
                    else if (roll < 0.66f && clearance < 8f) NKit(Pick("Roca_Orilla_A", "Roca_Orilla_B", "Roca_Orilla_C", "Roca_Media_A", "Roca_Media_B"), under, p, yaw, Range(0.9f, 1.6f));
                }
            }

            // Hierba: matas por todo lo que no es tierra, también dentro del claro.
            for (float x = SenderoZone.xMin; x < SenderoZone.xMax; x += 0.8f)
            {
                for (float z = SenderoZone.yMin; z < SenderoZone.yMax; z += 0.8f)
                {
                    var p = new Vector3(x + Range(-0.38f, 0.38f), 0f, z + Range(-0.38f, 0.38f));
                    float clearance = SenderoClearance(p.x, p.z);
                    if (clearance > 5f || ChannelClearance(p) < 0.8f) continue;
                    float onDirt = PolylineDistance(SenderoSpine(), p.x, p.z) - SenderoWidth / 2f;
                    if (onDirt < 0.05f) continue;
                    if (Range(0f, 1f) > Mathf.Lerp(0.7f, 0.3f, Mathf.InverseLerp(-4f, 5f, clearance))) continue;
                    p.y = GroundHeight(p);
                    NKit(Pick("Hierba_A", "Hierba_B", "Hierba_A", "Hierba_B", "Hierba_C"), grass, p, Range(0f, 360f), Range(0.8f, 1.5f), shadows: false);
                }
            }
        }

        /// <summary>
        /// Copa que taparía el claro del mojón desde la cámara isométrica del combate (mira al noreste, giro 45°, unos
        /// 35° de inclinación): una copa de hasta 5 m de radio, a 3–11 m de alto, cae sobre el suelo de 2 a 16 m al
        /// noreste del tronco. Cuenta el claro entero (la elipse del mojón) y el encuentro.
        /// </summary>
        static bool CoversSenderoArena(Vector3 p)
        {
            for (float d = 1.5f; d <= 16f; d += 1f)
                for (float side = -4.5f; side <= 4.5f; side += 1.5f)
                {
                    float qx = p.x + 0.707f * d + 0.707f * side, qz = p.z + 0.707f * d - 0.707f * side;
                    float gx = (qx - SenderoGlade.x) / SenderoGladeRadii.x, gz = (qz - SenderoGlade.z) / SenderoGladeRadii.y;
                    if (gx * gx + gz * gz < 1f) return true;
                    float ax = qx - SenderoArena.x, az = qz - SenderoArena.z;
                    if (ax * ax + az * az < SenderoArenaSize * SenderoArenaSize * 0.25f) return true;
                }
            return false;
        }

        /// <summary>
        /// Combate tutorial de la Corteza (C01.03) en el claro del mojón: raíz de práctica junto al ramal, Corteza que
        /// sale del mojón roto modelado (no se pone otro de primitivas) y encuentro que solo se arma después de hablar
        /// con Mora (S00): así el orden es el del guion, Mora → tablas y Corteza → puente. La segunda tabla está dentro
        /// del encuentro (BuildEntrance). La ayuda de esquivar solo existe mientras el encuentro está armado y sin acabar.
        /// En combate la cámara vuelve a la isométrica (CameraDirector.CombatActive) y al acabar, a la tercera persona.
        /// </summary>
        static void BuildSenderoArena(Transform world, GameObject cat, CameraDirector director)
        {
            Transform arena = BuildArena(world, cat, director, SenderoArena, "Claro del mojón (Corteza)", SenderoArenaSize, dodgeWall: false,
                yaw: SenderoArenaYaw, depth: SenderoArenaSize, fromMilestone: true, rootAt: SenderoArenaRoot, retryAt: SenderoArenaRetry, retryYaw: 125f);
            SetString(arena.Find("Encuentro: Corteza").GetComponent<ElBosque.Combat.EncounterController>(), "requiredFlag", "mora_entrada");
            Gate(arena, arena.Find("Ayuda: esquivar").gameObject, shownFrom: "mora_entrada", hiddenFrom: Id("encuentro_corteza"));
        }

        /// <summary>Distancia a lo pisable desde la que el bosque es de recortes. En el tramo isométrico, más lejos: desde arriba un recorte se nota.</summary>
        static float SenderoImpostorStart(float z) => z > -78f ? 15f : 9f;

        /// <summary>
        /// Bosque lejano hecho de recortes: cada árbol es una foto suya (sacada aquí mismo del modelo, con la luz de
        /// la escena) sobre dos láminas cruzadas. Llena el fondo con miles de árboles por el precio de uno.
        /// </summary>
        static void BuildSenderoImpostors(Transform root)
        {
            Transform holder = Group("Bosque de recortes", root);
            // Siete árboles distintos, cada uno fotografiado desde dos lados: catorce siluetas, y además la mitad en espejo.
            string[] trees = { "Arbol_Frondoso_A", "Arbol_Frondoso_B", "Arbol_Viejo_A", "Arce_Bajo_Rojo", "Arce_Bajo_Naranja", "Arce_Alto_Dorado", "Arce_Jardin_Rojo" };
            string[] pieces = trees.Concat(trees).Where(senderoPieces.ContainsKey).ToArray();
            var materials = new Material[pieces.Length];
            var aspects = new float[pieces.Length];
            var heights = new float[pieces.Length];
            for (int i = 0; i < pieces.Length; i++) materials[i] = BakeImpostor(pieces[i], i, i < pieces.Length / 2 ? 35f : 160f, out aspects[i], out heights[i]);

            var vertices = pieces.Select(_ => new List<Vector3>()).ToArray();
            var uvs = pieces.Select(_ => new List<Vector2>()).ToArray();
            var triangles = pieces.Select(_ => new List<int>()).ToArray();
            var random = new System.Random(53);
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            int count = 0;
            for (float x = SenderoZone.xMin - 20f; x < SenderoZone.xMax + 20f; x += 2.7f)
            {
                for (float z = SenderoZone.yMin - 10f; z < SenderoZone.yMax; z += 2.7f)
                {
                    var p = new Vector3(x + Range(-1.2f, 1.2f), 0f, z + Range(-1.2f, 1.2f));
                    float clearance = SenderoClearance(p.x, p.z);
                    if (clearance < SenderoImpostorStart(p.z) || clearance > 62f || ChannelClearance(p) < 3f) continue;
                    if (p.z > SenderoZone.yMax - 2f) continue;
                    // Un recorte nunca es lo primero que se ve: o está muy lejos, o tiene delante (más cerca de lo
                    // pisable) al menos dos árboles modelados.
                    if (clearance < 22f)
                    {
                        int front = 0;
                        foreach (Vector3 t in senderoTrunks)
                            if ((t - p).sqrMagnitude < 81f && SenderoClearance(t.x, t.z) < clearance - 2.5f) front++;
                        if (front < 2) continue;
                    }
                    int k = random.Next(pieces.Length);
                    float h = Mathf.Clamp(heights[k] * Range(1.15f, 1.75f), 9f, 15f), w = h * aspects[k], yaw = Range(0f, Mathf.PI);
                    bool mirror = random.Next(2) == 0;
                    for (int q = 0; q < 2; q++)
                    {
                        float a = yaw + q * Mathf.PI / 2f;
                        var side = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * (w / 2f);
                        int b = vertices[k].Count;
                        vertices[k].Add(p - side + Vector3.down * 0.1f);
                        vertices[k].Add(p + side + Vector3.down * 0.1f);
                        vertices[k].Add(p + side + Vector3.up * h);
                        vertices[k].Add(p - side + Vector3.up * h);
                        float u0 = mirror ? 1f : 0f, u1 = 1f - u0;
                        uvs[k].AddRange(new[] { new Vector2(u0, 0f), new Vector2(u1, 0f), new Vector2(u1, 1f), new Vector2(u0, 1f) });
                        triangles[k].AddRange(new[] { b, b + 2, b + 1, b, b + 3, b + 2 });
                    }
                    count++;
                }
            }
            for (int i = 0; i < pieces.Length; i++)
            {
                var mesh = new Mesh { name = "Sendero_Recortes_" + i, indexFormat = IndexFormat.UInt32 };
                mesh.SetVertices(vertices[i]);
                mesh.SetUVs(0, uvs[i]);
                mesh.SetTriangles(triangles[i], 0);
                mesh.RecalculateNormals();
                mesh.RecalculateBounds();
                string path = $"{SenderoMeshFolder}/{mesh.name}.asset";
                AssetDatabase.DeleteAsset(path);
                AssetDatabase.CreateAsset(mesh, path);
                var go = new GameObject(mesh.name);
                go.transform.SetParent(holder, false);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                var renderer = go.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = materials[i];
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
            }
            Debug.Log($"[El Bosque] Sendero: {count} árboles de recorte");

            // Telón del norte: desde el sendero y el puente no se ve la aldea hasta cruzar el arco de raíces. Junto al
            // puente y al arco, árboles modelados con matorral entre los troncos (BuildVeilTrees); detrás de ellos y
            // lejos a los lados, filas de recortes; al fondo, una lámina de penumbra, y niebla en el vano. Todo cuelga
            // de este objeto, que solo se enciende en tercera persona: en isométrica y en las cinemáticas, dentro de la
            // aldea, no existe (ahí están el tramo del arco a la plaza y sus lindes).
            Transform veil = Group("Telón de la aldea", root);
            SetRef(veil.gameObject.AddComponent<ElBosque.Cameras.VisibleInThirdPerson>(), "director", Object.FindAnyObjectByType<CameraDirector>());
            BuildVeilTrees(veil);
            var wallVertices = pieces.Select(_ => new List<Vector3>()).ToArray();
            var wallUvs = pieces.Select(_ => new List<Vector2>()).ToArray();
            var wallTriangles = pieces.Select(_ => new List<int>()).ToArray();
            foreach (float row in new[] { -24.2f, -21.6f, -18.6f })
            {
                for (float x = -56f; x < 60f; x += 1.7f)
                {
                    var p = new Vector3(x + Range(-0.8f, 0.8f), 0f, row + Range(-0.7f, 0.7f));
                    if (Mathf.Abs(p.x - EntranceArch.x) < 3.4f || ChannelClearance(p) < 1.5f) continue;
                    // Donde están los árboles modelados, los recortes solo van en la última fila, detrás de ellos y
                    // pegados a la lámina de fondo.
                    if (p.x > VeilNear.x && p.x < VeilNear.y)
                    {
                        if (row < -20f) continue;
                        p.z = Mathf.Max(p.z, -18.2f);
                    }
                    int k = random.Next(pieces.Length);
                    float h = Mathf.Clamp(heights[k] * Range(1.3f, 1.8f), 11f, 16f), w = h * aspects[k];
                    var side = Vector3.right * (w / 2f);
                    int b = wallVertices[k].Count;
                    wallVertices[k].Add(p - side + Vector3.down * 0.1f);
                    wallVertices[k].Add(p + side + Vector3.down * 0.1f);
                    wallVertices[k].Add(p + side + Vector3.up * h);
                    wallVertices[k].Add(p - side + Vector3.up * h);
                    wallUvs[k].AddRange(new[] { new Vector2(0f, 0f), new Vector2(1f, 0f), new Vector2(1f, 1f), new Vector2(0f, 1f) });
                    wallTriangles[k].AddRange(new[] { b, b + 2, b + 1, b, b + 3, b + 2 });
                }
            }
            for (int i = 0; i < pieces.Length; i++)
            {
                if (wallVertices[i].Count == 0) continue;
                var mesh = new Mesh { name = "Sendero_Telon_" + i };
                mesh.SetVertices(wallVertices[i]);
                mesh.SetUVs(0, wallUvs[i]);
                mesh.SetTriangles(wallTriangles[i], 0);
                mesh.RecalculateNormals();
                mesh.RecalculateBounds();
                string path = $"{SenderoMeshFolder}/{mesh.name}.asset";
                AssetDatabase.DeleteAsset(path);
                AssetDatabase.CreateAsset(mesh, path);
                var go = new GameObject(mesh.name);
                go.transform.SetParent(veil, false);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                var renderer = go.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = materials[i];
                renderer.shadowCastingMode = ShadowCastingMode.Off;
            }

            // Detrás de los recortes, un fondo opaco de penumbra: tapa cualquier resquicio entre troncos y el vano del arco.
            string darkPath = SenderoMaterialFolder + "/Sendero penumbra.mat";
            var dark = AssetDatabase.LoadAssetAtPath<Material>(darkPath);
            if (dark == null)
            {
                dark = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                AssetDatabase.CreateAsset(dark, darkPath);
            }
            dark.SetColor("_BaseColor", new Color(0.035f, 0.075f, 0.07f, 1f));
            dark.SetFloat("_Cull", (float)CullMode.Off);
            EditorUtility.SetDirty(dark);
            var backMesh = new Mesh { name = "Sendero_Telon_Fondo" };
            backMesh.SetVertices(new List<Vector3> { new Vector3(-70f, -1f, -17.6f), new Vector3(70f, -1f, -17.6f), new Vector3(70f, 22f, -17.6f), new Vector3(-70f, 22f, -17.6f) });
            backMesh.SetTriangles(new[] { 0, 2, 1, 0, 3, 2 }, 0);
            backMesh.RecalculateNormals();
            backMesh.RecalculateBounds();
            AssetDatabase.DeleteAsset($"{SenderoMeshFolder}/{backMesh.name}.asset");
            AssetDatabase.CreateAsset(backMesh, $"{SenderoMeshFolder}/{backMesh.name}.asset");
            var back = new GameObject(backMesh.name);
            back.transform.SetParent(veil, false);
            back.AddComponent<MeshFilter>().sharedMesh = backMesh;
            var backRenderer = back.AddComponent<MeshRenderer>();
            backRenderer.sharedMaterial = dark;
            backRenderer.shadowCastingMode = ShadowCastingMode.Off;

            string mistPath = SenderoMaterialFolder + "/Sendero niebla.mat";
            var mist = AssetDatabase.LoadAssetAtPath<Material>(mistPath);
            if (mist == null)
            {
                mist = new Material(Shader.Find("Universal Render Pipeline/Particles/Unlit"));
                AssetDatabase.CreateAsset(mist, mistPath);
            }
            mist.SetTexture("_BaseMap", AssetDatabase.GetBuiltinExtraResource<Texture2D>("Default-Particle.psd"));
            mist.SetColor("_BaseColor", Color.white);
            mist.SetFloat("_Surface", 1f);
            mist.SetInt("_SrcBlend", (int)BlendMode.SrcAlpha);
            mist.SetInt("_DstBlend", (int)BlendMode.OneMinusSrcAlpha);
            mist.SetInt("_ZWrite", 0);
            mist.renderQueue = (int)RenderQueue.Transparent;
            mist.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            EditorUtility.SetDirty(mist);
            // Niebla repartida en hondo por todo el vano, del arco al fondo: lo lejano queda más velado que lo cercano.
            var fog = new GameObject("Niebla del arco");
            fog.transform.SetParent(veil, false);
            fog.transform.localPosition = new Vector3(EntranceArch.x + 0.4f, 1.7f, -21.6f);
            var ps = fog.AddComponent<ParticleSystem>();
            var main = ps.main;
            main.loop = true;
            main.prewarm = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(6f, 9f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0.05f, 0.2f);
            main.startSize = new ParticleSystem.MinMaxCurve(3f, 5f);
            main.startColor = new Color(0.4f, 0.53f, 0.5f, 0.15f);
            main.maxParticles = 60;
            var emission = ps.emission;
            emission.rateOverTime = 9f;
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = new Vector3(8f, 3f, 7f);
            var color = ps.colorOverLifetime;
            color.enabled = true;
            var fade = new Gradient();
            fade.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.25f), new GradientAlphaKey(1f, 0.75f), new GradientAlphaKey(0f, 1f) });
            color.color = new ParticleSystem.MinMaxGradient(fade);
            var fogRenderer = fog.GetComponent<ParticleSystemRenderer>();
            fogRenderer.sharedMaterial = mist;
            fogRenderer.shadowCastingMode = ShadowCastingMode.Off;
        }

        /// <summary>Tramo de la orilla norte (x mínima y máxima) donde el telón es de árboles modelados: lo que se tiene a menos de ~18 m desde el puente.</summary>
        static readonly Vector2 VeilNear = new Vector2(-25.5f, 16.5f);
        /// <summary>Hasta dónde llegan al este los árboles modelados y el matorral del telón: la orilla frente al remanso. Detrás de ellos siguen las filas de recortes.</summary>
        const float VeilEast = 26.5f;

        /// <summary>
        /// Lo cercano del telón: árboles modelados en la orilla norte a los dos lados del arco, en tres filas
        /// escalonadas, con matorral y helechos entre los troncos para cerrar a la altura de los ojos. El vano del
        /// arco queda libre hasta pasado el cambio de cámara; solo al fondo del vano hay un tronco y un arce bajo.
        /// Sin colisión: cuelgan del telón y fuera de la tercera persona no existen.
        /// </summary>
        static void BuildVeilTrees(Transform veil)
        {
            Transform trees = Group("Árboles del telón", veil);
            // Pieza, x, z, giro y escala. Los troncos esquivan los de los árboles de la aldea y el cauce.
            var front = new (string piece, float x, float z, float yaw, float scale)[]
            {
                // Primera fila, pegada a la orilla: oeste y este del puente.
                ("Arbol_Viejo_A", -10.2f, -27.2f, 200f, 1.15f), ("Arce_Bajo_Rojo", -13.8f, -26.9f, 40f, 1.35f), ("Arbol_Frondoso_A", -17f, -25.6f, 130f, 1.3f),
                ("Arce_Bajo_Naranja", -20.6f, -24.6f, 300f, 1.35f), ("Arbol_Frondoso_B", -23.8f, -23f, 75f, 1.35f),
                ("Arbol_Frondoso_B", 0.2f, -27.2f, 160f, 1.2f), ("Arce_Bajo_Naranja", 3.6f, -27.6f, 250f, 1.35f), ("Arbol_Viejo_A", 7f, -28.2f, 20f, 1.25f),
                ("Arce_Bajo_Rojo", 10.6f, -28.8f, 110f, 1.35f), ("Arbol_Frondoso_A", 14.2f, -29.4f, 280f, 1.3f),
                // Al este el río baja hacia el sur: la orilla sigue frente al remanso del sendero.
                ("Arbol_Frondoso_B", 18f, -32.2f, 140f, 1.3f), ("Arce_Bajo_Rojo", 21.4f, -33.6f, 220f, 1.4f), ("Arbol_Viejo_A", 24.8f, -35f, 60f, 1.3f),
            };
            var back = new (string piece, float x, float z, float yaw, float scale)[]
            {
                // Segunda y tercera fila, detrás de los huecos de la primera.
                ("Arbol_Frondoso_B", -9f, -23.4f, 320f, 1.25f), ("Arce_Bajo_Rojo", -12.4f, -24.2f, 190f, 1.4f), ("Arbol_Viejo_A", -16f, -22.6f, 95f, 1.3f),
                ("Arce_Bajo_Rojo", -21.8f, -21f, 15f, 1.4f), ("Arbol_Frondoso_A", -14.6f, -19f, 230f, 1.3f),
                ("Arce_Bajo_Rojo", -0.8f, -23.6f, 60f, 1.4f), ("Arbol_Viejo_A", 2.6f, -24.2f, 170f, 1.25f), ("Arce_Bajo_Rojo", 6f, -24.8f, 330f, 1.4f),
                ("Arbol_Frondoso_B", 9.6f, -25.6f, 45f, 1.3f), ("Arce_Bajo_Naranja", 22.4f, -30.6f, 300f, 1.4f),
                // Fondo del vano, pasado el cambio de cámara (z −25,6): un tronco viejo a un lado y un arce bajo que
                // tapa el final del camino, como si torciera entre la maleza. Lo que se ve por el arco es bosque.
                ("Arbol_Viejo_A", -6.9f, -19.8f, 300f, 1.25f), ("Arce_Bajo_Rojo", -2.4f, -18.3f, 80f, 1.4f),
            };
            var trunks = new List<Vector3>();
            // La primera fila da sombra sobre la orilla; las de detrás, no.
            foreach (var (piece, x, z, yaw, scale) in front)
            {
                SenderoTree(trees, piece, x, z, yaw, scale, occluder: false);
                trunks.Add(new Vector3(x, 0f, z));
            }
            foreach (var (piece, x, z, yaw, scale) in back)
            {
                var p = new Vector3(x, 0f, z);
                NKit(piece, trees, new Vector3(x, GroundHeight(p) - 0.1f, z), yaw, scale, shadows: false);
                trunks.Add(p);
            }

            // Matorral entre los troncos, solo en la orilla norte y fuera del vano: arbustos y helechos.
            Transform brush = Group("Matorral del telón", veil);
            var random = new System.Random(59);
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            int bushes = 0;
            for (float x = VeilNear.x; x < VeilEast; x += 1.3f)
            {
                for (float z = -37f; z < -20.5f; z += 1.3f)
                {
                    var p = new Vector3(x + Range(-0.6f, 0.6f), 0f, z + Range(-0.6f, 0.6f));
                    float roll = Range(0f, 1f), yaw = Range(0f, 360f), size = Range(0f, 1f);
                    // Una franja de 8 m desde el borde del cauce.
                    float bank = ChannelClearance(p);
                    if (Mathf.Abs(p.x - EntranceArch.x) < 3.7f || bank < 0.5f || bank > 8.5f || !NorthOfRiver(p)) continue;
                    if (trunks.Any(t => (t - p).sqrMagnitude < 0.8f)) continue;
                    p.y = GroundHeight(p);
                    // Junto a la orilla, tupido y más alto: cierra a la altura de los ojos lo que hay entre los troncos.
                    // Más adentro, ralo: casi no se ve y cada arbusto cuesta mil triángulos.
                    float bushChance = bank < 4f ? 0.6f : 0.28f, fernChance = bushChance + 0.22f;
                    if (roll < bushChance) NKit(roll < bushChance / 2f ? "Arbusto_Verde_A" : "Arbusto_Verde_B", brush, p, yaw, (bank < 4f ? 1.4f : 1.1f) + size * 0.6f, shadows: false);
                    else if (roll < fernChance) NKit(roll < bushChance + 0.11f ? "Helecho_A" : "Helecho_B", brush, p, yaw, 1.1f + size * 0.5f, shadows: false);
                    else continue;
                    bushes++;
                }
            }
            // Pasado el arco, matorral a los dos lados del camino (sin pisarlo) hasta el fondo del vano.
            for (float x = EntranceArch.x - 3.7f; x < EntranceArch.x + 3.7f; x += 1.2f)
            {
                for (float z = -24.8f; z < -18.5f; z += 1.2f)
                {
                    var p = new Vector3(x + Range(-0.5f, 0.5f), 0f, z + Range(-0.5f, 0.5f));
                    float roll = Range(0f, 1f), yaw = Range(0f, 360f), size = Range(0f, 1f);
                    float pathX = p.z < -22f ? Mathf.Lerp(-5f, -4f, Mathf.InverseLerp(-26.6f, -22f, p.z)) : Mathf.Lerp(-4f, -2.4f, Mathf.InverseLerp(-22f, -16f, p.z));
                    if (Mathf.Abs(p.x - pathX) < 1.9f || trunks.Any(t => (t - p).sqrMagnitude < 0.8f)) continue;
                    p.y = GroundHeight(p);
                    if (roll < 0.6f) NKit(roll < 0.3f ? "Arbusto_Verde_A" : "Arbusto_Verde_B", brush, p, yaw, 1.2f + size * 0.6f, shadows: false);
                    else if (roll < 0.85f) NKit(roll < 0.72f ? "Helecho_A" : "Helecho_B", brush, p, yaw, 1.1f + size * 0.5f, shadows: false);
                    else continue;
                    bushes++;
                }
            }
            Debug.Log($"[El Bosque] Sendero: telón con {front.Length + back.Length} árboles modelados y {bushes} matas");
        }

        /// <summary>Al norte del eje del río (lado de la aldea), en el tramo del puente A, donde el río va de este a oeste.</summary>
        static bool NorthOfRiver(Vector3 p)
        {
            for (int i = 1; i < River.Length; i++)
            {
                Vector3 a = River[i - 1], b = River[i];
                if (a.x > b.x) (a, b) = (b, a);
                // Solo el tramo del sur (el río vuelve a pasar por las mismas x al norte de la aldea).
                if (a.z > -15f || b.z > -15f || p.x < a.x || p.x > b.x || b.x - a.x < 1f || Mathf.Abs(b.z - a.z) > b.x - a.x) continue;
                return p.z > Mathf.Lerp(a.z, b.z, (p.x - a.x) / (b.x - a.x));
            }
            return false;
        }

        /// <summary>Fotografía una pieza de lado sobre fondo negro y sobre blanco (de la diferencia sale la transparencia) y devuelve su material de recorte.</summary>
        static Material BakeImpostor(string piece, int index, float fromYaw, out float aspect, out float height)
        {
            const int layer = 31;
            Bounds bounds = SenderoBounds(piece);
            height = bounds.max.y;
            float width = Mathf.Max(bounds.size.x, bounds.size.z);
            aspect = width / height;
            var origin = new Vector3(0f, -400f, 0f);
            GameObject model = NKit(piece, null, origin);
            model.layer = layer;
            var cameraObject = new GameObject("Foto de recorte");
            var camera = cameraObject.AddComponent<Camera>();
            camera.orthographic = true;
            camera.orthographicSize = height / 2f;
            camera.cullingMask = 1 << layer;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.nearClipPlane = 1f;
            camera.farClipPlane = 200f;
            Quaternion look = Quaternion.Euler(4f, fromYaw, 0f);
            camera.transform.SetPositionAndRotation(origin + Vector3.up * height / 2f + new Vector3(bounds.center.x, 0f, bounds.center.z) - look * Vector3.forward * 80f, look);
            int h = 512, w = Mathf.Clamp(Mathf.RoundToInt(h * aspect / 4f) * 4, 128, 1024);
            var target = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32);
            camera.targetTexture = target;
            Color32[] Shot(Color background)
            {
                camera.backgroundColor = background;
                camera.Render();
                RenderTexture.active = target;
                var image = new Texture2D(w, h, TextureFormat.RGBA32, false);
                image.ReadPixels(new Rect(0, 0, w, h), 0, 0);
                image.Apply();
                RenderTexture.active = null;
                Color32[] pixels = image.GetPixels32();
                Object.DestroyImmediate(image);
                return pixels;
            }
            Color32[] black = Shot(Color.black), white = Shot(Color.white);
            camera.targetTexture = null;
            target.Release();
            Object.DestroyImmediate(cameraObject);
            Object.DestroyImmediate(model);

            var result = new Color32[black.Length];
            for (int i = 0; i < black.Length; i++)
            {
                float a = 1f - ((white[i].r - black[i].r) + (white[i].g - black[i].g) + (white[i].b - black[i].b)) / 765f;
                a = Mathf.Clamp01(a);
                float k = a > 0.05f ? 1f / a : 0f;
                result[i] = new Color32((byte)Mathf.Min(255f, black[i].r * k), (byte)Mathf.Min(255f, black[i].g * k), (byte)Mathf.Min(255f, black[i].b * k), (byte)(a * 255f));
            }
            var texture = new Texture2D(w, h, TextureFormat.RGBA32, false);
            texture.SetPixels32(result);
            string folder = Root + "/Art/Textures/Sendero";
            string path = $"{folder}/Recorte_{index}.png";
            File.WriteAllBytes(path, texture.EncodeToPNG());
            Object.DestroyImmediate(texture);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            if (importer != null && (!importer.alphaIsTransparency || importer.wrapMode != TextureWrapMode.Clamp))
            {
                importer.alphaIsTransparency = true;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.SaveAndReimport();
            }
            if (!AssetDatabase.IsValidFolder(SenderoMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Sendero");
            string materialPath = $"{SenderoMaterialFolder}/Sendero recorte {index}.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(materialPath);
            if (material == null)
            {
                material = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                AssetDatabase.CreateAsset(material, materialPath);
            }
            material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(path));
            // Algo más oscuro y frío que el modelo: es el fondo del bosque.
            material.SetColor("_BaseColor", new Color(0.74f, 0.82f, 0.82f, 1f));
            material.SetFloat("_AlphaClip", 1f);
            material.SetFloat("_Cutoff", 0.5f);
            material.SetFloat("_Cull", (float)CullMode.Off);
            material.EnableKeyword("_ALPHATEST_ON");
            material.renderQueue = (int)RenderQueue.AlphaTest;
            EditorUtility.SetDirty(material);
            return material;
        }

        /// <summary>
        /// Tercera persona en todo el sendero, del arco de dos árboles al de raíces, puente incluido. El combate del claro
        /// del mojón la suspende: con un encuentro en curso el director vuelve a la isométrica (§11.3).
        /// </summary>
        static void BuildSenderoCamera(Transform root)
        {
            Transform zone = Group("Zona TER del bosque", root);
            var volume = zone.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            // Todo el camino, puente incluido, hasta pasar el arco de raíces: la isométrica llega con la aldea.
            volume.center = new Vector3(5f, 3f, -88.3f);
            volume.size = new Vector3(98f, 10f, 125.4f);
            var cameraZone = zone.gameObject.AddComponent<ElBosque.Cameras.CameraZone>();
            SetString(cameraZone, "zoneId", Id("sendero.bosque"));
            Set(cameraZone, "openAir", p => p.boolValue = true);
            ConfigurarEncuadreDelSendero(cameraZone);
            SetSenderoIsoGlade(cameraZone);
        }

        static void ConfigurarEncuadreDelSendero(ElBosque.Cameras.CameraZone zona)
        {
            // Termina antes del muro y del desvío al mojón. Allí ya se elige qué explorar.
            var puntos = new List<Vector2>();
            float pendiente = 0f;
            var linea = SenderoSpine();
            for (int i = 1; i < linea.Count; i++)
            {
                Vector3 inicio = linea[i - 1], tramo = linea[i] - inicio;
                if (inicio.z > -68f) continue;
                float largo = tramo.magnitude;
                while (pendiente < largo)
                {
                    Vector3 p = zona.transform.InverseTransformPoint(inicio + tramo * (pendiente / largo));
                    puntos.Add(new Vector2(p.x, p.z));
                    pendiente += 1f;
                }
                pendiente -= largo;
            }
            Set(zona, "ejeDelSendero", p =>
            {
                p.arraySize = puntos.Count;
                for (int i = 0; i < puntos.Count; i++) p.GetArrayElementAtIndex(i).vector2Value = puntos[i];
            });
        }

        /// <summary>El hueco isométrico del claro del mojón (<see cref="SenderoIsoGlade"/>) en la zona TER del sendero.</summary>
        static void SetSenderoIsoGlade(ElBosque.Cameras.CameraZone cameraZone)
        {
            Transform t = cameraZone.transform;
            Vector3 center = t.InverseTransformPoint(new Vector3(SenderoIsoGlade.center.x, 3f, SenderoIsoGlade.center.y));
            Vector3 size = new Vector3(SenderoIsoGlade.width, 10f, SenderoIsoGlade.height);
            Set(cameraZone, "cutouts", p =>
            {
                p.arraySize = 1;
                p.GetArrayElementAtIndex(0).boundsValue = new Bounds(center, size);
            });
        }

        /// <summary>
        /// Arreglo del tutorial «Golpea la raíz» en la escena abierta (Valdara), sin reconstruirla: lleva la raíz de práctica y
        /// su ayuda a <see cref="SenderoArenaRoot"/> y abre el hueco isométrico del claro en la zona TER del sendero. Hay que
        /// guardar la escena después. Devuelve lo que hizo.
        /// </summary>
        public static string ApplySenderoPracticeRoot()
        {
            GameObject arena = GameObject.Find("Claro del mojón (Corteza)");
            if (arena == null) return "No está el claro del mojón en la escena abierta";
            Transform root = arena.transform.Find("Raíz de práctica");
            Transform hint = arena.transform.Find("Ayuda: golpear");
            var zone = Object.FindObjectsByType<ElBosque.Cameras.CameraZone>(FindObjectsInactive.Include).FirstOrDefault(z => z.name == "Zona TER del bosque");
            if (root == null || hint == null || zone == null) return $"Falta algo: raíz {root != null}, ayuda {hint != null}, zona {zone != null}";
            Vector3 before = root.position;
            Undo.RecordObjects(new Object[] { root, hint }, "Raíz de práctica");
            Vector3 offset = hint.position - root.position;
            root.position = SenderoArenaRoot;
            hint.position = SenderoArenaRoot + offset;
            SetSenderoIsoGlade(zone);
            EditorUtility.SetDirty(root);
            EditorUtility.SetDirty(hint);
            EditorUtility.SetDirty(zone);
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(arena.scene);
            return $"Raíz de práctica de ({before.x:0.0}, {before.z:0.0}) a ({SenderoArenaRoot.x:0.0}, {SenderoArenaRoot.z:0.0}); hueco isométrico {SenderoIsoGlade} en «{zone.name}»";
        }

        /// <summary>Vida del bosque: luciérnagas en lo umbrío y animalillos que huyen al acercarse el gato.</summary>
        static void BuildSenderoLife(Transform root)
        {
            Transform life = Group("Vida", root);
            string path = SenderoMaterialFolder + "/Sendero luciérnaga.mat";
            var glow = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (glow == null)
            {
                glow = new Material(Shader.Find("Universal Render Pipeline/Particles/Unlit"));
                AssetDatabase.CreateAsset(glow, path);
            }
            glow.SetColor("_BaseColor", new Color(1f, 0.92f, 0.5f, 1f));
            // Punto de luz redondo y difuso: sin textura la partícula es un cuadrado.
            glow.SetTexture("_BaseMap", AssetDatabase.GetBuiltinExtraResource<Texture2D>("Default-Particle.psd"));
            glow.SetFloat("_Surface", 1f);
            glow.SetFloat("_Blend", 2f);
            glow.SetInt("_SrcBlend", (int)BlendMode.SrcAlpha);
            glow.SetInt("_DstBlend", (int)BlendMode.One);
            glow.SetInt("_ZWrite", 0);
            glow.renderQueue = (int)RenderQueue.Transparent;
            glow.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            EditorUtility.SetDirty(glow);

            // Un enjambre cada ~14 m de sendero, a un lado, y uno en cada claro apartado.
            var spots = new List<Vector3>();
            List<Vector3> spine = SenderoSpine();
            for (int i = 30; i < spine.Count; i += 90)
            {
                Vector3 along = (spine[i] - spine[i - 1]).normalized;
                spots.Add(spine[i] + new Vector3(along.z, 0f, -along.x) * ((i / 90) % 2 == 0 ? 3.2f : -3.2f));
            }
            spots.AddRange(SenderoSideGlades.Select(g => g.center));
            foreach (Vector3 spot in spots)
            {
                var go = new GameObject("Luciérnagas");
                go.transform.SetParent(life, false);
                go.transform.localPosition = new Vector3(spot.x, 1.1f, spot.z);
                var ps = go.AddComponent<ParticleSystem>();
                var main = ps.main;
                main.loop = true;
                main.startLifetime = new ParticleSystem.MinMaxCurve(4f, 7f);
                main.startSpeed = new ParticleSystem.MinMaxCurve(0.05f, 0.25f);
                main.startSize = new ParticleSystem.MinMaxCurve(0.05f, 0.09f);
                main.startColor = new Color(1f, 0.93f, 0.55f, 0.9f);
                main.maxParticles = 5;
                main.simulationSpace = ParticleSystemSimulationSpace.World;
                var emission = ps.emission;
                emission.rateOverTime = 0.7f;
                var shape = ps.shape;
                shape.shapeType = ParticleSystemShapeType.Box;
                shape.scale = new Vector3(5f, 1.6f, 5f);
                var noise = ps.noise;
                noise.enabled = true;
                noise.strength = 0.35f;
                noise.frequency = 0.4f;
                var color = ps.colorOverLifetime;
                color.enabled = true;
                var fade = new Gradient();
                fade.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                    new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.2f), new GradientAlphaKey(0.2f, 0.5f), new GradientAlphaKey(1f, 0.75f), new GradientAlphaKey(0f, 1f) });
                color.color = new ParticleSystem.MinMaxGradient(fade);
                var renderer = go.GetComponent<ParticleSystemRenderer>();
                renderer.sharedMaterial = glow;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
            }

            // Pájaros posados que salen volando cuando el gato se acerca: bandadas repartidas por los claros, las piedras y
            // la orilla del camino (SandboxBuilder.Pajaros.cs).
            BuildSenderoBirds(life);
            // Caracoles en las rocas y los muros; no huyen.
            foreach (Vector3 p in new[] { new Vector3(0.6f, 0.62f, -62.2f), new Vector3(8.9f, 0.02f, -58.2f), new Vector3(-9.2f, 0.02f, -71.2f), new Vector3(16.9f, 0.6f, -70.1f), new Vector3(3.6f, 0.02f, -117.6f) })
                NKit("Caracol", life, p, p.x * 53f, 1.6f);
            foreach (Vector3 p in new[] { new Vector3(10.4f, 0.02f, -47.2f), new Vector3(-4.2f, 0.02f, -121.6f), new Vector3(15.9f, 0.02f, -123.4f), new Vector3(12.2f, 0.02f, -88.6f) })
                NKit("Escarabajo", life, p, p.z * 37f, 1.6f);
            // Libélulas suspendidas sobre la orilla del río, junto al puente y en el remanso.
            foreach (Vector3 p in new[] { new Vector3(-8.6f, 0.7f, -32.6f), new Vector3(1.8f, 0.9f, -32.2f), new Vector3(8.2f, 0.6f, -34.4f), new Vector3(9.6f, 1f, -35.2f) })
                NKit("Libelula", life, p, p.x * 71f, 1.5f).AddComponent<ElBosque.Mission.Hover>();
        }

        /// <summary>
        /// Bloqueo continuo por los bordes de lo pisable: una caja invisible por cada casilla no pisable que toca
        /// una pisable. Así el gato no entra al bosque aunque quepa entre dos troncos.
        /// </summary>
        static void BuildSenderoBlockers(Transform root)
        {
            var holder = new GameObject("Lindes (bloqueo)");
            holder.transform.SetParent(root, false);
            const float cell = 0.6f;
            int made = 0;
            for (float x = -40f; x < 50f; x += cell)
            {
                for (float z = -152f; z < -32.6f; z += cell)
                {
                    float cx = x + cell / 2f, cz = z + cell / 2f;
                    if (SenderoWalkable(cx, cz) || ChannelClearance(new Vector3(cx, 0f, cz)) < 0.4f) continue;
                    bool edge = SenderoWalkable(cx + cell, cz) || SenderoWalkable(cx - cell, cz) || SenderoWalkable(cx, cz + cell) || SenderoWalkable(cx, cz - cell);
                    if (!edge) continue;
                    var box = holder.AddComponent<BoxCollider>();
                    box.center = new Vector3(cx, 1.5f, cz);
                    box.size = new Vector3(cell, 3f, cell);
                    made++;
                }
            }
            Debug.Log($"[El Bosque] Sendero: {made} cajas de linde");
        }
    }
}
