using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Orillas y riscos de la Aldea Sumergida: el terreno que cierra el lago por el norte y el este (riscos de
    /// roca gris azulada), por el oeste (la ribera de la senda) y en las dos esquinas de abajo (peñas). Es una
    /// malla facetada que sale de una función de altura: cuánto se ha entrado desde la orilla y qué risco nace
    /// en ese tramo de orilla. Se adapta a lo pisable: sostiene la senda y las escaleras de piedra, se abre en
    /// trinchera donde la escalera del risco corta la roca y no asoma por encima de pasarelas ni plataformas.
    /// No lleva colisión: lo que se pisa son las cintas de SandboxBuilder.SumergidaSuelo.cs.
    /// </summary>
    public static partial class SandboxBuilder
    {
        // Orilla del lago en el mundo: x, z, altura del risco o del ribazo que nace en ese punto y trecho (m) en
        // el que la gana. Va del sur del oeste hacia el norte, por el norte hacia el este y baja por el este; el
        // lago sigue hacia el sur por debajo del encuadre. Medida sobre la pintura con la cámara del plano.
        static readonly float[] SShore =
        {
            // Peñas de la esquina de abajo a la izquierda y ribera del oeste, con la senda.
            -8.0f, -31f, 1.6f, 2f,
            -8.4f, -17.5f, 1.6f, 1.5f,
            -9.6f, -15.2f, 1.5f, 1.5f,
            -13f, -14.2f, 1.5f, 2f,
            -15.5f, -12f, 1.6f, 2.5f,
            -15.9f, -8f, 1.4f, 3f,
            -15.3f, -5f, 1f, 2.5f,
            -14.6f, -3.6f, 0.75f, 2f,
            -14.7f, -1.5f, 1f, 2.5f,
            -14.4f, 1f, 1.3f, 2.5f,
            -13.3f, 3.4f, 1.6f, 2f,
            // Peñasco bajo el rellano del refugio: cae casi a plomo.
            -12.6f, 5f, 1.8f, 0.6f,
            -11f, 5.55f, 1.8f, 0.5f,
            -9.4f, 6f, 1.8f, 0.5f,
            // Muros del huerto y de la terraza (son piezas de piedra: el terreno queda detrás y debajo).
            -9f, 7.3f, 1.8f, 1f,
            -6.2f, 8.4f, 1.8f, 1f,
            -6.35f, 11.3f, 2.3f, 1f,
            -7.4f, 16.2f, 2.6f, 1.2f,
            // Risco del norte, detrás de los acueductos y de la torre.
            -7f, 17.6f, 3f, 2f,
            -7.9f, 21f, 8f, 2.2f,
            -6.5f, 23.6f, 11f, 2.4f,
            -2f, 24.6f, 11.5f, 2.4f,
            3f, 23.6f, 11f, 2.4f,
            5.5f, 20.5f, 10.5f, 2.2f,
            6.2f, 15f, 10f, 2f,
            // Detrás de la casa del relojero y cara oeste del macizo del este, por donde baja la subida.
            7.6f, 12.6f, 9.5f, 1.8f,
            9.8f, 11.9f, 9.5f, 1.8f,
            11.1f, 10f, 9f, 1.6f,
            11.5f, 7f, 9f, 1.6f,
            11.1f, 5f, 9f, 1.6f,
            10.25f, 2.6f, 8.5f, 1.5f,
            10.2f, 0.25f, 8f, 1.3f,
            // Detrás y a la derecha de la compuerta.
            12.1f, -0.85f, 8.5f, 1.3f,
            14.85f, -2.45f, 8.5f, 1.3f,
            15f, -3.1f, 7.5f, 1.4f,
            13.5f, -5.75f, 6.5f, 1.6f,
            // Orilla del este y peñas de la esquina de abajo a la derecha.
            13.2f, -6.9f, 6f, 2f,
            12.5f, -9f, 5f, 2f,
            13.2f, -12f, 4f, 2f,
            11.2f, -14f, 2f, 1.6f,
            8.6f, -15.2f, 1.7f, 1.5f,
            6.6f, -16.6f, 1.6f, 1.5f,
            6f, -31f, 1.6f, 2f,
        };

        const float STerrainCell = 0.9f, STerrainMinX = -46f, STerrainMaxX = 44f, STerrainMinZ = -30f, STerrainMaxZ = 48f;
        const float SLakeBed = -1.2f;

        static bool SInLake(float x, float z)
        {
            bool inside = false;
            int n = SShore.Length / 4;
            for (int i = 0, j = n - 1; i < n; j = i++)
            {
                float xi = SShore[4 * i], zi = SShore[4 * i + 1], xj = SShore[4 * j], zj = SShore[4 * j + 1];
                if ((zi > z) != (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) inside = !inside;
            }
            return inside;
        }

        /// <summary>Distancia a la orilla y, del punto de orilla más cercano, la altura del risco y su trecho.</summary>
        static float SShoreDistance(float x, float z, out float top, out float run)
        {
            float best = float.MaxValue;
            top = 2f;
            run = 2f;
            int n = SShore.Length / 4;
            // El último tramo (el que cierra por el sur) no es orilla: el lago sigue.
            for (int i = 0; i < n - 1; i++)
            {
                float ax = SShore[4 * i], az = SShore[4 * i + 1], bx = SShore[4 * i + 4], bz = SShore[4 * i + 5];
                float dx = bx - ax, dz = bz - az;
                float t = Mathf.Clamp01(((x - ax) * dx + (z - az) * dz) / Mathf.Max(dx * dx + dz * dz, 1e-6f));
                float px = ax + dx * t - x, pz = az + dz * t - z;
                float d = px * px + pz * pz;
                if (d >= best) continue;
                best = d;
                top = Mathf.Lerp(SShore[4 * i + 2], SShore[4 * i + 6], t);
                run = Mathf.Lerp(SShore[4 * i + 3], SShore[4 * i + 7], t);
            }
            return Mathf.Sqrt(best);
        }

        /// <summary>Altura del terreno sin contar caminos ni plataformas. Dentro del lago, el fondo.</summary>
        static float SNaturalHeight(float x, float z)
        {
            if (SInLake(x, z)) return SLakeBed;
            float d = SShoreDistance(x, z, out float top, out float run);
            bool cliff = top > 4f;
            float rise = 1f - Mathf.Pow(1f - Mathf.Clamp01(d / run), 2.4f);
            float h = -0.7f + (top + 0.7f) * rise;
            // Tierra adentro: el risco sigue ganando algo; la ribera sube en loma hacia los árboles.
            float inland = Mathf.Max(0f, d - run);
            h += cliff ? Mathf.Min(inland * 0.14f, 3f) : Mathf.Min(inland * 0.22f, 4.5f);
            // Repisas: los riscos pintados suben a saltos, con hierba en cada rellano.
            if (cliff)
            {
                const float step = 1.9f;
                float ledge = Mathf.Round(h / step) * step;
                h = Mathf.Lerp(h, ledge, 0.55f * Mathf.Clamp01(d / 0.8f));
            }
            float big = Mathf.PerlinNoise(x * 0.16f + 31.7f, z * 0.16f + 12.3f) - 0.5f;
            float small = Mathf.PerlinNoise(x * 0.55f + 5.1f, z * 0.55f + 77.7f) - 0.5f;
            h += (big * 1.7f + small * 0.55f) * Mathf.Clamp01(d / 1.5f) * Mathf.Clamp(top / 6f, 0.25f, 1.3f);
            // Lo que queda entre la cámara y la aldea no levanta: peñas bajas, que no tapen el muelle.
            float foreground = Mathf.InverseLerp(-11f, -16f, z);
            if (foreground > 0f) h = Mathf.Lerp(h, Mathf.Min(h, 1.7f + small * 0.8f), foreground);
            return h;
        }

        /// <summary>Distancia en planta al eje de una pasarela y altura de la pasarela en el punto más cercano.</summary>
        static float SRibbonDistance(SumergidaWalk walk, float x, float z, out float height)
        {
            List<Vector3> s = walk.Samples;
            float best = float.MaxValue;
            height = s[0].y;
            for (int i = 0; i < s.Count - 1; i++)
            {
                Vector3 a = s[i], b = s[i + 1];
                float dx = b.x - a.x, dz = b.z - a.z;
                float t = Mathf.Clamp01(((x - a.x) * dx + (z - a.z) * dz) / Mathf.Max(dx * dx + dz * dz, 1e-8f));
                float px = a.x + dx * t - x, pz = a.z + dz * t - z;
                float d = px * px + pz * pz;
                if (d >= best) continue;
                best = d;
                height = Mathf.Lerp(a.y, b.y, t);
            }
            return Mathf.Sqrt(best);
        }

        /// <summary>
        /// Altura del suelo: el terreno natural, llevado a la altura de la senda y de las escaleras de piedra donde
        /// pasan (con la roca abriéndose a los lados), y rebajado donde asomaría por una pasarela o una plataforma.
        /// </summary>
        static float SGround(float x, float z) => SGround(x, z, out _);

        static float SGround(float x, float z, out bool path)
        {
            path = false;
            float h = SNaturalHeight(x, z);
            if (h <= SLakeBed + 0.01f) return h;
            foreach (SumergidaWalk walk in sWalks)
            {
                float d = SRibbonDistance(walk, x, z, out float at);
                float half = walk.Width / 2f;
                if (walk.Kind == "madera")
                {
                    if (d < half + 0.5f) h = Mathf.Min(h, at - 0.6f);
                    continue;
                }
                if (d > half + 1.8f) continue;
                float blend = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(half + 1.8f, half + 0.3f, d));
                // Hacia arriba, la roca se abre en talud; hacia abajo, sube en zócalo hasta el camino.
                h = Mathf.Lerp(h, at - 0.07f, blend);
                if (walk.Kind == "tierra" && d < half + 0.15f) path = true;
            }
            var q = new Vector3(x, 0f, z);
            foreach (SumergidaArea area in sAreas)
                if (SInside(area, q)) h = Mathf.Min(h, area.Height - 0.2f);
            return h;
        }

        // Materiales del terreno, por orden de submalla.
        static readonly string[] STerrainMaterials = { "HierbaAldea", "RiscoAldea", "RiscoAldeaClaro", "RiscoAldeaSombra", "SendaAldea", "HierbaAldeaOscura" };

        static void BuildSumergidaTerrain(Transform world)
        {
            int nx = Mathf.CeilToInt((STerrainMaxX - STerrainMinX) / STerrainCell), nz = Mathf.CeilToInt((STerrainMaxZ - STerrainMinZ) / STerrainCell);
            var grid = new Vector3[nx + 1, nz + 1];
            var onPath = new bool[nx + 1, nz + 1];
            var random = new System.Random(8191);
            for (int j = 0; j <= nz; j++)
                for (int i = 0; i <= nx; i++)
                {
                    // Los vértices se mueven de su sitio en la rejilla: las facetas salen irregulares.
                    float x = STerrainMinX + (i + ((float)random.NextDouble() - 0.5f) * 0.6f) * STerrainCell;
                    float z = STerrainMinZ + (j + ((float)random.NextDouble() - 0.5f) * 0.6f) * STerrainCell;
                    grid[i, j] = new Vector3(x, SGround(x, z, out onPath[i, j]), z);
                }

            var vertices = new List<Vector3>();
            var normals = new List<Vector3>();
            var triangles = new List<int>[STerrainMaterials.Length];
            for (int m = 0; m < triangles.Length; m++) triangles[m] = new List<int>();

            void Triangle(Vector3 a, Vector3 b, Vector3 c, bool path)
            {
                Vector3 n = Vector3.Cross(b - a, c - a).normalized;
                Vector3 center = (a + b + c) / 3f;
                // Hierba arriba, donde se puede estar de pie; roca clara en los planos tendidos, roca en las caras y
                // roca oscura en lo más a plomo y en los entrantes.
                int material;
                if (path && n.y > 0.75f) material = 4;
                else if (n.y > 0.7f && center.y > 0.2f) material = Mathf.PerlinNoise(center.x * 0.13f + 9.1f, center.z * 0.13f + 4.7f) > 0.52f ? 5 : 0;
                else if (n.y > 0.5f) material = 2;
                else if (n.y < 0.28f && Mathf.PerlinNoise(center.x * 0.4f + 3.3f, center.z * 0.4f + center.y * 0.3f) > 0.52f) material = 3;
                else material = 1;
                int k = vertices.Count;
                vertices.Add(a); vertices.Add(b); vertices.Add(c);
                normals.Add(n); normals.Add(n); normals.Add(n);
                triangles[material].Add(k); triangles[material].Add(k + 1); triangles[material].Add(k + 2);
            }

            for (int j = 0; j < nz; j++)
                for (int i = 0; i < nx; i++)
                {
                    Vector3 a = grid[i, j], b = grid[i + 1, j], c = grid[i + 1, j + 1], d = grid[i, j + 1];
                    // Las celdas que caen enteras en el lago no llevan terreno: ahí está el fondo.
                    if (a.y <= SLakeBed + 0.01f && b.y <= SLakeBed + 0.01f && c.y <= SLakeBed + 0.01f && d.y <= SLakeBed + 0.01f) continue;
                    bool path = onPath[i, j] && onPath[i + 1, j] && onPath[i + 1, j + 1] && onPath[i, j + 1];
                    // Se parte por la diagonal que menos desnivel salva: las facetas siguen el relieve.
                    if (Mathf.Abs(a.y - c.y) <= Mathf.Abs(b.y - d.y))
                    {
                        Triangle(a, d, c, path);
                        Triangle(a, c, b, path);
                    }
                    else
                    {
                        Triangle(a, d, b, path);
                        Triangle(b, d, c, path);
                    }
                }

            var mesh = new Mesh { name = "Orillas y riscos", indexFormat = IndexFormat.UInt32 };
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.subMeshCount = triangles.Length;
            for (int m = 0; m < triangles.Length; m++) mesh.SetTriangles(triangles[m], m);
            mesh.RecalculateBounds();

            var go = new GameObject("Orillas y riscos");
            go.transform.SetParent(world, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var materials = new Material[STerrainMaterials.Length];
            for (int m = 0; m < materials.Length; m++) materials[m] = SMat(STerrainMaterials[m]);
            go.AddComponent<MeshRenderer>().sharedMaterials = materials;
            sumergidaMeshes.Add(mesh);
        }
    }
}
