using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Terreno de Valdara (rediseño v4): una sola corriente que baja de la loma del noreste, pasa bajo el
    /// puente de piedra, corre al oeste junto a la rueda del molino, separa la biblioteca de la aldea y
    /// rodea la aldea por el sur, bajo el puente de la llegada. El suelo es una malla con el cauce hundido
    /// y la loma, y esa misma malla es la colisión: no hay suelo invisible sobre el agua. Los bloqueos de
    /// las orillas impiden bajar al cauce; solo se cruza por los cuatro puentes.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string GroundMeshPath = Root + "/Art/Models/Valdara_Suelo.asset";
        const string WaterMeshPath = Root + "/Art/Models/Valdara_Agua.asset";
        const float WaterLevel = -0.38f;
        const float GroundCell = 4f;
        const int GroundDivisions = 8;
        /// <summary>Margen en el que un vértice se lleva al borde o al pie del talud, para que queden nítidos.</summary>
        const float BankSnap = 0.25f;
        /// <summary>Medio ancho del cauce del río a ras de suelo (el agua ocupa unos 2,8 m).</summary>
        const float RiverTop = 1.7f;
        const float HillHeight = 5f;
        /// <summary>Metros en los que la loma sube del pie a su altura: un talud empinado, como un cantil.</summary>
        const float HillRise = 4.5f;

        /// <summary>Cauce hundido: su eje, dónde empieza el talud, dónde llega al fondo y cuánto baja.</summary>
        class Channel
        {
            public Vector3[] Line;
            public float Top;
            public float Bottom;
            /// <summary>Profundidad según el avance por el eje (0 al principio, 1 al final).</summary>
            public System.Func<float, float> Depth;
            public bool Water;

            float length = -1f;

            public float Length
            {
                get
                {
                    if (length < 0f)
                    {
                        length = 0f;
                        for (int i = 1; i < Line.Length; i++) length += Vector3.Distance(Line[i - 1], Line[i]);
                    }
                    return length;
                }
            }

            /// <summary>Distancia en planta al eje, punto más cercano y avance (0–1) de ese punto.</summary>
            public float Distance(Vector3 p, out Vector3 closest, out float along)
            {
                float best = float.MaxValue, walked = 0f;
                closest = Line[0];
                along = 0f;
                for (int i = 1; i < Line.Length; i++)
                {
                    Vector3 a = Line[i - 1], d = Line[i] - a;
                    float t = Mathf.Clamp01(Vector3.Dot(p - a, d) / d.sqrMagnitude);
                    Vector3 q = a + d * t;
                    float distance = new Vector2(p.x - q.x, p.z - q.z).magnitude;
                    if (distance < best)
                    {
                        best = distance;
                        closest = q;
                        along = (walked + d.magnitude * t) / Length;
                    }
                    walked += d.magnitude;
                }
                return best;
            }

            /// <summary>Cuánto hunde el cauce el suelo en <paramref name="p"/> (0 fuera del talud).</summary>
            public float Carve(Vector3 p)
            {
                float distance = Distance(p, out _, out float along);
                if (distance >= Top) return 0f;
                return -Depth(along) * Mathf.Clamp01((Top - distance) / (Top - Bottom));
            }

            /// <summary>Punto del eje a <paramref name="meters"/> del principio.</summary>
            public Vector3 At(float meters)
            {
                for (int i = 1; i < Line.Length; i++)
                {
                    float segment = Vector3.Distance(Line[i - 1], Line[i]);
                    if (meters <= segment) return Vector3.Lerp(Line[i - 1], Line[i], meters / segment);
                    meters -= segment;
                }
                return Line[Line.Length - 1];
            }
        }

        static List<Channel> channels = new List<Channel>();
        /// <summary>Árboles ya colocados (PlaceTree): el bosque de fondo no los pisa.</summary>
        static readonly List<Vector3> placedTrees = new List<Vector3>();

        // El río, de la loma del noreste a la salida del sureste. Los cuatro puentes lo cruzan en
        // BridgeD (arroyo), el tramo del molino, BridgeC (pasarela), BridgeB (biblioteca) y BridgeA (llegada).
        static readonly Vector3[] River =
        {
            new Vector3(47f, 0f, 78f), new Vector3(38.5f, 0f, 66.5f), new Vector3(30f, 0f, 60f), new Vector3(23.5f, 0f, 56f),
            new Vector3(20.2f, 0f, 52.6f), new Vector3(18.9f, 0f, 49.6f), new Vector3(18.4f, 0f, 47.6f), new Vector3(18.2f, 0f, 45.6f),
            new Vector3(17.6f, 0f, 43.4f), new Vector3(15.5f, 0f, 41.8f), new Vector3(10f, 0f, 41.3f), new Vector3(4f, 0f, 41.3f), new Vector3(-8f, 0f, 41.3f), new Vector3(-13f, 0f, 41.15f),
            new Vector3(-18f, 0f, 40.8f), new Vector3(-23f, 0f, 38.6f), new Vector3(-27f, 0f, 34.6f), new Vector3(-30f, 0f, 29f),
            new Vector3(-33.5f, 0f, 22f), new Vector3(-37.5f, 0f, 14f), new Vector3(-40f, 0f, 5f), new Vector3(-40.6f, 0f, -5f),
            new Vector3(-38.2f, 0f, -14f), new Vector3(-32.5f, 0f, -21f), new Vector3(-23f, 0f, -27f), new Vector3(-12f, 0f, -30.5f),
            new Vector3(2f, 0f, -30.5f), new Vector3(12f, 0f, -33f), new Vector3(22f, 0f, -37.5f), new Vector3(33f, 0f, -43f),
            new Vector3(48f, 0f, -50f), new Vector3(66f, 0f, -56f), new Vector3(92f, 0f, -61f),
        };

        // Pie de la loma: por fuera (al norte y al este de esta línea) el suelo sube hasta HillHeight.
        static readonly Vector3[] HillFoot =
        {
            new Vector3(70f, 0f, 18f), new Vector3(44f, 0f, 30f), new Vector3(36.5f, 0f, 41f), new Vector3(31f, 0f, 48.6f),
            new Vector3(21.5f, 0f, 48.4f), new Vector3(17f, 0f, 50.6f), new Vector3(13.2f, 0f, 56.4f), new Vector3(8f, 0f, 61.2f), new Vector3(-24f, 0f, 63f),
            new Vector3(-46f, 0f, 58f), new Vector3(-70f, 0f, 62f),
        };

        // Zona de juego: el camino de llegada, la aldea, la ribera del molino y el claro de la biblioteca,
        // con el río dentro. Fuera de ella crece el bosque de fondo.
        static readonly Vector3[] PlayArea =
        {
            new Vector3(-42f, 0f, -60f), new Vector3(-42f, 0f, -156f), new Vector3(52f, 0f, -156f), new Vector3(52f, 0f, -60f), new Vector3(30f, 0f, -45f), new Vector3(42f, 0f, -47.5f),
            new Vector3(42f, 0f, 30f), new Vector3(36.5f, 0f, 40.5f), new Vector3(32.5f, 0f, 48.8f), new Vector3(22f, 0f, 51f),
            new Vector3(15f, 0f, 55.5f), new Vector3(12f, 0f, 58.6f), new Vector3(-26f, 0f, 58.6f), new Vector3(-27f, 0f, 47.5f), new Vector3(-31.5f, 0f, 52.5f),
            new Vector3(-44f, 0f, 51f), new Vector3(-53.5f, 0f, 44f), new Vector3(-54f, 0f, 26f), new Vector3(-44f, 0f, 12f), new Vector3(-44f, 0f, -12f),
            new Vector3(-36f, 0f, -24f), new Vector3(-26f, 0f, -29f), new Vector3(-24f, 0f, -40f),
        };

        static void DefineChannels()
        {
            channels = new List<Channel>
            {
                new Channel { Line = River, Top = RiverTop, Bottom = 1.15f, Depth = t => 0.75f, Water = true },
                // Foso de la rueda: el río se ensancha junto al muro sur del molino.
                new Channel
                {
                    Line = new[] { WheelCenter + new Vector3(-3f, 0f, 0f), WheelCenter + new Vector3(3f, 0f, 0f) },
                    Top = 0.6f, Bottom = 0.35f, Depth = t => 0.85f, Water = true,
                },
            };
        }

        /// <summary>Altura de la loma: 0 dentro de la aldea, sube al norte y al este del pie.</summary>
        static float BaseHeight(Vector3 p)
        {
            float best = float.MaxValue, side = 0f;
            for (int i = 1; i < HillFoot.Length; i++)
            {
                Vector3 a = HillFoot[i - 1], d = HillFoot[i] - a;
                float t = Mathf.Clamp01(Vector3.Dot(p - a, d) / d.sqrMagnitude);
                Vector3 q = a + d * t;
                float distance = new Vector2(p.x - q.x, p.z - q.z).magnitude;
                if (distance < best)
                {
                    best = distance;
                    // A la derecha del recorrido (norte y este) está la loma.
                    side = d.z * (p.x - a.x) - d.x * (p.z - a.z);
                }
            }
            if (side <= 0f) return 0f;
            return HillHeight * Mathf.SmoothStep(0f, 1f, best / HillRise);
        }

        /// <summary>Altura del suelo dibujado y pisado: la loma menos lo que hunden los cauces.</summary>
        static float GroundHeight(Vector3 p)
        {
            float carve = 0f;
            foreach (Channel channel in channels) carve = Mathf.Min(carve, channel.Carve(p));
            return BaseHeight(p) + carve;
        }

        /// <summary>Metros hasta el borde del cauce más cercano (negativo dentro). Sin cauces, muy lejos.</summary>
        static float ChannelClearance(Vector3 p)
        {
            float clearance = float.MaxValue;
            foreach (Channel channel in channels) clearance = Mathf.Min(clearance, channel.Distance(p, out _, out _) - channel.Top);
            return clearance;
        }

        /// <summary>Lleva al borde o al pie del talud los vértices que caen cerca, para que el corte sea limpio.</summary>
        static Vector3 SnapToBank(Vector3 p)
        {
            Channel nearest = null;
            float best = float.MaxValue;
            Vector3 closest = default;
            foreach (Channel channel in channels)
            {
                float distance = channel.Distance(p, out Vector3 q, out _);
                if (distance - channel.Top >= best) continue;
                best = distance - channel.Top;
                nearest = channel;
                closest = q;
            }
            if (nearest == null) return p;
            float d = best + nearest.Top;
            float target;
            if (Mathf.Abs(d - nearest.Top) <= BankSnap) target = nearest.Top;
            else if (Mathf.Abs(d - nearest.Bottom) <= BankSnap) target = nearest.Bottom;
            else return p;
            if (d < 0.05f) return p;
            Vector3 direction = new Vector3(p.x - closest.x, 0f, p.z - closest.z) / d;
            return new Vector3(closest.x, 0f, closest.z) + direction * target;
        }

        /// <summary>
        /// Suelo de Valdara: celdas de 4 m y, junto a los cauces y en la loma, celdas de 0,5 m. La malla es
        /// también su colisión, así que el cauce es un hueco de verdad.
        /// </summary>
        static void BuildGround(Transform world, Rect area)
        {
            DefineChannels();
            var vertices = new List<Vector3>();
            var grass = new List<int>();
            var bank = new List<int>();

            void Triangle(Vector3 a, Vector3 b, Vector3 c)
            {
                // Talud empedrado: solo lo que hunden los cauces; la ladera de la loma es hierba.
                float low = Mathf.Min(a.y - BaseHeight(a), Mathf.Min(b.y - BaseHeight(b), c.y - BaseHeight(c)));
                List<int> target = low < -0.02f ? bank : grass;
                target.Add(vertices.Count);
                target.Add(vertices.Count + 1);
                target.Add(vertices.Count + 2);
                vertices.Add(a);
                vertices.Add(b);
                vertices.Add(c);
            }

            // a (x0, z0), b (x0, z1), c (x1, z1), d (x1, z0): la diagonal une las esquinas de altura más parecida.
            void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                if (Mathf.Abs(a.y - c.y) <= Mathf.Abs(b.y - d.y))
                {
                    Triangle(a, b, c);
                    Triangle(a, c, d);
                }
                else
                {
                    Triangle(a, b, d);
                    Triangle(b, c, d);
                }
            }

            float reach = BankSnap + GroundCell * 0.7072f + 0.05f;
            var grid = new Vector3[GroundDivisions + 1, GroundDivisions + 1];
            for (float x = area.xMin; x < area.xMax - 0.01f; x += GroundCell)
            {
                for (float z = area.yMin; z < area.yMax - 0.01f; z += GroundCell)
                {
                    var center = new Vector3(x + GroundCell / 2f, 0f, z + GroundCell / 2f);
                    bool flat = ChannelClearance(center) >= reach;
                    // La loma se dibuja con celdas finas donde cambia de pendiente.
                    float h0 = BaseHeight(new Vector3(x, 0f, z)), h1 = BaseHeight(new Vector3(x + GroundCell, 0f, z + GroundCell));
                    float h2 = BaseHeight(new Vector3(x + GroundCell, 0f, z)), h3 = BaseHeight(new Vector3(x, 0f, z + GroundCell));
                    bool slope = Mathf.Max(h0, h1, h2, h3) - Mathf.Min(h0, h1, h2, h3) > 0.05f || BaseHeight(center) > 0.01f && Mathf.Min(h0, h1, h2, h3) < HillHeight - 0.01f;
                    if (flat && !slope)
                    {
                        float y = BaseHeight(center);
                        Quad(new Vector3(x, y, z), new Vector3(x, y, z + GroundCell), new Vector3(x + GroundCell, y, z + GroundCell), new Vector3(x + GroundCell, y, z));
                        continue;
                    }
                    int divisions = flat ? 4 : GroundDivisions;
                    float step = GroundCell / divisions;
                    for (int i = 0; i <= divisions; i++)
                    {
                        for (int j = 0; j <= divisions; j++)
                        {
                            Vector3 p = flat ? new Vector3(x + i * step, 0f, z + j * step) : SnapToBank(new Vector3(x + i * step, 0f, z + j * step));
                            p.y = GroundHeight(p);
                            grid[i, j] = p;
                        }
                    }
                    for (int i = 0; i < divisions; i++)
                        for (int j = 0; j < divisions; j++)
                            Quad(grid[i, j], grid[i, j + 1], grid[i + 1, j + 1], grid[i + 1, j]);
                }
            }

            var mesh = new Mesh { name = "Valdara_Suelo", indexFormat = IndexFormat.UInt32 };
            mesh.SetVertices(vertices);
            mesh.subMeshCount = 2;
            mesh.SetTriangles(grass, 0);
            mesh.SetTriangles(bank, 1);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            AssetDatabase.DeleteAsset(GroundMeshPath);
            AssetDatabase.CreateAsset(mesh, GroundMeshPath);

            var ground = new GameObject("Suelo");
            ground.transform.SetParent(world, false);
            ground.AddComponent<MeshFilter>().sharedMesh = mesh;
            ground.AddComponent<MeshRenderer>().sharedMaterials = new[]
            {
                NMat("SenderoSuelo"), Mat("Talud", new Color(0.4f, 0.33f, 0.25f)),
            };
            ground.AddComponent<MeshCollider>().sharedMesh = mesh;

            BuildWater(world);
        }

        /// <summary>
        /// Agua: una cinta continua por cada cauce, un poco más ancha que su hueco para que no asome el
        /// fondo. Sigue la loma: en la bajada del noreste el agua baja con el terreno, en rápidos.
        /// La cinta lleva la corriente para Shaders/Agua.shader (AguaMaterial): UV0 = (u de orilla a orilla,
        /// metros aguas abajo, 1 = cinta), UV1.x = metros de corriente y UV2 = (ancho, ancho visible, pendiente).
        /// Los metros de corriente avanzan más despacio donde el agua baja deprisa: allí los trazos se estiran
        /// y corren más, sin que el dibujo se deforme con el tiempo. Van en UV1 porque la compresión de vértices
        /// del proyecto deja UV0 y UV2 en media precisión, que a cientos de metros daría escalones.
        /// </summary>
        static void BuildWater(Transform world)
        {
            var vertices = new List<Vector3>();
            var uvs = new List<Vector3>();
            var flowCoordinates = new List<Vector2>();
            var widths = new List<Vector3>();
            var triangles = new List<int>();
            Channel river = channels.FirstOrDefault(c => c.Water);
            foreach (Channel channel in channels.Where(c => c.Water))
            {
                float half = channel.Top - (channel.Top - channel.Bottom) * (-WaterLevel / channel.Depth(0.5f)) + 0.2f;
                // Los cauces anexos (el foso de la rueda) corren en el sentido del río y quedan 3 mm por debajo:
                // donde se solapan manda el río y los dos dibujos no parpadean.
                float sense = channel != river && FlowsAgainst(channel, river) ? -1f : 1f;
                float sink = channel == river ? 0f : 0.003f;
                int samples = Mathf.CeilToInt(channel.Length / 0.8f);
                int first = vertices.Count;
                float flowMeters = 0f, previousMeters = 0f, previousSpeed = 1f;
                for (int i = 0; i <= samples; i++)
                {
                    float meters = channel.Length * i / samples;
                    float at = sense > 0f ? meters : channel.Length - meters;
                    Vector3 p = channel.At(at);
                    Vector3 ahead = (channel.At(Mathf.Clamp(at + 0.5f * sense, 0f, channel.Length)) - channel.At(Mathf.Clamp(at - 0.5f * sense, 0f, channel.Length)));
                    Vector3 side = Vector3.Cross(Vector3.up, new Vector3(ahead.x, 0f, ahead.z).normalized);
                    float y = BaseHeight(p) + WaterLevel - 0.005f - sink;
                    float steep = WaterSteepness(channel, at, sense);
                    float speed = 1f + (AguaMaterial.CascadeSpeedUp - 1f) * steep;
                    flowMeters += (meters - previousMeters) * 0.5f * (1f / previousSpeed + 1f / speed);
                    previousMeters = meters;
                    previousSpeed = speed;
                    vertices.Add(p - side * half + Vector3.up * y);
                    vertices.Add(p + side * half + Vector3.up * y);
                    uvs.Add(new Vector3(0f, meters, 1f));
                    uvs.Add(new Vector3(1f, meters, 1f));
                    flowCoordinates.Add(new Vector2(flowMeters, 0f));
                    flowCoordinates.Add(new Vector2(flowMeters, 0f));
                    var width = new Vector3(half * 2f, (half - 0.2f) * 2f, steep);
                    widths.Add(width);
                    widths.Add(width);
                    if (i == 0) continue;
                    int k = first + i * 2;
                    triangles.AddRange(new[] { k - 2, k, k - 1, k - 1, k, k + 1 });
                }
            }
            var mesh = new Mesh { name = "Valdara_Agua", indexFormat = IndexFormat.UInt32 };
            mesh.SetVertices(vertices);
            mesh.SetUVs(0, uvs);
            mesh.SetUVs(1, flowCoordinates);
            mesh.SetUVs(2, widths);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            AssetDatabase.DeleteAsset(WaterMeshPath);
            AssetDatabase.CreateAsset(mesh, WaterMeshPath);

            Transform water = Group("Río", world);
            var surface = new GameObject("Agua");
            surface.transform.SetParent(water, false);
            surface.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = surface.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = AguaMaterial.Get();
            renderer.shadowCastingMode = ShadowCastingMode.Off;
        }

        /// <summary>Si un cauce anexo va al revés que el río junto a su punto medio.</summary>
        static bool FlowsAgainst(Channel channel, Channel river)
        {
            float middle = channel.Length / 2f;
            Vector3 own = channel.At(middle + 0.5f) - channel.At(middle - 0.5f);
            river.Distance(channel.At(middle), out _, out float along);
            float meters = along * river.Length;
            Vector3 main = river.At(Mathf.Min(river.Length, meters + 0.5f)) - river.At(Mathf.Max(0f, meters - 0.5f));
            return own.x * main.x + own.z * main.z < 0f;
        }

        /// <summary>
        /// Lo que baja el agua aguas abajo, medido en ±1 m del eje: 0 en el llano, 1 en los rápidos de la loma
        /// (bajadas de 0,65 m por metro o más).
        /// </summary>
        static float WaterSteepness(Channel channel, float at, float sense)
        {
            float above = BaseHeight(channel.At(Mathf.Clamp(at - sense, 0f, channel.Length)));
            float below = BaseHeight(channel.At(Mathf.Clamp(at + sense, 0f, channel.Length)));
            return Mathf.Clamp01(((above - below) / 2f - 0.05f) / 0.6f);
        }

        static bool InsidePlayArea(Vector3 p)
        {
            bool inside = false;
            for (int i = 0, j = PlayArea.Length - 1; i < PlayArea.Length; j = i++)
            {
                Vector3 a = PlayArea[i], b = PlayArea[j];
                if (a.z > p.z != b.z > p.z && p.x < (b.x - a.x) * (p.z - a.z) / (b.z - a.z) + a.x) inside = !inside;
            }
            return inside;
        }

        static float PlayAreaDistance(Vector3 p)
        {
            float best = float.MaxValue;
            for (int i = 0, j = PlayArea.Length - 1; i < PlayArea.Length; j = i++)
            {
                Vector3 a = PlayArea[j], d = PlayArea[i] - a;
                float t = Mathf.Clamp01(Vector3.Dot(p - a, d) / d.sqrMagnitude);
                best = Mathf.Min(best, Vector3.Distance(p, a + d * t));
            }
            return best;
        }

        /// <summary>Lleva un punto al suelo (para lo que se coloca en la loma).</summary>
        static Vector3 OnGround(Vector3 p) => new Vector3(p.x, GroundHeight(p), p.z);

        /// <summary>
        /// Bosque de fondo: árboles apretados e irregulares por fuera de la zona de juego, hasta donde
        /// alcanza la vista de la cámara ISO, con sotobosque y claros. Semilla fija.
        /// </summary>
        static void BuildForestBackdrop(Transform world, Rect area)
        {
            Transform forest = Group("Bosque de fondo", world);
            Transform undergrowth = Group("Sotobosque", forest);
            var random = new System.Random(11);
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            const float spacing = 4.5f, depth = 26f;
            for (float x = area.xMin + 3f; x < area.xMax - 3f; x += spacing)
            {
                for (float z = area.yMin + 3f; z < area.yMax - 3f; z += spacing)
                {
                    var p = new Vector3(x + Range(-1.8f, 1.8f), 0f, z + Range(-1.8f, 1.8f));
                    float size = Range(0.95f, 1.7f);
                    float roll = Range(0f, 1f), yaw = Range(0f, 360f), scale = Range(0.9f, 1.5f);
                    // Bosque irregular: unos pocos claros con matorral en vez de árbol.
                    bool glade = Mathf.PerlinNoise(p.x * 0.07f + 3f, p.z * 0.07f + 7f) > 0.7f;
                    if (InsidePlayArea(p)) continue;
                    // El bosque del sendero de llegada lo planta BuildSenderoForest.
                    if (InSenderoZone(p)) continue;
                    float outside = PlayAreaDistance(p);
                    if (outside > depth || ChannelClearance(p) < 1.2f) continue;
                    // El camino de la entrada sale del bosque: se deja libre.
                    Vector3 road = RoadFromForest - EntranceRoad[0];
                    Vector3 onRoad = EntranceRoad[0] + road * Mathf.Clamp01(Vector3.Dot(p - EntranceRoad[0], road) / road.sqrMagnitude);
                    if ((p - onRoad).sqrMagnitude < 3.4f * 3.4f) continue;
                    p = OnGround(p);
                    if (outside >= 4.5f && !glade && !placedTrees.Any(t => (t - p).sqrMagnitude < 3.4f * 3.4f))
                    {
                        // Cuanto más lejos, más grandes: el fondo se cierra como una pared de copas.
                        PlaceTree(forest, p, size + Mathf.InverseLerp(4.5f, depth, outside) * 0.5f);
                        continue;
                    }
                    if (outside < 2f) continue;
                    if (roll < 0.5f) Kit("Arbusto", undergrowth, p, yaw, scale);
                    else if (roll < 0.62f) Kit("Tocon", undergrowth, p, yaw, scale * 0.8f);
                    else if (roll < 0.8f) Kit("Setas", undergrowth, p, yaw, scale);
                }
            }
        }
    }
}
