using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>Comprueba la cápsula del gato en los dos bucles y confirma que el agua no sea un atajo caminable.</summary>
    public static class PantanoLayoutCheck
    {
        const float Cell = 0.3f, Radius = 0.18f, Height = 0.85f, MaxRise = 0.3f;
        const float MinX = -11f, MaxX = 10f, MinZ = -12f, MaxZ = 20f;
        static readonly int Nx = Mathf.CeilToInt((MaxX - MinX) / Cell), Nz = Mathf.CeilToInt((MaxZ - MinZ) / Cell);
        static float[] floor;
        static bool[] walkable;
        static readonly (string name, Vector3 point)[] Targets =
        {
            ("Entrada oeste", new Vector3(-3.3f, 0f, -8.4f)), ("Refugio", new Vector3(-3.5f, 0f, 0f)),
            ("Tocón central", new Vector3(0f, 0f, 0f)), ("Coro del Lodo", new Vector3(-2.6f, 0f, 15f)),
            ("Laboratorio", new Vector3(4.9f, 0.55f, 9.7f)), ("Conexión 1", new Vector3(2.9f, 0.55f, 7.1f)),
            ("Conexión 2", new Vector3(4.9f, 0.55f, 7.1f)), ("Conexión 3", new Vector3(6.9f, 0.55f, 7.1f)),
            ("Taller", new Vector3(1.8f, 0f, -3.9f)), ("Puente roto", new Vector3(3.2f, 0f, -6f)),
            ("Salida del río", new Vector3(4.6f, 0f, -8.8f)),
        };

        [MenuItem("El Bosque/Pantano: comprobar plano")]
        public static void RunFromMenu() => Debug.Log(Run());

        public static string Run()
        {
            if (GameObject.Find("Mundo/Agua principal") == null) return "Abre el Pantano del Olvido antes de comprobarlo.";
            var cat = Object.FindAnyObjectByType<CharacterController>();
            var controllers = Object.FindObjectsByType<CharacterController>(FindObjectsInactive.Include);
            var savedStates = controllers.Select(c => (controller: c, enabled: c.enabled)).ToArray();
            foreach (var controller in controllers) controller.enabled = false;
            try
            {
                Sample();
                int[] distance = Distances(cat != null ? cat.transform.position : new Vector3(-3.3f, 0f, -8.4f));
                var report = new StringBuilder("Plano del Pantano del Olvido (rejilla de 0,3 m, cápsula del gato)\n");
                foreach (var (name, point) in Targets)
                {
                    int k = Nearest(point, 1.1f, point.y);
                    report.AppendLine(k < 0 ? $"  {name}: sin suelo libre cerca de {point}" : distance[k] == int.MaxValue ? $"  {name}: NO se alcanza" : $"  {name}: {Meters(distance[k]):0.0} m");
                }
                int reachable = distance.Count(d => d != int.MaxValue);
                int leaks = 0;
                for (int j = 0; j < Nz; j++) for (int i = 0; i < Nx; i++)
                {
                    int k = Index(i, j);
                    if (distance[k] == int.MaxValue) continue;
                    Vector3 c = Center(i, j);
                    bool allowed = c.z < -15.4f || c.z > 8f || Mathf.Abs(c.x) < 18.5f;
                    if (!allowed) leaks++;
                }
                report.AppendLine($"  Suelo alcanzable: {reachable * Cell * Cell:0.0} m²");
                report.AppendLine(leaks == 0 ? "  Límites de agua: cerrados." : $"  Límites de agua: revisar {leaks} celdas.");
                return report.ToString();
            }
            finally { foreach (var state in savedStates) state.controller.enabled = state.enabled; }
        }

        static int Index(int i, int j) => j * Nx + i;
        static Vector3 Center(int i, int j) => new Vector3(MinX + (i + 0.5f) * Cell, 0f, MinZ + (j + 0.5f) * Cell);
        static void Sample()
        {
            Physics.SyncTransforms();
            floor = new float[Nx * Nz]; walkable = new bool[Nx * Nz];
            for (int j = 0; j < Nz; j++) for (int i = 0; i < Nx; i++)
            {
                Vector3 c = Center(i, j); int k = Index(i, j);
                if (!Physics.Raycast(c + Vector3.up * 3f, Vector3.down, out RaycastHit hit, 5f, ~0, QueryTriggerInteraction.Ignore) || hit.normal.y < 0.6f) continue;
                floor[k] = hit.point.y;
                walkable[k] = !Physics.CheckCapsule(hit.point + Vector3.up * (Radius + 0.13f), hit.point + Vector3.up * (Height - Radius), Radius, ~0, QueryTriggerInteraction.Ignore);
            }
        }
        static int Nearest(Vector3 p, float reach, float height)
        {
            int best = -1; float bestDistance = float.MaxValue;
            int ci = Mathf.FloorToInt((p.x - MinX) / Cell), cj = Mathf.FloorToInt((p.z - MinZ) / Cell), r = Mathf.CeilToInt(reach / Cell);
            for (int j = cj - r; j <= cj + r; j++) for (int i = ci - r; i <= ci + r; i++)
            {
                if (i < 0 || j < 0 || i >= Nx || j >= Nz || !walkable[Index(i, j)] || Mathf.Abs(floor[Index(i, j)] - height) > 0.20f) continue;
                float d = Vector2.Distance(new Vector2(Center(i, j).x, Center(i, j).z), new Vector2(p.x, p.z));
                if (d <= reach && d < bestDistance) { bestDistance = d; best = Index(i, j); }
            }
            return best;
        }
        static int[] Distances(Vector3 from)
        {
            var distance = Enumerable.Repeat(int.MaxValue, Nx * Nz).ToArray(); int start = Nearest(from, 1.5f, from.y);
            if (start < 0) return distance;
            var queue = new Queue<int>(); queue.Enqueue(start); distance[start] = 0;
            while (queue.Count > 0)
            {
                int k = queue.Dequeue(), i = k % Nx, j = k / Nx;
                for (int dj = -1; dj <= 1; dj++) for (int di = -1; di <= 1; di++)
                {
                    if (di == 0 && dj == 0) continue; int ni = i + di, nj = j + dj;
                    if (ni < 0 || nj < 0 || ni >= Nx || nj >= Nz) continue; int n = Index(ni, nj);
                    if (!walkable[n] || Mathf.Abs(floor[n] - floor[k]) > MaxRise) continue;
                    int nd = distance[k] + (di != 0 && dj != 0 ? 4 : 3);
                    if (nd >= distance[n]) continue; distance[n] = nd; queue.Enqueue(n);
                }
            }
            return distance;
        }
        static float Meters(int steps) => steps * Cell / 3f * 1.02f;
    }
}
