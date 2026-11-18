using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Lo pisable de la Aldea Sumergida: pasarelas (cintas por unos puntos) y plataformas (polígonos), cada una a
    /// su altura sobre el agua. De la misma definición salen la malla, su colisión y las barandas invisibles,
    /// que van solas por todo borde que no dé a otra superficie pisable de altura parecida.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string SumergidaModelFolder = Root + "/Art/Models/Sumergida";
        const string SumergidaMaterialFolder = Root + "/Materials/Sumergida";
        const string SumergidaMeshPath = SumergidaModelFolder + "/Sumergida_Mallas.asset";
        const float SWalkStep = 0.25f;
        // Un borde es libre si 10 cm más allá no hay otra superficie pisable. Con más distancia, en los empalmes
        // en ángulo la baranda se queda corta y deja una rendija; con las puntas alargadas 15 cm se cierra.
        const float SRailProbe = 0.1f, SRailOverlap = 0.15f;
        // Para depurar el plano: dibuja las barandas (invisibles en el juego) como tabiques rojos.
        const bool SShowRails = false;

        static readonly List<Mesh> sumergidaMeshes = new List<Mesh>();

        class SumergidaWalk
        {
            public string Name, Kind;
            public float Width;
            public Vector3[] Points;
            public readonly List<Vector3> Samples = new List<Vector3>();
        }

        class SumergidaArea
        {
            public string Name, Kind;
            public float Height;
            /// <summary>En sentido horario visto desde arriba.</summary>
            public Vector3[] Corners;
        }

        static readonly List<SumergidaWalk> sWalks = new List<SumergidaWalk>();
        static readonly List<SumergidaArea> sAreas = new List<SumergidaArea>();

        /// <summary>Pasarela por unos puntos dados como ternas (px, py, altura) de la pintura.</summary>
        static SumergidaWalk SWalk(string name, string kind, float width, params float[] pixels)
        {
            var points = new Vector3[pixels.Length / 3];
            for (int i = 0; i < points.Length; i++) points[i] = SPx(pixels[3 * i], pixels[3 * i + 1], pixels[3 * i + 2]);
            var walk = new SumergidaWalk { Name = name, Kind = kind, Width = width, Points = points };
            for (int i = 0; i < points.Length - 1; i++)
            {
                int steps = Mathf.Max(1, Mathf.CeilToInt(Vector3.Distance(points[i], points[i + 1]) / SWalkStep));
                for (int k = 0; k < steps; k++) walk.Samples.Add(Vector3.Lerp(points[i], points[i + 1], k / (float)steps));
            }
            walk.Samples.Add(points[points.Length - 1]);
            sWalks.Add(walk);
            return walk;
        }

        /// <summary>Plataforma horizontal: su contorno como pares (px, py) de la pintura, a la altura dada.</summary>
        static SumergidaArea SArea(string name, string kind, float height, params float[] pixels)
        {
            var corners = new Vector3[pixels.Length / 2];
            for (int i = 0; i < corners.Length; i++) corners[i] = SPx(pixels[2 * i], pixels[2 * i + 1], height);
            float area = 0f;
            for (int i = 0; i < corners.Length; i++)
            {
                Vector3 a = corners[i], b = corners[(i + 1) % corners.Length];
                area += a.x * b.z - b.x * a.z;
            }
            if (area > 0f) System.Array.Reverse(corners);
            var result = new SumergidaArea { Name = name, Kind = kind, Height = height, Corners = corners };
            sAreas.Add(result);
            return result;
        }

        static bool SInside(SumergidaArea area, Vector3 p)
        {
            bool inside = false;
            Vector3[] c = area.Corners;
            for (int i = 0, j = c.Length - 1; i < c.Length; j = i++)
                if ((c[i].z > p.z) != (c[j].z > p.z) && p.x < (c[j].x - c[i].x) * (p.z - c[i].z) / (c[j].z - c[i].z) + c[i].x)
                    inside = !inside;
            return inside;
        }

        /// <summary>¿Hay otra superficie pisable en ese punto, a una altura a la que se pueda pasar andando?</summary>
        static bool SCovered(Vector3 q, float height, object except)
        {
            foreach (SumergidaWalk walk in sWalks)
            {
                if (ReferenceEquals(walk, except)) continue;
                float? found = SRibbonHeight(walk, q);
                if (found != null && Mathf.Abs(found.Value - height) < 0.4f) return true;
            }
            foreach (SumergidaArea area in sAreas)
                if (!ReferenceEquals(area, except) && Mathf.Abs(area.Height - height) < 0.4f && SInside(area, q)) return true;
            return false;
        }

        /// <summary>
        /// Altura de la cinta de una pasarela bajo el punto q, o null si q cae fuera. Tiene que cubrir lo mismo que
        /// la malla, ni más ni menos: tramos rectos entre muestras, cortados en recto en las dos puntas, y en cada
        /// codo la cuña de fuera que queda entre los dos tramos, hasta medio ancho. Un disco entero en cada muestra
        /// asomaba más allá de la punta y daba por cubierto un borde que en realidad da al agua.
        /// </summary>
        static float? SRibbonHeight(SumergidaWalk walk, Vector3 q)
        {
            List<Vector3> s = walk.Samples;
            float half = walk.Width / 2f;
            float? found = null;
            float best = float.MaxValue;
            for (int i = 0; i < s.Count - 1; i++)
            {
                Vector3 a = s[i], b = s[i + 1];
                float dx = b.x - a.x, dz = b.z - a.z;
                float length2 = dx * dx + dz * dz;
                if (length2 < 1e-8f) continue;
                float t = ((q.x - a.x) * dx + (q.z - a.z) * dz) / length2;
                if (t < 0f || t > 1f) continue;
                float px = a.x + dx * t - q.x, pz = a.z + dz * t - q.z;
                float d = Mathf.Sqrt(px * px + pz * pz);
                if (d < half && d < best) { best = d; found = Mathf.Lerp(a.y, b.y, t); }
            }
            // Codos: la cuña entre el final de un tramo y el principio del siguiente (más allá del uno, antes del otro),
            // hasta el inglete: dentro del ancho de los dos tramos prolongados.
            for (int i = 1; i < s.Count - 1; i++)
            {
                float qx = q.x - s[i].x, qz = q.z - s[i].z;
                float d = Mathf.Sqrt(qx * qx + qz * qz);
                if (d >= half * 1.7f || d >= best) continue;
                float ix = s[i].x - s[i - 1].x, iz = s[i].z - s[i - 1].z, il = Mathf.Sqrt(ix * ix + iz * iz);
                float ox = s[i + 1].x - s[i].x, oz = s[i + 1].z - s[i].z, ol = Mathf.Sqrt(ox * ox + oz * oz);
                if (il < 1e-5f || ol < 1e-5f) continue;
                if (qx * ix + qz * iz <= 0f || qx * ox + qz * oz >= 0f) continue;
                if (Mathf.Abs(qx * iz - qz * ix) / il < half && Mathf.Abs(qx * oz - qz * ox) / ol < half) { best = d; found = s[i].y; }
            }
            return found;
        }

        /// <summary>Dirección en planta (sin la altura), o cero si el vector no tiene largo.</summary>
        static Vector3 SFlat(Vector3 v)
        {
            v.y = 0f;
            return v.sqrMagnitude > 1e-10f ? v.normalized : Vector3.zero;
        }

        static SumergidaArea SAreaAt(Vector3 q)
        {
            foreach (SumergidaArea area in sAreas)
                if (SInside(area, q)) return area;
            return null;
        }

        /// <summary>Altura de lo pisable en un punto del plano, o null si ahí hay agua. Para colocar cosas encima.</summary>
        static float? SWalkHeight(Vector3 q)
        {
            float? found = null;
            foreach (SumergidaWalk walk in sWalks)
            {
                float? h = SRibbonHeight(walk, q);
                if (h != null && (found == null || h > found)) found = h;
            }
            foreach (SumergidaArea area in sAreas)
                if (SInside(area, q) && (found == null || area.Height > found)) found = area.Height;
            return found;
        }

        static Material SumergidaSpecialMaterial(string name, string shaderName, System.Action<Material> setup)
        {
            if (!AssetDatabase.IsValidFolder(SumergidaMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Sumergida");
            string path = $"{SumergidaMaterialFolder}/{name}.mat";
            Shader shader = Shader.Find(shaderName);
            if (shader == null)
            {
                Debug.LogError($"[El Bosque] Aldea Sumergida: no se encontró el shader {shaderName}");
                return null;
            }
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
            setup(material);
            EditorUtility.SetDirty(material);
            return material;
        }

        /// <summary>Agua del lago: turquesa clara por arriba y honda entre las casas, medida en la pintura.</summary>
        static Material SumergidaWaterMaterial() => SumergidaSpecialMaterial("Agua clara del lago", "ElBosque/AguaClara", m =>
        {
            // Medido en la pintura: agua abierta (45, 128, 132), honda o en sombra (30, 100, 112) y crestas
            // (60, 175, 188); aquí van divididos por la luz del sol de la escena, que es cálida.
            // (Subidos un punto tras medir la captura: con el fondo oscuro debajo y el contraste del posprocesado, el agua
            // abierta salía en (32, 88, 95).)
            m.SetColor("_BaseColor", new Color(0.19f, 0.56f, 0.63f));
            m.SetColor("_DeepColor", new Color(0.08f, 0.35f, 0.45f));
            m.SetColor("_RippleColor", new Color(0.21f, 0.645f, 0.77f));
            // Pinceladas claras del agua abierta: (42, 168, 184) en la pintura.
            m.SetColor("_SkyColor", new Color(0.26f, 0.72f, 0.82f));
            m.SetFloat("_Speed", 0.4f);
            m.SetFloat("_Scale", 1f);
            // Deja ver lo hundido hasta 1,6 m de fondo, como la pintura.
            m.SetFloat("_Clarity", 1.6f);
            m.SetFloat("_ShallowAlpha", 0.42f);
            m.SetFloat("_Foam", 0.6f);
            m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent - 10;
            m.SetFloat("_Sparkle", 0.5f);
            m.SetColor("_ShadeColor", new Color(0.5f, 0.66f, 0.7f));
            m.SetFloat("_LightAmount", 0.9f);
        });

        static void BuildSumergidaWater(Transform world)
        {
            // Mucho más allá de lo que ve cualquier cámara: el agua no tiene borde.
            GameObject water = Primitive(PrimitiveType.Plane, "Agua del lago", world, new Vector3(0f, 0f, 20f), new Vector3(44f, 1f, 44f), SumergidaWaterMaterial());
            Object.DestroyImmediate(water.GetComponent<Collider>());
            water.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            // Fondo del lago: lo que se ve bajo el agua donde no hay nada hundido. Su colisión es además la red
            // por si falla una baranda: el gato no cae sin fin, queda de pie con el agua al pecho.
            Box("Fondo del lago", world, new Vector3(0f, -2.2f, 20f), new Vector3(440f, 1f, 440f), Mat("Sumergida fondo del lago", new Color(0.1f, 0.3f, 0.32f)));
            Blocker("Fondo del lago (red)", world, new Vector3(0f, -1.2f, 20f), new Vector3(440f, 1f, 440f));
        }

        static Material SumergidaGuideMaterial(string kind)
        {
            switch (kind)
            {
                case "madera": return Mat("Sumergida guia madera", new Color(0.6f, 0.43f, 0.35f));
                // La senda no tiene pieza: su cinta se ve, con la misma tierra que el terreno le pone debajo.
                case "tierra": return SMat("SendaAldea");
                default: return Mat("Sumergida guia piedra", new Color(0.66f, 0.63f, 0.6f));
            }
        }

        /// <summary>Mallas de pasarelas y plataformas con su colisión, y las barandas invisibles de sus bordes libres.</summary>
        static void BuildSumergidaDecks(Transform world)
        {
            Transform decks = Group("Pisable", world);
            Transform rails = Group("Barandas (colisión)", world);

            foreach (SumergidaWalk walk in sWalks)
            {
                var mb = new MeshBuilder();
                float thickness = walk.Kind == "madera" ? 0.14f : 0.5f;
                Vector3 down = Vector3.down * thickness;
                List<Vector3> s = walk.Samples;
                var left = new List<Vector3>();
                var right = new List<Vector3>();
                for (int i = 0; i < s.Count; i++)
                {
                    // En cada codo el borde va por la bisectriz, alargado lo justo para que los dos tramos conserven su
                    // ancho (a inglete). Con la tangente promediada entre muestras, el borde de dentro de un codo
                    // cerrado retrocedía y dejaba triángulos doblados y de canto en las rampas.
                    Vector3 before = SFlat(s[i] - s[Mathf.Max(i - 1, 0)]), after = SFlat(s[Mathf.Min(i + 1, s.Count - 1)] - s[i]);
                    if (i == 0) before = after;
                    if (i == s.Count - 1) after = before;
                    Vector3 t = (before + after).normalized;
                    Vector3 n = new Vector3(-t.z, 0f, t.x);
                    float miter = walk.Width / 2f / Mathf.Max(0.6f, Vector3.Dot(t, before));
                    left.Add(s[i] + n * miter);
                    right.Add(s[i] - n * miter);
                }
                for (int i = 0; i < s.Count - 1; i++) mb.Box(left[i] + down, left[i + 1] + down, right[i + 1] + down, right[i] + down, thickness);
                GameObject go = SumergidaMeshObject(walk.Name, decks, mb.ToMesh(walk.Name), SumergidaGuideMaterial(walk.Kind));
                go.AddComponent<MeshCollider>().sharedMesh = go.GetComponent<MeshFilter>().sharedMesh;
                go.GetComponent<MeshRenderer>().enabled = !SumergidaHasSurfacePiece(walk.Name, walk.Kind);

                // Barandas de los dos lados y de las dos puntas. Se prueba cada 12 cm: un hueco sin baranda tiene que
                // ser más estrecho que el gato.
                foreach (List<Vector3> edge in new[] { left, right })
                {
                    var run = new List<Vector3>();
                    for (int i = 0; i < s.Count; i++)
                    {
                        for (int half = 0; half < (i < s.Count - 1 ? 2 : 1); half++)
                        {
                            Vector3 p = half == 0 ? edge[i] : (edge[i] + edge[i + 1]) / 2f;
                            Vector3 c = half == 0 ? s[i] : (s[i] + s[i + 1]) / 2f;
                            Vector3 outward = p - c;
                            outward.y = 0f;
                            outward.Normalize();
                            if (!SCovered(p + outward * SRailProbe, c.y, walk)) run.Add(p);
                            else { SRailRun(rails, run); run = new List<Vector3>(); }
                        }
                    }
                    SRailRun(rails, run);
                }
                foreach (int end in new[] { 0, s.Count - 1 })
                {
                    Vector3 away = end == 0 ? s[0] - s[1] : s[s.Count - 1] - s[s.Count - 2];
                    away.y = 0f;
                    away.Normalize();
                    var run = new List<Vector3>();
                    int steps = Mathf.Max(2, Mathf.CeilToInt(walk.Width / (SWalkStep / 2f)));
                    for (int i = 0; i <= steps; i++)
                    {
                        Vector3 p = Vector3.Lerp(left[end], right[end], i / (float)steps);
                        if (!SCovered(p + away * SRailProbe, s[end].y, walk)) run.Add(p);
                        else { SRailRun(rails, run); run = new List<Vector3>(); }
                    }
                    SRailRun(rails, run);
                }
            }

            foreach (SumergidaArea area in sAreas)
            {
                var mb = new MeshBuilder();
                Vector3[] c = area.Corners;
                Vector3 center = Vector3.zero;
                foreach (Vector3 p in c) center += p;
                center /= c.Length;
                // La piedra baja hasta el fondo; la madera es un tablero.
                Vector3 down = Vector3.down * (area.Kind == "madera" ? 0.14f : area.Height + 1.5f);
                int k = mb.Vertices.Count;
                mb.Vertices.Add(center);
                mb.Normals.Add(Vector3.up);
                foreach (Vector3 p in c) { mb.Vertices.Add(p); mb.Normals.Add(Vector3.up); }
                for (int i = 0; i < c.Length; i++)
                {
                    mb.Triangles.Add(k); mb.Triangles.Add(k + 1 + i); mb.Triangles.Add(k + 1 + (i + 1) % c.Length);
                    Vector3 a = c[i], b = c[(i + 1) % c.Length];
                    mb.Face(a + down, b + down, b, a);
                }
                GameObject go = SumergidaMeshObject(area.Name, decks, mb.ToMesh(area.Name), SumergidaGuideMaterial(area.Kind));
                go.AddComponent<MeshCollider>().sharedMesh = go.GetComponent<MeshFilter>().sharedMesh;
                go.GetComponent<MeshRenderer>().enabled = !SumergidaHasSurfacePiece(area.Name, area.Kind);

                var run = new List<Vector3>();
                for (int e = 0; e < c.Length; e++)
                {
                    Vector3 a = c[e], b = c[(e + 1) % c.Length];
                    Vector3 d = (b - a).normalized;
                    Vector3 outward = new Vector3(-d.z, 0f, d.x);
                    int steps = Mathf.Max(1, Mathf.CeilToInt(Vector3.Distance(a, b) / (SWalkStep / 2f)));
                    for (int i = 0; i <= steps; i++)
                    {
                        Vector3 p = Vector3.Lerp(a, b, i / (float)steps);
                        if (!SCovered(p + outward * SRailProbe, area.Height, area)) run.Add(p);
                        else { SRailRun(rails, run); run = new List<Vector3>(); }
                    }
                }
                SRailRun(rails, run);
            }
        }

        // Superficie pisable → pieza del kit que la dibuja. Mientras la pieza no exista se ve la malla guía.
        static readonly Dictionary<string, string> SumergidaSurfacePieces = new Dictionary<string, string>
        {
            ["Muelle"] = "Muelle", ["Huerto del refugio"] = "Refugio_Terrazas", ["Terraza del refugio"] = "Refugio_Terrazas",
            ["Rellano del refugio"] = "Refugio_Terrazas", ["Escalera de la terraza"] = "Refugio_Escaleras",
            ["Plataforma de la compuerta"] = "Plataforma_Compuerta", ["Desembarco de la compuerta"] = "Plataforma_Compuerta",
            ["Rellano de la compuerta"] = "Compuerta", ["Subida al risco"] = "Escalera_Risco", ["Escalera del risco"] = "Escalera_Risco",
            ["Terraza del relojero"] = "Casa_Relojero", ["Costado del relojero"] = "Casa_Relojero",
            ["Escalera central"] = "Escalera_Central", ["Escalera del relojero"] = "Escalera_Relojero",
        };

        static bool SumergidaHasSurfacePiece(string surface, string kind)
        {
            if (SumergidaSurfacePieces.TryGetValue(surface, out string piece)) return HasSumergidaPiece(piece);
            // Las pasarelas de madera se cubren de tablas sueltas en cuanto existe el kit de madera.
            return kind == "madera" && HasSumergidaPiece("Tablon_A");
        }

        /// <summary>Baranda invisible por una fila de puntos del borde: un bloque por cada tramo recto.</summary>
        static void SRailRun(Transform parent, List<Vector3> run)
        {
            int i = 0;
            while (i < run.Count - 1)
            {
                int j = i + 1;
                while (j + 1 < run.Count && SStraight(run, i, j + 1)) j++;
                Vector3 a = run[i], b = run[j];
                Vector3 along = b - a;
                along.y = 0f;
                if (along.sqrMagnitude > 1e-6f)
                {
                    if (i == 0) a -= along.normalized * SRailOverlap;
                    if (j == run.Count - 1) b += along.normalized * SRailOverlap;
                    along = b - a;
                    along.y = 0f;
                    var go = new GameObject("Baranda");
                    go.transform.SetParent(parent, false);
                    go.transform.SetPositionAndRotation((a + b) / 2f + Vector3.up * 0.7f, Quaternion.LookRotation(along.normalized, Vector3.up));
                    var size = new Vector3(0.1f, 1.6f + Mathf.Abs(a.y - b.y), along.magnitude + 0.1f);
                    go.AddComponent<BoxCollider>().size = size;
#pragma warning disable CS0162
                    if (SShowRails)
                    {
                        GameObject seen = Box("Baranda (vista)", go.transform, Vector3.zero, size, Mat("Sumergida guia baranda", new Color(0.9f, 0.15f, 0.1f)));
                        Object.DestroyImmediate(seen.GetComponent<Collider>());
                    }
#pragma warning restore CS0162
                }
                i = j;
            }
        }

        static bool SStraight(List<Vector3> run, int from, int to)
        {
            Vector3 a = run[from], b = run[to];
            Vector3 d = b - a;
            d.y = 0f;
            float length = d.magnitude;
            if (length < 1e-4f) return true;
            d /= length;
            for (int k = from + 1; k < to; k++)
            {
                Vector3 p = run[k] - a;
                if (Mathf.Abs(p.x * d.z - p.z * d.x) > 0.03f) return false;
            }
            return true;
        }

        static GameObject SumergidaMeshObject(string name, Transform parent, Mesh mesh, Material material)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterial = material;
            sumergidaMeshes.Add(mesh);
            return go;
        }

        /// <summary>Guarda las mallas generadas en un solo recurso, para no engordar la escena.</summary>
        static void SaveSumergidaMeshes()
        {
            if (sumergidaMeshes.Count == 0) return;
            if (!AssetDatabase.IsValidFolder(SumergidaModelFolder)) AssetDatabase.CreateFolder(Root + "/Art/Models", "Sumergida");
            AssetDatabase.DeleteAsset(SumergidaMeshPath);
            AssetDatabase.CreateAsset(sumergidaMeshes[0], SumergidaMeshPath);
            for (int i = 1; i < sumergidaMeshes.Count; i++) AssetDatabase.AddObjectToAsset(sumergidaMeshes[i], SumergidaMeshPath);
            AssetDatabase.SaveAssets();
        }
    }
}
