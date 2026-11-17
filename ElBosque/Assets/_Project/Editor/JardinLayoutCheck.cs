using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Comprobación del plano del Jardín Último (como ValdaraLayoutCheck): muestrea las colisiones de la
    /// escena abierta en una rejilla de 0,3 m con la cápsula del gato y calcula, andando desde el punto de
    /// partida, la distancia a cada rincón. Avisa de los que no se alcanzan y de cualquier celda alcanzable
    /// fuera del jardín y de su camino de entrada (una fuga por el límite).
    /// </summary>
    public static class JardinLayoutCheck
    {
        const float Cell = 0.3f, Radius = 0.18f, Height = 0.85f, MaxRise = 0.2f;
        const float MinX = -18f, MaxX = 18f, MinZ = -27f, MaxZ = 24f;
        static readonly int Nx = Mathf.CeilToInt((MaxX - MinX) / Cell), Nz = Mathf.CeilToInt((MaxZ - MinZ) / Cell);

        static float[] floor;
        static bool[] walkable;

        // Rincones a los que hay que poder llegar andando (y la altura a la que se pisa).
        static readonly (string name, Vector3 point)[] Targets =
        {
            ("Arco de entrada", new Vector3(-1.65f, 0f, -9.4f)),
            ("Frente de la fuente", new Vector3(0f, 0f, -4.2f)),
            ("Paseo, lado norte", new Vector3(0f, 0f, 5.5f)),
            ("Escalera del invernadero", new Vector3(-6f, 0.3f, 2.6f)),
            ("Terraza: centro", new Vector3(2.6f, 0.6f, 12f)),
            ("Terraza: ante la Guardiana", new Vector3(5.6f, 0.6f, 13.2f)),
            ("Terraza: estela del fondo", new Vector3(2.8f, 0.6f, 15.6f)),
            ("Alcoba de la dama cierva", new Vector3(-8.2f, 0.36f, -7f)),
            ("Alcoba de la dama coneja", new Vector3(7.8f, 0.36f, -7.5f)),
            ("Santuario de los cristales", new Vector3(3.4f, 0.22f, -8.3f)),
            ("Mirador", new Vector3(10.2f, 0.22f, 5.7f)),
            ("Salida norte", new Vector3(-6.9f, 0f, 17.5f)),
            ("Banco del santuario", new Vector3(1.6f, 0f, -7.6f)),
        };

        [MenuItem("El Bosque/Jardín: comprobar plano")]
        public static void RunFromMenu() => Debug.Log(Run());

        public static string Run()
        {
            if (GameObject.Find("Mundo/Suelo/Paseo de la fuente") == null) return "Abre el Jardín Último antes de comprobar el plano.";
            var report = new StringBuilder("Plano del Jardín Último (rejilla de 0,3 m, cápsula del gato)\n");
            var cat = Object.FindAnyObjectByType<CharacterController>();
            Vector3 spawn = cat.transform.position;
            bool catWas = cat.enabled;
            cat.enabled = false;
            try
            {
                Sample();
                int[] distance = Distances(spawn);
                foreach (var (name, point) in Targets)
                {
                    int k = Nearest(point, 1f, point.y);
                    if (k < 0) report.AppendLine($"  {name}: sin suelo libre cerca de {point}");
                    else if (distance[k] == int.MaxValue) report.AppendLine($"  {name}: NO se alcanza");
                    else report.AppendLine($"  {name}: {Meters(distance[k]):0} m");
                }

                // Fugas: celdas alcanzables fuera del jardín y del camino de entrada.
                var leaks = new List<Vector3>();
                int reachable = 0;
                for (int j = 0; j < Nz; j++)
                    for (int i = 0; i < Nx; i++)
                    {
                        int k = Index(i, j);
                        if (distance[k] == int.MaxValue) continue;
                        reachable++;
                        Vector3 c = Center(i, j);
                        bool road = Mathf.Abs(c.x + 1.65f) < 3.5f && c.z < -9f && c.z > -24f;
                        bool garden = c.z > -11.2f && c.z < 20.4f && Mathf.Abs(c.x) < 14.2f;
                        if (!road && !garden) leaks.Add(c);
                    }
                report.AppendLine($"  Suelo alcanzable: {reachable * Cell * Cell:0} m²");
                report.AppendLine(leaks.Count == 0
                    ? "  Límites: cerrados."
                    : $"  Límites: FUGA, {leaks.Count} celdas fuera; por ejemplo {string.Join(", ", leaks.Take(4).Select(p => $"({p.x:0.0}, {p.z:0.0})"))}");
            }
            finally
            {
                cat.enabled = catWas;
            }
            return report.ToString();
        }

        static int Index(int i, int j) => j * Nx + i;
        static Vector3 Center(int i, int j) => new Vector3(MinX + (i + 0.5f) * Cell, 0f, MinZ + (j + 0.5f) * Cell);

        static void Sample()
        {
            Physics.SyncTransforms();
            floor = new float[Nx * Nz];
            walkable = new bool[Nx * Nz];
            for (int j = 0; j < Nz; j++)
                for (int i = 0; i < Nx; i++)
                {
                    Vector3 c = Center(i, j);
                    int k = Index(i, j);
                    if (!Physics.Raycast(c + Vector3.up * 1.2f, Vector3.down, out RaycastHit hit, 3f, ~0, QueryTriggerInteraction.Ignore) || hit.normal.y < 0.6f)
                        continue;
                    floor[k] = hit.point.y;
                    Vector3 feet = hit.point;
                    walkable[k] = !Physics.CheckCapsule(feet + Vector3.up * (Radius + 0.13f), feet + Vector3.up * (Height - Radius), Radius, ~0, QueryTriggerInteraction.Ignore);
                }
        }

        static int Nearest(Vector3 p, float reach, float height = float.NaN)
        {
            int best = -1;
            float bestDistance = float.MaxValue;
            int ci = Mathf.FloorToInt((p.x - MinX) / Cell), cj = Mathf.FloorToInt((p.z - MinZ) / Cell), r = Mathf.CeilToInt(reach / Cell);
            for (int j = cj - r; j <= cj + r; j++)
                for (int i = ci - r; i <= ci + r; i++)
                {
                    if (i < 0 || j < 0 || i >= Nx || j >= Nz || !walkable[Index(i, j)]) continue;
                    if (!float.IsNaN(height) && Mathf.Abs(floor[Index(i, j)] - height) > 0.12f) continue;
                    float d = new Vector2(Center(i, j).x - p.x, Center(i, j).z - p.z).magnitude;
                    if (d <= reach && d < bestDistance)
                    {
                        bestDistance = d;
                        best = Index(i, j);
                    }
                }
            return best;
        }

        /// <summary>Distancias (en tercios de celda: 3 en recto, 4 en diagonal) desde <paramref name="from"/>.</summary>
        static int[] Distances(Vector3 from)
        {
            var distance = Enumerable.Repeat(int.MaxValue, Nx * Nz).ToArray();
            int start = Nearest(from, 1.5f);
            if (start < 0) return distance;
            var buckets = new List<List<int>> { new List<int> { start } };
            distance[start] = 0;
            for (int d = 0; d < buckets.Count; d++)
                for (int b = 0; b < buckets[d].Count; b++)
                {
                    int k = buckets[d][b];
                    if (distance[k] != d) continue;
                    int i = k % Nx, j = k / Nx;
                    for (int dj = -1; dj <= 1; dj++)
                        for (int di = -1; di <= 1; di++)
                        {
                            if (di == 0 && dj == 0) continue;
                            int ni = i + di, nj = j + dj;
                            if (ni < 0 || nj < 0 || ni >= Nx || nj >= Nz) continue;
                            int n = Index(ni, nj);
                            if (!walkable[n] || Mathf.Abs(floor[n] - floor[k]) > MaxRise) continue;
                            if (di != 0 && dj != 0 && (!walkable[Index(i + di, j)] || !walkable[Index(i, j + dj)])) continue;
                            int nd = d + (di != 0 && dj != 0 ? 4 : 3);
                            if (nd >= distance[n]) continue;
                            distance[n] = nd;
                            while (buckets.Count <= nd) buckets.Add(new List<int>());
                            buckets[nd].Add(n);
                        }
                }
            return distance;
        }

        static float Meters(int steps) => steps * Cell / 3f * 1.02f;
    }
}
