using System.Collections.Generic;
using ElBosque.Cameras;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Vegetación del Jardín Último: los arces que lo rodean (bajos y anchos al sur, altos al norte, como en
    /// el concepto), el bosque de relleno, las rocas, los macizos de flores de cada rincón y el decorado
    /// suelto del césped. Al sur del jardín no hay árboles altos: taparían al gato desde la cámara, que mira
    /// al norte. Semillas fijas.
    /// </summary>
    public static partial class SandboxBuilder
    {
        /// <summary>Límite del jardín por donde no hay muro (rocas y árboles), del extremo oeste del muro al este.</summary>
        static readonly Vector3[] JardinBoundary =
        {
            JWallWestEnd, new Vector3(-10.9f, 0f, -7.3f), new Vector3(-11.75f, 0f, -5f), new Vector3(-11.9f, 0f, -3.2f),
            new Vector3(-12.7f, 0f, 0.2f), new Vector3(-13.5f, 0f, 4.2f),
            new Vector3(-13.4f, 0f, 9.2f), new Vector3(-11.6f, 0f, 12.8f), new Vector3(-9.4f, 0f, 15.6f), new Vector3(-8.6f, 0f, 19.4f),
            new Vector3(-4.6f, 0f, 19.8f), new Vector3(2.6f, 0f, 19.4f), new Vector3(8.6f, 0f, 18.7f), new Vector3(11.2f, 0f, 16f),
            new Vector3(12.8f, 0f, 12f), new Vector3(13.3f, 0f, 7f), new Vector3(13f, 0f, 2f), new Vector3(12.3f, 0f, -2.2f),
            new Vector3(11.4f, 0f, -5.2f), new Vector3(10.9f, 0f, -7.6f), new Vector3(9.1f, 0f, -8.9f), JWallEastEnd,
        };

        /// <summary>¿Dentro del jardín (del muro sur hacia el norte, dentro del límite de rocas)? <paramref name="margin"/> aleja del borde.</summary>
        static bool InsideJardin(Vector2 p, float margin = 0f)
        {
            if (jardinPolygon == null)
            {
                // El límite de rocas más la línea del muro sur.
                jardinPolygon = new List<Vector2>();
                foreach (Vector3 v in JardinBoundary) jardinPolygon.Add(new Vector2(v.x, v.z));
                jardinPolygon.Add(new Vector2(3.2f, -10.1f));
                jardinPolygon.Add(new Vector2(-6.5f, -10.1f));
            }
            bool inside = false;
            float nearest = float.MaxValue;
            for (int i = 0, j = jardinPolygon.Count - 1; i < jardinPolygon.Count; j = i++)
            {
                Vector2 a = jardinPolygon[i], b = jardinPolygon[j];
                if ((a.y > p.y) != (b.y > p.y) && p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x) inside = !inside;
                float t = Mathf.Clamp01(Vector2.Dot(p - a, b - a) / Mathf.Max((b - a).sqrMagnitude, 1e-6f));
                nearest = Mathf.Min(nearest, Vector2.Distance(p, Vector2.Lerp(a, b, t)));
            }
            return inside && nearest >= margin;
        }

        static List<Vector2> jardinPolygon;

        /// <summary>Alrededores visibles desde el jardín y el camino de entrada: donde hace falta sotobosque.</summary>
        static bool InsideJardinArea(Vector2 p) => Mathf.Pow(p.x / 21f, 2f) + Mathf.Pow((p.y - 1f) / 27f, 2f) < 1f;

        /// <summary>
        /// Arce del kit con su colisión: tronco y copa (la copa solo sirve para ocultarlo cuando tapa al
        /// gato). <paramref name="leaves"/> son las hojas por segundo que suelta (0 = ninguna).
        /// </summary>
        static void JardinTree(Transform parent, string piece, float x, float z, float yaw, float scale = 1f, float leaves = 0f)
        {
            Transform tree = Group("Árbol", parent);
            tree.localPosition = new Vector3(x, 0f, z);
            tree.gameObject.AddComponent<IsoOccluder>();
            JKit(piece, tree, Vector3.zero, yaw, scale);
            Bounds bounds = JardinBounds(piece);
            bool tall = piece.StartsWith("Arce_Alto"), low = piece.StartsWith("Arce_Bajo"), garden = piece.StartsWith("Arce_Jardin");
            float trunk = (tall ? 0.48f : low ? 0.42f : garden ? 0.16f : 0.3f) * scale;
            float top = Mathf.Max(bounds.max.y * scale, 1.6f);

            var capsule = new GameObject("Tronco (colisión)").AddComponent<CapsuleCollider>();
            capsule.transform.SetParent(tree, false);
            capsule.radius = trunk;
            capsule.height = Mathf.Min(2.4f, top);
            capsule.center = new Vector3(0f, capsule.height / 2f, 0f);

            // La copa puede quedar descentrada (los arces bajos se inclinan): sigue a la malla.
            Vector3 offset = Quaternion.Euler(0f, yaw, 0f) * new Vector3(bounds.center.x, 0f, bounds.center.z) * scale;
            float bottom = Mathf.Max(top * (tall ? 0.45f : 0.42f), 1.35f);
            float radius = Mathf.Max(bounds.extents.x, bounds.extents.z) * scale * 0.82f;
            if (top - bottom > 0.3f)
                Blocker("Copa (ocultación)", tree, new Vector3(offset.x, (top + bottom) / 2f, offset.z), new Vector3(radius * 1.6f, top - bottom, radius * 1.6f));
            if (leaves > 0f)
                jardinLeafSources.Add((tree, new Vector3(offset.x, bottom + (top - bottom) * 0.55f, offset.z), radius * 0.8f, (top - bottom) * 0.3f, leaves));
            jardinFootprints.Add((new Vector2(x, z), trunk + 0.45f));
        }

        static void JardinRock(Transform parent, string piece, float x, float z, float yaw, float scale = 1f)
        {
            GameObject rock = JKit(piece, parent, new Vector3(x, 0f, z), yaw, scale);
            Bounds bounds = JardinBounds(piece);
            float radius = Mathf.Max(bounds.extents.x, bounds.extents.z) * scale * 0.8f;
            if (radius > 0.3f)
            {
                var capsule = rock.AddComponent<CapsuleCollider>();
                capsule.center = new Vector3(bounds.center.x, Mathf.Max(bounds.center.y, radius / scale), bounds.center.z);
                capsule.radius = radius / scale;
                capsule.height = Mathf.Max(bounds.size.y + 1f, capsule.radius * 2f);
            }
            jardinFootprints.Add((new Vector2(x, z), radius + 0.2f));
        }

        static void BuildJardinVegetation(Transform world)
        {
            Transform trees = Group("Árboles", world);

            // Arces altos del norte y de las esquinas de atrás.
            JardinTree(trees, "Arce_Alto_Naranja", -14.4f, 3.4f, 20f, 0.92f, 1.1f);
            JardinTree(trees, "Arce_Alto_Rojo", -6.9f, 13.9f, 140f, 0.95f, 1.1f);
            JardinTree(trees, "Arce_Alto_Rojo", 10.7f, 14.4f, 250f, 1.05f, 1.1f);
            JardinTree(trees, "Arce_Alto_Rojo", -11.2f, 10.6f, 300f, 0.9f, 0.8f);
            JardinTree(trees, "Arce_Alto_Rojo", -2.4f, 21.3f, 60f, 1f, 0.7f);
            JardinTree(trees, "Arce_Alto_Rojo", 3.4f, 22.2f, 200f, 1.08f, 0.7f);
            JardinTree(trees, "Arce_Alto_Rojo", 8.3f, 20.6f, 330f, 0.96f, 0.7f);
            JardinTree(trees, "Arce_Alto_Rojo", 13.6f, 8.4f, 110f, 0.92f, 0.8f);
            JardinTree(trees, "Arce_Alto_Rojo", -14.6f, -2.4f, 80f, 0.9f, 0.6f);

            // Arces bajos y anchos que enmarcan el jardín por el sur y los lados.
            JardinTree(trees, "Arce_Bajo_Rojo", -9.8f, -12.9f, 10f, 0.9f, 0.9f);
            JardinTree(trees, "Arce_Bajo_Rojo_Espejo", 9.4f, -12.9f, -12f, 0.9f, 0.9f);
            JardinTree(trees, "Arce_Bajo_Naranja", 4.2f, -16.2f, 20f, 0.85f, 0.7f);
            JardinTree(trees, "Arce_Bajo_Rojo_Espejo", 13f, 0.2f, 25f, 1f, 0.8f);
            JardinTree(trees, "Arce_Bajo_Naranja_Espejo", 11.9f, -4.9f, -20f, 0.95f, 0.8f);
            JardinTree(trees, "Arce_Bajo_Rojo", -13.2f, -4.2f, -25f, 1f, 0.8f);

            // Arces pequeños dentro del jardín.
            JardinTree(trees, "Arce_Jardin_Naranja", -4.7f, 10.8f, 40f, 1.05f, 0.5f);
            JardinTree(trees, "Arce_Jardin_Naranja", 7.1f, 7.15f, 200f, 1f, 0.5f);

            BuildJardinForest(world);
            BuildJardinRocks(world);
            BuildJardinFlowerBeds(world);
            BuildJardinDecor(world);
        }

        /// <summary>
        /// Bosque de relleno alrededor: arces sencillos. Al sur de las zonas pisables solo crecen lejos (más
        /// allá de 30 m), para que sus copas no tapen el jardín desde la cámara.
        /// </summary>
        static void BuildJardinForest(Transform world)
        {
            Transform forest = Group("Bosque de fondo", world);
            var random = new System.Random(4217);
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            string[] pieces = { "Arce_Fondo_Rojo", "Arce_Fondo_Rojo", "Arce_Fondo_Naranja", "Arce_Fondo_Rojo", "Arce_Fondo_Dorado", "Arce_Fondo_Rojo" };
            var placed = new List<Vector2>();
            foreach (var (center, radius) in jardinFootprints) if (radius > 0.8f && radius < 1.2f) placed.Add(center);
            int count = 0;
            for (int tries = 0; tries < 4000 && count < 170; tries++)
            {
                var p = new Vector2(Range(-52f, 52f), Range(-46f, 56f));
                // Fuera del jardín y de su borde de arces grandes.
                float edge = Mathf.Pow(p.x / 17.5f, 2f) + Mathf.Pow((p.y - 4f) / 19.5f, 2f);
                if (edge < 1f) continue;
                // Al sur de lo pisable (jardín y camino de entrada), nada alto hasta bien lejos.
                if (Mathf.Abs(p.x) < 17f && p.y < 16f && p.y > -31f) continue;
                if (Mathf.Abs(p.x + 1.65f) < 6f && p.y < -9f) continue;
                bool crowded = false;
                foreach (Vector2 other in placed)
                    if ((other - p).sqrMagnitude < 4.4f * 4.4f) { crowded = true; break; }
                if (crowded) continue;
                placed.Add(p);
                GameObject tree = JKit(pieces[random.Next(pieces.Length)], forest, new Vector3(p.x, 0f, p.y), Range(0f, 360f), Range(0.85f, 1.25f));
                tree.name = "Árbol del bosque";
                count++;
            }

            // Arces bajos y matorrales al sur, a los lados del camino de entrada: lo que se ve bajo el muro.
            Transform south = Group("Linde sur", world);
            foreach (var (piece, x, z, yaw, scale) in new[]
            {
                ("Arce_Bajo_Naranja", -11.5f, -17.5f, 70f, 0.95f), ("Arce_Bajo_Rojo", 9.5f, -18.5f, 210f, 1f), ("Arce_Bajo_Rojo", -7.5f, -22.5f, 130f, 0.9f),
                ("Arce_Bajo_Naranja", 5.2f, -23.5f, 290f, 0.95f), ("Arce_Bajo_Rojo", 14.5f, -12.5f, 10f, 0.9f), ("Arce_Bajo_Naranja", -15.5f, -11.5f, 190f, 0.95f),
                ("Arce_Bajo_Naranja", 0.5f, -29f, 40f, 1f), ("Arce_Bajo_Rojo", -4.5f, -28.5f, 250f, 0.9f),
            })
                JardinTree(south, piece, x, z, yaw, scale);
        }

        static void BuildJardinRocks(Transform world)
        {
            Transform rocks = Group("Rocas", world);
            foreach (var (piece, x, z, yaw, scale) in new[]
            {
                // Límite oeste, entre la alcoba y el invernadero.
                ("Roca_Grande_A", -11.6f, -0.9f, 30f, 1.1f), ("Roca_Media_A", -10.4f, 0.9f, 200f, 1f), ("Roca_Grande_B", -12.6f, 6.3f, 110f, 0.9f),
                // Detrás del invernadero y de la terraza.
                ("Roca_Grande_B", -9.6f, 13.6f, 80f, 1.15f), ("Roca_Grande_A", -5.6f, 18.6f, 250f, 1.2f), ("Roca_Grande_B", -0.6f, 19.6f, 10f, 1.25f),
                ("Roca_Grande_A", 5.4f, 19.5f, 170f, 1.2f), ("Roca_Media_B", 2.4f, 20.2f, 60f, 1.2f), ("Roca_Grande_B", 9.6f, 17.6f, 300f, 1.1f),
                // Este: junto al mirador y el estanque.
                ("Roca_Grande_A", 8.5f, 8.4f, 140f, 0.85f), ("Roca_Grande_B", 12.3f, 10.6f, 20f, 1.05f), ("Roca_Media_A", 12.4f, 4.4f, 250f, 1.1f),
                ("Roca_Grande_A", 12.2f, -1.6f, 95f, 0.9f),
                // Fuera del muro sur.
                ("Roca_Grande_A", -3.9f, -12.3f, 40f, 0.75f), ("Roca_Media_B", -6.6f, -11.9f, 300f, 1f), ("Roca_Grande_B", 2.2f, -12.2f, 160f, 0.7f),
                ("Roca_Media_A", 5.2f, -11.7f, 220f, 1f), ("Roca_Grande_B", -11.9f, -8.2f, 260f, 0.95f), ("Roca_Grande_A", 10.4f, -8.8f, 15f, 0.95f),
            })
                JardinRock(rocks, piece, x, z, yaw, scale);

            // Cierre invisible por donde no hay muro, y a los lados del camino de entrada.
            Transform limits = Group("Límites", world);
            for (int i = 1; i < JardinBoundary.Length; i++) LimitWall(limits, JardinBoundary[i - 1], JardinBoundary[i]);
                        LimitWall(limits, new Vector3(-4.9f, 0f, -10.9f), new Vector3(-4.9f, 0f, -23.5f));
            LimitWall(limits, new Vector3(1.6f, 0f, -10.9f), new Vector3(1.6f, 0f, -23.5f));
            LimitWall(limits, new Vector3(-4.9f, 0f, -23.5f), new Vector3(1.6f, 0f, -23.5f));
        }

        static void LimitWall(Transform parent, Vector3 a, Vector3 b)
        {
            BoxCollider box = Blocker("Límite", parent, (a + b) / 2f + Vector3.up * 1.5f, new Vector3(Vector3.Distance(a, b) + 0.4f, 3f, 0.4f));
            box.transform.localRotation = Quaternion.Euler(0f, YawAlong(b - a), 0f);
        }

        /// <summary>Macizos de flores de cada rincón, como en el concepto.</summary>
        static void BuildJardinFlowerBeds(Transform world)
        {
            Transform beds = Group("Macizos de flores", world);
            var random = new System.Random(733);
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            void Plant(string piece, Vector2 p, float min = 0.85f, float max = 1.15f) =>
                JKit(piece, beds, new Vector3(p.x, 0f, p.y), Range(0f, 360f), Range(min, max), shadows: false);
            bool Clear(Vector2 p, float margin = 0.3f) => JardinPavingDistance(p) > margin && JardinFootprintDistance(p) > 0.1f;

            // Parterre de la fuente: lupinos en los cuatro cuartos y flores claras entre ellos.
            string[] lupins = { "Lupinos_Rosa", "Lupinos_Magenta", "Lupinos_Rosa" };
            // Entre los lupinos, el concepto lleva macizos cálidos: naranjas, amarillos y coral, con algo de crema.
            string[] pale = { "Flores_Naranja", "Flores_Amarillas", "Flores_Crema", "Flores_Coral", "Flores_Naranja", "Mata_Hojas_Doradas", "Flores_Amarillas" };
            for (int i = 0; i < 120; i++)
            {
                float angle = Range(0f, 360f), a = angle * Mathf.Deg2Rad;
                float r = Range(0f, 1f);
                var p = new Vector2(Mathf.Cos(a) * Mathf.Lerp(3.3f, 4.55f, r), Mathf.Sin(a) * Mathf.Lerp(2.75f, 4.55f, r));
                if (!Clear(p, 0.25f) || (Mathf.Abs(p.x) < 1.1f && p.y < -2.4f)) continue;
                float quarter = Mathf.Abs(Mathf.DeltaAngle(angle, Mathf.Round((angle - 45f) / 90f) * 90f + 45f));
                if (quarter < 15f) Plant(lupins[i % lupins.Length], p, 0.85f, 1.15f);
                else Plant(pale[i % pale.Length], p);
            }
            foreach (int side in new[] { -1, 1 })
                JKit("Arbusto_Dorado", beds, new Vector3(side * 1.75f, 0f, -3.05f), side * 40f, 0.62f);

            // Pie de la terraza, a los lados de la escalinata.
            for (int i = 0; i < 30; i++)
            {
                float a = Range(200f, 340f) * Mathf.Deg2Rad;
                var p = new Vector2(JTerrace.x + Mathf.Cos(a) * (JTerraceX + Range(0.35f, 1f)), JTerrace.z + Mathf.Sin(a) * (JTerraceZ + Range(0.35f, 1f)));
                if (Mathf.Abs(p.x - JTerraceStairs.x) < 2.1f || !Clear(p)) continue;
                Plant(i % 5 == 0 ? "Flores_Crema" : i % 5 == 1 ? "Lupinos_Rosa" : i % 5 == 2 ? "Flores_Naranja" : i % 5 == 3 ? "Lupinos_Magenta" : "Flores_Amarillas", p);
            }

            // Delante del invernadero y por su costado oeste.
            Quaternion turn = Quaternion.Euler(0f, JGreenhouseYaw, 0f);
            for (int i = 0; i < 26; i++)
            {
                Vector3 local = i % 2 == 0
                    ? new Vector3(Range(-2.6f, 2.6f), 0f, Range(-1.5f, -0.5f))
                    : new Vector3(Range(-3f, -2.2f), 0f, Range(-0.5f, 6f));
                if (Mathf.Abs(local.x) < 1.35f && local.z < 0f) continue;
                Vector3 at = JGreenhouse + turn * local;
                var p = new Vector2(at.x, at.z);
                if (JardinPavingDistance(p) < 0.3f) continue;
                Plant(i % 4 == 0 ? "Flores_Naranja" : i % 4 == 1 ? "Lupinos_Rosa" : i % 4 == 2 ? "Flores_Coral" : "Flores_Crema", p);
            }

            // A los dos lados del muro sur.
            for (int i = 0; i < 50; i++)
            {
                bool inner = i % 2 == 0;
                var p = new Vector2(Range(-6.3f, 3f), inner ? Range(-9.75f, -9.2f) : Range(-11.7f, -10.95f));
                if (Mathf.Abs(p.x - JArch.x) < 2.7f || JardinFootprintDistance(p) < 0.1f || JardinPavingDistance(p) < 0.3f) continue;
                Plant(i % 5 == 0 ? "Lupinos_Rosa" : i % 5 == 1 ? "Flores_Naranja" : i % 5 == 2 ? "Flores_Coral" : i % 5 == 3 ? "Flores_Crema" : "Mata_Hojas_Doradas", p);
            }

            // Alrededor del santuario y al pie de las alcobas.
            foreach (var (center, inner, outer, count) in new[] { (JShrine, 1.75f, 2.5f, 16), (JDeerAlcove, 2.75f, 3.3f, 18), (JRabbitAlcove, 2.75f, 3.3f, 18) })
            {
                for (int i = 0; i < count; i++)
                {
                    float a = Range(0f, 360f) * Mathf.Deg2Rad;
                    var p = new Vector2(center.x, center.z) + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * Range(inner, outer);
                    if (!InsideJardin(p, 0.3f) || JardinPavingDistance(p) < 0.3f) continue;
                    // El pie de la escalera de cada alcoba queda libre (su huella es el segundo círculo).
                    bool onStairs = false;
                    foreach (var (c, radius) in jardinFootprints)
                        if (radius > 1f && radius < 1.1f && Vector2.Distance(p, c) < radius) onStairs = true;
                    if (onStairs) continue;
                    Plant(i % 4 == 0 ? "Flores_Naranja" : i % 4 == 1 ? "Lupinos_Rosa" : i % 4 == 2 ? "Flores_Coral" : "Flores_Crema", p);
                }
            }
        }

        /// <summary>
        /// Decorado suelto del césped: flores, matas, hojas doradas, matorrales y hojas caídas (estas, también
        /// sobre los caminos). Va en el grupo «Decorado», que TER e INS dejan de dibujar a media distancia.
        /// </summary>
        static void BuildJardinDecor(Transform world)
        {
            Transform decor = Group("Decorado", world);
            var random = new System.Random(1291);
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);

            void Scatter(string group, int count, float margin, bool onPaving, bool outside, System.Func<int, string> piece, float min, float max, bool shadows = false)
            {
                Transform parent = Group(group, decor);
                for (int placed = 0, tries = 0; placed < count && tries < count * 25; tries++)
                {
                    var p = outside ? new Vector2(Range(-22f, 22f), Range(-30f, 28f)) : new Vector2(Range(-13.5f, 13.5f), Range(-10f, 19.5f));
                    // Dentro o fuera del jardín, y nunca a caballo del límite.
                    if (outside ? InsideJardin(p) || !InsideJardinArea(p) : !InsideJardin(p, 0.25f)) continue;
                    if (!onPaving && JardinPavingDistance(p) < margin) continue;
                    if (JardinFootprintDistance(p) < (onPaving ? 0f : margin)) continue;
                    JKit(piece(placed), parent, new Vector3(p.x, 0f, p.y), Range(0f, 360f), Range(min, max), shadows);
                    placed++;
                }
            }

            string[] flowers = { "Flores_Crema", "Flores_Naranja", "Flores_Coral", "Flores_Amarillas", "Flores_Crema", "Lupinos_Rosa" };
            string[] bushes = { "Arbusto_Dorado", "Arbusto_Naranja", "Arbusto_Dorado", "Arbusto_Rojo" };
            Scatter("Flores", 70, 0.35f, false, false, i => flowers[i % flowers.Length], 0.8f, 1.1f);
            Scatter("Hojas doradas", 14, 0.3f, false, false, i => "Mata_Hojas_Doradas", 0.8f, 1.1f);
            Scatter("Hierbas", 90, 0.25f, false, false, i => "Hierba_Mata", 0.8f, 1.2f);
            Scatter("Matorrales", 14, 0.7f, false, false, i => bushes[i % bushes.Length], 0.7f, 1.1f, shadows: true);
            Scatter("Hojas caídas", 170, 0f, true, false, i => i % 2 == 0 ? "Hojas_Suelo_A" : "Hojas_Suelo_B", 0.9f, 1.3f);
            // Fuera del jardín: sotobosque de flores, matorrales y hojas, y hojas sobre el camino de entrada.
            Scatter("Flores de fuera", 90, 0.4f, false, true, i => flowers[i % flowers.Length], 0.8f, 1.2f);
            Scatter("Matorrales de fuera", 60, 0.8f, false, true, i => bushes[i % bushes.Length], 0.8f, 1.3f, shadows: true);
            Scatter("Hojas caídas de fuera", 120, 0f, true, true, i => i % 2 == 0 ? "Hojas_Suelo_A" : "Hojas_Suelo_B", 0.9f, 1.4f);
        }
    }
}
