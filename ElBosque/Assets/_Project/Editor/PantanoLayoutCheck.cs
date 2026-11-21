using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Comprobación del plano de el Pantano del Olvido (como JardinLayoutCheck, pero para pasarelas a varias alturas
    /// sobre el agua): muestrea las colisiones de la escena abierta en una rejilla de 0,2 m con la cápsula del
    /// gato y calcula, andando desde el punto de partida, la distancia a cada sitio al que el juego manda al
    /// jugador. Anda como el CharacterController del gato: sube un escalón de 12 cm y rampas de hasta 45°.
    /// Avisa de los sitios que no se alcanzan (y dice hasta dónde se llega) y de las caídas: celdas alcanzables
    /// desde las que la cápsula puede salirse al agua, o a un suelo más bajo del que no se vuelve, sin que una
    /// baranda la pare. Con una ruta, guarda además el plano en una imagen para ver dónde se corta el camino.
    /// </summary>
    public static class PantanoLayoutCheck
    {
        const float Cell = 0.2f, Radius = 0.18f, Height = 0.85f, StepOffset = 0.12f, SlopeLimit = 45f;
        const float Unit = SandboxBuilder.PantanoMetersPerUnit;
        const float MinX = -21f * Unit, MaxX = 20f * Unit, MinZ = -20f * Unit, MaxZ = 20f * Unit;
        static readonly int Nx = Mathf.CeilToInt((MaxX - MinX) / Cell), Nz = Mathf.CeilToInt((MaxZ - MinZ) / Cell);

        static float[] floor, slope;
        static bool[] walkable;

        // Sitios a los que hay que poder llegar andando: píxel de la pintura y altura a la que se pisa.
        static readonly (string name, float px, float py, float h)[] Targets =
        {
            ("Gato, entrada",395,862,0), ("Caseta del té",466,566,0),
            ("Coro, mosaico",600,169,.48f), ("Coro, peldaño intermedio",638,249,.17f),
            ("Coro, pie de la escalera",651,272,0),
            ("Laboratorio, rellano",1140,321,.42f), ("Laboratorio, puerta",1180,266,.94f),
            ("Tocón, pasarela de observación",920,480,0), ("Pabellón del este",1448,508,0),
            ("Taller y grúa",991,688,0), ("Estribo occidental",821,686,0),
            ("Estribo oriental",923,691,0), ("Salida del río",1351,810,0),
        };

        [MenuItem("El Bosque/Pantano del Olvido: comprobar plano")]
        public static void RunFromMenu() => Debug.Log(Run());

        /// <param name="mapPath">Si se da, guarda ahí el plano en PNG (norte arriba, 4 px por celda).</param>
        public static string Run(string mapPath = null)
        {
            if (GameObject.Find("Mundo/Agua principal") == null || GameObject.Find("Mundo/Pisable") == null) return "Abre el Pantano del Olvido antes de comprobar el plano.";
            var report = new StringBuilder("Plano del Pantano del Olvido (rejilla de 0,2 m, cápsula del gato)\n");
            var cat = Object.FindAnyObjectByType<CharacterController>();
            Vector3 spawn = cat.transform.position;
            bool catWas = cat.enabled;
            cat.enabled = false;
            try
            {
                Sample();
                int[] distance = Distances(spawn);
                var marks = new List<(int cell, bool reached)>();
                int missing = 0;
                foreach (var (name, px, py, h) in Targets)
                {
                    Vector3 point = SandboxBuilder.PantanoPx(px, py, h);
                    int k = Nearest(point, 1f, point.y);
                    if (k < 0)
                    {
                        missing++;
                        report.AppendLine($"  {name}: sin suelo libre cerca de {point}");
                    }
                    else if (distance[k] == int.MaxValue)
                    {
                        missing++;
                        // Hasta dónde se llega: la celda alcanzable más próxima dice dónde se corta el camino.
                        float best = float.MaxValue;
                        Vector3 last = Vector3.zero;
                        for (int n = 0; n < distance.Length; n++)
                        {
                            if (distance[n] == int.MaxValue) continue;
                            Vector3 c = Center(n % Nx, n / Nx);
                            float d = new Vector2(c.x - point.x, c.z - point.z).magnitude;
                            if (d < best) { best = d; last = c + Vector3.up * floor[n]; }
                        }
                        report.AppendLine($"  {name}: NO se alcanza; lo más cerca que se llega es ({last.x:0.0}, {last.y:0.0}, {last.z:0.0}), a {best:0.0} m de {point}");
                    }
                    else report.AppendLine($"  {name}: {Meters(distance[k]):0} m");
                    if (k >= 0) marks.Add((k, distance[k] != int.MaxValue));
                }

                // Caídas: desde una celda alcanzable, ¿puede la cápsula pasar a una vecina que no tiene suelo, que es
                // el agua o que queda más baja de lo que se sube andando y no es parte de lo alcanzable?
                var drops = new List<int>();
                int reachable = 0;
                for (int j = 0; j < Nz; j++)
                    for (int i = 0; i < Nx; i++)
                    {
                        int k = Index(i, j);
                        if (distance[k] == int.MaxValue) continue;
                        reachable++;
                        Vector3 feet = Center(i, j) + Vector3.up * floor[k];
                        foreach (var (di, dj) in new[] { (1, 0), (-1, 0), (0, 1), (0, -1) })
                        {
                            int ni = i + di, nj = j + dj;
                            if (ni < 0 || nj < 0 || ni >= Nx || nj >= Nz) continue;
                            int n = Index(ni, nj);
                            bool nothing = float.IsNaN(floor[n]);
                            bool lower = !nothing && floor[n] < floor[k] - Allowed(k, n, Cell);
                            if (!nothing && !lower) continue;
                            // Bajar a un suelo por el que también se anda (del costado de una escalera al huerto) no es caerse.
                            if (lower && floor[n] > -.20f && ReachableNear(n, distance)) continue;
                            if (!Physics.CapsuleCast(feet + Vector3.up * (Radius + StepOffset + 0.01f), feet + Vector3.up * (Height - Radius), Radius,
                                    new Vector3(di, 0f, dj), Cell * 2.2f, ~0, QueryTriggerInteraction.Ignore))
                            {
                                drops.Add(k);
                                break;
                            }
                        }
                    }
                report.AppendLine($"  Suelo alcanzable: {reachable * Cell * Cell:0} m²");
                report.AppendLine(drops.Count == 0
                    ? "  Bordes: cerrados (ninguna caída al agua)."
                    : $"  Bordes: CAÍDA posible en {drops.Count} celdas; por ejemplo {string.Join(", ", Spread(drops, 6).Select(k => { Vector3 p = Center(k % Nx, k / Nx); return $"({p.x:0.0}, {floor[k]:0.0}, {p.z:0.0})"; }))}");
                report.AppendLine(missing == 0 && drops.Count == 0 ? "  RESULTADO: bien." : $"  RESULTADO: {missing} sitios sin alcanzar, {drops.Count} celdas con caída.");
                if (!string.IsNullOrEmpty(mapPath)) report.AppendLine("  Plano: " + SaveMap(mapPath, distance, drops, marks, spawn));
            }
            finally
            {
                cat.enabled = catWas;
            }
            return report.ToString();
        }

        /// <summary>¿Hay suelo alcanzable a la altura de esa celda a dos pasos de ella? Entonces de ahí se sale andando.</summary>
        static bool ReachableNear(int cell, int[] distance)
        {
            int ci = cell % Nx, cj = cell / Nx;
            for (int j = cj - 2; j <= cj + 2; j++)
                for (int i = ci - 2; i <= ci + 2; i++)
                {
                    if (i < 0 || j < 0 || i >= Nx || j >= Nz) continue;
                    int m = Index(i, j);
                    if (distance[m] != int.MaxValue && Mathf.Abs(floor[m] - floor[cell]) < 0.15f) return true;
                }
            return false;
        }

        /// <summary>Unos cuantos elementos repartidos por toda la lista, no solo los primeros.</summary>
        static IEnumerable<int> Spread(List<int> list, int count)
        {
            if (list.Count <= count) return list;
            return Enumerable.Range(0, count).Select(i => list[i * (list.Count - 1) / (count - 1)]);
        }

        static int Index(int i, int j) => j * Nx + i;
        static Vector3 Center(int i, int j) => new Vector3(MinX + (i + 0.5f) * Cell, 0f, MinZ + (j + 0.5f) * Cell);

        /// <summary>Lo que el gato sube de una celda a la vecina: un escalón, más lo que suba la rampa en ese trecho.</summary>
        static float Allowed(int a, int b, float run) => StepOffset + 0.02f + Mathf.Max(slope[a], slope[b]) * run;

        static void Sample()
        {
            Physics.SyncTransforms();
            floor = new float[Nx * Nz];
            slope = new float[Nx * Nz];
            walkable = new bool[Nx * Nz];
            float minNormal = Mathf.Cos(SlopeLimit * Mathf.Deg2Rad) - 0.01f;
            var hits = new RaycastHit[16];
            for (int j = 0; j < Nz; j++)
                for (int i = 0; i < Nx; i++)
                {
                    Vector3 c = Center(i, j);
                    int k = Index(i, j);
                    floor[k] = float.NaN;
                    // Desde lo alto: el suelo es lo primero que se encuentra, sin contar las barandas (son tabiques
                    // invisibles, no suelo), las cajas de ocultación de copas y tejados (quedan por encima de la cabeza
                    // del gato) ni lo que esté demasiado empinado para andar.
                    int count = Physics.RaycastNonAlloc(c + Vector3.up * 16f, Vector3.down, hits, 18.5f, ~0, QueryTriggerInteraction.Ignore);
                    float best = float.MaxValue;
                    for (int h = 0; h < count; h++)
                    {
                        if (hits[h].distance >= best || hits[h].collider.name == "Baranda" || hits[h].collider.name == "Ocultación") continue;
                        best = hits[h].distance;
                        if (hits[h].normal.y < minNormal) { floor[k] = float.NaN; continue; }
                        floor[k] = hits[h].point.y;
                        slope[k] = Mathf.Sqrt(Mathf.Max(0f, 1f - hits[h].normal.y * hits[h].normal.y)) / hits[h].normal.y;
                    }
                    if (float.IsNaN(floor[k])) continue;
                    Vector3 feet = c + Vector3.up * floor[k];
                    walkable[k] = !Physics.CheckCapsule(feet + Vector3.up * (Radius + StepOffset + 0.01f), feet + Vector3.up * (Height - Radius), Radius, ~0, QueryTriggerInteraction.Ignore);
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
                            bool diagonal = di != 0 && dj != 0;
                            if (!walkable[n] || Mathf.Abs(floor[n] - floor[k]) > Allowed(k, n, diagonal ? Cell * 1.4142f : Cell)) continue;
                            if (diagonal && (!walkable[Index(i + di, j)] || !walkable[Index(i, j + dj)])) continue;
                            int nd = d + (diagonal ? 4 : 3);
                            if (nd >= distance[n]) continue;
                            distance[n] = nd;
                            while (buckets.Count <= nd) buckets.Add(new List<int>());
                            buckets[nd].Add(n);
                        }
                }
            return distance;
        }

        static float Meters(int steps) => steps * Cell / 3f * 1.02f;

        /// <summary>
        /// Plano en PNG, norte arriba. Verde: se llega andando (más claro cuanto más alto). Naranja: suelo libre al
        /// que no se llega. Rojo oscuro: suelo donde el gato no cabe (baranda, muro). Azul: agua. Magenta: caída
        /// posible. Cruz blanca o roja: sitio obligatorio alcanzado o no. Cian: punto de partida.
        /// </summary>
        static string SaveMap(string path, int[] distance, List<int> drops, List<(int cell, bool reached)> marks, Vector3 spawn)
        {
            const int S = 4;
            var texture = new Texture2D(Nx * S, Nz * S, TextureFormat.RGB24, false);
            var pixels = new Color32[Nx * S * Nz * S];
            void Paint(int i, int j, Color32 color)
            {
                if (i < 0 || j < 0 || i >= Nx || j >= Nz) return;
                for (int y = 0; y < S; y++)
                    for (int x = 0; x < S; x++)
                        pixels[(j * S + y) * Nx * S + i * S + x] = color;
            }
            for (int j = 0; j < Nz; j++)
                for (int i = 0; i < Nx; i++)
                {
                    int k = Index(i, j);
                    Color32 color;
                    if (float.IsNaN(floor[k])) color = new Color32(12, 20, 28, 255);
                    else if (floor[k] < -0.25f) color = new Color32(22, 62, 78, 255);
                    else if (!walkable[k]) color = new Color32(120, 30, 30, 255);
                    else if (distance[k] == int.MaxValue) color = new Color32(235, 150, 30, 255);
                    else
                    {
                        byte light = (byte)Mathf.Clamp(60f + floor[k] * 20f, 0f, 235f);
                        color = new Color32(light, (byte)Mathf.Clamp(150f + floor[k] * 12f, 0f, 255f), (byte)(light * 0.6f), 255);
                    }
                    // Rejilla de metros.
                    Vector3 c = Center(i, j);
                    if (Mathf.Abs(c.x - Mathf.Round(c.x)) < Cell / 2f || Mathf.Abs(c.z - Mathf.Round(c.z)) < Cell / 2f)
                        color = Color32.Lerp(color, new Color32(255, 255, 255, 255), Mathf.Abs(Mathf.Round(c.x)) % 5f < 0.5f && Mathf.Abs(c.x - Mathf.Round(c.x)) < Cell / 2f
                            || Mathf.Abs(Mathf.Round(c.z)) % 5f < 0.5f && Mathf.Abs(c.z - Mathf.Round(c.z)) < Cell / 2f ? 0.22f : 0.07f);
                    Paint(i, j, color);
                }
            foreach (int k in drops) Paint(k % Nx, k / Nx, new Color32(255, 0, 255, 255));
            foreach (var (cell, reached) in marks)
                for (int a = -3; a <= 3; a++)
                {
                    Color32 color = reached ? new Color32(255, 255, 255, 255) : new Color32(255, 40, 40, 255);
                    Paint(cell % Nx + a, cell / Nx, color);
                    Paint(cell % Nx, cell / Nx + a, color);
                }
            int si = Mathf.FloorToInt((spawn.x - MinX) / Cell), sj = Mathf.FloorToInt((spawn.z - MinZ) / Cell);
            for (int a = -2; a <= 2; a++)
                for (int b = -2; b <= 2; b++)
                    if (Mathf.Abs(a) == 2 || Mathf.Abs(b) == 2) Paint(si + a, sj + b, new Color32(0, 255, 255, 255));
            texture.SetPixels32(pixels);
            texture.Apply();
            File.WriteAllBytes(path, texture.EncodeToPNG());
            Object.DestroyImmediate(texture);
            return $"{path} (x de {MinX:0} a {MaxX:0} m, z de {MinZ:0} a {MaxZ:0} m, {S / Cell:0} px por metro)";
        }
    }
}
