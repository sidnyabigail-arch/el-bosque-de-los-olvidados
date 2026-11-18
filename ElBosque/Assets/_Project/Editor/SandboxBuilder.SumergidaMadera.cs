using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Carpintería de la Aldea Sumergida: las pasarelas de madera se visten con piezas sueltas del kit «madera»
    /// (Art/scripts/sumergida_madera.py) puestas sobre el eje de cada pasarela del plano: una tabla atravesada
    /// cada 25 cm, largueros bajo los bordes, postes en los bordes libres con su maroma y un travesaño bajo cada
    /// pareja. Lo que se pisa sigue siendo la cinta invisible de SandboxBuilder.SumergidaSuelo.cs.
    /// </summary>
    public static partial class SandboxBuilder
    {
        // Las piezas de tabla y de viga miden 2 m a lo largo de x: se estiran a la medida de cada sitio.
        const float SPlankLength = 2f;
        // Altura sobre las tablas a la que el poste lleva atada la maroma (dato del kit).
        const float SRopeHeight = 0.32f;

        /// <summary>Giro (yaw) que lleva el eje +x de una pieza a la dirección dada en el plano.</summary>
        static float SYawX(Vector3 direction) => Mathf.Atan2(-direction.z, direction.x) * Mathf.Rad2Deg;

        static void BuildSumergidaWoodwork(Transform world)
        {
            if (!HasSumergidaPiece("Tablon_A")) return;
            Transform wood = Group("Carpintería", world);
            var random = new System.Random(4711);
            float R(float a, float b) => a + (float)random.NextDouble() * (b - a);
            string[] planks = { "Tablon_A", "Tablon_B", "Tablon_C" };
            string[] posts = { "Poste_Pasarela_A", "Poste_Pasarela_B" };

            foreach (SumergidaWalk walk in sWalks)
            {
                // Las escaleras llevan su propia pieza.
                if (walk.Kind != "madera" || SumergidaSurfacePieces.ContainsKey(walk.Name)) continue;
                Transform group = Group(walk.Name, wood);
                List<Vector3> s = walk.Samples;
                Vector3 Tangent(int i)
                {
                    Vector3 t = s[Mathf.Min(i + 1, s.Count - 1)] - s[Mathf.Max(i - 1, 0)];
                    t.y = 0f;
                    return t.normalized;
                }

                // Tablas: una cada dos muestras (50 cm; las pintadas miden 40–50), cada una con su largo, su giro, su
                // altura y su madera. La pieza mide 30 cm de ancho: se ensancha. En las rampas se tienden con la pendiente.
                for (int i = 0; i < s.Count; i += 2)
                {
                    // Donde la pasarela entra en una plataforma de piedra para empalmar, manda la piedra.
                    if (SAreaAt(s[i]) != null && SAreaAt(s[i]).Kind != "madera") continue;
                    Vector3 t = Tangent(i), n = new Vector3(-t.z, 0f, t.x);
                    Vector3 ahead = s[Mathf.Min(i + 1, s.Count - 1)] - s[Mathf.Max(i - 1, 0)];
                    float pitch = Mathf.Atan2(ahead.y, new Vector2(ahead.x, ahead.z).magnitude) * Mathf.Rad2Deg;
                    GameObject plank = SKit(planks[random.Next(planks.Length)], group, s[i] + n * R(-0.05f, 0.05f) + Vector3.up * R(-0.006f, 0.006f), 0f);
                    // El eje x de la tabla cruza la pasarela; su eje z la sigue, cabeceando con la rampa.
                    plank.transform.localRotation = Quaternion.LookRotation(Quaternion.AngleAxis(-pitch, n) * t, Vector3.up) * Quaternion.Euler(0f, R(-2f, 2f), 0f);
                    plank.transform.localScale = new Vector3((walk.Width + R(0.02f, 0.2f)) / SPlankLength, 1f, R(1.5f, 1.62f));
                }

                // Largueros bajo los dos bordes, en tramos de unos 2 m.
                for (int i = 0; i < s.Count - 1; i += 8)
                {
                    Vector3 a = s[i], b = s[Mathf.Min(i + 8, s.Count - 1)];
                    if (SAreaAt((a + b) / 2f) != null && SAreaAt((a + b) / 2f).Kind != "madera") continue;
                    Vector3 along = b - a;
                    float length = new Vector2(along.x, along.z).magnitude;
                    if (length < 0.2f) continue;
                    Vector3 n = new Vector3(-along.z, 0f, along.x).normalized;
                    foreach (int side in new[] { 1, -1 })
                    {
                        GameObject beam = SKit("Larguero", group, (a + b) / 2f + n * (side * (walk.Width / 2f - 0.05f)) + Vector3.down * 0.07f, SYawX(along));
                        beam.transform.localScale = new Vector3((length + 0.06f) / SPlankLength, 1f, 1f);
                    }
                }

                // Postes en los bordes libres, cada 2 m, con maroma entre los que van seguidos, y travesaño debajo.
                var last = new Dictionary<int, (int index, Vector3 at)>();
                for (int i = 3; i < s.Count; i += 8)
                {
                    Vector3 t = Tangent(i), n = new Vector3(-t.z, 0f, t.x);
                    bool any = false;
                    foreach (int side in new[] { 1, -1 })
                    {
                        Vector3 edge = s[i] + n * (side * walk.Width / 2f);
                        if (SCovered(edge + n * (side * 0.22f), s[i].y, walk)) { last.Remove(side); continue; }
                        Vector3 at = edge + n * (side * 0.1f);
                        SKit(posts[random.Next(posts.Length)], group, at, SYawX(t) + R(-10f, 10f));
                        any = true;
                        if (last.TryGetValue(side, out var previous) && i - previous.index == 8)
                        {
                            Vector3 from = previous.at + Vector3.up * SRopeHeight, to = at + Vector3.up * SRopeHeight;
                            GameObject rope = SKit("Cuerda_Tramo", group, from, SYawX(to - from), shadows: false);
                            rope.transform.localScale = new Vector3(Vector3.Distance(from, to) / SPlankLength, 1f, 1f);
                        }
                        last[side] = (i, at);
                    }
                    if (any)
                    {
                        GameObject brace = SKit("Travesano", group, s[i] + Vector3.down * 0.34f, SYawX(n));
                        brace.transform.localScale = new Vector3((walk.Width + 0.3f) / SPlankLength, 1f, 1f);
                    }
                }
            }

            SStairs(wood, "Escalera central", "Escalera_Central");
            SStairs(wood, "Escalera del relojero", "Escalera_Relojero");
        }

        /// <summary>Pone la pieza de una escalera de madera al pie de su tramo del plano, subiendo hacia donde sube él.</summary>
        static void SStairs(Transform parent, string walkName, string piece)
        {
            SumergidaWalk walk = sWalks.Find(w => w.Name == walkName);
            if (walk == null || !HasSumergidaPiece(piece)) return;
            // El tramo que sube: la pasarela de una escalera empieza y acaba con un trecho llano dentro de lo que une.
            int first = 0, last = walk.Points.Length - 1;
            while (first < last - 1 && Mathf.Abs(walk.Points[first + 1].y - walk.Points[first].y) < 0.01f) first++;
            while (last > first + 1 && Mathf.Abs(walk.Points[last].y - walk.Points[last - 1].y) < 0.01f) last--;
            Vector3 foot = walk.Points[first], top = walk.Points[last];
            SKit(piece, parent, foot, Mathf.Atan2(top.x - foot.x, top.z - foot.z) * Mathf.Rad2Deg);
        }
    }
}
