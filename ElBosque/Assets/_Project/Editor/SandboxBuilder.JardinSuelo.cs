using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Suelo del Jardín Último: césped, paseo circular de la fuente, caminos de losas que salen de él y sus
    /// bordillos de piedra (bloque a bloque, siguiendo cada curva, como en el concepto). Todo es dibujo: el
    /// gato pisa la caja del césped. Las mallas generadas se guardan juntas en Art/Models/Jardin.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string JardinMeshPath = JardinModelFolder + "/Jardin_Mallas.asset";

        // Paseo de la fuente (anillo alrededor del origen).
        const float RingInner = 4.85f, RingOuter = 6.1f;
        const float CurbWidth = 0.2f;

        class JardinCamino
        {
            public string Name;
            public Vector2[] Points;
            public float[] Widths;
            public readonly List<Vector2> Samples = new List<Vector2>();
            public readonly List<float> SampleWidths = new List<float>();
            /// <summary>Tramos (en metros desde el inicio) sin bordillo en cada lado: bajo el arco, junto a una escalera.</summary>
            public bool Curbs = true;
        }

        static readonly List<JardinCamino> jardinPaths = new List<JardinCamino>();
        static readonly List<Mesh> jardinMeshes = new List<Mesh>();
        // Zonas sin bordillo ni decorado: plataformas, escaleras y edificios (centro y radio).
        static readonly List<(Vector2 center, float radius)> jardinFootprints = new List<(Vector2, float)>();

        static JardinCamino AddJardinPath(string name, float width, params float[] xz)
        {
            var path = new JardinCamino { Name = name, Points = new Vector2[xz.Length / 2], Widths = new float[xz.Length / 2] };
            for (int i = 0; i < path.Points.Length; i++)
            {
                path.Points[i] = new Vector2(xz[i * 2], xz[i * 2 + 1]);
                path.Widths[i] = width;
            }
            jardinPaths.Add(path);
            return path;
        }

        /// <summary>Curva suave (Catmull-Rom) por los puntos del camino, con una muestra cada 0,25 m.</summary>
        static void SampleJardinPath(JardinCamino path)
        {
            path.Samples.Clear();
            path.SampleWidths.Clear();
            int n = path.Points.Length;
            for (int i = 0; i < n - 1; i++)
            {
                Vector2 p0 = path.Points[Mathf.Max(i - 1, 0)], p1 = path.Points[i], p2 = path.Points[i + 1], p3 = path.Points[Mathf.Min(i + 2, n - 1)];
                int steps = Mathf.Max(1, Mathf.CeilToInt(Vector2.Distance(p1, p2) / 0.25f));
                for (int s = 0; s < steps; s++)
                {
                    float t = (float)s / steps;
                    Vector2 point = 0.5f * (2f * p1 + (p2 - p0) * t + (2f * p0 - 5f * p1 + 4f * p2 - p3) * t * t + (3f * p1 - p0 - 3f * p2 + p3) * t * t * t);
                    path.Samples.Add(point);
                    path.SampleWidths.Add(Mathf.Lerp(path.Widths[i], path.Widths[i + 1], t));
                }
            }
            path.Samples.Add(path.Points[n - 1]);
            path.SampleWidths.Add(path.Widths[n - 1]);
        }

        /// <summary>Distancia al borde del camino: negativa dentro de las losas.</summary>
        static float JardinPathDistance(JardinCamino path, Vector2 p)
        {
            float best = float.MaxValue;
            for (int i = 0; i < path.Samples.Count - 1; i++)
            {
                Vector2 a = path.Samples[i], b = path.Samples[i + 1];
                float t = Mathf.Clamp01(Vector2.Dot(p - a, b - a) / Mathf.Max((b - a).sqrMagnitude, 1e-6f));
                float d = Vector2.Distance(p, Vector2.Lerp(a, b, t)) - Mathf.Lerp(path.SampleWidths[i], path.SampleWidths[i + 1], t) / 2f;
                if (d < best) best = d;
            }
            return best;
        }

        /// <summary>Distancia al enlosado más cercano (caminos y paseo): negativa sobre las losas.</summary>
        static float JardinPavingDistance(Vector2 p, JardinCamino except = null, bool ring = true)
        {
            float best = float.MaxValue;
            if (ring)
            {
                float r = p.magnitude;
                best = Mathf.Max(RingInner - r, r - RingOuter);
            }
            foreach (JardinCamino path in jardinPaths)
                if (path != except) best = Mathf.Min(best, JardinPathDistance(path, p));
            return best;
        }

        static float JardinFootprintDistance(Vector2 p)
        {
            float best = float.MaxValue;
            foreach (var (center, radius) in jardinFootprints) best = Mathf.Min(best, Vector2.Distance(p, center) - radius);
            return best;
        }

        static void BuildJardinGround(Transform world)
        {
            Transform ground = Group("Suelo", world);
            jardinMeshes.Clear();

            // Suelo del bosque: la única colisión del suelo. Su cara de arriba está en y = 0.
            Box("Suelo del bosque", ground, new Vector3(0f, -0.5f, 0f), new Vector3(170f, 1f, 170f), JMat("SueloBosque"));

            // Césped del jardín: una mancha de borde ondulado que rebasa el límite unos metros, para que el
            // cambio al suelo oscuro del bosque quede bajo los árboles y las rocas.
            var lawn = new MeshBuilder();
            var lawnCenter = new Vector3(0f, 0f, 3.5f);
            const int lawnSides = 96;
            lawn.Vertices.Add(lawnCenter);
            lawn.Normals.Add(Vector3.up);
            for (int i = 0; i <= lawnSides; i++)
            {
                // Sentido horario visto desde arriba.
                float a = -i * 2f * Mathf.PI / lawnSides;
                float wave = 1f + 0.05f * Mathf.Sin(3f * a + 0.7f) + 0.035f * Mathf.Sin(7f * a + 2.1f) + 0.02f * Mathf.Sin(13f * a);
                lawn.Vertices.Add(lawnCenter + new Vector3(Mathf.Cos(a) * 17.5f, 0f, Mathf.Sin(a) * 19.5f) * wave);
                lawn.Normals.Add(Vector3.up);
                if (i == 0) continue;
                lawn.Triangles.Add(0); lawn.Triangles.Add(i); lawn.Triangles.Add(i + 1);
            }
            GameObject lawnObject = JardinMeshObject("Césped", ground, lawn.ToMesh("Jardin_Cesped"), JMat("Hierba"));
            lawnObject.transform.localPosition = new Vector3(0f, 0.012f, 0f);

            // Paseo de la fuente: su textura es radial y va pegada al objeto, centrado en la fuente.
            var ringMesh = new MeshBuilder();
            const int segments = 120;
            for (int i = 0; i <= segments; i++)
            {
                float a = i * 2f * Mathf.PI / segments;
                var d = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                ringMesh.Vertices.Add(d * RingInner);
                ringMesh.Vertices.Add(d * RingOuter);
                ringMesh.Normals.Add(Vector3.up);
                ringMesh.Normals.Add(Vector3.up);
                if (i == 0) continue;
                int k = i * 2;
                ringMesh.Quad(k - 2, k, k + 1, k - 1);
            }
            GameObject ring = JardinMeshObject("Paseo de la fuente", ground, ringMesh.ToMesh("Jardin_Paseo"), JMat("Anillo"));
            ring.transform.localPosition = new Vector3(0f, 0.036f, 0f);

            // Caminos: una cinta por camino, apenas por encima del césped.
            var paving = new MeshBuilder();
            foreach (JardinCamino path in jardinPaths)
            {
                int first = paving.Vertices.Count;
                for (int i = 0; i < path.Samples.Count; i++)
                {
                    Vector2 tangent = (path.Samples[Mathf.Min(i + 1, path.Samples.Count - 1)] - path.Samples[Mathf.Max(i - 1, 0)]).normalized;
                    var left = new Vector2(-tangent.y, tangent.x);
                    Vector2 a = path.Samples[i] + left * path.SampleWidths[i] / 2f, b = path.Samples[i] - left * path.SampleWidths[i] / 2f;
                    paving.Vertices.Add(new Vector3(a.x, 0f, a.y));
                    paving.Vertices.Add(new Vector3(b.x, 0f, b.y));
                    paving.Normals.Add(Vector3.up);
                    paving.Normals.Add(Vector3.up);
                    if (i == 0) continue;
                    int k = first + i * 2;
                    paving.Quad(k - 2, k, k + 1, k - 1);
                }
            }
            GameObject paths = JardinMeshObject("Caminos", ground, paving.ToMesh("Jardin_Caminos"), JMat("Sendero"));
            paths.transform.localPosition = new Vector3(0f, 0.028f, 0f);

            // Bordillos: bloques de piedra clara a cada lado de cada camino y en los dos bordes del paseo,
            // salvo donde otro enlosado o una escalera ocupa su sitio.
            var curbs = new MeshBuilder();
            var random = new System.Random(71);
            foreach (JardinCamino path in jardinPaths)
            {
                if (!path.Curbs) continue;
                foreach (int side in new[] { -1, 1 })
                {
                    var edge = new List<Vector2>();
                    for (int i = 0; i < path.Samples.Count; i++)
                    {
                        Vector2 tangent = (path.Samples[Mathf.Min(i + 1, path.Samples.Count - 1)] - path.Samples[Mathf.Max(i - 1, 0)]).normalized;
                        edge.Add(path.Samples[i] + new Vector2(-tangent.y, tangent.x) * side * (path.SampleWidths[i] / 2f + CurbWidth / 2f - 0.01f));
                    }
                    CurbRow(curbs, edge, random, path);
                }
            }
            foreach (float radius in new[] { RingInner - CurbWidth / 2f + 0.01f, RingOuter + CurbWidth / 2f - 0.01f })
            {
                var edge = new List<Vector2>();
                for (int i = 0; i <= 240; i++)
                {
                    float a = i * 2f * Mathf.PI / 240f;
                    edge.Add(new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * radius);
                }
                CurbRow(curbs, edge, random, null, ring: false);
            }
            JardinMeshObject("Bordillos", ground, curbs.ToMesh("Jardin_Bordillos"), JMat("Bordillo"));
        }

        /// <summary>Hilera de bloques a lo largo de una línea, cada uno con su largo y un giro mínimo.</summary>
        static void CurbRow(MeshBuilder mesh, List<Vector2> edge, System.Random random, JardinCamino owner, bool ring = true)
        {
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            // Longitud acumulada, para colocar cada bloque por su distancia desde el inicio.
            var lengths = new float[edge.Count];
            for (int i = 1; i < edge.Count; i++) lengths[i] = lengths[i - 1] + Vector2.Distance(edge[i - 1], edge[i]);
            Vector2 At(float s)
            {
                int i = 1;
                while (i < edge.Count - 1 && lengths[i] < s) i++;
                float span = Mathf.Max(lengths[i] - lengths[i - 1], 1e-5f);
                return Vector2.Lerp(edge[i - 1], edge[i], Mathf.Clamp01((s - lengths[i - 1]) / span));
            }
            float total = lengths[edge.Count - 1];
            for (float s = 0f; s < total - 0.25f;)
            {
                float length = Mathf.Min(Range(0.4f, 0.62f), total - s);
                Vector2 a = At(s + 0.012f), b = At(s + length - 0.012f), center = (a + b) / 2f;
                s += length;
                // Sitio ocupado por otro enlosado, o por una plataforma o escalera.
                if (JardinPavingDistance(center, owner, ring || owner != null) < 0.02f) continue;
                if (JardinFootprintDistance(center) < 0f) continue;
                Vector2 along = (b - a).normalized;
                var across = new Vector2(-along.y, along.x) * (CurbWidth / 2f);
                float top = Range(0.06f, 0.085f);
                mesh.Box(new Vector3(a.x + across.x, 0f, a.y + across.y), new Vector3(b.x + across.x, 0f, b.y + across.y),
                    new Vector3(b.x - across.x, 0f, b.y - across.y), new Vector3(a.x - across.x, 0f, a.y - across.y), top);
            }
        }

        static GameObject JardinMeshObject(string name, Transform parent, Mesh mesh, Material material)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterial = material;
            jardinMeshes.Add(mesh);
            return go;
        }

        /// <summary>Guarda las mallas generadas en un solo recurso, para no engordar la escena.</summary>
        static void SaveJardinMeshes()
        {
            if (jardinMeshes.Count == 0) return;
            AssetDatabase.DeleteAsset(JardinMeshPath);
            AssetDatabase.CreateAsset(jardinMeshes[0], JardinMeshPath);
            for (int i = 1; i < jardinMeshes.Count; i++) AssetDatabase.AddObjectToAsset(jardinMeshes[i], JardinMeshPath);
            AssetDatabase.SaveAssets();
        }

        /// <summary>Acumulador de vértices para las mallas del suelo y de las colisiones.</summary>
        class MeshBuilder
        {
            public readonly List<Vector3> Vertices = new List<Vector3>();
            public readonly List<Vector3> Normals = new List<Vector3>();
            public readonly List<int> Triangles = new List<int>();

            public void Quad(int a, int b, int c, int d)
            {
                Triangles.Add(a); Triangles.Add(b); Triangles.Add(c);
                Triangles.Add(a); Triangles.Add(c); Triangles.Add(d);
            }

            /// <summary>Cara plana con su normal (vértices propios: aristas vivas).</summary>
            public void Face(Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                int k = Vertices.Count;
                Vector3 normal = Vector3.Cross(b - a, c - a).normalized;
                Vertices.Add(a); Vertices.Add(b); Vertices.Add(c); Vertices.Add(d);
                for (int i = 0; i < 4; i++) Normals.Add(normal);
                Quad(k, k + 1, k + 2, k + 3);
            }

            /// <summary>Prisma sobre un cuadrilátero del suelo (en orden horario visto desde arriba), sin tapa de abajo.</summary>
            public void Box(Vector3 a, Vector3 b, Vector3 c, Vector3 d, float height)
            {
                Vector3 up = Vector3.up * height;
                Face(a + up, b + up, c + up, d + up);
                Face(a, b, b + up, a + up);
                Face(b, c, c + up, b + up);
                Face(c, d, d + up, c + up);
                Face(d, a, a + up, d + up);
            }

            public Mesh ToMesh(string name)
            {
                var mesh = new Mesh { name = name };
                if (Vertices.Count > 65000) mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
                mesh.SetVertices(Vertices);
                mesh.SetNormals(Normals);
                mesh.SetTriangles(Triangles, 0);
                mesh.RecalculateBounds();
                return mesh;
            }
        }
    }
}
