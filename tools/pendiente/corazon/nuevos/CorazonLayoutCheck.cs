using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Comprobación del plano del Corazón Blanco (como SumergidaLayoutCheck: suelo a varias alturas): muestrea las colisiones
    /// de la escena abierta en una rejilla de 0,2 m con la cápsula del gato y calcula, andando desde el punto de partida, la
    /// distancia a cada sitio al que el guion manda al jugador (C12.03–C13.05): la plaza del arco, el antepatio, la arena,
    /// las cuatro zonas seguras, los tres soportes (el S por sus dos lados), el disco del sello, el campanario de Nara, el
    /// refugio del este, el sendero del este y los dos claros de la subida. Anda como el CharacterController del gato (escalón
    /// de 12 cm, rampas hasta 45°). Avisa de los sitios que no se alcanzan (y de hasta dónde se llega) y de las caídas. Con una
    /// ruta guarda el plano en una imagen: verde lo alcanzable (más claro cuanto más alto), naranja el suelo al que no se
    /// llega, rojo oscuro donde el gato no cabe, magenta las caídas; cruces blancas o rojas, los sitios; cian, la partida.
    /// </summary>
    public static class CorazonLayoutCheck
    {
        const float Cell = 0.2f, Radius = 0.18f, Height = 0.85f, StepOffset = 0.12f, SlopeLimit = 45f;
        const float CContrahuellaLocal = SandboxBuilder.CContrahuella;
        const float MinX = -16f, MaxX = 16f, MinZ = -72f, MaxZ = 14f;
        static readonly int Nx = Mathf.CeilToInt((MaxX - MinX) / Cell), Nz = Mathf.CeilToInt((MaxZ - MinZ) / Cell);

        // Hasta Layers suelos por celda (bajo un techo hay más de uno: el paso bajo el arco y lo alto de su copa de raíces, el
        // suelo de un nicho y su techo, el hueco cerrado bajo las gradas y lo alto de ellas). Un nodo es una celda y una capa.
        const int Layers = 4;
        static float[] floor, slope;
        static byte[] layers;
        static bool[] blocked;

        /// <summary>Sitios a los que hay que poder llegar andando: punto del mundo (la y es la altura a la que se pisa).</summary>
        static List<(string name, Vector3 point)> Targets()
        {
            var targets = new List<(string, Vector3)>
            {
                ("Plaza del arco (sitio del gato pintado)", SandboxBuilder.CPx(765f, 887f, SandboxBuilder.CFuera)),
                ("Antepatio", SandboxBuilder.CPx(757f, 735f, SandboxBuilder.CFuera)),
                ("Arena, delante del sello", new Vector3(0f, 0f, -5f)),
                ("Disco del sello", new Vector3(SandboxBuilder.CSello[3].cx, SandboxBuilder.CSello[3].top, SandboxBuilder.CSello[3].cz)),
                ("Campanario de Nara", SandboxBuilder.CPx(345f, 712f, SandboxBuilder.CFuera)),
                ("Delante del refugio del este", SandboxBuilder.CPx(1060f, 715f, SandboxBuilder.CFuera)),
                ("Sendero del este, tramo alto", SandboxBuilder.CPx(1198f, 615f, 0f) + Vector3.up * (SandboxBuilder.CSenderoAlto - 0f)),
                ("Sendero del este, final", SandboxBuilder.CPx(1215f, 470f, 0f) + Vector3.up * SandboxBuilder.CSenderoAlto),
            };
            for (int i = 0; i < SandboxBuilder.CZonas.Length; i++)
                targets.Add(($"Zona segura {SandboxBuilder.CZonas[i].name}", SandboxBuilder.CZonaCentro(i) + Vector3.up * SandboxBuilder.CZonaAlto));
            // Cada soporte se restaura desde el suelo de su nicho (a 0,36 sobre su pie); el S, desde la arena y desde el antepatio.
            for (int i = 0; i < SandboxBuilder.CNichos.Length; i++)
            {
                var n = SandboxBuilder.CNichos[i];
                Quaternion q = Quaternion.Euler(0f, n.giro, 0f);
                Vector3 o = SandboxBuilder.CNichoOrigen(i);
                Vector3 baseAt = new Vector3(o.x, n.h + 3 * SandboxBuilder.CContrahuella, o.z);
                if (n.through)
                {
                    targets.Add(($"{n.name}, lado de la arena", baseAt + q * new Vector3(0f, 0f, 0.75f)));
                    targets.Add(($"{n.name}, lado del antepatio", baseAt + q * new Vector3(0f, 0f, -0.75f)));
                }
                // En A y B el cristal va delante, en (0, 0,56, −0,84) del nicho: se restaura desde la escalera.
                else targets.Add(($"{n.name}, en su escalera", new Vector3(o.x, n.h + CContrahuellaLocal, o.z) + q * new Vector3(0f, 0f, -1.35f)));
            }
            foreach (var (name, x, z, _, h) in SandboxBuilder.CClaros) targets.Add(($"Subida: {name}", new Vector3(x, h, z)));
            targets.Add(("Subida: acceso del Subbosque", new Vector3(0f, -4.0f, -68.5f)));
            return targets;
        }

        [MenuItem("El Bosque/Corazón Blanco: comprobar plano")]
        public static void RunFromMenu() => Debug.Log(Run());

        /// <param name="mapPath">Si se da, guarda ahí el plano en PNG (norte arriba, 5 px por metro).</param>
        public static string Run(string mapPath = null)
        {
            if (GameObject.Find("Mundo/Suelo") == null) return "Abre el Corazón Blanco antes de comprobar el plano.";
            var report = new StringBuilder("Plano del Corazón Blanco (rejilla de 0,2 m, cápsula del gato)\n");
            var cat = Object.FindAnyObjectByType<CharacterController>();
            Vector3 spawn = cat.transform.position;
            bool catWas = cat.enabled;
            cat.enabled = false;
            try
            {
                Sample();
                int[] distance = Distances(spawn);
                var marks = new List<(int node, bool reached)>();
                int missing = 0;
                foreach (var (name, point) in Targets())
                {
                    int k = Nearest(point, 1.2f, point.y);
                    if (k < 0)
                    {
                        missing++;
                        report.AppendLine($"  {name}: sin suelo libre cerca de ({point.x:0.0}, {point.y:0.00}, {point.z:0.0})");
                    }
                    else if (distance[k] == int.MaxValue)
                    {
                        missing++;
                        float best = float.MaxValue;
                        Vector3 last = Vector3.zero;
                        for (int n = 0; n < distance.Length; n++)
                        {
                            if (distance[n] == int.MaxValue) continue;
                            Vector3 c = Center(n / Layers % Nx, n / Layers / Nx);
                            float d = new Vector2(c.x - point.x, c.z - point.z).magnitude;
                            if (d < best) { best = d; last = c + Vector3.up * floor[n]; }
                        }
                        report.AppendLine($"  {name}: NO se alcanza; lo más cerca que se llega es ({last.x:0.0}, {last.y:0.00}, {last.z:0.0}), a {best:0.0} m");
                    }
                    else report.AppendLine($"  {name}: {Meters(distance[k]):0} m");
                    if (k >= 0) marks.Add((k, distance[k] != int.MaxValue));
                }

                // Caídas: desde un suelo alcanzable, ¿puede la cápsula pasar a una celda vecina en la que no hay suelo a su altura
                // (ni nada, o solo algo más bajo que no es parte de lo alcanzable) sin que la pare una pared?
                var drops = new List<int>();
                var reachedCells = new HashSet<int>();
                for (int node = 0; node < distance.Length; node++)
                {
                    if (distance[node] == int.MaxValue) continue;
                    int k = node / Layers, i = k % Nx, j = k / Nx;
                    reachedCells.Add(k);
                    float h = floor[node];
                    Vector3 feet = Center(i, j) + Vector3.up * h;
                    foreach (var (di, dj) in new[] { (1, 0), (-1, 0), (0, 1), (0, -1) })
                    {
                        int ni = i + di, nj = j + dj;
                        if (ni < 0 || nj < 0 || ni >= Nx || nj >= Nz) continue;
                        int n = Index(ni, nj);
                        if (Connected(node, n) >= 0) continue;
                        // Solo es caída si al lado no hay suelo, o solo hay suelo más bajo que no es parte de lo alcanzable. Un
                        // escalón que sube (una grada, una peana) o una pared no lo son.
                        bool lower = layers[n] == 0 && !blocked[n], lowerReached = false;
                        for (int m = 0; m < layers[n]; m++)
                            if (floor[n * Layers + m] < h)
                            {
                                lower = true;
                                if (ReachableNear(n, floor[n * Layers + m], distance)) lowerReached = true;
                            }
                        if (!lower || lowerReached) continue;
                        if (Physics.CapsuleCast(feet + Vector3.up * (Radius + StepOffset + 0.01f), feet + Vector3.up * (Height - Radius), Radius,
                                new Vector3(di, 0f, dj), Cell * 2.2f, ~0, QueryTriggerInteraction.Ignore)) continue;
                        // Medio paso más allá: si a menos de 0,45 m por debajo hay suelo alcanzable, es el canto (achaflanado) de una
                        // grada, una peana o una losa, no una caída.
                        Vector3 probe = feet + new Vector3(di, 0f, dj) * 0.45f + Vector3.up * 0.3f;
                        if (Physics.Raycast(probe, Vector3.down, out RaycastHit below, 3f, ~0, QueryTriggerInteraction.Ignore)
                            && h - below.point.y <= 0.45f)
                        {
                            int land = Nearest(below.point, 0.4f, below.point.y);
                            if (land >= 0 && distance[land] != int.MaxValue) continue;
                        }
                        drops.Add(node);
                        break;
                    }
                }
                report.AppendLine($"  Suelo alcanzable: {reachedCells.Count * Cell * Cell:0} m²");
                report.AppendLine(drops.Count == 0
                    ? "  Bordes: cerrados (ninguna caída)."
                    : $"  Bordes: CAÍDA posible en {drops.Count} celdas; por ejemplo {string.Join(", ", Spread(drops, 14).Select(k => { Vector3 p = Center(k / Layers % Nx, k / Layers / Nx); return $"({p.x:0.0}, {floor[k]:0.00}, {p.z:0.0})"; }))}");
                report.AppendLine(missing == 0 && drops.Count == 0 ? "  RESULTADO: bien." : $"  RESULTADO: {missing} sitios sin alcanzar, {drops.Count} celdas con caída.");
                if (!string.IsNullOrEmpty(mapPath)) report.AppendLine("  Plano: " + SaveMap(mapPath, distance, drops, marks, spawn));
            }
            finally
            {
                cat.enabled = catWas;
            }
            return report.ToString();
        }

        /// <summary>¿Hay suelo alcanzable a esa altura a dos pasos de la celda? Entonces de ahí se sale andando: no es caerse.</summary>
        static bool ReachableNear(int cell, float height, int[] distance)
        {
            int ci = cell % Nx, cj = cell / Nx;
            for (int j = cj - 2; j <= cj + 2; j++)
                for (int i = ci - 2; i <= ci + 2; i++)
                {
                    if (i < 0 || j < 0 || i >= Nx || j >= Nz) continue;
                    int m = Index(i, j);
                    for (int l = 0; l < layers[m]; l++)
                        if (distance[m * Layers + l] != int.MaxValue && Mathf.Abs(floor[m * Layers + l] - height) < 0.15f) return true;
                }
            return false;
        }

        static IEnumerable<int> Spread(List<int> list, int count)
        {
            if (list.Count <= count) return list;
            return Enumerable.Range(0, count).Select(i => list[i * (list.Count - 1) / (count - 1)]);
        }

        static int Index(int i, int j) => j * Nx + i;
        static Vector3 Center(int i, int j) => new Vector3(MinX + (i + 0.5f) * Cell, 0f, MinZ + (j + 0.5f) * Cell);

        /// <summary>Lo que el gato sube de un suelo al vecino: un escalón, más lo que suba la rampa en ese trecho.</summary>
        static float Allowed(int a, int b, float run) => StepOffset + 0.02f + Mathf.Max(slope[a], slope[b]) * run;

        /// <summary>Capa de la celda <paramref name="cell"/> a la que se pasa andando desde el nodo, o −1.</summary>
        static int Connected(int node, int cell, float run = Cell)
        {
            int best = -1;
            float bestGap = float.MaxValue;
            for (int m = 0; m < layers[cell]; m++)
            {
                int other = cell * Layers + m;
                float gap = Mathf.Abs(floor[other] - floor[node]);
                if (gap <= Allowed(node, other, run) && gap < bestGap) { bestGap = gap; best = other; }
            }
            return best;
        }

        static bool Fits(Vector3 cell, float y)
        {
            Vector3 feet = cell + Vector3.up * y;
            return !Physics.CheckCapsule(feet + Vector3.up * (Radius + StepOffset + 0.01f), feet + Vector3.up * (Height - Radius), Radius, ~0, QueryTriggerInteraction.Ignore);
        }

        /// <summary>
        /// Suelos de cada celda: rayos sucesivos hacia abajo (cada uno sale justo por debajo de lo que tocó el anterior, así
        /// cruza también las mallas de una sola pieza). Es suelo lo que no es muy empinado y donde cabe el gato; de dos suelos a
        /// menos de un escalón (una rampa sobre una huella), el de arriba. No cuentan el límite (muros invisibles) ni las cajas
        /// de ocultación (por encima de la cabeza). Una celda con suelo plano pero sin sitio para el gato está bloqueada.
        /// </summary>
        static void Sample()
        {
            Physics.SyncTransforms();
            floor = new float[Nx * Nz * Layers];
            slope = new float[Nx * Nz * Layers];
            layers = new byte[Nx * Nz];
            blocked = new bool[Nx * Nz];
            float minNormal = Mathf.Cos(SlopeLimit * Mathf.Deg2Rad) - 0.01f;
            var candidates = new List<(float y, float slope)>();
            for (int j = 0; j < Nz; j++)
                for (int i = 0; i < Nx; i++)
                {
                    Vector3 c = Center(i, j);
                    int k = Index(i, j);
                    candidates.Clear();
                    bool flat = false;
                    Vector3 origin = c + Vector3.up * 16f;
                    for (int n = 0; n < 8; n++)
                    {
                        if (!Physics.Raycast(origin, Vector3.down, out RaycastHit hit, origin.y + 8f, ~0, QueryTriggerInteraction.Ignore)) break;
                        origin = hit.point + Vector3.down * 0.02f;
                        string name = hit.collider.name;
                        if (name == "Límite" || name == "Ocultación" || hit.normal.y < minNormal) continue;
                        flat = true;
                        if (!Fits(c, hit.point.y)) continue;
                        candidates.Add((hit.point.y, Mathf.Sqrt(Mathf.Max(0f, 1f - hit.normal.y * hit.normal.y)) / hit.normal.y));
                    }
                    candidates.Sort((a, b) => a.y.CompareTo(b.y));
                    for (int n = 0; n < candidates.Count && layers[k] < Layers; n++)
                    {
                        if (n + 1 < candidates.Count && candidates[n + 1].y - candidates[n].y <= StepOffset + 0.02f) continue;
                        int node = k * Layers + layers[k]++;
                        floor[node] = candidates[n].y;
                        slope[node] = candidates[n].slope;
                    }
                    // Suelo plano en el que el gato no cabe: un obstáculo (muro, canto de una tabica, peana). Una celda sin nada o
                    // solo con pendiente fuerte es un barranco.
                    blocked[k] = flat && layers[k] == 0;
                }
        }

        /// <summary>Nodo (celda y capa) más cercano a un punto, con su suelo a menos de 0,25 de la altura dada, o −1.</summary>
        static int Nearest(Vector3 p, float reach, float height)
        {
            int best = -1;
            float bestDistance = float.MaxValue;
            int ci = Mathf.FloorToInt((p.x - MinX) / Cell), cj = Mathf.FloorToInt((p.z - MinZ) / Cell), r = Mathf.CeilToInt(reach / Cell);
            for (int j = cj - r; j <= cj + r; j++)
                for (int i = ci - r; i <= ci + r; i++)
                {
                    if (i < 0 || j < 0 || i >= Nx || j >= Nz) continue;
                    int k = Index(i, j);
                    float d = new Vector2(Center(i, j).x - p.x, Center(i, j).z - p.z).magnitude;
                    if (d > reach || d >= bestDistance) continue;
                    for (int l = 0; l < layers[k]; l++)
                        if (Mathf.Abs(floor[k * Layers + l] - height) <= 0.25f) { bestDistance = d; best = k * Layers + l; break; }
                }
            return best;
        }

        /// <summary>Distancias (en tercios de celda: 3 en recto, 4 en diagonal) desde <paramref name="from"/>, de nodo a nodo.</summary>
        static int[] Distances(Vector3 from)
        {
            var distance = Enumerable.Repeat(int.MaxValue, Nx * Nz * Layers).ToArray();
            int start = Nearest(from, 1.5f, from.y);
            if (start < 0) return distance;
            var buckets = new List<List<int>> { new List<int> { start } };
            distance[start] = 0;
            for (int d = 0; d < buckets.Count; d++)
                for (int b = 0; b < buckets[d].Count; b++)
                {
                    int node = buckets[d][b];
                    if (distance[node] != d) continue;
                    int k = node / Layers, i = k % Nx, j = k / Nx;
                    for (int dj = -1; dj <= 1; dj++)
                        for (int di = -1; di <= 1; di++)
                        {
                            if (di == 0 && dj == 0) continue;
                            int ni = i + di, nj = j + dj;
                            if (ni < 0 || nj < 0 || ni >= Nx || nj >= Nz) continue;
                            bool diagonal = di != 0 && dj != 0;
                            int next = Connected(node, Index(ni, nj), diagonal ? Cell * 1.4142f : Cell);
                            if (next < 0) continue;
                            if (diagonal && (Connected(node, Index(i + di, j)) < 0 || Connected(node, Index(i, j + dj)) < 0)) continue;
                            int nd = d + (diagonal ? 4 : 3);
                            if (nd >= distance[next]) continue;
                            distance[next] = nd;
                            while (buckets.Count <= nd) buckets.Add(new List<int>());
                            buckets[nd].Add(next);
                        }
                }
            return distance;
        }

        static float Meters(int steps) => steps * Cell / 3f * 1.02f;

        static string SaveMap(string path, int[] distance, List<int> drops, List<(int node, bool reached)> marks, Vector3 spawn)
        {
            const int S = 1;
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
                    int reached = -1;
                    for (int l = 0; l < layers[k] && reached < 0; l++)
                        if (distance[k * Layers + l] != int.MaxValue) reached = k * Layers + l;
                    if (reached >= 0)
                    {
                        // De −4 (el final de la subida) a +0,8 (el disco del sello): más claro cuanto más alto.
                        float t = Mathf.InverseLerp(-4f, 0.9f, floor[reached]);
                        color = new Color32((byte)(40 + 150 * t), (byte)(110 + 120 * t), (byte)(40 + 80 * t), 255);
                    }
                    else if (layers[k] > 0) color = new Color32(235, 150, 30, 255);
                    else if (blocked[k]) color = new Color32(120, 30, 30, 255);
                    else color = new Color32(12, 20, 28, 255);
                    Vector3 c = Center(i, j);
                    bool five = Mathf.Abs(c.x - Mathf.Round(c.x / 5f) * 5f) < Cell / 2f || Mathf.Abs(c.z - Mathf.Round(c.z / 5f) * 5f) < Cell / 2f;
                    if (five) color = Color32.Lerp(color, new Color32(255, 255, 255, 255), 0.18f);
                    Paint(i, j, color);
                }
            foreach (int node in drops) Paint(node / Layers % Nx, node / Layers / Nx, new Color32(255, 0, 255, 255));
            foreach (var (node, reached) in marks)
                for (int a = -3; a <= 3; a++)
                {
                    Color32 color = reached ? new Color32(255, 255, 255, 255) : new Color32(255, 40, 40, 255);
                    Paint(node / Layers % Nx + a, node / Layers / Nx, color);
                    Paint(node / Layers % Nx, node / Layers / Nx + a, color);
                }
            int si = Mathf.FloorToInt((spawn.x - MinX) / Cell), sj = Mathf.FloorToInt((spawn.z - MinZ) / Cell);
            for (int a = -2; a <= 2; a++)
                for (int b = -2; b <= 2; b++)
                    if (Mathf.Abs(a) == 2 || Mathf.Abs(b) == 2) Paint(si + a, sj + b, new Color32(0, 255, 255, 255));
            texture.SetPixels32(pixels);
            texture.Apply();
            string full = Path.GetFullPath(Path.IsPathRooted(path) ? path : Path.Combine(Application.dataPath, "..", path));
            File.WriteAllBytes(full, texture.EncodeToPNG());
            Object.DestroyImmediate(texture);
            return $"{full} (x de {MinX:0} a {MaxX:0} m, z de {MinZ:0} a {MaxZ:0} m, {S / Cell:0} px por metro)";
        }
    }
}
