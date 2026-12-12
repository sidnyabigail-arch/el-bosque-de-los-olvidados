using System.Collections.Generic;
using System.Linq;
using System.Text;
using ElBosque.Interaction;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Comprobación del plano de Valdara con la cápsula real del gato (0,85 m de alto, 0,18 m de radio,
    /// escalón de 0,12 m): una rejilla de 0,4 m sobre la escena construida dice dónde se puede estar,
    /// y un recorrido desde la salida dice qué se alcanza y a cuántos metros, en cada estado del mundo
    /// (puente roto o reparado, atajo abierto o cubierto). También lista los tramos de camino tapados.
    /// Es el «room graph + reachability» de la skill de level design, medido sobre la geometría.
    /// Se ejecuta en modo edición con Valdara abierta: «El Bosque/Comprobar plano de Valdara».
    /// </summary>
    public static class ValdaraLayoutCheck
    {
        const float Cell = 0.4f, Radius = 0.18f, Height = 0.85f, MaxRise = 0.3f;
        const float MinX = -50f, MaxX = 46f, MaxZ = 62f;
        static readonly int Nx = Mathf.CeilToInt((MaxX - MinX) / Cell);
        static int Nz;
        static float MinZ => MaxZ - Nz * Cell;

        static float[] floor;
        static bool[] walkable;

        [MenuItem("El Bosque/Comprobar plano de Valdara")]
        public static void RunFromMenu() => Debug.Log(Run());

        public static string Run()
        {
            GameObject world = GameObject.Find("Mundo");
            if (world == null) return "Abre Valdara antes de comprobar el plano.";
            var report = new StringBuilder("Plano de Valdara (rejilla de 0,4 m, cápsula del gato)\n");

            // Los personajes no cuentan como obstáculo del plano.
            var movers = Object.FindObjectsByType<CharacterController>(FindObjectsInactive.Include).Select(c => (Collider)c)
                .Concat(Object.FindObjectsByType<CapsuleCollider>(FindObjectsInactive.Include).Where(c => c.GetComponent<Dialogue.Talker>() != null || c.name == "Pip"))
                .Where(c => c.enabled).ToList();
            foreach (Collider c in movers) c.enabled = false;

            // Las puertas se abren al usarlas: para el plano cuentan como abiertas.
            var doors = Object.FindObjectsByType<Door>(FindObjectsInactive.Include).SelectMany(d => d.GetComponentsInChildren<Collider>()).Where(c => c.enabled).ToList();
            movers.AddRange(doors);
            foreach (Collider c in doors) c.enabled = false;
            Collider gap = Find<Collider>("Hueco del puente (bloqueo)");
            GameObject roots = FindInactive("Raíces sobre la pasarela");
            bool gapWas = gap.enabled, rootsWere = roots.activeSelf;
            try
            {
                Vector3 spawn = Object.FindAnyObjectByType<Player.CatMotor>().transform.position;
                // Incluye el arco del sendero (z = −144) y deja margen si vuelve a alargarse la llegada.
                Nz = Mathf.CeilToInt((MaxZ - Mathf.Min(-150f, spawn.z - 6f)) / Cell);
                report.AppendLine($"Salida del gato {spawn:F1}, rejilla desde z = {MinZ:F1}.");
                var targets = Targets(world.transform);

                gap.enabled = true;
                roots.SetActive(false);
                Sample();
                int[] start = Distances(spawn);
                report.AppendLine("\n· Al llegar (puente A roto):");
                Report(report, start, targets, onlyNames: new[] { "Mora (entrada)", "Tabla 1", "Tabla 2", "Puente A (orilla sur)", "Plaza (llegada)" });

                gap.enabled = false;
                Sample();
                int[] repaired = Distances(spawn);
                report.AppendLine("\n· Puente A reparado, atajo abierto:");
                Report(report, repaired, targets);
                report.AppendLine(BlockedPaths(world.transform));
                report.AppendLine(Interactables(repaired));

                Vector3 plaza = new Vector3(0f, 0f, -7f);
                int[] fromPlaza = Distances(plaza);
                report.AppendLine("\n· Desde la plaza con el atajo abierto:");
                Report(report, fromPlaza, targets, onlyNames: new[] { "Cabaña (puerta)", "Casa de Pip (porche)", "Patio del molino", "Puerta del molino", "Biblioteca (porche)", "Depósito (soporte)", "Pasarela C (soporte)" });

                roots.SetActive(true);
                Sample();
                int[] covered = Distances(plaza);
                report.AppendLine("\n· Desde la plaza con el atajo cubierto de raíces:");
                Report(report, covered, targets, onlyNames: new[] { "Pasarela C (orilla norte)", "Patio del molino", "Puerta del molino", "Biblioteca (porche)", "Depósito (soporte)" });
            }
            finally
            {
                gap.enabled = gapWas;
                roots.SetActive(rootsWere);
                foreach (Collider c in movers) c.enabled = true;
                Physics.SyncTransforms();
            }
            return report.ToString();
        }

        static Dictionary<string, Vector3> Targets(Transform world)
        {
            var entrance = world.Find("Entrada");
            Vector3 Point(string path) => entrance.Find(path).GetComponent<Interactable>().InteractionPoint;
            var t = new Dictionary<string, Vector3>
            {
                ["Mora (entrada)"] = Point("Mora (entrada)/Mora"),
                ["Tabla 1"] = Point("Tabla 1"),
                ["Tabla 2"] = Point("Tabla 2"),
                ["Puente A (orilla sur)"] = new Vector3(-5f, 0f, -33.4f),
                ["Arco (dentro)"] = new Vector3(-5f, 0f, -25f),
                ["Corteza"] = new Vector3(-3.2f, 0f, -16.4f),
                ["Plaza (llegada)"] = new Vector3(0f, 0f, -8f),
                ["Cabaña (puerta)"] = new Vector3(-29.5f, 0f, 2.6f),
                ["Casa de Pip (porche)"] = new Vector3(28.5f, 0f, 1.2f),
                ["Casa comunal (escalinata)"] = new Vector3(0f, 0f, 13.4f),
                ["Pasarela C (soporte)"] = new Vector3(-20.4f, 0f, 35.6f),
                ["Pasarela C (orilla norte)"] = new Vector3(-18f, 0f, 44.4f),
                ["Biblioteca (porche)"] = new Vector3(-42.5f, 0f, 37.3f),
                ["Puente D (oeste)"] = new Vector3(13.6f, 0f, 45.6f),
                ["Depósito (soporte)"] = new Vector3(23.6f, 0f, 43.2f),
                ["Patio del molino"] = new Vector3(-18.5f, 0f, 50.5f),
                ["Puerta del molino"] = new Vector3(-13.3f, 0f, 47f),
                ["Acceso sellado"] = new Vector3(4.5f, 0f, 56.2f),
                ["Sendero del este"] = new Vector3(39.8f, 0f, -5.8f),
                ["Casita de Nara"] = new Vector3(-16.2f, 0f, 19.5f),
            };
            return t;
        }

        // ---------- Rejilla ----------

        static int Index(int i, int j) => j * Nx + i;
        static Vector3 Center(int i, int j) => new Vector3(MinX + (i + 0.5f) * Cell, 0f, MinZ + (j + 0.5f) * Cell);

        static void Sample()
        {
            Physics.SyncTransforms();
            floor = new float[Nx * Nz];
            walkable = new bool[Nx * Nz];
            for (int j = 0; j < Nz; j++)
            {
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
        }

        static int Nearest(Vector3 p, float reach)
        {
            int best = -1;
            float bestDistance = float.MaxValue;
            int ci = Mathf.FloorToInt((p.x - MinX) / Cell), cj = Mathf.FloorToInt((p.z - MinZ) / Cell), r = Mathf.CeilToInt(reach / Cell);
            for (int j = cj - r; j <= cj + r; j++)
                for (int i = ci - r; i <= ci + r; i++)
                {
                    if (i < 0 || j < 0 || i >= Nx || j >= Nz || !walkable[Index(i, j)]) continue;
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
            if (start < 0)
                throw new System.InvalidOperationException($"No hay suelo libre a 1,5 m del origen {from:F2}. Revisa la rejilla antes de medir rutas.");
            var buckets = new List<List<int>> { new List<int> { start } };
            distance[start] = 0;
            for (int d = 0; d < buckets.Count; d++)
            {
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
                            // En diagonal, las dos celdas de al lado también deben estar libres.
                            if (di != 0 && dj != 0 && (!walkable[Index(i + di, j)] || !walkable[Index(i, j + dj)])) continue;
                            int nd = d + (di != 0 && dj != 0 ? 4 : 3);
                            if (nd >= distance[n]) continue;
                            distance[n] = nd;
                            while (buckets.Count <= nd) buckets.Add(new List<int>());
                            buckets[nd].Add(n);
                        }
                }
            }
            return distance;
        }

        static float Meters(int steps) => steps * Cell / 3f * 1.02f;

        static void Report(StringBuilder report, int[] distance, Dictionary<string, Vector3> targets, string[] onlyNames = null)
        {
            foreach (var pair in targets)
            {
                if (onlyNames != null && !onlyNames.Contains(pair.Key)) continue;
                int k = Nearest(pair.Value, 1.2f);
                if (k < 0) report.AppendLine($"  {pair.Key}: sin suelo libre cerca de {pair.Value}");
                else if (distance[k] == int.MaxValue) report.AppendLine($"  {pair.Key}: NO se alcanza");
                else report.AppendLine($"  {pair.Key}: {Meters(distance[k]):0} m (a pie {Meters(distance[k]) / 2.2f:0} s, corriendo {Meters(distance[k]) / 3.8f:0} s)");
            }
        }

        /// <summary>Puntos del eje de los caminos donde el gato no cabe (árboles, vallas o props encima).</summary>
        static string BlockedPaths(Transform world)
        {
            var blocked = new List<Vector3>();
            foreach (Transform strip in world.GetComponentsInChildren<Transform>().Where(t => t.name == "Camino"))
            {
                float length = strip.lossyScale.z - strip.lossyScale.x;
                for (float t = -length / 2f; t <= length / 2f; t += 0.8f)
                {
                    Vector3 p = strip.position + strip.forward * t;
                    if (p.x < MinX || p.x > MaxX || p.z < MinZ || p.z > MaxZ) continue;
                    int i = Mathf.FloorToInt((p.x - MinX) / Cell), j = Mathf.FloorToInt((p.z - MinZ) / Cell);
                    if (!walkable[Index(i, j)] && Nearest(p, 0.6f) < 0 && !blocked.Any(b => (b - p).sqrMagnitude < 4f)) blocked.Add(p);
                }
            }
            return blocked.Count == 0
                ? "  Caminos: ningún tramo tapado."
                : "  Caminos tapados en: " + string.Join(", ", blocked.Select(p => $"({p.x:0.0}, {p.z:0.0})"));
        }

        /// <summary>Interactuables exteriores sin una celda alcanzable a menos de 1,1 m de su punto.</summary>
        static string Interactables(int[] distance)
        {
            var problems = new List<string>();
            int total = 0;
            foreach (Interactable item in Object.FindObjectsByType<Interactable>(FindObjectsInactive.Include))
            {
                Vector3 p = item.InteractionPoint;
                // Lo que está dentro del molino depende de su puerta, su compuerta y su caja: lo prueba P07.
                // Solo cuenta lo que está activo ahora (la marca de la explanada aparece con su variante).
                if (!item.gameObject.activeInHierarchy || IsInsideMill(p) || item is ContextualStep) continue;
                total++;
                int best = int.MaxValue;
                int ci = Mathf.FloorToInt((p.x - MinX) / Cell), cj = Mathf.FloorToInt((p.z - MinZ) / Cell);
                for (int j = cj - 4; j <= cj + 4; j++)
                    for (int i = ci - 4; i <= ci + 4; i++)
                    {
                        if (i < 0 || j < 0 || i >= Nx || j >= Nz) continue;
                        int k = Index(i, j);
                        if (!walkable[k] || distance[k] == int.MaxValue) continue;
                        Vector3 c = Center(i, j);
                        if (new Vector2(c.x - p.x, c.z - p.z).magnitude <= 1.1f + Cell / 2f) best = Mathf.Min(best, distance[k]);
                    }
                if (best == int.MaxValue) problems.Add($"{item.name} ({item.GetType().Name}) en ({p.x:0.0}, {p.z:0.0})");
            }
            return problems.Count == 0
                ? $"  Interactuables exteriores: los {total} se alcanzan."
                : $"  Interactuables exteriores sin alcance ({problems.Count} de {total}): " + string.Join("; ", problems);
        }

        static bool IsInsideMill(Vector3 p)
        {
            Transform mill = GameObject.Find("Mundo/Molino").transform;
            Vector3 local = mill.InverseTransformPoint(p);
            return Mathf.Abs(local.x) < 4f && local.z > 0.1f && local.z < 14.2f;
        }

        static T Find<T>(string name) where T : Component =>
            Object.FindObjectsByType<T>(FindObjectsInactive.Include).First(c => c.name == name);

        static GameObject FindInactive(string name) =>
            Object.FindObjectsByType<Transform>(FindObjectsInactive.Include).First(t => t.name == name).gameObject;
    }
}
